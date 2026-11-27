"""Leiðsögn og svörun (v3 · V10; PLAN-V3.md, 6. kafli).

- `GuideDirector` (director.py): búinn til í `RunState.enter` (ekki viðbót). Hlustar á
  atburði runsins og skoðar verur og hluti á `GUIDE["scan_ms"]` fresti; ákveður hvaða
  regluspjald birtist, hvenær takkaábendingar hverfa og hvernig leikurinn svarar þegar
  eitthvað virkar ekki (`damage_blocked`, `flare_denied`, `special_denied`).
- `GuideCard` (card.py): regluspjaldið í `layout.HUD["guide"]`, eitt í einu.
- `FloatTexts` (float_text.py): „Ósæranlegur“ og „−25“/„+30“ sem svífa upp í heiminum.
- `floor_marks.py`: „W A S D“, músartákn og „Bil“ á gólfi upphafsherbergisins.

`card_text(key)` er eina leiðin að texta spjalds (GuideDirector, Leiðarvísir V19 og ráð
V20): `strings.GUIDE_TEXT[key]` ef til, annars `content.REGISTRY.cards`
(`"e:<id>"` → `("enemy", id)`, `"b:<id>"` → `("boss", id)`), lesið við hvert kall svo
spjöld pakka sem hlaðast á eftir v10_guide séu með.

Ekkert hér notar `run.rng` né breytir slembiröð leiksins.
"""

from .. import config, content, strings

SHADOW_ID = "skuggabaldur"          # Skuggabaldur hefur spjaldið "shadow", ekki "e:…"
SEEN_PREFIX = "g:"                  # spjald `id` er „séð“ sem `g:<id>` í meta.hints_seen
LOW_OIL_ID = "low_oil"
FLOOR_ID = "floor"
# Takkaábendingarnar (strings.HINTS): sex úr kafla 14 og tvær úr V10.
HINT_IDS = ("move", "attack", "dash", "barrel", "brazier", "flare", "secondary", "map")
_CARD_KINDS = {"e": content.ENEMY, "b": content.BOSS}


def G(key):
    """Tala úr config.GUIDE (efnisskráin, pakkinn v10_guide)."""
    table = getattr(config, "GUIDE", None)
    if table is None:
        content.ensure_loaded()
        table = config.GUIDE
    return table[key]


def card_text(key):
    """{"title", "line"} spjaldsins `key` (t.d. "shadow", "e:draugur", "b:gryla") eða None.

    GUIDE_TEXT fyrst, svo regluspjöld efnisskrárinnar (titill og lína eins og pakkinn
    skráði þau), lesið við hvert kall."""
    content.ensure_loaded()
    entry = getattr(strings, "GUIDE_TEXT", {}).get(key)
    if entry is not None:
        return {"title": entry["title"], "line": entry["line"]}
    kind, sep, ident = str(key).partition(":")
    reg_kind = _CARD_KINDS.get(kind) if sep else None
    if reg_kind is None:
        return None
    card = content.REGISTRY.cards.get((reg_kind, ident))
    if card is None:
        return None
    return {"title": card[0], "line": card[1]}


def enemy_card_id(enemy_id):
    return f"e:{enemy_id}"


def boss_card_id(boss_id):
    return f"b:{boss_id}"


def rule_ids():
    """Auðkenni reglanna 18 (GUIDE_CARDS), í röð pakkalýsingarinnar."""
    content.ensure_loaded()
    return tuple(getattr(config, "GUIDE_CARDS", {}))


def card_ids():
    """Öll spjöld sem leiðsögnin getur sýnt: reglurnar, hver vera í config.ENEMIES (nema
    Skuggabaldur) og hver Boss í config.BOSSES."""
    content.ensure_loaded()
    out = list(rule_ids())
    out += [enemy_card_id(e) for e in config.ENEMIES if e != SHADOW_ID]
    out += [boss_card_id(b) for b in config.BOSSES]
    return tuple(out)


def low_oil_seen_id(n):
    return f"{SEEN_PREFIX}{LOW_OIL_ID}:{n}"


def floor_seen_id(n):
    return f"{SEEN_PREFIX}{FLOOR_ID}:{n}"


def seen_ids():
    """Öll auðkenni sem leiðsögnin merkir í meta.hints_seen: takkaábendingarnar, `g:<id>`
    hvers spjalds, `g:low_oil:1–3` og `g:floor:1–3` (senur „reynds leikmanns“)."""
    out = list(HINT_IDS)
    out += [SEEN_PREFIX + cid for cid in card_ids()]
    out += [low_oil_seen_id(n) for n in range(1, G("low_oil_times") + 1)]
    out += [floor_seen_id(n) for n in range(1, G("floor_runs") + 1)]
    return tuple(dict.fromkeys(out))


from .card import GuideCard  # noqa: E402
from .director import GuideDirector  # noqa: E402
from .float_text import FloatTexts  # noqa: E402

__all__ = ["G", "GuideCard", "GuideDirector", "FloatTexts", "card_text", "card_ids",
           "rule_ids", "seen_ids", "enemy_card_id", "boss_card_id", "SHADOW_ID",
           "SEEN_PREFIX", "HINT_IDS"]
