import os, re, subprocess, webbrowser, sys, threading
from pathlib import Path

from .contact_aliases import resolve_contact_alias
from .app_paths import configure_bundled_tesseract

try:
    import pyautogui
except Exception:
    pyautogui = None

# Optional document readers. JARVIS still starts if one is not installed.
try:
    from pypdf import PdfReader
except Exception:
    PdfReader = None
try:
    from docx import Document
except Exception:
    Document = None
try:
    import fitz  # PyMuPDF: renders scanned PDF pages for OCR
except Exception:
    fitz = None
try:
    from PIL import Image
    import pytesseract
except Exception:
    Image = None
    pytesseract = None

if pytesseract is not None:
    try:
        configure_bundled_tesseract(pytesseract)
    except Exception:
        pass


class CommandEngine:
    SEARCH_EXTENSIONS = {".txt", ".md", ".csv", ".log", ".pdf", ".docx", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
    MAX_FILE_MB = 40
    MAX_SCAN_FILES = 5000
    BLOCKED_OPEN_SUFFIXES = {
        ".exe", ".com", ".bat", ".cmd", ".ps1", ".psm1", ".vbs",
        ".vbe", ".js", ".jse", ".wsf", ".wsh", ".scr", ".msi",
        ".msp", ".reg", ".lnk", ".hta", ".cpl", ".pif", ".jar",
        ".application", ".appref-ms", ".desktop", ".py", ".pyw", ".sh", ".bash", ".url",
    }

    def __init__(self, logger, confirm_action=None):
        self.log = logger
        self.confirm_action = confirm_action
        self.whatsapp_draft = None
        self.whatsapp_typed = False
        self.last_result_private = False
        self._cancel_event = threading.Event()
        if pyautogui is not None:
            # PyAutoGUI's top-left-corner emergency failsafe remains enabled.
            pyautogui.FAILSAFE = True
            pyautogui.PAUSE = 0.08

    def reset_cancel(self):
        """Prepare a fresh user-started command before dispatching it."""
        self._cancel_event.clear()

    def cancel(self):
        """Stop cancellable local work and discard any staged WhatsApp message."""
        self._cancel_event.set()
        self.whatsapp_draft = None
        self.whatsapp_typed = False

    def is_cancelled(self):
        return self._cancel_event.is_set()

    def _confirm(self, title, detail):
        if self.is_cancelled() or self.confirm_action is None:
            return False
        return bool(self.confirm_action(f"{title}\n\n{detail}"))

    @staticmethod
    def _local_search_roots():
        """Configured folders are scanned only after an explicit local-search command."""
        configured = os.getenv("JARVIS_SEARCH_PATHS", "").strip()
        if configured:
            roots = [Path(os.path.expandvars(os.path.expanduser(x.strip().strip('"'))))
                     for x in configured.split(";") if x.strip()]
        else:
            home = Path.home()
            roots = [home / "Documents", home / "Desktop", home / "Downloads"]
        # De-duplicate without changing the configured order.
        unique = []
        seen = set()
        for root in roots:
            key = str(root.resolve(strict=False)).casefold()
            if key not in seen:
                seen.add(key)
                unique.append(root)
        return unique

    def _iter_local_files(self):
        scanned = 0
        for root in self._local_search_roots():
            if not root.exists() or not root.is_dir():
                continue
            try:
                for path in root.rglob("*"):
                    if self.is_cancelled():
                        return
                    if path.is_file() and path.suffix.lower() in self.SEARCH_EXTENSIONS:
                        yield path
                        scanned += 1
                        if scanned >= self.MAX_SCAN_FILES:
                            return
            except (OSError, PermissionError):
                self.log(f"Skipped an inaccessible local folder: {root}")

    def run(self, text):
        q = text.lower().strip()
        # Common Hindi/Hinglish phrases map to the same explicit commands.
        aliases = {
            "नोटपैड खोलो": "open notepad", "notepad kholo": "open notepad",
            "कैलकुलेटर खोलो": "open calculator", "calculator kholo": "open calculator",
            "पेंट खोलो": "open paint", "paint kholo": "open paint",
            "फाइल एक्सप्लोरर खोलो": "open file explorer", "file explorer kholo": "open file explorer",
            "दस्तावेज़ खोलो": "open documents", "डॉक्यूमेंट खोलो": "open documents",
            "डाउनलोड खोलो": "open downloads", "डेस्कटॉप खोलो": "open desktop",
            "व्हाट्सएप खोलो": "open whatsapp", "यूट्यूब खोलो": "open youtube",
            "ऊपर स्क्रॉल करो": "scroll up", "नीचे स्क्रॉल करो": "scroll down",
            "आवाज़ बढ़ाओ": "volume up", "आवाज बढ़ाओ": "volume up",
            "आवाज़ कम करो": "volume down", "आवाज कम करो": "volume down",
            "वीडियो चलाओ": "youtube play", "वीडियो रोक दो": "youtube pause",
            "वीडियो फुलस्क्रीन करो": "youtube fullscreen", "फुल स्क्रीन करो": "youtube fullscreen",
            "स्क्रीन पढ़ो": "read screen", "स्क्रीन का टेक्स्ट पढ़ो": "read screen",
            "रुको": "stop", "रोक दो": "stop", "जार्विस रुको": "stop",
        }
        if q in aliases:
            text = aliases[q]
            q = text.casefold().strip()
        else:
            prefix_aliases = (
                ("व्हाट्सएप संपर्क खोजो ", "Search WhatsApp contact "),
                ("व्हाट्सएप संदेश तैयार करो ", "Prepare WhatsApp message to "),
                ("व्हाट्सएप मैसेज तैयार करो ", "Prepare WhatsApp message to "),
            )
            for source_prefix, target_prefix in prefix_aliases:
                if q.startswith(source_prefix):
                    text = target_prefix + text[len(source_prefix):]
                    q = text.casefold().strip()
                    break
        self.last_result_private = False

        if q in {"stop", "stop jarvis", "cancel", "cancel action", "रुको", "रोक दो", "बंद करो", "जार्विस रुको"}:
            self.cancel()
            return "Stopped cancellable work and cleared any staged WhatsApp draft. Actions already completed cannot be undone."
        if self.is_cancelled():
            return "Stopped. No new action was started."

        # Sensitive personal-record requests are ALWAYS handled locally and must
        # never fall through to the cloud knowledge model.
        private_kind = self._private_record_intent(q)
        if private_kind:
            self.last_result_private = True
            if private_kind.startswith("search:"):
                term = private_kind.split(":", 1)[1]
                return self.search_documents(term)
            return self.find_private_record(private_kind)

        common_folders = {
            "open documents": Path.home() / "Documents",
            "open downloads": Path.home() / "Downloads",
            "open desktop": Path.home() / "Desktop",
        }
        if q in common_folders:
            folder = common_folders[q]
            if not folder.exists():
                return f"Folder not found: {folder}"
            self._open_path(folder)
            return f"Opened {q[5:]} folder."

        if q.startswith("open website "):
            from urllib.parse import urlparse
            address = text[len("open website "):].strip()
            parsed = urlparse(address if "://" in address else "https://" + address)
            if parsed.scheme not in ("http", "https") or not parsed.netloc:
                return "Use a valid http or https website address."
            webbrowser.open(parsed.geturl())
            return f"Opened website: {parsed.netloc}"

        if q.startswith("open folder "):
            folder = Path(os.path.expandvars(os.path.expanduser(text[12:].strip().strip('"'))))
            if not folder.exists() or not folder.is_dir():
                return "Folder not found. Please provide its full path."
            if os.name == "nt":
                os.startfile(str(folder))
            else:
                subprocess.Popen(["xdg-open", str(folder)])
            return f"Opened folder: {folder}"

        if q.startswith("find file named "):
            self.last_result_private = True
            return self.find_file_by_name(text[len("find file named "):].strip())

        if q.startswith("read file "):
            self.last_result_private = True
            target = Path(os.path.expandvars(os.path.expanduser(text[10:].strip().strip('"'))))
            if not target.exists() or not target.is_file():
                return "File not found. Please provide its full path."
            content, note = self._extract_text(target, ocr_scanned_pdf=True)
            if note and not content:
                return f"Could not read file: {note}"
            return (f"Contents of {target.name}:\n" + (content or "[No readable text]")[:6000])

        if q.startswith("crop image "):
            return self.crop_image_command(text[len("crop image "):].strip())

        # WhatsApp workflow is deliberately staged: prepare -> user selects chat -> type draft -> confirm send.
        if q in ("open whatsapp", "whatsapp kholo"):
            webbrowser.open("https://web.whatsapp.com")
            return "Opened WhatsApp Web. Sign in if needed, then use the prepare command. I will not choose a contact automatically."
        if q.startswith("prepare whatsapp message to "):
            payload = text[len("prepare whatsapp message to "):]
            if ":" not in payload:
                return "Use: Prepare WhatsApp message to Contact Name: your message"
            requested_contact, message = payload.split(":", 1)
            requested_contact, message = requested_contact.strip(), message.strip()
            if not requested_contact or not message:
                return "Both contact name and message are required."
            contact = resolve_contact_alias(requested_contact)
            alias_used = contact is not None
            if not alias_used:
                relationship_starts = ("my ", "mera ", "meri ", "mere ", "मेरा ", "मेरी ", "मेरे ")
                if requested_contact.casefold().startswith(relationship_starts):
                    return (f"No exact local WhatsApp alias is saved for '{requested_contact}'. "
                            "Open Settings → Manage WhatsApp Aliases and map it to the exact contact name. "
                            "No contact was searched or selected.")
                contact = requested_contact
            self.whatsapp_draft = {"contact": contact, "message": message}
            self.whatsapp_typed = False
            webbrowser.open("https://web.whatsapp.com")
            alias_note = (f" Local alias '{requested_contact}' matched exactly to '{contact}'."
                          if alias_used else "")
            return (f"Draft prepared for {contact}.{alias_note} WhatsApp Web is opening. "
                    "Manually search and verify the correct chat, then say 'Type WhatsApp draft'. Nothing has been sent.")
        if q == "type whatsapp draft":
            if self.is_cancelled():
                return "Stopped. WhatsApp draft was not typed."
            if not self.whatsapp_draft:
                return "No WhatsApp draft is prepared. Use 'Prepare WhatsApp message to Name: message' first."
            self._require_pyautogui()
            detail = (f"Paste this WhatsApp draft into the currently focused field?\n"
                      f"Contact label: {self.whatsapp_draft['contact']}\n"
                      f"Message: {self.whatsapp_draft['message']}\n\n"
                      "Confirm only after you have opened and checked the correct WhatsApp chat.")
            if not self._confirm("Confirm WhatsApp draft paste", detail):
                return "Cancelled. WhatsApp draft was not pasted."
            if self.is_cancelled():
                return "Stopped. WhatsApp draft was not pasted."
            try:
                import pyperclip
                pyperclip.copy(self.whatsapp_draft["message"])
                pyautogui.hotkey("ctrl", "v")
            except Exception as exc:
                return f"Could not paste the draft. Install pyperclip. Details: {type(exc).__name__}"
            self.whatsapp_typed = True
            return (f"Draft text pasted into the currently focused field for {self.whatsapp_draft['contact']}. "
                    "Check the chat and message carefully. It has NOT been sent.")
        if q == "send whatsapp message":
            if self.is_cancelled():
                return "Stopped. WhatsApp message was not sent."
            if not self.whatsapp_draft or not self.whatsapp_typed:
                return "No typed WhatsApp draft is ready. Prepare it and type it into the verified chat first."
            if self.confirm_action is None:
                return "Confirmation dialog unavailable. Nothing was sent."
            detail = (f"Send this WhatsApp message?\nContact: {self.whatsapp_draft['contact']}\n"
                      f"Message: {self.whatsapp_draft['message']}\n\n"
                      "Confirm only if the correct chat and message are visible.")
            if not self.confirm_action(detail):
                return "Send cancelled. Message was not sent."
            if self.is_cancelled():
                return "Stopped. WhatsApp message was not sent."
            self._require_pyautogui()
            pyautogui.press("enter")
            self.whatsapp_draft = None
            self.whatsapp_typed = False
            return "Enter pressed after your confirmation. Verify delivery status in WhatsApp."
        if q.startswith("search whatsapp contact "):
            contact = text[len("search whatsapp contact "):].strip()
            if not contact:
                return "Use: Search WhatsApp contact Contact Name"
            self.last_result_private = True
            return self.search_whatsapp_contact(contact)
        if q == "cancel whatsapp draft":
            self.whatsapp_draft = None
            self.whatsapp_typed = False
            return "WhatsApp draft cleared. No message was sent."
        # Explicitly invoked actions only; no background scanning or autonomous operation.
        # Screen access is captured only when the user asks for it.
        if q in ("read screen", "what is on my screen", "screen text padho", "स्क्रीन पढ़ो"):
            self.last_result_private = True
            return self.read_screen()
        if q.startswith("click text "):
            phrase = text[len("click text "):].strip()
            if not phrase:
                return "Tell me the exact visible button or text, e.g. Click text Sign in."
            return self.click_visible_text(phrase)
        if q.startswith("click at "):
            self._require_pyautogui()
            coords = self._parse_coordinates(text[9:])
            if not self._confirm("Confirm mouse click", f"Click once at screen position {coords[0]}, {coords[1]}?"):
                return "Cancelled. Nothing was clicked."
            if self.is_cancelled():
                return "Stopped. Nothing was clicked."
            pyautogui.click(*coords)
            return f"Clicked at screen position {coords[0]}, {coords[1]}."
        if q.startswith("double click at "):
            self._require_pyautogui()
            coords = self._parse_coordinates(text[15:])
            if not self._confirm("Confirm double-click", f"Double-click at screen position {coords[0]}, {coords[1]}?"):
                return "Cancelled. Nothing was clicked."
            if self.is_cancelled():
                return "Stopped. Nothing was clicked."
            pyautogui.doubleClick(*coords)
            return f"Double-clicked at screen position {coords[0]}, {coords[1]}."
        if q.startswith("move mouse to "):
            self._require_pyautogui()
            coords = self._parse_coordinates(text[14:])
            pyautogui.moveTo(*coords, duration=0.25)
            return f"Moved mouse to {coords[0]}, {coords[1]}."
        if q.startswith("type text "):
            self._require_pyautogui()
            value = text[10:]
            if not value:
                return "No text provided."
            preview = value if len(value) <= 240 else value[:240] + "…"
            if not self._confirm("Confirm typing", f"Type this text into the currently focused field?\n\n{preview}"):
                return "Cancelled. No text was typed."
            if self.is_cancelled():
                return "Stopped. No text was typed."
            try:
                import pyperclip
                pyperclip.copy(value)
                pyautogui.hotkey("ctrl", "v")
            except Exception:
                # Fallback is suitable for basic Latin text only.
                pyautogui.write(value, interval=0.02)
            return "Pasted the requested text into the currently focused field."
        if q.startswith("press key "):
            self._require_pyautogui()
            key = q[10:].strip()
            allowed = {"enter", "tab", "esc", "escape", "space", "backspace",
                       "delete", "home", "end", "up", "down", "left", "right",
                       "ctrl+a", "ctrl+c", "ctrl+v", "ctrl+x", "ctrl+z",
                       "ctrl+s", "ctrl+f", "alt+tab"}
            if key not in allowed:
                return "Allowed: Enter, Tab, Esc, Space, Backspace, Delete, Home, End, arrows, Ctrl+A/C/V/X/Z/S/F, Alt+Tab."
            if not self._confirm("Confirm keyboard action", f"Press {key} in the currently focused window?"):
                return "Cancelled. No key was pressed."
            if self.is_cancelled():
                return "Stopped. No key was pressed."
            if "+" in key:
                pyautogui.hotkey(*key.split("+"))
            else:
                pyautogui.press(key)
            return f"Pressed {key}."
        app_commands = {
            "open notepad": ["notepad.exe"],
            "open calculator": ["calc.exe"],
            "open paint": ["mspaint.exe"],
            "open file explorer": ["explorer.exe"],
            "open task manager": ["taskmgr.exe"],
        }
        if q in app_commands:
            subprocess.Popen(app_commands[q])
            return f"{q[5:].title()} opened."
        if q in ("notepad kholo", "notepad खोलो"):
            subprocess.Popen(["notepad.exe"])
            return "Notepad opened."

        if "open youtube" in q or "youtube kholo" in q or "youtube खोलो" in q:
            webbrowser.open("https://www.youtube.com")
            return "Opened YouTube in your default browser."

        if q in ("scroll down", "neeche scroll karo", "नीचे स्क्रॉल करो"):
            self._require_pyautogui()
            pyautogui.scroll(-5)
            return "Scrolled down."

        if q in ("scroll up", "upar scroll karo", "ऊपर स्क्रॉल करो"):
            self._require_pyautogui()
            pyautogui.scroll(5)
            return "Scrolled up."

        if q in ("volume up", "awaaz badhao", "आवाज़ बढ़ाओ"):
            self._require_pyautogui()
            pyautogui.press("volumeup", presses=3)
            return "Volume increased."

        if q in ("volume down", "awaaz kam karo", "आवाज़ कम करो"):
            self._require_pyautogui()
            pyautogui.press("volumedown", presses=3)
            return "Volume decreased."

        if q in ("play pause", "pause video", "video pause karo"):
            self._require_pyautogui()
            pyautogui.press("space")
            return "Play/Pause toggled."


        # YouTube/browser media controls. These send keys to the currently focused
        # browser tab; user must first open/focus the YouTube video.
        youtube_keys = {
            "video 10 seconds forward": ("l", 1),
            "youtube 10 seconds forward": ("l", 1),
            "video 10 seconds back": ("j", 1),
            "youtube 10 seconds back": ("j", 1),
            "video 5 seconds forward": ("right", 1),
            "video 5 seconds back": ("left", 1),
            "youtube fullscreen": ("f", 1),
            "fullscreen video": ("f", 1),
            "exit fullscreen": ("esc", 1),
            "youtube mute": ("m", 1),
            "youtube unmute": ("m", 1),
        }
        if q in youtube_keys:
            self._require_pyautogui()
            key, presses = youtube_keys[q]
            pyautogui.press(key, presses=presses)
            return f"Sent {key} to the active browser tab. Make sure the YouTube video is focused."

        if q in ("youtube play", "youtube pause", "youtube play pause", "video play", "video pause"):
            self._require_pyautogui()
            pyautogui.press("k")
            return "YouTube Play/Pause toggled. Make sure the video is focused."

        if q.startswith("open file "):
            target = text[10:].strip().strip('"')
            if not target:
                return "Tell me the full file path after 'Open file'."
            path = Path(os.path.expandvars(os.path.expanduser(target)))
            if not path.exists() or not path.is_file():
                return "I couldn't find that file. Please provide its full path."
            if path.suffix.lower() in self.BLOCKED_OPEN_SUFFIXES:
                return (f"For safety, Open file will not launch {path.suffix} executable/script files. "
                        "Use a reviewed application command or open the file manually in Windows.")
            self._open_path(path)
            return f"Opened file: {path}"

        prefixes = (
            "search my documents for", "search my files for",
            "find in my documents", "find in my files",
            "मेरी फाइलों में खोजो", "मेरे डॉक्यूमेंट में खोजो"
        )
        for prefix in prefixes:
            if q.startswith(prefix):
                term = text[len(prefix):].strip(" :")
                if not term:
                    return "Please say the name, number or exact text to search for."
                self.last_result_private = True
                return self.search_documents(term)

        return ("I don't have an action for that command yet. "
                "Try: Open Notepad, Open YouTube, Scroll down, Volume up, "
                "or 'Search my files for [text]'.")

    def _parse_coordinates(self, raw):
        try:
            parts = [int(x.strip()) for x in raw.replace(",", " ").split()]
            if len(parts) != 2:
                raise ValueError
            x, y = parts
            if x < 0 or y < 0:
                raise ValueError
            if pyautogui is not None:
                width, height = pyautogui.size()
                if x >= width or y >= height:
                    raise ValueError
            return x, y
        except ValueError:
            raise ValueError("Use valid screen coordinates, for example: Click at 500, 300.")

    @staticmethod
    def _ocr_language():
        return os.getenv("JARVIS_OCR_LANG", "eng+hin").strip() or "eng"

    def _ocr_screen_data(self):
        if Image is None or pytesseract is None:
            raise RuntimeError("OCR components are unavailable in this build.")
        screenshot = pyautogui.screenshot()
        return pytesseract.image_to_data(
            screenshot, lang=self._ocr_language(), output_type=pytesseract.Output.DICT
        )

    def _find_ocr_box(self, data, phrase):
        wanted = re.sub(r"\s+", " ", phrase).strip().casefold().split()
        tokens = []
        for i, raw in enumerate(data.get("text", [])):
            word = re.sub(r"[^\w@.-]", "", raw).casefold()
            if word:
                tokens.append((word, i))
        for start in range(len(tokens) - len(wanted) + 1):
            candidate = [t[0] for t in tokens[start:start + len(wanted)]]
            if candidate != wanted:
                continue
            indexes = [t[1] for t in tokens[start:start + len(wanted)]]
            lines = {(data["block_num"][i], data["par_num"][i], data["line_num"][i]) for i in indexes}
            if len(lines) != 1:
                continue
            left = min(int(data["left"][i]) for i in indexes)
            top = min(int(data["top"][i]) for i in indexes)
            right = max(int(data["left"][i]) + int(data["width"][i]) for i in indexes)
            bottom = max(int(data["top"][i]) + int(data["height"][i]) for i in indexes)
            return left, top, right, bottom
        return None

    def search_whatsapp_contact(self, contact):
        """Search the visible WhatsApp Web UI; never select a contact automatically."""
        self._require_pyautogui()
        if Image is None or pytesseract is None:
            return "WhatsApp contact search needs Pillow, pytesseract and the Tesseract OCR Windows app."
        try:
            data = self._ocr_screen_data()
            search_box = self._find_ocr_box(data, "Search or start a new chat")
            if search_box is None:
                search_box = self._find_ocr_box(data, "Search")
            if search_box is None:
                return ("I couldn't detect the WhatsApp search field. Open WhatsApp Web and click its search field manually, "
                        "then use 'Type text " + contact + "'. I did not click anything.")
            left, top, right, bottom = search_box
            center = ((left + right) // 2, (top + bottom) // 2)
            if self.confirm_action is None or not self.confirm_action(
                f"WhatsApp search field detected at {center}. Click it and search for '{contact}'?"
            ):
                return "Cancelled. WhatsApp was not searched."
            pyautogui.click(*center)
            import pyperclip
            pyperclip.copy(contact)
            pyautogui.hotkey("ctrl", "a")
            pyautogui.hotkey("ctrl", "v")
            import time
            time.sleep(1.0)
            result_data = self._ocr_screen_data()
            grouped = {}
            for i, raw in enumerate(result_data.get("text", [])):
                word = raw.strip()
                if not word:
                    continue
                key = (result_data["block_num"][i], result_data["par_num"][i], result_data["line_num"][i])
                grouped.setdefault(key, []).append(word)
            lines = [" ".join(words) for words in grouped.values()]
            matches = [line for line in lines if contact.casefold() in line.casefold()]
            if matches:
                return ("Possible visible WhatsApp search results (not identity-verified):\n- " +
                        "\n- ".join(matches[:8]) +
                        "\nCheck the matching person yourself, then use 'Click text Exact Visible Name' to open the chat. "
                        "I have not selected a contact or sent a message.")
            preview = "\n".join(lines[:18])
            return ("I entered the requested name, but OCR could not confirm a matching result. "
                    "Review the visible WhatsApp list manually.\nVisible text: " + preview[:1200])
        except Exception as exc:
            return f"WhatsApp contact search failed safely: {type(exc).__name__}: {exc}"

    def click_visible_text(self, phrase):
        """Find visible OCR text and ask the user before clicking its bounding box."""
        self._require_pyautogui()
        if Image is None or pytesseract is None:
            return "Text-based screen clicking needs Pillow, pytesseract and the Tesseract OCR Windows app."
        try:
            data = self._ocr_screen_data()
            match = self._find_ocr_box(data, phrase)
            if match is None:
                return f"I couldn't find the exact visible text '{phrase}'. Try Read screen to inspect what is visible."
            left, top, right, bottom = match
            center = ((left + right) // 2, (top + bottom) // 2)
            if self.confirm_action is None:
                return "A confirmation dialog is unavailable, so I did not click anything."
            approved = self.confirm_action(
                f"JARVIS found: {phrase}\nScreen box: ({left}, {top}) to ({right}, {bottom})\n"
                f"Click its center at {center[0]}, {center[1]}?"
            )
            if not approved:
                return "Cancelled. Nothing was clicked."
            pyautogui.click(*center)
            return f"Clicked the visible text '{phrase}' at {center[0]}, {center[1]}."
        except Exception as exc:
            return f"Could not locate/click visible text: {type(exc).__name__}: {exc}"

    def read_screen(self):
        self._require_pyautogui()
        if Image is None or pytesseract is None:
            return "Screen text reading needs Pillow, pytesseract and the Tesseract OCR Windows app. Install them, then try again."
        try:
            screenshot = pyautogui.screenshot()
            text = pytesseract.image_to_string(screenshot, lang=self._ocr_language())
            text = text.strip()
            if not text:
                return "I captured the screen, but OCR could not read any text."
            return "Text visible on your screen (OCR):\n" + text[:5000]
        except Exception as exc:
            return f"Could not read screen: {type(exc).__name__}: {exc}"

    def _require_pyautogui(self):
        if pyautogui is None:
            raise RuntimeError("Install pyautogui: python -m pip install pyautogui")

    def _open_path(self, path):
        if os.name == "nt":
            os.startfile(str(path))
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])

    def crop_image_command(self, raw):
        # Syntax: "C:\\photos\\in.jpg | x,y,width,height | C:\\photos\\out.jpg"
        if Image is None:
            return "Image cropping requires Pillow. Install dependencies with pip install -r requirements.txt."
        parts = [part.strip().strip('"') for part in raw.split("|")]
        if len(parts) not in (2, 3):
            return "Use: Crop image full_path | x,y,width,height | optional_output_path"
        source = Path(os.path.expandvars(os.path.expanduser(parts[0])))
        if not source.is_file():
            return "Image file not found."
        try:
            x, y, width, height = [int(v.strip()) for v in parts[1].split(",")]
            if min(x, y) < 0 or min(width, height) <= 0:
                raise ValueError
            with Image.open(source) as img:
                if x + width > img.width or y + height > img.height:
                    return f"Crop exceeds image size ({img.width}x{img.height})."
                cropped = img.crop((x, y, x + width, y + height))
                if len(parts) == 3 and parts[2]:
                    output = Path(os.path.expandvars(os.path.expanduser(parts[2])))
                else:
                    output = source.with_name(source.stem + "_cropped" + source.suffix)
                if output.exists():
                    return f"Output already exists; choose another path: {output}"
                cropped.save(output)
            return f"Cropped image saved: {output} ({width}x{height}). Original was not changed."
        except ValueError:
            return "Invalid crop values. Use integers: x,y,width,height."
        except Exception as exc:
            return f"Could not crop image: {type(exc).__name__}: {exc}"

    def _extract_text(self, path, ocr_scanned_pdf=False):
        suffix = path.suffix.lower()
        if path.stat().st_size > self.MAX_FILE_MB * 1024 * 1024:
            return None, "skipped (over 40 MB)"
        try:
            if suffix in {".txt", ".md", ".csv", ".log"}:
                return path.read_text(encoding="utf-8", errors="ignore"), None
            if suffix == ".pdf":
                if PdfReader is None:
                    return None, "PDF reader missing; install pypdf"
                reader = PdfReader(str(path))
                chunks = []
                page_text = []
                for page in reader.pages[:100]:
                    page_text.append((page.extract_text() or "").strip())

                # OCR only pages without an embedded text layer. Keep rendering bounded.
                if ocr_scanned_pdf and fitz is not None and pytesseract is not None and Image is not None:
                    blank_pages = [i for i, value in enumerate(page_text[:20]) if not value]
                    if blank_pages:
                        from io import BytesIO
                        pdf = fitz.open(str(path))
                        try:
                            for page_index in blank_pages:
                                pix = pdf[page_index].get_pixmap(
                                    matrix=fitz.Matrix(1.5, 1.5), alpha=False
                                )
                                with Image.open(BytesIO(pix.tobytes("png"))) as page_image:
                                    page_text[page_index] = pytesseract.image_to_string(page_image, lang=self._ocr_language()).strip()
                        finally:
                            pdf.close()
                return "\n".join(page_text), None
            if suffix == ".docx":
                if Document is None:
                    return None, "Word reader missing; install python-docx"
                doc = Document(str(path))
                parts = [p.text for p in doc.paragraphs]
                for table in doc.tables:
                    for row in table.rows:
                        parts.append(" | ".join(cell.text for cell in row.cells))
                return "\n".join(parts), None
            if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
                if Image is None or pytesseract is None:
                    return None, "OCR package missing; install Pillow and pytesseract"
                # Tesseract OCR executable must also be installed on Windows.
                with Image.open(path) as image:
                    return pytesseract.image_to_string(image, lang=self._ocr_language()), None
        except Exception as exc:
            return None, f"could not read ({type(exc).__name__})"
        return None, None

    def find_file_by_name(self, name):
        if not name:
            return "Tell me a file name, e.g. Find file named marksheet.pdf."
        found = []
        needle = name.casefold()
        for path in self._iter_local_files():
            if self.is_cancelled():
                return f"File-name search stopped. Checked {len(found)} matching file(s) before stop."
            if needle in path.name.casefold():
                found.append(path)
                if len(found) >= 30:
                    break
        if self.is_cancelled():
            return f"File-name search stopped. Checked {len(found)} matching file(s) before stop."
        if not found:
            return f"No file name containing '{name}' was found in Documents, Desktop or Downloads."
        return "Matching file names (local search):\n" + "\n".join(str(p) for p in found)


    @staticmethod
    def _private_record_intent(query):
        q = query.casefold()
        personal_context = (
            "my ", "myself", "mera", "meri", "mere", "मेरा", "मेरी", "मेरे",
            "find", "search", "show", "tell me", "बताओ", "खोजो", "दिखाओ"
        )
        if not any(term in q for term in personal_context):
            return None
        if any(term in q for term in ("aadhaar", "aadhar", "आधार")):
            return "aadhaar"
        if any(term in q for term in ("pan card", "pan number", "पैन कार्ड", "पैन नंबर")):
            return "pan"
        if any(term in q for term in ("date of birth", "dob", "जन्मतिथि", "जन्म तारीख")):
            return "dob"
        if any(term in q for term in ("roll number", "roll no", "रोल नंबर", "रोल न")):
            return "roll"
        profile_terms = {
            "name": ("my name", "mera naam", "मेरा नाम"),
            "father": ("father", "papa", "पिता", "पापा"),
            "mother": ("mother", "mummy", "माता", "मम्मी"),
            "address": ("address", "पता"),
            "mobile": ("mobile", "phone number", "मोबाइल", "फोन नंबर"),
            "email": ("email", "ईमेल"),
            "marksheet": ("marksheet", "marks", "अंकसूची", "मार्कशीट"),
        }
        for kind, terms in profile_terms.items():
            if any(term in q for term in terms):
                return f"search:{terms[0]}"
        return None

    def find_private_record(self, kind):
        """Search only local user folders for a requested sensitive record."""
        patterns = {
            "aadhaar": re.compile(r"(?<!\d)(?:\d[ -]?){11}\d(?!\d)"),
            "pan": re.compile(r"(?i)\b[A-Z]{5}\d{4}[A-Z]\b"),
        }
        labels = {"aadhaar": "Aadhaar number", "pan": "PAN number", "dob": "Date of birth", "roll": "Roll number"}
        results, checked = [], 0
        for path in self._iter_local_files():
            if self.is_cancelled():
                return f"Local {labels[kind]} search stopped after checking {checked} file(s). No further files were opened."
            if len(results) >= 20:
                break
            checked += 1
            content, _note = self._extract_text(path, ocr_scanned_pdf=True)
            if not content:
                continue
            # Aadhaar labels and digits may be split across OCR lines, so
            # inspect a bounded context around each candidate in the local text.
            if kind == "aadhaar":
                for match in patterns["aadhaar"].finditer(content):
                    left = max(0, match.start() - 100)
                    right = min(len(content), match.end() + 50)
                    context = content[left:right].casefold()
                    if any(k in context for k in ("aadhaar", "aadhar", "आधार", "uidai")):
                        value = re.sub(r"[ -]", "", match.group(0))
                        results.append((path.name, value))
                        if len(results) >= 20:
                            break
                if len(results) >= 20:
                    break
                continue
            for line in content.splitlines():
                clean = re.sub(r"\s+", " ", line).strip()
                low = clean.casefold()
                value = None
                if kind == "pan" and any(k in low for k in ("pan", "पैन")):
                    match = patterns["pan"].search(clean)
                    value = match.group(0).upper() if match else None
                elif kind == "dob" and any(k in low for k in ("dob", "date of birth", " जन्म", "जन्म")):
                    match = re.search(r"(?<!\d)(?:\d{1,2}[/-]){2}\d{2,4}|\b\d{4}-\d{2}-\d{2}\b", clean)
                    value = match.group(0) if match else None
                elif kind == "roll" and any(k in low for k in ("roll", "रोल")):
                    match = re.search(r"(?i)(?:roll(?:\s*(?:no|number))?|रोल(?:\s*नंबर)?)\s*[:#-]?\s*([A-Z0-9/-]{4,})", clean)
                    value = match.group(1) if match else None
                if value:
                    results.append((path.name, value))
                    if len(results) >= 20:
                        break
        heading = labels[kind]
        if self.is_cancelled():
            return f"Local {heading} search stopped after checking {checked} file(s). No further files were opened."
        if not results:
            return (f"No {heading} found in the supported local folders. Checked {checked} files. "
                    "This search stayed on this PC; no document or result was sent to the internet.")
        lines = [f"Found {heading} in local files (checked {checked} files):"]
        lines.extend(f"- {name}: {value}" for name, value in results)
        lines.append("Privacy: extracted locally on this PC. No document, number or result was uploaded or sent to cloud AI.")
        return "\n".join(lines)

    def search_documents(self, term):
        # This bounded walk happens only after the user explicitly requests a search.
        matches, skipped = [], []
        checked = 0
        for path in self._iter_local_files():
            checked += 1
            content, note = self._extract_text(path, ocr_scanned_pdf=True)
            if note:
                skipped.append(f"{path.name}: {note}")
            if content and term.casefold() in content.casefold():
                # Return a small surrounding excerpt, not the whole document.
                pos = content.casefold().find(term.casefold())
                excerpt = re.sub(r"\s+", " ", content[max(0, pos-65):pos+len(term)+100]).strip()
                matches.append((path, excerpt))
                if len(matches) >= 25:
                    break
        if self.is_cancelled():
            return f"Local document search stopped. Checked {checked} file(s) before stop; no further files were opened. Nothing was uploaded."
        lines = [f"Search complete. Checked {checked} files (limit {self.MAX_SCAN_FILES}) for: {term}"]
        if matches:
            lines.append(f"Found {len(matches)} match(es):")
            for path, excerpt in matches:
                lines.append(f"- {path}\n  ...{excerpt}...")
        else:
            lines.append("No matching text found in the supported files.")
        if skipped:
            lines.append(f"{len(skipped)} file(s) could not be read or were skipped. First few:")
            lines.extend(f"- {item}" for item in skipped[:5])
        lines.append("Privacy: files were searched locally only; nothing was uploaded.")
        return "\n".join(lines)

