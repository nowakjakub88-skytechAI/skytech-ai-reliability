import unittest

from skytech_quote_check import classify, matches


class BoundaryTests(unittest.TestCase):
    def test_fragments(self):
        for body, quote in [("unpaid", "paid"), ("nieopłacony", "opłacony"),
                            ("19 mm", "19 m"), ("paid_id", "paid"),
                            ("3¾", "¾"), ("x\u0301", "x"), ("AB42", "42")]:
            with self.subTest(body=body):
                self.assertTrue(matches(body, quote))
                self.assertFalse(matches(body, quote, whole_words=True))

    def test_later_word(self):
        self.assertTrue(matches("unpaid, then paid.", "paid", whole_words=True))
        self.assertTrue(matches("„żółć”", "żółć", whole_words=True))

    def test_negation_interaction(self):
        self.assertEqual(classify("unpaid or not paid", "paid", True, True,
                                  whole_words=True), "review_negation")

    def test_exponents(self):
        for body, tail in [("1e3 zł", "3 zł"), ("2.4E-5", "-5"),
                           ("1,2e+10", "10"), ("4E−7", "7")]:
            with self.subTest(body=body):
                self.assertTrue(matches(body, tail))
                self.assertFalse(matches(body, tail, True))
                self.assertFalse(matches(body, body.split("e")[0].split("E")[0], True))
                self.assertTrue(matches(body, body, True))

    def test_currency_not_exponent(self):
        self.assertTrue(matches("Fee 3EUR", "3EUR", True))
        self.assertTrue(matches("1e3 zł or 3 zł", "3 zł", True, whole_words=True))
