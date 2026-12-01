"""Minni (bylgja 8, v3): skyndiminni og tilvísanir sem lifðu of lengi.

Tillögur minnisrýninnar (build/v3b9_mem/SKYRSLA.md):
- A: skyndiminni skjáa (Game over, sigurskjár, aðalvalmynd, rúnaval) tæmd þegar skjárinn
  hættir; næsta teikning er bæti fyrir bæti sú sama.
- C: PostFX-eintök deila svörtu myndinni og Blossamyndinni.
- B: BossFrameAddon losar myndir sínar þegar Bossinn er horfinn (líka á nýrri hæð).
- E (show_gryla._CACHE tæmt á nýrri hæð) var sleppt: test_p26_perf
  (test_addon_alloc_counters_still_in_steady_fight) gerir ráð fyrir fylltu cache.
- F: V38 heldur hvorki hæð né viðbót Krossgatna lifandi; InputManager fyrri leiks losnar.
"""

import gc
import os
import weakref

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402
import pytest  # noqa: E402

from solhvorf.config import FIXED_DT, WINDOW  # noqa: E402
from solhvorf.scenes import _new_game  # noqa: E402
from solhvorf.scenes import base as sb  # noqa: E402
from solhvorf.states.base import GameState  # noqa: E402

SUMMARY = {"result": "death", "biome_index": 1, "biome": "hraun", "time_s": 125.0,
           "kills": 12, "damage_dealt": 340, "runes": [], "silver": 131, "seed": 42,
           "killed_by": "draugur"}


@pytest.fixture
def game():
    g = _new_game()
    yield g
    g.close()


def _bytes(surf):
    return pygame.image.tobytes(surf, "RGB")


def _leave(game):
    """Skjárinn hættir (exit) þegar annað ástand tekur við."""
    game.stack.switch(GameState(game))


def _shot(state, n_updates=0):
    for _ in range(n_updates):
        state.update(FIXED_DT)
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    state.draw(surf, 0.5)
    return _bytes(surf)


def _rebuilt_same(state, clear, n_updates):
    """Sami skjár teiknaður, skyndiminnið tæmt, teiknaður aftur (sama augnablik): sömu bæti."""
    first = _shot(state, n_updates)
    clear()
    return _shot(state) == first


# ── A: skjáir ─────────────────────────────────────
def _game_over(game):
    from solhvorf.states.game_over import GameOverState
    s = GameOverState(game)
    game.stack.switch(s, summary=dict(SUMMARY))
    return s


def _victory(game):
    from solhvorf.states.victory import VictoryState
    s = VictoryState(game)
    game.stack.switch(s, summary=dict(SUMMARY, result="victory", biome_index=3,
                                      biome="hellir"))
    return s


def _menu(game):
    from solhvorf.states.main_menu import MainMenuState
    s = MainMenuState(game)
    game.stack.switch(s)
    return s


def test_game_over_cache_empty_after_exit_and_same_image(game):
    from solhvorf.states import game_over as go
    state = _game_over(game)
    assert _rebuilt_same(state, go.clear_cache, 240)
    assert len(go._GO_CACHE) > 0
    _leave(game)
    assert go._GO_CACHE == {}


def test_victory_cache_empty_after_exit_and_same_image(game):
    from solhvorf.states import game_over as go
    from solhvorf.states import victory
    state = _victory(game)

    def clear():
        victory.clear_shared()
        go.clear_cache()
        state._lay = None
    assert _rebuilt_same(state, clear, 300)
    assert len(victory._SHARED) > 0
    _leave(game)
    assert victory._SHARED == {} and go._GO_CACHE == {}


def test_main_menu_layers_empty_after_exit_and_same_image(game):
    from solhvorf.states import main_menu
    state = _menu(game)

    def clear():
        main_menu.clear_layers()
        state._layers = None
    assert _rebuilt_same(state, clear, 90)
    assert len(main_menu._LAYERS) > 0
    _leave(game)
    assert main_menu._LAYERS == {} and state._layers is None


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


def test_rune_choice_caches_empty_after_exit_capped_and_same_image(game):
    from solhvorf.states import rune_choice as rc
    run, state = _rune_choice(game)
    assert _rebuilt_same(state, rc.clear_cache, 90)
    assert len(rc._CARD_CACHE) > 0 and len(rc._SHARED) > 0
    game.stack.pop()
    assert rc._CARD_CACHE == {} and rc._SHARED == {}
    # Þak: fleiri rúnir en CARD_CACHE_MAX fara aldrei yfir það
    for rid in sorted(rc.RUNES)[:rc.CARD_CACHE_MAX + 4]:
        rc.card_surface(game.assets, rid)
        assert len(rc._CARD_CACHE) <= rc.CARD_CACHE_MAX
    rc.clear_cache()


def test_rune_choice_entering_buffer_matches_fresh_copy(game):
    """Innkoman: biðminni sem er fyllt aftur gefur sömu mynd og body.copy() í fyrsta sinn."""
    from solhvorf.states import rune_choice as rc
    run, s1 = _rune_choice(game)
    offer = list(s1.offer)
    surf = pygame.Surface(WINDOW)
    for _ in range(9):                         # spjöldin á miðri leið (biðminnið í notkun)
        s1.update(FIXED_DT)
        surf.fill((0, 0, 0))
        s1.draw(surf, 0.5)
    assert any(s1.card_progress(i) < 1.0 for i in range(len(offer)))
    assert s1._flip_bufs
    a = _bytes(surf)
    s2 = rc.RuneChoiceState(game)
    s2.enter(run=run, offer=offer, source="boss", can_skip=False)
    for _ in range(9):
        s2.update(FIXED_DT)
    surf.fill((0, 0, 0))
    s2.draw(surf, 0.5)                         # fyrsta teikning: body.copy()
    assert _bytes(surf) == a
    game.stack.pop()


# ── C: PostFX ─────────────────────────────────────
def test_postfx_instances_share_black_and_flash(game):
    from solhvorf.render import fx as fxmod
    a, b = game.fx, fxmod.PostFX()
    assert not hasattr(a, "_black") and not hasattr(b, "_flash_surf")
    base = pygame.Surface(WINDOW)
    base.fill((90, 120, 30))
    outs = []
    for f in (a, b):
        f.clear()
        f.fade_out(100)
        f.update(0.05)                          # hálfnað: alpha 128
        f.flash((200, 40, 40), 180, 400)
        out = base.copy()
        f.draw(out)
        outs.append(_bytes(out))
        f.clear()
    assert outs[0] == outs[1]
    blacks = [k for k in fxmod._FULL if k[0] == "black"]
    flashes = [k for k in fxmod._FULL if k[0] == "flash"]
    assert blacks == [("black", WINDOW)] and flashes == [("flash", WINDOW)]
    # Sama mynd og áður (sér mynd á eintak, fyllt og alpha sett fyrir blit)
    ref = base.copy()
    flash = pygame.Surface(WINDOW)
    flash.fill((200, 40, 40))
    flash.set_alpha(int(round(180 * fxmod.flash_scale())))
    ref.blit(flash, (0, 0))
    black = pygame.Surface(WINDOW)
    black.fill((0, 0, 0))
    black.set_alpha(int(round(fxmod.ALPHA_MAX * 0.5)))
    ref.blit(black, (0, 0))
    assert outs[0] == _bytes(ref)


# ── B: BossFrameAddon ─────────────────────────────
def test_boss_frame_cache_released_after_boss_and_floor(game):
    from solhvorf.states.rune_choice import RuneChoiceState
    run, boss = sb.boss_hall(game, biome=1, skip=False)
    frame = run.addons.get("boss_frame")
    assert frame is not None
    for _ in range(160):                        # innkoman: kastljós og ljómi nafnspjaldsins
        sb.step(game, 1)
        run.draw(game.screen, 1.0)
    assert frame._cache or frame._full is not None
    boss.skip_intro()
    sb.protect(run)
    boss.hp = 1
    sb.hurt(boss, run, 5)
    seen = set()
    for _ in range(600):
        sb.step(game, 1)
        if isinstance(game.stack.top, RuneChoiceState):
            break
        run.draw(game.screen, 1.0)
        seen |= {str(k) for k in frame._cache}
    assert seen                                 # grátónn og bylgja við dauðann
    while isinstance(game.stack.top, RuneChoiceState):
        game.stack.pop()
    run.next_floor()
    sb.step(game, 3)
    assert run.ctx.biome_index == 2
    assert frame._cache == {} and frame._card == {} and frame._full is None


# ── F: V38 og InputManager ────────────────────────
def test_v38_holds_no_previous_floor(game):
    from solhvorf.content.packs import v38_sagnakver as v38
    sb.veteran(game)
    run = sb.new_run(game)
    sb.step(game, 2)
    room = next((r for r in run.floor.rooms if getattr(r, "variant", None)), None)
    if room is None:
        room = run.floor.rooms[0]
        room.variant = "v3b8_prof"
    v38.on_room_entered(game, room_type=room.type, index=room.index)
    mark = getattr(game, v38.GAME_FLOOR_ATTR)
    assert room.index in mark[1]
    old = weakref.ref(run.floor)
    run.next_floor()
    sb.step(game, 3)
    assert run.ctx.biome_index == 2
    gc.collect()
    assert old() is None
    # Ný hæð: talið aftur (eins og áður: sama herbergi telst einu sinni á hæð)
    room2 = run.floor.rooms[0]
    room2.variant = room2.variant or "v3b8_prof"
    v38.on_room_entered(game, room_type=room2.type, index=room2.index)
    assert getattr(game, v38.GAME_FLOOR_ATTR)[1] == {room2.index}


def test_v38_crossroads_weak_and_counts_same(game, monkeypatch):
    from solhvorf.content.packs import v38_sagnakver as v38

    class CrossroadsAddon:
        def __init__(self):
            self.history = []

    class _Host:
        def __init__(self, addon):
            self.addons = [addon]

    class _Run:
        def __init__(self, addon):
            self.addons = _Host(addon)

    addon = CrossroadsAddon()
    fake = _Run(addon)
    monkeypatch.setattr(v38, "_run_of", lambda g: fake)
    save = game.save_data
    addon.history += ["a", "b"]
    assert v38._crossroads(game, save) == [v38.CROSSROADS_KEY]      # tvö ótalin
    assert v38._crossroads(game, save) == []                        # ekkert nýtt
    addon.history.append("c")
    assert v38._crossroads(game, save) == [v38.CROSSROADS_KEY]
    assert getattr(game, v38.GAME_CROSS_ATTR)[1] == 3
    ref = weakref.ref(addon)
    fake.addons.addons = []
    del addon
    gc.collect()
    assert ref() is None                        # leikurinn heldur viðbótinni ekki lifandi
    v38.on_run_ended(game)
    assert v38.GAME_CROSS_ATTR not in vars(game) and v38.GAME_FLOOR_ATTR not in vars(game)


def test_previous_game_input_manager_is_freed():
    from solhvorf.core.input import InputManager, active_input
    g1 = _new_game()
    ref = weakref.ref(g1.input)
    assert active_input() is g1.input
    g1.close()
    del g1
    g2 = _new_game()
    try:
        gc.collect()
        assert ref() is None
        assert active_input() is g2.input
    finally:
        g2.close()
    del g2
    gc.collect()
    # Enginn lifandi: sjálfgefnar bindingar (eins og InputManager() sem var hent)
    spare = active_input()
    assert spare is not None and spare.bus is None
    assert spare.bindings() == InputManager().bindings()
