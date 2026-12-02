"""V34 · Djákninn á Myrká sem atriði: innkoman á hesti, máninn, klukkan og reiðin.

Aðeins útlit. Viðbótin les stöðu Djáknans (run.boss), klukkunnar og eldstæðisins við hana
og breytir engu: engin trauma, ekkert ljós í lightmap, engin hljóð, ekkert run.rng.
Hún gerir EKKERT nema á hæð þar sem Djákninn er Boss hæðarinnar
(`run.floor_boss() == "djakni"`) utan prufuherbergisins, og sýningarhlutinn aðeins meðan
Djákninn er til.

Lög:
  draw_over       ryk undan hófunum (innkoman og Reið) og moldarslettur þegar grafir opnast
  draw_emissive   máninn á norðurvegg salarins (dofnar í viðvörun Mánans og meðan
                  eldstæðið við klukkuna er slökkt), flöktandi logi í viðvörun Mánans og
                  hljóðbylgjur klukkunnar þegar hún hringir

Hreyfing ræðst af uppsöfnuðum leiktíma (update, frýs í hit stop); hver áhrif eru lokuð
formúla (aldur → staða). Slembi: eigið random.Random úr run.ctx.seed og hæð (ALDREI
run.rng). Myndir mánans (fjögur birtustig) eru búnar til einu sinni í cache.
"""

import math
import random

import pygame

from ..config import PALETTE, TILE
from . import Addon
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

SHOW_ORDER = 26                 # á eftir show_natttroll (25)
BOSS_ID = "djakni"
SEED_SALT = 0xD7A4_0B1
FX_MAX = 40

DUST = pygame.Color(PALETTE["g"])[:3]
DUST_DARK = pygame.Color(PALETTE["G"])[:3]
SOIL = pygame.Color(PALETTE["N"])[:3]
SOIL_LIGHT = pygame.Color(PALETTE["n"])[:3]
MOON = pygame.Color(PALETTE["Y"])[:3]
MOON_RIM = pygame.Color(PALETTE["s"])[:3]
FLAME = (pygame.Color(PALETTE["o"])[:3], pygame.Color(PALETTE["y"])[:3])
BELL_WAVE = pygame.Color(PALETTE["y"])[:3]
FLAME_OUT = pygame.Color(PALETTE["K"])[:3]

# ── Máninn ──
MOON_R = 6                      # radíus (px)
MOON_LEVELS = (1.0, 0.7, 0.45, 0.22)        # birtustig (cache)
MOON_DARK_LEVEL = 3             # eldstæðið við klukkuna slökkt
MOON_HALO = 0.18                # daufur bjarmi (hlutfall af lit) í 2 px kring
# ── Viðvörun Mánans: loginn flöktir ──
FLICKER_MS = 70
# ── Ryk og mold ──
HOOF_EVERY_MS = 90              # ryk undan hófunum á þessum fresti meðan hann hreyfist hratt
HOOF_MIN_SPEED = 60.0           # px/s
DUST_LIFE_MS = 420
SOIL_LIFE_MS = 520
SOIL_BITS = 6
# ── Klukkan ──
WAVE_LIFE_MS = 700
WAVE_R = (6, 30)


def _new_surface(size):
    s = pygame.Surface(size, pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


_moon_cache = {}


def moon_image(level):
    """Máninn (birtustig `level`, vísir í MOON_LEVELS), búinn til einu sinni."""
    img = _moon_cache.get(level)
    if img is not None:
        return img
    k = MOON_LEVELS[level]
    r = MOON_R
    size = 2 * r + 5
    img = _new_surface((size, size))
    c = size // 2
    halo = tuple(int(v * k * MOON_HALO) for v in MOON)
    body = tuple(int(v * k) for v in MOON)
    rim = tuple(int(v * k) for v in MOON_RIM)
    for y in range(size):
        for x in range(size):
            d = math.hypot(x - c, y - c)
            if d <= r - 1:
                # sigðin: hægri hluti skyggður (skuggi mánans sem hverfur)
                shade = math.hypot(x - c - 3, y - c + 1) <= r - 2
                img.set_at((x, y), (*(rim if shade else body), 255))
            elif d <= r + 1.5:
                img.set_at((x, y), (*halo, 255))
    _moon_cache[level] = img
    return img


_grave_cache = {}


def grave_image(r):
    """Opin gröf (dökk hola með moldarbarmi), búin til einu sinni."""
    img = _grave_cache.get(r)
    if img is not None:
        return img
    w, h = 2 * r, r + r // 2
    img = _new_surface((w, h))
    pygame.draw.ellipse(img, (*SOIL_LIGHT, 255), (0, 0, w, h))
    pygame.draw.ellipse(img, (*SOIL, 255), (2, 2, w - 4, h - 4))
    pygame.draw.ellipse(img, (*pygame.Color(PALETTE["k"])[:3], 255), (5, 4, w - 10, h - 8))
    _grave_cache[r] = img
    return img


class _Fx:
    __slots__ = ("kind", "x", "y", "t0", "life", "parts")

    def __init__(self, kind, x, y, t0, life, parts=()):
        self.kind, self.x, self.y, self.t0, self.life = kind, x, y, t0, life
        self.parts = parts


class ShowDjakni(Addon):
    """Djákninn sem atriði: aðeins teikning; les stöðu Bossins og klukkunnar."""
    order = SHOW_ORDER

    def __init__(self, run):
        super().__init__(run)
        self._reset()

    def _reset(self):
        self.active = False
        self.t = 0.0
        self.effects = []
        self.boss = None
        self.bell = None
        self.rng = random.Random(0)
        self._hoof_ms = 0.0
        self._rings = 0
        self._zones = set()
        self.moon_pos = None

    # ── líftími ──
    def floor_ok(self):
        run = self.run
        if getattr(run, "test_room", False) or run.floor is None \
                or getattr(run.floor, "boss_room", None) is None:
            return False
        fn = getattr(run, "floor_boss", None)
        return callable(fn) and fn() == BOSS_ID

    def on_floor(self):
        self._reset()
        if not self.floor_ok():
            return
        self.active = True
        run = self.run
        ctx = run.ctx
        self.rng = random.Random((int(ctx.seed) * 1000003 + int(ctx.biome_index) * 7919)
                                 ^ SEED_SALT)
        hall = run.floor.boss_room
        self.moon_pos = ((hall.x + hall.w / 2) * TILE, hall.y * TILE - TILE // 2)

    # ── uppfærsla (aðeins lestur) ──
    def update(self, dt):
        if not self.active:
            return
        ms = dt * 1000.0
        self.t += ms
        if self.effects:
            t = self.t
            self.effects = [e for e in self.effects if t - e.t0 < e.life]
        self._track()
        boss = self.boss
        if boss is None:
            return
        self._watch_hooves(boss, dt)
        self._watch_bell()
        self._watch_graves(boss)

    def _track(self):
        b = getattr(self.run, "boss", None)
        if b is not None and b is not self.boss and getattr(b, "boss_id", None) == BOSS_ID:
            self.boss = b
            self._zones = set()
        if self.bell is None or not self.bell.alive:
            from ..entities.bosses.djakni import find_bell
            self.bell = find_bell(self.run)
            self._rings = self.bell.rings if self.bell is not None else 0

    def _add(self, fx):
        self.effects.append(fx)
        if len(self.effects) > FX_MAX:
            del self.effects[0]

    def _watch_hooves(self, boss, dt):
        if boss.dead or dt <= 0:
            self._hoof_ms = 0.0
            return
        speed = (boss.pos - boss.prev_pos).length() / dt
        if speed < HOOF_MIN_SPEED:
            self._hoof_ms = 0.0
            return
        self._hoof_ms += dt * 1000.0
        if self._hoof_ms < HOOF_EVERY_MS:
            return
        self._hoof_ms = 0.0
        rng = self.rng
        x, y = boss.pos.x, boss.pos.y + boss.radius - 2
        parts = tuple((rng.uniform(-6, 6), rng.uniform(-2, 1), rng.uniform(4, 10),
                       rng.random() < 0.5) for _ in range(3))
        self._add(_Fx("dust", x, y, self.t, DUST_LIFE_MS, parts))

    def _watch_bell(self):
        bell = self.bell
        if bell is None:
            return
        if bell.rings > self._rings:
            self._rings = bell.rings
            self._add(_Fx("wave", bell.pos.x, bell.pos.y - 4, self.t, WAVE_LIFE_MS))

    def _watch_graves(self, boss):
        """Ný gröf (svæði "grof" frá Djáknanum): moldarslettur einu sinni."""
        zones = [z for z in (getattr(self.run, "zones", ()) or ())
                 if getattr(z, "kind", None) == "grof" and getattr(z, "source", None) is boss]
        known = self._zones
        live = set()
        rng = self.rng
        for z in zones:
            k = id(z)
            live.add(k)
            if k in known:
                continue
            parts = tuple((rng.uniform(0, math.tau), rng.uniform(20, 46),
                           rng.uniform(18, 34), rng.random() < 0.5)
                          for _ in range(SOIL_BITS))
            self._add(_Fx("soil", z.pos.x, z.pos.y, self.t, SOIL_LIFE_MS, parts))
        self._zones = live

    # ── teikning ──
    def _vis(self, x, y):
        run = self.run
        if getattr(run, "see_all", False):
            return True
        return (int(x // TILE), int(y // TILE)) in run.visible

    def _seen_wall(self, x, y):
        """Máninn er á vegg: sést ef tile-ið undir honum (salurinn) hefur sést."""
        run = self.run
        if getattr(run, "see_all", False):
            return True
        tile = (int(x // TILE), int(y // TILE) + 1)
        return tile in run.visible

    def draw_over(self, surf, cam, alpha):
        if not self.active:
            return
        ox, oy = int(cam[0]), int(cam[1])
        boss, bell = self.boss, self.bell
        if (boss is not None and not boss.dead and boss.mani_warning() and bell is not None
                and int(self.t // FLICKER_MS) % 2
                and self._vis(bell.brazier.pos.x, bell.brazier.pos.y)):
            x, y = int(bell.brazier.pos.x) - ox, int(bell.brazier.pos.y) - oy - 7
            fill_clipped(surf, FLAME_OUT, (x - 3, y - 3, 6, 5))     # loginn flöktir (dofnar)
        if not self.effects:
            return
        t = self.t
        for e in self.effects:
            if e.kind == "wave" or not self._vis(e.x, e.y):
                continue
            u = (t - e.t0) / e.life
            if e.kind == "dust":
                for dx, dy, rise, dark in e.parts:
                    x = int(e.x + dx * (0.5 + u)) - ox
                    y = int(e.y + dy - rise * u) - oy
                    size = 2 if u < 0.5 else 1
                    fill_clipped(surf, DUST_DARK if dark else DUST, (x, y, size, size))
            elif e.kind == "soil":
                for a, speed, up, light in e.parts:
                    s = u * e.life / 1000.0
                    x = int(e.x + math.cos(a) * speed * s) - ox
                    y = int(e.y + math.sin(a) * speed * s * 0.6 - up * s + 60 * s * s) - oy
                    fill_clipped(surf, SOIL_LIGHT if light else SOIL, (x, y, 2, 2))

    def draw_floor(self, surf, cam, alpha):
        if not self.active or self.boss is None:
            return
        ox, oy = int(cam[0]), int(cam[1])
        for z in getattr(self.run, "zones", ()) or ():
            if getattr(z, "kind", None) != "grof" or not z.alive or z.source is not self.boss:
                continue
            if not self._vis(z.pos.x, z.pos.y):
                continue
            img = grave_image(int(z.radius))
            surf.blit(img, (int(z.pos.x) - img.get_width() // 2 - ox,
                            int(z.pos.y) - img.get_height() // 2 - oy))

    def _moon_level(self, boss):
        bell = self.bell
        if boss is not None and not boss.dead and boss.mani_warning():
            f = min(1.0, boss.fsm.time_ms / max(1.0, boss.tele_ms))
            return min(MOON_DARK_LEVEL, 1 + int(f * MOON_DARK_LEVEL))
        if bell is not None and not bell.lit:
            return MOON_DARK_LEVEL
        return 0

    def draw_emissive(self, surf, cam, alpha):
        if not self.active:
            return
        ox, oy = int(cam[0]), int(cam[1])
        boss = self.boss
        mp = self.moon_pos
        if mp is not None and self._seen_wall(*mp):
            img = moon_image(self._moon_level(boss))
            surf.blit(img, (int(mp[0]) - img.get_width() // 2 - ox,
                            int(mp[1]) - img.get_height() // 2 - oy))
        bell = self.bell
        if (boss is not None and not boss.dead and boss.mani_warning() and bell is not None
                and self._vis(bell.brazier.pos.x, bell.brazier.pos.y)):
            self._draw_flicker(surf, bell.brazier.pos, ox, oy)
        t = self.t
        for e in self.effects:
            if e.kind != "wave" or not self._vis(e.x, e.y):
                continue
            u = (t - e.t0) / e.life
            r = int(WAVE_R[0] + (WAVE_R[1] - WAVE_R[0]) * u)
            k = 1.0 - u
            col = tuple(int(v * k) for v in BELL_WAVE)
            cx, cy = int(e.x) - ox, int(e.y) - oy
            for i in range(12):                     # bogar (ekki heill hringur)
                if i % 3 == 2:
                    continue
                a = i * math.tau / 12
                fill_clipped(surf, col, (cx + int(math.cos(a) * r), cy + int(math.sin(a) * r * 0.7),
                                2, 2))

    def _draw_flicker(self, surf, pos, ox, oy):
        """Loginn á eldstæðinu flöktir (viðvörun Mánans, ekki rauð)."""
        step = int(self.t // FLICKER_MS)
        if step % 2:
            return
        x, y = int(pos.x) - ox, int(pos.y) - oy - 7
        fill_clipped(surf, FLAME[step % 4 // 2], (x - 1 + (step % 3) - 1, y - 2, 2, 3))


ADDON = ShowDjakni
