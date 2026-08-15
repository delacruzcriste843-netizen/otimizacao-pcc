@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  call setup_windows.bat
)

findstr /C:"version = 3.12" ".venv\pyvenv.cfg" >nul 2>nul
if errorlevel 1 call setup_windows.bat

if not exist ".venv\Scripts\python.exe" (
  echo O ambiente Python nao foi criado. Execute setup_windows.bat e tente novamente.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -m pip show pyinstaller >nul 2>nul
if errorlevel 1 ".venv\Scripts\python.exe" -m pip install pyinstaller

".venv\Scripts\python.exe" scripts\create_icon.py
set "ICON_OPTION="
if exist "assets\joaozinh_icon.ico" (
  set "ICON_OPTION=--icon assets\joaozinh_icon.ico"
) else (
  echo Icone nao encontrado. A compilacao continuara com o icone padrao do Windows.
)

".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --name JOAOZINH_OPTIMIZER %ICON_OPTION% --add-data "assets;assets" --collect-all PySide6 --paths src main.py
if errorlevel 1 (
  echo A etapa PyInstaller falhou. Leia a primeira mensagem em vermelho acima.
  pause
  exit /b 1
)

if exist "dist\JOAOZINH_OPTIMIZER\JOAOZINH_OPTIMIZER.exe" (
  if exist "release\JOAOZINH_OPTIMIZER_PORTATIL" rmdir /s /q "release\JOAOZINH_OPTIMIZER_PORTATIL"
  mkdir "release\JOAOZINH_OPTIMIZER_PORTATIL"
  xcopy "dist\JOAOZINH_OPTIMIZER" "release\JOAOZINH_OPTIMIZER_PORTATIL" /E /I /Y >nul
  copy /Y "distribution_files\INICIAR_JOAOZINH.bat" "release\JOAOZINH_OPTIMIZER_PORTATIL\INICIAR_JOAOZINH.bat" >nul
  copy /Y "distribution_files\LEIA_ANTES.txt" "release\JOAOZINH_OPTIMIZER_PORTATIL\LEIA_ANTES.txt" >nul
  if exist "JOAOZINH_OPTIMIZER_PORTATIL.zip" del /q "JOAOZINH_OPTIMIZER_PORTATIL.zip"
  powershell -NoProfile -Command "Compress-Archive -Path 'release\JOAOZINH_OPTIMIZER_PORTATIL' -DestinationPath 'JOAOZINH_OPTIMIZER_PORTATIL.zip' -Force"
  echo.
  echo Pacote portatil criado em:
  echo %CD%\JOAOZINH_OPTIMIZER_PORTATIL.zip
  echo Envie o ZIP inteiro. Nao envie somente o arquivo EXE.
) else (
  echo A compilacao terminou com erro. Verifique as mensagens acima.
)
pause
