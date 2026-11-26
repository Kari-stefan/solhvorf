"""Myndir af verum, vopnum og táknum fyrir hönnunarskjal kennarans (D4).

Regla skjalsins: allt er teiknað úr `solhvorf/sprites.py` með KÓÐA LEIKSINS, ekki
endurteiknað. Hér er því aðeins kallað á föll leiksins:

- `render.assets.AssetFactory.sprite(name, ...)`: grid → mynd með 1 px útlínu
  (`OUTLINE`), augun í `eye`-lit gridsins; `eyes=True` gefur augnalagið sem leikurinn
  setur á emissive-lagið (það eina sem sést af óupplýstri veru); `elite=True` er
  Elite-útgáfan (stærri, gyllt útlína).
- Sprite-nafn veru: búin til eintak af klasa verunnar (`ENEMY_CLASSES`,
  `BOSS_CLASSES`) með tómum heimi og eigindin `sprite` lesin, eins og leikurinn gerir.
- `render.anim.locomotion` / `anim.frame` / `anim.geometry`: rammar hreyfimyndar.
- `ui.glyphs.glyph_image`: rúnatáknin (þykk strik, ljósari kjarni) í lit rarity.
- `addons.staves.stave_glyph_image`: galdrastafirnir í lit HUD-táknanna.
- Vopn: `w_<id>` (Vopnakistan, `states/hub.py`); flíkur: `hub.GARMENT_SPRITES`.

Allt skilar PNG sem `bytes`. Stækkun er alltaf heiltölu næsta-nágranna
(`pygame.transform.scale`), aldrei mýkt. Utan um hverja sprite-mynd er 1 px
(× scale) gegnsætt loft. Niðurstöður eru í skyndiminni (dict) innan keyrslunnar.
"""

import io
import os
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame  # noqa: E402

from solhvorf import config  # noqa: E402

PAD = 1                     # px (× scale) af gegnsæju lofti utan um sprite-myndir
STRIP_GAP = 2               # px (× scale) milli ramma í anim_strip
STRIP_SHIFT = 4             # anim.MAX_SHIFT_PX: rammar hliðrast mest svona mikið

_png_cache = {}
_state = {}


# ── Uppsetning ────────────────────────────────────
def _ensure():
    """pygame (dummy), AssetFactory leiksins og flokkar; einu sinni."""
    if _state:
        return _state
    if not pygame.get_init():
        pygame.init()
    if pygame.display.get_surface() is None:
        pygame.display.set_mode((1, 1))
    from solhvorf.render.assets import AssetFactory
    _state["assets"] = AssetFactory()
    return _state


def _assets():
    return _ensure()["assets"]


def _png(surf):
    buf = io.BytesIO()
    pygame.image.save(surf, buf, "image.png")
    return buf.getvalue()


def _cached(key, build):
    data = _png_cache.get(key)
    if data is None:
        data = _png(build())
        _png_cache[key] = data
    return data


def _check_scale(scale):
    if not isinstance(scale, int) or isinstance(scale, bool) or scale < 1:
        raise ValueError(f"scale verður að vera heiltala ≥ 1, ekki {scale!r}")
    return scale


def _padded(img, pad=PAD):
    w, h = img.get_size()
    out = pygame.Surface((w + 2 * pad, h + 2 * pad), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    out.blit(img, (pad, pad))
    return out


def _scaled(img, scale):
    if scale == 1:
        return img
    w, h = img.get_size()
    return pygame.transform.scale(img, (w * scale, h * scale))   # næsta-nágranna


def _unknown(kind, key, options):
    raise KeyError(f"óþekkt {kind}: {key!r}; til eru: {', '.join(options)}")


# ── Flokkar ───────────────────────────────────────
def _sprite_names():
    from solhvorf.sprites import EXTRA_SPRITES, SPRITES
    return list(SPRITES) + [k for k in EXTRA_SPRITES if k not in SPRITES]


def _creature_ids():
    return list(config.ENEMIES) + list(config.BOSSES)


def _stave_ids():
    return list(config.STAVE_GLYPHS)


def _garment_sprites():
    from solhvorf.states.hub import GARMENT_SPRITES
    return GARMENT_SPRITES


def ids():
    """Hvaða id eru til í hverjum flokki (í röð leiksins)."""
    return {
        "creature": _creature_ids(),
        "weapon": list(config.WEAPONS),
        "garment": list(config.GARMENTS),
        "rune": list(config.RUNES),
        "stave": _stave_ids(),
        "sprite": _sprite_names(),
    }


# ── Sprite-nafn veru eins og leikurinn finnur það ─
_sprite_name_cache = {}


def creature_class(enemy_id):
    """Klasi verunnar úr ENEMY_CLASSES / BOSS_CLASSES."""
    from solhvorf.entities.bosses import BOSS_CLASSES
    from solhvorf.entities.enemies import ENEMY_CLASSES
    if enemy_id in config.BOSSES and enemy_id in BOSS_CLASSES:
        return BOSS_CLASSES[enemy_id]
    if enemy_id in config.ENEMIES and enemy_id in ENEMY_CLASSES:
        return ENEMY_CLASSES[enemy_id]
    _unknown("vera", enemy_id, _creature_ids())


def creature_sprite_name(enemy_id, elite=False):
    """Nafn sprite-sins sem eintak af klasa verunnar ber (eigindin `sprite`), t.d.
    Hurðaskellir sem Elite → "leppaludi". Bossar hafa enga Elite-útgáfu."""
    key = (enemy_id, bool(elite))
    name = _sprite_name_cache.get(key)
    if name is not None:
        return name
    cls = creature_class(enemy_id)
    _ensure()
    from pygame.math import Vector2
    world = SimpleNamespace(floor=None, bus=None)
    if enemy_id in config.BOSSES:
        obj = cls(world, Vector2(0, 0))
    else:
        obj = cls(world, Vector2(0, 0), elite=bool(elite))
    name = obj.sprite
    _sprite_name_cache[key] = name
    return name


def _is_boss(enemy_id):
    return enemy_id in config.BOSSES


# ── Myndir ────────────────────────────────────────
def sprite_surface(name, flip=False, eyes=False, elite=False):
    """Mynd leiksins (AssetFactory.sprite) með 1 px lofti, í scale 1 (pygame.Surface)."""
    from solhvorf.render.assets import sprite_data
    try:
        sprite_data(name)
    except KeyError:
        _unknown("sprite", name, _sprite_names())
    img = _assets().sprite(name, flip=flip, eyes=eyes, elite=elite)
    return _padded(img)


def sprite(name, scale=6, flip=False):
    """Hvaða grid sem er úr SPRITES eða EXTRA_SPRITES, teiknað með AssetFactory."""
    _check_scale(scale)
    return _cached(("sprite", name, scale, bool(flip)),
                   lambda: _scaled(sprite_surface(name, flip=flip), scale))


def creature(enemy_id, scale=6, elite=False):
    """Veran eins og hún sést í ljósi (grunnmynd leiksins, snýr til hægri).
    `elite=True` (aukalega): Elite-útgáfan (ekki til fyrir Bossa)."""
    _check_scale(scale)
    elite = bool(elite) and not _is_boss(enemy_id)
    name = creature_sprite_name(enemy_id, elite)
    return _cached(("creature", enemy_id, scale, elite),
                   lambda: _scaled(sprite_surface(name, elite=elite), scale))


def creature_dark(enemy_id, scale=6, elite=False):
    """Veran utan ljóss: aðeins augnalagið (AssetFactory.sprite(..., eyes=True)), sem
    leikurinn teiknar á emissive-lagið; sama stærð og `creature`. Verur án augna í
    gridinu eru alveg ósýnilegar í myrkri (gegnsæ mynd)."""
    _check_scale(scale)
    elite = bool(elite) and not _is_boss(enemy_id)
    name = creature_sprite_name(enemy_id, elite)
    return _cached(("creature_dark", enemy_id, scale, elite),
                   lambda: _scaled(sprite_surface(name, eyes=True, elite=elite), scale))


def has_eyes(enemy_id):
    """True ef veran hefur augnapixla (`*`) í gridinu, þ.e. sést í myrkri."""
    from solhvorf.render.assets import sprite_data
    grid = sprite_data(creature_sprite_name(enemy_id))["grid"]
    return any("*" in row for row in grid)


def weapon_sprite_name(weapon_id):
    if weapon_id not in config.WEAPONS:
        _unknown("vopn", weapon_id, list(config.WEAPONS))
    return "w_" + weapon_id         # eins og Vopnakistan (states/hub.py)


def weapon(weapon_id, scale=6):
    _check_scale(scale)
    name = weapon_sprite_name(weapon_id)
    return _cached(("weapon", weapon_id, scale),
                   lambda: _scaled(sprite_surface(name), scale))


def garment_sprite_name(garment_id):
    sprites = _garment_sprites()
    if garment_id not in config.GARMENTS or garment_id not in sprites:
        _unknown("flík", garment_id, list(config.GARMENTS))
    return sprites[garment_id]


def garment(garment_id, scale=4):
    _check_scale(scale)
    name = garment_sprite_name(garment_id)
    return _cached(("garment", garment_id, scale),
                   lambda: _scaled(sprite_surface(name), scale))


def _glyph_width(size):
    return max(2, round(size / 12))


def rune_surface(rune_id, size=48):
    if rune_id not in config.RUNES or rune_id not in config.RUNE_GLYPHS:
        _unknown("rún", rune_id, list(config.RUNES))
    _ensure()
    from solhvorf.ui.glyphs import glyph_image, rarity_color
    width = _glyph_width(size)
    m = width                       # spássía svo strik og endar klippist ekki
    inner = (max(1, size - 2 * m), max(1, size - 2 * m))
    glyph = glyph_image(rune_id, inner, rarity_color(rune_id), width, None, 0.55,
                        max(1, width // 2))
    out = pygame.Surface((size, size), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    out.blit(glyph, (m, m))
    return out


def rune(rune_id, size=48):
    """Tákn rúnarinnar (ui.glyphs.glyph_image) í lit rarity, size × size."""
    _check_scale(size)
    return _cached(("rune", rune_id, size), lambda: rune_surface(rune_id, size))


def stave_surface(stave_id, size=48):
    if stave_id not in config.STAVE_GLYPHS:
        _unknown("galdrastafur", stave_id, _stave_ids())
    _ensure()
    from solhvorf.addons.staves import HUD_ICON_INK, stave_glyph_image
    width = max(2, round(size / 24))   # stafir eru þéttari en rúnir: grennri strik
    m = width
    inner = (max(1, size - 2 * m), max(1, size - 2 * m))
    glyph = stave_glyph_image(stave_id, inner, HUD_ICON_INK, width, 0.0, 1, ss=1)
    out = pygame.Surface((size, size), pygame.SRCALPHA)
    out.fill((0, 0, 0, 0))
    out.blit(glyph, (m, m))
    return out


def stave(stave_id, size=48):
    """Galdrastafurinn (addons.staves.stave_glyph_image, ss=1: skarpur) í gulli
    HUD-táknanna (COLORS["focus"]), size × size."""
    _check_scale(size)
    return _cached(("stave", stave_id, size), lambda: stave_surface(stave_id, size))


def palette():
    """Litir leiksins: PALETTE (í röð, group "palette") og COLORS (group "ui")."""
    out = []
    for ch, hx in config.PALETTE.items():
        out.append({"group": "palette", "char": ch, "name": ch, "hex": _hex(hx)})
    for name, hx in config.COLORS.items():
        out.append({"group": "ui", "char": None, "name": name, "hex": _hex(hx)})
    return out


def _hex(value):
    c = pygame.Color(value)
    return f"#{c.r:02X}{c.g:02X}{c.b:02X}"


# ── Aukaföll ──────────────────────────────────────
def anim_strip_surfaces(enemy_id, frames=6):
    """Rammar göngu/svifs verunnar (render.anim.locomotion + anim.frame, á ferð til
    hægri), hver á jafnstórum gegnsæjum fleti, fætur á sömu línu. Scale 1."""
    from solhvorf.render import anim
    name = creature_sprite_name(enemy_id)
    assets = _assets()
    img = assets.sprite(name)
    geom = anim.geometry(assets, name)
    style = anim.style_of(name)
    stride = anim.STRIDE_PX.get(style, anim.STRIDE_PX[anim.WALK])
    heavy = _is_boss(enemy_id)
    shift = STRIP_SHIFT
    w, h = img.get_size()
    cell = (w + 2 * shift + 2 * PAD, h + 2 * shift + 2 * PAD)
    out = []
    for i in range(frames):
        ms = i * anim.WAVE_MS_MOVING
        pose = anim.locomotion(style, True, i * stride, ms, mdx=1.0, heavy=heavy)
        frm, ox, oy = anim.frame(img, pose, geom)
        surf = pygame.Surface(cell, pygame.SRCALPHA)
        surf.fill((0, 0, 0, 0))
        surf.blit(frm, (PAD + shift + ox + pose.dx, PAD + shift + oy + pose.dy))
        out.append(surf)
    return out


def anim_strip(enemy_id, frames=6, scale=4):
    """`frames` rammar hreyfimyndarinnar hlið við hlið (STRIP_GAP px á milli)."""
    _check_scale(scale)
    _check_scale(frames)

    def build():
        cells = anim_strip_surfaces(enemy_id, frames)
        cw, ch = cells[0].get_size()
        strip = pygame.Surface((frames * cw + (frames - 1) * STRIP_GAP, ch), pygame.SRCALPHA)
        strip.fill((0, 0, 0, 0))
        for i, c in enumerate(cells):
            strip.blit(c, (i * (cw + STRIP_GAP), 0))
        return _scaled(strip, scale)
    return _cached(("anim_strip", enemy_id, frames, scale), build)


def lineup(ids_, scale=4, gap=6, dark=False):
    """Nokkrar verur í röð á einni mynd, neðri brúnir (fætur) á sömu línu.
    `gap` er bil í px fyrir stækkun; `dark=True`: augnalögin í stað veranna."""
    _check_scale(scale)
    ids_ = tuple(ids_)
    if not ids_:
        raise ValueError("lineup þarf a.m.k. eina veru")

    def build():
        imgs = [sprite_surface(creature_sprite_name(e), eyes=dark) for e in ids_]
        width = sum(i.get_width() for i in imgs) + gap * (len(imgs) - 1)
        height = max(i.get_height() for i in imgs)
        out = pygame.Surface((width, height), pygame.SRCALPHA)
        out.fill((0, 0, 0, 0))
        x = 0
        for img in imgs:
            out.blit(img, (x, height - img.get_height()))
            x += img.get_width() + gap
        return _scaled(out, scale)
    return _cached(("lineup", ids_, scale, gap, bool(dark)), build)


__all__ = ["sprite", "creature", "creature_dark", "weapon", "garment", "rune", "stave",
           "palette", "ids", "anim_strip", "lineup", "has_eyes", "creature_sprite_name",
           "sprite_surface"]
