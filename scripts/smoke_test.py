"""Smoke test: one real call per SIE primitive the agent uses.

Needs SIE_API_KEY. Each call prints PASS or FAIL with the detail.
Exit code is 0 only when every attempted call passes. A new key can
answer 503 KEY_STATE_UNAVAILABLE for the first seconds; wait a few
seconds and run it again (per the Serverless quickstart).

Usage: SIE_API_KEY=... .venv/bin/python scripts/smoke_test.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orderdesk.sie_client import (  # noqa: E402
    EMBED_MODEL,
    EXTRACT_LABELS,
    EXTRACT_MODEL,
    GENERATE_MODEL,
    OCR_MODEL,
    RERANK_MODEL,
    SIE,
    SIENotConfigured,
)
from sie_sdk.types import Item  # noqa: E402


def check(name, fn):
    try:
        detail = fn()
        print("PASS %s: %s" % (name, detail))
        return True
    except Exception as exc:  # noqa: BLE001 - report, do not crash
        print("FAIL %s: %s" % (name, exc))
        return False


def main():
    try:
        sie = SIE()
    except SIENotConfigured as exc:
        print("ERROR: %s" % exc)
        return 2
    ok = True
    base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def encode_check():
        result = sie.client.encode(EMBED_MODEL, Item(text="Hello from SIE"))
        dims = len(result["dense"])
        assert dims == 1024, "expected 1024 dims, got %d" % dims
        return "1024 dims"

    ok &= check("encode %s" % EMBED_MODEL, encode_check)

    def extract_check():
        result = sie.client.extract(
            EXTRACT_MODEL,
            Item(text="Tim Cook is the CEO of Apple."),
            labels=EXTRACT_LABELS,
        )
        entities = result.get("entities", [])
        assert any(e["text"] == "Tim Cook" for e in entities), entities
        return "%d entities, Tim Cook found" % len(entities)

    ok &= check("extract %s" % EXTRACT_MODEL, extract_check)

    def score_check():
        result = sie.client.score(
            RERANK_MODEL,
            query=Item(text="What is machine learning?"),
            items=[
                Item(text="Machine learning uses algorithms to learn from data."),
                Item(text="The weather is sunny today."),
            ],
        )
        scores = result.get("scores", [])
        assert len(scores) == 2, scores
        assert scores[0]["rank"] == 0, scores
        return "rank 0 is the ML sentence"

    ok &= check("score %s" % RERANK_MODEL, score_check)

    def generate_check():
        result = sie.client.generate(
            GENERATE_MODEL,
            "Reply with a single word: the capital of France.",
            max_new_tokens=16,
            temperature=0.0,
        )
        text = str(result.get("text", "")).strip()
        assert text, "empty generation"
        return "answer=%r" % text

    ok &= check("generate %s" % GENERATE_MODEL, generate_check)

    photo = os.path.join(base, "data", "handwritten_list.png")
    if os.path.exists(photo):
        def ocr_check():
            with open(photo, "rb") as fh:
                data = fh.read()
            result = sie.client.extract(
                OCR_MODEL,
                Item(images=[{"data": data, "format": "png"}]),
                labels=[],
            )
            texts = [e["text"] for e in result.get("entities", [])]
            joined = " ".join(texts)
            assert "Maggi" in joined, joined
            return "read: %r" % joined[:120]

        ok &= check("extract %s (OCR)" % OCR_MODEL, ocr_check)
    else:
        print("SKIP OCR: run scripts/make_sample_photo.py first")

    sie.close()
    print("smoke test: %s" % ("ALL PASS" if ok else "FAILURES PRESENT"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
