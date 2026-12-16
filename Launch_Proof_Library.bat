@echo off
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "PYTHONDONTWRITEBYTECODE=1"
set "PYTHONPATH=%~dp0app\_vendor"
set "PYTHONNOUSERSITE=1"
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3 -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 goto fallback
py -3 -S "%~dp0app\launcher.py" %*
set "RESULT=%ERRORLEVEL%"
goto finish
:fallback
where python >nul 2>nul
if errorlevel 1 goto missing
python -c "import sys, tkinter; sys.exit(0 if sys.version_info >= (3,10) else 1)" >nul 2>&1
if errorlevel 1 goto missing
python -S "%~dp0app\launcher.py" %*
set "RESULT=%ERRORLEVEL%"
goto finish
:missing
echo Python 3.10 or newer with Tk is required. Contact IT to install Python for Windows.
echo No registry or proof files were changed.
pause
exit /b 1
:finish
if not "%RESULT%"=="0" (
 echo Proof Library returned error %RESULT%. See the launcher log or the error above.
 pause
)
exit /b %RESULT%
