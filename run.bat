@echo off
cd /d "%~dp0"
where py >nul 2>&1
if errorlevel 1 goto use_python
py -3 -c "import tkinter" >nul 2>&1
if errorlevel 1 goto use_python
py -3 main.py
if errorlevel 1 pause
exit /b
:use_python
python main.py
if errorlevel 1 pause

