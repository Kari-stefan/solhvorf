"""Damage-formúlan (kafli 9, „Reglur um damage“): hreint fall, engin pygame-háð."""


def compute_damage(base, bonus=0.0, crit=False,
                   vulnerable=1.0, dark_draugur=False):
    d = int(base * (1 + bonus) * (2 if crit else 1)
            * vulnerable + 0.5)
    if dark_draugur:
        d //= 2
    return max(1, d)
