# C253 filing checklist - Infer-a-Thon, Track 1 (last day: Dec 7, 2026)

## Deadline

Build phase ends **Dec 7, 2026, 11:59 PM** (Geek Space portal
schedule, read 2026-12-07; the portal does not state a timezone and
the problem-statements doc gives no time of day. The Luma event was
listed in GMT+5:30, so treat 23:59 IST as the close and file well
before it). Submissions stay editable until then; reviewing starts
after. Mentoring Dec 12, finalists Dec 14-15, finals Dec 20.

## Submission portal

https://spaces.geekroom.co.in/hackathons/infer-a-thon-superlinked
(sign in to Geek Space, submit the entry form, one submission per
account). The form fields were NOT enumerated yet: open the form and
list every field before filling, per the campaign rule. The usual
needs are: team name, track, public repo URL, demo video URL, short
description.

## What is ready (this scaffold)

- `build/whatsapp-order-desk/` - the full agent: 5 demo cases, SIE
  wiring on verified SDK calls, README in the required format
  (starts Workflow / Input / Action / Proof, carries the republish
  permission line), demo video script.
- Dry-run verified 2026-12-07: 5/5 PASS (rules, guard, replies,
  ledger JSON).
- **Live run verified 2026-12-07 evening: 5/5 PASS** (`python -m
  orderdesk.run --mode live`, exit 0). Case totals: 1400, 5030,
  ASK on Cheeni, HOLD 41700, ASK on the UPI flag. Results in `out/`.
  The key is boss's own, pasted into the secure connector himself.
- Model IDs corrected against the live /v1/models catalog the same
  evening: reranker is `Qwen/Qwen3-Reranker-4B`, guard is
  `Qwen/Qwen3.8-27B-FP8` (the SDK docs' names are not served).
  Matching uses the size hint next to each phrase and accepts on
  either a decisive rerank or decisive embeddings; the guard is
  asked as a question and held to one word by a regex grammar.
  Three real bugs fixed to get there: cosine norm, OCR format,
  quantity counting.

## Still owed, in order

1. **SIE API key (boss).** Create a new key on the PC console at
   console.superlinked.com (API keys page; the secret shows once,
   copy it then) OR copy the original default key from the still-open
   laptop console tab before shutdown. The default key value was
   never written to disk. US-region key. Then export SIE_API_KEY.
2. **Smoke test.** `SIE_API_KEY=... .venv/bin/python scripts/smoke_test.py`
   - every primitive (encode, extract, score, generate, OCR) must
   PASS. A new key can 503 for the first seconds; wait and retry.
3. **Live run.** `.venv/bin/python -m orderdesk.run --mode live`
   - 5/5 PASS expected. If a case FAILS, read its verdict: the
   ground truth comparison says exactly which step disagreed.
4. **Demo video (boss).** Record per DEMO_VIDEO_SCRIPT_2026-12-07.md.
   Use a real handwritten-list photo for case 3. Upload (YouTube,
   unlisted or public per the form's ask).
5. **Push to the repo.** Copy `build/whatsapp-order-desk/*` into
   https://github.com/rsaxena3011/whatsapp-order-desk (public, Apache
   2.0 LICENSE already there). The README in this scaffold becomes
   the repo README. Do not commit any key.
6. **File.** Submit on the portal with the repo URL + demo video URL.
   Boss's word needed before filing: preparation only until then.

## Risks, stated plainly

- The live SIE calls are unverified until step 2 runs. The SDK call
  shapes are verified against the installed sie-sdk 0.11.6 and the
  official docs, but no call has ever hit the network from this
  project. If the reranker model is not served on Serverless, the
  code falls back to cosine order and says so; the demo still runs.
- The voice-note case runs from its transcript: the SDK reference
  documents no transcribe method. The README says so. If judges ask,
  that is the answer.
- The form fields are unknown until someone opens the form. Do not
  leave that to the last hour.
