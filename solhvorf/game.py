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
            seed = WORLD["fallback_seed"]
            self.stack.switch(RunState(self), seed=seed)
            bot = SmokeBot(seed)
            for i in range(int(smoke_steps)):
                if not self.running or len(self.stack) == 0:
                    self.running = True
                    self.stack.clear()
                    self.stack.switch(RunState(self), seed=seed)
                top = self.stack.top
                if ((i + 1) % SMOKE_SKIP_STEPS == 0 and isinstance(top, RunState)
                        and top.player is not None and not top.player.dead):
                    top.debug_skip_room()   # botinn fer um alla hæðina (óháð DEBUG)
                overlay = top is not None and getattr(top, "is_overlay", False)
                self.step_frame(FIXED_DT, bot.events(i, overlay=overlay))
        if screenshot is not None:
            self.save_screenshot(screenshot)
        return 0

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
