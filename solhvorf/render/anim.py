"""Hreyfimyndir vera (áfangi 2, P02): rammar búnir til úr myndunum sem eru til.

Engin ný grid. Úr grunnmynd veru (Surface úr `AssetFactory.sprite`, með 1 px
útlínu) verða til rammar með fáum, skömmtuðum aðgerðum:

- fótaskipti: neðsta bandið (fætur) lyftist um 1 px öðrum megin, eða
  helmingarnir gliðna um 1 px (skref),
- lampi: svæði lampans (Sunna) hliðrast lóðrétt um 1 px (sveifla),
- hala-bylgja: neðstu raðir svífandi vera hliðrast eftir fasa,
- halli: efri raðir hliðrast 1 px í hreyfiátt,
- squash og stretch: raðir/dálkar líkamans (ofan fóta) tvöfaldast eða falla
  út með nearest-vali, fest við fætur (neðri brún helst),
- upplausn (dauði): pixlar hverfa eftir föstu mynstri,
- snúningur um 45/90° (Sunna fellur á hliðina).

Hliðrun (dx, dy) er aðeins teiknistaða og ekki hluti myndarinnar. Rammar eru
geymdir í cache eftir upprunamynd (veikur lykill) og pose-lykli, svo eftir
upphitun verður engin ný Surface til í hverjum ramma. Pose-föllin hér eru hrein:
þau fá leiktíma (ms) og vegalengd (px), aldrei veggklukku.
"""

import math
import weakref
from typing import NamedTuple

import pygame

# ── Hreyfistílar per sprite-nafn (sjálfgefið: ganga) ──
WALK = "walk"           # ganga: fætur til skiptis, hopp, halli
HOVER = "hover"         # svif: sveimar upp og niður, faldurinn bylgjast
CRAWL = "crawl"         # skrið: teygist og hnyklast eftir vegalengd
TROT = "trot"           # brokk: fram- og afturfætur til skiptis, rugg
HOP = "hop"             # stökk: hnipra, stökk, lending
HEAVY = "heavy"         # þung skref (Bossar)

STYLES = {
    "sunna": WALK,
    "draugur": HOVER,
    "skotta": HOVER,
    "tilberi": CRAWL,
    "utilegumadur": WALK,
    "stufur": WALK,
    "ketkrokur": WALK,
    "kertasnikir": WALK,
    "hurdaskellir": WALK,
    "leppaludi": WALK,
    "amma": WALK,
    "huldukona": WALK,
    "nykur": TROT,
    "skuggabaldur": TROT,
    "skoffin": HOP,
    "natttroll": HEAVY,
    "jolakottur": TROT,
    "gryla": HEAVY,
    "utburdur": CRAWL,          # áfangi 2, P17
    "sending": HOVER,           # áfangi 2, P17
    "haugbui": HEAVY,           # áfangi 2, P18
    "thorgeirsboli": TROT,      # áfangi 2, P22
}
DEFAULT_STYLE = WALK

# Verur sem teikna augu/yfirlag sjálfar með sprite_topleft + bob_offset (án þess
# að fara í gegnum anim): fá aðeins lóðrétta hliðrun svo augun skríði ekki.
# Tóm: allar verur teikna augu og yfirlag með blit_posed.
RIGID = frozenset()

# Svæði lampans í gridinu (x, y, w, h), án útlínu; hliðrast lóðrétt í göngu.
LAMP_REGIONS = {"sunna": (12, 8, 3, 5)}

# ── V11 · teiknaðir rammar: grunnnafn → {lykill stöðu: tuple grid-nafna} ──
# Gridin sjálf eru skráð í efnispökkum (Sunna: content/packs/v11_sunna.py, í
# EXTRA_SPRITES). V33 og V42 bæta við settum vera og Bossa úr sínum pökkum.
LOOKS = ("d", "u", "s")             # snýr fram, snýr baki í, á hlið (horfir til hægri)


def _sunna_frameset():
    fs = {}
    for look in LOOKS:
        fs[f"{look}_idle"] = tuple(f"sunna_{look}_idle_{i}" for i in range(2))
        fs[f"{look}_walk"] = tuple(f"sunna_{look}_walk_{i}" for i in range(4))
        fs[f"{look}_atk"] = tuple(f"sunna_{look}_atk_{i}" for i in range(2))
        fs[f"{look}_dash"] = (f"sunna_{look}_dash",)
    fs["hurt"] = ("sunna_hurt",)
    fs["flare"] = ("sunna_flare_0", "sunna_flare_1")
    fs["death"] = tuple(f"sunna_death_{i}" for i in range(4))
    return fs


FRAMESETS: dict[str, dict] = {"sunna": _sunna_frameset()}


def pick(name, key, i=0):
    """Grid-nafn ramma `i` í stöðunni `key` úr setti `name` (i fer í hring); grunnnafnið
    `name` ef settið eða staðan er ekki til."""
    frames = FRAMESETS.get(name, {}).get(key)
    if not frames:
        return name
    return frames[int(i) % len(frames)]


# ── Tölur hreyfinganna (útlit eingöngu) ──
STRIDE_PX = {WALK: 6.0, TROT: 5.0, CRAWL: 4.0, HOP: 6.0, HEAVY: 9.0}
BREATH_MS = 1600            # kyrr: andardráttur
HEAVY_BREATH_MS = 2400      # Bossar: þungur andardráttur
HOVER_MS = 1100             # svif: ein sveifla upp og niður
WAVE_MS_MOVING = 110        # bylgja faldsins á ferð (ms á fasa)
WAVE_MS_IDLE = 200
WAVE_OFFSETS = (0, 1, 0, -1)
LEAN_FRACTION = 0.4         # efstu 40% hallast
WAVE_FRACTION = 0.3         # neðstu 30% bylgjast (svif)
MAX_LEGS_FRACTION = 0.4
MAX_SHIFT_PX = 4            # sjónræn hliðrun er mest 4 px
SPAWN_MS = 240              # nýspawnuð vera sprettur upp á 240 ms
SPAWN_STEPS = 4
DEATH_STEPS = 4
TREMBLE_START = 0.25        # titringur hefst eftir 25% aðdraganda
TREMBLE_SLOW_MS = 90        # titringstíðni fer úr 90 ms ...
TREMBLE_FAST_MS = 30        # ... í 30 ms við lok aðdraganda
WOBBLE_MS = 150             # vankaður: riðar
SHIVER_MS = 50              # flótti: skelfur
LUNGE_MS = (90, 200)        # árás: 3 px fram í 90 ms, svo 2 px til 200 ms, svo 1 px
RECOVER_SETTLE_MS = 140

_DISSOLVE_LEVELS = 4
_EMPTY = (0, 0, 0, 0)


class Pose(NamedTuple):
    dw: int = 0         # breidd + dw px (dálkar líkamans)
    dh: int = 0         # hæð + dh px (raðir ofan fóta)
    lift: int = 0       # −1: vinstri fótur lyftist, 1: hægri
    spread: int = 0     # 1: fætur gliðna um 1 px hvor
    lean: int = 0       # efri raðir hliðrast um lean px
    wave: int = -1      # fasi hala-bylgju 0–3, −1 = engin
    dissolve: int = 0   # 0–3: fjórðungar pixla horfnir
    rot: int = 0        # snúningur í 45° skrefum (+ = réttsælis)
    lamp: int = 0       # lampinn hliðrast lóðrétt
    dx: int = 0         # teiknihliðrun (px)
    dy: int = 0

    def image_key(self):
        return tuple(self[:9])

    def shifted(self, dx=0, dy=0):
        return self._replace(dx=clamp_shift(self.dx + dx), dy=clamp_shift(self.dy + dy))


NEUTRAL = Pose()
_NEUTRAL_KEY = NEUTRAL.image_key()


def clamp_shift(v):
    return max(-MAX_SHIFT_PX, min(MAX_SHIFT_PX, int(v)))


def sign(v):
    return 1 if v > 1e-9 else (-1 if v < -1e-9 else 0)


def style_of(name):
    return STYLES.get(name, DEFAULT_STYLE)


# ══ Rúmfræði sprite-sins ═══════════════════════════
class Geom(NamedTuple):
    w: int              # stærð myndarinnar með útlínu
    h: int
    top: int            # efsta röð innihalds (með útlínu)
    band_top: int       # efsta röð fótabandsins (með útlínu); h − 1 er neðsta
    split: int          # vinstri helmingur fóta: x < split
    legs: int           # fjöldi fótaraða (0 = engir fætur fundust)
    lean_rows: int      # raðir [0, lean_rows) hallast
    wave_top: int       # raðir [wave_top, h) bylgjast
    lamp: tuple | None  # (x, y, w, h) í myndhnitum, eða None
    keep_rows: frozenset = frozenset()   # raðir/dálkar augna: falla ekki út í kremju
    keep_cols: frozenset = frozenset()
    left: int = 1                        # fremsti/aftasti dálkur innihalds (myndhnit)
    right: int = 0


_geoms = {}


def geometry(assets, name, flip=False, elite=False):
    """Rúmfræði sprite-sins `name` (fætur, halli, lampi); í cache."""
    key = (name, bool(flip), bool(elite))
    g = _geoms.get(key)
    if g is None:
        g = _compute_geometry(assets, name, bool(flip), bool(elite))
        _geoms[key] = g
    return g


def _compute_geometry(assets, name, flip, elite):
    col = assets.sprite(name, flip=flip, elite=elite, outline=False)
    w0, h0 = col.get_size()
    opaque = [[col.get_at((x, y)).a > 0 for x in range(w0)] for y in range(h0)]
    rows = [y for y in range(h0) if any(opaque[y])]
    if not rows:
        return Geom(w0 + 2, h0 + 2, 0, h0, (w0 + 2) // 2, 0, 0, h0 + 1, None)
    top, bottom = rows[0], rows[-1]
    ch = bottom - top + 1
    lo, hi = int(w0 * 0.25), int(math.ceil(w0 * 0.75))

    def gaps(y):
        row = opaque[y]
        xs = [x for x, v in enumerate(row) if v]
        if not xs:
            return []
        return [x for x in range(max(lo, xs[0] + 1), min(hi, xs[-1])) if not row[x]]

    # Klofið: gat í neðstu tveimur röðunum sem hafa gat, næst miðju.
    gap_rows = [yy for yy in range(bottom, max(top - 1, bottom - 2), -1) if gaps(yy)]
    if gap_rows:
        counts = {}
        for yy in gap_rows:
            for x in gaps(yy):
                counts[x] = counts.get(x, 0) + 1
        cx = (w0 - 1) / 2.0
        split = max(sorted(counts), key=lambda x: (counts[x], -abs(x - cx)))
        legs = 0
        y = bottom
        max_legs = max(1, int(ch * MAX_LEGS_FRACTION))
        while y >= top and legs < max_legs and split in gaps(y):
            legs += 1
            y -= 1
        legs = max(1, legs)
        leg_top = bottom - legs + 1
    else:
        legs = 0
        leg_top = bottom - max(1, ch // 8) + 1
        split = w0 // 2
    W, H = w0 + 2, h0 + 2
    top_i = top + 1
    lean_rows = top_i + max(1, int(round(ch * LEAN_FRACTION)))
    wave_top = bottom + 1 - max(2, int(round(ch * WAVE_FRACTION))) + 1
    lamp = None
    region = LAMP_REGIONS.get(name)
    if region is not None and not elite:
        x, y0, rw, rh = region
        rx, ry, rw, rh = x, y0, rw + 2, rh + 2      # útlínuhringurinn með
        if flip:
            rx = W - rx - rw
        lamp = (rx, ry, rw, rh)
    eyes = assets.sprite(name, flip=flip, elite=elite, eyes=True)
    keep_rows, keep_cols = set(), set()
    for yy in range(eyes.get_height()):
        for xx in range(eyes.get_width()):
            if eyes.get_at((xx, yy)).a:
                keep_rows.add(yy)
                keep_cols.add(xx)
    cols = [x for x in range(w0) if any(opaque[y][x] for y in range(h0))]
    return Geom(W, H, top_i, leg_top + 1, split + 1, legs, lean_rows, wave_top, lamp,
                frozenset(keep_rows), frozenset(keep_cols), cols[0] + 1, cols[-1] + 1)


# ══ Rammar ═════════════════════════════════════════
_frames = weakref.WeakKeyDictionary()
_counter = {"built": 0, "entries": 0}
ANIM_CACHE_MAX = 4096       # P26: þak á fjölda ramma í cache (allar upprunamyndir)


def cache_size():
    """Fjöldi ramma í cache (allar upprunamyndir)."""
    return sum(len(d) for d in list(_frames.values()))


def build_count():
    """Hve oft rammi hefur verið búinn til (ný Surface) frá ræsingu."""
    return _counter["built"]


def clear_cache():
    _frames.clear()
    _counter["entries"] = 0


def _make_room():
    """P26: þak á cache. "entries" er efri mörk (veikar færslur geta horfið); þegar þau ná
    þakinu er raunstærðin talin og cache-ið tæmt aðeins ef hún nær því líka. Rammar eru
    hrein föll af (mynd, staða), svo þeir verða til aftur eins."""
    if _counter["entries"] < ANIM_CACHE_MAX:
        return
    size = cache_size()
    _counter["entries"] = size
    if size >= ANIM_CACHE_MAX:
        clear_cache()


def frame(src, pose, geom=None):
    """(mynd, ox, oy): rammi úr `src` í stöðunni `pose`. (ox, oy) er hliðrun efra
    vinstra horns miðað við `src` (fest við fætur og miðju); dx/dy pose eru EKKI
    með. Óbreytt staða skilar `src` sjálfri."""
    key = pose.image_key()
    if key == _NEUTRAL_KEY:
        return src, 0, 0
    per = _frames.get(src)
    hit = None if per is None else per.get(key)
    if hit is None:
        _make_room()
        per = _frames.get(src)
        if per is None:
            per = {}
            _frames[src] = per
        hit = _build(src, pose, geom)
        per[key] = hit
        _counter["built"] += 1
        _counter["entries"] += 1
    return hit


def _shift_block(img, rect, dx, dy):
    x, y, w, h = rect
    r = pygame.Rect(x, y, w, h).clip(img.get_rect())
    if r.w <= 0 or r.h <= 0:
        return
    piece = img.subsurface(r).copy()
    img.fill(_EMPTY, r)
    img.blit(piece, (r.x + dx, r.y + dy))


def _spread_pick(items, k):
    """k stök úr items, dreifð jafnt (miðjusett)."""
    n = len(items)
    return {items[int((i + 0.5) * n / k)] for i in range(k)} if k > 0 else set()


def _mapping(n, start, end, delta, keep=frozenset(), prefer=None):
    """Röðun [0, n) → upprunaraðir: í svæðinu [start, end) falla |delta| raðir út
    (delta < 0) eða tvöfaldast (delta > 0), dreift jafnt og helst utan `keep`
    (augu); utan svæðisins óbreytt."""
    region = list(range(start, end))
    if not region or delta == 0:
        return list(range(n))
    k = min(abs(delta), len(region) - 1) if delta < 0 else delta
    cands = []
    if prefer is not None:
        cands = [r for r in region if r not in keep and prefer[0] <= r < prefer[1]]
    if len(cands) < min(k, len(region)):
        cands = [r for r in region if r not in keep]
    if len(cands) < min(k, len(region)):
        cands = region
    out = list(range(0, start))
    if delta < 0:
        drop = _spread_pick(cands, k)
        out += [r for r in region if r not in drop]
    else:
        reps = {}
        for i in range(k):
            r = cands[int((i + 0.5) * len(cands) / k) % len(cands)]
            reps[r] = reps.get(r, 0) + 1
        for r in region:
            out += [r] * (1 + reps.get(r, 0))
    return out + list(range(end, n))


def _build(src, pose, geom):
    W, H = src.get_size()
    img = src.copy()
    g = geom if (geom is not None and geom.w == W and geom.h == H) else None
    if g is not None:
        if pose.lamp and g.lamp is not None:
            _shift_block(img, g.lamp, 0, pose.lamp)
        if pose.lift and g.band_top < H - 1:
            x0, x1 = (0, g.split) if pose.lift < 0 else (g.split, W)
            r = pygame.Rect(x0, g.band_top + 1, x1 - x0, H - g.band_top - 1)
            piece = img.subsurface(r).copy()
            img.fill(_EMPTY, (x0, g.band_top, x1 - x0, H - g.band_top))
            img.blit(piece, (x0, g.band_top))
        if pose.spread:
            hb = H - g.band_top
            _shift_block(img, (0, g.band_top, g.split, hb), -pose.spread, 0)
            _shift_block(img, (g.split, g.band_top, W - g.split, hb), pose.spread, 0)
        if pose.wave >= 0:
            for r in range(g.wave_top, H):
                off = WAVE_OFFSETS[(pose.wave + r - g.wave_top) % 4]
                if off:
                    _shift_block(img, (0, r, W, 1), off, 0)
        if pose.lean:
            _shift_block(img, (0, 0, W, g.lean_rows), pose.lean, 0)
    band_top = g.band_top if g is not None else H - 1
    if pose.dh:
        # Efsta röð innihalds og útlínan haldast; raðirnar þar á milli og fótanna breytast.
        r0 = g.top + 1 if g is not None else 1
        rows = _mapping(H, r0, max(r0, band_top), pose.dh, g.keep_rows if g else frozenset(),
                        (g.lean_rows, band_top) if g is not None else None)
        out = pygame.Surface((W, len(rows)), pygame.SRCALPHA)
        out.fill(_EMPTY)
        for i, r in enumerate(rows):
            out.blit(img, (0, i), (0, r, W, 1))
        img = out
    if pose.dw:
        h2 = img.get_height()
        c0, c1 = (g.left + 1, g.right) if g is not None else (1, W - 1)
        cols = _mapping(W, c0, max(c0, c1), pose.dw, g.keep_cols if g else frozenset())
        out = pygame.Surface((len(cols), h2), pygame.SRCALPHA)
        out.fill(_EMPTY)
        for i, c in enumerate(cols):
            out.blit(img, (i, 0), (c, 0, 1, h2))
        img = out
    if pose.dissolve:
        level = max(0, min(_DISSOLVE_LEVELS - 1, pose.dissolve))
        w2, h2 = img.get_size()
        for y in range(h2):
            for x in range(w2):
                if _dither(x, y) < level and img.get_at((x, y)).a:
                    img.set_at((x, y), _EMPTY)
    w2, h2 = img.get_size()
    ox, oy = (W - w2) // 2, H - h2
    if pose.rot:
        before = img.get_bounding_rect()
        img = pygame.transform.rotate(img, -45 * pose.rot)
        after = img.get_bounding_rect()
        wr = img.get_width()
        ox = (W - wr) // 2
        oy = (oy + before.bottom) - after.bottom
    return img, ox, oy


def _dither(x, y):
    """Fast 4-stiga mynstur (0–3) fyrir upplausn; dreift jafnt yfir 2 × 2 reiti."""
    h = ((x * 73856093) ^ (y * 19349663)) & 0xFFFF
    return ((x & 1) * 2 + (y & 1) + (h >> 3)) % 4


# ══ Pose-föll (hrein) ══════════════════════════════
def walk_cycle(dist, stride):
    """(lift, spread, dy, lamp) eftir vegalengd: vinstri upp, skref, hægri upp, skref."""
    ph = int(dist // stride) % 4
    return ((-1, 0, -1, 0), (0, 1, 0, 1), (1, 0, -1, 0), (0, 1, 0, -1))[ph]


def breath_dh(ms, heavy=False):
    if heavy:
        ph = int((ms % HEAVY_BREATH_MS) / HEAVY_BREATH_MS * 4)
        return (0, 1, 2, 1)[ph]
    ph = (ms % BREATH_MS) / BREATH_MS
    return 1 if 0.25 <= ph < 0.75 else 0


def hover_dy(ms):
    return int(round(-1.0 - math.sin(2 * math.pi * (ms % HOVER_MS) / HOVER_MS)))


def locomotion(style, moving, dist, ms, mdx=0.0, heavy=False):
    """Pose á ferð eða í kyrrstöðu fyrir hreyfistílinn."""
    lean = sign(mdx) if moving else 0
    if style == HOVER:
        wave = int(ms // (WAVE_MS_MOVING if moving else WAVE_MS_IDLE)) % 4
        return Pose(lean=lean, wave=wave, dy=hover_dy(ms))
    if not moving:
        b = breath_dh(ms, heavy or style == HEAVY)
        if style == CRAWL:
            return Pose(dw=b)
        return Pose(dh=b)
    stride = STRIDE_PX.get(style, STRIDE_PX[WALK])
    if style == CRAWL:
        ph = int(dist // stride) % 4
        dw, dh = ((2, -1), (0, 0), (-1, 1), (0, 0))[ph]
        return Pose(dw=dw, dh=dh)
    if style == HOP:
        ph = int(dist // stride) % 4
        dw, dh, dy = ((1, -1, 0), (-1, 1, -3), (0, 0, -2), (2, -2, 0))[ph]
        return Pose(dw=dw, dh=dh, dy=dy, lean=lean)
    if style == TROT:
        ph = int(dist // stride) % 4
        lift, dy, ln = ((-1, -1, lean), (0, 0, 0), (1, -1, lean), (0, 0, 0))[ph]
        return Pose(lift=lift, spread=1 if ph % 2 else 0, dy=dy, lean=ln)
    lift, spread, dy, lamp = walk_cycle(dist, stride)
    if style == HEAVY:
        # Þungt skref: hærra hopp og kremja við lendingu.
        return Pose(lift=lift, spread=spread, dy=2 * dy, dh=-1 if spread else 0, lean=lean)
    return Pose(lift=lift, spread=spread, dy=dy, lamp=lamp, lean=lean)


def tremble(state_ms, t):
    """±1 px titringur sem hraðar á sér eftir því sem aðdragandinn líður (t 0–1)."""
    if t < TREMBLE_START:
        return 0
    period = TREMBLE_SLOW_MS + (TREMBLE_FAST_MS - TREMBLE_SLOW_MS) * min(1.0, t)
    return 1 if int(state_ms // max(1.0, period)) % 2 else -1


def windup_pose(state_ms, total_ms, big=1, base=NEUTRAL):
    """Aðdragandi: hniprar sig saman (lægri og breiðari) og titrar æ meira."""
    t = min(1.0, state_ms / max(1.0, total_ms))
    deep = 1 if t < 0.5 else 2
    return base._replace(dh=-deep * big, dw=(deep - 1) * big, lift=0, spread=0, lean=0,
                         wave=-1, lamp=0, dx=tremble(state_ms, t),
                         dy=0 if base.wave < 0 else base.dy)


def stretch_toward(dx, dy, big=1):
    """(dw, dh) teygja í stefnu (dx, dy)."""
    if abs(dx) >= abs(dy):
        return 2 * big, -1 * big
    return -1 * big, 2 * big


def attack_pose(direction, state_ms, big=1, base=NEUTRAL, recoil=False):
    """Árás: teygist og stekkur fram (mest 4 px) í árásarátt; recoil: dregur sig til baka."""
    ux, uy = direction
    n = math.hypot(ux, uy)
    if n <= 1e-9:
        ux, uy = 1.0, 0.0
    else:
        ux, uy = ux / n, uy / n
    if recoil:
        return base._replace(dx=clamp_shift(round(-ux)), dy=clamp_shift(round(-uy)),
                             lean=-sign(ux), lift=0, spread=0, dh=-1 * big, wave=-1, lamp=0)
    length = 3 if state_ms < LUNGE_MS[0] else (2 if state_ms < LUNGE_MS[1] else 1)
    dw, dh = stretch_toward(ux, uy, big)
    return base._replace(dw=dw, dh=dh, lean=sign(ux), lift=0, spread=0, wave=-1, lamp=0,
                         dx=clamp_shift(round(ux * length)),
                         dy=clamp_shift(round(uy * length)))


def wobble_pose(ms, base=NEUTRAL):
    """Vankaður: riðar fram og aftur."""
    return base._replace(lean=(-1, 0, 1, 0)[int(ms // WOBBLE_MS) % 4], dh=-1, lift=0,
                         spread=0, wave=-1, lamp=0)


def shiver_dx(ms):
    return 1 if int(ms // SHIVER_MS) % 2 else -1


def hit_pose(base=NEUTRAL, big=1):
    """Högg: kremst snöggt."""
    return base._replace(dh=-2 * big, dw=2 * big, lift=0, spread=0, lean=0, wave=-1, lamp=0)


def spawn_pose(ms, size):
    """Nýspawnuð vera sprettur upp úr litlu (skammtað í SPAWN_STEPS)."""
    q = min(SPAWN_STEPS, int(ms / SPAWN_MS * SPAWN_STEPS))
    left = 1.0 - q / SPAWN_STEPS
    return Pose(dh=-int(round(size * 0.35 * left)), dw=-int(round(size * 0.25 * left)))


def death_pose(t, size, big=1):
    """Dauði: kremst saman og leysist upp (t 0–1, skammtað)."""
    q = min(DEATH_STEPS - 1, int(max(0.0, t) * DEATH_STEPS))
    f = (q + 1) / DEATH_STEPS
    return Pose(dh=-int(round(size * 0.55 * f)), dw=int(round(size * 0.2 * f)),
                dissolve=min(3, q))


def recover_pose(state_ms, base, big=1):
    if state_ms < RECOVER_SETTLE_MS:
        return base._replace(dh=-1 * big, lift=0, spread=0, lean=0, wave=-1, lamp=0)
    return base
