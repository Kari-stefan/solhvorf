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

v3 · V28: `WEAPON_PROFILES` (öll sjö vopn; bot.py les prófílana héðan) og `WeaponTactics`
(Rimmugýgur heldur LMB 520 / 120 ms, Bogi dregur 700 ms eða skýtur stutt og hörfar og leitar
línu framhjá logandi eldstæði, Fótbítur ber af sér þegar hætta verður virk innan 200 ms).
"""

import math

from ..config import FIXED_DT, RUNES
from .perception import hits

# ══ V28 · vopnaprófílar botsins (bot.py les þá: PROFILES = policy.WEAPON_PROFILES) ══
# Fjarlægð (lo, hi) í px frá miðju skotmarks og sérárás; vopnin fjögur orðrétt eins og í
# bot.py (V17), nýju þrjú með reglum sínum (WeaponTactics neðst).
WEAPON_PROFILES = {
    "atgeir": {"kind": "melee", "lo": 22.0, "hi": 28.0, "rmb": "throw", "dash_gap": False},
    "sax": {"kind": "melee", "lo": 10.0, "hi": 20.0, "rmb": "knives", "dash_gap": True},
    "slongva": {"kind": "ranged", "lo": 110.0, "hi": 170.0, "rmb": "ember",
                "dash_gap": False},
    "stafur": {"kind": "melee", "lo": 28.0, "hi": 34.0, "rmb": "arrow", "dash_gap": False},
    # Rimmugýgur: 20–28 px; LMB haldið hold_ms þegar ≥ cluster_n verur eru innan
    # cluster_px (Hringhögg), annars tap_ms; Skrið aðeins á svelli.
    "rimmugygur": {"kind": "melee", "lo": 20.0, "hi": 28.0, "rmb": "skrid", "dash_gap": False,
                   "hold_ms": 520.0, "tap_ms": 120.0, "cluster_n": 2, "cluster_px": 38.0,
                   "slide_min_px": 40.0, "slide_max_px": 150.0},
    # Bogi: 120–200 px; dregur draw_ms nema vera sé innan close_px (stutt skot og hörfar);
    # skýtur helst framhjá logandi eldstæði (lane_px frá línunni, sjá _bow_lane).
    "bogi": {"kind": "ranged", "lo": 120.0, "hi": 200.0, "rmb": "volley", "dash_gap": False,
             "draw_ms": 700.0, "short_ms": 60.0, "close_px": 60.0, "lane_px": 16.0,
             "lane_seek_px": 90.0, "volley_n": 2, "volley_px": 150.0,
             # v3-b9: verur QUICK_SHOT (Hverafugl, uppi 1,2 s) skotnar af stuttu færi
             # (quick_lo–quick_hi px), og þegar enginn sést bíður botinn á varðstað sem sér
             # sprungurnar (bot._quick_watch)
             "quick_lo": 28.0, "quick_hi": 48.0},
    # Fótbítur: ≤ 24 px; RMB (Bera af sér) þegar hætta verður virk innan parry_s.
    "fotbitur": {"kind": "melee", "lo": 12.0, "hi": 24.0, "rmb": "parry", "dash_gap": False,
                 "parry_s": 0.2, "parry_near_px": 40.0},
}
OIL_RESERVE = 15.0                  # sama varasjóður og bot.OIL_RESERVE
# v3-b6: verur sem eru aðeins stutt í færi (Hverafugl er uppi í um 1,2 s): Bogi skýtur
# strax (short_ms) í stað þess að draga að fullu (draw_ms 700 + viðbragð byrjanda 450 ms)
QUICK_SHOT = ("hverafugl",)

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


# ══ V28 · tækni nýju vopnanna (bot.py kallar á adjust í lok _think) ══
def _dist(ax, ay, bx, by):
    return math.hypot(ax - bx, ay - by)


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 <= 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + dx * t), py - (ay + dy * t))


def threat_eta(t, px, py, near_px=40.0):
    """s þar til hættan nær Sunnu (px, py): t_left, en skot/hleðsla sem þegar er virk
    (t_left 0, form segment) fær tímann fjarlægð / hraði, og hleðsla án hraða 0 ef hún
    er innan near_px, annars óendanlegt."""
    if t.t_left > 0.0 or t.shape != "segment":
        return t.t_left
    d = _dist(t.a[0], t.a[1], px, py)
    if t.speed > 0.0:
        return d / t.speed
    return 0.0 if d <= near_px else float("inf")


class WeaponTactics:
    """Reglur vopnanna sem slá eða skjóta á slepptu og verja (V28). `adjust(snap, tgt,
    targets, threats, act)` breytir Action botsins (lmb, rmb, aim, move, taps) og skilar
    henni. Vopn án reglna: óbreytt. Tími úr snap.time_s (skref), ekkert slembi."""

    def __init__(self, bot):
        self.bot = bot
        self.weapon = getattr(bot, "weapon", None)
        self.profile = WEAPON_PROFILES.get(self.weapon, {})
        self.hold_start = None      # time_s þegar LMB fór niður (None = ekki haldið)
        self.hold_ms = 0.0
        self.parries = 0            # RMB Fótbíts (próf)

    def adjust(self, snap, tgt, targets, threats, act):
        p = snap.player if snap is not None else None
        if p is None or p.dead:
            self.hold_start = None
            return act
        w = self.weapon
        if w == "rimmugygur":
            self._axe(snap, tgt, targets, act)
        elif w == "bogi":
            self._bow(snap, tgt, targets, threats, act)
        elif w == "fotbitur":
            self._parry(snap, threats, act)
        return act

    # ── Hald (sameiginlegt) ──
    def _held(self, snap, act):
        """True ef LMB er haldið og haldi er ekki lokið (act.lmb sett); False þegar sleppt."""
        if self.hold_start is None:
            return False
        if (snap.time_s - self.hold_start) * 1000.0 >= self.hold_ms - 1e-6:
            self.hold_start = None
            act.lmb = False
            return False
        act.lmb = True
        return True

    def _begin_hold(self, snap, act, ms):
        self.hold_start = snap.time_s
        self.hold_ms = float(ms)
        act.lmb = True

    # ── Rimmugýgur ──
    def _axe(self, snap, tgt, targets, act):
        prof = self.profile
        p = snap.player
        if self._held(snap, act):
            return
        if act.lmb and p.primary_cd_ms <= 0:
            near = sum(1 for o in targets
                       if _dist(o.x, o.y, p.x, p.y) <= prof["cluster_px"] + o.radius)
            self._begin_hold(snap, act, prof["hold_ms"] if near >= prof["cluster_n"]
                             else prof["tap_ms"])
            return
        act.lmb = False
        if (tgt is not None and p.on_ice and p.secondary_cd_ms <= 0
                and p.oil >= p.special_cost + OIL_RESERVE):
            d = _dist(tgt.x, tgt.y, p.x, p.y)
            if prof["slide_min_px"] <= d <= prof["slide_max_px"]:
                act.rmb = True
                act.aim = (tgt.x, tgt.y)

    # ── Bogi ──
    def _bow(self, snap, tgt, targets, threats, act):
        prof = self.profile
        p = snap.player
        close = any(_dist(o.x, o.y, p.x, p.y) <= prof["close_px"] + o.radius for o in targets)
        if self.hold_start is not None and close and self.hold_ms > prof["short_ms"]:
            self.hold_ms = prof["short_ms"]             # vera nálgast: sleppt strax
        if self._held(snap, act):
            if not close and not threats:
                self._bow_lane(snap, tgt, act)
            return
        if act.lmb and p.primary_cd_ms <= 0:
            quick = close or getattr(tgt, "kind", None) in QUICK_SHOT
            self._begin_hold(snap, act, prof["short_ms"] if quick else prof["draw_ms"])
            return
        act.lmb = False
        if (tgt is not None and p.secondary_cd_ms <= 0
                and p.oil >= p.special_cost + OIL_RESERVE):
            n = sum(1 for o in targets
                    if _dist(o.x, o.y, p.x, p.y) <= prof["volley_px"])
            if n >= prof["volley_n"] or getattr(tgt, "loot", False):
                act.rmb = True
                act.aim = (tgt.x, tgt.y)

    def lit_brazier_on_line(self, snap, tx, ty):
        """Logandi eldstæði innan lane_px frá línunni Sunna → (tx, ty), eða None."""
        p = snap.player
        lane = self.profile.get("lane_px", 16.0)
        for b in snap.props:
            if b.kind == "brazier" and b.lit and _seg_dist(b.x, b.y, p.x, p.y, tx, ty) <= lane:
                return b
        return None

    def _bow_lane(self, snap, tgt, act):
        """Meðan dregið er: færir Sunnu þannig að logandi eldstæði sé á milli hennar og
        skotmarksins (Glóðarör), ef slíkt eldstæði er nálægt."""
        if tgt is None or self.lit_brazier_on_line(snap, tgt.x, tgt.y) is not None:
            return
        p = snap.player
        best = None
        for b in snap.props:
            if b.kind != "brazier" or not b.lit:
                continue
            bx, by = b.x - tgt.x, b.y - tgt.y
            L = math.hypot(bx, by) or 1.0
            gx, gy = b.x + bx / L * 24.0, b.y + by / L * 24.0
            d = _dist(gx, gy, p.x, p.y)
            if d <= self.profile["lane_seek_px"] and (best is None or d < best[0]):
                best = (d, gx, gy)
        if best is None or best[0] < 4.0:
            return
        _, gx, gy = best
        moves = getattr(self.bot, "_moves", None)
        if moves is not None:
            act.move = tuple(moves(((gx - p.x) / best[0], (gy - p.y) / best[0])))

    # ── Fótbítur ──
    def _parry(self, snap, threats, act):
        prof = self.profile
        p = snap.player
        if p.secondary_cd_ms > 0 or p.oil < p.special_cost:
            return
        for t in threats:
            if t.soft or t.damage <= 0:
                continue
            if not hits(t, p.x, p.y, p.radius + 3.0):
                continue
            if threat_eta(t, p.x, p.y, prof["parry_near_px"]) <= prof["parry_s"] + 1e-9:
                act.rmb = True
                if t.shape != "ring":
                    act.taps = tuple(k for k in act.taps if k != "dash")
                self.parries += 1
                return


__all__ = ["OverlayPolicy", "RUNE_PRIORITY", "WEAPON_PROFILES", "WeaponTactics",
           "rune_choice", "threat_eta"]
