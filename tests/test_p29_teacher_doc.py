# tests/test_p29_teacher_doc.py: senurnar fyrir hönnunarskjal kennarans (D3)
import os

import pygame
import pytest

from solhvorf import scenes

from expected_counts import EXPECTED

NEW = ("doc_light_100", "doc_light_45", "doc_light_0", "doc_map_a", "doc_map_b",
       "doc_map_c", "doc_hud", "doc_showcase")
LIGHTS = ("doc_light_100", "doc_light_45", "doc_light_0")
MAPS = ("doc_map_a", "doc_map_b", "doc_map_c")
WORLD_RECT = (320, 200, 640, 480)   # herbergið kringum Sunnu (utan HUD)
BRIGHT_LUMA = 60


def _setup(name):
    """Keyrir senuna í minni (sama og render, án þess að vista) og skilar Game."""
    from solhvorf.config import FIXED_DT
    scenes.discover()
    sc = scenes.SCENES[name]
    game = scenes._new_game()
    sc.func(game)
    for _ in range(sc.steps):
        game.step_frame(FIXED_DT, [])
    return game


def _run_state(game):
    from solhvorf.states.run import RunState
    return next(s for s in reversed(game.stack.states) if isinstance(s, RunState))


def _bright(path):
    img = pygame.image.load(path)
    raw = pygame.image.tobytes(img.subsurface(WORLD_RECT), "RGB")
    return sum(1 for i in range(0, len(raw), 3)
               if 0.299 * raw[i] + 0.587 * raw[i + 1] + 0.114 * raw[i + 2] > BRIGHT_LUMA)


@pytest.fixture(scope="module")
def rendered(tmp_path_factory):
    """Hver ný sena teiknuð tvisvar (a og b)."""
    out = tmp_path_factory.mktemp("p29")
    scenes.discover()
    paths = {}
    for name in NEW:
        a = scenes.render(name, str(out / "a"))[0]
        b = scenes.render(name, str(out / "b"))[0]
        paths[name] = (a, b)
    return paths


def test_new_scenes_registered():
    found = scenes.discover()
    for name in NEW:
        assert name in found, name
        assert found[name].module.endswith("p29_teacher_doc")
        assert found[name].strip is None


@pytest.mark.parametrize("name", NEW)
def test_renders_and_is_repeatable(rendered, name):
    a, b = rendered[name]
    img = pygame.image.load(a)
    assert img.get_size() == (1280, 720)
    with open(a, "rb") as fa, open(b, "rb") as fb:
        assert fa.read() == fb.read(), name


def test_light_bright_pixels_drop(rendered):
    counts = [_bright(rendered[n][0]) for n in LIGHTS]
    assert counts[0] > counts[1] > counts[2], counts


def test_light_same_room_same_positions():
    from solhvorf.config import LAMP
    from solhvorf.scenes.base import braziers_in
    states = []
    for name, oil in zip(LIGHTS, (100, 45, 0)):
        game = _setup(name)
        run = _run_state(game)
        enemies = sorted(((e.enemy_id, round(e.pos.x, 3), round(e.pos.y, 3))
                          for e in run.enemies if e.alive and not e.dead))
        p = run.player
        room = run.floor.room_at(p.pos)
        states.append({"enemies": enemies, "player": (p.pos.x, p.pos.y),
                       "camera": tuple(run.camera.offset()),
                       "braziers_lit": [b.lit for b in braziers_in(run, room)],
                       "oil": round(p.lantern.oil), "room": run.floor.room_at(p.pos).index,
                       "biome": run.ctx.biome_index,
                       "lit": {e.enemy_id + str(i): e.lit
                               for i, e in enumerate(run.enemies)},
                       "shadow": run.shadow})
        assert round(p.lantern.oil) == oil
        game.close()
    first = states[0]
    kinds = sorted(k for k, _, _ in first["enemies"])
    assert kinds == ["draugur", "draugur", "tilberi", "utilegumadur"]
    for s in states:
        assert s["enemies"] == first["enemies"]
        assert s["player"] == first["player"]
        assert s["camera"] == first["camera"]
        assert s["room"] == first["room"] and s["biome"] == 1
        assert s["braziers_lit"] and not any(s["braziers_lit"])   # eldstæðin slökkt
        assert s["shadow"] is None                  # Skuggabaldur ekki kominn
    # 100: allir í ljósi; 0: enginn (minnsti radíus er minni en fjarlægð nærsta óvinar).
    assert all(states[0]["lit"].values())
    assert not any(states[2]["lit"].values())
    assert 0 < sum(states[1]["lit"].values()) < len(states[1]["lit"])
    assert LAMP["radius_min"] < 45


def test_maps_differ_and_show_whole_floor():
    from solhvorf.states.run import RunState
    layouts = []
    for name in MAPS:
        game = _setup(name)
        run = _run_state(game)
        assert isinstance(game.stack.top, RunState)
        assert run.map_reveal and not run.reveal_all     # Vegvísir, ekki F6
        assert game.input.held("map")
        assert run.ctx.biome_index == 1
        assert len(run.floor.rooms) == EXPECTED["rooms"]
        layouts.append(tuple(sorted((r.x, r.y, r.w, r.h, r.type) for r in run.floor.rooms)))
        game.close()
    assert len(set(layouts)) == 3


def test_map_images_differ(rendered):
    data = []
    for name in MAPS:
        with open(rendered[name][0], "rb") as f:
            data.append(f.read())
    assert len(set(data)) == 3


def test_hud_scene_state():
    from solhvorf.world.run_context import SEALS_REQUIRED
    game = _setup("doc_hud")
    run = _run_state(game)
    p = run.player
    hud = run.hud
    assert p.hp == 4 and p.max_hp == 6
    assert round(p.lantern.oil) == 60
    assert run.ctx.silver > 0 and hud.silver == run.ctx.silver
    assert len(hud.runes) == 3
    assert len(run.addons.get("staves")._owned) == 1
    assert hud.seals == run.ctx.seals == 2 and SEALS_REQUIRED == 4
    assert hud.cooldown_fraction("flare") > 0
    assert run.director.active
    alive = [e for e in run.enemies if e.alive and not e.dead]
    assert len(alive) >= 3
    assert any(e.fsm.state == "windup" for e in alive)
    seen = [r for r in run.floor.rooms if r.state != "unseen"]
    assert len(seen) >= 3
    game.close()


def test_showcase_scene_state():
    game = _setup("doc_showcase")
    run = _run_state(game)
    alive = [e for e in run.enemies if e.alive and not e.dead]
    assert len({e.enemy_id for e in alive}) >= 4
    assert sum(1 for e in alive if e.lit) >= 4
    assert any(not e.lit for e in alive)                # augu í myrkrinu
    assert any(e.fsm.state == "windup" for e in alive)
    assert any(b.lit for b in run.braziers)
    assert run.player.weapon is not None
    assert run.damage_numbers.count > 0
    game.close()


def test_new_scenes_do_not_touch_save():
    save = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "save", "save.json")
    stamp = (os.stat(save).st_mtime_ns if os.path.exists(save) else None)
    game = _setup("doc_light_0")
    assert game.saves.path is None
    game.close()
    assert (os.stat(save).st_mtime_ns if os.path.exists(save) else None) == stamp
