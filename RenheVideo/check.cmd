@echo off
setlocal
set "PYTHONUTF8=1"
set "PYTHONPATH="
set "PYTHONHOME="
pushd "%~dp0" || exit /b 1
if exist "local\python\python.exe" (
  set "PYTHONHOME=%CD%\local\python"
  set "RH_HOME=%CD%\local"
  "local\python\python.exe" -B -s -S selftest.py
) else (
  where python >nul 2>nul
  if errorlevel 1 (py -3 selftest.py) else (python selftest.py)
)
set "RESULT=%ERRORLEVEL%"
popd
pause
exit /b %RESULT%
