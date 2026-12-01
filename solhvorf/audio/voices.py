"""Raddir vera og Bossa (v3 · V37, PLAN-V3.md V37).

Hrein gögn og föll: hvorki pygame né Synth. `AudioManager` (audio.py) les þetta þegar
atburður kemur:

- `telegraph(source_id=…)`: windup veru eða Boss → viðvörunarhljóð flokks hennar
  (`tg_spirit`, `tg_brute`, `tg_beast`, `tg_ranged`, `tg_thief`) eða `tg_boss` (hvert id í
  `config.BOSSES`, líka varabossar). Allar sex hafa sama 60 ms haus (fyrra píp
  `telegraph`). `telegraph` án `source_id`, og vera án flokks, heldur `telegraph`.
- FEEL `enemy_die` (gögnin `enemy_id`) → `die_spirit` (andi), `die_beast` (skepna), annars
  `enemy_die`; Elite er áfram `explosion` (FEEL `elite_die`, ekki hér).
- `enemy_alerted(enemy_id, pos)` → einkennishljóð (`VOICE_SIGNATURE`) þeirra sex sem hafa
  það; hvert `v_*` hefur `retrigger_ms` 5000 í uppskrift (mest einu sinni á 5 s per tegund).
- `boss_attack(boss_id, pattern)` → `BOSS_ATTACK_SOUNDS`; önnur mynstur ekkert.
- FEEL `boss_phase` með `boss_id` → `PHASE_SOUNDS` (Grýla: `cackle` í stað `boss_phase`).
- `shadow_near(ms)` → `shadow_warn`; urr Skuggabaldurs (`v_skuggabaldur`, lykkja á rás 7)
  með styrk `growl_gain(fjarlægð_px)`.

Flokkar vera (`ENEMY_VOICE`): andi, þurs, skepna, skytta, þjófur. Elite-afbrigði V25
halda `enemy_id` grunnverunnar. id sem er ekki í töflunni fær flokk fyrsta grunnklasa síns
(`entities.enemies.ENEMY_CLASSES`, MRO) sem er í henni, annars engan (→ `telegraph`).
"""

ANDI, THURS, SKEPNA, SKYTTA, THJOFUR = "andi", "thurs", "skepna", "skytta", "thjofur"
CLASSES = (ANDI, THURS, SKEPNA, SKYTTA, THJOFUR)

# ── Flokkun vera (B6; verur V25 og V29: viðbót ritara) ──
ENEMY_VOICE = {
    # andi
    "draugur": ANDI, "skotta": ANDI, "sending": ANDI, "utburdur": ANDI,
    "afturganga": ANDI, "svipur": ANDI,
    # þurs
    "haugbui": THURS, "hurdaskellir": THURS, "ketkrokur": THURS, "stufur": THURS,
    # skepna
    "nykur": SKEPNA, "skoffin": SKEPNA, "thorgeirsboli": SKEPNA,
    "hverafugl": SKEPNA, "skeljaskrimsli": SKEPNA, "gattathefur": SKEPNA,
    # skytta
    "utilegumadur": SKYTTA, "gluggagaegir": SKYTTA, "skyrgamur": SKYTTA,
    # þjófur
    "tilberi": THJOFUR, "kertasnikir": THJOFUR, "bjugnakraekir": THJOFUR,
    "tilberamodir": THJOFUR,
}
# Skuggabaldur hefur enga viðvörun af þessu tagi: hann heyrist á urri sínu (rás 7).
NO_VOICE = frozenset({"skuggabaldur"})

TELEGRAPH_ID = "telegraph"
TG_BY_CLASS = {ANDI: "tg_spirit", THURS: "tg_brute", SKEPNA: "tg_beast",
               SKYTTA: "tg_ranged", THJOFUR: "tg_thief"}
TG_BOSS = "tg_boss"
TG_IDS = ("tg_spirit", "tg_brute", "tg_beast", "tg_ranged", "tg_thief", TG_BOSS)

ENEMY_DIE_ID = "enemy_die"
DIE_CLASS = {ANDI: "die_spirit", SKEPNA: "die_beast"}

VOICE_SIGNATURE = {
    "utburdur": "v_utburdur", "hurdaskellir": "v_hurdaskellir", "nykur": "v_nykur",
    "thorgeirsboli": "v_thorgeirsboli", "haugbui": "v_haugbui", "tilberi": "v_tilberi",
}
VOICE_RETRIGGER_MS = 5000            # v_*: mest einu sinni á 5 s per tegund

BOSS_ATTACK_SOUNDS = {
    ("natttroll", "slam"): "slam",
    ("gryla", "stomp"): "slam",
    ("natttroll", "boulders"): "rock",
    ("jolakottur", "pounce"): "pounce",
    ("jolakottur", "snuff"): "shadow_jump",
    ("gryla", "darkness"): "darkness",
}
PHASE_SOUNDS = {"gryla": "cackle"}   # FEEL boss_phase → þetta í stað boss_phase

SHADOW_WARN_ID = "shadow_warn"
SHADOW_WARN_STOP_MS = 200.0          # lýsi fæst: shadow_warn þagnar á 200 ms
GROWL_ID = "v_skuggabaldur"
GROWL_FAR_PX, GROWL_FAR_GAIN = 300.0, 0.2
GROWL_NEAR_PX, GROWL_NEAR_GAIN = 40.0, 1.0
GROWL_FADE_MS = 200.0                # urrið dofnar inn og út (eins og heartbeat)


def _bosses():
    from ..config import BOSSES
    return BOSSES


def _class_of_type(enemy_id):
    """Flokkur fyrsta grunnklasa veru `enemy_id` (MRO) sem er í ENEMY_VOICE, eða None."""
    try:
        from ..entities.enemies import ENEMY_CLASSES
    except Exception:                   # pygame ekki til: engin ágiskun
        return None
    cls = ENEMY_CLASSES.get(enemy_id)
    if cls is None:
        return None
    for base in getattr(cls, "__mro__", ())[1:]:
        cls_id = getattr(base, "enemy_id", None)
        if cls_id in ENEMY_VOICE:
            return ENEMY_VOICE[cls_id]
    return None


def voice_class(enemy_id):
    """Flokkur veru (andi, thurs, skepna, skytta, thjofur) eða None."""
    if enemy_id is None or enemy_id in NO_VOICE:
        return None
    cls = ENEMY_VOICE.get(enemy_id)
    if cls is not None:
        return cls
    return _class_of_type(enemy_id)


def telegraph_sound(source_id):
    """Viðvörunarhljóð windup frá `source_id`: tg_boss fyrir Boss, tg_<flokkur> fyrir
    veru með flokk, annars None (telegraph heldur)."""
    if source_id is None:
        return None
    if source_id in _bosses():
        return TG_BOSS
    return TG_BY_CLASS.get(voice_class(source_id))


def die_sound(enemy_id):
    """Dauðahljóð veru (FEEL enemy_die): die_spirit, die_beast eða None (enemy_die)."""
    return DIE_CLASS.get(voice_class(enemy_id))


def alert_sound(enemy_id):
    """Einkennishljóð veru sem verður vör við Sunnu, eða None."""
    return VOICE_SIGNATURE.get(enemy_id)


def boss_attack_sound(boss_id, pattern):
    return BOSS_ATTACK_SOUNDS.get((boss_id, pattern))


def phase_sound(boss_id):
    return PHASE_SOUNDS.get(boss_id)


def growl_gain(dist_px):
    """Styrkur urrsins: 0,2 í 300 px (og fjær), 1,0 í 40 px (og nær), línulegt á milli."""
    d = float(dist_px)
    if d >= GROWL_FAR_PX:
        return GROWL_FAR_GAIN
    if d <= GROWL_NEAR_PX:
        return GROWL_NEAR_GAIN
    t = (GROWL_FAR_PX - d) / (GROWL_FAR_PX - GROWL_NEAR_PX)
    return GROWL_FAR_GAIN + (GROWL_NEAR_GAIN - GROWL_FAR_GAIN) * t


# ── Val eftir gögnum (AudioManager.resolve): fall(gögn) → id eða None ──
def _resolve_telegraph(data):
    return telegraph_sound(data.get("source_id"))


def _resolve_enemy_die(data):
    return die_sound(data.get("enemy_id"))


def _resolve_boss_phase(data):
    return phase_sound(data.get("boss_id"))


VOICE_RESOLVERS = {
    TELEGRAPH_ID: _resolve_telegraph,
    ENEMY_DIE_ID: _resolve_enemy_die,
    "boss_phase": _resolve_boss_phase,
}
