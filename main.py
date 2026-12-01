"""Standalone entry point for Snake Game."""

from __future__ import annotations

import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))


def main() -> None:
    try:
        import pygame  # noqa: F401
    except ImportError:
        print("Error: Pygame is required to run Snake Game.")
        print("Install it with: pip install -r requirements.txt")
        sys.exit(1)

    from snake_game.config import HIGH_SCORE_PATH
    from snake_game.ui.game_app import SnakeGameApp

    app = SnakeGameApp(high_score_path=HIGH_SCORE_PATH)
    app.run()


if __name__ == "__main__":
    main()
