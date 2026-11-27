"""test_progression.py (kafli 27, M8): MetaProgression (kafli 6)."""

import pytest

from solhvorf.config import GARMENTS, LAMP, PLAYER, WEAPONS
from solhvorf.core.events import EventBus
from solhvorf.meta.progression import MetaProgression
from solhvorf.meta.save import default_save

from expected_counts import EXPECTED


def _meta(silver=0, bus=None):
    data = default_save()
    m = MetaProgression(data, bus)
    m.silver = silver
    return m, data


def _record(bus, *names):
    log = []
    for name in names:
        bus.subscribe(name, lambda _n=name, **d: log.append((_n, d)))
    return log


def test_total_cost_is_2460():
    m, _ = _meta()
    assert m.total_cost() == EXPECTED["total_cost"]


def test_silver_property_writes_save_data():
    m, data = _meta()
    m.silver = 12
    assert data["meta"]["silver"] == 12
    m.deposit(30)
    assert m.silver == 42 == data["meta"]["silver"]
    m.deposit(-5)
    assert m.silver == 42


def test_buy_garment_deducts_silver():
    m, data = _meta(100)
    assert m.garment_cost("vettlingar") == 40
    assert m.buy_garment("vettlingar") is True
    assert m.silver == 60 and m.garment_level("vettlingar") == 1
    assert data["meta"]["garments"]["vettlingar"] == 1
    assert m.garment_cost("vettlingar") == 90
    assert m.can_buy_garment("vettlingar") is False
    assert m.buy_garment("vettlingar") is False
    assert m.silver == 60 and m.garment_level("vettlingar") == 1


@pytest.mark.parametrize("gid, costs", [
    ("vettlingar", [40, 90, 160]), ("hufa", [40, 90, 160]), ("skor", [40, 90, 160]),
    ("sokkar", [30, 70, 130]), ("trefill", [30, 70, 130]), ("peysa", [120, 260]),
])
def test_garment_price_sequence(gid, costs):
    m, _ = _meta(10000)
    paid = []
    while m.garment_cost(gid) is not None:
        before = m.silver
        assert m.buy_garment(gid)
        paid.append(before - m.silver)
    assert paid == costs == GARMENTS[gid]["costs"]
    assert m.garment_level(gid) == m.garment_max(gid) == len(costs)


def test_cannot_buy_without_silver_or_over_max():
    m, _ = _meta(0)
    assert not m.can_buy_garment("sokkar")
    assert m.buy_garment("sokkar") is False
    assert m.garment_level("sokkar") == 0
    m.silver = 10000
    for _ in range(5):
        m.buy_garment("vettlingar")
        m.buy_garment("peysa")
    assert m.garment_level("vettlingar") == 3 == m.garment_max("vettlingar")
    assert m.garment_level("peysa") == 2 == m.garment_max("peysa")
    assert m.garment_cost("vettlingar") is None and m.garment_cost("peysa") is None
    left = m.silver
    assert m.buy_garment("vettlingar") is False and m.silver == left


def test_weapons_atgeir_open_and_sax_has_no_requirement():
    m, data = _meta(149)
    assert m.weapon_unlocked("atgeir")
    assert not m.can_buy_weapon("atgeir")
    assert WEAPONS["sax"]["cost"] == 150 and m.weapon_requirement_met("sax")
    assert m.buy_weapon("sax") is False
    m.silver = 150
    assert m.buy_weapon("sax") is True
    assert m.silver == 0 and m.weapon_unlocked("sax")
    assert data["meta"]["weapons_unlocked"] == ["atgeir", "sax"]
    m.silver = 1000
    assert m.buy_weapon("sax") is False and m.silver == 1000     # ekki keypt aftur


def test_slongva_requires_natttroll():
    m, _ = _meta(1000)
    assert WEAPONS["slongva"]["cost"] == 250
    assert not m.weapon_requirement_met("slongva")
    assert m.buy_weapon("slongva") is False and m.silver == 1000
    m.boss_defeated("natttroll")
    assert m.weapon_requirement_met("slongva")
    assert m.buy_weapon("slongva") is True and m.silver == 750


def test_stafur_requires_jolakottur():
    m, _ = _meta(1000)
    assert WEAPONS["stafur"]["cost"] == 350
    m.boss_defeated("natttroll")
    assert m.buy_weapon("stafur") is False
    m.boss_defeated("jolakottur")
    assert m.buy_weapon("stafur") is True and m.silver == 650


def test_select_weapon_only_unlocked():
    m, data = _meta(1000)
    assert m.selected_weapon == "atgeir"
    assert m.select_weapon("sax") is False and m.selected_weapon == "atgeir"
    m.buy_weapon("sax")
    assert m.select_weapon("sax") is True
    assert m.selected_weapon == "sax" == data["meta"]["selected_weapon"]


def test_garment_stats():
    m, data = _meta()
    g = data["meta"]["garments"]
    assert m.stat("damage_bonus", 0.0) == 0.0
    g["vettlingar"] = 3
    assert m.stat("damage_bonus", 0.0) == pytest.approx(0.12)
    g["hufa"] = 2
    assert m.stat("drain_mult", 1.0) == pytest.approx(0.9)
    g["trefill"] = 3
    assert m.stat("silver_mult", 1.0) == pytest.approx(1.3)
    g["skor"] = 1
    assert m.stat("dash_cd_mult", 1.0) == pytest.approx(0.95)
    g["sokkar"] = 2
    assert m.stat("speed_mult", 1.0) == pytest.approx(1.06)
    assert m.stat("light_mult", 1.0) == 1.0            # engin flík
    for level, hp in ((0, 6), (1, 7), (2, 8)):
        g["peysa"] = level
        assert m.start_max_hp() == hp
    assert m.stat("max_hp", 6) == 6                    # Lopapeysa aðeins í start_max_hp


def test_start_max_hp_capped():
    m, data = _meta()
    data["meta"]["garments"]["peysa"] = 99            # (klemmt við hleðslu; hér beint)
    assert m.start_max_hp() == PLAYER["hp_cap"]


def test_all_garments_full_match_section_6():
    m, _ = _meta(10000)
    for gid in GARMENTS:
        while m.buy_garment(gid):
            pass
    assert m.stat("damage_bonus", 0.0) == pytest.approx(0.12)      # +12% damage
    assert m.stat("speed_mult", 1.0) == pytest.approx(1.09)        # +9% hraði
    assert m.start_max_hp() - PLAYER["max_hp"] == 2                # eitt hjarta (2 líf)
    assert m.silver == 10000 - (EXPECTED["total_cost"] - sum(w["cost"] for w in WEAPONS.values()))


def test_snapshot_does_not_follow_later_purchases():
    m, _ = _meta(1000)
    snap = m.snapshot()
    m.buy_garment("sokkar")
    m.buy_garment("peysa")
    assert snap.stat("speed_mult", 1.0) == 1.0 and snap.start_max_hp() == 6
    assert m.snapshot().stat("speed_mult", 1.0) == pytest.approx(1.03)
    assert m.snapshot().start_max_hp() == 7


def test_events_boss_defeated_and_run_ended():
    bus = EventBus()
    m, data = _meta(5, bus)
    bus.emit("boss_defeated", boss_id="natttroll", no_hit=False, oil_left=40.0)
    bus.emit("run_ended", result="death", time_s=644.2, silver=131, biome=2)
    bus.flush()
    assert data["meta"]["bosses_defeated"]["natttroll"] == 1
    assert m.silver == 136
    assert m.weapon_requirement_met("slongva")


def test_purchase_event_sent():
    bus = EventBus()
    m, _ = _meta(1000, bus)
    log = _record(bus, "purchase")
    m.buy_garment("trefill")
    m.buy_weapon("sax")
    m.buy_weapon("slongva")                           # skilyrði ekki uppfyllt: ekkert sent
    bus.flush()
    assert [d for _, d in log] == [
        {"kind": "garment", "id": "trefill", "cost": 30},
        {"kind": "weapon", "id": "sax", "cost": 150},
    ]


def test_intro_and_hint_seen():
    m, data = _meta()
    assert not m.intro_seen("natttroll")
    m.mark_intro_seen("natttroll")
    m.mark_intro_seen("natttroll")
    assert m.intro_seen("natttroll") and not m.intro_seen("gryla")
    assert data["meta"]["intros_seen"] == ["natttroll"]
    assert not m.hint_seen("oil_low")
    m.mark_hint_seen("oil_low")
    assert m.hint_seen("oil_low") and data["meta"]["hints_seen"] == ["oil_low"]


def test_garments_do_not_touch_lamp_config():
    # Flíkur breyta margföldurum, ekki gildum í config (kafli 23 er óbreytt).
    m, data = _meta()
    data["meta"]["garments"]["hufa"] = 3
    assert LAMP["drain_per_s"] * m.stat("drain_mult", 1.0) == pytest.approx(0.34)
    assert LAMP["drain_per_s"] == 0.4
