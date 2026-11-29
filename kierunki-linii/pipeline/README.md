# Pipeline `kierunki-linii`

Python 3.11+, zależności w `requirements.txt` (venv; do plansz i testów strony także
`python -m playwright install chromium`). Testy G3 wymagają `node` w PATH.

| Plik | Co robi |
|---|---|
| `rose_core.py` | metoda: kursy aktywne w dacie, kawałki ≤10 m w granicach, deduplikacja sieci (25 m, 20°), histogramy, φ, ranking; plus podział sieci na linie, histogramy linii i godzin |
| `colors.py` | kolory linii (Łódź ze `schemat-linii-lodz`, reszta z palety 24); `python colors.py` = self-check |
| `build_data.py` | pobiera/sprawdza źródła (SHA-256 zipów i granic), liczy, zapisuje `../data/`, uruchamia `verify.py` |
| `verify.py` | bramki G1 (wzorzec `expected_results.json`), G2 (niezmienniki), G6 (≤4 MB na plik) |
| `render_posters.py` | `../poster.html` → `../grafiki/<lang>/*.png`, karuzela PDF, `../og.png`; automatyczny G5 (kadr, strefy bezpieczne, nakładanie, ≥24 px) |
| `tests/test_core.py` | małe testy logiki (sortowanie, przedziały, godziny po północy, pokrycie) |
| `tests/test_g3.py` | G3: φ z `rose.js` (Node) = Python, 42 widoki + 3 z filtrem |
| `tests/test_page.py` | G4: Playwright, każda sieć × tryb × ważenie, interakcje, URL, PL/EN, motyw, PNG, 360 px |

## Odtworzenie migawki 25.11.2026

```
python pipeline/build_data.py --date 2026-11-25
python pipeline/render_posters.py
python pipeline/tests/test_core.py
python pipeline/tests/test_g3.py
python pipeline/tests/test_page.py
```

Zipy (~170 MB) trafiają do `cache/` (gitignore). Pobieranie idzie przez `curl`, bo część
instalacji Pythona na Windows nie ufa łańcuchowi certyfikatów GitHuba.

## Nowy dzień

```
python pipeline/build_data.py --date RRRR-MM-DD --update-sources
```

Bierze `static_gtfs` z `gtfs-dashboard/manifest.json`, zapisuje nowe SHA w `sources.json`, nie
porównuje ze wzorcem (G1), sprawdza niezmienniki. Brak dnia dla którejkolwiek sieci → błąd z
listą braków, nic nie jest nadpisywane w `data/`. Jeśli `frequencies.txt` obejmie kursy
tramwajów lub autobusów, skrypt przerywa z czytelnym błędem (trzeba je rozwinąć na odjazdy).

Po odświeżeniu sprawdź nagłówki plansz: „dwie główne osie” (Łódź) i „A autobusy?” mają
warunki w `poster.js` i zmieniają się same, ale przejrzyj PNG przed publikacją.
