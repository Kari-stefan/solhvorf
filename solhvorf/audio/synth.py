"""Synth: reiknar hljóðsýni í hreinu Python (kafli 17, „Byggingareiningar í Synth“).

Aðeins staðalsafnið (array, itertools, math, random): engin pygame og ekkert numpy.
Sýnin eru fleytitölur á bilinu −1 … +1 þar til `mix()` margfaldar þau með vol og
AUDIO["clip"] og skilar array('h').

Hraði: hvert bylgjuform er reiknað með einni list comprehension yfir allt
hljóðið; aðeins einpóla síurnar þurfa sýni-fyrir-sýni lykkju.

v3 · V16 bætti við (hvert með sjálfgildi sem gefur nákvæmlega sama úttak og áður):
- á lagi: "harmonics" [(k, styrkur[, fasi]), …] (yfirtónar k × tíðni, styrkur miðað
  við grunntóninn 1,0, fasi í sveiflum (sjálfgefið 0), sama umslag og sveipur),
  "decay": "exp" með "tau_ms" (veldisfall sem nær 0 í lok lagsins), "sweep": "exp"
  (tíðnisveipur í veldisfalli) og "vibrato" (Hz, cent);
- á uppskrift: "echo" (s, endurgjöf, styrkur), "seed" (slembifræ noise) og "ceiling"
  (þak mjúku klemmunnar sem hlutfall af clip; sjálfgefið 1,0);
- `render(recipe, pitch=1.0, seed=None)`: tónar og síur × pitch, lengd óbreytt;
  seed=None: "seed" uppskriftarinnar, annars DEFAULT_SEED;
- mjúk klemma í `mix`: óbreytt upp að SOFT_KNEE × clip, þriðja stigs ferill upp í
  ± clip við SOFT_TOP × clip, ± clip nákvæmlega ofar.
"""

import math
import random
from array import array
from itertools import accumulate, repeat
from operator import mul

from ..config import AUDIO

TWO_PI = 2.0 * math.pi
MS_PER_S = 1000.0
CENTS_PER_OCTAVE = 1200.0
DEFAULT_SEED = 1234                 # kafli 17: random.Random(1234)
LOOP_XFADE_S = 0.25                 # samskeytalaust noise í lykkjum: krossdofnun í lokin
KINDS = ("sine", "square", "saw", "triangle", "noise")
SWEEPS = ("linear", "exp")
DEFAULT_TAU_MS = 50.0               # "decay": "exp" án "tau_ms"
# Mjúk klemma (V16, B3): óbreytt upp að SOFT_KNEE × clip; ± clip frá SOFT_TOP × clip.
SOFT_KNEE = 0.9
SOFT_TOP = 1.05
FAST_HARMONIC_MAX = 4               # sínus með föstum tíðni og yfirtónum k ≤ 4: hraðleið


def _cheb_t(k):
    """Stuðlar Chebyshev-margliðu T_k (cos k x = T_k(cos x)), lægsta veldi fyrst."""
    return _cheb(k, [1.0], [0.0, 1.0])


def _cheb_u(k):
    """Stuðlar U_k (sin (k + 1) x = sin x · U_k(cos x)), lægsta veldi fyrst."""
    return _cheb(k, [1.0], [0.0, 2.0])


def _cheb(k, p0, p1):
    """k-ti liður runu P_{j+1} = 2c P_j − P_{j−1} (P_0 = p0, P_1 = p1)."""
    if k == 0:
        return list(p0)
    prev, cur = list(p0), list(p1)
    for _ in range(k - 1):
        nxt = [0.0] + [2.0 * v for v in cur]
        for i, v in enumerate(prev):
            nxt[i] -= v
        prev, cur = cur, nxt
    return cur


def soft_clip(v, clip):
    """Mjúk klemma eins sýnis (fleytitala á kvarða clip): v óbreytt fyrir
    |v| ≤ SOFT_KNEE × clip; ± (K + (1 − K)(1,5u − 0,5u³)) × clip með
    u = (|v| − K × clip) / ((SOFT_TOP − K) × clip) upp að SOFT_TOP × clip (samfellt,
    halli 1 við K og 0 við SOFT_TOP); ± clip ofar."""
    a = v if v >= 0.0 else -v
    knee = SOFT_KNEE * clip
    if a <= knee:
        return v
    if a >= SOFT_TOP * clip:
        return float(clip) if v > 0.0 else -float(clip)
    u = (a - knee) / ((SOFT_TOP - SOFT_KNEE) * clip)
    y = (SOFT_KNEE + (1.0 - SOFT_KNEE) * (1.5 * u - 0.5 * u * u * u)) * clip
    return y if v > 0.0 else -y


class Synth:
    def __init__(self, sample_rate=AUDIO["sample_rate"], seed=DEFAULT_SEED):
        self.sample_rate = int(sample_rate)
        self.seed = seed
        self.rng = random.Random(seed)

    # ── Hjálparföll ───────────────────────────────
    def length(self, seconds):
        return max(0, int(self.sample_rate * seconds))

    def _phases(self, f0, f1, n):
        """Uppsafnaður fasi (í sveiflum) sýnis i: Σ_{k<i} f(k) / sr, f línulegt f0 → f1."""
        sr = self.sample_rate
        a = f0 / sr
        if f1 is None or f1 == f0:
            return [a * i for i in range(n)]
        b = (f1 - f0) / (2.0 * n * sr)
        return [a * i + b * i * (i - 1) for i in range(n)]

    def _increments(self, f0, f1, n, sweep):
        """Fasaskref (sveiflur á sýni) sýnis i, i = 0 … n − 1: línulegt (sama og
        `_phases`) eða í veldisfalli f0 × (f1 / f0)^(i / n)."""
        sr = self.sample_rate
        a = f0 / sr
        if f1 is None or f1 == f0:
            return [a] * n
        if sweep == "exp":
            if f0 <= 0.0 or f1 <= 0.0:
                raise ValueError("sweep exp þarf jákvæðar tíðnir")
            q = (f1 / f0) ** (1.0 / n)
            return [a * q ** i for i in range(n)]
        b2 = (f1 - f0) / (n * sr)
        return [a + b2 * i for i in range(n)]

    def _phase_list(self, f0, f1, n, sweep=None, vibrato=None):
        """Uppsafnaður fasi (sveiflur) með sveip ("linear" | "exp") og vibrato
        (Hz, cent)."""
        if sweep is not None and sweep not in SWEEPS:
            raise ValueError(f"óþekktur sveipur: {sweep}")
        if vibrato is None and sweep != "exp":
            return self._phases(f0, f1, n)
        sr = self.sample_rate
        if sweep == "exp" and vibrato is None and f1 is not None and f1 != f0:
            if f0 <= 0.0 or f1 <= 0.0:
                raise ValueError("sweep exp þarf jákvæðar tíðnir")
            a = f0 / sr
            q = (f1 / f0) ** (1.0 / n)
            inv = a / (q - 1.0)
            return [(q ** i - 1.0) * inv for i in range(n)]
        inc = self._increments(f0, f1, n, sweep)
        if vibrato is not None:
            rate, cents = vibrato
            w = TWO_PI * rate / sr
            depth = cents / CENTS_PER_OCTAVE
            sin = math.sin
            inc = [d * 2.0 ** (depth * sin(w * i)) for i, d in enumerate(inc)]
        out = list(accumulate(inc, initial=0.0))
        return out[:n]

    @staticmethod
    def _shape(kind, ph):
        """Bylgjuform tóns af fasalista (sveiflur)."""
        if kind == "sine":
            sin = math.sin
            return [sin(TWO_PI * p) for p in ph]
        if kind == "square":
            return [1.0 if (p % 1.0) < 0.5 else -1.0 for p in ph]
        if kind == "saw":
            return [2.0 * (p % 1.0) - 1.0 for p in ph]
        if kind == "triangle":
            return [1.0 - 4.0 * abs(((p + 0.25) % 1.0) - 0.5) for p in ph]
        raise ValueError(f"óþekkt bylgjuform: {kind}")

    def _raw(self, kind, f0, f1, n):
        if kind == "noise":
            r = self.rng.random
            return [r() * 2.0 - 1.0 for _ in range(n)]
        sin = math.sin
        if kind == "sine":
            sr = self.sample_rate
            w = TWO_PI * f0 / sr
            if f1 is None or f1 == f0:
                return [sin(w * i) for i in range(n)]
            k = TWO_PI * (f1 - f0) / (2.0 * n * sr)
            return [sin(w * i + k * i * (i - 1)) for i in range(n)]
        ph = self._phases(f0, f1, n)
        if kind == "square":
            return [1.0 if (p % 1.0) < 0.5 else -1.0 for p in ph]
        if kind == "saw":
            return [2.0 * (p % 1.0) - 1.0 for p in ph]
        if kind == "triangle":
            return [1.0 - 4.0 * abs(((p + 0.25) % 1.0) - 0.5) for p in ph]
        raise ValueError(f"óþekkt bylgjuform: {kind}")

    def _harmonic_list(self, f0, f1, harmonics):
        """[(k, styrkur, fasi í sveiflum), …] án yfirtóna ofan við sr / 2 og án styrks 0.
        Yfirtónn er (k, styrkur) eða (k, styrkur, fasi); fasi 0,25 = kósínusfasi (útslag
        í hámarki við t = 0, svo samskeyti lykkju haldist lítil)."""
        nyq = self.sample_rate / 2.0
        top = max(abs(f0), abs(f1) if f1 is not None else 0.0)
        out = []
        for h in harmonics:
            k, s = h[0], h[1]
            phase = h[2] if len(h) > 2 else 0.0
            if s == 0.0 or k * top >= nyq:
                continue
            out.append((k, float(s), float(phase)))
        return out

    def _sine_harmonics_fast(self, f0, n, harm, scale=1.0):
        """scale × sínus með föstum tíðni og yfirtónum k ≤ FAST_HARMONIC_MAX:
        Σ s_k sin(k x + 2π φ_k) = sin x · P(cos x) + R(cos x) (Chebyshev-margliður),
        sin x og cos x úr snúningi í tvinntölum (eitt accumulate)."""
        p = [0.0] * FAST_HARMONIC_MAX            # sin x · (p0 + p1 c + p2 c² + p3 c³)
        r = [0.0] * (FAST_HARMONIC_MAX + 1)      # r0 + r1 c + … + r4 c⁴
        for k, s, phase in [(1, 1.0, 0.0)] + harm:
            a = TWO_PI * phase
            cs, sn = scale * s * math.cos(a), scale * s * math.sin(a)
            for i, v in enumerate(_cheb_u(k - 1)):
                p[i] += cs * v
            for i, v in enumerate(_cheb_t(k)):
                r[i] += sn * v
        p0, p1, p2, p3 = p
        r0, r1, r2, r3, r4 = r
        rot = complex(math.cos(TWO_PI * f0 / self.sample_rate),
                      math.sin(TWO_PI * f0 / self.sample_rate))
        zs = accumulate(repeat(rot, n - 1), mul, initial=complex(1.0, 0.0))
        return [z.imag * (p0 + (c := z.real) * (p1 + c * (p2 + c * p3)))
                + (r0 + c * (r1 + c * (r2 + c * (r3 + c * r4)))) for z in zs]

    def _raw_ex(self, kind, f0, f1, n, sweep=None, vibrato=None, harmonics=None, scale=1.0):
        """scale × (eins og `_raw`, með sveip í veldisfalli, vibrato og yfirtónum). Noise
        hunsar allt þrennt. Yfirtónn k er sleppt ef k × hæsta tíðni ≥ sr / 2."""
        if kind == "noise":
            out = self._raw(kind, f0, f1, n)
            return out if scale == 1.0 else [v * scale for v in out]
        harm = self._harmonic_list(f0, f1, harmonics) if harmonics else []
        if (kind == "sine" and harm and vibrato is None and (f1 is None or f1 == f0)
                and max(k for k, _s, _p in harm) <= FAST_HARMONIC_MAX
                and all(float(k).is_integer() and k >= 1 for k, _s, _p in harm)):
            return self._sine_harmonics_fast(f0, n, [(int(k), s, p) for k, s, p in harm],
                                             scale)
        ph = self._phase_list(f0, f1, n, sweep, vibrato)
        out = self._shape(kind, ph)
        for k, s, phase in harm:
            hk = self._shape(kind, [q * k + phase for q in ph])
            out = [o + s * h for o, h in zip(out, hk)]
        return out if scale == 1.0 else [v * scale for v in out]

    def envelope(self, n, attack_ms=5, decay=True, release_ms=0, decay_power=1.0,
                 tau_ms=None):
        """Attack línulegt inn, decay línulegt (eða í veldinu decay_power) niður í 0
        yfir lengdina, release línulegt út í lokin. decay="exp": (e^(−t/τ) − e^(−T/τ)) /
        (1 − e^(−T/τ)) með τ = tau_ms (sjálfgefið DEFAULT_TAU_MS), sem nær 0 í lokin."""
        if n <= 0:
            return []
        if decay == "exp" and n > 1:
            tau_s = (DEFAULT_TAU_MS if tau_ms is None else float(tau_ms)) / MS_PER_S
            r = math.exp(-1.0 / max(1e-9, tau_s * self.sample_rate))
            end = r ** (n - 1)
            inv = 1.0 / (1.0 - end) if end < 1.0 else 0.0
            env = [(r ** i - end) * inv for i in range(n)]
        elif decay and n > 1:
            inv = 1.0 / (n - 1)
            if decay_power == 1.0:
                env = [1.0 - i * inv for i in range(n)]
            else:
                p = float(decay_power)
                env = [(1.0 - i * inv) ** p for i in range(n)]
        else:
            env = [1.0] * n
        a = min(n, int(self.sample_rate * attack_ms / MS_PER_S))
        if a > 0:
            inv = 1.0 / a
            env[:a] = [e * i * inv for i, e in enumerate(env[:a])]
        r = min(n, int(self.sample_rate * release_ms / MS_PER_S))
        if r > 0:
            inv = 1.0 / r
            start = n - r
            env[start:] = [e * (r - 1 - j) * inv for j, e in enumerate(env[start:])]
        return env

    # ── Bylgjuform ────────────────────────────────
    def wave(self, kind, f0=0.0, f1=None, seconds=0.1, volume=1.0, attack_ms=5, decay=True,
             release_ms=0, decay_power=1.0, harmonics=None, sweep=None, vibrato=None,
             tau_ms=None):
        """Bylgja af lengd int(sample_rate × seconds), gildi á bilinu −volume … +volume
        (án yfirtóna; yfirtónar leggjast ofan á grunntóninn)."""
        n = self.length(seconds)
        if n == 0:
            return []
        if harmonics or vibrato is not None or sweep == "exp":
            if not decay and attack_ms <= 0 and release_ms <= 0:
                # án umslags: volume fer beint í stuðlana (ein umferð færri yfir sýnin)
                return self._raw_ex(kind, f0, f1, n, sweep, vibrato, harmonics, volume)
            raw = self._raw_ex(kind, f0, f1, n, sweep, vibrato, harmonics)
        else:
            if sweep not in (None, "linear"):
                raise ValueError(f"óþekktur sveipur: {sweep}")
            raw = self._raw(kind, f0, f1, n)
        if not decay and attack_ms <= 0 and release_ms <= 0:
            if volume == 1.0:
                return raw
            return [v * volume for v in raw]
        env = self.envelope(n, attack_ms, decay, release_ms, decay_power, tau_ms)
        return [v * e * volume for v, e in zip(raw, env)]

    def loop_noise(self, seconds, filt=None):
        """Noise sem lýkur samskeytalaust: síað noise af lengd n + K þar sem
        lokin (n … n + K) eru krossdofnuð inn í byrjunina."""
        n = self.length(seconds)
        k = min(n, self.length(LOOP_XFADE_S))
        r = self.rng.random
        raw = [r() * 2.0 - 1.0 for _ in range(n + k)]
        if filt is not None:
            raw = self.apply_filter(raw, filt)
        if k == 0:
            return raw[:n]
        inv = 1.0 / k
        head = [raw[i] * (i * inv) + raw[n + i] * (1.0 - i * inv) for i in range(k)]
        return head + raw[k:n]

    # ── Síur ──────────────────────────────────────
    def _coeffs(self, n, cutoff_hz, cutoff_end):
        sr = self.sample_rate
        exp = math.exp
        if cutoff_end is None or cutoff_end == cutoff_hz or n <= 1:
            return None, 1.0 - exp(-TWO_PI * cutoff_hz / sr)
        step = (cutoff_end - cutoff_hz) / (n - 1)
        return [1.0 - exp(-TWO_PI * (cutoff_hz + step * i) / sr) for i in range(n)], None

    def lowpass(self, samples, cutoff_hz, cutoff_end=None):
        """Einpóla low-pass: y += a × (x − y), a = 1 − e^(−2π fc / sr); sveip ef cutoff_end."""
        n = len(samples)
        coeffs, a = self._coeffs(n, cutoff_hz, cutoff_end)
        out = [0.0] * n
        y = 0.0
        if coeffs is None:
            for i, x in enumerate(samples):
                y += a * (x - y)
                out[i] = y
        else:
            for i, x in enumerate(samples):
                y += coeffs[i] * (x - y)
                out[i] = y
        return out

    def highpass(self, samples, cutoff_hz, cutoff_end=None):
        """Einpóla high-pass: x − lowpass(x)."""
        low = self.lowpass(samples, cutoff_hz, cutoff_end)
        return [x - y for x, y in zip(samples, low)]

    def bandpass(self, samples, center_hz, center_end=None):
        """Low-pass og svo high-pass við sömu (sveipandi) miðtíðni."""
        return self.highpass(self.lowpass(samples, center_hz, center_end),
                             center_hz, center_end)

    def apply_filter(self, samples, filt):
        """filt = (tegund, tíðni[, lokatíðni]); tegund "lowpass" | "highpass" | "bandpass"."""
        kind, f0 = filt[0], filt[1]
        f1 = filt[2] if len(filt) > 2 else None
        return getattr(self, kind)(samples, f0, f1)

    @staticmethod
    def normalize(samples, peak=1.0):
        top = max((abs(v) for v in samples), default=0.0)
        if top <= 0.0:
            return list(samples)
        k = peak / top
        return [v * k for v in samples]

    def lfo(self, samples, rate_hz, depth):
        """Amplitude-LFO: styrkur 1 − depth × (1 − cos 2π r t) / 2 (1 við t = 0)."""
        w = TWO_PI * rate_hz / self.sample_rate
        cos = math.cos
        h = 0.5 * depth
        return [v * (1.0 - h + h * cos(w * i)) for i, v in enumerate(samples)]

    def echo(self, samples, delay_s, feedback, level):
        """Bergmál innan lengdarinnar: y = x + level × d, d[i] = x[i − D] +
        feedback × d[i − D], D = round(delay_s × sr)."""
        n = len(samples)
        d = int(round(delay_s * self.sample_rate))
        if d <= 0 or d >= n or level == 0.0:
            return list(samples)
        wet = [0.0] * n
        fb = float(feedback)
        for start in range(d, n, d):
            end = min(n, start + d)
            src = start - d
            m = end - start
            wet[start:end] = [x + fb * w for x, w in zip(samples[src:src + m],
                                                         wet[src:src + m])]
        lv = float(level)
        return [x + lv * w for x, w in zip(samples, wet)]

    # ── Blöndun ───────────────────────────────────
    def _sum(self, layers, length=None):
        """Lög lögð saman (hvert lag: listi eða (offset_s, listi)) → fleytitölulisti."""
        sr = self.sample_rate
        placed = []
        for layer in layers:
            if isinstance(layer, tuple):
                offset, samples = layer
                placed.append((int(round(offset * sr)), samples))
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
        return acc

    @staticmethod
    def to_int16(acc, volume=1.0, ceiling=1.0):
        """acc × volume × clip → array('h'), mjúkt klemmt (soft_clip) við ± ceiling ×
        AUDIO["clip"] (ceiling 1,0: klemma mix). Merki sem fer hvergi yfir SOFT_KNEE ×
        ceiling × clip fær sömu sýni og hörð klemma."""
        clip = AUDIO["clip"]
        k = volume * clip
        top = clip * float(ceiling)
        knee = SOFT_KNEE * top
        return array("h", [int(v) if -knee <= (v := x * k) <= knee else int(soft_clip(v, top))
                           for x in acc])

    def mix(self, layers, volume=1.0, length=None):
        """Lög lögð saman (hvert lag: listi eða (offset_s, listi)), × volume × clip,
        mjúkt klemmt við ± AUDIO["clip"]; skilar array('h') af lengd `length`
        (sjálfgefið: lengsta lagið)."""
        return self.to_int16(self._sum(layers, length), volume)

    # ── Uppskriftir (sounds.py) ───────────────────
    def layer(self, spec, seconds_total):
        """Eitt lag uppskriftar → fleytitölulisti."""
        kind = spec["kind"]
        seconds = spec.get("seconds", seconds_total)
        amp = spec.get("amp", 1.0)
        # Lag með yfirtónum (V16) án síu og LFO fær amp beint í bylgjuna (sama gildi,
        # ein umferð færri); eldri lög halda röðinni bylgja → sía → LFO → amp.
        fold = (bool(spec.get("harmonics")) and spec.get("filter") is None
                and spec.get("lfo") is None and not spec.get("loop"))
        if spec.get("loop") and kind == "noise":
            samples = self.loop_noise(seconds, spec.get("filter"))
            samples = self.normalize(samples)
        else:
            samples = self.wave(kind, spec.get("f0", 0.0), spec.get("f1"), seconds,
                                amp if fold else 1.0, spec.get("attack_ms", 5),
                                spec.get("decay", True), spec.get("release_ms", 0),
                                spec.get("decay_power", 1.0),
                                harmonics=spec.get("harmonics"), sweep=spec.get("sweep"),
                                vibrato=spec.get("vibrato"), tau_ms=spec.get("tau_ms"))
            if spec.get("filter") is not None:
                samples = self.normalize(self.apply_filter(samples, spec["filter"]))
        if spec.get("lfo") is not None:
            rate, depth = spec["lfo"]
            samples = self.lfo(samples, rate, depth)
        if amp != 1.0 and not fold:
            samples = [v * amp for v in samples]
        return samples

    @staticmethod
    def _pitched(spec, pitch):
        """Afrit lags með tóntíðnum (f0, f1) og síutíðnum × pitch; yfirtónar fylgja
        (k × tíðni); LFO, vibrato-hraði og lengdir óbreytt."""
        out = dict(spec)
        if "f0" in out:
            out["f0"] = out["f0"] * pitch
        if out.get("f1") is not None:
            out["f1"] = out["f1"] * pitch
        filt = out.get("filter")
        if filt is not None:
            out["filter"] = (filt[0],) + tuple(f * pitch for f in filt[1:])
        return out

    def render(self, recipe, pitch=1.0, seed=None):
        """Uppskrift {"seconds", "vol", "layers"[, "echo", "seed", "ceiling"]} → array('h')
        af lengd int(sample_rate × seconds). Hver uppskrift byrjar með fersku
        random.Random(fræ), svo hljóðið er óháð röðinni sem hljóðin eru búin til í; fræ =
        seed, annars "seed" uppskriftarinnar, annars fræ Synth (sjálfgefið DEFAULT_SEED).
        Lag með "count" og "every" er sett count sinnum, á every s fresti frá "at". pitch
        margfaldar tón- og síutíðnir; lengdin breytist ekki."""
        if seed is None:
            seed = recipe.get("seed", self.seed)
        self.rng = random.Random(seed)
        total = recipe["seconds"]
        placed = []
        for spec in recipe["layers"]:
            if pitch != 1.0:
                spec = self._pitched(spec, pitch)
            samples = self.layer(spec, total)
            at = spec.get("at", 0.0)
            every = spec.get("every", 0.0)
            for k in range(int(spec.get("count", 1))):
                placed.append((at + k * every, samples))
        acc = self._sum(placed, length=self.length(total))
        echo = recipe.get("echo")
        if echo is not None:
            acc = self.echo(acc, *echo)
        return self.to_int16(acc, recipe["vol"], recipe.get("ceiling", 1.0))
