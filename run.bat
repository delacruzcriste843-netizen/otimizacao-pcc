@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Preparando o ambiente pela primeira vez...
  call setup_windows.bat
)

call .venv\Scripts\activate.bat
python main.py
if errorlevel 1 pause
