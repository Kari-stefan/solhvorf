"""V23 · Rúnir og bandrúnir: viðbótin sem kallar á tímaháðar rúnir (PLAN-V3.md, V23).

Rúnir með `tick(dt)` (Jór, Vend, Gandreið, Sólbruni, Skelfir) eru kallaðar héðan í
`update` (sköluð dt; ekki í hit stop, pásu né yfirlögum), ekki af run.py. Rúnir með
`on_floor(world)` (Skelfir, Miðnætursól) fá krókinn í byrjun hverrar hæðar, á eftir
nýju CollisionSystem og lampanum. Viðbótin teiknar ekkert og bætir engum ljósum við.
"""

from . import Addon


class RuneHooks(Addon):
    order = 100

    def __init__(self, run):
        super().__init__(run)
        self._key = None                # (id(listans), fjöldi rúna) sem _tickers á við
        self._tickers = ()

    def _runes(self):
        ctx = getattr(self.run, "ctx", None)
        manager = getattr(ctx, "rune_manager", None)
        return manager.runes if manager is not None else ()

    def _refresh(self, runes):
        key = (id(runes), len(runes))
        if key != self._key:
            self._key = key
            self._tickers = tuple(r.tick for r in runes
                                  if callable(getattr(r, "tick", None)))
        return self._tickers

    def update(self, dt):
        for tick in self._refresh(self._runes()):
            tick(dt)

    def on_floor(self):
        for rune in list(self._runes()):
            hook = getattr(rune, "on_floor", None)
            if callable(hook):
                hook(self.run)


ADDON = RuneHooks
