"""Glugginn (v3 · V09; PLAN-V3.md, V09): hrein föll um stærð gluggans, skölun skjásins,
vörpun músar, tákn og miðunarkross. Ekkert hér opnar glugga, og ekkert þarf glugga:
allt er prófanlegt með dummy-reklinum.

Heimurinn er teiknaður í 640 × 360 og skjárinn (`Game.screen`) er 1280 × 720. Glugginn
er 640k × 360k (`window_scale`); `Game.present()` skalar skjáinn í heilan kvarða k inn í
miðjaðan ramma gluggans (`present_rect`) og afgangurinn er svartur. Músaratburðir úr
glugganum eru varpaðir aftur í 1280 × 720 (`map_event`) áður en `InputManager` sér þá.

Fastarnir hér eru um gluggann, ekki spilunartölur, svo þeir eru ekki í config.py.
`CHROME_PX`, `TASKBAR_PX` og `MIN_WINDOW_K`: pygame-ce 2.5.8 hefur ekkert API fyrir
nýtanlegt svæði skjáborðs (verkstiku), svo það er áætlað.

Táknið og krossinn eru teiknuð úr sprite-gridum (`EXTRA_SPRITES["u_lukt"]`, og
`EXTRA_SPRITES["ui_cursor"]` sem efnispakki V09 skráir), með litum úr `PALETTE`, án
`convert()`: `make_icon()` er kallað á undan `set_mode`.
"""

import pygame

from ..config import PALETTE, WINDOW
from ..sprites import EXTRA_SPRITES

VIEW_PX = (640, 360)            # heimurinn í pixlum; glugginn er 640k × 360k
CHROME_PX = (16, 48)            # rammi og titilrönd gluggans (breidd, hæð)
TASKBAR_PX = 48                 # verkstikan dregin frá hæð skjáborðsins
MIN_WINDOW_K = 2                # minni kvarði í glugga → ræst í fullscreen

ICON_SPRITE = "u_lukt"          # 9 × 12 (sprites.py, P25)
ICON_BASE = 16                  # grunnmynd táknsins (V31 helmingar í 16 × 16)
ICON_POS = (3, 2)               # staður luktarinnar í grunnmyndinni
ICON_SCALE = 2                  # 16 × 16 → 32 × 32
CURSOR_SPRITE = "ui_cursor"     # 11 × 11 (content/packs/v09_window.py)

MOUSE_EVENTS = (pygame.MOUSEMOTION, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP)


# ── Stærðir ───────────────────────────────────────
def usable_area(desktop):
    """Nýtanlegt svæði skjáborðs (breidd, hæð): hæðin án verkstikunnar."""
    w, h = desktop
    return (int(w), int(h) - TASKBAR_PX)


def window_scale(usable, chrome=CHROME_PX):
    """Stærsti heili kvarði k (≥ 1) svo glugginn 640k × 360k, með ramma og titilrönd,
    komist fyrir á nýtanlega svæðinu."""
    uw, uh = usable
    cw, ch = chrome
    return max(1, min((uw - cw) // VIEW_PX[0], (uh - ch) // VIEW_PX[1]))


def pick_start_fullscreen(usable, chrome=CHROME_PX):
    """True ef gluggi af kvarða MIN_WINDOW_K kemst ekki fyrir: þá er ræst í fullscreen."""
    return window_scale(usable, chrome) < MIN_WINDOW_K


def present_rect(size):
    """(k, Rect): stærsti heili kvarði k (≥ 1) svo 640k × 360k komist í flöt af stærð
    `size`, og ramminn 640k × 360k miðjaður í honum (afgangurinn er svartur)."""
    w, h = int(size[0]), int(size[1])
    k = max(1, min(w // VIEW_PX[0], h // VIEW_PX[1]))
    rw, rh = VIEW_PX[0] * k, VIEW_PX[1] * k
    return k, pygame.Rect((w - rw) // 2, (h - rh) // 2, rw, rh)


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def map_event(ev, rect):
    """Músaratburður (MOUSEMOTION, MOUSEBUTTONDOWN/UP) með `pos` í glugganum → nýr
    atburður með `pos` í 1280 × 720: x' = (x − rect.x) × 1280 // rect.w, klemmt í
    0–1279 (y eins, 0–719). Annar atburður (og músaratburður án pos) kemur óbreyttur."""
    if ev.type not in MOUSE_EVENTS or rect.w <= 0 or rect.h <= 0:
        return ev
    pos = getattr(ev, "pos", None)
    if pos is None:
        return ev
    sw, sh = WINDOW
    x = _clamp((int(pos[0]) - rect.x) * sw // rect.w, 0, sw - 1)
    y = _clamp((int(pos[1]) - rect.y) * sh // rect.h, 0, sh - 1)
    data = dict(ev.dict)
    data["pos"] = (x, y)
    return pygame.event.Event(ev.type, data)


# ── Tákn og kross ─────────────────────────────────
def grid_surface(name, scale=1):
    """Sprite-grid úr EXTRA_SPRITES sem SRCALPHA-flötur (litir úr PALETTE, `.` gagnsætt,
    `*` í lit `eye`), stækkaður ×scale (nearest). Engin convert()."""
    data = EXTRA_SPRITES[name]
    grid = data["grid"]
    w, h = len(grid[0]), len(grid)
    surf = pygame.Surface((w, h), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    eye = pygame.Color(data.get("eye", "#FFFFFF"))
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            surf.set_at((x, y), eye if ch == "*" else pygame.Color(PALETTE[ch]))
    scale = max(1, int(scale))
    if scale != 1:
        surf = pygame.transform.scale(surf, (w * scale, h * scale))
    return surf


def make_icon():
    """Tákn gluggans, 32 × 32 SRCALPHA: luktin (u_lukt) í ICON_POS á 16 × 16 grunnmynd,
    sköluð ×2 (luktin í (6, 4)). Helmingun gefur grunnmyndina nákvæmlega."""
    base = pygame.Surface((ICON_BASE, ICON_BASE), pygame.SRCALPHA)
    base.fill((0, 0, 0, 0))
    base.blit(grid_surface(ICON_SPRITE), ICON_POS)
    size = ICON_BASE * ICON_SCALE
    return pygame.transform.scale(base, (size, size))


def cursor_scale(k):
    """Kvarði krossins eftir kvarða gluggans k: 2 → 2, 3 → 2, 4 → 3, 6 → 4."""
    return max(1, int(k)) // 2 + 1


def cursor_surface(scale):
    """Krossinn (ui_cursor, 11 × 11) stækkaður ×scale: 11s × 11s, gat í miðju."""
    return grid_surface(CURSOR_SPRITE, scale)


def cursor_hotspot(scale):
    """Miðja krossins í pixlum: (5s + s // 2, 5s + s // 2) fyrir 11 × 11 grid."""
    s = max(1, int(scale))
    grid = EXTRA_SPRITES[CURSOR_SPRITE]["grid"]
    cx, cy = len(grid[0]) // 2, len(grid) // 2
    return (cx * s + s // 2, cy * s + s // 2)


def make_cursor(scale):
    """Litaður bendill pygame (`pygame.cursors.Cursor`) úr krossinum ×scale, með
    miðjuna sem heitan reit."""
    return pygame.cursors.Cursor(cursor_hotspot(scale), cursor_surface(scale))
