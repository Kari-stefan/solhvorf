"""Tónlist (v3 · V15): MusicBuilder smíðar lögin í litlum skrefum, MusicPlayer spilar þau.

Lögin (`music_tracks.TRACKS`) eru smíðuð í hreinu Python úr hljóðfærunum í
`music_instruments.py`, aldrei við ræsingu (`BootState` og `sounds.build_all()` vita
ekki af þeim) heldur í bakgrunni leiksins: `MusicPlayer.update` tekur mest
BUILD_MS_PER_FRAME ms á ramma (BUILD_MS_WAITING meðan beðið er eftir laginu sem á að
hljóma og ekkert lag hljómar, t.d. aðalvalmynd við ræsingu). Engin þráðavinnsla og
engin slembiröð leiksins. Röðin er BUILD_ORDER frá fyrsta `update`; mest MAX_LOADED lög
í minni.

Hver stofn er eitt `pygame.mixer.Sound` (ekki í `AudioManager.sounds`) á eigin rás
(STEM_CHANNELS = 2–5), `loops=-1`; allir stofnar lags eru ræstir í sama `update` þegar
allt lagið er tilbúið, svo þeir eru sýnisamstilltir (lengdirnar deila lengd lagsins).
Stofnar fara ALDREI gegnum `AudioManager.play`.

Ástand (STATE_GAINS): styrkur hvers stofns eltir markgildi línulega (FADE_S fyrir fullt
bil, END_FADE_S í `lok`). Yfirlögin `lagt` (lýsi < LAMP["low_oil"]) og `myrkur`
(lýsi 0) gilda í `konnun` og `bardagi`. Á lögum svæða (BIOME_TRACKS) spilar önnur hver
umferð lykkjunnar `lag` á 0. Skipt um lag: það gamla dofnar út á SWITCH_FADE_S og
stöðvast, svo ræsist það nýja og dofnar inn á SWITCH_FADE_S, svo aldrei eru fleiri en 4
stofnar í gangi. Lag sem er ekki til (t.d. `is` fram að V30) þagnar: aðeins drónið.

Þessi eining flytur ekki inn pygame við innflutning (`dump.py` notar smíðina og
blöndurnar án pygame); MusicPlayer flytur það inn þegar hann spilar.
"""

import math
import time
from array import array

from ..config import AUDIO, FIXED_DT, LAMP
from . import policy, sounds
from .music_instruments import (BORDUN, TROMMA, bergmal_steps, bordun_steps,
                                clear_cache, drum_steps, place_steps, render_steps,
                                to_pcm_steps, zeros)
from .music_tracks import (TRACKS, bar_samples, note_midi, stem_names, stem_samples,
                           step_samples, track_samples, track_seconds)

SR = AUDIO["sample_rate"]
MS_PER_S = 1000.0
GAIN_EPS = 1e-9

STEM_CHANNELS = policy.STEM_CHANNELS          # (2, 3, 4, 5)
BUILD_MS_PER_FRAME = 2.0
BUILD_MS_WAITING = 6.0
STEP_EST_MS = 0.25                            # fyrsta mat á lengd smíðaskrefs
STEP_EST_ALPHA = 0.3                          # vægi síðasta skrefs í matinu
STEP_EST_CAP = 0.5                            # matið mest helmingur af ramma-budget
MAX_LOADED = 3
BUILD_ORDER = ("valmynd", "hraun")
BIOME_TRACKS = {1: "hraun", 2: "is", 3: "hellir"}
BOSS_TRACKS = {}                              # V30
TRACK_FALLBACK = {"badstofa": ("valmynd", "hvild")}   # V30 tekur út
AREA_TRACKS = frozenset(BIOME_TRACKS.values())

# Ástönd: markgildi hvers stofns (stofn sem lagið hefur ekki er sleppt)
VALMYND, HVILD, KONNUN, BARDAGI, LOK = "valmynd", "hvild", "konnun", "bardagi", "lok"
LAGT, MYRKUR = "lagt", "myrkur"               # yfirlög
STATE_GAINS = {
    VALMYND: {"bordun": 1.0, "lag": 1.0, "tvisongur": 1.0},
    HVILD: {"bordun": 1.0, "lag": 0.5, "tvisongur": 0.0},
    KONNUN: {"bordun": 1.0, "lag": 0.7, "tvisongur": 0.0, "slagverk": 0.0},
    BARDAGI: {"bordun": 1.0, "lag": 1.0, "tvisongur": 0.6, "slagverk": 1.0},
    LOK: {},
}
OVERLAY_STATES = frozenset((KONNUN, BARDAGI))  # þar sem lagt og myrkur gilda
LAGT_BORDUN = 1.0
LAGT_LAG_MAX = 0.25
LAGT_TVISONGUR = 0.0                          # slagverk óbreytt
MYRKUR_GAINS = {"bordun": 0.6}                # allt annað 0
START_STATE = {"valmynd": VALMYND}            # annars KONNUN
FADE_S = 1.5
END_FADE_S = 1.0
SWITCH_FADE_S = 0.75
PAUSE_GAIN = 0.4
ALT_STEM = "lag"                              # önnur hver umferð á 0 (lög svæða)
ALT_FADE_OUT_S = 0.25                         # í lok umferðar sem spilar lag
ALT_FADE_IN_S = 0.05                          # í lok umferðar sem þegir
# Ástönd hvers lags í --audio-dump og prófunum: (grunnástand, lagt, myrkur)
STATE_MIX = {
    VALMYND: (VALMYND, False, False), HVILD: (HVILD, False, False),
    KONNUN: (KONNUN, False, False), BARDAGI: (BARDAGI, False, False),
    LAGT: (BARDAGI, True, False), MYRKUR: (BARDAGI, False, True),
}
TRACK_STATES = {"valmynd": (VALMYND, HVILD)}  # annars lög svæða:
AREA_STATES = (KONNUN, BARDAGI, LAGT, MYRKUR)


# ── Hjálparföll ─────────────────────────────────
def resolve(track_id):
    """(lag, þvingað ástand eða None) eftir TRACK_FALLBACK."""
    if track_id in TRACK_FALLBACK:
        return TRACK_FALLBACK[track_id]
    return track_id, None


def start_state(track_id):
    return START_STATE.get(track_id, KONNUN)


def track_states(track_id):
    return TRACK_STATES.get(track_id, AREA_STATES)


def track_drone_id(track_id):
    """Drón hæðarinnar sem lagið hljómar á (sounds.DRONES), eða None (valmynd)."""
    for index, tid in BIOME_TRACKS.items():
        if tid == track_id:
            return sounds.DRONES.get(index)
    return None


def stem_gains(track_id, base, low=False, dark=False):
    """Markgildi hvers stofns lagsins í grunnástandi `base` með yfirlögunum."""
    names = stem_names(track_id)
    if base == LOK or base not in STATE_GAINS:
        return {n: 0.0 for n in names}
    table = STATE_GAINS[base]
    gains = {n: float(table.get(n, 0.0)) for n in names}
    if base in OVERLAY_STATES:
        if dark:
            gains = {n: float(MYRKUR_GAINS.get(n, 0.0)) for n in names}
        elif low:
            if "bordun" in gains:
                gains["bordun"] = LAGT_BORDUN
            if "lag" in gains:
                gains["lag"] = min(gains["lag"], LAGT_LAG_MAX)
            if "tvisongur" in gains:
                gains["tvisongur"] = LAGT_TVISONGUR
    return gains


def state_gains(track_id, state):
    """Markgildi fyrir nafn ástands í STATE_MIX (líka `lagt` og `myrkur`)."""
    base, low, dark = STATE_MIX[state]
    return stem_gains(track_id, base, low, dark)


# ── Smíði ───────────────────────────────────────
def _stem_steps(track_id, name):
    spec = TRACKS[track_id]["stems"][name]
    n = stem_samples(track_id, name)
    inst = spec["inst"]
    if inst == BORDUN:
        acc = yield from bordun_steps(n / SR, spec["midis"])
    else:
        acc = zeros(n)
        bar_n = bar_samples(track_id)
        step_n = step_samples(track_id)
        for b, bar in enumerate(spec["bars"]):
            for note in bar:
                offset = b * bar_n + int(round(note[0] * step_n))
                if inst == TROMMA:
                    samples = yield from drum_steps(note[1])
                else:
                    seconds = note[2] * step_n / SR
                    samples = yield from render_steps(
                        inst, note_midi(track_id, name, note), seconds)
                yield from place_steps(acc, samples, offset)
                yield                                   # eftir hverja nótu
    echo = spec.get("echo")
    if echo:
        acc = yield from bergmal_steps(acc, *echo)
    pcm = yield from to_pcm_steps(acc, spec["vol"])
    return pcm


class MusicBuilder:
    """Smíðar eitt lag í skrefum: `step()` (True þegar búið) eða sem iterator.

    Skilar sér eftir hverja nótu og eftir hverja CHUNK sýna sneið í bordún, bergmáli og
    umbreytingu í array('h'). `pcm` = {stofn: array('h')}; sé `make_sound` gefið
    (fall array('h') → hlutur, t.d. pygame.mixer.Sound) er `sounds` = {stofn: hlutur},
    hvert í eigin skrefi. Skyndiminni nótna er tæmt í lokin."""

    def __init__(self, track_id, make_sound=None):
        if track_id not in TRACKS:
            raise KeyError(track_id)
        self.track_id = track_id
        self.make_sound = make_sound
        self.pcm = {}
        self.sounds = {}
        self.steps = 0
        self.done = False
        self._gen = self._run()

    def _run(self):
        for name in stem_names(self.track_id):
            pcm = yield from _stem_steps(self.track_id, name)
            self.pcm[name] = pcm
            yield
            if self.make_sound is not None:
                self.sounds[name] = self.make_sound(pcm)
                yield
        clear_cache()

    def step(self):
        if self.done:
            return True
        try:
            next(self._gen)
        except StopIteration:
            self.done = True
        self.steps += 1
        return self.done

    def __iter__(self):
        return self

    def __next__(self):
        if self.done or self.step():
            raise StopIteration
        return self.steps

    def run(self):
        while not self.step():
            pass
        return self.pcm


_built = {}


def build_track(track_id, cache=True):
    """{stofn: array('h')} lagsins strax (dump og próf); í skyndiminni (mest MAX_LOADED
    lög) nema cache=False."""
    if cache and track_id in _built:
        return _built[track_id]
    pcm = MusicBuilder(track_id).run()
    if cache:
        _built[track_id] = pcm
        while len(_built) > MAX_LOADED:
            del _built[next(iter(_built))]
    return pcm


def clear_built():
    _built.clear()


# ── Blöndur (dump og próf) ──────────────────────
def _tiled(samples, n):
    ls = len(samples)
    if ls == n:
        return samples
    return (samples * (n // ls + 1))[:n]


def mix(track_id, gains, pcm=None, drone=None, music=1.0):
    """Blanda yfir eina lengd lagsins (óklemmd, 16 bita kvarði): hver stofn × gain ×
    music, drone (sýni, lykkjuð) × music. Engin önnur hver umferð (fyrsta umferðin)."""
    pcm = build_track(track_id) if pcm is None else pcm
    n = track_samples(track_id)
    acc = [0.0] * n
    for name, g in gains.items():
        g = float(g) * float(music)
        if g <= 0.0 or name not in pcm:
            continue
        s = _tiled(pcm[name], n)
        acc = [a + b * g for a, b in zip(acc, s)]
    if drone is not None and len(drone):
        s = _tiled(drone, n)
        g = float(music)
        acc = [a + b * g for a, b in zip(acc, s)]
    return acc


def state_mix(track_id, state, pcm=None, drone="floor", music=1.0):
    """Blanda ástandsins `state` (STATE_MIX). drone="floor": drón hæðarinnar
    (sounds.build), None: ekkert drón, annars sýni."""
    if isinstance(drone, str):
        did = track_drone_id(track_id)
        drone = sounds.build(did) if did is not None else None
    return mix(track_id, state_gains(track_id, state), pcm=pcm, drone=drone, music=music)


def to_int16(samples):
    """Klemmt við int16 (eins og SDL leggur rásir saman)."""
    lo, hi = -32768, 32767
    return array("h", [hi if v > hi else (lo if v < lo else int(v)) for v in samples])


# ── Mælingar (dump og próf) ─────────────────────
SEAM_WINDOW = 64                      # sýni hvorum megin samskeytanna
SEAM_MAX = 0.05                       # samskeyti < 5% af toppi
ABOVE_300_MIN = 0.30                  # hver stofn nema bordún
BASS_STEMS = frozenset({"bordun"})
INT16_MAX = 32767
FS = 32768.0


def seam_jump(samples, window=SEAM_WINDOW):
    """Stökk í samskeytum lykkjunnar (síðasta sýni → fyrsta) umfram stærsta skref milli
    sýna í `window` sýnum hvorum megin, sem hlutfall af toppi. 0 = lykkjan er
    samfelld (bylgjan heldur áfram yfir samskeytin eins og annars staðar).

    `analysis.measure(loop=True)["seam_rel"]` (|s[0] − s[−1]| / toppur) er líka skráð,
    en það mælir halla bylgjunnar þar sem nóta hljómar yfir samskeytin, ekki brot."""
    n = len(samples)
    if n < 2 * window + 2:
        window = max(1, n // 2 - 1)
    peak = max((abs(v) for v in samples), default=0)
    if not peak:
        return 0.0
    jump = abs(samples[0] - samples[-1])
    near = 0
    for i in range(-window - 1, window):
        if i == -1:
            continue
        a, b = samples[i % n], samples[(i + 1) % n]
        d = abs(b - a)
        if d > near:
            near = d
    return max(0.0, jump - near) / peak


def stem_checks(name, m, seam):
    """Það sem fellur fyrir stofn (tómur listi = í lagi): klemmd sýni, ≥ 30% orku yfir
    300 Hz (nema bordún) og samskeyti < 5%. m = analysis.measure(stofn, loop=True)."""
    out = []
    if m["clipped"]:
        out.append(f"klipping {m['clipped']} sýni")
    if name not in BASS_STEMS and m["above_300"] < ABOVE_300_MIN:
        out.append(f"yfir 300 Hz {m['above_300'] * 100:.0f}%")
    if seam >= SEAM_MAX:
        out.append(f"samskeyti {seam * 100:.1f}%")
    return out


def mix_checks(peak):
    """Blanda með drón hæðarinnar á music × master = 1: toppur < 0 dBFS."""
    if peak > INT16_MAX:
        return [f"toppur {20.0 * math.log10(peak / FS):+.1f} dBFS"]
    return []


# ── Spilari ─────────────────────────────────────
def _pygame():
    import pygame
    return pygame


class MusicPlayer:
    """Spilar lögin á rásum STEM_CHANNELS fyrir AudioManager (aðeins virkt hljóð)."""

    def __init__(self, audio):
        self.audio = audio
        self.loaded = {}              # id → {stofn: Sound}; röð = síðast notað aftast
        self.queue = list(BUILD_ORDER)
        self.builder = None
        self.want = None              # lagið sem á að hljóma (eftir TRACK_FALLBACK)
        self.base_state = None
        self.low = False              # yfirlagið lagt
        self.dark = False             # yfirlagið myrkur
        self.playing = None           # lagið sem er á rásunum
        self.channels = {}            # stofn → Channel
        self.gains = {}               # stofn → núverandi styrkur ástands
        self.switch_gain = 0.0        # dofnun við skipti
        self.pos_s = 0.0              # staða í lykkjunni frá ræsingu (klukka AudioManager)
        self.credit_ms = 0.0
        self._step_est_ms = STEP_EST_MS
        self._len_s = 0.0
        self.starts = 0               # hve oft lag var ræst (próf: ekki endurræst)
        self.restarts = 0             # stofnar ræstir aftur af því rás þagnaði
        self.build_ms = 0.0           # samanlagður smíðatími (ms)
        self.build_frames = 0         # rammar sem smíðuðu eitthvað
        self.build_max_ms = 0.0       # lengsti smíðatími í einum ramma
        self.built = []               # lög í þeirri röð sem þau urðu tilbúin
        self.ready_ms = {}            # id → klukka AudioManager þegar lagið varð tilbúið
        self.updates = 0
        self.start_updates = {}       # id → númer update sem ræsti lagið síðast

    # ── Lög og ástand ─────────────────────────────
    @property
    def state(self):
        """Ástandið eins og það heyrist: myrkur / lagt (yfirlög) eða grunnástandið."""
        base = self.base_state
        if base in OVERLAY_STATES:
            if self.dark:
                return MYRKUR
            if self.low:
                return LAGT
        return base

    def set_track(self, track_id):
        actual, forced = resolve(track_id)
        if actual != self.want:
            self.want = actual
            self.low = self.dark = False
            self._queue_build(actual)
        self.base_state = (forced or start_state(actual)) if actual is not None else None

    def set_state(self, base):
        """Grunnástand lags svæðis (konnun, bardagi, lok); annars ekkert."""
        if self.want in AREA_TRACKS and base in STATE_GAINS:
            self.base_state = base

    def set_low(self, on):
        self.low = bool(on)

    def set_dark(self, on):
        self.dark = bool(on)

    def clear_overlays(self):
        self.low = self.dark = False

    # ── Smíði ─────────────────────────────────────
    def _queue_build(self, track_id):
        if track_id not in TRACKS or track_id in self.loaded or track_id in self.queue:
            return
        if self.builder is not None and self.builder.track_id == track_id:
            return
        self.queue.insert(0, track_id)

    def _next_builder(self):
        while self.queue:
            tid = self.queue.pop(0)
            if tid in TRACKS and tid not in self.loaded:
                self.builder = MusicBuilder(tid, make_sound=self._make_sound)
                return True
        return False

    def _make_sound(self, pcm):
        return _pygame().mixer.Sound(buffer=pcm)

    def waiting(self):
        """True meðan ekkert lag hljómar og beðið er eftir lagi sem á að hljóma."""
        if self.playing is not None:
            return False
        w = self.want
        return w is None or (w in TRACKS and w not in self.loaded)

    def building(self):
        return self.builder is not None or any(
            t in TRACKS and t not in self.loaded for t in self.queue)

    def _finish_build(self):
        b = self.builder
        self.builder = None
        self.loaded[b.track_id] = dict(b.sounds)
        self.built.append(b.track_id)
        self.ready_ms[b.track_id] = getattr(self.audio, "clock_ms", 0.0)
        while len(self.loaded) > MAX_LOADED:
            victim = next((t for t in self.loaded if t not in (self.want, self.playing)),
                          None)
            if victim is None:
                break
            del self.loaded[victim]

    def _build(self, dt):
        if self.builder is None and not self._next_builder():
            self.credit_ms = 0.0
            return 0.0
        cap = BUILD_MS_WAITING if self.waiting() else BUILD_MS_PER_FRAME
        self.credit_ms = min(cap, self.credit_ms + cap * dt / FIXED_DT)
        est = min(self._step_est_ms, cap * STEP_EST_CAP)
        if self.credit_ms < est:
            return 0.0
        perf = time.perf_counter
        t0 = perf()
        spent = 0.0
        while self.builder is not None and spent + est <= self.credit_ms:
            s0 = perf()
            done = self.builder.step()
            step_ms = (perf() - s0) * MS_PER_S
            self._step_est_ms += STEP_EST_ALPHA * (step_ms - self._step_est_ms)
            est = min(self._step_est_ms, cap * STEP_EST_CAP)
            if done:
                self._finish_build()
                self._next_builder()
            spent = (perf() - t0) * MS_PER_S
        self.credit_ms -= spent
        self.build_ms += spent
        self.build_frames += 1
        self.build_max_ms = max(self.build_max_ms, spent)
        return spent

    def install(self, track_id, pcm):
        """Lag sem er þegar smíðað ({stofn: array('h')}, t.d. build_track) fer beint í
        minnið (próf og verkfæri)."""
        self.loaded[track_id] = {name: self._make_sound(pcm[name])
                                 for name in stem_names(track_id)}
        if track_id in self.queue:
            self.queue.remove(track_id)
        if self.builder is not None and self.builder.track_id == track_id:
            self.builder = None

    # ── Spilun ────────────────────────────────────
    def _start(self, track_id, restart=False):
        """Allir stofnar lagsins ræstir í sama update; restart: rásin þagnaði og
        styrkurinn helst."""
        stems = self.loaded.pop(track_id)
        self.loaded[track_id] = stems                     # síðast notað aftast
        names = stem_names(track_id)
        if len(names) > len(STEM_CHANNELS):
            raise ValueError(f"{track_id}: fleiri stofnar en rásir")
        mixer = _pygame().mixer
        chans = {name: mixer.Channel(STEM_CHANNELS[i]) for i, name in enumerate(names)}
        for ch in chans.values():
            ch.set_volume(0.0)
        for name, ch in chans.items():                    # allir í sama update
            ch.play(stems[name], loops=-1)
        self.channels = chans
        self.playing = track_id
        self._len_s = track_seconds(track_id)
        self.pos_s = 0.0
        if restart:
            self.restarts += 1
            return
        self.switch_gain = 0.0
        self.gains = stem_gains(track_id, self.base_state, self.low, self.dark)
        self.starts += 1
        self.start_updates[track_id] = self.updates

    def _stop_stems(self):
        for ch in self.channels.values():
            ch.stop()
        self.channels = {}
        self.playing = None
        self.gains = {}
        self.switch_gain = 0.0
        self.pos_s = 0.0

    def _advance_switch(self, dt, paused):
        rate = dt / SWITCH_FADE_S
        if self.playing is not None and self.playing != self.want:
            self.switch_gain -= rate
            if self.switch_gain > GAIN_EPS:
                return
            self._stop_stems()
        if self.playing is None:
            if self.want is not None and not paused and self.want in self.loaded:
                self._start(self.want)
            return
        if self.switch_gain < 1.0:
            self.switch_gain = min(1.0, self.switch_gain + rate)

    def _advance_gains(self, dt):
        if self.playing is None or self.playing != self.want:
            return
        targets = stem_gains(self.playing, self.base_state, self.low, self.dark)
        rate = dt / (END_FADE_S if self.base_state == LOK else FADE_S)
        gains = self.gains
        for name, t in targets.items():
            g = gains.get(name, 0.0)
            if g < t:
                g = min(t, g + rate)
            elif g > t:
                g = max(t, g - rate)
            gains[name] = g

    def _keep_stems(self):
        """Hafi rás stofns þagnað eða spili hún annað (t.d. mixer.stop()) eru allir
        stofnar lagsins ræstir aftur saman."""
        stems = self.loaded.get(self.playing)
        if stems is None:
            self._stop_stems()
            return
        for name, ch in self.channels.items():
            if not ch.get_busy() or ch.get_sound() is not stems[name]:
                self._start(self.playing, restart=True)
                return

    def alt_gate(self):
        """Margfaldari ALT_STEM: lög svæða spila hann aðra hverja umferð lykkjunnar."""
        if self.playing not in AREA_TRACKS or self._len_s <= 0:
            return 1.0
        length = self._len_s
        k = int(self.pos_s // length)
        rest = length - (self.pos_s - k * length)
        if k % 2 == 0:
            return min(1.0, rest / ALT_FADE_OUT_S)
        return max(0.0, 1.0 - rest / ALT_FADE_IN_S)

    def update(self, dt, paused=False):
        dt = max(0.0, float(dt))
        self.updates += 1
        self._build(dt)
        self._advance_switch(dt, paused)
        if self.playing is None:
            return
        if not paused:
            self.pos_s += dt
        self._advance_gains(dt)
        if not paused:
            self._keep_stems()

    def stem_volumes(self, music):
        """{stofn: styrkur rásar} fyrir music (music × master × pása, 0 þaggað)."""
        if self.playing is None:
            return {}
        base = float(music) * self.switch_gain
        gate = self.alt_gate()
        out = {}
        for name in self.channels:
            v = base * self.gains.get(name, 0.0)
            if name == ALT_STEM:
                v *= gate
            out[name] = min(policy.MAX_CHANNEL_VOLUME, max(0.0, v))
        return out

    def refresh_volumes(self, music):
        if self.playing is None:
            return
        for name, v in self.stem_volumes(music).items():
            self.channels[name].set_volume(v)

    def stop(self):
        """Stofnarnir þagna og spilarinn núllstillist (lög í minni og smíði haldast)."""
        try:
            self._stop_stems()
        finally:
            self.want = None
            self.base_state = None
            self.low = self.dark = False
            self.credit_ms = 0.0

    def stats(self):
        """Mælingar smíðinnar (benchmark og próf)."""
        return {"build_ms": self.build_ms, "build_frames": self.build_frames,
                "build_max_ms": self.build_max_ms, "built": list(self.built),
                "loaded": list(self.loaded), "ready_ms": dict(self.ready_ms)}

