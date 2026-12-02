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
stofnar í gangi. Lag sem er ekki til þagnar: aðeins drónið.

v3 · V30 (lögin sjö, Boss-ástönd og forsmíði):
- Lögin: `badstofa` (eigið lag; TRACK_FALLBACK V15 er farið), `is`, `hellir`, Boss-lögin
  þrjú (BOSS_TRACKS) og `dogun` (sigurskjárinn).
- Boss-lög: grunnástandið er fasi bardagans (FASI1–3, `set_phase`) eða `lok`; `bordun`,
  `ostinato`, `lag` og `tvisongur` eru á rásum 2–5 og slagverk fasans á rás 1
  (BOSS_CHANNEL; `boss_layer` AudioManager víkur). Slagverksstofn er spilaður með
  `loops=0` og `update` setur stofn fasans sem gildir í `Channel.queue()` (líka þegar
  fasi breytist, svo skiptin verða á tveggja takta mörkum). Yfirlögin `lagt` og
  `myrkur` gilda líka í fösunum (PERC_GAIN fylgir reglu `slagverk`).
- Skipti: hafi gamla lagið þegar dofnað í 0 (t.d. `lok`) stöðvast það strax.
- Minni: mest MAX_LOADED lög og MAX_LOADED_BYTES bæti (LRU; lagið sem á að hljóma, það
  sem hljómar, nýsmíðað lag og `hold` víkja ekki). BUILD_ORDER í valmynd og baðstofu,
  svo `prefetch(FLOOR_PREFETCH[hæð])` (Boss hæðarinnar og næsta svæði) og, þegar
  Boss-lag fer af stað, BOSS_PREFETCH (lagið á eftir honum).

v3 · V45: stofnar verða til gegnum `AudioManager.make_sound` (víxlað í steríó þegar
mixerinn hefur tvær rásir); `loaded_bytes()` og MAX_LOADED_BYTES telja áfram mono-sýni
(`tests/test_v30_music.py` festir töluna), svo steríó tvöfaldar raunminni laganna.

Þessi eining flytur ekki inn pygame við innflutning (`dump.py` notar smíðina og
blöndurnar án pygame); MusicPlayer flytur það inn þegar hann spilar.
"""

import math
import time
from array import array

from ..config import AUDIO, FIXED_DT, LAMP
from . import policy, sounds
from .music_instruments import (BORDUN, BORDUN_SWELL_DEPTH, BORDUN_SWELLS, SNARK,
                                SNARK_SEED, TROMMA, bergmal_steps, bordun_steps,
                                clear_cache, drum_steps, place_steps, render_steps,
                                snark_steps, to_pcm_steps, zeros)
from .music_tracks import (TRACKS, bar_samples, note_midi, perc_names, stem_names,
                           stem_samples, stem_spec, step_samples, track_samples,
                           track_seconds)

SR = AUDIO["sample_rate"]
MS_PER_S = 1000.0
GAIN_EPS = 1e-9

STEM_CHANNELS = policy.STEM_CHANNELS          # (2, 3, 4, 5)
PERC_CHANNEL = policy.BOSS_CHANNEL            # V30: slagverk Boss-laga (rás 1)
BUILD_MS_PER_FRAME = 2.0
BUILD_MS_WAITING = 6.0
STEP_EST_MS = 0.25                            # fyrsta mat á lengd smíðaskrefs
STEP_EST_ALPHA = 0.3                          # vægi síðasta skrefs í matinu
STEP_EST_CAP = 0.5                            # matið mest helmingur af ramma-budget
MAX_LOADED = 3
MAX_LOADED_BYTES = 10_000_000                 # V30: minni stofna í minni (mest ≈ 9,97 MB)
BUILD_ORDER = ("valmynd", "badstofa", "hraun")   # V30: valmynd, svo baðstofan og 1. hæð
BIOME_TRACKS = {1: "hraun", 2: "is", 3: "hellir"}
BIOME_BOSSES = {1: "natttroll", 2: "jolakottur", 3: "gryla"}   # config.BIOMES[…]["boss"]
BOSS_TRACKS = {"natttroll": "boss_natttroll", "jolakottur": "boss_jolakottur",
               "gryla": "boss_gryla"}
VICTORY_TRACK = "dogun"
AREA_TRACKS = frozenset(BIOME_TRACKS.values())
BOSS_TRACK_IDS = frozenset(BOSS_TRACKS.values())
# Forsmíði (V30): meðan hæð er spiluð Boss hennar og næsta svæði; þegar Boss-lag fer af
# stað lagið sem kemur á eftir honum (dogun aðeins þá: hellir víkur úr minni fyrst).
FLOOR_PREFETCH = {1: ("boss_natttroll", "is"), 2: ("boss_jolakottur", "hellir"),
                  3: ("boss_gryla",)}
BOSS_PREFETCH = {"boss_gryla": (VICTORY_TRACK,)}

# Ástönd: markgildi hvers stofns (stofn sem lagið hefur ekki er sleppt)
VALMYND, HVILD, KONNUN, BARDAGI, LOK = "valmynd", "hvild", "konnun", "bardagi", "lok"
LAGT, MYRKUR = "lagt", "myrkur"               # yfirlög
FASI1, FASI2, FASI3 = "fasi1", "fasi2", "fasi3"   # V30: fasar Boss-bardaga
PHASE_STATES = {1: FASI1, 2: FASI2, 3: FASI3}
PERC_GAIN = "slagverk"                        # V30: styrkur slagverks Boss-lags
PHASE_PERC = {FASI1: "slagverk_1", FASI2: "slagverk_2", FASI3: "slagverk_3"}
# V30: eldur og raul (badstofa) í hvild og langspil (dogun) í valmynd: viðbót ritara.
STATE_GAINS = {
    VALMYND: {"bordun": 1.0, "lag": 1.0, "tvisongur": 1.0, "langspil": 1.0},
    HVILD: {"bordun": 1.0, "lag": 0.5, "tvisongur": 0.0, "eldur": 1.0, "raul": 1.0},
    KONNUN: {"bordun": 1.0, "lag": 0.7, "tvisongur": 0.0, "slagverk": 0.0},
    BARDAGI: {"bordun": 1.0, "lag": 1.0, "tvisongur": 0.6, "slagverk": 1.0},
    LOK: {},
    # V30: Boss-ástönd (PLAN-V3.md V30; ostinato 1,0 í öllum fösum er viðbót ritara)
    FASI1: {"bordun": 1.0, "ostinato": 1.0, "lag": 0.0, "tvisongur": 0.0, PERC_GAIN: 1.0},
    FASI2: {"bordun": 1.0, "ostinato": 1.0, "lag": 1.0, "tvisongur": 0.0, PERC_GAIN: 1.0},
    FASI3: {"bordun": 1.0, "ostinato": 1.0, "lag": 1.0, "tvisongur": 0.8, PERC_GAIN: 1.0},
}
OVERLAY_STATES = frozenset((KONNUN, BARDAGI, FASI1, FASI2, FASI3))  # lagt og myrkur
LAGT_BORDUN = 1.0
LAGT_LAG_MAX = 0.25
LAGT_TVISONGUR = 0.0                          # slagverk óbreytt
MYRKUR_GAINS = {"bordun": 0.6}                # allt annað 0
START_STATE = {"valmynd": VALMYND, VICTORY_TRACK: VALMYND, "badstofa": HVILD}
START_STATE.update({tid: FASI1 for tid in BOSS_TRACK_IDS})   # annars KONNUN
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
    FASI1: (FASI1, False, False), FASI2: (FASI2, False, False),
    FASI3: (FASI3, False, False),
}
TRACK_STATES = {"valmynd": (VALMYND, HVILD), VICTORY_TRACK: (VALMYND,),
                "badstofa": (HVILD,)}
TRACK_STATES.update({tid: (FASI1, FASI2, FASI3) for tid in BOSS_TRACK_IDS})
AREA_STATES = (KONNUN, BARDAGI, LAGT, MYRKUR)   # annars: lög svæða


# ── Hjálparföll ─────────────────────────────────
def start_state(track_id):
    return START_STATE.get(track_id, KONNUN)


def gain_names(track_id):
    """Stofnar lagsins sem fá styrk, og PERC_GAIN ef lagið hefur slagverk fasa (V30)."""
    names = stem_names(track_id)
    if perc_names(track_id):
        names += (PERC_GAIN,)
    return names


def floor_of_track(track_id):
    """Hæðin (1–3) sem lag svæðis eða Boss-lag hljómar á, eða None."""
    for index, tid in BIOME_TRACKS.items():
        if tid == track_id:
            return index
    for index, boss in BIOME_BOSSES.items():
        if BOSS_TRACKS.get(boss) == track_id:
            return index
    return None


def track_states(track_id):
    return TRACK_STATES.get(track_id, AREA_STATES)


def track_drone_id(track_id):
    """Drón hæðarinnar sem lagið hljómar á (sounds.DRONES; V30: líka Boss-lög), eða None
    (valmynd, baðstofa, dogun)."""
    index = floor_of_track(track_id)
    return sounds.DRONES.get(index) if index is not None else None


def stem_gains(track_id, base, low=False, dark=False):
    """Markgildi hvers stofns lagsins (og PERC_GAIN, V30) í grunnástandi `base` með
    yfirlögunum."""
    names = gain_names(track_id)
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


def mix_gains(track_id, state):
    """state_gains þar sem PERC_GAIN verður slagverksstofn fasans (blöndur dump og
    prófa; V30)."""
    gains = state_gains(track_id, state)
    if PERC_GAIN in gains:
        g = gains.pop(PERC_GAIN)
        stem = PHASE_PERC.get(STATE_MIX[state][0])
        if stem is not None:
            gains[stem] = g
    return gains


# ── Smíði ───────────────────────────────────────
def _stem_steps(track_id, name):
    spec = stem_spec(track_id, name)
    n = stem_samples(track_id, name)
    inst = spec["inst"]
    if inst == BORDUN:
        acc = yield from bordun_steps(n / SR, spec["midis"],
                                      spec.get("swells", BORDUN_SWELLS),
                                      spec.get("depth", BORDUN_SWELL_DEPTH))
    elif inst == SNARK:
        acc = yield from snark_steps(n / SR, spec.get("seed", SNARK_SEED))
    else:
        acc = zeros(n)
        yield                                           # stofninn allur: eitt skref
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
                        inst, note_midi(track_id, name, note), seconds, spec.get("tone"))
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
    hvert í eigin skrefi. Skyndiminni nótna er tæmt í lokin.

    V30: slagverksstofnar Boss-laga fara í `perc` og `perc_sounds` (ekki `pcm`), á eftir
    stofnunum; `reuse` ({stofn: hlutur}) eru stofnar sem eru þegar til (dogun endurnýtir
    stofna valmynd) og eru hvorki smíðaðir né í `pcm`."""

    def __init__(self, track_id, make_sound=None, reuse=None):
        if track_id not in TRACKS:
            raise KeyError(track_id)
        self.track_id = track_id
        self.make_sound = make_sound
        self.reuse = dict(reuse or {})
        self.pcm = {}
        self.sounds = {}
        self.perc = {}
        self.perc_sounds = {}
        self.steps = 0
        self.done = False
        self._gen = self._run()

    def _run(self):
        for name in stem_names(self.track_id):
            if name in self.reuse:
                self.sounds[name] = self.reuse[name]
                continue
            pcm = yield from _stem_steps(self.track_id, name)
            self.pcm[name] = pcm
            yield
            if self.make_sound is not None:
                self.sounds[name] = self.make_sound(pcm)
                yield
        for name in perc_names(self.track_id):
            pcm = yield from _stem_steps(self.track_id, name)
            self.perc[name] = pcm
            yield
            if self.make_sound is not None:
                self.perc_sounds[name] = self.make_sound(pcm)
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
_built_perc = {}                       # V30: {lag: {slagverk_n: array('h')}}


def build_track(track_id, cache=True):
    """{stofn: array('h')} lagsins strax (dump og próf); í skyndiminni nema cache=False.
    V30: slagverk Boss-laga fylgir í skyndiminninu (build_perc); dump og próf smíða öll
    lögin sjö, svo skyndiminnið hér heldur þeim öllum (MAX_LOADED gildir um spilarann)."""
    if cache and track_id in _built:
        return _built[track_id]
    builder = MusicBuilder(track_id)
    pcm = builder.run()
    if cache:
        _built[track_id] = pcm
        _built_perc[track_id] = builder.perc
    return pcm


def build_perc(track_id):
    """{slagverk_n: array('h')} Boss-lags (tómt annars); smíðað með build_track."""
    if not perc_names(track_id):
        return {}
    if track_id not in _built_perc:
        _built.pop(track_id, None)
        build_track(track_id)
    return _built_perc[track_id]


def clear_built():
    _built.clear()
    _built_perc.clear()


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
        src = pcm.get(name)
        if src is None and name in perc_names(track_id):
            src = build_perc(track_id).get(name)                # V30
        if g <= 0.0 or src is None:
            continue
        s = _tiled(src, n)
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
    return mix(track_id, mix_gains(track_id, state), pcm=pcm, drone=drone, music=music)


def to_int16(samples):
    """Klemmt við int16 (eins og SDL leggur rásir saman)."""
    lo, hi = -32768, 32767
    return array("h", [hi if v > hi else (lo if v < lo else int(v)) for v in samples])


# ── Mælingar (dump og próf) ─────────────────────
SEAM_WINDOW = 64                      # sýni hvorum megin samskeytanna
SEAM_MAX = 0.05                       # samskeyti < 5% af toppi
ABOVE_300_MIN = 0.30                  # hver stofn nema bordún
BASS_STEMS = frozenset({"bordun", "eldur"})       # V30: eldur (snark) undanþeginn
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
        self.want = None              # lagið sem á að hljóma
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
        # V30: Boss-lög
        self.phase = 1                # fasi Boss-bardagans (set_phase)
        self.hold = None              # lag sem víkur ekki úr minni (Boss-lag sem bíður)
        self.perc_channel = None      # rás 1 meðan Boss-lag hljómar
        self.perc = {}                # slagverk_n → Sound lagsins sem hljómar
        self._perc_name = None        # slagverksstofn síðasta fasa
        self.perc_queued = 0          # hve oft stofn fór í Channel.queue() (próf)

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

    def _start_state(self, track_id):
        if track_id in BOSS_TRACK_IDS:
            return PHASE_STATES.get(self.phase, FASI1)
        return start_state(track_id)

    def set_track(self, track_id):
        if track_id != self.want:
            self.want = track_id
            self.low = self.dark = False
            self._queue_build(track_id)
        self.base_state = self._start_state(track_id) if track_id is not None else None

    def set_state(self, base):
        """Grunnástand lags svæðis (konnun, bardagi, lok); Boss-lag (V30): aðeins lok."""
        if base not in STATE_GAINS:
            return
        if self.want in AREA_TRACKS or (self.want in BOSS_TRACK_IDS and base == LOK):
            self.base_state = base

    def set_phase(self, phase):
        """V30: fasi Boss-bardagans (1–3); gildir strax ef Boss-lag á að hljóma (ekki eftir
        lok), annars þegar það fer af stað."""
        try:
            phase = int(phase)
        except (TypeError, ValueError):
            return
        if phase not in PHASE_STATES:
            return
        self.phase = phase
        if self.want in BOSS_TRACK_IDS and self.base_state != LOK:
            self.base_state = PHASE_STATES[phase]

    def is_ready(self, track_id):
        """True ef lagið er smíðað og í minni."""
        return track_id in self.loaded

    def prefetch(self, track_ids):
        """V30: biðröð smíðinnar verður lagið sem á að hljóma (ef það bíður) og svo
        `track_ids` í þessari röð; annað víkur (líka smíði sem er hafin á lagi utan
        þeirra)."""
        plan = []
        if self.want in TRACKS and self.want not in self.loaded:
            plan.append(self.want)
        for tid in track_ids:
            if tid in TRACKS and tid not in self.loaded and tid not in plan:
                plan.append(tid)
        b = self.builder
        if b is not None and b.track_id not in plan:
            self.builder = None
            clear_cache()
        building = self.builder.track_id if self.builder is not None else None
        self.queue = [t for t in plan if t != building]

    def loaded_bytes(self):
        """Minni stofnanna í minni (16 bita sýni; stofn sem tvö lög deila talinn einu
        sinni)."""
        seen = set()
        total = 0
        for stems in self.loaded.values():
            for snd in stems.values():
                if id(snd) in seen or not hasattr(snd, "get_length"):
                    continue
                seen.add(id(snd))
                total += 2 * int(round(snd.get_length() * SR))
        return total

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
                self.builder = MusicBuilder(tid, make_sound=self._make_sound,
                                            reuse=self._reuse(tid))
                return True
        return False

    def _reuse(self, track_id):
        """V30: stofnar sem lagið deilir með lagi í minni (TRACKS[…]["shares"])."""
        share = TRACKS[track_id].get("shares")
        if not share:
            return None
        other, names = share
        stems = self.loaded.get(other)
        if not stems:
            return None
        return {n: stems[n] for n in names if n in stems}

    def _make_sound(self, pcm):
        """Stofn → pygame.mixer.Sound; V45: gegnum AudioManager.make_sound (víxlað í steríó
        þegar mixerinn hefur tvær rásir). loaded_bytes telur áfram mono-sýnin."""
        make = getattr(self.audio, "make_sound", None)
        if make is not None:
            return make(pcm)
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
        stems = dict(b.sounds)
        stems.update(getattr(b, "perc_sounds", {}))            # V30: slagverk fasa
        self.loaded[b.track_id] = stems
        self.built.append(b.track_id)
        self.ready_ms[b.track_id] = getattr(self.audio, "clock_ms", 0.0)
        self._evict(keep=b.track_id)

    def _evict(self, keep=None):
        """LRU: mest MAX_LOADED lög og MAX_LOADED_BYTES (V30); lagið sem á að hljóma, það
        sem hljómar, `keep` og `hold` víkja ekki."""
        safe = (self.want, self.playing, keep, self.hold)
        while len(self.loaded) > MAX_LOADED or self.loaded_bytes() > MAX_LOADED_BYTES:
            victim = next((t for t in self.loaded if t not in safe), None)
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
        for name, samples in build_perc(track_id).items():      # V30
            self.loaded[track_id][name] = self._make_sound(samples)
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
        perc = {n: stems[n] for n in perc_names(track_id) if n in stems}
        pch = None
        if perc:                                          # V30: slagverk á rás 1
            pch = mixer.Channel(PERC_CHANNEL)
            pch.stop()
            pch.set_volume(0.0)
            self._perc_name = PHASE_PERC.get(self.base_state, self._perc_name)
            if self._perc_name not in perc:
                self._perc_name = next(iter(perc))
        for name, ch in chans.items():                    # allir í sama update
            ch.play(stems[name], loops=-1)
        if pch is not None:
            first = perc[self._perc_name]
            pch.play(first)                               # loops=0; update setur næsta
            pch.queue(first)
            self.perc_queued += 1
        self.channels = chans
        self.perc_channel = pch
        self.perc = perc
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
        if track_id == self.hold:
            self.hold = None
        if track_id in BOSS_PREFETCH:                     # V30: lagið á eftir Bossinum
            self.prefetch(BOSS_PREFETCH[track_id])

    def _stop_stems(self):
        for ch in self.channels.values():
            ch.stop()
        if self.perc_channel is not None:                 # V30
            self.perc_channel.stop()
        self.perc_channel = None
        self.perc = {}
        self.channels = {}
        self.playing = None
        self.gains = {}
        self.switch_gain = 0.0
        self.pos_s = 0.0

    def _advance_switch(self, dt, paused):
        rate = dt / SWITCH_FADE_S
        if self.playing is not None and self.playing != self.want:
            if all(g <= GAIN_EPS for g in self.gains.values()):
                self.switch_gain = 0.0                    # V30: þegar þagnað (lok)
            else:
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
        pch = self.perc_channel
        if pch is not None:                               # V30: slagverk á rás 1
            snd = pch.get_sound() if pch.get_busy() else None
            if snd is None or not any(snd is v for v in self.perc.values()):
                self._start(self.playing, restart=True)

    def _feed_perc(self):
        """V30: stofn fasans sem gildir er alltaf í Channel.queue() á rás 1 (settur þegar
        biðröðin tæmist eða fasinn breytist), svo slagverkið heldur áfram samskeytalaust
        og skiptir um stofn á tveggja takta mörkum."""
        pch = self.perc_channel
        if pch is None:
            return
        name = PHASE_PERC.get(self.base_state, self._perc_name)
        if name not in self.perc:
            return
        self._perc_name = name
        want = self.perc[name]
        if pch.get_queue() is not want:
            pch.queue(want)
            self.perc_queued += 1

    def owns_perc_channel(self):
        """True meðan Boss-lag hljómar og slagverk þess á rás 1 (AudioManager lætur rásina
        þá vera)."""
        return self.perc_channel is not None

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
            self._feed_perc()                             # V30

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

    def perc_volume(self, music):
        """V30: styrkur rásar 1 (slagverk Boss-lags): music × skipti × PERC_GAIN."""
        if self.playing is None or self.perc_channel is None:
            return 0.0
        v = float(music) * self.switch_gain * self.gains.get(PERC_GAIN, 0.0)
        return min(policy.MAX_CHANNEL_VOLUME, max(0.0, v))

    def refresh_volumes(self, music):
        if self.playing is None:
            return
        for name, v in self.stem_volumes(music).items():
            self.channels[name].set_volume(v)
        if self.perc_channel is not None:
            self.perc_channel.set_volume(self.perc_volume(music))

    def stop(self):
        """Stofnarnir þagna og spilarinn núllstillist (lög í minni og smíði haldast)."""
        try:
            self._stop_stems()
        finally:
            self.want = None
            self.base_state = None
            self.low = self.dark = False
            self.credit_ms = 0.0
            self.phase = 1                                # V30
            self.hold = None

    def stats(self):
        """Mælingar smíðinnar (benchmark og próf)."""
        return {"build_ms": self.build_ms, "build_frames": self.build_frames,
                "build_max_ms": self.build_max_ms, "built": list(self.built),
                "loaded": list(self.loaded), "ready_ms": dict(self.ready_ms),
                "loaded_bytes": self.loaded_bytes()}

