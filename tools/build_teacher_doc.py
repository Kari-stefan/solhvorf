"""Smíðar hönnunarskjal kennarans: `texti.md` -> HTML -> PDF (+ síðumyndir og skýrsla).

    .venv/Scripts/python tools/build_teacher_doc.py [--fresh] [--draft] [--no-pdf] [--text SKRÁ]

Sjá `tools/teacher_doc/SNID.md`. Skilakóðar: 0 allt stenst; 1 villur (sannleikspróf,
þáttun, texti sem skerst, rangur síðufjöldi eða síðustærð); 2 ekkert PDF (enginn
vafri eða prentun brást; HTML-ið er þá afritað í rótina).

`--draft`: sannleiksprófin vara aðeins við, staðgenglar koma í stað þess sem vantar,
dýrar mælingar koma úr skyndiminni, „UPPKAST“ í fæti og PDF-ið fer í
`build/teacher_doc/` en ekki í rót verkefnisins.
"""
from __future__ import annotations

import argparse
import datetime
import importlib
import inspect
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.teacher_doc import content as C          # noqa: E402
from tools.teacher_doc import layout as L           # noqa: E402
from tools.teacher_doc import pdf as P              # noqa: E402

TEXT = ROOT / "tools" / "teacher_doc" / "texti.md"
WORK = ROOT / "build" / "teacher_doc"
HTML_OUT = ROOT / "build" / "SOLHVORF-honnunarskjal.html"
PDF_OUT = ROOT / "SOLHVORF-honnunarskjal.pdf"
PDF_DRAFT = WORK / "SOLHVORF-honnunarskjal-UPPKAST.pdf"
HTML_FALLBACK = ROOT / "SOLHVORF-honnunarskjal.html"
MEASURE_HTML = WORK / "measure.html"
PAGES_DIR = WORK / "pages"
REPORT = WORK / "report.txt"

MAX_PAGES = 12
SMOKE_STEPS = 1800              # smoke-keyrslan sem alltaf er tekin (m.smoke_steps, m.smoke_ok)
FILL_MAX = 1.0 + 0.5 / 259      # hálfur mm í vikmörk (námundun vafrans)
FILL_WARN = 0.80
SHOT_FULL_W = 1280
SHOT_HALF_W = 640
DARK_PAD_PX = 3                 # loft kringum augun í litlu „utan ljóss“-myndinni (sprite-pixlar)
DARK_MIN_SIDE_PX = 8
LINEUP_GAP_PX = 6               # bil milli vera í `lineup:` (sprite-pixlar)
SPREAD_BELOW = 0.95             # síða sem endar undir þessu fær aukabil milli eininga
SPREAD_TARGET = 0.985           # … upp að þessari fyllingu
SPREAD_MAX_MM = 30              # mest þetta mikið aukabil á síðu
SPREAD_ROUNDS = 3               # skjámyndir í mjóum reitum: heiltöluhlutfall (nearest)
MONTHS = ("janúar", "febrúar", "mars", "apríl", "maí", "júní", "júlí", "ágúst",
          "september", "október", "nóvember", "desember")


def is_date(d: datetime.date) -> str:
    return f"{d.day}. {MONTHS[d.month - 1]} {d.year}"


def _load(name):
    """Flytur inn einingu hinna pakkanna; (eining eða None, villa)."""
    try:
        return importlib.import_module(f"tools.teacher_doc.{name}"), None
    except Exception as e:      # ImportError eða villa inni í einingunni
        return None, f"{type(e).__name__}: {e}"


# ── Resolver: allt sem kemur úr leiknum ──────────────────────────────────
class Resolver(L.PlaceholderResolver):
    def __init__(self, doc, draft=False, fresh=False):
        super().__init__()
        self.doc = doc
        self.draft = draft
        self.fresh = fresh
        self.mods = {}
        self.mod_errors = {}
        for name in ("facts", "shots", "creatures"):
            mod, err = _load(name)
            self.mods[name] = mod
            if err:
                self.mod_errors[name] = err
        self.values = {}            # segð -> gildi
        self.images = {}            # lykill -> (stærð, bæti)
        self._fit = {}
        self._missing_scenes = set()
        self.smoke_info = None
        self.notes = []

    # Villur
    def issue(self, level, line, msg):
        self.issues.append(C.Issue(level, line, msg))

    def truth(self, line, msg):
        """Sannleikspróf: villa, en aðeins viðvörun í uppkasti."""
        self.issue("warning" if self.draft else "error", line, msg)

    def _mod(self, name, line, what):
        mod = self.mods.get(name)
        if mod is None:
            self.truth(line, f"{what}: `{name}.py` vantar ({self.mod_errors.get(name, '?')})")
        return mod

    # Undirbúningur: dýrar mælingar og skjámyndir
    def prepare(self):
        facts = self.mods.get("facts")
        if facts is not None and hasattr(facts, "measure"):
            try:
                facts.measure(fresh=self.fresh, draft=self.draft)
            except Exception as e:
                self.issue("warning", 0, f"facts.measure brást: {e}")
        shots = self.mods.get("shots")
        refs = self.doc.image_refs()
        scenes = list(dict.fromkeys(r.name for r in refs if r and r.kind == "scene"))
        steps = list(dict.fromkeys([SMOKE_STEPS] + [int(r.name) for r in refs
                                                    if r and r.kind == "smoke" and r.name.isdigit()]))
        if shots is None:
            return
        try:
            known = shots.available()
        except Exception as e:
            known = set(scenes)
            self.issue("warning", 0, f"shots.available brást: {e}")
        for r in refs:
            if r and r.kind == "scene" and r.name not in known and r.name not in self._missing_scenes:
                self._missing_scenes.add(r.name)
                self.truth(r.line, f"óþekkt sena `scene={r.name}`")
        try:
            shots.ensure([s for s in scenes if s in known], steps, fresh=self.fresh)
        except Exception as e:
            self.issue("error", 0, f"shots.ensure brást: {type(e).__name__}: {str(e)[-600:]}")
        if steps:
            try:
                self.smoke_info = shots.smoke_info(SMOKE_STEPS)
                if not self.smoke_info.get("ok"):
                    self.issue("error", 0, f"--smoke {SMOKE_STEPS} brást: {self.smoke_info}")
                if facts is not None and hasattr(facts, "record_smoke"):
                    facts.record_smoke(self.smoke_info)
            except Exception as e:
                self.issue("warning", 0, f"smoke_info brást: {e}")

    # Gildi
    def value(self, expr, line):
        facts = self._mod("facts", line, f"`{{{{{expr}}}}}`")
        if facts is None:
            return f"⟨{expr}⟩"
        try:
            v = str(facts.resolve(expr))
        except Exception as e:
            self.truth(line, f"`{{{{{expr}}}}}` leysist ekki: {e}")
            return f"⟨{expr}⟩"
        self.values.setdefault(expr, (line, v))
        return v

    def try_value(self, expr):
        facts = self.mods.get("facts")
        if facts is None:
            return None
        try:
            return str(facts.resolve(expr))
        except Exception:
            return None

    def fmt_number(self, v):
        facts = self.mods.get("facts")
        if facts is not None and hasattr(facts, "fmt_num"):
            try:
                return facts.fmt_num(v)
            except Exception:
                pass
        return f"{v:g}"

    # Myndir
    def _remember(self, key, data):
        if data is not None and key not in self.images:
            self.images[key] = (L.png_size(data), len(data))

    def _creatures_call(self, kind, name, scale):
        cr = self.mods["creatures"]
        if kind == "sprite":
            return cr.sprite(name, scale=scale)
        if kind == "creature":
            return cr.creature(name, scale=scale)
        if kind == "creature_dark":
            return cr.creature_dark(name, scale=scale)
        if kind == "weapon":
            return cr.weapon(name, scale=scale)
        if kind == "garment":
            return cr.garment(name, scale=scale)
        if kind == "rune":
            return cr.rune(name, size=scale)
        if kind == "stave":
            return cr.stave(name, size=scale)
        raise ValueError(kind)

    def image(self, ref, line, width=None):
        if ref is None:
            return L.Img(None, label="?")
        label = ref.key()
        if ref.kind in ("scene", "smoke"):
            if ref.kind == "scene" and ref.name in self._missing_scenes:
                return L.Img(None, label=label)
            shots = self._mod("shots", line, f"mynd `{label}`")
            if shots is None:
                return L.Img(None, label=label)
            try:
                fn = shots.scene if ref.kind == "scene" else shots.smoke
                name = ref.name if ref.kind == "scene" else int(ref.name)
                data = fn(name, crop=ref.crop, width=width)
            except Exception as e:
                self.truth(line, f"mynd `{label}` vantar: {type(e).__name__}: {str(e)[-300:]}")
                return L.Img(None, label=label)
            w, h = L.png_size(data)
            self._remember(label + (f" w={width}" if width else ""), data)
            return L.Img(data, w, h, label)
        cr = self._mod("creatures", line, f"mynd `{label}`")
        if cr is None:
            return L.Img(None, label=label, pixel=True)
        if ref.crop:
            self.issue("warning", line, f"`crop=` er aðeins fyrir skjámyndir: `{label}`")
        try:
            if ref.kind in ("rune", "stave"):
                scale = (ref.scale or 6) * 16      # tákn: 16 px á scale-þrep (birt í hálfri stærð)
            else:
                scale = ref.scale or 6
            data = self._creatures_call(ref.kind, ref.name, scale)
        except Exception as e:
            self.truth(line, f"mynd `{label}` vantar: {type(e).__name__}: {e}")
            return L.Img(None, label=label, pixel=True)
        w, h = L.png_size(data)
        self._remember(label, data)
        # Sprites birtast í hálfri pixlastærð: hver pixill sprite-sins = scale/2 CSS px (2× upplausn).
        return L.Img(data, w, h, label, css_w=w / 2, css_h=h / 2, pixel=True)

    def _base_size(self, kind, name):
        """Stærð myndarinnar í scale 1 (px)."""
        key = (kind, name)
        if key not in self._fit:
            if kind in ("rune", "stave"):
                self._fit[key] = (1, 1)
            else:
                base = "creature" if kind == "creature_dark" else kind
                self._fit[key] = L.png_size(self._creatures_call(base, name, 1))
        return self._fit[key]

    def _fit_scale(self, kind, name, max_w, max_h=None):
        """Stærsta heiltölustækkun k (≥ 1) svo myndin passi í max_w × max_h (CSS px)."""
        w1, h1 = self._base_size(kind, name)
        max_h = max_w if max_h is None else max_h
        return max(1, int(min(max_w / w1, max_h / h1))), w1, h1

    def icon(self, ref, box_px, line):
        if ref is None:
            return L.Img(None, label="?", css_w=box_px, css_h=box_px, pixel=True)
        cr = self._mod("creatures", line, f"tákn `{ref.key()}`")
        if cr is None:
            return super().icon(ref, box_px, line)
        try:
            if ref.kind in ("rune", "stave"):
                data = self._creatures_call(ref.kind, ref.name, int(box_px * 2))
                css = box_px
                w, h = L.png_size(data)
                self._remember(f"{ref.key()} size={int(box_px * 2)}", data)
                return L.Img(data, w, h, ref.key(), css_w=css, css_h=css, pixel=True)
            if ref.kind in ("scene", "smoke"):
                return self.image(ref, line, width=SHOT_HALF_W)
            k, w1, h1 = self._fit_scale(ref.kind, ref.name, box_px)
            data = self._creatures_call(ref.kind, ref.name, k * 2)
        except Exception as e:
            self.truth(line, f"tákn `{ref.key()}` vantar: {type(e).__name__}: {e}")
            return super().icon(ref, box_px, line)
        w, h = L.png_size(data)
        self._remember(f"{ref.key()} icon×{k * 2}", data)
        return L.Img(data, w, h, ref.key(), css_w=w / 2, css_h=h / 2, pixel=True)

    def has_eyes(self, cid):
        cr = self.mods.get("creatures")
        if cr is None or not hasattr(cr, "has_eyes"):
            return True
        try:
            return bool(cr.has_eyes(cid))
        except Exception:
            return True

    def dark_fit(self, cid, max_w, max_h, line):
        """Veran utan ljóss í litlum reit: svæðið kringum augun, skorið úr `creature_dark`
        (scale 1). Stærsta heiltölustækkun sem kemst í max_w × max_h; ef augun komast ekki
        fyrir einu sinni er myndin birt í 1/d stærð (heiltöluþrep), svo hún flæðir aldrei út."""
        cr = self._mod("creatures", line, f"vera `{cid}`")
        if cr is None:
            return super().dark_fit(cid, max_w, max_h, line)
        try:
            import io
            import math
            import pygame
            img = pygame.image.load(io.BytesIO(self._creatures_call("creature_dark", cid, 1)), "dark.png")
            w, h = img.get_size()
            r = img.get_bounding_rect(min_alpha=1)
            if r.w == 0 or r.h == 0:
                r = pygame.Rect(0, 0, w, h)
            cw = r.w + 2 * DARK_PAD_PX
            ch = max(r.h + 2 * DARK_PAD_PX, min(h, DARK_MIN_SIDE_PX))
            box = pygame.Rect(0, 0, cw, ch)
            box.center = r.center
            out = pygame.Surface((cw, ch), pygame.SRCALPHA)
            out.fill((0, 0, 0, 0))
            out.blit(img, (0, 0), box)
            k = int(min(max_w / cw, max_h / ch))
            if k >= 1:
                big = pygame.transform.scale(out, (cw * k * 2, ch * k * 2))
                css_w, css_h = cw * k, ch * k
            else:
                d = math.ceil(max(cw / max_w, ch / max_h))
                big = pygame.transform.scale(out, (cw * 2, ch * 2))
                css_w, css_h = cw / d, ch / d
            buf = io.BytesIO()
            pygame.image.save(big, buf, "dark.png")
            data = buf.getvalue()
        except Exception as e:
            self.truth(line, f"augnamynd veru `{cid}` vantar: {type(e).__name__}: {e}")
            return super().dark_fit(cid, max_w, max_h, line)
        bw, bh = L.png_size(data)
        self._remember(f"creature_dark={cid} (augu)", data)
        return L.Img(data, bw, bh, f"creature_dark={cid}", css_w=css_w, css_h=css_h, pixel=True)

    def creature_fit(self, cid, max_w, max_h, line):
        cr = self._mod("creatures", line, f"vera `{cid}`")
        if cr is None:
            return super().creature_fit(cid, max_w, max_h, line)
        try:
            k, w1, h1 = self._fit_scale("creature", cid, max_w, max_h)
            data = self._creatures_call("creature", cid, k * 2)
        except Exception as e:
            self.truth(line, f"mynd veru `{cid}` vantar: {type(e).__name__}: {e}")
            return super().creature_fit(cid, max_w, max_h, line)
        w, h = L.png_size(data)
        self._remember(f"creature={cid} scale={k * 2}", data)
        return L.Img(data, w, h, f"creature={cid}", css_w=w / 2, css_h=h / 2, pixel=True)

    def lineup(self, ids, max_w, max_h, line):
        cr = self._mod("creatures", line, "`lineup:`")
        if cr is None or not hasattr(cr, "lineup"):
            return super().lineup(ids, max_w, max_h, line)
        try:
            w1, h1 = L.png_size(cr.lineup(ids, scale=1, gap=LINEUP_GAP_PX))
            k = int(min(max_w / w1, max_h / h1))
            if k >= 1:
                data = cr.lineup(ids, scale=k * 2, gap=LINEUP_GAP_PX)
                css_w, css_h = w1 * k, h1 * k
            else:
                data = cr.lineup(ids, scale=2, gap=LINEUP_GAP_PX)
                f = min(max_w / w1, max_h / h1)
                css_w, css_h = w1 * f, h1 * f
                self.issue("warning", line, "`lineup:` er of breið fyrir síðuna; birt minni en scale 1")
        except Exception as e:
            self.truth(line, f"`lineup:` brást: {type(e).__name__}: {e}")
            return super().lineup(ids, max_w, max_h, line)
        w, h = L.png_size(data)
        self._remember("lineup=" + ",".join(ids), data)
        return L.Img(data, w, h, "lineup", css_w=css_w, css_h=css_h, pixel=True)

    # Gögn
    def table(self, name, keys, line):
        facts = self._mod("facts", line, f"tafla `{name}`")
        if facts is None:
            return super().table(name, keys, line)
        try:
            return facts.table(name, **keys)
        except Exception as e:
            self.truth(line, f"tafla `{name}` brást: {type(e).__name__}: {e}")
            return super().table(name, keys, line)

    def chart(self, name, line):
        facts = self._mod("facts", line, f"súlurit `{name}`")
        if facts is None:
            return super().chart(name, line)
        try:
            return facts.chart(name)
        except Exception as e:
            self.truth(line, f"súlurit `{name}` brást: {type(e).__name__}: {e}")
            return super().chart(name, line)

    def creature_stats(self, cid, line):
        facts = self._mod("facts", line, f"tölur veru `{cid}`")
        if facts is None:
            return super().creature_stats(cid, line)
        try:
            return facts.creature_stats(cid)
        except Exception as e:
            self.truth(line, f"tölur veru `{cid}`: {type(e).__name__}: {e}")
            return super().creature_stats(cid, line)

    def palette(self, line):
        cr = self.mods.get("creatures")
        if cr is not None:
            try:
                return cr.palette()
            except Exception as e:
                self.truth(line, f"creatures.palette brást: {e}")
        else:
            self._mod("creatures", line, "litaspjald")
        return super().palette(line)

    def build_info(self):
        version = self.try_value("git.describe")
        if not version or version in ("–", "-"):
            version = _git_describe()
        return {"date": is_date(datetime.date.today()), "version": version or "", "draft": self.draft}


def _git_describe():
    try:
        r = subprocess.run(["git", "describe", "--tags"], cwd=ROOT, capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


# ── Sannleikspróf 1 og 4 ─────────────────────────────────────────────────
def truth_checks(doc, resolver):
    for line, word in C.literal_digits(doc):
        resolver.truth(line, f"tölustafur utan `{{{{…}}}}`: „{word}“ (bættu við `literals:` eða notaðu `{{{{…}}}}`)")
    shown = set()
    for _, b in doc.walk():
        if b.kind == "cards":
            for cid in b.data["ids"]:
                shown.add(cid)
                if cid not in doc.creatures:
                    resolver.truth(b.line, f"`@@ creature {cid}` vantar (veruspjald)")
        elif b.kind == "boss":
            cid = b.data["id"]
            shown.add(cid)
            if cid and cid not in doc.creatures:
                resolver.truth(b.line, f"`@@ creature {cid}` vantar (Boss-spjald)")
    for ref in doc.image_refs():
        if ref and ref.kind == "creature":
            shown.add(ref.name)
    ids = _all_creature_ids(resolver)
    if ids is not None:
        for cid in ids:
            if cid not in shown:
                resolver.truth(0, f"veran `{cid}` kemur hvergi fyrir í skjalinu")
        for cid, cr in doc.creatures.items():
            if cid not in ids:
                resolver.issue("warning", cr.line, f"`@@ creature {cid}`: ekki til í ENEMIES/BOSSES")


def _all_creature_ids(resolver):
    facts = resolver.mods.get("facts")
    try:
        if facts is not None and hasattr(facts, "creature_ids"):
            return list(facts.creature_ids())
        from solhvorf import config
        return list(config.ENEMIES) + list(config.BOSSES)
    except Exception:
        return None


# ── Skýrsla ──────────────────────────────────────────────────────────────
def write_report(ctx) -> str:
    doc, r = ctx["doc"], ctx["resolver"]
    lines = []
    add = lines.append
    add("HÖNNUNARSKJAL KENNARA · SKÝRSLA SMÍÐAR")
    add("=" * 60)
    add(f"Smíðað: {datetime.datetime.now().isoformat(timespec='seconds')}  ({ctx['seconds']:.1f} s)")
    add(f"Háttur: {'UPPKAST (--draft)' if r.draft else 'lokasmíð'}{' --fresh' if r.fresh else ''}"
        f"{' --no-pdf' if ctx['no_pdf'] else ''}")
    add(f"Texti: {ctx['text_path']}")
    add(f"HTML: {HTML_OUT}  ({HTML_OUT.stat().st_size / 1024:.0f} kB)" if HTML_OUT.exists() else "HTML: –")
    add(f"Skilakóði: {ctx['code']}")
    add("")
    add("── Einingar ──")
    for name in ("facts", "shots", "creatures"):
        add(f"  {name:10s} {'til' if r.mods.get(name) else 'VANTAR: ' + r.mod_errors.get(name, '')}")
    add("")
    add("── Vafri og PDF ──")
    b = ctx.get("browser")
    if b:
        add(f"  Vafri: {b['name']} {b['version']}  ({b['path']})")
        add(f"  Rofar: {' '.join(P.PRINT_FLAGS)}")
    for e in ctx.get("browser_errors", []):
        add(f"  Vafravilla: {e}")
    info = ctx.get("pdf_info")
    if info:
        add(f"  PDF: {ctx['pdf_path']}")
        add(f"  Síður: {info['pages']} (mest {MAX_PAGES}); stærð: "
            + ", ".join(f"{w:g} × {h:g} pt" for w, h in info["sizes"])
            + f" ({'A4' if info['a4'] else 'EKKI A4'}); {info['bytes'] / 1024:.0f} kB")
    elif not ctx["no_pdf"]:
        add("  Ekkert PDF.")
    if ctx.get("pages_method"):
        add(f"  Síðumyndir: {ctx['pages_method']} -> {PAGES_DIR} ({len(ctx.get('pages_files', []))} myndir)")
        for e in ctx.get("pages_errors", []):
            add(f"    reynt fyrst: {e}")
    add("")
    add("── Fylling síðna (hæð efnis / hæð sem er til) ──")
    for m in ctx.get("fills", []):
        page = doc.pages[m["page"] - 1] if m["page"] - 1 < len(doc.pages) else None
        name = "forsíða" if page and page.cover else (page.kafli if page else "?")
        flag = ""
        if m["fill"] > FILL_MAX:
            flag = "  <- SKERST"
        elif m["fill"] < FILL_WARN and not (page and page.cover):
            flag = "  <- hálftóm"
        extra = f"  (of breitt um {m['overflow_x']:.0f} px: {m['wide']})" if m.get("wide") else ""
        nat = ""
        natural = {n["page"]: n["fill"] for n in ctx.get("fills_natural", [])}
        if m["page"] - 1 in ctx.get("spacers", {}):
            nat = (f"  (án aukabils {100 * natural.get(m['page'], 0):.1f}%; "
                   f"+{ctx['spacers'][m['page'] - 1]:.1f} mm dreift milli eininga)")
        add(f"  {m['page']:2d}  {100 * m['fill']:5.1f}%  lína {m['line']:4d}  {name}{flag}{extra}{nat}")
    add("")
    issues = ctx["issues"]
    errs = [i for i in issues if i.level == "error"]
    warns = [i for i in issues if i.level == "warning"]
    add(f"── Villur ({len(errs)}) ──")
    for i in errs:
        add(f"  {i}")
    add(f"── Viðvaranir ({len(warns)}) ──")
    for i in warns:
        add(f"  {i}")
    add("")
    add(f"── Myndir ({len(r.images)}) ──")
    for key, ((w, h), size) in r.images.items():
        add(f"  {key:48s} {w:5d} × {h:<5d} {size / 1024:7.1f} kB")
    add("")
    add(f"── {{{{…}}}} sem voru notuð ({len(r.values)}) ──")
    for expr, (line, v) in r.values.items():
        add(f"  lína {line:4d}  {{{{{expr}}}}} = {v}")
    add("")
    facts = r.mods.get("facts")
    add("── Öll n.*, m.*, git.* með aðferð ──")
    if facts is not None and hasattr(facts, "all_values"):
        try:
            for name, d in facts.all_values().items():
                if isinstance(d, dict):
                    add(f"  {name:24s} = {d.get('value')!s:20s}  {d.get('how', '')}")
                else:
                    add(f"  {name:24s} = {d}")
        except Exception as e:
            add(f"  all_values brást: {e}")
    else:
        add("  facts vantar")
    add("")
    add("── Smoke-keyrsla ──")
    if r.smoke_info:
        si = r.smoke_info
        add(f"  main.py --smoke {si.get('steps')} --screenshot …: "
            f"{'skilakóði 0 (í lagi)' if si.get('ok') else 'BRÁST (skilakóði ekki 0)'}; {si.get('seconds', 0):.1f} s")
    else:
        add("  engin (shots vantar eða keyrslan brást)")
    add("")
    add("── Orð af literals-listanum sem komu fyrir ──")
    add("  " + (", ".join(C.used_literals(doc)) or "–"))
    unused = [w for w in doc.literals if w not in C.used_literals(doc)]
    if unused:
        add("  Á listanum en ekki notuð: " + ", ".join(unused))
    text = "\n".join(lines) + "\n"
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(text, encoding="utf-8")
    return text


# ── Aðalforritið ─────────────────────────────────────────────────────────
def build_args(argv):
    p = argparse.ArgumentParser(prog="build_teacher_doc", description="Smíðar hönnunarskjal kennarans.")
    p.add_argument("--fresh", action="store_true", help="taka allar skjámyndir og mælingar upp á nýtt")
    p.add_argument("--draft", action="store_true", help="hröð uppkastssmíði (varar aðeins við)")
    p.add_argument("--no-pdf", action="store_true", help="aðeins HTML og skýrsla")
    p.add_argument("--text", default=str(TEXT), help="annar texti en texti.md")
    return p.parse_args(argv)


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    args = build_args(argv if argv is not None else sys.argv[1:])
    t0 = time.monotonic()
    text_path = Path(args.text)
    if not text_path.is_absolute():
        text_path = (Path.cwd() / text_path).resolve()
    try:
        source = text_path.read_text(encoding="utf-8")
    except OSError as e:
        print(f"Get ekki lesið {text_path}: {e}", file=sys.stderr)
        return 1
    WORK.mkdir(parents=True, exist_ok=True)
    doc = C.parse(source, str(text_path))
    resolver = Resolver(doc, draft=args.draft, fresh=args.fresh)
    ctx = {"doc": doc, "resolver": resolver, "text_path": text_path, "no_pdf": args.no_pdf,
           "fills": [], "code": 0}
    truth_checks(doc, resolver)
    print("Undirbý mælingar og skjámyndir …", flush=True)
    resolver.prepare()
    print("Smíða HTML …", flush=True)
    html_text = L.render(doc, resolver)
    HTML_OUT.parent.mkdir(parents=True, exist_ok=True)
    HTML_OUT.write_text(html_text, encoding="utf-8")
    issues = list(doc.issues) + list(resolver.issues)
    if len(doc.pages) > MAX_PAGES:
        issues.append(C.Issue("error", doc.pages[MAX_PAGES].line, f"{len(doc.pages)} síður; mest {MAX_PAGES}"))
    code = 0
    if not args.no_pdf:
        code = _pdf_stage(ctx, html_text, issues, args.draft)
    if code == 0 and any(i.level == "error" for i in issues):
        code = 1
    ctx["issues"] = issues
    ctx["code"] = code
    ctx["seconds"] = time.monotonic() - t0
    write_report(ctx)
    errs = [i for i in issues if i.level == "error"]
    warns = [i for i in issues if i.level == "warning"]
    for i in errs[:40]:
        print(f"  {i}")
    if len(errs) > 40:
        print(f"  … og {len(errs) - 40} villur í viðbót (sjá skýrslu)")
    fills = " ".join(f"{100 * m['fill']:.0f}%" for m in ctx["fills"])
    print(f"Síður: {len(doc.pages)}  fylling: {fills or '–'}")
    print(f"{len(errs)} villur, {len(warns)} viðvaranir. HTML: {HTML_OUT}")
    if ctx.get("pdf_path"):
        print(f"PDF: {ctx['pdf_path']}  síðumyndir: {PAGES_DIR}")
    print(f"Skýrsla: {REPORT}  ({ctx['seconds']:.1f} s)  skilakóði {code}")
    return code


def _measure(ctx, html_text, browsers):
    MEASURE_HTML.write_text(L.with_measure(html_text), encoding="utf-8")
    for b in browsers:
        try:
            return P.measure(MEASURE_HTML, b)
        except Exception as e:
            ctx.setdefault("browser_errors", []).append(f"mæling með {b['name']}: {e}")
    return None


def _spacers(doc, fills) -> dict:
    """{síðuvísir: aukabil í mm} fyrir síður sem enda undir SPREAD_BELOW af hæðinni."""
    out = {}
    for m in fills:
        i = m["page"] - 1
        if i >= len(doc.pages) or doc.pages[i].cover:
            continue
        if m["fill"] < SPREAD_BELOW:
            extra = (SPREAD_TARGET - m["fill"]) * m["avail"] / L.MM
            cap = min(SPREAD_MAX_MM, L.spread_capacity(doc.pages[i]))
            if cap > 0:
                out[i] = round(min(cap, extra), 2)
    return out


def _pdf_stage(ctx, html_text, issues, draft) -> int:
    browsers = P.find_browsers()
    if not browsers:
        shutil.copyfile(HTML_OUT, HTML_FALLBACK)
        issues.append(C.Issue("error", 0, f"hvorki Chrome né Edge fannst; HTML afritað í {HTML_FALLBACK}"))
        return 2
    # Mæling; síður sem enda vel undir fæti fá aukabil milli eininga og eru mældar aftur.
    fills = _measure(ctx, html_text, browsers)
    if fills:
        spacers = _spacers(ctx["doc"], fills)
        if spacers:
            ctx["fills_natural"] = fills
            # Aukabil rýfur samfall spássía, svo útkoman er leiðrétt í nokkrum umferðum.
            for _ in range(SPREAD_ROUNDS):
                html_text = L.render(ctx["doc"], ctx["resolver"], spacers=spacers)
                again = _measure(ctx, html_text, browsers)
                if not again:
                    break
                fills = again
                off = {m["page"] - 1: (m["fill"] - SPREAD_TARGET) * m["avail"] / L.MM
                       for m in fills if m["page"] - 1 in spacers}
                if all(-0.6 <= v <= 0.1 for v in off.values()):
                    break
                spacers = {i: min(L.spread_capacity(ctx["doc"].pages[i]),
                                  max(0.0, round(spacers[i] - off.get(i, 0), 2))) for i in spacers}
            ctx["spacers"] = spacers
            HTML_OUT.write_text(html_text, encoding="utf-8")
    ctx["html_text"] = html_text
    if fills is None:
        issues.append(C.Issue("warning", 0, "mæling fyllingar brást"))
    else:
        ctx["fills"] = fills
        doc = ctx["doc"]
        for m in fills:
            page = doc.pages[m["page"] - 1] if m["page"] - 1 < len(doc.pages) else None
            if m["fill"] > FILL_MAX:
                issues.append(C.Issue("error", m["line"], f"síða {m['page']}: efni skerst "
                                      f"({100 * m['fill']:.1f}% af hæð síðunnar)"))
            elif m["fill"] < FILL_WARN and not (page and page.cover):
                issues.append(C.Issue("warning", m["line"], f"síða {m['page']} er hálftóm ({100 * m['fill']:.0f}%)"))
            if m.get("wide"):
                issues.append(C.Issue("error", m["line"], f"síða {m['page']}: efni of breitt um "
                                      f"{m['overflow_x']:.0f} px ({m['wide']})"))
    # Prentun
    target = PDF_DRAFT if draft else PDF_OUT
    try:
        browser, errs = P.print_with_any(HTML_OUT, target, browsers)
    except Exception as e:
        shutil.copyfile(HTML_OUT, HTML_FALLBACK)
        issues.append(C.Issue("error", 0, f"prentun í PDF brást: {e}; HTML afritað í {HTML_FALLBACK}"))
        return 2
    ctx["browser"] = browser
    ctx.setdefault("browser_errors", []).extend(errs)
    ctx["pdf_path"] = target
    try:
        info = P.read_pdf(target)
        ctx["pdf_info"] = info
        n_doc = len(ctx["doc"].pages)
        if info["pages"] > MAX_PAGES:
            issues.append(C.Issue("error", 0, f"PDF hefur {info['pages']} síður; mest {MAX_PAGES}"))
        if info["pages"] != n_doc:
            issues.append(C.Issue("error", 0, f"PDF hefur {info['pages']} síður en textinn {n_doc} `@@ page`"))
        if not info["a4"]:
            issues.append(C.Issue("error", 0, f"PDF-síður eru ekki A4: {info['sizes']}"))
    except Exception as e:
        issues.append(C.Issue("error", 0, f"PDF-lestur brást: {e}"))
    # Síðumyndir
    try:
        method, files, errs = P.render_pages(target, PAGES_DIR, html_text=ctx.get("html_text", html_text),
                                             browser=browser)
        ctx["pages_method"], ctx["pages_files"], ctx["pages_errors"] = method, files, errs
    except Exception as e:
        issues.append(C.Issue("warning", 0, f"síðumyndir brugðust: {e}"))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(1)
    except Exception:
        traceback.print_exc()
        sys.exit(1)
