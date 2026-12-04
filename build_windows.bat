@echo off
setlocal
cd /d "%~dp0"
echo [1/4] Creating virtual environment...
py -3.11 -m venv .venv
if errorlevel 1 goto :error
call .venv\Scripts\activate
echo [2/4] Installing dependencies...
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 goto :error
pip install pyinstaller
if errorlevel 1 goto :error
echo [3/4] Building JARVIS PRO...
pyinstaller --noconfirm --clean --windowed --onefile --name "JARVIS-PRO" ^
  --collect-all pyttsx3 --collect-all speech_recognition --collect-all pytesseract ^
  --collect-all PIL --collect-all fitz --collect-all vosk --collect-all openai ^
  --hidden-import pyttsx3.drivers.sapi5 --hidden-import vosk main.py
if errorlevel 1 goto :error
echo [4/4] Build complete. EXE: dist\JARVIS-PRO.exe
pause
exit /b 0
:error
echo Build failed. Read the error above.
pause
exit /b 1
