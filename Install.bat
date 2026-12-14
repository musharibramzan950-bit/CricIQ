@echo off
setlocal
cd /d "%~dp0"
set "PY=runtime\python.exe"
if exist "%PY%" goto assets
set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" py -3.14 -m venv .venv
if not exist "%PY%" python -m venv .venv
if not exist "%PY%" goto error
"%PY%" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto error
:assets
if not exist data\games.json.gz "%PY%" -B -m backend.prepare
if errorlevel 1 goto error
if not exist models\current.txt "%PY%" -B -m backend.train
if errorlevel 1 goto error
if exist dist\index.html goto check
call npm ci
if errorlevel 1 goto error
call npm run build
if errorlevel 1 goto error
:check
"%PY%" -B run.py --check
if errorlevel 1 goto error
echo Ready. Double-click Start CricIQ.cmd.
exit /b 0
:error
echo Installation failed. See TROUBLESHOOTING.md.
exit /b 1
