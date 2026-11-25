"""UI-einingar: Button, textateikning og lóðréttur hnappalisti (kafli 14).

Allt UI er teiknað í 1280 × 720. Fókus fær ramma í UI["focus"] (#FFD166).
"""

import pygame

from ..config import UI
from .layout import BUTTON_FONT

BORDER_PX = 2               # rammi hnappa og spjalda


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


def button_list_input(buttons, inp, last_mouse=None):
    """Lyklaborð og mús fyrir lóðréttan hnappalista.

    W/S færa fókus (og hoppa yfir óvirka hnappa), confirm virkjar hnapp í
    fókus, mús sem hreyfist yfir virkan hnapp færir fókus á hann og
    primary-smellur á virkan hnapp virkjar hann. Skilar núverandi
    músarstöðu, sem kallandinn geymir og sendir aftur inn sem `last_mouse`
    (fókus fylgir músinni aðeins þegar hún hreyfist).
    """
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
                b.activate()
                return mouse

    if inp.pressed("confirm"):
        i = focused_index(buttons)
        if i >= 0:
            buttons[i].activate()
    return mouse
