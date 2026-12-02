"""Pure game logic for Mortal Lessons.

No Pygame here — only data, physics, hazards and the "death teaches a lesson"
progression. Everything in this module is unit-testable with the standard library.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

# --- tuning constants --------------------------------------------------------

TILE = 36
GRAVITY = 2000.0
MOVE_SPEED = 220.0
JUMP_VELOCITY = 640.0
PLAYER_W = 24
PLAYER_H = 30
CRUMBLE_DELAY = 0.45
SPIKE_INSET_TOP = 10

# --- tile characters ---------------------------------------------------------

EMPTY = "."
WALL = "#"
SPIKE = "^"
START = "S"
GOAL = "G"
CRUMBLE = "C"

SOLID_TILES = frozenset({WALL, CRUMBLE})


class Status(str, Enum):
    PLAYING = "playing"
    DEAD = "dead"
    WON = "won"


# --- geometry ----------------------------------------------------------------


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def left(self) -> float:
        return self.x

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def top(self) -> float:
        return self.y

    @property
    def bottom(self) -> float:
        return self.y + self.h

    def intersects(self, other: Rect) -> bool:
        return (
            self.left < other.right
            and self.right > other.left
            and self.top < other.bottom
            and self.bottom > other.top
        )


def spike_rect(cx: int, cy: int) -> Rect:
    """Deadly hitbox of a spike tile (the lower part of the tile)."""
    return Rect(cx * TILE + 2, cy * TILE + SPIKE_INSET_TOP, TILE - 4, TILE - SPIKE_INSET_TOP)


# --- hazards -----------------------------------------------------------------


@dataclass
class HiddenSpike:
    """A spike whose location is invisible until a lesson reveals it. Deadly regardless."""

    id: str
    cx: int
    cy: int
    revealed: bool = False

    def rects(self, t: float) -> list[Rect]:
        return [spike_rect(self.cx, self.cy)]


@dataclass
class Laser:
    """A beam that fires on/off with a fixed period. Deadly only while on.

    `revealed` controls beam *visibility* (the emitter is always shown); the beam is
    deadly even while hidden — walking into an invisible beam is itself the lesson.
    """

    id: str
    cx: int
    cy: int
    direction: str  # "right" | "left" | "up" | "down"
    length: int
    period: float
    duty: float = 0.5
    phase: float = 0.0
    revealed: bool = False

    def is_on(self, t: float) -> bool:
        if self.period <= 0:
            return True
        return ((t + self.phase) % self.period) / self.period < self.duty

    def rects(self, t: float) -> list[Rect]:
        if not self.is_on(t):
            return []
        dx, dy = {"right": (1, 0), "left": (-1, 0), "up": (0, -1), "down": (0, 1)}[self.direction]
        out = []
        for i in range(1, self.length + 1):
            out.append(Rect((self.cx + dx * i) * TILE, (self.cy + dy * i) * TILE, TILE, TILE))
        return out


@dataclass
class Blade:
    """A blade patrolling back and forth along one axis. Always visible, always deadly."""

    id: str
    axis: str  # "x" | "y"
    cx0: int
    cy0: int
    span: int
    period: float
    phase: float = 0.0
    revealed: bool = True

    def pos(self, t: float) -> tuple[float, float]:
        if self.period <= 0:
            return (self.cx0 * TILE, self.cy0 * TILE)
        u = ((t + self.phase) % self.period) / self.period  # 0..1
        d = 1.0 - abs(2.0 * u - 1.0)  # triangle: 0 -> 1 -> 0
        off = d * self.span
        if self.axis == "x":
            return (self.cx0 * TILE + off * TILE, self.cy0 * TILE)
        return (self.cx0 * TILE, self.cy0 * TILE + off * TILE)

    def rects(self, t: float) -> list[Rect]:
        x, y = self.pos(t)
        size = TILE - 6
        return [Rect(x + 3, y + 3, size, size)]


# --- lessons & levels --------------------------------------------------------


@dataclass
class Lesson:
    id: str
    text: str
    reveals: list[tuple] = field(default_factory=list)
    # reveals entries:
    #   ("hazard", hazard_id)   -> mark that hazard revealed (visible)
    #   ("tile", cx, cy, char)  -> overwrite a grid tile (e.g. reveal a marker)


@dataclass
class Player:
    x: float
    y: float
    w: float = PLAYER_W
    h: float = PLAYER_H
    vx: float = 0.0
    vy: float = 0.0
    on_ground: bool = False

    def rect(self) -> Rect:
        return Rect(self.x, self.y, self.w, self.h)


@dataclass
class Level:
    name: str
    grid: list[str]
    hazards: list = field(default_factory=list)
    lessons: list[Lesson] = field(default_factory=list)

    def __post_init__(self) -> None:
        # keep an pristine copy so reset_room() can undo lesson tile-overwrites
        self.original_grid = [list(row) for row in self.grid]
        # mutable grid (lessons may overwrite tiles)
        self.grid = [list(row) for row in self.grid]
        self.cols = len(self.grid[0])
        self.rows = len(self.grid)
        self.start = self.goal = (0, 0)
        self.spike_tiles: list[tuple[int, int]] = []
        for cy, row in enumerate(self.grid):
            for cx, ch in enumerate(row):
                if ch == START:
                    self.start = (cx, cy)
                    self.grid[cy][cx] = EMPTY
                elif ch == GOAL:
                    self.goal = (cx, cy)
                elif ch == SPIKE:
                    self.spike_tiles.append((cx, cy))

    def restore(self) -> None:
        self.grid = [list(row) for row in self.original_grid]
        self.spike_tiles = []
        for cy, row in enumerate(self.grid):
            for cx, ch in enumerate(row):
                if ch == SPIKE:
                    self.spike_tiles.append((cx, cy))


@dataclass
class Engine:
    level: Level
    player: Player
    time: float = 0.0
    deaths: int = 0
    lessons_revealed: int = 0
    status: Status = Status.PLAYING
    crumbled: set[tuple[int, int]] = field(default_factory=set)
    crumble_timers: dict[tuple[int, int], float] = field(default_factory=dict)
    revealed_hazards: set[str] = field(default_factory=set)
    last_lesson: Lesson | None = None
    death_cause: str | None = None

    @classmethod
    def for_level(cls, level: Level) -> Engine:
        sx, sy = level.start
        player = Player(x=sx * TILE, y=(sy + 1) * TILE - PLAYER_H)
        return cls(level=level, player=player)

    # -- state transitions ----------------------------------------------------

    def die(self, cause: str = "hazard") -> Lesson | None:
        if self.status is Status.WON:
            return None
        self.deaths += 1
        self.death_cause = cause
        lesson: Lesson | None = None
        if self.lessons_revealed < len(self.level.lessons):
            lesson = self.level.lessons[self.lessons_revealed]
            self.lessons_revealed += 1
            self._apply_lesson(lesson)
        self.last_lesson = lesson
        self.status = Status.DEAD
        self.reset_player()
        return lesson

    def resume(self) -> None:
        if self.status is Status.DEAD:
            self.status = Status.PLAYING

    def reset_player(self) -> None:
        sx, sy = self.level.start
        self.player.x = sx * TILE
        self.player.y = (sy + 1) * TILE - PLAYER_H
        self.player.vx = self.player.vy = 0.0
        self.player.on_ground = False
        self.crumbled.clear()
        self.crumble_timers.clear()

    def reset_room(self) -> None:
        self.time = 0.0
        self.deaths = 0
        self.lessons_revealed = 0
        self.status = Status.PLAYING
        self.last_lesson = None
        self.death_cause = None
        self.revealed_hazards.clear()
        for h in self.level.hazards:
            h.revealed = isinstance(h, Blade)
        self.level.restore()
        self.reset_player()

    def lesson_texts(self) -> list[str]:
        return [lesson.text for lesson in self.level.lessons[: self.lessons_revealed]]

    def all_lessons_revealed(self) -> bool:
        return self.lessons_revealed >= len(self.level.lessons)

    # -- lesson application ---------------------------------------------------

    def _apply_lesson(self, lesson: Lesson) -> None:
        for entry in lesson.reveals:
            kind = entry[0]
            if kind == "hazard":
                hid = entry[1]
                self.revealed_hazards.add(hid)
                for h in self.level.hazards:
                    if getattr(h, "id", None) == hid:
                        h.revealed = True
            elif kind == "tile":
                _, cx, cy, ch = entry
                if 0 <= cy < self.level.rows and 0 <= cx < self.level.cols:
                    self.level.grid[cy][cx] = ch

    # -- collision helpers ----------------------------------------------------

    @property
    def rows(self) -> int:
        return self.level.rows

    @property
    def cols(self) -> int:
        return self.level.cols

    def _solid(self, cx: int, cy: int) -> bool:
        if cx < 0 or cx >= self.cols or cy < 0:
            return True
        if cy >= self.rows:
            return False  # open below -> pits are possible
        if (cx, cy) in self.crumbled:
            return False
        return self.level.grid[cy][cx] in SOLID_TILES

    # -- simulation -----------------------------------------------------------

    def step(self, dt: float, move_x: int, jump: bool) -> None:
        if self.status is not Status.PLAYING:
            return
        if dt <= 0:
            return
        self.time += dt
        p = self.player

        # horizontal
        p.vx = move_x * MOVE_SPEED
        p.x += p.vx * dt
        self._resolve_x()

        # vertical
        p.vy += GRAVITY * dt
        if jump and p.on_ground:
            p.vy = -JUMP_VELOCITY
        p.on_ground = False
        p.y += p.vy * dt
        self._resolve_y()

        self._update_crumble(dt)
        if self.status is not Status.PLAYING:
            return
        if self._check_hazards():
            return
        if p.y > self.rows * TILE:
            self.die("pit")
            return
        self._check_goal()

    def _resolve_x(self) -> None:
        p = self.player
        top = p.y
        bottom = p.y + p.h - 1e-6
        cy0 = int(top // TILE)
        cy1 = int(bottom // TILE)
        if p.vx > 0:
            cx = int((p.x + p.w) // TILE)
            for cy in range(cy0, cy1 + 1):
                if self._solid(cx, cy):
                    p.x = cx * TILE - p.w
                    p.vx = 0
                    return
        elif p.vx < 0:
            cx = int(p.x // TILE)
            for cy in range(cy0, cy1 + 1):
                if self._solid(cx, cy):
                    p.x = (cx + 1) * TILE
                    p.vx = 0
                    return

    def _resolve_y(self) -> None:
        p = self.player
        left = p.x
        right = p.x + p.w - 1e-6
        cx0 = int(left // TILE)
        cx1 = int(right // TILE)
        if p.vy > 0:
            cy = int((p.y + p.h) // TILE)
            for cx in range(cx0, cx1 + 1):
                if self._solid(cx, cy):
                    p.y = cy * TILE - p.h
                    p.vy = 0
                    p.on_ground = True
                    return
        elif p.vy < 0:
            cy = int(p.y // TILE)
            for cx in range(cx0, cx1 + 1):
                if self._solid(cx, cy):
                    p.y = (cy + 1) * TILE
                    p.vy = 0
                    return

    def _support_tile(self) -> tuple[int, int] | None:
        p = self.player
        if not p.on_ground:
            return None
        foot_y = p.y + p.h
        cy = int(foot_y // TILE)
        if not (0 <= cy < self.rows):
            return None
        # Check all tiles the player overlaps horizontally, not just center.
        cx_left = int(p.x // TILE)
        cx_right = int((p.x + p.w - 1e-6) // TILE)
        for cx in range(cx_left, cx_right + 1):
            if (
                0 <= cx < len(self.level.grid[cy])
                and (cx, cy) not in self.crumbled
                and self.level.grid[cy][cx] == CRUMBLE
            ):
                return (cx, cy)
        # No crumble tile; return center tile for solid-ground support.
        cx = int((p.x + p.w / 2) // TILE)
        if 0 <= cx < self.cols:
            return (cx, cy)
        return None

    def _update_crumble(self, dt: float) -> None:
        sup = self._support_tile()
        if sup is not None:
            cx, cy = sup
            if (
                self.level.grid[cy][cx] == CRUMBLE
                and sup not in self.crumbled
                and sup not in self.crumble_timers
            ):
                self.crumble_timers[sup] = CRUMBLE_DELAY
        for key in list(self.crumble_timers):
            self.crumble_timers[key] -= dt
            if self.crumble_timers[key] <= 0:
                self.crumbled.add(key)
                del self.crumble_timers[key]

    def _check_hazards(self) -> bool:
        prect = self.player.rect()
        for cx, cy in self.level.spike_tiles:
            if prect.intersects(spike_rect(cx, cy)):
                self.die("spike")
                return True
        for h in self.level.hazards:
            for r in h.rects(self.time):
                if prect.intersects(r):
                    self.die(type(h).__name__.lower())
                    return True
        return False

    def _check_goal(self) -> None:
        gx, gy = self.level.goal
        grect = Rect(gx * TILE, gy * TILE, TILE, TILE)
        if self.player.rect().intersects(grect):
            self.status = Status.WON
