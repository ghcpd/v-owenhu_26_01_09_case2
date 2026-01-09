# Backported security fixes for input.py

This workspace contains a minimal backport of security fixes from `new_version.py` into `input.py` plus test harness and environment scripts.

Files created or updated:

- `input_backup.py` — exact copy of the original `input.py` before fixes (keeps the vulnerable code for demonstration).
- `input.py` — patched, minimal, targeted security fixes only (no behavior upgrades beyond fixes).
- `report.json` — structured report describing each fix, severity, affected lines, and rationale.
- `test_suite.py` — the test suite implementing vulnerability, old-version-only, and new-version-only checks.
- `auto_test.py` — wrapper that detects the environment, runs the platform test script, and appends logs to `logs/test_run.log` with timestamps and final status.
- `run_test.sh` / `run_test.bat` — platform test scripts that invoke `test_suite.py`.
- `setup.sh` — helper to create a virtualenv and install `requirements.txt` (no third-party deps required).
- `requirements.txt` — empty (standard library only).
- `Dockerfile` — simple container to run `auto_test.py`.

How to reproduce the environment and run tests

1. (Optional) Create a virtual environment and install dependencies:

   bash
   ```bash
   ./setup.sh
   ```

2. Run the full automatic test runner (auto-detects platform):

   - Linux / macOS:
     ```bash
     python -u auto_test.py
     ```

   - Windows (PowerShell / cmd):
     ```bat
     python -u auto_test.py
     ```

3. The automatic runner executes the platform test script (`run_test.sh` or `run_test.bat`) which runs `test_suite.py`.

Log file

- Logs are appended to `logs/test_run.log` and include timestamped entries for each test and a final line containing either `TEST PASSED` or `TEST FAILED`.

Test categories

- Vulnerability tests:
  - Demonstrate that `input_backup.py` is vulnerable (these runs are expected to show the issue) and that the patched `input.py` is no longer vulnerable. These checks determine whether the patch succeeded.

- Old-version-only tests:
  - Confirm that the patched `input.py` preserves legacy behavior (these must PASS).

- New-version-only tests:
  - Confirm that `input.py` did NOT accidentally gain new-version-only features (these tests are expected to FAIL on the patched file; that indicates no accidental upgrade).

Notes about the fixes

- Changes are intentionally minimal and localized. The goal was to backport only the security fixes shown in `new_version.py` while preserving legacy APIs and behavior where possible. See `report.json` for a per-fix description.
