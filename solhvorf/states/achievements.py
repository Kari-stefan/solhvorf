"""AchievementsState: yfirlit yfir achievements (overlay; kafli 14, „Aðrir skjáir“).

Listarammi Ömmu: titill, teljari „n / 16“ og 4 × 4 net af spjöldum (190 × 96) í
röð kafla 18. Spjald sýnir nafn, skilyrðið (brotið í línur innan spjaldsins, „…“
ef það rúmast ekki) og neðst dagsetningu (opið) eða „n / N“ (læst
teljara-achievement). Esc lokar.

Útlit (áfangi 2 · P25): titill með bjarma og skrautlínu eins og rúnavalið; hvert
spjald hefur sitt TÁKN í dökkri skál vinstra megin (sprites sem eru til eða lítil
`u_`-grid hér fyrir neðan). Opið spjald: táknið í lit með púlsandi ljóma, rammi
í `ok`-lit og dagsetning; læst: táknið sem dökk skuggamynd og daufur rammi.
Teljara-achievements fá mjóa framvindustiku við hliðina á „n / N“. Achievement
sem opnaðist í dag glitrar. Kyrrstæða lagið (dimma, skraut, spjöldin) er teiknað
einu sinni og aðeins endurteiknað þegar vistunin breytist; per ramma er aðeins
ljóminn, táknin og titillinn blittaður. Allt hreyfist eftir uppsöfnuðum dt.

Sameiginleg hjálparföll P25 (`Chrome`, `soft_glow`, `trimmed`, `silhouette`,
`TextCache`) eru líka notuð í StatsState, SettingsState og HubState.

v3 · V21: `len(ACHIEVEMENTS)` spjöld (31) í 4 dálkum × ceil(n / 4) röðum, 4 raðir
sýnilegar; W/S (og örvar) fletta um eina röð (`scroll` 0 … ceil(n / 4) − 4, klemmt).
`card_rect(i)` er óbreytt (hnit við scroll 0); spjöldin eru teiknuð hliðruð um
−106 × scroll og klippt við listann. Lína undir skilyrðinu (skilyrðið mest 2 línur):
„Opnar: …“ (læst), „Bíður: …“ (opið, ekki tilkynnt) eða „Opnaði: …“ (tilkynnt); engin
lína án verðlauna. Ný tákn: rún (`ui.glyphs.glyph_image`) og galdrastafur
(`addons.staves.stave_glyph_image`).
"""

import math
from datetime import datetime

import pygame

from .. import content, strings
from ..config import COLORS, PALETTE, UI, WINDOW
from ..meta import unlocks as unlock_data
from ..meta.achievements import ACHIEVEMENTS
from ..ui import layout
from ..ui.glyphs import glyph_image, rarity_color
from ..ui.widgets import (UI_BACK, UI_MOVE, CloseButton, close_requested, glow_text, mix,
                          play_ui)
from .base import GameState
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

L = layout.ACHIEVEMENTS
S = strings.ACHIEVEMENTS_SCREEN
MS_PER_S = 1000.0
PX = 2

# ── V21: skrun og línan „Opnar“ (sjálfgildi þar til layout.ACHIEVEMENTS fær þau) ──
ROWS_VISIBLE = int(L.get("rows_visible", 4))
OPENS_SPEC = L.get("opens", {"dy": 66, "size": 16})
COND_MAX_LINES = int(L["cond"].get("max_lines", 2))   # skilyrðið mest 2 línur með línunni „Opnar“
UNLOCK_STATUS_KEYS = ("opens", "waiting", "opened")
OPENS_COLOR = {"opens": mix(UI["focus"], UI["text_dim"], 0.45),
               "waiting": UI["focus"],
               "opened": mix(UI["ok"], UI["text"], 0.25)}
RUNE_ICON_SIZE = (28, 40)           # rúnatákn (4 × 6 net)
RUNE_ICON_W = 5
STAVE_ICON_SIZE = (40, 40)
STAVE_ICON_W = 14                   # strik í ss-faldri upplausn
STAVE_ICON_SS = 4
FALLBACK_ICON = ("sprite", "u_medalia", PALETTE["y"])

# ── P25: sameiginlegur rammi listaskjánna ─────────
TITLE_GLOW_COLOR = COLORS["lamp"]
TITLE_GLOW_SPREAD = 14
TITLE_GLOW_MIN = 0.45
TITLE_GLOW_PULSE_S = 4.0
ORNAMENT_Y = 99                  # skrautlína milli titils (y 76) og teljara (y 118)
ORNAMENT_HALF_W = 160
ORNAMENT_GAP = 10                # autt bil hvoru megin við tígulinn í miðjunni
ORNAMENT_COLOR = COLORS["focus"]
ORNAMENT_ALPHA = 220
TEXT_CACHE_MAX = 96

# ── P25: spjöld ───────────────────────────────────
ICON_BOX = 44                    # skálin undir tákninu (ferningur)
ICON_DX = 8                      # vinstri brún skálarinnar frá vinstri brún spjalds
ICON_MAX = 40                    # táknið er skalað (heiltala) svo það rúmist í þessu
TEXT_DX = 58                     # textadálkurinn byrjar hér (frá vinstri brún spjalds)
SOCKET_CUT = 3 * PX              # skorin horn skálarinnar
INNER_INSET = 4                  # innri lína opins spjalds
OPEN_TOP_TINT = 0.10             # efsti hluti opins spjalds: panel_hi → ok
OPEN_TINT_ROWS = 24
OPEN_INNER_MIX = 0.62            # innri lína: ok → panel_hi
LOCKED_BORDER_MIX = 0.25         # rammi læsts spjalds: line → panel
LOCKED_ICON = mix(UI["line"], UI["text_dim"], 0.18)   # skuggamynd læsts tákns
LOCKED_ICON_EDGE = mix(UI["line"], UI["text_dim"], 0.5)
SOCKET_FILL = mix(UI["panel"], COLORS["bg"], 0.55)
SOCKET_RING_OPEN = mix(UI["ok"], UI["panel_hi"], 0.35)
SOCKET_RING_LOCKED = UI["line"]
NAME_OPEN = UI["text"]
NAME_LOCKED = UI["text_dim"]
COND_OPEN = mix(UI["text"], UI["text_dim"], 0.45)
COND_LOCKED = mix(UI["text_dim"], UI["panel"], 0.25)
DATE_COLOR = mix(UI["ok"], UI["text"], 0.15)
FOOT_LOCKED = UI["text_dim"]
BAR_H = 4                        # framvindustika
BAR_GAP = 6                      # bil frá stiku að „n / N“
BAR_BG = mix(UI["line"], COLORS["bg"], 0.3)
BAR_FILL = UI["focus"]
BAR_HI = PALETTE["Y"]
ICON_GLOW_RADIUS = 28
ICON_GLOW_ALPHA = 200
ICON_PULSE_S = 3.2
ICON_PULSE = 0.3
SPARKLES = 4                     # glit á achievement sem opnaðist í dag
SPARKLE_PERIOD_S = 1.6
SPARKLE_COLOR = PALETTE["Y"]
MEDAL_GAP = 10                   # bil frá verðlaunapeningi að teljaranum
MEDAL_SCALE = 2

# Tákn hvers achievement: (tegund, gögn, litur ljómans).
#   ("sprite", nafn)   sprite sem er til, skalað
#   ("combo", nafn)    samsett mynd (sjá _combo_icon)
ACH_ICONS = {
    "first_light": ("sprite", "eldstaedi_lit", PALETTE["o"]),
    "daybreak": ("sprite", "n_face", COLORS["lamp"]),
    "new_clothes": ("sprite", "hub_vettlingur", PALETTE["r"]),
    "solstice": ("sprite", "u_sol", PALETTE["y"]),
    "untouched": ("sprite", "hjarta", PALETTE["m"]),
    "in_the_dark": ("combo", "dark_eyes", PALETTE["p"]),
    "last_drop": ("sprite", "dropi", PALETTE["y"]),
    "thief_caught": ("sprite", "tilberi", PALETTE["c"]),
    "stone_garden": ("combo", "rocks", PALETTE["s"]),
    "collector": ("sprite", "kista", PALETTE["y"]),
    "master": ("combo", "crossed", PALETTE["s"]),
    "before_dawn": ("sprite", "u_stundaglas", PALETTE["o"]),
    "rune_master": ("sprite", "runasteinn", PALETTE["e"]),
    "knitting": ("combo", "yarn", PALETTE["r"]),
    "dancer": ("combo", "dash", PALETTE["c"]),
    "perseverance": ("sprite", "u_lukt", COLORS["lamp"]),
}


def _icon_color(kind, data, color):
    """V21: litur ljómans; rún án litar: rarity_color(id)."""
    if color is not None:
        return color
    if kind == "rune":
        c = rarity_color(data)
        return "#{:02X}{:02X}{:02X}".format(c.r, c.g, c.b)
    return PALETTE["y"]


# V21: tákn afreka efnispakka (reg.achievement(..., icon=…)): (tegund, gögn, litur)
for _aid in ACHIEVEMENTS:
    if _aid not in ACH_ICONS:
        _kind, _data, _color = content.REGISTRY.achievement_icons.get(_aid, FALLBACK_ICON)
        ACH_ICONS[_aid] = (_kind, _data, _icon_color(_kind, _data, _color))
DARK_EYES_SPRITE = "skuggabaldur"
DARK_EYES_BODY = mix(PALETTE["P"], COLORS["bg"], 0.55)
ROCK_SPRITE = "m_rock"
ROCK_OFFSETS = ((0, 1), (-1, 0), (1, 0))      # (dx, dy) í hálfum myndum: efst, vinstri, hægri
CROSSED = ("w_atgeir", "w_sax")
YARN_SPRITE = "j_hnykill"
YARN_NEEDLE = PALETTE["t"]
DASH_SPRITE = "sunna"
DASH_GHOSTS = ((-10, 60), (-5, 120))          # (dx, alpha) skugga á eftir Sunnu


# ══ P25: sameiginleg hjálparföll ═══════════════════════════════════════
def soft_glow(color, radius, alpha, steps=16, falloff=1.6):
    """Mjúkur hringlaga bjarmi (gegnsær í sama lit utan við); teiknaður einu sinni."""
    c = pygame.Color(color)
    radius = max(2, int(radius))
    img = pygame.Surface((2 * radius, 2 * radius), pygame.SRCALPHA)
    img.fill((c.r, c.g, c.b, 0))
    for k in range(steps):
        t = 1.0 - k / steps
        a = int(alpha * (1.0 - t) ** falloff) + 1
        pygame.draw.circle(img, (c.r, c.g, c.b, min(255, a)), (radius, radius),
                           max(1, int(radius * t)))
    return img


def trimmed(img):
    """Afrit myndarinnar án gegnsærra jaðra (sprites hafa oft autt pláss)."""
    r = img.get_bounding_rect()
    if r.w == 0 or r.h == 0:
        return img.copy()
    return img.subsurface(r).copy()


def scaled(img, k):
    k = max(1, int(k))
    return pygame.transform.scale(img, (img.get_width() * k, img.get_height() * k))


def fit_scale(img, box):
    """Stærsti heiltölustuðull svo myndin rúmist í box × box."""
    return max(1, box // max(img.get_width(), img.get_height()))


def silhouette(img, color):
    """Afrit myndarinnar í einum lit (gegnsæi haldið)."""
    c = pygame.Color(color)
    out = img.copy()
    out.fill((0, 0, 0), special_flags=pygame.BLEND_RGB_MULT)
    out.fill((c.r, c.g, c.b), special_flags=pygame.BLEND_RGB_ADD)
    return out


def notched(surf, color, rect, n=PX):
    """Rétthyrningur með skornum hornum (n px)."""
    rect = pygame.Rect(rect)
    surf.fill(color, rect.inflate(-2 * n, 0))
    surf.fill(color, rect.inflate(0, -2 * n))


def notched_ring(surf, color, rect, n=PX, width=PX):
    """Útlína rétthyrnings með skornum hornum."""
    rect = pygame.Rect(rect)
    surf.fill(color, (rect.x + n, rect.y, rect.w - 2 * n, width))
    surf.fill(color, (rect.x + n, rect.bottom - width, rect.w - 2 * n, width))
    surf.fill(color, (rect.x, rect.y + n, width, rect.h - 2 * n))
    surf.fill(color, (rect.right - width, rect.y + n, width, rect.h - 2 * n))
    for k in range(1, n // PX + 1):          # skáhornin í 2 px skrefum
        o = n - k * PX
        for x, y in ((rect.x + o, rect.y + n - o - PX), (rect.right - o - PX, rect.y + n - o - PX),
                     (rect.x + o, rect.bottom - n + o), (rect.right - o - PX, rect.bottom - n + o)):
            surf.fill(color, (x, y, PX, PX))


def diamond(surf, color, center, r=2):
    """Lítill fylltur tígull úr 2 px pixlum (r = hálf breidd í pixlum)."""
    cx, cy = center
    for dy in range(-r, r + 1):
        w = r - abs(dy)
        surf.fill(color, (cx - w * PX - PX // 2, cy + dy * PX - PX // 2, (2 * w + 1) * PX, PX))


def draw_ornament(surf, cx, y, half_w=ORNAMENT_HALF_W, color=ORNAMENT_COLOR,
                  alpha=ORNAMENT_ALPHA):
    """Skrautlína undir titli: dofnar út til endanna, tígull í miðju og á endum."""
    c = pygame.Color(color)
    for x in range(cx - half_w, cx + half_w, PX):
        d = abs(x - cx) / half_w
        if abs(x - cx) <= ORNAMENT_GAP:
            continue
        a = int(alpha * (1.0 - d) ** 0.7)
        surf.fill((c.r, c.g, c.b, a), (x, y, PX, PX))
    diamond(surf, (c.r, c.g, c.b, alpha), (cx, y + 1), 2)
    for sx in (-1, 1):
        diamond(surf, (c.r, c.g, c.b, alpha // 3), (cx + sx * (half_w // 2), y + 1), 1)


class TextCache:
    """Textamyndir í cache: (texti, stærð, litur) → Surface."""

    def __init__(self, assets, limit=TEXT_CACHE_MAX):
        self.assets = assets
        self.limit = limit
        self._cache = {}

    def get(self, text, size, color):
        key = (text, size, tuple(pygame.Color(color)))
        img = self._cache.get(key)
        if img is None:
            if len(self._cache) >= self.limit:
                self._cache.clear()
            img = self.assets.font(size).render(text, True, pygame.Color(color))
            self._cache[key] = img
        return img

    def __len__(self):
        return len(self._cache)


class Chrome:
    """Kyrrstæður rammi skjás: dimma, skrautlína og ábending í einu lagi (`layer`), og
    titill með púlsandi bjarma. Kallandinn má teikna fleira kyrrstætt á `layer`."""

    def __init__(self, assets, title, title_spec, hint, hint_spec, dim_alpha,
                 glow_color=TITLE_GLOW_COLOR, ornament_y=ORNAMENT_Y):
        layer = pygame.Surface(WINDOW, pygame.SRCALPHA)
        layer.fill((0, 0, 0, dim_alpha))
        # Skrautið er teiknað á sér mynd og blandað ofan á dimmuna (fill myndi skrifa
        # minna gegnsæi beint í lagið og hleypa birtu í gegn).
        orn = pygame.Surface((2 * ORNAMENT_HALF_W + 8 * PX, 8 * PX), pygame.SRCALPHA)
        orn.fill((0, 0, 0, 0))
        ox = title_spec["pos"][0] - orn.get_width() // 2
        oy = ornament_y - orn.get_height() // 2
        draw_ornament(orn, title_spec["pos"][0] - ox, ornament_y - oy)
        layer.blit(orn, (ox, oy))
        h = assets.font(hint_spec["size"]).render(hint, True, pygame.Color(UI["text_dim"]))
        hr = h.get_rect()
        x, y = hint_spec["pos"]
        if hint_spec.get("align") == "left":
            hr.midleft = (x, y)
        elif hint_spec.get("align") == "right":
            hr.midright = (x, y)
        else:
            hr.center = (x, y)
        layer.blit(h, hr)
        self.layer = layer
        glow, text = glow_text(assets, title, title_spec["size"], UI["text"], glow_color,
                               spread=TITLE_GLOW_SPREAD, strength=1)
        self.title = (glow, text, text.get_rect(center=title_spec["pos"]))

    def draw(self, surf, t_ms):
        surf.blit(self.layer, (0, 0))
        glow, text, tr = self.title
        p = 0.5 + 0.5 * math.sin(2 * math.pi * t_ms / MS_PER_S / TITLE_GLOW_PULSE_S)
        glow.set_alpha(int(255 * (TITLE_GLOW_MIN + (1.0 - TITLE_GLOW_MIN) * p)))
        surf.blit(glow, tr)
        surf.blit(text, tr)


def hash01(*values):
    h = 2166136261
    for v in values:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return (h % 100003) / 100003.0


# ── Textahjálp (líka notuð í StatsState) ─────────────
def fit_text(font, text, width, ellipsis=S["ellipsis"]):
    """text ef hann rúmast í width px; annars styttur og endar á „…“."""
    if font.size(text)[0] <= width:
        return text
    cut = text.rstrip()
    while cut:
        cut = cut[:-1].rstrip()
        candidate = cut + ellipsis
        if font.size(candidate)[0] <= width:
            return candidate
    return ellipsis if font.size(ellipsis)[0] <= width else ""


def wrap_text(font, text, width, max_lines, ellipsis=S["ellipsis"]):
    """Brýtur text í mest max_lines línur sem hver er ≤ width px. Rúmist textinn
    ekki endar síðasta línan á „…“."""
    if max_lines <= 0:
        return []
    lines, line = [], ""
    for word in text.split():
        trial = word if not line else line + " " + word
        if font.size(trial)[0] <= width:
            line = trial
            continue
        if line:
            lines.append(line)
        line = word
        while font.size(line)[0] > width and len(line) > 1:
            # Orð lengra en línan: brotið eftir stöfum.
            k = len(line) - 1
            while k > 1 and font.size(line[:k])[0] > width:
                k -= 1
            lines.append(line[:k])
            line = line[k:]
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        # Afgangurinn er lengri en línan: fit_text styttir og endar á „…“.
        last = " ".join(lines[max_lines - 1:])
        lines = lines[:max_lines - 1] + [fit_text(font, last, width, ellipsis)]
    return lines


def format_date(iso):
    """ISO 8601 → „dd.mm.áááá“ (tómt ef ógilt)."""
    try:
        d = datetime.fromisoformat(str(iso))
    except (TypeError, ValueError):
        return ""
    return S["date"].format(d=d.day, m=d.month, y=d.year)


def card_rect(index):
    """Spjald index (0..15) í röð kafla 18, lárétt fyrst: (240 + 203c, 150 + 106r)."""
    c, r = index % L["cols"], index // L["cols"]
    x0, y0 = L["list"]["rect"][:2]
    px, py = L["card_pitch"]
    return pygame.Rect(x0 + px * c, y0 + py * r, *L["card_size"])


def icon_rect(index):
    """Skálin undir tákni spjalds index: ICON_BOX × ICON_BOX, lóðrétt miðjuð."""
    rect = card_rect(index)
    return pygame.Rect(rect.x + ICON_DX, rect.centery - ICON_BOX // 2, ICON_BOX, ICON_BOX)


def text_column(rect):
    """(x, breidd) textadálks spjaldsins (hægra megin við táknið)."""
    x = rect.x + TEXT_DX
    return x, rect.right - L["pad"] - x


# ── Tákn ──────────────────────────────────────────
def _sprite_icon(assets, name, box=ICON_MAX):
    img = trimmed(assets.sprite(name))
    big = max(img.get_width(), img.get_height())
    if big > box:                       # V21: stór sprite (Nátttröllið) minnkað um heiltölu
        k = -(-big // box)
        return pygame.transform.scale(img, (max(1, img.get_width() // k),
                                            max(1, img.get_height() // k)))
    return scaled(img, fit_scale(img, box))


def _combo_icon(assets, kind):
    """Samsett tákn (teiknað einu sinni)."""
    if kind == "dark_eyes":
        body = trimmed(assets.sprite(DARK_EYES_SPRITE))
        eyes = assets.sprite(DARK_EYES_SPRITE, eyes=True)
        r = assets.sprite(DARK_EYES_SPRITE).get_bounding_rect()
        eyes = eyes.subsurface(r).copy()
        out = silhouette(body, DARK_EYES_BODY)
        out.blit(eyes, (0, 0))
        return scaled(out, fit_scale(out, ICON_MAX))
    if kind == "rocks":
        rock = trimmed(assets.sprite(ROCK_SPRITE))
        w, h = rock.get_size()
        out = pygame.Surface((2 * w, 2 * h - h // 3), pygame.SRCALPHA)
        out.fill((0, 0, 0, 0))
        for dx, dy in ROCK_OFFSETS:
            out.blit(rock, (w // 2 + dx * w // 2, dy * (h - h // 3)))
        return scaled(out, fit_scale(out, ICON_MAX))
    if kind == "crossed":
        a = trimmed(assets.sprite(CROSSED[0]))
        b = pygame.transform.flip(trimmed(assets.sprite(CROSSED[1])), True, False)
        w = max(a.get_width(), b.get_width())
        h = max(a.get_height(), b.get_height())
        out = pygame.Surface((w, h), pygame.SRCALPHA)
        out.fill((0, 0, 0, 0))
        out.blit(a, (0, 0))
        out.blit(b, (w - b.get_width(), 0))
        return scaled(out, fit_scale(out, ICON_MAX))
    if kind == "yarn":
        ball = trimmed(assets.sprite(YARN_SPRITE))
        k = fit_scale(ball, ICON_MAX - 12)
        ball = scaled(ball, k)
        w, h = ball.get_size()
        out = pygame.Surface((w + 12, h + 8), pygame.SRCALPHA)
        out.fill((0, 0, 0, 0))
        out.blit(ball, (0, 8))
        needle = pygame.Color(YARN_NEEDLE)
        for i in range(2):                 # tveir prjónar upp úr hnyklinum
            x0, y0 = w // 2 + i * 6, h // 2 + 8
            for s in range(0, w // 2 + 8, PX):
                out.fill(needle, (x0 + s, y0 - s, PX, PX))
            fill_clipped(out, pygame.Color(PALETTE["Y"]), (x0 + w // 2 + 6, y0 - w // 2 - 8, PX, PX))
        return out
    if kind == "dash":
        sunna = trimmed(assets.sprite(DASH_SPRITE))
        k = fit_scale(sunna, ICON_MAX - 8)
        img = scaled(sunna, k)
        w, h = img.get_size()
        pad = -min(dx for dx, _ in DASH_GHOSTS)
        out = pygame.Surface((w + pad, h), pygame.SRCALPHA)
        out.fill((0, 0, 0, 0))
        ghost = silhouette(img, PALETTE["c"])
        for dx, a in DASH_GHOSTS:
            ghost.set_alpha(a)
            out.blit(ghost, (pad + dx, 0))
        out.blit(img, (pad, 0))
        return out
    raise KeyError(kind)


def _rune_icon(rune_id, color):
    """V21: rúnatáknið (þykkt, ljós kjarni) á gegnsærri mynd."""
    return glyph_image(rune_id, RUNE_ICON_SIZE, color, RUNE_ICON_W, None, 0.5, 2).copy()


def _stave_icon(stave_id, color):
    """V21: galdrastafurinn (teiknaður í STAVE_ICON_SS-faldri upplausn og smækkaður)."""
    from ..addons.staves import stave_glyph_image
    return stave_glyph_image(stave_id, STAVE_ICON_SIZE, color, STAVE_ICON_W,
                             ss=STAVE_ICON_SS).copy()


def achievement_icon(assets, aid):
    """Tákn achievement aid í lit (ný mynd; kallandinn geymir hana)."""
    kind, data, color = ACH_ICONS[aid]
    if kind == "sprite":
        return _sprite_icon(assets, data)
    if kind == "rune":
        return _rune_icon(data, color)
    if kind == "stave":
        return _stave_icon(data, color)
    return _combo_icon(assets, data)


class AchievementsState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.age_ms = 0.0
        self._chrome = None
        self.close_button = CloseButton()            # ── V19 ── „Loka“ (layout.LIST_CLOSE)
        self._layer_key = None
        self._icons = {}             # aid → (litur, skuggamynd)
        self._glows = {}
        self._texts = None
        self._spark = None
        self.scroll = 0              # V21: efsta sýnilega röð spjalda

    @property
    def manager(self):
        return self.game.achievements

    # ── V21: skrun ────────────────────────────────
    @staticmethod
    def row_count():
        return -(-len(ACHIEVEMENTS) // L["cols"])

    def max_scroll(self):
        return max(0, self.row_count() - ROWS_VISIBLE)

    def scroll_by(self, n):
        before = self.scroll
        self.scroll = max(0, min(self.max_scroll(), self.scroll + int(n)))
        return self.scroll != before

    def scroll_dy(self):
        """Lóðrétt hliðrun spjaldanna á skjánum (−106 × scroll)."""
        return -L["card_pitch"][1] * self.scroll

    def visible(self, index):
        row = index // L["cols"]
        return self.scroll <= row < self.scroll + ROWS_VISIBLE

    @staticmethod
    def list_rect():
        return pygame.Rect(L["list"]["rect"])

    # ── V21: opnanir ──────────────────────────────
    def unlock_status(self, aid):
        """None (opnar ekkert), "opens", "waiting" eða "opened" (UnlockManager leiksins;
        án hans: hlið af, opið afrek hefur "opened")."""
        um = getattr(self.game, "unlocks", None)
        if um is not None and hasattr(um, "status"):
            return um.status(aid)
        if not unlock_data.items_of(aid):
            return None
        return "opened" if self.manager.unlocked(aid) else "opens"

    def opens_text(self, aid):
        """„Opnar: …“, „Bíður: …“ eða „Opnaði: …“ (tómt án verðlauna)."""
        status = self.unlock_status(aid)
        texts = getattr(strings, "UNLOCK_TEXT", None)
        if status not in UNLOCK_STATUS_KEYS or not isinstance(texts, dict):
            return ""
        names = unlock_data.unlock_of(aid)
        if not names or status not in texts:
            return ""
        return texts[status].format(items=names)

    # ── Innihald spjalda ──────────────────────────
    def card_parts(self, aid):
        """[(hlutverk, texti, (x, y), stærð, align)] spjaldsins í hnitum við scroll 0:
        "name", "cond" (línur skilyrðis), "opens" (V21) og "foot"."""
        idx = list(ACHIEVEMENTS).index(aid)
        rect = card_rect(idx)
        assets = self.game.assets
        pad = L["pad"]
        x0, width = text_column(rect)
        info = strings.ACHIEVEMENTS[aid]
        out = []
        ns = L["name"]
        out.append(("name", fit_text(assets.font(ns["size"]), info["name"], width),
                    (x0, rect.y + ns["dy"]), ns["size"], "midleft"))
        foot = self.footer(aid)
        opens = self.opens_text(aid)
        fs, cs = L["foot"], L["cond"]
        cfont = assets.font(cs["size"])
        lh = cfont.get_linesize()
        top = rect.y + cs["dy"]
        if foot:
            bottom = rect.y + fs["dy"] - assets.font(fs["size"]).get_linesize() // 2
        else:
            bottom = rect.bottom - pad // 2
        max_lines = max(0, (bottom - top) // lh)
        if opens:
            max_lines = min(max_lines, COND_MAX_LINES)
        for i, line in enumerate(wrap_text(cfont, info["condition"], width, max_lines)):
            out.append(("cond", line, (x0, top + i * lh), cs["size"], "topleft"))
        if opens:
            os_ = OPENS_SPEC
            out.append(("opens", fit_text(assets.font(os_["size"]), opens, width),
                        (x0, rect.y + os_["dy"]), os_["size"], "midleft"))
        if foot:
            out.append(("foot", fit_text(assets.font(fs["size"]), foot, width),
                        (rect.right - pad, rect.y + fs["dy"]), fs["size"], "midright"))
        return out

    def card_lines(self, aid):
        """[(texti, (x, y) akkeri, stærð, align)] spjaldsins, í hnitum skjásins við
        scroll 0: nafn, línur skilyrðis (vinstrijafnaðar, efri brún í y), lína opnana
        (V21) og fótur (hægrijafnaður). Textinn er í dálkinum hægra megin við táknið."""
        return [part[1:] for part in self.card_parts(aid)]

    def footer(self, aid):
        m = self.manager
        if m.unlocked(aid):
            return format_date(m.date(aid))
        target = m.target(aid)
        if target is not None:
            return S["progress"].format(n=m.progress(aid), total=target)
        return ""

    def progress_fraction(self, aid):
        """progress / target læsts teljara-achievement (0..1), annars None."""
        m = self.manager
        target = m.target(aid)
        if m.unlocked(aid) or not target:
            return None
        return max(0.0, min(1.0, m.progress(aid) / target))

    def is_new(self, aid):
        """Opnaðist í dag (sama dagsetning og klukka AchievementManager)."""
        m = self.manager
        if not m.unlocked(aid):
            return False
        try:
            d = datetime.fromisoformat(str(m.date(aid)))
            return d.date() == m.now().date()
        except (TypeError, ValueError, AttributeError):
            return False

    def bar_rect(self, aid):
        """Framvindustikan (í hnitum skjásins) eða None."""
        if self.progress_fraction(aid) is None:
            return None
        idx = list(ACHIEVEMENTS).index(aid)
        rect = card_rect(idx)
        x0, _ = text_column(rect)
        fs = L["foot"]
        foot = self.footer(aid)
        tw = self.game.assets.font(fs["size"]).size(foot)[0]
        right = rect.right - L["pad"] - tw - BAR_GAP
        return pygame.Rect(x0, rect.y + fs["dy"] - BAR_H // 2, max(0, right - x0), BAR_H)

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        self.close_button.hover(inp.mouse_pos)                                   # ── V19 ──
        if inp.pressed("pause") or close_requested(inp, self.close_button):      # ── V19 ──
            play_ui(self.game, UI_BACK)
            self.game.stack.pop()
            return
        # V21: W/S og örvarnar (move_up/move_down; örvarnar eru aukabindingar V19) og
        # músarhjólið (InputManager.wheel, V19: + = upp) fletta um eina röð.
        step = 0
        if inp.pressed("move_up"):
            step -= 1
        if inp.pressed("move_down"):
            step += 1
        wheel = getattr(inp, "wheel", 0)
        if isinstance(wheel, (int, float)) and not isinstance(wheel, bool) and wheel:
            step -= 1 if wheel > 0 else -1
        if step and self.scroll_by(step):
            play_ui(self.game, UI_MOVE)

    def update(self, dt):
        self.age_ms += dt * MS_PER_S

    # ── Cache ─────────────────────────────────────
    def _icon(self, aid):
        pair = self._icons.get(aid)
        if pair is None:
            color = achievement_icon(self.game.assets, aid)
            dark = silhouette(color, LOCKED_ICON)
            pair = (color, dark)
            self._icons[aid] = pair
        return pair

    def _glow(self, aid):
        img = self._glows.get(aid)
        if img is None:
            img = soft_glow(ACH_ICONS[aid][2], ICON_GLOW_RADIUS, ICON_GLOW_ALPHA)
            self._glows[aid] = img
        return img

    def _state_key(self):
        m = self.manager
        cards = tuple((m.unlocked(aid), m.progress(aid), m.date(aid), self.unlock_status(aid))
                      for aid in ACHIEVEMENTS)
        return cards, self.scroll

    def _hint(self):
        """V21: „[W/S] skruna · [Esc] loka“ (sama og Tölfræði) þegar skrunað er."""
        if self.max_scroll() > 0:
            return strings.STATS_SCREEN.get("hint", S["hint"])
        return S["hint"]

    def _build_layer(self):
        assets = self.game.assets
        if self._chrome is None:
            self._texts = TextCache(assets)
            self._spark = soft_glow(SPARKLE_COLOR, 6, 230, steps=6, falloff=1.0)
        # Ný Chrome í hvert sinn sem vistunin breytist (kyrrstæða lagið endurteiknað).
        self._chrome = Chrome(assets, S["title"], L["title"], self._hint(), L["hint"],
                              layout.LIST_DIM_ALPHA)
        layer = self._chrome.layer
        old = layer.get_clip()
        layer.set_clip(self.list_rect())        # V21: klippt við listann
        try:
            for i, aid in enumerate(ACHIEVEMENTS):
                if self.visible(i):
                    self._draw_card(layer, i, aid)
        finally:
            layer.set_clip(old)

    def _draw_card(self, surf, i, aid):
        """Kyrrstæður hluti spjalds: grunnur, rammi, skál, texti, stika (og skuggamynd læsts).
        V21: teiknað hliðrað um scroll_dy()."""
        assets = self.game.assets
        m = self.manager
        dy = self.scroll_dy()
        rect = card_rect(i).move(0, dy)
        opened = m.unlocked(aid)
        border = L["border"]
        if opened:
            fill = pygame.Color(UI["panel_hi"])
            surf.fill(fill, rect)
            for k in range(OPEN_TINT_ROWS // PX):
                t = OPEN_TOP_TINT * (1.0 - k / (OPEN_TINT_ROWS // PX))
                surf.fill(mix(fill, UI["ok"], t), (rect.x, rect.y + k * PX, rect.w, PX))
            line = pygame.Color(UI["ok"])
            pygame.draw.rect(surf, line, rect, border)
            inner = rect.inflate(-2 * INNER_INSET, -2 * INNER_INSET)
            pygame.draw.rect(surf, mix(UI["ok"], fill, OPEN_INNER_MIX), inner, 1)
            for cx, cy in (inner.topleft, (inner.right - 1, inner.y),
                           (inner.x, inner.bottom - 1), (inner.right - 1, inner.bottom - 1)):
                surf.fill(line, (cx - 1, cy - 1, 3, 3))
        else:
            surf.fill(pygame.Color(UI["panel"]), rect)
            pygame.draw.rect(surf, mix(UI["line"], UI["panel"], LOCKED_BORDER_MIX), rect, border)
        box = icon_rect(i).move(0, dy)
        notched(surf, SOCKET_FILL, box, SOCKET_CUT)
        notched_ring(surf, SOCKET_RING_OPEN if opened else SOCKET_RING_LOCKED, box, SOCKET_CUT)
        if not opened:
            color, dark = self._icon(aid)
            r = dark.get_rect(center=box.center)
            edge = silhouette(color, LOCKED_ICON_EDGE)
            edge.set_alpha(110)
            surf.blit(edge, r.move(0, -1))
            surf.blit(dark, r)

        colors = {"name": NAME_OPEN if opened else NAME_LOCKED,
                  "cond": COND_OPEN if opened else COND_LOCKED,
                  "foot": DATE_COLOR if opened else FOOT_LOCKED,
                  "opens": OPENS_COLOR.get(self.unlock_status(aid), COND_LOCKED)}
        for role, text, pos, size, align in self.card_parts(aid):
            if not text:
                continue
            img = assets.font(size).render(text, True, pygame.Color(colors[role]))
            r = img.get_rect()
            setattr(r, align, (pos[0], pos[1] + dy))
            surf.blit(img, r)
        bar = self.bar_rect(aid)
        if bar is not None:
            bar = bar.move(0, dy)
        if bar is not None and bar.w > 0:
            frac = self.progress_fraction(aid)
            notched(surf, BAR_BG, bar.inflate(PX, PX), 1)
            fw = int(round(bar.w * frac))
            if fw > 0:
                surf.fill(pygame.Color(BAR_FILL), (bar.x, bar.y, fw, bar.h))
                surf.fill(pygame.Color(BAR_HI), (bar.x, bar.y, fw, 1))

    def _pulse(self, period_s, phase=0.0):
        return math.sin(2 * math.pi * (self.age_ms / MS_PER_S / period_s + phase))

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        key = self._state_key()
        if key != self._layer_key or self._chrome is None:
            self._build_layer()
            self._layer_key = key
        self._chrome.draw(surf, self.age_ms)
        self.close_button.draw(surf, self.game.assets)  # ── V19 ──
        m = self.manager
        texts = self._texts
        # Teljarinn „n / 16“ með verðlaunapeningi.
        c = L["count"]
        img = texts.get(S["count"].format(n=m.count(), total=len(ACHIEVEMENTS)), c["size"],
                        UI["text"])
        tr = img.get_rect(center=c["pos"])
        surf.blit(img, tr)
        medal = self._medal()
        surf.blit(medal, medal.get_rect(midright=(tr.left - MEDAL_GAP, tr.centery)))
        # Opin spjöld: ljómi og tákn í lit; glit ef opnað í dag (V21: sýnilegar raðir,
        # hliðrað um scroll og klippt við listann).
        dy = self.scroll_dy()
        old = surf.get_clip()
        surf.set_clip(self.list_rect().clip(old))
        try:
            for i, aid in enumerate(ACHIEVEMENTS):
                if not self.visible(i) or not m.unlocked(aid):
                    continue
                box = icon_rect(i).move(0, dy)
                glow = self._glow(aid)
                k = 0.7 + ICON_PULSE * self._pulse(ICON_PULSE_S, i * 0.137)
                glow.set_alpha(max(0, min(255, int(255 * k))))
                surf.blit(glow, glow.get_rect(center=box.center))
                color, _ = self._icon(aid)
                surf.blit(color, color.get_rect(center=box.center))
                if self.is_new(aid):
                    self._draw_sparkles(surf, i, dy)
        finally:
            surf.set_clip(old)

    def _medal(self):
        img = self._icons.get("_medal")
        if img is None:
            img = scaled(trimmed(self.game.assets.sprite("u_medalia")), MEDAL_SCALE)
            self._icons["_medal"] = img
        return img

    def _draw_sparkles(self, surf, i, dy=0):
        # Glitið er aðeins kringum skálina (aldrei yfir texta).
        rect = icon_rect(i).move(0, dy).inflate(8, 8)
        t = self.age_ms / MS_PER_S
        spark = self._spark
        for n in range(SPARKLES):
            u = (t / SPARKLE_PERIOD_S + hash01(i, n, 7)) % 1.0
            a = math.sin(math.pi * u)
            if a <= 0.1:
                continue
            x = rect.x + 6 + int((rect.w - 12) * hash01(i, n, int(t / SPARKLE_PERIOD_S + hash01(i, n, 7))))
            y = rect.y + 6 + int((rect.h - 12) * hash01(i, n, 3, int(t / SPARKLE_PERIOD_S
                                                                     + hash01(i, n, 7))))
            spark.set_alpha(int(255 * a))
            surf.blit(spark, spark.get_rect(center=(x, y)))
            col = pygame.Color(SPARKLE_COLOR)
            arm = 1 + int(3 * a)
            fill_clipped(surf, col, (x - arm, y, 2 * arm + 1, 1))
            fill_clipped(surf, col, (x, y - arm, 1, 2 * arm + 1))
