"""test_v31_pakkun.py (v3 · V31): pökkun án `.exe` (PLAN-V3.md, V31 liðir 1–5).

- Eitt útgáfunúmer: `solhvorf._version.__version__` == `solhvorf.__version__` ==
  `config.VERSION` (PEP 440); `import solhvorf` flytur hvorki inn pygame né efnispakka.
- `python -m solhvorf` (`solhvorf/__main__.py`); `main.py` er þunn skel sem flytur
  föllin áfram. `main.main` er umbúðafall (ekki sama hlutur og `solhvorf.__main__.main`):
  `tests/test_v09_window.py::test_main_sets_dpi_awareness_first` les `main`-fallið í
  `main.py` og krefst þess að DPI-vísirinn sé fyrsta skipun þess.
- `pyproject.toml` (tomllib); `requirements.txt` óbreytt.
- `--selfcheck` (headless, skrifar ekkert) og `--report PATH`.
"""

import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PEP440 = re.compile(r"^\d+\.\d+\.\d+((a|b|rc)\d+)?$")


def _run(args, **kw):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    env.update(kw.pop("env", {}))
    return subprocess.run([sys.executable] + args, cwd=ROOT, env=env, text=True,
                          capture_output=True, encoding="utf-8", timeout=120, **kw)


# ── Útgáfa ───────────────────────────────────────
def test_version_single_source():
    import solhvorf
    from solhvorf import _version, config
    assert solhvorf.__version__ == config.VERSION == _version.__version__
    assert PEP440.match(solhvorf.__version__)
    assert solhvorf.__version__ == "3.0.0"                # v3 · V48: var "3.0.0b1"


def test_import_solhvorf_is_light():
    code = ("import sys, solhvorf\n"
            "print('PG', 'pygame' in sys.modules)\n"
            "print('PACKS', any(m.startswith('solhvorf.content') for m in sys.modules))\n"
            "print('V', solhvorf.__version__)\n")
    out = _run(["-c", code])
    assert out.returncode == 0, out.stderr[-2000:]
    assert "PG False" in out.stdout and "PACKS False" in out.stdout
    assert "V 3.0.0" in out.stdout and "3.0.0b1" not in out.stdout    # v3 · V48


def test_pack_imports_no_pygame():
    code = ("import sys\nfrom solhvorf.content.packs import v31_pakkun\n"
            "print('PG', 'pygame' in sys.modules)\n")
    out = _run(["-c", code])
    assert out.returncode == 0, out.stderr[-2000:]
    assert "PG False" in out.stdout


def test_cli_strings_registered():
    from solhvorf import content, strings
    from solhvorf.content.packs.v31_pakkun import CLI_TEXTS
    content.ensure_loaded()
    assert "v31_pakkun" in content.REGISTRY.packs
    for key, text in CLI_TEXTS.items():
        assert strings.CLI[key] == text
    assert strings.CLI["sc_ok"] == "Sjálfsprófun: í lagi"
    assert strings.CLI["sc_fail"] == "Sjálfsprófun: FELLUR ({what})"
    assert strings.CLI["sc_pygame"] == "{dist}: {v} · SDL {sdl}"      # X27 (var "pygame-ce: …")


# ── python -m solhvorf og main.py ─────────────────
@pytest.mark.slow
def test_python_m_solhvorf_smoke(tmp_path):
    out = _run(["-m", "solhvorf", "--smoke", "60"],
               env={"SOLHVORF_HOME": str(tmp_path / "home")})
    assert out.returncode == 0, out.stderr[-2000:]


def test_main_py_reexports(monkeypatch):
    import main
    import solhvorf.__main__ as cli
    for name in ("apply_addon_args", "parse_args", "run_benchmark", "run_scenes",
                 "reconfigure_streams", "startup_crash", "run_selfcheck"):
        assert getattr(main, name) is getattr(cli, name), name
    seen = []
    monkeypatch.setattr(cli, "main", lambda argv=None: seen.append(argv) or 5)
    assert main.main(["--smoke", "1"]) == 5
    assert seen == [["--smoke", "1"]]


def test_main_py_is_thin():
    text = (ROOT / "main.py").read_text(encoding="utf-8")
    assert "from solhvorf.__main__ import" in text
    assert "argparse" not in text.split('"""', 2)[2]
    assert len(text.splitlines()) < 40


def test_prog_name(capsys):
    import solhvorf.__main__ as cli
    with pytest.raises(SystemExit):
        cli.parse_args(["--help"])
    assert capsys.readouterr().out.startswith("usage: solhvorf")
    args = cli.parse_args(["--selfcheck", "--report", "x.txt"])
    assert args.selfcheck is True and args.report == "x.txt"
    plain = cli.parse_args([])
    assert plain.selfcheck is False and plain.report is None


# ── pyproject.toml og requirements.txt ────────────
def test_pyproject():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert data["build-system"] == {"requires": ["setuptools>=69"],
                                    "build-backend": "setuptools.build_meta"}
    project = data["project"]
    assert project["name"] == "solhvorf"
    assert project["dynamic"] == ["version"]
    assert project["requires-python"] == ">=3.12"
    reqs = [line.strip() for line in
            (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")]
    assert project["dependencies"] == reqs
    assert project["scripts"] == {"solhvorf": "solhvorf.__main__:main"}
    tool = data["tool"]
    assert tool["setuptools"]["dynamic"] == {"version": {"attr": "solhvorf._version.__version__"}}
    assert tool["setuptools"]["packages"]["find"] == {"include": ["solhvorf*"]}
    pytest_cfg = tool["pytest"]["ini_options"]
    assert pytest_cfg["testpaths"] == ["tests"]
    assert any(m.startswith("slow:") for m in pytest_cfg["markers"])


def test_requirements_untouched():
    lines = [line.strip() for line in
             (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
             if line.strip()]
    assert lines == ["pygame==2.6.1"]          # X27 (var "pygame-ce==2.5.8")


# ── --selfcheck og --report ───────────────────────
@pytest.fixture
def cli(monkeypatch, tmp_path):
    import solhvorf.__main__ as module
    monkeypatch.setenv("SOLHVORF_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")
    return module


def _count(lines, prefix):
    (line,) = [ln for ln in lines if ln.startswith(prefix)]
    return int(line[len(prefix):].split()[0])


def test_selfcheck_ok(cli, capsys, tmp_path):
    from solhvorf import addons, content
    assert cli.main(["--selfcheck"]) == 0
    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[-1] == "Sjálfsprófun: í lagi"
    assert _count(lines, "viðbætur: ") == len(addons.discover()) >= 16
    assert _count(lines, "senur: ") >= 46
    assert _count(lines, "efnispakkar: ") == len(content.REGISTRY.packs) >= 1
    assert _count(lines, "hljóð-id: ") >= 1
    assert "útgáfa: 3.0.0" in lines                        # v3 · V48: var "3.0.0b1"
    assert "keyrsla: úr kóða" in lines
    assert "letur: í lagi" in lines
    assert any(ln.startswith("python: ") for ln in lines)
    from solhvorf.core import pgcompat         # X27 (var ln.startswith("pygame-ce: "))
    assert any(ln.startswith(f"{pgcompat.DIST_NAME}: ") and " · SDL " in ln for ln in lines)
    assert f"vistun: {tmp_path / 'home' / 'save.json'}" in lines
    assert not (tmp_path / "home").exists()           # skrifar ekkert


def test_selfcheck_fails_without_addons(cli, capsys, monkeypatch):
    from solhvorf import addons
    monkeypatch.setattr(addons, "discover", lambda *a, **k: [])
    assert cli.main(["--selfcheck"]) == 1
    lines = capsys.readouterr().out.strip().splitlines()
    assert "viðbætur: 0" in lines
    assert lines[-1] == "Sjálfsprófun: FELLUR (viðbætur)"


def test_selfcheck_fails_on_version_mismatch(cli, capsys, monkeypatch):
    from solhvorf import config
    monkeypatch.setattr(config, "VERSION", "0.0.1")
    assert cli.main(["--selfcheck"]) == 1
    assert capsys.readouterr().out.strip().splitlines()[-1] == "Sjálfsprófun: FELLUR (útgáfa)"


def test_selfcheck_fails_on_broken_font(cli, capsys, monkeypatch):
    import pygame

    def broken(*a, **k):
        raise pygame.error("ekkert letur")

    monkeypatch.setattr(pygame.font, "Font", broken)
    assert cli.main(["--selfcheck"]) == 1
    captured = capsys.readouterr()
    lines = captured.out.strip().splitlines()
    assert "letur: VANTAR" in lines
    assert lines[-1] == "Sjálfsprófun: FELLUR (letur)"
    assert "ekkert letur" in captured.err


def test_selfcheck_fails_on_broken_pack(cli, capsys, monkeypatch):
    def boom():
        raise ImportError("brotinn efnispakki")

    monkeypatch.setattr(cli, "_import_packs", boom)
    assert cli.main(["--selfcheck"]) == 1
    assert capsys.readouterr().out.strip().splitlines()[-1] == \
        "Sjálfsprófun: FELLUR (efnispakkar)"


def test_report_writes_same_lines(cli, capsys, tmp_path):
    report = tmp_path / "out" / "selfcheck.txt"
    assert cli.main(["--selfcheck", "--report", str(report)]) == 0
    printed = capsys.readouterr().out.splitlines()
    written = report.read_text(encoding="utf-8").splitlines()
    assert written == printed
    assert written[-1] == "Sjálfsprófun: í lagi"
    assert not (tmp_path / "home").exists()


def test_report_without_stdout(cli, monkeypatch, tmp_path):
    """.exe án console: sys.stdout er None; skýrslan fær línurnar samt."""
    report = tmp_path / "r.txt"
    monkeypatch.setattr(sys, "stdout", None)
    assert cli.main(["--selfcheck", "--report", str(report)]) == 0
    assert report.read_text(encoding="utf-8").splitlines()[-1] == "Sjálfsprófun: í lagi"


def test_report_includes_traceback(cli, capsys, monkeypatch, tmp_path):
    def boom():
        raise RuntimeError("prófvilla V31")

    monkeypatch.setattr(cli, "selfcheck_lines", boom)
    report = tmp_path / "r.txt"
    assert cli.main(["--selfcheck", "--report", str(report)]) == 1
    text = report.read_text(encoding="utf-8")
    assert "Traceback" in text and "prófvilla V31" in text
    assert text.splitlines()[-1] == "Sjálfsprófun: FELLUR (?)"


@pytest.mark.slow
def test_selfcheck_subprocess_both_entry_points(tmp_path):
    home = tmp_path / "home"
    a = _run(["-m", "solhvorf", "--selfcheck"], env={"SOLHVORF_HOME": str(home)})
    b = _run(["main.py", "--selfcheck"], env={"SOLHVORF_HOME": str(home)})
    assert a.returncode == 0 and b.returncode == 0, (a.stderr + b.stderr)[-2000:]
    assert a.stdout == b.stdout
    assert "Sjálfsprófun: í lagi" in a.stdout
    assert not home.exists()
