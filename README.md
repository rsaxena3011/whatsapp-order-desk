Workflow: A wholesaler's customer sends an order on WhatsApp (text, voice note or a photo of a handwritten list) or a UPI payment export. The agent reads it, matches every line to the price list, checks stock and credit, and replies in the customer's language. Anything that would move money waits for a person.
Input: WhatsApp text, voice note transcript, photo of a handwritten list, UPI/bank export CSV. English and Roman Hindi.
Action: Extract line items, match messy names to the catalogue with confidence, apply stock and credit rules, guard-check the reply, and write a ledger entry as structured JSON. Ask instead of guessing; hold instead of breaking a rule.
Proof: Five demo cases run end to end with `python -m orderdesk.run` (dry-run passes 5/5 without a key; live mode calls SIE for real). The demo video shows each case and the SIE calls behind it.

Superlinked has permission to republish this project as an example.

# WhatsApp Order Desk

A Track 1 agent for the Infer-a-Thon (Superlinked x Geek Room, Dec 2026):
what comes in over WhatsApp, phone and paper, in mixed languages,
becomes a finished transaction, with a person approving anything that
commits money.

The shop is Sharma Traders, a wholesaler in Andheri West, Mumbai.
Customers are kirana stores who order the way they always have: a
WhatsApp text, a voice note in Hindi, a photo of a handwritten list.
The agent reads all three, plus UPI payment exports, and turns them
into ledger entries.

## How it works

1. **Ingest.** Text is used as-is. A photo goes through SIE OCR
   (`zai-org/GLM-OCR`). A voice note ships with its transcript (see
   the note below). A UPI export is parsed as CSV.
2. **Extract.** GLiNER (`urchade/gliner_multi-v2.1`) pulls items,
   quantities, amounts and dates out of the message.
3. **Match.** Every catalogue item is embedded once with
   `BAAI/bge-m3`; the extracted phrase is embedded the same way, and
   cosine similarity ranks the catalogue. The query is the phrase
   plus the size hint next to it in the message ("sugar 5 kg",
   "Maggi 12-pack"), because the phrase alone cannot tell two sizes
   apart. A cross-encoder (`Qwen/Qwen3-Reranker-4B`) reranks the
   top 3. A match needs either signal decisive: reranker top 0.90
   with a 0.30 margin, or embeddings top 0.65 with a 0.05 margin.
   If the top two are the same product in different sizes and the
   query has no unit word, the agent asks: a bare number cannot tell
   count from size. Phrases that are only unit words, or that match
   nothing at all, are dropped as not order lines, never held
   against the order. The count comes from the number next to the
   phrase that is not the item's own size number, so "2 boxes Maggi
   12-pack" counts 2 and "Maggi 12 box - 5" counts 5.
4. **Decide.** Stock and credit rules run on the matched lines.
   CONFIRM, ASK or HOLD. Nothing is committed unless the decision
   is CONFIRM.
5. **Guard.** Every outbound reply passes a local rule check and,
   in live mode, a guard model (`Qwen/Qwen3.8-27B-FP8`) that
   must answer exactly SAFE. Anything else holds the message.
   Fail closed, always.
6. **Reply + ledger.** The reply is a template in the customer's
   language (English or Roman Hindi). The ledger entry is structured
   JSON next to it.

## SIE models used, and where

| Model | Used for | Where in the code |
| --- | --- | --- |
| `BAAI/bge-m3` | Embed item phrases and catalogue names for matching; embed UPI narrations for invoice matching | `sie_client.encode_texts` |
| `urchade/gliner_multi-v2.1` | Extract items, quantities, amounts, dates from messages | `sie_client.extract_fields` |
| `zai-org/GLM-OCR` | Read the handwritten list photo | `sie_client.ocr_image` |
| `Qwen/Qwen3-Reranker-4B` | Rerank the top 3 catalogue candidates | `sie_client.rerank` (falls back to cosine order if unavailable) |
| `Qwen/Qwen3.8-27B-FP8` | Guard-check every outbound reply (must answer SAFE) | `sie_client.guard_reply` |

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Needs Python 3.12 or newer. Get a key at console.superlinked.com
(API keys page; the secret shows once, copy it) and export it:

```bash
export SIE_API_KEY=<your key>
```

Use a US-region key: EU keys cannot run inference yet. A key created
seconds ago can answer 503 on its first call; wait a few seconds and
run again. First calls to a cold model can take a minute or more.

## Run

```bash
# No key needed: ground truth stands in for the SIE calls.
.venv/bin/python -m orderdesk.run --mode dry-run

# Real SIE calls. Needs SIE_API_KEY.
.venv/bin/python -m orderdesk.run --mode live

# One case only.
.venv/bin/python -m orderdesk.run --mode live --case case-02-voice-hi

# Check every SIE primitive before the demo.
.venv/bin/python scripts/smoke_test.py
```

Ledger JSON for each case lands in `out/<case-id>.json`.

## The five demo cases

| Case | Format | Language | What it proves |
| --- | --- | --- | --- |
| case-01-text-en | WhatsApp text | English | Clean order confirms, ledger entry written |
| case-02-voice-hi | Voice note | Roman Hindi | "Maggi 12 wala box" matches the catalogue with confidence |
| case-03-photo-hi | Photo, handwritten list | Roman Hindi | Unclear line ("Cheeni - 5", no unit) makes the agent ASK |
| case-04-text-en-hold | WhatsApp text | English | Over stock and over credit: HELD, nothing committed, reason given |
| case-05-upi-en | UPI export CSV | English | Payment matched to INV-1042; one payment with no invoice is flagged |

## Closest product, and what this handles that it does not

The closest product anywhere is **Khatabook**: a digital udhaar
ledger for Indian shopkeepers, with WhatsApp payment reminders and
UPI QR. It records credit and chases payment. It does not read an
order at all: it cannot take a mixed-language WhatsApp text, voice
note or photo of a handwritten list, match messy product names to a
price list with a confidence, apply stock and credit rules, and draft
the reply in the customer's language. That intake, matching and
decision step is what this agent is.

## Voice notes: an honest note

The SIE Python SDK reference, as read on 2026-12-07, documents no
transcribe method, so this scaffold calls none. Voice-note cases run
from the transcript supplied next to the audio. The catalog lists
speech-to-text models (whisper large v3 turbo, Parakeet TDT 0.6B v3);
when the SDK documents a transcribe call, wire it into
`sie_client.transcribe_audio()` and the voice case will use it.

## Licence

Apache 2.0 (see LICENSE in the repo root).
