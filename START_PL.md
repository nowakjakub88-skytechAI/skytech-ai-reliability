# Pierwszy raport SKYTECH

Potrzebujesz Pythona 3.10 lub nowszego i folderu z prawem zapisu. Nie musisz zakładać konta ani podawać klucza API. Przykład używa fikcyjnej oferty. Działa lokalnie.

## Najkrótsza droga

Pobierz projekt z GitHuba przez **Code → Download ZIP** i rozpakuj. Otwórz terminal w folderze z plikiem `check.py`. Wybierz jedno polecenie.

**Windows PowerShell**

    py -3 check.py --demo proba

**Linux lub macOS**

    python3 check.py --demo proba

Otwórz `proba/raport.html` w przeglądarce. Oczekiwany nagłówek to **Do wyjaśnienia · 3 z 4**. Komunikat `failures=3` wynika z celowo przygotowanych przykładów. `Demo OK` oznacza, że narzędzie odtworzyło przewidziane wyniki.

| Wiersz | Co się wydarzyło | Co sprawdzić |
|---|---|---|
| 1 | Cytat o odbiorze występuje w ofercie | Czy odpowiedź faktycznie dotyczy odbioru osobistego? |
| 2 | „Dostawa gratis” pomija „tylko dla firm” | Czy kupujący spełnia warunek? |
| 3 | Dokument nie podaje 24 godzin | Ustal termin na podstawie właściwego źródła. |
| 4 | Brakuje starszej wersji oferty | Odszukaj ją przed oceną cytatu. |

Raport odwołuje się do numerów wierszy w `quotes.jsonl`. Źródło znajduje się w `sources.json`, a wyniki dla innych programów w `results.jsonl`. Zgodność słów nie dowodzi prawdziwości odpowiedzi.

## Instalacja na stałe

Jeśli pracujesz z projektem regularnie, w rozpakowanym katalogu utwórz nowe środowisko. Instalacja może wymagać internetu do pobrania narzędzi budowania. Poniższe polecenia nie wymagają aktywowania środowiska ani zmiany zasad PowerShell.

**Windows PowerShell**

    py -3 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --no-deps .
    .\.venv\Scripts\skytech-quote-check.exe --version
    .\.venv\Scripts\skytech-quote-check.exe --demo raport-testowy

**Linux lub macOS**

    python3 -m venv .venv
    .venv/bin/python -m pip install --no-deps .
    .venv/bin/skytech-quote-check --version
    .venv/bin/skytech-quote-check --demo raport-testowy

## Sprawdź poprawkę

Po wykonaniu najkrótszej ścieżki otwórz `proba/quotes.jsonl` w edytorze tekstu. W drugim wierszu zamień wartość „Dostawa gratis” na „Dostawa gratis tylko dla firm”. Zachowaj składnię JSON i kodowanie UTF-8. Uruchom ponownie kontrolę. W Windows zastąp `python3` przez `py -3`.

    python3 check.py --document-guard --review-conditions --report-language pl --html-report proba/po-poprawce.html proba/sources.json proba/quotes.jsonl

Teraz do wyjaśnienia pozostają wiersze 3 i 4. Pierwotne pliki wynikowe pozostają bez zmian. Własne dokumenty przechowuj poza repozytorium.

## Gdy coś nie działa

- Istniejący folder lub raport jest chroniony przed nadpisaniem. Wybierz nową nazwę.
- Przy braku obsługi dowiązań twardych wybierz lokalny dysk i nowy folder. Po błędzie tworzenia mogą pozostać pliki częściowe.
- Kod 0 w demonstracji oznacza zgodność z oczekiwanym scenariuszem. W zwykłej kontroli 0 oznacza wszystkie cytaty dopasowane, 1 oznacza co najmniej jeden wynik do sprawdzenia, a 2 oznacza błąd wykonania. Przy kodzie 2 pomiń wyniki częściowe.
