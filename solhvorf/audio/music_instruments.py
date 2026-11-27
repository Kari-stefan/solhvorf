"""Hljóðfæri tónlistarinnar (v3 · V15): hreint Python, hvorki pygame né numpy.

Flutt úr frumgerðinni `tools/v3/music_proto.py:43–176`. Tónhljóðfærin nota eina
bylgjutöflu með yfirtónum (nokkrar sveiflur, heil tala sýna) sem er flísalögð í lengd
nótunnar og margfölduð með umslagi. Notar EKKI `synth.py`.

Hvert hljóðfæri er til í tveimur myndum:
- `langspil(midi, s)`, `kvaedarodd(midi, s)`, `klukka(midi, s)`, `tromma(sterk)`,
  `bordun(s, midis)` og `bergmal(sýni, seinkun_s, endurgjöf, styrkur)` skila sýnunum
  (array('d'), kvarði ± 1) strax;
- `*_steps(…)` eru generatorar sem skila sér (`yield`) eftir hverja CHUNK = 4096 sýna
  sneið og skila sýnunum sem `return`-gildi (`yield from`); `music.MusicBuilder`
  smíðar lögin úr þeim í litlum skrefum, mest nokkur hundruð µs hvert.

Nótur fara í skyndiminni per (hljóðfæri, midi, lengd) (`render_steps`); `clear_cache()`
tæmir það (MusicBuilder gerir það í lok hvers lags svo minnið haldist lítið). Trommur
nota eigin `random.Random(DRUM_SEED)`, aldrei slembiröð leiksins.
"""

import math
import random
from array import array

from ..config import AUDIO

SR = AUDIO["sample_rate"]
TWO_PI = 2.0 * math.pi
CHUNK = 4096                          # sýni í hverju skrefi generatoranna
A4_MIDI, A4_HZ = 69, 440.0
SEMITONES = 12
NYQUIST_FRACTION = 0.45               # yfirtónar ofar en 0,45 × SR sleppt (aliasing)
TABLE_PERIODS = 4                     # sveiflur í hverri bylgjutöflu
TABLE_MIN = 8

# ── langspil: björt strengjahljóð, tveir strengir ──
LANGSPIL_H = tuple((k, 1.0 / k ** 1.15) for k in range(1, 13))
LANGSPIL_DETUNE = 1.004               # annar strengur ~7 centum ofar
LANGSPIL_ATTACK_S = 0.004
LANGSPIL_TAU_S = 0.45                 # veldisfall τ = 0,45 + 0,25 × lengd
LANGSPIL_TAU_PER_S = 0.25
LANGSPIL_TAIL_S = 0.25                # hali eftir lengd nótunnar
LANGSPIL_RELEASE_S = 0.06
# ── kvæðarödd: „o“-formant, bogastrok með tremolo ──
VOICE_H = ((1, 1.0), (2, 0.55), (3, 0.75), (4, 0.5), (5, 0.22), (6, 0.12), (7, 0.06))
VOICE_ATTACK_S = 0.07
VOICE_RELEASE_S = 0.12
VOICE_TAIL_S = 0.12
VOICE_TREM_HZ = 5.0
VOICE_TREM_DEPTH = 0.12
# ── klukka (fyrir `is` í V30): ósamhljóma hlutatónar ──
BELL_PARTIALS = ((1.0, 1.0), (2.76, 0.5), (5.4, 0.25))
BELL_TAU_S = 0.9
BELL_ATTACK_S = 0.002
BELL_TAIL_S = 1.0                     # klukkan ómar eftir lengd nótunnar
BELL_RELEASE_S = 0.06
# ── tromma: sínussveipur + low-pass noise + 15 ms high-pass smellur ──
DRUM_S = 0.22
DRUM_SWEEP_HZ = {True: (95.0, 50.0), False: (140.0, 90.0)}
DRUM_NOISE_LP_HZ = {True: 900.0, False: 1800.0}
DRUM_AMP = {True: 1.0, False: 0.55}
DRUM_TONE, DRUM_NOISE = 0.6, 0.4
DRUM_SEED = 7
DRUM_ATTACK_S = 0.001                 # fyrsta sýni 0: lykkjan byrjar á slagi án smells
SMACK_S = 0.015                       # high-pass smellur: heyrist í fartölvuhátölurum
SMACK_HP_HZ = 1200.0
SMACK_GAIN = 2.2                      # stillt svo stofninn hafi ≥ 30% orku yfir 300 Hz
#                                       (mælt: 36,7%; 1,1 gaf 17%)
# ── bordún: grunntónn og fimmund, tvö bogastrok á takt ──
BORDUN_H = ((1, 1.0), (2, 0.6), (3, 0.5), (4, 0.3), (5, 0.2), (6, 0.12))
BORDUN_SWELLS = 2                     # bogastrok á lengd bordúnsins (einn taktur)
BORDUN_SWELL_MID, BORDUN_SWELL_DEPTH = 0.72, 0.28     # styrkur 0,44–1,0
# ── bergmál ──
ECHO_TAPS = 3                         # þrjú bergmál: styrkur, × endurgjöf, × endurgjöf²

LANGSPIL, KVAEDARODD, KLUKKA, TROMMA, BORDUN = (
    "langspil", "kvaedarodd", "klukka", "tromma", "bordun")

_cache = {}


def midi_hz(m):
    return A4_HZ * 2.0 ** ((m - A4_MIDI) / SEMITONES)


def clear_cache():
    _cache.clear()


def cache_size():
    return len(_cache)


def run_steps(gen):
    """Keyrir generator til enda og skilar return-gildi hans."""
    while True:
        try:
            next(gen)
        except StopIteration as stop:
            return stop.value


def zeros(n):
    return array("d", bytes(8 * n))


# ── Bylgjutöflur ────────────────────────────────
def table(f, harmonics, periods=TABLE_PERIODS):
    """Bylgjutafla: `periods` sveiflur tónsins f, lengd heil tala sýna, toppur 1."""
    n = max(TABLE_MIN, int(round(SR * periods / f)))
    w = TWO_PI * periods / n
    sin = math.sin
    out = [0.0] * n
    limit = SR * NYQUIST_FRACTION
    for k, amp in harmonics:
        if k * f >= limit:
            break
        wk = w * k
        out = [o + amp * sin(wk * i) for i, o in enumerate(out)]
    top = max(abs(v) for v in out) or 1.0
    return [v / top for v in out]


def tile(tab, n):
    reps = n // len(tab) + 1
    return (tab * reps)[:n]


def _ramp_edges(out, n, attack, release):
    """Línuleg innkoma á fyrstu `attack` sýnum og útslökkvun á síðustu `release`."""
    a = min(n, max(1, attack))
    for i in range(a):
        out[i] *= i / a
    r = min(n, max(1, release))
    s = n - r
    for j in range(r):
        out[s + j] *= (r - 1 - j) / r


# ── Tónhljóðfæri (generatorar) ──────────────────
def langspil_steps(midi, seconds):
    """Langspil: yfirtónar 1–12 (1/k^1,15), tveir strengir með ~7 centa mun, innkoma
    4 ms, veldisfall τ = 0,45 + 0,25 × s, 250 ms hali (útslökkvun 60 ms)."""
    f = midi_hz(midi)
    n = int(SR * (seconds + LANGSPIL_TAIL_S))
    a = tile(table(f, LANGSPIL_H), n)
    b = tile(table(f * LANGSPIL_DETUNE, LANGSPIL_H), n)
    yield
    k = 1.0 / ((LANGSPIL_TAU_S + LANGSPIL_TAU_PER_S * seconds) * SR)
    exp = math.exp
    out = zeros(n)
    for lo in range(0, n, CHUNK):
        hi = min(n, lo + CHUNK)
        out[lo:hi] = array("d", [(x + y) * 0.5 * exp(-k * i)
                                 for i, x, y in zip(range(lo, hi), a[lo:hi], b[lo:hi])])
        yield
    _ramp_edges(out, n, int(SR * LANGSPIL_ATTACK_S), int(SR * LANGSPIL_RELEASE_S))
    return out


def kvaedarodd_steps(midi, seconds):
    """Kvæðarödd: yfirtónar (1; 0,55; 0,75; 0,5; 0,22; 0,12; 0,06), innkoma 70 ms,
    tremolo 5 Hz með dýpt 0,12, útslökkvun 120 ms."""
    f = midi_hz(midi)
    n = int(SR * (seconds + VOICE_TAIL_S))
    a = tile(table(f, VOICE_H), n)
    yield
    w = TWO_PI * VOICE_TREM_HZ / SR
    h = VOICE_TREM_DEPTH * 0.5
    base = 1.0 - h
    cos = math.cos
    out = zeros(n)
    for lo in range(0, n, CHUNK):
        hi = min(n, lo + CHUNK)
        out[lo:hi] = array("d", [x * (base + h * cos(w * i))
                                 for i, x in zip(range(lo, hi), a[lo:hi])])
        yield
    _ramp_edges(out, n, int(SR * VOICE_ATTACK_S), int(SR * VOICE_RELEASE_S))
    return out


def klukka_steps(midi, seconds):
    """Klukka: hlutatónar 1; 2,76; 5,4 með styrk 1; 0,5; 0,25, veldisfall τ = 0,9 s;
    ómar BELL_TAIL_S eftir lengd nótunnar."""
    f = midi_hz(midi)
    n = int(SR * (seconds + BELL_TAIL_S))
    parts = [(TWO_PI * f * r / SR, amp) for r, amp in BELL_PARTIALS
             if f * r < SR * NYQUIST_FRACTION]
    norm = 1.0 / (sum(amp for _, amp in parts) or 1.0)
    k = 1.0 / (BELL_TAU_S * SR)
    sin, exp = math.sin, math.exp
    out = zeros(n)
    for lo in range(0, n, CHUNK):
        hi = min(n, lo + CHUNK)
        idx = range(lo, hi)
        acc = [0.0] * (hi - lo)
        for w, amp in parts:
            acc = [v + amp * sin(w * i) for v, i in zip(acc, idx)]
        out[lo:hi] = array("d", [v * norm * exp(-k * i) for v, i in zip(acc, idx)])
        yield
    _ramp_edges(out, n, int(SR * BELL_ATTACK_S), int(SR * BELL_RELEASE_S))
    return out


def tromma_steps(sterk):
    """Tromma: sínus 95 → 50 Hz (veik: 140 → 90) + low-pass noise (900 / 1800 Hz) úr
    random.Random(7), 220 ms, fall í öðru veldi, auk 15 ms high-pass smells."""
    sterk = bool(sterk)
    n = int(SR * DRUM_S)
    rng = random.Random(DRUM_SEED)
    f0, f1 = DRUM_SWEEP_HZ[sterk]
    k = TWO_PI * (f1 - f0) / (2.0 * n * SR)
    w = TWO_PI * f0 / SR
    sin = math.sin
    tone = [sin(w * i + k * i * (i - 1)) for i in range(n)]
    yield
    # húðhljóð: low-pass noise (einpóla)
    y = 0.0
    a = 1.0 - math.exp(-TWO_PI * DRUM_NOISE_LP_HZ[sterk] / SR)
    r = rng.random
    noise = []
    for _ in range(n):
        y += a * ((r() * 2.0 - 1.0) - y)
        noise.append(y)
    yield
    top = max(abs(v) for v in noise) or 1.0
    amp = DRUM_AMP[sterk]
    inv = 1.0 / n
    out = [amp * (DRUM_TONE * t + DRUM_NOISE * (z / top)) * (1.0 - i * inv) ** 2
           for i, (t, z) in enumerate(zip(tone, noise))]
    # smellur: high-pass noise (hvítt − einpóla low-pass), línulegt fall á SMACK_S
    m = int(SR * SMACK_S)
    hp = 1.0 - math.exp(-TWO_PI * SMACK_HP_HZ / SR)
    lp = 0.0
    smack = []
    for _ in range(m):
        x = r() * 2.0 - 1.0
        lp += hp * (x - lp)
        smack.append(x - lp)
    stop = max(abs(v) for v in smack) or 1.0
    g = SMACK_GAIN * amp / stop
    for i in range(m):
        out[i] += g * smack[i] * (1.0 - i / m)
    _ramp_edges(out, n, int(SR * DRUM_ATTACK_S), 1)
    yield
    return array("d", out)


def bordun_steps(seconds, midis):
    """Bordún: hver tónn í `midis` (grunntónn og fimmund) með yfirtónum 1–6 (1,0; 0,6;
    0,5; 0,3; 0,2; 0,12); tíðnir eru heil margfeldi af 1 / lengd (samskeytalaust); tvö
    bogastrok á lengdinni (styrkur 0,72 − 0,28 cos: 0,44–1,0); toppur 1. Skilar sér
    eftir hvern yfirtón í hverri sneið."""
    n = int(round(SR * seconds))
    out = zeros(n)
    sin, cos = math.sin, math.cos
    passes = []
    for m in midis:
        cycles = round(midi_hz(m) * seconds)
        for k, amp in BORDUN_H:
            passes.append((TWO_PI * cycles * k / n, amp))
    for lo in range(0, n, CHUNK):
        hi = min(n, lo + CHUNK)
        idx = range(lo, hi)
        acc = [0.0] * (hi - lo)
        for w, amp in passes:
            acc = [v + amp * sin(w * i) for v, i in zip(acc, idx)]
            yield
        ws = TWO_PI * BORDUN_SWELLS / n
        out[lo:hi] = array("d", [v * (BORDUN_SWELL_MID - BORDUN_SWELL_DEPTH * cos(ws * i))
                                 for v, i in zip(acc, idx)])
    top = yield from peak_steps(out)
    if top > 0:
        inv = 1.0 / top
        for lo in range(0, n, CHUNK):
            hi = min(n, lo + CHUNK)
            out[lo:hi] = array("d", [v * inv for v in out[lo:hi]])
            yield
    return out


# ── Vinnsla (generatorar) ───────────────────────
def _ring(s, start, length):
    """`length` sýni úr s frá `start` (mod len(s)), vafið um lykkjuna."""
    n = len(s)
    start %= n
    end = start + length
    if end <= n:
        return s[start:end]
    out = s[start:]
    rest = length - (n - start)
    while rest > 0:
        take = min(n, rest)
        out += s[:take]
        rest -= take
    return out


def bergmal_steps(samples, delay_s, feedback, wet):
    """Hellisbergmál vafið um lykkjuna: þrjú bergmál með seinkun delay_s; það fyrsta
    fær styrkinn `wet`, hin × feedback hvert (eins og þrjár umferðir frumgerðarinnar).
    Skilar nýju array('d')."""
    n = len(samples)
    d = int(round(SR * delay_s))
    g1 = wet
    g2 = wet * feedback
    g3 = wet * feedback * feedback
    out = zeros(n)
    for lo in range(0, n, CHUNK):
        hi = min(n, lo + CHUNK)
        ln = hi - lo
        r1 = _ring(samples, lo - d, ln)
        r2 = _ring(samples, lo - 2 * d, ln)
        r3 = _ring(samples, lo - 3 * d, ln)
        out[lo:hi] = array("d", [x + g1 * p + g2 * q + g3 * z
                                 for x, p, q, z in zip(samples[lo:hi], r1, r2, r3)])
        yield
    return out


def place_steps(acc, samples, offset, gain=1.0):
    """Leggur sýni ofan á acc frá offset; halinn vefst um lykkjuna."""
    n = len(acc)
    total = len(samples)
    pos = 0
    while pos < total:
        o = (offset + pos) % n
        ln = min(CHUNK, total - pos, n - o)
        part = samples[pos:pos + ln]
        if gain == 1.0:
            acc[o:o + ln] = array("d", [x + y for x, y in zip(acc[o:o + ln], part)])
        else:
            acc[o:o + ln] = array("d", [x + y * gain for x, y in zip(acc[o:o + ln], part)])
        pos += ln
        if pos < total:
            yield


def peak_steps(samples):
    """Hæsta |gildi| sýnanna."""
    top = 0.0
    for lo in range(0, len(samples), CHUNK):
        part = samples[lo:lo + CHUNK]
        top = max(top, max(part), -min(part))
        yield
    return top


def to_pcm_steps(samples, vol, clip=AUDIO["clip"]):
    """array('h') þar sem toppurinn er vol × clip (eins og to_pcm frumgerðarinnar)."""
    top = yield from peak_steps(samples)
    k = vol * clip / (top or 1.0)
    out = array("h")
    for lo in range(0, len(samples), CHUNK):
        out.extend([int(v * k) for v in samples[lo:lo + CHUNK]])
        yield
    return out


# ── Skyndiminni nótna ───────────────────────────
_NOTE_STEPS = {LANGSPIL: langspil_steps, KVAEDARODD: kvaedarodd_steps,
               KLUKKA: klukka_steps}
TONAL = frozenset(_NOTE_STEPS)


def render_steps(inst, midi, seconds):
    """Nóta hljóðfærisins (generator); í skyndiminni per (hljóðfæri, midi, lengd)."""
    key = (inst, int(midi), round(float(seconds), 6))
    hit = _cache.get(key)
    if hit is not None:
        return hit
    out = yield from _NOTE_STEPS[inst](midi, seconds)
    _cache[key] = out
    return out


def drum_steps(sterk):
    key = (TROMMA, bool(sterk))
    hit = _cache.get(key)
    if hit is not None:
        return hit
    out = yield from tromma_steps(sterk)
    _cache[key] = out
    return out


# ── Bein köll (sýnin strax) ─────────────────────
def langspil(midi, s):
    return run_steps(render_steps(LANGSPIL, midi, s))


def kvaedarodd(midi, s):
    return run_steps(render_steps(KVAEDARODD, midi, s))


def klukka(midi, s):
    return run_steps(render_steps(KLUKKA, midi, s))


def tromma(sterk):
    return run_steps(drum_steps(sterk))


def bordun(s, midis):
    return run_steps(bordun_steps(s, midis))


def bergmal(samples, delay_s, feedback, wet):
    src = samples if isinstance(samples, array) else array("d", samples)
    return run_steps(bergmal_steps(src, delay_s, feedback, wet))
