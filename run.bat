@echo off
rem NewMathAgent one-click launcher (ASCII only so cmd.exe never mojibakes).
rem Double-click this file to run environment checks, start the local server, and open the web UI.
setlocal
chcp 65001 >nul
cd /d "%~dp0"
set "PYTHONUTF8=1"

set "LAUNCH=runtime\launch.py"
if not exist "%LAUNCH%" (
  echo [x] Missing %LAUNCH%. Keep the full project directory intact.
  pause
  exit /b 2
)

rem Prefer local .venv, then conda NewMathAgent env, then py -3 / python on PATH.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" "%LAUNCH%" %*
  goto :finished
)
if exist "E:\miniconda3\envs\NewMathAgent\python.exe" (
  "E:\miniconda3\envs\NewMathAgent\python.exe" "%LAUNCH%" %*
  goto :finished
)
if exist "%USERPROFILE%\miniconda3\envs\NewMathAgent\python.exe" (
  "%USERPROFILE%\miniconda3\envs\NewMathAgent\python.exe" "%LAUNCH%" %*
  goto :finished
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%LAUNCH%" %*
  goto :finished
)
where python >nul 2>nul
if not errorlevel 1 (
  python "%LAUNCH%" %*
  goto :finished
)

echo.
echo [x] No Python interpreter found. Install Python 3.10+ or create .venv and retry.
pause
exit /b 3

:finished
if errorlevel 1 (
  echo.
  if not defined NMA_NO_PAUSE pause
)
endlocal
