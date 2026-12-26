import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "benchmark"
RUN = [sys.executable, DATA / "scope.py", "--compare"]


class ScopeTests(unittest.TestCase):
    def test_comparison_and_cli(self):
        old = DATA / "scope_0181.json"
        report = json.loads(subprocess.check_output([*RUN, old, "--resources"]))
        self.assertEqual(len(report["changes"]), 11)
        self.assertEqual(len(report["resources"]["milliseconds"]), 7)
        with (DATA / "scope.psv").open(encoding="utf-8") as f:
            pairs = list(csv.DictReader(f, delimiter="|"))
        with tempfile.TemporaryDirectory() as work:
            for lang, hits in [("PL", 8), ("EN", 9)]:
                cases = [(p["id"] + "/" + s, p[s], p["quote"]) for p in pairs
                         if p["language"] == lang for s in ("supported", "contradicted")]
                self.assertEqual(len(cases), 24)
                docs = {k: body for k, body, _ in cases}
                rows = [json.dumps({"source": k, "quote": q}) for k, _, q in cases]
                (Path(work) / "docs").write_text(json.dumps(docs), encoding="utf-8")
                (Path(work) / "rows").write_text("\n".join(rows), encoding="utf-8")
                for mode in ("document", "conditions"):
                    flags = ["--review-conditions"] if mode == "conditions" else []
                    result = subprocess.run([sys.executable, ROOT / "check.py", "--document-guard",
                                             "--explain", *flags, "docs", "rows"],
                                            cwd=work, capture_output=True, timeout=15)
                    self.assertEqual(result.returncode, int(bool(flags)))
                    actual = [json.loads(r) for r in result.stdout.splitlines()]
                    group = report["profiles"][mode][lang]
                    self.assertEqual([group["rows"][k] for k, _, _ in cases],
                                     [[r["status"], r["reason"]] for r in actual])
                    for side, expected in (("contradicted", hits), ("supported", 1)):
                        counts = group["totals"][side]
                        self.assertEqual(counts["review"], expected if flags else 0)
                        self.assertEqual(sum(counts.values()), 12)

    def test_unrelated_baseline_refused(self):
        with tempfile.TemporaryDirectory() as work:
            baseline = Path(work) / "old.json"
            original = json.loads((DATA / "scope_0181.json").read_bytes())
            for key in ("data_sha256", "runner_sha256"):
                baseline.write_text(json.dumps({**original, key: "different"}))
                result = subprocess.run([*RUN, baseline], capture_output=True, timeout=15)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, b"")
