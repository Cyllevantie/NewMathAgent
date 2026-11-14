@echo off
rem ===========================================================================
rem  First-run setup for NewMathAgent.
rem  Creates .venv, installs requirements, writes config\runtime.local.json.
rem  The real logic lives in runtime\bootstrap.py (UTF-8 output there).
rem  ASCII only: cmd.exe reads .bat in the OEM codepage.
rem ===========================================================================
setlocal EnableDelayedExpansion
chcp 65001 >nul
cd /d "%~dp0"

if not exist "runtime\bootstrap.py" (
  echo [x] Missing runtime\bootstrap.py -- copy the whole project folder.
  if not defined SETUP_NO_PAUSE pause
  exit /b 2
)

where py >nul 2>nul
if not errorlevel 1 (
  py -3 "runtime\bootstrap.py" %*
  set "RC=!ERRORLEVEL!"
  goto :done
)
where python >nul 2>nul
if not errorlevel 1 (
  python "runtime\bootstrap.py" %*
  set "RC=!ERRORLEVEL!"
  goto :done
)

echo.
echo [x] No Python found (tried: py -3, python).
echo     Install Python 3.11 from https://www.python.org/downloads/
echo     and tick "Add python.exe to PATH", then run setup.bat again.
if not defined SETUP_NO_PAUSE pause
exit /b 3

:done
if not "%RC%"=="0" (
  echo.
  echo Setup failed. Read the messages above.
)
if not defined SETUP_NO_PAUSE pause
exit /b %RC%
