"""Stable resource and user-data paths for source runs and PyInstaller builds."""
from __future__ import annotations

import os
import sys
from pathlib import Path


def project_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_path(relative: str) -> Path:
    """Resolve bundled read-only assets in development and one-file EXE mode."""
    bundle_root = Path(getattr(sys, "_MEIPASS", project_root()))
    return bundle_root / relative


def user_data_dir() -> Path:
    """Return a persistent per-user directory, never the PyInstaller temp folder."""
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    path = base / "JARVIS-PRO"
    path.mkdir(parents=True, exist_ok=True)
    return path


def env_file() -> Path:
    """Use project .env in source mode, persistent user config when frozen."""
    if not getattr(sys, "frozen", False):
        return project_root() / ".env"
    return user_data_dir() / ".env"


def resolve_model_path(value: str) -> Path:
    path = Path(os.path.expandvars(os.path.expanduser(value)))
    if not path.is_absolute():
        path = user_data_dir() / path
    return path
