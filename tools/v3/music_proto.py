"""Einnota frumgerð: er tónlist framkvæmanleg í hreinu Python (ekkert numpy, engar
hljóðskrár) innan ræsi- og minnismarka?

Býr til eitt lag (Hraunhellar: A dórísk, 72 BPM, 8 taktar = 26.67 s) sem fjóra stofna
(bordún 1 taktur, lag 8 taktar, tvísöngur 8 taktar, slagverk 2 taktar) og þrjá
„stingers“ (sigur, dauði, rún) með litlum sequencer og þremur hljóðfærum sem nota
sömu aðferðir og solhvorf/audio/synth.py (list comprehension, array('h')).
Mælir byggingartíma, minni, styrk og tíðnidreifingu, og skrifar WAV-skrár í
build/v3/b/wav/ svo MANNESKJA geti hlustað (ég heyri ekki). Skrifar líka hljóðin 33
sem eru til sem WAV. Ekkert í verkefninu breytist.
"""
import math
import os
import random
import sys
import time
import wave
from array import array

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

from solhvorf.audio import sounds  # noqa: E402

sys.path.insert(0, HERE)
from analyze_sounds import power_spectrum, a_weight, db, rms  # noqa: E402

SR = 22050
CLIP = 29490
TWO_PI = 2 * math.pi
WAV = os.path.join(ROOT, "build", "v3", "b", "wav")
os.makedirs(WAV, exist_ok=True)


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12)


# ── Hljóðfæri ──────────────────────────────────────
def table(f, harmonics, periods=4):
    """Ein bylgjutafla: `periods` sveiflur af tóninum, lengd heil tala sýna."""
    n = max(8, int(round(SR * periods / f)))
    w = TWO_PI * periods / n
    sin = math.sin
    out = [0.0] * n
    for k, amp in harmonics:
        if k * f >= SR / 2 * 0.9:
            break
        wk = w * k
        out = [o + amp * sin(wk * i) for i, o in enumerate(out)]
    top = max(abs(v) for v in out) or 1.0
    return [v / top for v in out]


def tile(tab, n):
    reps = n // len(tab) + 1
    return (tab * reps)[:n]


def env_pluck(n, attack=0.004, tau=0.35, release=0.06):
    """Hröð innkoma, veldisfall niður, stutt útslökkvun í lokin."""
    a = max(1, int(SR * attack))
    r = max(1, int(SR * release))
    k = 1.0 / (tau * SR)
    exp = math.exp
    e = [exp(-k * i) for i in range(n)]
    e[:a] = [v * i / a for i, v in enumerate(e[:a])]
    s = n - r
    if s > 0:
        e[s:] = [v * (r - 1 - j) / r for j, v in enumerate(e[s:])]
    return e


def env_bow(n, attack=0.07, release=0.12, trem_hz=5.0, trem=0.12):
    a = max(1, int(SR * attack))
    r = max(1, int(SR * release))
    w = TWO_PI * trem_hz / SR
    cos = math.cos
    h = trem * 0.5
    e = [1.0 - h + h * cos(w * i) for i in range(n)]
    e[:a] = [v * i / a for i, v in enumerate(e[:a])]
    s = n - r
    if s > 0:
        e[s:] = [v * (r - 1 - j) / r for j, v in enumerate(e[s:])]
    return e


LANGSPIL_H = [(k, 1.0 / k ** 1.15) for k in range(1, 13)]                 # björt strengjahljóð
VOICE_H = [(1, 1.0), (2, 0.55), (3, 0.75), (4, 0.5), (5, 0.22), (6, 0.12), (7, 0.06)]  # „o“-formant
_note_cache = {}


def langspil(midi, seconds):
    key = ("l", midi, round(seconds, 4))
    out = _note_cache.get(key)
    if out is None:
        f = midi_hz(midi)
        n = int(SR * (seconds + 0.25))                  # 250 ms hali
        a = tile(table(f, LANGSPIL_H), n)
        b = tile(table(f * 1.004, LANGSPIL_H), n)       # tveir strengir, 7 cent á milli
        e = env_pluck(n, tau=0.45 + 0.25 * seconds)
        out = [(x + y) * 0.5 * v for x, y, v in zip(a, b, e)]
        _note_cache[key] = out
    return out


def voice(midi, seconds):
    key = ("v", midi, round(seconds, 4))
    out = _note_cache.get(key)
    if out is None:
        f = midi_hz(midi)
        n = int(SR * (seconds + 0.12))
        a = tile(table(f, VOICE_H), n)
        e = env_bow(n)
        out = [x * v for x, v in zip(a, e)]
        _note_cache[key] = out
    return out


def drum(strong):
    key = ("d", strong)
    out = _note_cache.get(key)
    if out is None:
        n = int(SR * 0.22)
        rng = random.Random(7)
        f0, f1 = (95.0, 50.0) if strong else (140.0, 90.0)
        k = TWO_PI * (f1 - f0) / (2.0 * n * SR)
        w = TWO_PI * f0 / SR
        sin = math.sin
        tone = [sin(w * i + k * i * (i - 1)) for i in range(n)]
        # húðhljóð: low-pass noise (einpóla), heyrist í litlum hátölurum
        y = 0.0
        a = 1.0 - math.exp(-TWO_PI * (900.0 if strong else 1800.0) / SR)
        noise = []
        r = rng.random
        for _ in range(n):
            y += a * ((r() * 2.0 - 1.0) - y)
            noise.append(y)
        top = max(abs(v) for v in noise)
        amp = 1.0 if strong else 0.55
        inv = 1.0 / n
        out = [amp * (0.6 * t + 0.4 * (z / top)) * (1.0 - i * inv) ** 2
               for i, (t, z) in enumerate(zip(tone, noise))]
        _note_cache[key] = out
    return out


def bordun(seconds, midis=(45, 52), swell_per_bar=2):
    """Bordún (A2 + E3): heilar sveiflur í lykkjunni (tíðni = k / lengd), bogastrok."""
    n = int(round(SR * seconds))
    acc = [0.0] * n
    sin = math.sin
    for m in midis:
        cycles = round(midi_hz(m) * seconds)
        for k, amp in ((1, 1.0), (2, 0.6), (3, 0.5), (4, 0.3), (5, 0.2), (6, 0.12)):
            w = TWO_PI * cycles * k / n
            acc = [a + amp * sin(w * i) for i, a in enumerate(acc)]
    w = TWO_PI * swell_per_bar / n
    cos = math.cos
    acc = [a * (0.72 - 0.28 * cos(w * i)) for i, a in enumerate(acc)]
    top = max(abs(v) for v in acc)
    return [v / top for v in acc]


def echo(samples, delay_s=0.4167, feedback=0.33, wet=0.28):
    """Hellisbergmál með endurgjöf; tvær umferðir svo halinn vefjist um lykkjuna."""
    d = int(SR * delay_s)
    buf = samples
    for _ in range(3):                                  # þrjú bergmál: fb, fb², fb³
        rot = buf[-d:] + buf[:-d]                       # seinkun um d sýni, vafin um lykkjuna
        buf = [s + feedback * r for s, r in zip(samples, rot)]
    k = wet / feedback                                  # fyrsta bergmál fær styrkinn `wet`
    return [s + (b - s) * k for s, b in zip(samples, buf)]


# ── Sequencer ──────────────────────────────────────
BPM = 72
BEATS = 4
STEPS = 16
BAR_N = int(round(SR * 60.0 / BPM * BEATS))            # 73500 sýni
STEP_N = BAR_N / STEPS

E4, D4, C4, B3, A3, G4, A4, Fs4 = 64, 62, 60, 59, 57, 67, 69, 66
MELODY = [
    [(0, E4, 4), (4, E4, 2), (6, D4, 2), (8, E4, 4), (12, G4, 2), (14, E4, 2)],
    [(0, D4, 4), (4, C4, 2), (6, D4, 2), (8, E4, 8)],
    [(0, E4, 4), (4, G4, 2), (6, A4, 2), (8, G4, 4), (12, E4, 2), (14, D4, 2)],
    [(0, C4, 2), (2, D4, 2), (4, E4, 4), (8, A3, 8)],
    [(0, A4, 6), (6, G4, 2), (8, Fs4, 4), (12, E4, 4)],
    [(0, G4, 4), (4, Fs4, 2), (6, E4, 2), (8, D4, 8)],
    [(0, E4, 4), (4, D4, 2), (6, C4, 2), (8, B3, 4), (12, C4, 2), (14, D4, 2)],
    [(0, E4, 4), (4, D4, 4), (8, A3, 8)],
]
# Tvísöngur: fylgirödd hreinni fimmund ofar í seinni hluta, endar á áttund við grunntón.
SECOND = [[], [], [], [(8, 64, 8)]] + [
    [(s, m + 7, ln) for s, m, ln in bar] for bar in MELODY[4:7]
] + [[(0, E4 + 7, 4), (4, D4 + 7, 4), (8, A4, 8)]]
DRUMS = [
    [(0, True), (6, False), (8, True), (12, False), (14, False)],
    [(0, True), (4, False), (8, True), (10, False), (12, True)],
]


def place(acc, samples, offset, gain=1.0):
    n = len(acc)
    end = offset + len(samples)
    if end <= n:
        acc[offset:end] = [a + b * gain for a, b in zip(acc[offset:end], samples)]
    else:                                   # halinn vefst um lykkjuna
        cut = n - offset
        acc[offset:] = [a + b * gain for a, b in zip(acc[offset:], samples[:cut])]
        rest = samples[cut:]
        acc[:len(rest)] = [a + b * gain for a, b in zip(acc[:len(rest)], rest)]


def stem(bars, instrument):
    acc = [0.0] * (BAR_N * len(bars))
    for b, bar in enumerate(bars):
        for note in bar:
            if instrument is drum:
                s, strong = note
                place(acc, drum(strong), b * BAR_N + int(round(s * STEP_N)))
            else:
                s, m, ln = note
                place(acc, instrument(m, ln * STEP_N / SR), b * BAR_N + int(round(s * STEP_N)))
    return acc


def to_pcm(samples, vol):
    top = max(abs(v) for v in samples) or 1.0
    k = vol * CLIP / top
    return array("h", [int(v * k) for v in samples])


def write_wav(name, pcm, rate=SR):
    path = os.path.join(WAV, name + ".wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())
    return path


def describe(name, pcm):
    p, hz = power_spectrum(pcm[:65536 * 2] if len(pcm) > 131072 else pcm)
    tot = sum(p) or 1e-30
    lo = sum(p[:int(200 / hz)]) / tot
    aw = sum(v * a_weight(i * hz) ** 2 for i, v in enumerate(p)) / tot
    r = rms(pcm)
    return (f"{name:16s} {len(pcm) / SR:6.2f} s {len(pcm) * 2 / 1e6:5.2f} MB  topp {db(max(abs(v) for v in pcm) / 32768):6.1f} "
            f"RMS {db(r / 32768):6.1f} dBFS  A-vegið {db(r / 32768) + 10 * math.log10(max(aw, 1e-12)):6.1f} dB  "
            f"orka < 200 Hz {lo * 100:5.1f}%")


def main():
    lines = []

    def out(t=""):
        lines.append(t)
        print(t)

    perf = time.perf_counter
    times = {}
    t0 = perf()
    t = perf(); bor = bordun(BAR_N / SR); times["bordún (1 taktur)"] = perf() - t
    t = perf(); mel = stem(MELODY, langspil); times["lag: nótur + röðun (8 taktar)"] = perf() - t
    t = perf(); mel = echo(mel); times["lag: bergmál"] = perf() - t
    t = perf(); sec = stem(SECOND, voice); times["tvísöngur: nótur + röðun"] = perf() - t
    t = perf(); sec = echo(sec, wet=0.22); times["tvísöngur: bergmál"] = perf() - t
    t = perf(); drm = stem(DRUMS, drum); times["slagverk (2 taktar)"] = perf() - t
    t = perf()
    pcm = {"st_bordun": to_pcm(bor, 0.30), "st_lag": to_pcm(mel, 0.42),
           "st_tvisongur": to_pcm(sec, 0.34), "st_slagverk": to_pcm(drm, 0.45)}
    times["í array('h')"] = perf() - t
    total = perf() - t0
    out(f"Lag „Hraunhellar“ (A dórísk, {BPM} BPM, taktur {BAR_N} sýni = {BAR_N / SR:.3f} s, 8 taktar = "
        f"{8 * BAR_N / SR:.2f} s)")
    for k, v in times.items():
        out(f"  {k:34s} {v * 1000:7.0f} ms")
    notes = sum(len(b) for b in MELODY) + sum(len(b) for b in SECOND) + sum(len(b) for b in DRUMS)
    out(f"  ALLS {total * 1000:.0f} ms fyrir {notes} nótur ({len(_note_cache)} ólíkar í skyndiminni)")
    mem = sum(len(v) * 2 for v in pcm.values())
    out(f"  minni stofna: {mem / 1e6:.2f} MB (16 bita mono 22050 Hz); sem ein steríólykkja 26.67 s væri hún "
        f"{8 * BAR_N * 4 / 1e6:.2f} MB")
    for k, v in pcm.items():
        out("  " + describe(k, v))
        write_wav("proto_hraun_" + k, v)
    # blanda: könnun (bordún + lag), bardagi (+ slagverk + tvísöngur)
    n = 8 * BAR_N

    def mix(parts):
        acc = [0.0] * n
        for name, gain in parts:
            s = pcm[name]
            reps = n // len(s)
            acc = [a + b * gain for a, b in zip(acc, (s * reps))]
        pk = max(abs(v) for v in acc)
        return array("h", [max(-32767, min(32767, int(v))) for v in acc]), pk

    for label, parts in (("konnun", [("st_bordun", 1.0), ("st_lag", 1.0)]),
                         ("bardagi", [("st_bordun", 1.0), ("st_lag", 1.0), ("st_tvisongur", 1.0),
                                      ("st_slagverk", 1.0)]),
                         ("lysi_lagt", [("st_bordun", 0.8)])):
        m, pk = mix(parts)
        out(f"  blanda {label:10s}: toppur {db(pk / 32768):+5.1f} dBFS  " + describe("", m).strip())
        write_wav("proto_hraun_blanda_" + label, m)

    # ── Stingers ──
    t0 = perf()

    def stinger(notes_l, notes_v, seconds, bpm=72):
        acc = [0.0] * int(SR * seconds)
        stp = SR * 60.0 / bpm / 4
        for s, m, ln in notes_l:
            smp = langspil(m, ln * stp / SR)
            o = int(s * stp)
            e = min(len(acc), o + len(smp))
            acc[o:e] = [a + b for a, b in zip(acc[o:e], smp)]
        for s, m, ln in notes_v:
            smp = voice(m, ln * stp / SR)
            o = int(s * stp)
            e = min(len(acc), o + len(smp))
            acc[o:e] = [a + b * 0.8 for a, b in zip(acc[o:e], smp)]
        return acc

    A3_, E4_, A4_, B4, Cs5, E5, D5 = 57, 64, 69, 71, 73, 76, 74
    # Sigur: lýdísk hækkun D-E-F#-G#-A í tvísöng (fimmund ofar), endar á opinni fimmund D + A.
    vic = stinger([(0, 62, 2), (2, 64, 2), (4, 66, 2), (6, 68, 2), (8, 69, 12)],
                  [(0, 69, 2), (2, 71, 2), (4, 73, 2), (6, 75, 2), (8, 76, 12), (8, 62, 12)], 4.0)
    # Dauði: A-G-F-E niður og staldrað við tónskrattann (B + F), ekkert svar.
    dth = stinger([(0, 69, 3), (3, 67, 3), (6, 65, 3), (9, 64, 3), (12, 59, 10)],
                  [(12, 65, 10)], 3.6, bpm=60)
    # Rún: opin fimmund upp + áttund á langspil.
    run = stinger([(0, 57, 1), (1, 64, 1), (2, 69, 6)], [], 1.2, bpm=90)
    sting_t = perf() - t0
    st = {"sting_sigur": to_pcm(vic, 0.5), "sting_daudi": to_pcm(dth, 0.5), "sting_run": to_pcm(run, 0.45)}
    out(f"Stingers (3): {sting_t * 1000:.0f} ms, {sum(len(v) * 2 for v in st.values()) / 1e6:.2f} MB")
    for k, v in st.items():
        out("  " + describe(k, v))
        write_wav("proto_" + k, v)

    # ── Hraði hljóðfæra (sýni/s) ──
    _note_cache.clear()
    t = perf(); x = sum(len(langspil(m, 1.0)) for m in range(57, 70)); dt = perf() - t
    out(f"Hraði: langspil {x / dt / 1e6:.2f} M sýni/s ({x / SR / dt:.0f}x rauntími); ", )
    t = perf(); x = sum(len(voice(m, 1.0)) for m in range(57, 70)); dt = perf() - t
    out(f"       rödd {x / dt / 1e6:.2f} M sýni/s ({x / SR / dt:.0f}x rauntími)")
    t = perf(); x = len(echo([0.0] * (8 * BAR_N))); dt = perf() - t
    out(f"       bergmál {x / dt / 1e6:.2f} M sýni/s")
    t = perf(); x = len(bordun(BAR_N / SR)); dt = perf() - t
    out(f"       bordún {x / dt / 1e6:.2f} M sýni/s (12 yfirtónar reiknaðir beint)")

    # ── Hljóðin 33 sem eru til, sem WAV ──
    for sid in sounds.ALL_IDS:
        write_wav("nu_" + sid, sounds.build(sid))
    out(f"WAV skrifað: {len(os.listdir(WAV))} skrár í {WAV}")
    with open(os.path.join(ROOT, "build", "v3", "b", "music_proto.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
