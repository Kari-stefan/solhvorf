"""Elite-afbrigði (v3 · V25): borði reglunnar og fylgdarmennirnir.

- `doors_locked` í Elite-herbergi: `run.hud.banner(texti)` úr strings.ELITE_VARIANTS
  (afbrigðið sem bardaginn spawnaði, `ctx.fight_elite`), í löngu borðalengdinni
  (`hud.long_banner_ms()`, eins og aðrir borðar viðbóta).
- `enemy_killed` með elite=True: borðinn hverfur strax hafi hann ekki runnið út
  (`hud.banner_text = None` ef textinn er borði afbrigðisins), svo hreinsun herbergisins
  sýnir aldrei borða Elite, óháð tímasetningu.
- `room_cleared`: allir fylgdarmenn (ctx.escorts) hverfa án herfangs (V02: `alive =
  False`, ekkert enemy_killed) og borðinn fer ef hann stendur enn.
- `on_floor`: ctx.escorts tæmist (verur fyrri hæðar eru farnar).

Teiknar ekkert (viðvörun Drauga Móra sem rísa er teiknuð af Móra sjálfum).
"""

from .. import strings
from ..entities.enemies.v25_elites import dismiss_escorts
from . import Addon

ELITE_ROOM = "elite"


def banner_text(variant_id):
    """Borði afbrigðisins (strings.ELITE_VARIANTS), eða None."""
    entry = getattr(strings, "ELITE_VARIANTS", {}).get(variant_id) if variant_id else None
    return entry.get("banner") if entry else None


class EliteBannerAddon(Addon):
    order = 74

    def __init__(self, run):
        super().__init__(run)
        self.banner = None              # texti borðans sem þessi viðbót setti (eða None)
        self.shown = []                 # borðar sem hafa birst í runinu (próf, senur)

    # ── Krókar ────────────────────────────────────
    def on_enter(self):
        bus = self.run.bus
        if bus is None:
            return
        bus.subscribe("doors_locked", self._on_doors_locked, owner=self)
        bus.subscribe("enemy_killed", self._on_enemy_killed, owner=self)
        bus.subscribe("room_cleared", self._on_room_cleared, owner=self)

    def on_exit(self):
        bus = self.run.bus
        if bus is not None:
            bus.unsubscribe_owner(self)

    def on_floor(self):
        self.banner = None
        ctx = getattr(self.run, "ctx", None)
        if ctx is not None:
            ctx.escorts = []

    # ── Atburðir ──────────────────────────────────
    def _room(self, index):
        floor = getattr(self.run, "floor", None)
        for room in getattr(floor, "rooms", ()) or ():
            if room.index == index:
                return room
        return None

    def _on_doors_locked(self, index=None, **_):
        run = self.run
        room = self._room(index)
        if room is None or room.type != ELITE_ROOM or run.hud is None:
            return
        text = banner_text(getattr(run.ctx, "fight_elite", None))
        if text is None:
            return
        hud = run.hud
        long_ms = getattr(hud, "long_banner_ms", None)
        hud.banner(text, ms=long_ms() if callable(long_ms) else None)
        self.banner = text
        self.shown.append(text)

    def _clear_banner(self):
        hud = self.run.hud
        if self.banner is not None and hud is not None and hud.banner_text == self.banner:
            hud.banner_text = None
            hud.banner_ms = 0.0
        self.banner = None

    def _on_enemy_killed(self, elite=False, **_):
        if elite:
            self._clear_banner()

    def _on_room_cleared(self, **_):
        dismiss_escorts(self.run)
        self._clear_banner()


ADDON = EliteBannerAddon
