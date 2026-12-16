@echo off
setlocal
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
echo === PROOF LIBRARY LAST UPDATE ROLLBACK ===
echo This restores software files from the previous update, NOT registry data.
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -S "%~dp0updater.py" --rollback %*
  goto result
)
where python >nul 2>nul
if errorlevel 1 (
 echo Python 3.10 or later is required.
 exit /b 1
)
python -S "%~dp0updater.py" --rollback %*
:result
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
