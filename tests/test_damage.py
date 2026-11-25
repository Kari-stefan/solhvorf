"""compute_damage (kafli 9, „Reglur um damage“; kafli 27)."""

from solhvorf.combat.damage import compute_damage


def test_base():
    assert compute_damage(12) == 12


def test_bonus():
    assert compute_damage(12, bonus=0.2) == 14


def test_crit_doubles():
    assert compute_damage(12, crit=True) == 24


def test_draugur_in_dark_halves():
    assert compute_damage(12, dark_draugur=True) == 6


def test_vulnerable_doubles():
    assert compute_damage(12, vulnerable=2.0) == 24


def test_never_below_one():
    assert compute_damage(1, dark_draugur=True) == 1
    assert compute_damage(0) == 1
    assert compute_damage(1, vulnerable=0.1) == 1


def test_bonus_and_crit_together():
    # 12 × 1.2 × 2 = 28.8 → 29
    assert compute_damage(12, bonus=0.2, crit=True) == 29


def test_always_int():
    cases = [dict(), dict(bonus=0.2), dict(crit=True), dict(dark_draugur=True),
             dict(vulnerable=2.0), dict(bonus=0.33, crit=True, vulnerable=2.0, dark_draugur=True)]
    for base in (1, 7, 9, 12, 20, 26):
        for kw in cases:
            assert type(compute_damage(base, **kw)) is int
