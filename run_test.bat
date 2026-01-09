@echo off
setlocal
set WD=%~dp0
set LOGDIR=%WD%logs
if not exist "%LOGDIR%" mkdir "%LOGDIR%"
set LOG=%LOGDIR%\test_run.log
echo. > "%LOG%"
python -u "%WD%\test_runner.py" --target "%WD%\input_backup.py" --workdir "%WD%" 2>&1 >> "%LOG%"
python -u "%WD%\test_runner.py" --target "%WD%\input.py" --workdir "%WD%" 2>&1 >> "%LOG%"
if errorlevel 1 (
  echo %date% %time% ^| run_test.bat ^| FINAL ^| TEST FAILED >> "%LOG%"
  exit /b 1
)
echo %date% %time% ^| run_test.bat ^| FINAL ^| TEST PASSED >> "%LOG%"
exit /b 0
