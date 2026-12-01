"""Skoffín: augnaráð (kafli 11, „Biome 2: Íshellar“). Idle → Windup → Attack → Recover (Blinded).

Situr kyrrt. Þegar Sunna er innan sight með sjónlínu miðar það í windup_ms:
miðunarlínan (mest beam_range, stöðvast við vegg) fylgir Sunnu í lock_ms og læsist
svo (rauð brotalína sem verður heil, eins og hjá Útilegumanni). Svo skýtur það
augnaráði eftir læstu línunni (Attack "segment", beam_width). Blossi blindar það í
FLARE["blind_ms"]: það skýtur ekki og miðun sem var í gangi fellur niður.
"""

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack, raycast_wall
from ...config import COLORS, FLARE, PALETTE
from ..actor import Actor, tick as _tick
from ..entity import Entity
from .base import Enemy
from .utilegumadur import AIM_DASH_PX, AIM_GAP_PX, AIM_LINE_WIDTH

BEAM_ACTIVE_MS = 150        # virki tími augnaráðsins og lengd Attack-stöðunnar
RECOVER_MS = 300            # stutt hlé eftir skot, svo aftur í idle
CLOSED_EYE_PALETTE = "o"    # lokuð augu: augnpixlarnir í lit feldsins (kafli 15, sprite skoffin)
_TIMER_EPS_MS = 1e-6

_closed_cache = {}


def draw_aim_line(surf, cam, p0, p1, locked):
    """Rauð miðunarlína í COLORS["danger"]: heil ef læst, annars brotalína."""
    color = pygame.Color(COLORS["danger"])
    a = Vector2(p0.x - cam[0], p0.y - cam[1])
    b = Vector2(p1.x - cam[0], p1.y - cam[1])
    if locked:
        pygame.draw.line(surf, color, a, b, AIM_LINE_WIDTH)
        return
    d = b - a
    length = d.length()
    if length <= 0:
        return
    u = d / length
    t = 0.0
    period = AIM_DASH_PX + AIM_GAP_PX
    while t < length:
        s = a + u * t
        e = a + u * min(length, t + AIM_DASH_PX)
        pygame.draw.line(surf, color, s, e, AIM_LINE_WIDTH)
        t += period


class Skoffin(Enemy):
    enemy_id = "skoffin"
    chase_state = "idle"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.cooldown_left_ms = 0.0
        self.blind_ms = 0.0
        self.aim_dir = Vector2(1, 0)

    # ── Eiginleikar ───────────────────────────────
    @property
    def blinded(self):
        return self.blind_ms > 0

    @property
    def aim_locked(self):
        return self.fsm.state == "windup" and self.fsm.elapsed(self.cfg["lock_ms"])

    def beam_line(self):
        """(upphaf, endir) augnaráðsins í aim_dir: mest beam_range, stöðvast við vegg."""
        p0 = Vector2(self.pos)
        p1 = p0 + self.aim_dir * self.cfg["beam_range"]
        hit = raycast_wall(self._is_wall, p0, p1)
        return p0, (Vector2(hit) if hit is not None else p1)

    def _aim_at_player(self):
        p = self.player
        if p is None:
            return
        d = p.pos - self.pos
        if d.length_squared() > 0:
            self.aim_dir = d.normalize()

    def can_shoot(self):
        if self.blinded or self.cooldown_left_ms > 0 or not self.player_alive():
            return False
        p = self.player
        return self.dist_to(p) <= self.cfg["sight"] and self.has_los(p)

    # ── Viðbrögð ──────────────────────────────────
    def on_hurt(self, amount, source):
        """Skoffín vaknar ekki í chase (það hreyfist aldrei)."""

    def on_flare(self):
        if self.dead:
            return
        self.blind_ms = max(self.blind_ms, float(FLARE["blind_ms"]))
        if self.fsm.state == "windup":
            self.fsm.set_state("idle")      # miðunin fellur niður
        super().on_flare()

    # ── Stöður ────────────────────────────────────
    def state_idle(self, dt):
        if self.can_shoot():
            self.fsm.set_state("windup")

    def enter_windup(self):
        self.emit_telegraph()
        self._aim_at_player()

    def state_windup(self, dt):
        if self.blinded:
            self.fsm.set_state("idle")
            return
        if not self.fsm.elapsed(self.cfg["lock_ms"]):
            self._aim_at_player()
        if self.fsm.elapsed(self.cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def enter_attack(self):
        cfg = self.cfg
        p0, p1 = self.beam_line()
        self.add_attack(Attack("segment", damage=cfg["damage"], telegraph_ms=0,
                               active_ms=BEAM_ACTIVE_MS, source=self, p0=p0, p1=p1,
                               width=cfg["beam_width"]))
        self.cooldown_left_ms = float(cfg["cooldown_ms"])

    def state_attack(self, dt):
        if self.fsm.elapsed(BEAM_ACTIVE_MS):
            self.attack = None
            self.fsm.set_state("recover")

    def state_recover(self, dt):
        if self.fsm.elapsed(RECOVER_MS):
            self.fsm.set_state("idle")

    def state_chase(self, dt):
        self.fsm.set_state("idle")

    def update(self, dt):
        if not self.dead:
            ms = dt * 1000.0
            self.cooldown_left_ms = _tick(self.cooldown_left_ms, ms)
            if self.blind_ms > 0:
                self.blind_ms -= ms
                if self.blind_ms <= _TIMER_EPS_MS:
                    self.blind_ms = 0.0
        super().update(dt)

    # ── Teikning ──────────────────────────────────
    def _closed_eyes(self, flip):
        frame = self.frame_name()                       # ── V42 ── augu rammans
        key = (frame, bool(flip), self.elite)
        img = _closed_cache.get(key)
        if img is None:
            img = Entity.assets.sprite(frame, flip=flip, eyes=True,
                                       elite=self.elite).copy()
            img.fill((0, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
            img.fill(pygame.Color(PALETTE[CLOSED_EYE_PALETTE])[:3],
                     special_flags=pygame.BLEND_RGB_ADD)
            _closed_cache[key] = img
        return img

    def draw(self, surf, cam, alpha):
        super().draw(surf, cam, alpha)
        if (not self.blinded or self.dead or Entity.assets is None or not self.seen()
                or not self.show_sprite() or self.hit_flash_ms > 0):
            return
        sx, sy = self.screen_pos(cam, alpha)
        img = self._closed_eyes(self.facing == -1)
        left, top = self.sprite_topleft(img, sx, sy)
        # Lokuðu augun fá sömu umbreytingu og líkaminn, svo þau fylgja honum.
        self.blit_posed(surf, img, self.anim_pose(), self.anim_geometry(self.elite), left, top)

    def draw_emissive(self, surf, cam, alpha):
        if self.blinded and not self.dead:
            # Lokuð augu: engin augu í emissive-laginu, aðeins stjörnur ef vankað.
            if self.seen():
                Actor.draw_emissive(self, surf, cam, alpha)
            return
        super().draw_emissive(surf, cam, alpha)
        if self.dead or self.fsm.state != "windup" or not self.seen():
            return
        p0, p1 = self.beam_line()
        rp = self.render_pos(alpha)
        draw_aim_line(surf, cam, rp, p1 + (rp - self.pos), self.aim_locked)


__all__ = ["Skoffin", "draw_aim_line", "BEAM_ACTIVE_MS"]
