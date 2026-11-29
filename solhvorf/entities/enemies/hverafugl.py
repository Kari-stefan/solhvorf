"""Hverafugl (v3 · V29; PLAN-V3.md, V29): ný vera 1. hæðar.

Fuglar synda í sjóðandi hverum og sjást aðeins þegar þeir koma upp. Hverafugl er aðeins
til í glóandi sprungum (`T_CRACK`) herbergisins sem hann spawnaði í: hann sest á næstu
sprungu, er uppi í up_ms og spýr sjóðandi vatni (lína spew_px að Sunnu, windup_ms
viðvörun, cfg["damage"]), stingur sér svo og kemur upp úr ANNARRI sprungu herbergisins
innan surface_px frá Sunnu (minnst surface_min_px frá henni; annars þeirri sem er næst
henni). Hann stingur sér á dive_every_ms fresti (uppi up_ms, í kafi afganginn). Í kafi er
hann ósnertanlegur og teiknar ekkert, ekki einu sinni augu. Hann hreyfist aldrei (speed 0)
og knockback hefur engin áhrif; hann fer því aldrei út úr herberginu.

Herbergisreglan `can_spawn_in(room, floor)`: minnst min_cracks sprungu-tiles í herberginu
(addons/v29_verur.py tekur hann annars úr pool bardagans).

Tölurnar: config.ENEMIES["hverafugl"]; skráð í content/packs/v29_verur.py.
"""

from pygame.math import Vector2

from ...combat.collision import Attack, raycast_wall
from ...config import ENEMIES, TILE
from ...world.floor import T_CRACK
from .base import Enemy

SURFACE_STATE = "surface"
UNDER_STATE = "under"
_EPS = 1e-6


def _center(tile):
    return Vector2((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE)


def crack_tiles(room, floor):
    """Sprungu-tiles herbergisins (í röð interior_tiles)."""
    if room is None or floor is None:
        return []
    tiles = floor.tiles
    return [(tx, ty) for tx, ty in room.interior_tiles()
            if floor.in_bounds(tx, ty) and tiles[ty][tx] == T_CRACK]


class Hverafugl(Enemy):
    enemy_id = "hverafugl"
    chase_state = SURFACE_STATE

    @classmethod
    def can_spawn_in(cls, room, floor):
        """Herbergisreglan: minnst min_cracks sprungu-tiles í herberginu."""
        return len(crack_tiles(room, floor)) >= int(ENEMIES[cls.enemy_id]["min_cracks"])

    def __init__(self, world, pos, biome_index=None, elite=False):
        self.under = False
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        floor = getattr(world, "floor", None)
        self.home_room = floor.room_at(self.pos) if floor is not None else None
        self.cracks = crack_tiles(self.home_room, floor)
        self.crack = None               # (tx, ty) sprungan sem hann er í
        self.up_left_ms = float(self.cfg["up_ms"])
        self.aim_dir = None
        if self.cracks:
            self.crack = min(self.cracks, key=lambda t: ((_center(t) - self.pos)
                                                         .length_squared(), t))
            self._pin()

    # ── Eiginleikar ───────────────────────────────
    @property
    def invulnerable(self):
        return getattr(self, "under", False) or super().invulnerable

    @property
    def intangible(self):                   # ── X22 ── í kafi: ekki til fyrir árásum
        return bool(getattr(self, "under", False)) and not self.dead

    def _pin(self):
        if self.crack is None:
            return
        c = _center(self.crack)
        self.pos = Vector2(c)
        self.prev_pos = Vector2(c)

    def next_crack(self):
        """Önnur sprunga herbergisins innan surface_px frá Sunnu (minnst surface_min_px
        frá henni); annars sú sem er næst henni; án annarrar sprungu sú sama."""
        others = [t for t in self.cracks if t != self.crack]
        if not others:
            return self.crack
        p = self.player
        if p is None:
            return others[0]
        cfg = self.cfg
        near, far = float(cfg["surface_px"]), float(cfg["surface_min_px"])
        ok = [t for t in others if far <= (_center(t) - p.pos).length() <= near]
        if ok:
            rng = getattr(self.world, "rng", None)
            return rng.choice(ok) if rng is not None else ok[0]
        return min(others, key=lambda t: ((_center(t) - p.pos).length_squared(), t))

    # ── Stöður ────────────────────────────────────
    def state_idle(self, dt):
        if self.sees_player():
            self.fsm.set_state(SURFACE_STATE)

    def state_surface(self, dt):
        cfg = self.cfg
        if self.up_left_ms <= _EPS:
            self.fsm.set_state(UNDER_STATE)
            return
        p = self.player
        if (self.fsm.elapsed(cfg["spew_delay_ms"]) and self.player_alive()
                and self.has_los(p) and self.attack is None):
            self.fsm.set_state("windup")

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None
        p = self.player
        d = (Vector2(p.pos) - self.pos) if p is not None else Vector2(self.facing, 0)
        if d.length_squared() <= _EPS:
            d = Vector2(self.facing, 0)
        self.aim_dir = d.normalize()

    def spew_end(self):
        """Endi línunnar: spew_px í stefnu skotsins, stöðvast við vegg."""
        p0 = Vector2(self.pos)
        p1 = p0 + self.aim_dir * float(self.cfg["spew_px"])
        floor = self.world.floor
        if floor is not None:
            wall = raycast_wall(floor.is_wall, p0, p1)
            if wall is not None:
                p1 = Vector2(wall)
        return p1

    def state_windup(self, dt):
        cfg = self.cfg
        if self.attack is None:
            self.add_attack(Attack("segment", damage=cfg["damage"],
                                   telegraph_ms=cfg["windup_ms"],
                                   active_ms=cfg["spew_active_ms"], source=self,
                                   p0=Vector2(self.pos), p1=self.spew_end(),
                                   width=cfg["spew_width"]))
        if self.fsm.elapsed(cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def state_attack(self, dt):
        if self.fsm.elapsed(self.cfg["spew_active_ms"]):
            self.attack = None
            self.fsm.set_state("recover")

    def state_recover(self, dt):
        if self.up_left_ms <= _EPS:
            self.fsm.set_state(UNDER_STATE)

    def enter_under(self):
        self.cancel_attack()
        self.attack = None
        self.under = True
        self.stun_ms = 0.0
        self.fear_ms = 0.0

    def state_under(self, dt):
        cfg = self.cfg
        if self.fsm.elapsed(float(cfg["dive_every_ms"]) - float(cfg["up_ms"])):
            self.crack = self.next_crack()
            self._pin()
            self.under = False
            self.up_left_ms = float(cfg["up_ms"])
            self.anim_ms = 0.0          # kemur upp eins og nýspawnuð vera
            self.fsm.set_state(SURFACE_STATE)

    def resume_state(self):
        return SURFACE_STATE

    # Í kafi hefur ekkert áhrif á hann; knockback aldrei (hann situr í sprungunni).
    def stun(self, ms):
        if not self.under:
            super().stun(ms)

    def fear(self, ms):
        if not self.under:
            super().fear(ms)

    def on_flare(self):
        if not self.under:
            super().on_flare()

    def apply_knockback(self, vec):
        pass

    def update(self, dt):
        super().update(dt)
        if self.dead:
            return
        if not self.under and self.fsm.state != "idle":
            self.up_left_ms = max(0.0, self.up_left_ms - dt * 1000.0)
        if self.crack is not None and self.pos != _center(self.crack):
            self.pos = _center(self.crack)      # ýting annarra vera færir hann ekki

    # ── Teikning: í kafi ekkert ───────────────────
    def draw(self, surf, cam, alpha):
        if not self.under:
            super().draw(surf, cam, alpha)

    def draw_emissive(self, surf, cam, alpha):
        if not self.under:
            super().draw_emissive(surf, cam, alpha)


__all__ = ["Hverafugl", "crack_tiles"]
