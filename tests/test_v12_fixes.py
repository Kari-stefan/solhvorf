# tests/test_v12_fixes.py: V12 · skyndilagfæringar á útliti (PLAN-V3.md, 6. kafli)
import os
import types

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from solhvorf import addons  # noqa: E402
from solhvorf.addons import atmosphere as atm  # noqa: E402
from solhvorf.addons import detail  # noqa: E402
from solhvorf.addons import show_gryla as sg  # noqa: E402
from solhvorf.addons import show_natttroll as sn  # noqa: E402
from solhvorf.addons.atmosphere import AtmosphereAddon  # noqa: E402
from solhvorf.addons.detail import DetailAddon  # noqa: E402
from solhvorf.addons.show_gryla import ShowGrylaAddon  # noqa: E402
from solhvorf.config import FIXED_DT, TILE, VIEW, WORLD  # noqa: E402
from solhvorf.render import dither  # noqa: E402
from solhvorf.render.particles import ParticleSystem  # noqa: E402
from solhvorf.world.floor import T_FLOOR, T_ICE  # noqa: E402

SEED = WORLD["fallback_seed"]


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def _game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def start_run(classes, biome=1, test_room=False):
    from solhvorf.states.run import RunState
    game = _game()
    run = RunState(game)
    game.stack.switch(run, seed=SEED, biome_index=biome, test_room=test_room,
                      addon_classes=classes)
    run.player.iframes_ms = 1e9
    run.player.lantern.drain_mult = 0.0
    return game, run


def lum(c):
    return c[0] + c[1] + c[2]


def colors_of(surf):
    data = pygame.image.tobytes(surf, "RGB")
    return {data[i:i + 3] for i in range(0, len(data), 3)}


def rgb_set(colors):
    return {bytes(c) for c in colors}


# ── 1 · Sunna ekki yfirlýst ───────────────────────────
def _halo_layer(game, run, keep, monkeypatch):
    """Bjarmalag atmosphere strax á eftir _draw_halos og gatinu, á undan _draw_flames og
    _draw_lamp (logi og ljómi lampans eru teiknuð inni í skuggamyndinni)."""
    a = run.addons.get("atmosphere")
    monkeypatch.setattr(atm, "SUNNA_HALO_KEEP", keep)
    shots = []
    orig = a._draw_flames

    def spy(layer, *args):
        shots.append(layer.copy())
        return orig(layer, *args)

    a._draw_flames = spy
    try:
        run.particles.clear()
        run.draw(game.screen, 1.0)
    finally:
        del a._draw_flames
    assert len(shots) == 1
    return shots[0]


def _sunna_mask(run, monkeypatch):
    """Skuggamynd Sunnu eins og Player.draw teiknar hana (án skugga á gólfinu)."""
    p = run.player
    monkeypatch.setattr(p, "draw_shadow", lambda *a, **k: None)
    surf = pygame.Surface(VIEW, pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    p.draw(surf, run.camera.offset(1.0), 1.0)
    return pygame.mask.from_surface(surf)


def test_sunna_not_overlit(monkeypatch):
    assert atm.SUNNA_HALO_KEEP == 64
    game, run = start_run((AtmosphereAddon,), biome=1)
    try:
        lamp = run.player.lantern
        lamp.oil = float(lamp.max_oil)                   # fullt lýsi
        for _ in range(5):
            run.update(FIXED_DT)
        run.draw(game.screen, 1.0)
        mask = _sunna_mask(run, monkeypatch)
        assert mask.count() > 40
        holed = _halo_layer(game, run, 64, monkeypatch)
        full = _halo_layer(game, run, 255, monkeypatch)
        inside = [(x, y) for y in range(VIEW[1]) for x in range(VIEW[0])
                  if mask.get_at((x, y))]
        s_hole = sum(lum(holed.get_at(pt)) for pt in inside)
        s_full = sum(lum(full.get_at(pt)) for pt in inside)
        assert s_full > 2000                              # bjarmi lampans liggur á Sunnu
        assert s_hole <= 0.30 * s_full
        # utan skuggamyndarinnar: bæti fyrir bæti eins
        for layer in (holed, full):
            mask.to_surface(layer, setcolor=(0, 0, 0), unsetcolor=None)
        assert pygame.image.tobytes(holed, "RGB") == pygame.image.tobytes(full, "RGB")
    finally:
        game.close()


def test_silhouette_cache_is_weak_and_bounded():
    frame = pygame.Surface((8, 8), pygame.SRCALPHA)
    frame.fill((0, 0, 0, 0))
    frame.fill((200, 100, 50, 255), (2, 2, 3, 3))
    a = atm._silhouette(frame)
    assert atm._silhouette(frame) is a                    # einu sinni per rammamynd
    assert not isinstance(a, pygame.Surface)              # engin ný Surface í bardaga
    assert a.get_at((3, 3)) and not a.get_at((0, 0)) and a.count() == 9
    frames = []
    for _ in range(atm.SUNNA_SIL_MAX + 10):
        f = pygame.Surface((2, 2), pygame.SRCALPHA)
        frames.append(f)
        atm._silhouette(f)
    assert len(atm._SILS) <= atm.SUNNA_SIL_MAX
    n = len(atm._SILS)
    del frames, f
    import gc
    gc.collect()
    assert len(atm._SILS) < n                             # veik tilvísun


# ── 2 · engar agnir í óséðu ───────────────────────────
def test_accept_keeps_particle_rng():
    area = (0.0, 0.0, 640.0, 360.0)

    def accept(x, y):
        return x < 200

    out = []
    for flt in (None, accept):
        ps = ParticleSystem(capacity=100000, seed=1234)
        for i in range(120):
            ps.emit_rate("ambient", (0, 0), FIXED_DT * 3, color=(200, 220, 255), area=area,
                         drift=(3.0, -2.0), accept=flt)
            ps.emit("hit", (100 + i, 50), color=(255, 255, 255), accept=flt)
            ps.emit("boss_death", (300, 100 + i), count=9, accept=flt)
            ps.update(FIXED_DT)
        for _ in range(60):
            ps.update(FIXED_DT)                           # bylgjur boss_death koma
        out.append((ps.rng.getstate(), ps.emitted))
    (s_all, n_all), (s_flt, n_flt) = out
    assert s_all == s_flt                                 # sama slembiröð
    assert 0 < n_flt < n_all                              # síunin hafnaði ögnum


def test_accept_rejects_at_spawn_position():
    ps = ParticleSystem(capacity=1000, seed=7)
    seen = []

    def accept(x, y):
        seen.append((x, y))
        return y < 30

    ps.emit("ember", (0, 0), count=50, area=(0, 0, 10, 60), accept=accept)
    assert len(seen) == 50
    assert ps.count == sum(1 for _x, y in seen if y < 30)
    assert all(y < 30 for y in ps.y)


def test_ambient_only_on_seen_tiles():
    """Samsetningarpróf (stenst eftir bút V12 í states/run.py): 600 skref í
    fight_b1-uppstillingu; hver ambient-ögn verður til á tile í floor.seen."""
    from solhvorf.scenes import base as sb
    game = _game()
    try:
        run, _ = sb.setup_fight_b1(game, oil=68)
        ps = run.particles
        current = {"preset": None}
        spawned = []
        orig_emit, orig_spawn = ps._emit_now, ps._spawn

        def emit_now(preset, *args, **kw):
            current["preset"] = preset
            try:
                return orig_emit(preset, *args, **kw)
            finally:
                current["preset"] = None

        def spawn(x, y, *args):
            if current["preset"] == "ambient":
                spawned.append(((int(x) // TILE, int(y) // TILE) in run.floor.seen, x, y))
            return orig_spawn(x, y, *args)

        ps._emit_now = emit_now
        ps._spawn = spawn
        for _ in range(600):
            sb.protect(run)
            game.step_frame(FIXED_DT, [])
        assert spawned                                    # ambient varð til
        bad = [(x, y) for ok, x, y in spawned if not ok]
        assert not bad, bad[:5]
    finally:
        game.close()


# ── 3 · svell með óreglulegri brún ────────────────────
@pytest.fixture(scope="module")
def ice_run():
    game, run = start_run((DetailAddon,), biome=2)
    yield run
    game.close()


def _rim_runs(fl):
    """Svellbrúnir: (átt að svelli, lína, upphaf, endir) fyrir samfelldar raðir gólf-tiles
    (T_FLOOR) sem liggja að svelli í sömu átt."""
    def ice(tx, ty):
        return fl.in_bounds(tx, ty) and fl.tiles[ty][tx] == T_ICE

    out = []
    for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
        horiz = dy != 0
        for a in range(fl.h if horiz else fl.w):
            span = fl.w if horiz else fl.h
            b = 0
            while b < span:
                tx, ty = (b, a) if horiz else (a, b)
                if fl.tiles[ty][tx] == T_FLOOR and ice(tx + dx, ty + dy):
                    s = b
                    while b < span:
                        tx, ty = (b, a) if horiz else (a, b)
                        if not (fl.tiles[ty][tx] == T_FLOOR and ice(tx + dx, ty + dy)):
                            break
                        b += 1
                    out.append(((dx, dy), a, s, b))
                else:
                    b += 1
    return out


def test_ice_rim_irregular(ice_run, monkeypatch):
    run = ice_run
    fl = run.floor
    baked = run.floor_image
    det = run.addons.get("detail")
    rim = det.ice_rim
    assert rim is not None and det.rim_floor is fl
    assert rim.get_size() == baked.get_size()
    # brúnin er í eigin lagi: floor_image er eins og bökun án hennar (eigið slembi,
    # önnur bökun helst eins; test_floor_texture_is_low_key óbreytt)
    monkeypatch.setattr(detail._Baker, "ice_rim_layer", lambda self: None)
    bare = fl.surface.copy()
    DetailAddon(run).bake_floor(bare)
    monkeypatch.undo()
    assert pygame.image.tobytes(bare, "RGB") == pygame.image.tobytes(baked, "RGB")
    # pixlar svell-tiles eru óbreyttir (tveir litir floor_surface)
    n_ice = 0
    for ty in range(fl.h):
        for tx in range(fl.w):
            if fl.tiles[ty][tx] == T_ICE:
                n_ice += 1
                r = (tx * TILE, ty * TILE, TILE, TILE)
                assert (pygame.image.tobytes(baked.subsurface(r), "RGB")
                        == pygame.image.tobytes(fl.surface.subsurface(r), "RGB")), (tx, ty)
    assert n_ice > 0
    # lagið: aðeins á gólf-tiles við svell, í fullum litum brúnarinnar
    lay = pygame.mask.from_threshold(rim, detail.ICE_RIM_KEY, (1, 1, 1, 255))
    lay.invert()                                          # pixlar brúnarinnar
    assert lay.count() > 0
    tile_m = pygame.mask.Mask((TILE, TILE), fill=True)
    for ty in range(fl.h):
        for tx in range(fl.w):
            if not lay.overlap_area(tile_m, (tx * TILE, ty * TILE)):
                continue
            assert fl.tiles[ty][tx] == T_FLOOR, (tx, ty)
            near = any(fl.in_bounds(tx + i, ty + j) and fl.tiles[ty + j][tx + i] == T_ICE
                       for i in (-1, 0, 1) for j in (-1, 0, 1))
            assert near, (tx, ty)
    cols = colors_of(rim)
    for c in (detail.ICE_RIM_EDGE, detail.ICE_RIM_COLOR):
        assert bytes(tuple(pygame.Color(c))[:3]) in cols, c
    long_edges = 0
    for (dx, dy), a, s, e in _rim_runs(fl):
        length = (e - s) * TILE
        if length < 32:
            continue
        long_edges += 1
        depths = []
        for i in range(length):
            d = 0
            for k in range(5):
                if dy:
                    x = s * TILE + i
                    y = a * TILE + (k if dy < 0 else TILE - 1 - k)
                else:
                    y = s * TILE + i
                    x = a * TILE + (k if dx < 0 else TILE - 1 - k)
                if not lay.get_at((x, y)):
                    break
                d += 1
            depths.append(d)
        assert len({d for d in depths if d in (2, 3, 4)}) >= 2, ((dx, dy), a, s, e)
    assert long_edges > 0


def test_ice_rim_drawn_on_floor_layer_without_new_surfaces():
    """atmosphere leggur hrímbrúnina á heiminn (draw_floor) án nýrrar myndar per ramma;
    ekkert í prufuherberginu né án detail."""
    from solhvorf.addons import addon_name
    game, run = start_run((DetailAddon, AtmosphereAddon), biome=2)
    try:
        det = run.addons.get("detail")
        assert det.ice_rim is not None
        assert "draw_floor" not in vars(DetailAddon)      # detail: ekkert per ramma
        a = run.addons.get("atmosphere")
        ice = next((tx, ty) for ty in range(run.floor.h) for tx in range(run.floor.w)
                   if run.floor.tiles[ty][tx] == T_ICE)
        cam = (ice[0] * TILE - VIEW[0] // 2, ice[1] * TILE - VIEW[1] // 2)
        plain = pygame.Surface(VIEW)
        plain.fill((10, 20, 30))
        world = plain.copy()
        before = atm.alloc_count()
        a.draw_floor(world, cam, 1.0)
        assert atm.alloc_count() == before
        assert pygame.image.tobytes(world, "RGB") != pygame.image.tobytes(plain, "RGB")
        assert addon_name(type(a)) == "atmosphere"
    finally:
        game.close()
    game, run = start_run((AtmosphereAddon,), biome=2)
    try:
        world = pygame.Surface(VIEW)
        world.fill((10, 20, 30))
        ref = pygame.image.tobytes(world, "RGB")
        run.addons.get("atmosphere").draw_floor(world, (0, 0), 1.0)
        assert pygame.image.tobytes(world, "RGB") == ref
    finally:
        game.close()


def test_ice_rim_depth_walk():
    import random
    rng = random.Random(5)
    for length in (16, 48, 200):
        d = detail._Baker.rim_depths(rng, length)
        assert len(d) == length and set(d) <= {2, 3, 4}
        assert all(abs(a - b) <= 1 for a, b in zip(d, d[1:]))
        runs, n = [], 1
        for a, b in zip(d, d[1:]):
            if a == b:
                n += 1
            else:
                runs.append(n)
                n = 1
        assert all(2 <= r <= 4 for r in runs[1:])         # breytist á 2–4 px fresti


def test_half_of_glints_on_ice_edge():
    game, run = start_run((AtmosphereAddon,), biome=2)
    try:
        a = run.addons.get("atmosphere")
        fl = run.floor
        assert a.glints
        on_edge = 0
        for gx, gy, tx, ty, _p, _ph in a.glints:
            assert fl.tiles[ty][tx] == T_ICE
            lx, ly = gx - tx * TILE, gy - ty * TILE
            assert 0 <= lx < TILE and 0 <= ly < TILE
            if lx in (0, TILE - 1) or ly in (0, TILE - 1):
                n = (tx - (lx == 0) + (lx == TILE - 1), ty) if lx in (0, TILE - 1) \
                    else (tx, ty - (ly == 0) + (ly == TILE - 1))
                on_edge += fl.tiles[n[1]][n[0]] == T_FLOOR
        assert on_edge >= int(len(a.glints) * atm.GLINT_EDGE_SHARE)
        # röðin eftir ty helst (_glints_near treystir á hana)
        rows = [g[3] for g in a.glints]
        assert rows == sorted(rows)
    finally:
        game.close()


# ── 4 · einn stíll á geislum ──────────────────────────
def test_dither_quantize_rule():
    assert dither.BAYER4 == atm.BAYER4
    assert dither.quantize(0.0, 3, 1) == 0 and dither.quantize(1.0, 2, 2) == 7
    for x in range(4):
        for y in range(4):
            for i in range(8):
                assert dither.quantize(i / 7, x, y) == i      # heil þrep haldast
            prev = 0
            for g in range(256):
                q = dither.quantize(g / 255, x, y)
                assert 0 <= q <= 7 and q >= prev               # vaxandi
                prev = q
    # mitt á milli þrepa: helmingur Bayer-hólfanna fer upp
    ups = sum(dither.quantize(3.5 / 7, x, y) == 4 for x in range(4) for y in range(4))
    assert ups == 8


def test_quantize_surface_matches_quantize():
    import random
    rng = random.Random(3)
    w, h = 23, 13
    gray = pygame.Surface((w, h))
    for y in range(h):
        for x in range(w):
            v = rng.randrange(256)
            gray.set_at((x, y), (v, v, v))
    cols = [(i * 30, 255 - i * 30, i * 7) for i in range(8)]
    out = dither.quantize_surface(gray, cols)
    for y in range(h):
        for x in range(w):
            want = cols[dither.quantize(gray.get_at((x, y))[0] / 255, x, y)]
            assert tuple(out.get_at((x, y)))[:3] == want


def test_beams_use_8_levels():
    # Nátttröllið: geislinn í Dögum uppi og morgunljósið í dauðanum
    for kind in sn.BEAM:
        for k in (0.3, 0.7, 1.0):
            img, _bx, _h = sn._beam(kind, k)
            allowed = rgb_set(sn._shade(sn.PALE_GOLD, sn.BEAM[kind]["base"] * k * i / 7)
                              for i in range(8))
            got = colors_of(img)
            assert got <= allowed, (kind, k, got - allowed)
            assert len(got) >= 5, (kind, k)                # þrep, ekki tvíundamaski
    # Grýla: sólargeislinn í dauðanum, við framvindu 0,3, 0,7 og 1,0
    assert sg.BEAM_LEVELS == 8
    game, run = start_run((ShowGrylaAddon,), biome=3)
    try:
        run.ctx.bosses_defeated.extend(("natttroll", "jolakottur"))
        run._debug_boss()
        for _ in range(3):
            game.step_frame(FIXED_DT, [])
        s = run.addons.get("show_gryla")
        assert s.layout["cage"] is not None
        imgs, (x0, y0) = s._beam_images()
        assert len(imgs) == sg.BEAM_LEVELS
        allowed = rgb_set(sg._shade(sg.BEAM_COLOR, i / 7) for i in range(8))
        total = 3500.0
        for u in (0.3, 0.7, 1.0):
            g = types.SimpleNamespace(cfg={"death_ms": total}, death_ms=u * total)
            surf = pygame.Surface(imgs[0].get_size())
            surf.fill((0, 0, 0))
            s._emit_beam(surf, x0, y0, g)
            got = colors_of(surf)
            assert got <= allowed, (u, got - allowed)
            assert len(got) >= 5, u
    finally:
        game.close()


def test_v12_scenes_registered():
    from solhvorf import scenes
    scenes.discover()
    for name in ("v12_sunna_lamp_strip", "v12_ice_edges"):
        assert name in scenes.SCENES
        assert scenes.SCENES[name].strip is not None
