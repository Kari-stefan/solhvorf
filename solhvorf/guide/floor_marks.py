"""Gólfmerking (v3 · V10): „W A S D“, músartákn og „Bil“ á gólfi upphafsherbergisins.

Í upphafsherbergi 1. hæðar í þremur fyrstu runum (talið með `g:floor:1`–`g:floor:3` í
`meta.hints_seen`; GuideDirector ræður hvenær). Hlutirnir þrír eru í röð `floor_dy` px
fyrir neðan upphafsstað Sunnu, `floor_gap` px á milli miðja, í `PALETTE["g"]` með alpha
`floor_alpha`, án sléttunar, í heimshnitum (skalað ×2 eins og heimurinn). Bakað í
`run.floor_image` á eftir `addons.bake_floor`, aldrei í `floor.surface`.
"""

import pygame

from .. import strings
from ..config import PALETTE
from . import G

MOUSE_SPRITE = "v10_mus"


def mark_images(assets):
    """[mynd] hlutanna þriggja (W A S D, mús, Bil) í PALETTE["g"], án sléttunar."""
    color = pygame.Color(PALETTE["g"])
    font = assets.font(G("floor_text_size"))
    words = strings.GUIDE_WORDS
    out = [font.render(words["floor_move"], False, color)]
    try:
        out.append(assets.sprite(MOUSE_SPRITE, outline=False))
    except KeyError:
        out.append(None)
    out.append(font.render(words["floor_dash"], False, color))
    return out


def mark_centers(start_pos):
    """Miðjur hlutanna þriggja (heims-px) út frá upphafsstað Sunnu."""
    x, y = start_pos
    y += G("floor_dy")
    gap = G("floor_gap")
    return [(x - gap, y), (x, y), (x + gap, y)]


def bake(image, assets, start_pos):
    """Teiknar merkinguna á `image` (afrit gólfmyndarinnar, heimshnit). Skilar fjölda
    hluta sem voru teiknaðir."""
    if image is None or assets is None:
        return 0
    alpha = G("floor_alpha")
    n = 0
    for img, center in zip(mark_images(assets), mark_centers(start_pos)):
        if img is None:
            continue
        rect = img.get_rect(center=(int(round(center[0])), int(round(center[1]))))
        before = img.get_alpha()
        img.set_alpha(alpha)
        image.blit(img, rect)
        img.set_alpha(before)
        n += 1
    return n
