import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout

from skytech_quote_check import verify


class ExplainTests(unittest.TestCase):
    def report(self, explain):
        body = "SECRET_DOC 25 kg, (40 USD), 123, abcdef, brak zgody, działa i nie działa."
        quotes = ["25", "40 USD", "12", "abc", "zgody", "działa", "SECRET_QUOTE", "kg,", "25 kg"]
        rows = [json.dumps(dict(source="SECRET_ID", quote=q)) for q in quotes]
        rows.extend(['{"source":"SECRET_OTHER","quote":"x"}', 'SECRET_BAD'])
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = verify({"SECRET_ID": body}, rows, document_guard=True,
                          strict_units=True, accounting=True, explain=explain)
        self.assertNotIn("SECRET", out.getvalue() + err.getvalue())
        return code, err.getvalue(), list(map(json.loads, out.getvalue().splitlines()))

    def test_reasons_and_compatibility(self):
        code, err, rows = self.report(True)
        self.assertEqual([r.pop("reason") for r in rows], [
            "quantity_boundary", "monetary_boundary", "numeric_boundary", "word_boundary",
            "context_marker", "adjacent_negation", "text_absent", "quantity_boundary",
            "literal_match", "unknown_source", "invalid_row"])
        for row in rows:
            self.assertTrue(row.pop("explanation"))
            self.assertEqual(set(row), {"line", "status"})
        self.assertEqual((code, err, rows), self.report(False))

    def test_later_occurrence(self):
        from skytech_quote_check import diagnose
        self.assertEqual(diagnose("123 then 12", "12"), ("match", "literal_match"))
        self.assertEqual(diagnose("123 then A12", "12", whole_words=True),
                         ("missing_quote", "numeric_boundary"))
