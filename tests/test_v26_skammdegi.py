"""test_v26_skammdegi.py (v3 · V26): Skammdegi, öll þrettán stigin.

Föstu prófin (budget, pool 2. og 3. hæðar, HP Bossa, verð, „mest 14 á lífi“, 11 lyklar
run-sögu) gilda á stigi 0, þar sem Skammdegi breytir engu (`test_level_0_is_identity`).
Þau gilda EKKI á stigi ≥ 1: þar breyta reglurnar tölunum, og prófin hér festa breytinguna
á ALVÖRU hæð (headless Game, vistun í minni, hjálparföll senanna). Stillanlegar tölur eru
lesnar úr `config.SKAMMDEGI["levels"]` (ekki bókstafir), svo stilling V47 breytir engu prófi.
"""

import math
import random
from types import SimpleNamespace

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import config, content, hub_features, strings
from solhvorf.addons import skammdegi as KS
from solhvorf.config import BOSSES, ELITE, FIXED_DT, LAMP, MERCHANT, PLAYER, TILE, WAVES
from solhvorf.content.packs import v26_skammdegi as pack
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import (add_enemy, begin_fight, boss_hall, new_run, place, protect,
                                  room_of, step, tap, veteran)
from solhvorf.world import skammdegi as SK

SEED = 1
REWARD_ROOMS = 2000
REWARD_TOL = 0.02


# ── Hjálp ─────────────────────────────────────────
def L(n):
    """Regla stigs n úr config.SKAMMDEGI."""
    return config.SKAMMDEGI["levels"][n]


def set_level(game, n, open_=None, best=None):
    game.save_data["meta"]["skammdegi"] = {
        "open": n if open_ is None else open_, "selected": n, "best": dict(best or {})}


def run_at(level, biome=1, weapon="atgeir", seed=SEED):
    game = _new_game()
    veteran(game)
    set_level(game, level)
    run = new_run(game, biome=biome, weapon=weapon, seed=seed)
    protect(run)
    return game, run


def logic(game, n=1, keep=None):
    for _ in range(n):
        if keep is not None:
            keep()
        game.advance_logic([])


def emit(game, event, **data):
    game.events.emit(event, **data)
    game.events.flush()


def first_fight(run, rtype="combat"):
    room = room_of(run, rtype)
    return room, begin_fight(run.game, run, room)


# ── Stig 0 ────────────────────────────────────────
def stat_keys():
    keys = {r["stat"] for r in config.SKAMMDEGI["levels"].values() if "stat" in r}
    return sorted(keys | {SK.SILVER_KEY, "speed_mult", "drain_mult", "max_hp"})


def test_level_0_is_identity():
    """Á stigi 0 skilar allt grunngildinu: value, krókarnir og stat runsins með og án
    viðbótarinnar."""
    for key in stat_keys():
        for base in (0, 1, 2, 0.2, 0.3, 1.25, 30, 45):
            assert SK.value(0, key, base) == base
    for n in range(SK.max_level() + 1):
        assert SK.value(n, "ekki_til", 7.5) == 7.5
    pool = {"draugur": 5}
    assert SK.hook(0, "fight_pool", pool) is pool
    assert SK.hook(0, "fight_budget", 6) == 6 and SK.hook(0, "next_wave_alive", 2) == 2
    game, run = run_at(0)
    assert SK.run_level(run) == 0
    addon = run.addons.get("skammdegi")
    assert addon is not None and addon.level == 0
    for key in stat_keys() + list(SK.HOOK_KEYS):
        value = object()
        assert addon.modify_stat(key, value) is value
    bases = {"dash_cd_mult": 1.0, "reward_chance": WAVES["reward_chance"],
             "barrel_oil": LAMP["barrel_oil"], "heart_heal": 2, "boss_hp_mult": 1.0,
             "merchant_price_mult": 1.0, "dark_speed_mult": LAMP["dark_speed_mult"],
             "drop_chance": LAMP["drop_chance"], "silver_mult": 1.0}
    with_addon = {k: run.stat(k, b) for k, b in bases.items()}
    run.addons.addons = [a for a in run.addons.addons if a is not addon]
    run.addons._hooks = {h: tuple(f for f in fs if getattr(f, "__self__", None) is not addon)
                         for h, fs in run.addons._hooks.items()}
    without = {k: run.stat(k, b) for k, b in bases.items()}
    assert with_addon == without == bases
    game.close()


def test_level_from_save_and_pack_agree():
    saves = [{}, {"meta": {}}, {"meta": {"skammdegi": None}},
             {"meta": {"skammdegi": {"open": 0, "selected": 3, "best": {}}}},
             {"meta": {"skammdegi": {"open": 2, "selected": 5, "best": {}}}},
             {"meta": {"skammdegi": {"open": 99, "selected": 99, "best": {}}}},
             {"meta": {"skammdegi": {"open": 4, "selected": -2, "best": {}}}},
             {"meta": {"skammdegi": {"open": "x", "selected": 1}}}]
    expect = [0, 0, 0, 0, 2, SK.max_level(), 0, 0]
    for save, want in zip(saves, expect):
        assert SK.level(save) == pack.level_of(save) == want, save


# ── Reglur 1–6 ────────────────────────────────────
def test_rule_1_dash_cd():
    """Stekkjarstaur: Dash cooldown × mul (900 → 1035 ms); safnast áfram á stigi 2."""
    want = float(PLAYER["dash_cooldown_ms"]) * L(1)["mul"]
    for level, expect in ((0, float(PLAYER["dash_cooldown_ms"])), (1, want), (2, want)):
        game, run = run_at(level)
        assert run.player.dash()
        assert run.player.dash_cooldown_ms == pytest.approx(expect)
        game.close()
    assert want == pytest.approx(1035.0)


def test_rule_2_budget_plus_one():
    """Giljagaur: fyrsta bardagaherbergi 1. hæðar fær budget + 1 (6 → 7); Elite-herbergi
    óbreytt. Á stigi 1 óbreytt."""
    base = WAVES["budgets"][1][0]
    for level, expect in ((1, base), (2, base + L(2)["add"]), (13, base + L(2)["add"])):
        game, run = run_at(level)
        _room, director = first_fight(run)
        assert director.budget == expect, level
        game.close()
    for level in (1, 2):
        game, run = run_at(level)
        _room, director = first_fight(run, "elite")
        assert director.budget == run.ctx.biome.elite_budget
        game.close()
    assert base + L(2)["add"] == 7


def test_rule_3_stufur_in_pools_1_2():
    """Stúfur: bætist í pool 1. og 2. hæðar með vægi sínu (ekki á stigi 2); pool 3. hæðar
    óbreytt."""
    rule = L(3)
    for level in (2, 3, 13):
        for biome in (1, 2, 3):
            game, run = run_at(level, biome=biome)
            _room, director = first_fight(run)
            expect = dict(WAVES["pools"][biome])
            if level >= 3 and biome in rule["floors"]:
                expect.setdefault(rule["enemy"], rule["weight"])
            assert director.pool == expect, (level, biome)
            game.close()


def _reward_rate(run, n=REWARD_ROOMS):
    room = room_of(run, "combat")
    run.rng = random.Random(4242)
    hits = 0
    for _ in range(n):
        if run.roll_reward(room, 6) is not None:
            hits += 1
    return hits / n


def test_rule_4_reward_half():
    """Þvörusleikir: verðlaun eftir herbergi 30% → 15% (2000 herbergi, fast seed, ±2
    prósentustig)."""
    for level, expect in ((3, WAVES["reward_chance"]),
                          (4, WAVES["reward_chance"] * L(4)["mul"])):
        game, run = run_at(level)
        assert run.stat("reward_chance", WAVES["reward_chance"]) == pytest.approx(expect)
        assert abs(_reward_rate(run) - expect) <= REWARD_TOL, level
        game.close()


def _barrel_gain(run):
    from solhvorf.entities.props import Barrel
    lantern = run.player.lantern
    lantern.oil = 10.0
    barrel = Barrel(run.player.pos)
    barrel.interact(run.player)
    return lantern.oil - 10.0


def test_rule_5_barrel_oil():
    """Pottaskefill: lýsistunna 30 → 20; Bjarkan setur áfram 45."""
    for level, expect in ((4, LAMP["barrel_oil"]), (5, LAMP["barrel_oil"] * L(5)["mul"])):
        game, run = run_at(level)
        assert _barrel_gain(run) == pytest.approx(expect)
        run.take_rune("bjarkan")
        assert _barrel_gain(run) == pytest.approx(config.RUNES["bjarkan"]["set"])
        game.close()
    assert LAMP["barrel_oil"] * L(5)["mul"] == pytest.approx(20)


def _heal(level_rule, amount):
    return max(level_rule["min"], amount // level_rule["div"])


def _pickup_heart(game, run, amount):
    from solhvorf.entities.enemies.base import HEART_HP
    p = run.player
    p.hp = 2
    run.spawn_pickup("heart", Vector2(p.pos), HEART_HP if amount is None else amount)
    for _ in range(90):
        step(game)
        protect(run)
        if not run.pickups:
            break
    return p.hp - 2


def test_rule_6_heart_heal_one():
    """Askasleikir: hjörtu lækna max(1, gildi // 2): verðlaun (pickup), Elite-hjarta og
    hjarta Huldukonunnar."""
    from solhvorf.entities.enemies.base import HEART_HP
    from solhvorf.states.merchant import KINDS, MerchantState
    for level in (5, 6):
        expect = HEART_HP if level < 6 else _heal(L(6), HEART_HP)
        game, run = run_at(level)
        assert _pickup_heart(game, run, None) == expect, level
        # Elite: sleppir hjarta (ELITE["heart_drop"]) sem læknar eins
        assert ELITE["heart_drop"]
        run.player.hp = 2
        elite = add_enemy(run, "draugur", run.player.pos + Vector2(30, 0), elite=True)
        elite.die(run.player)
        for _ in range(120):
            step(game)
            protect(run)
            if run.player.hp != 2 and not any(pk.kind == "heart" for pk in run.pickups):
                break
        assert run.player.hp - 2 == expect, level
        # Huldukonan
        run.player.hp = 2
        run.ctx.silver = 500
        state = MerchantState(game)
        game.stack.push(state, run=run)
        assert state.buy(KINDS.index("heart"))
        hp = MERCHANT["heart"]["hp"]
        assert run.player.hp - 2 == (_heal(L(6), hp) if level >= 6 else hp), level
        game.close()


# ── Reglur 7–13 ───────────────────────────────────
def test_rule_7_next_wave_at_4():
    """Hurðaskellir: næsta bylgja þegar ≤ 4 lifa (var ≤ 2)."""
    for level in (6, 7):
        expect = L(7)["set"] if level >= 7 else WAVES["next_wave_alive"]
        game, run = run_at(level)
        room, director = first_fight(run)
        assert director.next_alive == expect
        c = Vector2(room.center_px())
        for k in range(4):
            e = add_enemy(run, "draugur", c + Vector2(20 * k - 30, 30), room=room,
                          director=director)
            e.hp = 10 ** 6
        director.waves = [["draugur"]]
        director._since_wave_ms = 0.0
        director.update(FIXED_DT)
        assert bool(director.pending) == (level >= 7), level
        game.close()
    assert L(7)["set"] == 4


def test_rule_8_boss_hp():
    """Skyrgámur: Bossar +20% HP (900 / 1250 / 1750 → 1080 / 1500 / 2100)."""
    for level in (7, 8):
        for biome, boss_id in ((1, "natttroll"), (2, "jolakottur"), (3, "gryla")):
            game = _new_game()
            set_level(game, level)
            run, boss = boss_hall(game, biome=biome)
            hp = BOSSES[boss_id]["hp"]
            expect = int(round(hp * L(8)["mul"])) if level >= 8 else hp
            assert boss.max_hp == boss.hp == expect, (level, boss_id)
            game.close()
    assert [int(round(BOSSES[b]["hp"] * L(8)["mul"])) for b in ("natttroll", "jolakottur",
                                                                 "gryla")] == [1080, 1500, 2100]


def test_rule_9_merchant_price():
    """Bjúgnakrækir: Huldukonan 25% dýrari (20 / 30 / 60 → 25 / 38 / 75; cost() V24)."""
    from solhvorf.states.merchant import MerchantState
    for level in (8, 9):
        game, run = run_at(level)
        state = MerchantState(game)
        game.stack.push(state, run=run)
        for kind in ("flask", "heart", "rune"):
            base = MERCHANT[kind]["cost"]
            expect = int(base * L(9)["mul"] + 0.5) if level >= 9 else base
            assert state.cost(kind) == expect, (level, kind)
        game.close()
    assert [int(MERCHANT[k]["cost"] * L(9)["mul"] + 0.5) for k in ("flask", "heart", "rune")] \
        == [25, 38, 75]


def _glugg_seed():
    """Seed þar sem Gluggagægir á 1. hæð er til með all_floors (sama slembiröð fundanna)."""
    from solhvorf.addons.haunts import plan_glugg
    from solhvorf.world.generator import FloorGenerator
    for seed in range(1, 60):
        floor = FloorGenerator().generate(seed, 1)
        if plan_glugg(floor, seed, 1, all_floors=True) is not None:
            return seed
    raise AssertionError("ekkert seed")


def test_rule_10_glugg_all_floors():
    """Gluggagægir: getur birst á öllum hæðum á stigi 10 (var aðeins á 3.)."""
    from solhvorf.addons.haunts import plan_glugg
    from solhvorf.world.generator import FloorGenerator
    seed = _glugg_seed()
    floor = FloorGenerator().generate(seed, 1)
    assert plan_glugg(floor, seed, 1) is None                    # óbreytt án reglunnar
    assert not SK.glugg_all_floors(9) and SK.glugg_all_floors(10)
    for level in (9, 10):
        game, run = run_at(level, seed=seed)
        haunts = run.addons.get("haunts")
        assert (haunts.gluggagaegir is not None) == (level >= 10), level
        game.close()


def test_rule_11_dark_speed():
    """Gáttaþefur: óvinir í myrkri 25% → 40% hraðari (grunngildi dark_speed_mult)."""
    for level in (10, 11):
        expect = LAMP["dark_speed_mult"] * (L(11)["mul"] if level >= 11 else 1.0)
        game, run = run_at(level)
        e = add_enemy(run, "draugur", run.player.pos + Vector2(60, 0))
        e.lit = False
        assert e.dark_mult == pytest.approx(expect)
        assert e.speed == pytest.approx(e.cfg["speed"] * expect)
        e.lit = True
        assert e.dark_mult == 1.0
        game.close()
    assert LAMP["dark_speed_mult"] * L(11)["mul"] == pytest.approx(1.40)


def test_rule_12_drop_chance():
    """Ketkrókur: lýsi fellur úr óvinum í 12% tilvika (var 20%)."""
    for level in (11, 12):
        expect = LAMP["drop_chance"] * (L(12)["mul"] if level >= 12 else 1.0)
        game, run = run_at(level)
        assert run.stat("drop_chance", LAMP["drop_chance"]) == pytest.approx(expect)
        game.close()
    assert LAMP["drop_chance"] * L(12)["mul"] == pytest.approx(0.12)


def _kertasnikir_fight(level, kill_at_s=None, until_s=50.0, freeze=False):
    """Boss-bardagi 1. hæðar á stigi `level` í `until_s` s (Sunna og Bossinn haldast);
    skilar (game, run, viðbót, [(ms, staður) hvers sem kom], mest lifandi í einu).
    freeze: sá sem kemur stendur kyrr (lifir allan tímann)."""
    game = _new_game()
    set_level(game, level)
    run, boss = boss_hall(game, biome=1)
    addon = run.addons.get("skammdegi")
    times = []
    real = addon.spawn

    def spawn():
        enemy = real()
        times.append((addon.boss_ms, Vector2(enemy.pos)))
        if freeze:
            enemy.update = lambda dt: None
        return enemy
    addon.spawn = spawn
    most = 0
    killed = False
    steps = int(until_s / FIXED_DT) + 2
    for _ in range(steps):
        protect(run)
        boss.hp = boss.max_hp
        game.advance_logic([])
        extra = [e for e in run.enemies + run.spawn_queue
                 if getattr(e, "extra", False) and e.alive and not e.dead]
        most = max(most, len(extra))
        if (kill_at_s is not None and not killed and addon.boss_ms is not None
                and addon.boss_ms >= kill_at_s * 1000 and addon.kertasnikir is not None):
            addon.kertasnikir.alive = False
            killed = True
    return game, run, addon, times, most


def test_rule_13_kertasnikir_in_boss_fight():
    """Kertasníkir: í Boss-bardaga, sá fyrsti eftir 20 s, svo á 25 s fresti, mest einn
    lifandi frá viðbótinni (lifi hann fellur tíminn niður). Ekki á stigi 12."""
    rule = L(13)
    first, every = rule["first_s"] * 1000.0, rule["every_s"] * 1000.0
    step_ms = FIXED_DT * 1000.0
    game, run, addon, times, most = _kertasnikir_fight(12, until_s=30.0)
    assert times == [] and addon.spawned == 0
    game.close()
    # Sá fyrsti drepinn eftir 30 s: sá næsti kemur á 45 s
    game, run, addon, times, most = _kertasnikir_fight(13, kill_at_s=30.0, until_s=50.0)
    assert len(times) == 2
    assert first - 1 <= times[0][0] < first + 2 * step_ms
    assert first + every - 1 <= times[1][0] < first + every + 2 * step_ms
    assert most <= rule["max_alive"] == 1
    k = addon.kertasnikir
    assert k.enemy_id == rule["boss_extra"] and k.extra is True
    hall = run.floor.boss_room
    gate = Vector2(run.boss_gates[0].pos)
    for _ms, pos in times:                          # rétt innan við hlið salarins
        assert hall.contains_tile(*run.floor.tile_at(pos))
        assert (pos - gate).length() <= (KS.INSIDE_PX + KS.INSIDE_MAX_TILES * TILE
                                         + 1)
    game.close()
    # Lifir sá fyrsti: tímarnir á 45 s og 70 s falla niður (einn í einu)
    game, run, addon, times, most = _kertasnikir_fight(13, until_s=75.0, freeze=True)
    assert len(times) == 1 and addon.kertasnikir.alive and most == 1
    assert addon.slots == 3                         # 20 s, 45 s og 70 s liðnir
    game.close()


# ── Röð talna: rúnir ofan á grunngildið ───────────
def test_runes_stack_on_base():
    """Stig 4 og Ing (set 1,0): verðlaun eftir hvert herbergi; stig 5 og Bjarkan: tunna
    45; stig 9: hjarta hjá Huldukonunni 30 → 38 (cost() V24)."""
    from solhvorf.states.merchant import MerchantState
    game, run = run_at(4)
    if "ing" in config.RUNES:                       # V23
        run.take_rune("ing")
    else:                                           # sama og rún með set 1,0 (án V23)
        manager = run.ctx.rune_manager
        real = manager.stat
        manager.stat = lambda name, base: 1.0 if name == "reward_chance" else real(name, base)
    assert run.stat("reward_chance", WAVES["reward_chance"]) == 1.0
    assert _reward_rate(run, 200) == 1.0
    game.close()
    game, run = run_at(5)
    run.take_rune("bjarkan")
    assert _barrel_gain(run) == pytest.approx(config.RUNES["bjarkan"]["set"])
    game.close()
    game, run = run_at(9)
    state = MerchantState(game)
    game.stack.push(state, run=run)
    assert state.cost("heart") == int(MERCHANT["heart"]["cost"] * L(9)["mul"] + 0.5) == 38
    game.close()


def test_silver_bonus_per_level():
    """Laun: + silver_per_level × stig (stig 13: +65%)."""
    per = config.SKAMMDEGI["silver_per_level"]
    for level in (0, 1, 3, 13):
        game, run = run_at(level)
        assert run.stat("silver_mult", 1.0) == pytest.approx(1.0 + per * level)
        run.ctx.silver = 0
        emit(game, "pickup_taken", kind="silver", amount=20, pos=Vector2(run.player.pos))
        assert run.ctx.silver == round(20 * (1.0 + per * level))
        assert SK.silver_pct(level) == round(per * 100 * level)
        game.close()
    assert SK.silver_pct(13) == 65


# ── Invariant I10 og viðbótin ─────────────────────
def test_i10_uses_director_pool():
    """Stig 3 á alvöru 1. hæð, I10 í raise-ham: Stúfar í bardaga brjóta ekki I10 (pool
    bardagans eftir krókana), né Kertasníkir viðbótarinnar (extra = True); vera utan pools
    brýtur hana."""
    from solhvorf.qa import invariants as qa
    from solhvorf.qa.invariants import Invariants
    assert qa.MODES["I10"] == "raise"
    game, run = run_at(3)
    room, director = first_fight(run)
    assert "stufur" in director.pool
    c = Vector2(room.center_px())
    for k in range(3):
        e = add_enemy(run, "stufur", c + Vector2(10 * k, 30), room=room, director=director)
        e.hp = 10 ** 6
    extra = add_enemy(run, "kertasnikir", c + Vector2(-30, 30), room=room, director=director)
    extra.extra = True
    inv = Invariants(game, only=("I10",))
    found = inv.after_step()
    found += inv.after_step()
    assert not [v for v in list(found) + list(inv.raised) if v.id == "I10"]
    add_enemy(run, "skotta", c + Vector2(0, -30), room=room, director=director)
    bad = Invariants(game, only=("I10",))
    found = bad.after_step() + bad.after_step()
    assert [v for v in list(found) + list(bad.raised) if v.id == "I10"]
    game.close()


def test_addon_order_90():
    from solhvorf import addons
    from solhvorf.addons.skammdegi import ADDON
    assert ADDON.order == 90
    names = [addons.addon_name(c) for c in addons.discover()]
    assert "skammdegi" in names
    for cls in addons.discover():
        name = addons.addon_name(cls)
        if cls.order < 90:
            assert names.index(name) < names.index("skammdegi"), name
    if "v29_verur" in names:                       # óvættaval V29 (order 80) á undan
        assert names.index("v29_verur") < names.index("skammdegi")
    # Viðbótin svarar aðeins krókunum þremur
    game, run = run_at(SK.max_level())
    addon = run.addons.get("skammdegi")
    for key in stat_keys():
        value = object()
        assert addon.modify_stat(key, value) is value
    assert addon.modify_stat("fight_budget", 6) == 6 + L(2)["add"]
    game.close()


# ── Afrekin tvö ───────────────────────────────────
def test_achievements_skammdegi3_and_threttandinn():
    from solhvorf.meta.achievements import ACHIEVEMENTS
    from solhvorf.states.achievements import ACH_ICONS
    for order in (list(content.REGISTRY.achievements), list(ACHIEVEMENTS)):
        assert order.index("skammdegi3") > order.index("natttroll2")   # á eftir V21
        assert order.index("threttandinn") == order.index("skammdegi3") + 1
    assert ACHIEVEMENTS["skammdegi3"] == 3 and ACHIEVEMENTS["threttandinn"] == 13
    assert strings.ACHIEVEMENTS["skammdegi3"] == {"name": "Þrír til byggða",
                                                  "condition": "Sigraðu Skammdegi 3."}
    assert strings.ACHIEVEMENTS["threttandinn"] == {"name": "Þrettándinn",
                                                    "condition": "Sigraðu Skammdegi 13."}
    assert ACH_ICONS["skammdegi3"][:2] == ("sprite", "hub_kerti")
    assert ACH_ICONS["threttandinn"][:2] == ("sprite", "kertasnikir")
    check = content.REGISTRY.achievements["skammdegi3"]
    assert check is content.REGISTRY.achievements["threttandinn"] is pack.best_max
    assert check({}) == 0
    # Sigur á stigi 3 og 13 í alvöru leik: check nær marki í sama runi
    for level, aid in ((3, "skammdegi3"), (SK.max_level(), "threttandinn")):
        game = _new_game()
        set_level(game, level)
        emit(game, "run_started", weapon="sax", seed=7)
        emit(game, "boss_defeated", boss_id="gryla", no_hit=False, oil_left=50)
        emit(game, "run_ended", result="victory", time_s=1500.0, silver=40, biome=3)
        assert game.achievements.unlocked(aid), aid
        assert check(game.save_data) >= content.REGISTRY.achievement_targets[aid]
        game.close()
    # max_level 6 (stig 7–13 skorin): threttandinn ekki skráð
    assert [a[0] for a in pack.achievement_entries(6)] == ["skammdegi3"]
    assert [a[0] for a in pack.achievement_entries(13)] == ["skammdegi3", "threttandinn"]


def test_threttandinn_not_registered_with_max_level_6(monkeypatch):
    from solhvorf.content import Registry
    monkeypatch.setitem(pack.SKAMMDEGI, "max_level", 6)
    reg = Registry(targets=SimpleNamespace(config=SimpleNamespace(),
                                           strings=SimpleNamespace(ACHIEVEMENTS={}, CLI={})))
    pack.register(reg)
    assert list(reg.achievements) == ["skammdegi3"]
    assert reg.unlocks[("system", "skammdegi")] == "solstice"
    assert [p for p, _v in reg.save_defaults] == [("meta", "skammdegi")]


# ── Opnun og framvinda ────────────────────────────
def _victory(game, weapon="atgeir"):
    emit(game, "run_started", weapon=weapon, seed=11)
    emit(game, "boss_defeated", boss_id="gryla", no_hit=False, oil_left=50)
    emit(game, "run_ended", result="victory", time_s=1500.0, silver=40, biome=3)


def test_victory_opens_next_and_records_best():
    """Hlið af: fyrsti sigur opnar Skammdegi; sigur á hæsta opna stigi opnar það næsta og
    best[vopn] skráist; sigur á lægra stigi opnar ekkert; open fer ekki yfir max_level."""
    game = _new_game()
    assert game.gating is False and SK.state(game.save_data) == (0, 0, {})
    _victory(game)
    assert SK.state(game.save_data) == (1, 0, {})
    SK.select(game.save_data, 1)
    _victory(game, "sax")
    assert SK.state(game.save_data) == (2, 1, {"sax": 1})
    _victory(game, "atgeir")                       # stig 1 < open 2: ekkert opnast
    assert SK.state(game.save_data) == (2, 1, {"sax": 1, "atgeir": 1})
    SK.select(game.save_data, 2)
    _victory(game, "sax")
    assert SK.state(game.save_data) == (3, 2, {"sax": 2, "atgeir": 1})
    top = SK.max_level()
    set_level(game, top, best={"sax": 2})
    _victory(game, "sax")
    assert SK.state(game.save_data) == (top, top, {"sax": top})
    # Dauði og annar Boss: ekkert breytist
    before = SK.state(game.save_data)
    emit(game, "run_started", weapon="sax", seed=3)
    emit(game, "boss_defeated", boss_id="natttroll", no_hit=False, oil_left=50)
    emit(game, "run_ended", result="death", time_s=300.0, silver=5, biome=1)
    assert SK.state(game.save_data) == before
    game.close()


def test_gating_opens_when_announced():
    """Hlið á: Skammdegi opnast þegar V21 tilkynnir system:skammdegi (solstice), ekki fyrr."""
    from solhvorf.meta.unlocks import install
    game = _new_game()
    um = install(game, gating=True)
    _victory(game)
    meta = game.save_data["meta"]
    announced = [k for e in um.last_announced for k, i, _n in e["items"]
                 if (k, i) == ("system", "skammdegi")]
    assert ("system:skammdegi" in meta["unlocks"]) == bool(announced)
    assert SK.state(game.save_data)[0] == (1 if announced else 0)
    for _ in range(4):
        if SK.state(game.save_data)[0]:
            break
        emit(game, "run_started", weapon="atgeir", seed=2)
        emit(game, "run_ended", result="death", time_s=400.0, silver=0, biome=1)
    assert "system:skammdegi" in meta["unlocks"] and SK.state(game.save_data)[0] == 1
    game.close()


def test_history_tag_only_above_0():
    """Færsla run-sögunnar fær "skammdegi": n aðeins á stigi ≥ 1 (stig 0: 12 lyklar,
    v3 · V44 bætti `mode` við þá 11 sem voru); úrslitadálkur Tölfræði sýnir „Sigur · 3“."""
    from solhvorf.states.stats import StatsState
    game = _new_game()
    _victory(game)
    entry = game.save_data["run_history"][0]
    assert "skammdegi" not in entry and len(entry) == 12
    set_level(game, 3)
    _victory(game)
    entry = game.save_data["run_history"][0]
    assert entry["skammdegi"] == 3 and len(entry) == 13
    emit(game, "run_started", weapon="atgeir", seed=5)
    emit(game, "run_ended", result="death", time_s=100.0, silver=0, biome=1)
    assert game.save_data["run_history"][0]["skammdegi"] == 3
    state = StatsState(game)
    cells, result = state._cells(game.save_data["run_history"][1])
    assert result == "victory"
    assert cells["result"] == strings.STATS_SCREEN["results"]["victory"] + \
        strings.SKAMMDEGI_UI["history"].format(n=3)
    plain, _ = state._cells(game.save_data["run_history"][2])
    assert plain["result"] == strings.STATS_SCREEN["results"]["victory"]
    game.close()


def test_pause_line_only_above_0(monkeypatch):
    from solhvorf.states import pause as P
    texts = []
    real = P.PauseState._blit_text

    def capture(self, surf, text, *a, **k):
        texts.append(text)
        return real(self, surf, text, *a, **k)
    monkeypatch.setattr(P.PauseState, "_blit_text", capture)
    for level in (0, 3):
        game, run = run_at(level)
        step(game, 5)
        tap(game, "escape")
        step(game, 2)
        tag = strings.PAUSE["run_info_skammdegi"].format(n=level)
        assert any(t.endswith(tag) for t in texts) == (level >= 1), level
        texts.clear()
        game.close()


# ── Baðstofan ─────────────────────────────────────
def _hub(open_=4, selected=2, best=None):
    from solhvorf.states.hub import HubState
    game = _new_game()
    veteran(game, achievements=False)
    set_level(game, selected, open_=open_, best=best)
    game.stack.switch(HubState(game))
    hub = game.stack.top
    step(game, 2)
    feature = next(f for f in hub.features if type(f).__name__ == "Kertin")
    return game, hub, feature


FLAME = (255, 200, 110)


def _lit_in_window(game, hub, feature):
    surf = pygame.Surface((400, 300))
    surf.fill((0, 0, 0))
    feature.draw_emissive(surf, (0, -40), 1.0)
    n = 0
    for x, y in feature.window_candles():
        for yy in range(y - 6, y + 6):
            if tuple(surf.get_at((x, yy + 40)))[:3] == FLAME:
                n += 1
                break
    return n


def test_candles_match_best():
    """max_level smákerti í glugganum; jafnmörg loga og hæsta sigraða stigið."""
    for best, lit in (({}, 0), ({"atgeir": 6, "sax": 2}, 6),
                      ({"stafur": SK.max_level()}, SK.max_level())):
        game, hub, feature = _hub(open_=max(1, lit), selected=0, best=best)
        assert feature.active() and feature.prop in hub.props
        candles = feature.window_candles()
        assert len(candles) == SK.max_level()
        xs = [x for x, _y in candles]
        assert all(b - a == 2 for a, b in zip(xs, xs[1:]))          # 1 px + 1 px bil
        gx, gy, gw, gh = hub_features.SLOTS["gluggi"]["rect"]
        assert gx <= xs[0] and xs[-1] < gx + gw and xs[-1] - xs[0] + 1 == 25
        assert feature.lit_count() == lit
        assert _lit_in_window(game, hub, feature) == lit
        game.close()


def test_panel_selects_0_to_open():
    """E við kertin opnar spjaldið; A/D velur 0 til open (klemmt) og valið vistast strax;
    smellur á læst kerti gerir ekkert; Esc lokar."""
    game, hub, feature = _hub(open_=4, selected=2)
    place(hub.player, Vector2(hub_features.SLOTS["kertin"]["pos"]) + Vector2(0, 6))
    step(game, 1)
    assert hub.nearest_prop() is feature.prop
    assert hub.prompt_text() == strings.PROMPTS["kertin"] == "[E] Kertin"
    saves = []
    real_save = game.save
    game.save = lambda: (saves.append(1), real_save())[1]
    tap(game, "e")
    assert hub.panel == "kertin"
    for _ in range(5):
        tap(game, "d")
    assert SK.state(game.save_data)[1] == 4 and saves
    for _ in range(7):
        tap(game, "a")
    assert SK.state(game.save_data)[1] == 0
    assert feature.level_lines(0) == [("level", "Venjuleg nótt")]
    lines = dict(feature.level_lines(3))
    assert lines["level"] == "Stig 3 · " + strings.SKAMMDEGI_TEXT[3]["name"]
    assert lines["rule"] == strings.SKAMMDEGI_TEXT[3]["rule"]
    assert lines["reward"] == "Laun: +15% silfur"
    # Mús: opið kerti velst, læst ekki
    from solhvorf.scenes.base import click
    click(game, 1, feature.candle_rect(3).center)
    assert SK.state(game.save_data)[1] == 3
    click(game, 1, feature.candle_rect(6).center)
    assert SK.state(game.save_data)[1] == 3
    tap(game, "escape")
    assert hub.panel is None
    game.close()


def test_weapon_chest_shows_best(monkeypatch):
    from solhvorf.ui import widgets
    drawn = []
    real = widgets.draw_text

    def capture(surf, assets, text, *a, **k):
        drawn.append(text)
        return real(surf, assets, text, *a, **k)
    monkeypatch.setattr(widgets, "draw_text", capture)
    game, hub, feature = _hub(open_=4, selected=0, best={"atgeir": 3, "sax": 1})
    hub.open_panel("weapons")
    step(game, 1)
    fmt = strings.SKAMMDEGI_UI["weapon_best"]
    assert fmt.format(n=3) in drawn and fmt.format(n=1) in drawn
    game.close()


def _scene_bytes(name, features=None, monkeypatch=None):
    from solhvorf import scenes
    scenes.discover()
    if monkeypatch is not None:
        monkeypatch.setattr(hub_features, "discover", lambda modules=None: list(features))
    sc = scenes.SCENES[name]
    game = scenes._new_game()
    sc.func(game)
    for _ in range(sc.steps):
        game.step_frame(FIXED_DT, [])
    out = pygame.image.tobytes(game.screen, "RGB")
    game.close()
    return out


@pytest.mark.parametrize("name", ("hub", "hub_amma", "hub_full", "hub_rich", "hub_weapons"))
def test_hub_unchanged_when_closed(name, monkeypatch):
    """Skammdegi læst (tóm vistun): senurnar hub* bæti fyrir bæti eins og án eininga."""
    from solhvorf.hub_features.kertin import Kertin
    assert Kertin in hub_features.discover()
    with_feature = _scene_bytes(name)
    with monkeypatch.context() as m:
        without = _scene_bytes(name, [], m)
    assert with_feature == without


def test_inactive_in_smoke():
    """--smoke: einingin er óvirk (botinn velur ekkert stig), líka þegar Skammdegi er opið."""
    game, hub, feature = _hub(open_=3, selected=0)
    assert feature.active()
    game.smoke = True
    assert not feature.active()
    game.close()


# ── --skammdegi N ─────────────────────────────────
def test_cli_force():
    save = {"meta": {}}
    assert SK.force(save, 6) == 6 and SK.state(save) == (6, 6, {})
    assert SK.force(save, 99) == SK.max_level()
    assert SK.force(save, -3) == 0 and SK.level(save) == 0
    import main
    args = main.parse_args(["--smoke", "10", "--skammdegi", "6"])
    assert args.skammdegi == 6 and main.parse_args(["--smoke", "10"]).skammdegi is None


def test_save_default_and_clamp():
    from solhvorf.meta.save import _clamp_registered, default_save
    data = default_save()
    assert data["meta"]["skammdegi"] == {"open": 0, "selected": 0, "best": {}}
    data["meta"]["skammdegi"] = {"open": 40, "selected": 50,
                                 "best": {"atgeir": 99, "sax": 0, 3: 2, "stafur": "x"},
                                 "framtid": 1}
    _clamp_registered(data, content.REGISTRY)
    top = SK.max_level()
    assert data["meta"]["skammdegi"] == {"open": top, "selected": top,
                                         "best": {"atgeir": top}, "framtid": 1}
    data["meta"]["skammdegi"] = [1, 2]
    _clamp_registered(data, content.REGISTRY)
    assert data["meta"]["skammdegi"] == {"open": 0, "selected": 0, "best": {}}
