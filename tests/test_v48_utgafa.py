"""test_v48_utgafa.py (v3 · V48): útgáfunúmer, „Um leikinn“ og takkatafla README-skránna.

- Útgáfan er 3.0.0 (`solhvorf.__version__ == config.VERSION`).
- F1 eða smellur á útgáfutextann opnar `AboutState` yfir aðalvalmyndinni; Esc lokar og
  hnapparnir fimm standa í sömu röð. Myndir yfirlagsins losna þegar það lokast.
- Línur „Um leikinn“: útgáfa, þjóðtrúin, „SÓLHVÖRF · 2026“, skráning spilunar, möppurnar
  (aðeins lesnar úr `paths`), útgáfur Python / pygame / SDL, THIRD-PARTY-NOTICES.txt; engin
  höfundarlína þegar nafnið er tómt.
- Engin ný Surface í 60 römmum eftir fyrsta.
- Takkataflan í `README.md` og `README.is.md` er nákvæmlega úttak `tools/readme_keys.py`
  (bíður þess að aðallotan líma úttakið milli `<!-- keys -->` og `<!-- /keys -->`).
"""

import importlib.util
import os
import platform
import re
from pathlib import Path

import pygame
import pytest

from solhvorf.config import FIXED_DT, WINDOW
from solhvorf.ui import layout

ROOT = Path(__file__).resolve().parents[1]
BTN_KEYS = ("btn_play", "btn_ach", "btn_stats", "btn_settings", "btn_quit")


def _key_event(etype, name):
    return pygame.event.Event(etype, key=pygame.key.key_code(name), mod=0, unicode="",
                              scancode=0)


def _tap(game, name):
    game.step_frame(FIXED_DT, [_key_event(pygame.KEYDOWN, name)])
    game.step_frame(FIXED_DT, [_key_event(pygame.KEYUP, name)])


def _click(game, pos, button=1):
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos,
                                                  button=button)])
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos,
                                                  button=button)])


def _steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


@pytest.fixture
def menu_game():
    from solhvorf.game import Game
    from solhvorf.states.main_menu import MainMenuState
    game = Game(headless=True, audio=False)
    menu = MainMenuState(game)
    game.stack.switch(menu)
    _steps(game, 30)
    yield game, menu
    game.close()


def _assert_menu_intact(game, menu):
    from solhvorf import strings
    assert game.stack.top is menu
    assert len(menu.buttons) == 5
    M = strings.MENU
    assert [b.label for b in menu.buttons] == [M["play"], M["achievements"], M["stats"],
                                               M["settings"], M["quit"]]
    for b, key in zip(menu.buttons, BTN_KEYS):
        assert b.rect == pygame.Rect(layout.MAIN_MENU[key]["rect"])


# ── Útgáfa ───────────────────────────────────────
def test_version_is_3_0_0():
    import solhvorf
    from solhvorf import _version, config
    assert solhvorf.__version__ == "3.0.0" == config.VERSION == _version.__version__


def test_menu_version_text():
    from solhvorf import content, strings
    from solhvorf.states.main_menu import MainMenuState
    content.ensure_loaded()
    assert MainMenuState(None).version_text() == "v3.0.0 · [F1] Um leikinn"
    assert strings.ABOUT["menu_hint"] == "[F1] Um leikinn"


# ── Opnast og lokast ─────────────────────────────
def test_f1_opens_about_and_esc_closes(menu_game):
    from solhvorf.config import KEYS
    from solhvorf.core.input import REBINDABLE
    from solhvorf.states.about import AboutState
    game, menu = menu_game
    assert KEYS["about"] == ["f1"] and "about" not in REBINDABLE
    _tap(game, "f1")
    about = game.stack.top
    assert isinstance(about, AboutState) and about.is_overlay
    assert about._chrome is not None
    assert game.stack.states[-2] is menu
    _steps(game, 5)
    _tap(game, "escape")
    _assert_menu_intact(game, menu)
    assert about._chrome is None                      # myndirnar losna við lokun
    # aftur, og nú lokað með hægri smelli
    _tap(game, "f1")
    assert isinstance(game.stack.top, AboutState)
    _click(game, (640, 360), button=3)
    _assert_menu_intact(game, menu)


def test_click_version_text_opens_about(menu_game):
    from solhvorf.states.about import AboutState
    game, menu = menu_game
    rect = menu.version_rect()
    assert rect.collidepoint(layout.MAIN_MENU["version"]["pos"][0] + 4,
                             layout.MAIN_MENU["version"]["pos"][1])
    _click(game, rect.center)
    assert isinstance(game.stack.top, AboutState)
    _tap(game, "escape")
    _assert_menu_intact(game, menu)
    # smellur annars staðar (utan hnappa og texta) opnar ekkert
    _click(game, (640, 700))
    assert game.stack.top is menu


# ── Línurnar ─────────────────────────────────────
def test_about_lines(menu_game):
    from solhvorf.core import paths, pgcompat, replay
    from solhvorf.states import about as about_mod
    game, menu = menu_game
    _tap(game, "f1")
    state = game.stack.top
    lines = dict(about_mod.about_lines())
    texts = list(lines.values())
    sdl = ".".join(str(n) for n in pygame.get_sdl_version())
    assert "Útgáfa 3.0.0" in texts
    assert "Byggt á íslenskri þjóðtrú" in texts
    assert "SÓLHVÖRF · 2026" in texts
    assert ("Spilun er skráð á þessari vél og aldrei send. Slökkt í Stillingum: "
            "„Skrá spilun“.") in texts
    assert lines["tech"] == (f"Python {platform.python_version()} · {pgcompat.DIST_NAME} "
                             f"{pygame.version.ver} · SDL {sdl}")
    assert lines["save"] == f"Vistun: {paths.user_dir()}"
    assert lines["logs"] == f"Villuskýrslur og spilunarskrá: {paths.log_dir()}"
    assert lines["replays"] == f"Endurspilanir: {replay.replay_dir()}"
    assert replay.replay_dir() == os.path.join(paths.user_dir(), "replays")
    assert lines["licenses"] == "Leyfi þriðju aðila: THIRD-PARTY-NOTICES.txt"
    assert "author" not in lines and not any(t.startswith("Höfundur") for t in texts)
    # röðin er röð pakkalýsingarinnar
    order = [k for k, _ in about_mod.about_lines()]
    assert order == ["subtitle", "version", "made_year", "folklore", "tech", "made",
                     "licenses", "save", "logs", "replays", "record"]
    # það sem teiknað var: sömu línur (slóðir mega vera styttar frá vinstri)
    shown = dict(state.shown)
    assert list(shown) == order
    for key in ("save", "logs", "replays"):
        full = lines[key]
        if shown[key] != full:
            prefix = full.split(": ", 1)[0] + ": …"
            assert shown[key].startswith(prefix) and full.endswith(shown[key][len(prefix):])
    assert state.bottom <= pygame.Rect(about_mod.PANEL).bottom


def test_author_line_only_with_name(monkeypatch):
    from solhvorf import content, strings
    from solhvorf.states import about as about_mod
    content.ensure_loaded()
    assert strings.ABOUT["author_name"] == ""
    monkeypatch.setitem(strings.ABOUT, "author_name", "Prófnafn")
    keys = [k for k, _ in about_mod.about_lines()]
    assert keys[2] == "author"
    assert dict(about_mod.about_lines())["author"] == "Höfundur: Prófnafn"


def test_title_is_config_title():
    from solhvorf import config, content, strings
    content.ensure_loaded()
    assert strings.ABOUT["title"] == config.TITLE


def test_fit_left_truncates_from_left(menu_game):
    from solhvorf.states.about import fit_left
    game, _menu = menu_game
    font = game.assets.font(18)
    path = "C:\\" + "\\".join(["mappa"] * 40) + "\\endir"
    out = fit_left(font, "Vistun: ", path, 400)
    assert out.startswith("Vistun: …") and out.endswith("\\endir")
    assert font.size(out)[0] <= 400
    assert fit_left(font, "Vistun: ", "C:\\a", 400) == "Vistun: C:\\a"


def test_about_no_new_surfaces_steady(menu_game, monkeypatch):
    game, _menu = menu_game
    _tap(game, "f1")
    _steps(game, 1)                                   # fyrsti ramminn
    count = [0]
    Real = pygame.Surface

    class Counted(Real):
        def __init__(self, *a, **k):
            count[0] += 1
            super().__init__(*a, **k)

        def copy(self):
            count[0] += 1
            return super().copy()

    monkeypatch.setattr(pygame, "Surface", Counted)
    _steps(game, 60)
    monkeypatch.undo()
    assert count[0] == 0


def test_main_menu_fill_clipped():
    """X27: fill með rect sem nær út fyrir flötinn fyllir aðeins það sem er innan hans."""
    from solhvorf.states.main_menu import _fill_clipped
    surf = pygame.Surface((10, 10))
    surf.fill((0, 0, 0))
    _fill_clipped(surf, surf.get_rect(), (255, 0, 0), (-2, -2, 4, 4))
    assert surf.get_at((1, 1))[:3] == (255, 0, 0)
    assert surf.get_at((2, 2))[:3] == (0, 0, 0) and surf.get_at((2, 0))[:3] == (0, 0, 0)
    _fill_clipped(surf, surf.get_rect(), (0, 255, 0), (-5, 3, 2, 2))     # alveg utan
    assert all(surf.get_at((x, 3))[:3] != (0, 255, 0) for x in range(10))


# ── Takkataflan ──────────────────────────────────
def _tool():
    spec = importlib.util.spec_from_file_location("readme_keys",
                                                  ROOT / "tools" / "readme_keys.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_readme_keys_every_action_named():
    from solhvorf import content
    from solhvorf.config import KEYS
    content.ensure_loaded()
    tool = _tool()
    acts = tool.actions()
    for action in KEYS:
        assert action in acts
        for lang in tool.LANGS:
            assert tool.action_name(action, lang), (action, lang)
    for lang in tool.LANGS:
        rows = tool.table(lang).splitlines()
        assert len(rows) == 2 + len(acts)
        assert "F1" in tool.table(lang)


KEYS_BLOCK = re.compile(r"<!-- keys -->\n(.*?)<!-- /keys -->", re.S)


def test_readme_keys_match_config():
    tool = _tool()
    for name, lang in (("README.md", "en"), ("README.is.md", "is")):
        text = (ROOT / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        m = KEYS_BLOCK.search(text)
        assert m is not None, f"{name}: vantar <!-- keys --> … <!-- /keys -->"
        assert m.group(1).strip() == tool.table(lang).strip(), name
