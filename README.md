# SKYTECH AI Reliability · RAG Quote Check

Check whether a quotation from a retrieval-augmented generation (RAG) pipeline occurs in the document it cites. Offline Python CLI with no dependencies, API calls or model downloads.

## [Otwórz interaktywny pokaz SKYTECH](https://htmlpreview.github.io/?https://github.com/nowakjakub88-skytechAI/skytech-ai-reliability/blob/main/demo/SKYTECH_Biznes_PL.html)

**Maszyna stanęła.** AI obiecuje naprawę w cztery godziny. Sprawdź, czego dotyczy termin w ofercie, i zdecyduj, co odpisać klientowi. Zmień ofertę, żeby zobaczyć, kiedy ten sam cytat prowadzi do innej decyzji.

[Otwórz w przeglądarce przez HTML Preview](https://htmlpreview.github.io/?https://github.com/nowakjakub88-skytechAI/skytech-ai-reliability/blob/main/demo/SKYTECH_Biznes_PL.html) · [Pobierz do pracy offline](https://github.com/nowakjakub88-skytechAI/skytech-ai-reliability/raw/refs/heads/main/demo/SKYTECH_Biznes_PL.html) · [Wersja tekstowa](demo/POKAZ_PL.md) · [Dla prowadzącego](demo/ROZMOWA_PL.md)

Rebuild with `python demo/business.py`. The two sides of each scenario share a quote. Engine diagnostics are precomputed from source and quote only. Decisions, explanations and proposed replies are authored separately.

## First report · Python 3.10+

[Polska instrukcja dla Windows, Linux i macOS](START_PL.md)

From an extracted checkout, run `python check.py --demo trial`. Already installed? Run `skytech-quote-check --demo trial` from any writable folder. Open `trial/raport.html` locally. Use a new directory each time.

The standalone demo creates synthetic sources.json, quotes.jsonl, results.jsonl and a Polish report. It exits 0 when all four expected statuses are reproduced, including three intentional flags. Regular audits still exit 1 for flagged rows. Exit 2 means failure and may leave an incomplete demo folder. Use `--version` to check your installation.

## Connect retrieved passages (0.18.0)

Use the optional Python adapter after retrieval and reranking. It needs no SDK imports. Your application supplies trusted framework objects and an independent mapping of versioned passage IDs to lowercase SHA-256 digests of the original UTF-8 text. Select the authorized passages for this request before calling the adapter.

| framework | Object | ID and text |
|---|---|---|
| langchain | Document | id, page_content |
| llamaindex | TextNode or NodeWithScore wrapping it | node_id, text |
| haystack | Text Document | id, content |

```python
from skytech_adapters import snapshot
from skytech_rag import audit_answer

def check_delivery(retrieved, trusted_manifest, citations):
    chunks = snapshot(retrieved, framework="langchain", trusted=trusted_manifest)
    plan = [{"id": "price", "allowed": ["store-v2-paragraph-4"]}]
    return audit_answer(chunks, plan, citations, review_conditions=True)
```

In a live pipeline, capture the snapshot **before** generation, use the same passages for generation and keep the evidence separate from model output. Use stable IDs assigned by your application. Build the manifest at ingestion from approved originals. Computing it from the objects under test would defeat revision checking. The exact passage set must match the manifest. Extra, missing, duplicate or changed passages raise ValueError. Stop on errors. Metadata, scores and embeddings are ignored. Whitespace changes affect the digest. A digest alone cannot establish provenance, access rights or claim truth.

See [the runnable example](examples/framework_check.py). In a fresh Python 3.12 environment with the checker installed, install one SDK and run the matching command. These are isolated compatibility fixtures, not a recommendation to downgrade an existing application.

| SDK fixture | Command |
|---|---|
| langchain-core==1.2.11 | python examples/framework_check.py langchain |
| llama-index-core==0.14.12 | python examples/framework_check.py llamaindex |
| haystack-ai==2.21.0 | python examples/framework_check.py haystack |

Expected decisions are manual_review for the literal quote and hold for the altered amount. The example uses native objects without calling a model or vector database.

## Interactive Polish demo

Download [SKYTECH_Demo_PL.html](demo/SKYTECH_Demo_PL.html) and open it locally with JavaScript enabled. Compare ten fictional examples under four profiles, filter the outcomes and print the selection. Example 8 shows a misleading claim with a literal match. No external requests or model keys are needed.

Open **Sprawdź własny cytat** to compare pasted text locally. This separate literal search folds whitespace and normalizes NFC, preserves case and shows the first hit in context. It can match part of a word or number. It does not evaluate meaning or apply the four profiles. Pasted content is excluded from print. Use non-sensitive text.

The demo embeds decisions computed by the Python checker. Explanatory notes are authored separately. It cannot analyze uploaded documents. Run `python demo/build.py` from the checkout to regenerate the page after changing the engine or examples.

## Try it with Python 3.10+

    python check.py sources.json demo.jsonl
    python -m unittest -v

On Windows you can use py instead of python. The demo deliberately exits 1. Its four synthetic records show a match, a changed deadline, an unknown document and text attributed to the wrong document.

## Check omitted conditions (0.19.1)

    python check.py --document-guard --review-conditions --explain sources.json demo.jsonl

Use `review_conditions=True` in diagnose, classify, verify or audit_answer. This optional check runs on eligible occurrences. One flagged occurrence is enough for review_context (CLI exit 1, RAG hold). Negation, draft and competing-value warnings keep priority. Existing profiles remain unchanged unless enabled.

| Source | Excerpt | Reason |
|---|---|---|
| Up to 15% | 15% | limit_before |
| They ruled out immediate access. | immediate access | restriction_before |
| Dostawa gratis jeśli kupisz zestaw | Dostawa gratis | condition_after |

Inspect the surrounding passage and include the actual condition. Selected Polish and English cues can also follow a sentence break immediately after the quote, with or without the final punctuation in the quote. For example, “Wstęp wolny. Nie dotyczy sobót.” triggers condition_after for “Wstęp wolny”. Polish examples include “Wstęp wolny po okazaniu biletu” and “Transport gratis. Wyjątek stanowią wyspy.” A generic next sentence starting with “If” does not. Numeric limits accept a leading decimal digit or a selected currency prefix such as £ or USD followed by an amount. Expressions like “from 2025” can trigger unnecessary review. Conditions separated by another sentence, skipped words or unusual punctuation may be missed. The checker cannot decide whether a condition is satisfied.

## Diagnose transcription differences (0.15.0)

    python check.py --typography --document-guard --html-report hints.html sources.json demo.jsonl

The optional flag includes explanations in JSON and adds hints to HTML. In Python use `verify(..., typography=True)` or `audit_answer(..., unicode_hints=True)`. The original RAG `typography=True` option retains its narrower behavior. Combine the new option with the checks you need. It does not activate Document Guard.

| Hint | What to inspect |
|---|---|
| check_punctuation | Curly quotes, selected dashes or an ellipsis |
| check_invisible | Soft hyphen, zero-width space, word joiner or U+FEFF |
| check_width | Fullwidth ASCII such as Ａ１２ versus A12 |
| check_digits | Decimal digits from different scripts |
| check_forms | Selected ligatures, Roman numerals or the numero sign |
| check_case | Unicode case folding, including some expansions |

Only an absent literal is eligible. Each transformation runs separately in table order. The first possible substring explains a discrepancy but leaves the status at `missing_quote`. Check the original document, especially for amounts and identifiers. Similar text may belong to another passage. Mixed differences can go undetected. Enabling this feature may add several scans of the document for each absent quote.

## Check evidence in a RAG application (0.14.0)

Run `python -m examples.rag_demo` from the checkout. The [example](examples/rag_demo.py) catches a local price used for international shipping. After installing the package, call the Python adapter directly:

```python
from skytech_rag import audit_answer

chunks = [{"id": "manual-v3-p7", "text": "Maximum load 80 kg."}]
plan = [{"id": "load", "allowed": ["manual-v3-p7"]}]
citations = [{"claim": "load", "source": "manual-v3-p7", "quote": "80 kg"}]
result = audit_answer(chunks, plan, citations, profile="document")
```

1. Capture the retrieved passages in your application before generation. Give each version and passage a distinct ID. Keep the snapshot and plan outside model control.
2. Define every required claim slot and its allowed passage IDs. Use only the fields shown above. Match IDs exactly. Reject duplicate keys when decoding JSON before calling the adapter.
3. Pass the model's structured citations separately. Each result references a one-based citation position. Uncovered positions refer to the plan. Duplicate references to one claim cannot satisfy another.
4. Stop on exceptions or `hold`. Every slot needs at least one match and every citation must pass. With `manual_review`, a person still checks meaning, conditions and omitted claims. Neither outcome authorizes publication.

The adapter checks the declared slots only. It cannot detect claims absent from the plan, verify a snapshot's origin or prove that the answer follows from the quotation. For example, “immediate access” is present even in “ruled out immediate access”. The output omits input text and identifiers. Keep the original data separately for authorized reviewers.

Profiles mirror the GitHub Action below. Optional `typography=True` adds a `check_punctuation` hint for absent text when selected curly quotes, hyphens or an ellipsis fold to the same substring. It never changes the verdict. The CLI is unchanged.

## Paired PL/EN benchmark (0.22.0)

Run `python benchmark/scope.py --compare benchmark/scope_0181.json` from the checkout. Compare 48 synthetic passages under two profiles, with per-language counts and changed case IDs. The optional conditions profile referred 17 of 24 contradicted claims and 2 of 24 supported claims on this selected regression set. The checker only sees the excerpt and source. [Method and limitations](benchmark/SCOPE.md).

## Reproduce the benchmark (0.13.0)

Run `python benchmark/run.py` from the checkout. The [benchmark guide](benchmark/README.md) compares three profiles on 36 synthetic examples and explains missed exclusions and unnecessary referrals.

## Check pull requests with GitHub Actions (0.12.0)

Save this as `.github/workflows/quotes.yml` in the consuming repository. Supply a trusted `sources.json` snapshot and a `quotes.jsonl` file using the formats below. For a passing smoke test copy this project's sources.json and examples/valid.jsonl, renaming the latter to quotes.jsonl. Keep real confidential data out of public repositories.

```yaml
name: Quote audit
on: [pull_request, workflow_dispatch]
permissions:
  contents: read
jobs:
  quotes:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@11d5960a326750d5838078e36cf38b85af677262
        with:
          persist-credentials: false
      - uses: actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065
        with:
          python-version: '3.12'
      - uses: nowakjakub88-skytechAI/skytech-ai-reliability@7ac2477d0fb9d15088cbc75e8855e7aa74dc45c3
        id: audit
        with:
          sources: sources.json
          quotes: quotes.jsonl
          profile: document
```

The action runs the checker directly with Bash and Python 3.10+ on Linux. No pip install or model key is needed. The runner must be able to fetch the pinned actions. Use regular files inside the workspace with relative paths. For consequential checks, protect the source snapshot and workflow from unreviewed changes. A pull request that changes both the quote and its reference can pass.

| Profile | Equivalent CLI options |
|---|---|
| literal | CLI defaults |
| document (action default) | --document-guard --strict-units --accounting |
| context | document options plus --review-context |

The step passes only when every row matches. A completed check writes counts to `steps.audit.outputs.checked` and `steps.audit.outputs.flagged`. The job summary lists up to ten flagged physical lines with statuses and reason codes. Counts include every nonblank row. Input filenames are workflow parameters and can appear in runner logs. The summary omits quotes, source IDs and document text.

Any review or failed row returns exit 1. Incomplete input processing returns exit 2 without a partial result summary or counts. Treat missing outputs as an incomplete check. A green check establishes literal coverage only. Configure a required status check in your repository settings if you want to enforce it before merging.

## Polish review plan (0.20.0)

    python check.py --document-guard --review-conditions --explain --report-language pl --html-report raport.html sources.json demo.jsonl > results.jsonl

The supplied example deliberately exits 1. Its [sample report](examples/raport_pl.html) has three flagged lines out of four. Open the downloaded HTML locally. Start with input errors, then missing matches and context warnings. Use the line numbers to inspect the original data locally. Record human decisions separately. A zero count still requires checking meaning. The optional language flag changes HTML only. Standard output remains JSONL with stable reason codes. Use a fresh output path for both files because shell redirection can overwrite existing files.

## Open an offline audit report (0.11.0)

    python check.py --document-guard --strict-units --accounting --review-context --html-report audit.html sources.json demo.jsonl

Open the new HTML file locally after exit 0 or 1. Select an outcome to filter by physical JSONL line number. Reasons are always included in HTML. Add --explain to include them in stdout as well. The report uses no JavaScript or remote assets. Filtering requires a browser with CSS :has() support. Printing includes every line.

| Group | Next step |
|---|---|
| Matched | Verify that the passage supports the claim in context. |
| Review | Inspect nearby restrictions, document versions and competing values. |
| Unmatched | Check the original wording, number boundaries and units. |
| Input issues | Repair invalid rows or unknown source IDs and rerun. |

Use a fresh .html path on a local filesystem supporting hard links. The command stages results on disk and links the finished file without overwriting an existing path. On exit 2 discard stdout and ignore any existing report. Report creation needs temporary disk space. The report omits quotes, paths, source text and IDs. Treat line numbers, counts and diagnostic categories as potentially sensitive.

## Install from a checkout

From the repository root in an activated virtual environment:

    python -m pip install .
    skytech-quote-check --help
    skytech-quote-check --strict-numbers --check-negation sources.json demo.jsonl

Installation may download build tools. Runtime is offline. The existing sources.json and demo.jsonl examples live in the repository. The standalone --demo command needs no checkout. Pass paths to your own files when working elsewhere. To install on a disconnected machine, build a wheel first with python -m pip wheel --no-deps . -w dist and transfer the wheel. Install it with python -m pip install --no-index --no-deps followed by the wheel path.

## Use your own data

Export a trusted snapshot independently of the model. Use UTF-8 JSON mapping unique, versioned document IDs to extracted text. Export one JSON object per line from the pipeline with string fields "source" and "quote". See the two sample files. Keep private data outside the repository.

The CLI emits one JSON result per nonblank line on stdout and counts on stderr. No source text is printed. Exit 0 means every quote matched, 1 means at least one row failed, 2 means the input could not be processed. Discard partial output on exit 2. Compare results across pipeline versions with the same snapshot.

## Strict numeric boundaries (0.2.0)

    python check.py --strict-numbers sources.json demo.jsonl

Use the flag for quoted prices, dates and percentages. It rejects fragments of common numeric expressions while preserving the original matching mode by default.

| Document | Quote | Default | Strict |
|---|---|---|---|
| 12 500 zł | 500 zł | match | missing_quote |
| 1,5 kg | 5 kg | match | missing_quote |
| −5% | 5% | match | missing_quote |
| 25.12.2026 | 25.12.2026 | match | match |
| Tax 10%VAT | 10 | match | missing_quote |
| Tax 10%VAT | 10% | match | match |
| Wzrost 3‰rocznie | 3 | match | missing_quote |

Supported markers include PLN, zł, EUR, USD, GBP, $, €, £, % and ‰. The heuristic treats punctuation between digits and spaces before three-digit groups as numeric separators. Adjacent list items or ranges may therefore be grouped. It does not parse dates, convert units, recognize every currency or handle accounting negatives in parentheses. A later complete occurrence can still match.

## Review omitted negation (0.3.0)

    python check.py --strict-numbers --check-negation sources.json demo.jsonl

The independent flag --check-negation returns review_negation if any eligible occurrence starts immediately after a separate nie, not, never or an English n't / n’t contraction. Matching these markers ignores case. For example, quoting “offer refunds” from “We do not offer refunds” triggers review. Including “not offer refunds” preserves the marker.

Review the surrounding sentence before accepting or rejecting the quote. Even one flagged occurrence makes the row count towards failures and exit code 1, including when another occurrence is unflagged. “Not only” can cause a false alarm. An intervening word in “not currently offer refunds” prevents detection.

### Public regression examples

Run python -m unittest -v from this directory. Each line in cases.jsonl contains a synthetic document, quote, ID and three expected statuses in order (default, strict numbers, both flags). The 24 examples exercise 72 combinations. LIMIT rows deliberately record blind spots. These labels describe software behavior and cannot measure real-world accuracy. Use the fixtures with test_cases.py, since the CLI takes separate files for trusted documents and quotes.

## Whole words and scientific notation (0.6.0)

    skytech-quote-check --whole-words --strict-numbers --check-negation sources.json demo.jsonl

Use --whole-words to reject "paid" inside "unpaid" or "19 m" inside "19 mm". Both ends are checked at each occurrence. Letters, numbers, underscores and Unicode marks count as word characters. Hyphens and apostrophes separate words, so "paid" can still match "un-paid". This heuristic can reject legitimate fragments in languages without spaces.

Strict numeric mode also keeps compact exponents together. Quoting "3 zł" from "1e3 zł" fails. Signed exponents such as "2.4E-5" are covered. This checks boundaries only. It does not evaluate expressions, validate numeric syntax or recognize spaced exponents.

## Document Guard (0.7.0)

    skytech-quote-check --document-guard sources.json demo.jsonl

This preset activates strict numbers, whole words, adjacent negation and extra Polish and English phrases. In Python use classify(body, quote, document_guard=True) with normalized text. The preset also works with verify, which normalizes input.

| Source | Quote | Guard status |
|---|---|---|
| The unit is not currently certified. | certified | review_negation |
| Brak potwierdzenia odbioru. | potwierdzenia odbioru | review_negation |
| Brak potwierdzenia odbioru. | Brak potwierdzenia odbioru | match |

Review the original passage for each review_negation result. One flagged occurrence is enough for exit code 1. The rule checks a limited list of phrases ending immediately before the quote. It can miss longer clauses and can flag harmless expressions such as “no doubt”. It never evaluates the author's claim.

### Evaluation notes

We compared the three previous flags together against Document Guard on two synthetic PL/EN sets. The first informed rule design. We checked the second after writing the rules. Labels are author judgments. The CLI received only documents and quotes.

| Set | Distorted quotes still matching, prior → guard | Faithful quotes matching, prior → guard |
|---|---|---|
| Development (250) | 14 → 8 of 86 | 110 → 110 of 125 |
| Separate check (50) | 10 → 10 of 20 | 20 → 20 of 20 |

One ambiguous quote in each set moved to review. The separate check showed no improvement on distorted quotes. These internal cases are distinct from the 24 public fixtures. Do not extrapolate to production traffic.

## Technical and financial documents (0.8.0)

    skytech-quote-check --document-guard --strict-units --accounting sources.json demo.jsonl

Both additions are opt-in. The Python keywords are strict_units=True and accounting=True. For the narrower technical profile use:

    python check.py --strict-numbers --whole-words --check-negation --strict-units sources.json demo.jsonl

| Document | Quote | Result with both additions and Document Guard |
|---|---|---|
| 12 m³/h | 12 m³ | missing_quote |
| 10 ± 0,2 mm | 0,2 mm | missing_quote |
| CA$340 | $340 | missing_quote |
| ($250) | $250 | missing_quote |
| 10±0.2 mm | 10±0.2 mm | match |

Strict units protects a number and a recognized unit together, including leading ± or a nominal value followed by ± tolerance. Supported spellings are case-sensitive: m, mm, m², m³, m^3, m³/h, m³/day, m/s², kg, mg, mg/L, µg, μm, L, L/min, N, N·m, kW, kWh, V, °C. Unknown units may pass. No conversion or dimensional validation is performed.

Accounting protects selected dollar prefixes (CA, US, AU, NZ, HK, SG), separate codes CAD, AUD, NZD, CHF and JPY, and tight parentheses around recognized monetary amounts. Parentheses may indicate a deduction or simply punctuation. Inspect the ledger before drawing conclusions. Bare (250) is outside scope. A later intact occurrence can still match.

## Context review and signed amounts (0.10.0)

    skytech-quote-check --document-guard --strict-units --accounting --review-context --explain sources.json demo.jsonl

With accounting enabled, keep a leading +, - or − before an extended currency prefix, including one optional space. For example, quoting only −CHF 45 from (−CHF 45) or CA$15 from -CA$15 returns missing_quote. A dash used as punctuation may look like a sign.

Document Guard also checks selected prohibitions and negative subjects such as “forbidden to”, “wyklucza” and “no team member has”. These can trigger review_negation even when the phrase has another meaning.

The independent --review-context flag (Python: review_context=True with classify or verify) adds review_context, counted as a failure for exit code 1. Enable it when someone can inspect the document. For example:

| Source | Quote | Reason |
|---|---|---|
| Draft fee is 15 EUR. Agreed fee is 12 EUR. | 15 EUR | draft_marker |
| Local 6 GBP. Overseas 9 GBP. | 6 GBP | competing_value |

Selected draft markers within 64 characters before an eligible occurrence trigger review unless separated by . ! ? ; or a colon. A bare unsigned number followed by one alphabetic label also triggers review if a differently written number shares that label anywhere in the document. Labels are case sensitive, with sztuka, sztuki and sztuk grouped together. Alternatives immediately preceded by “not” or “nie” are skipped. This is a text heuristic. It can miss complex units or flag unrelated amounts and equivalent decimals. Negation review takes precedence over draft cues, then competing values. No claim is supplied to the checker.

### Regression notes

After inspecting the synthetic 50-row set we used its errors to design these rules. Of 20 rejection labels, 7 still matched in 0.9.0 with Document Guard, strict units and accounting. In 0.10.0 that drops to 4, then 0 with context review. The seven go to human review. All 20 positive examples still match, but 8 of 10 review labels still match too. On the 250-row set one rejection still matches and 15 positives remain blocked with all four flags. On 60 accounting examples the first three flags agree with all 60 labels. Adding context review flags one valid amount in a list. These are development checks, not independent estimates of accuracy.

## Explain a verdict (0.9.0)

```sh
skytech-quote-check --document-guard --strict-units --accounting --explain sources.json demo.jsonl
```

For example, quoting only `25` from `25 kg` with these options produces:

```json
{"line": 1, "status": "missing_quote", "reason": "quantity_boundary", "explanation": "The quote splits a measurement. Include the unit and tolerance."}
```

Use `reason` for routing and `explanation` for display. The messages are fixed strings. They do not echo source IDs, passages or quotes. The flag adds no checks on its own.

| Status | Possible reasons |
|---|---|
| match | literal_match |
| missing_quote | text_absent, numeric_boundary, word_boundary, quantity_boundary, monetary_boundary or an optional transcription hint listed above |
| review_negation | adjacent_negation, context_marker |
| review_context | draft_marker, competing_value, limit_before, restriction_before, condition_after |
| unknown_source | unknown_source |
| invalid_row | invalid_row |

If every occurrence is blocked, the first blocked occurrence supplies the reason. An eligible occurrence overrides a blocked one. With negation checks enabled, any eligible occurrence flagged for review takes priority over a plain match. A match alone cannot establish that the claim is true. On exit code 2 discard all output, including any earlier lines.

## Interpreting discrepancies (0.10.1)

We inspected all 15 positive labels blocked in the 250-row development set. Fourteen differ after NFC and whitespace normalization. Examples include curly versus straight quotes, Roman numerals versus letters, different case and invisible characters. Treat these as transcription differences. Compare the original passage before correcting a quote. Automatically removing invisible characters or folding case can change identifiers.

One remaining example contains two adjacent columns flattened into a space-separated number. A checker cannot recover table boundaries from that text. Keep cells as separately identified sources when exporting a table. Preserve thousands separators within each cell.

One negative label still matches. A description from a drawing is quoted as evidence of a physical measurement. The words occur literally. Check that the **type of evidence** supports the claim before using it.

### Batch performance

Group quotes by source when practical. Numeric checks share a lazy index for the most recent valid source in a verify call. Up to 32,768 protected spans are cached. Beyond that point cursors rescan and stream the remainder. Switching sources rebuilds the index. No cache is shared across calls. Literal search and context scans still depend on document size.

## Limits

Default substring matching can match "paid" inside "unpaid". Inspect the complete source before relying on payment status or amounts.

IDs are exact. Matching uses a case-sensitive substring after Unicode NFC normalization and whitespace folding. Matches that split consecutive digits are rejected, so "4 dni" fails against "14 dni". Separators can still mislead, e.g. "5 kg" inside "1,5 kg". A quote can omit a negation or distort context. Review full passages manually. This does not verify claims, paraphrases, completeness, access rights or document authenticity.

## Contributing

Reproduce the issue with synthetic inputs, expected and actual output and Python version. Include a regression test with changes. Never attach real documents or credentials.
