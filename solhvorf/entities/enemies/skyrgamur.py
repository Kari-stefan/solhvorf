"""Skyrgámur (v3 · V29; PLAN-V3.md, V29): ný vera 3. hæðar.

Jólasveinn sem braut lokið af skyrsánum og hámaði í sig skyrið. Hann heldur sér
throw_min_px–throw_max_px frá Sunnu (gengur nær ef hún er fjær, hörfar ef hún er nær) og
kastar skyri í boga á staðinn þar sem hún stendur, á throw_cd_ms fresti: hringur r
hit_range þar sem skyrið lendir, windup_ms viðvörun, cfg["damage"]. Þar sem það lendir
verður pollur (`world.add_zone(kind="skyr")`, r puddle_r, puddle_ms) sem hægir á Sunnu um
puddle_slow (35%) meðan hún stendur í honum.

Tölurnar: config.ENEMIES["skyrgamur"]; skráð í content/packs/v29_verur.py.
"""

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack, raycast_wall
from ...config import PALETTE
from ...render import anim
from ..actor import tick as _tick
from .base import Enemy

anim.STYLES.setdefault("skyrgamur", anim.HEAVY)        # hreyfistíll (X17: ekki í pakkanum)

ATTACK_ACTIVE_MS = 100      # virki tími lendingarinnar og lengd Attack-stöðunnar
ZONE_KIND = "skyr"
ARC_HEIGHT_PX = 26          # hæð bogans (px) á miðri leið
BLOB_R = 2                  # skyrklessan á flugi
BLOB_COLOR = PALETTE["w"]
BLOB_RIM = PALETTE["s"]
HAND_DY = -10               # kastað úr hendinni (ofan miðju)
_EPS = 1e-6


class Skyrgamur(Enemy):
    enemy_id = "skyrgamur"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.cooldown_left_ms = 0.0
        self.target = None              # þar sem skyrið lendir
        self.throw_from = None
        self.puddles = []               # pollar sem hann hefur búið til

    # ── Kastið ────────────────────────────────────
    def can_throw(self):
        p = self.player
        if not self.player_alive() or self.cooldown_left_ms > 0:
            return False
        cfg = self.cfg
        d = self.dist_to(p)
        return cfg["throw_min_px"] <= d <= cfg["throw_max_px"] and self.has_los(p)

    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        if self.can_throw():
            self.fsm.set_state("windup")
            return
        cfg = self.cfg
        d = self.dist_to(p)
        if d > cfg["throw_max_px"] or not self.has_los(p):
            self.steer_to(p, dt)
        elif d < cfg["throw_min_px"]:
            self.move_dir(self.away_from_player(), dt, self.speed)

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None
        p = self.player
        target = Vector2(p.pos) if p is not None else Vector2(self.pos)
        floor = self.world.floor
        if floor is not None:
            wall = raycast_wall(floor.is_wall, self.pos, target)
            if wall is not None:
                target = Vector2(wall)
        self.target = target
        self.throw_from = Vector2(self.pos)
        self.cooldown_left_ms = float(self.cfg["throw_cd_ms"])
        self.aim_dir = target - self.pos

    def state_windup(self, dt):
        cfg = self.cfg
        if self.attack is None:
            self.add_attack(Attack("circle", damage=cfg["damage"],
                                   telegraph_ms=cfg["windup_ms"],
                                   active_ms=ATTACK_ACTIVE_MS, source=self,
                                   center=Vector2(self.target), radius=cfg["hit_range"]))
        if self.fsm.elapsed(cfg["windup_ms"]):
            self.fsm.set_state("attack")

    def enter_attack(self):
        cfg = self.cfg
        add_zone = getattr(self.world, "add_zone", None)
        if add_zone is not None and self.target is not None:
            zone = add_zone(kind=ZONE_KIND, pos=Vector2(self.target), radius=cfg["puddle_r"],
                            ms=cfg["puddle_ms"], slow=cfg["puddle_slow"], source=self)
            self.puddles = [z for z in self.puddles if z.alive] + [zone]

    def state_attack(self, dt):
        if self.fsm.elapsed(ATTACK_ACTIVE_MS):
            self.attack = None
            self.target = None
            self.fsm.set_state("recover")

    def enter_stunned(self):
        super().enter_stunned()
        self.target = None

    def enter_fear(self):
        super().enter_fear()
        self.target = None

    def update(self, dt):
        if not self.dead:
            self.cooldown_left_ms = _tick(self.cooldown_left_ms, dt * 1000.0)
        super().update(dt)

    # ── Teikning: skyrið á flugi ──────────────────
    def blob_pos(self):
        """Staða skyrklessunnar í boganum (heimshnit), eða None."""
        if self.dead or self.fsm.state != "windup" or self.target is None:
            return None
        f = min(1.0, self.fsm.time_ms / max(1.0, float(self.cfg["windup_ms"])))
        start = self.throw_from + Vector2(0, HAND_DY)
        pos = start + (self.target - start) * f
        pos.y -= ARC_HEIGHT_PX * 4.0 * f * (1.0 - f)
        return pos

    def draw(self, surf, cam, alpha):
        super().draw(surf, cam, alpha)
        pos = self.blob_pos()
        if pos is None or not self.seen() or not self.show_sprite():
            return
        c = (round(pos.x - cam[0]), round(pos.y - cam[1]))
        pygame.draw.circle(surf, pygame.Color(BLOB_RIM), c, BLOB_R + 1)
        pygame.draw.circle(surf, pygame.Color(BLOB_COLOR), c, BLOB_R)


__all__ = ["Skyrgamur", "ZONE_KIND"]
