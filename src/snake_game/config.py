"""Application configuration, ownership metadata, and paths for Snake Game."""

from __future__ import annotations

import os
import platform
from pathlib import Path

APP_TITLE = "Snake Game"
APP_SUBTITLE = "Neon Serpent — Arcade Snake"
APP_VERSION = "1.1.0"
AUTHOR = "Akshay Budarapu"
GITHUB_USERNAME = "Akshay-Budarapu"
GITHUB_PROFILE_URL = "https://github.com/Akshay-Budarapu"
COPYRIGHT_LINE = "Copyright (c) 2026 Akshay Budarapu"

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = REPO_ROOT / "data"
ICON_PATH = REPO_ROOT / "assets" / "icons" / "snake_game.png"

MIN_GRID_SIZE = 6
MAX_GRID_SIZE = 60
DEFAULT_GRID_WIDTH = 24
DEFAULT_GRID_HEIGHT = 18
MAX_HIGH_SCORE = 1_000_000


def default_high_score_path() -> Path:
    """Return a platform-appropriate user data path for local high-score persistence."""
    system = platform.system()
    if system == "Windows":
        appdata = os.environ.get("APPDATA")
        base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
        return base / "SnakeGame" / "high_score.json"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "SnakeGame" / "high_score.json"
    xdg = os.environ.get("XDG_DATA_HOME")
    base = Path(xdg) if xdg else Path.home() / ".local" / "share"
    return base / "snake-game-python" / "high_score.json"


HIGH_SCORE_PATH = default_high_score_path()
