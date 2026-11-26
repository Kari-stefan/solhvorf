# Hönnunarskjal kennarans (D1): þáttun texti.md, umbrot í HTML og PDF-lestur.
# Hratt: enginn vafri og engin undirferli.
import re
import sys
import zlib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.teacher_doc import content as C  # noqa: E402
from tools.teacher_doc import layout as L  # noqa: E402
from tools.teacher_doc import pdf as P  # noqa: E402

META = """@@ meta
title: SÓLHVÖRF
subtitle: Lengsta nóttin
doc: Hönnunarskjal
literals: M1 M9 v2 A4 5.2
"""

COVER = """@@ page cover
hero: scene=menu
lead: Inngangur.
fields: Nafn, Áfangi
"""


def doc_of(body, extra=""):
    return C.parse(META + extra + COVER + body)


def page_blocks(doc, n=1):
    return doc.pages[n].blocks


def errors(doc):
    return [i for i in doc.issues if i.level == "error"]


# ── Kaflar ─────────────────────────────────────────────────────────────
def test_sections_meta_creature_pages():
    d = doc_of('@@ page kafli="Ljósið"\n# Fyrirsögn\nTexti.\n\n@@ page kafli="Annað"\nMeira.\n',
               extra="@@ creature draugur\nsaga: Uppvakningur.\nregla: Hálft damage.\n\n")
    assert not errors(d), errors(d)
    assert d.meta["title"] == "SÓLHVÖRF" and d.meta["doc"] == "Hönnunarskjal"
    assert d.literals == ["M1", "M9", "v2", "A4", "5.2"]
    assert set(d.creatures["draugur"].fields) == {"saga", "regla"}
    assert len(d.pages) == 3
    assert d.pages[0].cover and not d.pages[1].cover
    assert d.pages[1].kafli == "Ljósið"
    cover = d.pages[0].fields
    assert cover["hero"].kind == "scene" and cover["hero"].name == "menu"
    assert cover["fields"] == ["Nafn", "Áfangi"]


def test_comments_removed():
    d = doc_of('@@ page kafli="A"\n// 123 athugasemd {{ án lokunar\nTexti.\n')
    assert not errors(d)
    assert C.literal_digits(d) == []
    assert len(page_blocks(d)) == 1


def test_unknown_section_key_and_page_attr_are_errors():
    d = C.parse(META + "bogus: 1\n" + COVER + '@@ page kafli="A" litur=raudur\nx\n@@ thing\n')
    msgs = [str(i) for i in errors(d)]
    assert any("bogus" in m and "lína 6" in m for m in msgs), msgs
    assert any("litur" in m for m in msgs)
    assert any("@@ thing" in m for m in msgs)


# ── Texti innan síðu ───────────────────────────────────────────────────
def test_text_blocks():
    body = ('@@ page kafli="A"\n# Titill\n\n## Undir\n### Smærri\nMálsgrein\nheldur áfram.\n\n'
            "- einn\n- tveir\n  framhald\n\n1. fyrst\n2. svo\n\n> Lykilregla\n\n>! Hætta\n")
    d = doc_of(body)
    assert not errors(d), errors(d)
    kinds = [b.kind for b in page_blocks(d)]
    assert kinds == ["heading", "heading", "heading", "para", "list", "list", "box", "box"]
    bl = page_blocks(d)
    assert [b.data["level"] for b in bl[:3]] == [1, 2, 3]
    assert bl[3].data["text"].raw == "Málsgrein heldur áfram."
    assert bl[4].data["ordered"] is False and len(bl[4].data["items"]) == 2
    assert bl[4].data["items"][1].raw == "tveir framhald"
    assert bl[5].data["ordered"] is True
    assert bl[6].data["danger"] is False and bl[7].data["danger"] is True


def test_inline_forms():
    issues = []
    il = C.parse_inline(r"**feitt** og *skáletrað* `kodi` {{cfg.LAMP.max_oil | int}} \{ \* \|", 7, issues)
    assert not issues
    kinds = [p[0] for p in il.parts]
    assert "b" in kinds and "i" in kinds and "code" in kinds and "expr" in kinds
    assert ("expr", "cfg.LAMP.max_oil | int") in il.parts
    assert C.plain(il.parts).endswith("{ * |")


def test_unclosed_braces_error_with_line():
    d = doc_of('@@ page kafli="A"\nTexti með {{cfg.LAMP.max_oil án lokunar.\n')
    errs = errors(d)
    assert len(errs) == 1
    assert errs[0].line == len((META + COVER).splitlines()) + 2
    assert "{{" in errs[0].msg


# ── Einingar ───────────────────────────────────────────────────────────
ALL_UNITS = """@@ page kafli="A"
::: figure scene=fight_b1 crop=0,0,640,360 w=80
Myndatexti með **feitu**.
:::
::: figures cols=3 h=20
scene=fight_b1 | Fyrsta
sprite=sunna scale=6 | Önnur
creature=draugur frame=1 | Þriðja
:::
::: table weapons icons=0
Valfrjáls texti.
:::
::: table
| Heiti | Gildi |
|---|---:|
| Lýsi | {{cfg.LAMP.max_oil}} |
:::
::: cards ids=draugur,tilberi cols=2
:::
::: boss id=natttroll scene=boss_natttroll
:::
::: flow
KANNA | myrkrið
BERJAST | hurðir læsast
:::
::: stats
{{n.tests}} | próf
{{n.enemies}} | verur
:::
::: timeline
M1 | Fyrst | texti
v2 | Lok | meira
:::
::: chart tests
Fjöldi prófa.
:::
::: palette
Litir.
:::
::: cols 60/40
Texti vinstra megin.
::: table runes
:::
::: col
::: figure scene=menu
Mynd í dálki.
:::
:::
"""


def test_every_unit_parses():
    d = doc_of(ALL_UNITS)
    assert not errors(d), errors(d)
    bl = page_blocks(d)
    kinds = [b.kind for b in bl]
    assert kinds == ["figure", "figures", "table", "table", "cards", "boss", "flow", "stats",
                     "timeline", "chart", "palette", "cols"]
    fig = bl[0].data
    assert fig["ref"].crop == (0, 0, 640, 360) and fig["w"] == 80
    assert fig["caption"].raw.startswith("Myndatexti")
    figs = bl[1].data
    assert figs["cols"] == 3 and figs["h"] == 20 and len(figs["items"]) == 3
    assert figs["items"][1][0].kind == "sprite" and figs["items"][1][0].scale == 6
    assert figs["items"][2][0].frame is True
    assert bl[2].data["name"] == "weapons" and bl[2].data["keys"] == {"icons": "0"}
    md = bl[3].data["md"]
    assert len(md["header"]) == 2 and md["align"] == ["l", "r"] and len(md["rows"]) == 1
    assert bl[4].data["ids"] == ["draugur", "tilberi"] and bl[4].data["cols"] == 2
    assert bl[5].data["id"] == "natttroll" and bl[5].data["ref"].name == "boss_natttroll"
    assert len(bl[6].data["items"]) == 2 and len(bl[7].data["items"]) == 2
    assert len(bl[8].data["items"][0]) == 3
    assert bl[9].data["name"] == "tests"
    cols = bl[11].data
    assert cols["ratio"] == (60, 40)
    assert [b.kind for b in cols["columns"][0]] == ["para", "table"]
    assert [b.kind for b in cols["columns"][1]] == ["figure"]


def test_unknown_unit_and_key_are_errors_with_line():
    base = len((META + COVER).splitlines())
    d = doc_of('@@ page kafli="A"\n::: gallery\n:::\n::: cards ids=draugur litur=blar\n:::\n')
    errs = errors(d)
    assert any("gallery" in e.msg and e.line == base + 2 for e in errs), errs
    assert any("litur" in e.msg and e.line == base + 4 for e in errs), errs


def test_unclosed_unit_and_nesting_errors():
    d = doc_of('@@ page kafli="A"\n::: flow\nA | b\n')
    assert any("aldrei lokað" in e.msg for e in errors(d))
    d = doc_of('@@ page kafli="A"\n::: cols 50/50\n::: cols 50/50\n:::\n::: col\n:::\n')
    assert errors(d)


def test_all_errors_collected():
    d = doc_of('@@ page kafli="A"\n::: nope\n:::\n{{x\n::: figure bogus=1\n:::\n')
    assert len(errors(d)) >= 3


# ── Sannleikspróf 1: tölustafir ────────────────────────────────────────
def test_literal_digits_rules():
    body = ('@@ page kafli="A"\nÞrjár hæðir og M1–M9, v2 á A4. Útgáfa 5.2.\n'
            "::: figures cols=3 h=20\nscene=fight_b1 crop=0,0,640,360 | Mynd\n:::\n"
            "Gildi {{cfg.LAMP.max_oil}} er leyft.\n")
    d = doc_of(body)
    assert not errors(d)
    assert C.literal_digits(d) == []
    d = doc_of('@@ page kafli="A"\nHér eru 3 hæðir.\n')
    bad = C.literal_digits(d)
    assert len(bad) == 1 and bad[0][1] == "3"
    assert bad[0][0] == len((META + COVER).splitlines()) + 2


def test_literal_digits_in_tables_and_creatures():
    d = doc_of('@@ page kafli="A"\n::: table\n| a | b |\n|---|---|\n| 12 | x |\n:::\n',
               extra="@@ creature draugur\nsaga: Hann er 300 ára.\n\n")
    words = [w for _, w in C.literal_digits(d)]
    assert "12" in words and "300" in words


# ── Umbrot ─────────────────────────────────────────────────────────────
@pytest.fixture(scope="module")
def html_all():
    d = doc_of(ALL_UNITS + '@@ page kafli="B"\n# Önnur\nTexti.\n',
               extra="@@ creature draugur\nsaga: Uppvakningur.\nregla: Hálft.\n\n"
                     "@@ creature natttroll\nsaga: Tröll.\nregla: Dagar uppi.\nfasar: Þrír.\n\n")
    return d, L.render(d, L.PlaceholderResolver())


def test_html_is_self_contained(html_all):
    _, html = html_all
    assert 'src="http' not in html and "src='http" not in html
    assert "<link" not in html.lower()
    assert "<script" not in html.lower()
    assert "@import" not in html and "url(http" not in html
    assert html.lstrip().startswith("<!DOCTYPE html>")
    assert '<meta charset="utf-8">' in html


def test_one_section_per_page(html_all):
    d, html = html_all
    assert html.count('<section class="page') == len(d.pages) == 3
    assert "size: A4" in html and "210mm" in html and "297mm" in html
    assert "print-color-adjust: exact" in html


def test_cover_has_no_header_footer_others_have_page_numbers(html_all):
    d, html = html_all
    sections = re.findall(r'<section class="page[^"]*".*?</section>', html, re.S)
    assert len(sections) == 3
    assert 'class="page cover"' in sections[0]
    assert 'class="ph"' not in sections[0] and 'class="pf"' not in sections[0]
    for n, sec in enumerate(sections[1:], start=2):
        assert 'class="ph"' in sec and 'class="pf"' in sec
        assert f"<b>{n}</b> / 3" in sec
    assert "Ljósið" not in sections[0]


def test_units_render_placeholders(html_all):
    _, html = html_all
    for cls in ('class="cards"', 'class="boss', 'class="flowchart"', 'class="stats"', 'class="tl"',
                'class="chart', 'class="pal"', 'class="cols"', "<table>", 'class="figs"'):
        assert cls in html, cls
    assert "⟨cfg.LAMP.max_oil⟩" in html
    assert "Mynd 1" in html


def test_colors_come_from_config(html_all):
    from solhvorf import config
    _, html = html_all
    for key in ("bg", "focus", "lamp", "panel", "line"):
        assert config.COLORS[key].lower() in html.lower()


def test_measure_copy_adds_script_only_to_copy(html_all):
    _, html = html_all
    m = L.with_measure(html)
    assert "<script" in m and "<script" not in html


def test_png_helper_is_valid():
    data = L.radial_png("#FFC47C", [(0, 1), (1, 0)], base="#0B0C12", size=8)
    assert L.png_size(data) == (8, 8)


# ── PDF-lestur ─────────────────────────────────────────────────────────
def _tiny_pdf(pages, size=(595.28, 841.89), compressed=False):
    objs = ["<< /Type /Catalog /Pages 2 0 R >>"]
    kids = " ".join(f"{3 + i} 0 R" for i in range(pages))
    objs.append(f"<< /Type /Pages /Kids [{kids}] /Count {pages} >>")
    for _ in range(pages):
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {size[0]} {size[1]}] >>")
    out = b"%PDF-1.4\n"
    if compressed:
        body = "\n".join(f"{i + 1} 0 obj {o} endobj" for i, o in enumerate(objs)).encode()
        z = zlib.compress(body)
        out += b"1 0 obj << /Type /ObjStm /Filter /FlateDecode /Length %d >>\nstream\n" % len(z)
        out += z + b"\nendstream\nendobj\n"
    else:
        for i, o in enumerate(objs):
            out += f"{i + 1} 0 obj\n{o}\nendobj\n".encode()
    return out + b"trailer << /Root 1 0 R >>\n%%EOF\n"


@pytest.mark.parametrize("compressed", [False, True])
def test_pdf_reader_counts_pages_and_a4(tmp_path, compressed):
    p = tmp_path / "x.pdf"
    p.write_bytes(_tiny_pdf(3, compressed=compressed))
    info = P.read_pdf(p)
    assert info["pages"] == 3 and info["a4"]
    p.write_bytes(_tiny_pdf(2, size=(612, 792)))
    info = P.read_pdf(p)
    assert info["pages"] == 2 and not info["a4"]


def test_pdf_reader_rejects_non_pdf(tmp_path):
    p = tmp_path / "x.pdf"
    p.write_bytes(b"not a pdf")
    with pytest.raises(P.PdfError):
        P.read_pdf(p)


# ── Leiðréttingarumferð: forsíðuröð, sameiginlegur myndatexti, númer, aukabil ──
def test_cover_lineup_and_figures_shared_caption():
    d = C.parse(META + COVER.replace("fields:", "lineup: draugur, gryla\nfields:")
                + '@@ page kafli="A"\n::: figures cols=3 caption="Sama herbergi."\nscene=a\nscene=b\nscene=c\n:::\n')
    assert not errors(d), errors(d)
    assert d.pages[0].fields["lineup"] == ["draugur", "gryla"]
    figs = d.pages[1].blocks[0].data
    assert figs["caption"].raw == "Sama herbergi." and len(figs["items"]) == 3
    html = L.render(d, L.PlaceholderResolver())
    assert 'class="lineup"' in html
    assert html.count('class="fn"') == 1 and "Mynd 1" in html and "Mynd 2" not in html


def test_sprites_are_not_numbered_shots_are():
    d = doc_of('@@ page kafli="A"\n::: figures cols=2\nsprite=sunna | Sunna\nscene=menu | Valmynd\n:::\n')
    html = L.render(d, L.PlaceholderResolver())
    assert html.count('class="fn"') == 1


def test_spacers_go_between_blocks_not_after_headings():
    d = doc_of('@@ page kafli="A"\n# T\nEinn.\n\nTveir.\n\n## U\nÞrír.\n')
    html = L.render(d, L.PlaceholderResolver(), spacers={1: 9})
    sec = re.findall(r'<section class="page".*?</section>', html, re.S)[0]
    assert sec.count('class="sp"') == 2          # á undan „Tveir“ og „## U“, ekki á eftir fyrirsögn
    assert 'height:4.50mm' in sec
    assert 'class="sp"' not in L.render(d, L.PlaceholderResolver())
