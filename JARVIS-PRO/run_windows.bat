@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Run build_windows.bat once to install dependencies and build the EXE.
  pause
  exit /b 1
)
.venv\Scripts\python.exe main.py
