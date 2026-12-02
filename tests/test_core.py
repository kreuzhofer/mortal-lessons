"""Tests for the pure game logic in mortal_lessons.core (no Pygame required)."""

import pytest

from mortal_lessons.core import (
    TILE,
    Blade,
    Engine,
    HiddenSpike,
    Laser,
    Lesson,
    Level,
    Rect,
    Status,
)

BASIC = [
    "##########",
    "#........#",
    "#........#",
    "#........#",
    "#S......G#",
    "##########",
]


def make_level(grid=BASIC, hazards=None, lessons=None):
    return Level(name="t", grid=grid, hazards=hazards or [], lessons=lessons or [])


# --- geometry ----------------------------------------------------------------


def test_rect_intersection():
    a = Rect(0, 0, 10, 10)
    assert a.intersects(Rect(5, 5, 10, 10))
    assert not a.intersects(Rect(20, 20, 5, 5))
    assert a.intersects(Rect(0, 0, 1, 1))


# --- level parsing -----------------------------------------------------------


def test_level_finds_start_and_goal():
    lvl = make_level()
    assert lvl.start == (1, 4)
    assert lvl.goal == (8, 4)
    assert len(lvl.grid) == 6
    assert all(len(row) == 10 for row in lvl.grid)


def test_engine_initial_state():
    eng = Engine.for_level(make_level())
    assert eng.status is Status.PLAYING
    assert eng.deaths == 0
    assert eng.lessons_revealed == 0
    # player is placed with feet on the floor tile below the start cell
    sx, sy = eng.level.start
    assert eng.player.x == sx * TILE
    assert eng.player.y + eng.player.h == (sy + 1) * TILE


# --- lesson progression (the heart of the theme) -----------------------------


def test_death_reveals_one_new_lesson_in_order():
    spike = HiddenSpike(id="hs1", cx=5, cy=4)
    lessons = [
        Lesson(id="l1", text="first lesson", reveals=[("hazard", "hs1")]),
        Lesson(id="l2", text="second lesson", reveals=[]),
        Lesson(id="l3", text="third lesson", reveals=[]),
    ]
    eng = Engine.for_level(make_level(lessons=lessons, hazards=[spike]))

    first = eng.die("hazard")
    assert first is not None and first.id == "l1"
    assert eng.deaths == 1
    assert eng.lessons_revealed == 1
    assert spike.revealed is True
    assert "hs1" in eng.revealed_hazards
    assert eng.lesson_texts() == ["first lesson"]

    second = eng.die("hazard")
    assert second.id == "l2"
    assert eng.lessons_revealed == 2
    assert eng.lesson_texts() == ["first lesson", "second lesson"]

    third = eng.die("hazard")
    assert third.id == "l3"
    assert eng.all_lessons_revealed() is True


def test_death_after_all_lessons_returns_none_and_caps():
    eng = Engine.for_level(make_level(lessons=[Lesson("l1", "only", [])]))
    eng.die("hazard")
    assert eng.die("hazard") is None
    assert eng.lessons_revealed == 1


def test_death_sets_status_dead_and_resets_player_to_start():
    eng = Engine.for_level(make_level(lessons=[Lesson("l1", "x", [])]))
    eng.player.x = 999
    eng.die("hazard")
    assert eng.status is Status.DEAD
    sx, _ = eng.level.start
    assert eng.player.x == sx * TILE
    eng.resume()
    assert eng.status is Status.PLAYING


# --- hazards kill (even when hidden) -----------------------------------------


def test_visible_spike_kills_player():
    grid = [
        "##########",
        "#........#",
        "#........#",
        "#........#",
        "#S.^...G.#",
        "##########",
    ]
    eng = Engine.for_level(make_level(grid))
    # place the player squarely on top of the spike tile
    eng.player.x = 3 * TILE + 6
    eng.player.y = 4 * TILE + 6
    eng.player.vx = eng.player.vy = 0
    eng.step(0.001, 0, False)
    assert eng.status is Status.DEAD


def test_hidden_spike_kills_even_before_reveal():
    spike = HiddenSpike(id="hs1", cx=3, cy=4)
    eng = Engine.for_level(make_level(hazards=[spike]))
    assert spike.revealed is False
    eng.player.x = 3 * TILE + 6
    eng.player.y = 4 * TILE + 6
    eng.step(0.001, 0, False)
    assert eng.status is Status.DEAD


# --- laser timing ------------------------------------------------------------


def test_laser_on_off_cycle():
    laser = Laser(id="L1", cx=1, cy=1, direction="right", length=3, period=1.0, duty=0.5)
    assert laser.is_on(0.0) is True
    assert laser.is_on(0.4) is True
    assert laser.is_on(0.6) is False
    assert laser.is_on(1.0) is True  # wraps


def test_laser_rects_only_when_on_and_span_length():
    laser = Laser(id="L1", cx=1, cy=1, direction="right", length=3, period=1.0, duty=0.5)
    on = laser.rects(0.0)
    assert len(on) == 3
    assert on[0].x == 2 * TILE and on[0].y == 1 * TILE
    assert on[2].x == 4 * TILE
    assert laser.rects(0.6) == []


def test_laser_directions():
    up = Laser(id="u", cx=2, cy=5, direction="up", length=2, period=1.0, duty=1.0)
    rects = up.rects(0.0)
    assert len(rects) == 2
    assert rects[0].x == 2 * TILE and rects[0].y == 4 * TILE
    assert rects[1].y == 3 * TILE


# --- blade patrol ------------------------------------------------------------


@pytest.mark.parametrize("period", [0.0, -1.0])
@pytest.mark.parametrize("axis", ["x", "y"])
def test_blade_with_nonpositive_period_stays_at_origin(period, axis):
    blade = Blade(id="b", axis=axis, cx0=2, cy0=4, span=3, period=period, phase=0.75)
    assert blade.pos(0.5) == (2 * TILE, 4 * TILE)


def test_blade_oscillates_end_to_end():
    blade = Blade(id="b", axis="x", cx0=2, cy0=4, span=3, period=2.0)
    x0, _ = blade.pos(0.0)
    assert x0 == 2 * TILE
    xmid, _ = blade.pos(1.0)
    assert abs(xmid - 5 * TILE) < 1e-6
    xend, _ = blade.pos(2.0)
    assert abs(xend - 2 * TILE) < 1e-6


def test_blade_rect_moves_and_kills():
    blade = Blade(id="b", axis="x", cx0=1, cy0=4, span=4, period=2.0)
    eng = Engine.for_level(make_level(hazards=[blade]))
    # mid-cycle the blade is at cx0 + span = 5 tiles -> x = 5*TILE
    bx, by = blade.pos(1.0)
    eng.player.x = bx + 4
    eng.player.y = by + 4
    eng.time = 1.0
    eng.step(0.001, 0, False)
    assert eng.status is Status.DEAD


# --- physics: gravity + ground + collisions ----------------------------------


def test_player_falls_and_lands_on_ground():
    eng = Engine.for_level(make_level())
    eng.player.y = 1 * TILE  # drop from near the top
    eng.player.vy = 0
    for _ in range(120):
        eng.step(1 / 60, 0, False)
    assert eng.player.on_ground is True
    assert abs((eng.player.y + eng.player.h) - 5 * TILE) < 1e-6


def test_wall_blocks_horizontal_movement():
    grid = [
        "##########",
        "#........#",
        "#........#",
        "#S##....G#",  # wall right next to start
        "##########",
    ]
    eng = Engine.for_level(make_level(grid))
    start_x = eng.player.x
    for _ in range(30):
        eng.step(1 / 60, 1, False)  # walk right into the wall
    # player advances across the start cell but stops flush against the wall at col 2
    assert eng.player.x > start_x
    assert eng.player.x + eng.player.w == 2 * TILE


def test_jump_leaves_the_ground():
    eng = Engine.for_level(make_level())
    # settle on the ground first
    for _ in range(10):
        eng.step(1 / 60, 0, False)
    assert eng.player.on_ground
    ground_y = eng.player.y
    eng.step(1 / 60, 0, True)
    assert eng.player.y < ground_y


# --- crumble platforms -------------------------------------------------------


@pytest.mark.parametrize(
    "floor, player_x",
    [
        ("###CC#####", 3 * TILE - 18),  # center over solid tile 2; right edge overlaps C3
        ("###C######", 4 * TILE - 6),  # center over solid tile 4; left edge overlaps C3
    ],
)
def test_crumble_starts_when_player_overlaps_from_adjacent_tile(floor, player_x):
    grid = [*BASIC[:5], floor, "##########"]
    eng = Engine.for_level(make_level(grid=grid))
    eng.player.x = player_x
    eng.player.y = 5 * TILE - eng.player.h
    eng.player.on_ground = True
    eng.step(1 / 60, 0, False)
    assert (3, 5) in eng.crumble_timers


def test_crumble_support_advances_after_first_tile_collapses():
    grid = [*BASIC[:5], "###CC#####", "##########"]
    eng = Engine.for_level(make_level(grid=grid))
    eng.player.x = 4 * TILE - eng.player.w / 2
    eng.player.y = 5 * TILE - eng.player.h
    eng.player.on_ground = True
    # Allow the first collapse to finish and the support scan to select the survivor.
    for _ in range(30):
        eng.step(1 / 60, 0, False)
    assert (3, 5) in eng.crumbled
    assert eng.player.on_ground
    assert (4, 5) in eng.crumble_timers
    for _ in range(60):
        eng.step(1 / 60, 0, False)
    assert (4, 5) in eng.crumbled


def test_crumble_starts_on_subpixel_overlap():
    grid = [*BASIC[:5], "###CC#####", "##########"]
    eng = Engine.for_level(make_level(grid=grid))
    eng.player.x = 3 * TILE - eng.player.w + 0.5
    eng.player.y = 5 * TILE - eng.player.h
    eng.player.on_ground = True
    eng.step(1 / 60, 0, False)
    assert eng.player.on_ground
    assert (3, 5) in eng.crumble_timers


def test_crumble_does_not_start_on_exact_edge_contact():
    grid = [*BASIC[:5], "###CC#####", "##########"]
    eng = Engine.for_level(make_level(grid=grid))
    eng.player.x = 3 * TILE - eng.player.w
    eng.player.y = 5 * TILE - eng.player.h
    eng.player.on_ground = True
    eng.step(1 / 60, 0, False)
    assert (3, 5) not in eng.crumble_timers


def test_support_scan_handles_shorter_support_rows():
    grid = [*BASIC[:5], "###", "##########"]
    eng = Engine.for_level(make_level(grid=grid))
    eng.player.x = 3 * TILE - 18
    eng.player.y = 5 * TILE - eng.player.h
    eng.player.on_ground = True
    eng.step(1 / 60, 0, False)
    assert eng.player.on_ground
    assert eng._support_tile() == (2, 5)


def test_support_tile_rejects_airborne_and_out_of_bounds_players():
    eng = Engine.for_level(make_level())
    eng.player.on_ground = True
    eng.player.y = eng.rows * TILE - eng.player.h
    assert eng._support_tile() is None
    eng.player.y = 5 * TILE - eng.player.h
    eng.player.on_ground = False
    assert eng._support_tile() is None


def test_crumble_starts_timer_when_stood_on_then_gives_way():
    grid = [
        "##########",
        "#........#",
        "#........#",
        "#........#",
        "#S......G#",
        "###C#####",  # a crumbling floor tile at col 3, row 5
        "##########",
    ]
    eng = Engine.for_level(make_level(grid))
    # walk the player so its centre is over the crumble tile at col 3
    target = 3 * TILE
    for _ in range(300):
        if eng.player.x + eng.player.w / 2 >= target:
            break
        eng.step(1 / 60, 1, False)
    assert (3, 5) in eng.crumble_timers or (3, 5) in eng.crumbled
    # let the timer expire
    for _ in range(60):
        eng.step(1 / 60, 0, False)
    assert (3, 5) in eng.crumbled


# --- win condition -----------------------------------------------------------


def test_reaching_goal_wins():
    eng = Engine.for_level(make_level())
    gx, gy = eng.level.goal
    eng.player.x = gx * TILE + 4
    eng.player.y = gy * TILE
    eng.step(0.001, 0, False)
    assert eng.status is Status.WON


def test_dead_engine_does_not_step():
    eng = Engine.for_level(make_level(lessons=[Lesson("l", "x", [])]))
    eng.die("hazard")
    y_before = eng.player.y
    eng.step(1 / 60, 1, True)
    assert eng.player.y == y_before  # frozen while dead
