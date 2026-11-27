"""Game: gluggi, þjónustur og fixed-timestep lykkja (kafli 22)."""

import gc
import math
import os
import random
import time
import weakref

import pygame

# ── V03 ──
from . import content
content.ensure_loaded()         # V03: efnispakkar skrá sig áður en leikurinn les töflurnar

from . import strings
from .audio.audio import AudioManager
from .config import (AUDIO, FIXED_DT, FPS, MAX_FRAME_DT, MAX_STEPS_PER_FRAME, SAVE_PATH,
                     TITLE, UI, WEAPONS, WINDOW, WORLD)
from .core.events import EventBus
from .core.input import InputManager
from .core.state_stack import StateStack
from .entities.entity import Entity
from .meta.achievements import AchievementManager
from .meta.progression import MetaProgression
from .meta.save import SaveManager
from .meta.stats import StatsTracker
from .render.assets import AssetFactory
from .render.fx import PostFX
from .render.renderer import Renderer
from .ui import layout
from .ui.hud import draw_toast
from .ui.widgets import draw_text

MS_PER_S = 1000.0
SEED_MIN, SEED_MAX = 1, 2 ** 31 - 1     # bil run-seeds (Game.new_seed)
SMOKE_SKIP_STEPS = 450                  # --smoke: skiptitikk á 450 skrefa fresti (smoke_tick)
SMOKE_BIOME_CYCLE = (1, 2, 3)           # --smoke: upphafshæð hvers nýs runs fer í hring
SMOKE_WEAPON_CYCLE = tuple(WEAPONS)     # --smoke: vopn hvers nýs runs fer í hring (lota 4)
SMOKE_BOSSES = ("natttroll", "jolakottur", "gryla")   # röð í --smoke-report
SMOKE_MODES = ("boss", "explore")      # --smoke: hamur runs n (oddatala Boss, slétt könnun)
SMOKE_BOOT_MAX_STEPS = 2000             # --smoke: BootState fær mest þetta mörg skref
# --benchmark (kafli 27, „Álagspróf“): Boss-salur, 150 óvinir, 100 skot, 1500 agnir, 10 s
BENCH_ENEMIES = 150
BENCH_PROJECTILES = 100
BENCH_PARTICLES = 1500
BENCH_FRAMES = 600                      # 10 s × 60 rammar
BENCH_WARMUP_FRAMES = 60                # ekki taldir (skyndiminni fyllast)
BENCH_LIMIT_MS = 16.6                   # meðaltal yfir þessu → skilakóði 1
BENCH_PERCENTILE = 0.95
_DEFAULT_SAVE_PATH = object()           # Game(save_path=...) ekki gefið
# Aðgerðir sem víxla stillingu hvar sem er (kafli 7): (aðgerð, lykill í settings)
GLOBAL_TOGGLES = (("fullscreen", "fullscreen"), ("debug_fps", "show_fps"),
                  ("mute", "muted"))


class Game:
    def __init__(self, headless=False, save_path=_DEFAULT_SAVE_PATH, audio=None):
        self.headless = bool(headless)
        # Mixerinn í sniði kafla 17 áður en pygame.init() ræsir hann.
        pygame.mixer.pre_init(AUDIO["sample_rate"], AUDIO["bits"], AUDIO["channels"],
                              AUDIO["buffer"])
        pygame.init()
        # Vistun (kafli 25) er lesin fyrst: glugginn fær vsync eftir stillingunni.
        # headless (próf, --smoke): aðeins í minni nema save_path sé gefið
        # sérstaklega; ekkert er skrifað í save/.
        if save_path is _DEFAULT_SAVE_PATH:
            save_path = None if self.headless else SAVE_PATH
        self.saves = SaveManager(save_path)
        self.save_data = self.saves.load()

        self._fullscreen_on = False    # núverandi ástand gluggans
        self._vsync_on = bool(self.settings["vsync"])   # síðasta vsync sem beðið var um
        if self.headless:
            self.screen = pygame.display.set_mode(WINDOW)
        else:
            try:
                self.screen = pygame.display.set_mode(WINDOW, pygame.SCALED,
                                                      vsync=int(self._vsync_on))
            except pygame.error:
                self.screen = pygame.display.set_mode(WINDOW, pygame.SCALED, vsync=0)
        pygame.display.set_caption(TITLE)

        self.clock = pygame.time.Clock()
        self.stack = StateStack()
        self.input = InputManager()
        self.events = EventBus()
        self.assets = AssetFactory()
        self.renderer = Renderer(self.assets)
        self.fx = PostFX()             # fade milli skjáa (lag 7)
        Entity.assets = self.assets

        self.running = True
        self.smoke = False             # --smoke: hvert run notar fallback_seed
        self.smoke_runs = 0            # run sem smoke hefur byrjað (upphafshæðin í hring)
        self.smoke_stats = None        # talning smoke-keyrslu (--smoke-report)
        self._smoke_overlay = None     # yfirlag sem smoke-tikkið sá síðast ofan á RunState
        # v3 · V06: --smoke-seed, --invariants og --smoke-siege (aðeins í smoke)
        self.smoke_seed = None         # seed allra runa og botsins (None = fallback_seed)
        self.invariants = None         # qa.invariants.Invariants
        self.siege = None              # qa.siege.SiegeDirector
        self._seed_rng = random.SystemRandom()
        self.show_fps = False
        self.accumulator = 0.0
        self.frame_dt = 0.0
        self._closed = False

        # Meta progression (kafli 25).
        self.meta = MetaProgression(self.save_data, self.events)
        # Hljóð (kafli 17): audio=None → virkt nema headless. Óvirkt = null-hamur.
        audio_on = (not self.headless) if audio is None else bool(audio)
        if audio_on:
            self.audio = AudioManager(self.events, self.settings, enabled=True)
            self.audio.init()
        else:
            self.audio = AudioManager(enabled=False)
        # Achievements og tölfræði (kafli 18): hlusta á EventBus.
        self.stats = StatsTracker(self.events, self.save_data)
        self.achievements = AchievementManager(self.events, self.save_data)
        self.toasts = []               # opnuð achievements sem bíða toasts; [0] sést núna
        self.toast_ms = 0.0            # hve lengi toasts[0] hefur sést (rauntími ramma)
        # Eftir hlustendum MetaProgression, StatsTracker og AchievementManager: silfrið,
        # tölfræðin, run-sagan og achievements eru komin inn þegar vistað er.
        self.events.subscribe("run_ended", self._save_on_event, owner=self)
        self.events.subscribe("purchase", self._save_on_event, owner=self)
        self.events.subscribe("achievement_unlocked", self._on_achievement_unlocked,
                              owner=self)
        self.apply_settings()          # stillingarnar taka gildi við ræsingu

    # ── Lykkjan ───────────────────────────────────
    def step_frame(self, frame_dt, events):
        steps = self._advance(frame_dt, events)
        pygame.display.flip()
        if len(self.stack) == 0:
            self.running = False
        return steps

    def advance_logic(self, events, frame_dt=FIXED_DT):
        """Rökfræði eins ramma án teikningar (v3 · V06): inntak, víxlar, fixed-timestep
        uppfærslur og audio.update. Skilar fjölda skrefa. `_advance` kallar á þetta og
        teiknar svo; `--smoke-nodraw` (Game.run með draw=False) og V17 nota þetta eitt."""
        frame_dt = min(float(frame_dt), MAX_FRAME_DT)
        self.frame_dt = frame_dt

        inp = self.input
        inp.begin_frame()
        for ev in events:
            if ev.type == pygame.QUIT:
                self.quit()
            else:
                inp.process_event(ev)

        # F11, F3 og M víxla stillingu hvar sem er í leiknum; hún tekur gildi og vistast.
        for action, key in GLOBAL_TOGGLES:
            if inp.pressed(action):
                self.toggle_setting(key)

        self.stack.handle_input(inp)

        self.accumulator += frame_dt
        steps = 0
        while self.accumulator >= FIXED_DT and steps < MAX_STEPS_PER_FRAME:
            inp.update(FIXED_DT)
            self.stack.update(FIXED_DT)
            self.accumulator -= FIXED_DT
            steps += 1
        if steps >= MAX_STEPS_PER_FRAME and self.accumulator >= FIXED_DT:
            self.accumulator = 0.0      # afgangi er hent (kafli 22)

        self.audio.update(frame_dt)
        return steps

    def _advance(self, frame_dt, events):
        """Einn rammi án flip(): inntak, fixed-timestep uppfærslur og öll teikning."""
        steps = self.advance_logic(events, frame_dt)
        frame_dt = self.frame_dt

        alpha = self.accumulator / FIXED_DT
        self.stack.draw(self.screen, alpha)
        self.fx.update(frame_dt)
        self.fx.draw(self.screen)
        self._draw_toast(frame_dt)
        if self.show_fps:
            self._draw_debug()
        return steps

    # ── Toast (kafli 14): ofan á alla skjái, eitt í einu ──
    def _on_achievement_unlocked(self, achievement_id=None, **_):
        self.save()                    # kafli 25: vistað þegar achievement opnast
        if achievement_id is not None:
            if not self.toasts:
                self.toast_ms = 0.0
            self.toasts.append(achievement_id)

    def _draw_toast(self, frame_dt):
        """Teiknar núverandi toast og lætur tímann líða (rauntími rammans, líka í
        pásu); eftir UI["toast_ms"] tekur það næsta við."""
        if not self.toasts:
            return
        draw_toast(self.screen, self.assets, self.toasts[0], self.toast_ms)
        self.toast_ms += frame_dt * MS_PER_S
        if self.toast_ms >= UI["toast_ms"]:
            self.toasts.pop(0)
            self.toast_ms = 0.0

    def _draw_debug(self):
        spec = layout.DEBUG_OVERLAY
        lines = [strings.DEBUG["fps"].format(fps=self.clock.get_fps(),
                                             ms=self.frame_dt * MS_PER_S)]
        top = self.stack.top
        info = getattr(top, "debug_info", None)
        if callable(info):
            lines.extend(info())
        x, y = spec["pos"]
        for line in lines:
            # Miðjað lóðrétt um y: hliðrað um hálfa línuhæð.
            draw_text(self.screen, self.assets, line, (x, y + spec["line_h"] // 2),
                      spec["size"], UI["focus"], spec["align"])
            y += spec["line_h"]

    def run(self, smoke_steps=None, screenshot=None, invariants=False, siege=False,
            seed=None, draw=True):
        """Leikurinn (smoke_steps=None) eða `--smoke N`. Skilar skilakóðanum.

        v3 · V06 (aðeins með smoke_steps): `invariants` (--invariants) athugar reglurnar í
        qa/invariants.py eftir hvert skref; `siege` (--smoke-siege) setur umsátrið
        (qa/siege.py) í stað smoke-tikksins og SmokeBot; `seed` (--smoke-seed) er seed
        allra runa og botsins (None = WORLD["fallback_seed"]); `draw=False`
        (--smoke-nodraw) keyrir aðeins advance_logic. Sjálfgildin gefa sömu hegðun og
        áður. Brot í raise-ham: smoke hættir, ein lína prentuð og skilakóðinn er 1."""
        from .states.boot import BootState
        code = 0
        inv = None
        if smoke_steps is None:
            self.stack.switch(BootState(self))     # BootState → MainMenuState
            while self.running:
                frame_dt = self.clock.tick(FPS) / MS_PER_S
                self.step_frame(frame_dt, pygame.event.get())
        else:
            from .smoke import SmokeBot
            from .states.hub import HubState
            self.smoke = True
            self._track_smoke()
            self._smoke_boot()
            seed = WORLD["fallback_seed"] if seed is None else int(seed)
            self.smoke_seed = seed
            director = None
            if invariants:                  # ÁÐUR en fyrsta run hefst (utan scope runsins)
                from .qa.invariants import Invariants
                inv = self.invariants = Invariants(self, draw=draw, siege=siege)
            if siege:
                from .qa.siege import SiegeDirector
                director = self.siege = SiegeDirector(self)
            self.start_run()
            if director is not None:
                from .qa.siege import SiegeBot
                bot = SiegeBot(seed)
            else:
                bot = SmokeBot(seed)
            last_hub = None             # v3 · V02: weakref, svo gamla baðstofan haldist ekki
            for i in range(int(smoke_steps)):
                if not self.running or len(self.stack) == 0:
                    self.running = True
                    self.stack.clear()
                    self.start_run()
                if director is not None:
                    director.update(i)
                elif (i + 1) % SMOKE_SKIP_STEPS == 0:
                    self.smoke_tick()
                top = self.stack.top
                if isinstance(top, HubState) and (last_hub is None or last_hub() is not top):
                    last_hub = weakref.ref(top)
                    self.smoke_stats["hub_visits"] += 1
                # Yfirlag eða opið spjald í baðstofunni: botinn má ýta á Esc.
                overlay = top is not None and (getattr(top, "is_overlay", False)
                                               or getattr(top, "panel", None) is not None)
                if director is not None:
                    events = bot.events(i, overlay=overlay, game=self)
                else:
                    events = bot.events(i, overlay=overlay)
                if draw:
                    self.step_frame(FIXED_DT, events)
                else:
                    self.advance_logic(events)
                    if len(self.stack) == 0:
                        self.running = False
                if inv is not None:
                    broken = inv.after_step(i + 1)
                    if broken:
                        self._print_violation(broken[0], i + 1)
                        code = 1
                        break
        if screenshot is not None:
            self.save_screenshot(screenshot)
        self.close()
        if inv is not None and code == 0:
            broken = inv.finish()           # t.d. run_ended þegar leiknum var lokað
            if broken:
                self._print_violation(broken[0], int(smoke_steps))
                code = 1
        return code

    def _print_violation(self, violation, step):
        """v3 · V06: `BROT {id} í skrefi {step} (seed {seed}, hæð {biome}): {msg}`."""
        from .states.run import RunState
        run = next((s for s in reversed(self.stack.states) if isinstance(s, RunState)), None)
        seed = run.ctx.seed if run is not None else self.smoke_seed
        biome = run.ctx.biome_index if run is not None else "-"
        print(strings.SMOKE_REPORT["violation"].format(
            id=violation.id, step=step, seed=seed, biome=biome, msg=violation.msg),
            flush=True)

    # ── --benchmark (kafli 27, „Álagspróf“) ──────
    def run_benchmark(self, frames=BENCH_FRAMES, warmup=BENCH_WARMUP_FRAMES):
        """Boss-salur 1. hæðar (fallback_seed) án Boss-bardaga, fyllt upp í
        BENCH_ENEMIES óvini, BENCH_PROJECTILES skot og BENCH_PARTICLES agnir í hverjum
        ramma. Hver rammi er eitt update-skref (FIXED_DT) og öll teikningin, tímasett
        með perf_counter(); flip() og klukkubið (aðeins í glugga) eru utan mælingar.
        Ekkert er vistað á disk. Skilar {"mean_ms", "p95_ms", "min_fps", "frames",
        "enemies", "projectiles", "particles"}."""
        from .states.run import RunState
        self.saves = SaveManager(None)          # vistun aðeins í minni
        self.stack.clear()
        run = RunState(self)
        self.stack.switch(run, seed=WORLD["fallback_seed"], biome_index=1)
        run.setup_benchmark(BENCH_ENEMIES, BENCH_PROJECTILES, BENCH_PARTICLES)
        self.accumulator = 0.0
        times = []
        counts = {"enemies": 0, "projectiles": 0, "particles": 0}
        perf = time.perf_counter
        for i in range(int(warmup) + int(frames)):
            if not self.headless:
                if any(ev.type == pygame.QUIT for ev in pygame.event.get()):
                    break
            counts = run.benchmark_fill()
            self.accumulator = 0.0
            t0 = perf()
            self._advance(FIXED_DT, [])
            ms = (perf() - t0) * MS_PER_S
            if i >= warmup:
                times.append(ms)
            if not self.headless:
                pygame.display.flip()
                self.clock.tick(FPS)
        return benchmark_result(times, counts)

    def _smoke_boot(self):
        """--smoke: BootState keyrt til enda áður en skrefin eru talin, án inntaks
        (tómir atburðir) og með hámarki á skrefafjölda."""
        from .states.boot import BootState
        boot = BootState(self)
        self.stack.switch(boot, on_done=lambda: None)
        for _ in range(SMOKE_BOOT_MAX_STEPS):
            if boot.done:
                break
            self.step_frame(FIXED_DT, [])
        self.accumulator = 0.0
        self.stack.clear()
        self.running = True

    # ── Stillingar (kafli 25; kafli 7: F11 og M) ──
    @property
    def settings(self):
        return self.save_data["settings"]

    def toggle_setting(self, key):
        """Víxlar rofa í stillingunum, beitir honum strax og vistar strax."""
        settings = self.settings
        settings[key] = not bool(settings[key])
        self.apply_settings()
        self.save()
        return settings[key]

    def apply_settings(self):
        """Beitir stillingunum (FPS, vsync, fullscreen) og sendir settings_changed,
        sem er afhentur strax (RunState: screen shake; AudioManager í M9: hljóð)."""
        settings = self.settings
        self.show_fps = bool(settings["show_fps"])
        self._apply_vsync(bool(settings["vsync"]))
        self._apply_fullscreen(bool(settings["fullscreen"]))
        self.audio.apply_settings(settings)
        self.events.emit("settings_changed", settings=dict(settings))
        self.events.flush()

    def _apply_vsync(self, on):
        """Nýtt vsync-gildi: glugginn er búinn til aftur (ekki í headless). Takist það
        ekki heldur fyrri gluggi sér."""
        if on == self._vsync_on:
            return
        self._vsync_on = on
        if self.headless:
            return
        try:
            self.screen = pygame.display.set_mode(WINDOW, pygame.SCALED, vsync=int(on))
        except pygame.error:
            return
        self._fullscreen_on = False    # nýr gluggi byrjar ekki í fullscreen

    def _apply_fullscreen(self, on):
        if on == self._fullscreen_on or self.headless:
            return
        try:
            pygame.display.toggle_fullscreen()
        except pygame.error:
            return
        self._fullscreen_on = on

    # ── Vistun (kafli 25) og lokun (kafli 21) ─────
    def save(self):
        """Vistar save_data (SaveManager.save); skilar True ef tókst."""
        return self.saves.save(self.save_data)

    def _save_on_event(self, **_):
        self.save()

    def close(self):
        """Leiknum lokað (lok Game.run, líka eftir QUIT): run í gangi endar sem
        "abandoned" (silfrið lagt inn og atburðurinn afhentur); hafi Sunna dáið en
        Game over ekki opnast er "death" sent (RunState.end_on_close). Svo er vistað."""
        if self._closed:
            return
        self._closed = True
        from .states.run import RunState
        for state in list(self.stack.states):
            if isinstance(state, RunState):
                state.end_on_close()
        self.events.flush()
        self.audio.stop()
        self.save()

    def open_hub(self):
        """Baðstofan (kafli 21): aðalvalmynd „Byrja“, Game over og sigurskjár „Í
        baðstofuna“ og pása „Hætta í runi“. Fade og switch í HubState."""
        from .states.hub import HubState
        self.fade()
        self.stack.switch(HubState(self))

    def start_run(self, biome_index=None):
        """Eina leiðin til að byrja run (dyrnar í baðstofunni; smoke og próf).

        Venjulegur leikur: nýtt seed og 1. hæð. --smoke: fallback_seed og upphafshæðin
        fer í hring (SMOKE_BIOME_CYCLE) eftir fjölda runa sem smoke hefur byrjað, og
        vopnið líka (SMOKE_WEAPON_CYCLE); venjulegur leikur notar vistaða vopnið."""
        from .states.run import RunState
        if biome_index is None:
            biome_index = 1
            if self.smoke:
                biome_index = SMOKE_BIOME_CYCLE[self.smoke_runs % len(SMOKE_BIOME_CYCLE)]
        kwargs = {}
        if self.smoke:
            kwargs["weapon"] = SMOKE_WEAPON_CYCLE[self.smoke_runs % len(SMOKE_WEAPON_CYCLE)]
            self.smoke_runs += 1
            if self.smoke_stats is not None:
                self.smoke_stats["mode_runs"][self.smoke_mode()] += 1
        self.fade()
        self.stack.switch(RunState(self), seed=self.new_seed(), biome_index=biome_index,
                          **kwargs)

    # ── --smoke: stýringin (skiptitikk á SMOKE_SKIP_STEPS skrefa fresti) ──
    def smoke_mode(self, n=None):
        """Hamur runs númer n í smoke-keyrslunni (1, 2, 3, …; sjálfgefið núverandi
        run): oddatala → "boss", slétt tala → "explore"."""
        n = self.smoke_runs if n is None else n
        return SMOKE_MODES[(n - 1) % len(SMOKE_MODES)]

    def smoke_tick(self):
        """Ein aðgerð smoke-stýringarinnar; skilar heiti hennar (eða None).

        - Ekkert run í staflanum (valmynd, baðstofa, lokaskjár eða yfirlag á þeim):
          staflinn hreinsaður og nýtt run byrjað ("new_run").
        - Yfirlag ofan á RunState (rúnaval, búð, pása): látið í friði á fyrsta tikki
          ("wait_overlay"); sé það enn efst á næsta tikki er því lokað og haldið áfram.
        - Sunna lifandi: Boss-hamur → RunState.debug_boss_step(); könnunarhamur →
          RunState.debug_skip_room() (F5)."""
        from .states.run import RunState
        run = next((s for s in reversed(self.stack.states) if isinstance(s, RunState)), None)
        if run is None:
            self._smoke_overlay = None
            self.stack.clear()
            self.start_run()
            return "new_run"
        top = self.stack.top
        if top is not run:
            if top is not self._smoke_overlay:
                self._smoke_overlay = top
                return "wait_overlay"
            while self.stack.top is not run:
                self.stack.pop()
        self._smoke_overlay = None
        if run.player is None or run.player.dead:
            return None
        if self.smoke_mode() == "boss":
            return run.debug_boss_step()
        run.debug_skip_room()           # botinn fer um alla hæðina (óháð DEBUG)
        return "skip_room"

    # ── --smoke-report ────────────────────────────
    def _track_smoke(self):
        """Hlustendur á game.events sem telja run, dauðsföll, sigra, hreinsuð herbergi
        og Boss-bardaga (aðeins í smoke)."""
        stats = {"runs": 0, "deaths": 0, "victories": 0, "rooms_cleared": 0,
                 "boss_started": {b: 0 for b in SMOKE_BOSSES},
                 "boss_defeated": {b: 0 for b in SMOKE_BOSSES},
                 "weapon_runs": {w: 0 for w in SMOKE_WEAPON_CYCLE},
                 "hub_visits": 0,
                 "mode_runs": {m: 0 for m in SMOKE_MODES},
                 "watchdog": 0}         # v3 · V02: inngrip varðhundsins
        self.smoke_stats = stats

        def run_started(weapon=None, **_):
            stats["runs"] += 1
            if weapon is not None:
                stats["weapon_runs"][weapon] = stats["weapon_runs"].get(weapon, 0) + 1

        def run_ended(result=None, **_):
            if result == "victory":
                stats["victories"] += 1
            elif result == "death":
                stats["deaths"] += 1

        def room_cleared(**_):
            stats["rooms_cleared"] += 1

        def boss_started(boss_id=None, **_):
            stats["boss_started"][boss_id] = stats["boss_started"].get(boss_id, 0) + 1

        def boss_defeated(boss_id=None, **_):
            stats["boss_defeated"][boss_id] = stats["boss_defeated"].get(boss_id, 0) + 1

        def watchdog(**_):
            stats["watchdog"] += 1

        bus = self.events
        bus.subscribe("run_started", run_started, owner=self)
        bus.subscribe("run_ended", run_ended, owner=self)
        bus.subscribe("room_cleared", room_cleared, owner=self)
        bus.subscribe("boss_started", boss_started, owner=self)
        bus.subscribe("boss_defeated", boss_defeated, owner=self)
        bus.subscribe("watchdog", watchdog, owner=self)

    def smoke_report_lines(self):
        """Ein lína per atriði (--smoke-report); tómt ef ekki var keyrt smoke."""
        stats = self.smoke_stats
        if stats is None:
            return []
        R = strings.SMOKE_REPORT
        lines = [R[k].format(n=stats[k])
                 for k in ("runs", "deaths", "victories", "rooms_cleared")]
        for key in ("boss_started", "boss_defeated"):
            for boss, n in stats[key].items():
                lines.append(R[key].format(boss=boss, n=n))
        for weapon, n in stats["weapon_runs"].items():
            lines.append(R["weapon_runs"].format(weapon=weapon, n=n))
        lines.append(R["hub_visits"].format(n=stats["hub_visits"]))
        for mode, n in stats["mode_runs"].items():
            lines.append(R["mode_runs"][mode].format(n=n))
        unlocked = [aid for aid in self.save_data["achievements"]
                     if self.achievements.unlocked(aid)]
        lines.append(R["achievements"].format(n=len(unlocked), ids=", ".join(unlocked)))
        lines.append(R["run_history"].format(n=len(self.stats.history)))
        counts = self.audio.counts
        lines.append(R["sounds_loaded"].format(n=len(self.audio.sounds)))
        lines.append(R["sounds_played"].format(n=sum(1 for v in counts.values() if v > 0),
                                               total=sum(counts.values())))
        # v3 · V02: lifandi RunState og hlustendur (eftir gc.collect()) og inngrip varðhunds
        lines.append(R["live_runs"].format(runs=live_run_states(),
                                           listeners=self.events.listener_count()))
        lines.append(R["watchdog"].format(n=stats.get("watchdog", 0)))
        # v3 · V06: söfnuð brot (--invariants) og umsátrið (--smoke-siege)
        if self.invariants is not None:
            lines.append(self.invariants.report_line())
        if self.siege is not None:
            lines.extend(self.siege.report_lines())
        # ── V07 ── hljóð: ein lína per id (beðið, spilað, fellt), aftast
        lines.extend(self.audio.report_lines())
        return lines

    def new_seed(self):
        """Nýtt run-seed úr random.SystemRandom() (1..2³¹ − 1); --smoke notar alltaf
        WORLD["fallback_seed"] (v3 · V06: eða --smoke-seed). Kortagerð og bardagi nota
        aðeins random.Random(seed)."""
        if self.smoke:
            return WORLD["fallback_seed"] if self.smoke_seed is None else self.smoke_seed
        return self._seed_rng.randint(SEED_MIN, SEED_MAX)

    def fade(self, ms=UI["fade_ms"]):
        """Fade milli skjáa: eingöngu sjónrænt, blokkar ekki (kafli 14).

        Kallað rétt ÁÐUR en skipt er um skjá; síðasti rammi dofnar í svart og
        svart svo burt.
        """
        self.fx.start_fade(self.screen.copy(), ms)

    def quit(self):
        self.running = False

    def save_screenshot(self, path):
        path = os.fspath(path)
        folder = os.path.dirname(path)
        if folder:
            os.makedirs(folder, exist_ok=True)
        pygame.image.save(self.screen, path)


def live_run_states():
    """v3 · V02: fjöldi RunState-hluta sem lifa eftir gc.collect() (lekamæling)."""
    from .states.run import RunState
    gc.collect()
    return sum(1 for o in gc.get_objects() if isinstance(o, RunState))


def benchmark_result(times, counts):
    """Tölfræði álagsprófsins úr rammatímum (ms): meðaltal, 95. hundraðshlutamark
    (nearest rank) og lægsta FPS (1000 / lengsti rammi)."""
    n = len(times)
    if n:
        ordered = sorted(times)
        mean = sum(ordered) / n
        p95 = ordered[max(0, math.ceil(BENCH_PERCENTILE * n) - 1)]
        worst = ordered[-1]
        min_fps = MS_PER_S / worst if worst > 0 else float("inf")
    else:
        mean = p95 = min_fps = 0.0
    return {"mean_ms": mean, "p95_ms": p95, "min_fps": min_fps, "frames": n,
            "enemies": counts["enemies"], "projectiles": counts["projectiles"],
            "particles": counts["particles"]}


def benchmark_exit_code(result, limit=BENCH_LIMIT_MS):
    """0 ef meðalrammatíminn er innan marka, annars 1 (líka ef enginn rammi mældist)."""
    if result["frames"] <= 0:
        return 1
    return 1 if result["mean_ms"] > limit else 0


def benchmark_lines(result, limit=BENCH_LIMIT_MS):
    """Úttak álagsprófsins: fimm línur (strings.BENCHMARK)."""
    B = strings.BENCHMARK
    verdict = B["fail"] if benchmark_exit_code(result, limit) else B["pass"]
    return [B["header"].format(**result),
            B["mean"].format(ms=result["mean_ms"]),
            B["p95"].format(ms=result["p95_ms"]),
            B["min_fps"].format(fps=result["min_fps"]),
            B["result"].format(verdict=verdict, limit=limit)]
