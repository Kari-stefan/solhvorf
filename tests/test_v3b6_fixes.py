"""test_v3b6_fixes.py (v3 · samsetning bylgju 6): ákvarðanir aðallotu sem samsetningin
framkvæmdi.

- V28 A: smoke-hringur vopna (gömlu fjögur tvisvar, svo nýju þrjú) og hliðrun hans með
  `--smoke-weapon-offset K` (varaleiðin: hliðrun með `--smoke-seed` myndi breyta
  `tests/test_v06_invariants.py::test_smoke_seed_default_unchanged_and_other_seed_differs`).
- V28 B: `import solhvorf.combat.v28_vopn` eitt og sér (hringvísun við innflutning).
"""

import os
import pytest
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _new_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def _sub(code):
    env = dict(os.environ)
    env.setdefault("SOLHVORF_HOME", str(ROOT / "build" / "test_home" / str(os.getpid())))
    env["SDL_VIDEODRIVER"] = "dummy"
    env["SDL_AUDIODRIVER"] = "dummy"
    out = subprocess.run([sys.executable, "-c", code], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip().splitlines()[-1]      # (pygame-borðinn kemur á undan)


# ══ V28 A: vopnahringur smoke ═════════════════════
def _smoke_weapons(offset, n):
    game = _new_game()
    try:
        game.smoke = True
        game.smoke_weapon_offset = offset
        weapons = []
        for _ in range(n):
            game.start_run()
            top = game.stack.top
            assert top.player.weapon.weapon_id == top.ctx.weapon
            weapons.append(top.ctx.weapon)
        return weapons
    finally:
        game.close()


def test_smoke_weapon_cycle_old_four_twice_then_new_three():
    from solhvorf import game as G
    assert G.SMOKE_WEAPON_ORDER == ("atgeir", "sax", "slongva", "stafur") * 2 + (
        "rimmugygur", "bogi", "fotbitur")
    assert G.SMOKE_WEAPON_CYCLE == ("atgeir", "sax", "slongva", "stafur", "rimmugygur", "bogi",
                                    "fotbitur")                 # hvert vopn einu sinni


def test_smoke_weapon_offset_8_starts_with_new_weapons():
    assert _smoke_weapons(8, 3) == ["rimmugygur", "bogi", "fotbitur"]


def test_smoke_weapon_order_unchanged_without_offset():
    assert _smoke_weapons(0, 5) == ["atgeir", "sax", "slongva", "stafur", "atgeir"]


def test_cli_smoke_weapon_offset(monkeypatch):
    import pygame
    import main as main_module
    from solhvorf.game import Game
    assert main_module.parse_args(["--smoke", "5"]).smoke_weapon_offset == 0
    args = main_module.parse_args(["--smoke", "5", "--smoke-weapon-offset", "8"])
    assert args.smoke_weapon_offset == 8
    seen = []

    def fake_run(self, smoke_steps=None, screenshot=None, **kw):
        seen.append((self.smoke_weapon_offset, kw))
        return 0

    monkeypatch.setattr(Game, "run", fake_run)
    assert main_module.main(["--smoke", "5", "--smoke-weapon-offset", "8"]) == 0
    assert seen[-1][0] == 8 and "weapon_offset" not in seen[-1][1]
    pygame.init()                       # main() kallar á pygame.quit() í lokin


# ══ V28 B: v28_vopn flutt inn eitt og sér ═════════
def test_import_v28_vopn_alone():
    last = _sub("import solhvorf.combat.v28_vopn\n"
                "from solhvorf.combat.weapons import WEAPON_CLASSES\n"
                "print('OK', len(WEAPON_CLASSES))\n")
    assert last.startswith("OK")


def test_import_v28_vopn_first_after_registry_binds_all_seven():
    last = _sub("from solhvorf import content\n"
                "content.ensure_loaded()\n"
                "import solhvorf.combat.v28_vopn\n"
                "from solhvorf.combat.weapons import WEAPON_CLASSES\n"
                "from solhvorf.config import WEAPONS\n"
                "assert sorted(WEAPON_CLASSES) == sorted(WEAPONS), sorted(WEAPON_CLASSES)\n"
                "assert not [p for p in content.pending_classes() if p[0] == 'weapons']\n"
                "print('OK', len(WEAPON_CLASSES))\n")
    assert last == "OK 7"


# ══ V29 B / X22: ósnertanlegar verur stöðva ekki skot ═
def _intangible_setup(run, kind):
    """(vera í ósnertanlega ástandinu, fall sem lýkur ástandinu) úr alvöru runi."""
    pos = run.player.pos
    if kind == "giljagaur":
        e = run.spawn_enemy("giljagaur", pos, elite=True)
        e.fsm.set_state("hidden")
        return e, lambda: e.fsm.set_state("seek")
    e = run.spawn_enemy(kind, pos)
    if kind == "hverafugl":
        e.under = True
        return e, lambda: setattr(e, "under", False)
    if kind == "svipur":
        e.gone = True
        return e, lambda: setattr(e, "gone", False)
    if kind == "bjugnakraekir":
        e.fsm.set_state("hang")
        return e, lambda: e.fsm.set_state("down")
    raise AssertionError(kind)


def _shoot_through(run, front, behind):
    """Skot Sunnu eftir línu í gegnum `front` að `behind` (CollisionSystem án veggja)."""
    from pygame.math import Vector2
    from solhvorf.combat.collision import CollisionSystem
    from solhvorf.entities.projectile import Projectile
    events = []

    class Bus:
        def emit(self, event, **data):
            events.append(event)

    cs = CollisionSystem(None, Bus())
    front.pos, behind.pos = Vector2(100, 100), Vector2(140, 100)
    cs.rebuild([front, behind])
    p = Projectile()
    p.reset((60, 100), (300, 0), 3, "player", 2.0, 200.0, source=run.player)
    cs.step_projectiles([p], [front, behind], run.player, 0.5)
    return p, events


@pytest.mark.parametrize("kind", ["hverafugl", "svipur", "bjugnakraekir", "giljagaur"])
def test_intangible_creature_lets_projectile_through(kind):
    from solhvorf.scenes.base import new_run, protect
    game = _new_game()
    try:
        run = new_run(game, biome=3 if kind == "giljagaur" else 1)
        protect(run)
        e, end_state = _intangible_setup(run, kind)
        behind = run.spawn_enemy("draugur", run.player.pos)
        behind.max_hp = behind.hp = 99
        e.max_hp = e.hp = 99
        assert e.intangible and not behind.intangible
        p, events = _shoot_through(run, e, behind)
        assert e.hp == 99 and behind.hp < 99, kind          # fór í gegn, hitti þá aftari
        assert id(e) not in p.hit_ids and not p.alive
        assert "damage_blocked" not in events
        assert run.collision.deal_damage(e, 3, source=run.player) == 0     # ekkert heldur
        from solhvorf.combat.collision import CollisionSystem
        cs = CollisionSystem(None)
        cs.rebuild([e, behind])
        assert cs.melee((120, 100), 0.0, 360.0, 40.0) == [behind]          # ekki högg
        end_state()                                         # ástandinu lokið: hittanleg
        assert not e.intangible
        behind.hp = 99
        p, events = _shoot_through(run, e, behind)
        assert e.hp < 99 and behind.hp == 99, kind
        assert "damage_blocked" not in events
    finally:
        game.close()


def test_runes_skip_intangible():
    from types import SimpleNamespace
    from solhvorf.runes import special, v23_runir
    a = SimpleNamespace(alive=True, dead=False, intangible=True)
    b = SimpleNamespace(alive=True, dead=False, intangible=False)
    c = SimpleNamespace(alive=True, dead=False)
    world = SimpleNamespace(enemies=[a, b, c])
    assert list(special._alive_enemies(world)) == [b, c]
    assert list(v23_runir._alive_enemies(world)) == [b, c]


def test_enemy_default_not_intangible():
    from solhvorf.entities.enemies.base import Enemy
    assert Enemy.intangible is False


# ══ V29 A1: fulli listi óvættavalsins í pásu ══════
class _FakeAddons:
    def __init__(self, real, names=None, curse=None):
        self.real, self.names, self._curse = real, names, curse

    def get(self, name):
        from types import SimpleNamespace
        if name == "v29_verur" and self.names is not None:
            return SimpleNamespace(pause_names=lambda: list(self.names))
        if name == "v24_krossgotur" and self._curse is not None:
            return SimpleNamespace(curse=lambda: self._curse)
        return self.real.get(name)

    def __getattr__(self, name):
        return getattr(self.real, name)


def _pause(game, run, names=None, curse=None):
    import pygame
    from solhvorf.config import WINDOW
    from solhvorf.states.pause import PauseState
    real = run.addons
    run.addons = _FakeAddons(real, names, curse)
    try:
        pause = PauseState(game)
        pause.enter(run=run)
        pause.age_ms = 10_000.0
        surf = pygame.Surface(WINDOW)
        surf.fill((0, 0, 0))
        pause.draw(surf, 1.0)
        rot = pause.rotation_lines(run, room=pause.extra_line_room()
                                   - len(pause.curse_lines(run)))
        n_cache = len(pause._rotation_lines)
        pause.draw(surf, 1.0)
        assert len(pause._rotation_lines) == n_cache        # úr cache
        img = pygame.image.tobytes(surf, "RGB")
        pause.exit()
        return img, rot, pause
    finally:
        run.addons = real


NAMES = ["Hurðaskellir", "Útilegumaður", "Bjúgnakrækir", "Skyrgámur"]


def test_pause_rotation_line_full_list_and_unchanged_without():
    from solhvorf import strings
    from solhvorf.scenes.base import new_run, protect
    from solhvorf.states.pause import CURSE_LINE_H, CURSE_PAD_X, L as PL
    game = _new_game()
    try:
        run = new_run(game, biome=3)
        protect(run)
        base, rot, _ = _pause(game, run)
        assert rot == []
        none_img, rot, _ = _pause(game, run, names=[])
        assert rot == [] and none_img == base
        img, rot, pause = _pause(game, run, names=NAMES)
        assert img != base and rot
        full = "Á kreiki í nótt: Hurðaskellir, Útilegumaður, Bjúgnakrækir og Skyrgámur"
        assert strings.ROTATION["pause"].format(names="X") == "Á kreiki í nótt: X"
        assert " ".join(rot) == full                        # öll nöfnin, ekkert stytt
        font = game.assets.font(PL["run_info"]["size"])
        max_w = PL["panel_menu"]["rect"][2] - 2 * CURSE_PAD_X
        assert all(font.size(line)[0] <= max_w for line in rot)
        # run-upplýsingarnar og línurnar innan panel_menu, undir hnöppunum
        x, y, w, h = PL["panel_menu"]["rect"]
        info_y = PL["run_info"]["pos"][1] - CURSE_LINE_H * (len(rot) - 1)
        btn_bottom = PL["btn_menu"]["rect"][1] + PL["btn_menu"]["rect"][3]
        assert info_y - 8 >= btn_bottom
        assert info_y + CURSE_LINE_H * len(rot) + 8 <= y + h
        assert pause.extra_line_room() == 3
    finally:
        game.close()


def test_pause_rotation_with_curse_shares_room():
    """Kvöð (V24) og óvættaval saman: kvöðin fyrst; óvættavalið fær það sem eftir er af
    rýminu (nöfn tekin aftan af, „… o.fl.“) eða ekkert ef kvöðin fyllir það."""
    from solhvorf.scenes.base import new_run, protect
    from solhvorf.world import crossroads as cw
    game = _new_game()
    try:
        run = new_run(game, biome=3)
        protect(run)
        for curse in cw.curse_ids():
            _, rot, pause = _pause(game, run, names=NAMES, curse=curse)
            run.addons, real = _FakeAddons(run.addons, None, curse), run.addons
            try:
                n_curse = len(pause.curse_lines(run))
            finally:
                run.addons = real
            room = pause.extra_line_room() - n_curse
            assert n_curse >= 1 and len(rot) == min(len(rot), max(0, room)), curse
            if room > 0:
                text = " ".join(rot)
                assert text.startswith("Á kreiki í nótt: Hurðaskellir"), curse
                assert text.endswith(" o.fl.") or text.endswith(" og Skyrgámur"), curse
            else:
                assert rot == [], curse
    finally:
        game.close()


# ══ V29 A2: allir borðar nýs efnis mest 648 px ════
BANNER_MAX_W = 648


def test_elite_and_curse_banners_fit_648():
    from solhvorf import strings
    from solhvorf.ui.layout import HUD
    from solhvorf.world import crossroads as cw
    game = _new_game()
    try:
        font = game.assets.font(HUD["banner"]["size"])
        banners = [v["banner"] for v in strings.ELITE_VARIANTS.values()]
        assert len(banners) == 9
        assert strings.ELITE_VARIANTS["mori"]["banner"] == "Móri · draugar rísa uns hann fellur"
        assert strings.ELITE_VARIANTS["tilberamodir"]["banner"] == \
            "Tilberamóðir · þýfið læknar hana"
        assert strings.ELITE_VARIANTS["vatnanykur"]["banner"] == \
            "Vatnanykur · sá sem snertir festist"
        banners += [cw.banner_text(c) for c in cw.curse_ids()]
        for text in banners:
            assert font.size(text)[0] <= BANNER_MAX_W, (text, font.size(text)[0])
    finally:
        game.close()


def test_rotation_banner_worst_case_fits_648():
    """Lengstu nöfn hverrar hæðar (utan einkennisverunnar): borðinn styttist í 648 px."""
    import itertools
    from solhvorf import config, strings
    from solhvorf.addons import v29_verur as A
    from solhvorf.ui.layout import HUD
    from solhvorf.world import rotation as R
    game = _new_game()
    try:
        font = game.assets.font(HUD["banner"]["size"])
        fits = lambda t: font.size(t)[0] <= A.BANNER_MAX_W      # noqa: E731
        assert A.BANNER_MAX_W == BANNER_MAX_W
        cfg = R.cfg()
        for fl in (1, 2, 3):
            pool = [e for e in config.WAVES["pools"][fl] if e != cfg["signature"][fl]]
            for combo in itertools.combinations(pool, cfg["others"][fl]):
                names = [strings.ENEMY_NAMES[e] for e in combo]
                text = R.banner_text(names, strings.ROTATION, fits=fits)
                assert text.startswith("Á kreiki: ")
                assert font.size(text)[0] <= BANNER_MAX_W, text
    finally:
        game.close()


# ══ Leiðrétting bylgju 6: lokahópur tools/run_tests.py (SERIAL_FILES) ═════════════════
def _tool(name):
    import importlib.util
    spec = importlib.util.spec_from_file_location(f"v3b6_{name}", ROOT / "tools" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_serial_files_in_no_parallel_group_and_each_file_in_one_group():
    rt = _tool("run_tests")
    files = rt.list_test_files()
    assert set(rt.SERIAL_FILES) <= set(files)                   # engin úrelt nöfn
    assert len(rt.SERIAL_FILES) == len(set(rt.SERIAL_FILES))
    for name in ("test_v15_music.py", "test_v30_music.py", "test_v18_villur.py"):
        assert name in rt.SERIAL_FILES
    for fast in (False, True):
        seconds = rt.file_seconds(fast)
        for jobs in (1, 2, 3, 6):
            groups, loads, serial = rt.plan(files, jobs, seconds)
            assert serial == sorted(rt.SERIAL_FILES)
            parallel = [f for g in groups for f in g]
            assert not set(parallel) & set(rt.SERIAL_FILES)
            every = parallel + serial
            assert sorted(every) == files and len(every) == len(set(every))
            assert 1 <= len(groups) <= jobs and len(loads) == len(groups)
            assert rt.plan(files, jobs, seconds) == (groups, loads, serial)


def test_serial_group_runs_last_and_alone(monkeypatch, tmp_path):
    rt = _tool("run_tests")
    monkeypatch.setattr(rt, "OUT", tmp_path / "run_tests")
    monkeypatch.setattr(rt, "list_test_files",
                        lambda: ["test_a.py", "test_b.py", "test_c.py", "test_v15_music.py"])
    monkeypatch.setattr(rt, "collect_count", lambda extra, timeout=600: (0, None))
    events = []

    class FakeProc:
        def __init__(self, cmd, cwd=None, env=None, stdout=None, stderr=None):
            self.files = [c for c in cmd if c.startswith("tests/")]
            self.done = False
            events.append(("start", tuple(self.files)))

        def wait(self, timeout=None):
            if not self.done:
                self.done = True
                events.append(("end", tuple(self.files)))
            return 0

        def poll(self):
            return 0

        def kill(self):
            pass

    monkeypatch.setattr(rt.subprocess, "Popen", FakeProc)
    rt.main(["--jobs", "2"])                 # (falsk ferli skrifa engan junit)
    serial = ("tests/test_v15_music.py",)
    starts = [f for kind, f in events if kind == "start"]
    assert len(starts) == 3 and starts[-1] == serial
    assert sorted(x for f in starts for x in f) == [
        "tests/test_a.py", "tests/test_b.py", "tests/test_c.py", "tests/test_v15_music.py"]
    i = events.index(("start", serial))
    assert [k for k, _ in events[:i]] == ["start", "start", "end", "end"]   # hinir búnir


# ══ Leiðrétting bylgju 6: fuzz hliðrar vopnahringnum um seed-ið ═════════════════
def test_fuzz_command_offsets_weapons_by_seed():
    fz = _tool("fuzz")
    cmd = fz.command(8, 1500)
    assert cmd[1:] == [fz.MAIN, "--smoke", "1500", "--smoke-seed", "8",
                       "--smoke-weapon-offset", "8", "--invariants", "--smoke-report",
                       "--smoke-nodraw"]
    assert fz.command(9, 10, draw=True)[1:] == [
        fz.MAIN, "--smoke", "10", "--smoke-seed", "9", "--smoke-weapon-offset", "9",
        "--invariants", "--smoke-report"]
