import os
import platform
import subprocess
import time

LOG_DIR = "logs"
LOG_FILE = os.path.join(LOG_DIR, "test_run.log")


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())


def ensure_logs():
    os.makedirs(LOG_DIR, exist_ok=True)


def run_script(script_name):
    system = platform.system()
    if system == "Windows":
        # Use cmd to run the batch file
        proc = subprocess.run(["cmd", "/c", script_name], capture_output=True, text=True)
    else:
        # Use bash to run the shell script
        proc = subprocess.run(["bash", script_name], capture_output=True, text=True)
    return proc


def main():
    ensure_logs()

    system = platform.system()
    if system == "Windows":
        script = "run_test.bat"
    else:
        script = "run_test.sh"

    start_ts = now()
    header = f"{start_ts} | START | Running {script} on {system}\n"

    proc = run_script(script)

    # Write combined output to the log
    with open(LOG_FILE, "a", encoding="utf-8") as fh:
        fh.write(header)
        if proc.stdout:
            fh.write(proc.stdout)
        if proc.stderr:
            fh.write(proc.stderr)

        final_status = "TEST PASSED" if proc.returncode == 0 else "TEST FAILED"
        fh.write(f"{now()} | END | {final_status}\n")

    print(header)
    print(proc.stdout or "", end="")
    if proc.stderr:
        print(proc.stderr, end="")
    print(f"{now()} | {final_status}")

    return 0 if proc.returncode == 0 else 1


if __name__ == '__main__':
    raise SystemExit(main())