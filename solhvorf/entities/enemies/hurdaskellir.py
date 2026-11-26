"""Hurðaskellir: tankur (kafli 11, „Biome 3: Grýluhellir“). Idle → Chase → Windup → Slam → Recover.

Innan trigger_dist (með sjónlínu) lyftir hann höndunum í windup_ms: viðvörunin er
hringur með radíus wave_radius um hann (útlína og kjarni sem vex; meiðir ekki og
er teiknaður af honum sjálfum). Í skellinum stækkar höggbylgja (Attack "ring") úr 0
í wave_radius á wave_ms og öll logandi eldstæði innan snuff_radius slokkna. Svo
stendur hann kyrr og varnarlaus í recover_ms. Elite-útgáfan er Leppalúði (sprite
`leppaludi`).
"""

from pygame.math import Vector2

from ...combat.collision import Attack
from .base import Enemy

WAVE_THICKNESS = 8          # þykkt höggbylgjunnar (px)
ELITE_SPRITE = "leppaludi"  # Elite 3. hæðar (ELITE["names"][3])


class Hurdaskellir(Enemy):
    enemy_id = "hurdaskellir"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        if self.elite:
            self.sprite = ELITE_SPRITE
        self.warning = None             # viðvörun skellsins (Attack sem aðeins er teiknað)
        self.wave = None                # höggbylgjan (Attack "ring") meðan hún lifir

    # ── Hjálparföll ───────────────────────────────
    def _remove_wave(self):
        wave, self.wave = self.wave, None
        if self.attack is wave:
            self.attack = None
        if wave is None:
            return
        collision = getattr(self.world, "collision", None)
        if collision is not None and wave in collision.attacks:
            collision.attacks.remove(wave)

    def snuff_braziers(self):
        r = self.cfg["snuff_radius"]
        for b in getattr(self.world, "braziers", ()) or ():
            if b.lit and (Vector2(b.pos) - self.pos).length() <= r:
                b.snuff()

    # ── Stöður ────────────────────────────────────
    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        if (self.player_alive() and self.dist_to(p) <= self.cfg["trigger_dist"]
                and self.has_los(p)):
            self.fsm.set_state("windup")
            return
        self.steer_to(p, dt)

    def enter_windup(self):
        self.emit_telegraph()
        cfg = self.cfg
        self.warning = Attack("circle", damage=0, telegraph_ms=cfg["windup_ms"], active_ms=0,
                              source=self, center=Vector2(self.pos),
                              radius=cfg["wave_radius"])

    def state_windup(self, dt):
        if self.warning is not None:
            self.warning.update(dt)
        if self.fsm.elapsed(self.cfg["windup_ms"]):
            self.fsm.set_state("slam")

    def exit_windup(self):
        self.warning = None

    def enter_slam(self):
        cfg = self.cfg
        self.snuff_braziers()
        self.wave = self.add_attack(Attack("ring", damage=cfg["damage"], telegraph_ms=0,
                                           active_ms=cfg["wave_ms"], source=self,
                                           center=Vector2(self.pos), radius=0.0,
                                           thickness=WAVE_THICKNESS))

    def state_slam(self, dt):
        cfg = self.cfg
        wave = self.wave
        if wave is not None and wave.phase == "active":
            # Árásarformin uppfærast á eftir óvinum (kafli 22): radíusinn miðast
            # við tímann sem bylgjan hefur eftir uppfærslu þessa skrefs.
            t = (wave.time_ms + dt * 1000.0) / cfg["wave_ms"]
            wave.radius = cfg["wave_radius"] * max(0.0, min(1.0, t))
        if self.fsm.elapsed(cfg["wave_ms"]):
            self.fsm.set_state("recover")

    def exit_slam(self):
        self._remove_wave()

    def state_attack(self, dt):
        # Hurðaskellir notar "slam" í stað "attack".
        self.fsm.set_state("slam")

    def enter_stunned(self):
        super().enter_stunned()
        self.warning = None

    def enter_fear(self):
        super().enter_fear()
        self.warning = None

    def die(self, source=None):
        self.warning = None
        self._remove_wave()
        super().die(source)

    # ── Teikning ──────────────────────────────────
    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if self.dead or self.warning is None or not self.seen():
            return
        self.warning.draw_emissive(surf, cam, alpha)


__all__ = ["Hurdaskellir", "WAVE_THICKNESS"]
