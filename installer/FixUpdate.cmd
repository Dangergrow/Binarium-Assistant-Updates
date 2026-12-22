@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
if not exist "runtime\python.exe" goto missing
if not exist "Fix2001\install.py" goto missing
set "PYTHONUTF8=1"
set "TCL_LIBRARY=%~dp0runtime\tcl\tcl8.6"
set "TK_LIBRARY=%~dp0runtime\tcl\tk8.6"
set "OPENBLAS_NUM_THREADS=1"
set "OMP_NUM_THREADS=1"
echo Закройте Binarium Assistant. Установка 20.0.1 с проверкой может занять несколько минут.
"runtime\python.exe" -X utf8 "Fix2001\install.py"
if errorlevel 1 goto failed
exit /b 0
:missing
echo Распакуйте весь архив рядом со Start.cmd, включая папку Fix2001.
:failed
pause
exit /b 1
