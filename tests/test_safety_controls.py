import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from jarvis.commands import CommandEngine
from jarvis.contact_aliases import load_contact_aliases, resolve_contact_alias, save_contact_aliases


class FakePyAutoGUI:
    FAILSAFE = True
    PAUSE = 0.0

    def __init__(self):
        self.clicked = []
        self.double_clicked = []
        self.typed = []
        self.pressed = []

    @staticmethod
    def size():
        return (1920, 1080)

    def click(self, *coords):
        self.clicked.append(coords)

    def doubleClick(self, *coords):
        self.double_clicked.append(coords)

    def write(self, value, interval=0.0):
        self.typed.append(value)

    def press(self, key):
        self.pressed.append(key)


class SafetyControlTests(unittest.TestCase):
    def test_click_is_not_executed_when_confirmation_is_declined(self):
        fake = FakePyAutoGUI()
        engine = CommandEngine(lambda _message: None, confirm_action=lambda _message: False)
        with patch("jarvis.commands.pyautogui", fake):
            result = engine.run("Click at 120, 80")
        self.assertIn("Cancelled", result)
        self.assertEqual(fake.clicked, [])

    def test_click_runs_only_after_confirmation(self):
        fake = FakePyAutoGUI()
        engine = CommandEngine(lambda _message: None, confirm_action=lambda _message: True)
        with patch("jarvis.commands.pyautogui", fake):
            result = engine.run("Click at 120, 80")
        self.assertIn("Clicked", result)
        self.assertEqual(fake.clicked, [(120, 80)])

    def test_click_does_not_run_when_confirmation_ui_is_unavailable(self):
        fake = FakePyAutoGUI()
        engine = CommandEngine(lambda _message: None)
        with patch("jarvis.commands.pyautogui", fake):
            result = engine.run("Click at 120, 80")
        self.assertIn("Cancelled", result)
        self.assertEqual(fake.clicked, [])

    def test_type_text_requires_confirmation(self):
        fake = FakePyAutoGUI()
        engine = CommandEngine(lambda _message: None, confirm_action=lambda _message: False)
        with patch("jarvis.commands.pyautogui", fake):
            result = engine.run("Type text send this now")
        self.assertIn("Cancelled", result)
        self.assertEqual(fake.typed, [])

    def test_press_key_requires_confirmation(self):
        fake = FakePyAutoGUI()
        engine = CommandEngine(lambda _message: None, confirm_action=lambda _message: False)
        with patch("jarvis.commands.pyautogui", fake):
            result = engine.run("Press key enter")
        self.assertIn("Cancelled", result)
        self.assertEqual(fake.pressed, [])

    def test_open_file_does_not_launch_script_or_executable(self):
        engine = CommandEngine(lambda _message: None)
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "run_this.bat"
            target.write_text("echo should not run", encoding="utf-8")
            result = engine.run(f'Open file "{target}"')
        self.assertIn("will not launch", result)

    def test_stop_clears_whatsapp_draft_and_prevents_next_action(self):
        engine = CommandEngine(lambda _message: None)
        engine.whatsapp_draft = {"contact": "Example", "message": "Hello"}
        engine.whatsapp_typed = True
        result = engine.run("stop")
        self.assertIn("Stopped", result)
        self.assertIsNone(engine.whatsapp_draft)
        self.assertFalse(engine.whatsapp_typed)
        self.assertIn("Stopped", engine.run("Open Notepad"))

    def test_configured_local_search_roots_are_used_and_deduplicated(self):
        with tempfile.TemporaryDirectory() as folder:
            first = Path(folder) / "docs"
            second = Path(folder) / "scans"
            first.mkdir()
            second.mkdir()
            configured = f"{first};{second};{first}"
            with patch.dict(os.environ, {"JARVIS_SEARCH_PATHS": configured}):
                roots = CommandEngine._local_search_roots()
        self.assertEqual(roots, [first, second])

    def test_contact_aliases_are_saved_locally_and_match_exactly(self):
        with tempfile.TemporaryDirectory() as folder:
            with patch("jarvis.contact_aliases.user_data_dir", return_value=Path(folder)):
                save_contact_aliases({"My Sister": "Asha Sharma", "मेरा भाई": "Rohit Sharma"})
                self.assertEqual(resolve_contact_alias("my   sister"), "Asha Sharma")
                self.assertEqual(resolve_contact_alias("मेरा भाई"), "Rohit Sharma")
                self.assertIsNone(resolve_contact_alias("my cousin"))
                self.assertEqual(len(load_contact_aliases()), 2)

    def test_whatsapp_relationship_alias_must_be_configured_before_draft(self):
        engine = CommandEngine(lambda _message: None)
        with patch("jarvis.commands.resolve_contact_alias", return_value=None):
            with patch("jarvis.commands.webbrowser.open") as open_web:
                result = engine.run("Prepare WhatsApp message to my sister: I will call you")
        self.assertIn("No exact local WhatsApp alias", result)
        self.assertIsNone(engine.whatsapp_draft)
        open_web.assert_not_called()

    def test_whatsapp_alias_prepares_named_draft_without_selecting_or_sending(self):
        engine = CommandEngine(lambda _message: None)
        with patch("jarvis.commands.resolve_contact_alias", return_value="Asha Sharma"):
            with patch("jarvis.commands.webbrowser.open") as open_web:
                result = engine.run("Prepare WhatsApp message to my sister: I will call you")
        self.assertIn("matched exactly", result)
        self.assertEqual(engine.whatsapp_draft, {"contact": "Asha Sharma", "message": "I will call you"})
        self.assertFalse(engine.whatsapp_typed)
        open_web.assert_called_once_with("https://web.whatsapp.com")

    def test_cancelled_file_name_search_stops_before_walking(self):
        engine = CommandEngine(lambda _message: None)
        engine.cancel()
        result = engine.find_file_by_name("marksheet")
        self.assertIn("stopped", result.casefold())


if __name__ == "__main__":
    unittest.main()
