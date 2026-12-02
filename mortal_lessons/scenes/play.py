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
)
from mortal_lessons.levels import LEVELS, ROOM_H, ROOM_W
from mortal_lessons.render.effects import FREEZE_ON_DEATH, EffectsManager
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
            screen,
            C.FLOOR_HINT,
            (gx + sx0 * TILE + 4, gy + sy0 * TILE + 4, TILE - 8, TILE - 8),
            2,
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
        pygame.draw.rect(
            screen, C.GOAL_GLOW, (sx + 6, sy + 4, TILE - 12, TILE - 8), 2, border_radius=4
        )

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
