"""Einnota: tekur upp raunverulegt úttak mixersins (SDL_AUDIODRIVER=disk) þegar
Boss-bardagi hefst í AudioManager eins og hann er (sjálfgildi: heild 0.8, brellur 1.0,
tónlist 0.6) og ber saman við það sem kafli 17 lýsir (boss_intro heyrist í 2.1 s,
Boss-lagið dofnar inn á intro_ms). Breytir engu í verkefninu."""
import math, os, sys, time
from array import array
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
RAW = os.path.join(ROOT, "build", "v3", "b", "cap", "boss_intro.raw")
os.makedirs(os.path.dirname(RAW), exist_ok=True)
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "disk"
os.environ["SDL_DISKAUDIOFILE"] = RAW
import pygame
from solhvorf.audio import sounds
from solhvorf.audio.audio import AudioManager
from solhvorf.core.events import EventBus
SR = 22050
pygame.mixer.pre_init(SR, -16, 1, 512)
pygame.init()
a = AudioManager(events=EventBus(), settings={"master_volume": 0.8, "sfx_volume": 1.0,
                                              "music_volume": 0.6, "muted": False})
assert a.init() and a.load_all() == 33
FR = 1 / 60

def run(seconds):
    t_end = time.perf_counter() + seconds
    nxt = time.perf_counter()
    while time.perf_counter() < t_end:
        a.update(FR)
        nxt += FR
        d = nxt - time.perf_counter()
        if d > 0:
            time.sleep(d)

t0 = time.perf_counter()
a.events.emit("floor_entered", biome=1); a.events.flush()
run(1.5)
t_boss = time.perf_counter() - t0
a.events.emit("boss_started", boss_id="natttroll", max_hp=100); a.events.flush()
print("boss_intro á rás", a.last_channel.id)
run(4.0)
pygame.quit()
raw = array("h")
data = open(RAW, "rb").read()
raw.frombytes(data[:len(data) // 2 * 2])
os.remove(RAW)
first = next(i for i, v in enumerate(raw) if v != 0)
b0 = first + int(t_boss * SR)

def rms_db(seg):
    if not seg: return -120.0
    r = math.sqrt(sum(v * v for v in seg) / len(seg))
    return 20 * math.log10(r / 32768) if r > 0 else -120.0

dr, bi, bl = sounds.build("drone_hraun"), sounds.build("boss_intro"), sounds.build("boss_layer")
def expected(t0s, t1s):
    out = []
    for i in range(int(t0s * SR), int(t1s * SR)):
        t = i / SR
        v = dr[(i + int(1.5 * SR)) % len(dr)] * 0.48
        if i < len(bi): v += bi[i] * 0.8
        v += bl[i % len(bl)] * 0.48 * min(1.0, t / 3.2)
        out.append(v)
    return out
print("gluggi (s eftir boss_started) | mælt RMS dBFS | vænt RMS dBFS (kafli 17)")
for k in range(14):
    w0, w1 = k * 0.25, (k + 1) * 0.25
    seg = raw[b0 + int(w0 * SR): b0 + int(w1 * SR)]
    print(f"  {w0:4.2f}-{w1:4.2f}  {rms_db(seg):7.1f}   {rms_db(expected(w0, w1)):7.1f}")
pre = raw[b0 - int(0.5 * SR): b0]
print("0.5 s fyrir boss_started (aðeins drón): %.1f dBFS" % rms_db(pre))
