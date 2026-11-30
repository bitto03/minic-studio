@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call setup.bat
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m unittest -v
if errorlevel 1 goto fail
pause
exit /b 0
:fail
echo Tests or setup failed.
pause
exit /b 1
