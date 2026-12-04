# JARVIS PRO — Windows Desktop Assistant

JARVIS PRO is a command-driven Windows desktop assistant. It is designed to act only after an explicit typed or spoken instruction. It does not intentionally perform background monitoring or autonomous PC actions.

## Planned and implemented modules

- Dark desktop interface with a replaceable robot avatar.
- Typed commands and one-shot microphone input. Common PC, screen, media and WhatsApp commands accept Hindi/Hinglish as well as English phrases.
- Open Windows applications, files, folders, and approved web pages.
- On-demand local document search and reading, including common text formats, PDF, DOCX, and image OCR. The final EXE bundles Tesseract plus English and Hindi OCR data. Settings can add extra approved folders on other drives.
- Image crop operations using pixel coordinates while preserving the original file.
- Screen text extraction only when requested.
- Keyboard/mouse controls and YouTube media shortcuts.
- WhatsApp Web draft workflow with confirmation before pasting into the active chat and a separate confirmation before sending.
- Cloud AI for general questions; it must not receive local file contents or personal identifiers.
- Bundled local Vosk Hindi and English speech models (Auto tries both). The final EXE contains the model files, so no model download is needed on the target PC.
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
4. For a source build, `build_windows.bat` runs `scripts/prepare_windows_bundle.ps1` to download the offline speech models and OCR runtime/data on the build PC.
5. The resulting EXE carries those files. No separate Python, Vosk-model or Tesseract installation is needed on the target PC.

For frozen EXE builds, user settings are stored under %APPDATA%\JARVIS-PRO. API keys and personal files are never embedded; the bundled offline speech models and OCR engine/data are included in the EXE.

## Validation status

The GitHub Windows workflow validates bundled Vosk folders and confirms that bundled Tesseract can see English, Hindi and orientation data before it builds the EXE. Microphone, speakers, screen capture, WhatsApp and PC-specific behavior still need end-to-end testing on the target PC.

## Important limitations

- The final EXE includes the small Hindi Vosk model and small English-US Vosk model; both run locally when microphone input is requested.
- A cloned voice requires an authorized voice sample and a separate explicit upload consent. It is not activated unless Custom Clone is explicitly selected.
- General cloud AI and optional cloned-voice synthesis require internet access and provider credentials. Default local speech uses Windows SAPI voices already available on the PC; the exact voice depends on that Windows installation.
- WhatsApp sending should always be reviewed and confirmed by the user.


## STOP and action safeguards

JARVIS includes a visible STOP control. It cancels further steps in cancellable local file searches, stops speech playback where possible, asks the microphone worker to stop after its current capture call returns, and clears any staged WhatsApp draft. It cannot undo a click, message or other action that has already completed.

Coordinate clicks, double-clicks, typing into the focused window and keyboard presses show a local confirmation dialog before execution. OCR-based text clicks and WhatsApp sends also require confirmation. PyAutoGUI's built-in top-left-corner failsafe is enabled.

For safety, the normal Open file command will not launch EXE, BAT, CMD, PowerShell, Python, shortcut or other executable/script file types. Use named application commands for supported programs. These confirmations reduce accidental actions but do not prove an arbitrary screen target is safe.


## Local WhatsApp contact aliases

You can define exact local aliases such as `my sister = Asha Sharma` in Settings → Contact Aliases. The mapping is stored as JSON under the per-user JARVIS data folder (on Windows, `%APPDATA%\\JARVIS-PRO\\whatsapp_contact_aliases.json`). JARVIS performs exact alias matching only; it does not read or upload your address book, guess a person, or automatically select a chat. It still opens WhatsApp Web for you to search and manually verify the right conversation, and sending requires a separate confirmation.


## Self-contained Windows release

The Windows release EXE bundles the Python application dependencies, offline Hindi and English Vosk models, Tesseract OCR executable, and English/Hindi OCR language data. Install neither Vosk nor Tesseract separately. Microphone and speaker hardware/drivers remain Windows requirements. Local speech uses Windows SAPI voices installed on the PC; the EXE cannot redistribute Microsoft's proprietary system voices. OpenAI and ElevenLabs credentials remain optional local settings and are never embedded in the public build.
