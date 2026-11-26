"""GameOverState: yfirlit eftir dauða (kafli 14, „Skjár: Game over og sigur“; kafli 21).

Ekki overlay. `enter(summary=...)` sendir `run_ended` nákvæmlega einu sinni
(MetaProgression leggur silfrið inn og Game vistar). „Í baðstofuna“ byrjar
baðstofuna (`game.open_hub()`, kafli 21).

VictoryState (states/victory.py) erfir rammann: textarnir, tölurnar, run_ended og
bakgrunnurinn eru í aðskildum aðferðum sem hann yfirskrifar.

Áfangi 2 · P14: ljósið slokknar. Lampi Sunnu logar á miðjum skjá fyrir ofan
titilinn; loginn flöktir, minnkar og slokknar á FLAME_OUT_MS, reykslæða stígur upp
og augu opnast í myrkrinu, eitt par af öðru. Titillinn kemur inn með köldum ljóma,
yfirlitið lið fyrir lið, silfrið telur upp og hnapparnir koma síðastir (þeir eru
virkir frá fyrsta ramma; aðeins myndin kemur seinna). Textar, raðir og hnit eru
óbreytt. Öll hreyfing er úr uppsöfnuðum tíma (anim_ms) og öll yfirborð í cache.
"""

import math

import pygame

from .. import strings
from ..config import COLORS, PALETTE, SILVER, UI
from ..ui import layout
from ..ui.widgets import (UI_MOVE, Button, button_list_input, draw_panel, draw_text_spec,
                          focus_first, focused_index, glow_text, play_ui, set_focus)
from .base import GameState

L = layout.GAME_OVER
SECONDS_PER_MINUTE = 60

# ── Útlit og tímar skjásins (áfangi 2 · P14; ekki spilunartölur) ──
# Hvenær hver hluti kemur inn (ms frá opnun): (byrjun, lengd).
REVEAL_GAME_OVER = {
    "title": (1100, 700),
    "cause": (1600, 450),
    "panel": (1900, 260),
    "rows": (2050, 150, 300),          # (byrjun, bil milli raða, lengd)
    "silver": (2900, 600),             # talning upp í silfrið
    "buttons": (3100, 90, 300),        # (byrjun, bil, lengd)
}
ROW_SLIDE_PX = 28                      # raðir renna inn frá vinstri
BUTTON_SLIDE_PX = 24                   # hnappar renna upp
SILVER_GHOST_ALPHA = 0                 # silfurlínan áður en talning hefst (VictoryState: dauf)
UI_PX = 2

# Lampinn (miðja efst, fyrir ofan titilinn)
LAMP_CENTER_X = 640
LAMP_TOP = 6                          # efri brún handfangsins
LAMP_BLOCK = 6                         # einn „pixill“ lampans
LAMP_GRID = (                          # n: rammi, N: dökkur rammi, .: tómt, g: gler
    "....nnn....",
    "...n...n...",
    "...n...n...",
    "..nnnnnnn..",
    ".nNNNNNNNn.",
    "..ngggggn..",
    "..ngggggn..",
    "..ngggggn..",
    "..ngggggn..",
    "..ngggggn..",
    "..ngggggn..",
    "..ngggggn..",
    ".nNNNNNNNn.",
    "..nNNNNNn..",
    "...nnnnn...",
)
LAMP_FRAME = PALETTE["n"]
LAMP_FRAME_DARK = PALETTE["N"]
LAMP_FRAME_COLD = PALETTE["x"]         # ramminn þegar ljósið er farið
LAMP_FRAME_COLD_DARK = PALETTE["K"]
LAMP_GLASS_LIT = PALETTE["o"]
LAMP_GLASS_COLD = PALETTE["K"]
FLAME_HOLD_MS = 400                    # loginn logar fullur svona lengi
FLAME_OUT_MS = 1700                    # … og er slokknaður hér
FLAME_MAX_H = 6                        # hæð logans í reitum (fullur)
FLAME_COLORS = (PALETTE["o"], PALETTE["y"], PALETTE["Y"])   # ytri, innri, kjarni
FLICKER = ((0.11, 21.0, 0.0), (0.07, 37.0, 1.3), (0.05, 53.0, 2.2))   # (styrkur, rad/s, fasi)
GUTTER_FROM = 0.45                     # undir þessum styrk hikstar loginn
GUTTER_HZ = 7.5
LAMP_GLOW_RADIUS = 190
LAMP_GLOW_COLOR = COLORS["lamp"]
GLOW_LEVELS = 16
# Reykur eftir að loginn slokknar
SMOKE_FROM_MS = 1550
SMOKE_PUFFS = 14
SMOKE_PERIOD_MS = 2600                 # líftími hvers reykhnoðra
SMOKE_RISE = 150                       # px upp á líftímanum (nær út fyrir skjáinn)
SMOKE_SWAY = 14
SMOKE_COLOR = PALETTE["G"]
SMOKE_FADE_MS = 4200                   # reykurinn þynnist og hverfur svona löngu eftir upphaf
SMOKE_R = (3, 9)                       # radíus (px) í byrjun og lok
# Augu í myrkrinu: (x, y, litur) í röð; opnast eitt par af öðru, hverfa og koma aftur.
EYES = (
    (168, 330, COLORS["danger"]), (1112, 300, COLORS["focus"]),
    (226, 560, COLORS["ice"]), (1050, 560, COLORS["danger"]),
    (120, 150, COLORS["focus"]), (1175, 140, COLORS["ice"]),
    (1200, 440, COLORS["danger"]), (84, 450, COLORS["focus"]),
)
EYES_FROM_MS = 1900
EYES_STAGGER_MS = 430
EYES_LIFE_MS = 1700
EYES_CYCLE_MS = 7000                   # hvert par kemur aftur á þessum fresti
EYES_OPEN_MS = 140
EYES_CLOSE_MS = 180
EYES_BLINK_AT = 0.55                   # blikk á þessu hlutfalli líftímans
EYES_BLINK_MS = 110
EYE_SIZE = (8, 6)
EYE_GAP = 14                           # bil milli augna
# Titillinn: daufur, kaldur ljómi
TITLE_GLOW_COLOR = COLORS["ice"]
TITLE_GLOW_SPREAD = 16
TITLE_GLOW_ALPHA = (70, 120)           # lágmark og hámark púlsins
TITLE_GLOW_PULSE_S = 4.2


def format_time(seconds):
    total = int(seconds)
    return f"{total // SECONDS_PER_MINUTE:02d}:{total % SECONDS_PER_MINUTE:02d}"


def kept_silver(silver):
    """Silfur sem er lagt inn eftir dauða: int(silver × SILVER["kept_on_death"])."""
    return int(silver * SILVER["kept_on_death"])


def ease_out(k):
    k = max(0.0, min(1.0, k))
    return 1.0 - (1.0 - k) ** 3


def reveal(ms, start, length):
    """0 → 1 (ease-out) frá start á length ms."""
    if ms < start:
        return 0.0
    return ease_out((ms - start) / max(1.0, length))


def flame_strength(ms):
    """Styrkur logans 0–1: fullur, minnkar svo og er 0 frá FLAME_OUT_MS."""
    if ms <= FLAME_HOLD_MS:
        return 1.0
    if ms >= FLAME_OUT_MS:
        return 0.0
    k = (ms - FLAME_HOLD_MS) / (FLAME_OUT_MS - FLAME_HOLD_MS)
    return max(0.0, 1.0 - k ** 1.4)


def flame_flicker(ms):
    """Flökt logans (margfaldari um 1); hikstar þegar hann er að slokkna."""
    s = ms / 1000.0
    f = 1.0 + sum(a * math.sin(w * s + p) for a, w, p in FLICKER)
    st = flame_strength(ms)
    if 0.0 < st < GUTTER_FROM:
        g = math.sin(2 * math.pi * GUTTER_HZ * s) * math.sin(5.3 * s + 0.7)
        if g > 0.35:
            f *= 0.45
    return f


def eye_open(ms, index):
    """Hve opið augnapar `index` er (0–1) ms frá opnun skjásins."""
    t = ms - EYES_FROM_MS - index * EYES_STAGGER_MS
    if t < 0:
        return 0.0
    t %= EYES_CYCLE_MS
    if t >= EYES_LIFE_MS:
        return 0.0
    k = 1.0
    if t < EYES_OPEN_MS:
        k = t / EYES_OPEN_MS
    elif t > EYES_LIFE_MS - EYES_CLOSE_MS:
        k = (EYES_LIFE_MS - t) / EYES_CLOSE_MS
    blink = EYES_LIFE_MS * EYES_BLINK_AT
    if abs(t - blink) < EYES_BLINK_MS / 2:
        k = min(k, abs(t - blink) / (EYES_BLINK_MS / 2))
    return max(0.0, min(1.0, k))


def _glow_levels(radius, color, falloff=1.7, peak=1.0):
    """GLOW_LEVELS ógegnsæjar ljómamyndir (svartur grunnur) til ADD-blöndunar."""
    c = pygame.Color(color)
    out = []
    for lv in range(1, GLOW_LEVELS + 1):
        k = peak * lv / GLOW_LEVELS
        surf = pygame.Surface((2 * radius, 2 * radius))
        surf.fill((0, 0, 0))
        steps = 24
        for i in range(steps):
            f = i / (steps - 1)
            s = k * f ** falloff
            pygame.draw.circle(surf, (int(c.r * s), int(c.g * s), int(c.b * s)),
                               (radius, radius), max(1, int(radius * (1.0 - f))))
        out.append(surf)
    return out


_GO_CACHE = {}


def _cached(key, build):
    v = _GO_CACHE.get(key)
    if v is None:
        v = build()
        _GO_CACHE[key] = v
    return v


class GameOverState(GameState):
    is_overlay = False
    cause_color = UI["text_dim"]       # VictoryState: ljósari (á björtum himni)
    REVEAL = REVEAL_GAME_OVER
    silver_ghost_alpha = SILVER_GHOST_ALPHA

    def __init__(self, game=None):
        super().__init__(game)
        self.summary = {}
        self.buttons = []
        self._mouse = None
        self._ended_sent = False
        self.anim_ms = 0.0
        self._texts = {}
        self._silver_img = (None, None)
        self._title_glow = None

    # ── Líftími ───────────────────────────────────
    def enter(self, summary=None, **kwargs):
        self.summary = dict(summary or {})
        self.anim_ms = 0.0
        G = strings.GAME_OVER
        self.buttons = [
            Button(L["btn_hub"]["rect"], G["btn_hub"], self._to_hub),
            Button(L["btn_menu"]["rect"], G["btn_menu"], self._to_menu),
        ]
        focus_first(self.buttons)
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        if not self._ended_sent and self.game is not None:
            self._ended_sent = True
            self.game.events.emit("run_ended", **self.run_ended_data())

    def run_ended_data(self):
        """Gögn run_ended (result, time_s, silver, biome); biome er hæðin sem náðist (1–3)."""
        s = self.summary
        return {"result": s.get("result", "death"), "time_s": s.get("time_s", 0.0),
                "silver": self.silver_amount(), "biome": s.get("biome_index", 1)}

    def silver_amount(self):
        """Silfrið sem er lagt inn (Game over: int(silver × kept_on_death))."""
        return kept_silver(self.summary.get("silver", 0))

    # ── Textar ────────────────────────────────────
    def title_text(self):
        return strings.GAME_OVER["title"]

    def cause_text(self):
        s = self.summary
        biome = strings.BIOME_NAMES_DATIVE.get(s.get("biome"), "")
        killer = strings.ENEMY_NAMES.get(s.get("killed_by"))
        if killer:
            return strings.GAME_OVER["cause"].format(biome=biome, killer=killer)
        return strings.GAME_OVER["cause_biome"].format(biome=biome)

    def silver_text(self):
        return strings.GAME_OVER["silver"].format(n=self.silver_amount())

    def seed_text(self):
        """„seed 20261221“ (kafli 13: seed sést á lokaskjá)."""
        return strings.GAME_OVER["seed"].format(seed=self.summary.get("seed", ""))

    def stat_rows(self):
        """Fimm línur (heiti, gildi): Tími, Hæð, Kills, Damage, Rúnir."""
        G = strings.GAME_OVER
        s = self.summary
        biome_name = strings.BIOME_NAMES.get(s.get("biome"), "")
        return [
            (G["time"], format_time(s.get("time_s", 0.0))),
            (G["floor"], G["floor_value"].format(n=s.get("biome_index", 1), biome=biome_name)),
            (G["kills"], str(s.get("kills", 0))),
            (G["damage"], str(s.get("damage_dealt", 0))),
            (G["runes"], str(len(s.get("runes", ())))),
        ]

    # ── Framvinda skjásins ────────────────────────
    def reveal_of(self, key, index=0):
        """0–1: hve langt hluturinn `key` (og röð/hnappur `index`) er kominn inn."""
        spec = self.REVEAL[key]
        if len(spec) == 3:
            start, gap, length = spec
            return reveal(self.anim_ms, start + index * gap, length)
        return reveal(self.anim_ms, *spec)

    def rows_shown(self):
        """Fjöldi raða yfirlitsins sem eru (byrjaðar að) koma inn."""
        return sum(1 for i in range(layout.GAME_OVER_STATS_ROWS) if self.reveal_of("rows", i) > 0)

    def shown_silver(self):
        """Silfrið sem talningin sýnir: 0 → silver_amount(), aldrei hærra."""
        final = self.silver_amount()
        k = self.reveal_of("silver")
        return max(0, min(final, int(final * k + 1e-9)))

    def flame(self):
        """Styrkur logans í lampanum (0 = slokknaður); VictoryState hefur engan lampa."""
        return flame_strength(self.anim_ms)

    # ── Aðgerðir ──────────────────────────────────
    def _to_hub(self):
        self.game.open_hub()

    def _to_menu(self):
        from .main_menu import MainMenuState
        self.game.fade()
        self.game.stack.switch(MainMenuState(self.game))

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        # A/D færa fókus milli hnappanna tveggja (W/S gera það í button_list_input).
        i = focused_index(self.buttons)
        if inp.pressed("move_left") and i > 0:
            set_focus(self.buttons, i - 1)
        if inp.pressed("move_right") and 0 <= i < len(self.buttons) - 1:
            set_focus(self.buttons, i + 1)
        if focused_index(self.buttons) != i:
            play_ui(self.game, UI_MOVE)
        self._mouse = button_list_input(self.buttons, inp, self._mouse, game=self.game)

    def update(self, dt):
        self.anim_ms += dt * 1000.0
        if self.game is not None:
            self.game.events.flush()

    # ── Textamyndir (cache) ───────────────────────
    def outline_px(self, size):
        """Breidd dökkrar útlínu texta (0 = engin); VictoryState: útlína á himninum."""
        return 0

    def text_image(self, text, size, color):
        key = (text, size, tuple(pygame.Color(color)))
        img = self._texts.get(key)
        if img is None:
            img = self._render_text(text, size, color)
            self._texts[key] = img
        return img

    def _render_text(self, text, size, color):
        font = self.game.assets.font(size)
        sharp = font.render(text, True, pygame.Color(color))
        px = self.outline_px(size)
        if px <= 0:
            img = pygame.Surface(sharp.get_size(), pygame.SRCALPHA)
            img.fill((0, 0, 0, 0))
            img.blit(sharp, (0, 0))
            return img
        dark = font.render(text, True, pygame.Color(COLORS["bg"]))
        w, h = sharp.get_size()
        img = pygame.Surface((w + 2 * px, h + 2 * px), pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx or dy:
                    img.blit(dark, (px + dx * px, px + dy * px))
        img.blit(sharp, (px, px))
        return img

    def blit_text(self, surf, img, pos, align="center", alpha=255, dx=0, dy=0):
        rect = img.get_rect()
        x, y = pos
        if align == "right":
            rect.midright = (x, y)
        elif align == "left":
            rect.midleft = (x, y)
        else:
            rect.center = (x, y)
        img.set_alpha(max(0, min(255, int(alpha))))
        surf.blit(img, (rect.x + dx, rect.y + dy))

    def heading(self, surf, text, spec, color, alpha=255, dy=0):
        if not text or alpha <= 0:
            return
        img = self.text_image(text, spec["size"], color)
        self.blit_text(surf, img, spec["pos"], spec.get("align", "center"), alpha, 0, dy)

    # ── Teikning ──────────────────────────────────
    def draw_background(self, surf):
        surf.fill(pygame.Color(COLORS["bg"]))
        self._draw_eyes(surf)
        self._draw_smoke(surf)
        self._draw_lamp(surf)

    def draw_heading(self, surf, text, spec, color):
        """Titill og orsök (beint á bakgrunninn); VictoryState bætir við útlínu."""
        draw_text_spec(surf, self.game.assets, text, spec, color)

    def draw_title(self, surf):
        k = self.reveal_of("title")
        if k <= 0:
            return
        spec = L["title"]
        if self._title_glow is None:
            glow, _ = glow_text(self.game.assets, self.title_text(), spec["size"], UI["text"],
                                TITLE_GLOW_COLOR, TITLE_GLOW_SPREAD, 1)
            self._title_glow = glow
        glow = self._title_glow
        lo, hi = TITLE_GLOW_ALPHA
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * self.anim_ms / 1000.0 / TITLE_GLOW_PULSE_S)
        glow.set_alpha(int(k * (lo + (hi - lo) * pulse)))
        surf.blit(glow, glow.get_rect(center=spec["pos"]))
        self.heading(surf, self.title_text(), spec, UI["text"], 255 * k,
                     dy=int(round((1.0 - k) * 10 / UI_PX)) * UI_PX)

    def draw_cause(self, surf):
        k = self.reveal_of("cause")
        self.heading(surf, self.cause_text(), L["cause"], self.cause_color, 255 * k)

    def draw_stats(self, surf):
        k = self.reveal_of("panel")
        if k <= 0:
            return
        spec = L["stats"]
        rect = pygame.Rect(spec["rect"])
        # Spjaldið opnast lóðrétt út frá miðju.
        h = max(UI_PX, int(rect.h * k) // UI_PX * UI_PX)
        clip = pygame.Rect(rect.x - 16, rect.centery - h // 2, rect.w + 32, h)
        old = surf.get_clip()
        surf.set_clip(clip.clip(old))
        draw_panel(surf, rect)
        surf.set_clip(old)
        rows = self.stat_rows()
        row_h = rect.h / layout.GAME_OVER_STATS_ROWS
        pad = layout.GAME_OVER_STATS_PAD
        size = spec["size"]
        for n, (label, value) in enumerate(rows):
            r = self.reveal_of("rows", n)
            if r <= 0:
                continue
            y = int(rect.y + row_h * (n + 0.5))
            dx = -int(round(ROW_SLIDE_PX * (1.0 - r) / UI_PX)) * UI_PX
            a = 255 * r
            self.blit_text(surf, self.text_image(label, size, UI["text_dim"]),
                           (rect.x + pad, y), "left", a, dx)
            self.blit_text(surf, self.text_image(value, size, UI["text"]),
                           (rect.right - pad, y), "right", a, dx)

    def draw_silver(self, surf):
        text = self.silver_text()
        if not text:
            return
        final = self.silver_amount()
        shown = self.shown_silver()
        k = self.reveal_of("silver")
        alpha = 255 if k > 0 else self.silver_ghost_alpha
        if alpha <= 0:
            return
        if shown != final:
            text = text.replace(str(final), str(shown), 1)
        key, img = self._silver_img
        if key != text:
            img = self._render_text(text, L["silver"]["size"], COLORS["focus"])
            self._silver_img = (text, img)
        self.blit_text(surf, img, L["silver"]["pos"], L["silver"].get("align", "center"), alpha)

    def draw_seed(self, surf):
        self.heading(surf, self.seed_text(), L["seed"], UI["text_dim"])

    def draw_buttons(self, surf):
        assets = self.game.assets
        for i, b in enumerate(self.buttons):
            k = self.reveal_of("buttons", i)
            if k <= 0:
                continue
            dy = int(round(BUTTON_SLIDE_PX * (1.0 - k) / UI_PX)) * UI_PX
            b.draw(surf, assets, offset=(0, dy))

    def draw(self, surf, alpha):
        self.draw_background(surf)
        self.draw_title(surf)
        self.draw_cause(surf)
        self.draw_stats(surf)
        self.draw_silver(surf)
        self.draw_seed(surf)
        # L["ach"]: ný achievements koma í M9.
        self.draw_buttons(surf)

    # ── Lampinn, reykurinn og augun ───────────────
    def _lamp_origin(self):
        cols = len(LAMP_GRID[0])
        return LAMP_CENTER_X - cols * LAMP_BLOCK // 2, LAMP_TOP

    def _draw_lamp(self, surf):
        st = self.flame()
        fl = flame_flicker(self.anim_ms) if st > 0 else 0.0
        power = max(0.0, min(1.2, st * fl))
        ox, oy = self._lamp_origin()
        b = LAMP_BLOCK
        # Ljómi kringum lampann (ADD).
        lv = int(round(min(1.0, power) * GLOW_LEVELS))
        if lv > 0:
            glows = _cached(("lamp_glow",), lambda: _glow_levels(
                LAMP_GLOW_RADIUS, LAMP_GLOW_COLOR, 1.9, 0.55))
            g = glows[lv - 1]
            cy = oy + 9 * b
            surf.blit(g, g.get_rect(center=(LAMP_CENTER_X, cy)),
                      special_flags=pygame.BLEND_RGB_ADD)
        # Ramminn: hlýr meðan loginn lifir, kaldur á eftir.
        warm = min(1.0, st * 1.6)
        frame = pygame.Color(LAMP_FRAME_COLD).lerp(pygame.Color(LAMP_FRAME), warm)
        frame_d = pygame.Color(LAMP_FRAME_COLD_DARK).lerp(pygame.Color(LAMP_FRAME_DARK), warm)
        glass = pygame.Color(LAMP_GLASS_COLD).lerp(pygame.Color(LAMP_GLASS_LIT),
                                                   0.35 * min(1.0, power))
        for r, row in enumerate(LAMP_GRID):
            for c, ch in enumerate(row):
                if ch == ".":
                    continue
                color = frame if ch == "n" else frame_d if ch == "N" else glass
                surf.fill(color, (ox + c * b, oy + r * b, b, b))
        # Kveikur og logi.
        wick_x = ox + 5 * b
        wick_y = oy + 11 * b
        surf.fill(pygame.Color(PALETTE["k"]), (wick_x, wick_y, b, b))
        if power <= 0.02:
            return
        h = max(1, int(round(FLAME_MAX_H * power)))
        outer, inner, core = (pygame.Color(c) for c in FLAME_COLORS)
        for i in range(h):
            y = wick_y - (i + 1) * b
            f = i / max(1, h - 1)
            half = 1 if f < 0.65 else 0
            if h <= 2:
                half = 0
            surf.fill(outer, (wick_x - half * b, y, (2 * half + 1) * b, b))
            if i < h - 1 and h >= 3:
                surf.fill(inner if i > 0 else core, (wick_x, y, b, b))
        if h >= 2:
            surf.fill(core, (wick_x, wick_y - b, b, b))

    def _draw_smoke(self, surf):
        t = self.anim_ms - SMOKE_FROM_MS
        if t <= 0:
            return
        fade_all = max(0.0, 1.0 - t / SMOKE_FADE_MS)
        if fade_all <= 0:
            return
        ox, oy = self._lamp_origin()
        x0 = LAMP_CENTER_X + LAMP_BLOCK // 2
        y0 = oy + 8 * LAMP_BLOCK
        bg = pygame.Color(COLORS["bg"])
        smoke = pygame.Color(SMOKE_COLOR)
        for i in range(SMOKE_PUFFS):
            born = i * SMOKE_PERIOD_MS / SMOKE_PUFFS
            age = t - born
            if age < 0:
                continue
            age %= SMOKE_PERIOD_MS
            k = age / SMOKE_PERIOD_MS
            y = y0 - SMOKE_RISE * k
            x = x0 + SMOKE_SWAY * math.sin(k * 5.0 + i * 0.9) * k
            r = SMOKE_R[0] + (SMOKE_R[1] - SMOKE_R[0]) * k
            dens = (1.0 - k) * min(1.0, age / 300.0) * 0.55 * fade_all
            if dens <= 0.02:
                continue
            color = bg.lerp(smoke, dens)
            px = int(x) // UI_PX * UI_PX
            py = int(y) // UI_PX * UI_PX
            pygame.draw.circle(surf, color, (px, py), int(r))

    def _draw_eyes(self, surf):
        w, h = EYE_SIZE
        for i, (x, y, color) in enumerate(EYES):
            k = eye_open(self.anim_ms, i)
            if k <= 0:
                continue
            eh = max(UI_PX, int(round(h * k / UI_PX)) * UI_PX)
            c = pygame.Color(color)
            glows = _cached(("eye_glow",), lambda: _glow_levels(18, (255, 255, 255), 2.2, 0.35))
            lv = max(0, int(k * GLOW_LEVELS) - 1)
            tint = _cached(("eye_glow_tint", tuple(c), lv),
                           lambda: self._tinted(glows[lv], c))
            for ex in (x - EYE_GAP // 2 - w, x + EYE_GAP // 2):
                surf.blit(tint, tint.get_rect(center=(ex + w // 2, y)),
                          special_flags=pygame.BLEND_RGB_ADD)
                surf.fill(c, (ex, y - eh // 2, w, eh))

    @staticmethod
    def _tinted(glow, color):
        img = glow.copy()
        img.fill((color.r, color.g, color.b), special_flags=pygame.BLEND_RGB_MULT)
        return img
