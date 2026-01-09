@echo off
if not exist logs mkdir logs
python auto_test.py
if %ERRORLEVEL% EQU 0 (
  echo %DATE% %TIME% TEST PASSED >> logs\test_run.log
  exit /b 0
) else (
  echo %DATE% %TIME% TEST FAILED >> logs\test_run.log
  exit /b 2
)
