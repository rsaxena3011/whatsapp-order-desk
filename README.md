Workflow: WhatsApp order desk for kirana stores — orders arrive as text, voice notes, and photos of handwritten slips; the agent transcribes, extracts typed order records in Hindi and English, matches items with confidence scores, and holds every money commit for a human approver.
Input: WhatsApp messages (text, voice notes, photos of handwritten order slips) in Hindi and English.
Action: Typed order records with confidence-scored item matching; money commits wait for a human.
Proof: End-to-end demo video plus a Superlinked call log (encode / score / extract) on real order messages; see demo/ once the build lands.

Superlinked has permission to republish this project as an example.

# WhatsApp Order Desk — Infer-a-thon Track 1

A WhatsApp order desk for small Indian shops (kiranas). Customers order the way they already do — a text, a voice note, a photo of a handwritten slip — and the shop gets a clean typed order record in Hindi or English, with every item matched at a confidence score. Money never moves without a human saying yes.

## Status

Build in progress, Dec 5–6 2026. Submission due Dec 7 2026 (Infer-a-thon, Superlinked).

## Stack

- Superlinked (SIE) — encode / score / extract for item matching and record extraction. Integration is real code, not a mention: see `src/sie/`.
- Python + FastAPI backend; WhatsApp via the WhatsApp Business API (test number in dev).
- Apache 2.0 licence.

## Layout (planned)

- `src/` — order intake, transcription, extraction, matching, approval queue.
- `demo/` — demo video + SIE call log.
- `docs/` — design notes.
