"""V13 · Pixel-letur og eitt viðmótskerfi (PLAN-V3.md, pakki V13).

Letrin tvö (ui/font_data.py), PixelFont (ui/pixelfont.py) með sameiginlegu skyndiminni,
vörpun leturstærða í AssetFactory.font, texti og HUD á 2 px neti og merki leiksins.
"""

import re

import pygame
import pytest

from solhvorf import content, strings
from solhvorf.config import COLORS, FIXED_DT, UI, WINDOW
from solhvorf.ui import pixelfont
from solhvorf.ui.font_data import FACES, SMATT, STORT
from solhvorf.ui.pixelfont import PixelFont

from _state_helpers import _hud, _hud_surface, _summary, game  # noqa: F401  (fixture)

FONT_SIZES = (14, 16, 18, 20, 22, 24, 26, 28, 30, 32, 36, 44, 72, 120)
TABLE_WIDTHS = {               # breiddir sem taflan í pakkalýsingunni festir
    "stort": {"i": 1, "l": 2, "m": 5, "w": 5},
    "smatt": {"i": 1, "l": 1, "m": 5, "w": 5},
}
TABLE_ROWS = {"stort": (11, 7, 5, 3), "smatt": (9, 5, 4, 2)}    # cell, cap, x, space
FORMAT_FIELD = re.compile(r"\{[^{}]*\}")


def _strings_of(value, out):
    if isinstance(value, str):
        out.append(value)
    elif isinstance(value, dict):
        for v in value.values():
            _strings_of(v, out)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for v in value:
            _strings_of(v, out)
    return out


def _displayed_texts():
    """Öll gildi í solhvorf.strings (líka efni sem pakkar skrá þar) og regluspjöld
    efnisskrárinnar, með {…} fjarlægt."""
    content.ensure_loaded()
    texts = []
    for name in dir(strings):
        if not name.startswith("_"):
            _strings_of(getattr(strings, name), texts)
    _strings_of(list(content.REGISTRY.cards.values()), texts)
    return [FORMAT_FIELD.sub("", t) for t in texts]


# ── Letrin ────────────────────────────────────────
def test_every_displayed_char_in_both_fonts():
    chars = set()
    for text in _displayed_texts():
        chars.update(ch for ch in text if ch not in "\n\t")
    assert len(chars) > 90
    for face in (STORT, SMATT):
        missing = sorted(ch for ch in chars if ch not in face["glyphs"])
        assert not missing, missing


def test_glyph_grids_well_formed():
    for name, face in FACES.items():
        cell, cap, x, space = TABLE_ROWS[name]
        assert (face["cell"], face["cap"], face["x"], face["space"], face["gap"]) == \
            (cell, cap, x, space, 1)
        for ch, grid in face["glyphs"].items():
            assert len(grid) == cell, (name, ch)
            widths = {len(row) for row in grid}
            assert len(widths) == 1 and widths.pop() >= 1, (name, ch)
            assert set("".join(grid)) <= {"#", "."}, (name, ch)
        for ch, w in TABLE_WIDTHS[name].items():
            assert len(face["glyphs"][ch][0]) == w, (name, ch)
        assert face["glyphs"][" "] == ["." * space] * cell
        # Íslensku stafirnir eru til og ólíkir grunnstafnum
        for a, b in zip("áéíóúýöÁÉÍÓÚÝÖ", "aeiouyoAEIOUYO"):
            assert face["glyphs"][a] != face["glyphs"][b], (name, a)


def _width_sum(face, text):
    return sum(len(face["glyphs"][ch][0]) for ch in text)


def test_no_kerning_gap(game):
    for size, face in ((22, STORT), (18, SMATT)):
        font = game.assets.font(size)
        for word in ("ekki", "SLOKKNAÐI"):
            assert font.size(word)[0] == 2 * (_width_sum(face, word) + len(word) - 1)
            assert font.size(word)[1] == 2 * face["cell"]
        assert font.get_height() == 2 * face["cell"]
        assert font.get_linesize() == 2 * (face["cell"] + 1)
        assert font.size("") == (0, 2 * face["cell"])


def test_render_cached_and_bounded(game):
    font = game.assets.font(22)
    color = (244, 239, 226)
    a = font.render("Silfur", True, color)
    assert font.render("Silfur", True, color) is a
    assert font.render("Silfur", False, pygame.Color(*color)) is a      # Color = tuple
    assert font.render("Silfur", True, (*color, 255)) is a
    assert font.render("Silfur", True, (1, 2, 3)) is not a
    assert a.get_size() == font.size("Silfur")
    small, big = game.assets.font(18).render("Silfur", True, color), \
        game.assets.font(44).render("Silfur", True, color)
    assert small is not big and big.get_height() > small.get_height()
    bg = font.render("Silfur", True, color, (0, 0, 0))
    assert bg is not a and bg.get_at((0, 0))[:3] == (0, 0, 0)
    # Unknown stafur: 1 px breiður kassi
    assert font.size("☃")[0] == 2 * pixelfont.UNKNOWN_W
    for i in range(600):
        font.render(f"texti {i}", True, color)
    assert pixelfont.cache_size() <= pixelfont.CACHE_MAX == 512
    # Myndin í cache er hrein: blekið í réttum lit, annað gegnsætt
    img = font.render("ekki", True, color)
    seen = {tuple(img.get_at((x, y))) for y in range(img.get_height())
            for x in range(img.get_width())}
    assert seen == {(*color, 255), (0, 0, 0, 0)}


def _font_cache_alphas():
    return {key: img.get_alpha() for key, img in pixelfont._CACHE.items()}


def test_render_result_not_mutated_by_callers(game):
    pixelfont.clear_cache()             # aðeins myndir sem þessi þrjú flæði teikna
    # HUD: borðinn dofnar (alpha < 255) og ábending með grunni
    hud, bus = _hud(game)
    hud.banner(strings.BANNERS["low_oil"])
    hud.update(0.0)
    hud.update((hud.banner_ms - 100) / 1000.0)
    assert 0 < hud.banner_alpha() < 255
    surf = pygame.Surface(WINDOW)
    hud.draw(surf, None, (0, 0), 0.0)
    # Game over: textinn birtist smám saman (alpha)
    from solhvorf.states.game_over import GameOverState
    game.stack.switch(GameOverState(game), summary=_summary())
    for _ in range(12):
        game.step_frame(FIXED_DT, [])
    # Atburðaspjald: niðurstöðulínan dofnar inn (set_alpha í _draw_result)
    from solhvorf import scenes
    scenes.discover()
    scenes.SCENES["ev_result"].func(game)
    for _ in range(4):
        game.step_frame(FIXED_DT, [])
    alphas = _font_cache_alphas()
    assert alphas
    bad = {k[2]: a for k, a in alphas.items() if a != 255}
    assert not bad, bad


def test_size_mapping_even_scales(game):
    from solhvorf.render.assets import font_face_for
    expected = {14: ("smatt", 2), 16: ("smatt", 2), 18: ("smatt", 2), 20: ("stort", 2),
                22: ("stort", 2), 24: ("stort", 2), 26: ("stort", 2), 28: ("stort", 2),
                30: ("stort", 2), 32: ("stort", 2), 36: ("stort", 4), 44: ("stort", 4),
                72: ("stort", 6), 120: ("stort", 8)}
    assert set(expected) == set(FONT_SIZES)
    for size in FONT_SIZES:
        font = game.assets.font(size)
        assert isinstance(font, PixelFont)
        assert (font.face, font.scale) == expected[size] == font_face_for(size)
        assert font.scale % 2 == 0
        assert font is game.assets.pixel_font(*expected[size])
    assert game.assets.font(18).size("Silfur")[1] == 18          # hástafir 10 px
    assert game.assets.font(22).size("Silfur")[1] == 22          # hástafir 14 px


def test_text_blits_on_2px_grid(game):
    from solhvorf.ui.widgets import draw_text
    surf = pygame.Surface(WINDOW)
    for size in FONT_SIZES:
        for text in ("Silfur", "ekki", "LJÓSIÐ SLOKKNAÐI", "1"):
            for pos in ((640, 150), (641, 151), (333, 77), (1248, 172)):
                for align in ("center", "left", "right"):
                    r = draw_text(surf, game.assets, text, pos, size, UI["text"], align)
                    assert r.x % 2 == 0 and r.y % 2 == 0, (size, text, pos, align)
                    assert r.size == game.assets.font(size).size(text)


# ── HUD á 2 px neti ───────────────────────────────
def _exempt_rects(hud):
    """Sprite-reitir ×HUD_SPRITE_SCALE (hjörtu, silfur, tákn í slots) eru undanskildir."""
    from solhvorf.ui import hud as hudmod
    from solhvorf.ui.layout import HUD, HUD_SPRITE_SCALE as K
    out = []
    for i in range(hudmod.heart_count(hud.max_hp)):
        r = hudmod.heart_rect(i)
        out.append(pygame.Rect(r.x - K, r.y - K, r.w + 2 * K, r.h + 2 * K))
    s = pygame.Rect(HUD["silver"]["rect"])
    out.append(pygame.Rect(s.x - K, s.y - K, 18 * K, 18 * K))
    icons = {"slot_lmb": "w_" + hud.weapon, "slot_rmb": "w_" + hud.weapon,
             "slot_flare": hudmod.FLARE_ICON, "slot_dash": hudmod.DASH_ICON}
    for key, name in icons.items():
        img = hud._sprite(name)
        out.append(img.get_rect(center=pygame.Rect(HUD[key]["rect"]).center))
    return out


def _off_grid(surf, exempt):
    """Fyrsti skjápunktur þar sem 2 × 2 reitur á sléttum hnitum er ekki einn litur."""
    img = surf.copy()
    for r in exempt:                    # undanskilið svæði, stækkað út að 2 px neti
        x0, y0 = r.x - r.x % 2, r.y - r.y % 2
        x1, y1 = r.right + r.right % 2, r.bottom + r.bottom % 2
        img.fill((1, 2, 3), (x0, y0, x1 - x0, y1 - y0))
    w, h = img.get_size()
    snapped = pygame.transform.scale(pygame.transform.scale(img, (w // 2, h // 2)), (w, h))
    a = pygame.image.tobytes(img, "RGB")
    b = pygame.image.tobytes(snapped, "RGB")
    if a == b:
        return None
    i = next(k for k in range(0, len(a), 3) if a[k:k + 3] != b[k:k + 3])
    return (i // 3) % w, (i // 3) // w


def test_hud_on_2px_grid(game):
    from solhvorf import scenes
    from solhvorf.scenes.base import new_run, veteran
    hud, bus = _hud(game)
    bus.emit("boss_started", boss_id="natttroll", max_hp=900, thresholds=(540, 225))
    for rid in ("sol", "kaun", "tyr", "bjarkan", "fe"):
        bus.emit("rune_taken", rune_id=rid)
    bus.emit("boss_hp", boss_id="natttroll", hp=611, max_hp=900)
    bus.flush()
    hud._boss_ghost = None
    hud._rune_pops.clear()              # kyrrstaða: engin innkoma rúna
    for oil in (100.0, 57.0, 10.0, 0.0):
        hud.oil = oil
        hud.time = 0.05
        surf = _hud_surface(hud)
        assert _off_grid(surf, _exempt_rects(hud)) is None, oil
    # Kortið: herbergi, punktur og tákn á 2 px neti (merki varðhundsins eru undanskilin)
    scenes.discover()
    veteran(game)
    run = new_run(game)
    floor = run.floor
    for room in floor.rooms:
        room.state = "cleared"
    surf = pygame.Surface(WINDOW)
    surf.fill((0, 0, 0))
    hud.minimap.marks = []
    hud.draw(surf, floor, run.player.pos, 0.0)
    assert _off_grid(surf, _exempt_rects(hud)) is None


# ── Merkið ────────────────────────────────────────
def test_logo_text_color_and_glow_behind(game):
    from solhvorf.states.main_menu import (LOGO_SCALE, LOGO_SPRITE, MainMenuState,
                                           logo_layers)
    from solhvorf.sprites import EXTRA_SPRITES
    from solhvorf.ui.layout import MAIN_MENU
    grid = EXTRA_SPRITES[LOGO_SPRITE]["grid"]
    assert len(grid) == 11 and max(len(r) for r in grid) <= 64
    assert len({len(r) for r in grid}) == 1
    letters = set("".join(grid)) - {"."}
    assert letters <= {"w", "y", "o", "Y", "x"} and {"w", "y", "o", "Y", "x"} <= letters
    glow, logo = logo_layers(game.assets)
    assert glow.get_size() == logo.get_size()
    text = pygame.Color(UI["text"])
    w_px = 0
    for y in range(logo.get_height()):
        for x in range(logo.get_width()):
            c = logo.get_at((x, y))
            if c.a == 0:
                continue
            if tuple(c)[:3] == tuple(text)[:3]:
                w_px += 1
    pad = (logo.get_width() - len(grid[0]) * LOGO_SCALE) // 2
    assert w_px == sum(r.count("w") for r in grid) * LOGO_SCALE * LOGO_SCALE
    assert pad > 0 and pad % 2 == 0
    # Bjarminn er utan um stafina og undir þeim, aldrei ofan á: í valmyndinni eru
    # pixlar merkisins nákvæmlega í sínum lit í tveimur ólíkum römmum (bjarminn púlsar).
    game.stack.switch(MainMenuState(game))
    frames = []
    for n in (20, 160):
        for _ in range(n):
            game.step_frame(FIXED_DT, [])
        frames.append(game.screen.copy())
    tx, ty = MAIN_MENU["title"]["pos"]
    x0 = tx - logo.get_width() // 2
    y0 = ty - logo.get_height() // 2
    x0, y0 = x0 - x0 % 2, y0 - y0 % 2
    checked = 0
    for gy, row in enumerate(grid):
        for gx, ch in enumerate(row):
            if ch == ".":
                continue
            px = x0 + pad + gx * LOGO_SCALE + LOGO_SCALE // 2
            py = y0 + pad + gy * LOGO_SCALE + LOGO_SCALE // 2
            want = logo.get_at((pad + gx * LOGO_SCALE, pad + gy * LOGO_SCALE))
            for f in frames:
                assert tuple(f.get_at((px, py)))[:3] == tuple(want)[:3], (gx, gy)
            checked += 1
    assert checked > 200
    # Bjarminn sést rétt utan við stafina (lampalitur blandaður við himininn).
    glow_px = sum(1 for y in range(0, glow.get_height(), 2) for x in range(0, glow.get_width(), 2)
                  if glow.get_at((x, y)).a > 0 and logo.get_at((x, y)).a == 0)
    assert glow_px > 100
    assert pygame.Color(COLORS["lamp"])[:3] == tuple(glow.get_at(
        next((x, y) for y in range(glow.get_height()) for x in range(glow.get_width())
             if glow.get_at((x, y)).a > 0)))[:3]
