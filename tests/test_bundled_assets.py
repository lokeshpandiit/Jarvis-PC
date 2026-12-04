import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from jarvis.app_paths import configure_bundled_tesseract, resolve_model_path


class BundledAssetTests(unittest.TestCase):
    def test_model_resolver_prefers_model_inside_exe_bundle(self):
        with tempfile.TemporaryDirectory() as folder:
            bundled = Path(folder) / "example-model"
            bundled.mkdir()
            with patch("jarvis.app_paths.resource_path", return_value=bundled), \
                 patch("jarvis.app_paths.user_data_dir", return_value=Path(folder) / "profile"):
                self.assertEqual(resolve_model_path("models/example-model"), bundled)

    def test_model_resolver_uses_per_user_folder_if_bundle_missing(self):
        with tempfile.TemporaryDirectory() as folder:
            user_dir = Path(folder) / "profile"
            with patch("jarvis.app_paths.resource_path", return_value=Path(folder) / "missing"), \
                 patch("jarvis.app_paths.user_data_dir", return_value=user_dir):
                self.assertEqual(resolve_model_path("models/custom"), user_dir / "models" / "custom")

    def test_tesseract_config_points_to_bundled_exe_and_language_data(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exe = root / "tesseract" / "tesseract.exe"
            tessdata = root / "tesseract" / "tessdata"
            exe.parent.mkdir(parents=True)
            tessdata.mkdir()
            exe.write_bytes(b"fake")
            module = SimpleNamespace(pytesseract=SimpleNamespace(tesseract_cmd="tesseract"))
            with patch("jarvis.app_paths.resource_path", side_effect=lambda p: exe if p.endswith(".exe") else tessdata), \
                 patch.dict(os.environ, {}, clear=False):
                result = configure_bundled_tesseract(module)
                self.assertEqual(result, exe)
                self.assertEqual(module.pytesseract.tesseract_cmd, str(exe))
                self.assertEqual(os.environ["TESSDATA_PREFIX"], str(tessdata))

    def test_missing_bundled_tesseract_keeps_system_fallback(self):
        with tempfile.TemporaryDirectory() as folder:
            module = SimpleNamespace(pytesseract=SimpleNamespace(tesseract_cmd="tesseract"))
            with patch("jarvis.app_paths.resource_path", return_value=Path(folder) / "missing"):
                self.assertIsNone(configure_bundled_tesseract(module))
                self.assertEqual(module.pytesseract.tesseract_cmd, "tesseract")


if __name__ == "__main__":
    unittest.main()
