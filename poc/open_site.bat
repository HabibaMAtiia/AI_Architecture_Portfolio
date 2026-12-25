@echo off
rem Opens the demo site without running the evaluation cases again.
cd /d "%~dp0"
set PYTHONUTF8=1
if not exist .venv\Scripts\python.exe (
  echo Run run_all.bat first. It installs what the site needs.
  goto end
)
.venv\Scripts\python site_server.py
:end
pause
