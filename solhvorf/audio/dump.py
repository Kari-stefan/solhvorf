"""--audio-dump DIR (v3 · V07): hvert hljóð sem WAV og mælingar á því, án eyrna.

    python main.py --audio-dump DIR
    python -m solhvorf.audio.dump --audio-dump DIR

Skrifar í DIR:
- `<id>.wav` fyrir hvert id í `sounds.ALL_IDS` (mono, 16 bita, 22050 Hz; `wave` úr
  staðalsafninu),
- `mix_<blanda>.wav` fyrir blöndurnar sex í `analysis.WORST_MIXES` (MIX_SECONDS s,
  sjálfgildi stillinga),
- `metrics.txt` og `metrics.json`: ein lína (færsla) per id: flokkur, lengd, toppur,
  RMS, dBA50, klemmd sýni, orka < 100 / 100–300 / > 300 Hz, ráðandi tíðni og „í lagi“
  eða það sem fellur (`analysis.checks`),
- `mixes.txt`: blöndurnar sex með sjálfgildum og með allt á 1,0.
- `music/` (v3 · V15): `<lag>_<stofn>.wav` (ein lengd stofns), `<lag>_<ástand>.wav`
  (blanda yfir eina lengd lagsins með drón hæðarinnar á music × master = 1, fyrir hvert
  ástand lagsins) og `metrics.txt` (lengd, toppur, RMS, dBA50, % yfir 300 Hz, klemmd
  sýni, samskeyti og „í lagi“ eða það sem fellur; `music.stem_checks` / `mix_checks`).

Leikurinn les aldrei hljóðskrár; þetta er úttak eins og `--screenshot`. Hvorki
gluggi né pygame. Neitar slóð sem er `save/` eða undir henni (skilar 1 áður en
nokkuð er skrifað). Skilar 0 þótt viðmið falli (prófin dæma), 1 við villu.
"""

import argparse
import json
import os
import sys
import time
import traceback
import wave
from array import array

from .. import strings
from ..config import AUDIO, SAVE_PATH
from ..meta.save import default_save
from . import analysis, music, sounds
from .music_tracks import TRACKS

SR = AUDIO["sample_rate"]
SAMPLE_WIDTH = 2                      # 16 bita
WAV_CHANNELS = 1
INT16_MIN, INT16_MAX = -32768, 32767
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SAVE_DIR_NAME = "save"
ALL_ONE = (1.0, 1.0, 1.0)             # master, sfx, music
PCT = 100.0

# Hjálpartexti þar til strings.CLI["audio_dump"] er kominn inn (samsetning bylgju 1).
CLI_HELP = ("skrifar hvert hljóð sem WAV (DIR/<id>.wav), blöndurnar sex (mix_*.wav) og "
            "mælingar (metrics.txt, metrics.json, mixes.txt) í DIR; hvorki gluggi né pygame")
TEXT = {
    "forbidden": "--audio-dump: skrifa ekki í {path} (vistun notandans)",
    "done": "--audio-dump: {n} hljóð og {m} blöndur í {path} ({s:.1f} s)",
    "header": ("# {id:13s} {cls:8s} {s:>5s} {peak:>6s} {rms:>6s} {dba:>6s} {clip:>6s} "
               "{b0:>4s} {b1:>4s} {b2:>4s} {f:>7s}  {res}"),
    "row": ("{id:15s} {cls:8s} {s:5.2f} {peak:6.1f} {rms:6.1f} {dba:6.1f} {clip:6d} "
            "{b0:4.0f} {b1:4.0f} {b2:4.0f} {f:7.1f}  {res}"),
    "cols": {"id": "id", "cls": "flokkur", "s": "s", "peak": "toppur", "rms": "RMS",
             "dba": "dBA50", "clip": "klemmd", "b0": "<100", "b1": "-300", "b2": ">300",
             "f": "f_dom", "res": "niðurstaða"},
    "ok": "í lagi",
    "loop": "lykkja",
    "none": "-",
    "mix_defaults": "Blöndur, sjálfgildi (heild {master}, brellur {sfx}, tónlist {music}): "
                    "toppur summu (dBFS; > 0 = klemmt í SDL) og hlutfall klemmdra sýna",
    "mix_all": "Blöndur, allt á 1,0",
    "mix_line": "  {name:12s} {peak:+5.1f} dBFS, klemmt {pct:5.2f}%  ({parts})",
    # ── v3 · V15: music/metrics.txt ──
    "music_done": "--audio-dump: tónlist {n} stofnar og {m} blöndur í {path}",
    "music_header": ("# {id:18s} {s:>6s} {peak:>6s} {rms:>6s} {dba:>6s} {b2:>5s} "
                     "{clip:>6s} {seam:>6s} {raw:>6s}  {res}"),
    "music_row": ("{id:20s} {s:6.2f} {peak:6.1f} {rms:6.1f} {dba:6.1f} {b2:5.1f} "
                  "{clip:6d} {seam:6.2f} {raw:6.2f}  {res}"),
    "music_cols": {"id": "lag_stofn/ástand", "s": "s", "peak": "toppur",
                   "rms": "RMS", "dba": "dBA50", "b2": ">300%", "clip": "klemmd",
                   "seam": "samsk%", "raw": "halli%", "res": "niðurstaða"},
    "music_note": ("# samsk% = stökk í samskeytum umfram stærsta skref í 64 sýnum hvorum "
                   "megin (music.seam_jump); halli% = |s[0] - s[-1]| / toppur "
                   "(analysis seam_rel). Blöndur: drón hæðarinnar á music × master = 1; "
                   "klemmd = sýni yfir 32767."),
}
MUSIC_DIR = "music"


def _norm(path):
    return os.path.normcase(os.path.realpath(os.path.abspath(os.fspath(path))))


def _save_dirs():
    """Möppur vistunar notandans: save/ verkefnisins og mappa SAVE_PATH."""
    dirs = [os.path.join(ROOT, SAVE_DIR_NAME)]
    folder = os.path.dirname(SAVE_PATH)
    if folder:
        dirs.append(folder)
    return [_norm(d) for d in dirs]


def forbidden(path):
    """True ef `path` er vistunarmappa notandans (`save/`) eða undir henni.
    Hreint fall: skoðar aðeins slóðina, býr ekkert til."""
    target = _norm(path)
    for d in _save_dirs():
        try:
            if os.path.commonpath([target, d]) == d:
                return True
        except ValueError:            # ólík drif (Windows)
            continue
    return False


def write_wav(path, samples):
    """Mono, 16 bita, SR Hz. samples: array('h') eða tölur (klemmdar við int16)."""
    if isinstance(samples, array) and samples.typecode == "h":
        data = array("h", samples)
    else:
        data = array("h", [INT16_MAX if v > INT16_MAX else (INT16_MIN if v < INT16_MIN
                                                             else int(round(v)))
                           for v in samples])
    if sys.byteorder == "big":
        data.byteswap()
    with wave.open(os.fspath(path), "wb") as w:
        w.setnchannels(WAV_CHANNELS)
        w.setsampwidth(SAMPLE_WIDTH)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def default_mix():
    """(master, sfx, music) úr sjálfgildum vistunar."""
    s = default_save()["settings"]
    return float(s["master_volume"]), float(s["sfx_volume"]), float(s["music_volume"])


def _row(sid, m, fails):
    cls = analysis.class_of(sid)
    if cls is None:
        cls = TEXT["loop"] if analysis.is_loop(sid) else TEXT["none"]
    b = m["bands"]
    return TEXT["row"].format(
        id=sid, cls=cls, s=m["seconds"], peak=m["peak_dbfs"], rms=m["rms_dbfs"],
        dba=m["dba50"], clip=m["clipped"], b0=b[0] * PCT, b1=b[1] * PCT,
        b2=m["above_300"] * PCT, f=m["f_dom"],
        res=TEXT["ok"] if not fails else "; ".join(fails))


def _json_row(sid, m, fails):
    keep = ("seconds", "peak_dbfs", "rms_dbfs", "rms50_dbfs", "a_corr_db", "dba50",
            "clipped", "above_300", "f_dom", "last_rel", "seam_rel")
    row = {k: (round(m[k], 4) if isinstance(m[k], float) else m[k]) for k in keep if k in m}
    row["class"] = analysis.class_of(sid)
    row["bands"] = [round(v, 4) for v in m["bands"]]
    row["checks"] = list(fails)
    row["ok"] = not fails
    return row


def _mix_rows(gains):
    out = {}
    for name in analysis.WORST_MIXES:
        peak, clipped = analysis.mixdown(name, *gains)
        out[name] = (peak, clipped)
    return out


def dump(out_dir):
    """Skrifar allar skrárnar í out_dir; skilar {"sounds": n, "mixes": m}."""
    os.makedirs(out_dir, exist_ok=True)
    metrics = analysis.measure_all()
    rows_txt = [TEXT["header"].format(**TEXT["cols"])]
    rows_json = {}
    for sid in sounds.ALL_IDS:
        write_wav(os.path.join(out_dir, f"{sid}.wav"), sounds.build(sid))
        fails = analysis.checks(sid, metrics)
        rows_txt.append(_row(sid, metrics[sid], fails))
        rows_json[sid] = _json_row(sid, metrics[sid], fails)

    defaults = default_mix()
    for name in analysis.WORST_MIXES:
        write_wav(os.path.join(out_dir, f"mix_{name}.wav"),
                  analysis.mix_samples(name, *defaults))
    mixes = {"defaults": _mix_rows(defaults), "all_one": _mix_rows(ALL_ONE)}
    master, sfx, music = defaults
    mix_txt = [TEXT["mix_defaults"].format(master=master, sfx=sfx, music=music)]
    for key, title in (("defaults", None), ("all_one", TEXT["mix_all"])):
        if title is not None:
            mix_txt.append(title)
        for name, (peak, clipped) in mixes[key].items():
            parts = " + ".join(sid for sid, _ in analysis.WORST_MIXES[name])
            mix_txt.append(TEXT["mix_line"].format(name=name, peak=peak, pct=clipped * PCT,
                                                   parts=parts))

    with open(os.path.join(out_dir, "metrics.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(rows_txt) + "\n")
    with open(os.path.join(out_dir, "metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"sample_rate": SR, "sounds": rows_json,
                   "mixes": {k: {n: {"peak_dbfs": round(p, 2), "clipped": round(c, 5)}
                                 for n, (p, c) in v.items()} for k, v in mixes.items()},
                   "mix_gains": {"defaults": list(defaults), "all_one": list(ALL_ONE)}},
                  f, indent=1, ensure_ascii=False)
    with open(os.path.join(out_dir, "mixes.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(mix_txt) + "\n")
    stems, state_mixes = dump_music(os.path.join(out_dir, MUSIC_DIR))
    return {"sounds": len(sounds.ALL_IDS), "mixes": len(analysis.WORST_MIXES),
            "music_stems": stems, "music_mixes": state_mixes}


# ── Tónlist (v3 · V15) ────────────────────────────
_music_memo = {}                      # lykill → (sýnin sem voru mæld, mæling)


def _memo_measure(key, samples, loop):
    """analysis.measure geymt meðan sýnin eru þau sömu (sama array-hlutur); dump keyrt
    oftar en einu sinni í sama ferli (próf) mælir þá ekki aftur."""
    hit = _music_memo.get(key)
    if hit is not None and hit[0] is samples:
        return hit[1]
    m = analysis.measure(samples, loop=loop)
    _music_memo[key] = (samples, m)
    return m


def music_stem_rows():
    """[(nafn, sýni, mæling, samskeyti, athugasemdir)] fyrir hvern stofn hvers lags."""
    rows = []
    for tid in TRACKS:
        pcm = music.build_track(tid)
        for name, samples in pcm.items():
            m = _memo_measure(("stem", tid, name), samples, True)
            seam = music.seam_jump(samples)
            rows.append((f"{tid}_{name}", samples, m, seam,
                         music.stem_checks(name, m, seam)))
    return rows


def music_mix_rows():
    """[(nafn, int16-sýni, mæling, toppur, klemmd, athugasemdir)] fyrir hvert ástand
    hvers lags, með drón hæðarinnar á music × master = 1 (music.state_mix)."""
    rows = []
    for tid in TRACKS:
        pcm = music.build_track(tid)
        for state in music.track_states(tid):
            acc = music.state_mix(tid, state, pcm=pcm)
            peak = max((abs(v) for v in acc), default=0.0)
            over = sum(1 for v in acc if abs(v) > music.INT16_MAX)
            pcm16 = music.to_int16(acc)
            key = ("mix", tid, state)
            hit = _music_memo.get(key)
            if hit is not None and hit[0] == pcm16:
                m = hit[1]
            else:
                m = analysis.measure(pcm16)
                _music_memo[key] = (pcm16, m)
            rows.append((f"{tid}_{state}", pcm16, m, peak, over, music.mix_checks(peak)))
    return rows


def dump_music(out_dir):
    """DIR/music: stofnar og ástandsblöndur hvers lags sem WAV og metrics.txt; skilar
    (fjöldi stofna, fjöldi blandna)."""
    os.makedirs(out_dir, exist_ok=True)
    T = TEXT
    lines = [T["music_header"].format(**T["music_cols"]), T["music_note"]]
    stems = music_stem_rows()
    for name, samples, m, seam, fails in stems:
        write_wav(os.path.join(out_dir, f"{name}.wav"), samples)
        lines.append(T["music_row"].format(
            id=name, s=m["seconds"], peak=m["peak_dbfs"], rms=m["rms_dbfs"],
            dba=m["dba50"], b2=m["above_300"] * PCT, clip=m["clipped"], seam=seam * PCT,
            raw=m.get("seam_rel", 0.0) * PCT,
            res=T["ok"] if not fails else "; ".join(fails)))
    mixes = music_mix_rows()
    for name, samples, m, peak, over, fails in mixes:
        write_wav(os.path.join(out_dir, f"{name}.wav"), samples)
        lines.append(T["music_row"].format(
            id=name, s=m["seconds"], peak=analysis.db(peak / analysis.FS),
            rms=m["rms_dbfs"], dba=m["dba50"], b2=m["above_300"] * PCT, clip=over,
            seam=0.0, raw=0.0, res=T["ok"] if not fails else "; ".join(fails)))
    with open(os.path.join(out_dir, "metrics.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return len(stems), len(mixes)


def parse_args(argv):
    help_text = strings.CLI.get("audio_dump", CLI_HELP)
    parser = argparse.ArgumentParser(prog="main.py --audio-dump")
    parser.add_argument("--audio-dump", metavar="DIR", required=True, help=help_text)
    args, _rest = parser.parse_known_args(argv)
    return args


def main(argv=None):
    """`--audio-dump DIR` úr argv (sjálfgefið sys.argv[1:]); aðrir rofar hunsaðir.
    Skilar 0 (líka þótt viðmið falli), 1 við villu eða bannaða slóð."""
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        args = parse_args(argv)
    except SystemExit as exc:          # argparse: --help (0) eða villa (2)
        return exc.code if isinstance(exc.code, int) else 1
    out_dir = args.audio_dump
    if forbidden(out_dir):
        print(TEXT["forbidden"].format(path=out_dir), file=sys.stderr)
        return 1
    try:
        t0 = time.perf_counter()
        result = dump(out_dir)
        print(TEXT["done"].format(n=result["sounds"], m=result["mixes"], path=out_dir,
                                  s=time.perf_counter() - t0))
        print(TEXT["music_done"].format(n=result["music_stems"], m=result["music_mixes"],
                                        path=os.path.join(out_dir, MUSIC_DIR)))
        return 0
    except Exception:
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
