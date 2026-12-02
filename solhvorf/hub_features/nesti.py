"""V43 · Nesti Ömmu í baðstofunni (PLAN-V3.md, V43).

Virkt þegar nestið er opið og ekki í `--smoke`:
- hlið á (`game.gating is True`): gáttin opnar `system:nesti` (afrekið `flikur8`, V21);
- hlið af (eldri próf, `--scenes`): eftir `NESTI["fallback_runs"]` (3) lokin run
  (`run_history`), svo baðstofan á tómri vistun er óbreytt.
Í `--smoke` er einingin óvirk (botinn ýtir á E og Enter af handahófi; atburðarás smoke
breytist ekki og ekkert nesti er keypt).

- Hlutur með „[E] Nesti Ömmu“ á reitnum `SLOTS["nesti"]` (við askinn á borðinu).
- Spjaldið (rammi Ömmu, `layout.AMMA`): tvö nesti af fimm, ráðin af fjölda runa
  (`offer()`: `Random(seed_salt ^ stats.runs_started).sample(röð, 2)`; út og inn gefur sama
  tilboð). Lína: mynd, nafn, áhrif og verð (dauft ef silfrið dugar ekki). Enter eða smellur
  kaupir: silfrið fer af `meta.silver`, `meta.nesti` (og `meta.nesti_rune` fyrir Rúnakefli)
  vistast strax. Eftir kaup: „Í malnum: {nafn}“ og ekkert annað boðið fyrr en eftir næsta run.
- Keypt nesti sést sem lítill böggull á borðinu (`SLOTS["bogull"]`, mest 5 × 5 px, bakaður á
  kyrrstæðu mynd herbergisins; `room_key` breytist).
- Rúnakefli: rúnin er valin við kaupin úr algengum rúnum sem gáttin leyfir
  (`Random(seed_salt ^ 0x5E ^ runs_started)`), sýnd á spjaldinu og geymd í `meta.nesti_rune`.
  Rauðskinnublað er aðeins boðið ef gáttin leyfir minnst tvo galdrastafi.
Áhrifin í runinu: `addons/nesti.py`.
"""

import random

import pygame
from pygame.math import Vector2

from .. import config, strings
from ..config import PALETTE, UI
from ..ui import layout
from . import SLOTS, HubFeature

PANEL_ID = "nesti"
PROMPT_KEY = "nesti"
LA = layout.AMMA

# ── Böggullinn á borðinu (heimshnit innan SLOTS["bogull"], mest 5 × 5 px) ──
BUNDLE = (                              # línklútur (w, s) bundinn með dökkum hnút (N)
    "..N..",
    ".wNw.",
    "wwwww",
    "wswws",
    ".sss.",
)

# ── Spjaldið (skjáhnit 1280 × 720; línur í amma_row_rect) ──
ICON_DX, ICON_BOX = 12, 48
NAME_DX, NAME_SIZE = 76, 24
EFFECT_DX, EFFECT_SIZE, EFFECT_W, EFFECT_LINES, EFFECT_PITCH = 286, 18, 360, 2, 20
PRICE_DX, PRICE_SIZE = 58, 24           # hægrijafnað svona langt frá hægri brún línunnar
COIN_DX, COIN_SCALE = 30, 2
PACKED_SIZE = 24
PACKED_GAP = 16
FOCUS_INSET = 4


# ── Rökfræðin (hrein; prófin kalla á hana beint) ─────
def nesti_cfg():
    return config.NESTI


def _save_of(game):
    return getattr(game, "save_data", None) if game is not None else None


def _meta(save):
    meta = save.get("meta") if isinstance(save, dict) else None
    return meta if isinstance(meta, dict) else {}


def runs_started(save):
    stats = save.get("stats") if isinstance(save, dict) else None
    n = stats.get("runs_started") if isinstance(stats, dict) else 0
    if isinstance(n, bool) or not isinstance(n, int):
        return 0
    return max(0, n)


def finished_runs(save):
    history = save.get("run_history") if isinstance(save, dict) else None
    return len(history) if isinstance(history, list) else 0


def gate_of(game):
    from ..meta.unlocks import gate_of as _gate_of
    return _gate_of(game)


def is_open(game):
    """Er nestið opið (óháð smoke): gáttin (hlið á) eða 3 lokin run (hlið af)."""
    if game is None:
        return False
    if getattr(game, "gating", None) is True:
        return gate_of(game).is_open("system", "nesti")
    return finished_runs(_save_of(game)) >= int(nesti_cfg()["fallback_runs"])


def common_runes(gate):
    """Algengar rúnir sem gáttin leyfir, í röð RUNES."""
    rarity = nesti_cfg()["rune_rarity"]
    ids = [rid for rid, rc in config.RUNES.items() if rc.get("rarity") == rarity]
    return list(gate.allowed("rune", ids))


def allowed_staves(gate):
    from ..world import staves as st
    return list(gate.allowed("stave", st.STAVE_IDS))


def menu(gate):
    """Nestin sem má bjóða (röð töflunnar): Rúnakefli aðeins ef algeng rún er opin og
    Rauðskinnublað aðeins ef minnst `min_staves` stafir eru opnir."""
    cfg = nesti_cfg()
    out = []
    for nid in cfg["order"]:
        if nid == "runakefli" and not common_runes(gate):
            continue
        if nid == "raudskinnublad" and len(allowed_staves(gate)) < int(cfg["min_staves"]):
            continue
        out.append(nid)
    return out


def offer(save, gate):
    """Tvö nesti af fimm, ráðin AÐEINS af fjölda runa sem hafa byrjað."""
    cfg = nesti_cfg()
    items = menu(gate)
    rng = random.Random(int(cfg["seed_salt"]) ^ runs_started(save))
    return rng.sample(items, min(int(cfg["offer_count"]), len(items)))


def rune_for(save, gate):
    """Rúnin sem Rúnakefli gefur ef það er keypt núna (None ef engin er opin)."""
    runes = common_runes(gate)
    if not runes:
        return None
    cfg = nesti_cfg()
    rng = random.Random(int(cfg["seed_salt"]) ^ int(cfg["rune_salt"]) ^ runs_started(save))
    return rng.choice(runes)


def packed(save):
    """Nestið í malnum (meta.nesti), eða None."""
    nid = _meta(save).get("nesti")
    return nid if nid in nesti_cfg()["order"] else None


def price(nid):
    return int(nesti_cfg()["items"][nid]["price"])


def name_of(nid):
    return strings.NESTI_TEXT["names"][nid]


def packed_label(save):
    """„Í malnum: {nafn}“ (Rúnakefli: með nafni rúnarinnar)."""
    nid = packed(save)
    if nid is None:
        return None
    name = name_of(nid)
    rune = _meta(save).get("nesti_rune")
    if nid == "runakefli" and rune in strings.RUNES:
        name = f"{name} · {strings.RUNES[rune]['name']}"
    return strings.NESTI_TEXT["packed"].format(nafn=name)


def buy(game, nid):
    """Kaupir nestið nid (í tilboðinu, ekkert í malnum, silfrið dugar). Vistast strax og
    sendir `purchase` (kind="nesti"). False ef ekki hægt."""
    save = _save_of(game)
    if save is None or packed(save) is not None:
        return False
    gate = gate_of(game)
    if nid not in offer(save, gate):
        return False
    meta = game.meta
    cost = price(nid)
    if meta.silver < cost:
        return False
    rune = None
    if nid == "runakefli":
        rune = rune_for(save, gate)
        if rune is None:
            return False
    meta.silver = meta.silver - cost
    data = save["meta"]
    data["nesti"] = nid
    data["nesti_rune"] = rune
    events = getattr(game, "events", None)
    if events is not None:
        events.emit("purchase", kind="nesti", id=nid, cost=cost)
    if hasattr(game, "save"):
        game.save()
    return True


# ── Einingin ──────────────────────────────────────
class Nesti(HubFeature):
    order = 100
    panel_id = PANEL_ID

    def __init__(self, hub):
        super().__init__(hub)
        self.prop = None
        self.focus = 0
        self._mouse = None
        self._close = None
        self._cache = {}
        self.text_rects = []            # rammar textans í síðustu teikningu (prófin)

    @property
    def game(self):
        return getattr(self.hub, "game", None)

    @property
    def save(self):
        return _save_of(self.game)

    def active(self):
        game = self.game
        if game is None or getattr(game, "smoke", False):
            return False
        return is_open(game)

    def offer(self):
        return offer(self.save, gate_of(self.game))

    def rune(self):
        return rune_for(self.save, gate_of(self.game))

    # ── Hlutur og herbergið ───────────────────────
    def props(self):
        from ..states.hub import HubProp
        self.prop = HubProp(Vector2(SLOTS["nesti"]["pos"]), PROMPT_KEY,
                            on_use=lambda _p: self.hub.open_panel(PANEL_ID))
        return [self.prop]

    def room_key(self):
        return (PANEL_ID, packed(self.save) is not None)

    def bake_room(self, surf, assets):
        if packed(self.save) is None:
            return
        room = self.hub.room
        x0, y0 = SLOTS["bogull"]["topleft"]
        bounds = surf.get_rect()
        for dy, row in enumerate(BUNDLE):
            for dx, ch in enumerate(row):
                if ch == ".":
                    continue
                r = pygame.Rect(*room.xy(x0 + dx, y0 + dy), 1, 1).clip(bounds)
                if r.w and r.h:
                    surf.fill(pygame.Color(PALETTE[ch]), r)

    # ── Spjaldið ──────────────────────────────────
    def on_panel_open(self):
        self.focus = 0
        game = self.game
        self._mouse = tuple(game.input.mouse_pos) if game is not None else None
        self._close_button()

    def on_panel_close(self):
        self._cache.clear()             # myndir spjaldsins (Chrome: 1280 × 720) losaðar

    def _close_button(self):
        if self._close is None:
            from ..ui.widgets import CloseButton
            self._close = CloseButton()
        return self._close

    def row_rect(self, i):
        from ..states.hub import amma_row_rect
        return amma_row_rect(i)

    @staticmethod
    def list_rect(rows):
        """Spjaldið utan um `rows` línur (efri hluti LA["list"]; línurnar eins og hjá Ömmu)."""
        x, y, w, _h = LA["list"]["rect"]
        top, pitch, row_h = LA["row_top"], LA["row_pitch"], LA["row_h"]
        return pygame.Rect(x, y, w, 2 * top + (rows - 1) * pitch + row_h)

    def activate(self, i):
        """Kaupir línu i; eitt hljóð: buy (purchase) eða ui_deny (purchase_failed)."""
        items = self.offer()
        if not (0 <= i < len(items)):
            return False
        ok = buy(self.game, items[i])
        if not ok and self.game is not None:
            self.game.events.emit("purchase_failed", kind="nesti", id=items[i])
        return ok

    def handle_panel_input(self, inp):
        from ..ui.widgets import UI_BACK, UI_MOVE, close_requested, play_ui
        game = self.game
        button = self._close_button()
        button.hover(inp.mouse_pos)
        if close_requested(inp, button):
            play_ui(game, UI_BACK)
            self.hub.close_panel()
            return
        if packed(self.save) is not None:
            return                      # í malnum: ekkert boðið fyrr en eftir næsta run
        n = len(self.offer())
        if n <= 0:
            return
        before = self.focus
        if inp.pressed("move_up"):
            self.focus = (self.focus - 1) % n
        if inp.pressed("move_down"):
            self.focus = (self.focus + 1) % n
        mouse = tuple(inp.mouse_pos)
        if self._mouse is not None and mouse != self._mouse:
            for i in range(n):
                if self.row_rect(i).collidepoint(mouse):
                    self.focus = i
                    break
        self._mouse = mouse
        if self.focus != before:
            play_ui(game, UI_MOVE)
        if inp.pressed("primary"):
            for i in range(n):
                if self.row_rect(i).collidepoint(mouse):
                    self.focus = i
                    self.activate(i)
                    return
        if inp.pressed("confirm"):
            self.activate(self.focus)

    # ── Teikning ──────────────────────────────────
    def _img(self, key, build):
        img = self._cache.get(key)
        if img is None:
            img = build()
            self._cache[key] = img
        return img

    def _chrome(self):
        def build():
            from ..states.achievements import Chrome
            from ..states.hub import P25_TITLE_GLOW
            return Chrome(self.game.assets, strings.NESTI_TEXT["title"], LA["title"],
                          strings.AMMA["hint"], LA["hint"], layout.DIM_ALPHA,
                          glow_color=P25_TITLE_GLOW)
        return self._img("chrome", build)

    def _icon(self, nid):
        def build():
            from ..states.achievements import fit_scale, scaled, trimmed
            base = trimmed(self.game.assets.sprite(nesti_cfg()["items"][nid]["icon"]))
            return scaled(base, min(4, fit_scale(base, ICON_BOX - 8)))
        return self._img(("icon", nid), build)

    def _coin(self):
        def build():
            from ..states.achievements import scaled, trimmed
            return scaled(trimmed(self.game.assets.sprite("silfur")), COIN_SCALE)
        return self._img("coin", build)

    def _effect_lines(self, nid):
        def build():
            from ..states.achievements import wrap_text
            font = self.game.assets.font(EFFECT_SIZE)
            return tuple(wrap_text(font, strings.NESTI_TEXT["effects"][nid], EFFECT_W,
                                   EFFECT_LINES))
        return self._img(("effect", nid), build)

    def _text(self, surf, text, pos, size, color, align="center"):
        from ..ui.widgets import draw_text
        rect = draw_text(surf, self.game.assets, text, pos, size, color, align)
        self.text_rects.append(rect)
        return rect

    def draw_panel(self, surf):
        from ..ui.widgets import draw_panel
        game = self.game
        t = self.hub.room.t_ms if getattr(self.hub, "room", None) is not None else 0.0
        self.text_rects.clear()
        self._chrome().draw(surf, t)
        self._text(surf, strings.AMMA["silver"].format(n=game.meta.silver),
                   LA["silver"]["pos"], LA["silver"]["size"], UI["text"])
        label = packed_label(self.save)
        items = () if label is not None else self.offer()
        draw_panel(surf, self.list_rect(max(1, len(items))))
        self._close_button().draw(surf, game.assets)
        if label is not None:
            self._draw_packed(surf, label)
            return
        for i, nid in enumerate(items):
            self._draw_row(surf, i, nid)

    def _draw_packed(self, surf, label):
        from ..ui.widgets import draw_panel
        rect = self.row_rect(0)
        draw_panel(surf, rect)
        icon = self._icon(packed(self.save))
        font = self.game.assets.font(PACKED_SIZE)
        w = icon.get_width() + PACKED_GAP + font.size(label)[0]
        x = rect.centerx - w // 2
        surf.blit(icon, icon.get_rect(midleft=(x, rect.centery)))
        self._text(surf, label, (x + icon.get_width() + PACKED_GAP, rect.centery),
                   PACKED_SIZE, UI["text"], "left")

    def _draw_row(self, surf, i, nid):
        from ..ui.widgets import draw_panel
        rect = self.row_rect(i)
        focused = i == self.focus
        draw_panel(surf, rect, focused=focused)
        icon = self._icon(nid)
        box = pygame.Rect(rect.x + ICON_DX, rect.y, ICON_BOX, rect.h)
        surf.blit(icon, icon.get_rect(center=box.center))
        self._text(surf, name_of(nid), (rect.x + NAME_DX, rect.centery), NAME_SIZE,
                   UI["text"], "left")
        lines = self._effect_lines(nid)
        y0 = rect.centery - (len(lines) - 1) * EFFECT_PITCH // 2
        for k, line in enumerate(lines):
            self._text(surf, line, (rect.x + EFFECT_DX, y0 + k * EFFECT_PITCH), EFFECT_SIZE,
                       UI["text_dim"], "left")
        cost = price(nid)
        poor = self.game.meta.silver < cost
        self._text(surf, str(cost), (rect.right - PRICE_DX, rect.centery), PRICE_SIZE,
                   UI["text_dim"] if poor else UI["text"], "right")
        coin = self._coin()
        surf.blit(coin, coin.get_rect(center=(rect.right - COIN_DX, rect.centery)))


FEATURE = Nesti
