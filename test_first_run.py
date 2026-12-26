import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class FirstRunTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def cli(self, *args):
        return subprocess.run([sys.executable, Path(__file__).with_name("check.py").resolve(), *args],
                              cwd=self.root, capture_output=True, timeout=15)

    def test_round_trip(self):
        folder = self.root / "Próba 1"
        demo = self.cli("--demo", folder)
        self.assertEqual(demo.returncode, 0, demo.stderr)
        self.assertEqual(demo.stdout, b"")
        self.assertIn("Do wyjaśnienia · 3 z 4", (folder / "raport.html").read_text(encoding="utf-8"))
        actual = self.cli("--document-guard", "--review-conditions", "--explain",
                          folder / "sources.json", folder / "quotes.jsonl")
        self.assertEqual(actual.returncode, 1)
        self.assertEqual(actual.stdout.splitlines(), (folder / "results.jsonl").read_bytes().splitlines())
        self.assertEqual([json.loads(r)["reason"] for r in actual.stdout.splitlines()],
                         ["literal_match", "condition_after", "text_absent", "unknown_source"])

    def test_existing_directory_and_invalid_arguments(self):
        saved = self.root / "sources.json"
        saved.write_bytes(b"keep")
        for args in [("--demo", "."), ("--demo", "missing/dir"), ("--demo",),
                     ("--demo", "test", "--explain"), ("--demo", "test", "a", "b")]:
            self.assertEqual(self.cli(*args).returncode, 2)
        self.assertEqual(saved.read_bytes(), b"keep")
        self.assertEqual(list(self.root.iterdir()), [saved])

    def test_version(self):
        project = Path(__file__).with_name("pyproject.toml").read_text(encoding="utf-8")
        version = self.cli("--version").stdout.decode().split()[-1]
        self.assertIn(f'version = "{version}"', project)
