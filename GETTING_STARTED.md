# JARVIS PRO — Getting Started

## Project repository

https://github.com/lokeshpandiit/Jarvis-PC

This is separate from the KHATA app repository.

## Download the Windows EXE

1. Open the repository's **Actions** tab.
2. Open the latest successful **JARVIS PRO — Build Windows EXE** run.
3. Download the **JARVIS-PRO-Windows-EXE** artifact.
4. Extract the downloaded artifact ZIP and run `JARVIS-PRO.exe` on Windows.

The latest preview release may also be available under the repository's **Releases** tab after its workflow has completed.

## What is already built into the final EXE

The release EXE is a self-contained Windows one-file build. It includes the Python runtime and application dependencies, offline Vosk Hindi and English speech models, Tesseract OCR, and English/Hindi OCR language data. **Do not download or install Vosk or Tesseract separately.** The app extracts its bundled read-only resources to a temporary runtime folder when it starts.

- Microphone recognition uses the bundled Hindi and English Vosk models in Auto mode. It works offline; microphone audio is not sent to an online speech recognizer.
- Screen text, WhatsApp screen reading, image OCR and scanned-PDF OCR use the bundled Tesseract executable and eng/hin language data.
- PyAudio and the Windows speech/audio Python dependencies are packaged into the EXE. A working Windows microphone, speaker and audio driver are still required.
- JARVIS local speech uses the Windows SAPI voice system through the bundled speech engine. The actual installed Windows voice is managed by Windows, not redistributed inside the EXE. If the preferred British-English male voice is not installed on the PC, JARVIS selects the best available local voice.
- The optional OpenAI API key and optional ElevenLabs voice-clone credentials are user secrets; they are entered in Settings on that PC and are deliberately not baked into the EXE.
- Add an OpenAI API key in the local Settings screen only when you want general cloud answers. Never commit API keys or `.env` to GitHub.
- JARVIS-style local speech is the default and prefers an installed British-English male Windows voice. Use Test JARVIS Voice in Settings. ElevenLabs is optional: select Custom Clone explicitly; a sample is uploaded only after consent and only for your own voice or with the speaker's permission.

## Privacy and action safety

- Personal documents are searched locally only after your explicit command. Settings can add approved folders, including other drives. Document contents, OCR text and extracted personal identifiers are not intended to be sent to Cloud AI.
- General knowledge questions may use the OpenAI API. Ordinary reply text goes to ElevenLabs only when Custom Clone is selected. Private document answers always use local speech output.
- Screen coordinate clicks, double-clicks, typing into the focused app and keyboard presses require a confirmation dialog. OCR text-target clicks and WhatsApp sends also require confirmation.
- Optional WhatsApp aliases such as `my sister = Asha Sharma` can be stored locally in Settings. Matching is exact only; you still manually verify the chat before typing, and a separate confirmation is required to send.
- The visible STOP control interrupts cancellable local file searches, stops speech playback where possible, asks microphone capture to stop once the current capture call returns, and clears an unsent WhatsApp draft. It cannot undo an action already completed.
- Open file refuses executable, script and shortcut file types, including EXE, BAT, CMD, PowerShell, Python and LNK.

## Testing before normal use

A successful GitHub build and passing unit tests do not replace testing on your own PC. Test the microphone, speakers, display scaling, screen OCR, app launching, YouTube controls, WhatsApp draft/confirmation flow and private document search on the target PC. Start with non-sensitive sample files.
