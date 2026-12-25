import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


class CliTests(unittest.TestCase):
    def invoke(self, quote):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs.json").write_text('{"a":"We do not sell data"}', encoding="utf-8")
            if quote is not None:
                row = json.dumps({"source": "a", "quote": quote})
                (root / "rows.jsonl").write_text(row, encoding="utf-8")
            return subprocess.run(
                [sys.executable, str(Path(__file__).resolve().with_name("check.py")),
                 "--strict-numbers", "--check-negation", "docs.json", "rows.jsonl"],
                cwd=tmp, capture_output=True, text=True, timeout=10)

    def test_match(self):
        result = self.invoke("not sell data")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {"line": 1, "status": "match"})

    def test_review(self):
        result = self.invoke("sell data")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["status"], "review_negation")
        self.assertNotIn("sell data", result.stdout + result.stderr)

    def test_missing_file(self):
        result = self.invoke(None)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
