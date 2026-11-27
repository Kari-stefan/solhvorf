"""Nafngreindar senur með föstum seed (`--scenes`, leyfð viðbót í CLAUDE.md).

Sena er fall sem fær nýjan `Game` (headless, ekkert hljóð, vistun í minni) og
stillir upp ástandi: run með föstum seed, Sunnu og óvinum á föstum stöðum,
yfirlögum o.s.frv. `render` keyrir svo `steps` skref með FIXED_DT og tómu
inntaki og vistar myndina. Ekkert slembi nema úr föstum seed og engin
veggklukka: sama útgáfa leiksins gefur sömu myndir, bæti fyrir bæti.

    @scene("fight_b1", steps=30)
    def fight_b1(game): ...

`discover()` flytur inn allar einingar pakkans (í stafrófsröð), svo ný skrá í
solhvorf/scenes/ bætir við senum án annarra breytinga. Nöfn sena sem eru til
breytast ekki (þær eru bornar saman fyrir og eftir hverja breytingu).
"""

import importlib
import math
import os
import pkgutil
import time
import traceback
from dataclasses import dataclass, field

import pygame

from .. import content

content.ensure_loaded()             # V03: efnispakkar skráðir á undan senunum

# ── Útlit yfirlitsblaða, ræma og samanburðar (aðeins úttektartólið) ──
SHEET_SIZE = (1280, 720)
SHEET_GRID = (2, 2)                 # 2 × 2 senur á blaði
CELL_SIZE = (640, 360)              # hver sena smækkuð um helming (nearest)
LABEL_SIZE = 16
LABEL_PAD = 3
LABEL_BG = (0, 0, 0, 200)
LABEL_COLOR = (255, 255, 255)
STRIP_DEFAULTS = {"frames": 8, "every": 6, "rect": (0, 0, 640, 360), "scale": 4}
STRIP_GAP = 2
STRIP_BG = (32, 32, 40)
WORLD_SCALE = 2                     # heimurinn (640 × 360) er skalaður ×2 á skjáinn
COMPARE_SIZE = (1280, 360)
COMPARE_LABEL_SIZE = 20
CHANGED_FILE = "_changed.txt"
LIST_FILE = "scenes.txt"
SHEET_PREFIX = "_sheet_"
STRIP_SUFFIX = "_strip"


@dataclass
class Scene:
    name: str
    func: object
    steps: int = 60
    strip: dict | None = None
    module: str = ""
    doc: str = field(default="", repr=False)


SCENES: dict[str, Scene] = {}


def scene(name, steps=60, strip=None):
    """Skráir senu. strip=None eða dict(frames, every, rect=(x, y, w, h) í heimshnitum
    640 × 360, scale=4 (stækkun hvers ramma miðað við heimshnit))."""
    if strip is not None:
        unknown = set(strip) - set(STRIP_DEFAULTS)
        if unknown:
            raise ValueError(f"óþekkt strip-gildi í {name}: {sorted(unknown)}")
        strip = {**STRIP_DEFAULTS, **strip}

    def deco(func):
        old = SCENES.get(name)
        if old is not None and (old.module, old.func.__qualname__) != (
                func.__module__, func.__qualname__):
            raise ValueError(f"sena skráð tvisvar: {name}")
        SCENES[name] = Scene(name, func, int(steps), strip, func.__module__,
                             (func.__doc__ or "").strip())
        return func
    return deco


def discover():
    """Flytur inn allar einingar í solhvorf/scenes/ í stafrófsröð; skilar SCENES."""
    names = sorted(m.name for m in pkgutil.iter_modules(__path__))
    for mod in names:
        if not mod.startswith("_"):
            importlib.import_module(f"{__name__}.{mod}")
    return SCENES


# ── Keyrsla ───────────────────────────────────────
def _new_game():
    from ..game import Game
    return Game(headless=True, save_path=None, audio=False)


def _strip_rect(rect):
    x, y, w, h = rect
    return pygame.Rect(x * WORLD_SCALE, y * WORLD_SCALE, w * WORLD_SCALE, h * WORLD_SCALE)


def _strip_frame(screen, spec):
    """Rammi ræmunnar: rect (heimshnit) klipptur af skjánum, stækkaður í scale × w."""
    rect = _strip_rect(spec["rect"]).clip(screen.get_rect())
    crop = screen.subsurface(rect).copy()
    w, h = spec["rect"][2], spec["rect"][3]
    size = (max(1, int(round(w * spec["scale"]))), max(1, int(round(h * spec["scale"]))))
    return pygame.transform.scale(crop, size)


def _join_strip(frames, vertical=False):
    if vertical:
        w = max(f.get_width() for f in frames)
        h = sum(f.get_height() for f in frames) + STRIP_GAP * (len(frames) - 1)
    else:
        w = sum(f.get_width() for f in frames) + STRIP_GAP * (len(frames) - 1)
        h = max(f.get_height() for f in frames)
    out = pygame.Surface((w, h))
    out.fill(STRIP_BG)
    x = y = 0
    for f in frames:
        out.blit(f, (x, y))
        if vertical:
            y += f.get_height() + STRIP_GAP
        else:
            x += f.get_width() + STRIP_GAP
    return out


def render(name, out_dir):
    """Teiknar senuna `name` í nýjum Game og vistar out_dir/<name>.png (og ræmuna ef
    senan hefur strip). Skilar lista af slóðum."""
    from ..config import FIXED_DT
    sc = SCENES[name]
    os.makedirs(out_dir, exist_ok=True)
    game = _new_game()
    try:
        sc.func(game)
        for _ in range(max(1, sc.steps)):
            game.step_frame(FIXED_DT, [])
        path = os.path.join(out_dir, f"{name}.png")
        pygame.image.save(game.screen, path)
        paths = [path]
        spec = sc.strip
        if spec is not None:
            frames = [_strip_frame(game.screen, spec)]
            for _ in range(int(spec["frames"]) - 1):
                for _ in range(int(spec["every"])):
                    game.step_frame(FIXED_DT, [])
                frames.append(_strip_frame(game.screen, spec))
            spath = os.path.join(out_dir, f"{name}{STRIP_SUFFIX}.png")
            pygame.image.save(_join_strip(frames), spath)
            paths.append(spath)
        return paths
    finally:
        game.close()


_font_cache = {}


def _font(size):
    """Letur fyrir merkingar; skyndiminnið er tæmt í hverri keyrslu (pygame.quit()
    ógildir eldri letur)."""
    f = _font_cache.get(size)
    if f is None:
        if not pygame.font.get_init():
            pygame.font.init()
        f = pygame.font.Font(None, size)
        _font_cache[size] = f
    return f


def _label(surf, text, pos, size=LABEL_SIZE):
    """Texti á dökkum bakgrunni; pos er efra vinstra horn."""
    img = _font(size).render(text, True, LABEL_COLOR)
    bg = pygame.Surface((img.get_width() + 2 * LABEL_PAD, img.get_height() + 2 * LABEL_PAD),
                        pygame.SRCALPHA)
    bg.fill(LABEL_BG)
    surf.blit(bg, pos)
    surf.blit(img, (pos[0] + LABEL_PAD, pos[1] + LABEL_PAD))


def make_sheets(names, out_dir):
    """Yfirlitsblöð: 2 × 2 senur á blaði, hver smækkuð í 640 × 360 (nearest), nafnið
    efst til vinstri. Skilar slóðum blaðanna."""
    per = SHEET_GRID[0] * SHEET_GRID[1]
    paths = []
    _font_cache.clear()
    for s in range(math.ceil(len(names) / per)):
        sheet = pygame.Surface(SHEET_SIZE)
        sheet.fill((0, 0, 0))
        for k, name in enumerate(names[s * per:(s + 1) * per]):
            img = pygame.image.load(os.path.join(out_dir, f"{name}.png"))
            cell = pygame.transform.scale(img, CELL_SIZE)
            x = (k % SHEET_GRID[0]) * CELL_SIZE[0]
            y = (k // SHEET_GRID[0]) * CELL_SIZE[1]
            sheet.blit(cell, (x, y))
            _label(sheet, name, (x, y))
        path = os.path.join(out_dir, f"{SHEET_PREFIX}{s + 1:02d}.png")
        pygame.image.save(sheet, path)
        paths.append(path)
    return paths


def render_all(out_dir, names=None, log=None):
    """Allar senur (eða `names`) og yfirlitsblöðin; skrifar scenes.txt. Skilar 0, eða
    1 við villu (traceback prentað). log(name, sekúndur) er kallað eftir hverja senu."""
    discover()
    try:
        if names:
            unknown = [n for n in names if n not in SCENES]
            if unknown:
                raise KeyError(f"óþekktar senur: {', '.join(unknown)}")
            order = [n for n in SCENES if n in set(names)]
        else:
            order = list(SCENES)
        os.makedirs(out_dir, exist_ok=True)
        for name in order:
            t0 = time.perf_counter()
            render(name, out_dir)
            if log is not None:
                log(name, time.perf_counter() - t0)
        pygame.init()
        sheets = make_sheets(order, out_dir)
        with open(os.path.join(out_dir, LIST_FILE), "w", encoding="utf-8") as f:
            for name in order:
                sc = SCENES[name]
                extra = f"  (+{name}{STRIP_SUFFIX}.png)" if sc.strip else ""
                f.write(f"{name}.png{extra}\n")
            for p in sheets:
                f.write(os.path.basename(p) + "\n")
        return 0
    except Exception:
        traceback.print_exc()
        return 1


# ── Samanburður ───────────────────────────────────
def _scene_files(folder):
    """{nafn: skrá} fyrir senumyndir og ræmur (án blaða og samanburðarskráa)."""
    out = {}
    if not os.path.isdir(folder):
        return out
    for fn in sorted(os.listdir(folder)):
        if fn.endswith(".png") and not fn.startswith("_"):
            out[fn[:-4]] = os.path.join(folder, fn)
    return out


def _changed_fraction(a, b):
    """Hlutfall pixla sem eru ólíkir (1.0 ef stærðin er ólík)."""
    if a.get_size() != b.get_size():
        return 1.0
    w, h = a.get_size()
    if w * h == 0:
        return 0.0
    ra = pygame.image.tobytes(a, "RGB")
    rb = pygame.image.tobytes(b, "RGB")
    if ra == rb:
        return 0.0
    diff = 0
    for i in range(0, len(ra), 3):
        if ra[i:i + 3] != rb[i:i + 3]:
            diff += 1
    return diff / (w * h)


def _fit(img, size):
    """Smækkar/stækkar (nearest) svo myndin passi í size með sama hlutfalli."""
    w, h = img.get_size()
    k = min(size[0] / w, size[1] / h)
    return pygame.transform.scale(img, (max(1, int(w * k)), max(1, int(h * k))))


def _compare_image(name, a, b, strip):
    if strip:
        fa = _fit(a, (COMPARE_SIZE[0], max(1, a.get_height() * COMPARE_SIZE[0]
                                            // max(1, a.get_width()))))
        fb = _fit(b, (COMPARE_SIZE[0], max(1, b.get_height() * COMPARE_SIZE[0]
                                            // max(1, b.get_width()))))
        head = COMPARE_LABEL_SIZE + 2 * LABEL_PAD
        out = pygame.Surface((COMPARE_SIZE[0], head + fa.get_height() + STRIP_GAP
                              + fb.get_height()))
        out.fill((0, 0, 0))
        out.blit(fa, (0, head))
        out.blit(fb, (0, head + fa.get_height() + STRIP_GAP))
        _label(out, f"{name}   A (efri) / B (neðri)", (0, 0), COMPARE_LABEL_SIZE)
        return out
    half = (COMPARE_SIZE[0] // 2, COMPARE_SIZE[1])
    out = pygame.Surface(COMPARE_SIZE)
    out.fill((0, 0, 0))
    out.blit(pygame.transform.scale(a, half), (0, 0))
    out.blit(pygame.transform.scale(b, half), (half[0], 0))
    _label(out, f"A  {name}", (0, 0), COMPARE_LABEL_SIZE)
    _label(out, f"B  {name}", (half[0], 0), COMPARE_LABEL_SIZE)
    return out


def compare(dir_a, dir_b, out_dir):
    """Samanburðarmyndir DIR_UT/<nafn>.png (A vinstra, B hægra; ræmur A ofan, B neðan)
    fyrir hverja senu sem er í báðum möppum, og _changed.txt með senunum sem eru ekki
    bæti fyrir bæti eins (og hlutfalli pixla sem breyttust). Skilar fjölda breyttra."""
    pygame.init()
    _font_cache.clear()
    files_a, files_b = _scene_files(dir_a), _scene_files(dir_b)
    common = [n for n in files_a if n in files_b]
    os.makedirs(out_dir, exist_ok=True)
    changed = []
    for name in common:
        with open(files_a[name], "rb") as fa, open(files_b[name], "rb") as fb:
            same_bytes = fa.read() == fb.read()
        a = pygame.image.load(files_a[name])
        b = pygame.image.load(files_b[name])
        if not same_bytes:
            changed.append((name, _changed_fraction(a, b)))
        img = _compare_image(name, a, b, name.endswith(STRIP_SUFFIX))
        pygame.image.save(img, os.path.join(out_dir, f"{name}.png"))
    with open(os.path.join(out_dir, CHANGED_FILE), "w", encoding="utf-8") as f:
        for name, frac in changed:
            f.write(f"{name}\t{frac * 100:.3f}%\n")
    only_a = [n for n in files_a if n not in files_b]
    only_b = [n for n in files_b if n not in files_a]
    if only_a or only_b:
        with open(os.path.join(out_dir, "_missing.txt"), "w", encoding="utf-8") as f:
            for n in only_a:
                f.write(f"A\t{n}\n")
            for n in only_b:
                f.write(f"B\t{n}\n")
    return len(changed)


__all__ = ["Scene", "SCENES", "scene", "discover", "render", "render_all", "compare",
           "make_sheets"]
