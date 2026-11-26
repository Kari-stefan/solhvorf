"""Skjámyndir leiksins fyrir hönnunarskjal kennarans (D3; SNID.md kafli 3.4 og 7).

Allar myndir eru ALVÖRU skjámyndir teknar með leiknum sjálfum í undirferli:

- senur:  `python main.py --scenes DIR --scene A --scene B ...` (allar senur sem vantar
  í EINNI keyrslu; nafngreindar senur með föstum seed, solhvorf/scenes/);
- smoke:  `python main.py --smoke N --screenshot PATH` (ein keyrsla á hvert N).

Eina eftirvinnslan er skurður (`crop`) og smækkun (`width`).

Skyndiminni: build/teacher_doc/shots/ (`scenes/<nafn>.png`, `smoke/smoke_<N>.png` og
`index.json`). Mynd er endurnýtt ef hún er til og lykillinn er óbreyttur. Lykillinn er
`git HEAD` + nýjasta mtime (ns) allra skráa í solhvorf/ (án __pycache__) og main.py.
Lykillinn er reiknaður einu sinni í hverju ferli (og aftur í hverju `ensure`), svo
myndirnar í einni smíð koma allar úr sömu útgáfu kóðans. `fresh=True` tekur myndirnar
upp á nýtt, þó aðeins einu sinni í hverju ferli.

Undirferlin nota Python úr .venv (annars sys.executable), SDL_VIDEODRIVER=dummy,
SDL_AUDIODRIVER=dummy og tímamörk. Bregðist keyrsla kemur `ShotError` með úttaki hennar.
Ekkert er skrifað utan build/teacher_doc/ (leikurinn skrifar aldrei í save/ í --scenes
eða --smoke).
"""

from __future__ import annotations

import difflib
import io
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHOTS_DIR = ROOT / "build" / "teacher_doc" / "shots"
SCENE_DIR = SHOTS_DIR / "scenes"
SMOKE_DIR = SHOTS_DIR / "smoke"
RENDER_DIR = SHOTS_DIR / "_render"          # vinnumappa `--scenes` (myndirnar færðar úr)
INDEX_FILE = SHOTS_DIR / "index.json"
MAIN = ROOT / "main.py"
CODE_DIR = ROOT / "solhvorf"

SCREEN_SIZE = (1280, 720)
MAX_WIDTH = 1280
SCENES_TIMEOUT_BASE_S = 120                 # + á hverja senu
SCENES_TIMEOUT_PER_S = 10
SMOKE_TIMEOUT_BASE_S = 120                  # + á hvert skref
SMOKE_TIMEOUT_PER_STEP_S = 0.05
GIT_TIMEOUT_S = 10
OUTPUT_TAIL_LINES = 60
CLOSE_MATCHES = 5


class ShotError(RuntimeError):
    """Skjámynd fékkst ekki (óþekkt sena, undirferli brást eða rann út á tíma)."""


# ── Umhverfi ──────────────────────────────────────
def _env():
    env = dict(os.environ)
    env["SDL_VIDEODRIVER"] = "dummy"
    env["SDL_AUDIODRIVER"] = "dummy"
    env["PYTHONIOENCODING"] = "utf-8"
    env.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    return env


def python_exe() -> str:
    """Python úr .venv ef það er til (Windows eða POSIX), annars sys.executable."""
    for rel in (("Scripts", "python.exe"), ("bin", "python")):
        p = ROOT / ".venv" / rel[0] / rel[1]
        if p.exists():
            return str(p)
    return sys.executable


def _pygame():
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    import pygame
    return pygame


# ── Lykill skyndiminnis ───────────────────────────
def _git_head() -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                           text=True, timeout=GIT_TIMEOUT_S)
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return "nogit"


def _newest_mtime() -> int:
    newest = MAIN.stat().st_mtime_ns if MAIN.exists() else 0
    for dirpath, dirnames, filenames in os.walk(CODE_DIR):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for fn in filenames:
            try:
                newest = max(newest, os.stat(os.path.join(dirpath, fn)).st_mtime_ns)
            except OSError:
                pass
    return newest


def code_key() -> str:
    """git HEAD + nýjasta mtime í solhvorf/ og main.py (reiknað núna)."""
    return f"{_git_head()}:{_newest_mtime()}"


_state = {"key": None, "taken": set(), "available": None}


def _key(refresh=False) -> str:
    if refresh or _state["key"] is None:
        _state["key"] = code_key()
    return _state["key"]


# ── Skrá yfir myndir ──────────────────────────────
def _load_index() -> dict:
    try:
        with open(INDEX_FILE, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            data.setdefault("scenes", {})
            data.setdefault("smoke", {})
            return data
    except (OSError, ValueError):
        pass
    return {"scenes": {}, "smoke": {}}


def _save_index(data: dict) -> None:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    tmp = INDEX_FILE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)
    os.replace(tmp, INDEX_FILE)


def _scene_path(name: str) -> Path:
    return SCENE_DIR / f"{name}.png"


def _smoke_path(steps: int) -> Path:
    return SMOKE_DIR / f"smoke_{int(steps)}.png"


def _scene_ok(index, name, key) -> bool:
    entry = index["scenes"].get(name)
    return bool(entry and entry.get("key") == key and _scene_path(name).exists())


def _smoke_ok(index, steps, key) -> bool:
    entry = index["smoke"].get(str(int(steps)))
    return bool(entry and entry.get("key") == key and entry.get("ok")
                and _smoke_path(steps).exists())


# ── Senuskráin ────────────────────────────────────
def available() -> set[str]:
    """Nöfn allra skráðra sena (solhvorf.scenes.discover(); ekkert teiknað)."""
    if _state["available"] is None:
        _pygame()
        root = str(ROOT)
        if root not in sys.path:
            sys.path.insert(0, root)
        from solhvorf import scenes
        _state["available"] = set(scenes.discover())
    return set(_state["available"])


def _check_names(names) -> None:
    known = available()
    unknown = [n for n in names if n not in known]
    if not unknown:
        return
    lines = []
    for n in unknown:
        near = difflib.get_close_matches(n, sorted(known), n=CLOSE_MATCHES, cutoff=0.4)
        hint = ", ".join(near) if near else "engin lík nöfn"
        lines.append(f"óþekkt sena „{n}“ (líkust: {hint})")
    raise ShotError("; ".join(lines))


# ── Undirferli ────────────────────────────────────
def _tail(text: str) -> str:
    lines = (text or "").splitlines()
    return "\n".join(lines[-OUTPUT_TAIL_LINES:])


def _run(args, timeout):
    """Keyrir main.py með args; skilar (skilakóði, úttak, sekúndur)."""
    cmd = [python_exe(), str(MAIN), *args]
    t0 = time.perf_counter()
    try:
        r = subprocess.run(cmd, cwd=ROOT, env=_env(), capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or "") + (exc.stderr or "")
        if isinstance(out, bytes):
            out = out.decode("utf-8", "replace")
        raise ShotError(f"{' '.join(args)}: rann út á tíma ({timeout:.0f} s)\n{_tail(out)}")
    return r.returncode, (r.stdout or "") + (r.stderr or ""), time.perf_counter() - t0


def _take_scenes(names, key, index) -> None:
    RENDER_DIR.mkdir(parents=True, exist_ok=True)
    SCENE_DIR.mkdir(parents=True, exist_ok=True)
    for fn in os.listdir(RENDER_DIR):           # gamlar myndir úr fyrri keyrslu
        if fn.endswith(".png") or fn.endswith(".txt"):
            os.remove(RENDER_DIR / fn)
    args = ["--scenes", str(RENDER_DIR)]
    for n in names:
        args += ["--scene", n]
    timeout = SCENES_TIMEOUT_BASE_S + SCENES_TIMEOUT_PER_S * len(names)
    code, out, secs = _run(args, timeout)
    missing = [n for n in names if not (RENDER_DIR / f"{n}.png").exists()]
    if code != 0 or missing:
        raise ShotError(f"--scenes brást (skilakóði {code}; vantar: "
                        f"{', '.join(missing) or 'ekkert'})\n{_tail(out)}")
    for n in names:
        os.replace(RENDER_DIR / f"{n}.png", _scene_path(n))
        index["scenes"][n] = {"key": key, "seconds": round(secs, 3)}
        _state["taken"].add(("scene", n))
    _save_index(index)


def _take_smoke(steps, key, index) -> None:
    steps = int(steps)
    SMOKE_DIR.mkdir(parents=True, exist_ok=True)
    path = _smoke_path(steps)
    tmp = SMOKE_DIR / f"smoke_{steps}.tmp.png"
    if tmp.exists():
        os.remove(tmp)
    timeout = SMOKE_TIMEOUT_BASE_S + SMOKE_TIMEOUT_PER_STEP_S * steps
    code, out, secs = _run(["--smoke", str(steps), "--screenshot", str(tmp)], timeout)
    ok = code == 0 and tmp.exists()
    index["smoke"][str(steps)] = {"key": key, "steps": steps, "ok": ok, "code": code,
                                  "seconds": round(secs, 3)}
    _save_index(index)
    if not ok:
        raise ShotError(f"--smoke {steps} brást (skilakóði {code})\n{_tail(out)}")
    os.replace(tmp, path)
    _state["taken"].add(("smoke", steps))


# ── Viðmótið (SNID.md kafli 7) ────────────────────
def ensure(names, smoke_steps=(), fresh=False) -> None:
    """Tekur allar senur í `names` sem vantar í EINU undirferli og eina smoke-keyrslu á
    hvert N í `smoke_steps`. Óþekkt senunafn → ShotError með líkustu nöfnunum."""
    names = list(dict.fromkeys(names or ()))
    steps_list = list(dict.fromkeys(int(s) for s in (smoke_steps or ())))
    _check_names(names)
    key = _key(refresh=True)
    index = _load_index()
    todo = []
    for n in names:
        if fresh and ("scene", n) not in _state["taken"]:
            todo.append(n)
        elif not _scene_ok(index, n, key):
            todo.append(n)
    if todo:
        _take_scenes(todo, key, index)
    for s in steps_list:
        if (fresh and ("smoke", s) not in _state["taken"]) or not _smoke_ok(index, s, key):
            _take_smoke(s, key, index)


def _process(path: Path, crop=None, width=None) -> bytes:
    if crop is None and width is None:
        return path.read_bytes()
    pygame = _pygame()
    img = pygame.image.load(str(path))
    if crop is not None:
        x, y, w, h = (int(v) for v in crop)
        rect = pygame.Rect(x, y, w, h)
        if w <= 0 or h <= 0 or not img.get_rect().contains(rect):
            raise ShotError(f"crop {tuple(crop)} er utan myndarinnar {img.get_size()}")
        img = img.subsurface(rect).copy()
    w, h = img.get_size()
    if width is not None:
        width = int(width)
        if width <= 0:
            raise ShotError(f"width verður að vera jákvæð ({width})")
    target = min(width or w, MAX_WIDTH, w)          # aldrei stækkað
    if target < w:
        th = max(1, round(h * target / w))
        if w % target == 0 and h % (w // target) == 0:
            img = pygame.transform.scale(img, (target, h // (w // target)))  # heiltöluhlutfall
        else:
            if img.get_bitsize() not in (24, 32):
                img = img.convert(32, 0)
            img = pygame.transform.smoothscale(img, (target, th))
    buf = io.BytesIO()
    pygame.image.save(img, buf, "shot.png")
    return buf.getvalue()


def scene(name: str, crop=None, width=None) -> bytes:
    """PNG-bæti senunnar `name` (tekin ef hana vantar). crop=(x, y, w, h) í pixlum
    upprunalegu myndarinnar (1280 × 720); width minnkar (aldrei stækkar)."""
    index = _load_index()
    if not _scene_ok(index, name, _key()):
        ensure([name])
    return _process(_scene_path(name), crop, width)


def smoke(steps: int, crop=None, width=None) -> bytes:
    """PNG-bæti síðasta ramma `main.py --smoke steps --screenshot`."""
    steps = int(steps)
    index = _load_index()
    if not _smoke_ok(index, steps, _key()):
        ensure([], [steps])
    return _process(_smoke_path(steps), crop, width)


def smoke_info(steps: int) -> dict:
    """{"steps": N, "ok": skilakóði == 0, "seconds": ...} úr keyrslunni sem tók myndina."""
    steps = int(steps)
    index = _load_index()
    if not _smoke_ok(index, steps, _key()):
        ensure([], [steps])
        index = _load_index()
    e = index["smoke"][str(steps)]
    return {"steps": steps, "ok": bool(e.get("ok")), "seconds": float(e.get("seconds", 0.0))}


def _main(argv=None) -> int:
    """`python tools/teacher_doc/shots.py [--fresh] [--smoke N ...] NAFN ...`"""
    import argparse
    ap = argparse.ArgumentParser(description="Skjámyndir leiksins fyrir skjalið")
    ap.add_argument("names", nargs="*")
    ap.add_argument("--smoke", type=int, action="append", default=[])
    ap.add_argument("--fresh", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    if a.list:
        print("\n".join(sorted(available())))
        return 0
    t0 = time.perf_counter()
    try:
        ensure(a.names, a.smoke, fresh=a.fresh)
    except ShotError as exc:
        print(exc, file=sys.stderr)
        return 1
    print(f"{len(a.names)} senur, {len(a.smoke)} smoke: {time.perf_counter() - t0:.2f} s")
    return 0


if __name__ == "__main__":
    sys.exit(_main())


__all__ = ["ensure", "scene", "smoke", "available", "smoke_info", "ShotError", "code_key",
           "SHOTS_DIR"]
