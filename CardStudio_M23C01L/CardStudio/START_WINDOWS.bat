@echo off
cd /d "%~dp0"
py -3 card_studio.py
if errorlevel 1 (
  echo.
  echo Install Python 3.10+ with Tcl/Tk and the Python Launcher, then try again.
  pause
)
