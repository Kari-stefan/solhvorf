"""Skuggabaldur: refsing myrkursins (kafli 8 og 11).

Ódrepandi; eltir Sunnu beint í gegnum veggi á cfg["speed"] (enginn
myrkursbónus). Snerting meiðir (eina undantekningin frá reglunni um telegraph)
með cfg["hit_cooldown_ms"] milli högga. Blossi lætur hann flýja í
FLARE["shadow_flee_ms"]. Hvenær hann birtist og hverfur ræður RunState (M4-4).
"""

from ...config import FLARE
from .base import Enemy


class Skuggabaldur(Enemy):
    enemy_id = "skuggabaldur"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.hit_cooldown_ms = 0.0
        self.flee_ms = 0.0
        self.fsm.set_state("chase")

    @property
    def speed(self):
        return self.cfg["speed"]

    # Ódrepandi og vankast ekki.
    def take_damage(self, amount, source=None):
        return False

    def stun(self, ms):
        pass

    def apply_knockback(self, vec):
        pass

    def slow(self, fraction, ms):       # rúnirnar Íss og Ægishjálmur hafa engin áhrif
        pass

    def fear(self, ms):
        pass

    def die(self, source=None):
        pass

    def drop_loot(self):
        pass

    def on_flare(self):
        self.flee_ms = float(FLARE["shadow_flee_ms"])

    def _move_by(self, delta):
        self.pos += delta               # í gegnum veggi

    def has_los(self, target):
        return True

    def seen(self):
        return True                     # sést líka inni í veggjum

    def update(self, dt):
        step_ms = dt * 1000.0
        self.hit_cooldown_ms = max(0.0, self.hit_cooldown_ms - step_ms)
        self.flee_ms = max(0.0, self.flee_ms - step_ms)
        super().update(dt)

    def state_idle(self, dt):
        self.fsm.set_state("chase")

    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        if self.flee_ms > 0:
            self.move_dir(self.away_from_player(), dt, self.speed)
        else:
            self.move_toward(p.pos, dt, self.speed)
        self._touch(p)

    def _touch(self, p):
        if self.hit_cooldown_ms > 0 or getattr(p, "dead", False):
            return
        if self.dist_to(p) <= self.radius + p.radius:
            p.take_damage(self.cfg["damage"], self)
            self.hit_cooldown_ms = float(self.cfg["hit_cooldown_ms"])
