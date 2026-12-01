"""Deterministic unit tests for SnakeEngine, direction queue, collisions, speed curve, and accumulator."""

from __future__ import annotations

import math
import random

from snake_game.config import ICON_PATH
from snake_game.core.engine import (
    BONUS_FOOD_DURATION_TICKS,
    BONUS_FOOD_INTERVAL,
    BONUS_FOOD_POINTS,
    Difficulty,
    Direction,
    FixedStepAccumulator,
    GameOverReason,
    GameStatus,
    SnakeEngine,
)
from snake_game.core.palettes import PALETTES, lerp_color


def test_grid_validation_and_initial_geometry() -> None:
    for bad_w, bad_h in ((5, 10), (10, 5), (61, 10), (True, 10), (10, 10.5)):
        raised = False
        try:
            SnakeEngine(grid_width=bad_w, grid_height=bad_h)  # type: ignore[arg-type]
        except ValueError:
            raised = True
        assert raised

    game = SnakeEngine(grid_width=12, grid_height=10, rng=random.Random(42))
    assert game.status == GameStatus.MENU
    assert len(game.snake) == 3
    assert game.snake == [(6, 5), (5, 5), (4, 5)]
    assert game.food is not None and game.food not in game.snake
    assert ICON_PATH.is_file()


def test_two_deep_direction_queue_prevents_reversal_and_preserves_double_turns() -> None:
    game = SnakeEngine(grid_width=12, grid_height=10, rng=random.Random(1))
    game.reset(start_immediately=True)
    # Moving RIGHT: immediate LEFT and duplicate RIGHT must be rejected
    assert game.queue_direction(Direction.LEFT) is False
    assert game.queue_direction(Direction.RIGHT) is False

    # Rapid U-turn: UP then LEFT queued before tick -> UP on tick 1, LEFT on tick 2
    assert game.queue_direction(Direction.UP) is True
    assert game.queue_direction(Direction.DOWN) is False  # opposite of queued UP
    assert game.queue_direction(Direction.LEFT) is True
    assert game.queue_direction(Direction.DOWN) is False  # queue full (depth 2)

    hx, hy = game.snake[0]
    game.step()
    assert game.snake[0] == (hx, hy - 1)
    assert game.direction == Direction.UP

    game.step()
    assert game.snake[0] == (hx - 1, hy - 1)
    assert game.direction == Direction.LEFT


def test_wall_collisions_on_all_four_edges() -> None:
    edge_cases = [
        (Direction.RIGHT, [(5, 3), (4, 3), (3, 3)]),  # hits x=6
        (Direction.LEFT, [(0, 3), (1, 3), (2, 3)]),   # hits x=-1
        (Direction.UP, [(3, 0), (3, 1), (3, 2)]),     # hits y=-1
        (Direction.DOWN, [(3, 5), (3, 4), (3, 3)]),   # hits y=6
    ]
    for direction, body in edge_cases:
        game = SnakeEngine(grid_width=6, grid_height=6, rng=random.Random(7))
        game.reset(start_immediately=True)
        game.snake = list(body)
        game.direction = direction
        game.food = (0, 0) if (0, 0) not in body else (5, 5)
        out = game.step()
        assert out.game_over is True
        assert out.reason == GameOverReason.WALL
        assert game.status == GameStatus.GAME_OVER


def test_vacating_tail_allowed_when_not_eating_and_blocked_when_eating() -> None:
    # 2x2 closed loop where head is adjacent to tail (0, 0) -> moving UP into (0, 0)
    game = SnakeEngine(grid_width=6, grid_height=6, rng=random.Random(2))
    game.reset(start_immediately=True)
    game.snake = [(0, 1), (1, 1), (1, 0), (0, 0)]
    game.direction = Direction.UP
    game.food = (5, 5)  # not eating -> tail (0, 0) vacates!
    out = game.step()
    assert out.game_over is False
    assert game.snake[0] == (0, 0)

    # Self-collision into non-tail body segment
    game2 = SnakeEngine(grid_width=6, grid_height=6, rng=random.Random(2))
    game2.reset(start_immediately=True)
    game2.snake = [(2, 2), (3, 2), (3, 1), (2, 1), (1, 1)]
    game2.direction = Direction.UP
    game2.food = (5, 5)
    out2 = game2.step()
    assert out2.game_over is True
    assert out2.reason == GameOverReason.SELF


def test_full_board_completion_and_speed_curve() -> None:
    game = SnakeEngine(grid_width=6, grid_height=6, difficulty=Difficulty.EASY, rng=random.Random(5))
    assert math.isclose(game.ticks_per_second, 7.0)
    game.set_difficulty(Difficulty.HARD)
    assert math.isclose(game.ticks_per_second, 14.0)
    game.score = 100
    assert math.isclose(game.ticks_per_second, 24.0)  # capped

    # Fill 35 of 36 cells, put food in the single remaining cell (0, 0)
    game.reset(start_immediately=True)
    cells = [(x, y) for y in range(6) for x in range(6) if (x, y) != (0, 0)]
    # Place head at (1, 0) moving LEFT into (0, 0)
    cells.remove((1, 0))
    game.snake = [(1, 0)] + cells
    game.direction = Direction.LEFT
    game.food = (0, 0)
    out = game.step()
    assert out.ate_food is True
    assert out.game_over is True
    assert out.reason == GameOverReason.BOARD_CLEARED
    assert game.food is None


def test_step_outside_playing_does_not_mutate_state() -> None:
    game = SnakeEngine(grid_width=10, grid_height=10, rng=random.Random(3))
    # MENU state
    before = list(game.snake)
    game.step()
    assert game.snake == before

    # PAUSED state
    game.reset(start_immediately=True)
    game.toggle_pause()
    assert game.status == GameStatus.PAUSED
    before_paused = list(game.snake)
    game.step()
    assert game.snake == before_paused


def test_fixed_step_accumulator_and_palettes() -> None:
    acc = FixedStepAccumulator(max_dt=0.25, max_steps_per_frame=3)
    assert acc.consume_steps(-0.5, 10.0) == 0
    assert acc.consume_steps(float("nan"), 10.0) == 0
    assert acc.consume_steps(0.10, 10.0) == 1
    # Huge 5-second stall is clamped to max_dt=0.25 -> at 10 TPS only 2 steps, not 50!
    assert acc.consume_steps(5.0, 10.0) == 2
    # At 24 TPS, 0.25s = 6 steps, capped to max_steps_per_frame=3
    acc.reset()
    assert acc.consume_steps(0.25, 24.0) == 3

    assert len(PALETTES) >= 3
    assert any("Colorblind" in p.name for p in PALETTES)
    assert lerp_color((0, 100, 200), (100, 200, 100), 0.5) == (50, 150, 150)
    assert lerp_color((10, 20, 30), (40, 50, 60), -1.0) == (10, 20, 30)
    assert lerp_color((10, 20, 30), (40, 50, 60), 2.0) == (40, 50, 60)


def test_wrap_walls_mode_wraps_all_four_edges() -> None:
    cases = [
        (Direction.RIGHT, [(5, 2), (4, 2), (3, 2)], (0, 2)),
        (Direction.LEFT, [(0, 2), (1, 2), (2, 2)], (5, 2)),
        (Direction.UP, [(2, 0), (2, 1), (2, 2)], (2, 5)),
        (Direction.DOWN, [(2, 5), (2, 4), (2, 3)], (2, 0)),
    ]
    for direction, body, expected_head in cases:
        game = SnakeEngine(grid_width=6, grid_height=6, wrap_walls=True, rng=random.Random(9))
        game.reset(start_immediately=True)
        game.snake = list(body)
        game.direction = direction
        game.food = (3, 3)
        out = game.step()
        assert out.game_over is False
        assert game.snake[0] == expected_head


def test_bonus_food_spawn_collection_expiration_and_stats() -> None:
    game = SnakeEngine(grid_width=12, grid_height=10, rng=random.Random(11))
    game.reset(start_immediately=True)

    # Eat BONUS_FOOD_INTERVAL foods deterministically by placing food directly ahead
    for i in range(BONUS_FOOD_INTERVAL):
        hx, hy = game.snake[0]
        dx, dy = game.direction.value
        target = (hx + dx, hy + dy)
        if not (0 <= target[0] < game.grid_width and 0 <= target[1] < game.grid_height):
            game.queue_direction(Direction.DOWN)
            game.step()
            hx, hy = game.snake[0]
            dx, dy = game.direction.value
            target = (hx + dx, hy + dy)
        game.food = target
        out = game.step()
        assert out.ate_food is True
        assert game.foods_eaten == i + 1

    assert game.bonus_food is not None
    assert game.bonus_ticks_remaining == BONUS_FOOD_DURATION_TICKS
    assert game.score == BONUS_FOOD_INTERVAL

    # Eat bonus food directly
    bx, by = game.bonus_food
    game.snake = [(bx - 1, by), (bx - 2, by), (bx - 3, by)] if bx >= 3 else [(bx + 1, by), (bx + 2, by), (bx + 3, by)]
    game.direction = Direction.RIGHT if bx >= 3 else Direction.LEFT
    game.food = (0, 0) if (0, 0) not in game.snake and (0, 0) != (bx, by) else (11, 9)
    out_bonus = game.step()
    assert out_bonus.ate_bonus is True
    assert out_bonus.points_gained == BONUS_FOOD_POINTS
    assert game.score == BONUS_FOOD_INTERVAL + BONUS_FOOD_POINTS
    assert game.bonus_food is None
    assert game.max_length >= 4
    assert game.steps_taken > 0

    # Verify expiration when not eaten
    game.bonus_food = (0, 0)
    game.bonus_ticks_remaining = 2
    game.snake = [(6, 5), (5, 5), (4, 5)]
    game.direction = Direction.RIGHT
    game.food = (11, 9)
    game.step()
    assert game.bonus_food == (0, 0)
    assert game.bonus_ticks_remaining == 1
    game.step()
    assert game.bonus_food is None
    assert game.bonus_ticks_remaining == 0
