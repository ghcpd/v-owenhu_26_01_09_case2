@echo off
REM Run the test suite on Windows
python -u test_suite.py
exit /b %ERRORLEVEL%