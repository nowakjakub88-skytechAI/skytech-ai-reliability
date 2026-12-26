"""Offline RAG evidence checks. Only the application supplies the evidence plan."""
from skytech_quote_check import clean, diagnose, typography_hint


def _identifier(value):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError("Expected a nonblank ID without surrounding whitespace")
    return value


def _index(records, fields):
    if not isinstance(records, (list, tuple)) or not records:
        raise ValueError("Expected a nonempty record list")
    result = {}
    for record in records:
        if not isinstance(record, dict) or set(record) != fields:
            raise ValueError("Invalid trusted record")
        key = _identifier(record["id"])
        if key in result:
            raise ValueError("Duplicate trusted ID")
        result[key] = record
    return result


def audit_answer(chunks, plan, citations, *, profile="document", typography=False, unicode_hints=False,
                 review_conditions=False):
    """Check all submitted citations and coverage of application-defined claim slots.

    Return positions, statuses and reasons only. Invalid trusted configuration raises
    ValueError. Any hold or exception must stop downstream use of this answer.
    """
    if profile not in ("literal", "document", "context") or any(
            type(x) is not bool for x in (typography, unicode_hints, review_conditions)):
        raise ValueError("Invalid audit options")
    docs = {key: clean(record["text"]) for key, record in
            _index(chunks, {"id", "text"}).items()}
    slots = _index(plan, {"id", "allowed"})
    allowed = {}
    for key, record in slots.items():
        ids = record["allowed"]
        if not isinstance(ids, (list, tuple)) or not ids:
            raise ValueError("Every claim needs allowed sources")
        valid = {_identifier(item) for item in ids}
        if len(valid) != len(ids) or not valid.issubset(docs):
            raise ValueError("Duplicate or unknown source in plan")
        allowed[key] = valid

    if not isinstance(citations, (list, tuple)):
        raise ValueError("Expected a list of citations")
    guarded = profile != "literal"
    findings, covered = [], set()
    for position, row in enumerate(citations, 1):
        try:
            if not isinstance(row, dict) or set(row) != {"claim", "source", "quote"}:
                raise ValueError()
            slot = _identifier(row["claim"])
            key = _identifier(row["source"])
            quote = clean(row["quote"])
        except ValueError:
            status = reason = "invalid_row"
        else:
            if slot not in slots:
                status = reason = "unknown_claim"
            elif key not in docs:
                status = reason = "unknown_source"
            elif key not in allowed[slot]:
                status = reason = "out_of_scope"
            else:
                status, reason = diagnose(docs[key], quote, document_guard=guarded,
                                          strict_units=guarded, accounting=guarded,
                                          review_context=profile == "context",
                                          review_conditions=review_conditions)
                if status == "match":
                    covered.add(slot)
                elif reason == "text_absent" and (typography or unicode_hints):
                    reason = typography_hint(docs[key], quote, legacy=not unicode_hints)
        findings.append(dict(position=position, status=status, reason=reason))

    missing = [i for i, key in enumerate(slots, 1) if key not in covered]
    hold = bool(missing) or any(row["status"] != "match" for row in findings)
    return dict(decision="hold" if hold else "manual_review",
                uncovered_positions=missing, findings=findings)
