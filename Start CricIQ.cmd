@echo off
setlocal
cd /d "%~dp0"
set "PY=runtime\python.exe"
if not exist "%PY%" set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" call Install.bat
if errorlevel 1 goto error
"%PY%" -B run.py %*
if errorlevel 1 goto error
exit /b 0
:error
echo CricIQ could not start. See TROUBLESHOOTING.md.
pause
exit /b 1
