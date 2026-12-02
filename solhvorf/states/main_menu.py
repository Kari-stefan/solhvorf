"""MainMenuState: aðalvalmynd (kafli 14, „Skjár: Aðalvalmynd“).

Bakgrunnurinn (næturhiminn, fjöllin í lögum með móðu, hellisop með sólarglætu)
er teiknaður einu sinni í kóða og blittaður í hverjum ramma. Ofan á hann hreyfist
(áfangi 2 · P04): norðurljós sem hliðrast og dofna og styrkjast, stjörnur sem
tindra, stöku stjörnuhrap, snjór í tveimur dýptarlögum og sólarbjarmi sem púlsar.
Merkið (v3 · V13) hefur þrepaðan bjarma og skraut, sögulínan dofnar inn og út og hnapparnir
koma inn hver á eftir öðrum (myndin aðeins: rect og inntak eru óbreytt frá fyrsta
ramma).

Öll hreyfing er reiknuð úr uppsöfnuðum tíma (`update(dt)`), ekki veggklukku, svo
sama skrefafjöldi gefur sömu mynd. Lög eru teiknuð einu sinni í cache og hliðrað,
blönduð eða blittuð; ekkert yfirborð er búið til í hverjum ramma.
"""

import math
import random

import pygame

from .. import strings
from ..config import COLORS, PALETTE, UI, VERSION, WINDOW
from ..ui import layout
from ..ui.widgets import (PX, UI_SELECT, Button, anchored_rect, button_list_input,
                          draw_text_spec, focus_first, mix, play_ui, stepped_glow)
from .base import GameState

L = layout.MAIN_MENU
STORY_LINE_MS = 2000         # sagan: ein lína í einu, 2000 ms hver (kafli 14)

# ── Bakgrunnur (útlit, ekki spilunartölur) ──
SKY_HORIZON_COLOR = PALETTE["B"]
SKY_HORIZON_MIX = 0.45       # hve langt himinninn nær í átt að sjóndeildarlit
STAR_SEED = 1221
STAR_COUNT = 140
STAR_MAX_Y = 0.62            # hlutfall skjáhæðar
STAR_COLORS = (COLORS["text_dim"], COLORS["silver"], COLORS["text"])
# Norðurljós: (litur, grunn-y, sveifla, bylgjulengd px, fasi, þykkt, alpha)
AURORA_BANDS = (
    (COLORS["ok"], 130, 34, 520, 0.0, 10, 70),
    (COLORS["ok"], 185, 26, 380, 1.7, 8, 60),
    (COLORS["ice"], 95, 22, 610, 3.1, 8, 45),
    (PALETTE["e"], 220, 18, 300, 4.2, 6, 50),
)
AURORA_STEP_PX = 2
AURORA_FADE_LAYERS = 8
AURORA_RISE = 6               # hve hátt tjaldið nær (× þykkt per lag)
MOUNTAIN_COLOR = PALETTE["k"]
MOUNTAIN_RIDGE_COLOR = PALETTE["x"]
MOUNTAIN_BACK_COLOR = COLORS["panel"]
MOUNTAIN_BACK = ((0, 520), (140, 440), (260, 470), (420, 360), (560, 420),
                 (760, 330), (980, 420), (1120, 380), (1280, 450))
MOUNTAIN = ((0, 600), (180, 520), (320, 555), (520, 430), (640, 380),
            (720, 330), (800, 360), (930, 300), (1060, 410), (1180, 470),
            (1280, 500))
CAVE_CENTER = (1010, 600)
CAVE_SIZE = (96, 84)          # breidd og hæð bogans
CAVE_COLOR = PALETTE["N"]
CAVE_INNER_COLOR = COLORS["lamp"]
CAVE_GROUND_COLOR = COLORS["fire"]
CAVE_GLOW_RADIUS = 190
CAVE_GLOW_STEPS = 24
CAVE_GLOW_MAX_ALPHA = 150     # alpha í miðju; fellur út á við
CAVE_GLOW_FALLOFF = 1.6
CAVE_GLOW_OUTER = COLORS["fire"]
CAVE_GLOW_INNER = COLORS["lamp"]

# ── Áfangi 2 · P04: lög og hreyfing ──
# Norðurljós: hvert band er lotubundið í bylgjulengd sinni og hliðrast (px/s);
# styrkurinn sveiflast milli AURORA_PULSE_MIN og 1 með lotu (s) og fasa.
AURORA_SCROLL = (9.0, -6.0, 4.0, -11.0)
AURORA_PULSE = ((11.0, 0.0), (7.5, 2.1), (13.0, 4.0), (9.0, 1.2))
AURORA_PULSE_MIN = 0.4
AURORA_HARMONICS = ((2, 0.35, 1.3), (3, 0.15, 0.4))    # (margfeldi, vægi, fasi)
AURORA_STREAK_PX = 36          # bil milli lóðréttra geisla í tjaldinu
AURORA_STREAK_DEPTH = 0.35     # hve mikið geislarnir breyta styrk
AURORA_HEM = 0.35              # ljós neðri faldur: litur → hvítt
AURORA_ALPHA_BOOST = 1.5       # tjöldin eru dofnuð í lotunni, svo grunnurinn er sterkari
# Stjörnur: tindra hver með sínum takti (lota í s); stórar stjörnur fá kross.
STAR_TWINKLE_S = (1.6, 4.2)
STAR_LEVELS = 8
STAR_MIN = 0.25
STAR_SPARKLE = 0.86            # birta sem kross birtist við (stórar stjörnur)
STAR_MOUNTAIN_PAD = 4          # stjörnur sitja ekki nær fjallsbrún en þetta
# Stjörnuhrap: eitt mögulegt í hverri lotu (s); tímasetning úr fræi lotunnar.
SHOOT_EVERY_S = 6.0
SHOOT_DURATION_S = 0.75
SHOOT_SPEED = 760.0
SHOOT_TAIL = 110
SHOOT_SEGMENTS = 6
SHOOT_COLOR = PALETTE["Y"]
SHOOT_AREA = (160, 1120, 30, 210)  # x0, x1, y0, y1 upphafs
# Snjór: (fjöldi, stærð px, hraði px/s, vindur px/s, sveifla px, litur, blöndun við himin)
SNOW_SEED = 4041
SNOW_LAYERS = (
    (70, 2, (14.0, 24.0), 6.0, (5.0, 12.0), PALETTE["s"], 0.55),
    (26, 4, (38.0, 62.0), 14.0, (12.0, 26.0), PALETTE["w"], 0.12),
)
SNOW_SWAY_S = (2.5, 5.0)
SNOW_WARM_RADIUS = 230         # snjókorn nær hellinum en þetta hlýna
# Fjarlægur fjallgarður (bak við MOUNTAIN_BACK) og snjór á tindum.
MOUNTAIN_FAR = ((0, 430), (110, 380), (230, 410), (330, 350), (470, 395), (610, 340),
                (700, 370), (860, 300), (1000, 360), (1150, 320), (1280, 365))
MOUNTAIN_FAR_Y = 330           # fjarlægi garðurinn er í lit himinsins í þessari hæð …
MOUNTAIN_FAR_LIFT = 0.07       # … örlítið ljósari (í átt að silfri)
SNOW_CAP_DEPTH = 26            # mest dýpt snævar á hæsta tindi (px)
SNOW_CAP_RANGE = 120           # snjór nær svona langt niður frá hæsta tindi lagsins
SNOW_CAP_JAG = 6               # óregla neðri brúnar snævarins
SNOW_CAPS = (                  # (punktar, ljós hlið, skuggahlið): blöndun fjallslitar → silfur
    (MOUNTAIN_FAR, 0.16, 0.08),
    (MOUNTAIN_BACK, 0.16, 0.07),
    (MOUNTAIN, 0.2, 0.08),
)
# Móða milli fjallalaga: (efri y, neðri y, mest alpha) í sjóndeildarlit.
HAZE_BANDS = ((340, 560, 70), (400, 620, 40))
# Snjóskafl kringum hellinn: ljós á snjónum dofnar með fjarlægð.
DRIFT_HALF_W = 290
DRIFT_HEIGHT = 8
DRIFT_COLOR = mix(PALETTE["k"], PALETTE["s"], 0.3)
DRIFT_WARM = COLORS["lamp"]
DRIFT_WARM_REACH = 150         # hlýja ljósið nær svona langt út frá opinu (px)
# Sólarbjarmi í hellismunnanum: púlsar hægt.
SUN_PULSE_S = 3.6
SUN_PULSE_MIN = 0.55
SUN_GLOW_RADIUS = 150
SUN_GLOW_STEPS = 18
SUN_GLOW_MAX_ALPHA = 90
SUN_CORE_RADIUS = 22
SUN_CORE_COLOR = PALETTE["Y"]
# Titill: bjarmi, púls og skraut undir.
TITLE_GLOW_COLOR = COLORS["lamp"]
TITLE_GLOW_PULSE_S = 4.8
TITLE_GLOW_MIN = 0.55
# v3 · V13: merki leiksins (grid `logo_solhvorf`, content/packs/v13_ui.py) teiknað ×8 á
# L["title"]["pos"] í stað texta; þrepaður bjarmi á bak við stafina, aldrei ofan á þeim.
LOGO_SPRITE = "logo_solhvorf"
LOGO_SCALE = 8
LOGO_GLOW_CELL = 4                 # bjarminn vex í hálfum pixlum merkisins …
LOGO_GLOW_STEPS = (4, 8, 12)       # … þrjú þrep út frá stöfunum (px)
ORNAMENT_Y = 214
ORNAMENT_HALF_W = 210
ORNAMENT_COLOR = COLORS["focus"]
ORNAMENT_FADE = 0.85           # endar línunnar blandast við himininn
ORNAMENT_SEGMENTS = 10
# Sólarmerki í miðju (2 px pixlar, (dálkur, röð) frá miðju): tígull og geislar.
SUN_MARK_BODY = ((0, -2), (-1, -1), (0, -1), (1, -1), (-2, 0), (-1, 0), (0, 0), (1, 0),
                 (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2))
SUN_MARK_RAYS = ((0, -4), (0, 4), (-4, 0), (4, 0), (-3, -3), (3, -3), (-3, 3), (3, 3))
SUN_MARK_CORE = PALETTE["Y"]
END_DIAMOND = ((0, -1), (-1, 0), (0, 0), (1, 0), (0, 1))
STORY_FADE_MS = 350
# Hnapparnir koma inn neðan frá, hver á eftir öðrum (aðeins myndin).
INTRO_DELAY_MS = 100
INTRO_STAGGER_MS = 70
INTRO_SLIDE_MS = 280
INTRO_DY = 36

# ── V48 ── útgáfutextinn neðst til vinstri: „v3.0.0 · [F1] Um leikinn“; smellur opnar
# „Um leikinn“ (ramminn stækkaður um VERSION_HIT_PAD px, svo smái textinn hitti).
VERSION_SEP = " · "
VERSION_HIT_PAD = 8

_LAYERS = {}                   # stærð → teiknuð lög (sameiginleg öllum valmyndum)


def _lerp_color(a, b, t):
    ca, cb = pygame.Color(a), pygame.Color(b)
    return ca.lerp(cb, max(0.0, min(1.0, t)))


def draw_mountains(surf):
    """Fjöllin: fjarlægur hryggur og fjallið sjálft sem skuggamynd (líka á sigurskjá)."""
    w, h = surf.get_size()
    pygame.draw.polygon(surf, pygame.Color(MOUNTAIN_BACK_COLOR),
                        list(MOUNTAIN_BACK) + [(w, h), (0, h)])
    pygame.draw.polygon(surf, pygame.Color(MOUNTAIN_COLOR),
                        list(MOUNTAIN) + [(w, h), (0, h)])
    pygame.draw.lines(surf, pygame.Color(MOUNTAIN_RIDGE_COLOR), False, MOUNTAIN, 2)


def _ridge_y(points, x):
    """y fjallsbrúnar (línuleg brúun milli punkta) í x."""
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / max(1, x1 - x0)
    return points[-1][1] if x > points[-1][0] else points[0][1]


def _sky(surf):
    w, h = surf.get_size()
    for y in range(h):
        c = _lerp_color(COLORS["bg"], SKY_HORIZON_COLOR, (y / h) * SKY_HORIZON_MIX)
        pygame.draw.line(surf, c, (0, y), (w - 1, y))


def _sky_color(y, h):
    return _lerp_color(COLORS["bg"], SKY_HORIZON_COLOR, (y / h) * SKY_HORIZON_MIX)


def _snow_caps(surf, points, base, lit_mix, shade_mix):
    """Snjór á efstu tindum lagsins: 2 px dálkar frá brún niður að óreglulegri línu."""
    lit = mix(base, PALETTE["s"], lit_mix)
    shade = mix(base, PALETTE["s"], shade_mix)
    w = surf.get_width()
    top = min(y for _, y in points)
    for x in range(0, w, PX):
        ridge = _ridge_y(points, x + PX / 2)
        k = 1.0 - (ridge - top) / SNOW_CAP_RANGE
        if k <= 0:
            continue
        jag = SNOW_CAP_JAG * (0.5 + 0.5 * math.sin(x * 0.11) * math.sin(x * 0.037 + 1.0))
        depth = int((SNOW_CAP_DEPTH * k - jag) // PX) * PX
        if depth <= 0:
            continue
        slope = _ridge_y(points, x + PX) - _ridge_y(points, x)
        color = shade if slope > 0 else lit       # tunglið skín frá vinstri
        y0 = int(math.ceil(ridge / PX)) * PX
        surf.fill(color, (x, y0, PX, depth))


def _haze(surf):
    w = surf.get_width()
    c = pygame.Color(SKY_HORIZON_COLOR)
    for y0, y1, amax in HAZE_BANDS:
        layer = pygame.Surface((w, y1 - y0), pygame.SRCALPHA)
        for y in range(y1 - y0):
            t = y / max(1, y1 - y0 - 1)
            a = int(amax * math.sin(math.pi * t) ** 1.5)
            layer.fill((c.r, c.g, c.b, a), (0, y, w, 1))
        surf.blit(layer, (0, y0))


def _cave(surf, glow_alpha=CAVE_GLOW_MAX_ALPHA):
    w, h = surf.get_size()
    cx, cy = CAVE_CENTER
    cw, ch = CAVE_SIZE
    ground_y = cy + ch // 2
    glow = pygame.Surface((w, h), pygame.SRCALPHA)
    for i in range(CAVE_GLOW_STEPS):
        t = i / (CAVE_GLOW_STEPS - 1)
        radius = int(CAVE_GLOW_RADIUS * (1.0 - t)) + 1
        c = _lerp_color(CAVE_GLOW_OUTER, CAVE_GLOW_INNER, t)
        a = int(glow_alpha * t ** CAVE_GLOW_FALLOFF)
        pygame.draw.circle(glow, (c.r, c.g, c.b, a), (cx, ground_y), radius)
    surf.blit(glow, (0, 0))
    arch = pygame.Rect(0, 0, cw, ch * 2)
    arch.midtop = (cx, ground_y - ch)
    inner = arch.inflate(-cw // 3, -ch // 2)
    inner.bottom = arch.bottom
    surf.set_clip((0, 0, w, ground_y))   # neðri helmingur bogans er í jörðinni
    pygame.draw.ellipse(surf, pygame.Color(CAVE_COLOR), arch)
    pygame.draw.ellipse(surf, pygame.Color(CAVE_INNER_COLOR), inner)
    surf.set_clip(None)
    pygame.draw.line(surf, pygame.Color(CAVE_GROUND_COLOR),
                     (cx - CAVE_GLOW_RADIUS // 2, ground_y),
                     (cx + CAVE_GLOW_RADIUS // 2, ground_y), 2)


def _drift(surf):
    """Snjóskafl kringum hellismunnann; hlýtt ljós á snjónum næst opinu."""
    cx, cy = CAVE_CENTER
    ground_y = cy + CAVE_SIZE[1] // 2
    gap = CAVE_GLOW_RADIUS // 2
    for x in range(cx - DRIFT_HALF_W, cx + DRIFT_HALF_W, PX):
        d = abs(x - cx)
        if d < gap:
            continue                    # opið sjálft og glóðarlínan
        k = 1.0 - (d - gap) / (DRIFT_HALF_W - gap)
        bump = 0.5 + 0.5 * math.sin(x * 0.05) * math.sin(x * 0.017 + 0.8)
        hgt = int(DRIFT_HEIGHT * k ** 0.5 * (0.35 + 0.65 * bump) / PX) * PX
        if hgt <= 0:
            continue
        warm = max(0.0, 1.0 - (d - gap) / DRIFT_WARM_REACH) ** 1.5
        top = mix(DRIFT_COLOR, DRIFT_WARM, 0.8 * warm)
        body = mix(top, PALETTE["k"], 0.55)
        surf.fill(body, (x, ground_y - hgt + PX, PX, hgt - PX))
        surf.fill(top, (x, ground_y - hgt, PX, PX))


def _build_static(size):
    """Kyrri hluti bakgrunnsins (ógegnsær): himinn, fjöll, móða, hellir, skafl."""
    w, h = size
    surf = pygame.Surface(size)
    _sky(surf)
    far = _sky_color(MOUNTAIN_FAR_Y, h).lerp(pygame.Color(PALETTE["s"]), MOUNTAIN_FAR_LIFT)
    pygame.draw.polygon(surf, far, list(MOUNTAIN_FAR) + [(w, h), (0, h)])
    _snow_caps(surf, MOUNTAIN_FAR, far, *SNOW_CAPS[0][1:])
    _haze(surf)
    pygame.draw.polygon(surf, pygame.Color(MOUNTAIN_BACK_COLOR),
                        list(MOUNTAIN_BACK) + [(w, h), (0, h)])
    _snow_caps(surf, MOUNTAIN_BACK, MOUNTAIN_BACK_COLOR, *SNOW_CAPS[1][1:])
    haze = pygame.Surface((w, h), pygame.SRCALPHA)
    _haze(haze)
    surf.blit(haze, (0, 60))           # móða í dölum fremri fjallanna
    pygame.draw.polygon(surf, pygame.Color(MOUNTAIN_COLOR),
                        list(MOUNTAIN) + [(w, h), (0, h)])
    _snow_caps(surf, MOUNTAIN, MOUNTAIN_COLOR, *SNOW_CAPS[2][1:])
    pygame.draw.lines(surf, pygame.Color(MOUNTAIN_RIDGE_COLOR), False, MOUNTAIN, 2)
    _cave(surf)
    _drift(surf)
    return surf


def _aurora_band(w, color, base_y, amp, wavelength, phase, thick, alpha):
    """Eitt norðurljósatjald, lotubundið í `wavelength`: (mynd, efri y)."""
    c = pygame.Color(color)
    hem = mix(c, PALETTE["W"], AURORA_HEM)
    reach = amp * (1.0 + sum(wt for _, wt, _ in AURORA_HARMONICS))
    grow_max = (AURORA_FADE_LAYERS - 1) * thick * AURORA_RISE // AURORA_FADE_LAYERS
    top = int(base_y - reach - grow_max) - PX
    height = int(2 * reach + grow_max + thick) + 2 * PX
    period = wavelength
    streaks = max(1, round(period / AURORA_STREAK_PX))
    surf = pygame.Surface((w + period, height), pygame.SRCALPHA)
    base_alpha = min(255, alpha * AURORA_ALPHA_BOOST)
    for x in range(0, w + period, AURORA_STEP_PX):
        k = 2 * math.pi * x / period + phase
        y = amp * math.sin(k)
        for mult, wt, ph in AURORA_HARMONICS:
            y += amp * wt * math.sin(mult * k + ph)
        y = int(base_y + y) - top
        s = 1.0 - AURORA_STREAK_DEPTH * (0.5 + 0.5 * math.sin(streaks * k * 1.0 + 0.7)
                                         * math.sin(2 * streaks * k + 1.9))
        for layer in reversed(range(AURORA_FADE_LAYERS)):
            grow = layer * thick * AURORA_RISE // AURORA_FADE_LAYERS
            a = int(base_alpha * s * (AURORA_FADE_LAYERS - layer) / AURORA_FADE_LAYERS)
            surf.fill((c.r, c.g, c.b, a), (x, y - grow, AURORA_STEP_PX, thick + grow))
        surf.fill((hem.r, hem.g, hem.b, int(base_alpha * s)),
                  (x, y + thick - PX, AURORA_STEP_PX, PX))
    return surf, top


def _stars(size):
    """[(x, y, stærð, litastig, lota, fasi)]: stjörnur sem fjöllin skyggja ekki á."""
    w, h = size
    rng = random.Random(STAR_SEED)
    out = []
    for _ in range(STAR_COUNT):
        x = rng.randrange(w)
        y = rng.randrange(int(h * STAR_MAX_Y))
        color = pygame.Color(rng.choice(STAR_COLORS))
        s = 2 if rng.random() < 0.15 else 1
        period = rng.uniform(*STAR_TWINKLE_S)
        phase = rng.uniform(0.0, 2 * math.pi)
        ridge = min(_ridge_y(MOUNTAIN_FAR, x), _ridge_y(MOUNTAIN_BACK, x),
                    _ridge_y(MOUNTAIN, x))
        if y + s > ridge - STAR_MOUNTAIN_PAD:
            continue
        sky = _sky_color(y, h)
        levels = [sky.lerp(color, STAR_MIN + (1 - STAR_MIN) * i / (STAR_LEVELS - 1))
                  for i in range(STAR_LEVELS)]
        out.append((x, y, s, levels, period, phase))
    return out


def _snow(size):
    """[(lag, x0, y0, hraði, vindur, sveifla, lota, fasi, stærð, litur)] snjókorna."""
    w, h = size
    rng = random.Random(SNOW_SEED)
    out = []
    for li, (n, s, speed, wind, sway, color, sky_mix) in enumerate(SNOW_LAYERS):
        for _ in range(n):
            y0 = rng.uniform(0, h)
            c = _sky_color(y0, h).lerp(pygame.Color(color), 1.0 - sky_mix)
            out.append((li, rng.uniform(0, w), y0, rng.uniform(*speed), wind,
                        rng.uniform(*sway), rng.uniform(*SNOW_SWAY_S),
                        rng.uniform(0, 2 * math.pi), s, c))
    return out


def _sun_glow():
    """Púlsandi bjarmi í hellismunnanum (SRCALPHA): (mynd, efra vinstra horn)."""
    r = SUN_GLOW_RADIUS
    surf = pygame.Surface((2 * r, 2 * r), pygame.SRCALPHA)
    for i in range(SUN_GLOW_STEPS):
        t = i / (SUN_GLOW_STEPS - 1)
        radius = int(r * (1.0 - t)) + 1
        c = _lerp_color(CAVE_GLOW_OUTER, CAVE_GLOW_INNER, t)
        pygame.draw.circle(surf, (c.r, c.g, c.b, int(SUN_GLOW_MAX_ALPHA * t ** 1.8)),
                           (r, r), radius)
    core = pygame.Color(SUN_CORE_COLOR)
    pygame.draw.circle(surf, (core.r, core.g, core.b, 200), (r, r), SUN_CORE_RADIUS)
    pygame.draw.circle(surf, (core.r, core.g, core.b, 255), (r, r), SUN_CORE_RADIUS - 6)
    cx, cy = CAVE_CENTER
    ground_y = cy + CAVE_SIZE[1] // 2
    # Neðri helmingurinn er í jörðinni: aðeins efri helmingurinn er geymdur.
    top = surf.subsurface((0, 0, 2 * r, r + PX)).copy()
    return top, (cx - r, ground_y - r)


def clear_layers():
    """Minni (bylgja 8): lög valmyndarinnar losuð þegar hún hættir (`exit`); næsta
    teikning smíðar þau aftur eins og í fyrsta sinn (sömu bæti)."""
    _LAYERS.clear()


def _layers(size):
    lay = _LAYERS.get(size)
    if lay is None:
        w, _ = size
        lay = {
            "static": _build_static(size),
            "aurora": [_aurora_band(w, *band) for band in AURORA_BANDS],
            "stars": _stars(size),
            "snow": _snow(size),
            "sun": _sun_glow(),
        }
        _LAYERS[size] = lay
    return lay


def build_background(size=WINDOW):
    """Bakgrunnurinn eins og hann er í upphafi (t = 0): kyrr mynd af öllum lögum."""
    surf = pygame.Surface(size)
    _draw_animated_background(surf, _layers(tuple(size)), 0.0)
    return surf


def _pulse(t, period, phase=0.0):
    return 0.5 + 0.5 * math.sin(2 * math.pi * t / period + phase)


def _fill_clipped(surf, bounds, color, rect):
    """── V48 (X27) ── surf.fill(color, rect) með rect klipptan á flötinn: venjulegt pygame
    fyllir of stórt svæði þegar x eða y er neikvætt (stjörnur og snjór við skjábrúnir).
    Á pygame-ce er útkoman bæti fyrir bæti sú sama."""
    r = pygame.Rect(rect)
    if r.x < 0 or r.y < 0 or r.right > bounds.right or r.bottom > bounds.bottom:
        r = r.clip(bounds)
        if not r.w or not r.h:
            return
    surf.fill(color, r)


def _draw_animated_background(surf, lay, t):
    w, h = surf.get_size()
    surf.blit(lay["static"], (0, 0))
    # Norðurljós: hliðrast og dofna og styrkjast.
    for i, (img, top) in enumerate(lay["aurora"]):
        period = AURORA_BANDS[i][3]
        off = int(t * AURORA_SCROLL[i]) % period
        p_s, p_ph = AURORA_PULSE[i]
        k = AURORA_PULSE_MIN + (1.0 - AURORA_PULSE_MIN) * _pulse(t, p_s, p_ph)
        img.set_alpha(int(255 * k))
        surf.blit(img, (0, top), (off, 0, w, img.get_height()))
    # Stjörnur sem tindra.
    bounds = surf.get_rect()
    last = STAR_LEVELS - 1
    for x, y, s, levels, period, phase in lay["stars"]:
        b = _pulse(t, period, phase)
        _fill_clipped(surf, bounds, levels[int(b * last + 0.5)], (x, y, s, s))
        if s > 1 and b > STAR_SPARKLE:
            c = levels[last // 2]
            _fill_clipped(surf, bounds, c, (x - 2, y, 2, s))
            _fill_clipped(surf, bounds, c, (x + s, y, 2, s))
            _fill_clipped(surf, bounds, c, (x, y - 2, s, 2))
            _fill_clipped(surf, bounds, c, (x, y + s, s, 2))
    _shooting_star(surf, t, h)
    # Sólin í hellismunnanum púlsar hægt.
    img, pos = lay["sun"]
    img.set_alpha(int(255 * (SUN_PULSE_MIN + (1 - SUN_PULSE_MIN) * _pulse(t, SUN_PULSE_S))))
    surf.blit(img, pos)
    # Snjór í tveimur lögum.
    cx, cy = CAVE_CENTER
    warm = pygame.Color(DRIFT_WARM)
    for li, x0, y0, speed, wind, sway, period, phase, s, c in lay["snow"]:
        y = (y0 + speed * t) % (h + 2 * s) - s
        x = (x0 + wind * t + sway * math.sin(2 * math.pi * t / period + phase)) % (w + 2 * s) - s
        x, y = int(x) // PX * PX, int(y) // PX * PX
        d2 = (x - cx) ** 2 + (y - cy) ** 2
        if d2 < SNOW_WARM_RADIUS ** 2:
            c = c.lerp(warm, 0.6 * (1.0 - math.sqrt(d2) / SNOW_WARM_RADIUS))
        _fill_clipped(surf, bounds, c, (x, y, s, s))


def _shooting_star(surf, t, h):
    n = int(t // SHOOT_EVERY_S)
    rng = random.Random(STAR_SEED * 31 + n)
    start = rng.uniform(0.3, SHOOT_EVERY_S - SHOOT_DURATION_S - 0.3)
    local = t - n * SHOOT_EVERY_S - start
    if not 0.0 <= local < SHOOT_DURATION_S:
        return
    x0 = rng.uniform(SHOOT_AREA[0], SHOOT_AREA[1])
    y0 = rng.uniform(SHOOT_AREA[2], SHOOT_AREA[3])
    ang = math.radians(rng.uniform(18, 34))
    dx = math.cos(ang) * (1 if rng.random() < 0.5 else -1)
    dy = math.sin(ang)
    life = local / SHOOT_DURATION_S
    head = (x0 + dx * SHOOT_SPEED * local, y0 + dy * SHOOT_SPEED * local)
    fade = min(1.0, (1.0 - life) * 3.0)          # dofnar síðasta þriðjunginn
    tail = SHOOT_TAIL * min(1.0, local * 6.0)
    color = pygame.Color(SHOOT_COLOR)
    for i in range(SHOOT_SEGMENTS):
        a = tail * i / SHOOT_SEGMENTS
        b = tail * (i + 1) / SHOOT_SEGMENTS
        p0 = (head[0] - dx * a, head[1] - dy * a)
        p1 = (head[0] - dx * b, head[1] - dy * b)
        k = fade * (1.0 - i / SHOOT_SEGMENTS)
        c = _sky_color(p0[1], h).lerp(color, max(0.0, min(1.0, k)))
        pygame.draw.line(surf, c, p0, p1, 2 if i < 2 else 1)


def _ease_out(k):
    return 1.0 - (1.0 - k) ** 3


def intro_offset(index, t_ms):
    """(dx, dy) myndar hnapps `index` t_ms eftir opnun; None áður en hann birtist."""
    start = INTRO_DELAY_MS + index * INTRO_STAGGER_MS
    if t_ms < start:
        return None
    k = min(1.0, (t_ms - start) / INTRO_SLIDE_MS)
    return (0, int(round(INTRO_DY * (1.0 - _ease_out(k)) / PX)) * PX)


def story_alpha(ms_in_line):
    """Gegnsæi sögulínunnar: dofnar inn í byrjun og út í lok hverrar línu."""
    k = min(ms_in_line / STORY_FADE_MS, (STORY_LINE_MS - ms_in_line) / STORY_FADE_MS, 1.0)
    return max(0, min(255, int(255 * k)))


def _title_ornament(w):
    """Skraut undir titlinum: lína sem dofnar út, sólarmerki í miðju og tíglar í endum."""
    height = 12 * PX
    surf = pygame.Surface((2 * ORNAMENT_HALF_W + 8 * PX, height), pygame.SRCALPHA)
    cx, cy = surf.get_width() // 2, height // 2
    gold = pygame.Color(ORNAMENT_COLOR)
    seg = ORNAMENT_HALF_W / ORNAMENT_SEGMENTS
    for i in range(ORNAMENT_SEGMENTS):
        a = int(255 * (1.0 - ORNAMENT_FADE * i / ORNAMENT_SEGMENTS))
        x0 = int(seg * i) // PX * PX
        x1 = int(seg * (i + 1)) // PX * PX
        for sign in (-1, 1):
            xa = cx + x0 if sign > 0 else cx - x1
            surf.fill((gold.r, gold.g, gold.b, a), (xa, cy - 1, x1 - x0, PX))
    clear = 7 * PX                         # bil við sólarmerkið
    surf.fill((0, 0, 0, 0), (cx - clear, cy - 1, 2 * clear, PX))
    core = pygame.Color(SUN_MARK_CORE)
    for col, row in SUN_MARK_BODY:
        surf.fill(gold, (cx + col * PX - 1, cy + row * PX - 1, PX, PX))
    surf.fill(core, (cx - 1, cy - 1, PX, PX))
    for col, row in SUN_MARK_RAYS:
        surf.fill(gold, (cx + col * PX - 1, cy + row * PX - 1, PX, PX))
    for ex in (cx - ORNAMENT_HALF_W - 2 * PX, cx + ORNAMENT_HALF_W + 2 * PX):
        for col, row in END_DIAMOND:
            surf.fill((gold.r, gold.g, gold.b, 150),
                      (ex + col * PX - 1, cy + row * PX - 1, PX, PX))
    return surf


def logo_layers(assets):
    """(bjarmi, merki): merkið `logo_solhvorf` ×LOGO_SCALE og þrepaður bjarmi þess í
    TITLE_GLOW_COLOR, tvær myndir af sömu stærð (merkið í (pad, pad)). Kallandinn
    teiknar bjarmann fyrst og merkið ofan á."""
    base = assets.sprite(LOGO_SPRITE, outline=False)
    w, h = base.get_size()
    logo = pygame.transform.scale(base, (w * LOGO_SCALE, h * LOGO_SCALE))
    pad = LOGO_GLOW_STEPS[-1]
    glow = stepped_glow(logo, TITLE_GLOW_COLOR, pad, steps=LOGO_GLOW_STEPS,
                        cell=LOGO_GLOW_CELL)
    text = pygame.Surface(glow.get_size(), pygame.SRCALPHA)
    text.fill((0, 0, 0, 0))
    text.blit(logo, (pad, pad))
    return glow, text


class MainMenuState(GameState):
    def __init__(self, game=None):
        super().__init__(game)
        self.buttons = []
        self.story_ms = 0.0
        self.time_s = 0.0
        self._mouse = None
        self._layers = None
        self._title = None              # (bjarmi, texti, staður, skraut, staður skrauts)
        self._story_imgs = {}
        self._story_lines = None        # ── V36 ──
        self._version_text = None       # ── V48 ──
        self._version_rect = None

    @property
    def story_index(self):
        return int(self.story_ms // STORY_LINE_MS) % len(self.story_lines())

    def story_lines(self):
        """── V36 ── sögulínurnar: STORY, og STORY_AFTER á eftir þegar story.year ≥ 1
        (meta/story.story_lines); reiknað einu sinni í enter."""
        if self._story_lines is None:
            from ..meta import story
            self._story_lines = story.story_lines(getattr(self.game, "save_data", None))
        return self._story_lines

    def enter(self, **kwargs):
        M = strings.MENU
        self.buttons = [
            Button(L["btn_play"]["rect"], M["play"], self._play),
            Button(L["btn_ach"]["rect"], M["achievements"], self._achievements),
            Button(L["btn_stats"]["rect"], M["stats"], self._stats),
            Button(L["btn_settings"]["rect"], M["settings"], self._settings),
            Button(L["btn_quit"]["rect"], M["quit"], self._quit),
        ]
        focus_first(self.buttons)
        self.story_ms = 0.0
        self.time_s = 0.0
        self._story_lines = None        # ── V36 ── árin: lesið úr vistuninni
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        audio = getattr(self.game, "audio", None)
        if audio is not None:
            audio.set_music(None)       # aðalvalmyndin er án dróns
            audio.set_track("valmynd")  # ── V15 ── leiðarstefið

    def exit(self):
        """Minni (bylgja 8): lögin lifa ekki meðan valmyndin er ekki virk."""
        self._layers = None
        clear_layers()

    # ── Aðgerðir ──────────────────────────────────
    def _play(self):
        self.game.open_hub()            # „Byrja“ → baðstofan (kafli 21)

    def _achievements(self):
        from .achievements import AchievementsState
        self.game.stack.push(AchievementsState(self.game))

    def _stats(self):
        from .stats import StatsState
        self.game.stack.push(StatsState(self.game))

    def _settings(self):
        from .settings import SettingsState
        self.game.stack.push(SettingsState(self.game))

    def _quit(self):
        self.game.quit()

    def _about(self):
        """── V48 ── „Um leikinn“ (F1 eða smellur á útgáfutextann)."""
        from .about import AboutState
        self.game.stack.push(AboutState(self.game))

    # ── V48 ── útgáfutextinn: „v3.0.0 · [F1] Um leikinn“ og rammi hans (smellur)
    def version_text(self):
        if self._version_text is None:
            from .about import about_texts
            self._version_text = (strings.MENU["version"].format(v=VERSION) + VERSION_SEP
                                  + about_texts()["menu_hint"])
        return self._version_text

    def version_rect(self):
        if self._version_rect is None:
            spec = L["version"]
            size = self.game.assets.font(spec["size"]).size(self.version_text())
            self._version_rect = anchored_rect(size, spec["pos"], spec.get("align", "center"))
        return self._version_rect

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        self._mouse = button_list_input(self.buttons, inp, self._mouse, game=self.game)
        if self.game is None or self.game.stack.top is not self:
            return                      # hnappur opnaði annan skjá
        if inp.pressed("about") or (
                inp.pressed("primary")
                and self.version_rect().inflate(VERSION_HIT_PAD, VERSION_HIT_PAD)
                .collidepoint(inp.mouse_pos)):
            play_ui(self.game, UI_SELECT)
            self._about()

    def update(self, dt):
        self.story_ms += dt * 1000.0
        self.time_s += dt

    # ── Teikning ──────────────────────────────────
    def _title_layers(self, assets):
        if self._title is None:
            spec = L["title"]
            glow, text = logo_layers(assets)
            pos = anchored_rect(text.get_size(), spec["pos"]).topleft
            orn = _title_ornament(WINDOW[0])
            orn_pos = orn.get_rect(center=(spec["pos"][0], ORNAMENT_Y)).topleft
            self._title = (glow, text, pos, orn, orn_pos)
        return self._title

    def _story_img(self, assets, index):
        text = self.story_lines()[index]
        img = self._story_imgs.get(text)            # ── V36 ── lykill: textinn (árin)
        if img is None:
            spec = L["story"]
            img = assets.font(spec["size"]).render(text, True, pygame.Color(UI["text"]))
            img = img.copy()            # V13: set_alpha að neðan; myndin úr letrinu er sameiginleg
            self._story_imgs[text] = img
        return img

    def draw(self, surf, alpha):
        if self._layers is None:
            self._layers = _layers(surf.get_size())
        t = self.time_s
        _draw_animated_background(surf, self._layers, t)
        assets = self.game.assets
        glow, text, pos, orn, orn_pos = self._title_layers(assets)
        glow.set_alpha(int(255 * (TITLE_GLOW_MIN + (1 - TITLE_GLOW_MIN)
                                  * _pulse(t, TITLE_GLOW_PULSE_S))))
        surf.blit(glow, pos)
        surf.blit(text, pos)
        surf.blit(orn, orn_pos)
        idx = self.story_index
        story = self._story_img(assets, idx)
        story.set_alpha(story_alpha(self.story_ms - (self.story_ms // STORY_LINE_MS)
                                    * STORY_LINE_MS))
        surf.blit(story, anchored_rect(story.get_size(), L["story"]["pos"]))
        t_ms = t * 1000.0
        for i, b in enumerate(self.buttons):
            off = intro_offset(i, t_ms)
            if off is not None:
                b.draw(surf, assets, off)
        draw_text_spec(surf, assets, strings.MENU["silver"].format(n=self.game.meta.silver),
                       L["silver"], COLORS["silver"])
        draw_text_spec(surf, assets, self.version_text(), L["version"], UI["text_dim"])
