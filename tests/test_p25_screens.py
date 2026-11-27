"""P25: skjáirnir sem eftir voru (achievements, tölfræði, stillingar, Amma prjónar og
vopnakistan) — útlitið breytist, hnit, textar og hegðun ekki."""

import time

import pygame
import pytest

from solhvorf import scenes, strings
from solhvorf.config import COLORS, FIXED_DT, UI

from expected_counts import EXPECTED

STEADY_WARMUP = 40


def _setup(name, extra=None):
    scenes.discover()
    sc = scenes.SCENES[name]
    game = scenes._new_game()
    sc.func(game)
    for _ in range(sc.steps if extra is None else extra):
        game.step_frame(FIXED_DT, [])
    return game


def _steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def _key(game, name):
    code = pygame.key.key_code(name)
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYDOWN, key=code, mod=0, unicode="",
                                                  scancode=0)])
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYUP, key=code, mod=0, unicode="",
                                                  scancode=0)])


def _region(game, rect):
    rect = pygame.Rect(rect).clip(game.screen.get_rect())
    return pygame.image.tobytes(game.screen.subsurface(rect), "RGB")


def _rgb(c):
    return tuple(pygame.Color(c))[:3]


def _brightness(game, rect):
    data = _region(game, rect)
    return sum(data) / max(1, len(data))


ALL = ("ach_full", "ach_empty", "stats_full", "stats_empty", "settings", "hub_amma",
       "amma_full", "chest_full", "chest_all", "hub_weapons")


# ── Allir skjáir ──────────────────────────────────
@pytest.mark.parametrize("name", ALL)
def test_screen_draws_empty_and_full(name):
    game = _setup(name)
    _steps(game, 3)
    game.stack.draw(game.screen, 1.0)
    game.close()


def _motion_rects(name, game):
    top = game.stack.top
    if name == "settings":
        return [top.preview_rect()]
    return [pygame.Rect(0, 300, 240, 260)]           # Amma vinstra megin við listann


@pytest.mark.parametrize("name", ["settings", "hub_amma"])
def test_motion_differs_and_is_repeatable(name):
    a = _setup(name)
    rect = _motion_rects(name, a)[0]
    first = _region(a, rect)
    _steps(a, 30)
    second = _region(a, rect)
    assert first != second
    b = _setup(name)
    _steps(b, 30)
    assert pygame.image.tobytes(a.screen, "RGB") == pygame.image.tobytes(b.screen, "RGB")
    a.close()
    b.close()


# ── Achievements ──────────────────────────────────
def test_sixteen_distinct_icons():
    from solhvorf.meta.achievements import ACHIEVEMENTS
    from solhvorf.states.achievements import ACH_ICONS, achievement_icon
    game = _setup("ach_empty")
    assert set(ACH_ICONS) == set(ACHIEVEMENTS)
    seen = set()
    for aid in ACHIEVEMENTS:
        img = achievement_icon(game.assets, aid)
        assert max(img.get_size()) <= 44
        seen.add((img.get_size(), pygame.image.tobytes(img, "RGBA")))
    assert len(seen) == EXPECTED["achievements"]
    game.close()


def test_open_card_brighter_than_locked_and_bar_follows_progress():
    from solhvorf.meta.achievements import ACHIEVEMENTS
    from solhvorf.states.achievements import BAR_FILL, card_rect
    game = _setup("ach_full")
    state = game.stack.top
    order = list(ACHIEVEMENTS)
    opened = [_brightness(game, card_rect(order.index(a)))
              for a in ("first_light", "daybreak", "solstice")]
    locked = [_brightness(game, card_rect(order.index(a)))
              for a in ("new_clothes", "stone_garden", "master")]
    assert min(opened) > max(locked) * 1.2
    for aid in ("thief_caught", "rune_master", "knitting", "dancer"):
        bar = state.bar_rect(aid)
        frac = state.progress_fraction(aid)
        assert bar is not None and bar.w > 20
        y = bar.y + 2
        filled = sum(1 for x in range(bar.x, bar.right)
                     if tuple(game.screen.get_at((x, y)))[:3] == _rgb(BAR_FILL))
        assert abs(filled - bar.w * frac) <= 2, (aid, filled, bar.w, frac)
    assert state.bar_rect("first_light") is None
    game.close()


@pytest.mark.parametrize("name", ["ach_full", "ach_empty"])
def test_no_card_text_outside_card(name):
    from solhvorf.meta.achievements import ACHIEVEMENTS
    from solhvorf.states.achievements import card_rect, icon_rect
    game = _setup(name)
    state = game.stack.top
    for i, aid in enumerate(ACHIEVEMENTS):
        rect = card_rect(i)
        for text, pos, size, align in state.card_lines(aid):
            r = game.assets.font(size).render(text, True, (255, 255, 255)).get_rect()
            setattr(r, align, pos)
            assert rect.contains(r), (aid, text)
            assert not r.colliderect(icon_rect(i)), (aid, text)      # skraut aldrei undir texta
    game.close()


# ── Tölfræði ──────────────────────────────────────
def test_stats_all_twenty_texts_drawn_and_scroll_clamps(monkeypatch):
    from solhvorf.states import stats as stats_mod
    game = _setup("stats_full")
    state = game.stack.top
    drawn = []
    real = stats_mod.render_text

    def spy(assets, text, *a, **k):
        drawn.append(text)
        return real(assets, text, *a, **k)

    monkeypatch.setattr(stats_mod, "render_text", spy)
    state._chrome = None
    state._strip = None
    state.draw(game.screen, 1.0)
    lines = state.stat_lines()
    assert len(lines) == EXPECTED["stat_keys"]
    for label, value in lines:
        assert label in drawn and value in drawn
    assert len(state.history) == 20
    assert state.scroll == 3
    for _ in range(30):
        _key(game, "s")
    assert state.scroll == state.max_scroll() == 20 - state.visible_rows()
    assert state.history_rows()[-1][0]["silver"] == str(40 + 17 * 19)
    assert state.scrollbar_rects() is not None
    for _ in range(30):
        _key(game, "w")
    assert state.scroll == 0
    game.close()


def test_stats_empty_has_no_scrollbar():
    game = _setup("stats_empty")
    state = game.stack.top
    assert state.history_rows() == [] and state.scrollbar_rects() is None
    game.close()


# ── Stillingar ────────────────────────────────────
def test_settings_rows_unchanged_and_preview_reacts():
    from solhvorf.states.settings import row_rect
    game = _setup("settings")
    state = game.stack.top
    for i, w in enumerate(state.widgets):
        assert w.rect == row_rect(i) == pygame.Rect(252, 154 + 46 * i, 776, 40)
    labels = [w.label for w in state.widgets]
    assert labels == ["Heild", "Hljóðbrellur", "Tónlist", "Hljóð af", "Fullscreen", "VSync",
                      "Damage numbers", "FPS", "Screen shake"]
    # Fókus á Heild: forskoðunin bregst við sleðanum (sama klukka).
    state.focus = 0
    state.preview_y = 0.0
    state.update(10.0)                       # forskoðunin komin á sinn stað
    rect = state.preview_rect()
    t = state.age_ms
    game.settings["master_volume"] = 0.9
    state.draw(game.screen, 1.0)
    loud = _region(game, rect)
    game.settings["master_volume"] = 0.2
    state.age_ms = t
    state.draw(game.screen, 1.0)
    quiet = _region(game, rect)
    assert loud != quiet
    # Önnur lína í fókus: önnur forskoðun.
    state.focus = 4
    state.update(10.0)
    state.age_ms = t
    state.draw(game.screen, 1.0)
    other = _region(game, state.preview_rect())
    state.focus = 0
    state.update(10.0)
    state.age_ms = t
    state.draw(game.screen, 1.0)
    assert _region(game, state.preview_rect()) != other
    game.close()


# ── Amma prjónar ──────────────────────────────────
def test_amma_rects_garment_images_and_purchase_leaves_nothing():
    from solhvorf.states.hub import (GARMENT_BOX_DX, GARMENT_ICON_BOX, GARMENT_ORDER,
                                     HubState, amma_buy_rect, amma_row_rect)
    for i in range(6):
        assert amma_row_rect(i) == pygame.Rect(252, 159 + 69 * i, 776, 60)
        assert amma_buy_rect(i) == pygame.Rect(880, 169 + 69 * i, 140, 40)
    game = _setup("amma_strip", extra=0)
    hub = game.stack.top
    assert hub.panel == "amma"
    panel = _rgb(UI["panel"])
    for i in range(6):
        r = amma_row_rect(i)
        box = pygame.Rect(r.x + GARMENT_BOX_DX, r.y + 10, GARMENT_ICON_BOX, r.h - 20)
        colors = {tuple(game.screen.get_at((x, y)))[:3] for x in range(box.x, box.right, 2)
                  for y in range(box.y, box.bottom, 2)}
        assert len(colors - {panel, _rgb(UI["panel_hi"])}) > 4, GARMENT_ORDER[i]
    meta = game.meta
    before = meta.garment_level("vettlingar")
    silver = meta.silver
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0,
                                                  unicode="", scancode=0)])
    assert meta.garment_level("vettlingar") == before + 1 and meta.silver < silver
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYUP, key=pygame.K_RETURN, mod=0,
                                                  unicode="", scancode=0)])
    assert hub._p25_knit                         # hreyfingin er í gangi
    _steps(game, 60)
    assert not hub._p25_knit
    row = amma_row_rect(0)
    after = _region(game, row)
    fresh = HubState(game)
    fresh.enter()
    fresh.panel = "amma"
    fresh.focus = hub.focus
    fresh.room.t_ms = hub.room.t_ms
    fresh.draw(game.screen, 1.0)
    assert _region(game, row) == after
    game.close()


# ── Vopnakistan ───────────────────────────────────
def test_weapon_rows_locked_condition_mini_and_selected_gold(monkeypatch):
    from solhvorf.states import hub as hub_mod
    from solhvorf.states.hub import SOCKET_FILL, weapon_row_rect
    for i in range(4):
        assert weapon_row_rect(i) == pygame.Rect(252, 162 + 103 * i, 776, 85)
    game = _setup("chest_full")
    hub = game.stack.top
    assert hub.panel == "weapons" and hub.weapon_status("stafur") == "locked"
    drawn = []
    real = hub_mod.draw_text

    def spy(surf, assets, text, *a, **k):
        r = real(surf, assets, text, *a, **k)
        drawn.append((text, r))
        return r

    monkeypatch.setattr(hub_mod, "draw_text", spy)
    hub.focus = 1
    hub.draw(game.screen, 1.0)
    cond = strings.WEAPON_REQUIREMENTS["stafur"]
    rects = [r for text, r in drawn if text == cond]
    assert rects
    mini = hub.boss_mini_rect(rects[0])
    assert weapon_row_rect(3).contains(mini) and not mini.colliderect(rects[0])
    colors = {tuple(game.screen.get_at((x, y)))[:3] for x in range(mini.x + 8, mini.right - 8, 2)
              for y in range(mini.y + 8, mini.bottom - 8, 2)}
    assert len(colors - {_rgb(SOCKET_FILL)}) > 3
    # Atgeir er valinn: gylltur rammi um skálina (ekki í fókus).
    sock = hub.weapon_socket_rect(0)
    gold = _rgb(COLORS["focus"])
    assert tuple(game.screen.get_at((sock.centerx, sock.y)))[:3] == gold
    assert tuple(game.screen.get_at((sock.x, sock.centery)))[:3] == gold
    sock2 = hub.weapon_socket_rect(2)                       # Slöngva: opin, ekki valin
    assert tuple(game.screen.get_at((sock2.x, sock2.centery)))[:3] != gold
    game.close()


def test_weapon_buy_breaks_lock_and_leaves_nothing():
    game = _setup("chest_full")
    hub = game.stack.top
    hub.focus = 1                                            # Sax, 150 silfur, 210 til
    hub.draw(game.screen, 1.0)
    assert hub.choose_weapon(1)
    _steps(game, 1)
    assert "sax" in hub._p25_breaks
    _steps(game, 60)
    assert not hub._p25_breaks
    game.close()


# ── Afköst ────────────────────────────────────────
def _draw_fn(name, game):
    top = game.stack.top
    if name in ("hub_amma", "amma_full"):
        return lambda: top._draw_amma(game.screen)
    if name in ("chest_full", "chest_all"):
        return lambda: top._draw_weapons(game.screen)
    return lambda: top.draw(game.screen, 1.0)


PERF = ("ach_full", "stats_full", "settings", "hub_amma", "chest_full")


@pytest.mark.parametrize("name", PERF)
def test_no_new_surface_per_frame_in_steady_state(name, monkeypatch):
    game = _setup(name)
    _steps(game, STEADY_WARMUP)
    fn = _draw_fn(name, game)
    fn()
    count = [0]
    real_surface = pygame.Surface

    class Counting(real_surface):
        def __init__(self, *a, **k):
            count[0] += 1
            super().__init__(*a, **k)

    monkeypatch.setattr(pygame, "Surface", Counting)
    for fname in ("scale", "smoothscale", "rotate", "flip", "rotozoom"):
        real = getattr(pygame.transform, fname)

        def wrapped(*a, _real=real, **k):
            count[0] += 1
            return _real(*a, **k)

        monkeypatch.setattr(pygame.transform, fname, wrapped)
    for _ in range(20):
        game.stack.top.update(FIXED_DT)
        fn()
    assert count[0] == 0, name
    game.close()


@pytest.mark.parametrize("name", PERF)
def test_draw_under_3_ms(name):
    game = _setup(name)
    _steps(game, STEADY_WARMUP)
    fn = _draw_fn(name, game)
    n = 60
    best = None
    for _ in range(3):
        t0 = time.perf_counter()
        for _ in range(n):
            fn()
        ms = (time.perf_counter() - t0) * 1000.0 / n
        best = ms if best is None else min(best, ms)
    assert best < 3.0, (name, best)
    game.close()


# ── Baðstofan sjálf ───────────────────────────────
def test_hub_room_without_panel_never_touches_panel_drawing(monkeypatch):
    from solhvorf.states.hub import HubState
    game = _setup("hub")
    hub = game.stack.top
    assert isinstance(hub, HubState) and hub.panel is None
    game.stack.draw(game.screen, 1.0)
    before = pygame.image.tobytes(game.screen, "RGB")

    def boom(*a, **k):
        raise AssertionError("spjald teiknað án opins spjalds")

    for fname in ("_draw_frame", "_draw_amma", "_draw_weapons", "_draw_amma_art",
                  "_draw_chest_art", "_draw_garment_row", "_draw_weapon_row"):
        monkeypatch.setattr(HubState, fname, boom)
    game.stack.draw(game.screen, 1.0)
    assert pygame.image.tobytes(game.screen, "RGB") == before
    assert hub._p25 == {}
    game.close()
