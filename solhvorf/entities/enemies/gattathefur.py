"""Gáttaþefur (v3 · V25; PLAN-V3.md, V25): ný Elite-vera 3. hæðar.

Jólasveinninn sem stingur stóra nefinu í gáttina og þefar uppi. Hann eltir Sunnu; innan
sniff_range (með sjónlínu) andar hann að sér í sniff_ms: innsog í sniff_arc_deg geira
(EKKI rautt, meiðir ekki) sem dregur Sunnu alls pull_px að honum meðan hún er í geiranum
(push_within: move_circle, stöðvast við vegg og læstar dyr, aldrei út úr herberginu).
Svo bítur hann: hringur r bite_radius með bite_warn_ms viðvörun, cfg["damage"] (2)
damage. Næsta innsog eftir cooldown_ms.

Tölurnar: config.ENEMIES["gattathefur"] og config.ELITE_VARIANTS["gattathefur"]; skráð í
content/packs/v25_elite.py.
"""

import math

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack, sector_hit
from ...config import PALETTE
from ..actor import tick as _tick
from .base import Enemy, enemy_hp
from .tilberamodir import variant_numbers

PULL_STOP_PAD = 2           # innsogið hættir innan summu radía + 2 px
SNIFF_COLOR = PALETTE["s"]  # loftið (ekki hætta: ekki rautt)
SNIFF_DIM = 0.45            # útlína geirans dimmari en straumarnir (ADD-lagið)
SNIFF_ARC_STEPS = 6         # bogi geirans teiknaður sem marghyrningur
STREAK_MS = 360             # straumur fer frá boganum að nefinu á þessum tíma
STREAK_LEN = 10             # lengd straums (px)
STREAK_ANGLES = (-1 / 3, 0.0, 1 / 3)    # hlutfall af hálfum geiranum
_EPS = 1e-6


def _elites():
    from . import v25_elites
    return v25_elites


class Gattathefur(Enemy):
    enemy_id = "gattathefur"
    variant_id = "gattathefur"

    def __init__(self, world, pos, biome_index=None, elite=False):
        self.vcfg = variant_numbers(self.variant_id)
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        if self.elite:
            self.max_hp = self.hp = max(1, int(round(
                enemy_hp(self.cfg, biome_index) * float(self.vcfg["hp_mult"]))))
        self.cooldown_left_ms = 0.0
        self.sniff = None               # geiri innsogsins (aðeins teiknaður; meiðir ekki)
        self.sniff_deg = 0.0
        self.pulled_px = 0.0            # hve langt Sunna hefur dregist í þessu innsogi
        self.pull_room = None

    # ── Innsogið ──────────────────────────────────
    def in_sniff(self, p):
        v = self.vcfg
        return (sector_hit(self.pos, self.sniff_deg, v["sniff_arc_deg"], v["sniff_range"],
                           p.pos, p.radius) and self.has_los(p))

    def can_sniff(self):
        p = self.player
        return (self.player_alive() and self.cooldown_left_ms <= 0
                and self.dist_to(p) <= self.vcfg["sniff_range"] and self.has_los(p))

    # ── Stöður ────────────────────────────────────
    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        if self.can_sniff():
            self.fsm.set_state("sniff")
            return
        self.steer_to(p, dt)

    def enter_sniff(self):
        v = self.vcfg
        p = self.player
        d = (Vector2(p.pos) - self.pos) if p is not None else Vector2(self.facing, 0)
        if d.length_squared() <= _EPS:
            d = Vector2(self.facing, 0)
        self.sniff_deg = math.degrees(math.atan2(d.y, d.x))
        if d.x > 0:
            self.facing = 1
        elif d.x < 0:
            self.facing = -1
        self.sniff = Attack("sector", damage=0, telegraph_ms=v["sniff_ms"], active_ms=0,
                            source=self, origin=Vector2(self.pos), direction_deg=self.sniff_deg,
                            arc_deg=v["sniff_arc_deg"], range_px=v["sniff_range"])
        self.pulled_px = 0.0
        self.pull_room = _elites().fight_room(self.world, self.pos)
        self.cooldown_left_ms = float(v["cooldown_ms"])

    def state_sniff(self, dt):
        v = self.vcfg
        if self.sniff is not None:
            self.sniff.update(dt)
        p = self.player
        if p is not None and not p.dead and self.in_sniff(p):
            rate = float(v["pull_px"]) / (float(v["sniff_ms"]) / 1000.0)
            d = self.pos - p.pos
            dist = d.length()
            gap = dist - (self.radius + p.radius + PULL_STOP_PAD)
            step = min(rate * dt, gap, float(v["pull_px"]) - self.pulled_px)
            if step > _EPS and dist > _EPS:
                before = Vector2(p.pos)
                p.pos, _ = _elites().push_within(self.world, p.pos, p.radius,
                                                 d * (step / dist), self.pull_room)
                self.pulled_px += (p.pos - before).length()
        if self.fsm.elapsed(v["sniff_ms"]):
            self.fsm.set_state("windup")

    def exit_sniff(self):
        self.sniff = None

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None

    def state_windup(self, dt):
        v = self.vcfg
        if self.attack is None:
            self.add_attack(Attack("circle", damage=self.cfg["damage"],
                                   telegraph_ms=v["bite_warn_ms"],
                                   active_ms=v["bite_active_ms"], source=self,
                                   center=Vector2(self.pos), radius=v["bite_radius"]))
        if self.fsm.elapsed(v["bite_warn_ms"]):
            self.fsm.set_state("attack")

    def state_attack(self, dt):
        if self.fsm.elapsed(self.vcfg["bite_active_ms"]):
            self.attack = None
            self.fsm.set_state("recover")

    def state_recover(self, dt):
        if self.fsm.elapsed(self.vcfg["recover_ms"]):
            self.fsm.set_state(self.chase_state)

    def windup_total_ms(self):
        return float(self.vcfg["bite_warn_ms"])

    def enter_stunned(self):
        super().enter_stunned()
        self.sniff = None

    def enter_fear(self):
        super().enter_fear()
        self.sniff = None

    def update(self, dt):
        if not self.dead:
            self.cooldown_left_ms = _tick(self.cooldown_left_ms, dt * 1000.0)
        super().update(dt)

    def die(self, source=None):
        self.sniff = None
        super().die(source)

    # ── Teikning ──────────────────────────────────
    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if self.dead or self.sniff is None or not self.seen():
            return
        self.draw_inhale(surf, cam, alpha)

    def draw_inhale(self, surf, cam, alpha):
        """Geiri innsogsins (dauf útlína) og þrír loftstraumar sem dragast að nefinu."""
        v = self.vcfg
        arc, rng = float(v["sniff_arc_deg"]), float(v["sniff_range"])
        o = self.render_pos(alpha)
        ox, oy = cam[0], cam[1]

        def scr(p):
            return (round(p.x - ox), round(p.y - oy))

        base = pygame.Color(SNIFF_COLOR)
        dim = pygame.Color(*(int(c * SNIFF_DIM) for c in base[:3]))
        start = self.sniff_deg - arc / 2
        pts = [scr(o)]
        for i in range(SNIFF_ARC_STEPS + 1):
            a = math.radians(start + arc * i / SNIFF_ARC_STEPS)
            pts.append(scr(o + Vector2(math.cos(a), math.sin(a)) * rng))
        pygame.draw.lines(surf, dim, True, pts, 1)
        t = self.fsm.time_ms
        for k, frac in enumerate(STREAK_ANGLES):
            a = math.radians(self.sniff_deg + frac * arc / 2)
            u = Vector2(math.cos(a), math.sin(a))
            f = ((t + k * STREAK_MS / len(STREAK_ANGLES)) % STREAK_MS) / STREAK_MS
            r0 = rng * (1.0 - f)
            r1 = max(self.radius, r0 - STREAK_LEN)
            if r0 <= r1:
                continue
            pygame.draw.line(surf, base, scr(o + u * r0), scr(o + u * r1), 1)


__all__ = ["Gattathefur"]
