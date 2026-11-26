"""UI-einingar: Button, Slider, Toggle, textateikning og lóðréttur hnappalisti (kafli 14).

Allt UI er teiknað í 1280 × 720. Fókus fær ramma í UI["focus"] (#FFD166).
"""

import pygame

from .. import strings
from ..config import UI
from .layout import BUTTON_FONT, SETTINGS_ROW

BORDER_PX = 2               # rammi hnappa og spjalda

# Hljóð valmynda (kafli 17)
UI_MOVE, UI_SELECT, UI_BACK = "ui_move", "ui_select", "ui_back"


def play_ui(game, sound_id):
    """Spilar hljóð valmyndar ef game hefur AudioManager (game.audio); annars ekkert."""
    audio = getattr(game, "audio", None)
    if audio is not None:
        audio.play(sound_id)


def draw_text(surf, assets, text, pos, size, color, align="center"):
    """Teiknar texta eftir akkerisreglunni í ui/layout.py; skilar rect."""
    img = assets.font(size).render(text, True, pygame.Color(color))
    rect = img.get_rect()
    x, y = pos
    if align == "right":
        rect.midright = (x, y)
    elif align == "left":
        rect.midleft = (x, y)
    else:
        rect.center = (x, y)
    surf.blit(img, rect)
    return rect


def draw_text_spec(surf, assets, text, spec, color):
    """draw_text með færslu úr layout.py ({"pos", "size", "align"})."""
    return draw_text(surf, assets, text, spec["pos"], spec["size"], color,
                     spec.get("align", "center"))


def draw_panel(surf, rect, focused=False):
    rect = pygame.Rect(rect)
    fill = UI["panel_hi"] if focused else UI["panel"]
    line = UI["focus"] if focused else UI["line"]
    pygame.draw.rect(surf, pygame.Color(fill), rect)
    pygame.draw.rect(surf, pygame.Color(line), rect, BORDER_PX)


class Button:
    def __init__(self, rect, label, on_click=None, enabled=True):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.on_click = on_click
        self.enabled = enabled
        self.focused = False

    def hit(self, pos):
        return self.rect.collidepoint(pos)

    def activate(self):
        if self.enabled and self.on_click is not None:
            self.on_click()

    def draw(self, surf, assets):
        focused = self.focused and self.enabled
        draw_panel(surf, self.rect, focused)
        color = UI["text"] if self.enabled else UI["text_dim"]
        draw_text(surf, assets, self.label, self.rect.center, BUTTON_FONT, color)


# ── Slider og Toggle (línur í SettingsState) ──────
SLIDER_MIN, SLIDER_MAX = 0, 100


def _row_label(surf, assets, rect, label):
    spec = SETTINGS_ROW["label"]
    draw_text(surf, assets, label, (rect.x + spec["dx"], rect.centery), spec["size"],
              UI["text"], "left")


def _row_value(surf, assets, rect, text, color):
    spec = SETTINGS_ROW["value"]
    draw_text(surf, assets, text, (rect.right - spec["right_dx"], rect.centery),
              spec["size"], color, "right")


class Slider:
    """Sleði 0–100 (heiltala): heiti vinstra megin, braut og tala hægra megin."""

    def __init__(self, rect, label, value=0, step=5):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.step = int(step)
        self.focused = False
        self.value = SLIDER_MIN
        self.set(value)

    def set(self, value):
        self.value = int(max(SLIDER_MIN, min(SLIDER_MAX, round(value))))
        return self.value

    def adjust(self, direction):
        return self.set(self.value + self.step * (1 if direction > 0 else -1))

    def track_rect(self):
        spec = SETTINGS_ROW["track"]
        left = self.rect.x + spec["dx"]
        right = self.rect.right - spec["right_dx"]
        r = pygame.Rect(left, 0, right - left, spec["h"])
        r.centery = self.rect.centery
        return r

    def set_from_x(self, x):
        track = self.track_rect()
        span = max(1, track.width - 1)
        t = (x - track.left) / span
        return self.set(SLIDER_MIN + t * (SLIDER_MAX - SLIDER_MIN))

    def hit_track(self, pos):
        """Er pos á brautinni (lárétt) og innan línunnar (lóðrétt)?"""
        track = self.track_rect()
        return (track.left <= pos[0] < track.right
                and self.rect.top <= pos[1] < self.rect.bottom)

    def draw(self, surf, assets):
        draw_panel(surf, self.rect, self.focused)
        _row_label(surf, assets, self.rect, self.label)
        track = self.track_rect()
        pygame.draw.rect(surf, pygame.Color(UI["line"]), track)
        t = (self.value - SLIDER_MIN) / (SLIDER_MAX - SLIDER_MIN)
        fill_w = int(round(track.width * t))
        if fill_w > 0:
            pygame.draw.rect(surf, pygame.Color(UI["focus"]),
                             (track.x, track.y, fill_w, track.height))
        k = SETTINGS_ROW["knob"]
        knob = pygame.Rect(0, 0, k["w"], k["h"])
        knob.center = (track.x + min(fill_w, track.width - 1), track.centery)
        pygame.draw.rect(surf, pygame.Color(UI["text"]), knob)
        _row_value(surf, assets, self.rect, strings.SETTINGS["percent"].format(n=self.value),
                   UI["text"])


class Toggle:
    """Rofi af/á: heiti vinstra megin, rofi og „Á“ / „Af“ hægra megin."""

    def __init__(self, rect, label, value=False):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.value = bool(value)
        self.focused = False

    def toggle(self):
        self.value = not self.value
        return self.value

    def switch_rect(self):
        spec = SETTINGS_ROW["switch"]
        w, h = spec["size"]
        r = pygame.Rect(0, 0, w, h)
        r.midright = (self.rect.right - spec["right_dx"], self.rect.centery)
        return r

    def draw(self, surf, assets):
        draw_panel(surf, self.rect, self.focused)
        _row_label(surf, assets, self.rect, self.label)
        sw = self.switch_rect()
        radius = sw.height // 2
        pygame.draw.rect(surf, pygame.Color(UI["ok"] if self.value else UI["line"]), sw,
                         border_radius=radius)
        knob_x = sw.right - radius if self.value else sw.left + radius
        pygame.draw.circle(surf, pygame.Color(UI["text"] if self.value else UI["text_dim"]),
                           (knob_x, sw.centery), radius - BORDER_PX)
        if self.value:
            _row_value(surf, assets, self.rect, strings.SETTINGS["on"], UI["ok"])
        else:
            _row_value(surf, assets, self.rect, strings.SETTINGS["off"], UI["text_dim"])


# ── Lóðréttur hnappalisti ─────────────────────────
def focused_index(buttons):
    for i, b in enumerate(buttons):
        if b.focused:
            return i
    return -1


def set_focus(buttons, index):
    """Setur fókus á hnapp `index` ef hann er virkur; annars óbreytt."""
    if not (0 <= index < len(buttons)) or not buttons[index].enabled:
        return False
    for i, b in enumerate(buttons):
        b.focused = i == index
    return True


def focus_first(buttons):
    for i, b in enumerate(buttons):
        if b.enabled:
            set_focus(buttons, i)
            return i
    return -1


def _step_focus(buttons, direction):
    n = len(buttons)
    if n == 0:
        return
    start = focused_index(buttons)
    if start < 0:
        focus_first(buttons)
        return
    i = start
    for _ in range(n - 1):
        i = (i + direction) % n
        if buttons[i].enabled:
            set_focus(buttons, i)
            return


def button_list_input(buttons, inp, last_mouse=None, game=None):
    """Lyklaborð og mús fyrir lóðréttan hnappalista.

    W/S færa fókus (og hoppa yfir óvirka hnappa), confirm virkjar hnapp í
    fókus, mús sem hreyfist yfir virkan hnapp færir fókus á hann og
    primary-smellur á virkan hnapp virkjar hann. Skilar núverandi
    músarstöðu, sem kallandinn geymir og sendir aftur inn sem `last_mouse`
    (fókus fylgir músinni aðeins þegar hún hreyfist).

    Með `game`: `ui_move` þegar fókus færist og `ui_select` þegar hnappur er virkjaður.
    """
    before = focused_index(buttons)
    mouse = _button_list_input(buttons, inp, last_mouse, game)
    if game is not None and focused_index(buttons) != before:
        play_ui(game, UI_MOVE)
    return mouse


def _activate(button, game):
    if game is not None and button.enabled:
        play_ui(game, UI_SELECT)
    button.activate()


def _button_list_input(buttons, inp, last_mouse, game):
    mouse = tuple(inp.mouse_pos)
    if last_mouse is not None and mouse != tuple(last_mouse):
        for i, b in enumerate(buttons):
            if b.enabled and b.hit(mouse):
                set_focus(buttons, i)
                break

    if inp.pressed("move_up"):
        _step_focus(buttons, -1)
    if inp.pressed("move_down"):
        _step_focus(buttons, 1)

    if inp.pressed("primary"):
        for i, b in enumerate(buttons):
            if b.enabled and b.hit(mouse):
                set_focus(buttons, i)
                _activate(b, game)
                return mouse

    if inp.pressed("confirm"):
        i = focused_index(buttons)
        if i >= 0:
            _activate(buttons[i], game)
    return mouse
