# Mortal Lessons — agent notes

## Commands

- Run game: `python -m mortal_lessons` (after `pip install -r requirements.txt` in `.venv`)
- Tests: `pytest`
- Lint: `ruff check .`
- Headless smoke test (no display): `SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python -c "from mortal_lessons.game import main; import os; os.environ.setdefault('SDL_VIDEODRIVER','dummy'); main()"` — or `pytest` covers core logic.

## Architecture

- `mortal_lessons/core.py` — pure logic, no Pygame. `Engine`, `Level`, `Player`,
  hazard types, lesson progression, collisions. Unit-tested.
- `mortal_lessons/levels.py` — hand-authored rooms (grids + hazards + ordered lessons).
- `mortal_lessons/game.py` — Pygame rendering/input loop; thin, calls `core`.

## Principles

- Keep all game *rules* in `core.py` (testable). Keep all *IO* (drawing, input, audio)
  in `game.py`.
- Every death must reveal a NEW lesson until the room's lessons are exhausted; design
  rooms so the authored lessons are sufficient to make them winnable.
