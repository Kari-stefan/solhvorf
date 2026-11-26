"""Synth: reiknar hljóðsýni í hreinu Python (kafli 17, „Byggingareiningar í Synth“).

Aðeins staðalsafnið (array, math, random): engin pygame og ekkert numpy. Sýnin
eru fleytitölur á bilinu −1 … +1 þar til `mix()` margfaldar þau með vol og
AUDIO["clip"] og skilar array('h').

Hraði: hvert bylgjuform er reiknað með einni list comprehension yfir allt
hljóðið; aðeins einpóla síurnar þurfa sýni-fyrir-sýni lykkju.
"""

import math
import random
from array import array

from ..config import AUDIO

TWO_PI = 2.0 * math.pi
MS_PER_S = 1000.0
DEFAULT_SEED = 1234                 # kafli 17: random.Random(1234)
LOOP_XFADE_S = 0.25                 # samskeytalaust noise í lykkjum: krossdofnun í lokin
KINDS = ("sine", "square", "saw", "triangle", "noise")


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

    def envelope(self, n, attack_ms=5, decay=True, release_ms=0, decay_power=1.0):
        """Attack línulegt inn, decay línulegt (eða í veldinu decay_power) niður í 0
        yfir lengdina, release línulegt út í lokin."""
        if n <= 0:
            return []
        if decay and n > 1:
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
             release_ms=0, decay_power=1.0):
        """Bylgja af lengd int(sample_rate × seconds), gildi á bilinu −volume … +volume."""
        n = self.length(seconds)
        if n == 0:
            return []
        raw = self._raw(kind, f0, f1, n)
        if not decay and attack_ms <= 0 and release_ms <= 0:
            if volume == 1.0:
                return raw
            return [v * volume for v in raw]
        env = self.envelope(n, attack_ms, decay, release_ms, decay_power)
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

    # ── Blöndun ───────────────────────────────────
    def mix(self, layers, volume=1.0, length=None):
        """Lög lögð saman (hvert lag: listi eða (offset_s, listi)), × volume × clip,
        klemmt við ± AUDIO["clip"]; skilar array('h') af lengd `length` (sjálfgefið:
        lengsta lagið)."""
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
        clip = AUDIO["clip"]
        k = volume * clip
        lo = -clip
        return array("h", [clip if v > clip else (lo if v < lo else int(v))
                           for v in (x * k for x in acc)])

    # ── Uppskriftir (sounds.py) ───────────────────
    def layer(self, spec, seconds_total):
        """Eitt lag uppskriftar → fleytitölulisti."""
        kind = spec["kind"]
        seconds = spec.get("seconds", seconds_total)
        if spec.get("loop") and kind == "noise":
            samples = self.loop_noise(seconds, spec.get("filter"))
            samples = self.normalize(samples)
            env = None
        else:
            samples = self.wave(kind, spec.get("f0", 0.0), spec.get("f1"), seconds,
                                1.0, spec.get("attack_ms", 5), spec.get("decay", True),
                                spec.get("release_ms", 0), spec.get("decay_power", 1.0))
            if spec.get("filter") is not None:
                samples = self.normalize(self.apply_filter(samples, spec["filter"]))
        if spec.get("lfo") is not None:
            rate, depth = spec["lfo"]
            samples = self.lfo(samples, rate, depth)
        amp = spec.get("amp", 1.0)
        if amp != 1.0:
            samples = [v * amp for v in samples]
        return samples

    def render(self, recipe):
        """Uppskrift {"seconds", "vol", "layers"} → array('h') af lengd
        int(sample_rate × seconds). Hver uppskrift byrjar með fersku
        random.Random(seed), svo hljóðið er óháð röðinni sem hljóðin eru búin til í.
        Lag með "count" og "every" er sett count sinnum, á every s fresti frá "at"."""
        self.rng = random.Random(self.seed)
        total = recipe["seconds"]
        placed = []
        for spec in recipe["layers"]:
            samples = self.layer(spec, total)
            at = spec.get("at", 0.0)
            every = spec.get("every", 0.0)
            for k in range(int(spec.get("count", 1))):
                placed.append((at + k * every, samples))
        return self.mix(placed, recipe["vol"], length=self.length(total))
