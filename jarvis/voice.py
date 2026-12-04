"""Offline microphone input (Vosk) and local/optional cloned speech output."""
import os
import threading
from pathlib import Path

from .app_paths import resolve_model_path


class VoiceEngine:
    def __init__(self, callback, logger, finished_callback=None):
        self.callback = callback
        self.log = logger
        self.finished_callback = finished_callback or (lambda: None)
        self.stop_flag = False
        try:
            # SpeechRecognition is used only for local microphone capture. No
            # recognize_google/online recognizer is called anywhere in this app.
            import speech_recognition as sr
            self.sr = sr
            self.available = True
        except Exception:
            self.sr = None
            self.available = False

    def listen_once(self):
        if not self.available:
            self.log("Microphone capture is unavailable. Install SpeechRecognition and PyAudio.")
            self.finished_callback()
            return
        self.stop_flag = False
        threading.Thread(target=self._listen, daemon=True).start()

    def _selected_model_path(self):
        locale = os.getenv("JARVIS_SPEECH_LOCALE", "hi-IN").strip().lower()
        if locale.startswith("en"):
            configured = os.getenv("VOSK_MODEL_PATH_EN", "").strip()
        else:
            configured = os.getenv("VOSK_MODEL_PATH_HI", "").strip()
        configured = configured or os.getenv("VOSK_MODEL_PATH", "models/vosk-model-small-hi-0.22")
        return resolve_model_path(configured)

    def _listen(self):
        """Transcribe with a local Vosk model; microphone audio never leaves this PC."""
        try:
            model_path = self._selected_model_path()
            if not model_path.exists():
                locale = os.getenv("JARVIS_SPEECH_LOCALE", "hi-IN")
                self.log(
                    f"Offline Vosk model not found for {locale}: {model_path}. "
                    "Install a matching model and set its path. Microphone audio was not sent anywhere."
                )
                return
            from vosk import Model, KaldiRecognizer
            with self.sr.Microphone() as source:
                self.log("Listening offline... speak now.")
                audio = self.sr.Recognizer().listen(source, timeout=7, phrase_time_limit=12)
            if self.stop_flag:
                self.log("Listening cancelled. Audio stayed on this PC.")
                return
            model = Model(str(model_path))
            recognizer = KaldiRecognizer(model, 16000)
            raw = audio.get_raw_data(convert_rate=16000, convert_width=2)
            recognizer.AcceptWaveform(raw)
            import json
            recognized = json.loads(recognizer.FinalResult()).get("text", "").strip()
            if recognized and not self.stop_flag:
                self.callback(recognized)
            elif not recognized:
                self.log("No speech recognized offline. Audio stayed on this PC.")
        except Exception as exc:
            self.log(f"Offline voice recognition issue: {type(exc).__name__}: {exc}")
        finally:
            self.finished_callback()

    def stop(self):
        self.stop_flag = True


class SpeechOutput:
    """Use cloned speech for ordinary answers; private results use local TTS only."""
    def __init__(self, logger):
        self.log = logger
        self.enabled = True
        self._lock = threading.Lock()
        self.clone = None
        try:
            from .voice_clone import VoiceClone
            self.clone = VoiceClone(logger)
        except Exception as exc:
            self.log(f"Voice clone module unavailable: {type(exc).__name__}")
        self.engine = None
        try:
            import pyttsx3
            self.engine = pyttsx3.init()
            self.engine.setProperty("rate", 175)
        except Exception as exc:
            self.log(f"Local speech fallback unavailable: {exc}")

    def speak(self, message):
        if not self.enabled:
            return
        def worker():
            try:
                if self.clone and self.clone.configured:
                    # Ordinary AI answers can be sent to ElevenLabs. Private
                    # document results must call speak_local() instead.
                    self.clone.speak(str(message))
                elif self.engine is not None:
                    with self._lock:
                        self.engine.say(str(message)[:500])
                        self.engine.runAndWait()
                else:
                    self.log("Speech output unavailable. Configure a cloned voice or install pyttsx3.")
            except Exception as exc:
                self.log(f"Speech output error: {exc}")
        threading.Thread(target=worker, daemon=True).start()

    def speak_local(self, message):
        """Speak sensitive local results without sending their text to a voice API."""
        if not self.enabled:
            return
        if self.engine is None:
            self.log("Private result kept on screen; local offline speech engine is unavailable.")
            return
        def worker():
            try:
                with self._lock:
                    self.engine.say(str(message)[:1200])
                    self.engine.runAndWait()
            except Exception as exc:
                self.log(f"Local speech output error: {type(exc).__name__}")
        threading.Thread(target=worker, daemon=True).start()

    def stop(self):
        """Stop local playback and active cloned-voice playback where possible."""
        try:
            if self.engine is not None:
                self.engine.stop()
        except Exception as exc:
            self.log(f"Local speech stop issue: {type(exc).__name__}")
        try:
            if self.clone is not None:
                self.clone.stop()
        except Exception as exc:
            self.log(f"Cloned speech stop issue: {type(exc).__name__}")

    def toggle(self):
        self.enabled = not self.enabled
        return self.enabled
