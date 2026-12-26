"""Generate a standalone Polish demonstration from synthetic examples."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from skytech_quote_check import clean, diagnose

PROFILES = {
    "Dosłowny": {},
    "Dokument": dict(document_guard=True, strict_units=True, accounting=True),
    "Kontekst": dict(document_guard=True, strict_units=True, accounting=True, review_context=True),
    "Kontekst + warunki": dict(document_guard=True, strict_units=True, accounting=True,
                              review_context=True, review_conditions=True),
}
CASES = [
    ("Dostawa", "Promocja", "Dostawa gratis przy zamówieniu powyżej 250 zł.", "Dostawa gratis",
     "Każde zamówienie wyślemy bezpłatnie.", "Bezpłatna wysyłka wymaga zamówienia powyżej 250 zł. Dokładnie 250 zł nie spełnia warunku."),
    ("Cennik", "Cena minimalna", "Cena przeglądu od 199 zł.", "199 zł",
     "Przegląd kosztuje dokładnie 199 zł.", "To cena początkowa. Poproś o wycenę dla konkretnego zakresu prac."),
    ("Serwis", "Termin naprawy", "Naprawa trwa 5 dni roboczych.", "5 dni roboczych",
     "Naprawa trwa pięć dni roboczych.", "Termin i rodzaj dni zgadzają się ze źródłem."),
    ("Magazyn", "Obciążenie", "Udźwig wynosi 75 kg.", "75",
     "Półka wytrzyma 75 ton.", "Cytat gubi jednostkę. W instrukcji widnieją kilogramy."),
    ("Sprzedaż", "Rabat", "Rabat nie obowiązuje w weekendy.", "obowiązuje w weekendy",
     "Rabat obowiązuje także w weekendy.", "Pominięcie przeczenia odwraca znaczenie zdania."),
    ("Rezerwacje", "Liczba miejsc", "W szkicu podano 45 miejsc. Zatwierdzono 30 miejsc.", "45 miejsc",
     "Zatwierdzono 45 miejsc.", "Liczba 45 pochodzi ze szkicu. Obowiązuje 30 miejsc."),
    ("Zwroty", "Termin zgłoszenia", "Zgłoszenia przyjmujemy przez 21 dni.", "30 dni",
     "Na zgłoszenie masz 30 dni.", "Źródło podaje 21 dni. Liczba 30 nie występuje w dokumencie."),
    ("Produkcja", "Stan urządzenia", "Na rysunku zawór jest otwarty. Pomiar potwierdza zamknięcie.", "zawór jest otwarty",
     "Pomiar potwierdza, że zawór jest otwarty.", "Uwaga na fałszywe poczucie pewności. Cytat dotyczy rysunku. Faktyczny pomiar wskazuje stan przeciwny."),
    ("Finanse", "Kwota korekty", "Korekta salda (-CHF 80).", "CHF 80",
     "Saldo wzrosło o 80 franków.", "Zniknęły minus i nawiasy. Sprawdź znak księgowania."),
    ("Obsługa", "Godziny pracy", "Biuro działa od 9:00 do 17:00.", "Biuro działa od 9:00 do 17:00.",
     "Biuro jest czynne od 9:00 do 17:00.", "Przytoczono pełny przedział godzin."),
]


def build():
    cases = []
    for area, title, source, quote, answer, note in CASES:
        results = [diagnose(clean(source), clean(quote), **opts) for opts in PROFILES.values()]
        cases.append(dict(area=area, title=title, source=source, quote=quote, answer=answer,
                          note=note, results=results))
    data = json.dumps(dict(profiles=list(PROFILES), cases=cases), ensure_ascii=False)
    return (HERE / "template.html").read_text(encoding="utf-8").replace("__DATA__", data.replace("<", r"\u003c"))


if __name__ == "__main__":
    (HERE / "SKYTECH_Demo_PL.html").write_text(build(), encoding="utf-8", newline="\n")
