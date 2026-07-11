"""Pygame front-end for Mortal Lessons.

This module is intentionally thin: it owns only input, drawing and the game loop.
Every rule (physics, hazards, lesson progression, win/death) lives in core.py.
"""

from __future__ import annotations

import copy
import math
import os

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
)
from mortal_lessons.levels import LEVELS, ROOM_H, ROOM_W

# --- layout ------------------------------------------------------------------

GAME_X, GAME_Y = 16, 56
GAME_W, GAME_H = ROOM_W * TILE, ROOM_H * TILE
PANEL_X = GAME_X + GAME_W + 16
PANEL_W = 280
WIN_W = PANEL_X + PANEL_W + 16
WIN_H = GAME_Y + GAME_H + 40

# --- palette -----------------------------------------------------------------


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


# --- text helpers ------------------------------------------------------------


def wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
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


# --- font helpers (pygame.font fallback to pygame.freetype) ------------------


class _FTFontWrapper:
    """Wraps a pygame.freetype.Font to match the pygame.font.Font API."""

    def __init__(self, ft_font) -> None:
        self._f = ft_font

    def render(self, text, antialias, color):
        surf, _ = self._f.render(text, fgcolor=color)
        return surf

    def size(self, text):
        return self._f.get_rect(text).size


def _make_font(name: str, size: int, bold: bool = False):
    """Create a font, trying pygame.font first, then pygame.freetype."""
    try:
        f = pygame.font.SysFont(name, size, bold=bold)
        f.render("test", True, (0, 0, 0))
        return f
    except Exception:
        import pygame.freetype as ft

        return _FTFontWrapper(ft.SysFont(name, size, bold=bold))


# --- the game ----------------------------------------------------------------


class Game:
    def __init__(self, headless: bool = False) -> None:
        self.headless = headless
        self.screen = pygame.display.set_mode((WIN_W, WIN_H))
        pygame.display.set_caption("Mortal Lessons — die, learn, repeat")
        self.fonts = {
            "title": _make_font("Arial,DejaVu Sans", 40, bold=True),
            "h": _make_font("Arial,DejaVu Sans", 22, bold=True),
            "body": _make_font("Arial,DejaVu Sans", 17),
            "small": _make_font("Arial,DejaVu Sans", 14),
            "lesson": _make_font("Arial,DejaVu Sans", 20, bold=True),
            "big": _make_font("Arial,DejaVu Sans", 30, bold=True),
        }
        self.state = "title"
        self.levels: list = []
        self.idx = 0
        self.engine: Engine | None = None
        self.facing = 1
        self.paused = False
        self.flash = 0.0  # death flash timer
        self.running = True
        self.frames = 0

    # -- run lifecycle --------------------------------------------------------

    def start_run(self) -> None:
        self.levels = copy.deepcopy(LEVELS)
        self.idx = 0
        self.load_room(0)
        self.state = "playing"

    def load_room(self, idx: int) -> None:
        self.idx = idx
        self.engine = Engine.for_level(self.levels[idx])
        self.facing = 1
        self.flash = 0.0

    def advance_room(self) -> None:
        if self.idx + 1 >= len(self.levels):
            self.state = "complete"
        else:
            self.load_room(self.idx + 1)

    # -- main loop ------------------------------------------------------------

    def run(self) -> None:
        clock = pygame.time.Clock()
        while self.running:
            dt = min(clock.tick(60) / 1000.0, 1 / 30)
            jump, reset, skip, pause, advance = self.handle_events()
            if reset and self.engine and self.engine.status.value == "playing":
                self.engine.reset_room()
            if skip and self.engine and self.engine.all_lessons_revealed():
                self.advance_room()
            if pause and self.state == "playing":
                self.paused = not self.paused
            self.update(dt, jump, advance)
            self.draw()
            self.frames += 1
            if self.headless and self.frames > 120:
                self.running = False
        pygame.quit()

    def handle_events(self):
        jump = reset = skip = pause = advance = False
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN:
                k = e.key
                if k == pygame.K_ESCAPE:
                    self.running = False
                elif k == pygame.K_p and self.state == "playing":
                    pause = True
                elif k == pygame.K_r and self.state == "playing":
                    reset = True
                elif k == pygame.K_n and self.state == "playing":
                    skip = True
                elif k in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_UP, pygame.K_w):
                    if self.state == "title":
                        self.start_run()
                    elif self.state == "complete":
                        self.state = "title"
                    elif self.engine is not None and self.engine.status.value == "dead":
                        self.engine.resume()
                    elif self.engine is not None and self.engine.status.value == "won":
                        advance = True
                    elif self.state == "playing" and not self.paused:
                        jump = True
        return jump, reset, skip, pause, advance

    def update(self, dt: float, jump: bool, advance: bool) -> None:
        if self.flash > 0:
            self.flash = max(0.0, self.flash - dt)
        if self.state != "playing" or self.engine is None:
            return
        if self.paused:
            return
        if advance and self.engine.status.value == "won":
            self.advance_room()
            return
        if self.engine.status.value != "playing":
            return
        keys = pygame.key.get_pressed()
        move_x = (1 if keys[pygame.K_RIGHT] or keys[pygame.K_d] else 0) - (
            1 if keys[pygame.K_LEFT] or keys[pygame.K_a] else 0
        )
        if move_x != 0:
            self.facing = move_x
        before = self.engine.status.value
        self.engine.step(dt, move_x, jump)
        if before == "playing" and self.engine.status.value == "dead":
            self.flash = 0.5

    # -- drawing --------------------------------------------------------------

    def draw(self) -> None:
        self.screen.fill(C.BG)
        if self.state == "title":
            self.draw_title()
        else:
            self.draw_top_bar()
            self.draw_world()
            self.draw_panel()
            self.draw_bottom_hint()
            if self.engine is not None:
                if self.engine.status.value == "dead":
                    self.draw_death_overlay()
                elif self.engine.status.value == "won":
                    self.draw_win_overlay()
            if self.paused:
                self.draw_pause_overlay()
            if self.state == "complete":
                self.draw_complete_overlay()
        if self.flash > 0:
            a = int(160 * (self.flash / 0.5))
            s = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
            s.fill((230, 60, 60, a))
            self.screen.blit(s, (0, 0))
        pygame.display.flip()

    def draw_title(self) -> None:
        t = self.fonts["title"].render("MORTAL LESSONS", True, C.TEXT)
        self.screen.blit(t, t.get_rect(center=(WIN_W // 2, 140)))
        sub = self.fonts["h"].render("Every death teaches you something new.", True, C.ACCENT)
        self.screen.blit(sub, sub.get_rect(center=(WIN_W // 2, 190)))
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
            self.screen.blit(r, r.get_rect(center=(WIN_W // 2, y)))
            y += 30 if i != len(lines) - 1 else 40

    def draw_top_bar(self) -> None:
        assert self.engine is not None
        name = self.fonts["h"].render(self.engine.level.name, True, C.TEXT)
        self.screen.blit(name, (GAME_X, 16))
        info = (
            f"Deaths: {self.engine.deaths}   "
            f"Lessons: {self.engine.lessons_revealed}/{len(self.engine.level.lessons)}   "
            f"Room {self.idx + 1}/{len(self.levels)}"
        )
        r = self.fonts["body"].render(info, True, C.DIM)
        self.screen.blit(r, (WIN_W - 16 - r.get_width(), 22))

    def draw_bottom_hint(self) -> None:
        hint = "Arrows/WASD move · Space jump · R reset · N skip · P pause · Esc quit"
        r = self.fonts["small"].render(hint, True, C.DIM)
        self.screen.blit(r, (GAME_X, WIN_H - 24))

    def draw_world(self) -> None:
        assert self.engine is not None
        # playfield border
        pygame.draw.rect(
            self.screen, C.PANEL_EDGE, (GAME_X - 2, GAME_Y - 2, GAME_W + 4, GAME_H + 4), 2
        )
        self.screen.fill((24, 27, 38), (GAME_X, GAME_Y, GAME_W, GAME_H))
        ox, oy = GAME_X, GAME_Y
        eng = self.engine

        for cy in range(ROOM_H):
            for cx in range(ROOM_W):
                ch = eng.level.grid[cy][cx]
                sx, sy = ox + cx * TILE, oy + cy * TILE
                if ch == WALL:
                    pygame.draw.rect(self.screen, C.WALL, (sx, sy, TILE, TILE))
                    pygame.draw.rect(self.screen, C.WALL_TOP, (sx, sy, TILE, 5))
                elif ch == SPIKE:
                    self.draw_spike(sx, sy, C.SPIKE)
                elif ch == CRUMBLE:
                    self.draw_crumble(sx, sy, (cx, cy))
                elif ch == GOAL:
                    self.draw_goal(sx, sy)

        # start marker
        sx0, sy0 = eng.level.start
        pygame.draw.rect(
            self.screen,
            C.FLOOR_HINT,
            (ox + sx0 * TILE + 4, oy + sy0 * TILE + 4, TILE - 8, TILE - 8),
            2,
        )

        for h in eng.level.hazards:
            self.draw_hazard(h)

        self.draw_player()

    def draw_spike(self, sx: int, sy: int, color) -> None:
        # three triangular spikes along the bottom of the tile
        base_y = sy + TILE
        tip_y = sy + 12
        for i in range(3):
            x0 = sx + 3 + i * 11
            pts = [(x0, base_y), (x0 + 5, tip_y), (x0 + 10, base_y)]
            pygame.draw.polygon(self.screen, color, pts)
            pygame.draw.polygon(self.screen, C.OVERLAY, pts, 1)

    def draw_crumble(self, sx: int, sy: int, key) -> None:
        assert self.engine is not None
        eng = self.engine
        crumbled = key in eng.crumbled
        color = (60, 50, 40) if crumbled else C.CRUMBLE
        pygame.draw.rect(self.screen, color, (sx + 1, sy + 1, TILE - 2, TILE - 2))
        if crumbled:
            return
        # crack lines
        pygame.draw.line(self.screen, C.CRUMBLE_CRACK, (sx + 6, sy + 6), (sx + 18, sy + 20), 2)
        pygame.draw.line(self.screen, C.CRUMBLE_CRACK, (sx + 28, sy + 8), (sx + 16, sy + 28), 2)
        pygame.draw.line(self.screen, C.CRUMBLE_CRACK, (sx + 18, sy + 20), (sx + 30, sy + 30), 2)
        # shaking when about to fall
        if key in eng.crumble_timers:
            pygame.draw.rect(self.screen, C.DANGER, (sx + 1, sy + 1, TILE - 2, TILE - 2), 2)

    def draw_goal(self, sx: int, sy: int) -> None:
        assert self.engine is not None
        t = self.engine.time
        glow = 0.6 + 0.4 * (0.5 + 0.5 * math.sin(t * 4))
        inner = tuple(int(c * glow) for c in C.GOAL)
        pygame.draw.rect(self.screen, inner, (sx + 6, sy + 4, TILE - 12, TILE - 8), border_radius=4)
        pygame.draw.rect(
            self.screen, C.GOAL_GLOW, (sx + 6, sy + 4, TILE - 12, TILE - 8), 2, border_radius=4
        )

    def draw_hazard(self, h) -> None:
        if isinstance(h, HiddenSpike):
            if h.revealed:
                self.draw_spike(GAME_X + h.cx * TILE, GAME_Y + h.cy * TILE, C.HIDDEN_SPIKE)
            # unrevealed: deliberately invisible — dying to it is the lesson
        elif isinstance(h, Laser):
            self.draw_laser(h)
        elif isinstance(h, Blade):
            self.draw_blade(h)

    def draw_laser(self, h: Laser) -> None:
        ex, ey = GAME_X + h.cx * TILE, GAME_Y + h.cy * TILE
        # emitter (always visible)
        pygame.draw.rect(self.screen, C.LASER_EMIT, (ex + 8, ey + 8, TILE - 16, TILE - 16))
        if not h.revealed:
            return  # beam invisible until the lesson reveals it
        on = h.is_on(self.engine.time)  # type: ignore[union-attr]
        dx, dy = {"right": (1, 0), "left": (-1, 0), "up": (0, -1), "down": (0, 1)}[h.direction]
        for i in range(1, h.length + 1):
            bx = ex + dx * i * TILE
            by = ey + dy * i * TILE
            if on:
                s = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
                s.fill((255, 70, 70, 170))
                self.screen.blit(s, (bx, by))
                pygame.draw.rect(self.screen, (255, 200, 200), (bx, by, TILE, TILE), 1)
            else:
                pygame.draw.rect(self.screen, C.LASER_OFF, (bx + 2, by + 2, TILE - 4, TILE - 4), 1)

    def draw_blade(self, h: Blade) -> None:
        x, y = h.pos(self.engine.time)  # type: ignore[union-attr]
        cx = GAME_X + x + TILE / 2
        cy = GAME_Y + y + TILE / 2
        r = TILE / 2 - 4
        ang = self.engine.time * 10  # type: ignore[union-attr]
        pygame.draw.circle(self.screen, C.BLADE, (int(cx), int(cy)), int(r), 3)
        for k in range(4):
            a = ang + k * (math.pi / 2)
            p = (cx + math.cos(a) * r, cy + math.sin(a) * r)
            q = (cx - math.cos(a) * r, cy - math.sin(a) * r)
            pygame.draw.line(self.screen, C.BLADE, p, q, 3)
        pygame.draw.circle(self.screen, C.BLADE_HUB, (int(cx), int(cy)), 4)

    def draw_player(self) -> None:
        assert self.engine is not None
        p = self.engine.player
        x = GAME_X + p.x
        y = GAME_Y + p.y
        # body
        pygame.draw.rect(self.screen, C.PLAYER, (x, y, p.w, p.h), border_radius=6)
        pygame.draw.rect(self.screen, C.PLAYER_DARK, (x, y, p.w, p.h), 2, border_radius=6)
        # eyes (face the direction of travel)
        ex = x + (6 if self.facing > 0 else p.w - 12)
        pygame.draw.circle(self.screen, (20, 20, 30), (int(ex + 4), int(y + 9)), 2)
        pygame.draw.circle(self.screen, (20, 20, 30), (int(ex + 12), int(y + 9)), 2)

    # -- panels & overlays ----------------------------------------------------

    def draw_panel(self) -> None:
        assert self.engine is not None
        rect = pygame.Rect(PANEL_X, GAME_Y, PANEL_W, GAME_H)
        pygame.draw.rect(self.screen, C.PANEL, rect, border_radius=8)
        pygame.draw.rect(self.screen, C.PANEL_EDGE, rect, 2, border_radius=8)
        title = self.fonts["h"].render("Lessons Learned", True, C.ACCENT)
        self.screen.blit(title, (PANEL_X + 14, GAME_Y + 12))
        eng = self.engine
        sub = self.fonts["small"].render(
            f"{eng.lessons_revealed}/{len(eng.level.lessons)} revealed", True, C.DIM
        )
        self.screen.blit(sub, (PANEL_X + 14, GAME_Y + 40))

        y = GAME_Y + 70
        max_w = PANEL_W - 28
        if not eng.lesson_texts():
            line = self.fonts["body"].render("Nothing yet. Die to learn.", True, C.DIM)
            self.screen.blit(line, (PANEL_X + 14, y))
            return
        for i, text in enumerate(eng.lesson_texts()):
            num = self.fonts["body"].render(f"{i + 1}.", True, C.ACCENT)
            self.screen.blit(num, (PANEL_X + 14, y))
            for ln in wrap_text(text, self.fonts["body"], max_w - 22)[:4]:
                self.screen.blit(self.fonts["body"].render(ln, True, C.TEXT), (PANEL_X + 36, y))
                y += 22
            y += 6
            if y > GAME_Y + GAME_H - 30:
                more = self.fonts["small"].render("…", True, C.DIM)
                self.screen.blit(more, (PANEL_X + 14, y))
                break

    def _center_box(self, w: int, h: int) -> pygame.Rect:
        return pygame.Rect((WIN_W - w) // 2, (WIN_H - h) // 2, w, h)

    def draw_death_overlay(self) -> None:
        assert self.engine is not None
        eng = self.engine
        veil = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        self.screen.blit(veil, (0, 0))
        box = self._center_box(620, 220)
        pygame.draw.rect(self.screen, C.PANEL, box, border_radius=10)
        pygame.draw.rect(self.screen, C.DANGER, box, 3, border_radius=10)
        head = self.fonts["h"].render(
            "LESSON LEARNED" if eng.last_lesson is not None else "NO NEW LESSON", True, C.DANGER
        )
        self.screen.blit(head, head.get_rect(center=(box.centerx, box.top + 34)))
        if eng.last_lesson is not None:
            text = eng.last_lesson.text
        else:
            text = "You already know every lesson this room can teach. Now trust what you know."
        y = box.top + 70
        for ln in wrap_text(text, self.fonts["lesson"], box.w - 40)[:4]:
            r = self.fonts["lesson"].render(ln, True, C.TEXT)
            self.screen.blit(r, r.get_rect(center=(box.centerx, y)))
            y += 30
        hint = self.fonts["body"].render("Press SPACE to rise again", True, C.DIM)
        self.screen.blit(hint, hint.get_rect(center=(box.centerx, box.bottom - 26)))

    def draw_win_overlay(self) -> None:
        assert self.engine is not None
        eng = self.engine
        veil = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        self.screen.blit(veil, (0, 0))
        box = self._center_box(560, 220)
        pygame.draw.rect(self.screen, C.PANEL, box, border_radius=10)
        pygame.draw.rect(self.screen, C.GOOD, box, 3, border_radius=10)
        head = self.fonts["big"].render("ROOM CLEARED", True, C.GOOD)
        self.screen.blit(head, head.get_rect(center=(box.centerx, box.top + 50)))
        line = self.fonts["h"].render(
            f"Crossed with {eng.deaths} death{'s' if eng.deaths != 1 else ''}.", True, C.TEXT
        )
        self.screen.blit(line, line.get_rect(center=(box.centerx, box.top + 105)))
        hint = self.fonts["body"].render("Press SPACE for the next room", True, C.DIM)
        self.screen.blit(hint, hint.get_rect(center=(box.centerx, box.bottom - 30)))

    def draw_complete_overlay(self) -> None:
        veil = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 180))
        self.screen.blit(veil, (0, 0))
        head = self.fonts["title"].render("YOU HAVE MASTERED MORTAL LESSONS", True, C.GOOD)
        self.screen.blit(head, head.get_rect(center=(WIN_W // 2, WIN_H // 2 - 30)))
        sub = self.fonts["h"].render("Every failure was a teacher. Press SPACE to return.", True, C.DIM)
        self.screen.blit(sub, sub.get_rect(center=(WIN_W // 2, WIN_H // 2 + 30)))

    def draw_pause_overlay(self) -> None:
        veil = pygame.Surface((WIN_W, WIN_H), pygame.SRCALPHA)
        veil.fill((0, 0, 0, 150))
        self.screen.blit(veil, (0, 0))
        head = self.fonts["big"].render("PAUSED", True, C.TEXT)
        self.screen.blit(head, head.get_rect(center=(WIN_W // 2, WIN_H // 2)))
        hint = self.fonts["body"].render("Press P to resume", True, C.DIM)
        self.screen.blit(hint, hint.get_rect(center=(WIN_W // 2, WIN_H // 2 + 40)))


def main() -> None:
    pygame.init()
    headless = bool(os.environ.get("MORTAL_HEADLESS"))
    Game(headless=headless).run()


if __name__ == "__main__":
    main()
