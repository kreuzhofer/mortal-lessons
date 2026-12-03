"""Animated procedural draw functions for game entities."""

from __future__ import annotations

import math

import pygame

from mortal_lessons.core import PLAYER_H, PLAYER_W, TILE, Blade
from mortal_lessons.render.effects import EffectsManager
from mortal_lessons.render.palette import C

# --- motion trail ---
TRAIL_POSITIONS = 3
TRAIL_ALPHA_STEPS = [60, 35, 15]

BLADE_TRAIL = ((0.12, 25), (0.08, 45), (0.04, 70))
BLADE_RADIUS = 14
BLADE_SPIN_RATE = 10


def blade_trail_samples(blade: Blade, time: float) -> list[tuple[float, float, float, int]]:
    """Return blade centers and rotations at increasingly recent moments."""
    samples = []
    for lag, alpha in BLADE_TRAIL:
        sample_time = max(0.0, time - lag)
        x, y = blade.pos(sample_time)
        samples.append(
            (x + TILE / 2, y + TILE / 2, sample_time * BLADE_SPIN_RATE, alpha)
        )
    return samples


def draw_blade_sprite(
    screen: pygame.Surface, cx: float, cy: float, angle: float, alpha: int = 255
) -> None:
    """Draw one spinning blade with a dark-center, bright-rim metallic hub."""
    pad = 2
    center = BLADE_RADIUS + pad
    glyph = pygame.Surface((center * 2, center * 2), pygame.SRCALPHA)
    color = (*C.BLADE, alpha)
    local_center = (center, center)
    pygame.draw.circle(glyph, color, local_center, BLADE_RADIUS, 3)
    for index in range(4):
        spoke_angle = angle + index * math.pi / 2
        dx = math.cos(spoke_angle) * BLADE_RADIUS
        dy = math.sin(spoke_angle) * BLADE_RADIUS
        pygame.draw.line(
            glyph,
            color,
            (center + dx, center + dy),
            (center - dx, center - dy),
            3,
        )
    for radius in range(6, 0, -1):
        fraction = (radius - 1) / 5
        hub_color = tuple(
            int(30 + (C.BLADE_HUB[channel] - 30) * fraction)
            for channel in range(3)
        )
        pygame.draw.circle(glyph, (*hub_color, alpha), local_center, radius)
    screen.blit(glyph, (int(cx - center), int(cy - center)))


def draw_blade_path(
    screen: pygame.Surface, blade: Blade, gx: float, gy: float
) -> None:
    """Draw the blade's patrol path as a quiet background guide."""
    start_x = gx + blade.cx0 * TILE + TILE / 2
    start_y = gy + blade.cy0 * TILE + TILE / 2
    end_x = start_x + (blade.span * TILE if blade.axis == "x" else 0)
    end_y = start_y + (blade.span * TILE if blade.axis == "y" else 0)
    pygame.draw.line(screen, C.BLADE_HUB, (start_x, start_y), (end_x, end_y), 1)


def draw_blade(
    screen: pygame.Surface,
    blade: Blade,
    gx: float,
    gy: float,
    time: float,
    show_path: bool = False,
) -> None:
    """Draw a blade's optional patrol path, motion blur, and current frame."""
    if show_path:
        draw_blade_path(screen, blade, gx, gy)
    for x, y, angle, alpha in blade_trail_samples(blade, time):
        draw_blade_sprite(screen, gx + x, gy + y, angle, alpha)
    x, y = blade.pos(time)
    draw_blade_sprite(
        screen,
        gx + x + TILE / 2,
        gy + y + TILE / 2,
        time * BLADE_SPIN_RATE,
    )


def draw_player(
    screen: pygame.Surface,
    x: float,
    y: float,
    facing: int,
    vy: float,
    on_ground: bool,
    time: float,
    effects: EffectsManager,
    trail_positions: list[tuple[float, float]],
) -> None:
    """Draw the player with squash/stretch, eye tracking, idle bob, and motion trail."""

    # Idle bob
    bob = 0.0
    if on_ground and abs(vy) < 1:
        bob = math.sin(time * 3) * 0.5

    # Squash/stretch from effects
    w, h = PLAYER_W * effects.squash_w, PLAYER_H * effects.squash_h

    # Center the squashed rect on the original position
    draw_x = x + (PLAYER_W - w) / 2
    draw_y = y + (PLAYER_H - h) + bob

    # Motion trail (ghost rects)
    for i, (tx, ty) in enumerate(trail_positions[-TRAIL_POSITIONS:]):
        alpha = TRAIL_ALPHA_STEPS[i] if i < len(TRAIL_ALPHA_STEPS) else 10
        tw, th = PLAYER_W * effects.squash_w, PLAYER_H * effects.squash_h
        tx_draw = tx + (PLAYER_W - tw) / 2
        ty_draw = ty + (PLAYER_H - th)
        ghost = pygame.Surface((int(tw) + 2, int(th) + 2), pygame.SRCALPHA)
        r, g, b = C.PLAYER
        pygame.draw.rect(ghost, (r, g, b, alpha), (0, 0, int(tw), int(th)), border_radius=6)
        screen.blit(ghost, (int(tx_draw), int(ty_draw)))

    # Main body
    body_rect = pygame.Rect(int(draw_x), int(draw_y), int(w), int(h))
    pygame.draw.rect(screen, C.PLAYER, body_rect, border_radius=6)
    pygame.draw.rect(screen, C.PLAYER_DARK, body_rect, 2, border_radius=6)

    # Eyes — smooth tracking toward direction of travel
    eye_target_x = 1.0 if facing > 0 else -1.0
    eye_offset = eye_target_x * 4  # how far eyes look toward travel direction
    eye_y = draw_y + h * 0.3
    eye_left_x = draw_x + w * 0.3 + eye_offset
    eye_right_x = draw_x + w * 0.65 + eye_offset
    pygame.draw.circle(screen, (20, 20, 30), (int(eye_left_x + 3), int(eye_y)), 2)
    pygame.draw.circle(screen, (20, 20, 30), (int(eye_right_x + 3), int(eye_y)), 2)
