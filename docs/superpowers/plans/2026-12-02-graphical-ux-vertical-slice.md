# Graphical & UX Vertical Slice — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restructure the monolithic `game.py` into a scene-based architecture with an EffectsManager and animated player sprite, delivering dramatically improved game feel for the core loop (movement + death).

**Architecture:** Introduce a `Scene` stack under `scenes/`, an `EffectsManager` and sprite draw functions under `render/`, and extract the palette to `render/palette.py`. The existing `core.py` and `levels.py` are untouched. The old `Game` class becomes `PlayScene` (the only scene owning an `Engine`), with thin overlay scenes for death/win/pause/complete.

**Tech Stack:** Python 3.14, pygame-ce 2.5.7, ruff, pytest

## Global Constraints

- `core.py` and `levels.py` must NOT be modified.
- All 26 existing tests must continue to pass (`pytest`).
- `ruff check .` must pass cleanly.
- The headless smoke test must still work: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy MORTAL_HEADLESS=1 python -m mortal_lessons` exits 0.
- All rendering is procedural Pygame — no external asset files.
- Existing `game.py` font helpers (`_FTFontWrapper`, `_make_font`) are moved, not rewritten.

## New File Structure

```
mortal_lessons/
  core.py               # untouched
  levels.py             # untouched
  __main__.py           # untouched (calls game.main)
  game.py               # REPLACED: entry point only (main + run loop)
  scenes/
    __init__.py         # NEW: empty
    base.py             # NEW: Scene ABC + SceneManager
    title.py            # NEW: TitleScene
    play.py             # NEW: PlayScene (the main game)
    overlays.py         # NEW: DeathScene, WinScene, PauseScene, CompleteScene
  render/
    __init__.py         # NEW: empty
    palette.py          # NEW: C class moved from game.py
    effects.py          # NEW: EffectsManager (particles, shake, flash, freeze, squash)
    sprites.py          # NEW: Animated draw functions (player, tiles, hazards, goal)
    hud.py              # NEW: draw_top_bar, draw_panel, draw_bottom_hint, overlays, fonts
tests/
  test_core.py          # untouched
  test_winnable.py      # untouched
```

---

### Task 1: Extract Palette and Font Helpers into render/ Package

**Files:**
- Create: `mortal_lessons/render/__init__.py`
- Create: `mortal_lessons/render/palette.py`
- Create: `mortal_lessons/render/hud.py` (font helpers only for now)
- Modify: `mortal_lessons/game.py` (remove C class, _FTFontWrapper, _make_font, wrap_text; import from render/)

**Interfaces:**
- Produces: `render.palette.C` (color constants class, identical to existing)
- Produces: `render.hud.make_font(name: str, size: int, bold: bool = False)` — moved from `_make_font`
- Produces: `render.hud.FTFontWrapper` — moved from `_FTFontWrapper`
- Produces: `render.hud.wrap_text(text: str, font, max_width: int) -> list[str]`

- [ ] **Step 1: Create render package and move palette**

Create `mortal_lessons/render/__init__.py`:
```python
```

Create `mortal_lessons/render/palette.py`:
```python
"""Color constants for Mortal Lessons."""


class C:
    BG = (18, 20, 28)
    PANEL = (26, 29, 40)
    PANEL_EDGE = (45, 50, 68)
    WALL = (70, 78, 100)
    WALL_TOP = (96, 106, 132)
    FLOOR_HINT = (40, 44, 60)
    SPIKE = (190, 60, 70)
    HIDDEN_SPIKE = (150, 90, 200)
    GOAL = (90, 200, 120)
    GOAL_GLOW = (150, 240, 170)
    CRUMBLE = (150, 110, 60)
    CRUMBLE_CRACK = (60, 40, 20)
    PLAYER = (120, 200, 240)
    PLAYER_DARK = (60, 130, 180)
    BLADE = (200, 205, 215)
    BLADE_HUB = (120, 125, 140)
    LASER_EMIT = (220, 70, 70)
    LASER_ON = (255, 80, 80)
    LASER_OFF = (90, 30, 30)
    TEXT = (230, 232, 240)
    DIM = (150, 155, 170)
    ACCENT = (250, 200, 90)
    DANGER = (230, 80, 90)
    GOOD = (120, 220, 140)
    OVERLAY = (0, 0, 0)
```

- [ ] **Step 2: Move font helpers to render/hud.py**

Create `mortal_lessons/render/hud.py`:
```python
"""HUD rendering: fonts, text helpers, and panel/overlay drawing."""

from __future__ import annotations

import pygame


class FTFontWrapper:
    """Wraps a pygame.freetype.Font to match the pygame.font.Font API."""

    def __init__(self, ft_font) -> None:
        self._f = ft_font

    def render(self, text, antialias, color):
        surf, _ = self._f.render(text, fgcolor=color)
        return surf

    def size(self, text):
        return self._f.get_rect(text).size


def make_font(name: str, size: int, bold: bool = False):
    """Create a font, trying pygame.font first, then pygame.freetype."""
    try:
        f = pygame.font.SysFont(name, size, bold=bold)
        f.render("test", True, (0, 0, 0))
        return f
    except Exception as font_err:
        try:
            import pygame.freetype as ft
        except ImportError:
            raise RuntimeError(
                "No font backend available: both pygame.font and pygame.freetype failed"
            ) from font_err
        return FTFontWrapper(ft.SysFont(name, size, bold=bold))


def wrap_text(text: str, font, max_width: int) -> list[str]:
    lines: list[str] = []
    cur = ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if font.size(trial)[0] <= max_width:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or [""]


def make_fonts() -> dict:
    """Create the standard font set used throughout the game."""
    return {
        "title": make_font("Arial,DejaVu Sans", 40, bold=True),
        "h": make_font("Arial,DejaVu Sans", 22, bold=True),
        "body": make_font("Arial,DejaVu Sans", 17),
        "small": make_font("Arial,DejaVu Sans", 14),
        "lesson": make_font("Arial,DejaVu Sans", 20, bold=True),
        "big": make_font("Arial,DejaVu Sans", 30, bold=True),
    }
```

- [ ] **Step 3: Update game.py imports and remove old definitions**

In `mortal_lessons/game.py`, replace the C class (lines 40–65), the `wrap_text` function (lines 71–84), the `_FTFontWrapper` class (lines 90–101), and the `_make_font` function (lines 104–117) with imports. The new top of the file after `from __future__` should be:

```python
from mortal_lessons.render.palette import C
from mortal_lessons.render.hud import make_font, wrap_text
```

Remove these blocks entirely: the `C` class body, `_FTFontWrapper` class, `_make_font` function, and `wrap_text` function. All other code that references `C.WALL`, `C.SPIKE`, etc. stays the same — it now resolves via the import.

Update `Game.__init__` fonts dict to use `make_font` instead of `_make_font`.

- [ ] **Step 4: Run tests and lint**

Run: `pytest -v`
Expected: All 26 tests pass.

Run: `ruff check .`
Expected: All checks passed.

- [ ] **Step 5: Commit**

```bash
git add mortal_lessons/render/ mortal_lessons/game.py
git commit -m "refactor: extract palette and font helpers to render/ package

Co-Authored-By: Kimi <noreply@moonshot.cn>"
```

---

### Task 2: Create Scene Base Class and SceneManager

**Files:**
- Create: `mortal_lessons/scenes/__init__.py`
- Create: `mortal_lessons/scenes/base.py`

**Interfaces:**
- Produces: `Scene` ABC with `transparent: bool`, `enter()`, `exit()`, `handle_event(event)`, `update(dt)`, `draw(screen)`
- Produces: `SceneManager` with `push(scene)`, `pop()`, `replace(scene)`, `handle_events()`, `update(dt)`, `draw(screen)`, `running: bool`

- [ ] **Step 1: Create the scenes package**

Create `mortal_lessons/scenes/__init__.py`:
```python
```

Create `mortal_lessons/scenes/base.py`:
```python
"""Scene base class and SceneManager for Mortal Lessons."""

from __future__ import annotations

from abc import ABC, abstractmethod

import pygame


class Scene(ABC):
    transparent: bool = False  # if True, scene below is also drawn

    def enter(self) -> None:
        """Called when this scene becomes active."""

    def exit(self) -> None:
        """Called when this scene is removed."""

    @abstractmethod
    def handle_event(self, event: pygame.event.Event) -> None:
        """Process a pygame event."""

    @abstractmethod
    def update(self, dt: float) -> None:
        """Advance scene state by dt seconds."""

    @abstractmethod
    def draw(self, screen: pygame.Surface) -> None:
        """Draw this scene onto the screen."""


class SceneManager:
    def __init__(self, screen: pygame.Surface, headless: bool = False) -> None:
        self.screen = screen
        self.headless = headless
        self.frames = 0
        self.running = True
        self._stack: list[Scene] = []

    def push(self, scene: Scene) -> None:
        self._stack.append(scene)
        scene.enter()

    def pop(self) -> None:
        if self._stack:
            old = self._stack.pop()
            old.exit()

    def replace(self, scene: Scene) -> None:
        self.pop()
        self.push(scene)

    @property
    def top(self) -> Scene | None:
        return self._stack[-1] if self._stack else None

    def handle_events(self) -> None:
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
            elif self.top is not None:
                self.top.handle_event(e)

    def update(self, dt: float) -> None:
        if self.top is not None:
            self.top.update(dt)

    def draw(self) -> None:
        self.screen.fill((0, 0, 0))
        # Find the lowest opaque scene.
        start = len(self._stack) - 1
        while start > 0 and self._stack[start].transparent:
            start -= 1
        for scene in self._stack[start:]:
            scene.draw(self.screen)
        pygame.display.flip()

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            dt = min(clock.tick(60) / 1000.0, 1 / 30)
            self.handle_events()
            self.update(dt)
            self.draw()
            self.frames += 1
            if self.headless and self.frames > 120:
                self.running = False
```

- [ ] **Step 2: Run tests and lint**

Run: `pytest -v && ruff check .`
Expected: 26 pass, lint clean.

- [ ] **Step 3: Commit**

```bash
git add mortal_lessons/scenes/
git commit -m "feat: add Scene ABC and SceneManager

Co-Authored-By: Kimi <noreply@moonshot.cn>"
```

---

### Task 3: Implement TitleScene

**Files:**
- Create: `mortal_lessons/scenes/title.py`

**Interfaces:**
- Consumes: `Scene` from `scenes.base`, `C` from `render.palette`, `make_fonts()` from `render.hud`
- Produces: `TitleScene` — draws the title screen, waits for SPACE/RETURN to signal start

- [ ] **Step 1: Implement TitleScene**

Create `mortal_lessons/scenes/title.py`:
```python
"""Title screen scene."""

from __future__ import annotations

import pygame

from mortal_lessons.render.hud import make_fonts
from mortal_lessons.render.palette import C
from mortal_lessons.scenes.base import Scene, SceneManager


class TitleScene(Scene):
    def __init__(self, manager: SceneManager) -> None:
        self.manager = manager
        self.fonts = make_fonts()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.running = False
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_UP, pygame.K_w):
                from mortal_lessons.scenes.play import PlayScene

                self.manager.replace(PlayScene(self.manager))

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill(C.BG)
        w, h = screen.get_size()
        t = self.fonts["title"].render("MORTAL LESSONS", True, C.TEXT)
        screen.blit(t, t.get_rect(center=(w // 2, 140)))
        sub = self.fonts["h"].render("Every death teaches you something new.", True, C.ACCENT)
        screen.blit(sub, sub.get_rect(center=(w // 2, 190)))
        lines = [
            "You enter rooms you do not understand.",
            "Each time you die, one new lesson is revealed —",
            "a hidden trap's place, a laser's rhythm, a blade's patrol.",
            "Master a room by learning all its secrets, then cross it clean.",
            "",
            "Move: Arrows / A D     Jump: Space / Up / W",
            "Reset room: R     Skip (after all lessons): N     Pause: P     Quit: Esc",
            "",
            "Press SPACE to begin.",
        ]
        y = 250
        for i, line in enumerate(lines):
            f = self.fonts["big"] if i == len(lines) - 1 else self.fonts["body"]
            color = C.ACCENT if i == len(lines) - 1 else C.DIM
            r = f.render(line, True, color)
            screen.blit(r, r.get_rect(center=(w // 2, y)))
            y += 30 if i != len(lines) - 1 else 40
```

- [ ] **Step 2: Run tests and lint**

Run: `pytest -v && ruff check .`
Expected: 26 pass, lint clean.

- [ ] **Step 3: Commit**

```bash
git add mortal_lessons/scenes/title.py
git commit -m "feat: add TitleScene

Co-Authored-By: Kimi <noreply@moonshot.cn>"
```

---

### Task 4: Implement PlayScene (Core Gameplay)

**Files:**
- Create: `mortal_lessons/scenes/play.py`
- Create: `mortal_lessons/render/effects.py`
- Create: `mortal_lessons/render/sprites.py`

PlayScene owns the Engine, game loop logic, world drawing, and delegates overlays. This task also introduces the EffectsManager and sprite module stubs (fully implemented in the next task).

**Interfaces:**
- Consumes: `Scene`, `SceneManager`, `C`, `make_fonts()`, `wrap_text`, `Engine`, `LEVELS`
- Produces: `PlayScene` — the main gameplay scene
- Produces: `EffectsManager` with `update(dt)`, `shake_offset() -> tuple[int, int]`, `freeze_remaining: float`, `flash_overlay() -> pygame.Surface | None`, `spawn_death(pos, color)`, `spawn_jump_dust(pos)`, `spawn_land_dust(pos)`, `add_shake(intensity)`, `trigger_freeze(duration)`, `trigger_flash(color, duration)`, `particles` list, `squash_transform(vy, on_ground, dt) -> tuple[float, float]` returns `(w_scale, h_scale)`

- [ ] **Step 1: Create EffectsManager**

Create `mortal_lessons/render/effects.py`:
```python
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
        self.shake_intensity = max(0.0, self.shake_intensity - SHAKE_DECAY * self.shake_intensity * dt)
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
                Particle(x, y, vx, vy, life, PARTICLE_LIFE_DEATH, color, random.uniform(2, 5), PARTICLE_GRAVITY)
            )

    def spawn_jump_dust(self, x: float, y: float) -> None:
        import random

        for _ in range(PARTICLE_COUNT_JUMP):
            vx = random.uniform(-PARTICLE_SPEED_DUST, PARTICLE_SPEED_DUST)
            vy = random.uniform(-20, 0)
            life = random.uniform(0.15, PARTICLE_LIFE_DUST)
            self.particles.append(
                Particle(x, y, vx, vy, life, PARTICLE_LIFE_DUST, (150, 155, 170), random.uniform(1, 3))
            )

    def spawn_land_dust(self, x: float, y: float) -> None:
        import random

        for _ in range(PARTICLE_COUNT_LAND):
            vx = random.uniform(-PARTICLE_SPEED_DUST * 1.5, PARTICLE_SPEED_DUST * 1.5)
            vy = random.uniform(-30, -5)
            life = random.uniform(0.15, PARTICLE_LIFE_DUST)
            self.particles.append(
                Particle(x, y, vx, vy, life, PARTICLE_LIFE_DUST, (150, 155, 170), random.uniform(1, 4))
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
```

- [ ] **Step 2: Create animated sprite functions**

Create `mortal_lessons/render/sprites.py`:
```python
"""Animated procedural draw functions for game entities."""

from __future__ import annotations

import math

import pygame

from mortal_lessons.core import PLAYER_H, PLAYER_W, TILE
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
```

- [ ] **Step 3: Implement PlayScene**

Create `mortal_lessons/scenes/play.py`:
```python
"""Main gameplay scene."""

from __future__ import annotations

import copy

import pygame

from mortal_lessons.core import (
    CRUMBLE,
    GOAL,
    SPIKE,
    TILE,
    WALL,
    Blade,
    Engine,
    HiddenSpike,
    Laser,
    PLAYER_H,
    PLAYER_W,
)
from mortal_lessons.levels import LEVELS, ROOM_H, ROOM_W
from mortal_lessons.render.effects import EffectsManager, FREEZE_ON_DEATH
from mortal_lessons.render.hud import make_fonts, wrap_text
from mortal_lessons.render.palette import C
from mortal_lessons.render.sprites import draw_player
from mortal_lessons.scenes.base import Scene, SceneManager

# Layout (same as original game.py)
GAME_X, GAME_Y = 16, 56
GAME_W, GAME_H = ROOM_W * TILE, ROOM_H * TILE
PANEL_X = GAME_X + GAME_W + 16
PANEL_W = 280
WIN_W = PANEL_X + PANEL_W + 16
WIN_H = GAME_Y + GAME_H + 40


class PlayScene(Scene):
    def __init__(self, manager: SceneManager) -> None:
        self.manager = manager
        self.levels = copy.deepcopy(LEVELS)
        self.idx = 0
        self.engine: Engine = Engine.for_level(self.levels[0])
        self.fonts = make_fonts()
        self.facing = 1
        self.effects = EffectsManager()
        self.trail_positions: list[tuple[float, float]] = []
        self.paused = False
        self.complete = False

    def load_room(self, idx: int) -> None:
        self.idx = idx
        self.engine = Engine.for_level(self.levels[idx])
        self.facing = 1
        self.effects = EffectsManager()
        self.trail_positions = []

    def advance_room(self) -> None:
        if self.idx + 1 >= len(self.levels):
            from mortal_lessons.scenes.overlays import CompleteScene

            self.manager.replace(CompleteScene(self.manager))
        else:
            self.load_room(self.idx + 1)

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type != pygame.KEYDOWN:
            return
        k = event.key
        if k == pygame.K_ESCAPE:
            self.manager.running = False
        elif k == pygame.K_p and self.engine.status.value == "playing":
            from mortal_lessons.scenes.overlays import PauseScene

            self.manager.push(PauseScene(self.manager))
        elif k == pygame.K_r and self.engine.status.value == "playing":
            self.engine.reset_room()
            self.effects = EffectsManager()
            self.trail_positions = []
        elif k == pygame.K_n and self.engine.all_lessons_revealed():
            self.advance_room()
        elif k in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_UP, pygame.K_w):
            status = self.engine.status.value
            if status == "dead":
                from mortal_lessons.scenes.overlays import DeathScene

                # Pop the death overlay
                self.manager.pop()
                self.engine.resume()
            elif status == "won":
                from mortal_lessons.scenes.overlays import WinScene

                self.manager.pop()  # pop win overlay
                self.advance_room()
            # else: jump — handled in update via key state

    def update(self, dt: float) -> None:
        self.effects.update(dt)
        if self.effects.freeze_remaining > 0:
            return  # freeze-frame: skip engine update

        eng = self.engine
        status = eng.status.value
        if status != "playing":
            return

        keys = pygame.key.get_pressed()
        move_x = (1 if keys[pygame.K_RIGHT] or keys[pygame.K_d] else 0) - (
            1 if keys[pygame.K_LEFT] or keys[pygame.K_a] else 0
        )
        jump = keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]

        if move_x != 0:
            self.facing = move_x

        was_on_ground = eng.player.on_ground
        was_vy = eng.player.vy
        before = eng.status.value
        eng.step(dt, move_x, jump)
        after = eng.status.value

        # Death detection
        if before == "playing" and after == "dead":
            self.effects.trigger_freeze(FREEZE_ON_DEATH)
            self.effects.trigger_flash((230, 60, 60), 0.4)
            self.effects.add_shake(0.6)
            self.effects.spawn_death(
                eng.player.x + eng.player.w / 2 + GAME_X,
                eng.player.y + eng.player.h / 2 + GAME_Y,
                C.PLAYER,
            )
            from mortal_lessons.scenes.overlays import DeathScene

            self.manager.push(DeathScene(self.manager, self))
            return
        # Win detection
        if before == "playing" and after == "won":
            from mortal_lessons.scenes.overlays import WinScene

            self.manager.push(WinScene(self.manager, self))
            return

        # Jump dust
        if was_on_ground and not eng.player.on_ground and eng.player.vy < 0:
            self.effects.spawn_jump_dust(
                eng.player.x + eng.player.w / 2 + GAME_X,
                eng.player.y + eng.player.h + GAME_Y,
            )
        # Land dust
        if not was_on_ground and eng.player.on_ground:
            self.effects.spawn_land_dust(
                eng.player.x + eng.player.w / 2 + GAME_X,
                eng.player.y + eng.player.h + GAME_Y,
            )
            self.effects.add_shake(0.1)

        # Squash/stretch based on vertical velocity
        vy = eng.player.vy
        if eng.player.on_ground:
            self.effects.set_squash(1.0, 1.0)
        else:
            stretch = min(abs(vy) / 800, 0.35)
            if vy < 0:
                # Rising: taller, thinner
                self.effects.set_squash(1.0 - stretch, 1.0 + stretch)
            else:
                # Falling: wider, shorter
                self.effects.set_squash(1.0 + stretch * 0.5, 1.0 - stretch * 0.5)

        # Trail positions
        if abs(eng.player.x - (self.trail_positions[-1][0] if self.trail_positions else 0)) > 4:
            self.trail_positions.append((eng.player.x, eng.player.y))
            if len(self.trail_positions) > 4:
                self.trail_positions.pop(0)

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill(C.BG)
        shake_ox, shake_oy = self.effects.shake_offset()
        eng = self.engine

        # Top bar
        self._draw_top_bar(screen)

        # World (with shake offset)
        self._draw_world(screen, shake_ox, shake_oy)

        # Particles (with shake)
        self.effects.draw_particles(screen)

        # Panel
        self._draw_panel(screen)

        # Bottom hint
        self._draw_bottom_hint(screen)

        # Flash overlay
        flash_surf = self.effects.flash_overlay(screen.get_size())
        if flash_surf:
            screen.blit(flash_surf, (0, 0))

    def _draw_top_bar(self, screen: pygame.Surface) -> None:
        eng = self.engine
        name = self.fonts["h"].render(eng.level.name, True, C.TEXT)
        screen.blit(name, (GAME_X, 16))
        info = (
            f"Deaths: {eng.deaths}   "
            f"Lessons: {eng.lessons_revealed}/{len(eng.level.lessons)}   "
            f"Room {self.idx + 1}/{len(self.levels)}"
        )
        r = self.fonts["body"].render(info, True, C.DIM)
        screen.blit(r, (WIN_W - 16 - r.get_width(), 22))

    def _draw_bottom_hint(self, screen: pygame.Surface) -> None:
        hint = "Arrows/WASD move · Space jump · R reset · N skip · P pause · Esc quit"
        r = self.fonts["small"].render(hint, True, C.DIM)
        screen.blit(r, (GAME_X, WIN_H - 24))

    def _draw_world(self, screen: pygame.Surface, ox: int = 0, oy: int = 0) -> None:
        eng = self.engine
        gx, gy = GAME_X + ox, GAME_Y + oy
        # Playfield border
        pygame.draw.rect(screen, C.PANEL_EDGE, (gx - 2, gy - 2, GAME_W + 4, GAME_H + 4), 2)
        screen.fill((24, 27, 38), (gx, gy, GAME_W, GAME_H))

        for cy in range(ROOM_H):
            for cx in range(ROOM_W):
                ch = eng.level.grid[cy][cx]
                sx, sy = gx + cx * TILE, gy + cy * TILE
                if ch == WALL:
                    pygame.draw.rect(screen, C.WALL, (sx, sy, TILE, TILE))
                    pygame.draw.rect(screen, C.WALL_TOP, (sx, sy, TILE, 5))
                elif ch == SPIKE:
                    self._draw_spike(screen, sx, sy, C.SPIKE)
                elif ch == CRUMBLE:
                    self._draw_crumble(screen, sx, sy, (cx, cy))
                elif ch == GOAL:
                    self._draw_goal(screen, sx, sy)

        # Start marker
        sx0, sy0 = eng.level.start
        pygame.draw.rect(
            screen, C.FLOOR_HINT,
            (gx + sx0 * TILE + 4, gy + sy0 * TILE + 4, TILE - 8, TILE - 8), 2,
        )

        for h in eng.level.hazards:
            self._draw_hazard(screen, h, ox, oy)

        # Player
        draw_player(
            screen,
            eng.player.x + GAME_X + ox,
            eng.player.y + GAME_Y + oy,
            self.facing,
            eng.player.vy,
            eng.player.on_ground,
            eng.time,
            self.effects,
            [(tx + GAME_X + ox, ty + GAME_Y + oy) for tx, ty in self.trail_positions],
        )

    def _draw_spike(self, screen: pygame.Surface, sx: int, sy: int, color) -> None:
        base_y = sy + TILE
        tip_y = sy + 12
        for i in range(3):
            x0 = sx + 3 + i * 11
            pts = [(x0, base_y), (x0 + 5, tip_y), (x0 + 10, base_y)]
            pygame.draw.polygon(screen, color, pts)
            pygame.draw.polygon(screen, C.OVERLAY, pts, 1)

    def _draw_crumble(self, screen: pygame.Surface, sx: int, sy: int, key) -> None:
        eng = self.engine
        crumbled = key in eng.crumbled
        color = (60, 50, 40) if crumbled else C.CRUMBLE
        pygame.draw.rect(screen, color, (sx + 1, sy + 1, TILE - 2, TILE - 2))
        if crumbled:
            return
        pygame.draw.line(screen, C.CRUMBLE_CRACK, (sx + 6, sy + 6), (sx + 18, sy + 20), 2)
        pygame.draw.line(screen, C.CRUMBLE_CRACK, (sx + 28, sy + 8), (sx + 16, sy + 28), 2)
        pygame.draw.line(screen, C.CRUMBLE_CRACK, (sx + 18, sy + 20), (sx + 30, sy + 30), 2)
        if key in eng.crumble_timers:
            pygame.draw.rect(screen, C.DANGER, (sx + 1, sy + 1, TILE - 2, TILE - 2), 2)

    def _draw_goal(self, screen: pygame.Surface, sx: int, sy: int) -> None:
        import math

        t = self.engine.time
        glow = 0.6 + 0.4 * (0.5 + 0.5 * math.sin(t * 4))
        inner = tuple(int(c * glow) for c in C.GOAL)
        pygame.draw.rect(screen, inner, (sx + 6, sy + 4, TILE - 12, TILE - 8), border_radius=4)
        pygame.draw.rect(screen, C.GOAL_GLOW, (sx + 6, sy + 4, TILE - 12, TILE - 8), 2, border_radius=4)

    def _draw_hazard(self, screen: pygame.Surface, h, ox: int = 0, oy: int = 0) -> None:
        gx, gy = GAME_X + ox, GAME_Y + oy
        if isinstance(h, HiddenSpike):
            if h.revealed:
                self._draw_spike(screen, gx + h.cx * TILE, gy + h.cy * TILE, C.HIDDEN_SPIKE)
        elif isinstance(h, Laser):
            self._draw_laser(screen, h, gx, gy)
        elif isinstance(h, Blade):
            self._draw_blade(screen, h, gx, gy)

    def _draw_laser(self, screen: pygame.Surface, h: Laser, gx: int, gy: int) -> None:
        ex, ey = gx + h.cx * TILE, gy + h.cy * TILE
        pygame.draw.rect(screen, C.LASER_EMIT, (ex + 8, ey + 8, TILE - 16, TILE - 16))
        if not h.revealed:
            return
        on = h.is_on(self.engine.time)
        dx, dy = {"right": (1, 0), "left": (-1, 0), "up": (0, -1), "down": (0, 1)}[h.direction]
        for i in range(1, h.length + 1):
            bx = ex + dx * i * TILE
            by = ey + dy * i * TILE
            if on:
                s = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
                s.fill((255, 70, 70, 170))
                screen.blit(s, (bx, by))
                pygame.draw.rect(screen, (255, 200, 200), (bx, by, TILE, TILE), 1)
            else:
                pygame.draw.rect(screen, C.LASER_OFF, (bx + 2, by + 2, TILE - 4, TILE - 4), 1)

    def _draw_blade(self, screen: pygame.Surface, h: Blade, gx: int, gy: int) -> None:
        import math

        x, y = h.pos(self.engine.time)
        cx = gx + x + TILE / 2
        cy = gy + y + TILE / 2
        r = TILE / 2 - 4
        ang = self.engine.time * 10
        pygame.draw.circle(screen, C.BLADE, (int(cx), int(cy)), int(r), 3)
        for k in range(4):
            a = ang + k * (math.pi / 2)
            p = (cx + math.cos(a) * r, cy + math.sin(a) * r)
            q = (cx - math.cos(a) * r, cy - math.sin(a) * r)
            pygame.draw.line(screen, C.BLADE, p, q, 3)
        pygame.draw.circle(screen, C.BLADE_HUB, (int(cx), int(cy)), 4)

    def _draw_panel(self, screen: pygame.Surface) -> None:
        eng = self.engine
        rect = pygame.Rect(PANEL_X, GAME_Y, PANEL_W, GAME_H)
        pygame.draw.rect(screen, C.PANEL, rect, border_radius=8)
        pygame.draw.rect(screen, C.PANEL_EDGE, rect, 2, border_radius=8)
        title = self.fonts["h"].render("Lessons Learned", True, C.ACCENT)
        screen.blit(title, (PANEL_X + 14, GAME_Y + 12))
        sub = self.fonts["small"].render(
            f"{eng.lessons_revealed}/{len(eng.level.lessons)} revealed", True, C.DIM
        )
        screen.blit(sub, (PANEL_X + 14, GAME_Y + 40))
        y = GAME_Y + 70
        max_w = PANEL_W - 28
        if not eng.lesson_texts():
            line = self.fonts["body"].render("Nothing yet. Die to learn.", True, C.DIM)
            screen.blit(line, (PANEL_X + 14, y))
            return
        for i, text in enumerate(eng.lesson_texts()):
            num = self.fonts["body"].render(f"{i + 1}.", True, C.ACCENT)
            screen.blit(num, (PANEL_X + 14, y))
            for ln in wrap_text(text, self.fonts["body"], max_w - 22)[:4]:
                screen.blit(self.fonts["body"].render(ln, True, C.TEXT), (PANEL_X + 36, y))
                y += 22
            y += 6
            if y > GAME_Y + GAME_H - 30:
                more = self.fonts["small"].render("…", True, C.DIM)
                screen.blit(more, (PANEL_X + 14, y))
                break
```

- [ ] **Step 4: Run tests and lint**

Run: `pytest -v && ruff check .`
Expected: 26 pass, lint clean.

Run: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy MORTAL_HEADLESS=1 python -c "from mortal_lessons.scenes.base import SceneManager; print('Scene imports OK')"` should not error.

- [ ] **Step 5: Commit**

```bash
git add mortal_lessons/render/effects.py mortal_lessons/render/sprites.py mortal_lessons/scenes/play.py
git commit -m "feat: EffectsManager, animated player sprite, PlayScene

Co-Authored-By: Kimi <noreply@moonshot.cn>"
```

---

### Task 5: Implement Overlay Scenes (Death, Win, Pause, Complete)

**Files:**
- Create: `mortal_lessons/scenes/overlays.py`

**Interfaces:**
- Consumes: `Scene`, `SceneManager`, `C`, `make_fonts()`, `wrap_text`, `PlayScene`
- Produces: `DeathScene`, `WinScene`, `PauseScene`, `CompleteScene`

- [ ] **Step 1: Implement overlay scenes**

Create `mortal_lessons/scenes/overlays.py`:
```python
"""Overlay scenes: DeathScene, WinScene, PauseScene, CompleteScene."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pygame

from mortal_lessons.render.hud import make_fonts, wrap_text
from mortal_lessons.render.palette import C
from mortal_lessons.scenes.base import Scene, SceneManager

if TYPE_CHECKING:
    from mortal_lessons.scenes.play import PlayScene


def _center_box(screen: pygame.Surface, w: int, h: int) -> pygame.Rect:
    sw, sh = screen.get_size()
    return pygame.Rect((sw - w) // 2, (sh - h) // 2, w, h)


class DeathScene(Scene):
    transparent = True

    def __init__(self, manager: SceneManager, play_scene: PlayScene) -> None:
        self.manager = manager
        self.play_scene = play_scene
        self.fonts = play_scene.fonts
        self.timer = 0.0

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.running = False
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self.manager.pop()
                self.play_scene.engine.resume()

    def update(self, dt: float) -> None:
        self.timer += dt
        # Allow the effects to continue running beneath us
        self.play_scene.effects.update(dt)

    def draw(self, screen: pygame.Surface) -> None:
        eng = self.play_scene.engine
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        screen.blit(veil, (0, 0))
        box = _center_box(screen, 620, 220)
        pygame.draw.rect(screen, C.PANEL, box, border_radius=10)
        pygame.draw.rect(screen, C.DANGER, box, 3, border_radius=10)
        head = self.fonts["h"].render(
            "LESSON LEARNED" if eng.last_lesson is not None else "NO NEW LESSON",
            True, C.DANGER,
        )
        screen.blit(head, head.get_rect(center=(box.centerx, box.top + 34)))
        if eng.last_lesson is not None:
            text = eng.last_lesson.text
        else:
            text = "You already know every lesson this room can teach. Now trust what you know."
        y = box.top + 70
        for ln in wrap_text(text, self.fonts["lesson"], box.w - 40)[:4]:
            r = self.fonts["lesson"].render(ln, True, C.TEXT)
            screen.blit(r, r.get_rect(center=(box.centerx, y)))
            y += 30
        hint = self.fonts["body"].render("Press SPACE to rise again", True, C.DIM)
        screen.blit(hint, hint.get_rect(center=(box.centerx, box.bottom - 26)))


class WinScene(Scene):
    transparent = True

    def __init__(self, manager: SceneManager, play_scene: PlayScene) -> None:
        self.manager = manager
        self.play_scene = play_scene
        self.fonts = play_scene.fonts

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.running = False
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self.manager.pop()
                self.play_scene.advance_room()

    def update(self, dt: float) -> None:
        self.play_scene.effects.update(dt)

    def draw(self, screen: pygame.Surface) -> None:
        eng = self.play_scene.engine
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        screen.blit(veil, (0, 0))
        box = _center_box(screen, 560, 220)
        pygame.draw.rect(screen, C.PANEL, box, border_radius=10)
        pygame.draw.rect(screen, C.GOOD, box, 3, border_radius=10)
        head = self.fonts["big"].render("ROOM CLEARED", True, C.GOOD)
        screen.blit(head, head.get_rect(center=(box.centerx, box.top + 50)))
        line = self.fonts["h"].render(
            f"Crossed with {eng.deaths} death{'s' if eng.deaths != 1 else ''}.",
            True, C.TEXT,
        )
        screen.blit(line, line.get_rect(center=(box.centerx, box.top + 105)))
        hint = self.fonts["body"].render("Press SPACE for the next room", True, C.DIM)
        screen.blit(hint, hint.get_rect(center=(box.centerx, box.bottom - 30)))


class PauseScene(Scene):
    transparent = True

    def __init__(self, manager: SceneManager) -> None:
        self.manager = manager
        self.fonts = make_fonts()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.running = False
            elif event.key == pygame.K_p:
                self.manager.pop()
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                self.manager.pop()

    def update(self, dt: float) -> None:
        pass  # Paused — nothing updates

    def draw(self, screen: pygame.Surface) -> None:
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        screen.blit(veil, (0, 0))
        sw, sh = screen.get_size()
        head = self.fonts["big"].render("PAUSED", True, C.TEXT)
        screen.blit(head, head.get_rect(center=(sw // 2, sh // 2)))
        hint = self.fonts["body"].render("Press P to resume", True, C.DIM)
        screen.blit(hint, hint.get_rect(center=(sw // 2, sh // 2 + 40)))


class CompleteScene(Scene):
    def __init__(self, manager: SceneManager) -> None:
        self.manager = manager
        self.fonts = make_fonts()

    def handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.manager.running = False
            elif event.key in (pygame.K_SPACE, pygame.K_RETURN):
                from mortal_lessons.scenes.title import TitleScene

                self.manager.replace(TitleScene(self.manager))

    def update(self, dt: float) -> None:
        pass

    def draw(self, screen: pygame.Surface) -> None:
        screen.fill(C.BG)
        veil = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 180))
        screen.blit(veil, (0, 0))
        sw, sh = screen.get_size()
        head = self.fonts["title"].render("YOU HAVE MASTERED MORTAL LESSONS", True, C.GOOD)
        screen.blit(head, head.get_rect(center=(sw // 2, sh // 2 - 30)))
        sub = self.fonts["h"].render("Every failure was a teacher. Press SPACE to return.", True, C.DIM)
        screen.blit(sub, sub.get_rect(center=(sw // 2, sh // 2 + 30)))
```

- [ ] **Step 2: Run tests and lint**

Run: `pytest -v && ruff check .`
Expected: 26 pass, lint clean.

- [ ] **Step 3: Commit**

```bash
git add mortal_lessons/scenes/overlays.py
git commit -m "feat: add DeathScene, WinScene, PauseScene, CompleteScene overlays

Co-Authored-By: Kimi <noreply@moonshot.cn>"
```

---

### Task 6: Replace game.py Entry Point

**Files:**
- Modify: `mortal_lessons/game.py` (complete rewrite — now just entry point)

**Interfaces:**
- Consumes: `SceneManager` from `scenes.base`, `TitleScene` from `scenes.title`, `WIN_W`, `WIN_H` from `scenes.play`
- Produces: `main()` — creates display, pushes TitleScene, runs SceneManager

- [ ] **Step 1: Replace game.py**

Replace the entire contents of `mortal_lessons/game.py` with:
```python
"""Entry point for Mortal Lessons.

This module is intentionally thin: it creates the display, pushes the
initial scene, and runs the scene manager loop. All game rules live in
core.py; all rendering lives in render/ and scenes/.
"""

from __future__ import annotations

import os

import pygame

from mortal_lessons.scenes.base import SceneManager
from mortal_lessons.scenes.play import WIN_H, WIN_W
from mortal_lessons.scenes.title import TitleScene


def main() -> None:
    pygame.init()
    headless = bool(os.environ.get("MORTAL_HEADLESS")) or os.environ.get("SDL_VIDEODRIVER") == "dummy"
    screen = pygame.display.set_mode((WIN_W, WIN_H))
    pygame.display.set_caption("Mortal Lessons — die, learn, repeat")
    manager = SceneManager(screen, headless=headless)
    manager.push(TitleScene(manager))
    manager.run()
    pygame.quit()


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run all verification**

Run: `pytest -v`
Expected: All 26 tests pass.

Run: `ruff check .`
Expected: All checks passed.

Run: `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy MORTAL_HEADLESS=1 python -m mortal_lessons; echo "EXIT: $?"`
Expected: Clean exit, `EXIT: 0`

- [ ] **Step 3: Commit**

```bash
git add mortal_lessons/game.py
git commit -m "refactor: replace monolithic Game class with scene-based entry point

game.py is now ~30 lines: creates display, pushes TitleScene, runs
SceneManager. All gameplay logic lives in scenes/play.py with
effects, sprites, and HUD in render/.

Co-Authored-By: Kimi <noreply@moonshot.cn>"
```

---

### Task 7: Clean Up Unused Imports and Final Verification

**Files:**
- Modify: `mortal_lessons/scenes/play.py` (remove unused imports if any)

**Interfaces:**
- Consumes: everything from Tasks 1–6
- Produces: clean codebase, all checks green

- [ ] **Step 1: Run full verification suite**

```bash
pytest -v 2>&1 | tail -5
```

Expected: `26 passed in <time>`

```bash
ruff check . 2>&1
```

Expected: `All checks passed!`

```bash
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy MORTAL_HEADLESS=1 python -m mortal_lessons 2>&1; echo "EXIT: $?"
```

Expected: Clean output, `EXIT: 0`

- [ ] **Step 2: Verify file structure matches plan**

```bash
find mortal_lessons -name "*.py" | sort
```

Expected output:
```
mortal_lessons/__init__.py
mortal_lessons/__main__.py
mortal_lessons/core.py
mortal_lessons/game.py
mortal_lessons/levels.py
mortal_lessons/render/__init__.py
mortal_lessons/render/effects.py
mortal_lessons/render/hud.py
mortal_lessons/render/palette.py
mortal_lessons/render/sprites.py
mortal_lessons/scenes/__init__.py
mortal_lessons/scenes/base.py
mortal_lessons/scenes/overlays.py
mortal_lessons/scenes/play.py
mortal_lessons/scenes/title.py
```

- [ ] **Step 3: Verify old game.py is fully replaced**

```bash
wc -l mortal_lessons/game.py
```

Expected: < 35 lines (was 537)

- [ ] **Step 4: Commit any cleanup**

```bash
git add -A
git diff --cached --stat
```

If there are changes to commit:
```bash
git commit -m "chore: final cleanup for vertical slice

Co-Authored-By: Kimi <noreply@moonshot.cn>"
```

If clean, skip.

---

### What This Delivers

After all 7 tasks:
- **Scene architecture** replaces the 537-line monolithic `Game` class
- **EffectsManager** provides particles, screen shake, flash, freeze-frame
- **Player sprite** has squash/stretch, smooth eye tracking, idle bob, and motion trail
- **Death sequence** has freeze-frame (120ms), red flash with ease-out, screen shake (0.6), 12–16 particle burst
- **Jump/land** has dust particles, small screen shake on landing
- **All existing gameplay** (title → play → death → resume → win → next room → complete) works identically
- **26/26 tests pass**, **lint clean**, **headless smoke test works**
</content>
