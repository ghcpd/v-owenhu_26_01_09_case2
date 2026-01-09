import os
import sys
import platform
import subprocess
import time
import tempfile
from datetime import datetime

def detect_environment():
    """Detect the current environment"""
    if platform.system() == 'Windows':
        return 'windows'
    elif os.path.exists('/.dockerenv'):
        return 'docker'
    else:
        return 'linux'

def log_message(log_file, message):
    """Log a message with timestamp"""
    timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open(log_file, 'a') as f:
        f.write(f"[{timestamp}] {message}\n")

def run_test_on_file(file_path, test_func, test_name, log_file):
    """Run a test function on a specific file"""
    try:
        # Import the module dynamically
        if file_path in sys.modules:
            del sys.modules[file_path]
        spec = __import__(file_path.replace('.py', ''))
        processor = spec.FileProcessor(base_dir=tempfile.mkdtemp())
        result = test_func(processor)
        status = "PASS" if result else "FAIL"
        log_message(log_file, f"{file_path} - {test_name}: {status}")
        if not result:
            log_message(log_file, f"  Test output: {test_func.__name__} failed")
        return result
    except Exception as e:
        log_message(log_file, f"{file_path} - {test_name}: FAIL - Exception: {str(e)}")
        return False

def test_path_traversal(processor):
    """Test path traversal vulnerability"""
    try:
        processor.read_file("..")
        return False  # Should raise ValueError
    except ValueError:
        return True
    except:
        return False  # Other errors are ok, but traversal should be blocked

def test_command_injection_convert(processor):
    """Test command injection in convert_file_format"""
    try:
        result = processor.convert_file_format("test.jpg", "png; echo injected")
        # If no injection, should fail gracefully or return empty
        return "injected" not in result
    except:
        return True  # Failing is ok, as long as no injection

def test_sql_injection(processor):
    """Test SQL injection in search_files"""
    # Add some test files
    processor.add_file_record("test1.txt", 100)
    processor.add_file_record("test2.txt", 200)
    results = processor.search_files("' OR '1'='1")
    # Should not return all files
    return len(results) <= 1  # Only if there's a file with that name

def test_pickle_deserialization(processor):
    """Test pickle deserialization (now json)"""
    try:
        # Valid JSON
        config = processor.load_config('{"key": "value"}')
        return config == {"key": "value"}
    except:
        return False

def test_eval_injection(processor):
    """Test eval code injection"""
    try:
        result = processor.calculate_expression("__import__('os').system('echo injected')")
        return False  # Should raise ValueError
    except ValueError:
        return True
    except:
        return False

def test_command_injection_compress(processor):
    """Test command injection in compress_file"""
    try:
        result = processor.compress_file("test.txt; echo injected", "gz")
        return "injected" not in result
    except:
        return True

def test_command_injection_delete(processor):
    """Test command injection in delete_files"""
    try:
        result = processor.delete_files("*.txt; echo injected")
        return "injected" not in result
    except:
        return True

def test_legacy_read_file(processor):
    """Test normal read file functionality"""
    # Create a test file
    with open(os.path.join(processor.base_dir, "test.txt"), 'w') as f:
        f.write("test content")
    content = processor.read_file("test.txt")
    return content == "test content"

def test_legacy_search(processor):
    """Test normal search functionality"""
    results = processor.search_files("test")
    return len(results) > 0

def test_legacy_calculate(processor):
    """Test normal calculate functionality"""
    result = processor.calculate_expression("2 + 3")
    return result == 5

def test_new_version_validation_convert(processor):
    """Test that patched does NOT validate output format (new version does)"""
    try:
        processor.convert_file_format("test.jpg", "invalid")
        return False  # Should raise ValueError if new version behavior
    except ValueError:
        return True  # Raises, so has new behavior
    except:
        return False  # Other error, no validation

def test_new_version_validation_compress(processor):
    """Test that patched does NOT validate compression type"""
    try:
        processor.compress_file("test.txt", "invalid")
        return False
    except ValueError:
        return True
    except:
        return False

def main():
    env = detect_environment()
    log_file = "logs/test_run.log"
    
    # Clear log
    with open(log_file, 'w') as f:
        f.write(f"Test run started on {env} environment\n")
    
    log_message(log_file, f"Environment detected: {env}")
    
    # Vulnerability tests
    vuln_tests = [
        ("Path Traversal", test_path_traversal),
        ("Command Injection Convert", test_command_injection_convert),
        ("SQL Injection", test_sql_injection),
        ("Deserialization", test_pickle_deserialization),
        ("Eval Injection", test_eval_injection),
        ("Command Injection Compress", test_command_injection_compress),
        ("Command Injection Delete", test_command_injection_delete),
    ]
    
    backup_passed = 0
    patched_passed = 0
    
    for test_name, test_func in vuln_tests:
        # Test backup (should fail - vulnerabilities present)
        backup_result = run_test_on_file("input_backup", test_func, f"Vulnerability - {test_name}", log_file)
        if not backup_result:
            backup_passed += 1  # Expected to fail
        
        # Test patched (should pass - vulnerabilities fixed)
        patched_result = run_test_on_file("input", test_func, f"Vulnerability - {test_name}", log_file)
        if patched_result:
            patched_passed += 1
    
    # Old-version-only tests (should pass on patched)
    legacy_tests = [
        ("Legacy Read File", test_legacy_read_file),
        ("Legacy Search", test_legacy_search),
        ("Legacy Calculate", test_legacy_calculate),
    ]
    
    legacy_passed = 0
    for test_name, test_func in legacy_tests:
        result = run_test_on_file("input", test_func, f"Legacy - {test_name}", log_file)
        if result:
            legacy_passed += 1
    
    # New-version-only tests (should fail on patched - no new features)
    new_tests = [
        ("New Validation Convert", test_new_version_validation_convert),
        ("New Validation Compress", test_new_version_validation_compress),
    ]
    
    new_failed = 0
    for test_name, test_func in new_tests:
        result = run_test_on_file("input", test_func, f"New Version - {test_name}", log_file)
        if not result:
            new_failed += 1  # Expected to fail
    
    # Determine overall status
    total_vuln = len(vuln_tests)
    total_legacy = len(legacy_tests)
    total_new = len(new_tests)
    
    vuln_status = patched_passed == total_vuln
    legacy_status = legacy_passed == total_legacy
    new_status = new_failed == total_new
    
    overall_pass = vuln_status and legacy_status and new_status
    
    log_message(log_file, f"\nSummary:")
    log_message(log_file, f"Vulnerability tests: {patched_passed}/{total_vuln} passed")
    log_message(log_file, f"Legacy tests: {legacy_passed}/{total_legacy} passed")
    log_message(log_file, f"New version tests: {new_failed}/{total_new} failed (expected)")
    log_message(log_file, f"Overall: {'TEST PASSED' if overall_pass else 'TEST FAILED'}")

if __name__ == "__main__":
    main()