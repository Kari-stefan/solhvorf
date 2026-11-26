"""Nykur: áhlaup (kafli 11, „Biome 2: Íshellar“). Idle → Chase → Windup → Charge → Stunned.

Krafsar í windup_ms með stefnuna læsta að Sunnu (mjó heil rauð viðvörunarlína að
næsta vegg, sem meiðir ekki), æðir svo beint á charge_speed þar til hann rekst á vegg og
meiðir Sunnu við snertingu mest einu sinni í hverju áhlaupi. Við vegg er hann
vankaður í stun_ms og tekur stun_damage_mult × damage á meðan (kafli 9, regla 3).
Vönkun af Blossa er venjuleg vönkun, án tvöföldunar. Nykur rennur ekki á svelli.
"""

from pygame.math import Vector2

from ...combat.collision import Attack, move_circle, raycast_wall
from ...config import TILE
from .base import Enemy
from .skoffin import draw_aim_line

_FAR_TILES = 64             # viðvörunarlína án floor: svona langt (tiles)
_TIMER_EPS_MS = 1e-6


class Nykur(Enemy):
    enemy_id = "nykur"

    def __init__(self, world, pos, biome_index=None, elite=False):
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        self.charge_dir = Vector2(1, 0)
        self.warning = None             # viðvörun áhlaupsins (Attack sem aðeins er teiknað)
        self.wall_stun_ms = 0.0         # tími eftir af vönkun við vegg (tvöfalt damage)
        self._charge_resolved = False   # snertingin í þessu áhlaupi er búin

    # ── Hjálparföll ───────────────────────────────
    def _wall_point(self, direction):
        floor = self.world.floor
        if floor is None:
            return self.pos + direction * (TILE * _FAR_TILES)
        far = self.pos + direction * ((floor.w + floor.h) * TILE)
        hit = raycast_wall(floor.is_wall, self.pos, far)
        return Vector2(hit) if hit is not None else far

    def charge_width(self):
        """Breidd viðvörunarlínunnar: 2 × radíus."""
        return 2.0 * self.radius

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
        p = self.player
        d = (Vector2(p.pos) - self.pos) if p is not None else Vector2(0, 0)
        if d.length_squared() <= 1e-9:
            d = Vector2(self.facing, 0)
        self.charge_dir = d.normalize()
        if self.charge_dir.x > 0:
            self.facing = 1
        elif self.charge_dir.x < 0:
            self.facing = -1
        self.warning = Attack("segment", damage=0, telegraph_ms=self.cfg["windup_ms"],
                              active_ms=0, source=self, p0=Vector2(self.pos),
                              p1=self._wall_point(self.charge_dir),
                              width=self.charge_width())

    def state_windup(self, dt):
        if self.warning is not None:
            self.warning.update(dt)
        if self.fsm.elapsed(self.cfg["windup_ms"]):
            self.fsm.set_state("charge")

    def exit_windup(self):
        self.warning = None

    def enter_charge(self):
        self._charge_resolved = False

    def state_charge(self, dt):
        floor = self.world.floor
        delta = self.charge_dir * (self.cfg["charge_speed"] * self.slow_mult * dt)
        if floor is not None:
            self.pos, hit_x, hit_y = move_circle(floor.is_wall, self.pos, self.radius, delta)
        else:
            self.pos += delta
            hit_x = hit_y = False
        self._charge_contact()
        if hit_x or hit_y:
            self._hit_wall()

    def _charge_contact(self):
        if self._charge_resolved or not self.player_alive():
            return
        p = self.player
        if (p.pos - self.pos).length() > self.radius + p.radius:
            return
        if p.invulnerable:
            self._charge_resolved = True
            self._emit("iframe_dodge", source_id=self.source_id)
        elif p.take_damage(self.cfg["damage"], self):
            self._charge_resolved = True

    def _hit_wall(self):
        cfg = self.cfg
        self.wall_stun_ms = float(cfg["stun_ms"])
        self.vulnerable_mult = float(cfg["stun_damage_mult"])
        self.stun(cfg["stun_ms"])
        self.fsm.set_state("stunned")

    def enter_stunned(self):
        super().enter_stunned()
        self.warning = None

    def exit_stunned(self):
        self.wall_stun_ms = 0.0
        self.vulnerable_mult = 1.0

    def state_attack(self, dt):
        # Nykur notar "charge" í stað "attack"; komi hann hingað fer hann að elta.
        self.fsm.set_state(self.chase_state)

    def update(self, dt):
        if not self.dead and self.wall_stun_ms > 0:
            self.wall_stun_ms -= dt * 1000.0
            if self.wall_stun_ms <= _TIMER_EPS_MS:
                self.wall_stun_ms = 0.0
                self.vulnerable_mult = 1.0
        super().update(dt)

    def die(self, source=None):
        self.warning = None
        super().die(source)

    # ── Teikning ──────────────────────────────────
    def draw_emissive(self, surf, cam, alpha):
        super().draw_emissive(surf, cam, alpha)
        if self.dead or self.warning is None or not self.seen():
            return
        # Mjó heil rauð lína í áhlaupsstefnu að næsta vegg (mynd 10), eins og læst
        # miðunarlína Útilegumanns; breitt viðvörunarbandið er aðeins rökfræði.
        rp = self.render_pos(alpha)
        draw_aim_line(surf, cam, rp, self.warning.p1 + (rp - self.pos), True)


__all__ = ["Nykur"]
