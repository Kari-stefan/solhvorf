"""Tré úr `content.parse` -> ein sjálfstæð HTML-skrá (kafli 6 í `SNID.md`).

`render(doc, resolver)` skilar HTML-streng. Allt CSS er inni í skránni, allar
myndir eru `data:image/png;base64,…` og ekkert skrift er í skilaskránni
(`measure_script()` er bætt við mælieintakið eitt). Litir eru lesnir úr
`solhvorf.config` (`COLORS`, `PALETTE`, `RARITY_COLORS`) þegar CSS er smíðað.

`resolver` sér um allt sem kemur úr leiknum (gildi, myndir, töflur, verur).
`PlaceholderResolver` er grunnurinn: hann skilar staðgenglum (uppkast og próf);
alvöru útgáfan er í `tools/build_teacher_doc.py`.
"""
from __future__ import annotations

import base64
import html
import re
import struct
import zlib
from dataclasses import dataclass

from . import content as C

PNG_SIG = bytes([0x89]) + b"PNG" + bytes([13, 10, 26, 10])
MM = 96 / 25.4          # CSS px í mm
SPREAD_SLOT_MAX_MM = 6.0   # mesta aukabil milli tveggja eininga (annars losnar síðan í sundur)
TOTAL_LABELS = ("Alls", "Samtals")   # röð sem byrjar svona er samtalsröð töflu


# ── Myndir ───────────────────────────────────────────────────────────────
@dataclass
class Img:
    data: bytes | None          # PNG; None = staðgengill
    w: int = 0                  # pixlar myndarinnar
    h: int = 0
    label: str = ""             # vísunin, fyrir staðgengil og skýrslu
    css_w: float | None = None  # birtingarbreidd í CSS px (sprites: heiltölustækkun)
    css_h: float | None = None
    pixel: bool = False         # sprite/tákn (ekki skjámynd)

    def uri(self) -> str:
        return "data:image/png;base64," + base64.b64encode(self.data).decode("ascii")


def png_size(data: bytes) -> tuple[int, int]:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("ekki PNG")
    return struct.unpack(">II", data[16:24])


class PlaceholderResolver:
    """Staðgenglar fyrir allt sem kemur úr leiknum. Engin villa er skráð."""
    draft = True

    def __init__(self):
        self.issues: list = []

    # Gildi
    def value(self, expr: str, line: int) -> str:
        return f"⟨{expr}⟩"

    def try_value(self, expr: str) -> str | None:
        return None

    # Myndir
    def image(self, ref, line: int, width: int | None = None) -> Img:
        if ref is None:
            return Img(None, label="?")
        return Img(None, label=ref.key(), pixel=ref.kind not in ("scene", "smoke"))

    def icon(self, ref, box_px: int, line: int) -> Img:
        return Img(None, label=ref.key() if ref else "?", css_w=box_px, css_h=box_px, pixel=True)

    def has_eyes(self, cid: str) -> bool:
        return True

    def creature_fit(self, cid: str, max_w: float, max_h: float, line: int) -> Img:
        """Veran í ljósi, stærsta heiltölustækkun sem kemst í max_w × max_h (CSS px)."""
        return Img(None, label=cid, css_w=min(max_w, max_h), css_h=min(max_w, max_h), pixel=True)

    def dark_fit(self, cid: str, max_w: float, max_h: float, line: int) -> Img:
        """Augu verunnar utan ljóss, innan max_w × max_h (CSS px)."""
        return Img(None, label="", css_w=max_h, css_h=max_h, pixel=True)

    def lineup(self, ids: list, max_w: float, max_h: float, line: int) -> Img:
        """Verur í röð (creatures.lineup), heiltölustækkun innan max_w × max_h."""
        return Img(None, label="lineup=" + ",".join(ids), css_w=max_w, css_h=max_h / 2, pixel=True)

    # Gögn
    def table(self, name: str, keys: dict, line: int) -> dict:
        return {"columns": ["…", "…", "…"], "rows": [[f"⟨{name}⟩", "…", "…"]] * 3,
                "align": ["l", "l", "r"], "widths": [None] * 3, "note": None}

    def chart(self, name: str, line: int) -> dict:
        return {"labels": ["…"] * 6, "values": [1, 2, 3, 4, 5, 6], "unit": f"⟨{name}⟩"}

    def creature_stats(self, cid: str, line: int) -> dict:
        return {"name": cid, "kind": "…", "where": "…", "stats": [("HP", "…"), ("Damage", "…")]}

    def palette(self, line: int) -> list:
        try:
            from solhvorf import config
            out = [{"char": k, "hex": v, "name": None} for k, v in config.PALETTE.items()]
            out += [{"char": None, "hex": v, "name": k} for k, v in config.COLORS.items()]
            return out
        except Exception:
            return []

    # Lýsigögn smíðar
    def build_info(self) -> dict:
        return {"date": "", "version": "", "draft": self.draft}


# ── Litir og CSS ─────────────────────────────────────────────────────────
def _rgb(hexs: str) -> tuple[int, int, int]:
    h = hexs.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _rgba(hexs: str, a: float) -> str:
    r, g, b = _rgb(hexs)
    return f"rgba({r},{g},{b},{a:g})"


def _mix(a: str, b: str, t: float) -> str:
    ra, rb = _rgb(a), _rgb(b)
    return "#%02X%02X%02X" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


def theme() -> dict:
    """Litir skjalsins, lesnir úr config leiksins."""
    from solhvorf import config
    c = dict(config.COLORS)
    c["rarity"] = dict(config.RARITY_COLORS)
    c["palette"] = dict(config.PALETTE)
    return c


def _knot_svg(color: str) -> str:
    """Holur pixlatígull (hornhnútur spjalda í leiknum) sem SVG data-URI."""
    cells = [(2, 0), (1, 1), (3, 1), (0, 2), (4, 2), (1, 3), (3, 3), (2, 4)]
    rects = "".join(f"<rect x='{x}' y='{y}' width='1' height='1'/>" for x, y in cells)
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 5 5' shape-rendering='crispEdges' "
           f"fill='{color}'>{rects}</svg>")
    return "url(\"data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode() + "\")"


def _spark_svg(color: str) -> str:
    """Lítil gyllt stjarna (miðja skrautlínunnar undir titlum leiksins)."""
    cells = [(3, 0), (3, 1), (2, 2), (3, 2), (4, 2), (0, 3), (1, 3), (2, 3), (3, 3), (4, 3), (5, 3),
             (6, 3), (2, 4), (3, 4), (4, 4), (3, 5), (3, 6)]
    rects = "".join(f"<rect x='{x}' y='{y}' width='1' height='1'/>" for x, y in cells)
    svg = (f"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 7 7' shape-rendering='crispEdges' "
           f"fill='{color}'>{rects}</svg>")
    return "url(\"data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode() + "\")"


# ── Litbrigði sem PNG ────────────────────────────────────────────────────
# CSS-litbrigði með gegnsæi prentast misjafnlega í PDF (sum hverfa í PDF-teiknurum),
# svo allir bjarmar og dofnandi línur eru litlar PNG-myndir sem eru teygðar.
def png_rgba(w: int, h: int, pixel) -> bytes:
    """PNG (RGBA, staðalsafn) þar sem pixel(x, y) -> (r, g, b, a)."""
    rows = []
    for y in range(h):
        vals = [0]
        for x in range(w):
            vals.extend(pixel(x, y))
        rows.append(bytes(0 if v < 0 else 255 if v > 255 else int(v + 0.5) for v in vals))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))
    return (PNG_SIG + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b""))


def _url(png: bytes) -> str:
    return 'url("data:image/png;base64,' + base64.b64encode(png).decode("ascii") + '")'


def _ramp(stops, t):
    """Línuleg brúun milli (t, gildi)-stoppa; gildi er tala eða tuple."""
    if t <= stops[0][0]:
        return stops[0][1]
    for (t0, v0), (t1, v1) in zip(stops, stops[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0) if t1 > t0 else 0
            if isinstance(v0, tuple):
                return tuple(a + (b - a) * k for a, b in zip(v0, v1))
            return v0 + (v1 - v0) * k
    return stops[-1][1]


def radial_png(color, stops, base=None, size=64) -> bytes:
    """Hringbjarmi: alfa eftir fjarlægð frá miðju (0 í miðju, 1 á brún). Með `base`
    er myndin ógegnsæ (bjarminn lagður yfir grunnlit)."""
    c = _rgb(color)
    b = _rgb(base) if base else None
    half = size / 2

    def px(x, y):
        d = ((x + 0.5 - half) ** 2 + (y + 0.5 - half) ** 2) ** 0.5 / half
        a = _ramp(stops, d)
        if b:
            return tuple(bb + (cc - bb) * a for bb, cc in zip(b, c)) + (255,)
        return c + (255 * a,)
    return png_rgba(size, size, px)


def hfade_png(color, stops, w=128) -> bytes:
    """Lárétt lína (1 px há) sem dofnar eftir `stops` [(x 0..1, alfa)]."""
    c = _rgb(color)
    return png_rgba(w, 1, lambda x, y: c + (255 * _ramp(stops, (x + 0.5) / w),))


def hmix_png(a, b, stops, w=128) -> bytes:
    """Ógegnsæ lárétt brúun frá lit a til b eftir stops [(x, t)]."""
    ca, cb = _rgb(a), _rgb(b)
    return png_rgba(w, 1, lambda x, y: tuple(p + (q - p) * _ramp(stops, (x + 0.5) / w) for p, q in zip(ca, cb)) + (255,))


def page_glow_png(t) -> bytes:
    """Bakgrunnur síðu: dökkt með daufum lampabjarma efst til vinstri og bláma neðst til hægri."""
    bg, lamp, blue = _rgb(t["bg"]), _rgb(t["lamp"]), _rgb(t["palette"].get("B", t["line"]))
    w, h = 210, 297         # 1 px á mm; litamunur milli pixla er undir einu litþrepi

    def px(x, y):
        u, v = (x + 0.5) / w, (y + 0.5) / h
        d1 = (((u - 0.12) / 0.62) ** 2 + ((v - 0.0) / 0.34) ** 2) ** 0.5
        d2 = (((u - 1.0) / 0.7) ** 2 + ((v - 1.0) / 0.3) ** 2) ** 0.5
        a1 = 0.085 * max(0.0, 1 - d1) ** 1.6
        a2 = 0.20 * max(0.0, 1 - d2) ** 1.6
        col = [bb + (ll - bb) * a1 for bb, ll in zip(bg, lamp)]
        col = [cc + (b2 - cc) * a2 for cc, b2 in zip(col, blue)]
        return tuple(col) + (255,)
    return png_rgba(w, h, px)


def hero_shade_png(t) -> bytes:
    """Skuggi yfir hetjumynd forsíðu: dökknar að brúnum."""
    bg = _rgb(t["bg"])
    w, h = 192, 108

    def px(x, y):
        u, v = (x + 0.5) / w, (y + 0.5) / h
        a = max(_ramp([(0, 0.6), (0.2, 0), (0.78, 0), (1, 0.7)], v),
                _ramp([(0, 0.5), (0.12, 0), (0.88, 0), (1, 0.5)], u))
        return bg + (255 * a,)
    return png_rgba(w, h, px)


def hatch_png(t) -> bytes:
    """Skáskyggður dökkur reitur (veran sést ekki utan ljóss)."""
    line = _rgb(_mix(t["line"], "#000000", 0.35))

    def px(x, y):
        return (line if (x + y) % 4 == 0 else (0, 0, 0)) + (255,)
    return png_rgba(4, 4, px)


_ASSET_CACHE: dict = {}


def assets(t) -> dict:
    """Allar myndir CSS-ins (smíðaðar einu sinni á hvert litaþema)."""
    key = tuple(sorted((k, v) for k, v in t.items() if isinstance(v, str)))
    if key in _ASSET_CACHE:
        return _ASSET_CACHE[key]
    bg, panel, gold, lamp, line, danger = t["bg"], t["panel"], t["focus"], t["lamp"], t["line"], t["danger"]
    a = {
        "page": _url(page_glow_png(t)),
        "bowl": _url(radial_png(lamp, [(0, 0.66), (0.34, 0.40), (0.62, 0.14), (0.86, 0.03), (1, 0)], base=bg, size=160)),
        "spritebox": _url(radial_png(lamp, [(0, 0.22), (0.6, 0.06), (1, 0)], base=bg, size=128)),
        "shadow": _url(radial_png("#000000", [(0, 0.6), (0.7, 0.25), (1, 0)])),
        "lineup": _url(radial_png(lamp, [(0, 0.34), (0.4, 0.16), (0.75, 0.04), (1, 0)], size=160)),
        "orn": _url(hfade_png(gold, [(0, 1), (0.45, 0.4), (1, 0)])),
        "rule_head": _url(hmix_png(gold, line, [(0, 0.15), (0.35, 1), (1, 1)])),
        "tline": _url(hfade_png(gold, [(0, 0), (0.3, 1), (0.7, 1), (1, 0)])),
        "note": _url(hmix_png(_mix(panel, gold, 0.10), panel, [(0, 0), (0.4, 1), (1, 1)])),
        "danger": _url(hmix_png(_mix(panel, danger, 0.14), panel, [(0, 0), (0.45, 1), (1, 1)])),
        "stats": _url(png_rgba(1, 32, lambda x, y: _rgb(_mix(bg, lamp, 0.06 * (1 - y / 31))) + (255,))),
        "hero": _url(hero_shade_png(t)),
        "hatch": _url(hatch_png(t)),
        "bar_v": _url(png_rgba(1, 64, lambda x, y: _rgb(_mix(gold, _mix(t.get("fire", lamp), bg, 0.3), y / 63)) + (255,))),
        "bar_h": _url(png_rgba(64, 1, lambda x, y: _rgb(_mix(_mix(t.get("fire", lamp), bg, 0.3), gold, x / 63)) + (255,))),
    }
    _ASSET_CACHE[key] = a
    return a


def css(t: dict) -> str:
    bg, panel, panel_hi, line = t["bg"], t["panel"], t["panel_hi"], t["line"]
    text, dim, gold, lamp, danger = t["text"], t["text_dim"], t["focus"], t["lamp"], t["danger"]
    fire = t.get("fire", lamp)
    inner = _mix(line, panel, 0.35)
    body_text = _mix(text, dim, 0.12)
    knot = _knot_svg(_mix(line, dim, 0.55))
    knot_gold = _knot_svg(gold)
    spark = _spark_svg(gold)
    A = assets(t)
    gold_dim = _mix(gold, bg, 0.45)
    return f"""
@page {{ size: A4; margin: 0; }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: {bg}; }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ color: {body_text}; font-family: "Segoe UI", "Segoe UI Variable Text", Tahoma, Arial, sans-serif;
  font-size: 10.5pt; line-height: 1.4; font-kerning: normal; }}
.page {{ position: relative; width: 210mm; height: 297mm; overflow: hidden;
  background: {bg} {A['page']} 0 0 / 100% 100% no-repeat; break-after: page; page-break-after: always; }}
.page:last-child {{ break-after: auto; page-break-after: auto; }}
.pframe {{ position: absolute; left: 7mm; right: 7mm; top: 7mm; bottom: 7mm; border: 0.3mm solid {line}; }}
.pframe::before {{ content: ""; position: absolute; inset: -1.15mm;
  background: {knot} left top / 2.5mm no-repeat, {knot} right top / 2.5mm no-repeat,
              {knot} left bottom / 2.5mm no-repeat, {knot} right bottom / 2.5mm no-repeat; }}

/* Haus og fótur */
.ph {{ position: absolute; left: 15mm; right: 15mm; top: 11mm; height: 6mm; display: flex; align-items: center;
  gap: 3mm; font-family: Bahnschrift, "Segoe UI", sans-serif; font-size: 8.5pt; letter-spacing: 0.22em;
  text-transform: uppercase; color: {dim}; }}
.ph .t {{ color: {gold}; font-weight: 600; }}
.ph .rule {{ flex: 1; height: 0.3mm; background: {A['rule_head']} 0 0 / 100% 100%; }}
.ph .k {{ color: {text}; letter-spacing: 0.16em; }}
.pf {{ position: absolute; left: 15mm; right: 15mm; bottom: 10mm; height: 6mm; display: flex; align-items: center;
  gap: 3mm; font-family: Bahnschrift, "Segoe UI", sans-serif; font-size: 8.5pt; letter-spacing: 0.14em; color: {dim}; }}
.pf .rule {{ flex: 1; height: 0.25mm; background: {line}; }}
.pf .n {{ color: {text}; font-variant-numeric: tabular-nums; letter-spacing: 0.08em; }}
.pf .n b {{ color: {gold}; font-weight: 600; }}
.pf .draft {{ color: {bg}; background: {gold}; padding: 0 1.6mm; font-weight: 700; letter-spacing: 0.2em; }}

.content {{ position: absolute; left: 15mm; right: 15mm; top: 20.5mm; bottom: 19mm; overflow: hidden; }}
.flow {{ display: flow-root; }}
.flow > :first-child {{ margin-top: 0; }}

/* Fyrirsagnir */
h1 {{ font-family: Bahnschrift, "Segoe UI", sans-serif; font-weight: 600; font-size: 21pt; line-height: 1.08;
  letter-spacing: 0.055em; text-transform: uppercase; color: {gold}; margin: 0 0 1.4mm;
  text-shadow: 0 0 3mm {_rgba(lamp, 0.35)}; }}
.orn {{ position: relative; height: 2.4mm; margin: 0 0 3.6mm; }}
.orn::before {{ content: ""; position: absolute; left: 0; top: 0; width: 2.4mm; height: 2.4mm;
  background: {spark} center / contain no-repeat; }}
.orn::after {{ content: ""; position: absolute; left: 3.4mm; right: 0; top: 1.05mm; height: 0.3mm;
  background: {A['orn']} 0 0 / 100% 100%; }}
h2 {{ font-family: Bahnschrift, "Segoe UI", sans-serif; font-weight: 600; font-size: 13pt; line-height: 1.2;
  color: {lamp}; margin: 3.6mm 0 1.4mm; letter-spacing: 0.02em; }}
h2::before {{ content: ""; display: inline-block; width: 1.5mm; height: 1.5mm; background: {gold};
  transform: rotate(45deg); margin: 0 2.4mm 0.7mm 0.4mm; vertical-align: middle; }}
h3 {{ font-family: Bahnschrift, "Segoe UI", sans-serif; font-weight: 600; font-size: 9.5pt; line-height: 1.2;
  text-transform: uppercase; letter-spacing: 0.16em; color: {dim}; margin: 3mm 0 1.1mm; }}

p {{ margin: 0 0 2mm; max-width: 166mm; }}
strong {{ color: {text}; font-weight: 600; }}
em {{ color: {text}; }}
code {{ font-family: Consolas, "Cascadia Mono", monospace; font-size: 0.86em; color: {lamp};
  background: {panel_hi}; border: 0.2mm solid {line}; border-radius: 0.6mm; padding: 0 0.6mm; }}
ul, ol {{ margin: 0 0 2.2mm; padding: 0; list-style: none; max-width: 166mm; }}
li {{ position: relative; padding-left: 5mm; margin: 0 0 0.8mm; }}
ul > li::before {{ content: ""; position: absolute; left: 1mm; top: 0.62em; width: 1.3mm; height: 1.3mm;
  border: 0.25mm solid {gold}; transform: rotate(45deg); }}
ol {{ counter-reset: li; }}
ol > li {{ counter-increment: li; }}
ol > li::before {{ content: counter(li); position: absolute; left: 0; top: 0; width: 3.6mm; text-align: right;
  font-family: Bahnschrift, sans-serif; font-weight: 600; color: {gold}; }}

/* Kassar */
.box {{ position: relative; background: {panel} {A['note']} 0 0 / 100% 100%; border: 0.25mm solid {line};
  border-left: 0.9mm solid {gold}; padding: 2.2mm 4mm 2.2mm 4.2mm; margin: 2.2mm 0 3mm; }}
.box p {{ margin: 0 0 1.1mm; max-width: none; }}
.box p:last-child {{ margin-bottom: 0; }}
.box.danger {{ border-left-color: {danger}; background: {panel} {A['danger']} 0 0 / 100% 100%; }}

/* Spjald í stíl leiksins: tvöfaldur rammi og hornhnútar */
.frame {{ position: relative; background: {panel}; border: 0.3mm solid {line}; }}
.frame::after {{ content: ""; position: absolute; inset: 0.9mm; border: 0.25mm solid {inner}; pointer-events: none; }}
.frame::before {{ content: ""; position: absolute; inset: 0.35mm; pointer-events: none; z-index: 2;
  background: {knot} left top / 1.9mm no-repeat, {knot} right top / 1.9mm no-repeat,
              {knot} left bottom / 1.9mm no-repeat, {knot} right bottom / 1.9mm no-repeat; }}
.frame.gold {{ border-color: {gold_dim}; background: {panel_hi}; }}
.frame.gold::after {{ border-color: {_mix(gold, panel_hi, 0.72)}; }}
.frame.gold::before {{ background: {knot_gold} left top / 1.9mm no-repeat, {knot_gold} right top / 1.9mm no-repeat,
  {knot_gold} left bottom / 1.9mm no-repeat, {knot_gold} right bottom / 1.9mm no-repeat; }}

/* Myndir */
figure {{ margin: 2.2mm 0 3.2mm; }}
.shot {{ display: block; width: 100%; height: auto; image-rendering: pixelated; border: 0.3mm solid {line};
  background: #000; }}
.pix {{ image-rendering: pixelated; display: block; }}
figcaption, .cap {{ font-size: 9pt; line-height: 1.32; color: {dim}; margin-top: 1.2mm; }}
figcaption strong, .cap strong {{ color: {_mix(text, dim, 0.2)}; }}
figcaption .fn, .cap .fn {{ font-family: Bahnschrift, sans-serif; font-weight: 600; color: {gold};
  letter-spacing: 0.06em; margin-right: 1.4mm; }}
.figwrap {{ margin-left: auto; margin-right: auto; }}
.figs {{ display: grid; gap: 3.2mm; margin: 2.2mm 0 3.2mm; }}
.figs figure {{ margin: 0; }}
figure.figrow {{ margin: 2.2mm 0 3.2mm; }}
figure.figrow .figs {{ margin: 0; }}
.spritebox {{ display: flex; align-items: center; justify-content: center;
  background: {bg} {A['spritebox']} center / 100% 140% no-repeat; border: 0.3mm solid {line}; padding: 2mm; }}
.phimg {{ display: flex; align-items: center; justify-content: center; text-align: center;
  background: repeating-linear-gradient(135deg, {panel_hi} 0 2mm, {panel} 2mm 4mm); border: 0.3mm dashed {dim};
  color: {dim}; font-family: Consolas, monospace; font-size: 8pt; padding: 1mm; aspect-ratio: 16 / 9; width: 100%;
  overflow: hidden; }}
.phimg.sq {{ aspect-ratio: 1 / 1; font-size: 6pt; }}

/* Töflur: ein gerð alls staðar */
.tbl {{ margin: 2mm 0 3mm; }}
table {{ width: 100%; border-collapse: collapse; font-size: 9pt; line-height: 1.26; }}
thead th {{ font-family: Bahnschrift, "Segoe UI", sans-serif; font-weight: 600; font-size: 8pt;
  text-transform: uppercase; letter-spacing: 0.12em; color: {dim}; text-align: left; padding: 0 1.8mm 1.1mm;
  border-bottom: 0.35mm solid {gold}; white-space: nowrap; vertical-align: bottom; }}
tbody td {{ padding: 0.75mm 1.8mm; border-bottom: 0.2mm solid {line}; vertical-align: middle; color: {body_text}; }}
tbody tr:nth-child(even) td {{ background: {_mix(bg, panel_hi, 0.55)}; }}
tbody tr:last-child td {{ border-bottom: 0.3mm solid {line}; }}
tbody tr.total td {{ font-weight: 600; color: {text}; border-top: 0.35mm solid {gold_dim}; background: transparent; }}
th:first-child, td:first-child {{ padding-left: 1mm; }}
th.r, td.r {{ text-align: right; font-variant-numeric: tabular-nums; }}
th.c, td.c {{ text-align: center; }}
td.ic {{ width: 1%; padding-right: 0.6mm; }}
table.md tbody td {{ vertical-align: top; }}
table.md tbody td:first-child {{ color: {text}; font-weight: 600; }}
td.ic img, td.ic .phimg {{ margin: 0 auto; }}
td .icrow {{ display: flex; align-items: center; gap: 2mm; }}
td strong {{ color: {text}; }}
.tbl .note {{ font-size: 9pt; color: {dim}; margin-top: 1.1mm; }}

/* Veruspjöld */
.cards {{ display: grid; gap: 2.4mm; margin: 1.6mm 0 2.4mm; }}
.card {{ display: grid; column-gap: 2.6mm; padding: 2.3mm 2.6mm 2.2mm; align-content: start; }}
.card .cl {{ display: flex; flex-direction: column; gap: 1.1mm; }}
.bowl {{ position: relative; flex: none; display: flex; align-items: flex-end; justify-content: center;
  background: {bg} {A['bowl']} center 40% / 125% 120% no-repeat; border: 0.25mm solid {_mix(line, lamp, 0.12)};
  padding-bottom: 1.2mm; overflow: hidden; }}
.bowl::after {{ content: ""; position: absolute; left: 20%; right: 20%; bottom: 0.7mm; height: 1.6mm;
  background: {A['shadow']} center / 100% 100% no-repeat; }}
.bowl img {{ position: relative; z-index: 1; }}
.dk {{ display: flex; flex-wrap: wrap; align-items: center; gap: 0.8mm 1.2mm; }}
.dk .db {{ flex: none; background: #000; border: 0.2mm solid {line}; display: flex; align-items: center; justify-content: center;
  overflow: hidden; }}
.sp {{ height: 0; }}
.dk .db.none {{ background: #000 {A['hatch']} 0 0 / 1.1mm 1.1mm repeat; image-rendering: pixelated; }}
.dk span {{ font-size: 7pt; line-height: 1.1; color: {dim}; letter-spacing: 0.04em; }}
.card .cr {{ min-width: 0; }}
.card .nm {{ font-family: Bahnschrift, "Segoe UI", sans-serif; font-weight: 600; font-size: 12pt; line-height: 1.1;
  color: {text}; letter-spacing: 0.02em; }}
.kd {{ font-size: 8pt; line-height: 1.25; color: {dim}; margin: 0.4mm 0 1.2mm; }}
.kd .kk {{ font-family: Bahnschrift, sans-serif; font-weight: 600; color: {lamp}; text-transform: uppercase;
  letter-spacing: 0.1em; font-size: 7.5pt; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 0.9mm; }}
.chip {{ font-size: 8pt; line-height: 1; padding: 0.75mm 1.2mm; background: {bg}; border: 0.2mm solid {line};
  color: {text}; white-space: nowrap; font-variant-numeric: tabular-nums; }}
.chip b {{ font-family: Bahnschrift, sans-serif; font-weight: 600; color: {dim}; letter-spacing: 0.05em;
  margin-right: 0.8mm; font-size: 7.5pt; }}
.card .saga {{ font-style: italic; color: {_mix(text, dim, 0.3)}; font-size: 9pt; line-height: 1.3; margin: 1.5mm 0 0; }}
.card .regla {{ grid-column: 1 / -1; font-size: 9pt; line-height: 1.3; margin: 1.8mm 0 0; padding-top: 1.4mm;
  border-top: 0.2mm solid {line}; max-width: none; }}
.lblg {{ font-family: Bahnschrift, sans-serif; font-weight: 600; font-size: 7.5pt; letter-spacing: 0.16em;
  text-transform: uppercase; color: {gold}; margin-right: 1.4mm; }}

/* Boss */
.boss {{ display: grid; grid-template-columns: 31mm 1fr 64mm; column-gap: 3.2mm; padding: 3mm 3.2mm 2.6mm; margin: 2mm 0 2.8mm; }}
.boss .cl {{ display: flex; flex-direction: column; gap: 1.2mm; }}
.boss .nm {{ font-family: Bahnschrift, sans-serif; font-weight: 600; font-size: 15pt; color: {gold}; line-height: 1.05;
  letter-spacing: 0.04em; text-transform: uppercase; text-shadow: 0 0 2.5mm {_rgba(lamp, 0.35)}; }}
.boss .quote {{ font-style: italic; color: {lamp}; font-size: 10pt; margin: 1.4mm 0 0; }}
.boss .quote::before {{ content: "„"; }}
.boss .quote::after {{ content: "“"; }}
.boss .saga {{ font-style: italic; color: {_mix(text, dim, 0.3)}; font-size: 9pt; line-height: 1.3; margin: 1.2mm 0 0; }}
.boss .bb {{ grid-column: 1 / -1; margin-top: 2mm; padding-top: 1.5mm; border-top: 0.2mm solid {_mix(gold, panel_hi, 0.75)};
  display: grid; grid-template-columns: 1fr 1fr; column-gap: 5mm; }}
.boss .bb p {{ font-size: 9pt; line-height: 1.3; margin: 0; max-width: none; }}
.boss .bb p.only {{ grid-column: 1 / -1; }}

/* Flæðirit */
.flowchart {{ display: flex; align-items: stretch; margin: 2mm 0 3mm; }}
.flowchart .st {{ flex: 1 1 0; padding: 2.1mm 2.3mm 2mm; min-width: 0; }}
.flowchart .st .h {{ font-family: Bahnschrift, sans-serif; font-weight: 600; font-size: 9.5pt; letter-spacing: 0.1em;
  text-transform: uppercase; color: {gold}; line-height: 1.15; margin-bottom: 0.8mm; }}
.flowchart .st .d {{ font-size: 9pt; line-height: 1.26; color: {body_text}; }}
.flowchart .ar {{ flex: none; width: 4.6mm; display: flex; align-items: center; justify-content: center; }}
.flowchart .ar svg {{ width: 3.2mm; height: 3.6mm; }}

/* Tölur */
.stats {{ display: grid; margin: 2.6mm 0 3.2mm; border-top: 0.25mm solid {line}; border-bottom: 0.25mm solid {line};
  background: {A['stats']} 0 0 / 100% 100%; }}
.stats {{ align-items: start; }}
.stats .s {{ text-align: center; padding: 2.4mm 1mm 2mm; position: relative; align-self: stretch; }}
.stats .s + .s::before {{ content: ""; position: absolute; left: 0; top: 22%; bottom: 22%; width: 0.25mm; background: {line}; }}
.stats .v {{ font-family: Bahnschrift, "Segoe UI", sans-serif; font-weight: 600; font-size: 22pt; line-height: 1.05; height: 8.2mm;
  color: {gold}; text-shadow: 0 0 3mm {_rgba(lamp, 0.4)}; font-variant-numeric: tabular-nums; white-space: nowrap; }}
.stats .l {{ font-size: 7.5pt; letter-spacing: 0.1em; text-transform: uppercase; color: {dim}; margin-top: 1mm; line-height: 1.25; }}

/* Tímalína */
.tl {{ position: relative; margin: 1.6mm 0 3mm; padding-left: 5.2mm; }}
.tl::before {{ content: ""; position: absolute; left: 1.45mm; top: 1.6mm; bottom: 2mm; width: 0.3mm; background: {gold_dim}; }}
.tl .it {{ position: relative; margin-bottom: 1.8mm; font-size: 9pt; line-height: 1.3; }}
.tl .it::before {{ content: ""; position: absolute; left: -4.75mm; top: 1.1mm; width: 1.8mm; height: 1.8mm; background: {bg};
  border: 0.35mm solid {gold}; transform: rotate(45deg); }}
.tl .hd {{ font-size: 10pt; }}
.tl .mk {{ font-family: Bahnschrift, sans-serif; font-weight: 600; color: {gold}; letter-spacing: 0.04em; margin-right: 1.6mm; }}
.tl .tt {{ color: {text}; font-weight: 600; }}
.tl .tx {{ color: {body_text}; margin-top: 0.3mm; }}

/* Súlurit */
.chart {{ margin: 2mm 0 1mm; padding: 2.8mm 3.4mm 2.4mm; }}
.chart .unit {{ font-family: Bahnschrift, sans-serif; font-size: 8pt; letter-spacing: 0.14em; text-transform: uppercase;
  color: {dim}; margin-bottom: 1.4mm; }}
.bars {{ display: flex; align-items: flex-end; gap: 1.4mm; border-bottom: 0.3mm solid {line}; position: relative; }}
.bars .b {{ flex: 1 1 0; display: flex; flex-direction: column; justify-content: flex-end; align-items: stretch; height: 100%; min-width: 0; }}
.bars .bv {{ font-size: 7.5pt; text-align: center; color: {text}; font-variant-numeric: tabular-nums; margin-bottom: 0.6mm; white-space: nowrap; }}
.bars .bb {{ background: {A['bar_v']} 0 0 / 100% 100%; border-top: 0.4mm solid #FFF1B8; }}
.blabels {{ display: flex; gap: 1.4mm; margin-top: 1mm; }}
.blabels span {{ flex: 1 1 0; text-align: center; font-size: 7.5pt; color: {dim}; white-space: nowrap; min-width: 0; overflow: hidden; }}
.hbars .row {{ display: grid; grid-template-columns: 22mm 1fr; align-items: center; gap: 2mm; margin-bottom: 1mm; font-size: 9pt; }}
.hbars .lb {{ color: {dim}; text-align: right; white-space: nowrap; overflow: hidden; }}
.hbars .tr {{ display: flex; align-items: center; gap: 1.5mm; }}
.hbars .bb {{ height: 3.4mm; background: {A['bar_h']} 0 0 / 100% 100%; border-right: 0.4mm solid #FFF1B8; }}
.hbars .bv {{ font-size: 8.5pt; color: {text}; font-variant-numeric: tabular-nums; }}

/* Litaspjald */
.pal {{ margin: 2mm 0 2.4mm; }}
.pal h4 {{ font-family: Bahnschrift, sans-serif; font-weight: 600; font-size: 8pt; letter-spacing: 0.16em;
  text-transform: uppercase; color: {dim}; margin: 0 0 1.2mm; }}
.swatches {{ display: grid; gap: 1.3mm; margin-bottom: 2.4mm; }}
.sw {{ font-size: 7.5pt; line-height: 1.15; min-width: 0; }}
.sw .c.n {{ font-family: "Segoe UI", sans-serif; font-weight: 600; font-size: 7pt; white-space: nowrap; overflow: hidden; }}
.sw .c {{ height: 6mm; border: 0.25mm solid {line}; display: flex; align-items: flex-end; padding: 0.5mm 0.9mm;
  font-family: Consolas, monospace; font-size: 9pt; font-weight: 700; }}
.sw .hx {{ font-family: Consolas, monospace; color: {dim}; margin-top: 0.5mm; font-size: 7pt; }}
.sw .nm {{ color: {text}; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 7.5pt; margin-top: 0.5mm; }}

/* Dálkar */
.cols {{ display: grid; column-gap: 6mm; margin: 0; align-items: start; }}
.cols > .col > :first-child {{ margin-top: 0; }}
.cols p, .cols ul, .cols ol {{ max-width: none; }}

/* Forsíða */
.page.cover .content {{ inset: 0; }}
.page.cover .flow {{ position: absolute; inset: 0; display: flex; flex-direction: column; }}
.cover .top {{ position: relative; text-align: center; padding-top: 21mm; margin-bottom: 8mm; }}
.cover .kick {{ font-family: Bahnschrift, sans-serif; font-weight: 600; font-size: 10pt; letter-spacing: 0.5em;
  text-transform: uppercase; color: {gold}; padding-left: 0.5em; }}
.cover .title {{ margin-top: 2mm; font-family: Bahnschrift, "Segoe UI", sans-serif;
  font-weight: 700; font-size: 60pt; line-height: 1; letter-spacing: 0.05em; color: {_mix(text, '#FFFFFF', 0.3)};
  text-shadow: 0 0 1.2mm {_rgba(lamp, 0.95)}, 0 0 4mm {_rgba(lamp, 0.75)}, 0 0 10mm {_rgba(fire, 0.5)}, 0 0 18mm {_rgba(fire, 0.3)}; }}
.cover .tline {{ position: relative; width: 110mm; margin: 3.5mm auto 0; height: 4mm; }}
.cover .tline::before {{ content: ""; position: absolute; left: 0; width: 50mm; top: 1.85mm; height: 0.3mm;
  background: {A['tline']} 0 0 / 200% 100%; }}
.cover .tline::after {{ content: ""; position: absolute; right: 0; width: 50mm; top: 1.85mm; height: 0.3mm;
  background: {A['tline']} 100% 0 / 200% 100%; }}
.cover .tline i {{ position: absolute; left: 50%; top: 0; width: 4mm; height: 4mm; margin-left: -2mm;
  background: {spark} center / contain no-repeat; }}
.cover .sub {{ margin-top: 2.2mm; font-size: 14pt; font-style: italic; color: {lamp}; letter-spacing: 0.04em; }}
.cover .hero {{ position: relative; flex: none; width: 100%; overflow: hidden; background: #000;
  border-top: 0.3mm solid {gold_dim}; border-bottom: 0.3mm solid {gold_dim}; }}
.cover .hero img {{ width: 100%; height: auto; image-rendering: pixelated; display: block; }}
.cover .hero::after {{ content: ""; position: absolute; inset: 0; background: {A['hero']} 0 0 / 100% 100%; }}
.cover .lower {{ flex: 1 1 auto; min-height: 0; overflow: hidden; display: flex; flex-direction: column;
  justify-content: space-evenly; align-items: center; padding: 2mm 0 1mm; }}
.cover .lead {{ width: 158mm; text-align: center; font-size: 12pt; line-height: 1.5; color: {text}; }}
.cover .lineup {{ position: relative; display: flex; justify-content: center; align-items: flex-end;
  padding: 3mm 12mm 2.4mm; }}
.cover .lineup::before {{ content: ""; position: absolute; left: 0; right: 0; top: -2mm; bottom: -3mm;
  background: {A['lineup']} center / 100% 100% no-repeat; }}
.cover .lineup::after {{ content: ""; position: absolute; left: 8mm; right: 8mm; bottom: 2.2mm; height: 0.3mm;
  background: {A['tline']} 0 0 / 100% 100%; }}
.cover .lineup img {{ position: relative; z-index: 1; }}
.cover .fields {{ width: 134mm; display: grid; row-gap: 6mm; }}
.cover .fl {{ display: grid; grid-template-columns: 24mm 1fr; align-items: end; column-gap: 3mm; }}
.cover .fl .n {{ font-family: Bahnschrift, sans-serif; font-weight: 600; font-size: 9pt; letter-spacing: 0.22em;
  text-transform: uppercase; color: {gold}; padding-bottom: 0.6mm; }}
.cover .fl .ln {{ height: 8mm; border-bottom: 0.35mm solid {_mix(text, dim, 0.5)}; }}
.cover .foot {{ position: relative; margin: 0 15mm 12mm; display: flex; justify-content: space-between;
  align-items: flex-end; font-size: 8.5pt; color: {dim}; gap: 6mm; }}
.cover .foot .m b {{ color: {text}; font-weight: 600; }}
.cover .foot .m span {{ color: {gold}; margin: 0 1.6mm; }}
.cover .foot .gen {{ text-align: right; max-width: 92mm; }}
.cover .draftmark {{ position: absolute; right: 15mm; top: 12mm; color: {bg}; background: {gold}; font-family: Bahnschrift, sans-serif;
  font-weight: 700; letter-spacing: 0.2em; font-size: 8.5pt; padding: 0.4mm 1.6mm; }}
"""


# ── Smíði ────────────────────────────────────────────────────────────────
def esc(s) -> str:
    return html.escape(str(s), quote=True)



class Renderer:
    def __init__(self, doc: C.Document, resolver, theme_colors: dict | None = None, spacers: dict | None = None):
        self.doc = doc
        self.spacers = spacers or {}        # síðuvísir -> aukabil (mm) sem dreifist milli eininga
        self.r = resolver
        self.t = theme_colors or theme()
        self.fig_no = 0
        self.page_no = 0
        self.pages_total = len(doc.pages)
        self.draft = getattr(resolver, "draft", False)
        self.in_cols = False

    # Inline
    def inline(self, il) -> str:
        if il is None:
            return ""
        if isinstance(il, str):
            il = C.parse_inline(il, 0, [])
        return self._parts(il.parts, il.line)

    def _parts(self, parts, line) -> str:
        out = []
        for p in parts:
            k = p[0]
            if k == "t":
                out.append(esc(p[1]))
            elif k == "code":
                out.append(f"<code>{esc(p[1])}</code>")
            elif k == "expr":
                out.append(esc(self.r.value(p[1], line)))
            elif k == "b":
                out.append(f"<strong>{self._parts(p[1], line)}</strong>")
            elif k == "i":
                out.append(f"<em>{self._parts(p[1], line)}</em>")
        return "".join(out)

    def cell(self, value, line) -> str:
        """Hólf úr facts-töflu: strengur með rithætti 3.2 eða {"img", "text"}."""
        if isinstance(value, dict):
            ref = C.parse_ref_text(value.get("img", ""), line, self.r.issues) if value.get("img") else None
            txt = self.inline(C.parse_inline(str(value.get("text", "")), line, self.r.issues))
            if ref is None:
                return txt
            box = {"rune": 19, "stave": 19, "garment": 28}.get(ref.kind, 22)
            icon = self.img_tag(self.r.icon(ref, box, line))
            if not txt:
                return icon
            return f'<span class="icrow">{icon}<span>{txt}</span></span>'
        if value is None:
            return ""
        return self.inline(C.parse_inline(str(value), line, self.r.issues))

    # Myndir
    def img_tag(self, img: Img, cls: str = "pix", style: str = "") -> str:
        if img.data is None:
            w = f"width:{img.css_w:.2f}px;height:{img.css_h:.2f}px;" if img.css_w else ""
            sq = " sq" if img.pixel else ""
            return f'<div class="phimg{sq}" style="{w}{style}">{esc(img.label)}</div>'
        size = ""
        if img.css_w:
            size = f' style="width:{img.css_w:.2f}px;height:{img.css_h:.2f}px;{style}"'
        elif style:
            size = f' style="{style}"'
        return f'<img class="{cls}" src="{img.uri()}" width="{img.w}" height="{img.h}" alt="{esc(img.label)}"{size}>'

    def shot_or_sprite(self, ref, line, fixed_h=None, narrow=False) -> str:
        width = 640 if (narrow or self.in_cols) and ref and ref.kind in ("scene", "smoke") else None
        img = self.r.image(ref, line, width=width) if width else self.r.image(ref, line)
        if img.data is None:
            return f'<div class="phimg">{esc(img.label)}</div>'
        if img.pixel:
            inner = self.img_tag(img, "pix")
            st = f' style="height:{fixed_h}mm"' if fixed_h else ""
            return f'<div class="spritebox"{st}>{inner}</div>'
        # Skjámyndir halda hlutföllum skurðarins (engin object-fit: cover); `h` gildir aðeins um sprites.
        return self.img_tag(img, "shot")

    def caption(self, il, numbered=True) -> str:
        if il is None or not il.raw.strip():
            return ""
        num = ""
        if numbered:
            self.fig_no += 1
            num = f'<span class="fn">Mynd {self.fig_no}</span>'
        return f"<figcaption>{num}{self.inline(il)}</figcaption>"

    # Kubbar
    def blocks(self, blocks) -> str:
        return "\n".join(self.block(b) for b in blocks)

    def block(self, b) -> str:
        return getattr(self, "b_" + b.kind)(b)

    def b_heading(self, b):
        lvl = b.data["level"]
        h = f"<h{lvl}>{self.inline(b.data['text'])}</h{lvl}>"
        if lvl == 1:
            h += '<div class="orn"></div>'
        return h

    def b_para(self, b):
        return f"<p>{self.inline(b.data['text'])}</p>"

    def b_list(self, b):
        tag = "ol" if b.data["ordered"] else "ul"
        items = "".join(f"<li>{self.inline(i)}</li>" for i in b.data["items"])
        return f"<{tag}>{items}</{tag}>"

    def b_box(self, b):
        kind = "danger" if b.data["danger"] else "note"
        paras = "".join(f"<p>{self.inline(p)}</p>" for p in b.data["paras"])
        return f'<div class="box {kind}">{paras}</div>'

    @staticmethod
    def _is_shot(ref):
        return bool(ref) and ref.kind in ("scene", "smoke")

    def b_figure(self, b):
        d = b.data
        body = self.shot_or_sprite(d["ref"], b.line, narrow=d["w"] <= 50)
        style = f' style="width:{d["w"]}%"' if d["w"] != 100 else ""
        cap = self.caption(d["caption"], numbered=self._is_shot(d["ref"]))
        return f'<figure class="figwrap"{style}>{body}{cap}</figure>'

    def b_figures(self, b):
        d = b.data
        shared = d.get("caption")
        items = []
        for ref, cap in d["items"]:
            body = self.shot_or_sprite(ref, b.line, d["h"], narrow=d["cols"] >= 2)
            numbered = self._is_shot(ref) and not shared
            items.append(f"<figure>{body}{self.caption(cap, numbered=numbered)}</figure>")
        grid = f'<div class="figs" style="grid-template-columns:repeat({d["cols"]},1fr)">{"".join(items)}</div>'
        if shared:
            any_shot = any(self._is_shot(r) for r, _ in d["items"])
            return f'<figure class="figrow">{grid}{self.caption(shared, numbered=any_shot)}</figure>'
        return grid

    def b_table(self, b):
        d = b.data
        if d["md"]:
            md = d["md"]
            cols = [self.inline(h) for h in md["header"]]
            rows = [[self.inline(c) for c in row] for row in md["rows"]]
            align, widths, note = md["align"], [None] * len(cols), None
        else:
            data = self.r.table(d["name"], d["keys"], b.line)
            if not data:
                return ""
            cols = [esc(c) for c in data.get("columns", [])]
            n = len(cols)
            rows = [[self.cell(c, b.line) for c in row] for row in data.get("rows", [])]
            align = list(data.get("align") or ["l"] * n)
            widths = list(data.get("widths") or [None] * n)
            note = data.get("note")
            align = (align + ["l"] * n)[:n]
            widths = (widths + [None] * n)[:n]
        # Táknadálkur: fyrsti dálkur sem er aðeins mynd fær þröngan reit.
        icon_col = [all(r and isinstance(r[0], str) and r[0].startswith(('<img', '<div class="phimg')) for r in rows[:1])]
        head = "".join(
            f'<th class="{align[i]}"' + (f' style="width:{widths[i]}"' if widths[i] else "") + f">{c}</th>"
            for i, c in enumerate(cols))
        body_rows = []
        for row in rows:
            tds = []
            for i, c in enumerate(row):
                cls = align[i] if i < len(align) else "l"
                if i == 0 and c.startswith(("<img", '<div class="phimg')) and icon_col[0]:
                    cls += " ic"
                tds.append(f'<td class="{cls}">{c}</td>')
            total = bool(row) and re.sub(r"<[^>]+>", "", row[0]).strip() in TOTAL_LABELS
            body_rows.append(("<tr class=\"total\">" if total else "<tr>") + "".join(tds) + "</tr>")
        cap = ""
        if note:
            cap += f'<div class="note">{self.inline(C.parse_inline(str(note), b.line, self.r.issues))}</div>'
        cap += self.caption(d.get("caption"), numbered=False).replace("<figcaption>", '<div class="cap">').replace("</figcaption>", "</div>")
        md_cls = ' class="md"' if d["md"] else ""
        return (f'<div class="tbl"><table{md_cls}><thead><tr>{head}</tr></thead><tbody>{"".join(body_rows)}</tbody></table>'
                f"{cap}</div>")

    def _creature_text(self, cid, key):
        cr = self.doc.creatures.get(cid)
        if cr and key in cr.fields:
            return self.inline(cr.fields[key])
        return ""

    def _chips(self, stats):
        out = []
        for item in stats.get("stats", []) or []:
            if isinstance(item, (list, tuple)) and len(item) == 2:
                out.append(f'<span class="chip"><b>{esc(item[0])}</b>{esc(item[1])}</span>')
            else:
                out.append(f'<span class="chip">{esc(item)}</span>')
        return f'<div class="chips">{"".join(out)}</div>'

    def _dark(self, cid, box_mm, line, max_w_mm=None):
        """Litla myndin utan ljóss: augun á svörtu, eða skyggður reitur ef veran hefur engin augu.
        Reiturinn er `box_mm` hár og breikkar (mest `max_w_mm`) ef augun eru breiðari."""
        max_w_mm = max_w_mm or box_mm
        if not self.r.has_eyes(cid):
            return (f'<div class="dk"><div class="db none" style="width:{box_mm:.1f}mm;height:{box_mm:.1f}mm"></div>'
                    f'<span>sést ekki<br>utan ljóss</span></div>')
        img = self.r.dark_fit(cid, (max_w_mm - 1.0) * MM, (box_mm - 1.0) * MM, line)
        w_mm = max(box_mm, (img.css_w or 0) / MM + 1.2)
        return (f'<div class="dk"><div class="db" style="width:{w_mm:.1f}mm;height:{box_mm:.1f}mm">'
                f'{self.img_tag(img)}</div><span>utan<br>ljóss</span></div>')

    def _kind_html(self, stats):
        kind = esc(stats.get("kind") or "")
        where = esc(stats.get("where") or "")
        if kind and where:
            return f'<span class="kk">{kind}</span> · {where}'
        return f'<span class="kk">{kind}</span>' if kind else where

    def b_cards(self, b):
        d = b.data
        cols = d["cols"]
        bowl_mm = {1: 30, 2: 22, 3: 19, 4: 17}.get(cols, 15)
        dark_mm = 6.4 if cols <= 2 else 5.6
        cards = []
        for cid in d["ids"]:
            stats = self.r.creature_stats(cid, b.line) or {"name": cid, "stats": []}
            img = self.r.creature_fit(cid, (bowl_mm - 1.4) * MM, (bowl_mm - 2.6) * MM, b.line)
            saga = self._creature_text(cid, "saga")
            regla = self._creature_text(cid, "regla")
            cards.append(
                f'<div class="card frame" style="grid-template-columns:{bowl_mm}mm 1fr">'
                f'<div class="cl"><div class="bowl" style="width:{bowl_mm}mm;height:{bowl_mm}mm">{self.img_tag(img)}</div>'
                f'{self._dark(cid, dark_mm, b.line, bowl_mm)}</div>'
                f'<div class="cr"><div class="nm">{esc(stats.get("name", cid))}</div>'
                f'<div class="kd">{self._kind_html(stats)}</div>{self._chips(stats)}'
                + (f'<p class="saga">{saga}</p>' if saga else "")
                + "</div>"
                + (f'<p class="regla"><span class="lblg">Regla</span>{regla}</p>' if regla else "")
                + "</div>")
        return f'<div class="cards" style="grid-template-columns:repeat({cols},1fr)">{"".join(cards)}</div>'

    def b_boss(self, b):
        d = b.data
        cid = d["id"]
        stats = self.r.creature_stats(cid, b.line) or {"name": cid, "stats": []}
        bowl_w, bowl_h = 31, 31
        img = self.r.creature_fit(cid, (bowl_w - 1.4) * MM, (bowl_h - 2.6) * MM, b.line)
        quote = stats.get("line") or self.r.try_value(f"str.BOSS_LINES.{cid}")
        shot = self.shot_or_sprite(d["ref"], b.line, narrow=True) if d["ref"] else ""
        saga = self._creature_text(cid, "saga")
        regla = self._creature_text(cid, "regla")
        fasar = self._creature_text(cid, "fasar")
        left = (f'<div class="cl"><div class="bowl" style="width:{bowl_w}mm;height:{bowl_h}mm">{self.img_tag(img)}</div>'
                f'{self._dark(cid, 6.4, b.line, bowl_w)}</div>')
        mid = (f'<div class="cr"><div class="nm">{esc(stats.get("name", cid))}</div>'
               f'<div class="kd">{self._kind_html(stats)}</div>{self._chips(stats)}'
               + (f'<p class="quote">{esc(quote)}</p>' if quote else "")
               + (f'<p class="saga">{saga}</p>' if saga else "")
               + "</div>")
        right = f'<div class="bs">{shot}</div>'
        bottom = []
        if regla:
            bottom.append(f'<p><span class="lblg">Regla</span>{regla}</p>')
        if fasar:
            bottom.append(f'<p><span class="lblg">Fasar</span>{fasar}</p>')
        if len(bottom) == 1:
            bottom[0] = bottom[0].replace("<p>", '<p class="only">', 1)
        bb = f'<div class="bb">{"".join(bottom)}</div>' if bottom else ""
        return f'<div class="boss frame gold">{left}{mid}{right}{bb}</div>'

    def b_flow(self, b):
        gold = self.t["focus"]
        arrow = (f'<div class="ar"><svg viewBox="0 0 9 10" shape-rendering="crispEdges">'
                 f'<path d="M0 4h5V1l4 4-4 4V6H0z" fill="{gold}"/></svg></div>')
        steps = []
        for name, desc in b.data["items"]:
            steps.append(f'<div class="st frame"><div class="h">{self.inline(name)}</div>'
                         f'<div class="d">{self.inline(desc)}</div></div>')
        return f'<div class="flowchart">{arrow.join(steps)}</div>'

    def b_stats(self, b):
        items = b.data["items"]
        cells = "".join(f'<div class="s"><div class="v">{self.inline(v)}</div><div class="l">{self.inline(l)}</div></div>'
                        for v, l in items)
        return f'<div class="stats" style="grid-template-columns:repeat({max(1, len(items))},1fr)">{cells}</div>'

    def b_timeline(self, b):
        rows = "".join(f'<div class="it"><div class="hd"><span class="mk">{self.inline(m)}</span>'
                       f'<span class="tt">{self.inline(t)}</span></div>'
                       + (f'<div class="tx">{self.inline(x)}</div>' if x.raw.strip() else "")
                       + "</div>"
                       for m, t, x in b.data["items"])
        return f'<div class="tl">{rows}</div>'

    def b_chart(self, b):
        d = b.data
        data = self.r.chart(d["name"], b.line)
        if not data:
            return ""
        labels = [str(x) for x in data.get("labels", [])]
        values = [float(v) if v not in (None, "–") else 0.0 for v in data.get("values", [])]
        fmt = getattr(self.r, "fmt_number", None) or (lambda v: f"{v:g}")
        vmax = max(values) if values else 1.0
        vmax = vmax or 1.0
        unit = esc(data.get("unit", ""))
        if d["dir"] == "h":
            rows = "".join(
                f'<div class="row"><div class="lb">{esc(l)}</div><div class="tr"><div class="bb" '
                f'style="width:{max(0.5, 100 * v / vmax) * 0.86:.2f}%"></div><span class="bv">{esc(fmt(v))}</span></div></div>'
                for l, v in zip(labels, values))
            body = f'<div class="hbars">{rows}</div>'
        else:
            h = d["h"] or 46
            bars = "".join(
                f'<div class="b"><div class="bv">{esc(fmt(v))}</div>'
                f'<div class="bb" style="height:{max(0.6, 100 * v / vmax) * (h - 6) / 100:.2f}mm"></div></div>'
                for v in values)
            lab = "".join(f"<span>{esc(l)}</span>" for l in labels)
            body = f'<div class="bars" style="height:{h}mm">{bars}</div><div class="blabels">{lab}</div>'
        cap = self.caption(d["caption"]).replace("<figcaption>", '<div class="cap">').replace("</figcaption>", "</div>")
        return f'<div class="chart frame"><div class="unit">{unit}</div>{body}</div>{cap}'

    def b_palette(self, b):
        items = self.r.palette(b.line) or []
        groups = {"sprite": [], "ui": []}
        for it in items:
            ch = it.get("char")
            grp = it.get("group")
            is_sprite = grp == "palette" if grp else bool(ch and len(str(ch)) == 1)
            (groups["sprite"] if is_sprite else groups["ui"]).append(it)
        out = ['<div class="pal">']
        titles = {"sprite": "Paletta sprite-a (stafur í textagridi)", "ui": "Litir viðmóts (COLORS)"}
        for key in ("sprite", "ui"):
            if not groups[key]:
                continue
            sws = []
            for it in groups[key]:
                hx = str(it.get("hex", "#000000"))
                try:
                    r, g, bb = _rgb(hx)
                    fg = "#0B0C12" if (0.299 * r + 0.587 * g + 0.114 * bb) > 140 else "#F4EFE2"
                except Exception:
                    fg = "#F4EFE2"
                label = it.get("char") if key == "sprite" else it.get("name")
                cls = "c" if key == "sprite" else "c n"
                sws.append(f'<div class="sw"><div class="{cls}" style="background:{esc(hx)};color:{fg}">{esc(label or "")}</div>'
                           f'<div class="hx">{esc(hx.upper())}</div></div>')
            ncol = 15 if len(sws) > 15 else max(len(sws), 10)
            out.append(f'<h4>{titles[key]}</h4><div class="swatches" style="grid-template-columns:repeat({ncol},1fr)">'
                       f'{"".join(sws)}</div>')
        out.append("</div>")
        cap = self.caption(b.data["caption"]).replace("<figcaption>", '<div class="cap">').replace("</figcaption>", "</div>")
        return "".join(out) + cap

    def b_cols(self, b):
        a, c = b.data["ratio"]
        self.in_cols = True
        try:
            cols = "".join(f'<div class="col">{self.blocks(col)}</div>' for col in b.data["columns"])
        finally:
            self.in_cols = False
        return f'<div class="cols" style="grid-template-columns:{a}fr {c}fr">{cols}</div>'

    # Síður
    def page(self, page) -> str:
        self.page_no += 1
        if page.cover:
            return self.cover(page)
        info = self.r.build_info()
        draft = '<span class="draft">UPPKAST</span>' if info.get("draft") else ""
        meta = self.doc.meta
        head = (f'<header class="ph"><span class="t">{esc(meta.get("title", ""))}</span><span class="rule"></span>'
                f'<span class="k">{esc(page.kafli)}</span></header>')
        foot = (f'<footer class="pf"><span>{esc(meta.get("doc", ""))}</span><span class="rule"></span>{draft}'
                f'<span class="n"><b>{self.page_no}</b> / {self.pages_total}</span></footer>')
        return (f'<section class="page" data-line="{page.line}"><div class="pframe"></div>{head}'
                f'<div class="content"><div class="flow">{self.page_blocks(page)}</div></div>{foot}</section>')

    def page_blocks(self, page) -> str:
        """Einingar síðunnar; aukabil (self.spacers) dreifist jafnt á bilin milli eininga
        (ekki strax á eftir fyrirsögn) svo neðsta einingin setjist nær fæti."""
        extra = self.spacers.get(self.page_no - 1, 0)
        blocks = page.blocks
        slots = spread_slots(page)
        if extra <= 0 or not slots:
            return self.blocks(blocks)
        each = min(SPREAD_SLOT_MAX_MM, extra / len(slots))
        out = []
        for i, b in enumerate(blocks):
            if i in slots:
                out.append(f'<div class="sp" style="height:{each:.2f}mm"></div>')
            out.append(self.block(b))
        return "\n".join(out)

    def cover(self, page) -> str:
        meta = self.doc.meta
        info = self.r.build_info()
        hero = ""
        if page.fields.get("hero"):
            img = self.r.image(page.fields["hero"], page.line)
            if img.data:
                hero = f'<div class="hero">{self.img_tag(img, "")}</div>'
            else:
                hero = f'<div class="hero" style="height:110mm">{self.img_tag(img)}</div>'
        lead = f'<div class="lead">{self.inline(page.fields.get("lead"))}</div>' if page.fields.get("lead") else ""
        lineup = ""
        if page.fields.get("lineup"):
            img = self.r.lineup(page.fields["lineup"], 168 * MM, 30 * MM, page.fields.get("lineup_line", page.line))
            lineup = f'<div class="lineup">{self.img_tag(img)}</div>'
        fields = "".join(f'<div class="fl"><span class="n">{esc(f)}</span><span class="ln"></span></div>'
                         for f in page.fields.get("fields", []))
        fields = f'<div class="fields">{fields}</div>' if fields else ""
        bits = []
        if info.get("date"):
            bits.append(f'Smíðað <b>{esc(info["date"])}</b>')
        if info.get("version"):
            bits.append(f'Útgáfa <b>{esc(info["version"])}</b>')
        meta_line = '<span>◆</span>'.join(bits)
        gen = "Skjalið er búið til sjálfvirkt úr leiknum sjálfum: tölur úr kóðanum, myndir teiknaðar af leiknum."
        draft = '<div class="draftmark">UPPKAST</div>' if info.get("draft") else ""
        return (f'<section class="page cover" data-line="{page.line}"><div class="pframe"></div>'
                f'<div class="content"><div class="flow">{draft}'
                f'<div class="top"><div class="kick">{esc(meta.get("doc", ""))}</div>'
                f'<div class="title">{esc(meta.get("title", ""))}</div><div class="tline"><i></i></div>'
                f'<div class="sub">{esc(meta.get("subtitle", ""))}</div></div>'
                f'{hero}<div class="lower">{lead}{lineup}{fields}</div>'
                f'<div class="foot"><div class="m">{meta_line}</div><div class="gen">{esc(gen)}</div></div>'
                f'</div></div></section>')

    def document(self) -> str:
        pages = "\n".join(self.page(p) for p in self.doc.pages)
        title = " · ".join(x for x in (self.doc.meta.get("title"), self.doc.meta.get("doc")) if x)
        return ("<!DOCTYPE html>\n<html lang=\"is\"><head><meta charset=\"utf-8\">"
                f"<title>{esc(title)}</title><style>{css(self.t)}</style></head>"
                f"<body>\n{pages}\n</body></html>\n")


def spread_slots(page) -> list[int]:
    """Bil sem aukabil má fara í: á undan einingu sem kemur ekki strax á eftir fyrirsögn."""
    blocks = page.blocks
    return [i for i in range(1, len(blocks)) if blocks[i - 1].kind != "heading"]


def spread_capacity(page) -> float:
    """Mesta aukabil (mm) sem síðan getur tekið við."""
    return SPREAD_SLOT_MAX_MM * len(spread_slots(page))


def render(doc: C.Document, resolver=None, theme_colors: dict | None = None, spacers: dict | None = None) -> str:
    return Renderer(doc, resolver or PlaceholderResolver(), theme_colors, spacers).document()


# ── Mælieintak ───────────────────────────────────────────────────────────
MEASURE_SCRIPT = r"""
<script>
(function () {
  function run() {
    var out = [];
    var pages = document.querySelectorAll('.page');
    for (var i = 0; i < pages.length; i++) {
      var p = pages[i], c = p.querySelector('.content'), f = p.querySelector('.flow');
      var cover = p.classList.contains('cover');
      var cr = c.getBoundingClientRect();
      var bottom = cr.top, worst = null, right = 0;
      var els = f.querySelectorAll('*');
      for (var j = 0; j < els.length; j++) {
        var e = els[j];
        if (cover && e.closest('.pframe')) continue;
        var r = e.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) continue;
        var mb = parseFloat(getComputedStyle(e).marginBottom) || 0;
        if (r.bottom + mb > bottom) { bottom = r.bottom + Math.max(0, mb); }
        if (r.right - cr.right > right) { right = r.right - cr.right; worst = e; }
      }
      var used = bottom - cr.top;
      if (cover) {
        var low = p.querySelector('.lower');
        used = low && low.scrollHeight > low.clientHeight + 1 ? cr.height * low.scrollHeight / low.clientHeight : cr.height;
      }
      var tag = worst ? (worst.tagName.toLowerCase() + '.' + worst.className + ' ' + (worst.textContent || '').slice(0, 40)) : '';
      out.push({page: i + 1, line: +p.getAttribute('data-line'), used: used, avail: cr.height,
                fill: used / cr.height, overflow_x: right, wide: right > 1 ? tag : ''});
    }
    var pre = document.getElementById('measure') || document.createElement('pre');
    pre.id = 'measure';
    pre.textContent = JSON.stringify(out);
    document.body.appendChild(pre);
  }
  run();
  window.addEventListener('load', run);
})();
</script>
"""


def with_measure(html_text: str) -> str:
    return html_text.replace("</body>", MEASURE_SCRIPT + "</body>")
