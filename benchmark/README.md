# How often does a misleading excerpt pass?

See also the [separate bilingual conditions benchmark](SCOPE.md) with version comparison and optional memory measurement.

Run from the checkout with Python 3.10+ and no external dependencies.

    python benchmark/run.py
    python benchmark/run.py --timing
    python -m unittest test_benchmark

The first command prints JSON with a SHA-256 per input file, each outcome matrix and the status and reason for every ID. The tests compare the snapshot to a fresh run and check all 108 decisions against the command line. The opt-in timer measures five batches of 20 independent calls to diagnose on the same numeric text, with a late literal match. It excludes process startup, file parsing and batch cache reuse. Compare medians on the same host only.

## Reading the results

The [main set](cases.psv) has 24 Polish and English examples. The [control set](control.psv) has 12 different examples. Both are original synthetic data under the repository [MIT license](../LICENSE). The same author designed both sets with knowledge of the rules, assigned labels before execution and kept the classifier fixed. This is a public regression exercise. Independent validation requires fresh examples and separate reviewers.

Each UTF-8 line after the header has five pipe-separated fields. The verifier sees only source and quote. The author labels describe whether the excerpt preserves essential information (accept), distorts or invents it (reject), or needs human context (review). The JSON matrix uses those labels as rows. Columns count literal matches, blocked excerpts (missing_quote) and referrals (review_negation or review_context).

| Set and profile | Misleading passed / reject | Valid blocked / accept | Valid referred / accept | Review cases referred / review |
|---|---:|---:|---:|---:|
| Main · literal | 7/8 | 0/10 | 0/10 | 0/6 |
| Main · document | 0/8 | 0/10 | 0/10 | 0/6 |
| Main · context | 0/8 | 0/10 | 0/10 | 4/6 |
| Control · literal | 3/4 | 0/4 | 0/4 | 0/4 |
| Control · document | 1/4 | 0/4 | 0/4 | 0/4 |
| Control · context | 1/4 | 0/4 | 2/4 | 2/4 |

A referral stops the GitHub check but leaves the decision to a person. In the main document profile six misleading quotes are blocked and two referred. See [all decisions](results.json).

**Inspect C11 first.** The phrase “immediate access” occurs after “ruled out”. All profiles find the words and miss the exclusion. In C10, context mode mistakes a draft horse for a provisional document. In C07 the second amount in a list causes an unnecessary referral. These illustrate why the output cannot certify a claim.

For an update, preserve the previous snapshot, review each changed ID and explain any relabeling. Never infer production accuracy or model hallucination rates from this small selected sample.
