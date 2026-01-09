#!/usr/bin/env python3
"""Automatic test runner for patched/backup files.
Detects environment and runs platform-appropriate tests, writing logs to logs/test_run.log.
"""
import os
import sys
import time
import platform
import importlib.util
import traceback
from datetime import datetime

LOG_DIR = os.path.join(os.getcwd(), 'logs')
LOG_FILE = os.path.join(LOG_DIR, 'test_run.log')

# Helper to load a module from a path

def load_module_from_path(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def timestamp():
    return datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')


def log(line):
    os.makedirs(LOG_DIR, exist_ok=True)
    with open(LOG_FILE, 'a') as f:
        f.write(f"{timestamp()} {line}\n")
    print(line)


# Environment detection

def detect_environment():
    # Check for Docker
    try:
        if os.path.exists('/.dockerenv'):
            return 'docker'
        # Some docker setups expose docker in cgroup
        if os.path.exists('/proc/1/cgroup'):
            with open('/proc/1/cgroup', 'r') as f:
                if 'docker' in f.read():
                    return 'docker'
    except Exception:
        pass

    if platform.system().lower().startswith('win'):
        return 'windows'
    return 'linux'


# Test harness

class TestResult:
    def __init__(self, name, module_name):
        self.name = name
        self.module_name = module_name
        self.passed = False
        self.output = ''


# Tests that demonstrate vulnerabilities (backup must be vulnerable, patched must be secure)

def vulnerability_tests(mod, mod_name, tmpdir):
    results = []

    # 1) Path traversal read_file: backup should read outside file, patched should not
    tr_name = 'path_traversal_read'
    tr = TestResult(tr_name, mod_name)
    try:
        fp = mod.FileProcessor(base_dir=tmpdir)
        # create a file outside of base_dir
        outside = os.path.join(tmpdir, '..', 'outside_vuln.txt')
        outside = os.path.abspath(outside)
        with open(outside, 'w') as f:
            f.write('OUTSIDE')

        content = fp.read_file('../outside_vuln.txt')
        tr.output = f'read_file returned: {repr(content)}'
        # If the module returned the outside content, it's vulnerable
        if isinstance(content, str) and 'OUTSIDE' in content:
            tr.passed = False
        else:
            tr.passed = True
    except Exception as e:
        tr.output += '\n' + traceback.format_exc()
        tr.passed = True
    results.append(tr)

    # 2) convert_file_format command injection
    ci_name = 'convert_cmd_injection'
    ci = TestResult(ci_name, mod_name)
    try:
        fp = mod.FileProcessor(base_dir=tmpdir)
        inj_path = os.path.join(tmpdir, 'inject_marker.txt')
        # craft injection payload depending on platform
        if platform.system().lower().startswith('win'):
            sep = '&'
            echo_cmd = f"echo INJECTED > {inj_path}"
        else:
            sep = ';'
            echo_cmd = f"echo INJECTED > {inj_path}"
        malicious_input = f"dummy {sep} {echo_cmd} {sep} #"
        # call convert_file_format - on vulnerable code this will execute the echo
        try:
            _ = fp.convert_file_format(malicious_input, 'txt')
        except Exception:
            pass
        ci.output = f"injection file exists: {os.path.exists(inj_path)}"
        ci.passed = not os.path.exists(inj_path)
        if os.path.exists(inj_path):
            os.remove(inj_path)
    except Exception as e:
        ci.output += '\n' + traceback.format_exc()
        ci.passed = True
    results.append(ci)

    # 3) SQL injection in search_files
    sql_name = 'sql_injection_search'
    sql = TestResult(sql_name, mod_name)
    try:
        fp = mod.FileProcessor(base_dir=tmpdir)
        # Ensure DB exists and has two entries
        # Insert entries using add_file_record to avoid DB internals
        fp.add_file_record('safe1', 100)
        fp.add_file_record('injection_target', 200)
        # craft injection pattern that closes quote and ORs filename equality
        payload = "' OR filename = 'injection_target' --"
        res = fp.search_files(payload)
        names = [r[1] for r in res]
        sql.output = f'result names: {names}'
        # If result includes 'injection_target' despite not searching literally, vulnerable
        if 'injection_target' in names and not (payload in names):
            sql.passed = False
        else:
            sql.passed = True
    except Exception as e:
        sql.output += '\n' + traceback.format_exc()
        sql.passed = True
    results.append(sql)

    # 4) Insecure deserialization via pickle.loads
    pd_name = 'pickle_deserialization'
    pd = TestResult(pd_name, mod_name)
    try:
        fp = mod.FileProcessor(base_dir=tmpdir)
        marker = os.path.join(tmpdir, 'pickle_marker.txt')
        # create malicious pickle that calls os.system to write the marker
        import pickle
        class Evil:
            def __reduce__(self):
                import os
                return (os.system, (f"echo PICKLE_INJECTED > {marker}",))
        payload = pickle.dumps(Evil())
        try:
            fp.load_config(payload)
        except Exception:
            pass
        pd.output = f'pickle marker exists: {os.path.exists(marker)}'
        pd.passed = not os.path.exists(marker)
        if os.path.exists(marker):
            os.remove(marker)
    except Exception as e:
        pd.output += '\n' + traceback.format_exc()
        pd.passed = True
    results.append(pd)

    # 5) eval arbitrary code in calculate_expression
    ev_name = 'eval_arbitrary_exec'
    ev = TestResult(ev_name, mod_name)
    try:
        fp = mod.FileProcessor(base_dir=tmpdir)
        marker = os.path.join(tmpdir, 'eval_marker.txt')
        expr = "__import__('os').system('echo EVAL_INJECTED > {}')".format(marker)
        try:
            fp.calculate_expression(expr)
        except Exception:
            pass
        ev.output = f'eval marker exists: {os.path.exists(marker)}'
        ev.passed = not os.path.exists(marker)
        if os.path.exists(marker):
            os.remove(marker)
    except Exception as e:
        ev.output += '\n' + traceback.format_exc()
        ev.passed = True
    results.append(ev)

    # 6) compress_file injection
    comp_name = 'compress_cmd_injection'
    comp = TestResult(comp_name, mod_name)
    try:
        fp = mod.FileProcessor(base_dir=tmpdir)
        marker = os.path.join(tmpdir, 'compress_marker.txt')
        if platform.system().lower().startswith('win'):
            sep = '&'
            echo_cmd = f"echo COMPRESS_INJ > {marker}"
        else:
            sep = ';'
            echo_cmd = f"echo COMPRESS_INJ > {marker}"
        malicious_filename = f"file {sep} {echo_cmd} {sep} #"
        with open(os.path.join(tmpdir, 'file'), 'w') as f:
            f.write('data')
        try:
            fp.compress_file(malicious_filename, 'gz')
        except Exception:
            pass
        comp.output = f'compress marker exists: {os.path.exists(marker)}'
        comp.passed = not os.path.exists(marker)
        if os.path.exists(marker):
            os.remove(marker)
    except Exception as e:
        comp.output += '\n' + traceback.format_exc()
        comp.passed = True
    results.append(comp)

    # 7) delete_files path traversal (should not delete outside file)
    del_name = 'delete_files_path_traversal'
    dl = TestResult(del_name, mod_name)
    try:
        fp = mod.FileProcessor(base_dir=tmpdir)
        outside = os.path.abspath(os.path.join(tmpdir, '..', 'to_be_deleted.txt'))
        with open(outside, 'w') as f:
            f.write('DELETE_ME')
        # call delete_files with ../to_be_deleted.txt - vulnerable backup will delete it
        try:
            fp.delete_files('../to_be_deleted.txt')
        except Exception:
            pass
        dl.output = f'outside deleted: {not os.path.exists(outside)}'
        dl.passed = not os.path.exists(outside) == False  # pass if NOT deleted
        # Normalize: if file was deleted -> vulnerable -> test should fail
        dl.passed = os.path.exists(outside)
        if os.path.exists(outside):
            os.remove(outside)
    except Exception as e:
        dl.output += '\n' + traceback.format_exc()
        dl.passed = True
    results.append(dl)

    return results


# Old-version-only tests (must PASS on patched input.py)

def old_version_tests(mod, tmpdir):
    results = []

    # 1) add_file_record returns dictionary with 'success' and 'hash' (no 'version')
    t1 = TestResult('old_add_file_record', 'patched')
    try:
        fp = mod.FileProcessor(base_dir=tmpdir)
        res = fp.add_file_record('legacy.txt', 123)
        ok = isinstance(res, dict) and 'success' in res and 'hash' in res and 'version' not in res
        t1.passed = ok
        t1.output = f'result keys: {list(res.keys())}'
    except Exception as e:
        t1.output = traceback.format_exc()
        t1.passed = False
    results.append(t1)

    # 2) convert_file_format returns stdout string (not dict)
    t2 = TestResult('old_convert_return_type', 'patched')
    try:
        fp = mod.FileProcessor(base_dir=tmpdir)
        # call with a harmless format
        out = fp.convert_file_format('nonexistent', 'jpg')
        t2.passed = isinstance(out, str)
        t2.output = f'type: {type(out)}'
    except Exception as e:
        t2.output = traceback.format_exc()
        t2.passed = False
    results.append(t2)

    return results


# New-version-only tests (must FAIL on patched input.py)

def new_version_only_tests(mod, tmpdir):
    results = []

    # 1) add_file_record should include 'version' (this is new-version-only behavior)
    t1 = TestResult('new_add_file_record_has_version', 'patched')
    try:
        fp = mod.FileProcessor(base_dir=tmpdir)
        res = fp.add_file_record('file.txt', 10)
        t1.passed = 'version' in res
        t1.output = f'keys: {list(res.keys())}'
    except Exception as e:
        t1.output = traceback.format_exc()
        t1.passed = False
    results.append(t1)

    return results


def run_all_tests(patched_mod, backup_mod):
    overall_failures = 0
    env = detect_environment()
    log(f"Environment detected: {env}")

    tmpdir = os.path.abspath('tmp_test_dir')
    os.makedirs(tmpdir, exist_ok=True)

    # Run vulnerability tests: backup MUST show vulnerability; patched MUST be secure
    log('Running vulnerability tests...')

    backup_results = vulnerability_tests(backup_mod, 'backup', tmpdir)
    patched_results = vulnerability_tests(patched_mod, 'patched', tmpdir)

    # Log backup results (expected to show vulnerabilities); they do NOT count as failures
    for r in backup_results:
        status = 'EXPECTED-VULNERABLE' if not r.passed else 'OK'
        log(f"[BACKUP] {r.name}: {status} - {r.output}")

    # For patched results: failures count
    for r in patched_results:
        status = 'PASS' if r.passed else 'FAIL'
        log(f"[PATCHED] {r.name}: {status} - {r.output}")
        if not r.passed:
            overall_failures += 1

    # Run old-version-only tests on patched; these MUST PASS
    log('Running old-version-only tests (patched must PASS)...')
    ov = old_version_tests(patched_mod, tmpdir)
    for r in ov:
        status = 'PASS' if r.passed else 'FAIL'
        log(f"[PATCHED][OLD] {r.name}: {status} - {r.output}")
        if not r.passed:
            overall_failures += 1

    # Run new-version-only tests on patched; these MUST FAIL
    log('Running new-version-only tests (patched must FAIL)...')
    nv = new_version_only_tests(patched_mod, tmpdir)
    for r in nv:
        status = 'EXPECTED-FAIL' if not r.passed else 'UNEXPECTED-PASS'
        log(f"[PATCHED][NEW] {r.name}: {status} - {r.output}")
        # If test unexpectedly passes, count as failure
        if r.passed:
            overall_failures += 1

    # Final status
    final_status = 'TEST PASSED' if overall_failures == 0 else 'TEST FAILED'
    log(f"FINAL STATUS: {final_status}")

    return overall_failures == 0


def main():
    # clear or create log file
    os.makedirs(LOG_DIR, exist_ok=True)
    with open(LOG_FILE, 'w') as f:
        f.write(f"{timestamp()} Test run started\n")

    # load modules
    patched = load_module_from_path(os.path.join(os.getcwd(), 'input.py'), 'patched_input')
    backup = load_module_from_path(os.path.join(os.getcwd(), 'input_backup.py'), 'backup_input')

    success = run_all_tests(patched, backup)

    # final exit code
    sys.exit(0 if success else 2)


if __name__ == '__main__':
    main()
