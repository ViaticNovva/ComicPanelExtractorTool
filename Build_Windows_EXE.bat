@echo off
cd /d "%~dp0"
py -3 -m venv .venv
if errorlevel 1 (echo Python 3.10+ required & pause & exit /b 1)
.venv\Scripts\python.exe -m pip install -r requirements.txt pyinstaller
if errorlevel 1 (pause & exit /b 1)
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name ComicPanelStudio desktop.py
if errorlevel 1 (pause & exit /b 1)
echo EXE created at dist\ComicPanelStudio.exe
pause
