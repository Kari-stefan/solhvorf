"""Game: gluggi, þjónustur og fixed-timestep lykkja (kafli 22)."""

import gc
import logging                          # V08
import math
import os
import random
import time
import warnings
import weakref

import pygame

from solhvorf.core import pgcompat  # noqa: F401  (X27: pygame.Window o.fl. á upstream pygame)

# ── V03 ──
from . import content
content.ensure_loaded()         # V03: efnispakkar skrá sig áður en leikurinn les töflurnar

from . import strings
from .audio.audio import AudioManager
from .combat import collision          # V19: stíll viðvarana
from .config import (AUDIO, FIXED_DT, FPS, MAX_FRAME_DT, MAX_STEPS_PER_FRAME, SAVE_PATH,
                     TITLE, UI, WEAPONS, WINDOW, WORLD)
from .core import paths                 # V08: notendamappa vistunar
from .core.events import EventBus
from .core.input import InputManager
from .core import pad as _pad                    # ── V40 ──
from .core.rumble import Rumble                  # ── V40 ──
from .core.state_stack import StateStack
from .core.window import (MOUSE_EVENTS, VIEW_PX, cursor_scale, make_cursor, make_icon,
                          map_event, pick_start_fullscreen, present_rect, usable_area,
                          window_scale)
from .entities.entity import Entity
from .meta.achievements import AchievementManager
from .meta.progression import MetaProgression
from .meta.save import SaveManager
from .meta.stats import StatsTracker
from .meta import unlocks as unlocks_mod   # ── V21 ── opnanir (game.unlocks, game.gating)
from .render.assets import AssetFactory
from .render.fx import PostFX, set_flash_scale     # V19: Skjáleiftur
from .render.renderer import Renderer
from .ui import layout
from .ui.hud import draw_toast
from .ui.widgets import draw_text

MS_PER_S = 1000.0
SEED_MIN, SEED_MAX = 1, 2 ** 31 - 1     # bil run-seeds (Game.new_seed)
MODE_NORMAL, MODE_SEED = "normal", "seed"   # ── V44 ── hvernig run byrjaði (Game.run_mode)
SMOKE_SKIP_STEPS = 450                  # --smoke: skiptitikk á 450 skrefa fresti (smoke_tick)
SMOKE_BIOME_CYCLE = (1, 2, 3)           # --smoke: upphafshæð hvers nýs runs fer í hring
# ── V28 ── --smoke: vopn hvers nýs runs fer í hring (SMOKE_WEAPON_ORDER): gömlu fjögur
# tvisvar, svo nýju vopnin. SMOKE_WEAPON_CYCLE er hvert vopn einu sinni í sömu röð (lyklar
# --smoke-report; test_v03_content: eitt sæti á vopn). Samsetning bylgju 6.
SMOKE_BASE_WEAPONS = ("atgeir", "sax", "slongva", "stafur") * 2   # ── V28 ── gömlu fjögur tvisvar
SMOKE_WEAPON_ORDER = SMOKE_BASE_WEAPONS + tuple(w for w in WEAPONS if w not in SMOKE_BASE_WEAPONS)
SMOKE_WEAPON_CYCLE = tuple(dict.fromkeys(SMOKE_WEAPON_ORDER))
SMOKE_BOSSES = ("natttroll", "jolakottur", "gryla", "djakni", "ormur")   # röð í --smoke-report (── V34 ── V35 ──)
SMOKE_MODES = ("boss", "explore")      # --smoke: hamur runs n (oddatala Boss, slétt könnun)
SMOKE_CROSSROADS_SALT = 0xC0DE          # ── V24 B ── val smoke á Krossgötum (eigið slembi)
SMOKE_BOOT_MAX_STEPS = 2000             # --smoke: BootState fær mest þetta mörg skref
# --benchmark (kafli 27, „Álagspróf“): Boss-salur, 150 óvinir, 100 skot, 1500 agnir, 10 s
BENCH_ENEMIES = 150
BENCH_PROJECTILES = 100
BENCH_PARTICLES = 1500
BENCH_FRAMES = 600                      # 10 s × 60 rammar
BENCH_WARMUP_FRAMES = 60                # ekki taldir (skyndiminni fyllast)
BENCH_LIMIT_MS = 16.6                   # meðaltal yfir þessu → skilakóði 1
BENCH_PERCENTILE = 0.95
BENCH_P99_LIMIT_MS = 25.0               # v3 · V15: --benchmark --audio, 99. hundraðshluti
_DEFAULT_SAVE_PATH = object()           # Game(save_path=...) ekki gefið
_SAVE_LOG = logging.getLogger("solhvorf.save")   # V08: vistun sem bregst
# Aðgerðir sem víxla stillingu hvar sem er (kafli 7): (aðgerð, lykill í settings)
GLOBAL_TOGGLES = (("fullscreen", "fullscreen"), ("debug_fps", "show_fps"),
                  ("mute", "muted"))
# v3 · V09: glugginn (core/window.py hefur stærðirnar og skölunina)
DPI_AWARENESS = ("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")   # SDL les við display.init
FALLBACK_DESKTOP = (1920, 1080)         # ef stærð skjáborðsins fæst ekki
MINIMIZED_FPS = 10                      # Game.run: klukkan meðan glugginn er lágmarkaður
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)               # Alt+Enter: fullscreen
RESIZE_EVENTS = (pygame.VIDEORESIZE, pygame.WINDOWSIZECHANGED)
FOCUS_LOST_EVENTS = (pygame.WINDOWFOCUSLOST, pygame.WINDOWMINIMIZED)
FOCUS_GAINED_EVENTS = (pygame.WINDOWFOCUSGAINED, pygame.WINDOWRESTORED)
WINDOW_BG = (0, 0, 0)                   # utan um ramma skjásins í glugganum
CURSOR_CROSS, CURSOR_ARROW = "cross", "arrow"
# Samsetning bylgju 2 (ákvörðun aðallotu, V09): gluggann má ekki minnka niður fyrir þetta
MIN_WINDOW_SIZE = VIEW_PX               # 640 × 360


class Game:
    def __init__(self, headless=False, save_path=_DEFAULT_SAVE_PATH, audio=None, gating=None,
                 record=None):
        self.headless = bool(headless)
        # ── V21 ── hlið á efni (S5): None = á nema í headless; --smoke N --fresh: True
        self.gating = (not self.headless) if gating is None else bool(gating)
        # ── V27 ── spilunarskráin (core/playlog.py): None = aðeins í Game.play() í glugga
        # (aldrei headless, --smoke, --play, --benchmark né próf); True = á (próf); False = af.
        # SOLHVORF_NO_RECORD=1 slekkur alltaf.
        self.record = record
        # ── V44 ── endurspilun (core/replay.py): Recorder aðeins í Game.play() (eins og V27)
        self.replay_recorder = None
        self.run_mode = MODE_NORMAL    # "normal" / "seed" (start_run); run-saga og runs.jsonl
        self.practice = None           # ── V49 ── æfing (solhvorf/practice.py): --practice SPEC
        self.logic_steps = 0           # fixed-timestep skref alls (events_sha1 endurspilunar)
        self._frame_steps = 0          # skref sem eru byrjuð í núverandi ramma
        self._in_logic = False         # True meðan advance_logic keyrir
        if not self.headless:
            # v3 · V09: skörp mynd á skjá með 125–150 % skölun (á undan display.init).
            os.environ.setdefault(*DPI_AWARENESS)
        # Mixerinn í sniði kafla 17 áður en pygame.init() ræsir hann.
        pygame.mixer.pre_init(AUDIO["sample_rate"], AUDIO["bits"], AUDIO["channels"],
                              AUDIO["buffer"])
        pygame.init()
        # Vistun (kafli 25) er lesin fyrst: glugginn fær vsync eftir stillingunni.
        # headless (próf, --smoke): aðeins í minni nema save_path sé gefið
        # sérstaklega; ekkert er skrifað í save/.
        # ── V08 ── notendamappa (core/paths.py); headless → None (aðeins í minni)
        self._early_toasts = []        # tilkynningar sem koma á undan self.toasts
        self._save_failed_shown = False  # „Ekki tókst að vista“ einu sinni í keyrslu
        if save_path is _DEFAULT_SAVE_PATH:
            # Ákvörðun A: afritun eldri vistunar brást → None og tilkynning einu sinni
            path_notices = []
            save_path = paths.game_save_path(self.headless, notices=path_notices)
            for key, fmt in path_notices:
                self.notify(key, **fmt)
        self.saves = SaveManager(save_path)
        self.save_data = self.saves.load()
        # v3 · V09: ný vistun (engin skrá fannst) ræsir í fullscreen; sjálfgildið helst.
        if not self.headless and getattr(self.saves, "created_new", False):
            self.settings["fullscreen"] = True
            self.save()

        self._fullscreen_on = False    # núverandi ástand gluggans
        self._vsync_on = bool(self.settings["vsync"])   # síðasta vsync sem beðið var um
        # v3 · V09: self.window er birtiflöturinn; self.screen er alltaf 1280 × 720 og
        # allt teiknar á hann. present() skalar hann í gluggann (headless: sami flötur).
        self._fs_setting = None        # fullscreen-stillingin sem var beitt síðast
        self._start_fullscreen = False  # pick_start_fullscreen við ræsingu
        self._minimized = False        # meðan á: engin teikning, present né flip
        self._sdl_window = None        # pygame.Window.from_display_module() (geymt)
        self._target = None            # subsurface gluggans sem skjárinn fer í
        self._target_size = None       # stærð gluggans þegar _target var reiknaður
        self._cursor_key = None        # (tegund, kvarði) bendilsins sem var settur
        self._cursors = {}             # kvarði → pygame.cursors.Cursor
        self.view_k = WINDOW[0] // VIEW_PX[0]          # kvarði heimsins í glugganum
        self.view_rect = pygame.Rect((0, 0), WINDOW)   # rammi skjásins í glugganum
        if self.headless:
            self.screen = pygame.display.set_mode(WINDOW)
            self.window = self.screen
        else:
            self._open_window()
        pygame.display.set_caption(TITLE)

        self.clock = pygame.time.Clock()
        self.stack = StateStack()
        self.input = InputManager()
        self.events = EventBus()
        # ── V40 ── bindingar úr vistuninni (headless: vistun í minni → sjálfgefnar),
        # atburðir tækisins á game.events og titringur stýripinna
        self.input.load_bindings(self.save_data.get("controls"))
        self.input.bus = self.events
        self.rumble = Rumble(self.events, self.input)
        self._cursor_visible = True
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
        self.smoke_weapon_offset = 0   # ── V28 ── --smoke-weapon-offset K: hliðrun vopnahringsins
        self.invariants = None         # qa.invariants.Invariants
        self.siege = None              # qa.siege.SiegeDirector
        self._seed_rng = random.SystemRandom()
        self.show_fps = False
        self.accumulator = 0.0
        self.frame_dt = 0.0
        self._closed = False
        # ── V18 ── varnarhamur viðbóta (AddonHost guard): aðeins í Game.play()
        self.addon_guard = False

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
        self.achievements = AchievementManager(self.events, self.save_data,
                                               content_checks=True)   # ── V21 ──
        self.toasts = []               # opnuð achievements sem bíða toasts; [0] sést núna
        self.toast_ms = 0.0            # hve lengi toasts[0] hefur sést (rauntími ramma)
        # ── V08 ── tilkynningar vistunar: SaveManager.notices og vistun sem brást
        # áður en self.toasts varð til
        for key, fmt in self.saves.notices:
            self.notify(key, **fmt)
        self.toasts.extend(self._early_toasts)
        self._early_toasts = []
        # ── V21 ── opnanir og hlustendur efnispakka: á eftir StatsTracker og
        # AchievementManager, á undan vistunarhlustandanum
        self.unlocks = unlocks_mod.UnlockManager(
            self.events, self.save_data, self.achievements, self.gating,
            toast=lambda entry: unlocks_mod.push_toast(self, entry))
        content.attach(self)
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
        if not self._minimized:        # v3 · V09: lágmarkaður gluggi teiknar ekkert
            self.present()
            pygame.display.flip()
        self._update_cursor()
        if len(self.stack) == 0:
            self.running = False
        return steps

    def advance_logic(self, events, frame_dt=FIXED_DT, steps=None):
        """Rökfræði eins ramma án teikningar (v3 · V06): inntak, víxlar, fixed-timestep
        uppfærslur og audio.update. Skilar fjölda skrefa. `_advance` kallar á þetta og
        teiknar svo; `--smoke-nodraw` (Game.run með draw=False) og V17 nota þetta eitt.

        ── V44 ── `steps` gefið (endurspilun, core/replay.py): nákvæmlega svo mörg skref og
        uppsöfnunin (accumulator) ósnert; annars uppsöfnun eins og áður. `events=None`
        (aðeins endurspilun: afgangur rammans þar sem runið byrjaði): ekkert inntak, aðeins
        skrefin. Upptakan (`replay_recorder`, aðeins í Game.play) fær atburði rammans og
        fjölda skrefa."""
        frame_dt = min(float(frame_dt), MAX_FRAME_DT)
        self.frame_dt = frame_dt
        rec = self.replay_recorder                      # ── V44 ──
        self._in_logic = True
        self._frame_steps = 0
        if rec is not None:
            rec.frame_begin(events)

        inp = self.input
        if events is not None:
            inp.begin_frame()
            inp.menu_mode = not _pad.play_mode(self)    # ── V40 ── tafla pinnans
            for ev in events:
                if ev.type == pygame.QUIT:
                    self.quit()
                else:
                    inp.process_event(ev)
            _pad.dispatch_focus_lost(self)              # ── V40 ── pinni aftengdur: pása

            # F11, F3 og M víxla stillingu hvar sem er í leiknum; hún tekur gildi og vistast.
            for action, key in GLOBAL_TOGGLES:
                if inp.pressed(action):
                    self.toggle_setting(key)

            self.stack.handle_input(inp)

        n = 0
        if steps is None:
            self.accumulator += frame_dt
            while self.accumulator >= FIXED_DT and n < MAX_STEPS_PER_FRAME:
                self._logic_step(inp)
                self.accumulator -= FIXED_DT
                n += 1
            if n >= MAX_STEPS_PER_FRAME and self.accumulator >= FIXED_DT:
                self.accumulator = 0.0      # afgangi er hent (kafli 22)
        else:
            for _ in range(int(steps)):                 # ── V44 ── endurspilun
                self._logic_step(inp)
                n += 1

        self.audio.update(frame_dt)
        self._in_logic = False
        if rec is not None:
            rec.frame_end(n)
        return n

    def _logic_step(self, inp):
        """Eitt fixed-timestep skref (inntak og efsta skjáinn); ── V44 ── talið."""
        self._frame_steps += 1
        self.logic_steps += 1
        inp.update(FIXED_DT)
        self.stack.update(FIXED_DT)

    def _advance(self, frame_dt, events):
        """Einn rammi án flip(): inntak, fixed-timestep uppfærslur og öll teikning.
        v3 · V09: atburðir gluggans fyrst (_window_events); lágmarkað: engin teikning."""
        events = self._window_events(events)
        steps = self.advance_logic(events, frame_dt)
        if self._minimized:
            return steps
        frame_dt = self.frame_dt

        alpha = self.accumulator / FIXED_DT
        self.stack.draw(self.screen, alpha)
        self.fx.update(frame_dt)
        self.fx.draw(self.screen)
        self._draw_toast(frame_dt)
        if self.practice is not None:  # ── V49 ── „Æfing · ekkert vistast“ ofan á allt
            self.practice.draw(self.screen, self.assets)
        if self.show_fps:
            self._draw_debug()
        return steps

    # ── Glugginn (v3 · V09) ───────────────────────
    def _open_window(self):
        """Gluggi 640k × 360k (k = window_scale), RESIZABLE, með tákni; self.screen er
        sér flötur 1280 × 720 í sniði gluggans. Kemst gluggi af kvarða MIN_WINDOW_K ekki
        fyrir er ræst í fullscreen (apply_settings) án þess að stillingin breytist."""
        try:
            pygame.display.set_icon(make_icon())        # á undan set_mode
        except pygame.error:
            pass
        usable = self._usable_area()
        k = window_scale(usable)
        self._start_fullscreen = pick_start_fullscreen(usable)
        size = (VIEW_PX[0] * k, VIEW_PX[1] * k)
        try:
            self.window = pygame.display.set_mode(size, pygame.RESIZABLE,
                                                  vsync=int(self._vsync_on))
        except pygame.error:
            self.window = pygame.display.set_mode(size, pygame.RESIZABLE, vsync=0)
        self._set_minimum_size()
        self.screen = pygame.Surface(WINDOW).convert()
        self._layout()

    def _set_minimum_size(self):
        """Samsetning bylgju 2 (ákvörðun aðallotu, V09): glugginn verður ekki minni en
        MIN_WINDOW_SIZE (640 × 360). set_mode núllar mörkin, svo þetta er kallað eftir
        hvert set_mode (_open_window, _apply_vsync); fullscreen af og á heldur þeim.
        Headless: ekkert."""
        if self.headless:
            return
        try:
            self._get_sdl_window().minimum_size = MIN_WINDOW_SIZE
        except (pygame.error, AttributeError):
            pass

    @staticmethod
    def _usable_area():
        """Nýtanlegt svæði skjás 0 (skjáborðið án verkstiku)."""
        try:
            sizes = pygame.display.get_desktop_sizes()
        except pygame.error:
            sizes = []
        return usable_area(sizes[0] if sizes else FALLBACK_DESKTOP)

    def _layout(self):
        """Rammi skjásins í glugganum (present_rect): glugginn fylltur svörtu einu sinni
        og subsurface rammans geymt í self._target. Gluggi minni en 640 × 360: ramminn
        klipptur við gluggann."""
        self._target = None
        window = self.window
        size = window.get_size()
        self._target_size = size
        k, rect = present_rect(size)
        rect = rect.clip(window.get_rect())
        self.view_k, self.view_rect = k, rect
        if rect.w <= 0 or rect.h <= 0:
            return
        window.fill(WINDOW_BG)
        self._target = window.subsurface(rect)

    def _relayout(self):
        """Glugginn breyttist (stærð, fullscreen, vsync, endurheimt): flöturinn sóttur
        aftur og ramminn reiknaður upp á nýtt."""
        if self.headless:
            return
        surf = pygame.display.get_surface()
        if surf is not None:
            self.window = surf
        self._layout()

    def present(self):
        """self.screen (1280 × 720) í gluggann: skalaður ×k/2 (nearest) í rammann, eða
        blittaður ef ramminn er 1280 × 720. Headless: ekkert. Ekkert nýtt Surface."""
        if self.headless or self._minimized or self.window is self.screen:
            return
        if self.window.get_size() != self._target_size:
            self._layout()
        target = self._target
        if target is None:
            return
        size = target.get_size()
        if size == self.screen.get_size():
            target.blit(self.screen, (0, 0))
            return
        try:
            pygame.transform.scale(self.screen, size, target)
        except ValueError:              # annað snið en skjárinn (á ekki að gerast)
            target.blit(pygame.transform.scale(self.screen, size), (0, 0))

    def _window_events(self, events):
        """Atburðir gluggans á undan InputManager: músaratburðir varpaðir í 1280 × 720
        (aðeins í glugga); Alt+Enter víxlar fullscreen og fer EKKI áfram; breytt stærð
        reiknar rammann aftur; fókus farinn / lágmarkað → _on_focus_lost; fókus kominn /
        endurheimt → _on_focus_gained. Skilar listanum sem fer áfram."""
        out = []
        windowed = self.window is not self.screen
        for ev in events:
            t = ev.type
            if (t == pygame.KEYDOWN and getattr(ev, "key", None) in ENTER_KEYS
                    and getattr(ev, "mod", 0) & pygame.KMOD_ALT):
                self.toggle_setting("fullscreen")
                continue
            if t in MOUSE_EVENTS:
                if windowed:
                    ev = map_event(ev, self.view_rect)
            elif t in RESIZE_EVENTS:
                self._relayout()
            elif t in FOCUS_LOST_EVENTS:
                self._on_focus_lost(minimized=t == pygame.WINDOWMINIMIZED)
            elif t in FOCUS_GAINED_EVENTS:
                self._on_focus_gained()
            out.append(ev)
        return out

    def _on_focus_lost(self, minimized=False):
        """Alt+Tab eða lágmörkun: hljóðið í bið (mute_unfocused) og efsta skjánum sagt
        frá (auto_pause; RunState opnar pásu). Lyklunum sleppir InputManager."""
        if minimized:
            self._minimized = True
        settings = self.settings
        if settings.get("mute_unfocused", True):
            self.audio.pause()
        if settings.get("auto_pause", True):
            hook = getattr(self.stack.top, "on_focus_lost", None)
            if callable(hook):
                hook()

    def _on_focus_gained(self):
        was_minimized = self._minimized
        self._minimized = False
        self.audio.resume()
        if was_minimized:
            self._relayout()

    def _wants_crosshair(self):
        if not self.settings.get("crosshair", True):
            return False
        from .states.hub import HubState
        from .states.run import RunState
        top = self.stack.top
        return isinstance(top, RunState) or (isinstance(top, HubState)
                                             and getattr(top, "panel", None) is None)

    def _update_cursor(self):
        """Miðunarkross í runi og í baðstofunni án spjalds (stillingin crosshair),
        annars ör kerfisins. Settur aðeins þegar tegund eða kvarði breytist."""
        if self.headless:
            return
        visible = self.input.device != "pad"            # ── V40 ── bendillinn falinn með pinna
        if visible != self._cursor_visible:
            self._cursor_visible = visible
            try:
                pygame.mouse.set_visible(visible)
            except pygame.error:
                pass
        if self._wants_crosshair():
            key = (CURSOR_CROSS, cursor_scale(self.view_k))
        else:
            key = (CURSOR_ARROW, None)
        if key == self._cursor_key:
            return
        self._cursor_key = key
        try:
            if key[0] == CURSOR_CROSS:
                cursor = self._cursors.get(key[1])
                if cursor is None:
                    cursor = self._cursors[key[1]] = make_cursor(key[1])
                pygame.mouse.set_cursor(cursor)
            else:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_ARROW)
        except pygame.error:
            pass

    def _get_sdl_window(self):
        if self._sdl_window is None:
            with warnings.catch_warnings():         # úrelt í 2.5.8, en virkar
                warnings.simplefilter("ignore", DeprecationWarning)
                self._sdl_window = pygame.Window.from_display_module()
        return self._sdl_window

    # ── Toast (kafli 14): ofan á alla skjái, eitt í einu ──
    def _on_achievement_unlocked(self, achievement_id=None, **_):
        self.save()                    # kafli 25: vistað þegar achievement opnast
        if achievement_id is not None:
            if not self.toasts:
                self.toast_ms = 0.0
            self.toasts.append(achievement_id)

    def notify(self, key, **fmt):
        """V08: tilkynning ("text", TOAST[key + "_title"], TOAST[key + "_body"]
        .format(**fmt)) aftast í toasts; draw_toast teiknar hana með rauðum ramma. Á
        undan self.toasts (vistun við ræsingu) bíður hún í _early_toasts."""
        entry = ("text", strings.TOAST[key + "_title"],
                 strings.TOAST[key + "_body"].format(**fmt))
        toasts = getattr(self, "toasts", None)
        if toasts is None:
            self._early_toasts.append(entry)
            return entry
        if not toasts:
            self.toast_ms = 0.0
        toasts.append(entry)
        return entry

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

    # ── V18 ── lykkja leikmannsins: villa → villuskýrsla, silfrið vistað, gluggi
    def play(self, max_frames=None, after_boot=None):
        """Lykkja leikmannsins (Game.run án smoke_steps). BootState ef staflinn er tómur;
        install_logging í glugga (headless skrifar engan log); varnarhamur viðbóta
        (addon_guard). Exception í lykkjunni → crash.handle_crash (skýrsla, silfrið
        óskert og vistað, gluggi) og skilakóði 1; eðlileg lok: close() og 0.
        `max_frames` (próf): mest þetta margir rammar. SOLHVORF_CRASH_TEST=<s> kastar
        RuntimeError(crash.CRASH_TEST_MESSAGE) eftir s sekúndur."""
        from .core import crash
        from .core import playlog               # ── V27 ── flytur ekki inn solhvorf.sim
        from .core import replay as replay_mod  # ── V44 ── flytur ekki inn solhvorf.sim
        from .states.boot import BootState
        if not self.headless:
            crash.install_logging(self)
        self.addon_guard = True
        # ── V44 ── á undan spilunarskránni: lína hennar vísar á endurspilunarskrána
        replay_rec = replay_mod.attach(self)    # None ef upptakan er af
        recorder = playlog.attach(self)         # ── V27 ── None ef skráin er af
        crash_after = crash.crash_test_seconds()
        started = time.perf_counter()
        frames = 0
        try:
            if len(self.stack) == 0:
                # ── V49 ── after_boot(game) í stað aðalvalmyndar (æfing, solhvorf/practice.py)
                on_done = None if after_boot is None else (lambda: after_boot(self))
                self.stack.switch(BootState(self), on_done=on_done)  # BootState → MainMenuState
            while self.running and (max_frames is None or frames < max_frames):
                if crash_after is not None and time.perf_counter() - started >= crash_after:
                    raise RuntimeError(crash.CRASH_TEST_MESSAGE)
                fps = MINIMIZED_FPS if self._minimized else FPS     # v3 · V09
                frame_dt = self.clock.tick(fps) / MS_PER_S
                self.step_frame(frame_dt, pygame.event.get())
                if recorder is not None:        # ── V27 ── yfirlög, lýsi, viðbragð
                    recorder.frame()
                frames += 1
        except Exception as exc:
            if replay_rec is not None:          # ── V44 ── á undan villuskýrslunni
                replay_rec.write_crash()
            return crash.handle_crash(self, exc)
        self.close()
        return 0

    def run(self, smoke_steps=None, screenshot=None, invariants=False, siege=False,
            seed=None, draw=True):
        """Leikurinn (smoke_steps=None: Game.play, V18) eða `--smoke N`. Skilar
        skilakóðanum.

        v3 · V06 (aðeins með smoke_steps): `invariants` (--invariants) athugar reglurnar í
        qa/invariants.py eftir hvert skref; `siege` (--smoke-siege) setur umsátrið
        (qa/siege.py) í stað smoke-tikksins og SmokeBot; `seed` (--smoke-seed) er seed
        allra runa og botsins (None = WORLD["fallback_seed"]); `draw=False`
        (--smoke-nodraw) keyrir aðeins advance_logic. Sjálfgildin gefa sömu hegðun og
        áður. Brot í raise-ham: smoke hættir, ein lína prentuð og skilakóðinn er 1.
        Smoke-leiðin grípur engar villur (traceback og 1 í main.py)."""
        code = 0
        inv = None
        if smoke_steps is None:
            code = self.play()                      # ── V18 ──
            if code == 0 and screenshot is not None:
                self.save_screenshot(screenshot)
            return code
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
    def run_benchmark(self, frames=BENCH_FRAMES, warmup=BENCH_WARMUP_FRAMES,
                      frame_times=None):
        """Boss-salur 1. hæðar (fallback_seed) án Boss-bardaga, fyllt upp í
        BENCH_ENEMIES óvini, BENCH_PROJECTILES skot og BENCH_PARTICLES agnir í hverjum
        ramma. Hver rammi er eitt update-skref (FIXED_DT) og öll teikningin, tímasett
        með perf_counter(); flip() og klukkubið (aðeins í glugga) eru utan mælingar.
        Ekkert er vistað á disk. Skilar {"mean_ms", "p95_ms", "min_fps", "frames",
        "enemies", "projectiles", "particles"}. v3 · V15: sé listi `frame_times` gefinn
        fær hann ms hvers talins ramma (--benchmark --audio reiknar 99. hundraðshluta)."""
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
                if frame_times is not None:         # v3 · V15
                    frame_times.append(ms)
            if not self.headless:
                self.present()                      # v3 · V09: skjárinn í gluggann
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
        # v3 · V09: fullscreen aðeins þegar stillingin breytist (fyrsta kall: stillingin
        # EÐA pick_start_fullscreen), svo ræsing í fullscreen á litlum skjá haldist
        # þegar annarri stillingu er breytt.
        fullscreen = bool(settings["fullscreen"])
        if fullscreen != self._fs_setting:
            first = self._fs_setting is None
            self._fs_setting = fullscreen
            self._apply_fullscreen(fullscreen or (first and self._start_fullscreen))
        self.audio.apply_settings(settings)
        # ── V19 ── Aðgengi: Skjáleiftur (öll PostFX-eintök og hvíta bylgjan við dauða
        # Boss) og stíll viðvarana (útlína, kjarni, blikk)
        set_flash_scale(settings.get("flash", 1.0))
        collision.set_telegraph_style(clear=bool(settings.get("clear_warnings", False)),
                                      blink=bool(settings.get("telegraph_blink", True)))
        self.events.emit("settings_changed", settings=dict(settings))
        self.events.flush()

    def _apply_vsync(self, on):
        """Nýtt vsync-gildi: glugginn er búinn til aftur í núverandi stærð (ekki í
        headless) og fullscreen sett aftur ef það var á. Takist það ekki heldur fyrri
        gluggi sér."""
        if on == self._vsync_on:
            return
        self._vsync_on = on
        if self.headless:
            return
        was_fullscreen = self._fullscreen_on
        try:
            self.window = pygame.display.set_mode(self.window.get_size(), pygame.RESIZABLE,
                                                  vsync=int(on))
        except pygame.error:
            return
        self._sdl_window = None
        self._set_minimum_size()       # samsetning bylgju 2: set_mode núllaði mörkin
        self._fullscreen_on = False    # nýr gluggi byrjar ekki í fullscreen
        self._layout()
        if was_fullscreen:
            self._apply_fullscreen(True)

    def _apply_fullscreen(self, on):
        """v3 · V09: fullscreen á skjáborðsstærð (set_fullscreen(desktop=True)) eða
        gluggi 640k × 360k (window_scale) í miðjum skjá. pygame.error: fyrra ástand
        helst."""
        if on == self._fullscreen_on or self.headless:
            return
        try:
            win = self._get_sdl_window()
            if on:
                win.set_fullscreen(desktop=True)
            else:
                win.set_windowed()
                k = window_scale(self._usable_area())
                win.size = (VIEW_PX[0] * k, VIEW_PX[1] * k)
                win.position = pygame.WINDOWPOS_CENTERED
        except (pygame.error, AttributeError):     # X27: AttributeError sem öryggi
            return
        self._fullscreen_on = on
        self._relayout()

    # ── Vistun (kafli 25) og lokun (kafli 21) ─────
    def save(self):
        """Vistar save_data (SaveManager.save); skilar True ef tókst. V08: bregðist
        vistun á disk fer viðvörun í log og „Ekki tókst að vista“ birtist einu sinni
        í keyrslu."""
        ok = self.saves.save(self.save_data)
        if not ok and self.saves.path is not None:
            _SAVE_LOG.warning("Vistun mistókst (%s): %r", self.saves.path,
                              self.saves.last_error)
            if not self._save_failed_shown:
                self._save_failed_shown = True
                self.notify("save_failed",
                            folder=os.path.dirname(os.path.abspath(self.saves.path)))
        return ok

    def _save_on_event(self, **_):
        self.save()

    # ── V19 ── „Eyða vistun“ (Stillingar → Leikur, aðeins úr aðalvalmynd)
    def reset_save(self):
        """Hver efsti lykill vistunarinnar nema settings og version hreinsaður Á STAÐNUM
        úr default_save() (dict .clear() + .update(), listi [:]), svo MetaProgression,
        StatsTracker og AchievementManager haldi tilvísunum sínum; svo vistað. Skilar
        True ef vistun tókst (útfærslan: states/settings.reset_save_data)."""
        from .states.settings import reset_save_data
        return reset_save_data(self)

    def close(self, full_silver=False):
        """Leiknum lokað (lok Game.run, líka eftir QUIT): run í gangi endar sem
        "abandoned" (silfrið lagt inn og atburðurinn afhentur); hafi Sunna dáið en
        Game over ekki opnast er "death" sent (RunState.end_on_close). Svo er vistað.
        V18: `full_silver` (villa í leiknum, crash.handle_crash) leggur silfrið inn
        óskert; skilar niðurstöðu vistunarinnar (None ef þegar lokað)."""
        if self._closed:
            return None
        self._closed = True
        from .states.run import RunState
        for state in list(self.stack.states):
            if isinstance(state, RunState):
                if full_silver:                 # ── V18 ──
                    state.end_on_close(full_silver=True)
                else:
                    state.end_on_close()
        self.events.flush()
        self.audio.stop()
        return self.save()

    def open_hub(self):
        """Baðstofan (kafli 21): aðalvalmynd „Byrja“, Game over og sigurskjár „Í
        baðstofuna“ og pása „Hætta í runi“. Fade og switch í HubState."""
        from .states.hub import HubState
        self.slide()                    # ── V41 ── rennsli (120 ms)
        self.stack.switch(HubState(self))

    def start_run(self, biome_index=None, seed=None, mode=None):
        """Eina leiðin til að byrja run (dyrnar í baðstofunni; smoke og próf).

        Venjulegur leikur: nýtt seed og 1. hæð. --smoke: fallback_seed og upphafshæðin
        fer í hring (SMOKE_BIOME_CYCLE) eftir fjölda runa sem smoke hefur byrjað, og
        vopnið líka (SMOKE_WEAPON_ORDER); venjulegur leikur notar vistaða vopnið.

        ── V44 ── `seed` gefið (seed-línan í baðstofunni): það seed og `mode="seed"`
        (annars `mode` eða "normal"); `run_mode` gildir þetta eina run (run-saga, runs.jsonl,
        best_time_s aðeins í "normal"). Upptakan (`replay_recorder`, aðeins í Game.play)
        byrjar á milli gamla skjásins og RunState.enter."""
        practice = None if self.smoke else self.practice    # ── V49 ── sama æfing aftur
        if practice is not None:
            return practice.restart(self)
        from .states.run import RunState
        if seed is not None:
            seed = int(seed)
            mode = MODE_SEED
        mode = mode or MODE_NORMAL
        self.run_mode = mode
        stats = getattr(self, "stats", None)
        if stats is not None:
            stats.run_mode = mode       # ── V44 ── meta/stats.py les (bútur)
        if biome_index is None:
            biome_index = 1
            if self.smoke:
                biome_index = SMOKE_BIOME_CYCLE[self.smoke_runs % len(SMOKE_BIOME_CYCLE)]
        kwargs = {}
        if self.smoke:
            kwargs["weapon"] = SMOKE_WEAPON_ORDER[(self.smoke_runs + self.smoke_weapon_offset)
                                                % len(SMOKE_WEAPON_ORDER)]     # ── V28 ──
            self.smoke_runs += 1
            if self.smoke_stats is not None:
                self.smoke_stats["mode_runs"][self.smoke_mode()] += 1
        self.fade()
        run = RunState(self)
        kwargs = dict(seed=self.new_seed() if seed is None else seed, biome_index=biome_index,
                      **kwargs)
        rec = self.replay_recorder
        if rec is None:
            self.stack.switch(run, **kwargs)
            return
        # ── V44 ── sama og stack.switch, en upptakan byrjar þegar gamli skjárinn er farinn
        stack = self.stack
        if stack.states:
            stack.states.pop().exit()
        rec.begin(kwargs, mode)
        stack.push(run, **kwargs)
        rec.started(run)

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
            if type(top).__name__ == "CrossroadsState":     # ── V24 B ──
                self._smoke_overlay = None
                return self._smoke_crossroads(run, top)
            while self.stack.top is not run:
                self.stack.pop()
        self._smoke_overlay = None
        if run.player is None or run.player.dead:
            return None
        if self.smoke_mode() == "boss":
            return run.debug_boss_step()
        run.debug_skip_room()           # botinn fer um alla hæðina (óháð DEBUG)
        return "skip_room"

    def _smoke_crossroads(self, run, state):
        """── V24 B ── Krossgötur í smoke: spil eða „Þegja“ valið með eigin slembi
        (seed runsins, hæð og fjöldi runa; endurtakanlegt, snertir enga aðra
        slembiröð). Kefli álfanna opnar rúnaval, sem næsta tikk lokar."""
        options = state.options()
        rng = random.Random((int(run.ctx.seed) * 31 + int(run.ctx.biome_index) * 7
                             + self.smoke_runs) ^ SMOKE_CROSSROADS_SALT)
        state.choose(options[int(rng.random() * len(options)) % len(options)])
        return "crossroads"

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
        lines.append(self.unlocks.report_line())            # ── V21 ──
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

    def fade(self, ms=UI["fade_ms"], iris=None, card=None):
        """Fade milli skjáa: eingöngu sjónrænt, blokkar ekki (kafli 14).

        Kallað rétt ÁÐUR en skipt er um skjá; síðasti rammi dofnar í svart og
        svart svo burt. ── V41 ── iris (staða Sunnu: tuple eða kallanlegt) og card
        ((hæð, biome-id)): render/transitions.py teiknar iris og spjald milli hæða.
        """
        if iris is None and card is None:
            self.fx.start_fade(self.screen.copy(), ms)
        else:
            self.fx.start_fade(self.screen.copy(), ms, iris=iris, card=card)

    def slide(self, direction=1):
        """── V41 ── 120 ms rennsli milli valmyndaskjáa (render/transitions.UI_SLIDE_MS):
        gamla myndin rennur út yfir lifandi nýju myndina (+1 til vinstri, −1 til hægri)."""
        from .render.transitions import UI_SLIDE_MS
        self.fx.start_fade(self.screen.copy(), UI_SLIDE_MS, slide=direction)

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
