"""CrossroadsState: Krossgötur milli hæða (v3 · V24; sama snið og states/event.py).

Yfirlag sem frystir RunState (opnað af `addons/v24_krossgotur.py` þegar Sunna notar
stigann). `enter(run=, addon=, cards=[(gjöf, kvöð), (gjöf, kvöð)])`.

Skjárinn: titillinn „KROSSGÖTUR“ með bjarma, ein lína, tvö spjöld (gjöfin efst í gulllit,
kvöðin neðst í UI["text_dim"] með tákni sínu; aldrei rautt: kvöð er ekki árás), álfurinn
milli spjaldanna, þriðji hnappurinn „Þegja til dögunar“ og ábendingin neðst.

Inntak: [1] [2] velja spil, [3] þegir, Esc þegir; A/D (örvar) og S/W færa fókus milli
spjaldanna og „Þegja“, Enter velur, mús velur með smelli. Val lokar skjánum STRAX.
Niðurstaðan fer í `addon.resolve(cards, choice)` í `exit`, nákvæmlega einu sinni, svo
yfirlag sem lokast án vals (Esc, eða smoke-tikkið poppar það) gildir sem „Þegja“.

Kyrrstæð lög (dimma, titill, lína, efni spjaldanna, álfurinn) eru teiknuð einu sinni í
cache; aðeins rammar í fókus, númerareitir og örlítil hreyfing álfsins breytast.
"""

import math

import pygame

from .. import strings
from ..config import COLORS, PALETTE, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.widgets import (PX, UI_BACK, UI_MOVE, UI_SELECT, anchored_rect, blit_panel,
                          glow_text, mix, play_ui, snap)
from ..world import crossroads as cw
from .base import GameState
from .rune_choice import wrap_text

PICK_ACTIONS = ("pick_1", "pick_2", "pick_3")
SILENCE = 2                         # vísir „Þegja til dögunar“ (takki 3)
MS_PER_S = 1000.0

# ── Útlit (1280 × 720, allt á 2 px neti) ──────────
TITLE_POS = (640, 84)
TITLE_SIZE = 44
TITLE_GLOW = PALETTE["c"]           # álfaljós
ORNAMENT_Y = 114
ORNAMENT_HALF_W = 170
LINE_POS = (640, 144)
LINE_SIZE = 22
LINE_COLOR = mix(UI["text_dim"], UI["text"], 0.35)
CARD_SIZE = (400, 256)
CARD_XS = (176, 704)
CARD_Y = 184
CARD_PAD = 18
BADGE = 30                          # númerareitur efst til vinstri
BADGE_SIZE = 22
NAME_SIZE = 26
NAME_GAP = 14
TEXT_SIZE = 22
TEXT_LINE_H = 28
GIFT_TEXT_Y = 66
DIVIDER_Y = 134
CURSE_Y = 152                       # efri brún táknsins (×4) og miðja nafnsins
CURSE_ICON_SCALE = 4
CURSE_TEXT_Y = 190
GIFT_NAME_COLOR = PALETTE["y"]      # gjöfin í gulllit
GIFT_TEXT_COLOR = PALETTE["Y"]
CURSE_COLOR = UI["text_dim"]        # kvöðin dauf, aldrei rauð
DIVIDER_COLOR = UI["line"]
SILENCE_RECT = pygame.Rect(340, 470, 600, 72)
SILENCE_LABEL_DY = 22               # lóðrétt miðja heitisins frá efri brún
SILENCE_TEXT_DY = 50                # lóðrétt miðja skýringarinnar
HINT_POS = (640, 606)
HINT_SIZE = 22
ELF_SCALE = 6
ELF_CENTER = (640, CARD_Y + CARD_SIZE[1] // 2)
ELF_BOB_S = 2.6                     # álfurinn lyftist um PX á þessum tíma
ELF_HALO_R = 96
ELF_HALO_ALPHA = 70
EYE_DIM = (150, 150, 150)


def card_rect(i):
    return pygame.Rect(CARD_XS[i], CARD_Y, *CARD_SIZE)


def option_rect(i):
    """Rammi kosts i: spjöld 0 og 1, „Þegja“ 2."""
    return SILENCE_RECT.copy() if i == SILENCE else card_rect(i)


def _radial(color, radius, alpha, steps=16, falloff=1.5):
    c = pygame.Color(color)
    img = pygame.Surface((2 * radius, 2 * radius), pygame.SRCALPHA)
    img.fill((c.r, c.g, c.b, 0))
    for k in range(steps):
        t = 1.0 - k / steps
        a = int(alpha * (1.0 - t) ** falloff)
        pygame.draw.circle(img, (c.r, c.g, c.b, min(255, a)), (radius, radius),
                           max(1, int(radius * t)))
    return img


class CrossroadsState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.run = None
        self.addon = None
        self.cards = []
        self.focus = 0
        self.age_ms = 0.0
        self.choice = None              # vísir spils sem var valið (None = þögn)
        self.done = False               # val (eða lokun) hefur farið fram
        self.resolved = False           # addon.resolve hefur verið kallað
        self.result = None              # (gjöf, kvöð) eða None
        self._last_card = 0
        self._mouse = None
        self._static = None
        self._cards_img = {}
        self._texts = {}

    # ── Líftími ───────────────────────────────────
    def enter(self, run=None, addon=None, cards=(), **kwargs):
        self.run = run
        self.addon = addon
        self.cards = [tuple(c) for c in cards][:SILENCE]
        self.focus = 0 if self.cards else SILENCE
        self.age_ms = 0.0
        self.choice = None
        self.done = False
        self.resolved = False
        self.result = None
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None

    def exit(self):
        self.done = True
        self._resolve()
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    def _resolve(self):
        if self.resolved:
            return
        self.resolved = True
        if self.addon is not None:
            self.result = self.addon.resolve(self.cards, self.choice)

    # ── Aðgerðir ──────────────────────────────────
    def options(self):
        """Vísar kostanna í röð: spjöldin og svo „Þegja“."""
        return list(range(len(self.cards))) + [SILENCE]

    def choose(self, i):
        """Spil i (0, 1) eða SILENCE. Skjárinn lokast strax og valið gildir."""
        if self.done or (i != SILENCE and not 0 <= i < len(self.cards)):
            return False
        self.choice = None if i == SILENCE else i
        self.focus = i
        play_ui(self.game, UI_SELECT)
        self._close()
        return True

    def close(self):
        """Esc: þagað til dögunar."""
        if self.done:
            return
        self.choice = None
        play_ui(self.game, UI_BACK)
        self._close()

    def _close(self):
        self.done = True
        if self.game is not None and self.game.stack.top is self:
            self.game.stack.pop()       # exit → _resolve
        else:
            self._resolve()

    # ── Inntak og uppfærsla ───────────────────────
    def _set_focus(self, i):
        if i == self.focus:
            return
        self.focus = i
        if i != SILENCE:
            self._last_card = i
        play_ui(self.game, UI_MOVE)

    def handle_input(self, inp):
        if self.done:
            return
        for i, action in enumerate(PICK_ACTIONS):
            if inp.pressed(action) and (i == SILENCE or i < len(self.cards)):
                self.choose(i)
                return
        if inp.pressed("pause"):
            self.close()
            return
        n = len(self.cards)
        if inp.pressed("move_left") and n:
            self._set_focus(0)
        if inp.pressed("move_right") and n:
            self._set_focus(min(1, n - 1))
        if inp.pressed("move_down"):
            self._set_focus(SILENCE)
        if inp.pressed("move_up") and n and self.focus == SILENCE:
            self._set_focus(min(self._last_card, n - 1))
        mouse = tuple(inp.mouse_pos)
        if self._mouse is not None and mouse != self._mouse:
            for i in self.options():
                if option_rect(i).collidepoint(mouse):
                    self._set_focus(i)
                    break
        self._mouse = mouse
        if inp.pressed("primary"):
            for i in self.options():
                if option_rect(i).collidepoint(mouse):
                    self.choose(i)
                    return
        if inp.pressed("confirm"):
            self.choose(self.focus)

    def update(self, dt):
        self.age_ms += dt * MS_PER_S
        if self.game is not None:
            self.game.events.flush()

    # ── Cache ─────────────────────────────────────
    def _text(self, text, size, color):
        key = (text, size, tuple(pygame.Color(color)))
        img = self._texts.get(key)
        if img is None:
            if len(self._texts) > 64:
                self._texts.clear()
            img = self.game.assets.font(size).render(text, True, pygame.Color(color))
            self._texts[key] = img
        return img

    def _build_static(self):
        assets = self.game.assets
        C = strings.CROSSROADS
        layer = pygame.Surface(WINDOW, pygame.SRCALPHA)
        layer.fill((0, 0, 0, layout.DIM_ALPHA))
        # Skraut undir titli (eins og atburðir).
        oc = pygame.Color(TITLE_GLOW)
        cx = WINDOW[0] // 2
        for x in range(cx - ORNAMENT_HALF_W, cx + ORNAMENT_HALF_W, PX):
            d = abs(x - cx) / ORNAMENT_HALF_W
            if abs(x - cx) > 10:
                layer.fill((oc.r, oc.g, oc.b, int(200 * (1.0 - d) ** 0.7)),
                           (x, ORNAMENT_Y, PX, PX))
        for dx, dy in ((0, -2), (-2, 0), (0, 0), (2, 0), (0, 2)):
            layer.fill(oc, (cx + dx - 1, ORNAMENT_Y + dy, PX, PX))
        img = assets.font(LINE_SIZE).render(C["line"], True, pygame.Color(LINE_COLOR))
        layer.blit(img, anchored_rect(img.get_size(), LINE_POS))
        halo = _radial(TITLE_GLOW, ELF_HALO_R, ELF_HALO_ALPHA)
        layer.blit(halo, halo.get_rect(center=ELF_CENTER))
        hint = assets.font(HINT_SIZE).render(C["hint"], True, pygame.Color(UI["text_dim"]))
        layer.blit(hint, anchored_rect(hint.get_size(), HINT_POS))
        glow, title = glow_text(assets, C["title"], TITLE_SIZE, UI["text"], TITLE_GLOW,
                                spread=14, strength=2)
        base = assets.sprite(cw.ELF_SPRITE, outline=True)
        elf = pygame.transform.scale(base, (base.get_width() * ELF_SCALE,
                                            base.get_height() * ELF_SCALE))
        eyes = assets.sprite(cw.ELF_SPRITE, eyes=True, outline=True)
        eyes = pygame.transform.scale(eyes, elf.get_size())
        eyes.fill(EYE_DIM, special_flags=pygame.BLEND_RGB_MULT)
        silence = pygame.Surface(SILENCE_RECT.size, pygame.SRCALPHA)
        silence.fill((0, 0, 0, 0))
        label = assets.font(NAME_SIZE).render(C["silence"], True, pygame.Color(UI["text"]))
        x0 = CARD_PAD + BADGE + NAME_GAP
        silence.blit(label, anchored_rect(label.get_size(), (x0, SILENCE_LABEL_DY), "left"))
        desc = assets.font(TEXT_SIZE).render(C["silence_text"], True,
                                             pygame.Color(UI["text_dim"]))
        silence.blit(desc, anchored_rect(desc.get_size(), (x0, SILENCE_TEXT_DY), "left"))
        self._static = {"layer": layer, "title": (glow, title, title.get_rect(center=TITLE_POS)),
                        "elf": elf, "eyes": eyes, "silence": silence}

    def card_content(self, i):
        """Efni spjalds i (gegnsæ mynd í stærð spjaldsins, án ramma og númers; cache)."""
        img = self._cards_img.get(i)
        if img is not None:
            return img
        gift, curse = self.cards[i]
        assets = self.game.assets
        w, h = CARD_SIZE
        img = pygame.Surface((w, h), pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        x0 = CARD_PAD + BADGE + NAME_GAP
        g = cw.gift_text(gift)
        name = assets.font(NAME_SIZE).render(g["name"], True, pygame.Color(GIFT_NAME_COLOR))
        img.blit(name, anchored_rect(name.get_size(), (x0, CARD_PAD + BADGE // 2), "left"))
        font = assets.font(TEXT_SIZE)
        wrap_w = w - 2 * CARD_PAD
        for k, line in enumerate(wrap_text(font, g["text"], wrap_w)):
            t = font.render(line, True, pygame.Color(GIFT_TEXT_COLOR))
            img.blit(t, (CARD_PAD, GIFT_TEXT_Y + k * TEXT_LINE_H))
        img.fill(pygame.Color(DIVIDER_COLOR), (CARD_PAD, DIVIDER_Y, w - 2 * CARD_PAD, PX))
        c = cw.curse_text(curse)
        icon = assets.sprite(cw.icon_name(curse), outline=False)
        iw, ih = icon.get_size()
        icon = pygame.transform.scale(icon, (iw * CURSE_ICON_SCALE, ih * CURSE_ICON_SCALE))
        img.blit(icon, (CARD_PAD, CURSE_Y))
        cname = assets.font(NAME_SIZE).render(c["name"], True, pygame.Color(CURSE_COLOR))
        img.blit(cname, anchored_rect(cname.get_size(),
                                      (CARD_PAD + icon.get_width() + NAME_GAP - 2,
                                       CURSE_Y + icon.get_height() // 2), "left"))
        for k, line in enumerate(wrap_text(font, c["text"], wrap_w)):
            t = font.render(line, True, pygame.Color(CURSE_COLOR))
            img.blit(t, (CARD_PAD, CURSE_TEXT_Y + k * TEXT_LINE_H))
        self._cards_img[i] = img
        return img

    # ── Teikning ──────────────────────────────────
    def _pulse(self, period_s, phase=0.0):
        return math.sin(2 * math.pi * (self.age_ms / MS_PER_S / period_s + phase))

    def draw(self, surf, alpha):
        if self._static is None:
            self._build_static()
        st = self._static
        surf.blit(st["layer"], (0, 0))
        glow, title, tr = st["title"]
        glow.set_alpha(int(255 * (0.55 + 0.45 * (0.5 + 0.5 * self._pulse(4.0)))))
        surf.blit(glow, tr)
        surf.blit(title, tr)
        self._draw_elf(surf)
        for i in range(len(self.cards)):
            rect = card_rect(i)
            blit_panel(surf, rect, "focus" if i == self.focus else "normal")
            surf.blit(self.card_content(i), rect)
            self._draw_badge(surf, rect, i)
        blit_panel(surf, SILENCE_RECT, "focus" if self.focus == SILENCE else "normal")
        surf.blit(st["silence"], SILENCE_RECT)
        self._draw_badge(surf, SILENCE_RECT, SILENCE)

    def _draw_badge(self, surf, rect, i):
        focused = i == self.focus
        box = pygame.Rect(rect.x + CARD_PAD, rect.y + CARD_PAD, BADGE, BADGE)
        if i == SILENCE:
            box.y = snap(rect.centery - BADGE // 2)
        color = COLORS["focus"] if focused else UI["line"]
        pygame.draw.rect(surf, pygame.Color(color), box, PX)
        num = self._text(str(i + 1), BADGE_SIZE, COLORS["focus"] if focused else UI["text"])
        surf.blit(num, anchored_rect(num.get_size(), box.center))

    def _draw_elf(self, surf):
        st = self._static
        elf = st["elf"]
        dy = PX * int(round(self._pulse(ELF_BOB_S)))
        r = elf.get_rect(center=ELF_CENTER)
        pos = (r.x - r.x % PX, r.y - r.y % PX + dy)
        surf.blit(elf, pos)
        surf.blit(st["eyes"], pos, special_flags=pygame.BLEND_RGB_ADD)
