"""Skeljaskrímsli (v3 · V29; PLAN-V3.md, V29): ný vera 2. hæðar.

Brynjað skeljum sem hringla þegar það gengur á land á vetrarnóttum. Það snýr sér hægt
að Sunnu (turn_dps) og slær, þegar hún er innan ±face_deg frá stefnu þess, í geira fram
á við (arc_deg, hit_range, windup_ms viðvörun, cfg["damage"]). Reglan: högg framan á
það gera nákvæmlega front_hit (1) damage; aftan frá (Sunna innan ±back_deg frá bakinu,
mælt frá stefnu þess) og meðan það er vankað af Blossa fullt damage.

Útfærslan: `vulnerable_mult` er 0 meðan Sunna er framan við það (compute_damage gefur þá
max(1, 0) = 1 hvaða margfaldarar sem bætast við), og `take_damage` klemmir högg úr sömu
átt við front_hit (líka högg sem fara ekki um CollisionSystem). Aðrir sem setja
`vulnerable_mult` (rúnir) setja grunngildið.

Tölurnar: config.ENEMIES["skeljaskrimsli"]; skráð í content/packs/v29_verur.py.
"""

import math

from pygame.math import Vector2

from ...combat.collision import Attack
from ...render import anim
from .base import Enemy

anim.STYLES.setdefault("skeljaskrimsli", anim.HEAVY)   # hreyfistíll (X17: ekki í pakkanum)

ATTACK_ACTIVE_MS = 100      # virki tími höggsins og lengd Attack-stöðunnar
_EPS = 1e-9


def _angle_between(a, b):
    """Horn (°, 0–180) milli vigranna a og b."""
    if a.length_squared() <= _EPS or b.length_squared() <= _EPS:
        return 0.0
    return abs(((a.angle_to(b) + 180.0) % 360.0) - 180.0)


class Skeljaskrimsli(Enemy):
    enemy_id = "skeljaskrimsli"

    def __init__(self, world, pos, biome_index=None, elite=False):
        self._vuln = 1.0
        self.heading = Vector2(1, 0)
        self.flare_stunned = False
        super().__init__(world, pos, biome_index=biome_index, elite=elite)
        p = self.player
        if p is not None and (p.pos - self.pos).length_squared() > _EPS:
            self.heading = (p.pos - self.pos).normalize()
        self.facing = 1 if self.heading.x >= 0 else -1

    # ── Skelin ────────────────────────────────────
    def from_behind(self, pos):
        """True ef pos er innan ±back_deg frá bakinu (á móti stefnu þess)."""
        d = Vector2(pos) - self.pos
        if d.length_squared() <= _EPS:
            return False
        return _angle_between(-self.heading, d) <= float(self.cfg["back_deg"])

    def shielded_from(self, pos):
        """True ef högg úr pos lendir á skelinni (framan á, ekki vankað af Blossa)."""
        if self.flare_stunned or pos is None:
            return False
        return not self.from_behind(pos)

    def _hit_pos(self, source=None):
        pos = getattr(source, "pos", None)
        if pos is None:
            p = self.player
            pos = p.pos if p is not None else None
        return pos

    @property
    def vulnerable_mult(self):
        p = self.player
        if p is not None and self.shielded_from(p.pos):
            return 0.0
        return self._vuln

    @vulnerable_mult.setter
    def vulnerable_mult(self, value):
        self._vuln = float(value)

    def take_damage(self, amount, source=None):
        front = int(self.cfg["front_hit"])
        if amount > front and self.shielded_from(self._hit_pos(source)):
            amount = front
        return super().take_damage(amount, source)

    def on_flare(self):
        if self.dead:
            return
        super().on_flare()
        self.flare_stunned = True

    # ── Stefna ────────────────────────────────────
    def turn_toward(self, target, dt):
        d = Vector2(target) - self.pos
        if d.length_squared() <= _EPS:
            return
        want = d.normalize()
        diff = self.heading.angle_to(want)
        diff = (diff + 180.0) % 360.0 - 180.0
        step = float(self.cfg["turn_dps"]) * dt * self.slow_mult
        self.heading = self.heading.rotate(max(-step, min(step, diff)))

    def _update_facing(self):
        moved = self.pos - self.prev_pos
        self.moving = moved.length_squared() > 1e-12
        if self.heading.x > 0:
            self.facing = 1
        elif self.heading.x < 0:
            self.facing = -1

    # ── Stöður ────────────────────────────────────
    def state_chase(self, dt):
        p = self.player
        if p is None:
            return
        self.turn_toward(p.pos, dt)
        cfg = self.cfg
        d = p.pos - self.pos
        if (self.player_alive() and d.length() <= cfg["hit_range"] + p.radius
                and self.has_los(p)
                and _angle_between(self.heading, d) <= float(cfg["face_deg"])):
            self.fsm.set_state("windup")
            return
        self.steer_to(p, dt)

    def enter_windup(self):
        self.emit_telegraph()
        self.attack = None

    def state_windup(self, dt):
        cfg = self.cfg
        if self.attack is None:
            deg = math.degrees(math.atan2(self.heading.y, self.heading.x))
            self.add_attack(Attack("sector", damage=cfg["damage"],
                                   telegraph_ms=cfg["windup_ms"],
                                   active_ms=ATTACK_ACTIVE_MS, source=self,
                                   origin=Vector2(self.pos), direction_deg=deg,
                                   arc_deg=cfg["arc_deg"], range_px=cfg["hit_range"]))
        super().state_windup(dt)

    def state_attack(self, dt):
        if self.fsm.elapsed(ATTACK_ACTIVE_MS):
            self.attack = None
            self.fsm.set_state("recover")

    def attack_direction(self):
        return Vector2(self.heading)

    def update(self, dt):
        super().update(dt)
        if self.flare_stunned and not self.stunned:
            self.flare_stunned = False


__all__ = ["Skeljaskrimsli"]
