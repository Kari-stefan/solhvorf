"""HUD: lag 6 (kafli 14, HUD-taflan; kafli 20, „Viðmót“).

HUD hlustar á EventBus og spyr leikinn ALDREI um lýsi, líf, silfur eða
cooldowns: hann geymir eigin afrit sem hlustendurnir uppfæra. Staða Sunnu,
hæðin og run-tíminn koma inn sem færibreytur í `draw` (kortið og klukkan
þurfa þau í hverjum ramma). HUD notar ekki myndavélina og hristist því ekki.

Viðbrögð (áfangi 2 · P10): skammlífar hreyfingar sem atburðir ræsa og `update(dt)`
telur niður; þegar hver klárast er einingin bæti fyrir bæti í kyrrstöðuútliti sínu.
Engin hreyfing er í gangi án atburðar (nema hægur púls núverandi herbergis INNAN
ramma kortsins). Tölurnar segja alltaf satt: silfur sem telur upp sýnir aldrei meira
en raunverulegt silfur, og „draugar“ (lýsi, Boss) eru í ljósum lit, aðgreindir frá
fyllingunni sjálfri.

Má flytja inn úr config, strings og world/, ekki úr states/ né entities/.

v3 · V10 (leiðsögn og svörun): `hint(text, urgent=False, hold_ms=None)` og
`dismiss_hint(text)` (víxldofnun á 300 ms), dökkur grunnur undir ábendingu,
`banner(text, ms=None)`; neitun (`flare_denied`, `special_denied`, `brazier_denied`)
hristir reitinn og sýnir sig í `UI["text_dim"]` (rautt aðeins undir `LAMP["low_oil"]`),
og tómur lýsismælirinn púlsar meðan Skuggabaldur er á ferli (`shadow_appeared` til
`shadow_gone`). Tölurnar eru í `config.GUIDE` (efnisskráin, pakkinn v10_guide).
"""

import math

import pygame

from .. import config, content, strings
from ..config import (COLORS, LAMP, OUTLINE, PALETTE, RARITY_COLORS, RUNES, TIMING, UI,
                      WEAPONS, WINDOW)
from ..core.easing import ease_in_out_cubic, ease_out_cubic
from .layout import (BOSS_BAR_MARK_W, BOSS_BAR_NAME_POS, DIM_ALPHA, HUD as L,
                     HUD_SPRITE_SCALE, HUD_TEXT_GAP,
                     SLOT_COST_INSET, SLOT_COST_SIZE, SLOT_LABEL_GAP,
                     TAB_MAP_SCALE, TOAST as TOAST_L)
from ..world.run_context import SEALS_REQUIRED
from . import keylabels
from .glyphs import draw_glyph_px
from .widgets import (BORDER_PX, KNOT_CELLS, KNOT_CENTER, KNOT_COLOR, PX, anchored_rect,
                      draw_panel, snap)

MS_PER_S = 1000.0
SECONDS_PER_MINUTE = 60
HP_PER_HEART = 2
BANNER_FADE_MS = 300            # borðinn dofnar síðustu 300 ms
TEXT_CACHE_MAX = 256
COOLDOWN_ALPHA = 170            # dökk hula yfir tákni meðan cooldown líður
COOLDOWN_ARC_STEPS = 48         # fjöldi punkta á boga hulunnar (heill hringur)
SLOT_KEYS = ("slot_lmb", "slot_rmb", "slot_flare", "slot_dash")
FLARE_ICON = "eldstaedi_lit"
HINT_EPS_MS = 1e-6              # tímamælir ábendingar undir þessu (ms) telst búinn
TOAST_SLIDE_MS = 200            # toast rennur inn að ofan fyrstu 200 ms
TOAST_FADE_MS = 300             # … og dofnar út síðustu 300 ms

# ── Viðbrögð (P10): sjónrænir fastar, ekki spilunartölur ──
WHITE = (255, 255, 255)
# Hjarta tapast: hvítt blikk, brotið (helmingur á hvert líf) fellur og dofnar.
HEART_FLASH_MS = 90
HEART_FLASH_ALPHA = 220
HEART_BREAK_MS = 380
HEART_SHARD_DX = 18             # px sem hvor helmingur rekur út til hliðar á öllum tímanum
HEART_SHARD_V0 = -60.0          # px/s upp í byrjun
HEART_SHARD_G = 650.0           # px/s² niður
HEART_SHARD_FADE_FROM = 0.35    # brotið dofnar frá þessum hluta tímans
HEART_SHAKE_MS = 220            # hjörtun sem eftir eru hristast
HEART_SHAKE_PX = 2.0
HEART_SHAKE_PERIOD_MS = 55
# Hjarta bætist við: sprettur inn með yfirskoti.
HEART_POP_MS = 260
HEART_POP_FROM = 0.45           # byrjunarstærð (hlutfall)
HEART_POP_BACK = 2.2            # yfirskot (ease_out_back)
POP_CACHE_MAX = 64
# Lýsisstika.
OIL_GHOST_MIN = 3.0             # lækkun um ≥ 3 lýsi í einum atburði skilur eftir draug
OIL_GHOST_HOLD_MS = 220
OIL_GHOST_FALL_MS = 380
OIL_GHOST_MIX = 0.45            # draugur: UI["text"] blandað við spjaldið (ljós, ekki gulur)
OIL_GLINT_MIN = 3.0             # hækkun um ≥ 3 lýsi gefur glampa
OIL_GLINT_MS = 420
OIL_GLINT_W = 28
OIL_GLINT_ALPHA = 170
NUMBER_BUMP_MS = 220            # talan hoppar
NUMBER_BUMP_PX = 4
# Silfur.
SILVER_STEP_MS = 45             # ms á hvert silfur sem talið er upp …
SILVER_COUNT_MIN_MS = 180       # … en ekki styttra en þetta
SILVER_COUNT_MAX_MS = 700       # … né lengra (endar alltaf innan 1 s)
SILVER_ICON_BUMP_PX = 6
SILVER_POPUP_MS = 700           # „+n“ svífur upp og dofnar
SILVER_POPUP_RISE_PX = 14
SILVER_POPUP_SIZE = 22
SILVER_POPUP_GAP = 8
SILVER_POPUP_FADE_FROM = 0.45
# Slots: blikk síðustu ms cooldowns, svo nákvæmlega „tilbúið“.
SLOT_READY_FLASH_MS = 150
SLOT_READY_FLASH_ALPHA = 150
SLOT_READY_SLOTS = ("rmb", "flare", "dash")      # LMB (stutt og tíð) blikkar ekki
# Rún tekin.
RUNE_POP_MS = 420
RUNE_POP_FROM = 0.3
RUNE_GLOW_PX = 4                # bjarmi utan um reitinn
RUNE_GLOW_ALPHA = 200
# Innsigli brotið.
SEAL_ANIM_MS = 450
SEAL_BUMP_PX = 5
SEAL_ICON_SIZE = 10             # lítill tígull vinstra megin við teljarann
SEAL_ICON_GAP = 12
SEAL_SPLIT_PX = 10              # helmingarnir fara hvor frá öðrum
SEAL_FALLBACK_W = 110           # breidd textans þegar hann er horfinn (hliðið opið)
# Boss-stika.
BOSS_FILL_MS = 900              # fyllist frá vinstri í innkomu
BOSS_GHOST_HOLD_MS = 350
BOSS_GHOST_FALL_MS = 500
BOSS_GHOST_MIX = 0.55           # draugur: COLORS["heart"] blandað við UI["text"] (ljósbleikur)
BOSS_PHASE_MS = 450
BOSS_PHASE_FLASH_ALPHA = 120
BOSS_PHASE_MARK_W = 6
# Borðar og ábendingar.
BANNER_IN_MS = 180
BANNER_IN_ALPHA0 = 90           # byrjar sýnilegur (en daufur) og rennur niður á sinn stað
BANNER_SLIDE_PX = 8
BANNER_OUT_RISE_PX = 6
HINT_IN_MS = 200
HINT_OUT_MS = 300
SILVER_POPUP_FMT = "+{n}"         # tala, ekki texti
# v3 · V10: grunnur ábendinga í cache (fáir textar) og neitun
HINT_PANEL_CACHE_MAX = 32
DENY_SLOTS = {"flare_denied": "slot_flare", "special_denied": "slot_rmb"}
DENY_SHAKE_CYCLES = 2             # sveiflur hristingsins á deny_shake_ms

# ── v3 · V13: HUD á 2 px neti (pixel-letur, grid í stað sléttra forma) ──
OIL_TOP_COLOR = PALETTE["Y"]      # ljós efri brún lýsisfyllingar (ein UI-pixlaröð, #FFF1B8)
OIL_TOP_DANGER_MIX = 0.45         # … undir low_oil: rauða fyllingin lýst í átt að henni
OIL_FLAME = "hud_oil_flame"       # loginn við enda fyllingar (4 × 6, ×2)
HUD_GRID_SCALE = 2                # takkamerki og logi: einn grid-pixill = einn UI-pixill
DASH_ICON = "hud_dash"            # Dash-táknið (10 × 8) ×HUD_SPRITE_SCALE eins og önnur tákn
SLOT_KEY_SPRITES = {"slot_lmb": "hud_key_lmb", "slot_rmb": "hud_key_rmb",
                    "slot_flare": "hud_key_q", "slot_dash": "hud_key_bil"}
# ── V40 ── aðgerð hvers reits: merkið fylgir bindingunni; með sjálfgefnum lykli (heitið
# eins og strings.HUD[reitur]) er gridið teiknað eins og áður, annars texti
SLOT_ACTIONS = {"slot_lmb": "primary", "slot_rmb": "secondary", "slot_flare": "flare",
                "slot_dash": "dash"}
SLOT_LABEL_TEXT_SIZE = 16
# Hornhnútar reita: holur tígull úr 5 × 5 UI-pixlum með miðju 2 UI-pixla inn frá horni
SLOT_KNOT_CELLS = ((2, 0), (1, 1), (3, 1), (0, 2), (4, 2), (1, 3), (3, 3), (2, 4))
SLOT_KNOT_CORE = (2, 2)
SLOT_KNOT_SIZE = 5
# Boss-stikan: hornhnútar spjaldanna (widgets.KNOT_CELLS) á báðum endum og fasamerki
BOSS_KNOT_CORE = COLORS["heart"]
BOSS_MARK_ROWS = (1, 3, 5, 3, 1)  # tígull fasamerkis: breidd hverrar raðar í UI-pixlum
BOSS_MARK_EDGE = COLORS["bg"]     # dökk brún um tígulinn
# ── V46 ── lítið lýsi: lýsisstikan kippist (dregst saman um 2 px á hæð í 80 ms og aftur
# á 80 ms, einu sinni) við oil_low
OIL_TWITCH_MS = 80
OIL_TWITCH_PX = 2


def _guide(key):
    """Tala leiðsagnarinnar úr config.GUIDE (efnisskráin, v3 · V10)."""
    table = getattr(config, "GUIDE", None)
    if table is None:
        content.ensure_loaded()
        table = config.GUIDE
    return table[key]


def deny_shake(age_ms):
    """Lárétt hliðrun (px) reits sem neitar: deny_shake_px sem deyr út á deny_shake_ms."""
    dur = _guide("deny_shake_ms")
    if age_ms is None or age_ms >= dur or dur <= 0:
        return 0
    k = max(0.0, age_ms) / dur
    return int(round(_guide("deny_shake_px") * math.sin(2 * math.pi * DENY_SHAKE_CYCLES * k)
                     * (1.0 - k)))


def format_time(seconds):
    total = int(seconds)
    return f"{total // SECONDS_PER_MINUTE:02d}:{total % SECONDS_PER_MINUTE:02d}"


def heart_rect(i):
    """Rammi hjarta númer i (0..4): 42 × 48, hlið við hlið frá (24, 14)."""
    x, y = L["hearts"]["pos"]
    w, h = L["hearts"]["size"]
    return pygame.Rect(x + i * w, y, w, h)


def heart_count(max_hp):
    return min(L["hearts"]["max"], max(0, math.ceil(max_hp / HP_PER_HEART)))


def _rgb(color):
    return tuple(pygame.Color(color))[:3]


def _mix(a, b, k):
    """Litur a blandaður við b um k (0 → a, 1 → b), sem (r, g, b)."""
    return tuple(pygame.Color(a).lerp(pygame.Color(b), max(0.0, min(1.0, k))))[:3]


def ease_out_back(t, back=HEART_POP_BACK):
    """0 → 1 með yfirskoti (fer yfir 1 og sest í 1 við t = 1)."""
    t = max(0.0, min(1.0, t)) - 1.0
    return 1.0 + (back + 1.0) * t * t * t + back * t * t


def bump(age_ms, dur_ms, px):
    """Lóðrétt hopp (≤ 0 px): upp og aftur niður á dur_ms; 0 utan tímans."""
    if age_ms is None or age_ms >= dur_ms:
        return 0
    return -int(round(px * math.sin(math.pi * max(0.0, age_ms) / dur_ms)))


def ghost_value(start, real, age_ms, hold_ms, fall_ms):
    """Draugur sem situr á `start` í hold_ms og fellur svo að `real` á fall_ms.
    Aldrei undir raunverulegu gildi."""
    k = (age_ms - hold_ms) / fall_ms if fall_ms > 0 else 1.0
    if k <= 0:
        return max(real, start)
    return max(real, start - (start - real) * ease_in_out_cubic(k))


def _even(v):
    """v3 · V13: lengd námunduð að heilum UI-pixlum (sléttri tölu)."""
    return int(round(v / PX)) * PX


def _cells(surf, color, x0, y0, cells, center=(0, 0)):
    """Fyllir UI-pixla (dálkur, röð) miðað við (x0, y0); `center` er dregið frá."""
    cx, cy = center
    for col, row in cells:
        surf.fill(color, (x0 + (col - cx) * PX, y0 + (row - cy) * PX, PX, PX))


class HUD:
    def __init__(self, assets, bus, minimap):
        self.assets = assets
        self.bus = bus
        self.minimap = minimap
        self.hp = 0
        self.max_hp = 0
        self.oil = 0.0
        self.max_oil = float(LAMP["max_oil"])   # ── V39 ── hámarkslýsi (Tilberasmjör)
        self.silver = 0
        self.floor_index = 1
        self.biome_name = ""
        self.weapon = "atgeir"
        self.seals = 0                      # brotin innsigli á þessari hæð (eining 11)
        self.special_cost = None            # kostnaður RMB með rúnum (special_cost_changed)
        self.runes = []                     # id rúna runsins í röð (eining 10, rune_taken)
        self.time = 0.0                     # eigin klukka HUD (blikk)
        self.banner_text = None
        self.banner_ms = 0.0
        self.darkness = None                # (lit, total) meðan Myrkur Grýlu varir (fastur borði)
        # Ábendingar í fyrsta runi (kafli 14): ein í einu, hver í TIMING["hint_ms"].
        self.hint_text = None
        self.hint_ms = 0.0
        self.hint_queue = []
        # v3 · V10: hver ábending hefur sinn tíma (hold_ms); fyrri dofnar á sama stað
        self._hint_total = float(TIMING["hint_ms"])
        self._hint_hold = {}                # texti → hold_ms (hint(…, hold_ms=…))
        self._hint_fade = None              # [texti, ms eftir, alpha í byrjun]
        self._hint_out = None               # [alpha í byrjun]: sýnd ábending dofnar út
        self._hint_panels = {}              # texti → dökkur grunnur (cache)
        self.shadow_active = False          # Skuggabaldur á ferli (shadow_appeared → _gone)
        # Eining 12 (Boss-stikan): sýnileg frá boss_started þar til boss_defeated.
        self.boss_id = None
        self.boss_hp = 0
        self.boss_max_hp = 0
        self.boss_thresholds = ()
        self.boss_phase = 1                 # phase Bossins (boss_phase), byrjar í 1
        self.cooldowns = {"lmb": [0.0, 0.0], "rmb": [0.0, 0.0],
                          "flare": [0.0, 0.0], "dash": [0.0, 0.0]}   # [eftir, alls] ms
        self._sprites = {}
        self._texts = {}
        self._dim = None
        self._cool = None
        self._slot_dim = None
        # P10: viðbrögð (aldur í ms; None/tómt = ekkert í gangi) og cache þeirra
        self._live = False                  # klukkan hefur gengið (update með dt > 0)
        self._clock = 0.0                   # eigin klukka hreyfinga (s): púls kortsins
        self._fx_cache = {}
        self._pop_cache = {}
        self._clear_anims()
        if bus is not None:
            bus.subscribe("oil_changed", self._on_oil_changed, owner=self)
            bus.subscribe("max_oil_changed", self._on_max_oil_changed, owner=self)   # ── V39 ──
            bus.subscribe("oil_low", self._on_oil_low, owner=self)
            bus.subscribe("oil_empty", self._on_oil_empty, owner=self)
            bus.subscribe("hp_changed", self._on_hp_changed, owner=self)
            bus.subscribe("silver_changed", self._on_silver_changed, owner=self)
            bus.subscribe("dash_used", self._on_dash_used, owner=self)
            bus.subscribe("flare_used", self._on_flare_used, owner=self)
            bus.subscribe("attack_used", self._on_attack_used, owner=self)
            bus.subscribe("room_cleared", self._on_room_cleared, owner=self)
            bus.subscribe("seals_changed", self._on_room_cleared, owner=self)
            bus.subscribe("floor_entered", self._on_floor_entered, owner=self)
            bus.subscribe("special_cost_changed", self._on_special_cost_changed, owner=self)
            bus.subscribe("rune_taken", self._on_rune_taken, owner=self)
            bus.subscribe("boss_started", self._on_boss_started, owner=self)
            bus.subscribe("boss_hp", self._on_boss_hp, owner=self)
            bus.subscribe("boss_defeated", self._on_boss_defeated, owner=self)
            bus.subscribe("boss_phase", self._on_boss_phase, owner=self)
            bus.subscribe("darkness_changed", self._on_darkness_changed, owner=self)
            # v3 · V10: svörun þegar eitthvað virkar ekki og Skuggabaldur
            for event, slot in DENY_SLOTS.items():
                bus.subscribe(event, self._denied_handler(slot), owner=self)
            bus.subscribe("brazier_denied", self._on_brazier_denied, owner=self)
            bus.subscribe("shadow_appeared", self._on_shadow_appeared, owner=self)
            bus.subscribe("shadow_gone", self._on_shadow_gone, owner=self)

    # ── Líftími ───────────────────────────────────
    def reset(self, hp, max_hp, oil, silver, floor_index, biome_name, weapon="atgeir",
              runes=None):
        """Kallað af RunState í byrjun hverrar hæðar (ekki í hverjum ramma)."""
        if runes is not None:
            self.runes = list(runes)
        self.hp = hp
        self.max_hp = max_hp
        self.oil = float(oil)
        self.silver = silver
        self.floor_index = floor_index
        self.biome_name = biome_name
        self.weapon = weapon
        self.banner_text = None
        self.banner_ms = 0.0
        self.darkness = None
        self.boss_id = None
        self.shadow_active = False          # v3 · V10: Skuggabaldur fylgir ekki milli hæða
        for cd in self.cooldowns.values():
            cd[0] = cd[1] = 0.0
        self._clear_anims()

    def _clear_anims(self):
        self._heart_breaks = []             # [aldur, hólf, hlið (-1 vinstri / 1 hægri)]
        self._heart_flash = {}              # hólf → aldur
        self._heart_pops = {}               # hólf → aldur
        self._heart_shake = None            # aldur
        self._oil_ghost = None              # [upphafsgildi, aldur]
        self._oil_glint = None              # aldur
        self._oil_bump = None               # aldur
        self._oil_twitch = None             # ── V46 ── aldur kippsins við oil_low
        self._silver_count = None           # [frá, aldur, lengd]
        self._silver_bump = None            # aldur
        self._silver_popup = None           # [n, aldur]
        self._rune_pops = {}                # rune_id → aldur
        self._seal_anim = None              # aldur
        self._clear_boss_anims()
        self._banner_in = None              # aldur
        # v3 · V10: neitun (aldur í ms)
        self._deny_slots = {}               # "slot_flare"/"slot_rmb" → aldur hristings
        self._oil_deny = None               # lýsismælirinn blikkar
        self._prompt_deny = None            # [aldur, texti neitunar, [E]-textinn sem víkur]

    def _clear_boss_anims(self):
        self._boss_fill = None              # aldur fyllingar í innkomu
        self._boss_ghost = None             # [upphafsgildi, aldur]
        self._boss_phase_fx = None          # [aldur, x striks sem farið var yfir eða None]

    @property
    def animating(self):
        """True meðan einhver hreyfing (viðbragð við atburði) er í gangi."""
        return bool(self._heart_breaks or self._heart_flash or self._heart_pops
                    or self._rune_pops or any(v is not None for v in (
                        self._heart_shake, self._oil_ghost, self._oil_glint, self._oil_bump,
                        self._silver_count, self._silver_bump, self._silver_popup,
                        self._seal_anim, self._boss_fill, self._boss_ghost,
                        self._boss_phase_fx, self._banner_in, self._oil_twitch))
                    or self._hint_animating()
                    or bool(self._deny_slots) or self._oil_deny is not None
                    or self._prompt_deny is not None or self.shadow_active)

    def close(self):
        if self.bus is not None:
            self.bus.unsubscribe_owner(self)

    def update(self, dt):
        ms = dt * MS_PER_S
        if dt > 0:
            self._live = True
            self._clock += dt
            self._update_anims(ms)
        self.time += dt
        if self.banner_text is not None:
            self.banner_ms -= ms
            if self.banner_ms <= 0:
                self.banner_text = None
                self.banner_ms = 0.0
        for cd in self.cooldowns.values():
            if cd[0] > 0:
                cd[0] = max(0.0, cd[0] - ms)
        if self._hint_fade is not None:
            self._hint_fade[1] -= ms
            if self._hint_fade[1] <= HINT_EPS_MS:
                self._hint_fade = None
        if self.hint_text is not None:
            self.hint_ms -= ms
            if self.hint_ms <= HINT_EPS_MS:
                self.hint_text = None
                self.hint_ms = 0.0
                self._hint_out = None
                self._next_hint()
                if self.hint_text is None:
                    self._hint_fade = None  # ábendingakassinn er tómur án ábendingar (I16)

    def _update_anims(self, ms):
        """Telur hreyfingarnar fram um ms og hendir þeim sem eru búnar."""
        if self._heart_breaks:
            for b in self._heart_breaks:
                b[0] += ms
            self._heart_breaks = [b for b in self._heart_breaks if b[0] < HEART_BREAK_MS]
        for table, dur in ((self._heart_flash, HEART_FLASH_MS), (self._heart_pops, HEART_POP_MS),
                           (self._rune_pops, RUNE_POP_MS)):
            if table:
                for key in list(table):
                    table[key] += ms
                    if table[key] >= dur:
                        del table[key]

        def tick(age, dur):
            if age is None:
                return None
            age += ms
            return age if age < dur else None

        self._heart_shake = tick(self._heart_shake, HEART_SHAKE_MS)
        self._oil_glint = tick(self._oil_glint, OIL_GLINT_MS)
        self._oil_bump = tick(self._oil_bump, NUMBER_BUMP_MS)
        self._oil_twitch = tick(self._oil_twitch, 2 * OIL_TWITCH_MS)     # ── V46 ──
        self._silver_bump = tick(self._silver_bump, NUMBER_BUMP_MS)
        self._seal_anim = tick(self._seal_anim, SEAL_ANIM_MS)
        self._banner_in = tick(self._banner_in, BANNER_IN_MS)
        self._boss_fill = tick(self._boss_fill, BOSS_FILL_MS)
        # v3 · V10: neitun
        if self._deny_slots:
            shake = _guide("deny_shake_ms")
            for key in list(self._deny_slots):
                self._deny_slots[key] += ms
                if self._deny_slots[key] >= shake:
                    del self._deny_slots[key]
        self._oil_deny = tick(self._oil_deny, _guide("deny_oil_ms"))
        if self._prompt_deny is not None:
            self._prompt_deny[0] += ms
            if self._prompt_deny[0] >= _guide("deny_prompt_ms"):
                self._prompt_deny = None
        if self._oil_ghost is not None:
            self._oil_ghost[1] += ms
            if self._oil_ghost[1] >= OIL_GHOST_HOLD_MS + OIL_GHOST_FALL_MS:
                self._oil_ghost = None
        if self._boss_ghost is not None:
            self._boss_ghost[1] += ms
            if self._boss_ghost[1] >= BOSS_GHOST_HOLD_MS + BOSS_GHOST_FALL_MS:
                self._boss_ghost = None
        if self._boss_phase_fx is not None:
            self._boss_phase_fx[0] += ms
            if self._boss_phase_fx[0] >= BOSS_PHASE_MS:
                self._boss_phase_fx = None
        if self._silver_count is not None:
            self._silver_count[1] += ms
            if self._silver_count[1] >= self._silver_count[2]:
                self._silver_count = None
        if self._silver_popup is not None:
            self._silver_popup[1] += ms
            if self._silver_popup[1] >= SILVER_POPUP_MS:
                self._silver_popup = None

    def _hint_animating(self):
        if self._hint_fade is not None:
            return True
        if self.hint_text is None:
            return False
        return (self._hint_out is not None or self._hint_total - self.hint_ms < HINT_IN_MS
                or self.hint_ms < HINT_OUT_MS)

    def hint_alpha(self):
        """255 meðan ábendingin sést; dofnar inn fyrstu HINT_IN_MS og út síðustu HINT_OUT_MS.
        Eftir dismiss_hint dofnar hún úr því sem hún var á hint_fade_ms (v3 · V10)."""
        if self.hint_text is None:
            return 0
        if self._hint_out is not None:
            fade = float(_guide("hint_fade_ms"))
            k = max(0.0, self.hint_ms) / fade if fade > 0 else 0.0
            return max(0, min(255, int(round(self._hint_out[0] * min(1.0, k)))))
        shown = self._hint_total - self.hint_ms
        k = min(1.0, max(0.0, shown / HINT_IN_MS), max(0.0, self.hint_ms / HINT_OUT_MS))
        return max(0, min(255, int(round(255 * k))))

    def hint_fade_alpha(self):
        """Alpha fyrri ábendingarinnar sem dofnar út (víxldofnun), 0 ef engin."""
        f = self._hint_fade
        if f is None:
            return 0
        fade = float(_guide("hint_fade_ms"))
        k = max(0.0, f[1]) / fade if fade > 0 else 0.0
        return max(0, min(255, int(round(f[2] * min(1.0, k)))))

    def oil_ghost_value(self):
        """Lýsisgildið sem draugurinn nær að (≥ raunverulegt lýsi), eða raunverulegt lýsi."""
        g = self._oil_ghost
        if g is None:
            return self.oil
        return ghost_value(g[0], self.oil, g[1], OIL_GHOST_HOLD_MS, OIL_GHOST_FALL_MS)

    def boss_ghost_value(self):
        """HP sem draugur Boss-stikunnar nær að (≥ boss_hp), eða boss_hp."""
        g = self._boss_ghost
        if g is None:
            return self.boss_hp
        return ghost_value(g[0], self.boss_hp, g[1], BOSS_GHOST_HOLD_MS, BOSS_GHOST_FALL_MS)

    def _crossed_mark_x(self, phase):
        """x striksins sem farið var yfir þegar phase hófst (þröskuldar í lækkandi röð)."""
        xs = sorted(zip(self.boss_thresholds, self.boss_mark_xs()), reverse=True)
        i = phase - 2
        return xs[i][1] if 0 <= i < len(xs) else None

    def hint(self, text, urgent=False, hold_ms=None):
        """Ábending (kafli 14): sýnd í TIMING["hint_ms"] (eða hold_ms); bíður ef önnur er
        sýnd (FIFO). v3 · V10: urgent=True tekur við STRAX og sú sem var sýnd dofnar út á
        hint_fade_ms á sama stað (víxldofnun)."""
        if hold_ms is not None:
            self._hint_hold[text] = float(hold_ms)
        if not urgent:
            self.hint_queue.append(text)
            if self.hint_text is None:
                self._next_hint()
            return
        if text in self.hint_queue:
            self.hint_queue = [t for t in self.hint_queue if t != text]
        if self.hint_text == text and self._hint_out is None:
            return                          # þegar sýnd
        if self.hint_text is not None:
            self._hint_fade = [self.hint_text, float(_guide("hint_fade_ms")),
                               self.hint_alpha()]
        self._show_hint(text)

    def dismiss_hint(self, text):
        """v3 · V10: ábendingin er búin (leikmaðurinn gerði hlutinn). Sýnd ábending dofnar
        út á hint_fade_ms úr því sem hún er (næsta í röðinni víxldofnar inn); í biðröð er
        henni eytt."""
        if text in self.hint_queue:
            self.hint_queue = [t for t in self.hint_queue if t != text]
            self._hint_hold.pop(text, None)
        if self.hint_text != text or self._hint_out is not None:
            return
        alpha = self.hint_alpha()
        fade = float(_guide("hint_fade_ms"))
        if self.hint_queue:
            self._hint_fade = [text, fade, alpha]
            self.hint_text = None
            self._next_hint()
        else:
            self._hint_out = [alpha]
            self.hint_ms = fade

    def _show_hint(self, text):
        self.hint_text = text
        self._hint_total = self._hint_hold.pop(text, float(TIMING["hint_ms"]))
        self.hint_ms = self._hint_total
        self._hint_out = None

    def _next_hint(self):
        if self.hint_queue:
            self._show_hint(self.hint_queue.pop(0))

    def banner(self, text, ms=None):
        """Borði í ms (None: TIMING["room_banner_ms"] eins og áður; v3 · V10)."""
        self.banner_text = text
        self.banner_ms = float(TIMING["room_banner_ms"] if ms is None else ms)
        self._banner_in = 0.0

    @staticmethod
    def long_banner_ms():
        """Lengd löngu borðanna (bragur, Galdraveður, Haugbúi, Boli): GUIDE["addon_banner_ms"]."""
        return _guide("addon_banner_ms")

    # ── Hlustendur ────────────────────────────────
    def _on_max_oil_changed(self, max_oil, **_):     # ── V39 ──
        self.max_oil = max(1.0, float(max_oil))

    def _on_oil_changed(self, oil, **_):
        old, new = self.oil, float(oil)
        self.oil = new
        delta = new - old
        if delta <= -OIL_GHOST_MIN:
            start = old
            if self._oil_ghost is not None:
                start = max(start, self.oil_ghost_value())
            self._oil_ghost = [start, 0.0]
            self._oil_bump = 0.0
        elif delta >= OIL_GLINT_MIN:
            self._oil_glint = 0.0
            self._oil_bump = 0.0
            if self._oil_ghost is not None and self._oil_ghost[0] <= new:
                self._oil_ghost = None

    def _on_oil_low(self, **_):
        self.banner(strings.BANNERS["low_oil"])
        self._oil_twitch = 0.0              # ── V46 ── einn kippur

    def oil_twitch_px(self):
        """── V46 ── Hve mikið (UI-px, 0 eða 2) lýsisstikan hefur dregist saman á hæð: rís
        í OIL_TWITCH_PX á OIL_TWITCH_MS og fellur aftur á OIL_TWITCH_MS (á 2 px neti)."""
        age = self._oil_twitch
        if age is None:
            return 0
        k = age / OIL_TWITCH_MS if age < OIL_TWITCH_MS else 2.0 - age / OIL_TWITCH_MS
        return _even(max(0.0, min(1.0, k)) * OIL_TWITCH_PX)

    def _on_oil_empty(self, **_):
        self.banner(strings.BANNERS["no_oil"])

    def _on_hp_changed(self, hp, max_hp, **_):
        old_hp, old_max = self.hp, self.max_hp
        self.hp = hp
        self.max_hp = max_hp
        cells = heart_count(max_hp)
        if hp < old_hp:
            # Hvert líf sem tapast er helmingur hjarta: líf p er í hólfi p // 2,
            # vinstri helmingur ef p er slétt, annars hægri.
            for p in range(max(0, int(hp)), int(old_hp)):
                cell = p // HP_PER_HEART
                if cell >= cells:
                    continue
                side = -1 if p % HP_PER_HEART == 0 else 1
                self._heart_breaks.append([0.0, cell, side])
                self._heart_flash[cell] = 0.0
                self._heart_pops.pop(cell, None)
            if hp > 0:
                self._heart_shake = 0.0
        else:
            old_cells = heart_count(old_max)
            for cell in range(cells):
                before = max(0, min(HP_PER_HEART, old_hp - cell * HP_PER_HEART))
                after = max(0, min(HP_PER_HEART, hp - cell * HP_PER_HEART))
                if after > before or cell >= old_cells:
                    self._heart_pops[cell] = 0.0

    def _on_silver_changed(self, silver, **_):
        shown = self.silver_shown()
        diff = silver - self.silver
        self.silver = silver
        if diff > 0:
            dur = max(SILVER_COUNT_MIN_MS, min(SILVER_COUNT_MAX_MS,
                                               SILVER_STEP_MS * (silver - shown)))
            self._silver_count = [shown, 0.0, float(dur)]
            self._silver_bump = 0.0
            pop = self._silver_popup
            if pop is not None and pop[1] < SILVER_POPUP_MS * SILVER_POPUP_FADE_FROM:
                diff += pop[0]              # „+n“ safnast meðan það fyrra er enn skýrt
            self._silver_popup = [diff, 0.0]
        else:
            self._silver_count = None       # eyðsla: talan fer strax í rétt gildi
            self._silver_popup = None

    def silver_shown(self):
        """Talan sem er sýnd: telur upp í heilum þrepum að raunverulegu silfri og fer
        aldrei yfir það (meginregla 4 í kafla 14)."""
        c = self._silver_count
        if c is None:
            return self.silver
        start, age, dur = c
        if age >= dur or start >= self.silver:
            return self.silver
        k = age / dur
        return min(self.silver, int(start + math.floor((self.silver - start) * k)))

    def _on_room_cleared(self, seals=None, **_):
        if seals is not None:
            seals = int(seals)
            if seals > self.seals:
                self._seal_anim = 0.0
            self.seals = seals

    def _on_special_cost_changed(self, cost, **_):
        self.special_cost = cost

    def _on_rune_taken(self, rune_id, **_):
        if rune_id not in self.runes:
            self.runes.append(rune_id)
            self._rune_pops[rune_id] = 0.0

    def _on_floor_entered(self, **_):
        self.seals = 0

    def _on_boss_started(self, boss_id, max_hp, thresholds=(), **_):
        self.boss_id = boss_id
        self.boss_max_hp = max_hp
        self.boss_hp = max_hp
        self.boss_thresholds = tuple(thresholds)
        self.boss_phase = 1
        self._clear_boss_anims()
        if self._live:                      # fersk HUD án klukku sýnir kyrrstöðu
            self._boss_fill = 0.0

    def _on_boss_phase(self, phase, boss_id=None, **_):
        if boss_id is None or boss_id == self.boss_id:
            old = self.boss_phase
            self.boss_phase = int(phase)
            if self.boss_phase > old and self.boss_id is not None:
                self._boss_phase_fx = [0.0, self._crossed_mark_x(self.boss_phase)]

    def _on_boss_hp(self, hp, max_hp=None, **_):
        old = self.boss_hp
        self.boss_hp = hp
        if max_hp is not None:
            self.boss_max_hp = max_hp
        if self.boss_id is not None and hp < old:
            start = old
            if self._boss_ghost is not None:
                start = max(start, self.boss_ghost_value())
            self._boss_ghost = [start, 0.0]

    def _on_boss_defeated(self, **_):
        self.boss_id = None
        self._clear_boss_anims()
        if self.minimap is not None and hasattr(self.minimap, "mark_stairs"):
            self.minimap.mark_stairs()

    def _on_darkness_changed(self, active, lit=0, total=0, **_):
        self.darkness = (int(lit), int(total)) if active else None

    # ── v3 · V10: neitun og Skuggabaldur ──────────
    def _denied_handler(self, slot):
        def handler(**_):
            self._deny_slots[slot] = 0.0
            if slot == "slot_flare":
                self._oil_deny = 0.0        # lýsismælirinn blikkar með Blossareitnum
        return handler

    def _on_brazier_denied(self, cost=None, **_):
        cost = LAMP["brazier_cost"] if cost is None else cost
        if float(cost).is_integer():        # ── V23 ── D: virki kostnaðurinn (Dagur: 5)
            cost = int(cost)
        self._prompt_deny = [0.0, strings.PROMPTS["brazier_poor"].format(cost=cost),
                             strings.PROMPTS["brazier"].format(cost=cost)]

    def _on_shadow_appeared(self, **_):
        self.shadow_active = True

    def _on_shadow_gone(self, **_):
        self.shadow_active = False

    def deny_color(self):
        """Litur neitunar: UI["text_dim"]; rautt aðeins þegar lýsi < LAMP["low_oil"]
        (rautt þýðir hætta)."""
        return COLORS["danger"] if self.oil_low else UI["text_dim"]

    def slot_shake(self, key):
        """Lárétt hliðrun reitsins `key` meðan hann neitar (0 annars)."""
        return deny_shake(self._deny_slots.get(key))

    def prompt_deny_text(self, prompt):
        """(texti, litur, hliðrun) [E]-ábendingarinnar: neitun eldstæðis í
        deny_prompt_ms í stað "[E] Kveikja …", annars óbreytt."""
        deny = self._prompt_deny
        if deny is None or prompt != deny[2]:
            return prompt, UI["text"], 0
        return deny[1], self.deny_color(), deny_shake(deny[0])

    def shadow_pulse_alpha(self):
        """Alpha púlsins á tómum lýsismæli meðan Skuggabaldur er á ferli (0 annars)."""
        if not self.shadow_active:
            return 0
        k = 0.5 + 0.5 * math.sin(2 * math.pi * TIMING["low_oil_blink_hz"] * self.time)
        return int(round(_guide("shadow_pulse_alpha") * k))

    def darkness_text(self):
        """Fasti borði Myrkursins („Kveiktu á eldstæðunum!  n / 4“) eða None."""
        if self.darkness is None:
            return None
        lit, total = self.darkness
        return strings.HUD["darkness"].format(text=strings.BANNERS["gryla_phase3"],
                                              n=lit, total=total)

    def boss_title(self):
        """Titill Boss-stikunnar: „GRÝLA · 3. fasi: Myrkrið“, „NÁTTTRÖLLIÐ · 1. fasi“."""
        if self.boss_id is None:
            return None
        name = strings.ENEMY_NAMES.get(self.boss_id, self.boss_id).upper()
        title = strings.HUD["boss_title"].format(name=name, n=self.boss_phase)
        phase_name = strings.BOSS_PHASE_NAMES.get(self.boss_id, {}).get(self.boss_phase)
        if phase_name:
            title = strings.HUD["boss_phase_name"].format(title=title, phase=phase_name)
        return title

    @property
    def boss_bar_visible(self):
        return self.boss_id is not None

    def boss_bar_inner(self):
        rect = pygame.Rect(L["boss_bar"]["rect"])
        return rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX)

    def boss_fill_rect(self):
        """Fylling Boss-stikunnar í hlutfalli við hp."""
        inner = self.boss_bar_inner()
        frac = self.boss_hp / self.boss_max_hp if self.boss_max_hp > 0 else 0.0
        inner.w = _even(inner.w * max(0.0, min(1.0, frac)))     # V13: 2 px net
        return inner

    def boss_mark_xs(self):
        """x-hnit strika við phase-þröskulda (thresholds / max_hp af breidd stikunnar)."""
        rect = pygame.Rect(L["boss_bar"]["rect"])
        if self.boss_max_hp <= 0:
            return []
        return [rect.x + int(round(rect.w * t / self.boss_max_hp)) for t in self.boss_thresholds]

    def seals_text(self):
        """„Innsigli n / 4“, eða None þegar hliðið er opið (öll innsigli brotin)."""
        if self.seals >= SEALS_REQUIRED:
            return None
        return strings.HUD["seals"].format(n=self.seals, total=SEALS_REQUIRED)

    def _start_cooldown(self, slot, ms):
        ms = float(ms or 0.0)
        self.cooldowns[slot] = [ms, ms]

    def _on_dash_used(self, cooldown_ms=0.0, **_):
        self._start_cooldown("dash", cooldown_ms)

    def _on_flare_used(self, cooldown_ms=0.0, **_):
        self._start_cooldown("flare", cooldown_ms)

    def _on_attack_used(self, slot, cooldown_ms=0.0, **_):
        if slot in ("lmb", "rmb"):
            self._start_cooldown(slot, cooldown_ms)

    def cooldown_fraction(self, slot):
        """Hlutfall cooldowns sem er eftir (1 → 0); 0 þegar slotið er tilbúið."""
        left, total = self.cooldowns[slot]
        return left / total if total > 0 and left > 0 else 0.0

    # ── Stöður sem teikningin les ─────────────────
    @property
    def oil_low(self):
        return self.oil < LAMP["low_oil"]

    def oil_color(self):
        return COLORS["danger"] if self.oil_low else COLORS["focus"]

    def oil_fill_visible(self):
        """Undir low_oil blikkar fyllingin low_oil_blink_hz sinnum á sekúndu."""
        if not self.oil_low:
            return True
        return (self.time * TIMING["low_oil_blink_hz"]) % 1.0 < 0.5

    def rmb_cost(self):
        if self.special_cost is not None:
            return self.special_cost
        return WEAPONS[self.weapon]["rmb"]["cost"]

    def rmb_cost_text(self):
        """Kostnaðurinn án aukastafa nema þess þurfi (5.6)."""
        cost = round(float(self.rmb_cost()), 1)
        text = str(int(cost)) if cost == int(cost) else f"{cost:.1f}"
        return strings.HUD["rmb_cost"].format(cost=text)

    def rmb_cost_color(self):
        return COLORS["danger"] if self.oil < self.rmb_cost() else COLORS["focus"]

    def banner_alpha(self):
        if self.banner_text is None:
            return 0
        if self.banner_ms >= BANNER_FADE_MS:
            return 255
        return max(0, int(round(255 * self.banner_ms / BANNER_FADE_MS)))

    # ── Cache ─────────────────────────────────────
    def _sprite(self, name, gray=False):
        key = (name, gray)
        img = self._sprites.get(key)
        if img is None:
            base = self.assets.sprite(name)
            if gray:
                base = base.copy()
                outline = _rgb(OUTLINE)
                line = _rgb(UI["line"])
                w, h = base.get_size()
                for y in range(h):
                    for x in range(w):
                        c = base.get_at((x, y))
                        if c.a > 0 and tuple(c)[:3] != outline:
                            base.set_at((x, y), (*line, c.a))
            w, h = base.get_size()
            img = pygame.transform.scale(base, (w * HUD_SPRITE_SCALE, h * HUD_SPRITE_SCALE))
            self._sprites[key] = img
        return img

    def _text(self, text, size, color):
        text = keylabels.render(text)       # ── V40 ── lykill: textinn eftir skiptingu
        key = (text, size, color)
        img = self._texts.get(key)
        if img is None:
            if len(self._texts) >= TEXT_CACHE_MAX:
                self._texts.clear()
            img = self.assets.font(size).render(text, True, pygame.Color(color))
            img = img.copy()            # V13: eigið afrit (set_alpha í _blit_text)
            self._texts[key] = img
        return img

    def _blit_text(self, surf, text, pos, size, color, align="center", alpha=255):
        img = self._text(text, size, color)
        rect = anchored_rect(img.get_size(), pos, align)      # V13: 2 px net
        if alpha < 255:
            if alpha <= 0:
                return rect
            # Alpha á myndinni í cache (ekkert nýtt Surface), svo fyrra gildi aftur.
            before = img.get_alpha()
            img.set_alpha(alpha)
            surf.blit(img, rect)
            img.set_alpha(before)
            return rect
        surf.blit(img, rect)
        return rect

    @staticmethod
    def _blit_alpha(surf, img, pos, alpha, area=None):
        """Blittar img (úr cache) með alpha og skilar honum í fyrra horf."""
        if alpha <= 0:
            return
        if alpha >= 255:
            surf.blit(img, pos, area)
            return
        before = img.get_alpha()
        img.set_alpha(int(alpha))
        surf.blit(img, pos, area)
        img.set_alpha(before)

    def _blit_icon(self, surf, img, box):
        """Sprite ×3 þar sem 16 × 16 gridið fyllir 48 × 48 box (útlínan utan við)."""
        surf.blit(img, (box[0] - HUD_SPRITE_SCALE, box[1] - HUD_SPRITE_SCALE))

    # ── Cache hreyfinga (búið til einu sinni) ─────
    def _fx(self, key, build):
        img = self._fx_cache.get(key)
        if img is None:
            img = build()
            self._fx_cache[key] = img
        return img

    def _grid(self, name, scale=HUD_GRID_SCALE, outline=False):
        """v3 · V13: grid viðmótsins (content/packs/v13_ui.py), ×scale; með `outline`
        fylgir dökk 1 px útlína gridsins (eins og sprites)."""
        def build():
            try:
                base = self.assets.sprite(name, outline=outline)
            except KeyError:
                content.ensure_loaded()
                base = self.assets.sprite(name, outline=outline)
            w, h = base.get_size()
            return pygame.transform.scale(base, (w * scale, h * scale))
        return self._fx(("grid", name, scale, outline), build)

    def _slot_frame(self, size):
        """v3 · V13: spjald reits með hornhnútum (holur tígull í hverju horni)."""
        def build():
            w, h = size
            img = pygame.Surface(size)
            draw_panel(img, pygame.Rect(0, 0, w, h))
            ring = pygame.Color(KNOT_COLOR)
            core = pygame.Color(UI["panel"])
            n = SLOT_KNOT_SIZE
            for sx, sy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                for col, row in SLOT_KNOT_CELLS + (SLOT_KNOT_CORE,):
                    x = col * PX if not sx else w - (n - col) * PX
                    y = row * PX if not sy else h - (n - row) * PX
                    img.fill(core if (col, row) == SLOT_KNOT_CORE else ring, (x, y, PX, PX))
            return img
        return self._fx(("slot_frame", tuple(size)), build)

    def _white(self, name):
        """Hvít skuggamynd sprites (×3) með sömu alpha-pixlum: blikk."""
        def build():
            img = self._sprite(name).copy()
            img.fill((*WHITE, 0), special_flags=pygame.BLEND_RGBA_MAX)
            return img
        return self._fx(("white", name), build)

    def _heart_half(self, side):
        """Vinstri (-1) eða hægri (1) helmingur fulls hjarta (×3)."""
        def build():
            full = self._sprite("hjarta")
            hw = full.get_width() // 2
            if side < 0:
                area = (0, 0, hw, full.get_height())
            else:
                area = (hw, 0, full.get_width() - hw, full.get_height())
            return full.subsurface(area).copy()
        return self._fx(("half", side), build)

    def _heart_cell(self, state):
        """Heil mynd hólfs („full“, „half“, „gray“) eins og kyrrstaðan teiknar það."""
        def build():
            full = self._sprite("hjarta")
            gray = self._sprite("hjarta", gray=True)
            if state == "full":
                return full.copy()
            if state == "gray":
                return gray.copy()
            img = gray.copy()
            hw = full.get_width() // 2
            img.fill((0, 0, 0, 0), (0, 0, hw, img.get_height()))
            img.blit(full, (0, 0), (0, 0, hw, full.get_height()))
            return img
        return self._fx(("cell", state), build)

    def _scaled(self, key, img, size):
        k = (key, size)
        out = self._pop_cache.get(k)
        if out is None:
            if len(self._pop_cache) >= POP_CACHE_MAX:
                self._pop_cache.clear()
            out = pygame.transform.scale(img, (size, size))
            self._pop_cache[k] = out
        return out

    def _overlay(self, size, color):
        """Einlitur ferhyrningur (cache) sem er blittaður með alpha."""
        def build():
            s = pygame.Surface(size)
            s.fill(color)
            return s
        return self._fx(("overlay", tuple(size), tuple(color)), build)

    def _glint(self, h):
        def build():
            s = pygame.Surface((OIL_GLINT_W, h), pygame.SRCALPHA)
            for x in range(0, OIL_GLINT_W, PX):         # V13: 2 px dálkar
                k = 1.0 - abs((x + PX / 2) / OIL_GLINT_W * 2.0 - 1.0)
                s.fill((*WHITE, int(round(OIL_GLINT_ALPHA * k))), (x, 0, PX, h))
            return s
        return self._fx(("glint", h), build)

    def _glow(self, size, color):
        """Rammi (bjarmi) utan um reit: RUNE_GLOW_PX breiður, sterkastur næst reitnum."""
        rgb = _rgb(color)

        def build():
            w, h = size
            g = RUNE_GLOW_PX
            s = pygame.Surface((w + 2 * g, h + 2 * g), pygame.SRCALPHA)
            s.fill((*rgb, 0))
            for i in range(0, g, PX):                   # V13: hringir í 2 px þrepum
                a = int(round(255 * (i + PX) / g))
                pygame.draw.rect(s, (*rgb, a), (i, i, w + 2 * (g - i), h + 2 * (g - i)), PX)
            return s
        return self._fx(("glow", tuple(size), rgb), build)

    def _seal_half(self, side):
        """Vinstri eða hægri helmingur lítils tíguls í COLORS["focus"]."""
        def build():
            n = SEAL_ICON_SIZE // PX             # V13: tígull úr UI-pixlum
            s = pygame.Surface((n * PX, n * PX), pygame.SRCALPHA)
            s.fill((0, 0, 0, 0))
            c = n // 2
            color = pygame.Color(COLORS["focus"])
            for row in range(n):
                for col in range(n):
                    if abs(col - c) + abs(row - c) <= c and (col <= c if side < 0 else col >= c):
                        s.fill(color, (col * PX, row * PX, PX, PX))
            return s
        return self._fx(("seal", side), build)

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, floor, player_pos, time_s, prompt=None, reveal_all=False,
             map_held=False):
        self._draw_hearts(surf)
        self._draw_oil(surf)
        self._draw_silver(surf)
        if floor is not None and floor.rooms and self.minimap is not None:
            if self._live:
                self.minimap.draw_small(surf, floor, player_pos, reveal_all, t=self._clock)
            else:
                self.minimap.draw_small(surf, floor, player_pos, reveal_all)
        self._draw_floor_label(surf, time_s)
        if floor is not None and floor.rooms:
            self._draw_seals(surf)
        self._draw_runes(surf)
        self._draw_slots(surf)
        self._draw_boss_bar(surf)
        self._draw_banner(surf)
        self._draw_hints(surf)
        if prompt:
            spec = L["prompt"]
            text, color, dx = self.prompt_deny_text(prompt)
            x, y = spec["pos"]
            self._blit_text(surf, text, (x + dx, y), spec["size"], color, spec["align"])
        if self._heart_flash or self._heart_breaks:
            self._draw_heart_breaks(surf)   # brotin falla yfir lýsisstikuna (augnablik)
        if map_held and floor is not None and floor.rooms and self.minimap is not None:
            if self._dim is None:
                self._dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
                self._dim.fill((0, 0, 0, DIM_ALPHA))
            surf.blit(self._dim, (0, 0))
            self.minimap.draw_large(surf, pygame.Rect((0, 0), WINDOW), floor,
                                    player_pos, TAB_MAP_SCALE, reveal_all)

    def _heart_shake_offset(self):
        age = self._heart_shake
        if age is None:
            return 0, 0
        amp = HEART_SHAKE_PX * (1.0 - age / HEART_SHAKE_MS)
        a = 2 * math.pi * age / HEART_SHAKE_PERIOD_MS
        return int(round(amp * math.sin(a))), int(round(0.5 * amp * math.cos(a)))

    def _draw_hearts(self, surf):
        full = self._sprite("hjarta")
        gray = self._sprite("hjarta", gray=True)
        half_w = full.get_width() // 2
        sx, sy = self._heart_shake_offset()
        for i in range(heart_count(self.max_hp)):
            rect = heart_rect(i)
            hp_here = self.hp - i * HP_PER_HEART
            pop = self._heart_pops.get(i)
            if pop is not None:
                self._draw_heart_pop(surf, rect, hp_here, pop)
                continue
            if hp_here > 0 and (sx or sy):
                rect = rect.move(sx, sy)
            if hp_here >= HP_PER_HEART:
                self._blit_icon(surf, full, rect)
            elif hp_here <= 0:
                self._blit_icon(surf, gray, rect)
            else:
                x, y = rect.x - HUD_SPRITE_SCALE, rect.y - HUD_SPRITE_SCALE
                surf.blit(full, (x, y), (0, 0, half_w, full.get_height()))
                surf.blit(gray, (x + half_w, y), (half_w, 0, gray.get_width() - half_w,
                                                  gray.get_height()))

    def _draw_heart_pop(self, surf, rect, hp_here, age):
        state = "full" if hp_here >= HP_PER_HEART else ("gray" if hp_here <= 0 else "half")
        img = self._heart_cell(state)
        w = img.get_width()
        k = ease_out_back(age / HEART_POP_MS)
        size = max(1, int(round(w * (HEART_POP_FROM + (1.0 - HEART_POP_FROM) * k))))
        scaled = self._scaled(state, img, size)
        cx = rect.x - HUD_SPRITE_SCALE + w / 2
        cy = rect.y - HUD_SPRITE_SCALE + w / 2
        surf.blit(scaled, (int(round(cx - size / 2)), int(round(cy - size / 2))))

    def _draw_heart_breaks(self, surf):
        half_w = self._sprite("hjarta").get_width() // 2
        for age, cell, side in self._heart_breaks:
            if age < HEART_FLASH_MS:
                continue                    # brotið sést þegar blikkið er búið
            rect = heart_rect(cell)
            t = age / MS_PER_S
            k = age / HEART_BREAK_MS
            x = rect.x - HUD_SPRITE_SCALE + (0 if side < 0 else half_w)
            dx = side * HEART_SHARD_DX * ease_out_cubic(k)
            dy = HEART_SHARD_V0 * t + 0.5 * HEART_SHARD_G * t * t
            if k < HEART_SHARD_FADE_FROM:
                fade = 1.0
            else:
                fade = max(0.0, 1.0 - (k - HEART_SHARD_FADE_FROM) / (1.0 - HEART_SHARD_FADE_FROM))
            self._blit_alpha(surf, self._heart_half(side),
                             (int(round(x + dx)), int(round(rect.y - HUD_SPRITE_SCALE + dy))),
                             int(round(255 * fade)))
        for cell, age in self._heart_flash.items():
            rect = heart_rect(cell)
            a = HEART_FLASH_ALPHA * (1.0 - age / HEART_FLASH_MS)
            self._blit_alpha(surf, self._white("hjarta"),
                             (rect.x - HUD_SPRITE_SCALE, rect.y - HUD_SPRITE_SCALE),
                             int(round(a)))

    def oil_fill_rect(self):
        """Fyllingin innan rammans í hlutfalli við lýsi."""
        rect = pygame.Rect(L["oil_bar"]["rect"])
        inner = rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX)
        frac = max(0.0, min(1.0, self.oil / self.max_oil))
        inner.w = _even(inner.w * frac)                  # V13: heilir UI-pixlar
        twitch = self.oil_twitch_px()                    # ── V46 ── kippur (innan rammans)
        if twitch:
            inner.y += twitch // 2 if twitch > PX else twitch
            inner.h -= twitch
        return inner

    def oil_ghost_rect(self):
        """Draugur lýsisstikunnar: frá enda fyllingar að draugsgildinu (eða None)."""
        if self._oil_ghost is None:
            return None
        rect = pygame.Rect(L["oil_bar"]["rect"])
        inner = rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX)
        fill = self.oil_fill_rect()
        frac = max(0.0, min(1.0, self.oil_ghost_value() / self.max_oil))
        right = inner.x + _even(inner.w * frac)
        if right <= fill.right:
            return None
        return pygame.Rect(fill.right, inner.y, right - fill.right, inner.h)

    def _draw_oil(self, surf):
        spec = L["oil_bar"]
        rect = pygame.Rect(spec["rect"])
        draw_panel(surf, rect)
        color = self.oil_color()
        fill = self.oil_fill_rect()
        ghost = self.oil_ghost_rect()
        if ghost is not None:
            surf.fill(_mix(UI["text"], UI["panel"], OIL_GHOST_MIX), ghost)
        if fill.w > 0 and self.oil_fill_visible():
            surf.fill(pygame.Color(color), fill)
            # V13: ljós efri brún (ein UI-pixlaröð) og logi við enda fyllingar
            top = OIL_TOP_COLOR if not self.oil_low else _mix(COLORS["danger"], OIL_TOP_COLOR,
                                                              OIL_TOP_DANGER_MIX)
            surf.fill(pygame.Color(top), (fill.x, fill.y, fill.w, PX))
            if self._oil_glint is not None:
                self._draw_glint(surf, fill)
            self._draw_oil_flame(surf, rect, fill)
        pulse = self.shadow_pulse_alpha()
        if pulse > 0:                       # v3 · V10: tómur mælir púlsar (Skuggabaldur)
            inner = rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX)
            self._blit_alpha(surf, self._overlay(inner.size, _rgb(COLORS["danger"])),
                             inner.topleft, pulse)
        if self._oil_deny is not None:      # v3 · V10: neitun Blossa: mælirinn blikkar
            color = self.deny_color()
            pygame.draw.rect(surf, pygame.Color(color), rect, BORDER_PX)
        dy = bump(self._oil_bump, NUMBER_BUMP_MS, NUMBER_BUMP_PX)
        self._blit_text(surf, str(int(math.floor(self.oil))),
                        (rect.right + HUD_TEXT_GAP, rect.centery + dy),
                        spec["text_size"], color, "left")

    def _draw_oil_flame(self, surf, rect, fill):
        """v3 · V13: loginn (hud_oil_flame ×2) miðjaður á enda fyllingar, innan rammans."""
        img = self._grid(OIL_FLAME, outline=True)        # útlínan: sést á gulri fyllingu
        inner = rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX)
        x = snap(fill.right - img.get_width() // 2)
        y = snap(fill.centery - img.get_height() // 2)
        old_clip = surf.get_clip()
        surf.set_clip(inner.clip(old_clip) if old_clip else inner)
        try:
            surf.blit(img, (x, y))
        finally:
            surf.set_clip(old_clip)

    def _draw_glint(self, surf, fill):
        img = self._glint(fill.h)
        k = ease_out_cubic(self._oil_glint / OIL_GLINT_MS)
        x = snap(fill.x - OIL_GLINT_W + int(round((fill.w + OIL_GLINT_W) * k)))
        old_clip = surf.get_clip()
        surf.set_clip(fill.clip(old_clip) if old_clip else fill)
        try:
            surf.blit(img, (x, fill.y))
        finally:
            surf.set_clip(old_clip)

    def _draw_silver(self, surf):
        spec = L["silver"]
        rect = pygame.Rect(spec["rect"])
        icon_dy = bump(self._silver_bump, NUMBER_BUMP_MS, SILVER_ICON_BUMP_PX)
        self._blit_icon(surf, self._sprite("silfur"), rect.move(0, icon_dy))
        num = self._blit_text(surf, str(self.silver_shown()),
                              (rect.right + HUD_TEXT_GAP, rect.centery),
                              spec["text_size"], UI["text"], "left")
        pop = self._silver_popup
        if pop is not None:
            n, age = pop
            k = age / SILVER_POPUP_MS
            rise = SILVER_POPUP_RISE_PX * ease_out_cubic(k)
            if k < SILVER_POPUP_FADE_FROM:
                fade = 1.0
            else:
                fade = max(0.0, 1.0 - (k - SILVER_POPUP_FADE_FROM) / (1.0 - SILVER_POPUP_FADE_FROM))
            self._blit_text(surf, SILVER_POPUP_FMT.format(n=n),
                            (num.right + SILVER_POPUP_GAP, int(round(rect.centery - rise))),
                            SILVER_POPUP_SIZE, COLORS["silver"], "left",
                            alpha=int(round(255 * fade)))

    def _draw_floor_label(self, surf, time_s):
        spec = L["floor_label"]
        text = strings.HUD["floor_label"].format(n=self.floor_index, biome=self.biome_name)
        self._blit_text(surf, text, spec["pos"], spec["size"], UI["text"], spec["align"])
        x, y = spec["pos"]
        self._blit_text(surf, format_time(time_s), (x, y + spec["line_h"]), spec["size"],
                        UI["text"], spec["align"])

    def _draw_seals(self, surf):
        text = self.seals_text()
        spec = L["seals"]
        x, y = spec["pos"]
        age = self._seal_anim
        left = None
        if text is not None:
            dy = bump(age, SEAL_ANIM_MS, SEAL_BUMP_PX)
            r = self._blit_text(surf, text, (x, y + dy), spec["size"], COLORS["focus"],
                                spec["align"])
            left = r.left
        if age is None:
            return
        # Lítill tígull vinstra megin við teljarann brotnar í tvennt og dofnar.
        if left is None:
            left = x - SEAL_FALLBACK_W
        k = age / SEAL_ANIM_MS
        n = SEAL_ICON_SIZE
        cx = left - SEAL_ICON_GAP - n / 2
        split = SEAL_SPLIT_PX * ease_out_cubic(k)
        a = int(round(255 * (1.0 - k)))
        for side in (-1, 1):
            px = cx - n / 2 + side * split
            py = y - n / 2 + split * 0.6
            self._blit_alpha(surf, self._seal_half(side), (int(round(px)), int(round(py))), a)

    def rune_rects(self):
        """[(rune_id, Rect)] reita einingar 10: mest 8 nýjustu, hægrijafnað í (1248, 648)
        og nýjasta rúnin lengst til hægri."""
        spec = L["runes"]
        shown = self.runes[-spec["max"]:]
        w, h = spec["size"]
        right, top = spec["pos"]
        n = len(shown)
        return [(rid, pygame.Rect(right - (n - i) * w, top, w, h)) for i, rid in enumerate(shown)]

    def _draw_runes(self, surf):
        spec = L["runes"]
        pad = spec["glyph_pad"]
        for rid, rect in self.rune_rects():
            draw_panel(surf, rect)
            color = RARITY_COLORS[RUNES[rid]["rarity"]]
            glyph = rect.inflate(-2 * pad, -2 * pad)
            age = self._rune_pops.get(rid)
            if age is not None:
                k = ease_out_back(age / RUNE_POP_MS)
                s = RUNE_POP_FROM + (1.0 - RUNE_POP_FROM) * k
                g = pygame.Rect(0, 0, max(PX, _even(glyph.w * s)), max(PX, _even(glyph.h * s)))
                g.center = glyph.center
                g.topleft = (snap(g.x), snap(g.y))      # V13: 2 px net
                glyph = g.clip(rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX))
                self._blit_alpha(surf, self._glow(rect.size, color),
                                 (rect.x - RUNE_GLOW_PX, rect.y - RUNE_GLOW_PX),
                                 int(round(RUNE_GLOW_ALPHA * (1.0 - age / RUNE_POP_MS))))
            draw_glyph_px(surf, rid, glyph, color, pen=spec["glyph_width"])   # V13

    def ready_flash_alpha(self, slot):
        """Blikk síðustu SLOT_READY_FLASH_MS cooldowns (0 → hámark → 0 um leið og
        slotið verður tilbúið), svo nákvæmlega „tilbúið“ útlit. 0 utan þess."""
        if slot not in SLOT_READY_SLOTS:
            return 0
        left, total = self.cooldowns[slot]
        if left <= 0 or total < 2 * SLOT_READY_FLASH_MS or left >= SLOT_READY_FLASH_MS:
            return 0
        return int(round(SLOT_READY_FLASH_ALPHA * math.sin(math.pi * left / SLOT_READY_FLASH_MS)))

    def _draw_slots(self, surf):
        weapon_icon = self._sprite("w_" + self.weapon)
        for key in SLOT_KEYS:
            rect = pygame.Rect(L[key]["rect"])
            dx = self.slot_shake(key)       # v3 · V10: reitur sem neitar hristist
            if dx:
                rect = rect.move(snap(dx), 0)
            surf.blit(self._slot_frame(rect.size), rect)     # V13: reitur með hornhnútum
            if key == "slot_lmb":
                surf.blit(weapon_icon, weapon_icon.get_rect(center=rect.center))
                self._draw_dim(surf, rect, self.cooldown_fraction("lmb"))
            elif key == "slot_rmb":
                surf.blit(weapon_icon, weapon_icon.get_rect(center=rect.center))
                self._draw_cooldown(surf, rect, self.cooldown_fraction("rmb"))
            elif key == "slot_flare":
                icon = self._sprite(FLARE_ICON)
                surf.blit(icon, icon.get_rect(center=rect.center))
                self._draw_cooldown(surf, rect, self.cooldown_fraction("flare"))
            else:
                self._draw_dash_icon(surf, rect)
                self._draw_cooldown(surf, rect, self.cooldown_fraction("dash"))
            flash = self.ready_flash_alpha(key[len("slot_"):])
            if flash > 0:
                inner = rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX)
                self._blit_alpha(surf, self._overlay(inner.size, _rgb(UI["text"])),
                                 inner.topleft, flash)
            if key == "slot_rmb":
                ix, iy = SLOT_COST_INSET
                self._blit_text(surf, self.rmb_cost_text(),
                                (rect.right - ix, rect.y + iy), SLOT_COST_SIZE,
                                self.rmb_cost_color(), "right")
            # V13: takkamerki sem grid (mús, Q, BIL) í stað texta (strings.HUD[key])
            # ── V40 ── annar lykill en sjálfgefinn: heiti hans sem texti (í cache)
            pos = (rect.centerx, rect.bottom + SLOT_LABEL_GAP)
            text = keylabels.label(SLOT_ACTIONS[key], upper=True)
            if text != strings.HUD[key]:
                self._blit_text(surf, text, pos, SLOT_LABEL_TEXT_SIZE, UI["text"])
                continue
            label = self._grid(SLOT_KEY_SPRITES[key])
            surf.blit(label, anchored_rect(label.get_size(), pos))

    def _draw_dash_icon(self, surf, rect):
        """V13: tvöföld ör sem grid (hud_dash) ×HUD_SPRITE_SCALE, eins og önnur tákn."""
        icon = self._sprite(DASH_ICON)
        surf.blit(icon, icon.get_rect(center=rect.center))

    def _draw_dim(self, surf, rect, frac):
        """Grunnárás: hálfgegnsæ dökk hula yfir öllu slotinu meðan cooldown líður."""
        if frac <= 0:
            return
        inner = rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX)
        if self._slot_dim is None or self._slot_dim.get_size() != inner.size:
            self._slot_dim = pygame.Surface(inner.size, pygame.SRCALPHA)
            self._slot_dim.fill((0, 0, 0, COOLDOWN_ALPHA))
        surf.blit(self._slot_dim, inner.topleft)

    def _draw_cooldown(self, surf, rect, frac):
        """Dökk hula sem hverfur réttsælis frá toppi (cooldown fyllist réttsælis)."""
        if frac <= 0:
            return
        inner = rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX)
        if self._cool is None or self._cool.get_size() != inner.size:
            self._cool = pygame.Surface(inner.size, pygame.SRCALPHA)
        layer = self._cool
        layer.fill((0, 0, 0, 0))
        w, h = inner.size
        cx, cy = w / 2, h / 2
        r = math.hypot(w, h)            # nær út í öll horn; klippt við rammann
        # Hulan þekur síðasta hluta hringsins: frá (1 − frac) × 360° að 360°, réttsælis frá toppi.
        start = (1.0 - frac) * 2 * math.pi
        steps = max(2, int(math.ceil(COOLDOWN_ARC_STEPS * frac)))
        pts = [(cx, cy)]
        for i in range(steps + 1):
            a = start + (2 * math.pi - start) * i / steps
            pts.append((cx + r * math.sin(a), cy - r * math.cos(a)))
        pygame.draw.polygon(layer, (0, 0, 0, COOLDOWN_ALPHA), pts)
        surf.blit(layer, inner.topleft)

    def banner_offset(self):
        """Lóðrétt hliðrun borðans (px): rennur niður á sinn stað í byrjun og lyftist
        örlítið meðan hann dofnar út; 0 þess á milli."""
        dy = 0
        if self._banner_in is not None:
            k = ease_out_cubic(self._banner_in / BANNER_IN_MS)
            dy -= int(round(BANNER_SLIDE_PX * (1.0 - k)))
        if self.banner_text is not None and self.banner_ms < BANNER_FADE_MS:
            dy -= int(round(BANNER_OUT_RISE_PX * (1.0 - max(0.0, self.banner_ms) / BANNER_FADE_MS)))
        return dy

    def _draw_banner(self, surf):
        spec = L["banner"]
        fixed = self.darkness_text()
        if fixed is not None:
            # Fasti borðinn víkur ekki: venjulegir borðar sjást ekki á meðan.
            self._blit_text(surf, fixed, spec["pos"], spec["size"], COLORS["focus"],
                            spec["align"])
            return
        alpha = self.banner_alpha()
        if alpha <= 0:
            return
        if self._banner_in is not None:
            k = ease_out_cubic(self._banner_in / BANNER_IN_MS)
            alpha = min(alpha, int(round(BANNER_IN_ALPHA0 + (255 - BANNER_IN_ALPHA0) * k)))
        x, y = spec["pos"]
        self._blit_text(surf, self.banner_text, (x, y + self.banner_offset()), spec["size"],
                        UI["text"], spec["align"], alpha=alpha)

    # ── Ábendingar (kafli 14; v3 · V10: grunnur og víxldofnun) ──
    def _hint_panel(self, text):
        """Dökkur grunnur undir ábendingunni: textinn + hint_panel_pad á hvorri hlið,
        fylltur UI["panel"] (ógegnsær; alpha við blit). Ein mynd per texta í cache."""
        img = self._hint_panels.get(text)
        if img is None:
            if len(self._hint_panels) >= HINT_PANEL_CACHE_MAX:
                self._hint_panels.clear()
            spec = L["hint"]
            tw, th = self._text(text, spec["size"], COLORS["focus"]).get_size()
            pad = _guide("hint_panel_pad")
            img = pygame.Surface((tw + 2 * pad, th + 2 * pad))
            img.fill(pygame.Color(UI["panel"]))
            self._hint_panels[text] = img
        return img

    def hint_panel_rect(self, text):
        spec = L["hint"]
        return self._hint_panel(text).get_rect(center=spec["pos"])

    def _draw_hint_line(self, surf, text, alpha):
        spec = L["hint"]
        if alpha > 0:
            panel = self._hint_panel(text)
            self._blit_alpha(surf, panel, self.hint_panel_rect(text).topleft,
                             int(round(_guide("hint_panel_alpha") * alpha / 255)))
        self._blit_text(surf, text, spec["pos"], spec["size"], COLORS["focus"],
                        spec["align"], alpha=alpha)

    def _draw_hints(self, surf):
        """Fyrri ábendingin (dofnar út) undir þeirri sem er sýnd, hvor á sínum grunni,
        aðeins meðan þær sjást."""
        if self._hint_fade is not None:
            self._draw_hint_line(surf, self._hint_fade[0], self.hint_fade_alpha())
        if self.hint_text is not None:
            self._draw_hint_line(surf, self.hint_text, self.hint_alpha())

    def _boss_grow_w(self):
        """Breidd sem fyllingin hefur náð í innkomu (None utan hennar)."""
        if self._boss_fill is None:
            return None
        inner = self.boss_bar_inner()
        return _even(inner.w * ease_out_cubic(self._boss_fill / BOSS_FILL_MS))

    def boss_display_fill_rect(self):
        """Fyllingin sem er teiknuð: eins og boss_fill_rect, en vex frá vinstri í innkomu."""
        fill = self.boss_fill_rect()
        grow = self._boss_grow_w()
        if grow is not None:
            fill.w = min(fill.w, grow)
        return fill

    def boss_ghost_rect(self):
        """Draugur Boss-stikunnar: frá enda fyllingar að draugsgildinu (eða None)."""
        if self._boss_ghost is None or self.boss_max_hp <= 0:
            return None
        inner = self.boss_bar_inner()
        fill = self.boss_display_fill_rect()
        frac = max(0.0, min(1.0, self.boss_ghost_value() / self.boss_max_hp))
        right = inner.x + _even(inner.w * frac)
        grow = self._boss_grow_w()
        if grow is not None:
            right = min(right, inner.x + grow)
        if right <= fill.right:
            return None
        return pygame.Rect(fill.right, inner.y, right - fill.right, inner.h)

    def _draw_boss_bar(self, surf):
        if not self.boss_bar_visible:
            return
        spec = L["boss_bar"]
        rect = pygame.Rect(spec["rect"])
        draw_panel(surf, rect)
        ghost = self.boss_ghost_rect()
        if ghost is not None:
            surf.fill(_mix(COLORS["heart"], UI["text"], BOSS_GHOST_MIX), ghost)
        fill = self.boss_display_fill_rect()
        if fill.w > 0:
            surf.fill(pygame.Color(COLORS["heart"]), fill)
        phase = self._boss_phase_fx
        if phase is not None:
            inner = self.boss_bar_inner()
            a = BOSS_PHASE_FLASH_ALPHA * (1.0 - phase[0] / BOSS_PHASE_MS)
            self._blit_alpha(surf, self._overlay(inner.size, _rgb(UI["text"])),
                             inner.topleft, int(round(a)))
        if phase is not None and phase[1] is not None:
            k = phase[0] / BOSS_PHASE_MS
            w = _even(BOSS_BAR_MARK_W + (BOSS_PHASE_MARK_W - BOSS_BAR_MARK_W) * (1.0 - k))
            surf.fill(_mix(COLORS["focus"], UI["text"], k),
                      (snap(snap(phase[1]) + PX // 2 - w // 2), rect.y - PX, w,
                       rect.h + 2 * PX))
        for x in self.boss_mark_xs():
            self._draw_phase_mark(surf, x, rect)
        self._draw_boss_knots(surf, rect)
        self._blit_text(surf, self.boss_title(), BOSS_BAR_NAME_POS, spec["name_size"],
                        UI["text"])

    @staticmethod
    def _draw_phase_mark(surf, x, rect):
        """V13: fasamerki, tígull úr UI-pixlum (BOSS_MARK_ROWS) með dökkri brún, miðjaður
        á UI-pixlinum sem x lendir í, á miðlínu stikunnar."""
        cx, cy = snap(x), snap(rect.centery)
        edge = (1,) + tuple(w + 2 for w in BOSS_MARK_ROWS) + (1,)
        for widths, color in ((edge, BOSS_MARK_EDGE), (BOSS_MARK_ROWS, UI["text"])):
            c = pygame.Color(color)
            m = len(widths) // 2
            for i, w in enumerate(widths):
                surf.fill(c, (cx - (w // 2) * PX, cy + (i - m) * PX, w * PX, PX))

    @staticmethod
    def _draw_boss_knots(surf, rect):
        """V13: hornhnútar spjaldanna (widgets.KNOT_CELLS) á báðum endum stikunnar,
        lóðrétt á miðlínu; innan í hnútnum spjaldlitur og rauð miðja."""
        ring, inside = pygame.Color(KNOT_COLOR), pygame.Color(UI["panel"])
        core = pygame.Color(BOSS_KNOT_CORE)
        center = (KNOT_CENTER, KNOT_CENTER)
        near = tuple((KNOT_CENTER + dc, KNOT_CENTER + dr)
                     for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        cy = snap(rect.centery)
        for cx in (rect.x, rect.right - PX):
            _cells(surf, inside, cx, cy, near, center)
            _cells(surf, ring, cx, cy, KNOT_CELLS, center)
            _cells(surf, core, cx, cy, (center,), center)


# ── Toast (kafli 14): achievement opnað ──────────────
def toast_rect():
    return pygame.Rect(L["toast"]["rect"])


def toast_offset(t):
    """Lóðrétt hliðrun (px, ≤ 0) toastsins t ms eftir að það birtist: rennur inn að
    ofan fyrstu TOAST_SLIDE_MS (ease-out), svo 0."""
    if t >= TOAST_SLIDE_MS:
        return 0
    rect = toast_rect()
    k = max(0.0, t) / TOAST_SLIDE_MS
    k = 1.0 - (1.0 - k) ** 2
    return -int(round((rect.bottom) * (1.0 - k)))


def toast_alpha(t, duration=UI["toast_ms"]):
    """255 meðan toastið sést; dofnar í 0 síðustu TOAST_FADE_MS."""
    left = duration - t
    if left <= 0:
        return 0
    if left >= TOAST_FADE_MS:
        return 255
    return int(255 * left / TOAST_FADE_MS)


# ── V08 ── tilkynning ("text", titill, lína): rauður rammi, lína stytt frá vinstri
TOAST_TEXT_MARGIN = 20          # lína tilkynningar er mest toast_rect().w − 20 px
TOAST_ELLIPSIS = "…"


def toast_line_fit(font, text, max_w):
    """text óbreytt ef það kemst fyrir í max_w px, annars stytt frá vinstri með „…“:
    lengsti endinn sem kemst fyrir (slóð: mappan aftast sést)."""
    if font.size(text)[0] <= max_w:
        return text
    lo, hi = 1, len(text)          # minnsta i þar sem „…“ + text[i:] kemst fyrir
    while lo < hi:
        mid = (lo + hi) // 2
        if font.size(TOAST_ELLIPSIS + text[mid:])[0] <= max_w:
            hi = mid
        else:
            lo = mid + 1
    return TOAST_ELLIPSIS + text[lo:]


# ── V21 ── toast opnana ("unlock", titill, lína) með ramma í UI["ok"] (rautt = hætta)
_TEXT_TOAST_BORDER = {"text": "danger", "unlock": "ok"}


def _is_text_toast(item):
    return isinstance(item, tuple) and len(item) == 3 and item[0] in _TEXT_TOAST_BORDER


def draw_toast(surf, assets, achievement_id, t):
    """Teiknar toast achievement_id, t ms eftir að það birtist (440, 20, 400 × 56):
    bakgrunnur UI["panel"], rammi í UI["ok"], „Achievement opnað“ og nafnið. V08:
    ("text", titill, lína) teiknar titil og línu í stað þeirra, með ramma í
    UI["danger"]; of löng lína er stytt frá vinstri með „…“."""
    alpha = toast_alpha(t)
    if alpha <= 0:
        return None
    rect = toast_rect()
    if _is_text_toast(achievement_id):                       # ── V08 ──
        kind, title, name = achievement_id
        border = UI[_TEXT_TOAST_BORDER[kind]]
        name = toast_line_fit(assets.font(TOAST_L["name"]["size"]), name,
                              rect.w - TOAST_TEXT_MARGIN)
    else:
        entry = strings.ACHIEVEMENTS.get(achievement_id)
        title = strings.TOAST["title"]
        name = entry["name"] if entry else str(achievement_id)
        border = UI["ok"]
    layer = _toast_layer(assets, rect.size, title, name, border)
    layer.set_alpha(alpha)
    rect.y += toast_offset(t)
    surf.blit(layer, rect)
    return rect


# ── Samsetning bylgju 4 ── toastið sem sést er teiknað einu sinni og blittað (engin ný
# Surface í hverjum ramma; með opnunum V21 koma fleiri toasts í röð en áður)
_TOAST_CACHE = {"key": None, "layer": None}


def _toast_layer(assets, size, title, name, border):
    """Mynd toastsins (bakgrunnur, rammi, titill og lína), í cache meðan sama toast sést."""
    key = (id(assets), tuple(size), title, name, border)
    if _TOAST_CACHE["key"] == key:
        return _TOAST_CACHE["layer"]
    layer = pygame.Surface(size, pygame.SRCALPHA)
    layer.fill(pygame.Color(UI["panel"]))
    pygame.draw.rect(layer, pygame.Color(border), layer.get_rect(), TOAST_L["border"])
    cx = size[0] // 2
    for text, spec, color in ((title, TOAST_L["title"], UI["text_dim"]),
                              (name, TOAST_L["name"], UI["text"])):
        img = assets.font(spec["size"]).render(text, True, pygame.Color(color))
        layer.blit(img, anchored_rect(img.get_size(), (cx, spec["dy"])))     # V13: 2 px net
    _TOAST_CACHE.update(key=key, layer=layer)
    return layer
