import unittest
from skytech_rag import audit_answer


class RagTests(unittest.TestCase):
    def setUp(self):
        self.docs = [{"id": name, "text": "Draft fee 33 EUR. Code “FN”."}
                     for name in ("old", "new")]
        self.plan = [{"id": "fee", "allowed": ["new"]}]
        self.row = dict(source="new", claim="fee", quote="33 EUR")

    def check_rows(self, rows, **opts):
        return audit_answer(self.docs, self.plan, rows, **opts)

    def test_literal_is_only_manual_review(self):
        result = self.check_rows([self.row])
        self.assertEqual(result["decision"], "manual_review")
        for value in ("33 EUR", "fee", "new", "FN"):
            self.assertNotIn(value, str(result))
        self.assertEqual(self.check_rows([self.row], profile="context")["decision"], "hold")

    def test_exact_scope_despite_identical_text(self):
        for changes, status in [({"source": "old"}, "out_of_scope"),
                                ({"source": "NEW"}, "unknown_source"),
                                ({"claim": "other"}, "unknown_claim"),
                                ({"text": "forged"}, "invalid_row"),
                                ({"quote": "33"}, "missing_quote")]:
            result = self.check_rows([self.row, self.row | changes])
            self.assertEqual(result["decision"], "hold")
            self.assertEqual(result["findings"][1]["status"], status)

    def test_duplicate_citations_cannot_fill_missing_slot(self):
        self.plan.append({"id": "tax", "allowed": ["new"]})
        self.assertEqual(self.check_rows([])["uncovered_positions"], [1, 2])
        result = self.check_rows([self.row, self.row])
        self.assertEqual(result["uncovered_positions"], [2])
        self.assertEqual(result["decision"], "hold")

    def test_configuration(self):
        for docs, plan in [(self.docs * 2, self.plan), (self.docs, self.plan * 2),
                           (self.docs, []), (self.docs, [{"id": "fee", "allowed": ["x"]}])]:
            with self.assertRaises(ValueError):
                audit_answer(docs, plan, [])
        with self.assertRaises(ValueError):
            self.check_rows([], profile="invalid")

    def test_punctuation_never_promotes_a_quote(self):
        rows = [self.row | dict(quote='"FN"')]
        self.assertEqual(self.check_rows(rows)["findings"][0]["reason"], "text_absent")
        result = self.check_rows(rows, typography=True)
        self.assertEqual(result["findings"][0]["reason"], "check_punctuation")
        self.assertEqual(result["decision"], "hold")
        for q in ["fn", "3", "FN!"]:
            self.assertNotEqual(self.check_rows([self.row | dict(quote=q)], typography=True)
                                ["findings"][0]["reason"], "check_punctuation")
