@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call setup.bat
if errorlevel 1 goto fail
".venv\Scripts\python.exe" web_app.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo Could not start MiniC Studio. Check Python and port 8000.
pause
exit /b 1
