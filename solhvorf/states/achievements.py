"""AchievementsState: yfirlit yfir achievements (overlay; kafli 14, „Aðrir skjáir“).

Listarammi Ömmu: titill, teljari „n / 16“ og 4 × 4 net af spjöldum (190 × 96) í
röð kafla 18. Opið spjald: panel_hi og rammi í UI["ok"]; læst: grátt. Spjald sýnir
nafn, skilyrðið (brotið í línur innan spjaldsins, „…“ ef það rúmast ekki) og neðst
dagsetningu (opið) eða „n / N“ (læst teljara-achievement). Esc lokar.
"""

from datetime import datetime

import pygame

from .. import strings
from ..config import UI, WINDOW
from ..meta.achievements import ACHIEVEMENTS
from ..ui import layout
from ..ui.widgets import UI_BACK, draw_text_spec, play_ui
from .base import GameState

L = layout.ACHIEVEMENTS
S = strings.ACHIEVEMENTS_SCREEN


# ── Textahjálp (líka notuð í StatsState) ─────────────
def fit_text(font, text, width, ellipsis=S["ellipsis"]):
    """text ef hann rúmast í width px; annars styttur og endar á „…“."""
    if font.size(text)[0] <= width:
        return text
    cut = text.rstrip()
    while cut:
        cut = cut[:-1].rstrip()
        candidate = cut + ellipsis
        if font.size(candidate)[0] <= width:
            return candidate
    return ellipsis if font.size(ellipsis)[0] <= width else ""


def wrap_text(font, text, width, max_lines, ellipsis=S["ellipsis"]):
    """Brýtur text í mest max_lines línur sem hver er ≤ width px. Rúmist textinn
    ekki endar síðasta línan á „…“."""
    if max_lines <= 0:
        return []
    lines, line = [], ""
    for word in text.split():
        trial = word if not line else line + " " + word
        if font.size(trial)[0] <= width:
            line = trial
            continue
        if line:
            lines.append(line)
        line = word
        while font.size(line)[0] > width and len(line) > 1:
            # Orð lengra en línan: brotið eftir stöfum.
            k = len(line) - 1
            while k > 1 and font.size(line[:k])[0] > width:
                k -= 1
            lines.append(line[:k])
            line = line[k:]
    if line:
        lines.append(line)
    if len(lines) > max_lines:
        # Afgangurinn er lengri en línan: fit_text styttir og endar á „…“.
        last = " ".join(lines[max_lines - 1:])
        lines = lines[:max_lines - 1] + [fit_text(font, last, width, ellipsis)]
    return lines


def format_date(iso):
    """ISO 8601 → „dd.mm.áááá“ (tómt ef ógilt)."""
    try:
        d = datetime.fromisoformat(str(iso))
    except (TypeError, ValueError):
        return ""
    return S["date"].format(d=d.day, m=d.month, y=d.year)


def card_rect(index):
    """Spjald index (0..15) í röð kafla 18, lárétt fyrst: (240 + 203c, 150 + 106r)."""
    c, r = index % L["cols"], index // L["cols"]
    x0, y0 = L["list"]["rect"][:2]
    px, py = L["card_pitch"]
    return pygame.Rect(x0 + px * c, y0 + py * r, *L["card_size"])


class AchievementsState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self._dim = None

    @property
    def manager(self):
        return self.game.achievements

    # ── Innihald spjalda ──────────────────────────
    def card_lines(self, aid):
        """[(texti, (x, y) akkeri, stærð, align)] spjaldsins, í hnitum skjásins:
        nafn (miðjað), línur skilyrðis (vinstrijafnaðar, efri brún í y) og fótur."""
        idx = list(ACHIEVEMENTS).index(aid)
        rect = card_rect(idx)
        assets = self.game.assets
        pad = L["pad"]
        width = rect.w - 2 * pad
        info = strings.ACHIEVEMENTS[aid]
        out = []
        ns = L["name"]
        out.append((fit_text(assets.font(ns["size"]), info["name"], width),
                    (rect.centerx, rect.y + ns["dy"]), ns["size"], "center"))
        foot = self.footer(aid)
        fs, cs = L["foot"], L["cond"]
        cfont = assets.font(cs["size"])
        lh = cfont.get_linesize()
        top = rect.y + cs["dy"]
        if foot:
            bottom = rect.y + fs["dy"] - assets.font(fs["size"]).get_linesize() // 2
        else:
            bottom = rect.bottom - pad // 2
        max_lines = max(0, (bottom - top) // lh)
        for i, line in enumerate(wrap_text(cfont, info["condition"], width, max_lines)):
            out.append((line, (rect.x + pad, top + i * lh), cs["size"], "topleft"))
        if foot:
            out.append((fit_text(assets.font(fs["size"]), foot, width),
                        (rect.centerx, rect.y + fs["dy"]), fs["size"], "center"))
        return out

    def footer(self, aid):
        m = self.manager
        if m.unlocked(aid):
            return format_date(m.date(aid))
        target = m.target(aid)
        if target is not None:
            return S["progress"].format(n=m.progress(aid), total=target)
        return ""

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            play_ui(self.game, UI_BACK)
            self.game.stack.pop()

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        if self._dim is None:
            self._dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
            self._dim.fill((0, 0, 0, layout.LIST_DIM_ALPHA))
        surf.blit(self._dim, (0, 0))
        assets = self.game.assets
        m = self.manager
        draw_text_spec(surf, assets, S["title"], L["title"], UI["text"])
        draw_text_spec(surf, assets, S["count"].format(n=m.count(), total=len(ACHIEVEMENTS)),
                       L["count"], UI["text"])
        for i, aid in enumerate(ACHIEVEMENTS):
            rect = card_rect(i)
            opened = m.unlocked(aid)
            fill = UI["panel_hi"] if opened else UI["panel"]
            line = UI["ok"] if opened else UI["line"]
            color = pygame.Color(UI["text"] if opened else UI["text_dim"])
            pygame.draw.rect(surf, pygame.Color(fill), rect)
            pygame.draw.rect(surf, pygame.Color(line), rect, L["border"])
            for text, pos, size, align in self.card_lines(aid):
                if not text:
                    continue
                img = assets.font(size).render(text, True, color)
                r = img.get_rect()
                setattr(r, align, pos)
                surf.blit(img, r)
        draw_text_spec(surf, assets, S["hint"], L["hint"], UI["text_dim"])
