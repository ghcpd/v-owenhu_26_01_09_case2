# Backport Patch and Test Suite

Overview

- input.py: Patched legacy file with minimal security fixes applied.
- input_backup.py: Exact byte-for-byte copy of the original `input.py` before changes.
- new_version.py: Provided newer version used as reference (not modified).
- report.json: Structured report describing each patched vulnerability (type, severity, affected lines, rationale).
- auto_test.py: Automatic test runner that detects environment and executes tests; writes logs to `logs/test_run.log`.
- run_test.sh / run_test.bat: Convenience scripts for running `auto_test.py` on Linux/macOS and Windows respectively.
- setup.sh: Simple setup script for Linux/macOS (installs requirements if any and makes scripts executable).
- Dockerfile: Container image to run tests in an isolated environment.
- requirements.txt: Python dependencies (empty by default).
- logs/: Directory where test logs are written (`logs/test_run.log`).

Getting started

1. (Optional) Create a virtual environment and activate it.

   Linux/macOS:
   ```sh
   python3 -m venv .venv
   source .venv/bin/activate
   ./setup.sh
   ```

   Windows (PowerShell):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Run tests

   Linux/macOS:
   ```sh
   ./run_test.sh
   ```

   Windows (cmd):
   ```bat
   run_test.bat
   ```

   Docker (example):
   ```sh
   docker build -t fileproc-test .
   docker run --rm fileproc-test
   ```

How tests behave

- `auto_test.py` detects the environment (`linux`, `windows`, or `docker`) and runs the appropriate test set.
- All test output is appended to `logs/test_run.log` with timestamps.
- At the end of the run, a final line contains `TEST PASSED` or `TEST FAILED`.

Test categories

1. Vulnerability tests
   - Demonstrate that `input_backup.py` is vulnerable (these are expected to *fail* secure checks and are NOT counted as final failures).
   - Demonstrate that patched `input.py` is no longer vulnerable (these MUST PASS for the patch to be successful).

2. Old-version-only tests
   - Validate legacy behaviors that must remain in the patched `input.py` (these MUST PASS).

3. New-version-only tests
   - Ensure that patched `input.py` did NOT gain new-version-only features (these MUST FAIL on patched code).

Report and rationale

See `report.json` for a structured description of each backported fix (vulnerability type, severity, affected lines in the original file, and preservation notes).

Notes on scope and approach

- All changes in `input.py` are minimal, localized, and only address vulnerabilities present in the original `input.py` and fixed in `new_version.py`.
- No new features or broad refactors were introduced; where possible, behavior is preserved (error strings, return types, and APIs remain unchanged).

Checking logs

- Logs are saved to `logs/test_run.log`.
- Each test entry includes a timestamp, the test name, output, and PASS/FAIL or EXPECTED tags.
- The final status line is either `TEST PASSED` (all required checks passed) or `TEST FAILED` (patch is not sufficient).

If you want me to run the test suite in this workspace now, tell me and I will execute `auto_test.py` and report the results.