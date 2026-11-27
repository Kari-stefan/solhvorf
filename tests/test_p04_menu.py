# tests/test_p04_menu.py: aðalvalmynd á hreyfingu og stíll viðmóts (áfangi 2 · P04)
import time

import pygame
import pytest

from solhvorf.config import COLORS, FIXED_DT, KEYS, UI, WINDOW
from solhvorf.ui import layout

from expected_counts import EXPECTED


def _rgb(c):
    return tuple(pygame.Color(c))[:3]


def _key(name):
    return pygame.key.key_code(name)


def _tap(game, name):
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYDOWN, key=_key(name), mod=0,
                                                  unicode="", scancode=0)])
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYUP, key=_key(name), mod=0,
                                                  unicode="", scancode=0)])


def _menu_game():
    from solhvorf.game import Game
    from solhvorf.states.main_menu import MainMenuState
    game = Game(headless=True, audio=False)
    game.meta.silver = 10
    menu = MainMenuState(game)
    game.stack.switch(menu)
    return game, menu


def _steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


def _frame(game, n):
    _steps(game, n)
    return game.screen.copy()


def _rect_bytes(img, rect):
    return pygame.image.tobytes(img.subsurface(rect), "RGB")


# ── Aðalvalmyndin hreyfist ──────────────────────────
def test_menu_moves_but_buttons_and_title_stay():
    game, menu = _menu_game()
    a = _frame(game, 60)
    b = _frame(game, 60)
    sky = pygame.Rect(0, 0, WINDOW[0], 300)
    assert _rect_bytes(a, sky) != _rect_bytes(b, sky)          # norðurljós og stjörnur
    low = pygame.Rect(0, 300, 460, 420)                        # snjór yfir fjöllunum
    assert _rect_bytes(a, low) != _rect_bytes(b, low)
    for btn in menu.buttons:
        assert btn.rect == pygame.Rect(layout.MAIN_MENU[_BTN_KEYS[menu.buttons.index(btn)]]
                                       ["rect"])
        assert _rect_bytes(a, btn.rect) == _rect_bytes(b, btn.rect)
    # Titillinn: pixlar í textalit eru á sama stað í báðum römmum.
    text = _rgb(UI["text"])
    tx, ty = layout.MAIN_MENU["title"]["pos"]
    core = [(x, y) for y in range(ty - 40, ty + 40, 2) for x in range(tx - 220, tx + 220, 2)
            if tuple(a.get_at((x, y)))[:3] == text]
    assert len(core) > 200
    # (kantpixlar með alpha 254 geta blandast púlsandi bjarmanum um 1 stig)
    assert all(max(abs(c - t) for c, t in zip(tuple(b.get_at(p))[:3], text)) <= 3
               for p in core)
    game.close()


_BTN_KEYS = ("btn_play", "btn_ach", "btn_stats", "btn_settings", "btn_quit")


def test_menu_is_repeatable():
    shots = []
    for _ in range(2):
        game, _menu = _menu_game()
        shots.append(pygame.image.tobytes(_frame(game, 137), "RGB"))
        game.close()
    assert shots[0] == shots[1]


def test_story_line_fades_in_and_out():
    from solhvorf.states.main_menu import STORY_LINE_MS, story_alpha
    assert story_alpha(0) == 0
    assert story_alpha(STORY_LINE_MS / 2) == 255
    assert story_alpha(STORY_LINE_MS - 1) < 10


# ── Hnapparnir koma inn ─────────────────────────────
def test_buttons_slide_in_and_end_on_layout():
    from solhvorf.states.main_menu import intro_offset
    game, menu = _menu_game()
    first = _frame(game, 8)
    last_rect = pygame.Rect(layout.MAIN_MENU["btn_quit"]["rect"])
    _steps(game, 60)
    final = game.screen.copy()
    assert _rect_bytes(first, last_rect) != _rect_bytes(final, last_rect)
    for i, key in enumerate(_BTN_KEYS):
        assert menu.buttons[i].rect == pygame.Rect(layout.MAIN_MENU[key]["rect"])
        assert intro_offset(i, 10_000) == (0, 0)
    assert intro_offset(EXPECTED["menu_buttons"] - 1, 0) is None
    game.close()


def test_enter_works_on_first_frame():
    from solhvorf.states.hub import HubState
    game, menu = _menu_game()
    assert menu.buttons[0].focused
    _tap(game, KEYS["confirm"][0])
    assert isinstance(game.stack.top, HubState)
    game.close()


def test_draw_mountains_unchanged_and_victory_draws():
    from solhvorf.states.main_menu import MOUNTAIN, MOUNTAIN_COLOR, draw_mountains
    surf = pygame.Surface(WINDOW)
    surf.fill((1, 2, 3))
    draw_mountains(surf)
    assert tuple(surf.get_at((5, 5)))[:3] == (1, 2, 3)
    assert tuple(surf.get_at((640, 700)))[:3] == _rgb(MOUNTAIN_COLOR)
    assert MOUNTAIN[0] == (0, 600)
    from solhvorf.game import Game
    from solhvorf.states.victory import VictoryState
    game = Game(headless=True, audio=False)
    game.stack.switch(VictoryState(game))
    _steps(game, 5)
    game.close()


# ── Spjöld og hnappar ───────────────────────────────
def test_draw_panel_comes_from_cache(monkeypatch):
    from solhvorf.ui import widgets
    surf = pygame.Surface(WINDOW)
    for focused in (False, True):
        widgets.draw_panel(surf, (100, 100, 321, 77), focused)
    a = widgets.panel_surface((321, 77), "normal")
    b = widgets.panel_surface((321, 77), "focus")
    real = pygame.Surface

    def boom(*args, **kwargs):
        raise AssertionError("ný Surface í draw_panel")

    monkeypatch.setattr(pygame, "Surface", boom)
    for focused in (False, True):
        widgets.draw_panel(surf, (300, 300, 321, 77), focused)
    monkeypatch.setattr(pygame, "Surface", real)
    assert widgets.panel_surface((321, 77), "normal") is a
    assert widgets.panel_surface((321, 77), "focus") is b


def test_panel_focus_edge_and_fill():
    from solhvorf.ui.widgets import draw_panel
    rect = pygame.Rect(200, 150, 400, 120)
    for focused, fill, edge in ((False, UI["panel"], UI["line"]),
                                (True, UI["panel_hi"], UI["focus"])):
        surf = pygame.Surface(WINDOW)
        surf.fill((1, 2, 3))
        draw_panel(surf, rect, focused)
        assert tuple(surf.get_at(rect.center))[:3] == _rgb(fill)
        for p in ((rect.x, rect.centery), (rect.right - 1, rect.y + 5),
                  (rect.right - 1, rect.top), (rect.centerx, rect.bottom - 1)):
            assert tuple(surf.get_at(p))[:3] == _rgb(edge)
        outside = tuple(surf.get_at((rect.x - 2, rect.centery)))[:3]
        if focused:
            assert outside != (1, 2, 3)          # bjarmi út á við
        else:
            assert outside == (1, 2, 3)          # ekkert utan rammans


def test_disabled_button_is_dimmer():
    from solhvorf.game import Game
    from solhvorf.ui.widgets import Button
    game = Game(headless=True, audio=False)
    rect = pygame.Rect(100, 100, 320, 52)

    def luma(enabled):
        surf = pygame.Surface(WINDOW)
        surf.fill(pygame.Color(COLORS["bg"]))
        Button(rect, "Hætta", enabled=enabled).draw(surf, game.assets)
        raw = pygame.image.tobytes(surf.subsurface(rect), "RGB")
        return sum(raw)

    assert luma(False) < luma(True)
    game.close()


def test_focused_button_has_arrows_beside_text():
    from solhvorf.game import Game
    from solhvorf.ui.widgets import Button
    game = Game(headless=True, audio=False)
    rect = pygame.Rect(100, 100, 320, 52)
    b = Button(rect, "Byrja")
    surf = pygame.Surface(WINDOW)
    b.draw(surf, game.assets)
    plain = surf.copy()
    b.focused = True
    b.draw(surf, game.assets)
    focus = _rgb(UI["focus"])
    inner = rect.inflate(-40, -20)
    hits = [x for y in range(inner.top, inner.bottom) for x in range(inner.left, inner.right)
            if tuple(surf.get_at((x, y)))[:3] == focus]
    assert hits and min(hits) < rect.centerx - 20 and max(hits) > rect.centerx + 20
    assert not any(tuple(plain.get_at((x, rect.centery)))[:3] == focus
                   for x in range(inner.left, inner.right))
    game.close()


# ── Afköst ──────────────────────────────────────────
def test_main_menu_draw_under_2_5_ms():
    game, menu = _menu_game()
    _steps(game, 30)                          # upphitun: lög í cache
    surf = game.screen
    best = float("inf")
    for _ in range(3):
        t0 = time.perf_counter()
        for _ in range(200):
            menu.update(FIXED_DT)
            menu.draw(surf, 0.5)
        best = min(best, (time.perf_counter() - t0) / 200 * 1000)
    assert best < 2.5, f"{best:.2f} ms"
    game.close()


# ── Hleðsluskjár ────────────────────────────────────
def test_boot_bar_pixels_unchanged():
    from solhvorf.game import Game
    from solhvorf.states.boot import BootState
    game = Game(headless=True, audio=False)
    boot = BootState(game)
    game.stack.switch(boot, on_done=lambda: None)
    surf = pygame.Surface(WINDOW)
    boot.draw(surf, 0.0)
    x, y, w, h = layout.BOOT["bar"]["rect"]
    assert (x, y, w, h) == (400, 400, 480, 12)
    panel, line, fill = (pygame.Color(UI["panel"]), pygame.Color(UI["line"]),
                         pygame.Color(COLORS["focus"]))
    assert surf.get_at((x, y)) == line and surf.get_at((x + w - 1, y + h - 1)) == line
    assert surf.get_at((x + w, y + h // 2)) != line
    assert surf.get_at((x + w // 2, y + h)) != line
    assert surf.get_at((x + 10, y + h // 2)) == panel
    for _ in range(len(boot.items) // 2):
        game.step_frame(FIXED_DT, [])
    boot.draw(surf, 0.0)
    assert surf.get_at((x + 10, y + h // 2)) == fill
    assert surf.get_at((x + int(w * 0.9), y + h // 2)) == panel
    game.close()


@pytest.mark.parametrize("name", ["menu_anim_strip", "menu_intro_strip", "ui_kit"])
def test_p04_scenes_registered(name):
    from solhvorf import scenes
    scenes.discover()
    assert name in scenes.SCENES
