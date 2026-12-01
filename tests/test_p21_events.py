# tests/test_p21_events.py: fundir Fylgja og Óskasteinn og fylgjan (áfangi 2 · P21)
import math

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons, strings
from solhvorf.config import FIXED_DT, TILE, WORLD
from solhvorf.world import events as ev
from solhvorf.world.floor import T_FLOOR

SEED = WORLD["fallback_seed"]
C = ev.EVENTS_P21["companion"]


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def make_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def classes():
    from solhvorf.addons.events import EventsAddon
    from solhvorf.addons.fylgja import FylgjaAddon
    return [EventsAddon, FylgjaAddon]


def start(seed=SEED, biome=1, cls="default", **kw):
    from solhvorf.states.run import RunState
    game = make_game()
    game.stack.switch(RunState(game), seed=seed, biome_index=biome,
                      addon_classes=classes() if cls == "default" else cls, **kw)
    return game, game.stack.top


def step(game, n=1):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def key(game, name):
    from solhvorf.scenes.base import tap
    tap(game, name)


def steps_for(ms):
    return int(ms / 1000.0 / FIXED_DT) + 3


def encounter_props(run):
    from solhvorf.addons.events import EncounterProp
    return [p for p in run.props if isinstance(p, EncounterProp)]


def event_props(run):
    from solhvorf.addons.events import EventProp
    return [p for p in run.props if isinstance(p, EventProp)]


def ready(enc_id, silver=100, oil=50.0, hp_loss=0, seed=SEED):
    game, run = start(seed=seed)
    addon = run.addons.get("events")
    prop = addon.force_event(enc_id)
    assert prop is not None and prop.event_id == enc_id
    prop.room.state = "cleared"
    run.ctx.silver = silver
    p = run.player
    p.iframes_ms = 1e9
    p.lantern.drain_mult = 0.0
    lam = p.lantern
    if oil < lam.oil:
        lam.spend(lam.oil - oil, "debug")
    else:
        lam.gain(oil - lam.oil, "debug")
    p.hp = p.max_hp - hp_loss
    p.pos = prop.pos + Vector2(-10, 6)
    p.prev_pos = Vector2(p.pos)
    run._last_tile = None
    run._update_sight()
    return game, run, addon, prop


def _pickups(run):
    return [(p.kind, p.amount) for p in run.pickups if p.alive]


def _tile(pos):
    return int(pos[0] // TILE), int(pos[1] // TILE)


# ── Val og staðsetning ────────────────────────────
def test_addon_discovered_and_data():
    names = [addons.addon_name(c) for c in addons.discover()]
    assert "events" in names and "fylgja" in names
    assert ev.EVENT_IDS == tuple(ev.EVENTS["order"]) + tuple(ev.EVENTS["order_v39"])   # V39: 5 → 10
    assert set(ev.ENCOUNTER_IDS) == {"fylgja", "oskasteinn"}
    for eid in ev.ENCOUNTER_IDS:
        assert strings.PROMPTS[ev.PROMPT_KEYS[eid]] == ev.text(eid)["prompt"]
        assert strings.PROMPTS[ev.PROMPT_KEYS[eid]].startswith("[E] ")
    for name in ev.GRIDS_P21:
        assert name.startswith(("e_", "f_"))
        grid = ev.GRIDS_P21[name]["grid"]
        assert len({len(r) for r in grid}) == 1


def test_both_encounters_appear_over_300_seeds_once_per_run():
    seen = set()
    for seed in range(300):
        plan = ev.encounter_plan(seed)
        assert len(set(plan.values())) == len(plan)          # hver mest einu sinni
        for n in (1, 2, 3):
            enc = ev.pick_encounter(seed, n)
            assert enc == plan.get(n)
            if enc is not None:
                seen.add(enc)
    assert seen == set(ev.ENCOUNTER_IDS)
    rate = sum(ev.pick_encounter(s, 1) is not None for s in range(400)) / 400
    assert abs(rate - ev.EVENTS_P21["encounter_chance"]) <= 0.08


@pytest.mark.parametrize("seed", (SEED, 7, 4242, 11, 12, 13))
@pytest.mark.parametrize("biome", (1, 2, 3))
def test_encounter_placement_rules(seed, biome):
    from solhvorf.entities.props import Chest, Npc, RuneStone, Stairs
    game, run = start(seed=seed, biome=biome)
    addon = run.addons.get("events")
    if addon.encounter is None:
        addon.force_encounter("oskasteinn")
    enc = encounter_props(run)
    assert len(enc) == 1 and len(event_props(run)) == 1
    for cls in (Chest, RuneStone, Npc):
        assert len([p for p in run.props if isinstance(p, cls)]) == 1
    assert not any(isinstance(p, Stairs) for p in run.props)
    prop = enc[0]
    floor = run.floor
    room = floor.room_at(prop.pos)
    assert room is prop.room and room.type == "combat"
    assert room is not addon.prop.room
    tx, ty = _tile(prop.pos)
    assert floor.tiles[ty][tx] == T_FLOOR
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            assert floor.is_floor_tile(tx + dx, ty + dy)
    near = set()
    for r in floor.rooms:
        for door in r.doors:
            near.update(tuple(t) for t in door)
        near.update(tuple(t) for t in r.braziers)
    near.update(tuple(t) for t in floor.barrels)
    near.update(_tile(p.pos) for p in run.props if p is not prop and hasattr(p, "pos")
                and not hasattr(p, "tiles"))
    for bx, by in near:
        assert max(abs(bx - tx), abs(by - ty)) >= 2, (bx, by)
    game.close()


def test_natural_encounter_on_floor_and_rng_untouched():
    found = None
    for seed in range(40):
        if ev.pick_encounter(seed, 1) is not None:
            found = seed
            break
    assert found is not None
    _, plain = start(seed=found, cls=())
    _, with_ev = start(seed=found)
    assert plain.rng.getstate() == with_ev.rng.getstate()
    enc = encounter_props(with_ev)
    assert len(enc) == 1 and enc[0].event_id == ev.pick_encounter(found, 1)
    for run in (plain, with_ev):
        run.ctx.next_biome()
        run.load_floor()
    assert plain.rng.getstate() == with_ev.rng.getstate()
    # Sama seed: sami fundur á sama stað.
    _, again = start(seed=found)
    assert [tuple(p.pos) for p in encounter_props(again)] == [tuple(p.pos) for p in enc]


def test_no_encounter_in_test_room():
    game, run = start(test_room=True)
    assert run.props == []
    assert run.addons.get("events").force_encounter("fylgja") is None


def test_inactive_until_cleared_then_panel():
    from solhvorf.states.event import EventState
    game, run, addon, prop = ready("oskasteinn")
    prop.room.state = "active"
    step(game, 2)
    assert prop.prompt_key is None
    prop.room.state = "cleared"
    run.player.pos = prop.pos + Vector2(-10, 6)
    run.player.prev_pos = Vector2(run.player.pos)
    step(game, 2)
    assert run.player.target_prop is prop
    assert run._prompt_text() == ev.text("oskasteinn")["prompt"]
    key(game, "e")
    top = game.stack.top
    assert isinstance(top, EventState) and top.prop is prop and top.event_id == "oskasteinn"


# ── Fylgja: kostirnir ─────────────────────────────
def test_fylgja_hand_follows_this_floor_only():
    game, run, addon, prop = ready("fylgja", silver=5)
    fyl = run.addons.get("fylgja")
    assert not fyl.active
    out = addon.choose("hand", prop)
    assert out is not None and run.ctx.silver == 5
    assert fyl.active and fyl.scope == "floor"
    assert prop.used and prop.prompt_key is None
    assert addon.choose("bite", prop) is None
    step(game, 10)
    run.ctx.next_biome()
    run.load_floor()
    assert not fyl.active


def test_fylgja_bite_costs_10_and_follows_whole_run():
    cost = ev.EVENTS_P21["fylgja"]["bite"]["cost_silver"]
    assert cost == 10
    game, run, addon, prop = ready("fylgja", silver=25)
    fyl = run.addons.get("fylgja")
    addon.choose("bite", prop)
    assert run.ctx.silver == 25 - cost
    assert fyl.scope == "run"
    run.ctx.next_biome()
    run.load_floor()
    assert fyl.active
    assert (fyl.pos - run.player.pos).length() < 1e-6
    step(game, 5)
    # Nýtt run: engin fylgja.
    from solhvorf.states.run import RunState
    run2 = RunState(game)
    game.stack.switch(run2, seed=SEED, biome_index=1, addon_classes=classes())
    assert not run2.addons.get("fylgja").active


def test_fylgja_bite_unaffordable_and_leave():
    game, run, addon, prop = ready("fylgja", silver=9)
    assert not addon.can_choose("bite", prop)
    assert addon.can_choose("hand", prop) and addon.can_choose("leave", prop)
    addon.choose("leave", prop)
    fyl = run.addons.get("fylgja")
    assert not fyl.active and run.ctx.silver == 9
    step(game, steps_for(1000))
    assert prop.hidden


def _summoned(seed=SEED, oil=60.0):
    game, run, addon, prop = ready("fylgja", oil=oil)
    addon.choose("hand", prop)
    return game, run, run.addons.get("fylgja")


def test_fylgja_not_enemy_no_collision_no_light():
    game, run, fyl = _summoned()
    p = run.player
    p.pos = Vector2(fyl.pos) + Vector2(40, 0)
    p.prev_pos = Vector2(p.pos)
    step(game, 30)
    assert fyl not in run.enemies and fyl not in run.entities and fyl not in run.props
    # Sunna gengur í gegnum stað hennar.
    fyl.scope = "run"
    target = Vector2(fyl.pos)
    p.pos = target + Vector2(-6, 0)
    p.prev_pos = Vector2(p.pos)
    fyl.pos = Vector2(target)
    from solhvorf.scenes.base import key_down, key_up
    key_down(game, "d")
    step(game, 12)
    key_up(game, "d")
    assert p.pos.x > target.x + 6
    hp = p.hp
    assert hp == p.max_hp
    # Ljósið: is_lit eins með og án fylgju.
    lm = run.lightmap
    pts = [Vector2(fyl.pos) + Vector2(dx, dy) for dx in range(-60, 61, 12)
           for dy in range(-60, 61, 12)]
    with_f = [lm.is_lit(q) for q in pts]
    fyl.scope = None
    step(game, 1)
    fyl.scope = "run"
    without = [lm.is_lit(q) for q in pts]
    assert with_f == without


def test_fylgja_enemy_walks_through_her():
    game, run, fyl = _summoned()
    from solhvorf.scenes.base import add_enemy
    e = add_enemy(run, "draugur", Vector2(fyl.pos) + Vector2(30, 0))
    e.fsm.set_state("chase")
    fyl.pos = (e.pos + run.player.pos) / 2
    before = len(run.enemies)
    step(game, 30)
    assert len(run.enemies) == before
    assert all(getattr(x, "enemy_id", None) != "fylgja" for x in run.enemies)


def test_fylgja_follows_trail_and_sits():
    game, run, fyl = _summoned()
    p = run.player
    fyl.pos = Vector2(p.pos)
    from solhvorf.scenes.base import key_down, key_up
    key_down(game, "d")
    step(game, 60)
    key_up(game, "d")
    d = (p.pos - fyl.pos).length()
    assert d <= C["follow_dist"] + 8
    assert fyl.state in ("trot", "alert", "hiss")
    step(game, 60)
    assert fyl.state in ("sit", "alert", "hiss")


# ── Viðvörunin ────────────────────────────────────
def _warn_setup(offsets, lit=False):
    game, run, fyl = _summoned()
    from solhvorf.scenes.base import add_enemy
    fyl.pos = Vector2(run.player.pos) + Vector2(-16, 0)
    enemies = []
    for off in offsets:
        e = add_enemy(run, "draugur", fyl.pos + Vector2(off))
        e.fsm.set_state("idle")
        enemies.append(e)
    return game, run, fyl, enemies


def _freeze(run, fyl, enemies, offsets, lit):
    for e, off in zip(enemies, offsets):
        e.pos = fyl.pos + Vector2(off)
        e.prev_pos = Vector2(e.pos)
        e.lit = lit
    fyl.update(FIXED_DT)
    for e in enemies:
        e.lit = lit


def _draw_layers(run, fyl):
    cam = (round(fyl.pos.x) - 320, round(fyl.pos.y) - 180)
    over = pygame.Surface((640, 360))
    emi = pygame.Surface((640, 360))
    over.fill((0, 0, 0))
    emi.fill((0, 0, 0))
    fyl.draw_over(over, cam, 1.0)
    fyl.draw_emissive(emi, cam, 1.0)
    return cam, over, emi


def _lit_pixels(surf):
    w, h = surf.get_size()
    return [(x, y) for y in range(h) for x in range(w) if surf.get_at((x, y))[:3] != (0, 0, 0)]


@pytest.mark.parametrize("off", ((80, 0), (-60, 50), (0, -100), (70, 70)))
def test_pointer_toward_unlit_enemy_and_nothing_near_it(off):
    game, run, fyl, (e,) = _warn_setup([off])
    p = run.player
    p.pos = fyl.pos + Vector2(16, 0)
    _freeze(run, fyl, [e], [off], lit=False)
    assert fyl.target is e and fyl.state == "alert"
    pts = fyl.pointer_pixels()
    assert 5 <= len(pts) <= 7                     # lítil ör (samsetning bylgju 5)
    o = fyl.origin()
    want = math.degrees(math.atan2(e.pos.y - o.y, e.pos.x - o.x))
    for x, y in pts:
        v = Vector2(x + 0.5, y + 0.5) - o
        assert abs(v.length() - C["pointer_dist"]) <= 2.5
        diff = (math.degrees(math.atan2(v.y, v.x)) - want + 180) % 360 - 180
        assert abs(diff) <= 20
    cam, over, emi = _draw_layers(run, fyl)
    for x, y in pts:
        assert emi.get_at((round(x - cam[0]), round(y - cam[1])))[:3] != (0, 0, 0)
    # Daufur bjarmi (1 px) kringum örina: dekkri en örin, snertir hana.
    glow = fyl.pointer_glow_pixels()
    assert glow and not set(glow) & set(pts)
    tip = sum(emi.get_at((round(pts[0][0] - cam[0]), round(pts[0][1] - cam[1])))[:3])
    for x, y in glow:
        assert any(max(abs(x - a), abs(y - b)) == 1 for a, b in pts)
        c = emi.get_at((round(x - cam[0]), round(y - cam[1])))[:3]
        assert c != (0, 0, 0) and sum(c) < tip
    ex, ey = e.pos.x - cam[0], e.pos.y - cam[1]
    for surf in (over, emi):
        for x, y in _lit_pixels(surf):
            assert math.hypot(x + 0.5 - ex, y + 0.5 - ey) > C["pointer_clear"], (x, y)


def test_pointer_arrow_pulses_and_clears_close_enemy():
    """Örin og bjarminn púlsa; óvinur nærri: örin styttist eða hverfur, aldrei innan clear."""
    off = (60, 0)
    game, run, fyl, (e,) = _warn_setup([off])
    _freeze(run, fyl, [e], [off], lit=False)
    sums = set()
    for i in range(12):
        fyl.t = i * 0.075
        cam, over, emi = _draw_layers(run, fyl)
        sums.add(sum(sum(emi.get_at((round(x - cam[0]), round(y - cam[1])))[:3])
                     for x, y in fyl.pointer_glow_pixels()))
    assert len(sums) >= 3
    for dx in range(14, 40, 2):
        _freeze(run, fyl, [e], [(dx, 0)], lit=False)
        pts = fyl.pointer_pixels()
        for x, y in pts + fyl.pointer_glow_pixels(pts):
            d = math.hypot(x + 0.5 - e.pos.x, y + 0.5 - e.pos.y)
            assert d > C["pointer_clear"], (dx, x, y)


def test_no_pointer_for_lit_or_far_enemy():
    off = (60, 0)
    game, run, fyl, (e,) = _warn_setup([off])
    _freeze(run, fyl, [e], [off], lit=True)
    assert fyl.target is None and fyl.pointer_pixels() == []
    assert fyl.state != "alert"
    far = (C["warn_range"] + 20, 0)
    _freeze(run, fyl, [e], [far], lit=False)
    assert fyl.target is None and fyl.pointer_pixels() == []


def test_two_enemies_points_at_nearest():
    offs = [(110, 0), (-70, 10)]
    game, run, fyl, (a, b) = _warn_setup(offs)
    _freeze(run, fyl, [a, b], offs, lit=False)
    assert fyl.target is b
    x, y = fyl.pointer_pixels()[len(fyl.pointer_pixels()) // 2]
    assert x < fyl.pos.x
    assert fyl.facing == -1


def test_pointer_does_not_reveal_distance():
    """Neistinn er jafn langur, jafn langt frá og púlsar eins, nærri og fjarri."""
    def measure(off):
        _freeze(run, fyl, [e], [off], lit=False)
        o = fyl.origin()
        pts = fyl.pointer_pixels()
        dists = sorted((Vector2(x + 0.5, y + 0.5) - o).length() for x, y in pts)
        return len(pts), dists, fyl.spark_level()

    game, run, fyl, (e,) = _warn_setup([(40, 0)])
    n1, d1, lv1 = measure((40, 0))
    n2, d2, lv2 = measure((120, 0))
    assert n1 == n2
    for a, b in zip(d1, d2):
        assert abs(a - b) <= 1.5
    assert lv1 == pytest.approx(lv2)


def test_hiss_when_shadow_near():
    game, run, fyl = _summoned()
    run._shadow_ms = 0.0
    fyl.update(FIXED_DT)
    assert fyl.hissing and fyl.state == "hiss"
    assert fyl.frame()[0] == "f_tofa_hvaes"


def test_waits_at_gate_in_boss_fight():
    game, run, fyl = _summoned()
    if not run.boss_gates:
        pytest.skip("engin Boss-hlið")
    run.ctx.boss_fight = True
    for _ in range(steps_for(4000)):
        fyl.update(FIXED_DT)
    gate = run.boss_gates[0].pos
    assert (fyl.pos - gate).length() <= C["gate_px"] + 2
    assert fyl.target is None and fyl.pointer_pixels() == []
    run.ctx.boss_fight = False


def test_fylgja_cost_per_frame():
    import time
    game, run, fyl, enemies = _warn_setup([(80, 0), (-60, 30), (20, -90)])
    surf = pygame.Surface((640, 360))
    cam = run.camera.offset()
    fyl.update(FIXED_DT)
    t0 = time.perf_counter()
    n = 400
    for _ in range(n):
        fyl.update(FIXED_DT)
        fyl.draw_over(surf, cam, 1.0)
        fyl.draw_emissive(surf, cam, 1.0)
    assert (time.perf_counter() - t0) / n < 0.0005


# ── Óskasteinn ────────────────────────────────────
def test_oskasteinn_light():
    cfg = ev.EVENTS_P21["oskasteinn"]
    game, run, addon, prop = ready("oskasteinn", silver=3, oil=20.0, hp_loss=2)
    hp = run.player.hp
    out = addon.choose("light", prop)
    assert out["n"] == cfg["light"]["oil"] == 60
    assert run.player.lantern.oil == pytest.approx(80.0)
    assert run.player.hp == hp and run.ctx.silver == 3 and _pickups(run) == []
    for opt in ev.options("oskasteinn"):
        assert addon.choose(opt, prop) is None                # aðeins ein ósk
    assert prop.used and prop.prompt_key is None


def test_oskasteinn_life_and_grey_at_full():
    game, run, addon, prop = ready("oskasteinn", hp_loss=0)
    assert not addon.can_choose("life", prop)
    assert addon.choose("life", prop) is None and not prop.used
    assert addon.can_choose("light", prop) and addon.can_choose("wealth", prop)
    game, run, addon, prop = ready("oskasteinn", hp_loss=3, oil=40.0)
    hp = run.player.hp
    addon.choose("life", prop)
    assert run.player.hp == hp + 2
    assert run.player.lantern.oil == pytest.approx(40.0) and _pickups(run) == []


def test_oskasteinn_wealth_pickup_at_feet():
    game, run, addon, prop = ready("oskasteinn", silver=4, oil=40.0)
    addon.choose("wealth", prop)
    assert _pickups(run) == [("silver", 35)]
    pk = [p for p in run.pickups if p.alive][0]
    assert (pk.pos - run.player.pos).length() <= 10
    assert run.ctx.silver == 4
    assert run.player.lantern.oil == pytest.approx(40.0)


def test_oskasteinn_stone_crumbles():
    from solhvorf.addons.events import layers
    game, run, addon, prop = ready("oskasteinn")
    addon.choose("light", prop)
    names = [n for n, _, _ in layers("oskasteinn", 1.0, "spent")]
    assert names == ["e_oskasteinn_tomt"]
    step(game, 5)
    surf = pygame.Surface((640, 360))
    prop.draw(surf, run.camera.offset(), 1.0)


# ── Spjaldið ──────────────────────────────────────
@pytest.mark.parametrize("enc", ("fylgja", "oskasteinn"))
def test_panel_pop_anytime(enc):
    from solhvorf.states.event import EventState
    game, run, addon, prop = ready(enc, silver=30, hp_loss=2)
    key(game, "e")
    st = game.stack.top
    assert isinstance(st, EventState)
    game.stack.pop()
    assert game.stack.top is run and not prop.used
    step(game, 2)
    key(game, "e")
    st = game.stack.top
    assert isinstance(st, EventState)
    key(game, "1")
    assert st.outcome is not None and prop.used
    game.stack.pop()
    st.exit()
    assert game.stack.top is run
    step(game, 5)
    if enc == "oskasteinn":
        assert run.player.lantern.oil > 50.0
    else:
        assert run.addons.get("fylgja").active
    key(game, "e")
    assert game.stack.top is run


@pytest.mark.parametrize("enc", ("fylgja", "oskasteinn"))
def test_panel_draws_and_disabled_options(enc):
    from solhvorf.states.event import EventState
    game, run, addon, prop = ready(enc, silver=0, hp_loss=0)
    key(game, "e")
    st = game.stack.top
    assert isinstance(st, EventState)
    step(game, 3)
    surf = pygame.Surface((1280, 720))
    st.draw(surf, 1.0)
    disabled = [st.options[i] for i in range(len(st.options)) if not st.enabled(i)]
    assert disabled == (["bite"] if enc == "fylgja" else ["life"])
    i = next(i for i in range(len(st.options)) if st.enabled(i))
    st.choose(i)
    for _ in range(steps_for(1000)):
        st.update(FIXED_DT)
    st.draw(surf, 1.0)
    assert st.result_line()
    game.close()


def test_texts_fit_panel():
    from solhvorf.render.assets import AssetFactory
    from solhvorf.states import event as es
    from solhvorf.states.rune_choice import wrap_text
    assets = AssetFactory()
    for eid in ev.ENCOUNTER_IDS:
        txt = ev.text(eid)
        assert set(txt["options"]) == set(ev.options(eid))
        assert assets.font(es.TITLE_SIZE).size(txt["title"].upper())[0] <= es.PANEL.w
        font = assets.font(es.LORE_SIZE)
        lines = es.lore_lines(font, eid)
        assert 2 <= len(lines) <= 5
        for line, y in lines:
            assert font.size(line)[0] <= es.TEXT_W
            assert y + es.LORE_LINE_H <= es.DIVIDER_Y
        for opt in ev.options(eid):
            r = es.option_rect(0)
            label_w = assets.font(es.OPT_LABEL_SIZE).size(txt["options"][opt])[0]
            cost = ev.option_cost_text(eid, opt)
            cost_w = assets.font(es.OPT_COST_SIZE).size(cost)[0] + 24 if cost else 0
            assert es.OPT_PAD * 3 + es.OPT_BADGE + label_w + 16 + cost_w <= r.w
        rfont = assets.font(es.RESULT_SIZE)
        for res in txt["results"]:
            out = {"event": eid, "result": res, "n": 99}
            lines = wrap_text(rfont, ev.result_text(out), es.RESULT_RECT.w - 2 * es.OPT_PAD - 4)
            assert len(lines) * es.RESULT_LINE_H <= es.RESULT_RECT.h - 16
    for text in ev.EVENT_TEXT_P21["banners"].values():
        assert assets.font(44).size(text)[0] < 1200


def test_no_icelandic_literals_in_fylgja_code():
    import ast
    import inspect
    from solhvorf.addons import fylgja
    special = set("áðéíóúýþæöÁÐÉÍÓÚÝÞÆÖ")
    tree = ast.parse(inspect.getsource(fylgja))
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                docs.add(id(first.value))
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            assert not (set(node.value) & special), node.value


# ── Smoke ─────────────────────────────────────────
@pytest.mark.slow
def test_smoke_6000():
    from solhvorf.game import Game
    assert Game(headless=True).run(smoke_steps=6000) == 0
