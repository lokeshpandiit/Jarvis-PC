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
echo [3/5] Preparing bundled speech and OCR engines (requires internet for build only)...
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\prepare_windows_bundle.ps1
if errorlevel 1 goto :error
echo [4/5] Building JARVIS PRO...
pyinstaller --noconfirm --clean --windowed --onefile --name "JARVIS-PRO" ^
  --collect-all pyttsx3 --collect-all speech_recognition --collect-all pytesseract ^
  --collect-all PIL --collect-all fitz --collect-all vosk --collect-all openai ^
  --hidden-import pyttsx3.drivers.sapi5 --hidden-import vosk ^
  --add-data "assets;assets" ^
  --add-data "vendor\models;models" ^
  --add-data "vendor\tesseract;tesseract" ^
  --add-data "vendor\THIRD_PARTY_LICENSES;THIRD_PARTY_LICENSES" ^
  --add-data "vendor\THIRD_PARTY_ASSETS.txt;THIRD_PARTY_ASSETS.txt" main.py
if errorlevel 1 goto :error
echo [5/5] Build complete. EXE: dist\JARVIS-PRO.exe
pause
exit /b 0
:error
echo Build failed. Read the error above.
pause
exit /b 1
