"""V36 · Sagan: lína Ömmu, árin, eftirmálinn og endarnir (PLAN-V3.md, V36).

Hrein föll af vistuninni; flytur ekki inn pygame. Textarnir eru í `strings.AMMA_LINES`,
`STORY_AFTER`, `EPILOGUE`, `CREDITS` og `THRETTANDINN` (efnispakkinn
`content/packs/v36_amma.py`, orðrétt úr `tools/v3/efni_V36.md`).

`amma_line(save_data) -> (lykill, texti)` velur línuna í þessari forgangsröð:

1. ósagður söguáfangi (`meta.story.said`) sem á við, í föstu röð `MILESTONES`; áfangi
   `fall_<boss>` sem annar pakki skráir í `AMMA_LINES` (V35: `fall_ormur`) bætist sjálfkrafa
   aftast í röðina (á við eftir fyrsta sigur á þeim Boss);
2. kaup: næsta level flíkur eða vopn (skilyrði uppfyllt) sem silfrið dugar fyrir og hefur
   ekki verið nefnt (`meta.story.mentioned`: „garment:<id>:<level>“ / „weapon:<id>“); flíkur
   og vopn í röð `meta/next_goals.purchases` (ódýrast fyrst);
3. viðbragð við `run_history[0]`: fyrsta lokna run með vopninu (`runs_by_weapon[w] == 1`)
   → `weapon:<w>`; annars dauði → `killed_by:<id>` (lína 1 þegar `deaths_by_source[id] % 2
   == 1`, annars lína 2; afbrigði V25 án eigin línu nota línur grunnveru sinnar), hætt →
   `abandoned` (nr. `runs_started % 2`), sigur → `victory` (nr. `runs_won % 4`);
4. almenn lína nr. `stats.runs_started % 12`.

`amma_choice(save_data)` skilar sama vali með tegund og því sem kallandinn skráir
(`record_shown`: söguáfangi í `said`, kaup í `mentioned`) þegar blaðran birtist. Hvorugt
fallið breytir vistuninni.

Árin: `story.year = stats.runs_won` (`sync_year`; hlustandinn `on_run_ended` og
uppfærsla eldri vistunar). `story_lines(save)`: `STORY` og, þegar year ≥ 1, `STORY_AFTER`.
Eftirmálinn: `epilogue_variant(save)` → "threttandinn" (best Skammdegis ≥ 13, einu sinni),
"sol" (fyrsti sigur, einu sinni) eða None; `mark_ending(save, variant)`.
"""

from .. import content
content.ensure_loaded()         # AMMA_LINES og töflurnar eru skráðar

from .. import strings
from ..config import ENEMIES, GARMENTS, WEAPONS
from . import next_goals

SAVE_PATH = ("meta", "story")
LIST_KEYS = ("said", "mentioned", "endings")
KILLED_PREFIX = "killed_by:"
WEAPON_PREFIX = "weapon:"
FALL_PREFIX = "fall_"
ABANDONED, VICTORY, GENERAL = "abandoned", "victory", "general"
AFFORD_GARMENT, NEW_WEAPON = "afford_garment", "new_weapon"
FIRST_VISIT_HINT = "first_visit_hint"
GARMENT_FIELD = "flík"          # {flík} í afford_garment
MILESTONES = ("first_visit", "first_death", "fall_natttroll", "fall_jolakottur",
              "fall_djakni", "first_gryla", "win_1", "win_2", "win_3", "first_skammdegi",
              "all_garments", "all_weapons", "threttandinn")
ENDING_SOL, ENDING_THRETTANDINN = "sol", "threttandinn"
THRETTANDINN_LEVEL = 13
GRYLA, GRYLA_BIOME = "gryla", 3
HOMECOMING_ATTR = "v36_homecoming"      # {"result": …, "taken": set()} á game

MILESTONE, PURCHASE, REACTION, GENERAL_KIND = "milestone", "purchase", "reaction", "general"


class Choice(tuple):
    """(key, text) með `kind` (milestone/purchase/reaction/general) og `mention` (það sem
    record_shown skráir: lykill áfanga, auðkenni kaupa, annars None) og `panel` ("amma"
    eða "weapons" fyrir kaup, annars None)."""

    def __new__(cls, key, text, kind, mention=None, panel=None):
        obj = super().__new__(cls, (key, text))
        obj.kind = kind
        obj.mention = mention
        obj.panel = panel
        return obj

    @property
    def key(self):
        return self[0]

    @property
    def text(self):
        return self[1]


# ── Lestur vistunar (þolir lykla sem vantar) ──────
def _dict(value):
    return value if isinstance(value, dict) else {}


def _int(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        return 0
    try:
        return max(0, int(value))
    except (OverflowError, ValueError):
        return 0


def _stats(save):
    return _dict(_dict(save).get("stats"))


def _meta(save):
    return _dict(_dict(save).get("meta"))


def story_of(save):
    """meta.story (aðeins lesið; sjálfgildi ef það vantar)."""
    st = _meta(save).get("story")
    if not isinstance(st, dict):
        return {"said": [], "mentioned": [], "year": 0, "endings": []}
    return st


def _list(story, key):
    raw = story.get(key)
    return raw if isinstance(raw, list) else []


def history_of(save):
    raw = _dict(save).get("run_history")
    return [e for e in raw if isinstance(e, dict)] if isinstance(raw, list) else []


def lines_table():
    return getattr(strings, "AMMA_LINES", {}) or {}


def table_lines(name):
    """Línur töflu {nr.: lína} (STORY_AFTER, EPILOGUE, CREDITS, THRETTANDINN) í röð."""
    table = getattr(strings, name, None) or {}
    return [table[k] for k in sorted(table)]


def line_options(key):
    """Línur lykilsins sem tuple (ein lína → 1 stak; vantar → ())."""
    value = lines_table().get(key)
    if value is None:
        return ()
    if isinstance(value, str):
        return (value,)
    return tuple(value)


def all_lines():
    """[(lykill, texti)] allra lína AMMA_LINES (afford_garment með hverju flíkurnafni)."""
    out = []
    for key in lines_table():
        for text in line_options(key):
            if "{" + GARMENT_FIELD + "}" in text:
                for gid in GARMENTS:
                    out.append((key, garment_text(text, gid)))
            else:
                out.append((key, text))
    return out


def garment_text(text, gid):
    """{flík} → nafn flíkurinnar í þolfalli (X28: strings.GARMENT_NAMES_ACC, efnispakki
    V36); fellur á GARMENT_NAMES[id] ef id vantar í töfluna."""
    acc = getattr(strings, "GARMENT_NAMES_ACC", {})
    name = acc.get(gid) or strings.GARMENT_NAMES.get(gid, gid)
    return text.replace("{" + GARMENT_FIELD + "}", name)


def _bosses(save):
    """Sigrar á hverjum Boss: hæsta gildið úr stats.bosses_defeated og meta.bosses_defeated."""
    out = {}
    for table in (_dict(_stats(save).get("bosses_defeated")),
                  _dict(_meta(save).get("bosses_defeated"))):
        for bid, n in table.items():
            out[bid] = max(out.get(bid, 0), _int(n))
    return out


def skammdegi_best(save):
    sk = _dict(_meta(save).get("skammdegi"))
    best = _dict(sk.get("best"))
    return max((_int(v) for v in best.values()), default=0)


# ── 1 · Söguáfangar ───────────────────────────────
def milestone_order():
    """MILESTONES og síðan fall_<boss>-lyklar sem aðrir pakkar skrá í AMMA_LINES."""
    extra = [k for k in lines_table() if k.startswith(FALL_PREFIX) and k not in MILESTONES]
    return MILESTONES + tuple(extra)


def milestone_applies(key, save):
    """True ef söguáfanginn `key` á við vistunina (óháð því hvort hann hefur verið sagður)."""
    stats = _stats(save)
    history = history_of(save)
    won = _int(stats.get("runs_won"))
    if key == "first_visit":
        return _int(stats.get("runs_started")) == 0 and not history
    if key == "first_death":
        deaths = _dict(stats.get("deaths_by_source"))
        return (any(_int(n) > 0 for n in deaths.values())
                or any(e.get("result") == "death" for e in history))
    if key.startswith(FALL_PREFIX):
        return _bosses(save).get(key[len(FALL_PREFIX):], 0) >= 1
    if key == "first_gryla":
        seen = _meta(save).get("intros_seen")
        last = history[0] if history else {}
        return (isinstance(seen, list) and GRYLA in seen and last.get("result") == "death"
                and _int(last.get("biome_reached")) >= GRYLA_BIOME)
    if key in ("win_1", "win_2", "win_3"):
        return won >= int(key[-1])
    if key == "first_skammdegi":
        return any(_int(e.get("skammdegi")) >= 1 for e in history)
    if key == "all_garments":
        levels = _dict(_meta(save).get("garments"))
        return all(_int(levels.get(gid)) >= len(cfg["costs"]) for gid, cfg in GARMENTS.items())
    if key == "all_weapons":
        owned = _meta(save).get("weapons_unlocked")
        owned = set(owned) if isinstance(owned, list) else set()
        return all(wid in owned for wid in WEAPONS)
    if key == "threttandinn":
        return skammdegi_best(save) >= THRETTANDINN_LEVEL
    return False


def milestone_choice(save):
    said = set(_list(story_of(save), "said"))
    for key in milestone_order():
        if key in said or not line_options(key):
            continue
        if milestone_applies(key, save):
            return Choice(key, line_options(key)[0], MILESTONE, mention=key)
    return None


# ── 2 · Kaup ──────────────────────────────────────
def purchase_choice(save):
    mentioned = set(_list(story_of(save), "mentioned"))
    silver = next_goals.silver_of(save)
    levels = _dict(_meta(save).get("garments"))
    for price, _order, _name, (kind, ident) in next_goals.purchases(save):
        if price > silver:
            continue
        if kind == "garment":
            key, panel = AFFORD_GARMENT, "amma"
            mention = f"garment:{ident}:{_int(levels.get(ident)) + 1}"
        else:
            key, panel = NEW_WEAPON, "weapons"
            mention = f"weapon:{ident}"
        if mention in mentioned or not line_options(key):
            continue
        text = line_options(key)[0]
        if kind == "garment":
            text = garment_text(text, ident)
        return Choice(key, text, PURCHASE, mention=mention, panel=panel)
    return None


# ── 3 · Viðbragð við síðasta runi ─────────────────
def _variant_base(source):
    from .. import config
    variant = _dict(getattr(config, "ELITE_VARIANTS", {})).get(source)
    base = variant.get("base") if isinstance(variant, dict) else None
    return base if isinstance(base, str) and base != source else None


def killed_line(source, deaths):
    """(lykill, texti) fyrir dauða af völdum `source` (deaths = deaths_by_source[source]),
    eða None ef upptökin hafa enga línu (ekki heldur grunnvera afbrigðis)."""
    for sid in (source, _variant_base(source)):
        if not isinstance(sid, str):
            continue
        opts = line_options(KILLED_PREFIX + sid)
        if opts:
            idx = 0 if (_int(deaths) % 2 == 1 or len(opts) == 1) else 1
            return KILLED_PREFIX + sid, opts[idx]
    return None


def reaction_choice(save):
    history = history_of(save)
    if not history:
        return None
    last = history[0]
    stats = _stats(save)
    weapon = last.get("weapon")
    if isinstance(weapon, str) and _int(_dict(stats.get("runs_by_weapon")).get(weapon)) == 1:
        opts = line_options(WEAPON_PREFIX + weapon)
        if opts:
            return Choice(WEAPON_PREFIX + weapon, opts[0], REACTION)
    result = last.get("result")
    if result == "death":
        source = last.get("killed_by")
        if isinstance(source, str):
            deaths = _dict(stats.get("deaths_by_source")).get(source, 0)
            hit = killed_line(source, deaths)
            if hit is not None:
                return Choice(hit[0], hit[1], REACTION)
        return None
    if result == "abandoned":
        opts = line_options(ABANDONED)
        if opts:
            return Choice(ABANDONED, opts[_int(stats.get("runs_started")) % len(opts)],
                          REACTION)
        return None
    if result == "victory":
        opts = line_options(VICTORY)
        if opts:
            return Choice(VICTORY, opts[_int(stats.get("runs_won")) % len(opts)], REACTION)
    return None


# ── 4 · Almennt ───────────────────────────────────
def general_choice(save):
    opts = line_options(GENERAL)
    if not opts:
        return Choice(GENERAL, "", GENERAL_KIND)
    return Choice(GENERAL, opts[_int(_stats(save).get("runs_started")) % len(opts)],
                  GENERAL_KIND)


def amma_choice(save_data):
    """Lína Ömmu (Choice) í forgangsröðinni; breytir engu."""
    for pick in (milestone_choice, purchase_choice, reaction_choice):
        choice = pick(save_data)
        if choice is not None:
            return choice
    return general_choice(save_data)


def amma_line(save_data):
    """(lykill, texti) línunnar sem Amma segir núna; hreint fall."""
    choice = amma_choice(save_data)
    return choice.key, choice.text


# ── Skráning (kallandinn, þegar blaðran birtist) ──
def ensure_story(save):
    """meta.story í vistuninni (búið til ef það vantar); skilar dict-inu."""
    if not isinstance(save, dict):
        return None
    meta = save.get("meta")
    if not isinstance(meta, dict):
        meta = save["meta"] = {}
    story = meta.get("story")
    if not isinstance(story, dict):
        story = meta["story"] = {"said": [], "mentioned": [], "year": 0, "endings": []}
    for key in LIST_KEYS:
        if not isinstance(story.get(key), list):
            story[key] = []
    if not isinstance(story.get("year"), int) or isinstance(story.get("year"), bool):
        story["year"] = 0
    return story


def record_shown(save, choice):
    """Söguáfangi → story.said, kaup → story.mentioned (einu sinni). True ef skráð."""
    if choice is None or choice.mention is None:
        return False
    story = ensure_story(save)
    if story is None:
        return False
    key = "said" if choice.kind == MILESTONE else "mentioned" if choice.kind == PURCHASE else None
    if key is None or choice.mention in story[key]:
        return False
    story[key].append(choice.mention)
    return True


# ── Árin og titilskjárinn ─────────────────────────
def sync_year(save):
    """story.year = stats.runs_won; skilar árinu."""
    story = ensure_story(save)
    if story is None:
        return 0
    story["year"] = _int(_stats(save).get("runs_won"))
    return story["year"]


def year_of(save):
    return _int(story_of(save).get("year"))


def story_lines(save):
    """Sögulínur aðalvalmyndarinnar: STORY, og STORY_AFTER á eftir þegar year ≥ 1."""
    lines = list(strings.STORY)
    if year_of(save) >= 1:
        lines += table_lines("STORY_AFTER")
    return lines


# ── Eftirmálinn og endarnir ───────────────────────
def endings_of(save):
    return list(_list(story_of(save), "endings"))


def epilogue_variant(save):
    """Eftirmálinn sem sigurinn gefur: "threttandinn" (Skammdegi 13 sigrað, einu sinni),
    "sol" (fyrsti sigur, einu sinni) eða None."""
    done = set(endings_of(save))
    if ENDING_THRETTANDINN not in done and skammdegi_best(save) >= THRETTANDINN_LEVEL:
        return ENDING_THRETTANDINN
    if ENDING_SOL not in done and _int(_stats(save).get("runs_won")) >= 1:
        return ENDING_SOL
    return None


def mark_ending(save, variant):
    """story.endings fær variant, einu sinni. True ef bætt var við."""
    story = ensure_story(save)
    if story is None or not isinstance(variant, str):
        return False
    if variant in story["endings"]:
        return False
    story["endings"].append(variant)
    return True


# ── Upptök sem geta drepið (prófið og síðari pakkar) ──
def lethal_sources():
    """Auðkenni í ENEMY_NAMES sem geta drepið: veru með damage > 0, Bossar og hættur
    (allt sem er ekki vera í ENEMIES)."""
    out = []
    for sid in strings.ENEMY_NAMES:
        cfg = ENEMIES.get(sid)
        if cfg is None or _int(cfg.get("damage", 1)) > 0:
            out.append(sid)
    return out


def missing_killed_lines():
    """Upptök sem geta drepið en hafa enga línu (ekki heldur grunnvera afbrigðis)."""
    return [sid for sid in lethal_sources() if killed_line(sid, 1) is None]


# ── Heimkoman (hlustandinn og eiginleikar baðstofunnar) ──
def on_run_ended(game, result=None, **_):
    """run_ended: year = runs_won og merki um heimkomu á game (blaðran, morgunroðinn)."""
    save = getattr(game, "save_data", None)
    if isinstance(save, dict):
        sync_year(save)
    try:
        setattr(game, HOMECOMING_ATTR, {"result": result, "taken": set()})
    except (AttributeError, TypeError):
        pass


def take_homecoming(game, part):
    """Úrslit runsins sem endaði síðast (fyrir eininguna `part`, einu sinni), eða None
    ef ekkert run hefur endað síðan `part` las síðast."""
    home = getattr(game, HOMECOMING_ATTR, None)
    if not isinstance(home, dict) or part in home["taken"]:
        return None
    home["taken"].add(part)
    return home["result"] if home["result"] is not None else "abandoned"
