"""AltarState: Blótsteinn (v3 · V32; sama snið og states/event.py).

Overlay sem frystir RunState. `enter(run=, altar=)`. Spjaldið: titillinn „Blótsteinn“,
mynd steinsins vinstra megin og fjórir kostir hægra megin: „Fórna 2 lífum“ (rúnaval úr 3;
aðeins ef líf ≥ 3), „Fórna 40 lýsi“ (Rauðskinnublað), „Fórna 50 silfri“ (+2 hámarkslíf,
mest 10) og „Ganga burt“. EIN fórn: eftir hana er steinninn notaður (`altar.used`).
W/S og mús færa fókus, Enter / smellur / 1–3 velja, Esc gengur burt. Kostur sem Sunna
hefur ekki efni á er grár.

Líf sem er fórnað fer með `player.pay_hp(n, "blotsteinn")` (ekkert player_hit, engar
i-frames, ekki talið í hearts_lost). Eftir lífsfórnina lokast spjaldið og rúnavalið
opnast (ekki hægt að sleppa því: fórnin er greidd).

`can_sacrifice(run, altar, option)` og `sacrifice(run, altar, option)` eru hrein föll á
run (prófuð án spjaldsins). Kyrrstæð lög spjaldsins eru teiknuð einu sinni í cache.
"""

import pygame

from .. import config as _config
from .. import strings
from ..config import COLORS, PALETTE, UI, WINDOW
from ..core.input import BUFFERED_ACTIONS
from ..ui import layout
from ..ui.widgets import (PX, UI_BACK, UI_MOVE, UI_SELECT, anchored_rect, blit_panel,
                          draw_panel, glow_text, mix, play_ui)
from .base import GameState

OPTIONS = ("hp", "oil", "silver", "leave")
PICK_ACTIONS = ("pick_1", "pick_2", "pick_3")      # „Ganga burt“: Esc (enginn pick_4)
OIL_REASON = "blotsteinn"
RUNE_SOURCE = "blotsteinn"

# ── Útlit (eins og EventState) ────────────────────
PANEL = pygame.Rect(200, 140, 880, 432)
TITLE_POS = (640, 104)
TITLE_SIZE = 44
TITLE_GLOW = PALETTE["y"]
ART = pygame.Rect(PANEL.x + 22, PANEL.y + 22, 300, PANEL.h - 44)
ART_SCALE = 12
TEXT_X = ART.right + 26
TEXT_W = PANEL.right - 28 - TEXT_X
OPT_Y = PANEL.y + 40
OPT_H = 52
OPT_PITCH = 70
OPT_LABEL_SIZE = 26
OPT_COST_SIZE = 22
OPT_BADGE = 30
OPT_PAD = 14
HINT_POS = (640, 606)
HINT_SIZE = 22
ART_BG = mix(UI["panel"], COLORS["bg"], 0.5)


def _cfg():
    table = getattr(_config, "ROOM_VARIANTS", None)
    if not table:
        from ..world.variants import config
        table = config()
    return table["blotsteinn"]


def _text():
    return getattr(strings, "ROOM_VARIANTS", None) or {}


def _staves(run):
    for addon in getattr(getattr(run, "addons", None), "addons", ()):
        if hasattr(addon, "drop_page") and hasattr(addon, "allowed_staves"):
            return addon
    return None


def _page_possible(run):
    addon = _staves(run)
    if addon is None:
        return False
    from ..world import staves as st
    owned = addon.owned() if callable(addon.owned) else addon.owned
    return bool(st.remaining(owned, addon.allowed_staves()))


def can_sacrifice(run, altar, option):
    """Má færa fórnina `option`? ("leave" er alltaf hægt.)"""
    if option == "leave":
        return True
    if altar is None or altar.used or run is None or run.player is None:
        return False
    cfg = _cfg()
    player = run.player
    if player.dead:
        return False
    if option == "hp":
        return player.hp >= int(cfg["hp_min"])
    if option == "oil":
        return player.lantern.oil >= float(cfg["oil_cost"]) - 1e-9 and _page_possible(run)
    if option == "silver":
        return (run.ctx.silver >= int(cfg["silver_cost"])
                and player.max_hp < int(cfg["max_hp_cap"]))
    return False


def sacrifice(run, altar, option):
    """Færir fórnina (einu sinni). Skilar dict(option=…) eða None ef hún var ekki hægt.
    Lífsfórnin opnar EKKI rúnavalið (spjaldið gerir það þegar það hefur lokast)."""
    if option not in OPTIONS or option == "leave" or not can_sacrifice(run, altar, option):
        return None
    cfg = _cfg()
    player = run.player
    out = {"option": option}
    if option == "hp":
        out["paid"] = player.pay_hp(int(cfg["hp_cost"]), "blotsteinn")
    elif option == "oil":
        player.lantern.spend(float(cfg["oil_cost"]), OIL_REASON)
        out["page"] = _staves(run).drop_page(altar.pos)
    elif option == "silver":
        run.ctx.silver -= int(cfg["silver_cost"])
        bus = run.bus
        if bus is not None:
            bus.emit("silver_changed", silver=run.ctx.silver)
        before = player.max_hp
        player.max_hp = int(min(int(cfg["max_hp_cap"]), player.max_hp + int(cfg["max_hp_gain"])))
        player.hp = min(player.max_hp, player.hp + (player.max_hp - before))
        player._emit("hp_changed", hp=player.hp, max_hp=player.max_hp)
    altar.used = True
    altar.choice = option
    return out


def open_rune_offer(run):
    """Rúnaval úr ROOM_VARIANTS["blotsteinn"]["rune_offer"] eftir lífsfórn."""
    return run.open_rune_choice(int(_cfg()["rune_offer"]), source=RUNE_SOURCE, can_skip=False)


def option_rect(i):
    return pygame.Rect(TEXT_X, OPT_Y + i * OPT_PITCH, TEXT_W, OPT_H)


class AltarState(GameState):
    is_overlay = True

    def __init__(self, game=None):
        super().__init__(game)
        self.run = None
        self.altar = None
        self.focus = 0
        self.closed = False
        self.outcome = None
        self._mouse = None
        self._static = None
        self._texts = {}
        self._art = None

    def enter(self, run=None, altar=None, **kwargs):
        self.run = run
        self.altar = altar
        self.closed = False
        self.outcome = None
        self.focus = 0
        self._focus_first()
        self._mouse = tuple(self.game.input.mouse_pos) if self.game else None

    def exit(self):
        self.closed = True
        if self.game is not None:
            for action in BUFFERED_ACTIONS:
                self.game.input.consume(action)

    # ── Staða ─────────────────────────────────────
    def enabled(self, i):
        if self.outcome is not None or not 0 <= i < len(OPTIONS):
            return False
        return can_sacrifice(self.run, self.altar, OPTIONS[i])

    def _focus_first(self):
        for i in range(len(OPTIONS)):
            if self.enabled(i):
                self.focus = i
                return

    def _step_focus(self, d):
        n = len(OPTIONS)
        i = self.focus
        for _ in range(n - 1):
            i = (i + d) % n
            if self.enabled(i):
                self.focus = i
                return

    # ── Aðgerðir ──────────────────────────────────
    def choose(self, i):
        if self.closed or not self.enabled(i):
            return None
        option = OPTIONS[i]
        if option == "leave":
            self.close()
            return {"option": "leave"}
        out = sacrifice(self.run, self.altar, option)
        if out is None:
            return None
        self.outcome = out
        play_ui(self.game, UI_SELECT)
        self.close(sound=False)
        if option == "hp" and self.run is not None:
            open_rune_offer(self.run)
        return out

    def close(self, sound=True):
        if self.closed:
            return
        if sound:
            play_ui(self.game, UI_BACK)
        if self.game is not None and self.game.stack.top is self:
            self.game.stack.pop()
        self.closed = True

    # ── Inntak og uppfærsla ───────────────────────
    def handle_input(self, inp):
        if self.closed:
            return
        mouse = tuple(inp.mouse_pos)
        for i, action in enumerate(PICK_ACTIONS):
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
            for i in range(len(OPTIONS)):
                if option_rect(i).collidepoint(mouse) and self.enabled(i):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(self.game, UI_MOVE)
        if inp.pressed("primary"):
            for i in range(len(OPTIONS)):
                if option_rect(i).collidepoint(mouse):
                    self.choose(i)
                    return
        if inp.pressed("confirm"):
            self.choose(self.focus)

    def update(self, dt):
        if self.game is not None:
            self.game.events.flush()

    # ── Teikning ──────────────────────────────────
    def _text_img(self, text, size, color):
        key = (text, size, tuple(pygame.Color(color)))
        img = self._texts.get(key)
        if img is None:
            if len(self._texts) > 32:
                self._texts.clear()
            img = self.game.assets.font(size).render(text, True, pygame.Color(color))
            self._texts[key] = img
        return img

    def _build_static(self):
        assets = self.game.assets
        layer = pygame.Surface(WINDOW, pygame.SRCALPHA)
        layer.fill((0, 0, 0, layout.DIM_ALPHA))
        draw_panel(layer, PANEL)
        layer.fill(ART_BG, ART)
        pygame.draw.rect(layer, mix(UI["line"], TITLE_GLOW, 0.35), ART, PX)
        base = assets.sprite("v32_blotsteinn")
        art = pygame.transform.scale(base, (base.get_width() * ART_SCALE,
                                            base.get_height() * ART_SCALE))
        layer.blit(art, art.get_rect(center=ART.center))
        eyes = assets.sprite("v32_blotsteinn", eyes=True)
        eyes = pygame.transform.scale(eyes, (eyes.get_width() * ART_SCALE,
                                             eyes.get_height() * ART_SCALE))
        layer.blit(eyes, eyes.get_rect(center=ART.center), special_flags=pygame.BLEND_RGB_ADD)
        title = _text().get("altar_title", "")
        glow, img = glow_text(assets, title.upper(), TITLE_SIZE, UI["text"], TITLE_GLOW,
                              spread=14, strength=2)
        rect = img.get_rect(center=TITLE_POS)
        layer.blit(glow, rect)
        layer.blit(img, rect)
        self._static = layer

    def _cost_text(self, option):
        cfg = _cfg()
        if option == "hp":
            return f"-{int(cfg['hp_cost'])}"
        if option == "oil":
            return f"-{int(cfg['oil_cost'])}"
        if option == "silver":
            return f"-{int(cfg['silver_cost'])}"
        return ""

    def draw(self, surf, alpha):
        if self._static is None:
            self._build_static()
        surf.blit(self._static, (0, 0))
        labels = _text().get("altar_options", {})
        for i, option in enumerate(OPTIONS):
            rect = option_rect(i)
            ok = self.enabled(i)
            focused = ok and i == self.focus
            blit_panel(surf, rect, "focus" if focused else ("normal" if ok else "disabled"))
            text_c = UI["text"] if ok else mix(UI["text_dim"], UI["panel"], 0.35)
            badge = pygame.Rect(rect.x + OPT_PAD, rect.centery - OPT_BADGE // 2, OPT_BADGE,
                                OPT_BADGE)
            bc = COLORS["focus"] if focused else UI["line"]
            pygame.draw.rect(surf, pygame.Color(bc), badge, PX)
            if i < len(PICK_ACTIONS):          # „Ganga burt“ hefur engan tölulykil (Esc)
                num = self._text_img(str(i + 1), OPT_COST_SIZE,
                                     COLORS["focus"] if focused else text_c)
                surf.blit(num, anchored_rect(num.get_size(), badge.center))
            label = self._text_img(labels.get(option, option), OPT_LABEL_SIZE, text_c)
            surf.blit(label, anchored_rect(label.get_size(),
                                           (badge.right + OPT_PAD, rect.centery), "left"))
            cost = self._cost_text(option)
            if cost:
                img = self._text_img(cost, OPT_COST_SIZE, PALETTE["y"] if ok else UI["text_dim"])
                surf.blit(img, anchored_rect(img.get_size(),
                                             (rect.right - OPT_PAD, rect.centery), "right"))
        hint = _text().get("altar_hint", "")
        if hint:
            img = self._text_img(hint, HINT_SIZE, UI["text_dim"])
            surf.blit(img, anchored_rect(img.get_size(), HINT_POS))
