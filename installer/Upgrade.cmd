@echo off
setlocal
cd /d "%~dp0"
if not exist "runtime\python.exe" (
  echo Extract this update next to Start.cmd in Binarium Assistant 18.0.1 or 18.1.0.
  pause
  exit /b 1
)
echo Close Binarium Assistant first. A new copy will be created next to this folder.
echo Your old installation will remain available.
choice /C YN /M "Continue"
if errorlevel 2 exit /b 1
set "PYTHONUTF8=1"
"runtime\python.exe" "Upgrade1811\migrate.py"
if errorlevel 1 echo Installation failed. Keep using the previous version.
pause
