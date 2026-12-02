"""V49 · Mannleg prófun: `--practice SPEC` (solhvorf/practice.py, sim/play.py).

Bútar sameiginlegu skránna (game.py: `Game.start_run` endurtekur æfingu og línan í
`Game._advance`; run_boss.py: sigurskjár í stað stiga) eru settir inn með monkeypatch í
`hooks` hér, nákvæmlega eins og bútarnir í skýrslu V49 gera, og virka eins eftir samsetningu
(umbúðirnar gera þá ekkert umfram bútana). `Game.play(after_boot)` þarf ekki bút:
`practice.play` fer gömlu leiðina ef `after_boot` vantar.

Vistun notandans er aldrei snert: heimamappan er undirmappa `SOLHVORF_HOME` prófanna
(build/test_home/<pid>, tests/conftest.py) eða `tmp_path`.
"""

import hashlib
import os
import shutil

import pytest

from solhvorf import content

content.ensure_loaded()

from solhvorf import practice as P                          # noqa: E402
from solhvorf.config import BOSSES, RUNES, WEAPONS          # noqa: E402
from solhvorf.core import playlog                           # noqa: E402

MAX_STEPS = 1500


# ── Bútarnir (sama hegðun og kóðabútar skýrslunnar) ──
@pytest.fixture
def hooks(monkeypatch):
    from solhvorf.game import Game
    from solhvorf.states.run_boss import BossHallMixin
    orig_start = Game.start_run
    orig_advance = Game._advance
    orig_finish = BossHallMixin._finish_boss_fight

    def start_run(self, *a, **k):
        practice = None if self.smoke else getattr(self, "practice", None)
        if practice is not None:
            return practice.restart(self)
        return orig_start(self, *a, **k)

    def _advance(self, frame_dt, events):
        steps = orig_advance(self, frame_dt, events)
        practice = getattr(self, "practice", None)
        if practice is not None and not self._minimized:
            practice.draw(self.screen, self.assets)
        return steps

    def _finish_boss_fight(self, boss):
        practice = getattr(self.game, "practice", None)
        if practice is not None and practice.boss_ends_run():
            ctx = self.ctx
            ctx.boss_fight = False
            ctx.bosses_defeated.append(boss.boss_id)
            self.boss = None
            self._pending_victory = True
            return
        return orig_finish(self, boss)

    monkeypatch.setattr(Game, "start_run", start_run)
    monkeypatch.setattr(Game, "_advance", _advance)
    monkeypatch.setattr(BossHallMixin, "_finish_boss_fight", _finish_boss_fight)
    yield


@pytest.fixture
def home(monkeypatch, request):
    """Heimamappa prófsins: <SOLHVORF_HOME prófanna>/v49_<próf>."""
    base = os.environ["SOLHVORF_HOME"]
    path = os.path.join(base, "v49_" + request.node.name.replace("[", "_").replace("]", ""))
    shutil.rmtree(path, ignore_errors=True)
    os.makedirs(path, exist_ok=True)
    monkeypatch.setenv("SOLHVORF_HOME", path)
    monkeypatch.delenv(playlog.ENV_NO_RECORD, raising=False)
    yield path
    shutil.rmtree(path, ignore_errors=True)


def _game(**kw):
    from solhvorf.game import Game
    kw.setdefault("audio", False)
    return Game(headless=True, save_path=None, **kw)


def _run(game):
    from solhvorf.states.run import RunState
    return next((s for s in reversed(game.stack.states) if isinstance(s, RunState)), None)


def _step_until(game, cond, steps=MAX_STEPS):
    for _ in range(steps):
        if cond():
            return True
        game.advance_logic([])
    return cond()


def _fight_started(game):
    run = _run(game)
    return run is not None and run.ctx.boss_fight and run.boss is not None


def _top_is(game, name):
    top = game.stack.top
    return top is not None and type(top).__name__ == name


def _sha1(path):
    with open(path, "rb") as fh:
        return hashlib.sha1(fh.read()).hexdigest()


# ── SPEC ──────────────────────────────────────────
def test_parse_spec_and_errors(capsys):
    s = P.parse_spec("boss=jolakottur")
    assert (s.boss, s.floor, s.weapon, s.runes, s.seed, s.fresh) == (
        "jolakottur", None, None, 0, None, False)
    assert s.start_floor() == 2 and s.has_run()
    s = P.parse_spec(" floor=1 , weapon=fotbitur,runes=3,seed=42 ")
    assert (s.floor, s.weapon, s.runes, s.seed) == (1, "fotbitur", 3, 42)
    assert s.text() == "floor=1,weapon=fotbitur,runes=3,seed=42"
    assert P.parse_spec(s.text()) == s
    s = P.parse_spec("fresh")
    assert s.fresh and not s.has_run()
    assert P.parse_spec("boss=ormur,floor=2").start_floor() == 2
    # hver Boss og hvert vopn í töflunum er tekið
    floors = {"natttroll": 1, "jolakottur": 2, "gryla": 3, "djakni": 1, "ormur": 2}
    for bid in BOSSES:
        assert P.parse_spec("boss=" + bid).start_floor() == floors[bid]
    for wid in WEAPONS:
        assert P.parse_spec("weapon=" + wid).weapon == wid
    assert P.parse_spec("runes=%d" % len(RUNES)).runes == len(RUNES)

    bad = ["", " , ", "bossi=gryla", "boss=", "boss", "boss=grylan", "floor=4", "floor=0",
           "floor=x", "weapon=sverd", "runes=-1", "runes=%d" % (len(RUNES) + 1), "seed=0",
           "seed=2147483648", "seed=abc", "fresh=1", "boss=gryla,boss=gryla",
           "boss=gryla,floor=1", "boss=djakni,floor=2"]
    for text in bad:
        with pytest.raises(P.SpecError) as exc:
            P.parse_spec(text)
        assert str(exc.value).startswith("--practice:"), text

    # main: skilaboð á stderr og 2, engin traceback (ekkert Game búið til)
    for argv in (["--practice", "bossi=gryla"], ["--practice"], ["--practice=floor=9"],
                 ["--practice", "fresh", "--hallo"], ["--practice", "--headless"]):
        assert P.main(argv) == 2, argv
        err = capsys.readouterr().err
        assert err.startswith("--practice:") and "Traceback" not in err, argv


def test_play_practice_bad_spec_exit_2(capsys):
    """`--play N --practice SPEC`: ógilt SPEC → 2 áður en nokkurt run byrjar."""
    from solhvorf.sim import play
    args = play.parse_args(["--play", "1", "--practice", "boss=jolakottur"])
    assert args.practice == "boss=jolakottur"
    assert play.parse_args(["--play", "1"]).practice is None
    assert play.main(["--play", "1", "--practice", "boss=enginn", "--jobs", "1"]) == 2
    assert "--practice:" in capsys.readouterr().err


# ── Boss-æfing ────────────────────────────────────
def test_boss_practice_starts_fight_in_real_hall():
    """Hver Boss í config.BOSSES: rétt hæð, rétti Bossinn í alvöru salnum, Sunna þar með
    fullt líf og lýsi, Bossar fyrri hæða taldir sigraðir; eftir innkomu er bardaginn í
    gangi."""
    from solhvorf.world import boss_select
    game = _game()
    try:
        for bid in BOSSES:
            pr = P.Practice("boss=%s,seed=4242" % bid).install(game)
            run = pr.restart(game)
            floor = P.boss_floor(bid)
            assert run.ctx.biome_index == floor
            assert run.floor_boss() == bid and run.hall_boss_id() == bid
            assert run.floor.boss_room is not None and run.in_boss_hall()
            prev = [boss_select.original(f) for f in range(1, floor)]
            assert all(b in run.ctx.bosses_defeated for b in prev)
            assert bid not in run.ctx.bosses_defeated
            player = run.player
            assert player.hp == player.max_hp
            assert player.lantern.oil == player.lantern.max_oil
            assert _step_until(game, lambda: _fight_started(game), 5), bid
            assert run.boss.boss_id == bid and run.in_boss_hall()
            assert player.hp == player.max_hp
            assert _step_until(game, lambda: run.boss.fsm.state != "intro"), bid
            assert run.ctx.boss_fight and run.boss is not None and run.boss.boss_id == bid
            assert run.boss.alive and not run.boss.dead
            assert game.run_mode == P.MODE_PRACTICE
    finally:
        game.close()


def test_runes_and_weapon_and_floor():
    """`floor=`, `weapon=` (keypt eða ekki) og `runes=N` (sama seed → sömu rúnir)."""
    game = _game()
    try:
        pr = P.Practice("floor=3,weapon=fotbitur,runes=3,seed=77").install(game)
        assert "fotbitur" not in game.save_data["meta"]["weapons_unlocked"]
        run = pr.restart(game)
        assert run.ctx.biome_index == 3 and run.ctx.weapon == "fotbitur"
        assert run.ctx.seed == 77
        first = list(run.ctx.rune_manager.ids)
        assert len(first) == 3
        assert not run.ctx.boss_fight and not run.in_boss_hall()
        run2 = pr.restart(game)
        assert run2 is not run and list(run2.ctx.rune_manager.ids) == first
    finally:
        game.close()


# ── Vistunin ──────────────────────────────────────
def test_nothing_written_to_save(home, hooks):
    """Vistun í heimamöppu prófsins: lesin (silfrið), en skráin og mappan óbreyttar eftir
    æfingu með dauða, endurtekningu, sigri og lokun."""
    from solhvorf.core import paths
    from solhvorf.meta.save import SaveManager, default_save
    path = paths.save_file()
    data = default_save()
    data["meta"]["silver"] = 77
    data["meta"]["garments"]["vettlingar"] = 1
    assert SaveManager(path).save(data)
    before = _sha1(path)
    listing = sorted(os.listdir(home))

    spec = P.parse_spec("boss=natttroll")
    game = P.make_game(spec, headless=True, audio=False)
    assert game.saves.path is None
    assert game.save_data["meta"]["silver"] == 77
    pr = P.Practice(spec).install(game)
    run = pr.restart(game)
    assert _step_until(game, lambda: _fight_started(game))
    run.player.die()
    assert _step_until(game, lambda: _top_is(game, "GameOverState"))
    game.stack.top._again()                 # „Aftur út í nóttina“ → sama æfing
    run = _run(game)
    assert _step_until(game, lambda: _fight_started(game))
    run._debug_kill_all()
    assert _step_until(game, lambda: _top_is(game, "VictoryState"))
    game.events.flush()
    game.close()
    assert _sha1(path) == before
    assert sorted(os.listdir(home)) == listing


def test_read_user_save_writes_nothing(tmp_path):
    """read_user_save les eldri útgáfu og skemmda skrá án þess að skrifa (engin afrit)."""
    import json
    from solhvorf.meta.save import default_save
    old = tmp_path / "save.json"
    data = default_save()
    data["version"] = 1
    data["meta"]["silver"] = 5
    old.write_text(json.dumps(data), encoding="utf-8")
    bad = tmp_path / "bad.json"
    bad.write_text("{ekki json", encoding="utf-8")
    listing = sorted(os.listdir(tmp_path))
    got = P.read_user_save(str(old))
    assert got["version"] == 2 and got["meta"]["silver"] == 5
    assert P.read_user_save(str(bad))["meta"]["silver"] == 0
    assert P.read_user_save(str(tmp_path / "vantar.json"))["meta"]["silver"] == 0
    assert sorted(os.listdir(tmp_path)) == listing


# ── Endurtekning og sigur ─────────────────────────
def test_death_restarts_same_practice(hooks):
    game = _game()
    try:
        pr = P.Practice("boss=jolakottur,weapon=sax").install(game)
        run = pr.restart(game)
        seed = run.ctx.seed
        assert _step_until(game, lambda: _fight_started(game))
        run.player.die()
        assert _step_until(game, lambda: _top_is(game, "GameOverState"))
        game.stack.top._again()
        run2 = _run(game)
        assert run2 is not None and run2 is not run
        assert (run2.ctx.seed, run2.ctx.biome_index, run2.ctx.weapon) == (seed, 2, "sax")
        assert run2.floor_boss() == "jolakottur" and run2.in_boss_hall()
        assert not run2.player.dead and run2.player.hp == run2.player.max_hp
        assert _step_until(game, lambda: _fight_started(game))
        assert run2.boss.boss_id == "jolakottur"
        assert pr.runs == 2
        # pásan → „Hætta í runi“ → baðstofan → dyrnar: sama æfing (Game.start_run)
        game.start_run()
        run3 = _run(game)
        assert run3.ctx.seed == seed and run3.floor_boss() == "jolakottur"
    finally:
        game.close()


@pytest.mark.parametrize("bid", ["natttroll", "ormur"])
def test_boss_defeat_opens_victory_not_stairs(hooks, bid):
    from solhvorf.entities.props import Stairs
    game = _game()
    try:
        pr = P.Practice("boss=" + bid).install(game)
        run = pr.restart(game)
        assert _step_until(game, lambda: _fight_started(game))
        assert _step_until(game, lambda: run.boss.fsm.state != "intro")
        run._debug_kill_all()
        assert _step_until(game, lambda: _top_is(game, "VictoryState"))
        assert not any(isinstance(p, Stairs) for p in run.props)
        assert bid in run.ctx.bosses_defeated
        game.stack.top._again()             # „Aftur“ á sigurskjánum: sama æfing
        again = _run(game)
        assert again is not run and again.floor_boss() == bid and again.in_boss_hall()
    finally:
        game.close()


@pytest.mark.parametrize("with_practice", [False, True])
def test_without_practice_nothing_changes(hooks, with_practice):
    """Án æfingar (og í `fresh` einu sér, venjulegu fyrsta runi): Game.start_run og fall
    Bossins eins og áður (stigi, rúnaval)."""
    from solhvorf.entities.props import Stairs
    game = _game()
    try:
        assert getattr(game, "practice", None) is None
        if with_practice:
            P.Practice("fresh").install(game)
            game.start_run()
            assert game.run_mode == P.MODE_PRACTICE
        else:
            game.start_run(seed=4242)
            assert game.run_mode == "seed"
        run = _run(game)
        assert run.ctx.biome_index == 1
        run._debug_boss()
        assert _step_until(game, lambda: _fight_started(game))
        run._debug_kill_all()
        assert _step_until(game, lambda: any(isinstance(p, Stairs) and p.alive
                                             for p in run.props))
        assert not _top_is(game, "VictoryState")
    finally:
        game.close()


# ── fresh ─────────────────────────────────────────
def test_fresh_is_default_save_with_gating(home):
    from solhvorf.core import paths
    from solhvorf.meta.save import SaveManager, default_save
    from solhvorf.states import intro
    path = paths.save_file()
    data = default_save()
    data["meta"]["silver"] = 500
    data["stats"]["runs_started"] = 9
    assert SaveManager(path).save(data)
    before = _sha1(path)
    spec = P.parse_spec("fresh")
    game = P.make_game(spec, headless=True, audio=False)
    try:
        assert game.gating is True and game.unlocks.gating
        assert game.saves.path is None
        fresh = default_save()
        assert game.save_data["meta"] == fresh["meta"]
        assert game.save_data["stats"]["runs_started"] == 0
        assert intro.should_play(game)       # upphafsatriðið eins og hjá nýjum leikmanni
        pr = P.Practice(spec).install(game)
        assert pr.after_boot() is None       # BootState fer sína leið (atriðið, valmyndin)
        assert pr.seed is None
        run = pr.restart(game)
        assert run.ctx.biome_index == 1 and game.run_mode == P.MODE_PRACTICE
        assert run.ctx.weapon == "atgeir"
    finally:
        game.close()
    assert _sha1(path) == before


def test_play_after_boot_goes_to_practice(hooks):
    """practice.play: BootState → æfingin (Game.play(after_boot) eða on_done án bútsins)."""
    from solhvorf.game import Game

    class Clock:
        def tick(self, fps=0):
            return 1000.0 / 60.0

        def get_fps(self):
            return 60.0

    game = _game()
    game.clock = Clock()
    pr = P.Practice("boss=gryla").install(game)
    seen = []
    orig = game.step_frame

    def step(frame_dt, events):
        seen.append(type(game.stack.top).__name__)
        if len(seen) > 400:
            game.running = False
        return orig(frame_dt, events)

    game.step_frame = step
    assert P.play(game, pr) == 0
    assert "BootState" in seen and "RunState" in seen and "MainMenuState" not in seen
    assert isinstance(game, Game)


# ── runs.jsonl ────────────────────────────────────
def test_practice_marked_in_runs_jsonl(home, hooks):
    game = _game(record=True)
    rec = playlog.attach(game)
    assert rec is not None
    try:
        pr = P.Practice("boss=natttroll,seed=9").install(game)
        run = pr.restart(game)
        assert _step_until(game, lambda: _fight_started(game))
        run.player.die()
        assert _step_until(game, lambda: _top_is(game, "GameOverState"))
        game.events.flush()
        lines = playlog.read_lines(rec.path)
        assert lines and lines[-1]["mode"] == P.MODE_PRACTICE
        assert os.path.dirname(rec.path).startswith(home)
        assert game.save_data["run_history"][-1].get("mode") == P.MODE_PRACTICE
    finally:
        rec.close()
        game.close()


# ── Línan efst á skjánum ──────────────────────────
def test_banner_line_cached_and_clear_of_hud(hooks):
    import pygame
    from solhvorf import strings
    from solhvorf.ui import layout
    assert P.banner_text() == "Æfing · ekkert vistast"
    assert strings.PRACTICE["banner"] == "Æfing · ekkert vistast"
    game = _game()
    try:
        pr = P.Practice("boss=natttroll").install(game)
        pr.restart(game)
        img = pr.banner(game.assets)
        assert pr.banner(game.assets) is img
        rect = pr.banner_rect(game.assets)
        assert rect.top >= 0 and rect.bottom <= 20 and rect.x % 2 == 0
        assert rect.centerx in (639, 640, 641)
        for name, spec in layout.HUD.items():
            if isinstance(spec, dict) and "rect" in spec:
                assert not rect.colliderect(pygame.Rect(spec["rect"])), name
        h = layout.HUD["hearts"]
        hearts = pygame.Rect(h["pos"], (h["size"][0] * h["max"], h["size"][1]))
        assert not rect.colliderect(hearts)
        game.step_frame(1 / 60, [])
        shot = game.screen.subsurface(rect).copy()
        assert pygame.image.tobytes(shot, "RGB") == pygame.image.tobytes(img, "RGB")
    finally:
        game.close()


def test_pack_registers_texts():
    from solhvorf import config, strings
    assert "play_practice" in strings.CLI
    assert config.PRACTICE_UI["top"] == 0


# ── Samsetning bylgju 10 (X41): endurspilun og eftirmálinn ──
def test_practice_replay_matches(home):
    """Upptaka `boss=`-æfingar (Game í „glugga“, step_frame, inntak smoke-botsins) endurspilast
    nákvæmlega (`replay.Player.setup` setur æfinguna upp eins: salurinn, fullt líf og lýsi,
    sigurskjár eftir Boss): sama úrslit og sama events_sha1. Heimamappan er prófsins."""
    from solhvorf.core import replay
    from solhvorf.smoke import SmokeBot
    game = _game(record=True)
    rec = replay.attach(game)
    assert rec is not None
    seen = {"fight": False}
    try:
        pr = P.Practice("boss=djakni,runes=2,seed=4711").install(game)
        pr.restart(game)
        bot = SmokeBot(4711)
        for i in range(1500):
            top = game.stack.top
            overlay = top is not None and (getattr(top, "is_overlay", False)
                                           or getattr(top, "panel", None) is not None)
            game.step_frame(1 / 60, list(bot.events(i, overlay=overlay)))
            seen["fight"] = seen["fight"] or _fight_started(game)
            if not rec.active:
                break
    finally:
        game.close()
    assert seen["fight"], "Bossbardaginn hófst aldrei í upptökunni"
    assert rec.written, "engin upptaka"
    path = rec.written[-1]
    assert os.path.dirname(path).startswith(home)
    data = replay.read(path)
    assert data["mode"] == P.MODE_PRACTICE
    assert data["run"]["practice"] == "boss=djakni,runes=2,seed=4711"
    player = replay.Player(data, headless=True).setup()
    run = player.run
    try:
        assert run.in_boss_hall() and run.floor_boss() == "djakni"
        assert len(run.ctx.rune_manager.ids) == 2
        assert run.player.hp == run.player.max_hp
        player.play()
    finally:
        player.finish()
    assert player.error is None
    assert (player.result, player.sha) == (data["result"], data["events_sha1"])


def test_practice_victory_skips_epilogue(hooks):
    """Sigur í æfingu með hliðin á og vistun án sigurs: „Í baðstofuna“ fer beint í
    baðstofuna (ekki eftirmálann V36) og ekkert er skráð í söguna (story.endings)."""
    from solhvorf.meta import story
    game = _game(gating=True)
    try:
        assert story.endings_of(game.save_data) == []
        pr = P.Practice("boss=natttroll").install(game)
        run = pr.restart(game)
        assert _step_until(game, lambda: _fight_started(game))
        assert _step_until(game, lambda: run.boss.fsm.state != "intro")
        run._debug_kill_all()
        assert _step_until(game, lambda: _top_is(game, "VictoryState"))
        victory = game.stack.top
        game.events.flush()
        assert story.epilogue_variant(game.save_data) == story.ENDING_SOL  # án æfingar: eftirmáli
        assert victory.epilogue_variant() is None
        victory._to_hub()
        assert _step_until(game, lambda: not _top_is(game, "VictoryState"), steps=120)
        assert not _top_is(game, "EpilogueState")
        assert any(type(s).__name__ == "HubState" for s in game.stack.states)
        assert story.endings_of(game.save_data) == []
    finally:
        game.close()
