"""UI-einingar: Button, Slider, Toggle, textateikning og lóðréttur hnappalisti (kafli 14).

v3 · V19: `CloseButton` („Loka“, 96 × 32 í `layout.LIST_CLOSE`, utan listarammans) og
`close_requested` (hægri smellur hvar sem er eða smellur á „Loka“) á listaskjánum sex;
`TabBar` (flipar Stillinga í `layout.SETTINGS_TABS`) og `HoldButton` (hnappur sem fyllist
meðan honum er haldið; eyðing vistunar).

Allt UI er teiknað í 1280 × 720. Fókus fær ramma í UI["focus"] (#FFD166).

Stíll (áfangi 2 · P04): spjöld og hnappar eru teiknaðir í 2 px „pixlum“ svo þeir
passi við pixel-art heimsins (640 × 360 skalaður ×2). Spjald hefur ytri ramma
(BORDER_PX, í `line` eða `focus`), innri ramma, hnúta í hornum og örlitla skábrún
(ljósari lína efst, dekkri neðst). Miðja spjaldsins er alltaf hrein `panel` /
`panel_hi`, og ekkert er teiknað utan rammans nema fókusbjarminn. Lítil spjöld
(HUD-stikur, reitir) halda einfalda útlitinu. Hver (stærð, staða) er teiknuð einu
sinni í cache og blittuð eftir það.
"""

import pygame

from .. import content, strings
from ..config import COLORS, PALETTE, UI
from . import keylabels
from . import layout as _layout
from .layout import BUTTON_FONT, SETTINGS_ROW


def mix(a, b, t):
    """Litur milli a og b (t = 0 → a, t = 1 → b)."""
    ca, cb = pygame.Color(a), pygame.Color(b)
    return ca.lerp(cb, max(0.0, min(1.0, t)))


BORDER_PX = 2               # rammi hnappa og spjalda
PX = 2                      # einn UI-„pixill“ (heimurinn er skalaður ×2)

# ── Stíll spjalda (P04) ───────────────────────────
PANEL_ORNATE_MIN = (64, 40)     # minnsta (breidd, hæð) fyrir innri ramma og skábrún
PANEL_KNOT_MIN_H = 48           # hornhnútar aðeins á spjöldum sem eru svona há (lágar línur: of þétt)
PANEL_INNER_INSET = 3 * PX      # innri rammi 6 px inni (horn hans = miðja hornhnúts)
PANEL_GLOW = ((PX, 120), (PX, 56), (PX, 20))   # fókusbjarmi út á við: (þykkt, alpha)
PANEL_CACHE_MAX = 128           # mest svona margar myndir í cache (elsta fer fyrst)
PANEL_CACHE_BYTES = 8 * 1024 * 1024   # V50: og mest svona mörg bæti (elsta fer fyrst)
PANEL_BEVEL_HI = 0.06           # ljós lína innan innri ramma efst: fylling → text
PANEL_BEVEL_LO = 0.5            # dökk lína innan innri ramma neðst: fylling → bg
PANEL_INNER_MIX = 0.5           # innri rammi: rammalitur → fylling
PANEL_DISABLED_MIX = 0.55       # óvirkur rammi: line → panel
KNOT_COLOR = mix(UI["line"], PALETTE["G"], 0.6)   # hornhnútur á venjulegu spjaldi
KNOT_FOCUS_CORE = PALETTE["Y"]  # miðja hnúts í fókus
# Hnútur: holur tígull úr 2 px pixlum (dálkur, röð frá horni spjaldsins) með miðju
# á horni innri rammans; línur innri rammans enda í oddum hans.
KNOT_CENTER = 3
KNOT_CELLS = ((3, 1), (2, 2), (4, 2), (1, 3), (5, 3), (2, 4), (4, 4), (3, 5))

# ── Hnappar ───────────────────────────────────────
BUTTON_ARROW_GAP = 14           # bil frá texta að fókusör
# Ör sem bendir inn að texta (▶), (dálkur, röð) í 2 px pixlum.
BUTTON_ARROW_CELLS = tuple((c, r) for r in range(7) for c in range(4)
                           if c <= min(r, 6 - r))
BUTTON_ARROW_SIZE = (4 * PX, 7 * PX)
BUTTON_DISABLED_TEXT_MIX = 0.35     # óvirkur texti: text_dim → panel

# ── Sleði og rofi ─────────────────────────────────
TRACK_GROOVE = COLORS["bg"]         # dökk rás um brautina
TRACK_HI = PALETTE["Y"]             # ljós efri brún fyllingar
TRACK_LO = PALETTE["o"]             # dökk neðri brún fyllingar
KNOB_OUTLINE = COLORS["bg"]
KNOB_HI = PALETTE["W"]
SWITCH_KNOB = 9 * PX                # hnúður rofans (ferningur, 18 px)

# Hljóð valmynda (kafli 17)
UI_MOVE, UI_SELECT, UI_BACK = "ui_move", "ui_select", "ui_back"


def play_ui(game, sound_id):
    """Spilar hljóð valmyndar ef game hefur AudioManager (game.audio); annars ekkert."""
    audio = getattr(game, "audio", None)
    if audio is not None:
        audio.play(sound_id)


def snap(v):
    """v3 · V13: hnit námundað niður að sléttri tölu (2 px net viðmótsins)."""
    return int(v) - (int(v) % PX)


def anchored_rect(size, pos, align="center"):
    """Rect af stærð `size` eftir akkerisreglunni í ui/layout.py, með efra vinstra
    horn á 2 px neti (v3 · V13)."""
    rect = pygame.Rect((0, 0), size)
    x, y = pos
    if align == "right":
        rect.midright = (x, y)
    elif align == "left":
        rect.midleft = (x, y)
    else:
        rect.center = (x, y)
    rect.topleft = (snap(rect.x), snap(rect.y))
    return rect


def draw_text(surf, assets, text, pos, size, color, align="center"):
    """Teiknar texta eftir akkerisreglunni í ui/layout.py; skilar rect. v3 · V13: efra
    vinstra hornið er á 2 px neti (pixel-letrið situr á sama neti og heimurinn)."""
    img = assets.font(size).render(text, True, pygame.Color(color))
    rect = anchored_rect(img.get_size(), pos, align)
    surf.blit(img, rect)
    return rect


def draw_text_spec(surf, assets, text, spec, color):
    """draw_text með færslu úr layout.py ({"pos", "size", "align"})."""
    return draw_text(surf, assets, text, spec["pos"], spec["size"], color,
                     spec.get("align", "center"))


# ── v3 · V13: þrepaður bjarmi (í stað smoothscale) ──
GLOW_STEPS = (2, 4, 6)          # þrepin ná svona langt (px) út frá blekinu …
GLOW_ALPHAS = (96, 56, 24)      # … með þessu alpha (innsta þrepið sterkast)
GLOW_ALIGN = 2 * PX             # glow_text-myndir eru margfeldi af 4 px: miðjaðar á
                                # sléttum hnitum lendir textinn á 2 px neti


def _dilate(mask, step, square):
    """Mask stækkuð um `step` px: ferningur (8 nágrannar) eða kross (4 nágrannar)."""
    out = mask.copy()
    if square:
        offsets = [(dx, dy) for dx in (-step, 0, step) for dy in (-step, 0, step)
                   if dx or dy]
    else:
        offsets = ((step, 0), (-step, 0), (0, step), (0, -step))
    for off in offsets:
        out.draw(mask, off)
    return out


def stepped_glow(src, color, pad, steps=GLOW_STEPS, alphas=GLOW_ALPHAS, cell=PX,
                 size=None):
    """Þrepaður bjarmi um blek myndarinnar `src` (alpha ≥ 128), sem ný mynd þar sem `src`
    situr í (pad, pad); stærð `size` (sjálfgefið src + 2 × pad).

    Þrep i nær steps[i] px út frá blekinu (stækkað í `cell` px skrefum, til skiptis
    ferningur og kross svo útlínan verði ávöl) og hefur alpha alphas[i]; innri þrep
    skrifa yfir þau ytri (ekki lagt saman). Bjarminn er líka undir blekinu: kallandinn
    teiknar textann ofan á."""
    w, h = src.get_size()
    if size is None:
        size = (w + 2 * pad, h + 2 * pad)
    c = pygame.Color(color)
    glow = pygame.Surface(size, pygame.SRCALPHA)
    glow.fill((c.r, c.g, c.b, 0))
    if w == 0 or h == 0:
        return glow
    mask = pygame.mask.Mask(size)
    mask.draw(pygame.mask.from_surface(src, 127), (pad, pad))
    grown, reach, k = [], 0, 0
    for target in steps:
        while reach < target:
            mask = _dilate(mask, cell, square=(k % 2 == 0))
            reach += cell
            k += 1
        grown.append(mask)
    for m, alpha in sorted(zip(grown, alphas), key=lambda item: item[1]):
        m.to_surface(glow, setcolor=(c.r, c.g, c.b, int(alpha)), unsetcolor=None)
    return glow


def glow_text(assets, text, size, color, glow_color, spread=12, strength=2):
    """(glow, text): bjarmi og texti sem tvær myndir af sömu stærð.

    v3 · V13: bjarminn er þrepaður (GLOW_STEPS px út, alpha GLOW_ALPHAS) á 2 px neti í
    stað smoothscale; `spread` og `strength` eru hunsuð (haldið vegna kallenda).
    Myndirnar eru margfeldi af GLOW_ALIGN px á hvorn veg, svo miðjaðar á sléttum
    hnitum lendir textinn á 2 px neti. Kallandinn geymir myndirnar (teiknað einu
    sinni) og getur látið bjarmann púlsa með set_alpha.
    """
    font = assets.font(size)
    sharp = font.render(text, True, pygame.Color(color))
    tw, th = sharp.get_size()
    pad = GLOW_STEPS[-1]

    def up(n):
        return -(-n // GLOW_ALIGN) * GLOW_ALIGN
    size_out = (up(tw + 2 * pad), up(th + 2 * pad))
    glow = stepped_glow(sharp, glow_color, pad, size=size_out)
    text_img = pygame.Surface(size_out, pygame.SRCALPHA)
    text_img.fill((0, 0, 0, 0))
    text_img.blit(sharp, (pad, pad))
    return glow, text_img


# ── Spjöld ────────────────────────────────────────
_PANEL_CACHE = {}
_PANEL_BYTES = [0]                  # V50: bæti myndanna í _PANEL_CACHE


def _surface_bytes(img):
    return img.get_width() * img.get_height() * img.get_bytesize()


def panel_cache_bytes():
    """V50: samtals bæti myndanna í skyndiminni spjalda."""
    return _PANEL_BYTES[0]


def clear_panel_cache():
    _PANEL_CACHE.clear()
    _PANEL_BYTES[0] = 0


def _is_ornate(w, h):
    return w >= PANEL_ORNATE_MIN[0] and h >= PANEL_ORNATE_MIN[1]


def _panel_colors(state):
    """(fylling, ytri rammi, innri rammi, hnútur, miðja hnúts) fyrir stöðu spjalds."""
    if state == "focus":
        fill, line = pygame.Color(UI["panel_hi"]), pygame.Color(UI["focus"])
        return fill, line, mix(line, fill, PANEL_INNER_MIX), line, pygame.Color(KNOT_FOCUS_CORE)
    fill = pygame.Color(UI["panel"])
    if state == "disabled":
        line = mix(UI["line"], fill, PANEL_DISABLED_MIX)
        return fill, line, mix(line, fill, PANEL_INNER_MIX), line, fill
    line = pygame.Color(UI["line"])
    return fill, line, mix(line, fill, PANEL_INNER_MIX * 0.5), pygame.Color(KNOT_COLOR), fill


def _glow_pad(state):
    return sum(t for t, _ in PANEL_GLOW) if state == "focus" else 0


def _build_panel(w, h, state):
    pad = _glow_pad(state)
    fill, line, inner, knot, core = _panel_colors(state)
    # Án bjarma er spjaldið alveg ógegnsætt: venjulegt yfirborð blittast hraðar.
    surf = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA if pad else 0)
    if pad:
        # Fókusbjarmi: hringir út á við sem dofna.
        g = pygame.Color(UI["focus"])
        r = pygame.Rect(pad, pad, w, h)
        for thick, alpha in PANEL_GLOW:
            r = r.inflate(2 * thick, 2 * thick)
            pygame.draw.rect(surf, (g.r, g.g, g.b, alpha), r, thick)
    rect = pygame.Rect(pad, pad, w, h)
    surf.fill(fill, rect)
    pygame.draw.rect(surf, line, rect, BORDER_PX)
    if not _is_ornate(w, h):
        return surf
    # Innri rammi (tvöfaldur rammi) og skábrún innan hans: ljós lína efst, dökk neðst.
    ins = PANEL_INNER_INSET
    inner_rect = rect.inflate(-2 * ins, -2 * ins)
    body = inner_rect.inflate(-2 * PX, -2 * PX)
    surf.fill(mix(fill, UI["text"], PANEL_BEVEL_HI), (body.x, body.y, body.w, PX))
    surf.fill(mix(fill, COLORS["bg"], PANEL_BEVEL_LO), (body.x, body.bottom - PX, body.w, PX))
    pygame.draw.rect(surf, inner, inner_rect, PX)
    # Hornhnútar: holur tígull á hverju horni innri rammans.
    if h < PANEL_KNOT_MIN_H:
        return surf
    for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        for col, row in KNOT_CELLS + ((KNOT_CENTER, KNOT_CENTER),):
            x = rect.x + col * PX if not sx else rect.right - (col + 1) * PX
            y = rect.y + row * PX if not sy else rect.bottom - (row + 1) * PX
            color = core if (col, row) == (KNOT_CENTER, KNOT_CENTER) else knot
            surf.fill(color, (x, y, PX, PX))
    return surf


def panel_surface(size, state="normal"):
    """Mynd spjalds af stærð `size` í stöðu "normal", "focus" eða "disabled" (cache).

    Í fókus er myndin stærri en spjaldið um bjarmann (panel_pad) á hvorri hlið.
    """
    key = (int(size[0]), int(size[1]), state)
    img = _PANEL_CACHE.get(key)
    if img is None:
        img = _build_panel(key[0], key[1], state)
        n = _surface_bytes(img)
        # V50: þak á fjölda og bæti; elsta færslan fer fyrst (myndirnar eru hrein föll
        # af lyklinum og verða til aftur eins)
        while _PANEL_CACHE and (len(_PANEL_CACHE) >= PANEL_CACHE_MAX
                                or _PANEL_BYTES[0] + n > PANEL_CACHE_BYTES):
            _PANEL_BYTES[0] -= _surface_bytes(_PANEL_CACHE.pop(next(iter(_PANEL_CACHE))))
        _PANEL_CACHE[key] = img
        _PANEL_BYTES[0] += n
    return img


def panel_pad(state="normal"):
    """Hve langt út fyrir spjaldið mynd þess nær (fókusbjarmi)."""
    return _glow_pad(state)


def blit_panel(surf, rect, state="normal"):
    rect = pygame.Rect(rect)
    if rect.w <= 0 or rect.h <= 0:
        return
    pad = _glow_pad(state)
    surf.blit(panel_surface(rect.size, state), (rect.x - pad, rect.y - pad))


def draw_panel(surf, rect, focused=False):
    blit_panel(surf, rect, "focus" if focused else "normal")


def _cells(surf, color, origin, cells, flip=False, width=3):
    x0, y0 = origin
    for col, row in cells:
        c = (width - 1 - col) if flip else col
        surf.fill(color, (x0 + c * PX, y0 + row * PX, PX, PX))


class Button:
    def __init__(self, rect, label, on_click=None, enabled=True):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self.enabled = enabled
        self.focused = False
        self._img_key = None
        self._img = None

    def hit(self, pos):
        return self.rect.collidepoint(pos)

    def activate(self):
        if self.enabled and self.on_click is not None:
            self.on_click()

    def _label_img(self, assets, color):
        # ── V40 ── lykill: textinn eftir skiptingu takkaheita (ui/keylabels.py)
        key = (keylabels.render(self.label), tuple(color), id(assets.font(BUTTON_FONT)))
        if key != self._img_key:
            self._img = assets.font(BUTTON_FONT).render(self.label, True, color)
            self._img_key = key
        return self._img

    def draw(self, surf, assets, offset=(0, 0)):
        """Teiknar hnappinn; `offset` hliðrar aðeins myndinni (rect og hit óbreytt)."""
        rect = self.rect.move(offset)
        focused = self.focused and self.enabled
        state = "focus" if focused else ("normal" if self.enabled else "disabled")
        blit_panel(surf, rect, state)
        if self.enabled:
            color = pygame.Color(UI["text"])
        else:
            color = mix(UI["text_dim"], UI["panel"], BUTTON_DISABLED_TEXT_MIX)
        img = self._label_img(assets, color)
        tr = anchored_rect(img.get_size(), rect.center)      # v3 · V13: 2 px net
        surf.blit(img, tr)
        if focused:
            aw, ah = BUTTON_ARROW_SIZE
            y = rect.centery - ah // 2
            arrow = pygame.Color(UI["focus"])
            _cells(surf, arrow, (tr.left - BUTTON_ARROW_GAP - aw, y), BUTTON_ARROW_CELLS)
            _cells(surf, arrow, (tr.right + BUTTON_ARROW_GAP, y), BUTTON_ARROW_CELLS,
                   flip=True)


# ── Slider og Toggle (línur í SettingsState) ──────
SLIDER_MIN, SLIDER_MAX = 0, 100


def _row_label(surf, assets, rect, label):
    spec = SETTINGS_ROW["label"]
    draw_text(surf, assets, label, (rect.x + spec["dx"], rect.centery), spec["size"],
              UI["text"], "left")


def _row_value(surf, assets, rect, text, color):
    spec = SETTINGS_ROW["value"]
    draw_text(surf, assets, text, (rect.right - spec["right_dx"], rect.centery),
              spec["size"], color, "right")


def _notched(surf, color, rect, n=PX):
    """Rétthyrningur með skornum hornum (n px): pixel-art „pilla“."""
    rect = pygame.Rect(rect)
    surf.fill(color, rect.inflate(-2 * n, 0))
    surf.fill(color, rect.inflate(0, -2 * n))


class Slider:
    """Sleði 0–100 (heiltala): heiti vinstra megin, braut og tala hægra megin."""

    def __init__(self, rect, label, value=0, step=5):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.step = int(step)
        self.focused = False
        self.value = SLIDER_MIN
        self.set(value)

    def set(self, value):
        self.value = int(max(SLIDER_MIN, min(SLIDER_MAX, round(value))))
        return self.value

    def adjust(self, direction):
        return self.set(self.value + self.step * (1 if direction > 0 else -1))

    def track_rect(self):
        spec = SETTINGS_ROW["track"]
        left = self.rect.x + spec["dx"]
        right = self.rect.right - spec["right_dx"]
        r = pygame.Rect(left, 0, right - left, spec["h"])
        r.centery = self.rect.centery
        return r

    def set_from_x(self, x):
        track = self.track_rect()
        span = max(1, track.width - 1)
        t = (x - track.left) / span
        return self.set(SLIDER_MIN + t * (SLIDER_MAX - SLIDER_MIN))

    def hit_track(self, pos):
        """Er pos á brautinni (lárétt) og innan línunnar (lóðrétt)?"""
        track = self.track_rect()
        return (track.left <= pos[0] < track.right
                and self.rect.top <= pos[1] < self.rect.bottom)

    def draw(self, surf, assets):
        draw_panel(surf, self.rect, self.focused)
        _row_label(surf, assets, self.rect, self.label)
        track = self.track_rect()
        _notched(surf, pygame.Color(TRACK_GROOVE), track.inflate(2 * PX, 2 * PX))
        surf.fill(pygame.Color(UI["line"]), track)
        t = (self.value - SLIDER_MIN) / (SLIDER_MAX - SLIDER_MIN)
        fill_w = int(round(track.width * t))
        if fill_w > 0:
            fill = pygame.Rect(track.x, track.y, fill_w, track.height)
            surf.fill(pygame.Color(UI["focus"]), fill)
            surf.fill(pygame.Color(TRACK_HI), (fill.x, fill.y, fill.w, PX))
            surf.fill(pygame.Color(TRACK_LO), (fill.x, fill.bottom - PX, fill.w, PX))
        k = SETTINGS_ROW["knob"]
        knob = pygame.Rect(0, 0, k["w"], k["h"])
        knob.center = (track.x + min(fill_w, track.width - 1), track.centery)
        _notched(surf, pygame.Color(KNOB_OUTLINE), knob.inflate(2 * PX, 2 * PX))
        surf.fill(pygame.Color(UI["text"]), knob)
        surf.fill(pygame.Color(KNOB_HI), (knob.x, knob.y, knob.w, PX))
        _row_value(surf, assets, self.rect, strings.SETTINGS["percent"].format(n=self.value),
                   UI["text"])


class Toggle:
    """Rofi af/á: heiti vinstra megin, rofi og „Á“ / „Af“ hægra megin."""

    def __init__(self, rect, label, value=False):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.value = bool(value)
        self.focused = False

    def toggle(self):
        self.value = not self.value
        return self.value

    def switch_rect(self):
        spec = SETTINGS_ROW["switch"]
        w, h = spec["size"]
        r = pygame.Rect(0, 0, w, h)
        r.midright = (self.rect.right - spec["right_dx"], self.rect.centery)
        return r

    def draw(self, surf, assets):
        draw_panel(surf, self.rect, self.focused)
        _row_label(surf, assets, self.rect, self.label)
        sw = self.switch_rect()
        on = self.value
        _notched(surf, pygame.Color(TRACK_GROOVE), sw, 2 * PX)
        track = pygame.Color(UI["ok"] if on else UI["line"])
        _notched(surf, track, sw.inflate(-2 * PX, -2 * PX), PX)
        if on:      # dekkri neðri brún brautarinnar
            surf.fill(mix(track, COLORS["bg"], 0.35),
                      (sw.x + 2 * PX, sw.bottom - 2 * PX, sw.w - 4 * PX, PX))
        knob = pygame.Rect(0, 0, SWITCH_KNOB, SWITCH_KNOB)
        knob.centery = sw.centery
        if on:
            knob.right = sw.right - 2 * PX
        else:
            knob.left = sw.left + 2 * PX
        body = pygame.Color(UI["text"] if on else UI["text_dim"])
        _notched(surf, pygame.Color(KNOB_OUTLINE), knob.inflate(2 * PX, 2 * PX), PX)
        _notched(surf, body, knob, PX)
        surf.fill(mix(body, KNOB_HI, 0.6), (knob.x + PX, knob.y, knob.w - 2 * PX, PX))
        surf.fill(mix(body, COLORS["bg"], 0.3),
                  (knob.x + PX, knob.bottom - PX, knob.w - 2 * PX, PX))
        if on:
            _row_value(surf, assets, self.rect, strings.SETTINGS["on"], UI["ok"])
        else:
            _row_value(surf, assets, self.rect, strings.SETTINGS["off"], UI["text_dim"])


# ── Lóðréttur hnappalisti ─────────────────────────
def focused_index(buttons):
    for i, b in enumerate(buttons):
        if b.focused:
            return i
    return -1


def set_focus(buttons, index):
    """Setur fókus á hnapp `index` ef hann er virkur; annars óbreytt."""
    if not (0 <= index < len(buttons)) or not buttons[index].enabled:
        return False
    for i, b in enumerate(buttons):
        b.focused = i == index
    return True


def focus_first(buttons):
    for i, b in enumerate(buttons):
        if b.enabled:
            set_focus(buttons, i)
            return i
    return -1


def _step_focus(buttons, direction):
    n = len(buttons)
    if n == 0:
        return
    start = focused_index(buttons)
    if start < 0:
        focus_first(buttons)
        return
    i = start
    for _ in range(n - 1):
        i = (i + direction) % n
        if buttons[i].enabled:
            set_focus(buttons, i)
            return


def button_list_input(buttons, inp, last_mouse=None, game=None):
    """Lyklaborð og mús fyrir lóðréttan hnappalista.

    W/S færa fókus (og hoppa yfir óvirka hnappa), confirm virkjar hnapp í
    fókus, mús sem hreyfist yfir virkan hnapp færir fókus á hann og
    primary-smellur á virkan hnapp virkjar hann. Skilar núverandi
    músarstöðu, sem kallandinn geymir og sendir aftur inn sem `last_mouse`
    (fókus fylgir músinni aðeins þegar hún hreyfist).

    Með `game`: `ui_move` þegar fókus færist og `ui_select` þegar hnappur er virkjaður.
    """
    before = focused_index(buttons)
    mouse = _button_list_input(buttons, inp, last_mouse, game)
    if game is not None and focused_index(buttons) != before:
        play_ui(game, UI_MOVE)
    return mouse


def _activate(button, game):
    if game is not None and button.enabled:
        play_ui(game, UI_SELECT)
    button.activate()


def _button_list_input(buttons, inp, last_mouse, game):
    mouse = tuple(inp.mouse_pos)
    if last_mouse is not None and mouse != tuple(last_mouse):
        for i, b in enumerate(buttons):
            if b.enabled and b.hit(mouse):
                set_focus(buttons, i)
                break

    if inp.pressed("move_up"):
        _step_focus(buttons, -1)
    if inp.pressed("move_down"):
        _step_focus(buttons, 1)

    if inp.pressed("primary"):
        for i, b in enumerate(buttons):
            if b.enabled and b.hit(mouse):
                set_focus(buttons, i)
                _activate(b, game)
                return mouse

    if inp.pressed("confirm"):
        i = focused_index(buttons)
        if i >= 0:
            _activate(buttons[i], game)
    return mouse


# ── v3 · V19: „Loka“, flipar og hnappur sem er haldið ──
# Fallback þar til samsetningin setur rammana í ui/layout.py (sömu gildi og V19 skilar).
LIST_CLOSE_DEFAULT = (944, 108, 96, 32)        # utan listarammans 240–1040 × 150–564
SETTINGS_TABS_DEFAULT = (240, 114, 696, 30)    # flipastika Stillinga (endar við x 936)
TAB_FONT = 22
TAB_GAP = 2 * PX                               # bil milli flipa
TAB_TEXT_DIM = UI["text_dim"]
HOLD_FILL = UI["danger"]                        # eyðing: rautt (hætta)
HOLD_FILL_HI = mix(UI["danger"], PALETTE["W"], 0.35)
HOLD_INSET = 3 * PX                             # fyllingin er innan innri rammans


def list_close_rect():
    """Rammi „Loka“-hnappsins (layout.LIST_CLOSE þegar hann er til)."""
    return pygame.Rect(getattr(_layout, "LIST_CLOSE", LIST_CLOSE_DEFAULT))


def settings_tabs_rect():
    """Rammi flipastiku Stillinga (layout.SETTINGS_TABS þegar hann er til)."""
    return pygame.Rect(getattr(_layout, "SETTINGS_TABS", SETTINGS_TABS_DEFAULT))


class CloseButton(Button):
    """„Loka“ á listaskjánum sex (Stillingar, Achievements, Tölfræði, Amma, Vopnakistan,
    Huldukonan): 96 × 32 í layout.LIST_CLOSE. Fókus (rammi og örvar) aðeins meðan músin
    er yfir honum (`hover`); lyklaborðsfókus listans helst óbreyttur."""

    def __init__(self, rect=None, on_click=None):
        content.ensure_loaded()
        super().__init__(list_close_rect() if rect is None else rect,
                         strings.LIST_SCREENS["close"], on_click)

    def hover(self, mouse):
        self.focused = self.hit(mouse)
        return self.focused


def close_requested(inp, button=None):
    """True ef listaskjárinn á að lokast með músinni: hægri smellur hvar sem er
    (`secondary`) eða vinstri smellur á `button` („Loka“). Esc sér kallandinn um."""
    if inp.pressed("secondary"):
        return True
    return bool(button is not None and inp.pressed("primary") and button.hit(inp.mouse_pos))


class TabBar:
    """Flipastika: jafnbreiðir flipar í `rect`, virki flipinn í fókusstíl (gylltur rammi,
    ljósari fylling), hinir með daufum texta; flipi undir músinni fær ljósan texta.
    Spjöld og texti koma úr cache (panel_surface, letrið), ekkert nýtt per ramma."""

    def __init__(self, rect, labels, index=0):
        self.rect = pygame.Rect(rect)
        self.labels = list(labels)
        self.index = int(index)
        self.hover = -1

    def tab_rect(self, i):
        n = max(1, len(self.labels))
        w = (self.rect.w - (n - 1) * TAB_GAP) // n
        w -= w % PX
        x = self.rect.x + i * (w + TAB_GAP)
        if i == n - 1:                          # síðasti flipinn nær að hægri brún
            w = self.rect.right - x
        return pygame.Rect(x, self.rect.y, w, self.rect.h)

    def hit(self, pos):
        """Númer flipans undir `pos`, eða -1."""
        for i in range(len(self.labels)):
            if self.tab_rect(i).collidepoint(pos):
                return i
        return -1

    def draw(self, surf, assets):
        font = assets.font(TAB_FONT)
        order = [i for i in range(len(self.labels)) if i != self.index] + [self.index]
        for i in order:
            r = self.tab_rect(i)
            active = i == self.index
            blit_panel(surf, r, "focus" if active else "normal")
            if active:
                color = UI["focus"]
            elif i == self.hover:
                color = UI["text"]
            else:
                color = TAB_TEXT_DIM
            img = font.render(self.labels[i], True, pygame.Color(color))
            surf.blit(img, anchored_rect(img.get_size(), r.center))


class HoldButton:
    """Hnappur sem fyllist meðan honum er haldið (`hold(ms)`) og klárast við `hold_ms`;
    `release()` tæmir hann (sleppt of snemma: ekkert gerist). Fyllingin er rauð."""

    def __init__(self, rect, label, hold_ms):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.hold_ms = float(hold_ms)
        self.held_ms = 0.0
        self.focused = False
        self.done = False

    @property
    def progress(self):
        if self.hold_ms <= 0:
            return 1.0
        return max(0.0, min(1.0, self.held_ms / self.hold_ms))

    def hit(self, pos):
        return self.rect.collidepoint(pos)

    def hold(self, ms):
        """Haldið í ms í viðbót; True í fyrsta sinn sem hold_ms næst."""
        if self.done:
            return False
        self.held_ms += float(ms)
        if self.held_ms >= self.hold_ms - 1e-6:
            self.held_ms = self.hold_ms
            self.done = True
            return True
        return False

    def release(self):
        if not self.done:
            self.held_ms = 0.0

    def draw(self, surf, assets):
        blit_panel(surf, self.rect, "focus" if self.focused else "normal")
        k = self.progress
        if k > 0:
            inner = self.rect.inflate(-2 * HOLD_INSET, -2 * HOLD_INSET)
            w = int(inner.w * k)
            w -= w % PX
            if w > 0:
                surf.fill(pygame.Color(HOLD_FILL), (inner.x, inner.y, w, inner.h))
                surf.fill(pygame.Color(HOLD_FILL_HI), (inner.x, inner.y, w, PX))
        font = assets.font(BUTTON_FONT)
        img = font.render(self.label, True, pygame.Color(UI["text"]))
        surf.blit(img, anchored_rect(img.get_size(), self.rect.center))
