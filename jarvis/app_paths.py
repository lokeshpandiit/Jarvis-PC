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
    """Prefer a bundled model inside the EXE; allow an explicit external override."""
    path = Path(os.path.expandvars(os.path.expanduser(value)))
    if path.is_absolute():
        return path
    bundled = resource_path(str(path).replace("\\", "/"))
    if bundled.exists():
        return bundled
    return user_data_dir() / path


def configure_bundled_tesseract(pytesseract_module=None) -> Path | None:
    """Point pytesseract at the bundled Windows binary and traineddata when packaged."""
    if pytesseract_module is None:
        try:
            import pytesseract as pytesseract_module
        except Exception:
            return None
    executable = resource_path("tesseract/tesseract.exe")
    tessdata = resource_path("tesseract/tessdata")
    if not executable.is_file():
        return None
    pytesseract_module.pytesseract.tesseract_cmd = str(executable)
    if tessdata.is_dir():
        os.environ["TESSDATA_PREFIX"] = str(tessdata)
    return executable
