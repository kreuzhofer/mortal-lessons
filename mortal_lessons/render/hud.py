"""HUD rendering: fonts, text helpers, and panel/overlay drawing."""

from __future__ import annotations

import pygame


class FTFontWrapper:
    """Wraps a pygame.freetype.Font to match the pygame.font.Font API."""

    def __init__(self, ft_font) -> None:
        self._f = ft_font

    def render(self, text, antialias, color):
        surf, _ = self._f.render(text, fgcolor=color)
        return surf

    def size(self, text):
        return self._f.get_rect(text).size


def make_font(name: str, size: int, bold: bool = False):
    """Create a font, trying pygame.font first, then pygame.freetype."""
    try:
        f = pygame.font.SysFont(name, size, bold=bold)
        f.render("test", True, (0, 0, 0))
        return f
    except Exception as font_err:
        try:
            import pygame.freetype as ft
        except ImportError:
            raise RuntimeError(
                "No font backend available: both pygame.font and pygame.freetype failed"
            ) from font_err
        return FTFontWrapper(ft.SysFont(name, size, bold=bold))


def wrap_text(text: str, font, max_width: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if font.size(trial)[0] <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


def make_fonts() -> dict:
    """Create the standard font set used throughout the game."""
    return {
        "title": make_font("Arial,DejaVu Sans", 40, bold=True),
        "h": make_font("Arial,DejaVu Sans", 22, bold=True),
        "body": make_font("Arial,DejaVu Sans", 17),
        "small": make_font("Arial,DejaVu Sans", 14),
        "lesson": make_font("Arial,DejaVu Sans", 20, bold=True),
        "big": make_font("Arial,DejaVu Sans", 30, bold=True),
    }
