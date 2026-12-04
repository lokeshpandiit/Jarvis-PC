import unittest
from unittest.mock import patch

from jarvis.commands import CommandEngine


class FakePyAutoGUI:
    FAILSAFE = True
    PAUSE = 0.0
    def __init__(self):
        self.pressed = []
        self.hotkeys = []
    def press(self, key, **kwargs):
        self.pressed.append(key)
    def hotkey(self, *keys):
        self.hotkeys.append(keys)


class BilingualCommandTests(unittest.TestCase):
    def test_hindi_calculator_command_opens_named_app(self):
        engine = CommandEngine(lambda _message: None)
        with patch("jarvis.commands.subprocess.Popen") as launch:
            result = engine.run("कैलकुलेटर खोलो")
        self.assertIn("Calculator opened", result)
        launch.assert_called_once_with(["calc.exe"])

    def test_hindi_youtube_pause_alias_uses_media_key(self):
        engine = CommandEngine(lambda _message: None)
        fake = FakePyAutoGUI()
        with patch("jarvis.commands.pyautogui", fake):
            result = engine.run("वीडियो रोक दो")
        self.assertIn("Play/Pause", result)
        self.assertEqual(fake.pressed, ["k"])

    def test_hindi_whatsapp_prepare_prefix_creates_manual_review_draft(self):
        engine = CommandEngine(lambda _message: None)
        with patch("jarvis.commands.webbrowser.open"):
            result = engine.run("व्हाट्सएप संदेश तैयार करो Rahul: मैं शाम को फोन करूंगा")
        self.assertIn("Manually search and verify", result)
        self.assertEqual(engine.whatsapp_draft, {"contact": "Rahul", "message": "मैं शाम को फोन करूंगा"})
        self.assertFalse(engine.whatsapp_typed)

    def test_whatsapp_draft_paste_requires_confirmation(self):
        engine = CommandEngine(lambda _message: None, confirm_action=lambda _message: False)
        engine.whatsapp_draft = {"contact": "Rahul", "message": "Hello"}
        fake = FakePyAutoGUI()
        with patch("jarvis.commands.pyautogui", fake):
            result = engine.run("Type WhatsApp draft")
        self.assertIn("Cancelled", result)
        self.assertEqual(fake.hotkeys, [])
        self.assertFalse(engine.whatsapp_typed)


if __name__ == "__main__":
    unittest.main()
