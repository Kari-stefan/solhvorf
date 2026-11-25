"""Easing-föll (kafli 16: damage numbers dofna með ease_out_cubic).

Hrein föll á bilinu 0..1; t er klemmt í [0, 1].
"""


def _clamp(t):
    t = float(t)
    if t < 0.0:
        return 0.0
    if t > 1.0:
        return 1.0
    return t


def linear(t):
    return _clamp(t)


def ease_out_cubic(t):
    t = _clamp(t)
    u = 1.0 - t
    return 1.0 - u * u * u


def ease_in_cubic(t):
    t = _clamp(t)
    return t * t * t


def ease_in_out_cubic(t):
    t = _clamp(t)
    if t < 0.5:
        return 4.0 * t * t * t
    u = -2.0 * t + 2.0
    return 1.0 - u * u * u / 2.0
