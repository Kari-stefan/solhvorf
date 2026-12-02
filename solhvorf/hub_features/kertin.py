"""V26 · Kertin í baðstofunni (PLAN-V3.md, V26): val á stigi Skammdegis.

Virkt aðeins þegar Skammdegi er opið (`meta.skammdegi.open ≥ 1`); á tómri vistun er
baðstofan bæti fyrir bæti óbreytt. Í `--smoke` er einingin óvirk (botinn velur ekkert
stig: `--smoke` notar stig 0, eða `--skammdegi N`).

- Hlutur með „[E] Kertin“ á reitnum `SLOTS["kertin"]` (sunnan við kertisenda borðsins).
- Í glugganum (`SLOTS["gluggi"]`) standa `max_level` smákerti í röð, 1 px hvert með 1 px
  bili, í sama lit og kertið á borðinu (vax „w“, stjaki „G“, logi eins og loginn þar);
  jafnmörg loga og hæsta stig sem hefur verið sigrað (`max(best)`). Vaxið er bakað á
  kyrrstæðu mynd herbergisins, logarnir eru á emissive-laginu.
- Spjaldið (rammi Ömmu, `layout.AMMA`): `max_level` kerti í röð (logandi = sigrað, dauft =
  læst), A/D velur 0 til `open` og valið vistast strax; texti valins stigs: „Stig {n} ·
  {name}“, reglan, breytingin og „Laun: +{pct}% silfur“; stig 0: „Venjuleg nótt“. Tvær
  neðstu línur spjaldsins eru seed-innsláttur V44 („Seed“ og „Síðasta seed“,
  `hub_features/seed.py: SeedEntry`). Dyrnar byrja run strax með síðasta vali.
- Vopnakistan: „Skammdegi {n}“ hægra megin í línu hvers vopns sem hefur sigrað stig ≥ 1.
"""

import pygame
from pygame.math import Vector2

from .. import strings
from ..config import COLORS, PALETTE, UI
from ..ui import layout
from ..world import skammdegi
from . import SLOTS, HubFeature

PANEL_ID = "kertin"
PROMPT_KEY = "kertin"
LA = layout.AMMA

# ── Smákertin í glugganum (hnit innan gluggans, 28 × 18; sprite hub_gluggi) ──
CANDLE_X0 = 2                   # dálkur fyrsta kertis: 13 kerti × 2 px − 1 = 25 px
CANDLE_STEP = 2                 # 1 px kerti og 1 px bil
WAX_ROWS = (13, 14)             # vaxið: neðsta röð rúðanna og karmurinn
HOLDER_ROW = 15                 # stjakinn á syllunni
FLAME_ROW = 12                  # kjarni logans
TIP_ROW = 11                    # toppurinn flöktir
WAX = PALETTE["w"]              # sömu litir og kertið á borðinu (hub_kerti)
HOLDER = PALETTE["G"]
FLAME_CORE = (255, 200, 110)    # sami logi og kertið á borðinu (states/hub.py)
FLAME_TIP = (200, 120, 50)
FLICKER_MS = 120

# ── Spjaldið (skjáhnit 1280 × 720) ───────────────
ROW_PITCH = 56
ROW_TOP = 172
CELL_H = 140
CANDLE_SCALE = 6                # hub_kerti (3 × 5) stækkað
CANDLE_BOTTOM = 280
FLAME_PX = CANDLE_SCALE         # einn pixill logans
NUMBER_DY = 16                  # talan undir kertinu
NUMBER_SIZE = 16
GLOW_RADIUS = 30
GLOW_ALPHA = 150
LOCKED_TINT = (70, 70, 84)
FOCUS_INSET = 4
TEXT_X = 640
TEXT_W = 720
LEVEL_Y, LEVEL_SIZE = 346, 28
RULE_Y, RULE_SIZE = 388, 22
CHANGE_Y, CHANGE_SIZE, CHANGE_LINES, CHANGE_PITCH = 424, 18, 2, 24
REWARD_Y, REWARD_SIZE = 486, 18
WEAPON_TAG = {"dx": 24, "dy": 60, "size": 18}     # hægrijafnað í línu vopnsins


class Kertin(HubFeature):
    order = 100
    panel_id = PANEL_ID

    def __init__(self, hub):
        super().__init__(hub)
        self.prop = None
        self._cache = {}
        self._close = None
        self._seed_entry = None         # ── V44 ── línurnar Seed og Síðasta seed

    # ── Staða ─────────────────────────────────────
    @property
    def save(self):
        game = getattr(self.hub, "game", None)
        return getattr(game, "save_data", None)

    def active(self):
        game = getattr(self.hub, "game", None)
        if game is None or getattr(game, "smoke", False):
            return False
        return skammdegi.is_open(self.save)

    def lit_count(self):
        """Kertin sem loga: hæsta stig sem hefur verið sigrað."""
        return min(skammdegi.best_max(self.save), skammdegi.max_level())

    def window_candles(self):
        """Heimshnit (x, efsta vaxröð) smákertanna, max_level talsins."""
        wx, wy, _w, _h = SLOTS["gluggi"]["rect"]
        return [(wx + CANDLE_X0 + CANDLE_STEP * i, wy + WAX_ROWS[0])
                for i in range(skammdegi.max_level())]

    # ── Hlutur og herbergið ───────────────────────
    def props(self):
        from ..states.hub import HubProp
        self.prop = HubProp(Vector2(SLOTS["kertin"]["pos"]), PROMPT_KEY,
                            on_use=lambda _p: self.hub.open_panel(PANEL_ID))
        return [self.prop]

    def room_key(self):
        return (PANEL_ID, skammdegi.max_level())

    def bake_room(self, surf, assets):
        room = self.hub.room
        wax, holder = pygame.Color(WAX), pygame.Color(HOLDER)
        wx, wy, _w, _h = SLOTS["gluggi"]["rect"]
        for x, _y in self.window_candles():
            for row in WAX_ROWS:
                surf.fill(wax, (*room.xy(x, wy + row), 1, 1))
            surf.fill(holder, (*room.xy(x, wy + HOLDER_ROW), 1, 1))

    def draw_emissive(self, surf, cam, alpha):
        lit = self.lit_count()
        if lit <= 0:
            return
        ox, oy = cam
        wy = SLOTS["gluggi"]["rect"][1]
        t = self.hub.room.t_ms if getattr(self.hub, "room", None) is not None else 0.0
        step = int(t // FLICKER_MS)
        for i, (x, _y) in enumerate(self.window_candles()[:lit]):
            surf.fill(FLAME_CORE, (x - ox, wy + FLAME_ROW - oy, 1, 1))
            if (step + i * 3) % 4:                      # toppurinn flöktir
                surf.fill(FLAME_TIP, (x - ox, wy + TIP_ROW - oy, 1, 1))

    # ── Spjaldið ──────────────────────────────────
    def on_panel_open(self):
        self._close_button()
        self.seed_entry().reset()       # ── V44 ──

    def seed_entry(self):
        """── V44 ── línurnar „Seed“ og „Síðasta seed“ neðst í spjaldinu."""
        if self._seed_entry is None:
            from .seed import KERTIN_ROWS, SeedEntry
            self._seed_entry = SeedEntry(self.hub, KERTIN_ROWS)
        return self._seed_entry

    def _close_button(self):
        if self._close is None:
            from ..ui.widgets import CloseButton
            self._close = CloseButton()
        return self._close

    def selected(self):
        return skammdegi.state(self.save)[1]

    def select(self, n):
        """Velur stig n (klemmt 0..open) og vistar strax; True ef valið breyttist."""
        before = self.selected()
        after = skammdegi.select(self.save, n)
        if after == before:
            return False
        game = self.hub.game
        if hasattr(game, "save"):
            game.save()
        return True

    def candle_rect(self, n):
        """Reitur kertis n (1..max_level) á spjaldinu."""
        count = skammdegi.max_level()
        lx, _ly, lw, _lh = LA["list"]["rect"]
        x0 = lx + (lw - count * ROW_PITCH) // 2
        return pygame.Rect(x0 + (n - 1) * ROW_PITCH, ROW_TOP, ROW_PITCH, CELL_H)

    def handle_panel_input(self, inp):
        from ..ui.widgets import UI_BACK, UI_MOVE, close_requested, play_ui
        game = self.hub.game
        button = self._close_button()
        button.hover(inp.mouse_pos)
        if close_requested(inp, button):
            play_ui(game, UI_BACK)
            self.hub.close_panel()
            return
        if self.seed_entry().handle(inp):       # ── V44 ── Enter: run byrjað með seed
            return
        n = self.selected()
        if inp.pressed("move_left"):
            n -= 1
        if inp.pressed("move_right"):
            n += 1
        if inp.pressed("primary"):
            mouse = tuple(inp.mouse_pos)
            for k in range(1, skammdegi.state(self.save)[0] + 1):    # aðeins opin kerti
                if self.candle_rect(k).collidepoint(mouse):
                    n = k
                    break
        if n != self.selected() and self.select(n):
            play_ui(game, UI_MOVE)

    def _img(self, key, build):
        img = self._cache.get(key)
        if img is None:
            img = build()
            self._cache[key] = img
        return img

    def _candle_img(self, state):
        """Kertið á spjaldinu: "lit"/"unlit" (hub_kerti stækkað) eða "locked" (dauft)."""
        def build():
            from ..states.achievements import scaled, trimmed
            assets = self.hub.game.assets
            img = scaled(trimmed(assets.sprite("hub_kerti")), CANDLE_SCALE)
            if state == "locked":
                img = img.copy()
                img.fill(LOCKED_TINT, special_flags=pygame.BLEND_RGB_MULT)
            return img
        return self._img(("candle", "locked" if state == "locked" else "open"), build)

    def _glow(self):
        def build():
            from ..states.achievements import soft_glow
            return soft_glow(FLAME_CORE, GLOW_RADIUS, GLOW_ALPHA)
        return self._img("glow", build)

    def _chrome(self):
        def build():
            from ..states.achievements import Chrome
            from ..states.hub import P25_TITLE_GLOW
            S = strings.SKAMMDEGI_UI
            return Chrome(self.hub.game.assets, S["title"], LA["title"], S["hint"], LA["hint"],
                          layout.DIM_ALPHA, glow_color=P25_TITLE_GLOW)
        return self._img("chrome", build)

    def draw_panel(self, surf):
        from ..ui.widgets import draw_panel, draw_text
        from ..states.achievements import notched_ring, wrap_text
        game = self.hub.game
        assets = game.assets
        t = self.hub.room.t_ms if getattr(self.hub, "room", None) is not None else 0.0
        self._chrome().draw(surf, t)
        draw_panel(surf, LA["list"]["rect"])
        self._close_button().draw(surf, assets)
        open_, sel, _best = skammdegi.state(self.save)
        lit = self.lit_count()
        step = int(t // FLICKER_MS)
        for n in range(1, skammdegi.max_level() + 1):
            cell = self.candle_rect(n)
            locked = n > open_
            img = self._candle_img("locked" if locked else "open")
            r = img.get_rect(midbottom=(cell.centerx, CANDLE_BOTTOM))
            if n <= lit:
                glow = self._glow()
                surf.blit(glow, glow.get_rect(center=(cell.centerx, r.top - FLAME_PX)))
            surf.blit(img, r)
            if n <= lit:
                fx = cell.centerx - FLAME_PX // 2
                surf.fill(FLAME_CORE, (fx, r.top - 2 * FLAME_PX, FLAME_PX, 2 * FLAME_PX))
                tall = (step + n * 3) % 4 != 0
                tip = (2 if tall else 1) * FLAME_PX
                surf.fill(FLAME_TIP, (fx, r.top - 2 * FLAME_PX - tip, FLAME_PX, tip))
            color = (COLORS["focus"] if n == sel else
                     UI["text_dim"] if locked else UI["text"])
            draw_text(surf, assets, str(n), (cell.centerx, CANDLE_BOTTOM + NUMBER_DY),
                      NUMBER_SIZE, color)
            if n == sel:
                notched_ring(surf, pygame.Color(COLORS["focus"]),
                             cell.inflate(-2 * FOCUS_INSET, -2 * FOCUS_INSET))
        self._draw_level_text(surf, assets, sel, wrap_text, draw_text)
        self.seed_entry().draw(surf, assets, t)         # ── V44 ──

    def level_lines(self, n):
        """Textinn sem spjaldið sýnir fyrir stig n: [(hlutverk, texti)]."""
        S = strings.SKAMMDEGI_UI
        if n <= 0:
            return [("level", S["level0"])]
        text = strings.SKAMMDEGI_TEXT[n]
        return [("level", S["level"].format(n=n, name=text["name"])),
                ("rule", text["rule"]),
                ("change", text["change"]),
                ("reward", S["reward"].format(pct=skammdegi.silver_pct(n)))]

    def _draw_level_text(self, surf, assets, n, wrap_text, draw_text):
        for role, text in self.level_lines(n):
            if role == "level":
                draw_text(surf, assets, text, (TEXT_X, LEVEL_Y), LEVEL_SIZE, UI["text"])
            elif role == "rule":
                draw_text(surf, assets, text, (TEXT_X, RULE_Y), RULE_SIZE, UI["text"])
            elif role == "change":
                font = assets.font(CHANGE_SIZE)
                for k, line in enumerate(wrap_text(font, text, TEXT_W, CHANGE_LINES)):
                    draw_text(surf, assets, line, (TEXT_X, CHANGE_Y + k * CHANGE_PITCH),
                              CHANGE_SIZE, UI["text_dim"])
            else:
                draw_text(surf, assets, text, (TEXT_X, REWARD_Y), REWARD_SIZE, UI["ok"])

    # ── Vopnakistan ───────────────────────────────
    def draw_panel_overlay(self, panel_id, surf):
        if panel_id != "weapons":
            return
        from ..states.hub import WEAPON_ORDER
        from ..ui.widgets import draw_text
        best = skammdegi.state(self.save)[2]
        if not best:
            return
        assets = self.hub.game.assets
        S = strings.SKAMMDEGI_UI
        for i, wid in enumerate(WEAPON_ORDER):
            n = best.get(wid, 0)
            if n < 1:
                continue
            rect = self.hub.weapon_row_at(i)   # ── V28 ── skrun
            if rect is None:
                continue
            draw_text(surf, assets, S["weapon_best"].format(n=n),
                      (rect.right - WEAPON_TAG["dx"], rect.y + WEAPON_TAG["dy"]),
                      WEAPON_TAG["size"], PALETTE["y"], "right")


FEATURE = Kertin
