@echo off
setlocal
pushd "%~dp0"
echo LifeRelay AI - SIMULATION ONLY
py -3 -c "import sys,sqlite3;sys.exit(sys.version_info<(3,11))" >nul 2>&1
if not errorlevel 1 goto runpy
python -c "import sys,sqlite3;sys.exit(sys.version_info<(3,11))" >nul 2>&1
if not errorlevel 1 goto runpython
echo Install Python 3.11 or newer with SQLite and add it to PATH.
echo Reopen this file after installation. No pip packages required.
pause
popd
exit /b 1
:runpy
py -3 -B app.py %*
goto done
:runpython
python -B app.py %*
:done
if errorlevel 1 pause
popd
endlocal
