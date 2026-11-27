# tests/test_p01_addons.py: undirstaða áfanga 2 (POLISH.md kafli 2, P01)
import types

import pygame
import pytest
from pygame.math import Vector2

from solhvorf import addons
from solhvorf.addons import Addon, AddonHost
from solhvorf.config import FIXED_DT, TILE, WINDOW, WORLD
from solhvorf.render.assets import AssetFactory
from solhvorf.render.lighting import LIT_KINDS
from solhvorf.sprites import EXTRA_SPRITES, SPRITES

from expected_counts import EXPECTED


@pytest.fixture(autouse=True)
def _reset_select():
    addons.select(None)
    yield
    addons.select(None)


def make_game():
    from solhvorf.game import Game
    return Game(headless=True, save_path=None, audio=False)


def start_run(classes, **kwargs):
    from solhvorf.states.run import RunState
    game = make_game()
    kwargs.setdefault("seed", WORLD["fallback_seed"])
    game.stack.switch(RunState(game), addon_classes=classes, **kwargs)
    return game, game.stack.top


class Recorder(Addon):
    """Skráir hvern krók (nema modify_stat) í sameiginlegan lista."""
    log = None

    def _rec(self, *entry):
        type(self).log.append(entry)

    def on_enter(self):
        self._rec("on_enter")

    def on_floor(self):
        self._rec("on_floor", self.run.floor)

    def on_exit(self):
        self._rec("on_exit")

    def update(self, dt):
        self._rec("update", dt)

    def update_always(self, dt):
        self._rec("update_always", dt)

    def add_lights(self, lightmap):
        self._rec("add_lights")

    def bake_floor(self, surf):
        self._rec("bake_floor", surf, self.run.floor)

    def draw_floor(self, surf, cam, alpha):
        self._rec("draw_floor")

    def draw_over(self, surf, cam, alpha):
        self._rec("draw_over")

    def draw_emissive(self, surf, cam, alpha):
        self._rec("draw_emissive")

    def draw_screen(self, surf):
        self._rec("draw_screen", surf.get_size())


def names(log):
    return [e[0] for e in log]


# ── Röð króka ────────────────────────────────────
def test_hook_order_enter_floor_step_draw_exit():
    Recorder.log = []
    game, run = start_run([Recorder])
    log = Recorder.log
    assert names(log) == ["on_enter", "bake_floor", "on_floor"]
    assert log[1][1] is run.floor_image and log[1][2] is run.floor
    assert log[2][1] is run.floor
    assert isinstance(run.addons.get("test_p01_addons"), Recorder)

    log.clear()
    run.update(FIXED_DT)
    assert names(log) == ["update", "update_always"]
    assert log[0][1] == pytest.approx(FIXED_DT) and log[1][1] == pytest.approx(FIXED_DT)

    log.clear()
    run.draw(game.screen, 1.0)
    assert names(log) == ["add_lights", "draw_floor", "draw_over", "draw_emissive",
                          "draw_screen"]
    assert log[-1][1] == WINDOW

    log.clear()
    run.exit()
    assert names(log) == ["on_exit"]


def test_hit_stop_skips_update_but_not_update_always():
    Recorder.log = []
    game, run = start_run([Recorder])
    Recorder.log.clear()
    run.hit_stop(1000)
    run.update(FIXED_DT)
    assert names(Recorder.log) == ["update_always"]


def test_bake_and_on_floor_once_per_floor_and_again_after_next_floor():
    Recorder.log = []
    game, run = start_run([Recorder])
    first = run.floor
    for _ in range(5):
        run.update(FIXED_DT)
        run.draw(game.screen, 1.0)
    assert names(Recorder.log).count("bake_floor") == 1
    assert names(Recorder.log).count("on_floor") == 1
    assert names(Recorder.log).count("on_enter") == 1

    Recorder.log.clear()
    run.next_floor()
    run.update(FIXED_DT)
    assert run.floor is not first and run.ctx.biome_index == 2
    floor_hooks = [e for e in Recorder.log if e[0] in ("bake_floor", "on_floor")]
    assert names(floor_hooks) == ["bake_floor", "on_floor"]
    assert floor_hooks[0][1] is run.floor_image and floor_hooks[0][2] is run.floor
    assert names(Recorder.log).count("on_enter") == 0


def test_test_room_gets_floor_hooks():
    Recorder.log = []
    game, run = start_run([Recorder], test_room=True)
    assert run.test_room is True
    assert names(Recorder.log) == ["on_enter", "bake_floor", "on_floor"]


def test_run_exposes_addon_world_attributes():
    game, run = start_run([])
    for attr in ("floor", "biome", "player", "enemies", "props", "braziers", "camera",
                 "lightmap", "particles", "bus", "ctx", "game", "floor_image", "test_room"):
        assert hasattr(run, attr), attr
    assert run.bus is game.events
    assert run.biome is run.ctx.biome
    assert run.game is game
    assert isinstance(run.floor_image, pygame.Surface)


# ── floor_image og bake_floor ────────────────────
BAKE_COLOR = (12, 200, 34)


class Baker(Addon):
    def bake_floor(self, surf):
        self.surf = surf
        self.pos = (self.run.player.pos.x + 2 * TILE, self.run.player.pos.y)
        surf.fill(BAKE_COLOR, (int(self.pos[0]) - 2, int(self.pos[1]) - 2, 4, 4))


def test_bake_floor_draws_on_copy_not_floor_surface():
    game, run = start_run([Baker], test_room=True)     # full birta: engin lightmap
    baker = run.addons.get("test_p01_addons")
    assert baker.surf is run.floor_image
    assert run.floor_image is not run.floor.surface
    x, y = int(baker.pos[0]), int(baker.pos[1])
    assert tuple(run.floor_image.get_at((x, y)))[:3] == BAKE_COLOR
    assert tuple(run.floor.surface.get_at((x, y)))[:3] != BAKE_COLOR
    run.particles.clear()
    run.draw(game.screen, 1.0)
    ox, oy = run.camera.offset(1.0)
    world = game.renderer.world
    assert tuple(world.get_at((x - ox, y - oy)))[:3] == BAKE_COLOR


def test_floor_image_is_new_copy_per_floor():
    game, run = start_run([Baker])
    img1 = run.floor_image
    run.next_floor()
    run.update(FIXED_DT)
    assert run.floor_image is not img1
    assert run.floor_image is not run.floor.surface
    assert run.floor_image.get_size() == run.floor.surface.get_size()


# ── Teiknilög ────────────────────────────────────
class Painter(Addon):
    """Fyllir lag með hvítu (eða gefnum lit) eftir `mode`."""
    mode = None
    color = (255, 255, 255)

    def draw_floor(self, surf, cam, alpha):
        if self.mode == "floor":
            surf.fill(self.color)

    def draw_over(self, surf, cam, alpha):
        if self.mode == "over":
            surf.fill(self.color)

    def draw_emissive(self, surf, cam, alpha):
        if self.mode == "emissive":
            surf.fill(self.color)

    def draw_screen(self, surf):
        if self.mode == "screen":
            surf.fill(self.color)


def _world_after_draw(game, run):
    run.draw(game.screen, 1.0)
    return game.renderer.world.copy()


def _player_box(run):
    ox, oy = run.camera.offset(1.0)
    p = run.player.pos
    return pygame.Rect(int(p.x) - ox - 8, int(p.y) - oy - 14, 16, 16)


def test_draw_floor_under_entities_and_lit_by_light():
    game, run = start_run([Painter])
    painter = run.addons.get("test_p01_addons")
    run.particles.clear()
    painter.mode = "floor"
    under = _world_after_draw(game, run)
    painter.mode = "over"
    over = _world_after_draw(game, run)
    box = _player_box(run)
    # Undir verum: Sunna sést ofan á draw_floor, en draw_over hylur hana.
    differs = sum(under.get_at((x, y)) != over.get_at((x, y))
                  for x in range(box.left, box.right) for y in range(box.top, box.bottom))
    assert differs > 20
    # Lýst af ljósi: hvíta lagið er margfaldað með lightmap (ekki hvítt fjarri lampanum).
    assert sum(tuple(under.get_at((0, 0)))[:3]) < 3 * 255
    p = run.player.pos
    ox, oy = run.camera.offset(1.0)
    near = (int(p.x) - ox + 2 * TILE, int(p.y) - oy)
    assert tuple(under.get_at(near))[:3] != (255, 255, 255)


def test_draw_emissive_is_added():
    game, run = start_run([Painter])
    painter = run.addons.get("test_p01_addons")
    run.particles.clear()
    painter.mode = None
    base = _world_after_draw(game, run)
    painter.mode = "emissive"
    painter.color = (0, 0, 40)
    added = _world_after_draw(game, run)
    checked = 0
    for x in range(0, base.get_width(), 37):
        for y in range(0, base.get_height(), 29):
            b = base.get_at((x, y))
            a = added.get_at((x, y))
            if b.b > 200:
                continue
            assert (a.r, a.g, a.b) == (b.r, b.g, b.b + 40)
            checked += 1
    assert checked > 50


class ScreenProbe(Addon):
    order_log = None

    def draw_screen(self, surf):
        type(self).order_log.append(("screen", surf.get_size()))
        surf.fill((1, 2, 3))


def test_draw_screen_full_size_under_damage_numbers_and_hud():
    ScreenProbe.order_log = order = []
    game, run = start_run([ScreenProbe])
    orig_world = game.renderer.draw_world
    orig_dmg = run.damage_numbers.draw
    orig_hud = run.hud.draw

    def world(*a, **k):
        order.append("world")
        return orig_world(*a, **k)

    game.renderer.draw_world = world
    run.damage_numbers.draw = lambda *a, **k: (order.append("damage"), orig_dmg(*a, **k))
    run.hud.draw = lambda *a, **k: (order.append("hud"), orig_hud(*a, **k))
    run.draw(game.screen, 1.0)
    assert order == ["world", ("screen", WINDOW), "damage", "hud"]
    # Liturinn sést á mestöllum skjánum; HUD er teiknað ofan á.
    hits = total = 0
    for x in range(0, WINDOW[0], 40):
        for y in range(0, WINDOW[1], 40):
            total += 1
            hits += tuple(game.screen.get_at((x, y)))[:3] == (1, 2, 3)
    assert hits > total // 2
    assert hits < total


# ── modify_stat ──────────────────────────────────
class Doubler(Addon):
    def modify_stat(self, name, value):
        if name == "speed_mult":
            return value * 2
        return value


def test_modify_stat_addon_changes_player_stat():
    game, run = start_run([Doubler])
    with_addon = run.player.stat("speed_mult", 1.0)
    host = run.addons
    run.addons = AddonHost(run, classes=())
    without = run.player.stat("speed_mult", 1.0)
    run.addons = host
    assert with_addon == pytest.approx(2 * without)
    assert run.stat("speed_mult", 1.0) == pytest.approx(with_addon)
    assert run.base_stat("dash_cd_mult", 1.0) == run.ctx.rune_manager.stat("dash_cd_mult", 1.0)


class ChainProbe(Addon):
    seen = None

    def modify_stat(self, name, value):
        if name == "dash_cd_mult":
            type(self).seen = value
            return value + 1.0
        return value


def test_modify_stat_chain_garments_runes_addon_weapon():
    from solhvorf.meta.progression import GarmentStats
    game, run = start_run([ChainProbe], weapon="sax")
    run.garments = GarmentStats({"skor": 2})
    run.take_rune("logur")
    garment = run.garments.stat("dash_cd_mult", 1.0)
    rune = run.ctx.rune_manager.stat("dash_cd_mult", garment)
    assert garment != 1.0 and rune != garment
    value = run.player.stat("dash_cd_mult", 1.0)
    assert ChainProbe.seen == pytest.approx(rune)           # viðbótin fær flíkur + rúnir
    weapon = run.player.weapon
    assert weapon.weapon_id == "sax"
    assert value == pytest.approx(weapon.modify_stat("dash_cd_mult", rune + 1.0))
    assert value != pytest.approx(weapon.modify_stat("dash_cd_mult", rune) + 1.0)


def test_no_addons_stats_unchanged():
    game, run = start_run([])
    for name, base in (("speed_mult", 1.0), ("dash_cd_mult", 1.0), ("drain_mult", 1.0)):
        assert run.addons.modify_stat(name, base) == base
        assert run.stat(name, base) == run.player.weapon.modify_stat(
            name, run.ctx.rune_manager.stat(name, base))


# ── add_lights ───────────────────────────────────
class DecorLight(Addon):
    on = True
    pos = None

    def add_lights(self, lightmap):
        if self.on:
            lightmap.add_light(self.pos, 40, (255, 255, 255), kind="decor")


def test_add_lights_decor_lights_pixel_but_not_is_lit():
    assert "decor" not in LIT_KINDS
    game, run = start_run([DecorLight], biome_index=3)     # Grýluhellir: ekkert kveikt
    run.player.lantern.light_mult = 0.0
    run.player.lantern.drain_mult = 0.0
    for b in run.braziers:
        assert not b.lit
    from solhvorf.world.floor import T_FLOOR
    light = run.addons.get("test_p01_addons")
    room = run.floor.start_room
    pos = None
    for tx, ty in room.interior_tiles():
        c = Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)
        d = (c - run.player.pos).length()
        if 2.5 * TILE <= d <= 4 * TILE and (tx, ty) in run.visible \
                and run.floor.tiles[ty][tx] == T_FLOOR:
            pos = (c.x, c.y)
            break
    assert pos is not None
    light.pos = pos
    run.particles.clear()
    light.on = False
    dark = _world_after_draw(game, run)
    light.on = True
    lit = _world_after_draw(game, run)
    assert any(l.kind == "decor" for l in run.lightmap.lights)
    assert not run.lightmap.is_lit(pos)
    ox, oy = run.camera.offset(1.0)
    sp = (int(pos[0]) - ox, int(pos[1]) - oy)
    assert sum(tuple(lit.get_at(sp))[:3]) > sum(tuple(dark.get_at(sp))[:3])


# ── discover og select ───────────────────────────
def _mod(name, addon=None, has=True):
    m = types.ModuleType(f"solhvorf.addons.{name}")
    if has:
        m.ADDON = addon
    return name, m


class _B(Addon):
    order = 50


class _A(Addon):
    pass


class _C(Addon):
    pass


class _Helper(Addon):
    order = 0


class _NotAddon:
    order = 0


FAKE = [_mod("cc", _C), _mod("aa", _A), _mod("bb", _B), _mod("_helper", _Helper),
        _mod("plain", _NotAddon), _mod("base", Addon), _mod("none", has=False),
        _mod("value", 3)]


def test_discover_only_addon_subclasses_sorted_by_order_then_name():
    assert addons.discover(FAKE) == [_B, _A, _C]
    real = addons.discover()
    assert all(isinstance(c, type) and issubclass(c, Addon) and c is not Addon for c in real)
    assert real == sorted(real, key=lambda c: (c.order, addons.addon_name(c)))


def test_select_filters_host(monkeypatch):
    real = addons.discover
    monkeypatch.setattr(addons, "discover", lambda: real(FAKE))
    assert addons.selected() is None
    host = AddonHost(None)
    assert [type(a) for a in host.addons] == [_B, _A, _C]
    assert isinstance(host.get("aa"), _A) and host.get("zz") is None
    addons.select([])
    assert addons.selected() == ()
    assert AddonHost(None).addons == []
    addons.select(())
    assert AddonHost(None).addons == []
    addons.select(["cc", "bb"])
    assert [type(a) for a in AddonHost(None).addons] == [_B, _C]
    addons.select(None)
    assert addons.selected() is None
    assert len(AddonHost(None).addons) == 3


def test_one_instance_per_run():
    Recorder.log = []
    game, run1 = start_run([Recorder])
    a1 = run1.addons.get("test_p01_addons")
    game2, run2 = start_run([Recorder])
    a2 = run2.addons.get("test_p01_addons")
    assert a1 is not a2 and a1.run is run1 and a2.run is run2


def test_main_addon_switches():
    import main
    args = main.parse_args(["--smoke", "5", "--no-addons"])
    main.apply_addon_args(args)
    assert addons.selected() == ()
    args = main.parse_args(["--addons", "detail, vfx"])
    main.apply_addon_args(args)
    assert addons.selected() == ("detail", "vfx")
    args = main.parse_args([])
    assert args.no_addons is False and args.addons is None


# ── Villur eru ekki gleyptar ─────────────────────
class Broken(Addon):
    fail_in = "update"

    def update(self, dt):
        if self.fail_in == "update":
            raise RuntimeError("viðbót bilaði")

    def draw_floor(self, surf, cam, alpha):
        if self.fail_in == "draw":
            raise RuntimeError("viðbót bilaði í teikningu")


class BrokenEnter(Addon):
    def on_enter(self):
        raise RuntimeError("on_enter bilaði")


def test_addon_errors_propagate():
    game, run = start_run([Broken])
    with pytest.raises(RuntimeError, match="viðbót bilaði"):
        run.update(FIXED_DT)
    run.addons.get("test_p01_addons").fail_in = "draw"
    with pytest.raises(RuntimeError, match="teikningu"):
        run.draw(game.screen, 1.0)
    with pytest.raises(RuntimeError, match="on_enter"):
        start_run([BrokenEnter])


# ── Án viðbóta: sama mynd ────────────────────────
def test_renderer_same_image_with_and_without_new_params():
    game, run = start_run([])
    run.particles.clear()
    run._collect_lights(1.0)
    r = game.renderer
    a = pygame.Surface(WINDOW)
    b = pygame.Surface(WINDOW)
    effects = run._effects()
    r.draw_world(a, run.floor, run.entities, run.camera, 1.0, lightmap=run.lightmap,
                 particles=run.particles, effects=effects)
    r.draw_world(b, run.floor, run.entities, run.camera, 1.0, lightmap=run.lightmap,
                 particles=run.particles, effects=effects,
                 floor_image=run.floor.surface.copy(), layers=AddonHost(run, classes=()))
    assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(b, "RGB")
    # Og RunState.draw (með floor_image og tómum host) gefur sömu mynd.
    c = pygame.Surface(WINDOW)
    r.draw_world(c, run.floor, run.entities, run.camera, 1.0, lightmap=run.lightmap,
                 particles=run.particles, effects=effects, floor_image=run.floor_image,
                 layers=run.addons)
    assert pygame.image.tobytes(a, "RGB") == pygame.image.tobytes(c, "RGB")


# ── Aukasprites ──────────────────────────────────
TEST_GRID = [      # 3 × 5, ekki ferningur
    "rw.",
    "rr.",
    ".*r",
    "rrr",
    "w..",
]


@pytest.fixture
def extra_sprite():
    EXTRA_SPRITES["p01_test"] = dict(eye="#FF0000", grid=TEST_GRID)
    yield "p01_test"
    del EXTRA_SPRITES["p01_test"]


def test_extra_sprite_with_and_without_outline(extra_sprite):
    from solhvorf.config import OUTLINE, PALETTE
    assets = AssetFactory()
    img = assets.sprite(extra_sprite)
    bare = assets.sprite(extra_sprite, outline=False)
    assert img.get_size() == (5, 7)
    assert bare.get_size() == (3, 5)
    red = pygame.Color(PALETTE["r"])
    assert tuple(bare.get_at((0, 0)))[:3] == (red.r, red.g, red.b)
    assert bare.get_at((2, 0)).a == 0
    assert tuple(img.get_at((1, 1)))[:3] == (red.r, red.g, red.b)
    out = pygame.Color(OUTLINE)
    assert tuple(img.get_at((0, 1)))[:3] == (out.r, out.g, out.b)
    assert tuple(bare.get_at((1, 2)))[:3] == (255, 0, 0)        # auga
    # Spegluð
    flipped = assets.sprite(extra_sprite, flip=True, outline=False)
    assert tuple(flipped.get_at((2, 0)))[:3] == (red.r, red.g, red.b)
    assert flipped.get_at((0, 0)).a == 0
    # Cache-lykillinn inniheldur outline
    assert assets.sprite(extra_sprite, outline=False) is bare
    assert assets.sprite(extra_sprite) is img
    assert assets.sprite_size(extra_sprite) == 5
    white = pygame.Color(PALETTE["w"])
    assert assets.sprite_colors(extra_sprite) == [(red.r, red.g, red.b),
                                                  (white.r, white.g, white.b)]
    eyes = assets.sprite(extra_sprite, eyes=True, outline=False)
    assert eyes.get_size() == (3, 5) and eyes.get_at((0, 0)).a == 0


def test_sprite_outline_default_unchanged_for_sprites():
    assets = AssetFactory()
    for name in ("sunna", "draugur"):
        if name not in SPRITES:
            continue
        n = len(SPRITES[name]["grid"])
        assert assets.sprite(name).get_size() == (n + 2, n + 2)
        assert assets.sprite(name, outline=False).get_size() == (n, n)


def test_unknown_sprite_raises_keyerror():
    with pytest.raises(KeyError, match="nonexistent_sprite"):
        AssetFactory().sprite("nonexistent_sprite")
    with pytest.raises(KeyError):
        AssetFactory().sprite_size("nonexistent_sprite")


def test_sprites_list_unchanged():
    assert len(SPRITES) == EXPECTED["sprites"]
    assert not set(EXTRA_SPRITES) & set(SPRITES)
    from solhvorf.states.boot import BootState
    boot = BootState(None)
    boot.enter()
    assert [i[1] for i in boot.items if i[0] == "sprite"] == list(SPRITES)
