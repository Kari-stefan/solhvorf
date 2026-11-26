"""V12 · Einn stíll á geislum: styrkur í heilum þrepum með 4 × 4 Bayer-dither.

Sama regla og bjarmi `addons/atmosphere.py` (`_shape`): heila þrepið undir styrknum,
og það næsta fyrir ofan þar sem brotið er yfir þröskuldi Bayer-fylkisins í (x, y).
Pixel art: aðeins heil þrep, engin slétt halli, engin checker-rönd.

    quantize(v, x, y, levels=8)    styrkur v (0–1) -> þrep 0 … levels − 1
    quantize_surface(gray, colors) gráskalamynd -> mynd í litum þrepanna (stórar
                                   myndir: uppflettitafla úr quantize, engin lykkja
                                   per pixil)
"""

import pygame

BAYER4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))
LEVELS = 8


def quantize(v, x, y, levels=LEVELS):
    """Styrkur v (0–1) -> eitt af `levels` þrepum (heiltala 0 … levels − 1) með 4 × 4
    Bayer-dither; styrkur þrepsins er i / (levels − 1)."""
    top = levels - 1
    if v <= 0.0:
        return 0
    if v >= 1.0:
        return top
    raw = v * top
    band = int(raw)
    if raw - band > (BAYER4[y & 3][x & 3] + 0.5) / 16.0:
        band += 1
    return band if band < top else top


_LUTS = {}


def _luts(levels):
    """Uppflettitöflur per Bayer-hólf: grágildi g (0–255) -> quantize(g / 255, x, y)."""
    hit = _LUTS.get(levels)
    if hit is None:
        hit = tuple(tuple(bytes(quantize(g / 255.0, bx, by, levels) for g in range(256))
                          for bx in range(4)) for by in range(4))
        _LUTS[levels] = hit
    return hit


def quantize_surface(gray, colors, dest=None):
    """Gráskalamynd (R-rásin er styrkurinn 0–255) -> mynd þar sem hver pixill er
    colors[quantize(R / 255, x, y, len(colors))]. Sama útkoma og quantize per pixil,
    reiknuð með uppflettitöflum og bætasneiðum (hratt fyrir stórar myndir).

    `dest` (sömu stærðar, án alpha) fær myndina ef gefið; annars ný Surface. Skilar
    myndinni."""
    levels = len(colors)
    if levels < 2:
        raise ValueError("quantize_surface þarf a.m.k. tvo liti")
    w, h = gray.get_size()
    red = pygame.image.tobytes(gray, "RGB")[0::3]
    luts = _luts(levels)
    out = bytearray(w * h)
    for y in range(h):
        row = red[y * w:(y + 1) * w]
        lrow = luts[y & 3]
        o = y * w
        for bx in range(4):
            part = row[bx::4]
            if part:
                out[o + bx:o + w:4] = part.translate(lrow[bx])
    idx = pygame.image.frombuffer(bytes(out), (w, h), "P")
    idx.set_palette([tuple(c)[:3] for c in colors])
    if dest is None:
        dest = pygame.Surface((w, h))
    dest.blit(idx, (0, 0))
    return dest


__all__ = ["BAYER4", "LEVELS", "quantize", "quantize_surface"]
