"""Nátttröllið (kafli 12, „Boss 1: Nátttröllið“): Jarðhögg, Grjótkast, Áhlaup og Öskur.

Kjarnareglan Dagar uppi: meðan tröllið er vankað eftir Áhlaup og stendur í ljósi
frá Blossa eða logandi eldstæði (lampinn telur ekki) tekur það
`daybreak_mult` × damage og vankið lengist einu sinni um `daybreak_extra_ms`.
"""

import math

from pygame.math import Vector2

from ...combat.collision import Attack, move_circle, raycast_wall
from ...config import TILE
from .base import Boss, surface_tint

DAYBREAK_LIGHT_KINDS = ("flare", "brazier")     # lampinn telur ekki (kafli 12)
DAYBREAK_GRAY_MS = 400          # tröllið verður grátt á 400 ms (kafli 16)
DAYBREAK_COLOR = (185, 190, 208)    # #B9BED0, litur petrify-agnanna (kafli 16)
BOULDER_TRIES = 20              # tilraunir til að finna gólfblett fyrir hnullung

_gray_cache = {}


class Natttroll(Boss):
    boss_id = "natttroll"

    def __init__(self, world, pos):
        self.charge_dir = Vector2(1, 0)
        self.warning = None             # viðvörun (Attack sem aðeins er teiknað, meiðir ekki)
        self.dazed = False              # vankað eftir Áhlaup
        self.daybreak = False           # Dagar uppi virkt í þessu vanki
        self.daybreak_ms = 0.0          # tími frá því að tröllið dagaði uppi (grái liturinn)
        self._charge_resolved = False
        self._slam_first_t = 0.0
        self._slam_count = 0
        super().__init__(world, pos)

    # ── Jarðhögg ──────────────────────────────────
    def _double_slam(self):
        return self.phase >= 2

    def _slam_at_player(self):
        cfg = self.pattern_cfg("slam")
        self.add_attack(Attack("circle", damage=cfg["damage"], telegraph_ms=cfg["tele"],
                               active_ms=cfg["active"], source=self,
                               center=Vector2(self.player.pos), radius=cfg["radius"]))
        self._slam_count += 1

    def tele_slam(self):
        self._slam_count = 0
        self._slam_first_t = self.pattern_time_ms
        self._slam_at_player()

    def telegraph_slam(self, dt):
        self._second_slam_check()

    def active_slam(self, dt):
        self._second_slam_check()

    def _second_slam_check(self):
        if not self._double_slam() or self._slam_count >= 2:
            return
        gap = self.pattern_cfg("slam")["double_gap_ms"]
        if self.pattern_time_ms - self._slam_first_t >= gap - 1e-6:
            self._slam_at_player()

    def enter_active_slam(self):
        if self._double_slam():
            # Recover byrjar þegar seinna höggið er búið.
            self.active_ms += self.pattern_cfg("slam")["double_gap_ms"]

    # ── Grjótkast ─────────────────────────────────
    def boulder_spot(self):
        cfg = self.pattern_cfg("boulders")
        rng = self.world.rng
        floor = self.world.floor
        center = Vector2(self.player.pos)
        lo, hi = cfg["spread"]
        for _ in range(BOULDER_TRIES):
            a = rng.uniform(0.0, 2.0 * math.pi)
            d = rng.uniform(lo, hi)
            pos = center + Vector2(math.cos(a), math.sin(a)) * d
            if floor is None:
                return pos
            tx, ty = floor.tile_at(pos)
            if floor.in_bounds(tx, ty) and floor.is_floor_tile(tx, ty) \
                    and not floor.is_wall(tx, ty):
                return pos
        return center

    def tele_boulders(self):
        cfg = self.pattern_cfg("boulders")
        for _ in range(cfg["count"][self.phase - 1]):
            self.add_attack(Attack("circle", damage=cfg["damage"], telegraph_ms=cfg["tele"],
                                   active_ms=cfg["active"], source=self,
                                   center=self.boulder_spot(), radius=cfg["radius"]))

    # ── Áhlaup ────────────────────────────────────
    def _wall_point(self, direction):
        floor = self.world.floor
        if floor is None:
            return self.pos + direction * (TILE * 64)
        far = self.pos + direction * ((floor.w + floor.h) * TILE)
        hit = raycast_wall(floor.is_wall, self.pos, far)
        return Vector2(hit) if hit is not None else far

    def tele_charge(self):
        cfg = self.pattern_cfg("charge")
        d = Vector2(self.player.pos) - self.pos if self.player is not None else Vector2(0, 0)
        if d.length_squared() <= 1e-9:
            d = Vector2(self.facing, 0)
        self.charge_dir = d.normalize()
        self.warning = Attack("segment", damage=0, telegraph_ms=cfg["tele"], active_ms=0,
                              source=self, p0=Vector2(self.pos),
                              p1=self._wall_point(self.charge_dir), width=cfg["width"])

    def telegraph_charge(self, dt):
        if self.warning is not None:
            self.warning.update(dt)

    def enter_active_charge(self):
        self.warning = None
        self._charge_resolved = False

    def active_charge(self, dt):
        cfg = self.pattern_cfg("charge")
        floor = self.world.floor
        delta = self.charge_dir * (cfg["speed"] * dt)
        if floor is not None:
            self.pos, hit_x, hit_y = move_circle(floor.is_wall, self.pos, self.radius, delta)
        else:
            self.pos += delta
            hit_x = hit_y = False
        self._charge_contact(cfg)
        if hit_x or hit_y:
            self.end_active()

    def _charge_contact(self, cfg):
        if self._charge_resolved or not self.player_alive():
            return
        p = self.player
        if (p.pos - self.pos).length() > cfg["width"] / 2 + p.radius:
            return
        if p.invulnerable:
            self._charge_resolved = True
            self._emit("iframe_dodge", source_id=self.source_id)
        elif p.take_damage(cfg["damage"], self):
            self._charge_resolved = True

    def enter_recover_charge(self):
        self.dazed = True
        self.daybreak = False
        self.daybreak_ms = 0.0

    def recover_charge(self, dt):
        if self.daybreak:
            self.daybreak_ms += dt * 1000.0
            return
        lightmap = getattr(self.world, "lightmap", None)
        if lightmap is None or not lightmap.is_lit(self.pos, kinds=DAYBREAK_LIGHT_KINDS):
            return
        cfg = self.pattern_cfg("charge")
        self.daybreak = True
        self.daybreak_ms = 0.0
        self.vulnerable_mult = cfg["daybreak_mult"]
        self.recover_ms += cfg["daybreak_extra_ms"]
        self._emit("daybreak", boss_id=self.boss_id)

    def exit_recover_charge(self):
        self.dazed = False
        self.daybreak = False
        self.daybreak_ms = 0.0
        self.vulnerable_mult = 1.0

    # ── Öskur ─────────────────────────────────────
    def roar_radius(self):
        """Viðvörun Öskurs: hringur um tröllið með radíus þess + push_px (meiðir ekki)."""
        return self.radius + self.pattern_cfg("roar")["push_px"]

    def tele_roar(self):
        cfg = self.pattern_cfg("roar")
        self.warning = Attack("circle", damage=0, telegraph_ms=cfg["tele"], active_ms=0,
                              source=self, center=Vector2(self.pos), radius=self.roar_radius())

    def telegraph_roar(self, dt):
        if self.warning is not None:
            self.warning.update(dt)

    def enter_active_roar(self):
        self.warning = None
        cfg = self.pattern_cfg("roar")
        for b in getattr(self.world, "braziers", ()):
            if b.lit:
                b.snuff()
        p = self.player
        if p is None or getattr(p, "dead", False):
            return
        away = p.pos - self.pos
        if away.length_squared() <= 1e-9:
            away = Vector2(self.facing, 0)
        p.apply_knockback(away.normalize() * cfg["push_px"])

    # ── Lotan ─────────────────────────────────────
    def cancel_attacks(self, all_phases=False):
        super().cancel_attacks(all_phases)
        self.warning = None

    def enter_idle(self):
        super().enter_idle()
        self.warning = None

    # ── Teikning ──────────────────────────────────
    def gray_fraction(self):
        if not self.daybreak or self.dead:
            return 0.0
        return min(1.0, self.daybreak_ms / DAYBREAK_GRAY_MS)

    def sprite_image(self):
        img = super().sprite_image()
        f = self.gray_fraction()
        if f <= 0 or self.hit_flash_ms > 0:
            return img
        flip = self.facing == -1
        gray = surface_tint(img, DAYBREAK_COLOR, _gray_cache, (self.sprite, flip))
        if f >= 1.0:
            return gray
        out = img.copy()
        layer = gray.copy()
        layer.set_alpha(int(round(255 * f)))
        out.blit(layer, (0, 0))
        return out

    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if self.dead or not self.seen():
            return
        if self.warning is not None:
            self.warning.draw_emissive(surf, cam, alpha)
        if self.dazed:
            self.draw_stun_stars(surf, cam, alpha)


__all__ = ["Natttroll", "DAYBREAK_LIGHT_KINDS", "DAYBREAK_GRAY_MS"]
