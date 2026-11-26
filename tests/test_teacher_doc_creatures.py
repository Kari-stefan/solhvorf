"""D4 · myndir af verum, vopnum og táknum (tools/teacher_doc/creatures.py)."""
import importlib.util
import io
import os
import time
from pathlib import Path

import pytest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _load_module():
    path = ROOT / "tools" / "teacher_doc" / "creatures.py"
    spec = importlib.util.spec_from_file_location("teacher_doc_creatures_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


cr = _load_module()

from solhvorf.config import BOSSES, COLORS, ENEMIES, GARMENTS, PALETTE, RUNES, WEAPONS  # noqa: E402
from solhvorf.config import RARITY_COLORS, STAVE_GLYPHS  # noqa: E402
from solhvorf.entities.bosses import BOSS_CLASSES  # noqa: E402
from solhvorf.entities.enemies import ENEMY_CLASSES  # noqa: E402
from solhvorf.render.assets import AssetFactory, sprite_data  # noqa: E402
from solhvorf.sprites import EXTRA_SPRITES, SPRITES  # noqa: E402

ALL_CREATURES = list(ENEMIES) + list(BOSSES)


def load(data):
    assert isinstance(data, bytes)
    assert data.startswith(PNG_MAGIC)
    return pygame.image.load(io.BytesIO(data), "x.png")


def pixels(surf):
    w, h = surf.get_size()
    return [tuple(surf.get_at((x, y))) for y in range(h) for x in range(w)]


def opaque(surf):
    return sum(1 for p in pixels(surf) if p[3] > 0)


def colors(surf):
    return {p for p in pixels(surf) if p[3] > 0}


@pytest.fixture(scope="module")
def factory():
    cr._ensure()
    return AssetFactory()


# ── ids ───────────────────────────────────────────
def test_ids_cover_every_category():
    got = cr.ids()
    assert set(got) == {"creature", "weapon", "garment", "rune", "stave", "sprite"}
    assert got["creature"] == ALL_CREATURES
    assert len(got["creature"]) == len(ENEMIES) + len(BOSSES)
    assert got["weapon"] == list(WEAPONS)
    assert got["garment"] == list(GARMENTS)
    assert got["rune"] == list(RUNES)
    assert got["stave"] == list(STAVE_GLYPHS)
    assert set(got["sprite"]) == set(SPRITES) | set(EXTRA_SPRITES)


# ── Verur ─────────────────────────────────────────
@pytest.mark.parametrize("cid", ALL_CREATURES)
def test_creature_matches_game_image_at_scale_1(cid, factory):
    """creature(id, 1) er nákvæmlega mynd AssetFactory (með 1 px gegnsæju lofti)."""
    name = cr.creature_sprite_name(cid)
    game = factory.sprite(name)
    img = load(cr.creature(cid, 1))
    gw, gh = game.get_size()
    assert img.get_size() == (gw + 2 * cr.PAD, gh + 2 * cr.PAD)
    inner = img.subsurface((cr.PAD, cr.PAD, gw, gh))
    assert pixels(inner) == pixels(game)
    # loftið utan um er alveg gegnsætt
    w, h = img.get_size()
    border = [img.get_at((x, y)) for x in range(w) for y in (0, h - 1)]
    border += [img.get_at((x, y)) for y in range(h) for x in (0, w - 1)]
    assert all(c.a == 0 for c in border)


def test_draugur_is_exactly_asset_factory_sprite(factory):
    img = load(cr.creature("draugur", scale=1))
    game = factory.sprite("draugur")
    inner = img.subsurface((1, 1, *game.get_size()))
    assert pixels(inner) == pixels(game)


@pytest.mark.parametrize("cid", ALL_CREATURES)
def test_sprite_name_comes_from_the_creature_class(cid):
    """Nafnið er lesið af eintaki klasans; án sérmeðferðar er það id verunnar."""
    cls = BOSS_CLASSES.get(cid) if cid in BOSSES else ENEMY_CLASSES[cid]
    assert cls is not None
    name = cr.creature_sprite_name(cid)
    assert name in SPRITES or name in EXTRA_SPRITES
    default = getattr(cls, "boss_id", None) if cid in BOSSES else cls.enemy_id
    assert name == default == cid


def test_elite_hurdaskellir_is_leppaludi(factory):
    assert cr.creature_sprite_name("hurdaskellir", elite=True) == "leppaludi"
    img = load(cr.creature("hurdaskellir", 1, elite=True))
    game = factory.sprite("leppaludi", elite=True)
    assert img.get_size() == (game.get_width() + 2, game.get_height() + 2)


@pytest.mark.parametrize("cid", ALL_CREATURES)
def test_creature_dark_is_eyes_layer_only(cid, factory):
    light = load(cr.creature(cid, 2))
    dark = load(cr.creature_dark(cid, 2))
    assert dark.get_size() == light.get_size()
    n_dark, n_light = opaque(dark), opaque(light)
    assert n_dark < n_light
    grid = sprite_data(cr.creature_sprite_name(cid))["grid"]
    eye_px = sum(row.count("*") for row in grid)
    assert n_dark == eye_px * 4            # augnapixlarnir einir, stækkaðir × 2
    assert cr.has_eyes(cid) == (eye_px > 0)
    # sama mynd og leikurinn setur á emissive-lagið
    game = factory.sprite(cr.creature_sprite_name(cid), eyes=True)
    one = load(cr.creature_dark(cid, 1))
    assert pixels(one.subsurface((1, 1, *game.get_size()))) == pixels(game)


def test_creatures_with_eyes_show_something_in_the_dark():
    with_eyes = [c for c in ALL_CREATURES if cr.has_eyes(c)]
    assert "draugur" in with_eyes and "jolakottur" in with_eyes
    for cid in with_eyes:
        assert opaque(load(cr.creature_dark(cid, 1))) > 0


def test_bosses_are_larger_than_enemies():
    biggest_enemy = max(load(cr.creature(e, 1)).get_height() for e in ENEMIES)
    for b in BOSSES:
        assert load(cr.creature(b, 1)).get_height() > biggest_enemy


def test_scaling_is_nearest_neighbour():
    for cid in ("draugur", "jolakottur", "thorgeirsboli"):
        one = load(cr.creature(cid, 1))
        three = load(cr.creature(cid, 3))
        assert three.get_size() == (one.get_width() * 3, one.get_height() * 3)
        assert colors(three) <= colors(one)
        assert all(p[3] in (0, 255) for p in pixels(three))
        for y in range(one.get_height()):
            for x in range(one.get_width()):
                assert three.get_at((3 * x + 2, 3 * y + 1)) == one.get_at((x, y))


# ── Sprite, vopn, flíkur ──────────────────────────
@pytest.mark.parametrize("name", list(SPRITES) + list(EXTRA_SPRITES))
def test_every_sprite_renders(name, factory):
    img = load(cr.sprite(name, 1))
    game = factory.sprite(name)
    assert img.get_size() == (game.get_width() + 2, game.get_height() + 2)
    assert opaque(img) > 0


def test_sprite_flip_and_scale():
    a = load(cr.sprite("sunna", 2))
    b = load(cr.sprite("sunna", 2, flip=True))
    assert a.get_size() == b.get_size()
    assert pixels(pygame.transform.flip(a, True, False)) == pixels(b)


@pytest.mark.parametrize("wid", list(WEAPONS))
def test_weapons(wid, factory):
    img = load(cr.weapon(wid, 1))
    game = factory.sprite("w_" + wid)
    assert pixels(img.subsurface((1, 1, *game.get_size()))) == pixels(game)
    assert load(cr.weapon(wid)).get_width() == img.get_width() * 6


@pytest.mark.parametrize("gid", list(GARMENTS))
def test_garments(gid):
    from solhvorf.states.hub import GARMENT_SPRITES
    img = load(cr.garment(gid))
    assert opaque(img) > 0
    one = load(cr.sprite(GARMENT_SPRITES[gid], 1))
    assert img.get_size() == (one.get_width() * 4, one.get_height() * 4)


# ── Rúnir og galdrastafir ─────────────────────────
@pytest.mark.parametrize("rid", list(RUNES))
def test_runes(rid):
    img = load(cr.rune(rid))
    assert img.get_size() == (48, 48)
    assert opaque(img) > 0
    rc = pygame.Color(RARITY_COLORS[RUNES[rid]["rarity"]])
    assert (rc.r, rc.g, rc.b, 255) in colors(img)
    assert load(cr.rune(rid, 96)).get_size() == (96, 96)


@pytest.mark.parametrize("sid", list(STAVE_GLYPHS))
def test_staves(sid):
    img = load(cr.stave(sid))
    assert img.get_size() == (48, 48)
    assert opaque(img) > 0
    # skarpt: engin hálfgegnsæ brún (ekki mýkt)
    assert all(p[3] in (0, 255) for p in pixels(img))


# ── Paletta ───────────────────────────────────────
def test_palette():
    pal = cr.palette()
    chars = [p["char"] for p in pal if p["group"] == "palette"]
    assert chars == list(PALETTE)
    names = [p["name"] for p in pal if p["group"] == "ui"]
    assert names == list(COLORS)
    for p in pal:
        assert p["hex"].startswith("#") and len(p["hex"]) == 7
    k = next(p for p in pal if p["char"] == "k")
    assert k["hex"].upper() == PALETTE["k"].upper()


# ── Villur ────────────────────────────────────────
@pytest.mark.parametrize("fn", [cr.creature, cr.creature_dark, cr.weapon, cr.garment,
                                cr.rune, cr.stave, cr.sprite])
def test_unknown_id_raises_clear_keyerror(fn):
    with pytest.raises(KeyError) as e:
        fn("ekki_til")
    assert "ekki_til" in str(e.value) and "óþekkt" in str(e.value)


def test_bad_scale_raises():
    with pytest.raises(ValueError):
        cr.creature("draugur", 0)
    with pytest.raises(ValueError):
        cr.sprite("draugur", 1.5)


# ── Aukaföll og hraði ─────────────────────────────
def test_anim_strip_and_lineup():
    strip = load(cr.anim_strip("draugur", frames=6, scale=1))
    cells = cr.anim_strip_surfaces("draugur", 6)
    cw, ch = cells[0].get_size()
    assert strip.get_size() == (6 * cw + 5 * cr.STRIP_GAP, ch)
    assert len({tuple(pixels(c)) for c in cells}) > 1          # rammarnir eru ólíkir
    for cid in ALL_CREATURES:
        assert opaque(load(cr.anim_strip(cid, 4, 1))) > 0
    ids = ["draugur", "nykur", "natttroll"]
    line = load(cr.lineup(ids, scale=1, gap=6))
    imgs = [load(cr.creature(c, 1)) for c in ids]
    assert line.get_width() == sum(i.get_width() for i in imgs) + 12
    assert line.get_height() == max(i.get_height() for i in imgs)
    # neðri brún allra á sömu línu: hver mynd er límd neðst í lineup
    x = 0
    for img in imgs:
        w, h = img.get_size()
        part = line.subsurface((x, line.get_height() - h, w, h))
        assert pixels(part) == pixels(img)
        x += w + 6
    assert load(cr.lineup(ids, scale=2, dark=True)).get_size() == (line.get_width() * 2,
                                                                    line.get_height() * 2)


def test_cached_calls_are_fast():
    cr.creature("gryla", 6)
    cr.rune("fe")
    t = time.perf_counter()
    for _ in range(20):
        cr.creature("gryla", 6)
        cr.rune("fe")
    assert (time.perf_counter() - t) / 20 < 0.05
