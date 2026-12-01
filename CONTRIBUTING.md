# Contributing

1. Create a focused branch from `main`.
2. Keep `core/engine.py` and `core/palettes.py` strictly free of Pygame imports so gameplay rules remain deterministically unit-testable.
3. Add deterministic unit tests (using seeded `random.Random` — no real `time.sleep`).
4. Run `python scripts/test.py` (or `pytest -v`) and `ruff check .` before opening a pull request.
5. Never commit local high-score files, caches, virtual environments, or generated `.zip` archives.
