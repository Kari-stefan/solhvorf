"""Vopn (kafli 9 og 20): Weapon, Atgeir, Sax, Slongva og Galdrastafur.

Vopn talar við eiganda sinn (Player) og `world` (heimsviðmótið, RunState í
leiknum): floor, collision, bus, props og spawn_projectile(**kwargs).
Allar spilunartölur koma úr WEAPONS í config.py. Passive-áhrif vopns fara í
gegnum `modify_stat(name, value)`, sem Player.stat kallar á ofan á flíkur og rúnir.

v3 · V22 (hljóð): `weapon_swing` ber `weapon=` (og Sax `combo=`), Slöngvan sendir
`weapon_shot` við hvert skot (`attack_used` er óbreytt), og `cooldown_ready(slot="rmb")`
er sent þegar sérárás verður tilbúin eftir bið ≥ COOLDOWN_READY_MIN_MS. Atburðirnir
nota ekki world.rng.

v3 · V23 (rúnir): bil melee-sveiflu er `interval_ms × stat("melee_interval_mult", 1.0)`
(Berserksgangur), og `crit(special=True)` í öllum fjórum sérárásum les
`stat("special_crit_chance", crit_chance)` (Banaskot). Sjálfgildin gefa sömu tölur og
sama fjölda slembikalla og áður.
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

# ── Útlit skota vopnanna (kafli 9, mynd 7), ekki í config.py ──
STONE_COLOR = PALETTE["g"]          # Steinn Slöngvu: lítill grár hringur
EMBER_STONE_COLOR = PALETTE["o"]    # Glóðarsteinn: appelsínugulur hringur
LIGHT_COLOR = PALETTE["c"]          # Ljósblik og Ljósör Galdrastafs: ljósblátt
LIGHT_ARROW_STREAK_PX = 8           # Ljósör teiknuð sem strik aftur úr skotinu

_TIMER_EPS = 1e-6

# ── v3 · V22: hljóðið `ready` aðeins eftir langa bið (viðbót ritara), ekki í config.py ──
COOLDOWN_READY_MIN_MS = 1000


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
        self.swing_ms = None        # aldur sveiflunnar sem sést (ms), None = engin
        self.swing_angle = 0.0
        self._rmb_wait_ms = 0.0     # V22: biðin sem sérárásin fékk síðast (cooldown_ready)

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

    def modify_stat(self, name, value):
        """Passive-áhrif vopnsins á tölu (kafli 9); sjálfgefið óbreytt."""
        return value

    def damage_bonus(self, melee):
        """Bónusar sem leggjast saman (kafli 9, regla 1): damage_bonus + melee_bonus ef melee."""
        bonus = self.stat("damage_bonus", 0.0)
        if melee:
            bonus += self.stat("melee_bonus", 0.0)
        return bonus

    def crit(self, special=False):
        """Crit (rúnin Kaun): eitt kast á world.rng; ekkert kast ef líkurnar eru 0.
        V23: sérárás (special=True) les special_crit_chance með crit_chance sem grunn."""
        chance = self.stat("crit_chance", 0.0)
        if special:
            chance = self.stat("special_crit_chance", chance)
        if chance <= 0:
            return False
        rng = getattr(self.world, "rng", None)
        return rng is not None and rng.random() < chance

    def special_cost(self):
        """Lýsiskostnaður sérárásar (RMB): rmb["cost"] × special_cost_mult (má vera brot)."""
        return self.cfg["rmb"]["cost"] * self.stat("special_cost_mult", 1.0)

    def _spawn(self, direction, spec, **kwargs):
        """Skot Sunnu eftir spec (lmb eða rmb úr config): hraði × proj_speed_mult."""
        spawn = getattr(self.world, "spawn_projectile", None)
        if spawn is None:
            return None
        speed = spec["speed"] * self.stat("proj_speed_mult", 1.0)
        return spawn(pos=Vector2(self.owner.pos), velocity=Vector2(direction) * speed,
                     damage=spec["damage"], owner="player", radius=spec["radius"],
                     max_range=spec["range"], pierce=spec.get("pierce", 1),
                     source=self.owner, **kwargs)

    def _begin_special(self):
        """Sameiginlegt upphaf sérárásar: cooldown, lýsi greitt. Skilar True ef má."""
        if self.secondary_cd_ms > 0 or not self._can_attack():
            return False
        return self.owner.lantern.spend(self.special_cost(), "special")

    def _end_special(self):
        self.secondary_cd_ms = float(self.cfg["rmb"]["cooldown_ms"])
        self._rmb_wait_ms = self.secondary_cd_ms
        self._begin_attack()
        # V22: gögnin haldast {slot, cooldown_ms} (tests/test_weapons.py ber þau saman
        # nákvæmlega); AudioManager les vopnið úr run_started (sérárás → eigið hljóð).
        self._emit("attack_used", slot="rmb", cooldown_ms=self.secondary_cd_ms)

    # ── Melee-sveifla (Atgeir, Sax, Galdrastafur) ─
    def _primary_ready(self, pressed, held):
        return (pressed or held) and self.primary_cd_ms <= 0 and self._can_attack()

    def _swing(self, damage, arc, range_px, knockback_px, oil, interval_ms, combo=None):
        """Ein sveifla: bogi, sjónlína, melee=True, +oil einu sinni ef eitthvað er hitt,
        brýtur tunnur; cooldown, atburðir og teikning. Skilar fjölda hittra. V22:
        weapon_swing ber weapon= og combo= (höggið í combo Sax) ef það er gefið."""
        owner = self.owner
        origin = Vector2(owner.pos)
        angle = self.aim_angle()
        aim = self.aim_dir()

        hit = 0
        collision = self.collision
        if collision is not None:
            for e in collision.melee(origin, angle, arc, range_px):
                if not has_los(self._is_wall, origin, e.pos):
                    continue
                away = Vector2(e.pos) - origin
                away = away.normalize() if away.length_squared() > 0 else Vector2(aim)
                amount = collision.deal_damage(e, damage, bonus=self.damage_bonus(True),
                                               crit=self.crit(), source=owner,
                                               knockback=away * knockback_px,
                                               melee=True)
                if amount > 0:
                    hit += 1
        if hit and oil:
            owner.lantern.gain(oil, "melee")

        for prop in list(getattr(self.world, "props", ()) or ()):
            if not isinstance(prop, Barrel) or not prop.alive:
                continue
            if (sector_hit(origin, angle, arc, range_px, prop.pos, prop.radius)
                    and has_los(self._is_wall, origin, prop.pos)):
                prop.interact(owner)

        self.primary_cd_ms = float(interval_ms) * self.stat("melee_interval_mult", 1.0)  # V23
        self.swing_ms = 0.0
        self.swing_angle = angle
        self._begin_attack()
        self._emit("attack_used", slot="lmb", cooldown_ms=self.primary_cd_ms)
        swing = {"pos": origin, "angle": angle, "hit": hit > 0, "weapon": self.weapon_id}
        if combo is not None:
            swing["combo"] = combo
        self._emit("weapon_swing", **swing)
        return hit

    def _swing_lmb(self, damage, combo=None):
        """Sveifla með tölum cfg["lmb"] og gefnu damage (combo: höggið í combo Sax)."""
        lmb = self.cfg["lmb"]
        return self._swing(damage, lmb["arc"], lmb["range"], lmb["knockback_px"],
                           lmb["oil"], lmb["interval_ms"], combo=combo)

    def swing_fraction(self):
        """Birta sveiflunnar sem eftir er (1 → 0 á SWING_FADE_MS); 0 ef engin."""
        if self.swing_ms is None:
            return 0.0
        return max(0.0, 1.0 - self.swing_ms / SWING_FADE_MS)

    def _draw_swing(self, surf, cam, alpha, arc, range_px, color):
        f = self.swing_fraction()
        if f <= 0:
            return
        owner = self.owner
        center = owner.render_pos(alpha) if alpha is not None else Vector2(owner.pos)
        cx, cy = center.x - cam[0], center.y - cam[1]
        arc, r = float(arc), float(range_px)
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
        base = pygame.Color(color)
        c = (int(base.r * f), int(base.g * f), int(base.b * f))
        pygame.draw.polygon(surf, c, outer + inner[::-1])

    def _draw_swing_lmb(self, surf, cam, alpha, color):
        lmb = self.cfg["lmb"]
        self._draw_swing(surf, cam, alpha, lmb["arc"], lmb["range"], color)

    # ── Viðmót ────────────────────────────────────
    def primary(self, pressed, held, dt):
        return False

    def secondary(self, pressed, dt):
        return False

    def update(self, dt):
        ms = dt * 1000.0
        self.primary_cd_ms = _tick(self.primary_cd_ms, ms)
        waiting = self.secondary_cd_ms > 0
        self.secondary_cd_ms = _tick(self.secondary_cd_ms, ms)
        if (waiting and self.secondary_cd_ms <= 0
                and self._rmb_wait_ms >= COOLDOWN_READY_MIN_MS):
            # V22: sérárásin tilbúin aftur eftir langa bið (hljóðið `ready`)
            self._emit("cooldown_ready", slot="rmb", weapon=self.weapon_id)
        if self.swing_ms is not None:
            self.swing_ms += ms
            if self.swing_ms >= SWING_FADE_MS:
                self.swing_ms = None

    def draw_emissive(self, surf, cam, alpha=None):
        pass


class Atgeir(Weapon):
    weapon_id = "atgeir"

    # ── Grunnárás: sveifla ────────────────────────
    def primary(self, pressed, held, dt):
        if not self._primary_ready(pressed, held):
            return False
        self._swing_lmb(self.cfg["lmb"]["damage"])
        return True

    def draw_emissive(self, surf, cam, alpha=None):
        self._draw_swing_lmb(surf, cam, alpha, SWING_COLOR)

    # ── Sérárás: Atgeirskast ──────────────────────
    def secondary(self, pressed, dt):
        if not pressed or not self._begin_special():
            return False
        self._spawn(self.aim_dir(), self.cfg["rmb"], sprite="w_atgeir",
                    bonus=self.damage_bonus(False), crit=self.crit(special=True))
        self._end_special()
        return True


class Sax(Weapon):
    """Sax: þriggja högga combo (8 + 8 + 14) og Hnífakast (3 skot í 24° blævæng).
    Passive: Dash cooldown × dash_cooldown_mult (0.8)."""

    weapon_id = "sax"

    def __init__(self, owner, world):
        super().__init__(owner, world)
        self.combo_next = 0             # næsta högg í combo-inu (0, 1, 2)
        self.since_strike_ms = None     # ms frá síðasta höggi (None = ekkert enn)

    def modify_stat(self, name, value):
        if name == "dash_cd_mult":
            return value * self.cfg["dash_cooldown_mult"]
        return value

    def combo_index(self):
        """Höggið sem næsta sveifla verður: áfram innan combo_window_ms, annars 0."""
        window = self.cfg["lmb"]["combo_window_ms"]
        if self.since_strike_ms is None or self.since_strike_ms > window + _TIMER_EPS:
            return 0
        return self.combo_next

    def primary(self, pressed, held, dt):
        if not self._primary_ready(pressed, held):
            return False
        damages = self.cfg["lmb"]["damage"]
        idx = self.combo_index()
        self._swing_lmb(damages[idx], combo=idx)
        self.combo_next = (idx + 1) % len(damages)
        self.since_strike_ms = 0.0
        return True

    def update(self, dt):
        super().update(dt)
        if self.since_strike_ms is not None:
            self.since_strike_ms += dt * 1000.0

    def draw_emissive(self, surf, cam, alpha=None):
        self._draw_swing_lmb(surf, cam, alpha, SWING_COLOR)

    # ── Sérárás: Hnífakast ────────────────────────
    def secondary(self, pressed, dt):
        if not pressed or not self._begin_special():
            return False
        rmb = self.cfg["rmb"]
        count, spread = rmb["count"], rmb["spread"]
        base = self.aim_angle()
        bonus = self.damage_bonus(False)
        for i in range(count):
            offset = spread * (i / (count - 1) - 0.5) if count > 1 else 0.0
            a = math.radians(base + offset)
            self._spawn(Vector2(math.cos(a), math.sin(a)), rmb, sprite="w_sax",
                        bonus=bonus, crit=self.crit(special=True))
        self._end_special()
        return True


class Slongva(Weapon):
    """Slöngva: Steinn (skot, ekkert lýsi) og Glóðarsteinn sem springur.
    Passive: lýsisdropar falla með líkunum drop_chance (0.3)."""

    weapon_id = "slongva"

    def modify_stat(self, name, value):
        if name == "drop_chance":
            return self.cfg["drop_chance"]
        return value

    # ── Grunnárás: Steinn ─────────────────────────
    def primary(self, pressed, held, dt):
        if not (pressed or held) or self.primary_cd_ms > 0 or not self._can_attack():
            return False
        lmb = self.cfg["lmb"]
        self._spawn(self.aim_dir(), lmb, color=STONE_COLOR,
                    bonus=self.damage_bonus(False), crit=self.crit())
        if lmb["oil"]:
            self.owner.lantern.gain(lmb["oil"], "melee")
        self.primary_cd_ms = float(lmb["interval_ms"])
        self._begin_attack()
        self._emit("attack_used", slot="lmb", cooldown_ms=self.primary_cd_ms)
        # V22: hvert skot Steins heyrist (hljóðið `sling`); attack_used lmb er hljóðlaust
        self._emit("weapon_shot", weapon=self.weapon_id, pos=Vector2(self.owner.pos))
        return True

    # ── Sérárás: Glóðarsteinn ─────────────────────
    def secondary(self, pressed, dt):
        if not pressed or not self._begin_special():
            return False
        rmb = self.cfg["rmb"]
        self._spawn(self.aim_dir(), rmb, color=EMBER_STONE_COLOR,
                    blast_radius=rmb["blast_radius"], light_ms=rmb["light_ms"],
                    bonus=self.damage_bonus(False), crit=self.crit(special=True))
        self._end_special()
        return True


class Galdrastafur(Weapon):
    """Galdrastafur: Ljósblik (+2 lýsi) og Ljósör sem lýsir og fer í gegnum 3.
    Passive: Blossi kostar flare_discount (5) lýsi minna."""

    weapon_id = "stafur"

    # ── Grunnárás: Ljósblik ───────────────────────
    def primary(self, pressed, held, dt):
        if not self._primary_ready(pressed, held):
            return False
        self._swing_lmb(self.cfg["lmb"]["damage"])
        return True

    def draw_emissive(self, surf, cam, alpha=None):
        self._draw_swing_lmb(surf, cam, alpha, LIGHT_COLOR)

    def modify_stat(self, name, value):
        if name == "flare_cost":
            return max(0, value - self.cfg["flare_discount"])
        return value

    # ── Sérárás: Ljósör ───────────────────────────
    def secondary(self, pressed, dt):
        if not pressed or not self._begin_special():
            return False
        rmb = self.cfg["rmb"]
        self._spawn(self.aim_dir(), rmb, color=LIGHT_COLOR,
                    light_radius=rmb["light_radius"], streak=LIGHT_ARROW_STREAK_PX,
                    bonus=self.damage_bonus(False), crit=self.crit(special=True))
        self._end_special()
        return True


WEAPON_CLASSES = {"atgeir": Atgeir, "sax": Sax, "slongva": Slongva, "stafur": Galdrastafur}

# ── X17 (samsetning b5) ── klasar efnispakka sem skráðir voru sem strengir
from ..content import bind_classes as _bind_classes   # noqa: E402
_bind_classes("weapons", WEAPON_CLASSES)
