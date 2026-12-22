@echo off
setlocal
cd /d "%~dp0"
py -3 -c "import tkinter,sqlite3,hashlib" >nul 2>&1
if not errorlevel 1 (
  py -3 main.py
  goto done
)
python -c "import sys,tkinter,sqlite3,hashlib;assert sys.version_info.major==3" >nul 2>&1
if errorlevel 1 (
  echo Install Python 3 with Tcl/Tk and SQLite.
  pause
  exit /b 1
)
python main.py
:done
if errorlevel 1 (
  pause
  exit /b 1
)
exit /b 0
