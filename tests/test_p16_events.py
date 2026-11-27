# tests/test_p16_events.py: atburðir úr þjóðtrú (áfangi 2 · P16)
import random

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons, strings
from solhvorf.config import FIXED_DT, TILE, WORLD
from solhvorf.world import events as ev
from solhvorf.world.floor import T_FLOOR
from solhvorf.world.generator import FloorGenerator

SEEDS = (WORLD["fallback_seed"], 7, 4242)


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def make_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def start(seed=WORLD["fallback_seed"], biome=1, classes=None, **kw):
    from solhvorf.states.run import RunState
    game = make_game()
    game.stack.switch(RunState(game), seed=seed, biome_index=biome, addon_classes=classes, **kw)
    return game, game.stack.top


def event_classes():
    from solhvorf.addons.events import EventsAddon
    return [EventsAddon]


def event_props(run):
    from solhvorf.addons.events import EventProp
    return [p for p in run.props if isinstance(p, EventProp)]


def step(game, n=1, events=None):
    for i in range(n):
        game.step_frame(FIXED_DT, list(events) if (events and i == 0) else [])


def key(game, name):
    from solhvorf.scenes.base import tap
    tap(game, name)


def steps_for(ms):
    return int(ms / 1000.0 / FIXED_DT) + 3


class FixedRng(random.Random):
    """Slembiröð sem gefur fyrirfram ákveðin gildi (fyrir einstaka útkomu)."""

    def __init__(self, choice=None, rnd=0.0, randint=None):
        super().__init__(0)
        self._choice, self._rnd, self._randint = choice, rnd, randint

    def choice(self, seq):
        if self._choice is not None and self._choice in seq:
            return self._choice
        return seq[0]

    def random(self):
        return self._rnd

    def randint(self, a, b):
        return a if self._randint is None else self._randint


def ready(event_id, silver=100, oil=50.0, hp_loss=0, seed=WORLD["fallback_seed"]):
    """Run með atburðinum event_id, herbergið hreinsað, Sunna við hlutinn."""
    game, run = start(seed=seed, classes=event_classes())
    addon = run.addons.get("events")
    prop = addon.force_event(event_id)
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


# ── Viðbótin og staðsetning ───────────────────────
def test_addon_is_discovered():
    names = [addons.addon_name(c) for c in addons.discover()]
    assert "events" in names


def _tile(pos):
    return int(pos[0] // TILE), int(pos[1] // TILE)


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("biome", (1, 2, 3))
def test_one_event_per_floor_in_combat_room_on_free_floor(seed, biome):
    from solhvorf.entities.props import Chest, Npc, RuneStone, Stairs
    game, run = start(seed=seed, biome=biome)
    props = event_props(run)
    assert len(props) == 1
    prop = props[0]
    assert not isinstance(prop, (Chest, RuneStone, Npc, Stairs))
    floor = run.floor
    tx, ty = _tile(prop.pos)
    room = floor.room_at(prop.pos)
    assert room is prop.room and room.type == "combat"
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
    assert prop in run.entities
    game.close()


def test_same_seed_same_event_and_spot():
    a = [(p.event_id, tuple(p.pos)) for p in event_props(start(seed=99)[1])]
    b = [(p.event_id, tuple(p.pos)) for p in event_props(start(seed=99)[1])]
    assert a == b and len(a) == 1


def test_find_spot_pure_and_repeatable():
    for seed in (1, 2, 3, 5, 8):
        for biome in (1, 2, 3):
            floor = FloorGenerator().generate(seed, biome)
            s1 = ev.find_spot(floor, seed, biome)
            s2 = ev.find_spot(floor, seed, biome)
            assert s1 is not None and s1[1] == s2[1] and s1[0] is s2[0]
            assert s1[0].type == "combat"


def test_all_five_events_over_200_seeds_and_no_repeat_in_run():
    seen = {ev.pick_event(seed, 1) for seed in range(200)}
    assert seen == set(ev.EVENT_IDS)
    for seed in range(50):
        run_events = [ev.pick_event(seed, n) for n in (1, 2, 3)]
        assert len(set(run_events)) == 3


def test_no_event_in_test_room():
    game, run = start(test_room=True)
    assert event_props(run) == []
    assert run.props == []


def test_run_rng_untouched_and_special_props_unchanged():
    from solhvorf.entities.props import Chest, Npc, RuneStone, Stairs
    for seed in SEEDS:
        _, plain = start(seed=seed, classes=())
        _, with_ev = start(seed=seed, classes=event_classes())
        assert plain.rng.getstate() == with_ev.rng.getstate()
        assert len(event_props(with_ev)) == 1
        for cls in (Chest, RuneStone, Npc):
            assert len([p for p in with_ev.props if isinstance(p, cls)]) == 1
        assert not any(isinstance(p, Stairs) for p in with_ev.props)
        # Næsta hæð: sama slembiröð með og án viðbótar.
        plain.ctx.next_biome()
        plain.load_floor()
        with_ev.ctx.next_biome()
        with_ev.load_floor()
        assert plain.rng.getstate() == with_ev.rng.getstate()
        assert len(event_props(with_ev)) == 1


# ── Hluturinn og spjaldið ─────────────────────────
def test_inactive_until_cleared_then_prompt_and_e_opens_panel():
    from solhvorf.states.event import EventState
    game, run = start(classes=event_classes())
    addon = run.addons.get("events")
    prop = addon.prop
    p = run.player
    p.iframes_ms = 1e9
    p.pos = prop.pos + Vector2(-10, 6)
    p.prev_pos = Vector2(p.pos)
    assert prop.room.state != "cleared"
    step(game, 2)
    assert prop.prompt_key is None
    assert p.target_prop is not prop
    key(game, "e")
    assert game.stack.top is run
    prop.room.state = "cleared"
    p.pos = prop.pos + Vector2(-10, 6)
    p.prev_pos = Vector2(p.pos)
    step(game, 2)
    assert p.target_prop is prop
    assert run._prompt_text() == ev.EVENT_TEXT[prop.event_id]["prompt"]
    key(game, "e")
    top = game.stack.top
    assert isinstance(top, EventState) and top.is_overlay
    t0 = run.time_s
    pos0 = Vector2(p.pos)
    step(game, 30)
    assert run.time_s == t0 and p.pos == pos0


def test_prompt_keys_registered():
    for eid in ev.EVENT_IDS:
        k = ev.PROMPT_KEYS[eid]
        assert strings.PROMPTS[k] == ev.EVENT_TEXT[eid]["prompt"]
        assert strings.PROMPTS[k].startswith("[E] ")


# ── Áhrif hvers kosts ─────────────────────────────
def _pickups(run):
    return [(p.kind, p.amount) for p in run.pickups if p.alive]


@pytest.mark.parametrize("blessing", ("heal", "oil", "light"))
def test_alfasteinn_offer_blessings(blessing):
    cfg = ev.EVENTS["alfasteinn"]["offer"]
    game, run, addon, prop = ready("alfasteinn", silver=40, oil=40.0, hp_loss=4)
    addon.rng = FixedRng(choice=blessing)
    hp0, oil0 = run.player.hp, run.player.lantern.oil
    base_bonus = run.stat("damage_bonus", 0.0)
    out = addon.choose("offer")
    assert out["result"] == f"offer_{blessing}"
    assert run.ctx.silver == 40 - cfg["cost_silver"]
    if blessing == "heal":
        assert run.player.hp == hp0 + cfg["heal"]
    else:
        assert run.player.hp == hp0
    if blessing == "oil":
        assert run.player.lantern.oil == pytest.approx(oil0 + cfg["oil"])
    else:
        assert run.player.lantern.oil == pytest.approx(oil0)
    bonus = run.stat("damage_bonus", 0.0)
    if blessing == "light":
        assert bonus == pytest.approx(base_bonus + cfg["damage_bonus"])
        run.ctx.next_biome()
        run.load_floor()
        assert run.stat("damage_bonus", 0.0) == pytest.approx(base_bonus)
    else:
        assert bonus == pytest.approx(base_bonus)
        assert addon.choose("offer") is None          # gerist einu sinni
        assert prop.prompt_key is None


def test_alfasteinn_knock_curse_with_warning():
    cfg = ev.EVENTS["alfasteinn"]["knock"]
    game, run, addon, prop = ready("alfasteinn", silver=5, oil=60.0)
    n0 = len(run.enemies)
    addon.choose("knock")
    assert run.ctx.silver == 5
    assert run.player.lantern.oil == pytest.approx(60.0 - cfg["lose_oil"])
    assert len(addon.pending) == cfg["count"]
    step(game, 3)
    assert len(run.enemies) == n0                    # viðvörun fyrst
    step(game, steps_for(ev.EVENTS["spawn_warn_ms"] + ev.EVENTS["spawn_stagger_ms"] * 2))
    new = [e for e in run.enemies if e.enemy_id == cfg["spawn"]]
    assert len(new) == cfg["count"]
    assert addon.pending == []


@pytest.mark.parametrize("wake", (True, False))
def test_haugaeldur_dig(wake):
    from solhvorf.entities.enemies import ENEMY_CLASSES
    cfg = ev.EVENTS["haugaeldur"]["dig"]
    game, run, addon, prop = ready("haugaeldur", silver=3)
    addon.rng = FixedRng(rnd=0.0 if wake else 0.99, randint=37)
    out = addon.choose("dig")
    assert run.ctx.silver == 3
    assert ("silver", 37) in _pickups(run)
    assert out["dig_ms"] == cfg["dig_ms"]
    step(game, steps_for(ev.EVENTS["spawn_warn_ms"]))
    risen = [e for e in run.enemies if e.enemy_id in ("haugbui", "draugur")]
    if wake:
        assert len(risen) == 1
        e = risen[0]
        if "haugbui" in ENEMY_CLASSES:
            assert e.enemy_id == "haugbui"
        else:
            assert e.enemy_id == "draugur" and e.elite
    else:
        assert risen == []


def test_haugaeldur_douse_costs_oil_and_gives_silver():
    cfg = ev.EVENTS["haugaeldur"]["douse"]
    game, run, addon, prop = ready("haugaeldur", silver=0, oil=30.0)
    addon.choose("douse")
    assert run.player.lantern.oil == pytest.approx(30.0 - cfg["cost_oil"])
    assert ("silver", cfg["silver"]) in _pickups(run)
    step(game, steps_for(ev.EVENTS["spawn_warn_ms"]))
    assert addon.pending == []


def test_haugaeldur_douse_unaffordable_without_oil():
    game, run, addon, prop = ready("haugaeldur", silver=0, oil=5.0)
    assert not addon.can_choose("douse")
    assert addon.choose("douse") is None
    assert not prop.used
    assert addon.can_choose("dig") and addon.can_choose("leave")


def test_krummi_feed_reveals_map_and_rewards_next_cleared_room():
    cfg = ev.EVENTS["krummi"]["feed"]
    game, run, addon, prop = ready("krummi", silver=20)
    addon.rng = FixedRng(randint=24)
    assert not run.reveal_map
    addon.choose("feed")
    assert run.ctx.silver == 20 - cfg["cost_silver"]
    assert run.map_reveal
    assert ("silver", 24) not in _pickups(run)
    run._emit("room_cleared", index=0, seals=1)
    game.events.flush()
    assert ("silver", 24) in _pickups(run)
    assert addon.crow_reward == 0
    run._emit("room_cleared", index=1, seals=2)
    game.events.flush()
    assert _pickups(run).count(("silver", 24)) == 1
    run.ctx.next_biome()
    run.load_floor()
    assert not run.reveal_map                         # aðeins þessi hæð


def test_krummi_feed_keeps_wayfinder_reveal():
    game, run, addon, prop = ready("krummi", silver=20)
    run.take_rune("vegvisir")
    addon.choose("feed")
    run.ctx.next_biome()
    run.load_floor()
    assert run.reveal_map


def test_krummi_shoo_only_visual_follower():
    game, run, addon, prop = ready("krummi", silver=20)
    hp, oil, silver = run.player.hp, run.player.lantern.oil, run.ctx.silver
    addon.choose("shoo")
    assert addon.follower is not None
    step(game, 30)
    assert (run.player.hp, run.ctx.silver) == (hp, silver)
    assert run.player.lantern.oil == pytest.approx(oil)
    assert not run.reveal_map and _pickups(run) == []


def test_dvergasteinn_sharpen_and_oil():
    cfg = ev.EVENTS["dvergasteinn"]
    game, run, addon, prop = ready("dvergasteinn", silver=30)
    base = run.stat("damage_bonus", 0.0)
    assert addon.can_choose("sharpen") and addon.can_choose("oil")
    addon.choose("sharpen")
    assert run.ctx.silver == 30 - cfg["sharpen"]["cost_silver"]
    assert run.stat("damage_bonus", 0.0) == pytest.approx(base + cfg["sharpen"]["damage_bonus"])
    assert run.player.weapon.damage_bonus(False) == pytest.approx(
        base + cfg["sharpen"]["damage_bonus"])
    run.ctx.next_biome()
    run.load_floor()
    assert run.stat("damage_bonus", 0.0) == pytest.approx(base)

    game, run, addon, prop = ready("dvergasteinn", silver=15, oil=20.0)
    assert not addon.can_choose("sharpen")
    addon.choose("oil")
    assert run.ctx.silver == 0
    assert run.player.lantern.oil == pytest.approx(20.0 + cfg["oil"]["oil"])


@pytest.mark.parametrize("stash", (True, False))
def test_draugaljos_follow(stash):
    cfg = ev.EVENTS["draugaljos"]["follow"]
    game, run, addon, prop = ready("draugaljos", silver=0)
    addon.rng = FixedRng(rnd=0.0 if stash else 0.99)
    n0 = len(run.enemies)
    addon.choose("follow")
    assert _pickups(run) == []
    step(game, steps_for(cfg["float_ms"]))
    if stash:
        assert ("oil", cfg["oil"]) in _pickups(run)
        assert ("silver", cfg["silver"]) in _pickups(run)
        assert addon.pending == []
    else:
        assert len(addon.pending) == cfg["count"]
        step(game, steps_for(ev.EVENTS["spawn_warn_ms"] + 3 * ev.EVENTS["spawn_stagger_ms"]))
        assert len(run.enemies) - n0 == cfg["count"]


@pytest.mark.parametrize("option", ("flare", "leave"))
def test_draugaljos_flare_and_leave_do_nothing(option):
    game, run, addon, prop = ready("draugaljos", silver=7, oil=33.0)
    addon.choose(option)
    step(game, steps_for(2000))
    assert run.ctx.silver == 7 and run.player.lantern.oil == pytest.approx(33.0)
    assert _pickups(run) == [] and addon.pending == []
    assert prop.used and prop.prompt_key is None


@pytest.mark.parametrize("eid", ev.EVENT_IDS)
def test_unaffordable_options_disabled(eid):
    game, run, addon, prop = ready(eid, silver=0, oil=0.0)
    for opt in ev.options(eid):
        cost_s, cost_o = ev.costs(eid, opt)
        assert addon.can_choose(opt) == (cost_s == 0 and cost_o == 0)


# ── Líkur (eigin slembiröð) ───────────────────────
def _rate(event_id, option, key, value, n=400):
    hits = 0
    for seed in range(n):
        rng = ev.event_rng(seed, 1, ev.SALT_CHOICE)
        hits += ev.resolve(event_id, option, rng)[key] == value
    return hits / n


def test_probabilities():
    assert abs(_rate("haugaeldur", "dig", "result", "dig_wake") - 0.5) <= 0.08
    assert abs(_rate("draugaljos", "follow", "stash", True) - 0.5) <= 0.08
    for b in ev.EVENTS["alfasteinn"]["offer"]["blessings"]:
        assert abs(_rate("alfasteinn", "offer", "result", f"offer_{b}") - 1 / 3) <= 0.08
    lo, hi = ev.EVENTS["haugaeldur"]["dig"]["silver"]
    vals = [ev.resolve("haugaeldur", "dig", ev.event_rng(s, 1, ev.SALT_CHOICE))["n"]
            for s in range(200)]
    assert min(vals) >= lo and max(vals) <= hi


# ── EventState: inntak og pop hvenær sem er ───────
def _open(game, run, prop):
    from solhvorf.states.event import EventState
    key(game, "e")
    top = game.stack.top
    assert isinstance(top, EventState)
    return top


def test_panel_keys_choose_and_close():
    game, run, addon, prop = ready("dvergasteinn", silver=30)
    st = _open(game, run, prop)
    key(game, "s")
    assert st.focus == 1
    key(game, "w")
    assert st.focus == 0
    key(game, "1")
    assert st.outcome is not None and run.ctx.silver == 5
    assert game.stack.top is st
    key(game, "return")
    assert game.stack.top is run
    assert prop.prompt_key is None


def test_panel_escape_leaves_without_choice_and_can_reopen():
    game, run, addon, prop = ready("alfasteinn", silver=30)
    _open(game, run, prop)
    key(game, "escape")
    assert game.stack.top is run
    assert not prop.used and run.ctx.silver == 30
    step(game, 2)
    _open(game, run, prop)


def test_panel_disabled_option_cannot_be_picked():
    game, run, addon, prop = ready("dvergasteinn", silver=10)
    st = _open(game, run, prop)
    assert st.focus == 2                               # fyrsti virki kosturinn
    key(game, "1")
    key(game, "2")
    assert st.outcome is None and run.ctx.silver == 10


def test_panel_pop_anytime_no_double_effects():
    game, run, addon, prop = ready("haugaeldur", silver=0)
    st = _open(game, run, prop)
    game.stack.pop()                                   # fyrir val
    assert game.stack.top is run and not prop.used
    step(game, 2)
    st = _open(game, run, prop)
    addon.rng = FixedRng(rnd=0.99, randint=33)
    key(game, "1")
    assert st.digging
    key(game, "return")                                # lokast ekki meðan grafið er
    assert game.stack.top is st
    game.stack.pop()                                   # pop í miðjum greftri
    st.exit()                                          # tvöföld lokun skaðar ekki
    assert game.stack.top is run
    assert _pickups(run).count(("silver", 33)) == 1
    step(game, steps_for(3000))
    taken = run.ctx.silver == 33
    assert _pickups(run).count(("silver", 33)) + int(taken) == 1
    assert prop.used and prop.prompt_key is None
    step(game, 2)
    assert game.stack.top is run


def test_panel_draws_and_mouse_click():
    from solhvorf.states.event import option_rect
    game, run, addon, prop = ready("dvergasteinn", silver=30, oil=20.0)
    st = _open(game, run, prop)
    step(game, 5)
    r = option_rect(1)
    from solhvorf.scenes.base import click
    game.input.process_event(pygame.event.Event(pygame.MOUSEMOTION, pos=r.center, rel=(0, 0),
                                                buttons=(0, 0, 0)))
    click(game, 1, r.center)
    assert st.outcome is not None and st.outcome["option"] == "oil"


# ── Textar ────────────────────────────────────────
def _all_strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _all_strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _all_strings(v)


def test_texts_fit_panel():
    from solhvorf.render.assets import AssetFactory
    from solhvorf.states import event as es
    from solhvorf.states.rune_choice import wrap_text
    assets = AssetFactory()
    for eid in ev.EVENT_IDS:
        txt = ev.EVENT_TEXT[eid]
        assert set(txt["options"]) == set(ev.options(eid))
        assert 2 <= len(ev.options(eid)) <= 3
        tw = assets.font(es.TITLE_SIZE).size(txt["title"].upper())[0]
        assert tw <= es.PANEL.w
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
            used = es.OPT_PAD + es.OPT_BADGE + es.OPT_PAD + label_w + 16 + cost_w + es.OPT_PAD
            assert used <= r.w, (eid, opt)
        rfont = assets.font(es.RESULT_SIZE)
        for res in txt["results"]:
            out = {"event": eid, "result": res, "n": 99}
            lines = wrap_text(rfont, ev.result_text(out), es.RESULT_RECT.w - 2 * es.OPT_PAD - 4)
            assert len(lines) * es.RESULT_LINE_H <= es.RESULT_RECT.h - 16
            for line in lines:
                assert rfont.size(line)[0] <= es.RESULT_RECT.w - 2 * es.OPT_PAD
    hint = ev.EVENT_TEXT["ui"]["hint"].format(n=3)
    assert assets.font(es.HINT_SIZE).size(hint)[0] < 1280
    for text in _all_strings(ev.EVENT_TEXT["banners"]):
        assert assets.font(44).size(text)[0] < 1200


def test_texts_come_from_event_text():
    """Enginn íslenskur strengur í kóða spjaldsins og viðbótarinnar (aðeins docstrings)."""
    import ast
    import inspect
    from solhvorf.addons import events as ae
    from solhvorf.states import event as es
    special = set("áðéíóúýþæöÁÐÉÍÓÚÝÞÆÖ")
    for mod in (es, ae):
        tree = ast.parse(inspect.getsource(mod))
        docs = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                    docs.add(id(first.value))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str)                     and id(node) not in docs:
                assert not (set(node.value) & special), node.value


def test_panel_draw_all_events():
    for eid in ev.EVENT_IDS:
        game, run, addon, prop = ready(eid)
        st = _open(game, run, prop)
        step(game, 3)
        surf = pygame.Surface((1280, 720))
        st.draw(surf, 1.0)
        i = next(i for i in range(len(st.options)) if st.enabled(i))
        st.choose(i)
        for _ in range(steps_for(2200)):
            st.update(FIXED_DT)
        st.draw(surf, 1.0)
        assert st.result_line()
        game.close()


# ── Smoke ─────────────────────────────────────────
@pytest.mark.slow
def test_smoke_6000_with_events():
    from solhvorf.game import Game
    assert Game(headless=True).run(smoke_steps=6000) == 0


# ── Tengingar bylgju 4: Haugbúi (P18) og Sending (P17) ──
def test_haugaeldur_haugbui_home_is_mound_and_stays_on_leash():
    from solhvorf.entities.enemies import ENEMY_CLASSES
    from solhvorf.config import ENEMIES
    assert "haugbui" in ENEMY_CLASSES
    game, run, addon, prop = ready("haugaeldur", silver=3)
    addon.rng = FixedRng(rnd=0.0, randint=37)           # moldin rifnar: haugbúinn rís
    addon.choose("dig")
    step(game, steps_for(ev.EVENTS["spawn_warn_ms"]))
    risen = [e for e in run.enemies if e.enemy_id == "haugbui"]
    assert len(risen) == 1
    hb = risen[0]
    home = Vector2(prop.pos)
    leash = float(ENEMIES["haugbui"]["leash"])
    assert hb.home == home
    assert (hb.pos - home).length() <= leash + 1e-6
    # Sunna lokkar hann í allar áttir, rétt innan return_dist frá haugnum.
    p = run.player
    far = float(ENEMIES["haugbui"]["return_dist"]) - 8
    worst = 0.0
    for ang in range(0, 360, 45):
        target = home + Vector2(far, 0).rotate(ang)
        if run.floor.is_wall(int(target.x // TILE), int(target.y // TILE)):
            continue
        p.pos = Vector2(target)
        p.prev_pos = Vector2(target)
        for _ in range(steps_for(1500)):
            step(game)
            if hb.alive:
                worst = max(worst, (hb.pos - home).length())
    assert worst <= leash + 1e-6
    assert worst > 0.0


def test_draugaljos_ambush_spawns_three_sendings():
    from solhvorf.entities.enemies import ENEMY_CLASSES
    assert "sending" in ENEMY_CLASSES
    cfg = ev.EVENTS["draugaljos"]["follow"]
    assert cfg["spawn"] == "sending" and cfg["count"] == 3
    game, run, addon, prop = ready("draugaljos", silver=0)
    addon.rng = FixedRng(rnd=0.99)                       # fyrirsát, enginn felustaður
    before = {id(e) for e in run.enemies}
    addon.choose("follow")
    step(game, steps_for(cfg["float_ms"]))
    assert [item[0] for item in addon.pending] == ["sending"] * 3
    step(game, steps_for(ev.EVENTS["spawn_warn_ms"] + 3 * ev.EVENTS["spawn_stagger_ms"]))
    new = [e for e in run.enemies if id(e) not in before]
    assert len(new) == 3
    assert all(e.enemy_id == "sending" and not e.elite for e in new)
