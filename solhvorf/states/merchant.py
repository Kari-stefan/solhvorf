"""MerchantState: búð Huldukonunnar (kafli 14, „Aðrir skjáir“; kafli 21).

Overlay sem frystir RunState; listarammi eins og hjá Ömmu. Þrjár línur:
Lýsisflaska, Hjarta og Rún (MERCHANT í config.py). Rúnin sem er til sölu er
`run.merchant_rune` (RunState dregur hana einu sinni á hæð); `run.merchant_sold`
segir hvort hún er seld.
"""

import pygame

from .. import strings
from ..config import COLORS, MERCHANT, RARITY_COLORS, RUNES, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.glyphs import draw_glyph
from ..ui.widgets import (UI_BACK, UI_MOVE, UI_SELECT, draw_panel, draw_text, draw_text_spec,
                          play_ui)
from .base import GameState
from .rune_choice import wrap_text

L = layout.MERCHANT
KINDS = ("flask", "heart", "rune")
ICON_SPRITES = {"flask": "dropi", "heart": "hjarta"}
GRAY_ICON_ALPHA = 170       # hula í lit spjaldsins yfir tákni línu sem er grá


def row_rect(i):
    """Lína i (0..2): (252, 162 + i × 138), 776 × 120."""
    x, y, w, _ = L["list"]["rect"]
    pad = L["row_pad"]
    return pygame.Rect(x + pad, y + pad + i * L["row_pitch"], w - 2 * pad, L["row_h"])


class MerchantState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.run = None
        self.focus = 0
        self._mouse = None
        self._dim = None
        self._icons = {}
        self._gray = None

    # ── Líftími ───────────────────────────────────
    def enter(self, run=None, **kwargs):
        self.run = run
        self.focus = 0
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None

    def exit(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    # ── Staða ─────────────────────────────────────
    @property
    def silver(self):
        return self.run.ctx.silver if self.run is not None else 0

    @property
    def rune_id(self):
        return getattr(self.run, "merchant_rune", None)

    @property
    def rune_sold(self):
        return bool(getattr(self.run, "merchant_sold", False))

    def cost(self, kind):
        return MERCHANT[kind]["cost"]

    def can_buy(self, kind):
        """Hefur leikmaður efni á vörunni og má hann kaupa hana?"""
        run = self.run
        if run is None or self.silver < self.cost(kind):
            return False
        player = run.player
        if kind == "heart":
            return player is not None and player.hp < player.max_hp
        if kind == "flask":
            return player is not None
        return self.rune_id is not None and not self.rune_sold

    # ── Kaup ──────────────────────────────────────
    def buy(self, index):
        if not (0 <= index < len(KINDS)):
            return False
        kind = KINDS[index]
        if not self.can_buy(kind):
            return False
        run = self.run
        cost = self.cost(kind)
        run.ctx.silver -= cost
        player = run.player
        if kind == "flask":
            player.lantern.gain(MERCHANT["flask"]["oil"], "flask")
            item = kind
        elif kind == "heart":
            player.heal(MERCHANT["heart"]["hp"])
            item = kind
        else:
            item = self.rune_id
            run.merchant_sold = True
            run.take_rune(item)
        bus = self.game.events if self.game is not None else None
        if bus is not None:
            bus.emit("silver_changed", silver=run.ctx.silver)
            bus.emit("purchase", kind=kind, id=item, cost=cost)
        return True

    def close(self):
        self.game.stack.pop()

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            play_ui(self.game, UI_BACK)
            self.close()
            return
        n = len(KINDS)
        before = self.focus
        if inp.pressed("move_up"):
            self.focus = (self.focus - 1) % n
        if inp.pressed("move_down"):
            self.focus = (self.focus + 1) % n
        mouse = tuple(inp.mouse_pos)
        if self._mouse is not None and mouse != self._mouse:
            for i in range(n):
                if row_rect(i).collidepoint(mouse):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(self.game, UI_MOVE)
        if inp.pressed("primary"):
            for i in range(n):
                if row_rect(i).collidepoint(mouse):
                    self.focus = i
                    self._select(i)
                    return
        if inp.pressed("confirm"):
            self._select(self.focus)

    def _select(self, index):
        """Enter eða smellur: ui_select og kaup (buy)."""
        play_ui(self.game, UI_SELECT)
        return self.buy(index)

    def update(self, dt):
        if self.game is not None:
            self.game.events.flush()

    # ── Teikning ──────────────────────────────────
    def _icon(self, name):
        img = self._icons.get(name)
        if img is None:
            base = self.game.assets.sprite(name)
            s = L["icon"]["sprite_scale"]
            img = pygame.transform.scale(base, (base.get_width() * s, base.get_height() * s))
            self._icons[name] = img
        return img

    def draw(self, surf, alpha):
        if self._dim is None:
            self._dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
            self._dim.fill((0, 0, 0, layout.DIM_ALPHA))
        surf.blit(self._dim, (0, 0))
        assets = self.game.assets
        M = strings.MERCHANT
        draw_text_spec(surf, assets, M["title"], L["title"], UI["text"])
        draw_text_spec(surf, assets, M["silver"].format(n=self.silver), L["silver"], UI["text"])
        draw_panel(surf, L["list"]["rect"])
        for i, kind in enumerate(KINDS):
            self._draw_row(surf, i, kind)
        draw_text_spec(surf, assets, M["hint"], L["hint"], UI["text_dim"])

    def _draw_row(self, surf, i, kind):
        assets = self.game.assets
        M = strings.MERCHANT
        rect = row_rect(i)
        draw_panel(surf, rect, focused=i == self.focus)
        ok = self.can_buy(kind)
        text_color = UI["text"] if ok else UI["text_dim"]

        ic = L["icon"]
        iw, ih = ic["size"]
        box = pygame.Rect(rect.x + ic["dx"], rect.centery - ih // 2, iw, ih)
        rune_id = self.rune_id
        if kind == "rune":
            name = M["rune"]
            desc = ""
            if rune_id is not None:
                info = strings.RUNES[rune_id]
                name = M["rune_name"].format(name=info["name"])
                desc = info["effect"]
                draw_glyph(surf, rune_id, box, RARITY_COLORS[RUNES[rune_id]["rarity"]],
                           ic["glyph_width"])
        else:
            icon = self._icon(ICON_SPRITES[kind])
            surf.blit(icon, icon.get_rect(center=box.center))
            name = M[kind]
            if kind == "flask":
                desc = M["flask_desc"].format(n=MERCHANT["flask"]["oil"])
            else:
                desc = M["heart_desc"].format(n=MERCHANT["heart"]["hp"])
        if not ok:
            self._gray_over(surf, box, focused=i == self.focus)

        n = L["name"]
        draw_text(surf, assets, name, (rect.x + n["dx"], rect.y + n["dy"]), n["size"],
                  text_color, "left")
        d = L["desc"]
        font = assets.font(d["size"])
        for k, line in enumerate(wrap_text(font, desc, d["wrap"])):
            draw_text(surf, assets, line, (rect.x + d["dx"], rect.y + d["dy"] + k * d["line_h"]),
                      d["size"], UI["text_dim"], "left")

        p = L["price"]
        if kind == "rune" and (self.rune_sold or rune_id is None):
            price, color = M["sold"], UI["text_dim"]
        else:
            price = str(self.cost(kind))
            color = COLORS["focus"] if ok else UI["text_dim"]
        draw_text(surf, assets, price, (rect.right - p["dx"], rect.centery), p["size"], color,
                  "right")

    def _gray_over(self, surf, box, focused):
        """Grá lína: tákninu er drekkt í lit spjaldsins."""
        if self._gray is None or self._gray.get_size() != box.size:
            self._gray = pygame.Surface(box.size, pygame.SRCALPHA)
        fill = pygame.Color(UI["panel_hi"] if focused else UI["panel"])
        self._gray.fill((fill.r, fill.g, fill.b, GRAY_ICON_ALPHA))
        surf.blit(self._gray, box.topleft)
