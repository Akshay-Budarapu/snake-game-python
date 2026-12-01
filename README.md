# Snake Game — Neon Serpent Arcade Snake

A responsive, deterministic Pygame Snake arcade game with a framework-independent simulation engine, fair 2-deep turn queuing, colorblind-safe visuals, and atomic high-score persistence.

## Key Features

- **Fair 2-Deep Direction Queue**: Rapid perpendicular double-turns (e.g., `Up` then `Left` while moving `Right`) execute smoothly across consecutive ticks while strictly blocking illegal 180-degree reversals.
- **Fixed-Step Simulation Loop**: `FixedStepAccumulator` decouples game speed from render FPS (60 FPS cap) and clamps delta time (`max_dt = 0.25s`, max 4 steps/frame) so window drags or OS stalls never cause instant wall collisions.
- **Exact Classic Snake Rules**: Wall collision on all four edges, self-collision, moving into the vacating tail cell permitted when not eating (blocked when eating/growing), and `BOARD_CLEARED` victory when no free cells remain.
- **Difficulty Speed Curve**:
  - `Easy`: starts at `7.0` ticks/sec
  - `Normal`: starts at `10.0` ticks/sec
  - `Hard`: starts at `14.0` ticks/sec
  - Progressive acceleration: `+0.6` ticks/sec every 3 food collected, capped at `24.0` ticks/sec.
- **Accessible Visuals & Audio**: Toggle between `Carbon & Copper` and `Colorblind-Safe` palettes (`C`), directional snake head eyes and diamond food shape (never color alone), procedural sound effects with Mute (`M`) and Volume (`+`/`-`), and non-fatal audio fallback.
- **Window & Lifecycle Polish**: Resizable window and Fullscreen (`F11`) playfield scaling, automatic pause on focus loss (`WINDOWFOCUSLOST`), and atomic high-score storage in the OS user data directory with intentional reset (`Delete` on menu).

## Installation

### Prerequisites
- **Python 3.11+**
- **Pygame 2.5+** (`pip install -r requirements.txt`)

### Setup from Source Archive

**Windows (PowerShell):**
```powershell
Expand-Archive snake-game-python.zip -DestinationPath .
cd snake-game-python
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
python scripts/setup.py
```

**Linux / macOS:**
```bash
unzip snake-game-python.zip
cd snake-game-python
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python scripts/setup.py
```

## Running the Game

```bash
python main.py
```

### Controls
- `Arrow Keys` / `WASD` — Steer snake
- `1` / `2` / `3` — Select difficulty on Main Menu (`Easy` / `Normal` / `Hard`)
- `Enter` / `Space` — Start / Resume / Play Again
- `P` / `Space` — Pause / Resume during play
- `M` — Toggle sound mute; `+` / `-` — Adjust volume
- `C` — Switch color palette (`Carbon & Copper` / `Colorblind-Safe`)
- `F11` — Toggle Fullscreen
- `Delete` — Reset saved high score (on Main Menu)
- `Esc` — Return to Main Menu

## Running Tests & Quality Checks

```bash
# Run deterministic test suite (works with pytest or stdlib fallback)
python scripts/test.py

# Directly with pytest (when installed)
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy pytest -v

# Linting with Ruff (when installed)
ruff check .

# Build clean reproducible distribution archive
python scripts/package.py
```

## High-Score Storage Location
- **Windows**: `%APPDATA%\SnakeGame\high_score.json`
- **macOS**: `~/Library/Application Support/SnakeGame/high_score.json`
- **Linux**: `~/.local/share/snake-game-python/high_score.json`

Corrupted JSON files are automatically backed up to `high_score.json.bak` and safely reset to `0`.

## Screenshots

Screenshots are **not yet captured** (the packaging environment is headless without Pygame installed). See [docs/SCREENSHOTS.md](docs/SCREENSHOTS.md) for the local capture checklist covering Menu, Gameplay, Pause, and Game Over screens.

## License

MIT License — see [LICENSE](LICENSE).

## Author

**Akshay Budarapu**
- GitHub: [https://github.com/Akshay-Budarapu](https://github.com/Akshay-Budarapu)
- Copyright (c) 2026 Akshay Budarapu
