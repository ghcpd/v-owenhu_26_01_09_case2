"""Auto test harness: detects platform and runs the corresponding test script.
Writes a timestamped log to logs/test_run.log and prints a final status line.
"""
from __future__ import annotations
import platform
import subprocess
import shlex
import os
import sys
import time

LOG_DIR = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)
LOG_FILE = os.path.join(LOG_DIR, 'test_run.log')

def now():
    return time.strftime('%Y-%m-%d %H:%M:%S')

def run_script(cmd, shell=False):
    # ensure command is stringified for logging while passing original type to Popen
    cmd_str = cmd if isinstance(cmd, str) else ' '.join(cmd)
    with open(LOG_FILE, 'ab') as f:
        f.write((now() + ' | RUN | ' + cmd_str + '\n').encode('ascii'))
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, shell=shell)
        for line in proc.stdout:
            try:
                f.write(line)
            except Exception:
                f.write(b"[binary-output]\n")
        proc.wait()
        return proc.returncode

def main():
    system = platform.system()
    if system == 'Windows':
        cmd = [os.path.join(os.path.dirname(__file__), 'run_test.bat')]
        rc = run_script(cmd, shell=True)
    else:
        cmd = [os.path.join(os.path.dirname(__file__), 'run_test.sh')]
        rc = run_script(cmd, shell=True)

    final = 'TEST PASSED' if rc == 0 else 'TEST FAILED'
    with open(LOG_FILE, 'a', encoding='ascii', errors='ignore') as f:
        f.write(f"{now()} | auto_test.py | FINAL | {final}\n")
    print(f"{now()} | auto_test.py | FINAL | {final}")
    return rc

if __name__ == '__main__':
    sys.exit(main())
