# Graphical & UX Overhaul — Design Spec

**Date:** 2026-12-02
**Status:** Approved

## Goal

Take Mortal Lessons from flat-shaded prototype to a visually rich, game-feel-polished experience while keeping everything purely procedural (no external assets, all Python drawing).

## Constraints

- `core.py` and `levels.py` remain untouched except for an optional `theme: str` field on `Level`.
- All rendering stays procedural Pygame — no sprite sheets, no texture files, no font files.
- `AGENTS.md` principles hold: rules in `core.py`, IO in the rendering layer.
- All 26 existing tests must continue to pass.

## Approach: Scene-First, Effects-Incremental (Option C)

Restructure into a scene system immediately for a clean architecture, then deliver a vertical slice of game-feel improvements (player juice + death drama), then add atmosphere and lesson-reveal polish incrementally.

---

## 1. Architecture: Scene System

### Directory Structure

```
mortal_lessons/
  core.py           # untouched — pure game rules
  levels.py         # gains optional theme: str field on Level
  game.py           # entry point only: pygame.init, create SceneManager, run loop
  scenes/
    __init__.py
    base.py         # Scene ABC + SceneManager
    title.py        # TitleScene
    play.py         # PlayScene — owns Engine + EffectsManager + Renderer
    overlays.py     # DeathScene, WinScene, PauseScene, CompleteScene
  render/
    __init__.py
    sprites.py      # Animated draw functions for all entities
    effects.py      # EffectsManager: particles, shake, flash, freeze
    hud.py          # draw_top_bar, draw_panel, draw_bottom_hint, overlays
    palette.py      # Color constants (existing C class moves here)
```

### Scene Base Class

```python
class Scene(ABC):
    transparent: bool = False  # if True, scene below is also drawn

    def enter(self) -> None: ...
    def exit(self) -> None: ...
    def handle_event(self, event: pygame.event.Event) -> None: ...
    def update(self, dt: float) -> None: ...
    def draw(self, screen: pygame.Surface) -> None: ...
```

### SceneManager

Owns a stack of scenes. Dispatches:
- **Events:** top scene only (unless it declines to handle)
- **Update:** top scene only (overlays freeze gameplay beneath them)
- **Draw:** bottom-to-top, respecting the `transparent` flag (each overlay renders the scene stack below it)

### Scene Types

| Scene | transparent | Owns | Behavior |
|---|---|---|---|
| TitleScene | no | — | Static title screen, waits for SPACE |
| PlayScene | no | Engine, EffectsManager, Renderer | Main gameplay |
| DeathScene | yes | — | Overlays PlayScene; shows lesson, triggers hazard highlight |
| WinScene | yes | — | Overlays PlayScene; shows room-clear stats |
| PauseScene | yes | — | Overlays PlayScene; dim veil + "PAUSED" |
| CompleteScene | no | — | Full-screen victory message |

---

## 2. EffectsManager

Owned by PlayScene. Receives events, spawns time-based visual effects. Everything is delta-time driven.

### Effect Systems

**Screen shake** — trauma-based (0.0–1.0 amplitude, decays exponentially).
- Death: trauma 0.6
- Jump landing: trauma 0.1
- Shakes the world draw surface only, not the UI.

**Freeze-frame** — on death, stop Engine updates for 120ms. Effects continue rendering. Gives the death moment weight.

**Flash** — full-screen color flash.
- Death: red flash, ease-out quadratic fade over 0.4s.
- Win: soft white flash over 0.3s.

**Particles** — pool of (position, velocity, lifetime, color, size, gravity).
- Death burst: 12–16 particles from player position, player-colored, gravity-affected, fade over 0.6s.
- Jump dust: 3–4 particles at feet, small, scatter horizontally, fade over 0.3s.
- Landing dust: 4–6 particles at feet, slightly larger, symmetric, fade over 0.3s.
- Crumble debris: 6–8 particles from tile position, earth-toned, fall with gravity, fade over 0.5s.

**Squash/stretch** — player rect deforms based on vertical velocity.
- Rising: taller, thinner.
- Falling: wider, shorter.
- Landing: brief strong squash, springy return.
- Volume-conserving approximation.

### Tuning

All effect parameters (particle counts, shake amplitudes, squash factors, timings) live as named constants at the top of `effects.py` for easy adjustment.

---

## 3. Animated Sprites

Each entity has a draw function in `render/sprites.py` taking `(screen, state, time, x, y)`.

### Player
- Squash/stretch body from EffectsManager.
- Directional eye tracking (eyes drift toward movement direction smoothly, not snap).
- Idle bob (0.5px sine when standing still).
- Motion trail: 3 ghost rects at decreasing alpha when moving fast.

### Blades
- Motion blur: 2–3 ghost copies at previous rotation angles with decreasing alpha.
- Metallic hub gradient (dark center, bright rim).
- Patrol-path line visible after blade lesson is revealed.

### Lasers
- Active beam: gradient fill (bright center white → red edges).
- Animated energy ripples along beam direction (sin wave offsets).
- Inactive state: faint dotted outline of beam path (after reveal).
- Emitter: pulsing glow ring.

### Spikes
- Gradient fill (dark base → bright tip).
- Metallic sheen line.
- Hidden spikes: brief magenta pulse when first revealed, then settle to steady color.

### Goal
- Existing pulse plus rotating inner diamond.
- Radiating glow lines (4–6 rays from center). Portal-like feel.

### Crumble Tiles
- When timer starts: cracks widen (line thickness ramps up).
- Dust particles fall from bottom edge.
- Tile sinks 1–2px before disappearing (telegraphed destruction).
- Replaces current instant-vanish behavior.

---

## 4. Room Atmosphere (Incremental Pass)

Each level gains an optional `theme: str` field (e.g., `"cold"`, `"industrial"`, `"ethereal"`). The renderer uses this for:

- Background grid or texture pattern (procedural, themed).
- Ambient floating particles (dust motes, embers, energy sparks) drifting slowly.
- Vignette effect (radial darkening at edges) on the playfield only.
- Per-tile brightness jitter on wall tiles (seeded by grid position for consistency).

Default fallback (no theme) uses the current neutral look.

---

## 5. Lesson-Reveal Drama (Incremental Pass)

When DeathScene appears:

1. Freeze-frame holds 120ms (from vertical slice).
2. Killing hazard gets a brief highlight ring (pulsing outline in hazard color, fading over 0.8s).
3. If lesson reveals a hidden hazard: that hazard fades in from invisible with a shimmer effect during the death overlay.
4. Lesson text types out character-by-character (~40 chars/sec) instead of appearing instantly.
5. Lesson panel entry slides in from the right edge.

---

## 6. What Does NOT Change

- `core.py` physics, collision, hazard logic — untouched.
- Level layouts, hazard placement, lesson text — unchanged.
- winnability tests — all continue to pass.
- Input mapping — no new keys, no changed controls.

---

## Delivery Order

### Vertical Slice (single PR)
1. Scene system (base, manager, title, play, overlays)
2. Palette extraction
3. EffectsManager (shake, freeze, flash, particles, squash/stretch)
4. Animated player sprite (squash/stretch, eye tracking, idle bob)
5. Death sequence (freeze-frame, particle burst, shake, softer flash)

### Incremental Pass 1
6. Animated blades (motion blur, gradient hub)
7. Animated lasers (gradient beam, ripples, emitter glow)
8. Animated spikes and goal (gradients, sheen, portal)
9. Improved crumble tiles (telegraphed destruction)

### Incremental Pass 2
10. Room atmosphere (themes, ambient particles, vignette, wall variation)
11. Lesson-reveal drama (hazard highlight, shimmer reveal, typed text)
</content>
