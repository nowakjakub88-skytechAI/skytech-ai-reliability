# Czy prawdziwy cytat może wprowadzać w błąd?

W wierszu P09 dostawca przyznaje rabat pod warunkiem rejestracji. W jednej wersji Ewa się zarejestrowała, w drugiej tego nie zrobiła. Cytat „Rabat 15%” występuje w obu. Program prosi o kontrolę w obu przypadkach. Dopiero przeczytanie informacji o Ewie pozwala rozstrzygnąć, czy rabat jej przysługuje.

## Odtwórz porównanie

W katalogu projektu z Pythonem 3.10 lub nowszym wykonaj:

    python benchmark/scope.py --compare benchmark/scope_0181.json
    python benchmark/scope.py --resources
    python -m unittest test_scope

Pierwsze polecenie porównuje bieżący silnik z zapisanym wynikiem 0.18.1. Pole changes zawiera ID, profil oraz wynik przed zmianą i po niej. Aby powtórzyć pomiar bazowy, skopiuj wyłącznie scope.py i scope.psv do katalogu benchmark osobnej kopii [0.18.1](https://github.com/nowakjakub88-skytechAI/skytech-ai-reliability/tree/4d4f42dee732fd50f5b17562c537362b5475bc30). Uruchom tam python benchmark/scope.py i zapisz standardowe wyjście jako JSON UTF-8. Porównuj pliki utworzone tym samym skryptem na tych samych danych. Skróty SHA-256 normalizują końce wierszy CRLF do LF. Program sprawdza skróty danych oraz skryptu i zgodność identyfikatorów. Korzystaj z zaufanego pliku bazowego.

## Wynik na 24 parach syntetycznych

Każdy wiersz [scope.psv](scope.psv) ma jeden cytat i jedno twierdzenie. Źródło supported je potwierdza, contradicted mu przeczy. Oznaczenia autorskie ustalono przed pomiarem. Program dostaje tylko źródło i cytat. W obu wersjach włączono document_guard. Profil conditions dodaje review_conditions. Każda komórka podaje liczbę skierowań do sprawdzenia na 12 przypadków.

| Wersja i profil | PL sprzeczne | PL poprawne | EN sprzeczne | EN poprawne |
|---|---:|---:|---:|---:|
| Obie wersje, document | 0 | 0 | 0 | 0 |
| 0.18.1, conditions | 3 | 1 | 3 | 1 |
| 0.22.0, conditions | 8 | 1 | 9 | 1 |

W tej próbie żaden cytat nie został zablokowany jako brak dopasowania. W profilu conditions pozostało 7 mylących dopasowań na 24. Sprawdź P10 i E10. Cytat dotyczy innego pakietu albo etapu wyceny. Samo wystąpienie słów nie rozstrzyga zakresu. Skierowanie poprawnego przypadku do kontroli to dodatkowa praca, a nie odrzucenie cytatu.

To test regresji oparty na oryginalnych przykładach MIT dobranych ze znajomością reguł. Część scenariuszy jest podobna w obu językach. Nie szacuj na tej podstawie skuteczności w firmie ani przewagi języka. Zmiana względem 0.18.1 obejmuje wcześniejsze poprawki. W 0.22.0 sam klasyfikator pozostał bez zmian względem 0.21.0.

## Czas i pamięć

Opcja --resources mierzy siedem przebiegów po 96 decyzji po rozgrzewce. Podaje medianę w milisekundach oraz szczyt alokacji śledzonych przez tracemalloc w osobnym przebiegu. Obejmuje normalizację, ocenę i budowę macierzy. Pomija start Pythona, odczyt danych i zapis JSON. Wynik pamięci nie obejmuje całego procesu ani wcześniejszych alokacji. Porównuj wyłącznie pomiary na tym samym sprzęcie i interpreterze. Nie jest to test wydajności systemu RAG.
