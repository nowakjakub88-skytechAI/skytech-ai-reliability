import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from skytech_rag import audit_answer


class TypographyTests(unittest.TestCase):
    def audit(self, body, quote, **options):
        return audit_answer([dict(id="s", text=body)], [dict(id="a", allowed=["s"])],
                            [dict(claim="a", source="s", quote=quote)], **options)

    def test_suggestions_do_not_authorize(self):
        for body, quote, code in [
            ("Plan…", "Plan...", "punctuation"), ("A—B", "A-B", "punctuation"),
            ("ŁÓDŹ", "Łódź", "case"), ("B\u2060C", "BC", "invisible"),
            ("payment", "pay\u00adment", "invisible"), ("３Ｚ", "3Z", "width"),
            ("٣", "3", "digits"), ("Ⅳ", "IV", "forms"), ("ﬂoor", "floor", "forms"),
        ]:
            with self.subTest(code=code):
                result = self.audit(body, quote, unicode_hints=True)
                self.assertEqual(result["decision"], "hold")
                self.assertEqual(result["findings"][0]["reason"], "check_" + code)
                self.assertEqual(result["findings"][0]["status"], "missing_quote")
                self.assertEqual(self.audit(body, quote)["findings"][0]["reason"], "text_absent")

    def test_no_partial_expansion_or_empty_hint(self):
        for body, quote in [("Ⅳ", "V"), ("ﬂ", "f"), ("…", "."), ("x", "\u200b"),
                            ("100", "200"), ("Łódź", "Lodz")]:
            result = self.audit(body, quote, unicode_hints=True)
            self.assertEqual(result["findings"][0]["reason"], "text_absent")

    def test_priorities(self):
        for body, quote, expected in [("25 kg", "25", "quantity_boundary"),
                                      ("not ready", "ready", "adjacent_negation"),
                                      ("Łódź", "Łódź", "literal_match")]:
            self.assertEqual(self.audit(body, quote, unicode_hints=True)["findings"][0]["reason"],
                             expected)

    def test_cli_and_html(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "docs").write_text(json.dumps({"SECRET": "ＡＢＣ"}))
            (root / "rows").write_text(json.dumps(dict(source="SECRET", quote="ABC")))
            result = subprocess.run([sys.executable, Path(__file__).with_name("check.py").resolve(),
                                     "--typography", "--html-report", "audit.html", "docs", "rows"],
                                    cwd=d, capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["reason"], "check_width")
            html = (root / "audit.html").read_text(encoding="utf-8")
            self.assertIn("check_width", html)
            self.assertNotIn("SECRET", html)
