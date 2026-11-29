"""Svipur (v3 · V29; PLAN-V3.md, V29): ný vera 2. hæðar.

Svipur sést aðeins í svip og er horfinn áður en augað nær honum. Hann er sýnilegur og
særanlegur í shown_ms og horfinn í gone_ms, til skiptis. Meðan hann sést eltir hann
Sunnu; horfinn er hann ósnertanlegur og teiknar ekkert, ekki einu sinni augu. Hann
birtist appear_px (16–28 px) frá Sunnu, á opnu gólfi í herberginu sínu og í sjónlínu
hennar, með höggi: hringur r hit_range þar sem hann birtist, windup_ms viðvörun,
cfg["damage"]. Tíminn sem hann sést (shown_ms) telur frá því að hann birtist.

Tölurnar: config.ENEMIES["svipur"]; skráð í content/packs/v29_verur.py.
"""

import math

from pygame.math import Vector2

from ...combat.collision import Attack, circle_hits_wall
from ...render import anim
from .base import Enemy

anim.STYLES.setdefault("svipur", anim.HOVER)        # hreyfistíll (X17: ekki í pakkanum)

ATTACK_ACTIVE_MS = 100      # virki tími höggsins og lengd Attack-stöðunnar
SHOWN_STATE = "shown"
GONE_STATE = "gone"
APPEAR_TRIES = 16           # mest svona margar tilraunir að stað þar sem hann birtist
_EPS = 1e-6


class Svipur(Enemy):
    enemy_id = "svipur"
    chase_state = SHOWN_STATE

    def __init__(self, world, pos, biome_index=None, elite=False):
        self.gone = False
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        floor = getattr(world, "floor", None)
        self.home_room = floor.room_at(self.pos) if floor is not None else None
        self.shown_left_ms = float(self.cfg["shown_ms"])

    @property
    def invulnerable(self):
        return getattr(self, "gone", False) or super().invulnerable

    @property
    def intangible(self):                   # ── X22 ── horfinn: ekki til fyrir árásum
        return bool(getattr(self, "gone", False)) and not self.dead

    # ── Hvar hann birtist ─────────────────────────
    def _open_spot(self, pos):
        floor = self.world.floor
        if floor is None:
            return True
        tx, ty = floor.tile_at(pos)
        room = self.home_room
        if room is not None and not room.contains_tile(tx, ty):
            return False
        if not floor.is_floor_tile(tx, ty) or floor.is_wall(tx, ty):
            return False
        return not circle_hits_wall(floor.is_wall, pos.x, pos.y, self.radius)

    def appear_pos(self):
        """Staður appear_px frá Sunnu (slembin átt úr world.rng), á opnu gólfi í herbergi
        hans og í sjónlínu hennar; annars staðurinn sem hann hvarf á."""
        p = self.player
        if p is None:
            return Vector2(self.pos)
        lo, hi = self.cfg["appear_px"]
        rng = getattr(self.world, "rng", None)
        for _ in range(APPEAR_TRIES):
            a = (rng.random() if rng is not None else 0.0) * 2.0 * math.pi
            r = lo + (rng.random() if rng is not None else 0.5) * (hi - lo)
            pos = Vector2(p.pos) + Vector2(math.cos(a), math.sin(a)) * r
            if self._open_spot(pos) and self.has_los_from(pos, p.pos):
                return pos
        return Vector2(self.pos)

    def has_los_from(self, a, b):
        from ...combat.collision import has_los
        return has_los(self._is_wall, Vector2(a), Vector2(b))

    # ── Stöður ────────────────────────────────────
    def state_shown(self, dt):
        if self.shown_left_ms <= _EPS:
            self.fsm.set_state(GONE_STATE)
            return
        p = self.player
        if p is not None:
            self.steer_to(p, dt)

    def enter_gone(self):
        self.cancel_attack()
        self.attack = None
        self.gone = True
        self.stun_ms = 0.0
        self.fear_ms = 0.0
        self.slows = []

    def state_gone(self, dt):
        if self.fsm.elapsed(self.cfg["gone_ms"]):
            pos = self.appear_pos()
            self.pos = Vector2(pos)
            self.prev_pos = Vector2(pos)
            self.gone = False
            self.shown_left_ms = float(self.cfg["shown_ms"])
            self.anim_ms = 0.0
            self.fsm.set_state("windup")

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None

    def state_windup(self, dt):
        cfg = self.cfg
        if self.attack is None:
            self.add_attack(Attack("circle", damage=cfg["damage"],
                                   telegraph_ms=cfg["windup_ms"],
                                   active_ms=ATTACK_ACTIVE_MS, source=self,
                                   center=Vector2(self.pos), radius=cfg["hit_range"]))
        if self.fsm.elapsed(cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def state_attack(self, dt):
        if self.fsm.elapsed(ATTACK_ACTIVE_MS):
            self.attack = None
            self.fsm.set_state(SHOWN_STATE)

    def resume_state(self):
        return GONE_STATE if self.shown_left_ms <= _EPS else SHOWN_STATE

    def stun(self, ms):
        if not self.gone:
            super().stun(ms)

    def fear(self, ms):
        if not self.gone:
            super().fear(ms)

    def on_flare(self):
        if not self.gone:
            super().on_flare()

    def apply_knockback(self, vec):
        if not self.gone:
            super().apply_knockback(vec)

    def update(self, dt):
        super().update(dt)
        if not self.dead and not self.gone and self.fsm.state != "idle":
            self.shown_left_ms = max(0.0, self.shown_left_ms - dt * 1000.0)

    # ── Teikning: horfinn ekkert ──────────────────
    def draw(self, surf, cam, alpha):
        if not self.gone:
            super().draw(surf, cam, alpha)

    def draw_emissive(self, surf, cam, alpha):
        if not self.gone:
            super().draw_emissive(surf, cam, alpha)


__all__ = ["Svipur"]
