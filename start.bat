@echo off
cd /d "%~dp0"
if not exist data mkdir data
if not exist logs mkdir logs
set "PY=python"
if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
"%PY%" -c "import uvicorn" >nul 2>&1
if errorlevel 1 (
  echo Не найдены зависимости. Один раз выполните:
  echo %PY% -m pip install -r requirements.txt
  pause
  exit /b 1
)
echo Откройте в браузере http://127.0.0.1:8765
"%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8765
pause
