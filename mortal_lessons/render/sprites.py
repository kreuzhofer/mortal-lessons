"""Animated procedural draw functions for game entities."""

from __future__ import annotations

import math

import pygame

from mortal_lessons.core import PLAYER_H, PLAYER_W
from mortal_lessons.render.effects import EffectsManager
from mortal_lessons.render.palette import C

# --- motion trail ---
TRAIL_POSITIONS = 3
TRAIL_ALPHA_STEPS = [60, 35, 15]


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
