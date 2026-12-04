# JARVIS PRO — Windows Desktop Assistant

JARVIS PRO is a command-driven Windows desktop assistant. It is designed to act only after an explicit typed or spoken instruction. It does not intentionally perform background monitoring or autonomous PC actions.

## Planned and implemented modules

- Dark desktop interface with a replaceable robot avatar.
- Typed commands and one-shot microphone input. Common PC, screen, media and WhatsApp commands accept Hindi/Hinglish as well as English phrases.
- Open Windows applications, files, folders, and approved web pages.
- On-demand local document search and reading, including common text formats, PDF, DOCX, and image OCR. Settings can add extra approved folders on other drives.
- Image crop operations using pixel coordinates while preserving the original file.
- Screen text extraction only when requested.
- Keyboard/mouse controls and YouTube media shortcuts.
- WhatsApp Web draft workflow with confirmation before pasting into the active chat and a separate confirmation before sending.
- Cloud AI for general questions; it must not receive local file contents or personal identifiers.
- Local Vosk speech recognition with Hindi, English, or Auto Hindi + English mode; Auto tries both installed local models.
- Default speech output uses a JARVIS-inspired local system voice profile, preferring an installed British-English male voice and a calm speaking rate. It is an original system-voice configuration, not an imitation of a film actor. Optional cloned voice remains opt-in and requires explicit upload consent.

## Privacy model

- Personal documents are searched on the PC only after an explicit command.
- Aadhaar, PAN, date-of-birth, roll-number, and personal-profile lookups are routed to local search before the Cloud AI path.
- Private document/screen results use local speech output and must not be sent to the optional voice-cloning provider.
- Microphone recognition is designed to use Vosk locally. No cloud speech-recognition fallback is intended.
- General knowledge questions may be sent to the configured OpenAI API when the user asks them. Ordinary replies use the local JARVIS voice unless Custom Clone is explicitly selected in Settings.
- JARVIS does not upload documents or extracted personal data as part of local search.
- If documents live in folders independently synchronized by OneDrive or another sync service, that external service may still sync them outside JARVIS.

## Setup (Windows)

1. Install Python 3.11 x64.
2. Extract the complete source package.
3. Configure local API credentials in .env (never commit .env).
4. Install Hindi and English Vosk models locally and set VOSK_MODEL_PATH_HI / VOSK_MODEL_PATH_EN; select Auto to try both offline.
5. Install Tesseract OCR separately if image or scanned-PDF OCR is required.
6. Run build_windows.bat to build dist/JARVIS-PRO.exe.

For frozen EXE builds, user settings are stored under %APPDATA%\JARVIS-PRO; API keys and voice models are excluded from the source archive.

## Validation status

The latest source package is checked by the GitHub Windows build workflow; refer to the latest successful Actions run for the exact test count. A native Windows EXE build, microphone, speakers, screen capture, WhatsApp workflow, and PC-specific behavior still require end-to-end testing on a Windows PC.

## Important limitations

- Vosk model files must be installed locally before offline microphone transcription works. Auto Hindi + English mode uses the model(s) present locally; both are recommended.
- A cloned voice requires an authorized voice sample and a separate explicit upload consent. It is not activated unless Custom Clone is explicitly selected.
- General cloud AI and optional cloned-voice synthesis require internet access and provider credentials.
- WhatsApp sending should always be reviewed and confirmed by the user.


## STOP and action safeguards

JARVIS includes a visible STOP control. It cancels further steps in cancellable local file searches, stops speech playback where possible, asks the microphone worker to stop after its current capture call returns, and clears any staged WhatsApp draft. It cannot undo a click, message or other action that has already completed.

Coordinate clicks, double-clicks, typing into the focused window and keyboard presses show a local confirmation dialog before execution. OCR-based text clicks and WhatsApp sends also require confirmation. PyAutoGUI's built-in top-left-corner failsafe is enabled.

For safety, the normal Open file command will not launch EXE, BAT, CMD, PowerShell, Python, shortcut or other executable/script file types. Use named application commands for supported programs. These confirmations reduce accidental actions but do not prove an arbitrary screen target is safe.


## Local WhatsApp contact aliases

You can define exact local aliases such as `my sister = Asha Sharma` in Settings → Contact Aliases. The mapping is stored as JSON under the per-user JARVIS data folder (on Windows, `%APPDATA%\\JARVIS-PRO\\whatsapp_contact_aliases.json`). JARVIS performs exact alias matching only; it does not read or upload your address book, guess a person, or automatically select a chat. It still opens WhatsApp Web for you to search and manually verify the right conversation, and sending requires a separate confirmation.
