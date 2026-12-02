# tests/test_v50_lokayfirferd.py: V50 · lokayfirferð, hluti A (bylgja 10, v3)
"""Hluti A í V50 (PLAN-V3.md, „V50 · Lokayfirferð og útgáfa“):

- A1.1 `ui/keylabels.py` heldur síðasta InputManager aðeins veikt.
- A1.2 teljarar viðbótanna í stöðugum bardaga eru þeir sömu þótt skyndiminnin séu köld
  (prófið í test_p26_perf stóðst ekki eitt sér): Grýla hitar hnoðrana sína og
  andrúmsloftið bjarma eldstæða og lampans á föstum stað (hleðsla hæðar).
- A1.3 innkoma rúnaspjalda skalar í biðminni (engin ný mynd á ramma), sama mynd.
- A1.4 `Surface.fill` með neikvætt x/y í venjulegu pygame 2.6.1: hermt með undirklasa og
  senur sem snerta brúnir eru bornar saman við réttu myndina.
- A1.5 (viðbót) botinn sér ekki verur sem teikna ekkert (Svipur horfinn, Skotta í blikki).
- A2 grátónun Boss-innkomu á 640 × 360: sömu heimspixlar, mest 0,4 × tími gömlu leiðarinnar.
- A3 hæðaskipti: load_floor, bökun gólfmyndar og gc.collect í sitt hvorum rammanum.
- A5 þök skyndiminna sem v3 bætti við.
- A6 `tools/export_texts.py`.

Tímapróf: `test_draw_gray_cost` (hlutfall tveggja tímamælinga í sama prófi, besta af mörgum).
"""

import gc
import math
import os
import random
import sys
import time
import weakref

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402
from pygame.math import Vector2  # noqa: E402

from solhvorf import content  # noqa: E402
from solhvorf.config import FIXED_DT, WINDOW  # noqa: E402
from solhvorf.scenes import _new_game  # noqa: E402
from solhvorf.scenes import base as sb  # noqa: E402

content.ensure_loaded()

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def game():
    g = _new_game()
    yield g
    g.close()


def _bytes(surf):
    return pygame.image.tobytes(surf, "RGB")


# ══ A1.1 · takkamerki halda ekki fyrri leik ══════════════════════════
def test_keylabels_do_not_hold_previous_input_manager():
    from solhvorf.ui import keylabels
    g1 = _new_game()
    ref = weakref.ref(g1.input)
    assert keylabels.render("[E] taka") == "[E] taka"       # merki teiknað með g1.input
    assert keylabels._state["src"] is not None
    g1.close()
    del g1
    g2 = _new_game()
    try:
        gc.collect()
        assert ref() is None                                # InputManager fyrri leiks losnaði
        assert keylabels.render("[E] taka") == "[E] taka"   # og merkin virka áfram
    finally:
        g2.close()


# ══ A1.2 · teljarar viðbótanna með köldum skyndiminnum ═════════════════
def _cold_caches():
    """Eins og nýtt ferli: skyndiminni viðbótanna sem bardagarnir þrír nota tæmd."""
    from solhvorf.addons import atmosphere, show_gryla
    show_gryla._CACHE.clear()
    show_gryla._WARM_PUFFS.clear()
    atmosphere._HALOS.clear()
    atmosphere._SHAPES.clear()
    atmosphere._WARM_KEYS.clear()
    atmosphere._LAMP_KEYS.clear()


@pytest.mark.parametrize("name", ["is", "gryla"])
def test_addon_alloc_counters_stable_with_cold_caches(name):
    """test_p26_perf::test_addon_alloc_counters_still_in_steady_fight féll keyrt eitt sér
    (is: [278 …] != [276 …], bjarmar lampans; gryla: [… 356 …] != [… 352 …], hnoðrar
    Grýlu). Með köldum skyndiminnum eru teljararnir þeir sömu fyrir og eftir 300 rammana."""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import test_p26_perf as p26
    from solhvorf.addons import atmosphere, show_gryla, show_jolakottur, show_natttroll
    mods = (atmosphere, show_gryla, show_jolakottur, show_natttroll)
    _cold_caches()
    g = p26.new_game()
    try:
        run = p26.SCENARIOS[name](g)
        p26.play(g, run, p26.WARMUP)
        before = [m.alloc_count() for m in mods]
        p26.play(g, run, p26.STEADY, start=p26.WARMUP)
        assert [m.alloc_count() for m in mods] == before, name
    finally:
        g.close()


# ══ A1.3 · innkoma rúnaspjalda ═══════════════════════════════════════
def _rune_choice(game):
    from solhvorf.config import RUNE_OFFERS
    from solhvorf.states.rune_choice import RuneChoiceState
    sb.veteran(game)
    run = sb.new_run(game)
    sb.protect(run)
    sb.step(game, 5)
    run.open_rune_choice(RUNE_OFFERS["boss"], source="boss", can_skip=False)
    state = game.stack.top
    assert isinstance(state, RuneChoiceState)
    return run, state


def _entering_frames(state, n):
    surf = pygame.Surface(WINDOW)
    out = []
    for _ in range(n):
        state.update(FIXED_DT)
        surf.fill((0, 0, 0))
        state.draw(surf, 0.5)
        out.append(_bytes(surf))
    return out


def test_rune_choice_entering_scales_into_buffer_same_image(game, monkeypatch):
    from solhvorf.states import rune_choice as rc
    run, s1 = _rune_choice(game)
    offer = list(s1.offer)
    calls = []
    real = pygame.transform.scale

    def counted(src, size, dest=None, *a, **k):
        if dest is None:
            calls.append(size)
            return real(src, size, *a, **k)
        return real(src, size, dest, *a, **k)
    monkeypatch.setattr(pygame.transform, "scale", counted)
    new = _entering_frames(s1, 14)
    assert any(s1.card_progress(i) < 1.0 for i in range(len(offer))) or s1._scale_views
    assert calls == []                                  # engin ný mynd í innkomunni
    assert 0 < len(s1._scale_views) <= rc.SCALE_VIEWS_MAX
    # gamla leiðin (transform.scale í nýja mynd) gefur sömu myndir, ramma fyrir ramma
    s2 = rc.RuneChoiceState(game)
    s2.enter(run=run, offer=offer, source="boss", can_skip=False)
    monkeypatch.setattr(s2, "_scaled_view", lambda *a: None)
    old = _entering_frames(s2, 14)
    assert old == new
    assert len(calls) > 0
    game.stack.pop()
    assert s1._scale_buf is None and s1._scale_views == {}     # losnar við exit


def test_rune_choice_scale_views_capped_oldest_first(game):
    from solhvorf.states import rune_choice as rc
    run, s = _rune_choice(game)
    card = pygame.Surface((300, 400))
    for w in range(1, rc.SCALE_VIEWS_MAX + 10):
        assert s._scaled_view(card, w, 400) is not None
        assert len(s._scale_views) <= rc.SCALE_VIEWS_MAX
    assert (1, 400) not in s._scale_views                       # elsta fór fyrst
    assert (rc.SCALE_VIEWS_MAX + 9, 400) in s._scale_views
    game.stack.pop()


# ══ A1.4 · Surface.fill með neikvætt x/y (venjulegt pygame 2.6.1) ══════
def _pg261_rect(rect, sw, sh):
    """Svæðið sem pygame 2.6.1 (surface.c, surf_fill) fyllir: x/y < 0 verða 0 en breidd
    og hæð minnka ekki."""
    x, y, w, h = rect
    if w < 0 or h < 0 or x > sw or y > sh:
        return None
    if x + w <= 0 or y + h <= 0:
        return None
    x, y = max(0, x), max(0, y)
    w, h = min(w, sw - x), min(h, sh - y)
    if w <= 0 or h <= 0:
        return None
    return pygame.Rect(x, y, w, h)


class Pg261Surface(pygame.Surface):
    """Surface sem fyllir eins og venjulegt pygame 2.6.1 þegar rect er gefinn, og telur
    köll þar sem það fyllir annað svæði en pygame-ce (`differ`)."""

    differ = [0]

    def fill(self, color, rect=None, special_flags=0):
        if rect is None:
            return super().fill(color, None, special_flags)
        rr = pygame.Rect(rect)
        r = _pg261_rect(tuple(rr), *self.get_size())
        good = rr.clip(self.get_rect())
        if (tuple(r) if r is not None else None) !=                 (tuple(good) if good.w > 0 and good.h > 0 else None):
            Pg261Surface.differ[0] += 1
        if r is None:
            return pygame.Rect(0, 0, 0, 0)
        return super().fill(color, r, special_flags)


EDGE_SCENES = ("hub", "fight_b3", "boss_gryla_dark", "mood_hrun", "game_over", "minimap_icons")


def _render_scene(name, emulate):
    from solhvorf import scenes
    scenes.discover()
    sc = scenes.SCENES[name]
    real = pygame.Surface
    if emulate:
        pygame.Surface = Pg261Surface
    try:
        g = _new_game()
        try:
            if emulate:
                g.screen = Pg261Surface(WINDOW)
            sc.func(g)
            for _ in range(max(1, sc.steps)):
                g.step_frame(FIXED_DT, [])
            return _bytes(g.screen)
        finally:
            g.close()
    finally:
        pygame.Surface = real


def test_pg261_rect_emulation():
    s = Pg261Surface((10, 10))
    s.fill((0, 0, 0))
    s.fill((255, 0, 0), (-2, 0, 5, 1))
    assert [s.get_at((i, 0))[0] for i in range(6)] == [255] * 5 + [0]   # of stórt (2.6.1)
    from solhvorf.core.pgcompat import fill_clipped
    s.fill((0, 0, 0))
    fill_clipped(s, (255, 0, 0), (-2, 0, 5, 1))
    assert [s.get_at((i, 0))[0] for i in range(6)] == [255] * 3 + [0] * 3
    assert fill_clipped(s, (1, 1, 1), (-5, -5, 3, 3)).w == 0


def _unclipped_everywhere(monkeypatch):
    """Lagfæringin tekin úr: fill_clipped fyllir án klippingar í öllum einingum."""
    def raw(surf, color, rect, special_flags=0):
        return surf.fill(color, rect, special_flags)
    for mod in list(sys.modules.values()):
        name = getattr(mod, "__name__", "") or ""
        if name.startswith("solhvorf") and getattr(mod, "fill_clipped", None) is not None:
            monkeypatch.setattr(mod, "fill_clipped", raw)


def test_edge_scenes_same_with_pg261_fill(monkeypatch):
    """Senur sem teikna við brúnir (snjór og umhverfi baðstofu, hlið við efri brún, agnir
    og eldhús Grýlu, ljósminni, kort, spjöld Game over) gefa sömu mynd með fill venjulegs
    pygame og pygame-ce, og ekkert fill-kall fyllir þar annað svæði en pygame-ce. Án
    klippingarinnar (fill_clipped fyllir án hennar) eru slík köll í senunum."""
    right = {n: _render_scene(n, emulate=False) for n in EDGE_SCENES}
    Pg261Surface.differ[0] = 0
    for n in EDGE_SCENES:
        assert _render_scene(n, emulate=True) == right[n], n
    assert Pg261Surface.differ[0] == 0
    _unclipped_everywhere(monkeypatch)
    for n in EDGE_SCENES:
        _render_scene(n, emulate=True)
    assert Pg261Surface.differ[0] > 0, "senurnar ná ekki villunni"


# ══ A1.5 · botinn sér ekki það sem er ekki teiknað ═════════════════════
def _fight_with(enemy_id):
    from solhvorf.sim.harness import Sim
    sim = Sim(5, "atgeir", "godur", garments="none", audio=False, veteran=True,
              metrics=False).setup()
    run = sim.run_state
    room = next(r for r in run.floor.rooms if r.type == "combat")
    director = sb.begin_fight(sim.game, run, room)
    for e in list(director.enemies):
        e.alive = False
    director.enemies = []
    run._flush_spawn_queue()
    run.enemies = [e for e in run.enemies if e.alive]
    p = run.player
    e = sb.add_enemy(run, enemy_id, Vector2(p.pos) + Vector2(24, 0), room=room,
                     director=director)
    return sim, run, e


def _in_snapshot(sim, run, e, step):
    from solhvorf.sim.perception import snapshot
    snap = snapshot(run, "godur", memory=sim.memory, game=sim.game, step=step)
    return any(math.hypot(c.x - e.pos.x, c.y - e.pos.y) < 1 for c in snap.creatures)


def test_gone_svipur_is_not_in_the_snapshot():
    sim, run, e = _fight_with("svipur")
    try:
        assert run.floor.tile_at(e.pos) in run.visible
        assert _in_snapshot(sim, run, e, 0)
        e.fsm.set_state("gone")
        assert e.gone and e.intangible
        assert not _in_snapshot(sim, run, e, 1)              # teiknar ekkert: sést ekki
    finally:
        sim.finish()


def test_blinking_skotta_is_not_in_the_snapshot():
    sim, run, e = _fight_with("skotta")
    try:
        assert _in_snapshot(sim, run, e, 0)
        e.blink_ms = 300.0
        assert not _in_snapshot(sim, run, e, 1)
        e.blink_ms = 0.0
        assert _in_snapshot(sim, run, e, 2)
    finally:
        sim.finish()


# ══ A2 · grátónun Boss-innkomu ══════════════════════════════════════
def _old_draw_gray(self, surf, boss):
    """Afrit af BossFrameAddon._draw_gray úr v2.2 (grátónun alls 1280 × 720 skjásins)."""
    from solhvorf.addons.boss_frame import GRAY_DARK, KEEP_BOSS_R, KEEP_PLAYER_R
    keeps = []
    bx, by, _ = self._screen_of(boss)
    k = self._save_keep(surf, "keep_boss", KEEP_BOSS_R, (bx, by))
    if k is not None:
        keeps.append(k)
    player = getattr(self.run, "player", None)
    if player is not None:
        px, py, _ = self._screen_of(player)
        k = self._save_keep(surf, "keep_player", KEEP_PLAYER_R, (px, py))
        if k is not None:
            keeps.append(k)
    size = surf.get_size()
    gray = self._get(("gray", size), lambda: pygame.Surface(size))
    pygame.transform.grayscale(surf, gray)
    g = self._gray
    mult = tuple(int(255 - (255 - c) * g) for c in GRAY_DARK)
    gray.fill(mult, special_flags=pygame.BLEND_RGB_MULT)
    gray.set_alpha(int(255 * g))
    surf.blit(gray, (0, 0))
    for buf, pos in keeps:
        surf.blit(buf, pos)


def _blocky(seed):
    """1280 × 720 úr 2 × 2 kubbum (heimurinn skalaður ×2), slembilitir."""
    rng = random.Random(seed)
    small = pygame.Surface((WINDOW[0] // 2, WINDOW[1] // 2))
    for y in range(0, small.get_height(), 3):
        for x in range(0, small.get_width(), 5):
            small.fill((rng.randrange(256), rng.randrange(256), rng.randrange(256)),
                       (x, y, 5, 3))
    for _ in range(400):
        small.set_at((rng.randrange(small.get_width()), rng.randrange(small.get_height())),
                     (rng.randrange(256), rng.randrange(256), rng.randrange(256)))
    return pygame.transform.scale(small, WINDOW).convert()


@pytest.fixture
def frame_addon(game):
    run, boss = sb.boss_hall(game, biome=1)
    addon = run.addons.get("boss_frame")
    assert addon is not None
    return addon, boss


def test_draw_gray_world_pixels_exact(frame_addon):
    addon, boss = frame_addon
    bx, by, _ = addon._screen_of(boss)
    px, py, _ = addon._screen_of(addon.run.player)
    assert pygame.Rect((0, 0), WINDOW).collidepoint(bx, by)       # svæðin sem halda lit
    assert pygame.Rect((0, 0), WINDOW).collidepoint(px, py)       # eru á skjánum
    for seed, g in ((1, 0.25), (2, 0.6), (3, 1.0)):
        addon._gray = g
        src = _blocky(seed)
        a, b = src.copy(), src.copy()
        _old_draw_gray(addon, a, boss)
        addon._draw_gray(b, boss)
        assert _bytes(a) == _bytes(b), (seed, g)
        assert _bytes(b) != _bytes(src)


def test_draw_gray_cost(frame_addon):
    """Mest 0,4 × tími gömlu leiðarinnar (hlutfall í sama prófi, besta af 12), við fullan
    grátón (g = 1, markgildið allt hægið eftir dauða Bossins: nær allir 276 rammarnir sem
    5,7 ms mældust í, tools/v3/smoke_prof_stats.txt). Á pygame-ce 2.5.8 er blit með alfa
    255 hægast; nýja leiðin sleppir því (afrit) og vinnur á 640 × 360."""
    addon, boss = frame_addon
    addon._gray = 1.0
    src = _blocky(7)
    surf = src.copy()
    _old_draw_gray(addon, surf, boss)
    addon._draw_gray(surf, boss)                    # upphitun beggja

    def best(fn):
        out = []
        for _ in range(12):
            surf.blit(src, (0, 0))
            t = time.perf_counter()
            fn(addon, surf, boss)
            out.append(time.perf_counter() - t)
        return min(out)
    old = best(_old_draw_gray)
    new = best(lambda s, f, b: s._draw_gray(f, b))
    assert new <= 0.4 * old, (new * 1000, old * 1000)


# ══ A3 · hæðaskipti í sitt hvorum rammanum ═══════════════════════════
def _stairs_run(game, monkeypatch, split):
    from solhvorf.states import run as runmod
    # skiptingin er aðeins í glugga og --smoke (_split_allowed); hér þvinguð af eða á
    monkeypatch.setattr(runmod.RunState, "_split_allowed", lambda self: split)
    sb.veteran(game)
    run = sb.new_run(game, biome=1)
    sb.protect(run)
    sb.step(game, 3)
    return run


def test_floor_change_split_frames(game, monkeypatch):
    from solhvorf.addons import detail as detail_mod
    from solhvorf.states import run as runmod
    from solhvorf.world.generator import FloorGenerator
    run = _stairs_run(game, monkeypatch, True)
    frame = [0]
    log = []

    def spy(owner, name, label):
        real = getattr(owner, name)

        def w(*a, **k):
            log.append((label, frame[0]))
            return real(*a, **k)
        monkeypatch.setattr(owner, name, w)
    spy(runmod.RunState, "load_floor", "load_floor")
    spy(detail_mod.DetailAddon, "bake_floor", "bake1")
    spy(type(run.guide), "bake_floor", "bake2")
    monkeypatch.setattr(run, "_collect_garbage", lambda: log.append(("gc", frame[0])))
    # hooks AddonHost eru bundnar aðferðir: endurnýjaðar svo njósnin á detail virki
    run.addons._hooks["bake_floor"] = tuple(
        getattr(a, "bake_floor") for a in run.addons.addons
        if any(getattr(f, "__self__", None) is a for f in run.addons._hooks["bake_floor"]))
    run.next_floor()
    for i in range(1, 7):
        frame[0] = i
        game.step_frame(FIXED_DT, [])
    frames = dict(log)
    assert set(frames) == {"load_floor", "bake1", "bake2", "gc"}, log
    assert frames["load_floor"] < frames["bake1"] < frames["bake2"] < frames["gc"], log
    # FloorGenerator óbreyttur: sama seed gefur sömu hæð
    ref = FloorGenerator().generate(run.ctx.seed, run.ctx.biome_index)
    assert [list(r) for r in ref.tiles] == [list(r) for r in run.floor.tiles] or \
        getattr(run.floor, "layout_applied", None) is not None


def test_floor_change_split_only_in_window_and_smoke(game, monkeypatch):
    from solhvorf.states import run as runmod
    sb.veteran(game)
    run = sb.new_run(game)
    assert game.headless and not getattr(game, "smoke", False)
    assert not run._split_allowed()                     # próf án glugga: óbreytt röð
    monkeypatch.setattr(game, "smoke", True, raising=False)
    assert run._split_allowed()
    monkeypatch.setattr(runmod, "SPLIT_FLOOR_CHANGE", False)
    assert not run._split_allowed()


def _floor_image_after_stairs(monkeypatch, split):
    g = _new_game()
    try:
        run = _stairs_run(g, monkeypatch, split)
        run.next_floor()
        sb.step(g, 6)
        return _bytes(run.floor_image), _bytes(g.screen), run.ctx.biome_index
    finally:
        g.close()


def test_floor_change_split_same_floor_image_and_screen(monkeypatch):
    a = _floor_image_after_stairs(monkeypatch, False)
    b = _floor_image_after_stairs(monkeypatch, True)
    assert a[2] == b[2] == 2
    assert a[0] == b[0]                     # gólfmyndin eftir bökun: bæti fyrir bæti
    assert a[1] == b[1]                     # og skjárinn


# ══ A5 · þök skyndiminna ═══════════════════════════════════════════
def test_panel_cache_byte_cap_oldest_first():
    from solhvorf.ui import widgets
    widgets.clear_panel_cache()
    sizes = [(400 + 8 * i, 600) for i in range(30)]          # ~1 MB hvert: yfir bætaþakið
    for size in sizes:
        widgets.panel_surface(size)
        assert widgets.panel_cache_bytes() <= widgets.PANEL_CACHE_BYTES
        assert widgets.panel_cache_bytes() == sum(
            i.get_width() * i.get_height() * i.get_bytesize()
            for i in widgets._PANEL_CACHE.values())
        assert len(widgets._PANEL_CACHE) <= widgets.PANEL_CACHE_MAX
    keys = list(widgets._PANEL_CACHE)
    assert keys[-1][:2] == sizes[-1]                            # nýjasta stendur
    assert (sizes[0][0], sizes[0][1], "normal") not in widgets._PANEL_CACHE   # elsta fór
    first = keys[0]
    a = _bytes(widgets._PANEL_CACHE[first])
    widgets.clear_panel_cache()
    assert widgets.panel_cache_bytes() == 0
    assert _bytes(widgets.panel_surface(first[:2], first[2])) == a       # sama mynd
    widgets.clear_panel_cache()


def test_keylabels_render_cache_capped_oldest_first():
    from solhvorf.ui import keylabels
    keylabels.clear_cache()
    for i in range(keylabels.CACHE_MAX + 20):
        keylabels.render("texti %d [E]" % i)
        assert len(keylabels._render_cache) <= keylabels.CACHE_MAX
    assert "texti 0 [E]" not in keylabels._render_cache
    assert "texti %d [E]" % (keylabels.CACHE_MAX + 19) in keylabels._render_cache
    keylabels.clear_cache()


def test_lightmap_caches_capped_oldest_first():
    from solhvorf.render import lighting
    lm = lighting.LightMap()
    for i in range(lighting.BASE_CACHE_MAX + 6):
        lm._base((i, 100, 50))
        assert len(lm._bases) <= lighting.BASE_CACHE_MAX
    assert (0, 100, 50) not in lm._bases
    assert (lighting.BASE_CACHE_MAX + 5, 100, 50) in lm._bases
    a = _bytes(lm.radial(20, (200, 150, 90)))
    for r in range(1, lighting.RADIAL_CACHE_MAX + 4):
        lm.radial(r, (10, 10, 10))
        assert len(lm._radial) <= lighting.RADIAL_CACHE_MAX
    assert (20, (200, 150, 90)) not in lm._radial               # elsta fór fyrst
    assert _bytes(lm.radial(20, (200, 150, 90))) == a           # sama mynd aftur


def test_damage_number_cache_capped_oldest_first(game):
    from solhvorf.render import fx
    run = sb.new_run(game)
    nums = run.damage_numbers
    size, color = fx.DMG_NUM["size"], (255, 255, 255)
    nums._cache.clear()
    a = _bytes(nums.image(1, size, color))
    for k in range(2, fx.DMG_NUM_CACHE_MAX + 5):
        nums.image(k, size, color)
        assert len(nums._cache) <= fx.DMG_NUM_CACHE_MAX
    assert len(nums._cache) == fx.DMG_NUM_CACHE_MAX             # ekki tæmt: elsta fór
    assert (1, int(size), color, fx.DMG_SCALE, False) not in nums._cache
    assert _bytes(nums.image(1, size, color)) == a              # sama mynd aftur


def test_boss_tint_caches_capped():
    from solhvorf.entities.bosses import gryla, jolakottur
    for cache, cap in ((gryla._BURN_CACHE, gryla.BURN_CACHE_MAX),
                       (jolakottur._red_eyes_cache, jolakottur.RED_EYES_CACHE_MAX)):
        saved = dict(cache)
        cache.clear()
        try:
            for i in range(cap + 7):
                cache[("k", i)] = i
                assert len(cache) <= cap
            assert ("k", 0) not in cache and ("k", cap + 6) in cache
        finally:
            cache.clear()
            for k, v in saved.items():
                cache[k] = v


def test_void_shared_capped():
    from solhvorf.addons import void
    saved = dict(void._SHARED)
    void._SHARED.clear()
    try:
        for i in range(void.SHARED_MAX + 3):
            void._work_surface((8 + 2 * i, 8))
            assert len(void._SHARED) <= void.SHARED_MAX
        assert ("work", (8, 8)) not in void._SHARED
    finally:
        void._SHARED.clear()
        for k, v in saved.items():
            void._SHARED[k] = v


def test_codex_details_capped_oldest_first():
    from solhvorf.states import codex
    src = open(codex.__file__, encoding="utf-8").read()
    assert "self._details.clear()" not in src.split("def _detail", 1)[-1].split("def ", 1)[0]
    assert codex.DETAIL_CACHE_MAX == 8


def test_amma_bubble_cache_capped():
    from solhvorf.hub_features import amma_talar
    feat = amma_talar.__dict__[next(n for n, v in vars(amma_talar).items()
                                    if isinstance(v, type) and hasattr(v, "_remember"))]
    obj = feat.__new__(feat)
    obj._cache = {}
    for i in range(amma_talar.CACHE_MAX + 5):
        obj._remember(("t", i), i)
        assert len(obj._cache) <= amma_talar.CACHE_MAX
    assert ("t", 0) not in obj._cache and ("t", amma_talar.CACHE_MAX + 4) in obj._cache


# ══ A6 · textar til yfirlestrar ═════════════════════════════════════
def _export_module():
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import export_texts
    return export_texts


def test_export_texts_covers_tables():
    from solhvorf import strings
    et = _export_module()
    tables = et.collect()
    names = [n for n, _ in tables]
    assert len(names) == len(set(names))                        # hver tafla einu sinni
    expect = {}
    for n in et.table_names(strings):
        k = len(et.leaves(getattr(strings, n)))
        if k:
            expect[n] = k
    assert names == sorted(expect)
    for n, rows in tables:
        paths = [p for p, _ in rows]
        assert len(paths) == len(set(paths)) == expect[n], n    # hver lykill einu sinni
    for t in ("SAGA", "NESTI_TEXT", "LOOKS_TEXT", "SEED_UI", "REPLAY_CLI", "CODEX"):
        assert t in expect, t
    text = et.render(tables)
    for n, rows in tables:
        assert text.count("\n## %s (%d)\n" % (n, len(rows))) == 1
    # tilvísanir Sagnakversins leystar, með tilvísuninni
    from solhvorf.content.packs import v38_sagnakver as pack
    codex = dict(tables)["CODEX"]
    refs = [t for _, t in codex if any(t.endswith("[%s]" % r) for r in pack.REFS)]
    assert refs and not any(t in pack.REFS for _, t in codex)
    out = os.path.join(ROOT, "build", "test_home", str(os.getpid()), "textar.md")
    path, _ = et.write(out)
    with open(path, encoding="utf-8") as fh:
        assert fh.read() == text


# ══ A3 · samsetning (X43): sama atburðarás með og án skiptingar ══════════
def _split_trace(monkeypatch, split, draw, seed=20261212):
    """Run með föstu seed og inntaki smoke-botsins yfir upphaf runs (undir fade) og ein
    hæðaskipti (stiginn, `next_floor`), með allar viðbætur virkar og skiptinguna þvingaða á
    eða af. Skilar (events_sha1, mælipunktar)."""
    from solhvorf import addons
    from solhvorf.core import replay
    from solhvorf.smoke import SmokeBot
    from solhvorf.states import run as runmod
    monkeypatch.setattr(runmod.RunState, "_split_allowed", lambda self: split)
    old_sel = addons.selected()
    addons.select(None)
    random.seed(4242)
    g = _new_game()
    points = []
    try:
        sb.veteran(g)
        tracer = replay.Tracer(g).start()
        g.start_run(seed=seed)
        run = g.stack.top
        assert isinstance(run, runmod.RunState) and g.fx.fading
        assert run.addons.addons, "engar viðbætur virkar"
        bot = SmokeBot(seed)
        split_seen = [False]

        def snap(i):
            p = run.player
            ents = sorted((type(e).__name__, round(e.pos.x, 6), round(e.pos.y, 6),
                           getattr(e, "hp", None)) for e in run.entities if e.alive)
            points.append((i, run.ctx.biome_index, run.rng.getstate(), random.getstate(),
                           (round(p.pos.x, 6), round(p.pos.y, 6)), p.hp,
                           round(float(p.lantern.oil), 6), len(ents), ents))

        for i in range(700):
            if i == 200:
                run.next_floor()
            top = g.stack.top
            overlay = top is not None and (getattr(top, "is_overlay", False)
                                           or getattr(top, "panel", None) is not None)
            events = list(bot.events(i, overlay=overlay))
            if draw:
                g.step_frame(FIXED_DT, events)
            else:
                g.advance_logic(events, FIXED_DT)
            split_seen[0] = split_seen[0] or bool(run._split)
            if i in (0, 1, 2, 10, 199, 201, 202, 203, 204, 210, 260, 510, 699):
                snap(i)
        assert run.ctx.biome_index == 2, "hæðaskiptin urðu ekki"
        assert split_seen[0] == split, "skiptingin var ekki eins og þvingað var"
        return tracer.hexdigest(), points
    finally:
        g.close()
        addons.select(old_sel)


@pytest.mark.parametrize("draw", [True, False], ids=["gluggi", "an_teikningar"])
def test_split_floor_change_same_events(monkeypatch, draw):
    """X43: skipting hæðaskipta (glugginn og --smoke) breytir ENGU í atburðarásinni miðað
    við gömlu röðina (headless próf, --play, --replay --headless): sömu atburðir á
    EventBus (kennitala eins og events_sha1), sama run.rng og random eftir hæðaskiptin og
    300 skrefum síðar, sama staða, líf og lýsi Sunnu og sömu verur á sömu skrefum."""
    from solhvorf.states import run as runmod
    off_sha, off_pts = _split_trace(monkeypatch, False, draw)
    on_sha, on_pts = _split_trace(monkeypatch, True, draw)
    assert len(on_pts) == len(off_pts) == 13
    for a, b in zip(off_pts, on_pts):
        assert a == b, "munur á skrefi %d" % a[0]
    assert on_sha == off_sha
    assert runmod.SPLIT_FLOOR_CHANGE is True        # skiptingin stendur (X43)
