@echo off
setlocal
cd /d "%~dp0"

py -3.12 -c "import sys" >nul 2>nul
if errorlevel 1 (
  echo Python 3.12 nao encontrado.
  echo Para COMPILAR, instale Python 3.12 em https://www.python.org/downloads/windows/ e marque "Add python.exe to PATH".
  echo Quem receber a versao portatil nao precisa instalar Python.
  pause
  exit /b 1
)

if exist ".venv\pyvenv.cfg" findstr /C:"version = 3.12" ".venv\pyvenv.cfg" >nul 2>nul
if errorlevel 1 (
  if exist ".venv" rmdir /s /q ".venv"
)

if not exist ".venv\Scripts\python.exe" (
  echo Criando ambiente virtual com Python 3.12...
  py -3.12 -m venv .venv
)

call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts\create_icon.py
echo.
echo Dependencias instaladas com sucesso.
pause
