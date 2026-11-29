"""test_v3b5_fixes.py (v3 · samsetning bylgju 5): ákvarðanir aðallotu sem samsetningin
framkvæmdi.

- V23 A: Sólbruni (`dot=True`) er ekki högg: aðeins damage-tala, ekkert hit stop,
  enginn hristingur, engar agnir og ekkert hljóð.
- V23 B: Sólbruni brennir aðeins upplýsta óvini (`lit`).
- V23 D: virkur kostnaður eldstæðis (Dagur: 5) í ábendingu, [E]-texta, HUD-neitun og
  heiðarlega botanum; án Dags nákvæmlega sami texti og áður.
- X17: efnispakkar flytja ekki inn pygame (`cls` sem strengur "eining:Klasi").
"""

import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from pygame.math import Vector2

from solhvorf import strings
from solhvorf.config import LAMP, RUNES
from solhvorf.entities.props import Brazier

ROOT = Path(__file__).resolve().parents[1]


def _new_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def _real_run(runes=(), weapon="atgeir"):
    from solhvorf.scenes.base import new_run, protect
    game = _new_game()
    run = new_run(game, weapon=weapon)
    for rid in runes:
        run.take_rune(rid)
    protect(run)
    game.events.flush()
    return game, run


class _Audio:
    """Skráir hljóð sem RunState spilar (í stað hljóðkerfisins)."""

    def __init__(self):
        self.played = []

    def play(self, sound_id, *a, **k):
        self.played.append(sound_id)

    def resolve(self, sound_id, **_):
        return sound_id

    def __getattr__(self, name):            # annað í hljóðviðmótinu gerir ekkert
        return lambda *a, **k: None


def _feel_probe(game, run):
    """Skráir hit stop, hljóð, hristing (trauma og kick) og agnir (kerfi og vfx)."""
    audio = _Audio()
    game.audio = audio
    kicks = []
    cam = run.camera
    real_kick = cam.kick
    cam.kick = lambda vec: (kicks.append(vec), real_kick(vec))
    vfx = run.addons.get("vfx")

    def state():
        return {"hit_stop": run.hit_stop_ms, "sounds": list(audio.played),
                "trauma": cam.trauma, "kicks": len(kicks), "particles": run.particles.count,
                "vfx": len(vfx.active) if vfx is not None else 0,
                "numbers": run.damage_numbers.count}
    return state


def _spot(run, offset):
    from solhvorf.scenes.base import open_tile_center
    room = run.floor.start_room
    return open_tile_center(run, Vector2(room.center_px()) + Vector2(offset), room)


# ══ V23 A: bruni er ekki högg ═══════════════════════
def test_solbruni_dot_shows_number_only():
    from solhvorf.scenes.base import add_enemy, put_player
    game, run = _real_run(("solbruni",))
    try:
        put_player(run, _spot(run, (0, 0)))
        enemy = add_enemy(run, "utilegumadur", run.player.pos + Vector2(20, 0))
        enemy.lit = True
        game.events.flush()
        rune = next(r for r in run.ctx.rune_manager.runes if r.id == "solbruni")
        state = _feel_probe(game, run)
        run.hit_stop_ms = 0.0
        run.camera.trauma = 0.0
        before = state()
        hp = enemy.hp
        assert rune.burn() == 1
        game.events.flush()
        after = state()
        assert enemy.hp == hp - RUNES["solbruni"]["damage"]
        assert after["numbers"] == before["numbers"] + 1          # talan birtist
        for key in ("hit_stop", "sounds", "trauma", "kicks", "particles", "vfx"):
            assert after[key] == before[key], key
        # samanburður: venjulegt högg (ekki dot) hefur game feel eins og áður
        from solhvorf.scenes.base import hurt
        hurt(enemy, run, 1)
        game.events.flush()
        hit = state()
        assert hit["hit_stop"] > 0 and hit["sounds"] and hit["particles"] > after["particles"]
    finally:
        game.close()


# ══ V23 B: aðeins upplýstir óvinir brenna ═════════
def test_solbruni_skips_unlit_enemies():
    from tests.test_runes import add_enemy, rune_world
    world, player, weapon, manager = rune_world(oil=50.0)
    rune = manager.take("solbruni")
    r = player.lantern.radius()
    lit = add_enemy(world, player.pos + Vector2(r - 10, 0))
    dark = add_enemy(world, player.pos + Vector2(-(r - 10), 0))
    lit.lit = True
    dark.lit = False
    hp_lit, hp_dark = lit.hp, dark.hp
    assert rune.burn() == 1
    world.bus.flush()
    assert lit.hp == hp_lit - RUNES["solbruni"]["damage"]
    assert dark.hp == hp_dark


# ══ V23 D: virkur kostnaður eldstæðis ═════════════
def _texts(game, run):
    """[E]-textinn við eldstæði, ábendingin „brazier“ og HUD-neitunin (3. sætið)."""
    from solhvorf.states.run import brazier_cost_shown
    brazier = next(b for b in run.braziers if not b.lit)
    run.player.target_prop = brazier
    prompt = run._prompt_text()
    shown = []
    run.hud.hint = lambda text, urgent=False: shown.append(text)
    meta = game.meta
    seen = getattr(meta, "hint_seen", None)
    meta.hint_seen = lambda hid: False
    meta.mark_hint_seen = lambda hid: None
    run._setting = lambda key, default=None: True
    try:
        assert run._hint("brazier")
    finally:
        if seen is not None:
            del meta.hint_seen
            del meta.mark_hint_seen
    run.hud._on_brazier_denied(cost=Brazier.cost_for(run.player))
    deny = run.hud._prompt_deny
    return prompt, shown[0], deny[1], deny[2], brazier_cost_shown(run.player)


def test_dagur_cost_in_prompt_hint_and_hud():
    game, run = _real_run(("dagur",))
    try:
        prompt, hint, poor, again, cost = _texts(game, run)
        set_cost = RUNES["dagur"]["set"]
        assert cost == set_cost == 5
        assert prompt == strings.PROMPTS["brazier"].format(cost=set_cost)
        assert hint == strings.HINTS["brazier"].format(cost=set_cost)
        assert poor == strings.PROMPTS["brazier_poor"].format(cost=set_cost)
        assert again == strings.PROMPTS["brazier"].format(cost=set_cost)
        assert "5 lýsi" in prompt
    finally:
        game.close()


def test_cost_texts_unchanged_without_dagur():
    game, run = _real_run(())
    try:
        prompt, hint, poor, again, cost = _texts(game, run)
        base = LAMP["brazier_cost"]
        assert cost == base and isinstance(cost, int)
        assert prompt == strings.PROMPTS["brazier"].format(cost=base) == "[E] Kveikja (10 lýsi)"
        assert hint == strings.HINTS["brazier"].format(cost=base)
        assert poor == strings.PROMPTS["brazier_poor"].format(cost=base)
        assert again == strings.PROMPTS["brazier"].format(cost=base)
    finally:
        game.close()


def test_bot_reads_effective_brazier_cost():
    from solhvorf.sim import bot
    assert bot.brazier_cost(SimpleNamespace(runes=())) == float(LAMP["brazier_cost"])
    assert bot.brazier_cost(SimpleNamespace(runes=("sol", "ur"))) == float(LAMP["brazier_cost"])
    assert bot.brazier_cost(SimpleNamespace(runes=("dagur",))) == float(RUNES["dagur"]["set"])


# ══ X17: efnispakkar flytja ekki inn pygame ═══════
_PROBE = r"""
import sys
import solhvorf.content as content
content.ensure_loaded()
assert "pygame" not in sys.modules, sorted(m for m in sys.modules if m.startswith("pygame"))
from solhvorf.config import ENEMIES, RUNES
pending = content.pending_classes()
import solhvorf.entities.enemies as E
import solhvorf.runes as R
missing = [eid for eid, c in ENEMIES.items() if c.get("cls") and c["cls"] not in E.ENEMY_CLASSES]
assert not missing, missing
missing = [rid for rid, c in RUNES.items() if c.get("cls") and c["cls"] not in R.RUNE_CLASSES]
assert not missing, missing
print("OK", len(pending))
"""


def test_content_packs_load_without_pygame():
    env = dict(os.environ)
    env.setdefault("SOLHVORF_HOME", str(ROOT / "build" / "test_home" / str(os.getpid())))
    out = subprocess.run([sys.executable, "-c", _PROBE], cwd=str(ROOT), env=env,
                         capture_output=True, text=True, timeout=120)
    assert out.returncode == 0, out.stderr
    assert out.stdout.startswith("OK")
    assert int(out.stdout.split()[1]) > 0           # einhverjir klasar skráðir sem strengir


def test_string_classes_resolve_in_tables():
    from solhvorf import content
    from solhvorf.config import ENEMIES
    from solhvorf.entities.enemies import ENEMY_CLASSES
    from solhvorf.runes import RUNE_CLASSES
    content.ensure_loaded()
    for eid in ("tilberamodir", "gattathefur"):
        cls = ENEMY_CLASSES[ENEMIES[eid]["cls"]]
        assert isinstance(cls, type) and cls.__name__ == ENEMIES[eid]["cls"]
    for rid in ("solbruni", "dagur", "jor"):
        cls = RUNE_CLASSES[RUNES[rid]["cls"]]
        assert isinstance(cls, type) and cls.__name__ == RUNES[rid]["cls"]
