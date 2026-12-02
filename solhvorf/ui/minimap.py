"""Minimap: kort yfir herbergi sem hafa sést (kafli 14, HUD-eining 4, og
„Skjár: Pása og kort“).

Lítið kort í HUD (3 px á tile) sem fylgir Sunnu, og stórt kort í pásu
(4 px á tile) og meðan Tab er haldið (8 px á tile). Má flytja inn úr
world/ og config, ekki úr states/.

Áfangi 2 · P10: sérherbergi sem hafa sést fá lítið tákn í miðju (kista, rún, búð,
Elite, Boss; stigi í Boss-sal eftir sigur) á báðum kortum. Fái `draw_small`
klukku (`t`, s) púlsar núverandi herbergi hægt og nýséð herbergi dofna inn; án
`t` er kortið kyrrt. Ekkert er teiknað utan ramma litla kortsins.

v3 · V02: `marks` (heimshnit, sjálfgefið tómt) eru verur sem varðhundurinn merkir;
þær teiknast sem 2 × 2 px punktar í COLORS["danger"] á litla kortinu, innan klippingar.

v3 · V10: `blink` (heimshnit eða None) er næsta tunna meðan Skuggabaldur er á ferli
(GuideDirector setur það): merki í COLORS["focus"] sem blikkar TIMING["low_oil_blink_hz"]
sinnum á sekúndu á litla kortinu (kyrrt án klukku og á stóru kortunum).

v3 · V13: kortið er á 2 px neti viðmótsins: herbergi eru fyllt (dauf fylling í lit
tegundar; núverandi herbergi eins og áður) með 2 px brún, hnit námunduð að sléttum
tölum, punktur Sunnu, tunnumerki og tákn í heilum UI-pixlum. Merki varðhundsins (V02)
eru óbreytt (2 × 2 px á staðnum sem prófin festa).

v3 · V24: `blind` (kvöðin Villuljós): litla kortið teiknar aðeins rammann og stóru kortin
(Tab og pása) ekkert; stiginn bindst samt hæðinni (mark_stairs), svo tákn hans lendi ekki
á rangri hæð.

v3 · V32: leyniherbergi (`floor.secrets`) sjást á kortunum aðeins eftir að þau opnast
(`secret.opened`): fyllt eins og herbergi sem hefur sést, í lit SECRET_COLOR; gólf-tiles
óopnaðs leyniherbergis eru ekki í tiles-lagi stóra kortsins (líka með reveal_all).

v3 · V39 (Marbendill): `show(floor, rooms, secrets=False)` sýnir herbergin (index) á
kortunum þótt þau hafi ekki sést (fyllt eins og séð herbergi, með tákni), og með
`secrets=True` leyniherbergi hæðarinnar þótt þau séu óopnuð (útlína og dauf fylling í
SECRET_COLOR; gólf þeirra fer ekki í tiles-lagið). Gildir aðeins um hæðina sem var gefin;
`clear_shown()` (ný hæð) hreinsar. Ekkert er teiknað utan ramma litla kortsins.
"""

import math

import pygame

from ..config import COLORS, TILE, TIMING, UI
from .layout import HUD, MINIMAP_SCALE, ROOM_COLORS
from .widgets import BORDER_PX, PX, draw_panel, snap
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

ROOM_OUTLINE_PX = PX            # v3 · V13: 2 px brún (var 1)
CURRENT_FILL_DIM = 0.5          # fylling núverandi herbergis: litur tegundar blandaður til hálfs við spjaldið
ROOM_FILL_DIM = 0.82            # v3 · V13: önnur herbergi sem sjást: dauf fylling í lit tegundar
DOT_MIN_PX = 2 * PX             # punktur Sunnu er minnst 4 × 4 px (v3 · V13; var 3)
DOT_BORDER_PX = PX              # dökk brún um punktinn svo hann sjáist á fylltu herbergi
# P10: púls, innkoma herbergja og tákn (sjónrænir fastar)
PULSE_PERIOD_S = 2.4            # hægur púls núverandi herbergis
PULSE_AMP = 0.14                # ± frávik frá CURRENT_FILL_DIM
REVEAL_MS = 400                 # nýséð herbergi dofnar inn úr spjaldlit
ICON_PX_DIV = 2                 # pixill tákns = max(1, scale // 2): 1, 2 og 4 px
ICON_MARGIN = 2                 # táknið teiknast aðeins ef herbergið rúmar það + spássíu
ICON_CACHE_MAX = 128            # tákn í cache (litir breytast meðan herbergi dofnar inn)
MARK_PX = 2                     # v3 · V02: merki varðhundsins, 2 × 2 px
BLINK_MIN_PX = 2 * PX           # v3 · V10: tunnumerkið eins og punkturinn (V13: 4 × 4 px)
SECRET_COLOR = UI["text_dim"]   # v3 · V32: opnað leyniherbergi
ICONS = {                       # 5 × 5 tákn sérherbergja („#“ = pixill í lit tegundar)
    "chest": ("     ",
              "#####",
              "##.##",
              "#####",
              "     "),
    "rune": ("  #  ",
             " # # ",
             "#   #",
             " # # ",
             "  #  "),
    "merchant": ("  #  ",
                 " ### ",
                 "#####",
                 "#####",
                 " ### "),
    "elite": ("# # #",
              "#####",
              "#####",
              "     ",
              "     "),
    "boss": (" ### ",
             "# # #",
             "#####",
             " # # ",
             "     "),
    "stairs": ("    #",
               "   ##",
               "  ###",
               " ####",
               "#####"),
}


def _room_color(room):
    return pygame.Color(ROOM_COLORS.get(room.type, UI["text_dim"]))


def _room_visible(room, reveal_all):
    return reveal_all or room.state != "unseen"


def _grid_rect(x, y, w, h):
    """v3 · V13: rect með horn námunduð niður að sléttum tölum (2 px net)."""
    x0, y0 = snap(x), snap(y)
    return pygame.Rect(x0, y0, max(PX, snap(x + w) - x0), max(PX, snap(y + h) - y0))


def _even_size(n):
    return max(PX, (int(n) + PX - 1) // PX * PX)


class Minimap:
    def __init__(self, assets):
        self.assets = assets
        self._tiles_cache_key = None
        self._tiles_cache = None
        self._icons = {}
        self._seen_floor = None         # id hæðarinnar sem _seen_at á við
        self._seen_at = {}              # herbergi (index) → t (s) þegar það sást, eða None
        self._stairs_floor = None       # id hæðar þar sem stigi er í Boss-sal
        self._stairs_pending = False
        self.marks = []                 # v3 · V02: heimshnit vera sem varðhundurinn merkir
        self.blink = None               # v3 · V10: næsta tunna meðan Skuggabaldur er á ferli
        self.blind = False              # v3 · V24: Villuljós, kortið sýnir aðeins rammann
        self.shown = frozenset()        # v3 · V39: herbergi (index) sem Marbendill sýnir
        self.shown_secrets = False      # v3 · V39: óopnuð leyniherbergi sýnd
        self._shown_floor = None        # v3 · V39: id hæðarinnar sem shown á við

    # ── V39: Marbendill sýnir herbergi ────────────
    def show(self, floor, rooms=(), secrets=False):
        """Herbergin (index) og (secrets) leyniherbergi hæðarinnar sjást á kortunum."""
        if self._shown_floor != id(floor):
            self.shown, self.shown_secrets = frozenset(), False
        self._shown_floor = id(floor)
        self.shown = frozenset(self.shown) | frozenset(int(i) for i in rooms)
        self.shown_secrets = self.shown_secrets or bool(secrets)

    def clear_shown(self):
        self.shown, self.shown_secrets, self._shown_floor = frozenset(), False, None

    def _is_shown(self, floor, room):
        return self._shown_floor == id(floor) and room.index in self.shown

    # ── Hjálparföll ───────────────────────────────
    @staticmethod
    def small_rect():
        return pygame.Rect(HUD["minimap"]["rect"])

    @staticmethod
    def small_view_offset(floor, player_pos, scale=MINIMAP_SCALE):
        """Hliðrun (px í kortinu) efra vinstra horns sýnar litla kortsins.

        Sunna er í miðju, klemmt við jaðra hæðar. Ef hæðin er minni en
        ramminn er hún miðjuð.
        """
        rect = Minimap.small_rect()
        map_w, map_h = floor.w * scale, floor.h * scale

        def axis(center, size, view):
            if size <= view:
                return (size - view) / 2
            return max(0, min(size - view, center - view / 2))

        px = player_pos[0] / TILE * scale
        py = player_pos[1] / TILE * scale
        return int(round(axis(px, map_w, rect.w))), int(round(axis(py, map_h, rect.h)))

    # ── Tákn sérherbergja (P10) ───────────────────
    def mark_stairs(self, floor=None):
        """Stigi birtist í Boss-sal (Boss sigraður): tákn salarins verður stigi.
        Án floor gildir það um hæðina sem er teiknuð næst."""
        if floor is None:
            self._stairs_pending = True
        else:
            self._stairs_floor = id(floor)
            self._stairs_pending = False

    def _bind_stairs(self, floor):
        if self._stairs_pending:
            self.mark_stairs(floor)

    def icon_kind(self, floor, room):
        """Tegund tákns herbergis (eða None): aðeins sérherbergi sem hafa sést (V39: eða
        Marbendill sýnir)."""
        if room.state == "unseen" and not self._is_shown(floor, room):
            return None
        if room.type == "boss" and self._stairs_floor == id(floor):
            return "stairs"
        return room.type if room.type in ICONS else None

    def _icon(self, kind, color, px):
        key = (kind, tuple(color), px)
        img = self._icons.get(key)
        if img is None:
            if len(self._icons) >= ICON_CACHE_MAX:
                self._icons.clear()
            rows = ICONS[kind]
            img = pygame.Surface((len(rows[0]) * px, len(rows) * px), pygame.SRCALPHA)
            img.fill((0, 0, 0, 0))
            for y, row in enumerate(rows):
                for x, ch in enumerate(row):
                    if ch == "#":
                        img.fill(color, (x * px, y * px, px, px))
            self._icons[key] = img
        return img

    def _reveal_k(self, floor, room, t):
        """0 → 1 meðan nýséð herbergi dofnar inn; 1 annars (líka án klukku)."""
        if t is None:
            return 1.0
        if self._seen_floor != id(floor):
            # Fyrsta teikning hæðar: það sem hefur sést er grunnurinn (ekkert dofnar).
            self._seen_floor = id(floor)
            self._seen_at = {r.index: None for r in floor.rooms if r.state != "unseen"}
        if room.state == "unseen":
            return 1.0
        if room.index not in self._seen_at:
            self._seen_at[room.index] = t
        start = self._seen_at[room.index]
        if start is None:
            return 1.0
        k = (t - start) * 1000.0 / REVEAL_MS
        if k >= 1.0:
            self._seen_at[room.index] = None
            return 1.0
        return max(0.0, k)

    def _draw_rooms(self, surf, floor, player_pos, ox, oy, scale, reveal_all, t=None):
        current = floor.room_at(player_pos) if player_pos is not None else None
        panel = pygame.Color(UI["panel"])
        dim = CURRENT_FILL_DIM
        if t is not None:
            dim += PULSE_AMP * math.sin(2 * math.pi * t / PULSE_PERIOD_S)
        px = max(PX, snap(scale // ICON_PX_DIV))     # V13: tákn í heilum UI-pixlum
        for room in floor.rooms:
            if not _room_visible(room, reveal_all) and not self._is_shown(floor, room):
                continue
            r = _grid_rect(ox + room.x * scale, oy + room.y * scale,
                           room.w * scale, room.h * scale)
            color = _room_color(room)
            k = self._reveal_k(floor, room, t)
            if k < 1.0:
                color = panel.lerp(color, k)
            if room is current:     # dempuð fylling eins og á mynd 1; útlínan í lit tegundar
                fill_clipped(surf, color.lerp(panel, dim), r)
            else:                   # V13: öll herbergi sem sjást eru fyllt (daufara)
                fill_clipped(surf, color.lerp(panel, ROOM_FILL_DIM), r)
            pygame.draw.rect(surf, color, r, ROOM_OUTLINE_PX)
            kind = self.icon_kind(floor, room)
            if kind is not None:
                icon = self._icon(kind, color, px)
                iw, ih = icon.get_size()
                if r.w >= iw + 2 * ICON_MARGIN and r.h >= ih + 2 * ICON_MARGIN:
                    ir = icon.get_rect(center=r.center)
                    surf.blit(icon, (snap(ir.x), snap(ir.y)))
        self._draw_secrets(surf, floor, ox, oy, scale,
                           shown=self.shown_secrets and self._shown_floor == id(floor))

    @staticmethod
    def _draw_secrets(surf, floor, ox, oy, scale, shown=False):
        """v3 · V32: opnuð leyniherbergi (fyllt dauft, 2 px brún). V39: `shown`
        (Marbendill): óopnuð líka."""
        secrets = getattr(floor, "secrets", None)
        if not secrets:
            return
        color = pygame.Color(SECRET_COLOR)
        panel = pygame.Color(UI["panel"])
        for secret in secrets:
            if not secret.opened and not shown:
                continue
            x, y, w, h = secret.rect
            r = _grid_rect(ox + x * scale, oy + y * scale, w * scale, h * scale)
            fill_clipped(surf, color.lerp(panel, ROOM_FILL_DIM), r)
            pygame.draw.rect(surf, color, r, ROOM_OUTLINE_PX)

    @staticmethod
    def _draw_dot(surf, player_pos, ox, oy, scale):
        if player_pos is None:
            return
        size = _even_size(max(DOT_MIN_PX, scale))
        cx = ox + int(player_pos[0] / TILE * scale)
        cy = oy + int(player_pos[1] / TILE * scale)
        dot = pygame.Rect(0, 0, size, size)
        dot.center = (cx, cy)
        dot.topleft = (snap(dot.x), snap(dot.y))       # V13: 2 px net
        pygame.draw.rect(surf, pygame.Color(COLORS["bg"]),
                         dot.inflate(2 * DOT_BORDER_PX, 2 * DOT_BORDER_PX))
        pygame.draw.rect(surf, pygame.Color(COLORS["lamp"]), dot)

    def _draw_marks(self, surf, ox, oy, scale):
        """v3 · V02: merki varðhundsins (2 × 2 px í COLORS["danger"])."""
        marks = self.marks
        if not marks:
            return
        color = pygame.Color(COLORS["danger"])
        half = MARK_PX // 2
        for wx, wy in marks:
            x = ox + int(wx / TILE * scale)
            y = oy + int(wy / TILE * scale)
            fill_clipped(surf, color, (x - half, y - half, MARK_PX, MARK_PX))

    def blink_visible(self, t=None):
        """Sést tunnumerkið núna? Kveikt fyrri helming hverrar lotu (low_oil_blink_hz);
        alltaf án klukku."""
        if self.blink is None:
            return False
        if t is None:
            return True
        return (t * TIMING["low_oil_blink_hz"]) % 1.0 < 0.5

    def _draw_blink(self, surf, ox, oy, scale, t=None):
        """v3 · V10: næsta tunna (blink) sem ferningur í COLORS["focus"] með dökkri brún."""
        if not self.blink_visible(t):
            return
        wx, wy = self.blink
        size = _even_size(max(BLINK_MIN_PX, scale))
        box = pygame.Rect(0, 0, size, size)
        cx, cy = ox + int(wx / TILE * scale), oy + int(wy / TILE * scale)
        box.center = (cx, cy)
        box.topleft = (snap(box.x), snap(box.y))       # V13: 2 px net
        pygame.draw.rect(surf, pygame.Color(COLORS["bg"]),
                         box.inflate(2 * DOT_BORDER_PX, 2 * DOT_BORDER_PX))
        pygame.draw.rect(surf, pygame.Color(COLORS["focus"]), box)

    # ── Lítið kort (HUD-eining 4) ─────────────────
    def draw_small(self, surf, floor, player_pos, reveal_all=False, t=None):
        rect = self.small_rect()
        draw_panel(surf, rect)
        if floor is None:
            return
        if self.blind:                  # ── V24 ── aðeins ramminn
            self._bind_stairs(floor)
            return
        inner = rect.inflate(-2 * BORDER_PX, -2 * BORDER_PX)
        vx, vy = self.small_view_offset(floor, player_pos)
        ox, oy = rect.x - vx, rect.y - vy
        old_clip = surf.get_clip()
        surf.set_clip(inner.clip(old_clip) if old_clip else inner)
        self._bind_stairs(floor)
        try:
            self._draw_rooms(surf, floor, player_pos, ox, oy, MINIMAP_SCALE, reveal_all, t)
            self._draw_marks(surf, ox, oy, MINIMAP_SCALE)
            self._draw_dot(surf, player_pos, ox, oy, MINIMAP_SCALE)
            self._draw_blink(surf, ox, oy, MINIMAP_SCALE, t)    # V13: ofan á punktinum
        finally:
            surf.set_clip(old_clip)

    # ── Stórt kort (pása og Tab) ──────────────────
    def _tiles_layer(self, floor, scale, reveal_all):
        """Gólf-tile sem hafa sést (eða öll), fyllt dimmum lit; í cache.

        `floor.seen` stækkar aðeins, svo stærð þess dugar sem lykill.
        """
        secrets = getattr(floor, "secrets", None) or ()          # ── V32 ──
        hidden = {t for s in secrets if not s.opened for t in s.tiles}
        key = (id(floor), scale, bool(reveal_all), len(floor.seen), len(hidden))
        if key == self._tiles_cache_key and self._tiles_cache is not None:
            return self._tiles_cache
        layer = pygame.Surface((floor.w * scale, floor.h * scale), pygame.SRCALPHA)
        layer.fill((0, 0, 0, 0))
        color = pygame.Color(UI["line"])
        if reveal_all:
            tiles = ((tx, ty) for ty in range(floor.h) for tx in range(floor.w))
        else:
            tiles = floor.seen
        for tx, ty in tiles:
            if floor.is_floor_tile(tx, ty) and (tx, ty) not in hidden:
                layer.fill(color, (tx * scale, ty * scale, scale, scale))
        self._tiles_cache_key = key
        self._tiles_cache = layer
        return layer

    def draw_large(self, surf, rect, floor, player_pos, scale, reveal_all=False):
        if floor is None:
            return
        if self.blind:                  # ── V24 ── ekkert kort (ramminn er kallandans)
            self._bind_stairs(floor)
            return
        rect = pygame.Rect(rect)
        map_w, map_h = floor.w * scale, floor.h * scale
        ox = snap(rect.x + (rect.w - map_w) // 2)      # V13: 2 px net
        oy = snap(rect.y + (rect.h - map_h) // 2)
        surf.blit(self._tiles_layer(floor, scale, reveal_all), (ox, oy))
        self._bind_stairs(floor)
        self._draw_rooms(surf, floor, player_pos, ox, oy, scale, reveal_all)
        self._draw_dot(surf, player_pos, ox, oy, scale)
        self._draw_blink(surf, ox, oy, scale)
