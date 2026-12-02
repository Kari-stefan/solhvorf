"""EventState: valspjald atburðar úr þjóðtrú (áfangi 2 · P16).

Overlay sem frystir RunState (eins og rúnaval og búð). `enter(run=, addon=, event_id=)`.
Spjaldið: titill með bjarma í lit atburðarins, mynd atburðarins (sömu grid og í
heiminum, stækkuð og á hreyfingu) vinstra megin, 2–3 línur af stemningstexta og 2–3
kostir hægra megin. W/S og mús færa fókus, Enter / smellur / 1–3 velja, Esc fer án
vals. Kostur sem leikmaður hefur ekki efni á er grár og ekki hægt að velja.

Eftir val (`EventsAddon.choose`, áhrifin gerast strax og aðeins einu sinni): ein
niðurstöðulína; Enter, Esc eða smellur lokar. Haugaeldur sýnir fyrst graftarstiku
(dig_ms) áður en niðurstaðan birtist. Spjaldið þolir `pop` hvenær sem er: ekkert
bíður þess að það lokist.

Kyrrstæð lög (dimma, spjald, titill, texti) eru teiknuð einu sinni í cache.

v3 · V39: `enter(..., outcome=…)` opnar spjaldið beint á niðurstöðu (lestin í Huldufólki
lýkur); texti kosts með `{n}` fær kostnaðinn (`ev.option_label`); mynd V39-hluta eftir val
fylgir `prop.look_state()`.
"""

import math

import pygame

from ..config import COLORS, PALETTE, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.widgets import (PX, UI_BACK, UI_MOVE, UI_SELECT, anchored_rect, blit_panel,
                          draw_panel, glow_text, mix, play_ui)
from ..world import events as ev
from .base import GameState
from .rune_choice import wrap_text
from ..core.pgcompat import fill_clipped  # V50: rect klipptur (X27)

PICK_ACTIONS = ("pick_1", "pick_2", "pick_3")
MS_PER_S = 1000.0

# ── Útlit ─────────────────────────────────────────
PANEL = pygame.Rect(200, 140, 880, 432)
TITLE_POS = (640, 104)
TITLE_SIZE = 44
TITLE_GLOW_SPREAD = 14
ORNAMENT_Y = 132
ORNAMENT_HALF_W = 170
ART = pygame.Rect(PANEL.x + 22, PANEL.y + 22, 300, PANEL.h - 44)
ART_MAX_W = 252                     # myndin stækkuð mest í þessa breidd …
ART_MAX_H = 300                     # … og hæð (heil skölun)
ART_LIFT = -6                       # myndin örlítið ofan við miðju reitsins
EYE_DIM = (150, 150, 150)           # augnapixlar glóa (ADD) með þessum styrk á spjaldinu
TEXT_X = ART.right + 26
TEXT_W = PANEL.right - 28 - TEXT_X
LORE_Y = PANEL.y + 34
LORE_SIZE = 22                      # v3 · V13: STORT ×2 (pixel-letur)
LORE_LINE_H = 28                    # V13: slétt (2 px net); ≥ hæð letursins + 2
LORE_GAP = 10                       # bil milli efnisgreina
DIVIDER_Y = PANEL.y + 214
OPT_Y = PANEL.y + 232
OPT_H = 52
OPT_PITCH = 62
OPT_LABEL_SIZE = 26
OPT_COST_SIZE = 22
OPT_BADGE = 30                      # númerareitur vinstra megin
OPT_PAD = 14
RESULT_RECT = pygame.Rect(TEXT_X, OPT_Y, TEXT_W, OPT_PITCH * 2 + OPT_H)
RESULT_SIZE = 26
RESULT_LINE_H = 32
HINT_POS = (640, 606)
HINT_SIZE = 22
BAR_H = 10
COIN_SCALE = 2
STRIKE_PX = 2

GLOW_COLORS = {"alfasteinn": PALETTE["c"], "haugaeldur": PALETTE["b"],
               "krummi": PALETTE["p"], "dvergasteinn": PALETTE["o"],
               "draugaljos": "#B8FFE0", "fylgja": "#B8F0FF", "oskasteinn": PALETTE["Y"],
               # V39
               "dys": PALETTE["s"], "tilberasmjor": PALETTE["y"], "nykurtjorn": PALETTE["c"],
               "baeli": PALETTE["o"], "graskinna": PALETTE["C"], "saemundur": PALETTE["t"],
               "marbendill": PALETTE["c"], "huldufolk": PALETTE["b"]}
ART_BG = mix(UI["panel"], COLORS["bg"], 0.5)
ART_HALO_R = 140
ART_HALO_ALPHA = 90


def _radial(color, radius, alpha, steps=18, falloff=1.5):
    c = pygame.Color(color)
    img = pygame.Surface((2 * radius, 2 * radius), pygame.SRCALPHA)
    img.fill((c.r, c.g, c.b, 0))
    for k in range(steps):
        t = 1.0 - k / steps
        a = int(alpha * (1.0 - t) ** falloff)
        pygame.draw.circle(img, (c.r, c.g, c.b, min(255, a)), (radius, radius),
                           max(1, int(radius * t)))
    return img


def option_rect(i):
    return pygame.Rect(TEXT_X, OPT_Y + i * OPT_PITCH, TEXT_W, OPT_H)


def art_scale(event_id):
    from ..addons.events import layers_bounds
    x0, y0, x1, y1 = layers_bounds(event_id)
    return max(1, min(ART_MAX_W // (x1 - x0 + 2), ART_MAX_H // (y1 - y0 + 2), 12))


def art_anchor(event_id):
    """(ax, ay, k): akkeri myndarinnar á skjánum (miðja, neðri brún) og skölun, svo
    myndin sé miðjuð í myndreitnum."""
    from ..addons.events import layers_bounds
    k = art_scale(event_id)
    x0, y0, x1, y1 = layers_bounds(event_id)
    ax = ART.centerx - int((x0 + x1) / 2 * k)
    ay = ART.centery + ART_LIFT - int((y0 + y1) / 2 * k)
    return ax, ay, k


def lore_lines(font, event_id):
    """[(lína, y)] stemningstextans, brotinn í TEXT_W."""
    out = []
    y = LORE_Y
    for para in ev.text(event_id)["lines"]:
        for line in wrap_text(font, para, TEXT_W):
            out.append((line, y))
            y += LORE_LINE_H
        y += LORE_GAP
    return out


class EventState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.run = None
        self.addon = None
        self.event_id = None
        self.prop = None                # hluturinn (P21: fundur eða atburður hæðarinnar)
        self.options = ()
        self.focus = 0
        self.age_ms = 0.0
        self.outcome = None
        self.result_ms = 0.0            # tími frá vali
        self.closed = False
        self._mouse = None
        self._static = None
        self._art = {}
        self._texts = {}

    # ── Líftími ───────────────────────────────────
    def enter(self, run=None, addon=None, event_id=None, prop=None, outcome=None, **kwargs):
        self.run = run
        self.addon = addon
        self.event_id = event_id
        self.prop = prop
        self.options = ev.options(event_id)
        self.age_ms = 0.0
        self.outcome = outcome          # V39: niðurstaða strax (spjaldið opnað aftur)
        self.result_ms = 0.0
        self.closed = False
        self.focus = 0
        self._focus_first()
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None
        if addon is not None:
            addon.open_state = self

    def exit(self):
        self.closed = True
        if self.addon is not None:
            self.addon.panel_closed(self)
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    # ── Staða ─────────────────────────────────────
    def enabled(self, i):
        if self.outcome is not None or not (0 <= i < len(self.options)):
            return False
        if self.addon is None:
            return False
        if self.prop is None:
            return self.addon.can_choose(self.options[i])
        return self.addon.can_choose(self.options[i], self.prop)

    def _focus_first(self):
        for i in range(len(self.options)):
            if self.enabled(i):
                self.focus = i
                return

    def _step_focus(self, d):
        n = len(self.options)
        i = self.focus
        for _ in range(n - 1):
            i = (i + d) % n
            if self.enabled(i):
                self.focus = i
                return

    @property
    def dig_ms(self):
        return self.outcome["dig_ms"] if self.outcome is not None else 0

    @property
    def digging(self):
        return self.outcome is not None and self.result_ms < self.dig_ms

    def result_line(self):
        return ev.result_text(self.outcome) if self.outcome is not None else None

    # ── Aðgerðir ──────────────────────────────────
    def choose(self, i):
        if self.closed or not self.enabled(i):
            return None
        if self.prop is None:
            out = self.addon.choose(self.options[i])
        else:
            out = self.addon.choose(self.options[i], self.prop)
        if out is None:
            return None
        self.focus = i
        self.outcome = out
        self.result_ms = 0.0
        play_ui(self.game, UI_SELECT)
        return out

    def close(self):
        if self.closed:
            return
        play_ui(self.game, UI_BACK)
        if self.game is not None and self.game.stack.top is self:
            self.game.stack.pop()
        self.closed = True

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        if self.closed:
            return
        mouse = tuple(inp.mouse_pos)
        if self.outcome is not None:
            self._mouse = mouse
            if self.digging:
                return
            if inp.pressed("confirm") or inp.pressed("pause") or inp.pressed("primary"):
                self.close()
            return
        n = len(self.options)
        for i, action in enumerate(PICK_ACTIONS[:n]):
            if inp.pressed(action):
                self.choose(i)
                return
        if inp.pressed("pause"):
            self.close()
            return
        before = self.focus
        if inp.pressed("move_up"):
            self._step_focus(-1)
        if inp.pressed("move_down"):
            self._step_focus(1)
        if self._mouse is not None and mouse != self._mouse:
            for i in range(n):
                if option_rect(i).collidepoint(mouse) and self.enabled(i):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(self.game, UI_MOVE)
        if inp.pressed("primary"):
            for i in range(n):
                if option_rect(i).collidepoint(mouse):
                    self.choose(i)
                    return
        if inp.pressed("confirm"):
            self.choose(self.focus)

    def update(self, dt):
        ms = dt * MS_PER_S
        self.age_ms += ms
        if self.outcome is not None:
            self.result_ms += ms
        if self.addon is not None:
            self.addon.t += dt          # myndin í spjaldinu hreyfist
        if self.game is not None:
            self.game.events.flush()

    # ── Cache ─────────────────────────────────────
    def _text(self, text, size, color):
        key = (text, size, tuple(pygame.Color(color)))
        img = self._texts.get(key)
        if img is None:
            if len(self._texts) > 64:
                self._texts.clear()
            img = self.game.assets.font(size).render(text, True, pygame.Color(color))
            img = img.copy()            # V13: eigið afrit (set_alpha í _draw_result)
            self._texts[key] = img
        return img

    def _build_static(self):
        assets = self.game.assets
        eid = self.event_id
        glow_c = GLOW_COLORS[eid]
        layer = pygame.Surface(WINDOW, pygame.SRCALPHA)
        layer.fill((0, 0, 0, layout.DIM_ALPHA))
        # Skraut undir titli.
        oc = pygame.Color(COLORS["focus"])
        cx = WINDOW[0] // 2
        for x in range(cx - ORNAMENT_HALF_W, cx + ORNAMENT_HALF_W, PX):
            d = abs(x - cx) / ORNAMENT_HALF_W
            if abs(x - cx) > 10:
                layer.fill((oc.r, oc.g, oc.b, int(200 * (1.0 - d) ** 0.7)),
                           (x, ORNAMENT_Y, PX, PX))
        for dx, dy in ((0, -2), (-2, 0), (0, 0), (2, 0), (0, 2)):
            layer.fill(oc, (cx + dx - 1, ORNAMENT_Y + dy, PX, PX))
        draw_panel(layer, PANEL)
        # Myndreitur: dekkri flötur með ramma og ljóskringlu í lit atburðarins.
        art = ART
        layer.fill(ART_BG, art)
        pygame.draw.rect(layer, mix(UI["line"], glow_c, 0.35), art, PX)
        halo = _radial(glow_c, ART_HALO_R, ART_HALO_ALPHA)
        clip = layer.get_clip()
        layer.set_clip(art.inflate(-2 * PX, -2 * PX))
        ax, ay, k = art_anchor(eid)
        layer.blit(halo, halo.get_rect(center=(art.centerx, art.centery + ART_LIFT)))
        from ..addons.events import layers_bounds
        bx0, _, bx1, _ = layers_bounds(eid)
        ground = pygame.Surface((min(art.w - 40, (bx1 - bx0) * k + 48), 22), pygame.SRCALPHA)
        pygame.draw.ellipse(ground, (0, 0, 0, 150), ground.get_rect())
        layer.blit(ground, ground.get_rect(center=(art.centerx, ay + 2)))
        layer.set_clip(clip)
        # Stemningstexti.
        font = assets.font(LORE_SIZE)
        for line, y in lore_lines(font, eid):
            img = font.render(line, True, pygame.Color(mix(UI["text_dim"], UI["text"], 0.35)))
            layer.blit(img, (TEXT_X, y))
        # Skilrúm.
        dc = mix(UI["line"], glow_c, 0.5)
        layer.fill(dc, (TEXT_X, DIVIDER_Y, TEXT_W, PX))
        layer.fill(pygame.Color(glow_c), (TEXT_X + TEXT_W // 2 - 3, DIVIDER_Y - 2, 6, 6))
        glow, title = glow_text(assets, ev.text(eid)["title"].upper(), TITLE_SIZE,
                                UI["text"], glow_c, spread=TITLE_GLOW_SPREAD, strength=2)
        self._static = {"layer": layer, "title": (glow, title, title.get_rect(center=TITLE_POS))}

    def _sprite_big(self, name, k, eyes=False):
        key = (name, k, eyes)
        img = self._art.get(key)
        if img is None:
            base = self.game.assets.sprite(name, eyes=eyes)
            img = pygame.transform.scale(base, (base.get_width() * k, base.get_height() * k))
            if eyes:
                img.fill(EYE_DIM, special_flags=pygame.BLEND_RGB_MULT)
            self._art[key] = img
        return img

    # ── Teikning ──────────────────────────────────
    def _pulse(self, period_s, phase=0.0):
        return math.sin(2 * math.pi * (self.age_ms / MS_PER_S / period_s + phase))

    def draw(self, surf, alpha):
        if self._static is None:
            self._build_static()
        st = self._static
        surf.blit(st["layer"], (0, 0))
        glow, title, tr = st["title"]
        glow.set_alpha(int(255 * (0.55 + 0.45 * (0.5 + 0.5 * self._pulse(4.0)))))
        surf.blit(glow, tr)
        surf.blit(title, tr)
        self._draw_art(surf)
        if self.outcome is None:
            for i in range(len(self.options)):
                self._draw_option(surf, i)
            hint = ev.EVENT_TEXT["ui"]["hint"].format(n=len(self.options))
        else:
            self._draw_result(surf)
            hint = "" if self.digging else ev.EVENT_TEXT["ui"]["continue"]
        if hint:
            img = self._text(hint, HINT_SIZE, UI["text_dim"])
            surf.blit(img, anchored_rect(img.get_size(), HINT_POS))

    def _draw_art(self, surf):
        from ..addons.events import layers
        eid = self.event_id
        ax, ay, k = art_anchor(eid)
        t = self.addon.t if self.addon is not None else self.age_ms / MS_PER_S
        spent = self.outcome is not None and (
            (eid in ("alfasteinn", "dvergasteinn")
             and self.outcome["option"] in ("knock", "leave")) or eid == "oskasteinn")
        state = "spent" if spent else "idle"
        look = getattr(self.prop, "look", None)          # V39: mynd eftir valið
        if self.outcome is not None and look is not None:
            state = look
        clip = surf.get_clip()
        surf.set_clip(ART.inflate(-2 * PX, -2 * PX))
        for name, ox, oy in layers(eid, t, state):
            img = self._sprite_big(name, k)
            surf.blit(img, (ax + (ox - 1) * k, ay + (oy - 1) * k))
        # Augnapixlar glóa (ADD).
        for name, ox, oy in layers(eid, t, state):
            img = self._sprite_big(name, k, eyes=True)
            surf.blit(img, (ax + (ox - 1) * k, ay + (oy - 1) * k),
                      special_flags=pygame.BLEND_RGB_ADD)
        # Ljósdeplar sem stíga.
        c = pygame.Color(GLOW_COLORS[eid])
        for i in range(9):
            u = ((self.age_ms / MS_PER_S) / 3.0 + i * 0.137) % 1.0
            x = ax + int((((i * 37) % 19) / 19.0 - 0.5) * 180 + 8 * math.sin(u * 6 + i))
            y = ay - 30 - int(u * 220)
            f = math.sin(math.pi * u)
            if f < 0.2:
                continue
            col = pygame.Color(COLORS["bg"]).lerp(c, f)
            fill_clipped(surf, col, (x - x % PX, y - y % PX, PX * 2, PX * 2))
        surf.set_clip(clip)

    def _draw_option(self, surf, i):
        option = self.options[i]
        rect = option_rect(i)
        ok = self.enabled(i)
        focused = ok and i == self.focus
        blit_panel(surf, rect, "focus" if focused else ("normal" if ok else "disabled"))
        text_c = UI["text"] if ok else mix(UI["text_dim"], UI["panel"], 0.35)
        # Númerareitur.
        badge = pygame.Rect(rect.x + OPT_PAD, rect.centery - OPT_BADGE // 2, OPT_BADGE, OPT_BADGE)
        bc = COLORS["focus"] if focused else (UI["line"] if ok else mix(UI["line"], UI["panel"], 0.5))
        pygame.draw.rect(surf, pygame.Color(bc), badge, PX)
        num = self._text(str(i + 1), OPT_COST_SIZE, COLORS["focus"] if focused else text_c)
        surf.blit(num, anchored_rect(num.get_size(), badge.center))
        label = self._text(ev.option_label(self.event_id, option), OPT_LABEL_SIZE, text_c)
        surf.blit(label, anchored_rect(label.get_size(), (badge.right + OPT_PAD, rect.centery),
                                       "left"))
        cost = ev.option_cost_text(self.event_id, option)
        if cost:
            cost_s, _ = ev.costs(self.event_id, option)
            cc = (COLORS["focus"] if cost_s else PALETTE["y"]) if ok else UI["text_dim"]
            img = self._text(cost, OPT_COST_SIZE, cc)
            cr = anchored_rect(img.get_size(), (rect.right - OPT_PAD, rect.centery), "right")
            surf.blit(img, cr)
            icon = self._sprite_big("silfur" if cost_s else "dropi", COIN_SCALE)
            ir = icon.get_rect(midright=(cr.left - 2, rect.centery))
            surf.blit(icon, ir)
            if not ok:
                surf.fill(pygame.Color(UI["text_dim"]),
                          (cr.x - 2, cr.centery - STRIKE_PX // 2, cr.w + 4, STRIKE_PX))

    def _draw_result(self, surf):
        rect = RESULT_RECT
        draw_panel(surf, rect)
        eid = self.event_id
        if self.digging:
            label = self._text(ev.EVENT_TEXT["ui"]["digging"], RESULT_SIZE, UI["text"])
            surf.blit(label, anchored_rect(label.get_size(), (rect.centerx, rect.centery - 16)))
            bar = pygame.Rect(0, 0, rect.w - 120, BAR_H)
            bar.center = (rect.centerx, rect.centery + 18)
            surf.fill(pygame.Color(COLORS["bg"]), bar.inflate(2 * PX, 2 * PX))
            p = min(1.0, self.result_ms / max(1.0, self.dig_ms))
            fill = bar.copy()
            fill.w = int(bar.w * p)
            surf.fill(pygame.Color(GLOW_COLORS[eid]), fill)
            return
        font = self.game.assets.font(RESULT_SIZE)
        lines = wrap_text(font, self.result_line(), rect.w - 2 * OPT_PAD - 2 * PX)
        y0 = rect.centery - (len(lines) * RESULT_LINE_H) // 2 + RESULT_LINE_H // 2
        appear = min(1.0, (self.result_ms - self.dig_ms) / 250.0)
        for n, line in enumerate(lines):
            img = self._text(line, RESULT_SIZE, UI["text"])
            img.set_alpha(int(255 * max(0.0, appear)))
            surf.blit(img, anchored_rect(img.get_size(), (rect.centerx, y0 + n * RESULT_LINE_H)))
            img.set_alpha(None)
