"""Mælingar á hljóðum leiksins án eyrna (v3 · V07).

Hreint Python (staðalsafnið: cmath og math), hvorki pygame né numpy. FFT,
Hann-gluggi, A-vegun og líkindi eru flutt úr úttektarskriftunni
`tools/v3/analyze_sounds.py` (línur 39–98, 215–220, 338–341 og 369–386).

- `measure(samples, loop=False)`: lengd, toppur, RMS, A-vegið RMS í háværasta 50 ms
  glugga (`dba50`), klemmd sýni, orka í fimm tíðnibilum, ráðandi tíðni, síðasta sýni
  miðað við topp og (lykkjur) samskeyti.
- `similarity(a, b)`: róf × umslag × lengdarhlutfall (1 = eins).
- `CLASSES` og `SOUND_CLASS`: styrkflokkar brellna (mark í dBA50, ± CLASS_TOL_DB).
- `WORST_MIXES` og `mixdown(name, master, sfx, music)`: verstu augnablik blöndunar.
- `checks(id)`: listi yfir það sem fellur (tómur listi = í lagi).

Sýni eru á 16 bita kvarða (± 32768), eins og `sounds.build()` skilar þeim.
"""

import cmath
import math

from ..config import AUDIO
from . import sounds

SR = AUDIO["sample_rate"]
CLIP = AUDIO["clip"]
FS = 32768.0                          # fullur kvarði 16 bita sýna
INT16_MAX = 32767
BANDS = ((0, 100), (100, 300), (300, 1000), (1000, 3000), (3000, SR / 2))
ABOVE_300_FROM = 2                    # BANDS[2:] er orkan yfir 300 Hz
OCT = tuple(43.0 * 2 ** k for k in range(9))      # 43 … 11008 Hz: 8 áttundabönd
ENV_SEGMENTS = 8
WIN_S = 0.05                          # dBA50: háværasti 50 ms gluggi
WIN_HOP_DIV = 4
F_DOM_MIN_HZ = 20
DB_FLOOR = -120.0
A_WEIGHT_NORM = 1.2589                # +2,0 dB: A-vegun 0 dB við 1 kHz

# Viðmið (B3 og B9 í úttektinni; V16 stillir hljóðin að þeim)
CLASS_TOL_DB = 2.0
ABOVE_300_MIN = 0.30
LAST_REL_MAX = 0.02
SIMILARITY_MAX = 0.85
SEAM_REL_MAX = 0.05

# Styrkflokkar: mark í dBA50 (A-vegið RMS háværasta 50 ms glugga), ± CLASS_TOL_DB.
CLASSES = {
    "ui": -24.0,
    "tid": -22.0,          # tíð hreyfing
    "hogg": -17.0,
    "vidvorun": -16.0,
    "meidsl": -13.0,
    "storir": -12.0,       # stórir atburðir
    "umbun": -18.0,
    "heimur": -19.0,
    "stef": -16.0,
    "smatt": -28.0,        # viðbót ritara (V22: fótatak, clink)
    "umhverfi": -32.0,     # viðbót ritara (V45)
}
SOUND_CLASS = {
    "ui_move": "ui", "ui_select": "ui", "ui_back": "ui",
    "swing": "tid", "dash": "tid", "throw": "tid",
    "hit": "hogg", "crit": "hogg", "enemy_die": "hogg",
    "telegraph": "vidvorun", "low_oil": "vidvorun", "shadow": "vidvorun", "steal": "vidvorun",
    "player_hurt": "meidsl",
    "explosion": "storir", "petrify": "storir", "boss_phase": "storir", "boss_die": "storir",
    "boss_intro": "storir",
    "oil": "umbun", "silver": "umbun", "rune": "umbun", "room_clear": "umbun",
    "ignite": "umbun", "flare": "umbun",
    "snuff": "heimur", "door_lock": "heimur",
    "victory": "stef", "game_over": "stef",
}
# Bassalög: undanþegin 300 Hz reglunni (líka uppskrift með "bass": True).
BASS_LAYERS = frozenset({"drone_hraun", "drone_is", "drone_hellir"})

# Verstu augnablik blöndunar: (id, upphaf í s). SDL leggur rásir saman og klemmir
# við ± 32767; lykkjur eru lagðar frá upphafi sínu.
WORST_MIXES = {
    "bardagi": (("drone_hraun", 0.0), ("swing", 0.0), ("hit", 0.0), ("enemy_die", 0.0),
                ("dash", 0.0)),
    "meidsl": (("drone_hraun", 0.0), ("player_hurt", 0.0), ("hit", 0.0), ("swing", 0.0),
               ("telegraph", 0.0)),
    "elite_deyr": (("drone_hellir", 0.0), ("explosion", 0.0), ("hit", 0.0), ("crit", 0.0),
                   ("swing", 0.0)),
    "boss_fasi": (("drone_hraun", 0.0), ("boss_layer", 0.0), ("boss_phase", 0.0),
                  ("hit", 0.0), ("swing", 0.0), ("player_hurt", 0.0)),
    "boss_deyr": (("drone_hraun", 0.0), ("boss_layer", 0.0), ("boss_die", 0.0), ("hit", 0.0),
                  ("crit", 0.0), ("explosion", 0.0)),
    "blossi_hop": (("drone_is", 0.0), ("flare", 0.0), ("enemy_die", 0.0),
                   ("enemy_die", 0.04), ("hit", 0.0), ("explosion", 0.0)),
}
MIX_SECONDS = 1.0

# Stutt heiti í lista checks() (tól, ekki texti leiksins)
CHECK_TEXT = {
    "clipped": "klipping {n} sýni",
    "class": "flokkur {cls} ({target:.0f}): {diff:+.1f} dB",
    "no_class": "enginn flokkur",
    "above_300": "yfir 300 Hz {pct:.0f}%",
    "last": "síðasta sýni {pct:.1f}% af toppi",
    "similar": "líkt {other} {sim:.2f}",
    "seam": "samskeyti {pct:.1f}%",
}

_tw = {}
_aw = {}
_cache = {}


# ── FFT, gluggi og A-vegun (úr analyze_sounds.py) ─────────────
def _twiddle(n):
    w = _tw.get(n)
    if w is None:
        w = [cmath.exp(-2j * math.pi * k / n) for k in range(n // 2)]
        _tw[n] = w
    return w


def fft(x):
    """Radix-2 FFT (lengd veldi af 2), endurkvæmt."""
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
    cos = math.cos
    x = [complex(samples[i] / FS * (0.5 - 0.5 * cos(k * i))) for i in range(n)]
    x += [0j] * (size - n)
    spec = fft(x)
    half = size // 2
    return [c.real * c.real + c.imag * c.imag for c in spec[:half]], SR / size


def a_weight(f):
    """A-vegun (línuleg), 1,0 við 1 kHz."""
    if f <= 0:
        return 0.0
    f2 = f * f
    ra = (12194.0 ** 2 * f2 * f2) / ((f2 + 20.6 ** 2)
                                     * math.sqrt((f2 + 107.7 ** 2) * (f2 + 737.9 ** 2))
                                     * (f2 + 12194.0 ** 2))
    return ra * A_WEIGHT_NORM


def _a_weights_sq(bins, hz):
    key = (bins, hz)
    w = _aw.get(key)
    if w is None:
        w = [a_weight(i * hz) ** 2 for i in range(bins)]
        _aw[key] = w
    return w


def db(x):
    return 20.0 * math.log10(x) if x > 0 else DB_FLOOR


def rms(seq):
    return math.sqrt(sum(v * v for v in seq) / len(seq)) if len(seq) else 0.0


def _cos(a, b):
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (na * nb)


# ── Mæling ────────────────────────────────────────
def _loudest_window_rms(s, win):
    """RMS háværasta glugga af lengd win (skref win / WIN_HOP_DIV); heild ef styttra."""
    n = len(s)
    if n < win or win <= 0:
        return rms(s)
    prefix = [0.0] * (n + 1)
    acc = 0.0
    for i, v in enumerate(s):
        acc += v * v
        prefix[i + 1] = acc
    hop = max(1, win // WIN_HOP_DIV)
    best = 0.0
    for i in range(0, n - win + 1, hop):
        e = prefix[i + win] - prefix[i]
        if e > best:
            best = e
    return math.sqrt(max(0.0, best) / win)


def measure(samples, loop=False):
    """Mæling á sýnum (16 bita kvarði). Lyklar: seconds, n, peak, peak_dbfs, rms_dbfs,
    rms50_dbfs, a_corr_db, dba50, clipped, bands (5 hlutföll: < 100, 100–300,
    300–1000, 1000–3000, > 3000 Hz), above_300, f_dom, last_rel, octs, env8; og
    seam_rel ef loop."""
    s = list(samples)
    n = len(s)
    out = {"seconds": n / SR, "n": n}
    if n == 0:
        out.update({"peak": 0, "peak_dbfs": DB_FLOOR, "rms_dbfs": DB_FLOOR,
                    "rms50_dbfs": DB_FLOOR, "a_corr_db": 0.0, "dba50": DB_FLOOR,
                    "clipped": 0, "bands": (0.0,) * len(BANDS), "above_300": 0.0,
                    "f_dom": 0.0, "last_rel": 0.0, "octs": (0.0,) * (len(OCT) - 1),
                    "env8": (0.0,) * ENV_SEGMENTS})
        if loop:
            out["seam_rel"] = 0.0
        return out
    peak = max(abs(v) for v in s)
    r = rms(s)
    best = _loudest_window_rms(s, int(SR * WIN_S))
    p, hz = power_spectrum(s)
    bins = len(p)
    tot = sum(p) or 1e-30
    bands = []
    for lo, hi in BANDS:
        a, b = int(lo / hz), min(bins, int(hi / hz))
        bands.append(sum(p[a:b]) / tot)
    lo_bin = max(1, int(F_DOM_MIN_HZ / hz))
    if lo_bin < bins:
        kmax = max(range(lo_bin, bins), key=p.__getitem__)
    else:
        kmax = 0
    shift = 0.0
    if 0 < kmax < bins - 1 and p[kmax] > 0:
        a, b, c = (math.log(max(p[kmax + d], 1e-30)) for d in (-1, 0, 1))
        den = a - 2 * b + c
        if den != 0:
            shift = 0.5 * (a - c) / den
    weights = _a_weights_sq(bins, hz)
    aw = sum(v * w for v, w in zip(p, weights)) / tot
    a_corr = 10.0 * math.log10(max(aw, 1e-12))
    octs = []
    for lo, hi in zip(OCT, OCT[1:]):
        a, b = int(lo / hz), min(bins, int(hi / hz))
        octs.append(sum(p[a:b]) / tot)
    seg = max(1, n // ENV_SEGMENTS)
    env8 = [rms(s[i * seg:(i + 1) * seg]) for i in range(ENV_SEGMENTS)]
    rms50 = db(best / FS)
    out.update({
        "peak": peak, "peak_dbfs": db(peak / FS), "rms_dbfs": db(r / FS),
        "rms50_dbfs": rms50, "a_corr_db": a_corr, "dba50": rms50 + a_corr,
        "clipped": sum(1 for v in s if abs(v) >= CLIP),
        "bands": tuple(bands), "above_300": sum(bands[ABOVE_300_FROM:]),
        "f_dom": (kmax + shift) * hz,
        "last_rel": abs(s[-1]) / peak if peak else 0.0,
        "octs": tuple(octs), "env8": tuple(env8),
    })
    if loop:
        out["seam_rel"] = abs(s[0] - s[-1]) / peak if peak else 0.0
    return out


def similarity(a, b):
    """Líkindi tveggja hljóða: róf (rót áttundabanda) × umslag (8 bútar) ×
    lengdarhlutfall; 1 = eins. a og b eru mælingar (measure) eða sýni."""
    ma = a if isinstance(a, dict) else measure(a)
    mb = b if isinstance(b, dict) else measure(b)
    sqrt = math.sqrt
    cs = _cos([sqrt(v) for v in ma["octs"]], [sqrt(v) for v in mb["octs"]])
    ce = _cos(ma["env8"], mb["env8"])
    la, lb = ma["seconds"], mb["seconds"]
    dr = min(la, lb) / max(la, lb) if max(la, lb) > 0 else 0.0
    return max(0.0, min(1.0, cs * ce * dr))


# ── Hljóð leiksins ────────────────────────────────
def is_loop(sound_id):
    return sound_id in sounds.LOOP_IDS


def is_bass(sound_id):
    recipe = sounds.RECIPES.get(sound_id) or {}
    return sound_id in BASS_LAYERS or recipe.get("bass") is True


def class_of(sound_id):
    """Styrkflokkur brellu: lykillinn "class" í uppskrift, svo SOUND_CLASS; lykkjur
    hafa engan flokk (None)."""
    recipe = sounds.RECIPES.get(sound_id) or {}
    if "class" in recipe:
        return recipe["class"]
    if is_loop(sound_id):
        return None
    return SOUND_CLASS.get(sound_id)


def measure_id(sound_id):
    """measure() á sýnum hljóðsins (sounds.build); geymt meðan sýnin eru þau sömu."""
    samples = sounds.build(sound_id)
    hit = _cache.get(sound_id)
    if hit is not None and hit[0] is samples:
        return hit[1]
    m = measure(samples, loop=is_loop(sound_id))
    _cache[sound_id] = (samples, m)
    return m


def measure_all(ids=None):
    return {sid: measure_id(sid) for sid in (sounds.ALL_IDS if ids is None else ids)}


def checks(sound_id, metrics=None):
    """Það sem fellur fyrir hljóðið (tómur listi = í lagi).

    Brellur: engin klipping, flokkur ± CLASS_TOL_DB, ≥ 30% orku yfir 300 Hz nema
    bassalag, síðasta sýni ≤ 2% af toppi, líkindi ≤ 0,85 við öll önnur hljóð.
    Lykkjur (LOOP_IDS): aðeins engin klipping, samskeyti < 5% og 300 Hz-reglan
    (nema BASS_LAYERS)."""
    if metrics is None:
        metrics = measure_all()
    m = metrics[sound_id] if sound_id in metrics else measure_id(sound_id)
    T = CHECK_TEXT
    out = []
    if m["clipped"]:
        out.append(T["clipped"].format(n=m["clipped"]))
    loop = is_loop(sound_id)
    cls = class_of(sound_id)
    if not loop:
        if cls is None or cls not in CLASSES:
            out.append(T["no_class"])
        else:
            diff = m["dba50"] - CLASSES[cls]
            if abs(diff) > CLASS_TOL_DB:
                out.append(T["class"].format(cls=cls, target=CLASSES[cls], diff=diff))
    if not is_bass(sound_id) and m["above_300"] < ABOVE_300_MIN:
        out.append(T["above_300"].format(pct=m["above_300"] * 100))
    if loop:
        if m.get("seam_rel", 0.0) >= SEAM_REL_MAX:
            out.append(T["seam"].format(pct=m["seam_rel"] * 100))
        return out
    if m["last_rel"] > LAST_REL_MAX:
        out.append(T["last"].format(pct=m["last_rel"] * 100))
    for other, mo in metrics.items():
        if other == sound_id:
            continue
        sim = similarity(m, mo)
        if sim > SIMILARITY_MAX:
            out.append(T["similar"].format(other=other, sim=sim))
    return out


# ── Blöndun ───────────────────────────────────────
def mix_samples(name, master, sfx, music, seconds=MIX_SECONDS):
    """Summa blöndunnar `name` (óklemmd, 16 bita kvarði): brellur × sfx × master,
    lykkjur × music × master."""
    n = int(SR * seconds)
    acc = [0.0] * n
    for sid, offset in WORST_MIXES[name]:
        s = sounds.build(sid)
        if is_loop(sid):
            g = float(music) * float(master)
            ls = len(s)
            if ls:
                acc = [a + s[i % ls] * g for i, a in enumerate(acc)]
        else:
            g = float(sfx) * float(master)
            o = int(offset * SR)
            end = min(n, o + len(s))
            if end > o:
                acc[o:end] = [a + b * g for a, b in zip(acc[o:end], s)]
    return acc


def mixdown(name, master, sfx, music):
    """(toppur summunnar í dBFS, hlutfall sýna sem SDL klemmir) fyrir blönduna
    `name` (MIX_SECONDS); > 0 dBFS = klemmt."""
    acc = mix_samples(name, master, sfx, music)
    n = len(acc) or 1
    pk = max((abs(v) for v in acc), default=0.0)
    clipped = sum(1 for v in acc if abs(v) > INT16_MAX)
    return db(pk / FS), clipped / n
