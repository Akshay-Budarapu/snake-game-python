"""Color palettes for Snake Game, including a Colorblind-Safe option."""

from __future__ import annotations

from dataclasses import dataclass

RGB = tuple[int, int, int]


def lerp_color(c1: RGB, c2: RGB, t: float) -> RGB:
    """Linearly interpolate between two RGB colors with t clamped to [0.0, 1.0]."""
    clamped = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * clamped),
        int(c1[1] + (c2[1] - c1[1]) * clamped),
        int(c1[2] + (c2[2] - c1[2]) * clamped),
    )


@dataclass(frozen=True)
class SnakePalette:
    """High-contrast arcade color tokens."""

    name: str
    bg: RGB
    hud: RGB
    grid: RGB
    border: RGB
    snake_head: RGB
    snake_body: RGB
    snake_eye: RGB
    food: RGB
    food_highlight: RGB
    accent: RGB
    secondary: RGB
    text: RGB
    muted: RGB
    error: RGB
    success: RGB


PALETTES: tuple[SnakePalette, ...] = (
    SnakePalette(
        name="Carbon & Copper",
        bg=(16, 18, 22),
        hud=(24, 28, 34),
        grid=(26, 31, 38),
        border=(47, 55, 68),
        snake_head=(88, 184, 138),
        snake_body=(62, 145, 106),
        snake_eye=(16, 18, 22),
        food=(197, 138, 98),
        food_highlight=(241, 214, 192),
        accent=(197, 138, 98),
        secondary=(139, 120, 214),
        text=(241, 241, 242),
        muted=(165, 171, 181),
        error=(223, 112, 112),
        success=(88, 184, 138),
    ),
    SnakePalette(
        name="Colorblind-Safe",
        bg=(14, 17, 23),
        hud=(22, 27, 36),
        grid=(28, 34, 46),
        border=(64, 76, 94),
        snake_head=(86, 180, 233),     # Sky Blue (Okabe-Ito)
        snake_body=(0, 114, 178),      # Deep Blue (Okabe-Ito)
        snake_eye=(14, 17, 23),
        food=(230, 159, 0),            # High-contrast Amber/Orange
        food_highlight=(255, 242, 194),
        accent=(230, 159, 0),
        secondary=(204, 121, 167),     # Reddish Purple
        text=(245, 247, 250),
        muted=(175, 184, 198),
        error=(213, 94, 0),            # Vermilion
        success=(86, 180, 233),
    ),
    SnakePalette(
        name="Midnight Synth",
        bg=(11, 13, 24),
        hud=(18, 22, 38),
        grid=(24, 30, 52),
        border=(56, 68, 108),
        snake_head=(72, 235, 200),
        snake_body=(38, 166, 184),
        snake_eye=(11, 13, 24),
        food=(255, 107, 157),
        food_highlight=(255, 224, 236),
        accent=(255, 196, 86),
        secondary=(164, 130, 255),
        text=(244, 246, 255),
        muted=(164, 174, 202),
        error=(255, 92, 118),
        success=(72, 235, 200),
    ),
)
