"""Yfirlög heiðarlega botsins (v3 · V17): rúnaval, búð, atburðir og stafir.

Botinn les spjaldið eins og leikmaður (heiti, tilboð, hvað er hægt að kaupa) og ýtir á sömu
lykla: `pick_1`–`pick_3` (tölurnar), `move_up`/`move_down` og `confirm` (Enter) í búðinni,
`pause` (Esc) til að loka. Hann bíður `overlay_ms` (færnistig) áður en hann velur, eins og
maður sem les spjaldið.

- Rúnaval: forgangstafla (`RUNE_PRIORITY`, vopnið ræður sumu); líf fyrst ef HP ≤ 2.
- Búð Huldukonu: hjarta ef líf vantar, flaska ef lýsi < 60, rún ef silfrið dugar; svo Esc.
- Atburður: fyrsti kostur sem er virkur (skorið fyrst: fyrsti kostur), svo Enter þegar
  niðurstaðan sést.
- Stafir (Rauðskinna): fyrsti stafurinn.
- Pása: Esc. Lokaskjáir (Game over, sigur): ekkert (runið er búið).
- Óþekkt yfirlag (efni síðari bylgna): takki `1`, svo Enter, svo Esc eftir 2 s; talið í
  `unknown_overlay`.
"""

from ..config import FIXED_DT, RUNES

# Rúnir í forgangsröð (godur/medal/byrjandi sama tafla; vopnið hliðrar tveimur)
RUNE_PRIORITY = ("madur", "thurs", "tyr", "kaun", "ar", "ur", "naud", "bjarkan",
                 "aegishjalmur", "logur", "reid", "yr", "iss", "hagall", "sol", "oss",
                 "vegvisir", "fe")
RANGED_FIRST = ("yr",)
LOW_HP_FIRST = ("thurs", "madur", "ar")
RARITY_RANK = {"mighty": 0, "rare": 1, "common": 2}
MERCHANT_OIL_AT = 60.0
END_STATES = ("GameOverState", "VictoryState")
KNOWN = ("RuneChoiceState", "MerchantState", "EventState", "StaveChoiceState", "PauseState")
PICKS = ("pick_1", "pick_2", "pick_3")
STEP_MS = FIXED_DT * 1000.0


def rune_choice(offer, hp, weapon_kind="melee"):
    """Vísir rúnarinnar sem botinn velur úr `offer`."""
    if not offer:
        return 0
    order = list(RUNE_PRIORITY)
    if weapon_kind == "ranged":
        order = list(RANGED_FIRST) + [r for r in order if r not in RANGED_FIRST and r != "tyr"]
        order.append("tyr")
    if hp <= 2:
        order = list(LOW_HP_FIRST) + [r for r in order if r not in LOW_HP_FIRST]
    rank = {r: i for i, r in enumerate(order)}

    def key(i):
        rid = offer[i]
        rarity = RUNES.get(rid, {}).get("rarity", "common")
        return (rank.get(rid, len(order)), RARITY_RANK.get(rarity, 3), i)

    return min(range(len(offer)), key=key)


class OverlayPolicy:
    def __init__(self, bot):
        self.bot = bot
        self.key = None             # yfirlagið sem sést
        self.since = 0              # skref þegar það sást fyrst
        self.done = 0               # aðgerðir á þessu yfirlagi
        self.next_step = 0
        self.unknown = 0            # óþekkt yfirlög (talin einu sinni hvert)
        self.plan = []              # lyklar sem eftir eru (búð)

    def reset(self):
        self.key = None
        self.plan = []

    def _tap(self, *names):
        from .bot import Action
        return Action(self.bot.keys, move=(), aim=None, lmb=False, taps=names)

    def decide(self, snap):
        ov = snap.overlay
        step = snap.step
        if ov.key != self.key:
            self.key = ov.key
            self.since = step
            self.done = 0
            self.plan = []
            wait = self.bot.cfg.get("overlay_ms", 900)
            self.next_step = step + int(round(wait / STEP_MS))
            if ov.name not in KNOWN and ov.name not in END_STATES:
                self.unknown += 1
        if step < self.next_step or ov.name in END_STATES:
            return self._tap()
        name = ov.name
        act = None
        if name == "RuneChoiceState":
            hp = snap.player.hp if snap.player is not None else 6
            act = self._tap(PICKS[min(2, rune_choice(ov.offer, hp, self.bot.profile["kind"]))])
        elif name == "StaveChoiceState":
            act = self._tap(PICKS[0]) if ov.offer else self._tap("pause")
        elif name == "EventState":
            if ov.busy:
                return self._tap()
            if ov.outcome:
                act = self._tap("confirm")
            else:
                first = next((i for i, ok in enumerate(ov.enabled) if ok), None)
                if first is None or first >= len(PICKS):
                    act = self._tap("pause")
                else:
                    act = self._tap(PICKS[first])
        elif name == "MerchantState":
            act = self._merchant(snap)
        elif name == "PauseState":
            act = self._tap("pause")
        else:
            seq = ("pick_1", "confirm", "pause")
            if step - self.since >= int(round(2000 / STEP_MS)) + int(round(
                    self.bot.cfg.get("overlay_ms", 900) / STEP_MS)):
                act = self._tap("pause")
            else:
                act = self._tap(seq[min(self.done, 1)])
        self.done += 1
        self.next_step = step + int(round(400 / STEP_MS))
        return act

    def _merchant(self, snap):
        """Búð: (flask, heart, rune) í röð KINDS; focus með move_up/move_down, Enter kaupir."""
        ov = snap.overlay
        p = snap.player
        kinds = ov.offer
        want = None
        if p is not None:
            if "heart" in kinds and ov.enabled[kinds.index("heart")] and p.hp <= p.max_hp - 2:
                want = kinds.index("heart")
            elif "flask" in kinds and ov.enabled[kinds.index("flask")] \
                    and p.oil < MERCHANT_OIL_AT:
                want = kinds.index("flask")
            elif "rune" in kinds and ov.enabled[kinds.index("rune")]:
                want = kinds.index("rune")
        if want is None or self.done >= 12:
            return self._tap("pause")
        if ov.focus < want:
            return self._tap("move_down")
        if ov.focus > want:
            return self._tap("move_up")
        return self._tap("confirm")


__all__ = ["OverlayPolicy", "RUNE_PRIORITY", "rune_choice"]
