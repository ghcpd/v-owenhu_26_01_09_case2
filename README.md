# Security Patch Backport for File Processing Service

This repository contains a backported security patch for the File Processing Service (input.py), based on fixes from version 2.0 (new_version.py).

## Generated Files

- `input.py`: Original version 1.0 with security fixes backported
- `input_backup.py`: Exact copy of the original input.py before patching
- `new_version.py`: Reference version 2.0 with security fixes
- `report.json`: Detailed report of all backported security fixes
- `requirements.txt`: Python dependencies (all built-in)
- `Dockerfile`: Container setup for testing
- `setup.sh`: Environment setup script for Linux/macOS
- `run_test.sh`: Test runner script for Linux/macOS
- `run_test.bat`: Test runner script for Windows
- `auto_test.py`: Automated test execution script
- `logs/test_run.log`: Test execution logs

## Setup Instructions

### Option 1: Local Setup

#### Windows
1. Ensure Python 3.x is installed
2. Run `pip install -r requirements.txt`
3. Run tests: `run_test.bat`

#### Linux/macOS
1. Ensure Python 3.x is installed
2. Run `chmod +x setup.sh && ./setup.sh`
3. Run tests: `chmod +x run_test.sh && ./run_test.sh`

### Option 2: Docker Setup
1. Build container: `docker build -t file-processor .`
2. Run container: `docker run file-processor`
3. For testing, mount the directory: `docker run -v $(pwd):/app file-processor python auto_test.py`

## Running Tests

### Automatic Testing
Run `python auto_test.py` or use the platform-specific scripts:
- Linux/macOS: `./run_test.sh`
- Windows: `run_test.bat`

The script automatically detects the environment and runs all test types.

### Manual Testing
You can run individual test components:

```bash
# Run vulnerability tests
python -c "from auto_test import *; main()"

# Check logs
cat logs/test_run.log
```

## Test Types

### 1. Vulnerability Tests
- **input_backup.py**: MUST FAIL (demonstrates vulnerabilities exist)
- **patched input.py**: MUST PASS (vulnerabilities fixed)
- Tests for: Path Traversal, Command Injection, SQL Injection, Deserialization, Code Injection

### 2. Old-Version-Only Tests
- **patched input.py**: MUST PASS
- Validates legacy functionality is preserved
- Tests normal operations: file reading, searching, calculation

### 3. New-Version-Only Tests
- **patched input.py**: MUST FAIL
- Ensures no new-version features were accidentally added
- Tests for features absent in version 1.0

## Interpreting Results

Check `logs/test_run.log` for detailed results. The final line shows:
- `TEST PASSED`: All security fixes applied correctly, legacy behavior preserved
- `TEST FAILED`: Issues with patching or legacy compatibility

Each test includes timestamp, file name, test name, and status.

## Backported Security Fixes

### 1. Path Traversal (read_file)
- **Issue**: Direct path concatenation allowed `../../../` access
- **Fix**: Added filename sanitization and path validation
- **Legacy Preservation**: Still reads from uploads directory, same API

### 2. Command Injection (convert_file_format)
- **Issue**: Shell command string execution with user input
- **Fix**: Use argument lists with `shell=False`
- **Legacy Preservation**: Still calls external convert tool

### 3. SQL Injection (search_files)
- **Issue**: String formatting in SQL queries
- **Fix**: Parameterized queries
- **Legacy Preservation**: Same search functionality

### 4. Arbitrary Code Execution (load_config)
- **Issue**: `pickle.loads` deserialization
- **Fix**: `json.loads` with bytes handling
- **Legacy Preservation**: Same config loading API

### 5. Code Injection (calculate_expression)
- **Issue**: Direct `eval()` on user input
- **Fix**: AST-based safe evaluation
- **Legacy Preservation**: Still evaluates math expressions

### 6. Command Injection (compress_file)
- **Issue**: Shell command string execution
- **Fix**: Argument lists with `shell=False`
- **Legacy Preservation**: Same compression behavior

### 7. Command Injection (delete_files)
- **Issue**: Shell command string execution
- **Fix**: Python `glob` and `os.remove`
- **Legacy Preservation**: Same deletion functionality

All fixes are minimal and localized, preserving version 1.0 behavior while closing security vulnerabilities.