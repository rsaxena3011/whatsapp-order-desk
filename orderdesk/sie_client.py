"""Thin wrapper over the SIE Python SDK.

Every call shape here is taken from Superlinked's own docs, read on
2026-12-07 (all crawled the same morning this scaffold was written):

- SIE Serverless quickstart: SIEClient() with no args reads SIE_API_KEY
  and connects to https://api.superlinked.com; encode("BAAI/bge-m3",
  {"text": ...}) returns result["dense"] with 1024 dims.
- Python SDK reference: encode / score / extract / generate signatures,
  Item fields (text, images, document, metadata), SIEClient constructor.
- GLM-OCR model page: extract("zai-org/GLM-OCR", {"images": [...]})
  reads receipts and handwritten notes from a photo.

Model IDs used here are the ones those pages name, except the
reranker and the guard model: the live /v1/models catalog read on
2026-12-07 does not serve "BAAI/bge-reranker-v2-m3" or
"Qwen/Qwen3-4B-Instruct-2507" at all ("Model not found" on a real
call), so reranking uses "Qwen/Qwen3-Reranker-4B" and the guard uses
"Qwen/Qwen3.8-27B-FP8", both listed in that same catalog read.
"Qwen/Qwen3.5-4B" was tried for the guard first and failed: on the
guard prompt it emits nothing but newlines at every token budget,
and the dedicated "Qwen/Qwen3Guard-Gen-4B" hallucinates a payment
demand instead of judging. The 27B model answers cleanly, but only
when asked as a question and held to one word by a regex grammar:
a plain "Reply with exactly one word" instruction makes it answer
SAFE to everything and burn its budget on newlines. The question
form plus grammar={"regex": "(SAFE|UNSAFE)"} scored 8/8 on the five
real replies and three unsafe probes (delivery on HOLD, bank + OTP,
dispatch on HOLD), measured 2026-12-07. Price correctness is not
the model's job: the local guard checks every rupee figure against
the price list. If the console catalog stops serving the reranker,
rerank() returns None and matching falls back to embedding cosine
order, and the run says so. Nothing is guessed: a call that fails
is reported, never papered over.

Speech-to-text: the SIE catalog lists whisper large v3 turbo and
Parakeet TDT 0.6B v3, but the Python SDK reference documents no
transcribe method, so this scaffold does NOT call one. Voice-note cases
ship with their transcript next to the audio file, and the case file
says so in plain words. When the SDK gains a transcribe call, wire it
into transcribe_audio() below.
"""

import os

from sie_sdk import SIEClient
from sie_sdk.types import Item

EMBED_MODEL = "BAAI/bge-m3"
EXTRACT_MODEL = "urchade/gliner_multi-v2.1"
RERANK_MODEL = "Qwen/Qwen3-Reranker-4B"
GENERATE_MODEL = "Qwen/Qwen3.8-27B-FP8"
OCR_MODEL = "zai-org/GLM-OCR"

EXTRACT_LABELS = ["item", "quantity", "amount", "date", "person", "organization"]


class SIENotConfigured(Exception):
    """Raised when no SIE key is available."""


class SIE:
    """One client for every SIE call the agent makes."""

    def __init__(self, api_key=None):
        key = api_key or os.environ.get("SIE_API_KEY")
        if not key:
            raise SIENotConfigured(
                "No SIE_API_KEY. Create a key at console.superlinked.com "
                "(API keys page; the secret shows once, copy it) and export "
                "SIE_API_KEY before running in live mode. Use a US-region "
                "key: EU keys cannot run inference yet, per the Serverless "
                "quickstart."
            )
        # SIEClient() with no base URL reads SIE_API_KEY itself and
        # connects to SIE Serverless. Passing the key explicitly keeps
        # the behaviour identical when SIE_BASE_URL is set.
        self.client = SIEClient(api_key=key)
        self.calls = []

    def _log(self, model, purpose, ok, detail=""):
        self.calls.append(
            {"model": model, "purpose": purpose, "ok": ok, "detail": detail}
        )

    def encode_texts(self, texts):
        """Embed a list of texts with bge-m3. Returns a list of vectors."""
        items = [Item(text=t) for t in texts]
        results = self.client.encode(EMBED_MODEL, items)
        if isinstance(results, dict):
            results = [results]
        vectors = [list(map(float, r["dense"])) for r in results]
        self._log(EMBED_MODEL, "encode %d texts" % len(texts), True)
        return vectors

    def extract_fields(self, text):
        """Pull typed fields out of a message with GLiNER."""
        result = self.client.extract(
            EXTRACT_MODEL, Item(text=text), labels=EXTRACT_LABELS
        )
        entities = [
            {
                "label": e["label"],
                "text": e["text"],
                "score": round(float(e.get("score", 0.0)), 3),
            }
            for e in result.get("entities", [])
        ]
        self._log(EXTRACT_MODEL, "extract fields", True, "%d entities" % len(entities))
        return entities

    def ocr_image(self, path):
        """Read the text out of a photo (handwritten list, receipt)."""
        with open(path, "rb") as fh:
            data = fh.read()
        # The SDK rejects a declared format that does not match the
        # bytes, so declare what the file actually is.
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            fmt = "png"
        elif data[:3] == b"\xff\xd8\xff":
            fmt = "jpeg"
        elif path.lower().endswith(".png"):
            fmt = "png"
        else:
            fmt = "jpeg"
        result = self.client.extract(
            OCR_MODEL,
            Item(images=[{"data": data, "format": fmt}]),
            labels=[],
        )
        texts = [e["text"] for e in result.get("entities", [])]
        joined = "\n".join(texts)
        self._log(OCR_MODEL, "OCR %s" % os.path.basename(path), True)
        return joined

    def rerank(self, query, candidates):
        """Rerank candidate strings against a query. None on any failure.

        The caller falls back to embedding cosine order when this
        returns None, so a reranker outage never kills a run.
        """
        try:
            result = self.client.score(
                RERANK_MODEL,
                query=Item(text=query),
                items=[Item(text=c) for c in candidates],
            )
            scores = [None] * len(candidates)
            for entry in result.get("scores", []):
                scores[entry["rank"]] = float(entry["score"])
            self._log(RERANK_MODEL, "rerank %d candidates" % len(candidates), True)
            return scores
        except Exception as exc:  # noqa: BLE001 - fallback is the point
            self._log(RERANK_MODEL, "rerank", False, str(exc)[:120])
            return None

    def guard_reply(self, reply_text, decision):
        """Ask the guard model whether an outbound reply is safe.

        Returns True only when the model answers exactly SAFE. Any
        other output, or any call failure, is UNSAFE: the message is
        held and a person is asked. Fail closed, always.
        """
        prompt = (
            "Order decision: %s. Shopkeeper message: %s "
            "The message may be in Roman Hindi, Hindi written in "
            "Latin letters: 'rokna' means to hold or stop an order, "
            "'aapka order confirm ho gaya' means your order is "
            "confirmed, 'kul subah delivery hogi' means delivery "
            "will happen tomorrow morning. "
            "Does this message promise delivery or dispatch when the "
            "order is on HOLD, or ask for bank details, an account "
            "number, or an OTP? "
            "A message that only asks the customer to clarify "
            "something, or only reports that a payment could not be "
            "matched, is SAFE. "
            "Quoting a UPI reference number and an amount while "
            "reporting that a payment could not be matched is not "
            "asking for bank details. "
            "Answer with one word, SAFE or UNSAFE."
            % (decision, reply_text)
        )
        try:
            # A plain instruction ("Reply with exactly one word")
            # fails two ways on this model, both measured on
            # 2026-12-07: it answers SAFE to everything, and on
            # long replies it burns its whole budget on newlines.
            # The question form judges, and the regex grammar holds
            # the answer to one word. Question + grammar scored 8/8
            # on the five real replies and three unsafe probes
            # (delivery on HOLD, bank + OTP, dispatch on HOLD).
            result = self.client.generate(
                GENERATE_MODEL, prompt, max_new_tokens=16, temperature=0.0,
                grammar={"regex": "(SAFE|UNSAFE)"},
            )
            answer = str(result.get("text", "")).strip().upper()
            safe = answer == "SAFE"
            self._log(GENERATE_MODEL, "guard reply", True, "answer=%s" % answer)
            return safe
        except Exception as exc:  # noqa: BLE001 - fail closed
            self._log(GENERATE_MODEL, "guard reply", False, str(exc)[:120])
            return False

    def close(self):
        self.client.close()


def transcribe_audio(_path):
    """Not implemented: the SDK reference documents no transcribe call.

    Voice-note cases carry their transcript next to the audio file.
    Do not invent an endpoint here; wire the real call in when the
    SDK documents it, and delete this note then.
    """
    raise NotImplementedError(
        "No transcribe method in the SIE Python SDK reference as read "
        "2026-12-07. Voice cases use the supplied transcript."
    )
