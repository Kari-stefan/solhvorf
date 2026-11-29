"""v3 · V06 (PLAN-V3.md kafli 6.1): umsátur (`--smoke-siege`).

Í umsátri fer hvert run beint í Boss-salinn og Bossinn er ekki drepinn fyrr en eftir
SIEGE_MAX_S; Sunna er ósæranleg, eldstæðin kveikt og fasinn þvingaður eftir 60 s án
breytingar. Slow-prófið keyrir umsátur um Nátttröllið (1. run) með invariants.
"""

import pygame
import pytest

from solhvorf.config import BOSSES, FIXED_DT, SCALE
from solhvorf.qa import siege as sg
from solhvorf.scenes import _new_game
from solhvorf.scenes.base import boss_hall, protect, step

STEP_MS = FIXED_DT * 1000.0


def _forbidden():
    return {pygame.key.key_code("f%d" % i) for i in range(1, 13)} | {
        pygame.key.key_code("tab")}


def test_siege_constants():
    assert sg.SIEGE_RANGE_PX == {"atgeir": 26, "sax": 18, "slongva": 140, "stafur": 30,
                                 "rimmugygur": 28, "bogi": 140, "fotbitur": 22}
    assert sg.SIEGE_RELEASE_MS == {"rimmugygur": 600, "bogi": 720}
    assert sg.SIEGE_MAX_S == 180 and sg.SIEGE_PHASE_S == 60 and sg.SIEGE_BRAZIER_S == 30
    assert sg.SIEGE_IFRAMES_MS >= 1000 and sg.SIEGE_MIN_OIL == 50


def test_siege_bot_aims_at_boss_holds_lmb_and_never_presses_f_keys():
    game = _new_game()
    try:
        run, troll = boss_hall(game, biome=1)
        bot = sg.SiegeBot(1)
        downs, motions, lmb_down, rmb = [], [], 0, 0
        for i in range(400):
            protect(run)
            events = bot.events(i, overlay=False, game=game)
            for e in events:
                if e.type == pygame.KEYDOWN:
                    downs.append(e.key)
                elif e.type == pygame.MOUSEMOTION:
                    motions.append(e.pos)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    lmb_down += 1
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 3:
                    rmb += 1
            step(game, 1, events)
        assert not _forbidden() & set(downs)
        assert pygame.key.key_code("escape") not in downs       # Esc aðeins á yfirlögum
        assert lmb_down == 1 and bot.lmb_down                    # LMB haldið niðri
        assert rmb == len(range(0, 400, sg.SIEGE_RMB_STEPS))
        # Músin á Bossinum (skjáhnit síðasta skrefs).
        ox, oy = run.camera.offset()
        mx, my = motions[-1]
        assert abs(mx / SCALE + ox - troll.pos.x) < 4 and abs(my / SCALE + oy - troll.pos.y) < 4
        # Á yfirlagi: hreyfitökkum og LMB sleppt, aðeins Esc.
        ev = bot.events(400, overlay=True, game=game)
        kinds = {e.type for e in ev}
        assert pygame.MOUSEBUTTONDOWN not in kinds
        assert all(e.key == pygame.key.key_code("escape") for e in ev
                   if e.type == pygame.KEYDOWN)
        assert not bot.held_moves and not bot.lmb_down
    finally:
        game.close()


def test_siege_bot_keeps_weapon_range():
    game = _new_game()
    try:
        run, troll = boss_hall(game, biome=1)
        troll.update = lambda dt: None          # kyrr
        bot = sg.SiegeBot(2)
        want = sg.SIEGE_RANGE_PX[run.ctx.weapon]
        for i in range(600):
            protect(run)
            step(game, 1, bot.events(i, overlay=False, game=game))
        d = (troll.pos - run.player.pos).length()
        assert d <= want + sg.SIEGE_RANGE_TOL_PX + 4
    finally:
        game.close()


def test_force_phase_sets_threshold_plus_one_and_next_hit_transitions():
    game = _new_game()
    try:
        run, troll = boss_hall(game, biome=1)
        t2, t3 = troll.thresholds()
        assert sg.SiegeDirector._force_phase(troll)
        assert troll.hp == t2 + 1 and troll.phase == 1
        assert not sg.SiegeDirector._force_phase(troll)          # lækkar aldrei tvisvar
        run.collision.deal_damage(troll, 5, source=run.player)
        for _ in range(200):
            protect(run)
            step(game)
            if troll.phase == 2:
                break
        assert troll.phase == 2                 # venjulega leiðin: fasaskipti
        assert sg.SiegeDirector._force_phase(troll)
        assert troll.hp == t3 + 1
    finally:
        game.close()


def test_director_goes_to_hall_lights_braziers_and_protects():
    from solhvorf.scenes.base import new_run, veteran
    game = _new_game()
    try:
        veteran(game)
        run = new_run(game, biome=1, seed=1)
        director = sg.SiegeDirector(game)
        assert director.update(0) == "hall"
        for i in range(1, 10):
            director.update(i)
            step(game)
            if run.ctx.boss_fight:
                break
        assert run.ctx.boss_fight and run.boss is not None
        director.update(10)
        assert run.player.iframes_ms >= sg.SIEGE_IFRAMES_MS
        hall = run.hall_braziers()
        assert hall and all(b.lit for b in hall)
        rec = director.records["natttroll"]
        assert rec.fights == 1
        run.player.lantern.spend(run.player.lantern.oil - 10, "debug")
        director.update(11)
        assert run.player.lantern.oil >= sg.SIEGE_MIN_OIL
        lines = director.report_lines()
        total = len(BOSSES["natttroll"]["patterns"])
        assert f"umsátur (natttroll): hæsti fasi {rec.max_phase}, mynstur " \
               f"{len(rec.patterns)}/{total}" in lines
        assert any(line.startswith("VIÐVÖRUN: ónotað mynstur (gryla)") for line in lines)
    finally:
        game.close()


SIEGE_STEPS_PER_BOSS = 12000           # hliðið: --smoke 12000 × B --smoke-siege


@pytest.mark.slow
def test_siege_natttroll_reaches_phase_3_and_runs_all_patterns():
    """Umsátur um Nátttröllið í 1. runi nær 3. fasa án brota. Botinn fellir tröllið á um
    23 s, svo fyrsti bardaginn einn nær ekki öllum fjórum mynstrum (Öskur hefur vægi 1 af
    11–13); þau nást í umsátri allra Bossa (12 000 × B skref, eins og í hliðinu), sem er
    keyrt hér án teikningar (sama atburðarás og með teikningu)."""
    from solhvorf.game import Game
    game = Game(headless=True)
    log = []
    emit = game.events.emit

    def rec(event, **data):
        if event in ("boss_started", "boss_defeated", "boss_phase", "player_hit"):
            log.append((event, data))
        return emit(event, **data)

    game.events.emit = rec
    code = game.run(smoke_steps=SIEGE_STEPS_PER_BOSS * len(BOSSES), siege=True,
                    invariants=True, draw=False)
    inv = game.invariants
    assert code == 0, inv.raised
    assert inv.raised == [] and inv.counts == {}, inv.collected[:5]
    # 1. run: Nátttröllið fyrst, og það nær 3. fasa áður en það fellur.
    assert log and log[0][0] == "boss_started" and log[0][1]["boss_id"] == "natttroll"
    first = log[:next(i for i, (e, _) in enumerate(log) if e == "boss_defeated") + 1]
    assert ("boss_phase", {"boss_id": "natttroll", "phase": 3}) in first
    assert first[-1][1]["boss_id"] == "natttroll"
    troll = game.siege.records["natttroll"]
    assert troll.max_phase == 3
    assert {"slam", "boulders", "charge", "roar"} <= set(troll.patterns)
    assert troll.fell >= 1                                   # féll af damage
    for rec_ in game.siege.records.values():                 # allir Bossar, 13 af 13
        assert rec_.max_phase == 3 and rec_.unused() == [], rec_.boss_id
    assert not any(e == "player_hit" for e, _ in log)        # Sunna ósæranleg
    lines = game.smoke_report_lines()
    assert "umsátur (natttroll): hæsti fasi 3, mynstur 4/4" in lines
    assert not any(line.startswith("VIÐVÖRUN") for line in lines)
