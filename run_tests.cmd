@echo off
setlocal
where python >nul 2>nul
if errorlevel 1 (
  echo Python not found.
  exit /b 1
)

if exist requirements.txt (
  python -m pip install -r requirements.txt
  if errorlevel 1 exit /b 1
)

python -m pytest -q
exit /b %errorlevel%
