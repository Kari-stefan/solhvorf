"""V36 · Amma talar, heimkoman, eftirmáli og sannur endir (PLAN-V3.md, V36): efni pakkans.

Allir textar eru ORÐRÉTT úr `tools/v3/efni_V36.md` (aðallotan skrifar þá; notandinn les
yfir í lokin). Einingin flytur ekki inn pygame (X17).

- `AMMA_LINES` (strings): lykill → lína (str) eða línur til skiptis (tuple):
  söguáfangar (`first_visit` … `threttandinn`), kaup (`afford_garment` með `{flík}`,
  `new_weapon`), `killed_by:<id>` (tvær línur: lína 1 þegar
  `deaths_by_source[id] % 2 == 1`, annars lína 2), `abandoned` (tvær), `victory` (fjórar,
  nr. `runs_won % 4`), `weapon:<id>` (ein), `general` (tólf, nr. `runs_started % 12`) og
  `first_visit_hint` (lína undir silfrinu í fyrstu heimsókn). `reg.strings` býr töfluna
  til, svo pakki sem hleðst á undan eða á eftir (V35: `killed_by:ormur`, `fall_ormur`)
  bætir sínum lyklum í hana á sama sniði.
- `STORY_AFTER`, `EPILOGUE`, `CREDITS`, `THRETTANDINN` (strings): töflur {nr.: lína}, nr.
  1, 2, … í röð efnisskjalsins (`meta/story.py::table_lines` les þær í röð).
- Vistun: `meta.story = {"said": [], "mentioned": [], "year": 0, "endings": []}` (klemmt:
  listar af strengjum, year ≥ 0) og uppfærslan `v36_story_year` (eldri vistun: year =
  stats.runs_won, einu sinni, við fyrstu hleðslu).
- Opnun: `decor:jolastjarna` undir afrekinu `threttandinn` (V26).
- Hlustandi: `run_ended` (`on_run_ended` hér; meta/story.py flytur það inn): year = runs_won og merki um
  heimkomu (game.v36_homecoming) fyrir blöðruna og morgunroðann.
"""

# Lyklarnir (sömu og meta/story.py les; pakkinn flytur ekki inn meta/, svo vistun og
# afrek séu ekki flutt inn í miðri hleðslu efnisskrárinnar)
KILLED_PREFIX = "killed_by:"
WEAPON_PREFIX = "weapon:"
ABANDONED_KEY = "abandoned"
VICTORY_KEY = "victory"
GENERAL_KEY = "general"
HINT_KEY = "first_visit_hint"
SAVE_PATH = ("meta", "story")
LIST_KEYS = ("said", "mentioned", "endings")
UPGRADE_ID = "v36_story_year"

# ── 1 · Söguáfangar (sagðir einu sinni, í þessari röð; meta/story.MILESTONES) ──
MILESTONE_LINES = {
    "first_visit": "Farðu varlega, Sunna mín. Þetta er síðasti lampinn.",
    "first_death": "Komdu inn í hlýjuna, Sunna mín. Silfrið þitt dugar í prjónana mína.",
    "fall_natttroll": "Tröllið dagaði uppi. Nú stendur það sem steinn uns næsta nótt vekur "
                      "það.",
    "fall_jolakottur": "Kötturinn hvarf í skuggann. Sá sem á nýja flík þarf ekki að óttast "
                       "hann.",
    "fall_djakni": "Klukkurnar sendu djáknann aftur í gröfina. Guðrún getur sofið í nótt.",
    "first_gryla": "Þú sást hana þá. Hún óttast aðeins ljósið: láttu eldana fjóra loga.",
    "win_1": "Sólin kom upp. En Grýla deyr aldrei alveg, og hún á þrettán syni.",
    "win_2": "Tvisvar hefur þú sótt sólina. Fjallið man eftir þér núna, Sunna mín.",
    "win_3": "Þriðja sólin, Sunna mín. Næsta vetur vakna sveinar Grýlu fyrr.",
    "first_skammdegi": "Þú kveiktir á kerti í glugganum. Þá vita sveinarnir að þú kemur.",
    "all_garments": "Nú á ég ekkert garn eftir, og þú ert klædd frá hvirfli til ilja.",
    "all_weapons": "Kistan er tóm og hendurnar þínar fullar. Veldu það sem hæfir nóttinni.",
    "threttandinn": "Þrettán kerti, þrettán sveinar. Nú halda þeir heim og jólin eru úti.",
}

# ── 2 · Kaup ──
PURCHASE_LINES = {
    "afford_garment": "Ég á garn í {flík}. Komdu og talaðu við mig.",
    "new_weapon": "Það er eitthvað nýtt í vopnakistunni.",
}

# ── 3a · Hvað drap (lína 1, lína 2) ──
KILLED_BY = {
    "draugur": ("Draugar þola illa ljós. Í myrkri bítur vopnið þitt bara hálft á þá.",
                "Hleyptu draugnum ekki út úr ljósinu, barnið mitt. Þar er hann veikastur."),
    "utilegumadur": ("Útilegumenn kasta grjóti úr fjarska. Stattu bak við stólpa þegar hann "
                     "miðar.",
                     "Hann kastar þegar línan er heil. Stígðu til hliðar og hlauptu svo að "
                     "honum."),
    "nykur": ("Nykurinn hleypur beint og getur ekki beygt. Láttu hann renna á vegg.",
              "Stattu aldrei fyrir nykri. Víktu, og sláðu meðan hann er vankaður."),
    "skoffin": ("Augnaráð skoffíns drepur. Blindaðu það með Blossa áður en það horfir.",
                "Horfðu ekki í augun á skoffíni. Stökktu þvert á línuna sem það dregur."),
    "stufur": ("Stúfarnir eru smáir en þrír saman. Láttu þá hópast og sláðu þá alla í einu.",
               "Einn stúfur er lítið mál. Það eru hinir tveir sem bíta í hælana."),
    "hurdaskellir": ("Hurðaskellir skellir svo húsið nötrar. Stökktu í gegnum bylgjuna.",
                     "Eftir skellinn stendur hann móður. Þá er lag að slá hann."),
    "ketkrokur": ("Ketkrókur krækir í þig með stönginni. Stökktu þvert á rauðu línuna.",
                  "Láttu hann ekki draga þig til sín, Sunna mín. Krókurinn fer bara beint."),
    "skuggabaldur": ("Skuggabaldur verður ekki veginn. Hann kemur þegar lampinn tæmist og fer "
                     "þegar hann fær lýsi.",
                     "Hann beið eftir að lampinn tæmdist. Finndu lýsi, þá hverfur hann aftur."),
    "natttroll": ("Nátttröll þola ekki dagsbirtu. Vankaðu það og kveiktu ljós: þá verður það "
                  "að steini.",
                  "Láttu tröllið hlaupa á vegg. Vankað tröll dagar uppi í ljósi elds eða "
                  "Blossa."),
    "jolakottur": ("Þú sérð bara augun í honum. Kveiktu eldana í salnum, þá sérðu hann allan.",
                   "Jólakötturinn slekkur eldana þína. Kveiktu þá aftur, annars sérðu hann "
                   "ekki."),
    "gryla": ("Þegar hún slekkur ljósin bítur ekkert á hana fyrr en öll fjögur loga.",
              "Grýla kallar á sveinana sína þegar hún þreytist. Láttu þá ekki umkringja þig."),
    "lava": ("Glóandi hraunið brennir í gegnum skó. Gakktu í kringum það, barnið mitt.",
             "Hraunið lýsir fallega en það drepur. Horfðu niður fyrir fæturna á þér."),
    "utburdur": ("Útburðurinn vælir og lampinn dofnar. Felldu hann áður en myrkrið nær þér.",
                 "Væl útburðar meiðir ekki sjálft. Það er myrkrið á eftir sem er hættulegt."),
    "sending": ("Sending fer í gegnum veggi og finnur þig alltaf. En eitt högg dugar á hana.",
                "Flýðu ekki sendingu, hún eltir. Snúðu þér við og sláðu hana einu sinni."),
    "haugbui": ("Haugbúinn fer aldrei langt frá haugnum. Farðu framhjá ef þú þarft ekki féð.",
                "Haugaeldurinn gefur honum afl. Blossi slekkur eldinn um stund."),
    "gluggagaegir": ("Gluggagægir stendur kyrr meðan þú horfir á hann í ljósi. Snúðu aldrei "
                     "baki við.",
                     "Hann færir sig þegar þú lítur undan. Hafðu augun á honum og lampann á "
                     "lofti."),
    "dropasteinn": ("Þegar loftið er laust sýnir rauður hringur hvar steinninn lendir. Farðu "
                    "undan.",
                    "Stattu aldrei kyrr undir lausu lofti, barnið mitt. Steinarnir bíða ekki."),
    "glodagos": ("Gígarnir gjósa til skiptis og rauði hringurinn kemur fyrst. Fylgstu með "
                 "þeim.",
                 "Jörðin varar við áður en hún gýs. Rautt þýðir að þú átt að fara."),
    "thorgeirsboli": ("Þorgeirsboli dregur húðina á eftir sér. Slóðin hægir á þér; Blossi "
                      "brennir hana.",
                      "Láttu bolann hlaupa á vegg eins og nykurinn. Hann sér ekkert fyrir "
                      "bræði."),
}

# ── 3b · Hvað drap, upptök v3 (V25, V29, V34) ──
KILLED_BY_V3 = {
    "tilberamodir": ("Tilberamóðirin situr kyrr og lætur aðra stela. Felldu tilberana á "
                     "heimleiðinni.",
                     "Þýfið læknar hana. Náðu tilberunum áður en þeir komast heim til hennar."),
    "gattathefur": ("Gáttaþefur finnur lyktina og sogar þig til sín. Stökktu burt áður en hann "
                    "bítur.",
                    "Hann hefur langt nef og stuttar tennur. Vertu ekki fyrir framan nefið á "
                    "honum."),
    "afturganga": ("Afturgangan rís aftur úr myrkri mold. Felldu hana í ljósi elds eða Blossa.",
                   "Sá sem deyr í ljósi liggur kyrr. Mundu það þegar þú fellir afturgöngu."),
    "hverafugl": ("Hverafuglar synda í glóandi sprungum. Sláðu þá meðan þeir eru uppi.",
                  "Hann kemur upp úr annarri sprungu en hann fór niður í. Fylgstu með þeim "
                  "öllum."),
    "svipur": ("Svipur sést aðeins í svip. Bíddu eftir honum og sláðu um leið og hann birtist.",
               "Hann hverfur og kemur aftur við hlið þér. Stattu ekki kyrr meðan hann er "
               "horfinn."),
    "skeljaskrimsli": ("Skeljarnar hlífa því að framan. Komdu aftan að því eða vankaðu það með "
                       "Blossa.",
                       "Hlustaðu eftir hringlinu í skeljunum. Það snýr sér hægt: hlauptu í "
                       "kringum það."),
    "bjugnakraekir": ("Bjúgnakrækir hangir í rjáfrinu. Þegar skugginn á gólfinu stækkar dettur "
                      "hann.",
                      "Þú nærð ekki til hans uppi. Forðastu skuggann og sláðu þegar hann lendir."),
    "skyrgamur": ("Skyrgámur kastar skyri þangað sem þú stendur. Stattu ekki í pollinum.",
                  "Í skyrinu ertu sein á þér, barnið mitt. Gakktu í kringum pollana."),
    "djakni": ("Djákninn er dauður og hálfónæmur fyrir höggum. Hringdu kirkjuklukkunni.",
               "Klukkan þegir í myrkri. Haltu eldinum við hana logandi og hringdu svo."),
}

# ── 3c · Hætt ──
ABANDONED = (
    "Þú snerir við í tæka tíð. Það er engin skömm að koma heim, Sunna mín.",
    "Nóttin bíður til morguns. Hvíldu þig og reyndu aftur.",
)

# ── 3d · Sigur sem er ekki söguáfangi (nr. runs_won % 4) ──
VICTORY = (
    "Sólin kom upp eina ferðina enn. Sestu, ég á heitt á könnunni.",
    "Þú ert orðin vön fjallinu. En það venst aldrei þér, mundu það.",
    "Enn eitt árið fær sína sól. Ég prjóna á meðan þú hvílir þig.",
    "Grýla sefur fram á næsta vetur. Það er þér að þakka, barnið mitt.",
)

# ── 3e · Fyrsta lokna run með vopni ──
WEAPON_LINES = {
    "atgeir": "Atgeirinn er langur og seinn. Haltu óvinunum frá þér með honum.",
    "sax": "Saxið er stutt og snöggt. Þú verður að þora nær með það í hendi.",
    "slongva": "Slöngvan nær langt en ver þig ekki. Hafðu alltaf bil á milli.",
    "stafur": "Galdrastafurinn fyllir lampann þegar hann hittir. Sláðu oft með honum.",
    "rimmugygur": "Rimmugýgur er þung öxi. Hladdu höggið og láttu hana um verkið.",
    "bogi": "Dragðu bogann til fulls áður en þú sleppir. Örvar kvikna við eldstæði.",
    "fotbitur": "Fótbítur ver þig ef þú lyftir honum á réttu augnabliki. Æfðu það.",
}

# ── 4 · Almennt (nr. runs_started % 12) ──
GENERAL = (
    "Mundu: tómur lampi kallar á Skuggabaldur.",
    "Kveiktu á eldstæðunum, barnið mitt. Þau loga þótt lampinn dofni.",
    "Það sem þú sérð ekki er fljótara en þú heldur.",
    "Tilberinn stelur og hleypur. Náðu honum strax, þá færðu meira en hann tók.",
    "Rautt á gólfinu þýðir hætta. Farðu af því áður en það fyllist.",
    "Lýsið er bæði líf þitt og gjaldmiðill. Eyddu því ekki í óþarfa.",
    "Blossinn lýsir upp það sem felur sig. En hann kostar lýsi.",
    "Tunnurnar í hellunum geyma lýsi. Brjóttu þær áður en lampinn tæmist.",
    "Rúnirnar á steinunum eru eldri en bærinn okkar. Veldu þær sem hæfa vopninu.",
    "Huldukonan selur dýrt en svíkur engan. Geymdu silfur handa henni.",
    "Fjögur innsigli halda salnum lokuðum. Hreinsaðu herbergin til að brjóta þau.",
    "Silfrið kemur heim með þér þótt ljósið slokkni. Ég prjóna úr því.",
)

# ── 8 · Fyrsta heimsókn (lína undir silfrinu) ──
FIRST_VISIT_HINT = "Dyrnar út í nóttina eru efst í stofunni."

# ── 5 · Titilskjár eftir sigur ──
STORY_AFTER = (
    "Sólin kom upp. Svo lengdi nóttina aftur.",
    "Á hverjum vetri sofnar sólin í fjallinu.",
    "Og á hverjum vetri fer einhver að sækja hana.",
)

# ── 6 · Eftirmáli og kreditlisti (engin nöfn fólks) ──
EPILOGUE = (
    "Sunna leysti hnútinn á pokanum.",
    "Sólin reis upp úr hellinum og yfir fjallið.",
    "Lengsta nóttin var liðin.",
    "Í baðstofunni slökkti Amma á kertinu og lagði frá sér prjónana.",
    "En Grýla deyr aldrei alveg.",
    "Og að ári lengir nóttina á ný.",
)
CREDITS = (
    "SÓLHVÖRF · 2026",
    "Öll grafík, hljóð og tónlist verða til í kóða.",
    "Verurnar eru úr íslenskri þjóðtrú.",
    "Íslenzkar þjóðsögur og ævintýri · Jón Árnason, 1862–1864",
    "Jólin koma · Jóhannes úr Kötlum, 1932",
    "Takk fyrir að spila.",
)

# ── 7 · Þrettándinn ──
THRETTANDINN = (
    "Á þrettándanum brann bálið á hlaðinu.",
    "Sveinarnir þrettán gengu til fjalla, einn af öðrum.",
    "Enginn þeirra leit um öxl.",
    "Kertasníkir fór síðastur og skildi eftir eitt kerti.",
    "Amma setti það í gluggann.",
    "Jólin voru úti og dagurinn lengdist um hænufet.",
    "Sunna hengdi lampann á snagann við dyrnar.",
    "Hann logar enn.",
)

UNLOCK = ("decor", "jolastjarna", "threttandinn", "Jólastjarna")

# ── X28 (samsetning b7) ── {flík} í afford_garment: nafnið í þolfalli með litlum staf
# (tools/v3/efni_V36.md, kafli 2); meta/story.py fellur á GARMENT_NAMES ef id vantar.
GARMENT_NAMES_ACC = {
    "vettlingar": "vettlinga",
    "hufa": "húfu",
    "skor": "sauðskinnsskó",
    "sokkar": "sokka",
    "trefill": "trefil",
    "peysa": "lopapeysu",
}


def amma_lines():
    """AMMA_LINES eins og pakkinn skráir þá (lykill → str eða tuple)."""
    out = dict(MILESTONE_LINES)
    out.update(PURCHASE_LINES)
    for source, pair in {**KILLED_BY, **KILLED_BY_V3}.items():
        out[KILLED_PREFIX + source] = tuple(pair)
    out[ABANDONED_KEY] = tuple(ABANDONED)
    out[VICTORY_KEY] = tuple(VICTORY)
    for wid, line in WEAPON_LINES.items():
        out[WEAPON_PREFIX + wid] = line
    out[GENERAL_KEY] = tuple(GENERAL)
    out[HINT_KEY] = FIRST_VISIT_HINT
    return out


def default_value():
    return {"said": [], "mentioned": [], "year": 0, "endings": []}


def _int(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        return 0
    try:
        return max(0, int(value))
    except (OverflowError, ValueError):
        return 0


def clamp_save(value):
    """Klemmun meta.story: listarnir verða listar af strengjum (tvítekningar burt, röð
    heldur), year heiltala ≥ 0; aðrir lyklar haldast."""
    out = dict(value) if isinstance(value, dict) else default_value()
    for key in LIST_KEYS:
        raw = out.get(key)
        items = raw if isinstance(raw, list) else []
        out[key] = list(dict.fromkeys(x for x in items if isinstance(x, str)))
    out["year"] = _int(out.get("year"))
    return out


def upgrade_year(data):
    """Eldri vistun, einu sinni (fyrsta hleðsla): meta.story.year = stats.runs_won."""
    if not isinstance(data, dict):
        return
    stats = data.get("stats") if isinstance(data.get("stats"), dict) else {}
    meta = data.get("meta")
    if not isinstance(meta, dict):
        meta = data["meta"] = {}
    story = meta.get("story")
    if not isinstance(story, dict):
        story = meta["story"] = default_value()
    story["year"] = max(_int(story.get("year")), _int(stats.get("runs_won")))


# ── Heimkoman (hlustandinn á run_ended) ──
# Lagfæring 1 eftir samsetningu bylgju 7: efnispakki má ekki flytja inn meta/ (heldur ekki
# letilega; tests/test_v03_content.py), og efnisskráin tengir aðeins föll sem pakkinn á
# (reg.listener → content.attach í Game.__init__, svo hlustandinn er virkur í hverju runi,
# líka áður en baðstofan er opnuð). Föllin eru því hér, með staðalsafninu einu, og
# meta/story.py flytur þau inn (story.ensure_story, sync_year, on_run_ended, HOMECOMING_ATTR).
HOMECOMING_ATTR = "v36_homecoming"      # {"result": …, "taken": set()} á game


def ensure_story(save):
    """meta.story í vistuninni (búið til ef það vantar); skilar dict-inu."""
    if not isinstance(save, dict):
        return None
    meta = save.get("meta")
    if not isinstance(meta, dict):
        meta = save["meta"] = {}
    story = meta.get("story")
    if not isinstance(story, dict):
        story = meta["story"] = default_value()
    for key in LIST_KEYS:
        if not isinstance(story.get(key), list):
            story[key] = []
    if not isinstance(story.get("year"), int) or isinstance(story.get("year"), bool):
        story["year"] = 0
    return story


def sync_year(save):
    """story.year = stats.runs_won; skilar árinu."""
    story = ensure_story(save)
    if story is None:
        return 0
    stats = save.get("stats") if isinstance(save.get("stats"), dict) else {}
    story["year"] = _int(stats.get("runs_won"))
    return story["year"]


def on_run_ended(game, result=None, **_):
    """run_ended: year = runs_won og merki um heimkomu á game (blaðran, morgunroðinn)."""
    save = getattr(game, "save_data", None)
    if isinstance(save, dict):
        sync_year(save)
    try:
        setattr(game, HOMECOMING_ATTR, {"result": result, "taken": set()})
    except (AttributeError, TypeError):
        pass


def _numbered(lines):
    return {i + 1: line for i, line in enumerate(lines)}


def register(reg):
    have = getattr(reg.targets.strings, "AMMA_LINES", {})
    reg.strings("AMMA_LINES", {k: v for k, v in amma_lines().items() if k not in have})
    reg.strings("STORY_AFTER", _numbered(STORY_AFTER))
    reg.strings("EPILOGUE", _numbered(EPILOGUE))
    reg.strings("CREDITS", _numbered(CREDITS))
    reg.strings("THRETTANDINN", _numbered(THRETTANDINN))
    reg.strings("GARMENT_NAMES_ACC", GARMENT_NAMES_ACC)                 # ── X28 ──
    reg.save_default(SAVE_PATH, default_value(), clamp=clamp_save)
    reg.save_upgrade(UPGRADE_ID, upgrade_year)
    reg.unlock(*UNLOCK)
    reg.listener("run_ended", on_run_ended)
