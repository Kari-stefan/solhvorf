"""Stúfur: hópur (kafli 11, „Biome 3: Grýluhellir“). Idle → Chase → Windup → Attack → Recover.

Kemur alltaf þrír saman (WaveDirector: cfg["group"]). Hleypur í sikksakk: stefnir
í áttina að Sunnu snúna um ±θ, þar sem formerkið víxlast á zigzag_ms fresti og
θ = asin(hliðarhraði / hraði) með hliðarhraða zigzag_px / zigzag_ms, svo hver leggur
færir hann zigzag_px til hliðar (klemmt ef hraðinn er minni). Heildarhraðinn er
óbreyttur. Hver Stúfur fær eigin upphafsfasa og átt úr world.rng. Innan
2 × hit_range hleypur hann beint og án sjónlínu fylgir hann FlowField beint. Bítur
eftir windup_ms viðvörun (hringur með radíus hit_range um hann). Engin sérregla í
myrkri.
"""

import math

from pygame.math import Vector2

from ...combat.collision import Attack
from .base import Enemy

ATTACK_ACTIVE_MS = 100      # virki tími bitsins og lengd Attack-stöðunnar
DIRECT_RANGE_MULT = 2       # innan 2 × hit_range hleypur hann beint
_EPS_MS = 1e-6


class Stufur(Enemy):
    enemy_id = "stufur"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        rng = getattr(world, "rng", None)
        leg = float(self.cfg["zigzag_ms"])
        # Upphafsfasi: hvar í leggnum hann byrjar og í hvora átt.
        self.zigzag_ms = rng.random() * leg if rng is not None else 0.0
        self.zigzag_sign = (1 if rng.random() < 0.5 else -1) if rng is not None else 1

    @property
    def lateral_speed(self):
        """Hliðarhraði sikksakksins: zigzag_px á hverjum legg (px/s)."""
        cfg = self.cfg
        return cfg["zigzag_px"] / (cfg["zigzag_ms"] / 1000.0)

    def zigzag_angle(self, speed):
        """θ (gráður) = asin(hliðarhraði / hraði), klemmt í 90°."""
        if speed <= 0:
            return 0.0
        return math.degrees(math.asin(min(1.0, self.lateral_speed / speed)))

    def _advance_zigzag(self, ms):
        leg = float(self.cfg["zigzag_ms"])
        self.zigzag_ms += ms
        while self.zigzag_ms >= leg - _EPS_MS:
            self.zigzag_ms -= leg
            self.zigzag_sign = -self.zigzag_sign
        self.zigzag_ms = max(0.0, self.zigzag_ms)

    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        cfg = self.cfg
        dist = self.dist_to(p)
        los = self.has_los(p)
        if self.player_alive() and dist <= cfg["hit_range"] and los:
            self.fsm.set_state("windup")
            return
        if not los or dist <= DIRECT_RANGE_MULT * cfg["hit_range"]:
            self.steer_to(p, dt)            # beint (eða FlowField fyrir horn)
            return
        self._advance_zigzag(dt * 1000.0)
        d = (Vector2(p.pos) - self.pos).normalize()
        theta = self.zigzag_angle(self.speed * self.slow_mult)
        self.move_dir(d.rotate(self.zigzag_sign * theta), dt, self.speed)

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None

    def state_windup(self, dt):
        # Formið verður til í fyrstu uppfærslu stöðunnar (eins og hjá Draugi).
        if self.attack is None:
            cfg = self.cfg
            self.add_attack(Attack("circle", damage=cfg["damage"],
                                   telegraph_ms=cfg["windup_ms"],
                                   active_ms=ATTACK_ACTIVE_MS, source=self,
                                   center=self.pos, radius=cfg["hit_range"]))
        super().state_windup(dt)

    def state_attack(self, dt):
        if self.fsm.elapsed(ATTACK_ACTIVE_MS):
            self.attack = None
            self.fsm.set_state("recover")


__all__ = ["Stufur"]
