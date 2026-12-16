@echo off
setlocal
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -S "%~dp0updater.py" --dry-run %*
  goto result
)
where python >nul 2>nul
if errorlevel 1 (
 echo Python 3.10 or newer is required. No files changed.
 exit /b 1
)
python -S "%~dp0updater.py" --dry-run %*
:result
set "RC=%ERRORLEVEL%"
echo Compatibility check completed. No files have been changed.
pause
exit /b %RC%
