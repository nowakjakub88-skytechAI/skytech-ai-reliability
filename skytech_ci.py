"""GitHub composite action entry point. Run with isolated Python 3.10+."""
import json
import os
import sys
from contextlib import redirect_stdout
from pathlib import Path


class Summary:
    def __init__(self):
        self.checked = self.flagged = 0
        self.examples = []

    def add(self, line, status, reason, explanation):
        self.checked += 1
        if status != "match":
            self.flagged += 1
            if len(self.examples) < 10:
                self.examples.append(f"| {line} | `{status}` | `{reason}` |")

    def render(self, profile):
        title = "Attention required" if self.flagged else "All quotes matched"
        lines = ["## SKYTECH Quote Check", "", f"**{title}** · `{profile}`", "",
                 f"Checked **{self.checked}** · Flagged **{self.flagged}**", ""]
        if self.examples:
            lines.extend(["First flagged input lines (up to 10)", "",
                          "| Line | Status | Reason |", "| ---: | --- | --- |", *self.examples, ""])
        lines.append("Check the surrounding claim before relying on a literal match.")
        return "\n".join(lines) + "\n"


def local_file(root, name):
    path = Path(name)
    if path.is_absolute():
        raise ValueError()
    path = (root / path).resolve(strict=True)
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError()
    return path


def main():
    # Resolve the checker beside the action, never from the consumer checkout.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from skytech_quote_check import unique, verify

    summary = Summary()
    try:
        profile = os.environ["SKYTECH_PROFILE"]
        if profile not in ("literal", "document", "context"):
            raise ValueError()
        guarded = profile != "literal"
        root = Path(os.environ["GITHUB_WORKSPACE"]).resolve(strict=True)
        sources = local_file(root, os.environ["SKYTECH_SOURCES"])
        quotes = local_file(root, os.environ["SKYTECH_QUOTES"])
        docs = json.loads(sources.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
        with quotes.open(encoding="utf-8-sig") as rows, redirect_stdout(None):
            code = verify(docs, rows, document_guard=guarded, strict_units=guarded,
                          accounting=guarded, review_context=profile == "context", report=summary)
    except (ValueError, KeyError, OSError, RecursionError, RuntimeError):
        print("Incomplete check. Verify profile, workspace paths and UTF-8 input.", file=sys.stderr)
        return 2
    try:
        # Open both destinations before writing. Publish counts before success text.
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as report:
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as outputs:
                outputs.write(f"checked={summary.checked}\nflagged={summary.flagged}\n")
            report.write(summary.render(profile))
    except (OSError, KeyError):
        print("Unable to write GitHub runner results.", file=sys.stderr)
        return 2
    return code


if __name__ == "__main__":
    sys.exit(main())
