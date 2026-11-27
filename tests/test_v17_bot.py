"""V17 · Heiðarlegur bot (`solhvorf/sim/`, `--play`): PLAN-V3.md kafli 6.3.

Botinn spilar raunverulega leikinn án teikningar (`Game.advance_logic`), les aðeins það sem
sést (`perception.snapshot`) og gefur aðeins inntak sem leikmaður gæti gefið. Prófin festa:
sömu atburðarás með og án teikningar, sömu línu í tveimur ferlum, skynjun sem sér aðeins það
sem sést, engin debug-köll né F-takka, bardaga og Bossa sem falla af damage botsins, og festu
sem er flokkuð sem möguleg villa í leiknum.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import config
from solhvorf.config import FIXED_DT, WEAPONS
from solhvorf.scenes.base import add_enemy, begin_fight, open_tile_center, put_player
from solhvorf.sim import perception
from solhvorf.sim.harness import Sim
from solhvorf.sim.play import exit_code, plan_runs, run_failed

ROOT = Path(__file__).resolve().parents[1]
STEPS_PER_S = int(round(1 / FIXED_DT))
FORBIDDEN_KEYS = {pygame.K_TAB} | {getattr(pygame, f"K_F{i}") for i in range(1, 16)}


def _combat_room(run, nth=0):
    return [r for r in run.floor.rooms if r.type == "combat"][nth]


def _start_fight(sim, room):
    """Uppsetning prófs (ekki botinn): Sunna inn í herbergið eftir raunverulegu leiðinni
    (hurðirnar læsast), bylgjunum hent og verum sem komu eytt; svo laus úr vernd senunnar."""
    game, run = sim.game, sim.run_state
    director = begin_fight(game, run, room)
    for e in list(director.enemies):
        e.alive = False
    director.enemies = []
    run._flush_spawn_queue()
    run.enemies = [e for e in run.enemies if e.alive]
    p = run.player
    p.iframes_ms = 0.0
    p.hurt_ms = 0.0
    p.lantern.drain_mult = 1.0
    return director


def _play(sim, steps):
    for _ in range(int(steps)):
        if not sim.step():
            break


# ── Teikning breytir engu ─────────────────────────
@pytest.mark.parametrize("start, biome, steps", [("hall", 1, 3000), ("run", 1, 6000)])
def test_advance_logic_matches_step_frame_with_bot(start, biome, steps):
    shas = []
    for draw in (False, True):
        sim = Sim(1000, "atgeir", "godur", biome=biome, start=start).setup()
        for _ in range(steps):
            if not sim.step(draw=draw):
                break
        shas.append((sim.steps, sim.events_sha1))
        sim.finish()
    assert shas[0] == shas[1]


# ── Endurtakanleiki milli ferla ───────────────────
_CHILD = (
    "import json, os, sys\n"
    "os.environ['SDL_VIDEODRIVER'] = 'dummy'\n"
    "os.environ['SDL_AUDIODRIVER'] = 'dummy'\n"
    "sys.path.insert(0, os.getcwd())\n"
    "from solhvorf.sim.harness import Sim\n"
    "line = Sim(1000, 'atgeir', 'godur', max_minutes=1.5).run()\n"
    "print('LINE ' + json.dumps(line, sort_keys=True))\n"
)


def _child_line(hashseed):
    env = dict(os.environ, PYTHONHASHSEED=str(hashseed), PYGAME_HIDE_SUPPORT_PROMPT="1")
    out = subprocess.run([sys.executable, "-c", _CHILD], cwd=ROOT, env=env, text=True,
                         capture_output=True, encoding="utf-8", timeout=600)
    assert out.returncode == 0, out.stderr[-2000:]
    line = next(ln for ln in out.stdout.splitlines() if ln.startswith("LINE "))
    data = json.loads(line[5:])
    data.pop("wall_s")
    return data


def test_same_run_same_line_in_two_processes():
    a = _child_line(1)
    b = _child_line(2)
    assert a == b
    assert a["steps"] > 0 and a["events_sha1"]


# ── Skynjunin sér aðeins það sem sést ─────────────
def _place(run, enemy_id, pos):
    e = run.spawn_enemy(enemy_id, pos)
    run._flush_spawn_queue()
    return e


def test_snapshot_shows_only_what_is_visible():
    sim = Sim(1000, "atgeir", "medal", biome=3).setup()
    game, run = sim.game, sim.run_state
    floor = run.floor
    p = run.player
    # Vera á tile sem Sunna sér ekki (annað herbergi, óséð)
    hidden_room = max((r for r in floor.rooms if r is not floor.start_room),
                      key=lambda r: (Vector2(r.center_px()) - p.pos).length())
    far = _place(run, "skoffin", open_tile_center(run, hidden_room.center_px(), hidden_room))
    assert floor.tile_at(far.pos) not in run.visible
    # Óupplýst vera á tile sem Sunna sér: aðeins augu
    from solhvorf.combat.collision import has_los
    cands = []
    for (tx, ty) in sorted(run.visible):
        c = Vector2((tx + 0.5) * 16, (ty + 0.5) * 16)
        d = (c - p.pos).length()
        if 140 <= d <= 185 and run._open_tiles(floor, [(tx, ty)]) \
                and has_los(floor.is_wall, p.pos, c):
            cands.append((d, (tx, ty), c))
    assert cands, "enginn séður reitur utan ljóss"
    dark = None
    for _d, tile, c in cands:
        dark = _place(run, "skoffin", c)
        game.advance_logic([])
        if not dark.lit and floor.tile_at(dark.pos) in run.visible:
            break
        dark.alive = False
        run._flush_spawn_queue()
        dark = None
    assert dark is not None, "fann enga óupplýsta veru í sjónlínu"
    mem = perception.Memory()

    def views(skill):
        snap = perception.snapshot(run, skill, memory=mem, game=game, step=1)
        return {c.key: c for c in snap.creatures}

    medal = views("medal")
    far_key, dark_key = mem.key(far), mem.key(dark)
    assert far_key not in medal
    assert dark_key in medal
    v = medal[dark_key]
    assert v.eyes_only and v.state == "" and v.hp_frac < 0 and v.vx == 0 and v.vy == 0
    beginner = views("byrjandi")
    assert dark_key not in beginner and far_key not in beginner
    good = views("godur")
    assert good[dark_key].eyes_only and far_key not in good
    # Upplýst vera sést öll
    lit = _place(run, "skoffin", open_tile_center(run, p.pos + Vector2(24, 0)))
    game.advance_logic([])
    if lit.lit:
        v = views("byrjandi")[mem.key(lit)]
        assert not v.eyes_only and v.state and v.hp_frac == pytest.approx(1.0)
    sim.finish()


# ── Ekkert svindl ─────────────────────────────────
def test_no_debug_calls_and_no_f_keys():
    assert config.DEBUG is False
    for kwargs, steps in (({"start": "hall"}, 1500), ({}, 3000)):
        sim = Sim(1000, "sax", "godur", **kwargs).setup()
        assert sim.debug_calls == 0
        _play(sim, steps)
        line = sim.finish()
        assert line["debug_calls"] == 0
        assert not FORBIDDEN_KEYS & set(sim.bot.keys.sent_codes)
        assert sim.bot.keys.sent_codes, "botinn ýtti aldrei á takka"
    # Talningin virkar: debug-kall eftir uppsetningu er talið
    sim = Sim(1000, "atgeir", "godur").setup()
    sim.run_state.debug_skip_room()
    assert sim.debug_calls >= 1
    sim.finish()
    assert run_failed(sim.line())


def test_game_never_imports_sim():
    code = ("import os, sys\nos.environ['SDL_VIDEODRIVER']='dummy'\n"
            "os.environ['SDL_AUDIODRIVER']='dummy'\nsys.path.insert(0, os.getcwd())\n"
            "import main, solhvorf.game, solhvorf.scenes\n"
            "print('SIM', any(m.startswith('solhvorf.sim') for m in sys.modules))\n")
    out = subprocess.run([sys.executable, "-c", code], cwd=ROOT, text=True,
                         capture_output=True, encoding="utf-8", timeout=300)
    assert out.returncode == 0, out.stderr[-2000:]
    assert "SIM False" in out.stdout


def test_main_play_dispatches_to_sim(monkeypatch):
    import main as main_mod
    import solhvorf.sim.play as play
    seen = []
    monkeypatch.setattr(play, "main", lambda argv: seen.append(list(argv)) or 7)
    assert main_mod.main(["--play", "3", "--skill", "godur"]) == 7
    assert seen == [["--play", "3", "--skill", "godur"]]


# ── Bardagi í alvöru herbergi ─────────────────────
@pytest.mark.parametrize("weapon", list(WEAPONS))
def test_each_weapon_clears_real_fight_room(weapon):
    sim = Sim(1000, weapon, "godur").setup()
    run = sim.run_state
    for _ in range(180 * STEPS_PER_S):
        if run.director.active or not sim.step():
            break
    assert run.director.active, "botinn fann ekkert bardagaherbergi"
    room = run.director.room
    hp0, step0 = run.player.hp, sim.steps
    while sim.steps - step0 < 60 * STEPS_PER_S and room.state != "cleared":
        if not sim.step():
            break
    assert room.state == "cleared", f"{weapon}: herbergið var ekki hreinsað á 60 s"
    assert hp0 - run.player.hp <= 3
    sim.finish()


def test_dodges_draugur_in_real_room():
    sim = Sim(1000, "atgeir", "godur").setup()
    run = sim.run_state
    room = _combat_room(run)
    director = _start_fight(sim, room)
    p = run.player
    add_enemy(run, "draugur", p.pos + Vector2(70, 0), room=room, director=director)
    hp0 = p.hp
    _play(sim, 20 * STEPS_PER_S)
    assert hp0 - run.player.hp <= 1
    assert sim.hp_lost <= 1
    sim.finish()


# ── Festa er grunuð villa í leiknum ──────────────
def _escaped_skotta(sim):
    run = sim.run_state
    room = _combat_room(run)
    director = _start_fight(sim, room)
    other = next(r for r in run.floor.rooms if r is not room and r.type != "boss")
    pos = open_tile_center(run, other.center_px(), other)
    sk = add_enemy(run, "skotta", pos, director=director)
    assert run.floor.room_at(sk.pos) is not room
    return room, sk


def test_escaped_creature_is_flagged():
    sim = Sim(1000, "atgeir", "godur", biome=2).setup()
    _escaped_skotta(sim)
    _play(sim, 40 * STEPS_PER_S)
    line = sim.finish()
    assert line["enemy_returned"] + line["watchdog"] >= 1
    assert line["invariants"] >= 1 and "I17" in line["invariant_ids"]
    assert exit_code([line]) == 1
    # Netið og varðhundurinn óvirk: festan er flokkuð
    sim = Sim(1000, "atgeir", "godur", biome=2).setup()
    run = sim.run_state
    run.confinement.update = lambda dt: None
    run.watchdog.update = lambda dt: None
    _escaped_skotta(sim)
    _play(sim, 75 * STEPS_PER_S)
    line = sim.finish()
    assert line["result"] == "stuck"
    assert line["stuck_reason"] == "vera_utan_herbergis"
    assert exit_code([line]) == 1


# ── Bossarnir falla af damage botsins í öllum fösum ──
@pytest.mark.slow
@pytest.mark.parametrize("biome", [1, 2, 3])
def test_bosses_all_phases_by_damage(biome):
    sim = Sim(1000, "atgeir", "godur", biome=biome, garments="all", start="hall",
              max_minutes=5).setup()
    boss_id = sim.run_state.ctx.biome.boss
    while sim.step():
        rec = sim.bosses.get(boss_id)
        if rec is not None and rec["defeated"]:
            break
    line = sim.finish()
    rec = line["bosses"][boss_id]
    assert rec["defeated"], line
    assert rec["phase_max"] == 3
    assert line["debug_calls"] == 0
    assert line["time_s"] <= 5 * 60


# ── --runs-per-weapon og --veteran ────────────────
def test_runs_per_weapon_and_veteran():
    runs = plan_runs(None, 2, ["atgeir", "sax"], ["godur"], 1000)
    assert len(runs) == 4
    by_weapon = {}
    for _k, seed, w, s in runs:
        by_weapon.setdefault(w, []).append(seed)
        assert s == "godur"
    assert by_weapon == {"atgeir": [1000, 1001], "sax": [1000, 1001]}
    assert len(plan_runs(10, 2, ["atgeir", "sax"], ["godur"], 1000)) == 4
    assert len(plan_runs(3, None, ["atgeir"], ["godur", "medal"], 1000)) == 3
    sim = Sim(1000, "atgeir", "godur", veteran=True).setup()
    assert sim.start_stats == (1, 1)
    history = sim.game.save_data["run_history"]
    assert history[-1]["result"] == "death" and history[-1]["biome_reached"] == 1
    assert sim.game.save_data["stats"]["runs_started"] == 2
    sim.finish()
    fresh = Sim(1000, "atgeir", "godur").setup()
    assert fresh.start_stats == (0, 0)
    fresh.finish()


def test_exit_code_rules():
    ok = {"weapon": "atgeir", "result": "victory", "invariants": 0, "watchdog": 0,
          "debug_calls": 0}
    assert exit_code([ok], min_wins=1) == 0
    assert exit_code([dict(ok, result="death")], min_wins=1) == 1
    assert exit_code([dict(ok, result="death")], min_wins=0) == 0
    for bad in ({"result": "stuck"}, {"result": "error"}, {"invariants": 1},
                {"watchdog": 1}, {"debug_calls": 1}):
        assert exit_code([dict(ok, **bad)]) == 1
