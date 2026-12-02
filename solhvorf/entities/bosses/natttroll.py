"""Nátttröllið (kafli 12, „Boss 1: Nátttröllið“): Jarðhögg, Grjótkast, Áhlaup og Öskur.

Kjarnareglan Dagar uppi: meðan tröllið er vankað eftir Áhlaup og stendur í ljósi
frá Blossa eða logandi eldstæði (lampinn telur ekki) tekur það
`daybreak_mult` × damage og vankið lengist einu sinni um `daybreak_extra_ms`.
"""

import math
import random

import pygame
from pygame.math import Vector2

from ...combat.collision import Attack, move_circle, raycast_wall
from ...config import TILE
from ...render import anim
from ...render.assets import sprite_data
from ..entity import Entity
from .base import Boss
from ...core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

DAYBREAK_LIGHT_KINDS = ("flare", "brazier")     # lampinn telur ekki (kafli 12)
DAYBREAK_GRAY_MS = 400          # tröllið verður grátt á 400 ms (kafli 16)
DAYBREAK_COLOR = (185, 190, 208)    # #B9BED0, litur petrify-agnanna (kafli 16)
BOULDER_TRIES = 20              # tilraunir til að finna gólfblett fyrir hnullung


# ══ Teikning (áfangi 2, P11: Nátttröllið sem atriði) ══════════════════
# Aðeins útlit: ekkert hér breytir stöðu, tímum, árásum eða atburðum. Allar myndir
# eru búnar til einu sinni (cache eftir grunnmynd, speglun og þrepi), aldrei per ramma.
SPRITE_PAD = 1                  # útlínan: grid-hnit + 1
# Innkoma (intro_ms 3200; nafnspjaldið 2200–3200 í run.py)
INTRO_EYES_ON = ((1200, 1280), (1360, 1420), (1500, 1e9))   # augun kvikna (blikk, svo stöðug)
INTRO_EYE_HALO_MS = (1500, 2900)        # sterkur bjarmi um augun í myrkrinu
INTRO_SHUDDER_MS = (1200, 2700)         # klettamyndin skelfur
INTRO_SHUDDER_EVERY = 3                 # skelfur í öðru hverju 50 ms bili af þremur
INTRO_REVEAL_MS = (1700, 2700)          # klettaskelin hrynur af, ofan frá og niður
INTRO_REVEAL_STEP = 4                   # raðir í hverju þrepi afhjúpunar
INTRO_CHIPS = 18                        # steinflísar sem hrynja af klettamyndinni
INTRO_CHIPS_MS = (600, 2700)
INTRO_CHIP_FALL_MS = 420
CHIP_GRAVITY = 520.0                    # px/s²
SILHOUETTE_DARK = (26, 27, 38)
SILHOUETTE_MID = (58, 60, 78)
SILHOUETTE_RIM = (118, 116, 140)
CHIP_COLORS = ((70, 72, 90), (118, 116, 140))
# Hrammur: lyftir sér seinni hluta aðdragandans og skellur niður
SLAM_RISE_FROM = 0.55                   # hlutfall aðdraganda (fyrst hnipr, svo lyfting)
SLAM_LIFT_PX = 7
# Fasar: roðnar, glóandi sprungur í húðinni (emissive)
ANGER_COLOR = (150, 52, 48)
ANGER_MIX = {2: 0.12, 3: 0.22}
TRANSITION_MIX = 0.38                   # roði í fasaskiptum (milli hvítu blikkanna)
PHASE_CRACKS = {1: 0, 2: 3, 3: 8}       # fjöldi glóandi sprungna
SKIN_CRACK = (58, 22, 26)               # sprunga í húðinni (aðallag)
GLOW = (240, 138, 60)                   # #F08A3C rauðgul glóð
GLOW_HOT = (255, 209, 102)              # #FFD166
GLOW_HALO = 0.32
GLOW_PULSE_MS = {2: 900, 3: 560}
GLOW_ALPHA = (150, 205, 255)            # þrjú þrep púls
EYE_HALO = {1: 0, 2: 2, 3: 3}           # bjarmi augna eftir fasa (þrep)
EYE_HALO_LEVELS = {1: (0.22, 0.0), 2: (0.36, 0.14), 3: (0.55, 0.26)}   # (nágrannar, 2 px)
EYE_ROW_BOTTOM = 12                     # augun eru í röðum 10–11 myndarinnar
# Steinn (Dagar uppi og dauði)
STONE_ROWS = (5, 46)                    # raðir líkamans í myndinni (efst, neðst + 1)
STONE_ROW_STEP = 2
STONE_CRACK_MS = 260                    # ný þrep sprungna eftir að steinninn er heill
STONE_CRACK_STAGES = (0, 3, 6, 10)
STONE_CRACK = (85, 90, 110)             # #555A6E
STONE_CRACK_LIP = (222, 226, 236)
# Dauði (death_ms 2500): stirðnar, steinn frá fótum og upp, sprungur, molnar
DEATH_PETRIFY_MS = 1100
DEATH_CRACK_MS = (1100, 1600)
DEATH_CRUMBLE_MS = (1600, 2500)
DEATH_FADE_FROM = 2200
DEATH_CRUMBLE_STEPS = 4

# ── V33 · teiknaðir rammar (gridin í content/packs/v33_bossar.py; X17: settið er fyllt
# hér, þar sem pygame er þegar til staðar). Gangan: grunnur, step_0, grunnur, step_1. ──
anim.FRAMESETS.setdefault("natttroll", {
    "walk": ("natttroll", "natttroll_step_0", "natttroll", "natttroll_step_1"),
    "telegraph_slam": ("natttroll_slam_up",),           # eftir SLAM_RISE_FROM (frame_key)
    "active_slam": ("natttroll_slam_down",),
    "recover_slam": ("natttroll_slam_down",),           # fyrstu 140 ms hvíldar
    "telegraph_boulders": ("natttroll_throw",),
    "telegraph_charge": ("natttroll_charge",),
    "active_charge": ("natttroll_charge",),
    "telegraph_roar": ("natttroll_roar",),
    "active_roar": ("natttroll_roar",),
})

PHASE_CRACK_STARTS = (          # grid-hnit (x, y, hliðarstefna); fyrstu 3 í 2. fasa
    (23, 17, -1), (40, 16, 1), (8, 16, -1), (29, 23, 1),
    (3, 26, 1), (44, 27, -1), (15, 36, 1), (32, 36, -1),
)
STONE_CRACK_STARTS = (          # raðað ofan frá
    (24, 5, 1), (19, 6, -1), (6, 14, 1), (42, 14, -1), (30, 18, 1),
    (16, 24, -1), (2, 30, 1), (46, 30, -1), (14, 38, 1), (34, 38, -1),
)
PHASE_CRACK_LEN = 7
STONE_CRACK_LEN = 9
CRACK_SEED = 0x7A11
STONE_SEED = 0x57013

_variants = {}                  # (grunnmynd, tegund, ...) -> Surface
_shapes = {}                    # nafn sprite -> lögun líkamans (grid)
_alloc = [0]                    # fjöldi mynda sem hafa verið búnar til (próf)


def alloc_count():
    return _alloc[0]


def _rgb(c):
    col = pygame.Color(c)
    return (col.r, col.g, col.b)


def _mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _scale(c, k):
    return tuple(max(0, min(255, int(round(v * k)))) for v in c)


def _walk_cracks(skin, starts, seed, length):
    """Sprungur sem slembiganga niður eftir húðinni (grid + pad hnit)."""
    rng = random.Random(seed)
    out = []
    for sx, sy, side in starts:
        x, y = sx + SPRITE_PAD, sy + SPRITE_PAD
        if (x, y) not in skin:
            near = [p for p in skin if abs(p[0] - x) <= 2 and abs(p[1] - y) <= 2]
            if not near:
                out.append([])
                continue
            x, y = min(near, key=lambda p: (abs(p[0] - x) + abs(p[1] - y), p))
        path = [(x, y)]
        for i in range(length - 1):
            opts = ((side, 1, 3), (0, 1, 3), (side, 0, 1), (-side, 1, 1))
            valid = [(dx, dy, w) for dx, dy, w in opts
                     if (x + dx, y + dy) in skin and (x + dx, y + dy) not in path]
            if not valid:
                break
            r = rng.random() * sum(w for _, _, w in valid)
            for dx, dy, w in valid:
                if r < w:
                    break
                r -= w
            x, y = x + dx, y + dy
            path.append((x, y))
            if i >= 2 and rng.random() < 0.2:
                bx, by = x, y
                for _ in range(2):
                    bx, by = bx - side, by + 1
                    if (bx, by) in skin and (bx, by) not in path:
                        path.append((bx, by))
        out.append(path)
    return out


def body_shape(name):
    """Lögun líkamans í myndhnitum (með útlínu): body, skin (grjóthúð), eyes, rim, size."""
    info = _shapes.get(name)
    if info is not None:
        return info
    grid = sprite_data(name)["grid"]
    h, w = len(grid), len(grid[0])
    body, skin, eyes = set(), set(), set()
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            p = (x + SPRITE_PAD, y + SPRITE_PAD)
            body.add(p)
            if ch == "*":
                eyes.add(p)
            elif ch in "gsG":
                skin.add(p)
    rim = sorted((p for p in body if (p[0], p[1] - 1) not in body), key=lambda p: (p[1], p[0]))
    info = dict(body=body, skin=skin, eyes=eyes, rim=rim,
                size=(w + 2 * SPRITE_PAD, h + 2 * SPRITE_PAD),
                phase_cracks=_walk_cracks(skin, PHASE_CRACK_STARTS, CRACK_SEED, PHASE_CRACK_LEN),
                stone_cracks=_walk_cracks(skin, STONE_CRACK_STARTS, STONE_SEED, STONE_CRACK_LEN))
    _shapes[name] = info
    return info


def _fx(x, w, flip):
    return w - 1 - x if flip else x


def _variant(key, build):
    img = _variants.get(key)
    if img is None:
        img = build()
        _variants[key] = img
        _alloc[0] += 1
    return img


def _stone_full(base, shape, flip):
    """Allur líkaminn grár steinn (útlínan óbreytt)."""
    def build():
        out = base.copy()
        w = shape["size"][0]
        tr, tg, tb = DAYBREAK_COLOR
        for (x, y) in shape["body"]:
            p = (_fx(x, w, flip), y)
            c = out.get_at(p)
            if c.a == 0:
                continue
            lum = 0.35 + 0.65 * (0.299 * c.r + 0.587 * c.g + 0.114 * c.b) / 255.0
            out.set_at(p, (int(tr * lum), int(tg * lum), int(tb * lum), c.a))
        return out
    return _variant((base, "stone", flip), build)


def _stone_cracks(out, shape, flip, n, rows=None):
    w = shape["size"][0]
    for path in shape["stone_cracks"][:n]:
        for (x, y) in path:
            if rows is not None and not rows[0] <= y < rows[1]:
                continue
            fx = _fx(x, w, flip)
            out.set_at((fx, y), STONE_CRACK)
            lip = (_fx(x + 1, w, flip), y)
            if (x + 1, y) in shape["skin"] and (x + 1, y) not in path \
                    and (rows is None or rows[0] <= y < rows[1]):
                out.set_at(lip, STONE_CRACK_LIP)


def _stone_partial(base, shape, flip, cut, from_top, cracks):
    """Steinn yfir hluta líkamans: raðir < cut (from_top) eða ≥ cut (neðan frá), með
    dithered skilum; `cracks` fyrstu sprungur steinsins í steinhlutanum."""
    def build():
        gray = _stone_full(base, shape, flip)
        w, h = shape["size"]
        out = base.copy()
        if from_top:
            rows = (0, cut)
            edge = cut
        else:
            rows = (cut, h)
            edge = cut - 1
        out.blit(gray, (0, rows[0]), (0, rows[0], w, rows[1] - rows[0]))
        if 0 <= edge < h:
            for x in range(w):
                if (x + edge) % 2 == 0:
                    out.set_at((x, edge), gray.get_at((x, edge)))
        if cracks:
            _stone_cracks(out, shape, flip, cracks, rows)
        return out
    return _variant((base, "stone_part", flip, cut, from_top, cracks), build)


def _stone_cracked(base, shape, flip, cracks):
    def build():
        out = _stone_full(base, shape, flip).copy()
        _stone_cracks(out, shape, flip, cracks)
        return out
    if cracks <= 0:
        return _stone_full(base, shape, flip)
    return _variant((base, "stone_cracked", flip, cracks), build)


def _silhouette(base, shape, flip, cut=0):
    """Dökk klettamynd; raðir < cut sýna raunverulega tröllið (skelin hrunin af)."""
    def build():
        out = base.copy()
        w = shape["size"][0]
        rim = set(shape["rim"])
        for (x, y) in shape["body"]:
            if y < cut or (y == cut and (x + y) % 2 == 0):
                continue
            p = (_fx(x, w, flip), y)
            c = base.get_at(p)
            if c.a == 0:
                continue
            if (x, y) in rim:
                col = SILHOUETTE_RIM
            else:
                lum = (0.299 * c.r + 0.587 * c.g + 0.114 * c.b) / 255.0
                col = _mix(SILHOUETTE_DARK, SILHOUETTE_MID, min(1.0, lum * 1.4))
            out.set_at(p, (*col, c.a))
        return out
    return _variant((base, "silhouette", flip, cut), build)


def _angry(base, shape, flip, phase, mix):
    """Roðin húð með dökkum sprungum (2. og 3. fasi; sterkari í fasaskiptum)."""
    def build():
        out = base.copy()
        w = shape["size"][0]
        for (x, y) in shape["skin"]:
            p = (_fx(x, w, flip), y)
            c = out.get_at(p)
            out.set_at(p, (*_mix((c.r, c.g, c.b), ANGER_COLOR, mix), c.a))
        for path in shape["phase_cracks"][:PHASE_CRACKS[phase]]:
            for (x, y) in path:
                out.set_at((_fx(x, w, flip), y), SKIN_CRACK)
        return out
    return _variant((base, "angry", flip, phase, mix), build)


def _glow(base, shape, flip, phase):
    """Emissive: glóð í sprungunum (rauðgul, heitari kjarni) og daufur bjarmi."""
    def build():
        w, h = shape["size"]
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        out.fill((0, 0, 0, 0))
        paths = shape["phase_cracks"][:PHASE_CRACKS[phase]]
        crack = {p for path in paths for p in path}
        halo = _scale(GLOW, GLOW_HALO)
        for (x, y) in crack:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q in shape["body"] and q not in crack:
                    out.set_at((_fx(q[0], w, flip), q[1]), halo)
        for path in paths:
            for i, (x, y) in enumerate(path):
                out.set_at((_fx(x, w, flip), y), GLOW_HOT if i % 3 == 1 else GLOW)
        return out
    return _variant((base, "glow", flip, phase), build)


def _eye_halo(eyes_img, shape, flip, level):
    """Bjarmi um augun (emissive), teiknaður á undan augunum."""
    def build():
        w, h = shape["size"]
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        out.fill((0, 0, 0, 0))
        near, far = EYE_HALO_LEVELS[level]
        eye_col = None
        pts = []
        for (x, y) in shape["eyes"]:
            p = (_fx(x, w, flip), y)
            c = eyes_img.get_at(p)
            if c.a:
                eye_col = (c.r, c.g, c.b)
                pts.append(p)
        if eye_col is None:
            return out
        eyes = set(pts)
        for (x, y) in pts:
            if far > 0:
                for dx, dy in ((2, 0), (-2, 0), (0, 2), (0, -2)):
                    q = (x + dx, y + dy)
                    if q not in eyes and 0 <= q[0] < w and 0 <= q[1] < h:
                        out.set_at(q, _scale(eye_col, far))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q not in eyes and 0 <= q[0] < w and 0 <= q[1] < h:
                        out.set_at(q, _scale(eye_col, near))
        return out
    return _variant((eyes_img, "eye_halo", flip, level), build)


def _in_windows(t, windows):
    return any(a <= t < b for a, b in windows)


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

    def hall_braziers(self):
        """Eldstæði salarins: `world.hall_braziers()` ef það er til, annars
        `world.braziers` (sama mynstur og Grýla; v3 · V01: Öskrið slekkur aðeins í
        salnum, ekki á eldstæðum annars staðar á hæðinni)."""
        fn = getattr(self.world, "hall_braziers", None)
        if callable(fn):
            return list(fn())
        return list(getattr(self.world, "braziers", ()) or ())

    def enter_active_roar(self):
        self.warning = None
        cfg = self.pattern_cfg("roar")
        for b in self.hall_braziers():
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

    # ── Teikning: ástand sýningarinnar (aðeins lesið úr stöðu Bossins) ──
    def shape(self):
        return body_shape(self.frame_name())

    def frame_key(self):
        """V33: fyrri hluti aðdraganda Jarðhöggs (hnipur) er grunngridið; hrammurinn fer
        á loft frá SLAM_RISE_FROM."""
        if self.pattern == "slam" and self.fsm.state == "telegraph" and not self.dead                 and (self.tele_ms <= 0 or self.fsm.time_ms / self.tele_ms < SLAM_RISE_FROM):
            return None
        return super().frame_key()

    def intro_ms(self):
        """Tími frá upphafi innkomu (ms) meðan tröllið er í innkomu, annars None."""
        if self.dead or self.fsm.state != "intro":
            return None
        return self.fsm.time_ms

    @staticmethod
    def stone_cut(f, from_top):
        """Röð skilanna þegar hlutfallið f af líkamanum er orðið að steini."""
        lo, hi = STONE_ROWS
        span = hi - lo
        n = int(math.ceil(f * span / STONE_ROW_STEP)) * STONE_ROW_STEP
        n = max(0, min(span, n))
        return lo + n if from_top else hi - n

    def daybreak_cracks(self):
        if self.gray_fraction() < 1.0:
            return 0
        stage = 1 + int((self.daybreak_ms - DAYBREAK_GRAY_MS) // STONE_CRACK_MS)
        return STONE_CRACK_STAGES[max(1, min(len(STONE_CRACK_STAGES) - 1, stage))]

    def death_cracks(self):
        ms = self.death_ms
        a, b = DEATH_CRACK_MS
        if ms < a:
            return 0
        if ms >= b:
            return STONE_CRACK_STAGES[-1]
        stage = 1 + int((ms - a) / ((b - a) / (len(STONE_CRACK_STAGES) - 1)))
        return STONE_CRACK_STAGES[min(len(STONE_CRACK_STAGES) - 1, stage)]

    def crumble_fraction(self):
        """0–1: hve langt tröllið er komið í að molna (aðeins í dauða)."""
        if not self.dead:
            return 0.0
        a, b = DEATH_CRUMBLE_MS
        return max(0.0, min(1.0, (self.death_ms - a) / (b - a)))

    def lift_px(self):
        """Hve hátt tröllið lyftir sér seinni hluta aðdraganda hrammsins (px, teikning)."""
        if self.dead or self.pattern != "slam" or self.fsm.state != "telegraph" \
                or self.tele_ms <= 0:
            return 0
        t = self.fsm.time_ms / self.tele_ms
        if t < SLAM_RISE_FROM:
            return 0
        u = min(1.0, (t - SLAM_RISE_FROM) / (1.0 - SLAM_RISE_FROM))
        return int(round(SLAM_LIFT_PX * (1.0 - (1.0 - u) ** 2)))

    def eyes_lit(self):
        t = self.intro_ms()
        if t is not None:
            return _in_windows(t, INTRO_EYES_ON)
        if self.dead:
            if self.death_ms >= DEATH_PETRIFY_MS:
                return False
            return self.stone_cut(self.death_ms / DEATH_PETRIFY_MS, False) > EYE_ROW_BOTTOM - 2
        f = self.gray_fraction()
        if f > 0:
            return self.stone_cut(f, True) < EYE_ROW_BOTTOM
        return True

    def eye_halo_level(self):
        t = self.intro_ms()
        if t is not None:
            return 3 if _in_windows(t, (INTRO_EYE_HALO_MS,)) else 1
        if self.dead or self.gray_fraction() > 0:
            return 0
        if self.fsm.state == "transition":
            return 3
        return EYE_HALO[self.phase]

    def glow_alpha(self):
        """Alpha glóðarinnar í sprungunum (0 = engin): púlsar í þremur þrepum."""
        if self.dead or self.phase < 2 or self.intro_ms() is not None \
                or self.gray_fraction() > 0:
            return 0
        if self.fsm.state == "transition":
            return GLOW_ALPHA[-1]
        period = GLOW_PULSE_MS[self.phase]
        idx = int(self.anim_ms // (period / 4.0)) % 4
        return GLOW_ALPHA[(0, 1, 2, 1)[idx]]

    # ── Teikning: hreyfimyndir ──
    def anim_state_pose(self):
        state = self.fsm.state
        ms = self.fsm.time_ms
        if state == "intro":
            if ms < INTRO_REVEAL_MS[1]:
                # Klettamynd: hreyfist ekki, en skelfur þegar augun kvikna.
                if _in_windows(ms, (INTRO_SHUDDER_MS,)) \
                        and int(ms // anim.SHIVER_MS) % INTRO_SHUDDER_EVERY == 0:
                    return anim.Pose(dx=anim.shiver_dx(ms))
                return anim.NEUTRAL
            return super().anim_state_pose()
        if self.hit_flash_ms <= 0 and self.pattern in ("slam", "roar"):
            big = self.anim_big()
            if self.pattern == "slam":
                if state == "telegraph" and self.tele_ms > 0:
                    t = ms / self.tele_ms
                    if t >= SLAM_RISE_FROM:         # rís upp á tærnar með hnefana á lofti
                        return anim.Pose(dh=big, dw=-big, dx=anim.tremble(ms, t))
                elif state == "active":             # skellur niður
                    return anim.Pose(dh=-2 * big, dw=2 * big)
            else:
                if state == "telegraph":            # fyllir lungun, hallar sér aftur
                    return anim.Pose(dh=big, lean=-self.facing)
                if state == "active":               # öskrar: þenst út og titrar
                    return anim.Pose(dh=big, dw=big, dx=anim.shiver_dx(ms))
        return super().anim_state_pose()

    def anim_pose(self):
        if self.dead and Entity.assets is not None and self.sprite:
            ms = self.death_ms
            if ms < DEATH_PETRIFY_MS:                   # stirðnar: skelfur
                return anim.Pose(dx=anim.shiver_dx(ms))
            if ms < DEATH_CRUMBLE_MS[0]:                # steinn: hreyfist ekki
                return anim.NEUTRAL
            q = min(DEATH_CRUMBLE_STEPS - 1, int(self.crumble_fraction() * DEATH_CRUMBLE_STEPS))
            f = (q + 1) / DEATH_CRUMBLE_STEPS
            size = self.anim_size()
            return anim.Pose(dh=-int(round(size * 0.45 * f)), dw=int(round(size * 0.1 * f)),
                             dissolve=min(3, q))
        return super().anim_pose()

    def fade_alpha(self):
        if not self.dead:
            return 255
        ms = self.death_ms
        if ms < DEATH_FADE_FROM:
            return 255
        u = (ms - DEATH_FADE_FROM) / max(1.0, float(self.cfg["death_ms"]) - DEATH_FADE_FROM)
        return (200, 120, 50)[min(2, int(u * 3))]

    # ── Teikning: myndir ──
    def gray_fraction(self):
        if not self.daybreak or self.dead:
            return 0.0
        return min(1.0, self.daybreak_ms / DAYBREAK_GRAY_MS)

    def sprite_image(self):
        img = super().sprite_image()
        if self.hit_flash_ms > 0 or self.transition_white():
            return img
        shape = self.shape()
        flip = self.facing == -1
        if self.dead:
            ms = self.death_ms
            if ms < DEATH_PETRIFY_MS:                   # steinn frá fótum og upp
                cut = self.stone_cut(ms / DEATH_PETRIFY_MS, False)
                if cut >= STONE_ROWS[1]:
                    return img
                return _stone_partial(img, shape, flip, cut, False, 0)
            return _stone_cracked(img, shape, flip, self.death_cracks())
        t = self.intro_ms()
        if t is not None:
            a, b = INTRO_REVEAL_MS
            if t < a:
                return _silhouette(img, shape, flip, 0)
            if t < b:
                span = STONE_ROWS[1] - STONE_ROWS[0]
                n = int((t - a) / (b - a) * span / INTRO_REVEAL_STEP) * INTRO_REVEAL_STEP
                return _silhouette(img, shape, flip, STONE_ROWS[0] + n)
            return img
        f = self.gray_fraction()
        if f > 0:                                       # Dagar uppi: steinn ofan frá
            if f >= 1.0:
                return _stone_cracked(img, shape, flip, self.daybreak_cracks())
            cut = self.stone_cut(f, True)
            if cut <= STONE_ROWS[0]:
                return img
            return _stone_partial(img, shape, flip, cut, True, 0)
        if self.fsm.state == "transition":
            return _angry(img, shape, flip, max(2, self.phase), TRANSITION_MIX)
        if self.phase >= 2:
            return _angry(img, shape, flip, self.phase, ANGER_MIX[self.phase])
        return img

    # ── Teikning: lög ──
    def draw(self, surf, cam, alpha):
        if not self.sprite or Entity.assets is None:
            return
        if not self.seen() or not self.show_sprite():
            return
        a = self.fade_alpha()
        if a <= 0:
            return
        sx, sy = self.screen_pos(cam, alpha)
        pose = self.anim_pose()
        lift = self.lift_px()
        if not self.dead:
            self.draw_shadow(surf, sx, sy, pose.shifted(dy=-lift) if lift else pose)
        img = self.sprite_image()
        left, top = self.sprite_topleft(img, sx, sy)
        self.blit_posed(surf, img, pose, self.anim_geometry(False), left, top - lift, a)
        t = self.intro_ms()
        if t is not None:
            self._draw_intro_chips(surf, left, top, t)

    def _draw_intro_chips(self, surf, left, top, t):
        """Steinflísar hrynja af klettamyndinni (lokuð formúla út frá tíma innkomu)."""
        a, b = INTRO_CHIPS_MS
        if not a <= t < b + INTRO_CHIP_FALL_MS:
            return
        shape = self.shape()
        rim = shape["rim"]
        if not rim:
            return
        w, h = shape["size"]
        flip = self.facing == -1
        ground = top + h - SPRITE_PAD - 1
        for i in range(INTRO_CHIPS):
            t0 = a + (b - a) * i / INTRO_CHIPS
            age = t - t0
            if not 0 <= age < INTRO_CHIP_FALL_MS:
                continue
            x, y = rim[(i * 37) % len(rim)]
            s = age / 1000.0
            drift = (1 if i % 2 else -1) * s * 16
            px = left + _fx(x, w, flip) + drift
            py = min(ground, top + y + 0.5 * CHIP_GRAVITY * s * s)
            size = 1 if i % 3 == 0 else 2
            fill_clipped(surf, CHIP_COLORS[i % 2], (int(round(px)), int(round(py)), size, size))

    def draw_emissive(self, surf, cam, alpha):
        if not self.sprite or Entity.assets is None or not self.seen():
            return
        a = self.fade_alpha()
        if a > 0:
            self._draw_glow(surf, cam, alpha, a)
        if self.dead:
            return
        if self.warning is not None:
            self.warning.draw_emissive(surf, cam, alpha)
        if self.dazed:
            self.draw_stun_stars(surf, cam, alpha)

    def _draw_glow(self, surf, cam, alpha, a):
        """Glóð í sprungum (2. og 3. fasi), bjarmi augna og augun sjálf (emissive)."""
        sx, sy = self.screen_pos(cam, alpha)
        pose = self.anim_pose()
        geom = self.anim_geometry(False)
        flip = self.facing == -1
        shape = self.shape()
        eyes = Entity.assets.sprite(self.frame_name(), flip=flip, eyes=True)
        left, top = self.sprite_topleft(eyes, sx, sy)
        top -= self.lift_px()
        ga = self.glow_alpha()
        if ga > 0:
            glow = _glow(eyes, shape, flip, max(2, self.phase))
            self.blit_posed(surf, glow, pose, geom, left, top, min(a, ga))
        if not self.eyes_lit():
            return
        level = self.eye_halo_level()
        if level:
            self.blit_posed(surf, _eye_halo(eyes, shape, flip, level), pose, geom, left, top, a)
        self.blit_posed(surf, eyes, pose, geom, left, top, a)


__all__ = ["Natttroll", "DAYBREAK_LIGHT_KINDS", "DAYBREAK_GRAY_MS", "body_shape",
           "alloc_count"]
