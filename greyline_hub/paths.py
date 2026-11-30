"""Install locations. The package can be launched from any working directory."""

import os
import sys
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parent
STATIC_DIR = PACKAGE / "static"
DATA_DIR = PACKAGE / "data"
CTY_PATH = DATA_DIR / "cty.dat"
LAND_PATH = DATA_DIR / "land.geojson"


def windows_roaming_root() -> Path:
    """%APPDATA%\\GreylineHub. Config lives here and is not removed on uninstall."""
    base = os.environ.get("APPDATA", "").strip()
    root = Path(base) if base else Path.home() / "AppData" / "Roaming"
    return root / "GreylineHub"


def windows_local_root() -> Path:
    """%LOCALAPPDATA%\\GreylineHub. Logs, cache, and the per-user install live here."""
    base = os.environ.get("LOCALAPPDATA", "").strip()
    root = Path(base) if base else Path.home() / "AppData" / "Local"
    return root / "GreylineHub"


def user_config_dir() -> Path:
    if sys.platform == "win32":
        return windows_roaming_root()
    base = os.environ.get("XDG_CONFIG_HOME", "").strip()
    root = Path(base) if base else Path.home() / ".config"
    return root / "greyline-hub"


def user_config_path() -> Path:
    return user_config_dir() / "config.json"


def user_state_dir() -> Path:
    if sys.platform == "win32":
        return windows_local_root() / "state"
    base = os.environ.get("XDG_STATE_HOME", "").strip()
    root = Path(base) if base else Path.home() / ".local" / "state"
    return root / "greyline-hub"


def user_log_dir() -> Path:
    return windows_local_root() / "Logs"


def default_log_file() -> Path | None:
    """Platform log when logging.file is empty. Linux stays on stderr."""
    if sys.platform == "win32":
        return user_log_dir() / "GreylineHub.log"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Logs" / "GreylineHub.log"
    return None


def _install_key(path: Path | str) -> str:
    """Compare install roots even when the host separator is not the path's."""
    return os.path.normcase(os.path.normpath(str(path))).replace("\\", "/")


def system_install(root: Path | None = None) -> bool:
    text = _install_key(root or ROOT)
    if sys.platform == "win32":
        local = _install_key(windows_local_root())
        return text == local or text.startswith(local + "/")
    return text == "/usr/lib/greyline-hub" or text.startswith("/usr/lib/greyline-hub/") or text == "/opt/greyline-hub" or text.startswith("/opt/greyline-hub/")
