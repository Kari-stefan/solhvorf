"""Þáttari fyrir `texti.md` (kafli 3 í `SNID.md`).

`parse(text, path)` skilar `Document`: lýsigögn (`@@ meta`), texta veruspjalda
(`@@ creature`), síður (`@@ page`) með kubbum, og lista allra villna og viðvarana
með línunúmerum. Þáttarinn hættir aldrei á fyrstu villu.

Inline-texti (feitletrun, skáletrun, `kóði`, `{{…}}`, lausnarstafir) er þáttaður
strax í `Inline.parts`, svo villur eins og `{{` án `}}` fá línunúmer.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# ── Fastar sniðsins ───────────────────────────────────────────────────────
META_KEYS = ("title", "subtitle", "doc", "literals")
CREATURE_KEYS = ("saga", "regla", "fasar")
COVER_KEYS = ("hero", "lead", "fields", "lineup")
PAGE_ATTRS = ("kafli",)

REF_KINDS = ("scene", "smoke", "sprite", "creature", "weapon", "garment", "rune", "stave")
REF_MODS = ("crop", "scale", "frame")

# Leyfðir lyklar hverrar einingar (auk myndvísunar þar sem `ref` er True).
UNITS = {
    "figure": {"keys": ("w",), "ref": True, "positional": 0},
    "figures": {"keys": ("cols", "h", "caption"), "ref": False, "positional": 0},
    "table": {"keys": None, "ref": False, "positional": 1},     # None: lyklar fara til facts.table
    "cards": {"keys": ("ids", "cols"), "ref": False, "positional": 0},
    "boss": {"keys": ("id",), "ref": True, "positional": 0},
    "flow": {"keys": (), "ref": False, "positional": 0},
    "stats": {"keys": (), "ref": False, "positional": 0},
    "timeline": {"keys": (), "ref": False, "positional": 0},
    "chart": {"keys": ("dir", "h"), "ref": False, "positional": 1},
    "palette": {"keys": (), "ref": False, "positional": 0},
    "cols": {"keys": (), "ref": False, "positional": 1},
}

ESCAPABLE = "{}*|\\`_"


# ── Gagnagerðir ───────────────────────────────────────────────────────────
@dataclass
class Issue:
    level: str          # "error" eða "warning"
    line: int
    msg: str

    def __str__(self):
        where = f"lína {self.line}" if self.line else "—"
        return f"{'VILLA' if self.level == 'error' else 'viðvörun'} ({where}): {self.msg}"


@dataclass
class ImageRef:
    kind: str
    name: str
    crop: tuple | None = None
    scale: int | None = None
    frame: bool = False
    line: int = 0

    def key(self) -> str:
        s = f"{self.kind}={self.name}"
        if self.crop:
            s += " crop=" + ",".join(str(v) for v in self.crop)
        if self.scale:
            s += f" scale={self.scale}"
        if self.frame:
            s += " frame=1"
        return s


@dataclass
class Inline:
    raw: str
    parts: list         # [("t", str) | ("expr", str) | ("code", str) | ("b", [...]) | ("i", [...])]
    line: int


@dataclass
class Block:
    kind: str
    line: int
    data: dict = field(default_factory=dict)


@dataclass
class Page:
    line: int
    cover: bool
    kafli: str = ""
    blocks: list = field(default_factory=list)
    fields: dict = field(default_factory=dict)     # forsíða: hero (ImageRef), lead (Inline), fields (list[str])


@dataclass
class Creature:
    id: str
    line: int
    fields: dict = field(default_factory=dict)     # saga/regla/fasar -> Inline


@dataclass
class Document:
    path: str = "texti.md"
    meta: dict = field(default_factory=dict)
    literals: list = field(default_factory=list)
    creatures: dict = field(default_factory=dict)
    pages: list = field(default_factory=list)
    issues: list = field(default_factory=list)
    scan: list = field(default_factory=list)       # [(lína, texti)] sem sannleiksprófið leitar í

    @property
    def errors(self):
        return [i for i in self.issues if i.level == "error"]

    @property
    def warnings(self):
        return [i for i in self.issues if i.level == "warning"]

    def walk(self):
        """Allir kubbar allra síðna, líka inni í `cols`: (síða, kubbur)."""
        for page in self.pages:
            for b in page.blocks:
                yield page, b
                if b.kind == "cols":
                    for col in b.data["columns"]:
                        for inner in col:
                            yield page, inner

    def image_refs(self):
        """Allar myndvísanir skjalsins í röð."""
        out = []
        for page in self.pages:
            if page.cover and page.fields.get("hero"):
                out.append(page.fields["hero"])
        for _, b in self.walk():
            if b.kind in ("figure", "boss") and b.data.get("ref"):
                out.append(b.data["ref"])
            elif b.kind == "figures":
                out.extend(r for r, _ in b.data["items"] if r)
        return out

    def inlines(self):
        """Öll Inline-gildi skjalsins (fyrir {{…}}-leit)."""
        out = []
        for c in self.creatures.values():
            out.extend(c.fields.values())
        for page in self.pages:
            if page.cover and page.fields.get("lead"):
                out.append(page.fields["lead"])
        for _, b in self.walk():
            out.extend(_block_inlines(b))
        return out


def _block_inlines(b):
    d = b.data
    k = b.kind
    out = []
    if k in ("heading", "para"):
        out.append(d["text"])
    elif k == "list":
        out.extend(d["items"])
    elif k == "box":
        out.extend(d["paras"])
    elif k in ("figure", "chart", "palette", "table") and d.get("caption"):
        out.append(d["caption"])
    if k == "figures":
        out.extend(c for _, c in d["items"])
        if d.get("caption"):
            out.append(d["caption"])
    if k == "table" and d.get("md"):
        out.extend(d["md"]["header"])
        for row in d["md"]["rows"]:
            out.extend(row)
    if k in ("flow", "stats", "timeline"):
        for item in d["items"]:
            out.extend(item)
    return out


# ── Inline ────────────────────────────────────────────────────────────────
def parse_inline(text: str, line: int, issues: list) -> Inline:
    """Þáttar rithátt kafla 3.2 í lista af hlutum. Villur fara í `issues`."""
    root: list = []
    stack: list = [("root", root, "")]     # (tegund, börn, opnunartákn)
    buf: list = []
    i, n = 0, len(text)

    def flush():
        if buf:
            stack[-1][1].append(("t", "".join(buf)))
            buf.clear()

    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] in ESCAPABLE:
            buf.append(text[i + 1])
            i += 2
            continue
        if text.startswith("{{", i):
            end = text.find("}}", i + 2)
            if end < 0:
                issues.append(Issue("error", line, f"`{{{{` án `}}}}`: {text[i:i + 40]!r}"))
                buf.append(text[i:])
                break
            expr = text[i + 2:end].strip()
            if not expr:
                issues.append(Issue("error", line, "tómt `{{}}`"))
            flush()
            stack[-1][1].append(("expr", expr))
            i = end + 2
            continue
        if ch == "`":
            end = text.find("`", i + 1)
            if end < 0:
                issues.append(Issue("warning", line, "` án lokunar; tekið bókstaflega"))
                buf.append(ch)
                i += 1
                continue
            flush()
            stack[-1][1].append(("code", text[i + 1:end]))
            i = end + 1
            continue
        if ch == "*":
            kind = "b" if text.startswith("**", i) else "i"
            mark = "**" if kind == "b" else "*"
            flush()
            open_kinds = [s[0] for s in stack]
            if kind in open_kinds:
                while stack[-1][0] != kind:       # loka því sem er opið innan í
                    _unclosed(stack, issues, line)
                k, children, _ = stack.pop()
                stack[-1][1].append((k, children))
            else:
                stack.append((kind, [], mark))
            i += len(mark)
            continue
        buf.append(ch)
        i += 1
    flush()
    while len(stack) > 1:
        _unclosed(stack, issues, line)
    return Inline(text, root, line)


def _unclosed(stack, issues, line):
    kind, children, mark = stack.pop()
    issues.append(Issue("warning", line, f"`{mark}` án lokunar; tekið bókstaflega"))
    stack[-1][1].append(("t", mark))
    stack[-1][1].extend(children)


def inline_exprs(parts) -> list[str]:
    out = []
    for p in parts:
        if p[0] == "expr":
            out.append(p[1])
        elif p[0] in ("b", "i"):
            out.extend(inline_exprs(p[1]))
    return out


def plain(parts) -> str:
    """Texti án sniðs (`{{x}}` verður „⟨x⟩“)."""
    out = []
    for p in parts:
        if p[0] in ("t", "code"):
            out.append(p[1])
        elif p[0] == "expr":
            out.append(f"⟨{p[1]}⟩")
        else:
            out.append(plain(p[1]))
    return "".join(out)


# ── Hjálparföll ──────────────────────────────────────────────────────────
_TOKEN = re.compile(
    r'\s*(?:([A-Za-z_][\w-]*)=(?:"((?:[^"\\]|\\.)*)"|(\S*))|"((?:[^"\\]|\\.)*)"|(\S+))')


def tokenize_args(s: str):
    """`a=1 b="x y" bert` -> [("a","1"), ("b","x y"), (None,"bert")]."""
    out = []
    pos = 0
    s = s.rstrip()
    while pos < len(s):
        m = _TOKEN.match(s, pos)
        if not m or m.end() == pos:
            break
        pos = m.end()
        if m.group(1):
            val = m.group(2) if m.group(2) is not None else m.group(3)
            out.append((m.group(1), val.replace('\\"', '"')))
        elif m.group(4) is not None:
            out.append((None, m.group(4).replace('\\"', '"')))
        elif m.group(5):
            out.append((None, m.group(5)))
    return out


def split_pipes(s: str) -> list[str]:
    """Skiptir á `|` sem er ekki lausnarstafað og ekki inni í `{{…}}`."""
    parts, buf, i, depth = [], [], 0, 0
    while i < len(s):
        if s[i] == "\\" and i + 1 < len(s):
            buf.append(s[i:i + 2])
            i += 2
            continue
        if s.startswith("{{", i):
            depth += 1
            buf.append("{{")
            i += 2
            continue
        if s.startswith("}}", i) and depth:
            depth -= 1
            buf.append("}}")
            i += 2
            continue
        if s[i] == "|" and not depth:
            parts.append("".join(buf))
            buf = []
        else:
            buf.append(s[i])
        i += 1
    parts.append("".join(buf))
    return parts


def parse_ref(tokens, line: int, issues: list, allow_extra=()) -> tuple[ImageRef | None, dict]:
    """Finnur myndvísun í lyklum. Skilar (vísun eða None, aðrir lyklar)."""
    ref = None
    mods = {}
    rest = {}
    for key, val in tokens:
        if key in REF_KINDS:
            if ref is not None:
                issues.append(Issue("error", line, f"tvær myndvísanir: `{ref.kind}=` og `{key}=`"))
                continue
            if not val:
                issues.append(Issue("error", line, f"`{key}=` án gildis"))
                continue
            ref = ImageRef(key, val, line=line)
        elif key in REF_MODS:
            mods[key] = val
        elif key is not None and key in allow_extra:
            rest[key] = val
        else:
            rest[key] = val
    if mods and ref is None:
        issues.append(Issue("error", line, f"`{', '.join(mods)}` án myndvísunar"))
    if ref is not None:
        if "crop" in mods:
            try:
                vals = tuple(int(v) for v in mods["crop"].split(","))
                if len(vals) != 4 or vals[2] <= 0 or vals[3] <= 0:
                    raise ValueError
                ref.crop = vals
            except ValueError:
                issues.append(Issue("error", line, f"`crop={mods['crop']}`: á að vera x,y,w,h"))
        if "scale" in mods:
            try:
                ref.scale = int(mods["scale"])
                if ref.scale < 1:
                    raise ValueError
            except ValueError:
                issues.append(Issue("error", line, f"`scale={mods['scale']}`: á að vera heiltala ≥ 1"))
        if "frame" in mods:
            ref.frame = mods["frame"] not in ("0", "", "false", "nei")
        if ref.kind == "smoke":
            try:
                if int(ref.name) <= 0:
                    raise ValueError
            except ValueError:
                issues.append(Issue("error", line, f"`smoke={ref.name}`: á að vera fjöldi skrefa"))
    return ref, rest


def parse_ref_text(text: str, line: int, issues: list) -> ImageRef | None:
    tokens = tokenize_args(text)
    ref, rest = parse_ref(tokens, line, issues)
    for key, val in rest.items():
        issues.append(Issue("error", line, f"óþekktur lykill í myndvísun: `{key or val}`"))
    if ref is None and not rest:
        issues.append(Issue("error", line, f"myndvísun vantar: {text.strip()!r}"))
    return ref


# ── Þáttarinn ────────────────────────────────────────────────────────────
_SECTION = re.compile(r"^@@\s*(\S+)\s*(.*)$")
_UNIT = re.compile(r"^:::\s*(\S+)\s*(.*)$")
_KEYLINE = re.compile(r"^([A-Za-zÁÉÍÓÚÝÞÆÖÐáéíóúýþæöð_][\w-]*)\s*:\s?(.*)$")
_OL = re.compile(r"^(\d+)\.\s+(.*)$")
_TABLE_SEP = re.compile(r"^\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")


def parse(text: str, path: str = "texti.md") -> Document:
    doc = Document(path=path)
    lines = text.splitlines()
    if lines and lines[0].startswith("﻿"):
        lines[0] = lines[0][1:]
    # Skipta í kafla.
    sections = []           # (tegund, rök, upphafslína, [(nr, lína)])
    preamble = []
    for nr, raw in enumerate(lines, start=1):
        line = raw.rstrip()
        if line.lstrip().startswith("//"):
            continue
        m = _SECTION.match(line)
        if m:
            sections.append((m.group(1), m.group(2), nr, []))
            continue
        if sections:
            sections[-1][3].append((nr, line))
        elif line.strip():
            preamble.append(nr)
    for nr in preamble[:1]:
        doc.issues.append(Issue("error", nr, "texti á undan fyrsta `@@`-kafla"))

    seen_meta = False
    for kind, args, nr, body in sections:
        if kind == "meta":
            if seen_meta:
                doc.issues.append(Issue("error", nr, "`@@ meta` kemur oftar en einu sinni"))
            seen_meta = True
            _parse_meta(doc, args, nr, body)
        elif kind == "creature":
            _parse_creature(doc, args, nr, body)
        elif kind == "page":
            _parse_page(doc, args, nr, body)
        else:
            doc.issues.append(Issue("error", nr, f"óþekktur kafli `@@ {kind}`"))
    if not seen_meta:
        doc.issues.append(Issue("error", 0, "`@@ meta` vantar"))
    covers = [p for p in doc.pages if p.cover]
    if len(covers) != 1:
        doc.issues.append(Issue("error", covers[1].line if len(covers) > 1 else 0,
                                f"forsíður eru {len(covers)}; á að vera nákvæmlega ein"))
    elif doc.pages[0] is not covers[0]:
        doc.issues.append(Issue("error", covers[0].line, "forsíðan á að vera fyrsta síðan"))
    if not doc.pages:
        doc.issues.append(Issue("error", 0, "engin `@@ page`"))
    return doc


def _key_lines(doc, body, allowed, where):
    """Línur `lykill: gildi` (framhaldslínur bætast við síðasta gildi)."""
    values = {}
    current = None
    for nr, line in body:
        if not line.strip():
            current = None
            continue
        m = _KEYLINE.match(line)
        if m and (m.group(1) in allowed or not line.startswith((" ", "\t"))):
            key = m.group(1)
            if key not in allowed:
                doc.issues.append(Issue("error", nr, f"óþekktur lykill `{key}` í {where}"))
                current = None
                continue
            if key in values:
                doc.issues.append(Issue("warning", nr, f"`{key}` endurtekinn í {where}"))
            values[key] = [nr, m.group(2).strip()]
            current = key
        elif current is not None:
            values[current][1] += " " + line.strip()
        else:
            doc.issues.append(Issue("error", nr, f"lína án lykils í {where}: {line.strip()[:40]!r}"))
    return values


def _parse_meta(doc, args, nr, body):
    if args.strip():
        doc.issues.append(Issue("error", nr, f"`@@ meta` tekur engin rök: {args!r}"))
    values = _key_lines(doc, body, META_KEYS, "`@@ meta`")
    for key, (line, val) in values.items():
        if key == "literals":
            doc.literals = val.split()
        else:
            doc.meta[key] = val
            doc.scan.append((line, val))
    for key in ("title", "doc"):
        if key not in doc.meta:
            doc.issues.append(Issue("warning", nr, f"`{key}:` vantar í `@@ meta`"))


def _parse_creature(doc, args, nr, body):
    cid = args.strip()
    if not cid or " " in cid:
        doc.issues.append(Issue("error", nr, f"`@@ creature` þarf eitt id: {args!r}"))
        return
    if cid in doc.creatures:
        doc.issues.append(Issue("error", nr, f"`@@ creature {cid}` kemur tvisvar"))
    cr = Creature(cid, nr)
    for key, (line, val) in _key_lines(doc, body, CREATURE_KEYS, f"`@@ creature {cid}`").items():
        doc.scan.append((line, val))
        cr.fields[key] = parse_inline(val, line, doc.issues)
    doc.creatures[cid] = cr


def _parse_page(doc, args, nr, body):
    tokens = tokenize_args(args)
    cover = False
    attrs = {}
    for key, val in tokens:
        if key is None and val == "cover":
            cover = True
        elif key in PAGE_ATTRS:
            attrs[key] = val
        else:
            doc.issues.append(Issue("error", nr, f"óþekktur lykill í `@@ page`: `{key or val}`"))
    page = Page(nr, cover, attrs.get("kafli", ""))
    if "kafli" in attrs:
        doc.scan.append((nr, attrs["kafli"]))
    if cover:
        values = _key_lines(doc, body, COVER_KEYS, "forsíðu")
        if "hero" in values:
            line, val = values["hero"]
            page.fields["hero"] = parse_ref_text(val, line, doc.issues)
        if "lead" in values:
            line, val = values["lead"]
            doc.scan.append((line, val))
            page.fields["lead"] = parse_inline(val, line, doc.issues)
        if "fields" in values:
            line, val = values["fields"]
            doc.scan.append((line, val))
            page.fields["fields"] = [f.strip() for f in val.split(",") if f.strip()]
        if "lineup" in values:
            line, val = values["lineup"]
            ids = [f.strip() for f in val.split(",") if f.strip()]
            if not ids:
                doc.issues.append(Issue("error", line, "`lineup:` án veru-id"))
            page.fields["lineup"] = ids
            page.fields["lineup_line"] = line
    else:
        if not page.kafli:
            doc.issues.append(Issue("warning", nr, "`@@ page` án `kafli=`: hausinn verður auður"))
        page.blocks = _BlockParser(doc).parse(body, in_cols=False)
    doc.pages.append(page)


class _BlockParser:
    def __init__(self, doc):
        self.doc = doc
        self.issues = doc.issues

    def err(self, line, msg):
        self.issues.append(Issue("error", line, msg))

    def inline(self, text, line, scan=True):
        if scan:
            self.doc.scan.append((line, text))
        return parse_inline(text, line, self.issues)

    def parse(self, body, in_cols):
        blocks = []
        para = []            # [(nr, texti)]
        lst = None           # Block
        box = None           # Block
        i = 0

        def end_text():
            nonlocal para, lst, box
            if para:
                text = " ".join(t.strip() for _, t in para)
                blocks.append(Block("para", para[0][0], {"text": self.inline(text, para[0][0], False)}))
                for nr, t in para:
                    self.doc.scan.append((nr, t))
                para = []
            lst = None
            box = None

        while i < len(body):
            nr, line = body[i]
            stripped = line.strip()
            if not stripped:
                end_text()
                i += 1
                continue
            if stripped.startswith(":::"):
                end_text()
                m = _UNIT.match(stripped)
                if not m:
                    self.err(nr, "`:::` án opinnar einingar")
                    i += 1
                    continue
                name = m.group(1)
                if name == "col":
                    self.err(nr, "`::: col` utan `::: cols`")
                    i += 1
                    continue
                # Safna innihaldi einingarinnar að lokalínu (hreiðrun aðeins í cols).
                depth, j, inner = 1, i + 1, []
                while j < len(body):
                    jn, jl = body[j]
                    js = jl.strip()
                    if js == ":::":
                        depth -= 1
                        if depth == 0:
                            break
                    elif js.startswith(":::") and _UNIT.match(js) and _UNIT.match(js).group(1) != "col":
                        depth += 1
                    inner.append((jn, jl))
                    j += 1
                if depth:
                    self.err(nr, f"`::: {name}` er aldrei lokað með `:::`")
                block = self.unit(name, m.group(2), nr, inner, in_cols)
                if block is not None:
                    blocks.append(block)
                i = j + 1
                continue
            if stripped.startswith("#"):
                end_text()
                hashes = len(stripped) - len(stripped.lstrip("#"))
                text = stripped[hashes:].strip()
                if hashes > 3 or not stripped[hashes:hashes + 1].isspace():
                    self.err(nr, f"ógild fyrirsögn: {stripped[:30]!r}")
                else:
                    if hashes == 1 and (blocks or in_cols):
                        self.issues.append(Issue("warning", nr, "`#` á að vera efst á síðu"))
                    blocks.append(Block("heading", nr, {"level": hashes, "text": self.inline(text, nr)}))
                i += 1
                continue
            if stripped.startswith(">"):
                danger = stripped.startswith(">!")
                text = stripped[2:] if danger else stripped[1:]
                text = text.strip()
                if box is None or box.data["danger"] != danger:
                    end_text()
                    box = Block("box", nr, {"danger": danger, "paras": [], "_buf": []})
                    blocks.append(box)
                if not text:
                    self._flush_box(box)
                else:
                    box.data["_buf"].append((nr, text))
                if i + 1 >= len(body) or not body[i + 1][1].strip().startswith(">"):
                    self._flush_box(box)
                i += 1
                continue
            m_ol = _OL.match(stripped)
            if stripped.startswith("- ") or m_ol:
                ordered = bool(m_ol) and not stripped.startswith("- ")
                text = m_ol.group(2) if ordered else stripped[2:]
                if para or box:
                    end_text()
                if lst is None or lst.data["ordered"] != ordered:
                    lst = Block("list", nr, {"ordered": ordered, "items": []})
                    blocks.append(lst)
                lst.data["items"].append(self.inline(text.strip(), nr))
                i += 1
                continue
            if lst is not None and line[:1] in (" ", "\t"):
                # Framhald listaliðar.
                last = lst.data["items"][-1]
                lst.data["items"][-1] = self.inline(last.raw + " " + stripped, last.line, False)
                self.doc.scan.append((nr, stripped))
                i += 1
                continue
            if lst is not None or box is not None:
                end_text()
            para.append((nr, stripped))
            i += 1
        end_text()
        for b in blocks:
            b.data.pop("_buf", None)
        return blocks

    def _flush_box(self, box):
        buf = box.data["_buf"]
        if buf:
            text = " ".join(t for _, t in buf)
            for nr, t in buf:
                self.doc.scan.append((nr, t))
            box.data["paras"].append(self.inline(text, buf[0][0], False))
            box.data["_buf"] = []

    # ── Einingar ──
    def unit(self, name, args, nr, inner, in_cols):
        spec = UNITS.get(name)
        if spec is None:
            self.err(nr, f"óþekkt eining `::: {name}`")
            return None
        if name == "cols" and in_cols:
            self.err(nr, "`::: cols` má ekki vera inni í `::: cols`")
            return None
        if name != "cols":
            for jn, jl in inner:
                js = jl.strip()
                if js.startswith(":::"):
                    self.err(jn, f"einingar hreiðrast ekki inni í `::: {name}`")
                    inner = [x for x in inner if not x[1].strip().startswith(":::")]
                    break
        tokens = tokenize_args(args)
        positional = [v for k, v in tokens if k is None]
        keyed = [(k, v) for k, v in tokens if k is not None]
        if len(positional) > spec["positional"]:
            self.err(nr, f"`::: {name}`: óþekkt rök {positional[spec['positional']:]}")
        positional = positional[:spec["positional"]]
        ref = None
        keys = {}
        if spec["ref"]:
            ref, rest = parse_ref(keyed, nr, self.issues)
        else:
            rest = dict(keyed)
            for k in list(rest):
                if k in REF_KINDS or k in REF_MODS:
                    self.err(nr, f"`::: {name}` tekur ekki myndvísun (`{k}=`)")
                    rest.pop(k)
        for k, v in rest.items():
            if spec["keys"] is not None and k not in spec["keys"]:
                self.err(nr, f"óþekktur lykill `{k}` í `::: {name}`")
            else:
                keys[k] = v
        return getattr(self, "u_" + name)(nr, positional, keys, ref, inner)

    def _int(self, keys, key, default, nr, lo=1, hi=99):
        if key not in keys:
            return default
        try:
            v = int(str(keys[key]).rstrip("%"))
            if not lo <= v <= hi:
                raise ValueError
            return v
        except ValueError:
            self.err(nr, f"`{key}={keys[key]}`: á að vera heiltala {lo}–{hi}")
            return default

    def _caption(self, inner):
        lines = [(n, l.strip()) for n, l in inner if l.strip()]
        if not lines:
            return None
        for n, t in lines:
            self.doc.scan.append((n, t))
        return parse_inline(" ".join(t for _, t in lines), lines[0][0], self.issues)

    def _rows(self, inner, ncols, name, nr):
        rows = []
        for n, l in inner:
            if not l.strip():
                continue
            parts = [p.strip() for p in split_pipes(l.strip())]
            if len(parts) != ncols:
                self.err(n, f"`::: {name}`: lína á að hafa {ncols} hluta aðskilda með `|`, ekki {len(parts)}")
                parts = (parts + [""] * ncols)[:ncols]
            for p in parts:
                self.doc.scan.append((n, p))
            rows.append(tuple(parse_inline(p, n, self.issues) for p in parts))
        if not rows:
            self.err(nr, f"`::: {name}` er tóm")
        return rows

    def u_figure(self, nr, pos, keys, ref, inner):
        if ref is None:
            self.err(nr, "`::: figure` án myndvísunar")
        return Block("figure", nr, {"ref": ref, "w": self._int(keys, "w", 100, nr, 10, 100),
                                    "caption": self._caption(inner)})

    def u_figures(self, nr, pos, keys, ref, inner):
        cols = self._int(keys, "cols", 2, nr, 1, 6)
        h = None
        if "h" in keys:
            try:
                h = float(keys["h"].rstrip("m"))
            except ValueError:
                self.err(nr, f"`h={keys['h']}`: á að vera tala (mm)")
        items = []
        for n, l in inner:
            if not l.strip():
                continue
            parts = split_pipes(l.strip())
            ref_text = parts[0]
            caption = "|".join(parts[1:]).strip() if len(parts) > 1 else ""
            r = parse_ref_text(ref_text, n, self.issues)
            if caption:
                self.doc.scan.append((n, caption))
            items.append((r, parse_inline(caption, n, self.issues)))
        if not items:
            self.err(nr, "`::: figures` án mynda")
        shared = None
        if keys.get("caption"):
            self.doc.scan.append((nr, keys["caption"]))
            shared = parse_inline(keys["caption"], nr, self.issues)
        return Block("figures", nr, {"cols": cols, "h": h, "items": items, "caption": shared})

    def u_table(self, nr, pos, keys, ref, inner):
        name = pos[0] if pos else None
        if name:
            return Block("table", nr, {"name": name, "keys": keys, "caption": self._caption(inner), "md": None})
        if keys:
            self.err(nr, f"handskrifuð tafla tekur enga lykla: {sorted(keys)}")
        rows, caption_lines, align = [], [], None
        header = None
        for n, l in inner:
            s = l.strip()
            if not s:
                continue
            if s.startswith("|"):
                if caption_lines:
                    self.err(n, "taflan heldur áfram á eftir myndatexta")
                if header is not None and align is None and _TABLE_SEP.match(s):
                    cells = [c.strip() for c in s.strip("|").split("|")]
                    align = ["c" if c.startswith(":") and c.endswith(":") else
                             "r" if c.endswith(":") else "l" for c in cells]
                    continue
                cells = [c.strip() for c in split_pipes(s.strip())]
                if cells and cells[0] == "":
                    cells = cells[1:]
                if cells and cells[-1] == "" and s.rstrip().endswith("|") and not s.rstrip().endswith("\\|"):
                    cells = cells[:-1]
                for c in cells:
                    self.doc.scan.append((n, c))
                parsed = [parse_inline(c, n, self.issues) for c in cells]
                if header is None:
                    header = (n, parsed)
                else:
                    if len(parsed) != len(header[1]):
                        self.err(n, f"röð hefur {len(parsed)} hólf en hausinn {len(header[1])}")
                        parsed = (parsed + [parse_inline("", n, self.issues)] * len(header[1]))[:len(header[1])]
                    rows.append(parsed)
            else:
                caption_lines.append((n, l))
        if header is None:
            self.err(nr, "`::: table` án nafns og án markdown-töflu")
            return None
        if align is None:
            self.err(header[0], "markdown-tafla: önnur lína á að vera `|---|`")
            align = ["l"] * len(header[1])
        align = (align + ["l"] * len(header[1]))[:len(header[1])]
        return Block("table", nr, {"name": None, "keys": {}, "caption": self._caption(caption_lines),
                                   "md": {"header": header[1], "align": align, "rows": rows}})

    def u_cards(self, nr, pos, keys, ref, inner):
        ids = [x.strip() for x in keys.get("ids", "").split(",") if x.strip()]
        if not ids:
            self.err(nr, "`::: cards` án `ids=`")
        self._empty(inner, "cards")
        return Block("cards", nr, {"ids": ids, "cols": self._int(keys, "cols", 3, nr, 1, 6)})

    def u_boss(self, nr, pos, keys, ref, inner):
        if not keys.get("id"):
            self.err(nr, "`::: boss` án `id=`")
        self._empty(inner, "boss")
        return Block("boss", nr, {"id": keys.get("id", ""), "ref": ref})

    def _empty(self, inner, name):
        for n, l in inner:
            if l.strip():
                self.err(n, f"`::: {name}` hefur ekkert innihald: {l.strip()[:30]!r}")
                return

    def u_flow(self, nr, pos, keys, ref, inner):
        return Block("flow", nr, {"items": self._rows(inner, 2, "flow", nr)})

    def u_stats(self, nr, pos, keys, ref, inner):
        return Block("stats", nr, {"items": self._rows(inner, 2, "stats", nr)})

    def u_timeline(self, nr, pos, keys, ref, inner):
        return Block("timeline", nr, {"items": self._rows(inner, 3, "timeline", nr)})

    def u_chart(self, nr, pos, keys, ref, inner):
        if not pos:
            self.err(nr, "`::: chart` án nafns")
        d = keys.get("dir", "v")
        if d not in ("v", "h"):
            self.err(nr, f"`dir={d}`: á að vera v eða h")
            d = "v"
        h = None
        if "h" in keys:
            try:
                h = float(keys["h"].rstrip("m"))
            except ValueError:
                self.err(nr, f"`h={keys['h']}`: á að vera tala (mm)")
        return Block("chart", nr, {"name": pos[0] if pos else "", "dir": d, "h": h,
                                   "caption": self._caption(inner)})

    def u_palette(self, nr, pos, keys, ref, inner):
        return Block("palette", nr, {"caption": self._caption(inner)})

    def u_cols(self, nr, pos, keys, ref, inner):
        ratio = (50, 50)
        if pos:
            try:
                a, b = (int(x) for x in pos[0].split("/"))
                if a <= 0 or b <= 0:
                    raise ValueError
                ratio = (a, b)
            except ValueError:
                self.err(nr, f"`::: cols {pos[0]}`: á að vera t.d. 60/40")
        parts, cur, depth = [], [], 0
        for n, l in inner:
            s = l.strip()
            m = _UNIT.match(s) if s.startswith(":::") else None
            if s == ":::":
                depth -= 1
            elif m and m.group(1) == "col" and depth == 0:
                parts.append(cur)
                cur = []
                continue
            elif m:
                depth += 1
            cur.append((n, l))
        parts.append(cur)
        if len(parts) != 2:
            self.err(nr, f"`::: cols` á að hafa nákvæmlega einn `::: col` (tvo dálka), ekki {len(parts) - 1}")
            parts = (parts + [[]])[:2] if len(parts) < 2 else [parts[0], sum(parts[1:], [])]
        columns = [self.parse(p, in_cols=True) for p in parts]
        return Block("cols", nr, {"ratio": ratio, "columns": columns})


# ── Sannleikspróf 1: tölustafir ──────────────────────────────────────────
_EXPR_SPAN = re.compile(r"\{\{.*?\}\}")
_ESC = re.compile(r"\\.")
_WORD_PART = re.compile(r"\w+(?:[.,:]\w+)*")


def literal_digits(doc: Document) -> list[tuple[int, str]]:
    """Orð með tölustaf utan `{{…}}` sem eru ekki á `literals`-listanum.

    Leitað er aðeins í texta sem birtist (`doc.scan`): einingalínur (`::: …`),
    `@@`-línur, myndvísanir og `literals:`-línan sjálf eru ekki með.
    Orð er bútað í hluta úr bókstöfum og tölustöfum („M1–M9“ -> M1, M9).
    """
    allowed = set(doc.literals)
    out = []
    seen = set()
    for line, text in doc.scan:
        text = _EXPR_SPAN.sub(" ", text)
        text = _ESC.sub(" ", text)
        for part in _WORD_PART.findall(text):
            if any(ch.isdigit() for ch in part) and part not in allowed:
                if (line, part) not in seen:
                    seen.add((line, part))
                    out.append((line, part))
    return sorted(out)


def used_literals(doc: Document) -> list[str]:
    allowed = set(doc.literals)
    found = []
    for _, text in doc.scan:
        for part in _WORD_PART.findall(_EXPR_SPAN.sub(" ", text)):
            if part in allowed and part not in found:
                found.append(part)
    return found
