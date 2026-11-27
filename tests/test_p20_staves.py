# tests/test_p20_staves.py: galdrastafir (áfangi 2 · P20)
import random

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf.config import ELITE, FIXED_DT, LAMP, PLAYER, TILE, WEAPONS, WORLD
from solhvorf.world import staves as st

from expected_counts import EXPECTED

SEED = WORLD["fallback_seed"]
STAT_NAMES = ("silver_mult", "drain_mult", "light_mult", "speed_mult", "dash_cd_mult",
              "flare_cost", "flare_cooldown_ms", "barrel_oil", "damage_bonus",
              "melee_bonus", "crit_chance", "special_cost_mult", "proj_speed_mult",
              "drop_chance")
STAT_BASES = {"flare_cost": 25.0, "flare_cooldown_ms": 4000.0, "barrel_oil": 30.0,
              "drop_chance": LAMP["drop_chance"]}


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def make_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def stave_classes():
    from solhvorf.addons.staves import StavesAddon
    return [StavesAddon]


def start(seed=SEED, biome=1, classes="staves", weapon="atgeir", **kw):
    from solhvorf.states.run import RunState
    if classes == "staves":
        classes = stave_classes()
    game = make_game()
    game.stack.switch(RunState(game), seed=seed, biome_index=biome, weapon=weapon,
                      addon_classes=classes, **kw)
    run = game.stack.top
    p = run.player
    p.lantern.drain_mult = 0.0
    return game, run


def step(game, n=1):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def key(game, name):
    from solhvorf.scenes.base import tap
    tap(game, name)


def addon_of(run):
    return run.addons.get("staves")


def pages(run):
    from solhvorf.addons.staves import StavePage
    return [p for p in run.props if isinstance(p, StavePage) and p.alive]


def flush(game):
    game.events.flush()


def stand_at(run, pos):
    p = run.player
    p.pos = Vector2(pos) + Vector2(-8, 4)
    p.prev_pos = Vector2(p.pos)
    p.iframes_ms = 1e9
    run._last_tile = None
    run._update_sight()


def kill_elite(game, run, pos=None):
    """Elite hæðarinnar deyr í Elite-herberginu (raunverulega leiðin: die → enemy_killed)."""
    room = next(r for r in run.floor.rooms if r.type == "elite")
    room.state = "cleared"
    if pos is None:
        pos = Vector2(room.center_px())
    enemy_id = ELITE["names"][run.ctx.biome_index][0]
    enemy = run.spawn_enemy(enemy_id, pos, elite=True)
    run._flush_spawn_queue()
    enemy.die()
    flush(game)
    return enemy


# ── Viðbótin og stat-keðjan ───────────────────────
def test_addon_is_discovered():
    names = [addons.addon_name(c) for c in addons.discover()]
    assert "staves" in names


@pytest.mark.parametrize("weapon", ("atgeir", "sax", "slongva"))
def test_no_staves_stats_unchanged(weapon):
    _, bare = start(classes=[], weapon=weapon)
    _, run = start(weapon=weapon)
    assert addon_of(run).owned == []
    for name in STAT_NAMES:
        base = STAT_BASES.get(name, 1.0)
        assert run.stat(name, base) == bare.stat(name, base), name
        assert run.base_stat(name, base) == bare.base_stat(name, base), name


def test_stave_data_shape():
    assert len(st.STAVE_IDS) == EXPECTED["staves"]
    assert set(st.STAVE_IDS) == set(st.STAVE_GLYPHS)
    for sid in st.STAVE_IDS:
        assert sid in st.STAVES and sid in st.STAVE_TEXT
        for item in st.STAVE_GLYPHS[sid]:
            assert len(item) in (3, 4)
            assert all(0 <= v <= st.STAVE_GLYPH_GRID for v in item)
    # Táknin eru ólík innbyrðis.
    assert len({tuple(st.STAVE_GLYPHS[s]) for s in st.STAVE_IDS}) == EXPECTED["staves"]


# ── Áhrifin, eitt og eitt ─────────────────────────
def _silver_gain(game, run, amount):
    before = run.ctx.silver
    run.game.events.emit("pickup_taken", kind="silver", amount=amount, pos=run.player.pos)
    flush(game)
    return run.ctx.silver - before


def test_kaupaloki_silver_mult(monkeypatch):
    game, run = start()
    assert _silver_gain(game, run, 8) == 8
    addon_of(run).take("kaupaloki")
    assert run.stat("silver_mult", 1.0) == pytest.approx(1.25)
    assert _silver_gain(game, run, 8) == round(8 * st.STAVES["kaupaloki"]["mul"])
    monkeypatch.setitem(st.STAVES["kaupaloki"], "mul", 2.0)
    assert _silver_gain(game, run, 8) == 16


def test_veidistafur_drop_chance(monkeypatch):
    _, run = start()
    base = LAMP["drop_chance"]
    addon_of(run).take("veidistafur")
    assert run.stat("drop_chance", base) == pytest.approx(base + 0.12)
    monkeypatch.setitem(st.STAVES["veidistafur"], "add", 0.3)
    assert run.stat("drop_chance", base) == pytest.approx(base + 0.3)


def test_ginfaxi_dash_cooldown_stacks_with_sax_and_runes(monkeypatch):
    _, run = start(weapon="atgeir")
    addon_of(run).take("ginfaxi")
    assert run.stat("dash_cd_mult", 1.0) == pytest.approx(0.85)
    p = run.player
    p.dash()
    assert p.dash_cooldown_ms == pytest.approx(PLAYER["dash_cooldown_ms"] * 0.85)

    _, run = start(weapon="sax")
    addon_of(run).take("ginfaxi")
    sax = WEAPONS["sax"]["dash_cooldown_mult"]
    assert run.stat("dash_cd_mult", 1.0) == pytest.approx(0.85 * sax)
    run.take_rune("logur")
    assert run.stat("dash_cd_mult", 1.0) == pytest.approx(0.7 * 0.85 * sax)
    monkeypatch.setitem(st.STAVES["ginfaxi"], "mul", 0.5)
    assert run.stat("dash_cd_mult", 1.0) == pytest.approx(0.7 * 0.5 * sax)


def _hit(game, run, amount=1):
    p = run.player
    p.iframes_ms = 0.0
    assert p.take_damage(amount, source="test")
    flush(game)
    p.iframes_ms = 1e9
    return p.hp


def test_rosahringur_first_hit_per_fight_refunded():
    game, run = start()
    addon = addon_of(run)
    addon.take("rosahringur")
    p = run.player
    full = p.hp
    # Utan bardaga: ekkert endurgoldið.
    assert _hit(game, run) == full - 1
    p.heal(10)
    flush(game)
    # Fyrsti bardagi: fyrsta högg endurgoldið, annað ekki.
    run.game.events.emit("doors_locked", index=1)
    flush(game)
    assert _hit(game, run, 2) == full
    assert addon.ring_fx is not None and addon.ring_count == 1
    assert _hit(game, run) == full - 1
    run.game.events.emit("room_cleared", index=1, seals=1)
    flush(game)
    p.heal(10)
    flush(game)
    # Annar bardagi: aftur einu sinni.
    run.game.events.emit("doors_locked", index=2)
    flush(game)
    assert _hit(game, run) == full
    assert _hit(game, run) == full - 1
    run.game.events.emit("room_cleared", index=2, seals=2)
    flush(game)
    p.heal(10)
    flush(game)
    # Boss-bardagi: einu sinni.
    run.game.events.emit("boss_started", boss_id="natttroll", max_hp=900, thresholds=())
    flush(game)
    assert _hit(game, run) == full
    assert _hit(game, run) == full - 1
    assert addon.ring_count == 3


def test_rosahringur_in_real_fight():
    """Raunverulega leiðin: Sunna gengur inn, hurðirnar læsast, draugur slær hana."""
    from solhvorf.scenes.base import begin_fight
    game, run = start()
    addon = addon_of(run)
    addon.take("rosahringur")
    room = next(r for r in run.floor.rooms if r.type == "combat")
    begin_fight(game, run, room)
    flush(game)
    full = run.player.hp
    assert _hit(game, run) == full
    assert _hit(game, run) == full - 1


def test_rosahringur_without_stave_nothing():
    game, run = start()
    run.game.events.emit("doors_locked", index=1)
    flush(game)
    full = run.player.hp
    assert _hit(game, run) == full - 1
    assert addon_of(run).ring_count == 0


# ── Rosahringur og banahögg (samsetning bylgju 5) ──
def _fight(game, run):
    """Bardagi hafinn (hurðirnar læsast) og helst virkur: einn sofandi draugur í horni."""
    from solhvorf.scenes.base import add_enemy, begin_fight
    room = next(r for r in run.floor.rooms if r.type == "combat")
    director = begin_fight(game, run, room)
    corner = Vector2((room.x + 1.5) * TILE, (room.y + 1.5) * TILE)
    e = add_enemy(run, "draugur", corner, room=room, director=director)
    e.stun(1e9)
    flush(game)
    assert run.director.active


def _record(game, *events):
    got = {ev: [] for ev in events}
    for ev in events:
        game.events.subscribe(ev, lambda _ev=ev, **d: got[_ev].append(d))
    return got


def _at_hp(game, run, hp):
    p = run.player
    p.iframes_ms = 1e9
    p.hp = hp
    step(game)                                  # líf fyrir höggið er líf í lok skrefs
    flush(game)


def _lethal(game, run, amount=1):
    p = run.player
    p.iframes_ms = 0.0
    assert p.take_damage(amount, source="test")
    flush(game)
    if not p.dead:
        p.iframes_ms = 1e9
    return p


def _madur(run):
    return next(r for r in run.ctx.rune_manager.runes if r.id == "madur")


@pytest.mark.parametrize("amount", (1, 2))
def test_rosahringur_saves_from_killing_blow_once_per_fight(amount):
    game, run = start()
    addon = addon_of(run)
    addon.take("rosahringur")
    _fight(game, run)
    got = _record(game, "player_died", "player_revived")
    _at_hp(game, run, 1)
    p = _lethal(game, run, amount)
    assert not p.dead and p.hp == 1
    assert got["player_died"] == [] and got["player_revived"] == []
    assert addon.ring_count == 1 and addon.ring_fx is not None
    step(game)
    flush(game)
    p = _lethal(game, run, 1)                   # annað högg í sama bardaga drepur
    assert p.dead and len(got["player_died"]) == 1
    assert addon.ring_count == 1


def test_rosahringur_not_outside_fight_and_not_without_stave():
    game, run = start()
    addon = addon_of(run)
    addon.take("rosahringur")
    _at_hp(game, run, 1)
    assert _lethal(game, run).dead              # utan bardaga: ekkert
    game, run = start()
    _fight(game, run)
    _at_hp(game, run, 1)
    assert _lethal(game, run).dead              # án stafsins: ekkert
    assert run.player.revive_hook is None


@pytest.mark.parametrize("ring_first", (True, False))
def test_rosahringur_before_madur(ring_first):
    from solhvorf.config import RUNES
    game, run = start()
    addon = addon_of(run)
    if ring_first:
        addon.take("rosahringur")
        run.take_rune("madur")
    else:
        run.take_rune("madur")
        addon.take("rosahringur")
    madur = _madur(run)
    _fight(game, run)
    got = _record(game, "player_died", "player_revived")
    _at_hp(game, run, 1)
    p = _lethal(game, run)                      # fyrsta banahögg: hringurinn
    assert not p.dead and p.hp == 1
    assert not madur.used and got["player_revived"] == []
    assert addon.ring_count == 1
    _at_hp(game, run, 1)
    p = _lethal(game, run)                      # næsta banahögg: Maður
    assert not p.dead and p.hp == RUNES["madur"]["hp"]
    assert madur.used and len(got["player_revived"]) == 1
    assert addon.ring_count == 1 and got["player_died"] == []
    _at_hp(game, run, 1)
    assert _lethal(game, run).dead              # þriðja: ekkert eftir
    assert len(got["player_died"]) == 1


def test_rosahringur_wrapper_removed_on_exit():
    game, run = start()
    addon = addon_of(run)
    run.take_rune("madur")
    addon.take("rosahringur")
    assert run.player.revive_hook is not None
    assert run.player.revive_hook != _madur(run).revive
    addon.on_exit()
    assert run.player.revive_hook == _madur(run).revive
    game, run = start()
    addon = addon_of(run)
    addon.take("rosahringur")
    addon.on_exit()
    assert run.player.revive_hook is None


def test_draumstafur_shows_path_at_once():
    game, run = start()
    addon = addon_of(run)
    before = _seen_rooms(run)
    path = st.boss_path(run.floor)
    assert run.floor.boss_room.state == "unseen"
    addon.take("draumstafur")
    assert run.floor.boss_room.state != "unseen"
    assert _seen_rooms(run) == before | {r.index for r in path}
    assert not run.reveal_map


def _tilberi(game, run):
    p = run.player
    t = run.spawn_enemy("tilberi", p.pos + Vector2(6, 0))
    run._flush_spawn_queue()
    return t


def test_thjofastafur_stolen_oil_returns_and_thief_glows():
    game, run = start()
    addon = addon_of(run)
    addon.take("thjofastafur")
    lam = run.player.lantern
    flush(game)
    before = lam.oil
    t = _tilberi(game, run)
    t.steal()
    assert lam.oil < before                 # stolið ...
    flush(game)
    assert lam.oil == pytest.approx(before)  # ... og komið aftur í sama skrefi
    assert id(t) in addon.marks
    assert addon.marks[id(t)][1] == pytest.approx(st.STAVES["thjofastafur"]["glow_ms"])
    steps = int(st.STAVES["thjofastafur"]["glow_ms"] / 1000 / FIXED_DT) + 5
    for _ in range(steps):
        addon.update(FIXED_DT)
    assert id(t) not in addon.marks


def test_thjofastafur_without_stave_oil_lost():
    game, run = start()
    lam = run.player.lantern
    flush(game)
    before = lam.oil
    _tilberi(game, run).steal()
    flush(game)
    assert lam.oil < before


def _seen_rooms(run):
    return {r.index for r in run.floor.rooms if r.state != "unseen"}


def _next_floor(game, run):
    run.ctx.biome_index += 1
    run.load_floor()
    flush(game)


def test_draumstafur_marks_only_boss_path():
    game, bare = start(classes=[])
    _next_floor(game, bare)
    plain = _seen_rooms(bare)
    game, run = start()
    addon_of(run).take("draumstafur")
    _next_floor(game, run)
    path = st.boss_path(run.floor)
    assert path and path[0] is run.floor.start_room and path[-1] is run.floor.boss_room
    seen = _seen_rooms(run)
    assert seen == plain | {r.index for r in path}
    assert run.floor.boss_room.state != "unseen"
    assert not run.reveal_map


def test_boss_path_is_connected_shortest():
    from solhvorf.world.generator import FloorGenerator
    for biome in (1, 2, 3):
        floor = FloorGenerator().generate(SEED, biome)
        path = st.boss_path(floor)
        conns = {frozenset(c) for c in floor.connections}
        for a, b in zip(path, path[1:]):
            assert frozenset((a.index, b.index)) in conns or b.index in a.connections


# ── Blaðið og valskjárinn ─────────────────────────
def test_elite_death_drops_one_page_on_free_floor():
    from solhvorf.entities.props import Chest, Npc, RuneStone, Stairs
    from solhvorf.world.floor import T_BONES, T_FLOOR, T_ICE
    for biome in (1, 2, 3):
        game, run = start(biome=biome)
        room = next(r for r in run.floor.rooms if r.type == "elite")
        wall = (room.x - 1) * TILE + TILE / 2, (room.y + 1) * TILE + TILE / 2
        kill_elite(game, run, pos=Vector2(wall))     # dó upp við vegg: fært á gólf
        ps = pages(run)
        assert len(ps) == 1
        page = ps[0]
        assert not isinstance(page, (Chest, RuneStone, Npc, Stairs))
        tx, ty = run.floor.tile_at(page.pos)
        assert run.floor.tiles[ty][tx] in (T_FLOOR, T_ICE, T_BONES)
        assert not run.floor.is_wall(tx, ty)
        assert (page.pos - Vector2(wall)).length() <= TILE * (st.STAVES["page_search_tiles"] + 1)
        # Önnur Elite-dauði á sömu hæð: ekkert nýtt blað.
        kill_elite(game, run)
        assert len(pages(run)) == 1


def test_non_elite_and_other_elite_drop_nothing():
    game, run = start()
    e = run.spawn_enemy("tilberi", run.player.pos + Vector2(30, 0), elite=False)
    run._flush_spawn_queue()
    e.die()
    flush(game)
    assert pages(run) == []


def _kill(game, run, enemy_id, pos):
    e = run.spawn_enemy(enemy_id, pos, elite=False)
    run._flush_spawn_queue()
    e.die()
    flush(game)
    return e


def test_haugbui_drops_page_draugur_does_not():
    """Samsetning bylgju 5: Haugbúi (P18) skilur eftir Rauðskinnublað, Draugur ekki."""
    assert "haugbui" in st.STAVES["page_enemies"]
    assert "draugur" not in st.STAVES["page_enemies"]
    game, run = start()
    _kill(game, run, "draugur", run.player.pos + Vector2(30, 0))
    assert pages(run) == []
    pos = run.player.pos + Vector2(-30, 0)
    _kill(game, run, "haugbui", pos)
    ps = pages(run)
    assert len(ps) == 1
    assert (ps[0].pos - pos).length() <= TILE * (st.STAVES["page_search_tiles"] + 1)


def test_haugbui_drops_nothing_when_all_owned():
    game, run = start()
    addon = addon_of(run)
    for sid in st.STAVE_IDS:
        addon.take(sid)
    _kill(game, run, "haugbui", run.player.pos + Vector2(-30, 0))
    assert pages(run) == []


def _open(game, run, page):
    from solhvorf.states.stave_choice import StaveChoiceState
    stand_at(run, page.pos)
    step(game, 12)                              # hit stop eftir dauða Elite líður hjá
    assert run.player.target_prop is page
    key(game, "e")
    top = game.stack.top
    assert isinstance(top, StaveChoiceState)
    return top


def test_e_opens_choice_with_two_distinct_unowned_and_pick_takes_once():
    game, run = start()
    addon = addon_of(run)
    addon.take("kaupaloki")
    kill_elite(game, run)
    page = pages(run)[0]
    state = _open(game, run, page)
    assert len(state.offer) == 2 and len(set(state.offer)) == 2
    assert not set(state.offer) & {"kaupaloki"}
    pick = state.offer[1]
    key(game, "2")
    assert game.stack.top is run
    assert addon.owned == ["kaupaloki", pick]
    assert pages(run) == [] and page not in run.props
    assert run.hud.banner_text == st.banner_text(pick)


def test_enter_and_ad_pick_focused():
    game, run = start()
    addon = addon_of(run)
    page = addon.drop_page(run.player.pos + Vector2(20, 0))
    state = _open(game, run, page)
    offer = list(state.offer)
    key(game, "d")
    assert state.focus == 1
    key(game, "a")
    assert state.focus == 0
    key(game, "return")
    assert addon.owned == [offer[0]]


def test_esc_leaves_page_and_same_offer_again():
    game, run = start()
    addon = addon_of(run)
    page = addon.drop_page(run.player.pos + Vector2(20, 0))
    state = _open(game, run, page)
    offer = list(state.offer)
    key(game, "escape")
    assert game.stack.top is run
    assert addon.owned == []
    assert pages(run) == [page]
    state = _open(game, run, page)
    assert state.offer == offer


def test_pop_any_time_no_duplicate_or_loss():
    game, run = start()
    addon = addon_of(run)
    page = addon.drop_page(run.player.pos + Vector2(20, 0))
    state = _open(game, run, page)
    step(game, 3)
    game.stack.pop()                            # lokað utan frá, ekkert valið
    assert addon.owned == [] and pages(run) == [page]
    state.choose(0)                             # skjár sem er farinn gerir ekkert
    assert addon.owned == []
    state = _open(game, run, page)
    sid = state.offer[0]
    assert state.choose(0)
    assert game.stack.top is run
    assert not state.choose(0) and not state.choose(1)
    assert not addon.choose(page, sid)
    assert addon.owned == [sid]
    assert not addon.take(sid)
    assert addon.owned.count(sid) == 1


def test_drop_page_api_and_five_six_owned():
    game, run = start()
    addon = addon_of(run)
    for sid in st.STAVE_IDS[:EXPECTED["staves"] - 1]:
        addon.take(sid)
    page = addon.drop_page(run.player.pos + Vector2(20, 0))
    assert page is not None and page in run.props
    state = _open(game, run, page)
    assert state.offer == [st.STAVE_IDS[EXPECTED["staves"] - 1]]
    key(game, "1")
    assert addon.owned == list(st.STAVE_IDS)
    assert addon.has(st.STAVE_IDS[EXPECTED["staves"] - 1])
    assert addon.drop_page(run.player.pos) is None
    kill_elite(game, run)
    assert pages(run) == []


def test_unused_page_disappears_when_nothing_left():
    game, run = start()
    addon = addon_of(run)
    for sid in st.STAVE_IDS[:5]:
        addon.take(sid)
    page = addon.drop_page(run.player.pos + Vector2(20, 0))
    addon.take(st.STAVE_IDS[5])
    assert pages(run) == [] and page.prompt_key is None


# ── Líftími ───────────────────────────────────────
def test_staves_persist_between_floors_and_reset_on_new_run():
    game, run = start()
    addon = addon_of(run)
    addon.take("ginfaxi")
    addon.take("kaupaloki")
    _next_floor(game, run)
    assert addon_of(run) is addon
    assert addon.owned == ["ginfaxi", "kaupaloki"]
    assert run.stat("dash_cd_mult", 1.0) == pytest.approx(0.85)
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=SEED, biome_index=1, addon_classes=stave_classes())
    run2 = game.stack.top
    assert addon_of(run2).owned == []
    assert run2.stat("dash_cd_mult", 1.0) == pytest.approx(1.0)


# ── HUD-táknin ────────────────────────────────────
def _hud_frames():
    from solhvorf.ui import layout
    out = {}
    for name, spec in layout.HUD.items():
        if "rect" in spec:
            out[name] = pygame.Rect(spec["rect"])
    x, y = layout.HUD["hearts"]["pos"]
    w, h = layout.HUD["hearts"]["size"]
    out["hearts"] = pygame.Rect(x, y, w * layout.HUD["hearts"]["max"], h)
    rx, ry = layout.HUD["runes"]["pos"]
    rw, rh = layout.HUD["runes"]["size"]
    n = layout.HUD["runes"]["max"]
    out["runes"] = pygame.Rect(rx - n * rw, ry - rh // 2, n * rw, rh)
    # Silfurtalan til hægri við silfurtáknið (sama hæð og ramminn).
    sx, sy, sw, sh = layout.HUD["silver"]["rect"]
    out["silver_text"] = pygame.Rect(sx, sy, 260, sh)
    return out


def test_hud_icons_below_silver_and_no_overlap():
    from solhvorf.ui import layout
    game, run = start()
    addon = addon_of(run)
    for sid in st.STAVE_IDS:
        addon.take(sid)
    rects = addon.icon_rects()
    assert len(rects) == EXPECTED["staves"]
    silver = pygame.Rect(layout.HUD["silver"]["rect"])
    for r in rects:
        assert r.top >= silver.bottom and r.left < 300
        for name, frame in _hud_frames().items():
            assert not r.colliderect(frame), name
    for a, b in zip(rects, rects[1:]):
        assert not a.colliderect(b) and a.y == b.y and a.x < b.x


def test_hud_draws_nothing_without_staves_and_only_in_icon_area():
    game, run = start()
    addon = addon_of(run)
    surf = pygame.Surface((1280, 720))
    surf.fill((0, 0, 0))
    addon.draw_screen(surf)
    assert pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255)).count() == 1280 * 720
    addon.take("draumstafur")
    addon.take("ginfaxi")
    for sid in addon.owned:
        addon._taken_at[sid] = -1000.0          # innkoman og bjarminn búin
    addon.draw_screen(surf)
    area = addon.icon_rects()[0].union(addon.icon_rects()[-1])
    drawn = pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255))
    drawn.invert()
    assert drawn.count() > 0
    bbox = drawn.get_bounding_rects()
    for r in bbox:
        assert area.contains(r)


def test_new_stave_pops_in_with_glow():
    game, run = start()
    addon = addon_of(run)
    addon.take("thjofastafur")
    surf = pygame.Surface((1280, 720))
    surf.fill((0, 0, 0))
    addon.draw_screen(surf)                     # innkoma: minni mynd + bjarmi
    early = pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255))
    early.invert()
    surf.fill((0, 0, 0))
    addon._taken_at["thjofastafur"] = -1000.0
    addon.draw_screen(surf)
    late = pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255))
    late.invert()
    assert early.count() > 0 and late.count() > 0
    assert early.get_bounding_rects() != late.get_bounding_rects()


# ── Slembiröð ─────────────────────────────────────
def test_own_rng_run_rng_untouched_and_reproducible():
    game, run = start()
    addon = addon_of(run)
    state = run.rng.getstate()
    page = addon.drop_page(run.player.pos + Vector2(20, 0))
    o1 = addon.page_offer(page)
    assert run.rng.getstate() == state
    kill_elite(game, run)                       # die() notar run.rng (loot) eins og áður ...
    state = run.rng.getstate()
    for p in pages(run):
        addon.page_offer(p)
    addon.drop_page(run.player.pos + Vector2(-20, 0))
    assert run.rng.getstate() == state          # ... en tilboð og blöð snerta hana ekki
    game2, run2 = start()
    page2 = addon_of(run2).drop_page(run2.player.pos + Vector2(20, 0))
    assert addon_of(run2).page_offer(page2) == o1
    assert st.offer([], SEED, 1, 0) == st.offer([], SEED, 1, 0)
    offers = {tuple(st.offer([], s, b, c)) for s in (1, 2, 3) for b in (1, 2) for c in (0, 1)}
    assert len(offers) > 1


def test_offer_rules():
    for owned_n in range(7):
        owned = list(st.STAVE_IDS[:owned_n])
        o = st.offer(owned, SEED, 2, 3)
        assert len(o) == min(2, 6 - owned_n)
        assert len(set(o)) == len(o)
        assert not set(o) & set(owned)


# ── Textar ────────────────────────────────────────
def test_texts_from_stave_text_and_fit_on_page():
    from solhvorf.states import stave_choice as sc
    game = make_game()
    assets = game.assets
    inner = sc.page_inner_rect()
    for sid in st.STAVE_IDS:
        lines = sc.page_text_lines(assets, sid)
        texts = [t for t, *_ in lines]
        assert texts[0] == st.STAVE_TEXT[sid]["name"]
        assert " ".join(texts[1:]).count(st.STAVE_TEXT[sid]["origin"].split()[0]) >= 1
        for text, (x, y), size, _ in lines:
            w, h = assets.font(size).size(text)
            r = pygame.Rect(0, 0, w, h)
            r.center = (x, y)
            assert inner.contains(r), (sid, text)
        assert sc.glyph_rect_local().bottom < lines[0][1][1]
    assert "{" not in "".join(st.effect_text(s) + st.banner_text(s) for s in st.STAVE_IDS)
    assert st.effect_text("kaupaloki").startswith("+25%")
    from solhvorf import strings
    assert strings.PROMPTS[st.STAVE_PROMPT_KEY]


def test_effect_text_follows_config(monkeypatch):
    monkeypatch.setitem(st.STAVES["ginfaxi"], "mul", 0.6)
    assert "40%" in st.effect_text("ginfaxi")


# ── Teikning og senur ─────────────────────────────
def test_choice_draws_and_world_draws():
    game, run = start()
    addon = addon_of(run)
    page = addon.drop_page(run.player.pos + Vector2(20, 0))
    addon.take("rosahringur")
    run.game.events.emit("doors_locked", index=1)
    flush(game)
    _hit(game, run)
    t = _tilberi(game, run)
    addon.take("thjofastafur")
    t.steal()
    flush(game)
    step(game, 4)                               # step_frame teiknar líka
    _open(game, run, page)
    for _ in range(20):
        step(game)
    surf = pygame.Surface((1280, 720))
    game.stack.draw(surf, 0.5)


@pytest.mark.slow
def test_smoke_6000():
    from solhvorf.game import Game
    assert Game(headless=True).run(smoke_steps=6000) == 0
