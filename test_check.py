import contextlib
import io
import json
import unittest
from check import unique, verify, matches


class Checks(unittest.TestCase):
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
