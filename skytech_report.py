"""Offline batch summary. Only verifier-generated fields reach this module."""
from collections import Counter
from html import escape
import os
from shutil import copyfileobj
from tempfile import NamedTemporaryFile, TemporaryFile

GROUPS = {
    "match": ("matched", "Literal match"),
    "review_context": ("review", "Check context"),
    "review_negation": ("review", "Check negation"),
    "missing_quote": ("missing", "No valid match"),
    "unknown_source": ("input", "Unknown source"),
    "invalid_row": ("input", "Invalid row"),
}
FILTERS = {"all": "All lines", "matched": "Matched", "review": "Review",
           "missing": "Unmatched", "input": "Input issues"}
FLAGS = ("document_guard", "strict_units", "accounting", "review_context",
         "strict_numbers", "whole_words", "check_negation", "typography", "review_conditions")
HEAD = """<!doctype html>
<html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>Quote audit · SKYTECH</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f3f6fb;color:#142744;font:16px/1.5 system-ui,sans-serif}
main{width:min(1020px,94%);margin:32px auto}header{background:linear-gradient(115deg,#101d39,#153873);
border-radius:20px;padding:clamp(20px,4vw,40px);color:white}
.brand{font-size:13px;font-weight:750;letter-spacing:2px;color:#8ce4ff}
h1{font-size:clamp(30px,5vw,46px);margin:14px 0 0;letter-spacing:-1px}
p{margin:6px 0 16px}.profile{font-size:14px;color:#cee2ff}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:20px 0}
label{background:white;border:1px solid #c5d2e4;flex:1 1 124px;padding:12px 16px;border-radius:12px;
cursor:pointer;position:relative;font-size:14px;font-weight:600}
label b{display:block;font:700 26px/1.2 system-ui}
input{position:absolute;right:10px;top:10px;accent-color:#1153ba}
label:focus-within{outline:3px solid #0754d3;outline-offset:2px}
label:has(:checked){background:#e2eeff;border-color:#125bc7;color:#103e89}
section{background:white;padding:0 20px;border-radius:14px;border:1px solid #dfe6f2}
article{display:grid;grid-template-columns:80px 165px 1fr;gap:12px;padding:16px 0;align-items:start;
break-inside:avoid}article+article{border-top:1px solid #e3eaf3}
strong{font-variant-numeric:tabular-nums}span{font-size:14px;font-weight:650;padding:4px 10px;
border-radius:7px;justify-self:start;background:#e8eef8;color:#284473}
.matched span{background:#d7f6ec;color:#075b49}.review span{background:#fff0cd;color:#794607}
.missing span{background:#ffe5ec;color:#932345}code{font-size:13px;color:#465977}
footer{padding:18px 0;font-size:14px;color:#435773}
@media screen{
main:has(#matched:checked) article:not(.matched),main:has(#review:checked) article:not(.review),
main:has(#missing:checked) article:not(.missing),main:has(#input:checked) article:not(.input){display:none}
}
@media(max-width:660px){article{grid-template-columns:70px 1fr}article div{grid-column:1/-1}}
@media print{body,header{background:white;color:black}header{padding:0}.brand,.profile{color:black}
input{display:none}label:has(:checked){background:white;color:black;border-color:#aaa}main{width:100%;margin:0}}
</style><main><header><div class="brand">SKYTECH &nbsp; / &nbsp; AI RELIABILITY</div>
<h1>Quote audit</h1>
<p>Check the original claim before using a citation. A literal match alone cannot establish meaning.</p>
"""


class Report:
    def __init__(self, args):
        self.target = args.html_report
        if self.target.suffix.lower() != ".html" or os.path.lexists(self.target):
            raise ValueError("new HTML path required")
        self.profile = " · ".join(key.replace("_", " ").title() for key in FLAGS
                                  if getattr(args, key)) or "Default"
        self.counts = Counter()

    def __enter__(self):
        self.rows = TemporaryFile(mode="w+", encoding="utf-8")
        return self

    def __exit__(self, *exc):
        self.rows.close()

    def add(self, line, status, reason, explanation):
        group, label = GROUPS[status]
        self.counts[group] += 1
        self.counts["all"] += 1
        self.rows.write(f'<article class="{group}"><strong>#{line:d}</strong>'
                        f'<span>{label}</span><div>{escape(explanation)}<br>'
                        f'<code>{escape(reason)}</code></div></article>\n')

    def save(self):
        # Link only a closed, complete file. Never replace an existing destination.
        out = NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.target.parent,
                                 delete=False, suffix=".tmp")
        try:
            with out:
                out.write(HEAD)
                out.write(f'<div class="profile">Checks · {self.profile}</div></header>'
                          '<nav aria-label="Filter by outcome">')
                for group, label in FILTERS.items():
                    state = "checked" if group == "all" else ("disabled" if not self.counts[group] else "")
                    out.write(f'<label><input type="radio" name="filter" id="{group}" {state}>'
                              f'<b>{self.counts[group]}</b>{label}</label>')
                out.write('</nav><section aria-label="Results by input line">')
                self.rows.seek(0)
                copyfileobj(self.rows, out)
                out.write('</section><footer>Numbers refer to physical lines in the quotes file. '
                          'Print includes all results. Source text and IDs are omitted.</footer></main></html>')
            os.link(out.name, self.target)
        finally:
            os.unlink(out.name)
