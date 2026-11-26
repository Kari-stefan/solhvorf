"""StatsState: tölfræði og run-saga (overlay; kafli 14, „Aðrir skjáir“; kafli 18).

Listarammi Ömmu. Vinstri helmingur (240–640): 20 heildartölur í röð kafla 18.
Hægri (656–1040): „Síðustu runs“, nýjasta efst (dagsetning, vopn, úrslit, hæð,
tími, silfur); W/S skruna um eina línu ef færslurnar rúmast ekki. Esc lokar.
"""

from datetime import datetime

import pygame

from .. import strings
from ..config import BIOMES, COLORS, UI, WINDOW
from ..ui import layout
from ..ui.widgets import UI_BACK, UI_MOVE, draw_panel, draw_text_spec, play_ui
from .achievements import fit_text
from .base import GameState

L = layout.STATS
S = strings.STATS_SCREEN
SECONDS_PER_MINUTE = 60
SECONDS_PER_HOUR = 3600
# Röð talnanna (kafli 18) = röð strings.STATS_LABELS.
STAT_KEYS = tuple(strings.STATS_LABELS)
DICT_KEYS = ("kills_by_enemy", "bosses_defeated", "deaths_by_source", "runs_by_weapon",
             "wins_by_weapon")
WEAPON_DICTS = ("runs_by_weapon", "wins_by_weapon")
HISTORY_COLS = ("date", "weapon", "result", "floor", "time")    # + silfur hægrijafnað
RESULT_COLORS = {"victory": UI["ok"], "death": UI["danger"], "abandoned": UI["text_dim"]}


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


class StatsState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.scroll = 0
        self._dim = None

    def enter(self, **kwargs):
        self.scroll = 0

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

    def history_rows(self):
        """Færslurnar sem sjást núna: [(dálkur → texti), úrslit]."""
        rows = []
        visible = self.history[self.scroll:self.scroll + self.visible_rows()]
        for entry in visible:
            result = entry.get("result", "abandoned")
            rows.append(({
                "date": format_history_date(entry.get("date")),
                "weapon": strings.WEAPON_NAMES.get(entry.get("weapon"),
                                                   str(entry.get("weapon") or S["none"])),
                "result": S["results"].get(result, str(result)),
                "floor": S["floor"].format(n=entry.get("biome_reached", 1)),
                "time": format_time(entry.get("time_s", 0) or 0),
                "silver": S["silver"].format(n=entry.get("silver", 0)),
            }, result))
        return rows

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            play_ui(self.game, UI_BACK)
            self.game.stack.pop()
            return
        moved = False
        if inp.pressed("move_up"):
            moved = self.scroll_by(-1) or moved
        if inp.pressed("move_down"):
            moved = self.scroll_by(1) or moved
        if moved:
            play_ui(self.game, UI_MOVE)

    # ── Teikning ──────────────────────────────────
    def _blit(self, surf, text, pos, size, color, anchor):
        """anchor "midleft" / "midright": lóðrétt miðjað um y eftir hæð letursins (ekki
        textans), svo línur með og án kommu standi á sömu grunnlínu."""
        font = self.game.assets.font(size)
        img = font.render(text, True, pygame.Color(color))
        r = img.get_rect()
        x, y = pos
        if anchor == "midright":
            r.right = x
        else:
            r.left = x
        # Neðri brún föst: hástafir með kommu (Ó, Á) stækka myndina upp á við.
        r.bottom = y - font.get_height() // 2 + font.get_height()
        surf.blit(img, r)
        return r

    def draw(self, surf, alpha):
        if self._dim is None:
            self._dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
            self._dim.fill((0, 0, 0, layout.LIST_DIM_ALPHA))
        surf.blit(self._dim, (0, 0))
        assets = self.game.assets
        draw_text_spec(surf, assets, S["title"], L["title"], UI["text"])
        list_rect = pygame.Rect(L["list"]["rect"])
        draw_panel(surf, list_rect)
        div = L["divider"]
        pygame.draw.line(surf, pygame.Color(UI["line"]), (div["x"], list_rect.y + div["pad"]),
                         (div["x"], list_rect.bottom - div["pad"]))

        # Vinstri: 20 heildartölur.
        spec = L["left"]
        left, right = spec["x"]
        for i, (label, value) in enumerate(self.stat_lines()):
            y = spec["top"] + i * spec["line_h"]
            self._blit(surf, label, (left, y), spec["size"], UI["text_dim"], "midleft")
            self._blit(surf, value, (right, y), spec["size"], UI["text"], "midright")

        # Hægri: run-sagan.
        R, C = L["right"], L["cols"]
        x0, x1 = R["x"]
        self._blit(surf, S["history"], (x0, R["head_y"]), R["head_size"], UI["text"],
                   "midleft")
        rows = self.history_rows()
        if not rows:
            self._blit(surf, S["empty"], (x0, R["top"] + R["line_h"] // 2), R["size"],
                       UI["text_dim"], "midleft")
        font = assets.font(R["size"])
        sv = L["silver"]
        for i, (cells, result) in enumerate(rows):
            y = R["top"] + i * R["line_h"] + R["line_h"] // 2
            for col in HISTORY_COLS:
                dx, w = C[col]
                if col == "result":
                    color = RESULT_COLORS.get(result, UI["text"])
                else:
                    color = UI["text_dim"] if col == "date" else UI["text"]
                self._blit(surf, fit_text(font, cells[col], w), (x0 + dx, y), R["size"],
                           color, "midleft")
            self._blit(surf, fit_text(font, cells["silver"], sv["w"]),
                       (x1 - sv["right_pad"], y), R["size"], COLORS["silver"], "midright")
        draw_text_spec(surf, assets, S["hint"], L["hint"], UI["text_dim"])
