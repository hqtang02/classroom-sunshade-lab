@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 goto python
py -3 main.py %*
if errorlevel 1 pause
exit /b
:python
python main.py %*
if errorlevel 1 pause
