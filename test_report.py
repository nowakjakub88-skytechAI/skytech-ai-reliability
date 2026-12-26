import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class ReportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.target = self.root / "audit.html"
        (self.root / "docs").write_text(json.dumps({"SECRET_ID": "SECRET_BODY not approved"}))
        self.good = b'{"source":"SECRET_ID","quote":"not approved"}\n'

    def invoke(self, data, *flags):
        (self.root / "rows").write_bytes(data)
        return subprocess.run([sys.executable, str(Path(__file__).with_name("check.py").resolve()),
                               "--document-guard", *flags, "docs", "rows"],
                              cwd=self.root, capture_output=True, timeout=15)

    def test_summary_privacy_and_line_numbers(self):
        rows = (self.good + b'\n{"source":"SECRET_ID","quote":"approved"}\n'
                b'{"source":"SECRET_ID","quote":"<script>SECRET</script>"}\nBAD')
        before = self.invoke(rows, "--explain")
        after = self.invoke(rows, "--explain", "--html-report", "audit.html")
        self.assertEqual(after.returncode, 1)
        self.assertEqual((before.stdout, before.stderr), (after.stdout, after.stderr))
        html = self.target.read_text(encoding="utf-8")
        for marker in ("SECRET", "approved", "<script", "#2</strong>"):
            self.assertNotIn(marker, html)
        self.assertIn("#5</strong>", html)
        self.assertIn("<b>4</b>All lines", html)
        for group in ("matched", "review", "missing", "input"):
            self.assertEqual(html.count(f'<article class="{group}">'), 1)

    def test_late_fatal_input(self):
        result = self.invoke(self.good * 1000 + b'\xff', "--html-report", "audit.html")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(self.target.exists())
        self.assertEqual(list(self.root.glob("*.tmp")), [])

    def test_no_overwrite(self):
        self.target.write_bytes(b"keep")
        result = self.invoke(self.good, "--html-report", "audit.html")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(self.target.read_bytes(), b"keep")

    def test_all_match(self):
        self.assertEqual(self.invoke(self.good, "--html-report", "audit.html").returncode, 0)
        self.assertIn("literal_match", self.target.read_text(encoding="utf-8"))

    def test_pl_language_coverage(self):
        import skytech_report as report
        from skytech_quote_check import REASONS
        self.assertEqual(REASONS.keys(), report.PL_ACTIONS.keys())
        self.assertEqual(report.GROUPS.keys(), report.PL_STATUS.keys())
        self.assertEqual(report.FILTERS.keys(), report.PL_FILTERS.keys())
        self.assertEqual(set(report.FLAGS), report.PL_FLAGS.keys())

    def test_pl_plan_preserves_json_and_privacy(self):
        rows = (self.good + b'\n{"source":"SECRET_ID","quote":"approved"}\n'
                b'{"source":"SECRET_ID","quote":"<script>SECRET</script>"}\nBAD')
        before = self.invoke(rows, "--explain")
        after = self.invoke(rows, "--explain", "--html-report", "audit.html", "--report-language", "pl")
        self.assertEqual(after.returncode, 1)
        self.assertEqual((before.stdout, before.stderr), (after.stdout, after.stderr))
        html = self.target.read_text(encoding="utf-8")
        for marker in ('lang="pl"', 'Do wyjaśnienia · 3 z 4', 'Decyzja człowieka',
                       'Popraw dane', 'Przeczytaj pełne zdania', '#5</strong>', 'Błędy danych'):
            self.assertIn(marker, html)
        for marker in ("SECRET", "approved", "<script", "#2</strong>", "Quote audit"):
            self.assertNotIn(marker, html)

    def test_pl_zero_is_not_approval(self):
        result = self.invoke(self.good, "--report-language", "pl", "--html-report", "audit.html")
        self.assertEqual(result.returncode, 0)
        html = self.target.read_text(encoding="utf-8")
        self.assertIn('Do wyjaśnienia · 0 z 1', html)
        self.assertIn('nie potwierdza prawdziwości', html)
        self.assertNotIn('Popraw dane', html)

    def test_language_needs_target(self):
        self.assertEqual(self.invoke(self.good, "--report-language", "pl").returncode, 2)
