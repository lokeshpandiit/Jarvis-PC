# JARVIS PRO — Windows Desktop Assistant

Command-driven Windows desktop assistant. It performs actions only after explicit typed or spoken commands; no background monitoring or autonomous operation.

## Features
- Dark desktop UI with replaceable robot avatar.
- Typed commands, one-shot voice input and optional spoken replies.
- Open Windows apps, files and folders.
- On-demand local document search/read: TXT, MD, CSV, LOG, PDF, DOCX and common image formats.
- OCR for images, screen text on request and scanned PDF pages.
- Image cropping by pixel coordinates without overwriting the original.
- Mouse/keyboard control and YouTube media shortcuts.
- Staged WhatsApp Web message draft with confirmation before sending.
- Unit tests and Windows GitHub Actions workflow.

## Setup
1. Install Python 3.11 (64-bit).
2. Extract source and run `build_windows.bat`.
3. The script installs dependencies and creates `dist/JARVIS-PRO.exe`.

Install Tesseract OCR separately for image/scanned-PDF OCR.

## Privacy and safety
- No background file scans, screen capture or autonomous actions.
- Local file search/OCR runs only after explicit commands.
- No document upload feature is implemented.
- Voice recognition uses Google's speech recognition service when Listen is pressed; audio is sent to that service. Typed commands avoid this.
- WhatsApp recipient selection and verification remain manual; sending requires explicit confirmation.

## Limitations
OCR does not understand unlabeled icons. WhatsApp does not automatically resolve a nickname to a phone contact. The Windows executable and real hardware behavior require testing on a Windows PC; source-level tests do not establish a production-ready binary.
