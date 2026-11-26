"""Game: gluggi, þjónustur og fixed-timestep lykkja (kafli 22)."""

import os
import random

import pygame

from . import strings
from .config import (FIXED_DT, FPS, MAX_FRAME_DT, MAX_STEPS_PER_FRAME, SAVE_PATH,
                     TITLE, UI, WEAPONS, WINDOW, WORLD)
from .core.events import EventBus
from .core.input import InputManager
from .core.state_stack import StateStack
from .entities.entity import Entity
from .meta.progression import MetaProgression
from .meta.save import SaveManager
from .render.assets import AssetFactory
from .render.fx import PostFX
from .render.renderer import Renderer
from .ui import layout
from .ui.widgets import draw_text

MS_PER_S = 1000.0
SEED_MIN, SEED_MAX = 1, 2 ** 31 - 1     # bil run-seeds (Game.new_seed)
SMOKE_SKIP_STEPS = 450                  # --smoke: skiptitikk á 450 skrefa fresti (smoke_tick)
SMOKE_BIOME_CYCLE = (1, 2, 3)           # --smoke: upphafshæð hvers nýs runs fer í hring
SMOKE_WEAPON_CYCLE = tuple(WEAPONS)     # --smoke: vopn hvers nýs runs fer í hring (lota 4)
SMOKE_BOSSES = ("natttroll", "jolakottur", "gryla")   # röð í --smoke-report
SMOKE_MODES = ("boss", "explore")      # --smoke: hamur runs n (oddatala Boss, slétt könnun)
_DEFAULT_SAVE_PATH = object()           # Game(save_path=...) ekki gefið
# Aðgerðir sem víxla stillingu hvar sem er (kafli 7): (aðgerð, lykill í settings)
GLOBAL_TOGGLES = (("fullscreen", "fullscreen"), ("debug_fps", "show_fps"),
                  ("mute", "muted"))


class Game:
    def __init__(self, headless=False, save_path=_DEFAULT_SAVE_PATH):
        self.headless = bool(headless)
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
        self._seed_rng = random.SystemRandom()
        self.show_fps = False
        self.accumulator = 0.0
        self.frame_dt = 0.0
        self._closed = False

        # Meta progression (kafli 25).
        self.meta = MetaProgression(self.save_data, self.events)
        # Eftir hlustendum MetaProgression: silfrið er komið inn þegar vistað er.
        self.events.subscribe("run_ended", self._save_on_event, owner=self)
        self.events.subscribe("purchase", self._save_on_event, owner=self)
        self.apply_settings()          # stillingarnar taka gildi við ræsingu

    # ── Lykkjan ───────────────────────────────────
    def step_frame(self, frame_dt, events):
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

        alpha = self.accumulator / FIXED_DT
        self.stack.draw(self.screen, alpha)
        self.fx.update(frame_dt)
        self.fx.draw(self.screen)
        if self.show_fps:
            self._draw_debug()
        pygame.display.flip()

        if len(self.stack) == 0:
            self.running = False
        return steps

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

    def run(self, smoke_steps=None, screenshot=None):
        if smoke_steps is None:
            from .states.main_menu import MainMenuState
            self.stack.switch(MainMenuState(self))
            while self.running:
                frame_dt = self.clock.tick(FPS) / MS_PER_S
                self.step_frame(frame_dt, pygame.event.get())
        else:
            from .smoke import SmokeBot
            from .states.hub import HubState
            self.smoke = True
            self._track_smoke()
            seed = WORLD["fallback_seed"]
            self.start_run()
            bot = SmokeBot(seed)
            last_hub = None
            for i in range(int(smoke_steps)):
                if not self.running or len(self.stack) == 0:
                    self.running = True
                    self.stack.clear()
                    self.start_run()
                if (i + 1) % SMOKE_SKIP_STEPS == 0:
                    self.smoke_tick()
                top = self.stack.top
                if isinstance(top, HubState) and top is not last_hub:
                    last_hub = top
                    self.smoke_stats["hub_visits"] += 1
                # Yfirlag eða opið spjald í baðstofunni: botinn má ýta á Esc.
                overlay = top is not None and (getattr(top, "is_overlay", False)
                                               or getattr(top, "panel", None) is not None)
                self.step_frame(FIXED_DT, bot.events(i, overlay=overlay))
        if screenshot is not None:
            self.save_screenshot(screenshot)
        self.close()
        return 0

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
                 "mode_runs": {m: 0 for m in SMOKE_MODES}}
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

        bus = self.events
        bus.subscribe("run_started", run_started, owner=self)
        bus.subscribe("run_ended", run_ended, owner=self)
        bus.subscribe("room_cleared", room_cleared, owner=self)
        bus.subscribe("boss_started", boss_started, owner=self)
        bus.subscribe("boss_defeated", boss_defeated, owner=self)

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
        return lines

    def new_seed(self):
        """Nýtt run-seed úr random.SystemRandom() (1..2³¹ − 1); --smoke notar alltaf
        WORLD["fallback_seed"]. Kortagerð og bardagi nota aðeins random.Random(seed)."""
        if self.smoke:
            return WORLD["fallback_seed"]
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
