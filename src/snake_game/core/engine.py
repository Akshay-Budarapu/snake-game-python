"""Pure Python Snake game engine, fixed-step accumulator, and atomic high-score store.

Core Guarantees:
- Framework-independent (zero Pygame imports) so all gameplay rules are deterministically testable.
- Bounded 2-deep FIFO direction queue prevents rapid-key 180-degree self-reversal while
  preserving crisp perpendicular double-turns across consecutive ticks.
- Moving into the tail cell is permitted when not eating (since the tail vacates on that tick),
  and forbidden when eating (since the tail stays occupied as the snake grows).
- HighScoreStore uses atomic temp-file replacement, schema validation, and `.bak` recovery.
"""

from __future__ import annotations

import json
import math
import random
from collections import deque
from dataclasses import dataclass
from enum import Enum, StrEnum
from pathlib import Path

from snake_game.config import MAX_GRID_SIZE, MAX_HIGH_SCORE, MIN_GRID_SIZE

HIGH_SCORE_SCHEMA_VERSION = 1
MAX_INPUT_QUEUE_DEPTH = 2
BONUS_FOOD_INTERVAL = 5
BONUS_FOOD_DURATION_TICKS = 35
BONUS_FOOD_POINTS = 3


class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

    def is_opposite(self, other: Direction) -> bool:
        dx1, dy1 = self.value
        dx2, dy2 = other.value
        return dx1 + dx2 == 0 and dy1 + dy2 == 0


class Difficulty(StrEnum):
    EASY = "Easy"
    NORMAL = "Normal"
    HARD = "Hard"


DIFFICULTY_BASE_TPS: dict[Difficulty, float] = {
    Difficulty.EASY: 7.0,
    Difficulty.NORMAL: 10.0,
    Difficulty.HARD: 14.0,
}
SPEED_STEP_FOOD_INTERVAL = 3
SPEED_STEP_INCREMENT = 0.6
MAX_TICKS_PER_SECOND = 24.0


class GameStatus(StrEnum):
    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"


class GameOverReason(StrEnum):
    NONE = "none"
    WALL = "Hit the arena wall"
    SELF = "Collided with own body"
    BOARD_CLEARED = "Board cleared — perfect game!"


@dataclass(frozen=True)
class StepOutcome:
    """Result of advancing the snake by one logical simulation tick."""

    ate_food: bool
    game_over: bool
    score: int
    high_score: int
    reason: GameOverReason = GameOverReason.NONE
    new_high_score: bool = False
    ate_bonus: bool = False
    points_gained: int = 0


class FixedStepAccumulator:
    """Separates simulation cadence from render FPS and caps post-stall catch-up."""

    def __init__(self, max_dt: float = 0.25, max_steps_per_frame: int = 4) -> None:
        if max_dt <= 0 or not math.isfinite(max_dt):
            raise ValueError("max_dt must be a positive finite number.")
        if max_steps_per_frame < 1:
            raise ValueError("max_steps_per_frame must be at least 1.")
        self.max_dt = float(max_dt)
        self.max_steps_per_frame = int(max_steps_per_frame)
        self._accumulator = 0.0

    def reset(self) -> None:
        self._accumulator = 0.0

    def consume_steps(self, dt: float, ticks_per_second: float) -> int:
        """Advance accumulator by clamped dt and return number of simulation ticks to run."""
        if not math.isfinite(dt) or dt <= 0.0 or ticks_per_second <= 0.0:
            return 0
        clamped_dt = min(dt, self.max_dt)
        step_interval = 1.0 / ticks_per_second
        self._accumulator += clamped_dt

        steps = 0
        while self._accumulator >= step_interval and steps < self.max_steps_per_frame:
            self._accumulator -= step_interval
            steps += 1

        # If we hit the per-frame step cap, discard excess backlog to avoid spiral-of-death.
        if steps == self.max_steps_per_frame and self._accumulator > step_interval:
            self._accumulator = 0.0
        return steps


class HighScoreStore:
    """Atomically persists and validates the best Snake score in a local JSON file."""

    def __init__(self, file_path: Path) -> None:
        self.file_path = Path(file_path)

    def load(self) -> int:
        if not self.file_path.exists():
            return 0
        try:
            raw = self._read_validated_payload()
            return raw["high_score"]  # type: ignore[return-value]
        except (OSError, json.JSONDecodeError, ValueError):
            self._backup_corrupt_file()
            return 0

    def load_by_difficulty(self) -> dict[Difficulty, int]:
        """Load per-difficulty high scores if present, returning zeros for missing entries."""
        defaults = {diff: 0 for diff in Difficulty}
        if not self.file_path.exists():
            return defaults
        try:
            raw = self._read_validated_payload()
            by_diff = raw.get("by_difficulty")
            if isinstance(by_diff, dict):
                for diff in Difficulty:
                    val = by_diff.get(diff.value, 0)
                    if not isinstance(val, bool) and isinstance(val, int) and 0 <= val <= MAX_HIGH_SCORE:
                        defaults[diff] = val
            return defaults
        except (OSError, json.JSONDecodeError, ValueError):
            return defaults

    def _read_validated_payload(self) -> dict[str, object]:
        raw = json.loads(self.file_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("High score JSON root must be an object.")
        val = raw.get("high_score", 0)
        if isinstance(val, bool) or not isinstance(val, int):
            raise ValueError("high_score must be an integer.")
        if val < 0 or val > MAX_HIGH_SCORE:
            raise ValueError("high_score out of supported bounds.")
        return raw

    def save(self, score: int, by_difficulty: dict[Difficulty, int] | None = None) -> bool:
        """Atomically write validated score. Returns False on I/O failure without corrupting existing file."""
        if isinstance(score, bool) or not isinstance(score, int):
            raise ValueError("Score must be an integer.")
        clamped = max(0, min(MAX_HIGH_SCORE, score))
        payload: dict[str, object] = {
            "schema_version": HIGH_SCORE_SCHEMA_VERSION,
            "high_score": clamped,
        }
        if by_difficulty is not None:
            payload["by_difficulty"] = {
                diff.value: max(0, min(MAX_HIGH_SCORE, int(by_difficulty.get(diff, 0))))
                for diff in Difficulty
            }
        tmp_path = self.file_path.with_suffix(".json.tmp")
        try:
            self.file_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
            tmp_path.replace(self.file_path)
            return True
        except OSError:
            try:
                if tmp_path.exists():
                    tmp_path.unlink()
            except OSError:
                pass
            return False

    def reset(self) -> bool:
        """Explicitly reset stored high score to 0."""
        return self.save(0, by_difficulty={diff: 0 for diff in Difficulty})

    def _backup_corrupt_file(self) -> None:
        try:
            backup = self.file_path.with_suffix(".json.bak")
            if self.file_path.exists():
                self.file_path.replace(backup)
        except OSError:
            pass


class SnakeEngine:
    """Framework-independent Snake game state machine."""

    def __init__(
        self,
        grid_width: int = 24,
        grid_height: int = 18,
        difficulty: Difficulty = Difficulty.NORMAL,
        high_score_store: HighScoreStore | None = None,
        rng: random.Random | None = None,
        wrap_walls: bool = False,
    ) -> None:
        for label, dim in (("grid_width", grid_width), ("grid_height", grid_height)):
            if isinstance(dim, bool) or not isinstance(dim, int):
                raise ValueError(f"{label} must be an integer.")
            if not (MIN_GRID_SIZE <= dim <= MAX_GRID_SIZE):
                raise ValueError(
                    f"{label} must be between {MIN_GRID_SIZE} and {MAX_GRID_SIZE}."
                )

        self.grid_width = grid_width
        self.grid_height = grid_height
        self.difficulty = difficulty
        self.wrap_walls = wrap_walls
        self._store = high_score_store
        self._rng = rng or random.Random()
        self.high_score: int = self._store.load() if self._store else 0
        self.high_scores_by_difficulty: dict[Difficulty, int] = (
            self._store.load_by_difficulty()
            if self._store
            else {diff: 0 for diff in Difficulty}
        )
        self.status: GameStatus = GameStatus.MENU
        self.game_over_reason: GameOverReason = GameOverReason.NONE
        self.snake: list[tuple[int, int]] = []
        self.direction: Direction = Direction.RIGHT
        self._direction_queue: deque[Direction] = deque(maxlen=MAX_INPUT_QUEUE_DEPTH)
        self.food: tuple[int, int] | None = None
        self.bonus_food: tuple[int, int] | None = None
        self.bonus_ticks_remaining: int = 0
        self.score: int = 0
        self.foods_eaten: int = 0
        self.steps_taken: int = 0
        self.max_length: int = 3
        self.beat_high_score_this_run: bool = False
        self.reset(start_immediately=False)

    def reset(self, start_immediately: bool = True) -> None:
        """Reset snake to center, clear score/queue, and spawn fresh food."""
        cx = self.grid_width // 2
        cy = self.grid_height // 2
        self.snake = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction = Direction.RIGHT
        self._direction_queue.clear()
        self.score = 0
        self.foods_eaten = 0
        self.steps_taken = 0
        self.max_length = len(self.snake)
        self.bonus_food = None
        self.bonus_ticks_remaining = 0
        self.beat_high_score_this_run = False
        self.game_over_reason = GameOverReason.NONE
        self.food = self._spawn_food()
        self.status = GameStatus.PLAYING if start_immediately else GameStatus.MENU

    def reset_high_score(self) -> None:
        """Intentionally clear both in-memory and persisted high score."""
        self.high_score = 0
        self.high_scores_by_difficulty = {diff: 0 for diff in Difficulty}
        self.beat_high_score_this_run = False
        if self._store:
            self._store.reset()

    def set_difficulty(self, difficulty: Difficulty) -> None:
        self.difficulty = difficulty

    def toggle_wrap_walls(self) -> None:
        """Toggle between classic solid walls and wrap-around portal walls."""
        self.wrap_walls = not self.wrap_walls

    @property
    def difficulty_high_score(self) -> int:
        return self.high_scores_by_difficulty.get(self.difficulty, 0)

    @property
    def ticks_per_second(self) -> float:
        """Progressive speed increase (+0.6 TPS per 3 food, capped at 24.0 TPS)."""
        base = DIFFICULTY_BASE_TPS[self.difficulty]
        effective_food = self.foods_eaten if self.foods_eaten > 0 else self.score
        return min(
            MAX_TICKS_PER_SECOND,
            base + (effective_food // SPEED_STEP_FOOD_INTERVAL) * SPEED_STEP_INCREMENT,
        )

    def queue_direction(self, new_direction: Direction) -> bool:
        """Queue up to 2 valid turns while preventing immediate 180-degree reversal."""
        if len(self._direction_queue) >= MAX_INPUT_QUEUE_DEPTH:
            return False
        reference = self._direction_queue[-1] if self._direction_queue else self.direction
        if new_direction == reference or reference.is_opposite(new_direction):
            return False
        self._direction_queue.append(new_direction)
        return True

    def toggle_pause(self) -> None:
        if self.status == GameStatus.PLAYING:
            self.status = GameStatus.PAUSED
        elif self.status == GameStatus.PAUSED:
            self.status = GameStatus.PLAYING

    def pause(self) -> None:
        if self.status == GameStatus.PLAYING:
            self.status = GameStatus.PAUSED

    def _spawn_food(self, exclude: tuple[int, int] | None = None) -> tuple[int, int] | None:
        occupied = set(self.snake)
        if exclude is not None:
            occupied.add(exclude)
        free_cells = [
            (x, y)
            for x in range(self.grid_width)
            for y in range(self.grid_height)
            if (x, y) not in occupied
        ]
        if not free_cells:
            return None
        return self._rng.choice(free_cells)

    def _record_high_scores(self) -> bool:
        """Update overall and per-difficulty high scores; return True if overall high score was beaten."""
        new_best_now = False
        diff_best = self.high_scores_by_difficulty.get(self.difficulty, 0)
        diff_updated = self.score > diff_best
        if diff_updated:
            self.high_scores_by_difficulty[self.difficulty] = self.score
        if self.score > self.high_score:
            self.high_score = self.score
            self.beat_high_score_this_run = True
            new_best_now = True
        if (new_best_now or diff_updated) and self._store:
            self._store.save(self.high_score, by_difficulty=self.high_scores_by_difficulty)
        return new_best_now

    def step(self) -> StepOutcome:
        """Advance game state by exactly one logical grid tick."""
        if self.status != GameStatus.PLAYING:
            return StepOutcome(
                ate_food=False,
                game_over=self.status == GameStatus.GAME_OVER,
                score=self.score,
                high_score=self.high_score,
                reason=self.game_over_reason,
                new_high_score=self.beat_high_score_this_run,
            )

        if self._direction_queue:
            self.direction = self._direction_queue.popleft()

        dx, dy = self.direction.value
        head_x, head_y = self.snake[0]
        next_x, next_y = head_x + dx, head_y + dy

        # Wall collision or wrap-around portal check
        if self.wrap_walls:
            new_head = (next_x % self.grid_width, next_y % self.grid_height)
        elif not (0 <= next_x < self.grid_width and 0 <= next_y < self.grid_height):
            self.status = GameStatus.GAME_OVER
            self.game_over_reason = GameOverReason.WALL
            return StepOutcome(
                False, True, self.score, self.high_score, self.game_over_reason, self.beat_high_score_this_run
            )
        else:
            new_head = (next_x, next_y)

        ate_food = new_head == self.food
        ate_bonus = self.bonus_food is not None and new_head == self.bonus_food
        grew = ate_food or ate_bonus

        # Moving into the vacating tail cell is legal when NOT growing, illegal when growing
        body_to_check = self.snake if grew else self.snake[:-1]
        if new_head in body_to_check:
            self.status = GameStatus.GAME_OVER
            self.game_over_reason = GameOverReason.SELF
            return StepOutcome(
                False, True, self.score, self.high_score, self.game_over_reason, self.beat_high_score_this_run
            )

        self.snake.insert(0, new_head)
        self.steps_taken += 1
        points_gained = 0

        if ate_food:
            self.foods_eaten += 1
            points_gained += 1
            self.score += 1
            self.food = self._spawn_food(exclude=self.bonus_food)
            if self.food is None:
                self.bonus_food = None
                self.bonus_ticks_remaining = 0
                self.status = GameStatus.GAME_OVER
                self.game_over_reason = GameOverReason.BOARD_CLEARED
            elif self.foods_eaten % BONUS_FOOD_INTERVAL == 0 and self.bonus_food is None:
                self.bonus_food = self._spawn_food(exclude=self.food)
                if self.bonus_food is not None:
                    self.bonus_ticks_remaining = BONUS_FOOD_DURATION_TICKS

        if ate_bonus:
            points_gained += BONUS_FOOD_POINTS
            self.score += BONUS_FOOD_POINTS
            self.bonus_food = None
            self.bonus_ticks_remaining = 0
        elif not ate_food and self.bonus_food is not None:
            self.bonus_ticks_remaining -= 1
            if self.bonus_ticks_remaining <= 0:
                self.bonus_food = None
                self.bonus_ticks_remaining = 0

        if not grew:
            self.snake.pop()

        self.max_length = max(self.max_length, len(self.snake))
        new_best_now = self._record_high_scores() if points_gained > 0 else False

        return StepOutcome(
            ate_food=ate_food,
            game_over=self.status == GameStatus.GAME_OVER,
            score=self.score,
            high_score=self.high_score,
            reason=self.game_over_reason,
            new_high_score=new_best_now,
            ate_bonus=ate_bonus,
            points_gained=points_gained,
        )
