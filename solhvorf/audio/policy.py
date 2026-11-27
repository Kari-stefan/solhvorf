"""Hljóðstjórn (v3 · V07): fráteknar rásir, forgangur og mörk hvers hljóðs.

Rásir mixersins:
  0      drón (lykkja biome)
  1      Boss-lag
  2–5    tónlistarstofnar (V15)
  6      umhverfi (V45)
  7      hjartsláttur og Skuggabaldur (V22, V37)
  8 …    hljóðbrellur (16 rásir við 24 rása mixer)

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

RESERVED_CHANNELS = 8
DRONE_CHANNEL = 0
BOSS_CHANNEL = 1
STEM_CHANNELS = (2, 3, 4, 5)
AMBIENT_CHANNEL = 6
HEART_CHANNEL = 7
SFX_CHANNELS = 16
# AUDIO["mixer_channels"] fer úr 16 í 24 við samsetningu bylgju 1; þangað til (og
# alltaf) fá brellurnar minnst SFX_CHANNELS rásir utan fráteknu rásanna.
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
