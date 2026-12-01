"""X32: kóðinn notar aðeins API sem bæði pygame-ce og venjulegt pygame (2.6.1) hafa.

Þessi vél getur ekki keyrt venjulegt pygame (engin wheel fyrir Python 3.14), svo kóðinn er
lesinn sem texti í staðinn. Athugasemdir og strengir (líka docstrings og bókstafshlutar
f-strengja) eru fjarlægðir með `tokenize` áður en leitað er, svo aðeins kóði telst.
`solhvorf/core/pgcompat.py` er undanskilin: hún er staðurinn þar sem fyllt er í það sem
venjulegt pygame vantar (sjá docstring hennar og SAMEIGINLEGT.md bylgju 8, lið 17).
"""

import io
import os
import re
import tokenize
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "solhvorf"
PGCOMPAT = PKG / "core" / "pgcompat.py"

# (nafn, regluleg segð): API sem aðeins pygame-ce hefur
CE_ONLY = (
    ("Surface.fblits", r"\.fblits\s*\("),
    ("FRect", r"\bFRect\b"),
    ("get_frect", r"\bget_frect\b"),
    ("transform.box_blur", r"\btransform\.box_blur\b"),
    ("transform.gaussian_blur", r"\btransform\.gaussian_blur\b"),
    ("transform.pixelate", r"\btransform\.pixelate\b"),
    ("transform.solid_overlay", r"\btransform\.solid_overlay\b"),
    ("transform.invert", r"\btransform\.invert\b"),
    ("transform.hsl", r"\btransform\.hsl\b"),
    # pygame.math.clamp (math-eining staðalsafnsins hefur ekkert clamp; clamp úr öðrum
    # einingum, t.d. eigin föll, er leyft)
    ("pygame.math.clamp", r"(?<![\w.])(?:pygame\.)?math\.clamp\s*\("),
    ("pygame.math.invlerp", r"(?<![\w.])(?:pygame\.)?math\.invlerp\b"),
    ("pygame.math.smoothstep", r"(?<![\w.])(?:pygame\.)?math\.smoothstep\b"),
    ("from pygame.math import (clamp/invlerp/remap/smoothstep)",
     r"\bfrom\s+pygame\.math\s+import\b[^\n]*\b(?:clamp|invlerp|remap|smoothstep)\b"),
    ("remap", r"\.remap\s*\("),
    ("draw.aacircle", r"\bdraw\.aacircle\b"),
    ("get_just_pressed", r"\bget_just_pressed\b"),
    ("get_just_released", r"\bget_just_released\b"),
    ("display.is_fullscreen", r"\bdisplay\.is_fullscreen\b"),
    ("display.is_vsync", r"\bdisplay\.is_vsync\b"),
    ("get_desktop_refresh_rates", r"\bget_desktop_refresh_rates\b"),
    ("set_window_position", r"\bset_window_position\b"),
    ("get_window_position", r"\bget_window_position\b"),
    ("set_relative_mode", r"\bset_relative_mode\b"),
    ("Rect.move_to", r"\.move_to\s*\("),
    ("Font.get_point_size", r"\bget_point_size\b"),
    ("Font.set_direction", r"\bset_direction\b"),
    ("Color.from_*", r"\bColor\.from_\w+"),
    ("pygame.system", r"\bpygame\.system\b"),
    ("pygame.geometry", r"\bpygame\.geometry\b"),
    ("pygame.typing", r"\bpygame\.typing\b"),
    ("from pygame import (system/geometry/typing)",
     r"\bfrom\s+pygame\s+import\b[^\n]*\b(?:system|geometry|typing)\b"),
    ("pygame.IS_CE", r"\bpygame\.IS_CE\b"),
)
CE_ONLY_RE = tuple((name, re.compile(rx)) for name, rx in CE_ONLY)

# pygame.Window, WINDOWPOS_CENTERED og display.message_box: pgcompat fyllir í þau
WINDOW_API = re.compile(r"\bpygame\.Window\b|\bpygame\.WINDOWPOS_CENTERED\b"
                        r"|\bdisplay\.message_box\b")
IMPORTS_PGCOMPAT = re.compile(
    r"^\s*(?:from\s+(?:solhvorf\.core|\.+core|\.)\s+import\s+[^\n]*\bpgcompat\b"
    r"|import\s+solhvorf\.core\.pgcompat\b"
    r"|from\s+(?:solhvorf|\.+)\s+import\s+[^\n]*\bgame\b"
    r"|from\s+(?:solhvorf\.game|\.+game)\s+import\b"
    r"|import\s+solhvorf\.game\b)", re.M)
# Skrárnar sem nota WINDOW_API (í kóða, ekki athugasemd eða streng). Ný notkun bætist hér
# við eftir yfirferð, og innflutningur pgcompat er þá krafinn í henni.
WINDOW_API_FILES = ("solhvorf/core/crash.py", "solhvorf/game.py")

_BLANK_TYPES = {tokenize.STRING, tokenize.COMMENT}
for _name in ("FSTRING_MIDDLE", "TSTRING_MIDDLE"):
    if hasattr(tokenize, _name):
        _BLANK_TYPES.add(getattr(tokenize, _name))


def code_lines(path):
    """Línur skrárinnar (1-númeraðar, listi) þar sem athugasemdir og strengir eru
    orðnir að bilum; línunúmer og dálkar haldast."""
    text = Path(path).read_text(encoding="utf-8")
    lines = [list(line) for line in text.splitlines(keepends=True)]
    for tok in tokenize.generate_tokens(io.StringIO(text).readline):
        if tok.type not in _BLANK_TYPES:
            continue
        (r0, c0), (r1, c1) = tok.start, tok.end
        for r in range(r0, r1 + 1):
            row = lines[r - 1]
            a = c0 if r == r0 else 0
            b = c1 if r == r1 else len(row)
            for i in range(a, min(b, len(row))):
                if row[i] != "\n":
                    row[i] = " "
    return ["".join(row) for row in lines]


def _sources():
    return sorted(p for p in PKG.rglob("*.py")
                  if p.resolve() != PGCOMPAT.resolve() and "__pycache__" not in p.parts)


def _rel(path):
    return path.relative_to(ROOT).as_posix()


# ── Hjálparfallið sjálft ──────────────────────────
def test_code_lines_drops_comments_and_strings():
    src = ('x = 1  # surf.fblits(a)\n'
           '"""pygame.math.smoothstep í docstring"""\n'
           's = f"{a.get_frect()} FRect"\n')
    path = ROOT / "build" / f"x32_probe_{os.getpid()}.py"
    path.parent.mkdir(exist_ok=True)
    path.write_text(src, encoding="utf-8")
    try:
        lines = code_lines(path)
    finally:
        path.unlink()
    assert len(lines) == 3
    assert "fblits" not in lines[0] and lines[0].startswith("x = 1")
    assert "smoothstep" not in lines[1]
    assert "get_frect" in lines[2] and "FRect" not in lines[2]   # kóði í f-streng telst


def test_patterns_catch_ce_only_calls():
    hits = {name for name, rx in CE_ONLY_RE
            for line in ("surf.fblits(seq)", "r = pygame.FRect(0, 0, 1, 1)",
                         "pygame.math.clamp(v, 0, 1)", "math.smoothstep(a, b, t)",
                         "from pygame.math import clamp", "pygame.key.get_just_pressed()",
                         "rect.move_to(x=1)", "pygame.Color.from_hsla(1, 2, 3)",
                         "import pygame.typing", "pygame.IS_CE")
            if rx.search(line)}
    assert hits == {"Surface.fblits", "FRect", "pygame.math.clamp", "pygame.math.smoothstep",
                    "from pygame.math import (clamp/invlerp/remap/smoothstep)",
                    "get_just_pressed", "Rect.move_to", "Color.from_*", "pygame.typing",
                    "pygame.IS_CE"}
    for ok in ("v = clamp(x, 0, 1)", "easing.clamp(x)", "smoothstep(a, b, t)",
               "pgcompat.IS_CE", "self.just_pressed('dash')"):
        assert not any(rx.search(ok) for _, rx in CE_ONLY_RE), ok


# ── Kóðinn ────────────────────────────────────────
def test_no_pygame_ce_only_api():
    found = []
    for path in _sources():
        for n, line in enumerate(code_lines(path), 1):
            for name, rx in CE_ONLY_RE:
                if rx.search(line):
                    found.append(f"{_rel(path)}:{n}: {name}: {line.strip()}")
    assert found == []


def test_channel_id_only_from_pgcompat_channel():
    """`.id` er aðeins lesið af rás sem kom úr `pgcompat.channel(i)` (venjulegt pygame
    hefur ekkert `Channel.id`)."""
    bad = []
    for path in sorted((PKG / "audio").glob("*.py")):
        for n, line in enumerate(code_lines(path), 1):
            if "mixer.Channel(" in line and re.search(r"\.id\b", line):
                bad.append(f"{_rel(path)}:{n}: {line.strip()}")
    assert bad == []
    # Fallið sem velur rás fyrir brellur (_pick_channel) sækir hana gegnum pgcompat
    lines = code_lines(PKG / "audio" / "audio.py")
    start = next(i for i, line in enumerate(lines)
                 if re.match(r"\s*def _pick_channel\b", line))
    indent = len(lines[start]) - len(lines[start].lstrip())
    body = []
    for line in lines[start + 1:]:
        if line.strip() and len(line) - len(line.lstrip()) <= indent:
            break
        body.append(line)
    body = "".join(body)
    assert "pgcompat.channel(" in body
    assert "mixer.Channel(" not in body


def test_window_api_only_where_pgcompat_is_imported():
    users = []
    for path in _sources():
        text = "".join(code_lines(path))
        if WINDOW_API.search(text):
            users.append(_rel(path))
            assert IMPORTS_PGCOMPAT.search(text), f"{_rel(path)}: flytur ekki inn pgcompat"
    assert tuple(users) == WINDOW_API_FILES
