"""V35 · Lagarfljótsormurinn sem atriði: ísinn á fljótinu, innkoman, vökin og eitrið.

Aðeins útlit. Viðbótin les stöðu Ormsins (run.boss) og breytir engu: engin trauma, ekkert
ljós í lightmap, engin hljóð, ekkert run.rng. Hún gerir EKKERT nema á hæð þar sem
Ormurinn er Boss hæðarinnar (`run.floor_boss() == "ormur"`) utan prufuherbergisins.

Lög:
  bake_floor      ísinn (14 × 8 tiles á miðju salarins) einu sinni: sprungur og dökkur
                  straumur undir ísnum
  draw_floor      opið vatn vakarinnar og grænir eiturpollar (aðeins á séðum tiles)
  draw_over       innkoman: sprungur breiðast út frá miðju íssins og kryppurnar rísa ein
                  af annarri, en aðeins þar sem ljós fellur (reglan: hann sést aðeins í
                  ljósi); gárur þar sem kryppur rísa

Hreyfing ræðst af uppsöfnuðum leiktíma (update, frýs í hit stop). Slembi: eigið
random.Random úr run.ctx.seed og hæð (ALDREI run.rng). Myndir (vatn, pollur) eru búnar
til einu sinni í cache; engin ný Surface í hverjum ramma.
"""

import math
import random

import pygame

from ..config import PALETTE, TILE
from . import Addon

SHOW_ORDER = 27                 # á eftir show_djakni (26)
BOSS_ID = "ormur"
SEED_SALT = 0x0A3_F1D
HUMP_SPRITE = "ormur_kryppa"

ICE_LIGHT = pygame.Color(PALETTE["c"])[:3]
ICE_WHITE = pygame.Color(PALETTE["W"])[:3]
CURRENT = pygame.Color(PALETTE["B"])[:3]
CURRENT_DEEP = pygame.Color(PALETTE["K"])[:3]
WATER = pygame.Color(PALETTE["k"])[:3]
WATER_MID = pygame.Color(PALETTE["B"])[:3]
WATER_GLINT = pygame.Color(PALETTE["C"])[:3]
POISON = pygame.Color(PALETTE["E"])[:3]
POISON_LIGHT = pygame.Color(PALETTE["e"])[:3]

# ── Ísinn (bakaður einu sinni) ──
CRACKS = 9                      # sprungur á ísnum
CRACK_STEPS = (5, 11)           # lengd sprungu í 2 px skrefum
CURRENTS = 4                    # dökkir straumar undir ísnum
CURRENT_AMP_PX = 5
CURRENT_PERIOD_PX = 46
# ── Innkoman ──
INTRO_CRACK_MS = (0, 2200)      # sprungurnar breiðast út
INTRO_CRACK_RAYS = 7
INTRO_CRACK_LEN_PX = 70
INTRO_HUMPS = ((700, -40, 18), (1200, 34, -16), (1700, -8, 34))  # (ms, dx, dy)
HUMP_RISE_MS = 320
RIPPLE_MS = 600
# ── Vökin og pollar ──
RIPPLE_EVERY_MS = 260
HEAD_RINGS = (13, 19)           # gárur kringum hálsinn í vökinni (px)


def _new_surface(size):
    s = pygame.Surface(size, pygame.SRCALPHA)
    s.fill((0, 0, 0, 0))
    return s


_cache = {}


def water_tile(frame):
    """Eitt tile af opnu vatni (fjórir rammar af glampa), búið til einu sinni."""
    key = ("water", frame)
    img = _cache.get(key)
    if img is not None:
        return img
    img = pygame.Surface((TILE, TILE))
    img.fill(WATER)
    for y in range(0, TILE, 4):
        for x in range(0, TILE, 2):
            if (x // 2 + 3 * (y // 4) + frame) % 9 == 0:
                img.fill(WATER_MID, (x, y, 2, 2))
    for x, y in ((2 + 4 * frame, 4), (10 - 2 * frame, 11)):
        img.fill(WATER_GLINT, (x % (TILE - 2), y, 2, 1))
    _cache[key] = img
    return img


def pool_image(r):
    """Grænn eiturpollur (r px), búinn til einu sinni."""
    key = ("pool", r)
    img = _cache.get(key)
    if img is not None:
        return img
    w, h = 2 * r, r + r // 2
    img = _new_surface((w, h))
    pygame.draw.ellipse(img, (*POISON, 255), (0, 0, w, h))
    pygame.draw.ellipse(img, (*POISON_LIGHT, 255), (w // 4, h // 4, w // 3, h // 4))
    _cache[key] = img
    return img


def _fill(surf, color, rect):
    """surf.fill klippt á flötinn (venjulegt pygame fyllir of stórt svæði með neikvætt x/y)."""
    r = pygame.Rect(rect).clip(surf.get_rect())
    if r.w > 0 and r.h > 0:
        surf.fill(color, r)


class ShowOrmur(Addon):
    """Ormurinn sem atriði: aðeins teikning; les stöðu Bossins."""
    order = SHOW_ORDER

    def __init__(self, run):
        super().__init__(run)
        self._reset()

    def _reset(self):
        self.active = False
        self.t = 0.0
        self.boss = None
        self.ice = None
        self.rng = random.Random(0)
        self.intro_rays = ()
        self.ripples = []               # [x, y, t0]
        self._hump_ids = set()

    # ── líftími ──
    def floor_ok(self):
        run = self.run
        if getattr(run, "test_room", False) or run.floor is None \
                or getattr(run.floor, "boss_room", None) is None:
            return False
        fn = getattr(run, "floor_boss", None)
        return callable(fn) and fn() == BOSS_ID

    def _seed(self):
        ctx = self.run.ctx
        return (int(ctx.seed) * 1000003 + int(ctx.biome_index) * 7919) ^ SEED_SALT

    def on_floor(self):
        self._reset()
        if not self.floor_ok():
            return
        from ..entities.bosses.ormur import ice_rect
        self.active = True
        self.ice = ice_rect(self.run.floor)
        self.rng = random.Random(self._seed())
        rng = self.rng
        self.intro_rays = tuple((rng.uniform(0, math.tau), rng.uniform(0.6, 1.0))
                                for _ in range(INTRO_CRACK_RAYS))

    def bake_floor(self, surf):
        if surf is None or not self.floor_ok():
            return
        from ..entities.bosses.ormur import ice_rect
        rect = ice_rect(self.run.floor)
        if rect is None:
            return
        rng = random.Random(self._seed() ^ 0x5EED)
        x, y, w, h = rect
        x0, y0, x1, y1 = x * TILE, y * TILE, (x + w) * TILE, (y + h) * TILE
        clip = pygame.Rect(x0, y0, x1 - x0, y1 - y0).clip(surf.get_rect())
        # dökkur straumur undir ísnum: bylgjaðar rákir eftir fljótinu
        for i in range(CURRENTS):
            cy = y0 + (i + 0.5) * (y1 - y0) / CURRENTS + rng.uniform(-4, 4)
            phase = rng.uniform(0, math.tau)
            for px in range(x0, x1, 2):
                if (px // 2 + i) % 9 in (0, 1):
                    continue
                py = cy + math.sin(phase + px * math.tau / CURRENT_PERIOD_PX) * CURRENT_AMP_PX
                r = pygame.Rect(px, int(py) // 2 * 2, 2, 2).clip(clip)
                if r.w and r.h:
                    surf.fill(CURRENT_DEEP if (px // 2) % 4 == 0 else CURRENT, r)
        # sprungur: brotalínur í 2 px skrefum
        for _ in range(CRACKS):
            px = rng.uniform(x0 + 6, x1 - 6)
            py = rng.uniform(y0 + 6, y1 - 6)
            a = rng.uniform(0, math.tau)
            for k in range(rng.randint(*CRACK_STEPS)):
                a += rng.uniform(-0.7, 0.7)
                px += math.cos(a) * 2
                py += math.sin(a) * 2
                r = pygame.Rect(int(px) // 2 * 2, int(py) // 2 * 2, 2, 2).clip(clip)
                if r.w and r.h:
                    surf.fill(ICE_WHITE if k % 3 == 0 else ICE_LIGHT, r)

    # ── uppfærsla (aðeins lestur) ──
    def update(self, dt):
        if not self.active:
            return
        self.t += dt * 1000.0
        b = getattr(self.run, "boss", None)
        if b is not None and getattr(b, "boss_id", None) == BOSS_ID and b is not self.boss:
            self.boss = b
            self._hump_ids = set()
        boss = self.boss
        if self.ripples:
            t = self.t
            self.ripples = [r for r in self.ripples if t - r[2] < RIPPLE_MS]
        if boss is None or boss.dead:
            return
        live = set()
        for h in boss.live_humps():
            k = id(h)
            live.add(k)
            if k not in self._hump_ids:
                self.ripples.append([h.pos.x, h.pos.y, self.t])
        self._hump_ids = live

    # ── teikning ──
    def _vis(self, x, y):
        run = self.run
        if getattr(run, "see_all", False):
            return True
        return (int(x // TILE), int(y // TILE)) in run.visible

    def _lit(self, x, y):
        boss = self.boss
        if getattr(self.run, "see_all", False):
            return True
        if boss is not None:
            return boss.lit_at((x, y))
        lm = getattr(self.run, "lightmap", None)
        return lm.is_lit((x, y)) if lm is not None else True

    def draw_floor(self, surf, cam, alpha):
        if not self.active or self.boss is None:
            return
        ox, oy = int(cam[0]), int(cam[1])
        boss = self.boss
        if boss.vok_open and boss.vok_rect is not None:
            frame = int(self.t // RIPPLE_EVERY_MS) % 4
            img = water_tile(frame)
            for tx, ty in boss.vok_tiles():
                if self._vis((tx + 0.5) * TILE, (ty + 0.5) * TILE):
                    surf.blit(img, (tx * TILE - ox, ty * TILE - oy))
            # gárur kringum hálsinn þar sem höfuðið stendur upp úr vatninu
            hx, hy = boss.pos.x, boss.pos.y + boss.radius - 2
            if self._vis(hx, hy):
                for k, rr in enumerate(HEAD_RINGS):
                    r = rr + (int(self.t // RIPPLE_EVERY_MS) + k) % 3
                    for i in range(16):
                        if (i + k) % 4 == 3:
                            continue
                        a = i * math.tau / 16
                        _fill(surf, ICE_WHITE if k == 0 else ICE_LIGHT,
                              (int(hx + math.cos(a) * r) - ox,
                               int(hy + math.sin(a) * r * 0.5) - oy, 2, 1))
        for z in getattr(self.run, "zones", ()) or ():
            if getattr(z, "kind", None) != "eitur" or not z.alive or z.source is not boss:
                continue
            if not self._vis(z.pos.x, z.pos.y):
                continue
            img = pool_image(int(z.radius))
            surf.blit(img, (int(z.pos.x) - img.get_width() // 2 - ox,
                            int(z.pos.y) - img.get_height() // 2 - oy))

    def draw_over(self, surf, cam, alpha):
        if not self.active:
            return
        ox, oy = int(cam[0]), int(cam[1])
        boss = self.boss
        t = self.t
        for x, y, t0 in self.ripples:
            if not self._vis(x, y) or not self._lit(x, y):
                continue
            u = (t - t0) / RIPPLE_MS
            r = int(10 + 14 * u)
            for i in range(10):
                if i % 3 == 2:
                    continue
                a = i * math.tau / 10
                _fill(surf, ICE_LIGHT, (int(x + math.cos(a) * r) - ox,
                                      int(y + math.sin(a) * r * 0.5) - oy, 2, 1))
        if boss is None or boss.dead or boss.fsm.state != "intro":
            return
        ms = boss.fsm.time_ms
        cx, cy = boss.ice_center()
        # sprungurnar breiðast út frá vökinni í miðjum sal
        f = min(1.0, max(0.0, (ms - INTRO_CRACK_MS[0])
                         / (INTRO_CRACK_MS[1] - INTRO_CRACK_MS[0])))
        if f > 0:
            for a, k in self.intro_rays:
                n = int(INTRO_CRACK_LEN_PX * k * f) // 2
                for s in range(n):
                    wob = math.sin(s * 0.9 + a * 3) * 0.25
                    x = cx + math.cos(a + wob) * s * 2
                    y = cy + math.sin(a + wob) * s * 2
                    if self._vis(x, y):
                        _fill(surf, ICE_WHITE if s % 4 == 0 else ICE_LIGHT,
                                  (int(x) // 2 * 2 - ox, int(y) // 2 * 2 - oy, 2, 2))
        # kryppurnar rísa ein af annarri (aðeins þar sem ljós fellur)
        from ..entities.entity import Entity
        if Entity.assets is None:
            return
        img = Entity.assets.sprite(HUMP_SPRITE)
        for t0, dx, dy in INTRO_HUMPS:
            if ms < t0:
                continue
            x, y = cx + dx, cy + dy
            if not self._vis(x, y) or not self._lit(x, y):
                continue
            rise = min(1.0, (ms - t0) / HUMP_RISE_MS)
            hgt = max(1, int(img.get_height() * rise))
            src = pygame.Rect(0, 0, img.get_width(), hgt)
            surf.blit(img, (int(x) - img.get_width() // 2 - ox,
                            int(y) + img.get_height() // 2 - hgt - oy), src)


ADDON = ShowOrmur
