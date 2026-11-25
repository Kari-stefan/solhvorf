Þú ert að smíða SÓLHVÖRF, top-down action roguelike í Python 3.12+ og pygame-ce, eingöngu út frá DESIGN.md í þessari möppu. CLAUDE.md segir hver gerir hvað.

ÞESSI KEYRSLA ER SJÁLFVIRK. Ég er ekki við tölvuna. Ég samþykki ekkert, svara engu og prófa ekkert fyrr en þú ert búin(n). Spyrðu aldrei, bíddu aldrei eftir mér og stoppaðu ekki milli milestones. Þar sem DESIGN.md segir að stoppa eða spyrja gildir CLAUDE.md í staðinn: þú ákveður, skráir ákvörðunina í PROGRESS.md og heldur áfram.

FYRST: uppsetning (einu sinni)

A. Ef PROGRESS.md er til: lestu hana, haltu áfram þar sem frá var horfið og slepptu skrefum B–E.
B. Búðu til `.gitignore` (.venv/, __pycache__/, *.pyc, .pytest_cache/, save/, build/, .claude/settings.local.json), `requirements.txt` (pygame-ce==2.5.8), `requirements-dev.txt` (pytest), stutt README.md og PROGRESS.md eftir sniðinu í CLAUDE.md.
C. Umhverfi: `python -m venv .venv`, svo `pip install -r requirements.txt -r requirements-dev.txt` með Python úr `.venv`. Engin önnur söfn.
D. Git: ef mappan er ekki git repo, `git init -b main`. Fyrsti commit heitir „Upphaf: hönnunarskjöl og uppsetning“. Ef git vantar eða nafn og netfang eru ekki stillt í git: slepptu öllum git-skrefum, skráðu það í PROGRESS.md og haltu áfram.
E. GitHub: ef `gh auth status` sýnir innskráningu, búðu til PRIVATE repo og ýttu: `gh repo create solhvorf --private --source=. --remote=origin --push`. Ef nafnið er upptekið notarðu `solhvorf-leikur`. Ef gh vantar eða er ekki innskráð: slepptu GitHub, skráðu skipunina í PROGRESS.md og haltu áfram með local commits.

SVO: smíðaðu leikinn frá M1 til M9 án þess að stoppa

1. Lestu DESIGN.md í heild áður en þú skrifar nokkurn kóða. Kafli 23 (config.py) er sannleikurinn um allar tölur og kafli 15 geymir öll sprite-grid.
2. Fylgdu kafla 26, eitt milestone í einu, í röð. Vinnulagið, sjálfvirka hliðið eftir hvert milestone og reglurnar um ákvarðanir eru í CLAUDE.md.
3. Eftir hvert milestone sem stenst hliðið: commit „M<n>: <heiti milestone>“, `git tag m<n>`, `git push origin main --tags`, uppfærðu PROGRESS.md og byrjaðu strax á næsta.
4. Keyrðu ALDREI `python main.py` án `--smoke` eða `--benchmark --headless`: leikurinn opnar annars glugga og lýkur aldrei.
5. Föst mörk sem engin ákvörðun má brjóta: aðeins pygame-ce og pytest; engar mynda- eða hljóðskrár í leiknum; ekkert utan þessarar möppu; repo-ið er private; aldrei force push.
6. Afritaðu kafla 23 óbreyttan í solhvorf/config.py og sprite-gridin úr kafla 15 óbreytt í solhvorf/sprites.py; ekki teikna verurnar upp á nýtt. Íslenskur texti fer í strings.py.
7. Þegar M9 er lokið, eða ef þú verður að hætta samkvæmt reglu 11 í CLAUDE.md: skrifaðu lokaskýrsluna efst í PROGRESS.md, commit og push.

Byrjaðu á skrefi A.
