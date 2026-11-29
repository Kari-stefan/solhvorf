"""MerchantState: búð Huldukonunnar (kafli 14, „Aðrir skjáir“; kafli 21).

Overlay sem frystir RunState; listarammi eins og hjá Ömmu. Þrjár línur:
Lýsisflaska, Hjarta og Rún (MERCHANT í config.py). Rúnin sem er til sölu er
`run.merchant_rune` (RunState dregur hana einu sinni á hæð); `run.merchant_sold`
segir hvort hún er seld.

Útlit (áfangi 2 · P15): Huldukonan sjálf stendur vinstra megin við listann
(stærra grid `s_huldukona`, ×6), bláklædd með daufan bláan ljóma; hún andar og
augun fylgja línunni í fókus. Tákn varanna eru stærri og glóa (lýsisflaska gul,
hjarta rautt, rún í lit rarity); verð hefur silfurpening; lína sem ekki er efni á
er grá með yfirstrikuðu verði; kaup láta línuna blikka. Álfaljós svífa yfir
listanum og titillinn glóir. Kyrrstæð lög eru í cache; hreyfing úr uppsöfnuðum dt.

v3 · V19: hægri smellur eða „Loka“ (`CloseButton`, layout.LIST_CLOSE) lokar eins og Esc.
`SmokeBot` smellir á hnappa 1 og 3 hvar sem músin er, svo þetta breytir atburðarás
`--smoke` (G2.23; endurtakanleg).

v3 · V24: `cost(kind)` = int(MERCHANT[kind]["cost"] × run.stat("merchant_price_mult", 1,0)
+ 0,5) (kvöðin Tollur ×2; Skammdegi 9 í V26 notar sama lykil). V26 (sett inn af V24):
hjartað læknar `int(run.stat("heart_heal", MERCHANT["heart"]["hp"]))` og lýsingin sýnir sama
gildi (`heart_heal()`).
"""

import math

import pygame

from .. import strings
from ..config import COLORS, MERCHANT, PALETTE, RARITY_COLORS, RUNES, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..sprites import EXTRA_SPRITES
from ..ui import layout
from ..ui.glyphs import glow_pad, glyph_glow, glyph_image
from ..ui.widgets import (UI_BACK, UI_MOVE, UI_SELECT, CloseButton, close_requested,
                          draw_panel, glow_text, play_ui)
from .base import GameState
from .rune_choice import wrap_text

L = layout.MERCHANT
KINDS = ("flask", "heart", "rune")
ICON_SPRITES = {"flask": "dropi", "heart": "hjarta"}
GRAY_ICON_ALPHA = 170       # hula í lit spjaldsins yfir tákni línu sem er grá
MS_PER_S = 1000.0

# ── P15: Huldukonan ───────────────────────────────
HULDA_SPRITE = "s_huldukona"
HULDA_SCALE = 6
HULDA_CENTER_X = 124        # miðja myndarinnar (x) …
HULDA_BOTTOM = 548          # … og neðri brún (y): vinstra megin við listann (x < 240)
HULDA_SPLIT_ROW = 13        # efri hluti (höfuð, herðar) andar; neðri stendur kyrr
BREATH_S = 3.4
BREATH_PX = 2               # efri hlutinn lyftist mest svona mikið
EYE_CELLS = ((9, 6), (13, 6))   # efra vinstra horn augnhvítu (2 × 2 reitir) í gridinu
PUPIL_COLOR = PALETTE["B"]
PUPIL_DY = (0, HULDA_SCALE // 2, HULDA_SCALE)   # augun fylgja línu 0, 1, 2
EYE_LOOK_MS = 140
HULDA_GLOW_COLOR = PALETTE["b"]
HULDA_GLOW_RADIUS = 150
HULDA_GLOW_ALPHA = 100
HULDA_GLOW_MIN = 0.65
ORB_CELL = (11.5, 20.5)     # álfaljósið í höndum hennar (miðja, í reitum)
ORB_COLOR = PALETTE["c"]
ORB_RADIUS = 26
ORB_ALPHA = 150
MIST_COLOR = PALETTE["c"]
MIST_SIZE = (260, 56)       # þoka við fætur hennar (sporbaugur)
MIST_ALPHA = 70
MIST_DRIFT_PX = 10
MIST_DRIFT_S = 7.0

# ── P15: raðir ────────────────────────────────────
ICON_SCALE = 6
ICON_GLOW = {"flask": PALETTE["y"], "heart": COLORS["heart"]}
ICON_GLOW_RADIUS = 46
ICON_GLOW_ALPHA = 150
ICON_PULSE_S = 2.6
ICON_PULSE = 0.25
RUNE_ICON_W = 5             # þykkt rúnatáknsins í línu
RUNE_ICON_UNIT = 14
RUNE_ICON_SPREAD = 8
COIN_SPRITE = "silfur"
COIN_SCALE = 3
COIN_GAP = 8                # bil frá pening að verði
STRIKE_PX = 2
BUY_FLASH_MS = 320
BUY_FLASH_ALPHA = 150
BUY_FLASH_COLOR = PALETTE["Y"]

# ── P15: álfaljós og titill ───────────────────────
WISPS = 11
WISP_AREA = (40, 128, 1240, 600)    # x0, y0, x1, y1 sem ljósin svífa um
WISP_PERIOD_S = (9.0, 16.0)
WISP_COLOR = PALETTE["c"]
WISP_RADIUS = 7
WISP_ALPHA = 150
TITLE_GLOW_COLOR = PALETTE["b"]
TITLE_GLOW_SPREAD = 14
TITLE_GLOW_MIN = 0.5
TITLE_GLOW_PULSE_S = 4.4

# ── Grid Huldukonunnar (×6) er í sprites.py (EXTRA_SPRITES, kafli P15) ──


def row_rect(i):
    """Lína i (0..2): (252, 162 + i × 138), 776 × 120."""
    x, y, w, _ = L["list"]["rect"]
    pad = L["row_pad"]
    return pygame.Rect(x + pad, y + pad + i * L["row_pitch"], w - 2 * pad, L["row_h"])


def _hash01(*values):
    h = 2166136261
    for v in values:
        h = ((h ^ (int(v) & 0xFFFFFFFF)) * 16777619) & 0xFFFFFFFF
    return (h % 100003) / 100003.0


def radial(color, radius, alpha, steps=16, falloff=1.6):
    """Mjúkur hringlaga bjarmi (gegnsær í sama lit utan við)."""
    c = pygame.Color(color)
    img = pygame.Surface((2 * radius, 2 * radius), pygame.SRCALPHA)
    img.fill((c.r, c.g, c.b, 0))
    for k in range(steps):
        t = 1.0 - k / steps
        a = int(alpha * (1.0 - t) ** falloff) + 1
        pygame.draw.circle(img, (c.r, c.g, c.b, min(255, a)), (radius, radius),
                           max(1, int(radius * t)))
    return img


def hulda_rect():
    """Rammi Huldukonunnar á skjánum (án ljóma); hægri brún < vinstri brún listans."""
    grid = EXTRA_SPRITES[HULDA_SPRITE]["grid"]
    w, h = len(grid[0]) * HULDA_SCALE, len(grid) * HULDA_SCALE
    return pygame.Rect(HULDA_CENTER_X - w // 2, HULDA_BOTTOM - h, w, h)


class MerchantState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.run = None
        self.focus = 0
        self.age_ms = 0.0
        self._mouse = None
        self._dim = None
        self._icons = {}
        self._gray = None
        self._rows = {}
        self._texts = {}
        self._flash = [0.0] * len(KINDS)
        self._eye_y = 0.0
        self._static = None
        self.close_button = CloseButton()            # ── V19 ──

    # ── Líftími ───────────────────────────────────
    def enter(self, run=None, **kwargs):
        self.run = run
        self.focus = 0
        self.age_ms = 0.0
        self._flash = [0.0] * len(KINDS)
        self._eye_y = float(PUPIL_DY[0])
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
        """── V24 ── Verðið með `merchant_price_mult` (kvöðin Tollur, V24; Skammdegi 9,
        V26: sami lykill), námundað int(x + 0,5)."""
        return int(MERCHANT[kind]["cost"] * self._stat("merchant_price_mult", 1.0) + 0.5)

    def heart_heal(self):
        """── V26 (sett inn af V24) ── Hve mikið hjartað læknar (`heart_heal`)."""
        return int(self._stat("heart_heal", MERCHANT["heart"]["hp"]))

    def _stat(self, name, base):
        stat = getattr(self.run, "stat", None) if self.run is not None else None
        return stat(name, base) if stat is not None else base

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
            player.heal(self.heart_heal())          # ── V26 (sett inn af V24) ──
            item = kind
        else:
            item = self.rune_id
            run.merchant_sold = True
            run.take_rune(item)
        self._flash[index] = float(BUY_FLASH_MS)
        bus = self.game.events if self.game is not None else None
        if bus is not None:
            bus.emit("silver_changed", silver=run.ctx.silver)
            bus.emit("purchase", kind=kind, id=item, cost=cost)
        return True

    def close(self):
        self.game.stack.pop()

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        self.close_button.hover(inp.mouse_pos)
        if inp.pressed("pause") or close_requested(inp, self.close_button):     # ── V19 ──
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
        """Enter eða smellur: kaup (buy). V22: kaupin spila buy (purchase); mistekin kaup
        senda purchase_failed (ui_deny); ekkert ui_select, svo eitt hljóð per smell."""
        if self.buy(index):
            return True
        bus = self.game.events if self.game is not None else None
        if bus is not None and 0 <= index < len(KINDS):
            kind = KINDS[index]
            bus.emit("purchase_failed", kind=kind,
                     id=self.rune_id if kind == "rune" else kind)
        return False

    def update(self, dt):
        ms = dt * MS_PER_S
        self.age_ms += ms
        self._flash = [max(0.0, f - ms) for f in self._flash]
        target = float(PUPIL_DY[max(0, min(len(PUPIL_DY) - 1, self.focus))])
        step = HULDA_SCALE * ms / EYE_LOOK_MS
        if self._eye_y < target:
            self._eye_y = min(target, self._eye_y + step)
        elif self._eye_y > target:
            self._eye_y = max(target, self._eye_y - step)
        if self.game is not None:
            self.game.events.flush()

    # ── Cache ─────────────────────────────────────
    def _icon(self, name, scale=None):
        scale = scale or ICON_SCALE
        key = (name, scale)
        img = self._icons.get(key)
        if img is None:
            base = self.game.assets.sprite(name)
            img = pygame.transform.scale(base, (base.get_width() * scale,
                                                base.get_height() * scale))
            self._icons[key] = img
        return img

    def _text(self, text, size, color):
        key = (text, size, tuple(pygame.Color(color)))
        img = self._texts.get(key)
        if img is None:
            if len(self._texts) > 64:
                self._texts.clear()
            img = self.game.assets.font(size).render(text, True, pygame.Color(color))
            self._texts[key] = img
        return img

    def _shared(self, key, build):
        img = self._icons.get(key)
        if img is None:
            img = build()
            self._icons[key] = img
        return img

    def _build_static(self):
        """Dimma og ábending (ein mynd), titill með bjarma og Huldukonan í tveimur hlutum."""
        assets = self.game.assets
        M = strings.MERCHANT
        static = pygame.Surface(WINDOW, pygame.SRCALPHA)
        static.fill((0, 0, 0, layout.DIM_ALPHA))
        h = L["hint"]
        img = assets.font(h["size"]).render(M["hint"], True, pygame.Color(UI["text_dim"]))
        static.blit(img, img.get_rect(center=h["pos"]))
        t = L["title"]
        glow, text = glow_text(assets, M["title"], t["size"], UI["text"], TITLE_GLOW_COLOR,
                               spread=TITLE_GLOW_SPREAD, strength=2)
        base = assets.sprite(HULDA_SPRITE, outline=True)
        big = pygame.transform.scale(base, (base.get_width() * HULDA_SCALE,
                                            base.get_height() * HULDA_SCALE))
        split = (1 + HULDA_SPLIT_ROW) * HULDA_SCALE     # +1: útlínan
        top = big.subsurface((0, 0, big.get_width(), split)).copy()
        bottom = big.subsurface((0, split, big.get_width(), big.get_height() - split)).copy()
        self._static = {
            "layer": static, "title": (glow, text, text.get_rect(center=t["pos"])),
            "hulda": (top, bottom), "glow": radial(HULDA_GLOW_COLOR, HULDA_GLOW_RADIUS,
                                                    HULDA_GLOW_ALPHA),
            "orb": radial(ORB_COLOR, ORB_RADIUS, ORB_ALPHA, falloff=1.2),
            "wisp": radial(WISP_COLOR, WISP_RADIUS, WISP_ALPHA, steps=7, falloff=1.0),
            "flash": pygame.Surface(row_rect(0).size),
            "mist": pygame.transform.smoothscale(radial(MIST_COLOR, 64, MIST_ALPHA, falloff=1.0),
                                                 MIST_SIZE),
        }
        self._static["flash"].fill(pygame.Color(BUY_FLASH_COLOR))

    def _pulse(self, period_s, phase=0.0):
        return math.sin(2 * math.pi * (self.age_ms / MS_PER_S / period_s + phase))

    # ── Teikning ──────────────────────────────────
    def draw(self, surf, alpha):
        if self._static is None:
            self._build_static()
        st = self._static
        surf.blit(st["layer"], (0, 0))
        glow, text, tr = st["title"]
        k = TITLE_GLOW_MIN + (1.0 - TITLE_GLOW_MIN) * (0.5 + 0.5 * self._pulse(TITLE_GLOW_PULSE_S))
        glow.set_alpha(int(255 * k))
        surf.blit(glow, tr)
        surf.blit(text, tr)
        s = L["silver"]
        img = self._text(strings.MERCHANT["silver"].format(n=self.silver), s["size"],
                         UI["text"])
        surf.blit(img, img.get_rect(center=s["pos"]))
        self.close_button.draw(surf, self.game.assets)  # ── V19 ──
        self._draw_hulda(surf)
        draw_panel(surf, L["list"]["rect"])
        for i, kind in enumerate(KINDS):
            self._draw_row(surf, i, kind)
        self._draw_wisps(surf)

    def _draw_hulda(self, surf):
        st = self._static
        rect = hulda_rect().move(-HULDA_SCALE, -HULDA_SCALE)   # myndin er með 1 reits útlínu
        breath = 0.5 + 0.5 * self._pulse(BREATH_S)
        glow = st["glow"]
        glow.set_alpha(int(255 * (HULDA_GLOW_MIN + (1.0 - HULDA_GLOW_MIN) * breath)))
        surf.blit(glow, glow.get_rect(center=(HULDA_CENTER_X, rect.centery)))
        top, bottom = st["hulda"]
        lift = int(round(BREATH_PX * breath))
        surf.blit(bottom, (rect.x, rect.y + top.get_height()))
        surf.blit(top, (rect.x, rect.y - lift))
        # Augun: sjáaldur í hægri hluta augnhvítunnar, fylgir línunni í fókus.
        pupil = pygame.Color(PUPIL_COLOR)
        for cx, cy in EYE_CELLS:
            x = rect.x + (cx + 2) * HULDA_SCALE         # +1 útlína, +1 hægri reitur
            y = rect.y + (cy + 1) * HULDA_SCALE - lift + int(round(self._eye_y))
            y = min(y, rect.y + (cy + 2) * HULDA_SCALE - lift)
            surf.fill(pupil, (x, y, HULDA_SCALE, HULDA_SCALE))
        mist = st["mist"]
        mx = HULDA_CENTER_X + int(round(MIST_DRIFT_PX * self._pulse(MIST_DRIFT_S)))
        surf.blit(mist, mist.get_rect(center=(mx, HULDA_BOTTOM - HULDA_SCALE)))
        orb = st["orb"]
        orb.set_alpha(int(255 * (0.6 + 0.4 * breath)))
        ox = rect.x + int((ORB_CELL[0] + 1) * HULDA_SCALE)
        oy = rect.y + int((ORB_CELL[1] + 1) * HULDA_SCALE)
        surf.blit(orb, orb.get_rect(center=(ox, oy)))

    def _draw_wisps(self, surf):
        wisp = self._static["wisp"]
        x0, y0, x1, y1 = WISP_AREA
        t = self.age_ms / MS_PER_S
        for n in range(WISPS):
            period = WISP_PERIOD_S[0] + (WISP_PERIOD_S[1] - WISP_PERIOD_S[0]) * _hash01(n, 1)
            u = (t / period + _hash01(n, 2)) % 1.0
            x = x0 + (x1 - x0) * _hash01(n, 3) + 30 * math.sin(2 * math.pi * (u * 2 + _hash01(n, 4)))
            y = y1 - (y1 - y0) * u
            a = math.sin(math.pi * u) * (0.55 + 0.45 * math.sin(2 * math.pi * (t * 0.7 + n)))
            if a <= 0.05:
                continue
            wisp.set_alpha(int(255 * a))
            surf.blit(wisp, (int(x) - WISP_RADIUS, int(y) - WISP_RADIUS))

    def _icon_glow(self, kind, color):
        return self._shared(("glow", kind, tuple(pygame.Color(color))),
                            lambda: radial(color, ICON_GLOW_RADIUS, ICON_GLOW_ALPHA))

    def _row_content(self, i, kind, ok, focused):
        """Texti, tákn og verð línu (gegnsæ mynd í stærð línunnar), í cache eftir stöðu."""
        rune_id = self.rune_id
        sold = self.rune_sold
        # ── V24 ── verðið og lækning hjartans fylgja lyklinum (Tollur, Skammdegi)
        key = (i, kind, ok, focused, rune_id, sold, self.cost(kind),
               self.heart_heal() if kind == "heart" else None)
        img = self._rows.get(key)
        if img is not None:
            return img
        if len(self._rows) > 24:
            self._rows.clear()
        assets = self.game.assets
        M = strings.MERCHANT
        rect = row_rect(i)
        img = pygame.Surface(rect.size, pygame.SRCALPHA)
        img.fill((0, 0, 0, 0))
        local = pygame.Rect(0, 0, rect.w, rect.h)
        text_color = UI["text"] if ok else UI["text_dim"]
        ic = L["icon"]
        iw, ih = ic["size"]
        box = pygame.Rect(local.x + ic["dx"], local.centery - ih // 2, iw, ih)
        if kind == "rune":
            name = M["rune"]
            desc = ""
            if rune_id is not None:
                info = strings.RUNES[rune_id]
                name = M["rune_name"].format(name=info["name"])
                desc = info["effect"]
                color = RARITY_COLORS[RUNES[rune_id]["rarity"]]
                g = glyph_image(rune_id, box.size, color, RUNE_ICON_W, RUNE_ICON_UNIT, 0.5, 2)
                img.blit(g, box)
        else:
            icon = self._icon(ICON_SPRITES[kind])
            img.blit(icon, icon.get_rect(center=box.center))
            name = M[kind]
            if kind == "flask":
                desc = M["flask_desc"].format(n=MERCHANT["flask"]["oil"])
            else:
                desc = M["heart_desc"].format(n=self.heart_heal())     # ── V26 ──
        if not ok:
            fill = pygame.Color(UI["panel_hi"] if focused else UI["panel"])
            gray = pygame.Surface(box.size, pygame.SRCALPHA)
            gray.fill((fill.r, fill.g, fill.b, GRAY_ICON_ALPHA))
            img.blit(gray, box)

        n = L["name"]
        t = assets.font(n["size"]).render(name, True, pygame.Color(text_color))
        img.blit(t, t.get_rect(midleft=(n["dx"], n["dy"])))
        d = L["desc"]
        font = assets.font(d["size"])
        for k, line in enumerate(wrap_text(font, desc, d["wrap"])):
            t = font.render(line, True, pygame.Color(UI["text_dim"]))
            img.blit(t, t.get_rect(midleft=(d["dx"], d["dy"] + k * d["line_h"])))

        p = L["price"]
        pfont = assets.font(p["size"])
        if kind == "rune" and (sold or rune_id is None):
            t = pfont.render(M["sold"], True, pygame.Color(UI["text_dim"]))
            img.blit(t, t.get_rect(midright=(local.right - p["dx"], local.centery)))
            return self._rows.setdefault(key, img)
        color = COLORS["focus"] if ok else UI["text_dim"]
        t = pfont.render(str(self.cost(kind)), True, pygame.Color(color))
        tr = t.get_rect(midright=(local.right - p["dx"], local.centery))
        img.blit(t, tr)
        coin = self._icon(COIN_SPRITE, COIN_SCALE)
        if not ok:
            coin = coin.copy()
            coin.fill((150, 150, 160, 255), special_flags=pygame.BLEND_RGBA_MULT)
        cr = coin.get_rect()
        # Peningurinn í gridinu er í reitum 5–10: hægri brún efnisins ~ 11 / 16 af breiddinni.
        cr.centery = local.centery
        cr.right = tr.left - COIN_GAP + (cr.w * 5) // 16
        img.blit(coin, cr)
        if not ok:
            y = tr.centery
            img.fill(pygame.Color(UI["text_dim"]),
                     (tr.x - 2, y - STRIKE_PX // 2, tr.w + 4, STRIKE_PX))
        self._rows[key] = img
        return img

    def _draw_row(self, surf, i, kind):
        rect = row_rect(i)
        focused = i == self.focus
        draw_panel(surf, rect, focused=focused)
        ok = self.can_buy(kind)
        ic = L["icon"]
        iw, ih = ic["size"]
        box = pygame.Rect(rect.x + ic["dx"], rect.centery - ih // 2, iw, ih)
        if ok:
            k = 1.0 + ICON_PULSE * self._pulse(ICON_PULSE_S, i * 0.27)
            if kind == "rune":
                rid = self.rune_id
                color = RARITY_COLORS[RUNES[rid]["rarity"]]
                glow = glyph_glow(rid, box.size, color, RUNE_ICON_W, RUNE_ICON_UNIT,
                                  RUNE_ICON_SPREAD, 2)
                glow.set_alpha(max(0, min(255, int(200 * k))))
                pad = glow_pad(RUNE_ICON_SPREAD)
                surf.blit(glow, (box.x - pad, box.y - pad))
            else:
                glow = self._icon_glow(kind, ICON_GLOW[kind])
                glow.set_alpha(max(0, min(255, int(255 * k * (1.0 if focused else 0.7)))))
                surf.blit(glow, glow.get_rect(center=box.center))
        surf.blit(self._row_content(i, kind, ok, focused), rect)
        f = self._flash[i]
        if f > 0:
            flash = self._static["flash"]
            flash.set_alpha(int(BUY_FLASH_ALPHA * f / BUY_FLASH_MS))
            surf.blit(flash, rect, special_flags=0)
