"""Run after installation, or use python -m examples.rag_demo in the checkout."""
from skytech_rag import audit_answer

# Retrieved by the application. Keep version and passage in each stable ID.
chunks = [
    {"id": "delivery-v2-local", "text": "Local delivery costs 9 EUR."},
    {"id": "delivery-v2-abroad", "text": "International delivery costs 23 EUR."},
]
plan = [{"id": "international-price", "allowed": ["delivery-v2-abroad"]}]
for source, quote in [("delivery-v2-local", "9 EUR"), ("delivery-v2-abroad", "23 EUR")]:
    citations = [{"claim": "international-price", "source": source, "quote": quote}]
    print(audit_answer(chunks, plan, citations))
