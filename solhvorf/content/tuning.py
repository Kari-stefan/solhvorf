"""Slóðir, tegundir, uppruni og reg.tune (v3 · V47; PLAN-V3.md, V47).

Rökfræðin sem `Registry.tune` þarf, í efnisskránni svo leikurinn flytji `solhvorf.sim`
aldrei inn (V17). `solhvorf/sim/overrides.py` flytur allt þetta inn héðan (eitt eintak).

Slóð vísar í lauf í dict í `solhvorf.config` (líka töflu sem efnisskráin skrifaði í):
`"TAFLA.lykill.undirlykill"`, t.d. `"LAMP.drain_per_s"`, `"WEAPONS.bogi.lmb.damage"`,
`"SKAMMDEGI.levels.4.mul"`. Liður sem er heiltala í töflunni eða sæti í lista er skrifaður
með tölustöfum.

- `apply(spec, root=None)` -> undo: óþekkt slóð er `KeyError` með slóðinni; gildi af annarri
  tegund er `TypeError`; dict er aldrei skrifað yfir í heilu lagi. Ekkert er skrifað ef
  eitthvað kastar. `restore(undo)` skilar gömlu gildunum.
- `origin(slóð, reg=None, root=None) -> "v2" | "v<nn>"`: pakkinn sem skráði gildið.
- `tune(reg, slóð, gildi, ástæða)`: `ValueError("S7: tala úr v2 breytist ekki eftir bot")`
  fyrir slóð úr v2, annars eins og `apply`, og skráð í `reg.tunes`.

Flytur aðeins inn staðalsafnið (og `solhvorf.config` letilega): hvorki pygame né sim.
"""

V2 = "v2"
S7_MESSAGE = "S7: tala úr v2 breytist ekki eftir bot"

# Tegund skráningar í reg.entries -> tafla í config sem hún á lykilinn í
ENTRY_TABLES = {"enemy": ("ENEMIES",), "weapon": ("WEAPONS",),
                "rune": ("RUNES", "RUNE_GLYPHS"), "boss": ("BOSSES",)}

_MISSING = object()


# ── Slóðir ────────────────────────────────────────
def _config():
    from .. import config
    return config


def split_path(path):
    """"A.b.c" -> ("A", "b", "c"); tuple/listi óbreytt (sem tuple af strengjum)."""
    if isinstance(path, (tuple, list)):
        parts = tuple(str(p) for p in path)
    elif isinstance(path, str):
        parts = tuple(path.split("."))
    else:
        raise KeyError(f"slóð verður að vera strengur, fékk {path!r}")
    if len(parts) < 2 or not all(parts):
        raise KeyError(f"slóð verður að vera TAFLA.lykill[.undirlykill…], fékk {path!r}")
    return parts


def path_str(path):
    return ".".join(str(p) for p in path) if isinstance(path, (tuple, list)) else str(path)


def _child_key(container, seg):
    """Lykill/sæti `seg` (strengur) í container, eða _MISSING."""
    if isinstance(container, dict):
        if seg in container:
            return seg
        try:
            n = int(seg)
        except ValueError:
            return _MISSING
        return n if n in container else _MISSING
    if isinstance(container, (list, tuple)):
        try:
            n = int(seg)
        except ValueError:
            return _MISSING
        return n if -len(container) <= n < len(container) else _MISSING
    return _MISSING


def resolve(path, root=None):
    """(foreldri, lykill, lyklaslóð) laufsins; KeyError(slóð) ef hún er ekki til eða vísar
    ekki í dict í config."""
    parts = split_path(path)
    root = _config() if root is None else root
    table = getattr(root, parts[0], None)
    if not isinstance(table, dict):
        raise KeyError(path_str(path))
    keys = [parts[0]]
    node = table
    parent = key = None
    for seg in parts[1:]:
        k = _child_key(node, seg)
        if k is _MISSING:
            raise KeyError(path_str(path))
        parent, key = node, k
        keys.append(k)
        node = node[k]
    return parent, key, tuple(keys)


def get(path, root=None):
    parent, key, _keys = resolve(path, root)
    return parent[key]


def exists(path, root=None):
    try:
        resolve(path, root)
    except KeyError:
        return False
    return True


# ── Gildi ─────────────────────────────────────────
def coerce(path, current, value):
    """Gildið á tegund þess sem fyrir er; TypeError ef tegundin er önnur."""
    where = path_str(path)
    if isinstance(current, bool):
        if isinstance(value, bool):
            return value
    elif isinstance(current, int):
        if isinstance(value, int) and not isinstance(value, bool):
            return value
        if isinstance(value, float) and value.is_integer():
            return int(value)
    elif isinstance(current, float):
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return float(value)
    elif isinstance(current, str):
        if isinstance(value, str):
            return value
    elif isinstance(current, (list, tuple)):
        if isinstance(value, (list, tuple)) and len(value) == len(current):
            items = [coerce(f"{where}.{i}", c, v) for i, (c, v) in enumerate(zip(current, value))]
            return tuple(items) if isinstance(current, tuple) else items
    raise TypeError(f"{where}: {value!r} ({type(value).__name__}) passar ekki við "
                    f"{current!r} ({type(current).__name__})")


def normalize(spec):
    """{slóð: gildi} eða [(slóð, gildi)] -> listi [(slóð, gildi)]."""
    if not spec:
        return []
    items = spec.items() if isinstance(spec, dict) else spec
    return [(path_str(p), v) for p, v in items]


def apply(spec, root=None):
    """Beitir yfirskriftunum; skilar undo ([(foreldri, lykill, gamla gildið)]). Athugar
    allar slóðir og tegundir áður en nokkuð er skrifað."""
    writes = []
    for path, value in normalize(spec):
        parent, key, _keys = resolve(path, root)
        current = parent[key]
        if isinstance(parent, tuple):
            raise TypeError(f"{path}: sæti í tuple er ekki hægt að breyta á staðnum; "
                            f"notaðu slóð tuple-sins með lista af sömu lengd")
        writes.append((parent, key, current, coerce(path, current, value)))
    undo = []
    for parent, key, current, value in writes:
        undo.append((parent, key, current))
        parent[key] = value
    return undo


def restore(undo):
    """Skilar gildunum sem `apply` skrifaði yfir (öfug röð)."""
    for parent, key, old in reversed(list(undo or ())):
        parent[key] = old


# ── Uppruni ───────────────────────────────────────
def _pack_tag(pack):
    """"v28_vopn" -> "v28"."""
    return str(pack or "v3").split("_", 1)[0]


def owners(reg):
    """{(tafla, lykill): pakki} úr reg.entries, og {vera: pakki} fyrir WAVES.pools."""
    keys, enemies = {}, {}
    for kind, ident, pack in getattr(reg, "entries", ()):
        if kind == "config" and isinstance(ident, tuple) and len(ident) == 2:
            keys[ident] = pack
        elif kind in ENTRY_TABLES:
            for table in ENTRY_TABLES[kind]:
                keys[(table, ident)] = pack
            if kind == "enemy":
                enemies[ident] = pack
    return keys, enemies


def origin(path, reg=None, root=None):
    """"v2" eða "v<nn>" (pakkinn sem skráði gildið); KeyError ef slóðin er ekki til."""
    if reg is None:
        from .. import content
        reg = content.REGISTRY
    _parent, _key, keys = resolve(path, root)
    owned, enemies = owners(reg)
    pack = owned.get((keys[0], keys[1]))
    if pack is None and keys[0] == "WAVES" and len(keys) >= 4 and keys[1] == "pools":
        pack = enemies.get(keys[3])
    if pack is not None:
        return _pack_tag(pack)
    snapshot = getattr(reg, "v2_paths", None)
    if snapshot is None:
        return V2                       # ekkert afrit: allt sem enginn pakki skráði er v2
    if keys in snapshot:
        return V2
    for n in range(len(keys) - 1, 1, -1):  # lengsti forliður í afritinu
        prefix = keys[:n]
        if prefix in snapshot:
            was_dict = any(len(k) > n and k[:n] == prefix for k in snapshot)
            return "v3" if was_dict else V2    # sæti í lista/tuple úr v2 er v2
    return "v3"                         # bættist við utan efnisskrárinnar eftir afritið


def snapshot(root=None):
    """frozenset lyklaslóða (tafla, lykill, …) allra dict-laufa og -hnúta í config."""
    root = _config() if root is None else root
    out = set()

    def walk(prefix, node, depth):
        if depth > 8:
            return
        if isinstance(node, dict):
            for k, v in node.items():
                p = prefix + (k,)
                out.add(p)
                walk(p, v, depth + 1)

    for name in dir(root):
        if name.startswith("_") or not name.isupper():
            continue
        value = getattr(root, name, None)
        if isinstance(value, dict):
            walk((name,), value, 0)
    return frozenset(out)


def tune(reg, path, value, reason):
    """reg.tune (V47): breytir gildi sem pakki v3 skráði. ValueError (S7) fyrir slóð úr
    v2; KeyError/TypeError eins og apply. Skráð í reg.tunes."""
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError(f"tune {path_str(path)}: ástæða vantar (mælikvarði, fyrir, eftir)")
    if origin(path, reg) == V2:
        raise ValueError(S7_MESSAGE)
    undo = apply({path_str(path): value})
    tunes = getattr(reg, "tunes", None)
    if tunes is None:
        tunes = []
        setattr(reg, "tunes", tunes)
    for parent, key, old in undo:
        tunes.append((path_str(path), old, parent[key], reason, getattr(reg, "_pack", None)))
    return undo


__all__ = ["ENTRY_TABLES", "S7_MESSAGE", "V2", "apply", "coerce", "exists", "get",
           "normalize", "origin", "owners", "path_str", "resolve", "restore", "snapshot",
           "split_path", "tune"]
