"""Verify RAG quotes against a separate, trusted source snapshot."""
import argparse
import json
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


def matches(body, quote):
    start = body.find(quote)
    while start >= 0:
        end = start + len(quote)
        left = start > 0 and quote[0].isdigit() and body[start-1].isdigit()
        right = end < len(body) and quote[-1].isdigit() and body[end].isdigit()
        if not left and not right:
            return True
        start = body.find(quote, start + 1)
    return False


def verify(sources, rows):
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
            elif matches(docs[source], quote):
                status = "match"
            else:
                status = "missing_quote"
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
    parser.add_argument("sources", type=Path)
    parser.add_argument("quotes", type=Path)
    args = parser.parse_args()
    try:
        sources = json.loads(args.sources.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        with args.quotes.open(encoding="utf-8-sig") as rows:
            return verify(sources, rows)
    except (ValueError, OSError, RecursionError):
        print("Check UTF-8 files, nonempty inputs and unique source IDs.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
