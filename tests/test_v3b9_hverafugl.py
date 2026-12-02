# tests/test_v3b9_hverafugl.py: leiðrétting eftir hlið bylgju 9 (v3) · bardagi án framvindu
"""Hlið bylgju 9 féll á einu runi af 230 (seed 7003, Bogi, byrjandi, engar flíkur, veteran):
bardaginn í herbergi 4 stóð 20 s án framvindu (I07) og varðhundurinn sendi viðvörun (I17).

Orsökin var í heiðarlega botinum, ekki leiknum:

- Byrjandi ákveður á 250 ms fresti og gengur 22,5 px á milli ákvarðana. Síðast séður staður
  veru taldist skoðaður aðeins innan 10 px, svo hann sveiflaðist yfir staðnum (í `_sweep` þar
  til minnið rann út eftir 6 s, og í eltingarham `_chase_goal`, þar sem staðurinn gleymdist
  aldrei, á milli hans og næsta markmiðs þar til minnið rann út eftir 12 s). Hverafuglinn sat
  á meðan óvakinn í dimmu skoti herbergisins.
- Hverafugl í kafi teiknar ekkert, en var í mynd botsins á gamla staðnum (ósæranlegur); botinn
  beið við tóma sprungu. Með Boga hélt hann sig 120–200 px frá fuglinum, oft utan ljóss.

Prófin festa lagfæringuna: staðurinn gleymist þegar botinn hefur verið þar (fjarlægð eftir
skrefi botsins), fugl í kafi er ekki í myndinni, Boginn skýtur fugla af stuttu færi og bíður
við varðstað sem sér sprungurnar, og tveir fuglar falla innan 30 s í alvöru herbergi.
"""

import math
import random

import pytest
from pygame.math import Vector2

from solhvorf import content
from solhvorf.config import FIXED_DT, TILE
from solhvorf.world.floor import T_CRACK

content.ensure_loaded()

STEPS_PER_S = int(round(1 / FIXED_DT))


def _cracks(floor, room):
    return [(x, y) for x, y in room.interior_tiles() if floor.tiles[y][x] == T_CRACK]


def _bird_fight(seed, skill):
    """Alvöru herbergi með sprungum á 1. hæð (fyrsta bardagaherbergið með minnst tveimur),
    bylgjunum hent og tveir Hverafuglar settir í sprunguna næst Sunnu og þá fjærstu;
    Bogi, engar flíkur. Skilar (sim, run, room, fuglar)."""
    from solhvorf.scenes.base import add_enemy, begin_fight
    from solhvorf.sim.harness import Sim
    sim = Sim(seed, "bogi", skill, garments="none", audio=False, veteran=True,
              metrics=False).setup()
    run = sim.run_state
    room = next(r for r in run.floor.rooms
                if r.type == "combat" and len(_cracks(run.floor, r)) >= 2)
    director = begin_fight(sim.game, run, room)
    for e in list(director.enemies):
        e.alive = False
    director.enemies = []
    run._flush_spawn_queue()
    run.enemies = [e for e in run.enemies if e.alive]
    p = run.player
    p.iframes_ms = 0.0
    p.hurt_ms = 0.0
    p.lantern.drain_mult = 1.0
    cs = sorted(_cracks(run.floor, room),
                key=lambda t: ((Vector2((t[0] + .5) * TILE, (t[1] + .5) * TILE) - p.pos)
                               .length(), t))
    birds = [add_enemy(run, "hverafugl", Vector2((t[0] + .5) * TILE, (t[1] + .5) * TILE),
                       room=room, director=director) for t in (cs[0], cs[-1])]
    assert all(b.crack is not None for b in birds)
    return sim, run, room, birds


def _fight_until_both_fall(seed, skill, secs=30):
    sim, run, room, birds = _bird_fight(seed, skill)
    steps = 0
    for _ in range(secs * STEPS_PER_S):
        if all(not b.alive or b.dead for b in birds) or not sim.step():
            break
        steps += 1
    bad = [v for v in sim.violations if v.startswith(("I07", "I17"))]
    alive = [b.hp for b in birds if b.alive and not b.dead]
    result = sim.result
    sim.finish()
    return steps, alive, bad, result


# ── Alvöru herbergi: tveir fuglar falla innan 30 s ──
@pytest.mark.parametrize("seed", [2, 3])
def test_beginner_bow_kills_two_hverafuglar_within_30s(seed):
    """Byrjandi með Boga (viðbragð 450 ms, miðskekkja 25°, ákvörðun á 250 ms fresti) fellir
    báða fuglana innan 30 s og engin 20 s líða án framvindu (I07). Áður dó Sunna í báðum
    uppsetningunum (fyrri fuglinn féll strax, hinn aldrei)."""
    steps, alive, bad, result = _fight_until_both_fall(seed, "byrjandi")
    assert not alive, (seed, alive, steps, result)
    assert steps < 30 * STEPS_PER_S
    assert not bad, bad


@pytest.mark.parametrize("skill", ["medal", "godur"])
def test_other_skills_bow_kill_two_hverafuglar_within_30s(skill):
    steps, alive, bad, result = _fight_until_both_fall(2, skill)
    assert not alive, (skill, alive, steps, result)
    assert not bad, bad


# ── Einingarnar ────────────────────────────────────
def test_reached_last_seen_spot_is_forgotten_in_chase_mode():
    """Síðast séður staður innan seen_reached_px er gleymdur í eltingarham (áður: hunsaður en
    geymdur, og botinn togaðist á milli hans og næsta markmiðs í 12 s)."""
    sim, run, room, birds = _bird_fight(2, "byrjandi")
    from solhvorf.sim.perception import snapshot
    b = sim.bot
    snap = snapshot(run, "byrjandi", memory=sim.memory, game=sim.game, step=0)
    b.nav.sync(snap, force=True)
    p = run.player
    near = (p.pos.x + b.seen_reached_px - 1.0, p.pos.y)
    b.last_seen = {("x", 1): (near[0], near[1], snap.time_s)}
    b._chase_goal(snap, [])
    assert ("x", 1) not in b.last_seen
    sim.finish()


def test_seen_reached_px_covers_half_a_decision_step():
    """Staður telst skoðaður innan hálfs skrefs botsins milli ákvarðana (+2 px), minnst 10 px:
    byrjandi 13,25 px (22,5 px á 250 ms), medal og godur 10 px (óbreytt)."""
    from solhvorf.sim import bot as bot_mod
    from solhvorf.sim.bot import Bot
    for skill in ("byrjandi", "medal", "godur"):
        b = Bot(skill, "bogi", random.Random(1))
        step_px = bot_mod.SPEED * b.replan_steps * FIXED_DT
        assert b.seen_reached_px == max(10.0, step_px / 2 + 2.0)
        assert b.seen_reached_px > step_px / 2
    assert Bot("byrjandi", "bogi", random.Random(1)).seen_reached_px == pytest.approx(13.25)


def test_diving_hverafugl_is_not_in_the_snapshot():
    """Hverafugl í kafi teiknar ekkert: hann er ekki í mynd botsins (áður: á gamla staðnum,
    ósæranlegur). Uppi er hann í myndinni (godur sér líka augu óupplýstra vera)."""
    from solhvorf.sim.perception import snapshot
    sim, run, room, birds = _bird_fight(2, "godur")
    bird = birds[0]
    assert run.floor.tile_at(bird.pos) in run.visible
    snap = snapshot(run, "godur", memory=sim.memory, game=sim.game, step=0)
    assert any(c.kind == "hverafugl" and math.hypot(c.x - bird.pos.x, c.y - bird.pos.y) < 1
               for c in snap.creatures)
    bird.fsm.set_state("under")
    assert bird.under
    snap = snapshot(run, "godur", memory=sim.memory, game=sim.game, step=1)
    assert not any(math.hypot(c.x - bird.pos.x, c.y - bird.pos.y) < 1 for c in snap.creatures)
    sim.finish()


def test_bow_band_against_hverafugl_is_short():
    """Boginn heldur sig quick_lo–quick_hi px frá Hverafugli (stutt skot hittir áður en hann
    stingur sér), en 120–200 px frá öðrum verum (óbreytt)."""
    from types import SimpleNamespace
    from solhvorf.sim.bot import Bot
    from solhvorf.sim.perception import Creature
    for skill in ("byrjandi", "medal", "godur"):
        b = Bot(skill, "bogi", random.Random(1))
        snap = SimpleNamespace(player=SimpleNamespace(lamp_radius=120.0))
        bird = Creature(1, "hverafugl", 0.0, 0.0, 0.0, 0.0, 5.0, False, "surface", 1.0, False,
                        False, 3, True, False, False)
        lo, hi = b._band(snap, bird)
        assert lo >= b.profile["quick_lo"] and hi == b.profile["quick_hi"]
        assert hi < b.profile["lo"]
        draugur = bird._replace(kind="draugur")
        lo2, hi2 = b._band(snap, draugur)
        assert hi2 >= 120.0


def test_watch_spot_sees_cracks_and_is_not_a_crack():
    """Varðstaður Bogans: þekktur gólfreitur herbergisins, ekki sprunga, með sjónlínu að
    minnst einni séðri sprungu innan QUICK_WATCH_REACH_PX."""
    from solhvorf.combat.collision import has_los
    from solhvorf.sim import bot as bot_mod
    from solhvorf.sim.perception import snapshot
    sim, run, room, birds = _bird_fight(3, "byrjandi")
    floor = run.floor
    floor.seen |= set(t for t in room.interior_tiles())
    b = sim.bot
    snap = snapshot(run, "byrjandi", memory=sim.memory, game=sim.game, step=0)
    b.nav.sync(snap, force=True)
    b._targets(snap)
    b.quick_room = snap.fight_room
    b.quick_spots = {birds[0].crack}
    spot = b._watch_spot(snap)
    assert spot is not None
    t = floor.tile_at(spot)
    assert room.contains_tile(*t) and floor.tiles[t[1]][t[0]] != T_CRACK
    assert not floor.is_wall(*t)
    cs = [((x + .5) * TILE, (y + .5) * TILE) for x, y in _cracks(floor, room)]
    assert any(math.hypot(cx - spot[0], cy - spot[1]) <= bot_mod.QUICK_WATCH_REACH_PX
               and has_los(floor.is_wall, spot, (cx, cy)) for cx, cy in cs)
    sim.finish()


# ── Runið sem féll í hliði bylgju 9 (um 2 s) ────────
def test_gate_run_7003_bow_beginner_veteran_has_no_violations():
    """balance gate bylgju 9, hópurinn veteran: seed 7003 · bogi · byrjandi · engar flíkur.
    Áður: I07 s3950 og I17 s3970 (herbergi 4 í 38,7 s)."""
    from solhvorf.sim.harness import run_one
    line = run_one(7003, "bogi", "byrjandi", garments="none", audio=False, veteran=True)
    assert line["invariants"] == 0, line["violations"]
    assert line["watchdog"] == 0
    assert line["result"] not in ("stuck", "error"), line.get("stuck_reason")
