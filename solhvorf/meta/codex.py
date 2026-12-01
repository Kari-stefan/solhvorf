"""Sagnakverið (v3 · V38; PLAN-V3.md, V38): færslurnar, nöfn, myndir, textar og þrep.

Skráin og þrepin eru hrein Python-rökfræði í efnispakkanum
(`content/packs/v38_sagnakver.py`: `catalog_keys`, `progress`, hlustendurnir og `check`
afreksins), því efnispakki má ekki flytja inn `solhvorf.meta`. Hér er hún gerð að færslum
með nafni, mynd og textum, og tilvísanir efnisskjalsins (`=spjald`, `=effect`, `=origin`,
`=style`, `=stig`) lesnar úr textum sem eru þegar til í leiknum.

- `catalog(reg=None)` → [Entry] í röð kversins (flokkar í `CATEGORIES`).
- `progress(save, entry)` → (þrep 0–3, teljari); `totals(save)` → (n, total, pct).
- `texts(entry, save)` → {"lore", "rule", "story"}; `rule` fær línu Skammdegis (=stig)
  þegar stig jólasveins færslunnar er opið.
- `new_keys(save)`, `mark_opened(save, key)`, `has_new(save)`: nýjar færslur (gylltur
  punktur í kverinu, glóð hillunnar) þar til þær eru opnaðar.
Eldri vistanir þurfa enga uppfærslu: þrep er reiknað við lestur.
"""

from .. import content, strings
from ..content.packs import v38_sagnakver as pack
from ..sprites import EXTRA_SPRITES, SPRITES

CATEGORIES = pack.CATEGORIES
MAX_TIER = pack.MAX_TIER
FIELDS = pack.TEXT_FIELDS
FALLBACK_SPRITE = "u_lukt"

# Myndir færslna sem heita ekki eftir sprite (tákn skráningarinnar)
IMAGE_SPRITES = {
    "event:alfasteinn": "e_alfasteinn",
    "event:haugaeldur": "e_haugaeldur_0",
    "event:krummi": "e_krummi_0",
    "event:dvergasteinn": "e_dvergasteinn_0",
    "event:draugaljos": "e_draugaljos_0",
    "encounter:fylgja": "f_tofa_0",
    "encounter:oskasteinn": "e_oskasteinn_0",
    "event:dys": "v39_dys",
    "event:tilberasmjor": "v39_smjor",
    "event:nykurtjorn": "v39_nykur",
    "event:baeli": "v39_baeli_0",
    "event:graskinna": "v39_graskinna",
    "encounter:saemundur": "v39_saemundur",
    "encounter:marbendill": "v39_marbendill",
    "encounter:huldufolk": "v39_huldu_0",
    "mood:hrun": "m_rock",
    "mood:skafrenningur": "hub_gluggi",
    "mood:glodagos": "h_logi_0",
    "mood:galdravedur": "sending",
    "place:hraunhellar": "eldstaedi_lit",
    "place:ishellar": "d_crystal",
    "place:gryluhellir": "g_smallpot",
    "place:krossgotur": "kv_alfur",
    "variant:blotsteinn": "v32_blotsteinn",
    "variant:leyniherbergi": "u_kista_opin",
    "variant:alagablettur": "gs_mark",
}
SVEINN_SPRITE = "hub_kerti"


class Entry:
    """Ein færsla kversins."""

    __slots__ = ("key", "kind", "ident", "cat", "name", "image")

    def __init__(self, key, cat, name, image):
        self.key = key
        self.kind, _, self.ident = key.partition(":")
        self.cat = cat
        self.name = name
        self.image = image

    def __repr__(self):
        return f"Entry({self.key!r})"


def registry(reg=None):
    if reg is None:
        content.ensure_loaded()
        return content.REGISTRY
    return reg


def _tables(reg):
    targets = getattr(reg, "targets", None)
    return getattr(targets, "config", None), getattr(targets, "strings", strings)


def _get(table, *path):
    cur = table
    for part in path:
        if not isinstance(cur, dict):
            return None
        cur = cur.get(part)
    return cur


def _has_sprite(name, reg):
    sp = getattr(getattr(reg, "targets", None), "sprites", None)
    tables = (getattr(sp, "SPRITES", SPRITES), getattr(sp, "EXTRA_SPRITES", EXTRA_SPRITES))
    return isinstance(name, str) and any(name in t for t in tables)


# ── Nöfn ──────────────────────────────────────────
def name_of(key, reg=None):
    """Nafn færslunnar úr textum leiksins (None ef það vantar)."""
    reg = registry(reg)
    config, s = _tables(reg)
    kind, _, ident = key.partition(":")
    fixed = _get(getattr(s, "CODEX_NAMES", None), key)
    if fixed:
        return fixed
    if kind in ("enemy", "boss"):
        return _get(getattr(s, "ENEMY_NAMES", None), ident)
    if kind == "elite":
        return (_get(getattr(s, "ELITE_VARIANTS", None), ident, "name")
                or getattr(reg, "unlock_names", {}).get(("elite", ident)))
    if kind == "event":
        return (_get(getattr(s, "EVENT_TEXT", None), ident, "title")
                or getattr(reg, "unlock_names", {}).get(("event", ident)))
    if kind == "encounter":
        return (_get(getattr(s, "EVENT_TEXT_P21", None), ident, "title")
                or getattr(reg, "unlock_names", {}).get(("encounter", ident)))
    if kind == "mood":
        return _get(getattr(s, "MOOD_TEXT", None), "name", ident)
    if kind == "rune":
        return _get(getattr(s, "RUNES", None), ident, "name")
    if kind == "stave":
        return _get(getattr(s, "STAVE_TEXT", None), ident, "name")
    if kind == "weapon":
        return _get(getattr(s, "WEAPON_NAMES", None), ident)
    if kind == "place":
        biome = next((b for b, p in pack.BIOME_PLACES.items() if p == ident), None)
        return _get(getattr(s, "BIOME_NAMES", None), biome) if biome else None
    if kind == "variant":
        return (_get(getattr(s, "ROOM_VARIANTS", None), "names", ident)
                or getattr(reg, "unlock_names", {}).get(("variant", ident)))
    if kind == "sveinn":
        try:
            n = int(ident)
        except ValueError:
            return None
        return _get(getattr(s, "SKAMMDEGI_TEXT", None), n, "name")
    return None


# ── Myndir ────────────────────────────────────────
def image_of(key, reg=None):
    """("sprite", nafn), ("rune", id) eða ("stave", id)."""
    reg = registry(reg)
    config, _ = _tables(reg)
    kind, _, ident = key.partition(":")
    if kind == "rune":
        return ("rune", ident)
    if kind == "stave":
        return ("stave", ident)
    if kind == "weapon":
        name = "w_" + ident
    elif kind in ("enemy", "boss", "person"):
        name = ident
    elif kind == "elite":
        name = ident if _has_sprite(ident, reg) else _get(
            getattr(config, "ELITE_VARIANTS", None), ident, "base")
    elif kind == "sveinn":
        name = SVEINN_SPRITE
    else:
        name = IMAGE_SPRITES.get(key)
        if name is None:
            for cand in (f"e_{ident}_0", f"e_{ident}", f"v39_{ident}", f"v39_{ident}_0",
                         f"v32_{ident}"):
                if _has_sprite(cand, reg):
                    name = cand
                    break
    if not _has_sprite(name, reg):
        name = FALLBACK_SPRITE
    return ("sprite", name)


# ── Skráin ────────────────────────────────────────
def catalog(reg=None):
    """[Entry] í röð kversins (föstu færslurnar og afleiddu færslurnar úr efnisskránni)."""
    reg = registry(reg)
    keys, _ = pack.catalog_index(reg)
    return [Entry(key, cat, name_of(key, reg), image_of(key, reg)) for key, cat in keys]


def by_category(entries):
    """{flokkur: [Entry]} í röð CATEGORIES (tómir flokkar sleppt)."""
    out = {}
    for cat in CATEGORIES:
        items = [e for e in entries if e.cat == cat]
        if items:
            out[cat] = items
    return out


# ── Textar ────────────────────────────────────────
def _card_line(entry, reg):
    s = _tables(reg)[1]
    guide = getattr(s, "GUIDE_TEXT", None) or {}
    kind, ident = entry.kind, entry.ident
    if entry.key == "enemy:skuggabaldur":
        line = _get(guide, "shadow", "line")
        if line:
            return line
    if kind == "enemy":
        line = _get(guide, f"e:{ident}", "line")
    elif kind == "boss":
        line = _get(guide, f"b:{ident}", "line")
    else:
        line = None
    if line:
        return line
    cards = getattr(reg, "cards", {}) or {}
    for ck in ((kind, ident), ("enemy", ident), ("boss", ident)):
        card = cards.get(ck)
        if card:
            return card[1]
    return None


def _stave_effect(ident):
    try:
        from ..world import staves as st
        return st.effect_text(ident)
    except (KeyError, ImportError):
        return None


def _stig_line(n, reg):
    s = _tables(reg)[1]
    change = _get(getattr(s, "SKAMMDEGI_TEXT", None), n, "change")
    fmt = _get(getattr(s, "CODEX_UI", None), "stig")
    if not change or not fmt:
        return None
    return fmt.format(n=n, change=change)


def resolve(entry, field, reg=None):
    """Texti færslunnar í reitnum field (tilvísanir lesnar úr textum leiksins); None ef
    hann vantar."""
    reg = registry(reg)
    s = _tables(reg)[1]
    raw = _get(getattr(s, "CODEX", None), entry.key, field)
    if not isinstance(raw, str) or not raw:
        return None
    if raw not in pack.REFS:
        return raw
    ident = entry.ident
    if raw == pack.REF_CARD:
        return _card_line(entry, reg)
    if raw == pack.REF_EFFECT:
        if entry.kind == "rune":
            return _get(getattr(s, "RUNES", None), ident, "effect")
        if entry.kind == "stave":
            return _stave_effect(ident)
        return None
    if raw == pack.REF_ORIGIN:
        return _get(getattr(s, "STAVE_TEXT", None), ident, "origin")
    if raw == pack.REF_STYLE:
        return _get(getattr(s, "WEAPON_STYLES", None), ident)
    if raw == pack.REF_STIG:
        try:
            return _stig_line(int(ident), reg)
        except ValueError:
            return None
    return None


def stig_level(entry, reg=None):
    """Stig Skammdegis sem jólasveinn færslunnar á (vera eða Elite), annars None."""
    if entry.kind not in ("enemy", "elite"):
        return None
    return pack.sveinn_level(registry(reg), entry.ident)


def texts(entry, save=None, reg=None):
    """{"lore", "rule", "story"}; á færslu jólasveins (vera eða Elite) bætist lína
    Skammdegis (=stig) við regluna sem sér lína þegar stigið er opið."""
    reg = registry(reg)
    out = {f: resolve(entry, f, reg) for f in FIELDS}
    n = stig_level(entry, reg)
    if n is not None and save is not None and pack.skammdegi_open(save) >= n:
        line = _stig_line(n, reg)
        if line:
            out["rule"] = line if not out["rule"] else out["rule"] + "\n" + line
    return out


def all_rule_texts(entry, reg=None):
    """Allir textar sem reitur reglunnar getur sýnt (líka með línu Skammdegis)."""
    reg = registry(reg)
    out = {f: resolve(entry, f, reg) for f in FIELDS}
    n = stig_level(entry, reg)
    line = _stig_line(n, reg) if n is not None else None
    if line and out["rule"]:
        out["rule"] = out["rule"] + "\n" + line
    return out


# ── Þrep og vistun ────────────────────────────────
def progress(save, entry, reg=None):
    key = entry.key if isinstance(entry, Entry) else entry
    return pack.progress(save, key, registry(reg))


def tier(save, entry, reg=None):
    return progress(save, entry, reg)[0]


def totals(save, reg=None):
    return pack.totals(save, registry(reg))


def counter_text(counter, reg=None):
    if counter is None:
        return None
    label, n, m = counter
    fmt = _get(getattr(_tables(registry(reg))[1], "CODEX_UI", None), "counters", label)
    return fmt.format(n=n, m=m) if fmt else None


def new_keys(save):
    cx = pack.codex_of(save)
    items = cx.get(pack.NEW) if cx is not None else None
    return list(items) if isinstance(items, list) else []


def has_new(save):
    return bool(new_keys(save))


def mark_opened(save, key, reg=None):
    """Færslan var opnuð í kverinu: úr new, og þrepið hennar munað. True ef breyttist."""
    cx = pack.codex_of(save, create=True)
    if cx is None:
        return False
    changed = False
    if key in cx[pack.NEW]:
        cx[pack.NEW] = [k for k in cx[pack.NEW] if k != key]
        changed = True
    now = pack.tier(save, key, registry(reg))
    if now > pack._int(cx[pack.TIERS].get(key)):
        cx[pack.TIERS][key] = now
        changed = True
    return changed


def check_full(save):
    return pack.check_full(save)
