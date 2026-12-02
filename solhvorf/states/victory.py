"""VictoryState: sólarupprás og yfirlit eftir sigur (kafli 4, „Endir“; kafli 14,
„Skjár: Game over og sigur“; kafli 21).

Sami rammi og GameOverState (erfir hann): titill, orsök, tölur, silfur, seed og
hnapparnir. `enter(summary=...)` sendir `run_ended(result="victory", ...)`
nákvæmlega einu sinni.

v3 · V20: þrír hnappar („Aftur út í nóttina“ og R), varnartíminn (Bil og LMB fyrstu
1500 ms), spjaldið „NÆST“ og reiturinn „Nýtt“ koma úr GameOverState; „RÁÐ ÖMMU“ er
ekki á sigurskjánum (`advice_text` → None). Hnapparöðin er hægra megin
(`layout.VICTORY_BUTTONS`: x 530, 790, 1050) svo Amma og Sunna við bæinn sjáist
(ákvörðun aðallotu í samsetningu bylgju 4); Game over heldur sinni röðun.

Áfangi 2 · P14: sólarupprásin sem verðlaun. Á SUNRISE_MS litast himinninn í lögum
(nótt → fjólublár → rauðgulur → gullinn; efst fer hann úr COLORS["bg"] í
COLORS["focus"]), stjörnur og norðurljós dofna, sólin rís bak við fjöllin með
geislum sem snúast hægt, skýin lýsast neðan frá, fjöllin fá gullna brún og
snjórinn glitrar. Í forgrunni er burstabærinn með reyk úr strompi og Sunna og Amma
á hlaðinu sem horfa á sólina; fuglar fljúga yfir. Yfirlitið kemur inn lið fyrir lið
þegar sólin er komin upp og silfrið telur upp. Öll hreyfing er úr uppsöfnuðum tíma
og kyrr lög eru teiknuð einu sinni (cache).

v3 · V36: með `game.gating` fer „Í baðstofuna“ í eftirmálann (`states/epilogue.py`) eftir
fyrsta sigur („sol“) og eftir sigur á Skammdegi 13 („threttandinn“), hvorn einu sinni
(`meta/story.epilogue_variant`); eftirmálinn fer svo í baðstofuna. Annars beint þangað.

v3 · V41: sólarupprásin er ein á skjánum fyrstu SUNRISE_MS (4 s; REVEAL_VICTORY byrjar
við 4000 ms, seed kemur með spjaldinu). Svo rennur yfirlitið (titill, orsök, tafla,
„NÆST“, silfur, „Nýtt“) inn frá hægri brún á SUMMARY_SLIDE_MS í 2 px þrepum og endar í
hægri þriðjungi (`layout.VICTORY_SUMMARY`: x 853–1253, y 140–600); hnapparnir halda
stað sínum (`layout.VICTORY_BUTTONS`). Sunna og Amma eru ×4 á hlaðinu.
"""

import math
import random

import pygame

from .. import strings
from ..config import COLORS, PALETTE, SILVER, UI, WINDOW
from ..sprites import EXTRA_SPRITES
from ..ui import layout
from ..ui.widgets import draw_text_spec, mix
from .game_over import GameOverState, wrap_lines
from .main_menu import (AURORA_BANDS, MOUNTAIN, MOUNTAIN_BACK, MOUNTAIN_BACK_COLOR,
                        MOUNTAIN_COLOR, MOUNTAIN_FAR, MOUNTAIN_RIDGE_COLOR,
                        SKY_HORIZON_COLOR, SKY_HORIZON_MIX, _aurora_band, _ridge_y,
                        draw_mountains)

SUNRISE_MS = 4000               # sólin rís og himinninn birtir á 4000 ms
SKY_START = COLORS["bg"]        # #0B0C12
SKY_END = COLORS["focus"]       # #FFD166
HORIZON_END = COLORS["fire"]    # (eldra nafn; sjóndeildarlitirnir eru í SKY_STOPS)

# ── Sólin (útlit, ekki spilunartölur) ──
SUN_X = 1110                    # milli tinds fjallsins og hægri brúnar, utan spjaldsins
SUN_START_Y = 480               # falin bak við fjallið í byrjun
SUN_END_Y = 250                 # yfir fjallinu eftir SUNRISE_MS
SUN_RADIUS = 44
SUN_COLOR = PALETTE["Y"]        # #FFF1B8
SUN_RIM_COLOR = PALETTE["W"]
SUN_GLOW_COLOR = COLORS["lamp"]
SUN_GLOW_RADIUS = 160
SUN_GLOW_STEPS = 20
SUN_GLOW_MAX_ALPHA = 120
SUN_GLOW_FALLOFF = 1.8

# ── Himinninn í lögum: (t, efst, sjóndeild) ──
SKY_STOPS = (
    (0.00, SKY_START, "#18203A"),
    (0.26, "#1A1636", "#4A2F78"),
    (0.50, "#3E2A66", "#C8607A"),
    (0.74, "#B8586A", "#F7A050"),
    (1.00, SKY_END, "#FFE6A8"),
)
SKY_HORIZON_Y = 470             # sjóndeildarlitur nær hingað (fyrir neðan: óbreyttur)
SKY_GAMMA = 1.35
SKY_BAND_PX = 4                 # himinninn er teiknaður í 4 px böndum (pixel art)

# ── Stjörnur og norðurljós (dofna út) ──
STAR_SEED = 2112
STAR_COUNT = 90
STAR_AREA = (12, 10, 1268, 340)        # x0, y0, x1, y1 (horn himinsins haldast hrein)
STAR_COLORS = (COLORS["text"], COLORS["silver"], COLORS["text_dim"])
STAR_FADE_END = 0.45                   # horfnar við þetta hlutfall sólarupprásar
STAR_TWINKLE = 2.6
AURORA_USE = (0, 2)                    # tjöld úr aðalvalmyndinni
AURORA_SCROLL = (9.0, 4.0)
AURORA_FADE_END = 0.4

# ── Ský (lýsast neðan frá) ──
CLOUD_BLOCK = 4
CLOUDS = (                              # (miðja x, miðja y, breidd, hæð, seed, hraði px/s)
    (250, 104, 300, 52, 11, 5.0),
    (690, 62, 220, 36, 23, 3.5),
    (1000, 170, 280, 44, 37, -4.0),
    (420, 250, 200, 32, 41, 2.5),
    (1180, 76, 150, 28, 53, -3.0),
)
CLOUD_NIGHT = "#161A2A"
CLOUD_TOP = "#6E4778"
CLOUD_MID = "#E27D6A"
CLOUD_LOW = "#FFD39A"
CLOUD_RIM = PALETTE["Y"]
CLOUD_LIT_FROM = 0.25                  # skýin byrja að lýsast
CLOUD_MIN_Y = 36                       # ský fara aldrei ofar (horn himinsins hrein)

# ── Geislar sólarinnar (snúast hægt) ──
RAY_COUNT = 12
RAY_LEN = 262                          # < fjarlægð sólar í hornið (302 px)
RAY_HALF_DEG = 3.4
RAY_SPEED_DEG = 5.0                    # gráður á sekúndu
RAY_TIERS = ((1.0, 34), (0.72, 46), (0.45, 60))   # (lengd, alpha)
RAY_COLOR = COLORS["lamp"]
RAY_FROM = 0.28                        # geislarnir koma fram

# ── Fjöllin ──
FAR_NIGHT = "#1A2036"
FAR_DAWN = "#A0687E"
BACK_DAWN = "#3B2638"
FRONT_DAWN = "#1A121C"
CAP_NIGHT = ("#3A4258", "#2A3046")     # (ljós hlið, skuggahlið)
CAP_DAWN_FAR = ("#FFD3B0", "#D89A9A")
CAP_DAWN_BACK = ("#F7B08A", "#A8687A")
CAP_DAWN_FRONT = ("#F09A6A", "#6E3A4A")
CAP_DEPTH = 26
CAP_RANGE = 120
CAP_JAG = 6
RIM_LIT = COLORS["focus"]              # brún sem snýr að sólinni
RIM_DIM = "#B0604A"
MOUNTAIN_TOP_Y = 290                   # efri brún fjallalaganna (cache-mynd)
GLINT_SEED = 77
GLINT_COUNT = 34
GLINT_PERIOD = (1.2, 3.4)
GLINT_FROM = 0.55
GLINT_COLOR = PALETTE["W"]

# ── Forgrunnur: hlaðið, bærinn, Sunna og Amma ──
KNOLL = ((0, 648), (90, 656), (230, 660), (320, 666), (380, 680), (420, 700),
         (444, 720), (0, 720))
KNOLL_NIGHT = ("#262B3C", "#1B1F2C")   # (brún, fylling)
KNOLL_DAWN = ("#FFE2BE", "#E8A888")
KNOLL_SHADE_DAWN = "#9A6274"
FARM_SPRITE = "f_baer"
FARM_SCALE = 3
FARM_POS = (34, 572)                   # efra vinstra horn (skjá-px)
FARM_NIGHT_MULT = (70, 72, 96)
CHIMNEY = (38, 0)                      # reitur strompsins í gridinu
SMOKE_PUFFS = 12
SMOKE_PERIOD_MS = 4200
SMOKE_RISE = 120
SMOKE_DRIFT = 46                       # vindurinn ber reykinn til vinstri (frá sólinni)
SMOKE_R = (2, 9)
SMOKE_COLOR = "#C9BFC8"
PEOPLE = (("amma", 268, 670), ("sunna", 316, 674))   # (sprite, miðja x, fætur y)
PEOPLE_SCALE = 4                       # ── V41 ── (var 3)
PEOPLE_NIGHT_MULT = (90, 92, 120)

# v3 · V20 (ákvörðun aðallotu): hnapparnir þrír hægra megin, í sömu röð og á Game over
BUTTON_KEYS = ("btn_hub", "btn_menu", "btn_again")

# ── Fuglar ──
BIRDS = ((-40, 150, 46.0, 0.0), (-80, 162, 44.0, 1.7), (-64, 138, 47.0, 0.6),
         (-120, 156, 45.0, 2.4), (-150, 170, 43.0, 1.1))    # (x0, y, px/s, fasi)
BIRDS_FROM_MS = 2200
BIRD_COLOR = "#2A1E2A"
BIRD_SPAN = 6
BIRD_FLAP_HZ = 3.0
BIRD_WRAP = 1500

# ── Yfirlitið kemur inn eftir sólarupprás ──
# ── V41 ── sólarupprásin ein á skjánum fyrstu SUNRISE_MS (4 s); yfirlitið á eftir
REVEAL_VICTORY = {
    "title": (4000, 300),
    "cause": (4100, 300),
    "panel": (4000, 280),
    "rows": (4300, 170, 280),
    "silver": (5500, 900),
    "buttons": (5800, 100, 300),
    # v3 · V20: spjaldið „NÆST“ og reiturinn „Nýtt“ (ekkert „RÁÐ ÖMMU“ á sigurskjá)
    "side": (4300, 140, 320),
    "ach": (5200, 400),
}
SILVER_GHOST = 24                       # silfurlínan er dauf áður en talningin hefst

# ── V41 ── yfirlitið rennur inn frá hægri brún (2 px þrep) og endar í hægri þriðjungi
SUMMARY_FROM_MS = 4000                  # ekkert yfirlit fyrr (sólin ein á skjánum)
SUMMARY_SLIDE_MS = 300
LAYOUT_VICTORY = dict(layout.GAME_OVER)
LAYOUT_VICTORY.update({k: v for k, v in layout.VICTORY_SUMMARY.items() if k != "rect"})

# ── Texti á himninum ──
TEXT_OUTLINE_PX = 2               # stór texti (titillinn)
TEXT_OUTLINE_SMALL_PX = 1         # minni texti (orsök, silfur, seed)
TEXT_OUTLINE_BIG_SIZE = 48        # leturstærð sem fær breiðari útlínu
TEXT_OUTLINE_COLOR = COLORS["bg"]
_OUTLINE_OFFSETS = tuple((dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy)
UI_PX = 2
WINDOW_W = WINDOW[0]

# ── Grid pakkans er í sprites.py (EXTRA_SPRITES, kafli P14) ──
GRIDS = {name: EXTRA_SPRITES[name] for name in ("f_baer",)}


def victory_silver(silver):
    """Silfur sem er lagt inn eftir sigur: int(silver × kept_on_victory) + victory_bonus."""
    return int(silver * SILVER["kept_on_victory"]) + SILVER["victory_bonus"]


def sunrise_fraction(elapsed_ms):
    """0 → 1 á SUNRISE_MS (línulegt; himinninn)."""
    return max(0.0, min(1.0, elapsed_ms / SUNRISE_MS))


def _sky_pair(t):
    """(litur efst, sjóndeildarlitur) við hlutfall t, milli laganna í SKY_STOPS."""
    t = max(0.0, min(1.0, t))
    for (t0, a0, b0), (t1, a1, b1) in zip(SKY_STOPS, SKY_STOPS[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            return (pygame.Color(a0).lerp(pygame.Color(a1), k),
                    pygame.Color(b0).lerp(pygame.Color(b1), k))
    _, a, b = SKY_STOPS[-1]
    return pygame.Color(a), pygame.Color(b)


def sky_color(t):
    """Litur efst á himninum við hlutfall t (0: bg, 1: focus), gegnum lögin."""
    return _sky_pair(t)[0]


def sky_at(t, y):
    """Litur himinsins í hæð y við hlutfall t."""
    top, hz = _sky_pair(t)
    k = min(1.0, max(0.0, y / SKY_HORIZON_Y)) ** SKY_GAMMA
    return top.lerp(hz, k)


def sun_center(t):
    """Miðja sólarinnar; hægir á sér undir lokin (ease-out)."""
    e = 1.0 - (1.0 - max(0.0, min(1.0, t))) ** 2
    return (SUN_X, round(SUN_START_Y + (SUN_END_Y - SUN_START_Y) * e))


def _smooth(t, a, b):
    """0 → 1 milli a og b (smoothstep)."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    k = max(0.0, min(1.0, (t - a) / (b - a)))
    return k * k * (3 - 2 * k)


# ── Kyrr lög (teiknuð einu sinni) ─────────────────
def _build_glow():
    size = 2 * SUN_GLOW_RADIUS + 1
    glow = pygame.Surface((size, size), pygame.SRCALPHA)
    c = pygame.Color(SUN_GLOW_COLOR)
    for i in range(SUN_GLOW_STEPS):
        f = i / (SUN_GLOW_STEPS - 1)
        radius = int(SUN_GLOW_RADIUS * (1.0 - f)) + 1
        a = int(SUN_GLOW_MAX_ALPHA * f ** SUN_GLOW_FALLOFF)
        pygame.draw.circle(glow, (c.r, c.g, c.b, a), (SUN_GLOW_RADIUS, SUN_GLOW_RADIUS), radius)
    return glow


def _build_mountains(size):
    surf = pygame.Surface(size, pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    draw_mountains(surf)
    return surf


def _caps(surf, points, lit, shade, top_y, glints=None):
    """Snjór á efstu tindum lagsins (2 px dálkar), með ljósri og skuggahlið; sólin er
    til hægri. `glints` (listi) fær staði á snjónum fyrir glitur."""
    lit, shade = pygame.Color(lit), pygame.Color(shade)
    w = surf.get_width()
    top = min(y for _, y in points)
    for x in range(0, w, UI_PX):
        ridge = _ridge_y(points, x + UI_PX / 2)
        k = 1.0 - (ridge - top) / CAP_RANGE
        if k <= 0:
            continue
        jag = CAP_JAG * (0.5 + 0.5 * math.sin(x * 0.11) * math.sin(x * 0.037 + 1.0))
        depth = int((CAP_DEPTH * k - jag) // UI_PX) * UI_PX
        if depth <= 0:
            continue
        slope = _ridge_y(points, x + UI_PX) - _ridge_y(points, x)
        color = lit if slope > 0 else shade
        y0 = int(math.ceil(ridge / UI_PX)) * UI_PX
        surf.fill(color, (x, y0 - top_y, UI_PX, depth))
        if glints is not None and slope > 0:
            glints.append((x, y0 + depth // 2))


def _rim(surf, points, top_y):
    """Gullin brún á hryggnum: sterk þar sem hlíðin snýr að sólinni (hægri)."""
    lit, dim = pygame.Color(RIM_LIT), pygame.Color(RIM_DIM)
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        color = lit if y1 > y0 else dim
        pygame.draw.line(surf, color, (x0, y0 - top_y + 1), (x1, y1 - top_y + 1), 2)


def _build_mountain_layers(size):
    """(nótt, dögun, glitstaðir): fjallalögin þrjú í báðum birtum (SRCALPHA, frá
    MOUNTAIN_TOP_Y niður)."""
    w, h = size
    hh = h - MOUNTAIN_TOP_Y
    top = MOUNTAIN_TOP_Y

    def poly(points):
        return [(x, y - top) for x, y in points] + [(w, hh), (0, hh)]

    night = pygame.Surface((w, hh), pygame.SRCALPHA)
    night.fill((0, 0, 0, 0))
    pygame.draw.polygon(night, pygame.Color(FAR_NIGHT), poly(MOUNTAIN_FAR))
    _caps(night, MOUNTAIN_FAR, *CAP_NIGHT, top)
    pygame.draw.polygon(night, pygame.Color(MOUNTAIN_BACK_COLOR), poly(MOUNTAIN_BACK))
    _caps(night, MOUNTAIN_BACK, *CAP_NIGHT, top)
    pygame.draw.polygon(night, pygame.Color(MOUNTAIN_COLOR), poly(MOUNTAIN))
    _caps(night, MOUNTAIN, mix(MOUNTAIN_COLOR, PALETTE["s"], 0.2),
          mix(MOUNTAIN_COLOR, PALETTE["s"], 0.08), top)
    pygame.draw.lines(night, pygame.Color(MOUNTAIN_RIDGE_COLOR), False,
                      [(x, y - top) for x, y in MOUNTAIN], 2)

    glints = []
    dawn = pygame.Surface((w, hh), pygame.SRCALPHA)
    dawn.fill((0, 0, 0, 0))
    pygame.draw.polygon(dawn, pygame.Color(FAR_DAWN), poly(MOUNTAIN_FAR))
    _caps(dawn, MOUNTAIN_FAR, *CAP_DAWN_FAR, top, glints)
    _rim(dawn, MOUNTAIN_FAR, top)
    pygame.draw.polygon(dawn, pygame.Color(BACK_DAWN), poly(MOUNTAIN_BACK))
    _caps(dawn, MOUNTAIN_BACK, *CAP_DAWN_BACK, top, glints)
    _rim(dawn, MOUNTAIN_BACK, top)
    pygame.draw.polygon(dawn, pygame.Color(FRONT_DAWN), poly(MOUNTAIN))
    _caps(dawn, MOUNTAIN, *CAP_DAWN_FRONT, top, glints)
    _rim(dawn, MOUNTAIN, top)
    rng = random.Random(GLINT_SEED)
    picked = rng.sample(glints, min(GLINT_COUNT, len(glints))) if glints else []
    glint_data = [(x, y, rng.uniform(*GLINT_PERIOD), rng.uniform(0, 2 * math.pi))
                  for x, y in picked]
    return night, dawn, glint_data


def _build_cloud(spec):
    """(nótt, dögun): eitt ský í lágri upplausn, stækkað × CLOUD_BLOCK (pixel art)."""
    _, _, w, h, seed, _ = spec
    lw, lh = max(4, w // CLOUD_BLOCK), max(3, h // CLOUD_BLOCK)
    rng = random.Random(seed)
    mask = pygame.Surface((lw, lh), pygame.SRCALPHA)
    mask.fill((0, 0, 0, 0))
    n = 4 + rng.randrange(3)
    flat = int(lh * 0.82)
    for i in range(n):
        cx = int(lw * (0.12 + 0.76 * (i + rng.random() * 0.6) / n))
        r = int(lh * rng.uniform(0.32, 0.55))
        cy = flat - r + rng.randrange(0, max(1, r // 2))
        pygame.draw.circle(mask, (255, 255, 255, 255), (cx, cy), max(1, r))
    pygame.draw.rect(mask, (255, 255, 255, 255), (int(lw * 0.1), flat - 2, int(lw * 0.8), 2))
    mask.fill((0, 0, 0, 0), (0, flat, lw, lh - flat))
    night = pygame.Surface((lw, lh), pygame.SRCALPHA)
    dawn = pygame.Surface((lw, lh), pygame.SRCALPHA)
    night.fill((0, 0, 0, 0))
    dawn.fill((0, 0, 0, 0))
    nc = pygame.Color(CLOUD_NIGHT)
    top, mid, low, rim = (pygame.Color(c) for c in (CLOUD_TOP, CLOUD_MID, CLOUD_LOW, CLOUD_RIM))
    for y in range(lh):
        f = y / max(1, flat - 1)
        c = top.lerp(mid, min(1.0, f * 1.6)) if f < 0.62 else mid.lerp(low, min(1.0, (f - 0.62) / 0.38))
        for x in range(lw):
            if mask.get_at((x, y)).a == 0:
                continue
            night.set_at((x, y), nc)
            below = y + 1 >= lh or mask.get_at((x, y + 1)).a == 0
            dawn.set_at((x, y), rim if below else c)
    size = (lw * CLOUD_BLOCK, lh * CLOUD_BLOCK)
    return pygame.transform.scale(night, size), pygame.transform.scale(dawn, size)


def _build_knoll(size, colors, shade=None):
    w, h = size
    edge, fill = (pygame.Color(c) for c in colors)
    top = min(y for _, y in KNOLL)
    surf = pygame.Surface((w, h - top), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    pts = [(x, y - top) for x, y in KNOLL]
    pygame.draw.polygon(surf, fill, pts)
    if shade is not None:                           # skuggi neðst (fjær sólinni)
        sc = pygame.Color(shade)
        hh = h - top
        for y in range(0, hh, UI_PX):
            k = (y / hh) ** 1.5 * 0.7
            row = fill.lerp(sc, k)
            for x in range(0, w, UI_PX):
                if surf.get_at((x, y)).a:
                    surf.fill(row, (x, y, UI_PX, UI_PX))
    pygame.draw.lines(surf, edge, False, pts[:-1], 4)
    return surf, top


class VictoryState(GameOverState):
    cause_color = UI["text"]
    REVEAL = REVEAL_VICTORY
    silver_ghost_alpha = SILVER_GHOST
    LAYOUT = LAYOUT_VICTORY                 # ── V41 ──

    def __init__(self, game=None):
        super().__init__(game)
        self.elapsed_ms = 0.0
        self._mountains = None
        self._glow = None
        self._lay = None

    def enter(self, summary=None, **kwargs):
        summary = dict(summary or {})
        summary["result"] = "victory"
        self.elapsed_ms = 0.0
        super().enter(summary=summary, **kwargs)
        # ── V20 (ákvörðun aðallotu) ── hnapparöðin hægra megin, fólkið við bæinn sést
        for button, key in zip(self.buttons, BUTTON_KEYS):
            button.rect = pygame.Rect(layout.VICTORY_BUTTONS[key]["rect"])

    # ── Tölur og textar ───────────────────────────
    def silver_amount(self):
        return victory_silver(self.summary.get("silver", 0))

    def exit(self):
        """Minni (bylgja 8): kyrr lög sigurskjásins losuð þegar hann hættir (og Game over)."""
        super().exit()
        clear_shared()

    def run_ended_data(self):
        data = super().run_ended_data()
        data["result"] = "victory"
        data["biome"] = self.summary.get("biome_index", 3)
        return data

    def title_text(self):
        return strings.VICTORY["title"]

    def cause_text(self):
        return strings.VICTORY["cause"]

    def advice_text(self):
        """v3 · V20: „RÁÐ ÖMMU“ er aðeins á Game over."""
        return None

    # ── V36 ── „Í baðstofuna“: eftirmálinn eftir fyrsta sigur / Þrettándann
    def epilogue_variant(self):
        """"sol", "threttandinn" eða None (meta/story.epilogue_variant); aðeins með
        game.gating (headless, --smoke og prófin sem eru til fara beint í baðstofuna)."""
        game = self.game
        if game is None or getattr(game, "gating", False) is not True:
            return None
        if getattr(game, "smoke", False):
            return None
        if getattr(game, "practice", None) is not None:    # ── V49 ── æfing: beint í baðstofuna
            return None
        from ..meta import story
        return story.epilogue_variant(getattr(game, "save_data", None))

    def _to_hub(self):
        if self.game is not None and getattr(self.game, "gating", False) is True:
            self.game.events.flush()            # run_ended afhent: runs_won og endarnir
        variant = self.epilogue_variant()
        if variant is None:
            super()._to_hub()
            return
        from .epilogue import EpilogueState
        self.game.fade()
        self.game.stack.switch(EpilogueState(self.game, variant))

    @property
    def progress(self):
        return sunrise_fraction(self.elapsed_ms)

    def flame(self):
        return 0.0

    # ── Uppfærsla ─────────────────────────────────
    def update(self, dt):
        self.elapsed_ms = min(SUNRISE_MS, self.elapsed_ms + dt * 1000.0)
        super().update(dt)

    # ── Texti með útlínu ──────────────────────────
    def outline_px(self, size):
        return TEXT_OUTLINE_PX if size >= TEXT_OUTLINE_BIG_SIZE else TEXT_OUTLINE_SMALL_PX

    def draw_heading(self, surf, text, spec, color):
        """Texti með dökkri útlínu: læsilegur bæði á dimmum og gullnum himni."""
        assets = self.game.assets
        img = assets.font(spec["size"]).render(text, True, pygame.Color(TEXT_OUTLINE_COLOR))
        rect = img.get_rect()
        align = spec.get("align", "center")
        if align == "right":
            rect.midright = spec["pos"]
        elif align == "left":
            rect.midleft = spec["pos"]
        else:
            rect.center = spec["pos"]
        px = self.outline_px(spec["size"])
        for dx, dy in _OUTLINE_OFFSETS:
            surf.blit(img, (rect.x + dx * px, rect.y + dy * px))
        draw_text_spec(surf, assets, text, spec, color)

    def draw_title(self, surf):
        k = self.reveal_of("title")
        dy = int(round((1.0 - k) * 12 / UI_PX)) * UI_PX
        self.heading(surf, self.title_text(), self.LAYOUT["title"], UI["text"], 255 * k, dy=dy)

    # ── V41: yfirlitið ────────────────────────────
    def summary_dx(self):
        """Hliðrun yfirlitsins til hægri (px, 2 px þrep): None fyrir SUMMARY_FROM_MS (ekkert
        teiknað), svo frá breidd rammans (utan skjás) niður í 0 á SUMMARY_SLIDE_MS."""
        t = self.anim_ms - SUMMARY_FROM_MS
        if t < 0:
            return None
        k = min(1.0, t / SUMMARY_SLIDE_MS)
        k = 1.0 - (1.0 - k) ** 3
        x0 = layout.VICTORY_SUMMARY["rect"][0]
        dx = int((WINDOW_W - x0) * (1.0 - k)) // UI_PX * UI_PX
        return dx

    def draw(self, surf, alpha):
        self.draw_background(surf)
        dx = self.summary_dx()
        if dx is not None:
            w, h = surf.get_size()
            target = surf if dx <= 0 else (surf.subsurface((dx, 0, w - dx, h)) if dx < w
                                           else None)
            if target is not None:
                self.draw_title(target)
                self.draw_cause(target)
                self.draw_killer(target)
                self.draw_stats(target)
                self.draw_side(target)
                self.draw_silver(target)
                self.draw_new(target)
        self.draw_seed(surf)
        self.draw_buttons(surf)

    def draw_seed(self, surf):
        """Seed kemur með spjaldinu (ekki á meðan sólin er ein á skjánum)."""
        k = self.reveal_of("panel")
        if k > 0:
            self.heading(surf, self.seed_text(), self.LAYOUT["seed"], UI["text_dim"], 255 * k)

    def new_lines(self):
        """„Nýtt“ brotið í línur innan rammans (mest max_lines)."""
        text = self.new_text()
        if not text:
            return []
        spec = self.LAYOUT["ach"]
        font = self.game.assets.font(spec["size"])
        width = layout.VICTORY_SUMMARY["rect"][2] - 2 * UI_PX
        return wrap_lines(font, text, width)[:spec.get("max_lines", 2)]

    def draw_new(self, surf):
        lines = self.new_lines()
        if not lines:
            return
        k = self.reveal_of("ach")
        if k <= 0:
            return
        spec = self.LAYOUT["ach"]
        x, y = spec["pos"]
        for i, line in enumerate(lines):
            line_spec = dict(spec, pos=(x, y + i * spec.get("line_h", 20)))
            self.heading(surf, line, line_spec, UI["text"], 255 * k)

    # ── Teikning ──────────────────────────────────
    def _layers(self, size):
        lay = self._lay
        if lay is None or lay["size"] != size:
            lay = _shared_layers(size, self.game.assets)
            self._lay = lay
        return lay

    def draw_background(self, surf):
        size = surf.get_size()
        lay = self._layers(size)
        t = self.progress
        s = self.anim_ms / 1000.0
        self._draw_sky(surf, lay, t)
        self._draw_stars(surf, lay, t, s)
        self._draw_aurora(surf, lay, t, s)
        self._draw_clouds(surf, lay, t, s)
        self._draw_sun(surf, lay, t, s)
        self._draw_birds(surf, t, s)
        self._draw_mountains(surf, lay, t, s)
        self._draw_foreground(surf, lay, t, s)

    def _draw_sky(self, surf, lay, t):
        col = lay["sky_col"]
        h = col.get_height()
        top, hz = _sky_pair(t)
        fill = col.fill
        for y in range(0, h, SKY_BAND_PX):
            k = min(1.0, y / SKY_HORIZON_Y) ** SKY_GAMMA
            fill(top.lerp(hz, k), (0, y, 1, SKY_BAND_PX))
        pygame.transform.scale(col, surf.get_size(), surf)

    def _draw_stars(self, surf, lay, t, s):
        fade = 1.0 - _smooth(t, 0.0, STAR_FADE_END)
        if fade <= 0:
            return
        top, hz = _sky_pair(t)
        fill = surf.fill
        for x, y, size, color, phase in lay["stars"]:
            k = min(1.0, y / SKY_HORIZON_Y) ** SKY_GAMMA
            sky = top.lerp(hz, k)
            tw = 0.6 + 0.4 * math.sin(s * STAR_TWINKLE + phase)
            fill(sky.lerp(color, fade * tw), (x, y, size, size))

    def _draw_aurora(self, surf, lay, t, s):
        fade = 1.0 - _smooth(t, 0.0, AURORA_FADE_END)
        if fade <= 0:
            return
        w = surf.get_width()
        for i, (img, top, period) in enumerate(lay["aurora"]):
            off = int(s * AURORA_SCROLL[i]) % period
            img.set_alpha(int(255 * fade))
            surf.blit(img, (0, top), (off, 0, w, img.get_height()))

    def _draw_clouds(self, surf, lay, t, s):
        lit = _smooth(t, CLOUD_LIT_FROM, 1.0)
        w = surf.get_width()
        for (night, dawn), (cx, cy, cw, ch, _, speed) in zip(lay["clouds"], CLOUDS):
            iw = night.get_width()
            span = w + iw
            x = int((cx - iw // 2 + speed * s + iw) % span) - iw
            x = x // UI_PX * UI_PX
            y = max(CLOUD_MIN_Y, cy - night.get_height() // 2)
            if lit < 1.0:
                surf.blit(night, (x, y))
            if lit > 0.0:
                dawn.set_alpha(int(255 * lit))
                surf.blit(dawn, (x, y))

    def _draw_sun(self, surf, lay, t, s):
        cx, cy = sun_center(t)
        surf.blit(lay["glow"], (cx - SUN_GLOW_RADIUS, cy - SUN_GLOW_RADIUS))
        rays = _smooth(t, RAY_FROM, 1.0)
        if rays > 0:
            layer = lay["rays"]
            layer.fill((0, 0, 0, 0))
            c = pygame.Color(RAY_COLOR)
            r0 = RAY_LEN
            base = math.radians(RAY_SPEED_DEG * s)
            half = math.radians(RAY_HALF_DEG)
            for length, alpha in RAY_TIERS:
                a = int(alpha * rays)
                if a <= 0:
                    continue
                L = RAY_LEN * length
                for i in range(RAY_COUNT):
                    ang = base + 2 * math.pi * i / RAY_COUNT
                    wid = half * (1.0 if i % 2 == 0 else 0.6)
                    p1 = (r0 + L * math.cos(ang - wid), r0 + L * math.sin(ang - wid))
                    p2 = (r0 + L * math.cos(ang + wid), r0 + L * math.sin(ang + wid))
                    pygame.draw.polygon(layer, (c.r, c.g, c.b, a), ((r0, r0), p1, p2))
            surf.blit(layer, (cx - r0, cy - r0))
        pygame.draw.circle(surf, pygame.Color(SUN_COLOR), (cx, cy), SUN_RADIUS)
        pygame.draw.circle(surf, pygame.Color(SUN_RIM_COLOR), (cx, cy), SUN_RADIUS, 2)

    def _draw_birds(self, surf, t, s):
        ms = self.anim_ms
        if ms < BIRDS_FROM_MS:
            return
        bs = (ms - BIRDS_FROM_MS) / 1000.0
        k = _smooth(ms, BIRDS_FROM_MS, BIRDS_FROM_MS + 600)
        top, hz = _sky_pair(t)
        bc = pygame.Color(BIRD_COLOR)
        for x0, y0, speed, phase in BIRDS:
            x = int((x0 + speed * bs) % BIRD_WRAP) - 100
            if not 8 <= x <= surf.get_width() - 8:
                continue
            y = int(y0 + 4 * math.sin(bs * 0.9 + phase))
            sky = top.lerp(hz, min(1.0, y / SKY_HORIZON_Y) ** SKY_GAMMA)
            color = sky.lerp(bc, k)
            up = int(bs * BIRD_FLAP_HZ * 2 + phase * 3) % 2 == 0
            dy = -3 if up else 1
            pygame.draw.line(surf, color, (x - BIRD_SPAN, y + dy), (x, y), 2)
            pygame.draw.line(surf, color, (x, y), (x + BIRD_SPAN, y + dy), 2)

    def _draw_mountains(self, surf, lay, t, s):
        night, dawn, glints = lay["mountains"]
        dawn_k = _smooth(t, 0.15, 1.0)
        if dawn_k < 1.0:
            surf.blit(night, (0, MOUNTAIN_TOP_Y))
        if dawn_k > 0:
            dawn.set_alpha(int(255 * dawn_k))
            surf.blit(dawn, (0, MOUNTAIN_TOP_Y))
        g = _smooth(t, GLINT_FROM, 1.0)
        if g <= 0:
            return
        base = pygame.Color(CAP_DAWN_BACK[0])
        white = pygame.Color(GLINT_COLOR)
        fill = surf.fill
        for x, y, period, phase in glints:
            b = math.sin(2 * math.pi * s / period + phase)
            if b < 0.55:
                continue
            k = g * (b - 0.55) / 0.45
            c = base.lerp(white, k)
            fill(c, (x, y, 2, 2))
            if k > 0.6:
                fill(c, (x - 2, y, 2, 2))
                fill(c, (x + 2, y, 2, 2))
                fill(c, (x, y - 2, 2, 2))
                fill(c, (x, y + 2, 2, 2))

    def _draw_foreground(self, surf, lay, t, s):
        dawn_k = _smooth(t, 0.2, 1.0)
        (kn, kd, ktop), (fn, fd), people = lay["knoll"], lay["farm"], lay["people"]
        for night, dawn, pos in ((kn, kd, (0, ktop)), (fn, fd, FARM_POS)):
            if dawn_k < 1.0:
                surf.blit(night, pos)
            if dawn_k > 0:
                dawn.set_alpha(int(255 * dawn_k))
                surf.blit(dawn, pos)
        self._draw_farm_smoke(surf, t, s)
        for night, dawn, pos in people:
            if dawn_k < 1.0:
                surf.blit(night, pos)
            if dawn_k > 0:
                dawn.set_alpha(int(255 * dawn_k))
                surf.blit(dawn, pos)

    def _draw_farm_smoke(self, surf, t, s):
        ms = self.anim_ms
        x0 = FARM_POS[0] + (CHIMNEY[0] + 1.5) * FARM_SCALE
        y0 = FARM_POS[1] + CHIMNEY[1] * FARM_SCALE
        smoke = pygame.Color(SMOKE_COLOR)
        for i in range(SMOKE_PUFFS):
            age = (ms + i * SMOKE_PERIOD_MS / SMOKE_PUFFS) % SMOKE_PERIOD_MS
            k = age / SMOKE_PERIOD_MS
            y = y0 - SMOKE_RISE * k
            x = x0 - SMOKE_DRIFT * k ** 1.4 + 3 * math.sin(k * 6 + i)
            sky = sky_at(t, y)
            dens = (1.0 - k) ** 1.4 * 0.55
            color = sky.lerp(smoke.lerp(pygame.Color(CLOUD_LOW), 0.5 * t), dens)
            r = SMOKE_R[0] + (SMOKE_R[1] - SMOKE_R[0]) * k
            pygame.draw.circle(surf, color, (int(x) // UI_PX * UI_PX, int(y) // UI_PX * UI_PX),
                               int(r))


_SHARED = {}


def clear_shared():
    """Minni (bylgja 8): `_SHARED` tæmt; næsta teikning smíðar lögin aftur (sömu bæti)."""
    _SHARED.clear()


def _shared_layers(size, assets):
    """Kyrr lög sigurskjásins (sameiginleg öllum VictoryState-tilvikum)."""
    key = (tuple(size), id(assets))
    lay = _SHARED.get(key)
    if lay is not None:
        return lay
    w, h = size
    rng = random.Random(STAR_SEED)
    stars = []
    x0, y0, x1, y1 = STAR_AREA
    for _ in range(STAR_COUNT):
        x = rng.randrange(x0, x1) // UI_PX * UI_PX
        y = rng.randrange(y0, y1) // UI_PX * UI_PX
        ridge = min(_ridge_y(MOUNTAIN_FAR, x), _ridge_y(MOUNTAIN_BACK, x), _ridge_y(MOUNTAIN, x))
        if y > ridge - 8:
            continue
        size_px = 2 if rng.random() < 0.8 else 4
        stars.append((x, y, size_px, pygame.Color(rng.choice(STAR_COLORS)),
                      rng.uniform(0, 2 * math.pi)))
    aurora = []
    for i in AURORA_USE:
        band = AURORA_BANDS[i]
        img, top = _aurora_band(w, *band)
        aurora.append((img, max(top, CLOUD_MIN_Y // 2), band[3]))
    farm = assets.sprite(FARM_SPRITE, outline=False)
    fw, fh = farm.get_size()
    farm = pygame.transform.scale(farm, (fw * FARM_SCALE, fh * FARM_SCALE))
    farm_n = farm.copy()
    farm_n.fill(FARM_NIGHT_MULT, special_flags=pygame.BLEND_RGB_MULT)
    # Ljós í gluggunum logar líka um nóttina.
    lit = pygame.Color(PALETTE["y"])
    for gy, row in enumerate(GRIDS[FARM_SPRITE]["grid"]):
        for gx, ch in enumerate(row):
            if ch in "yY":
                farm_n.fill(lit, (gx * FARM_SCALE, gy * FARM_SCALE, FARM_SCALE, FARM_SCALE))
    people = []
    for name, cx, feet in PEOPLE:
        img = assets.sprite(name)
        iw, ih = img.get_size()
        img = pygame.transform.scale(img, (iw * PEOPLE_SCALE, ih * PEOPLE_SCALE))
        night = img.copy()
        night.fill(PEOPLE_NIGHT_MULT, special_flags=pygame.BLEND_RGB_MULT)
        pos = (cx - img.get_width() // 2, feet - img.get_height() + PEOPLE_SCALE * 2)
        people.append((night, img, pos))
    kn, ktop = _build_knoll(size, KNOLL_NIGHT)
    kd, _ = _build_knoll(size, KNOLL_DAWN, KNOLL_SHADE_DAWN)
    lay = {
        "size": tuple(size),
        "sky_col": pygame.Surface((1, h)),
        "stars": stars,
        "aurora": aurora,
        "clouds": [_build_cloud(c) for c in CLOUDS],
        "glow": _build_glow(),
        "rays": pygame.Surface((2 * RAY_LEN, 2 * RAY_LEN), pygame.SRCALPHA),
        "mountains": _build_mountain_layers(size),
        "knoll": (kn, kd, ktop),
        "farm": (farm_n, farm),
        "people": people,
    }
    _SHARED[key] = lay
    return lay


__all__ = ["VictoryState", "victory_silver", "SUNRISE_MS", "GRIDS"]
