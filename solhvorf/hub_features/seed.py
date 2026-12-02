"""V44 · Seed-innsláttur í baðstofunni (PLAN-V3.md, V44; D9).

Tvær línur: „Seed“ (1–10 tölustafir úr efri röð og talnaborði, Backspace eyðir, Enter byrjar
run strax með því seed: `game.start_run(seed=…)`, `mode="seed"`) og „Síðasta seed“ (Enter
fyllir inn `run_history[0]["seed"]`; óvirk ef sagan er tóm). Tómt svið: Enter gerir ekkert
(dyrnar ráða og seed er slembið). Utan 1–2147483647 (`game.SEED_MIN`, `SEED_MAX`) er hafnað
með „Seed er tala frá 1 upp í 2147483647.“. Innslegið seed gildir eitt run.

- `SeedEntry`: línurnar tvær (inntak og teikning); Kertin (V26, `kertin.py`) teiknar þær neðst
  í spjaldi sínu þegar Skammdegi er opið (`open ≥ 1`).
- `SeedFeature` (FEATURE): meðan Skammdegi er lokað (`open == 0`) og aðeins eftir fyrsta lokið
  run (`run_history` ekki tóm) stendur hlutur með „[E] Seed“ á reitnum `SLOTS["kertin"]` og
  opnar eigið spjald með línunum tveimur. Á tómri vistun er einingin óvirk og baðstofan
  óbreytt. Óvirk í `--smoke`.

Tölustafirnir eru lesnir hráir (`InputManager.typed_keys()`, V40); aðgerðirnar `pick_1`–`pick_3`
gera ekkert í baðstofunni. W/S (`move_up`/`move_down`) velja línu, vinstri smellur á línu
velur hana (og fyllir inn síðasta seed).
"""

import pygame
from pygame.math import Vector2

from .. import strings
from ..config import COLORS, UI
from ..ui import layout
from ..world import skammdegi
from . import SLOTS, HubFeature

PANEL_ID = "seed"
PROMPT_KEY = "seed"
LA = layout.AMMA
SEED_MIN, SEED_MAX = 1, 2 ** 31 - 1         # sama bil og game.SEED_MIN / SEED_MAX
MAX_DIGITS = 10
ROW_SEED, ROW_LAST = 0, 1
ROWS = (ROW_SEED, ROW_LAST)

# Lyklaheiti (pygame.key.name) tölustafa: efri röð og talnaborð
DIGIT_NAMES = {str(d): str(d) for d in range(10)}
DIGIT_NAMES.update({f"[{d}]": str(d) for d in range(10)})
DIGIT_NAMES.update({f"keypad {d}": str(d) for d in range(10)})
ENTER_NAMES = ("return", "enter", "keypad enter")
BACKSPACE_NAMES = ("backspace",)

# ── Teikning (skjáhnit 1280 × 720) ──────────────
LABEL_X = 520               # heiti línunnar, hægrijafnað
VALUE_X = 544               # gildið, vinstrijafnað
VALUE_W = 200               # breidd reitsins
ROW_H = 30
HINT_X = 760                # „Enter: byrja run …“ til hægri við reitinn (í spjaldi Kertanna)
HINT_SIZE = 16
CARET_W = 2
CARET_BLINK_MS = 500
FIELD_BORDER = 2
# Í spjaldi Kertanna: tvær neðstu línurnar (undir launalínunni, y 486)
KERTIN_ROWS = {"y": (518, 546), "size": 18, "error_y": 584, "error_size": 16, "hint": True}
# Eigið spjald (Skammdegi lokað)
OWN_ROWS = {"y": (330, 380), "size": 24, "error_y": 440, "error_size": 18, "hint": False}


def ui_text(key):
    texts = getattr(strings, "SEED_UI", None) or {}
    if key in texts:
        return texts[key]
    from ..content.packs.v44_seed import SEED_UI
    return SEED_UI[key]


def valid_seed(value):
    return isinstance(value, int) and not isinstance(value, bool) and SEED_MIN <= value <= SEED_MAX


def last_seed(save):
    """`run_history[0]["seed"]` ef það er gilt seed, annars None."""
    history = save.get("run_history") if isinstance(save, dict) else None
    if not isinstance(history, list) or not history or not isinstance(history[0], dict):
        return None
    seed = history[0].get("seed")
    return seed if valid_seed(seed) else None


def has_history(save):
    history = save.get("run_history") if isinstance(save, dict) else None
    return isinstance(history, list) and len(history) > 0


class SeedEntry:
    """Línurnar „Seed“ og „Síðasta seed“: inntak (`handle`) og teikning (`draw`)."""

    def __init__(self, hub, spec=KERTIN_ROWS):
        self.hub = hub
        self.spec = spec
        self.text = ""
        self.focus = ROW_SEED
        self.error = False

    @property
    def game(self):
        return getattr(self.hub, "game", None)

    def save(self):
        return getattr(self.game, "save_data", None)

    def last(self):
        return last_seed(self.save())

    def reset(self):
        self.text = ""
        self.focus = ROW_SEED
        self.error = False

    def row_rect(self, row):
        lx, _ly, lw, _lh = LA["list"]["rect"]
        y = self.spec["y"][row]
        return pygame.Rect(lx + 12, y - ROW_H // 2, lw - 24, ROW_H)

    # ── Inntak ────────────────────────────────────
    def type_digit(self, digit):
        if len(self.text) >= MAX_DIGITS:
            return False
        self.text += digit
        self.error = False
        self.focus = ROW_SEED
        return True

    def backspace(self):
        if not self.text:
            return False
        self.text = self.text[:-1]
        self.error = False
        return True

    def fill_last(self):
        last = self.last()
        if last is None:
            return False
        self.text = str(last)
        self.error = False
        self.focus = ROW_SEED
        return True

    def submit(self):
        """Enter í línunni „Seed“: run byrjar strax (True), hafnað (error) eða ekkert."""
        if not self.text:
            return False
        value = int(self.text)
        if not valid_seed(value):
            self.error = True
            return False
        game = self.game
        self.reset()
        game.start_run(seed=value)
        return True

    def handle(self, inp):
        """Inntak rammans. Skilar True ef run byrjaði (baðstofan er farin)."""
        from ..ui.widgets import UI_MOVE, play_ui
        game = self.game
        before = self.focus
        last_ok = self.last() is not None
        if inp.pressed("move_up") or inp.pressed("move_down"):
            if last_ok:
                self.focus = ROW_LAST if self.focus == ROW_SEED else ROW_SEED
        if inp.pressed("primary"):
            mouse = tuple(inp.mouse_pos)
            for row in ROWS:
                if self.row_rect(row).collidepoint(mouse):
                    if row == ROW_LAST:
                        self.fill_last()
                    else:
                        self.focus = ROW_SEED
                    break
        typed = inp.typed_keys() if hasattr(inp, "typed_keys") else []
        for name in typed:
            if name in DIGIT_NAMES:
                self.type_digit(DIGIT_NAMES[name])
            elif name in BACKSPACE_NAMES:
                self.backspace()
            elif name in ENTER_NAMES:
                if self.focus == ROW_LAST:
                    self.fill_last()
                elif self.submit():
                    return True
        if self.focus != before:
            play_ui(game, UI_MOVE)
        return False

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, assets, t_ms=0.0):
        from ..ui.widgets import draw_text
        spec = self.spec
        size = spec["size"]
        last = self.last()
        for row in ROWS:
            y = spec["y"][row]
            focused = row == self.focus
            disabled = row == ROW_LAST and last is None
            color = (UI["text_dim"] if disabled else
                     COLORS["focus"] if focused else UI["text"])
            label = ui_text("seed" if row == ROW_SEED else "last_seed")
            draw_text(surf, assets, label, (LABEL_X, y), size, color, "right")
            if row == ROW_SEED:
                box = pygame.Rect(VALUE_X - 6, y - ROW_H // 2, VALUE_W, ROW_H)
                pygame.draw.rect(surf, pygame.Color(color), box, FIELD_BORDER)
                r = None
                if self.text:
                    r = draw_text(surf, assets, self.text, (VALUE_X, y), size,
                                  UI["text"], "left")
                if focused and int(t_ms // CARET_BLINK_MS) % 2 == 0:
                    x = (r.right + 2) if r is not None else VALUE_X
                    surf.fill(pygame.Color(UI["text"]),
                              (x - x % 2, y - size // 2, CARET_W, size))
                if spec.get("hint"):
                    draw_text(surf, assets, ui_text("hint"), (HINT_X, y), HINT_SIZE,
                              UI["text_dim"], "left")
            else:
                value = str(last) if last is not None else "-"
                draw_text(surf, assets, value, (VALUE_X, y), size,
                          UI["text_dim"] if disabled else UI["text"], "left")
        if self.error:
            draw_text(surf, assets, ui_text("range"), (640, spec["error_y"]),
                      spec["error_size"], UI["danger"])


class SeedFeature(HubFeature):
    order = 100
    panel_id = PANEL_ID

    def __init__(self, hub):
        super().__init__(hub)
        self.prop = None
        self.entry = SeedEntry(hub, OWN_ROWS)
        self._chrome_img = None
        self._close = None

    @property
    def game(self):
        return getattr(self.hub, "game", None)

    def active(self):
        game = self.game
        if game is None or getattr(game, "smoke", False):
            return False
        save = getattr(game, "save_data", None)
        if skammdegi.is_open(save):
            return False                    # línurnar eru í spjaldi Kertanna
        return has_history(save)

    def props(self):
        from ..states.hub import HubProp
        self.prop = HubProp(Vector2(SLOTS["kertin"]["pos"]), PROMPT_KEY,
                            on_use=lambda _p: self.hub.open_panel(PANEL_ID))
        return [self.prop]

    def on_panel_open(self):
        self.entry.reset()
        self._close_button()

    def _close_button(self):
        if self._close is None:
            from ..ui.widgets import CloseButton
            self._close = CloseButton()
        return self._close

    def handle_panel_input(self, inp):
        from ..ui.widgets import UI_BACK, close_requested, play_ui
        button = self._close_button()
        button.hover(inp.mouse_pos)
        if close_requested(inp, button):
            play_ui(self.game, UI_BACK)
            self.hub.close_panel()
            return
        self.entry.handle(inp)

    def _chrome(self):
        if self._chrome_img is None:
            from ..states.achievements import Chrome
            from ..states.hub import P25_TITLE_GLOW
            self._chrome_img = Chrome(self.game.assets, ui_text("seed"), LA["title"],
                                      ui_text("hint"), LA["hint"], layout.DIM_ALPHA,
                                      glow_color=P25_TITLE_GLOW)
        return self._chrome_img

    def draw_panel(self, surf):
        from ..ui.widgets import draw_panel
        t = self.hub.room.t_ms if getattr(self.hub, "room", None) is not None else 0.0
        self._chrome().draw(surf, t)
        draw_panel(surf, LA["list"]["rect"])
        self._close_button().draw(surf, self.game.assets)
        self.entry.draw(surf, self.game.assets, t)


FEATURE = SeedFeature
