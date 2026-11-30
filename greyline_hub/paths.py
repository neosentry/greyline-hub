"""Install locations. The package can be launched from any working directory."""

import os
from pathlib import Path

PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parent
STATIC_DIR = PACKAGE / "static"
DATA_DIR = PACKAGE / "data"
CTY_PATH = DATA_DIR / "cty.dat"
LAND_PATH = DATA_DIR / "land.geojson"


def user_config_dir() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME", "").strip()
    root = Path(base) if base else Path.home() / ".config"
    return root / "greyline-hub"


def user_config_path() -> Path:
    return user_config_dir() / "config.json"


def user_state_dir() -> Path:
    base = os.environ.get("XDG_STATE_HOME", "").strip()
    root = Path(base) if base else Path.home() / ".local" / "state"
    return root / "greyline-hub"


def system_install(root: Path | None = None) -> bool:
    text = str(root or ROOT)
    return text == "/usr/lib/greyline-hub" or text.startswith("/usr/lib/greyline-hub/") or text == "/opt/greyline-hub" or text.startswith("/opt/greyline-hub/")
