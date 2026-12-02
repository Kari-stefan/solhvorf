"""Staðreyndir hönnunarskjalsins (D2): allar tölur og töflur lesnar úr leiknum.

Ekkert hér er slegið inn: tölur koma úr `solhvorf/config.py`, heiti og lýsingar úr
`solhvorf/strings.py`, fjöldi úr kóðanum (`ast`, skráning eininga), `git` eða
`PROGRESS.md`. Fastar í þessari skrá eru aðeins íslensk heiti dálka, eininga og
tengiorð („HP“, „px/s“, „silfur“, „á hæð“).

Viðmót (SNID.md, kafli 4 og 7)
------------------------------
resolve(expr) -> str            innihald `{{…}}` sniðið á íslensku
all_values() -> dict            {heiti: {"value": …, "how": "…"}} fyrir n.*, m.*, git.*
table(name, **opts) -> dict     {"columns", "rows", "align", "widths", "note"}
chart(name) -> dict             {"labels", "values", "unit"}
creature_stats(enemy_id) -> dict  {"name", "kind", "where", "stats", …}
literal_numbers(text, allowed)  [(línunúmer, orð)]: tölustafir utan `{{…}}`
measure(fresh=False, draft=False)  dýru mælingarnar (pytest, benchmark), í skyndiminni
record_smoke(info)              D1/D3 skrá `--smoke`-keyrsluna (m.smoke_steps, m.smoke_ok)

Form `{{…}}`
------------
cfg.NAFN.lykill…   gildi úr config.py; punktur fer inn í dict (líka heiltölulykla),
                   lista og tuple. Aðeins gögn (dict, listi, tala, strengur), ekkert
                   sem byrjar á „_“.
str.NAFN.lykill…   texti úr strings.py, orðrétt.
n.heiti, m.heiti, git.heiti   gildi úr all_values().
= segð             reikningur: tölur, + - * /, svigar og formin að ofan. Þáttað með
                   `ast`; aðeins Expression, BinOp, UnaryOp, Constant (tala) og Name
                   (staðgenglar forma) leyfð. Aldrei eval/exec.
… | snið           int, 1, 2, pct, pct_more, pct_less, s, range, list, x
                   og aukalega: len, sum, min, max (á lista/dict, á undan tölusniði).
                   Fleiri en eitt snið má keðja: `cfg.X | max | s`.

Talnasnið: komma í aukastöfum (0,4), punktur í þúsundum frá fimm stöfum (12.345),
heiltölur án aukastafa (20, ekki 20,0), mínus er „−“. Sjálfgefið mest 2 aukastafir;
`1` og `2` merkja MEST 1 eða 2 aukastafi (núll aftast falla burt, svo „engin ,0“).
Listi án sniðs er „a / b / c“. Gildi sem vantar (mæling ekki til) er „–“.

Aðferð hverrar tölu er í HOW hér neðar og í all_values()[heiti]["how"].

Dálkar taflna (kafli 4.3; „um það bil“ útfært svona)
----------------------------------------------------
weapons   tákn | Vopn | Stíll | Grunnárás (LMB): damage · bil · drægi · lýsi á högg
          | Sérárás (RMB): damage · lýsi · drægi | Verð og skilyrði
runes     tákn | Rún (nafn og merking) | Rarity | Áhrif          (mjó: 62% dálkur)
garments  tákn | Flík | Áhrif | Verð á level (fjöldi verða = fjöldi level)
staves    tákn | Galdrastafur | Áhrif    (uppruni: world.staves.origin_text)
bosses    tákn | Boss | Hæð | HP | Fasaskipti | Mynstur | Viðvörun | Silfur
events    Atburður | Hópur | Kostir (kostnaður í svigum)
moods     Bragur | Hæð | Viðvörun | Bil | Damage á Sunnu / óvini (eða kraftur)
biomes    Hæð | Boss | Budget | Óvinir í pool | Sérkenni
oil       Hvað | Lýsi | Nánar
rooms     Tegund | Á hæð | Eldstæði | Í herberginu
numbers   Heiti | Tala            (keys=a,b,c velur heiti n.*/m.*/git.*)
gates     Hlið | Áfangi | Próf | Aukning
code      Mappa | Hlutverk | Einingar | Klasar | Línur   (síðasta röð: Alls)
Valkostur `icons=0` fellir táknadálkinn burt þar sem hann er. runes: `half=1`/`half=2`
(fyrri/seinni helmingur raðanna, 9 + 9) og `rarity=0` (án Rarity); weapons: `style=0`
(án Stíls). Gildi mega vera strengir eða tölur („0“, 0, „1“, 1).
"""

import ast
import datetime
import difflib
import importlib
import inspect
import json
import math
import os
import pkgutil
import platform
import re
import statistics
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CACHE_FILE = ROOT / "build" / "teacher_doc" / "cache" / "facts.json"
PROGRESS_FILE = ROOT / "PROGRESS.md"
DESIGN_FILE = ROOT / "DESIGN.md"
README_FILE = ROOT / "README.is.md"     # v3 · V48: README.md er á ensku; „Skipulag“ er í íslensku skránni
GAME_DIR = ROOT / "solhvorf"
MAIN_FILE = ROOT / "main.py"
TESTS_DIR = ROOT / "tests"
# Próf hönnunarskjalsins sjálfs eru ekki próf leiksins: talin sér (n.doc_tests).
DOC_TEST_GLOB = "test_teacher_doc*.py"

MISSING = "–"
MINUS = "−"
DEFAULT_DECIMALS = 2
BENCH_RUNS = 3
TIMEOUT_GIT_S = 10
TIMEOUT_PYTEST_S = 600
TIMEOUT_BENCH_S = 300

MONTHS = ("janúar", "febrúar", "mars", "apríl", "maí", "júní", "júlí", "ágúst",
          "september", "október", "nóvember", "desember")


class FactError(ValueError):
    """Óþekkt heiti, snið eða óleyfileg segð. D1 bætir línunúmeri við."""


class _Missing(Exception):
    pass


# ══ Leikurinn (fluttur inn þegar þörf krefur) ════════════════════════════
_MODS = {}


def _mod(name):
    m = _MODS.get(name)
    if m is None:
        m = _MODS[name] = importlib.import_module(name)
    return m


def _cfg():
    return _mod("solhvorf.config")


def _str():
    return _mod("solhvorf.strings")


# ══ Talnasnið ════════════════════════════════════════════════════════════
def _group(digits):
    if len(digits) < 5:
        return digits
    out = []
    while len(digits) > 3:
        out.insert(0, digits[-3:])
        digits = digits[:-3]
    out.insert(0, digits)
    return ".".join(out)


def fmt_num(value, decimals=DEFAULT_DECIMALS):
    """Tala á íslensku: 0,4 · 12.345 · 20 · −3. Mest `decimals` aukastafir."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise FactError(f"ekki tala: {value!r}")
    if isinstance(value, float):
        if math.isnan(value) or math.isinf(value):
            raise FactError(f"ekki endanleg tala: {value!r}")
        value = round(value, decimals)
        if value.is_integer():
            value = int(value)
    neg = value < 0
    if isinstance(value, int):
        body = _group(str(abs(value)))
    else:
        txt = f"{abs(value):.{decimals}f}".rstrip("0").rstrip(".")
        ip, _, fp = txt.partition(".")
        body = _group(ip) + ("," + fp if fp else "")
    return (MINUS if neg and body.strip("0.,") else "") + body


def _num(v):
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        raise FactError(f"snið þarf tölu, fékk {v!r}")
    return v


NUMERIC = {
    "int": lambda v: fmt_num(int(round(_num(v)))),
    "1": lambda v: fmt_num(float(_num(v)), 1),
    "2": lambda v: fmt_num(float(_num(v)), 2),
    "pct": lambda v: fmt_num(_num(v) * 100) + "%",
    "pct_more": lambda v: fmt_num((_num(v) - 1) * 100) + "%",
    "pct_less": lambda v: fmt_num((1 - _num(v)) * 100) + "%",
    "s": lambda v: fmt_num(_num(v) / 1000),
    "x": lambda v: "×" + fmt_num(_num(v)),
}
STRUCT = {"range": "–", "list": " / "}


def _seq(v, what):
    if isinstance(v, dict):
        return list(v.values())
    if isinstance(v, (list, tuple)):
        return list(v)
    raise FactError(f"snið „{what}“ þarf lista eða dict, fékk {v!r}")


TRANSFORMS = {
    "len": lambda v: len(_seq(v, "len")),
    "sum": lambda v: sum(_num(x) for x in _seq(v, "sum")),
    "min": lambda v: min(_num(x) for x in _seq(v, "min")),
    "max": lambda v: max(_num(x) for x in _seq(v, "max")),
}
FORMATS = tuple(NUMERIC) + tuple(STRUCT) + tuple(TRANSFORMS)


def _scalar(v, nums):
    if v is None:
        raise FactError("gildið er None (ekkert gildi í config)")
    if isinstance(v, str):
        if nums and v != MISSING:
            raise FactError(f"tölusnið „{nums[0]}“ á texta: {v!r}")
        return v
    if isinstance(v, bool):
        if nums:
            raise FactError(f"tölusnið „{nums[0]}“ á sanngildi")
        return "já" if v else "nei"
    if nums:
        return NUMERIC[nums[0]](v)
    return fmt_num(v)


def format_value(value, fmts=()):
    """Snýr gildi í streng með sniðunum `fmts` (í röð)."""
    fmts = [f.strip() for f in fmts]
    for f in fmts:
        if not f:
            raise FactError("autt snið á eftir „|“")
        if f not in FORMATS:
            near = difflib.get_close_matches(f, FORMATS, 1)
            hint = f" (áttirðu við „{near[0]}“?)" if near else ""
            raise FactError(f"óþekkt snið „{f}“{hint}; leyfð: {', '.join(FORMATS)}")
    nums = [f for f in fmts if f in NUMERIC]
    structs = [f for f in fmts if f in STRUCT]
    if len(nums) > 1 or len(structs) > 1:
        raise FactError(f"of mörg snið af sama tagi: {' | '.join(fmts)}")
    for f in fmts:
        if f in TRANSFORMS:
            value = TRANSFORMS[f](value)
    if isinstance(value, dict):
        raise FactError("gildið er dict; veldu lykil (t.d. „.max_oil“) eða snið „len“")
    if isinstance(value, (list, tuple)):
        if not value:
            raise FactError("tómur listi")
        if any(isinstance(x, (list, tuple, dict)) for x in value):
            raise FactError("listi af listum; veldu stak (t.d. „.0“)")
        if structs == ["range"] and len(value) != 2:
            raise FactError(f"snið „range“ þarf tvö gildi, fékk {len(value)}")
        joiner = STRUCT[structs[0]] if structs else STRUCT["list"]
        return joiner.join(_scalar(x, nums) for x in value)
    if structs:
        raise FactError(f"snið „{structs[0]}“ þarf lista, fékk {value!r}")
    return _scalar(value, nums)


# ══ Uppfletting forma ════════════════════════════════════════════════════
_DATA = (dict, list, tuple, int, float, str, bool, type(None))
_REF = re.compile(r"(?<![\w.])(?:cfg|str|n|m|git)(?:\.\w+)+")


def _walk(obj, keys, path):
    for k in keys:
        here = f"{path}.{k}"
        if isinstance(obj, dict):
            if k in obj:
                obj = obj[k]
                path = here
                continue
            try:
                ik = int(k)
            except ValueError:
                ik = None
            if ik is not None and ik in obj:
                obj = obj[ik]
                path = here
                continue
            known = [str(x) for x in obj]
            near = difflib.get_close_matches(k, known, 1)
            hint = f" (áttirðu við „{near[0]}“?)" if near else ""
            raise FactError(f"„{here}“ er ekki til{hint}; lyklar: {', '.join(known[:12])}"
                            + (" …" if len(known) > 12 else ""))
        if isinstance(obj, (list, tuple)):
            try:
                obj = obj[int(k)]
            except (ValueError, IndexError):
                raise FactError(f"„{here}“: ógilt sæti í lista af lengd {len(obj)}") from None
            path = here
            continue
        raise FactError(f"„{here}“: {path} er {type(obj).__name__}, ekki dict eða listi")
    return obj


def _module_value(module, prefix, parts):
    top = parts[0]
    if top.startswith("_") or not hasattr(module, top):
        names = [n for n in vars(module) if not n.startswith("_") and n.isupper()]
        near = difflib.get_close_matches(top, names, 1)
        hint = f" (áttirðu við „{near[0]}“?)" if near else ""
        raise FactError(f"„{prefix}.{top}“ er ekki til{hint}")
    value = getattr(module, top)
    if not isinstance(value, _DATA):
        raise FactError(f"„{prefix}.{top}“ er ekki gögn ({type(value).__name__})")
    return _walk(value, parts[1:], f"{prefix}.{top}")


def lookup(name):
    """Hrátt gildi forms (`cfg.…`, `str.…`, `n.…`, `m.…`, `git.…`)."""
    name = name.strip()
    prefix, dot, rest = name.partition(".")
    if not dot or not rest:
        raise FactError(f"óþekkt form „{name}“: byrjar á cfg., str., n., m., git. eða =")
    parts = rest.split(".")
    if any(not p for p in parts):
        raise FactError(f"tómur lykill í „{name}“")
    for p in parts:
        if p.startswith("_"):
            raise FactError(f"„{name}“: lyklar sem byrja á „_“ eru ekki leyfðir")
    if prefix == "cfg":
        return _module_value(_cfg(), "cfg", parts)
    if prefix == "str":
        return _module_value(_str(), "str", parts)
    if prefix in ("n", "m", "git"):
        values = all_values()
        if name not in values:
            names = sorted(k for k in values if k.startswith(prefix + "."))
            near = difflib.get_close_matches(name, names, 1)
            hint = f" (áttirðu við „{near[0]}“?)" if near else ""
            raise FactError(f"„{name}“ er ekki til{hint}")
        return values[name]["value"]
    raise FactError(f"óþekkt form „{name}“: byrjar á cfg., str., n., m., git. eða =")


# ══ Reikningur (ast, aldrei eval) ════════════════════════════════════════
_BINOPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b,
           ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b}
_UNOPS = {ast.USub: lambda a: -a, ast.UAdd: lambda a: a}


def _eval_node(node, refs):
    if isinstance(node, ast.Expression):
        return _eval_node(node.body, refs)
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        a = _eval_node(node.left, refs)
        b = _eval_node(node.right, refs)
        try:
            return _BINOPS[type(node.op)](a, b)
        except ZeroDivisionError:
            raise FactError("deilt með núlli") from None
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNOPS:
        return _UNOPS[type(node.op)](_eval_node(node.operand, refs))
    if isinstance(node, ast.Constant):
        v = node.value
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise FactError(f"aðeins tölur leyfðar í reikningi, ekki {v!r}")
        return v
    if isinstance(node, ast.Name) and node.id in refs:
        v = refs[node.id]
        if v == MISSING:
            raise _Missing()
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise FactError(f"ekki tala í reikningi: {v!r}")
        return v
    raise FactError(f"óleyfilegt í reikningi: {type(node).__name__} "
                    "(aðeins tölur, + - * /, svigar og cfg./n./m./git.-form)")


def calc(src):
    """Reiknar `src` (án „=“). Skilar tölu, eða MISSING ef mæling vantar."""
    refs = {}

    def sub(m):
        key = f"_r{len(refs)}"
        refs[key] = lookup(m.group(0))
        return f" {key} "

    text = _REF.sub(sub, src)
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError as e:
        raise FactError(f"ógild segð „{src.strip()}“: {e.msg}") from None
    try:
        v = _eval_node(tree, refs)
    except _Missing:
        return MISSING
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return v


def resolve(expr):
    """Innihald `{{…}}` → sniðinn strengur. FactError ef eitthvað er óþekkt."""
    if not isinstance(expr, str) or not expr.strip():
        raise FactError("tómt {{}}")
    head, *fmts = expr.split("|")
    head = head.strip()
    try:
        value = calc(head[1:]) if head.startswith("=") else lookup(head)
        return format_value(value, fmts)
    except FactError as e:
        raise FactError(f"{{{{{expr.strip()}}}}}: {e}") from None


# ══ Talning: kóði, próf, skrár ═══════════════════════════════════════════
def _game_files():
    files = sorted(p for p in GAME_DIR.rglob("*.py") if "__pycache__" not in p.parts)
    return files + ([MAIN_FILE] if MAIN_FILE.exists() else [])


def _is_doc_test(p):
    return p.match(DOC_TEST_GLOB)


def _test_files(include_doc=False):
    files = sorted(p for p in TESTS_DIR.rglob("*.py") if "__pycache__" not in p.parts)
    return [p for p in files if include_doc or not _is_doc_test(p)]


_FILE_STATS = {}


def _file_stats(path):
    """(línur, kóðalínur, klasar, föll, prófaföll) einnar skrár, með ast."""
    st = path.stat()
    key = (str(path), st.st_mtime_ns, st.st_size)
    hit = _FILE_STATS.get(key)
    if hit is not None:
        return hit
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    code = sum(1 for ln in lines if ln.strip() and not ln.strip().startswith("#"))
    tree = ast.parse(text, filename=str(path))
    classes = funcs = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            classes += 1
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs += 1
    tests = 0
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
            tests += 1
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            tests += sum(1 for b in node.body if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef))
                         and b.name.startswith("test"))
    out = {"lines": len(lines), "code": code, "classes": classes, "functions": funcs,
           "tests": tests, "doc": ast.get_docstring(tree) or ""}
    _FILE_STATS[key] = out
    return out


def _sum_stats(files):
    tot = {"files": 0, "lines": 0, "code": 0, "classes": 0, "functions": 0, "tests": 0}
    for p in files:
        s = _file_stats(p)
        tot["files"] += 1
        for k in ("lines", "code", "classes", "functions", "tests"):
            tot[k] += s[k]
    return tot


# ══ git ══════════════════════════════════════════════════════════════════
def _git(*args):
    """Úttak `git args` (strippað) eða None ef git vantar eða bregst."""
    try:
        r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True,
                           timeout=TIMEOUT_GIT_S, encoding="utf-8", errors="replace")
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return r.stdout.strip()


def git_head():
    return _git("rev-parse", "HEAD")


def is_date(d):
    return f"{d.day}. {MONTHS[d.month - 1]} {d.year}"


def _date_from_iso(s):
    try:
        return is_date(datetime.date.fromisoformat(s.strip()[:10]))
    except (ValueError, AttributeError):
        return MISSING


# ══ PROGRESS.md ══════════════════════════════════════════════════════════
_RE_MILESTONE = re.compile(r"^### (M\d+) · (.+?) \(hlið staðið: (\d+) próf", re.M)
_RE_WAVE = re.compile(r"^\| (Bylgja (\d+) \(([^)]*)\)) \| lokið, tag `(p\d+)`.*?Hlið: (\d+) próf",
                      re.M)


def _progress_text():
    try:
        return PROGRESS_FILE.read_text(encoding="utf-8")
    except OSError as e:
        raise FactError(f"PROGRESS.md fannst ekki: {e}") from None


def gates():
    """[(merki, heiti, próf)]: hlið M1–M9 („hlið staðið: N próf“) og bylgjur
    („| Bylgja N (…) | lokið, tag `pN` … Hlið: N próf“) úr PROGRESS.md."""
    text = _progress_text()
    ms = [(m.group(1), m.group(2).strip(), int(m.group(3))) for m in _RE_MILESTONE.finditer(text)]
    ws = [(m.group(4), m.group(1), int(m.group(5))) for m in _RE_WAVE.finditer(text)]
    if not ms:
        raise FactError("PROGRESS.md: engin lína „### M1 · … (hlið staðið: N próf“ fannst; "
                        "snið skrárinnar hefur breyst")
    if not ws:
        raise FactError("PROGRESS.md: engin lína „| Bylgja N (…) | lokið, tag `pN` … Hlið: N próf“ "
                        "fannst; snið skrárinnar hefur breyst")
    return ms + ws


def _section(text, heading_re):
    m = re.search(heading_re, text, re.M)
    if not m:
        return None
    level = len(m.group(0)) - len(m.group(0).lstrip("#"))
    rest = text[m.end():]
    end = re.search(r"^#{1,%d} " % level, rest, re.M)
    return rest[:end.start()] if end else rest


def decisions():
    """(fjöldi raða í „## Ákvarðanir“, fjöldi raða í „### Ákvarðanir áfanga 2“)."""
    text = _progress_text()
    s1 = _section(text, r"^## Ákvarðanir\s*$")
    s2 = _section(text, r"^### Ákvarðanir áfanga 2\s*$")
    if s1 is None or s2 is None:
        raise FactError("PROGRESS.md: kaflarnir „## Ákvarðanir“ og „### Ákvarðanir áfanga 2“ "
                        "fundust ekki")
    n1 = len(re.findall(r"^\| \d+ \|", s1, re.M))
    n2 = len(re.findall(r"^\| A\d+ \|", s2, re.M))
    if not n1 or not n2:
        raise FactError("PROGRESS.md: ákvarðanatöflurnar hafa engar raðir („| 1 |“, „| A1 |“)")
    return n1, n2


# ══ Mælingar (pytest, benchmark) ═════════════════════════════════════════
_MEASURED = None
_SMOKE = None


def _python():
    for rel in (".venv/Scripts/python.exe", ".venv/bin/python"):
        p = ROOT / rel
        if p.exists():
            return str(p)
    return sys.executable


def _sub_env():
    env = dict(os.environ)
    env.update({"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy",
                "PYTHONIOENCODING": "utf-8", "PYGAME_HIDE_SUPPORT_PROMPT": "1"})
    return env


def _read_cache():
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"entries": {}, "last": None}


def _write_cache(data):
    CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = CACHE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, CACHE_FILE)


def _measure_tests():
    t0 = time.perf_counter()
    try:
        r = subprocess.run([_python(), "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider",
                            f"--ignore-glob=tests/{DOC_TEST_GLOB}", "tests"],
                           cwd=str(ROOT), capture_output=True, timeout=TIMEOUT_PYTEST_S,
                           encoding="utf-8", errors="replace", env=_sub_env())
    except (OSError, subprocess.SubprocessError) as e:
        return {"tests": MISSING, "tests_error": str(e)}
    out = r.stdout + r.stderr
    m = re.search(r"(\d+) tests? collected", out)
    if r.returncode != 0 or not m:
        tail = out.strip().splitlines()[-3:]
        return {"tests": MISSING, "tests_error": f"pytest {r.returncode}: {' | '.join(tail)}"}
    return {"tests": int(m.group(1)), "tests_seconds": round(time.perf_counter() - t0, 1)}


def _bench_patterns():
    B = _str().BENCHMARK
    mean = re.escape(B["mean"].split("{")[0]) + r"\s*([\d.]+)"
    p95 = re.escape(B["p95"].split("{")[0]) + r"\s*([\d.]+)"
    return re.compile(mean), re.compile(p95)


def _measure_benchmark(runs=BENCH_RUNS):
    re_mean, re_p95 = _bench_patterns()
    means, p95s, errors = [], [], []
    for _ in range(runs):
        try:
            r = subprocess.run([_python(), "main.py", "--benchmark", "--headless"], cwd=str(ROOT),
                               capture_output=True, timeout=TIMEOUT_BENCH_S, encoding="utf-8",
                               errors="replace", env=_sub_env())
        except (OSError, subprocess.SubprocessError) as e:
            errors.append(str(e))
            continue
        out = r.stdout + r.stderr
        a, b = re_mean.search(out), re_p95.search(out)
        if not a or not b:
            errors.append(f"benchmark {r.returncode}: úttakið þáttaðist ekki")
            continue
        means.append(float(a.group(1)))
        p95s.append(float(b.group(1)))
    if not means:
        return {"benchmark_ms": MISSING, "benchmark_p95_ms": MISSING, "benchmark_runs": [],
                "benchmark_error": "; ".join(errors)}
    return {"benchmark_ms": statistics.median(means), "benchmark_p95_ms": statistics.median(p95s),
            "benchmark_runs": means, "benchmark_p95_runs": p95s,
            **({"benchmark_error": "; ".join(errors)} if errors else {})}


def measure(fresh=False, draft=False):
    """Dýru mælingarnar: fjöldi prófa (`pytest --collect-only -q`, án prófa skjalsins)
    og þrjár `main.py --benchmark --headless` (miðgildi). Geymt í
    build/teacher_doc/cache/facts.json undir git HEAD.

    draft=True: aðeins skyndiminni (færsla HEAD, annars síðasta færsla, annars „–“).
    fresh=True: mælt upp á nýtt þótt færsla sé til. Skilar færslunni (dict)."""
    global _MEASURED
    data = _read_cache()
    head = git_head() or "nogit"
    entry = data.get("entries", {}).get(head)
    if draft:
        if entry is None and data.get("last"):
            entry = dict(data["entries"].get(data["last"], {}))
            if entry:
                entry["stale"] = True
        _MEASURED = entry or {"tests": MISSING, "benchmark_ms": MISSING,
                              "benchmark_p95_ms": MISSING, "missing": True}
        _invalidate()
        return _MEASURED
    if entry is None or fresh:
        entry = {"head": head, "date": datetime.datetime.now().isoformat(timespec="seconds")}
        entry.update(_measure_tests())
        entry.update(_measure_benchmark())
        data.setdefault("entries", {})[head] = entry
        data["last"] = head
        _write_cache(data)
    _MEASURED = entry
    _invalidate()
    return entry


def _measured():
    if _MEASURED is not None:
        return _MEASURED
    data = _read_cache()
    head = git_head() or "nogit"
    return data.get("entries", {}).get(head) or {}


def record_smoke(info):
    """Skráir `--smoke`-keyrsluna sem skjámyndin var tekin úr (shots.smoke_info)."""
    global _SMOKE
    _SMOKE = dict(info)
    _invalidate()


# ══ Öll gildi n.*, m.*, git.* ════════════════════════════════════════════
_VALUES = None


def _invalidate():
    global _VALUES
    _VALUES = None


def _readme_roles():
    """{„solhvorf/core/“: „…“} úr töflunni „Skipulag“ í README.is.md."""
    try:
        text = README_FILE.read_text(encoding="utf-8")
    except OSError:
        return {}
    sec = _section(text, r"^## Skipulag\s*$") or ""
    roles = {}
    for m in re.finditer(r"^\| `([^`]+)` \| (.+?) \|\s*$", sec, re.M):
        roles[m.group(1)] = m.group(2).strip()
    return roles


def _short_role(text):
    text = re.sub(r"\s*\([^)]*\)", "", text).strip()
    return text.rstrip(".")


def _first_line(doc):
    line = (doc or "").strip().splitlines()[0] if (doc or "").strip() else ""
    line = re.sub(r"\s*\([^)]*\)", "", line).strip()
    if ":" in line:
        head, _, tail = line.partition(":")
        if tail.strip() and len(head) < 30:
            line = tail.strip()
    return line.rstrip(".")


def _count_states():
    base = _mod("solhvorf.states.base").GameState
    pkg = _mod("solhvorf.states")
    found = set()
    for info in pkgutil.iter_modules(pkg.__path__):
        mod = _mod(f"solhvorf.states.{info.name}")
        for _, cls in inspect.getmembers(mod, inspect.isclass):
            if cls.__module__ == mod.__name__ and issubclass(cls, base) and cls is not base:
                found.add(cls.__qualname__)
    return len(found)


def _count_strings(obj):
    if isinstance(obj, str):
        return 1
    if isinstance(obj, dict):
        return sum(_count_strings(v) for v in obj.values())
    if isinstance(obj, (list, tuple)):
        return sum(_count_strings(v) for v in obj)
    return 0


def _v(value, how):
    return {"value": value, "how": how}


def _compute_values():
    c, s = _cfg(), _str()
    V = {}
    meas = _measured()

    # ── Kóði og próf (ast) ──
    gs = _sum_stats(_game_files())
    ts = _sum_stats(_test_files())
    test_files = [p for p in _test_files() if p.name.startswith("test_")]
    doc_tests = _sum_stats([p for p in _test_files(True) if _is_doc_test(p)])
    V["n.tests"] = _v(meas.get("tests", MISSING),
                      "`python -m pytest --collect-only -q tests` í undirferli (án prófa "
                      f"skjalsins, {DOC_TEST_GLOB}); talan úr línunni „N tests collected“")
    V["n.test_functions"] = _v(ts["tests"], "Föll `test*` (og aðferðir `test*` í klösum `Test*`) "
                               "í tests/, talin með ast; án parametrize-útvíkkunar")
    V["n.test_files"] = _v(len(test_files), "Skrár `tests/test_*.py` (án prófa skjalsins)")
    V["n.doc_tests"] = _v(doc_tests["tests"], f"Prófaföll í {DOC_TEST_GLOB} (próf þessa skjalasmiðs), "
                          "talin með ast")
    V["n.modules"] = _v(gs["files"], ".py skrár í solhvorf/ (með undirmöppum) og main.py")
    V["n.classes"] = _v(gs["classes"], "ClassDef-hnútar (líka innri klasar) í solhvorf/ og main.py, ast")
    V["n.functions"] = _v(gs["functions"], "FunctionDef og AsyncFunctionDef (líka aðferðir og innri "
                          "föll) í solhvorf/ og main.py, ast")
    V["n.lines"] = _v(gs["lines"], "Allar línur í .py skrám solhvorf/ og main.py")
    V["n.lines_code"] = _v(gs["code"], "Línur í solhvorf/ og main.py sem eru hvorki auðar né "
                           "athugasemd (#); docstrings teljast með")
    V["n.lines_tests"] = _v(ts["lines"], "Allar línur í .py skrám tests/ (án prófa skjalsins)")
    pkgs = [p for p in GAME_DIR.iterdir() if p.is_dir() and (p / "__init__.py").exists()]
    V["n.packages_dirs"] = _v(len(pkgs), "Undirmöppur solhvorf/ með __init__.py")
    try:
        V["n.design_lines"] = _v(len(DESIGN_FILE.read_text(encoding="utf-8").splitlines()),
                                 "Línur í DESIGN.md")
    except OSError:
        V["n.design_lines"] = _v(MISSING, "Línur í DESIGN.md (skráin fannst ekki)")

    # ── Efni leiksins (config, strings, einingar) ──
    sp = _mod("solhvorf.sprites")
    V["n.sprites"] = _v(len(sp.SPRITES), "Lyklar í sprites.SPRITES")
    V["n.extra_sprites"] = _v(len(sp.EXTRA_SPRITES), "Lyklar í sprites.EXTRA_SPRITES (áfangi 2)")
    V["n.sprites_all"] = _v(len(sp.SPRITES) + len(sp.EXTRA_SPRITES), "SPRITES + EXTRA_SPRITES")
    V["n.enemies"] = _v(len(c.ENEMIES), "Lyklar í config.ENEMIES")
    V["n.enemy_classes"] = _v(len(_mod("solhvorf.entities.enemies").ENEMY_CLASSES),
                              "Lyklar í entities.enemies.ENEMY_CLASSES")
    V["n.bosses"] = _v(len(c.BOSSES), "Lyklar í config.BOSSES")
    V["n.creatures"] = _v(len(c.ENEMIES) + len(c.BOSSES), "ENEMIES + BOSSES")
    V["n.patterns"] = _v(sum(len(b["patterns"]) for b in c.BOSSES.values()),
                         "Summa mynstra (`patterns`) allra Bossa í config.BOSSES")
    V["n.weapons"] = _v(len(c.WEAPONS), "Lyklar í config.WEAPONS")
    wfile = GAME_DIR / "combat" / "weapons.py"
    V["n.weapon_classes"] = _v(_file_stats(wfile)["classes"], "ClassDef í combat/weapons.py, ast")
    V["n.runes"] = _v(len(c.RUNES), "Lyklar í config.RUNES")
    V["n.rune_classes"] = _v(len({r["cls"] for r in c.RUNES.values()}),
                             "Ólík `cls` í config.RUNES")
    V["n.staves"] = _v(len(c.STAVES["order"]), "config.STAVES[\"order\"]")
    V["n.garments"] = _v(len(c.GARMENTS), "Lyklar í config.GARMENTS")
    V["n.garment_levels"] = _v(sum(len(g["costs"]) for g in c.GARMENTS.values()),
                               "Summa level allra flíka (lengd `costs`) í config.GARMENTS")
    V["n.achievements"] = _v(len(_mod("solhvorf.meta.achievements").ACHIEVEMENTS),
                             "Lyklar í meta.achievements.ACHIEVEMENTS")
    V["n.particles"] = _v(len(c.PARTICLES), "Lyklar í config.PARTICLES")
    V["n.room_types"] = _v(len(c.ROOM_TYPES), "config.ROOM_TYPES")
    V["n.biomes"] = _v(len(c.BIOMES), "Lyklar í config.BIOMES")
    V["n.events"] = _v(len(c.EVENTS["order"]), "config.EVENTS[\"order\"] (atburðir, einn á hæð)")
    V["n.encounters"] = _v(len(c.EVENTS_P21["order"]), "config.EVENTS_P21[\"order\"] (fundir)")
    V["n.event_options"] = _v(sum(len(c.EVENTS[e]["options"]) for e in c.EVENTS["order"])
                              + sum(len(c.EVENTS_P21[e]["options"]) for e in c.EVENTS_P21["order"]),
                              "Summa kosta (`options`) allra atburða og funda")
    V["n.moods"] = _v(len(c.MOODS["biome_mood"]), "config.MOODS[\"biome_mood\"] (einn bragur á biome)")
    V["n.palette"] = _v(len(c.PALETTE), "Stafir í config.PALETTE")
    V["n.colors"] = _v(len(c.COLORS), "Lyklar í config.COLORS (litir viðmóts)")
    V["n.feel_events"] = _v(len(c.FEEL), "Lyklar í config.FEEL (atburðir með hit stop, hristingi, ögnum)")
    snd = _mod("solhvorf.audio.sounds")
    V["n.sounds"] = _v(len(snd.SOUND_IDS), "audio.sounds.SOUND_IDS")
    V["n.loops"] = _v(len(snd.LOOP_IDS), "audio.sounds.LOOP_IDS")
    V["n.sounds_all"] = _v(len(snd.SOUND_IDS) + len(snd.LOOP_IDS), "SOUND_IDS + LOOP_IDS")
    V["n.addons"] = _v(len(_mod("solhvorf.addons").discover()), "Lengd addons.discover()")
    V["n.scenes"] = _v(len(_mod("solhvorf.scenes").discover()),
                       "Lengd scenes.discover() (skráðar senur, ræmur meðtaldar)")
    V["n.states"] = _v(_count_states(), "Undirklasar GameState skilgreindir í solhvorf/states/")
    V["n.strings"] = _v(sum(_count_strings(v) for k, v in vars(s).items()
                            if k.isupper() and not k.startswith("_")),
                        "Textastrengir (lauf) í öllum gögnum strings.py, taldir endurkvæmt")
    sv = _mod("solhvorf.meta.save").default_save()
    V["n.save_keys"] = _v(len(sv), "Efstu lyklar í meta.save.default_save()")
    V["n.settings"] = _v(len(sv["settings"]), "Lyklar í default_save()[\"settings\"]")
    V["n.stats_keys"] = _v(len(sv["stats"]), "Lyklar í default_save()[\"stats\"]")
    V["n.history_keys"] = _v(len(_mod("solhvorf.meta.stats").HISTORY_KEYS),
                             "meta.stats.HISTORY_KEYS (lyklar færslu í run-sögu)")
    gcost = sum(sum(g["costs"]) for g in c.GARMENTS.values())
    wcost = sum(w["cost"] for w in c.WEAPONS.values())
    V["n.all_garments_cost"] = _v(gcost, "Summa allra `costs` í config.GARMENTS")
    V["n.all_weapons_cost"] = _v(wcost, "Summa `cost` í config.WEAPONS")
    V["n.meta_cost"] = _v(gcost + wcost, "n.all_garments_cost + n.all_weapons_cost")

    # ── git ──
    commits = _git("rev-list", "--count", "HEAD")
    tags = _git("tag", "--list")
    tag_list = tags.split() if tags else None
    subjects = _git("log", "--format=%s")
    first = _git("log", "--reverse", "--format=%cs")
    last = _git("log", "-1", "--format=%cs")
    V["n.commits"] = _v(int(commits) if commits else MISSING, "`git rev-list --count HEAD`")
    V["n.milestones"] = _v(sum(1 for t in tag_list if re.fullmatch(r"m\d+", t)) if tag_list is not None
                           else MISSING, "Tags `m<n>` í `git tag --list`")
    V["n.waves"] = _v(sum(1 for t in tag_list if re.fullmatch(r"p\d+", t)) if tag_list is not None
                      else MISSING, "Tags `p<n>` í `git tag --list`")
    if subjects is not None:
        pk = {m.group(1) for m in (re.match(r"^(P\d+[a-z]?):", ln) for ln in subjects.splitlines()) if m}
        V["n.packages"] = _v(len(pk), "Ólík pakkanúmer í commit-fyrirsögnum `P<nn>:` (`git log --format=%s`)")
    else:
        V["n.packages"] = _v(MISSING, "Commit-fyrirsagnir `P<nn>:` (git vantar)")
    V["git.first_date"] = _v(_date_from_iso(first.splitlines()[0]) if first else MISSING,
                             "Dagsetning fyrsta commits (`git log --reverse --format=%cs`)")
    V["git.last_date"] = _v(_date_from_iso(last) if last else MISSING,
                            "Dagsetning síðasta commits (`git log -1 --format=%cs`)")
    if first and last:
        d0 = datetime.date.fromisoformat(first.splitlines()[0])
        d1 = datetime.date.fromisoformat(last)
        V["n.days"] = _v((d1 - d0).days + 1, "Dagar frá fyrsta til síðasta commits, báðir meðtaldir")
    else:
        V["n.days"] = _v(MISSING, "Dagar frá fyrsta til síðasta commits (git vantar)")
    V["git.describe"] = _v(_git("describe", "--tags") or MISSING, "`git describe --tags`")
    V["git.head"] = _v(_git("rev-parse", "--short", "HEAD") or MISSING, "`git rev-parse --short HEAD`")

    # ── PROGRESS.md ──
    d1n, d2n = decisions()
    V["n.decisions_1"] = _v(d1n, "Raðir `| <tala> |` í töflunni „## Ákvarðanir“ í PROGRESS.md")
    V["n.decisions_2"] = _v(d2n, "Raðir `| A<tala> |` í „### Ákvarðanir áfanga 2“ í PROGRESS.md")
    V["n.decisions"] = _v(d1n + d2n, "n.decisions_1 + n.decisions_2")
    g = gates()
    V["n.gates"] = _v(len(g), "Hlið M1–M9 og bylgjur í PROGRESS.md (sjá table(\"gates\"))")
    V["n.gate_tests"] = _v(g[-1][2], "Fjöldi prófa við síðasta hlið í PROGRESS.md")

    # ── Mælt ──
    game = _mod("solhvorf.game")
    stale = " (eldri mæling úr skyndiminni)" if meas.get("stale") else ""
    V["m.benchmark_ms"] = _v(meas.get("benchmark_ms", MISSING),
                             f"Miðgildi meðalrammatíma {BENCH_RUNS} keyrslna af `main.py --benchmark "
                             f"--headless` (línan „{_str().BENCHMARK['mean'].split('{')[0].strip()}“){stale}")
    V["m.benchmark_p95_ms"] = _v(meas.get("benchmark_p95_ms", MISSING),
                                 f"Miðgildi 95. hundraðshlutamarks sömu keyrslna{stale}")
    V["m.benchmark_limit_ms"] = _v(game.BENCH_LIMIT_MS, "game.BENCH_LIMIT_MS (mörk álagsprófsins)")
    V["m.benchmark_frames"] = _v(game.BENCH_FRAMES, "game.BENCH_FRAMES (mældir rammar í hverri keyrslu)")
    V["m.benchmark_enemies"] = _v(game.BENCH_ENEMIES, "game.BENCH_ENEMIES (óvinir í álagsprófinu)")
    V["m.benchmark_particles"] = _v(game.BENCH_PARTICLES, "game.BENCH_PARTICLES")
    V["m.benchmark_projectiles"] = _v(game.BENCH_PROJECTILES, "game.BENCH_PROJECTILES")
    V["m.tests_seconds"] = _v(meas.get("tests_seconds", MISSING), "Sekúndur sem `pytest --collect-only` tók")
    sm = _SMOKE or {}
    V["m.smoke_steps"] = _v(sm.get("steps", MISSING), "Skref `--smoke`-keyrslunnar sem skjámyndin "
                            "var tekin úr (record_smoke / shots.smoke_info)")
    V["m.smoke_ok"] = _v(("já" if sm["ok"] else "nei") if "ok" in sm else MISSING,
                         "Skilaði sú `--smoke`-keyrsla 0?")
    V["m.build_date"] = _v(is_date(datetime.date.today()), "Dagsetning smíðarinnar (klukka vélarinnar)")
    V["m.python"] = _v(platform.python_version(), "platform.python_version() í smíðaferlinu")
    try:
        import pygame
        V["m.pygame"] = _v(pygame.version.ver, "pygame.version.ver (pygame-ce)")
    except ImportError:
        V["m.pygame"] = _v(MISSING, "pygame vantar")
    return V


def all_values():
    """{heiti: {"value": …, "how": …}} fyrir öll n.*, m.* og git.*."""
    global _VALUES
    if _VALUES is None:
        _VALUES = _compute_values()
    return _VALUES


# ══ Hjálparföll taflna ═══════════════════════════════════════════════════
def _floors(nums):
    """[1, 2] → „1. og 2. hæð“; allar → „allar hæðir“."""
    nums = sorted(set(int(n) for n in nums))
    if len(nums) == len(_cfg().BIOMES) and len(nums) > 1:
        return "allar hæðir"
    parts = [f"{n}." for n in nums]
    if len(parts) == 1:
        return f"{parts[0]} hæð"
    return ", ".join(parts[:-1]) + " og " + parts[-1] + " hæð"


def _biome_by_index():
    """{1: "hraun", …} út frá BOSSES[boss]["biome"] og BIOMES[b]["boss"]."""
    c = _cfg()
    out = {}
    for bid, b in c.BIOMES.items():
        out[int(c.BOSSES[b["boss"]]["biome"])] = bid
    return out


def _ms(v):
    return f"{fmt_num(v)} ms"


def _sec(v):
    return f"{fmt_num(v / 1000)} s"


def _pct(v):
    return f"{fmt_num(v * 100)}%"


def _img(ref, opts):
    return {"img": ref, "text": ""}


def _check_opts(name, opts, allowed):
    bad = set(opts) - set(allowed)
    if bad:
        raise FactError(f"table {name}: óþekktir lyklar {sorted(bad)}; leyfðir: {sorted(allowed)}")


_TRUE = ("1", "já", "true", "yes")
_FALSE = ("0", "nei", "false", "no")


def _flag(opts, key, default=True):
    """Valkostur sem 0/1 (strengur, tala eða bool); annað gildi er villa."""
    if key not in opts:
        return default
    v = str(opts[key]).strip().lower()
    if v in _TRUE:
        return True
    if v in _FALSE:
        return False
    raise FactError(f"table: ógilt gildi {key}={opts[key]!r}; leyfð: 0 eða 1")


def _icons(opts):
    return _flag(opts, "icons")


def _drop_col(res, title):
    i = res["columns"].index(title)
    for k in ("columns", "align", "widths"):
        res[k] = res[k][:i] + res[k][i + 1:]
    res["rows"] = [r[:i] + r[i + 1:] for r in res["rows"]]
    return res


def _half(opts, rows):
    """half=1/2: fyrri eða seinni helmingur raðanna (fyrri fær aukaröð ef oddatala)."""
    if "half" not in opts:
        return rows
    v = str(opts["half"]).strip()
    if v not in ("1", "2"):
        raise FactError(f"table: ógilt gildi half={opts['half']!r}; leyfð: 1 eða 2")
    cut = (len(rows) + 1) // 2
    return rows[:cut] if v == "1" else rows[cut:]


def _result(columns, rows, align, widths=None, note=None, icons=True):
    if not icons and columns and columns[0] == "":
        columns, align = columns[1:], align[1:]
        rows = [r[1:] for r in rows]
        widths = widths[1:] if widths else None
    return {"columns": columns, "rows": rows, "align": align,
            "widths": widths or [None] * len(columns), "note": note}


# ══ Töflur ═══════════════════════════════════════════════════════════════
def _t_weapons(**opts):
    c, s = _cfg(), _str()
    rows = []
    for wid, w in c.WEAPONS.items():
        l, r = w["lmb"], w["rmb"]
        dmg = l["damage"]
        dmg = " / ".join(fmt_num(x) for x in dmg) if isinstance(dmg, (list, tuple)) else fmt_num(dmg)
        lmb = [f"{dmg} damage", _sec(l["interval_ms"]), f"{fmt_num(l['range'])} px"]
        if l.get("oil"):
            lmb.append(f"+{fmt_num(l['oil'])} lýsi á högg")
        rd = fmt_num(r["damage"])
        if r.get("count", 1) > 1:
            rd = f"{fmt_num(r['count'])} × {rd}"
        rmb = [f"{rd} damage", f"{fmt_num(r['cost'])} lýsi", f"{fmt_num(r['range'])} px"]
        price = "Í byrjun" if not w["cost"] else f"{fmt_num(w['cost'])} silfur"
        req = s.WEAPON_REQUIREMENTS.get(wid)
        if req:
            price += f" · {req}"
        rows.append([_img(f"weapon={wid} scale=3", opts), f"**{s.WEAPON_NAMES[wid]}**",
                     s.WEAPON_STYLES[wid], " · ".join(lmb), " · ".join(rmb), price])
    res = _result(["", "Vopn", "Stíll", "Grunnárás (LMB)", "Sérárás (RMB)", "Verð og skilyrði"],
                   rows, ["c", "l", "l", "l", "l", "l"], [8, 12, 28, 20, 16, 16],
                   icons=_icons(opts))
    if not _flag(opts, "style"):
        res = _drop_col(res, "Stíll")
    return res


def _t_runes(**opts):
    c, s = _cfg(), _str()
    rows = []
    for rid, r in c.RUNES.items():
        t = s.RUNES[rid]
        rows.append([_img(f"rune={rid}", opts), f"**{t['name']}** *({t['meaning']})*",
                     s.RARITY_NAMES.get(r["rarity"]) or s.BANDRUNE["rarity"], t["effect"]])
    res = _result(["", "Rún", "Rarity", "Áhrif"], _half(opts, rows), ["c", "l", "l", "l"],
                  [7, 22, 13, 58], icons=_icons(opts))
    if not _flag(opts, "rarity"):
        res = _drop_col(res, "Rarity")
    return res


def _t_garments(**opts):
    c, s = _cfg(), _str()
    rows = []
    for gid, g in c.GARMENTS.items():
        rows.append([_img(f"garment={gid} scale=3", opts), f"**{s.GARMENT_NAMES[gid]}**",
                     s.GARMENT_EFFECTS[gid],
                     " / ".join(fmt_num(x) for x in g["costs"])])
    return _result(["", "Flík", "Áhrif", "Verð á level"], rows, ["c", "l", "l", "r"],
                   [10, 24, 42, 24], note="Verð í silfri; eitt verð á hvert level.",
                   icons=_icons(opts))


def _t_staves(**opts):
    c = _cfg()
    st = _mod("solhvorf.world.staves")
    rows = []
    for sid in c.STAVES["order"]:
        eff = re.sub(r"(\d)\.(\d)", r"\1,\2", st.effect_text(sid))
        rows.append([_img(f"stave={sid}", opts), f"**{st.name(sid)}**", eff])
    return _result(["", "Galdrastafur", "Áhrif"], rows, ["c", "l", "l"],
                   [10, 28, 62], icons=_icons(opts))


def _boss_tele(b):
    teles = [p["tele"] for p in b["patterns"].values()]
    return f"{fmt_num(min(teles))}–{fmt_num(max(teles))} ms"


def _t_bosses(**opts):
    c, s = _cfg(), _str()
    rows = []
    for bid, b in c.BOSSES.items():
        bi = int(b["biome"])
        biome = _biome_by_index()[bi]
        rows.append([_img(f"creature={bid} scale=2", opts), f"**{s.ENEMY_NAMES[bid]}**",
                     f"{bi}. hæð · {s.BIOME_NAMES[biome]}", fmt_num(b["hp"]),
                     " · ".join(_pct(t) for t in b["thresholds"]), fmt_num(len(b["patterns"])),
                     _boss_tele(b), fmt_num(c.SILVER["boss"][bi - 1])])
    return _result(["", "Boss", "Hæð", "HP", "Fasaskipti", "Mynstur", "Viðvörun", "Silfur"], rows,
                   ["c", "l", "l", "r", "l", "r", "l", "r"], [10, 18, 22, 8, 13, 9, 12, 8],
                   note="Fasaskipti: hlutfall HP sem eftir er þegar næsti fasi hefst. "
                        "Viðvörun: stysta og lengsta viðvörun mynstranna.",
                   icons=_icons(opts))


def _option_cost(cfg_opt):
    parts = []
    if cfg_opt.get("cost_silver"):
        parts.append(f"{fmt_num(cfg_opt['cost_silver'])} silfur")
    if cfg_opt.get("cost_oil"):
        parts.append(f"{fmt_num(cfg_opt['cost_oil'])} lýsi")
    return " og ".join(parts)


def _event_rows(cfgs, texts, group):
    rows = []
    for eid in cfgs["order"]:
        opts = []
        for o in cfgs[eid]["options"]:
            label = texts[eid]["options"][o]
            cost = _option_cost(cfgs[eid][o])
            opts.append(f"{label} ({cost})" if cost else label)
        rows.append([f"**{texts[eid]['title']}**", group, " · ".join(opts)])
    return rows


def _t_events(**opts):
    c, s = _cfg(), _str()
    rows = _event_rows(c.EVENTS, s.EVENT_TEXT, "Atburður: einn á hæð")
    rows += _event_rows(c.EVENTS_P21, s.EVENT_TEXT_P21,
                        f"Fundur: {_pct(c.EVENTS_P21['encounter_chance'])} hæða")
    return _result(["Atburður", "Hópur", "Kostir"], rows, ["l", "l", "l"], [18, 20, 62],
                   note="Kostnaður í svigum; kostur án sviga er ókeypis.")


def _t_moods(**opts):
    c, s = _cfg(), _str()
    rows = []
    bmap = _biome_by_index()
    for bi, mid in c.MOODS["biome_mood"].items():
        m = c.MOODS[mid]
        warn = m.get("telegraph_ms", m.get("warn_ms"))
        gap = f"{_sec(m['interval_ms'])} ± {_sec(m['jitter_ms'])}"
        if "player_damage" in m:
            eff = f"{fmt_num(m['player_damage'])} / {fmt_num(m['enemy_damage'])} damage"
        else:
            eff = f"ýtir {fmt_num(m['push_px_s'])} px/s ({fmt_num(m['gust_ms'] / 1000)} s)"
        rows.append([f"**{s.MOOD_TEXT['name'][mid]}**", f"{bi}. hæð · {s.BIOME_NAMES[bmap[int(bi)]]}",
                     _ms(warn), gap, eff])
    return _result(["Bragur", "Hæð", "Viðvörun", "Bil", "Sunna / óvinir"], rows,
                   ["l", "l", "r", "l", "l"], [20, 26, 12, 18, 24],
                   note=f"Bragur leggst á eitt bardagaherbergi á {_pct(c.MOODS['chance'])} hæða.")


def _biome_features(b):
    out = []
    if "crack_one_in" in b:
        out.append(f"glóandi sprungur (1 af hverjum {fmt_num(b['crack_one_in'])} tile, "
                   f"{fmt_num(b['crack_damage'])} damage)")
    if "ice_block" in b:
        out.append(f"svell (hröðun {fmt_num(b['ice_accel'])})")
    if not b.get("prelit"):
        out.append("eldstæði byrjunarherbergis slökkt")
    return "; ".join(out) or MISSING


def _t_biomes(**opts):
    c, s = _cfg(), _str()
    rows = []
    for bi, bid in sorted(_biome_by_index().items()):
        b = c.BIOMES[bid]
        bud = c.WAVES["budgets"][bi]
        pool = c.WAVES["pools"][bi]
        names = ", ".join(s.ENEMY_NAMES[e] for e in sorted(pool, key=lambda e: -pool[e]))
        rows.append([f"**{bi}. {s.BIOME_NAMES[bid]}**", s.ENEMY_NAMES[b["boss"]],
                     f"{fmt_num(min(bud))}–{fmt_num(max(bud))}", names, _biome_features(b)])
    return _result(["Hæð", "Boss", "Budget", "Óvinir í pool", "Sérkenni"], rows,
                   ["l", "l", "r", "l", "l"], [18, 16, 10, 30, 26],
                   note="Budget: ógn óvina í bardagaherbergi; óvinir raðaðir eftir vægi í pool.")


def _t_oil(**opts):
    c, s = _cfg(), _str()
    L, W = c.LAMP, c.WEAPONS
    other = [f"{s.WEAPON_NAMES[w]} +{fmt_num(W[w]['lmb']['oil'])}" for w in W
             if W[w]["lmb"].get("oil", 0) != L["melee_gain"]]
    rmb = [W[w]["rmb"]["cost"] for w in W]
    rows = [
        ["Lampinn", fmt_num(L["max_oil"]), f"hámark; byrjar með {fmt_num(L['start_oil'])}"],
        ["Lampinn brennur", f"{MINUS}{fmt_num(L['drain_per_s'])} á s",
         f"ljósradíus {fmt_num(L['radius_min'])}–{fmt_num(L['radius_max'])} px eftir lýsi"],
        [s.FEEL_KEYS["melee_hit"], f"+{fmt_num(L['melee_gain'])}", " · ".join(other) or MISSING],
        ["Lýsistunna", f"+{fmt_num(L['barrel_oil'])}",
         f"rúnin {s.RUNES['bjarkan']['name']}: +{fmt_num(c.RUNES['bjarkan']['set'])}"],
        ["Dropi úr óvini", f"+{fmt_num(L['drop_oil'])}", f"{_pct(L['drop_chance'])} líkur"],
        [s.ROOM_TYPES["chest"], f"+{fmt_num(c.CHEST['oil'])}",
         f"og {fmt_num(c.CHEST['silver'][0])}–{fmt_num(c.CHEST['silver'][1])} silfur"],
        [s.MERCHANT["flask"], f"+{fmt_num(c.MERCHANT['flask']['oil'])}",
         f"{s.ROOM_TYPES['merchant']}: {fmt_num(c.MERCHANT['flask']['cost'])} silfur"],
        [s.FEEL_KEYS["ignite"], f"{MINUS}{fmt_num(L['brazier_cost'])}",
         f"lýsir {fmt_num(L['brazier_radius'])} px"],
        [s.FEEL_KEYS["flare"], f"{MINUS}{fmt_num(c.FLARE['cost'])}",
         f"rúnin {s.RUNES['oss']['name']}: {MINUS}{fmt_num(c.RUNES['oss']['set'])}; "
         f"{s.WEAPON_NAMES['stafur']}: {MINUS}{fmt_num(c.FLARE['cost'] - W['stafur']['flare_discount'])}"],
        ["Sérárás (RMB)", f"{MINUS}{fmt_num(min(rmb))} til {MINUS}{fmt_num(max(rmb))}",
         " · ".join(f"{s.WEAPON_NAMES[w]} {fmt_num(W[w]['rmb']['cost'])}" for w in W)],
        [f"{s.ENEMY_NAMES['tilberi']} stelur", f"{MINUS}{fmt_num(c.ENEMIES['tilberi']['steal_oil'])}",
         f"+{fmt_num(c.ENEMIES['tilberi']['refund_oil'])} ef hann er drepinn á flótta"],
    ]
    return _result(["Hvað", "Lýsi", "Nánar"], rows, ["l", "r", "l"], [30, 16, 54])


def _t_rooms(**opts):
    c, s = _cfg(), _str()
    gen = _mod("solhvorf.world.generator")
    W = c.WORLD
    combat = W["rooms"] - 2 - len(gen.SPECIAL_ORDER)
    allb = [x for v in c.WAVES["budgets"].values() for x in v]
    E = c.ELITE
    inside = {
        "start": "Sunna byrjar hér",
        "combat": f"bylgjur óvina, budget {fmt_num(min(allb))}–{fmt_num(max(allb))}",
        "elite": f"Elite: HP ×{fmt_num(E['hp_mult'])}, +{fmt_num(E['silver'])} silfur"
                 + (", hjarta" if E.get("heart_drop") else ""),
        "chest": f"{fmt_num(c.CHEST['silver'][0])}–{fmt_num(c.CHEST['silver'][1])} silfur og "
                 f"{fmt_num(c.CHEST['oil'])} lýsi",
        "rune": f"1 af {fmt_num(c.RUNE_OFFERS['rune_stone'])} rúnum",
        "merchant": " · ".join(f"{s.MERCHANT[k]} {fmt_num(c.MERCHANT[k]['cost'])}"
                               for k in c.MERCHANT) + " silfur",
        "boss": f"salur {fmt_num(W['hall'][0])} × {fmt_num(W['hall'][1])} tiles",
    }
    rows = []
    for rt in c.ROOM_TYPES:
        n = combat if rt == "combat" else 1
        rows.append([f"**{s.ROOM_TYPES[rt]}**", fmt_num(n), fmt_num(W["brazier_count"][rt]),
                     inside.get(rt, MISSING)])
    return _result(["Tegund", "Á hæð", "Eldstæði", "Í herberginu"], rows, ["l", "r", "r", "l"],
                   [20, 10, 12, 58], note=f"{fmt_num(W['rooms'])} herbergi á hæð.")


NUMBER_LABELS = {
    "n.tests": "próf", "n.test_functions": "prófaföll", "n.test_files": "prófunarskrár",
    "n.doc_tests": "próf skjalasmiðsins",
    "n.modules": "einingar (.py)", "n.classes": "klasar", "n.functions": "föll og aðferðir",
    "n.lines": "línur kóða alls", "n.lines_code": "línur kóða", "n.lines_tests": "línur prófa",
    "n.packages_dirs": "undirpakkar", "n.design_lines": "línur í DESIGN.md",
    "n.sprites": "sprites áfanga 1", "n.extra_sprites": "sprites áfanga 2", "n.sprites_all": "sprites",
    "n.enemies": "óvinir og sérverur", "n.enemy_classes": "klasar óvina", "n.bosses": "Bossar",
    "n.creatures": "verur", "n.patterns": "árásarmynstur Bossa", "n.weapons": "vopn",
    "n.weapon_classes": "klasar vopna", "n.runes": "rúnir", "n.rune_classes": "rúnaklasar",
    "n.staves": "galdrastafir", "n.garments": "flíkur", "n.garment_levels": "level flíka",
    "n.achievements": "achievements", "n.particles": "agnaforskriftir",
    "n.room_types": "herbergjategundir", "n.biomes": "biomes", "n.events": "atburðir",
    "n.encounters": "fundir", "n.event_options": "kostir í atburðum", "n.moods": "bragir",
    "n.palette": "litir í pallettu", "n.colors": "litir viðmóts", "n.feel_events": "game feel-atburðir",
    "n.sounds": "hljóð", "n.loops": "hljóðlykkjur", "n.sounds_all": "hljóð og lykkjur",
    "n.addons": "viðbætur", "n.scenes": "senur", "n.states": "skjáir (states)",
    "n.strings": "textastrengir", "n.save_keys": "efstu lyklar vistunar", "n.settings": "stillingar",
    "n.stats_keys": "tölfræðilyklar", "n.history_keys": "lyklar í run-sögu",
    "n.all_garments_cost": "silfur í allar flíkur", "n.all_weapons_cost": "silfur í öll vopn",
    "n.meta_cost": "silfur í allt", "n.commits": "commits", "n.milestones": "milestones",
    "n.waves": "bylgjur", "n.packages": "verkpakkar", "n.days": "dagar",
    "n.decisions_1": "ákvarðanir áfanga 1", "n.decisions_2": "ákvarðanir áfanga 2",
    "n.decisions": "skráðar ákvarðanir", "n.gates": "hlið", "n.gate_tests": "próf við síðasta hlið",
    "m.benchmark_ms": "ms meðalrammi", "m.benchmark_p95_ms": "ms 95. hundraðshlutamark",
    "m.benchmark_limit_ms": "ms mörk", "m.benchmark_frames": "rammar í álagsprófi",
    "m.benchmark_enemies": "óvinir í álagsprófi", "m.benchmark_particles": "agnir í álagsprófi",
    "m.benchmark_projectiles": "skot í álagsprófi", "m.tests_seconds": "s að safna prófum",
    "m.smoke_steps": "smoke-skref", "m.smoke_ok": "smoke stóðst",
    "m.build_date": "smíðað", "m.python": "Python", "m.pygame": "pygame-ce",
    "git.first_date": "fyrsta commit", "git.last_date": "síðasta commit",
    "git.describe": "útgáfa", "git.head": "commit",
}
DEFAULT_NUMBERS = ("n.tests", "n.modules", "n.classes", "n.lines_code", "n.creatures", "n.runes",
                   "n.staves", "n.sprites_all", "n.scenes", "n.commits", "n.packages")


def _t_numbers(**opts):
    _check_opts("numbers", opts, ("keys",))
    keys = opts.get("keys")
    if keys is None:
        keys = DEFAULT_NUMBERS
    elif isinstance(keys, str):
        keys = [k.strip() for k in keys.split(",") if k.strip()]
    values = all_values()
    rows = []
    for k in keys:
        full = k if re.match(r"^(n|m|git)\.", k) else f"n.{k}"
        if full not in values:
            raise FactError(f"table numbers: „{k}“ er ekki til")
        rows.append([NUMBER_LABELS.get(full, full), format_value(values[full]["value"])])
    return _result(["Heiti", "Tala"], rows, ["l", "r"], [70, 30])


def _t_gates(**opts):
    g = gates()
    rows, prev = [], None
    for label, name, n in g:
        inc = MISSING if prev is None else f"+{fmt_num(n - prev)}"
        rows.append([f"**{label}**", name, fmt_num(n), inc])
        prev = n
    return _result(["Hlið", "Áfangi", "Próf", "Aukning"], rows, ["l", "l", "r", "r"],
                   [12, 50, 18, 20], note="Fjöldi prófa sem stóðust við hvert hlið (PROGRESS.md).")


CODE_ORDER = ("core", "states", "world", "entities", "combat", "runes", "render", "ui", "audio",
              "meta", "addons", "scenes")


def code_rows():
    """[(mappa, hlutverk, einingar, klasar, línur)] fyrir solhvorf/-möppur, rót og main.py."""
    roles = _readme_roles()
    dirs = sorted((p for p in GAME_DIR.iterdir() if p.is_dir() and (p / "__init__.py").exists()),
                  key=lambda p: (CODE_ORDER.index(p.name) if p.name in CODE_ORDER else 99, p.name))
    out = []
    for d in dirs:
        files = sorted(x for x in d.rglob("*.py") if "__pycache__" not in x.parts)
        st = _sum_stats(files)
        role = roles.get(f"solhvorf/{d.name}/") or _first_line(_file_stats(d / "__init__.py")["doc"])
        out.append((f"solhvorf/{d.name}/", _short_role(role), st["files"], st["classes"], st["lines"]))
    root_files = sorted(GAME_DIR.glob("*.py"))
    st = _sum_stats(root_files)
    parts = []
    for f in root_files:
        r = roles.get(f"solhvorf/{f.name}")
        if r:
            parts.append(f"{f.stem}: {_short_role(r)[0].lower() + _short_role(r)[1:]}")
        elif f.name != "__init__.py":
            fl = _first_line(_file_stats(f)["doc"])
            if fl:
                parts.append(f"{f.stem}: {fl[0].lower() + fl[1:]}")
    out.append(("solhvorf/*.py", "; ".join(parts), st["files"], st["classes"], st["lines"]))
    if MAIN_FILE.exists():
        st = _sum_stats([MAIN_FILE])
        out.append(("main.py", _short_role(roles.get("main.py") or _first_line(_file_stats(MAIN_FILE)["doc"])),
                    1, st["classes"], st["lines"]))
    return out


def _t_code(**opts):
    rows = []
    tot = [0, 0, 0]
    for name, role, files, classes, lines in code_rows():
        rows.append([f"`{name}`", role, fmt_num(files), fmt_num(classes), fmt_num(lines)])
        tot = [tot[0] + files, tot[1] + classes, tot[2] + lines]
    rows.append(["**Alls**", "", f"**{fmt_num(tot[0])}**", f"**{fmt_num(tot[1])}**",
                 f"**{fmt_num(tot[2])}**"])
    return _result(["Mappa", "Hlutverk", "Einingar", "Klasar", "Línur"], rows,
                   ["l", "l", "r", "r", "r"], [20, 50, 10, 10, 10])


TABLES = {
    "weapons": _t_weapons, "runes": _t_runes, "garments": _t_garments, "staves": _t_staves,
    "bosses": _t_bosses, "events": _t_events, "moods": _t_moods, "biomes": _t_biomes,
    "oil": _t_oil, "rooms": _t_rooms, "numbers": _t_numbers, "gates": _t_gates, "code": _t_code,
}
_ICON_TABLES = ("weapons", "runes", "garments", "staves", "bosses")
_EXTRA_OPTS = {"runes": ("half", "rarity"), "weapons": ("style",)}


def table(name, **opts):
    """Gögn töflu `name` (sjá docstring einingarinnar fyrir dálkana)."""
    fn = TABLES.get(name)
    if fn is None:
        near = difflib.get_close_matches(name, TABLES, 1)
        hint = f" (áttirðu við „{near[0]}“?)" if near else ""
        raise FactError(f"óþekkt tafla „{name}“{hint}; til: {', '.join(TABLES)}")
    if name != "numbers":
        _check_opts(name, opts, ("icons",) + _EXTRA_OPTS.get(name, ()) if name in _ICON_TABLES
                    else ())
    return fn(**opts)


# ══ Súlurit ══════════════════════════════════════════════════════════════
def chart(name):
    if name == "tests":
        g = gates()
        return {"labels": [x[0] for x in g], "values": [x[2] for x in g], "unit": "próf"}
    if name == "lines":
        rows = code_rows()
        return {"labels": [r[0] for r in rows], "values": [r[4] for r in rows], "unit": "línur"}
    raise FactError(f"óþekkt súlurit „{name}“; til: tests, lines")


# ══ Veruspjöld ═══════════════════════════════════════════════════════════
def _sources(eid):
    """Hvar veran kemur fyrir utan pool: atburðir, Galdraveður, fundir, Boss."""
    c, s = _cfg(), _str()
    out = []
    for group, texts in ((c.EVENTS, s.EVENT_TEXT), (c.EVENTS_P21, s.EVENT_TEXT_P21)):
        for ev in group["order"]:
            for o in group[ev]["options"]:
                if group[ev][o].get("spawn") == eid:
                    out.append(f"atburðurinn {texts[ev]['title']}")
    G = c.GALDRAVEDUR
    if G["enemy"] == eid:
        out.append(f"Galdraveður ({_floors(G['biomes'])}, {_pct(G['chance'])})")
    haunts = _mod("solhvorf.addons.haunts")
    H = c.HAUNTS
    if haunts.HAUG_ID == eid:
        out.append(f"haugur í kistuherbergi ({_pct(H['haug_chance'])} hæða)")
    if haunts.GLUGG_ID == eid:
        out.append(f"{_floors([H['glugg_biome']])} ({_pct(H['glugg_chance'])})")
    if _mod("solhvorf.addons.boli").BOLI_ID == eid:
        out.append(f"{_floors(c.BOLI['biomes'])} ({_pct(c.BOLI['chance'])} hæða)")
    gr = _mod("solhvorf.entities.bosses.gryla")
    if gr.SON_ID == eid:
        out.append(f"{s.ENEMY_NAMES['gryla']} kallar á hann ({s.ROOM_TYPES['boss']} "
                   f"{fmt_num(c.BOSSES['gryla']['biome'])}. hæðar)")
    if _mod("solhvorf.states.run").SHADOW_ID == eid:
        out.append(f"þegar lýsið klárast (eftir {_sec(c.LAMP['shadow_delay_ms'])})")
    return out


def creature_stats(enemy_id):
    """{"name", "kind", "where", "stats": [(heiti, gildi)], "elite", "line"} fyrir veru
    í ENEMIES eða BOSSES. Gildi eru strengir með einingu („48 px/s“, „350 ms“)."""
    c, s = _cfg(), _str()
    if enemy_id in c.BOSSES:
        b = c.BOSSES[enemy_id]
        bi = int(b["biome"])
        biome = _biome_by_index()[bi]
        return {
            "name": s.ENEMY_NAMES[enemy_id], "kind": "Boss",
            "where": f"{bi}. hæð · {s.BIOME_NAMES[biome]} ({s.ROOM_TYPES['boss']})",
            "stats": [("HP", fmt_num(b["hp"])),
                      ("Fasaskipti", " / ".join(_pct(t) for t in b["thresholds"])),
                      ("Mynstur", fmt_num(len(b["patterns"]))),
                      ("Viðvörun", _boss_tele(b))],
            "elite": None, "line": s.BOSS_LINES.get(enemy_id),
        }
    if enemy_id not in c.ENEMIES:
        raise FactError(f"óþekkt vera „{enemy_id}“; til: {', '.join(list(c.ENEMIES) + list(c.BOSSES))}")
    e = c.ENEMIES[enemy_id]
    floors = [b for b, pool in c.WAVES["pools"].items() if enemy_id in pool]
    elite = None
    where = []
    if floors:
        where.append(_floors(floors))
    for b, (base, ename) in c.ELITE["names"].items():
        if base == enemy_id:
            elite = ename
            where.append(f"Elite {b}. hæðar: {ename}")
    for vid, v in getattr(c, "ELITE_VARIANTS", {}).items():     # V25 (X16): aðeins afbrigði
        if v.get("base") == enemy_id and not where:
            where.append(f"Elite {v['floor']}. hæðar: {s.ELITE_VARIANTS[vid]['name']}")
    where += _sources(enemy_id)
    stats = [("HP", "ódrepandi" if e.get("hp") is None else fmt_num(e["hp"])),
             ("Hraði", "kyrr" if not e.get("speed") else f"{fmt_num(e['speed'])} px/s")]
    if e.get("damage"):
        stats.append(("Damage", fmt_num(e["damage"])))
    elif e.get("steal_oil"):
        stats.append(("Stelur", f"{fmt_num(e['steal_oil'])} lýsi"))
    elif e.get("cloud_drain"):
        stats.append(("Ský", f"{MINUS}{fmt_num(e['cloud_drain'])} lýsi á s"))
    else:
        stats.append(("Damage", fmt_num(e.get("damage", 0))))
    if e.get("windup_ms"):
        stats.append(("Viðvörun", _ms(e["windup_ms"])))
    return {"name": s.ENEMY_NAMES[enemy_id], "kind": "óvinur" if floors else "sérvera",
            "where": " · ".join(where) or MISSING, "stats": stats, "elite": elite, "line": None}


def creature_ids():
    c = _cfg()
    return list(c.ENEMIES) + list(c.BOSSES)


# ══ Sannleikspróf 1 ══════════════════════════════════════════════════════
_RE_BRACES = re.compile(r"\{\{.*?\}\}")
_RE_KV = re.compile(r"(?<![\w])[A-Za-z_][\w-]*=\S+")
_STRIP = ".,;:!?()[]„“\"'*`«»‚‘’”…–—/"
_RE_SPLIT = re.compile(r"[\s–—/]+")  # „M1–M9“ og „a/b“ eru tvö orð


def literal_numbers(text, allowed):
    """[(línunúmer, orð)]: orð með tölustaf utan `{{…}}` sem eru ekki í `allowed`.
    Línur sem byrja á `@@`, `:::`, `//` og `literals:` eru teknar frá, og myndvísanir
    og lyklar á forminu `lykill=gildi` (crop=, cols=, w=, scene=…) teljast ekki."""
    allowed = set(allowed or ())
    out = []
    for no, line in enumerate(text.splitlines(), 1):
        st = line.strip()
        if st.startswith(("@@", ":::", "//", "literals:")):
            continue
        line = line.replace("\\{", "")
        line = _RE_BRACES.sub(" ", line)
        line = _RE_KV.sub(" ", line)
        for word in _RE_SPLIT.split(line):
            if not any(ch.isdigit() for ch in word):
                continue
            core = word.strip(_STRIP)
            if word in allowed or core in allowed:
                continue
            out.append((no, core or word))
    return out
