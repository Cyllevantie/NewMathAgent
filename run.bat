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

rem Prefer local .venv, active CONDA_PREFIX, registered conda NewMathAgent envs (~/.conda/environments.txt), default user conda envs, then py -3 / non-WindowsApps python on PATH.
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" "%LAUNCH%" %*
  goto :finished
)
if defined CONDA_PREFIX if exist "%CONDA_PREFIX%\python.exe" (
  "%CONDA_PREFIX%\python.exe" "%LAUNCH%" %*
  goto :finished
)
set "NMA_CONDA_PY="
if exist "%USERPROFILE%\.conda\environments.txt" (
  for /f "usebackq delims=" %%E in ("%USERPROFILE%\.conda\environments.txt") do (
    if not defined NMA_CONDA_PY (
      for %%N in ("%%~nxE") do (
        if /i "%%~N"=="NewMathAgent" if exist "%%~E\python.exe" set "NMA_CONDA_PY=%%~E\python.exe"
      )
    )
  )
)
if defined NMA_CONDA_PY (
  "%NMA_CONDA_PY%" "%LAUNCH%" %*
  goto :finished
)
if exist "%USERPROFILE%\miniconda3\envs\NewMathAgent\python.exe" (
  "%USERPROFILE%\miniconda3\envs\NewMathAgent\python.exe" "%LAUNCH%" %*
  goto :finished
)
if exist "%USERPROFILE%\anaconda3\envs\NewMathAgent\python.exe" (
  "%USERPROFILE%\anaconda3\envs\NewMathAgent\python.exe" "%LAUNCH%" %*
  goto :finished
)
if exist "%USERPROFILE%\miniforge3\envs\NewMathAgent\python.exe" (
  "%USERPROFILE%\miniforge3\envs\NewMathAgent\python.exe" "%LAUNCH%" %*
  goto :finished
)
if exist "%USERPROFILE%\mambaforge\envs\NewMathAgent\python.exe" (
  "%USERPROFILE%\mambaforge\envs\NewMathAgent\python.exe" "%LAUNCH%" %*
  goto :finished
)
where py >nul 2>nul
if not errorlevel 1 (
  py -3 "%LAUNCH%" %*
  goto :finished
)
set "NMA_PATH_PY="
for /f "delims=" %%P in ('where python 2^>nul') do (
  if not defined NMA_PATH_PY (
    echo "%%~P" | findstr /i /l /c:"\WindowsApps\python" >nul
    if errorlevel 1 set "NMA_PATH_PY=%%~P"
  )
)
if defined NMA_PATH_PY (
  "%NMA_PATH_PY%" "%LAUNCH%" %*
  goto :finished
)

echo.
echo [x] No Python interpreter found. Install Python 3.11+ or create .venv and retry.
pause
exit /b 3

:finished
if errorlevel 1 (
  echo.
  if not defined NMA_NO_PAUSE pause
)
endlocal
