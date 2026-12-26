"""Copy final text passages from trusted retriever objects, without SDK imports."""
from hashlib import sha256
import re

from skytech_rag import _identifier


def snapshot(documents, *, framework, trusted):
    """Match the exact set of retrieved IDs and UTF-8 digests to an application manifest."""
    if framework not in ("langchain", "llamaindex", "haystack"):
        raise ValueError("Unsupported framework")
    if not isinstance(trusted, dict) or not trusted:
        raise ValueError("Expected a nonempty passage manifest")
    expected = {}
    for key, digest in trusted.items():
        if not isinstance(digest, str) or not re.fullmatch("[a-f0-9]{64}", digest):
            raise ValueError("Expected lowercase SHA-256")
        expected[_identifier(key)] = digest

    chunks = []
    for doc in documents:
        if framework == "llamaindex":
            node = getattr(doc, "node", doc)
            key, text = getattr(node, "node_id", None), getattr(node, "text", None)
        else:
            field = "page_content" if framework == "langchain" else "content"
            key, text = getattr(doc, "id", None), getattr(doc, field, None)
        digest = expected.pop(_identifier(key), None)
        if digest is None:
            raise ValueError("Unexpected or duplicate passage ID")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Expected a text passage")
        if sha256(text.encode("utf-8")).hexdigest() != digest:
            raise ValueError("Passage differs from trusted revision")
        chunks.append({"id": key, "text": text})
    if expected:
        raise ValueError("Missing required passages")
    return chunks
