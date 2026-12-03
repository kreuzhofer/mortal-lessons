"""Tests for procedural blade and laser rendering."""

import pygame
import pytest

from mortal_lessons.core import TILE, Blade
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
