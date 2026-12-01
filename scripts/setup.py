"""Environment verification script for Snake Game."""

from __future__ import annotations

import importlib.util
import platform


def main() -> int:
    print("Product        : Snake Game (Neon Serpent — Arcade Snake)")
    print(f"Python version : {platform.python_version()} (requires >= 3.11)")
    print(f"Platform       : {platform.system()} {platform.release()}")

    checks = [
        ("pygame", "Required runtime dependency (pip install -r requirements.txt)"),
        ("json", "Required stdlib module"),
        ("pytest", "Optional dev test runner (pip install -r requirements-dev.txt)"),
        ("ruff", "Optional linter (pip install -r requirements-dev.txt)"),
    ]
    missing_core = 0
    for mod, desc in checks:
        found = importlib.util.find_spec(mod) is not None
        status = "OK" if found else f"MISSING ({desc})"
        print(f"  - {mod:<10}: {status}")
        if not found and mod == "pygame":
            missing_core += 1

    if missing_core:
        print("\nInstall runtime dependencies with: pip install -r requirements.txt")
        return 1
    print("\nEnvironment check complete. Launch with: python main.py")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
