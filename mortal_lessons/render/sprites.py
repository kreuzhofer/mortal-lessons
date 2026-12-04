"""Animated procedural draw functions for game entities."""

from __future__ import annotations

import math

import pygame

from mortal_lessons.core import PLAYER_H, PLAYER_W, TILE, Blade, Laser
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



def laser_ripple_alpha(time: float, index: int) -> int:
    """Return the brightness of one phased energy ripple along a beam."""
    return int(70 + 185 * (0.5 + 0.5 * math.sin(time * 16 - index * 0.9)))


def draw_laser_beam(
    screen: pygame.Surface, rect: pygame.Rect, direction: str, time: float
) -> None:
    """Draw an energized beam using alpha composition."""
    horizontal = direction in ("left", "right")
    glyph = pygame.Surface(rect.size, pygame.SRCALPHA)
    # The full tile remains lethal, so keep its entire beam area visible.
    glyph.fill((*C.LASER_ON, 30))
    cross_center = rect.height / 2 if horizontal else rect.width / 2
    for offset in range(-10, 11):
        alpha = int(30 + 180 * (1 - abs(offset) / 10))
        position = cross_center + offset
        start = (0, position) if horizontal else (position, 0)
        end = (
            (rect.width - 1, position) if horizontal else (position, rect.height - 1)
        )
        pygame.draw.line(glyph, (*C.LASER_ON, alpha), start, end, 1)

    span = rect.width if horizontal else rect.height
    marks = max(1, span // 12)
    for index in range(marks):
        distance = (index + 0.5) * span / marks
        phase_index = marks - 1 - index if direction in ("up", "left") else index
        alpha = laser_ripple_alpha(time, phase_index)
        if horizontal:
            start = (distance, cross_center - 5)
            end = (distance, cross_center + 5)
        else:
            start = (cross_center - 5, distance)
            end = (cross_center + 5, distance)
        pygame.draw.line(glyph, (255, 220, 220, alpha), start, end, 2)

    core_color = (255, 240, 240)
    if horizontal:
        pygame.draw.line(
            glyph,
            core_color,
            (0, cross_center),
            (rect.width - 1, cross_center),
            2,
        )
    else:
        pygame.draw.line(
            glyph,
            core_color,
            (cross_center, 0),
            (cross_center, rect.height - 1),
            2,
        )
    screen.blit(glyph, rect.topleft)


def _draw_dashed_line(
    screen: pygame.Surface,
    color: tuple[int, int, int],
    start: tuple[float, float],
    end: tuple[float, float],
) -> None:
    dx, dy = end[0] - start[0], end[1] - start[1]
    distance = math.hypot(dx, dy)
    if distance == 0:
        return
    for step in range(0, int(distance), 10):
        dash_end = min(step + 4.0, distance)
        pygame.draw.line(
            screen,
            color,
            (start[0] + dx * step / distance, start[1] + dy * step / distance),
            (
                start[0] + dx * dash_end / distance,
                start[1] + dy * dash_end / distance,
            ),
            1,
        )


def _draw_dashed_rect(screen: pygame.Rect, rect: pygame.Rect) -> None:
    bounds = rect.inflate(-4, -4)
    top_left, top_right = bounds.topleft, bounds.topright
    bottom_left, bottom_right = bounds.bottomleft, bounds.bottomright
    for start, end in (
        (top_left, top_right),
        (bottom_left, bottom_right),
        (top_left, bottom_left),
        (top_right, bottom_right),
    ):
        _draw_dashed_line(screen, C.LASER_OFF, start, end)


def draw_laser_emitter(
    screen: pygame.Surface, ex: float, ey: float, time: float, active: bool
) -> None:
    """Draw the always-visible emitter and its soft pulsing glow ring."""
    pygame.draw.rect(screen, C.LASER_EMIT, (ex + 8, ey + 8, TILE - 16, TILE - 16))
    phase = 0.5 + 0.5 * math.sin(time * 8)
    glow = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    base_color = C.LASER_ON if active else C.LASER_OFF
    color = (*base_color, int(45 + 85 * phase))
    radius = 8 + int(3 * phase)
    pygame.draw.circle(glow, color, (TILE // 2, TILE // 2), radius, 1)
    screen.blit(glow, (int(ex), int(ey)))


def draw_laser(
    screen: pygame.Surface, laser: Laser, gx: float, gy: float, time: float
) -> None:
    """Draw a laser without disclosing an unrevealed hazard's beam."""
    ex, ey = gx + laser.cx * TILE, gy + laser.cy * TILE
    active = laser.is_on(time)
    draw_laser_emitter(screen, ex, ey, time, active and laser.revealed)
    if not laser.revealed or laser.length <= 0:
        return

    if laser.direction in ("right", "left"):
        start_x = ex + TILE if laser.direction == "right" else ex - laser.length * TILE
        bounds = pygame.Rect(start_x, ey, laser.length * TILE, TILE)
    else:
        start_y = ey + TILE if laser.direction == "down" else ey - laser.length * TILE
        bounds = pygame.Rect(ex, start_y, TILE, laser.length * TILE)
    if active:
        draw_laser_beam(screen, bounds, laser.direction, time)
    else:
        _draw_dashed_rect(screen, bounds)
