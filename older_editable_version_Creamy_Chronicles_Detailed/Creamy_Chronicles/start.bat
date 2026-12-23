@echo off
cd /d "%~dp0"
where python >nul 2>&1 && (
  python start.py
  goto :eof
)
where py >nul 2>&1 && (
  py -3 start.py
  goto :eof
)
echo Install Python 3 from https://www.python.org/downloads/
echo Then double-click start.bat again.
pause
