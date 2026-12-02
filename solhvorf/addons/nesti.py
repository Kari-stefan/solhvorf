"""V43 · Nesti Ömmu í runinu (PLAN-V3.md, V43): áhrif nestisins sem var keypt í baðstofunni.

`on_enter` les og tæmir `meta.nesti` (og `meta.nesti_rune`) og vistar strax: nestið er notað
í byrjun runsins hvernig sem það fer (líka eftir dauða), mest eitt per run. Ekkert nesti í
malnum (tóm vistun, `--smoke`, `--play`): viðbótin gerir ekkert, hlustar á ekkert og runið er
eins og án hennar. Ekkert slembi hér (rúnin var valin við kaupin), aldrei `run.rng`.

- Lýsisflaska: hlustar á `oil_changed`; þegar lýsið fer fyrst undir `oil_below` (20) fær
  lampinn `oil_gain` (40) einu sinni (`lantern.gain(40, "nesti")`; klemmt við `max_oil`,
  líka 120, V39).
- Kleinur: fyrsta högg runsins (`player_hit`) er endurgoldið eins og Rosahringur gerir
  (`addons/staves.py`): lífin koma aftur þegar atburðurinn er afhentur. Banahögg: krókur á
  `player.guard_hook` (á eftir krók vopnsins, t.d. Fótbít) ver höggið sem myndi drepa og
  Sunna fær i-frames eins og eftir högg. Fórnir og fall Nykursins (`player.pay_hp`) eru ekki
  högg og nota ekki kleinurnar.
- Vasapeningar: `ctx.silver += 30` og `silver_changed`.
- Rúnakefli: `run.take_rune(meta.nesti_rune)`.
- Rauðskinnublað: `staves.drop_page(pos)` við Sunnu í byrjunarherbergi fyrstu hæðarinnar
  (í `on_floor`, á eftir `on_floor` galdrastafanna sem hreinsar blöð hæðarinnar).

Liturinn á húfu og peysu Sunnu (`render/looks.py`) er líka lesinn úr vistuninni hér, í
byrjun hvers runs.
"""

from .. import config
from ..config import PLAYER
from ..render import looks
from . import Addon

NESTI_IDS = ("lysisflaska", "kleinur", "vasapeningar", "runakefli", "raudskinnublad")


def _cfg():
    return getattr(config, "NESTI", None) or {}


class NestiAddon(Addon):
    order = 90                          # á eftir galdrastöfunum (72): blaðið lifir on_floor þeirra

    def __init__(self, run):
        super().__init__(run)
        self.kind = None                # nestið í þessu runi (eða None)
        self.rune = None
        self.flask_used = False
        self.kleinur_ready = False
        self.kleinur_used = False
        self.page_pending = False
        self.page = None
        self._guard_player = None
        self._inner_guard = None
        self._guard_fn = self._guard    # sami hlutur alltaf (borið saman með `is`)

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        run = self.run
        game = run.game
        save = getattr(game, "save_data", None) if game is not None else None
        if isinstance(save, dict):
            looks.sync(save, getattr(game, "assets", None))
        if game is None or run.test_room or not isinstance(save, dict):
            return
        meta = save.get("meta")
        if not isinstance(meta, dict):
            return
        nid = meta.get("nesti")
        rune = meta.get("nesti_rune")
        if nid is None and rune is None:
            return
        meta["nesti"] = None            # lesið og tæmt í byrjun runs, vistað strax
        meta["nesti_rune"] = None
        if hasattr(game, "save"):
            game.save()
        if nid not in NESTI_IDS:
            return
        self.kind = nid
        self._apply(nid, rune)

    def _apply(self, nid, rune):
        run = self.run
        cfg = _cfg()
        bus = run.bus
        if nid == "lysisflaska":
            if bus is not None:
                bus.subscribe("oil_changed", self._on_oil_changed, owner=self)
            self._check_oil()
        elif nid == "kleinur":
            self.kleinur_ready = True
            if bus is not None:
                bus.subscribe("player_hit", self._on_player_hit, owner=self)
            self._wrap_guard()
        elif nid == "vasapeningar":
            ctx = run.ctx
            ctx.silver += int(cfg.get("start_silver", 30))
            run._emit("silver_changed", silver=ctx.silver)
        elif nid == "runakefli":
            if rune in config.RUNES and not run.ctx.rune_manager.has(rune):
                self.rune = rune
                run.take_rune(rune)
        elif nid == "raudskinnublad":
            self.page_pending = True

    def on_floor(self):
        if not self.page_pending:
            return
        self.page_pending = False
        run = self.run
        staves = run.addons.get("staves") if run.addons is not None else None
        player = run.player
        if staves is None or player is None or not hasattr(staves, "drop_page"):
            return
        self.page = staves.drop_page(player.pos)

    def on_exit(self):
        bus = self.run.bus
        if bus is not None:
            bus.unsubscribe_owner(self)
        self._unwrap_guard()

    # ── Lýsisflaska ───────────────────────────────
    def _check_oil(self):
        if self.flask_used:
            return
        player = self.run.player
        if player is None or player.dead:
            return
        lantern = player.lantern
        if lantern.oil < float(_cfg().get("oil_below", 20)):
            self.flask_used = True
            lantern.gain(float(_cfg().get("oil_gain", 40)), "nesti")

    def _on_oil_changed(self, **_):
        self._check_oil()

    # ── Kleinur ───────────────────────────────────
    def _on_player_hit(self, amount=0, **_):
        if not self.kleinur_ready:
            return
        player = self.run.player
        if player is None or player.dead or amount <= 0:
            return
        self.kleinur_ready = False
        self.kleinur_used = True
        player.heal(int(amount))

    def _wrap_guard(self):
        player = self.run.player
        if player is None or not hasattr(player, "guard_hook"):
            return
        hook = player.guard_hook
        if hook is self._guard_fn:
            return
        self._inner_guard = hook
        self._guard_player = player
        player.guard_hook = self._guard_fn

    def _unwrap_guard(self):
        player = self._guard_player
        if player is not None and getattr(player, "guard_hook", None) is self._guard_fn:
            player.guard_hook = self._inner_guard
        self._guard_player = None
        self._inner_guard = None

    def _guard(self, player, amount, source):
        """guard_hook: krókur vopnsins fyrst; svo kleinurnar ef höggið myndi drepa."""
        inner = self._inner_guard
        if inner is not None and inner(player, amount, source):
            return True
        if (self.kleinur_ready and player is self.run.player and not player.dead
                and amount >= player.hp):
            self.kleinur_ready = False
            self.kleinur_used = True
            ms = float(PLAYER["iframes_ms"])
            player.iframes_ms = max(player.iframes_ms, ms)
            player.hurt_ms = max(player.hurt_ms, ms)
            return True
        return False


ADDON = NestiAddon
