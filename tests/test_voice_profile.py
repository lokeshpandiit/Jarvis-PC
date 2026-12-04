import os
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from jarvis.voice import VoiceEngine
from jarvis.voice_profile import choose_jarvis_voice, preferred_local_rate, resolve_voice_mode


class VoiceProfileTests(unittest.TestCase):
    def test_prefers_british_english_male_voice(self):
        american = SimpleNamespace(id="david-us", name="Microsoft David - English (United States)", languages=[])
        british = SimpleNamespace(id="ryan-uk", name="Ryan - English (United Kingdom)", languages=[])
        female_uk = SimpleNamespace(id="hazel-uk", name="Hazel - English (Great Britain)", languages=[])
        self.assertIs(choose_jarvis_voice([american, female_uk, british]), british)

    def test_respects_explicitly_selected_system_voice_id(self):
        first = SimpleNamespace(id="voice-1", name="First", languages=[])
        second = SimpleNamespace(id="voice-2", name="Second", languages=[])
        self.assertIs(choose_jarvis_voice([first, second], "voice-2"), second)

    def test_local_jarvis_voice_is_default_even_if_clone_credentials_exist(self):
        with patch.dict(os.environ, {"ELEVENLABS_API_KEY": "configured", "ELEVENLABS_VOICE_ID": "voice"}, clear=True):
            self.assertEqual(resolve_voice_mode(), "local_jarvis")

    def test_custom_clone_requires_explicit_voice_mode(self):
        self.assertEqual(resolve_voice_mode("custom_clone"), "custom_clone")
        self.assertEqual(resolve_voice_mode("anything-else"), "local_jarvis")

    def test_speech_rate_is_clamped_to_safe_range(self):
        with patch.dict(os.environ, {"JARVIS_TTS_RATE": "999"}):
            self.assertEqual(preferred_local_rate(), 220)
        with patch.dict(os.environ, {"JARVIS_TTS_RATE": "bad"}):
            self.assertEqual(preferred_local_rate(), 160)

    def test_auto_mode_selects_both_offline_models(self):
        with patch.dict(os.environ, {
            "JARVIS_SPEECH_LOCALE": "auto",
            "VOSK_MODEL_PATH_HI": "models/hindi",
            "VOSK_MODEL_PATH_EN": "models/english",
        }, clear=True), patch("jarvis.voice.resolve_model_path", side_effect=Path):
            selected = VoiceEngine._selected_model_paths(VoiceEngine.__new__(VoiceEngine))
        self.assertEqual([language for language, _path in selected], ["hi-IN", "en-IN"])
        self.assertEqual(selected[0][1].parts[-2:], ("models", "hindi"))
        self.assertEqual(selected[1][1].parts[-2:], ("models", "english"))

    def test_selected_language_uses_only_one_offline_model(self):
        with patch.dict(os.environ, {
            "JARVIS_SPEECH_LOCALE": "en-IN",
            "VOSK_MODEL_PATH_HI": "models/hindi",
            "VOSK_MODEL_PATH_EN": "models/english",
        }, clear=True), patch("jarvis.voice.resolve_model_path", side_effect=Path):
            selected = VoiceEngine._selected_model_paths(VoiceEngine.__new__(VoiceEngine))
        self.assertEqual([language for language, _path in selected], ["en-IN"])

    def test_result_score_uses_vosk_confidence(self):
        self.assertGreater(
            VoiceEngine._result_score({"text": "hello world", "result": [{"conf": 0.9}, {"conf": 0.8}]}),
            VoiceEngine._result_score({"text": "hello world", "result": [{"conf": 0.4}, {"conf": 0.5}]}),
        )


if __name__ == "__main__":
    unittest.main()
