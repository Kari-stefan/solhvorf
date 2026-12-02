"""RuneChoiceState: val á rún af 1–4 spjöldum (kafli 14, „Skjár: Rúnaval“; kafli 21).

Overlay sem frystir RunState. `enter(run=..., offer=[id, ...], can_skip=True,
on_done=None)`. Val: `run.take_rune(id)`, pop og svo `on_done(id)` (None ef sleppt).

Útlit (áfangi 2 · P15): spjöldin koma inn hvert á eftir öðru (UI["card_stagger_ms"]),
renna upp og snúast fram (breiddin vex úr 0) með ljósglampa. Hvert spjald hefur
ramma í lit rarity með hornhnútum, stórt þykkt tákn með bjarma sem púlsar, daufar
ristur í bakgrunni og fót með skilrúmi. Spjald í fókus lyftist, bjarminn styrkist
og neistar stíga frá tákninu; hin dofna aðeins. Mögnuð rún fær gullna geisla.
Valið sjálft gerist strax (eins og áður): skjárinn lokast í sama skrefi.

Kyrrstæð lög (spjald per rún, titill, ábending, dimma) eru teiknuð einu sinni í
cache; í kyrrstöðu verður engin ný mynd til per ramma. Öll hreyfing kemur úr
uppsöfnuðum `dt` (age_ms), svo sama skrefafjöldi gefur sömu mynd.

v3 · V20: `enter(source="rune_stone")`. Við `source == "boss"` gera Bil og vinstri
smellur ekkert fyrstu `ENDSCREEN["rune_guard_ms"]` (500) ms og fókusinn (lyfting, bjarmi,
neistar) kviknar fyrst þá; Enter, 1/2/3 og A/D virka frá fyrsta ramma.

v3 · V23: allt að fjögur spjöld (rúnin Gjöf bætir einu við Boss-tilboðið): x spjaldanna úr
`layout.RUNE_CHOICE["card_x"][n]` (CARD_X_FALLBACK þar til línan fyrir n = 4 er í
layout.py) og [4] velur fjórða. Bandrún (rarity "band", ekki í strings.RARITY_NAMES)
fær heitið strings.BANDRUNE["rarity"] („Bandrún“) í fótinn.
"""

import math

import pygame

from .. import config, strings
from ..config import COLORS, PALETTE, RARITY_COLORS, RUNES, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.glyphs import draw_glyph, glow_pad, glyph_glow, glyph_image
from ..ui.widgets import (KNOT_CELLS, KNOT_CENTER, PX, UI_BACK, UI_MOVE, UI_SELECT,
                          glow_text, mix, play_ui)
from .base import GameState
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

L = layout.RUNE_CHOICE
PICK_ACTIONS = ("pick_1", "pick_2", "pick_3", "pick_4")    # V23: pick_4 (Gjöf og Boss)
MAX_CARDS = len(PICK_ACTIONS)
# V23: x spjaldanna fjögurra ef layout.RUNE_CHOICE["card_x"] hefur ekki enn lykilinn 4
CARD_X_FALLBACK = {4: (10, 330, 650, 970)}

# ── Spjöldin renna upp (kafli 14): fastar sem ekki eru í config.py ──
CARD_SLIDE_PX = 40          # spjald byrjar 40 px neðar
CARD_SLIDE_MS = 200         # og rennur upp (og birtist) á 200 ms
MS_PER_S = 1000.0

# ── P15: innkoma ──────────────────────────────────
FLIP_END = 0.7              # snúningurinn (breidd 0 → full) klárast við 70 % innkomunnar
FLIP_MIN_W = 2              # minnsta breidd spjalds sem er teiknað
SCALE_VIEWS_MAX = 64        # V50: undirmyndir skölunarbiðminnis (ein á breidd innkomunnar)
GLARE_START = 0.35          # ljósglampinn fer yfir spjaldið frá 35 % …
GLARE_W = 70                # breidd glampans (px)
GLARE_SLANT = 0.45          # halli glampans (px til hliðar per px niður)
GLARE_ALPHA = 150

# ── P15: spjaldið ─────────────────────────────────
CARD_FILL_TOP_MIX = 0.10    # fylling efst: panel_hi → rarity
CARD_FILL_BOTTOM = COLORS["panel"]
CARD_FRAME_INNER_MIX = 0.55 # innri rammi: rarity → fylling
CARD_INNER_INSET = 3 * PX   # innri rammi 6 px inni (eins og widgets)
KNOT_CORE_MIX = 0.6         # miðja hnúts: rarity → hvítt
GEM_CELLS = ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2))   # lítill tígull (skilrúm, rarity)
BIG_GEM = ((2, 0), (1, 1), (2, 1), (3, 1), (0, 2), (1, 2), (3, 2), (4, 2), (1, 3), (2, 3),
           (3, 3), (2, 4))                             # stór tígull á miðri efri og neðri brún
HALO_RADIUS = 92            # mjúkur ljóskringur bak við táknið (bakaður í spjaldið)
HALO_STEPS = 14
HALO_MAX_ALPHA = 46
RUNE_ETCH_MIX = 0.16        # ristur: fylling → rarity
RUNE_ETCH_UNIT = 4
RUNE_ETCH_COLS = (24, 276)  # x miðju ristanna (vinstri og hægri dálkur)
RUNE_ETCH_ROWS = (44, 92, 140)
DIVIDER_Y = 244             # skilrúm milli merkingar og áhrifa (y í spjaldinu)
DIVIDER_HALF_W = 108
DIVIDER_MIX = 0.6
FOOTER_TOP = 334            # fótur (rarity) frá þessu y að innri ramma
FOOTER_MIX = 0.45           # fylling fótar: fylling → bg
RARITY_DIAMOND_GAP = 12     # bil frá texta rarity að tígli

# ── P15: tákn og bjarmi ───────────────────────────
GLYPH_BOLD_W = 7
GLYPH_CORE_W = 3
GLYPH_CORE_MIX = 0.5
GLOW_SPREAD = 10
GLOW_STRENGTH = 2
GLOW_BASE = 120             # alpha bjarmans án fókus …
GLOW_FOCUS = 255            # … og í fókus
GLOW_PULSE = 0.22           # hlutfallsleg sveifla
GLOW_PULSE_S = 2.4          # einn púls (s)

# ── P15: fókus ────────────────────────────────────
FOCUS_LIFT_PX = 8
FOCUS_MS = 120              # fókus færist á 120 ms (lyfting, bjarmi, dofnun)
UNFOCUS_DIM = 64            # alpha dökku hulunnar yfir spjaldi sem er ekki í fókus
OUTER_GLOW = ((2, 150), (2, 90), (2, 50), (2, 24))   # (þykkt, alpha) út á við
SPARKS = 10                 # neistar sem stíga frá tákni í fókus
SPARK_LIFE_S = 1.3
SPARK_RISE = 70             # px upp á líftímanum
SPARK_SWAY = 6
SPARK_SIZE = 2 * PX
SPARK_MIX = 0.55            # neisti: rarity → hvítt

# ── P15: geislar Magnaðrar rúnar ──────────────────
RAY_COLOR = PALETTE["y"]
RAY_COUNT = 14
RAY_HALF_DEG = 4.5
RAY_RADIUS = 340
RAY_ALPHA = 120
RAY_PEAK = 0.62             # geislarnir eru sterkastir í þessu hlutfalli radíussins …
RAY_INNER = 0.2             # … og ósýnilegir innan þessa
RAY_PULSE_S = 3.2

# ── P15: titill ───────────────────────────────────
TITLE_GLOW_COLOR = COLORS["lamp"]
TITLE_GLOW_SPREAD = 14
TITLE_GLOW_MIN = 0.45
TITLE_GLOW_PULSE_S = 4.0
ORNAMENT_Y = 142
ORNAMENT_HALF_W = 150
ORNAMENT_COLOR = COLORS["focus"]


def wrap_text(font, text, max_w):
    """Brýtur texta í línur sem eru mest max_w px (orð sem er lengra fær eigin línu)."""
    lines = []
    line = ""
    for word in text.split():
        test = f"{line} {word}" if line else word
        if line and font.size(test)[0] > max_w:
            lines.append(line)
            line = word
        else:
            line = test
    if line:
        lines.append(line)
    return lines


def card_xs(n):
    """x efri vinstri horna n spjalda (1–4)."""
    k = max(1, min(MAX_CARDS, n))
    xs = L["card_x"].get(k) or CARD_X_FALLBACK.get(k) or L["card_x"][3]
    return tuple(xs)[:n]


def rarity_name(rarity):
    """Heiti sjaldgæfninnar á spjaldi; bandrún: strings.BANDRUNE["rarity"] (V23)."""
    band = getattr(strings, "BANDRUNE", {}).get("rarity", rarity)
    return strings.RARITY_NAMES.get(rarity, band)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def _rgb(color):
    c = pygame.Color(color)
    return (c.r, c.g, c.b)


def _hash01(*values):
    """Endurtakanlegt „slembi“ í [0, 1) úr heiltölum (engin slembiröð leiksins)."""
    h = 2166136261
    for v in values:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return (h % 100003) / 100003.0


def glyph_frame_local():
    """Rammi táknsins í hnitum spjaldsins."""
    w, _ = L["card_size"]
    gw, gh = L["glyph"]["size"]
    return pygame.Rect(w // 2 - gw // 2, L["glyph"]["y"] - L["card_y"], gw, gh)


def card_text_lines(assets, rune_id):
    """[(texti, (x, y) í spjaldinu, stærð, litur)] fyrir allan texta spjaldsins."""
    w, _ = L["card_size"]
    y0 = L["card_y"]
    cx = w // 2
    info = strings.RUNES[rune_id]
    rarity = RUNES[rune_id]["rarity"]
    out = [(info["name"], (cx, L["name"]["y"] - y0), L["name"]["size"], UI["text"]),
           (strings.RUNE_CHOICE["meaning"].format(meaning=info["meaning"]),
            (cx, L["meaning"]["y"] - y0), L["meaning"]["size"], UI["text_dim"])]
    e = L["effect"]
    font = assets.font(e["size"])
    for n, line in enumerate(wrap_text(font, info["effect"], e["wrap"])):
        out.append((line, (cx, e["y"] - y0 + n * e["line_h"]), e["size"], UI["text"]))
    out.append((rarity_name(rarity), (cx, L["rarity"]["y"] - y0),
                L["rarity"]["size"], RARITY_COLORS[rarity]))
    return out


# ── Kyrrstæðar myndir (cache yfir alla skjái) ─────
_CARD_CACHE = {}
_SHARED = {}
CARD_CACHE_MAX = 8          # minni (bylgja 8): mest 8 spjöld (0,43 MB hvert); boðin eru 1–4


def clear_cache():
    """Minni (bylgja 8): spjöld og sameiginlegar myndir losaðar þegar skjárinn hættir;
    næsta teikning smíðar þær aftur eins og í fyrsta sinn (sömu bæti)."""
    _CARD_CACHE.clear()
    _SHARED.clear()


def _text(surf, assets, text, pos, size, color):
    img = assets.font(size).render(text, True, pygame.Color(color))
    r = img.get_rect(center=pos)
    surf.blit(img, r)
    return r


def _cells(surf, color, x0, y0, cells):
    for col, row in cells:
        surf.fill(color, (x0 + col * PX, y0 + row * PX, PX, PX))


def _diamond(surf, color, center):
    x, y = center
    _cells(surf, color, x - 3, y - 3, GEM_CELLS)


def build_card(assets, rune_id):
    """Spjaldið án tákns (fylling, ljóskringur, ristur, rammi, skilrúm, fótur, texti)."""
    w, h = L["card_size"]
    rarity = RUNES[rune_id]["rarity"]
    rc = pygame.Color(RARITY_COLORS[rarity])
    card = pygame.Surface((w, h))
    top = mix(UI["panel_hi"], rc, CARD_FILL_TOP_MIX)
    bottom = pygame.Color(CARD_FILL_BOTTOM)
    for y in range(0, h, PX):
        card.fill(top.lerp(bottom, min(1.0, y / (h * 0.75))), (0, y, w, PX))
    fill_mid = top.lerp(bottom, 0.3)

    # Ljóskringur bak við táknið.
    frame = glyph_frame_local()
    halo = pygame.Surface((2 * HALO_RADIUS, 2 * HALO_RADIUS), pygame.SRCALPHA)
    halo.fill((rc.r, rc.g, rc.b, 0))
    for k in range(HALO_STEPS):
        t = 1.0 - k / HALO_STEPS
        a = int(HALO_MAX_ALPHA * (1.0 - t) ** 1.5 + 2)
        pygame.draw.circle(halo, (rc.r, rc.g, rc.b, min(255, a)),
                           (HALO_RADIUS, HALO_RADIUS), max(1, int(HALO_RADIUS * t)))
    card.blit(halo, halo.get_rect(center=frame.center))

    # Ristur: litlar rúnir í dálkum til hliðar við táknið.
    etch = mix(fill_mid, rc, RUNE_ETCH_MIX)
    ids = sorted(RUNES)
    start = ids.index(rune_id)
    ew, eh = 4 * RUNE_ETCH_UNIT, 6 * RUNE_ETCH_UNIT
    n = 0
    for cx in RUNE_ETCH_COLS:
        for cy in RUNE_ETCH_ROWS:
            n += 1
            rid = ids[(start + 5 * n) % len(ids)]
            draw_glyph(card, rid, pygame.Rect(cx - ew // 2, cy - eh // 2, ew, eh), etch, 1,
                       unit=RUNE_ETCH_UNIT)

    # Fótur: dekkri flötur með línu efst.
    rect = card.get_rect()
    inner = rect.inflate(-2 * CARD_INNER_INSET, -2 * CARD_INNER_INSET)
    frame_inner = mix(rc, fill_mid, CARD_FRAME_INNER_MIX)
    foot = pygame.Rect(inner.x, FOOTER_TOP, inner.w, inner.bottom - FOOTER_TOP)
    card.fill(mix(bottom, COLORS["bg"], FOOTER_MIX), foot)
    card.fill(frame_inner, (foot.x, foot.y, foot.w, PX))

    # Skilrúm milli merkingar og áhrifa.
    div = mix(rc, fill_mid, DIVIDER_MIX)
    cx = w // 2
    card.fill(div, (cx - DIVIDER_HALF_W, DIVIDER_Y, 2 * DIVIDER_HALF_W, PX))
    _diamond(card, rc, (cx, DIVIDER_Y + PX // 2))

    # Rammi: ytri í lit rarity, innri blandaður, hnútar í hornum, tígull efst og neðst.
    pygame.draw.rect(card, rc, rect, PX)
    pygame.draw.rect(card, frame_inner, inner, PX)
    core = rc.lerp(pygame.Color(PALETTE["W"]), KNOT_CORE_MIX)
    for sx in (0, 1):
        for sy in (0, 1):
            for col, row in KNOT_CELLS + ((KNOT_CENTER, KNOT_CENTER),):
                x = col * PX if not sx else w - (col + 1) * PX
                y = row * PX if not sy else h - (row + 1) * PX
                color = core if (col, row) == (KNOT_CENTER, KNOT_CENTER) else rc
                card.fill(color, (x, y, PX, PX))
    for y in (PX // 2, h - PX // 2 - 1):
        _cells(card, rc, cx - 5, y - 5, BIG_GEM)
        card.fill(core, (cx - 1, y - 1, PX, PX))

    # Texti.
    for text, pos, size, color in card_text_lines(assets, rune_id):
        r = _text(card, assets, text, pos, size, color)
        if text == rarity_name(rarity):
            for x in (r.left - RARITY_DIAMOND_GAP, r.right + RARITY_DIAMOND_GAP):
                _diamond(card, rc, (x, r.centery))
    return card


def card_surface(assets, rune_id):
    key = (id(assets), rune_id)
    img = _CARD_CACHE.get(key)
    if img is None:
        img = build_card(assets, rune_id)
        while len(_CARD_CACHE) >= CARD_CACHE_MAX:
            del _CARD_CACHE[next(iter(_CARD_CACHE))]       # elsta fyrst
        _CARD_CACHE[key] = img
    return img


def _glyph_args(rune_id):
    g = L["glyph"]
    color = RARITY_COLORS[RUNES[rune_id]["rarity"]]
    return tuple(g["size"]), color, g["unit"]


def glyph_sharp(rune_id):
    size, color, unit = _glyph_args(rune_id)
    return glyph_image(rune_id, size, color, GLYPH_BOLD_W, unit, GLYPH_CORE_MIX, GLYPH_CORE_W)


def glyph_bloom(rune_id):
    size, color, unit = _glyph_args(rune_id)
    return glyph_glow(rune_id, size, color, GLYPH_BOLD_W, unit, GLOW_SPREAD, GLOW_STRENGTH)


def _outer_glow(rarity):
    key = ("outer", rarity)
    img = _SHARED.get(key)
    if img is None:
        w, h = L["card_size"]
        pad = sum(t for t, _ in OUTER_GLOW)
        img = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
        c = pygame.Color(RARITY_COLORS[rarity])
        img.fill((c.r, c.g, c.b, 0))
        r = pygame.Rect(pad, pad, w, h)
        for thick, alpha in OUTER_GLOW:
            r = r.inflate(2 * thick, 2 * thick)
            pygame.draw.rect(img, (c.r, c.g, c.b, alpha), r, thick)
        _SHARED[key] = img
    return img


def _shade():
    img = _SHARED.get("shade")
    if img is None:
        w, h = L["card_size"]
        img = pygame.Surface((w - 2 * PX, h - 2 * PX))     # ytri ramminn heldur lit sínum
        img.fill((0, 0, 0))
        _SHARED["shade"] = img
    return img


def _glare():
    img = _SHARED.get("glare")
    if img is None:
        _, h = L["card_size"]
        span = int(h * GLARE_SLANT)
        img = pygame.Surface((GLARE_W + span, h), pygame.SRCALPHA)
        img.fill((255, 255, 255, 0))
        for y in range(h):
            x0 = int((h - y) * GLARE_SLANT)
            for x in range(GLARE_W):
                t = 1.0 - abs(x - GLARE_W / 2) / (GLARE_W / 2)
                img.set_at((x0 + x, y), (255, 255, 255, int(GLARE_ALPHA * t * t)))
        _SHARED["glare"] = img
    return img


def _rays(phase):
    """Gullnir geislar (tvær myndir með hliðruðum geislum sem víxlast)."""
    key = ("rays", phase)
    img = _SHARED.get(key)
    if img is None:
        size = 2 * RAY_RADIUS
        c = pygame.Color(RAY_COLOR)
        rays = pygame.Surface((size, size), pygame.SRCALPHA)
        rays.fill((c.r, c.g, c.b, 0))
        step = 360.0 / RAY_COUNT
        for k in range(RAY_COUNT):
            a = math.radians(k * step + phase * step / 2)
            d = math.radians(RAY_HALF_DEG * (0.7 + 0.6 * _hash01(k, phase)))
            pts = [(RAY_RADIUS, RAY_RADIUS),
                   (RAY_RADIUS + RAY_RADIUS * math.cos(a - d),
                    RAY_RADIUS + RAY_RADIUS * math.sin(a - d)),
                   (RAY_RADIUS + RAY_RADIUS * math.cos(a + d),
                    RAY_RADIUS + RAY_RADIUS * math.sin(a + d))]
            pygame.draw.polygon(rays, (c.r, c.g, c.b, 255), pts)
        mask = pygame.Surface((size, size), pygame.SRCALPHA)
        mask.fill((255, 255, 255, 0))
        steps = 48
        for k in range(steps):
            t = 1.0 - k / steps                    # r / RAY_RADIUS, utan frá og inn
            if t > RAY_PEAK:
                f = (1.0 - t) / (1.0 - RAY_PEAK)
            else:
                f = max(0.0, (t - RAY_INNER) / (RAY_PEAK - RAY_INNER))
            a = int(RAY_ALPHA * f ** 0.8)
            pygame.draw.circle(mask, (255, 255, 255, a), (RAY_RADIUS, RAY_RADIUS),
                               max(1, int(RAY_RADIUS * t)))
        rays.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
        img = rays
        _SHARED[key] = img
    return img


class RuneChoiceState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.run = None
        self.offer = []
        self.can_skip = True
        self.on_done = None
        self.source = "rune_stone"          # ── V20 ── "boss": varnartími
        self.focus = 0
        self.age_ms = 0.0
        self.done = False
        self._mouse = None
        self._dim = None
        self._focus_k = []
        self._chrome = None
        self._title = None
        self._flip_bufs = {}                # minni (bylgja 8): innkoma, biðminni á spjald
        self._scale_buf = None              # V50: biðminni skölunar í innkomu
        self._scale_views = {}              # V50: (breidd, hæð) -> undirmynd biðminnisins

    # ── Líftími ───────────────────────────────────
    def enter(self, run=None, offer=(), can_skip=True, on_done=None, source="rune_stone",
              **kwargs):
        self.run = run
        self.offer = list(offer)[:len(PICK_ACTIONS)]
        self.can_skip = bool(can_skip)
        self.on_done = on_done
        self.source = source                # ── V20 ──
        self.focus = 0
        self.age_ms = 0.0
        self.done = False
        lit = 0.0 if self.guarded() else 1.0
        self._focus_k = [lit if i == 0 else 0.0 for i in range(len(self.offer))]
        self._chrome = None
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None

    def exit(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)
        self._flip_bufs = {}
        self._scale_buf = None              # V50
        self._scale_views = {}
        clear_cache()                       # minni (bylgja 8)

    # ── Rammar ────────────────────────────────────
    def card_rects(self):
        w, h = L["card_size"]
        return [pygame.Rect(x, L["card_y"], w, h) for x in card_xs(len(self.offer))]

    def card_progress(self, i):
        """0 → 1: hversu langt spjald i er komið (byrjar i × card_stagger_ms)."""
        t = (self.age_ms - i * UI["card_stagger_ms"]) / CARD_SLIDE_MS
        return max(0.0, min(1.0, t))

    def focus_amount(self, i):
        """0 → 1: hve mikið spjald i er í fókus (lyfting, bjarmi, dofnun)."""
        if 0 <= i < len(self._focus_k):
            return self._focus_k[i]
        return 1.0 if i == self.focus else 0.0

    def card_draw_rect(self, i):
        """Þar sem spjald i er teiknað núna (innkoma og lyfting í fókus)."""
        rect = self.card_rects()[i]
        p = ease_out(self.card_progress(i))
        dy = round(CARD_SLIDE_PX * (1.0 - p)) - round(FOCUS_LIFT_PX * self.focus_amount(i))
        return rect.move(0, dy)

    # ── Aðgerðir ──────────────────────────────────
    def choose(self, index):
        if self.done or not (0 <= index < len(self.offer)):
            return
        rune_id = self.offer[index]
        self.done = True
        play_ui(self.game, UI_SELECT)
        if self.run is not None:
            self.run.take_rune(rune_id)
        self.game.stack.pop()
        if self.on_done is not None:
            self.on_done(rune_id)

    def skip(self):
        if self.done or not self.can_skip:
            return
        self.done = True
        play_ui(self.game, UI_BACK)
        self.game.stack.pop()
        if self.on_done is not None:
            self.on_done(None)

    # ── Inntak og uppfærsla ───────────────────────
    def guarded(self):
        """── V20 ── True meðan Bil og vinstri smellur gera ekkert (rúnaval eftir Boss,
        fyrstu rune_guard_ms); fókusinn kviknar ekki fyrr."""
        if getattr(self, "source", None) != "boss":
            return False
        return self.age_ms < float(config.ENDSCREEN["rune_guard_ms"])

    def handle_input(self, inp):
        if self.done:
            return
        if self.guarded():
            from .game_over import GuardedInput
            inp = GuardedInput(inp)
        n = len(self.offer)
        for i, action in enumerate(PICK_ACTIONS[:n]):
            if inp.pressed(action):
                self.choose(i)
                return
        if inp.pressed("pause"):
            self.skip()
            return
        before = self.focus
        if inp.pressed("move_left") and n:
            self.focus = max(0, self.focus - 1)
        if inp.pressed("move_right") and n:
            self.focus = min(n - 1, self.focus + 1)
        mouse = tuple(inp.mouse_pos)
        rects = self.card_rects()
        if self._mouse is not None and mouse != self._mouse:
            for i, r in enumerate(rects):
                if r.collidepoint(mouse):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(self.game, UI_MOVE)
        if inp.pressed("primary"):
            for i, r in enumerate(rects):
                if r.collidepoint(mouse):
                    self.choose(i)
                    return
        if inp.pressed("confirm") and n:
            self.choose(self.focus)

    def update(self, dt):
        self.age_ms += dt * MS_PER_S
        step = dt * MS_PER_S / FOCUS_MS
        if len(self._focus_k) != len(self.offer):
            self._focus_k = [1.0 if i == self.focus else 0.0 for i in range(len(self.offer))]
        guarded = self.guarded()            # ── V20 ── fókusinn kviknar eftir varnartímann
        for i, k in enumerate(self._focus_k):
            target = 1.0 if i == self.focus and not guarded else 0.0
            if k < target:
                self._focus_k[i] = min(target, k + step)
            elif k > target:
                self._focus_k[i] = max(target, k - step)
        if self.game is not None:
            self.game.events.flush()

    # ── Teikning ──────────────────────────────────
    def hint_text(self):
        C = strings.RUNE_CHOICE
        picks = " ".join(C["pick"].format(n=i + 1) for i in range(len(self.offer)))
        text = picks + C["pick_suffix"]
        if self.can_skip:
            text += C["skip"]
        return text

    def _build_chrome(self):
        """Dimma, skraut undir titli og ábending: ein mynd, teiknuð einu sinni."""
        assets = self.game.assets
        chrome = pygame.Surface(WINDOW, pygame.SRCALPHA)
        chrome.fill((0, 0, 0, layout.DIM_ALPHA))
        oc = pygame.Color(ORNAMENT_COLOR)
        y = ORNAMENT_Y
        cx = WINDOW[0] // 2
        for x in range(cx - ORNAMENT_HALF_W, cx + ORNAMENT_HALF_W, PX):
            d = abs(x - cx) / ORNAMENT_HALF_W
            a = int(220 * (1.0 - d) ** 0.7)
            if abs(x - cx) > 10:
                chrome.fill((oc.r, oc.g, oc.b, a), (x, y, PX, PX))
        _diamond(chrome, oc, (cx, y + 1))
        h = L["hint"]
        img = assets.font(h["size"]).render(self.hint_text(), True, pygame.Color(UI["text_dim"]))
        chrome.blit(img, img.get_rect(center=h["pos"]))
        self._chrome = chrome
        t = L["title"]
        glow, text = glow_text(assets, strings.RUNE_CHOICE["title"], t["size"], UI["text"],
                               TITLE_GLOW_COLOR, spread=TITLE_GLOW_SPREAD, strength=1)
        self._title = (glow, text, text.get_rect(center=t["pos"]))

    def _pulse(self, period_s, phase=0.0):
        return math.sin(2 * math.pi * (self.age_ms / MS_PER_S / period_s + phase))

    def draw(self, surf, alpha):
        if self._chrome is None:
            self._build_chrome()
        surf.blit(self._chrome, (0, 0))
        glow, text, tr = self._title
        k = TITLE_GLOW_MIN + (1.0 - TITLE_GLOW_MIN) * (0.5 + 0.5 * self._pulse(TITLE_GLOW_PULSE_S))
        glow.set_alpha(int(255 * k))
        surf.blit(glow, tr)
        surf.blit(text, tr)

        n = len(self.offer)
        order = [i for i in range(n) if i != self.focus] + ([self.focus] if self.focus < n else [])
        for i in order:
            if self.card_progress(i) > 0 and RUNES[self.offer[i]]["rarity"] == "mighty":
                self._draw_rays(surf, i)
        for i in order:
            if self.card_progress(i) > 0:
                self._draw_card(surf, i)

    def _draw_rays(self, surf, i):
        p = ease_out(self.card_progress(i))
        center = self.card_draw_rect(i).center
        a = 0.5 + 0.5 * self._pulse(RAY_PULSE_S)
        for phase, k in ((0, a), (1, 1.0 - a)):
            img = _rays(phase)
            img.set_alpha(int(255 * p * (0.35 + 0.65 * k)))
            surf.blit(img, img.get_rect(center=center))

    def _draw_card(self, surf, i):
        rune_id = self.offer[i]
        rarity = RUNES[rune_id]["rarity"]
        assets = self.game.assets
        rect = self.card_draw_rect(i)
        p = self.card_progress(i)
        fk = self.focus_amount(i)
        body = card_surface(assets, rune_id)
        frame = glyph_frame_local()
        sharp = glyph_sharp(rune_id)
        if p < 1.0:
            self._draw_entering(surf, i, rect, p, body, sharp, frame)
            return
        # Bjarmi utan um spjald í fókus.
        if fk > 0:
            og = _outer_glow(rarity)
            og.set_alpha(int(255 * fk))
            pad = (og.get_width() - rect.w) // 2
            surf.blit(og, (rect.x - pad, rect.y - pad))
        surf.blit(body, rect)
        if fk < 1:
            shade = _shade()
            shade.set_alpha(int(UNFOCUS_DIM * (1.0 - fk)))
            surf.blit(shade, (rect.x + PX, rect.y + PX))
        # Tákn: bjarmi sem púlsar og skarpt tákn ofan á.
        bloom = glyph_bloom(rune_id)
        base = GLOW_BASE + (GLOW_FOCUS - GLOW_BASE) * fk
        k = 1.0 + GLOW_PULSE * self._pulse(GLOW_PULSE_S, i * 0.31)
        bloom.set_alpha(max(0, min(255, int(base * k))))
        gpad = glow_pad(GLOW_SPREAD)
        surf.blit(bloom, (rect.x + frame.x - gpad, rect.y + frame.y - gpad))
        surf.blit(sharp, (rect.x + frame.x, rect.y + frame.y))
        if fk > 0:
            self._draw_sparks(surf, i, rect, frame, rarity, fk)

    def _scaled_view(self, card, w, h):
        """Lokayfirferð (V50): biðminni fyrir `transform.scale(..., dest_surface)` í stað
        nýrrar myndar í hverjum ramma innkomunnar. Eitt biðminni (sama snið og spjaldið,
        afrit þess einu sinni) og undirmynd af breidd w ofan á það, geymd eftir breidd
        (mest SCALE_VIEWS_MAX; elsta fer fyrst). Skölunin skrifar hvern pixil
        undirmyndarinnar, svo myndin er bæti fyrir bæti sú sama. None: stærð passar ekki."""
        cw, ch = card.get_size()
        if w > cw or h > ch or w <= 0 or h <= 0:
            return None
        buf = self._scale_buf
        if buf is None or buf.get_size() != (cw, ch):
            buf = self._scale_buf = card.copy()
            self._scale_views = {}
        views = self._scale_views
        view = views.get((w, h))
        if view is None:
            if len(views) >= SCALE_VIEWS_MAX:
                views.pop(next(iter(views)))
            view = views[(w, h)] = buf.subsurface((0, 0, w, h))
        return view

    def _draw_entering(self, surf, i, rect, p, body, sharp, frame):
        """Innkoma: spjaldið snýst fram (breidd 0 → full), rennur upp og fær glampa."""
        flip = ease_out(min(1.0, p / FLIP_END))
        w = max(FLIP_MIN_W, int(round(rect.w * flip)))
        # Minni (bylgja 8): eitt biðminni á spjald (afrit af body einu sinni) í stað
        # body.copy() í hverjum ramma; fyllt aftur úr body svo myndin sé sú sama.
        card = self._flip_bufs.get(i)
        if card is None or card.get_size() != body.get_size():
            card = body.copy()
            self._flip_bufs[i] = card
        else:
            card.set_alpha(None)
            card.blit(body, (0, 0))
        card.blit(sharp, frame.topleft)
        g = (p - GLARE_START) / (1.0 - GLARE_START)
        if 0.0 < g < 1.0:
            glare = _glare()
            gx = int(-glare.get_width() + g * (rect.w + glare.get_width()))
            card.blit(glare, (gx, 0))
        if w != rect.w:
            img = self._scaled_view(card, w, rect.h)
            if img is None:
                img = pygame.transform.scale(card, (w, rect.h))
            else:
                pygame.transform.scale(card, (w, rect.h), img)
        else:
            img = card
        img.set_alpha(int(round(255 * min(1.0, p * 1.6))))
        surf.blit(img, (rect.centerx - w // 2, rect.y))

    def _draw_sparks(self, surf, i, rect, frame, rarity, fk):
        rc = pygame.Color(RARITY_COLORS[rarity])
        color = rc.lerp(pygame.Color(PALETTE["W"]), SPARK_MIX)
        t = self.age_ms / MS_PER_S
        cx = rect.x + frame.centerx
        top = rect.y + frame.y + frame.h // 3
        for s in range(SPARKS):
            life = SPARK_LIFE_S * (0.75 + 0.5 * _hash01(s, 7))
            local = t / life + _hash01(s, 3)
            cycle = int(local)
            u = local - cycle
            x0 = (_hash01(s, cycle, 11) - 0.5) * frame.w * 0.8
            x = cx + x0 + SPARK_SWAY * math.sin(2 * math.pi * (u * 1.5 + _hash01(s, 5)))
            y = top + (_hash01(s, cycle, 13) - 0.3) * frame.h * 0.5 - SPARK_RISE * u
            fade = (1.0 - u) * min(1.0, u * 6.0) * fk
            if fade <= 0.08:
                continue
            c = pygame.Color(COLORS["bg"]).lerp(color, min(1.0, fade + 0.2))
            size = SPARK_SIZE if fade > 0.4 else PX
            fill_clipped(surf, c, (int(x), int(y), size, size))
