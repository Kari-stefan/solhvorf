"""Einnota: á hvaða rás lenda hljóðbrellur? (dummy-rekill, engin breyting á verkefninu)

Prófar AudioManager eins og hann er: drón á rás 0, Boss-lag á rás 1 og
find_channel(True) fyrir brellur. Spurningin: virðir find_channel fráteknu rásirnar
(set_reserved(2))?
"""
import os
import sys

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

import pygame  # noqa: E402

from solhvorf.audio.audio import AudioManager  # noqa: E402
from solhvorf.core.events import EventBus  # noqa: E402

pygame.init()
FRAME = 1 / 60


def vols():
    return [round(pygame.mixer.Channel(i).get_volume(), 2) for i in range(4)]


def snd_name(a, i):
    s = pygame.mixer.Channel(i).get_sound()
    for k, v in a.sounds.items():
        if v is s:
            return k
    return None


a = AudioManager(events=EventBus(), settings={"master_volume": 1.0, "sfx_volume": 1.0,
                                              "music_volume": 0.5, "muted": False})
print("init", a.init(), "load", a.load_all(), "mixer", pygame.mixer.get_init(),
      "channels", pygame.mixer.get_num_channels())

print("\n== 1. Ekkert drón (aðalvalmynd / baðstofa): hvar lendir ui_move? ==")
a.play("ui_move")
print("rás:", a.last_channel.id, "vol rása 0-3:", vols())
a.update(FRAME)
print("eftir 1 ramma vol rása 0-3:", vols())

a.stop()
print("\n== 2. Drón á rás 0 (run), Boss-lag ekki í gangi: hvar lendir hit? ==")
a.set_music("drone_hraun")
for _ in range(40):
    a.update(FRAME)
a.play("hit")
print("rás:", a.last_channel.id, "vol rása 0-3:", vols())
a.update(FRAME)
print("eftir 1 ramma vol rása 0-3:", vols(), "(tónlist 0.5, brellur 1.0)")

a.stop()
print("\n== 3. boss_started: boss_intro og svo Boss-lagið ==")
bus = a.events
bus.emit("floor_entered", biome=1)
bus.flush()
for _ in range(60):
    a.update(FRAME)
T0 = a.clock_ms
bus.emit("boss_started", boss_id="natttroll", max_hp=100)
bus.flush()
print("boss_intro spilað:", a.counts.get("boss_intro"), "á rás", a.last_channel.id)
for i in range(3):
    print(f"  rás {i}: {snd_name(a, i)} vol {pygame.mixer.Channel(i).get_volume():.2f}")
for t in (0.1, 0.5, 1.0, 2.0, 2.2, 3.2):
    while a.clock_ms < T0 + t * 1000:
        a.update(FRAME)
    print(f"  t={t:.1f}s eftir boss_started: rás1={snd_name(a, 1)} "
          f"vol={pygame.mixer.Channel(1).get_volume():.2f} "
          f"(ætti að vera {0.5 * min(1.0, t / 3.2):.2f} = music 0.5 × fade)")
a.play("hit")
a.update(FRAME)
print("  eftir næsta play(): rás1 vol", round(pygame.mixer.Channel(1).get_volume(), 2))

a.stop()
print("\n== 4. Allar rásir uppteknar: hvaða rás tekur find_channel(True)? ==")
a.set_music("drone_is")
for _ in range(40):
    a.update(FRAME)
ids = ["shadow", "boss_intro", "boss_die", "victory", "game_over", "petrify", "boss_phase"]
n = 0
for rep in range(3):
    for sid in ids:
        if a.play(sid):
            n += 1
            print(f"  play {sid:10s} -> rás {a.last_channel.id:2d}   rás0 = {snd_name(a, 0)}"
                  f"   rás1 = {snd_name(a, 1)}")
    a.update(0.05)
print("spiluð:", n, "| rás 0 spilar nú:", snd_name(a, 0), "| a.music =", a.music)
pygame.quit()

# ── Viðbót: 5 og 6 ────────────────────────────────
import time  # noqa: E402

pygame.init()
a = AudioManager(events=EventBus(), settings={"master_volume": 1.0, "sfx_volume": 1.0,
                                              "music_volume": 0.3, "muted": False})
a.init()
a.load_all()
print("\n== 5. Baðstofa (ekkert drón) -> run: gömul færsla í _plays á rás 0 ==")
a.play("ui_select")
print("ui_select á rás", a.last_channel.id)
for _ in range(30):
    a.update(FRAME)                    # 0.5 s: hljóðið (90 ms) löngu búið í leiktíma
time.sleep(0.2)
a.events.emit("floor_entered", biome=1)
a.events.flush()
for k in range(1, 91):
    a.update(FRAME)
    if k in (1, 15, 30, 60, 90):
        print(f"  {k:2d} rammar eftir floor_entered: rás0={snd_name(a, 0)} "
              f"vol={pygame.mixer.Channel(0).get_volume():.2f} "
              f"(ætti: {0.3 * min(1.0, k * FRAME * 1000 / 500):.2f})")
a.play("swing")
a.update(FRAME)
print("  eftir fyrsta play() í runi: rás0 vol", round(pygame.mixer.Channel(0).get_volume(), 2))

a.stop()
print("\n== 6. 16 rásir uppteknar í rauntíma: hverri stelur find_channel(True)? ==")
a.set_music("drone_is")
for _ in range(40):
    a.update(FRAME)
time.sleep(0.05)
ids = ["shadow", "boss_intro", "boss_die", "victory", "game_over"]
for rep in range(3):
    for sid in ids:
        a.play(sid)
        time.sleep(0.004)
    a.update(0.05)
busy = [pygame.mixer.Channel(i).get_busy() for i in range(16)]
print("uppteknar rásir:", sum(busy), "| rás0 =", snd_name(a, 0))
ok = a.play("petrify")
print("play petrify:", ok, "-> rás", a.last_channel.id, "| rás0 spilar nú:", snd_name(a, 0),
      "| a.music =", a.music, "| _music_on =", a._music_on)
for _ in range(120):
    a.update(FRAME)
time.sleep(1.0)
print("1 s síðar: rás0 upptekin:", pygame.mixer.Channel(0).get_busy(), "hljóð:", snd_name(a, 0))
pygame.quit()
