"""Explicitly configured ElevenLabs voice cloning and speech output."""
import os
import tempfile
import threading
from pathlib import Path

import requests

API_BASE = "https://api.elevenlabs.io/v1"


class VoiceClone:
    def __init__(self, logger):
        self.log = logger
        self._play_lock = threading.Lock()
        self._stop_event = threading.Event()

    def stop(self):
        self._stop_event.set()
        try:
            import pygame
            if pygame.mixer.get_init():
                pygame.mixer.music.stop()
        except Exception:
            pass

    @property
    def configured(self):
        return bool(os.getenv("ELEVENLABS_API_KEY", "").strip() and
                    os.getenv("ELEVENLABS_VOICE_ID", "").strip())

    def create_clone(self, audio_path, voice_name):
        api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
        if not api_key:
            raise RuntimeError("Add your ElevenLabs API key in Settings first.")
        path = Path(audio_path)
        if not path.is_file():
            raise FileNotFoundError("Voice sample file not found.")
        if path.stat().st_size > 25 * 1024 * 1024:
            raise ValueError("Please choose an audio sample smaller than 25 MB.")
        headers = {"xi-api-key": api_key}
        with path.open("rb") as audio:
            response = requests.post(
                f"{API_BASE}/voices/add", headers=headers,
                data={"name": voice_name, "description": "User-provided, permission-confirmed JARVIS PRO voice"},
                files={"files": (path.name, audio, "application/octet-stream")}, timeout=120,
            )
        if not response.ok:
            raise RuntimeError(f"Voice cloning failed ({response.status_code}): {response.text[:500]}")
        voice_id = response.json().get("voice_id")
        if not voice_id:
            raise RuntimeError("Voice provider did not return a voice ID.")
        return voice_id

    def speak(self, text):
        self._stop_event.clear()
        api_key = os.getenv("ELEVENLABS_API_KEY", "").strip()
        voice_id = os.getenv("ELEVENLABS_VOICE_ID", "").strip()
        if not api_key or not voice_id:
            raise RuntimeError("A cloned voice is not configured yet.")
        response = requests.post(
            f"{API_BASE}/text-to-speech/{voice_id}?output_format=mp3_44100_128",
            headers={"xi-api-key": api_key, "Content-Type": "application/json"},
            json={"text": str(text)[:2500], "model_id": "eleven_multilingual_v2"},
            timeout=90,
        )
        if not response.ok:
            raise RuntimeError(f"Voice synthesis failed ({response.status_code}): {response.text[:400]}")
        if self._stop_event.is_set():
            return
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tmp.write(response.content)
            audio_path = tmp.name
        try:
            import pygame
            with self._play_lock:
                if not pygame.mixer.get_init():
                    pygame.mixer.init()
                pygame.mixer.music.load(audio_path)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy() and not self._stop_event.is_set():
                    self._stop_event.wait(0.1)
                if self._stop_event.is_set():
                    pygame.mixer.music.stop()
                pygame.mixer.music.unload()
        finally:
            try:
                os.unlink(audio_path)
            except OSError:
                pass
