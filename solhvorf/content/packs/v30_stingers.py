"""Efnispakki V30 · Tónlist II: stingers (PLAN-V3.md, V30).

Níu stutt stef sem tengja stóru augnablikin leiðarstefinu, skráð með `reg.sound(id,
uppskrift)` aftast í `sounds.SOUND_IDS` (56 → 65) og smíðuð við ræsingu eins og aðrar
brellur (`sounds.build` → `music_instruments.render_notes`). Nóturnar eru orðrétt úr
`tools/v3/efni_V30.md` (fyrstu þrjú úr frumgerðinni `tools/v3/music_proto.py:332–338`).

Uppskrift: {"seconds", "vol", "class", "priority", "layers": [], "music": {"bpm",
"notes": [(hljóðfæri, skref, midi, lengd), …][, "tone"]}}; skref og lengd í
sextándupörtum við bpm. `"layers"` er tómur (engin Synth-lög; prófin lesa lykilinn).
`vol` (toppur sem hlutfall af clip, × SFX_GAIN við smíði) er stillt svo dBA50 lendi í
flokknum (`analysis.CLASSES`, ± 2 dB); `"tone": "djup"` (blær langspils, V30) á lágu
Boss-stefjunum svo ≥ 30% orkunnar sé yfir 300 Hz. Nótunum er ekki breytt.

Engin atburður er skráður hér: AudioManager spilar stefin (sjá `audio/audio.py`, V30):
`run_ended` (sigur, dauði), innsigli (`room_cleared` seal=True), `achievement_unlocked`,
og seinkað: `run_started`, `floor_entered` frá 2. hæð, `boss_started` (intro_ms − 2 s).

Engin pygame: ekkert er flutt inn.
"""

STEF, UMBUN, HEIMUR = "stef", "umbun", "heimur"
DJUP = "djup"                         # music_instruments.DJUP
ARC, FADE = "arc", "fade"             # music_instruments.STING_ENVS

# ── Frávik frá töflu V30 svo analysis.checks standist (nótunum er ekki breytt) ──
# Boss-stefin þrjú: flokkur „heimur“ (−19) í stað „stef“ (−16). Lágar nótur hafa hátt
# hlutfall topps og RMS: −16 dBA50 kallaði á topp um −1 dBFS (vol ≈ 1,4, klemmuþakið).
# Þau hljóma undir boss_intro (storir, −12) hvort sem er.
# Blær og umslag (líkindi ≤ 0,85, analysis.SIMILARITY_MAX): stefin fjögur sem eru 2,0 s
# höfðu öll flatt umslag og lík róf (0,87–0,94). `tone="djup"` á sting_haed og Boss-stefjum
# langspils (≥ 30% yfir 300 Hz), umslagið "arc" á sting_boss_natttroll og "fade" á
# sting_boss_jolakottur (mesta líkindi stefjanna eftir það 0,82, sigur og dauði).


def _sting(seconds, vol, cls, priority, bpm, notes, tone=None, env=None):
    music = {"bpm": bpm, "notes": list(notes)}
    if tone is not None:
        music["tone"] = tone
    if env is not None:
        music["env"] = env
    return {"seconds": seconds, "vol": vol, "class": cls, "priority": priority,
            "layers": [], "music": music}


# id, uppskrift (röð töflunnar í PLAN-V3.md V30)
STINGERS = (
    ("sting_sigur", _sting(4.0, 0.88, STEF, 3, 72, (
        ("langspil", 0, 62, 2), ("langspil", 2, 64, 2), ("langspil", 4, 66, 2),
        ("langspil", 6, 68, 2), ("langspil", 8, 69, 12),
        ("kvaedarodd", 0, 69, 2), ("kvaedarodd", 2, 71, 2), ("kvaedarodd", 4, 73, 2),
        ("kvaedarodd", 6, 75, 2), ("kvaedarodd", 8, 76, 12), ("kvaedarodd", 8, 62, 12)))),
    ("sting_daudi", _sting(3.6, 0.99, STEF, 3, 60, (
        ("langspil", 0, 69, 3), ("langspil", 3, 67, 3), ("langspil", 6, 65, 3),
        ("langspil", 9, 64, 3), ("langspil", 12, 59, 10), ("kvaedarodd", 12, 65, 10)))),
    ("sting_run", _sting(1.2, 0.82, STEF, 2, 90, (
        ("langspil", 0, 57, 1), ("langspil", 1, 64, 1), ("langspil", 2, 69, 6)))),
    ("sting_haed", _sting(2.0, 1.08, STEF, 2, 60, (
        ("langspil", 0, 69, 2), ("langspil", 2, 68, 2), ("langspil", 4, 62, 4),
        ("kvaedarodd", 4, 50, 4)), tone=DJUP)),
    ("sting_innsigli", _sting(0.8, 0.55, UMBUN, 2, 150, (
        ("klukka", 0, 74, 1), ("klukka", 1, 81, 1), ("klukka", 2, 86, 6)))),
    ("sting_afrek", _sting(1.0, 0.58, UMBUN, 2, 120, (
        ("klukka", 0, 74, 2), ("klukka", 2, 81, 2), ("klukka", 4, 80, 1),
        ("klukka", 5, 81, 3)))),
    ("sting_boss_natttroll", _sting(2.0, 1.10, HEIMUR, 3, 60, (
        ("langspil", 0, 45, 2), ("langspil", 2, 45, 2), ("langspil", 4, 46, 2),
        ("langspil", 6, 45, 2)), tone=DJUP, env=ARC)),
    ("sting_boss_jolakottur", _sting(2.0, 0.97, HEIMUR, 3, 90, (
        ("langspil", 0, 48, 2), ("langspil", 2, 51, 2), ("langspil", 4, 55, 2),
        ("langspil", 6, 48, 2), ("langspil", 8, 51, 2), ("langspil", 10, 54, 2)),
        tone=DJUP, env=FADE)),
    ("sting_boss_gryla", _sting(2.0, 0.97, HEIMUR, 3, 60, (
        ("kvaedarodd", 0, 47, 2), ("kvaedarodd", 0, 54, 2), ("kvaedarodd", 2, 47, 2),
        ("kvaedarodd", 2, 54, 2), ("kvaedarodd", 4, 48, 2), ("kvaedarodd", 4, 55, 2),
        ("kvaedarodd", 6, 47, 2), ("kvaedarodd", 6, 54, 2)))),
)
STING_IDS = tuple(sid for sid, _ in STINGERS)


def register(reg):
    for sid, recipe in STINGERS:
        reg.sound(sid, recipe)
