# Bash Command Executor

A Flask web application that allows you to execute bash commands and bash files via HTTP POST requests.

## Features

- Execute bash commands via POST requests
- Execute bash script files via POST requests
- Basic security measures (command sanitization, timeouts, file size limits)
- JSON API responses
- Configurable execution timeouts
- Comprehensive logging

## Installation

1. Clone the repository or download the source code
2. Install the dependencies:

```bash
pip install -r requirements.txt
```

Or install in development mode:

```bash
pip install -e .
```

## Usage

### Starting the Server

```bash
python cypher/app.py
```

The server will start on `http://localhost:5000`

### API Endpoints

#### 1. Health Check

- **URL**: `GET /`
- **Description**: Check if the server is running

#### 2. Execute Bash Command

- **URL**: `POST /execute`
- **Content-Type**: `application/json`
- **Body**:
  ```json
  {
    "command": "echo 'Hello World'",
    "timeout": 30
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "stdout": "Hello World\n",
    "stderr": "",
    "return_code": 0,
    "command": "echo 'Hello World'"
  }
  ```

#### 3. Execute Bash File

- **URL**: `POST /execute-file`
- **Content-Type**: `application/json`
- **Body**:
  ```json
  {
    "content": "#!/bin/bash\necho 'Hello from script'\ndate",
    "filename": "myscript.sh",
    "timeout": 30
  }
  ```
- **Response**:
  ```json
  {
    "success": true,
    "stdout": "Hello from script\nThu Sep 18 18:21:00 UTC 2025\n",
    "stderr": "",
    "return_code": 0,
    "filename": "myscript.sh"
  }
  ```

## Examples

### Using curl

Execute a simple command:

```bash
curl -X POST http://localhost:5000/execute \
  -H "Content-Type: application/json" \
  -d '{"command": "ls -la /tmp"}'
```

Execute a bash script:

```bash
curl -X POST http://localhost:5000/execute-file \
  -H "Content-Type: application/json" \
  -d '{
    "content": "#!/bin/bash\necho \"Starting process...\"\nsleep 2\necho \"Process completed!\"",
    "filename": "test.sh"
  }'
```

### Using Python requests

```python
import requests
import json

# Execute command
response = requests.post('http://localhost:5000/execute',
    json={'command': 'whoami'})
print(response.json())

# Execute script
script_content = """#!/bin/bash
echo "System info:"
uname -a
df -h /
"""

response = requests.post('http://localhost:5000/execute-file',
    json={
        'content': script_content,
        'filename': 'sysinfo.sh'
    })
print(response.json())
```

## Security Considerations

This application includes basic security measures:

- Command sanitization to prevent dangerous operations
- Command length limits
- Execution timeouts
- File size limits for scripts
- Execution in safe directories

**WARNING**: This tool allows arbitrary command execution and should only be used in trusted environments. Do not expose this service to untrusted networks or users.

## Configuration

You can modify these settings in `cypher/app.py`:

- `MAX_COMMAND_LENGTH`: Maximum allowed command length (default: 1000)
- `MAX_FILE_SIZE`: Maximum bash file size (default: 1MB)
- Default timeout: 30 seconds (configurable per request)

## Development

Install in development mode:

```bash
pip install -e ".[dev]"
```

Run tests:

```bash
pytest
```

## License

MIT License
