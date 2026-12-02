"""Scene base class and SceneManager for Mortal Lessons."""

from __future__ import annotations

from abc import ABC, abstractmethod

import pygame


class Scene(ABC):
    transparent: bool = False  # if True, scene below is also drawn

    def enter(self) -> None:  # noqa: B027
        """Called when this scene becomes active."""

    def exit(self) -> None:  # noqa: B027
        """Called when this scene is removed."""

    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> None:
        """Process a pygame event."""

    @abstractmethod
    def update(self, dt: float) -> None:
        """Advance scene state by dt seconds."""

    @abstractmethod
    def draw(self, screen: pygame.Surface) -> None:
        """Draw this scene onto the screen."""


class SceneManager:
    def __init__(self, screen: pygame.Surface, headless: bool = False) -> None:
        self.screen = screen
        self.headless = headless
        self.frames = 0
        self.running = True
        self._stack: list[Scene] = []

    def push(self, scene: Scene) -> None:
        self._stack.append(scene)
        scene.enter()

    def pop(self) -> None:
        if self._stack:
            old = self._stack.pop()
            old.exit()

    def replace(self, scene: Scene) -> None:
        self.pop()
        self.push(scene)

    @property
    def top(self) -> Scene | None:
        return self._stack[-1] if self._stack else None

    def handle_events(self) -> None:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
            elif self.top is not None:
                self.top.handle_event(e)

    def update(self, dt: float) -> None:
        if self.top is not None:
            self.top.update(dt)

    def draw(self) -> None:
        self.screen.fill((0, 0, 0))
        # Find the lowest opaque scene.
        start = len(self._stack) - 1
        while start > 0 and self._stack[start].transparent:
            start -= 1
        for scene in self._stack[start:]:
            scene.draw(self.screen)
        pygame.display.flip()

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            dt = min(clock.tick(60) / 1000.0, 1 / 30)
            self.handle_events()
            self.update(dt)
            self.draw()
            self.frames += 1
            if self.headless and self.frames > 120:
                self.running = False
