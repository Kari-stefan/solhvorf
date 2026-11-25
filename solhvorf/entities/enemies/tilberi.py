"""Tilberi: þjófur (kafli 11). Idle → Chase → Steal → Flee → hverfur.

Skýst að Sunnu og stelur cfg["steal_oil"] lýsi við snertingu (meiðir aldrei),
flýr svo í cfg["flee_ms"] og hverfur með lýsið. Drepinn á flóttanum skilar
hann cfg["refund_oil"] lýsi.
"""

from pygame.math import Vector2

from ...config import TILE
from .base import Enemy

_NEIGHBOURS = ((0, -1), (1, 0), (0, 1), (-1, 0))


class Tilberi(Enemy):
    enemy_id = "tilberi"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.flee_elapsed_ms = 0.0
        self.stolen = 0.0

    @property
    def flee_speed(self):
        return self.cfg["flee_speed"] * self.dark_mult

    def resume_state(self):
        return "flee" if self.has_loot else self.chase_state

    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        self.steer_to(p, dt)
        if (self.player_alive() and not p.invulnerable
                and self.dist_to(p) <= self.radius + p.radius):
            self.steal()

    def steal(self):
        lantern = self.player.lantern
        amount = min(float(self.cfg["steal_oil"]), float(lantern.oil))
        if amount > 0 and lantern.spend(amount, "steal"):
            self.stolen = amount
            self.has_loot = True
            self._emit("oil_stolen", amount=amount)
        self.flee_elapsed_ms = 0.0
        self.fsm.set_state("flee")

    def _flee_goal(self):
        """Miðja nágranna-tile með hæsta FlowField-gildið (fjærst Sunnu), eða None."""
        floor = self.world.floor
        flow = getattr(self.world, "flow", None)
        if floor is None or flow is None:
            return None
        tx, ty = floor.tile_at(self.pos)
        best = flow.value(tx, ty)
        if best < 0:
            return None
        goal = None
        for ox, oy in _NEIGHBOURS:
            v = flow.value(tx + ox, ty + oy)
            if v > best:
                best = v
                goal = Vector2((tx + ox + 0.5) * TILE, (ty + oy + 0.5) * TILE)
        return goal

    def state_flee(self, dt):
        self.flee_elapsed_ms += dt * 1000.0
        if self.flee_elapsed_ms >= self.cfg["flee_ms"] - 1e-6:
            self.cancel_attack()
            self.alive = False          # hverfur með lýsið: engin enemy_killed, ekkert loot
            return
        goal = self._flee_goal()
        if goal is not None:
            self.move_toward(goal, dt, self.flee_speed)
        else:
            self.move_dir(self.away_from_player(), dt, self.flee_speed)

    def die(self, source=None):
        if self.dead:
            return
        if self.has_loot and self.player is not None:
            self.player.lantern.gain(self.cfg["refund_oil"], "refund")
        super().die(source)
