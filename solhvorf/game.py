"""Game: gluggi, þjónustur og fixed-timestep lykkja (kafli 22)."""

import os
import random

import pygame

from . import strings
from .config import (FIXED_DT, FPS, MAX_FRAME_DT, MAX_STEPS_PER_FRAME, TITLE,
                     UI, WINDOW, WORLD)
from .core.events import EventBus
from .core.input import InputManager
from .core.state_stack import StateStack
from .entities.entity import Entity
from .render.assets import AssetFactory
from .render.fx import PostFX
from .render.renderer import Renderer
from .ui import layout
from .ui.widgets import draw_text

MS_PER_S = 1000.0
SEED_MIN, SEED_MAX = 1, 2 ** 31 - 1     # bil run-seeds (Game.new_seed)
SMOKE_SKIP_STEPS = 450                  # --smoke: F5-aðgerðin á 450 skrefa fresti
SMOKE_BIOME_CYCLE = (1, 2, 3)           # --smoke: upphafshæð hvers nýs runs fer í hring
SMOKE_BOSSES = ("natttroll", "jolakottur", "gryla")   # röð í --smoke-report


class Game:
    def __init__(self, headless=False):
        self.headless = bool(headless)
        pygame.init()
        if self.headless:
            self.screen = pygame.display.set_mode(WINDOW)
        else:
            try:
                self.screen = pygame.display.set_mode(WINDOW, pygame.SCALED, vsync=1)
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
        self.intros_seen = set()       # Boss-innkomur sem má sleppa (vistast í M8)
        self.smoke_runs = 0            # run sem smoke hefur byrjað (upphafshæðin í hring)
        self.smoke_stats = None        # talning smoke-keyrslu (--smoke-report)
        self._seed_rng = random.SystemRandom()
        self.show_fps = False
        self.accumulator = 0.0
        self.frame_dt = 0.0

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

        if inp.pressed("fullscreen") and not self.headless:
            try:
                pygame.display.toggle_fullscreen()
            except pygame.error:
                pass
        if inp.pressed("debug_fps"):
            self.show_fps = not self.show_fps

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
            from .states.run import RunState
            self.smoke = True
            self._track_smoke()
            seed = WORLD["fallback_seed"]
            self.start_run()
            bot = SmokeBot(seed)
            for i in range(int(smoke_steps)):
                if not self.running or len(self.stack) == 0:
                    self.running = True
                    self.stack.clear()
                    self.start_run()
                top = self.stack.top
                if ((i + 1) % SMOKE_SKIP_STEPS == 0 and isinstance(top, RunState)
                        and top.player is not None and not top.player.dead):
                    top.debug_skip_room()   # botinn fer um alla hæðina (óháð DEBUG)
                overlay = top is not None and getattr(top, "is_overlay", False)
                self.step_frame(FIXED_DT, bot.events(i, overlay=overlay))
        if screenshot is not None:
            self.save_screenshot(screenshot)
        return 0

    def start_run(self, biome_index=None):
        """Eina leiðin til að byrja run (aðalvalmynd, Game over og sigurskjár).

        Venjulegur leikur: nýtt seed og 1. hæð. --smoke: fallback_seed og upphafshæðin
        fer í hring (SMOKE_BIOME_CYCLE) eftir fjölda runa sem smoke hefur byrjað."""
        from .states.run import RunState
        if biome_index is None:
            biome_index = 1
            if self.smoke:
                biome_index = SMOKE_BIOME_CYCLE[self.smoke_runs % len(SMOKE_BIOME_CYCLE)]
        if self.smoke:
            self.smoke_runs += 1
        self.fade()
        self.stack.switch(RunState(self), seed=self.new_seed(), biome_index=biome_index)

    # ── --smoke-report ────────────────────────────
    def _track_smoke(self):
        """Hlustendur á game.events sem telja run, dauðsföll, sigra, hreinsuð herbergi
        og Boss-bardaga (aðeins í smoke)."""
        stats = {"runs": 0, "deaths": 0, "victories": 0, "rooms_cleared": 0,
                 "boss_started": {b: 0 for b in SMOKE_BOSSES},
                 "boss_defeated": {b: 0 for b in SMOKE_BOSSES}}
        self.smoke_stats = stats

        def run_started(**_):
            stats["runs"] += 1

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
