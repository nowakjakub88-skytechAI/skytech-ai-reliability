import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

import skytech_quote_check as checker


class SpanIndexTests(unittest.TestCase):
    def batch(self, docs, rows):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(io.StringIO()):
            checker.verify(docs, [json.dumps(dict(source=s, quote=q)) for s, q in rows],
                           document_guard=True, accounting=True, strict_units=True, explain=True)
        return [(r["line"], r["reason"]) for r in map(json.loads, output.getvalue().splitlines())]

    def test_reverse_order_and_source_switch(self):
        docs = {"a": "3 kg and (-CA$12) then 19 mm", "b": "3 or 19"}
        pairs = [("a", "19"), ("a", "3"), ("a", "-CA$12"), ("b", "3"), ("a", "3 kg")]
        expected = [(1, "quantity_boundary"), (2, "quantity_boundary"),
                    (3, "monetary_boundary"), (4, "literal_match"), (5, "literal_match")]
        for limit in (0, 1, 2, 32768):
            with patch.object(checker._SpanIndex, "LIMIT", limit):
                self.assertEqual(self.batch(docs, pairs), expected)

    def test_absence_skips_scan_and_repeated_rows_share_it(self):
        with patch.object(checker, "protected", wraps=checker.protected) as scan:
            self.assertEqual(checker.classify("123", "absent", True), "missing_quote")
            scan.assert_not_called()
            self.batch({"a": "1 kg then end"}, [("a", "end"), ("a", "1")])
            self.assertEqual(scan.call_count, 1)

    def test_nested_spans_keep_scan_priority(self):
        spans = [(0, 10, "first"), (3, 5, "nested"), (6, 12, "last")]
        with patch.object(checker, "protected", return_value=iter(spans)):
            index = checker._SpanIndex("source", True, True, True)
            self.assertEqual(list(index.after(0)), spans)
            self.assertEqual(next(index.after(7)), spans[0])
            self.assertEqual(next(index.after(10)), spans[-1])
