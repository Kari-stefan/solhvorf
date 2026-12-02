"""HubState: baðstofan (kafli 6, 14 og 21; áfangi 2 · P05).

Lítið herbergi (HUB["size_tiles"], 1 tile af vegg allt í kring) þar sem Sunna
gengur milli Ömmu (spjaldið „Amma prjónar“), vopnakistunnar (spjaldið
„Vopnakistan“) og dyranna út í nóttina (`game.start_run()`). Eldurinn logar
og lýsir herbergið. Ekki overlay; spjöldin eru hluti af HubState.

Sunna gengur og Dash-ar eins og í runi en hefur ekkert vopn, Blossi gerir
ekkert og lýsið brennur ekki (kafli 8: ekki á valskjám). Kaup vistast strax
(`purchase` → Game.save); val á vopni vistast strax (`game.save()`).

P05: baðstofan er íslensk baðstofa um 1800. Kyrrstætt efni (timburgólf,
þiljaðir veggir, húsbúnaður) er teiknað einu sinni í `HubRoom`; flíkur Ömmu og
vopnin á rekkanum bætast ofan á þá mynd þegar vistunin breytist. Per ramma er
aðeins teiknað það sem hreyfist (eldur, Amma, köttur, hnykill, norðurljós,
snjókorn og glit). Allt hreyfist eftir uppsöfnuðum tíma (dt), ekki veggklukku.
Húsbúnaðurinn er aðeins útlit: enginn árekstur, svo gönguleiðir eru óbreyttar.

v3 · V21: `HubState(game, features=None)` hýsir einingar `solhvorf/hub_features/`
(HubFeature): hlutir þeirra bætast í props, `room_key()` í HubRoom.progress_key(),
`bake_room` á kyrrstæðu myndina, ljós, uppfærsla, teiknilögin, `draw_screen` og eigin
spjald (`hub.open_panel(panel_id)`, Esc lokar). Án eininga er allt óbreytt.

v3 · V46: baðstofan er ekki lengur eyja í svörtu. Svarta svæðið umhverfis herbergið fær
torfvegg (strengir og klömbruhleðsla) og timburþil ofan við norðurvegginn út að jöðrum
skjás, í tveimur litum (SURROUND_COLORS), með sömu dekkingu út að jöðrum og bergmassinn
(addons/void.py). Myndin er bökuð einu sinni (sameiginleg, eftir stöðu myndavélar) og lögð
ADD á emissive-lagið utan við mynd herbergisins, þar sem heimurinn er svartur. Heimshnit
herbergisins og hlutanna breytast ekki.

v3 · V28: sjö vopn. Vopnakistan sýnir fjórar línur í sömu hnitum og áður
(`weapon_row_rect(i)` er rammi SÝNILEGRAR línu i = 0–3) og skrunar (`weapon_scroll`) svo
fókusinn sjáist; W/S og músarhjólið færa fókusinn, ▲ og ▼ sjást þegar meira er til.
`weapon_row_at(index)` er rammi vopns númer index á skjánum (None ef það er utan sýnar).
Rekkinn: fyrstu fjögur vopnin á RACK_Y (RACK_CENTERS), næstu þrjú á RACK_Y + RACK_ROW2_DY
(RACK_CENTERS_2) á annarri hillu.
"""

import math
import random

import pygame
from pygame.math import Vector2

from .. import content, hub_features, strings
from ..config import COLORS, GARMENTS, HUB, LAMP, PALETTE, TILE, UI, WEAPONS, WINDOW
from ..core.camera import Camera
from ..core.input import BUFFERED_ACTIONS
from ..entities.entity import Entity
from ..entities.player import Player
from ..entities.props import Brazier, Npc, Prop
from ..render.lighting import LightMap
from ..render.particles import ParticleSystem
from ..sprites import EXTRA_SPRITES
from ..ui import layout
from ..ui.layout import HUD as HUD_L, HUD_SPRITE_SCALE, HUD_TEXT_GAP
from ..ui.widgets import (UI_BACK, UI_MOVE, UI_SELECT, CloseButton, close_requested, draw_panel,
                          draw_text, draw_text_spec, mix, play_ui)
from ..world.floor import T_DOOR, T_FLOOR, Floor
from .achievements import (Chrome, hash01, notched, notched_ring, scaled, silhouette, soft_glow,
                           trimmed)
from .base import GameState
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

content.ensure_loaded()         # ── V28 ── WEAPON_ORDER les vopn efnispakka
LA = layout.AMMA
LW = layout.WEAPON_CHEST
GARMENT_ORDER = tuple(GARMENTS)          # vettlingar, hufa, skor, sokkar, trefill, peysa
WEAPON_ORDER = tuple(WEAPONS)            # atgeir, sax, slongva, stafur (V28: + þrjú)
WALL_TILES = 1                           # 1 tile af vegg allt í kring

# ── Útlit baðstofunnar (PALETTE, kafli 15; ekki spilunartölur) ──
HUB_FLOOR = PALETTE["n"]                 # #7A4E2D
HUB_FLOOR2 = PALETTE["N"]                # #4A2F1D
HUB_WALL = PALETTE["T"]                  # #9A7848
HUB_EDGE = PALETTE["N"]
HUB_AMBIENT = (58, 46, 42)               # hlýtt og dimmt; hornin dökk, eldurinn lýsir
HEARTH_LIGHT_MULT = 2.0                  # eldurinn lýsir mest allt herbergið
HEARTH_FLAME_OFFSET = (0, -10)           # glóðin stígur úr loganum
LAMP_EMBER_OFFSET = (4, -3)              # lampinn í hendi Sunnu (eins og í runi)
PARTICLE_SEED = 0xBAD5                   # agnir eldsins og lampans
NO_PANEL = None

# ── P05: herbergið (heimshnit í px; gólfið er x 16..304, y 16..176) ──
ROOM_PAD = (8, 26, 8, 8)                 # myndin nær út fyrir herbergið: vinstri, efst, hægri, neðst
FACE_TOP = -16                           # framhlið norðurveggjar: y -16..16
CAP_TOP = -24                            # veggbrún ofan á norðurveggnum
TURF_PX = 6                              # torf utan við veggina
PLANK_H = 6                              # fjöl: 5 px viður + 1 px samskeyti
PLANK_SEG = (56, 120)                     # lengd fjalar (min, max)
PANEL_W = 6                              # þil á norðurvegg
POSTS = (60, 112, 216, 282)              # stoðir á norðurvegg (x)
POST_W = 4
BEAM_H = 4                               # biti efst á framhlið
BASEBOARD_H = 3
ROOM_SEED = 0x5B0F                       # fjalir, kvistir og þil (fast)
SHADOW_NORTH = (110, 85, 60, 40, 22, 10) # skuggi á gólfi undir norðurvegg (alpha per px-röð)
SHADOW_SIDE = (80, 50, 26, 10)           # skuggi við hliðarveggi
FURNITURE_SHADOW = (1, 2, 70)            # skuggi húsgagna: dx, dy, alpha
# ── V46 ── umgjörð baðstofunnar (svarta svæðið umhverfis herbergið)
SURROUND_COLORS = ((24, 19, 13), (18, 14, 10))     # torf/timbur og rifur
SURROUND_MARGIN = 8                      # px utan sýnar (hristingur) sem bakast með
SURROUND_ROW = 6                         # hæð torfstrengs (px)
SURROUND_BLOCK = (8, 15)                 # lengd torfhnauss (min, max)
SURROUND_BOARD = 6                       # breidd fjalar í þilinu (px)
SURROUND_SEED = 0x7055
_SURROUND = {}                           # (x, y, w, h) bökunarinnar -> Surface (ein)

SHELF_POS = (22, -13)
WINDOW_POS = (82, -14)
LINE_X = (117, 158)                      # þvottasnúra milli stoðar og dyra
LINE_Y = -9
LINE_SLOTS = (119, 125, 131, 137, 143, 149)
DOOR_POS = (158, -14)
PEG_SLOTS = (180, 186, 192, 198, 204, 210)
PEG_Y = -10
RACK_X = (221, 279)
RACK_Y = -12
RACK_CENTERS = (228, 242, 256, 270)      # vopnin fjögur (miðjur), yfir vopnakistunni
RACK_ROW2_DY = 14                        # ── V28 ── önnur hilla: vopn 5–7
RACK_CENTERS_2 = (235, 249, 263)


def rack_slot(i):
    """── V28 ── (miðja x, y efstu brúnar hillu) vopns númer i á rekkanum, eða None."""
    if i < len(RACK_CENTERS):
        return RACK_CENTERS[i], RACK_Y
    j = i - len(RACK_CENTERS)
    if j < len(RACK_CENTERS_2):
        return RACK_CENTERS_2[j], RACK_Y + RACK_ROW2_DY
    return None
ROKKUR_POS = (19, 17)
KISTILL_POS = (84, 17)                   # máluð kista undir glugganum (skraut)
SHOE_SLOTS = (181, 191, 201)
SHOE_Y = 19
BASKET_POS = (42, 72)
BED_W_POS = ((18, 90), (18, 132))        # rekkjur við vesturvegg
BED_E_POS = (285, 128)                   # rekkja við austurvegg
SHEEPSKIN_POS = (40, 114)
TABLE_POS = (279, 84)
ASKUR_POS = (283, 86)
CANDLE_POS = (296, 85)                   # kertið á borðinu (stjakinn); loginn fyrir ofan
STOOL_POS = ((268, 90), (285, 100))
BUCKET_POS = (290, 22)
BENCH_POS = (36, 166)
CHURN_POS = (290, 160)
HEARTH_SLAB = (168, 106, 27, 13)          # hellur undir hlóðunum: miðja, hálfásar
FIREWOOD_POS = (186, 104)
CAT_POS = (134, 105)
RUG_RECT = (134, 124, 68, 22)
PEYSA_POS = ((19, 108), (287, 144))      # lv 1 á vesturrekkju, lv 2 á austurrekkju
AMMA_CHAIR_BOTTOM = 14                   # neðri brún stólsins miðað við pos.y Ömmu
YARN_POS = (58, 84)                      # hnykillinn á gólfinu hjá Ömmu
YARN_ROLL_PX = 2
YARN_ROLL_MS = 2600
YARN_HAND = (-3, 3)                      # þráðurinn fer í hendur Ömmu (miðað við pos)

# Hreyfing (ms)
AMMA_KNIT_MS = 130
AMMA_KNIT_SEQ = (0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 1, 2, 3, 0, 0, 0, 0, 0)
AMMA_UP_MS = 300
FLAME_MS = 95
FLICKER_MS = (110, 70)                   # tvö ljós eldsins skipta um styrk á þessum fresti
FLICKER_PX = (5, 4)                      # mest ± px í radíus
HEARTH_CORE_RADIUS = 46
HEARTH_CORE_COLOR = (255, 120, 50)
HEARTH_FLAME_BOTTOM = 4                  # neðri brún logans miðað við pos.y eldstæðis
CAT_BREATH_MS = (1500, 1100)             # út, inn
CAT_TAIL_EVERY_MS = 5300
CAT_TAIL_MS = 350
AURORA_FRAMES = 48
AURORA_FRAME_MS = 150
SNOW_FLAKES = 7
SNOW_DIST = 24                           # snjókorn fjúka svona langt inn frá dyrunum
SNOW_COLOR = (150, 175, 210)
DOOR_LEAK_COLOR = (40, 62, 96)
GLOW_LEVELS = 4                          # birtustig glóðar undir hlutunum þremur
GLOW_PULSE_MS = 2400
GLOW_SIZE = (28, 10)
GLOW_COLORS = {"amma": (46, 32, 14), "chest": (52, 40, 10), "door": (26, 42, 78)}
# ── V20 ── Amma glóir bjartar (×1,5) í baðstofunni þegar silfrið dugar fyrir næstu kaupum
GLOW_COLORS_V20 = {"amma_rich": tuple(min(255, round(c * 1.5)) for c in GLOW_COLORS["amma"])}
GLOW_NEAR_MULT = 1.6                     # bjartara þegar Sunna stendur við hlutinn
CHEST_GLINT_EVERY_MS = 1900
CHEST_GLINT_MS = 360
CHEST_LOCK = (0, 1)                      # lásinn miðað við pos kistunnar
WEAPON_GLOW = (96, 76, 24)
CANDLE_LIGHT = (30, (210, 150, 90))
CHEST_LIGHT = ((248, 70), 30, (120, 96, 52))   # vopnakistan sést í rökkrinu
AMMA_LIGHT = ((76, 70), 44, (110, 92, 66))   # bjarmi eldsins á Ömmu og prjónunum
WINDOW_LIGHT = ((95, 20), 54, (60, 88, 135))
DOOR_LIGHT = ((168, 24), 34, (50, 72, 120))
WINDOW_PATCH = (88, 17, 26, 14)          # kalt ljós frá glugganum á gólfinu (emissive)
WINDOW_PATCH_COLOR = (14, 22, 34)


AMMA_KNIT_FRAMES = ("hub_amma_k0", "hub_amma_k1", "hub_amma_k2", "hub_amma_k3")
AMMA_UP_FRAMES = ("hub_amma_u0", "hub_amma_u1")
FLAME_FRAMES = ("hub_eldur_0", "hub_eldur_1", "hub_eldur_2", "hub_eldur_3")
CAT_FRAMES = ("hub_kottur_0", "hub_kottur_1", "hub_kottur_2")
YARN_FRAMES = ("hub_hnykill_0", "hub_hnykill_1")
# Flíkur: (flík, sprite, staðir fyrir level 1..n)
LINE_ITEMS = (("sokkar", "hub_sokkur"), ("vettlingar", "hub_vettlingur"))
PEG_ITEMS = (("hufa", "hub_hufa"), ("trefill", "hub_trefill"))
PEYSA_SPRITES = ("hub_peysa", "hub_peysa_b")

# ── P25: spjöldin tvö (aðeins útlit) ──────────────
PX = 2
P25_FRESH_MS = 60                        # spjald ekki teiknað í svona langan tíma: nýopnað
P25_TITLE_GLOW = PALETTE["o"]            # hlýr bjarmi titils (eldurinn)
P25_COIN_SCALE = 2
P25_COIN_GAP = 6
P25_DIM_TINT = (150, 150, 160)
P25_SHADOW_SIZE = (150, 22)
# Amma stór vinstra megin við listann (x < 240), í stólnum, í bjarma eldsins.
AMMA_ART_SCALE = 7
AMMA_ART_X = 118
AMMA_ART_BOTTOM = 548
AMMA_IN_CHAIR = (2, 2)                   # Amma (með útlínu) í stólnum, eins og í herberginu
AMMA_HANDS = (12, 14)                    # hendurnar í samsettu myndinni (reitir)
AMMA_FIRE_POS = (60, 520)
AMMA_FIRE_COLOR = PALETTE["o"]
AMMA_FIRE_RADIUS = 190
AMMA_FIRE_ALPHA = 120
AMMA_YARN_X = 212
AMMA_YARN_ROLL = 6
AMMA_YARN_SCALE = 5
AMMA_YARN_FRAME_MS = 420
AMMA_THREAD = PALETTE["r"]
AMMA_THREAD_SAG = 18
GARMENT_SPRITES = {"vettlingar": "hub_vettlingur", "hufa": "hub_hufa", "skor": "hub_skor",
                   "sokkar": "hub_sokkur", "trefill": "hub_trefill", "peysa": "hub_peysa"}
GARMENT_BOX_DX = 12                      # mynd flíkurinnar: dx 12..56 í línunni
GARMENT_ICON_BOX = 44
GARMENT_NAME_DX = 68                     # heitið færist úr dx 20 (myndin vinstra megin)
GARMENT_EFFECT_DX = 236                  # og áhrifin úr dx 200
GARMENT_GLOW_COLOR = PALETTE["o"]
GARMENT_GLOW_RADIUS = 30
GARMENT_GLOW_ALPHA = 150
GARMENT_PULSE_MS = 1800
GARMENT_BOB = 3
STITCH_CELLS = ("X.....X", "XX...XX", ".XX.XX.", "..XXX..", "...X...")
STITCH_FILL = COLORS["focus"]
STITCH_HI = PALETTE["Y"]
STITCH_EDGE = PALETTE["o"]
STITCH_EMPTY = mix(UI["text_dim"], UI["panel"], 0.5)
CHECK_DY = (0, 1, 2, 1, 0, -1, -2)       # hak (✓) í 2 px pixlum
CHECK_W = len(CHECK_DY) * PX
KNIT_YARN_MS = 420                       # garnið rennur að nýju lykkjunni …
KNIT_ANIM_MS = 720                       # … og hún sprettur inn; svo ekkert eftir
KNIT_FLASH_MS = 320
KNIT_FLASH_ALPHA = 70
KNIT_FLASH_COLOR = PALETTE["Y"]
KNIT_WAVE = 3
KNIT_LOW_DY = 9                          # þráðurinn: 9 px fyrir ofan neðri brún línunnar
KNIT_RISE_POW = 6
KNIT_POP = 0.6
KNIT_BALL_MS = 60
KNIT_BALL_SCALE = 3
# Vopnakistan: opin kista vinstra megin; vopnin á dökkum skálum með ljóma.
CHEST_ART_SCALE = 7
CHEST_ART_X = 120
CHEST_ART_BOTTOM = 520
CHEST_GLOW_COLOR = PALETTE["y"]
CHEST_GLOW_RADIUS = 120
CHEST_GLOW_ALPHA = 120
CHEST_GLOW_DY = 34                       # bjarminn kemur upp úr kistunni (frá efri brún myndar)
CHEST_PULSE_MS = 2600
CHEST_SPARKS = 9
CHEST_SPARK_MS = 2300
CHEST_SPARK_RISE = 150
SOCKET_SIZE = 76
SOCKET_CUT = 3 * PX
SOCKET_FILL = mix(UI["panel"], COLORS["bg"], 0.6)
WEAPON_COLORS = {"atgeir": PALETTE["s"], "sax": PALETTE["Y"], "slongva": PALETTE["o"],
                 "stafur": PALETTE["c"],
                 "rimmugygur": PALETTE["w"], "bogi": PALETTE["e"], "fotbitur": PALETTE["b"]}
WEAPON_GLOW_RADIUS = 40
WEAPON_GLOW_ALPHA = 170
WEAPON_PULSE_MS = 2600
LOCKED_WEAPON = mix(UI["line"], UI["text_dim"], 0.2)
LOCK_SCALE = 3
LOCK_INSET = 4
LOCK_GOLD_TINT = (255, 214, 120)
LOCK_BREAK_MS = 650
LOCK_FLY_PX = 22
LOCK_FALL_PX = 26
LOCK_HOP_PX = 10
LOCK_RING_PX = 18
# v3 · V13: pixel-letrið er breiðara; myndin minnkar og fer upp á línu skilyrðisins svo
# hún skarist ekki við lýsingu vopnsins (neðri línuna), sem nær nú lengra til hægri.
BOSS_MINI_BOX = 40
BOSS_MINI_PAD = 4
BOSS_MINI_GAP = 10
BOSS_MINI_DY = 0                         # miðjuð á texta skilyrðisins


def _tinted(img, rgb):
    out = img.copy()
    out.fill(rgb, special_flags=pygame.BLEND_RGB_MULT)
    return out


def _solid(size, color):
    img = pygame.Surface(size)
    img.fill(pygame.Color(color))
    return img


def _fit(img, box):
    """Heiltöluskölun ef myndin er minni en box, annars helmingun (nearest) þar til
    hún rúmast."""
    while max(img.get_size()) > box:
        img = pygame.transform.scale(img, (max(1, img.get_width() // 2),
                                           max(1, img.get_height() // 2)))
    k = max(1, box // max(img.get_size()))
    return scaled(img, k)


def _rgb(ch):
    c = pygame.Color(PALETTE[ch])
    return (c.r, c.g, c.b)


def _mix(a, b, f):
    return tuple(int(round(a[i] + (b[i] - a[i]) * f)) for i in range(3))


def _scale(color, f):
    return tuple(max(0, min(255, int(round(c * f)))) for c in color)


def _seq(n, length, salt):
    """Föst runa af heiltölum 0..n-1 (endurtakanleg; ekki slembiröð leiksins)."""
    rng = random.Random(ROOM_SEED ^ salt)
    return tuple(rng.randrange(n) for _ in range(length))


FLAME_SEQ = _seq(len(FLAME_FRAMES), 64, 0xF1)
FLICKER_SEQ = (tuple(v - FLICKER_PX[0] for v in _seq(2 * FLICKER_PX[0] + 1, 64, 0xF2)),
               tuple(v - FLICKER_PX[1] for v in _seq(2 * FLICKER_PX[1] + 1, 64, 0xF3)))


def hearth_flicker(t_ms):
    """(± px á radíus eldsins, ± px á kjarnanum) eftir uppsöfnuðum tíma."""
    a = FLICKER_SEQ[0][int(t_ms // FLICKER_MS[0]) % len(FLICKER_SEQ[0])]
    b = FLICKER_SEQ[1][int(t_ms // FLICKER_MS[1]) % len(FLICKER_SEQ[1])]
    return a, b


class HubLook:
    """Litir baðstofunnar á sniði Biome (LightMap)."""

    id = "hub"
    floor = HUB_FLOOR
    floor2 = HUB_FLOOR2
    wall = HUB_WALL
    edge = HUB_EDGE
    ambient = HUB_AMBIENT


def tile_center(tile):
    tx, ty = tile
    return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)


def build_hub_floor():
    """Floor (HUB["size_tiles"]) með gólfi innan í og dyrunum (T_DOOR) í HUB["door"]."""
    w, h = HUB["size_tiles"]
    floor = Floor(w, h)
    floor.fill_rect(WALL_TILES, WALL_TILES, w - 2 * WALL_TILES, h - 2 * WALL_TILES, T_FLOOR)
    dx, dy = HUB["door"]
    floor.tiles[dy][dx] = T_DOOR
    return floor


def amma_row_rect(i):
    """Lína i (0..5) hjá Ömmu: (252, 162 + i × 69), 776 × 60."""
    x, y, w, _ = LA["list"]["rect"]
    pad = LA["row_pad"]
    return pygame.Rect(x + pad, y + LA["row_top"] + i * LA["row_pitch"], w - 2 * pad, LA["row_h"])


def amma_buy_rect(i):
    """Hnappurinn btn_buy í línu i: (880, 172 + i × 69), 140 × 40."""
    x, y, w, h = LA["btn_buy"]["rect"]
    return pygame.Rect(x, y + i * LA["row_pitch"], w, h)


CHEST_VISIBLE = LW.get("visible_rows", 4)    # ── V28 ── línur sem sjást í einu


def weapon_row_rect(i):
    """Sýnileg lína i (0..3) í vopnakistunni: (252, 162 + i × 103), 776 × 85."""
    x, y, w, _ = LW["list"]["rect"]
    pad = LW["row_pad"]
    return pygame.Rect(x + pad, y + pad + i * LW["row_pitch"], w - 2 * pad, LW["row_h"])


class HubProp(Prop):
    """Hlutur í baðstofunni sem má nota með E (vopnakistan, dyrnar)."""

    def __init__(self, pos, prompt_key, on_use=None, sprite=None):
        super().__init__(pos, sprite=sprite)
        self.prompt_key = prompt_key
        self.on_use = on_use

    def interact(self, player):
        if self.on_use is not None:
            self.on_use(self)


class HubAmma(Npc):
    """Amma situr í stólnum sínum og prjónar; lítur upp þegar Sunna er nærri."""

    def __init__(self, pos, on_use=None):
        super().__init__(pos, kind="amma", on_use=on_use)
        self.looking = False

    def frame_name(self):
        t = self.anim_ms
        if self.looking:
            return AMMA_UP_FRAMES[int(t // AMMA_UP_MS) % len(AMMA_UP_FRAMES)]
        k = AMMA_KNIT_SEQ[int(t // AMMA_KNIT_MS) % len(AMMA_KNIT_SEQ)]
        return AMMA_KNIT_FRAMES[k]

    def draw(self, surf, cam, alpha):
        assets = Entity.assets
        if assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        chair = assets.sprite("hub_stoll")
        surf.blit(chair, (sx - chair.get_width() // 2,
                          sy + AMMA_CHAIR_BOTTOM + 1 - chair.get_height()))
        img = assets.sprite(self.frame_name())
        surf.blit(img, self.sprite_topleft(img, sx, sy))


class HubHearth(Brazier):
    """Hlóðirnar: steinhringur með glóð og logum sem flökta (alltaf logandi)."""

    def __init__(self, pos, floor):
        super().__init__(pos, floor, lit=True)
        self._dim = {}

    def flame_name(self):
        return FLAME_FRAMES[FLAME_SEQ[int(self.anim_ms // FLAME_MS) % len(FLAME_SEQ)]]

    def _grid_topleft(self, name, sx, sy):
        """Efra vinstra horn gridsins (án útlínu): neðri brún í pos.y + radius."""
        grid = EXTRA_SPRITES[name]["grid"]
        return sx - len(grid[0]) // 2, sy + int(round(self.radius)) - len(grid)

    def _flame_topleft(self, img, sx, sy):
        return sx - img.get_width() // 2, sy + HEARTH_FLAME_BOTTOM - img.get_height()

    def _dimmed(self, name, eyes, level):
        key = (name, eyes, level)
        img = self._dim.get(key)
        if img is None:
            src = Entity.assets.sprite(name, eyes=eyes, outline=False)
            img = src.copy()
            img.fill(_scale((255, 255, 255), level), special_flags=pygame.BLEND_RGB_MULT)
            self._dim[key] = img
        return img

    def draw(self, surf, cam, alpha):
        assets = Entity.assets
        if assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        stones = assets.sprite("hub_hlodir")
        gx, gy = self._grid_topleft("hub_hlodir", sx, sy)
        surf.blit(stones, (gx - 1, gy - 1))
        flame = assets.sprite(self.flame_name(), outline=False)
        surf.blit(flame, self._flame_topleft(flame, sx, sy))

    def draw_emissive(self, surf, cam, alpha):
        if Entity.assets is None:
            return
        sx, sy = self.screen_pos(cam, alpha)
        pulse = 0.55 + 0.45 * (0.5 + 0.5 * math.sin(self.anim_ms / 400.0))
        coal = self._dimmed("hub_hlodir", True, round(pulse * 4) / 4)
        surf.blit(coal, self._grid_topleft("hub_hlodir", sx, sy))
        flame = self._dimmed(self.flame_name(), False, 0.75)
        surf.blit(flame, self._flame_topleft(flame, sx, sy))


class HubRoom:
    """Útlit baðstofunnar: kyrrstæð mynd í cache og það sem hreyfist (teiknilög
    Renderer.draw_world: draw_floor, draw_over, draw_emissive)."""

    def __init__(self, hub):
        self.hub = hub
        self.t_ms = 0.0
        self.origin = (-ROOM_PAD[0], -ROOM_PAD[1])
        w, h = HUB["size_tiles"]
        self.size = (w * TILE + ROOM_PAD[0] + ROOM_PAD[2], h * TILE + ROOM_PAD[1] + ROOM_PAD[3])
        self._base = None           # kyrrstætt
        self._image = None          # kyrrstætt + flíkur og vopn (eftir vistun)
        self._progress_key = None
        self._base_progress = ()    # V21: (flíkur, vopn, valið vopn) án lykla eininga
        self._aurora = []
        self._glows = {}
        self._weapon_glow = {}
        self._patch = None
        self._window_panes = []
        self._surround = None       # ── V46 ── (Surface, (x, y) í heimshnitum)

    # ── Cache ─────────────────────────────────────
    def cache_size(self):
        return (len(self._aurora) + len(self._glows) + len(self._weapon_glow)
                + (self._base is not None) + (self._image is not None) + (self._patch is not None)
                + (self._surround is not None))

    # ── V46 · umgjörðin ───────────────────────────
    def surround(self, cam):
        """(mynd, heimsstaða) umgjarðarinnar fyrir myndavélina cam; bökuð einu sinni og
        aftur aðeins ef myndavélin hefur færst meira en SURROUND_MARGIN."""
        cur = self._surround
        if cur is not None:
            img, (bx, by) = cur
            m = SURROUND_MARGIN
            if 0 <= cam[0] - bx <= 2 * m and 0 <= cam[1] - by <= 2 * m:
                return cur
        from ..config import VIEW
        m = SURROUND_MARGIN
        key = (int(cam[0]) - m, int(cam[1]) - m, VIEW[0] + 2 * m, VIEW[1] + 2 * m)
        img = _SURROUND.get(key)
        if img is None:
            _SURROUND.clear()
            img = self._bake_surround(key)
            _SURROUND[key] = img
        self._surround = (img, (key[0], key[1]))
        return self._surround

    def _bake_surround(self, key):
        """Torfveggur og timburþil í tveimur litum; gat þar sem mynd herbergisins er; sama
        dekking út að jöðrum sýnar og bergmassinn (addons/void.py)."""
        from ..addons.void import _edge_surface
        from ..config import VIEW
        bx, by, w, h = key
        base, seam = SURROUND_COLORS
        img = pygame.Surface((w, h))
        img.fill(base)
        rng = random.Random(SURROUND_SEED)
        ox, oy = self.origin
        rw, rh = self.size
        line = pygame.draw.line
        # Torfstrengir: lárétt rifa neðst í hverjum streng; klömbruhleðsla (skáhnausar,
        # stefnan víxlast milli strengja) og strengir (lengjur) til skiptis.
        y0 = -((by % SURROUND_ROW + SURROUND_ROW) % SURROUND_ROW)
        row = (by + y0) // SURROUND_ROW
        y = y0
        while y < h:
            img.fill(seam, (0, y + SURROUND_ROW - 1, w, 1))
            x = -rng.randrange(SURROUND_BLOCK[1])
            klombra = row % 3 != 2
            slope = 1 if row % 2 else -1
            while x < w:
                n = rng.randrange(SURROUND_BLOCK[0], SURROUND_BLOCK[1] + 1)
                if klombra:
                    for k in range(0, n, 3):
                        xa = x + k
                        if slope > 0:
                            line(img, seam, (xa, y), (xa + SURROUND_ROW - 2, y + SURROUND_ROW - 2))
                        else:
                            line(img, seam, (xa + SURROUND_ROW - 2, y), (xa, y + SURROUND_ROW - 2))
                fill_clipped(img, seam, (max(0, x + n - 1), y, 1, SURROUND_ROW - 1))
                x += n
            y += SURROUND_ROW
            row += 1
        # Timburþil ofan við norðurvegginn (gaflinn), jafnbreitt herberginu.
        top = oy - by
        if top > 0:
            x0, x1 = ox - bx, ox - bx + rw
            img.fill(base, (max(0, x0), 0, max(0, min(w, x1) - max(0, x0)), top))
            for x in range(x0, x1, SURROUND_BOARD):
                if 0 <= x < w:
                    img.fill(seam, (x, 0, 1, top))
            img.fill(seam, (max(0, x0), max(0, top - 2), max(0, min(w, x1) - max(0, x0)), 2))
        # Dekking út að jöðrum sýnar (sama og bergmassinn) og gat fyrir herbergið.
        img.blit(_edge_surface(tuple(VIEW)), (SURROUND_MARGIN, SURROUND_MARGIN),
                 special_flags=pygame.BLEND_RGB_MULT)
        hole = pygame.Rect(ox - bx, oy - by, rw, rh).clip(img.get_rect())
        if hole.w > 0 and hole.h > 0:
            img.fill((0, 0, 0), hole)
        return img

    def build(self):
        assets = Entity.assets
        self._base = pygame.Surface(self.size)
        self._bake(self._base, assets)
        self._image = self._base.copy()
        self._progress_key = None
        self._build_aurora()
        self._build_glows()
        self._patch = self._build_patch()

    def _xy(self, x, y):
        return x - self.origin[0], y - self.origin[1]

    def xy(self, x, y):
        """V21: heimshnit → hnit á kyrrstæðu mynd herbergisins (HubFeature.bake_room)."""
        return self._xy(x, y)

    def _features(self):
        active = getattr(self.hub, "active_features", None)
        return active() if callable(active) else []

    def base_progress_key(self):
        game = self.hub.game
        meta = getattr(game, "meta", None)
        if meta is None:
            return ()
        garments = tuple(meta.garment_level(g) for g in GARMENT_ORDER)
        weapons = tuple(meta.weapon_unlocked(w) for w in WEAPON_ORDER)
        return garments, weapons, meta.selected_weapon

    def progress_key(self):
        """(flíkur, vopn, valið vopn); V21: með einingum bætist room_key() þeirra við."""
        base = self.base_progress_key()
        if not getattr(self.hub, "features", None):
            return base
        return base, tuple(f.room_key() for f in self._features())

    def refresh(self):
        """Flíkur og vopn: myndin er teiknuð upp á nýtt aðeins þegar vistunin breytist
        (V21: eða room_key() eininga)."""
        if self._base is None:
            self.build()
        key = self.progress_key()
        if key == self._progress_key:
            return
        self._progress_key = key
        base = self.base_progress_key()
        self._base_progress = base
        img = self._image
        img.blit(self._base, (0, 0))
        if base:
            self._draw_progress(img, Entity.assets, *base)
        for feature in self._features():
            feature.bake_room(img, Entity.assets)

    # ── Kyrrstætt: gólf, veggir, húsbúnaður ───────
    def _bake(self, surf, assets):
        rng = random.Random(ROOM_SEED)
        w, h = HUB["size_tiles"]
        x0, y0 = WALL_TILES * TILE, WALL_TILES * TILE
        x1, y1 = (w - WALL_TILES) * TILE, (h - WALL_TILES) * TILE
        surf.fill(_rgb("k"))
        self._bake_caps(surf, rng, x0, y0, x1, y1)
        self._bake_floor(surf, rng, x0, y0, x1, y1)
        self._bake_rug(surf)
        self._bake_slab(surf, rng)
        self._bake_face(surf, rng, x0, x1)
        self._bake_shadows(surf, x0, y0, x1, y1)
        self._bake_wall_items(surf, assets)
        self._bake_furniture(surf, assets)

    def _fill(self, surf, color, rect):
        x, y, rw, rh = rect
        surf.fill(color, (*self._xy(x, y), rw, rh))

    def _bake_caps(self, surf, rng, x0, y0, x1, y1):
        """Veggbrúnir (séð ofan á þykka veggina) og torf utan við."""
        ox, oy = self.origin
        W, H = self.size
        turf, turf2 = _mix(_rgb("U"), _rgb("N"), 0.55), _mix(_rgb("E"), _rgb("N"), 0.6)
        surf.fill(turf, (0, 0, W, H))
        for _ in range(W * H // 18):
            surf.set_at((rng.randrange(W), rng.randrange(H)), turf2)
        cap = _mix(_rgb("n"), _rgb("N"), 0.55)
        cap_hi = _mix(_rgb("T"), _rgb("n"), 0.3)
        dark = _mix(_rgb("N"), _rgb("k"), 0.35)
        # Norðurveggur ofan frá: y CAP_TOP..FACE_TOP, og hliðar og suðurveggur.
        self._fill(surf, cap, (ox + TURF_PX, CAP_TOP, W - 2 * TURF_PX, FACE_TOP - CAP_TOP))
        self._fill(surf, dark, (ox + TURF_PX, CAP_TOP, W - 2 * TURF_PX, 1))
        self._fill(surf, cap_hi, (x0 - 1, FACE_TOP - 1, x1 - x0 + 2, 1))
        for x, wdt in ((ox + TURF_PX, x0 - ox - TURF_PX), (x1, ox + W - TURF_PX - x1)):
            self._fill(surf, cap, (x, CAP_TOP, wdt, y1 + TILE - CAP_TOP))
        self._fill(surf, cap, (ox + TURF_PX, y1, W - 2 * TURF_PX, TILE))
        self._fill(surf, dark, (ox + TURF_PX, CAP_TOP, 1, y1 + TILE - CAP_TOP))
        self._fill(surf, dark, (ox + W - TURF_PX - 1, CAP_TOP, 1, y1 + TILE - CAP_TOP))
        self._fill(surf, dark, (ox + TURF_PX, y1 + TILE - 1, W - 2 * TURF_PX, 1))
        # Bjálkar ofan á veggjunum: samskeyti á 24 px fresti.
        for x in range(ox + TURF_PX + 20, ox + W - TURF_PX, 24):
            self._fill(surf, dark, (x, CAP_TOP + 1, 1, FACE_TOP - CAP_TOP - 2))
            self._fill(surf, dark, (x, y1 + 1, 1, TILE - 2))
        for y in range(y0 + 8, y1, 24):
            self._fill(surf, dark, (ox + TURF_PX + 1, y, x0 - ox - TURF_PX - 1, 1))
            self._fill(surf, dark, (x1, y, ox + W - TURF_PX - 1 - x1, 1))
        # Innri brún veggjanna (ljós lína við gólfið).
        self._fill(surf, cap_hi, (x0 - 1, y0, 1, y1 - y0))
        self._fill(surf, cap_hi, (x1, y0, 1, y1 - y0))
        self._fill(surf, cap_hi, (x0 - 1, y1, x1 - x0 + 2, 1))

    def _bake_floor(self, surf, rng, x0, y0, x1, y1):
        """Timburgólf: fjalir langsum með samskeytum, æðum, kvistum og nöglum."""
        base = _rgb("n")
        shades = (_mix(base, _rgb("N"), 0.12), base, _mix(base, _rgb("T"), 0.16),
                  _mix(base, _rgb("N"), 0.26), _mix(base, _rgb("T"), 0.08))
        seam = _mix(_rgb("N"), _rgb("k"), 0.3)
        nail = _mix(_rgb("G"), _rgb("N"), 0.3)
        for y in range(y0, y1, PLANK_H):
            ph = min(PLANK_H, y1 - y)
            x = x0 - rng.randrange(PLANK_SEG[1])
            while x < x1:
                seg = rng.randrange(PLANK_SEG[0], PLANK_SEG[1])
                a, b = max(x, x0), min(x + seg, x1)
                if b > a:
                    shade = shades[rng.randrange(len(shades))]
                    self._fill(surf, shade, (a, y, b - a, ph - 1))
                    self._fill(surf, _mix(shade, _rgb("T"), 0.18), (a, y, b - a, 1))
                    grain = _mix(shade, _rgb("N"), 0.38)
                    for _ in range((b - a) // 14):
                        gx = rng.randrange(a, b)
                        gl = rng.randrange(3, 9)
                        gy = y + 1 + rng.randrange(max(1, ph - 2))
                        self._fill(surf, grain, (gx, gy, min(gl, b - gx), 1))
                    if rng.random() < 0.22 and b - a > 10 and ph >= 5:
                        kx = rng.randrange(a + 3, b - 4)
                        self._fill(surf, grain, (kx - 1, y + 2, 4, 1))
                        self._fill(surf, _rgb("N"), (kx, y + 2, 2, 1))
                        self._fill(surf, grain, (kx, y + 1, 2, 1))
                        self._fill(surf, grain, (kx, y + 3, 2, 1))
                    if x + seg < x1:
                        self._fill(surf, seam, (x + seg - 1, y, 1, ph - 1))
                        for nx in (x + seg - 3, x + seg + 1):
                            if x0 <= nx < x1 and ph >= 5:
                                self._fill(surf, nail, (nx, y + 2, 1, 1))
                x += seg
            self._fill(surf, seam, (x0, y + ph - 1, x1 - x0, 1))

    def _bake_rug(self, surf):
        """Ofin motta fyrir framan eldinn: dökkrauð með rendum, tíglum og kögri."""
        rx, ry, rw, rh = RUG_RECT
        red, dark, wine = _rgb("R"), _mix(_rgb("R"), _rgb("N"), 0.5), _mix(_rgb("R"), _rgb("r"), 0.3)
        band = _mix(_rgb("t"), _rgb("n"), 0.35)
        rows = (dark, red, band, red, wine, wine, red, wine, wine, red, wine, wine, red, wine,
                wine, red, wine, wine, red, band, red, dark)
        for i in range(rh):
            self._fill(surf, rows[min(i, len(rows) - 1)] if i < rh - 1 else dark,
                       (rx + 2, ry + i, rw - 4, 1))
        self._fill(surf, _mix(dark, _rgb("k"), 0.4), (rx + 2, ry + rh, rw - 4, 1))
        for i in range(0, rh, 2):
            self._fill(surf, _rgb("t"), (rx, ry + i, 2, 1))
            self._fill(surf, _rgb("t"), (rx + rw - 2, ry + i, 2, 1))
        mid = ry + rh // 2
        for x in range(rx + 8, rx + rw - 8, 10):
            for d in range(4):
                for px, py in ((x + d, mid - 3 + d), (x + d, mid + 3 - d),
                               (x + 6 - d, mid - 3 + d), (x + 6 - d, mid + 3 - d)):
                    self._fill(surf, band, (px, py, 1, 1))
            self._fill(surf, band, (x + 3, mid, 1, 1))

    def _bake_slab(self, surf, rng):
        """Hellur undir hlóðunum: óreglulegir steinar með fúgum og sóti í miðju."""
        cx, cy, ax, ay = HEARTH_SLAB
        cell = 7
        seeds = []
        for gy in range(cy - ay - cell, cy + ay + cell, cell):
            for gx in range(cx - ax - cell, cx + ax + cell, cell):
                seeds.append((gx + rng.randrange(cell), gy + rng.randrange(cell),
                              rng.randrange(3)))
        shades = (_mix(_rgb("G"), _rgb("x"), 0.3), _mix(_rgb("G"), _rgb("g"), 0.15),
                  _mix(_rgb("G"), _rgb("N"), 0.3))
        mortar = _mix(_rgb("x"), _rgb("k"), 0.4)
        soot = _rgb("k")
        for y in range(cy - ay, cy + ay + 1):
            for x in range(cx - ax, cx + ax + 1):
                e = ((x - cx) / ax) ** 2 + ((y - cy) / ay) ** 2
                edge = 1.0 - 0.12 * (((x * 7 + y * 13) % 5) / 4)
                if e > edge:
                    continue
                d = sorted(((x - sx) ** 2 + (y - sy) ** 2, k) for sx, sy, k in seeds)[:2]
                if math.sqrt(d[1][0]) - math.sqrt(d[0][0]) < 1.0:
                    color = mortar
                else:
                    color = shades[d[0][1]]
                if e < 0.35:
                    color = _mix(color, soot, 0.45 * (1 - e / 0.35))
                self._fill(surf, color, (x, y, 1, 1))

    def _bake_face(self, surf, rng, x0, x1):
        """Framhlið norðurveggjar: þil, stoðir, biti efst og gólflisti."""
        top, bottom = FACE_TOP, WALL_TILES * TILE
        hgt = bottom - top
        boards = (_mix(_rgb("n"), _rgb("T"), 0.45), _mix(_rgb("n"), _rgb("T"), 0.6),
                  _mix(_rgb("n"), _rgb("T"), 0.35))
        seam = _mix(_rgb("N"), _rgb("n"), 0.2)
        for x in range(x0, x1, PANEL_W):
            bw = min(PANEL_W, x1 - x)
            color = boards[rng.randrange(len(boards))]
            self._fill(surf, color, (x, top, bw, hgt))
            self._fill(surf, _mix(color, _rgb("t"), 0.3), (x, top, 1, hgt))
            self._fill(surf, seam, (x + bw - 1, top, 1, hgt))
            for _ in range(2):
                gy = rng.randrange(top + BEAM_H, bottom - BASEBOARD_H - 3)
                self._fill(surf, _mix(color, _rgb("N"), 0.3), (x + 2, gy, 1, rng.randrange(2, 5)))
        beam = _rgb("n")
        self._fill(surf, beam, (x0, top, x1 - x0, BEAM_H))
        self._fill(surf, _rgb("T"), (x0, top, x1 - x0, 1))
        self._fill(surf, _rgb("N"), (x0, top + BEAM_H - 1, x1 - x0, 1))
        self._fill(surf, _rgb("N"), (x0, bottom - BASEBOARD_H, x1 - x0, BASEBOARD_H))
        self._fill(surf, _rgb("n"), (x0, bottom - BASEBOARD_H, x1 - x0, 1))
        for px in POSTS:
            self._fill(surf, _rgb("n"), (px, top, POST_W, hgt))
            self._fill(surf, _rgb("T"), (px, top, 1, hgt))
            self._fill(surf, _rgb("N"), (px + POST_W - 1, top, 1, hgt))
        # Hornstoðir.
        for px in (x0, x1 - POST_W):
            self._fill(surf, _mix(_rgb("n"), _rgb("N"), 0.4), (px, top, POST_W, hgt))
            self._fill(surf, _rgb("N"), (px + (POST_W - 1 if px == x0 else 0), top, 1, hgt))

    def _bake_shadows(self, surf, x0, y0, x1, y1):
        shade = pygame.Surface((x1 - x0, y1 - y0), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 0))
        for i, a in enumerate(SHADOW_NORTH):
            shade.fill((0, 0, 0, a), (0, i, x1 - x0, 1))
        for i, a in enumerate(SHADOW_SIDE):
            shade.fill((0, 0, 0, a), (i, 0, 1, y1 - y0), special_flags=pygame.BLEND_RGBA_MAX)
            shade.fill((0, 0, 0, a), (x1 - x0 - 1 - i, 0, 1, y1 - y0),
                       special_flags=pygame.BLEND_RGBA_MAX)
        surf.blit(shade, self._xy(x0, y0))

    def _sprite(self, surf, assets, name, pos, outline=True, shadow=True):
        img = assets.sprite(name, outline=outline)
        x, y = self._xy(*pos)
        if outline:
            x, y = x - 1, y - 1
        if shadow:
            dx, dy, a = FURNITURE_SHADOW
            sil = img.copy()
            sil.fill((0, 0, 0, a), special_flags=pygame.BLEND_RGBA_MIN)
            surf.blit(sil, (x + dx, y + dy))
        surf.blit(img, (x, y))

    def _bake_wall_items(self, surf, assets):
        self._sprite(surf, assets, "hub_hilla", SHELF_POS, shadow=False)
        self._sprite(surf, assets, "hub_gluggi", WINDOW_POS, outline=False, shadow=False)
        self._sprite(surf, assets, "hub_hurd", DOOR_POS, outline=False, shadow=False)
        # Þvottasnúra með tveimur nöglum.
        line = _mix(_rgb("g"), _rgb("T"), 0.3)
        xa, xb = LINE_X
        for x in range(xa, xb + 1):
            self._fill(surf, line, (x, self.line_y(x), 1, 1))
        for x in (xa, xb):
            self._fill(surf, _rgb("N"), (x - 1, LINE_Y - 1, 2, 2))
        # Snagar fyrir húfur og trefla.
        for x in PEG_SLOTS:
            self._fill(surf, _rgb("N"), (x + 2, PEG_Y - 1, 2, 2))
            self._fill(surf, _rgb("T"), (x + 2, PEG_Y - 1, 1, 1))
        # Vopnarekki: fjöl með fjórum hnöllum (V28: og önnur fjöl með þremur).
        ra, rb = RACK_X
        shelves = [(RACK_Y, RACK_CENTERS)]
        if len(WEAPON_ORDER) > len(RACK_CENTERS):
            shelves.append((RACK_Y + RACK_ROW2_DY, RACK_CENTERS_2))
        for y, centers in shelves:
            self._fill(surf, _rgb("N"), (ra - 1, y - 1, rb - ra + 2, 5))
            self._fill(surf, _rgb("n"), (ra, y, rb - ra, 3))
            self._fill(surf, _rgb("T"), (ra, y, rb - ra, 1))
            for c in centers:
                self._fill(surf, _rgb("N"), (c - 1, y + 3, 3, 2))
                self._fill(surf, _rgb("t"), (c - 1, y + 3, 1, 1))

    def line_y(self, x):
        xa, xb = LINE_X
        return LINE_Y + int(round(2 * math.sin(math.pi * (x - xa) / (xb - xa))))

    def _bake_furniture(self, surf, assets):
        self._sprite(surf, assets, "hub_rokkur", ROKKUR_POS)
        self._sprite(surf, assets, "hub_kistill", KISTILL_POS)
        self._sprite(surf, assets, "hub_fata", BUCKET_POS)
        self._sprite(surf, assets, "hub_rekkja", BED_W_POS[0])
        self._sprite(surf, assets, "hub_rekkja", BED_W_POS[1])
        self._sprite(surf, assets, "hub_rekkja_b", BED_E_POS)
        self._sprite(surf, assets, "hub_gaera", SHEEPSKIN_POS)
        self._sprite(surf, assets, "hub_karfa", BASKET_POS)
        self._sprite(surf, assets, "hub_bord", TABLE_POS)
        self._sprite(surf, assets, "hub_askur", ASKUR_POS, shadow=False)
        self._sprite(surf, assets, "hub_kerti", CANDLE_POS, shadow=False)
        for pos in STOOL_POS:
            self._sprite(surf, assets, "hub_kollur", pos)
        self._sprite(surf, assets, "hub_bekkur", BENCH_POS)
        self._sprite(surf, assets, "hub_eldivid", FIREWOOD_POS)
        self._sprite(surf, assets, "hub_strokkur", CHURN_POS)

    # ── Flíkur og vopn (eftir vistun) ─────────────
    def _draw_progress(self, surf, assets, garments, weapons, selected):
        levels = dict(zip(GARMENT_ORDER, garments))
        self._hang(surf, assets, LINE_ITEMS, LINE_SLOTS, levels, line=True)
        self._hang(surf, assets, PEG_ITEMS, PEG_SLOTS, levels, line=False)
        for i in range(levels.get("skor", 0)):
            self._sprite(surf, assets, "hub_skor", (SHOE_SLOTS[i], SHOE_Y))
        for i in range(levels.get("peysa", 0)):
            self._sprite(surf, assets, PEYSA_SPRITES[i % len(PEYSA_SPRITES)], PEYSA_POS[i])
        for i, wid in enumerate(WEAPON_ORDER):
            slot = rack_slot(i)
            if weapons[i] and slot is not None:
                img = assets.sprite("w_" + wid)
                c, y = slot
                surf.blit(img, self._xy(c - img.get_width() // 2, y + 1))

    def _hang(self, surf, assets, items, slots, levels, line):
        """Flíkurnar til skiptis (level 1 af báðum, svo level 2 ...)."""
        k = 0
        top = max(len(GARMENTS[g]["costs"]) for g, _ in items)
        for lv in range(top):
            for gid, sprite in items:
                if k >= len(slots):
                    return
                x = slots[k]
                k += 1
                if levels.get(gid, 0) <= lv:
                    continue
                y = self.line_y(x + 2) if line else PEG_Y
                self._sprite(surf, assets, sprite, (x, y), shadow=False)
                if line:
                    self._fill(surf, _rgb("T"), (x + 1, y - 1, 1, 2))

    # ── Norðurljós, glóð og ljósblettur ───────────
    def _build_aurora(self):
        grid = EXTRA_SPRITES["hub_gluggi"]["grid"]
        panes = [(x, y) for y, row in enumerate(grid) for x, ch in enumerate(row) if ch == "k"]
        self._window_panes = panes
        w, h = len(grid[0]), len(grid)
        stars = ((5, 4), (17, 3), (22, 10), (9, 9), (20, 6), (4, 11))
        green, teal, violet = (40, 190, 105), (40, 150, 170), (110, 55, 150)
        frames = []
        for f in range(AURORA_FRAMES):
            ph = 2 * math.pi * f / AURORA_FRAMES
            img = pygame.Surface((w, h))
            img.fill((0, 0, 0))
            for x, y in panes:
                yc = 6.5 + 2.6 * math.sin(x * 0.33 + ph) + 1.1 * math.sin(x * 0.11 - 2 * ph)
                d = y - yc
                if -0.5 <= d <= 2.5:
                    lv = 1.0 if d < 1.0 else (0.55 if d < 2.0 else 0.25)
                    col = _scale(green if (x + f // 6) % 9 else teal, lv)
                elif -2.5 <= d < -0.5:
                    col = _scale(violet, 0.45 if d > -1.5 else 0.2)
                else:
                    continue
                img.set_at((x, y), col)
            for i, (sx, sy) in enumerate(stars):
                if (sx, sy) in panes and img.get_at((sx, sy))[:3] == (0, 0, 0):
                    tw = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(ph * 3 + i * 1.7))
                    img.set_at((sx, sy), _scale((200, 210, 240), tw))
            frames.append(img)
        self._aurora = frames

    def _build_glows(self):
        gw, gh = GLOW_SIZE
        for kind, color in {**GLOW_COLORS, **GLOW_COLORS_V20}.items():     # ── V20 ──
            for lv in range(GLOW_LEVELS + 1):
                f = (0.55 + 0.45 * lv / GLOW_LEVELS)
                for near in (False, True):
                    img = pygame.Surface((gw, gh))
                    img.fill((0, 0, 0))
                    base = _scale(color, f * (GLOW_NEAR_MULT if near else 1.0))
                    for ring in range(4):
                        k = (ring + 1) / 4
                        rect = pygame.Rect(0, 0, int(gw * (1 - ring * 0.22)),
                                           int(gh * (1 - ring * 0.22)))
                        rect.center = (gw // 2, gh // 2)
                        pygame.draw.ellipse(img, _scale(base, k), rect)
                    self._glows[(kind, lv, near)] = img
        for wid in WEAPON_ORDER:
            src = Entity.assets.sprite("w_" + wid, outline=True)
            for lv in range(GLOW_LEVELS + 1):
                img = pygame.Surface(src.get_size())
                img.fill((0, 0, 0))
                col = _scale(WEAPON_GLOW, 0.4 + 0.6 * lv / GLOW_LEVELS)
                for y in range(src.get_height()):
                    for x in range(src.get_width()):
                        if src.get_at((x, y)).a:
                            img.set_at((x, y), col)
                self._weapon_glow[(wid, lv)] = img

    def _build_patch(self):
        """Kaldur ljósblettur á gólfinu undir glugganum (trapisa, þrjú stig)."""
        px, py, pw, ph = WINDOW_PATCH
        img = pygame.Surface((pw + ph, ph))
        img.fill((0, 0, 0))
        for i in range(ph):
            f = 1.0 - i / ph
            lv = 1.0 if f > 0.66 else (0.6 if f > 0.33 else 0.3)
            img.fill(_scale(WINDOW_PATCH_COLOR, lv), (ph // 2 - i // 2, i, pw + i, 1))
        for x in (pw // 2 + ph // 2 - 1, pw // 2 + ph // 2):
            img.fill((0, 0, 0), (x, 0, 1, ph))
        return img

    # ── Per ramma ─────────────────────────────────
    def update(self, dt):
        self.t_ms += dt * 1000.0

    def _pulse_level(self, period, phase=0.0):
        s = 0.5 + 0.5 * math.sin(2 * math.pi * self.t_ms / period + phase)
        return int(round(s * GLOW_LEVELS))

    def add_lights(self, lm):
        lm.add_light(WINDOW_LIGHT[0], WINDOW_LIGHT[1], WINDOW_LIGHT[2], kind="window")
        lm.add_light(DOOR_LIGHT[0], DOOR_LIGHT[1], DOOR_LIGHT[2], kind="door")
        lm.add_light(AMMA_LIGHT[0], AMMA_LIGHT[1], AMMA_LIGHT[2], kind="amma")
        lm.add_light(CHEST_LIGHT[0], CHEST_LIGHT[1], CHEST_LIGHT[2], kind="chest")
        cx, cy = CANDLE_POS
        lm.add_light((cx + 1, cy - 3), CANDLE_LIGHT[0], CANDLE_LIGHT[1], kind="candle")
        for feature in self._features():          # V21
            feature.add_lights(lm)

    def draw_floor(self, surf, cam, alpha):
        if self._image is None:
            return
        ox, oy = cam
        surf.blit(self._image, (self.origin[0] - ox, self.origin[1] - oy))
        assets = Entity.assets
        t = self.t_ms
        # Kötturinn sefur: andar út og inn; rófan kippist stöku sinnum.
        if t % CAT_TAIL_EVERY_MS < CAT_TAIL_MS:
            cat = CAT_FRAMES[2]
        else:
            cat = CAT_FRAMES[0 if t % sum(CAT_BREATH_MS) < CAT_BREATH_MS[0] else 1]
        img = assets.sprite(cat)
        surf.blit(img, (CAT_POS[0] - 1 - ox, CAT_POS[1] - 1 - oy))
        # Hnykillinn rúllar ögn fram og til baka; þráðurinn liggur í hendur Ömmu.
        s = math.sin(2 * math.pi * t / YARN_ROLL_MS)
        dx = int(round(YARN_ROLL_PX * s))
        yarn = assets.sprite(YARN_FRAMES[int(t // (YARN_ROLL_MS / 8)) % 2 if abs(s) < 0.9
                                         else 0])
        bx, by = YARN_POS[0] + dx, YARN_POS[1]
        amma = self.hub.amma
        hx, hy = int(amma.pos.x) + YARN_HAND[0], int(amma.pos.y) + YARN_HAND[1]
        col = _rgb("r")
        steps = max(1, abs(hx - (bx + 3)))
        for i in range(steps + 1):
            x = bx + 3 + (hx - (bx + 3)) * i // steps
            y = by + 1 + (hy - (by + 1)) * i // steps + (1 if 0 < i < steps // 2 else 0)
            surf.set_at((x - ox, y - oy), col)
        surf.blit(yarn, (bx - 1 - ox, by - 1 - oy))

    def draw_over(self, surf, cam, alpha):
        for feature in self._features():          # V21
            feature.draw_over(surf, cam, alpha)

    def draw_emissive(self, surf, cam, alpha):
        if self._image is None:
            return
        img, (bx, by) = self.surround(cam)          # ── V46 ── umgjörðin (ADD á svart)
        surf.blit(img, (bx - cam[0], by - cam[1]), special_flags=pygame.BLEND_RGB_ADD)
        self._draw_emissive_room(surf, cam, alpha)
        for feature in self._features():          # V21
            feature.draw_emissive(surf, cam, alpha)

    def _draw_emissive_room(self, surf, cam, alpha):
        ox, oy = cam
        t = self.t_ms
        hub = self.hub
        # Norðurljósin í glugganum og kalt ljós á gólfinu.
        frame = self._aurora[int(t // AURORA_FRAME_MS) % len(self._aurora)]
        wx, wy = WINDOW_POS
        surf.blit(frame, (wx - ox, wy - oy))
        surf.blit(self._patch, (WINDOW_PATCH[0] - WINDOW_PATCH[3] // 2 - ox,
                                WINDOW_PATCH[1] - oy))
        # Kalt ljós undan hurðinni og snjókorn sem fjúka inn.
        lv = 0.6 + 0.4 * (0.5 + 0.5 * math.sin(t / 700.0))
        dx0 = DOOR_POS[0] + 3
        fill_clipped(surf, _scale(DOOR_LEAK_COLOR, lv), (dx0 - ox, 15 - oy, 14, 1))
        fill_clipped(surf, _scale(DOOR_LEAK_COLOR, lv * 0.5), (dx0 + 1 - ox, 16 - oy, 12, 1))
        for i in range(SNOW_FLAKES):
            period = 2300 + 410 * i
            p = ((t + 977 * i) % period) / period
            if p > 0.55:
                continue
            q = p / 0.55
            x = dx0 + 2 + (i * 5) % 11 + int(round(3 * math.sin(q * 5 + i)))
            y = 15 + int(q * SNOW_DIST)
            surf.fill(_scale(SNOW_COLOR, 1.0 - q), (x - ox, y - oy, 1, 1))
        # Hlutirnir þrír sem má nota glóa daufilega (bjartara þegar Sunna er við þá).
        target = hub.player.target_prop if hub.player is not None else None
        # ── V20 ── glóð Ömmu: bjartari ef silfrið dugar fyrir næstu kaupum
        from ..meta.next_goals import affordable
        amma_glow = "amma_rich" if affordable(getattr(hub.game, "save_data", None)) else "amma"
        for kind, prop, dy, phase in ((amma_glow, hub.amma, 11, 0.0), ("chest", hub.chest, 9, 2.1),
                                      ("door", hub.door, -5, 4.2)):
            img = self._glows[(kind, self._pulse_level(GLOW_PULSE_MS, phase), target is prop)]
            surf.blit(img, (int(prop.pos.x) - img.get_width() // 2 - ox,
                            int(prop.pos.y) + dy - img.get_height() // 2 - oy))
        # Glit á lás vopnakistunnar.
        g = t % CHEST_GLINT_EVERY_MS
        if g < CHEST_GLINT_MS:
            k = 1.0 - abs(g / CHEST_GLINT_MS * 2 - 1)
            cx = int(hub.chest.pos.x) + CHEST_LOCK[0]
            cy = int(hub.chest.pos.y) + CHEST_LOCK[1]
            surf.fill(_scale((255, 236, 170), k), (cx - ox, cy - oy, 1, 1))
            arm = _scale((170, 140, 70), k)
            for ax, ay in ((-1, 0), (1, 0), (0, -1), (0, 1), (-2, 0), (2, 0)):
                surf.fill(arm, (cx + ax - ox, cy + ay - oy, 1, 1))
        # Valda vopnið á rekkanum.
        key = self._base_progress
        if key:
            _, weapons, selected = key
            if selected in WEAPON_ORDER and weapons[WEAPON_ORDER.index(selected)]:
                i = WEAPON_ORDER.index(selected)
                slot = rack_slot(i)
                if slot is not None:
                    img = self._weapon_glow[(selected, self._pulse_level(1800))]
                    c, y = slot
                    surf.blit(img, (c - img.get_width() // 2 - ox, y + 1 - oy))
        # Kertaloginn á borðinu.
        cx, cy = CANDLE_POS
        tall = FLAME_SEQ[int(t // 120) % len(FLAME_SEQ)] % 2
        fill_clipped(surf, (255, 200, 110), (cx + 1 - ox, cy - 2 - oy, 1, 2))
        fill_clipped(surf, (200, 120, 50), (cx + 1 - ox, cy - 3 - tall - oy, 1, 1 + tall))


class HubState(GameState):
    is_overlay = False
    BASE_PANELS = ("amma", "weapons")

    def __init__(self, game=None, features=None):
        super().__init__(game)
        self._close_button = CloseButton()   # ── V19 ── „Loka“ á spjöldum Ömmu og Vopnakistu
        # V21: einingar baðstofunnar (HubFeature); features=None → hub_features.discover()
        self.features = hub_features.build(self, features)
        self.floor = None
        self.player = None
        self.camera = None
        self.amma = None
        self.chest = None
        self.door = None
        self.hearth = None
        self.props = []
        self.entities = []
        self.lightmap = None
        self.particles = None
        self.room = None
        self.panel = NO_PANEL            # None, "amma" eða "weapons"
        self.focus = 0
        self.weapon_scroll = 0           # ── V28 ── efsta sýnilega lína Vopnakistunnar
        self._mouse = None
        self._sprites = {}
        # P25: myndir spjaldanna (cache) og hreyfingar kaupa (aðeins útlit).
        self._p25 = {}
        self._p25_drawn = {}
        self._p25_levels = None
        self._p25_unlocked = None
        self._p25_knit = {}
        self._p25_breaks = {}

    # ── Líftími ───────────────────────────────────
    def enter(self, **kwargs):
        floor = build_hub_floor()
        self.floor = floor
        self.player = Player(tile_center(HUB["player_spawn"]), floor)
        self.player.lantern.drain_mult = 0.0     # lýsið brennur ekki í baðstofunni
        self.amma = HubAmma(tile_center(HUB["amma"]), on_use=self._open_amma)
        self.chest = HubProp(tile_center(HUB["weapon_chest"]), "weapon_chest",
                             on_use=self._open_weapons, sprite="kista")
        self.door = HubProp(tile_center(HUB["door"]), "door", on_use=self._go_out)
        self.hearth = HubHearth(tile_center(HUB["hearth"]), floor)
        self.props = [self.amma, self.chest, self.door, self.hearth]
        for feature in self.active_features():  # V21: hlutir eininga
            self.props.extend(feature.props())
        self.entities = [self.player] + self.props
        self.camera = Camera()
        settings = getattr(self.game, "settings", None)
        if isinstance(settings, dict) and "screen_shake" in settings:
            self.camera.shake_scale = float(settings["screen_shake"])     # kafli 16
        if self.game is not None:
            self.game.events.unsubscribe_owner(self)
            self.game.events.subscribe("settings_changed", self._on_settings_changed,
                                       owner=self)
        self.camera.set_bounds(floor.w * TILE, floor.h * TILE)
        self.camera.follow(self.player.pos)      # herbergið er minna en sýnin: miðjað
        self.camera.snap()
        self.lightmap = LightMap()
        self.particles = ParticleSystem(seed=PARTICLE_SEED)
        self.room = HubRoom(self)
        if self.game is not None and Entity.assets is not None:
            self.room.refresh()
            self._warm_lights()
        self.panel = NO_PANEL
        self.focus = 0
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        self._clear_buffer()
        audio = getattr(self.game, "audio", None)
        if audio is not None:
            audio.set_music(None)       # baðstofan er án dróns
            audio.set_track("badstofa")  # ── V15 ── valmynd í ástandinu hvild (V30: eigið lag)

    def _warm_lights(self):
        """Allir radíusar sem eldurinn flöktir á fara í cache strax (ekkert nýtt per ramma)."""
        lm = self.lightmap
        base = LAMP["brazier_radius"] * HEARTH_LIGHT_MULT
        for d in range(-FLICKER_PX[0], FLICKER_PX[0] + 1):
            lm.radial(base + d, LAMP["brazier_color"])
        for d in range(-FLICKER_PX[1], FLICKER_PX[1] + 1):
            lm.radial(HEARTH_CORE_RADIUS + d, HEARTH_CORE_COLOR)

    def exit(self):
        self._clear_buffer()
        if self.game is not None:
            self.game.events.unsubscribe_owner(self)

    def _on_settings_changed(self, settings=None, **_):
        if settings and self.camera is not None and "screen_shake" in settings:
            self.camera.shake_scale = float(settings["screen_shake"])

    def _clear_buffer(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    # ── Aðgerðir ──────────────────────────────────
    @property
    def meta(self):
        return self.game.meta

    def _open_amma(self, _npc=None):
        self._open_panel("amma")

    def _open_weapons(self, _prop=None):
        self._open_panel("weapons")

    def _open_panel(self, panel):
        self.panel = panel
        self.focus = 0
        self.weapon_scroll = 0           # ── V28 ──
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        player = self.player
        player.move_input = Vector2(0, 0)
        player.prev_pos = Vector2(player.pos)
        self._clear_buffer()

    def close_panel(self):
        feature = self.panel_feature()
        self.panel = NO_PANEL
        self._clear_buffer()
        if feature is not None:                 # V21
            feature.on_panel_close()

    # ── V21: einingar (HubFeature) ────────────────
    def active_features(self):
        return [f for f in self.features if f.active()]

    def panel_feature(self, panel_id=None):
        """Einingin sem á spjaldið panel_id (sjálfgefið opna spjaldið), eða None."""
        panel_id = self.panel if panel_id is None else panel_id
        if panel_id is None or panel_id in self.BASE_PANELS:
            return None
        for feature in self.active_features():
            if feature.panel_id is not None and feature.panel_id == panel_id:
                return feature
        return None

    def open_panel(self, panel_id):
        """Opnar spjaldið panel_id ("amma", "weapons" eða spjald einingar). False ef
        ekkert spjald heitir svo."""
        if panel_id in self.BASE_PANELS:
            self._open_panel(panel_id)
            return True
        feature = self.panel_feature(panel_id)
        if feature is None:
            return False
        if self.panel is not NO_PANEL:
            self.close_panel()
        self._open_panel(panel_id)
        feature.on_panel_open()
        return True

    def _go_out(self, _prop=None):
        self.game.start_run()            # hæð 1, nýtt seed, vopnið sem er valið

    def _to_menu(self):
        from .main_menu import MainMenuState
        self.game.slide(-1)                         # ── V41 ── rennsli (120 ms)
        self.game.stack.switch(MainMenuState(self.game))

    def nearest_prop(self):
        """Næsti hlutur sem má nota innan HUB["interact_radius"] frá Sunnu."""
        best, best_d2 = None, HUB["interact_radius"] ** 2
        pos = self.player.pos
        for prop in self.props:
            if not prop.alive or prop.prompt_key is None:
                continue
            d2 = (prop.pos - pos).length_squared()
            if d2 <= best_d2:
                best, best_d2 = prop, d2
        return best

    def prompt_text(self):
        """[E]-ábendingin fyrir hlutinn sem Sunna stendur við, eða None."""
        if self.panel is not NO_PANEL:
            return None
        # ── V38 ── ekki gegnum dimmu skjás ofan á baðstofunni (Sagnakverið)
        if self.game is not None and self.game.stack.top is not self:
            return None
        prop = self.nearest_prop()
        if prop is None:
            return None
        return strings.PROMPTS.get(prop.prompt_key)

    # ── Spjöld: kaup og val ───────────────────────
    def row_count(self):
        return len(GARMENT_ORDER) if self.panel == "amma" else len(WEAPON_ORDER)

    def buy_garment(self, index):
        """Næsta level flíkur í línu index (meta.buy_garment); False ef ekki hægt."""
        if not (0 <= index < len(GARMENT_ORDER)):
            return False
        return self.meta.buy_garment(GARMENT_ORDER[index])

    def weapon_status(self, wid):
        """"selected", "select", "buy", "poor" (læst, skilyrði uppfyllt, of lítið
        silfur) eða "locked" (skilyrðið ekki uppfyllt)."""
        meta = self.meta
        if meta.weapon_unlocked(wid):
            return "selected" if meta.selected_weapon == wid else "select"
        if not meta.weapon_requirement_met(wid):
            return "locked"
        return "buy" if meta.can_buy_weapon(wid) else "poor"

    def choose_weapon(self, index):
        """Opið vopn: valið; læst vopn sem má kaupa: keypt og valið. Vistast strax."""
        if not (0 <= index < len(WEAPON_ORDER)):
            return False
        wid = WEAPON_ORDER[index]
        meta = self.meta
        if not meta.weapon_unlocked(wid):
            if not meta.buy_weapon(wid):
                return False
        if not meta.select_weapon(wid):
            return False
        self.game.save()
        return True

    def _activate(self, index):
        if self.panel == "amma":
            return self.buy_garment(index)
        return self.choose_weapon(index)

    def _row_rect(self, i):
        if self.panel == "amma":
            return amma_row_rect(i)
        rect = self.weapon_row_at(i)
        return rect if rect is not None else pygame.Rect(0, 0, 0, 0)

    # ── V28 ── skrun Vopnakistunnar ──
    def weapon_max_scroll(self):
        return max(0, len(WEAPON_ORDER) - CHEST_VISIBLE)

    def weapon_visible(self, index):
        return self.weapon_scroll <= index < self.weapon_scroll + CHEST_VISIBLE

    def weapon_row_at(self, index):
        """Rammi vopns númer index á skjánum, eða None ef línan er utan sýnar."""
        if not (0 <= index < len(WEAPON_ORDER)) or not self.weapon_visible(index):
            return None
        return weapon_row_rect(index - self.weapon_scroll)

    def _scroll_to_focus(self):
        if self.panel != "weapons":
            return
        top = self.weapon_scroll
        if self.focus < top:
            top = self.focus
        elif self.focus >= top + CHEST_VISIBLE:
            top = self.focus - CHEST_VISIBLE + 1
        self.weapon_scroll = max(0, min(self.weapon_max_scroll(), top))

    def _panel_input(self, inp):
        self._close_button.hover(inp.mouse_pos)                                  # ── V19 ──
        if inp.pressed("pause") or close_requested(inp, self._close_button):     # ── V19 ──
            play_ui(self.game, UI_BACK)
            self.close_panel()
            return
        n = self.row_count()
        before = self.focus
        if inp.pressed("move_up"):
            self.focus = (self.focus - 1) % n
        if inp.pressed("move_down"):
            self.focus = (self.focus + 1) % n
        wheel = getattr(inp, "wheel", 0)                  # ── V28 ── hjólið færir fókusinn
        if (self.panel == "weapons" and isinstance(wheel, (int, float))
                and not isinstance(wheel, bool) and wheel):
            self.focus = max(0, min(n - 1, self.focus + (-1 if wheel > 0 else 1)))
        self._scroll_to_focus()
        mouse = tuple(inp.mouse_pos)
        if self._mouse is not None and mouse != self._mouse:
            for i in range(n):
                if self._row_rect(i).collidepoint(mouse):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(self.game, UI_MOVE)
        if inp.pressed("primary"):
            for i in range(n):
                if self._row_rect(i).collidepoint(mouse):
                    self.focus = i
                    hit = (amma_buy_rect(i).collidepoint(mouse) if self.panel == "amma"
                           else True)
                    if hit:
                        self._activate_row(i)                  # ── V22 ──
                    return
        if inp.pressed("confirm"):
            self._activate_row(self.focus)                     # ── V22 ──

    # ── V22 ── eitt hljóð per virkjun línu
    def _is_purchase(self, index):
        """Er línan kaup: lína hjá Ömmu, eða vopn í Vopnakistu sem er ekki keypt."""
        if self.panel == "amma":
            return True
        return (0 <= index < len(WEAPON_ORDER)
                and not self.meta.weapon_unlocked(WEAPON_ORDER[index]))

    def _activate_row(self, index):
        """Val spilar ui_select; kaup spila ekki ui_select heldur buy (purchase, úr
        meta) eða ui_deny (purchase_failed hér), svo virkjun spili nákvæmlega eitt hljóð."""
        if not self._is_purchase(index):
            play_ui(self.game, UI_SELECT)
            return self._activate(index)
        ok = self._activate(index)
        if not ok and self.game is not None:
            if self.panel == "amma":
                kind = "garment"
                item = GARMENT_ORDER[index] if 0 <= index < len(GARMENT_ORDER) else None
            else:
                kind, item = "weapon", WEAPON_ORDER[index]
            self.game.events.emit("purchase_failed", kind=kind, id=item)
        return ok

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        feature = self.panel_feature()
        if feature is not None:                 # V21: spjald einingar; Esc lokar
            if inp.pressed("pause"):
                play_ui(self.game, UI_BACK)
                self.close_panel()
                return
            feature.handle_panel_input(inp)
            return
        if self.panel is not NO_PANEL:
            self._panel_input(inp)
            return
        if inp.pressed("pause"):
            play_ui(self.game, UI_BACK)
            self._to_menu()

    def update(self, dt):
        game = self.game
        player = self.player
        if self.panel is NO_PANEL and game.stack.top is self:
            inp = game.input
            player.move_input = inp.move_vector()
            player.aim = inp.aim_world(self.camera.offset(), player.pos, player.facing)  # ── V40 ──
            # Ákvörðun C (samsetning bylgju 2): stefnan úr miðun aðeins ef músin var notuð
            player.look_from_aim = getattr(inp, "mouse_used", True)
            # Ekkert vopn og enginn Blossi í baðstofunni: inntakið gerir ekkert.
            for action in ("primary", "secondary", "flare"):
                inp.consume(action)
            if inp.buffered("dash") and player.can_dash():
                player.dash()
                inp.consume("dash")
            player.target_prop = self.nearest_prop()
            if inp.buffered("interact"):
                inp.consume("interact")
                if player.target_prop is not None:
                    player.interact()
                    if game.stack.top is not self:
                        return                  # dyrnar: runið er byrjað
            if self.panel is NO_PANEL:
                player.update(dt)
        else:
            player.prev_pos = Vector2(player.pos)
        r = HUB["interact_radius"]
        self.amma.looking = (player.pos - self.amma.pos).length_squared() <= r * r
        for prop in self.props:
            prop.update(dt)
        if self.room is not None:
            self.room.update(dt)
        for feature in self.active_features():  # V21
            feature.update(dt)
        self._update_particles(dt)
        game.events.flush()

    def _update_particles(self, dt):
        ps = self.particles
        ps.update(dt)
        p = self.player
        # Ákvörðun E (samsetning bylgju 2): frá loga lampans í teiknuðum ramma Sunnu
        # (Player.lamp_offset) þegar hann er til, annars eins og áður
        off = p.lamp_offset() if hasattr(p, "lamp_offset") else None
        if off is not None:
            ps.emit_rate("ember", (p.pos.x + off[0], p.pos.y + off[1]), dt)
        else:
            ps.emit_rate("ember", (p.pos.x + LAMP_EMBER_OFFSET[0] * p.facing,
                                   p.pos.y + LAMP_EMBER_OFFSET[1]), dt)
        h = self.hearth
        ps.emit_rate("brazier", (h.pos.x + HEARTH_FLAME_OFFSET[0],
                                 h.pos.y + HEARTH_FLAME_OFFSET[1]), dt, key=h)

    # ── Teikning ──────────────────────────────────
    def _collect_lights(self, alpha):
        lm = self.lightmap
        lm.begin(HubLook.ambient)
        p = self.player
        lm.add_light(p.render_pos(alpha), p.lantern.visual_radius(), LAMP["color"], kind="lamp")
        t = self.room.t_ms if self.room is not None else 0.0
        fa, fb = hearth_flicker(t)
        lm.add_light(self.hearth.pos, LAMP["brazier_radius"] * HEARTH_LIGHT_MULT + fa,
                     LAMP["brazier_color"], kind="brazier")
        lm.add_light(self.hearth.pos + Vector2(HEARTH_FLAME_OFFSET), HEARTH_CORE_RADIUS + fb,
                     HEARTH_CORE_COLOR, kind="hearth")
        if self.room is not None:
            self.room.add_lights(lm)

    def draw(self, surf, alpha):
        game = self.game
        room = self.room
        room.refresh()
        self._collect_lights(alpha)
        game.renderer.draw_world(surf, None, self.entities, self.camera, alpha,
                                 lightmap=self.lightmap, particles=self.particles, layers=room)
        self._draw_silver(surf)
        prompt = self.prompt_text()
        if prompt:
            spec = HUD_L["prompt"]
            draw_text_spec(surf, game.assets, prompt, spec, UI["text"])
        features = self.active_features()       # V21
        for feature in features:
            feature.draw_screen(surf)
        if self.panel == "amma":
            self._draw_amma(surf)
        elif self.panel == "weapons":
            self._draw_weapons(surf)
        if self.panel in self.BASE_PANELS:
            for feature in features:
                feature.draw_panel_overlay(self.panel, surf)
        else:
            feature = self.panel_feature()
            if feature is not None:
                feature.draw_panel(surf)

    def _sprite(self, name, scale):
        key = (name, scale)
        img = self._sprites.get(key)
        if img is None:
            base = self.game.assets.sprite(name)
            img = pygame.transform.scale(base, (base.get_width() * scale,
                                                base.get_height() * scale))
            self._sprites[key] = img
        return img

    def _draw_silver(self, surf):
        """„Silfur: n“ með silfurtákninu á sama stað og HUD-eining 3."""
        spec = HUD_L["silver"]
        rect = pygame.Rect(spec["rect"])
        icon = self._sprite("silfur", HUD_SPRITE_SCALE)
        surf.blit(icon, icon.get_rect(center=rect.center))
        draw_text(surf, self.game.assets, strings.HUB["silver"].format(n=self.meta.silver),
                  (rect.right + HUD_TEXT_GAP, rect.centery), spec["text_size"], UI["text"],
                  "left")

    # ══ P25: spjöldin tvö („Amma prjónar“ og „Vopnakistan“) ══════════════
    @property
    def _t(self):
        return self.room.t_ms if self.room is not None else 0.0

    def _p25_img(self, key, build):
        img = self._p25.get(key)
        if img is None:
            img = build()
            self._p25[key] = img
        return img

    def _p25_sprite(self, name, scale, outline=True, white=False):
        def build():
            assets = self.game.assets
            return scaled(trimmed(assets.sprite(name, outline=outline, white=white)), scale)
        return self._p25_img(("spr", name, scale, outline, white), build)

    def _p25_fresh(self, panel):
        """True ef spjaldið var ekki teiknað í síðasta ramma (nýopnað): hreyfingar
        kaupa byrja þá ekki á því sem þegar var keypt."""
        t = self._t
        last = self._p25_drawn.get(panel)
        self._p25_drawn[panel] = t
        return last is None or t - last > P25_FRESH_MS or t < last

    def _draw_frame(self, surf, L, S):
        """Dimma, titill með bjarma og skrautlínu, ábending (eitt lag í cache), silfrið
        með pening og listaramminn."""
        assets = self.game.assets
        chrome = self._p25_img(("chrome", S["title"]), lambda: Chrome(
            assets, S["title"], L["title"], S["hint"], L["hint"], layout.DIM_ALPHA,
            glow_color=P25_TITLE_GLOW))
        chrome.draw(surf, self._t)
        r = draw_text_spec(surf, assets, S["silver"].format(n=self.meta.silver), L["silver"],
                           UI["text"])
        coin = self._p25_sprite("silfur", P25_COIN_SCALE)
        surf.blit(coin, coin.get_rect(midright=(r.left - P25_COIN_GAP, r.centery)))
        draw_panel(surf, L["list"]["rect"])
        self._close_button.draw(surf, assets)                                   # ── V19 ──

    def _floor_shadow(self):
        return self._p25_img("floor_shadow", lambda: pygame.transform.smoothscale(
            soft_glow((0, 0, 0), 64, 200, falloff=1.0), P25_SHADOW_SIZE))

    # Amma prjónar
    def _draw_amma(self, surf):
        fresh = self._p25_fresh("amma")
        self._draw_frame(surf, LA, strings.AMMA)
        self._draw_amma_art(surf)
        meta = self.meta
        levels = {gid: meta.garment_level(gid) for gid in GARMENT_ORDER}
        prev = None if fresh else self._p25_levels
        t = self._t
        if prev is not None:
            for gid, lv in levels.items():
                if lv > prev.get(gid, lv):
                    self._p25_knit[gid] = (t, lv - 1)
        self._p25_levels = levels
        for gid in list(self._p25_knit):
            if fresh or t - self._p25_knit[gid][0] >= KNIT_ANIM_MS:
                del self._p25_knit[gid]
        for i, gid in enumerate(GARMENT_ORDER):
            self._draw_garment_row(surf, i, gid)

    def _amma_frames(self):
        """Amma í stólnum sínum (fjórir prjónarammar), stækkuð ×AMMA_ART_SCALE."""
        def build():
            assets = self.game.assets
            chair = assets.sprite("hub_stoll")
            out = []
            for name in AMMA_KNIT_FRAMES:
                canvas = pygame.Surface(chair.get_size(), pygame.SRCALPHA)
                canvas.fill((0, 0, 0, 0))
                canvas.blit(chair, (0, 0))
                canvas.blit(assets.sprite(name), AMMA_IN_CHAIR)
                out.append(scaled(canvas, AMMA_ART_SCALE))
            return out
        return self._p25_img("amma_frames", build)

    def _draw_amma_art(self, surf):
        t = self._t
        fa, fb = hearth_flicker(t)
        glow = self._p25_img("fire_glow", lambda: soft_glow(AMMA_FIRE_COLOR, AMMA_FIRE_RADIUS,
                                                            AMMA_FIRE_ALPHA))
        glow.set_alpha(max(0, min(255, int(255 * (0.82 + 0.03 * (fa + fb))))))
        surf.blit(glow, glow.get_rect(center=AMMA_FIRE_POS))
        shadow = self._floor_shadow()
        surf.blit(shadow, shadow.get_rect(center=(AMMA_ART_X, AMMA_ART_BOTTOM - 4)))
        k = AMMA_KNIT_SEQ[int(t // AMMA_KNIT_MS) % len(AMMA_KNIT_SEQ)]
        img = self._amma_frames()[k]
        r = img.get_rect(midbottom=(AMMA_ART_X, AMMA_ART_BOTTOM))
        surf.blit(img, r)
        # Hnykillinn rúllar á gólfinu og þráðurinn liggur upp í hendur Ömmu.
        u = math.sin(2 * math.pi * t / YARN_ROLL_MS)
        ball_x = AMMA_YARN_X + int(round(AMMA_YARN_ROLL * u))
        frame = YARN_FRAMES[int(t // AMMA_YARN_FRAME_MS) % len(YARN_FRAMES)]
        ball = self._p25_sprite(frame, AMMA_YARN_SCALE)
        br = ball.get_rect(midbottom=(ball_x, AMMA_ART_BOTTOM))
        hx = r.x + AMMA_HANDS[0] * AMMA_ART_SCALE
        hy = r.y + AMMA_HANDS[1] * AMMA_ART_SCALE
        x0, y0 = br.centerx, br.top + PX
        col = pygame.Color(AMMA_THREAD)
        steps = 16
        for s in range(steps + 1):
            q = s / steps
            x = x0 + (hx - x0) * q
            y = y0 + (hy - y0) * q + AMMA_THREAD_SAG * math.sin(math.pi * q)
            fill_clipped(surf, col, (int(x), int(y), PX, PX))
        surf.blit(ball, br)

    def _garment_icon(self, gid):
        def build():
            base = trimmed(self.game.assets.sprite(GARMENT_SPRITES[gid]))
            k = max(2, min(6, GARMENT_ICON_BOX // max(base.get_size())))
            return scaled(base, k)
        return self._p25_img(("garment", gid), build)

    def _stitch(self, surf, center, filled, scale=1.0):
        """Prjónuð lykkja (V) úr 2 px pixlum: fyllt (gyllt) eða tóm (daufir punktar)."""
        cx, cy = center
        cell = max(1, int(round(PX * scale)))
        w, h = len(STITCH_CELLS[0]) * cell, len(STITCH_CELLS) * cell
        x0, y0 = cx - w // 2, cy - h // 2
        cells = [(rx, ry) for ry, row in enumerate(STITCH_CELLS)
                 for rx, ch in enumerate(row) if ch == "X"]
        if filled:
            edge = pygame.Color(STITCH_EDGE)
            for rx, ry in cells:
                surf.fill(edge, (x0 + rx * cell, y0 + ry * cell + cell, cell, cell))
            body, hi = pygame.Color(STITCH_FILL), pygame.Color(STITCH_HI)
            for rx, ry in cells:
                surf.fill(hi if ry == 0 else body, (x0 + rx * cell, y0 + ry * cell, cell, cell))
        else:
            dim = pygame.Color(STITCH_EMPTY)
            for rx, ry in cells:
                surf.fill(dim, (x0 + rx * cell, y0 + ry * cell, cell, cell))

    def _draw_garment_row(self, surf, i, gid):
        assets = self.game.assets
        meta = self.meta
        rect = amma_row_rect(i)
        focused = i == self.focus
        t = self._t
        draw_panel(surf, rect, focused=focused)
        # Mynd flíkurinnar með hlýjum bjarma (lyftist í fókus).
        box = pygame.Rect(rect.x + GARMENT_BOX_DX, rect.y, GARMENT_ICON_BOX, rect.h)
        glow = self._p25_img("garment_glow", lambda: soft_glow(
            GARMENT_GLOW_COLOR, GARMENT_GLOW_RADIUS, GARMENT_GLOW_ALPHA))
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * (t / GARMENT_PULSE_MS + i * 0.17))
        glow.set_alpha(int(255 * ((0.6 + 0.4 * pulse) if focused else 0.3)))
        surf.blit(glow, glow.get_rect(center=box.center))
        icon = self._garment_icon(gid)
        bob = -int(round(GARMENT_BOB * pulse)) if focused else 0
        surf.blit(icon, icon.get_rect(center=(box.centerx, box.centery + bob)))
        n, e = LA["name"], LA["effect"]
        draw_text(surf, assets, strings.GARMENT_NAMES[gid],
                  (rect.x + GARMENT_NAME_DX, rect.centery), n["size"], UI["text"], "left")
        draw_text(surf, assets, strings.GARMENT_EFFECTS[gid],
                  (rect.x + GARMENT_EFFECT_DX, rect.centery), e["size"], UI["text_dim"], "left")

        # Level sem prjónaðar lykkjur (V) á sömu stöðum og punktarnir áður.
        d = LA["dots"]
        level, top = meta.garment_level(gid), meta.garment_max(gid)
        r = d["radius"]
        knit = self._p25_knit.get(gid)
        centers = [(d["right"] - r - (top - 1 - k) * d["gap"], rect.centery) for k in range(top)]
        for k, c in enumerate(centers):
            filled = k < level
            if knit is not None and k == knit[1] and t - knit[0] < KNIT_YARN_MS:
                filled = False
            self._stitch(surf, c, filled)
        if knit is not None and knit[1] < len(centers):
            self._draw_knitting(surf, rect, box, centers[knit[1]], t - knit[0])

        btn = amma_buy_rect(i)
        draw_panel(surf, btn)
        cost = meta.garment_cost(gid)
        font = assets.font(LA["btn_size"])
        if cost is None:
            label, color = strings.AMMA["full"], UI["text_dim"]
            tx = btn.centerx + (CHECK_W + P25_COIN_GAP) // 2
            draw_text(surf, assets, label, (tx, btn.centery), LA["btn_size"], color)
            self._check(surf, (tx - font.size(label)[0] // 2 - P25_COIN_GAP - CHECK_W,
                               btn.centery))
            return
        label = str(cost)
        ok = meta.can_buy_garment(gid)
        color = COLORS["focus"] if ok else UI["text_dim"]
        coin = self._coin(ok)
        shift = (coin.get_width() + P25_COIN_GAP) // 2
        tr = draw_text(surf, assets, label, (btn.centerx + shift, btn.centery), LA["btn_size"],
                       color)
        surf.blit(coin, coin.get_rect(midright=(tr.left - P25_COIN_GAP, btn.centery)))

    def _coin(self, ok=True):
        coin = self._p25_sprite("silfur", P25_COIN_SCALE)
        if ok:
            return coin
        return self._p25_img("coin_dim", lambda: _tinted(coin, P25_DIM_TINT))

    def _check(self, surf, midleft):
        x, y = midleft
        col = pygame.Color(UI["ok"])
        for k, dy in enumerate(CHECK_DY):
            surf.fill(col, (x + k * PX, y + dy * PX - PX, PX, 2 * PX))

    def _draw_knitting(self, surf, rect, box, target, e):
        """Kaup: garnþráður rennur frá flíkinni að nýju lykkjunni, svo sprettur hún inn."""
        flash = self._p25_img(("flash", rect.size), lambda: _solid(rect.size, KNIT_FLASH_COLOR))
        if e < KNIT_FLASH_MS:
            flash.set_alpha(int(KNIT_FLASH_ALPHA * (1.0 - e / KNIT_FLASH_MS)))
            surf.blit(flash, rect)
        # Þráðurinn liggur neðst í línunni (undir textanum) og stígur upp í lykkjuna í lokin.
        x0, y0 = box.right, rect.bottom - KNIT_LOW_DY
        x1, y1 = target
        col = pygame.Color(AMMA_THREAD)

        def path_y(q):
            return y0 + (y1 - y0) * q ** KNIT_RISE_POW + KNIT_WAVE * math.sin(q * math.pi * 5) * (1 - q)

        if e < KNIT_YARN_MS:
            p = e / KNIT_YARN_MS
            p = 1.0 - (1.0 - p) ** 2
            span = max(1, x1 - x0)
            n = max(1, int(span * p / PX))
            for s in range(n + 1):
                q = s * PX / span
                surf.fill(col, (int(x0 + s * PX), int(path_y(q)), PX, PX))
            ball = self._p25_sprite(YARN_FRAMES[int(e // KNIT_BALL_MS) % 2], KNIT_BALL_SCALE)
            q = n * PX / span
            surf.blit(ball, ball.get_rect(center=(int(x0 + n * PX), int(path_y(q)))))
            return
        q = (e - KNIT_YARN_MS) / max(1, KNIT_ANIM_MS - KNIT_YARN_MS)
        self._stitch(surf, target, True, 1.0 + KNIT_POP * math.sin(math.pi * q))
        pygame.draw.circle(surf, mix(COLORS["focus"], UI["panel"], q), target,
                           int(8 + 14 * q), PX)

    # Vopnakistan
    def _draw_weapons(self, surf):
        fresh = self._p25_fresh("weapons")
        self._draw_frame(surf, LW, strings.WEAPON_CHEST)
        self._draw_chest_art(surf)
        meta = self.meta
        unlocked = {wid for wid in WEAPON_ORDER if meta.weapon_unlocked(wid)}
        prev = None if fresh else self._p25_unlocked
        t = self._t
        if prev is not None:
            for wid in unlocked - prev:
                self._p25_breaks[wid] = t
        self._p25_unlocked = unlocked
        for wid in list(self._p25_breaks):
            if fresh or t - self._p25_breaks[wid] >= LOCK_BREAK_MS:
                del self._p25_breaks[wid]
        self._scroll_to_focus()                          # ── V28 ──
        for i, wid in enumerate(WEAPON_ORDER):
            if self.weapon_visible(i):
                self._draw_weapon_row(surf, i, wid)
        self._draw_chest_arrows(surf)

    def _draw_chest_arrows(self, surf):
        """── V28 ── ▲ ofan við listann ef línur eru fyrir ofan, ▼ neðan við ef fyrir neðan
        (pixel-örvar á 2 px neti)."""
        spec = LW.get("arrows")
        if spec is None:
            return
        color = pygame.Color(COLORS["focus"])
        cell, rows, x = spec["cell"], spec["rows"], spec["x"]
        if self.weapon_scroll > 0:
            for r in range(rows):
                w = (2 * r + 1) * cell
                surf.fill(color, (x - w // 2, spec["up_y"] + r * cell, w, cell))
        if self.weapon_scroll < self.weapon_max_scroll():
            for r in range(rows):
                w = (2 * (rows - 1 - r) + 1) * cell
                surf.fill(color, (x - w // 2, spec["down_y"] + r * cell, w, cell))

    def _draw_chest_art(self, surf):
        t = self._t
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t / CHEST_PULSE_MS)
        glow = self._p25_img("chest_glow", lambda: soft_glow(CHEST_GLOW_COLOR, CHEST_GLOW_RADIUS,
                                                             CHEST_GLOW_ALPHA))
        glow.set_alpha(int(255 * (0.6 + 0.4 * pulse)))
        chest = self._p25_sprite("u_kista_opin", CHEST_ART_SCALE)
        r = chest.get_rect(midbottom=(CHEST_ART_X, CHEST_ART_BOTTOM))
        shadow = self._floor_shadow()
        surf.blit(shadow, shadow.get_rect(center=(CHEST_ART_X, CHEST_ART_BOTTOM - 4)))
        surf.blit(glow, glow.get_rect(center=(r.centerx, r.y + CHEST_GLOW_DY)))
        surf.blit(chest, r)
        # Glitrandi neistar stíga upp úr kistunni.
        spark = self._p25_img("chest_spark", lambda: soft_glow(PALETTE["Y"], 6, 220, steps=6,
                                                               falloff=1.0))
        col = pygame.Color(PALETTE["Y"])
        for n in range(CHEST_SPARKS):
            u = (t / CHEST_SPARK_MS + hash01(n, 11)) % 1.0
            a = math.sin(math.pi * u)
            x = r.x + 18 + int((r.w - 36) * hash01(n, 12)) + int(6 * math.sin(u * 7 + n))
            y = r.y + CHEST_GLOW_DY - int(u * CHEST_SPARK_RISE)
            spark.set_alpha(int(200 * a))
            surf.blit(spark, spark.get_rect(center=(x, y)))
            fill_clipped(surf, col, (x - 1, y - 1, PX, PX))

    def _lock_parts(self):
        def build():
            lock = self._p25_sprite("u_las", LOCK_SCALE)
            w, h = lock.get_size()
            half = w // 2
            return (lock, lock.subsurface((0, 0, half, h)).copy(),
                    lock.subsurface((half, 0, w - half, h)).copy())
        return self._p25_img("lock_parts", build)

    def weapon_socket_rect(self, i):
        """Dökka skálin undir vopnamyndinni í línu vopns i (V28: með skruni)."""
        rect = self.weapon_row_at(i) or weapon_row_rect(i)
        ic = LW["icon"]
        iw, ih = ic["size"]
        box = pygame.Rect(rect.x + ic["dx"], rect.centery - ih // 2, iw, ih)
        socket = pygame.Rect(0, 0, SOCKET_SIZE, SOCKET_SIZE)
        socket.center = box.center
        return socket

    def _draw_weapon_row(self, surf, i, wid):
        assets = self.game.assets
        meta = self.meta
        rect = self.weapon_row_at(i) or weapon_row_rect(i)      # ── V28 ── skrun
        t = self._t
        draw_panel(surf, rect, focused=i == self.focus)
        status = self.weapon_status(wid)
        unlocked = meta.weapon_unlocked(wid)
        ic = LW["icon"]
        socket = self.weapon_socket_rect(i)
        center = socket.center
        notched(surf, SOCKET_FILL, socket, SOCKET_CUT)
        ring = COLORS["focus"] if status == "selected" else UI["line"]
        notched_ring(surf, pygame.Color(ring), socket, SOCKET_CUT)
        img = self._sprite("w_" + wid, ic["sprite_scale"])
        if unlocked:
            glow = self._p25_img(("wglow", wid), lambda: soft_glow(
                WEAPON_COLORS[wid], WEAPON_GLOW_RADIUS, WEAPON_GLOW_ALPHA))
            k = 0.7 + 0.3 * math.sin(2 * math.pi * (t / WEAPON_PULSE_MS + i * 0.23))
            bright = status == "selected" or i == self.focus
            glow.set_alpha(int(255 * (k if bright else 0.5 * k)))
            surf.blit(glow, glow.get_rect(center=center))
            surf.blit(img, img.get_rect(center=center))
        else:
            dark = self._p25_img(("wdark", wid), lambda: silhouette(img, LOCKED_WEAPON))
            surf.blit(dark, dark.get_rect(center=center))
            lock, _, _ = self._lock_parts()
            if status == "buy":
                lock = self._p25_img("lock_gold", lambda: _tinted(lock, LOCK_GOLD_TINT))
            surf.blit(lock, lock.get_rect(bottomright=(socket.right - LOCK_INSET,
                                                       socket.bottom - LOCK_INSET)))
        brk = self._p25_breaks.get(wid)
        if unlocked and brk is not None:
            self._draw_lock_break(surf, socket, img, wid, t - brk)
        if status == "selected":
            sun = self._p25_sprite("u_sol", 1)
            surf.blit(sun, sun.get_rect(center=(socket.right - PX, socket.top + PX)))

        n, st = LW["name"], LW["style"]
        draw_text(surf, assets, strings.WEAPON_NAMES[wid], (rect.x + n["dx"], rect.y + n["dy"]),
                  n["size"], UI["text"], "left")
        draw_text(surf, assets, strings.WEAPON_STYLES[wid],
                  (rect.x + st["dx"], rect.y + st["dy"]), st["size"], UI["text_dim"], "left")
        text, color = self.weapon_status_text(wid)
        s = LW["status"]
        tr = draw_text(surf, assets, text, (rect.right - s["dx"], rect.y + s["dy"]), s["size"],
                       color, "right")
        if status in ("buy", "poor"):
            coin = self._coin(status == "buy")
            surf.blit(coin, coin.get_rect(midright=(tr.left - P25_COIN_GAP, tr.centery)))
        elif status == "locked":
            boss = WEAPONS[wid].get("requires")
            if boss:
                self._draw_boss_mini(surf, boss, tr)

    def boss_mini_rect(self, text_rect):
        """Rammi litlu Boss-myndarinnar vinstra megin við skilyrðistextann."""
        r = pygame.Rect(0, 0, BOSS_MINI_BOX, BOSS_MINI_BOX)
        r.midright = (text_rect.left - BOSS_MINI_GAP, text_rect.centery + BOSS_MINI_DY)
        return r

    def _draw_boss_mini(self, surf, boss, text_rect):
        r = self.boss_mini_rect(text_rect)
        notched(surf, SOCKET_FILL, r, SOCKET_CUT)
        notched_ring(surf, pygame.Color(UI["line"]), r, SOCKET_CUT)
        img = self._p25_img(("boss", boss), lambda: _fit(trimmed(
            self.game.assets.sprite(boss)), BOSS_MINI_BOX - 2 * BOSS_MINI_PAD))
        surf.blit(img, img.get_rect(center=r.center))

    def _draw_lock_break(self, surf, socket, img, wid, e):
        """Vopn keypt: lásinn klofnar og hrynur, vopnið leiftrar."""
        q = min(1.0, e / LOCK_BREAK_MS)
        white = self._p25_img(("wwhite", wid), lambda: silhouette(img, PALETTE["W"]))
        white.set_alpha(int(220 * (1.0 - q)))
        surf.blit(white, white.get_rect(center=socket.center))
        _, left, right = self._lock_parts()
        base = pygame.Rect(0, 0, left.get_width() + right.get_width(), left.get_height())
        base.bottomright = (socket.right - LOCK_INSET, socket.bottom - LOCK_INSET)
        dx = int(LOCK_FLY_PX * q)
        dy = int(LOCK_FALL_PX * q * q) - int(LOCK_HOP_PX * math.sin(math.pi * min(1.0, 2 * q)))
        a = int(255 * (1.0 - q))
        left.set_alpha(a)
        right.set_alpha(a)
        surf.blit(left, (base.x - dx, base.y + dy))
        surf.blit(right, (base.x + left.get_width() + dx, base.y + dy))
        left.set_alpha(255)
        right.set_alpha(255)
        pygame.draw.circle(surf, mix(COLORS["focus"], UI["panel"], q), socket.center,
                           int(SOCKET_SIZE // 2 + LOCK_RING_PX * q), PX)

    def weapon_status_text(self, wid):
        """(texti, litur) hægra megin í línu vopnsins."""
        W = strings.WEAPON_CHEST
        status = self.weapon_status(wid)
        if status == "selected":
            return W["selected"], COLORS["ok"]
        if status == "select":
            return W["select"], UI["text"]
        if status == "locked":
            return strings.WEAPON_REQUIREMENTS[wid], UI["text_dim"]
        cost = str(WEAPONS[wid]["cost"])
        return cost, (UI["text"] if status == "buy" else UI["text_dim"])
