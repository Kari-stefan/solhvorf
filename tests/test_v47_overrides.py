"""V47 · Jafnvægi nýja efnisins (PLAN-V3.md, V47): yfirskriftir, uppruni slóða, reg.tune,
`tools/balance.py sweep` og efnispakkinn v47_jafnvaegi.

Prófin beita yfirskriftum í þessu ferli og skila ALLTAF gildunum (og hreinsa
SOLHVORF_OVERRIDES) á eftir sér. Ekkert hér þarf V47-bútinn í `content/__init__.py`:
`reg.tune` er prófað gegnum `overrides.tune` (sama fall og búturinn kallar á), og þar sem
búturinn er kominn er hann líka prófaður beint.
"""

import copy
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from pygame.math import Vector2

from solhvorf import config, content
from solhvorf.content.packs import v47_jafnvaegi
from solhvorf.sim import overrides as ov

ROOT = Path(__file__).resolve().parents[1]


def _balance():
    spec = importlib.util.spec_from_file_location("v47_balance", ROOT / "tools" / "balance.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    monkeypatch.delenv(ov.ENV, raising=False)
    yield
    os.environ.pop(ov.ENV, None)


@pytest.fixture
def undo():
    """Listi af undo-færslum; öllu skilað í lok prófsins."""
    stack = []
    yield stack
    for u in reversed(stack):
        ov.restore(u)


# ── Yfirskrift nær alla leið í Sim ─────────────────
SIM_SPEC = {
    "ENEMIES.afturganga.hp": 33,                 # HP veru (V29)
    "WEAPONS.rimmugygur.lmb.damage": 19,         # damage vopns (V28)
    "RUNES.elgur.add": 555,                      # tala rúnar (V23)
    "SKAMMDEGI.levels.4.mul": 0.25,              # gildi Skammdegis (V26)
}


def test_override_takes_effect_in_sim():
    from solhvorf.config import ENEMIES, RUNES, SKAMMDEGI, WEAPONS
    from solhvorf.entities.enemies import ENEMY_CLASSES
    from solhvorf.entities.enemies.base import enemy_hp
    from solhvorf.sim.harness import Sim
    before = {p: copy.deepcopy(ov.get(p)) for p in SIM_SPEC}
    assert before != SIM_SPEC
    sim = Sim(1000, "rimmugygur", "medal", audio=False, runes=("elgur",), skammdegi=4,
              overrides=SIM_SPEC, metrics=False)
    try:
        sim.setup()
        run = sim.run_state
        # vopnið les töfluna sína
        assert run.player.weapon.cfg["lmb"]["damage"] == 19
        assert WEAPONS["rimmugygur"]["lmb"]["damage"] == 19
        # ný vera fær HP úr yfirskriftinni
        enemy = ENEMY_CLASSES["afturganga"](run, Vector2(run.player.pos), biome_index=1)
        assert ENEMIES["afturganga"]["hp"] == 33
        assert enemy.max_hp == enemy_hp(dict(ENEMIES["afturganga"]), 1, False)
        assert enemy.max_hp != enemy_hp(dict(ENEMIES["afturganga"], hp=before[
            "ENEMIES.afturganga.hp"]), 1, False)
        # þvinguð rún les töluna
        assert RUNES["elgur"]["add"] == 555
        assert run.ctx.rune_manager.stat("iframes_ms", 0) == 555
        # Skammdegi 4 (Þvörusleikir: reward_chance × mul)
        assert run.skammdegi_level == 4
        assert SKAMMDEGI["levels"][4]["mul"] == 0.25
        from solhvorf.world import skammdegi
        assert skammdegi.value(4, "reward_chance", 1.0) == pytest.approx(0.25)
    finally:
        line = sim.finish()
    assert line["overrides"] == SIM_SPEC
    assert line["skammdegi"] == 4
    # finish skilar gildunum (próf í sama ferli)
    assert {p: ov.get(p) for p in SIM_SPEC} == before


def test_override_installed_before_game_modules():
    """Undirferli: SOLHVORF_OVERRIDES er beitt áður en leikurinn er fluttur inn, svo slóð úr
    v2 (LAMP) og slóð sem pakki skráði (WEAPONS.bogi) gilda í leikjaeiningunum."""
    code = (
        "import json, os\n"
        "os.environ['SDL_VIDEODRIVER'] = os.environ['SDL_AUDIODRIVER'] = 'dummy'\n"
        "from solhvorf.sim import overrides\n"
        "overrides.install({'LAMP.drain_per_s': 0.55, 'WEAPONS.bogi.lmb.damage': 21})\n"
        "from solhvorf.entities import lantern\n"
        "from solhvorf.combat import weapons\n"
        "print(json.dumps([lantern.LAMP['drain_per_s'], weapons.WEAPONS['bogi']['lmb']"
        "['damage'], os.environ.get(overrides.ENV) is not None]))\n")
    env = dict(os.environ, PYTHONPATH=str(ROOT), PYGAME_HIDE_SUPPORT_PROMPT="1")
    env.pop(ov.ENV, None)
    out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    assert json.loads(out.stdout.strip().splitlines()[-1]) == [0.55, 21, True]


# ── Villur ────────────────────────────────────────
def test_unknown_path_is_error():
    for path in ("ENEMIES.ekki_til.hp", "EKKI_TAFLA.x", "LAMP.ekki_til", "LAMP",
                 "WEAPONS.bogi.lmb.damage.of_djupt", "SKAMMDEGI.levels.99.mul"):
        with pytest.raises(KeyError) as exc:
            ov.apply({path: 1})
        assert path in str(exc.value)
    with pytest.raises(KeyError):
        ov.origin("ENEMIES.ekki_til.hp")
    with pytest.raises(ValueError):
        ov.parse_set("LAMP.drain_per_s")
    assert ov.parse_set("LAMP.drain_per_s=0.4,0.5, 0.6") == ("LAMP.drain_per_s",
                                                             [0.4, 0.5, 0.6])
    assert ov.parse_set("A.b=[1, 2],[3,4],x") == ("A.b", [[1, 2], [3, 4], "x"])


def test_wrong_type_is_error():
    drain = config.LAMP["drain_per_s"]
    hp = config.ENEMIES["afturganga"]["hp"]
    for spec in ({"LAMP.drain_per_s": "mikið"},             # float <- strengur
                 {"ENEMIES.afturganga.hp": 20.5},           # int <- float sem er ekki heil
                 {"ENEMIES.afturganga.hp": True},           # int <- bool
                 {"ENEMIES.afturganga": 3},                 # dict er aldrei skrifað yfir
                 {"BOSSES.natttroll.thresholds": [0.5]},    # tuple af annarri lengd
                 {"BOSSES.natttroll.thresholds.0": 0.5}):   # sæti í tuple
        with pytest.raises(TypeError):
            ov.apply(spec)
    # Ekkert skrifað ef eitthvað kastar (allt athugað fyrst)
    with pytest.raises(TypeError):
        ov.apply({"ENEMIES.afturganga.hp": 25, "LAMP.drain_per_s": "x"})
    assert config.ENEMIES["afturganga"]["hp"] == hp
    assert config.LAMP["drain_per_s"] == drain
    # int <- heil fleytitala, float <- int og tuple <- listi af sömu lengd eru í lagi
    u = ov.apply({"ENEMIES.afturganga.hp": 24.0, "LAMP.drain_per_s": 1,
                  "BOSSES.natttroll.thresholds": [0.5, 0.2]})
    try:
        assert config.ENEMIES["afturganga"]["hp"] == 24
        assert isinstance(config.ENEMIES["afturganga"]["hp"], int)
        assert config.LAMP["drain_per_s"] == 1.0
        assert isinstance(config.LAMP["drain_per_s"], float)
        assert config.BOSSES["natttroll"]["thresholds"] == (0.5, 0.2)
    finally:
        ov.restore(u)
    assert config.ENEMIES["afturganga"]["hp"] == hp
    assert config.LAMP["drain_per_s"] == drain


# ── Uppruni ───────────────────────────────────────
def test_origin_v2_and_v3():
    assert ov.origin("LAMP.drain_per_s") == "v2"
    assert ov.origin("WEAPONS.bogi.lmb.damage") == "v28"
    assert ov.origin("WEAPONS.atgeir.lmb.damage") == "v2"
    assert ov.origin("ENEMIES.draugur.hp") == "v2"
    assert ov.origin("ENEMIES.afturganga.hp") == "v29"
    assert ov.origin("WAVES.pools.1.afturganga") == "v29"
    assert ov.origin("WAVES.pools.1.draugur") == "v2"
    assert ov.origin("RUNES.elgur.add") == "v23"
    assert ov.origin("SKAMMDEGI.levels.4.mul") == "v26"
    assert ov.origin("BOSSES.natttroll.hp") == "v2"
    assert ov.origin("BOSSES.djakni.hp") == "v34"
    assert ov.origin("BOSSES.ormur.hp") == "v35"
    assert ov.origin("CROSSROADS." + next(iter(config.CROSSROADS))) == "v24"
    variant = next(iter(config.ELITE_VARIANTS))
    assert ov.origin("ELITE_VARIANTS.%s.hp_mult" % variant) == "v25"
    assert ov.origin("ELITE.hp_mult") == "v2"
    # Með afriti (búturinn í load_all): það sem var í config á undan pökkunum er v2, og
    # lykill sem bættist við utan efnisskrárinnar er ekki v2
    reg = SimpleNamespace(entries=[("weapon", "bogi", "v28_vopn")],
                          v2_paths=frozenset({("LAMP",), ("LAMP", "drain_per_s")}))
    assert ov.origin("LAMP.drain_per_s", reg) == "v2"
    assert ov.origin("WEAPONS.bogi.cost", reg) == "v28"
    assert ov.origin("WAVES.caps", reg) == "v3"
    # Afrit tekið núna inniheldur allt sem er til
    snap = ov.snapshot()
    assert ("LAMP", "drain_per_s") in snap and ("WEAPONS", "bogi", "lmb", "damage") in snap


def _fake_reg():
    return SimpleNamespace(entries=list(content.REGISTRY.entries), tunes=[], _pack="v47_x",
                           v2_paths=getattr(content.REGISTRY, "v2_paths", None))


def test_tune_refuses_v2_path(undo):
    reg = _fake_reg()
    drain = config.LAMP["drain_per_s"]
    for path in ("LAMP.drain_per_s", "ENEMIES.draugur.hp", "ELITE.hp_mult",
                 "BOSSES.natttroll.hp", "WEAPONS.atgeir.lmb.damage"):
        with pytest.raises(ValueError, match="S7: tala úr v2 breytist ekki eftir bot"):
            ov.tune(reg, path, ov.get(path), "mæling")
    assert config.LAMP["drain_per_s"] == drain
    assert reg.tunes == []
    with pytest.raises(ValueError):                  # ástæða vantar
        ov.tune(reg, "WEAPONS.bogi.lmb.damage", 20, "")
    old = config.WEAPONS["bogi"]["lmb"]["damage"]
    undo.append(ov.tune(reg, "WEAPONS.bogi.lmb.damage", old + 1, "sigur bogi 41 → 33"))
    assert config.WEAPONS["bogi"]["lmb"]["damage"] == old + 1
    assert reg.tunes == [("WEAPONS.bogi.lmb.damage", old, old + 1, "sigur bogi 41 → 33",
                          "v47_x")]
    with pytest.raises(TypeError):
        ov.tune(reg, "WEAPONS.bogi.lmb.damage", "x", "ástæða")
    with pytest.raises(KeyError):
        ov.tune(reg, "WEAPONS.bogi.ekki_til", 1, "ástæða")
    # Búturinn í content/__init__.py (Registry.tune) kallar á sama fall
    if hasattr(content.Registry, "tune"):
        r = content.Registry()
        r.entries = list(content.REGISTRY.entries)
        with pytest.raises(ValueError, match="S7"):
            r.tune("LAMP.drain_per_s", 0.5, "mæling")


def test_pack_register_calls_tune_for_each_line(monkeypatch):
    calls = []
    fake = SimpleNamespace(tune=lambda p, v, r: calls.append((p, v, r)))
    monkeypatch.setattr(v47_jafnvaegi, "TUNES", [("WEAPONS.bogi.cost", 410, "ástæða")])
    v47_jafnvaegi.register(fake)
    assert calls == [("WEAPONS.bogi.cost", 410, "ástæða")]
    monkeypatch.setattr(v47_jafnvaegi, "TUNES", [])
    calls.clear()
    v47_jafnvaegi.register(fake)
    assert calls == []
    # v2-slóð í TUNES fellir hleðsluna (S7)
    monkeypatch.setattr(v47_jafnvaegi, "TUNES", [("LAMP.drain_per_s", 0.5, "x")])
    reg = _fake_reg()
    reg.tune = lambda p, v, r: ov.tune(reg, p, v, r)
    with pytest.raises(ValueError, match="S7"):
        v47_jafnvaegi.register(reg)


# ── S7: tölur úr v2 eins með og án pakkans ─────────
def _tables(root):
    return {name: copy.deepcopy(getattr(root, name)) for name in dir(root)
            if name.isupper() and not name.startswith("_")
            and isinstance(getattr(root, name), dict)}


def _leaves(tables):
    out = {}

    def walk(prefix, node):
        if isinstance(node, dict) and node:
            for k, v in node.items():
                walk(prefix + (k,), v)
        else:
            out[prefix] = node
    for name, table in tables.items():
        walk((name,), table)
    return out


def test_v2_values_identical_with_and_without_v47_pack():
    """Allar töflur sem voru til í v2.2 (allt sem enginn pakki skráði) eru eins hvort sem
    v47_jafnvaegi er hlaðinn eða ekki."""
    live = _tables(config)
    # Án pakkans: það sem reg.tune skrifaði (búturinn skráir í REGISTRY.tunes) tekið til baka
    without = copy.deepcopy(live)
    root_without = SimpleNamespace(**without)
    for path, old, _new, _reason, pack in reversed(getattr(content.REGISTRY, "tunes", [])):
        if str(pack).startswith("v47"):
            parent, key, _k = ov.resolve(path, root_without)
            parent[key] = old
    # Með pakkanum: register keyrt á afrit
    root_with = SimpleNamespace(**copy.deepcopy(without))
    reg = _fake_reg()

    def tune(path, value, reason):
        if ov.origin(path, reg) == ov.V2:
            raise ValueError(ov.S7_MESSAGE)
        ov.apply({path: value}, root_with)
    reg.tune = tune
    v47_jafnvaegi.register(reg)
    a, b = _leaves(vars(root_without)), _leaves(vars(root_with))
    assert set(a) == set(b)
    v2 = [p for p in a if ov.origin(".".join(str(k) for k in p), content.REGISTRY) == ov.V2]
    assert len(v2) > 500                    # LAMP, ENEMIES, WEAPONS, BOSSES, WAVES, …
    assert {p: a[p] for p in v2} == {p: b[p] for p in v2}
    # Og lifandi config er eins og „með pakkanum“ á öllum v2-slóðum
    c = _leaves(live)
    assert {p: c[p] for p in v2} == {p: b[p] for p in v2}


# ── Sweep ─────────────────────────────────────────
def test_same_seeds_for_every_value():
    bal = _balance()
    sets = [("WEAPONS.bogi.lmb.damage", [18, 22, 26]), ("LAMP.drain_per_s", [0.4, 0.5])]
    current = {"WEAPONS.bogi.lmb.damage": 22, "LAMP.drain_per_s": 0.4}
    payload = bal.sweep_plan(sets, current, ["medal", "godur"], ["atgeir", "bogi"], 3, 7000,
                             skammdegi=2)
    groups = {}
    for kw in payload:
        key = json.dumps(kw.get("overrides") or {}, sort_keys=True)
        groups.setdefault(key, []).append((kw["seed"], kw["weapon"], kw["skill"]))
        assert kw["veteran"] is True
        assert kw["skammdegi"] == 2
    # núverandi gildi einu sinni; gildi jafnt núverandi (22, 0.4) ekki keyrt aftur
    assert set(groups) == {"{}", '{"WEAPONS.bogi.lmb.damage": 18}',
                           '{"WEAPONS.bogi.lmb.damage": 26}', '{"LAMP.drain_per_s": 0.5}'}
    base = groups["{}"]
    assert len(base) == 3 * 2 * 2 and len(set(base)) == len(base)
    for seq in groups.values():
        assert seq == base
    assert {s for s, _w, _k in base} == {7000, 7001, 7002}


def _line(seed, weapon, skill, win, overrides=None, silver=100):
    return {"seed": seed, "weapon": weapon, "skill": skill, "result": "victory" if win
            else "death", "biome_start": 1, "time_s": 900.0, "veteran": True,
            "overrides": overrides or {}, "invariants": 0, "watchdog": 0, "debug_calls": 0,
            "metrics": {"floors": {"1": {"oil_stairs": 50}}, "oil": {"zero_n": 0},
                        "bosses": {}, "fights": [], "silver_end": silver,
                        "hp": {"total": 3}, "death": {"source": "draugur"},
                        "time_s": 900.0}}


def test_sweep_analyse_and_propose():
    bal = _balance()
    path = "WEAPONS.bogi.lmb.damage"
    sets = [(path, [20, 30])]
    current = {path: 22}
    lines = []
    # 40 seeds, medal og godur: núverandi 0% / 30% sigra (utan markgilda 8–15 og 35–50),
    # gildi 30: 10% / 40% (inn hjá báðum, munur marktækur), gildi 20: óbreytt
    for seed in range(40):
        for skill, base_win, up_win in (("medal", False, seed < 4), ("godur", seed < 12,
                                                                     seed < 16)):
            lines.append(_line(seed, "bogi", skill, base_win))
            lines.append(_line(seed, "bogi", skill, up_win, {path: 30}))
            lines.append(_line(seed, "bogi", skill, base_win, {path: 20}))
    origins = {path: "v28"}
    an = bal.sweep_analyse(lines, sets, current, origins)
    entry = an[path]
    assert [c["label"] for c in entry["values"]] == [bal.CURRENT, 20, 30]
    cells = entry["values"][2]["skills"]["medal"]["win_pct"]
    assert cells["v"] == pytest.approx(10.0) and cells["in"] is True
    assert cells["d"] == pytest.approx(10.0) and cells["lo"] > 0
    value, text = bal.propose(entry)
    assert value == 30 and "win_pct/medal" in text
    # Of fá run: sami munur á 5 seeds útilokar ekki núll
    few = [ln for ln in lines if ln["seed"] < 5]
    few_entry = bal.sweep_analyse(few, sets, current, origins)[path]
    assert bal.propose(few_entry)[0] is None
    # Eitt færnistig: F6 krefst tveggja
    medal = [ln for ln in lines if ln["skill"] == "medal"]
    v, t = bal.propose(bal.sweep_analyse(medal, sets, current, origins)[path])
    assert v is None and t.startswith(bal.UNCHANGED)
    # v2-slóð: aðeins mæling (S7), aldrei tillaga
    entry_v2 = dict(entry, origin="v2")
    assert bal.propose(entry_v2) == (None, bal.S7_LABEL)
    # Taflan og tillöguskráin
    md = bal.sweep_md(an, "Sweep", len(lines))
    assert path in md and "Δ +10,0" in md
    out = ROOT / "build" / "v47" / ("test_tillogur_%d.md" % os.getpid())
    try:
        bal.write_proposals(an, out, source="próf")
        bal.write_proposals(an, out, source="próf")          # sami kafli skrifaður yfir
        text = out.read_text(encoding="utf-8")
        assert text.count("## `%s`" % path) == 1
        assert "lína í TUNES" in text
    finally:
        if out.exists():
            out.unlink()


def test_env_overrides_begin_and_end_load(monkeypatch, undo):
    """begin_load (fremst í load_all) beitir v2-slóðum og afritar; end_load (aftast) beitir
    hinum og óþekkt slóð er KeyError."""
    drain = config.LAMP["drain_per_s"]
    monkeypatch.setenv(ov.ENV, json.dumps({"LAMP.drain_per_s": 0.61, "EKKI.til": 1}))
    reg = SimpleNamespace(entries=[])
    ov.begin_load(reg)
    undo.append([(config.LAMP, "drain_per_s", drain)])
    assert config.LAMP["drain_per_s"] == 0.61
    assert ("LAMP", "drain_per_s") in reg.v2_paths
    with pytest.raises(KeyError, match="EKKI.til"):
        ov.end_load(reg)
    # án breytunnar: ekkert gert nema afritið; markahlutur prófa (real=False): ekkert
    monkeypatch.delenv(ov.ENV)
    reg2 = SimpleNamespace(entries=[])
    ov.begin_load(reg2, real=False)
    assert not hasattr(reg2, "v2_paths")
    ov.begin_load(reg2)
    ov.end_load(reg2)
    assert config.LAMP["drain_per_s"] == 0.61


def test_sweep_cli_and_plan_defaults():
    """`sweep` í skipanalínunni (sjálfgefið --jobs 2: DEFAULT_JOBS), og `plan` án nýju
    rofanna skilar sömu kwargs og áður (V27)."""
    bal = _balance()
    args = bal._parser().parse_args([
        "sweep", "--set", "LAMP.drain_per_s=0.4,0.5,0.6", "--set", "WEAPONS.bogi.cost=380,420",
        "--skill", "medal", "--weapons", "atgeir", "--seeds", "12", "--skammdegi", "3",
        "--boss", "djakni", "--out", "build/balance/v3/sweep_prufa.jsonl"])
    assert args.cmd == "sweep" and args.jobs is None and bal._jobs(args.jobs) == 2
    assert args.set == ["LAMP.drain_per_s=0.4,0.5,0.6", "WEAPONS.bogi.cost=380,420"]
    assert (args.seeds, args.seed_base, args.skammdegi, args.boss) == (12, 7000, 3, "djakni")
    assert args.min_skills == 2 and not args.propose
    run = bal._parser().parse_args(["run", "--skammdegi", "6", "--out", "x.jsonl"])
    assert run.skammdegi == 6
    kw = bal.plan(["medal"], ["atgeir"], 1, 5000)[0]
    assert set(kw) == {"seed", "weapon", "skill", "garments", "runes", "gating", "veteran",
                       "max_minutes", "audio"}
    kw = bal.plan(["medal"], ["atgeir"], 1, 5000, skammdegi=6, overrides={"A.b": 1},
                  boss="ormur", boss_floor=2)[0]
    assert (kw["skammdegi"], kw["overrides"], kw["boss"], kw["boss_floor"]) == (
        6, {"A.b": 1}, "ormur", 2)
    # run_one tekur nýju kwargs (play.run_job sendir þau áfram)
    import inspect
    from solhvorf.sim.harness import Sim, run_one
    params = list(inspect.signature(run_one).parameters)
    assert params[-3:] == ["overrides", "skammdegi", "boss_floor"]
    assert list(inspect.signature(Sim.__init__).parameters)[-3:] == [
        "overrides", "skammdegi", "boss_floor"]


# ── reg.tune án solhvorf.sim (leiðrétting bylgju 10) ─
def _tune_subprocess(tunes):
    """Undirferli: TUNES í v47_jafnvaegi fær `tunes` ÁÐUR en efnisskráin hleðst, svo
    content.ensure_loaded() og innflutningur leiksins eins og í
    test_v17_bot.py::test_game_never_imports_sim. Skrifar ekkert á disk."""
    code = (
        "import json, os, sys\n"
        "os.environ['SDL_VIDEODRIVER'] = 'dummy'\n"
        "os.environ['SDL_AUDIODRIVER'] = 'dummy'\n"
        "sys.path.insert(0, os.getcwd())\n"
        "from solhvorf.content.packs import v47_jafnvaegi\n"
        "v47_jafnvaegi.TUNES[:] = [tuple(t) for t in json.loads(sys.argv[1])]\n"
        "from solhvorf import config, content\n"
        "try:\n"
        "    content.ensure_loaded()\n"
        "    err = None\n"
        "except Exception as exc:\n"
        "    err = [type(exc).__name__, str(exc)]\n"
        "if err is None:\n"
        "    import main, solhvorf.game, solhvorf.scenes\n"
        "path = v47_jafnvaegi.TUNES[0][0].split('.')\n"
        "node = getattr(config, path[0])\n"
        "for k in path[1:]:\n"
        "    node = node[k]\n"
        "print(json.dumps([node, len(content.REGISTRY.tunes), err,\n"
        "                  any(m.startswith('solhvorf.sim') for m in sys.modules)]))\n")
    env = dict(os.environ, PYGAME_HIDE_SUPPORT_PROMPT="1")
    env.pop(ov.ENV, None)
    out = subprocess.run([sys.executable, "-c", code, json.dumps(tunes)], cwd=str(ROOT),
                         env=env, capture_output=True, text=True, encoding="utf-8",
                         timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_tune_does_not_import_sim():
    assert ov.origin("ENEMIES.hverafugl.hp") != ov.V2
    assert isinstance(config.ENEMIES["hverafugl"]["hp"], int)
    value, n_tunes, err, sim_loaded = _tune_subprocess([("ENEMIES.hverafugl.hp", 17,
                                                         "próf")])
    assert err is None
    assert value == 17
    assert n_tunes == 1
    assert sim_loaded is False


def test_tune_v2_path_still_refused():
    drain = config.LAMP["drain_per_s"]
    value, n_tunes, err, sim_loaded = _tune_subprocess([("LAMP.drain_per_s", 0.5, "próf")])
    assert err is not None and err[0] == "ValueError"
    assert err[1].startswith("S7")
    assert err[1] == ov.S7_MESSAGE
    assert value == drain and n_tunes == 0
    assert sim_loaded is False


def test_tuning_module_is_light():
    import ast
    src = ROOT / "solhvorf" / "content" / "tuning.py"
    tree = ast.parse(src.read_text(encoding="utf-8"))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = "." * node.level + (node.module or "")
            names += [base] + [f"{base}:{a.name}" for a in node.names]
    assert names, "tuning.py flytur þó inn config"
    for name in names:
        assert "pygame" not in name, name
        assert "sim" not in name.split(":")[0].split("."), name
        assert not name.startswith(("solhvorf.sim", "..sim")), name
    # Í undirferli: innflutningur tuning.py dregur hvorki pygame né solhvorf.sim með sér
    code = ("import sys\nimport solhvorf.content.tuning as t\n"
            "print('PG', 'pygame' in sys.modules, 'SIM', "
            "any(m.startswith('solhvorf.sim') for m in sys.modules))\n")
    env = dict(os.environ, PYGAME_HIDE_SUPPORT_PROMPT="1")
    env.pop(ov.ENV, None)
    out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert out.returncode == 0, out.stderr[-2000:]
    assert "SIM False" in out.stdout
    # Opinberu nöfnin í overrides eru sömu föllin (eitt eintak)
    from solhvorf.content import tuning
    for name in ("apply", "restore", "origin", "tune", "coerce", "resolve", "split_path",
                 "snapshot", "get", "exists"):
        assert getattr(ov, name) is getattr(tuning, name), name
