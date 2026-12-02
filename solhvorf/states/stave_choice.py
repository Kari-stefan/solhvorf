"""StaveChoiceState: valskjár Rauðskinnublaðs (áfangi 2 · P20, galdrastafir).

Overlay sem frystir RunState (eins og rúnaval). `enter(run=, addon=, page=, offer=[id, ...])`.
Tvö (eða eitt) skinnblöð: ljósbrúnt bókfell með slitnum, sviðnum jöðrum og dökku bleki;
stórt tákn stafsins í rauðu bleki innan hrings, nafn, ein lína um uppruna og áhrifin.
Greinilega annar flokkur en steinspjöld rúnanna (dökk, með ramma í lit rarity).

Inntak: 1/2, A/D + Enter, mús (sveima og smella). Esc fer án vals (blaðið liggur
áfram). Valið gerist strax (`StavesAddon.choose`: stafurinn fæst einu sinni og blaðið
hverfur) og skjárinn lokast í sama skrefi. Skjárinn þolir `pop` hvenær sem er: ekkert
bíður þess að hann lokist og ekkert gerist við pop.

Kyrrstæð lög (dimma, titill, ábending, hvert blað) eru teiknuð einu sinni í cache;
hreyfing kemur úr uppsöfnuðum dt (age_ms), svo sama skrefafjöldi gefur sömu mynd.
"""

import math

import pygame

from ..config import COLORS, PALETTE, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.widgets import PX, UI_BACK, UI_MOVE, UI_SELECT, glow_text, mix, play_ui
from ..world import staves as st
from .base import GameState
from .rune_choice import ease_out, wrap_text
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

PICK_ACTIONS = ("pick_1", "pick_2")
MS_PER_S = 1000.0

# ── Útlit ─────────────────────────────────────────
PAGE_W, PAGE_H = 300, 404
PAGE_Y = 172
PAGE_XS = {1: (490,), 2: (330, 650)}
TITLE_POS = (640, 100)
TITLE_SIZE = 44
TITLE_GLOW = "#C8452E"
SUBTITLE_POS = (640, 140)
SUBTITLE_SIZE = 22
ORNAMENT_Y = 158
ORNAMENT_HALF_W = 140
HINT_POS = (640, 612)
HINT_SIZE = 18

# Bókfell
PARCH_LIGHT = (232, 213, 168)       # miðja blaðsins
PARCH_MID = (218, 192, 140)
PARCH_EDGE = (176, 136, 84)         # dekkra út við jaðrana
PARCH_BURN = (92, 56, 28)           # sviðin brún
EDGE_MAX = 4 * PX                   # slitnir jaðrar: mest svona djúpt skarð
EDGE_STEP = PX                      # jaðrarnir brotna í PX-skrefum
VIGNETTE_PX = 46                    # dökknar á þessu bili inn frá jaðri
STAINS = 7                          # blettir á blaðinu
STAIN_ALPHA = 14
FIBERS = 70                         # daufar trefjar
INK = (46, 28, 18)                  # dökkt blek (texti)
INK_DIM = (104, 74, 48)             # uppruni
INK_RED = (128, 28, 24)             # rautt blek (táknið, upphafsstafur)
RUBRIC = (150, 52, 40)              # daufur rauður spássíustrikur

GLYPH_BOX = 150                     # tákn stafsins: ferningur ...
GLYPH_Y = 26                        # ... efri brún í blaðinu
GLYPH_W = 6
GLYPH_SS = 2                        # táknið teiknað í 2× upplausn og smækkað (mjúkt blek)
GLYPH_CIRCLE_R = 86                 # þunnur hringur utan um táknið
GLYPH_CIRCLE_TICKS = 24
GLYPH_GLOW = "#FFB347"
GLOW_SPREAD = 8
GLOW_BASE = 40                      # alpha bjarmans án fókus ...
GLOW_FOCUS = 120                    # ... og í fókus
GLOW_PULSE = 0.25
GLOW_PULSE_S = 2.6

NAME_Y = 214
NAME_SIZE = 32
# v3 · V13: uppruninn í SMATT (pixel-letur) svo áhrifin (STORT) komist í þrjár línur
ORIGIN_Y = 240                      # efri miðja fyrstu línu uppruna
ORIGIN_SIZE = 18
ORIGIN_LINE_H = 20                  # línubil ≥ hæð letursins + 2
DIVIDER_Y = 282
DIVIDER_HALF_W = 70
EFFECT_Y = 302
EFFECT_SIZE = 22
EFFECT_LINE_H = 24
TEXT_WRAP = 246                     # textinn brotinn í þessa breidd
BADGE_Y = 376                       # miðja númerareits neðst
BADGE_R = 13
BADGE_SIZE = 20

# Hreyfing og fókus
STAGGER_MS = UI["card_stagger_ms"]
ENTER_MS = 240
ENTER_SLIDE_PX = 36
FOCUS_LIFT_PX = 8
FOCUS_MS = 120
UNFOCUS_SHADE = (196, 190, 182)     # blað sem er ekki í fókus dofnar aðeins (MULT)
OUTER_GLOW = ((2, 130), (2, 96), (2, 68), (2, 44), (2, 26), (2, 12))
OUTER_GLOW_COLOR = "#FFD166"
EMBERS = 8                          # neistar sem stíga frá tákni í fókus
EMBER_LIFE_S = 1.5
EMBER_RISE = 60
EMBER_COLOR = "#FF9A4A"


def page_xs(n):
    return PAGE_XS[max(1, min(2, n))][:n]


def _hash01(*values):
    h = 2166136261
    for v in values:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return (h % 100003) / 100003.0


def glyph_rect_local():
    return pygame.Rect(PAGE_W // 2 - GLYPH_BOX // 2, GLYPH_Y, GLYPH_BOX, GLYPH_BOX)


def page_text_lines(assets, stave_id):
    """[(texti, (x, y) miðja í blaðinu, stærð, litur)] fyrir allan texta blaðsins."""
    cx = PAGE_W // 2
    out = [(st.name(stave_id), (cx, NAME_Y), NAME_SIZE, INK)]
    font = assets.font(ORIGIN_SIZE)
    for n, line in enumerate(wrap_text(font, st.origin_text(stave_id), TEXT_WRAP)):
        out.append((line, (cx, ORIGIN_Y + n * ORIGIN_LINE_H), ORIGIN_SIZE, INK_DIM))
    font = assets.font(EFFECT_SIZE)
    for n, line in enumerate(wrap_text(font, st.effect_text(stave_id), TEXT_WRAP)):
        out.append((line, (cx, EFFECT_Y + n * EFFECT_LINE_H), EFFECT_SIZE, INK))
    return out


def page_inner_rect():
    """Svæðið sem allur texti verður að vera innan (inn fyrir slitnu jaðrana)."""
    pad = EDGE_MAX + 2 * PX
    return pygame.Rect(pad, pad, PAGE_W - 2 * pad, BADGE_Y - BADGE_R - pad)


# ── Bókfellið (cache) ─────────────────────────────
_PAGE_CACHE = {}
_SHARED = {}


def _edge_profile(n, seed, salt):
    """Dýpt skarðs (px, margfeldi af EDGE_STEP) á n stöðum meðfram einni brún."""
    out = []
    depth = 0
    for i in range(n):
        r = _hash01(seed, salt, i // 3)
        if r < 0.18:
            depth = min(EDGE_MAX, depth + EDGE_STEP)
        elif r < 0.45:
            depth = max(0, depth - EDGE_STEP)
        out.append(depth)
    return out


def parchment_mask(seed):
    """Lögun blaðsins: rétthyrningur með slitnum jöðrum og einu rifnu horni (bool-grid
    í PX-reitum, True = blað)."""
    cols, rows = PAGE_W // PX, PAGE_H // PX
    top = _edge_profile(cols, seed, 1)
    bottom = _edge_profile(cols, seed, 2)
    left = _edge_profile(rows, seed, 3)
    right = _edge_profile(rows, seed, 4)
    corner = 6 + int(_hash01(seed, 5) * 6)          # rifið horn (reitir)
    which = int(_hash01(seed, 6) * 4)
    grid = []
    for r in range(rows):
        row = []
        for c in range(cols):
            inside = (r * PX >= top[c] and (rows - 1 - r) * PX >= bottom[c]
                      and c * PX >= left[r] and (cols - 1 - c) * PX >= right[r])
            cc = c if which in (0, 2) else cols - 1 - c
            rr = r if which in (0, 1) else rows - 1 - r
            if cc + rr < corner:
                inside = False
            row.append(inside)
        grid.append(row)
    return grid


def _dist_to_edge(grid):
    """Fjarlægð (í reitum) hvers reits í næsta reit utan blaðsins (mest 32)."""
    rows, cols = len(grid), len(grid[0])
    INF = 32
    d = [[0 if not grid[r][c] else INF for c in range(cols)] for r in range(rows)]
    for r in range(rows):
        for c in range(cols):
            if not grid[r][c]:
                continue
            if r == 0 or c == 0 or r == rows - 1 or c == cols - 1:
                d[r][c] = 1
            else:
                d[r][c] = min(d[r][c], d[r - 1][c] + 1, d[r][c - 1] + 1)
    for r in range(rows - 1, -1, -1):
        for c in range(cols - 1, -1, -1):
            if not grid[r][c]:
                continue
            if r < rows - 1:
                d[r][c] = min(d[r][c], d[r + 1][c] + 1)
            if c < cols - 1:
                d[r][c] = min(d[r][c], d[r][c + 1] + 1)
    return d


def _lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def build_page(assets, stave_id):
    """Skinnblaðið án tákns (bókfell, blettir, hringur, texti, skraut, númerareitur ekki)."""
    seed = st.STAVE_IDS.index(stave_id) + 11
    page = pygame.Surface((PAGE_W, PAGE_H), pygame.SRCALPHA)
    page.fill((0, 0, 0, 0))
    grid = parchment_mask(seed)
    dist = _dist_to_edge(grid)
    vign = VIGNETTE_PX / PX
    for r, row in enumerate(grid):
        for c, inside in enumerate(row):
            if not inside:
                continue
            d = dist[r][c]
            x, y = c * PX, r * PX
            # Miðja ljós, dökknar út á við; ysti reitur sviðinn.
            cy = abs(y - PAGE_H * 0.42) / (PAGE_H * 0.6)
            base = _lerp(PARCH_LIGHT, PARCH_MID, cy)
            if d <= 1:
                col = _lerp(PARCH_BURN, PARCH_EDGE, 0.25 * _hash01(seed, r, c))
            elif d <= 2:
                col = _lerp(PARCH_EDGE, PARCH_BURN, 0.35)
            else:
                col = _lerp(PARCH_EDGE, base, ((d - 2) / vign) ** 0.7)
            n = (_hash01(seed, r * 7, c * 13) - 0.5) * 10       # áferð
            col = tuple(max(0, min(255, int(ch + n))) for ch in col)
            page.fill((*col, 255), (x, y, PX, PX))
    # Blettir og trefjar.
    stains = pygame.Surface((PAGE_W, PAGE_H), pygame.SRCALPHA)
    stains.fill((0, 0, 0, 0))
    for i in range(STAINS):
        sx = int(30 + _hash01(seed, i, 21) * (PAGE_W - 60))
        sy = int(30 + _hash01(seed, i, 22) * (PAGE_H - 60))
        rad = int(10 + _hash01(seed, i, 23) * 26)
        for b in range(3):                              # óregluleg: þrír hnoðrar saman
            bx = sx + int((_hash01(seed, i, b, 24) - 0.5) * rad)
            by = sy + int((_hash01(seed, i, b, 25) - 0.5) * rad * 0.7)
            br = max(4, int(rad * (0.5 + 0.4 * _hash01(seed, i, b, 26))))
            for k in range(br, 0, -2):                  # mjúkur, enginn harður kantur
                a = int(STAIN_ALPHA * (1.0 - k / br) ** 0.8 / 3) + 1
                pygame.draw.circle(stains, (*PARCH_BURN, a), (bx, by), k)
    for i in range(FIBERS):
        fx = int(_hash01(seed, i, 31) * PAGE_W)
        fy = int(_hash01(seed, i, 32) * PAGE_H)
        ln = int(3 + _hash01(seed, i, 33) * 9)
        stains.fill((*PARCH_EDGE, 40), (fx - fx % PX, fy - fy % PX, ln * PX // 2, PX // 2))
    mask_layer = page.copy()
    mask_layer.fill((255, 255, 255, 255), special_flags=pygame.BLEND_RGBA_MAX)
    stains.blit(mask_layer, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    page.blit(stains, (0, 0))
    # Daufur rauður spássíustrikur (rubric) vinstra megin og efst.
    rub = (*RUBRIC, 70)
    inner = page_inner_rect()
    line = pygame.Surface((PX // 2 or 1, PAGE_H - 2 * inner.y), pygame.SRCALPHA)
    line.fill(rub)
    page.blit(line, (inner.x + 2, inner.y))
    # Hringur utan um táknið, með strikum (eins og galdrastafir eru dregnir).
    g = glyph_rect_local()
    ring = pygame.Surface((PAGE_W, PAGE_H), pygame.SRCALPHA)
    ring.fill((0, 0, 0, 0))
    pygame.draw.circle(ring, (*INK_RED, 70), g.center, GLYPH_CIRCLE_R, 2)
    pygame.draw.circle(ring, (*INK_RED, 40), g.center, GLYPH_CIRCLE_R - 6, 1)
    for k in range(GLYPH_CIRCLE_TICKS):
        a = 2 * math.pi * k / GLYPH_CIRCLE_TICKS
        r0, r1 = GLYPH_CIRCLE_R - 6, GLYPH_CIRCLE_R
        p0 = (g.centerx + r0 * math.cos(a), g.centery + r0 * math.sin(a))
        p1 = (g.centerx + r1 * math.cos(a), g.centery + r1 * math.sin(a))
        pygame.draw.line(ring, (*INK_RED, 60), p0, p1, 1)
    page.blit(ring, (0, 0))
    # Texti.
    for text, pos, size, color in page_text_lines(assets, stave_id):
        img = assets.font(size).render(text, True, color)
        r = img.get_rect(center=pos)
        page.blit(img, (r.x & ~1, r.y & ~1))         # V13: á 2 px neti
    # Skraut milli uppruna og áhrifa: lína með tígli.
    cx = PAGE_W // 2
    for x in range(cx - DIVIDER_HALF_W, cx + DIVIDER_HALF_W, PX):
        a = int(170 * (1.0 - abs(x - cx) / DIVIDER_HALF_W) ** 0.6)
        if abs(x - cx) > 8:
            page.fill((*INK_RED, a), (x, DIVIDER_Y, PX, PX // 2 or 1))
    for dx, dy in ((0, -4), (-2, -2), (0, -2), (2, -2), (-4, 0), (-2, 0), (0, 0), (2, 0),
                   (4, 0), (-2, 2), (0, 2), (2, 2), (0, 4)):
        page.fill((*INK_RED, 220), (cx + dx - 1, DIVIDER_Y + dy - 1, PX, PX))
    return page


def page_surface(assets, stave_id, dim=False):
    key = (id(assets), stave_id, dim)
    img = _PAGE_CACHE.get(key)
    if img is None:
        if dim:
            img = page_surface(assets, stave_id).copy()
            img.fill((*UNFOCUS_SHADE, 255), special_flags=pygame.BLEND_RGBA_MULT)
        else:
            img = build_page(assets, stave_id)
            glyph = stave_glyph_ink(stave_id)
            img.blit(glyph, glyph_rect_local())
        _PAGE_CACHE[key] = img
    return img


def stave_glyph_ink(stave_id):
    from ..addons.staves import stave_glyph_image
    return stave_glyph_image(stave_id, (GLYPH_BOX, GLYPH_BOX), INK_RED, GLYPH_W * GLYPH_SS, 0.22,
                             2 * GLYPH_SS, ss=GLYPH_SS)


def stave_glyph_bloom(stave_id):
    from ..addons.staves import stave_glyph_glow
    return stave_glyph_glow(stave_id, (GLYPH_BOX, GLYPH_BOX), GLYPH_GLOW, GLYPH_W,
                            GLOW_SPREAD, 2)


def _badge(assets, n, focused):
    key = ("badge", id(assets), n, focused)
    img = _SHARED.get(key)
    if img is None:
        s = 2 * BADGE_R + 2
        img = pygame.Surface((s, s), pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        ring = INK_RED if focused else INK_DIM
        pygame.draw.circle(img, (*PARCH_LIGHT, 255), (s // 2, s // 2), BADGE_R)
        pygame.draw.circle(img, (*ring, 255), (s // 2, s // 2), BADGE_R, 2)
        t = assets.font(BADGE_SIZE).render(str(n), True, ring)
        img.blit(t, t.get_rect(center=(s // 2, s // 2 + 1)))
        _SHARED[key] = img
    return img


def _outer_glow():
    img = _SHARED.get("outer")
    if img is None:
        pad = sum(t for t, _ in OUTER_GLOW)
        img = pygame.Surface((PAGE_W + 2 * pad, PAGE_H + 2 * pad), pygame.SRCALPHA)
        c = pygame.Color(OUTER_GLOW_COLOR)
        img.fill((c.r, c.g, c.b, 0))
        r = pygame.Rect(pad, pad, PAGE_W, PAGE_H).inflate(-2 * PX, -2 * PX)
        for thick, alpha in OUTER_GLOW:
            r = r.inflate(2 * thick, 2 * thick)
            pygame.draw.rect(img, (c.r, c.g, c.b, alpha), r, thick, border_radius=4)
        _SHARED["outer"] = img
    return img


class StaveChoiceState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.run = None
        self.addon = None
        self.page = None
        self.offer = []
        self.focus = 0
        self.age_ms = 0.0
        self.done = False
        self.taken = None
        self._mouse = None
        self._focus_k = []
        self._chrome = None
        self._title = None

    # ── Líftími ───────────────────────────────────
    def enter(self, run=None, addon=None, page=None, offer=(), **kwargs):
        self.run = run
        self.addon = addon
        self.page = page
        self.offer = list(offer)[:len(PICK_ACTIONS)]
        self.focus = 0
        self.age_ms = 0.0
        self.done = False
        self.taken = None
        self._focus_k = [1.0 if i == 0 else 0.0 for i in range(len(self.offer))]
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        if addon is not None:
            addon.open_state = self

    def exit(self):
        self.done = True
        if self.addon is not None and self.addon.open_state is self:
            self.addon.open_state = None
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    # ── Rammar ────────────────────────────────────
    def page_rects(self):
        return [pygame.Rect(x, PAGE_Y, PAGE_W, PAGE_H) for x in page_xs(len(self.offer))]

    def progress(self, i):
        return max(0.0, min(1.0, (self.age_ms - i * STAGGER_MS) / ENTER_MS))

    def focus_amount(self, i):
        if 0 <= i < len(self._focus_k):
            return self._focus_k[i]
        return 1.0 if i == self.focus else 0.0

    def page_draw_rect(self, i):
        rect = self.page_rects()[i]
        p = ease_out(self.progress(i))
        dy = round(ENTER_SLIDE_PX * (1.0 - p)) - round(FOCUS_LIFT_PX * self.focus_amount(i))
        return rect.move(0, dy)

    # ── Aðgerðir ──────────────────────────────────
    def _close(self):
        if self.game is not None and self.game.stack.top is self:
            self.game.stack.pop()

    def choose(self, index):
        if self.done or not (0 <= index < len(self.offer)):
            return False
        stave_id = self.offer[index]
        self.done = True
        play_ui(self.game, UI_SELECT)
        ok = self.addon is not None and self.addon.choose(self.page, stave_id)
        if ok:
            self.taken = stave_id
        self._close()
        return ok

    def skip(self):
        if self.done:
            return
        self.done = True
        play_ui(self.game, UI_BACK)
        self._close()

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        if self.done:
            return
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
        rects = self.page_rects()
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
        for i, k in enumerate(self._focus_k):
            target = 1.0 if i == self.focus else 0.0
            if k < target:
                self._focus_k[i] = min(target, k + step)
            elif k > target:
                self._focus_k[i] = max(target, k - step)
        if self.addon is not None:
            self.addon.t += dt          # blaðið í heiminum (bak við) bærist áfram
        if self.game is not None:
            self.game.events.flush()

    # ── Teikning ──────────────────────────────────
    def hint_text(self):
        ui = st.STAVE_TEXT["ui"]
        picks = " ".join(ui["pick"].format(n=i + 1) for i in range(len(self.offer)))
        return picks + ui["pick_suffix"] + ui["skip"]

    def _build_chrome(self):
        assets = self.game.assets
        chrome = pygame.Surface(WINDOW, pygame.SRCALPHA)
        chrome.fill((0, 0, 0, layout.DIM_ALPHA))
        # Skraut undir undirtitli: rauð lína sem dofnar út, tígull í miðju.
        oc = pygame.Color(TITLE_GLOW)
        cx = WINDOW[0] // 2
        for x in range(cx - ORNAMENT_HALF_W, cx + ORNAMENT_HALF_W, PX):
            d = abs(x - cx) / ORNAMENT_HALF_W
            if abs(x - cx) > 10:
                chrome.fill((oc.r, oc.g, oc.b, int(210 * (1.0 - d) ** 0.7)),
                            (x, ORNAMENT_Y, PX, PX))
        gold = pygame.Color(COLORS["focus"])
        for dx, dy in ((0, -2), (-2, 0), (0, 0), (2, 0), (0, 2)):
            chrome.fill(gold, (cx + dx - 1, ORNAMENT_Y + dy, PX, PX))
        sub = assets.font(SUBTITLE_SIZE).render(st.STAVE_TEXT["ui"]["subtitle"], True,
                                                pygame.Color(mix(UI["text_dim"], UI["text"], 0.4)))
        chrome.blit(sub, sub.get_rect(center=SUBTITLE_POS))
        hint = assets.font(HINT_SIZE).render(self.hint_text(), True, pygame.Color(UI["text_dim"]))
        chrome.blit(hint, hint.get_rect(center=HINT_POS))
        self._chrome = chrome
        glow, text = glow_text(assets, st.STAVE_TEXT["ui"]["title"], TITLE_SIZE,
                               PALETTE["Y"], TITLE_GLOW, spread=14, strength=2)
        self._title = (glow, text, text.get_rect(center=TITLE_POS))

    def _pulse(self, period_s, phase=0.0):
        return math.sin(2 * math.pi * (self.age_ms / MS_PER_S / period_s + phase))

    def draw(self, surf, alpha):
        if self._chrome is None:
            self._build_chrome()
        surf.blit(self._chrome, (0, 0))
        glow, text, tr = self._title
        glow.set_alpha(int(255 * (0.5 + 0.5 * (0.5 + 0.5 * self._pulse(4.0)))))
        surf.blit(glow, tr)
        surf.blit(text, tr)
        n = len(self.offer)
        order = [i for i in range(n) if i != self.focus] + ([self.focus] if self.focus < n else [])
        for i in order:
            if self.progress(i) > 0:
                self._draw_page(surf, i)

    def _draw_page(self, surf, i):
        sid = self.offer[i]
        assets = self.game.assets
        rect = self.page_draw_rect(i)
        p = self.progress(i)
        fk = self.focus_amount(i)
        if p < 1.0:
            img = page_surface(assets, sid, dim=fk < 0.5)
            img.set_alpha(int(255 * min(1.0, p * 1.5)))
            surf.blit(img, rect)
            img.set_alpha(None)
            return
        if fk > 0:
            og = _outer_glow()
            og.set_alpha(int(255 * fk))
            pad = (og.get_width() - PAGE_W) // 2
            surf.blit(og, (rect.x - pad, rect.y - pad))
            og.set_alpha(None)
        surf.blit(page_surface(assets, sid, dim=fk < 0.5), rect)
        g = glyph_rect_local().move(rect.topleft)
        bloom = stave_glyph_bloom(sid)
        base = GLOW_BASE + (GLOW_FOCUS - GLOW_BASE) * fk
        k = 1.0 + GLOW_PULSE * self._pulse(GLOW_PULSE_S, i * 0.37)
        bloom.set_alpha(max(0, min(255, int(base * k))))
        gp = (bloom.get_width() - GLYPH_BOX) // 2
        surf.blit(bloom, (g.x - gp, g.y - gp))
        bloom.set_alpha(None)
        surf.blit(stave_glyph_ink(sid), g)
        badge = _badge(assets, i + 1, fk >= 0.5)
        surf.blit(badge, badge.get_rect(center=(rect.centerx, rect.y + BADGE_Y)))
        if fk > 0:
            self._draw_embers(surf, i, g, fk)

    def _draw_embers(self, surf, i, g, fk):
        color = pygame.Color(EMBER_COLOR)
        t = self.age_ms / MS_PER_S
        for s in range(EMBERS):
            life = EMBER_LIFE_S * (0.75 + 0.5 * _hash01(s, 7, i))
            local = t / life + _hash01(s, 3, i)
            cycle = int(local)
            u = local - cycle
            x = g.x + g.w * (0.15 + 0.7 * _hash01(s, cycle, 11)) + 5 * math.sin(6.0 * u + s)
            y = g.y + g.h * (0.35 + 0.4 * _hash01(s, cycle, 13)) - EMBER_RISE * u
            fade = (1.0 - u) * min(1.0, u * 6.0) * fk
            if fade <= 0.1:
                continue
            c = pygame.Color(PARCH_LIGHT).lerp(color, min(1.0, fade + 0.2))
            size = 2 * PX if fade > 0.45 else PX
            fill_clipped(surf, c, (int(x), int(y), size, size))
