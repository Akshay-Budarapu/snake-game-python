"""Pygame graphical interface for Snake Game (Neon Serpent — Arcade Snake)."""

from __future__ import annotations

import array
import math
import random
from dataclasses import dataclass
from pathlib import Path

import pygame

from snake_game.config import (
    APP_SUBTITLE,
    APP_TITLE,
    APP_VERSION,
    AUTHOR,
    DEFAULT_GRID_HEIGHT,
    DEFAULT_GRID_WIDTH,
    ICON_PATH,
)
from snake_game.core.engine import (
    BONUS_FOOD_DURATION_TICKS,
    Difficulty,
    Direction,
    FixedStepAccumulator,
    GameOverReason,
    GameStatus,
    HighScoreStore,
    SnakeEngine,
)
from snake_game.core.palettes import PALETTES, RGB, SnakePalette, lerp_color


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: RGB
    radius: float


@dataclass
class FloatingText:
    text: str
    x: float
    y: float
    life: float
    max_life: float
    color: RGB


def _make_tone_sequence(
    notes: list[tuple[float, int]],
    volume: float = 0.25,
) -> pygame.mixer.Sound | None:
    """Synthesize a click-free enveloped multi-note waveform without external audio assets."""
    try:
        sample_rate = 22050
        buf = array.array("h")
        base_amp = 32767 * max(0.0, min(1.0, volume))
        fade_in_samples = int(sample_rate * 0.005)
        fade_out_samples = int(sample_rate * 0.015)

        for frequency, duration_ms in notes:
            n_samples = max(1, int(sample_rate * (duration_ms / 1000.0)))
            for i in range(n_samples):
                env = 1.0
                if i < fade_in_samples and fade_in_samples > 0:
                    env = min(env, i / fade_in_samples)
                remaining = n_samples - 1 - i
                if remaining < fade_out_samples and fade_out_samples > 0:
                    env = min(env, remaining / fade_out_samples)
                phase = 2.0 * math.pi * frequency * i / sample_rate
                wave = 0.82 * math.sin(phase) + 0.18 * math.sin(2.0 * phase)
                buf.append(int(base_amp * env * wave))
        return pygame.mixer.Sound(buffer=buf.tobytes())
    except Exception:
        return None


class SnakeGameApp:
    """Main Pygame window, fixed-step loop, responsive playfield scaling, and HUD."""

    HUD_HEIGHT = 68
    DEFAULT_CELL = 28

    def __init__(self, high_score_path: Path) -> None:
        pygame.init()
        try:
            pygame.mixer.init(frequency=22050, size=-16, channels=1)
        except Exception:
            pass

        self.engine = SnakeEngine(
            grid_width=DEFAULT_GRID_WIDTH,
            grid_height=DEFAULT_GRID_HEIGHT,
            difficulty=Difficulty.NORMAL,
            high_score_store=HighScoreStore(high_score_path),
        )
        self.accumulator = FixedStepAccumulator(max_dt=0.25, max_steps_per_frame=4)

        self.window_w = self.engine.grid_width * self.DEFAULT_CELL
        self.window_h = self.engine.grid_height * self.DEFAULT_CELL + self.HUD_HEIGHT
        self.fullscreen = False
        self.screen = pygame.display.set_mode((self.window_w, self.window_h), pygame.RESIZABLE)
        pygame.display.set_caption(f"{APP_TITLE} — {APP_SUBTITLE} (v{APP_VERSION})")
        self._load_icon()

        self.clock = pygame.time.Clock()
        self.font_title = pygame.font.SysFont("segoeui,dejavusans", 32, bold=True)
        self.font_heading = pygame.font.SysFont("segoeui,dejavusans", 20, bold=True)
        self.font_body = pygame.font.SysFont("segoeui,dejavusans", 16)
        self.font_small = pygame.font.SysFont("segoeui,dejavusans", 13)

        self.palette_index = 0
        self.auto_pause_on_blur = True
        self.muted = False
        self.volume = 0.6
        self.eat_sound = _make_tone_sequence([(587.33, 45), (880.0, 55)], volume=0.30)
        self.bonus_sound = _make_tone_sequence([(659.25, 45), (880.0, 45), (1174.66, 70)], volume=0.32)
        self.high_score_sound = _make_tone_sequence(
            [(523.25, 45), (659.25, 45), (783.99, 50), (1046.5, 90)],
            volume=0.32,
        )
        self.gameover_sound = _make_tone_sequence([(330.0, 85), (246.94, 95), (164.81, 155)], volume=0.32)
        self._apply_volume()

        self._overlay_surface: pygame.Surface | None = None
        self._overlay_size: tuple[int, int] = (0, 0)
        self._anim_time = 0.0
        self._particles: list[Particle] = []
        self._floating_texts: list[FloatingText] = []
        self._fx_rng = random.Random()
        self.running = True

    @property
    def palette(self) -> SnakePalette:
        return PALETTES[self.palette_index]

    def _load_icon(self) -> None:
        if ICON_PATH.is_file():
            try:
                pygame.display.set_icon(pygame.image.load(str(ICON_PATH)))
            except Exception:
                pass

    def _apply_volume(self) -> None:
        vol = 0.0 if self.muted else self.volume
        for snd in (self.eat_sound, self.bonus_sound, self.high_score_sound, self.gameover_sound):
            if snd is not None:
                try:
                    snd.set_volume(vol)
                except Exception:
                    pass

    def _play_sound(self, sound: pygame.mixer.Sound | None) -> None:
        if sound is not None and not self.muted and self.volume > 0.0:
            try:
                sound.play()
            except Exception:
                pass

    def _toggle_fullscreen(self) -> None:
        self.fullscreen = not self.fullscreen
        if self.fullscreen:
            self.screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            self.screen = pygame.display.set_mode((self.window_w, self.window_h), pygame.RESIZABLE)
        self._overlay_surface = None

    def _playfield_metrics(self) -> tuple[int, int, int]:
        """Compute scaled cell size and centered (offset_x, offset_y) for current window."""
        sw, sh = self.screen.get_size()
        avail_w = max(120, sw)
        avail_h = max(120, sh - self.HUD_HEIGHT)
        cell = max(10, min(avail_w // self.engine.grid_width, avail_h // self.engine.grid_height))
        board_w = cell * self.engine.grid_width
        board_h = cell * self.engine.grid_height
        ox = (sw - board_w) // 2
        oy = self.HUD_HEIGHT + (avail_h - board_h) // 2
        return cell, ox, oy

    def _start_new_run(self) -> None:
        self.engine.reset(start_immediately=True)
        self.accumulator.reset()
        self._particles.clear()
        self._floating_texts.clear()

    def _emit_burst(self, grid_pos: tuple[int, int], color: RGB, count: int, label: str) -> None:
        cell, ox, oy = self._playfield_metrics()
        cx = ox + grid_pos[0] * cell + cell / 2.0
        cy = oy + grid_pos[1] * cell + cell / 2.0
        for _ in range(count):
            angle = self._fx_rng.uniform(0.0, 2.0 * math.pi)
            speed = self._fx_rng.uniform(cell * 1.4, cell * 4.2)
            life = self._fx_rng.uniform(0.25, 0.50)
            self._particles.append(
                Particle(
                    x=cx,
                    y=cy,
                    vx=math.cos(angle) * speed,
                    vy=math.sin(angle) * speed,
                    life=life,
                    max_life=life,
                    color=color,
                    radius=max(2.0, cell * 0.12),
                )
            )
        self._floating_texts.append(
            FloatingText(text=label, x=cx, y=cy - cell * 0.25, life=0.75, max_life=0.75, color=color)
        )

    def _update_effects(self, dt: float) -> None:
        if dt <= 0.0:
            return
        alive_particles: list[Particle] = []
        for part in self._particles:
            part.life -= dt
            if part.life > 0.0:
                part.x += part.vx * dt
                part.y += part.vy * dt
                part.vx *= 0.92
                part.vy *= 0.92
                alive_particles.append(part)
        self._particles = alive_particles

        alive_texts: list[FloatingText] = []
        for item in self._floating_texts:
            item.life -= dt
            if item.life > 0.0:
                item.y -= 28.0 * dt
                alive_texts.append(item)
        self._floating_texts = alive_texts

    def run(self) -> None:
        try:
            while self.running:
                dt = self.clock.tick(60) / 1000.0
                self._handle_events()
                self._update(dt)
                self._render()
                pygame.display.flip()
        finally:
            pygame.quit()

    def _handle_events(self) -> None:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return
            if event.type == pygame.VIDEORESIZE and not self.fullscreen:
                self.window_w = max(480, event.w)
                self.window_h = max(380, event.h)
                self.screen = pygame.display.set_mode((self.window_w, self.window_h), pygame.RESIZABLE)
                self._overlay_surface = None
                continue
            if event.type == getattr(pygame, "WINDOWFOCUSLOST", -1):
                if self.auto_pause_on_blur and self.engine.status == GameStatus.PLAYING:
                    self.engine.pause()
                    self.accumulator.reset()
                continue
            if event.type != pygame.KEYDOWN:
                continue

            key = event.key
            if key == pygame.K_F11:
                self._toggle_fullscreen()
                continue
            if key == pygame.K_m:
                self.muted = not self.muted
                self._apply_volume()
                continue
            if key in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                self.volume = min(1.0, round(self.volume + 0.1, 1))
                self.muted = False
                self._apply_volume()
                continue
            if key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                self.volume = max(0.0, round(self.volume - 0.1, 1))
                self._apply_volume()
                continue
            if key == pygame.K_c:
                self.palette_index = (self.palette_index + 1) % len(PALETTES)
                self._overlay_surface = None
                continue

            if self.engine.status == GameStatus.MENU:
                if key == pygame.K_1:
                    self.engine.set_difficulty(Difficulty.EASY)
                elif key == pygame.K_2:
                    self.engine.set_difficulty(Difficulty.NORMAL)
                elif key == pygame.K_3:
                    self.engine.set_difficulty(Difficulty.HARD)
                elif key == pygame.K_w:
                    self.engine.toggle_wrap_walls()
                elif key == pygame.K_DELETE:
                    self.engine.reset_high_score()
                elif key in (pygame.K_RETURN, pygame.K_SPACE):
                    self._start_new_run()
            elif self.engine.status == GameStatus.PLAYING:
                if key in (pygame.K_UP, pygame.K_w):
                    self.engine.queue_direction(Direction.UP)
                elif key in (pygame.K_DOWN, pygame.K_s):
                    self.engine.queue_direction(Direction.DOWN)
                elif key in (pygame.K_LEFT, pygame.K_a):
                    self.engine.queue_direction(Direction.LEFT)
                elif key in (pygame.K_RIGHT, pygame.K_d):
                    self.engine.queue_direction(Direction.RIGHT)
                elif key in (pygame.K_p, pygame.K_SPACE):
                    self.engine.toggle_pause()
                    self.accumulator.reset()
                elif key == pygame.K_ESCAPE:
                    self.engine.status = GameStatus.MENU
                    self.accumulator.reset()
            elif self.engine.status == GameStatus.PAUSED:
                if key in (pygame.K_p, pygame.K_SPACE, pygame.K_RETURN):
                    self.engine.toggle_pause()
                    self.accumulator.reset()
                elif key == pygame.K_r:
                    self._start_new_run()
                elif key == pygame.K_ESCAPE:
                    self.engine.status = GameStatus.MENU
                    self.accumulator.reset()
            elif self.engine.status == GameStatus.GAME_OVER:
                if key in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                    self._start_new_run()
                elif key == pygame.K_ESCAPE:
                    self.engine.status = GameStatus.MENU
                    self.accumulator.reset()

    def _update(self, dt: float) -> None:
        self._anim_time += max(0.0, dt)
        self._update_effects(dt)
        if self.engine.status != GameStatus.PLAYING:
            return
        steps = self.accumulator.consume_steps(dt, self.engine.ticks_per_second)
        for _ in range(steps):
            head_before = self.engine.snake[0]
            outcome = self.engine.step()
            if outcome.ate_bonus:
                self._emit_burst(self.engine.snake[0], self.palette.accent, 16, f"+{outcome.points_gained} BONUS!")
                self._play_sound(self.high_score_sound if outcome.new_high_score else self.bonus_sound)
            elif outcome.ate_food:
                self._emit_burst(self.engine.snake[0], self.palette.food, 10, "+1")
                if outcome.new_high_score:
                    self._play_sound(self.high_score_sound)
                    self._floating_texts.append(
                        FloatingText(
                            text="NEW BEST!",
                            x=self.screen.get_width() / 2.0,
                            y=float(self.HUD_HEIGHT + 24),
                            life=1.1,
                            max_life=1.1,
                            color=self.palette.accent,
                        )
                    )
                else:
                    self._play_sound(self.eat_sound)
            if outcome.game_over:
                self._emit_burst(head_before, self.palette.error, 14, "CRASH!")
                self._play_sound(self.gameover_sound)
                self.accumulator.reset()
                break

    def _render(self) -> None:
        p = self.palette
        self.screen.fill(p.bg)
        cell, ox, oy = self._playfield_metrics()
        self._draw_hud()
        self._draw_grid(cell, ox, oy)
        self._draw_entities(cell, ox, oy)
        self._draw_effects()

        wall_label = "Wrap" if self.engine.wrap_walls else "Classic"
        if self.engine.status == GameStatus.MENU:
            self._draw_overlay(
                "NEON SERPENT",
                [
                    f"Difficulty: {self.engine.difficulty.value}  [1 Easy | 2 Normal | 3 Hard]",
                    f"Walls: {wall_label} [W]   |   Palette: {p.name} [C]",
                    "Press ENTER or SPACE to Start",
                    "Move: Arrows / WASD  |  P: Pause  |  M: Mute  |  +/-: Volume",
                    f"F11: Fullscreen  |  DEL: Reset Best  |  v{APP_VERSION} • {AUTHOR}",
                ],
                p.accent,
            )
        elif self.engine.status == GameStatus.PAUSED:
            self._draw_overlay(
                "PAUSED",
                [
                    f"Score: {self.engine.score}   |   Length: {len(self.engine.snake)}   |   {self.engine.ticks_per_second:.1f} TPS",
                    "Press P, SPACE, or ENTER to Resume",
                    "Press R to Restart  |  ESC for Main Menu",
                ],
                p.secondary,
            )
        elif self.engine.status == GameStatus.GAME_OVER:
            is_victory = self.engine.game_over_reason == GameOverReason.BOARD_CLEARED
            heading = "BOARD CLEARED!" if is_victory else "GAME OVER"
            badge = "  ★ NEW HIGH SCORE!" if self.engine.beat_high_score_this_run else ""
            self._draw_overlay(
                heading,
                [
                    self.engine.game_over_reason.value,
                    f"Final Score: {self.engine.score}   |   High Score: {self.engine.high_score}{badge}",
                    f"Max Length: {self.engine.max_length}   |   Foods: {self.engine.foods_eaten}   |   Speed: {self.engine.ticks_per_second:.1f} TPS",
                    "Press ENTER or R to Play Again  |  ESC for Main Menu",
                ],
                p.success if is_victory else p.error,
            )

    def _draw_hud(self) -> None:
        p = self.palette
        sw = self.screen.get_width()
        pygame.draw.rect(self.screen, p.hud, (0, 0, sw, self.HUD_HEIGHT))
        pygame.draw.line(self.screen, p.border, (0, self.HUD_HEIGHT - 1), (sw, self.HUD_HEIGHT - 1), 2)

        score_surf = self.font_heading.render(f"Score: {self.engine.score}", True, p.accent)
        best_surf = self.font_heading.render(f"Best: {self.engine.high_score}", True, p.secondary)
        score_x = 18
        best_x = score_x + score_surf.get_width() + 24
        self.screen.blit(score_surf, (score_x, 20))
        self.screen.blit(best_surf, (best_x, 20))

        vol_text = "Muted" if self.muted or self.volume == 0.0 else f"{int(self.volume * 100)}%"
        wall_tag = "Wrap" if self.engine.wrap_walls else "Solid"
        full_info = (
            f"{self.engine.difficulty.value} ({self.engine.ticks_per_second:.1f} TPS)  |  "
            f"{wall_tag}  |  {p.name} [C]  |  Vol: {vol_text} [M]"
        )
        compact_info = f"{self.engine.difficulty.value} {self.engine.ticks_per_second:.1f}TPS | {vol_text}"
        info_surf = self.font_small.render(full_info, True, p.muted)
        if best_x + best_surf.get_width() + 18 + info_surf.get_width() > sw - 16:
            info_surf = self.font_small.render(compact_info, True, p.muted)
        if best_x + best_surf.get_width() + 12 + info_surf.get_width() <= sw - 12:
            self.screen.blit(info_surf, (sw - info_surf.get_width() - 18, 25))

    def _draw_grid(self, cell: int, ox: int, oy: int) -> None:
        p = self.palette
        bw = cell * self.engine.grid_width
        bh = cell * self.engine.grid_height
        border_color = p.secondary if self.engine.wrap_walls else p.border
        pygame.draw.rect(self.screen, border_color, (ox - 2, oy - 2, bw + 4, bh + 4), width=2)
        for col in range(1, self.engine.grid_width):
            x = ox + col * cell
            pygame.draw.line(self.screen, p.grid, (x, oy), (x, oy + bh))
        for row in range(1, self.engine.grid_height):
            y = oy + row * cell
            pygame.draw.line(self.screen, p.grid, (ox, y), (ox + bw, y))

    def _draw_entities(self, cell: int, ox: int, oy: int) -> None:
        p = self.palette
        pulse = 0.5 + 0.5 * math.sin(self._anim_time * 5.0)

        # Distinct diamond-shaped food with pulsing inner highlight (shape + color accessibility)
        if self.engine.food:
            fx, fy = self.engine.food
            cx = ox + fx * cell + cell // 2
            cy = oy + fy * cell + cell // 2
            r = max(4, int(cell // 2 - 3 + pulse * 1.5))
            diamond = [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)]
            pygame.draw.polygon(self.screen, p.food, diamond)
            pygame.draw.circle(self.screen, p.food_highlight, (cx, cy), max(2, r // 3))

        # Timed bonus orb with remaining-time ring
        if self.engine.bonus_food:
            bx, by = self.engine.bonus_food
            cx = ox + bx * cell + cell // 2
            cy = oy + by * cell + cell // 2
            r = max(5, int(cell // 2 - 2 + pulse * 1.8))
            pygame.draw.circle(self.screen, p.accent, (cx, cy), r)
            pygame.draw.circle(self.screen, p.food_highlight, (cx, cy), max(2, r // 2))
            ratio = max(0.0, self.engine.bonus_ticks_remaining / BONUS_FOOD_DURATION_TICKS)
            arc_rect = pygame.Rect(cx - r - 3, cy - r - 3, (r + 3) * 2, (r + 3) * 2)
            pygame.draw.arc(self.screen, p.secondary, arc_rect, math.pi / 2, math.pi / 2 + 2 * math.pi * ratio, 2)

        snake_len = max(1, len(self.engine.snake) - 1)
        for idx, (sx, sy) in enumerate(self.engine.snake):
            rect = pygame.Rect(ox + sx * cell + 2, oy + sy * cell + 2, cell - 4, cell - 4)
            color = p.snake_head if idx == 0 else lerp_color(p.snake_head, p.snake_body, min(1.0, idx / snake_len))
            pygame.draw.rect(self.screen, color, rect, border_radius=max(3, cell // 5))
            if idx == 0 and cell >= 16:
                # Directional eyes distinguish snake head without relying on color alone
                dx, dy = self.engine.direction.value
                ex = rect.centerx + dx * (cell // 5)
                ey = rect.centery + dy * (cell // 5)
                perp_x, perp_y = -dy * (cell // 5), dx * (cell // 5)
                pygame.draw.circle(self.screen, p.snake_eye, (int(ex + perp_x), int(ey + perp_y)), max(2, cell // 10))
                pygame.draw.circle(self.screen, p.snake_eye, (int(ex - perp_x), int(ey - perp_y)), max(2, cell // 10))

    def _draw_effects(self) -> None:
        for part in self._particles:
            radius = max(1, int(part.radius * (part.life / part.max_life)))
            pygame.draw.circle(self.screen, part.color, (int(part.x), int(part.y)), radius)
        for item in self._floating_texts:
            surf = self.font_small.render(item.text, True, item.color)
            self.screen.blit(surf, (int(item.x - surf.get_width() / 2), int(item.y)))

    def _draw_overlay(self, title: str, lines: list[str], title_color: RGB) -> None:
        p = self.palette
        sw, sh = self.screen.get_size()
        size = (sw, max(1, sh - self.HUD_HEIGHT))
        if self._overlay_surface is None or self._overlay_size != size:
            self._overlay_surface = pygame.Surface(size, pygame.SRCALPHA)
            self._overlay_surface.fill((*p.bg, 214))
            self._overlay_size = size
        self.screen.blit(self._overlay_surface, (0, self.HUD_HEIGHT))

        line_surfs = [
            (self.font_body if idx < 2 else self.font_small).render(
                line, True, p.text if idx == 0 else p.muted
            )
            for idx, line in enumerate(lines)
        ]
        t_surf = self.font_title.render(title, True, title_color)
        content_w = max([t_surf.get_width(), *(s.get_width() for s in line_surfs)])
        card_w = min(sw - 32, max(360, content_w + 56))
        card_h = 84 + len(lines) * 28 + 20
        card_x = (sw - card_w) // 2
        card_y = self.HUD_HEIGHT + (size[1] - card_h) // 2

        card_rect = pygame.Rect(card_x, card_y, card_w, card_h)
        pygame.draw.rect(self.screen, p.hud, card_rect, border_radius=12)
        pygame.draw.rect(self.screen, p.border, card_rect, width=2, border_radius=12)
        pygame.draw.rect(self.screen, title_color, (card_x + 16, card_y + 10, card_w - 32, 3), border_radius=2)

        self.screen.blit(t_surf, ((sw - t_surf.get_width()) // 2, card_y + 24))
        for idx, l_surf in enumerate(line_surfs):
            self.screen.blit(l_surf, ((sw - l_surf.get_width()) // 2, card_y + 76 + idx * 28))
