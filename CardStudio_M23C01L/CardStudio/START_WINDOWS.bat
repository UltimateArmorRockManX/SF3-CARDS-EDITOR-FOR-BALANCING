@echo off
cd /d "%~dp0"
py -3 card_studio.py
if errorlevel 1 (
  echo.
  echo Neu may chua co Python: cai Python 3.10+ kem Tcl/Tk, sau do chay lai.
  pause
)
