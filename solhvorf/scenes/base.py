"""Grunnsenurnar (úttekt áfanga 2): skjáir, valmyndir, spilun, Bossar og ræmur.

Hver sena fær nýjan Game (headless, ekkert hljóð, vistun í minni) og stillir upp
ástandi með föstum seed (WORLD["fallback_seed"]). Senurnar nota raunverulegar
leiðir leiksins þar sem hægt er (inntak, interact, FSM-stöður, take_damage,
open_rune_choice ...) og stilla ástand beint þar sem það er eina trausta leiðin
(staðsetningar, lýsi, i-frames svo Sunna lifi uppsetninguna af).

Nöfnin eru föst: sama nafn er borið saman fyrir og eftir hverja breytingu. Ný
sena fer í nýja skrá eða aftast hér, aldrei í stað senu sem er til.
"""

from datetime import datetime

import pygame
from pygame.math import Vector2

from .. import guide
from ..config import BOSSES, FIXED_DT, RUNE_OFFERS, SCALE, TILE, WORLD
from . import scene

SEED = WORLD["fallback_seed"]
FIXED_NOW = datetime(2026, 12, 21, 16, 42, 10)      # engin veggklukka í senum
SAFE_IFRAMES_MS = 1e9                               # Sunna ósæranleg í uppsetningu
SCENE_RUNES = ("sol", "kaun", "iss")                # rúnir Sunnu í pásu-senunni
# Allt sem „reyndur leikmaður“ hefur séð: ábendingarnar sex úr kafla 14 og, v3 · V10,
# "secondary", "map", `g:<id>` hvers regluspjalds, `g:low_oil:1–3` og `g:floor:1–3`.
ALL_HINTS = tuple(dict.fromkeys(("move", "attack", "dash", "barrel", "brazier", "flare")
                                + guide.seen_ids()))


# ══ Hjálparföll ════════════════════════════════════
def fixed_clock(game):
    """Achievements og tölfræði fá fasta dagsetningu (ekki veggklukku)."""
    game.achievements.now = lambda: FIXED_NOW
    game.stats.now = lambda: FIXED_NOW


def veteran(game, hints=True, achievements=True):
    """Vistun leikmanns sem hefur spilað áður: ábendingar séðar og öll achievements
    opin (svo engin toast birtist óvænt í spilunarsenum).

    v3 · V10: öll achievements opin þýðir líka að allir Bossar hafa verið sigraðir
    (meta.bosses_defeated ≥ 1), svo Boss-regluspjald (sýnt í hverjum bardaga fram að
    fyrsta sigri) birtist ekki í senum reynds leikmanns."""
    fixed_clock(game)
    meta = game.meta
    if hints:
        for h in ALL_HINTS:
            if not meta.hint_seen(h):
                meta.mark_hint_seen(h)
    if achievements:
        for entry in game.save_data["achievements"].values():
            entry["unlocked"] = True
            entry["date"] = FIXED_NOW.isoformat(timespec="seconds")
        defeated = game.save_data["meta"]["bosses_defeated"]
        for boss_id in BOSSES:
            defeated[boss_id] = max(1, int(defeated.get(boss_id, 0) or 0))


def step(game, n=1, events=None):
    """n skref með FIXED_DT; `events` fara aðeins í fyrsta skrefið."""
    for i in range(n):
        game.step_frame(FIXED_DT, list(events) if (events and i == 0) else [])


def _key_event(etype, name):
    return pygame.event.Event(etype, key=pygame.key.key_code(name), mod=0, unicode="",
                              scancode=0)


def key_down(game, name):
    game.input.process_event(_key_event(pygame.KEYDOWN, name))


def key_up(game, name):
    game.input.process_event(_key_event(pygame.KEYUP, name))


def tap(game, name, after=1):
    """Ýtt á lykil (KEYDOWN í einu skrefi, KEYUP í því næsta), svo `after` skref."""
    step(game, 1, [_key_event(pygame.KEYDOWN, name)])
    step(game, max(1, after), [_key_event(pygame.KEYUP, name)])


def click(game, button, screen_pos):
    """Músartakki niðri í einu skrefi og upp í því næsta (1 = LMB, 3 = RMB)."""
    pos = (int(screen_pos[0]), int(screen_pos[1]))
    step(game, 1, [pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos, button=button)])
    step(game, 1, [pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos, button=button)])


def press_mouse(game, button, screen_pos):
    """Músartakki niðri (án skrefs); buffered í input_buffer_ms."""
    pos = (int(screen_pos[0]), int(screen_pos[1]))
    game.input.process_event(pygame.event.Event(pygame.MOUSEBUTTONDOWN, pos=pos,
                                                button=button))
    game.input.process_event(pygame.event.Event(pygame.MOUSEBUTTONUP, pos=pos,
                                                button=button))


def to_screen(run, world_pos):
    ox, oy = run.camera.offset()
    return ((world_pos[0] - ox) * SCALE, (world_pos[1] - oy) * SCALE)


def aim(game, run, world_pos):
    """Músin yfir heimsstaðnum (Sunna miðar þangað í næsta skrefi)."""
    sx, sy = to_screen(run, world_pos)
    game.input.mouse_pos = (int(round(sx)), int(round(sy)))
    return game.input.mouse_pos


def place(entity, pos):
    entity.pos = Vector2(pos)
    entity.prev_pos = Vector2(entity.pos)


def open_tile_center(run, pos, room=None):
    """Miðja næsta opna gólf-tile við pos (innan room ef gefið)."""
    floor = run.floor
    if room is not None:
        tiles = room.interior_tiles()
    else:
        tx, ty = floor.tile_at(pos)
        tiles = [(x, y) for y in range(ty - 4, ty + 5) for x in range(tx - 4, tx + 5)]
    tiles = run._open_tiles(floor, tiles)
    x, y = pos
    tx, ty = min(tiles, key=lambda t: (((t[0] + 0.5) * TILE - x) ** 2
                                       + ((t[1] + 0.5) * TILE - y) ** 2, t))
    return Vector2((tx + 0.5) * TILE, (ty + 0.5) * TILE)


def put_player(run, pos):
    """Sunna á stað; sjónlína og myndavél strax uppfærð."""
    place(run.player, pos)
    run._last_tile = None
    run._update_sight()
    run.camera.follow(run.player.pos)
    run.camera.snap()


def protect(run, oil=None):
    """Sunna lifir uppsetninguna af: ósæranleg (blikkar ekki) og lýsið brennur ekki."""
    p = run.player
    p.iframes_ms = SAFE_IFRAMES_MS
    p.lantern.drain_mult = 0.0
    if oil is not None:
        set_oil(run, oil)


def set_oil(run, oil):
    """Lýsið í `oil` gegnum lampann (HUD og vignette fá oil_changed)."""
    lantern = run.player.lantern
    oil = float(oil)
    if oil < lantern.oil:
        lantern.spend(lantern.oil - oil, "debug")
    elif oil > lantern.oil:
        lantern.gain(oil - lantern.oil, "debug")
    run.game.events.flush()


def new_run(game, biome=1, weapon="atgeir", test_room=False, seed=SEED):
    """Nýtt run (RunState) án fade, með föstu seed."""
    from ..states.run import RunState
    run = RunState(game)
    game.stack.switch(run, seed=seed, biome_index=biome, weapon=weapon,
                      test_room=test_room)
    game.fx.clear()
    return run


def room_of(run, rtype, nth=0, index=None):
    rooms = [r for r in run.floor.rooms if r.type == rtype]
    if index is not None:
        return next(r for r in run.floor.rooms if r.index == index)
    return rooms[nth]


def braziers_in(run, room):
    floor = run.floor
    return [b for b in run.braziers if room.contains_tile(*floor.tile_at(b.pos))]


def barrels_in(run, room):
    floor = run.floor
    return [b for b in run.barrels if room.contains_tile(*floor.tile_at(b.pos))]


def begin_fight(game, run, room, max_steps=40):
    """Sunna gengur inn í bardagaherbergi (raunverulega leiðin: hurðirnar læsast og
    WaveDirector byrjar). Fyrirhuguðu bylgjunum er hent svo senan ráði óvinunum;
    óvinir senunnar fara í director.enemies svo bardaginn haldist virkur."""
    protect(run)
    put_player(run, open_tile_center(run, room.center_px(), room))
    director = run.director
    for _ in range(max_steps):
        if director.active:
            break
        step(game)
    director.pending = []
    director.waves = []
    return director


def add_enemy(run, enemy_id, pos, elite=False, room=None, director=None, state=None):
    """Óvinur á opnu tile næst pos (spawn_enemy); fer í director.enemies ef gefið."""
    if room is not None:
        pos = open_tile_center(run, pos, room)
    enemy = run.spawn_enemy(enemy_id, pos, elite=elite)
    run._flush_spawn_queue()
    if director is not None:
        director.enemies.append(enemy)
    if state is not None:
        enemy.fsm.set_state(state)
    return enemy


def hurt(enemy, run, amount):
    """Damage gegnum CollisionSystem (damage-tala, hit flash, agnir), frá Sunnu."""
    run.collision.deal_damage(enemy, amount, source=run.player)


# ══ Skjáir og valmyndir ════════════════════════════
@scene("boot", steps=15)
def boot(game):
    """Hleðsluskjár um það bil hálfnaður (15 af 31 sprite)."""
    from ..states.boot import BootState
    game.stack.switch(BootState(game), on_done=lambda: None)


def _menu(game, silver=137):
    from ..states.main_menu import MainMenuState
    fixed_clock(game)
    game.meta.silver = silver
    menu = MainMenuState(game)
    game.stack.switch(menu)
    game.fx.clear()
    return menu


@scene("menu", steps=60)
def menu(game):
    """Aðalvalmyndin eftir 1 s: fyrsta sögulínan komin, fókus á Byrja."""
    _menu(game)


def _hub(game, silver=120):
    veteran(game, achievements=False)
    game.meta.silver = silver
    game.open_hub()
    game.fx.clear()
    hub = game.stack.top
    return hub


@scene("hub", steps=2)
def hub(game):
    """Baðstofan: Sunna gengur frá upphafsstað í átt að Ömmu þar til [E]-ábendingin
    sést."""
    hub = _hub(game)
    key_down(game, "a")
    key_down(game, "w")
    for _ in range(240):
        step(game)
        if hub.nearest_prop() is hub.amma:
            break
        if abs(hub.player.pos.y - hub.amma.pos.y) < 6:
            key_up(game, "w")
    key_up(game, "a")
    key_up(game, "w")


def _walk_to(game, hub, prop, offset=(0, 18)):
    place(hub.player, prop.pos + Vector2(offset))
    step(game, 2)


@scene("hub_amma", steps=4)
def hub_amma(game):
    """Spjald Ömmu opið með 250 silfur og nokkur level keypt."""
    hub = _hub(game, silver=250)
    g = game.save_data["meta"]["garments"]
    g.update(vettlingar=2, hufa=1, skor=3, sokkar=0, trefill=1, peysa=0)
    _walk_to(game, hub, hub.amma, (16, 8))
    tap(game, "e")
    tap(game, "s")              # fókus á línu 2


@scene("hub_weapons", steps=4)
def hub_weapons(game):
    """Vopnakistan: Atgeir valinn, Sax til sölu, Slöngva opin, Galdrastafur með
    skilyrði (Jólakötturinn ósigraður)."""
    hub = _hub(game, silver=210)
    meta = game.save_data["meta"]
    meta["weapons_unlocked"] = ["atgeir", "slongva"]
    meta["selected_weapon"] = "atgeir"
    meta["bosses_defeated"].update(natttroll=2, jolakottur=0, gryla=0)
    _walk_to(game, hub, hub.chest, (-16, 8))
    tap(game, "e")
    tap(game, "s")              # fókus á Sax


@scene("settings", steps=3)
def settings(game):
    """Stillingar opnaðar úr aðalvalmyndinni, fókus á Tónlist."""
    menu = _menu(game)
    step(game, 10)
    menu._settings()
    top = game.stack.top
    for _ in range(top.keys.index("music_volume")):
        tap(game, "s")


ACH_OPEN = ("first_light", "daybreak", "solstice", "untouched", "last_drop",
            "before_dawn", "perseverance")
ACH_PROGRESS = {"in_the_dark": 17, "thief_caught": 4, "dancer": 63, "rune_master": 3,
                "knitting": 9, "collector": 2, "master": 1}


@scene("achievements", steps=3)
def achievements(game):
    """Achievements: 7 opin (með dagsetningu), hin læst og sum með teljara."""
    from ..states.achievements import AchievementsState
    _menu(game)
    a = game.save_data["achievements"]
    for i, aid in enumerate(ACH_OPEN):
        a[aid].update(unlocked=True, date=f"2026-12-{8 + 2 * i:02d}T2{i % 4}:1{i}:00")
    for aid, n in ACH_PROGRESS.items():
        a[aid]["progress"] = n
    step(game, 5)
    game.stack.push(AchievementsState(game))


def fill_stats(game):
    """Raunhæf tölfræði og 20 runs í run-sögunni (fastar dagsetningar)."""
    s = game.save_data["stats"]
    s.update(runs_started=37, runs_won=4, total_kills=2214, total_silver=4810,
             playtime_s=29876.4, best_time_s=1312.6, highest_biome=3, damage_dealt=183420,
             hearts_lost=291, dashes=5120, iframe_dodges=88, dark_kills=402,
             braziers_lit=133, flares=96, oil_stolen_back=7)
    s["kills_by_enemy"] = {"draugur": 610, "tilberi": 233, "utilegumadur": 301,
                           "nykur": 188, "skoffin": 240, "skotta": 150, "stufur": 120,
                           "hurdaskellir": 90, "ketkrokur": 160, "kertasnikir": 122}
    s["bosses_defeated"] = {"natttroll": 9, "jolakottur": 6, "gryla": 4}
    s["deaths_by_source"] = {"jolakottur": 8, "gryla": 6, "draugur": 5, "lava": 3,
                             "skuggabaldur": 2, "nykur": 2}
    s["runs_by_weapon"] = {"atgeir": 20, "sax": 9, "slongva": 6, "stafur": 2}
    s["wins_by_weapon"] = {"atgeir": 3, "sax": 1}
    weapons = ("atgeir", "sax", "slongva", "stafur", "atgeir")
    results = ("death", "death", "abandoned", "victory", "death")
    killers = ("jolakottur", "draugur", "gryla", "nykur")
    game.save_data["run_history"] = [
        {"date": f"2026-12-{21 - i // 3:02d}T{(22 - i) % 24:02d}:{(13 * i) % 60:02d}:10",
         "weapon": weapons[i % 5], "result": results[i % 5],
         "biome_reached": 3 if results[i % 5] == "victory" else 1 + (i * 7) % 3,
         "rooms_cleared": 3 + i % 9, "time_s": 420.0 + 61.3 * i, "kills": 20 + 3 * i,
         "silver": 40 + 17 * i, "runes": ["sol"], "seed": 1000 + i,
         "killed_by": killers[i % 4] if results[i % 5] == "death" else None}
        for i in range(20)]


@scene("stats", steps=3)
def stats(game):
    """Tölfræði: raunhæfar tölur og 20 runs."""
    from ..states.stats import StatsState
    _menu(game)
    fill_stats(game)
    step(game, 5)
    game.stack.push(StatsState(game))


@scene("pause", steps=3)
def pause(game):
    """Pása yfir herbergi á 1. hæð: 3 rúnir og hálfkannað kort (fjögur herbergi
    gengin með F5-leiðinni, svo kistuherbergið)."""
    veteran(game)
    run = new_run(game)
    protect(run)
    for rid in SCENE_RUNES:
        run.take_rune(rid)
    protect(run)
    for _ in range(4):
        run.debug_skip_room()
        step(game, 14)
    put_player(run, open_tile_center(run, room_of(run, "chest").center_px()))
    run.player.pos += Vector2(0, 20)
    run.player.prev_pos = Vector2(run.player.pos)
    step(game, 20)
    tap(game, "escape")


@scene("rune_choice", steps=36)
def rune_choice(game):
    """Rúnaval með 3 spjöldum (eins og eftir Boss), spjöldin komin inn."""
    veteran(game)
    run = new_run(game)
    protect(run)
    step(game, 20)
    run.open_rune_choice(RUNE_OFFERS["boss"], source="boss", can_skip=False)


@scene("merchant", steps=8)
def merchant(game):
    """Búð Huldukonunnar opin með 45 silfur (Sunna ýtir á E við hana)."""
    veteran(game)
    run = new_run(game)
    protect(run)
    run.ctx.silver = 45
    run._emit("silver_changed", silver=45)
    npc = next(p for p in run.props if getattr(p, "kind", None) == "merchant")
    put_player(run, open_tile_center(run, npc.pos + Vector2(0, 18)))
    step(game, 10)
    tap(game, "e")


def _summary_ctx(run, kills, time_s, rooms, silver, damage):
    ctx = run.ctx
    ctx.kills = kills
    ctx.time_s = time_s
    ctx.rooms_cleared = rooms
    ctx.silver = silver
    ctx.damage_dealt = damage


@scene("game_over", steps=40)
def game_over(game):
    """Game over eftir dauða á 2. hæð (Nykur): yfirlit runsins."""
    from ..states.game_over import GameOverState
    veteran(game)
    run = new_run(game, biome=2)
    for rid in SCENE_RUNES[:2]:
        run.take_rune(rid)
    _summary_ctx(run, kills=41, time_s=734.6, rooms=7, silver=63, damage=2310)
    nykur = add_enemy(run, "nykur", run.player.pos + Vector2(30, 0))
    run.player.iframes_ms = 0.0
    run.player.take_damage(run.player.hp, nykur)
    for _ in range(200):
        step(game)
        if isinstance(game.stack.top, GameOverState):
            break
    game.fx.clear()


@scene("victory", steps=240)
def victory(game):
    """Sigurskjárinn 4000 ms inn í sólarupprásina."""
    veteran(game)
    run = new_run(game, biome=3)
    for rid in SCENE_RUNES:
        run.take_rune(rid)
    _summary_ctx(run, kills=118, time_s=1544.2, rooms=19, silver=164, damage=7420)
    run.ctx.bosses_defeated.extend(["natttroll", "jolakottur", "gryla"])
    run._finish_run_victory()
    game.fx.clear()


@scene("toast", steps=30)
def toast(game):
    """Achievement-toast („Fyrsta ljósið“) ofan á bardaganum úr fight_b1."""
    setup_fight_b1(game, oil=68)
    entry = game.save_data["achievements"]["first_light"]
    entry.update(unlocked=False, date=None, progress=0)
    game.achievements.unlock("first_light")
    game.events.flush()


# ══ Spilun: 1. hæð (Hraunhellar) ═══════════════════
@scene("start_b1", steps=60)
def start_b1(game):
    """Upphafsherbergi 1. hæðar í fyrsta runi: lýsi 100, tunna og eldstæði í mynd,
    ábendingin „WASD: hreyfa“."""
    fixed_clock(game)
    run = new_run(game)
    protect(run)


FIGHT_ROOM_B1 = 7                   # bardagaherbergi 1. hæðar með eldstæðum og tunnu


def setup_fight_b1(game, oil=68, lit=True):
    """Bardagaherbergi á 1. hæð í miðjum bardaga (sameiginlegt fight_b1, lowoil_b1,
    dark_b1 og toast). Skilar (run, draugar)."""
    veteran(game)
    run = new_run(game)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    braz = braziers_in(run, room)
    if lit and braz:
        min(braz, key=lambda b: (b.pos.y, b.pos.x)).ignite()    # efra eldstæðið (í mynd)
    director = begin_fight(game, run, room)
    protect(run, oil=oil)
    p = run.player.pos
    d1 = add_enemy(run, "draugur", p + Vector2(-60, -30), room=room, director=director)
    d2 = add_enemy(run, "draugur", p + Vector2(-56, 40), room=room, director=director)
    d3 = add_enemy(run, "draugur", p + Vector2(24, 0), room=room, director=director)
    tilberi = add_enemy(run, "tilberi", p + Vector2(56, 34), room=room, director=director)
    util = add_enemy(run, "utilegumadur", p + Vector2(0, -95), room=room,
                     director=director)
    run.spawn_pickup("silver", p + Vector2(60, -44), 3)
    for e in (d1, d2, d3, tilberi, util):
        e.fsm.set_state(e.chase_state)
    step(game, 30)
    # Augnablikið: draugur 3 í windup, Útilegumaðurinn miðar, sveifla á draug 3.
    for e, pos in ((d1, p + Vector2(-50, -26)), (d2, p + Vector2(-46, 34)),
                   (d3, p + Vector2(30, -2)), (tilberi, p + Vector2(52, 32)),
                   (util, p + Vector2(10, -100))):
        place(e, open_tile_center(run, pos, room))
    protect(run, oil=oil)
    d1.fsm.set_state("chase")
    d2.fsm.set_state("windup")
    d3.fsm.set_state("chase")
    util.cooldown_left_ms = 0.0
    util.fsm.set_state("windup")
    aim(game, run, d3.pos)
    step(game, 3)
    aim(game, run, d3.pos)
    press_mouse(game, 1, game.input.mouse_pos)
    step(game, 1)
    set_oil(run, oil)           # höggið gaf lýsi: lýsið aftur í oil eftir það
    return run, (d1, d2, d3)


@scene("fight_b1", steps=3)
def fight_b1(game):
    """Bardagi á 1. hæð: 3 draugar (einn í windup), tilberi, Útilegumaður að miða,
    sveifla Sunnu hittir draug, logandi eldstæði, tunna, silfur á gólfi. Lýsi 68."""
    setup_fight_b1(game, oil=68)


# ══ Spilun: 2. og 3. hæð ═══════════════════════════
FIGHT_ROOM_B2 = 7                   # Íshellar: bardagaherbergi með svelli
FIGHT_ROOM_B3 = 8                   # Grýluhellir: opið bardagaherbergi


@scene("fight_b2", steps=8)
def fight_b2(game):
    """Íshellar: Nykur í aðdraganda áhlaups (lína), Skoffín, Skotta með Kuldaský,
    svell í mynd; Sunna með Sax."""
    veteran(game)
    run = new_run(game, biome=2, weapon="sax")
    room = room_of(run, "combat", index=FIGHT_ROOM_B2)
    director = begin_fight(game, run, room)
    protect(run, oil=74)
    p = Vector2(run.player.pos)
    nykur = add_enemy(run, "nykur", p + Vector2(-70, -26), room=room, director=director)
    skoffin = add_enemy(run, "skoffin", p + Vector2(64, -40), room=room, director=director)
    skotta = add_enemy(run, "skotta", p + Vector2(56, -12), room=room, director=director)
    step(game, 4)
    protect(run, oil=74)
    skotta.cast_pos = Vector2(p + Vector2(-20, 34))
    skotta.fsm.set_state("cast")
    step(game, 20)
    for e, off in ((nykur, (-70, -26)), (skoffin, (64, -40)), (skotta, (56, -12))):
        place(e, open_tile_center(run, p + Vector2(off), room))
    put_player(run, p)
    protect(run, oil=74)
    nykur.fsm.set_state("windup")


@scene("fight_b3", steps=5)
def fight_b3(game):
    """Grýluhellir: þrír Stúfar, Hurðaskellir í aðdraganda, Ketkrókur með krókinn á
    lofti; Sunna með Galdrastaf og Ljósör á flugi."""
    veteran(game)
    run = new_run(game, biome=3, weapon="stafur")
    room = room_of(run, "combat", index=FIGHT_ROOM_B3)
    director = begin_fight(game, run, room)
    protect(run, oil=70)
    p = Vector2(run.player.pos)
    stufar = [add_enemy(run, "stufur", p + Vector2(off), room=room, director=director)
              for off in ((-60, 40), (-44, 52), (-70, 22))]
    hurd = add_enemy(run, "hurdaskellir", p + Vector2(-40, -34), room=room,
                     director=director)
    ket = add_enemy(run, "ketkrokur", p + Vector2(76, -24), room=room, director=director)
    step(game, 2)
    ket.cooldown_left_ms = 0.0
    ket.fsm.set_state("windup")
    for _ in range(60):
        protect(run, oil=70)
        place(ket, open_tile_center(run, p + Vector2(76, -24), room))
        put_player(run, p)
        step(game)
        if ket.fsm.state == "hook":
            break
    for s, off in zip(stufar, ((-60, 40), (-44, 52), (-70, 22))):
        place(s, open_tile_center(run, p + Vector2(off), room))
        s.fsm.set_state("chase")
    place(hurd, open_tile_center(run, p + Vector2(-40, -34), room))
    hurd.fsm.set_state("windup")
    aim(game, run, p + Vector2(40, 110))
    press_mouse(game, 3, game.input.mouse_pos)
    step(game, 1)
    protect(run, oil=70)


@scene("lowoil_b1", steps=3)
def lowoil_b1(game):
    """Sama herbergi og fight_b1 með lýsi 15 (rauð vignette)."""
    setup_fight_b1(game, oil=15)


@scene("dark_b1", steps=3)
def dark_b1(game):
    """Sama herbergi og fight_b1 með lýsi 0 og eldstæðið slökkt: aðeins augu sjást."""
    setup_fight_b1(game, oil=0, lit=False)


def _corridor_tile(run, room, steps_out=3):
    """Gangur út frá dyrum herbergis: tile utan allra herbergja, steps_out frá dyrum."""
    floor = run.floor
    rooms = floor.rooms

    def in_room(t):
        return any(r.contains_tile(*t) for r in rooms)

    door = sorted(room.doors[0])[0]
    frontier = [door]
    seen = {door}
    path = []
    for _ in range(steps_out + 2):
        nxt = []
        for tx, ty in frontier:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                t = (tx + dx, ty + dy)
                if t in seen or in_room(t) or floor.is_wall(*t) \
                        or not floor.is_floor_tile(*t):
                    continue
                seen.add(t)
                nxt.append(t)
        if not nxt:
            break
        path.append(sorted(nxt)[0])
        frontier = nxt
    return path[min(steps_out, len(path) - 1)], door


@scene("corridor_b1", steps=12)
def corridor_b1(game):
    """Sunna á gangi milli herbergja á 1. hæð (gengur eftir ganginum)."""
    veteran(game)
    run = new_run(game)
    protect(run)
    start = run.floor.start_room
    tile, door = _corridor_tile(run, start, steps_out=4)
    put_player(run, ((tile[0] + 0.5) * TILE, (tile[1] + 0.5) * TILE))
    step(game, 20)
    dx, dy = door[0] - tile[0], door[1] - tile[1]
    key = ("d" if dx > 0 else "a") if abs(dx) >= abs(dy) else ("s" if dy > 0 else "w")
    key_down(game, key)


@scene("elite_b1", steps=10)
def elite_b1(game):
    """Elite-herbergið á 1. hæð: Móri (Elite) og fyrsta bylgjan komin inn."""
    veteran(game)
    run = new_run(game)
    room = room_of(run, "elite")
    protect(run)
    put_player(run, open_tile_center(run, room.center_px(), room))
    for _ in range(120):
        step(game)
        if any(e.elite for e in run.enemies):
            break
    step(game, 40)


def _special_room(game, rtype):
    veteran(game)
    run = new_run(game)
    protect(run)
    room = room_of(run, rtype)
    from ..entities.props import Chest, Npc, RuneStone
    cls = {"rune": RuneStone, "chest": Chest, "merchant": Npc}[rtype]
    prop = next(p for p in run.props if isinstance(p, cls)
                and run.floor.room_at(p.pos) is room)
    put_player(run, open_tile_center(run, prop.pos + Vector2(0, 18), room))
    return run, prop


@scene("rune_room", steps=30)
def rune_room(game):
    """Rúnaherbergið: Sunna við rúnasteininn, ábendingin sést."""
    _special_room(game, "rune")


@scene("chest_room", steps=30)
def chest_room(game):
    """Kistuherbergið: Sunna við kistuna, ábendingin sést."""
    _special_room(game, "chest")


@scene("merchant_room", steps=30)
def merchant_room(game):
    """Búðarherbergið: Sunna við Huldukonuna, ábendingin sést."""
    _special_room(game, "merchant")


@scene("flare_b1", steps=6)
def flare_b1(game):
    """Blossi í gangi: þrír draugar í kringum Sunnu vankaðir."""
    veteran(game)
    run = new_run(game)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    director = begin_fight(game, run, room)
    protect(run, oil=80)
    p = run.player.pos
    for off in ((-40, -20), (38, -26), (6, 44)):
        add_enemy(run, "draugur", p + Vector2(off), room=room, director=director,
                  state="chase")
    step(game, 10)
    tap(game, "q")


@scene("dash_b1", steps=5)
def dash_b1(game):
    """Sunna í miðju Dash til hægri (eftirmyndir sjást)."""
    veteran(game)
    run = new_run(game)
    protect(run)
    start = run.floor.start_room
    put_player(run, open_tile_center(run, Vector2(start.center_px()) + Vector2(-40, 0),
                                     start))
    key_down(game, "d")
    step(game, 12)
    tap(game, "space", after=1)


@scene("death_b1", steps=45)
def death_b1(game):
    """Sunna nýdáin í bardagaherberginu (dauðafade hálfnað: 750 af 1500 ms)."""
    veteran(game)
    run = new_run(game)
    room = room_of(run, "combat", index=FIGHT_ROOM_B1)
    director = begin_fight(game, run, room)
    protect(run, oil=40)
    p = run.player.pos
    d = add_enemy(run, "draugur", p + Vector2(20, 0), room=room, director=director,
                  state="chase")
    add_enemy(run, "draugur", p + Vector2(-44, 30), room=room, director=director,
              state="chase")
    step(game, 10)
    player = run.player
    player.iframes_ms = 0.0
    player.take_damage(player.hp, d)
    game.events.flush()


@scene("stairs_b1", steps=30)
def stairs_b1(game):
    """Eftir Nátttröllið: hliðið opið, stiginn í miðjum sal og silfur á gólfi (rúnavalið
    sem opnast eftir Bossinn er valið burt)."""
    from ..states.rune_choice import RuneChoiceState
    veteran(game)
    run = new_run(game)
    protect(run)
    run._debug_boss()
    step(game, 3)
    boss = run.boss
    boss.skip_intro()
    step(game, 2)
    protect(run)
    c = hall_center(run)
    place(boss, c + Vector2(70, -50))
    put_player(run, c + Vector2(-70, 60))
    boss.die(run.player)
    for _ in range(400):
        step(game)
        top = game.stack.top
        if isinstance(top, RuneChoiceState):
            top.choose(0)
            break
    protect(run)
    put_player(run, open_tile_center(run, c + Vector2(-70, 60)))
    step(game, 10)


# ══ Vopnin í prófunarherberginu ════════════════════
def _weapon_scene(game, weapon, primary_steps=2, special_steps=12):
    """Prófunarherbergið með einum draug; sérárásin (RMB) skotin upp til hægri fyrst,
    svo aðalárásin á drauginn (primary_steps skref fyrir myndina)."""
    veteran(game)
    run = new_run(game, weapon=weapon, test_room=True)
    protect(run, oil=100)
    p = Vector2(run.player.pos)
    target = p + Vector2(34, 0)
    dr = add_enemy(run, "draugur", target)
    dr.fsm.set_state("chase")
    step(game, 4)
    place(dr, target)
    aim(game, run, p + Vector2(-50, -100))
    press_mouse(game, 3, game.input.mouse_pos)
    step(game, max(1, special_steps - primary_steps))
    place(dr, target)
    aim(game, run, dr.pos)
    press_mouse(game, 1, game.input.mouse_pos)
    return run


@scene("weapon_atgeir", steps=2)
def weapon_atgeir(game):
    """Atgeir: sveiflan á drauginn og Atgeirskast á flugi."""
    _weapon_scene(game, "atgeir")


@scene("weapon_sax", steps=2)
def weapon_sax(game):
    """Sax: högg á drauginn og Hnífakast (3 hnífar) á flugi."""
    _weapon_scene(game, "sax")


@scene("weapon_slongva", steps=4)
def weapon_slongva(game):
    """Slöngva: Steinn á leið að draugnum og Glóðarsteinn á flugi."""
    _weapon_scene(game, "slongva")


@scene("weapon_stafur", steps=2)
def weapon_stafur(game):
    """Galdrastafur: Ljósblik á drauginn og Ljósör á flugi."""
    _weapon_scene(game, "stafur")


# ══ Bossar ═════════════════════════════════════════
def boss_hall(game, biome=1, weapon="atgeir", skip=True):
    """Sunna inn í Boss-sal hæðarinnar (F10-leiðin), bardaginn hefst; skip=True
    sleppir innkomunni. Skilar (run, boss)."""
    veteran(game)
    run = new_run(game, biome=biome, weapon=weapon)
    protect(run)
    if biome > 1:
        run.ctx.bosses_defeated.extend(("natttroll", "jolakottur")[:biome - 1])
    run._debug_boss()
    step(game, 2)
    boss = run.boss
    if skip:
        boss.skip_intro()
        step(game, 1)
    protect(run)
    return run, boss


def force_pattern(boss, pattern):
    boss.pattern = boss.last_pattern = pattern
    boss.fsm.set_state("telegraph")


def hall_center(run):
    return Vector2(run.floor.boss_room.center_px())


@scene("boss_natttroll_intro", steps=4)
def boss_natttroll_intro(game):
    """Innkoma Nátttröllsins: nafnspjaldið sýnilegt."""
    run, boss = boss_hall(game, skip=False)
    for _ in range(400):
        protect(run)
        step(game)
        if run.boss_card_visible():
            break
    step(game, 20)


@scene("boss_natttroll", steps=1)
def boss_natttroll(game):
    """Nátttröllið: hrammur (Skellur) í aðdraganda og grjót að falla."""
    run, boss = boss_hall(game)
    c = hall_center(run)
    put_player(run, open_tile_center(run, c))
    run.camera.lock(run.hall_rect_px())
    braz = run.hall_braziers()
    if braz:
        max(braz, key=lambda b: b.pos.x - b.pos.y).ignite()
    place(boss, c + Vector2(110, -50))
    step(game, 30)
    protect(run)
    force_pattern(boss, "slam")
    step(game, 1)
    boss.tele_boulders()
    step(game, 28)


@scene("boss_natttroll_stone", steps=40)
def boss_natttroll_stone(game):
    """Nátttröllið dagar uppi: áhlaup inn í ljós logandi eldstæðis."""
    run, boss = boss_hall(game)
    braz = run.hall_braziers()
    b = max(braz, key=lambda b: b.pos.x - b.pos.y)
    b.ignite()
    start = Vector2(b.pos.x - 150, b.pos.y)
    put_player(run, start + Vector2(70, 0))
    run.camera.lock(run.hall_rect_px())
    place(boss, start)
    step(game, 40)
    protect(run)
    place(boss, start)
    put_player(run, start + Vector2(70, 0))
    force_pattern(boss, "charge")
    step(game, 1)
    put_player(run, start + Vector2(70, 60))
    for _ in range(300):
        if boss.fsm.state == "recover" or getattr(boss, "daybreak", False):
            break
        protect(run)
        step(game)
    put_player(run, hall_center(run) + Vector2(40, 0))


@scene("boss_jolakottur", steps=15)
def boss_jolakottur(game):
    """Jólakötturinn upplýstur af eldstæði, Stökk í aðdraganda."""
    run, boss = boss_hall(game, biome=2, weapon="sax")
    braz = run.hall_braziers()
    b = braz[0]
    b.ignite()
    step(game, 30)
    protect(run)
    put_player(run, hall_center(run))
    toward = (hall_center(run) - b.pos).normalize()
    place(boss, b.pos + toward * 24)
    force_pattern(boss, "pounce")


@scene("boss_jolakottur_dark", steps=15)
def boss_jolakottur_dark(game):
    """Jólakötturinn í myrkrinu: aðeins augun sjást (Stökk í aðdraganda)."""
    run, boss = boss_hall(game, biome=2, weapon="sax")
    run.player.lantern.spend(60, "debug")
    c = hall_center(run)
    bl = max(run.hall_braziers(), key=lambda b: (b.pos.y - b.pos.x))
    bl.ignite()
    put_player(run, c + Vector2(-20, 20))
    step(game, 30)
    protect(run)
    place(boss, c + Vector2(110, -70))
    force_pattern(boss, "pounce")


def _gryla(game):
    run, boss = boss_hall(game, biome=3, weapon="stafur")
    return run, boss


@scene("boss_gryla", steps=1)
def boss_gryla(game):
    """Grýla: Sleifakast (ausur á flugi) og pokinn hennar; tvö eldstæði loga."""
    run, boss = _gryla(game)
    c = hall_center(run)
    put_player(run, c + Vector2(-70, 20))
    braz = run.hall_braziers()
    braz[0].ignite()
    place(boss, c + Vector2(40, -10))
    step(game, 30)
    protect(run)
    force_pattern(boss, "ladles")
    for _ in range(200):
        step(game)
        if boss.fsm.state == "active":
            break
    step(game, 12)


@scene("boss_gryla_dark", steps=18)
def boss_gryla_dark(game):
    """Grýla í 3. fasa (Myrkrið): tvö eldstæði loga, Pokasveifla í viðvörun og
    Kertasníkir á leið að loga."""
    run, boss = _gryla(game)
    boss.hp = 577
    for _ in range(600):
        protect(run)
        step(game)
        if boss.shielded:
            break
    run.player.lantern.oil = 60.0
    hall = run.hall_braziers()
    hall[0].ignite()
    hall[1].ignite()
    gate = run.boss_gates[0].pos
    run.spawn_enemy("kertasnikir", Vector2(gate) + (Vector2(boss.pos) - gate).normalize() * 24)
    step(game, 40)
    put_player(run, boss.pos + Vector2(-34, 20))
    protect(run)
    force_pattern(boss, "sack")


@scene("boss_death", steps=24)
def boss_death(game):
    """Nátttröllið deyr: agnir og slow motion."""
    run, boss = boss_hall(game)
    c = hall_center(run)
    put_player(run, c + Vector2(-50, 10))
    place(boss, c + Vector2(10, 0))
    step(game, 20)
    protect(run)
    boss.hp = 1
    hurt(boss, run, 5)


# ══ Ræmur (hreyfing) ═══════════════════════════════
# Prófunarherbergið: Sunna byrjar í miðju herbergisins, sem er í miðjum skjá.
TEST_CENTER = (320, 180)


@scene("menu_strip", steps=1,
       strip=dict(frames=4, every=30, rect=(0, 0, 640, 360), scale=1))
def menu_strip(game):
    """Aðalvalmyndin í 4 römmum með 30 skrefa bili (hreyfist eitthvað?)."""
    _menu(game)


@scene("walk_strip", steps=6,
       strip=dict(frames=8, every=4, rect=(TEST_CENTER[0] - 20, TEST_CENTER[1] - 24, 96, 48)))
def walk_strip(game):
    """Sunna gengur til hægri í prófunarherberginu."""
    veteran(game)
    run = new_run(game, test_room=True)
    protect(run)
    key_down(game, "d")


@scene("swing_strip", steps=1,
       strip=dict(frames=8, every=3, rect=(TEST_CENTER[0] - 48, TEST_CENTER[1] - 32, 96, 64)))
def swing_strip(game):
    """Atgeirssveifla til hægri frá upphafi."""
    veteran(game)
    run = new_run(game, test_room=True)
    protect(run)
    step(game, 4)
    aim(game, run, run.player.pos + Vector2(60, 0))
    press_mouse(game, 1, game.input.mouse_pos)


@scene("enemy_strip", steps=1,
       strip=dict(frames=8, every=6, rect=(TEST_CENTER[0] - 24, TEST_CENTER[1] - 32, 96, 64)))
def enemy_strip(game):
    """Draugur eltir Sunnu, fer í windup og ræðst á."""
    veteran(game)
    run = new_run(game, test_room=True)
    protect(run)
    dr = add_enemy(run, "draugur", run.player.pos + Vector2(40, 0))
    dr.fsm.set_state("chase")


@scene("death_strip", steps=1,
       strip=dict(frames=8, every=3, rect=(TEST_CENTER[0] - 16, TEST_CENTER[1] - 32, 96, 64)))
def death_strip(game):
    """Draugur deyr (högg frá Sunnu)."""
    veteran(game)
    run = new_run(game, test_room=True)
    protect(run)
    dr = add_enemy(run, "draugur", run.player.pos + Vector2(34, 0))
    step(game, 2)
    place(dr, run.player.pos + Vector2(34, 0))
    hurt(dr, run, dr.hp)
