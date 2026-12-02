"""Title screen scene."""

from __future__ import annotations

import pygame

from mortal_lessons.render.hud import make_fonts
from mortal_lessons.render.palette import C
from mortal_lessons.scenes.base import Scene, SceneManager


class TitleScene(Scene):
    def __init__(self, manager: SceneManager) -> None:
        self.manager = manager
        self.fonts = make_fonts()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.running = False
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_UP, pygame.K_w):
                from mortal_lessons.scenes.play import PlayScene

                self.manager.replace(PlayScene(self.manager))

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill(C.BG)
        w, h = screen.get_size()
        t = self.fonts["title"].render("MORTAL LESSONS", True, C.TEXT)
        screen.blit(t, t.get_rect(center=(w // 2, 140)))
        sub = self.fonts["h"].render("Every death teaches you something new.", True, C.ACCENT)
        screen.blit(sub, sub.get_rect(center=(w // 2, 190)))
        lines = [
            "You enter rooms you do not understand.",
            "Each time you die, one new lesson is revealed —",
            "a hidden trap's place, a laser's rhythm, a blade's patrol.",
            "Master a room by learning all its secrets, then cross it clean.",
            "",
            "Move: Arrows / A D     Jump: Space / Up / W",
            "Reset room: R     Skip (after all lessons): N     Pause: P     Quit: Esc",
            "",
            "Press SPACE to begin.",
        ]
        y = 250
        for i, line in enumerate(lines):
            f = self.fonts["big"] if i == len(lines) - 1 else self.fonts["body"]
            color = C.ACCENT if i == len(lines) - 1 else C.DIM
            r = f.render(line, True, color)
            screen.blit(r, r.get_rect(center=(w // 2, y)))
            y += 30 if i != len(lines) - 1 else 40
