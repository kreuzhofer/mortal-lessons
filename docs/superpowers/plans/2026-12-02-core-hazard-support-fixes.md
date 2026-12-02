# Core Hazard and Support Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Make zero/negative-period blades stationary and recognize crumble tiles beneath any horizontally overlapped part of a grounded player.

**Architecture:** Add small targeted guards in the existing pure-logic `core.py`; do not introduce new types or refactor rendering. Development occurs in a new worktree branched from `origin/main`, with only the relevant portions of the existing local fixes reapplied.

**Tech Stack:** Python 3.10+, pytest, Ruff

**Spec:** `docs/superpowers/specs/2026-12-02-core-hazard-support-fixes-design.md`

## Global Constraints

- Keep all game rules in `mortal_lessons/core.py` and tests in `tests/test_core.py`.
- Use test-driven development for each behavioral fix: write a focused failing test, observe it fail, implement, then observe it pass.
- Preserve `Blade.pos(self, t: float) -> tuple[float, float]` and `Engine._support_tile(self) -> tuple[int, int] | None`.
- Do not copy the local `game.py` changes; the merged branch already contains their equivalents.
- Do not alter the existing dirty `main` checkout or its unrelated untracked files.
- Work natively in this session; no subagent is needed for these two closely scoped core changes.
- Verification must finish with `pytest` and `.venv/bin/ruff check .` passing in the new worktree.

## Review Focus

- Zero and negative periods must not use modulo/division; both blade axes must remain at their origins. Task 1 pins zero and negative periods as separate cases and checks the existing nonzero patrol test.
- A crumble tile to either the left or right of the player's center must start its timer. Task 2 exercises both orientations with separate cases.
- Exact edge contact alone must not activate a neighboring crumble tile. Task 2 adds an exclusive-right-edge regression test.
- Airborne and out-of-bounds support positions must remain unsupported. Task 2 adds vertical-boundary and airborne guards around the new horizontal scan.
- Ordinary positive-period blades must continue their existing triangle-wave patrol. Task 1 runs the existing oscillation test alongside the new cases.

---

### Task 1: Stationary Blades for Nonpositive Periods

**Files:**
- Modify: `mortal_lessons/core.py` in `Blade.pos`
- Modify: `tests/test_core.py` in the blade-patrol section
- Add: `docs/superpowers/specs/2026-12-02-core-hazard-support-fixes-design.md`
- Add: `docs/superpowers/plans/2026-12-02-core-hazard-support-fixes.md`

**Interfaces:**
- Consumes: `Blade(id: str, axis: str, cx0: int, cy0: int, span: int, period: float, phase: float = 0.0, revealed: bool = True)` and `TILE = 36`.
- Produces: An unchanged `Blade.pos(self, t: float) -> tuple[float, float]` signature with defined origin-position behavior when `period <= 0`.

- [x] **Step 1: Write the failing stationary-blade tests**

Import `pytest` in `tests/test_core.py`. Under `# --- blade patrol ---`, add parameterized cases for `period in (0.0, -1.0)` and `axis in ("x", "y")`:

```python
@pytest.mark.parametrize("period", [0.0, -1.0])
@pytest.mark.parametrize("axis", ["x", "y"])
def test_blade_with_nonpositive_period_stays_at_origin(period, axis):
    blade = Blade(id="b", axis=axis, cx0=2, cy0=4, span=3, period=period, phase=0.75)
    assert blade.pos(0.5) == (2 * TILE, 4 * TILE)
```

- [x] **Step 2: Verify the new tests fail for the reproduced reason**

Run: `pytest tests/test_core.py -k nonpositive_period -v`.
Expected: Four failures, including `ZeroDivisionError` for the zero-period cases.

- [x] **Step 3: Add the nonpositive-period guard**

At the beginning of `Blade.pos`, before modulo/division, return `(self.cx0 * TILE, self.cy0 * TILE)` when `self.period <= 0`. Do not change the positive-period branch or its triangle-wave calculation.

- [x] **Step 4: Verify stationary and ordinary patrol behavior**

Run: `pytest tests/test_core.py -k "nonpositive_period or blade_oscillates_end_to_end" -v`.
Expected: Five passing tests (four new cases plus the existing patrol test).

- [x] **Step 5: Commit the first fix and its planning documents**

Copy the approved spec and plan into this worktree, keeping their paths under `docs/superpowers/`. Then run:

```bash
git add mortal_lessons/core.py tests/test_core.py docs/superpowers/specs/2026-12-02-core-hazard-support-fixes-design.md docs/superpowers/plans/2026-12-02-core-hazard-support-fixes.md
git commit -m "fix: keep blades stationary for nonpositive periods"
```

End the commit message with the required `Co-Authored-By` attribution.

### Task 2: Detect Every Overlapped Crumble Tile

**Files:**
- Modify: `mortal_lessons/core.py` in `Engine._support_tile`
- Modify: `tests/test_core.py` in the crumble-platform section

**Interfaces:**
- Consumes: `Engine.for_level(Level(...))`, `Engine.step(dt: float, move_x: int, jump: bool) -> None`, the `eng.player` rectangle, and the `CRUMBLE = "C"` grid representation.
- Produces: `_support_tile()` checks every horizontally overlapped in-bounds tile using `_resolve_y()`'s `1e-6` overlap epsilon, returning the first intact crumble tile from the left, otherwise the in-bounds center tile.

- [x] **Step 1: Add focused overlap and support-boundary tests**

Under `# --- crumble platforms ---`, build the six-row `BASIC`-style grid with `S` at `(1, 4)`, `G` at `(8, 4)`, and a parameterized row-5 floor. Place the player with its feet at `5 * TILE`, set `on_ground = True`, and step for `1 / 60` second without input.

```python
@pytest.mark.parametrize(
    "floor, player_x",
    [
        ("###CC#####", 3 * TILE - 18),  # center over solid tile 2; right edge overlaps C3
        ("###C######", 4 * TILE - 6),   # center over solid tile 4; left edge overlaps C3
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
```

Construct the grid with the parameterized floor before `make_level`, so `Level.__post_init__` parses the final layout.

Add these two unaffected-behavior tests using the same grid-before-construction approach:

```python
def test_crumble_does_not_start_on_exact_edge_contact():
    grid = [*BASIC[:5], "###CC#####", "##########"]
    eng = Engine.for_level(make_level(grid=grid))
    eng.player.x = 3 * TILE - eng.player.w
    eng.player.y = 5 * TILE - eng.player.h
    eng.player.on_ground = True
    eng.step(1 / 60, 0, False)
    assert (3, 5) not in eng.crumble_timers

def test_support_tile_rejects_airborne_and_out_of_bounds_players():
    eng = Engine.for_level(make_level())
    eng.player.on_ground = True
    eng.player.y = eng.rows * TILE - eng.player.h
    assert eng._support_tile() is None
    eng.player.y = 5 * TILE - eng.player.h
    eng.player.on_ground = False
    assert eng._support_tile() is None
```

- [x] **Step 2: Run the new tests and check the baseline failures**

Run: `pytest tests/test_core.py -k "crumble_starts_when_player_overlaps or exact_edge_contact or rejects_airborne" -v`.
Expected: Both overlap cases fail because the center tile is not crumble; edge-contact and unsupported-boundary tests pass unchanged.

- [x] **Step 3: Scan the complete horizontal overlap in `_support_tile`**

Keep the early return when `not p.on_ground`. Reject an out-of-bounds vertical tile before indexing the grid. Compute `cx_left = int(p.x // TILE)` and `cx_right = int((p.x + p.w - 1e-6) // TILE)`, matching `_resolve_y()`. Iterate from left to right and return the first in-bounds `CRUMBLE` tile not already in `self.crumbled`. If none is intact crumble, retain the current center-tile calculation and bounds check. Do not change `_update_crumble`, collision resolution, or timer handling.

Final-review follow-up: independent review identified collapsed-tile masking and fractional-overlap omissions. Added `test_crumble_support_advances_after_first_tile_collapses` and `test_crumble_starts_on_subpixel_overlap`; verified both failures on the old scan, each fix against its regression, and the resulting full suite of 36 passing tests. Simultaneous activation of all overlapped crumble tiles, cancellation of timers on departure, and broader parameter validation remain outside this change.

- [x] **Step 4: Verify the targeted tests and existing crumble behavior**

Run: `pytest tests/test_core.py -k "crumble or support_tile" -v`.
Expected: The four new crumble/support cases and the existing crumble timer test all pass.

- [x] **Step 5: Commit the support fix**

```bash
git add mortal_lessons/core.py tests/test_core.py
git commit -m "fix: detect crumble tiles under player overlap"
```

End the commit message with the required `Co-Authored-By` attribution.

### Task 3: Verify and Open the Pull Request

**Files:**
- Verify only; no production-code changes planned.

**Interfaces:**
- Consumes: Both commits on the new fix branch.
- Produces: One reviewable pull request targeting `main`.

- [ ] **Step 1: Run complete verification**

Run `pytest` and `.venv/bin/ruff check .` from the worktree. Use the main checkout's absolute `.venv` path for Ruff if its environment is shared. Expected: Complete pytest suite passes; Ruff reports no errors. Also run the documented headless smoke command from the worktree using the main checkout's `.venv/bin/python` and confirm exit status 0.

- [ ] **Step 2: Review the final diff and preserve unrelated work**

Run `git status --short` and `git diff origin/main --stat`. Confirm only `core.py`, `test_core.py`, and the two approved planning documents changed. The original `main` checkout must still contain its pre-existing uncommitted changes and unrelated untracked files.

- [ ] **Step 3: Push without force and create the PR**

Run `git push -u origin <fix-branch>` and create a PR targeting `main`. Include the two reproduced root causes, the behavior changes, and exact test/lint/smoke results in its description. End the PR description with the required Claude Code attribution. Do not merge or delete the branch/worktree; report the URL for review.
