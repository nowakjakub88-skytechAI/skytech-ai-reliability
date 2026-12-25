# rag-quote-check

Check whether a quotation from a retrieval-augmented generation (RAG) pipeline occurs in the document it cites. Offline Python CLI with no dependencies, API calls or model downloads.

## Try it with Python 3.10+

    python check.py sources.json demo.jsonl
    python -m unittest -v

On Windows you can use py instead of python. The demo deliberately exits 1. Its four synthetic records show a match, a changed deadline, an unknown document and text attributed to the wrong document.

## Use your own data

Export a trusted snapshot independently of the model. Use UTF-8 JSON mapping unique, versioned document IDs to extracted text. Export one JSON object per line from the pipeline with string fields "source" and "quote". See the two sample files. Keep private data outside the repository.

The CLI emits one JSON result per nonblank line on stdout and counts on stderr. No source text is printed. Exit 0 means every quote matched, 1 means at least one row failed, 2 means the input could not be processed. Discard partial output on exit 2. Compare results across pipeline versions with the same snapshot.

## Limits

IDs are exact. Matching uses a case-sensitive substring after Unicode NFC normalization and whitespace folding. Matches that split consecutive digits are rejected, so "4 dni" fails against "14 dni". Separators can still mislead, e.g. "5 kg" inside "1,5 kg". A quote can omit a negation or distort context. Review full passages manually. This does not verify claims, paraphrases, completeness, access rights or document authenticity.

## Contributing

Reproduce the issue with synthetic inputs, expected and actual output and Python version. Include a regression test with changes. Never attach real documents or credentials. A useful next improvement is optional number-boundary checking across decimal and date formats.
