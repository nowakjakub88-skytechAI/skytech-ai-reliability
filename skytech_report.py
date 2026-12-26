"""Offline batch summary. Only verifier-generated fields reach this module."""
from collections import Counter
from html import escape
import os
from shutil import copyfileobj
from tempfile import NamedTemporaryFile, TemporaryFile

GROUPS = {
    "match": ("matched", "Literal match"),
    "review_context": ("review", "Check context"),
    "review_negation": ("review", "Check negation"),
    "missing_quote": ("missing", "No valid match"),
    "unknown_source": ("input", "Unknown source"),
    "invalid_row": ("input", "Invalid row"),
}
FILTERS = {"all": "All lines", "matched": "Matched", "review": "Review",
           "missing": "Unmatched", "input": "Input issues"}
FLAGS = ("document_guard", "strict_units", "accounting", "review_context",
         "strict_numbers", "whole_words", "check_negation", "typography", "review_conditions")
PL_STATUS = {
    "match": "Tekst dopasowany", "review_context": "Sprawdź kontekst",
    "review_negation": "Możliwe zaprzeczenie", "missing_quote": "Brak dopasowania",
    "unknown_source": "Brak źródła", "invalid_row": "Błąd danych",
}
PL_FILTERS = {"all": "Wszystkie", "matched": "Dopasowania", "review": "Do oceny",
              "missing": "Bez dopasowania", "input": "Błędy danych"}
PL_FLAGS = dict(document_guard="ochrona granic i negacji", strict_units="jednostki",
                accounting="kwoty", review_context="kontekst", strict_numbers="liczby",
                whole_words="pełne słowa", check_negation="negacje", typography="typografia",
                review_conditions="warunki i wyjątki")
PL_ACTIONS = {
    "restriction_before": "Przeczytaj ograniczenie przed cytatem. Sprawdź, kogo obejmuje.",
    "limit_before": "Ustal, czy liczba oznacza minimum, maksimum lub cenę początkową.",
    "condition_after": "Sprawdź warunek lub wyjątek po cytacie. Ustal, czy dotyczy tej sprawy.",
    "check_punctuation": "Porównaj cudzysłowy, myślniki i wielokropki z oryginałem.",
    "check_invisible": "Sprawdź niewidoczne separatory i znaki podziału wyrazów.",
    "check_width": "Porównaj warianty szerokości znaków w obu tekstach.",
    "check_case": "Porównaj wielkość liter, zwłaszcza w identyfikatorach.",
    "check_digits": "Porównaj zapis cyfr w obu tekstach i sprawdź pełną wartość.",
    "check_forms": "Sprawdź ligatury, liczby rzymskie i znak numeru.",
    "draft_marker": "Odszukaj zatwierdzoną wersję. Cytat może pochodzić ze szkicu.",
    "competing_value": "Porównaj różne wartości przy tej samej nazwie. Ustal właściwy zakres.",
    "literal_match": "Porównaj sens zdania z odpowiedzią AI. Potwierdź wersję dokumentu i wyjątki.",
    "text_absent": "Odszukaj oryginalne brzmienie i sprawdź wersję dokumentu.",
    "numeric_boundary": "Przepisz całą liczbę razem ze znakiem i separatorami.",
    "quantity_boundary": "Uwzględnij jednostkę miary oraz tolerancję.",
    "monetary_boundary": "Sprawdź pełną kwotę, walutę, znak i nawiasy.",
    "word_boundary": "Przytocz cały wyraz lub identyfikator.",
    "adjacent_negation": "Sprawdź przeczenie przed cytatem. Przytocz pełne zdanie.",
    "context_marker": "Przeczytaj poprzedzające zastrzeżenie i oceń jego zakres.",
    "unknown_source": "Porównaj identyfikator z listą źródeł. Przywróć właściwą wersję dokumentu.",
    "invalid_row": "Popraw składnię JSON. Podaj niepuste pola source i quote bez powtórzonych kluczy.",
}


def pl_summary(counts):
    pending = counts["all"] - counts["matched"]
    steps = []
    for group, task in (("input", "Popraw dane i ponów kontrolę"),
                        ("missing", "Odszukaj cytaty w oryginale"),
                        ("review", "Przeczytaj pełne zdania z zastrzeżeniami")):
        if counts[group]:
            steps.append(f'<li>{task} ({counts[group]}).</li>')
    steps.append('<li>Przed użyciem porównaj każde twierdzenie z dokumentem i zapisz decyzję osoby odpowiedzialnej.</li>')
    return (f'<aside><h2>Do wyjaśnienia · {pending} z {counts["all"]}</h2>'
            '<p>Każdy wiersz ma jeden wynik. Liczby dotyczą cytatów, nie całych odpowiedzi AI.</p>'
            '<ol>' + ''.join(steps) + '</ol>'
            '<strong>Decyzja człowieka · do uzupełnienia poza raportem</strong>'
            '<p>Przy numerze wiersza zapisz decyzję, uzasadnienie i datę. Po poprawkach sprawdź cytat ponownie.</p></aside>')


HEAD = """<!doctype html>
<html lang="@LANG@"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>@TITLE@ · SKYTECH</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f6fb;color:#142744;font:16px/1.5 system-ui,sans-serif}
main{width:min(1020px,94%);margin:32px auto}header{background:linear-gradient(115deg,#101d39,#153873);
border-radius:20px;padding:clamp(20px,4vw,40px);color:white}
.brand{font-size:13px;font-weight:750;letter-spacing:2px;color:#8ce4ff}
h1{font-size:clamp(30px,5vw,46px);margin:14px 0 0;letter-spacing:-1px}
p{margin:6px 0 16px}.profile{font-size:14px;color:#cee2ff}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0}
label{background:white;border:1px solid #c5d2e4;flex:1 1 124px;padding:12px 16px;border-radius:12px;
cursor:pointer;position:relative;font-size:14px;font-weight:600}
label b{display:block;font:700 26px/1.2 system-ui}
input{position:absolute;right:10px;top:10px;accent-color:#1153ba}
label:focus-within{outline:3px solid #0754d3;outline-offset:2px}
label:has(:checked){background:#e2eeff;border-color:#125bc7;color:#103e89}
section{background:white;padding:0 20px;border-radius:14px;border:1px solid #dfe6f2}
article{display:grid;grid-template-columns:80px 165px 1fr;gap:12px;padding:16px 0;align-items:start;
break-inside:avoid}article+article{border-top:1px solid #e3eaf3}
strong{font-variant-numeric:tabular-nums}span{font-size:14px;font-weight:650;padding:4px 10px;
border-radius:7px;justify-self:start;background:#e8eef8;color:#284473}
.matched span{background:#d7f6ec;color:#075b49}.review span{background:#fff0cd;color:#794607}
.missing span{background:#ffe5ec;color:#932345}code{font-size:13px;color:#465977}
footer{padding:18px 0;font-size:14px;color:#435773}
@media screen{
main:has(#matched:checked) article:not(.matched),main:has(#review:checked) article:not(.review),
main:has(#missing:checked) article:not(.missing),main:has(#input:checked) article:not(.input){display:none}
}
@media(max-width:660px){article{grid-template-columns:70px 1fr}article div{grid-column:1/-1}}
@media print{body,header{background:white;color:black}header{padding:0}.brand,.profile{color:black}
input{display:none}label:has(:checked){background:white;color:black;border-color:#aaa}main{width:100%;margin:0}}
aside{padding:18px 22px;background:#fff;border-left:5px solid #176391;margin:18px 0}
aside h2{margin:0}aside li{margin-bottom:5px}label:has(:disabled){cursor:default;border-style:dashed}
article,code{overflow-wrap:anywhere}
</style><main><header><div class="brand">SKYTECH &nbsp; / &nbsp; AI RELIABILITY</div>
<h1>@TITLE@</h1>
<p>@NOTICE@</p>
"""


class Report:
    def __init__(self, args):
        self.target = args.html_report
        if self.target.suffix.lower() != ".html" or os.path.lexists(self.target):
            raise ValueError("new HTML path required")
        self.pl = args.report_language == "pl"
        names = PL_FLAGS if self.pl else {key: key.replace("_", " ").title() for key in FLAGS}
        self.profile = " · ".join(names[k] for k in FLAGS if getattr(args, k))
        self.profile = self.profile or ("podstawowa" if self.pl else "Default")
        self.counts = Counter()

    def __enter__(self):
        self.rows = TemporaryFile(mode="w+", encoding="utf-8")
        return self

    def __exit__(self, *exc):
        self.rows.close()

    def add(self, line, status, reason, explanation):
        group, label = GROUPS[status]
        if self.pl:
            label, explanation = PL_STATUS[status], PL_ACTIONS[reason]
        self.counts[group] += 1
        self.counts["all"] += 1
        self.rows.write(f'<article class="{group}"><strong>#{line:d}</strong>'
                        f'<span>{label}</span><div>{escape(explanation)}<br>'
                        f'<code>{escape(reason)}</code></div></article>\n')

    def save(self):
        # Link only a closed, complete file. Never replace an existing destination.
        out = NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.target.parent,
                                 delete=False, suffix=".tmp")
        try:
            with out:
                title = "Kontrola cytatów" if self.pl else "Quote audit"
                notice = ("Dopasowanie tekstu nie potwierdza prawdziwości odpowiedzi." if self.pl else
                          "Check the original claim before using a citation. A literal match alone cannot establish meaning.")
                out.write(HEAD.replace("@LANG@", "pl" if self.pl else "en")
                          .replace("@TITLE@", title).replace("@NOTICE@", notice))
                checks = "Kontrola" if self.pl else "Checks"
                out.write(f'<div class="profile">{checks} · {self.profile}</div></header>')
                if self.pl:
                    out.write(pl_summary(self.counts))
                nav = "Filtruj wyniki" if self.pl else "Filter by outcome"
                out.write(f'<nav aria-label="{nav}">')
                filters = PL_FILTERS if self.pl else FILTERS
                for group, label in filters.items():
                    state = "checked" if group == "all" else ("disabled" if not self.counts[group] else "")
                    out.write(f'<label><input type="radio" name="filter" id="{group}" {state}>'
                              f'<b>{self.counts[group]}</b>{label}</label>')
                title = "Wyniki według wiersza" if self.pl else "Results by input line"
                out.write(f'</nav><section aria-label="{title}">')
                self.rows.seek(0)
                copyfileobj(self.rows, out)
                footer = ("Numery odnoszą się do wierszy pliku cytatów. Wydruk obejmuje wszystkie wyniki. "
                          "Raport pomija teksty i identyfikatory źródeł." if self.pl else
                          "Numbers refer to physical lines in the quotes file. "
                          "Print includes all results. Source text and IDs are omitted.")
                out.write(f'</section><footer>{footer}</footer></main></html>')
            os.link(out.name, self.target)
        finally:
            os.unlink(out.name)
