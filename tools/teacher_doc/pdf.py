"""Vafri og PDF: finna Chrome/Edge, mæla fyllingu síðna, prenta, lesa PDF og teikna síðumyndir.

Allt keyrir í undirferli með tímamörkum; vafri sem hangir er drepinn með allri
ferlatrénu (`taskkill /T /F`). Vafrinn fær `--user-data-dir` í
`build/teacher_doc/profile/` svo ekkert er skrifað utan verkefnismöppunnar.

Síðumyndir (kafli 6 í SNID.md), í þessari röð:
  (a) innbyggði PDF-teiknarinn í Windows (`Windows.Data.Pdf` úr `powershell.exe`);
  (b) ekkert annað er til á vélinni án uppsetningar (poppler/ghostscript/mutool er leitað að);
  (c) skjámynd vafrans af hverri síðu HTML-skjalsins ("úr HTML, ekki PDF").
"""
from __future__ import annotations

import html
import json
import os
import re
import shutil
import subprocess
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / "build" / "teacher_doc"
PROFILE = WORK / "profile"

A4_PT = (595.28, 841.89)
A4_TOL_PT = 3.0
PRINT_TIMEOUT_S = 120
DUMP_TIMEOUT_S = 90
RENDER_TIMEOUT_S = 180
SHOT_TIMEOUT_S = 60
PAGE_PX = (794, 1123)       # A4 í CSS px (96 dpi)

BROWSER_PATHS = [
    ("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    ("Chrome", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    ("Chrome", os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe")),
    ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ("Edge", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ("Edge", os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\Edge\Application\msedge.exe")),
]


class PdfError(RuntimeError):
    pass


# ── Undirferli ───────────────────────────────────────────────────────────
def run(args, timeout, cwd=None):
    """Keyrir `args`; skilar (skilakóði, stdout, stderr). Drepur ferlatréð eftir `timeout`."""
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd=cwd,
                            creationflags=flags)
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        out, err = proc.communicate()
        raise PdfError(f"tímamörk ({timeout} s): {Path(args[0]).name}")
    return proc.returncode, out.decode("utf-8", "replace"), err.decode("utf-8", "replace")


def _kill_tree(proc):
    if os.name == "nt":
        try:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, timeout=20)
        except Exception:
            pass
    try:
        proc.kill()
    except Exception:
        pass


# ── Vafri ────────────────────────────────────────────────────────────────
def find_browsers() -> list[dict]:
    """Vafrar sem eru til, Chrome fyrst: [{"name", "path", "version"}]."""
    out, seen = [], set()
    extra = os.environ.get("TEACHER_DOC_BROWSER")
    paths = ([("Vafri", extra)] if extra else []) + BROWSER_PATHS
    for name, p in paths:
        if p and os.path.isfile(p) and p.lower() not in seen:
            seen.add(p.lower())
            out.append({"name": name, "path": p, "version": _version(p)})
    return out


def _version(exe: str) -> str:
    folder = Path(exe).parent
    vers = []
    for d in folder.iterdir() if folder.is_dir() else []:
        if d.is_dir() and re.fullmatch(r"\d+\.\d+\.\d+\.\d+", d.name):
            vers.append(tuple(int(x) for x in d.name.split(".")))
    return ".".join(map(str, max(vers))) if vers else "?"


def _file_url(path: Path) -> str:
    return Path(path).resolve().as_uri()


def _base_args(browser: dict) -> list[str]:
    PROFILE.mkdir(parents=True, exist_ok=True)
    prof = PROFILE / browser["name"].lower()
    return [browser["path"], "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
            "--disable-extensions", "--disable-background-networking", "--disable-sync",
            "--allow-file-access-from-files", f"--user-data-dir={prof}"]


PRINT_FLAGS = ["--headless=new", "--print-to-pdf=…", "--no-pdf-header-footer", "--disable-gpu",
               "--user-data-dir=build/teacher_doc/profile/<vafri>"]


def measure(html_path: Path, browser: dict) -> list[dict]:
    """Keyrir mælieintakið með `--dump-dom` og les fyllingu hverrar síðu."""
    args = _base_args(browser) + ["--virtual-time-budget=4000", "--window-size=1200,1600",
                                  "--dump-dom", _file_url(html_path)]
    code, out, err = run(args, DUMP_TIMEOUT_S)
    m = re.search(r'<pre id="measure">(.*?)</pre>', out, re.S)
    if not m:
        raise PdfError(f"mæling fannst ekki í --dump-dom (kóði {code}): {err.strip()[-300:]}")
    return json.loads(html.unescape(m.group(1)))


def print_pdf(html_path: Path, pdf_path: Path, browser: dict) -> None:
    pdf_path = Path(pdf_path)
    tmp = pdf_path.with_suffix(".tmp.pdf")
    if tmp.exists():
        tmp.unlink()
    args = _base_args(browser) + ["--no-pdf-header-footer", "--virtual-time-budget=4000",
                                  f"--print-to-pdf={tmp}", _file_url(html_path)]
    code, out, err = run(args, PRINT_TIMEOUT_S)
    if not tmp.exists() or tmp.stat().st_size < 100:
        raise PdfError(f"{browser['name']} skrifaði ekkert PDF (kóði {code}): {(err or out).strip()[-300:]}")
    os.replace(tmp, pdf_path)


def print_with_any(html_path: Path, pdf_path: Path, browsers: list[dict]) -> tuple[dict, list[str]]:
    """Reynir hvern vafra í röð. Skilar (vafrinn sem tókst, villur hinna)."""
    errors = []
    for b in browsers:
        try:
            print_pdf(html_path, pdf_path, b)
            return b, errors
        except PdfError as e:
            errors.append(f"{b['name']}: {e}")
    raise PdfError("; ".join(errors) or "enginn vafri fannst")


# ── PDF-lestur (staðalsafn) ──────────────────────────────────────────────
_STREAM = re.compile(rb"stream\r?\n(.*?)\r?\nendstream", re.S)
_PAGE = re.compile(rb"/Type\s*/Page(?![a-zA-Z])")
_COUNT = re.compile(rb"/Type\s*/Pages\b[^>]*?/Count\s+(\d+)|/Count\s+(\d+)[^>]*?/Type\s*/Pages\b", re.S)
_MEDIABOX = re.compile(rb"/MediaBox\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]")


def _bodies(data: bytes) -> list[bytes]:
    """Hrá bætin og öll streymi sem afþjappast (hlutstreymi geta geymt síðuhluti)."""
    out = [data]
    for m in _STREAM.finditer(data):
        raw = m.group(1)
        try:
            dec = zlib.decompress(raw)
        except zlib.error:
            continue
        if b"/Type" in dec:
            out.append(dec)
    return out


def read_pdf(path) -> dict:
    """{"pages": N, "sizes": [(w_pt, h_pt)], "a4": bool, "bytes": stærð}."""
    data = Path(path).read_bytes()
    if not data.startswith(b"%PDF"):
        raise PdfError("ekki PDF-skrá")
    pages, sizes, counts = 0, [], []
    for body in _bodies(data):
        pages += len(_PAGE.findall(body))
        for m in _COUNT.finditer(body):
            counts.append(int(m.group(1) or m.group(2)))
        for m in _MEDIABOX.finditer(body):
            x0, y0, x1, y1 = (float(v) for v in m.groups())
            sizes.append((round(x1 - x0, 2), round(y1 - y0, 2)))
    if counts:
        root = max(counts)
        if pages != root:
            pages = root
    a4 = bool(sizes) and all(abs(w - A4_PT[0]) <= A4_TOL_PT and abs(h - A4_PT[1]) <= A4_TOL_PT for w, h in sizes)
    return {"pages": pages, "sizes": sorted(set(sizes)), "a4": a4, "bytes": len(data)}


# ── Síðumyndir ───────────────────────────────────────────────────────────
PS_RENDER = r"""
param([string]$Pdf, [string]$OutDir, [int]$Width = 1240)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
$null = [Windows.Storage.Streams.InMemoryRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$ext = [System.WindowsRuntimeSystemExtensions].GetMethods()
$asTaskOp = ($ext | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$asTaskAct = ($ext | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function Await($op, [Type]$t) { $task = $asTaskOp.MakeGenericMethod($t).Invoke($null, @($op)); $task.Wait(-1) | Out-Null; $task.Result }
function AwaitAction($op) { $task = $asTaskAct.Invoke($null, @($op)); $task.Wait(-1) | Out-Null }
$file = Await ([Windows.Storage.StorageFile]::GetFileFromPathAsync($Pdf)) ([Windows.Storage.StorageFile])
$doc = Await ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync($file)) ([Windows.Data.Pdf.PdfDocument])
$n = $doc.PageCount
for ($i = 0; $i -lt $n; $i++) {
  $page = $doc.GetPage($i)
  $opts = New-Object Windows.Data.Pdf.PdfPageRenderOptions
  $opts.DestinationWidth = $Width
  $opts.DestinationHeight = [uint32][math]::Round($Width * $page.Size.Height / $page.Size.Width)
  $stream = New-Object Windows.Storage.Streams.InMemoryRandomAccessStream
  AwaitAction ($page.RenderToStreamAsync($stream, $opts))
  $net = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream.GetInputStreamAt(0))
  $out = Join-Path $OutDir ('{0:D2}.png' -f ($i + 1))
  $fs = [System.IO.File]::Create($out)
  $net.CopyTo($fs); $fs.Close(); $net.Close(); $stream.Dispose(); $page.Dispose()
  Write-Output "PAGE $($i+1)"
}
Write-Output "COUNT $n"
"""


def _clear_pages(out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    for f in out_dir.glob("[0-9][0-9].png"):
        f.unlink()


def render_pages_windows(pdf_path: Path, out_dir: Path, width: int = 1240) -> list[Path]:
    """(a) Windows.Data.Pdf úr powershell.exe."""
    ps = shutil.which("powershell.exe") or shutil.which("powershell")
    if not ps:
        raise PdfError("powershell.exe fannst ekki")
    script = WORK / "render_pdf_pages.ps1"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(PS_RENDER, encoding="utf-8-sig")
    _clear_pages(out_dir)
    code, out, err = run([ps, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script),
                          "-Pdf", str(Path(pdf_path).resolve()), "-OutDir", str(Path(out_dir).resolve()),
                          "-Width", str(width)], RENDER_TIMEOUT_S)
    files = sorted(out_dir.glob("[0-9][0-9].png"))
    if code != 0 or not files:
        raise PdfError(f"Windows.Data.Pdf brást (kóði {code}): {(err or out).strip()[-300:]}")
    return files


def render_pages_tools(pdf_path: Path, out_dir: Path, width: int = 1240) -> list[Path]:
    """(b) pdftoppm eða mutool ef annað hvort er á vélinni."""
    pdftoppm = shutil.which("pdftoppm")
    mutool = shutil.which("mutool")
    _clear_pages(out_dir)
    if pdftoppm:
        run([pdftoppm, "-png", "-scale-to-x", str(width), "-scale-to-y", "-1", str(pdf_path),
             str(out_dir / "p")], RENDER_TIMEOUT_S)
        for f in sorted(out_dir.glob("p-*.png")):
            n = int(re.search(r"(\d+)\.png$", f.name).group(1))
            os.replace(f, out_dir / f"{n:02d}.png")
    elif mutool:
        run([mutool, "draw", "-w", str(width), "-o", str(out_dir / "%02d.png"), str(pdf_path)], RENDER_TIMEOUT_S)
    else:
        raise PdfError("hvorki pdftoppm né mutool er á vélinni")
    files = sorted(out_dir.glob("[0-9][0-9].png"))
    if not files:
        raise PdfError("engar síðumyndir")
    return files


def render_pages_html(html_text: str, out_dir: Path, browser: dict, width: int = 1240) -> list[Path]:
    """(c) skjámynd vafrans af hverri síðu HTML-skjalsins (ekki PDF)."""
    _clear_pages(out_dir)
    parts = re.split(r'(?=<section class="page)', html_text)
    head, pages = parts[0], parts[1:]
    if pages:
        pages[-1] = pages[-1].split("</body>")[0]
    tmpdir = WORK / "page_html"
    tmpdir.mkdir(parents=True, exist_ok=True)
    scale = width / PAGE_PX[0]
    files = []
    for i, sec in enumerate(pages, start=1):
        one = tmpdir / f"{i:02d}.html"
        one.write_text(head + sec + "</body></html>", encoding="utf-8")
        out = out_dir / f"{i:02d}.png"
        args = _base_args(browser) + [f"--window-size={PAGE_PX[0]},{PAGE_PX[1]}",
                                      f"--force-device-scale-factor={scale:.4f}", "--hide-scrollbars",
                                      f"--screenshot={out}", _file_url(one)]
        run(args, SHOT_TIMEOUT_S)
        if out.exists():
            files.append(out)
    if not files:
        raise PdfError("skjámyndir vafrans brugðust")
    return files


def render_pages(pdf_path, out_dir, html_text: str | None = None, browser: dict | None = None,
                 width: int = 1240) -> tuple[str, list[Path], list[str]]:
    """Reynir (a), (b), (c). Skilar (leið, skrár, villur leiðanna sem brugðust)."""
    errors = []
    out_dir = Path(out_dir)
    try:
        return "Windows.Data.Pdf (powershell.exe) úr PDF", render_pages_windows(Path(pdf_path), out_dir, width), errors
    except (PdfError, OSError) as e:
        errors.append(f"(a) {e}")
    try:
        return "pdftoppm/mutool úr PDF", render_pages_tools(Path(pdf_path), out_dir, width), errors
    except (PdfError, OSError) as e:
        errors.append(f"(b) {e}")
    if html_text and browser:
        try:
            return ("skjámynd vafrans: úr HTML, ekki PDF",
                    render_pages_html(html_text, out_dir, browser, width), errors)
        except (PdfError, OSError) as e:
            errors.append(f"(c) {e}")
    raise PdfError("; ".join(errors))


def png_dims(path) -> tuple[int, int]:
    import struct
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])

