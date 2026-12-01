# Architecture

- `core/engine.py`: Pure Python `SnakeEngine`, `Direction`, `Difficulty`, `GameStatus`, `GameOverReason`, `StepOutcome`, `FixedStepAccumulator`, and atomic `HighScoreStore`. Zero Pygame imports.
- `core/palettes.py`: `SnakePalette` definitions (`Carbon & Copper` and `Colorblind-Safe`).
- `ui/game_app.py`: Pygame event loop, scaled playfield renderer, cached overlay surface, procedural sine-wave audio synthesis, and focus-loss auto-pause.
