"""v3 · V28 · Þrjú ný vopn (PLAN-V3.md, V28): Rimmugýgur, Bogi og Fótbítur.

Hver klasi er beint undirklasi `Weapon` (combat/weapons.py skilgreinir áfram nákvæmlega
fimm klasa) og er skráður sem strengur úr efnispakkanum `content/packs/v28_vopn.py`
(`reg.weapon(..., cls="combat.v28_vopn:Klasi")`). Allar tölur koma úr `WEAPONS[id]`.

- **Rimmugýgur** (öxi Skarphéðins): högg á SLEPPTU. Haldið ≥ `lmb["charge_ms"]` →
  Hringhögg (`lmb["spin"]`, 360°), annars venjulegt högg. `speed_mult` × `charge_speed_mult`
  meðan hlaðið er; passive `dash_cd_mult` × `dash_cooldown_mult`. RMB Skrið:
  `Player.slide(...)` í miðunarátt (lengra ef hún byrjar á svelli), damage einu sinni á hvern
  óvin innan `rmb["radius"]` frá slóðinni.
- **Bogi** (bogi Gunnars): dregið skot á SLEPPTU; damage, hraði og drægni línulega frá
  `*_min` að fullu gildi á `draw_ms`; fulldregið fer í gegnum `pierce_full`; minnst
  `interval_ms` milli skota; `speed_mult` × `draw_speed_mult` meðan dregið er; fulldregið
  skot sem hittir gefur `oil_full`. RMB Örvadrífa: `count` örvar í `spread`° blævæng.
  Passive Glóðarör: ör sem flýgur innan `glow["radius_px"]` frá logandi eldstæði
  (`world.braziers`) kviknar: damage × `damage_mult`, `light_radius`.
- **Fótbítur** (sverð og skjöldur): sveifla; RMB Bera af sér: gluggi `window_ms` þar sem
  `Player.guard_hook` ver EITT högg og lokar glugganum. Árásarmaðurinn (ekki Boss) vankast
  `stun_ms` og tekur × `stun_damage_mult` á meðan (`CollisionSystem.damage_mods`); skot
  óvinar sem hittir, eða er innan `reflect_px` meðan glugginn er opinn, kastast til baka
  (eigandi Sunna, `reflect_damage`); +`oil` lýsi. Á móti Boss: ekkert vank, en næsta
  sveifla innan `boss_window_ms` gerir × `boss_mult`.

Innflutningur: `combat.weapons` er fluttur inn á UNDAN þessari einingu (bind_classes neðst í
weapons.py sækir klasana hingað); þeir sem flytja inn þessa einingu beint flytja fyrst inn
`combat.weapons` (addons/v28_vopn.py, prófin).

Glóðarör og endurkast eru í vopninu sjálfu (`update` skoðar eigin örvar og skot óvina í
`world.projectiles`), svo `entities/projectile.py` er óbreytt.
"""

import math

from pygame.math import Vector2

from .collision import has_los, swept_hit
from .weapons import SWING_COLOR, Weapon, _tick

ARROW_SPRITE = "w_or"
_EPS = 1e-6
# Viðbót ritara: sama skot/árás sem var varin meiðir ekki aftur strax í næsta ramma (árás
# sem er enn virk, hleðsla Bossa); annað högg úr öðrum uppruna meiðir eins og venjulega.
PARRY_SAME_SOURCE_MS = 400
TRAIL_MS = 260                  # slóð Skriðs dofnar (aðeins útlit, addons/v28_vopn.py)
SPIN_RING_MS = 220              # hringur Hringhöggs (aðeins útlit)


def _lerp(a, b, t):
    return a + (b - a) * t


def _is_projectile(obj):
    return (obj is not None and not isinstance(obj, str) and hasattr(obj, "velocity")
            and hasattr(obj, "hit_ids") and hasattr(obj, "owner"))


def _is_boss(obj):
    return getattr(obj, "boss_id", None) is not None


# ══ Rimmugýgur ═════════════════════════════════════
class Rimmugygur(Weapon):
    weapon_id = "rimmugygur"

    def __init__(self, owner, world):
        super().__init__(owner, world)
        self.charging = False
        self.charge_ms = 0.0
        self.last_strike = None         # "hit" eða "spin" (próf)
        self.spin_ms = None             # aldur hrings Hringhöggs (ms), None = enginn
        self._arc = self.cfg["lmb"]["arc"]
        self._range = self.cfg["lmb"]["range"]
        self._slide_from = None
        self._slide_hit = set()
        self.trail = []                 # [[(x0, y0), (x1, y1), aldur ms]] (addons/v28_vopn.py)

    @property
    def charged(self):
        """True þegar haldið hefur verið nógu lengi fyrir Hringhögg."""
        return self.charging and self.charge_ms >= self.cfg["lmb"]["charge_ms"] - _EPS

    def modify_stat(self, name, value):
        if name == "dash_cd_mult":
            return value * self.cfg["dash_cooldown_mult"]
        if name == "speed_mult" and self.charging:
            return value * self.cfg["lmb"]["charge_speed_mult"]
        return value

    # ── Grunnárás: högg á slepptu ─────────────────
    def primary(self, pressed, held, dt):
        if not self._can_attack():
            self.charging = False
            self.charge_ms = 0.0
            return False
        ms = dt * 1000.0
        if self.charging:
            if held:
                self.charge_ms += ms
                return False
            charge = self.charge_ms
            self.charging = False
            self.charge_ms = 0.0
            self._strike(charge)
            return True
        if not (pressed or held) or self.primary_cd_ms > 0:
            return False
        if not held:                    # ýtt og sleppt áður en skrefið kom: venjulegt högg
            self._strike(0.0)
            return True
        self.charging = True
        self.charge_ms = ms
        return True

    def _strike(self, charge_ms):
        lmb = self.cfg["lmb"]
        if charge_ms >= lmb["charge_ms"] - _EPS:
            spin = lmb["spin"]
            self._arc, self._range = spin["arc"], spin["range"]
            self._swing(spin["damage"], spin["arc"], spin["range"], spin["knockback_px"],
                        spin["oil"], spin["recover_ms"])
            self.last_strike = "spin"
            self.spin_ms = 0.0
        else:
            self._arc, self._range = lmb["arc"], lmb["range"]
            self._swing_lmb(lmb["damage"])
            self.last_strike = "hit"

    # ── Sérárás: Skrið ────────────────────────────
    def secondary(self, pressed, dt):
        owner = self.owner
        if not pressed or getattr(owner, "state", None) in ("dash", "hooked"):
            return False
        slide = getattr(owner, "slide", None)
        if slide is None or not self._begin_special():
            return False
        rmb = self.cfg["rmb"]
        on_ice = getattr(owner, "on_ice", None)
        dist = rmb["ice_distance"] if (on_ice is not None and on_ice()) else rmb["distance"]
        slide(self.aim_dir(), dist, rmb["ms"], rmb["iframes_ms"])
        self._slide_from = Vector2(owner.pos)
        self._slide_hit = set()
        self._end_special()
        return True

    def _sweep_slide(self):
        owner = self.owner
        start, end = self._slide_from, Vector2(owner.pos)
        collision = self.collision
        if collision is not None and (end - start).length_squared() > 0:
            rmb = self.cfg["rmb"]
            r = float(rmb["radius"])
            mid = (start + end) / 2
            reach = (end - start).length() / 2 + r
            for e in collision.near(mid, reach):
                if (id(e) in self._slide_hit or not e.alive or getattr(e, "dead", False)
                        or getattr(e, "intangible", False)):      # ── X22 ──
                    continue
                if not swept_hit(start, end, r, e.pos, e.radius):
                    continue
                self._slide_hit.add(id(e))
                collision.deal_damage(e, rmb["damage"], bonus=self.damage_bonus(False),
                                      crit=self.crit(special=True), source=owner)
            self.trail.append([(start.x, start.y), (end.x, end.y), 0.0])
        self._slide_from = end

    def update(self, dt):
        super().update(dt)
        ms = dt * 1000.0
        if self.spin_ms is not None:
            self.spin_ms += ms
            if self.spin_ms >= SPIN_RING_MS:
                self.spin_ms = None
        if self.trail:
            for seg in self.trail:
                seg[2] += ms
            self.trail = [s for s in self.trail if s[2] < TRAIL_MS]
        if self._slide_from is not None:
            self._sweep_slide()
            owner = self.owner
            if not (getattr(owner, "sliding", False) and owner.state == "dash"):
                self._slide_from = None

    def draw_emissive(self, surf, cam, alpha=None):
        self._draw_swing(surf, cam, alpha, self._arc, self._range, SWING_COLOR)


# ══ Bogi ═══════════════════════════════════════════
class Bogi(Weapon):
    weapon_id = "bogi"

    def __init__(self, owner, world):
        super().__init__(owner, world)
        self.drawing = False
        self.draw_ms = 0.0
        self.arrows = []                # [skot, fulldregið, ekin vegalengd, kviknuð, greitt]
        self.last_shot = None           # (damage, speed, range, pierce) síðasta skots (próf)

    def draw_fraction(self):
        if not self.drawing:
            return 0.0
        return max(0.0, min(1.0, self.draw_ms / self.cfg["lmb"]["draw_ms"]))

    def shot_params(self, draw_ms):
        """(damage, hraði, drægni, pierce) skots sem er dregið draw_ms."""
        lmb = self.cfg["lmb"]
        t = max(0.0, min(1.0, draw_ms / lmb["draw_ms"]))
        full = draw_ms >= lmb["draw_ms"] - _EPS
        damage = int(round(_lerp(lmb["damage_min"], lmb["damage"], t)))
        speed = _lerp(lmb["speed_min"], lmb["speed"], t)
        rng = _lerp(lmb["range_min"], lmb["range"], t)
        return damage, speed, rng, (lmb["pierce_full"] if full else 1)

    def modify_stat(self, name, value):
        if name == "speed_mult" and self.drawing:
            return value * self.cfg["lmb"]["draw_speed_mult"]
        return value

    # ── Grunnárás: dregið skot ────────────────────
    def primary(self, pressed, held, dt):
        if not self._can_attack():
            self.drawing = False
            self.draw_ms = 0.0
            return False
        ms = dt * 1000.0
        if self.drawing:
            if held:
                self.draw_ms += ms
                return False
            drawn = self.draw_ms
            self.drawing = False
            self.draw_ms = 0.0
            self._shoot(drawn)
            return True
        if not (pressed or held) or self.primary_cd_ms > 0:
            return False
        if not held:
            self._shoot(0.0)
            return True
        self.drawing = True
        self.draw_ms = ms
        return True

    def _shoot(self, drawn_ms):
        lmb = self.cfg["lmb"]
        damage, speed, rng, pierce = self.shot_params(drawn_ms)
        full = drawn_ms >= lmb["draw_ms"] - _EPS
        spec = {"speed": speed, "damage": damage, "radius": lmb["radius"], "range": rng,
                "pierce": pierce}
        proj = self._spawn(self.aim_dir(), spec, sprite=ARROW_SPRITE,
                           bonus=self.damage_bonus(False), crit=self.crit())
        self._track(proj, full)
        self.last_shot = (damage, speed, rng, pierce)
        self.primary_cd_ms = float(lmb["interval_ms"])
        self._begin_attack()
        self._emit("attack_used", slot="lmb", cooldown_ms=self.primary_cd_ms)
        self._emit("weapon_shot", weapon=self.weapon_id, pos=Vector2(self.owner.pos))

    def _track(self, proj, full):
        if proj is not None:
            self.arrows.append([proj, bool(full), 0.0, False, False])

    # ── Sérárás: Örvadrífa ────────────────────────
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
            proj = self._spawn(Vector2(math.cos(a), math.sin(a)), rmb, sprite=ARROW_SPRITE,
                               bonus=bonus, crit=self.crit(special=True))
            self._track(proj, False)
        self._end_special()
        return True

    # ── Glóðarör og lýsi fulldregins skots ────────
    def _own(self, rec):
        p = rec[0]
        return (p.owner == "player" and getattr(p, "sprite", None) == ARROW_SPRITE
                and p.traveled >= rec[2] - _EPS)

    def update(self, dt):
        super().update(dt)
        if not self.arrows:
            return
        glow = self.cfg["glow"]
        r2 = float(glow["radius_px"]) ** 2
        braziers = [b for b in (getattr(self.world, "braziers", None) or ())
                    if getattr(b, "lit", False)]
        keep = []
        for rec in self.arrows:
            p = rec[0]
            if not self._own(rec):
                continue
            if rec[1] and not rec[4] and p.hit_ids:
                rec[4] = True
                self.owner.lantern.gain(self.cfg["lmb"]["oil_full"], "melee")
            if not p.alive:
                continue
            rec[2] = p.traveled
            if not rec[3]:
                for b in braziers:
                    if (p.pos - b.pos).length_squared() <= r2:
                        rec[3] = True
                        p.damage = int(round(p.damage * glow["damage_mult"]))
                        p.light_radius = float(glow["light_radius"])
                        break
            keep.append(rec)
        self.arrows = keep


# ══ Fótbítur ═══════════════════════════════════════
class Fotbitur(Weapon):
    weapon_id = "fotbitur"

    def __init__(self, owner, world):
        super().__init__(owner, world)
        self.window_ms = 0.0            # gluggi Bera af sér sem eftir er
        self.boss_bonus_ms = 0.0        # næsta sveifla × boss_mult innan þessa tíma
        self.parried = 0                # varin högg (próf)
        self.parry_ms = None            # aldur síðustu varnar (útlit)
        self.dazed = {}                 # id(vera) -> [vera, ms eftir]
        self._same = None               # (uppruni, ms eftir): sami uppruni meiðir ekki strax
        self._mods_on = None            # CollisionSystem sem damage_mod er tengdur
        if hasattr(owner, "guard_hook"):
            owner.guard_hook = self._guard

    @property
    def guarding(self):
        return self.window_ms > 0

    # ── Grunnárás: sveifla ────────────────────────
    def primary(self, pressed, held, dt):
        if not self._primary_ready(pressed, held):
            return False
        lmb = self.cfg["lmb"]
        damage = lmb["damage"]
        if self.boss_bonus_ms > 0:
            damage = damage * self.cfg["rmb"]["boss_mult"]
            self.boss_bonus_ms = 0.0
        self._swing_lmb(damage)
        return True

    def draw_emissive(self, surf, cam, alpha=None):
        self._draw_swing_lmb(surf, cam, alpha, SWING_COLOR)

    # ── Sérárás: Bera af sér ──────────────────────
    def secondary(self, pressed, dt):
        if not pressed or not self._begin_special():
            return False
        self.window_ms = float(self.cfg["rmb"]["window_ms"])
        self._end_special()
        return True

    def _guard(self, player, amount, source):
        same = self._same
        if same is not None and same[1] > 0 and same[0] is source and source is not None:
            return True
        if self.window_ms <= 0:
            return False
        self._parry(source)
        return True

    def _parry(self, source):
        rmb = self.cfg["rmb"]
        self.window_ms = 0.0
        self.parried += 1
        self.parry_ms = 0.0
        if source is not None and not isinstance(source, str):
            self._same = (source, float(PARRY_SAME_SOURCE_MS))
        attacker = source
        if _is_projectile(source):
            attacker = getattr(source, "source", None)
            self._reflect(source)
        elif hasattr(source, "resolved") and hasattr(source, "phase"):
            source.resolved = True                  # árásarform (Attack) er búið
            attacker = getattr(source, "source", None)
        if attacker is not None and not isinstance(attacker, str):
            if _is_boss(attacker):
                self.boss_bonus_ms = float(rmb["boss_window_ms"])
            elif hasattr(attacker, "stun") and not getattr(attacker, "dead", False):
                attacker.stun(rmb["stun_ms"])
                self._ensure_mod()
                self.dazed[id(attacker)] = [attacker, float(rmb["stun_ms"])]
        self.owner.lantern.gain(rmb["oil"], "melee")

    def _reflect(self, p):
        rmb = self.cfg["rmb"]
        p.owner = "player"
        p.velocity = -Vector2(p.velocity)
        p.damage = int(rmb["reflect_damage"])
        p.hit_ids = set()
        p.traveled = 0.0
        p.source = self.owner
        p.bonus = 0.0
        p.crit = False
        p.pierce = 1

    def _ensure_mod(self):
        """damage_mod tengdur CollisionSystem heimsins (ný hæð fær nýtt CollisionSystem)."""
        collision = self.collision
        if collision is not None and self._mods_on is not collision:
            mods = getattr(collision, "damage_mods", None)
            if mods is not None:
                if self._damage_mod not in mods:
                    mods.append(self._damage_mod)
                self._mods_on = collision

    def _damage_mod(self, target):
        entry = self.dazed.get(id(target))
        if entry is not None and entry[0] is target and entry[1] > 0:
            return float(self.cfg["rmb"]["stun_damage_mult"])
        return 1.0

    def update(self, dt):
        super().update(dt)
        ms = dt * 1000.0
        self._ensure_mod()
        if self.window_ms > 0:
            self._reflect_near()
        self.window_ms = _tick(self.window_ms, ms)
        self.boss_bonus_ms = _tick(self.boss_bonus_ms, ms)
        if self._same is not None:
            self._same = (self._same[0], self._same[1] - ms)
            if self._same[1] <= 0:
                self._same = None
        if self.parry_ms is not None:
            self.parry_ms += ms
            if self.parry_ms >= TRAIL_MS:
                self.parry_ms = None
        if self.dazed:
            for entry in self.dazed.values():
                entry[1] -= ms
            self.dazed = {k: v for k, v in self.dazed.items()
                          if v[1] > 0 and not getattr(v[0], "dead", False)}

    def _reflect_near(self):
        """Skot óvinar innan reflect_px frá Sunnu meðan glugginn er opinn: varið (eitt)."""
        owner = self.owner
        reach = float(self.cfg["rmb"]["reflect_px"])
        near = []
        for p in list(getattr(self.world, "projectiles", None) or ()):
            if not getattr(p, "alive", False) or p.owner != "enemy":
                continue
            d = (p.pos - owner.pos).length()
            if d <= reach + owner.radius + p.radius:
                near.append(p)
        if not near:
            return
        floor = getattr(self.world, "floor", None)
        first = near[0]
        self._parry(first)
        for p in near[1:]:
            if floor is None or has_los(floor.is_wall, owner.pos, p.pos):
                self._reflect(p)


V28_CLASSES = {"rimmugygur": Rimmugygur, "bogi": Bogi, "fotbitur": Fotbitur}

# ── V28 (ákvörðun B, samsetning bylgju 6) ── Sé þessi eining flutt inn á undan
# combat.weapons bíða klasarnir hér í content._PENDING (einingin var í miðjum innflutningi
# þegar weapons batt töfluna); þeir eru bundnir núna þegar þeir eru til.
from ..content import bind_classes as _bind_classes   # noqa: E402
from .weapons import WEAPON_CLASSES as _WEAPON_CLASSES   # noqa: E402
_bind_classes("weapons", _WEAPON_CLASSES)
