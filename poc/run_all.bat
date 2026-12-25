@echo off
rem Sets up the environment, runs the evaluation cases, then opens the site.
cd /d "%~dp0"
set PYTHONUTF8=1
set PY=python
where py >nul 2>nul && set PY=py -3
set LOG=evals\last_run.log
echo Rawaj PoC run > %LOG%

echo [1/4] Python environment
if not exist .venv\Scripts\python.exe %PY% -m venv .venv >> %LOG% 2>&1
if not exist .venv\Scripts\python.exe goto fail
.venv\Scripts\python --version >> %LOG% 2>&1

echo [2/4] Installing packages (a few minutes the first time)
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r requirements.txt >> %LOG% 2>&1
if errorlevel 1 goto fail

echo [3/4] Running 10 evaluation cases on the live models (a few minutes)
.venv\Scripts\python evals\run_evals.py >> %LOG% 2>&1
if errorlevel 1 goto fail
findstr /C:"PASS" /C:"FAIL" /C:"passed" %LOG%

echo Comparing vector, keyword and hybrid search
.venv\Scripts\python evals\run_search.py >> %LOG% 2>&1
if errorlevel 1 goto fail

echo [4/4] Opening the site. Close this window to stop it.
.venv\Scripts\python site_server.py
goto end

:fail
echo.
echo Something failed. The details are in poc\evals\last_run.log
:end
pause
