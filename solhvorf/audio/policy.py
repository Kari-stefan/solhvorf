"""Hljóðstjórn (v3 · V07): fráteknar rásir, forgangur og mörk hvers hljóðs.

Rásir mixersins:
  0      drón (lykkja biome)
  1      Boss-lag
  2–5    tónlistarstofnar (V15)
  6      umhverfi svæðis (V45: amb_hraun, amb_is, amb_hellir, amb_badstofa)
  7      hjartsláttur og Skuggabaldur (V22, V37)
  8      eldstæði (V45: snarkið amb_badstofa, samtímis lykkju svæðisins)
  9 …    hljóðbrellur (16 rásir við 25 rása mixer)

v3 · V45 (umhverfi, ducking og staðsett hljóð): tölurnar hér að neðan (DUCK_*, AMB_*,
FIRE_*, PAN_*, NEAR/FAR, FOCUS_FADE_MS) og föllin `fire_gain`, `distance_gain`, `pan_of`
og `stereo_gains`. Hrein rökfræði, ekkert pygame.

Forgangur brellu (hærra = mikilvægara): 3 = hætta og stórir atburðir, 2 = högg og
afleiðingar, 1 = tíð hreyfing, upptaka og valmynd, 0 = frátekið fyrir fótatak og
`clink` (V22). Sé engin brellurás laus er stolið frá brellunni með lægstan forgang
(elstu fyrst, líka þegar forgangurinn er jafn forgangi nýja hljóðsins); hafi nýja
hljóðið lægri forgang en allt sem spilar er því sleppt.

`priority_of` og `limits_of` lesa fyrst lykla í uppskriftinni (`sounds.RECIPES`), svo
að hljóð úr efnisskránni beri sín eigin gildi, svo töflurnar hér og loks sjálfgildin
í `config.AUDIO`.
"""

from ..config import AUDIO
from . import sounds

RESERVED_CHANNELS = 9                # v3 · V45: 8 → 9 (rás 8 = eldstæði)
DRONE_CHANNEL = 0
BOSS_CHANNEL = 1
STEM_CHANNELS = (2, 3, 4, 5)
AMBIENT_CHANNEL = 6
HEART_CHANNEL = 7
FIRE_CHANNEL = 8                     # v3 · V45
SFX_CHANNELS = 16
# AUDIO["mixer_channels"] fer úr 16 í 24 við samsetningu bylgju 1 og í 25 í V45; þangað
# til (og alltaf) fá brellurnar minnst SFX_CHANNELS rásir utan fráteknu rásanna.
MIN_MIXER_CHANNELS = RESERVED_CHANNELS + SFX_CHANNELS

PRIORITY = {
    # 3: hætta, viðvaranir og stórir atburðir
    "player_hurt": 3, "low_oil": 3, "telegraph": 3, "shadow": 3, "steal": 3,
    "boss_intro": 3, "boss_phase": 3, "boss_die": 3, "victory": 3, "game_over": 3,
    # 2: högg og afleiðingar
    "hit": 2, "crit": 2, "enemy_die": 2, "explosion": 2, "flare": 2, "petrify": 2,
    "rune": 2, "door_lock": 2, "room_clear": 2,
    # 1: tíð hreyfing, upptaka og valmynd
    "swing": 1, "dash": 1, "throw": 1, "oil": 1, "silver": 1, "ignite": 1, "snuff": 1,
    "ui_move": 1, "ui_select": 1, "ui_back": 1,
    # 0: frátekið fyrir fótatak og clink (V22)
}
DEFAULT_PRIORITY = 1                 # id sem hvorki uppskrift né tafla nefnir
# Mörk per hljóð: {id: {"retrigger_ms": ms, "max_same": n}}; tómt = sjálfgildin gilda.
LIMITS = {}

# Samlagning í sama ramma: beiðni innan retrigger_ms hækkar eintakið sem er í gangi.
BOOST_STEP_DB = 1.5
BOOST_MAX_DB = 6.0
BOOST_STEP_GAIN = 10.0 ** (BOOST_STEP_DB / 20.0)
BOOST_MAX_GAIN = 10.0 ** (BOOST_MAX_DB / 20.0)
MAX_CHANNEL_VOLUME = 1.0


# ── V45 · ducking ──────────────────────────────────
# Þessi hljóð lækka tónlist (rásir 0–5) og umhverfi (6, 8) um DUCK_DB í lengd hljóðsins
# + DUCK_TAIL_MS, með DUCK_RAMP_MS rampi niður og upp. EKKI sting_boss_* (þeir leiða inn
# í Boss-lagið) og ekki rás 7 (hjartsláttur, Skuggabaldur).
DUCK_IDS = frozenset(("sting_sigur", "sting_daudi", "sting_run", "sting_haed",
                      "sting_innsigli", "sting_afrek", "player_hurt", "boss_phase",
                      "lamp_out"))
DUCK_DB = 6.0
DUCK_GAIN = 10.0 ** (-DUCK_DB / 20.0)
DUCK_TAIL_MS = 300.0
DUCK_RAMP_MS = 50.0

# ── V45 · umhverfi ─────────────────────────────────
AMB_BY_BIOME = {1: "amb_hraun", 2: "amb_is", 3: "amb_hellir"}
AMB_HUB = "amb_badstofa"
AMB_HUB_TRACK = "badstofa"               # set_track("badstofa") → amb_badstofa
AMB_SILENT_TRACKS = frozenset((None, "valmynd", "dogun"))   # aðalvalmynd og sigurskjár
AMB_SWITCH_MS = 1500.0                   # skipt um lykkju: út á helmingi, inn á helmingi
FIRE_ID = "amb_badstofa"               # snarkið (skurður V45: ekkert amb_eldur)
FIRE_RANGE_PX = 120.0                    # styrkur 1,0 við eldstæðið, línulegt í 0 hér
FIRE_FADE_MS = 200.0

# ── V45 · staðsett hljóð (B8) ──────────────────────
PAN_WIDTH_PX = 320.0                     # pan = (x − miðja x) / PAN_WIDTH_PX
PAN_MAX = 0.8
NEAR_PX = 160.0                          # styrkur 1,0 innan NEAR_PX frá Sunnu …
FAR_PX = 480.0                           # … línulegt í FAR_GAIN við FAR_PX (og utar)
FAR_GAIN = 0.35

# ── V45 · glugginn missir fókus ────────────────────
FOCUS_FADE_MS = 200.0


def fire_gain(dist_px):
    """Styrkur snarksins á rás 8: 1,0 við eldstæðið, línulegt í 0 við FIRE_RANGE_PX; None → 0."""
    if dist_px is None:
        return 0.0
    d = max(0.0, float(dist_px))
    return max(0.0, 1.0 - d / FIRE_RANGE_PX)


def distance_gain(dist_px):
    """1,0 innan NEAR_PX, línulegt í FAR_GAIN við FAR_PX, FAR_GAIN utar."""
    d = max(0.0, float(dist_px))
    if d <= NEAR_PX:
        return 1.0
    if d >= FAR_PX:
        return FAR_GAIN
    return 1.0 - (1.0 - FAR_GAIN) * (d - NEAR_PX) / (FAR_PX - NEAR_PX)


def pan_of(x, center_x):
    """(x − miðja x) / PAN_WIDTH_PX, klemmt við ± PAN_MAX."""
    p = (float(x) - float(center_x)) / PAN_WIDTH_PX
    return max(-PAN_MAX, min(PAN_MAX, p))


def stereo_gains(pos, listener, center, mono=False):
    """(vinstri, hægri) margfaldarar hljóðs á `pos` (x, y): styrkur eftir fjarlægð frá
    hlustandanum (Sunnu) × línulegt pan-lögmál min(1, 1 ∓ pan) miðað við miðju
    myndavélarinnar. mono: pan 0 (vinstri == hægri)."""
    px, py = float(pos[0]), float(pos[1])
    lx, ly = float(listener[0]), float(listener[1])
    g = distance_gain(((px - lx) ** 2 + (py - ly) ** 2) ** 0.5)
    if mono:
        return g, g
    p = pan_of(px, center[0])
    return g * min(1.0, 1.0 - p), g * min(1.0, 1.0 + p)


def mixer_channels():
    """Fjöldi rása mixersins: AUDIO["mixer_channels"], en aldrei færri en
    RESERVED_CHANNELS + SFX_CHANNELS."""
    return max(int(AUDIO["mixer_channels"]), MIN_MIXER_CHANNELS)


def priority_of(sound_id):
    """Forgangur hljóðs: lykillinn "priority" í uppskrift, svo PRIORITY, svo
    DEFAULT_PRIORITY."""
    recipe = sounds.RECIPES.get(sound_id)
    if recipe is not None and "priority" in recipe:
        return int(recipe["priority"])
    return PRIORITY.get(sound_id, DEFAULT_PRIORITY)


def limits_of(sound_id):
    """(retrigger_ms, max_same) hljóðs: lyklarnir "retrigger_ms" og "max_same" í
    uppskrift, svo LIMITS, svo AUDIO["retrigger_ms"] og AUDIO["max_same_sound"]."""
    recipe = sounds.RECIPES.get(sound_id) or {}
    table = LIMITS.get(sound_id) or {}
    retrigger = recipe.get("retrigger_ms", table.get("retrigger_ms", AUDIO["retrigger_ms"]))
    max_same = recipe.get("max_same", table.get("max_same", AUDIO["max_same_sound"]))
    return float(retrigger), int(max_same)
