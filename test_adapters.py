from hashlib import sha256
from types import SimpleNamespace as Record
import unittest

from skytech_adapters import snapshot
from skytech_rag import audit_answer

TEXT = "Wysyłka gratis jeśli kupisz zestaw."
KEY = "shop-v3-p2"
MANIFEST = {KEY: sha256(TEXT.encode()).hexdigest()}


class AdapterTests(unittest.TestCase):
    def test_text_only(self):
        node = Record(node_id=KEY, text=TEXT, metadata={"text": "wrong"})
        for framework, doc in [
            ("langchain", Record(id=KEY, page_content=TEXT)),
            ("haystack", Record(id=KEY, content=TEXT)),
            ("llamaindex", node),
            ("llamaindex", Record(node=node, score=1)),
        ]:
            with self.subTest(framework=framework):
                result = snapshot(iter([doc]), framework=framework, trusted=MANIFEST)
                self.assertEqual(result, [{"id": KEY, "text": TEXT}])
                audit = audit_answer(result, [dict(id="fee", allowed=[KEY])],
                                     [dict(claim="fee", source=KEY, quote="Wysyłka gratis")],
                                     review_conditions=True)
                self.assertEqual(audit["decision"], "hold")

    def test_no_fallback(self):
        valid = Record(id=KEY, content=TEXT)
        for docs in ([], [valid, valid], [Record(content=TEXT)], [Record(id=KEY, content=None)],
                     [Record(id=KEY, content=TEXT + " ")], [Record(id="old", content=TEXT)],
                     [Record(id=KEY, content=b"blob")]):
            with self.assertRaises(ValueError):
                snapshot(docs, framework="haystack", trusted=MANIFEST)

    def test_config(self):
        for framework, manifest in [("other", MANIFEST), ("haystack", {}),
                                    ("langchain", {KEY: "bad"})]:
            with self.assertRaises(ValueError):
                snapshot([], framework=framework, trusted=manifest)

    def test_copy_and_order(self):
        a = Record(id=KEY, page_content=TEXT)
        b = Record(id="second", page_content=TEXT)
        chunks = snapshot([b, a], framework="langchain", trusted={**MANIFEST, "second": MANIFEST[KEY]})
        a.page_content = "changed"
        self.assertEqual(chunks, [{"id": "second", "text": TEXT}, {"id": KEY, "text": TEXT}])
