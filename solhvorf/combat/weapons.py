"""Vopn (kafli 9 og 20): Weapon og Atgeir.

Vopn talar við eiganda sinn (Player) og `world` (heimsviðmótið, RunState í
leiknum): floor, collision, bus, props og spawn_projectile(**kwargs).
Allar spilunartölur koma úr WEAPONS í config.py.
"""

import math

import pygame
from pygame.math import Vector2

from ..config import PALETTE, WEAPONS
from ..entities.props import Barrel
from .collision import has_los, sector_hit

# ── Sveiflan (kafli 15, lag 3; kafli 16), ekki í config.py ──
SWING_FADE_MS = 120             # rjómahvítur bogi dofnar á 120 ms
SWING_COLOR = PALETTE["w"]      # #F4EFE2
SWING_MAX_WIDTH_PX = 3          # þykkt bogans í miðjunni; mjókkar í 1 px til endanna
SWING_STEP_DEG = 6              # bogi teiknaður sem marghyrningur með ≤ 6° bilum

_TIMER_EPS = 1e-6


def _tick(value, ms):
    value -= ms
    return 0.0 if value <= _TIMER_EPS else value


class Weapon:
    weapon_id = None

    def __init__(self, owner, world):
        self.owner = owner
        self.world = world
        self.cfg = WEAPONS[self.weapon_id]
        self.primary_cd_ms = 0.0
        self.secondary_cd_ms = 0.0

    # ── Hjálparföll ───────────────────────────────
    @property
    def collision(self):
        return getattr(self.world, "collision", None)

    @property
    def bus(self):
        return getattr(self.world, "bus", None)

    def _emit(self, event, **data):
        bus = self.bus
        if bus is not None:
            bus.emit(event, **data)

    def _is_wall(self, tx, ty):
        floor = getattr(self.world, "floor", None)
        return floor is not None and floor.is_wall(tx, ty)

    def _can_attack(self):
        # Sunna í stöðunni "hooked" (Ketkrókur, mynd 6) getur ekki ráðist.
        return (not getattr(self.owner, "dead", False)
                and getattr(self.owner, "state", None) != "hooked")

    def _begin_attack(self):
        begin = getattr(self.owner, "begin_attack", None)
        if begin is not None:
            begin()

    def aim_angle(self):
        """Horn (gráður, 0° til hægri, y niður) frá owner.pos að owner.aim."""
        d = Vector2(self.owner.aim) - self.owner.pos
        if d.length_squared() <= 0:
            return 0.0 if getattr(self.owner, "facing", 1) >= 0 else 180.0
        return math.degrees(math.atan2(d.y, d.x))

    def aim_dir(self):
        a = math.radians(self.aim_angle())
        return Vector2(math.cos(a), math.sin(a))

    def stat(self, name, base):
        """Breytt tala gegnum eigandann (Player.stat); base ef hann hefur ekkert stat."""
        stat = getattr(self.owner, "stat", None)
        return stat(name, base) if stat is not None else base

    def damage_bonus(self, melee):
        """Bónusar sem leggjast saman (kafli 9, regla 1): damage_bonus + melee_bonus ef melee."""
        bonus = self.stat("damage_bonus", 0.0)
        if melee:
            bonus += self.stat("melee_bonus", 0.0)
        return bonus

    def crit(self):
        """Crit (rúnin Kaun): eitt kast á world.rng; ekkert kast ef líkurnar eru 0."""
        chance = self.stat("crit_chance", 0.0)
        if chance <= 0:
            return False
        rng = getattr(self.world, "rng", None)
        return rng is not None and rng.random() < chance

    def special_cost(self):
        """Lýsiskostnaður sérárásar (RMB): rmb["cost"] × special_cost_mult (má vera brot)."""
        return self.cfg["rmb"]["cost"] * self.stat("special_cost_mult", 1.0)

    # ── Viðmót ────────────────────────────────────
    def primary(self, pressed, held, dt):
        return False

    def secondary(self, pressed, dt):
        return False

    def update(self, dt):
        ms = dt * 1000.0
        self.primary_cd_ms = _tick(self.primary_cd_ms, ms)
        self.secondary_cd_ms = _tick(self.secondary_cd_ms, ms)

    def draw_emissive(self, surf, cam, alpha=None):
        pass


class Atgeir(Weapon):
    weapon_id = "atgeir"

    def __init__(self, owner, world):
        super().__init__(owner, world)
        self.swing_ms = None        # aldur sveiflunnar sem sést (ms), None = engin
        self.swing_angle = 0.0

    # ── Grunnárás: sveifla ────────────────────────
    def primary(self, pressed, held, dt):
        if not (pressed or held) or self.primary_cd_ms > 0 or not self._can_attack():
            return False
        lmb = self.cfg["lmb"]
        owner = self.owner
        origin = Vector2(owner.pos)
        angle = self.aim_angle()
        arc, rng = lmb["arc"], lmb["range"]
        aim = self.aim_dir()

        hit = 0
        collision = self.collision
        if collision is not None:
            for e in collision.melee(origin, angle, arc, rng):
                if not has_los(self._is_wall, origin, e.pos):
                    continue
                away = Vector2(e.pos) - origin
                away = away.normalize() if away.length_squared() > 0 else Vector2(aim)
                amount = collision.deal_damage(e, lmb["damage"], bonus=self.damage_bonus(True),
                                               crit=self.crit(), source=owner,
                                               knockback=away * lmb["knockback_px"],
                                               melee=True)
                if amount > 0:
                    hit += 1
        if hit:
            owner.lantern.gain(lmb["oil"], "melee")

        for prop in list(getattr(self.world, "props", ()) or ()):
            if not isinstance(prop, Barrel) or not prop.alive:
                continue
            if (sector_hit(origin, angle, arc, rng, prop.pos, prop.radius)
                    and has_los(self._is_wall, origin, prop.pos)):
                prop.interact(owner)

        self.primary_cd_ms = float(lmb["interval_ms"])
        self.swing_ms = 0.0
        self.swing_angle = angle
        self._begin_attack()
        self._emit("attack_used", slot="lmb", cooldown_ms=self.primary_cd_ms)
        self._emit("weapon_swing", pos=origin, angle=angle, hit=hit > 0)
        return True

    # ── Sérárás: Atgeirskast ──────────────────────
    def secondary(self, pressed, dt):
        if not pressed or self.secondary_cd_ms > 0 or not self._can_attack():
            return False
        rmb = self.cfg["rmb"]
        owner = self.owner
        if not owner.lantern.spend(self.special_cost(), "special"):
            return False
        spawn = getattr(self.world, "spawn_projectile", None)
        if spawn is not None:
            speed = rmb["speed"] * self.stat("proj_speed_mult", 1.0)
            spawn(pos=Vector2(owner.pos), velocity=self.aim_dir() * speed,
                  damage=rmb["damage"], owner="player", radius=rmb["radius"],
                  max_range=rmb["range"], pierce=rmb["pierce"], sprite="w_atgeir",
                  source=owner, bonus=self.damage_bonus(False), crit=self.crit())
        self.secondary_cd_ms = float(rmb["cooldown_ms"])
        self._begin_attack()
        self._emit("attack_used", slot="rmb", cooldown_ms=self.secondary_cd_ms)
        return True

    # ── Uppfærsla og teikning ─────────────────────
    def update(self, dt):
        super().update(dt)
        if self.swing_ms is not None:
            self.swing_ms += dt * 1000.0
            if self.swing_ms >= SWING_FADE_MS:
                self.swing_ms = None

    def swing_fraction(self):
        """Birta sveiflunnar sem eftir er (1 → 0 á SWING_FADE_MS); 0 ef engin."""
        if self.swing_ms is None:
            return 0.0
        return max(0.0, 1.0 - self.swing_ms / SWING_FADE_MS)

    def draw_emissive(self, surf, cam, alpha=None):
        f = self.swing_fraction()
        if f <= 0:
            return
        owner = self.owner
        center = owner.render_pos(alpha) if alpha is not None else Vector2(owner.pos)
        cx, cy = center.x - cam[0], center.y - cam[1]
        lmb = self.cfg["lmb"]
        arc, r = float(lmb["arc"]), float(lmb["range"])
        n = max(2, math.ceil(arc / SWING_STEP_DEG) + 1)
        start = self.swing_angle - arc / 2
        outer, inner = [], []
        for i in range(n):
            t = i / (n - 1)
            a = math.radians(start + arc * t)
            ca, sa = math.cos(a), math.sin(a)
            w = 1.0 + (SWING_MAX_WIDTH_PX - 1.0) * math.sin(math.pi * t)
            outer.append((round(cx + ca * r), round(cy + sa * r)))
            inner.append((round(cx + ca * (r - w)), round(cy + sa * (r - w))))
        base = pygame.Color(SWING_COLOR)
        color = (int(base.r * f), int(base.g * f), int(base.b * f))
        pygame.draw.polygon(surf, color, outer + inner[::-1])


WEAPON_CLASSES = {"atgeir": Atgeir}
