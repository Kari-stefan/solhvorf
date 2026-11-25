"""Kertasníkir: ljósþjófur Grýlu (kafli 11, „Sérverur“). Erfir frá Tilberi (kafli 20).

Kemur aðeins í bardaganum við Grýlu (er ekki í neinu pool). Ef eitthvert eldstæði
logar hleypur hann að því næsta, stendur við það og slekkur á því eftir snuff_ms
samfellt við það; svo að næsta. Ef ekkert logar hagar hann sér eins og Tilberi:
eltir Sunnu, stelur steal_oil við snertingu, flýr og hverfur. Drepinn gefur hann
alltaf death_oil lýsi (ekki þýfið til viðbótar) og sleppir engu silfri.
"""

from pygame.math import Vector2

from ...config import ENEMIES
from .tilberi import Tilberi
from .base import Enemy

SNUFF_REACH_PX = 14         # stendur við eldstæðið innan 14 px
# Flóttinn er Tilbera („eins og tilberi“): ENEMIES["kertasnikir"] hefur hvorki
# flee_ms né flee_speed, svo þau koma úr ENEMIES["tilberi"].
FLEE_KEYS = ("flee_ms", "flee_speed")
_EPS = 1e-6


class Kertasnikir(Tilberi):
    enemy_id = "kertasnikir"

    def load_cfg(self):
        cfg = dict(ENEMIES[self.enemy_id])
        for k in FLEE_KEYS:
            cfg.setdefault(k, ENEMIES["tilberi"][k])
        return cfg

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.target_brazier = None
        self.snuff_elapsed_ms = 0.0

    # ── Eldstæði ──────────────────────────────────
    def lit_braziers(self):
        """Logandi eldstæði í sama herbergi og hann (floor.room_at); utan herbergis,
        eða ef hæðin hefur engin herbergi, öll logandi eldstæði."""
        lit = [b for b in (getattr(self.world, "braziers", ()) or ()) if b.lit]
        floor = getattr(self.world, "floor", None)
        if not lit or floor is None or not getattr(floor, "rooms", None):
            return lit
        room = floor.room_at(self.pos)
        if room is None:
            return lit
        return [b for b in lit if room.contains_tile(*floor.tile_at(b.pos))]

    def nearest_lit(self):
        lit = self.lit_braziers()
        if not lit:
            return None
        return min(lit, key=lambda b: (Vector2(b.pos) - self.pos).length_squared())

    def _pick_target(self):
        t = self.target_brazier
        if t is None or not t.lit:
            if t is not None:
                self.snuff_elapsed_ms = 0.0
            t = self.nearest_lit()
            self.target_brazier = t
        return t

    # ── Stöður ────────────────────────────────────
    def state_idle(self, dt):
        if self.lit_braziers() or self.sees_player():
            self.fsm.set_state(self.chase_state)

    def state_chase(self, dt):
        if self.has_loot:
            self.fsm.set_state("flee")
            return
        target = self._pick_target()
        if target is None:
            self.snuff_elapsed_ms = 0.0
            super().state_chase(dt)          # eins og Tilberi
            return
        if (Vector2(target.pos) - self.pos).length() <= SNUFF_REACH_PX:
            self.snuff_elapsed_ms += dt * 1000.0
            if self.snuff_elapsed_ms >= self.cfg["snuff_ms"] - _EPS:
                target.snuff()
                self.target_brazier = None
                self.snuff_elapsed_ms = 0.0
            return
        self.snuff_elapsed_ms = 0.0
        self.steer_to(target.pos, dt)

    def die(self, source=None):
        if self.dead:
            return
        p = self.player
        if p is not None:
            p.lantern.gain(self.cfg["death_oil"], "refund")
        Enemy.die(self, source)             # ekki endurgreiðsla Tilbera til viðbótar


__all__ = ["Kertasnikir"]
