"""test_v21_hub_features.py (v3 · V21): HubFeature og reitirnir í baðstofunni."""

import math
import time

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import hub_features
from solhvorf.config import FIXED_DT, GARMENTS, HUB, TILE, WEAPONS
from solhvorf.hub_features import SLOTS, HubFeature

PANEL = "v21_test"
PROMPT = "amma"                         # ábending sem er til (strings.PROMPTS)


def _key(name):
    return pygame.key.key_code(name)


def _tap(game, name):
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYDOWN, key=_key(name), mod=0,
                                                  unicode="", scancode=0)])
    game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYUP, key=_key(name), mod=0,
                                                  unicode="", scancode=0)])


def _steps(game, n):
    for _ in range(n):
        game.step_frame(FIXED_DT, [])


class ProbeFeature(HubFeature):
    """Eining með hlut (í reitnum „kertin“) og spjaldi; telur köllin."""

    order = 10
    panel_id = PANEL

    def __init__(self, hub):
        super().__init__(hub)
        self.key = 0
        self.calls = {k: 0 for k in ("update", "draw_over", "draw_emissive", "draw_screen",
                                     "draw_panel", "overlay", "open", "close", "bake",
                                     "lights")}
        self.overlay_panels = []
        self._dot = None
        self.prop = None

    def props(self):
        from solhvorf.states.hub import HubProp
        self.prop = HubProp(Vector2(SLOTS["kertin"]["pos"]), PROMPT,
                            on_use=lambda _p: self.hub.open_panel(PANEL))
        return [self.prop]

    def room_key(self):
        return self.key

    def bake_room(self, surf, assets):
        self.calls["bake"] += 1
        x, y = self.hub.room.xy(150, 150)
        surf.fill((255, 0, 255) if self.key else (0, 255, 0), (x, y, 3, 3))

    def add_lights(self, lightmap):
        self.calls["lights"] += 1

    def update(self, dt):
        self.calls["update"] += 1

    def draw_over(self, surf, cam, alpha):
        self.calls["draw_over"] += 1

    def draw_emissive(self, surf, cam, alpha):
        self.calls["draw_emissive"] += 1
        if self._dot is None:
            self._dot = pygame.Surface((2, 2))
            self._dot.fill((90, 60, 20))
        surf.blit(self._dot, (10 - cam[0], 40 - cam[1]), special_flags=pygame.BLEND_RGB_ADD)

    def draw_screen(self, surf):
        self.calls["draw_screen"] += 1

    def draw_panel(self, surf):
        self.calls["draw_panel"] += 1
        surf.fill((1, 2, 3), (600, 300, 80, 80))

    def draw_panel_overlay(self, panel_id, surf):
        self.calls["overlay"] += 1
        self.overlay_panels.append(panel_id)

    def on_panel_open(self):
        self.calls["open"] += 1

    def on_panel_close(self):
        self.calls["close"] += 1


class NullFeature(HubFeature):
    """Gerir ekkert: baðstofan á að vera bæti fyrir bæti eins og án eininga."""


def _hub(features, garments=None, weapons=None, selected=None):
    from solhvorf.game import Game
    from solhvorf.states.hub import HubState
    game = Game(headless=True, save_path=None, audio=False)
    meta = game.save_data["meta"]
    if garments:
        meta["garments"].update(garments)
    if weapons is not None:
        meta["weapons_unlocked"] = list(weapons)
    if selected is not None:
        meta["selected_weapon"] = selected
    game.stack.switch(HubState(game, features=features))
    return game, game.stack.top


def test_discover_finds_no_features_in_package():
    # X15 (samsetning b5, V26 C1): pakkinn á nú nákvæmlega Kertin (V26)
    found = hub_features.discover()
    assert [hub_features.feature_name(c) for c in found] == [
        "amma_talar", "gluggi", "kertin", "nesti", "rokkur", "sagnakver",
        "seed"]  # X28: V36; V38; V44; V43
    fake = type("M", (), {"FEATURE": ProbeFeature})
    other = type("M2", (), {"FEATURE": NullFeature})
    assert hub_features.discover([("b", other), ("a", fake), ("_x", fake)]) == [
        ProbeFeature, NullFeature]                      # (order, nafn): 10 á undan 100
    from solhvorf.states.hub import HubState
    assert [hub_features.feature_name(type(f)) for f in HubState(None).features] == [
        "amma_talar", "gluggi", "kertin", "nesti", "rokkur", "sagnakver",
        "seed"]  # X15 (b5): Kertin; X28: V36; V38; V44; V43


def test_feature_prop_panel_and_hooks():
    game, hub = _hub([ProbeFeature])
    f = hub.features[0]
    assert f.prop in hub.props and f.prop in hub.entities
    _steps(game, 3)
    assert f.calls["update"] >= 3 and f.calls["draw_over"] >= 3
    assert f.calls["draw_emissive"] >= 3 and f.calls["draw_screen"] >= 3
    assert f.calls["lights"] >= 3 and f.calls["bake"] == 1
    assert f.calls["draw_panel"] == 0
    # E við hlutinn opnar spjaldið
    hub.player.pos = Vector2(f.prop.pos) + Vector2(0, 6)
    hub.player.prev_pos = Vector2(hub.player.pos)
    _steps(game, 1)
    assert hub.nearest_prop() is f.prop
    _tap(game, "e")
    assert hub.panel == PANEL and f.calls["open"] == 1
    assert hub.prompt_text() is None
    drawn = f.calls["draw_panel"]
    _steps(game, 2)
    assert f.calls["draw_panel"] == drawn + 2
    assert tuple(game.screen.get_at((640, 340)))[:3] == (1, 2, 3)
    pos = Vector2(hub.player.pos)
    for _ in range(3):
        game.step_frame(FIXED_DT, [pygame.event.Event(pygame.KEYDOWN, key=_key("d"), mod=0,
                                                      unicode="", scancode=0)])
    assert hub.player.pos == pos                   # spjald opið: Sunna gengur ekki
    # Esc lokar
    _tap(game, "escape")
    assert hub.panel is None and f.calls["close"] == 1
    drawn = f.calls["draw_panel"]
    _steps(game, 2)
    assert f.calls["draw_panel"] == drawn
    # Ofan á spjöld Ömmu og vopnakistunnar
    assert hub.open_panel("amma") and hub.panel == "amma"
    _steps(game, 1)
    assert f.overlay_panels and set(f.overlay_panels) == {"amma"}
    hub.close_panel()
    assert hub.open_panel("weapons")
    _steps(game, 1)
    assert "weapons" in f.overlay_panels
    hub.close_panel()
    assert hub.open_panel("ekkert_spjald") is False and hub.panel is None
    game.close()


def test_room_key_change_rebakes():
    game, hub = _hub([ProbeFeature])
    f = hub.features[0]
    _steps(game, 2)
    before = pygame.image.tobytes(hub.room._image, "RGB")
    assert f.calls["bake"] == 1
    _steps(game, 5)
    assert f.calls["bake"] == 1                    # óbreyttur lykill: ekkert bakað
    f.key = 1
    _steps(game, 1)
    assert f.calls["bake"] == 2
    assert pygame.image.tobytes(hub.room._image, "RGB") != before
    game.close()


def test_inactive_feature_does_nothing():
    class Off(ProbeFeature):
        def active(self):
            return False

    game, hub = _hub([Off])
    f = hub.features[0]
    _steps(game, 3)
    assert f.prop is None and all(v == 0 for v in f.calls.values())
    assert hub.open_panel(PANEL) is False
    game.close()


ALL_GARMENTS = {g: len(cfg["costs"]) for g, cfg in GARMENTS.items()}


def _surfaces_made(game, n):
    made = []
    real = pygame.Surface

    class Counting(real):
        def __init__(self, *a, **k):
            made.append(1)
            super().__init__(*a, **k)

    pygame.Surface = Counting
    try:
        _steps(game, n)
    finally:
        pygame.Surface = real
    return len(made)


def test_no_new_surfaces_in_steady_state_and_draw_under_3_ms():
    game, hub = _hub([ProbeFeature], ALL_GARMENTS, list(WEAPONS), "sax")
    plain, plain_hub = _hub([], ALL_GARMENTS, list(WEAPONS), "sax")
    _steps(game, 400)
    _steps(plain, 400)
    assert _surfaces_made(game, 200) == _surfaces_made(plain, 200) == 0
    n = 120
    best = None
    for _ in range(3):
        t0 = time.perf_counter()
        for _ in range(n):
            hub.draw(game.screen, 1.0)
        ms = (time.perf_counter() - t0) * 1000.0 / n
        best = ms if best is None else min(best, ms)
    assert best < 3.0, best
    game.close()
    plain.close()


HUB_SCENES = ("hub", "hub_amma", "hub_full", "hub_rich", "hub_weapons")


def _scene_bytes(name, monkeypatch=None, features=None):
    from solhvorf import scenes
    scenes.discover()
    if monkeypatch is not None:
        monkeypatch.setattr(hub_features, "discover", lambda modules=None: list(features))
    sc = scenes.SCENES[name]
    game = scenes._new_game()
    sc.func(game)
    for _ in range(sc.steps):
        game.step_frame(FIXED_DT, [])
    out = pygame.image.tobytes(game.screen, "RGB")
    game.close()
    return out


@pytest.mark.parametrize("name", HUB_SCENES)
def test_hub_scenes_unchanged_without_features(name, monkeypatch):
    """Án eininga (og með einingu sem gerir ekkert) eru senurnar hub* eins. (Borið saman
    við hub.py fyrir V21 í build/v21/hub_compare.py: bæti fyrir bæti eins.)"""
    plain = _scene_bytes(name)
    with monkeypatch.context() as m:
        null = _scene_bytes(name, m, [NullFeature])
    assert plain == null


def _existing_points():
    from solhvorf.states.hub import tile_center
    return {k: tuple(tile_center(HUB[k])) for k in ("amma", "weapon_chest", "door", "hearth",
                                                    "player_spawn")}


def test_slots_apart_and_reachable():
    from solhvorf.states.hub import build_hub_floor
    from solhvorf.world.floor import T_FLOOR
    floor = build_hub_floor()
    existing = _existing_points()
    assert existing == {"amma": (72.0, 72.0), "weapon_chest": (248.0, 72.0),
                        "door": (168.0, 24.0), "hearth": (168.0, 104.0),
                        "player_spawn": (168.0, 152.0)}
    interact = {k: s["pos"] for k, s in SLOTS.items() if s["interact"]}
    assert set(interact) == {"kertin", "nesti", "rokkur", "sagnakver"}
    points = dict(existing)
    points.update(interact)
    names = list(points)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            d = math.dist(points[a], points[b])
            if a in interact or b in interact:
                assert d >= hub_features.SLOT_MIN_GAP, (a, b, d)
    for k, (x, y) in interact.items():
        assert hub_features.REACH_X[0] <= x <= hub_features.REACH_X[1], k
        assert hub_features.REACH_Y[0] <= y <= hub_features.REACH_Y[1], k
        tx, ty = int(x // TILE), int(y // TILE)
        assert floor.tiles[ty][tx] == T_FLOOR, k
    # Reitir sem eru aðeins teikning
    assert SLOTS["bogull"]["topleft"] == (290, 88) and SLOTS["bogull"]["max_size"] == (5, 5)
    assert SLOTS["hilla"]["rect"] == (22, -13, 34, 22)
    assert SLOTS["gluggi"]["rect"] == (82, -14, 28, 18)
    assert SLOTS["bladra"]["center_x"] == 72 and SLOTS["bladra"]["clamp_x"] == (16, 304)
    assert {s["pack"] for s in SLOTS.values()} <= {"V26", "V36", "V38", "V43", "V36, V26"}
