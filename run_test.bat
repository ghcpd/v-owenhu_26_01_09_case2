@echo off
REM Windows test runner script

setlocal enabledelayedexpansion

set SCRIPT_DIR=%~dp0
set LOG_FILE=%SCRIPT_DIR%logs\test_run.log

REM Create logs directory if not exists
if not exist "%SCRIPT_DIR%logs" mkdir "%SCRIPT_DIR%logs"

REM Get timestamp
for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set mydate=%%c-%%a-%%b)
for /f "tokens=1-2 delims=/:" %%a in ('time /t') do (set mytime=%%a:%%b)
set TIMESTAMP=%mydate% %mytime%

REM Run tests
echo Starting test execution at %TIMESTAMP% >> "%LOG_FILE%"
echo ======================================== >> "%LOG_FILE%"

cd /d "%SCRIPT_DIR%"

REM Run vulnerability tests
echo [%TIMESTAMP%] Running vulnerability tests... >> "%LOG_FILE%"
python auto_test.py >> "%LOG_FILE%" 2>&1
set TEST_RESULT=%ERRORLEVEL%

echo ======================================== >> "%LOG_FILE%"

for /f "tokens=2-4 delims=/ " %%a in ('date /t') do (set end_date=%%c-%%a-%%b)
for /f "tokens=1-2 delims=/:" %%a in ('time /t') do (set end_time=%%a:%%b)
set END_TIMESTAMP=%end_date% %end_time%

echo Test execution completed at %END_TIMESTAMP% >> "%LOG_FILE%"

if %TEST_RESULT% equ 0 (
    echo TEST PASSED >> "%LOG_FILE%"
    exit /b 0
) else (
    echo TEST FAILED >> "%LOG_FILE%"
    exit /b 1
)
