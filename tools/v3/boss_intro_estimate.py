"""Einnota: hve oft hefði boss_intro lent á rás 1 í RAUNTÍMA (og verið klippt af
Boss-laginu)? Hermir rásaval mixersins í leiktíma úr smoke_plays.json: fyrsta lausa
rás (0 = drón ef tónlist er í gangi, 1 = Boss-lag ef það er í gangi, annars brellur)."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
from solhvorf.audio import sounds
d = json.load(open(os.path.join(HERE, "..", "..", "build", "v3", "b", "smoke_plays.json"), encoding="utf-8"))
music = sorted(d["music"], key=lambda r: r[0])
plays = [(t, sid) for t, sid, ch, st in d["plays"] if st == "ok"]
ch_end = [0.0] * 16            # leiktími þegar rásin losnar
mi = 0; music_on = False; boss_on = False
on_ch = {}; cut = 0; total = 0; sfx_cut_by_drone = 0
events = [(t, 0, ("m",) + tuple(r[1:])) for r in music for t in [r[0]]] + [(t, 1, ("p", sid)) for t, sid in plays]
events.sort(key=lambda e: (e[0], e[1] if e[2][0] == "m" and e[2][1] == "music" else 2 if e[2][0] == "m" else 1))
INF = float("inf")
for t, _, ev in events:
    if ev[0] == "m":
        if ev[1] == "music":
            if ev[2] is None:
                ch_end[0] = t + 500.0; music_on = False
            else:
                if ch_end[0] > t and not music_on: sfx_cut_by_drone += 1
                ch_end[0] = INF; music_on = True
        else:
            if ev[2]:
                boss_on = True; ch_end[1] = INF
            else:
                if boss_on: ch_end[1] = t + 1000.0
                boss_on = False
        continue
    sid = ev[1]
    free = next((i for i in range(16) if ch_end[i] <= t), None)
    if free is None: free = 15
    ch_end[free] = t + sounds.duration_s(sid) * 1000.0
    on_ch[free] = on_ch.get(free, 0) + 1
    if sid == "boss_intro":
        total += 1
        if free == 1: cut += 1
print("rásir í rauntímahermun:", dict(sorted(on_ch.items())))
print(f"boss_intro: {total} sinnum; hefði lent á rás 1 og verið klippt af Boss-laginu: {cut}")
n = sum(on_ch.values())
print(f"brellur á rás 0 eða 1: {on_ch.get(0, 0) + on_ch.get(1, 0)} af {n} ({(on_ch.get(0, 0) + on_ch.get(1, 0)) / n * 100:.0f}%)")
