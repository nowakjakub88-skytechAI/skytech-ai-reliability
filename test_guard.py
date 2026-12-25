import unittest
from skytech_quote_check import classify


class DocumentGuardTests(unittest.TestCase):
    def test_extended_review_is_opt_in(self):
        for prefix in ("Brak", "Nie jest", "Nie ma", "Zakazuje się", "Without",
                       "No", "not currently", "can't be", "never been"):
            with self.subTest(prefix=prefix):
                body = prefix + " ABC"
                self.assertEqual(classify(body, "ABC", True, True, whole_words=True), "match")
                self.assertEqual(classify(body, "ABC", document_guard=True), "review_negation")
                self.assertEqual(classify(body, body, document_guard=True), "match")

    def test_existing_guards(self):
        for body, quote, status in [
                ("unpaid", "paid", "missing_quote"),
                ("1e3 zł", "3 zł", "missing_quote"),
                ("not certified", "certified", "review_negation"),
                ("available or not yet available", "available", "review_negation")]:
            self.assertEqual(classify(body, quote, document_guard=True), status)

    def test_scope(self):
        for body in ("No. Approved", "piano Approved", "not currently, Approved"):
            self.assertEqual(classify(body, "Approved", document_guard=True), "match")
