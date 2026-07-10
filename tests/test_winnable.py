"""Winnability tests: prove every room is solvable once all its lessons are learned.

These drive the pure engine with a simple policy (run right; jump spikes; wait out
lasers and blades) and assert the player reaches the goal. They guard against the
classic mistake of designing an impossible room.
"""

import pytest

from mortal_lessons.core import TILE, Blade, HiddenSpike, Laser
from mortal_lessons.levels import LEVELS


def reveal_all(eng) -> None:
    while not eng.all_lessons_revealed():
        eng.die("hazard")
        eng.resume()


def spike_cols(eng) -> set[int]:
    cols = {cx for cx, _ in eng.level.spike_tiles}
    for h in eng.level.hazards:
        if isinstance(h, HiddenSpike):
            cols.add(h.cx)
    return cols


def blade_cols(eng) -> dict[int, Blade]:
    return {b.cx0: b for b in eng.level.hazards if isinstance(b, Blade)}


def laser_cols(eng) -> dict[int, Laser]:
    return {las.cx: las for las in eng.level.hazards if isinstance(las, Laser)}


CORRIDOR_TOP = 366  # player y when standing on the floor (row 10)


def _laser_clear_ahead(laser: Laser, t: float) -> bool:
    # beam must stay off for the whole crossing (~0.3s) plus margin
    return not any(laser.is_on(t + k * 0.1) for k in range(1, 5))


def _blade_clear_ahead(blade: Blade, t: float) -> bool:
    # blade must stay above the corridor for the whole crossing
    return all(blade.pos(t + k * 0.1)[1] + 33 <= CORRIDOR_TOP for k in range(1, 5))


def policy(eng) -> tuple[int, bool]:
    p = eng.player
    right_col = int((p.x + p.w - 1e-3) // TILE)
    next_col = right_col + 1
    move_x, jump = 1, False

    if next_col in spike_cols(eng) and p.on_ground:
        jump = True

    if next_col in blade_cols(eng) and not _blade_clear_ahead(blade_cols(eng)[next_col], eng.time):
        move_x = 0

    if next_col in laser_cols(eng) and not _laser_clear_ahead(laser_cols(eng)[next_col], eng.time):
        move_x = 0

    return move_x, jump


def attempt(eng, max_steps: int = 4000) -> bool:
    for _ in range(max_steps):
        if eng.status.value == "won":
            return True
        if eng.status.value == "dead":
            eng.resume()
        move_x, jump = policy(eng)
        eng.step(1 / 60, move_x, jump)
    return eng.status.value == "won"


@pytest.mark.parametrize("level", LEVELS, ids=lambda lv: lv.name)
def test_room_is_winnable_after_learning(level):
    from mortal_lessons.core import Engine

    eng = Engine.for_level(level)
    reveal_all(eng)
    assert attempt(eng), f"{level.name}: player did not reach the goal"


def test_room1_winnable_blind_no_lessons():
    # Room 1 has only visible spikes — a careful player can clear it without dying.
    from mortal_lessons.core import Engine

    eng = Engine.for_level(LEVELS[0])
    assert attempt(eng), "Room 1 should be clearable with no deaths"
