"""Verify RAG quotes against a separate, trusted source snapshot."""
import argparse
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
    r"nie (?:ma|jest|są|było|można|wolno|będzie|został[ao]?|obecnie)|"
    r"(?:not|never|\w+n['’]t) (?:currently|yet|be|been|being|always|allowed to)) $",
    re.I,
)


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
        if accounting:
            if text[begin] == "$" and begin >= 2 and MONEY.fullmatch(text[begin-2:begin+1]):
                if begin == 2 or not splits_word(text, begin-2):
                    begin -= 2
            prefix = MONEY.search(text, max(0, begin-4), begin)
            if prefix and text[prefix.end():begin] in ("", " ") and not splits_word(text, prefix.start()):
                begin = prefix.start()
            suffix = MONEY.match(text, end + int(text[end:end+1] == " "))
            if suffix:
                end = suffix.end()
            if (begin and text[begin-1] == "(" and text[end:end+1] == ")"
                    and MONEY_MARK.search(text, begin, end)):
                begin -= 1
                end += 1
        previous = token
        if numbers or (begin, end) != token.span():
            yield begin, end


def classify(body, quote, strict_numbers=False, check_negation=False, *, whole_words=False,
             document_guard=False, strict_units=False, accounting=False):
    if document_guard:
        strict_numbers = check_negation = whole_words = True
    # Both candidate boundaries move forward, even for overlapping matches.
    active = strict_numbers or strict_units or accounting
    starts = protected(body, strict_numbers, strict_units, accounting) if active else iter(())
    ends = protected(body, strict_numbers, strict_units, accounting) if active else iter(())
    first, last = next(starts, None), next(ends, None)
    if not quote:
        return "missing_quote"
    found = False
    start = body.find(quote)
    while start >= 0:
        end = start + len(quote)
        left = start > 0 and quote[0].isdigit() and body[start-1].isdigit()
        right = end < len(body) and quote[-1].isdigit() and body[end].isdigit()
        while first and first[1] <= start:
            first = next(starts, None)
        while last and last[1] <= end:
            last = next(ends, None)
        left = left or (first and first[0] < start)
        right = right or (last and last[0] < end)
        if not left and not right and not (
            whole_words and (splits_word(body, start) or splits_word(body, end))
        ):
            if not check_negation:
                return "match"
            if NEGATION.search(body, max(0, start - 8), start):
                return "review_negation"
            if document_guard and CONTEXT.search(body, max(0, start - 64), start):
                return "review_negation"
            found = True
        start = body.find(quote, start + 1)
    return "match" if found else "missing_quote"


def matches(body, quote, strict_numbers=False, *, whole_words=False, strict_units=False, accounting=False):
    return classify(body, quote, strict_numbers, whole_words=whole_words,
                    strict_units=strict_units, accounting=accounting) == "match"


def verify(sources, rows, strict_numbers=False, check_negation=False, *, whole_words=False,
           document_guard=False, strict_units=False, accounting=False):
    if not isinstance(sources, dict) or not sources:
        raise ValueError("missing sources")
    docs = {}
    for key, body in sources.items():
        clean(key)
        docs[key] = clean(body)
    count = errors = 0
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
                status = "unknown_source"
            else:
                status = classify(docs[source], quote, strict_numbers, check_negation,
                                  whole_words=whole_words, document_guard=document_guard,
                                  strict_units=strict_units, accounting=accounting)
        except (ValueError, KeyError, RecursionError):
            status = "invalid_row"
        errors += status != "match"
        print(json.dumps({"line": row_number, "status": status}))
    if not count:
        raise ValueError("empty input")
    print(f"checked={count} failures={errors}", file=sys.stderr)
    return int(errors > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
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
    try:
        sources = json.loads(args.sources.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        with args.quotes.open(encoding="utf-8-sig") as rows:
            return verify(sources, rows, args.strict_numbers, args.check_negation,
                          whole_words=args.whole_words, document_guard=args.document_guard,
                          strict_units=args.strict_units, accounting=args.accounting)
    except (ValueError, OSError, RecursionError):
        print("Check UTF-8 files, nonempty inputs and unique source IDs.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
