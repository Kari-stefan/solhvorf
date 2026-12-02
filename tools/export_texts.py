"""Textar til yfirlestrar (v3 · V50, A6): `python tools/export_texts.py [--out PATH]`.

Skrifar alla strengi í töflum `solhvorf.strings` (eftir `content.load_all()`: efnispakkarnir
bæta töflum og lyklum við) í Markdown, sjálfgefið í `build/release/textar.md`:

- Ein fyrirsögn á töflu (nafn hennar í `strings`, í stafrófsröð) og ein lína á lykil. Hreiður
  (orðabók í orðabók, listar) verða að leið: `lykill › undirlykill`, listar `[i]`.
- Aðeins strengir eru með (tölur, litir og annað sem er ekki texti ekki); tafla án strengs
  ekki heldur. Hver tafla og hver lykill kemur fram einu sinni.
- Tilvísanir Sagnakversins (`=spjald`, `=effect`, `=origin`, `=style`, `=stig`, töflan
  `CODEX`) eru leystar eins og leikmaður sér þær (`meta.codex.resolve`) og tilvísunin
  stendur á eftir í hornklofa; finnist ekkert stendur tilvísunin ein.
- Línuskil í texta verða `⏎` svo hver lykill sé á einni línu.

`collect()` skilar [(tafla, [(leið, texti)])] og `render()` textanum; prófið
(`tests/test_v50_lokayfirferd.py`) ber fjöldann saman við töflurnar. Skrifar aðeins skrána
sem `--out` nefnir (innan verkefnismöppunnar).
"""

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

DEFAULT_OUT = os.path.join("build", "release", "textar.md")
SEP = " › "
NEWLINE = " ⏎ "
CODEX_TABLE = "CODEX"


def table_names(strings_mod):
    """Nöfn taflna í `strings` (hástafir, ekki einkanöfn), í stafrófsröð."""
    return sorted(n for n in vars(strings_mod) if n.isupper() and not n.startswith("_"))


def _walk(value, path, out):
    if isinstance(value, str):
        out.append((path, value))
    elif isinstance(value, dict):
        for k, v in value.items():
            _walk(v, path + (str(k),), out)
    elif isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            _walk(v, path + ("[%d]" % i,), out)


def leaves(value):
    """[(leið sem túpla, strengur)] allra strengja í gildinu (orðabækur og listar)."""
    out = []
    _walk(value, (), out)
    return out


def _codex_ref(path, text):
    """Leyst tilvísun Sagnakversins (eða None ef textinn er ekki tilvísun)."""
    from solhvorf.content.packs import v38_sagnakver as pack
    if text not in pack.REFS or len(path) != 2:
        return None
    from solhvorf.meta import codex
    entry = codex.Entry(path[0], None, None, None)
    try:
        return codex.resolve(entry, path[1])
    except Exception:                       # tilvísun sem á ekki við: stendur ein
        return None


def collect():
    """[(tafla, [(leið, texti)])] fyrir hverja töflu `strings` sem hefur streng."""
    from solhvorf import content, strings
    content.load_all()
    tables = []
    for name in table_names(strings):
        rows = []
        for path, text in leaves(getattr(strings, name)):
            if name == CODEX_TABLE:
                resolved = _codex_ref(path, text)
                if resolved:
                    text = "%s [%s]" % (resolved, text)
            rows.append((SEP.join(path) if path else "(texti)", text))
        if rows:
            tables.append((name, rows))
    return tables


def _line(text):
    return text.replace("\r\n", "\n").replace("\n", NEWLINE)


def render(tables=None):
    if tables is None:
        tables = collect()
    try:
        from solhvorf._version import __version__ as version
    except ImportError:
        version = "?"
    n_keys = sum(len(rows) for _, rows in tables)
    out = ["# Textar SÓLHVARFA %s til yfirlestrar" % version, "",
           "Allir strengir í töflum `strings` eftir að efnispakkarnir eru hlaðnir: "
           "%d töflur, %d lyklar. Tilvísanir Sagnakversins eru leystar; tilvísunin "
           "stendur í hornklofa. `⏎` eru línuskil." % (len(tables), n_keys), ""]
    for name, rows in tables:
        out.append("## %s (%d)" % (name, len(rows)))
        out.append("")
        for path, text in rows:
            out.append("- `%s`: %s" % (path, _line(text)))
        out.append("")
    return "\n".join(out)


def write(path=DEFAULT_OUT):
    path = os.path.join(ROOT, path) if not os.path.isabs(path) else path
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    tables = collect()
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(tables))
    return path, tables


def main(argv=None):
    parser = argparse.ArgumentParser(description="Textar leiksins til yfirlestrar (V50).")
    parser.add_argument("--out", default=DEFAULT_OUT, help="skráin (sjálfgefið %(default)s)")
    args = parser.parse_args(argv)
    path, tables = write(args.out)
    print("%s: %d töflur, %d lyklar" % (os.path.relpath(path, ROOT), len(tables),
                                         sum(len(r) for _, r in tables)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
