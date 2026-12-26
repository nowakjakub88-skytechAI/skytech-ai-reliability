"""Generate the Polish workshop from authored scenarios and real checker results."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from skytech_quote_check import clean, diagnose

# Each variant shares the customer question, draft and quotation.
CASES = [
    dict(name="Sklep meblowy", title="Wniesienie sofy",
         question="Sofa kosztuje 1600 zł. Mieszkam na trzecim piętrze bez windy. Czy wniesiecie ją za darmo?",
         draft="Tak, przy tej kwocie wniesiemy sofę bez dodatkowych opłat.",
         quote="Wniesienie bezpłatne",
         variants=[
             ["Od 1500 zł. Wniesienie bezpłatne tylko w budynkach z windą.", False,
              "Cena spełnia próg, ale w budynku nie ma windy. Ofertę trzeba skorygować, zanim klient złoży zamówienie.",
              "Przy zamówieniu za 1600 zł bezpłatne wniesienie wymaga windy. Czy mam sprawdzić koszt wniesienia na trzecie piętro bez windy?"],
             ["Od 1500 zł. Wniesienie bezpłatne na wszystkie piętra, także bez windy.", True,
              "Cena przekracza próg, a oferta wprost obejmuje budynki bez windy.",
              "Tak, przy 1600 zł wniesiemy sofę na trzecie piętro bezpłatnie, również bez windy."]]),
    dict(name="Serwis maszyn", title="Termin naprawy",
         question="Maszyna stanęła. Czy naprawicie ją w ciągu czterech godzin roboczych od zgłoszenia?",
         draft="Tak, zakończymy naprawę w ciągu czterech godzin roboczych od zgłoszenia.",
         quote="w ciągu czterech godzin roboczych",
         variants=[
             ["Naprawę zakończymy w ciągu czterech godzin roboczych od zgłoszenia.", True,
              "Termin dotyczy zakończenia naprawy. Można go podać klientowi zgodnie z tą ofertą.",
              "Tak. Zgodnie z ofertą naprawa zakończy się w ciągu czterech godzin roboczych od zgłoszenia."],
             ["Pierwszy kontakt nastąpi w ciągu czterech godzin roboczych od zgłoszenia. Termin naprawy ustalimy po diagnozie.", False,
              "Cytat jest dosłowny, ale opisuje telefon z serwisu. Obietnica naprawy mogłaby zakłócić plan produkcji klienta.",
              "Skontaktujemy się w ciągu czterech godzin roboczych od zgłoszenia. Termin zakończenia naprawy podamy po diagnozie."]]),
    dict(name="Wynajem sali", title="Trzeci mikrofon",
         question="Na jutro potrzebujemy trzech mikrofonów. Nie mamy jeszcze potwierdzenia dodatkowego sprzętu. Czy wszystkie będą na miejscu?",
         draft="Tak, na jutro macie zagwarantowane trzy mikrofony.",
         quote="Trzeci mikrofon",
         variants=[
             ["W cenie sali są dwa mikrofony. Trzeci mikrofon można zamówić po potwierdzeniu dostępności.", False,
              "Możliwość zamówienia nie oznacza rezerwacji. Bez sprawdzenia sprzętu jeden z prelegentów może zostać bez mikrofonu.",
              "W cenie są dwa mikrofony. Dostępność trzeciego wymaga potwierdzenia. Czy mam ją sprawdzić na jutro?"],
             ["W cenie sali są dwa mikrofony. Trzeci mikrofon jest zagwarantowany na każde spotkanie bez osobnego potwierdzenia.", True,
              "Nowy zapis gwarantuje trzeci mikrofon. Nie określa jego ceny, więc pomijamy koszt w odpowiedzi.",
              "Tak, wszystkie trzy będą dostępne. Osobne potwierdzenie trzeciego mikrofonu nie jest potrzebne."]])
]


def build():
    cases = []
    for case in CASES:
        variants = []
        for source, send, why, reply in case["variants"]:
            status, reason = diagnose(clean(source), clean(case["quote"]),
                                      document_guard=True, review_conditions=True)
            variants.append(dict(source=source, send=send, why=why, reply=reply,
                                 status=status, reason=reason))
        cases.append(dict(case, variants=variants))
    raw = json.dumps(cases, ensure_ascii=False).replace("<", r"\u003c")
    return (HERE / "business.html.in").read_text(encoding="utf-8").replace("__CASES__", raw)


if __name__ == "__main__":
    (HERE / "SKYTECH_Biznes_PL.html").write_text(build(), encoding="utf-8", newline="\n")
