"""Generate the Polish workshop from authored scenarios and real checker results."""
import base64
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from skytech_quote_check import clean, diagnose

# Each variant shares the customer question, draft and quotation.
CASES = [
    dict(offers=["Standard", "Komfort"], name="Sklep meblowy", title="Sofa na trzecim piętrze", image="sklep",
         question="Kupuję sofę za 1600 zł. Mieszkam na trzecim piętrze bez windy. Czy wniesienie jest w cenie?",
         draft="Tak, przy tej kwocie wniesiemy sofę bez dodatkowych opłat.",
         quote="Wniesienie bezpłatne",
         variants=[
             ["Zamówienia od 1500 zł. Wniesienie bezpłatne tylko w budynkach z windą.", False,
              "Kwota przekracza 1500 zł. Pozostaje drugi warunek, czyli winda. W tym budynku jej nie ma, a w ofercie brakuje ceny wniesienia po schodach.",
              "Bezpłatnie wnosimy meble tylko w budynkach z windą. Czy mam sprawdzić koszt wniesienia sofy na trzecie piętro po schodach?"],
             ["Zamówienia od 1500 zł. Wniesienie bezpłatne na wszystkie piętra, także bez windy.", True,
              "Cena przekracza próg, a oferta wprost obejmuje budynki bez windy.",
              "Tak, przy 1600 zł wniesiemy sofę na trzecie piętro bezpłatnie, również bez windy."]]),
    dict(offers=["Ekspres", "Standard"], name="Serwis maszyn", title="Awaria na linii", image="serwis",
         question="Maszyna stanęła. Czy naprawicie ją w ciągu czterech godzin roboczych od zgłoszenia?",
         draft="Tak, zakończymy naprawę w ciągu czterech godzin roboczych od zgłoszenia.",
         quote="w ciągu czterech godzin roboczych",
         variants=[
             ["Naprawę zakończymy w ciągu czterech godzin roboczych od zgłoszenia.", True,
              "Słowa „Naprawę zakończymy” wiążą czterogodzinny termin z ukończeniem prac. Termin biegnie od zgłoszenia i obejmuje tylko godziny robocze.",
              "Tak. Zgodnie z ofertą naprawa zakończy się w ciągu czterech godzin roboczych od zgłoszenia."],
             ["Pierwszy kontakt nastąpi w ciągu czterech godzin roboczych od zgłoszenia. Termin naprawy ustalimy po diagnozie.", False,
              "Serwis ma cztery godziny robocze na pierwszy kontakt. Jeśli obiecasz naprawę w tym czasie, klient może wezwać załogę do maszyny, która nadal stoi.",
              "Skontaktujemy się w ciągu czterech godzin roboczych od zgłoszenia. Termin zakończenia naprawy podamy po diagnozie."]]),
    dict(offers=["Podstawowa", "Rozszerzona"], name="Wynajem sali", title="Trzeci mikrofon", image="sala",
         question="Jutro mamy trzech prelegentów. Nie dostałam potwierdzenia dodatkowego sprzętu. Czy na sali będą trzy mikrofony?",
         draft="Tak, jutro na sali będą do Państwa dyspozycji trzy mikrofony.",
         quote="Trzeci mikrofon",
         variants=[
             ["W cenie sali są dwa mikrofony. Trzeci mikrofon można zamówić po potwierdzeniu dostępności.", False,
              "Możliwość zamówienia nie oznacza rezerwacji. Bez sprawdzenia sprzętu jeden z prelegentów może zostać bez mikrofonu.",
              "W cenie są dwa mikrofony. Dostępność trzeciego wymaga potwierdzenia. Czy mam ją sprawdzić na jutro?"],
             ["W cenie sali są dwa mikrofony. Trzeci mikrofon jest zagwarantowany na każde spotkanie bez osobnego potwierdzenia.", True,
              "Ta oferta gwarantuje trzeci mikrofon. Nie określa jego ceny, więc pomijamy koszt w odpowiedzi.",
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
        image = (HERE / "art" / (case["image"] + ".webp")).read_bytes()
        picture = "data:image/webp;base64," + base64.b64encode(image).decode("ascii")
        cases.append(dict(case, picture=picture, variants=variants))
    raw = json.dumps(cases, ensure_ascii=False).replace("<", r"\u003c")
    return (HERE / "business.html.in").read_text(encoding="utf-8").replace("__CASES__", raw)


def walkthrough():
    """Render the same data in GitHub's built-in Markdown viewer."""
    lines = [
        "# Czy wysłać tę odpowiedź? · Wersja tekstowa",
        "[Otwórz interaktywny pokaz SKYTECH](https://htmlpreview.github.io/?https://github.com/nowakjakub88-skytechAI/skytech-ai-reliability/blob/main/demo/SKYTECH_Biznes_PL.html) · [Pobierz plik do pracy offline](https://github.com/nowakjakub88-skytechAI/skytech-ai-reliability/raw/refs/heads/main/demo/SKYTECH_Biznes_PL.html)",
        "W obu ofertach znajdziesz ten sam cytat. Czy w obu możesz złożyć klientowi taką samą obietnicę?",
        "**Wybierz branżę**  ·  [Serwis maszyn](#serwis-maszyn)  ·  [Sklep meblowy](#sklep-meblowy)  ·  [Wynajem sali](#wynajem-sali)",
        "Przeczytaj szkic AI i obie oferty. Zdecyduj, kiedy wysłać odpowiedź, a kiedy ją poprawić. Rozwiń wynik pod ofertami.",
    ]
    for i in (1, 0, 2):
        c = CASES[i]
        lines.extend(["## " + c["name"], "**Klient**  " + c["question"], "> **Szkic AI**  " + c["draft"]])
        for letter, (source, *_) in zip(c["offers"], c["variants"]):
            lines.append(f"**Oferta {letter}**  " + source.replace(c["quote"], "**" + c["quote"] + "**"))
        lines.append("<details><summary><strong>Sprawdź decyzję i zobacz odpowiedzi dla klienta</strong></summary>")
        for letter, (source, send, why, reply) in zip(c["offers"], c["variants"]):
            status, reason = diagnose(clean(source), clean(c["quote"]), document_guard=True, review_conditions=True)
            signal = {("match", "literal_match"): "Cytat dopasowany bez ostrzeżenia.",
                      ("review_context", "condition_after"): "Wykryto warunek po cytacie."}[status, reason]
            action = "Można wysłać" if send else "Popraw szkic"
            lines.extend([f"### Oferta {letter} · {action}", "**Wynik programu**  " + signal,
                          "**Komentarz autora**  " + why, "> **Propozycja odpowiedzi**  " + reply])
        lines.append("</details>")
    lines.extend(["## Co sprawdzić w swojej firmie?",
                  "Przy najbliższej odpowiedzi AI zapytaj, **czego dotyczy obietnica, kogo obejmuje i jakiego potwierdzenia jeszcze brakuje**. Gdy źródło tego nie rozstrzyga, poproś o wyjaśnienie przed wysłaniem.",
                  "Przykłady są fikcyjne. Program porównał tylko cytat z dokumentem i wybranymi regułami. Decyzje i omówienia przygotowali autorzy. Niczego tu nie wysyłasz.",
                  "[Przeprowadź pokaz z zespołem](ROZMOWA_PL.md) · [Sprawdź własne cytaty lokalnie](../START_PL.md) · [Pobierz demonstrator z licznikiem postępu](https://github.com/nowakjakub88-skytechAI/skytech-ai-reliability/raw/refs/heads/main/demo/SKYTECH_Biznes_PL.html)"])
    return "\n\n".join(lines) + "\n"


if __name__ == "__main__":
    (HERE / "SKYTECH_Biznes_PL.html").write_text(build(), encoding="utf-8", newline="\n")
    (HERE / "POKAZ_PL.md").write_text(walkthrough(), encoding="utf-8", newline="\n")
