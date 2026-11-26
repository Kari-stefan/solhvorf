"""SettingsState: stillingar (kafli 14, „Aðrir skjáir“; kafli 21 og 25).

Overlay í listaramma Ömmu: níu línur, 46 px hver (þrír sleðar fyrir hljóðstyrk,
fimm rofar og sleði fyrir screen shake). Hver breyting er skrifuð strax í
save_data["settings"], Game.apply_settings() beitir henni og Game.save() vistar;
vistað er aftur þegar skjánum er lokað (kafli 21).

Útlit (áfangi 2 · P25): titill með bjarma og skrautlínu; hver lína hefur
táknmynd vinstra megin við heitið (hátalari, hljóðbrella, nóta, þögn, skjár,
VSync, sverð, mælir, hjarta sem hristist), dauf skilrúm skipta listanum í hópa
(hljóð · skjár · leikur) og hægra megin við listann er lítil LIFANDI forskoðun
sem fylgir línunni í fókus: hljóðbylgja sem stækkar með sleðanum, nótur, skjár í
glugga eða fullum skjá, rifin mynd án VSync, „12“ yfir óvini, FPS-tala og kassi
sem hristist. Línurnar sjálfar (Slider / Toggle: hnit, rofi, braut, gildi) eru
óbreyttar; heitið er aðeins fært til hægri um táknið. Kyrrstætt efni er í einu
lagi; forskoðunin er teiknuð með formum og myndum í cache (ekkert nýtt per ramma).
"""

import math

import pygame

from .. import strings
from ..config import COLORS, PALETTE, UI
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.layout import SETTINGS_ROW
from ..ui.widgets import (UI_BACK, UI_MOVE, UI_SELECT, Slider, Toggle, blit_panel, mix,
                          play_ui)
from .achievements import Chrome, TextCache, diamond, scaled, trimmed
from .base import GameState

L = layout.SETTINGS
PERCENT = 100                # sleði 0–100 ↔ stilling 0.0–1.0
MS_PER_S = 1000.0
PX = 2

# (lykill í save_data["settings"], tegund línu) í þeirri röð sem línurnar birtast.
ROWS = (
    ("master_volume", Slider),
    ("sfx_volume", Slider),
    ("music_volume", Slider),
    ("muted", Toggle),
    ("fullscreen", Toggle),
    ("vsync", Toggle),
    ("damage_numbers", Toggle),
    ("show_fps", Toggle),
    ("screen_shake", Slider),
)

# ── P25: tákn, heiti og hópar ─────────────────────
ROW_ICONS = {
    "master_volume": "u_s_heild", "sfx_volume": "u_s_brellur", "music_volume": "u_s_tonlist",
    "muted": "u_s_thogn", "fullscreen": "u_s_skjar", "vsync": "u_s_vsync",
    "damage_numbers": "u_s_tala", "show_fps": "u_s_fps", "screen_shake": "u_s_hristingur",
}
ICON_SCALE = 2
ICON_CX = 32                 # miðja táknsins (dx frá vinstri brún línu)
LABEL_DX = 56                # heitið færist úr dx 20 í dx 56 (táknið vinstra megin)
LABEL_FOCUS = COLORS["focus"]
GROUP_ENDS = ("muted", "vsync")          # skilrúm á eftir þessum línum: hljóð · skjár · leikur
DIVIDER_COLOR = mix(UI["line"], COLORS["focus"], 0.25)
DIVIDER_INSET = 24
DIVIDER_ALPHA = 200

# ── P25: forskoðun ────────────────────────────────
PREVIEW_X = 1052
PREVIEW_SIZE = (212, 156)
PREVIEW_PAD = 14
PREVIEW_FOLLOW = 10.0        # hve hratt forskoðunin eltir línuna í fókus (1/s)
POINTER_COLOR = COLORS["focus"]
SKY_TOP = PALETTE["B"]
SKY_BOTTOM = mix(PALETTE["B"], PALETTE["P"], 0.5)
GROUND = PALETTE["K"]
MOUNTAIN = mix(PALETTE["B"], COLORS["bg"], 0.45)
SUN = PALETTE["y"]
MONITOR = PALETTE["G"]
MONITOR_HI = PALETTE["g"]
SCREEN_BG = COLORS["bg"]
BAR_COLOR = COLORS["focus"]
BAR_HI = PALETTE["Y"]
BAR_DIM = mix(UI["line"], UI["panel"], 0.2)
EQ_BARS = 15
EQ_BAR_W = 6
EQ_GAP = 3
RING_COLOR = PALETTE["o"]
NOTE_COLOR = PALETTE["c"]
MUTE_X = UI["danger"]
OK_MARK = UI["ok"]
TEAR_PX = 10
HIT_PERIOD_S = 1.3
HIT_FLASH_S = 0.12
DAMAGE_TEXT = "12"           # forskoðun: tala sem birtist yfir óvini (ekki texti, mynd)
DAMAGE_SIZE = 30
DAMAGE_RISE = 30
FPS_TEXT = "60"
FPS_SIZE = 22
SHAKE_PERIOD_S = 1.1
SHAKE_PX = 9                 # mesta hristing við 100 %
ENEMY_SPRITE = "draugur"
HERO_SPRITE = "sunna"
PREVIEW_SPRITE_SCALE = 3


def row_rect(i):
    """Lína i (0..8): (252, 154 + i × 46), 776 × 40."""
    x, y, w, _ = L["list"]["rect"]
    pad = L["row_pad"]
    return pygame.Rect(x + pad, y + L["row_top"] + i * L["row_pitch"], w - 2 * pad,
                       L["row_h"])


def to_widget(kind, value):
    if kind is Slider:
        return int(round(float(value) * PERCENT))
    return bool(value)


def to_setting(kind, value):
    if kind is Slider:
        return value / PERCENT
    return bool(value)


def preview_target_y(focus):
    """Efri brún forskoðunar þegar línan focus er í fókus: miðjuð á línuna, innan listans."""
    lst = pygame.Rect(L["list"]["rect"])
    y = row_rect(focus).centery - PREVIEW_SIZE[1] // 2
    return max(lst.top, min(lst.bottom - PREVIEW_SIZE[1], y))


class SettingsState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.rows = []               # [(lykill, widget)]
        self.focus = 0
        self._mouse = None
        self._drag = None            # Slider sem verið er að draga
        self.age_ms = 0.0
        self.preview_y = float(preview_target_y(0))
        self._chrome = None
        self._texts = None
        self._imgs = {}

    # ── Líftími ───────────────────────────────────
    def enter(self, **kwargs):
        self.rows = []
        for i, (key, kind) in enumerate(ROWS):
            label = strings.SETTINGS[key]
            if kind is Slider:
                widget = Slider(row_rect(i), label)
            else:
                widget = Toggle(row_rect(i), label)
            self.rows.append((key, widget))
        self.focus = 0
        self._drag = None
        self._sync()
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        self.preview_y = float(preview_target_y(0))

    def exit(self):
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    @property
    def settings(self):
        return self.game.settings

    @property
    def widgets(self):
        return [w for _, w in self.rows]

    @property
    def keys(self):
        return [k for k, _ in self.rows]

    def _sync(self):
        """Widgetin fylgja vistuninni (t.d. ef M eða F11 breytti stillingu)."""
        settings = self.settings
        for i, (key, widget) in enumerate(self.rows):
            value = to_widget(type(widget), settings[key])
            if isinstance(widget, Slider):
                if widget is not self._drag:
                    widget.set(value)
            else:
                widget.value = value
            widget.focused = i == self.focus

    # ── Breytingar ────────────────────────────────
    def commit(self, index):
        """Gildi línu index skrifað í stillingarnar, beitt strax og vistað strax."""
        key, widget = self.rows[index]
        value = to_setting(type(widget), widget.value)
        if self.settings.get(key) == value:
            return False
        self.settings[key] = value
        self.game.apply_settings()
        self.game.save()
        return True

    def change(self, index, direction):
        """A/D (direction −1/+1): sleði um eitt skref, rofi víxlast."""
        _, widget = self.rows[index]
        if isinstance(widget, Slider):
            widget.adjust(direction)
        else:
            widget.toggle()
        return self.commit(index)

    def _change_with_sound(self, index, direction):
        """A/D eða Enter: rofi → ui_select; sleði sem breytist → ui_move."""
        is_toggle = isinstance(self.rows[index][1], Toggle)
        changed = self.change(index, direction)
        if is_toggle:
            play_ui(self.game, UI_SELECT)
        elif changed:
            play_ui(self.game, UI_MOVE)
        return changed

    def close(self):
        self._drag = None
        self.game.save()             # kafli 21: vistast þegar skjánum er lokað
        self.game.stack.pop()

    # ── Inntak ────────────────────────────────────
    def handle_input(self, inp):
        if inp.pressed("pause"):
            play_ui(self.game, UI_BACK)
            self.close()
            return
        self._sync()
        n = len(self.rows)
        before = self.focus
        if inp.pressed("move_up"):
            self.focus = (self.focus - 1) % n
        if inp.pressed("move_down"):
            self.focus = (self.focus + 1) % n

        mouse = tuple(inp.mouse_pos)
        if self._mouse is not None and mouse != self._mouse and self._drag is None:
            for i in range(n):
                if row_rect(i).collidepoint(mouse):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(self.game, UI_MOVE)

        if inp.pressed("primary"):
            for i, (_, widget) in enumerate(self.rows):
                if not widget.rect.collidepoint(mouse):
                    continue
                self.focus = i
                if isinstance(widget, Toggle):
                    play_ui(self.game, UI_SELECT)
                    widget.toggle()
                    self.commit(i)
                elif widget.hit_track(mouse):
                    self._drag = widget
                    widget.set_from_x(mouse[0])
                    self.commit(i)
                break
        elif self._drag is not None:
            if inp.held("primary"):
                self._drag.set_from_x(mouse[0])
                self.commit(self.widgets.index(self._drag))
            else:
                self._drag = None

        if inp.pressed("move_left"):
            self._change_with_sound(self.focus, -1)
        if inp.pressed("move_right"):
            self._change_with_sound(self.focus, 1)
        if inp.pressed("confirm") and isinstance(self.rows[self.focus][1], Toggle):
            self._change_with_sound(self.focus, 1)
        for i, (_, widget) in enumerate(self.rows):
            widget.focused = i == self.focus

    def update(self, dt):
        """Aðeins útlit: klukka forskoðunar og forskoðunin eltir línuna í fókus."""
        self.age_ms += dt * MS_PER_S
        target = preview_target_y(self.focus) if self.rows else self.preview_y
        k = min(1.0, dt * PREVIEW_FOLLOW)
        self.preview_y += (target - self.preview_y) * k
        if abs(target - self.preview_y) < 0.5:
            self.preview_y = float(target)

    # ── Cache ─────────────────────────────────────
    def _img(self, name, scale, white=False, outline=True):
        key = (name, scale, white, outline)
        img = self._imgs.get(key)
        if img is None:
            img = scaled(trimmed(self.game.assets.sprite(name, white=white, outline=outline)),
                         scale)
            self._imgs[key] = img
        return img

    def _build_chrome(self):
        assets = self.game.assets
        S = strings.SETTINGS
        self._texts = TextCache(assets)
        self._chrome = Chrome(assets, S["title"], L["title"], S["hint"], L["hint"],
                              layout.LIST_DIM_ALPHA)
        layer = self._chrome.layer
        blit_panel(layer, L["list"]["rect"])
        # Skilrúm milli hópa, í 6 px bilinu milli lína.
        c = pygame.Color(DIVIDER_COLOR)
        for i, (key, _) in enumerate(ROWS):
            if key not in GROUP_ENDS:
                continue
            r = row_rect(i)
            y = r.bottom + (L["row_pitch"] - L["row_h"]) // 2 - 1
            x0, x1 = r.x + DIVIDER_INSET, r.right - DIVIDER_INSET
            cx = (x0 + x1) // 2
            line = pygame.Surface((x1 - x0, PX), pygame.SRCALPHA)
            for x in range(0, x1 - x0, PX):
                d = abs(x0 + x - cx) / ((x1 - x0) / 2)
                line.fill((c.r, c.g, c.b, int(DIVIDER_ALPHA * (1.0 - d) ** 0.6)), (x, 0, PX, PX))
            layer.blit(line, (x0, y))
            diamond(layer, c, (cx, y + 1), 1)

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        if self._chrome is None:
            self._build_chrome()
        self._sync()
        assets = self.game.assets
        self._chrome.draw(surf, self.age_ms)
        spec = SETTINGS_ROW["label"]
        for key, widget in self.rows:
            label = widget.label
            widget.label = ""                # heitið er teiknað hér, hægra megin við táknið
            try:
                widget.draw(surf, assets)
            finally:
                widget.label = label
            r = widget.rect
            icon = self._img(ROW_ICONS[key], ICON_SCALE)
            surf.blit(icon, icon.get_rect(center=(r.x + ICON_CX, r.centery)))
            color = LABEL_FOCUS if widget.focused else UI["text"]
            img = self._texts.get(label, spec["size"], color)
            surf.blit(img, img.get_rect(midleft=(r.x + LABEL_DX, r.centery)))
        self._draw_preview(surf)

    # ── Forskoðun ─────────────────────────────────
    def preview_rect(self):
        return pygame.Rect(PREVIEW_X, int(round(self.preview_y)), *PREVIEW_SIZE)

    def _value(self, key):
        for k, w in self.rows:
            if k == key:
                return w.value
        return 0

    def _draw_preview(self, surf):
        if not self.rows:
            return
        rect = self.preview_rect()
        blit_panel(surf, rect)
        # Bendill frá línunni í fókus að forskoðuninni.
        row = row_rect(self.focus)
        y = max(rect.top + 10, min(rect.bottom - 10, row.centery))
        pc = pygame.Color(POINTER_COLOR)
        for k in range(4):
            surf.fill(pc, (rect.x - 2 * k * PX - PX, y - k * PX, PX, (2 * k + 1) * PX))
        inner = rect.inflate(-2 * PREVIEW_PAD, -2 * PREVIEW_PAD)
        key = self.rows[self.focus][0]
        t = self.age_ms / MS_PER_S
        old_clip = surf.get_clip()
        surf.set_clip(inner)
        try:
            draw = getattr(self, "_pv_" + key)
            draw(surf, inner, t)
        finally:
            surf.set_clip(old_clip)

    def _muted(self):
        return bool(self._value("muted"))

    def _volume(self, key):
        v = self._value(key) / PERCENT
        if key != "master_volume":
            v *= self._value("master_volume") / PERCENT
        return 0.0 if self._muted() else v

    def _eq(self, surf, area, t, level, speed=1.0):
        """Jafnvægisstikur (equalizer) sem hækka með level (0..1)."""
        n = EQ_BARS
        w = n * EQ_BAR_W + (n - 1) * EQ_GAP
        x0 = area.centerx - w // 2
        half = area.h // 2 - 4
        for i in range(n):
            env = math.sin(math.pi * (i + 0.5) / n)
            wob = 0.55 + 0.45 * math.sin(2 * math.pi * (t * 1.7 * speed + i * 0.31)) \
                * math.sin(2 * math.pi * (t * 0.6 * speed + i * 0.13))
            h = int(round(PX + level * half * env * wob))
            h -= h % PX
            x = x0 + i * (EQ_BAR_W + EQ_GAP)
            if level <= 0:
                surf.fill(pygame.Color(BAR_DIM), (x, area.centery - 1, EQ_BAR_W, PX))
                continue
            surf.fill(pygame.Color(BAR_COLOR), (x, area.centery - h, EQ_BAR_W, 2 * h))
            surf.fill(pygame.Color(BAR_HI), (x, area.centery - h, EQ_BAR_W, PX))

    def _speaker(self, surf, area, name="u_s_heild"):
        img = self._img(name, 3)
        r = img.get_rect(midleft=(area.x, area.centery))
        surf.blit(img, r)
        return r

    def _pv_master_volume(self, surf, inner, t):
        self._eq(surf, inner, t, self._volume("master_volume"))
        if self._muted():
            self._mute_x(surf, inner.center, 14)

    def _pv_sfx_volume(self, surf, inner, t):
        level = self._volume("sfx_volume")
        img = self._img("u_s_brellur", 4)
        c = inner.center
        n = int(math.ceil(level * 4))
        for k in range(n):
            u = (t / 1.2 + k / 4.0) % 1.0
            radius = int(img.get_width() // 2 + u * (inner.h // 2 + 10) * (0.4 + 0.6 * level))
            col = mix(RING_COLOR, UI["panel"], u)
            pygame.draw.circle(surf, col, c, radius, PX)
        bounce = int(round(2 * level * math.sin(2 * math.pi * t * 2.2)))
        surf.blit(img, img.get_rect(center=(c[0], c[1] + bounce)))
        if self._muted():
            self._mute_x(surf, c, 14)

    def _pv_music_volume(self, surf, inner, t):
        level = self._volume("music_volume")
        low = pygame.Rect(inner.x, inner.centery, inner.w, inner.h // 2)
        self._eq(surf, low, t, level * 0.8, speed=0.7)
        note = self._img("u_s_tonlist", 3)
        n = int(math.ceil(level * 3))
        for k in range(n):
            u = (t / 2.4 + k / 3.0) % 1.0
            x = inner.x + 30 + k * 58 + int(10 * math.sin(2 * math.pi * (u + k * 0.3)))
            y = inner.centery + 6 - int(u * (inner.h // 2 + 18))
            note.set_alpha(int(255 * math.sin(math.pi * u)))
            surf.blit(note, note.get_rect(center=(x, y)))
        note.set_alpha(255)
        if self._muted():
            self._mute_x(surf, inner.center, 14)

    def _mute_x(self, surf, center, r):
        cx, cy = center
        col = pygame.Color(MUTE_X)
        for d in range(-r, r + 1, PX):
            surf.fill(col, (cx + d - PX, cy + d - PX, 2 * PX, 2 * PX))
            surf.fill(col, (cx + d - PX, cy - d - PX, 2 * PX, 2 * PX))

    def _pv_muted(self, surf, inner, t):
        if self._muted():
            img = self._img("u_s_thogn", 5)
            surf.blit(img, img.get_rect(center=inner.center))
            return
        img = self._img("u_s_heild", 5)
        r = img.get_rect(center=(inner.centerx - 12, inner.centery))
        surf.blit(img, r)
        col = pygame.Color(BAR_COLOR)
        for k in range(3):
            u = (t / 1.0 + k / 3.0) % 1.0
            rad = 34 + int(u * 30)
            rr = pygame.Rect(0, 0, 2 * rad, 2 * rad)
            rr.center = (r.centerx - 8, inner.centery)
            pygame.draw.arc(surf, mix(col, UI["panel"], u), rr, -0.8, 0.8, PX)

    def _scene(self, surf, area, t, hero=True):
        """Lítil næturmynd: himinn, fjöll, sól og Sunna (í area, klippt)."""
        old = surf.get_clip()
        surf.set_clip(area.clip(old))
        try:
            hsky = area.h * 2 // 3
            for k in range(0, hsky, PX):
                surf.fill(mix(SKY_TOP, SKY_BOTTOM, k / max(1, hsky)),
                          (area.x, area.y + k, area.w, PX))
            sun = (area.x + area.w * 3 // 4, area.y + hsky // 2)
            pygame.draw.circle(surf, pygame.Color(SUN), sun, max(3, area.h // 9))
            base = area.y + hsky
            pts = [(area.x, base)]
            for k in range(7):
                x = area.x + k * area.w // 6
                y = base - (area.h // 5 if k % 2 else area.h // 12)
                pts.append((x, y))
            pts.append((area.right, base))
            pygame.draw.polygon(surf, pygame.Color(MOUNTAIN), pts)
            surf.fill(pygame.Color(GROUND), (area.x, base, area.w, area.bottom - base))
            if hero:
                scale = 2 if area.h > 50 else 1
                img = self._img(HERO_SPRITE, scale)
                x = area.x + int((area.w - img.get_width()) * (0.5 + 0.4 * math.sin(t * 0.9)))
                surf.blit(img, (x, base - img.get_height() + 2 * scale))
        finally:
            surf.set_clip(old)

    def _monitor(self, surf, inner):
        """Skjár með fæti; skilar myndfletinum."""
        mon = pygame.Rect(0, 0, inner.w - 24, inner.h - 22)
        mon.midtop = (inner.centerx, inner.y)
        surf.fill(pygame.Color(MONITOR), mon)
        surf.fill(pygame.Color(MONITOR_HI), (mon.x, mon.y, mon.w, PX))
        stand = pygame.Rect(0, 0, 16, 10)
        stand.midtop = (mon.centerx, mon.bottom)
        surf.fill(pygame.Color(MONITOR), stand)
        foot = pygame.Rect(0, 0, 56, 6)
        foot.midtop = (mon.centerx, stand.bottom)
        surf.fill(pygame.Color(MONITOR), foot)
        screen = mon.inflate(-4 * PX, -4 * PX)
        surf.fill(pygame.Color(SCREEN_BG), screen)
        return screen

    def _pv_fullscreen(self, surf, inner, t):
        screen = self._monitor(surf, inner)
        if self._value("fullscreen"):
            self._scene(surf, screen, t)
            return
        win = screen.inflate(-screen.w // 3, -screen.h // 3)
        win.y += 4
        bar = pygame.Rect(win.x, win.y - 8, win.w, 8)
        surf.fill(pygame.Color(MONITOR_HI), bar)
        surf.fill(pygame.Color(UI["danger"]), (bar.right - 7, bar.y + 2, 4, 4))
        self._scene(surf, win, t)

    def _pv_vsync(self, surf, inner, t):
        screen = self._monitor(surf, inner)
        self._scene(surf, screen, t, hero=False)
        u = (t / 1.6) % 1.0
        x = screen.x + int(u * (screen.w + 20)) - 20
        bar = pygame.Rect(x, screen.y, 14, screen.h)
        col = pygame.Color(UI["text"])
        if self._value("vsync"):
            surf.fill(col, bar.clip(screen))
            self._check(surf, (screen.right - 14, screen.y + 10))
            return
        tear = screen.y + int(((t * 0.83) % 1.0) * screen.h)
        top = pygame.Rect(bar.x, screen.y, bar.w, tear - screen.y)
        low = pygame.Rect(bar.x - TEAR_PX, tear, bar.w, screen.bottom - tear)
        surf.fill(col, top.clip(screen))
        surf.fill(col, low.clip(screen))
        surf.fill(pygame.Color(UI["danger"]), (screen.x, tear, screen.w, 1))

    def _check(self, surf, pos):
        x, y = pos
        col = pygame.Color(OK_MARK)
        for k, (dx, dy) in enumerate(((0, 0), (1, 1), (2, 2), (3, 1), (4, 0), (5, -1), (6, -2))):
            surf.fill(col, (x + dx * PX - 6, y + dy * PX, PX + 1, PX + 1))

    def _pv_damage_numbers(self, surf, inner, t):
        u = (t % HIT_PERIOD_S) / HIT_PERIOD_S
        hit_s = t % HIT_PERIOD_S
        white = hit_s < HIT_FLASH_S
        img = self._img(ENEMY_SPRITE, PREVIEW_SPRITE_SCALE, white=white)
        shake = int(round(3 * math.sin(hit_s * 90))) if hit_s < 0.25 else 0
        bob = int(round(3 * math.sin(2 * math.pi * t * 0.8)))
        r = img.get_rect(midbottom=(inner.centerx + shake, inner.bottom - 4 + bob))
        surf.blit(img, r)
        if not self._value("damage_numbers"):
            return
        num = self._texts.get(DAMAGE_TEXT, DAMAGE_SIZE, COLORS["focus"])
        num.set_alpha(int(255 * max(0.0, min(1.0, 1.6 * (1.0 - u)))))
        nr = num.get_rect(midbottom=(inner.centerx + 26, r.top + 6 - int(u * DAMAGE_RISE)))
        surf.blit(num, nr)
        num.set_alpha(255)

    def _pv_show_fps(self, surf, inner, t):
        screen = self._monitor(surf, inner)
        self._scene(surf, screen, t)
        if self._value("show_fps"):
            img = self._texts.get(FPS_TEXT, FPS_SIZE, UI["ok"])
            surf.blit(img, (screen.x + 4, screen.y + 3))

    def _pv_screen_shake(self, surf, inner, t):
        amount = self._value("screen_shake") / PERCENT
        u = (t % SHAKE_PERIOD_S) / SHAKE_PERIOD_S
        decay = max(0.0, 1.0 - u * 2.5)
        dx = int(round(SHAKE_PX * amount * decay * math.sin(t * 61.0)))
        dy = int(round(SHAKE_PX * amount * decay * 0.6 * math.cos(t * 47.0)))
        box = inner.inflate(-20, -12).move(dx, dy)
        self._scene(surf, box, t)
        pygame.draw.rect(surf, pygame.Color(MONITOR_HI), box, PX)
        if decay > 0 and amount > 0:
            heart = self._img("u_s_hristingur", 2)
            surf.blit(heart, heart.get_rect(center=(box.centerx, box.y + 16)))
