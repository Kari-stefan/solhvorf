"""Afturganga (v3 · V29; PLAN-V3.md, V29): ný vera 1. hæðar.

Sá sem fær ekki ró í gröf sinni gengur aftur og rís á ný þar sem myrkrið er. Hún gengur
að Sunnu og slær (hringur r hit_range, windup_ms viðvörun, cfg["damage"]). Reglan: þegar
hún fellur í fyrsta sinn liggur hún í moldinni (ósnertanleg) og rís eftir rise_ms með
rise_hp_frac af lífinu; síðustu rise_warn_ms bólgnar moldin (viðvörun, EKKI rauð: hún
meiðir ekki). Falli hún á tile í ljósi eldstæðis eða Blossa (lampinn telur ekki, eins og
Dagar uppi hjá Nátttröllinu) rís hún ekki. Hún rís aðeins einu sinni.

Meðan hún liggur er hún ekki dauð (`dead` False, `alive` True): bardaginn heldur áfram og
enemy_killed og herfang koma aðeins þegar hún fellur fyrir fullt og allt.

Tölurnar: config.ENEMIES["afturganga"]; skráð í content/packs/v29_verur.py.
"""

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack
from ...config import PALETTE
from ..entity import Entity
from .base import Enemy

ATTACK_ACTIVE_MS = 100      # virki tími höggsins og lengd Attack-stöðunnar
RISE_LIGHT_KINDS = ("flare", "brazier")     # lampinn telur ekki
GRAVE_STATE = "grave"
MOUND_W_PAD = 4             # moldarhrúgan er 2 × radíus + 4 px breið
MOUND_H = (2, 6)            # hæð hrúgunnar (px): flöt → bólgin í viðvöruninni
MOUND_COLORS = (PALETTE["N"], PALETTE["n"], PALETTE["T"])
MOUND_PULSE_MS = 160        # moldin hreyfist (litaskipti) á þessum fresti í viðvöruninni
_EPS_MS = 1e-6


class Afturganga(Enemy):
    enemy_id = "afturganga"

    def __init__(self, world, pos, biome_index=None, elite=False):
        self.grave_ms = None            # tími í gröfinni (None: ekki í gröf)
        self.risen = False              # hefur risið (rís aðeins einu sinni)
        super().__init__(world, pos, biome_index=biome_index, elite=elite)

    # ── Eiginleikar ───────────────────────────────
    @property
    def in_grave(self):
        return getattr(self, "grave_ms", None) is not None

    @property
    def invulnerable(self):
        return self.in_grave or super().invulnerable

    def rise_warning(self):
        """True síðustu rise_warn_ms í gröfinni (moldin bólgnar)."""
        if not self.in_grave:
            return False
        cfg = self.cfg
        return self.grave_ms >= float(cfg["rise_ms"]) - float(cfg["rise_warn_ms"]) - _EPS_MS

    def hearth_lit(self):
        """True ef staðurinn er í ljósi eldstæðis eða Blossa (ekki lampans)."""
        lightmap = getattr(self.world, "lightmap", None)
        if lightmap is None:
            return False
        return bool(lightmap.is_lit(self.pos, kinds=RISE_LIGHT_KINDS))

    # ── Dauði og gröf ─────────────────────────────
    def die(self, source=None):
        if self.dead or self.in_grave:
            return
        if not self.risen and not self.hearth_lit():
            self.cancel_attack()
            self.hp = 0
            self.stun_ms = 0.0
            self.fear_ms = 0.0
            self.slows = []
            self.grave_ms = 0.0
            self.fsm.set_state(GRAVE_STATE)
            return
        super().die(source)

    def state_grave(self, dt):
        cfg = self.cfg
        self.grave_ms += dt * 1000.0
        if self.grave_ms >= float(cfg["rise_ms"]) - _EPS_MS:
            self.rise()

    def rise(self):
        """Rís með rise_hp_frac af lífinu og eltir Sunnu (einu sinni)."""
        self.grave_ms = None
        self.risen = True
        self.hp = max(1, int(round(self.max_hp * float(self.cfg["rise_hp_frac"]))))
        self.anim_ms = 0.0              # rís upp eins og nýspawnuð vera
        self.fsm.set_state(self.chase_state)

    # Í gröfinni hefur ekkert áhrif á hana.
    def stun(self, ms):
        if not self.in_grave:
            super().stun(ms)

    def fear(self, ms):
        if not self.in_grave:
            super().fear(ms)

    def on_flare(self):
        if not self.in_grave:
            super().on_flare()

    def apply_knockback(self, vec):
        if not self.in_grave:
            super().apply_knockback(vec)

    # ── Bardagi ───────────────────────────────────
    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        if (self.player_alive() and self.dist_to(p) <= self.cfg["hit_range"]
                and self.has_los(p)):
            self.fsm.set_state("windup")
            return
        self.steer_to(p, dt)

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None

    def state_windup(self, dt):
        if self.attack is None:
            cfg = self.cfg
            self.add_attack(Attack("circle", damage=cfg["damage"],
                                   telegraph_ms=cfg["windup_ms"],
                                   active_ms=ATTACK_ACTIVE_MS, source=self,
                                   center=Vector2(self.pos), radius=cfg["hit_range"]))
        super().state_windup(dt)

    def state_attack(self, dt):
        if self.fsm.elapsed(ATTACK_ACTIVE_MS):
            self.attack = None
            self.fsm.set_state("recover")

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, cam, alpha):
        if not self.in_grave:
            super().draw(surf, cam, alpha)
            return
        if Entity.assets is None or not self.seen() or not self.show_sprite():
            return
        self.draw_mound(surf, cam, alpha)

    def draw_mound(self, surf, cam, alpha):
        """Moldarhrúga gröfarinnar; í viðvöruninni bólgnar hún og moldin hreyfist."""
        sx, sy = self.screen_pos(cam, alpha)
        w = int(round(2 * self.radius)) + MOUND_W_PAD
        h = MOUND_H[0]
        color = MOUND_COLORS[0]
        if self.rise_warning():
            cfg = self.cfg
            start = float(cfg["rise_ms"]) - float(cfg["rise_warn_ms"])
            f = min(1.0, max(0.0, (self.grave_ms - start) / float(cfg["rise_warn_ms"])))
            h = MOUND_H[0] + int(round((MOUND_H[1] - MOUND_H[0]) * f))
            color = MOUND_COLORS[1 + int(self.grave_ms // MOUND_PULSE_MS) % 2]
        bottom = sy + int(round(self.radius))
        rect = pygame.Rect(sx - w // 2, bottom - h, w, h)
        pygame.draw.ellipse(surf, pygame.Color(MOUND_COLORS[0]), rect.inflate(2, 0))
        pygame.draw.ellipse(surf, pygame.Color(color), rect)

    def draw_emissive(self, surf, cam, alpha):
        if self.in_grave:
            if self.rise_warning():         # augun opnast í moldinni rétt áður en hún rís
                super().draw_emissive(surf, cam, alpha)
            return
        super().draw_emissive(surf, cam, alpha)


__all__ = ["Afturganga"]
