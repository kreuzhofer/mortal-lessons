"""Overlay scenes: DeathScene, WinScene, PauseScene, CompleteScene."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from mortal_lessons.render.hud import make_fonts, wrap_text
from mortal_lessons.render.palette import C
from mortal_lessons.scenes.base import Scene, SceneManager

if TYPE_CHECKING:
    from mortal_lessons.scenes.play import PlayScene


def _center_box(screen: pygame.Surface, w: int, h: int) -> pygame.Rect:
    sw, sh = screen.get_size()
    return pygame.Rect((sw - w) // 2, (sh - h) // 2, w, h)


class DeathScene(Scene):
    transparent = True

    def __init__(self, manager: SceneManager, play_scene: PlayScene) -> None:
        self.manager = manager
        self.play_scene = play_scene
        self.fonts = play_scene.fonts
        self.timer = 0.0

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.running = False
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self.manager.pop()
                self.play_scene.engine.resume()

    def update(self, dt: float) -> None:
        self.timer += dt
        # Allow the effects to continue running beneath us
        self.play_scene.effects.update(dt)

    def draw(self, screen: pygame.Surface) -> None:
        eng = self.play_scene.engine
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        screen.blit(veil, (0, 0))
        box = _center_box(screen, 620, 220)
        pygame.draw.rect(screen, C.PANEL, box, border_radius=10)
        pygame.draw.rect(screen, C.DANGER, box, 3, border_radius=10)
        head = self.fonts["h"].render(
            "LESSON LEARNED" if eng.last_lesson is not None else "NO NEW LESSON",
            True,
            C.DANGER,
        )
        screen.blit(head, head.get_rect(center=(box.centerx, box.top + 34)))
        if eng.last_lesson is not None:
            text = eng.last_lesson.text
        else:
            text = "You already know every lesson this room can teach. Now trust what you know."
        y = box.top + 70
        for ln in wrap_text(text, self.fonts["lesson"], box.w - 40)[:4]:
            r = self.fonts["lesson"].render(ln, True, C.TEXT)
            screen.blit(r, r.get_rect(center=(box.centerx, y)))
            y += 30
        hint = self.fonts["body"].render("Press SPACE to rise again", True, C.DIM)
        screen.blit(hint, hint.get_rect(center=(box.centerx, box.bottom - 26)))


class WinScene(Scene):
    transparent = True

    def __init__(self, manager: SceneManager, play_scene: PlayScene) -> None:
        self.manager = manager
        self.play_scene = play_scene
        self.fonts = play_scene.fonts

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.running = False
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self.manager.pop()
                self.play_scene.advance_room()

    def update(self, dt: float) -> None:
        self.play_scene.effects.update(dt)

    def draw(self, screen: pygame.Surface) -> None:
        eng = self.play_scene.engine
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        screen.blit(veil, (0, 0))
        box = _center_box(screen, 560, 220)
        pygame.draw.rect(screen, C.PANEL, box, border_radius=10)
        pygame.draw.rect(screen, C.GOOD, box, 3, border_radius=10)
        head = self.fonts["big"].render("ROOM CLEARED", True, C.GOOD)
        screen.blit(head, head.get_rect(center=(box.centerx, box.top + 50)))
        line = self.fonts["h"].render(
            f"Crossed with {eng.deaths} death{'s' if eng.deaths != 1 else ''}.",
            True,
            C.TEXT,
        )
        screen.blit(line, line.get_rect(center=(box.centerx, box.top + 105)))
        hint = self.fonts["body"].render("Press SPACE for the next room", True, C.DIM)
        screen.blit(hint, hint.get_rect(center=(box.centerx, box.bottom - 30)))


class PauseScene(Scene):
    transparent = True

    def __init__(self, manager: SceneManager) -> None:
        self.manager = manager
        self.fonts = make_fonts()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.running = False
            elif event.key in (pygame.K_p, pygame.K_SPACE, pygame.K_RETURN):
                self.manager.pop()

    def update(self, dt: float) -> None:
        pass  # Paused — nothing updates

    def draw(self, screen: pygame.Surface) -> None:
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        screen.blit(veil, (0, 0))
        sw, sh = screen.get_size()
        head = self.fonts["big"].render("PAUSED", True, C.TEXT)
        screen.blit(head, head.get_rect(center=(sw // 2, sh // 2)))
        hint = self.fonts["body"].render("Press P to resume", True, C.DIM)
        screen.blit(hint, hint.get_rect(center=(sw // 2, sh // 2 + 40)))


class CompleteScene(Scene):
    def __init__(self, manager: SceneManager) -> None:
        self.manager = manager
        self.fonts = make_fonts()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.running = False
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                from mortal_lessons.scenes.title import TitleScene

                self.manager.replace(TitleScene(self.manager))

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill(C.BG)
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 180))
        screen.blit(veil, (0, 0))
        sw, sh = screen.get_size()
        head = self.fonts["title"].render("YOU HAVE MASTERED MORTAL LESSONS", True, C.GOOD)
        screen.blit(head, head.get_rect(center=(sw // 2, sh // 2 - 30)))
        sub = self.fonts["h"].render(
            "Every failure was a teacher. Press SPACE to return.", True, C.DIM
        )
        screen.blit(sub, sub.get_rect(center=(sw // 2, sh // 2 + 30)))
