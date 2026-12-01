"""P19 · Herbergisbragur: val herbergis, tenging við leikinn og teikning.

Gögnin og rökfræðin eru í world/moods.py (MOODS, MOOD_TEXT, Hrun, Skafrenningur,
Glodagos). Þessi viðbót:

  - on_floor: velur herbergi bragsins með pick_mood (eigin slembiröð úr run.ctx.seed
    og númeri hæðar; ALDREI run.rng). Ekkert í prufuherberginu.
  - update: bragurinn er virkur meðan run._fight_room er herbergi bragsins og Sunna
    lifir; byrjar (borði með nafni bragsins) og hættir strax (hættur hverfa).
  - Teikning: skuggi dropasteins og grjót á gólfi (draw_floor), steinn sem fellur,
    brot og ryk (draw_over), snjórákir og vindörvar, gígar, glóð og eldsúlur
    (draw_emissive). Rauða hringviðvörunin er Attack sjálft (teiknað af leiknum).
  - add_lights: gígur sem gaus lýsir umhverfi sitt (kind "m_glod", utan LIT_KINDS:
    breytir engu um hvað telst upplýst).

Sjónrænar tölur eru hér (ekki spilun). Engin yfirborð eru búin til per ramma: skuggar
og gígar eru í cache.
"""

import math
import random

import pygame

from ..config import TILE
from ..render.lighting import LIT_KINDS
from ..world.moods import MOOD_CLASSES, MOOD_TEXT, MOODS, mood_seed, pick_mood
from . import Addon

LIGHT_KIND = "m_glod"
assert LIGHT_KIND not in LIT_KINDS

FIGHT_SALT = 0x5EED19           # slembiröð bardagans: mood_seed ^ salt ^ herbergi
VFX_SALT = 0x0F19A7             # sjónrænt slembi (brot, ryk)

# ── Hrunhætta ────────────────────────────────────────
SHADOW_MULT = (96, 92, 108)     # skuggi margfaldaður á gólfið
SHADOW_MIN = 0.25               # skuggi í upphafi viðvörunar (hlutfall af radíus)
FALL_FROM = 0.55                # steinninn sést falla síðustu 45% viðvörunar
FALL_HEIGHT = 72                # px upp á skjánum þegar fallið hefst
CRUMB_COUNT = 3                 # mylsna sem hrynur á staðinn fyrir fallið
CRUMB_COLOR = (150, 140, 160)
TRAIL_COLOR = (120, 112, 132)
SHARD_COUNT = 12
SHARD_SPEED = (40.0, 95.0)      # px/s
SHARD_UP = (40.0, 110.0)        # px/s upp (z)
SHARD_GRAVITY = 320.0
SHARD_LIFE = (0.45, 0.8)
SHARD_COLORS = ((0xB9, 0xBE, 0xD0), (0x8B, 0x90, 0xA3), (0xF4, 0xEF, 0xE2))
SHARD_MAX = 64
PUFF_MS = 520.0
PUFF_COLOR = (190, 182, 200)
PUFF_DOTS = 22
FLASH_MS = 90.0
FLASH_COLOR = (110, 96, 80)
RUBBLE_MAX = 48
RUBBLE_COLORS = ((0x55, 0x5A, 0x6E), (0x2A, 0x2E, 0x3F), (0x8B, 0x90, 0xA3))
DUST_MOTES = 26                 # ryk sem hrynur úr lofti allan bardagann
DUST_FALL = 26.0                # px sem hvert korn fellur á skjánum
DUST_SPEED = (10.0, 22.0)
DUST_COLORS = ((128, 120, 138), (100, 94, 112))

# ── Skafrenningur ────────────────────────────────────
STREAKS = 96
STREAK_LEN = (8, 18)
STREAK_SPEED = (190.0, 290.0)   # px/s í hviðu
WARN_SPEED_MULT = 0.45          # hægari meðan viðvörun stendur
WARN_SHARE = 0.45               # hlutfall rákanna sem sést í lok viðvörunar
AFTER_MS = 450.0                # rákirnar dvína eftir hviðuna
STREAK_COLOR = (92, 128, 150)    # ADD: föl ísblá (aldrei rauð)
STREAK_HEAD = (175, 210, 228)
ARROW_COLOR = (120, 205, 235)
ARROW_STEP_TILES = 2
ARROW_PERIOD_MS = 380.0
ARROW_SLIDE = 6
PUFF_SNOW = (110, 140, 160)

# ── Glóðagos ─────────────────────────────────────────
CRATER_R = (9, 6)               # (rx, ry) sótugrar skálar
CRATER_RIM = (40, 34, 34)
CRATER_SOOT = (24, 20, 22)
CRATER_CORE = (10, 8, 9)
CRATER_STONE = ((0x55, 0x5A, 0x6E), (0x32, 0x3C, 0x35), (0x6F, 0x7F, 0x72))
EMBER_IDLE = ((70, 26, 6), (110, 46, 10))
EMBER_HOT = (255, 175, 60)
GLOW_CORE = (255, 210, 120)
FLAME_OUTER = (230, 96, 24)
FLAME_MID = (255, 170, 50)
FLAME_CORE = (255, 240, 190)
FLAME_HEIGHT = 40
FLAME_W = 9
SPARK_COLORS = ((255, 200, 90), (240, 120, 30), (200, 70, 20))
GLOW_LIGHT_COLOR = (150, 70, 20)    # sami litur og sprungur (engin ný grunnmynd í cache)
GLOW_EMBER = (120, 55, 12)


def _scale(color, k):
    k = max(0.0, min(1.0, k))
    return (int(color[0] * k), int(color[1] * k), int(color[2] * k))


def _hash01(*vals):
    """Föst gervitala í [0, 1) úr heiltölum (engin slembiröð)."""
    h = 2166136261
    for v in vals:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    h ^= h >> 13
    h = (h * 0x5BD1E995) & 0xFFFFFFFF
    h ^= h >> 15
    return h / 4294967296.0


class MoodsAddon(Addon):
    order = 60

    def __init__(self, run):
        super().__init__(run)
        self.room = None
        self.mood_id = None
        self.mood = None                # Mood-tilvik meðan/eftir bardaga í herberginu
        self.vt = 0.0                   # sjónrænn tími (s), leiktími
        self.vrng = random.Random(0)
        self.shards = []                # [x, y, z, vx, vy, vz, life, max, color, hot]
        self.puffs = []                 # [x, y, age_ms, kind]
        self.flashes = []               # [x, y, age_ms]
        self.rubble = []                # (x, y, color)
        self._shadow_cache = {}
        self._crater_cache = {}
        self._dust = []
        self._streaks = []

    # ── Líftími ───────────────────────────────────
    def on_floor(self):
        if self.mood is not None:
            self.mood.stop()
        self.mood = None
        self.room = None
        self.mood_id = None
        self.shards = []
        self.puffs = []
        self.flashes = []
        self.rubble = []
        run = self.run
        if getattr(run, "test_room", False) or run.floor is None:
            return
        floor_no = run.ctx.biome_index
        from ..meta.unlocks import gate_of          # V21: hlið á brag
        gate = gate_of(run)
        if gate.open_all:
            self.room, self.mood_id = pick_mood(run.ctx.seed, floor_no, run.floor)
        else:
            self.room, self.mood_id = pick_mood(
                run.ctx.seed, floor_no, run.floor,
                allowed=gate.allowed("mood", tuple(MOODS["biome_mood"].values())),
                fresh=gate.fresh("mood"))
        self.vrng = random.Random(mood_seed(run.ctx.seed, floor_no) ^ VFX_SALT)
        self._fields()

    def on_exit(self):
        if self.mood is not None:
            self.mood.stop()

    def force(self, room, mood_id):
        """Senur og próf: bragur í ákveðnu herbergi (í stað valsins)."""
        if self.mood is not None:
            self.mood.stop()
        self.mood = None
        self.room = room
        self.mood_id = mood_id if room is not None else None
        self._fields()

    def _fields(self):
        """Föst korn (ryk, snjórákir) fyrir herbergið: reiknuð úr leiktíma í teikningu."""
        self._dust = []
        self._streaks = []
        room = self.room
        if room is None:
            return
        rng = random.Random(mood_seed(self.run.ctx.seed, room.index) ^ VFX_SALT)
        if self.mood_id == "hrun":
            for _ in range(DUST_MOTES):
                self._dust.append((rng.uniform(room.x * TILE, (room.x + room.w) * TILE),
                                   rng.uniform(room.y * TILE, (room.y + room.h) * TILE),
                                   rng.uniform(*DUST_SPEED), rng.random(),
                                   DUST_COLORS[rng.randrange(len(DUST_COLORS))]))
        elif self.mood_id == "skafrenningur":
            for i in range(STREAKS):
                self._streaks.append((rng.random(), rng.uniform(*STREAK_SPEED), rng.random(),
                                      rng.randint(*STREAK_LEN), i / STREAKS))

    @property
    def active(self):
        m = self.mood
        return m is not None and m.running

    def _fight_on(self):
        run = self.run
        room = self.room
        player = run.player
        return (room is not None and getattr(run, "_fight_room", None) is room
                and player is not None and not player.dead)

    def _begin(self):
        run = self.run
        room = self.room
        seed = mood_seed(run.ctx.seed, run.ctx.biome_index) ^ FIGHT_SALT ^ (room.index * 7919)
        cls = MOOD_CLASSES[self.mood_id]
        self.mood = cls(run, room, random.Random(seed))
        self.mood.start()
        run._emit("mood_started", mood_id=self.mood_id)     # ── V38 ── Sagnakverið
        hud = getattr(run, "hud", None)
        if hud is not None:
            hud.banner(MOOD_TEXT["banner"][self.mood_id], ms=hud.long_banner_ms())  # V10

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        if self.room is None:
            return
        on = self._fight_on()
        mood = self.mood
        if on and mood is None:
            self._begin()
            mood = self.mood
        elif not on and mood is not None and mood.running:
            mood.stop()
        self.vt += dt
        if mood is not None:
            if mood.running:
                mood.update(dt)
            if mood.events:
                for name, data in mood.events:
                    self._on_event(name, data)
                mood.events.clear()
        if self.shards or self.puffs or self.flashes:
            self._update_fx(dt)

    def _on_event(self, name, pos):
        rng = self.vrng
        if name == "impact":
            hot = False
            self.flashes.append([pos.x, pos.y, 0.0])
            self.puffs.append([pos.x, pos.y, 0.0, "dust"])
            for _ in range(3 + rng.randrange(3)):
                if len(self.rubble) >= RUBBLE_MAX:
                    self.rubble.pop(0)
                a = rng.uniform(0, 2 * math.pi)
                d = rng.uniform(0, 7)
                self.rubble.append((pos.x + math.cos(a) * d, pos.y + math.sin(a) * d * 0.7,
                                    RUBBLE_COLORS[rng.randrange(len(RUBBLE_COLORS))]))
            self._burst(pos, SHARD_COUNT, SHARD_COLORS, hot)
        elif name == "erupt":
            self.flashes.append([pos.x, pos.y, 0.0])
            self._burst(pos, SHARD_COUNT + 3, SPARK_COLORS, True)
        elif name == "gust":
            pass

    def _burst(self, pos, n, colors, hot):
        rng = self.vrng
        for _ in range(n):
            if len(self.shards) >= SHARD_MAX:
                self.shards.pop(0)
            a = rng.uniform(0, 2 * math.pi)
            sp = rng.uniform(*SHARD_SPEED)
            life = rng.uniform(*SHARD_LIFE)
            self.shards.append([pos.x, pos.y, 2.0, math.cos(a) * sp, math.sin(a) * sp * 0.7,
                                rng.uniform(*SHARD_UP) * (1.4 if hot else 1.0), life, life,
                                colors[rng.randrange(len(colors))], hot])

    def _update_fx(self, dt):
        ms = dt * 1000.0
        keep = []
        for s in self.shards:
            s[6] -= dt
            if s[6] <= 0:
                continue
            s[0] += s[3] * dt
            s[1] += s[4] * dt
            s[5] -= SHARD_GRAVITY * dt
            s[2] += s[5] * dt
            if s[2] <= 0:
                s[2] = 0.0
                s[5] = -s[5] * 0.3
                s[3] *= 0.5
                s[4] *= 0.5
            keep.append(s)
        self.shards = keep
        for p in self.puffs:
            p[2] += ms
        self.puffs = [p for p in self.puffs if p[2] < PUFF_MS]
        for f in self.flashes:
            f[2] += ms
        self.flashes = [f for f in self.flashes if f[2] < FLASH_MS]

    # ── Ljós ──────────────────────────────────────
    def add_lights(self, lightmap):
        m = self.mood
        if m is None or self.mood_id != "glodagos":
            return
        spec = MOODS["glodagos"]
        for c in m.craters:
            k = 0.0
            if c.erupting is not None and c.erupting.phase == "active":
                k = 1.0
            elif c.glow_ms > 0:
                k = c.glow_ms / spec["glow_ms"]
            if k <= 0:
                continue
            r = max(8, int(spec["glow_radius"] * (0.5 + 0.5 * k)))
            lightmap.add_light((c.pos.x, c.pos.y - 4), r, GLOW_LIGHT_COLOR, kind=LIGHT_KIND)

    # ── Hjálparföll teikningar ────────────────────
    def _see(self, x, y):
        run = self.run
        if run.see_all:
            return True
        return (int(x // TILE), int(y // TILE)) in run.visible

    def _shadow(self, r):
        img = self._shadow_cache.get(r)
        if img is None:
            w, h = 2 * r + 1, r + 1
            img = pygame.Surface((w, h))
            img.fill((255, 255, 255))
            pygame.draw.ellipse(img, SHADOW_MULT, (0, 0, w, h))
            if r >= 4:
                inner = tuple(int(c * 0.8) for c in SHADOW_MULT)
                pygame.draw.ellipse(img, inner, (r // 2, h // 4, w - r, max(1, h // 2)))
            self._shadow_cache[r] = img
        return img

    def _crater_img(self, seed):
        key = seed % 3
        img = self._crater_cache.get(key)
        if img is None:
            rx, ry = CRATER_R
            w, h = 2 * rx + 5, 2 * ry + 5
            img = pygame.Surface((w, h), pygame.SRCALPHA)
            img.fill((0, 0, 0, 0))
            cx, cy = w // 2, h // 2
            pygame.draw.ellipse(img, CRATER_RIM, (cx - rx - 1, cy - ry - 1, 2 * rx + 3, 2 * ry + 3))
            pygame.draw.ellipse(img, CRATER_SOOT, (cx - rx, cy - ry, 2 * rx + 1, 2 * ry + 1))
            pygame.draw.ellipse(img, CRATER_CORE, (cx - rx + 3, cy - ry + 2, 2 * rx - 5,
                                                   2 * ry - 3))
            for i in range(7):
                a = 2 * math.pi * (i / 7 + _hash01(key, i) * 0.1)
                sx = cx + round(math.cos(a) * (rx + 1))
                sy = cy + round(math.sin(a) * (ry + 1))
                col = CRATER_STONE[int(_hash01(key, i, 3) * len(CRATER_STONE))]
                img.set_at((sx, sy), col)
                if _hash01(key, i, 5) < 0.5:
                    img.set_at((sx + 1, sy), col)
            for i in range(4):          # sótrákir út frá skálinni
                a = 2 * math.pi * _hash01(key, i, 9)
                for d in range(rx + 1, rx + 3):
                    x = cx + round(math.cos(a) * d)
                    y = cy + round(math.sin(a) * d * ry / rx)
                    if 0 <= x < w and 0 <= y < h:
                        img.set_at((x, y), CRATER_SOOT)
            self._crater_cache[key] = img
        return img

    # ── draw_floor: skuggar, grjót og gígar (lýst af ljósi) ──
    def draw_floor(self, surf, cam, alpha):
        if self.room is None:
            return
        ox, oy = cam
        for x, y, col in self.rubble:
            surf.set_at((int(x - ox), int(y - oy)), col)
        m = self.mood
        if m is None:
            return
        if self.mood_id == "hrun":
            h = m.hazard
            if h is not None and h.phase == "telegraph":
                f = h.telegraph_fraction()
                r = max(2, int(round(h.radius * (SHADOW_MIN + (1 - SHADOW_MIN) * f))))
                img = self._shadow(r)
                surf.blit(img, (round(h.center.x - ox - r), round(h.center.y - oy - r // 2)),
                          special_flags=pygame.BLEND_RGB_MULT)
        elif self.mood_id == "glodagos":
            for c in m.craters:
                img = self._crater_img(c.seed)
                surf.blit(img, (round(c.pos.x - ox - img.get_width() // 2),
                                round(c.pos.y - oy - img.get_height() // 2)))

    # ── draw_over: steinn sem fellur, brot, ryk (lýst af ljósi) ──
    def draw_over(self, surf, cam, alpha):
        if self.room is None:
            return
        ox, oy = cam
        m = self.mood
        if self.mood_id == "hrun" and m is not None:
            if m.running:
                self._draw_dust(surf, ox, oy)
            h = m.hazard
            if h is not None and h.phase == "telegraph":
                self._draw_fall(surf, h, ox, oy)
        for s in self.shards:
            if s[9]:
                continue
            x, y = int(s[0] - ox), int(s[1] - s[2] - oy)
            surf.set_at((x, y), s[8])
            if s[6] > s[7] * 0.4:
                surf.set_at((x + 1, y), s[8])
                surf.set_at((x, y + 1), _scale(s[8], 0.6))
        for p in self.puffs:
            self._draw_puff(surf, p, ox, oy)

    def _draw_dust(self, surf, ox, oy):
        t = self.vt
        for x, y0, sp, ph, col in self._dust:
            prog = (t * sp / DUST_FALL + ph) % 1.0
            x1 = int(x - ox)
            y1 = int(y0 - oy - DUST_FALL + prog * DUST_FALL)
            if 0 <= x1 < surf.get_width() and 0 <= y1 < surf.get_height():
                surf.set_at((x1, y1), _scale(col, 1.0 - abs(prog - 0.5) * 1.2))

    def _draw_fall(self, surf, h, ox, oy):
        f = h.telegraph_fraction()
        cx, cy = h.center.x - ox, h.center.y - oy
        seed = getattr(h, "seed", 0)
        # Mylsna hrynur á staðinn allan tímann (vísbending um það sem kemur)
        for i in range(CRUMB_COUNT):
            ph = _hash01(seed, i)
            prog = (f * 2.2 + ph) % 1.0
            x = int(cx + (_hash01(seed, i, 1) - 0.5) * 10)
            y = int(cy - FALL_HEIGHT * 0.5 * (1.0 - prog))
            surf.set_at((x, y), CRUMB_COLOR)
        if f < FALL_FROM:
            return
        k = (f - FALL_FROM) / (1.0 - FALL_FROM)
        height = FALL_HEIGHT * (1.0 - k * k)
        img = self.run.game.assets.sprite("m_rock") if self.run.game is not None else None
        top = cy - height
        # Rykslóð fyrir ofan steininn
        for j in range(1, 6):
            surf.set_at((int(cx), int(top - 4 - j * 3)), _scale(TRAIL_COLOR, 1.0 - j / 6))
        if img is not None:
            surf.blit(img, (round(cx - img.get_width() / 2), round(top - img.get_height() + 2)))

    def _draw_puff(self, surf, p, ox, oy):
        f = p[2] / PUFF_MS
        cx, cy = p[0] - ox, p[1] - oy
        r = 4 + 14 * (1 - (1 - f) ** 2)
        col = _scale(PUFF_COLOR, 1.0 - f)
        for i in range(PUFF_DOTS):
            a = 2 * math.pi * (i / PUFF_DOTS + _hash01(int(p[0]), int(p[1]), i) * 0.05)
            rr = r * (0.7 + 0.3 * _hash01(i, int(p[1])))
            x = int(cx + math.cos(a) * rr)
            y = int(cy + math.sin(a) * rr * 0.6 - f * 4)
            surf.set_at((x, y), col)

    # ── draw_emissive: snjór, vindur, glóð og eldur (ADD) ──
    def draw_emissive(self, surf, cam, alpha):
        if self.room is None:
            return
        ox, oy = cam
        m = self.mood
        mid = self.mood_id
        if mid == "skafrenningur" and m is not None:
            self._draw_wind(surf, m, ox, oy)
        elif mid == "glodagos" and m is not None:
            self._draw_craters(surf, m, ox, oy)
        for f in self.flashes:
            if not self._see(f[0], f[1]):
                continue
            k = 1.0 - f[2] / FLASH_MS
            pygame.draw.circle(surf, _scale(FLASH_COLOR, k), (int(f[0] - ox), int(f[1] - oy)),
                               int(6 + 6 * (1 - k)))
        for s in self.shards:
            if not s[9]:
                continue
            x, y = int(s[0] - ox), int(s[1] - s[2] - oy)
            k = s[6] / s[7]
            surf.set_at((x, y), _scale(s[8], 0.4 + 0.6 * k))

    def _wind_level(self, m):
        """(hlutfall sýnilegra ráka, hraðastuðull, styrkur) eftir fasa hviðunnar."""
        spec = MOODS["skafrenningur"]
        if not m.running:
            return 0.0, 0.0, 0.0
        if m.phase == "warn":
            f = m.phase_ms / spec["warn_ms"]
            return WARN_SHARE * f, WARN_SPEED_MULT * (0.5 + 0.5 * f), 0.5 + 0.5 * f
        if m.phase == "gust":
            k = max(m.strength(), 0.4)
            return 1.0, 1.0, k
        if m.after_ms < AFTER_MS:
            f = 1.0 - m.after_ms / AFTER_MS
            return f * 0.6, 0.8, f
        return 0.0, 0.0, 0.0

    def _draw_wind(self, surf, m, ox, oy):
        share, speed_k, level = self._wind_level(m)
        if share <= 0:
            return
        room = self.room
        wx, wy = m.wind.x, m.wind.y
        x0, y0 = room.x * TILE, room.y * TILE
        W, H = room.w * TILE, room.h * TILE
        along = W if wx else H          # lengd í vindátt
        across = H if wx else W
        t = self.vt
        line = pygame.draw.line
        sw, sh = surf.get_width(), surf.get_height()
        col = _scale(STREAK_COLOR, level)
        head = _scale(STREAK_HEAD, level)
        for u, sp, ph, ln, rank in self._streaks:
            if rank >= share:
                continue
            s = ((t * sp * speed_k + ph * (along + ln)) % (along + ln)) - ln
            if wx < 0 or wy < 0:
                s = along - s           # vindur í neikvæða átt
            c = u * across
            if wx:
                hx, hy = x0 + s, y0 + c
            else:
                hx, hy = x0 + c, y0 + s
            if not self._see(hx, hy):
                continue
            px, py = int(hx - ox), int(hy - oy)
            tx, ty = int(px - wx * ln), int(py - wy * ln)
            if not (-16 <= px < sw + 16 and -16 <= py < sh + 16):
                continue
            line(surf, col, (tx, ty), (px, py))
            surf.set_at((px, py), head)
        if m.phase in ("warn", "gust"):
            self._draw_arrows(surf, m, ox, oy, level)

    def _draw_arrows(self, surf, m, ox, oy, level):
        """Örvar við vegginn sem vindurinn kemur frá, renna í vindáttina."""
        room = self.room
        wx, wy = int(m.wind.x), int(m.wind.y)
        pulse = 0.55 + 0.45 * math.sin(self.vt * 2 * math.pi * 1000.0 / ARROW_PERIOD_MS)
        col = _scale(ARROW_COLOR, level * pulse)
        slide = (self.vt * 1000.0 / ARROW_PERIOD_MS) % 1.0 * ARROW_SLIDE
        if wx:
            edge = room.x * TILE + 6 if wx > 0 else (room.x + room.w) * TILE - 6
            pts = [(edge + wx * slide, (ty + 0.5) * TILE)
                   for ty in range(room.y, room.y + room.h, ARROW_STEP_TILES)]
        else:
            edge = room.y * TILE + 6 if wy > 0 else (room.y + room.h) * TILE - 6
            pts = [((tx + 0.5) * TILE, edge + wy * slide)
                   for tx in range(room.x, room.x + room.w, ARROW_STEP_TILES)]
        line = pygame.draw.line
        for x, y in pts:
            if not self._see(x, y):
                continue
            for k in (0, 6, 12):        # þreföld ör: »»
                cx, cy = int(x - ox + wx * k), int(y - oy + wy * k)
                c = _scale(col, 1.0 - k / 24)
                # Oddur í vindátt, armar aftur á bak (2 px breiðir)
                for o in (0, 1):
                    bx, by = cx - wx * (4 + o), cy - wy * (4 + o)
                    line(surf, c, (bx + wy * 4, by + wx * 4), (cx - wx * o, cy - wy * o))
                    line(surf, c, (bx - wy * 4, by - wx * 4), (cx - wx * o, cy - wy * o))

    def _draw_craters(self, surf, m, ox, oy):
        spec = MOODS["glodagos"]
        t = self.vt
        for c in m.craters:
            if not self._see(c.pos.x, c.pos.y):
                continue
            cx, cy = int(c.pos.x - ox), int(c.pos.y - oy)
            a = c.erupting
            # Glóð í botni skálarinnar (dauf, púlsar; sterkari eftir gos)
            idle = 0.55 + 0.45 * math.sin(t * 2.3 + c.seed % 7)
            if not m.running:
                idle *= 0.35
            glow = c.glow_ms / spec["glow_ms"] if c.glow_ms > 0 else 0.0
            for i in range(4):
                ex = cx + int((_hash01(c.seed, i) - 0.5) * 10)
                ey = cy + int((_hash01(c.seed, i, 2) - 0.5) * 5)
                base = EMBER_IDLE[i % 2]
                col = _scale(base, idle) if glow <= 0 else _scale(EMBER_HOT, 0.3 + 0.7 * glow)
                surf.set_at((ex, ey), col)
            if glow > 0:
                pygame.draw.ellipse(surf, _scale(GLOW_EMBER, glow),
                                    (cx - 6, cy - 3, 13, 7))
            if a is None or a.phase == "done":
                continue
            if a.phase == "telegraph":
                f = a.telegraph_fraction()
                rx, ry = max(1, int(3 + 5 * f)), max(1, int(2 + 3 * f))
                flick = 0.75 + 0.25 * math.sin(t * 40.0 + c.seed % 5)
                pygame.draw.ellipse(surf, _scale(FLAME_MID, (0.25 + 0.6 * f) * flick),
                                    (cx - rx, cy - ry, 2 * rx + 1, 2 * ry + 1))
                if f > 0.5:
                    pygame.draw.ellipse(surf, _scale(GLOW_CORE, (f - 0.5) * 1.4),
                                        (cx - rx // 2, cy - ry // 2, rx + 1, ry + 1))
                # Neistar sem stökkva upp, fleiri eftir því sem nær dregur
                for i in range(int(2 + 8 * f)):
                    ph = (t * (1.6 + _hash01(c.seed, i, 4)) + _hash01(c.seed, i, 6)) % 1.0
                    sx = cx + int((_hash01(c.seed, i, 7) - 0.5) * 14)
                    sy = cy - int(ph * (8 + 14 * f))
                    surf.set_at((sx, sy), _scale(SPARK_COLORS[i % 3], 1.0 - ph))
            else:
                self._draw_flame(surf, cx, cy, a, t)

    def _draw_flame(self, surf, cx, cy, a, t):
        spec = MOODS["glodagos"]
        f = min(1.0, a.time_ms / max(1.0, spec["active_ms"]))
        grow = min(1.0, f * 4.0)
        fade = 1.0 if f < 0.6 else max(0.2, 1.0 - (f - 0.6) / 0.4)
        hgt = int(FLAME_HEIGHT * grow)
        # Höggbylgja á gólfinu
        r = int(spec["radius"] * (0.5 + 0.5 * grow))
        pygame.draw.ellipse(surf, _scale(FLAME_OUTER, 0.7 * fade),
                            (cx - r, cy - r // 2, 2 * r + 1, r + 1), 2)
        for layer, (col, wk) in enumerate(((FLAME_OUTER, 1.0), (FLAME_MID, 0.62),
                                           (FLAME_CORE, 0.3))):
            w = max(1, int(FLAME_W * wk))
            top = cy - int(hgt * (1.0 - layer * 0.18))
            for y in range(top, cy + 1, 2):
                k = (cy - y) / max(1, hgt)
                wob = int(math.sin(t * 30.0 + y * 0.6 + layer) * 2 * k)
                half = max(1, int(w * (1.0 - 0.7 * k)))
                pygame.draw.line(surf, _scale(col, fade), (cx - half + wob, y),
                                 (cx + half + wob, y))
                pygame.draw.line(surf, _scale(col, fade * 0.8), (cx - half + wob, y + 1),
                                 (cx + half + wob, y + 1))


ADDON = MoodsAddon
