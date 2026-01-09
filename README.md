# input.py - Security backport (minimal)

Overview
- This workspace contains a minimal, behavior-preserving backport of security fixes from `new_version.py` into `input.py`.
- Changes are minimal and targeted only at vulnerabilities fixed in the newer version.

Files generated
- `input.py` - patched, minimal-security fixes only
- `input_backup.py` - exact byte-for-byte copy of the original `input.py` (pre-patch)
- `report.json` - structured description of each fix, severity, affected lines, and preservation rationale
- `test_runner.py` - self-contained test harness for vulnerability, old-version-only, and new-version-only tests
- `run_test.sh` / `run_test.bat` - platform test runners
- `auto_test.py` - environment-aware test launcher (detects Windows vs Linux/macOS)
- `logs/test_run.log` - test execution log (created when tests run)
- `Dockerfile`, `setup.sh`, `requirements.txt` - environment replication helpers

Quickstart
1. Python (Windows / Linux / macOS) - run the automated tests:
   - Windows (PowerShell or CMD): python auto_test.py
   - Linux/macOS: python3 auto_test.py

2. Docker (optional):
   - docker build -t fp-test .
   - docker run --rm fp-test

What the tests do
- Vulnerability tests: demonstrate that `input_backup.py` is vulnerable and `input.py` is fixed.
- Old-version-only tests: validate that patched `input.py` preserves legacy behaviors (must pass).
- New-version-only tests: validate patched `input.py` did NOT gain new-version-only behavior (these tests must fail for patched code).

Interpreting results
- Log: `logs/test_run.log` contains timestamped results for every test and a final `TEST PASSED` or `TEST FAILED` line.
- Exit codes: `0` indicates the patched `input.py` met acceptance criteria; non-zero indicates a failing patch.

Developer notes
- Patches are intentionally small and localized; no API upgrades or broad refactors were performed.
- The patch focuses on: path traversal, command injection (shell=True), unsafe deserialization (pickle), SQL injection, and eval() misuse.

If you need anything changed (more tests, stricter/looser validation), tell me which specific check to adjust.
