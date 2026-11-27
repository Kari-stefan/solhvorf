"""v3 · V03 (PLAN-V3.md kafli 4 og 6): efnisskráin `solhvorf/content/`.

`Registry` skrifar í töflur leiksins; prófin senda `SimpleNamespace` með nýjum dict
(`_targets()`) svo engin raunveruleg tafla breytist, nema prófin á efni sem er til í
leiknum, sem nota raunverulegu töflurnar og staðfesta að EKKERT breyttist.

Undirferli: innflutningur `solhvorf.config`/`strings` (ekkert pygame), skráning á
undan `solhvorf.game` og hleðsla `content/packs/` við `import solhvorf.game` og
`import solhvorf.scenes`. Eitt próf er samsetningarpróf:
`test_game_import_alone_loads_packs_dir` stenst aðeins eftir S-línuna í
`solhvorf/game.py` (`content.ensure_loaded()` á eftir `import pygame`).
"""

import ast
import copy
import json
import os
import pkgutil
import re
import subprocess
import sys
import textwrap
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

from solhvorf import content
from solhvorf.content import Registry

ROOT = Path(__file__).resolve().parent.parent
PACKS_DIR = ROOT / "solhvorf" / "content" / "packs"
PACKS_PACKAGE = "solhvorf.content.packs"
SUBPROCESS_TIMEOUT_S = 180
PACK_NAME_RE = re.compile(r"^v\d{2}_[a-z0-9_]+$")


# ── Gervitöflur ───────────────────────────────────
class FakeEnemy:
    pass


class FakeBoss:
    pass


class FakeWeapon:
    pass


class StatRune:                  # sama nafn og grunnklasinn: er þegar í RUNE_CLASSES
    pass


class NyRune:
    pass


GRID = {"eye": "#FFFFFF", "grid": ["..", "rr"]}
CARD = ("Gervivera", "Hún hræðist ljósið.")
RUNE_TEXT = {"meaning": "próf", "effect": "+1 í prófi."}
RECIPE = {"seconds": 0.1, "vol": 0.3, "layers": []}


def _targets():
    """Nýjar töflur með efni „sem er til“ (draugur, atgeir, fe, natttroll, hit, sunna)
    og munaðarlausum lyklum sem eru aðeins í SÍÐUSTU töflu skráningar (atómprófin)."""
    return SimpleNamespace(
        config=SimpleNamespace(
            ENEMIES={"draugur": {"hp": 24}},
            WEAPONS={"atgeir": {"cost": 0}},
            RUNES={"fe": {"cls": "StatRune", "rarity": "common"}},
            RUNE_GLYPHS={"fe": [(1, 0, 1, 6)]},
            BOSSES={"natttroll": {"hp": 900}},
            WAVES={"pools": {1: {"draugur": 5}, 2: {}, 3: {}}, "caps": {}},
            TILE=16,
        ),
        strings=SimpleNamespace(
            ENEMY_NAMES={"draugur": "Draugur", "natttroll": "Nátttröllið"},
            WEAPON_NAMES={"atgeir": "Atgeir"},
            WEAPON_STYLES={"atgeir": "Jafnvægi."},
            WEAPON_REQUIREMENTS={"munadarlaust": "Aðeins krafa."},
            RUNES={"fe": {"name": "Fé", "meaning": "auður", "effect": "+50% silfur."},
                   "munadarlaus_run": {"name": "x", "meaning": "y", "effect": "z"}},
            BOSS_LINES={"natttroll": "Dagur er í austri.", "munadarlaus_risi": "Lína."},
            ACHIEVEMENTS={"first_light": {"name": "Fyrsta ljósið", "condition": "Kveiktu."},
                          "munadarlaust_afrek": {"name": "x", "condition": "y"}},
            HUD={"silver": "Silfur"},
            STORY=["Lína."],
        ),
        sprites=SimpleNamespace(SPRITES={"sunna": GRID}, EXTRA_SPRITES={"amma_lamp": GRID}),
        enemies=SimpleNamespace(ENEMY_CLASSES={"draugur": FakeEnemy}),
        bosses=SimpleNamespace(BOSS_CLASSES={"natttroll": FakeBoss}),
        weapons=SimpleNamespace(WEAPON_CLASSES={"atgeir": FakeWeapon}),
        runes=SimpleNamespace(RUNE_CLASSES={"StatRune": StatRune}),
        sounds=SimpleNamespace(RECIPES={"hit": RECIPE},
                               ALL_IDS=("hit", "munadarlaust_hljod")),
        anim=SimpleNamespace(STYLES={"draugur": "hover", "amma": "walk"}),
    )


REG_STATE = ("loaded", "packs", "entries", "unlocks", "cards", "achievements", "sound_ids",
             "sound_events", "save_defaults")


def _snapshot(targets, reg):
    tables = {name: copy.deepcopy(vars(ns)) for name, ns in vars(targets).items()}
    state = {k: copy.deepcopy(getattr(reg, k)) for k in REG_STATE}
    return tables, state


def _real_tables():
    """Lyklar raunverulegu taflnanna sem skráin skrifar í (og heiti eininga config og
    strings), til að staðfesta að misheppnuð skráning á efni leiksins breyti engu."""
    from solhvorf import config, sprites, strings
    from solhvorf.audio import sounds
    from solhvorf.combat.weapons import WEAPON_CLASSES
    from solhvorf.entities.bosses import BOSS_CLASSES
    from solhvorf.entities.enemies import ENEMY_CLASSES
    from solhvorf.render.anim import STYLES
    from solhvorf.runes import RUNE_CLASSES
    tables = {
        "config.ENEMIES": config.ENEMIES, "config.WEAPONS": config.WEAPONS,
        "config.RUNES": config.RUNES, "config.RUNE_GLYPHS": config.RUNE_GLYPHS,
        "config.BOSSES": config.BOSSES,
        "ENEMY_CLASSES": ENEMY_CLASSES, "BOSS_CLASSES": BOSS_CLASSES,
        "WEAPON_CLASSES": WEAPON_CLASSES, "RUNE_CLASSES": RUNE_CLASSES,
        "strings.ENEMY_NAMES": strings.ENEMY_NAMES,
        "strings.WEAPON_NAMES": strings.WEAPON_NAMES,
        "strings.WEAPON_STYLES": strings.WEAPON_STYLES,
        "strings.WEAPON_REQUIREMENTS": strings.WEAPON_REQUIREMENTS,
        "strings.RUNES": strings.RUNES, "strings.BOSS_LINES": strings.BOSS_LINES,
        "strings.ACHIEVEMENTS": strings.ACHIEVEMENTS, "strings.HUD": strings.HUD,
        "sprites.SPRITES": sprites.SPRITES, "sprites.EXTRA_SPRITES": sprites.EXTRA_SPRITES,
        "RECIPES": sounds.RECIPES, "STYLES": STYLES,
    }
    snap = {label: list(table) for label, table in tables.items()}
    for floor, pool in config.WAVES["pools"].items():
        snap[f"pools[{floor}]"] = list(pool)
    snap["config"] = sorted(vars(config))
    snap["strings"] = sorted(vars(strings))
    return snap


# ── Gervipakki sem skráir allt ────────────────────
def _check_gervi(save_data):
    return True


def _gervi_register(reg):
    reg.enemy("gervivera", FakeEnemy, {"hp": 10, "speed": 40}, "Gervivera", card=CARD,
              sprites={"gervivera": GRID, "gervivera_b": GRID}, anim="hover",
              pools={1: 2, 3: 1})
    reg.boss("gervirisi", FakeBoss, {"hp": 500}, "Ég er risi.",
             card=("Gervirisi", "Hann dagar uppi."), unlock="first_light")
    reg.strings("ENEMY_NAMES", {"gervirisi": "Gervirisinn"})
    reg.weapon("gervivopn", FakeWeapon, {"cost": 100}, "Gervivopn", "Stíll.",
               "Sigraðu Gervirisann")
    reg.weapon("gervivopn2", FakeWeapon, {"cost": 0}, "Gervivopn 2", "Stíll 2.", None)
    reg.rune("gervirun", StatRune, {"rarity": "common", "stat": "x", "add": 1},
             [(0, 0, 1, 1)], "Gervirún", RUNE_TEXT)
    reg.rune("nyrun", NyRune, {"cls": "NyRune", "rarity": "rare"}, [(0, 0, 2, 2)],
             "Nýrún", {"meaning": "ný", "effect": "+2."}, unlock="first_light")
    reg.achievement("gervi_afrek", "Gerviafrek", "Gerðu eitthvað.", _check_gervi)
    reg.sound("gervi_hljod", RECIPE, events=[("enemy_died", ("enemy_id", "gervivera")),
                                             ("room_cleared", None)])
    reg.sound("gervi_hljod2", RECIPE)
    reg.strings("HUD", {"gervi": "Gervi"})
    reg.strings("V03_NY_TAFLA", {"a": "A", "b": "B"})
    reg.sprites({"gervi_skraut": GRID})
    reg.config("V03_TAFLA", {"hradi": 3})
    reg.config("WAVES", {"v03_gervi": 1})
    reg.save_default(("meta", "gervi"), [])
    reg.save_default("gervi_stillingar", {"a": 1}, unlock="first_light")


def test_registry_writes_all_tables():
    t = _targets()
    reg = Registry(targets=t)
    pack = types.ModuleType("v99_gervi")
    pack.register = _gervi_register
    assert content.load_all(modules=[("v99_gervi", pack)], reg=reg) == ["v99_gervi"]
    c, s = t.config, t.strings

    # Vera: config, klasi, nafn, spjald, sprites, hreyfistíll og pool
    assert c.ENEMIES["gervivera"] == {"hp": 10, "speed": 40}
    assert t.enemies.ENEMY_CLASSES["gervivera"] is FakeEnemy
    assert s.ENEMY_NAMES["gervivera"] == "Gervivera"
    assert reg.cards[("enemy", "gervivera")] == CARD
    assert t.sprites.EXTRA_SPRITES["gervivera"] is GRID
    assert t.sprites.EXTRA_SPRITES["gervivera_b"] is GRID
    assert "gervivera" not in t.sprites.SPRITES
    assert t.anim.STYLES["gervivera"] == "hover"
    assert c.WAVES["pools"][1] == {"draugur": 5, "gervivera": 2}
    assert c.WAVES["pools"][2] == {}
    assert c.WAVES["pools"][3] == {"gervivera": 1}

    # Boss: config, klasi, lína, spjald; nafnið með reg.strings
    assert c.BOSSES["gervirisi"] == {"hp": 500}
    assert t.bosses.BOSS_CLASSES["gervirisi"] is FakeBoss
    assert s.BOSS_LINES["gervirisi"] == "Ég er risi."
    assert reg.cards[("boss", "gervirisi")] == ("Gervirisi", "Hann dagar uppi.")
    assert s.ENEMY_NAMES["gervirisi"] == "Gervirisinn"
    assert set(reg.cards) == {("enemy", "gervivera"), ("boss", "gervirisi")}

    # Vopn: requirement aðeins ef ekki None
    assert c.WEAPONS["gervivopn"] == {"cost": 100}
    assert t.weapons.WEAPON_CLASSES["gervivopn"] is FakeWeapon
    assert s.WEAPON_NAMES["gervivopn"] == "Gervivopn"
    assert s.WEAPON_STYLES["gervivopn"] == "Stíll."
    assert s.WEAPON_REQUIREMENTS["gervivopn"] == "Sigraðu Gervirisann"
    assert "gervivopn2" in c.WEAPONS and "gervivopn2" not in s.WEAPON_REQUIREMENTS
    assert list(c.WEAPONS) == ["atgeir", "gervivopn", "gervivopn2"]

    # Rún: cls = cls.__name__; RUNE_CLASSES aðeins ef ekki til
    assert c.RUNES["gervirun"] == {"cls": "StatRune", "rarity": "common", "stat": "x",
                                   "add": 1}
    assert c.RUNES["nyrun"] == {"cls": "NyRune", "rarity": "rare"}
    assert t.runes.RUNE_CLASSES == {"StatRune": StatRune, "NyRune": NyRune}
    assert c.RUNE_GLYPHS["gervirun"] == [(0, 0, 1, 1)]
    assert s.RUNES["gervirun"] == {"name": "Gervirún", **RUNE_TEXT}
    assert s.RUNES["nyrun"] == {"name": "Nýrún", "meaning": "ný", "effect": "+2."}

    # Afrek
    assert s.ACHIEVEMENTS["gervi_afrek"] == {"name": "Gerviafrek",
                                             "condition": "Gerðu eitthvað."}
    assert reg.achievements == {"gervi_afrek": _check_gervi}

    # Hljóð
    assert t.sounds.RECIPES["gervi_hljod"] is RECIPE
    assert reg.sound_ids == ["gervi_hljod", "gervi_hljod2"]
    assert reg.sound_events == {
        "gervi_hljod": (("enemy_died", ("enemy_id", "gervivera")), ("room_cleared", None)),
        "gervi_hljod2": (),
    }

    # Strengir, sprites, config og vistunarlyklar
    assert s.HUD == {"silver": "Silfur", "gervi": "Gervi"}
    assert s.V03_NY_TAFLA == {"a": "A", "b": "B"}
    assert t.sprites.EXTRA_SPRITES["gervi_skraut"] is GRID
    assert c.V03_TAFLA == {"hradi": 3}
    assert c.WAVES["v03_gervi"] == 1
    assert reg.save_defaults == [(("meta", "gervi"), []), (("gervi_stillingar",), {"a": 1})]

    # Skráningarröð, pakki og opnanir (None sjálfgefið, annars gefið gildi)
    assert reg.packs == ["v99_gervi"]
    assert reg.entries == [
        ("enemy", "gervivera", "v99_gervi"),
        ("boss", "gervirisi", "v99_gervi"),
        ("string", ("ENEMY_NAMES", "gervirisi"), "v99_gervi"),
        ("weapon", "gervivopn", "v99_gervi"),
        ("weapon", "gervivopn2", "v99_gervi"),
        ("rune", "gervirun", "v99_gervi"),
        ("rune", "nyrun", "v99_gervi"),
        ("achievement", "gervi_afrek", "v99_gervi"),
        ("sound", "gervi_hljod", "v99_gervi"),
        ("sound", "gervi_hljod2", "v99_gervi"),
        ("string", ("HUD", "gervi"), "v99_gervi"),
        ("string", ("V03_NY_TAFLA", "a"), "v99_gervi"),
        ("string", ("V03_NY_TAFLA", "b"), "v99_gervi"),
        ("sprite", "gervi_skraut", "v99_gervi"),
        ("config", ("V03_TAFLA", "hradi"), "v99_gervi"),
        ("config", ("WAVES", "v03_gervi"), "v99_gervi"),
        ("save_default", ("meta", "gervi"), "v99_gervi"),
        ("save_default", ("gervi_stillingar",), "v99_gervi"),
    ]
    assert set(reg.unlocks) == {(kind, ident) for kind, ident, _ in reg.entries}
    opened = {key for key, aid in reg.unlocks.items() if aid is not None}
    assert opened == {("boss", "gervirisi"), ("rune", "nyrun"),
                      ("save_default", ("gervi_stillingar",))}
    assert all(reg.unlocks[key] == "first_light" for key in opened)
    assert reg.unlocks[("enemy", "gervivera")] is None

    # Skráning utan load_all: enginn pakki
    reg.strings("HUD", {"utan": "Utan"}, unlock="daybreak")
    assert reg.entries[-1] == ("string", ("HUD", "utan"), None)
    assert reg.unlocks[("string", ("HUD", "utan"))] == "daybreak"


def test_real_targets_are_the_game_tables():
    """Registry() án targets skrifar í raunverulegu einingarnar (fluttar inn letilega)."""
    from solhvorf import config, sprites, strings
    from solhvorf.audio import sounds
    from solhvorf.combat import weapons
    from solhvorf.entities import bosses, enemies
    from solhvorf.render import anim
    from solhvorf import runes
    t = Registry().targets
    assert t.config is config and t.strings is strings and t.sprites is sprites
    assert t.enemies is enemies and t.bosses is bosses and t.weapons is weapons
    assert t.runes is runes and t.sounds is sounds and t.anim is anim
    assert set(content.TARGET_MODULES) == {"config", "strings", "sprites", "enemies",
                                           "bosses", "weapons", "runes", "sounds", "anim"}
    with pytest.raises(AttributeError):
        t.game


# ── Tvítekning: ValueError og engin tafla breytist ──
def _enemy(reg, ident, **kw):
    reg.enemy(ident, FakeEnemy, {"hp": 1}, "Vera", card=kw.pop("card", CARD), **kw)


DUP_CASES = {
    "enemy": (
        lambda r: _enemy(r, "nyvera"),
        [lambda r: _enemy(r, "draugur"),                                  # til í leiknum
         lambda r: _enemy(r, "nyvera2", sprites={"nyvera2": GRID, "sunna": GRID}),
         lambda r: _enemy(r, "nyvera2", sprites={"amma_lamp": GRID}, anim="walk"),
         lambda r: _enemy(r, "amma", anim="walk"),                        # aðeins í STYLES
         lambda r: _enemy(r, "nyvera2", pools={1: 2, 9: 1}),              # engin 9. hæð
         lambda r: _enemy(r, "nyvera2", pools={1: 2}, card=None)],
        lambda r: _enemy(r, "draugur"),
    ),
    "weapon": (
        lambda r: r.weapon("nyvopn", FakeWeapon, {}, "Nýtt", "Stíll.", "Krafa"),
        [lambda r: r.weapon("atgeir", FakeWeapon, {}, "A", "S.", None),
         lambda r: r.weapon("munadarlaust", FakeWeapon, {}, "M", "S.", "Krafa")],
        lambda r: r.weapon("atgeir", FakeWeapon, {}, "A", "S.", None),
    ),
    "rune": (
        lambda r: r.rune("nyrun", NyRune, {"rarity": "common"}, [], "Ný", RUNE_TEXT),
        [lambda r: r.rune("fe", NyRune, {"rarity": "common"}, [], "Fé", RUNE_TEXT),
         lambda r: r.rune("munadarlaus_run", NyRune, {}, [], "M", RUNE_TEXT),
         lambda r: r.rune("nyrun2", type("StatRune", (), {}), {}, [], "Ný", RUNE_TEXT),
         lambda r: r.rune("nyrun2", NyRune, {"cls": "Annar"}, [], "Ný", RUNE_TEXT),
         lambda r: r.rune("nyrun2", NyRune, {}, [], "Ný", {"meaning": "m"})],
        lambda r: r.rune("fe", NyRune, {"rarity": "common"}, [], "Fé", RUNE_TEXT),
    ),
    "boss": (
        lambda r: r.boss("nyrisi", FakeBoss, {}, "Lína.", card=CARD),
        [lambda r: r.boss("natttroll", FakeBoss, {}, "Lína.", card=CARD),
         lambda r: r.boss("munadarlaus_risi", FakeBoss, {}, "Lína.", card=CARD)],
        lambda r: r.boss("natttroll", FakeBoss, {}, "Lína.", card=CARD),
    ),
    "sound": (
        lambda r: r.sound("nytt_hljod", RECIPE, events=[("room_cleared", None)]),
        [lambda r: r.sound("hit", RECIPE),
         lambda r: r.sound("munadarlaust_hljod", RECIPE),
         lambda r: r.sound("nytt_hljod2", RECIPE, events=["room_cleared"])],
        lambda r: r.sound("hit", RECIPE),
    ),
    "sprite": (
        lambda r: r.sprites({"nytt_sprite": GRID}),
        [lambda r: r.sprites({"nytt2": GRID, "sunna": GRID}),
         lambda r: r.sprites({"nytt2": GRID, "amma_lamp": GRID}),
         lambda r: r.sprites({"nytt2": GRID, "nytt3": ["..", ".."]})],
        lambda r: r.sprites({"sunna": GRID}),
    ),
    "strings": (
        lambda r: r.strings("HUD", {"nytt": "Nýtt"}),
        [lambda r: r.strings("HUD", {"nytt2": "x", "silver": "y"}),
         lambda r: r.strings("STORY", {"nytt2": "x"}),                   # ekki dict
         lambda r: r.strings("hud", {"nytt2": "x"})],                    # ekki hástafir
        lambda r: r.strings("ENEMY_NAMES", {"v03_nytt": "x", "draugur": "y"}),
    ),
    "config": (
        lambda r: r.config("V03_TAFLA", {"a": 1}),
        [lambda r: r.config("ENEMIES", {"nytt": {}, "draugur": {}}),
         lambda r: r.config("TILE", {"a": 1})],
        lambda r: r.config("ENEMIES", {"v03_nytt": {}, "draugur": {}}),
    ),
    "achievement": (
        lambda r: r.achievement("nytt_afrek", "Nýtt", "Gerðu það.", _check_gervi),
        [lambda r: r.achievement("first_light", "F", "K.", _check_gervi),
         lambda r: r.achievement("munadarlaust_afrek", "M", "K.", _check_gervi)],
        lambda r: r.achievement("first_light", "F", "K.", _check_gervi),
    ),
}


@pytest.mark.parametrize("kind", list(DUP_CASES))
def test_duplicate_id_raises_and_writes_nothing(kind):
    first, conflicts, real = DUP_CASES[kind]
    t = _targets()
    reg = Registry(targets=t)
    first(reg)
    before = _snapshot(t, reg)
    with pytest.raises(ValueError):
        first(reg)                                   # sama id eða lykill aftur
    assert _snapshot(t, reg) == before
    for k, case in enumerate(conflicts):
        with pytest.raises(ValueError):
            case(reg)
        assert _snapshot(t, reg) == before, f"{kind}: árekstur {k} skildi eitthvað eftir"

    # Efni sem er til í leiknum, í raunverulegu töflunum: ValueError og engu breytt
    real_reg = Registry()
    real_before = _real_tables()
    with pytest.raises(ValueError):
        real(real_reg)
    assert _real_tables() == real_before
    assert real_reg.entries == [] and real_reg.unlocks == {} and real_reg.cards == {}


def test_enemy_and_boss_without_card_raise():
    t = _targets()
    reg = Registry(targets=t)
    before = _snapshot(t, reg)
    bad = [
        lambda: reg.enemy("nyvera", FakeEnemy, {}, "Ný"),
        lambda: reg.enemy("nyvera", FakeEnemy, {}, "Ný", None, sprites={"nyvera": GRID}),
        lambda: reg.enemy("nyvera", FakeEnemy, {}, "Ný", card=None, pools={1: 1}),
        lambda: reg.enemy("nyvera", FakeEnemy, {}, "Ný", card=("Aðeins titill",)),
        lambda: reg.enemy("nyvera", FakeEnemy, {}, "Ný", card=("Titill", "")),
        lambda: reg.enemy("nyvera", FakeEnemy, {}, "Ný", card="Titill og lína"),
        lambda: reg.boss("nyrisi", FakeBoss, {}, "Lína."),
        lambda: reg.boss("nyrisi", FakeBoss, {}, "Lína.", card=None),
        lambda: reg.boss("nyrisi", FakeBoss, {}, "Lína.", card=("Titill", "Lína", "Of")),
    ]
    for k, call in enumerate(bad):
        with pytest.raises(ValueError):
            call()
        assert _snapshot(t, reg) == before, f"kall {k} skildi eitthvað eftir"
    reg.enemy("nyvera", FakeEnemy, {}, "Ný", ["Ný vera", "Lína."])
    reg.boss("nyrisi", FakeBoss, {}, "Lína.", card=("Nýr risi", "Lína."))
    assert reg.cards == {("enemy", "nyvera"): ("Ný vera", "Lína."),
                         ("boss", "nyrisi"): ("Nýr risi", "Lína.")}


def test_save_default_path_forms():
    reg = Registry(targets=SimpleNamespace())
    reg.save_default(("a", "b"), 1)
    reg.save_default("controls", {"dash": "space"})
    assert reg.save_defaults == [(("a", "b"), 1), (("controls",), {"dash": "space"})]
    assert reg.unlocks == {("save_default", ("a", "b")): None,
                           ("save_default", ("controls",)): None}
    before = copy.deepcopy((reg.save_defaults, reg.unlocks, reg.entries))
    for bad in ("settings.mono", "", (), ("a", ""), ["a", "c"], ("a", 1), None,
                ("a", "b"), "controls", ("controls",), ("a",), ("a", "b", "c"),
                ("controls", "dash")):
        with pytest.raises(ValueError):
            reg.save_default(bad, 0)
        assert (reg.save_defaults, reg.unlocks, reg.entries) == before, bad
    reg.save_default(("settings", "mono"), False, unlock="first_light")
    assert reg.save_defaults[-1] == (("settings", "mono"), False)
    assert reg.unlocks[("save_default", ("settings", "mono"))] == "first_light"


# ── Hleðsla ───────────────────────────────────────
def _pack(name, calls):
    mod = types.ModuleType(f"gervi_{name}")

    def register(reg):
        calls.append((name, reg))
    mod.register = register
    return mod


def test_load_all_alphabetical_and_once(monkeypatch):
    calls = []
    reg = Registry(targets=_targets())
    mods = [("b", _pack("b", calls)), ("a", _pack("a", calls)),
            ("_hjalp", _pack("_hjalp", calls))]
    assert content.load_all(modules=mods, reg=reg) == ["a", "b"]
    assert [name for name, _ in calls] == ["a", "b"]
    assert all(r is reg for _, r in calls)
    assert reg.packs == ["a", "b"] and reg.loaded
    assert content.load_all(modules=mods, reg=reg) == []        # annað kall: ekkert
    assert len(calls) == 2 and reg.packs == ["a", "b"]

    # ensure_loaded(): REGISTRY hlaðin einu sinni; kall innan úr register skilar strax
    fresh = Registry(targets=_targets())
    monkeypatch.setattr(content, "REGISTRY", fresh)
    inner = []
    late = []
    mod_c = types.ModuleType("gervi_c")

    def register_c(r):
        assert r is fresh and fresh.loaded              # flaggið er sett á undan pökkunum
        inner.append(content.ensure_loaded())
        inner.append(content.ensure_loaded(modules=[("d", _pack("d", late))]))
        inner.append(content.load_all())
        r.strings("HUD", {"v03_c": "C"})
    mod_c.register = register_c
    assert content.ensure_loaded(modules=[("c", mod_c)]) == ["c"]
    assert inner == [[], [], []] and late == []
    assert content.ensure_loaded(modules=[("c", mod_c)]) == []
    assert content.ensure_loaded() == []                # mappan er ekki skoðuð aftur
    assert fresh.packs == ["c"]
    assert fresh.entries == [("string", ("HUD", "v03_c"), "c")]
    assert fresh.targets.strings.HUD["v03_c"] == "C"


def test_pack_without_register_raises():
    reg = Registry(targets=_targets())
    with pytest.raises(ValueError, match="register"):
        content.load_all(modules=[("v99_tomur", types.ModuleType("tomur"))], reg=reg)
    assert reg.packs == []

    not_callable = types.ModuleType("ekki_fall")
    not_callable.register = 5
    with pytest.raises(ValueError, match="register"):
        content.load_all(modules=[("v99_ekki", not_callable)],
                         reg=Registry(targets=_targets()))

    # Villur í register eru ekki gleyptar; pakkinn er ekki talinn hlaðinn
    broken = types.ModuleType("bilaður")

    def register(r):
        r.strings("HUD", {"v03_fyrir": "x"})
        raise RuntimeError("bilað")
    broken.register = register
    reg2 = Registry(targets=_targets())
    with pytest.raises(RuntimeError, match="bilað"):
        content.load_all(modules=[("v99_bilad", broken)], reg=reg2)
    assert reg2.packs == [] and reg2._pack is None
    assert reg2.entries == [("string", ("HUD", "v03_fyrir"), "v99_bilad")]


# ── Undirferli: innflutningur ─────────────────────
def _run(code):
    """Keyrir `code` í nýju Python-ferli í rót verkefnisins; síðasta lína úttaksins er
    JSON sem er skilað."""
    env = dict(os.environ)
    env.update({"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy",
                "PYGAME_HIDE_SUPPORT_PROMPT": "1", "PYTHONIOENCODING": "utf-8"})
    env["PYTHONPATH"] = os.pathsep.join(p for p in (str(ROOT), env.get("PYTHONPATH")) if p)
    proc = subprocess.run([sys.executable, "-c", textwrap.dedent(code)], cwd=ROOT, env=env,
                          capture_output=True, text=True, encoding="utf-8",
                          timeout=SUBPROCESS_TIMEOUT_S)
    assert proc.returncode == 0, proc.stderr
    return json.loads(proc.stdout.strip().splitlines()[-1])


def _dir_packs():
    return sorted(m.name for m in pkgutil.iter_modules([str(PACKS_DIR)])
                  if not m.name.startswith("_"))


def test_import_strings_and_config_does_not_import_pygame():
    out = _run("""
        import json, sys
        import solhvorf, solhvorf.config, solhvorf.strings

        def bad():
            return sorted(m for m in sys.modules
                          if m == "pygame" or m.startswith("pygame.")
                          or m == "solhvorf.content.packs"
                          or m.startswith("solhvorf.content.packs."))

        first = bad()
        content_before = "solhvorf.content" in sys.modules
        from solhvorf import content
        after_import = bad()
        reg = content.Registry()                 # letilegt: ekkert flutt inn enn
        reg.strings("V03_PROBE", {"a": "A"})
        reg.config("V03_PROBE", {"a": 1})
        reg.save_default(("v03", "probe"), 0)
        print(json.dumps({"first": first, "content_before": content_before,
                          "after_import": after_import, "after_register": bad(),
                          "loaded": content.REGISTRY.loaded}))
    """)
    assert out["first"] == []
    assert out["content_before"] is False
    assert out["after_import"] == []
    assert out["after_register"] == []
    assert out["loaded"] is False


def test_content_registered_before_game_import_is_seen():
    out = _run("""
        import json, sys, types
        from solhvorf import content

        def register(reg):
            from solhvorf.combat.weapons import Atgeir
            from solhvorf.config import WEAPONS
            reg.weapon("v03_gervivopn", Atgeir, dict(WEAPONS["atgeir"]), "Gervivopn",
                       "Gervistíll.", None)

        pack = types.ModuleType("gervi")
        pack.register = register
        loaded = content.ensure_loaded(modules=[("gervi", pack)])
        import pygame
        import solhvorf.game as game
        from solhvorf.meta import achievements
        print(json.dumps({
            "loaded": loaded, "packs": content.REGISTRY.packs,
            "cycle": list(game.SMOKE_WEAPON_CYCLE),
            "weapon_count": achievements.WEAPON_COUNT,
            "dir_packs": sorted(m for m in sys.modules
                                if m.startswith("solhvorf.content.packs.")),
            "pygame_init": pygame.get_init(),
        }))
    """)
    assert out["loaded"] == ["gervi"]
    assert out["packs"] == ["gervi"]                   # mappan var ekki hlaðin líka
    assert out["dir_packs"] == []
    assert out["cycle"][-1] == "v03_gervivopn"
    assert out["weapon_count"] == len(out["cycle"])
    assert out["pygame_init"] is False


def test_game_import_alone_loads_packs_dir():
    """Samsetningarpróf: stenst eftir S-línu V03 í solhvorf/game.py."""
    out = _run("""
        import json
        import pygame
        import solhvorf.game
        from solhvorf import content
        print(json.dumps({"loaded": content.REGISTRY.loaded,
                          "packs": content.REGISTRY.packs,
                          "pygame_init": pygame.get_init()}))
    """)
    assert out["loaded"] is True, ("solhvorf.game kallar ekki á content.ensure_loaded() "
                                   "(S-lína V03 í game.py)")
    assert out["packs"] == _dir_packs()
    assert out["pygame_init"] is False


def test_scenes_import_loads_packs_dir():
    out = _run("""
        import json
        import solhvorf.scenes
        from solhvorf import content
        print(json.dumps({"loaded": content.REGISTRY.loaded,
                          "packs": content.REGISTRY.packs}))
    """)
    assert out["loaded"] is True
    assert out["packs"] == _dir_packs()


# ── Innflutningur pakka (AST) ─────────────────────
ALLOWED_EXACT = ("solhvorf.config", "solhvorf.strings", "solhvorf.sprites",
                 "solhvorf.audio.synth")
ALLOWED_TREES = ("solhvorf.entities", "solhvorf.combat", "solhvorf.runes", "solhvorf.render",
                 "pygame")
DYNAMIC_IMPORTS = ("importlib.import_module", "import_module", "__import__")


def _module_allowed(name):
    if name in ALLOWED_EXACT:
        return True
    if any(name == tree or name.startswith(tree + ".") for tree in ALLOWED_TREES):
        return True
    top = name.partition(".")[0]
    if top == "solhvorf" or not top:
        return False
    return top in sys.stdlib_module_names


def _resolve(level, module, package):
    if not level:
        return module or ""
    parts = package.split(".")
    if level > len(parts):
        return None
    base = ".".join(parts[:len(parts) - level + 1])
    return f"{base}.{module}" if module else base


def _call_name(func):
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute) and isinstance(func.value, ast.Name):
        return f"{func.value.id}.{func.attr}"
    return ""


def forbidden_imports(source, package=PACKS_PACKAGE):
    """[(lína, eining)] fyrir hvern innflutning sem pakki má ekki gera (líka inni í
    föllum og importlib.import_module("…") með föstum streng)."""
    bad = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            bad += [(node.lineno, a.name) for a in node.names if not _module_allowed(a.name)]
        elif isinstance(node, ast.ImportFrom):
            base = _resolve(node.level, node.module, package)
            if base is None:
                bad.append((node.lineno, "." * node.level + (node.module or "")))
            elif not _module_allowed(base):
                for alias in node.names:
                    full = f"{base}.{alias.name}"
                    if alias.name == "*" or not _module_allowed(full):
                        bad.append((node.lineno, full))
        elif isinstance(node, ast.Call) and _call_name(node.func) in DYNAMIC_IMPORTS:
            arg = node.args[0] if node.args else None
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                if arg.value.startswith(".") or not _module_allowed(arg.value):
                    bad.append((node.lineno, arg.value))
    return bad


GOOD_IMPORTS = [
    "import math", "from __future__ import annotations", "import random, itertools",
    "import pygame", "from pygame.math import Vector2", "import pygame.gfxdraw",
    "from solhvorf import config, strings, sprites", "from solhvorf.config import ENEMIES",
    "import solhvorf.config", "from ... import config", "from ...strings import HUD",
    "from ...entities.enemies.base import Enemy", "from ...entities import enemies",
    "import solhvorf.entities.enemies.draugur", "from ...combat.weapons import Atgeir",
    "from ...runes.base import StatRune", "from ...render import anim",
    "from ...audio.synth import Synth", "from ...audio import synth",
    "import solhvorf.audio.synth", "importlib.import_module('solhvorf.render.anim')",
]
BAD_IMPORTS = [
    "import solhvorf.game", "from solhvorf import game", "from ... import game",
    "from ...game import Game", "from ...meta.save import default_save",
    "from ...meta import save", "import solhvorf.meta.achievements",
    "import solhvorf.states.run", "from ...states import run", "from ...audio import sounds",
    "from ...audio.audio import AudioManager", "from .. import content",
    "from . import v10_annar", "from .v10_annar import X", "import solhvorf",
    "from solhvorf import *", "import numpy", "from .... import x",
    "def f():\n    from solhvorf.meta import stats",
    "importlib.import_module('solhvorf.game')", "__import__('solhvorf.states.run')",
    "importlib.import_module('.v10_annar', __package__)",
]


@pytest.mark.parametrize("source", GOOD_IMPORTS)
def test_pack_import_checker_accepts_allowed(source):
    assert forbidden_imports(source) == []


@pytest.mark.parametrize("source", BAD_IMPORTS)
def test_pack_import_checker_rejects_forbidden(source):
    assert forbidden_imports(source) != []


def test_packs_import_only_allowed_modules():
    files = sorted(PACKS_DIR.rglob("*.py"))
    assert PACKS_DIR / "__init__.py" in files
    problems = {}
    for path in files:
        package = ".".join(path.parent.relative_to(ROOT).parts)
        bad = forbidden_imports(path.read_text(encoding="utf-8"), package)
        if bad:
            problems[path.relative_to(ROOT).as_posix()] = bad
    assert problems == {}


def test_pack_modules_follow_naming_rule():
    """Hver eining í packs/ (nema „_…“) heitir v<nn>_<heiti> og skilgreinir register."""
    for name in _dir_packs():
        assert PACK_NAME_RE.match(name), name
        path = PACKS_DIR / f"{name}.py"
        if not path.exists():
            path = PACKS_DIR / name / "__init__.py"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        assert any(isinstance(n, ast.FunctionDef) and n.name == "register"
                   for n in tree.body), f"{name}: ekkert register(reg)"
