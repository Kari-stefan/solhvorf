"""Titringur stýripinna (v3 · V40, skref 2).

`Rumble(events, input)` hlustar á `player_hit` (0,6 í 180 ms), `boss_phase` (0,8 í
300 ms) og `flare_used` (0,3 í 120 ms) (`config.RUMBLE`), × `input.vibration`, og titrar
AÐEINS með pinna (`input.device == "pad"` og opinn `input.pad`); `Controller.rumble` er í
`try` (core/pad.rumble). `Game` býr hann til (bútur í game.py).
"""

from . import pad as _pad

DEFAULT_RUMBLE = {"player_hit": (0.6, 180), "boss_phase": (0.8, 300), "flare_used": (0.3, 120)}


def table():
    from .. import config
    return getattr(config, "RUMBLE", None) or DEFAULT_RUMBLE


class Rumble:
    def __init__(self, events, inp):
        self.input = inp
        self.events = events
        self.played = []                 # (atburður, styrkur, ms) sem fóru í pinnann
        if events is not None:
            for event in table():
                events.subscribe(event, self._handler(event), owner=self)

    def _handler(self, event):
        def on(**_data):
            return self.trigger(event)
        return on

    def trigger(self, event):
        """Titrar fyrir atburðinn ef pinni er í notkun; True ef kallið fór í pinnann."""
        inp = self.input
        spec = table().get(event)
        if spec is None or inp is None:
            return False
        if getattr(inp, "device", "kbm") != "pad" or getattr(inp, "pad", None) is None:
            return False
        strength, ms = spec
        strength = strength * float(getattr(inp, "vibration", 1.0))
        if strength <= 0:
            return False
        if _pad.rumble(inp.pad, strength, ms):
            self.played.append((event, strength, ms))
            return True
        return False

    def close(self):
        if self.events is not None:
            self.events.unsubscribe_owner(self)
