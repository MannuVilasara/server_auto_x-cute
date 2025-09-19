#!/usr/bin/env python3
"""
Flask application for executing bash commands and bash files via HTTP requests.
"""

import os
import subprocess
import tempfile
import json
from pathlib import Path
from flask import Flask, request, jsonify
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# Configuration
MAX_COMMAND_LENGTH = 1000
ALLOWED_EXTENSIONS = {'.sh', '.bash'}
MAX_FILE_SIZE = 1024 * 1024  # 1MB


class CommandExecutor:
    """Handles secure execution of bash commands and files."""
    
    @staticmethod
    def sanitize_command(command):
        """Basic command sanitization."""
        # Remove dangerous characters and commands
        dangerous_patterns = [
            'rm -rf /', 'rm -rf *', 'mkfs', 'dd if=', ':(){:|:&};:', 
            'sudo', 'su -', 'chmod 777', 'chown', 'passwd'
        ]
        
        for pattern in dangerous_patterns:
            if pattern in command.lower():
                raise ValueError(f"Dangerous command pattern detected: {pattern}")
        
        if len(command) > MAX_COMMAND_LENGTH:
            raise ValueError(f"Command too long. Max length: {MAX_COMMAND_LENGTH}")
        
        return command.strip()
    
    @staticmethod
    def execute_command(command, timeout=30):
        """Execute a bash command safely."""
        try:
            # Sanitize the command
            clean_command = CommandExecutor.sanitize_command(command)
            
            # Execute the command
            result = subprocess.run(
                clean_command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd="/tmp"  # Execute in a safe directory
            )
            
            return {
                'success': True,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'return_code': result.returncode,
                'command': clean_command
            }
            
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'error': f'Command timed out after {timeout} seconds',
                'command': command
            }
        except ValueError as e:
            return {
                'success': False,
                'error': str(e),
                'command': command
            }
        except Exception as e:
            logger.error(f"Error executing command: {e}")
            return {
                'success': False,
                'error': f'Execution error: {str(e)}',
                'command': command
            }
    
    @staticmethod
    def execute_bash_file(file_content, filename="script.sh", timeout=30):
        """Execute bash file content safely."""
        try:
            # Create a temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as temp_file:
                temp_file.write(file_content)
                temp_file_path = temp_file.name
            
            # Make the file executable
            os.chmod(temp_file_path, 0o755)
            
            # Execute the file
            result = subprocess.run(
                ['bash', temp_file_path],
                capture_output=True,
                text=True,
                timeout=timeout,
                cwd="/tmp"
            )
            
            # Clean up
            os.unlink(temp_file_path)
            
            return {
                'success': True,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'return_code': result.returncode,
                'filename': filename
            }
            
        except subprocess.TimeoutExpired:
            # Clean up on timeout
            if 'temp_file_path' in locals():
                try:
                    os.unlink(temp_file_path)
                except:
                    pass
            return {
                'success': False,
                'error': f'Script timed out after {timeout} seconds',
                'filename': filename
            }
        except Exception as e:
            # Clean up on error
            if 'temp_file_path' in locals():
                try:
                    os.unlink(temp_file_path)
                except:
                    pass
            logger.error(f"Error executing bash file: {e}")
            return {
                'success': False,
                'error': f'Execution error: {str(e)}',
                'filename': filename
            }


@app.route('/', methods=['GET'])
def index():
    """Health check endpoint."""
    return jsonify({
        'status': 'ok',
        'message': 'Bash Command Executor API',
        'endpoints': {
            'POST /execute': 'Execute a bash command',
            'POST /execute-file': 'Execute a bash file',
            'GET /': 'This health check'
        }
    })


@app.route('/execute', methods=['POST'])
def execute_command():
    """Execute a bash command via POST request."""
    try:
        data = request.get_json()
        
        if not data or 'command' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing "command" field in request body'
            }), 400
        
        command = data['command']
        timeout = data.get('timeout', 30)
        
        # Validate timeout
        if not isinstance(timeout, int) or timeout <= 0 or timeout > 300:
            timeout = 30
        
        logger.info(f"Executing command: {command[:50]}...")
        
        result = CommandExecutor.execute_command(command, timeout)
        
        status_code = 200 if result['success'] else 400
        return jsonify(result), status_code
        
    except Exception as e:
        logger.error(f"Error in execute_command endpoint: {e}")
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500


@app.route('/execute-file', methods=['POST'])
def execute_file():
    """Execute a bash file via POST request."""
    try:
        data = request.get_json()
        
        if not data or 'content' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing "content" field in request body'
            }), 400
        
        file_content = data['content']
        filename = data.get('filename', 'script.sh')
        timeout = data.get('timeout', 30)
        
        # Validate inputs
        if len(file_content) > MAX_FILE_SIZE:
            return jsonify({
                'success': False,
                'error': f'File too large. Max size: {MAX_FILE_SIZE} bytes'
            }), 400
        
        if not isinstance(timeout, int) or timeout <= 0 or timeout > 300:
            timeout = 30
        
        logger.info(f"Executing bash file: {filename}")
        
        result = CommandExecutor.execute_bash_file(file_content, filename, timeout)
        
        status_code = 200 if result['success'] else 400
        return jsonify(result), status_code
        
    except Exception as e:
        logger.error(f"Error in execute_file endpoint: {e}")
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500


@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({
        'success': False,
        'error': 'Endpoint not found'
    }), 404


@app.errorhandler(405)
def method_not_allowed(error):
    """Handle 405 errors."""
    return jsonify({
        'success': False,
        'error': 'Method not allowed'
    }), 405

def main():
    print("Starting Bash Command Executor API...")
    print("Available endpoints:")
    print("  GET  /          - Health check")
    print("  POST /execute   - Execute bash command")
    print("  POST /execute-file - Execute bash file")
    print("\nServer running on http://localhost:5000")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
