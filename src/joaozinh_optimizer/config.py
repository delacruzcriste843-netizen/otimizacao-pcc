from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "JOAOZINH OPTIMIZER"
APP_FOLDER = "JoaozinhOptimizer"


def is_windows() -> bool:
    return os.name == "nt"


def desktop_dir() -> Path:
    profile = Path(os.environ.get("USERPROFILE", str(Path.home())))
    candidate = profile / "Desktop"
    return candidate if candidate.exists() else Path.home()


def state_dir() -> Path:
    root = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / ".local")))
    path = root / APP_FOLDER
    path.mkdir(parents=True, exist_ok=True)
    return path


def log_path() -> Path:
    return desktop_dir() / "Joaozinh_Optimizer.log"


def state_path() -> Path:
    return state_dir() / "state.json"


def startup_backup_path() -> Path:
    return state_dir() / "startup_backup.json"
