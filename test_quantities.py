import unittest

from skytech_quote_check import classify, matches, clean


class Quantities(unittest.TestCase):
    def test_partial(self):
        for body, quote in [("12 m³/h", "12 m³"), ("2 L/min", "2 L"),
                            ("10±0.2 mm", "0.2 mm"), ("10 ± 0,2 mm", "10"),
                            ("± 3 V", "3 V"), ("4 N·m", "4 N"), ("5 µg", "µg"),
                            ("3 mg/L", "mg/L"), ("8 m/s²", "8 m")]:
            with self.subTest(body=body):
                self.assertTrue(matches(body, quote))
                self.assertFalse(matches(body, quote, strict_units=True))
                self.assertTrue(matches(body, body, strict_units=True))

    def test_unknown(self):
        for tail in ("mxyz", "m/s", "m^4", "m\u0301", "KG", "L/minute"):
            self.assertTrue(matches("5 " + tail, "5", strict_units=True))

    def test_literal(self):
        self.assertTrue(matches(clean("5\u00a0kg"), "5 kg", strict_units=True))
        self.assertFalse(matches("5 µg", "5 μg", strict_units=True))
        self.assertTrue(matches("unit kg", "kg", strict_units=True))

    def test_occurrences(self):
        self.assertTrue(matches("5 m³/h or 5 m", "5 m", strict_units=True))
        self.assertEqual(classify("5 m³/h or not 5 m", "5 m", True, True,
                                  strict_units=True), "review_negation")

    def test_finance(self):
        for body, quote in [("($250)", "$250"), ("CA$340", "$340"),
                            ("(50 PLN)", "50 PLN"), ("CHF 120", "120"),
                            ("(50 CAD)", "50 CAD"), ("(US$10)", "US$10")]:
            with self.subTest(body=body):
                self.assertTrue(matches(body, quote))
                self.assertFalse(matches(body, quote, accounting=True))
                self.assertTrue(matches(body, body, accounting=True))
        self.assertTrue(matches("(250)", "250", accounting=True))
        self.assertTrue(matches("($250) or $250", "$250", accounting=True))
