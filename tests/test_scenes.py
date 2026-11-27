# tests/test_scenes.py: nafngreindar senur (`--scenes`, úttektartól áfanga 2)
import math
import os

import pygame
import pytest

from solhvorf import scenes

EXPECTED = (
    "boot", "menu", "hub", "hub_amma", "hub_weapons", "settings", "achievements",
    "stats", "pause", "rune_choice", "merchant", "game_over", "victory", "toast",
    "start_b1", "fight_b1", "fight_b2", "fight_b3", "lowoil_b1", "dark_b1",
    "corridor_b1", "elite_b1", "rune_room", "chest_room", "merchant_room", "flare_b1",
    "dash_b1", "death_b1", "stairs_b1",
    "weapon_atgeir", "weapon_sax", "weapon_slongva", "weapon_stafur",
    "boss_natttroll_intro", "boss_natttroll", "boss_natttroll_stone", "boss_jolakottur",
    "boss_jolakottur_dark", "boss_gryla", "boss_gryla_dark", "boss_death",
    "walk_strip", "swing_strip", "enemy_strip", "death_strip", "menu_strip",
)
SAVE_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                         "save", "save.json")


def _save_stamp():
    if not os.path.exists(SAVE_FILE):
        return None
    st = os.stat(SAVE_FILE)
    return st.st_mtime_ns, st.st_size


@pytest.fixture(scope="module")
def rendered(tmp_path_factory):
    """Ein keyrsla á render_all fyrir allar senur (og stimpill save/ fyrir og eftir)."""
    from solhvorf.game import Game
    out = tmp_path_factory.mktemp("scenes")
    g = Game(headless=True, audio=False)
    baseline = repr(g.save_data)
    g.close()
    before = _save_stamp()
    code = scenes.render_all(str(out))
    after = _save_stamp()
    return {"dir": str(out), "code": code, "save": (before, after), "baseline": baseline}


def _load(path):
    return pygame.image.load(path)


def _mean_luma(img, rect=(440, 300, 400, 300)):
    """Meðalbirta (luma) í heiminum kringum Sunnu (miðja neðarlega; utan HUD og
    vignette-brúna, sem er rauð við lítið lýsi)."""
    raw = pygame.image.tobytes(img.subsurface(rect), "RGB")
    n = len(raw) // 3
    return sum(0.299 * raw[i] + 0.587 * raw[i + 1] + 0.114 * raw[i + 2]
               for i in range(0, len(raw), 3)) / n


def test_discover_finds_all_scenes():
    found = scenes.discover()
    names = list(found)
    assert len(names) == len(set(names))
    for name in EXPECTED:
        assert name in found, name
    for sc in found.values():
        assert sc.steps >= 1
        if sc.strip is not None:
            assert sc.strip["frames"] >= 2 and sc.strip["every"] >= 1


def test_duplicate_name_is_rejected():
    scenes.discover()
    with pytest.raises(ValueError):
        @scenes.scene("menu")
        def other(game):
            pass


@pytest.mark.slow
def test_render_all_images(rendered):
    assert rendered["code"] == 0
    d = rendered["dir"]
    names = list(scenes.SCENES)
    for name in names:
        img = _load(os.path.join(d, f"{name}.png"))
        assert img.get_size() == (1280, 720), name
        colors = set(pygame.image.tobytes(pygame.transform.scale(img, (64, 36)), "RGB")[i:i + 3]
                     for i in range(0, 64 * 36 * 3, 3))
        assert len(colors) > 1, f"{name} er einlit"
    sheets = sorted(f for f in os.listdir(d) if f.startswith("_sheet_"))
    assert len(sheets) == math.ceil(len(names) / 4)
    for s in sheets:
        assert _load(os.path.join(d, s)).get_size() == (1280, 720)
    listing = open(os.path.join(d, "scenes.txt"), encoding="utf-8").read()
    for name in names:
        assert f"{name}.png" in listing
    for sc in scenes.SCENES.values():
        if sc.strip is None:
            continue
        img = _load(os.path.join(d, f"{sc.name}_strip.png"))
        n, (x, y, w, h), k = sc.strip["frames"], sc.strip["rect"], sc.strip["scale"]
        assert img.get_size() == (n * round(w * k) + 2 * (n - 1), round(h * k)), sc.name


@pytest.mark.slow
def test_strip_sizes_match_spec():
    scenes.discover()
    for name in ("walk_strip", "swing_strip", "enemy_strip", "death_strip"):
        assert scenes.SCENES[name].strip["frames"] == 8
        assert scenes.SCENES[name].strip["scale"] == 4
    assert scenes.SCENES["walk_strip"].strip["rect"][2:] == (96, 48)
    assert scenes.SCENES["menu_strip"].strip["frames"] == 4
    assert scenes.SCENES["menu_strip"].strip["every"] == 30


@pytest.mark.slow
@pytest.mark.parametrize("name", ["fight_b1", "menu", "boss_natttroll"])
def test_scenes_are_byte_identical(tmp_path, name):
    a = scenes.render(name, str(tmp_path / "a"))[0]
    b = scenes.render(name, str(tmp_path / "b"))[0]
    with open(a, "rb") as fa, open(b, "rb") as fb:
        assert fa.read() == fb.read()


def _setup(name, extra_steps=True):
    """Keyrir senu í minni (án þess að vista) og skilar Game."""
    from solhvorf.config import FIXED_DT
    scenes.discover()
    sc = scenes.SCENES[name]
    game = scenes._new_game()
    sc.func(game)
    if extra_steps:
        for _ in range(sc.steps):
            game.step_frame(FIXED_DT, [])
    return game


def _run_state(game):
    from solhvorf.states.run import RunState
    return next(s for s in reversed(game.stack.states) if isinstance(s, RunState))


@pytest.mark.slow
def test_fight_b1_content():
    game = _setup("fight_b1")
    run = _run_state(game)
    alive = [e for e in run.enemies if e.alive and not e.dead]
    assert len(alive) >= 5
    assert not run.player.dead
    assert run.director.active
    assert round(run.player.lantern.oil) == 68
    assert any(b.lit for b in run.braziers)
    assert any(e.fsm.state == "windup" for e in alive if e.enemy_id == "draugur")
    assert any(e.fsm.state == "windup" for e in alive if e.enemy_id == "utilegumadur")
    game.close()


@pytest.mark.slow
def test_dark_b1_darker_than_fight_b1(rendered):
    d = rendered["dir"]
    fight = _mean_luma(_load(os.path.join(d, "fight_b1.png")))
    dark = _mean_luma(_load(os.path.join(d, "dark_b1.png")))
    assert dark < fight


@pytest.mark.slow
def test_boss_natttroll_content():
    game = _setup("boss_natttroll")
    run = _run_state(game)
    assert run.ctx.boss_fight
    assert run.boss is not None and run.boss.alive and not run.boss.dead
    assert run.boss.boss_id == "natttroll"
    game.close()


@pytest.mark.slow
def test_hub_amma_panel_open():
    from solhvorf.states.hub import HubState
    game = _setup("hub_amma")
    top = game.stack.top
    assert isinstance(top, HubState) and top.panel == "amma"
    assert game.meta.silver == 250
    game.close()


@pytest.mark.slow
@pytest.mark.parametrize("name,module,cls", [
    ("victory", "victory", "VictoryState"),
    ("game_over", "game_over", "GameOverState"),
])
def test_end_screens_on_top(name, module, cls):
    import importlib
    game = _setup(name)
    state_cls = getattr(importlib.import_module(f"solhvorf.states.{module}"), cls)
    assert type(game.stack.top) is state_cls
    game.close()


@pytest.mark.slow
def test_scene_games_save_in_memory_only(rendered):
    before, after = rendered["save"]
    assert before == after
    game = scenes._new_game()
    assert game.saves.path is None
    assert game.headless and not game.audio.enabled
    game.close()


@pytest.mark.slow
def test_scenes_do_not_leak_into_normal_game(rendered):
    from solhvorf.game import Game
    game = Game(headless=True, audio=False)
    assert repr(game.save_data) == rendered["baseline"]
    assert game.smoke is False
    game.close()


def _copy(src, dst):
    os.makedirs(dst, exist_ok=True)
    for fn in os.listdir(src):
        if fn.endswith(".png"):
            with open(os.path.join(src, fn), "rb") as f, \
                    open(os.path.join(dst, fn), "wb") as g:
                g.write(f.read())


@pytest.mark.slow
def test_compare_identical_and_changed(rendered, tmp_path):
    d = rendered["dir"]
    out = tmp_path / "cmp"
    assert scenes.compare(d, d, str(out)) == 0
    assert open(out / "_changed.txt", encoding="utf-8").read().strip() == ""
    img = _load(out / "menu.png")
    assert img.get_size() == (1280, 360)
    assert (out / "walk_strip_strip.png").exists()

    b = tmp_path / "b"
    _copy(d, str(b))
    menu = _load(os.path.join(d, "menu.png"))
    menu.fill((255, 0, 0), (0, 0, 64, 64))
    pygame.image.save(menu, str(b / "menu.png"))
    out2 = tmp_path / "cmp2"
    assert scenes.compare(d, str(b), str(out2)) == 1
    changed = open(out2 / "_changed.txt", encoding="utf-8").read()
    assert changed.startswith("menu\t")
    assert "%" in changed


@pytest.mark.slow
def test_main_scenes_single(tmp_path):
    import main as main_module
    out = tmp_path / "one"
    assert main_module.main(["--scenes", str(out), "--scene", "menu"]) == 0
    assert (out / "menu.png").exists()
    assert (out / "_sheet_01.png").exists()
    assert not (out / "hub.png").exists()


@pytest.mark.slow
def test_main_scenes_compare(tmp_path, capsys):
    import main as main_module
    a = tmp_path / "a"
    assert main_module.main(["--scenes", str(a), "--scene", "boot"]) == 0
    assert main_module.main(["--scenes-compare", str(a), str(a), str(tmp_path / "c")]) == 0
    assert "0" in capsys.readouterr().out.strip().splitlines()[-1]
