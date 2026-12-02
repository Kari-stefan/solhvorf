"""V43 · Litbrigði Sunnu: litur á húfu og peysu (PLAN-V3.md, V43; aðeins útlit).

Stafavörpun á ALLA ramma Sunnu: `sunna` og öll grid `sunna_*` úr V11 (`anim.FRAMESETS
["sunna"]`: kyrr, ganga, árás, Dash, högg, Blossi og dauði í öllum stefnum; EKKI vopnagridin
`hw_*`). Vörpunin breytir AÐEINS stöfum húfunnar (r → fyrsti litur, R → annar) og peysunnar
(b, B); allir aðrir stafir (hvítu munstrin `w`, andlit, lampi) haldast. Stafirnir og litirnir
koma úr `config.LOOKS` (efnispakkinn `v43_nesti.py`); enginn nýr stafur í `PALETTE`.

- Valinn litur er bundinn við `AssetFactory` leiksins (`SELECTED`, WeakKeyDictionary: nýr
  leikur, próf eða sena byrjar alltaf í `raud` og ekkert lekur milli leikja). Aðeins litir
  aðrir en `raud` eru geymdir, svo krókurinn í `AssetFactory.sprite` kostar eina
  sannleiksprófun á tómri töflu þegar enginn litur er valinn.
- `select(assets, look_id)` / `selected(assets)`; `sync(save_data, assets)` les
  `meta.looks.selected` (baðstofan og byrjun hvers runs kalla á það).
- `variant(name, look_id, flip=False, outline=True)`: mynd rammans í litnum (sama leið og
  `AssetFactory.sprite`: litað grid, 1 px útlína, spegill), eða None ef ramminn er ekki
  Sunnu eða liturinn er `raud`/óþekktur. Myndirnar eru í cache eftir (litur, rammi, spegill,
  útlína), búnar til við fyrstu notkun og aldrei í hverjum ramma. Cache-ið geymir aðeins EINN
  lit í senn (annar litur → það tæmist) og þakið er `cache_max` (35 rammar × 2 × 2 = 140
  myndir, um 160 kB).
- `sprite_hook(assets, name, flip, white, eyes, elite, outline)`: krókurinn sem
  `AssetFactory.sprite` kallar á (bútur samsetningar); None ef ekki á við.
- `remap_grid(grid, look_id)`: hrein vörpun gridsins (prófin).
- `preview(look_id, name="sunna")`: mynd án cache (spjald rokksins geymir sínar sjálft).
- `release()`: tæmir cache-ið.
"""

import weakref

import pygame

from .. import config
from ..config import OUTLINE, PALETTE
from ..sprites import EXTRA_SPRITES, SPRITES
from . import anim

DEFAULT = "raud"
FALLBACK_CACHE_MAX = 140                # ef config.LOOKS er ekki skráð (efnispakkinn ekki hlaðinn)

SELECTED = weakref.WeakKeyDictionary()  # AssetFactory -> litur (aðeins aðrir en raud)
_cache = {}                             # (litur, rammi, spegill, útlína) -> Surface
_names = {"frames": None}
_maps = {}                              # litur -> {stafur: stafur}


def _table():
    return getattr(config, "LOOKS", None) or {}


def look_ids():
    return tuple(_table().get("order", (DEFAULT,)))


def cache_max():
    return int(_table().get("cache_max", FALLBACK_CACHE_MAX))


def frame_names():
    """Allir rammar Sunnu: `sunna` og öll grid í `anim.FRAMESETS["sunna"]` (frozenset)."""
    names = _names["frames"]
    if names is None:
        out = {"sunna"}
        for frames in anim.FRAMESETS.get("sunna", {}).values():
            out.update(frames)
        names = _names["frames"] = frozenset(out)
    return names


def is_sunna(name):
    return name in frame_names()


def mapping(look_id):
    """{stafur: nýr stafur} fyrir litinn (tómt fyrir raud og óþekkta liti)."""
    cached = _maps.get(look_id)
    if cached is not None:
        return cached
    table = _table()
    entry = table.get("looks", {}).get(look_id)
    out = {}
    if entry is not None and look_id != DEFAULT:
        for letters, colors in ((table.get("hat_letters", ("r", "R")), entry["hat"]),
                                (table.get("sweater_letters", ("b", "B")), entry["sweater"])):
            for src, dst in zip(letters, colors):
                if src != dst:
                    out[src] = dst
    _maps[look_id] = out
    return out


def remap_grid(grid, look_id):
    """Gridið með stöfum húfu og peysu varpað í litinn; aðrir stafir óbreyttir."""
    m = mapping(look_id)
    if not m:
        return list(grid)
    return ["".join(m.get(ch, ch) for ch in row) for row in grid]


# ── Valinn litur (per AssetFactory) ───────────────
def selected(assets):
    if assets is None:
        return DEFAULT
    return SELECTED.get(assets, DEFAULT)


def select(assets, look_id):
    """Velur litinn sem leikurinn (assets hans) sýnir; óþekktur litur → raud."""
    if assets is None:
        return DEFAULT
    if look_id in look_ids() and mapping(look_id):
        SELECTED[assets] = look_id
    else:
        SELECTED.pop(assets, None)
    return selected(assets)


def selected_in(save_data):
    """meta.looks.selected vistunarinnar (raud ef vantar eða er rangt)."""
    meta = save_data.get("meta") if isinstance(save_data, dict) else None
    st = meta.get("looks") if isinstance(meta, dict) else None
    sel = st.get("selected") if isinstance(st, dict) else None
    owned = st.get("owned") if isinstance(st, dict) else None
    if not isinstance(sel, str) or sel not in look_ids():
        return DEFAULT
    if isinstance(owned, list) and sel != DEFAULT and sel not in owned:
        return DEFAULT
    return sel


def sync(save_data, assets):
    """Valinn litur úr vistuninni."""
    return select(assets, selected_in(save_data))


def release():
    _cache.clear()


def cache_size():
    return len(_cache)


def cache_bytes():
    """Bæti litbrigðanna í cache (breidd × hæð × bæti á pixil)."""
    return sum(img.get_width() * img.get_height() * img.get_bytesize()
               for img in _cache.values())


# ── Myndirnar ─────────────────────────────────────
def _grid_data(name):
    data = SPRITES.get(name)
    if data is None:
        data = EXTRA_SPRITES[name]
    return data


def _colored(grid, eye_hex):
    eye = pygame.Color(eye_hex)
    eye = (eye.r, eye.g, eye.b)
    surf = pygame.Surface((len(grid[0]), len(grid)), pygame.SRCALPHA)
    surf.fill((0, 0, 0, 0))
    for y, row in enumerate(grid):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            if ch == "*":
                color = eye
            else:
                c = pygame.Color(PALETTE[ch])
                color = (c.r, c.g, c.b)
            surf.set_at((x, y), color)
    return surf


def build(name, look_id, flip=False, outline=True):
    """Ný mynd rammans í litnum (sama leið og AssetFactory.sprite; án cache)."""
    from .assets import AssetFactory
    data = _grid_data(name)
    img = _colored(remap_grid(data["grid"], look_id), data["eye"])
    if outline:
        img = AssetFactory._outlined(img, OUTLINE)
    if flip:
        img = pygame.transform.flip(img, True, False)
    return img


def variant(name, look_id, flip=False, outline=True):
    """Litbrigði ramma Sunnu (í cache), eða None ef ekki á við."""
    if look_id is None or look_id == DEFAULT or name not in frame_names():
        return None
    if not mapping(look_id):
        return None
    key = (look_id, name, bool(flip), bool(outline))
    img = _cache.get(key)
    if img is not None:
        return img
    # Aðeins einn litur í cache í senn (sá sem er notaður); þakið gildir alltaf.
    if len(_cache) >= cache_max() or (_cache and next(iter(_cache))[0] != look_id):
        _cache.clear()
    img = build(name, look_id, flip=flip, outline=outline)
    _cache[key] = img
    return img


def preview(look_id, name="sunna", outline=True):
    """Mynd rammans í litnum án cache (raud: grunnliturinn)."""
    return build(name, look_id if look_id in look_ids() else DEFAULT, outline=outline)


def sprite_hook(assets, name, flip=False, white=False, eyes=False, elite=False, outline=True):
    """Krókurinn í AssetFactory.sprite: litbrigðið þegar leikurinn (assets) hefur valið annan
    lit en raud og ramminn er Sunnu (ekki hvíta né augnamyndin), annars None."""
    if not SELECTED or white or eyes or elite:
        return None
    look = SELECTED.get(assets)
    if look is None:
        return None
    return variant(name, look, flip=flip, outline=outline)
