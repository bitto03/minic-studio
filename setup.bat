@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if not errorlevel 1 (
        py -3 -m venv .venv
    ) else (
        python -m venv .venv
    )
    if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -c "import sys; assert sys.version_info >= (3, 9), 'Python 3.9+ required'; print(sys.version)"
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install --no-index -r requirements.txt
if errorlevel 1 goto fail
echo Setup complete. Run run.bat or activate .venv in your terminal.
exit /b 0
:fail
echo Setup failed. Install Python 3.9+ and check the terminal output. If .venv is invalid, delete it and retry.
exit /b 1
