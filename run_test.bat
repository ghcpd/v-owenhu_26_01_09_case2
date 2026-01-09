@echo off
pytest -q tests
IF %ERRORLEVEL% NEQ 0 (
  echo Tests failed
  exit /b %ERRORLEVEL%
)
