"""test_v3b6_fixes.py (v3 · samsetning bylgju 6): ákvarðanir aðallotu sem samsetningin
framkvæmdi.

- V28 A: smoke-hringur vopna (gömlu fjögur tvisvar, svo nýju þrjú) og hliðrun hans með
  `--smoke-weapon-offset K` (varaleiðin: hliðrun með `--smoke-seed` myndi breyta
  `tests/test_v06_invariants.py::test_smoke_seed_default_unchanged_and_other_seed_differs`).
- V28 B: `import solhvorf.combat.v28_vopn` eitt og sér (hringvísun við innflutning).
"""

import os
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
    assert G.SMOKE_WEAPON_CYCLE == ("atgeir", "sax", "slongva", "stafur") * 2 + (
        "rimmugygur", "bogi", "fotbitur")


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
