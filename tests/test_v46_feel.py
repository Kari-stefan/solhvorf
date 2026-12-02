# tests/test_v46_feel.py: V46 · Game feel II og minna svart (PLAN-V3.md, V46)
import time

import pygame
import pytest
from pygame.math import Vector2

from _state_helpers import game, run_game  # noqa: F401
from solhvorf import addons
from solhvorf.config import DMG_NUM, FIXED_DT, HUB, PARTICLES, SCALE, TILE, VIEW, WINDOW

NEW_PRESETS = ("dust_step", "spark_wall", "snow_puff", "ash_puff", "ecto", "bone_chip",
               "coin_burst", "heal")


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def _base():
    from solhvorf.scenes import base
    return base


def new_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def _run(game, biome=1, test_room=False):
    base = _base()
    base.veteran(game)
    run = base.new_run(game, biome=biome, test_room=test_room)
    base.protect(run)
    return run


class EmitSpy:
    """Skráir (forskrift, fjöldi) hverrar emit-köllunar á run.particles."""

    def __init__(self, ps):
        self.calls = []
        real = ps.emit

        def emit(preset, pos, *a, **k):
            before = ps.emitted
            real(preset, pos, *a, **k)
            self.calls.append((preset, ps.emitted - before, k))
        ps.emit = emit

    def presets(self):
        return [c[0] for c in self.calls]

    def count(self, preset):
        return sum(n for p, n, _ in self.calls if p == preset)


def _vfx(run):
    return run.addons.get("vfx")


# ── 1 · Damage-tölur ──────────────────────────────
def test_dark_hit_gray_with_moon(game):
    from solhvorf.render.fx import DMG_DARK_COLOR, DamageNumbers
    dn = DamageNumbers(game.assets)
    lit = dn.spawn(6, (100, 100))
    dark = dn.spawn(6, (200, 100), dark=True)
    assert DMG_DARK_COLOR == "#8B90A3"
    assert dark.color == DMG_DARK_COLOR and lit.color != DMG_DARK_COLOR
    plain = dn.image(6, dark.size, dark.color, scale=2)
    moon = dn.image(6, dark.size, dark.color, scale=2, moon=True)
    assert moon.get_width() > plain.get_width()
    # Tunglið er vinstra megin: grár pixill í vinstri hluta myndarinnar (fyrir framan töluna)
    gray = pygame.Color(DMG_DARK_COLOR)
    w = moon.get_width() - plain.get_width()
    cols = {tuple(moon.get_at((x, y)))[:3] for x in range(w) for y in range(moon.get_height())
            if moon.get_at((x, y)).a}
    assert (gray.r, gray.g, gray.b) in cols
    # Teiknað: grái liturinn sést á skjánum
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    dn.draw(surf, (0, 0))
    x, y = dn.screen_pos(dark, (0, 0))
    box = pygame.Rect(0, 0, 80, 40)
    box.center = (round(x), round(y))
    seen = {tuple(surf.get_at((i, j)))[:3] for i in range(box.left, box.right)
            for j in range(box.top, box.bottom)}
    assert (gray.r, gray.g, gray.b) in seen


def test_hits_on_same_target_merge_within_250_ms(game):
    from solhvorf.render.fx import DamageNumbers
    dn = DamageNumbers(game.assets)
    a, b = object(), object()
    n1 = dn.spawn(5, (0, 0), key=a)
    dn.update(0.2)
    n2 = dn.spawn(7, (0, 0), crit=True, key=a)
    assert n2 is n1 and dn.count == 1
    assert n1.amount == 12 and n1.crit and n1.age_ms == 0.0
    dn.spawn(3, (0, 0), key=b)                  # önnur vera: ný tala
    assert dn.count == 2
    dn.update(0.251)
    n3 = dn.spawn(4, (0, 0), key=a)             # eftir 250 ms: ný tala
    assert n3 is not n1 and dn.count == 3 and n1.amount == 12
    dn.clear()
    dn.spawn(5, (0, 0))
    dn.spawn(5, (0, 0))                         # án key: engin samlagning
    assert dn.count == 2


def _ink_rect(surf, bg):
    """Rammi pixla sem eru ekki bakgrunnslitur."""
    m = pygame.mask.from_threshold(surf, bg, (1, 1, 1, 255))
    m.invert()
    rects = m.get_bounding_rects()
    assert rects
    r = rects[0].unionall(rects[1:]) if len(rects) > 1 else rects[0]
    return r


def test_number_pop_then_settle_on_2px_grid(game):
    from solhvorf.render.fx import DMG_POP_MS, DamageNumbers
    dn = DamageNumbers(game.assets)
    bg = (60, 60, 60)
    for crit, big, small in ((False, 4, 2), (True, 6, 4)):
        dn.clear()
        num = dn.spawn(12, (101.3, 87.7), crit=crit, direction=(1, 0))
        assert num.scale == big
        surf = pygame.Surface(WINDOW)
        surf.fill(bg)
        dn.draw(surf, (3, 5))
        r0 = _ink_rect(surf, bg)
        dn.update((DMG_POP_MS + 1) / 1000.0)
        assert num.scale == small
        surf.fill(bg)
        dn.draw(surf, (3, 5))
        r1 = _ink_rect(surf, bg)
        assert r0.h * small == r1.h * big           # sama mynd, stærri kvarði
        for r in (r0, r1):
            assert r.x % 2 == 0 and r.y % 2 == 0    # 2 px net
        assert r1.w % 2 == 0 and r1.h % 2 == 0
    # Hliðrun 4 px frá höggstefnu (heims-px)
    assert num.offset == Vector2(4, 0)
    assert DMG_NUM["size"] == 14 and DMG_NUM["crit_size"] == 20 and DMG_NUM["rise_px"] == 20


# ── 2 · Agnir ─────────────────────────────────────
class _Fake:
    """Staðgengill veru (hashable, eins og verur leiksins)."""

    def __init__(self, **kw):
        self.__dict__.update(kw)


def _creature(sprite, lit=True, moving=True, pos=(0, 0), radius=6, anim_dist=0.0):
    return _Fake(alive=True, dead=False, sprite=sprite, lit=lit, moving=moving,
                 pos=Vector2(pos), radius=radius, anim_dist=anim_dist)


def test_22_presets_and_triggers():
    from solhvorf.render.particles import PRESETS
    assert set(PRESETS) == set(PARTICLES) and len(PRESETS) == 22
    for k in NEW_PRESETS:
        assert k in PRESETS
        assert all(c.upper() not in ("#D8413A", "#FF3B4E") for c in PRESETS[k]["colors"])
    seen = set()
    for biome in (1, 2, 3):
        game = new_game()
        try:
            run = _run(game, biome=biome)
            base = _base()
            base.step(game, 3)
            spy = EmitSpy(run.particles)
            room = base.room_of(run, "combat")
            game.events.emit("room_cleared", index=room.index, seals=1)
            game.events.flush()
            gust = {1: "dust_step", 2: "snow_puff", 3: "ash_puff"}[biome]
            assert spy.count(gust) == 10 * len(room.doors)
            seen.add(gust)
            if biome != 1:
                continue
            p = Vector2(run.player.pos)
            game.events.emit("projectile_hit_wall", pos=Vector2(p))
            game.events.emit("enemy_killed", enemy_id="draugur", elite=False, lit=True,
                             pos=Vector2(p))
            game.events.emit("pickup_taken", kind="silver", amount=3, pos=Vector2(p))
            run.player.hp = max(1, run.player.max_hp - 2)
            game.events.emit("hp_changed", hp=run.player.hp, max_hp=run.player.max_hp)
            game.events.flush()
            run.player.heal(1)
            game.events.flush()
            assert spy.count("spark_wall") == PARTICLES["spark_wall"]["count"]
            assert spy.count("bone_chip") == PARTICLES["bone_chip"]["count"]
            assert spy.count("coin_burst") == 3
            assert spy.count("heal") == PARTICLES["heal"]["count"]
            seen |= {"spark_wall", "bone_chip", "coin_burst", "heal"}
            # Svífandi draugur og þungstígur Hurðaskellir á ferð við Sunnu (upplýstir, á
            # sýnilegu tile): verurnar eru færðar beint (gervigreind þeirra ræður ekki prófinu)
            p = Vector2(run.player.pos)
            room = run.floor.room_at(p) or base.room_of(run, "start")
            ghost = base.add_enemy(run, "draugur", p + Vector2(20, 0), room=room)
            heavy = base.add_enemy(run, "hurdaskellir", p + Vector2(-20, 0), room=room)
            vfx = _vfx(run)
            for _ in range(60):
                for e in (ghost, heavy):
                    e.pos.x += 0.5
                    e.anim_dist += 1.5
                    e.moving = True
                    e.lit = True
                vfx._track_creatures(FIXED_DT)
            assert spy.count("ecto") == 6
            steps = [c for c in spy.calls if c[0] == "dust_step"
                     and c[1] == PARTICLES["dust_step"]["count"]]
            assert len(steps) == int(60 * 1.5 // 6)     # eitt ryk á hvert skref (STRIDE 6)
            seen |= {"ecto", "dust_step"}
        finally:
            game.close()
    assert seen == set(NEW_PRESETS)


def test_heavy_steps_and_bones_read_creature_traits():
    from solhvorf.addons.vfx import bones_of, heavy_steps
    for name in ("natttroll", "gryla", "haugbui", "hurdaskellir", "thorgeirsboli",
                 "skeljaskrimsli", "skyrgamur"):
        from solhvorf.config import BOSSES, ENEMIES
        cfg = ENEMIES.get(name) or BOSSES.get(name)
        assert heavy_steps(name, cfg["radius"]), name
    # Leppalúði (Elite 3. hæðar, grunnvera Hurðaskellir): sprite „leppaludi“, radíus
    # grunnverunnar
    from solhvorf.config import ENEMIES
    assert heavy_steps("leppaludi", ENEMIES["hurdaskellir"]["radius"])
    for name in ("draugur", "skotta", "stufur", "utburdur", "sending"):
        from solhvorf.config import ENEMIES
        assert not heavy_steps(name, ENEMIES[name]["radius"]), name
    for name in ("draugur", "utburdur", "haugbui", "afturganga", "svipur"):
        assert bones_of(name), name
    for name in ("nykur", "stufur", "utilegumadur", None):
        assert not bones_of(name), name


def test_ecto_never_from_unlit_creature():
    game = new_game()
    try:
        run = _run(game)
        _base().step(game, 2)
        vfx = _vfx(run)
        spy = EmitSpy(run.particles)
        p = Vector2(run.player.pos)
        ghost = _creature("draugur", lit=False, pos=p)
        run.enemies[:] = [ghost]
        for _ in range(120):
            vfx._track_creatures(FIXED_DT)
        assert spy.count("ecto") == 0
        ghost.lit = True
        for _ in range(60):
            vfx._track_creatures(FIXED_DT)
        assert spy.count("ecto") == 6               # 6/s
        ghost.moving = False
        for _ in range(60):
            vfx._track_creatures(FIXED_DT)
        assert spy.count("ecto") == 6
        run.enemies[:] = []
    finally:
        game.close()


def test_dash_still_exact_count(run_game):
    run = run_game.stack.top
    run_game.step_frame(FIXED_DT, [])
    run.particles.clear()
    before = run.particles.count
    run.player.move_input = Vector2(1, 0)
    assert run.player.dash()
    run_game.events.flush()
    assert run.particles.count == before + PARTICLES["dash"]["count"]


def test_last_kill_door_dust_and_no_slowmo():
    """Síðasta dráp herbergis: rykgusa (10 agnir) við hverjar dyr; hægagangurinn var skorinn
    (ákvörðun aðallotu), svo tími leiksins breytist ekki."""
    from solhvorf.config import SLOWMO
    assert "room_clear_scale" not in SLOWMO and "room_clear_ms" not in SLOWMO
    game = new_game()
    try:
        run = _run(game)
        _base().step(game, 2)
        spy = EmitSpy(run.particles)
        room = _base().room_of(run, "combat")
        run.slowmo_ms = 0.0
        game.events.emit("room_cleared", index=room.index, seals=1)
        game.events.flush()
        assert run.slowmo_ms == 0.0 and run.time_scale == 1.0
        assert spy.count("dust_step") == 10 * len(room.doors)
        assert all(n == 10 for p, n, _ in spy.calls if p == "dust_step")
    finally:
        game.close()


def test_low_oil_bar_twitch_once():
    from solhvorf.ui.layout import HUD as L
    game = new_game()
    try:
        run = _run(game)
        _base().step(game, 2)
        hud = run.hud
        frame = pygame.Rect(L["oil_bar"]["rect"])
        rest = hud.oil_fill_rect()
        spy = EmitSpy(run.particles)
        game.events.emit("oil_low")
        game.events.flush()
        assert spy.count("ember") == 6
        heights = []
        for _ in range(12):
            r = hud.oil_fill_rect()
            assert frame.contains(r)
            heights.append(r.h)
            hud.update(FIXED_DT)
        assert min(heights) == rest.h - 2 and heights[0] == rest.h
        dips = sum(1 for a, b in zip(heights, heights[1:]) if a == rest.h and b < rest.h)
        assert dips == 1
        assert hud.oil_fill_rect() == rest and hud._oil_twitch is None
    finally:
        game.close()


# ── 5 · Bergmassinn ───────────────────────────────
def _draw(game, run):
    run.draw(game.screen, 1.0)
    return run.camera.offset(1.0)


def test_void_only_where_lightmap_black():
    game = new_game()
    try:
        run = _run(game)
        _base().step(game, 5)
        cam = _draw(game, run)
        lm = run.lightmap.surface
        void = run.addons.get("void")
        em = pygame.Surface(VIEW)
        em.fill((0, 0, 0))
        void.draw_emissive(em, cam, 1.0)
        lmb = pygame.image.tobytes(lm, "RGB")
        emb = pygame.image.tobytes(em, "RGB")
        lit_changed = drawn = black = 0
        for i in range(0, len(lmb), 3):
            if lmb[i] or lmb[i + 1] or lmb[i + 2]:
                lit_changed += emb[i] or emb[i + 1] or emb[i + 2]
            else:
                black += 1
                drawn += bool(emb[i] or emb[i + 1] or emb[i + 2])
        assert lit_changed == 0
        assert black > 0 and drawn > 0.4 * black
        assert lm.get_colorkey() is None            # lightmap óbreytt eftir teikningu
        # Heild: pixlar heimsins þar sem lightmap > 0 eru eins með og án viðbótarinnar
        world_with = game.renderer.world.copy()
        hooks = run.addons._hooks
        saved = hooks["draw_emissive"]
        hooks["draw_emissive"] = tuple(f for f in saved if f.__self__ is not void)
        run.draw(game.screen, 1.0)
        hooks["draw_emissive"] = saved
        without = pygame.image.tobytes(game.renderer.world, "RGB")
        with_b = pygame.image.tobytes(world_with, "RGB")
        lm_now = pygame.image.tobytes(run.lightmap.surface, "RGB")
        for i in range(0, len(lm_now), 3):
            if lm_now[i] or lm_now[i + 1] or lm_now[i + 2]:
                assert with_b[i:i + 3] == without[i:i + 3]
    finally:
        game.close()


def test_void_nothing_in_test_room():
    game = new_game()
    try:
        run = _run(game, test_room=True)
        _base().step(game, 2)
        em = pygame.Surface(VIEW)
        em.fill((0, 0, 0))
        run.addons.get("void").draw_emissive(em, run.camera.offset(1.0), 1.0)
        assert pygame.mask.from_threshold(em, (0, 0, 0), (1, 1, 1, 255)).count() \
            == VIEW[0] * VIEW[1]
    finally:
        game.close()


def _void_frame(run, cam, lm_black=True):
    void = run.addons.get("void")
    if lm_black:
        run.lightmap.surface.fill((0, 0, 0))
    em = pygame.Surface(VIEW)
    em.fill((0, 0, 0))
    void.draw_emissive(em, cam, 1.0)
    return em


def test_void_max_channel_24_and_parallax():
    from solhvorf.addons import void as void_mod
    for biome in (1, 2, 3):
        game = new_game()
        try:
            run = _run(game, biome=biome)
            _base().step(game, 2)
            _draw(game, run)
            pat = run.addons.get("void").pattern()
            assert pat.get_size() == (64, 64)
            cols = {tuple(pat.get_at((x, y)))[:3] for x in range(64) for y in range(64)}
            assert len(cols) == 2 and void_mod.DARK in cols
            assert max(max(c) for c in cols) <= 24
            e1 = _void_frame(run, (100, 50))
            e2 = _void_frame(run, (102, 50))         # myndavél +2 px → mynstur +1 px
            e3 = _void_frame(run, (100, 54))
            assert max(max(tuple(e1.get_at((x, y)))[:3]) for x in range(0, VIEW[0], 7)
                       for y in range(0, VIEW[1], 5)) <= 24
            cx, cy = VIEW[0] // 2, VIEW[1] // 2
            for dx in range(-40, 40, 3):
                for dy in range(-20, 20, 3):
                    x, y = cx + dx, cy + dy
                    assert e2.get_at((x, y)) == e1.get_at((x + 1, y))
                    assert e3.get_at((x, y)) == e1.get_at((x, y + 2))
            # Dekking: miðjan full, svo 4 dither-þrep út að jaðrinum (yst svart)
            lv = {void_mod.edge_level(x, y, *VIEW) for x in range(0, VIEW[0], 4)
                  for y in range(0, VIEW[1], 4)}
            assert lv == {0, 1, 2, 3, 4}
            assert e1.get_at((2, 2))[:3] == (0, 0, 0) or e1.get_at((3, 2))[:3] == (0, 0, 0)
        finally:
            game.close()


def test_void_frame_time():
    """Tímapróf: einn rammi bergmassans (best af þremur lotum á 60 römmum)."""
    game = new_game()
    try:
        run = _run(game)
        _base().step(game, 5)
        cam = _draw(game, run)
        void = run.addons.get("void")
        em = pygame.Surface(VIEW)
        void.draw_emissive(em, cam, 1.0)
        best = None
        for _ in range(3):
            t0 = time.perf_counter()
            for i in range(60):
                void.draw_emissive(em, (cam[0] + i % 5, cam[1]), 1.0)
            ms = (time.perf_counter() - t0) * 1000.0 / 60
            best = ms if best is None else min(best, ms)
        print(f"void: {best:.3f} ms á ramma")
        assert best < 1.0, best
    finally:
        game.close()


def _black_share(surf):
    m = pygame.mask.from_threshold(surf, (0, 0, 0), (1, 1, 1, 255))
    w, h = surf.get_size()
    return m.count() / (w * h)


def _scene_shot(name, select=None):
    from solhvorf import scenes
    scenes.discover()
    addons.select(select)
    game = new_game()
    try:
        sc = scenes.SCENES[name]
        sc.func(game)
        for _ in range(max(1, sc.steps)):
            game.step_frame(FIXED_DT, [])
        return game.screen.copy()
    finally:
        game.close()
        addons.select(None)


def test_black_share_fight_b1():
    from solhvorf.addons import addon_name, discover
    after = _black_share(_scene_shot("fight_b1"))
    names = [addon_name(c) for c in discover() if addon_name(c) != "void"]
    before = _black_share(_scene_shot("fight_b1", select=names))
    print(f"fight_b1 alsvart: án void {before:.1%}, með {after:.1%}")
    assert before > 0.5
    assert after <= 0.35


# ── 6 · Baðstofan ─────────────────────────────────
def _hub_game():
    from solhvorf.states.hub import HubState
    game = new_game()
    game.stack.switch(HubState(game))
    return game, game.stack.top


def test_hub_surround_and_positions_unchanged():
    from solhvorf.states.hub import ROOM_PAD, SURROUND_COLORS
    game, hub = _hub_game()
    try:
        floor = hub.floor
        assert (floor.w, floor.h) == HUB["size_tiles"] == (20, 12)
        assert floor.tile_at(hub.amma.pos) == HUB["amma"]
        assert floor.tile_at(hub.chest.pos) == HUB["weapon_chest"]
        assert floor.tile_at(hub.door.pos) == HUB["door"]
        assert floor.tile_at(hub.hearth.pos) == HUB["hearth"]
        assert ROOM_PAD == (8, 26, 8, 8)
        for _ in range(3):
            game.step_frame(FIXED_DT, [])
        hub.draw(game.screen, 1.0)
        ox, oy = hub.camera.offset()
        room = pygame.Rect((hub.room.origin[0] - ox) * SCALE, (hub.room.origin[1] - oy) * SCALE,
                           hub.room.size[0] * SCALE, hub.room.size[1] * SCALE)
        # Utan herbergis: ekki lengur svart (nema dither-pixlar), litir umgjarðarinnar
        band = pygame.Rect(room.left - 120, room.centery - 40, 100, 80)
        cols = [tuple(game.screen.get_at((x, y)))[:3] for x in range(band.left, band.right, 2)
                for y in range(band.top, band.bottom, 2)]
        assert sum(c != (0, 0, 0) for c in cols) > 0.9 * len(cols)
        assert {c for c in cols} <= set(SURROUND_COLORS) | {(0, 0, 0)}
        # Innan herbergis: eins og án umgjarðar
        with_room = game.screen.subsurface(room).copy()
        img, at = hub.room.surround(hub.camera.offset())
        hub.room._surround = (pygame.Surface((1, 1)), at)
        hub.draw(game.screen, 1.0)
        assert pygame.image.tobytes(game.screen.subsurface(room), "RGB") == \
            pygame.image.tobytes(with_room, "RGB")
        corner = tuple(game.screen.get_at((band.centerx, band.centery)))[:3]
        assert corner == (0, 0, 0)                  # án umgjarðar: svart
    finally:
        game.close()


# ── 7 · Myndavélin ────────────────────────────────
def test_camera_pulls_to_room_center():
    from solhvorf.addons.camfeel import room_pull
    from solhvorf.core.camera import LOOK_MAX_PX
    game = new_game()
    try:
        run = _run(game)
        base = _base()
        room = run.floor.room_at(run.player.pos)
        assert room is not None
        assert room.w * TILE < VIEW[0] and room.h * TILE < VIEW[1]
        p = Vector2((room.x + 1.5) * TILE, (room.y + 1.5) * TILE)
        base.put_player(run, p)
        center = Vector2((room.x + room.w / 2) * TILE, (room.y + room.h / 2) * TILE)
        assert room_pull(room, p) == (center - p) * 0.5
        mouse = (VIEW[0] * SCALE // 2 + 120, VIEW[1] * SCALE // 2 - 60)
        game.input.mouse_pos = mouse
        run.player.iframes_ms = 1e9
        for _ in range(150):
            base.protect(run)
            game.step_frame(FIXED_DT, [])
        assert run.player.pos == p
        ox, oy = run.camera.offset()
        mid = Vector2(ox + VIEW[0] / 2, oy + VIEW[1] / 2)
        want = p * 0.5 + center * 0.5
        world = (run.floor.w * TILE, run.floor.h * TILE)       # klemmt við jaðra hæðar
        want = Vector2(min(max(want.x, VIEW[0] / 2), world[0] - VIEW[0] / 2),
                       min(max(want.y, VIEW[1] / 2), world[1] - VIEW[1] / 2))
        assert abs(mid.x - want.x) <= LOOK_MAX_PX + 1 and abs(mid.y - want.y) <= LOOK_MAX_PX + 1
        assert (mid - p).length() > LOOK_MAX_PX + 1       # meira en framsýnin ein
        # Mús hittir enn punktinn undir bendlinum og myndavélin er kyrr
        aims, offs = [], []
        for _ in range(20):
            base.protect(run)
            game.step_frame(FIXED_DT, [])
            aims.append(Vector2(run.player.aim))
            offs.append(run.camera.offset())
        assert len(set(offs)) == 1 and all(a == aims[0] for a in aims)
        sx, sy = (aims[0].x - offs[0][0]) * SCALE, (aims[0].y - offs[0][1]) * SCALE
        assert abs(sx - mouse[0]) <= SCALE and abs(sy - mouse[1]) <= SCALE
        # Prufuherbergi og gangar: ekkert tog
        assert room_pull(None, p) == Vector2(0, 0)
    finally:
        game.close()


# ── Engin ný Surface í stöðugu ástandi ────────────
class _Count:
    def __init__(self, monkeypatch):
        self.n = 0
        Real = pygame.Surface
        spy = self

        class Counted(Real):
            def __init__(self, *a, **k):
                spy.n += 1
                super().__init__(*a, **k)
        monkeypatch.setattr(pygame, "Surface", Counted)


def test_no_new_surfaces_steady_state(monkeypatch):
    from solhvorf.render.fx import DamageNumbers
    game = new_game()
    try:
        run = _run(game)
        _base().step(game, 5)
        cam = _draw(game, run)
        void = run.addons.get("void")
        em = pygame.Surface(VIEW)
        dn = DamageNumbers(game.assets)
        target = object()
        screen = pygame.Surface(WINDOW)

        def numbers():
            dn.spawn(12, (100, 100), key=target, dark=True, direction=(1, 1))
            for _ in range(40):
                dn.draw(screen, cam)
                dn.update(FIXED_DT)
        void.draw_emissive(em, cam, 1.0)
        numbers()
        count = _Count(monkeypatch)
        for i in range(60):
            void.draw_emissive(em, (cam[0] + i, cam[1] - i), 1.0)
        numbers()
        monkeypatch.undo()
        assert count.n == 0
    finally:
        game.close()
    game, hub = _hub_game()
    try:
        for _ in range(3):
            game.step_frame(FIXED_DT, [])
        hub.draw(game.screen, 1.0)
        size = hub.room.cache_size()
        count = _Count(monkeypatch)
        em = pygame.Surface(VIEW)
        for _ in range(30):
            hub.room.draw_emissive(em, hub.camera.offset(), 1.0)
        monkeypatch.undo()
        assert count.n == 1 and hub.room.cache_size() == size   # aðeins em hér að ofan
    finally:
        game.close()
