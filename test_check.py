import contextlib
import io
import json
import unittest
from check import unique, verify, matches


class Checks(unittest.TestCase):
    def test_numeric_boundaries(self):
        cases = [
            ("1,5 kg", "5 kg"), ("12 500 zł", "500 zł"),
            ("25.12.2026", "12.2026"), ("-5%", "5%"), ("10%", "10"),
            ("−5%", "5%"), ("USD 250", "250"), ("€12.50", "€12"),
            ("1,234.50 EUR", "1,234.50"), ("12:30", "12"),
            ("2026-12-25", "12-25"), ("+8 %", "8 %"),
        ]
        for body, quote in cases:
            with self.subTest(body=body):
                self.assertTrue(matches(body, quote))
                self.assertFalse(matches(body, quote, True))
                self.assertTrue(matches(body, body, True))

    def test_later_valid_number(self):
        self.assertTrue(matches("1,5 kg lub 5 kg", "5 kg", True))
        self.assertTrue(matches("10% lub 10.", "10", True))

    def test_normalized_currency(self):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(verify({"a": "12\u00a0500 zł"},
                                    ['{"source":"a","quote":"500 zł"}'], True), 1)

    def test_shortened_number(self):
        self.run_case('{"source":"a","quote":"4 dni"}', "missing_quote")
        self.assertFalse(matches("14 dni", "1"))

    def test_second_occurrence(self):
        self.assertTrue(matches("14 dni lub 4 dni", "4 dni"))

    def run_case(self, raw, expected):
        result = io.StringIO()
        with contextlib.redirect_stdout(result), contextlib.redirect_stderr(io.StringIO()):
            code = verify({"a": "Zażółć  14\ndni", "b": "30 dni"}, [raw])
        self.assertEqual(code, int(expected != "match"))
        self.assertEqual(json.loads(result.getvalue()), {"line": 1, "status": expected})

    def test_whitespace(self):
        self.run_case('{"source":"a","quote":"14 dni"}', "match")

    def test_unicode(self):
        self.run_case('{"source":"a","quote":"Zaz\u0307ółć"}', "match")

    def test_other_doc(self):
        self.run_case('{"source":"a","quote":"30 dni"}', "missing_quote")

    def test_source(self):
        self.run_case('{"source":"c","quote":"14 dni"}', "unknown_source")

    def test_bad_rows(self):
        for raw in ['{', '[]', '{}', '{"source":"a","quote":" "}',
                    '{"source":[],"quote":"a"}', '{"source":"a","quote":"14","quote":"dni"}']:
            with self.subTest(raw=raw):
                self.run_case(raw, "invalid_row")

    def test_duplicate_source(self):
        with self.assertRaises(ValueError):
            json.loads('{"a":"x","a":"y"}', object_pairs_hook=unique)

    def test_empty(self):
        with self.assertRaises(ValueError):
            verify({"a": "x"}, [])
