# Testing Guide

Run all 10 deterministic tests (zero real sleeps):
```bash
python scripts/test.py
# or with pytest:
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy pytest -v
```

## Manual GUI Verification Checklist
1. Launch `python main.py` with Pygame installed.
2. Verify difficulty selection (`1`/`2`/`3`), rapid double-turns (`Up`+`Left`), food collection, sound mute (`M`) & volume (`+`/`-`), and palette toggle (`C`).
3. Click outside the window during play to confirm auto-pause on focus loss.
4. Resize the window and toggle `F11` fullscreen to confirm clean playfield scaling.
5. Verify Game Over reason (`Wall` / `Self`) and intentional high-score reset (`Delete` on menu).
