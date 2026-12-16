@echo off
setlocal
cd /d "%~dp0"
set "PYTHONDONTWRITEBYTECODE=1"
echo =============================================
echo     PROOF LIBRARY - SAFE IN-PLACE UPDATE
 echo =============================================
echo Existing registry, hosting settings and proof data will NOT be replaced.
where py >nul 2>nul
if not errorlevel 1 (
  py -3 -c "import sys;sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
  if not errorlevel 1 (
     py -3 -S "%~dp0updater.py" %*
     goto result
  )
)
where python >nul 2>nul
if errorlevel 1 goto missing
python -S "%~dp0updater.py" %*
goto result
:missing
echo Python 3.10 or later is required. No files changed.
exit /b 1
:result
set "RC=%ERRORLEVEL%"
if "%RC%"=="0" (
 echo Update check completed successfully.
) else (
 echo Update was NOT completed. Read the reason above.
)
pause
exit /b %RC%
