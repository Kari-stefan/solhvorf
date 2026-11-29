"""V29 · óvættaval og herbergisregla nýju veranna (PLAN-V3.md, V29).

- `modify_stat("fight_pool", pool)` (krókur V21 í `WaveDirector.start`; herbergið er
  `run._fight_room`, sett á undan `director.start`):
  1. Með óvættavali (`variety_on`, V25: minnst eitt lokið run): verur hæðarinnar utan
     úrvals runsins detta úr pool (world/rotation.py; úrvalið er reiknað einu sinni á
     run úr `ctx.seed`, opnum verum gáttarinnar V21 og nýopnuðum verum).
  2. Alltaf: herbergisreglan `cls.can_spawn_in(room, floor)` (Hverafugl: minnst
     `min_cracks` sprungu-tiles í herberginu); vera sem kemst ekki fyrir dettur út.
  Allar aðrar tölur fara óbreyttar í gegn.
- `order = 80` (fast): á undan Skammdegi V26 (`order = 90`), svo Stúfur Skammdegis 3
  bætist við EFTIR valið og detti ekki út.
- `on_floor`: borðinn „Á kreiki: …“ (strings.ROTATION) þegar óvættaval er virkt,
  í löngu borðalengdinni. Hann má mest vera `BANNER_MAX_W` px í borðaletrinu; annars eru
  nöfn tekin aftan af („… o.fl.“, minnst eitt nafn).
- `pause_names`: öll nöfn listans (óstytt) fyrir línuna „Á kreiki í nótt: …“ í pásu
  (states/pause.py; samsetning bylgju 6, ákvörðun V29 A1).

- `draw_floor`: skyrpollar Skyrgáms (`zones` af tegundinni "skyr") á gólfinu, svo
  pollurinn sjáist þar sem hann hægir á (móða svæðisins kemur úr Zone sjálfu).
"""

import pygame

from .. import config, strings
from ..meta.unlocks import gate_of
from ..world import rotation
from ..world.variety import variety_on
from . import Addon

POOL_HOOK = "fight_pool"
BANNER_MAX_W = 648          # breiðari borði liggur á lýsistölunni (ákvörðun V29 A, bylgja 6)
SKYR_KIND = "skyr"          # svæði Skyrgáms (entities/enemies/skyrgamur.py)
SKYR_RIM = config.PALETTE["s"]
SKYR_FILL = config.PALETTE["w"]
SKYR_INNER_PAD = 2          # hvíti kjarninn er 2 px innan við brúnina
SKYR_SHRINK_MS = 600        # pollurinn minnkar síðustu 600 ms
ROTATION_TEXT_DEFAULT = {"banner": "Á kreiki: {names}", "pause": "Á kreiki í nótt: {names}",
                         "sep": ", ", "last": " og ", "more": " o.fl."}


def _classes():
    from ..entities.enemies import ENEMY_CLASSES
    return ENEMY_CLASSES


def room_allows(enemy_id, room, floor):
    """Herbergisreglan: False ef klasinn á `can_spawn_in` og það hafnar herberginu."""
    if room is None or floor is None:
        return True
    cls = _classes().get(enemy_id)
    fn = getattr(cls, "can_spawn_in", None)
    return True if fn is None else bool(fn(room, floor))


def restricted_ids():
    """Verur í einhverju pool sem hafa herbergisreglu (`can_spawn_in`)."""
    classes = _classes()
    out = []
    for pool in config.WAVES["pools"].values():
        for eid in pool:
            if eid not in out and getattr(classes.get(eid), "can_spawn_in", None):
                out.append(eid)
    return tuple(out)


def rotation_text():
    return getattr(strings, "ROTATION", None) or ROTATION_TEXT_DEFAULT


class RotationAddon(Addon):
    order = 80                  # á undan Skammdegi (90): Stúfur bætist við eftir valið

    def __init__(self, run):
        super().__init__(run)
        self._choice = None         # (seed, {hæð: tuple}) úrval runsins
        self._fresh = ()
        self.shown = []             # borðar sem hafa birst í runinu (próf, senur)

    # ── Úrvalið ───────────────────────────────────
    def active(self):
        """True ef óvættaval er virkt í þessu runi (minnst eitt lokið run)."""
        return variety_on(self.run)

    def selection(self):
        """{hæð: tuple af verum} fyrir runið (reiknað einu sinni á seed)."""
        ctx = getattr(self.run, "ctx", None)
        seed = int(getattr(ctx, "seed", 0) or 0)
        if self._choice is None or self._choice[0] != seed:
            gate = gate_of(self.run)
            self._fresh = tuple(gate.fresh("enemy"))
            chosen = rotation.choose(seed, is_open=lambda e: gate.is_open("enemy", e),
                                     fresh=self._fresh, restricted=restricted_ids())
            self._choice = (seed, chosen)
        return self._choice[1]

    def floor_index(self):
        ctx = getattr(self.run, "ctx", None)
        return getattr(ctx, "biome_index", None)

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        self._choice = None
        self.shown = []

    def modify_stat(self, name, value):
        if name != POOL_HOOK or not isinstance(value, dict):
            return value
        run = self.run
        floor_index = self.floor_index()
        pool = value
        if floor_index is not None and self.active():
            chosen = self.selection().get(floor_index)
            floor_pool = config.WAVES["pools"].get(floor_index, {})
            if chosen:
                pool = rotation.apply(pool, chosen, floor_pool)
        room = getattr(run, "_fight_room", None)
        floor = getattr(run, "floor", None)
        if room is not None and floor is not None:
            pool = {e: w for e, w in pool.items() if room_allows(e, room, floor)}
        return pool

    def on_floor(self):
        run = self.run
        if getattr(run, "test_room", False) or not self.active():
            return
        floor_index = self.floor_index()
        chosen = self.selection().get(floor_index)
        if not chosen:
            return
        text = self.banner_for(floor_index)
        hud = getattr(run, "hud", None)
        if text is None or hud is None:
            return
        long_ms = getattr(hud, "long_banner_ms", None)
        hud.banner(text, ms=long_ms() if callable(long_ms) else None)
        self.shown.append(text)

    def draw_floor(self, surf, cam, alpha):
        zones = getattr(self.run, "zones", None)
        if not zones:
            return
        for z in zones:
            if getattr(z, "kind", None) != SKYR_KIND or not z.alive:
                continue
            left = z.ms - z.age_ms
            f = min(1.0, max(0.0, left / SKYR_SHRINK_MS))
            r = max(1, int(round(z.radius * f)))
            c = (round(z.pos.x - cam[0]), round(z.pos.y - cam[1]))
            pygame.draw.circle(surf, SKYR_RIM, c, r)
            if r > SKYR_INNER_PAD:
                pygame.draw.circle(surf, SKYR_FILL, c, r - SKYR_INNER_PAD)

    # ── Borðinn ───────────────────────────────────
    def banner_for(self, floor_index):
        chosen = self.selection().get(floor_index) or ()
        ids = rotation.banner_names(chosen, floor_index, self._fresh)
        names = [strings.ENEMY_NAMES.get(e, e) for e in ids]
        return rotation.banner_text(names, rotation_text(), fits=self._fits())

    def pause_names(self):
        """── V29 A1 (bylgja 6) ── Nöfn borðans óstytt (fyrir pásuna); [] ef óvættaval er
        ekki virkt eða hæðin hefur ekkert úrval."""
        run = self.run
        if getattr(run, "test_room", False) or not self.active():
            return []
        floor_index = self.floor_index()
        chosen = self.selection().get(floor_index)
        if not chosen:
            return []
        ids = rotation.banner_names(chosen, floor_index, self._fresh)
        return [strings.ENEMY_NAMES.get(e, e) for e in ids]

    def _fits(self):
        game = getattr(self.run, "game", None)
        assets = getattr(game, "assets", None)
        if assets is None:
            return None
        from ..ui.layout import HUD
        font = assets.font(HUD["banner"]["size"])
        return lambda text: font.size(text)[0] <= BANNER_MAX_W


ADDON = RotationAddon
