import os
import subprocess
import sys
import datetime
import platform

LOG_DIR = 'logs'
LOG_FILE = os.path.join(LOG_DIR, 'test_run.log')

os.makedirs(LOG_DIR, exist_ok=True)


def timestamp():
    return datetime.datetime.utcnow().isoformat() + 'Z'


def log(msg):
    with open(LOG_FILE, 'a') as f:
        f.write(f"[{timestamp()}] {msg}\n")


def run_pytest(test_args, module_path):
    env = os.environ.copy()
    env['MODULE_PATH'] = module_path
    cmd = [sys.executable, '-m', 'pytest', '-q'] + test_args
    log(f"START pytest {test_args} against {module_path}")
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
    out = proc.stdout + '\n' + proc.stderr
    for line in out.splitlines():
        log(line)
    status = proc.returncode == 0
    log(f"END pytest returncode={proc.returncode} status={'PASS' if status else 'FAIL'}")
    return status, out


def detect_environment():
    sysname = platform.system()
    # simple docker detection
    in_docker = False
    try:
        if os.path.exists('/.dockerenv'):
            in_docker = True
        else:
            with open('/proc/1/cgroup', 'r') as f:
                if 'docker' in f.read():
                    in_docker = True
    except Exception:
        pass
    return sysname, in_docker


def main():
    # Clear previous log file
    with open(LOG_FILE, 'w') as f:
        f.write(f"Log started at {timestamp()}\n")

    sysname, in_docker = detect_environment()
    log(f"Environment detected: OS={sysname} in_docker={in_docker}")

    results = {
        'backup_vuln_tests': None,
        'patched_vuln_tests': None,
        'patched_legacy_tests': None,
        'patched_newversion_tests': None
    }

    # 1) Vulnerability tests against backup (expected to FAIL - vulnerabilities present)
    s, out = run_pytest(['tests/vuln_tests.py'], 'input_backup.py')
    results['backup_vuln_tests'] = s

    # 2) Vulnerability tests against patched (expected to PASS)
    s, out = run_pytest(['tests/vuln_tests.py'], 'input.py')
    results['patched_vuln_tests'] = s

    # 3) Legacy tests against patched (expected to PASS)
    s, out = run_pytest(['tests/legacy_tests.py'], 'input.py')
    results['patched_legacy_tests'] = s

    # 4) New-version-only tests against patched (expected to FAIL)
    s, out = run_pytest(['tests/newversion_tests.py'], 'input.py')
    results['patched_newversion_tests'] = s

    # Determine final status per rules:
    # Fail if patched vulnerability tests fail OR legacy tests fail OR new-version tests unexpectedly pass
    final_pass = True
    if not results['patched_vuln_tests']:
        log('Patched vulnerability tests failed -> TEST FAILED')
        final_pass = False
    if not results['patched_legacy_tests']:
        log('Patched legacy tests failed -> TEST FAILED')
        final_pass = False
    if results['patched_newversion_tests']:
        log('Patched unexpectedly implements new-version-only behavior -> TEST FAILED')
        final_pass = False

    final_line = 'TEST PASSED' if final_pass else 'TEST FAILED'
    log(final_line)
    print(final_line)
    sys.exit(0 if final_pass else 1)


if __name__ == '__main__':
    main()
