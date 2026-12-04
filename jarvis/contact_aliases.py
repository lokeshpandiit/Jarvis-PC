"""Local-only aliases for explicit WhatsApp recipient commands."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Mapping

from .app_paths import user_data_dir


ALIAS_FILE_NAME = "whatsapp_contact_aliases.json"


def _alias_key(value: str) -> str:
    return " ".join(str(value).strip().casefold().split())


def alias_file_path() -> Path:
    """Persistent per-user JSON; never stored in the project or uploaded."""
    return user_data_dir() / ALIAS_FILE_NAME


def load_contact_aliases() -> dict[str, str]:
    path = alias_file_path()
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    if not isinstance(data, dict):
        return {}
    aliases: dict[str, str] = {}
    for alias, contact in data.items():
        key = _alias_key(alias)
        name = str(contact).strip() if isinstance(contact, str) else ""
        if key and name and len(key) <= 80 and len(name) <= 200:
            aliases[key] = name
    return aliases


def save_contact_aliases(entries: Mapping[str, str]) -> Path:
    """Validate and atomically save explicitly user-provided aliases locally."""
    clean: dict[str, str] = {}
    for alias, contact in entries.items():
        key = _alias_key(alias)
        name = str(contact).strip()
        if not key or not name:
            raise ValueError("Alias and exact WhatsApp contact name are both required.")
        if len(key) > 80 or len(name) > 200:
            raise ValueError("Alias must be 80 characters or less and contact name 200 or less.")
        if key in clean:
            raise ValueError(f"Duplicate alias: {alias}")
        clean[key] = name

    path = alias_file_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(
        json.dumps(clean, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(temp_path, path)
    return path


def resolve_contact_alias(value: str) -> str | None:
    """Return only an exact normalized alias match; never fuzzy-match contacts."""
    if not value or not _alias_key(value):
        return None
    return load_contact_aliases().get(_alias_key(value))
