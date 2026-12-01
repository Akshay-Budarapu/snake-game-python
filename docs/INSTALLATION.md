# Installation Guide

1. Install **Python 3.11+**.
2. Extract `snake-game-python.zip` and enter `snake-game-python`.
3. Create and activate a virtual environment:
   - Windows PowerShell: `python -m venv .venv && .\.venv\Scripts\Activate.ps1`
   - Linux/macOS: `python3 -m venv .venv && source .venv/bin/activate`
4. Install dependencies: `pip install -r requirements.txt` (or `pip install -r requirements-dev.txt` for `pytest` and `ruff`).
5. Verify with `python scripts/setup.py` and launch `python main.py`.
