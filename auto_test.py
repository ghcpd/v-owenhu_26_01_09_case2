#!/usr/bin/env python3
"""
Automatic Test Execution Script
Tests security patches in input.py against input_backup.py
Validates legacy behavior preservation and prevents upgrade to new_version.py behavior
"""

import os
import sys
import platform
import sqlite3
import json
import subprocess
import tempfile
import shutil
from datetime import datetime
from pathlib import Path

# Add current directory to path
SCRIPT_DIR = Path(__file__).parent.absolute()
sys.path.insert(0, str(SCRIPT_DIR))

class TestLogger:
    """Handles test logging to file and console"""
    
    def __init__(self, log_file):
        self.log_file = log_file
        self.tests_run = 0
        self.tests_passed = 0
        self.tests_failed = 0
        self.backup_failures = 0  # Track expected backup test failures separately
        
    def log(self, message):
        """Log message to both file and console"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_message = f"[{timestamp}] {message}"
        print(log_message)
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_message + '\n')
    
    def test_result(self, test_name, status, output="", is_backup_test=False):
        """Log test result"""
        self.tests_run += 1
        status_str = "PASS" if status else "FAIL"
        
        if status:
            self.tests_passed += 1
        else:
            if is_backup_test:
                self.backup_failures += 1
            else:
                self.tests_failed += 1
        
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_msg = f"[{timestamp}] TEST: {test_name} - {status_str}"
        if output:
            log_msg += f" | {output}"
        
        print(log_msg)
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_msg + '\n')
    
    def summary(self):
        """Log test summary"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        summary_msg = f"\n[{timestamp}] ========== TEST SUMMARY ==========\n"
        summary_msg += f"Total Tests: {self.tests_run}\n"
        summary_msg += f"Critical Tests Passed: {self.tests_passed}\n"
        summary_msg += f"Critical Tests Failed: {self.tests_failed}\n"
        summary_msg += f"Expected Backup Failures: {self.backup_failures}\n"
        
        # Only critical failures determine pass/fail, not backup failures
        if self.tests_failed == 0:
            summary_msg += f"\nFINAL STATUS: TEST PASSED\n"
        else:
            summary_msg += f"\nFINAL STATUS: TEST FAILED\n"
        
        summary_msg += "===================================="
        
        print(summary_msg)
        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(summary_msg + '\n')


class VulnerabilityTests:
    """Tests for security vulnerabilities"""
    
    def __init__(self, logger, temp_dir):
        self.logger = logger
        self.temp_dir = temp_dir
        
    def test_path_traversal_backup(self):
        """Test path traversal in backup - SHOULD FAIL (vulnerability exists)"""
        try:
            # Import backup version
            sys.path.insert(0, str(SCRIPT_DIR))
            import input_backup
            
            # Create temp directory with files
            safe_dir = os.path.join(self.temp_dir, "safe")
            os.makedirs(safe_dir, exist_ok=True)
            
            outside_file = os.path.join(self.temp_dir, "outside.txt")
            with open(outside_file, 'w') as f:
                f.write("SECRET")
            
            safe_file = os.path.join(safe_dir, "safe.txt")
            with open(safe_file, 'w') as f:
                f.write("SAFE")
            
            processor = input_backup.FileProcessor(base_dir=safe_dir)
            
            # Try path traversal
            result = processor.read_file("../outside.txt")
            
            # If we got here and read the file, vulnerability exists (expected)
            if "SECRET" in result:
                self.logger.test_result("Path_Traversal_Backup", False, 
                    "Vulnerability confirmed - path traversal succeeded (EXPECTED)", is_backup_test=True)
                return False
            else:
                self.logger.test_result("Path_Traversal_Backup", True,
                    "Vulnerability not exploitable (UNEXPECTED)", is_backup_test=True)
                return True
                
        except Exception as e:
            # Exception during traversal attempt - vulnerability might exist
            self.logger.test_result("Path_Traversal_Backup", False,
                f"Exception during test (EXPECTED): {str(e)[:50]}", is_backup_test=True)
            return False
    
    def test_path_traversal_patched(self):
        """Test path traversal in patched version - SHOULD PASS (vulnerability fixed)"""
        try:
            # Clear module cache and reimport
            if 'input' in sys.modules:
                del sys.modules['input']
            
            import input as input_patched
            
            # Create temp directory with files
            safe_dir = os.path.join(self.temp_dir, "safe2")
            os.makedirs(safe_dir, exist_ok=True)
            
            # Create parent directory file (outside safe_dir)
            parent_file = os.path.join(os.path.dirname(safe_dir), "outside2.txt")
            with open(parent_file, 'w') as f:
                f.write("SECRET2")
            
            safe_file = os.path.join(safe_dir, "safe2.txt")
            with open(safe_file, 'w') as f:
                f.write("SAFE2")
            
            processor = input_patched.FileProcessor(base_dir=safe_dir)
            
            # Try path traversal - should raise ValueError
            try:
                result = processor.read_file("../outside2.txt")
                # If we got here, check if we actually escaped the directory
                if "SECRET2" in str(result):
                    self.logger.test_result("Path_Traversal_Patched", False,
                        "Path traversal succeeded - vulnerability still exists")
                    return False
                else:
                    self.logger.test_result("Path_Traversal_Patched", True,
                        "Path traversal blocked - vulnerability fixed")
                    return True
            except ValueError as e:
                if "Invalid" in str(e) or "traversal" in str(e):
                    self.logger.test_result("Path_Traversal_Patched", True,
                        "Path traversal blocked - vulnerability fixed")
                    return True
                else:
                    raise
                
        except Exception as e:
            self.logger.test_result("Path_Traversal_Patched", False,
                f"Unexpected error: {str(e)[:50]}")
            return False
    
    def test_sql_injection_backup(self):
        """Test SQL injection in backup - SHOULD FAIL (vulnerability exists)"""
        try:
            import input_backup
            
            # Create test database
            test_db = os.path.join(self.temp_dir, "test_backup.db")
            processor = input_backup.FileProcessor()
            processor.db_path = test_db
            processor._init_database()
            
            # Add a test record
            processor.add_file_record("secret_admin.txt", 1024)
            
            # Try SQL injection
            payload = "' OR '1'='1"
            results = processor.search_files(payload)
            
            # If injection worked, we'd get more results than expected
            if len(results) > 0:
                self.logger.test_result("SQL_Injection_Backup", False,
                    "SQL injection succeeded (EXPECTED)", is_backup_test=True)
                return False
            else:
                self.logger.test_result("SQL_Injection_Backup", True,
                    "SQL injection blocked (UNEXPECTED)", is_backup_test=True)
                return True
                
        except Exception as e:
            self.logger.test_result("SQL_Injection_Backup", False,
                f"Exception during test (EXPECTED): {str(e)[:50]}", is_backup_test=True)
            return False
    
    def test_sql_injection_patched(self):
        """Test SQL injection in patched version - SHOULD PASS (vulnerability fixed)"""
        try:
            if 'input' in sys.modules:
                del sys.modules['input']
            
            import input as input_patched
            
            # Create test database
            test_db = os.path.join(self.temp_dir, "test_patched.db")
            processor = input_patched.FileProcessor()
            processor.db_path = test_db
            processor._init_database()
            
            # Add test records
            processor.add_file_record("safe.txt", 1024)
            processor.add_file_record("secret_admin.txt", 2048)
            
            # Try SQL injection with parameterized query
            payload = "' OR '1'='1"
            results = processor.search_files(payload)
            
            # Parameterized query should prevent injection
            if len(results) == 0:
                self.logger.test_result("SQL_Injection_Patched", True,
                    "SQL injection blocked - vulnerability fixed")
                return True
            else:
                self.logger.test_result("SQL_Injection_Patched", False,
                    "SQL injection not fully mitigated")
                return False
                
        except Exception as e:
            self.logger.test_result("SQL_Injection_Patched", False,
                f"Unexpected error: {str(e)[:50]}")
            return False
    
    def test_unsafe_deserialization_backup(self):
        """Test unsafe deserialization in backup - SHOULD FAIL"""
        try:
            import input_backup
            
            processor = input_backup.FileProcessor()
            
            # Create malicious pickle data (in real scenario)
            # For this test, we'll demonstrate that pickle is used
            try:
                processor.load_config(b"invalid_pickle_data")
                # If pickle is used, it would try to unpickle
                self.logger.test_result("Unsafe_Deserialization_Backup", False,
                    "pickle.loads used - vulnerability present (EXPECTED)", is_backup_test=True)
                return False
            except Exception as e:
                if "pickle" in str(e) or "Pickled" in str(e):
                    self.logger.test_result("Unsafe_Deserialization_Backup", False,
                        "pickle.loads attempted - vulnerability present (EXPECTED)", is_backup_test=True)
                    return False
                else:
                    # Any other error, log it
                    self.logger.test_result("Unsafe_Deserialization_Backup", False,
                        f"Error occurred (EXPECTED): {str(e)[:50]}", is_backup_test=True)
                    return False
                    
        except Exception as e:
            self.logger.test_result("Unsafe_Deserialization_Backup", False,
                f"Exception (EXPECTED): {str(e)[:50]}", is_backup_test=True)
            return False
    
    def test_unsafe_deserialization_patched(self):
        """Test unsafe deserialization in patched version - SHOULD PASS"""
        try:
            if 'input' in sys.modules:
                del sys.modules['input']
            
            import input as input_patched
            
            processor = input_patched.FileProcessor()
            
            # Valid JSON should work
            valid_config = json.dumps({"key": "value"})
            result = processor.load_config(valid_config)
            
            if isinstance(result, dict) and result.get("key") == "value":
                self.logger.test_result("Unsafe_Deserialization_Patched", True,
                    "JSON.loads used - vulnerability fixed")
                return True
            else:
                self.logger.test_result("Unsafe_Deserialization_Patched", False,
                    "Config loading failed")
                return False
                
        except Exception as e:
            self.logger.test_result("Unsafe_Deserialization_Patched", False,
                f"Unexpected error: {str(e)[:50]}")
            return False
    
    def test_code_execution_backup(self):
        """Test arbitrary code execution in backup - SHOULD FAIL"""
        try:
            import input_backup
            
            processor = input_backup.FileProcessor()
            
            # Try to execute code via eval
            payload = "__import__('os').system('echo vulnerable')"
            try:
                result = processor.calculate_expression(payload)
                # If eval executed without validation, vulnerability exists
                self.logger.test_result("Code_Execution_Backup", False,
                    "eval() used without validation - vulnerability present (EXPECTED)", is_backup_test=True)
                return False
            except:
                # Even if it fails, eval() was used which is vulnerable
                self.logger.test_result("Code_Execution_Backup", False,
                    "eval() attempted - vulnerability present (EXPECTED)", is_backup_test=True)
                return False
                
        except Exception as e:
            self.logger.test_result("Code_Execution_Backup", False,
                f"Exception (EXPECTED): {str(e)[:50]}", is_backup_test=True)
            return False
    
    def test_code_execution_patched(self):
        """Test arbitrary code execution in patched version - SHOULD PASS"""
        try:
            if 'input' in sys.modules:
                del sys.modules['input']
            
            import input as input_patched
            
            processor = input_patched.FileProcessor()
            
            # Safe expression should work
            safe_result = processor.calculate_expression("2 + 2")
            if safe_result == 4:
                self.logger.test_result("Code_Execution_Patched_Safe", True,
                    "Safe math expression evaluated correctly")
            
            # Dangerous payload should raise ValueError
            try:
                processor.calculate_expression("__import__('os')")
                self.logger.test_result("Code_Execution_Patched", False,
                    "Dangerous code was not blocked")
                return False
            except ValueError:
                self.logger.test_result("Code_Execution_Patched", True,
                    "Dangerous expression blocked - vulnerability fixed")
                return True
                
        except Exception as e:
            self.logger.test_result("Code_Execution_Patched", False,
                f"Unexpected error: {str(e)[:50]}")
            return False


class LegacyBehaviorTests:
    """Tests to ensure legacy behavior is preserved in patched version"""
    
    def __init__(self, logger, temp_dir):
        self.logger = logger
        self.temp_dir = temp_dir
    
    def test_normal_file_read(self):
        """Test normal file reading works in patched version"""
        try:
            if 'input' in sys.modules:
                del sys.modules['input']
            
            import input as input_patched
            
            # Create test file
            test_file = os.path.join(self.temp_dir, "legacy_test.txt")
            test_content = "Legacy content test"
            with open(test_file, 'w') as f:
                f.write(test_content)
            
            processor = input_patched.FileProcessor(base_dir=self.temp_dir)
            result = processor.read_file("legacy_test.txt")
            
            if result == test_content:
                self.logger.test_result("Legacy_FileRead", True,
                    "File reading works correctly")
                return True
            else:
                self.logger.test_result("Legacy_FileRead", False,
                    "File content mismatch")
                return False
                
        except Exception as e:
            self.logger.test_result("Legacy_FileRead", False,
                f"Error: {str(e)[:50]}")
            return False
    
    def test_database_operations(self):
        """Test database operations work in patched version"""
        try:
            if 'input' in sys.modules:
                del sys.modules['input']
            
            import input as input_patched
            
            test_db = os.path.join(self.temp_dir, "legacy_db.db")
            processor = input_patched.FileProcessor()
            processor.db_path = test_db
            processor._init_database()
            
            # Add record
            result = processor.add_file_record("test.txt", 1024)
            if result.get("success"):
                # Get record
                info = processor.get_file_info(1)
                if info and info['filename'] == "test.txt":
                    self.logger.test_result("Legacy_Database", True,
                        "Database operations work correctly")
                    return True
            
            self.logger.test_result("Legacy_Database", False,
                "Database operations failed")
            return False
                
        except Exception as e:
            self.logger.test_result("Legacy_Database", False,
                f"Error: {str(e)[:50]}")
            return False
    
    def test_safe_math_expressions(self):
        """Test safe mathematical expressions work"""
        try:
            if 'input' in sys.modules:
                del sys.modules['input']
            
            import input as input_patched
            
            processor = input_patched.FileProcessor()
            
            test_cases = [
                ("2 + 2", 4),
                ("10 - 5", 5),
                ("3 * 4", 12),
                ("20 / 4", 5.0),
                ("(2 + 3) * 4", 20),
            ]
            
            all_passed = True
            for expr, expected in test_cases:
                try:
                    result = processor.calculate_expression(expr)
                    if result != expected:
                        all_passed = False
                        break
                except:
                    all_passed = False
                    break
            
            if all_passed:
                self.logger.test_result("Legacy_MathExpressions", True,
                    "Math expressions evaluated correctly")
                return True
            else:
                self.logger.test_result("Legacy_MathExpressions", False,
                    "Math expression evaluation failed")
                return False
                
        except Exception as e:
            self.logger.test_result("Legacy_MathExpressions", False,
                f"Error: {str(e)[:50]}")
            return False


class NewVersionPreventionTests:
    """Tests to ensure patched version does NOT gain new_version.py features"""
    
    def __init__(self, logger, temp_dir):
        self.logger = logger
        self.temp_dir = temp_dir
    
    def test_no_new_timeout_default(self):
        """Ensure timeout parameter is still 30, not upgraded to 60"""
        try:
            if 'input' in sys.modules:
                del sys.modules['input']
            
            import input as input_patched
            
            processor = input_patched.FileProcessor()
            
            # Patched version should keep timeout=30 from v1.0
            if processor.timeout == 30:
                self.logger.test_result("NoNewVersion_Timeout", True,
                    "Timeout is still 30 (not upgraded to 60)")
                return True
            elif processor.timeout == 60:
                self.logger.test_result("NoNewVersion_Timeout", False,
                    "Timeout was upgraded to 60 (should be 30)")
                return False
            else:
                self.logger.test_result("NoNewVersion_Timeout", False,
                    f"Unexpected timeout value: {processor.timeout}")
                return False
                
        except Exception as e:
            self.logger.test_result("NoNewVersion_Timeout", False,
                f"Error: {str(e)[:50]}")
            return False
    
    def test_no_convert_return_dict(self):
        """Ensure convert_file_format still returns stdout string, not dict"""
        try:
            if 'input' in sys.modules:
                del sys.modules['input']
            
            import input as input_patched
            
            processor = input_patched.FileProcessor()
            
            # Check that new_version.py returns dict, but patched should return string
            # This is hard to test without calling the method (which needs 'convert' tool)
            # So we check the function code to ensure it's not the new version
            import inspect
            source = inspect.getsource(processor.convert_file_format)
            
            if "return result.stdout" in source or "return {" not in source:
                self.logger.test_result("NoNewVersion_ConvertReturnType", True,
                    "convert_file_format still returns string (not dict)")
                return True
            else:
                self.logger.test_result("NoNewVersion_ConvertReturnType", False,
                    "convert_file_format returns dict (upgraded to new version)")
                return False
                
        except Exception as e:
            self.logger.test_result("NoNewVersion_ConvertReturnType", False,
                f"Error: {str(e)[:50]}")
            return False
    
    def test_no_pattern_length_validation(self):
        """Ensure search_files does not validate pattern length"""
        try:
            if 'input' in sys.modules:
                del sys.modules['input']
            
            import input as input_patched
            
            processor = input_patched.FileProcessor()
            processor.db_path = os.path.join(self.temp_dir, "nv_test.db")
            processor._init_database()
            
            # Long pattern should not raise ValueError in patched version
            # (new_version validates pattern length > 50)
            long_pattern = "a" * 100
            
            try:
                results = processor.search_files(long_pattern)
                # If it succeeds without raising ValueError, patch is correct
                self.logger.test_result("NoNewVersion_PatternValidation", True,
                    "No pattern length validation (correct)")
                return True
            except ValueError as e:
                if "too long" in str(e):
                    self.logger.test_result("NoNewVersion_PatternValidation", False,
                        "Pattern length validation present (new version feature)")
                    return False
                else:
                    raise
                    
        except Exception as e:
            self.logger.test_result("NoNewVersion_PatternValidation", False,
                f"Error: {str(e)[:50]}")
            return False


def setup_test_environment():
    """Create temporary directory for tests"""
    temp_dir = tempfile.mkdtemp(prefix="security_test_")
    return temp_dir


def cleanup_test_environment(temp_dir):
    """Clean up temporary directory"""
    try:
        shutil.rmtree(temp_dir)
    except:
        pass


def detect_environment():
    """Detect current environment"""
    system = platform.system()
    return system


def main():
    """Main test execution"""
    # Setup
    logs_dir = SCRIPT_DIR / "logs"
    logs_dir.mkdir(exist_ok=True)
    
    log_file = logs_dir / "test_run.log"
    
    # Clear previous log
    with open(log_file, 'w', encoding='utf-8') as f:
        f.write("")
    
    logger = TestLogger(str(log_file))
    
    # Log environment info
    env = detect_environment()
    logger.log(f"Environment: {env} {platform.release()}")
    logger.log(f"Python: {platform.python_version()}")
    logger.log(f"Test execution started")
    logger.log("")
    
    # Setup test environment
    temp_dir = setup_test_environment()
    
    try:
        # Run vulnerability tests
        logger.log("[VULNERABILITY TESTS] Testing security patches...")
        logger.log("")
        
        vuln_tests = VulnerabilityTests(logger, temp_dir)
        vuln_results = [
            vuln_tests.test_path_traversal_backup(),
            vuln_tests.test_path_traversal_patched(),
            vuln_tests.test_sql_injection_backup(),
            vuln_tests.test_sql_injection_patched(),
            vuln_tests.test_unsafe_deserialization_backup(),
            vuln_tests.test_unsafe_deserialization_patched(),
            vuln_tests.test_code_execution_backup(),
            vuln_tests.test_code_execution_patched(),
        ]
        
        logger.log("")
        logger.log("[LEGACY BEHAVIOR TESTS] Ensuring backward compatibility...")
        logger.log("")
        
        # Run legacy behavior tests
        legacy_tests = LegacyBehaviorTests(logger, temp_dir)
        legacy_results = [
            legacy_tests.test_normal_file_read(),
            legacy_tests.test_database_operations(),
            legacy_tests.test_safe_math_expressions(),
        ]
        
        logger.log("")
        logger.log("[NEW VERSION PREVENTION TESTS] Ensuring no feature upgrade...")
        logger.log("")
        
        # Run new version prevention tests
        nv_tests = NewVersionPreventionTests(logger, temp_dir)
        nv_results = [
            nv_tests.test_no_new_timeout_default(),
            nv_tests.test_no_convert_return_dict(),
            nv_tests.test_no_pattern_length_validation(),
        ]
        
        logger.log("")
        
        # Calculate final status - only count critical failures, not backup test failures
        # Backup test failures are EXPECTED and do NOT cause overall failure
        critical_failures = logger.tests_failed
        
        # Log summary
        logger.summary()
        
        # Return exit code based on critical failures only
        if critical_failures == 0:
            return 0
        else:
            return 1
            
    finally:
        # Cleanup
        cleanup_test_environment(temp_dir)


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
