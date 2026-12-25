import unittest

from skytech_quote_check import classify, diagnose


class ContextTests(unittest.TestCase):
    def test_signed_currency(self):
        for amount in ("-CA$15", "−CHF 45", "+AU$8", "- JPY 77", "− US$90"):
            body = "(" + amount + ")"
            for guard in (True, False):
                opts = dict(accounting=True, document_guard=guard)
                self.assertEqual(diagnose(body, amount, **opts),
                                 ("missing_quote", "monetary_boundary"))
                self.assertEqual(classify(body, body, **opts), "match")
                self.assertEqual(classify(amount, amount[1:].strip(), **opts), "missing_quote")
                self.assertEqual(classify(body + " or " + amount, amount, **opts), "match")
            self.assertEqual(classify(body, amount), "match")

    def test_document_guard(self):
        for prefix in ("Regulamin wyklucza ", "They are forbidden to ",
                       "No team member has ", "It is not a "):
            self.assertEqual(classify(prefix + "test", "test", document_guard=True),
                             "review_negation")
            self.assertEqual(classify(prefix + "test", "test"), "match")

    def test_competing_values(self):
        for text, quote in [("A 6 sztuk, B 2 sztuki", "2 sztuki"),
                            ("UK 3 GBP. US 5 GBP.", "3 GBP")]:
            self.assertEqual(diagnose(text, quote, review_context=True),
                             ("review_context", "competing_value"))
            self.assertEqual(classify(text, quote, document_guard=True), "match")
        for text in ("2 kg and 3 g", "2 kg or 2 kg", "2 kg, not 4 kg", "2 kg, nie 3 kg"):
            self.assertEqual(classify(text, "2 kg", review_context=True), "match")

    def test_draft_and_precedence(self):
        opts = dict(review_context=True, document_guard=True)
        self.assertEqual(diagnose("Draft allows access. Granted access.", "access", **opts),
                         ("review_context", "draft_marker"))
        self.assertEqual(classify("Draft. Granted access.", "access", **opts), "match")
        self.assertEqual(classify("Draft access. No access.", "access", **opts), "review_negation")
        self.assertEqual(classify("Draft 123 kg", "23 kg", **opts), "missing_quote")
        self.assertEqual(classify("Draft 123 kg", "45 kg", **opts), "missing_quote")
