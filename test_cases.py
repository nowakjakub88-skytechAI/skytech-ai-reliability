import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from check import verify


class FixtureTests(unittest.TestCase):
    def test_public_cases(self):
        rows = Path(__file__).with_name("cases.jsonl").read_text(encoding="utf-8").splitlines()
        cases = [json.loads(row) for row in rows]
        self.assertTrue(cases)
        sources = {c["id"]: c["body"] for c in cases}
        self.assertEqual(len(sources), len(cases))
        quotes = [json.dumps(dict(source=c["id"], quote=c["quote"])) for c in cases]
        for i, flags in enumerate([(False, False), (True, False), (True, True)]):
            output = io.StringIO()
            with redirect_stdout(output), redirect_stderr(io.StringIO()):
                code = verify(sources, quotes, *flags)
            results = [json.loads(row) for row in output.getvalue().splitlines()]
            self.assertEqual(len(results), len(cases))
            for n, (case, result) in enumerate(zip(cases, results), 1):
                with self.subTest(case=case["id"], flags=flags):
                    self.assertEqual(result, dict(line=n, status=case["expected"][i]))
            self.assertEqual(code, int(any(c["expected"][i] != "match" for c in cases)))

    def test_negation_only(self):
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(verify({"a": "not open"}, ['{"source":"a","quote":"open"}'],
                                    check_negation=True), 1)
