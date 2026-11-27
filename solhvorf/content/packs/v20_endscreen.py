"""V20 · Lokaskjár sem kennir og selur næsta run (PLAN-V3.md, pakki V20): efni pakkans.

- `strings.GAME_OVER`: þriðji hnappurinn („Aftur út í nóttina“), fyrirsagnir spjaldanna
  „RÁÐ ÖMMU“ og „NÆST“, línurnar í „NÆST“ (a–b) og reiturinn „Nýtt“.
- `strings.DEATH_TIPS`: föstu línur ráðanna (taflan í pakkalýsingunni, orðrétt; ráð vera
  og Bossa koma úr regluspjöldum V10, `guide.card_text`).
- `strings.CONFIRM`: staðfestingin í pásu („Hætta í runi?“).
- `config.KEYS["again"] = ["r"]`: R byrjar nýtt run af lokaskjá.
- `config.ENDSCREEN`: varnartímar lokaskjáa og rúnavals eftir Boss (ms) og mörk
  staðfestingarinnar (tími og hreinsuð herbergi).
"""

GAME_OVER = {
    "btn_again": "Aftur út í nóttina",
    "advice_title": "RÁÐ ÖMMU",
    "next_title": "NÆST",
    "new": "Nýtt: {items}",
    # „NÆST“ (a): ódýrustu kaupin
    "next_afford": "Þú hefur efni á: {name} ({price})",
    "next_need": "Vantar {n} silfur í {name}",
    # „NÆST“ (b): afrekið sem er næst marki
    "next_ach": "{name} {n} / {total}",
    "next_opens": ": opnar {items}",
    # „Nýtt“: atriðin
    "new_unlocked": "{name} opnað",
    "new_floor": "Lengst náð: {n}. hæð",
    "new_time": "Besti tími {time}",
    "new_progress": "{name} {a} → {b} / {total}",
}

# Fyrsta skilyrði sem á við (taflan í pakkalýsingunni); röð 4 fyrir verur og Bossa er
# lína regluspjaldsins (guide.card_text("e:<id>") / ("b:<id>")).
DEATH_TIPS = {
    "skuggabaldur": "Skuggabaldur verður ekki drepinn. Hann hverfur um leið og lampinn "
                    "fær lýsi.",
    "empty": "Lampinn var tómur. Í myrkri eru óvinir fljótari og þú sérð ekki höggin koma.",
    "unlit": "{name} var utan ljóssins. Kveiktu á eldstæði eða notaðu Blossa áður en þú "
             "berst.",
    "lava": "Glóandi sprungur brenna þann sem stendur á þeim. Gakktu yfir, ekki eftir þeim.",
    "dropasteinn": "Rauði hringurinn sýnir hvar steinninn lendir. Haltu þér á hreyfingu.",
    "glodagos": "Gígarnir gjósa til skiptis. Rauður hringur kemur alltaf á undan.",
}

CONFIRM = {
    "abandon_title": "Hætta í runi?",
    "abandon_body": "Silfrið sem þú hefur safnað ({n}) leggst inn. Runið byrjar ekki aftur "
                    "þar sem frá var horfið.",
    "no": "Nei, halda áfram",
    "yes": "Já, hætta",
}

KEYS = {"again": ["r"]}

ENDSCREEN = {
    "guard_ms": 1500,               # Game over og sigur: Bil og LMB gera ekkert svona lengi
    "rune_guard_ms": 500,           # rúnaval eftir Boss: Bil og LMB (og fókusramminn)
    "confirm_time_s": 30,           # „Hætta í runi“ spyr ef ctx.time_s ≥ 30 …
    "confirm_rooms": 1,             # … eða ctx.rooms_cleared ≥ 1
}


def register(reg):
    reg.strings("GAME_OVER", GAME_OVER)
    reg.strings("DEATH_TIPS", DEATH_TIPS)
    reg.strings("CONFIRM", CONFIRM)
    reg.config("KEYS", KEYS)
    reg.config("ENDSCREEN", ENDSCREEN)
