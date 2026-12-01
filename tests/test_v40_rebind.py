"""V40 · Stýripinni og endurkortlagning takka, skref 1 (PLAN-V3.md, V40).

Inntakslag v2 (`InputManager`: ein bindingatafla, `rebind`, `reset_bindings`,
`bindings`, `load_bindings`, `typed_keys`), vistun undir `controls`, takkamerki (`ui/keylabels.py`, `PixelFont.render`) og
flipinn „Stýring“ í Stillingum.
"""

import json

import pygame
import pytest

from solhvorf import content, strings
from solhvorf.config import FIXED_DT, KEYS

MS = FIXED_DT * 1000.0


# ── Hjálparföll ───────────────────────────────────
def _key(etype, name):
    return pygame.event.Event(etype, key=pygame.key.key_code(name), mod=0, unicode="",
                              scancode=0)


def _mouse(etype, button, pos=(10, 10)):
    return pygame.event.Event(etype, pos=pos, button=button)


def _step(game, events=()):
    game.step_frame(FIXED_DT, list(events))


def _steps(game, n):
    for _ in range(n):
        _step(game)


def _tap(game, name):
    _step(game, [_key(pygame.KEYDOWN, name)])
    _step(game, [_key(pygame.KEYUP, name)])


def _press(im, name):
    im.begin_frame()
    im.process_event(_key(pygame.KEYDOWN, name))


def _release(im, name):
    im.begin_frame()
    im.process_event(_key(pygame.KEYUP, name))


@pytest.fixture(autouse=True)
def _restore_labels():
    """Takkamerkin lesa síðasta InputManager: hreinsað eftir hvert próf, svo endurbinding
    hér berist ekki í önnur próf."""
    from solhvorf.core.input import InputManager
    from solhvorf.ui import keylabels
    yield
    InputManager()
    keylabels.clear_cache()


@pytest.fixture
def game():
    from solhvorf.game import Game
    g = Game(headless=True, audio=False)
    yield g
    g.close()


def _menu(game):
    from solhvorf.states.main_menu import MainMenuState
    game.stack.switch(MainMenuState(game))
    _steps(game, 2)
    return game


def _controls_tab(game):
    from solhvorf.states.settings import CONTROLS_TAB, SettingsState
    _menu(game)
    state = SettingsState(game)
    game.stack.push(state)
    _steps(game, 2)
    for _ in range(4):
        _tap(game, "e")
    assert state.tab == CONTROLS_TAB
    return state


def _walk_strings():
    """Allir strengir í strings (líka í töflum og listum)."""
    def walk(v):
        if isinstance(v, str):
            yield v
        elif isinstance(v, dict):
            for x in v.values():
                yield from walk(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                yield from walk(x)
    content.ensure_loaded()
    for name in dir(strings):
        if not name.startswith("_"):
            yield from walk(getattr(strings, name))


# ── Inntakslagið ──────────────────────────────────
def test_defaults_and_confirm():
    from solhvorf.core.input import REBINDABLE, InputManager
    im = InputManager()
    assert KEYS["confirm"] == ["return", "space"]
    b = im.bindings()
    assert tuple(b) == REBINDABLE and len(REBINDABLE) == 11
    assert b["move_up"] == ["w", "up"] and b["primary"] == ["mouse1"]
    assert b["secondary"] == ["mouse3"] and b["dash"] == ["space"] and b["pause"] == ["escape"]
    assert im.changed_bindings() == {}
    _press(im, "space")
    assert im.pressed("dash") and im.pressed("confirm")
    _release(im, "space")
    _press(im, "return")
    assert im.pressed("confirm") and not im.pressed("dash")


def test_rebind_moves_action():
    from solhvorf.core.input import InputManager
    im = InputManager()
    v = im.version
    assert im.rebind("interact", "f")
    assert im.version > v
    assert im.bindings()["interact"] == ["f"]
    assert im.changed_bindings() == {"interact": ["f"]}
    _press(im, "f")
    assert im.pressed("interact") and im.held("interact") and im.buffered("interact")
    _release(im, "f")
    _press(im, "e")
    assert not im.pressed("interact")
    assert im.pressed("tab_next")                   # ófæranleg aðgerð heldur sínu
    # Annað sæti: tveir lyklar
    assert im.rebind("interact", "g", slot=1)
    assert im.bindings()["interact"] == ["f", "g"]
    _press(im, "g")
    assert im.pressed("interact")
    # Ófæranlegar aðgerðir og fráteknir lyklar
    assert not im.rebind("confirm", "f")
    assert not im.rebind("interact", "f11") and not im.rebind("interact", "m")
    assert not im.rebind("interact", "f3") and not im.rebind("interact", "ekki_lykill")
    assert not im.rebind("interact", "f", slot=2)
    im.reset_bindings()
    assert im.bindings() == im.default_bindings() and im.changed_bindings() == {}


def test_rebind_swaps_on_collision():
    from solhvorf.core.input import InputManager
    im = InputManager()
    assert im.rebind("interact", "q")                # Q er Blossi
    assert im.bindings()["interact"] == ["q"] and im.bindings()["flare"] == ["e"]
    _press(im, "q")
    assert im.pressed("interact") and not im.pressed("flare")
    _release(im, "q")
    _press(im, "e")
    assert im.pressed("flare")
    # Sama aðgerð: sætin víxlast
    assert im.rebind("move_up", "up", slot=0)
    assert im.bindings()["move_up"] == ["up", "w"]
    # Dash á W: Upp fær Bil í sama sæti
    assert im.rebind("dash", "w")
    assert im.bindings()["dash"] == ["w"] and im.bindings()["move_up"] == ["up", "space"]
    # Tómt sæti sem tæki eina lykil annarrar aðgerðar: hætt við
    im.reset_bindings()
    assert not im.rebind("flare", "space", slot=1)
    assert im.bindings()["dash"] == ["space"] and im.bindings()["flare"] == ["q"]
    # Tómt sæti, hin aðgerðin á annan lykil eftir: lykillinn færist
    assert im.rebind("flare", "up", slot=1)
    assert im.bindings()["flare"] == ["q", "up"] and im.bindings()["move_up"] == ["w"]


def test_mouse_button_bindable():
    from solhvorf.core.input import InputManager
    im = InputManager()
    assert im.rebind("dash", "mouse4")
    im.begin_frame()
    im.process_event(_mouse(pygame.MOUSEBUTTONDOWN, 6))
    assert im.pressed("dash") and not im.pressed("confirm")
    assert im.typed_keys() == [] and im.typed_keys(mouse=True) == ["mouse4"]
    im.begin_frame()
    im.process_event(_mouse(pygame.MOUSEBUTTONUP, 6))
    assert im.released("dash")
    # Hjólið (4/5 í pygame 2) er ekki takki
    im.begin_frame()
    im.process_event(_mouse(pygame.MOUSEBUTTONDOWN, 4))
    assert im.typed_keys(mouse=True) == []
    # Árás á lykil og vinstri smellur á Blossa
    assert im.rebind("primary", "j") and im.rebind("flare", "mouse1")
    assert im.bindings()["primary"] == ["j"] and im.bindings()["flare"] == ["mouse1"]
    im.begin_frame()
    im.process_event(_mouse(pygame.MOUSEBUTTONDOWN, 1))
    assert im.pressed("flare") and not im.pressed("primary")
    from solhvorf.ui import keylabels
    assert keylabels.label("dash") == "M4" and keylabels.label("flare") == "LMB"
    assert keylabels.label("flare", long=True) == "Vinstri smellur"
    # typed_keys: lyklar rammans í röð
    im.begin_frame()
    im.process_event(_key(pygame.KEYDOWN, "x"))
    im.process_event(_key(pygame.KEYDOWN, "space"))
    assert im.typed_keys() == ["x", "space"]
    im.begin_frame()
    assert im.typed_keys() == []


def test_bindings_saved_and_loaded(game, tmp_path):
    from solhvorf.core.input import InputManager
    from solhvorf.meta.save import SaveManager, default_save
    assert default_save()["controls"] == {"keys": {}, "pad": {}, "vibration": 1.0,
                                          "aim_assist": True, "deadzone": 0.25}
    state = _controls_tab(game)
    from solhvorf.states.settings import controls_actions
    while state.ctrl_focus != controls_actions().index("interact"):
        _tap(game, "s")
    _tap(game, "return")
    assert state.capture == ("interact", 0)
    _tap(game, "f")
    assert state.capture is None
    assert game.input.bindings()["interact"] == ["f"]
    assert game.save_data["controls"]["keys"] == {"interact": ["f"]}
    # Í gegnum skrá og aftur inn í nýjan InputManager
    data = default_save()
    data["controls"] = json.loads(json.dumps(game.save_data["controls"]))
    path = tmp_path / "save.json"
    SaveManager(str(path)).save(data)
    loaded = SaveManager(str(path)).load()
    assert loaded["controls"]["keys"] == {"interact": ["f"]}
    im = InputManager()
    assert im.load_bindings(loaded["controls"])
    assert im.bindings()["interact"] == ["f"] and im.bindings()["flare"] == ["q"]
    # „Sjálfgefnir takkar“
    n = state.ctrl_rows()
    while state.ctrl_focus != n - 1:
        _tap(game, "s")
    _tap(game, "return")
    assert game.input.changed_bindings() == {} and game.save_data["controls"]["keys"] == {}


@pytest.mark.parametrize("controls", [
    {"keys": 5},
    None,
    5,
    "keys",
    {"keys": {"nope": ["f"]}},
    {"keys": {"dash": ["a", "b", "c"]}},
    {"keys": {"dash": "f"}},
    {"keys": {"dash": []}},
    {"keys": {"dash": ["ekki_lykill"]}},
    {"keys": {"dash": [5]}},
    {"keys": {"dash": ["f11"]}},
    {"keys": {"dash": ["f", "f"]}},
    {"keys": {"dash": ["q"]}},                      # Q er líka Blossi: allt sjálfgefið
])
def test_corrupt_controls_fall_back(controls):
    from solhvorf.core.input import InputManager
    im = InputManager()
    im.rebind("interact", "f")
    assert im.load_bindings(controls) is False
    assert im.bindings() == im.default_bindings()


def test_corrupt_controls_partial_and_save_clamp(tmp_path):
    from solhvorf.core.input import InputManager
    from solhvorf.meta.save import SaveManager, default_save
    im = InputManager()
    # Óþekkt aðgerð og of margir lyklar hunsaðir; gilda aðgerðin stendur
    assert im.load_bindings({"keys": {"nope": ["x"], "flare": ["a", "b", "c"],
                                      "interact": ["f"]}})
    assert im.bindings()["interact"] == ["f"] and im.bindings()["flare"] == ["q"]
    # Skemmd vistun á skrá: hleðst og fær sjálfgildið
    for bad in (5, "x", [1], {"keys": 5, "vibration": "mikið", "aim_assist": 1,
                              "deadzone": 9}):
        data = default_save()
        data["controls"] = bad
        path = tmp_path / "save.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        loaded = SaveManager(str(path)).load()["controls"]
        assert loaded["keys"] == {} and loaded["pad"] == {}
        assert loaded["vibration"] == 1.0 and loaded["aim_assist"] is True
        assert loaded["deadzone"] in (0.25, 0.40)
        assert InputManager().load_bindings(loaded) is False


# ── Takkamerki ────────────────────────────────────
def test_render_identical_with_defaults():
    from solhvorf.core.input import InputManager
    from solhvorf.ui import keylabels
    from solhvorf.ui.pixelfont import PixelFont
    InputManager()
    keylabels.clear_cache()
    marked = [s for s in _walk_strings()
              if any(t in s for t, _ in keylabels.TOKENS)
              or any(s.startswith(p) for p, _ in keylabels.PREFIXES)]
    assert len(marked) > 0
    for s in marked:
        assert keylabels.render(s) == s, s
    font = PixelFont("smatt", 2)
    for s in marked:
        assert font.size(s) == (2 * font.text_width_px(s), 2 * font.cell)
    for key in ("slot_lmb", "slot_rmb", "slot_flare", "slot_dash"):
        action = {"slot_lmb": "primary", "slot_rmb": "secondary", "slot_flare": "flare",
                  "slot_dash": "dash"}[key]
        assert keylabels.label(action, upper=True) == strings.HUD[key]
    assert keylabels.label("confirm") == "Enter" and keylabels.label("pause") == "Esc"


def test_render_follows_rebinding():
    from solhvorf.core.input import InputManager
    from solhvorf.ui import keylabels
    from solhvorf.ui.pixelfont import PixelFont
    im = InputManager()
    font = PixelFont("stort", 2)
    before = font.render("[E] Taka lýsi")
    im.rebind("interact", "f")
    assert keylabels.render("[E] Taka lýsi") == "[F] Taka lýsi"
    assert keylabels.render(strings.PROMPTS["barrel"]) == "[F] Taka lýsi"
    assert keylabels.render("E: taka lýsi") == "F: taka lýsi"
    after = font.render("[E] Taka lýsi")
    assert after is font.render("[F] Taka lýsi")      # cache-lykill: textinn eftir skiptingu
    assert after is not before
    im.rebind("dash", "left shift")
    assert keylabels.render("Bil: Dash") == "Shift: Dash"
    assert keylabels.label("dash", upper=True) == "SHIFT"
    for action, name in (("move_up", "up"), ("move_down", "down"), ("move_left", "left"),
                         ("move_right", "right")):
        im.rebind(action, name)
    assert keylabels.render("WASD: hreyfa") == "Örvar: hreyfa"
    assert keylabels.render("[W/S] velja · [A/D] breyta") == "[Upp/Niður] velja · [Vinstri/Hægri] breyta"
    im.rebind("pause", "p")
    assert keylabels.render("[Esc] loka") == "[P] loka"
    im.reset_bindings()
    assert keylabels.render("[E] Taka lýsi") == "[E] Taka lýsi"
    assert font.render("[E] Taka lýsi").get_size() == before.get_size()


def test_hud_slot_label_follows_binding(game):
    from solhvorf.config import WORLD
    from solhvorf.states.run import RunState
    from solhvorf.ui import keylabels
    from solhvorf.ui.layout import HUD, SLOT_LABEL_GAP
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    _steps(game, 3)
    x, y, w, h = HUD["slot_dash"]["rect"]
    area = pygame.Rect(x - 20, y + h, w + 40, 2 * SLOT_LABEL_GAP)

    def label_px():
        return pygame.image.tobytes(game.screen.subsurface(area), "RGB")
    default = label_px()
    game.input.rebind("dash", "left shift")
    _steps(game, 1)
    assert keylabels.label("dash", upper=True) == "SHIFT"
    assert label_px() != default
    game.input.reset_bindings()
    _steps(game, 1)
    assert keylabels.label("dash", upper=True) == "BIL"
    assert label_px() == default


# ── Flipinn „Stýring“ ─────────────────────────────
def test_controls_tab_rows_and_scroll(game):
    from solhvorf.states.settings import TAB_IDS, controls_actions
    state = _controls_tab(game)
    assert TAB_IDS[-1] == "styring" and len(TAB_IDS) == 5
    assert strings.SETTINGS["tab_styring"] == "Stýring"
    assert len(controls_actions()) == 11 and state.ctrl_rows() == 12
    assert state.ctrl_max_scroll() == 3
    _steps(game, 1)
    for _ in range(11):
        _tap(game, "s")
    assert state.ctrl_focus == 11 and state.ctrl_scroll == 3
    _tap(game, "s")
    assert state.ctrl_focus == 0 and state.ctrl_scroll == 0
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=-1,
                                                  flipped=False)])
    assert state.ctrl_scroll == 1
    # Smellur á reit: tekur takka; músartakki bindur
    from solhvorf.states.settings import control_cell_rect
    assert state.ctrl_row_rect(0) is None           # skrunað: fyrsta línan sést ekki
    r = state.ctrl_row_rect(2)
    pos = control_cell_rect(r, 1).center
    _step(game, [pygame.event.Event(pygame.MOUSEMOTION, pos=pos, rel=(0, 0),
                                    buttons=(0, 0, 0))])
    _step(game, [_mouse(pygame.MOUSEBUTTONDOWN, 1, pos)])
    _step(game, [_mouse(pygame.MOUSEBUTTONUP, 1, pos)])
    action = controls_actions()[2]
    assert state.capture == (action, 1)
    _step(game, [_mouse(pygame.MOUSEBUTTONDOWN, 7, pos)])
    assert state.capture is None
    assert game.input.bindings()[action][1] == "mouse5"


def test_capture_esc_cancels(game):
    from solhvorf.states.settings import SettingsState
    state = _controls_tab(game)
    before = game.input.bindings()
    _tap(game, "return")
    assert state.capture == ("move_up", 0)
    _step(game, [_key(pygame.KEYDOWN, "escape")])
    assert state.capture is None
    assert game.stack.top is state and isinstance(state, SettingsState)
    _step(game, [_key(pygame.KEYUP, "escape")])
    assert game.input.bindings() == before
    # Frátekinn lykill (F11) bindur ekki; takan heldur áfram
    _tap(game, "return")
    _tap(game, "m")
    assert state.capture == ("move_up", 0) and game.input.bindings() == before
    _tap(game, "i")
    assert state.capture is None and game.input.bindings()["move_up"] == ["i", "up"]
    # Esc lokar Stillingum þegar ekkert er tekið
    _tap(game, "escape")
    assert game.stack.top is not state


def test_controls_tab_draws(game):
    state = _controls_tab(game)
    _tap(game, "return")
    _steps(game, 1)
    assert state.capture is not None
    # Teiknað án villu, ekkert utan listarammans nema skrunstikan
    game.screen.fill((0, 0, 0))
    state.draw(game.screen, 0.0)


# ── Staðfesting (Bil og Enter) ────────────────────
def _end_screen(game, which):
    from solhvorf.states.game_over import GameOverState
    from solhvorf.states.victory import VictoryState
    summary = {"result": "death", "seed": 1, "time_s": 100.0, "kills": 3,
               "damage_dealt": 10, "biome_index": 1, "biome": "hraun", "runes": [],
               "silver": 5, "killed_by": "draugur", "weapon": "atgeir", "rooms_cleared": 2}
    if which == "victory":
        summary.update(result="victory", killed_by=None, biome_index=3, biome="hellir")
        state = VictoryState(game)
    else:
        state = GameOverState(game)
    game.stack.switch(state, summary=summary)
    _steps(game, round(1500 / MS) + 2)
    assert state.anim_ms >= 1500
    return state


@pytest.mark.parametrize("which", ["game_over", "victory"])
@pytest.mark.parametrize("key", ["space", "return"])
def test_space_and_enter_confirm_with_defaults(game, which, key):
    from solhvorf.states.hub import HubState
    _end_screen(game, which)
    _tap(game, key)
    assert isinstance(game.stack.top, HubState)


def test_space_and_enter_confirm_menus(game):
    from solhvorf.states.hub import HubState
    for key in ("space", "return"):
        _menu(game)
        _step(game, [_key(pygame.KEYDOWN, key)])
        assert isinstance(game.stack.top, HubState), key
        _step(game, [_key(pygame.KEYUP, key)])


def test_enter_confirms_when_dash_rebound(game):
    from solhvorf.states.hub import HubState
    assert game.input.rebind("dash", "left shift")
    assert game.input.bindings()["dash"] == ["left shift"]
    state = _end_screen(game, "game_over")
    _tap(game, "left shift")
    assert game.stack.top is state                 # Dash-lykillinn staðfestir ekki
    _tap(game, "return")
    assert isinstance(game.stack.top, HubState)
