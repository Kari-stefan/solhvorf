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

Slóðir, tegundir, `apply`/`restore`, `origin` og `tune` eru í `solhvorf.content.tuning`
(svo `Registry.tune` þurfi ekki `solhvorf.sim`) og eru flutt inn hingað óbreytt.

Flytur aðeins inn staðalsafnið (og `solhvorf.config` letilega): hvorki pygame né leikinn.
"""

import json
import os

from ..content.tuning import (  # eitt eintak rökfræðinnar (V47-leiðrétting)
    ENTRY_TABLES, S7_MESSAGE, V2, _MISSING, _child_key, _config, _pack_tag, apply, coerce,
    exists, get, normalize, origin, owners, path_str, resolve, restore, snapshot,
    split_path, tune)

ENV = "SOLHVORF_OVERRIDES"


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
