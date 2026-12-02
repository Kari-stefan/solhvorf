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

    def play_at(self, sound_id, pos=None, *a, **k):     # v3 · V45: staðsett hljóð er sama hljóðið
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
missing = [eid for eid in ENEMIES if eid not in E.ENEMY_CLASSES]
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
    last = out.stdout.strip().splitlines()[-1]      # (pygame-borðinn kemur á undan)
    assert last.startswith("OK")
    assert int(last.split()[1]) > 0                 # klasar biðu (skráðir sem strengir)


def test_string_classes_resolve_in_tables():
    from solhvorf import content
    from solhvorf.config import ENEMIES
    from solhvorf.entities.enemies import ENEMY_CLASSES
    from solhvorf.runes import RUNE_CLASSES
    content.ensure_loaded()
    for eid in ("tilberamodir", "gattathefur"):
        cls = ENEMY_CLASSES[eid]
        assert isinstance(cls, type) and cls.__name__ == ENEMIES[eid]["cls"]
    for rid in ("solbruni", "dagur", "jor"):
        cls = RUNE_CLASSES[RUNES[rid]["cls"]]
        assert isinstance(cls, type) and cls.__name__ == RUNES[rid]["cls"]


# ══ V24 A: borði kvaðarinnar og lína í pásu ═══════
BANNER_MAX_W = 728              # breiðara skarast við HUD (ákvörðun V24 A)
CURSES = ("nattmyrkur", "mannfagnadur", "villuljos", "brothaett", "gustur", "tollur", "eltur")


def test_curse_banner_fits_for_all_seven():
    from solhvorf.ui.layout import HUD as HL
    from solhvorf.world import crossroads as cw
    game = _new_game()
    try:
        font = game.assets.font(HL["banner"]["size"])
        assert tuple(cw.curse_ids()) == CURSES
        for curse in CURSES:
            name = strings.CROSSROADS["curses"][curse]["name"]
            assert cw.banner_text(curse) == f"Kvöð: {name}"
            assert font.size(cw.banner_text(curse))[0] <= BANNER_MAX_W, curse
    finally:
        game.close()


class _CurseAddons:
    """addons.get sem skilar viðbót með fastri kvöð (eða engri)."""

    def __init__(self, real, curse):
        self.real, self._curse = real, curse

    def get(self, name):
        if name == "v24_krossgotur":
            return SimpleNamespace(curse=lambda: self._curse)
        return self.real.get(name)

    def __getattr__(self, name):
        return getattr(self.real, name)


def _pause_image(game, run, curse="__real__"):
    import pygame
    from solhvorf.config import WINDOW
    from solhvorf.states.pause import PauseState
    real = run.addons
    if curse != "__real__":
        run.addons = _CurseAddons(real, curse)
    try:
        pause = PauseState(game)
        pause.enter(run=run)
        pause.age_ms = 10_000.0
        surf = pygame.Surface(WINDOW)
        surf.fill((0, 0, 0))
        pause.draw(surf, 1.0)
        lines = pause.curse_lines(run)
        pause.exit()
        return pygame.image.tobytes(surf, "RGB"), lines
    finally:
        run.addons = real


def test_pause_unchanged_without_curse_and_line_with_it():
    from solhvorf.states.pause import CURSE_PAD_X, L as PL
    from solhvorf.world import crossroads as cw
    game, run = _real_run(())
    try:
        base, lines = _pause_image(game, run)               # alvöru viðbótin: engin kvöð
        assert lines == []
        none_img, lines = _pause_image(game, run, curse=None)
        assert lines == [] and none_img == base
        font = game.assets.font(PL["run_info"]["size"])
        max_w = PL["panel_menu"]["rect"][2] - 2 * CURSE_PAD_X
        for curse in cw.curse_ids():
            img, lines = _pause_image(game, run, curse=curse)
            t = strings.CROSSROADS["curses"][curse]
            one = strings.CROSSROADS["pause"].format(name=t["name"], text=t["text"])
            assert img != base, curse
            if font.size(one)[0] <= max_w:
                assert lines == [one]
            else:
                assert lines[0] == strings.CROSSROADS["pause_name"].format(name=t["name"])
                assert " ".join(lines[1:]) == t["text"], curse         # ekkert stytt
                assert len(lines) == (2 if font.size(t["text"])[0] <= max_w else 3)
            # allar línur (og run-upplýsingarnar fyrir ofan) innan panel_menu, undir hnöppum
            from solhvorf.states.pause import CURSE_LINE_H
            from solhvorf.ui.layout import PAUSE as PLAY
            x, y, w, h = PLAY["panel_menu"]["rect"]
            info_y = PLAY["run_info"]["pos"][1] - CURSE_LINE_H * (len(lines) - 1)
            last_y = info_y + CURSE_LINE_H * len(lines)
            btn_bottom = PLAY["btn_menu"]["rect"][1] + PLAY["btn_menu"]["rect"][3]
            assert info_y - 8 >= btn_bottom and last_y + 8 <= y + h, curse
            assert all(font.size(line)[0] <= max_w for line in lines), curse
    finally:
        game.close()


# ── Umsátur: Boss fellur ekki fyrr en öll mynstur hafa sést (hlið bylgju 5) ──
def test_siege_union_of_weight_keys():
    from solhvorf.config import BOSSES
    from solhvorf.qa import siege as sg
    for bid, cfg in BOSSES.items():
        keys = set().union(*(set(w) for w in cfg["weights"]))
        assert sg.all_patterns(bid) and set(sg.all_patterns(bid)) == keys, bid
        assert len(sg.all_patterns(bid)) == len(keys)


def test_siege_boss_missing_patterns_survives_last_phase_then_falls():
    from solhvorf.qa import siege as sg
    from solhvorf.scenes.base import boss_hall, protect
    game = _new_game()
    try:
        run, troll = boss_hall(game, biome=1)
        director = sg.SiegeDirector(game)
        assert director.update(0) == "siege"
        rec = director.records["natttroll"]
        assert rec.fights == 1
        _t2, t3 = troll.thresholds()
        troll.phase = sg.LAST_PHASE
        troll.hp = t3                                   # síðasti fasi, engin fasaskipti
        assert troll.target_phase() == troll.phase and not troll.invulnerable
        rec.patterns = ["slam", "charge", "roar"]       # boulders vantar
        assert rec.missing() == ["boulders"]
        floor_hp = sg.SiegeDirector.hold_floor(troll)
        assert 1 <= floor_hp <= t3 and floor_hp == int(troll.max_hp * sg.SIEGE_HOLD_FRAC)
        # Högg sem hefði fellt Bossinn: HP er lyft í gólfið á undan og hann lifir.
        troll.hp = 1
        protect(run)
        director.update(1)
        assert troll.hp == floor_hp and rec.held == 1
        dealt = run.collision.deal_damage(troll, 5, source=run.player)
        assert dealt > 0 and troll.alive and not troll.dead and troll.hp > 0
        assert troll.phase == sg.LAST_PHASE
        # Þegar öll mynstur eru komin: ekkert gólf, næsta högg fellir Bossinn.
        rec.patterns.append("boulders")
        assert rec.missing() == []
        troll.hp = 1
        director.update(2)
        assert troll.hp == 1 and rec.held == 1
        run.collision.deal_damage(troll, 5, source=run.player)
        assert troll.dead
        director.update(3)
        assert rec.fell == 1 and rec.killed == 0        # féll af damage
    finally:
        game.close()


def test_siege_no_hold_after_max_time():
    from solhvorf.qa import siege as sg
    from solhvorf.scenes.base import boss_hall
    game = _new_game()
    try:
        run, troll = boss_hall(game, biome=1)
        director = sg.SiegeDirector(game)
        director.update(0)
        rec = director.records["natttroll"]
        _t2, t3 = troll.thresholds()
        troll.phase, troll.hp = sg.LAST_PHASE, 1
        director._fight.start = run.ctx.time_s - sg.SIEGE_MAX_S   # bardaginn hefur staðið
        assert rec.missing()
        assert director.update(1) == "kill" and troll.dead
        assert rec.held == 0 and rec.killed == 1
    finally:
        game.close()


# ── Botinn: byrjandi með Slöngvu hörfar ekki með veruna út úr eigin ljósi (hlið bylgju 5) ──
def _bot_creature(kind="utilegumadur", x=0.0, y=0.0):
    from solhvorf.sim.perception import Creature
    return Creature(key=1, kind=kind, x=x, y=y, vx=0.0, vy=0.0, radius=6.0, eyes_only=False,
                    state="reposition", hp_frac=1.0, elite=False, loot=False, room=9,
                    fight=True, invulnerable=False, shooter=True)


def _bot_snap(px, py, lamp_radius):
    player = SimpleNamespace(x=px, y=py, lamp_radius=lamp_radius)
    floor = SimpleNamespace(is_wall=lambda tx, ty: False)
    return SimpleNamespace(player=player, floor=floor)


def test_blind_ranged_bot_keeps_target_inside_own_light():
    import random
    from solhvorf.sim import bot as bm
    snap = _bot_snap(0.0, 0.0, 71.0)
    tgt = _bot_creature()
    blind = bm.Bot("byrjandi", "slongva", random.Random(1))
    lo, hi = blind._band(snap, tgt)
    assert lo == 71.0 - bm.BLIND_SIGHT_MARGIN_PX and hi == bm.PROFILES["slongva"]["hi"]
    # Vera í ljósinu (62 px): botinn stendur og skýtur, hörfar ekki út í myrkrið.
    tgt62 = _bot_creature(x=62.0)
    assert blind._fight_vector(snap, tgt62, [tgt62]) is None
    # Nær en hættufjarlægðin: hörfar áfram.
    close = _bot_creature(kind="draugur", x=10.0)
    v = blind._fight_vector(snap, close, [close])
    assert v is not None and v[0] < 0
    # Lítill ljóshringur: aldrei nær en hættufjarlægð verunnar.
    lo_small, _ = blind._band(_bot_snap(0.0, 0.0, 20.0), close)
    assert lo_small == blind._enemy_reach("draugur") + bm.PR + 1.5
    # Önnur færnistig (sjá augu í myrkri) og Bossar: sama band og áður.
    for skill in ("medal", "godur"):
        b = bm.Bot(skill, "slongva", random.Random(1))
        assert b._band(snap, tgt) == (bm.PROFILES["slongva"]["lo"], bm.PROFILES["slongva"]["hi"])
    boss = SimpleNamespace(boss_id="natttroll", radius=14.0, x=0.0, y=0.0)
    assert blind._band(snap, boss) == (bm.PROFILES["slongva"]["lo"],
                                       bm.PROFILES["slongva"]["hi"])
    # Melee-vopn byrjanda óbreytt af þessu.
    melee = bm.Bot("byrjandi", "atgeir", random.Random(1))
    assert melee._band(snap, tgt) == melee._band(_bot_snap(0.0, 0.0, 120.0), tgt)


@pytest.mark.slow
def test_byrjandi_slongva_seed_7000_fresh_has_no_stalled_fight():
    """Runið sem féll í `tools/balance.py gate` (bylgja 5): I07 og I17 í herbergi 9."""
    from solhvorf.sim.harness import run_one
    line = run_one(7000, "slongva", "byrjandi", gating=True)
    assert line["violations"] == [] and line["watchdog"] == 0, line["violations"]
    assert line["invariants"] == 0
