"""Tests for procedural blade and laser rendering."""

import math

import pygame
import pytest

from mortal_lessons.core import TILE, Blade, Laser
from mortal_lessons.render import sprites
from mortal_lessons.render.palette import C


def make_surface(width: int = 100, height: int = 100) -> pygame.Surface:
    surface = pygame.Surface((width, height))
    surface.fill((0, 0, 0))
    return surface


def test_blade_trail_uses_past_angles_and_increasing_alpha():
    blade = Blade(id="b", axis="x", cx0=2, cy0=4, span=3, period=2.0)
    samples = sprites.blade_trail_samples(blade, 1.04)
    assert [sample[2] for sample in samples] == pytest.approx([9.2, 9.6, 10.0])
    assert [sample[3] for sample in samples] == [25, 45, 70]
    assert samples[0][0] < samples[1][0] < samples[2][0]


@pytest.mark.parametrize("period", [0.0, -1.0])
def test_stationary_blade_has_stationary_trail(period):
    blade = Blade(id="b", axis="x", cx0=2, cy0=4, span=3, period=period)
    samples = sprites.blade_trail_samples(blade, 0.5)
    expected_center = (2 * TILE + TILE / 2, 4 * TILE + TILE / 2)
    assert all(sample[:2] == expected_center for sample in samples)


def test_blade_hub_has_bright_outer_rim():
    surface = make_surface()
    sprites.draw_blade_sprite(surface, 50, 50, 0)
    assert surface.get_at((50, 50)).r < surface.get_at((52, 50)).r


def test_blade_path_is_opt_in():
    blade = Blade(id="b", axis="x", cx0=1, cy0=1, span=2, period=2.0)
    surface = make_surface(5 * TILE, 4 * TILE)
    point = (3 * TILE + TILE // 2, TILE + TILE // 2)

    sprites.draw_blade(screen=surface, blade=blade, gx=0, gy=0, time=0.0, show_path=False)
    assert surface.get_at(point) == (0, 0, 0, 255)

    surface.fill((0, 0, 0))
    sprites.draw_blade(screen=surface, blade=blade, gx=0, gy=0, time=0.0, show_path=True)
    assert surface.get_at(point)[:3] == C.BLADE_HUB



def test_laser_ripple_alpha_follows_energy_phase():
    assert sprites.laser_ripple_alpha(0.0, 0) == 162
    assert sprites.laser_ripple_alpha(math.pi / 32, 0) == 255


def test_active_laser_has_white_core_and_dim_edges():
    surface = make_surface(TILE, 4 * TILE)
    sprites.draw_laser_beam(surface, pygame.Rect(0, 0, TILE, 3 * TILE), "down", 0.0)
    center = surface.get_at((18, 72))
    edge = surface.get_at((28, 72))
    assert center.r > edge.r + 80
    assert center.b > edge.b + 80


def test_hidden_laser_does_not_draw_active_beam():
    surface = make_surface(TILE, 4 * TILE)
    laser = Laser(
        id="l1", cx=0, cy=0, direction="down", length=2, period=1.0, revealed=False
    )
    beam_point = (18, 2 * TILE)
    sprites.draw_laser(surface, laser, 0, 0, 0.0)
    assert surface.get_at((8, 8))[:3] == C.LASER_EMIT
    assert surface.get_at(beam_point) == (0, 0, 0, 255)

    # Positive control with the same geometry proves the sampled point is in the beam.
    laser.revealed = True
    surface.fill((0, 0, 0))
    sprites.draw_laser(surface, laser, 0, 0, 0.0)
    visible_beam = surface.get_at(beam_point)
    assert visible_beam.r > 240
    assert visible_beam.b > 200


def test_inactive_laser_uses_dim_dashes():
    surface = make_surface(TILE, 4 * TILE)
    laser = Laser(
        id="l1", cx=0, cy=0, direction="down", length=2, period=1.0,
        duty=0.1, revealed=True,
    )
    sprites.draw_laser(surface, laser, 0, 0, 0.5)
    assert surface.get_at((2, TILE + 2))[:3] == C.LASER_OFF
    assert surface.get_at((18, 2 * TILE)) == (0, 0, 0, 255)


def test_upward_laser_draws_before_emitter():
    surface = make_surface(4 * TILE, 5 * TILE)
    laser = Laser(
        id="l1", cx=1, cy=3, direction="up", length=2, period=1.0, revealed=True
    )
    sprites.draw_laser(surface, laser, 0, 0, 0.0)
    center = surface.get_at((3 * TILE // 2, 2 * TILE))
    assert center.r > 240
    assert center.b > 200
    assert surface.get_at((3 * TILE // 2, 3 * TILE)) == (0, 0, 0, 255)
