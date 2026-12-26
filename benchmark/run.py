"""Reproduce the synthetic quote triage benchmark with Python 3.10+."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from skytech_quote_check import clean, diagnose

DOCUMENT = dict(document_guard=True, strict_units=True, accounting=True)
PROFILES = {"literal": {}, "document": DOCUMENT, "context": dict(DOCUMENT, review_context=True)}
LABELS = ("accept", "reject", "review")
OUTCOMES = ("match", "blocked", "review")


def evaluate(path, options):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter="|"))
    results = {}
    counts = Counter()
    for row in rows:
        key, label = clean(row["id"]), row["label"]
        if key in results or label not in LABELS or not clean(row["rationale"]):
            raise ValueError("Invalid benchmark record")
        status, reason = diagnose(clean(row["source"]), clean(row["quote"]), **options)
        outcome = {"match": "match", "missing_quote": "blocked",
                   "review_context": "review", "review_negation": "review"}[status]
        counts[label, outcome] += 1
        results[key] = [status, reason]
    matrix = {label: {out: counts[label, out] for out in OUTCOMES} for label in LABELS}
    return {"matrix": matrix, "rows": results}


def measure(options):
    body = ("Entry 12 kg. " * 500) + " Confirmed separately."
    times = []
    for _ in range(5):
        start = perf_counter()
        for _ in range(20):
            if diagnose(body, "Confirmed separately", **options)[0] != "match":
                raise ValueError("Timing workload changed verdict")
        times.append(round((perf_counter() - start) * 1000, 3))
    return {"milliseconds": times, "median": median(times)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--timing", action="store_true")
    args = parser.parse_args()
    output = {}
    for name in ("cases.psv", "control.psv"):
        path = HERE / name
        output[name] = {"sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "profiles": {key: evaluate(path, opts) for key, opts in PROFILES.items()}}
    if args.timing:
        output["timing"] = {"python": platform.python_version(), "system": platform.system(),
                            "profiles": {key: measure(opts) for key, opts in PROFILES.items()}}
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
