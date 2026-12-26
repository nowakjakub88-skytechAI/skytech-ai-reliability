# Change history

These are development milestones. Check GitHub Releases for published artifacts.

## 0.23.0

- Add a standalone Polish business exercise with three industries, two offers per industry and separate engine diagnostics and author feedback. No changes to the classifier.

## 0.22.0

- Add a paired PL/EN benchmark, a pinned 0.18.1 baseline, CLI parity tests and optional timing and allocation measurements. No classifier changes.

## 0.21.0

- Run a self-contained offline first audit with --demo NEW_DIRECTORY and check the CLI version with --version. Add a Polish walkthrough and installed-package checks outside the checkout.

## 0.20.0

- Add an optional offline Polish HTML review plan with counts, next steps and human decision guidance. Keep original text out of reports and preserve JSONL output.

## 0.19.1

- Extend optional Polish limit, eligibility and exception cues. Keep generic follow-up sentences outside the rule.
- Keep Unicode code points intact at both demo preview edges. Make the context keyboard focusable, label field limits and guard against oversized input and paste.

## 0.19.0

- Expand opt-in condition review for price thresholds, currency prefixes, adjacent eligibility restrictions and selected explicit exceptions in the following sentence. No change to default profiles or reason codes.

## 0.18.1

- Compare pasted quotes locally in the Polish demo. Highlight the first literal match, flag repeated hits and keep private input out of example reports. Improve control contrast and disabled states.

## 0.18.0

- Add an optional text snapshot adapter for LangChain, LlamaIndex and Haystack. Check passage IDs and exact revision digests before auditing citations. No SDK dependencies in the checker.

## 0.17.0

- Add a self-contained Polish demo with 40 precomputed outcomes, filters and a printable selection. No changes to the classifier.

## 0.16.0

- Add optional adjacent condition, exception and limit checks in the CLI and Python interfaces. Existing profiles retain their defaults.

## 0.15.0

- Add optional Unicode transcription hints to CLI, HTML and RAG diagnostics. Preserve existing verdicts, defaults and the original RAG punctuation option.

## 0.14.0

- Add an offline Python RAG adapter with claim coverage, per-claim passage restrictions, optional punctuation hints and a runnable example. No automatic claim approval.

## 0.13.0

- Add a public, offline benchmark with a separate control set, optional timing and CLI parity checks.
- Open both runner destinations and finish writing counts before showing a successful summary. Separate files cannot be committed atomically. Discard outputs on runner failure.

## 0.12.0

- Add a composite GitHub Action with three profiles, bounded job summaries and checked/flagged counts. The Python CLI retains its defaults.

## 0.11.0

- Add optional --html-report NEW.html with four outcome filters, fixed guidance and print styles. No new runtime dependencies. Existing output paths are refused.

## 0.10.1

- Skip numeric scanning for absent text and reuse a bounded, lazy span index within a verification batch. Keep status and reason precedence unchanged.
- Document ambiguous typography, table boundaries and the limits of literal evidence.

## 0.10.0

- Fix dropped signs and parentheses on extended currency prefixes with --accounting.
- Extend --document-guard to selected prohibitions, negative subjects and negated articles.
- Add --review-context for draft cues and competing values. Consumers enabling this flag must handle review_context (exit 1).

## 0.9.0

- Add optional `--explain` JSON fields with a reason code and fixed guidance. Existing checks, default output and exit codes stay unchanged.

## 0.8.0

- Add opt-in quantity and tolerance boundaries (--strict-units) and monetary qualifiers (--accounting). Existing profiles keep their defaults.

## 0.7.0

- Add the optional Document Guard preset and extend review to selected Polish and English negative phrases. Prior flags retain their behavior.

## 0.6.0

- Add optional --whole-words for word and identifier boundaries (JOSS-01-001).
- Extend --strict-numbers to compact scientific notation (JOSS-01-003). Partial exponent quotes previously accepted may now return missing_quote.

## 0.5.1

- Fix JOSS-01-002. In strict numeric mode a percentage or per mille sign stays attached to the value even when immediately followed by letters. Default matching remains unchanged.

## 0.5.0

- Install from source with pip or use a wheel. Run skytech-quote-check from any directory.
- Keep check.py in source checkouts. Copying that file alone now requires the accompanying skytech_quote_check.py.
- Cover command exit codes and a privacy regression in subprocess tests.

## 0.4.0

- Run Python tests on GitHub Actions for main and pull requests.

## 0.3.0

- Add optional negation review and 24 bilingual regression examples.

## 0.2.0

- Reject partial numeric expressions with --strict-numbers.

## 0.1.0

- Check normalized quotations against separate source snapshots offline.
