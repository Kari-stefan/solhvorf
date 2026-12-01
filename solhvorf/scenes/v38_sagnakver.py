"""Senur V38 · Sagnakver. Hlið á efni eru á (meta.unlocks.install), eins og leikmaður sér
leikinn; vistun í minni og föst klukka.

v38_codex_empty           kverið á nýrri vistun: Sunna og Amma séðar, allt annað skuggamynd
                          og „???“; óséð færsla valin.
v38_codex_full            fullt kver (100%): allar færslur á þrepi 3; Draugur valinn.
v38_codex_creature_story  Djákninn á Myrká á þrepi 3 (lengsta sagan): textareiturinn
                          skrunar (stikan hægra megin).
v38_hub_shelf_glow        baðstofan þegar nýtt er í kverinu: hillan glóir, Sunna stendur við
                          „[E] Sagnakverið“, blaðra Ömmu yfir henni, sex kerti V26 loga í
                          glugganum.
"""

from pygame.math import Vector2

from ..content.packs import v38_sagnakver as pack
from ..hub_features import SLOTS
from ..meta import codex
from . import scene
from .base import fixed_clock, place, step, tap, veteran

FILL = 10                               # nóg fyrir efsta þrep allra færslna


def _gated(game):
    from ..meta.unlocks import install
    fixed_clock(game)
    return install(game, gating=True)


def _hub(game):
    game.open_hub()
    game.fx.clear()
    return game.stack.top


def fill_codex(save, reg=None, keys=None):
    """Vistun þar sem færslurnar `keys` (sjálfgefið allar) eru á þrepi 3."""
    reg = codex.registry(reg)
    cx = pack.codex_of(save, create=True)
    stats, meta = save["stats"], save["meta"]
    entries = codex.catalog(reg)
    for e in entries:
        if keys is not None and e.key not in keys:
            continue
        kind, ident = e.kind, e.ident
        cx[pack.COUNTS][e.key] = FILL
        if kind == "enemy":
            stats["kills_by_enemy"][ident] = FILL
        elif kind == "boss":
            stats["bosses_defeated"][ident] = FILL
        elif kind == "weapon":
            if ident not in meta["weapons_unlocked"]:
                meta["weapons_unlocked"].append(ident)
            stats["runs_by_weapon"][ident] = FILL
        elif kind == "place" and ident in pack.PLACES:
            stats["highest_biome"] = max(int(stats.get("highest_biome") or 0),
                                         pack.PLACES[ident])
            for b in ("natttroll", "jolakottur", "gryla"):
                stats["bosses_defeated"][b] = FILL
        elif kind == "sveinn":
            sk = meta.setdefault("skammdegi", {"open": 0, "selected": 0, "best": {}})
            sk["open"] = max(int(sk.get("open", 0)), int(ident))
            sk.setdefault("best", {})["atgeir"] = 13
    if keys is None or "person:sunna" in keys:
        stats["runs_started"] = max(int(stats.get("runs_started") or 0), FILL)
    if keys is None or "person:amma" in keys:
        for g in meta["garments"]:
            meta["garments"][g] = 2
    return save


def _open_codex(game, select=None):
    hub = _hub(game)
    place(hub.player, Vector2(SLOTS["sagnakver"]["pos"]) + Vector2(0, 8))
    step(game, 2)
    tap(game, "e")
    state = game.stack.top
    if select is not None and hasattr(state, "entries"):
        i = next(k for k, e in enumerate(state.entries) if e.key == select)
        state.select(i, sound=False)
    return state


@scene("v38_codex_empty", steps=4)
def v38_codex_empty(game):
    """Ný vistun: Sunna og Amma séðar, allt annað skuggamynd og „???“."""
    _gated(game)
    _open_codex(game, select="enemy:draugur")


@scene("v38_codex_full", steps=4)
def v38_codex_full(game):
    """Fullt kver: 324 / 324 · 100% (allar færslur á þrepi 3)."""
    veteran(game, achievements=False)
    _gated(game)
    fill_codex(game.save_data)
    _open_codex(game, select="enemy:draugur")


@scene("v38_codex_creature_story", steps=4)
def v38_codex_creature_story(game):
    """Djákninn á Myrká á þrepi 3: lengsta sagan, textareiturinn skrunar."""
    veteran(game, achievements=False)
    _gated(game)
    fill_codex(game.save_data, keys={"boss:djakni", "boss:ormur", "enemy:draugur"})
    _open_codex(game, select="boss:djakni")


@scene("v38_hub_shelf_glow", steps=40)
def v38_hub_shelf_glow(game):
    """Nýtt í kverinu: hillan glóir; [E] Sagnakverið; blaðra Ömmu; sex kerti loga."""
    veteran(game, achievements=False)
    _gated(game)
    data = game.save_data
    data["stats"]["runs_started"] = 7
    data["meta"]["skammdegi"] = {"open": 7, "selected": 0,
                                 "best": {"atgeir": 6}}
    data["stats"]["kills_by_enemy"]["draugur"] = 3
    cx = pack.codex_of(data, create=True)
    cx[pack.NEW] = ["enemy:draugur"]
    cx[pack.TIERS]["enemy:draugur"] = 2
    from ..meta import story
    story.on_run_ended(game, result="death")
    hub = _hub(game)
    place(hub.player, Vector2(SLOTS["sagnakver"]["pos"]) + Vector2(16, 6))
    step(game, 2)
