# Blade and Laser Animation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the approved animated blades and lasers without changing hazard behavior or gameplay rules.

**Architecture:** Move the blade and laser drawing implementations out of `scenes/play.py` into procedural functions in `render/sprites.py`. Keep the existing scene methods as thin adapters, using `Engine.time` for animation so pause/death freezes remain intact. Reuse the shared project virtual environment for pytest, Ruff, and Pygame.

**Tech Stack:** Python 3.14, pygame-ce 2.5.7, pytest, Ruff

**Spec:** `docs/superpowers/specs/2026-12-02-graphical-ux-overhaul-design.md`, sections “Animated Sprites” and “Incremental Pass 1”; this task intentionally implements only blades and lasers.

## Global Constraints

- Do not modify `mortal_lessons/core.py`, `mortal_lessons/levels.py`, hazard hitboxes, lesson text, or input mappings.
- Do not change `Engine` or any scene's public interface.
- All animation is procedural Pygame: no asset files, fonts, or new dependencies.
- Keep colors and dimensions visually consistent with the existing `C` palette and `TILE = 36` grid.
- Use TDD for renderer behavior: watch each new test fail before its implementation, then watch it pass.
- Use a fresh isolated worktree based on `origin/main`; do not alter the older dirty checkout or the prior fix worktree's code.
- Finish with the full suite, Ruff, headless smoke test, and a real Pygame playthrough.

## Review Focus

- Zero/negative-period blades must not reintroduce modulo/division errors while sampling history. Task 1 covers both periods.
- Patrol guidance must appear only when enabled by learned room lessons, not merely because a blade is visible. Task 1 tests the opt-in path and the scene passes `lessons_revealed > 0`.
- An unrevealed laser must never expose its active beam, even though its emitter remains visible. Task 2 exercises an active but hidden laser.
- A revealed inactive laser must be dim and dashed, not resemble an energized beam. Task 2 checks its dashed border and empty center.
- Laser beam direction must match the hazard's direction, including negative-coordinate beam spans. Task 2 tests an upward beam.

---

### Task 1: Blade Motion Blur, Metallic Hub, and Patrol Path

**Files:**
- Modify: `mortal_lessons/render/sprites.py`
- Modify: `mortal_lessons/scenes/play.py` in `_draw_blade` and its imports
- Create: `tests/test_hazard_rendering.py`
- Add: `docs/superpowers/plans/2026-12-03-blade-laser-animation.md`

**Interfaces:**
- `blade_trail_samples(blade, time: float) -> list[tuple[float, float, float, int]]`: `(center_x, center_y, rotation_radians, alpha)` oldest to newest.
- `draw_blade_sprite(screen, cx: float, cy: float, angle: float, alpha: int = 255) -> None`: primitive blade with a six-ring metallic hub.
- `draw_blade(screen, blade, gx: float, gy: float, time: float, show_path: bool = False) -> None`: composed path, ghosts, and primary blade.

- [ ] **Step 1: Write failing blade-render tests**

Import `pytest`, `pygame`, `TILE`, and `Blade`, plus `mortal_lessons.render.sprites as sprites`. Use ordinary `pygame.Surface` objects filled with black; no fonts or mocks are needed. Name each test for the behavior below and assert the literal values shown:

```python
def test_blade_trail_uses_past_angles_and_increasing_alpha():
    blade = Blade(id="b", axis="x", cx0=2, cy0=4, span=3, period=2.0)
    samples = sprites.blade_trail_samples(blade, 1.04)
    assert [sample[2] for sample in samples] == pytest.approx([9.2, 9.6, 10.0])
    assert [sample[3] for sample in samples] == [25, 45, 70]
    assert samples[0][0] < samples[1][0] < samples[2][0]
```

Add one parameterized test for `period in (0.0, -1.0)`: every sampled center must remain at `(2 * TILE + TILE / 2, 4 * TILE + TILE / 2)` at time `0.5`.

Add `test_blade_hub_has_bright_outer_rim`: a 100×100 surface with `draw_blade_sprite(surface, 50, 50, 0)` must have `surface.get_at((50, 50)).r < surface.get_at((52, 50)).r`.

Add `test_blade_path_is_opt_in`: with an origin-paused blade at time zero and `cx0=1, cy0=1, span=2`, drawing with `show_path=False` leaves `(3 * TILE + TILE // 2, TILE + TILE // 2)` black; clearing and drawing with `show_path=True` makes that pixel `C.BLADE_HUB`.

- [ ] **Step 2: Watch the tests fail before implementation**

Run `pytest tests/test_hazard_rendering.py -v`. Expected: the new cases fail because the sampling and drawing functions do not exist. Existing tests remain untouched and pass.

- [ ] **Step 3: Implement blade drawing**

Use lags `(0.12, 0.08, 0.04)` with alphas `(25, 45, 70)` and rotation `time * 10`, sampling `blade.pos(max(0.0, time - lag))`. `blade.pos` is the sole patrol-position calculation; add `TILE / 2` only for drawing.

`draw_blade_sprite` draws into a small `SRCALPHA` glyph surface with the existing four spokes and radius-14 ring. Draw six overlaid hub circles, interpolating from a bright outer rim to a dark center. Draw ghosts oldest first and the opaque primary blade last.

The optional path runs along the blade's tile-center patrol axis in `C.BLADE_HUB`. Draw it before ghosts so it stays a background guide. Replace `_draw_blade`'s geometry with a call to the new composed function; pass `show_path=self.engine.lessons_revealed > 0`, since `Blade.revealed` controls visibility and all authored blades are visible, not lesson-specific.

- [ ] **Step 4: Verify and commit**

Run the focused tests and complete suite; all must pass. Run Ruff and `git diff --check`. Commit only Task 1's files as `feat: animate blade hazards`, with the required attribution.

### Task 2: Laser Gradient, Energy Ripples, and Emitter Glow

**Files:**
- Modify: `mortal_lessons/render/sprites.py`
- Modify: `mortal_lessons/scenes/play.py` in `_draw_laser` and its imports
- Modify: `tests/test_hazard_rendering.py`

**Interfaces:**
- `laser_ripple_alpha(time: float, index: int) -> int`: alpha from `int(70 + 185 * (0.5 + 0.5 * math.sin(time * 16 - index * 0.9)))`.
- `draw_laser_beam(screen, rect: pygame.Rect, direction: str, time: float) -> None`: cross-beam glow, white core, and moving energy ripples.
- `draw_laser(screen, laser, gx: float, gy: float, time: float) -> None`: knowledge-gated beam and always-visible pulsing emitter.

- [ ] **Step 1: Write failing laser-render tests**

Append focused tests to `tests/test_hazard_rendering.py`:

```python
import math


def test_laser_ripple_alpha_follows_energy_phase():
    assert sprites.laser_ripple_alpha(0.0, 0) == 162
    assert sprites.laser_ripple_alpha(math.pi / 32, 0) == 255


def test_active_laser_has_white_core_and_dim_edges():
    surface = pygame.Surface((TILE, 4 * TILE))
    surface.fill((0, 0, 0))
    sprites.draw_laser_beam(surface, pygame.Rect(0, 0, TILE, 3 * TILE), "down", 0.0)
    center = surface.get_at((18, 72))
    edge = surface.get_at((28, 72))
    assert center.r > edge.r + 80
    assert center.b > edge.b + 80
```

For `test_hidden_laser_does_not_draw_active_beam`, draw a revealed=False, direction="down", length=2, period=1 laser through `draw_laser` at time zero and assert the actual in-beam point `(18, 2 * TILE)` remains black, assert the emitter stays visible, and use a revealed=True control to confirm this point becomes bright.

For `test_hidden_laser_edge_when_revealed_beam_off` (name it `test_inactive_laser_uses_dim_dashes`), use a revealed laser with `period=1, duty=0.1` at time `0.5`; assert `(2, TILE + 2)` has `C.LASER_OFF` and `(18, 2 * TILE)` remains black.

For `test_upward_laser_draws_before_emitter`, use `cx=1, cy=3, direction="up", length=2`, time zero. Assert the beam center `(3 * TILE // 2, 2 * TILE)` is bright white and no beam fills `(3 * TILE // 2, 3 * TILE)` besides the emitter tile.

- [ ] **Step 2: Watch the laser tests fail**

Run `pytest tests/test_hazard_rendering.py -v`. Expected: new cases fail on the not-yet-existing functions, not syntax errors or fixtures. The completed blade cases stay green.

- [ ] **Step 3: Implement laser drawing and connect the scene**

Compute one full-span rectangle from the emitter and direction, excluding the emitter tile; for left/up directions, anchor its top-left at `length` tiles before the emitter.

For vertical beams, draw 21 one-pixel-wide vertical strips at offsets −10…10 around the center; swap axes for horizontal beams. Use `alpha = int(30 + 180 * (1 - abs(offset) / 10))` with `C.LASER_ON`. Space energy marks along the span using `laser_ripple_alpha`, then draw the white core last.

Retain the red emitter rectangle, adding its pulsing low-alpha ring. Hidden lasers draw only the emitter. Revealed active lasers draw the new beam; revealed inactive beams draw only a dim dashed rect inset two pixels, using four-pixel dashes separated by six-pixel gaps. No beam depends on `Laser.is_on()` being modified.

Replace `_draw_laser`'s geometry with `draw_laser(screen, h, gx, gy, self.engine.time)`. Keep the emitter's knowledge-independent visibility and existing hazard logic unchanged.

- [ ] **Step 4: Verify and commit**

Run both renderer tests and the complete suite. Run Ruff and `git diff --check`. Commit as `feat: animate laser hazards`, with required attribution.

### Task 3: Visual Verification and Pull Request

- [ ] **Step 1: Verify the complete branch**

Run `pytest`, `ruff check .`, and the headless smoke command from the worktree. Expected: 47 total tests pass, Ruff reports no errors, and the smoke test exits zero. Check `git diff --check` and a clean status.

- [ ] **Step 2: Inspect the real game**

Launch the actual PR worktree with Pygame. Capture title/gameplay frames and use keyboard input to reach Room 3 and Room 4 using known lessons/death progression. Inspect an active and inactive laser, ghosted blade motion, and the patrol path after the first blade-room lesson. Confirm the original-looking player and lesson overlays still render and no new input or collision behavior appears.

If GUI automation is unavailable, state that limitation; do not substitute a startup-only check for the visual assertion without disclosing it.

- [ ] **Step 3: Review and open the PR**

Request an independent whole-branch review, address any player-visible correctness issue with RED→GREEN verification, then push the feature branch without force and create a PR targeting `main`. Include the exact verification and live-play observations. Do not merge automatically; leave the feature worktree available for feedback.
