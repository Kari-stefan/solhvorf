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
from operator import add, mul, sub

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
PERIODIC_MIN = 4096                 # V45: to_int16 leitar ekki að endurtekningu í styttri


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
            return [r() * 2.0 - 1.0 for _ in repeat(None, n)]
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

    def _sine_harmonics_fast(self, f0, n, harm, scale=1.0, acc=None, gain=None, amp=None):
        """scale × sínus með föstum tíðni og yfirtónum k ≤ FAST_HARMONIC_MAX:
        Σ s_k sin(k x + 2π φ_k) = sin x · P(cos x) + R(cos x) (Chebyshev-margliður),
        sin x og cos x úr snúningi í tvinntölum (eitt accumulate).

        Hraðleið `render` (sömu tölur og bylgja → `_post` → `_sum`, í einni umferð):
        gain (LFO-styrkur á sýni) og amp margfalda gildið í þeirri röð ((y × g) × amp);
        acc: gildið lagt við acc (acc + …) og skilað jafnlangt acc (n ≥ len(acc))."""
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
        if acc is not None:
            n = len(acc)
        zs = accumulate(repeat(rot, n - 1), mul, initial=complex(1.0, 0.0))
        if gain is None and acc is None:
            return [z.imag * (p0 + (c := z.real) * (p1 + c * (p2 + c * p3)))
                    + (r0 + c * (r1 + c * (r2 + c * (r3 + c * r4)))) for z in zs]
        if gain is None:
            return [x + (z.imag * (p0 + (c := z.real) * (p1 + c * (p2 + c * p3)))
                         + (r0 + c * (r1 + c * (r2 + c * (r3 + c * r4)))))
                    for z, x in zip(zs, acc)]
        if acc is None:
            if amp is None:
                return [(z.imag * (p0 + (c := z.real) * (p1 + c * (p2 + c * p3)))
                         + (r0 + c * (r1 + c * (r2 + c * (r3 + c * r4))))) * m
                        for z, m in zip(zs, gain)]
            return [(z.imag * (p0 + (c := z.real) * (p1 + c * (p2 + c * p3)))
                     + (r0 + c * (r1 + c * (r2 + c * (r3 + c * r4))))) * m * amp
                    for z, m in zip(zs, gain)]
        if amp is None:
            return [x + (z.imag * (p0 + (c := z.real) * (p1 + c * (p2 + c * p3)))
                         + (r0 + c * (r1 + c * (r2 + c * (r3 + c * r4))))) * m
                    for z, m, x in zip(zs, gain, acc)]
        return [x + (z.imag * (p0 + (c := z.real) * (p1 + c * (p2 + c * p3)))
                     + (r0 + c * (r1 + c * (r2 + c * (r3 + c * r4))))) * m * amp
                for z, m, x in zip(zs, gain, acc)]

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
        if kind == "sine" and harm:
            # sama og almenna leiðin að neðan, bylgjuformið reiknað inni í summunni (ein
            # umferð á yfirtón í stað þriggja): sin(2π q) + s sin(2π (q k + φ)) + …, og
            # scale í síðustu umferðinni ((… + s h) × scale)
            sin = math.sin
            last = len(harm) - 1
            out = ph
            for j, (k, s, phase) in enumerate(harm):
                if j == 0 and j == last and scale != 1.0:
                    out = [(sin(TWO_PI * q) + s * sin(TWO_PI * (q * k + phase))) * scale
                           for q in ph]
                elif j == 0:
                    out = [sin(TWO_PI * q) + s * sin(TWO_PI * (q * k + phase)) for q in ph]
                elif j == last and scale != 1.0:
                    out = [(o + s * sin(TWO_PI * (q * k + phase))) * scale
                           for o, q in zip(out, ph)]
                else:
                    out = [o + s * sin(TWO_PI * (q * k + phase)) for o, q in zip(out, ph)]
            return out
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
        # sama umslag á mörgum lögum sömu uppskriftar reiknast einu sinni (í þessum Synth;
        # listinn er aðeins lesinn)
        key = (n, attack_ms, decay, release_ms, decay_power, tau_ms)
        cache = self.__dict__.setdefault("_env_cache", {})
        env = cache.get(key)
        if env is None:
            env = self.envelope(n, attack_ms, decay, release_ms, decay_power, tau_ms)
            cache[key] = env
        return [v * e * volume for v, e in zip(raw, env)]

    def loop_noise(self, seconds, filt=None):
        """Noise sem lýkur samskeytalaust: síað noise af lengd n + K þar sem
        lokin (n … n + K) eru krossdofnuð inn í byrjunina."""
        n = self.length(seconds)
        k = min(n, self.length(LOOP_XFADE_S))
        r = self.rng.random
        raw = [r() * 2.0 - 1.0 for _ in repeat(None, n + k)]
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
        # V45: listasmíð með := í stað for-lykkju með append (sömu aðgerðir, sama röð:
        # y = y + a × (x − y))
        y = 0.0
        if coeffs is None:
            return [y := y + a * (x - y) for x in samples]
        return [y := y + c * (x - y) for c, x in zip(coeffs, samples)]

    def highpass(self, samples, cutoff_hz, cutoff_end=None):
        """Einpóla high-pass: x − lowpass(x)."""
        low = self.lowpass(samples, cutoff_hz, cutoff_end)
        return list(map(sub, samples, low))                # V45: x − y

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
        top = max(map(abs, samples), default=0.0)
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
        return self._sum_placed(placed, length)

    def _sum_placed(self, placed, length):
        """[(offset í sýnum, listi), …] lagt saman í lengd `length`. Í stað lista má vera
        fall f(acc) → acc + lag (acc None: lagið eitt), fyrir lag sem nær yfir alla
        lengdina (`render`, `_fused_layer`)."""
        # Hraðar, sömu sýni: fyrsta lagið fer beint í núllin (0,0 + b = b, nema formerki
        # núlls, sem breytir engu sýni í to_int16), og samliggjandi lög sem ná yfir alla
        # lengdina eru lögð saman í einni umferð í sömu röð ((acc + a) + b …).
        acc = None
        full = []
        for o, s in placed:
            if callable(s):
                acc = s(self._add_full(acc, full, length))
                full = []
                continue
            if o >= length or not s:
                continue
            if o == 0 and len(s) >= length:
                full.append(s)
                continue
            acc = self._add_full(acc, full, length)
            full = []
            end = min(length, o + len(s))
            if acc is None:
                acc = [0.0] * length
                acc[o:end] = s[:end - o]
            else:
                acc[o:end] = list(map(add, acc[o:end], s))     # V45: a + b
        acc = self._add_full(acc, full, length)
        return [0.0] * length if acc is None else acc

    @staticmethod
    def _add_full(acc, full, length):
        """acc + full[0] + full[1] + … (vinstri til hægri), hvert lag ≥ length; acc None:
        ekkert lagt saman enn (núll)."""
        i = 0
        if acc is None:
            if not full:
                return None
            acc = full[0][:length]
            i = 1
        while i < len(full):
            rest = full[i:i + 3]
            i += 3
            if len(rest) == 1:
                acc = list(map(add, acc, rest[0]))             # V45: a + b
            elif len(rest) == 2:
                acc = [a + b + c for a, b, c in zip(acc, *rest)]
            else:
                acc = [a + b + c + d for a, b, c, d in zip(acc, *rest)]
        return acc

    @staticmethod
    def to_int16(acc, volume=1.0, ceiling=1.0):
        """acc × volume × clip → array('h'), mjúkt klemmt (soft_clip) við ± ceiling ×
        AUDIO["clip"] (ceiling 1,0: klemma mix). Merki sem fer hvergi yfir SOFT_KNEE ×
        ceiling × clip fær sömu sýni og hörð klemma."""
        # v3 · V45 (smíðatími): sé acc tvær eins helmingar (lykkja úr grunni sem er
        # endurtekinn, t.d. count/every), er hvert sýni hreint fall af gildi sínu, svo
        # helmingurinn er umbreyttur einu sinni og tvöfaldaður: sömu sýni, bæti fyrir bæti.
        n = len(acc)
        if n >= 2 * PERIODIC_MIN and not n % 2:
            h = n // 2
            if acc[0] == acc[h] and acc[h - 1] == acc[n - 1] and acc[:h] == acc[h:]:
                half = Synth.to_int16(acc[:h], volume, ceiling)
                return half + half
        clip = AUDIO["clip"]
        k = volume * clip
        top = clip * float(ceiling)
        knee = SOFT_KNEE * top
        # hraðleið: |x × k| = |x| × |k| og margföldun er einhalla, svo ef hæsta |x| × |k|
        # er ≤ hnénu fer ekkert sýni yfir það (sömu sýni og lykkjan að neðan);
        # hæsta |x| = max(max x, −min x). V45: int(x × k) í map (k × x = x × k, sama tala)
        if not acc or max(max(acc), -min(acc)) * abs(k) <= knee:
            return array("h", map(int, map(float(k).__mul__, acc)))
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
        # Hraðar (sama reikniröð á hverju sýni, sömu sýni): lag án síu og LFO fær amp
        # líka beint í bylgjuna ((v × e) × amp eins og áður), og normalize → LFO → amp
        # eru reiknuð í einni umferð (`_post`).
        lfo = spec.get("lfo")
        fold = spec.get("filter") is None and lfo is None and not spec.get("loop")
        if spec.get("loop") and kind == "noise":
            samples = self.loop_noise(seconds, spec.get("filter"))
            return self._post(samples, True, lfo, amp)
        else:
            samples = self.wave(kind, spec.get("f0", 0.0), spec.get("f1"), seconds,
                                amp if fold else 1.0, spec.get("attack_ms", 5),
                                spec.get("decay", True), spec.get("release_ms", 0),
                                spec.get("decay_power", 1.0),
                                harmonics=spec.get("harmonics"), sweep=spec.get("sweep"),
                                vibrato=spec.get("vibrato"), tau_ms=spec.get("tau_ms"))
            if spec.get("filter") is not None:
                samples = self.apply_filter(samples, spec["filter"])
                return self._post(samples, True, lfo, amp)
        if fold:
            return samples
        return self._post(samples, False, lfo, amp)

    def _lfo_gain(self, n, rate_hz, depth):
        """Styrkur LFO sýnis i (sama og í `lfo`): 1 − h + h cos(w i); geymt í þessum
        Synth (sama LFO á mörgum lögum sömu uppskriftar reiknast einu sinni)."""
        key = (n, rate_hz, depth)
        cache = self.__dict__.setdefault("_lfo_cache", {})
        g = cache.get(key)
        if g is None:
            w = TWO_PI * rate_hz / self.sample_rate
            cos = math.cos
            h = 0.5 * depth
            g = [1.0 - h + h * cos(w * i) for i in range(n)]
            cache[key] = g
        return g

    def _post(self, samples, norm, lfo, amp):
        """normalize (ef norm) → lfo (rate, depth) → × amp (ef ≠ 1) í einni umferð, með
        sömu reikniröð á hverju sýni: ((v × k) × g) × amp."""
        k = None
        if norm:
            top = max(max(samples), -min(samples)) if samples else 0.0
            if top > 0.0:
                k = 1.0 / top
        g = self._lfo_gain(len(samples), *lfo) if lfo is not None else None
        a = amp if amp != 1.0 else None
        if g is None:
            if k is None:
                return samples if a is None else [v * a for v in samples]
            return [v * k for v in samples] if a is None else [v * k * a for v in samples]
        if k is None:
            if a is None:
                return [v * m for v, m in zip(samples, g)]
            return [v * m * a for v, m in zip(samples, g)]
        if a is None:
            return [v * k * m for v, m in zip(samples, g)]
        return [v * k * m * a for v, m in zip(samples, g)]

    def _fused_layer(self, spec, seconds_total, length):
        """Hraðleið `render`: sínuslag með yfirtónum á hraðleið `_sine_harmonics_fast`,
        án umslags, síu og lykkju, sett einu sinni við 0 s og nær yfir alla lengdina
        (drónin). Skilar falli f(acc) sem reiknar bylgju → LFO → amp → acc + lag í einni
        umferð (sömu tölur og `layer` + `_sum`), annars None."""
        if (spec["kind"] != "sine" or not spec.get("harmonics") or spec.get("loop")
                or spec.get("filter") is not None or spec.get("vibrato") is not None
                or spec.get("decay", True) or spec.get("attack_ms", 5) > 0
                or spec.get("release_ms", 0) > 0 or int(spec.get("count", 1)) != 1
                or int(round(spec.get("at", 0.0) * self.sample_rate)) != 0):
            return None
        f0, f1 = spec.get("f0", 0.0), spec.get("f1")
        if f1 is not None and f1 != f0:
            return None
        n = self.length(spec.get("seconds", seconds_total))
        if n == 0 or n < length or length == 0:
            return None
        harm = self._harmonic_list(f0, f1, spec["harmonics"])
        if not (harm and max(k for k, _s, _p in harm) <= FAST_HARMONIC_MAX
                and all(float(k).is_integer() and k >= 1 for k, _s, _p in harm)):
            return None
        harm = [(int(k), s, p) for k, s, p in harm]
        amp = spec.get("amp", 1.0)
        lfo = spec.get("lfo")
        if lfo is None:                       # fold: amp í stuðlunum (eins og `layer`)
            scale, gain, post = amp, None, None
        else:                                 # bylgja (scale 1) → _post: × g × amp
            scale, gain = 1.0, self._lfo_gain(n, *lfo)
            post = amp if amp != 1.0 else None

        def fused(acc):
            if acc is None:
                return self._sine_harmonics_fast(f0, length, harm, scale, None, gain, post)
            return self._sine_harmonics_fast(f0, n, harm, scale, acc, gain, post)
        return fused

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
        length = self.length(total)
        sr = self.sample_rate
        for spec in recipe["layers"]:
            if pitch != 1.0:
                spec = self._pitched(spec, pitch)
            fused = self._fused_layer(spec, total, length)
            if fused is not None:
                placed.append((0, fused))
                continue
            samples = self.layer(spec, total)
            at = spec.get("at", 0.0)
            every = spec.get("every", 0.0)
            for k in range(int(spec.get("count", 1))):
                placed.append((int(round((at + k * every) * sr)), samples))
        acc = self._sum_placed(placed, length)
        echo = recipe.get("echo")
        if echo is not None:
            acc = self.echo(acc, *echo)
        return self.to_int16(acc, recipe["vol"], recipe.get("ceiling", 1.0))
