# Changelog

All notable changes to **Snake Game (Neon Serpent — Arcade Snake)** are documented here.

## [1.1.0] - 2026-12-01

### Added
- **2-Deep FIFO Direction Queue (`core/engine.py`)**: Prevents rapid-key 180-degree self-reversal while preserving crisp double-turns (`RIGHT -> UP -> LEFT` across two consecutive ticks).
- **Fixed-Step Accumulator (`FixedStepAccumulator`)**: Separates simulation cadence from render FPS with a `0.25s` delta clamp and 4-step-per-frame cap so OS stalls never cause catch-up collisions.
- **Explicit `GameOverReason` & New High Score Badge**: Distinguishes `WALL`, `SELF`, and `BOARD_CLEARED` outcomes clearly on the Game Over overlay.
- **Atomic `HighScoreStore` (`core/engine.py`)**: Schema-versioned (`v1`), atomic temp-file writes, strict bounds/type validation (rejecting `bool`, negatives, and oversized values), `.bak` corruption recovery, and explicit `reset()` (`Delete` on menu).
- **Accessible Arcade Visuals (`core/palettes.py`, `ui/game_app.py`)**: Added Colorblind-Safe palette (`C` toggle), directional snake head eyes, diamond food shape with highlight, volume control (`+`/`-`) + mute (`M`), auto-pause on `WINDOWFOCUSLOST`, cached overlay surface, and resizable/fullscreen (`F11`) scaled playfield.
- **Expanded Deterministic Tests & CI**: Grew from 4 to 10 deterministic tests across 2 files plus `.github/workflows/ci.yml` configured with `SDL_VIDEODRIVER=dummy` and `SDL_AUDIODRIVER=dummy`.

### Fixed
- Corrected all repository copyright, metadata, and documentation attribution to **Akshay Budarapu** (`Akshay-Budarapu`).
- Moved default high-score persistence to platform-aware user data directories outside the repository tree.
- Eliminated per-frame `pygame.Surface` allocation in `_draw_overlay()`.

## [1.0.0] - 2026-11-30
- Initial standalone Pygame Snake release with 3 difficulties, pause/resume, synthesized beeps, and JSON high-score storage.
