@echo off
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (set "PY=py -3") else (set "PY=python")
if not exist .venv\Scripts\python.exe (
  %PY% -m venv .venv || (echo Python 3.10+ required & pause & exit /b 1)
)
.venv\Scripts\python.exe -m pip install -r requirements.txt || (echo Dependency install failed & pause & exit /b 1)
start "" http://127.0.0.1:7860
.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 7860
pause
