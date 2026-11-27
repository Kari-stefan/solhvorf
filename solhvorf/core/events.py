"""EventBus: atburðir í biðröð, afhentir í lok skrefs (kafli 20, „Atburðir á EventBus“).

`emit()` setur atburð í biðröð; `flush()` afhendir þá í þeirri röð sem þeir
voru sendir. Þannig breytist ekkert í miðri uppfærslu (kafli 22, skref 9).

v3 · V02: `scope()` skilar `EventScope`. Meðan hann er opinn skráir `subscribe()` hverja
færslu (event, fn, owner) sem hefur eiganda (owner ekki None) í hann, og `close()`
fjarlægir nákvæmlega þær færslur (sjálfa færsluna: auðkenni fn og owner); aðrar standa.
Scopes má hreiðra, og `close()` tvisvar gerir ekkert. RunState opnar scope í `enter` og
lokar honum í `exit`, svo ekkert sem gerðist áskrifandi í runinu (Bossar, viðbætur, HUD,
…; allt í leiknum gerist áskrifandi með owner) heldur því á lífi eftir það. Áskrift án
eiganda er víðvær: hún stendur þar til unsubscribe (t.d. upptaka atburða í prófum sem
á líka að sjá run_ended frá Game over eftir að runið er farið).

v3 · V18: `recent` geymir síðustu RECENT_EVENTS atburði sem voru sendir, sem
`(heiti, tuple(sorted(lyklar)))`: heiti og lyklar, aldrei gildi (villuskýrslan,
core/crash.py). Röð og afhending breytast ekki.
"""

from collections import deque

# Öryggishámark: atburðir sem verða til í afhendingu eru afhentir í sama
# flush, en aldrei fleiri en þetta margir alls (vörn gegn endalausri keðju).
MAX_FLUSH_EVENTS = 10000
RECENT_EVENTS = 64              # v3 · V18: EventBus.recent (síðustu atburðir í villuskýrslu)


class EventScope:
    """Áskriftir sem urðu til meðan scope-ið var opið (v3 · V02)."""

    def __init__(self, bus):
        self._bus = bus
        self._entries = []          # [(event, færsla)]; færslan er (fn, owner) í bus
        self.closed = False

    def _record(self, event, entry):
        self._entries.append((event, entry))

    def __len__(self):
        return len(self._entries)

    def close(self):
        """Fjarlægir nákvæmlega færslurnar sem urðu til í scope-inu (færslan sjálf, þ.e.
        auðkenni fn og owner þeirrar áskriftar); aðrar áskriftir standa, líka eldri
        áskrift með sama falli. Í annað sinn: ekkert."""
        if self.closed:
            return
        self.closed = True
        bus = self._bus
        bus._close_scope(self)
        entries, self._entries = self._entries, []
        for event, entry in entries:
            bus._remove_entry(event, entry)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False


class EventBus:
    def __init__(self):
        self._listeners = {}        # event -> [(fn, owner)]
        self._queue = deque()
        self._scopes = []           # opnir EventScope (v3 · V02)
        # v3 · V18: (heiti, lyklar) síðustu atburða; engin gildi
        self.recent = deque(maxlen=RECENT_EVENTS)

    def subscribe(self, event, fn, owner=None):
        entry = (fn, owner)
        self._listeners.setdefault(event, []).append(entry)
        if owner is not None:           # v3 · V02: aðeins áskriftir með eiganda í scope
            for scope in self._scopes:
                scope._record(event, entry)

    def unsubscribe(self, event, fn):
        items = self._listeners.get(event)
        if not items:
            return
        self._listeners[event] = [it for it in items if it[0] != fn]

    def unsubscribe_owner(self, owner):
        if owner is None:
            return
        for event, items in list(self._listeners.items()):
            self._listeners[event] = [it for it in items if it[1] is not owner]

    def listeners(self, event):
        return [f for f, _ in self._listeners.get(event, ())]

    def listener_count(self):
        """Fjöldi áskrifta alls (allir atburðir; v3 · V02)."""
        return sum(len(items) for items in self._listeners.values())

    # ── Scopes (v3 · V02) ─────────────────────────
    def scope(self):
        """Nýr opinn EventScope: áskriftir með eiganda héðan í frá skráðar í hann þar
        til close()."""
        scope = EventScope(self)
        self._scopes.append(scope)
        return scope

    def _close_scope(self, scope):
        self._scopes = [s for s in self._scopes if s is not scope]

    def _remove_entry(self, event, entry):
        """Fjarlægir færsluna (sama hlut) úr áskriftum atburðarins, ef hún er enn þar.
        unsubscribe og unsubscribe_owner halda færslunum sem eftir standa óbreyttum."""
        items = self._listeners.get(event)
        if not items:
            return
        for i, item in enumerate(items):
            if item is entry:
                self._listeners[event] = items[:i] + items[i + 1:]
                return

    def emit(self, event, **data):
        self._queue.append((event, data))
        self.recent.append((event, tuple(sorted(data))))     # v3 · V18: lyklar, ekki gildi

    @property
    def pending(self):
        return len(self._queue)

    def flush(self):
        """Afhendir alla atburði í biðröð; skilar fjölda afhentra atburða."""
        delivered = 0
        queue = self._queue
        while queue and delivered < MAX_FLUSH_EVENTS:
            event, data = queue.popleft()
            delivered += 1
            for fn, _ in list(self._listeners.get(event, ())):
                fn(**data)
        if queue:
            queue.clear()           # keðjan var of löng: afganginum er hent
        return delivered

    def clear(self):
        self._queue.clear()
