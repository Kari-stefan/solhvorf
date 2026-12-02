"""CodexState: Sagnakverið (overlay; v3 · V38, PLAN-V3.md, V38).

Sami listarammi og Achievements og Tölfræði (`layout.CODEX`, `(240, 150, 800, 414)`).
Vinstri helmingur: flokkarnir sem fyrirsagnir og færslurnar undir; W/S velja færslu,
A/D hoppa í fyrstu færslu fyrri/næsta flokks, listinn skrunar um eina línu eins og
Tölfræði; nýjar færslur fá gylltan punkt og þrjú lítil þrepamerki eru hægra megin í
línunni. Hægri helmingur: mynd ×6 (skuggamynd í `LOCKED_ICON` ef óséð), nafn („???“ ef
óséð), flokkur, teljari næsta þreps („Dráp: 7 / 10“), þrepin og textar þrepanna sem
hafa náðst (Í þjóðtrúnni · Í leiknum · Sagan). Textareiturinn brýtur línur (letur V13,
smækkar aldrei) og skrunar með músarhjólinu þegar textinn er hærri en reiturinn.
Efst: „{n} / {total} · {pct}%“ (náð þrep / 3 × færslur). Esc, hægri smellur eða „Loka“
lokar.

Færsla sem er valin telst opnuð (úr `new`; `meta/codex.mark_opened`); vistað þegar kverinu
er lokað ef eitthvað breyttist.

Allt er í cache: kyrrstæða lagið (dimma, titill, rammi, yfirlitið), mynd listans (allar
línur, ein mynd; teiknuð aftur aðeins þegar punktur eða þrep breytist), og hægri helmingur
hverrar færslu (haus og textamynd í fullri hæð sem er blittuð eftir skruni). Per ramma:
lagið, titillinn, rönd valinnar línu, listinn, hausinn, textinn og skrunstikurnar.
"""

import pygame

from .. import config, strings
from ..config import COLORS, PALETTE, UI
from ..meta import codex
from ..ui import layout
from ..ui.widgets import (PX, UI_BACK, UI_MOVE, CloseButton, blit_panel, close_requested,
                          mix, play_ui)
from .achievements import (LOCKED_ICON, Chrome, diamond, scaled, silhouette, trimmed)
from .base import GameState

L = layout.CODEX
KEY = (1, 2, 3)                     # litalykill gegnsærra mynda (enginn texti hefur hann)
DETAIL_CACHE_MAX = 8
NEW_DOT = COLORS["focus"]
HEAD_COLOR = COLORS["focus"]
NAME_COLOR = UI["text"]
UNSEEN_COLOR = UI["text_dim"]
CAT_COLOR = UI["text_dim"]
COUNTER_COLOR = mix(COLORS["focus"], UI["text"], 0.35)
BODY_COLOR = UI["text"]
SECTION_COLOR = COLORS["focus"]
PIP_ON = COLORS["focus"]
PIP_OFF = mix(UI["line"], UI["panel"], 0.3)
SELECT_BAND = mix(UI["panel"], COLORS["focus"], 0.16)
SELECT_EDGE = COLORS["focus"]
DIVIDER = UI["line"]
SCROLL_TRACK = mix(UI["line"], COLORS["bg"], 0.2)
SCROLL_THUMB = UI["text_dim"]
IMAGE_SOCKET = mix(UI["panel"], COLORS["bg"], 0.55)
RUNE_SIZE = (70, 100)
RUNE_W = 10
STAVE_SIZE = (100, 100)
STAVE_W = 28
STAVE_SS = 4
STAVE_COLOR = PALETTE["e"]
WHEEL_PX = 3                        # línur á hak músarhjólsins í textareitnum
MS_PER_S = 1000.0


def wrap_lines(font, text, width):
    """Orð í línur sem hver er ≤ width px; ekkert stytt („…“ aldrei). Orð lengra en línan
    er brotið eftir stöfum."""
    lines = []
    for para in str(text).split("\n"):
        line = ""
        for word in para.split():
            trial = word if not line else line + " " + word
            if font.size(trial)[0] <= width:
                line = trial
                continue
            if line:
                lines.append(line)
            line = word
            while font.size(line)[0] > width and len(line) > 1:
                k = len(line) - 1
                while k > 1 and font.size(line[:k])[0] > width:
                    k -= 1
                lines.append(line[:k])
                line = line[k:]
        if line:
            lines.append(line)
    return lines


def _keyed(size):
    img = pygame.Surface(size)
    img.fill(KEY)
    img.set_colorkey(KEY)
    return img


class CodexState(GameState):
    is_overlay = True

    def __init__(self, game=None, reg=None):
        super().__init__(game)
        self.reg = reg
        self.entries = []
        self.rows = []                  # ("head", flokkur) / ("entry", index í entries)
        self.entry_row = []             # index færslu → lína
        self.sel = 0
        self.scroll = 0                 # efsta sýnilega lína listans
        self.text_scroll = 0            # px
        self.age_ms = 0.0
        self.changed = False
        self.close_button = CloseButton()
        self._chrome = None
        self._chrome_key = None
        self._strip = None
        self._strip_key = None
        self._details = {}              # (lykill, þrep, stig) → (haus, texti)
        self._images = {}
        self._dirty = True              # yfirlit og línur listans reiknuð aftur
        self._summary_text = ""
        self._state = ()

    # ── Líftími ───────────────────────────────────
    @property
    def save(self):
        return getattr(self.game, "save_data", None)

    def enter(self, **kwargs):
        self.entries = codex.catalog(self.reg)
        self.rows, self.entry_row = [], []
        for cat, items in codex.by_category(self.entries).items():
            self.rows.append(("head", cat))
            for e in items:
                self.entry_row.append(len(self.rows))
                self.rows.append(("entry", self.entries.index(e)))
        new = set(codex.new_keys(self.save))
        first = next((i for i, e in enumerate(self.entries) if e.key in new), 0)
        self.scroll = 0
        self.select(first, sound=False)

    def exit(self):
        if self.changed and hasattr(self.game, "save"):
            self.game.save()
        self.changed = False

    # ── Staða ─────────────────────────────────────
    @staticmethod
    def visible_rows():
        spec = L["left"]
        return (spec["bottom"] - spec["top"]) // spec["line_h"]

    def max_scroll(self):
        return max(0, len(self.rows) - self.visible_rows())

    def entry(self, i=None):
        return self.entries[self.sel if i is None else i] if self.entries else None

    def progress(self, entry):
        return codex.progress(self.save, entry, self.reg)

    def select(self, i, sound=True):
        if not self.entries:
            return False
        i = max(0, min(len(self.entries) - 1, i))
        moved = i != self.sel
        self.sel = i
        self.text_scroll = 0
        row = self.entry_row[i]
        vis = self.visible_rows()
        top = self.scroll
        if row < top + 1:               # fyrirsögn flokksins sést líka þegar hægt er
            top = row - 1
        elif row >= top + vis:
            top = row - vis + 1
        self.scroll = max(0, min(self.max_scroll(), top))
        if self.save is not None and codex.mark_opened(self.save, self.entry().key, self.reg):
            self.changed = True
            self._dirty = True
        if moved and sound:
            play_ui(self.game, UI_MOVE)
        return moved

    def category_starts(self):
        """index fyrstu færslu hvers flokks."""
        out, last = [], None
        for i, e in enumerate(self.entries):
            if e.cat != last:
                out.append(i)
                last = e.cat
        return out

    def jump(self, direction):
        starts = self.category_starts()
        if not starts:
            return False
        cur = max(k for k, s in enumerate(starts) if s <= self.sel)
        k = max(0, min(len(starts) - 1, cur + direction))
        return self.select(starts[k])

    def text_height(self):
        _head, body = self._detail(self.entry())
        return body.get_height() if body is not None else 0

    def max_text_scroll(self):
        return max(0, self.text_height() - L["text"]["rect"][3])

    def scroll_text(self, px):
        before = self.text_scroll
        self.text_scroll = max(0, min(self.max_text_scroll(), self.text_scroll + px))
        return self.text_scroll != before

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        self.close_button.hover(inp.mouse_pos)
        if inp.pressed("pause") or close_requested(inp, self.close_button):
            play_ui(self.game, UI_BACK)
            self.game.stack.pop()
            return
        if inp.pressed("move_up"):
            self.select(self.sel - 1)
        if inp.pressed("move_down"):
            self.select(self.sel + 1)
        if inp.pressed("move_left"):
            self.jump(-1)
        if inp.pressed("move_right"):
            self.jump(1)
        mouse = tuple(inp.mouse_pos)
        wheel = getattr(inp, "wheel", 0)
        if isinstance(wheel, (int, float)) and not isinstance(wheel, bool) and wheel:
            if pygame.Rect(L["text"]["rect"]).collidepoint(mouse):
                self.scroll_text(-int(wheel) * WHEEL_PX * self._line_h())
            else:
                self.select(self.sel + (-1 if wheel > 0 else 1))
        if inp.pressed("primary"):
            i = self.entry_at(mouse)
            if i is not None:
                self.select(i)

    def entry_at(self, pos):
        spec = L["left"]
        x0, x1 = spec["x"]
        x, y = pos
        if not (x0 <= x < x1 and spec["top"] <= y < spec["bottom"]):
            return None
        row = self.scroll + (y - spec["top"]) // spec["line_h"]
        if 0 <= row < len(self.rows) and self.rows[row][0] == "entry":
            return self.rows[row][1]
        return None

    def update(self, dt):
        self.age_ms += dt * MS_PER_S

    # ── Myndir ────────────────────────────────────
    @property
    def assets(self):
        return self.game.assets

    def _font(self, size):
        return self.assets.font(size)

    def _line_h(self):
        return self._font(L["text"]["size"]).get_linesize()

    def image(self, entry, seen):
        """Mynd færslunnar ×6 (í lit, eða skuggamynd í LOCKED_ICON ef óséð); cache."""
        key = (entry.key, bool(seen))
        img = self._images.get(key)
        if img is not None:
            return img
        kind, data = entry.image
        box = L["image"]["rect"][2]
        if kind == "rune":
            from ..ui.glyphs import glyph_image, rarity_color
            color = rarity_color(data) if seen else pygame.Color(LOCKED_ICON)
            core = 0.5 if seen else 0.0        # óséð: aðeins skuggamyndin, enginn ljós kjarni
            img = glyph_image(data, RUNE_SIZE, color, RUNE_W, None, core, 4).copy()
        elif kind == "stave":
            from ..addons.staves import stave_glyph_image
            color = STAVE_COLOR if seen else LOCKED_ICON
            img = stave_glyph_image(data, STAVE_SIZE, color, STAVE_W, ss=STAVE_SS).copy()
        else:
            src = trimmed(self.assets.sprite(data))
            big = max(src.get_width(), src.get_height(), 1)
            k = min(int(L["image"]["scale"]), max(1, box // big))
            if big > box:
                d = -(-big // box)
                src = pygame.transform.scale(src, (max(1, src.get_width() // d),
                                                   max(1, src.get_height() // d)))
                k = 1
            img = scaled(src, k)
            if not seen:
                img = silhouette(img, LOCKED_ICON)
        self._images[key] = img
        return img

    def _detail(self, entry):
        """(haus, texti) hægri helmings færslunnar; texti er None án þrepa."""
        if entry is None:
            return None, None
        t, counter = self.progress(entry)
        texts = codex.texts(entry, self.save, self.reg) if t > 0 else None
        key = (entry.key, t, counter, texts["rule"] if texts else None)
        hit = self._details.get(key)
        if hit is not None:
            return hit
        while len(self._details) >= DETAIL_CACHE_MAX:    # V50: elsta fer fyrst
            self._details.pop(next(iter(self._details)))
        hit = (self._build_head(entry, t, counter), self._build_body(t, texts))
        self._details[key] = hit
        return hit

    def _render(self, text, size, color):
        return self._font(size).render(text, False, pygame.Color(color))

    def _build_head(self, entry, t, counter):
        """Haus: allt frá efri brún myndarinnar að textareitnum (x 546–1028)."""
        x0, y0 = L["image"]["rect"][:2]
        right = L["text"]["rect"][0] + L["text"]["rect"][2]
        bottom = L["text"]["rect"][1]
        head = _keyed((right - x0, bottom - y0))
        ui = getattr(strings, "CODEX_UI", {})
        seen = t > 0
        ir = pygame.Rect(L["image"]["rect"]).move(-x0, -y0)
        head.fill(pygame.Color(IMAGE_SOCKET), ir)
        img = self.image(entry, seen)
        head.blit(img, img.get_rect(center=ir.center))
        name = entry.name if seen else ui.get("unknown", "???")
        spec = L["name"]
        lines = wrap_lines(self._font(spec["size"]), name or "", spec["w"])
        y = spec["pos"][1]
        for k, line in enumerate(lines[:2]):
            r = self._render(line, spec["size"], NAME_COLOR if seen else UNSEEN_COLOR)
            ry = y - r.get_height() // 2 + k * self._font(spec["size"]).get_linesize()
            head.blit(r, (spec["pos"][0] - x0, ry - y0))
        extra = (len(lines[:2]) - 1) * self._font(spec["size"]).get_linesize() // 2
        cat = ui.get("categories", {}).get(entry.cat, "")
        for spec_key, text, color in (("cat", cat, CAT_COLOR),
                                      ("counter", codex.counter_text(counter, self.reg),
                                       COUNTER_COLOR)):
            if not text:
                continue
            sp = L[spec_key]
            r = self._render(text, sp["size"], color)
            head.blit(r, (sp["pos"][0] - x0, sp["pos"][1] + extra - r.get_height() // 2 - y0))
        px, py = L["pips"]["pos"]
        for k in range(codex.MAX_TIER):
            diamond(head, pygame.Color(PIP_ON if k < t else PIP_OFF),
                    (px - x0 + 4 + k * L["pips"]["gap"], py + extra - y0), 2)
        return head

    def body_lines(self, t, texts):
        """[(texti, stærð, litur, bil á undan)] textareitsins fyrir þrep t."""
        if not texts or t <= 0:
            return []
        spec = L["text"]
        ui = getattr(strings, "CODEX_UI", {})
        heads = ui.get("tiers", ("", "", ""))
        width = spec["rect"][2]
        font = self._font(spec["size"])
        out = []
        for k, field in enumerate(codex.FIELDS[:t]):
            text = texts.get(field)
            if not text:
                continue
            out.append((heads[k], spec["head_size"], SECTION_COLOR, spec["gap"] if out else 0))
            for line in wrap_lines(font, text, width):
                out.append((line, spec["size"], BODY_COLOR, 0))
        return out

    def _build_body(self, t, texts):
        lines = self.body_lines(t, texts)
        if not lines:
            return None
        spec = L["text"]
        lh = self._font(spec["size"]).get_linesize()
        h = sum(lh + gap for _, _, _, gap in lines)
        body = _keyed((spec["rect"][2], h))
        y = 0
        for text, size, color, gap in lines:
            y += gap
            body.blit(self._render(text, size, color), (0, y))
            y += lh
        return body

    # ── Kyrrstæða lagið og listinn ─────────────────
    def _summary(self):
        n, total, pct = codex.totals(self.save, self.reg)
        return getattr(strings, "CODEX_UI", {}).get("summary", "").format(
            n=n, total=total, pct=pct)

    def _build_chrome(self, summary):
        ui = getattr(strings, "CODEX_UI", {})
        chrome = Chrome(self.assets, ui.get("title", ""), L["title"], ui.get("hint", ""),
                        L["hint"], layout.LIST_DIM_ALPHA)
        layer = chrome.layer
        rect = pygame.Rect(L["list"]["rect"])
        blit_panel(layer, rect)
        div = L["divider"]
        pygame.draw.line(layer, pygame.Color(DIVIDER), (div["x"], rect.y + div["pad"]),
                         (div["x"], rect.bottom - div["pad"]))
        r = self._render(summary, L["count"]["size"], UI["text"])
        layer.blit(r, r.get_rect(center=L["count"]["pos"]))
        self._chrome = chrome

    def _row_state(self):
        new = set(codex.new_keys(self.save))
        return tuple((self.progress(e)[0], e.key in new) for e in self.entries)

    def row_texts(self):
        """[(texti, x, litur)] lína listans (fyrir prófin og teikninguna)."""
        spec = L["left"]
        ui = getattr(strings, "CODEX_UI", {})
        cats = ui.get("categories", {})
        out = []
        for kind, data in self.rows:
            if kind == "head":
                out.append((cats.get(data, data), spec["x"][0] + spec["head_dx"], HEAD_COLOR))
            else:
                e = self.entries[data]
                seen = self.progress(e)[0] > 0
                out.append((e.name if seen else ui.get("unknown", "???"),
                            spec["x"][0] + spec["text_dx"], NAME_COLOR if seen else UNSEEN_COLOR))
        return out

    def _build_strip(self, state):
        spec = L["left"]
        x0, x1 = spec["x"]
        lh = spec["line_h"]
        strip = _keyed((x1 - x0, max(1, len(self.rows)) * lh))
        size = spec["size"]
        font = self._font(size)
        for i, ((kind, data), (text, x, color)) in enumerate(zip(self.rows, self.row_texts())):
            y = i * lh + lh // 2
            r = self._render(text, size, color)
            strip.blit(r, (x - x0, y - font.get_height() // 2))
            if kind != "entry":
                continue
            t, new = state[data]
            if new:
                strip.fill(pygame.Color(NEW_DOT), (spec["dot_dx"], y - PX, 2 * PX, 2 * PX))
            right = x1 - x0 - spec["pips_right"]
            for k in range(codex.MAX_TIER):
                c = PIP_ON if k < t else PIP_OFF
                strip.fill(pygame.Color(c), (right - (codex.MAX_TIER - k) * 3 * PX, y - PX,
                                             2 * PX, 2 * PX))
        self._strip = strip

    # ── Teikning ──────────────────────────────────
    def refresh(self):
        """Vistunin breyttist utan kversins: yfirlit og línur reiknuð aftur."""
        self._dirty = True

    def draw(self, surf, alpha):
        if self._dirty:
            self._summary_text = self._summary()
            self._state = self._row_state()
            self._dirty = False
        summary = self._summary_text
        if self._chrome is None or self._chrome_key != summary:
            self._build_chrome(summary)
            self._chrome_key = summary
        state = self._state
        if self._strip is None or state != self._strip_key:
            self._build_strip(state)
            self._strip_key = state
        self._chrome.draw(surf, self.age_ms)
        self.close_button.draw(surf, self.assets)
        self._draw_list(surf)
        self._draw_detail(surf)

    def row_rect(self, row):
        spec = L["left"]
        x0, x1 = spec["x"]
        lh = spec["line_h"]
        return pygame.Rect(x0 - PX, spec["top"] + (row - self.scroll) * lh, x1 - x0 + 2 * PX, lh)

    def _draw_list(self, surf):
        spec = L["left"]
        if not self.entries:
            return
        vis = self.visible_rows()
        row = self.entry_row[self.sel]
        if self.scroll <= row < self.scroll + vis:
            band = self.row_rect(row)
            surf.fill(pygame.Color(SELECT_BAND), band)
            surf.fill(pygame.Color(SELECT_EDGE), (band.x, band.y, PX, band.h))
        lh = spec["line_h"]
        rows = min(vis, len(self.rows) - self.scroll)
        area = pygame.Rect(0, self.scroll * lh, self._strip.get_width(), rows * lh)
        surf.blit(self._strip, (spec["x"][0], spec["top"]), area)
        total = len(self.rows)
        if total > vis:
            sb = L["left_scroll"]
            self._scrollbar(surf, sb["x"], sb["w"], spec["top"], spec["bottom"] - spec["top"],
                            vis, total, self.scroll, self.max_scroll())

    def _scrollbar(self, surf, x, w, top, h, vis, total, pos, top_max):
        track = pygame.Rect(x, top, w, h)
        surf.fill(pygame.Color(SCROLL_TRACK), track)
        th = max(3 * PX, int(round(h * vis / max(1, total))))
        y = top + int(round((h - th) * pos / max(1, top_max)))
        surf.fill(pygame.Color(SCROLL_THUMB), (x, y, w, th))

    def _draw_detail(self, surf):
        head, body = self._detail(self.entry())
        if head is None:
            return
        surf.blit(head, L["image"]["rect"][:2])
        if body is None:
            return
        tx, ty, tw, th = L["text"]["rect"]
        self.text_scroll = max(0, min(self.text_scroll, max(0, body.get_height() - th)))
        area = pygame.Rect(0, self.text_scroll, tw, min(th, body.get_height() - self.text_scroll))
        surf.blit(body, (tx, ty), area)
        if body.get_height() > th:
            sb = L["text_scroll"]
            self._scrollbar(surf, sb["x"], sb["w"], ty, th, th, body.get_height(),
                            self.text_scroll, body.get_height() - th)

    # ── Fyrir prófin ──────────────────────────────
    def text_rects(self, entry, t):
        """[(texti, rect á skjánum)] alls texta hægri helmingsins fyrir þrep t (óskrunað):
        nafn, flokkur, teljari og línur textareitsins."""
        out = []
        ui = getattr(strings, "CODEX_UI", {})
        _, counter = self.progress(entry)
        name = entry.name if t > 0 else ui.get("unknown", "???")
        spec = L["name"]
        font = self._font(spec["size"])
        for k, line in enumerate(wrap_lines(font, name or "", spec["w"])[:2]):
            w, h = font.size(line)
            out.append((line, pygame.Rect(spec["pos"][0], spec["pos"][1] - h // 2
                                          + k * font.get_linesize(), w, h)))
        for spec_key, text in (("cat", ui.get("categories", {}).get(entry.cat, "")),
                               ("counter", codex.counter_text(counter, self.reg))):
            if text:
                sp = L[spec_key]
                w, h = self._font(sp["size"]).size(text)
                out.append((text, pygame.Rect(sp["pos"][0], sp["pos"][1] - h // 2, w, h)))
        texts = codex.all_rule_texts(entry, self.reg)
        tx, ty, _tw, _th = L["text"]["rect"]
        lh = self._font(L["text"]["size"]).get_linesize()
        y = ty
        for text, size, _color, gap in self.body_lines(t, texts):
            y += gap
            w, h = self._font(size).size(text)
            out.append((text, pygame.Rect(tx, y, w, h)))
            y += lh
        return out
