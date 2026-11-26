"""Skotta: Kuldaský (kafli 11, „Biome 2: Íshellar“). Idle → Reposition → Windup → Cast → Recover (Blink).

Heldur range_min–range_max frá Sunnu. Innan bilsins með sjónlínu leggur hún Kuldaský
þar sem Sunna stóð við upphaf windup (rauð hringviðvörun sem meiðir ekki):
`world.add_zone(kind="cold", ...)` með cloud_radius, cloud_ms, cloud_drain og
cloud_slow. Ef Sunna kemur innan blink_trigger hverfur hún og birtist blink_dist frá
Sunnu (mest einu sinni á blink_cd_ms). Hún meiðir aldrei.

v3 · V01 (herbergisreglan): á alvöru hæð lendir Blink aðeins í herbergi Sunnu (eða,
sé Sunna á gangi, á stað með sjónlínu á hana); hringirnir eru blink_dist og svo
BLINK_FALLBACK_DISTS. Finnist enginn staður er ekkert Blink, cooldown byrjar ekki og
ekki er leitað aftur fyrr en eftir BLINK_RETRY_MS. Gerviheimur prófanna (engin
herbergi) heldur gömlu hegðuninni.
"""

import math

from pygame.math import Vector2

from ...combat.collision import Attack, circle_hits_wall, has_los
from ...config import PALETTE
from ..actor import tick as _tick
from .base import Enemy

RECOVER_MS = 300            # stutt hlé eftir Kuldaský, svo aftur í reposition
BLINK_UNTOUCHABLE_MS = 150  # ósnertanleg meðan hún hverfur og birtist
BLINK_TRIES = 16            # áttir sem reyndar eru (jafnt dreifðar, byrjað af handahófi)
BLINK_FALLBACK_DISTS = (120, 100, 80)   # v3 · V01: styttri hringir á eftir blink_dist
BLINK_RETRY_MS = 250        # v3 · V01: ekki leitað aftur fyrr en eftir misheppnaða leit
BLINK_PARTICLES = "dash"    # agnir á báðum stöðum
BLINK_PARTICLE_COUNT = 10
BLINK_COLORS = (PALETTE["c"], PALETTE["s"])
_TIMER_EPS_MS = 1e-6


class Skotta(Enemy):
    enemy_id = "skotta"
    chase_state = "reposition"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.cooldown_left_ms = 0.0
        self.blink_cd_ms = 0.0
        self.blink_retry_ms = 0.0       # v3 · V01: bið eftir misheppnaða leit (ms)
        self.blink_ms = 0.0             # ósnertanleg eftir (ms)
        self.warning = None             # viðvörun Kuldaskýsins (Attack sem aðeins er teiknað)
        self.cast_pos = None

    @property
    def invulnerable(self):
        return self.blink_ms > 0

    # ── Blink ─────────────────────────────────────
    def _free_spot(self, pos):
        floor = self.world.floor
        if floor is None:
            return True
        tx, ty = floor.tile_at(pos)
        if not floor.in_bounds(tx, ty) or not floor.is_floor_tile(tx, ty) \
                or floor.is_wall(tx, ty):
            return False
        return not circle_hits_wall(floor.is_wall, pos.x, pos.y, self.radius)

    def blink_spot(self):
        """Staður til að birtast á, eða None.

        Gerviheimur (engin hæð eða engin herbergi): blink_dist frá Sunnu á gólfi, með
        sjónlínu á hana ef hægt er, annars fyrsti frjálsi staðurinn.
        Alvöru hæð (v3 · V01): hringirnir blink_dist og BLINK_FALLBACK_DISTS, 16 áttir
        í hverjum frá sama upphafshorni; staður gildir aðeins á frjálsu gólfi, með
        sjónlínu á Sunnu og, sé Sunna í herbergi, í sama herbergi. Engin varaleið."""
        p = self.player
        rng = getattr(self.world, "rng", None)
        start = rng.uniform(0.0, 2.0 * math.pi) if rng is not None else 0.0
        floor = self.world.floor
        if floor is None or not floor.rooms:
            return self._legacy_spot(p, start)
        target = floor.room_at(p.pos)
        for dist in (self.cfg["blink_dist"],) + BLINK_FALLBACK_DISTS:
            for i in range(BLINK_TRIES):
                a = start + 2.0 * math.pi * i / BLINK_TRIES
                pos = p.pos + Vector2(math.cos(a), math.sin(a)) * dist
                if not self._free_spot(pos):
                    continue
                if not has_los(self._is_wall, pos, p.pos):
                    continue
                if target is not None and floor.room_at(pos) is not target:
                    continue
                return pos
        return None

    def _legacy_spot(self, p, start):
        """Hegðun áfanga 1–2 (gerviheimur prófanna): blink_dist, sjónlína fyrst."""
        dist = self.cfg["blink_dist"]
        fallback = None
        for i in range(BLINK_TRIES):
            a = start + 2.0 * math.pi * i / BLINK_TRIES
            pos = p.pos + Vector2(math.cos(a), math.sin(a)) * dist
            if not self._free_spot(pos):
                continue
            if has_los(self._is_wall, pos, p.pos):
                return pos
            if fallback is None:
                fallback = pos
        return fallback

    def _particles(self, pos):
        ps = getattr(self.world, "particles", None)
        if ps is not None:
            ps.emit(BLINK_PARTICLES, Vector2(pos), color=list(BLINK_COLORS),
                    count=BLINK_PARTICLE_COUNT)

    def try_blink(self):
        if self.blink_cd_ms > 0 or not self.player_alive():
            return False
        if self.dist_to(self.player) > self.cfg["blink_trigger"]:
            return False
        if self.blink_retry_ms > 0:
            return False                # v3 · V01: nýleg leit fann ekkert
        spot = self.blink_spot()
        if spot is None:
            self.blink_retry_ms = float(BLINK_RETRY_MS)
            return False
        self._particles(self.pos)
        self.cancel_attack()
        self.warning = None
        self.pos = Vector2(spot)
        self.prev_pos = Vector2(spot)
        self._particles(self.pos)
        self.blink_ms = float(BLINK_UNTOUCHABLE_MS)
        self.blink_cd_ms = float(self.cfg["blink_cd_ms"])
        self.fsm.set_state("reposition")
        return True

    # ── Stöður ────────────────────────────────────
    def state_reposition(self, dt):
        p = self.player
        if p is None:
            return
        if self.try_blink():
            return
        cfg = self.cfg
        d = self.dist_to(p)
        los = self.has_los(p)
        if not los or d > cfg["range_max"]:
            self.steer_to(p, dt)
        elif d < cfg["range_min"]:
            self.move_dir(self.away_from_player(), dt, self.speed)
        elif self.cooldown_left_ms <= 0 and self.player_alive():
            self.fsm.set_state("windup")

    def enter_windup(self):
        self.emit_telegraph()
        p = self.player
        self.cast_pos = Vector2(p.pos) if p is not None else Vector2(self.pos)
        self.warning = Attack("circle", damage=0, telegraph_ms=self.cfg["windup_ms"],
                              active_ms=0, source=self, center=Vector2(self.cast_pos),
                              radius=self.cfg["cloud_radius"])

    def state_windup(self, dt):
        if self.try_blink():
            return
        if self.warning is not None:
            self.warning.update(dt)
        if self.fsm.elapsed(self.cfg["windup_ms"]):
            self.fsm.set_state("cast")

    def exit_windup(self):
        self.warning = None

    def enter_cast(self):
        cfg = self.cfg
        add_zone = getattr(self.world, "add_zone", None)
        if add_zone is not None and self.cast_pos is not None:
            add_zone(kind="cold", pos=Vector2(self.cast_pos), radius=cfg["cloud_radius"],
                     ms=cfg["cloud_ms"], drain=cfg["cloud_drain"], slow=cfg["cloud_slow"],
                     source=self)
        self.cooldown_left_ms = float(cfg["cooldown_ms"])

    def state_cast(self, dt):
        self.fsm.set_state("recover")

    def state_recover(self, dt):
        if self.try_blink():
            return
        if self.fsm.elapsed(RECOVER_MS):
            self.fsm.set_state(self.chase_state)

    def enter_stunned(self):
        super().enter_stunned()
        self.warning = None

    def update(self, dt):
        if not self.dead:
            ms = dt * 1000.0
            self.cooldown_left_ms = _tick(self.cooldown_left_ms, ms)
            self.blink_cd_ms = _tick(self.blink_cd_ms, ms)
            self.blink_retry_ms = _tick(self.blink_retry_ms, ms)
            if self.blink_ms > 0:
                self.blink_ms -= ms
                if self.blink_ms <= _TIMER_EPS_MS:
                    self.blink_ms = 0.0
        super().update(dt)

    def die(self, source=None):
        self.warning = None
        super().die(source)

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, cam, alpha):
        if self.blink_ms > 0 and not self.dead:
            return                      # horfin meðan hún er ósnertanleg; agnirnar sjást
        super().draw(surf, cam, alpha)

    def draw_emissive(self, surf, cam, alpha):
        if self.blink_ms > 0 and not self.dead:
            return
        super().draw_emissive(surf, cam, alpha)
        if self.dead or self.warning is None:
            return
        if not getattr(self.world, "see_all", False):
            floor = self.world.floor
            if floor is not None and floor.tile_at(self.warning.center) not in self.world.visible:
                return
        self.warning.draw_emissive(surf, cam, alpha)


__all__ = ["Skotta", "BLINK_UNTOUCHABLE_MS", "BLINK_FALLBACK_DISTS", "BLINK_RETRY_MS"]
