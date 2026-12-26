"""Measure referrals on fixed synthetic claim pairs. Python 3.10+."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform
from statistics import median
import sys
from time import perf_counter
import tracemalloc

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import skytech_quote_check as engine

SIDES = ("supported", "contradicted")
MODES = ("document", "conditions")


def digest(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def load(path):
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, delimiter="|")
        if reader.fieldnames != ["id", "language", "topic", "quote", "claim", *SIDES]:
            raise ValueError("Unexpected columns")
        pairs = list(reader)
    ids = set()
    for row in pairs:
        if (None in row or not all(v and v.strip() for v in row.values())
                or row["id"] in ids or row["language"] not in ("PL", "EN")
                or row["supported"] == row["contradicted"]
                or any(row["quote"] not in row[k] for k in SIDES)):
            raise ValueError("Invalid pair")
        ids.add(row["id"])
    if not pairs or {r["language"] for r in pairs} != {"PL", "EN"}:
        raise ValueError("Both languages required")
    return pairs


def evaluate(pairs):
    results = {}
    for mode in MODES:
        groups = {}
        for lang in ("PL", "EN"):
            rows = {}
            totals = {k: {"match": 0, "review": 0, "blocked": 0} for k in SIDES}
            for row in pairs:
                if row["language"] != lang:
                    continue
                for side in SIDES:
                    status, reason = engine.diagnose(
                        engine.clean(row[side]), engine.clean(row["quote"]),
                        document_guard=True, review_conditions=(mode == "conditions"))
                    bucket = {"match": "match", "review_negation": "review",
                              "review_context": "review", "missing_quote": "blocked"}[status]
                    totals[side][bucket] += 1
                    rows[row["id"] + "/" + side] = [status, reason]
            groups[lang] = dict(totals=totals, rows=rows)
        results[mode] = groups
    return results


def measure(pairs):
    samples = []
    for _ in range(7):
        start = perf_counter()
        evaluate(pairs)
        samples.append(round((perf_counter() - start) * 1000, 4))
    tracemalloc.start()
    try:
        evaluate(pairs)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    return dict(python=platform.python_version(), system=platform.system(),
                milliseconds=samples, median_ms=median(samples), traced_peak_bytes=peak)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resources", action="store_true")
    parser.add_argument("--compare", type=Path, help="Previous JSON from this runner")
    args = parser.parse_args()
    path = HERE / "scope.psv"
    pairs = load(path)
    profiles = evaluate(pairs)
    report = dict(data_sha256=digest(path), runner_sha256=digest(Path(__file__)),
                  engine_sha256=digest(Path(engine.__file__)), profiles=profiles)
    if args.compare:
        baseline = json.loads(args.compare.read_bytes())
        if any(report[k] != baseline.get(k) for k in ("data_sha256", "runner_sha256")):
            parser.error("Dataset or runner differs")
        changes = []
        for mode in MODES:
            for lang in ("PL", "EN"):
                old = baseline["profiles"][mode][lang]["rows"]
                new = profiles[mode][lang]["rows"]
                if old.keys() != new.keys():
                    parser.error("Case IDs differ")
                for key in new:
                    if old[key] != new[key]:
                        changes.append(dict(mode=mode, language=lang, case=key,
                                            before=old[key], after=new[key]))
        report.update(previous_engine_sha256=baseline["engine_sha256"], changes=changes)
    if args.resources:
        report["resources"] = measure(pairs)
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
