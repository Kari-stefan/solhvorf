"""StatsState: tölfræði og run-saga (overlay; kafli 14, „Aðrir skjáir“; kafli 18).

Listarammi Ömmu. Vinstri helmingur (240–640): 20 heildartölur í röð kafla 18.
Hægri (656–1040): „Síðustu runs“, nýjasta efst (dagsetning, vopn, úrslit, hæð,
tími, silfur); W/S skruna um eina línu ef færslurnar rúmast ekki. Esc lokar.

Útlit (áfangi 2 · P25): titill með bjarma og skrautlínu; vinstri dálkurinn í
þremur köflum (runs og bardagar · silfur og tími · annað) með daufum skilrúmum,
lítil tákn við lykiltölur (lukt, verðlaunapeningur, sverð, silfur, stundaglas,
hjarta, eldstæði, logi) og bestu tölurnar (besti sigurtími, lengst náð)
auðkenndar í gulli. Run-sagan er raðir með vopnatákni, lituðu úrslitamerki (sigur
gyllt, dauði rautt, hætt grátt) og skrunstiku hægra megin við rammann. Kyrrstætt
efni er teiknað einu sinni (lag + ein mynd af allri sögunni sem er blittuð eftir
skruni); per ramma: lagið, titillinn, sögugluggi og skrunstikan.

v3 · V19: hægri smellur eða „Loka“ (`CloseButton`, layout.LIST_CLOSE) lokar eins og
Esc; músarhjólið skrunar sögunni um eina línu á hak (`InputManager.wheel`).
"""

from datetime import datetime

import pygame

from .. import config, strings
from ..config import BIOMES, COLORS, PALETTE, UI
from ..sprites import SPRITES
from ..ui import layout
from ..ui.widgets import (UI_BACK, UI_MOVE, CloseButton, blit_panel, close_requested, mix,
                          play_ui)
from .achievements import (Chrome, diamond, fit_scale, fit_text, notched, scaled, soft_glow,
                           trimmed)
from .base import GameState

L = layout.STATS
S = strings.STATS_SCREEN
SECONDS_PER_MINUTE = 60
SECONDS_PER_HOUR = 3600
MS_PER_S = 1000.0
PX = 2
# Röð talnanna (kafli 18) = röð strings.STATS_LABELS.
STAT_KEYS = tuple(strings.STATS_LABELS)
DICT_KEYS = ("kills_by_enemy", "bosses_defeated", "deaths_by_source", "runs_by_weapon",
             "wins_by_weapon")
WEAPON_DICTS = ("runs_by_weapon", "wins_by_weapon")
HISTORY_COLS = ("date", "weapon", "result", "floor", "time")    # + silfur hægrijafnað
# P25: sigur gyllt, dauði rautt, hætt grátt.
RESULT_COLORS = {"victory": COLORS["focus"], "death": UI["danger"], "abandoned": UI["text_dim"]}

# ── P25: vinstri dálkur ───────────────────────────
SECTION_ENDS = ("deaths_by_source", "highest_biome")   # skilrúm á eftir þessum línum
DIVIDER_COLOR = mix(UI["line"], UI["text_dim"], 0.15)
DIVIDER_DIAMOND = mix(UI["line"], COLORS["focus"], 0.35)
BEST_KEYS = ("best_time_s", "highest_biome")
BEST_BAND = mix(UI["panel"], COLORS["focus"], 0.08)
BEST_TICK = COLORS["focus"]
BEST_VALUE = COLORS["focus"]
BAND_PAD = (4, 9)                      # (x, y) bandið nær svona út fyrir dálkinn / miðju línu
STAT_ICONS = {                         # lykill → sprite (lítið tákn vinstra megin við töluna)
    "runs_started": "u_lukt",
    "runs_won": "u_medalia",
    "total_kills": "w_sax",
    "total_silver": "silfur",
    "playtime_s": "u_stundaglas",
    "best_time_s": "u_sol",
    "hearts_lost": "hjarta",
    "braziers_lit": "eldstaedi_lit",
    "flares": "a_flame_0",
}
STAT_ICON_BOX = 14                     # tákn skalað (heiltala) svo það rúmist í 14 × 14
STAT_ICON_GAP = 5                      # bil frá tákni að tölu

# ── P25: run-sagan ────────────────────────────────
STRIP_LEFT = 10                        # sögumyndin byrjar svona langt vinstra megin við x = 656
ROW_BAND = mix(UI["panel"], UI["panel_hi"], 0.55)
MARKER_W = 3                           # litað úrslitamerki lengst til vinstri í röð
MARKER_DX = 2                          # frá vinstri brún sögumyndarinnar
ROW_INSET_Y = 2                        # bandið er 2 px lægra en línan í hvorum enda
WEAPON_ICON_DX = 88                    # miðja vopnatáknsins (dx frá x = 656): milli dags og vopns (V13)
PILL_PAD = (5, 2)
PILL_MIX = 0.78                        # úrslitamerki: litur → panel
COIN_GAP = 4
HEAD_ICON_GAP = 8
EMPTY_ICON_ALPHA = 120
EMPTY_GLOW_RADIUS = 90
EMPTY_GLOW_ALPHA = 60
EMPTY_ICON_SCALE = 4
SCROLL_X = 1048                        # skrunstikan hægra megin við rammann
SCROLL_W = 4
SCROLL_TRACK = mix(UI["line"], COLORS["bg"], 0.2)
SCROLL_THUMB = UI["text_dim"]
SCROLL_ACTIVE = COLORS["focus"]
SCROLL_FLASH_MS = 700


def format_playtime(seconds):
    """„k:mm:ss“."""
    total = int(seconds or 0)
    return S["playtime"].format(h=total // SECONDS_PER_HOUR,
                                m=total % SECONDS_PER_HOUR // SECONDS_PER_MINUTE,
                                s=total % SECONDS_PER_MINUTE)


def format_time(seconds):
    """„mm:ss“ („–“ ef None)."""
    if seconds is None:
        return S["none"]
    total = int(seconds)
    return S["time"].format(m=total // SECONDS_PER_MINUTE, s=total % SECONDS_PER_MINUTE)


def format_history_date(iso):
    """ISO 8601 → „dd.mm. kk:mm“ (tómt ef ógilt)."""
    try:
        d = datetime.fromisoformat(str(iso))
    except (TypeError, ValueError):
        return ""
    return S["date"].format(d=d.day, m=d.month, hh=d.hour, mm=d.minute)


def display_name(key, kind):
    """Nafn óvinar, Bossins eða vopns úr strings.py (id ef það er ekki til)."""
    names = strings.WEAPON_NAMES if kind in WEAPON_DICTS else strings.ENEMY_NAMES
    return names.get(key, str(key))


def biome_name(index):
    order = tuple(BIOMES)
    try:
        index = int(index or 0)
    except (TypeError, ValueError):
        return S["none"]
    if 1 <= index <= len(order):
        return strings.BIOME_NAMES.get(order[index - 1], S["none"])
    return S["none"]


def format_dict(d, kind):
    """„Nafn n · Nafn n“, flest fyrst; „–“ ef tómt."""
    items = [(k, int(v or 0)) for k, v in (d or {}).items() if (v or 0) > 0]
    if not items:
        return S["none"]
    items.sort(key=lambda kv: (-kv[1], display_name(kv[0], kind)))
    return S["sep"].join(S["entry"].format(name=display_name(k, kind), n=n) for k, n in items)


def format_stat(key, value):
    if key in DICT_KEYS:
        return format_dict(value, key)
    if key == "playtime_s":
        return format_playtime(value)
    if key == "best_time_s":
        return format_time(value)
    if key == "highest_biome":
        return biome_name(value)
    if value is None:
        return S["none"]
    return str(int(value))


def render_text(assets, text, size, color):
    """Öll textamynd skjásins fer hér í gegn (teiknuð í kyrrstæð lög, ekki per ramma)."""
    return assets.font(size).render(text, True, pygame.Color(color))


def baseline_rect(assets, img, size, pos, anchor):
    """Rammi textamyndar: lóðrétt miðjuð um y eftir hæð letursins (ekki textans), svo
    línur með og án kommu standi á sömu grunnlínu; anchor "midleft" / "midright"."""
    font = assets.font(size)
    r = img.get_rect()
    x, y = pos
    if anchor == "midright":
        r.right = x
    else:
        r.left = x
    # Neðri brún föst: hástafir með kommu (Ó, Á) stækka myndina upp á við.
    r.bottom = y - font.get_height() // 2 + font.get_height()
    return r


class StatsState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.scroll = 0
        self.age_ms = 0.0
        self._chrome = None
        self._layer_key = None
        self._strip = None
        self._strip_key = None
        self._icons = {}
        self._last_scroll = 0
        self._scroll_ms = -SCROLL_FLASH_MS
        self.close_button = CloseButton()            # ── V19 ──

    def enter(self, **kwargs):
        self.scroll = 0
        self._last_scroll = 0

    @property
    def stats(self):
        return self.game.stats.stats

    @property
    def history(self):
        return self.game.stats.history

    # ── Skrun ─────────────────────────────────────
    @staticmethod
    def visible_rows():
        R = L["right"]
        return (R["bottom"] - R["top"]) // R["line_h"]

    def max_scroll(self):
        return max(0, len(self.history) - self.visible_rows())

    def scroll_by(self, n):
        before = self.scroll
        self.scroll = max(0, min(self.max_scroll(), self.scroll + n))
        return self.scroll != before

    # ── Línur ─────────────────────────────────────
    def stat_lines(self):
        """[(heiti, gildi)] talnanna 20; gildið styttist svo línan rúmist."""
        assets = self.game.assets
        spec = L["left"]
        font = assets.font(spec["size"])
        left, right = spec["x"]
        out = []
        for key in STAT_KEYS:
            label = strings.STATS_LABELS[key]
            room = right - left - font.size(label)[0] - spec["gap"]
            out.append((label, fit_text(font, format_stat(key, self.stats.get(key)), room)))
        return out

    def _cells(self, entry):
        result = entry.get("result", "abandoned")
        result_text = S["results"].get(result, str(result))
        level = entry.get("skammdegi")                            # ── V26 ──
        if isinstance(level, int) and not isinstance(level, bool) and level >= 1:
            result_text += strings.SKAMMDEGI_UI["history"].format(n=level)
        return ({
            "date": format_history_date(entry.get("date")),
            "weapon": strings.WEAPON_NAMES.get(entry.get("weapon"),
                                               str(entry.get("weapon") or S["none"])),
            "result": result_text,
            "floor": S["floor"].format(n=entry.get("biome_reached", 1)),
            "time": format_time(entry.get("time_s", 0) or 0),
            "silver": S["silver"].format(n=entry.get("silver", 0)),
        }, result)

    def history_rows(self):
        """Færslurnar sem sjást núna: [(dálkur → texti), úrslit]."""
        visible = self.history[self.scroll:self.scroll + self.visible_rows()]
        return [self._cells(entry) for entry in visible]

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        self.close_button.hover(inp.mouse_pos)
        if inp.pressed("pause") or close_requested(inp, self.close_button):     # ── V19 ──
            play_ui(self.game, UI_BACK)
            self.game.stack.pop()
            return
        moved = False
        if inp.pressed("move_up"):
            moved = self.scroll_by(-1) or moved
        if inp.pressed("move_down"):
            moved = self.scroll_by(1) or moved
        wheel = getattr(inp, "wheel", 0)                # ── V19 ── eitt hak = ein lína
        if wheel:
            moved = self.scroll_by(-wheel * config.MENUS["wheel_lines"]) or moved
        if moved:
            play_ui(self.game, UI_MOVE)

    def update(self, dt):
        self.age_ms += dt * MS_PER_S

    # ── Teikning: hjálp ───────────────────────────
    def _blit(self, surf, text, pos, size, color, anchor):
        """Teiknar text með grunnlínureglunni (baseline_rect); skilar rammanum."""
        assets = self.game.assets
        img = render_text(assets, text, size, color)
        r = baseline_rect(assets, img, size, pos, anchor)
        surf.blit(img, r)
        return r

    def _icon(self, name, box=STAT_ICON_BOX, outline=True):
        key = (name, box, outline)
        img = self._icons.get(key)
        if img is None:
            img = trimmed(self.game.assets.sprite(name, outline=outline))
            img = scaled(img, fit_scale(img, box))
            self._icons[key] = img
        return img

    # ── Kyrrstætt lag ─────────────────────────────
    def _layer_state(self):
        st = self.stats
        return (tuple(repr(st.get(k)) for k in STAT_KEYS), len(self.history))

    def _build_layer(self):
        assets = self.game.assets
        self._chrome = Chrome(assets, S["title"], L["title"], S["hint"], L["hint"],
                              layout.LIST_DIM_ALPHA)
        surf = self._chrome.layer
        list_rect = pygame.Rect(L["list"]["rect"])
        blit_panel(surf, list_rect)
        div = L["divider"]
        pygame.draw.line(surf, pygame.Color(UI["line"]), (div["x"], list_rect.y + div["pad"]),
                         (div["x"], list_rect.bottom - div["pad"]))
        self._draw_left(surf)
        self._draw_head(surf)

    def _draw_left(self, surf):
        spec = L["left"]
        left, right = spec["x"]
        lh = spec["line_h"]
        cx = (left + right) // 2
        for i, (key, (label, value)) in enumerate(zip(STAT_KEYS, self.stat_lines())):
            y = spec["top"] + i * lh
            best = key in BEST_KEYS and value != S["none"]
            if best:
                bx, by = BAND_PAD
                band = pygame.Rect(left - bx, y - by, right - left + 2 * bx, 2 * by)
                surf.fill(pygame.Color(BEST_BAND), band)
                surf.fill(pygame.Color(BEST_TICK), (band.x, band.y, PX, band.h))
            self._blit(surf, label, (left, y), spec["size"], UI["text_dim"], "midleft")
            vr = self._blit(surf, value, (right, y), spec["size"],
                            BEST_VALUE if best else UI["text"], "midright")
            icon = STAT_ICONS.get(key)
            if icon is not None:
                img = self._icon(icon)
                surf.blit(img, img.get_rect(midright=(vr.left - STAT_ICON_GAP, y)))
            if key in SECTION_ENDS:
                dy = y + lh // 2
                surf.fill(pygame.Color(DIVIDER_COLOR), (left, dy, right - left, 1))
                diamond(surf, pygame.Color(DIVIDER_DIAMOND), (cx, dy), 1)

    def _draw_head(self, surf):
        R = L["right"]
        x0 = R["x"][0]
        r = self._blit(surf, S["history"], (x0, R["head_y"]), R["head_size"], UI["text"],
                       "midleft")
        lamp = self._icon("u_lukt")
        surf.blit(lamp, lamp.get_rect(midleft=(r.right + HEAD_ICON_GAP, R["head_y"])))
        if not self.history:
            self._blit(surf, S["empty"], (x0, R["top"] + R["line_h"] // 2), R["size"],
                       UI["text_dim"], "midleft")
            # Tóm saga: lukt sem bíður (dauf, með hlýjum bjarma).
            big = scaled(trimmed(self.game.assets.sprite("u_lukt")), EMPTY_ICON_SCALE)
            big.set_alpha(EMPTY_ICON_ALPHA)
            mid = ((R["x"][0] + R["x"][1]) // 2, (R["top"] + R["bottom"]) // 2)
            glow = soft_glow(COLORS["lamp"], EMPTY_GLOW_RADIUS, EMPTY_GLOW_ALPHA)
            surf.blit(glow, glow.get_rect(center=mid))
            surf.blit(big, big.get_rect(center=mid))

    # ── Sögumyndin (allar færslur, einu sinni) ────
    def _strip_state(self):
        return tuple(tuple(sorted((k, repr(v)) for k, v in e.items())) for e in self.history)

    def _build_strip(self):
        R, C = L["right"], L["cols"]
        x0, x1 = R["x"]
        lh = R["line_h"]
        n = len(self.history)
        w = x1 - x0 + STRIP_LEFT
        strip = pygame.Surface((w, max(1, n) * lh))
        strip.fill(pygame.Color(UI["panel"]))
        assets = self.game.assets
        font = assets.font(R["size"])
        sv = L["silver"]
        coin = self._icon("silfur", 8, outline=False)
        for i, entry in enumerate(self.history):
            cells, result = self._cells(entry)
            top = i * lh
            y = top + lh // 2
            if i % 2 == 0:
                strip.fill(pygame.Color(ROW_BAND), (0, top + ROW_INSET_Y, w - sv["right_pad"] + 6,
                                                    lh - 2 * ROW_INSET_Y))
            rc = pygame.Color(RESULT_COLORS.get(result, UI["text"]))
            strip.fill(rc, (MARKER_DX, top + ROW_INSET_Y + 1, MARKER_W, lh - 2 * ROW_INSET_Y - 2))
            ox = STRIP_LEFT
            wid = entry.get("weapon")
            if ("w_" + str(wid)) in SPRITES:
                icon = self._icon("w_" + wid, 14, outline=False)
                strip.blit(icon, icon.get_rect(center=(ox + WEAPON_ICON_DX, y)))
            for col in HISTORY_COLS:
                dx, cw = C[col]
                text = fit_text(font, cells[col], cw)
                if col == "result":
                    img = render_text(assets, text, R["size"], rc)
                    r = baseline_rect(assets, img, R["size"], (ox + dx, y), "midleft")
                    pill = r.inflate(2 * PILL_PAD[0], 2 * PILL_PAD[1])
                    pill.centery = y
                    notched(strip, mix(rc, UI["panel"], PILL_MIX), pill, PX)
                    strip.blit(img, r)
                    continue
                color = UI["text_dim"] if col == "date" else UI["text"]
                self._blit(strip, text, (ox + dx, y), R["size"], color, "midleft")
            r = self._blit(strip, fit_text(font, cells["silver"], sv["w"]),
                           (w - sv["right_pad"], y), R["size"], COLORS["silver"], "midright")
            strip.blit(coin, coin.get_rect(midright=(r.left - COIN_GAP, y)))
        self._strip = strip

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        key = self._layer_state()
        if key != self._layer_key or self._chrome is None:
            self._build_layer()
            self._layer_key = key
        skey = self._strip_state()
        if skey != self._strip_key or self._strip is None:
            self._build_strip()
            self._strip_key = skey
        self._chrome.draw(surf, self.age_ms)
        self.close_button.draw(surf, self.game.assets)  # ── V19 ──
        if self.scroll != self._last_scroll:
            self._last_scroll = self.scroll
            self._scroll_ms = self.age_ms
        if self.history:
            R = L["right"]
            lh = R["line_h"]
            rows = min(self.visible_rows(), len(self.history) - self.scroll)
            area = pygame.Rect(0, self.scroll * lh, self._strip.get_width(), rows * lh)
            surf.blit(self._strip, (R["x"][0] - STRIP_LEFT, R["top"]), area)
            self._draw_scrollbar(surf)

    def scrollbar_rects(self):
        """(braut, sleði) skrunstikunnar, eða None ef allt rúmast."""
        total = len(self.history)
        vis = self.visible_rows()
        if total <= vis:
            return None
        R = L["right"]
        track = pygame.Rect(SCROLL_X, R["top"], SCROLL_W, R["bottom"] - R["top"])
        h = max(3 * PX, int(round(track.h * vis / total)))
        y = track.y + int(round((track.h - h) * self.scroll / max(1, self.max_scroll())))
        return track, pygame.Rect(track.x, y, track.w, h)

    def _draw_scrollbar(self, surf):
        rects = self.scrollbar_rects()
        if rects is None:
            return
        track, thumb = rects
        surf.fill(pygame.Color(SCROLL_TRACK), track)
        k = max(0.0, 1.0 - (self.age_ms - self._scroll_ms) / SCROLL_FLASH_MS)
        surf.fill(mix(SCROLL_THUMB, SCROLL_ACTIVE, k), thumb)
        surf.fill(mix(PALETTE["W"], SCROLL_ACTIVE, 0.5 + 0.5 * (1 - k)),
                  (thumb.x, thumb.y, thumb.w, 1))
