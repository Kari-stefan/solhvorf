"""PauseState: overlay sem frystir RunState (kafli 14, „Skjár: Pása og kort“).

Rúnalistinn (M5): tákn, nafn og áhrif hverrar rúnar runsins (mest 8 línur);
stóra kortið (M2) er 4 px á tile.

Útlit (áfangi 2 · P15): leikurinn undir dökknar með daufri blárri slikju; spjöldin
þrjú koma inn með stuttri hreyfingu (mest 150 ms; hnapparnir virka strax). Hver rún
hefur tákn í lit rarity með litlum bjarma; kortið er í ramma með áttavitaskrauti,
núverandi herbergi púlsar og nafn hæðar og tími eru undir því. Kyrrstæð lög
(dimma, rúnalisti, skraut, textar) eru í cache; hreyfing úr uppsöfnuðum dt.

v3 · V19: áhrif hverrar rúnar eru í tveimur 16 px línum í stað „…“ (rune_effect_lines):
nafn og fyrri línan hægra megin við táknið, seinni línan nær undir táknið (svo öll 18
áhrifin rúmist í spjaldinu, sem er óbreytt). Stillingar opnast með
`SettingsState(game, context="pause")` (engin eyðing vistunar). Pásan heldur Esc einu.
"""

import math

import pygame

from .. import strings
from ..config import COLORS, PALETTE, RARITY_COLORS, RUNES, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.glyphs import glow_pad, glyph_glow, glyph_image
from ..ui.widgets import (PX, UI_MOVE, UI_SELECT, Button, blit_panel, button_list_input,
                          focus_first, focused_index, mix, play_ui)
from .base import GameState

L = layout.PAUSE
SECONDS_PER_MINUTE = 60
DEFAULT_FLOOR_NUMBER = 1     # ef ekkert run fylgir
ELLIPSIS = "…"
MS_PER_S = 1000.0

# ── P15: dimma og innkoma ─────────────────────────
DIM_TINT = (6, 12, 34)      # dimman er dökkblá (alpha layout.DIM_ALPHA)
PANEL_IN_MS = 150           # spjöldin koma inn á 150 ms
PANEL_IN_OFFSET = {"panel_runes": (-28, 0), "panel_menu": (0, 18), "panel_map": (28, 0)}

# ── P15: rúnalistinn ──────────────────────────────
RUNE_GLYPH_W = 3
RUNE_GLOW_SPREAD = 5
RUNE_GLOW_ALPHA = 170
HEADER_RULE_DY = 16         # lína undir fyrirsögn (frá miðju hennar)
HEADER_RULE_MIX = 0.5
EMPTY_SLOTS = 3             # tómur listi: daufar raufar
EMPTY_SLOT_MIX = 0.35

# ── P15: kortið ───────────────────────────────────
MAP_INNER_INSET = 14        # innri rammi kortsins
MAP_FRAME_MIX = 0.25      # strikaður innri rammi: line → focus
COMPASS_POS = (36, 36)      # miðja áttavitans frá efra vinstra horni spjaldsins
COMPASS_R = 14
COMPASS_COLOR = PALETTE["s"]
COMPASS_NORTH = COLORS["focus"]
CURRENT_PULSE_S = 1.6
CURRENT_PULSE_MIX = 0.6     # púls: litur herbergis → hvítt
CURRENT_OUTLINE = 2
MAP_LABEL_DY = (-44, -22)   # nafn hæðar og tími: y frá neðri brún spjaldsins
MAP_LABEL_SIZES = (18, 16)

# ── V19: lína í rúnalistanum (46 px): þrjár línur af SMATT ×2 með 14 px bili ──
# (dx, dy) frá efra vinstra horni línunnar; dy er lóðrétt miðja textans.
RUNE_GLYPH_BOX = (16, 2, 20, 24)    # (dx, dy, w, h): táknið efst til vinstri
RUNE_NAME_POS = (44, 9)
RUNE_EFFECT_POS = ((44, 23), (16, 37))  # fyrri línan við hlið táknsins, seinni undir því


def fit_text(font, text, max_w):
    """Textinn óbreyttur ef hann kemst fyrir í max_w px, annars styttur með „…“."""
    if font.size(text)[0] <= max_w:
        return text
    while text and font.size(text + ELLIPSIS)[0] > max_w:
        text = text[:-1]
    return text.rstrip() + ELLIPSIS


def wrap_words(font, text, max_w):
    """── V24 ── texti í línum orð fyrir orð, hver mest max_w px (orð sem er eitt og sér
    breiðara fær sína línu)."""
    lines = []
    line = ""
    for word in text.split():
        cand = word if not line else f"{line} {word}"
        if line and font.size(cand)[0] > max_w:
            lines.append(line)
            line = word
        else:
            line = cand
    if line:
        lines.append(line)
    return lines


def rune_effect_widths(panel_w=None):
    """(breidd fyrri línu, breidd seinni línu) áhrifatexta í rúnalistanum."""
    if panel_w is None:
        panel_w = L["panel_runes"]["rect"][2]
    right = panel_w - layout.PAUSE_RUNES["pad_right"]
    return tuple(right - dx for dx, _ in RUNE_EFFECT_POS)


def rune_effect_lines(font, text, widths=None):
    """Áhrifatexti í mest tveimur línum (V19): fyrri línan fyllt orð fyrir orð upp í
    widths[0], afgangurinn í seinni línuna (widths[1]). Kemst afgangurinn ekki fyrir er
    hann styttur með „…“ (fit_text); öll 18 áhrifin rúmast (próf V19)."""
    w1, w2 = rune_effect_widths() if widths is None else widths
    if font.size(text)[0] <= w1:
        return [text]
    words = text.split()
    first = ""
    i = 0
    while i < len(words):
        cand = words[i] if not first else f"{first} {words[i]}"
        if first and font.size(cand)[0] > w1:
            break
        first = cand
        i += 1
    rest = " ".join(words[i:])
    if not rest:
        return [fit_text(font, first, w1)]
    return [first, fit_text(font, rest, w2)]


def format_time(seconds):
    total = int(seconds)
    return f"{total // SECONDS_PER_MINUTE:02d}:{total % SECONDS_PER_MINUTE:02d}"


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


PAUSE_IN, PAUSE_OUT = "pause_in", "pause_out"       # ── V22 ── hljóð pásunnar

# ── V24 ── kvöð hæðarinnar (Krossgötur) undir run-upplýsingunum, í smáa letrinu
CURSE_ADDON = "v24_krossgotur"
CURSE_LINE_H = 18           # bil milli lína (run_info er 16 px letur)
CURSE_PAD_X = 20            # spássía innan panel_menu hvorum megin

# ── V29 (ákvörðun A1, samsetning bylgju 6) ── fulli listi óvættavalsins undir kvöðinni
ROTATION_ADDON = "v29_verur"
ROTATION_PAUSE_DEFAULT = {"pause": "Á kreiki í nótt: {names}", "sep": ", ", "last": " og ",
                          "more": " o.fl."}
ROTATION_GAP = 8            # minnsta bil milli línanna og hnappa / brúnar spjaldsins


class PauseState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.run = None
        self.buttons = []
        self._mouse = None
        self._dim = None
        self.age_ms = 0.0
        self._runes_key = None
        self._runes_img = None
        self._texts = {}
        self._curse_lines = {}           # ── V24 ── kvöð -> línur (cache)
        self._rotation_lines = {}        # ── V29 ── (nöfn, rými) -> línur (cache)
        self._map_frame = None
        self._quiet = False             # ── V22 (M) ── „Halda áfram“ virkjað í þessum ramma

    def enter(self, run=None, **kwargs):
        self.run = run
        P = strings.PAUSE
        self.buttons = [
            Button(L["btn_resume"]["rect"], P["resume"], self._press(self._resume, quiet=True)),
            Button(L["btn_settings"]["rect"], P["settings"], self._press(self._settings)),
            Button(L["btn_abandon"]["rect"], P["abandon"], self._press(self._abandon)),
            Button(L["btn_menu"]["rect"], P["menu"], self._press(self._to_menu)),
        ]
        focus_first(self.buttons)
        self.age_ms = 0.0
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        audio = getattr(self.game, "audio", None)       # ── V15 ── tónlist × 0,4
        if audio is not None:
            audio.duck_pause(True)
        play_ui(self.game, PAUSE_IN)                    # ── V22 ──

    def exit(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)
        audio = getattr(self.game, "audio", None)       # ── V15 ──
        if audio is not None:
            audio.duck_pause(False)
        play_ui(self.game, PAUSE_OUT)                   # ── V22 ──

    # ── Aðgerðir ──────────────────────────────────
    def _press(self, action, quiet=False):
        """── V22 (ákvörðun M) ── aðgerð hnapps: ui_select og svo aðgerðin, eins og
        button_list_input(game=…) gerir. „Halda áfram“ (quiet) spilar hvorki ui_select né
        ui_move: exit spilar pause_out, svo aðgerðin spili nákvæmlega eitt hljóð."""
        def press():
            if quiet:
                self._quiet = True
            else:
                play_ui(self.game, UI_SELECT)
            action()
        return press

    def _resume(self):
        self.game.stack.pop()

    def _settings(self):
        from .settings import SettingsState
        self.game.stack.push(SettingsState(self.game, context="pause"))   # ── V19 ──

    def _run_state(self):
        """Runið undir pásunni (self.run, annars RunState í staflanum)."""
        if self.run is not None:
            return self.run
        from .run import RunState
        for state in reversed(self.game.stack.states):
            if isinstance(state, RunState):
                return state
        return None

    def _end_run(self):
        """Runið endar sem "abandoned": silfrið lagt inn (RunState.abandon)."""
        run = self._run_state()
        if run is not None:
            run.abandon()

    def _abandon(self):
        """„Hætta í runi“ → baðstofan (kafli 21). ── V20 ── spyr fyrst (ConfirmState) ef
        runið er komið af stað (states/confirm.ask_end_run)."""
        from .confirm import ask_end_run
        if not ask_end_run(self.game, self._run_state(), self._do_abandon):
            self._do_abandon()

    def _do_abandon(self):
        self._end_run()
        self.game.stack.pop()
        self.game.open_hub()

    def _to_menu(self):
        """„Aðalvalmynd“. ── V20 ── spyr fyrst eins og „Hætta í runi“."""
        from .confirm import ask_end_run
        if not ask_end_run(self.game, self._run_state(), self._do_to_menu):
            self._do_to_menu()

    def _do_to_menu(self):
        from .main_menu import MainMenuState
        self._end_run()
        self.game.slide(-1) if hasattr(self.game, "slide") else self.game.fade()   # ── V41 ──
        self.game.stack.pop()
        self.game.stack.switch(MainMenuState(self.game))

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            self._resume()                              # V22: exit spilar pause_out
            return
        # ── V22 (ákvörðun M) ── hnapparnir án hljóða widgets: ui_select kemur úr _press og
        # ui_move hér (eins og button_list_input með game), nema „Halda áfram“ hafi verið
        # virkjað (þá aðeins pause_out við exit)
        self._quiet = False
        before = focused_index(self.buttons)
        self._mouse = button_list_input(self.buttons, inp, self._mouse)
        if not self._quiet and focused_index(self.buttons) != before:
            play_ui(self.game, UI_MOVE)

    def update(self, dt):
        self.age_ms += dt * MS_PER_S

    # ── Hjálparföll teikningar ────────────────────
    def _text(self, text, size, color):
        key = (text, size, tuple(pygame.Color(color)))
        img = self._texts.get(key)
        if img is None:
            if len(self._texts) > 48:
                self._texts.clear()
            img = self.game.assets.font(size).render(text, True, pygame.Color(color))
            self._texts[key] = img
        return img

    def _blit_text(self, surf, text, pos, size, color, align="center"):
        img = self._text(text, size, color)
        r = img.get_rect()
        if align == "left":
            r.midleft = pos
        elif align == "right":
            r.midright = pos
        else:
            r.center = pos
        surf.blit(img, r)
        return r

    def panel_offset(self, key):
        """Hliðrun spjalds `key` í innkomu (0, 0 þegar hún er búin)."""
        k = 1.0 - ease_out(self.age_ms / PANEL_IN_MS)
        dx, dy = PANEL_IN_OFFSET[key]
        return (int(round(dx * k)), int(round(dy * k)))

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        if self._dim is None:
            self._dim = pygame.Surface(WINDOW, pygame.SRCALPHA)
            self._dim.fill((*DIM_TINT, layout.DIM_ALPHA))
        surf.blit(self._dim, (0, 0))

        run = self.run
        # Miðjuspjaldið: titill, hnappar og upplýsingar um runið.
        off = self.panel_offset("panel_menu")
        blit_panel(surf, pygame.Rect(L["panel_menu"]["rect"]).move(off))
        t = L["title"]
        self._blit_text(surf, strings.PAUSE["title"], (t["pos"][0] + off[0], t["pos"][1] + off[1]),
                        t["size"], UI["text"])
        for b in self.buttons:
            b.draw(surf, self.game.assets, off)
        time_s = run.time_s if run is not None else 0.0
        seed = run.seed if run is not None else 0
        ctx = getattr(run, "ctx", None)
        floor_n = ctx.biome_index if ctx is not None else DEFAULT_FLOOR_NUMBER
        info = strings.PAUSE["run_info"].format(
            floor=floor_n, time=format_time(time_s), seed=seed)
        level = getattr(run, "skammdegi_level", 0)                 # ── V26 ──
        if isinstance(level, int) and level >= 1:
            info += strings.PAUSE["run_info_skammdegi"].format(n=level)
        ri = L["run_info"]
        curse = self.curse_lines(run)                    # ── V24 ── [] án kvaðar
        curse = curse + self.rotation_lines(run, room=self.extra_line_room() - len(curse))
        info_y = ri["pos"][1] - CURSE_LINE_H * max(0, len(curse) - 1)
        self._blit_text(surf, info, (ri["pos"][0] + off[0], info_y + off[1]), ri["size"],
                        UI["text_dim"])
        for i, line in enumerate(curse):
            self._blit_text(surf, line, (ri["pos"][0] + off[0],
                                         info_y + CURSE_LINE_H * (i + 1) + off[1]),
                            ri["size"], UI["text_dim"])

        self._draw_runes(surf, run)
        self._draw_map(surf, run, floor_n, time_s)

    # ── V24 ── kvöð hæðarinnar ────────────────────
    def curse_lines(self, run=None):
        """Línur kvaðarinnar í pásu: [] nema kvöð sé virk á hæðinni (viðbótin
        v24_krossgotur); „Kvöð: {name}. {text}“ í einni línu ef hún rúmast innan
        panel_menu, annars tvær (nafn, svo texti); textinn sem kemst ekki í eina línu
        fer orð fyrir orð í fleiri (Tollur: þrjár línur alls). Run-upplýsingarnar
        færast upp um eina línu fyrir hverja línu umfram eina; línurnar eru í cache."""
        run = self.run if run is None else run
        get = getattr(getattr(run, "addons", None), "get", None)
        addon = get(CURSE_ADDON) if get is not None else None
        curse = addon.curse() if addon is not None and hasattr(addon, "curse") else None
        if curse is None:
            return []
        lines = self._curse_lines.get(curse)
        if lines is None:
            C = strings.CROSSROADS
            t = C["curses"][curse]
            font = self.game.assets.font(L["run_info"]["size"])
            max_w = L["panel_menu"]["rect"][2] - 2 * CURSE_PAD_X
            one = C["pause"].format(name=t["name"], text=t["text"])
            if font.size(one)[0] <= max_w:
                lines = [one]
            else:
                lines = [C["pause_name"].format(name=t["name"]),
                         *wrap_words(font, t["text"], max_w)]
            self._curse_lines[curse] = lines
        return lines

    # ── V29 (ákvörðun A1, bylgja 6) ── óvættaval ──
    def extra_line_room(self):
        """Fjöldi lína sem rúmast undir run-upplýsingunum (kvöð og óvættaval saman): run-
        upplýsingarnar færast upp um línu fyrir hverja línu umfram eina, en aldrei nær
        hnappinum „Aðalvalmynd“ en ROTATION_GAP px."""
        btn = L["btn_menu"]["rect"]
        top = btn[1] + btn[3] + ROTATION_GAP
        return 1 + max(0, (L["run_info"]["pos"][1] - top) // CURSE_LINE_H)

    def rotation_lines(self, run=None, room=None):
        """Línur óvættavalsins í pásu: [] nema óvættaval sé virkt (viðbótin v29_verur);
        „Á kreiki í nótt: {nöfn}“ með ÖLLUM nöfnunum, vafið orð fyrir orð innan panel_menu
        eins og kvöðin. Rúmist það ekki í `room` línum (kvöð tekur sitt fyrst) eru nöfn
        tekin aftan af („… o.fl.“, minnst eitt); room ≤ 0 gefur []. Í cache."""
        run = self.run if run is None else run
        get = getattr(getattr(run, "addons", None), "get", None)
        addon = get(ROTATION_ADDON) if get is not None else None
        fn = getattr(addon, "pause_names", None)
        names = tuple(fn()) if fn is not None else ()
        room = self.extra_line_room() if room is None else room
        if not names or room <= 0:
            return []
        key = (names, room)
        lines = self._rotation_lines.get(key)
        if lines is None:
            from ..world.rotation import banner_text
            T = dict(ROTATION_PAUSE_DEFAULT)
            T.update(getattr(strings, "ROTATION", None) or {})
            font = self.game.assets.font(L["run_info"]["size"])
            max_w = L["panel_menu"]["rect"][2] - 2 * CURSE_PAD_X
            text = banner_text(names, {**T, "banner": T["pause"]},
                               fits=lambda t: len(wrap_words(font, t, max_w)) <= room)
            lines = wrap_words(font, text, max_w)[:room]
            self._rotation_lines[key] = lines
        return lines

    def rune_ids(self, run=None):
        run = self.run if run is None else run
        ctx = getattr(run, "ctx", None)
        runes = list(ctx.runes) if ctx is not None else []
        return runes[-layout.PAUSE_RUNES["max"]:]

    def _draw_runes(self, surf, run):
        """panel_runes: fyrirsögn „Rúnir“ og ein lína á rún (tákn, nafn, áhrif); í cache."""
        runes = tuple(self.rune_ids(run))
        if self._runes_img is None or self._runes_key != runes:
            self._runes_key = runes
            self._runes_img = self._build_runes(runes)
        rect = pygame.Rect(L["panel_runes"]["rect"]).move(self.panel_offset("panel_runes"))
        blit_panel(surf, rect)
        surf.blit(self._runes_img, rect)

    def rune_glyph_boxes(self, runes=None):
        """Rammar táknanna í rúnalistanum (skjáhnit, án innkomu)."""
        R = layout.PAUSE_RUNES
        runes = self.rune_ids() if runes is None else runes
        panel = pygame.Rect(L["panel_runes"]["rect"])
        gx, gy, gw, gh = RUNE_GLYPH_BOX
        out = []
        for i in range(len(runes)):
            top = panel.y + R["first_row_dy"] + i * R["row_h"]
            out.append(pygame.Rect(panel.x + gx, top + gy, gw, gh))
        return out

    def rune_rows(self, runes=None):
        """[(rid, nafn, [áhrifalínur])] rúnalistans (V19: mest tvær línur, ekkert „…“)."""
        runes = self.rune_ids() if runes is None else runes
        font = self.game.assets.font(layout.PAUSE_RUNES["effect"]["size"])
        out = []
        for rid in runes:
            info = strings.RUNES[rid]
            out.append((rid, info["name"], rune_effect_lines(font, info["effect"])))
        return out

    def _build_runes(self, runes):
        R = layout.PAUSE_RUNES
        assets = self.game.assets
        panel = pygame.Rect(L["panel_runes"]["rect"])
        img = pygame.Surface(panel.size, pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        h = R["header"]
        self._blit_text(img, strings.PAUSE["runes"], (h["dx"], h["dy"]), h["size"],
                        UI["text"], "left")
        rule = mix(UI["line"], COLORS["focus"], HEADER_RULE_MIX)
        y = h["dy"] + HEADER_RULE_DY
        img.fill(rule, (h["dx"], y, panel.w - 2 * h["dx"], PX))
        n, e = R["name"], R["effect"]
        gx, gy, gw, gh = RUNE_GLYPH_BOX
        if not runes:
            slot = mix(UI["panel"], UI["line"], 1.0 - EMPTY_SLOT_MIX)
            for i in range(EMPTY_SLOTS):
                top = R["first_row_dy"] + i * R["row_h"]
                box = pygame.Rect(gx, top + gy, gw, gh)
                pygame.draw.rect(img, slot, box, PX)
                img.fill(slot, (RUNE_NAME_POS[0], top + RUNE_NAME_POS[1] - 1, 120 - 30 * i, PX))
            return img
        for i, (rid, name, lines) in enumerate(self.rune_rows(runes)):
            top = R["first_row_dy"] + i * R["row_h"]
            color = RARITY_COLORS[RUNES[rid]["rarity"]]
            box = pygame.Rect(gx, top + gy, gw, gh)
            glow = glyph_glow(rid, box.size, color, RUNE_GLYPH_W, None, RUNE_GLOW_SPREAD, 2)
            glow.set_alpha(RUNE_GLOW_ALPHA)
            pad = glow_pad(RUNE_GLOW_SPREAD)
            img.blit(glow, (box.x - pad, box.y - pad))
            glow.set_alpha(255)
            img.blit(glyph_image(rid, box.size, color, RUNE_GLYPH_W, None, 0.45, 1), box)
            self._blit_text(img, name, (RUNE_NAME_POS[0], top + RUNE_NAME_POS[1]), n["size"],
                            UI["text"], "left")
            for (dx, dy), line in zip(RUNE_EFFECT_POS, lines):
                self._blit_text(img, line, (dx, top + dy), e["size"], UI["text_dim"], "left")
        return img

    def _build_map_frame(self):
        """Innri rammi kortsins og áttaviti (gegnsæ mynd í stærð spjaldsins)."""
        panel = pygame.Rect(L["panel_map"]["rect"])
        img = pygame.Surface(panel.size, pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        inner = pygame.Rect(0, 0, panel.w, panel.h).inflate(-2 * MAP_INNER_INSET,
                                                            -2 * MAP_INNER_INSET)
        frame = mix(UI["line"], COLORS["focus"], MAP_FRAME_MIX)
        # Strikaður innri rammi (2 px strik, 4 px bil).
        for x in range(inner.x, inner.right, 3 * PX):
            img.fill(frame, (x, inner.y, PX, PX))
            img.fill(frame, (x, inner.bottom - PX, PX, PX))
        for y in range(inner.y, inner.bottom, 3 * PX):
            img.fill(frame, (inner.x, y, PX, PX))
            img.fill(frame, (inner.right - PX, y, PX, PX))
        # Áttaviti: átta odda stjarna, norðuroddurinn gylltur.
        cx, cy = COMPASS_POS
        r = COMPASS_R
        dim = mix(UI["panel"], COMPASS_COLOR, 0.5)
        pygame.draw.circle(img, dim, (cx, cy), r - 4, 1)
        for k in range(8):
            a = math.radians(k * 45 - 90)
            length = r if k % 2 == 0 else r * 0.55
            tip = (cx + length * math.cos(a), cy + length * math.sin(a))
            side = r * 0.18
            left = (cx + side * math.cos(a - math.pi / 2), cy + side * math.sin(a - math.pi / 2))
            right = (cx + side * math.cos(a + math.pi / 2), cy + side * math.sin(a + math.pi / 2))
            color = COMPASS_NORTH if k == 0 else (COMPASS_COLOR if k % 2 == 0 else dim)
            pygame.draw.polygon(img, pygame.Color(color), (left, tip, right))
        img.fill(pygame.Color(PALETTE["W"]), (cx - 1, cy - 1, PX, PX))
        return img

    def _draw_map(self, surf, run, floor_n, time_s):
        """Stóra kortið í panel_map (4 px á tile), ef runið hefur hæð með herbergjum."""
        off = self.panel_offset("panel_map")
        panel = pygame.Rect(L["panel_map"]["rect"]).move(off)
        blit_panel(surf, panel)
        if self._map_frame is None:
            self._map_frame = self._build_map_frame()
        surf.blit(self._map_frame, panel)
        floor = getattr(run, "floor", None)
        minimap = getattr(run, "minimap", None)
        if floor is not None and floor.rooms and minimap is not None:
            scale = layout.PAUSE_MAP_SCALE
            minimap.draw_large(surf, panel, floor, run.player.pos, scale, run.map_reveal)
            self._draw_current_room(surf, panel, floor, run.player.pos, scale)
        hud = getattr(run, "hud", None)
        biome = getattr(hud, "biome_name", "") if hud is not None else ""
        if biome:
            label = strings.HUD["floor_label"].format(n=floor_n, biome=biome)
        else:
            label = None
        cx = panel.centerx
        if label:
            self._blit_text(surf, label, (cx, panel.bottom + MAP_LABEL_DY[0]),
                            MAP_LABEL_SIZES[0], UI["text"])
        self._blit_text(surf, format_time(time_s), (cx, panel.bottom + MAP_LABEL_DY[1]),
                        MAP_LABEL_SIZES[1], UI["text_dim"])

    def _draw_current_room(self, surf, panel, floor, player_pos, scale):
        room = floor.room_at(player_pos) if player_pos is not None else None
        if room is None:
            return
        ox = panel.x + (panel.w - floor.w * scale) // 2
        oy = panel.y + (panel.h - floor.h * scale) // 2
        r = pygame.Rect(ox + room.x * scale, oy + room.y * scale, room.w * scale,
                        room.h * scale)
        k = 0.5 + 0.5 * math.sin(2 * math.pi * self.age_ms / MS_PER_S / CURRENT_PULSE_S)
        from ..ui.layout import ROOM_COLORS
        base = pygame.Color(ROOM_COLORS.get(room.type, UI["text_dim"]))
        color = base.lerp(pygame.Color(PALETTE["W"]), CURRENT_PULSE_MIX * k)
        pygame.draw.rect(surf, color, r.inflate(2 * CURRENT_OUTLINE, 2 * CURRENT_OUTLINE),
                         CURRENT_OUTLINE)
