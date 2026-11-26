"""Draugur: grunnóvinur (kafli 11). Idle → Chase → Windup → Attack → Recover.

Svífur beint að Sunnu og slær með hringformi (telegraph í windup_ms). Utan
ljóss tekur hann hálft damage; Blossi vankar hann og gerir að auki
FLARE["draugur_damage"] damage.
"""

from ...combat.collision import Attack
from ...config import FLARE
from .base import Enemy

ATTACK_ACTIVE_MS = 100      # virki tími höggsins og lengd Attack-stöðunnar


class Draugur(Enemy):
    enemy_id = "draugur"

    @property
    def dark_halved(self):
        return not self.lit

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
        # Formið verður til í fyrstu uppfærslu stöðunnar, svo telegraph og
        # Windup enda í sama skrefi (kafli 22: óvinir á undan árásarformum).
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

    def on_flare(self):
        """Blossinn vankar og gerir FLARE["draugur_damage"]; hann lýsir drauginn upp,
        svo damage-ið er ekki helmingað. Fer gegnum CollisionSystem (damage_dealt)."""
        if self.dead:
            return
        super().on_flare()
        self.lit = True
        world = self.world
        collision = getattr(world, "collision", None)
        if collision is not None:
            collision.deal_damage(self, FLARE["draugur_damage"],
                                  source=getattr(world, "player", None))
        else:
            self.take_damage(FLARE["draugur_damage"], "flare")
