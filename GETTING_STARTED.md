# JARVIS PRO — Getting Started

## Where the project lives

The source of truth is the separate repository:
https://github.com/lokeshpandiit/Jarvis-PC

This repository is independent of the KHATA app.

## Get the Windows EXE

1. Open the repository's **Actions** tab.
2. Open the latest successful **JARVIS PRO — Build Windows EXE** run.
3. Under **Artifacts**, download **JARVIS-PRO-Windows-EXE**.
4. Extract the downloaded artifact ZIP and run `JARVIS-PRO.exe` on Windows.

The automated build is intended to restore the checked-in source archive, verify its SHA-256 checksum, compile the project, run unit/privacy tests, build the Windows executable, and publish the EXE as a workflow artifact. Artifact availability depends on the workflow run finishing successfully.

## First-run setup on the PC

- Install the required local Hindi and/or English Vosk model files and set their model paths in JARVIS settings.
- Install Tesseract OCR locally if you want OCR from scanned images or scanned PDFs.
- Add your OpenAI API key in the local `.env` file for general cloud questions. Never paste the key into GitHub, a public issue, or this chat.
- Configure ElevenLabs only if you choose to use an authorized cloned voice. Upload a voice sample only after reviewing and accepting the provider's consent requirements.

## Privacy and confirmation

- Search of personal documents is initiated only by your explicit command and runs on the PC.
- Personal document contents and extracted Aadhaar/PAN/DOB/marksheet details are not intended to go to cloud AI.
- Offline Vosk recognition is used for the microphone path; there is no online speech-recognition fallback.
- Generic knowledge questions may use the OpenAI API. Voice cloning/synthesis is an optional separate provider path.
- WhatsApp messages must remain drafts until you explicitly confirm sending.
- JARVIS must not autonomously browse files, send messages, or control the PC without your instruction.

## Test boundary

Passing unit tests and a successful Windows build do not replace testing on your own PC. Before normal use, test the microphone, speakers, screen capture, OCR, app launching, website controls, WhatsApp draft/confirmation flow, and local document privacy using non-sensitive sample files first.
