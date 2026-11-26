# tests/test_p14_bossframe.py: rammi Boss-bardaga og lokaskjáir (áfangi 2 · P14)
import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import time  # noqa: E402

import pygame  # noqa: E402
import pytest  # noqa: E402

from solhvorf import addons  # noqa: E402
from solhvorf.config import COLORS, FIXED_DT, WINDOW  # noqa: E402
from solhvorf.scenes import base as sb  # noqa: E402

MS = FIXED_DT * 1000.0


def _steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def _rgb(c):
    c = pygame.Color(c)
    return (c.r, c.g, c.b)


def _near(c, ref, tol=3):
    return all(abs(a - b) <= tol for a, b in zip(tuple(c)[:3], _rgb(ref)))


@pytest.fixture
def game():
    from solhvorf.game import Game
    addons.select(None)
    g = Game(headless=True, audio=False, save_path=None)
    yield g
    g.close()
    addons.select(None)


def _frame(run):
    return run.addons.get("boss_frame")


def _draw(run, without=False, monkeypatch=None):
    surf = pygame.Surface(WINDOW)
    if without:
        addon = _frame(run)
        hooks = run.addons._hooks
        old = hooks["draw_screen"]
        hooks["draw_screen"] = tuple(f for f in old if getattr(f, "__self__", None) is not addon)
        try:
            run.draw(surf, 1.0)
        finally:
            hooks["draw_screen"] = old
    else:
        run.draw(surf, 1.0)
    return surf


# ── Viðbótin ──────────────────────────────────────
def test_discovered_by_name():
    from solhvorf.addons.boss_frame import BossFrameAddon
    found = addons.discover()
    assert BossFrameAddon in found
    assert addons.addon_name(BossFrameAddon) == "boss_frame"


def test_draws_nothing_without_boss_fight(game):
    run = sb.new_run(game)
    sb.protect(run)
    _steps(game, 30)
    addon = _frame(run)
    assert addon is not None and not addon.active()
    surf = pygame.Surface(WINDOW)
    run.draw(surf, 1.0)
    before = pygame.image.tobytes(surf, "RGB")
    addon.draw_screen(surf)
    assert pygame.image.tobytes(surf, "RGB") == before


def test_draws_nothing_in_benchmark_hall(game):
    run = sb.new_run(game)
    run.benchmark = True
    sb.protect(run)
    _steps(game, 10)
    assert _frame(run).letterbox_px() == 0 and not _frame(run).active()


def test_letterbox_during_intro_and_gone_after(game):
    from solhvorf.addons.boss_frame import LB_H, LB_OUT_MS
    run, boss = sb.boss_hall(game, skip=False)
    addon = _frame(run)
    _steps(game, round(1200 / MS))
    assert addon.letterbox_px() == LB_H <= 48
    a = _draw(run)
    b = _draw(run, without=True)
    assert tuple(a.get_at((640, 10)))[:3] == (0, 0, 0)
    assert tuple(a.get_at((640, 710)))[:3] == (0, 0, 0)
    # Brún randarinnar sést (rendurnar eru teiknaðar) …
    assert any(a.get_at((x, LB_H - 1)) != b.get_at((x, LB_H - 1)) for x in range(0, 1280, 16))
    # … en HUD er ofan á: lýsisstikan, hjörtun og Boss-stikan óbreytt.
    for p in [(100, 77), (200, 77), (40, 36), (640, 673), (500, 673), (62, 658)]:
        assert a.get_at(p) == b.get_at(p), p
    # Innkoman endar á sama tíma og áður; rendurnar renna út.
    while run.intro_time_ms() is not None:
        _steps(game, 1)
    assert boss.fsm.state == "idle"
    assert addon.letterbox_px() > 0
    _steps(game, round(LB_OUT_MS / MS) + 2)
    assert addon.letterbox_px() == 0
    assert not addon.active()


def test_intro_and_card_timing_unchanged(game):
    run, boss = sb.boss_hall(game, skip=False)
    intro = boss.cfg["intro_ms"]
    seen = []
    for _ in range(round((intro + 400) / MS)):
        t = run.intro_time_ms()
        seen.append((t, run.boss_card_visible()))
        _steps(game, 1)
    card = [t for t, v in seen if v]
    assert card and intro - 1000 - MS <= min(card) <= intro - 1000 + MS
    assert max(t for t, _ in seen if t is not None) < intro + MS


def test_card_frame_draws_ornament_and_spotlight(game):
    run, boss = sb.boss_hall(game, skip=False)
    while not run.boss_card_visible():
        _steps(game, 1)
    _steps(game, 30)
    a = _draw(run)
    b = _draw(run, without=True)
    # Gyllt brúnalína neðan við borðann (y 398) og myrkur utan Bossins.
    assert any(a.get_at((x, 398)) != b.get_at((x, 398)) for x in range(300, 980, 4))
    assert sum(a.get_at((300, 500))[:3]) <= sum(b.get_at((300, 500))[:3])


def _cross_phase(game, run, boss):
    t2, _ = boss.thresholds()
    boss.hp = t2 + 5
    sb.hurt(boss, run, 10)


def _phase_game(select):
    from solhvorf.game import Game
    addons.select(select)
    g = Game(headless=True, audio=False, save_path=None)
    run, boss = sb.boss_hall(g)
    _steps(g, 20)
    sb.protect(run)
    return g, run, boss


def _all_but_frame():
    return [addons.addon_name(c) for c in addons.discover()
            if addons.addon_name(c) != "boss_frame"]


def test_phase_numeral_shows_and_fades(game):
    from solhvorf.addons.boss_frame import PHASE_NUM_MS
    run, boss = sb.boss_hall(game)
    _steps(game, 20)
    addon = _frame(run)
    _cross_phase(game, run, boss)
    _steps(game, round(400 / MS))
    assert boss.phase == 2
    assert addon.numeral_alpha() == 255
    a = _draw(run)
    b = _draw(run, without=True)
    x, y, h = addon._screen_of(boss, lift=1.0)
    region = [(xx, yy) for xx in range(x - 40, x + 41, 4) for yy in range(max(0, y - 160), y, 4)]
    assert any(a.get_at(p) != b.get_at(p) for p in region)
    _steps(game, round(PHASE_NUM_MS / MS) + 2)
    assert addon.numeral_alpha() == 0


def test_phase_changes_no_hit_stop_trauma_or_time_scale():
    out = []
    for select in (None, _all_but_frame()):
        g, run, boss = _phase_game(select)
        rec = []
        _cross_phase(g, run, boss)
        for _ in range(60):
            rec.append((round(run.hit_stop_ms, 6), round(run.camera.trauma, 6),
                        round(run.time_scale, 6), round(run.slowmo_ms, 6), boss.fsm.state))
            _steps(g, 1)
        out.append(rec)
        g.close()
    addons.select(None)
    assert out[0] == out[1]


def _death_steps(select):
    """Skref frá dauða Bossins þar til rúnavalið opnast; og hvort bylgjan sást."""
    from solhvorf.addons.boss_frame import wave_progress
    from solhvorf.game import Game
    from solhvorf.states.rune_choice import RuneChoiceState
    addons.select(select)
    g = Game(headless=True, audio=False, save_path=None)
    run, boss = sb.boss_hall(g)
    _steps(g, 20)
    sb.protect(run)
    boss.hp = 1
    sb.hurt(boss, run, 5)
    waves, grays = [], []
    frame = _frame(run)
    for n in range(1, 600):
        _steps(g, 1)
        if frame is not None:
            waves.append(wave_progress(run.boss))
            grays.append(frame.gray_amount())
            if waves[-1] is not None and 0.3 < waves[-1] < 0.6 and not hasattr(g, "_p14"):
                a = _draw(run)
                b = _draw(run, without=True)
                g._p14 = sum(sum(a.get_at((x, 40))[:3]) - sum(b.get_at((x, 40))[:3])
                             for x in range(0, 1280, 64))
        if isinstance(g.stack.top, RuneChoiceState):
            break
    seen = getattr(g, "_p14", None)
    after = (frame.active(), _draw(run).get_at((5, 5)) == _draw(run, True).get_at((5, 5))) \
        if frame is not None else None
    g.close()
    return n, waves, grays, seen, after


def test_death_gray_wave_and_rune_choice_same_step():
    n_with, waves, grays, seen, after = _death_steps(None)
    n_without, *_ = _death_steps(_all_but_frame())
    addons.select(None)
    assert n_with == n_without
    assert max(grays) == 1.0                        # grátónn í slow motion
    assert grays[-1] == 0.0
    assert any(w is not None for w in waves)        # ljósbylgjan …
    assert seen is not None and seen > 0            # … lýsir skjáinn
    assert waves[-1] is None                        # … og er horfin
    assert after == (False, True)


# ── Sigurskjárinn ─────────────────────────────────
def _victory(game, silver=131):
    from solhvorf.states.victory import VictoryState
    v = VictoryState(game)
    game.stack.switch(v, summary={"result": "victory", "biome_index": 3, "biome": "hellir",
                                  "time_s": 125.0, "kills": 12, "damage_dealt": 340,
                                  "runes": [], "silver": silver, "seed": 42})
    return v


def test_victory_corners_and_sky_layers(game):
    v = _victory(game)
    surf = pygame.Surface(WINDOW)
    v.draw(surf, 0.5)
    assert tuple(surf.get_at((0, 0)))[:3] == _rgb(COLORS["bg"])
    assert tuple(surf.get_at((1279, 0)))[:3] == _rgb(COLORS["bg"])
    mids = [tuple(surf.get_at((900, 24)))[:3]]
    for _ in range(3):
        _steps(game, 60)
        v.draw(surf, 0.5)
        mids.append(tuple(surf.get_at((900, 24)))[:3])
    assert len(set(mids)) == 4
    _steps(game, 60)
    v.draw(surf, 0.5)
    assert _near(surf.get_at((0, 0)), "#FFD166")
    assert _near(surf.get_at((1279, 0)), "#FFD166")


def test_victory_summary_rows_one_by_one_and_silver_counts(game):
    v = _victory(game)
    final = v.silver_amount()
    assert v.rows_shown() == 0 and v.shown_silver() == 0
    counts, shown = [], []
    for _ in range(420):
        _steps(game, 1)
        counts.append(v.rows_shown())
        shown.append(v.shown_silver())
        assert v.shown_silver() <= final
    assert counts == sorted(counts) and counts[-1] == 5
    assert {1, 2, 3, 4, 5} <= set(counts)
    first_row = counts.index(1)
    assert first_row * MS >= 3500                   # eftir að sólin er komin upp
    assert shown == sorted(shown) and shown[-1] == final
    assert len(set(shown)) > 5                      # telur upp


def test_victory_buttons_work_immediately(game):
    from solhvorf.config import KEYS
    from solhvorf.states.main_menu import MainMenuState
    _victory(game)
    sb.tap(game, KEYS["move_right"][0])
    sb.tap(game, KEYS["confirm"][0])
    assert isinstance(game.stack.top, MainMenuState)


def test_victory_same_steps_same_image():
    from solhvorf.game import Game
    imgs = []
    for _ in range(2):
        g = Game(headless=True, audio=False, save_path=None)
        v = _victory(g)
        _steps(g, 200)
        surf = pygame.Surface(WINDOW)
        v.draw(surf, 0.5)
        imgs.append(pygame.image.tobytes(surf, "RGB"))
        g.close()
    assert imgs[0] == imgs[1]


# ── Game over ─────────────────────────────────────
def _over(game):
    from solhvorf.states.game_over import GameOverState
    over = GameOverState(game)
    game.stack.switch(over, summary={"result": "death", "biome_index": 1, "biome": "hraun",
                                     "time_s": 125.0, "kills": 12, "damage_dealt": 340,
                                     "runes": [], "silver": 131, "seed": 42,
                                     "killed_by": "draugur"})
    return over


def _flame_px():
    from solhvorf.states import game_over as go
    ox = go.LAMP_CENTER_X - len(go.LAMP_GRID[0]) * go.LAMP_BLOCK // 2
    return ox + 5 * go.LAMP_BLOCK + 1, go.LAMP_TOP + 11 * go.LAMP_BLOCK - 2 * go.LAMP_BLOCK + 1


def test_game_over_flame_bright_then_out(game):
    from solhvorf.states.game_over import FLAME_OUT_MS
    over = _over(game)
    surf = pygame.Surface(WINDOW)
    over.draw(surf, 0.5)
    assert over.flame() == 1.0
    assert tuple(surf.get_at((5, 5)))[:3] == _rgb("#0B0C12")
    bright = surf.get_at(_flame_px())
    assert bright.r > 200 and bright.g > 120
    _steps(game, round(FLAME_OUT_MS / MS) + 2)
    over.draw(surf, 0.5)
    assert over.flame() == 0.0
    dark = surf.get_at(_flame_px())
    assert dark.r < 80 and dark.g < 80
    assert tuple(surf.get_at((5, 5)))[:3] == _rgb("#0B0C12")


def test_game_over_rows_come_in_and_buttons_work_immediately(game):
    from solhvorf.config import KEYS
    from solhvorf.states.main_menu import MainMenuState
    over = _over(game)
    assert over.rows_shown() == 0
    counts = []
    for _ in range(260):
        _steps(game, 1)
        counts.append(over.rows_shown())
    assert counts == sorted(counts) and counts[-1] == 5 and {1, 2, 3, 4} <= set(counts)
    assert over.shown_silver() == over.silver_amount()
    over2 = _over(game)
    assert over2.anim_ms == 0.0
    sb.tap(game, KEYS["move_right"][0])
    sb.tap(game, KEYS["confirm"][0])
    assert isinstance(game.stack.top, MainMenuState)


# ── Afköst ────────────────────────────────────────
@pytest.mark.parametrize("which", ["victory", "game_over"])
def test_no_new_surface_per_frame_and_fast(game, monkeypatch, which):
    state = _victory(game) if which == "victory" else _over(game)
    surf = pygame.Surface(WINDOW)
    for _ in range(420):                            # allt komið inn (cache fyllt)
        _steps(game, 1)
    state.draw(surf, 0.5)
    real = pygame.Surface

    def boom(*a, **k):
        raise AssertionError("ný Surface í teikningu skjásins")

    monkeypatch.setattr(pygame, "Surface", boom)
    for _ in range(30):
        _steps(game, 1)
        state.draw(surf, 0.5)
    monkeypatch.setattr(pygame, "Surface", real)
    best = None
    for _ in range(3):
        t0 = time.perf_counter()
        for _ in range(60):
            state.draw(surf, 0.5)
        ms = (time.perf_counter() - t0) * 1000.0 / 60
        best = ms if best is None else min(best, ms)
    assert best < 3.0, best
