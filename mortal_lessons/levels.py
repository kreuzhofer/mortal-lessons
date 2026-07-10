"""Hand-authored rooms for Mortal Lessons.

Each room is a 20x12 tile grid plus a list of hazard entities and an ordered list of
lessons. Lessons are revealed one per death, in order — that order is the curriculum.
Rooms escalate: tutorial spikes -> hidden spikes -> lasers -> blades -> crumble -> all.

Grid legend (see core.py):
    # wall   . empty   ^ visible spike   S start   G goal   C crumbling platform
Hidden spikes, lasers and blades are entities, not grid characters.
"""

from mortal_lessons.core import Blade, HiddenSpike, Laser, Lesson, Level

ROOM_W = 20
ROOM_H = 12


def _room(name, grid, hazards, lessons):
    return Level(name=name, grid=grid, hazards=hazards, lessons=lessons)


# --- Room 1: tutorial — visible spikes teach the jump ------------------------

ROOM_1 = _room(
    "1. First Steps",
    [
        "####################",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#S..^^..^^..^^..G..#",
        "####################",
    ],
    [],
    [
        Lesson("1a", "Spikes are deadly to the touch. Press SPACE (or UP) to jump over them."),
        Lesson("1b", "Hold a direction while airborne to jump farther — running jumps clear wider gaps."),
        Lesson("1c", "For a spike bed, start your jump from the last safe tile before it."),
    ],
)


# --- Room 2: hidden spikes — death reveals what was invisible ----------------

ROOM_2 = _room(
    "2. Hidden",
    [
        "####################",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#S................G#",
        "####################",
    ],
    [
        HiddenSpike(id="hs1", cx=6, cy=10),
        HiddenSpike(id="hs2", cx=11, cy=10),
        HiddenSpike(id="hs3", cx=15, cy=10),
    ],
    [
        Lesson("2a", "A spike lay hidden at column 6. Hidden traps are invisible until you've died to them.",
               reveals=[("hazard", "hs1")]),
        Lesson("2b", "Another hidden spike waits at column 11.",
               reveals=[("hazard", "hs2")]),
        Lesson("2c", "A third hides at column 15. Now you see them all — jump each one.",
               reveals=[("hazard", "hs3")]),
    ],
)


# --- Room 3: lasers — death reveals the beam and its rhythm ------------------

ROOM_3 = _room(
    "3. Rhythm",
    [
        "####################",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#S..............G..#",
        "####################",
    ],
    [
        Laser(id="L1", cx=8, cy=1, direction="down", length=9, period=1.6, duty=0.5),
        Laser(id="L2", cx=12, cy=1, direction="down", length=9, period=1.2, duty=0.5, phase=0.6),
    ],
    [
        Lesson("3a", "A vertical laser strikes down column 8. It pulses on and off — cross only while it is dark.",
               reveals=[("hazard", "L1")]),
        Lesson("3b", "Its cycle is 1.6s, half on and half off. Count the beat before you commit."),
        Lesson("3c", "A second laser sweeps column 12 on its own 1.2s rhythm. Each laser keeps its own time.",
               reveals=[("hazard", "L2")]),
    ],
)


# --- Room 4: blade — death reveals the patrol range and period ---------------

ROOM_4 = _room(
    "4. Patrol",
    [
        "####################",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#S................G#",
        "####################",
    ],
    [
        Blade(id="B1", axis="y", cx0=8, cy0=6, span=4, period=2.4),
        Blade(id="B2", axis="y", cx0=13, cy0=6, span=4, period=2.0, phase=1.0),
    ],
    [
        Lesson("4a", "A blade rises and falls in the shaft at column 8. Cross while it is high above the floor."),
        Lesson("4b", "A second blade guards column 13 on its own 2.0s cycle. Wait for it to rise, then run."),
    ],
)


# --- Room 5: crumble — death teaches that hesitation is fatal ----------------

ROOM_5 = _room(
    "5. Faith",
    [
        "####################",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#S...............G.#",
        "###CCCCC############",
    ],
    [],
    [
        Lesson("5a", "The cracked tiles crumble shortly after you step on them — keep moving."),
        Lesson("5b", "A fall here is fatal. Cross the gap without ever stopping."),
        Lesson("5c", "Momentum is safety: start running before the first crack and don't let go."),
    ],
)


# --- Room 6: examination — everything together -------------------------------

ROOM_6 = _room(
    "6. Examination",
    [
        "####################",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#..................#",
        "#S................G#",
        "####################",
    ],
    [
        HiddenSpike(id="hs1", cx=6, cy=10),
        Laser(id="L1", cx=11, cy=1, direction="down", length=9, period=1.6, duty=0.5),
        Blade(id="B1", axis="y", cx0=16, cy0=6, span=4, period=2.4),
    ],
    [
        Lesson("6a", "A hidden spike is buried at column 6. You've met these before.",
               reveals=[("hazard", "hs1")]),
        Lesson("6b", "A laser strikes down column 11, pulsing every 1.6s.",
               reveals=[("hazard", "L1")]),
        Lesson("6c", "A blade rises and falls at column 16, cycling every 2.4s — pass beneath it while it is high."),
        Lesson("6d", "Everything this room can teach, you now know. Trust your lessons — and go."),
    ],
)


LEVELS = [ROOM_1, ROOM_2, ROOM_3, ROOM_4, ROOM_5, ROOM_6]
