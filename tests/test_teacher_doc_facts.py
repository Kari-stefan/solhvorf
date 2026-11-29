"""Próf D2: tools/teacher_doc/facts.py (tölur og töflur hönnunarskjalsins).

Gildin eru borin saman við config/strings beint, ekki við fasta."""

import importlib
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
try:
    facts = importlib.import_module("tools.teacher_doc.facts")
except ImportError:
    spec = importlib.util.spec_from_file_location("teacher_doc_facts",
                                                  ROOT / "tools" / "teacher_doc" / "facts.py")
    facts = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(facts)

from solhvorf import config, strings  # noqa: E402
from expected_counts import EXPECTED  # noqa: E402

FactError = facts.FactError


# ── resolve: form ──
def test_cfg_int_matches_config():
    assert facts.resolve("cfg.LAMP.max_oil") == str(config.LAMP["max_oil"])


def test_cfg_nested_int_keys_and_lists():
    assert facts.resolve("cfg.WAVES.budgets.1.0") == str(config.WAVES["budgets"][1][0])
    assert facts.resolve("cfg.SILVER.boss.0") == str(config.SILVER["boss"][0])
    assert facts.resolve("cfg.WORLD.hall.1") == str(config.WORLD["hall"][1])


def test_cfg_float_icelandic():
    expected = str(config.LAMP["drain_per_s"]).replace(".", ",")
    assert facts.resolve("cfg.LAMP.drain_per_s") == expected


def test_str_verbatim():
    assert facts.resolve("str.STORY.0") == strings.STORY[0]
    assert facts.resolve("str.BOSS_LINES.gryla") == strings.BOSS_LINES["gryla"]


def test_spaces_tolerated():
    assert facts.resolve("  cfg.LAMP.max_oil   |  int ") == str(config.LAMP["max_oil"])
    assert facts.resolve(" = cfg.LAMP.max_oil / cfg.LAMP.drain_per_s | int ") == \
        str(int(round(config.LAMP["max_oil"] / config.LAMP["drain_per_s"])))


def test_n_values_match_config():
    assert facts.resolve("n.runes") == str(len(config.RUNES))
    assert facts.resolve("n.enemies") == str(len(config.ENEMIES))
    assert facts.resolve("n.bosses") == str(len(config.BOSSES))
    assert facts.resolve("n.weapons") == str(len(config.WEAPONS))
    assert facts.resolve("n.staves") == str(len(config.STAVES["order"]))
    assert facts.resolve("n.palette") == str(len(config.PALETTE))
    lv = sum(len(g["costs"]) for g in config.GARMENTS.values())
    assert facts.resolve("n.garment_levels") == str(lv)
    cost = sum(sum(g["costs"]) for g in config.GARMENTS.values()) + \
        sum(w["cost"] for w in config.WEAPONS.values())
    assert facts.resolve("n.meta_cost") == facts.fmt_num(cost)


def test_m_and_git_forms_resolve():
    assert facts.resolve("m.benchmark_limit_ms") == facts.fmt_num(
        importlib.import_module("solhvorf.game").BENCH_LIMIT_MS)
    assert facts.resolve("m.python")
    assert facts.resolve("git.first_date")          # „–“ ef git vantar


# ── snið ──
def test_formats():
    L = config.LAMP
    assert facts.resolve("cfg.LAMP.dark_speed_mult | pct_more") == \
        facts.fmt_num((L["dark_speed_mult"] - 1) * 100) + "%"
    assert facts.resolve("cfg.LAMP.drop_chance | pct") == facts.fmt_num(L["drop_chance"] * 100) + "%"
    assert facts.resolve("cfg.RUNES.ur.mul | pct_less") == \
        facts.fmt_num((1 - config.RUNES["ur"]["mul"]) * 100) + "%"
    assert facts.resolve("cfg.FLARE.stun_ms | s") == facts.fmt_num(config.FLARE["stun_ms"] / 1000)
    assert facts.resolve("cfg.SCALE | x") == "×" + str(config.SCALE)
    a, b = config.CHEST["silver"]
    assert facts.resolve("cfg.CHEST.silver | range") == f"{a}–{b}"
    assert facts.resolve("cfg.WAVES.budgets.1 | list") == " / ".join(
        str(x) for x in config.WAVES["budgets"][1])
    assert facts.resolve("cfg.RUNES | len") == str(len(config.RUNES))
    assert facts.resolve("cfg.WAVES.budgets.3 | max") == str(max(config.WAVES["budgets"][3]))
    assert facts.resolve("cfg.LAMP.drain_per_s | 1") == "0,4"


def test_icelandic_number_format():
    assert facts.fmt_num(0.4) == "0,4"
    assert facts.fmt_num(12345) == "12.345"
    assert facts.fmt_num(1234) == "1234"
    assert facts.fmt_num(20.0) == "20"
    assert facts.fmt_num(1234567) == "1.234.567"
    assert facts.fmt_num(-3) == "−3"
    assert facts.fmt_num(2 / 3) == "0,67"


def test_calc():
    assert facts.resolve("= 1 + 2 * (3 - 1)") == "5"
    assert facts.resolve("= cfg.LAMP.max_oil / cfg.LAMP.drain_per_s") == \
        facts.fmt_num(config.LAMP["max_oil"] / config.LAMP["drain_per_s"])
    assert facts.resolve("= cfg.WAVES.budgets.1.0 + 1") == str(config.WAVES["budgets"][1][0] + 1)
    assert facts.resolve("= -n.runes + 20") == facts.fmt_num(20 - len(config.RUNES))   # X15


@pytest.mark.parametrize("expr", [
    "= __import__('os').system('echo x')",
    "= open('x')",
    "= ().__class__",
    "= cfg.LAMP.max_oil.__class__",
    "= 2 ** 10",
    "= 'a' + 'b'",
    "= [1, 2]",
    "= x",
    "= 1 / 0",
    "= lambda: 1",
    "cfg.__builtins__",
    "cfg.LAMP.__class__",
    "cfg.LAMP._x",
])
def test_dangerous_or_invalid_calc(expr):
    with pytest.raises(FactError):
        facts.resolve(expr)


@pytest.mark.parametrize("expr", [
    "cfg.LAMP.nope", "cfg.NOPE", "str.NOPE.x", "n.nope", "m.nope", "git.nope", "foo.bar",
    "cfg.LAMP.max_oil | nope", "cfg.LAMP", "cfg.LAMP.max_oil | range", "cfg.WAVES.budgets.1.99",
    "str.STORY.0 | pct", "", "cfg.LAMP.max_oil |", "cfg.LAMP.max_oil | pct | s",
])
def test_unknown_is_error(expr):
    with pytest.raises(FactError):
        facts.resolve(expr)


def test_error_message_mentions_expression():
    with pytest.raises(FactError, match="max_oill"):
        facts.resolve("cfg.LAMP.max_oill")


# ── all_values ──
def test_all_values_have_how():
    vals = facts.all_values()
    for name in ("n.tests", "n.modules", "n.classes", "n.lines_code", "n.commits",
                 "m.benchmark_ms", "git.describe", "n.decisions_1", "n.decisions_2"):
        assert name in vals
    for name, v in vals.items():
        assert name.split(".")[0] in ("n", "m", "git")
        assert set(v) >= {"value", "how"}
        assert isinstance(v["how"], str) and len(v["how"]) > 5, name
        facts.format_value(v["value"])          # sniðanlegt


def test_counts_from_modules():
    vals = facts.all_values()
    from solhvorf import sprites
    from solhvorf.audio import sounds
    assert vals["n.sprites"]["value"] == len(sprites.SPRITES)
    assert vals["n.extra_sprites"]["value"] == len(sprites.EXTRA_SPRITES)
    assert vals["n.sounds"]["value"] == len(sounds.SOUND_IDS)
    assert vals["n.loops"]["value"] == len(sounds.LOOP_IDS)
    assert vals["n.particles"]["value"] == len(config.PARTICLES)
    assert vals["n.patterns"]["value"] == sum(len(b["patterns"]) for b in config.BOSSES.values())
    assert vals["n.modules"]["value"] >= len(list((ROOT / "solhvorf").glob("*.py")))
    assert vals["n.lines"]["value"] >= vals["n.lines_code"]["value"] > 0


def test_decisions_counted():
    n1, n2 = facts.decisions()
    assert n1 > 0 and n2 > 0


# ── töflur ──
def _check_table(t, n_rows):
    assert len(t["rows"]) == n_rows
    ncol = len(t["columns"])
    assert len(t["align"]) == ncol and len(t["widths"]) == ncol
    assert all(a in ("l", "r", "c") for a in t["align"])
    for r in t["rows"]:
        assert len(r) == ncol
        for i, cell in enumerate(r):
            if isinstance(cell, dict):
                assert set(cell) == {"img", "text"} and cell["img"]
            else:
                assert isinstance(cell, str)
                assert cell.strip() or (r[0] == "**Alls**"), (t["columns"][i], r)


@pytest.mark.parametrize("name,expected", [
    ("weapons", lambda: len(config.WEAPONS)),
    ("runes", lambda: len(config.RUNES)),
    ("garments", lambda: len(config.GARMENTS)),
    ("staves", lambda: len(config.STAVES["order"])),
    ("bosses", lambda: len(config.BOSSES)),
    ("events", lambda: len(config.EVENTS["order"]) + len(config.EVENTS_P21["order"])),
    ("moods", lambda: len(config.MOODS["biome_mood"])),
    ("biomes", lambda: len(config.BIOMES)),
    ("rooms", lambda: len(config.ROOM_TYPES)),
])
def test_table_rows(name, expected):
    _check_table(facts.table(name), expected())


def test_table_oil_numbers_gates_code():
    oil = facts.table("oil")
    _check_table(oil, len(oil["rows"]))
    assert 6 <= len(oil["rows"]) <= 14
    nums = facts.table("numbers", keys="runes,n.bosses,m.python")
    _check_table(nums, 3)
    assert nums["rows"][0][1] == str(len(config.RUNES))
    g = facts.table("gates")
    _check_table(g, len(facts.gates()))
    code = facts.table("code")
    _check_table(code, len(code["rows"]))
    assert code["rows"][-1][0] == "**Alls**"


def test_table_icons_option_and_errors():
    t = facts.table("runes", icons=0)
    assert len(t["columns"]) == 3 and all(isinstance(c, str) for r in t["rows"] for c in r)
    with pytest.raises(FactError):
        facts.table("nope")
    with pytest.raises(FactError):
        facts.table("runes", bogus=1)
    with pytest.raises(FactError):
        facts.table("numbers", keys="nope")


def test_runes_table_narrow_and_from_strings():
    t = facts.table("runes")
    assert len(t["columns"]) <= 4
    assert t["rows"][0][-1] == strings.RUNES[next(iter(config.RUNES))]["effect"]


def test_weapon_row_numbers_from_config():
    t = facts.table("weapons")
    w = config.WEAPONS["atgeir"]
    lmb = t["rows"][0][3]
    assert f"{w['lmb']['damage']} damage" in lmb
    assert facts.fmt_num(w["lmb"]["interval_ms"] / 1000) in lmb


# ── súlurit ──
def test_chart_tests_strictly_increasing():
    c = facts.chart("tests")
    assert c["unit"] == "próf"
    assert len(c["labels"]) == len(c["values"]) >= 2
    assert all(b > a for a, b in zip(c["values"], c["values"][1:]))
    assert c["labels"][0].startswith("M")
    with pytest.raises(FactError):
        facts.chart("nope")


# ── veruspjöld ──
def test_creature_stats_all():
    ids = list(config.ENEMIES) + list(config.BOSSES)
    assert len(ids) == len(facts.creature_ids())
    for eid in ids:
        cs = facts.creature_stats(eid)
        assert cs["name"] == strings.ENEMY_NAMES[eid]
        assert cs["kind"] in ("óvinur", "sérvera", "Boss")
        assert cs["where"] and cs["where"] != facts.MISSING, eid
        assert 3 <= len(cs["stats"]) <= 4, eid
        assert all(isinstance(k, str) and isinstance(v, str) and v for k, v in cs["stats"])
    assert facts.creature_stats("skuggabaldur")["stats"][0] == ("HP", "ódrepandi")
    assert facts.creature_stats("draugur")["stats"][0] == ("HP", str(config.ENEMIES["draugur"]["hp"]))
    assert facts.creature_stats("gryla")["kind"] == "Boss"
    with pytest.raises(FactError):
        facts.creature_stats("nope")


# ── sannleikspróf 1 ──
def test_literal_numbers():
    text = "\n".join([
        "Lampinn hefur {{cfg.LAMP.max_oil}} lýsi.",          # 1: ekkert
        "Hún tekur 3 skref.",                                # 2: 3
        "Í M1 og v2 var allt grænt.",                         # 3: leyft
        "::: figures cols=2 h=40",                            # 4: einingalína
        "scene=fight_b1 crop=0,0,640,360 | Bardagi",          # 5: myndvísun
        "@@ page kafli=\"x\"",                                 # 6
        "// athugasemd 42",                                   # 7
        "Tölur M1–M9 og p1–p6.",                              # 8: leyft
        "Árið 2026, og 5.5 og (a5b).",                         # 9
    ])
    found = facts.literal_numbers(text, {"M1", "M9", "v2", "p1", "p6", "5.5"})
    assert found == [(2, "3"), (9, "2026"), (9, "a5b")]


def test_texti_md_has_no_literals_if_present():
    p = ROOT / "tools" / "teacher_doc" / "texti.md"
    if not p.exists():
        pytest.skip("texti.md ekki til")
    text = p.read_text(encoding="utf-8")
    import re
    for line in text.splitlines():
        if line.strip().startswith("//"):
            continue
        for m in re.finditer(r"\{\{(.*?)\}\}", line):
            facts.resolve(m.group(1))
    allowed = set()
    for line in text.splitlines():
        if line.strip().startswith("literals:"):
            allowed |= set(line.split(":", 1)[1].split())
    assert facts.literal_numbers(text, allowed) == []


# ── leiðréttingarumferð: half, rarity, style ──
def test_runes_half():
    full = facts.table("runes")["rows"]
    a = facts.table("runes", half="1")
    b = facts.table("runes", half=2)
    assert len(a["rows"]) == EXPECTED["runes_half"] and len(b["rows"]) == EXPECTED["runes_half"]
    assert a["rows"] + b["rows"] == full
    assert len(a["rows"]) + len(b["rows"]) == len(config.RUNES)
    for bad in ("3", 0, "x"):
        with pytest.raises(FactError):
            facts.table("runes", half=bad)


def test_runes_rarity_and_combined():
    n = len(facts.table("runes")["columns"])
    t = facts.table("runes", rarity="0")
    assert len(t["columns"]) == n - 1 and "Rarity" not in t["columns"]
    _check_table(t, len(config.RUNES))
    t2 = facts.table("runes", half="2", rarity=0, icons="0")
    assert len(t2["columns"]) == n - 2
    _check_table(t2, EXPECTED["runes_half"])
    assert facts.table("runes", rarity=1)["columns"] == facts.table("runes")["columns"]
    with pytest.raises(FactError):
        facts.table("runes", rarity="kannski")


def test_weapons_style():
    n = len(facts.table("weapons")["columns"])
    t = facts.table("weapons", style="0")
    assert len(t["columns"]) == n - 1 and "Stíll" not in t["columns"]
    _check_table(t, len(config.WEAPONS))
    assert len(facts.table("weapons", style=0, icons=0)["columns"]) == n - 2
    with pytest.raises(FactError):
        facts.table("weapons", style="2")
    with pytest.raises(FactError):
        facts.table("garments", style=0)
