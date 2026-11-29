"""V27 · Mælingar og markgildi jafnvægis (PLAN-V3.md, V27 og kafli 8).

`solhvorf/core/metrics.py` (RunMetrics, ReactionMeter), mælingar í JSON-línu heiðarlega
botsins (`solhvorf/sim/harness.py`: runes, gating, metrics, save) og `tools/balance.py`
(report, campaign). Tölum leiksins er ekki breytt: prófin festa aðeins mælinguna.
"""

import copy
import importlib.util
import math
import random
from pathlib import Path
from types import SimpleNamespace

import pytest
from pygame.math import Vector2

from solhvorf.config import FIXED_DT, RUNES, WEAPONS
from solhvorf.core.events import EventBus
from solhvorf.core.metrics import ReactionMeter, RunMetrics
from solhvorf.meta.progression import MetaProgression
from solhvorf.meta.save import default_save
from solhvorf.sim.harness import Sim, all_bought, buy_cheapest, shop_options

ROOT = Path(__file__).resolve().parents[1]
STEPS_PER_S = int(round(1 / FIXED_DT))


def _balance():
    spec = importlib.util.spec_from_file_location("v27_balance", ROOT / "tools" / "balance.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ── Gervirun fyrir atburðarás á EventBus ──────────
class _Room(SimpleNamespace):
    pass


class _Floor:
    def __init__(self, run):
        self.run = run

    def room_at(self, pos):
        return self.run.room

    def tile_at(self, pos):
        return (int(pos.x // 16), int(pos.y // 16))


def _fake_run():
    run = SimpleNamespace()
    run.ctx = SimpleNamespace(time_s=0.0, biome_index=1, silver=0)
    run.player = SimpleNamespace(pos=Vector2(100, 100), dead=False,
                                 lantern=SimpleNamespace(oil=100.0))
    run.room = None
    run.floor = _Floor(run)
    run.boss = None
    run.addons = SimpleNamespace(addons=[])
    return run


# ── Sama seed, vopn og færnistig: sama lína ───────
def test_same_seed_weapon_skill_same_line():
    lines = []
    for _ in range(2):
        line = Sim(1000, "sax", "medal", max_minutes=1.5).run()
        line.pop("wall_s")
        lines.append(line)
    a, b = lines
    assert a == b
    m = a["metrics"]
    assert m["mformat"] == 1 and m["weapon"] == "sax" and m["seed"] == 1000
    assert m["oil"]["samples"] and m["floors"]["1"]["oil_in"] is not None
    assert "reaction_ms" in m and a["gating"] is False and a["runes"] == []


# ── Tilbúin atburðarás ────────────────────────────
def test_metrics_from_scripted_events():
    bus = EventBus()
    run = _fake_run()
    m = RunMetrics(bus).bind(run)

    def at(t, event, **data):
        run.ctx.time_s = float(t)
        bus.emit(event, **data)
        bus.flush()

    at(0, "run_started", weapon="atgeir", seed=5)
    at(0, "floor_entered", biome="hraun")
    run.room = _Room(index=3, type="combat")
    at(2, "room_entered", room_type="combat", index=3)
    at(10, "doors_locked", index=3)
    at(15, "player_hit", amount=1, source_id="draugur")
    at(16, "damage_dealt", amount=12, crit=False, source=None, target=SimpleNamespace(
        enemy_id="draugur"), melee=True)
    at(16, "damage_dealt", amount=5, crit=False, source=None, target=run.player, melee=True)
    at(20, "dash_used")
    at(21, "flare_used")
    at(22, "brazier_changed", pos=Vector2(0, 0), lit=True)
    at(23, "barrel_opened", pos=Vector2(0, 0))
    at(34, "room_cleared", index=3, seals=1)
    run.player.lantern.oil = 0.0
    at(40, "oil_empty")
    at(45, "oil_changed", oil=10.0, delta=10.0, reason="barrel")
    at(50, "oil_empty")
    at(52, "oil_changed", oil=5.0, delta=5.0, reason="barrel")
    at(55, "rune_taken", rune_id="fe")
    at(56, "purchase", kind="flask", id="flask", cost=20)
    run.player.lantern.oil = 33.0
    run.ctx.biome_index = 2
    run.room = None
    at(60, "floor_entered", biome="is")
    run.room = _Room(index=0, type="boss")
    run.boss = SimpleNamespace(boss_id="jolakottur", pattern="pounce", last_pattern=None,
                               fsm=SimpleNamespace(state="intro"))
    at(100, "boss_started", boss_id="jolakottur")
    m.watch(None, run)
    run.boss.fsm.state = "idle"
    run.ctx.time_s = 103.6
    m.watch(None, run)
    at(105, "boss_phase", boss_id="jolakottur", phase=2)
    at(118, "shadow_appeared")
    at(120, "player_hit", amount=2, source_id="jolakottur")
    run.boss.pattern = "swipe"          # dauðaorsökin er mynstrið á stund höggsins
    at(120, "player_died", source_id="jolakottur")
    at(121, "run_ended", result="death", time_s=121.0, silver=7, biome=2)
    d = m.to_dict()

    assert d["fights"] == [{"b": 1, "i": 3, "type": "combat", "t": 24.0, "hp": 1,
                            "done": True}]
    assert d["hp"]["total"] == 3
    assert d["hp"]["source"] == {"draugur": 1, "jolakottur": 2}
    assert d["hp"]["floor_source"] == {"1": {"draugur": 1}, "2": {"jolakottur": 2}}
    assert d["hp"]["room"] == {"1:3": 1, "2:0": 2}
    assert d["death"] == {"b": 2, "room": 0, "room_type": "boss", "source": "jolakottur",
                          "pattern": "pounce", "t": 120.0}
    assert d["oil"]["zero_n"] == 2 and d["oil"]["zero_s"] == pytest.approx(7.0)
    assert d["oil"]["stairs"] == [33.0]
    assert d["floors"]["1"] == {"t": 60.0, "oil_in": 100.0, "oil_stairs": 33.0}
    assert d["floors"]["2"]["t"] == pytest.approx(61.0) and d["floors"]["2"]["oil_stairs"] is None
    boss = d["bosses"]["jolakottur"]
    assert boss["phase"] == 2 and boss["defeated"] is False and boss["hp"] == 2
    assert boss["t"] == pytest.approx(21.0) and boss["fight_s"] == pytest.approx(17.4)
    assert boss["intro_s"] == pytest.approx(3.6)
    assert d["dmg"] == {"draugur": 12}
    assert d["use"] == {"dash": 1, "flare": 1, "brazier": 1, "brazier_out": 0, "barrel": 1}
    assert d["oil"]["shadow"] == 1
    assert d["runes"]["taken"] == ["fe"] and d["purchases"] == [["flask", "flask", 20]]
    assert d["result"] == "death" and d["silver_end"] == 7 and d["biome_reached"] == 2
    assert d["time_s"] == pytest.approx(121.0)
    assert d["seen"]["boss"] == ["jolakottur"] and d["seen"]["rune"] == ["fe"]
    # Eftir run_ended: ekkert breytist
    at(130, "player_hit", amount=5, source_id="draugur")
    assert m.to_dict()["hp"]["total"] == 3
    # Nýtt run núllstillir
    at(0, "run_started", weapon="sax", seed=6)
    assert m.to_dict()["hp"]["total"] == 0 and m.to_dict()["weapon"] == "sax"
    m.close()
    assert bus.listener_count() == 0


def test_death_cause_without_boss_has_no_pattern():
    bus = EventBus()
    run = _fake_run()
    m = RunMetrics(bus).bind(run)
    for ev, data in (("run_started", {"weapon": "atgeir", "seed": 1}),
                     ("floor_entered", {"biome": "hraun"}),
                     ("player_hit", {"amount": 1, "source_id": "skoffin"}),
                     ("player_died", {"source_id": "skoffin"})):
        bus.emit(ev, **data)
    bus.flush()
    death = m.to_dict()["death"]
    assert death["source"] == "skoffin" and death["pattern"] is None
    assert death["room"] == -1


# ── Lýsið: eitt sýni á sekúndu ────────────────────
def test_oil_sampled_once_per_second():
    for every in (1, STEPS_PER_S):
        bus = EventBus()
        run = _fake_run()
        m = RunMetrics(bus).bind(run)
        bus.emit("run_started", weapon="atgeir", seed=1)
        bus.emit("floor_entered", biome="hraun")
        bus.flush()
        for step in range(1, 10 * STEPS_PER_S + 1):
            run.ctx.time_s += FIXED_DT
            run.player.lantern.oil = 100.0 - 0.5 * run.ctx.time_s
            if step % every == 0:
                m.sample(run)
        samples = m.to_dict()["oil"]["samples"]
        assert len(samples) == 10, (every, samples)
        assert samples[-1] == round(100.0 - 0.5 * 10.0)
        # Tíminn stendur (yfirlag): engin ný sýni
        for _ in range(3 * STEPS_PER_S):
            m.sample(run)
        assert len(m.to_dict()["oil"]["samples"]) == 10
    # Raunverulegt run: sýni á hverja sekúndu leiktímans
    sim = Sim(1000, "atgeir", "medal", max_minutes=1.0).setup()
    for _ in range(20 * STEPS_PER_S):
        if not sim.step():
            break
    t = sim.run_state.ctx.time_s
    samples = sim.metrics.oil_samples
    assert abs(len(samples) - math.floor(t)) <= 1, (len(samples), t)
    assert samples[-1] == round(sim.run_state.player.lantern.oil) or \
        abs(samples[-1] - sim.run_state.player.lantern.oil) <= 1.0
    sim.finish()


# ── Viðbragðstími ─────────────────────────────────
def test_reaction_meter_measures_warning_to_input():
    run = _fake_run()
    run.visible = {(6, 6), (7, 6)}
    run.enemies = []
    attack = SimpleNamespace(phase="telegraph", damage=1, pos=Vector2(110, 100))
    run.collision = SimpleNamespace(attacks=[])
    inp = SimpleNamespace(_down=set(), _pressed=set(), _released=set())
    meter = ReactionMeter()
    meter.update(run, inp, FIXED_DT)
    run.collision.attacks = [attack]
    meter.update(run, inp, FIXED_DT)            # viðvörunin birtist
    for _ in range(14):
        meter.update(run, inp, FIXED_DT)
    inp._down = {("k", 97)}
    meter.update(run, inp, FIXED_DT)            # fyrsta breyting á inntaki
    assert meter.samples == [pytest.approx(15 * FIXED_DT * 1000.0)]
    # Of langt frá eða ósýnileg: ekki talin
    far = SimpleNamespace(phase="telegraph", damage=1, pos=Vector2(400, 100))
    hidden = SimpleNamespace(phase="telegraph", damage=1, pos=Vector2(100, 140))
    run.collision.attacks = [attack, far, hidden]
    for _ in range(5):
        meter.update(run, inp, FIXED_DT)
    inp._down = set()
    meter.update(run, inp, FIXED_DT)
    assert len(meter.samples) == 1
    assert meter.median() == pytest.approx(round(15 * FIXED_DT * 1000.0, 1))


# ── Skýrslan merkir gildi utan marka ──────────────
def _line(skill, weapon, seed, result, oil_stairs=50.0, zero_n=0, fights=(), natt=True,
          death=None):
    return {"seed": seed, "weapon": weapon, "skill": skill, "garments": "none",
            "result": result, "biome_start": 1, "biome_reached": 2, "time_s": 900.0,
            "invariants": 0, "watchdog": 0, "debug_calls": 0, "veteran": False,
            "gating": False, "runes": [],
            "bosses": {"natttroll": {"defeated": natt}},
            "metrics": {"mformat": 1, "time_s": 900.0, "death": death,
                        "floors": {"1": {"t": 300.0, "oil_in": 100.0,
                                         "oil_stairs": oil_stairs}},
                        "fights": list(fights),
                        "bosses": {"natttroll": {"b": 1, "t": 90.0, "fight_s": 86.8,
                                                 "defeated": natt, "phase": 3, "hp": 0}},
                        "hp": {"total": 1, "source": {"draugur": 1},
                               "floor_source": {"1": {"draugur": 1}}, "room": {}},
                        "oil": {"samples": [], "zero_s": 0.0, "zero_n": zero_n, "shadow": 0,
                                "stairs": [oil_stairs]},
                        "use": {"dash": 3, "flare": 1, "brazier": 0, "barrel": 2},
                        "seen": {}, "reaction_ms": 250.0}}


def test_report_flags_out_of_range():
    bal = _balance()
    lines = []
    # medal: 1 sigur af 4 = 25 % (markgildi 8–15: utan); lýsi við stigann 60 (✓)
    for i in range(4):
        lines.append(_line("medal", "atgeir", i, "victory" if i == 0 else "death",
                           oil_stairs=60.0, fights=[{"b": 1, "i": 1, "type": "combat",
                                                     "t": 26.0, "hp": 1, "done": True}],
                           death=None if i == 0 else {"b": 1, "source": "draugur",
                                                      "pattern": None}))
    # godur: 2 af 5 = 40 % (35–50: ✓); lýsi við stigann 20 (55–85: utan)
    for i in range(5):
        lines.append(_line("godur", "atgeir", i, "victory" if i < 2 else "death",
                           oil_stairs=20.0))
    text, flags = bal.report(lines, title="próf")
    assert bal.OUT_MARK in text and bal.OK_MARK in text
    joined = "\n".join(flags.items)
    assert "sigur atgeir/medal: 25,0" in joined
    assert "sigur atgeir/godur" not in joined
    assert "Lýsi við stigann á 1. hæð (miðgildi) · atgeir/godur: 20,0" in joined
    assert "Lýsi við stigann á 1. hæð (miðgildi) · atgeir/medal" not in joined
    # Bardagaherbergi 26 s á 1. hæð er innan 21–31 (medal); líf 1,0 er utan 0,4–0,6
    assert "Bardagaherbergi, 1. hæð (s, hreinsuð) · atgeir/medal" not in joined
    assert "Líf töpuð í bardagaherbergi, 1. hæð (meðal) · atgeir/medal: 1,0" in joined
    # Staðalskekkja: √(p(1−p)/n)
    assert bal.win_se(25.0, 4) == pytest.approx(100 * math.sqrt(0.25 * 0.75 / 4))
    assert bal.win_se(50.0, 100) == pytest.approx(5.0)
    # Markgildi: < 10 og ≥ 95
    assert bal.in_target(9.9, bal.target_for("oil_zero_pct", "godur")) is True
    assert bal.in_target(10.0, bal.target_for("oil_zero_pct", "godur")) is False
    assert bal.fmt_target(bal.target_for("oil_zero_pct", "godur")) == "< 10"
    assert bal.fmt_target(bal.target_for("natttroll_pct", "godur")) == "≥ 95"
    # Hver mælikvarði fær gildi eða „–“ á hverjum reit
    for key, name, _nd, _t in bal.METRIC_ROWS:
        assert "### " + name in text


# ── Þvinguð rún frá upphafi ───────────────────────
def test_forced_rune_owned_from_start():
    forced = ("thurs", "fe")
    assert all(r in RUNES for r in forced)
    sim = Sim(1000, "atgeir", "medal", runes=forced, max_minutes=0.5).setup()
    mgr = sim.run_state.ctx.rune_manager
    assert sim.steps == 0
    assert all(mgr.has(r) for r in forced)
    assert sim.metrics.runes_forced == list(forced)
    assert sim.metrics.runes_taken[:2] == list(forced)
    # Tilboð rúnasteins býður ekki rún sem Sunna á
    offers = [mgr.offer(3, random.Random(i)) for i in range(50)]
    assert not any(r in o for o in offers for r in forced)
    line = sim.run()
    assert line["runes"] == list(forced)
    assert line["metrics"]["runes"]["forced"] == list(forced)
    plain = Sim(1000, "atgeir", "medal", max_minutes=0.5).setup()
    assert not any(plain.run_state.ctx.rune_manager.has(r) for r in forced)
    plain.finish()


# ── Hlið á (--fresh): læst efni birtist ekki ──────
def test_fresh_hides_locked_content():
    sim = Sim(1000, "atgeir", "godur", gating=True, max_minutes=6).setup()
    game = sim.game
    assert game.gating is True
    gate = game.unlocks.gate
    locked_runes = [r for r in RUNES if not gate.is_open("rune", r)]
    locked_enemies = [e for e in ("utburdur", "thorgeirsboli") if not gate.is_open("enemy", e)]
    assert locked_runes and locked_enemies
    mgr = sim.run_state.ctx.rune_manager
    offers = [mgr.offer(3, random.Random(i)) for i in range(200)]
    assert not any(r in o for o in offers for r in locked_runes)
    spawned = []
    game.events.subscribe("enemy_spawned", lambda enemy_id=None, **_: spawned.append(enemy_id))
    line = sim.run()
    assert line["gating"] is True
    m = line["metrics"]
    seen_runes = set(m["seen"]["rune"]) | {r for o in m["runes"]["offered"] for r in o}
    assert seen_runes, "engin rún sást á 6 mínútum"
    assert not seen_runes & set(locked_runes)
    assert spawned and not set(spawned) & set(locked_enemies)
    assert not set(m["seen"]["enemy"]) & set(locked_enemies)
    # Án hliða (headless sjálfgefið) eru læstu rúnirnar í tilboðum
    open_sim = Sim(1000, "atgeir", "godur").setup()
    assert open_sim.game.gating is False
    mgr = open_sim.run_state.ctx.rune_manager
    offers = [mgr.offer(3, random.Random(i)) for i in range(200)]
    assert any(r in o for o in offers for r in locked_runes)
    open_sim.finish()


# ── Herferð: ódýrast fyrst og fjöldi runa ─────────
def _rich_meta(silver):
    data = default_save()
    data["meta"]["silver"] = int(silver)
    for wid, cfg in WEAPONS.items():
        if cfg.get("requires"):
            data["meta"]["bosses_defeated"][cfg["requires"]] = 1
    return MetaProgression(data)


def test_campaign_buys_cheapest_first_and_counts_runs():
    meta = _rich_meta(900)
    expected = []
    probe = MetaProgression(copy.deepcopy(meta.data))
    while True:
        opts = shop_options(probe)
        if not opts:
            break
        cost, _o, kind, ident = opts[0]
        assert all(cost <= c for c, *_ in opts)
        (probe.buy_garment if kind == "garment" else probe.buy_weapon)(ident)
        expected.append([kind, ident, cost])
    bought = buy_cheapest(meta)
    assert bought == expected and bought
    assert meta.silver == probe.silver and not shop_options(meta)
    assert sum(c for *_x, c in bought) == 900 - meta.silver
    weapons_bought = [i for k, i, _c in bought if k == "weapon"]
    if weapons_bought:
        assert meta.selected_weapon == weapons_bought[-1]
    # Herferð með gervirunum: hvert run leggur inn 300 silfur
    bal = _balance()
    per_run = 300
    seen_weapons = []

    def runner(kwargs):
        save = copy.deepcopy(kwargs["save"])
        seen_weapons.append(kwargs["weapon"])
        m = MetaProgression(save)
        for cfg in WEAPONS.values():
            if cfg.get("requires"):
                save["meta"]["bosses_defeated"][cfg["requires"]] = 1
        m.deposit(per_run)
        line = {"result": "death", "seed": kwargs["seed"], "weapon": kwargs["weapon"],
                "invariants": 0, "watchdog": 0, "debug_calls": 0,
                "metrics": {"seen": {}, "silver_end": per_run}}
        line["bought"] = buy_cheapest(m)
        return line, save

    start = default_save()
    owned = sum(WEAPONS[w]["cost"] for w in start["meta"]["weapons_unlocked"] if w in WEAPONS)
    need = MetaProgression.total_cost() - owned
    recs = bal.run_campaign("medal", 20, 100, runner=runner)
    want = math.ceil(need / per_run)
    at = next(r["k"] for r in recs if r["all_bought"])
    assert at == want
    assert all(not r["all_bought"] for r in recs if r["k"] < want)
    assert all(r["all_bought"] for r in recs if r["k"] >= want)
    assert all_bought(MetaProgression(copy.deepcopy(start))) is False
    summary = bal.campaign_summary(recs)
    assert summary["campaigns"][0]["buy_all_at"] == want
    # Vopnið í næsta runi er síðasta keypta vopnið
    for rec, nxt in zip(recs, seen_weapons[1:]):
        weapons = [i for k, i, _c in rec["bought"] if k == "weapon"]
        if weapons:
            assert nxt == weapons[-1]
    assert seen_weapons[0] == "atgeir"


# ── Herferð: ný atriði á run ──────────────────────
def test_campaign_counts_new_things_per_run():
    bal = _balance()
    seen = set()
    l1 = {"metrics": {"seen": {"enemy": ["draugur", "tilberi"], "rune": ["fe"]}}}
    l2 = {"metrics": {"seen": {"enemy": ["draugur"], "rune": ["fe", "ur"], "event": ["x"]}}}
    l3 = {"metrics": {"seen": {"enemy": ["tilberi"], "rune": ["ur"]}}}
    n1 = bal.new_things(l1, seen, set(), {"enemy:utburdur", "rune:madur"})
    assert n1["enemy"] == 2 and n1["rune"] == 1 and n1["unlock"] == 2
    n2 = bal.new_things(l2, seen, {"a"}, {"a"})
    assert n2["enemy"] == 0 and n2["rune"] == 1 and n2["event"] == 1 and n2["unlock"] == 0
    n3 = bal.new_things(l3, seen, {"a"}, {"a"})
    assert sum(n3.values()) == 0
    # Í herferð: run 3 sýnir ekkert nýtt
    script = [(l1, ["enemy:utburdur"]), (l2, ["enemy:utburdur"]), (l3, ["enemy:utburdur"]),
              ({"metrics": {"seen": {"boss": ["natttroll"]}}}, ["enemy:utburdur", "rune:madur"])]
    calls = []

    def runner(kwargs):
        line, unlocks = script[len(calls)]
        calls.append(kwargs)
        save = copy.deepcopy(kwargs["save"])
        save["meta"]["unlocks"] = list(unlocks)
        line = dict(line, result="death", invariants=0, watchdog=0, debug_calls=0)
        return line, save

    recs = bal.run_campaign("godur", 4, 50, fresh=True, runner=runner)
    assert [r["new_total"] for r in recs] == [4, 2, 0, 2]
    assert recs[0]["new"]["unlock"] == 1 and recs[3]["new"]["unlock"] == 1
    assert recs[3]["new"]["boss"] == 1
    assert all(c["gating"] is True for c in calls)
    assert recs[0]["unlocks_total"] == len(bal.unlock_keys_all()) and recs[0]["unlocks"] == 1
    summary = bal.campaign_summary(recs, check_run=3)
    assert summary["campaigns"][0]["zero_new_runs"] == [3]
    assert summary["no_new_at_check_pct"] == pytest.approx(100.0)
    summary = bal.campaign_summary(recs, check_run=2)
    assert summary["no_new_at_check_pct"] == pytest.approx(0.0)
    md, flags = bal.campaign_md(bal.campaign_summary(recs, check_run=3))
    assert any("líkur á engu nýju í 3. runi" in i for i in flags.items)
    # Langtímamarkmið (Skammdegi, Sagnakver) teljast ekki með í „allt opnað“
    keys = bal.unlock_keys_all()
    from solhvorf.meta.unlocks import unlock_table
    for (kind, ident), aid in unlock_table().items():
        key = "%s:%s" % (kind, ident)
        assert (key in keys) == (aid not in bal.LONG_TERM_ACHIEVEMENTS
                                 and not str(aid).startswith(bal.LONG_TERM_PREFIXES))
    assert bal.all_unlocked({"meta": {"unlocks": list(keys)}}, keys) is True
    assert bal.all_unlocked({"meta": {"unlocks": list(keys)[1:]}}, keys) is (len(keys) == 0)
