# tests/test_p24b_followup.py: P24b · eftirfylgni áhrifa og ljóss (áfangi 2, bylgja 5)
import math
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402
from pygame.math import Vector2  # noqa: E402

from solhvorf import addons  # noqa: E402
from solhvorf.addons import atmosphere as atm  # noqa: E402
from solhvorf.addons import boss_frame as bf  # noqa: E402
from solhvorf.addons import decals as dec  # noqa: E402
from solhvorf.addons import show_gryla as sg  # noqa: E402
from solhvorf.addons import vfx as vfx_mod  # noqa: E402
from solhvorf.addons.atmosphere import AtmosphereAddon  # noqa: E402
from solhvorf.addons.decals import DecalsAddon  # noqa: E402
from solhvorf.addons.detail import DetailAddon  # noqa: E402
from solhvorf.addons.show_gryla import ShowGrylaAddon  # noqa: E402
from solhvorf.addons.vfx import VfxAddon  # noqa: E402
from solhvorf.config import FIXED_DT, PALETTE, TILE, VIEW, WINDOW, WORLD  # noqa: E402
from solhvorf.render import fx as fxmod  # noqa: E402
from solhvorf.scenes import base as sb  # noqa: E402

SEED = WORLD["fallback_seed"]
MS = FIXED_DT * 1000.0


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


def fire(run, addon, event, **data):
    fns = [f for f in run.bus.listeners(event) if getattr(f, "__self__", None) is addon]
    assert len(fns) == 1, event
    fns[0](**data)


def vstep(vfx, ms):
    for _ in range(int(ms / MS) + 1):
        vfx.update(FIXED_DT)


def nonblack(surf, rect=None):
    """Fjöldi pixla sem eru ekki svartir (innan rect)."""
    r = pygame.Rect(rect) if rect is not None else surf.get_rect()
    black = pygame.mask.from_threshold(surf.subsurface(r), (0, 0, 0), (1, 1, 1, 255)).count()
    return r.w * r.h - black


def layers(run, vfx, base=(40, 36, 50)):
    over = pygame.Surface(VIEW)
    over.fill(base)
    emi = pygame.Surface(VIEW)
    emi.fill((0, 0, 0))
    cam = run.camera.offset(1.0)
    vfx.draw_over(over, cam, 1.0)
    vfx.draw_emissive(emi, cam, 1.0)
    return over, emi, cam


# ── 1 · dauði óvinar ────────────────────────────────
def test_hover_death_ghost_rises_and_outlasts_particles():
    from solhvorf.config import PARTICLES
    game, run = start_run((VfxAddon,), test_room=True)
    vfx = run.addons.get("vfx")
    p = Vector2(run.player.pos) + Vector2(30, 0)
    fire(run, vfx, "enemy_killed", enemy_id="draugur", elite=False, lit=True,
         had_loot=False, pos=p)
    (w,) = vfx.of_kind("wisps")
    assert w.life >= vfx_mod.DEATH_WISP_MS
    assert w.life > max(PARTICLES["death"]["life_ms"])    # varir lengur en kornin
    ghost_c = vfx_mod.DEATH_GHOST_COLOR
    tops = []
    prev = 0
    for ms in (60, 300, 600):
        vstep(vfx, ms - prev)
        prev = ms
        over, _, cam = layers(run, vfx)
        m = pygame.mask.from_threshold(over, ghost_c, (2, 2, 2, 255))
        assert m.count() > 0, ms
        tops.append(m.get_bounding_rects()[0].top if m.get_bounding_rects() else 999)
    assert tops[0] > tops[-1]                           # vofan rís
    game.close()


def test_other_death_column_and_big_shards():
    game, run = start_run((VfxAddon,), test_room=True)
    vfx = run.addons.get("vfx")
    p = Vector2(run.player.pos) + Vector2(30, 0)
    fire(run, vfx, "enemy_killed", enemy_id="utilegumadur", elite=False, lit=True,
         had_loot=False, pos=p)
    (smoke,) = vfx.of_kind("smoke")
    (shards,) = vfx.of_kind("shards")
    big = [s for s in shards.data if s[3] >= 3]
    assert 2 <= len(big) <= 4
    dys = [d[1] for d in smoke.data]
    assert max(dys) - min(dys) >= 10                    # súla, ekki klessa
    assert smoke.life >= vfx_mod.DEATH_COLUMN_MS and shards.life >= vfx_mod.DEATH_BIG_SHARD_MS
    game.close()


# ── 2 · kistan ──────────────────────────────────────
def test_chest_lid_gone_soon_after_landing_and_beam_tapers():
    game, run = start_run((VfxAddon,), test_room=True)
    vfx = run.addons.get("vfx")
    p = Vector2(run.player.pos) + Vector2(0, -30)
    fire(run, vfx, "chest_opened", pos=p, silver=6, oil=20)
    assert vfx_mod.LID_FADE_MS <= 150
    vstep(vfx, vfx_mod.LID_LAND_MS + vfx_mod.LID_FADE_MS + 20)
    assert not vfx.of_kind("lid")                       # horfið innan 150 ms frá lendingu
    # geislinn: keila sem mjókkar upp
    vfx.clear()
    fire(run, vfx, "chest_opened", pos=p, silver=6, oil=20)
    for e in list(vfx.active):
        if e.kind != "beam":
            vfx.active.remove(e)
    vstep(vfx, vfx_mod.BEAM_MS * 0.5)
    _, emi, cam = layers(run, vfx)
    bx, base = round(p.x - cam[0]), round(p.y - 4 - cam[1])
    widths = []
    for dy in (4, 18):
        row = [x for x in range(bx - 8, bx + 9) if emi.get_at((x, base - dy))[:3] != (0, 0, 0)]
        widths.append(len(row))
    assert widths[0] > widths[1] >= 1
    game.close()


# ── 3 og 5 · ryk ────────────────────────────────────
def test_dash_cloud_low_and_wide_walk_dust_two_puffs():
    game, run = start_run((VfxAddon,), test_room=True)
    vfx = run.addons.get("vfx")
    p = Vector2(run.player.pos)
    fire(run, vfx, "dash_used", cooldown_ms=900, pos=p)
    (dust,) = vfx.of_kind("dust")
    assert dust.size == 1.0 and 3 <= len(dust.data) <= 4
    vstep(vfx, 150)
    over, _, cam = layers(run, vfx)
    diff = pygame.mask.from_threshold(over, (40, 36, 50), (1, 1, 1, 255))
    diff.invert()
    rects = diff.get_bounding_rects()
    box = rects[0].unionall(rects[1:]) if rects else None
    assert box is not None and box.w >= 2 * box.h        # lágt og breitt
    vfx.clear()
    player = run.player
    vfx.update(FIXED_DT)
    player.state = "move"
    player.moving = True
    for _ in range(4):
        player.pos = player.pos + Vector2(4, 0)
        vfx.update(FIXED_DT)
    (walk,) = vfx.of_kind("dust")
    assert len(walk.data) == vfx_mod.WALK_DUST_PUFFS == 2
    game.close()


# ── 4 · högg á ljósa veru ───────────────────────────
def test_hit_sparks_start_outside_outline_gold_with_dark_edge():
    game, run = start_run((VfxAddon,), test_room=True)
    vfx = run.addons.get("vfx")
    pos = run.player.pos + Vector2(30, 0)
    e = run.spawn_enemy("draugur", pos)
    run._flush_spawn_queue()
    fire(run, vfx, "damage_dealt", amount=12, crit=False, source=run.player,
         pos=Vector2(e.pos), target=e, melee=True)
    half = vfx._half_width("draugur")
    for kind in ("sparks", "star"):
        (fxe,) = vfx.of_kind(kind)
        assert fxe.edge
        assert fxe.x - e.pos.x >= half                   # utan útlínu, í höggstefnu
    (sp,) = vfx.of_kind("sparks")
    for _dx, _dy, _d, col, _ln in sp.data:
        assert col in vfx_mod.HIT_SPARK_COLORS and col != vfx_mod.WHITE
        assert col[0] > col[2] + 60                       # gyllt/appelsínugult
    over, emi, cam = layers(run, vfx)
    dark = pygame.mask.from_threshold(over, vfx_mod.HIT_EDGE_COLOR, (2, 2, 2, 255)).count()
    assert dark > 10                                      # dökk brún undir
    game.close()


# ── 6 · bjarmi ──────────────────────────────────────
def test_overlapping_halos_do_not_add_up_to_white():
    game, run = start_run((AtmosphereAddon,), biome=1)
    a = run.addons.get("atmosphere")
    layer = pygame.Surface(VIEW)
    lamp = (0, 0, 200, 180, 40, 40, atm.LAMP["color"], atm.LAMP_HALO_PEAK, False)
    braz = (1, 0, 210, 180, 46, 46, atm.LAMP["brazier_color"], atm.BRAZIER_HALO_LEVEL, False)
    singles = []
    for h in ([lamp], [braz]):
        layer.fill((0, 0, 0))
        a._draw_halos(layer, list(h), 0, 0)
        singles.append(layer.get_at((205, 180))[:3])
    layer.fill((0, 0, 0))
    a._draw_halos(layer, [lamp, braz], 0, 0)
    both = layer.get_at((205, 180))[:3]
    for i in range(3):
        assert both[i] <= max(s[i] for s in singles) + 2     # MAX, ekki summa
    assert max(both) < 200
    # þrepin eru mörg og dithered (ekki fjórir sammiðja hringir)
    shape = atm._shape(40)
    levels = {shape.get_at((x, 40))[0] for x in range(40, 80)}
    assert len(levels) >= atm.HALO_BANDS
    game.close()


# ── 7 · logi lampans fylgir hendinni ────────────────
def test_lamp_flame_follows_hand_in_all_walk_phases():
    from solhvorf.render import anim
    game, run = start_run((AtmosphereAddon,), biome=1)
    a = run.addons.get("atmosphere")
    p = run.player
    y = pygame.Color(PALETTE["Y"])
    stride = anim.STRIDE_PX[anim.style_of(p.sprite)]
    for facing in (1, -1):
        p.facing = facing
        for k in range(4):
            p.state = "move"
            p.moving = True
            p.anim_dist = stride * k + 0.5
            surf = pygame.Surface(VIEW, pygame.SRCALPHA)
            surf.fill((0, 0, 0, 0))
            cam = run.camera.offset(1.0)
            p.draw(surf, cam, 1.0)
            m = pygame.mask.from_threshold(surf, (y.r, y.g, y.b, 255), (1, 1, 1, 255))
            assert m.count() >= 1
            px, py = m.get_bounding_rects()[0].topleft
            lx, ly = a._lamp_pos(1.0)
            assert abs((lx - cam[0]) - px) <= 1 and abs((ly - cam[1]) - py) <= 1, (facing, k)
    game.close()


# ── 8 · lítið lýsi ──────────────────────────────────
def test_low_oil_flicker_dramatic_and_soot_visible():
    game, run = start_run((AtmosphereAddon,), biome=1)
    a = run.addons.get("atmosphere")
    run.player.lantern.oil = 6.0
    levels = set()
    soot = 0
    for _ in range(300):
        run.update(FIXED_DT)
        run.particles.clear()
        run.draw(game.screen, 1.0)
        lv, _k = a._low_state()
        levels.add(lv)
        soot += a.counts.get("over", 0)
    assert min(levels) <= 0.3 and max(levels) >= 1.0
    assert soot > 0
    lum = sum(atm.SOOT_COLOR2) / 3
    assert lum > 70                                       # sést á dökku gólfi
    game.close()


# ── 10–13 · ummerki ────────────────────────────────
def _decal_run(biome=1):
    game, run = start_run((DetailAddon, DecalsAddon), biome=biome)
    return game, run, run.addons.get("decals")


def _spot(run, r, skip=()):
    import sys
    sys.path.insert(0, os.path.dirname(__file__))
    from test_p08_decals import plain_spot
    return plain_spot(run, r, skip=skip)


def test_flare_decal_irregular():
    game, run, d = _decal_run()
    c = _spot(run, dec.BOUND["flare"])
    before = run.floor_image.copy()
    d.flare(c)
    reach = []
    for i in range(48):
        a = math.tau * i / 48
        far = 0
        for r in range(2, dec.BOUND["flare"]):
            x, y = int(c.x + math.cos(a) * r), int(c.y + math.sin(a) * r)
            if run.floor_image.get_at((x, y)) != before.get_at((x, y)):
                far = r
        reach.append(far)
    mean = sum(reach) / len(reach)
    sd = math.sqrt(sum((v - mean) ** 2 for v in reach) / len(reach))
    assert sd > 2.0                                       # ekki reglulegt hjól
    game.close()


def test_two_scorches_on_same_spot_capped():
    game, run, d = _decal_run()
    c = _spot(run, dec.BOUND["flare"])
    pristine = run.floor_image.copy()
    for _ in range(3):
        d.flare(c)
        d.blast(c, 36)
    r = pygame.Rect(int(c.x) - dec.BOUND["flare"], int(c.y) - dec.BOUND["flare"],
                    2 * dec.BOUND["flare"], 2 * dec.BOUND["flare"])
    worst = 1.0
    for y in range(r.top, r.bottom, 1):
        for x in range(r.left, r.right, 1):
            a = pristine.get_at((x, y))
            b = run.floor_image.get_at((x, y))
            la = a.r + a.g + a.b
            if la >= 30:
                worst = min(worst, (b.r + b.g + b.b) / la)
    assert worst >= dec.K_FLOOR_MIN - 0.03
    game.close()


def test_bones_scattered_skull_rare_and_on_side(monkeypatch):
    game, run, d = _decal_run()
    calls = {"front": 0, "side": 0}
    monkeypatch.setattr(d, "_skull", lambda *a, **k: calls.__setitem__("front",
                                                                     calls["front"] + 1))
    orig = d._skull_side

    def side(*a, **k):
        calls["side"] += 1
        return orig(*a, **k)
    monkeypatch.setattr(d, "_skull_side", side)
    spots = []
    for _ in range(12):
        c = _spot(run, dec.BOUND["death"], skip=spots)
        spots.append(c)
        d.death("utilegumadur", c)
    assert calls["front"] == 0                            # engin táknmynd
    assert calls["side"] <= 7
    game.close()


def test_snow_prints_blue_shadow_light_rim_clear_heel():
    game, run, d = _decal_run(biome=2)
    c = _spot(run, 12)
    before = run.floor_image.copy()
    assert d.footprint((c.x, c.y - dec.FOOT_DY), Vector2(1, 0), 1)
    x, y = int(c.x), int(c.y)
    changed = []
    for yy in range(y - 6, y + 7):
        for xx in range(x - 6, x + 7):
            a, b = before.get_at((xx, yy)), run.floor_image.get_at((xx, yy))
            if a != b:
                changed.append(((xx, yy), a, b))
    darker = [(p, a, b) for p, a, b in changed if b.r + b.g + b.b < a.r + a.g + a.b]
    lighter = [(p, a, b) for p, a, b in changed if b.r + b.g + b.b > a.r + a.g + a.b]
    assert len(darker) >= 6 and len(lighter) >= 3         # djúpt spor og ljós brún
    heel = [p for p, _, _ in darker if p[0] < x]
    toe = [p for p, _, _ in darker if p[0] > x]
    assert heel and toe                                   # skýr hæll og tá
    assert all(b.b >= b.r for _, _, b in darker)          # blágrár skuggi
    game.close()


# ── 14–15 · umgjörð Boss ────────────────────────────
def test_kill_flash_same_step_as_boss_defeated():
    game = _game()
    run, boss = sb.boss_hall(game)
    for _ in range(20):
        game.step_frame(FIXED_DT, [])
    sb.protect(run)
    frame = run.addons.get("boss_frame")
    seen = []
    run.bus.subscribe("boss_defeated", lambda **k: seen.append(True), owner=object())
    boss.hp = 1
    sb.hurt(boss, run, 5)
    for _ in range(30):
        game.step_frame(FIXED_DT, [])
        if seen:
            break
    assert seen and frame.kill_flash_active()
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    before = pygame.image.tobytes(surf, "RGB")
    frame._draw_kill(surf)
    assert pygame.image.tobytes(surf, "RGB") != before
    x, y = frame._kill_pos
    cam = run.camera.offset()
    sx, sy = int((x - cam[0]) * 2), int((y - cam[1]) * 2)
    assert sum(surf.get_at((sx, sy))[:3]) > 300            # hvítt leiftur á Bossinum
    game.close()


def test_phase_flash_delayed_and_dimmer():
    game = _game()
    run, boss = sb.boss_hall(game)
    for _ in range(20):
        game.step_frame(FIXED_DT, [])
    sb.protect(run)
    frame = run.addons.get("boss_frame")
    t2, _ = boss.thresholds()
    boss.hp = t2 + 5
    sb.hurt(boss, run, 10)
    for _ in range(10):
        game.step_frame(FIXED_DT, [])
        if frame._phase_ms is not None:
            break
    assert frame._phase_ms is not None and frame._phase_ms < bf.PHASE_FLASH_DELAY_MS
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    frame._phase_ms = bf.PHASE_FLASH_DELAY_MS - 1
    frame.draw_screen(surf)
    x, y, _ = frame._screen_of(boss)
    early = sum(surf.get_at((x + 60, y))[:3])
    surf.fill((0, 0, 0))
    frame._phase_ms = bf.PHASE_FLASH_DELAY_MS + 1
    frame.draw_screen(surf)
    late = sum(surf.get_at((x + 60, y))[:3])
    assert early == 0 and late > 0
    assert late < 3 * 255 * bf.PHASE_FLASH_PEAK
    game.close()


# ── 16–18 · Grýla ──────────────────────────────────
def _gryla(classes=(ShowGrylaAddon,)):
    game, run = start_run(classes, biome=3)
    run.ctx.bosses_defeated.extend(("natttroll", "jolakottur"))
    run._debug_boss()
    for _ in range(3):
        game.step_frame(FIXED_DT, [])
    boss = run.boss
    boss.skip_intro()
    game.step_frame(FIXED_DT, [])
    return game, run, boss


def test_gold_flood_adds_nothing_inside_gryla_outline():
    game, run, boss = _gryla()
    s = run.addons.get("show_gryla")
    s.flood_t0 = s.t - 0.5                                # flóðið í hámarki
    size = (run.floor.w * TILE, run.floor.h * TILE)
    out = []
    for flood in (True, False):
        if not flood:
            s.flood_t0 = None
        em = pygame.Surface(size)
        em.fill((0, 0, 0))
        s.draw_emissive(em, (0, 0), 1.0)
        out.append(em)
    with_f, without = out
    for ent in (boss, run.player):
        himg, (hx, hy) = s._hole(ent)
        m = pygame.mask.from_threshold(himg, (0, 0, 0), (1, 1, 1, 255))
        assert m.count() > 0
        for (px, py) in [(x, y) for y in range(himg.get_height())
                         for x in range(himg.get_width()) if m.get_at((x, y))]:
            assert with_f.get_at((hx + px, hy + py)) == without.get_at((hx + px, hy + py))
    diff = sum(1 for y in range(0, size[1], 4) for x in range(0, size[0], 4)
               if with_f.get_at((x, y)) != without.get_at((x, y)))
    assert diff > 200                                     # flóðið lýsir salinn í kring
    game.close()


def test_big_cage_bars_chain_sun_and_rays():
    grid = sg.P24B_GRIDS[sg.CAGE_BIG]
    old = sg.GRIDS["g_cage"]
    assert len(grid) > len(old) and len(grid[0]) > len(old[0])
    assert len({len(r) for r in grid}) == 1
    assert all(ch == "." or ch in PALETTE for row in grid for ch in row)
    assert any("W" in r for r in grid) and any("Y" in r for r in grid)   # glóandi kúla
    assert all("G" in r or "g" in r or "x" in r for r in grid[:5])       # keðja
    bars = [r for r in grid if r.count("G") + r.count("g") >= 7]
    assert len(bars) >= 10                                               # rimlar
    opened = sg.P24B_GRIDS[sg.CAGE_BIG_OPEN]
    assert not any(ch in "WYyo" for r in opened for ch in r)
    game, run, boss = _gryla()
    s = run.addons.get("show_gryla")
    cx, cy = s._cage_sun()
    em = pygame.Surface((run.floor.w * TILE, run.floor.h * TILE))
    em.fill((0, 0, 0))
    s._emit_cage_rays(em, cx, cy, 1.0)
    below = nonblack(em, (cx - 40, cy + 14, 80, 30))
    assert below > 20                                     # geislar sleppa niður
    game.close()


def test_steam_soft_wisps_grow_and_thin():
    c = (96, 150, 110)
    a = sg.steam_image(2, c, 0)
    b = sg.steam_image(6, c, 2)
    ma = pygame.mask.from_threshold(a, sg.KEY, (1, 1, 1, 255))
    mb = pygame.mask.from_threshold(b, sg.KEY, (1, 1, 1, 255))
    fill_a = 1 - ma.count() / (a.get_width() * a.get_height())
    fill_b = 1 - mb.count() / (b.get_width() * b.get_height())
    assert b.get_width() > a.get_width()                  # stækkar
    assert fill_b < fill_a                                # þynnist
    full = sg.steam_image(6, c, 0)
    mf = pygame.mask.from_threshold(full, sg.KEY, (1, 1, 1, 255))
    mf.invert()
    r = mf.get_bounding_rects()[0]
    assert r.w > r.h                                      # breiður strókur, ekki tígull


# ── 19 · stefnuroði ─────────────────────────────────
def test_hurt_edge_peaks_after_flash_and_left_brightest():
    fx = fxmod.PostFX()
    fx.hurt_from((-1, 0))
    a0 = fx.hurt_alpha("left")
    fx.update(0.25)
    a250 = fx.hurt_alpha("left")
    assert a250 > a0 > 0                                  # hámark eftir leiftrið (200 ms)
    assert fx.hurt_alpha("right") == 0
    s = pygame.Surface(WINDOW)
    s.fill((100, 100, 100))
    fx.draw(s)
    left, right = s.get_at((4, 360)), s.get_at((WINDOW[0] - 5, 360))
    assert left.r - (left.g + left.b) / 2 > right.r - (right.g + right.b) / 2 + 60
    deep = s.get_at((int(fxmod.EDGE_DEPTH[0] * 1.1), 360))
    assert deep.r > deep.g                                # nær dýpra inn þeim megin
    fx.update(0.25)
    assert fx.hurt_alpha("left") == 0


def test_p24b_scenes_registered():
    from solhvorf import scenes
    found = scenes.discover()
    for name in ("hurt_edge_strip", "boss_kill_strip", "lamp_walk_strip"):
        assert name in found
