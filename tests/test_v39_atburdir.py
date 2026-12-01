# tests/test_v39_atburdir.py: V39 · fimm atburðir og þrír sjaldgæfir fundir
import random

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons, strings
from solhvorf.config import FIXED_DT, LAMP, TILE, WAVES, WORLD
from solhvorf.world import events as ev

SEED = WORLD["fallback_seed"]
NEW_EVENTS = ("dys", "tilberasmjor", "nykurtjorn", "baeli", "graskinna")
RARE = ("saemundur", "marbendill", "huldufolk")
E, P = ev.EVENTS, ev.EVENTS_P21


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


# ── Hjálp ─────────────────────────────────────────
def make_game(history=False):
    from solhvorf.game import Game
    game = Game(headless=True, save_path=None, audio=False)
    if history:
        game.save_data["run_history"] = [{"result": "death"}]     # variety_on
    return game


def start(seed=SEED, biome=1, history=False, game=None):
    from solhvorf.states.run import RunState
    game = make_game(history) if game is None else game
    game.stack.switch(RunState(game), seed=seed, biome_index=biome)
    return game, game.stack.top


def step(game, n=1):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def steps_for(ms):
    return int(ms / 1000.0 / FIXED_DT) + 3


def key(game, name):
    from solhvorf.scenes.base import tap
    tap(game, name)


class FixedRng(random.Random):
    def __init__(self, rnd=0.0):
        super().__init__(0)
        self._rnd = rnd

    def random(self):
        return self._rnd


def ready(eid, silver=100, oil=50.0, hp_loss=0, seed=SEED, biome=1, game=None):
    """Alvöru hæð (allar viðbætur) með atburðinum/fundinum eid, herbergið hreinsað og
    Sunna við hlutinn."""
    game, run = start(seed=seed, biome=biome, game=game)
    addon = run.addons.get("events")
    prop = addon.force_event(eid)
    assert prop is not None and prop.event_id == eid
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


def pickups(run):
    return [(p.kind, p.amount) for p in run.pickups if p.alive]


def rng_for(addon, prop, rnd):
    if prop is addon.prop:
        addon.rng = FixedRng(rnd)
    else:
        addon.enc_rng = FixedRng(rnd)


def _ref_original(seed, n):
    order = list(E["order"])
    ev.event_rng(seed, 0, ev.SALT_PICK).shuffle(order)
    return order[(int(n) - 1) % len(order)]


def _rate(eid, option, key, value, n=400):
    hits = 0
    for seed in range(n):
        rng = ev.event_rng(seed, 1, ev.SALT_CHOICE)
        hits += ev.resolve(eid, option, rng)[key] == value
    return hits / n


# ══ Gögn og textar ═══════════════════════════════════
def test_ids_and_tables():
    assert ev.EVENT_IDS == tuple(E["order"]) + tuple(E["order_v39"])
    assert ev.V39_IDS == NEW_EVENTS and ev.ORIGINAL_IDS == tuple(E["order"])
    assert set(ev.ENCOUNTER_IDS) == {"fylgja", "oskasteinn"}
    assert ev.RARE_IDS == tuple(P["rare_order"]) == RARE
    assert set(ev.ALL_IDS) == set(ev.EVENT_IDS) | set(ev.ENCOUNTER_IDS) | set(RARE)
    for eid in NEW_EVENTS + RARE:
        cfg = ev.cfg(eid)
        assert len(cfg["options"]) == 2
        assert any(ev.costs(eid, o) == (0, 0.0) for o in cfg["options"]), eid
        assert strings.PROMPTS[ev.PROMPT_KEYS[eid]] == ev.text(eid)["prompt"]
    assert "v39_atburdir" in [addons.addon_name(c) for c in addons.discover()]


def test_every_event_has_lines_and_results():
    titles = {"dys": "Dys", "tilberasmjor": "Tilberasmjör", "nykurtjorn": "Nykurinn við tjörnina",
              "baeli": "Útilegumannabæli", "graskinna": "Gráskinna",
              "saemundur": "Sæmundur fróði", "marbendill": "Marbendill",
              "huldufolk": "Huldufólk á faraldsfæti"}
    results = {"dys": {"kasta", "rjufa"}, "tilberasmjor": {"borda", "krossa"},
               "nykurtjorn": {"setjast_ride", "setjast_fall", "nefna"},
               "baeli": {"borda_ok", "borda_rob", "stela"}, "graskinna": {"lesa", "brenna"},
               "saemundur": {"vedja_win", "vedja_lose", "vedja_empty", "rad"},
               "marbendill": {"borga", "leave"},
               "huldufolk": {"kyrr_ok", "kyrr_fail", "leave"}}
    for eid in NEW_EVENTS + RARE:
        txt = ev.text(eid)
        assert txt["title"] == titles[eid]
        assert txt["prompt"].startswith("[E] ")
        assert len(txt["lines"]) == 2 and all(s.strip() for s in txt["lines"])
        assert set(txt["options"]) == set(ev.options(eid))
        assert set(txt["results"]) == results[eid], eid
        for line in txt["results"].values():
            assert line.strip()
    for key in ("dys", "baeli", "marbendill", "huldufolk"):
        assert ev.banner_text(key)
    assert ev.option_label("saemundur", "rad") == "Kaupa ráð fyrir 10 silfur"
    assert ev.option_label("marbendill", "borga") == "Gefa honum 15 silfur"
    assert ev.result_text({"event": "nykurtjorn", "result": "setjast_fall", "n": None,
                           "hp": 1, "oil": 20}).endswith("−1 líf, −20 lýsi.")


def test_texts_fit_panel_and_banners():
    from solhvorf.render.assets import AssetFactory
    from solhvorf.states import event as es
    from solhvorf.states.rune_choice import wrap_text
    from solhvorf.ui.layout import HUD as L
    assets = AssetFactory()
    font = assets.font(es.LORE_SIZE)
    for eid in NEW_EVENTS + RARE:
        lines = es.lore_lines(font, eid)
        for line, y in lines:
            assert font.size(line)[0] <= es.TEXT_W
            assert y + es.LORE_LINE_H <= es.DIVIDER_Y, eid
        rfont = assets.font(es.RESULT_SIZE)
        for res in ev.text(eid)["results"]:
            out = {"event": eid, "result": res, "n": 99}
            wrapped = wrap_text(rfont, ev.result_text(out), es.RESULT_RECT.w - 2 * es.OPT_PAD - 4)
            assert len(wrapped) * es.RESULT_LINE_H <= es.RESULT_RECT.h - 16, (eid, res)
        for opt in ev.options(eid):
            label_w = assets.font(es.OPT_LABEL_SIZE).size(ev.option_label(eid, opt))[0]
            cost = ev.option_cost_text(eid, opt)
            cost_w = assets.font(es.OPT_COST_SIZE).size(cost)[0] + 24 if cost else 0
            used = es.OPT_PAD + es.OPT_BADGE + es.OPT_PAD + label_w + 16 + cost_w + es.OPT_PAD
            assert used <= es.option_rect(0).w, (eid, opt)
    bfont = assets.font(L["banner"]["size"])
    for text in ev._v39_text()["banners"].values():
        assert bfont.size(text)[0] <= 648


def test_sprites_are_rectangular_and_use_palette():
    from solhvorf.config import PALETTE
    from solhvorf.sprites import EXTRA_SPRITES
    names = [n for n in EXTRA_SPRITES if n.startswith("v39_")]
    assert len(names) == 14
    for name in names:
        grid = EXTRA_SPRITES[name]["grid"]
        assert len({len(r) for r in grid}) == 1, name
        assert len(grid[0]) in (8, 16, 24) and len(grid) <= 24
        assert set("".join(grid)) <= set(PALETTE) | {".", "*"}, name
    for name in ("v39_huldu_0", "v39_huldu_1"):
        assert (len(EXTRA_SPRITES[name]["grid"][0]), len(EXTRA_SPRITES[name]["grid"])) == (8, 12)


def test_unlocks_registered():
    from solhvorf.meta import unlocks as U
    want = {("event", "dys"): "first_light", ("event", "tilberasmjor"): "last_drop",
            ("event", "nykurtjorn"): "rooms40", ("event", "baeli"): "sling",
            ("event", "graskinna"): "perseverance", ("encounter", "saemundur"): "master",
            ("encounter", "marbendill"): "collector", ("encounter", "huldufolk"): "dancer"}
    for item, aid in want.items():
        assert U.aid_of(*item) == aid
        assert U.item_name(*item) == ev.text(item[1])["title"]


# ══ Dráttur ═════════════════════════════════════════
def test_new_save_sees_the_original_five():
    for seed in range(1000):
        for n in (1, 2, 3):
            assert ev.pick_event(seed, n, allowed=ev.ORIGINAL_IDS) == _ref_original(seed, n)
    for seed in (SEED, 7, 4242):
        for biome in (1, 2, 3):
            game, run = start(seed=seed, biome=biome)
            events = run.addons.get("events")
            assert events.event_id == _ref_original(seed, biome)
            assert events.encounter is None or events.encounter.event_id in ev.ENCOUNTER_IDS
            game.close()


def test_variety_sees_all_ten_over_seeds():
    seen = {ev.pick_event(s, 1, allowed=ev.EVENT_IDS) for s in range(200)}
    assert seen == set(ev.EVENT_IDS)
    game, run = start(seed=SEED, history=True)
    assert run.addons.get("events").event_id == ev.pick_event(SEED, 1, allowed=ev.EVENT_IDS)
    game.close()


def test_rare_encounter_rate():
    hits = {r: 0 for r in RARE}
    total = 0
    for seed in range(3000):
        plan = ev.encounter_plan(seed)
        rare = ev.rare_plan(seed, plan)
        if rare is None:
            continue
        total += 1
        floor_no, rid = rare
        assert rid in RARE and 1 <= floor_no <= 3
        if plan:
            assert floor_no == min(plan)
        hits[rid] += 1
    assert abs(total / 3000 - P["rare_chance"]) <= 0.03
    for rid in RARE:
        assert abs(hits[rid] / 3000 - P["rare_chance"] / 3) <= 0.02, (rid, hits)
    # Aldrei tveir í runi og aldrei á nýrri vistun (alvöru run, allar hæðir)
    seeds = [s for s in range(200) if ev.rare_plan(s, ev.encounter_plan(s)) is not None][:3]
    for seed in seeds:
        for history in (True, False):
            game, run = start(seed=seed, history=history)
            found = []
            for n in (1, 2, 3):
                enc = run.addons.get("events").encounter
                if enc is not None and enc.event_id in RARE:
                    found.append(enc.event_id)
                if n < 3:
                    run.ctx.next_biome()
                    run.load_floor()
            assert len(found) == (1 if history else 0), (seed, history, found)
            game.close()


def test_rare_respects_gate_and_fresh():
    assert ev.rare_plan(5, {}, allowed=()) is None
    one = [ev.rare_plan(s, {}, allowed=("marbendill",)) for s in range(400)]
    assert {r[1] for r in one if r} == {"marbendill"}
    plan = {1: "fylgja", 3: "oskasteinn"}
    seed = next(s for s in range(500) if ev.rare_plan(s, plan) is not None)
    assert ev.rare_plan(seed, plan, keep=("fylgja",))[0] == 3
    assert ev.rare_plan(seed, {1: "fylgja"}, keep=("fylgja",))[0] == 2


# ══ Dys ═════════════════════════════════════════════
def test_dys_kasta_next_reward_is_safe_even_skammdegi_4():
    game, run, addon, prop = ready("dys")
    base = WAVES["reward_chance"]
    run.skammdegi_level = 4
    before = run.stat("reward_chance", base)
    assert before < 1.0
    addon.choose("kasta")
    assert run.stat("reward_chance", base) == pytest.approx(
        E["dys"]["kasta"]["reward_chance"])
    room = next(r for r in run.floor.rooms if r.type == "combat" and r is not prop.room)
    assert run.roll_reward(room, 5) is not None
    run._emit("room_cleared", index=room.index, seals=1)
    game.events.flush()
    assert run.stat("reward_chance", base) == pytest.approx(before)
    game.close()


def test_dys_rjufa_silver_and_elite_afturganga():
    from solhvorf.entities.enemies import ENEMY_CLASSES
    cfg = E["dys"]["rjufa"]
    game, run, addon, prop = ready("dys", silver=0)
    n0 = len(run.enemies)
    out = addon.choose("rjufa")
    assert out["banner"] == "dys"
    assert ("silver", cfg["silver"]) in pickups(run)
    step(game, 3)
    assert len(run.enemies) == n0                    # viðvörun fyrst
    step(game, steps_for(E["spawn_warn_ms"]))
    new = run.enemies[n0:]
    assert len(new) == cfg["count"]
    want = cfg["spawn"] if cfg["spawn"] in ENEMY_CLASSES else cfg["fallback"]
    assert new[0].enemy_id == want and new[0].elite and new[0].extra
    assert prop.look_state() == "spent"
    game.close()


# ══ Tilberasmjör ════════════════════════════════════
def test_tilberasmjor_borda_max_oil_and_extra_tilberi():
    cfg = E["tilberasmjor"]["borda"]
    game, run, addon, prop = ready("tilberasmjor", oil=50.0)
    lam = run.player.lantern
    addon.choose("borda")
    assert lam.max_oil == pytest.approx(cfg["max_oil"]) and lam.oil == pytest.approx(50.0)
    lam.gain(500, "debug")
    assert lam.oil == pytest.approx(cfg["max_oil"])
    # Einn Tilberi í viðbót í fyrstu bylgju hvers bardagaherbergis hæðarinnar
    from solhvorf.scenes.base import open_tile_center, put_player
    room = next(r for r in run.floor.rooms if r.type == "combat" and r is not prop.room)
    put_player(run, open_tile_center(run, room.center_px(), room=room))
    run._start_fight(room)
    planned = [p[0] for p in run.director.pending]
    game.events.flush()
    mine = [it for it in addon.pending if it[0] == cfg["spawn"]]
    assert len(mine) == cfg["count"] and mine[0][5] and mine[0][6]
    step(game, steps_for(E["spawn_warn_ms"]))
    extra = [e for e in run.director.enemies if getattr(e, "extra", False)]
    assert len(extra) == cfg["count"] and extra[0].enemy_id == cfg["spawn"]
    tilberar = [e for e in run.director.enemies if e.enemy_id == cfg["spawn"]]
    assert len(tilberar) == planned.count(cfg["spawn"]) + cfg["count"]
    # Næsta hæð: hámarkið helst, enginn aukatilberi
    run.director.reset()
    run.ctx.next_biome()
    run.load_floor()
    assert run.player.lantern.max_oil == pytest.approx(cfg["max_oil"])
    assert run.addons.get("v39_atburdir").tilberi is None
    game.close()


def test_tilberasmjor_krossa_oil():
    game, run, addon, prop = ready("tilberasmjor", oil=30.0)
    addon.choose("krossa")
    assert run.player.lantern.oil == pytest.approx(30.0 + E["tilberasmjor"]["krossa"]["oil"])
    assert run.player.lantern.max_oil == pytest.approx(LAMP["max_oil"])
    game.close()


def test_max_oil_property_and_event():
    from solhvorf.core.events import EventBus
    from solhvorf.entities.lantern import Lantern
    bus = EventBus()
    seen = []
    bus.subscribe("max_oil_changed", lambda max_oil: seen.append(max_oil))
    lam = Lantern(bus)
    assert lam.max_oil == pytest.approx(LAMP["max_oil"])
    lam.max_oil = 120
    bus.flush()
    assert seen == [120.0]
    lam.gain(50)
    assert lam.oil == pytest.approx(120.0)
    lam.max_oil = 80
    assert lam.oil == pytest.approx(80.0)
    from solhvorf.entities.lantern import light_radius
    assert light_radius(120) == pytest.approx(light_radius(LAMP["max_oil"]))


# ══ Nykurinn ════════════════════════════════════════
def test_nykur_ride_rate():
    assert abs(_rate("nykurtjorn", "setjast", "ride", True)
               - E["nykurtjorn"]["setjast"]["ride_chance"]) <= 0.08


def _check_ride_tile(run, tile):
    floor = run.floor
    hall = floor.boss_room
    tx, ty = tile
    assert floor.is_floor_tile(tx, ty) and not floor.is_wall(tx, ty)
    assert not (hall.x - 1 <= tx <= hall.x + hall.w and hall.y - 1 <= ty <= hall.y + hall.h)
    room = floor.room_at(((tx + 0.5) * TILE, (ty + 0.5) * TILE))
    assert room is None or room.state not in ("active", "cursed")       # aldrei læst
    doors = [tuple(t) for d in hall.doors for t in d]
    d = min(max(abs(tx - a), abs(ty - b)) for a, b in doors)
    gap = E["nykurtjorn"]["setjast"]["gate_gap_tiles"]
    assert gap <= d <= gap + 3


def test_nykur_ride_moves_outside_boss_gate():
    game, run, addon, prop = ready("nykurtjorn")
    rng_for(addon, prop, 0.0)
    hp, oil = run.player.hp, run.player.lantern.oil
    out = addon.choose("setjast")
    assert out["result"] == "setjast_ride"
    tile = run.floor.tile_at(run.player.pos)
    _check_ride_tile(run, tile)
    assert all(g.closed for g in run.boss_gates)        # hliðið lokað: Sunna utan við það
    assert run.player.hp == hp and run.player.lantern.oil == pytest.approx(oil)
    game.close()


@pytest.mark.parametrize("seed", (SEED, 7, 4242, 11))
@pytest.mark.parametrize("biome", (1, 2, 3))
def test_ride_target_on_real_floors(seed, biome):
    from solhvorf.addons.v39_atburdir import ride_target
    game, run = start(seed=seed, biome=biome)
    tile = ride_target(run, E["nykurtjorn"]["setjast"]["gate_gap_tiles"])
    assert tile is not None
    _check_ride_tile(run, tile)
    game.close()


def test_nykur_ride_waits_for_panel_to_close():
    game, run, addon, prop = ready("nykurtjorn")
    key(game, "e")
    rng_for(addon, prop, 0.0)
    before = Vector2(run.player.pos)
    key(game, "1")
    assert run.player.pos == before                     # spjaldið enn opið
    key(game, "return")
    assert game.stack.top is run
    _check_ride_tile(run, run.floor.tile_at(run.player.pos))
    game.close()


def test_nykur_fall_is_not_a_hit():
    cfg = E["nykurtjorn"]["setjast"]
    for hp_loss in (0, 5):
        game, run, addon, prop = ready("nykurtjorn", oil=50.0, hp_loss=hp_loss)
        hits = []
        game.events.subscribe("player_hit", lambda **d: hits.append(d))
        lost0 = game.save_data["stats"]["hearts_lost"]
        rng_for(addon, prop, 0.99)
        hp0 = run.player.hp
        pos0 = Vector2(run.player.pos)
        out = addon.choose("setjast")
        game.events.flush()
        assert out["result"] == "setjast_fall"
        assert run.player.hp == max(1, hp0 - cfg["fall_hp"])
        assert run.player.hp >= 1 and not run.player.dead
        assert run.player.lantern.oil == pytest.approx(50.0 - cfg["fall_oil"])
        assert hits == [] and game.save_data["stats"]["hearts_lost"] == lost0
        assert run.player.pos == pos0                     # Sunna verður eftir
        game.close()


def test_nykur_nefna_silver():
    game, run, addon, prop = ready("nykurtjorn", silver=0)
    addon.choose("nefna")
    assert ("silver", E["nykurtjorn"]["nefna"]["silver"]) in pickups(run)
    game.close()


# ══ Útilegumannabæli ════════════════════════════════
@pytest.mark.parametrize("held,rob", ((100, True), (10, True), (0, True), (100, False)))
def test_baeli_borda(held, rob):
    cfg = E["baeli"]["borda"]
    game, run, addon, prop = ready("baeli", silver=held, hp_loss=3)
    rng_for(addon, prop, 0.0 if rob else 0.99)
    hp0 = run.player.hp
    out = addon.choose("borda")
    assert run.player.hp == hp0 + cfg["heal"]
    taken = min(held, cfg["rob_silver"]) if rob else 0
    assert run.ctx.silver == held - taken
    assert out["result"] == ("borda_rob" if taken else "borda_ok")
    if taken:
        assert ev.result_text(out).endswith(f"−{taken} silfur.")
    game.close()


def test_baeli_rob_rate():
    assert abs(_rate("baeli", "borda", "result", "borda_rob")
               - E["baeli"]["borda"]["rob_chance"]) <= 0.08


def test_baeli_stela_two_outlaws_with_warning():
    cfg = E["baeli"]["stela"]
    game, run, addon, prop = ready("baeli", hp_loss=3)
    hp0 = run.player.hp
    n0 = len(run.enemies)
    out = addon.choose("stela")
    assert run.player.hp == hp0 + cfg["heal"] and out["banner"] == "baeli"
    assert len(addon.pending) == cfg["count"]
    step(game, 3)
    assert len(run.enemies) == n0
    step(game, steps_for(E["spawn_warn_ms"] + E["spawn_stagger_ms"] * cfg["count"]))
    new = run.enemies[n0:]
    assert [e.enemy_id for e in new] == [cfg["spawn"]] * cfg["count"]
    assert all(e.extra for e in new)
    game.close()


# ══ Gráskinna ═══════════════════════════════════════
def test_graskinna_lesa_stave_and_max_hp():
    from solhvorf.states.stave_choice import StaveChoiceState
    cfg = E["graskinna"]["lesa"]
    game, run, addon, prop = ready("graskinna")
    mx = run.player.max_hp
    key(game, "e")
    key(game, "1")
    assert run.player.max_hp == max(cfg["min_max_hp"], mx + cfg["max_hp"])
    assert run.player.hp <= run.player.max_hp
    key(game, "return")
    top = game.stack.top
    assert isinstance(top, StaveChoiceState) and len(top.offer) == cfg["offer"]
    pick = top.offer[0]
    key(game, "1")
    assert game.stack.top is run
    assert run.addons.get("staves").has(pick)
    game.close()


def test_graskinna_lesa_needs_max_hp_above_min():
    cfg = E["graskinna"]["lesa"]
    game, run, addon, prop = ready("graskinna")
    run.player.max_hp = run.player.hp = cfg["min_max_hp"]
    assert not addon.can_choose("lesa") and addon.can_choose("brenna")
    game.close()


def test_graskinna_brenna_oil():
    game, run, addon, prop = ready("graskinna", oil=20.0)
    addon.choose("brenna")
    assert run.player.lantern.oil == pytest.approx(20.0 + E["graskinna"]["brenna"]["oil"])
    game.close()


# ══ Sæmundur fróði ══════════════════════════════════
def test_saemundur_double_or_nothing():
    for held, rnd, want, result in ((0, 0.0, 0, "vedja_empty"), (0, 0.99, 0, "vedja_empty"),
                                    (100, 0.0, 200, "vedja_win"),
                                    (100, 0.99, 0, "vedja_lose")):
        game, run, addon, prop = ready("saemundur", silver=held)
        rng_for(addon, prop, rnd)
        out = addon.choose("vedja", prop)
        assert run.ctx.silver == want and out["result"] == result
        assert ev.result_text(out)
        game.close()
    assert abs(_rate("saemundur", "vedja", "gamble", True)
               - P["saemundur"]["vedja"]["win_chance"]) <= 0.08


def test_saemundur_rad_reveals_floor():
    game, run, addon, prop = ready("saemundur", silver=25)
    assert not run.reveal_map
    addon.choose("rad", prop)
    assert run.ctx.silver == 25 - P["saemundur"]["rad"]["cost_silver"]
    assert run.map_reveal
    run.ctx.next_biome()
    run.load_floor()
    assert not run.reveal_map
    game.close()


# ══ Marbendill ══════════════════════════════════════
def test_marbendill_borga_shows_rooms():
    game, run, addon, prop = ready("marbendill", silver=20)
    mm = run.minimap
    addon.choose("borga", prop)
    game.events.flush()
    assert run.ctx.silver == 20 - P["marbendill"]["borga"]["cost_silver"]
    want = {r.index for r in run.floor.rooms if r.type in ("chest", "elite")}
    assert want and want <= set(mm.shown) and mm.shown_secrets
    chest = next(r for r in run.floor.rooms if r.type == "chest")
    chest.state = "unseen"
    assert mm.icon_kind(run.floor, chest) == "chest"
    surf = pygame.Surface((1280, 720))
    surf.fill((1, 2, 3))
    mm.draw_small(surf, run.floor, run.player.pos)
    rect = mm.small_rect()
    outside = surf.copy()
    outside.fill((1, 2, 3), rect)
    assert pygame.mask.from_threshold(outside, (1, 2, 3), (1, 1, 1, 255)).count() == 1280 * 720
    run.ctx.next_biome()
    run.load_floor()
    assert not mm.shown and not mm.shown_secrets
    game.close()


def test_marbendill_leave_nothing():
    game, run, addon, prop = ready("marbendill", silver=20)
    addon.choose("leave", prop)
    assert run.ctx.silver == 20 and not run.minimap.shown
    game.close()


# ══ Huldufólk ═══════════════════════════════════════
def _train(game, run, addon, prop):
    from solhvorf.states.event import EventState
    key(game, "e")
    key(game, "1")
    st = game.stack.top
    assert isinstance(st, EventState) and st.result_line() == ev.banner_text("huldufolk")
    key(game, "return")
    assert game.stack.top is run
    v39 = run.addons.get("v39_atburdir")
    assert v39.train is not None
    return v39


def test_huldufolk_still_gives_a_rune():
    from solhvorf.states.event import EventState
    from solhvorf.states.rune_choice import RuneChoiceState
    game, run, addon, prop = ready("huldufolk")
    v39 = _train(game, run, addon, prop)
    step(game, steps_for(P["huldufolk"]["kyrr"]["ms"]))
    assert v39.train is None
    top = game.stack.top
    assert isinstance(top, EventState) and top.outcome["result"] == "kyrr_ok"
    key(game, "return")
    top = game.stack.top
    assert isinstance(top, RuneChoiceState) and not top.can_skip
    assert len(top.offer) == P["huldufolk"]["kyrr"]["offer"]
    game.close()


def test_huldufolk_moving_gives_nothing():
    from solhvorf.states.event import EventState
    from solhvorf.states.rune_choice import RuneChoiceState
    cfg = P["huldufolk"]["kyrr"]
    game, run, addon, prop = ready("huldufolk")
    v39 = _train(game, run, addon, prop)
    while v39.train is not None and v39.train["ms"] < cfg["ms"] - 2 * FIXED_DT * 1000:
        step(game)
    assert v39.train is not None
    run.player.pos += Vector2(cfg["still_px"] + 0.5, 0)        # hreyfing á síðustu stundu
    step(game)
    assert v39.train is None
    top = game.stack.top
    assert isinstance(top, EventState) and top.outcome["result"] == "kyrr_fail"
    key(game, "return")
    assert game.stack.top is run
    step(game, 5)
    assert not any(isinstance(s, RuneChoiceState) for s in game.stack.states)
    game.close()


def test_huldufolk_dash_breaks_silence():
    game, run, addon, prop = ready("huldufolk")
    v39 = _train(game, run, addon, prop)
    run._emit("dash_used")
    step(game, 2)
    assert v39.train is None
    assert game.stack.top.outcome["result"] == "kyrr_fail"
    game.close()


def test_huldufolk_leave_nothing():
    game, run, addon, prop = ready("huldufolk")
    addon.choose("leave", prop)
    assert run.addons.get("v39_atburdir").train is None
    game.close()


# ══ event_met (fyrir V38) ═══════════════════════════
def test_event_met_once_per_choice_for_all():
    for eid in ev.ALL_IDS:
        game, run, addon, prop = ready(eid, silver=100, oil=60.0, hp_loss=2)
        got = []
        game.events.subscribe("event_met", lambda **d: got.append(d))
        opt = next(o for o in ev.options(eid) if addon.can_choose(o, prop))
        addon.choose(opt, prop)
        assert addon.choose(opt, prop) is None
        game.events.flush()
        assert got == [{"event_id": ev.met_key(eid), "option": opt}], eid
        kind = "event" if eid in ev.EVENT_IDS else "encounter"
        assert ev.met_key(eid) == f"{kind}:{eid}"
        game.close()


# ══ Invariant I10 og verur utan budget ══════════════
def _with_invariants(eid, option, biome, fight=False):
    from solhvorf.qa.invariants import Invariants
    game = make_game()
    inv = Invariants(game, draw=False)
    game, run, addon, prop = ready(eid, biome=biome, game=game, hp_loss=2)
    addon.choose(option)
    if fight:
        from solhvorf.scenes.base import open_tile_center, put_player
        room = next(r for r in run.floor.rooms if r.type == "combat" and r is not prop.room)
        put_player(run, open_tile_center(run, room.center_px(), room=room))
        run._start_fight(room)
    raised = []
    for _ in range(steps_for(2500)):
        step(game)
        raised += inv.after_step()
    inv.close()
    return game, run, raised


def test_extra_creatures_pass_i10():
    game, run, raised = _with_invariants("tilberasmjor", "borda", 3, fight=True)
    assert "tilberi" not in run.director.pool
    assert any(getattr(e, "extra", False) and e.enemy_id == "tilberi"
               for e in run.director.enemies)
    assert raised == [], raised
    game.close()
    del game, run                       # I20: aðeins eitt RunState á lífi í næsta runi
    import gc
    gc.collect()
    game, run, raised = _with_invariants("baeli", "stela", 1)
    assert raised == [], raised
    game.close()


# ══ Jafnvægi: talning yfir 500 seeds ════════════════
def test_no_paid_option_returns_more_silver_than_it_costs():
    for eid in ev.ALL_IDS:
        for opt in ev.options(eid):
            cost = ev.costs(eid, opt)[0]
            if cost <= 0:
                continue
            back = 0.0
            for seed in range(500):
                out = ev.resolve(eid, opt, ev.event_rng(seed, 1, ev.SALT_CHOICE))
                back += sum(a for k, a in out["pickups"] if k == "silver")
                back += out.get("crow_reward", 0)
            assert back / 500 < cost, (eid, opt, back / 500)
    # Veðmál Sæmundar: væntigildið er 0 (tvöfalt eða ekkert)
    held, total = 100, 0
    for seed in range(500):
        out = ev.resolve("saemundur", "vedja", ev.encounter_rng(seed, 1, ev.SALT_ENC_CHOICE))
        total += 2 * held if out["gamble"] else 0
    assert abs(total / 500 - held) <= 0.1 * held


def test_rng_untouched_by_new_events():
    """Val V39-atburða og funda snertir ekki run.rng (eigin slembiraðir)."""
    for eid, opt in (("dys", "rjufa"), ("nykurtjorn", "setjast"), ("baeli", "borda"),
                     ("saemundur", "vedja"), ("marbendill", "borga")):
        game, plain = start(seed=SEED, history=True)
        game2, run2, addon2, prop2 = ready(eid, game=make_game(history=True))
        before = run2.rng.getstate()
        assert plain.rng.getstate() == before
        addon2.choose(opt, prop2)
        assert run2.rng.getstate() == before, eid
        game.close()
        game2.close()


# ══ Viðbótin teiknar ekkert þegar hún á ekki við (sama mæling og test_p26_perf) ══
@pytest.mark.parametrize("kind", ("test_room", "start_b1", "start_b3", "boss_b2"))
def test_v39_addon_draws_nothing_when_inapplicable(kind, monkeypatch):
    import test_p26_perf as perf
    game = perf.new_game()
    try:
        run = perf._context(game, kind)
        addon = run.addons.get("v39_atburdir")
        assert addon is not None
        assert perf._work(run, addon, monkeypatch) == []
    finally:
        game.close()
