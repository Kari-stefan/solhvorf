"""Útilegumaður: skytta (kafli 11). Idle → Reposition → Windup → Attack → Recover.

Heldur range_min–range_max frá Sunnu, miðar í windup_ms (rauð brotalína sem
fylgir henni í lock_ms og verður svo heil) og kastar steini á proj_speed.
"""

import pygame
from pygame.math import Vector2

from ...combat.collision import raycast_wall
from ...config import COLORS, PALETTE
from .base import Enemy

RECOVER_MS = 300            # stutt hlé eftir kast, svo aftur í reposition
STONE_RADIUS = 3            # radíus steinsins (px)
STONE_COLOR = PALETTE["g"]
AIM_DASH_PX = 4             # brotalína: 4 px strik ...
AIM_GAP_PX = 3              # ... og 3 px bil
AIM_LINE_WIDTH = 1


class Utilegumadur(Enemy):
    enemy_id = "utilegumadur"
    chase_state = "reposition"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.cooldown_left_ms = 0.0
        self.aim_dir = Vector2(1, 0)

    @property
    def aim_locked(self):
        return self.fsm.state == "windup" and self.fsm.elapsed(self.cfg["lock_ms"])

    def update(self, dt):
        if not self.dead:
            self.cooldown_left_ms = max(0.0, self.cooldown_left_ms - dt * 1000.0)
        super().update(dt)

    def _aim_at_player(self):
        p = self.player
        if p is None:
            return
        d = p.pos - self.pos
        if d.length_squared() > 0:
            self.aim_dir = d.normalize()

    # ── Stöður ────────────────────────────────────
    def state_reposition(self, dt):
        p = self.player
        if p is None:
            return
        cfg = self.cfg
        d = self.dist_to(p)
        los = self.has_los(p)
        if d < cfg["flee_dist"]:
            self.move_dir(self.away_from_player(), dt, self.speed)
        elif not los or d > cfg["range_max"]:
            self.steer_to(p, dt)
        elif d < cfg["range_min"]:
            self.move_dir(self.away_from_player(), dt, self.speed)
        elif self.cooldown_left_ms <= 0 and self.player_alive():
            self.fsm.set_state("windup")

    def enter_windup(self):
        self.emit_telegraph()
        self._aim_at_player()

    def state_windup(self, dt):
        if not self.fsm.elapsed(self.cfg["lock_ms"]):
            self._aim_at_player()
        if self.fsm.elapsed(self.cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def enter_attack(self):
        cfg = self.cfg
        spawn = getattr(self.world, "spawn_projectile", None)
        if spawn is not None:
            spawn(pos=Vector2(self.pos), velocity=self.aim_dir * cfg["proj_speed"],
                  damage=cfg["damage"], owner="enemy", radius=STONE_RADIUS,
                  max_range=cfg["proj_range"], source=self, color=STONE_COLOR)
        self.cooldown_left_ms = float(cfg["cooldown_ms"])

    def state_attack(self, dt):
        self.fsm.set_state("recover")

    def state_recover(self, dt):
        if self.fsm.elapsed(RECOVER_MS):
            self.fsm.set_state(self.chase_state)

    # ── Teikning ──────────────────────────────────
    def aim_line(self):
        """(upphaf, endir) miðunarlínunnar; stöðvast við vegg."""
        p0 = Vector2(self.pos)
        p1 = p0 + self.aim_dir * self.cfg["proj_range"]
        hit = raycast_wall(self._is_wall, p0, p1)
        return p0, (Vector2(hit) if hit is not None else p1)

    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if self.dead or self.fsm.state != "windup" or not self.seen():
            return
        p0, p1 = self.aim_line()
        rp = self.render_pos(alpha)
        p1 = p1 + (rp - self.pos)
        p0 = rp
        color = pygame.Color(COLORS["danger"])
        a = (p0.x - cam[0], p0.y - cam[1])
        b = (p1.x - cam[0], p1.y - cam[1])
        if self.aim_locked:
            pygame.draw.line(surf, color, a, b, AIM_LINE_WIDTH)
            return
        d = Vector2(b) - Vector2(a)
        length = d.length()
        if length <= 0:
            return
        u = d / length
        t = 0.0
        period = AIM_DASH_PX + AIM_GAP_PX
        while t < length:
            s = Vector2(a) + u * t
            e = Vector2(a) + u * min(length, t + AIM_DASH_PX)
            pygame.draw.line(surf, color, s, e, AIM_LINE_WIDTH)
            t += period
