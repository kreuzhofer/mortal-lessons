"""Entry point for Mortal Lessons.

This module is intentionally thin: it creates the display, pushes the
initial scene, and runs the scene manager loop. All game rules live in
core.py; all rendering lives in render/ and scenes/.
"""

from __future__ import annotations

import os

import pygame

from mortal_lessons.scenes.base import SceneManager
from mortal_lessons.scenes.play import WIN_H, WIN_W
from mortal_lessons.scenes.title import TitleScene


def main() -> None:
    pygame.init()
    headless = bool(os.environ.get("MORTAL_HEADLESS")) or os.environ.get("SDL_VIDEODRIVER") == "dummy"
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("Mortal Lessons — die, learn, repeat")
    manager = SceneManager(screen, headless=headless)
    manager.push(TitleScene(manager))
    manager.run()
    pygame.quit()


if __name__ == "__main__":
    main()
