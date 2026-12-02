"""V43 · Rokkurinn: litir á ull í húfu og peysu Sunnu (PLAN-V3.md, V43; aðeins útlit).

Virkt eftir fyrsta lokið run (`run_history` ekki tóm; sama regla og seed-hlutur V44) og ekki
í `--smoke`: á tómri vistun er baðstofan óbreytt. Rokkurinn teiknar ekkert nýtt í
herberginu; valinn litur sést á Sunnu sjálfri (`render/looks.py` gegnum
`AssetFactory.sprite`), í baðstofunni og í runi.

- Hlutur með „[E] Rokkurinn“ á reitnum `SLOTS["rokkur"]` (við rokkinn).
- Spjaldið (rammi Ömmu, `layout.AMMA`): litirnir átta í röð `config.LOOKS["order"]`. Lína:
  Sunna í litnum, heitið og staðan hægra megin: verð (dauft ef silfrið dugar ekki),
  „Valið“, „Velja“ eða „Opnast með: {afrek}“ (launalitirnir tveir).
- Enter eða smellur: litur í eigu (eða opinn launalitur) er valinn; litur til sölu er keyptur
  og valinn (silfrið af `meta.silver`, `purchase` kind="look"). Allt vistast strax og liturinn
  sést strax á Sunnu (`looks.select`).
- Launalitirnir (`hvitt`: `threttandinn`, `saudsvart`: `codex_full`) opnast þegar afrekið er
  opið í vistuninni og (hlið á) gáttin opnar `look:<id>` (V21).
"""

import pygame
from pygame.math import Vector2

from .. import config, strings
from ..config import COLORS, UI
from ..render import looks
from ..ui import layout
from . import SLOTS, HubFeature

PANEL_ID = "rokkur"
PROMPT_KEY = "rokkur"
LA = layout.AMMA

# ── Spjaldið (skjáhnit 1280 × 720): átta línur í LA["list"]["rect"] ──
ROW_TOP = 7
ROW_PITCH = 50
ROW_H = 46
ROW_PAD = 12
PREVIEW_DX, PREVIEW_SCALE = 34, 2       # Sunna (18 × 18 með útlínu) ×2, miðjuð á dx
NAME_DX, NAME_SIZE = 72, 24
STATUS_DX, STATUS_SIZE = 20, 24         # hægrijafnað svona langt frá hægri brún línunnar
OPENS_SIZE = 18
PRICE_DX = 48
COIN_DX, COIN_SCALE = 26, 2


# ── Rökfræðin ─────────────────────────────────────
def looks_cfg():
    return config.LOOKS


def look_ids():
    return tuple(looks_cfg()["order"])


def _save_of(game):
    return getattr(game, "save_data", None) if game is not None else None


def state_of(save, create=True):
    """meta.looks vistunarinnar (búið til ef vantar)."""
    meta = save.get("meta") if isinstance(save, dict) else None
    if not isinstance(meta, dict):
        return {"owned": [looks.DEFAULT], "selected": looks.DEFAULT}
    st = meta.get("looks")
    if not isinstance(st, dict):
        st = {"owned": [looks.DEFAULT], "selected": looks.DEFAULT}
        if not create:
            return st
        meta["looks"] = st
    if not isinstance(st.get("owned"), list):
        st["owned"] = [looks.DEFAULT]
    if looks.DEFAULT not in st["owned"]:
        st["owned"].insert(0, looks.DEFAULT)
    if st.get("selected") not in st["owned"]:
        st["selected"] = looks.DEFAULT
    return st


def has_history(save):
    history = save.get("run_history") if isinstance(save, dict) else None
    return isinstance(history, list) and len(history) > 0


def entry(lid):
    return looks_cfg()["looks"][lid]


def reward_of(lid):
    return entry(lid).get("unlock")


def _achievement_open(save, aid):
    store = save.get("achievements") if isinstance(save, dict) else None
    data = store.get(aid) if isinstance(store, dict) else None
    return isinstance(data, dict) and bool(data.get("unlocked"))


def reward_open(game, lid):
    """Launalitur: afrekið opið í vistuninni og (hlið á) gáttin opnar look:<id>."""
    aid = reward_of(lid)
    if aid is None:
        return False
    if not _achievement_open(_save_of(game), aid):
        return False
    from ..meta.unlocks import gate_of
    return gate_of(game).is_open("look", lid)


def status(game, lid):
    """"selected", "select" (í eigu eða opinn launalitur), "buy", "poor" eða "locked"
    (launalitur sem er ekki opinn)."""
    st = state_of(_save_of(game))
    if lid == st["selected"]:
        return "selected"
    if lid in st["owned"]:
        return "select"
    if reward_of(lid) is not None:
        return "select" if reward_open(game, lid) else "locked"
    price = entry(lid).get("price")
    if price is None:
        return "locked"
    return "buy" if game.meta.silver >= int(price) else "poor"


def choose(game, lid):
    """Velur litinn (kaupir hann fyrst ef hann er til sölu). Vistast strax og Sunna fær
    litinn strax. False ef ekki hægt."""
    if lid not in look_ids():
        return False
    s = status(game, lid)
    if s in ("locked", "poor"):
        return False
    st = state_of(_save_of(game))
    if s == "buy":
        cost = int(entry(lid)["price"])
        game.meta.silver = game.meta.silver - cost
        st["owned"].append(lid)
        events = getattr(game, "events", None)
        if events is not None:
            events.emit("purchase", kind="look", id=lid, cost=cost)
    elif lid not in st["owned"]:
        st["owned"].append(lid)         # opinn launalitur: í eigu frá fyrsta vali
    st["selected"] = lid
    looks.select(getattr(game, "assets", None), lid)
    if hasattr(game, "save"):
        game.save()
    return True


# ── Einingin ──────────────────────────────────────
class Rokkur(HubFeature):
    order = 100
    panel_id = PANEL_ID

    def __init__(self, hub):
        super().__init__(hub)
        self.prop = None
        self.focus = 0
        self._mouse = None
        self._close = None
        self._cache = {}
        self.text_rects = []
        game = self.game
        save = _save_of(game)
        if isinstance(save, dict):
            looks.sync(save, getattr(game, "assets", None))     # Sunna í völdum lit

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
        return has_history(self.save)

    # ── Hlutur ────────────────────────────────────
    def props(self):
        from ..states.hub import HubProp
        self.prop = HubProp(Vector2(SLOTS["rokkur"]["pos"]), PROMPT_KEY,
                            on_use=lambda _p: self.hub.open_panel(PANEL_ID))
        return [self.prop]

    # ── Spjaldið ──────────────────────────────────
    def on_panel_open(self):
        ids = look_ids()
        sel = state_of(self.save)["selected"]
        self.focus = ids.index(sel) if sel in ids else 0
        game = self.game
        self._mouse = tuple(game.input.mouse_pos) if game is not None else None
        self._close_button()

    def on_panel_close(self):
        self._cache.clear()             # Chrome (1280 × 720) og myndir litanna losaðar

    def _close_button(self):
        if self._close is None:
            from ..ui.widgets import CloseButton
            self._close = CloseButton()
        return self._close

    @staticmethod
    def row_rect(i):
        x, y, w, _h = LA["list"]["rect"]
        return pygame.Rect(x + ROW_PAD, y + ROW_TOP + i * ROW_PITCH, w - 2 * ROW_PAD, ROW_H)

    def activate(self, i):
        from ..ui.widgets import UI_SELECT, play_ui
        ids = look_ids()
        if not (0 <= i < len(ids)):
            return False
        lid = ids[i]
        before = status(self.game, lid)
        ok = choose(self.game, lid)
        if ok and before != "buy":
            play_ui(self.game, UI_SELECT)       # kaup spila buy (purchase)
        if not ok:
            self.game.events.emit("purchase_failed", kind="look", id=lid)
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
        n = len(look_ids())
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
            return Chrome(self.game.assets, strings.LOOKS_TEXT["title"], LA["title"],
                          strings.WEAPON_CHEST["hint"], LA["hint"], layout.DIM_ALPHA,
                          glow_color=P25_TITLE_GLOW)
        return self._img("chrome", build)

    def _preview(self, lid, locked):
        def build():
            from ..states.achievements import scaled, silhouette
            img = looks.preview(lid)
            if locked:
                img = silhouette(img, COLORS["line"])
            return scaled(img, PREVIEW_SCALE)
        return self._img(("preview", lid, locked), build)

    def _coin(self):
        def build():
            from ..states.achievements import scaled, trimmed
            return scaled(trimmed(self.game.assets.sprite("silfur")), COIN_SCALE)
        return self._img("coin", build)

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
        draw_panel(surf, LA["list"]["rect"])
        self._close_button().draw(surf, game.assets)
        for i, lid in enumerate(look_ids()):
            self._draw_row(surf, i, lid)

    def _draw_row(self, surf, i, lid):
        from ..ui.widgets import draw_panel
        game = self.game
        rect = self.row_rect(i)
        draw_panel(surf, rect, focused=i == self.focus)
        s = status(game, lid)
        img = self._preview(lid, s == "locked")
        surf.blit(img, img.get_rect(center=(rect.x + PREVIEW_DX, rect.centery)))
        T = strings.LOOKS_TEXT
        self._text(surf, T["names"][lid], (rect.x + NAME_DX, rect.centery), NAME_SIZE,
                   UI["text_dim"] if s == "locked" else UI["text"], "left")
        right = (rect.right - STATUS_DX, rect.centery)
        if s == "selected":
            self._text(surf, strings.WEAPON_CHEST["selected"], right, STATUS_SIZE,
                       COLORS["focus"], "right")
        elif s == "select":
            self._text(surf, strings.WEAPON_CHEST["select"], right, STATUS_SIZE, UI["text"],
                       "right")
        elif s == "locked":
            aid = reward_of(lid)
            name = strings.ACHIEVEMENTS.get(aid, {}).get("name", aid) if aid else ""
            self._text(surf, T["opens"].format(afrek=name), right, OPENS_SIZE,
                       UI["text_dim"], "right")
        else:
            cost = int(entry(lid)["price"])
            self._text(surf, str(cost), (rect.right - PRICE_DX, rect.centery), STATUS_SIZE,
                       UI["text_dim"] if s == "poor" else UI["text"], "right")
            coin = self._coin()
            surf.blit(coin, coin.get_rect(center=(rect.right - COIN_DX, rect.centery)))


FEATURE = Rokkur
