# Mortal Lessons

A 2D puzzle-platformer built with **Python** and **Pygame** (no other third-party
libraries) where **failure always teaches you something new**.

Each room is a single screen filled with hazards — some visible, some hidden, some
following rules you can't yet see. When you die, the game reveals **one new lesson**
about that room: where a hidden spike is buried, the exact period of a laser, the
patrol range of a blade. You master a room by dying enough times to learn every one
of its secrets, then crossing it without a single death.

> Die. Learn. Repeat — until you no longer need to repeat.

## Controls

- **Left / Right** or **A / D** — move
- **Space** or **Up** or **W** — jump
- **R** — reset the current room
- **N** — skip to the next room (after you've learned all its lessons)
- **P** — pause
- **ESC** — quit

## Install & Run

```bash
cd mortal-lessons
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m mortal_lessons          # play the game
```

## Develop

```bash
pip install -r requirements.txt        # includes pytest + ruff
pytest                                 # run the core-logic tests
ruff check .                           # lint
```

The pure game logic (physics, hazards, lesson progression, win/death rules) lives in
`mortal_lessons/core.py` and is fully unit-tested with no Pygame dependency. The
Pygame layer in `mortal_lessons/game.py` is a thin shell for rendering and input.

## Design

- **Failure is the teacher.** Every death reveals a lesson you have not yet seen for
  the current room, in a deliberate order. Once all of a room's lessons are known, it
  becomes winnable through care alone.
- **Hidden does not mean harmless.** A hidden spike will kill you — that *is* the
  lesson. Only after dying to it (or learning of it) does it become visible.
- **Knowledge accumulates.** A side panel lists every lesson learned for the current
  room, so your deaths leave a permanent record of what you now know.

## License

MIT
