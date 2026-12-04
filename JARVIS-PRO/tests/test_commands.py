import tempfile
import unittest
from pathlib import Path

from PIL import Image

from jarvis.commands import CommandEngine


class CommandEngineTests(unittest.TestCase):
    def setUp(self):
        self.engine = CommandEngine(lambda _message: None)

    def test_aadhaar_request_is_routed_to_private_local_search(self):
        self.engine.find_private_record = lambda kind: f"LOCAL {kind} result"
        result = self.engine.run("Tell me my Aadhaar number")
        self.assertEqual(result, "LOCAL aadhaar result")
        self.assertTrue(self.engine.last_result_private)

    def test_general_science_question_is_not_marked_private(self):
        self.engine.run("Explain photosynthesis")
        self.assertFalse(self.engine.last_result_private)

    def test_hindi_aadhaar_request_is_local(self):
        self.engine.find_private_record = lambda kind: f"LOCAL {kind} result"
        self.assertEqual(self.engine.run("मेरे आधार नंबर बताओ"), "LOCAL aadhaar result")
        self.assertTrue(self.engine.last_result_private)

    def test_find_aadhaar_without_possessive_pronoun_stays_local(self):
        self.engine.find_private_record = lambda kind: f"LOCAL {kind} result"
        self.assertEqual(self.engine.run("Find Aadhaar number"), "LOCAL aadhaar result")
        self.assertTrue(self.engine.last_result_private)

    def test_personal_profile_question_is_searched_locally(self):
        self.engine.search_documents = lambda term: f"LOCAL search for {term}"
        self.assertEqual(self.engine.run("What is my father's name?"), "LOCAL search for father")
        self.assertTrue(self.engine.last_result_private)

    def test_screen_ocr_result_is_marked_private(self):
        self.engine.read_screen = lambda: "LOCAL SCREEN TEXT"
        self.assertEqual(self.engine.run("Read screen"), "LOCAL SCREEN TEXT")
        self.assertTrue(self.engine.last_result_private)

    def test_unknown_command_does_not_execute_anything(self):
        result = self.engine.run("do something by yourself")
        self.assertIn("don't have an action", result.lower())

    def test_crop_creates_new_file_and_preserves_original(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.png"
            output = Path(temp) / "cropped.png"
            Image.new("RGB", (100, 80), "white").save(source)
            result = self.engine.crop_image_command(f'"{source}" | 10,15,40,30 | "{output}"')
            self.assertIn("Cropped image saved", result)
            self.assertTrue(output.exists())
            with Image.open(output) as cropped:
                self.assertEqual(cropped.size, (40, 30))
            with Image.open(source) as original:
                self.assertEqual(original.size, (100, 80))

    def test_crop_rejects_out_of_bounds(self):
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "source.png"
            Image.new("RGB", (20, 20), "white").save(source)
            result = self.engine.crop_image_command(f'"{source}" | 10,10,20,20')
            self.assertIn("exceeds image size", result)


    def test_coordinate_parser_accepts_valid_pair(self):
        self.assertEqual(self.engine._parse_coordinates("123, 45"), (123, 45))

    def test_coordinate_parser_rejects_invalid_pair(self):
        with self.assertRaises(ValueError):
            self.engine._parse_coordinates("-1, 45")

    def test_ocr_box_matches_text_on_same_line(self):
        data = {
            "text": ["Search", "or", "start", "a", "new", "chat"],
            "block_num": [1] * 6,
            "par_num": [1] * 6,
            "line_num": [1] * 6,
            "left": [10, 50, 70, 110, 130, 160],
            "top": [20] * 6,
            "width": [35, 12, 30, 8, 24, 25],
            "height": [12] * 6,
        }
        self.assertEqual(
            self.engine._find_ocr_box(data, "Search or start a new chat"),
            (10, 20, 185, 32),
        )

    def test_ocr_box_does_not_join_different_lines(self):
        data = {
            "text": ["Search", "field"],
            "block_num": [1, 1],
            "par_num": [1, 1],
            "line_num": [1, 2],
            "left": [10, 50],
            "top": [20, 40],
            "width": [35, 25],
            "height": [12, 12],
        }
        self.assertIsNone(self.engine._find_ocr_box(data, "Search field"))

    def test_whatsapp_send_requires_typed_draft_and_confirmation(self):
        result = self.engine.run("send whatsapp message")
        self.assertIn("No typed WhatsApp draft", result)
        self.assertIsNone(self.engine.whatsapp_draft)

    def test_whatsapp_cancel_clears_draft(self):
        self.engine.whatsapp_draft = {"contact": "Test", "message": "Hello"}
        self.engine.whatsapp_typed = True
        result = self.engine.run("cancel whatsapp draft")
        self.assertIn("cleared", result.lower())
        self.assertIsNone(self.engine.whatsapp_draft)
        self.assertFalse(self.engine.whatsapp_typed)


if __name__ == "__main__":
    unittest.main()
