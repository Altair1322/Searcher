@echo off
cd /d "%~dp0"
set "PY=%~dp0.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=python"

echo [1/3] Установка PyInstaller...
"%PY%" -m pip install -q pyinstaller
if errorlevel 1 goto :fail

echo [2/3] Сборка WatchQueue.exe (onefile)...
"%PY%" -m PyInstaller --noconfirm WatchQueue.spec
if errorlevel 1 goto :fail

echo [3/3] Подготовка папки для флешки...
if not exist "portable" mkdir portable
copy /Y "dist\WatchQueue.exe" "portable\WatchQueue.exe" >nul
copy /Y ".env.example" "portable\.env.example" >nul
if exist ".env" copy /Y ".env" "portable\.env" >nul
(
echo Очередь просмотра — запуск с флешки
echo ==================================
echo.
echo 1. Скопируйте ВСЮ папку portable на флешку.
echo 2. Запустите WatchQueue.exe двойным кликом.
echo 3. Браузер откроется сам: http://127.0.0.1:8765
echo 4. Остановить сервер: закройте чёрное окно консоли.
echo.
echo Рядом с exe появятся папки data\ ^(база^) и logs\.
echo Файл .env с OMDB_API_KEY нужен для поиска фильмов.
echo Без .env ручное добавление фильмов/сериалов работает.
echo.
echo Python на целевом ПК НЕ нужен.
) > "portable\ЧИТАЙ_МЕНЯ.txt"

echo.
echo Готово: portable\WatchQueue.exe
echo Скопируйте папку portable на флешку.
pause
exit /b 0

:fail
echo Сборка не удалась.
pause
exit /b 1
