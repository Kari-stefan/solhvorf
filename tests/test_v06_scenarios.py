"""v3 · V06 (PLAN-V3.md kafli 6.1, F3 c): reglurnar á alvöru hæðum (slow).

1. Hver vera í pool hverrar hæðar (WAVES["pools"]) í tveimur alvöru bardagaherbergjum ×
   þremur seeds, 20 s, meðan Sunna gengur ferning og er varin (`protect`): engin brot á
   I03–I06, I11, I12 og I17.
2. Hver Boss í alvöru sal (`boss_hall`): fasinn þvingaður með HP og hvert af 13 mynstrum
   með `force_pattern`, 60 s hvert: engin brot á I03, I05, I11 og I12.

Rökfræðin keyrir án teikningar (`Game.advance_logic`), eins og `--smoke-nodraw`.
"""

import pytest
from pygame.math import Vector2

from solhvorf.config import BOSSES, FIXED_DT, WAVES
from solhvorf.qa.invariants import Invariants
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import (add_enemy, begin_fight, boss_hall, force_pattern, key_down,
                                  key_up, new_run, protect)

pytestmark = pytest.mark.slow

STEP_MS = FIXED_DT * 1000.0
CREATURE_RULES = ("I03", "I04", "I05", "I06", "I11", "I12", "I17")
BOSS_RULES = ("I03", "I05", "I11", "I12")
CREATURE_S = 20
BOSS_S = 60
SEEDS = (1, 2, 3)
ROOMS = (0, 1)                      # fyrstu tvö bardagaherbergi hæðarinnar
WALK_KEYS = ("d", "s", "a", "w")
WALK_PER = 42                       # skref per átt (0,7 s), eins og V01
SETTLE_STEPS = 400                  # mest þetta mörg skref þar til fasaskiptin eru búin
BOSS_BIOME = {"natttroll": 1, "jolakottur": 2, "gryla": 3,
              "djakni": 1,                              # X29 (b7): varaboss V34
              "ormur": 2}                               # V35: varaboss


def _steps(s):
    return int(round(s * 1000.0 / STEP_MS))


def _walk(game, i, held):
    k = WALK_KEYS[(i // WALK_PER) % 4]
    if held[0] != k:
        if held[0] is not None:
            key_up(game, held[0])
        key_down(game, k)
        held[0] = k


def _creature_case(biome, seed, k, eid):
    """Ein vera í k-ta bardagaherberginu; skilar brotunum (tómt ef ekkert) eða None ef
    herbergið er ekki til."""
    game = _new_game()
    try:
        inv = Invariants(game, only=CREATURE_RULES)
        run = new_run(game, biome=biome, seed=seed)
        rooms = [r for r in run.floor.rooms if r.type == "combat"]
        if k >= len(rooms):
            return None
        room = rooms[k]
        director = begin_fight(game, run, room)
        assert director.active, (biome, seed, room.index, eid)
        add_enemy(run, eid, run.player.pos + Vector2(48, 16), room=room, director=director)
        held = [None]
        found = []
        for i in range(_steps(CREATURE_S)):
            protect(run)
            _walk(game, i, held)
            game.advance_logic([])
            found.extend(inv.after_step())
        found.extend(inv.collected)
        inv.close()
        return [(biome, seed, room.index, eid, v.id, v.msg) for v in found]
    finally:
        game.close()


def _passive_warn(entry):
    """Viðvörun varðhundsins (kind "warn") við 20 s: Sunna slær aldrei og er ósæranleg,
    svo vera sem hittir hana ekki gefur enga framvindu (PROGRESS_EVENTS, V02). Það er
    hönnuð hegðun varðhundsins, ekki flótti; flutningur (enemy_returned) og önnur inngrip
    hans eru áfram brot. Sjá skýrslu V06."""
    return entry[4] == "I17" and "watchdog" in entry[5] and "(warn " in entry[5]


def test_pool_creatures_break_no_rules():
    bad, warns, cases = [], [], 0
    for biome in (1, 2, 3):
        for eid in WAVES["pools"][biome]:
            for seed in SEEDS:
                for k in ROOMS:
                    got = _creature_case(biome, seed, k, eid)
                    if got is None:
                        continue
                    cases += 1
                    for entry in got:
                        (warns if _passive_warn(entry) else bad).append(entry)
    expected = sum(len(WAVES["pools"][b]) for b in (1, 2, 3)) * len(SEEDS) * len(ROOMS)
    assert cases == expected
    assert bad == []
    assert len(warns) <= cases


# ── Bossar ─────────────────────────────────────────
def _min_phase(boss_id, pattern):
    """Fyrsti fasi þar sem mynstrið er í vægi Bossins (Myrkur Grýlu: 3. fasi)."""
    for i, weights in enumerate(BOSSES[boss_id]["weights"]):
        if weights.get(pattern, 0) > 0:
            return i + 1
    return 3


def boss_cases():
    """(boss_id, mynstur, fasi): mynstrin í röð config, fasarnir dreifðir svo hver Boss
    fái alla þrjá (og hvert mynstur fasa þar sem það er til)."""
    out = []
    for boss_id, cfg in BOSSES.items():
        for i, pattern in enumerate(cfg["patterns"]):
            out.append((boss_id, pattern, max(_min_phase(boss_id, pattern), i % 3 + 1)))
    return out


def test_boss_cases_cover_13_patterns_and_all_phases():
    cases = boss_cases()
    assert len(cases) == 21                             # X29 (b7) + V35: mynstur Djáknans og Ormsins
    for boss_id in BOSSES:
        assert {phase for b, _, phase in cases if b == boss_id} == {1, 2, 3}


def _force_phase(game, run, boss, phase):
    """HP á þröskuld fasans; Bossinn fer í hann eftir venjulegu leiðinni."""
    if phase > 1:
        t2, t3 = boss.thresholds()
        boss.hp = t2 if phase == 2 else t3
    for _ in range(SETTLE_STEPS):
        if boss.phase >= phase and boss.fsm.state not in ("transition", "intro"):
            break
        protect(run)
        game.advance_logic([])
    assert boss.phase == phase, (boss.boss_id, phase, boss.phase)


@pytest.mark.parametrize("boss_id,pattern,phase", boss_cases())
def test_boss_pattern_in_real_hall_breaks_no_rules(boss_id, pattern, phase):
    game = _new_game()
    try:
        inv = Invariants(game, only=BOSS_RULES)
        if boss_id == "djakni":                         # X29 (b7): salur með Djáknann þvingaðan
            from solhvorf.scenes.v34_djakni import djakni_hall
            run, boss = djakni_hall(game)
        elif boss_id == "ormur":                        # V35: salur með Orminn þvingaðan
            from solhvorf.scenes.v35_ormur import ormur_hall
            run, boss = ormur_hall(game)
        else:
            run, boss = boss_hall(game, biome=BOSS_BIOME[boss_id])
        assert boss.boss_id == boss_id
        _force_phase(game, run, boss, phase)
        force_pattern(boss, pattern)
        seen = set()
        found = []
        t0 = run.ctx.time_s
        for _ in range(_steps(BOSS_S)):
            protect(run)
            game.advance_logic([])
            found.extend(inv.after_step())
            if boss.pattern is not None:
                seen.add(boss.pattern)
        assert run.ctx.time_s - t0 >= BOSS_S - 1.0          # leiktími leið (ekki hit stop)
        assert pattern in seen
        assert boss.alive and not boss.dead
        assert [(v.id, v.msg) for v in list(found) + inv.collected] == []
        inv.close()
    finally:
        game.close()
