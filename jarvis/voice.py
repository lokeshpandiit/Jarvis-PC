"""Offline Hindi/English microphone input and a local JARVIS-style TTS profile."""
import json
import os
import threading

from .app_paths import resolve_model_path
from .voice_profile import choose_jarvis_voice, preferred_local_rate, resolve_voice_mode


class VoiceEngine:
    def __init__(self, callback, logger, finished_callback=None):
        self.callback = callback
        self.log = logger
        self.finished_callback = finished_callback or (lambda: None)
        self.stop_flag = False
        self._model_cache = {}
        self._model_lock = threading.Lock()
        try:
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

    @staticmethod
    def _configured_model_paths():
        return {
            "hi-IN": os.getenv("VOSK_MODEL_PATH_HI", "").strip()
                     or os.getenv("VOSK_MODEL_PATH", "models/vosk-model-small-hi-0.22"),
            "en-IN": os.getenv("VOSK_MODEL_PATH_EN", "models/vosk-model-small-en-us-0.15").strip(),
        }

    def _selected_model_paths(self):
        locale = os.getenv("JARVIS_SPEECH_LOCALE", "auto").strip().lower()
        configured = self._configured_model_paths()
        if locale in {"auto", "auto-hi-en", "hi-en", "hi+en"}:
            return [(language, resolve_model_path(path)) for language, path in configured.items() if path]
        selected = "en-IN" if locale.startswith("en") else "hi-IN"
        return [(selected, resolve_model_path(configured[selected]))]

    @staticmethod
    def _result_score(result):
        words = result.get("result") or []
        confidences = [float(item.get("conf", 0.0)) for item in words if item.get("conf") is not None]
        if confidences:
            return sum(confidences) / len(confidences)
        return float(len((result.get("text") or "").split())) / 100.0

    def _get_model(self, model_path):
        key = str(model_path.resolve(strict=False)).casefold()
        with self._model_lock:
            if key not in self._model_cache:
                from vosk import Model
                self._model_cache[key] = Model(str(model_path))
            return self._model_cache[key]

    def _transcribe_with_model(self, audio, model_path):
        from vosk import KaldiRecognizer
        recognizer = KaldiRecognizer(self._get_model(model_path), 16000)
        raw = audio.get_raw_data(convert_rate=16000, convert_width=2)
        recognizer.AcceptWaveform(raw)
        return json.loads(recognizer.FinalResult())

    def _listen(self):
        try:
            models = self._selected_model_paths()
            existing = [(lang, path) for lang, path in models if path.exists()]
            if not existing:
                expected = ", ".join(str(path) for _, path in models)
                self.log(f"Offline Vosk model not found: {expected}. Install the local model(s); microphone audio was not sent anywhere.")
                return
            if len(existing) < len(models):
                missing = [lang for lang, path in models if not path.exists()]
                self.log("Auto language mode is using installed model(s) only; missing: " + ", ".join(missing))
            with self.sr.Microphone() as source:
                self.log("Listening offline... speak now.")
                audio = self.sr.Recognizer().listen(source, timeout=7, phrase_time_limit=12)
            if self.stop_flag:
                self.log("Listening cancelled. Audio stayed on this PC.")
                return
            results = []
            for language, path in existing:
                if self.stop_flag:
                    break
                try:
                    result = self._transcribe_with_model(audio, path)
                    transcript = (result.get("text") or "").strip()
                    if transcript:
                        results.append((self._result_score(result), language, transcript))
                except Exception as exc:
                    self.log(f"Could not use {language} offline model: {type(exc).__name__}: {exc}")
            if self.stop_flag:
                self.log("Listening cancelled. Audio stayed on this PC.")
            elif results:
                _score, language, text = max(results, key=lambda item: item[0])
                self.log(f"Recognized locally ({language}).")
                self.callback(text)
            else:
                self.log("No speech recognized offline. Audio stayed on this PC.")
        except Exception as exc:
            self.log(f"Offline voice recognition issue: {type(exc).__name__}: {exc}")
        finally:
            self.finished_callback()

    def stop(self):
        self.stop_flag = True


class SpeechOutput:
    """Local JARVIS voice by default; cloned speech requires explicit opt-in."""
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
        self.voice_mode = resolve_voice_mode()
        self.local_voice_name = "system default"
        self._init_local_engine()

    def _init_local_engine(self):
        try:
            import pyttsx3
            self.engine = pyttsx3.init()
            voices = self.engine.getProperty("voices") or []
            selected = choose_jarvis_voice(voices, os.getenv("JARVIS_TTS_VOICE_ID", "").strip())
            if selected is not None:
                self.engine.setProperty("voice", selected.id)
                self.local_voice_name = str(getattr(selected, "name", "") or selected.id)
            self.engine.setProperty("rate", preferred_local_rate())
            self.engine.setProperty("volume", 0.96)
            self.log(f"Local JARVIS-style voice ready: {self.local_voice_name} (rate {preferred_local_rate()}).")
        except Exception as exc:
            self.engine = None
            self.log(f"Local JARVIS speech engine unavailable: {type(exc).__name__}: {exc}")

    def reload_settings(self):
        self.voice_mode = resolve_voice_mode()
        self.stop()
        if self.engine is None:
            self._init_local_engine()
        else:
            try:
                voices = self.engine.getProperty("voices") or []
                selected = choose_jarvis_voice(voices, os.getenv("JARVIS_TTS_VOICE_ID", "").strip())
                if selected is not None:
                    self.engine.setProperty("voice", selected.id)
                    self.local_voice_name = str(getattr(selected, "name", "") or selected.id)
                self.engine.setProperty("rate", preferred_local_rate())
                self.engine.setProperty("volume", 0.96)
            except Exception as exc:
                self.log(f"Could not apply local voice settings: {type(exc).__name__}: {exc}")
        if self.voice_mode == "custom_clone" and self.clone and self.clone.configured:
            self.log("Custom cloned voice selected. Ordinary replies may be sent to ElevenLabs; private results remain local.")
        else:
            self.log(f"JARVIS local voice selected: {self.local_voice_name}.")

    def _speak_local(self, message, limit=500):
        if self.engine is None:
            self.log("Speech output unavailable. Install a Windows system speech voice or pyttsx3.")
            return
        with self._lock:
            self.engine.say(str(message)[:limit])
            self.engine.runAndWait()

    def speak(self, message):
        if not self.enabled:
            return
        def worker():
            try:
                if self.voice_mode == "custom_clone" and self.clone and self.clone.configured:
                    self.clone.speak(str(message))
                else:
                    self._speak_local(message)
            except Exception as exc:
                self.log(f"Speech output error: {type(exc).__name__}: {exc}")
        threading.Thread(target=worker, daemon=True).start()

    def speak_local(self, message):
        if not self.enabled:
            return
        def worker():
            try:
                self._speak_local(message, limit=1200)
            except Exception as exc:
                self.log(f"Local speech output error: {type(exc).__name__}: {exc}")
        threading.Thread(target=worker, daemon=True).start()

    def stop(self):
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
