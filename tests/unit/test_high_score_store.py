"""Deterministic tests for atomic HighScoreStore validation, recovery, and write-failure safety."""

from __future__ import annotations

import json
from pathlib import Path

from snake_game.config import MAX_HIGH_SCORE
from snake_game.core.engine import Difficulty, HighScoreStore, SnakeEngine


def test_high_score_missing_save_load_and_reset(tmp_path: Path) -> None:
    nested = tmp_path / "sub" / "high_score.json"
    store = HighScoreStore(nested)
    assert store.load() == 0

    assert store.save(42) is True
    assert nested.is_file()
    assert store.load() == 42

    assert store.reset() is True
    assert store.load() == 0


def test_high_score_rejects_corrupt_negative_bool_and_oversized(tmp_path: Path) -> None:
    for idx, content in enumerate(
        [
            "{not valid json",
            json.dumps({"high_score": -5}),
            json.dumps({"high_score": True}),
            json.dumps({"high_score": "100"}),
            json.dumps({"high_score": MAX_HIGH_SCORE + 1}),
            json.dumps([1, 2, 3]),
        ]
    ):
        p = tmp_path / f"bad_{idx}.json"
        p.write_text(content, encoding="utf-8")
        store = HighScoreStore(p)
        assert store.load() == 0
        assert p.with_suffix(".json.bak").is_file()


def test_high_score_write_failure_preserves_safety_and_engine_reset(tmp_path: Path) -> None:
    # Point store at an existing directory so temp-file replace raises OSError
    dir_target = tmp_path / "dir_as_file.json"
    dir_target.mkdir()
    store = HighScoreStore(dir_target)
    assert store.save(10) is False

    # Engine high-score reset clears persisted value
    valid_path = tmp_path / "hs.json"
    store2 = HighScoreStore(valid_path)
    store2.save(15)
    game = SnakeEngine(grid_width=10, grid_height=10, high_score_store=store2)
    assert game.high_score == 15
    game.reset_high_score()
    assert game.high_score == 0
    assert store2.load() == 0


def test_per_difficulty_high_scores_and_v1_backward_compat(tmp_path: Path) -> None:
    p = tmp_path / "hs_diff.json"
    # Simulate a legacy v1 file without by_difficulty
    p.write_text(json.dumps({"schema_version": 1, "high_score": 25}), encoding="utf-8")
    store = HighScoreStore(p)
    assert store.load() == 25
    assert store.load_by_difficulty() == {
        Difficulty.EASY: 0,
        Difficulty.NORMAL: 0,
        Difficulty.HARD: 0,
    }

    # Save per-difficulty scores and reload
    by_diff = {Difficulty.EASY: 12, Difficulty.NORMAL: 25, Difficulty.HARD: 9}
    assert store.save(25, by_difficulty=by_diff) is True
    assert store.load() == 25
    assert store.load_by_difficulty() == by_diff
