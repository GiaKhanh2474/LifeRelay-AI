@echo off
setlocal
pushd "%~dp0"
echo LifeRelay AI 2.0.0 - self-test in temporary databases
py -3 -c "import sys, sqlite3;sys.exit(sys.version_info<(3,11))" >nul 2>&1
if not errorlevel 1 goto launcher
python -c "import sys, sqlite3;sys.exit(sys.version_info<(3,11))" >nul 2>&1
if not errorlevel 1 goto direct
echo Install Python 3.11 or later with SQLite. No pip modules required.
set "rc=1"
goto end
:launcher
py -3 -S -B -m unittest discover -s tests -v
set "rc=%errorlevel%"
goto end
:direct
python -S -B -m unittest discover -s tests -v
set "rc=%errorlevel%"
:end
echo Test exit code %rc% - 0 means all passed
popd
pause
exit /b %rc%
