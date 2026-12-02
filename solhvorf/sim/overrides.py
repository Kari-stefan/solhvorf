"""Yfirskriftir á tölum leiksins fyrir mælingar (v3 · V47; PLAN-V3.md, V47).

Slóð vísar í lauf í dict í `solhvorf.config` (líka töflu sem efnisskráin skrifaði í):
`"TAFLA.lykill.undirlykill"`, t.d. `"LAMP.drain_per_s"`, `"WEAPONS.bogi.lmb.damage"`,
`"SKAMMDEGI.levels.4.mul"`. Liður sem er heiltala í töflunni (`WAVES.pools.1.draugur`,
`SKAMMDEGI.levels.4`) eða sæti í lista (`BOSSES.natttroll.thresholds.0`) er skrifaður
með tölustöfum.

- `parse_set("TAFLA.lykill=v1,v2,v3")` -> (slóð, [gildi]): gildin eru JSON (`0.5`, `12`,
  `true`, `[1, 2]`), annars strengur; kommur innan hornklofa skipta ekki.
- `apply(spec, root=None)` -> undo: `spec` er {slóð: gildi} (eða [(slóð, gildi)]). Óþekkt
  slóð er `KeyError` með slóðinni; gildi af annarri tegund en það sem fyrir er (int,
  float, bool, strengur, listi eða tuple af sömu lengd) er `TypeError`; dict er aldrei
  skrifað yfir í heilu lagi (aðeins lauf). Ekkert er skrifað ef eitthvað kastar.
  `restore(undo)` skilar gömlu gildunum.
- `origin(slóð, reg=None) -> "v2" | "v<nn>"`: pakkinn sem skráði gildið (úr `reg.entries`,
  V03). Það sem var í `config` áður en nokkur pakki skráði sig er `"v2"` (S7: breytist
  aldrei eftir bot). Án afrits (`reg.v2_paths`, tekið fremst í `load_all`) er allt sem
  enginn pakki skráði talið `"v2"`.
- `tune(reg, slóð, gildi, ástæða)`: `reg.tune` (V47) í efnisskránni: kastar
  `ValueError("S7: tala úr v2 breytist ekki eftir bot")` fyrir slóð úr v2, annars eins
  og `apply`, og skráir (slóð, gamla, nýja, ástæða, pakki) í `reg.tunes`.

Undirferli mælinga (`tools/balance.py sweep`, `harness.run_one(overrides=...)`) fá
yfirskriftirnar í umhverfisbreytunni `SOLHVORF_OVERRIDES` (JSON {slóð: gildi}) ÁÐUR en
nokkuð úr leiknum er flutt inn. `begin_load(reg)` (fremst í `load_all`) tekur afrit af
slóðunum og beitir þeim yfirskriftum sem vísa í v2; `end_load(reg)` (aftast) beitir
hinum (slóðir sem pakkar skráðu). Án breytunnar gera bæði ekkert annað en afritið.

Flytur aðeins inn staðalsafnið (og `solhvorf.config` letilega): hvorki pygame né leikinn.
"""

import json
import os

ENV = "SOLHVORF_OVERRIDES"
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
def parse_value(text):
    text = text.strip()
    try:
        return json.loads(text)
    except ValueError:
        return text


def _split_values(text):
    """Kommur á efsta stigi (ekki innan [] eða {})."""
    out, depth, cur = [], 0, []
    for ch in text:
        if ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        if ch == "," and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return [s for s in (p.strip() for p in out) if s]


def parse_set(text):
    """"TAFLA.lykill.undirlykill=v1,v2,v3" -> (slóð, [gildi])."""
    path, sep, values = str(text).partition("=")
    path = path.strip()
    if not sep or not values.strip():
        raise ValueError(f"--set: vænti SLÓÐ=v1,v2,… fékk {text!r}")
    split_path(path)
    return path, [parse_value(v) for v in _split_values(values)]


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


# ── Umhverfisbreytan (undirferli) ──────────────────
def env_spec(environ=None):
    """{slóð: gildi} úr SOLHVORF_OVERRIDES, eða {}."""
    raw = (os.environ if environ is None else environ).get(ENV)
    if not raw:
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError(f"{ENV} verður að vera JSON-hlutur {{slóð: gildi}}")
    return data


def begin_load(reg, real=True):
    """Fremst í load_all: afrit slóðanna (reg.v2_paths) og yfirskriftir á slóðum sem eru
    þegar til (v2), áður en pakkarnir flytja inn leikjaeiningar. Einu sinni á reg."""
    if not real or getattr(reg, "_v47_begun", False):
        return
    reg._v47_begun = True
    reg.v2_paths = snapshot()
    spec = env_spec()
    early = {p: v for p, v in spec.items() if exists(p)}
    reg._v47_early = list(early)
    if early:
        apply(early)


def end_load(reg, real=True):
    """Aftast í load_all: yfirskriftir á slóðum sem pakkarnir skráðu (óþekkt slóð:
    KeyError). Einu sinni á reg."""
    if not real or getattr(reg, "_v47_ended", False):
        return
    reg._v47_ended = True
    done = set(getattr(reg, "_v47_early", ()) or ())
    late = {p: v for p, v in env_spec().items() if p not in done}
    if late:
        apply(late)


def install(spec):
    """Undirferli (`harness.run_one`): setur SOLHVORF_OVERRIDES og beitir yfirskriftunum
    fremst og aftast í hleðslu efnisskrárinnar (líka án V47-bútsins í `load_all`). Hafi
    efnisskráin þegar verið hlaðin er öllu beitt strax (gildi sem voru afrituð við
    innflutning breytast þá ekki: kallaðu á þetta áður en leikurinn er fluttur inn)."""
    from .. import content
    if spec:
        os.environ[ENV] = json.dumps(dict(normalize(spec)), ensure_ascii=False)
    reg = content.REGISTRY
    if not reg.loaded:
        begin_load(reg)
        content.ensure_loaded()
        end_load(reg)
    elif spec and not getattr(reg, "_v47_ended", False):
        reg._v47_begun = reg._v47_ended = True
        apply(spec)


__all__ = ["ENV", "S7_MESSAGE", "V2", "apply", "begin_load", "coerce", "end_load",
           "env_spec", "exists", "get", "install", "origin", "parse_set", "parse_value",
           "resolve", "restore", "snapshot", "split_path", "tune"]
