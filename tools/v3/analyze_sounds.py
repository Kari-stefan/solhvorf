"""Einnota: mælir hljóðin 29 og lykkjurnar 4 (kafli 17) án hljóðkorts og án numpy.

Fyrir hvert hljóð: lengd, toppgildi, RMS, klipping (fyrir og eftir klemmu),
A-vegið RMS, ráðandi tíðni, tíðni í upphafi og lok (núllþveranir), tíðnidreifing í
fimm böndum, litrófsflatneskja (noise eða tónn), umslag (tími að toppi, virk lengd),
DC, smellahætta í lokin. Lykkjur: samskeyti og hve mikið styrkurinn breytist.
Auk þess: líkindi milli hljóða, hvaða bylgjuform og umslög uppskriftirnar nota,
byggingartími (3 umferðir), hleðslutími í pygame.mixer og minni.

Skrifar build/v3/b/sounds_metrics.json og build/v3/b/sounds_metrics.txt.
Notkun: .venv/Scripts/python build/v3/b/analyze_sounds.py
"""
import cmath
import json
import math
import os
import sys
import time

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)

from solhvorf.audio import sounds  # noqa: E402
from solhvorf.audio.synth import Synth  # noqa: E402
from solhvorf.config import AUDIO  # noqa: E402

SR = AUDIO["sample_rate"]
CLIP = AUDIO["clip"]
FS = 32768.0
BANDS = ((0, 100), (100, 300), (300, 1000), (1000, 3000), (3000, SR / 2))
OCT = [43.0 * 2 ** k for k in range(9)]          # 43 … 11008 Hz: 8 áttundabönd

_tw = {}


def _twiddle(n):
    w = _tw.get(n)
    if w is None:
        w = [cmath.exp(-2j * math.pi * k / n) for k in range(n // 2)]
        _tw[n] = w
    return w


def fft(x):
    n = len(x)
    if n == 1:
        return x
    even = fft(x[0::2])
    odd = fft(x[1::2])
    w = _twiddle(n)
    t = [w[k] * odd[k] for k in range(n // 2)]
    return [e + v for e, v in zip(even, t)] + [e - v for e, v in zip(even, t)]


def power_spectrum(samples):
    """Hann-gluggað aflróf; skilar (afl per bin, Hz per bin)."""
    n = len(samples)
    size = 1
    while size < n:
        size *= 2
    k = 2.0 * math.pi / max(1, n - 1)
    x = [samples[i] / FS * (0.5 - 0.5 * math.cos(k * i)) for i in range(n)]
    x += [0.0] * (size - n)
    spec = fft([complex(v) for v in x])
    half = size // 2
    return [(c.real * c.real + c.imag * c.imag) for c in spec[:half]], SR / size


def a_weight(f):
    if f <= 0:
        return 0.0
    f2 = f * f
    ra = (12194.0 ** 2 * f2 * f2) / ((f2 + 20.6 ** 2)
                                     * math.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2))
                                     * (f2 + 12194.0 ** 2))
    return ra * 1.2589                      # +2.0 dB: 0 dB við 1 kHz


def db(x):
    return 20.0 * math.log10(x) if x > 0 else -120.0


def rms(seq):
    return math.sqrt(sum(v * v for v in seq) / len(seq)) if seq else 0.0


def zc_freq(seg):
    if len(seg) < 4:
        return 0.0
    z = 0
    for a, b in zip(seg, seg[1:]):
        if (a < 0 <= b) or (a >= 0 > b):
            z += 1
    return z / 2.0 / (len(seg) / SR)


class Probe(Synth):
    """Sama og Synth, en man hæsta gildi blöndunnar fyrir klemmu (1.0 = ± clip)."""
    pre_peak = 0.0

    def mix(self, layers, volume=1.0, length=None):
        sr = self.sample_rate
        placed = []
        for layer in layers:
            if isinstance(layer, tuple):
                placed.append((int(round(layer[0] * sr)), layer[1]))
            else:
                placed.append((0, layer))
        if length is None:
            length = max((o + len(s) for o, s in placed), default=0)
        acc = [0.0] * length
        for o, s in placed:
            if o >= length or not s:
                continue
            end = min(length, o + len(s))
            acc[o:end] = [a + b for a, b in zip(acc[o:end], s)]
        self.pre_peak = max((abs(v) for v in acc), default=0.0)     # án vol
        return Synth.mix(self, layers, volume, length)


def analyze(sid):
    recipe = sounds.RECIPES[sid]
    probe = Probe()
    s = probe.render(recipe)
    n = len(s)
    peak = max(abs(v) for v in s)
    r = rms(s)
    win = int(SR * 0.05)
    hop = max(1, win // 4)
    best = 0.0
    for i in range(0, max(1, n - win + 1), hop):
        best = max(best, rms(s[i:i + win]))
    if n < win:
        best = r
    # umslag í 5 ms gluggum
    w5 = max(1, int(SR * 0.005))
    env = [rms(s[i:i + w5]) for i in range(0, n, w5)]
    emax = max(env)
    t_peak = env.index(emax) * 5
    thr = emax * 0.1
    active = max(i for i, e in enumerate(env) if e >= thr)
    first_active = min(i for i, e in enumerate(env) if e >= thr)
    eff_ms = (active - first_active + 1) * 5
    # róf
    p, hz = power_spectrum(s)
    tot = sum(p) or 1e-30
    bands = []
    for lo, hi in BANDS:
        a, b = int(lo / hz), min(len(p), int(hi / hz))
        bands.append(sum(p[a:b]) / tot)
    lo_bin = max(1, int(20 / hz))
    kmax = max(range(lo_bin, len(p)), key=p.__getitem__)
    if 0 < kmax < len(p) - 1 and p[kmax] > 0:
        a, b, c = (math.log(max(p[kmax + d], 1e-30)) for d in (-1, 0, 1))
        shift = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    else:
        shift = 0.0
    f_dom = (kmax + shift) * hz
    centroid = sum(i * hz * v for i, v in enumerate(p)) / tot
    aw = sum(v * a_weight(i * hz) ** 2 for i, v in enumerate(p)) / tot
    # flatneskja 100–8000 Hz í 1/6 áttundar böndum (noise ≈ 1, hreinn tónn ≈ 0)
    f = 100.0
    vals = []
    while f < 8000:
        a, b = int(f / hz), max(int(f / hz) + 1, int(f * 2 ** (1 / 6) / hz))
        vals.append(sum(p[a:b]) / (b - a) + 1e-30)
        f *= 2 ** (1 / 6)
    flat = math.exp(sum(math.log(v) for v in vals) / len(vals)) / (sum(vals) / len(vals))
    octs = []
    for lo, hi in zip(OCT, OCT[1:]):
        a, b = int(lo / hz), min(len(p), int(hi / hz))
        octs.append(sum(p[a:b]) / tot)
    third = max(4, n // 3)
    kinds = sorted({ly["kind"] for ly in recipe["layers"]})
    amp_sum = sum(ly.get("amp", 1.0) for ly in recipe["layers"])
    env8 = []
    seg = max(1, n // 8)
    for i in range(8):
        env8.append(rms(s[i * seg:(i + 1) * seg]))
    out = {
        "id": sid, "seconds": recipe["seconds"], "n": n, "vol": recipe["vol"],
        "kinds": kinds, "layers": len(recipe["layers"]), "amp_sum": round(amp_sum, 3),
        "peak": peak, "peak_dbfs": round(db(peak / FS), 1),
        "pre_clamp_peak": round(probe.pre_peak, 3),
        "clipped_samples": sum(1 for v in s if abs(v) >= CLIP),
        "rms_dbfs": round(db(r / FS), 1), "rms50_dbfs": round(db(best / FS), 1),
        "crest_db": round(db(peak / r), 1) if r else 0.0,
        "a_corr_db": round(10 * math.log10(max(aw, 1e-12)), 1),
        "rms50_dba": round(db(best / FS) + 10 * math.log10(max(aw, 1e-12)), 1),
        "f_dom": round(f_dom, 1), "centroid": round(centroid),
        "f_start_zc": round(zc_freq(s[:third])), "f_end_zc": round(zc_freq(s[-third:])),
        "flatness": round(flat, 3),
        "bands": [round(b, 3) for b in bands], "octs": octs, "env8": env8,
        "t_peak_ms": t_peak, "eff_ms": eff_ms,
        "dc": round(sum(s) / n / FS, 5),
        "first": s[0], "last": s[-1],
        "last_rel": round(abs(s[-1]) / peak, 3),
    }
    if sid in sounds.LOOP_IDS:
        steps = max(abs(a - b) for a, b in zip(s, s[1:]))
        half = SR // 2
        seg_rms = [rms(s[i:i + half]) for i in range(0, n, half)]
        out.update({
            "seam_rel": round(abs(s[0] - s[-1]) / peak, 4),
            "seam_step": abs(s[0] - s[-1]), "max_step": steps,
            "mod_db": round(db(max(seg_rms) / max(1e-9, min(seg_rms))), 1),
            "seg_rms_db": [round(db(v / FS), 1) for v in seg_rms],
        })
    return out, s


def cos(a, b):
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


def main():
    lines = []

    def out(text=""):
        lines.append(text)
        print(text)

    # ── Byggingartími ──
    totals = []
    per = None
    for _ in range(3):
        t = sounds.timings()
        totals.append(sum(v for _, v in t))
        if per is None or totals[-1] == min(totals):
            per = t
    out(f"Byggingartími allra 33 (3 umferðir, s): {[round(v, 3) for v in totals]}")
    slow = sorted(per, key=lambda kv: -kv[1])[:8]
    out("Hægustu: " + ", ".join(f"{k} {v * 1000:.0f} ms" for k, v in slow))
    sfx_t = sum(v for k, v in per if k in sounds.SOUND_IDS)
    loop_t = sum(v for k, v in per if k in sounds.LOOP_IDS)
    out(f"  brellur 29: {sfx_t * 1000:.0f} ms, lykkjur 4: {loop_t * 1000:.0f} ms")
    sfx_n = sum(sounds.sample_count(k) for k in sounds.SOUND_IDS)
    loop_n = sum(sounds.sample_count(k) for k in sounds.LOOP_IDS)
    out(f"  sýni: brellur {sfx_n} ({sfx_n / SR:.2f} s), lykkjur {loop_n} ({loop_n / SR:.0f} s)")
    out(f"  hraði gervils: {(sfx_n + loop_n) / min(totals) / 1e6:.2f} M sýni/s "
        f"= {(sfx_n + loop_n) / SR / min(totals):.0f}x rauntími")
    total_bytes = (sfx_n + loop_n) * 2
    out(f"Minni (16 bita mono): {total_bytes / 1e6:.2f} MB "
        f"(brellur {sfx_n * 2 / 1e6:.2f}, lykkjur {loop_n * 2 / 1e6:.2f})")

    import pygame
    pygame.mixer.pre_init(SR, AUDIO["bits"], AUDIO["channels"], AUDIO["buffer"])
    pygame.init()
    built = sounds.build_all()
    t0 = time.perf_counter()
    objs = [pygame.mixer.Sound(buffer=built[k]) for k in sounds.ALL_IDS]
    out(f"pygame.mixer.Sound(buffer=) fyrir öll 33: {(time.perf_counter() - t0) * 1000:.1f} ms; "
        f"mixer {pygame.mixer.get_init()}")
    del objs
    pygame.quit()

    # ── Mælingar ──
    rows = []
    wave = {}
    t0 = time.perf_counter()
    for sid in sounds.ALL_IDS:
        m, s = analyze(sid)
        rows.append(m)
        wave[sid] = s
    out(f"(greining tók {time.perf_counter() - t0:.1f} s)")
    out()
    hdr = (f"{'id':13s} {'s':>5s} {'vol':>4s} {'topp':>6s} {'dBFS':>6s} {'fyrir':>5s} {'klip':>4s} "
           f"{'RMS':>6s} {'RMS50':>6s} {'dBA50':>6s} {'crest':>5s} {'f_dom':>7s} {'f0>f1(zc)':>11s} "
           f"{'centr':>6s} {'flat':>5s}  <100 -300 -1k  -3k  >3k  t_pk  virk  lok  bylgjur")
    out(hdr)
    for m in rows:
        b = m["bands"]
        out(f"{m['id']:13s} {m['seconds']:5.2f} {m['vol']:4.2f} {m['peak']:6d} {m['peak_dbfs']:6.1f} "
            f"{m['pre_clamp_peak']:5.2f} {m['clipped_samples']:4d} {m['rms_dbfs']:6.1f} "
            f"{m['rms50_dbfs']:6.1f} {m['rms50_dba']:6.1f} {m['crest_db']:5.1f} {m['f_dom']:7.1f} "
            f"{m['f_start_zc']:5d}>{m['f_end_zc']:<5d} {m['centroid']:6d} {m['flatness']:5.2f}  "
            f"{b[0] * 100:4.0f} {b[1] * 100:4.0f} {b[2] * 100:4.0f} {b[3] * 100:4.0f} {b[4] * 100:4.0f} "
            f"{m['t_peak_ms']:5d} {m['eff_ms']:5d} {m['last_rel']:4.2f}  {'+'.join(m['kinds'])}")
    out()
    out("Lykkjur: samskeyti og styrkbreyting")
    for m in rows:
        if "seam_rel" in m:
            out(f"  {m['id']:13s} samskeyti |s0-sN|/topp = {m['seam_rel']:.4f} (skref {m['seam_step']}, "
                f"stærsta skref innan lykkju {m['max_step']}), styrksveifla 0.5 s glugga {m['mod_db']} dB, "
                f"RMS per 0.5 s: {m['seg_rms_db']}")

    # ── Styrkjafnvægi ──
    out()
    sfx = [m for m in rows if m["id"] in sounds.SOUND_IDS]
    by = sorted(sfx, key=lambda m: m["rms50_dba"])
    out("Styrkjafnvægi brellna (A-vegið RMS í háværasta 50 ms glugga, dB): lægst -> hæst")
    out("  " + ", ".join(f"{m['id']} {m['rms50_dba']:.0f}" for m in by))
    out(f"  bil: {by[-1]['rms50_dba'] - by[0]['rms50_dba']:.1f} dB; óvegið RMS50 bil: "
        f"{max(m['rms50_dbfs'] for m in sfx) - min(m['rms50_dbfs'] for m in sfx):.1f} dB")
    low = [m for m in rows if m["bands"][0] > 0.5]
    out("Hljóð með > 50% orku undir 100 Hz (heyrast varla í fartölvuhátölurum): "
        + ", ".join(f"{m['id']} {m['bands'][0] * 100:.0f}%" for m in low))
    low2 = [m for m in rows if m["bands"][0] + m["bands"][1] > 0.8]
    out("Hljóð með > 80% orku undir 300 Hz: "
        + ", ".join(f"{m['id']} {(m['bands'][0] + m['bands'][1]) * 100:.0f}%" for m in low2))

    # ── Bylgjuform og umslög ──
    out()
    kinds = {}
    for sid in sounds.SOUND_IDS:
        for ly in sounds.RECIPES[sid]["layers"]:
            kinds[ly["kind"]] = kinds.get(ly["kind"], 0) + 1
    out(f"Lög í brellunum 29 eftir bylgjuformi: {kinds}")
    default_env = [sid for sid in sounds.SOUND_IDS
                   if all(ly.get("attack_ms", 5) == 5 and ly.get("decay", True)
                          and ly.get("decay_power", 1.0) == 1.0 and not ly.get("release_ms")
                          for ly in sounds.RECIPES[sid]["layers"])]
    out(f"Brellur þar sem ÖLL lög nota sjálfgefna umslagið (5 ms attack, línulegt decay í 0): "
        f"{len(default_env)} af {len(sounds.SOUND_IDS)}; hinar: "
        f"{[s for s in sounds.SOUND_IDS if s not in default_env]}")
    only = {}
    for m in sfx:
        only.setdefault("+".join(m["kinds"]), []).append(m["id"])
    for k, v in sorted(only.items(), key=lambda kv: -len(kv[1])):
        out(f"  {k:22s} {len(v):2d}: {', '.join(v)}")
    durs = sorted(m["seconds"] for m in sfx)
    out(f"Lengdir brellna: miðgildi {durs[len(durs) // 2]} s, <= 0.15 s: "
        f"{sum(1 for d in durs if d <= 0.15)}, 0.15-0.5 s: {sum(1 for d in durs if 0.15 < d <= 0.5)}, "
        f"> 0.5 s: {sum(1 for d in durs if d > 0.5)}")

    # ── Líkindi ──
    out()
    pairs = []
    for i, a in enumerate(sfx):
        for b in sfx[i + 1:]:
            cs = cos([math.sqrt(v) for v in a["octs"]], [math.sqrt(v) for v in b["octs"]])
            ce = cos(a["env8"], b["env8"])
            dr = min(a["seconds"], b["seconds"]) / max(a["seconds"], b["seconds"])
            pairs.append((cs * ce * dr, cs, ce, dr, a["id"], b["id"]))
    pairs.sort(reverse=True)
    out("Líkustu pör brellna (róf x umslag x lengdarhlutfall; 1 = eins):")
    for score, cs, ce, dr, a, b in pairs[:14]:
        out(f"  {a:12s} ~ {b:12s} {score:.2f} (róf {cs:.2f}, umslag {ce:.2f}, lengd {dr:.2f})")
    env_sim = [p[2] for p in pairs]
    out(f"Meðallíkindi umslags milli allra para: {sum(env_sim) / len(env_sim):.2f} "
        f"(pör með umslag > 0.95: {sum(1 for v in env_sim if v > 0.95)} af {len(env_sim)})")

    # ── Blöndun: verstu augnablik (SDL leggur rásir saman og klemmir við ±32767) ──
    out()

    def mixdown(parts, seconds, gains):
        n = int(SR * seconds)
        acc = [0.0] * n
        for (sid, offset), g in zip(parts, gains):
            s = wave[sid]
            o = int(offset * SR)
            if sid in sounds.LOOP_IDS:
                seg = [s[(i) % len(s)] * g for i in range(n)]
                acc = [a + b for a, b in zip(acc, seg)]
            else:
                end = min(n, o + len(s))
                acc[o:end] = [a + b * g for a, b in zip(acc[o:end], s)]
        pk = max(abs(v) for v in acc)
        clipped = sum(1 for v in acc if abs(v) > 32767)
        return pk, clipped, n

    scenes = {
        "bardagi (drón + swing + hit + enemy_die + dash)":
            [("drone_hraun", 0), ("swing", 0), ("hit", 0.0), ("enemy_die", 0.0), ("dash", 0.0)],
        "meiðsl í bardaga (drón + player_hurt + hit + swing + telegraph)":
            [("drone_hraun", 0), ("player_hurt", 0), ("hit", 0), ("swing", 0), ("telegraph", 0)],
        "Elite deyr (drón + explosion + hit + crit + swing)":
            [("drone_hellir", 0), ("explosion", 0), ("hit", 0), ("crit", 0), ("swing", 0)],
        "Boss phase (drón + boss_layer + boss_phase + hit + swing + player_hurt)":
            [("drone_hraun", 0), ("boss_layer", 0), ("boss_phase", 0), ("hit", 0), ("swing", 0),
             ("player_hurt", 0)],
        "Boss deyr (drón + boss_layer + boss_die + hit + crit + explosion)":
            [("drone_hraun", 0), ("boss_layer", 0), ("boss_die", 0), ("hit", 0), ("crit", 0),
             ("explosion", 0)],
        "Blossi í hóp (drón + flare + 2 enemy_die + hit + explosion)":
            [("drone_is", 0), ("flare", 0), ("enemy_die", 0), ("enemy_die", 0.04), ("hit", 0),
             ("explosion", 0.0)],
    }
    for label, (master, sfxv, musv) in (("sjálfgildi (heild 0.8, brellur 1.0, tónlist 0.6)",
                                         (0.8, 1.0, 0.6)),
                                        ("allt á 1.0", (1.0, 1.0, 1.0))):
        out(f"Blöndun, {label}: toppur summu (dBFS; > 0 = klemmt í SDL) og hlutfall klemmdra sýna")
        for name, parts in scenes.items():
            gains = [(musv if sid in sounds.LOOP_IDS else sfxv) * master for sid, _ in parts]
            pk, clipped, n = mixdown(parts, 0.5, gains)
            out(f"  {name:70s} {db(pk / FS):+5.1f} dBFS, klemmt {clipped / n * 100:5.2f}%")

    OUT_DIR = os.path.join(ROOT, "build", "v3", "b")
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "sounds_metrics.json"), "w", encoding="utf-8") as f:
        json.dump({"rows": rows, "build_totals_s": totals,
                   "per_sound_s": per}, f, indent=1)
    with open(os.path.join(OUT_DIR, "sounds_metrics.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
