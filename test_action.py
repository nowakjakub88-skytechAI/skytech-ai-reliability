import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class ActionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.workspace = self.root / "consumer"
        self.workspace.mkdir()
        (self.workspace / "snapshot file").write_bytes(b'{"SECRET":"Draft cost 25 kg"}')
        self.row = b'{"source":"SECRET","quote":"25 kg"}\n'

    def invoke(self, rows, profile="document", source="snapshot file"):
        (self.workspace / "q").write_bytes(rows)
        summary = self.root / "summary"
        output = self.root / "out"
        summary.write_bytes(b"")
        output.write_bytes(b"")
        env = dict(os.environ, SKYTECH_PROFILE=profile, SKYTECH_SOURCES=source, SKYTECH_QUOTES="q",
                   GITHUB_WORKSPACE=str(self.workspace), GITHUB_STEP_SUMMARY=str(summary),
                   GITHUB_OUTPUT=str(output))
        action = Path(__file__).resolve().with_name("skytech_ci.py")
        result = subprocess.run([sys.executable, "-I", "-S", "-B", action], env=env,
                                cwd=self.workspace, capture_output=True, timeout=15)
        self.assertEqual(result.stdout, b"")
        self.summary = summary.read_text(encoding="utf-8")
        self.outputs = output.read_text(encoding="utf-8")
        for marker in ("SECRET", "Draft cost", "25 kg"):
            self.assertNotIn(marker, self.summary + self.outputs + result.stderr.decode())
        return result.returncode

    def test_profiles(self):
        self.assertEqual(self.invoke(self.row), 0)
        self.assertEqual(self.outputs, "checked=1\nflagged=0\n")
        self.assertEqual(self.invoke(self.row, "context"), 1)
        self.assertIn("draft_marker", self.summary)
        partial = self.row.replace(b"25 kg", b"25")
        self.assertEqual(self.invoke(partial, "literal"), 0)
        self.assertEqual(self.invoke(partial), 1)
        self.assertIn("quantity_boundary", self.summary)

    def test_fatal_discards_results(self):
        for data in (b"", self.row * 1000 + b"\xff"):
            self.assertEqual(self.invoke(data), 2)
            self.assertEqual(self.outputs + self.summary, "")

    def test_bounded_summary(self):
        self.assertEqual(self.invoke(b"\n" + b"bad\n" * 22), 1)
        self.assertEqual(self.outputs, "checked=22\nflagged=22\n")
        self.assertIn("| 2 |", self.summary)
        self.assertIn("| 11 |", self.summary)
        self.assertNotIn("| 12 |", self.summary)

    def test_invalid_configuration(self):
        self.assertEqual(self.invoke(self.row, "other"), 2)
        outside = self.root / "outside"
        outside.write_bytes(b'{"SECRET":"25 kg"}')
        for path in (str(outside), "../outside", "missing", "."):
            self.assertEqual(self.invoke(self.row, source=path), 2)
            self.assertEqual(self.outputs + self.summary, "")

    def test_link_outside_workspace(self):
        outside = self.root / "outside"
        outside.write_bytes(b'{"SECRET":"25 kg"}')
        try:
            (self.workspace / "link").symlink_to(outside)
        except OSError:
            self.skipTest("symlinks unavailable")
        self.assertEqual(self.invoke(self.row, source="link"), 2)

    def test_runner_destination_failure(self):
        for broken in ("GITHUB_OUTPUT", "GITHUB_STEP_SUMMARY"):
            for value in (None, str(self.root)):
                with self.subTest(broken=broken, value=value):
                    env = dict(os.environ, GITHUB_WORKSPACE=str(self.workspace),
                               SKYTECH_PROFILE="document", SKYTECH_SOURCES="snapshot file",
                               SKYTECH_QUOTES="q", GITHUB_OUTPUT=str(self.root / "count"),
                               GITHUB_STEP_SUMMARY=str(self.root / "report"))
                    (self.workspace / "q").write_bytes(self.row)
                    if value is None:
                        del env[broken]
                    else:
                        env[broken] = value
                    action = Path(__file__).resolve().with_name("skytech_ci.py")
                    result = subprocess.run([sys.executable, "-I", "-S", "-B", action],
                                            env=env, capture_output=True, timeout=15)
                    self.assertEqual(result.returncode, 2)
                    for name in ("count", "report"):
                        file = self.root / name
                        self.assertFalse(file.exists() and file.stat().st_size)
