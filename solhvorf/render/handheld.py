"""Vopn í hendi Sunnu (v3, V11; PLAN-V3.md, pakki V11).

Les aðeins `weapon.weapon_id`, `cfg`, `swing_ms`, `swing_angle`, `aim_angle()`,
`primary_cd_ms` og `secondary_cd_ms`; `combat/weapons.py` breytist ekki.

Hvert vopn á tvö grid í EXTRA_SPRITES (efnispakkinn `v11_sunna`): `hw_<id>_e` (vísar í
austur) og `hw_<id>_ne` (norðaustur). Úr þeim verða átta áttir, 0 = austur og svo
réttsælis á skjá (1 SA, 2 S, 3 SV, 4 V, 5 NV, 6 N, 7 NA), með `pygame.transform.rotate`
í 90° skrefum og `flip`: nákvæmir pixlar, búnir til einu sinni og geymdir í cache (veikur
lykill: grunnmyndin úr AssetFactory, svo nýtt AssetFactory fær nýtt cache).

Gripið er í gridhnitum `_e` (0, h // 2) og `_ne` (0, h − 1); það er sett á handarakkeri
rammans (HAND_ANCHORS, gridhnit 16 × 16 ramma Sunnu; x speglast þegar ramminn er
speglaður). Vopn sem á ekki `hw_<id>_e` og `hw_<id>_ne` er ekki teiknað.

Áttin er sú af átta sem er næst miðun. Í sveiflu (swing_ms 0–120) er hún miðun − arc/2,
miðun og miðun + arc/2 við 0, 40 og 80 ms (miðun sveiflunnar: `swing_angle`); þegar
Sunna snýr til vinstri (look_flip) speglast sveiflan, + arc/2 → − arc/2, svo hún sé alltaf
niðurhögg séð frá henni (ákvörðun D, samsetning bylgju 2). Atgeir:
höndin er tóm meðan `secondary_cd_ms > 0` (atgeirinn er á flugi eftir kast). Slöngva:
áttin skiptir milli k og k + 1 á 60 ms fresti meðan `primary_cd_ms > 0`. Galdrastafur:
oddurinn (`*`) er líka teiknaður á emissive-lagið (Player.draw_emissive).
"""

import math
import weakref

import pygame

from ..sprites import EXTRA_SPRITES, SPRITES

DIRECTIONS = 8
DIR_DEG = 360.0 / DIRECTIONS
FRAME_W = 16                                # breidd ramma Sunnu (gridhnit)
HAND_ANCHORS = {"d": (3, 10), "u": (12, 10), "s": (9, 10)}
SWING_MS = 120                              # sveiflan sést 0–120 ms (SWING_FADE_MS)
SWING_STEPS_MS = (0, 40, 80)                # −arc/2, 0, +arc/2
SLING_FLICK_MS = 60                         # Slöngva: k / k + 1 á 60 ms fresti
EMPTY_AFTER_THROW = frozenset(("atgeir",))  # höndin tóm meðan secondary_cd_ms > 0
TWIRL = frozenset(("slongva",))             # snýst meðan primary_cd_ms > 0
GLOW_TIP = frozenset(("stafur",))           # oddurinn á emissive-lagið
OUTLINED = True                             # vopnið fær 1 px útlínu eins og önnur sprite

_cache = weakref.WeakKeyDictionary()        # grunnmynd `_e` → {k: (mynd, grip)}


def grid_names(weapon_id):
    return f"hw_{weapon_id}_e", f"hw_{weapon_id}_ne"


def _known(name):
    return name in SPRITES or name in EXTRA_SPRITES


def has_grids(weapon_id):
    """True ef bæði grid vopnsins eru til (í SPRITES eða EXTRA_SPRITES)."""
    if not weapon_id:
        return False
    e, ne = grid_names(weapon_id)
    return _known(e) and _known(ne)


def visible(weapon):
    """True ef vopnið er teiknað í hendi Sunnu núna."""
    if weapon is None:
        return False
    wid = getattr(weapon, "weapon_id", None)
    if not has_grids(wid):
        return False
    if wid in EMPTY_AFTER_THROW and getattr(weapon, "secondary_cd_ms", 0.0) > 0:
        return False
    return True


def dir_index(angle_deg):
    """Áttin (0–7) sem er næst horninu (gráður, 0 = austur, y niður)."""
    return int(math.floor(angle_deg / DIR_DEG + 0.5)) % DIRECTIONS


def swing_offset(weapon, flip=False):
    """Hliðrun sveiflunnar frá miðun (gráður): −arc/2, 0 eða +arc/2; None utan sveiflu.
    Ákvörðun D (samsetning bylgju 2): flip (look_flip, Sunna snýr til vinstri) speglar
    sveifluna, +arc/2 → −arc/2, svo hún sé alltaf niðurhögg séð frá Sunnu."""
    ms = getattr(weapon, "swing_ms", None)
    if ms is None or not 0 <= ms < SWING_MS:
        return None
    arc = float(weapon.cfg.get("lmb", {}).get("arc", 0.0))
    step = sum(1 for t in SWING_STEPS_MS if ms >= t) - 1          # 0, 1, 2
    off = (step - 1) * arc / 2.0
    return -off if flip else off


def direction(weapon, flip=False):
    """Átt vopnsins (0–7) eftir miðun, sveiflu og snúningi Slöngvu; flip speglar
    sveifluna (ákvörðun D)."""
    off = swing_offset(weapon, flip)
    if off is not None:
        k = dir_index(weapon.swing_angle + off)
    else:
        k = dir_index(weapon.aim_angle())
    if weapon.weapon_id in TWIRL and weapon.primary_cd_ms > 0:
        k = (k + int(weapon.primary_cd_ms // SLING_FLICK_MS) % 2) % DIRECTIONS
    return k


def anchor(look, flip):
    """Handarakkeri (gridhnit í 16 × 16 ramma) fyrir stefnuna; x speglast."""
    ax, ay = HAND_ANCHORS.get(look, HAND_ANCHORS["d"])
    if flip:
        ax = FRAME_W - 1 - ax
    return ax, ay


# ── Átta áttir úr tveimur gridum ──────────────────
def _rot_ccw(img, grip):
    """90° rangsælis á skjá: (x, y) → (y, w − 1 − x)."""
    w = img.get_width()
    return pygame.transform.rotate(img, 90), (grip[1], w - 1 - grip[0])


def _rot_cw(img, grip):
    """90° réttsælis á skjá: (x, y) → (h − 1 − y, x)."""
    h = img.get_height()
    return pygame.transform.rotate(img, -90), (h - 1 - grip[1], grip[0])


def _flip_x(img, grip):
    return pygame.transform.flip(img, True, False), (img.get_width() - 1 - grip[0], grip[1])


def _build(e, ne, k, pad):
    """(mynd, grip) áttar k úr myndunum e og ne (grip í myndhnitum; pad = 1 með útlínu)."""
    ge = (pad, pad + (e.get_height() - 2 * pad) // 2)   # gridhnit (0, h // 2)
    gne = (pad, ne.get_height() - pad - 1)              # gridhnit (0, h − 1)
    if k == 0:
        return e, ge
    if k == 7:
        return ne, gne
    if k == 1:
        return _rot_cw(ne, gne)
    if k == 2:
        return _rot_cw(e, ge)
    if k == 3:
        return _flip_x(*_rot_cw(ne, gne))
    if k == 4:
        return _flip_x(e, ge)
    if k == 5:
        return _flip_x(ne, gne)
    return _rot_ccw(e, ge)                          # k == 6


def image(assets, weapon_id, k, eyes=False):
    """(mynd, (gx, gy)) vopnsins í átt k; gripið í myndhnitum. eyes=True: aðeins `*`."""
    e_name, ne_name = grid_names(weapon_id)
    e = assets.sprite(e_name, eyes=eyes, outline=OUTLINED)
    per = _cache.get(e)
    if per is None:
        per = {}
        _cache[e] = per
    hit = per.get(k)
    if hit is None:
        ne = assets.sprite(ne_name, eyes=eyes, outline=OUTLINED)
        hit = _build(e, ne, k % DIRECTIONS, 1 if OUTLINED else 0)
        per[k] = hit
    return hit


def placed(assets, weapon, look, flip, left, top, dx=0, dy=0, eyes=False):
    """(mynd, (x, y)) vopnsins á skjánum, eða None ef það er ekki teiknað. (left, top) er
    efra vinstra horn óbreyttrar rammamyndar (með útlínu), (dx, dy) hliðrun stöðunnar."""
    if not visible(weapon):
        return None
    img, (gx, gy) = image(assets, weapon.weapon_id, direction(weapon, flip), eyes=eyes)
    ax, ay = anchor(look, flip)
    hx = left + 1 + ax + dx
    hy = top + 1 + ay + dy
    return img, (hx - gx, hy - gy)


def glows(weapon):
    return weapon is not None and getattr(weapon, "weapon_id", None) in GLOW_TIP


def cache_size():
    return sum(len(v) for v in list(_cache.values()))
