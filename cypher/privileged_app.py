#!/usr/bin/env python3
"""
Enhanced Flask application for executing bash commands including privileged operations.
SECURITY WARNING: This version allows sudo commands - use only in secure environments!
"""

import os
import subprocess
import tempfile
import json
import getpass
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
REQUIRE_SUDO_PASSWORD = True  # Set to False for passwordless sudo


class PrivilegedCommandExecutor:
    """Handles execution of bash commands including privileged operations."""
    
    @staticmethod
    def sanitize_command(command, allow_sudo=False):
        """Enhanced command sanitization with sudo support."""
        # Extremely dangerous patterns that should never be allowed
        forbidden_patterns = [
            'rm -rf /', 'rm -rf /*', 'mkfs', 'dd if=/dev/', ':(){:|:&};:',
            'chmod 777 /', 'chown -R root /', 'passwd root'
        ]
        
        # Dangerous patterns that require sudo approval
        sudo_required_patterns = [
            'apt install', 'apt remove', 'yum install', 'systemctl',
            'service ', 'mount ', 'umount ', 'fdisk', 'parted'
        ]
        
        command_lower = command.lower().strip()
        
        # Check forbidden patterns
        for pattern in forbidden_patterns:
            if pattern in command_lower:
                raise ValueError(f"Forbidden command pattern detected: {pattern}")
        
        # Check if command requires sudo
        needs_sudo = any(pattern in command_lower for pattern in sudo_required_patterns)
        is_sudo_command = command_lower.startswith('sudo ')
        
        if (needs_sudo or is_sudo_command) and not allow_sudo:
            raise ValueError("Command requires sudo privileges. Use the /execute-privileged endpoint.")
        
        if len(command) > MAX_COMMAND_LENGTH:
            raise ValueError(f"Command too long. Max length: {MAX_COMMAND_LENGTH}")
        
        return command.strip()
    
    @staticmethod
    def execute_command(command, timeout=30, allow_sudo=False, sudo_password=None):
        """Execute a bash command with optional sudo support."""
        try:
            # Sanitize the command
            clean_command = PrivilegedCommandExecutor.sanitize_command(command, allow_sudo)
            
            # Setup environment
            env = os.environ.copy()
            
            # Handle sudo commands
            if clean_command.startswith('sudo ') and REQUIRE_SUDO_PASSWORD and sudo_password:
                # Use echo to provide password to sudo
                sudo_cmd = f"echo '{sudo_password}' | sudo -S {clean_command[5:]}"
                clean_command = sudo_cmd
            
            # Execute the command
            result = subprocess.run(
                clean_command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout,
                env=env,
                cwd="/tmp" if not allow_sudo else None  # Use current dir for sudo commands
            )
            
            return {
                'success': True,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'return_code': result.returncode,
                'command': clean_command if not sudo_password else command,  # Don't expose password
                'privileged': allow_sudo
            }
            
        except subprocess.TimeoutExpired:
            return {
                'success': False,
                'error': f'Command timed out after {timeout} seconds',
                'command': command,
                'privileged': allow_sudo
            }
        except ValueError as e:
            return {
                'success': False,
                'error': str(e),
                'command': command,
                'privileged': allow_sudo
            }
        except Exception as e:
            logger.error(f"Error executing command: {e}")
            return {
                'success': False,
                'error': f'Execution error: {str(e)}',
                'command': command,
                'privileged': allow_sudo
            }
    
    @staticmethod
    def execute_bash_file(file_content, filename="script.sh", timeout=30, allow_sudo=False, sudo_password=None):
        """Execute bash file content with optional sudo support."""
        try:
            # Create a temporary file
            with tempfile.NamedTemporaryFile(mode='w', suffix='.sh', delete=False) as temp_file:
                temp_file.write(file_content)
                temp_file_path = temp_file.name
            
            # Make the file executable
            os.chmod(temp_file_path, 0o755)
            
            # Prepare command
            if allow_sudo and sudo_password and ('sudo' in file_content):
                # For scripts with sudo, we need to handle password
                cmd = ['bash', temp_file_path]
                env = os.environ.copy()
                env['SUDO_ASKPASS'] = '/bin/false'  # Prevent interactive password prompt
            else:
                cmd = ['bash', temp_file_path]
                env = os.environ.copy()
            
            # Execute the file
            if allow_sudo and sudo_password:
                # Use subprocess with input for sudo password
                process = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    env=env,
                    cwd=None if allow_sudo else "/tmp"
                )
                stdout, stderr = process.communicate(input=sudo_password + '\n', timeout=timeout)
                return_code = process.returncode
            else:
                result = subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=timeout,
                    cwd="/tmp" if not allow_sudo else None
                )
                stdout, stderr, return_code = result.stdout, result.stderr, result.returncode
            
            # Clean up
            os.unlink(temp_file_path)
            
            return {
                'success': True,
                'stdout': stdout,
                'stderr': stderr,
                'return_code': return_code,
                'filename': filename,
                'privileged': allow_sudo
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
                'filename': filename,
                'privileged': allow_sudo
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
                'filename': filename,
                'privileged': allow_sudo
            }


@app.route('/', methods=['GET'])
def index():
    """Health check endpoint."""
    return jsonify({
        'status': 'ok',
        'message': 'Privileged Bash Command Executor API',
        'user': getpass.getuser(),
        'sudo_available': os.path.exists('/usr/bin/sudo'),
        'endpoints': {
            'POST /execute': 'Execute a regular bash command',
            'POST /execute-privileged': 'Execute a privileged bash command (requires sudo)',
            'POST /execute-file': 'Execute a regular bash file',
            'POST /execute-file-privileged': 'Execute a privileged bash file',
            'GET /': 'This health check'
        }
    })


@app.route('/execute', methods=['POST'])
def execute_command():
    """Execute a regular bash command via POST request."""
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
        
        logger.info(f"Executing regular command: {command[:50]}...")
        
        result = PrivilegedCommandExecutor.execute_command(command, timeout, allow_sudo=False)
        
        status_code = 200 if result['success'] else 400
        return jsonify(result), status_code
        
    except Exception as e:
        logger.error(f"Error in execute_command endpoint: {e}")
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500


@app.route('/execute-privileged', methods=['POST'])
def execute_privileged_command():
    """Execute a privileged bash command via POST request."""
    try:
        data = request.get_json()
        
        if not data or 'command' not in data:
            return jsonify({
                'success': False,
                'error': 'Missing "command" field in request body'
            }), 400
        
        command = data['command']
        timeout = data.get('timeout', 30)
        sudo_password = data.get('sudo_password')
        
        # Validate timeout
        if not isinstance(timeout, int) or timeout <= 0 or timeout > 300:
            timeout = 30
        
        # Check if sudo password is required but not provided
        if REQUIRE_SUDO_PASSWORD and not sudo_password and 'sudo' in command.lower():
            return jsonify({
                'success': False,
                'error': 'sudo_password required for privileged commands'
            }), 400
        
        logger.info(f"Executing privileged command: {command[:50]}...")
        
        result = PrivilegedCommandExecutor.execute_command(
            command, timeout, allow_sudo=True, sudo_password=sudo_password
        )
        
        status_code = 200 if result['success'] else 400
        return jsonify(result), status_code
        
    except Exception as e:
        logger.error(f"Error in execute_privileged_command endpoint: {e}")
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500


@app.route('/execute-file', methods=['POST'])
def execute_file():
    """Execute a regular bash file via POST request."""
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
        
        logger.info(f"Executing regular bash file: {filename}")
        
        result = PrivilegedCommandExecutor.execute_bash_file(
            file_content, filename, timeout, allow_sudo=False
        )
        
        status_code = 200 if result['success'] else 400
        return jsonify(result), status_code
        
    except Exception as e:
        logger.error(f"Error in execute_file endpoint: {e}")
        return jsonify({
            'success': False,
            'error': f'Server error: {str(e)}'
        }), 500


@app.route('/execute-file-privileged', methods=['POST'])
def execute_file_privileged():
    """Execute a privileged bash file via POST request."""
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
        sudo_password = data.get('sudo_password')
        
        # Validate inputs
        if len(file_content) > MAX_FILE_SIZE:
            return jsonify({
                'success': False,
                'error': f'File too large. Max size: {MAX_FILE_SIZE} bytes'
            }), 400
        
        if not isinstance(timeout, int) or timeout <= 0 or timeout > 300:
            timeout = 30
        
        # Check if sudo password is required but not provided
        if REQUIRE_SUDO_PASSWORD and not sudo_password and 'sudo' in file_content.lower():
            return jsonify({
                'success': False,
                'error': 'sudo_password required for privileged scripts'
            }), 400
        
        logger.info(f"Executing privileged bash file: {filename}")
        
        result = PrivilegedCommandExecutor.execute_bash_file(
            file_content, filename, timeout, allow_sudo=True, sudo_password=sudo_password
        )
        
        status_code = 200 if result['success'] else 400
        return jsonify(result), status_code
        
    except Exception as e:
        logger.error(f"Error in execute_file_privileged endpoint: {e}")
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
    print("Starting Privileged Bash Command Executor API...")
    print("⚠️  WARNING: This server can execute privileged commands!")
    print("🔒 Security Notice: Only use in secure, trusted environments!")
    print(f"👤 Running as user: {getpass.getuser()}")
    print(f"🔑 Sudo available: {os.path.exists('/usr/bin/sudo')}")
    print("\nAvailable endpoints:")
    print("  GET  /                     - Health check")
    print("  POST /execute             - Execute regular bash command")
    print("  POST /execute-privileged  - Execute privileged bash command")
    print("  POST /execute-file        - Execute regular bash file")
    print("  POST /execute-file-privileged - Execute privileged bash file")
    print(f"\n🔒 Sudo password required: {REQUIRE_SUDO_PASSWORD}")
    print("\nServer running on http://localhost:5000")
    
    app.run(host='0.0.0.0', port=5000, debug=True)