"""Local, JARVIS-inspired Windows speech voice selection helpers."""
import os
import re

_MALE = {"david", "mark", "ryan", "guy", "andrew", "oliver", "george", "daniel", "james", "christopher", "thomas", "arthur", "liam"}
_FEMALE = {"zira", "hazel", "susan", "aria", "jenny", "sonia", "heera"}


def _metadata(voice):
    parts = [str(getattr(voice, "name", "") or ""), str(getattr(voice, "id", "") or "")]
    for language in getattr(voice, "languages", ()) or ():
        if isinstance(language, bytes):
            language = language.decode("utf-8", errors="ignore")
        parts.append(str(language))
    return " ".join(parts).casefold()


def choose_jarvis_voice(voices, preferred_id=""):
    """Prefer an installed British-English male system voice; never clone an actor."""
    candidates = list(voices or [])
    if not candidates:
        return None
    preferred_id = (preferred_id or "").strip().casefold()
    if preferred_id:
        for voice in candidates:
            if str(getattr(voice, "id", "")).casefold() == preferred_id:
                return voice

    def score(voice):
        meta = _metadata(voice)
        tokens = set(re.findall(r"[a-z]+", meta))
        value = 0
        if any(term in meta for term in ("en-gb", "en_gb", "great britain", "united kingdom", "british")):
            value += 8
        if "english" in meta or "en-us" in meta or "en-in" in meta:
            value += 4
        if "male" in tokens or tokens.intersection(_MALE):
            value += 5
        if "female" in tokens or tokens.intersection(_FEMALE):
            value -= 7
        return value

    return max(candidates, key=score)


def preferred_local_rate():
    try:
        rate = int(os.getenv("JARVIS_TTS_RATE", "160"))
    except (TypeError, ValueError):
        rate = 160
    return max(120, min(220, rate))


def resolve_voice_mode(value=None):
    mode = value if value is not None else os.getenv("JARVIS_VOICE_MODE", "local_jarvis")
    return "custom_clone" if str(mode).strip().casefold() == "custom_clone" else "local_jarvis"
