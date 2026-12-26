import csv
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "benchmark"


class BenchmarkTests(unittest.TestCase):
    def test_snapshot(self):
        raw = subprocess.check_output([sys.executable, DATA / "run.py"], cwd=DATA)
        self.assertEqual(json.loads(raw), json.loads((DATA / "results.json").read_bytes()))

    def test_cli_parity(self):
        import tempfile
        reference = json.loads((DATA / "results.json").read_bytes())
        guard = ["--document-guard", "--strict-units", "--accounting"]
        profiles = {"literal": [], "document": guard, "context": guard + ["--review-context"]}
        seen = set()
        for filename, size in [("cases.psv", 24), ("control.psv", 12)]:
            with (DATA / filename).open(encoding="utf-8", newline="") as stream:
                rows = list(csv.DictReader(stream, delimiter="|"))
            self.assertEqual(len(rows), size)
            for row in rows:
                pair = row["source"], row["quote"]
                self.assertNotIn(pair, seen)
                seen.add(pair)
            with tempfile.TemporaryDirectory() as tmp:
                docs, quotes = Path(tmp) / "docs", Path(tmp) / "quotes"
                docs.write_text(json.dumps({r["id"]: r["source"] for r in rows}), encoding="utf-8")
                quotes.write_text("\n".join(json.dumps(dict(source=r["id"], quote=r["quote"]))
                                             for r in rows), encoding="utf-8")
                for profile, flags in profiles.items():
                    result = subprocess.run([sys.executable, ROOT / "check.py", "--explain",
                                             *flags, docs, quotes], capture_output=True, timeout=15)
                    self.assertEqual(result.returncode, 1)
                    actual = [json.loads(line) for line in result.stdout.splitlines()]
                    expected = reference[filename]["profiles"][profile]["rows"]
                    self.assertEqual([[r["status"], r["reason"]] for r in actual],
                                     [expected[r["id"]] for r in rows])
