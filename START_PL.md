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

## Sprawdź poprawkę na kopii

Zostaw oryginalny plik i raport bez zmian. Jeśli korzystasz z krótkiej ścieżki, pozostań w folderze z plikiem `check.py` i katalogiem `proba`. Jeśli program jest zainstalowany, możesz też użyć go poza repozytorium.

**Po instalacji** w folderze projektu zapamiętaj ścieżkę do programu. Potem w tym samym terminalu przejdź do pustego folderu roboczego i utwórz tam demonstrację.

| System | W folderze projektu | W pustym folderze |
|---|---|---|
| PowerShell | `$skytech = (Resolve-Path '.\.venv\Scripts\skytech-quote-check.exe').Path` | `& $skytech --demo proba` |
| Linux lub macOS | `skytech="$PWD/.venv/bin/skytech-quote-check"` | `"$skytech" --demo proba` |

**Na obu ścieżkach** po komunikacie `Demo OK` skopiuj plik w menedżerze plików lub poleceniem poniżej. Jeśli kopia lub nowy raport już istnieje, zatrzymaj się i użyj świeżego folderu.

PowerShell

    if (Test-Path -LiteralPath 'proba/quotes-poprawione.jsonl') { throw 'Kopia już istnieje' }
    Copy-Item -LiteralPath 'proba/quotes.jsonl' -Destination 'proba/quotes-poprawione.jsonl'

Linux lub macOS

    cp -i proba/quotes.jsonl proba/quotes-poprawione.jsonl

W pliku **proba/quotes-poprawione.jsonl** zmień tylko w drugim wierszu „Dostawa gratis” na „Dostawa gratis tylko dla firm”. Zachowaj składnię JSON i kodowanie UTF-8. Uruchom kontrolę na kopii.

    python3 check.py --document-guard --review-conditions --report-language pl --html-report proba/po-poprawce.html proba/sources.json proba/quotes-poprawione.jsonl

Na krótkiej ścieżce w Windows zastąp `python3 check.py` przez `py -3 check.py`. Po instalacji poza repozytorium użyj zamiast `python3 check.py` polecenia `& $skytech` w PowerShell lub `"$skytech"` w Linux i macOS.

Otwórz `proba/po-poprawce.html`. Oczekiwany wynik to **Do wyjaśnienia · 2 z 4**. Wiersze 3 i 4 nadal wymagają sprawdzenia, więc kod 1 jest prawidłowy. Pierwszy raport i plik results.jsonl nadal opisują pierwotne dane.

## Gdy coś nie działa

- Istniejący folder lub raport jest chroniony przed nadpisaniem. Wybierz nową nazwę.
- Przy braku obsługi dowiązań twardych wybierz lokalny dysk i nowy folder. Po błędzie tworzenia mogą pozostać pliki częściowe.
- Kod 0 w demonstracji oznacza zgodność z oczekiwanym scenariuszem. W zwykłej kontroli 0 oznacza wszystkie cytaty dopasowane, 1 oznacza co najmniej jeden wynik do sprawdzenia, a 2 oznacza błąd wykonania. Przy kodzie 2 pomiń wyniki częściowe.
