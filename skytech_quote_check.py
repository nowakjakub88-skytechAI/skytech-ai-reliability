"""Verify RAG quotes against a separate, trusted source snapshot."""
import argparse
from bisect import bisect_right
from itertools import islice
import json
import re
import sys
import unicodedata
from pathlib import Path


def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def clean(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("expected nonempty text")
    return " ".join(unicodedata.normalize("NFC", value).split())


CURRENCY = r"(?:PLN|EUR|USD|GBP|zł|[$€£])"
UNIT = rf"(?:{CURRENCY}|[%‰])"
SUFFIX = rf"(?:[%‰]|{CURRENCY}(?![a-zA-Z]))"
SIGN = r"[+−-] ?"
NUMBER = re.compile(
    rf"(?:{SIGN})?(?:{UNIT} ?)?(?:{SIGN})?"
    r"\d+(?:(?:[.,:/−–-]\d+)|(?: \d{3}(?!\d))|(?:[eE][+−-]?\d+))*"
    rf"(?: ?{SUFFIX})?",
    re.IGNORECASE,
)


NEGATION = re.compile(r"(?:\b(?:nie|not|never)|\wn['’]t) $", re.I)


CONTEXT = re.compile(
    r"\b(?:brak|bez|zakaz|zakazuje się|zabrania się|nigdy|no|without|cannot|"
    r"wyklucza(?:ją|my)?|(?:forbidden|prohibited) to|not (?:a|an|the)|"
    r"no (?:[^\W\d_]+ ){1,3}(?:has|have|had)|"
    r"nie (?:ma|jest|są|było|można|wolno|będzie|został[ao]?|obecnie)|"
    r"(?:not|never|\w+n['’]t) (?:currently|yet|be|been|being|always|allowed to)) $",
    re.I,
)

# Match complete adjacent cues only. Inspect original positions so a window
# boundary cannot manufacture a word boundary inside a longer token.
_BEFORE = re.compile(
    r"\b(?:ruled out|rules out|only for|subject to|except for|excluding|"
    r"wyłącznie dla|tylko dla|z wyjątkiem|wykluczono|z wyłączeniem) $", re.I)
_LIMIT = re.compile(
    r"\b(?:up to|at least|at most|no more than|starting at|from|more than|less than|under|over|"
    r"do|od|co najmniej|co najwyżej|najwyżej|nie mniej niż|maksymalnie|minimalnie|nie więcej niż|powyżej|poniżej|więcej niż|mniej niż) $", re.I)
_AMOUNT = re.compile(r"(?:[$£€¥] ?|(?:USD|EUR|GBP|PLN) )?\d")
_AFTER = re.compile(
    r"(?:[,;] ?| [–—-] | )"
    r"(?:unless|if|except(?: for)?|excluding|provided(?: that| you| the| a| an| it| they)|"
    r"subject to|valid until|conditional on|on condition that|"
    r"(?:only|exclusively) (?:if|when|for|to|on|in|after|before|until|with|above|below)|"
    r"z wyjątkiem|z wyłączeniem|jeżeli|jeśli|pod warunkiem|chyba że|"
    r"(?:wyłącznie|tylko|jedynie) (?:dla|do|od|po|na|przy|w|z|gdy|jeśli|jeżeli|powyżej|poniżej)|"
    r"w razie|w przypadku|po spełnieniu|po okazaniu|"
    r"po przedstawieniu|po uzyskaniu|po zatwierdzeniu|po uprzednim|"
    r"przy zamówieniu|ważn[aye] do|o ile|z zastrzeżeniem)\b", re.I)
# Across a sentence boundary require a direct scope cue, not just "If ...".
_SCOPE = re.compile(
    r" (?:this (?:offer |rule |benefit )?(?:applies only|does not apply|excludes)|"
    r"exceptions?:|dotyczy (?:to )?(?:tylko|wyłącznie|jedynie)|"
    r"(?:ta )?(?:zasada|oferta|promocja|ulga) (?:ta )?"
    r"(?:nie dotyczy|(?:dotyczy|obowiązuje) (?:tylko|wyłącznie|jedynie))|"
    r"wyjątek (?:stanowi|stanowią|dotyczy)|wyjątkiem (?:jest|są)|"
    r"warunkiem (?:jest|uzyskania|skorzystania)|wymagane jest (?:też|również)|"
    r"nie dotyczy|obowiązuje (?:to )?(?:tylko|wyłącznie)|wyjąt(?:ek|ki):)"
    r"(?= |$)", re.I)


def omitted_condition(body, start, end):
    left = max(0, start - 48)
    if _BEFORE.search(body, left, start):
        return "restriction_before"
    if _AMOUNT.match(body, start, end) and _LIMIT.search(body, left, start):
        return "limit_before"
    if body[end - 1] not in ".!?…" and _AFTER.match(body, end):
        return "condition_after"
    # The citation may include the full stop or end just before it.
    if body[end - 1] in ".!?…":
        boundary = end
    elif end < len(body) and body[end] in ".!?…":
        boundary = end + 1
    else:
        return None
    if _SCOPE.match(body, boundary):
        return "condition_after"
    return None


DRAFT = re.compile(
    r"\b(?:draft|provisional|preliminary|tentative|szkic(?:u|em)?|robocz[ayej]|"
    r"wstępn[ayie])\b[^.!?;:]{0,64}$", re.I)
COUNT = re.compile(r"\b(\d+(?:[.,]\d+)?) ([^\W\d_]+)")
PIECES = {"sztuka", "sztuki", "sztuk"}
EXCLUDED = re.compile(r"\b(?:nie|not) $", re.I)


def competing_value(body, quote):
    """Compare bare value/label pairs once per row, not once per occurrence."""
    pair = COUNT.fullmatch(quote)
    if not pair:
        return False
    value, label = pair.groups()
    labels = PIECES if label in PIECES else {label}
    return any(m[2] in labels and m[1] != value
               and not EXCLUDED.search(body, max(0, m.start() - 8), m.start())
               for m in COUNT.finditer(body))


def splits_word(text, index):
    if not 0 < index < len(text):
        return False
    return all(c.isalnum() or c == "_" or unicodedata.category(c).startswith("M")
               for c in text[index-1:index+1])


UNITS = ("m³/day", "m³/h", "m/s²", "mg/L", "L/min", "N·m", "kWh", "kW",
         "mm", "m²", "m³", "m^3", "kg", "mg", "µg", "μm", "°C", "m", "V", "N", "L")
UNIT_END = re.compile(" ?(?:" + "|".join(map(re.escape, UNITS)) + ")")
MONEY = re.compile(r"(?:CA|US|AU|NZ|HK|SG)\$|\b(?:CAD|AUD|NZD|CHF|JPY)\b")
MONEY_MARK = re.compile(CURRENCY + "|" + MONEY.pattern, re.I)


def protected(text, numbers, units, accounting):
    previous = None
    for token in NUMBER.finditer(text):
        begin, end = token.span()
        reason = "numeric_boundary"
        if units:
            suffix = UNIT_END.match(text, end)
            if suffix:
                stop = suffix.end()
                tail = text[stop:stop+1]
                if not tail or not (tail.isalnum() or tail in "_^/·*⁻⁺" or
                                    unicodedata.category(tail).startswith("M")):
                    sign = begin - (2 if text.endswith("± ", 0, begin) else 1)
                    if sign >= 0 and text[sign] == "±":
                        begin = sign
                        if previous and sign - previous.end() in (0, 1) and not text[previous.end():sign].strip():
                            begin = previous.start()
                    end = stop
                    reason = "quantity_boundary"
        if accounting:
            original = begin, end
            if text[begin] == "$" and begin >= 2 and MONEY.fullmatch(text[begin-2:begin+1]):
                if begin == 2 or not splits_word(text, begin-2):
                    begin -= 2
            prefix = MONEY.search(text, max(0, begin-4), begin)
            if prefix and text[prefix.end():begin] in ("", " ") and not splits_word(text, prefix.start()):
                begin = prefix.start()
            if begin < original[0]:
                sign = begin - (2 if text[begin-1:begin] == " " else 1)
                if sign >= 0 and text[sign] in "+−-":
                    begin = sign
            suffix = MONEY.match(text, end + int(text[end:end+1] == " "))
            if suffix:
                end = suffix.end()
            if (begin and text[begin-1] == "(" and text[end:end+1] == ")"
                    and MONEY_MARK.search(text, begin, end)):
                begin -= 1
                end += 1
            if original != (begin, end):
                reason = "monetary_boundary"
        previous = token
        if numbers or (begin, end) != token.span():
            yield begin, end, reason


class _SpanIndex:
    """Lazy prefix shared by both cursors and consecutive rows for one source."""
    LIMIT = 32768

    def __init__(self, *args):
        self.args = args
        self.stream = protected(*args)
        self.spans = []
        self.ends = []

    def after(self, position):
        # Prefix maxima retain the first eligible span in scan order even
        # for nested or overlapping ranges with non-monotone end positions.
        index = bisect_right(self.ends, position)
        while True:
            if index == len(self.spans):
                if self.stream is None:
                    return
                if index == self.LIMIT:
                    # Stream overflow independently without growing the cache.
                    yield from islice(protected(*self.args), index, None)
                    return
                span = next(self.stream, None)
                if span is None:
                    self.stream = None
                    return
                self.spans.append(span)
                self.ends.append(max(self.ends[-1], span[1]) if index else span[1])
            yield self.spans[index]
            index += 1


def diagnose(body, quote, strict_numbers=False, check_negation=False, *, whole_words=False,
             document_guard=False, strict_units=False, accounting=False, review_context=False,
             review_conditions=False, _index=None):
    if document_guard:
        strict_numbers = check_negation = whole_words = True
    if not quote:
        return "missing_quote", "empty_quote"
    start = body.find(quote)
    if start < 0:
        return "missing_quote", "text_absent"
    first = last = None
    if strict_numbers or strict_units or accounting:
        index = _index or _SpanIndex(body, strict_numbers, strict_units, accounting)
        starts, ends = index.after(start), index.after(start + len(quote))
        first, last = next(starts, None), next(ends, None)
    reason = "text_absent"
    found = False
    condition = None
    draft = False
    while start >= 0:
        end = start + len(quote)
        left = start > 0 and quote[0].isdigit() and body[start-1].isdigit()
        right = end < len(body) and quote[-1].isdigit() and body[end].isdigit()
        while first and first[1] <= start:
            first = next(starts, None)
        while last and last[1] <= end:
            last = next(ends, None)
        if first and first[0] < start:
            blocked = first[2]
        elif last and last[0] < end:
            blocked = last[2]
        elif left or right:
            blocked = "numeric_boundary"
        elif whole_words and (splits_word(body, start) or splits_word(body, end)):
            blocked = "word_boundary"
        else:
            blocked = None
        if blocked:
            if reason == "text_absent":
                reason = blocked
        else:
            if not (check_negation or review_context or review_conditions):
                return "match", "literal_match"
            if check_negation and NEGATION.search(body, max(0, start - 8), start):
                return "review_negation", "adjacent_negation"
            if document_guard and CONTEXT.search(body, max(0, start - 64), start):
                return "review_negation", "context_marker"
            if review_context and DRAFT.search(body, max(0, start - 80), start):
                draft = True
            if review_conditions and not condition:
                condition = omitted_condition(body, start, end)
            found = True
        start = body.find(quote, start + 1)
    if draft:
        return "review_context", "draft_marker"
    if found and review_context and competing_value(body, quote):
        return "review_context", "competing_value"
    if condition:
        return "review_context", condition
    return ("match", "literal_match") if found else ("missing_quote", reason)


def classify(body, quote, strict_numbers=False, check_negation=False, *, whole_words=False,
             document_guard=False, strict_units=False, accounting=False, review_context=False,
             review_conditions=False):
    return diagnose(body, quote, strict_numbers, check_negation, whole_words=whole_words,
                    document_guard=document_guard, strict_units=strict_units, accounting=accounting,
                    review_context=review_context, review_conditions=review_conditions)[0]


def matches(body, quote, strict_numbers=False, *, whole_words=False, strict_units=False, accounting=False):
    return classify(body, quote, strict_numbers, whole_words=whole_words,
                    strict_units=strict_units, accounting=accounting) == "match"


_PUNCTUATION = str.maketrans({"“": '"', "”": '"', "„": '"', "’": "'", "‘": "'",
                              "…": "...", "‑": "-", "‐": "-"})


_DASHES = {**_PUNCTUATION, ord("—"): "-", ord("–"): "-"}
_HIDDEN = dict.fromkeys((0x200B, 0x2060, 0x00AD, 0xFEFF))
_WIDTH = {i: i - 0xFEE0 for i in range(0xFF01, 0xFF5F)}
_FORMS = {i: unicodedata.normalize("NFKC", chr(i))
          for i in (*range(0xFB00, 0xFB07), *range(0x2160, 0x2180), 0x2116)}


def _decimal(text):
    return "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)


def _contains_form(body, quote, transform):
    # A partial expansion (e.g. just V from Ⅳ) is not a useful suggestion.
    needle = transform(quote)
    if not needle.strip():
        return False
    folded = transform(body)
    start = folded.find(needle)
    if start < 0:
        return False
    if len(folded) <= len(body):
        return True
    boundaries = bytearray(len(folded) + 1)
    offset = 0
    boundaries[0] = 1
    for char in body:
        offset += len(transform(char))
        boundaries[offset] = 1
    while start >= 0:
        if boundaries[start] and boundaries[start + len(needle)]:
            return True
        start = folded.find(needle, start + 1)
    return False


def typography_hint(body, quote, *, legacy=False):
    """Suggest one possible transcription difference for an absent literal."""
    if legacy:
        return ("check_punctuation" if quote.translate(_PUNCTUATION) in body.translate(_PUNCTUATION)
                else "text_absent")
    for reason, transform in (
        ("check_punctuation", lambda t: t.translate(_DASHES)),
        ("check_invisible", lambda t: t.translate(_HIDDEN)),
        ("check_width", lambda t: t.translate(_WIDTH)),
        ("check_digits", _decimal),
        ("check_forms", lambda t: t.translate(_FORMS)),
        ("check_case", str.casefold),
    ):
        if _contains_form(body, quote, transform):
            return reason
    return "text_absent"


REASONS = {
    "restriction_before": "Check the restriction or exclusion immediately before this excerpt.",
    "limit_before": "Check whether the figure is a minimum, maximum or starting price.",
    "condition_after": "Read the condition or exception immediately after this excerpt.",
    "check_punctuation": "Compare quotation marks, dashes and ellipses with the original.",
    "check_invisible": "Inspect invisible separators and soft hyphens before retyping.",
    "check_width": "Check for fullwidth letters, digits or symbols.",
    "check_case": "Check letter case. Identifiers may be case sensitive.",
    "check_digits": "Compare decimal digit scripts. Verify the complete value.",
    "check_forms": "Compare ligatures, Roman numerals and the numero sign.",
    "draft_marker": "A draft or provisional marker precedes the quote. Check the approved version.",
    "competing_value": "Another value shares this label. Check which scope applies.",
    "literal_match": "The normalized quote occurs at eligible boundaries. Check the surrounding claim.",
    "text_absent": "No literal occurrence. Check the wording and document version.",
    "numeric_boundary": "The quote cuts through a number or its marker. Include the full value.",
    "quantity_boundary": "The quote splits a measurement. Include the unit and tolerance.",
    "monetary_boundary": "The quote splits a monetary amount. Check currency and parentheses.",
    "word_boundary": "The quote splits a word or identifier. Include the complete term.",
    "adjacent_negation": "A negation precedes the quote. Review the full sentence.",
    "context_marker": "A possible restriction precedes the quote. Review its scope.",
    "unknown_source": "Source ID absent from the snapshot. Check the exact ID.",
    "invalid_row": "Check JSON syntax, unique keys and nonempty source and quote strings.",
}


def verify(sources, rows, strict_numbers=False, check_negation=False, *, whole_words=False,
           document_guard=False, strict_units=False, accounting=False, explain=False, review_context=False,
           report=None, typography=False, review_conditions=False):
    if not isinstance(sources, dict) or not sources:
        raise ValueError("missing sources")
    docs = {}
    for key, body in sources.items():
        clean(key)
        docs[key] = clean(body)
    count = errors = 0
    cached_source = index = None
    for row_number, line in enumerate(rows, 1):
        if not line.strip():
            continue
        count += 1
        try:
            row = json.loads(line, object_pairs_hook=unique)
            if not isinstance(row, dict):
                raise ValueError()
            source = row["source"]
            clean(source)
            quote = clean(row["quote"])
            if source not in docs:
                status = reason = "unknown_source"
            else:
                if source != cached_source and (strict_numbers or document_guard or strict_units or accounting):
                    index = _SpanIndex(docs[source], strict_numbers or document_guard, strict_units, accounting)
                    cached_source = source
                status, reason = diagnose(docs[source], quote, strict_numbers, check_negation,
                                  whole_words=whole_words, document_guard=document_guard,
                                  strict_units=strict_units, accounting=accounting, review_context=review_context,
                                  review_conditions=review_conditions, _index=index)
                if typography and reason == 'text_absent':
                    reason = typography_hint(docs[source], quote)
        except (ValueError, KeyError, RecursionError):
            status = reason = "invalid_row"
        errors += status != "match"
        if report is not None:
            report.add(row_number, status, reason, REASONS[reason])
        result = {"line": row_number, "status": status}
        if explain or typography:
            result.update(reason=reason, explanation=REASONS[reason])
        print(json.dumps(result))
    if not count:
        raise ValueError("empty input")
    print(f"checked={count} failures={errors}", file=sys.stderr)
    return int(errors > 0)


def _demo(target):
    """Run a known four-row audit in a new directory without user input."""
    from contextlib import redirect_stdout
    from skytech_report import Report

    docs = {"oferta-v2": "Dostawa gratis tylko dla firm. Odbiór osobisty jest bezpłatny."}
    items = [
        ("oferta-v2", "Odbiór osobisty jest bezpłatny."),
        ("oferta-v2", "Dostawa gratis"),
        ("oferta-v2", "Dostawa trwa 24 godziny."),
        ("oferta-v1", "Dostawa gratis"),
    ]
    expected = ["match", "review_context", "missing_quote", "unknown_source"]
    args = argparse.Namespace(html_report=target / "raport.html", report_language="pl",
                              document_guard=True, review_conditions=True, strict_units=False,
                              accounting=False, review_context=False, strict_numbers=False,
                              whole_words=False, check_negation=False, typography=False)
    try:
        target.mkdir(mode=0o700)
    except FileExistsError:
        print("Demo needs a new directory. Choose another name.", file=sys.stderr)
        return 2
    except OSError:
        print("Cannot create demo directory. Check parent and permissions.", file=sys.stderr)
        return 2
    try:
        with (target / "sources.json").open("x", encoding="utf-8") as out:
            json.dump(docs, out, ensure_ascii=False, indent=2)
        with (target / "quotes.jsonl").open("x", encoding="utf-8") as out:
            for source, quote in items:
                print(json.dumps(dict(source=source, quote=quote), ensure_ascii=False), file=out)
        with (target / "quotes.jsonl").open(encoding="utf-8") as rows, \
                (target / "results.jsonl").open("x+", encoding="utf-8") as results, Report(args) as report:
            with redirect_stdout(results):
                code = verify(docs, rows, document_guard=True, review_conditions=True,
                              explain=True, report=report)
            results.seek(0)
            if code != 1 or [json.loads(row)["status"] for row in results] != expected:
                raise ValueError("unexpected demo result")
            report.save()
    except (ValueError, OSError):
        print("Incomplete demo. Check file permissions and hard-link support. Retry in a new directory.",
              file=sys.stderr)
        return 2
    print("Demo OK. Three flags are intentional. Open raport.html in the new directory.", file=sys.stderr)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     epilog="First run: skytech-quote-check --demo NEW_DIRECTORY")
    parser.add_argument("--version", action="version", version="%(prog)s 0.21.0")
    if sys.argv[1:2] == ["--demo"]:
        parser.add_argument("--demo", type=Path, required=True, metavar="NEW_DIRECTORY",
                            help="Create synthetic inputs, results and a Polish HTML report")
        return _demo(parser.parse_args().demo)
    parser.add_argument("--report-language", choices=("en", "pl"),
                        help="HTML report language (default en). Polish includes a review plan")
    parser.add_argument("--html-report", type=Path, metavar="NEW.html",
                        help="Save a standalone offline report to a new HTML file")
    parser.add_argument("--review-conditions", action="store_true",
                        help="Flag selected adjacent restrictions, limits and conditions")
    parser.add_argument("--review-context", action="store_true",
                        help="Flag draft markers and competing values for human review")
    parser.add_argument("--typography", action="store_true", help="Explain results and suggest possible transcription differences")
    parser.add_argument("--explain", action="store_true", help="Add reason codes and fixed guidance to JSON output")
    parser.add_argument("--strict-units", action="store_true", help="Protect selected quantities and tolerances")
    parser.add_argument("--accounting", action="store_true", help="Protect currency qualifiers and accounting parentheses")
    parser.add_argument("--document-guard", action="store_true",
                        help="Enable numeric, whole-word and extended PL/EN negation checks")
    parser.add_argument("--whole-words", action="store_true",
                        help="Reject matches that split a word or identifier")
    parser.add_argument("--check-negation", action="store_true",
                        help="Flag quotes immediately following selected negations")
    parser.add_argument("--strict-numbers", action="store_true",
                        help="Reject quotes cutting through common numeric expressions")
    parser.add_argument("sources", type=Path)
    parser.add_argument("quotes", type=Path)
    args = parser.parse_args()
    if args.report_language and not args.html_report:
        parser.error("--report-language requires --html-report")
    from contextlib import ExitStack
    with ExitStack() as stack:
        report = None
        if args.html_report is not None:
            from skytech_report import Report
            try:
                report = stack.enter_context(Report(args))
            except (ValueError, OSError):
                print("Choose a new .html file in a writable directory.", file=sys.stderr)
                return 2
        return run_check(args, report)


def run_check(args, report):
    try:
        sources = json.loads(args.sources.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        with args.quotes.open(encoding="utf-8-sig") as rows:
            code = verify(sources, rows, args.strict_numbers, args.check_negation,
                          whole_words=args.whole_words, document_guard=args.document_guard,
                          strict_units=args.strict_units, accounting=args.accounting, explain=args.explain,
                          review_conditions=args.review_conditions,
                          review_context=args.review_context, report=report, typography=args.typography)
        if report is not None:
            sys.stdout.flush()
            report.save()
        return code
    except (ValueError, OSError, RecursionError):
        print("Check UTF-8 files, nonempty inputs and unique source IDs.", file=sys.stderr)
        if report is not None:
            print("No new report saved. Check output location and hard-link support.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
