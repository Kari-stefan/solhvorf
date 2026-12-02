"""Actor: vera með líf (kafli 20): take_damage, knockback, hit flash og stun.

Teikning (kafli 15, „Hreyfing án aukaramma“): Högg = hvíta útgáfan í
TIMING["hit_flash_ms"]; Stunned = þrjár 2 px stjörnur snúast yfir höfðinu
(emissive-lagið, svo þær sjáist í myrkri).
"""

import math

import pygame
from pygame.math import Vector2

from ..combat.collision import move_circle
from ..config import COLORS, TIMING
from .entity import Entity
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

KNOCKBACK_MS = 100          # knockback-hliðrun er farin á 100 ms
STUN_STAR_COUNT = 3
STUN_STAR_PX = 2            # 2 px stjörnur
STUN_STAR_ORBIT_PX = 5      # radíus hringsins sem stjörnurnar fara eftir
STUN_STAR_SPIN_MS = 600     # einn hringur á 600 ms
STUN_STAR_LIFT_PX = 2       # bil milli efri brúnar sprite-sins og stjarnanna
STUN_STAR_SQUASH = 0.4      # hringurinn sést á ská (sporbaugur)
STUN_STAR_COLOR = COLORS["focus"]

_TIMER_EPS = 1e-6           # tímamælir undir þessu (ms) telst búinn


def tick(value, step):
    value -= step
    return 0.0 if value <= _TIMER_EPS else value


class Actor(Entity):
    def __init__(self, pos, radius=0.0, sprite=None, max_hp=1, floor=None, bus=None):
        super().__init__(pos, radius=radius, sprite=sprite)
        self.floor = floor
        self.bus = bus
        self.max_hp = int(max_hp)
        self.hp = int(max_hp)
        self.dead = False
        self.hit_flash_ms = 0.0
        self.stun_ms = 0.0
        self._kb_vel = Vector2(0, 0)    # px/s
        self._kb_left_ms = 0.0

    # ── Eiginleikar ───────────────────────────────
    @property
    def invulnerable(self):
        return False

    @property
    def stunned(self):
        return self.stun_ms > 0

    @property
    def knockback_active(self):
        return self._kb_left_ms > 0

    # ── Aðgerðir ──────────────────────────────────
    def _emit(self, event, **data):
        if self.bus is not None:
            self.bus.emit(event, **data)

    def take_damage(self, amount, source=None):
        if self.dead or self.invulnerable or amount <= 0:
            return False
        amount = int(amount)
        self.hp = max(0, self.hp - amount)
        self.hit_flash_ms = float(TIMING["hit_flash_ms"])
        self.on_hurt(amount, source)
        if self.hp <= 0:
            self.die(source)
        return True

    def on_hurt(self, amount, source):
        """Krókur fyrir undirklasa: kallað eftir að hp lækkaði, á undan die()."""

    def apply_knockback(self, vec):
        vec = Vector2(vec)
        if vec.length_squared() <= 0:
            return
        self._kb_vel = vec / (KNOCKBACK_MS / 1000.0)
        self._kb_left_ms = float(KNOCKBACK_MS)

    def stun(self, ms):
        self.stun_ms = max(self.stun_ms, float(ms))

    def die(self, source=None):
        self.dead = True

    # ── Uppfærsla ─────────────────────────────────
    def _move_by(self, delta):
        if self.floor is not None:
            self.pos, _, _ = move_circle(self.floor.is_wall, self.pos, self.radius, delta)
        else:
            self.pos += Vector2(delta)

    def _update_knockback(self, step_ms):
        if self._kb_left_ms <= 0:
            return
        t = min(step_ms, self._kb_left_ms)
        self._move_by(self._kb_vel * (t / 1000.0))
        self._kb_left_ms = tick(self._kb_left_ms, t)

    def update(self, dt):
        super().update(dt)
        step_ms = dt * 1000.0
        self.hit_flash_ms = tick(self.hit_flash_ms, step_ms)
        self.stun_ms = tick(self.stun_ms, step_ms)
        self._update_knockback(step_ms)

    # ── Teikning ──────────────────────────────────
    def sprite_image(self):
        return Entity.assets.sprite(self.sprite, flip=self.facing == -1,
                                    white=self.hit_flash_ms > 0)

    def draw_emissive(self, surf, cam, alpha):
        if self.stunned:
            self.draw_stun_stars(surf, cam, alpha)

    def head_top(self, sx, sy):
        """Skjá-y efri brúnar sprite-sins (án útlínu)."""
        size = 2 * self.radius
        if self.sprite and Entity.assets is not None:
            size = Entity.assets.sprite_size(self.sprite)
        return sy + int(round(self.radius)) - int(size)

    def draw_stun_stars(self, surf, cam, alpha):
        sx, sy = self.screen_pos(cam, alpha)
        cy = self.head_top(sx, sy) - STUN_STAR_LIFT_PX - STUN_STAR_PX
        base = (self.anim_ms % STUN_STAR_SPIN_MS) / STUN_STAR_SPIN_MS * 2 * math.pi
        color = pygame.Color(STUN_STAR_COLOR)
        for i in range(STUN_STAR_COUNT):
            a = base + i * 2 * math.pi / STUN_STAR_COUNT
            x = sx + math.cos(a) * STUN_STAR_ORBIT_PX
            y = cy + math.sin(a) * STUN_STAR_ORBIT_PX * STUN_STAR_SQUASH
            fill_clipped(surf, color, (round(x) - STUN_STAR_PX // 2, round(y) - STUN_STAR_PX // 2,
                              STUN_STAR_PX, STUN_STAR_PX))
