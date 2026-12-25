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


def classify(body, quote, strict_numbers=False, check_negation=False, *, whole_words=False,
             document_guard=False):
    if document_guard:
        strict_numbers = check_negation = whole_words = True
    # Both candidate boundaries move forward, even for overlapping matches.
    starts = NUMBER.finditer(body) if strict_numbers else iter(())
    ends = NUMBER.finditer(body) if strict_numbers else iter(())
    first, last = next(starts, None), next(ends, None)
    if not quote:
        return "missing_quote"
    found = False
    start = body.find(quote)
    while start >= 0:
        end = start + len(quote)
        left = start > 0 and quote[0].isdigit() and body[start-1].isdigit()
        right = end < len(body) and quote[-1].isdigit() and body[end].isdigit()
        while first and first.end() <= start:
            first = next(starts, None)
        while last and last.end() <= end:
            last = next(ends, None)
        left = left or (first and first.start() < start)
        right = right or (last and last.start() < end)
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


def matches(body, quote, strict_numbers=False, *, whole_words=False):
    return classify(body, quote, strict_numbers, whole_words=whole_words) == "match"


def verify(sources, rows, strict_numbers=False, check_negation=False, *, whole_words=False,
           document_guard=False):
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
                                  whole_words=whole_words, document_guard=document_guard)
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
                          whole_words=args.whole_words, document_guard=args.document_guard)
    except (ValueError, OSError, RecursionError):
        print("Check UTF-8 files, nonempty inputs and unique source IDs.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
