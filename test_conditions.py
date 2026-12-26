import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from skytech_quote_check import classify, diagnose
from skytech_rag import audit_answer


class ConditionTests(unittest.TestCase):
    def test_adjacent_conditions(self):
        for body, quote, reason in [
            ("Zwrot do 20 dni z wyjątkiem kart", "Zwrot do 20 dni", "condition_after"),
            ("Free shipping, provided that stock lasts", "Free shipping", "condition_after"),
            ("Dostawa gratis przy zamówieniu powyżej 60 zł", "Dostawa gratis", "condition_after"),
            ("They ruled out immediate access.", "immediate access", "restriction_before"),
            ("Tylko dla firm", "firm", "restriction_before"),
            ("Od 299 zł", "299 zł", "limit_before"),
            ("Up to 15%", "15%", "limit_before"),
        ]:
            with self.subTest(body=body):
                self.assertEqual(classify(body, quote), "match")
                self.assertEqual(diagnose(body, quote, review_conditions=True),
                                 ("review_context", reason))
                self.assertEqual(classify(body, body, review_conditions=True), "match")

    def test_boundaries_and_precedence(self):
        self.assertEqual(classify("Open today. If closed, call.", "Open today.",
                                  review_conditions=True), "match")
        for text in ("Free. If needed", "Free exceptions", "Free iffy", "Free, excepted"):
            self.assertEqual(classify(text, "Free", review_conditions=True), "match")
        self.assertEqual(classify("Free. Free if paid.", "Free", review_conditions=True),
                         "review_context")
        self.assertEqual(classify("Free if paid. Not free if paid.", "free", document_guard=True,
                                  review_conditions=True), "review_negation")
        self.assertEqual(classify("Od 125 kg", "25 kg", review_conditions=True), "missing_quote")

    def test_rag(self):
        result = audit_answer([dict(id="x", text="Dostawa gratis jeśli kupisz zestaw")],
                              [dict(id="a", allowed=["x"])],
                              [dict(claim="a", source="x", quote="Dostawa gratis")],
                              review_conditions=True)
        self.assertEqual(result["decision"], "hold")
        self.assertEqual(result["uncovered_positions"], [1])

    def test_cli_report(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "docs").write_text('{"x":"Subject to approval"}')
            (root / "quotes").write_text('{"source":"x","quote":"approval"}')
            cmd = [sys.executable, Path(__file__).resolve().with_name("check.py"),
                   "--review-conditions", "--explain", "--html-report", "audit.html", "docs", "quotes"]
            result = subprocess.run(cmd, cwd=d, capture_output=True, timeout=15)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(json.loads(result.stdout)["reason"], "restriction_before")
            self.assertIn("restriction_before", (root / "audit.html").read_text(encoding="utf-8"))

    def test_scope_and_currency(self):
        for body, quote, reason in [
            ("Dostawa gratis wyłącznie od 200 zł.", "Dostawa gratis", "condition_after"),
            ("Wstęp wolny — tylko po rejestracji.", "Wstęp wolny", "condition_after"),
            ("Free shipping; only when prepaid.", "Free shipping", "condition_after"),
            ("Refund available provided you register.", "Refund available", "condition_after"),
            ("Returns accepted. This rule applies only to books.", "Returns accepted.", "condition_after"),
            ("Wstęp wolny. Nie dotyczy sobót.", "Wstęp wolny", "condition_after"),
            ("Fee from £18.", "£18", "limit_before"),
            ("Opłata powyżej 25 zł.", "25 zł", "limit_before"),
        ]:
            with self.subTest(body=body):
                self.assertEqual(classify(body, quote, document_guard=True), "match")
                self.assertEqual(diagnose(body, quote, document_guard=True, review_conditions=True),
                                 ("review_context", reason))
                self.assertEqual(classify(body, body, review_conditions=True), "match")

    def test_scope_near_misses(self):
        for body, quote in [
            ("Free. This applies widely.", "Free"),
            ("Free. Exceptionally popular.", "Free."),
            ("Free only inside.", "Free"),
            ("Open. If late, call.", "Open"),
            ("Wstęp wolny. Dotyczy towarów.", "Wstęp wolny."),
            ("Meals provided daily.", "Meals"),
            ("From USDOT records.", "USDOT"),
            ("Delivery only forgeries.", "Delivery"),
        ]:
            with self.subTest(body=body):
                self.assertEqual(classify(body, quote, review_conditions=True), "match")

    def test_polish_scope(self):
        for body, quote, reason in [
            ("Najwyżej 12 sztuk", "12 sztuk", "limit_before"),
            ("Wstęp wolny po okazaniu biletu", "Wstęp wolny", "condition_after"),
            ("Transport gratis. Wyjątek stanowią wyspy.", "Transport gratis", "condition_after"),
            ("Zwrot dozwolony. Zasada dotyczy tylko firm.", "Zwrot dozwolony.", "condition_after"),
            ("Rabat – w przypadku przedpłaty.", "Rabat", "condition_after"),
            ("Montaż gratis. Warunkiem jest odbiór rano.", "Montaż gratis", "condition_after"),
        ]:
            with self.subTest(body=body):
                self.assertEqual(diagnose(body, quote, review_conditions=True),
                                 ("review_context", reason))
                self.assertEqual(classify(body, quote), "match")
                self.assertEqual(classify(body, body, review_conditions=True), "match")
        for tail in (" Wyjątkowo otwarte.", " Zasada dotyczy wszystkich.",
                     " Obowiązuje cennik.", " Wyjątek stanowił transport."):
            self.assertEqual(classify("Gratis." + tail, "Gratis.", review_conditions=True), "match")
