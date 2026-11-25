# SÓLHVÖRF

*Lengsta nóttin.* Top-down action roguelike úr íslenskri þjóðtrú, skrifaður í Python 3.12+ og pygame-ce 2.5.8. Öll grafík og öll hljóð eru búin til í kóða; engar mynda- eða hljóðskrár fylgja.

`DESIGN.md` er hönnunarskjalið og sannleikurinn um leikinn. `PROGRESS.md` segir hvar smíðin stendur.

## Uppsetning

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
```

Á macOS og Linux er Python í `.venv/bin/python`.

## Keyrsla

```
.venv\Scripts\python main.py
```

Sjálfvirk keyrsla án glugga (bot spilar N skref og vistar skjámynd):

```
.venv\Scripts\python main.py --smoke 1800 --screenshot build/screens/smoke.png
```

## Prófanir

```
.venv\Scripts\python -m pytest -q
```
