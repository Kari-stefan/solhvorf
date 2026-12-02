"""IntroState: upphafsatriðið (v3 · V41; PLAN-V3.md, V41 liður 1).

Fjórar myndir í 1280 × 720, `IMAGE_MS` (3,5 s) hver, alls `TOTAL_MS` (14 s), með
`SWAP_MS` (300 ms) skiptum gegnum svart í fjórum dither-þrepum (Bayer 4 × 4 á 2 px neti).
Texti neðst, miðjaður, í STORT ×2:

1. Bærinn undir norðurljósum og sólin kemur ekki upp (bakgrunnur aðalvalmyndarinnar,
   `main_menu._draw_animated_background`, og `f_baer` ×4) · `strings.STORY[0]`
2. Skuggamynd Grýlu á fjallsbrún (`gryla` í `x`/`k`, ×4) með glóandi poka (`g_sack`)
   · `strings.STORY[1]`
3. Baðstofan: Amma réttir Sunnu lampann (gridin `hub_*`, `amma`, `sunna_d_idle_0`, ×4)
   · `strings.STORY[2]`
4. Sunna við hellisopið, bakið í okkur (`main_menu._cave`, `sunna_u_idle_0` ×4)
   · `strings.SAGA["intro_4"]` (efnispakkinn `content/packs/v41_saga.py`)

Hvaða takki, músarsmellur eða hnappur stýripinna sem er (`CONTROLLERBUTTONDOWN`, V40)
sleppir öllu atriðinu; eftir 14 s fer það sjálft í aðalvalmyndina (fade). `should_play`:
aðeins þegar `game.gating` er satt og `stats["runs_started"] == 0` (BootState ræsir það í
stað MainMenuState); ekkert nýtt í vistun. Myndir atriðisins eru í cache og losna í `exit`.
"""

import math

import pygame

from .. import strings
from ..config import COLORS, PALETTE, UI, WINDOW
from ..ui.widgets import PX
from .base import GameState
from .main_menu import (CAVE_CENTER, CAVE_SIZE, MOUNTAIN, _draw_animated_background,
                        _layers, _ridge_y)

IMAGE_MS = 3500                 # hver mynd
IMAGES = 4
TOTAL_MS = IMAGE_MS * IMAGES    # 14 s
SWAP_MS = 300                   # skipti gegnum svart (miðjað á mörkum mynda)
DITHER_STEPS = 4
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
DITHER_CELL = PX                # einn reitur mynstursins (2 px)
MASK_KEY = (255, 0, 255)
BLACK = (0, 0, 0)

# ── Textinn ──
TEXT_SCALE = 2                  # STORT ×2
TEXT_Y = 680                    # lóðrétt miðja
TEXT_COLOR = UI["text"]
TEXT_OUTLINE = COLORS["bg"]
SPRITE_SCALE = 4

# ── Mynd 1: bærinn ──
FARM_SPRITE = "f_baer"
FARM_MIDBOTTOM = (300, 596)
FARM_NIGHT_MULT = (70, 72, 96)

# ── Mynd 2: Grýla á fjallsbrúninni ──
GRYLA_SPRITE = "gryla"
GRYLA_X = 600                   # miðja (x) á hryggnum
GRYLA_SINK = 8                  # fæturnir ná aðeins niður fyrir brúnina
SACK_SPRITE = "g_sack"
SACK_OFFSET = (56, -100)        # miðja poka frá fótum Grýlu (px á skjá)
SILHOUETTE = PALETTE["x"]       # skuggamyndin í x/k: fylling x, útlína k
SILHOUETTE_RIM = PALETTE["k"]
SACK_GLOW_RADIUS = 96
SACK_GLOW_COLOR = COLORS["lamp"]
SACK_GLOW_STEPS = 16
SACK_GLOW_MAX_ALPHA = 150

# ── Mynd 3: baðstofan ──
ROOM_WALL = PALETTE["N"]
ROOM_PLANK = PALETTE["n"]
ROOM_BEAM = PALETTE["k"]
ROOM_FLOOR = PALETTE["K"]
ROOM_FLOOR_LINE = PALETTE["x"]
ROOM_FLOOR_Y = 560
PLANK_W = 48
ROOM_PROPS = (                  # (grid, midbottom) ×4
    ("hub_gluggi", (300, 300)),
    ("hub_hilla", (900, 300)),
    ("hub_rekkja", (1110, 600)),
    ("hub_rokkur", (190, 600)),
    ("hub_hlodir", (420, 600)),
    ("hub_eldur_0", (420, 568)),
    ("hub_kollur", (820, 600)),
    ("hub_karfa", (930, 600)),
)
PEOPLE = (("amma", (580, 604)), ("sunna_d_idle_0", (700, 604)))
FIRE_GLOW = ((420, 540), 220)   # (miðja, radíus)
LAMP_GLOW = ((656, 520), 150)
ROOM_GLOW_COLOR = COLORS["lamp"]
ROOM_GLOW_STEPS = 20
ROOM_GLOW_MAX_ALPHA = 110
ROOM_SHADE_ALPHA = 150          # dimma í hornum (dýpt), teiknuð einu sinni

# ── Mynd 4: Sunna við hellisopið ──
SUNNA_BACK = "sunna_u_idle_0"
SUNNA_SINK = 4


def runs_started(game):
    stats = (getattr(game, "save_data", None) or {}).get("stats") or {}
    try:
        return int(stats.get("runs_started", 0) or 0)
    except (TypeError, ValueError):
        return 0


def should_play(game):
    """True þegar upphafsatriðið á að koma: `game.gating` satt (V21; ósatt í headless,
    --smoke og prófum) og ekkert run hefur verið byrjað (`stats["runs_started"] == 0`)."""
    if game is None or getattr(game, "gating", False) is not True:
        return False
    if getattr(game, "smoke", False):
        return False
    return runs_started(game) == 0


def texts():
    """Textarnir fjórir í röð (þrír orðrétt úr STORY, sá fjórði úr SAGA)."""
    story = list(strings.STORY)
    last = (getattr(strings, "SAGA", None) or {}).get("intro_4", "")
    return [story[0], story[1], story[2], last]


def dither_level(t_ms):
    """Þrep dither-skiptanna (0 = ekkert, 4 = alsvart) á tíma t_ms í atriðinu."""
    half = SWAP_MS / 2.0
    for i in range(1, IMAGES):
        b = i * IMAGE_MS
        if b - half <= t_ms < b + half:
            k = 1.0 - abs(t_ms - b) / half            # 0 við jaðra, 1 á mörkunum
            return max(1, min(DITHER_STEPS, int(math.ceil(k * DITHER_STEPS))))
    return 0


def image_index(t_ms):
    return max(0, min(IMAGES - 1, int(t_ms // IMAGE_MS)))


def _scaled(img, k):
    return pygame.transform.scale(img, (img.get_width() * k, img.get_height() * k))


def _glow(radius, color, steps, max_alpha, falloff=1.6):
    """Þrepaður ljómi (SRCALPHA), teiknaður einu sinni."""
    c = pygame.Color(color)
    surf = pygame.Surface((2 * radius, 2 * radius), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    for i in range(steps):
        t = i / (steps - 1)
        r = int(radius * (1.0 - t)) // PX * PX + PX
        pygame.draw.circle(surf, (c.r, c.g, c.b, int(max_alpha * t ** falloff)),
                           (radius, radius), r)
    return surf


def _silhouette(img):
    """Skuggamynd: allt í SILHOUETTE, með SILHOUETTE_RIM á brúninni (reitir ×4)."""
    w, h = img.get_size()
    out = pygame.Surface((w, h), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    dark, rim = pygame.Color(SILHOUETTE), pygame.Color(SILHOUETTE_RIM)
    src = img.copy()
    for y in range(0, h, SPRITE_SCALE):
        for x in range(0, w, SPRITE_SCALE):
            if src.get_at((x, y)).a == 0:
                continue
            edge = any(not (0 <= x + dx < w and 0 <= y + dy < h)
                       or src.get_at((x + dx, y + dy)).a == 0
                       for dx, dy in ((-SPRITE_SCALE, 0), (SPRITE_SCALE, 0),
                                      (0, -SPRITE_SCALE), (0, SPRITE_SCALE)))
            out.fill(rim if edge else dark, (x, y, SPRITE_SCALE, SPRITE_SCALE))
    return out


class IntroState(GameState):
    def __init__(self, game=None):
        super().__init__(game)
        self.elapsed_ms = 0.0
        self.done = False
        self._cache = {}
        self._mask = None
        self._mask_level = None
        self._pads = set()

    # ── Líftími ───────────────────────────────────
    def enter(self, **kwargs):
        self.elapsed_ms = 0.0
        self.done = False
        self._pads = self._pad_buttons(getattr(self.game, "input", None))
        audio = getattr(self.game, "audio", None)
        if audio is not None:
            audio.set_music(None)
            audio.set_track("valmynd")      # lag valmyndarinnar (V15) undir atriðinu

    def exit(self):
        """Myndir atriðisins losaðar (maskinn, baðstofan, sprites ×4, textar)."""
        self.release()

    def release(self):
        self._cache.clear()
        self._mask = None
        self._mask_level = None

    def cache_size(self):
        return len(self._cache) + (1 if self._mask is not None else 0)

    # ── Inntak og uppfærsla ───────────────────────
    @staticmethod
    def _pad_buttons(inp):
        down = getattr(inp, "_pad_down", None) or ()
        return {i for i in down if isinstance(i, tuple) and i and i[0] == "c"}

    def skip_pressed(self, inp):
        """True ef takki, músartakki eða hnappur stýripinna fór niður í rammanum."""
        typed = getattr(inp, "_typed", None)
        if typed:
            return True
        pads = self._pad_buttons(inp)
        new = pads - self._pads
        self._pads = pads
        return bool(new)

    def handle_input(self, inp):
        if not self.done and self.skip_pressed(inp):
            self.finish()

    def update(self, dt):
        if self.done:
            return
        self.elapsed_ms += dt * 1000.0
        if self.elapsed_ms >= TOTAL_MS:
            self.finish()

    def finish(self):
        """Atriðinu lokið (eða sleppt): fade í aðalvalmyndina."""
        if self.done:
            return
        self.done = True
        from .main_menu import MainMenuState
        game = self.game
        game.fade()
        game.stack.switch(MainMenuState(game))

    # ── Myndir (cache) ────────────────────────────
    def _get(self, key, build):
        v = self._cache.get(key)
        if v is None:
            v = build()
            self._cache[key] = v
        return v

    def _sprite(self, name, scale=SPRITE_SCALE):
        return self._get(("sprite", name, scale),
                         lambda: _scaled(self.game.assets.sprite(name), scale))

    def _text(self, index):
        def build():
            font = self.game.assets.pixel_font("stort", TEXT_SCALE)
            text = texts()[index]
            sharp = font.render(text, False, pygame.Color(TEXT_COLOR))
            dark = font.render(text, False, pygame.Color(TEXT_OUTLINE))
            w, h = sharp.get_size()
            img = pygame.Surface((w + 2 * PX, h + 2 * PX), pygame.SRCALPHA)
            img.fill((0, 0, 0, 0))
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx or dy:
                        img.blit(dark, (PX + dx * PX, PX + dy * PX))
            img.blit(sharp, (PX, PX))
            return img
        return self._get(("text", index), build)

    def _farm(self):
        def build():
            assets = self.game.assets
            farm = _scaled(assets.sprite(FARM_SPRITE), SPRITE_SCALE)
            farm.fill(FARM_NIGHT_MULT, special_flags=pygame.BLEND_RGB_MULT)
            lit = pygame.Color(PALETTE["y"])
            from ..sprites import EXTRA_SPRITES
            grid = EXTRA_SPRITES[FARM_SPRITE]["grid"]
            for gy, row in enumerate(grid):
                for gx, ch in enumerate(row):
                    if ch in "yY":                  # ljós í gluggunum (+1: útlínan)
                        farm.fill(lit, ((gx + 1) * SPRITE_SCALE, (gy + 1) * SPRITE_SCALE,
                                        SPRITE_SCALE, SPRITE_SCALE))
            return farm
        return self._get("farm", build)

    def _gryla(self):
        return self._get("gryla", lambda: _silhouette(self._sprite(GRYLA_SPRITE)))

    def _sack_glow(self):
        return self._get("sack_glow", lambda: _glow(SACK_GLOW_RADIUS, SACK_GLOW_COLOR,
                                                    SACK_GLOW_STEPS, SACK_GLOW_MAX_ALPHA))

    def _room(self, size):
        return self._get(("room", size), lambda: self._build_room(size))

    def _build_room(self, size):
        w, h = size
        room = pygame.Surface(size)
        room.fill(pygame.Color(ROOM_WALL))
        plank = pygame.Color(ROOM_PLANK)
        for x in range(0, w, PLANK_W):
            room.fill(plank, (x, 0, PX, ROOM_FLOOR_Y))
        beam = pygame.Color(ROOM_BEAM)
        room.fill(beam, (0, 120, w, 3 * PX))
        for x in range(160, w, 320):
            room.fill(beam, (x, 0, 4 * PX, ROOM_FLOOR_Y))
        room.fill(pygame.Color(ROOM_FLOOR), (0, ROOM_FLOOR_Y, w, h - ROOM_FLOOR_Y))
        line = pygame.Color(ROOM_FLOOR_LINE)
        for y in range(ROOM_FLOOR_Y, h, 24):
            room.fill(line, (0, y, w, PX))
        for name, (mx, my) in ROOM_PROPS:
            img = self._sprite(name)
            room.blit(img, img.get_rect(midbottom=(mx, my)))
        for (center, radius) in (FIRE_GLOW, LAMP_GLOW):
            g = _glow(radius, ROOM_GLOW_COLOR, ROOM_GLOW_STEPS, ROOM_GLOW_MAX_ALPHA)
            room.blit(g, (center[0] - radius, center[1] - radius))
        for name, (mx, my) in PEOPLE:
            img = self._sprite(name)
            room.blit(img, img.get_rect(midbottom=(mx, my)))
        # dýpt: dimmt í hornunum (einu sinni, í myndina sjálfa)
        shade = pygame.Surface(size, pygame.SRCALPHA)
        shade.fill((0, 0, 0, 0))
        steps = 8
        for i in range(steps):
            a = int(ROOM_SHADE_ALPHA * (1 - i / steps) ** 2)
            band = (i + 1) * 3 * PX * 4
            shade.fill((0, 0, 0, a), (0, 0, band // 2, h))
            shade.fill((0, 0, 0, a), (w - band // 2, 0, band // 2, h))
        room.blit(shade, (0, 0))
        return room

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        t = self.elapsed_ms
        idx = image_index(t)
        size = surf.get_size()
        self._draw_image(surf, idx, t)
        text = self._text(idx)
        surf.blit(text, text.get_rect(center=(size[0] // 2, TEXT_Y)))
        level = dither_level(t)
        if level >= DITHER_STEPS:
            surf.fill(BLACK)
        elif level > 0:
            surf.blit(self._dither_mask(size, level), (0, 0))

    def _draw_image(self, surf, idx, t):
        size = surf.get_size()
        if idx == 2:
            surf.blit(self._room(size), (0, 0))
            return
        lay = _layers(tuple(size))
        _draw_animated_background(surf, lay, t / 1000.0)
        if idx == 0:
            farm = self._farm()
            surf.blit(farm, farm.get_rect(midbottom=FARM_MIDBOTTOM))
        elif idx == 1:
            feet_y = int(_ridge_y(MOUNTAIN, GRYLA_X)) + GRYLA_SINK
            gryla = self._gryla()
            surf.blit(gryla, gryla.get_rect(midbottom=(GRYLA_X, feet_y)))
            sx, sy = GRYLA_X + SACK_OFFSET[0], feet_y + SACK_OFFSET[1]
            glow = self._sack_glow()
            surf.blit(glow, (sx - SACK_GLOW_RADIUS, sy - SACK_GLOW_RADIUS))
            sack = self._sprite(SACK_SPRITE)
            surf.blit(sack, sack.get_rect(center=(sx, sy)))
        else:
            cx, cy = CAVE_CENTER
            ground = cy + CAVE_SIZE[1] // 2
            sunna = self._sprite(SUNNA_BACK)
            surf.blit(sunna, sunna.get_rect(midbottom=(cx, ground + SUNNA_SINK)))

    def _dither_mask(self, size, level):
        """Forúthlutaður maski (litlykill): svartir reitir eftir Bayer-þrepi `level`."""
        mask = self._mask
        if mask is None or mask.get_size() != size:
            mask = pygame.Surface(size)
            mask.set_colorkey(MASK_KEY)
            self._mask = mask
            self._mask_level = None
        if self._mask_level != level:
            n = len(BAYER)
            cell = DITHER_CELL
            tile_w = n * cell
            limit = level * (n * n) // DITHER_STEPS
            row = pygame.Surface((size[0], tile_w))
            row.fill(MASK_KEY)
            tile = pygame.Surface((tile_w, tile_w))
            tile.fill(MASK_KEY)
            for j in range(n):
                for i in range(n):
                    if BAYER[j][i] < limit:
                        tile.fill(BLACK, (i * cell, j * cell, cell, cell))
            for x in range(0, size[0], tile_w):
                row.blit(tile, (x, 0))
            for y in range(0, size[1], tile_w):
                mask.blit(row, (0, y))
            self._mask_level = level
        return mask


__all__ = ["IntroState", "should_play", "texts", "dither_level", "image_index",
           "IMAGE_MS", "TOTAL_MS", "SWAP_MS"]
