# Core Hazard and Support Fixes — Design Spec

**Date:** 2026-12-02
**Status:** Approved

## Intent

Preserve the two outstanding local core fixes in a small, tested PR based on the merged graphical UX work. These are correctness fixes, not part of the next visual-effects pass.

## Reproduced Problems

- `Blade.pos()` evaluates `((t + phase) % period) / period` unconditionally. With a zero period it raises `ZeroDivisionError`; a negative period also has no meaningful patrol cycle.
- `_resolve_y()` supports a player using any horizontally overlapped solid tile, but `_support_tile()` examines only the center tile. A player standing partly on a crumble tile can therefore remain supported without starting that tile's timer.

## Goals

- A blade with a zero or negative period remains at `(cx0 * TILE, cy0 * TILE)` regardless of time, phase, span, or axis, matching the stationary interpretation of a missing patrol cycle.
- A grounded player whose rectangle overlaps a crumble tile starts that tile's timer, even when the player's center lies over an adjacent solid tile.
- Check every overlapped tile from left to right, matching `_resolve_y()`; use the first intact crumble tile, ignoring collapsed coordinates so surviving support can arm, otherwise retain the center-tile fallback.
- Match `_resolve_y()`'s `1e-6` overlap epsilon so fractional support is detected while exact edge contact is not.
- Keep all methods' existing public signatures and behavior for ordinary patrolling, solid ground, airborne players, and out-of-bounds support positions.

## Approach

Use the existing local fixes as the implementation direction, but reapply only the two core changes to a fresh branch from `origin/main`. Add focused tests first and verify that they fail before each corresponding implementation change. The existing `Laser.is_on()` nonpositive-period guard and `_resolve_y()` horizontal coverage establish the relevant patterns.

## Non-goals

- No graphical, level-layout, lesson, input, physics-tuning, or unrelated installation-file changes.
- No validation framework or broader collision refactor.
- No merging the new PR without a separate user decision.

## Constraints

- Game rules remain in `mortal_lessons/core.py`; tests remain in `tests/test_core.py`.
- Leave the existing dirty `main` checkout untouched, including `.claude/` and `install.sh`.
- Run the complete test suite and Ruff before opening the PR.
