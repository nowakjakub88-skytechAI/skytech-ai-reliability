"""Exercise one installed SDK without contacting a model or retrieval service."""
from hashlib import sha256
import sys
from skytech_adapters import snapshot
from skytech_rag import audit_answer

framework = sys.argv[1]
key = "store-v2-paragraph-4"
original = "Standard delivery costs 9 EUR."
trusted = {key: sha256(original.encode("utf-8")).hexdigest()}
if framework == "langchain":
    from langchain_core.documents import Document
    doc = Document(id=key, page_content=original, metadata={"title": "Shipping"})
elif framework == "llamaindex":
    from llama_index.core.schema import NodeWithScore, TextNode
    doc = NodeWithScore(node=TextNode(id_=key, text=original), score=0.8)
elif framework == "haystack":
    from haystack import Document
    doc = Document(id=key, content=original)
else:
    raise ValueError("Unknown framework")

chunks = snapshot([doc], framework=framework, trusted=trusted)
if chunks != [{"id": key, "text": original}]:
    raise RuntimeError("Unexpected passage")
plan = [{"id": "price", "allowed": [key]}]
for quote, decision in [("9 EUR", "manual_review"), ("19 EUR", "hold")]:
    result = audit_answer(chunks, plan, [{"claim": "price", "source": key, "quote": quote}])
    if result["decision"] != decision:
        raise RuntimeError("Unexpected decision")
    print(framework, decision)
