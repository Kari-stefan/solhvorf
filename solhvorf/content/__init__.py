"""Efnisskráin (v3, V03; PLAN-V3.md kafli 4 og 6): efnispakkar skrá sig sjálfir.

Hver efnispakki á eina einingu, `solhvorf/content/packs/v<nn>_<heiti>.py`, með einu
falli `register(reg)`. Þar skráir hann verur, vopn, rúnir, Bossa, afrek, hljóð,
strengi, sprites, config-gildi og vistunarlykla með aðferðum `Registry`, sem skrifa
beint í töflurnar sem eru til (`config.ENEMIES`, `ENEMY_CLASSES`, `strings.*`,
`sprites.EXTRA_SPRITES`, …). Engin sameiginleg skrá breytist.

- `load_all(modules=None, reg=None)` finnur einingarnar í `packs/` (í stafrófsröð,
  `pkgutil` eins og `addons`; nöfn sem byrja á „_“ eru sleppt), flytur hverja inn og
  kallar á `register(reg)` einu sinni. Annað kall með sama `reg` gerir ekkert og
  skilar `[]`. Villur eru ekki gleyptar.
- `ensure_loaded(modules=None)` hleður `REGISTRY` einu sinni. Það er kallað efst í
  hverri einingu sem reiknar afleidda fasta úr efnistöflum (`game.py`,
  `scenes/__init__.py`, `tests/conftest.py`, …), EKKI í `solhvorf/__init__.py`:
  `import solhvorf.config` og `solhvorf.strings` mega ekki flytja inn pygame.
  Flaggið (`reg.loaded`) er sett ÁÐUR en pakkarnir eru hlaðnir, svo kall úr einingu
  sem pakki flytur inn skilar strax.

Hver skráning kastar `ValueError` ef auðkenni eða lykill er þegar til í einhverri
töflunni sem hún skrifar í (líka efni sem er til í leiknum, t.d. „draugur“, „atgeir“,
„fe“), og athugar ALLAR töflurnar áður en nokkuð er skrifað: misheppnuð skráning
skilur ekkert eftir. Allar taka `unlock=None` (auðkenni afreks sem opnar efnið; geymt
í `reg.unlocks[(tegund, id)]`, framfylgt frá V21).

Tegundir í `reg.entries` og `reg.unlocks` (id í sviga):
    enemy (id) · weapon (id) · rune (id) · boss (id) · achievement (id) ·
    sound (id) · sprite (nafn) · string ((tafla, lykill)) · config ((tafla, lykill)) ·
    save_default (tuple slóðar) · save_upgrade (uid)

Vistun (V08): `reg.save_default(slóð, gildi, clamp=None)` safnar í `reg.save_defaults`
([(tuple slóðar, gildi)]) og `reg.save_clamps` ({slóð: fall}); `reg.save_upgrade(uid,
fn)` í `reg.save_upgrades` ([(uid, fn)]). `meta/save.py` les þetta letilega við hvert
kall (sjálfgildi, klemmun og uppfærslur eldri vistana), svo enginn pakki eftir bylgju 2
breytir `meta/save.py`.

Opnanir (V21; PLAN-V3.md, V21): `reg.achievement(id, name, text, check=None,
target=None, icon=None)`: `check(save) → int` í `reg.achievements[id]`, markið í
`reg.achievement_targets[id]` og táknið í `reg.achievement_icons[id]` (sjálfgildi vistunar
`("achievements", id)` kemur úr `reg.achievements` í `meta/save.py`, V08).
`reg.achievement_check(aid, fn)` setur `check` á afrek sem er þegar skráð án þess.
`reg.unlock(kind, id, aid, name)` skráir opnun efnis af tegund sem hefur ekki eigið
skráningarfall (`variant`, `kvod`, `system`, `look`, `decor`, …); nafnið fer í
`reg.unlock_names`. `reg.listener(event, fn)` og `attach(game)`: hlustendur
`fn(game, **data)` tengdir við `game.events` (í `Game.__init__`, á eftir UnlockManager og
á undan vistunarhlustandanum). `meta/unlocks.py` framfylgir `reg.unlocks`.

Þessi eining flytur aðeins inn staðalsafnið. Raunverulegu töflueiningarnar eru fluttar
inn letilega, við fyrstu skráningu sem skrifar í þær (`_RealTargets`).

Klasar sem strengir (X17, samsetning bylgju 5): efnispakkar mega EKKI flytja inn pygame
(`audio/sounds.py` og greiningartólin kalla á `ensure_loaded()` án pygame). `cls` í
`reg.enemy`, `reg.rune`, `reg.weapon` og `reg.boss` er því annaðhvort klasinn sjálfur
eða STRENGUR `"eining:Klasi"`, afstætt við `solhvorf`, t.d.
`reg.enemy("gattathefur", "entities.enemies.gattathefur:Gattathefur", …)`. Með streng
skráir efnisskráin gögnin strax (config, strengi, sprites, spjöld, opnanir; nafn
klasans fyrir `config["cls"]` er lesið úr strengnum), en klasinn sjálfur er sóttur og
settur í klasatöfluna (`ENEMY_CLASSES`, `RUNE_CLASSES`, `WEAPON_CLASSES`,
`BOSS_CLASSES`) fyrst þegar eining töflunnar hefur verið flutt inn: hún kallar á
`bind_classes(heiti, tafla)` neðst, og sé hún þegar flutt inn er klasinn sóttur strax.
Allir sem lesa töfluna sjá því klasann eins og áður. Pakki flytur þá hvorki efst í
einingunni né í `register` inn neitt sem dregur inn pygame. `pending_classes()` sýnir
klasa sem bíða. Pakkar bylgna 6–10 (vopn, verur, Bossar, rúnir) fylgja þessu mynstri.
"""

import importlib
import json
import pkgutil
import sys

_ROOT = __name__.rpartition(".")[0]          # "solhvorf"
PACKS_PACKAGE = f"{__name__}.packs"

# Eiginleiki markahlutarins -> eining (afstætt við solhvorf) sem geymir töflurnar.
TARGET_MODULES = {
    "config": "config",              # ENEMIES, WEAPONS, RUNES, RUNE_GLYPHS, BOSSES, WAVES
    "strings": "strings",            # ENEMY_NAMES, WEAPON_*, RUNES, BOSS_LINES, ACHIEVEMENTS
    "sprites": "sprites",            # SPRITES (aðeins lesið), EXTRA_SPRITES
    "enemies": "entities.enemies",   # ENEMY_CLASSES
    "bosses": "entities.bosses",     # BOSS_CLASSES
    "weapons": "combat.weapons",     # WEAPON_CLASSES
    "runes": "runes",                # RUNE_CLASSES
    "sounds": "audio.sounds",        # RECIPES (og ALL_IDS, aðeins lesið)
    "anim": "render.anim",           # STYLES
}

# Tegundirnar (fyrsti liður í reg.entries og lyklum reg.unlocks / reg.cards).
ENEMY, WEAPON, RUNE, BOSS = "enemy", "weapon", "rune", "boss"
ACHIEVEMENT, SOUND, SPRITE = "achievement", "sound", "sprite"
STRING, CONFIG, SAVE_DEFAULT = "string", "config", "save_default"
SAVE_UPGRADE = "save_upgrade"                # V08

RUNE_TEXT_KEYS = frozenset(("meaning", "effect"))
CARD_PARTS = 2                               # card = (titill, lína)
EVENT_PARTS = 2                              # hljóðatburður = (atburður, sía)
# V21: tegundir með eigið skráningarfall fara ekki um reg.unlock()
OWN_KINDS = frozenset((ENEMY, WEAPON, RUNE, BOSS, ACHIEVEMENT, SOUND, SPRITE, STRING, CONFIG,
                       SAVE_DEFAULT, SAVE_UPGRADE))
ICON_KINDS = frozenset(("sprite", "combo", "rune", "stave"))   # V21: tákn afreks (tegund, …)

# ── X17 ── klasatöflur: tegund -> (eiginleiki markahlutarins, heiti töflunnar)
CLASS_TABLES = {ENEMY: ("enemies", "ENEMY_CLASSES"), WEAPON: ("weapons", "WEAPON_CLASSES"),
                RUNE: ("runes", "RUNE_CLASSES"), BOSS: ("bosses", "BOSS_CLASSES")}
_BOUND = {}                 # eiginleiki ("enemies", …) -> klasataflan (bind_classes)
_PENDING = []               # [[eiginleiki, lykill, "eining:Klasi"]] sem bíða töflunnar


def class_name(kind, ident, cls):
    """Nafn klasans: cls.__name__, eða Klasi úr strengnum "eining:Klasi"."""
    if isinstance(cls, str):
        module, sep, name = cls.partition(":")
        if not sep or not module or not name.isidentifier():
            raise ValueError(f"{kind} {ident!r}: cls sem strengur verður að vera "
                             f"eining:Klasi, fékk {cls!r}")
        return name
    return cls.__name__


def load_class(spec):
    """Klasinn sem strengurinn "eining:Klasi" (afstætt við solhvorf) nefnir."""
    module, _, name = spec.partition(":")
    return getattr(importlib.import_module(f"{_ROOT}.{module}"), name)


def _initializing(spec):
    """── V28 ── True ef eining strengsins "eining:Klasi" er í miðjum innflutningi og
    klasinn er ekki enn til (t.d. `import solhvorf.combat.v28_vopn` á undan
    `combat.weapons`): bind_classes sleppir honum þá, og einingin bindur sjálf neðst."""
    module, _, name = spec.partition(":")
    mod = sys.modules.get(f"{_ROOT}.{module}")
    if mod is None or hasattr(mod, name):
        return False
    return bool(getattr(getattr(mod, "__spec__", None), "_initializing", False))


def bind_classes(attr, table):
    """Kallað neðst í einingu klasatöflu (`entities/enemies`, `runes`, `combat/weapons`,
    `entities/bosses`): taflan er tilbúin, og klasar sem bíða hennar eru sóttir og
    settir í hana."""
    _BOUND[attr] = table
    waiting = [p for p in _PENDING if p[0] == attr]
    for item in waiting:
        _, key, spec = item
        if item not in _PENDING:        # ── V28 ── þegar bundinn (bind_classes innan úr
            continue                    # einingunni sem load_class flutti inn)
        if _initializing(spec):         # ── V28 (ákvörðun B, bylgja 6) ── hringvísun:
            continue                    # bíður næsta bind_classes (neðst í einingunni)
        cls = load_class(spec)
        current = table.get(key)
        if current is not None and current is not cls:
            raise ValueError(f"{key!r} er þegar annar klasi í {attr}")
        table[key] = cls
        if item in _PENDING:
            _PENDING.remove(item)


def pending_classes():
    """[(eiginleiki, lykill, "eining:Klasi")] sem bíða þess að tafla þeirra sé flutt inn."""
    return [tuple(p) for p in _PENDING]


class _RealTargets:
    """Markahlutur raunverulegu eininganna. Hver eining er flutt inn við fyrstu notkun
    (`importlib`), svo `Registry()` eitt og sér flytur ekkert inn, og skráning í
    `strings` eða `config` flytur ekki inn pygame."""

    def __getattr__(self, name):
        rel = TARGET_MODULES.get(name)
        if rel is None:
            raise AttributeError(name)
        return importlib.import_module(f"{_ROOT}.{rel}")


def _check_id(kind, ident):
    if not isinstance(ident, str) or not ident:
        raise ValueError(f"{kind}: auðkenni verður að vera strengur sem er ekki tómur, "
                         f"fékk {ident!r}")


def _check_card(kind, ident, card):
    if card is None:
        raise ValueError(f"{kind} {ident!r}: regluspjald vantar (card=(titill, lína))")
    if (not isinstance(card, (tuple, list)) or len(card) != CARD_PARTS
            or not all(isinstance(s, str) and s for s in card)):
        raise ValueError(f"{kind} {ident!r}: card verður að vera (titill, lína), "
                         f"fékk {card!r}")
    return tuple(card)


def _check_table_name(kind, table):
    if not isinstance(table, str) or not table.isidentifier() or not table.isupper():
        raise ValueError(f"{kind}: töfluheiti verður að vera nafn með hástöfum, "
                         f"fékk {table!r}")


def _check_event(ident, event):
    if (not isinstance(event, (tuple, list)) or len(event) != EVENT_PARTS
            or not isinstance(event[0], str) or not event[0]):
        raise ValueError(f"sound {ident!r}: atburður verður að vera (atburður, sía), "
                         f"fékk {event!r}")
    return tuple(event)


def _save_path(path):
    """`("a", "b")` → `("a", "b")`; `"controls"` → `("controls",)`. Punktur er EKKI
    aðskilnaður: strengur með „.“ kastar ValueError (G3.42)."""
    if isinstance(path, str):
        if not path or "." in path:
            raise ValueError(f"save_default: strengur er lykill á efsta stigi án „.“; "
                             f"notaðu tuple fyrir dýpri slóð, fékk {path!r}")
        return (path,)
    if (isinstance(path, tuple) and path
            and all(isinstance(part, str) and part for part in path)):
        return path
    raise ValueError(f"save_default: slóð verður að vera tuple af strengjum eða strengur, "
                     f"fékk {path!r}")


class Registry:
    """Skráning efnispakka í töflur leiksins.

    `targets`: hlutur með töflueiningarnar sem eiginleika (`config`, `strings`,
    `sprites`, `enemies`, `bosses`, `weapons`, `runes`, `sounds`, `anim`; sjá
    TARGET_MODULES). Sjálfgefið `_RealTargets` (raunverulegu einingarnar, fluttar inn
    letilega). Próf senda `SimpleNamespace` með nýjum dict.
    """

    def __init__(self, targets=None):
        self.targets = _RealTargets() if targets is None else targets
        self.loaded = False             # sett þegar load_all byrjar (á undan pökkunum)
        self.packs = []                 # nöfn eininga sem voru hlaðnar, í röð
        self.entries = []               # (tegund, id, pakki) í skráningarröð
        self.unlocks = {}               # (tegund, id) -> auðkenni afreks eða None
        self.cards = {}                 # (tegund, id) -> (titill, lína); enemy og boss
        self.achievements = {}          # id -> check, í skráningarröð (V21)
        self.sound_ids = []             # ný hljóð-id í skráningarröð (V22)
        self.sound_events = {}          # id -> ((atburður, sía), …) (V22)
        self.save_defaults = []         # [(tuple slóðar, gildi)] (V08)
        self.save_clamps = {}           # tuple slóðar -> fall(gildi) -> gildi (V08)
        self.save_upgrades = []         # [(uid, fn(data))] í skráningarröð (V08)
        self.achievement_targets = {}   # id -> mark (int) eða None (V21)
        self.achievement_icons = {}     # id -> (tegund, gögn, litur eða None) (V21)
        self.unlock_names = {}          # (tegund, id) -> nafn sem sést (reg.unlock, V21)
        self.listeners = []             # [(atburður, fn(game, **gögn))] (V21)
        self._pack = None               # pakkinn sem er að skrá sig (load_all)
        # ── V47 ──
        self.tunes = []                 # [(slóð, gamla, nýja, ástæða, pakki)] (reg.tune)
        self.v2_paths = None            # lyklaslóðir config fremst í load_all (uppruni "v2")

    # ── Kjarninn: athuga allt, skrifa svo ─────────
    def _commit(self, records, writes, unlock, checks=(), cards=(), creates=(),
                after=None):
        """records: [(tegund, id)]; writes: [(dict, lykill, gildi, merki)];
        checks: [(safn, lykill, merki)] sem lykillinn má ekki vera í (ekkert skrifað);
        cards: [((tegund, id), spjald)]; creates: [(eining, heiti, dict)] nýjar töflur;
        after: fall sem keyrir á eftir skrifunum. Allt er athugað áður en nokkuð er
        skrifað."""
        seen_records = set()
        for key in records:
            if key in self.unlocks or key in seen_records:
                raise ValueError(f"{key[0]} {key[1]!r} er þegar skráð")
            seen_records.add(key)
        for key, _card in cards:
            if key in self.cards:
                raise ValueError(f"{key[0]} {key[1]!r}: regluspjald er þegar skráð")
        for table, key, label in checks:
            if key in table:
                raise ValueError(f"{key!r} er þegar til í {label}")
        seen = set()
        for table, key, _value, label in writes:
            if key in table or (label, key) in seen:
                raise ValueError(f"{key!r} er þegar til í {label}")
            seen.add((label, key))
        # ── Ekkert hefur kastað: skrifa ──
        for module, name, table in creates:
            setattr(module, name, table)
        for table, key, value, _label in writes:
            table[key] = value
        for key, card in cards:
            self.cards[key] = card
        if after is not None:
            after()
        for kind, ident in records:
            self.unlocks[(kind, ident)] = unlock
            self.entries.append((kind, ident, self._pack))

    def _class_write(self, kind, key, cls):
        """── X17 ── (writes, after) fyrir klasa í klasatöflu tegundarinnar. Klasi, eða
        strengur ef taflan er tilbúin (eða markahluturinn er ekki raunverulegur): skrifað
        strax eins og áður. Annars bíður strengurinn (`_PENDING`) eftir bind_classes;
        tvítekning er þá athuguð við biðröðina."""
        attr, tname = CLASS_TABLES[kind]
        label = tname
        if isinstance(cls, str):
            class_name(kind, key, cls)
            real = isinstance(self.targets, _RealTargets)
            if real and attr not in _BOUND:
                mod = sys.modules.get(f"{_ROOT}.{TARGET_MODULES[attr]}")
                table = getattr(mod, tname, None) if mod is not None else None
                if isinstance(table, dict):
                    bind_classes(attr, table)      # eining flutt inn á undan bind-línunni
            if real and attr not in _BOUND:
                for p in _PENDING:
                    if p[0] == attr and p[1] == key:
                        if p[2] == cls and kind == RUNE:
                            return [], None        # sami klasi, önnur rún
                        raise ValueError(f"{key!r} er þegar til í {label}")
                item = [attr, key, cls]
                return [], (lambda: _PENDING.append(item))
            cls = load_class(cls)
        table = getattr(getattr(self.targets, attr), tname)
        if kind == RUNE:
            existing = table.get(key)
            if existing is None:
                return [(table, key, cls, label)], None
            if existing is not cls:
                raise ValueError(f"rune: annar klasi heitir þegar {key} í RUNE_CLASSES")
            return [], None
        return [(table, key, cls, label)], None

    def _sprite_writes(self, entries):
        """(checks, writes) fyrir sprites: nafnið má hvorki vera í SPRITES né
        EXTRA_SPRITES."""
        checks, writes = [], []
        if not entries:
            return checks, writes
        sprites = self.targets.sprites
        for name, grid in entries.items():
            _check_id(SPRITE, name)
            if not isinstance(grid, dict) or "grid" not in grid:
                raise ValueError(f"sprite {name!r}: dict(eye=…, grid=[…]) vantar")
            checks.append((sprites.SPRITES, name, "sprites.SPRITES"))
            writes.append((sprites.EXTRA_SPRITES, name, grid, "sprites.EXTRA_SPRITES"))
        return checks, writes

    def _table(self, kind, module, table):
        """(dict töflunnar, creates) fyrir strings()/config(): ný tafla ef hún er ekki til."""
        _check_table_name(kind, table)
        current = getattr(module, table, None)
        if current is None:
            new = {}
            return new, [(module, table, new)]
        if not isinstance(current, dict):
            raise ValueError(f"{kind}: {table} er ekki tafla (dict)")
        return current, []

    # ── Skráningaraðferðirnar ─────────────────────
    def enemy(self, id, cls, config, name, card=None, sprites=None, anim=None, pools=None,
              unlock=None):
        """config.ENEMIES[id], ENEMY_CLASSES[id], strings.ENEMY_NAMES[id]; card =
        (titill, lína) í reg.cards[("enemy", id)] (vantar → ValueError); sprites
        ({nafn: grid}) í EXTRA_SPRITES; anim (stíll) í render.anim.STYLES[id]; pools
        ({hæð: vægi}) í config.WAVES["pools"][hæð][id]."""
        _check_id(ENEMY, id)
        card = _check_card(ENEMY, id, card)
        t = self.targets
        class_writes, after = self._class_write(ENEMY, id, cls)      # ── X17 ──
        writes = [
            (t.config.ENEMIES, id, config, "config.ENEMIES"),
            *class_writes,
            (t.strings.ENEMY_NAMES, id, name, "strings.ENEMY_NAMES"),
        ]
        checks, sprite_writes = self._sprite_writes(sprites or {})
        writes += sprite_writes
        if anim is not None:
            writes.append((t.anim.STYLES, id, anim, "render.anim.STYLES"))
        if pools:
            all_pools = t.config.WAVES["pools"]
            for floor, weight in pools.items():
                if floor not in all_pools:
                    raise ValueError(f"enemy {id!r}: engin hæð {floor!r} í "
                                     f"config.WAVES['pools']")
                writes.append((all_pools[floor], id, weight,
                               f"config.WAVES['pools'][{floor!r}]"))
        self._commit([(ENEMY, id)], writes, unlock, checks=checks,
                     cards=[((ENEMY, id), card)], after=after)

    def weapon(self, id, cls, config, name, style, requirement, unlock=None):
        """config.WEAPONS[id], WEAPON_CLASSES[id], strings.WEAPON_NAMES[id],
        WEAPON_STYLES[id] og WEAPON_REQUIREMENTS[id] (ef requirement er ekki None)."""
        _check_id(WEAPON, id)
        t = self.targets
        s = t.strings
        class_writes, after = self._class_write(WEAPON, id, cls)     # ── X17 ──
        writes = [
            (t.config.WEAPONS, id, config, "config.WEAPONS"),
            *class_writes,
            (s.WEAPON_NAMES, id, name, "strings.WEAPON_NAMES"),
            (s.WEAPON_STYLES, id, style, "strings.WEAPON_STYLES"),
        ]
        if requirement is not None:
            writes.append((s.WEAPON_REQUIREMENTS, id, requirement,
                           "strings.WEAPON_REQUIREMENTS"))
        self._commit([(WEAPON, id)], writes, unlock, after=after)

    def rune(self, id, cls, config, glyph, name, text, unlock=None):
        """config.RUNES[id] (með "cls" = cls.__name__), RUNE_CLASSES[cls.__name__] (ef
        ekki til), config.RUNE_GLYPHS[id], strings.RUNES[id] = {"name": name, **text}
        (text = {"meaning", "effect"})."""
        _check_id(RUNE, id)
        cls_name = class_name(RUNE, id, cls)          # ── X17 ── klasi eða "eining:Klasi"
        if config.get("cls", cls_name) != cls_name:
            raise ValueError(f"rune {id!r}: config['cls'] = {config['cls']!r} en klasinn "
                             f"heitir {cls_name}")
        if not isinstance(text, dict) or set(text) != RUNE_TEXT_KEYS:
            raise ValueError(f"rune {id!r}: text verður að hafa lyklana meaning og effect")
        t = self.targets
        entry = {"cls": cls_name, **{k: v for k, v in config.items() if k != "cls"}}
        writes = [
            (t.config.RUNES, id, entry, "config.RUNES"),
            (t.config.RUNE_GLYPHS, id, glyph, "config.RUNE_GLYPHS"),
            (t.strings.RUNES, id, {"name": name, **text}, "strings.RUNES"),
        ]
        try:
            class_writes, after = self._class_write(RUNE, cls_name, cls)   # ── X17 ──
        except ValueError:
            raise ValueError(f"rune {id!r}: annar klasi heitir þegar {cls_name} í "
                             f"RUNE_CLASSES") from None
        writes += class_writes
        self._commit([(RUNE, id)], writes, unlock, after=after)

    def boss(self, id, cls, config, lines, card=None, unlock=None):
        """config.BOSSES[id], BOSS_CLASSES[id], strings.BOSS_LINES[id]; card í
        reg.cards[("boss", id)] (vantar → ValueError). Nafn Bossins fer í ENEMY_NAMES
        með reg.strings."""
        _check_id(BOSS, id)
        card = _check_card(BOSS, id, card)
        t = self.targets
        class_writes, after = self._class_write(BOSS, id, cls)       # ── X17 ──
        writes = [
            (t.config.BOSSES, id, config, "config.BOSSES"),
            *class_writes,
            (t.strings.BOSS_LINES, id, lines, "strings.BOSS_LINES"),
        ]
        self._commit([(BOSS, id)], writes, unlock, cards=[((BOSS, id), card)],
                     after=after)

    def achievement(self, id, name, text, check=None, target=None, icon=None, unlock=None):
        """strings.ACHIEVEMENTS[id] = {"name": name, "condition": text}; check í
        reg.achievements[id] (röðin er skráningarröðin), target í
        reg.achievement_targets[id] og icon í reg.achievement_icons[id] (V21).

        check(save) → int er hreint fall af vistuninni; afrekið opnast þegar
        check ≥ target (meta/achievements.py). target: heiltala ≥ 1 eða None (opnast
        þegar check ≥ 1, ekkert progress). icon: (tegund, gögn, litur eða None) með
        tegund "sprite", "combo", "rune" eða "stave". Sjálfgildi vistunar
        ("achievements", id) kemur úr reg.achievements (meta/save.py, V08)."""
        _check_id(ACHIEVEMENT, id)
        if check is not None and not callable(check):
            raise ValueError(f"achievement {id!r}: check verður að vera fall, fékk {check!r}")
        if target is not None and (isinstance(target, bool) or not isinstance(target, int)
                                   or target < 1):
            raise ValueError(f"achievement {id!r}: target verður að vera heiltala ≥ 1, "
                             f"fékk {target!r}")
        if icon is not None:
            if (not isinstance(icon, tuple) or len(icon) not in (2, 3)
                    or icon[0] not in ICON_KINDS or not isinstance(icon[1], str)):
                raise ValueError(f"achievement {id!r}: icon verður að vera (tegund, gögn, "
                                 f"litur), fékk {icon!r}")
            icon = icon if len(icon) == 3 else (icon[0], icon[1], None)
        writes = [
            (self.targets.strings.ACHIEVEMENTS, id, {"name": name, "condition": text},
             "strings.ACHIEVEMENTS"),
            (self.achievements, id, check, "reg.achievements"),
            (self.achievement_targets, id, target, "reg.achievement_targets"),
        ]
        if icon is not None:
            writes.append((self.achievement_icons, id, icon, "reg.achievement_icons"))
        self._commit([(ACHIEVEMENT, id)], writes, unlock)

    def achievement_check(self, aid, fn):
        """V21: síðari pakki setur check á afrek sem er þegar skráð án check. Óþekkt afrek,
        check sem er þegar til eða fn sem er ekki fall → ValueError."""
        if aid not in self.achievements:
            raise ValueError(f"achievement_check: {aid!r} er ekki skráð afrek")
        if self.achievements[aid] is not None:
            raise ValueError(f"achievement_check: {aid!r} hefur þegar check")
        if not callable(fn):
            raise ValueError(f"achievement_check {aid!r}: fn verður að vera fall, fékk {fn!r}")
        self.achievements[aid] = fn

    def unlock(self, kind, id, aid, name=None):
        """V21: opnun efnis af tegund án eigin skráningarfalls (variant, kvod, system, look,
        decor, …): reg.unlocks[(kind, id)] = aid og nafnið (ef gefið) í
        reg.unlock_names. Tegund með eigið skráningarfall (enemy, rune, …) → ValueError."""
        if not isinstance(kind, str) or not kind or kind in OWN_KINDS:
            raise ValueError(f"unlock: tegundin {kind!r} hefur eigið skráningarfall eða er "
                             f"ógild (notaðu unlock= þar)")
        _check_id(kind, id)
        if not isinstance(aid, str) or not aid:
            raise ValueError(f"unlock {kind}:{id}: auðkenni afreks vantar, fékk {aid!r}")
        writes = []
        if name is not None:
            if not isinstance(name, str) or not name:
                raise ValueError(f"unlock {kind}:{id}: nafn verður að vera strengur")
            writes.append((self.unlock_names, (kind, id), name, "reg.unlock_names"))
        self._commit([(kind, id)], writes, aid)

    def listener(self, event, fn):
        """V21: fn(game, **gögn) tengt við game.events (atburðinn event) í attach(game)."""
        if not isinstance(event, str) or not event:
            raise ValueError(f"listener: atburður verður að vera strengur, fékk {event!r}")
        if not callable(fn):
            raise ValueError(f"listener {event!r}: fn verður að vera fall, fékk {fn!r}")
        self.listeners.append((event, fn))

    def sound(self, id, recipe, events=(), unlock=None):
        """audio.sounds.RECIPES[id]; id aftast í reg.sound_ids og events
        ((atburður, sía), …) í reg.sound_events[id] (V22 hleður þau)."""
        _check_id(SOUND, id)
        events = tuple(_check_event(id, e) for e in events)
        sounds = self.targets.sounds
        checks = [(tuple(getattr(sounds, "ALL_IDS", ())), id, "audio.sounds.ALL_IDS"),
                  (self.sound_ids, id, "reg.sound_ids")]
        writes = [
            (sounds.RECIPES, id, recipe, "audio.sounds.RECIPES"),
            (self.sound_events, id, events, "reg.sound_events"),
        ]
        self._commit([(SOUND, id)], writes, unlock, checks=checks,
                     after=lambda: self.sound_ids.append(id))

    def strings(self, table, entries, unlock=None):
        """strings.<table>[lykill] = gildi, aðeins NÝIR lyklar; ný tafla verður til ef
        hún er ekki til. Lykill sem er til → ValueError (texta sem er til breytir
        eigandi strings.py beint)."""
        target, creates = self._table(STRING, self.targets.strings, table)
        writes = [(target, key, value, f"strings.{table}") for key, value in entries.items()]
        self._commit([(STRING, (table, key)) for key in entries], writes, unlock,
                     creates=creates)

    def sprites(self, entries, unlock=None):
        """sprites.EXTRA_SPRITES[nafn] = dict(eye=…, grid=[…]); nafn sem er í SPRITES
        eða EXTRA_SPRITES → ValueError."""
        checks, writes = self._sprite_writes(entries)
        self._commit([(SPRITE, name) for name in entries], writes, unlock, checks=checks)

    def config(self, table, entries, unlock=None):
        """config.<table>[lykill] = gildi: ný tafla ef hún er ekki til, annars aðeins
        nýir lyklar; lykill sem er til → ValueError."""
        target, creates = self._table(CONFIG, self.targets.config, table)
        writes = [(target, key, value, f"config.{table}") for key, value in entries.items()]
        self._commit([(CONFIG, (table, key)) for key in entries], writes, unlock,
                     creates=creates)

    def save_default(self, path, value, clamp=None, unlock=None):
        """reg.save_defaults: (tuple slóðar, gildi). path er tuple eða strengur sem er
        lykill á efsta stigi ("controls" → ("controls",)); „.“ → ValueError. Slóð sem er
        þegar skráð, eða liggur ofan í eða utan um skráða slóð → ValueError. Gildið
        verður að vera JSON sem kemst óbreytt fram og til baka (json.dumps/loads; t.d.
        ekki tuple, set né NaN), annars ValueError. clamp (fall gildi → gildi) fer í
        reg.save_clamps[slóð]. meta/save.py (V08) setur gildið í default_save(), fyllir
        það inn í eldri vistanir (deep_merge) og klemmir það í clamp()."""
        path = _save_path(path)
        for other, _value in self.save_defaults:
            shortest = min(len(other), len(path))
            if other[:shortest] == path[:shortest]:
                raise ValueError(f"save_default: {path!r} rekst á skráða slóð {other!r}")
        try:
            same = json.loads(json.dumps(value)) == value
        except (TypeError, ValueError, RecursionError) as exc:
            raise ValueError(f"save_default {path!r}: gildið er ekki JSON ({exc})") from None
        if not same:
            raise ValueError(f"save_default {path!r}: gildið {value!r} breytist í JSON "
                             f"(tuple, set, lyklar sem eru ekki strengir eða NaN?)")
        if clamp is not None and not callable(clamp):
            raise ValueError(f"save_default {path!r}: clamp verður að vera fall, "
                             f"fékk {clamp!r}")

        def after():
            self.save_defaults.append((path, value))
            if clamp is not None:
                self.save_clamps[path] = clamp

        self._commit([(SAVE_DEFAULT, path)], [], unlock, after=after)

    def save_upgrade(self, uid, fn):
        """reg.save_upgrades: (uid, fn). fn(data) lagar eldri vistun EINU SINNI (load()
        keyrir hverja uppfærslu sem er ekki í data["upgrades"] og bætir uid við; ný
        vistun fær öll uid strax). fn má breyta data eða skila nýju dict. uid sem er til
        → ValueError."""
        _check_id(SAVE_UPGRADE, uid)
        if not callable(fn):
            raise ValueError(f"save_upgrade {uid!r}: fn verður að vera fall, fékk {fn!r}")
        self._commit([(SAVE_UPGRADE, uid)], [], None,
                     after=lambda: self.save_upgrades.append((uid, fn)))

    # ── V47 ──
    def tune(self, path, value, reason):
        """V47: breytir tölu sem pakki v3 skráði („TAFLA.lykill.undirlykill“), með ástæðu;
        slóð úr v2 → ValueError("S7: tala úr v2 breytist ekki eftir bot"), óþekkt slóð →
        KeyError, önnur tegund → TypeError. Skráð í self.tunes (content/tuning.py; leikurinn
        flytur solhvorf.sim aldrei inn, V17)."""
        from . import tuning
        return tuning.tune(self, path, value, reason)


REGISTRY = Registry()


def _package_modules():
    """(nafn, eining) fyrir einingarnar í packs/, í stafrófsröð; hver flutt inn rétt áður
    en hún skráir sig."""
    package = importlib.import_module(PACKS_PACKAGE)
    names = sorted(info.name for info in pkgutil.iter_modules(package.__path__))
    for name in names:
        if name.startswith("_"):
            continue
        yield name, importlib.import_module(f"{PACKS_PACKAGE}.{name}")


def load_all(modules=None, reg=None):
    """Kallar á register(reg) í hverri einingu packs/ (stafrófsröð) einu sinni; skilar
    nöfnum eininganna sem voru hlaðnar. Annað kall með sama reg gerir ekkert og skilar
    []. `modules` (aðeins próf): listi af (nafn, eining) í stað möppunnar. Eining án
    register → ValueError. Villur eru ekki gleyptar."""
    if reg is None:
        reg = REGISTRY
    if reg.loaded:
        return []
    reg.loaded = True                    # á undan pökkunum: kall innan úr þeim skilar strax
    # ── V47 ── aðeins með SOLHVORF_OVERRIDES (mælingar): leikurinn flytur solhvorf.sim
    # annars aldrei inn (V17). Án breytunnar er reg.v2_paths None og overrides.origin
    # telur allt sem enginn pakki skráði "v2" (sama og afrit tekið eftir hleðslu).
    import os as _os
    _v47 = None
    if _os.environ.get("SOLHVORF_OVERRIDES"):
        from ..sim import overrides as _v47  # staðalsafnið eitt (og config)
        _v47_real = isinstance(reg.targets, _RealTargets)
        _v47.begin_load(reg, _v47_real)      # afrit slóða (uppruni v2) og SOLHVORF_OVERRIDES á v2
    if modules is None:
        source = _package_modules()
    else:
        source = sorted(modules, key=lambda item: item[0])
    loaded = []
    for name, module in source:
        if name.startswith("_"):
            continue
        register = getattr(module, "register", None)
        if not callable(register):
            raise ValueError(f"efnispakki {name!r} hefur ekkert fall register(reg)")
        reg._pack = name
        try:
            register(reg)
        finally:
            reg._pack = None
        reg.packs.append(name)
        loaded.append(name)
    if _v47 is not None:
        _v47.end_load(reg, _v47_real)        # ── V47 ── SOLHVORF_OVERRIDES á slóðir pakkanna
    return loaded


def ensure_loaded(modules=None):
    """Hleður REGISTRY einu sinni (load_all(modules, REGISTRY)); síðari köll, og köll
    innan úr pakka sem er að skrá sig, skila [] strax."""
    return load_all(modules, REGISTRY)


def attach(game, reg=None):
    """V21: hlustendur efnispakka (reg.listener) tengdir við game.events sem
    fn(game, **gögn), með game sem eiganda. Skilar fjölda tenginga. Game.__init__ kallar á
    þetta á eftir UnlockManager og á undan vistunarhlustandanum."""
    reg = REGISTRY if reg is None else reg
    events = getattr(game, "events", None)
    if events is None:
        return 0
    n = 0
    for event, fn in reg.listeners:
        def bound(_fn=fn, **data):
            return _fn(game, **data)
        events.subscribe(event, bound, owner=game)
        n += 1
    return n
