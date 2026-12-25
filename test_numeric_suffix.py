import unittest

from skytech_quote_check import classify


class NumericSuffixTests(unittest.TestCase):
    def test_scale_before_letters(self):
        for body, number, full in [
            ("Tax 10%VAT.", "10", "10%"),
            ("Wzrost 3‰rocznie.", "3", "3‰"),
            ("Rate 7 %yearly", "7", "7 %"),
            ("Cena 2,5%więcej", "2,5", "2,5%"),
        ]:
            for negation in (False, True):
                with self.subTest(body=body, negation=negation):
                    self.assertEqual(classify(body, number, False, negation), "match")
                    self.assertEqual(classify(body, full, True, negation), "match")
                    self.assertEqual(classify(body, number, True, negation), "missing_quote")

    def test_other_occurrence(self):
        self.assertEqual(classify("10%VAT or 10", "10", True), "match")

    def test_currency_prefix_of_word(self):
        self.assertEqual(classify("10 European countries", "10", True), "match")

    def test_currency_marker(self):
        self.assertEqual(classify("10 EUR", "10", True), "missing_quote")
