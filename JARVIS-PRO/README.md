# JARVIS PRO — Windows Desktop Assistant

JARVIS PRO is a command-driven Windows desktop assistant. **It never monitors or operates the PC on its own.** Microphone capture starts only when the user presses **Listen**; file search, screen OCR, mouse/keyboard actions and app launches happen only after an explicit command.

## Included in this source build

- Dark desktop interface with a replaceable robot placeholder (`assets/robot.png`).
- Typed commands and one-shot microphone input using **local Vosk speech recognition** (Hindi or English model selected in Settings).
- Local Windows text-to-speech fallback; optional ElevenLabs cloned voice for ordinary, non-private replies.
- Optional OpenAI Responses API knowledge assistant using the default model `gpt-6.1-sol` (editable in Settings).
- Launch Notepad, Calculator, Paint, File Explorer, Task Manager, YouTube, WhatsApp Web and a user-supplied `http`/`https` website.
- Open common folders, files by full path, and locate files by name.
- On-demand local search/read for TXT, Markdown, CSV, LOG, PDF, DOCX and common image formats; scanned PDF/image OCR needs Tesseract installed locally.
- Local-only Aadhaar, PAN, DOB, roll-number and selected profile-detail searches.
- Image cropping by pixel coordinates; original images are not overwritten.
- Screen OCR only after `Read screen`; OCR text-target click offers a confirmation dialog.
- Explicit mouse, keyboard, scroll, volume and YouTube playback controls.
- Staged WhatsApp workflow: search and manually inspect the matching chats, type a draft, then confirm before sending.
- Unit tests and a Windows GitHub Actions workflow for verification and EXE artifact creation.

## Privacy design

- No background file indexing, screen capture, microphone monitoring or autonomous PC operation.
- File discovery and extraction are local. Documents, OCR output and extracted personal details are not attached to OpenAI requests.
- Queries about Aadhaar/PAN/DOB/roll numbers and supported personal fields are routed to local search. The cloud layer has a second guard that rejects common personal-data and local-document requests before making a network call.
- `Read file`, document search, screen OCR, file-name matches and WhatsApp contact OCR results use local TTS only. They bypass ElevenLabs.
- Microphone recognition uses Vosk locally. `SpeechRecognition`/PyAudio are used only to capture microphone audio; the code does not call Google recognition or any other online transcription service. Without a local Vosk model, Listen reports that the model is missing and does not upload audio.
- General knowledge questions are sent to the OpenAI API only when the user enters/utters an unknown question. If cloned speech is configured, ordinary non-private answers are sent to ElevenLabs for speech synthesis.
- A voice sample is sent to ElevenLabs only after the user selects it and accepts a consent dialog. Use only your own voice or a voice for which the speaker gave explicit permission.
- API keys and settings are stored in a local `.env` file during source runs. In a packaged EXE they are stored under the current Windows user's `%APPDATA%\\JARVIS-PRO\\.env`. `.env` is excluded from Git. The file is local plaintext; protect your Windows account and device.
- OneDrive or another sync client may independently sync a folder that the user has configured; JARVIS itself does not upload those files.

## Windows setup from source

1. Install Python 3.11 (64-bit) and choose **Add Python to PATH**.
2. Extract the project folder.
3. Double-click `build_windows.bat` to install dependencies and build `dist\\JARVIS-PRO.exe`.
4. Run `dist\\JARVIS-PRO.exe`.

For source-mode launch, run in PowerShell from the project folder:

```powershell
py -3.11 -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## Offline voice model setup

Download compatible Hindi and/or English Vosk models from the official Vosk model catalogue: <https://alphacephei.com/vosk/models>. Extract the folders on the PC. Open **Settings** and set the Hindi model path and English model path, then choose `hi-IN` or `en-IN`. The small model paths in `.env.example` are examples; make sure the extracted folder names match. The model files are not bundled in the source ZIP or EXE.

Microphone capture uses PyAudio. If its wheel cannot be installed on your Windows/Python combination, microphone input will be unavailable until that dependency is fixed; typed commands still work.

## OCR setup

Install the Tesseract OCR Windows application separately and make sure `tesseract.exe` is on PATH. The `pytesseract` Python package is only a wrapper. Scanned-PDF OCR also uses PyMuPDF.

## Example commands

```text
Open Notepad
Open Calculator
Open Documents
Open Downloads
Open website https://example.com
Open folder C:\\Users\\YourName\\Documents
Open file C:\\Users\\YourName\\Documents\\example.pdf
Find file named marksheet.pdf
Read file C:\\Users\\YourName\\Documents\\example.pdf
Search my files for roll number
Find my Aadhaar number
मेरे आधार नंबर बताओ
Read screen
Click text Sign in
Click at 500, 300
Double click at 500, 300
Move mouse to 500, 300
Type text Hello
Press key ctrl+a
Video 10 seconds forward
Video 10 seconds back
YouTube fullscreen
Search WhatsApp contact Sister
Prepare WhatsApp message to Sister: I will call you later
Type WhatsApp draft
Send WhatsApp message
Crop image C:\\Photos\\photo.jpg | 0,0,500,400 | C:\\Photos\\photo-crop.jpg
```

For crop, the four numbers are `x,y,width,height` in pixels. Use `|` to separate source path, crop values and optional output path.

## WhatsApp safety and limitations

JARVIS cannot reliably infer that an entry in WhatsApp is definitely “your sister” or another family member. It types the requested contact label into the visible WhatsApp Web search, shows OCR-visible possible matches, and requires you to inspect and open the correct chat. After `Type WhatsApp draft`, inspect both chat and exact message. `Send WhatsApp message` displays a final confirmation before pressing Enter. Correct WhatsApp window focus is required.

## Cloud AI and custom voice setup

1. Open **Settings** and enter your OpenAI API key. The default model is `gpt-6.1-sol`; use another model ID only if it is available to your API project. Model catalogue: <https://developers.openai.com/api/docs/models>.
2. Enter an ElevenLabs API key only when you want cloned-voice output.
3. Choose **Upload Voice & Clone**, select an audio sample, and accept the consent dialog only for your own voice or with the speaker's explicit permission.
4. API keys and the returned voice ID are stored locally. Never put `.env` or API keys into GitHub.

Cloud AI cannot invoke mouse, keyboard, app launch, file, screen or WhatsApp actions. Those remain in the local explicit-command layer. Cloud AI/ElevenLabs use requires internet access and may incur provider charges or plan limits.

## Known limitations before first Windows test

- OCR is text recognition, not full semantic vision. It cannot understand unlabeled icons or prove a WhatsApp contact's identity.
- YouTube shortcuts send keys to the focused browser tab; click the video first.
- Screen coordinates vary with display scaling and monitor arrangement.
- Tesseract must be installed separately; its executable is not bundled.
- Vosk model folders must be downloaded separately; model downloads are not bundled.
- The robot graphic is a placeholder. Add your image as `assets\\robot.png` before building to replace it.
- This source has been compile-checked and unit-tested in the development environment. A real Windows build, microphone, display scaling, Tesseract, WhatsApp login and final PC behavior still need testing on your laptop.

## Checks

```powershell
python -m compileall -q .
python -m unittest discover -s tests -v
```

## Publish source from Windows (fallback)

If using Git locally, install Git for Windows and sign in with Git Credential Manager. Double-click `publish_to_github.bat`; it clones `https://github.com/lokeshpandiit/Jarvis-PC.git`, copies the project while excluding local build folders, and pushes to `main`. The GitHub Actions workflow then verifies source and attempts a Windows EXE build.
