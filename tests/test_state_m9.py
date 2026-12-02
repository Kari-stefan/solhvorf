"""M9 í leiknum: hljóð, afrek, tölfræði, festing í dyrum, benchmark og yfirlög (úr test_state_stack.py)."""

import pytest

pytest.register_assert_rewrite("_state_helpers")

from _state_helpers import *  # noqa: E402,F401,F403


# ── M9-1: hljóð í Game, BootState, FEEL og valmyndum ─────────────

def test_m9_game_audio_flags():
    from solhvorf.audio.audio import AudioManager
    from solhvorf.game import Game
    g = Game(headless=True)
    assert isinstance(g.audio, AudioManager) and g.audio.enabled is False
    g2 = Game(headless=True, audio=True)
    assert g2.audio.enabled is True
    assert pygame.mixer.get_init() == EXPECTED["mixer_format"]
    g3 = Game(headless=True, audio=False)
    assert g3.audio.enabled is False


def test_m9_boot_progress_and_main_menu(game):
    from solhvorf.sprites import SPRITES
    from solhvorf.states.main_menu import MainMenuState
    boot = _m9_boot(game)
    assert boot.progress == 0.0 and not boot.done
    assert len(boot.items) == len(SPRITES)              # null-hamur: engin hljóð
    seen = []
    while not boot.done:
        game.step_frame(FIXED_DT, [])
        seen.append(boot.progress)
    assert seen == sorted(seen) and seen[-1] == 1.0
    assert len(seen) == len(SPRITES)                    # eitt atriði í hverju update
    assert isinstance(game.stack.top, MainMenuState)
    assert boot.sound_build_s == 0.0 and game.audio.sounds == {}


def test_m9_boot_builds_33_sounds_under_3_s():
    from solhvorf.audio import sounds
    from solhvorf.sprites import SPRITES
    from solhvorf.states.main_menu import MainMenuState
    game = _m9_audio_game(load=False)
    sounds.clear_cache()
    boot = _m9_boot(game)
    assert len(boot.items) == len(SPRITES) + EXPECTED["sounds"] + EXPECTED["loops"]
    _m9_run_boot(game, boot)
    assert boot.done and isinstance(game.stack.top, MainMenuState)
    assert len(game.audio.sounds) == EXPECTED["sounds"] + EXPECTED["loops"]
    assert 0.0 < boot.sound_build_s < 3.0
    game.audio.stop()


def test_m9_boot_on_done_and_no_input(game):
    from solhvorf.states.boot import BootState
    done = []
    boot = BootState(game)
    game.stack.switch(boot, on_done=lambda: done.append(True))
    tap(game, "return")
    tap(game, "escape")
    _m9_run_boot(game, boot)
    assert done == [True] and game.stack.top is boot


def test_m9_boot_bar_drawn_and_fills(game):
    from solhvorf.config import COLORS, UI
    boot = _m9_boot(game)
    surf = pygame.Surface(WINDOW)
    boot.draw(surf, 0.0)
    x, y, w, h = 400, 400, 480, 12
    panel, line, fill = (pygame.Color(UI["panel"]), pygame.Color(UI["line"]),
                         pygame.Color(COLORS["focus"]))
    assert surf.get_at((x, y)) == line and surf.get_at((x + w - 1, y + h - 1)) == line
    assert surf.get_at((x + w, y + h // 2)) != line       # stikan er 480 × 12
    assert surf.get_at((x + w // 2, y + h)) != line
    assert surf.get_at((x + 10, y + h // 2)) == panel
    half = len(boot.items) // 2
    for _ in range(half):
        game.step_frame(FIXED_DT, [])
    assert 0.4 < boot.progress < 0.6
    boot.draw(surf, 0.0)
    assert surf.get_at((x + 10, y + h // 2)) == fill
    assert surf.get_at((x + int(w * 0.3), y + h // 2)) == fill
    assert surf.get_at((x + int(w * 0.9), y + h // 2)) == panel


def test_m9_run_uses_boot_first(monkeypatch):
    """Game.run() án smoke: BootState fyrst (lykkjan stöðvuð strax)."""
    from solhvorf.game import Game
    from solhvorf.states.boot import BootState
    game = Game(headless=True)
    seen = []

    def step(frame_dt, events):
        seen.append(type(game.stack.top).__name__)
        game.running = False

    monkeypatch.setattr(game, "step_frame", step)
    class _Clock:
        def tick(self, *_):
            return 16

        def get_fps(self):
            return 60.0

    monkeypatch.setattr(game, "clock", _Clock())
    assert game.run() == 0
    assert seen == [BootState.__name__]


# ── FEEL: hvert hljóð einu sinni per atburð ──
def test_m9_feel_melee_hit_plays_hit_once(m9_run_game):
    run, d = _draugur_ahead(m9_run_game)
    calls = _m9_record_play(m9_run_game)
    m9_run_game.step_frame(FIXED_DT, [_mouse(pygame.MOUSEBUTTONDOWN, 1, _screen_of(run, d.pos))])
    assert d.hp == 12
    assert calls.count("hit") == 1
    assert "swing_atgeir" in calls          # v3 · V22: sjálfgefna vopnið fær eigin sveiflu
    assert m9_run_game.audio.counts.get("hit") == 1


def test_m9_feel_crit_enemy_die_dash_flare_ignite(m9_run_game):
    _m9_unlock_all(m9_run_game)
    run = m9_run_game.stack.top
    calls = _m9_record_play(m9_run_game)
    bus = m9_run_game.events
    run.player.take_damage(1, "lava")
    bus.flush()
    assert calls.count("player_hurt") == 1
    calls.clear()
    run.player.iframes_ms = 0.0
    bus.emit("damage_dealt", amount=24, crit=True, source=run.player,
             pos=Vector2(run.player.pos), target=None)
    bus.flush()
    assert calls == ["crit"]
    calls.clear()
    bus.emit("enemy_killed", enemy_id="draugur", elite=False, pos=Vector2(run.player.pos))
    bus.flush()
    assert calls == ["die_spirit"]          # V37: Draugur er andi (dauðahljóð eftir flokki)
    calls.clear()
    bus.emit("enemy_killed", enemy_id="draugur", elite=True, pos=Vector2(run.player.pos))
    bus.flush()
    assert calls == ["explosion"]
    calls.clear()
    run.player.move_input = Vector2(1, 0)
    assert run.player.dash()
    bus.flush()
    assert calls == ["dash"]
    calls.clear()
    run.player.lantern.oil = 100.0
    assert run.player.flare()
    bus.flush()
    assert calls.count("flare") == 1
    calls.clear()
    b = run.braziers[0]
    bus.emit("brazier_changed", pos=Vector2(b.pos), lit=True)
    bus.flush()
    assert calls == ["ignite"]
    calls.clear()
    bus.emit("brazier_changed", pos=Vector2(b.pos), lit=False)
    bus.flush()
    assert calls == ["snuff"]


def test_m9_feel_boss_phase_petrify_boss_die(m9_run_game):
    _m9_unlock_all(m9_run_game)
    calls = _m9_record_play(m9_run_game)
    bus = m9_run_game.events
    bus.emit("boss_phase", boss_id="natttroll", phase=2)
    bus.flush()
    assert calls == ["boss_phase"]
    calls.clear()
    bus.emit("daybreak", boss_id="natttroll")
    bus.flush()
    assert calls == ["petrify"]
    calls.clear()
    bus.emit("boss_defeated", boss_id="natttroll", no_hit=False, oil_left=10)
    bus.flush()
    assert calls == ["boss_die"]


def test_m9_feel_without_audio_still_works(run_game):
    """Null-hamur: FEEL virkar óbreytt og ekkert kastar."""
    run = run_game.stack.top
    run.hit_stop_ms = 0.0
    run.player.lantern.oil = 100.0
    assert run.player.flare()
    run_game.events.flush()
    assert run.hit_stop_ms == 60
    assert run_game.audio.counts == {}


def test_m9_telegraph_event_on_draugur_windup(run_game):
    run, d = _draugur_ahead(run_game)
    log = _record(run_game, "telegraph")
    n = 0
    while d.fsm.state != "windup" and n < 300:
        d.pos = run.player.pos + Vector2(14, 0)
        d.prev_pos = Vector2(d.pos)
        run_game.step_frame(FIXED_DT, [])
        n += 1
    assert d.fsm.state == "windup"
    run_game.events.flush()
    # v3 · V45: gögnin bera líka pos, stöðu verunnar (viðvörun hefur átt)
    hits = [data for name, data in log if data.get("source_id") == "draugur"]
    assert hits and all(set(h) == {"source_id", "pos"} for h in hits)
    assert hits[-1]["pos"] == d.pos


def test_m9_telegraph_event_on_boss_telegraph(run_game):
    run = run_game.stack.top
    boss = run.spawn_boss("natttroll", run.player.pos + Vector2(60, 0))
    log = _record(run_game, "telegraph")
    boss.pattern = boss.choose_pattern()
    boss.fsm.set_state("telegraph")
    run_game.events.flush()
    # v3 · V45: gögnin bera líka pos, stöðu Bossins
    assert [(name, data["source_id"]) for name, data in log] == [("telegraph", "natttroll")]
    assert set(log[0][1]) == {"source_id", "pos"} and log[0][1]["pos"] == boss.pos


def test_m9_shadow_appeared_event(run_game):
    from solhvorf.config import LAMP
    run = run_game.stack.top
    log = _record(run_game, "shadow_appeared")
    run.player.lantern.spend(run.player.lantern.oil, "debug")
    run_game.step_frame(FIXED_DT, [])
    assert run._shadow_ms is not None
    run._shadow_ms = LAMP["shadow_delay_ms"] - 1.0
    run_game.step_frame(FIXED_DT, [])
    run_game.step_frame(FIXED_DT, [])
    assert run.shadow is not None
    assert len(log) == 1


def test_m9_shadow_plays_shadow_sound(m9_run_game):
    m9_run_game.events.emit("shadow_appeared")
    m9_run_game.events.flush()
    assert m9_run_game.audio.counts.get("shadow") == 1


# ── Valmyndir ──
def test_m9_menu_sounds_move_select_back():
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.settings import SettingsState
    game = _m9_audio_game()
    game.stack.switch(MainMenuState(game))
    counts = game.audio.counts
    tap(game, "s")
    assert counts.get("ui_move") == 1
    tap(game, "s")                      # M9-2: Stillingar eru 4. hnappurinn
    tap(game, "s")
    tap(game, "return")
    assert isinstance(game.stack.top, SettingsState)
    assert counts.get("ui_select") == 1
    _steps(game, 3)
    tap(game, "escape")
    assert isinstance(game.stack.top, MainMenuState)
    assert counts.get("ui_back") == 1
    game.audio.stop()


def test_m9_menu_and_hub_have_no_music(m9_run_game):
    from solhvorf.states.hub import HubState
    audio = m9_run_game.audio
    m9_run_game.events.flush()
    assert audio.music == "drone_hraun"                 # floor_entered 1. hæðar
    m9_run_game.stack.switch(HubState(m9_run_game))
    assert audio.music is None
    # v3 · V15 (S11): baðstofan fær tónlist; bíður samsetningar (hub.py: set_track)
    assert audio.track == "badstofa"


def test_m9_pause_esc_plays_ui_back(m9_run_game):
    from solhvorf.states.pause import PauseState
    tap(m9_run_game, "escape")
    assert isinstance(m9_run_game.stack.top, PauseState)
    _steps(m9_run_game, 3)
    tap(m9_run_game, "s")
    assert m9_run_game.audio.counts.get("ui_move") == 1
    tap(m9_run_game, "escape")
    # v3 · V22: pásan lokast með pause_out (PauseState.exit) í stað ui_back á Esc
    assert m9_run_game.audio.counts.get("pause_out") == 1


def test_m9_settings_master_slider_changes_volume_now():
    from solhvorf.states.main_menu import MainMenuState
    game = _m9_audio_game()
    game.stack.switch(MainMenuState(game))
    for _ in range(3):                  # M9-2: Stillingar eru 4. hnappurinn
        tap(game, "s")
    tap(game, "return")
    settings = game.stack.top
    assert settings.keys[settings.focus] == "master_volume"
    assert game.audio.play("shadow")
    ch = game.audio.last_channel
    s = game.settings
    assert ch.get_volume() == pytest.approx(s["sfx_volume"] * s["master_volume"], abs=0.02)
    before = s["master_volume"]
    tap(game, "a")
    assert s["master_volume"] == pytest.approx(before - 0.05)
    assert ch.get_volume() == pytest.approx(s["sfx_volume"] * s["master_volume"], abs=0.02)
    game.audio.stop()


def test_m9_m_key_mutes(m9_run_game):
    audio = m9_run_game.audio
    m9_run_game.events.flush()
    for _ in range(40):
        m9_run_game.step_frame(FIXED_DT, [])
    music = pygame.mixer.Channel(0)
    assert music.get_volume() > 0.1
    tap(m9_run_game, "m")
    assert m9_run_game.settings["muted"] is True
    assert music.get_volume() == pytest.approx(0.0, abs=0.01)
    assert audio.play("hit") is False
    tap(m9_run_game, "m")
    assert m9_run_game.settings["muted"] is False
    assert audio.play("hit") is True


# ── Smoke með hljóði ──
def test_m9_smoke_with_audio_plays_sounds():
    from solhvorf import strings
    from solhvorf.game import Game
    game = Game(headless=True, audio=True)
    assert game.run(smoke_steps=1500) == 0
    assert len(game.audio.sounds) == EXPECTED["sounds"] + EXPECTED["loops"]
    assert sum(game.audio.counts.values()) > 0
    n = EXPECTED["sounds"] + EXPECTED["loops"]
    assert strings.SMOKE_REPORT["sounds_loaded"].format(n=n) in game.smoke_report_lines()


def test_m9_smoke_when_mixer_fails(monkeypatch):
    from solhvorf import strings
    from solhvorf.game import Game

    def boom(*a, **k):
        raise pygame.error("ekkert hljóðkort")
    monkeypatch.setattr(pygame.mixer, "get_init", lambda: None)
    monkeypatch.setattr(pygame.mixer, "quit", lambda: None)
    monkeypatch.setattr(pygame.mixer, "init", boom)
    game = Game(headless=True, audio=True)
    assert game.audio.enabled is False
    assert game.run(smoke_steps=1500) == 0
    assert game.audio.enabled is False and game.audio.counts == {}
    assert strings.SMOKE_REPORT["sounds_loaded"].format(n=0) in game.smoke_report_lines()


# ── M9-2: achievements, tölfræði, toast og skjáirnir ─────────────

def test_m92_game_has_managers_headless():
    from solhvorf.game import Game
    from solhvorf.meta.achievements import AchievementManager
    from solhvorf.meta.stats import StatsTracker
    game = Game(headless=True)
    assert isinstance(game.achievements, AchievementManager)
    assert isinstance(game.stats, StatsTracker)
    assert game.stats.stats is game.save_data["stats"]
    assert game.toasts == []


def test_m92_real_run_brazier_unlocks_first_light_and_sound():
    game = _m9_audio_game()
    calls = _m9_record_play(game)
    run = _m92_run(game)
    assert game.save_data["stats"]["runs_started"] == 1
    run.braziers[0].ignite()
    _steps(game, 1)
    assert game.achievements.unlocked("first_light")
    assert game.toasts == ["first_light"]
    assert "sting_afrek" in calls          # ── V30 ── (var "rune")
    assert game.save_data["stats"]["braziers_lit"] == 1
    game.audio.stop()


def test_m92_real_death_adds_history_entry(game):
    run = _m92_run(game)
    _m92_die(game, run, "lava")
    h = game.stats.history
    assert len(h) == 1
    assert h[0]["result"] == "death" and h[0]["killed_by"] == "lava"
    assert h[0]["seed"] == WORLD["fallback_seed"] and h[0]["weapon"] == "atgeir"
    assert game.save_data["stats"]["deaths_by_source"] == {"lava": 1}


def test_m92_run_ended_saved_to_disk_with_stats(tmp_path):
    path = tmp_path / "save" / "save.json"
    game = _m8_game(path)
    run = _m92_run(game)
    _m92_die(game, run, "lava")
    disk = _disk(path)
    assert len(disk["run_history"]) == 1
    assert disk["run_history"][0]["result"] == "death"
    assert disk["stats"]["runs_started"] == 1
    assert disk["stats"]["deaths_by_source"] == {"lava": 1}


def test_m92_unlock_saved_immediately_and_survives_restart(tmp_path):
    from solhvorf.game import Game
    path = tmp_path / "save.json"
    game = _m8_game(path)
    game.events.emit("brazier_changed", pos=(0, 0), lit=True)
    game.events.flush()
    entry = _disk(path)["achievements"]["first_light"]
    assert entry["unlocked"] is True and entry["date"]
    game2 = Game(headless=True, save_path=path)
    assert game2.achievements.unlocked("first_light")
    assert game2.achievements.count() == 1


def test_m92_purchase_unlock_saved(tmp_path):
    from solhvorf.config import GARMENTS
    path = tmp_path / "save.json"
    game = _m8_game(path, silver=100000)
    for gid, cfg in GARMENTS.items():
        for _ in cfg["costs"]:
            assert game.meta.buy_garment(gid)
            game.events.flush()
    disk = _disk(path)
    assert disk["achievements"]["knitting"]["unlocked"] is True
    assert disk["achievements"]["knitting"]["progress"] == 17


def test_m92_toast_lasts_3000_ms_and_draws_on_top(menu_game):
    from solhvorf.config import UI
    _m92_unlock(menu_game, "first_light")
    assert menu_game.toasts == ["first_light"]
    step = 1 / 60
    frames = 0
    while frames * step * 1000 < 500:
        menu_game.step_frame(step, [])
        frames += 1
    # Rammi (440, 20, 400 × 56) í ok-lit; bakgrunnur panel.
    assert _m92_pixel(menu_game, (440, 48)) == _rgb_of(UI["ok"])
    assert _m92_pixel(menu_game, (839, 48)) == _rgb_of(UI["ok"])
    assert _m92_pixel(menu_game, (640, 20)) == _rgb_of(UI["ok"])
    assert _m92_pixel(menu_game, (640, 75)) == _rgb_of(UI["ok"])
    assert _m92_pixel(menu_game, (445, 70)) == _rgb_of(UI["panel"])
    while menu_game.toasts:
        menu_game.step_frame(step, [])
        frames += 1
        assert frames < 400
    assert frames * step * 1000 == pytest.approx(3000, abs=2 * step * 1000)
    menu_game.step_frame(step, [])
    assert _m92_pixel(menu_game, (440, 48)) != _rgb_of(UI["ok"])


def test_m92_two_toasts_in_sequence_6000_ms(menu_game):
    _m92_unlock(menu_game, "first_light", "daybreak")
    assert menu_game.toasts == ["first_light", "daybreak"]
    for _ in range(170):                       # 170 × 1/60 s ≈ 2833 ms
        menu_game.step_frame(1 / 60, [])
    assert menu_game.toasts[0] == "first_light"
    for _ in range(20):
        menu_game.step_frame(1 / 60, [])
    assert menu_game.toasts == ["daybreak"]
    for _ in range(170):
        menu_game.step_frame(1 / 60, [])
    assert menu_game.toasts == ["daybreak"]
    for _ in range(20):
        menu_game.step_frame(1 / 60, [])
    assert menu_game.toasts == []


def test_m92_toast_in_hub_and_during_pause(game):
    from solhvorf.config import UI
    from solhvorf.states.hub import HubState
    from solhvorf.states.pause import PauseState
    game.stack.switch(HubState(game))
    _m92_unlock(game, "dancer")
    for _ in range(20):
        game.step_frame(1 / 60, [])
    assert _m92_pixel(game, (440, 48)) == _rgb_of(UI["ok"])
    game.toasts.clear()
    run = _m92_run(game)
    tap(game, "escape")
    assert isinstance(game.stack.top, PauseState)
    _m92_unlock(game, "master")
    for _ in range(20):
        game.step_frame(1 / 60, [])
    assert _m92_pixel(game, (440, 48)) == _rgb_of(UI["ok"])
    for _ in range(200):                       # tíminn líður í pásu
        game.step_frame(1 / 60, [])
    assert game.toasts == []
    assert isinstance(game.stack.top, PauseState) and run is game.stack.states[0]


def test_m92_draw_toast_slide_and_fade():
    from solhvorf.ui.hud import toast_alpha, toast_offset
    assert toast_offset(0) < -50 and toast_offset(100) < 0 and toast_offset(200) == 0
    assert toast_alpha(0) == 255 and toast_alpha(2700) == 255
    assert 0 < toast_alpha(2850) < 255 and toast_alpha(3000) == 0


def test_m92_menu_opens_achievements_and_stats_overlays(menu_game):
    from solhvorf.states.achievements import AchievementsState
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.stats import StatsState
    menu = menu_game.stack.top
    tap(menu_game, "s")
    tap(menu_game, "return")
    assert isinstance(menu_game.stack.top, AchievementsState)
    assert len(menu_game.stack) == 2 and menu_game.stack.top.is_overlay
    _steps(menu_game, 2)
    tap(menu_game, "escape")
    assert len(menu_game.stack) == 1 and menu_game.stack.top is menu
    tap(menu_game, "s")
    tap(menu_game, "return")
    assert isinstance(menu_game.stack.top, StatsState) and len(menu_game.stack) == 2
    _steps(menu_game, 2)
    tap(menu_game, "escape")
    assert isinstance(menu_game.stack.top, MainMenuState) and len(menu_game.stack) == 1


def test_m92_achievements_screen_empty_and_full(game):
    from solhvorf.meta.achievements import ACHIEVEMENTS
    from solhvorf.states.achievements import AchievementsState, card_rect
    from solhvorf.states.main_menu import MainMenuState
    game.stack.switch(MainMenuState(game))
    state = AchievementsState(game)
    game.stack.push(state)
    _steps(game, 2)
    assert _m92_card_text_inside(game, state)
    assert state.footer("first_light") == ""
    assert state.footer("dancer") == "0 / 100"
    assert card_rect(5).topleft == (240 + 203, 150 + 106)
    assert card_rect(15).bottomright == (240 + 3 * 203 + 190, 150 + 3 * 106 + 96)
    # Full vistun: öll opin, dagsetning neðst.
    _m92_full_save(game)
    _steps(game, 2)
    assert game.achievements.count() == len(ACHIEVEMENTS) == EXPECTED["achievements"]
    assert state.footer("dancer") == "21.12.2026"
    assert _m92_card_text_inside(game, state)
    game.save_data["achievements"]["thief_caught"].update(unlocked=False, progress=3)
    assert state.footer("thief_caught") == "3 / 10"
    assert _m92_card_text_inside(game, state)
    _steps(game, 1)


def test_m92_wrap_text_ellipsis_stays_inside():
    from solhvorf.render.assets import AssetFactory
    from solhvorf.states.achievements import fit_text, wrap_text
    font = AssetFactory().font(16)
    text = "Dreptu 10 tilbera eða Kertasníka sem eru með stolið lýsi (samtals). " * 3
    lines = wrap_text(font, text, 120, 2)
    assert len(lines) == 2 and lines[-1].endswith("…")
    assert all(font.size(line)[0] <= 120 for line in lines)
    assert fit_text(font, "abc", 500) == "abc"
    assert font.size(fit_text(font, "x" * 200, 50))[0] <= 50


def test_m92_stats_screen_empty_full_and_scroll(game):
    from solhvorf.states.main_menu import MainMenuState
    from solhvorf.states.stats import STAT_KEYS, StatsState
    from solhvorf.ui import layout
    game.stack.switch(MainMenuState(game))
    state = StatsState(game)
    game.stack.push(state)
    _steps(game, 2)
    assert len(STAT_KEYS) == EXPECTED["stat_keys"]
    assert state.history_rows() == []
    lines = state.stat_lines()
    assert len(lines) == EXPECTED["stat_keys"]
    assert dict(lines)["Besti sigurtími"] == "–"
    assert dict(lines)["Lengst náð"] == "–"
    assert dict(lines)["Spilatími"] == "0:00:00"
    tap(game, "s")
    assert state.scroll == 0
    _m92_full_save(game)
    _steps(game, 2)
    lines = dict(state.stat_lines())
    assert lines["Spilatími"] == "34:17:36"
    assert lines["Besti sigurtími"] == "12:34"
    assert lines["Lengst náð"] == "Grýluhellir"
    assert lines["Bosses sigraðir (per Boss)"].startswith("Nátttröllið 30 · ")
    assert lines["Runs per vopn"].startswith("Atgeir 50 · Sax 30")
    # Ekkert fer út fyrir vinstri dálkinn.
    spec = layout.STATS["left"]
    font = game.assets.font(spec["size"])
    width = spec["x"][1] - spec["x"][0]
    for label, value in state.stat_lines():
        assert font.size(label)[0] + spec["gap"] + font.size(value)[0] <= width
    vis = state.visible_rows()
    assert 0 < vis < 20
    assert state.max_scroll() == 20 - vis
    assert len(state.history_rows()) == vis
    for _ in range(30):
        tap(game, "s")
    assert state.scroll == state.max_scroll()
    assert state.history_rows()[-1][0]["silver"] == str(37 * 19)     # elsta neðst
    for _ in range(30):
        tap(game, "w")
    assert state.scroll == 0
    cells, result = state.history_rows()[0]
    assert result == "victory" and cells["result"] == "Sigur"
    assert cells["date"] == "01.12. 00:00" and cells["floor"] == "1. hæð"
    assert len(game.stack) == 2
    tap(game, "escape")
    assert len(game.stack) == 1


@pytest.mark.slow
def test_m92_smoke_6000_has_history():
    from solhvorf import strings
    from solhvorf.game import Game
    game = Game(headless=True)
    assert game.run(smoke_steps=6000) == 0
    assert len(game.stats.history) >= 1
    lines = game.smoke_report_lines()
    assert strings.SMOKE_REPORT["run_history"].format(n=len(game.stats.history)) in lines


# ── M9-3: Sunna festist ekki þegar hlið eða hurðir lokast ofan á henni ──
@pytest.mark.parametrize("biome_index", [1, 2, 3])
def test_m93_walking_into_boss_hall_never_stuck(game, biome_index):
    from solhvorf.states.run import RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"], biome_index=biome_index)
    run = game.stack.top
    d = _walk_into_hall(game, run)
    _steps(game, 2)
    assert not _overlaps_blocked(run)
    assert run.in_boss_hall()
    assert _free_directions(game, run) >= 3
    back = DIR_KEYS[(-d[0], -d[1])]
    inward = DIR_KEYS[d]
    assert _dash_moves(game, run, inward) > 20       # Dash virkar inn í salinn
    assert not _overlaps_blocked(run)
    _dash_moves(game, run, back)                     # aftur að hliðinu: stöðvast við það
    assert not _overlaps_blocked(run) and run.in_boss_hall()


def test_m93_doors_cover_horizontal_and_vertical(game):
    dirs = set()
    for bi in (1, 2, 3):
        run = _fresh_run(game, biome_index=bi)
        dirs |= {d for _, _, d in _gated_doors(run)}
        dirs |= {_door_dir(run.floor.boss_room, g.tiles) for g in run.boss_gates}
    assert any(d[0] for d in dirs) and any(d[1] for d in dirs)


@pytest.mark.parametrize("biome_index", [1, 2, 3])
def test_m93_stopping_in_doorway_when_doors_lock(game, biome_index):
    run = _fresh_run(game, biome_index=biome_index)
    cases = [(room.index, gate.tiles, d) for room, gate, d in _gated_doors(run)]
    assert cases
    seen = set()
    for index, tiles, d in cases:
        if d in seen:
            continue
        seen.add(d)
        run = _fresh_run(game, biome_index=biome_index)
        room = next(r for r in run.floor.rooms if r.index == index)
        gate = next(g for g in run.room_gates[index] if g.tiles == tiles)
        # Miðjan rétt komin inn fyrir brúnina: hringurinn skarast við dyrnar.
        _place(run, _doorway_pos(room, gate, d, 1.0))
        _steps(game, LOCK_STEPS + 1)
        assert all(g.closed for g in run.room_gates[index])
        assert not _overlaps_blocked(run)
        assert room.contains_tile(*run.floor.tile_at(run.player.pos))
        assert _free_directions(game, run) >= 3


def test_m93_close_gates_moves_sunna_in_from_corridor(run_game):
    run = run_game.stack.top
    for room, gate, d in _gated_doors(run):
        gates = run.room_gates[room.index]
        before = _doorway_pos(room, gate, d, -TILE * 0.5)     # á dyra-tile-inu
        _place(run, before)
        run._close_gates(room, gates)
        assert not _overlaps_blocked(run)
        assert room.contains_tile(*run.floor.tile_at(run.player.pos))
        # Stysta leið: aðeins inn eftir stefnu dyranna, rétt inn fyrir brúnina.
        moved = run.player.pos - before
        assert moved.x * d[1] == pytest.approx(0) and moved.y * d[0] == pytest.approx(0)
        assert moved.x * d[0] + moved.y * d[1] > 0
        assert moved.length() <= TILE * 0.5 + run.player.radius + 0.5
        for g in gates:
            g.open()
        run._gates_changed()


def test_m93_stepping_back_out_is_never_locked_out(run_game):
    run = run_game.stack.top
    room, gate, d = _gated_doors(run)[0]
    gates = run.room_gates[room.index]
    _place(run, _doorway_pos(room, gate, d, TILE * 0.5))
    _steps(run_game, 2)                               # læsingin er byrjuð að telja
    back = DIR_KEYS[(-d[0], -d[1])]
    _hold(run_game, back, LOCK_STEPS + 20)            # út í ganginn innan 150 ms
    _steps(run_game, LOCK_STEPS + 2)
    inside = room.contains_tile(*run.floor.tile_at(run.player.pos))
    assert not (any(g.closed for g in gates) and not inside)
    assert not _overlaps_blocked(run)


def test_m93_normal_walk_in_is_not_moved(game, monkeypatch):
    from solhvorf.states.run import RunState

    def walk(patch):
        if patch:
            monkeypatch.setattr(RunState, "_free_from_gates", lambda self, room, gates: None)
        run = _fresh_run(game)
        room, gate, d = _gated_doors(run)[0]
        _place(run, _doorway_pos(room, gate, d, -TILE * 1.5))
        key = DIR_KEYS[d]
        game.step_frame(FIXED_DT, [kdown(key)])
        for _ in range(60):
            if any(g.closed for g in run.room_gates[room.index]):
                break
            game.step_frame(FIXED_DT, [])
        game.step_frame(FIXED_DT, [kup(key)])
        assert all(g.closed for g in run.room_gates[room.index])
        monkeypatch.undo()
        return Vector2(run.player.pos)

    assert walk(False) == walk(True)


# ── M9-3: --benchmark (kafli 27, „Álagspróf“) ──
def test_m93_run_benchmark_short(tmp_path):
    from collections import Counter
    from solhvorf.config import POOLS
    from solhvorf.game import Game
    from solhvorf.states.run import BENCH_ENEMY_IDS, RunState
    save = tmp_path / "save.json"
    game = Game(headless=True, save_path=save)

    def snapshot():
        return sorted((f.name, f.stat().st_mtime_ns, f.read_bytes()) for f in tmp_path.iterdir())

    before = snapshot()
    result = game.run_benchmark(frames=20, warmup=5)
    assert set(result) == BENCH_KEYS
    assert result["frames"] == 20
    assert result["enemies"] == 150
    assert result["projectiles"] == min(100, POOLS["projectiles"])
    assert result["particles"] == min(1500, POOLS["particles"])
    assert result["mean_ms"] > 0
    assert result["p95_ms"] >= result["mean_ms"] * 0.5
    assert result["min_fps"] > 0
    run = game.stack.top
    assert isinstance(run, RunState)
    assert run.player is not None and not run.player.dead and run._death_ms is None
    assert run.boss is None and not run.ctx.boss_fight
    assert not any(g.closed for g in run.boss_gates)
    assert run.in_boss_hall()
    counts = Counter(e.enemy_id for e in run.enemies if e.alive)
    assert set(counts) == set(BENCH_ENEMY_IDS) and len(BENCH_ENEMY_IDS) == 9
    assert sum(counts.values()) == 150
    assert all(n in (16, 17) for n in counts.values())
    game.close()
    assert snapshot() == before                       # ekkert skrifað á disk


def test_m93_benchmark_enemies_not_near_sunna(game):
    from solhvorf.states.run import BENCH_MIN_PLAYER_DIST, RunState
    game.stack.switch(RunState(game), seed=WORLD["fallback_seed"])
    run = game.stack.top
    run.setup_benchmark(150, 100, 1500)
    assert len(run.enemies) == 150
    assert all((e.pos - run.player.pos).length() >= BENCH_MIN_PLAYER_DIST
               for e in run.enemies)
    assert run.particles.count >= 1500
    assert sum(1 for p in run.projectiles.active if p.alive) >= 100


def test_m93_benchmark_exit_code_threshold():
    from solhvorf.game import BENCH_LIMIT_MS, benchmark_exit_code
    assert BENCH_LIMIT_MS == 16.6
    base = {"frames": 600, "p95_ms": 1.0, "min_fps": 60.0}
    assert benchmark_exit_code({**base, "mean_ms": 16.6}) == 0
    assert benchmark_exit_code({**base, "mean_ms": 16.61}) == 1
    assert benchmark_exit_code({**base, "mean_ms": 3.0}) == 0


@pytest.mark.parametrize("mean,code,verdict", [(9.84, 0, "STENST"), (17.2, 1, "FELLUR")])
def test_m93_main_benchmark_prints_five_lines(monkeypatch, capsys, mean, code, verdict):
    import main as main_module
    from solhvorf.game import Game
    calls = []

    def fake(self, frames=600, warmup=60):
        calls.append((self.headless, self.saves.path, self.audio.enabled))
        return {"mean_ms": mean, "p95_ms": 12.1, "min_fps": 61.3, "frames": 600,
                "enemies": 150, "projectiles": 100, "particles": 1500}

    monkeypatch.setattr(Game, "run_benchmark", fake)
    assert main_module.main(["--benchmark", "--headless"]) == code
    assert calls == [(True, None, False)]             # vistun í minni, hljóð óvirkt
    lines = capsys.readouterr().out.strip().splitlines()[-5:]
    assert lines == [
        "Álagspróf: 150 óvinir, 100 skot, 1500 agnir, 600 rammar",
        f"Meðalrammatími: {mean:.2f} ms",
        "95. hundraðshlutamark: 12.10 ms",
        "Lægsta FPS: 61.3",
        f"Niðurstaða: {verdict} (mörk 16.6 ms)",
    ]


# ── M9-3: dimmari yfirlög yfir aðalvalmynd ──
@pytest.mark.parametrize("module,cls", [("settings", "SettingsState"),
                                        ("achievements", "AchievementsState"),
                                        ("stats", "StatsState")])
def test_m93_list_overlays_dim_main_menu(menu_game, module, cls):
    import importlib
    from solhvorf.ui import layout
    assert layout.LIST_DIM_ALPHA == 232
    game = menu_game
    menu = game.stack.top
    game.screen.fill((0, 0, 0))
    menu.draw(game.screen, 1.0)
    probe = (60, 360)
    before = game.screen.get_at(probe)
    state_cls = getattr(importlib.import_module(f"solhvorf.states.{module}"), cls)
    game.stack.push(state_cls(game))
    game.screen.fill((0, 0, 0))
    game.stack.draw(game.screen, 1.0)
    after = game.screen.get_at(probe)
    for c0, c1 in zip(before[:3], after[:3]):
        assert c1 <= c0 * 0.10 + 3
