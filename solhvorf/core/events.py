"""EventBus: atburðir í biðröð, afhentir í lok skrefs (kafli 20, „Atburðir á EventBus“).

`emit()` setur atburð í biðröð; `flush()` afhendir þá í þeirri röð sem þeir
voru sendir. Þannig breytist ekkert í miðri uppfærslu (kafli 22, skref 9).
"""

from collections import deque

# Öryggishámark: atburðir sem verða til í afhendingu eru afhentir í sama
# flush, en aldrei fleiri en þetta margir alls (vörn gegn endalausri keðju).
MAX_FLUSH_EVENTS = 10000


class EventBus:
    def __init__(self):
        self._listeners = {}        # event -> [(fn, owner)]
        self._queue = deque()

    def subscribe(self, event, fn, owner=None):
        self._listeners.setdefault(event, []).append((fn, owner))

    def unsubscribe(self, event, fn):
        items = self._listeners.get(event)
        if not items:
            return
        self._listeners[event] = [(f, o) for f, o in items if f != fn]

    def unsubscribe_owner(self, owner):
        if owner is None:
            return
        for event, items in list(self._listeners.items()):
            self._listeners[event] = [(f, o) for f, o in items if o is not owner]

    def listeners(self, event):
        return [f for f, _ in self._listeners.get(event, ())]

    def emit(self, event, **data):
        self._queue.append((event, data))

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
