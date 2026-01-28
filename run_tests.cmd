@echo off
setlocal

set "repo_root=%~dp0"
cd /d "%repo_root%"

set "PYTHON_BIN=%repo_root%\.venv\Scripts\python.exe"
if not exist "%PYTHON_BIN%" (
  where python >nul 2>nul
  if %errorlevel%==0 (
    set "PYTHON_BIN=python"
  ) else (
    where py >nul 2>nul
    if %errorlevel%==0 (
      set "PYTHON_BIN=py"
    ) else (
      echo Python is required but was not found in PATH. 1>&2
      exit /b 1
    )
  )
)

"%PYTHON_BIN%" -m pip install -r requirements.txt
if %errorlevel% neq 0 exit /b %errorlevel%

"%PYTHON_BIN%" -m pytest -q
exit /b %errorlevel%
