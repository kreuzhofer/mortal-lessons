"""EffectsManager: particles, screen shake, flash, freeze-frame, squash/stretch."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import pygame

# --- tuning constants ---
SHAKE_DECAY = 5.0
FREEZE_ON_DEATH = 0.12  # seconds
FLASH_DURATION_DEATH = 0.4
FLASH_MAX_ALPHA_DEATH = 140
PARTICLE_COUNT_DEATH = 14
PARTICLE_COUNT_JUMP = 3
PARTICLE_COUNT_LAND = 5
PARTICLE_GRAVITY = 800.0
PARTICLE_SPEED_DEATH = 300.0
PARTICLE_SPEED_DUST = 60.0
PARTICLE_LIFE_DEATH = 0.6
PARTICLE_LIFE_DUST = 0.35
SQUASH_SPEED_STRETCH = 0.08  # how fast squash/stretch approaches target


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: tuple[int, int, int]
    size: float
    gravity: float = 0.0

    @property
    def alpha(self) -> int:
        return max(0, int(255 * (self.life / self.max_life)))

    def update(self, dt: float) -> None:
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt


@dataclass
class EffectsManager:
    particles: list[Particle] = field(default_factory=list)
    shake_intensity: float = 0.0
    freeze_remaining: float = 0.0
    flash_color: tuple[int, int, int] = (0, 0, 0)
    flash_timer: float = 0.0
    flash_max: float = 0.0
    # Squash/stretch state
    squash_w: float = 1.0
    squash_h: float = 1.0

    def update(self, dt: float) -> None:
        # Shake decays exponentially
        self.shake_intensity = max(
            0.0, self.shake_intensity - SHAKE_DECAY * self.shake_intensity * dt
        )
        if self.shake_intensity < 0.01:
            self.shake_intensity = 0.0
        # Freeze counts down
        if self.freeze_remaining > 0:
            self.freeze_remaining = max(0.0, self.freeze_remaining - dt)
        # Flash
        if self.flash_timer > 0:
            self.flash_timer = max(0.0, self.flash_timer - dt)
        # Particles
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]
        # Squash/stretch spring back
        self.squash_w += (1.0 - self.squash_w) * min(1.0, SQUASH_SPEED_STRETCH * 60 * dt)
        self.squash_h += (1.0 - self.squash_h) * min(1.0, SQUASH_SPEED_STRETCH * 60 * dt)

    def shake_offset(self) -> tuple[int, int]:
        if self.shake_intensity <= 0:
            return (0, 0)
        import random

        mag = self.shake_intensity * 8
        return (int(random.uniform(-mag, mag)), int(random.uniform(-mag, mag)))

    def add_shake(self, intensity: float) -> None:
        self.shake_intensity = min(1.0, self.shake_intensity + intensity)

    def trigger_freeze(self, duration: float) -> None:
        self.freeze_remaining = max(self.freeze_remaining, duration)

    def trigger_flash(self, color: tuple[int, int, int], duration: float) -> None:
        self.flash_color = color
        self.flash_timer = duration
        self.flash_max = duration

    def flash_overlay(self, screen_size: tuple[int, int]) -> pygame.Surface | None:
        if self.flash_timer <= 0 or self.flash_max <= 0:
            return None
        # Ease-out quadratic
        t = self.flash_timer / self.flash_max
        alpha = int(FLASH_MAX_ALPHA_DEATH * (t * t))
        if alpha <= 0:
            return None
        s = pygame.Surface(screen_size, pygame.SRCALPHA)
        r, g, b = self.flash_color
        s.fill((r, g, b, alpha))
        return s

    def spawn_death(self, x: float, y: float, color: tuple[int, int, int]) -> None:
        import random

        for _ in range(PARTICLE_COUNT_DEATH):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(PARTICLE_SPEED_DEATH * 0.4, PARTICLE_SPEED_DEATH)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed - 100  # bias upward
            life = random.uniform(PARTICLE_LIFE_DEATH * 0.5, PARTICLE_LIFE_DEATH)
            self.particles.append(
                Particle(
                    x, y, vx, vy, life, PARTICLE_LIFE_DEATH, color,
                    random.uniform(2, 5), PARTICLE_GRAVITY,
                )
            )

    def spawn_jump_dust(self, x: float, y: float) -> None:
        import random

        for _ in range(PARTICLE_COUNT_JUMP):
            vx = random.uniform(-PARTICLE_SPEED_DUST, PARTICLE_SPEED_DUST)
            vy = random.uniform(-20, 0)
            life = random.uniform(0.15, PARTICLE_LIFE_DUST)
            self.particles.append(
                Particle(
                    x, y, vx, vy, life, PARTICLE_LIFE_DUST,
                    (150, 155, 170), random.uniform(1, 3),
                )
            )

    def spawn_land_dust(self, x: float, y: float) -> None:
        import random

        for _ in range(PARTICLE_COUNT_LAND):
            vx = random.uniform(-PARTICLE_SPEED_DUST * 1.5, PARTICLE_SPEED_DUST * 1.5)
            vy = random.uniform(-30, -5)
            life = random.uniform(0.15, PARTICLE_LIFE_DUST)
            self.particles.append(
                Particle(
                    x, y, vx, vy, life, PARTICLE_LIFE_DUST,
                    (150, 155, 170), random.uniform(1, 4),
                )
            )

    def set_squash(self, w: float, h: float) -> None:
        self.squash_w = w
        self.squash_h = h

    def draw_particles(self, screen: pygame.Surface, ox: int = 0, oy: int = 0) -> None:
        for p in self.particles:
            a = p.alpha
            if a <= 0:
                continue
            r, g, b = p.color
            s = int(p.size)
            if s <= 0:
                s = 1
            surf = pygame.Surface((s * 2, s * 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (r, g, b, a), (s, s), s)
            screen.blit(surf, (int(p.x - s + ox), int(p.y - s + oy)))
