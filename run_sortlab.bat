@echo off
chcp 1251 >nul
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" goto run_app

echo [1/3] Проверка наличия Python...
python --version >nul 2>&1
if errorlevel 1 goto no_python

echo [2/3] Создание виртуального окружения .venv...
python -m venv .venv
if errorlevel 1 goto install_error

echo [3/3] Установка зависимостей из requirements.txt...
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto install_error

:run_app
start "" ".venv\Scripts\pythonw.exe" main.py
exit /b 0

:no_python
echo Ошибка: Python не найден. Установите Python с сайта python.org.
pause
exit /b 1

:install_error
echo Ошибка при установке библиотек из requirements.txt.
pause
exit /b 1