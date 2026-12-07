# C253 demo video script - WhatsApp Order Desk (Track 1)

Record after the live run passes: SIE key in place, smoke test green,
`python -m orderdesk.run --mode live` showing 5/5 PASS. Target 90
seconds. Boss records; this is the shot list and the voiceover, not
a finished video.

## Opening (0-10s)

Shot: phone screen, WhatsApp chat with Ramesh Kirana Store. Three
messages arrive: a text order, a voice note, a photo of a handwritten
list.
Voiceover: "A wholesaler's whole day arrives on WhatsApp. Text, a
voice note in Hindi, a photo of a handwritten list. This agent turns
all of it into finished orders."

## Case 1 - clean text order (10-25s)

Shot: terminal, live run of case-01. The order lines appear, matched
items with confidence scores, total Rs 1400, decision CONFIRM.
Cut to the WhatsApp reply in the chat.
Voiceover: "An English text order. The agent matches every line to
the price list, checks stock and credit, and confirms in seconds.
The ledger entry is written as JSON."

## Case 2 - voice note, messy name (25-40s)

Shot: voice note playing, transcript on screen: "Bhaiya, Maggi 12
wala box 10 chahiye, aur chini 5 kilo."
Shot: terminal, case-02. "Maggi 12 wala box" matches Maggi Noodles
12-pack box, confidence shown. Total Rs 5030, CONFIRM.
Voiceover: "A Hindi voice note. Maggi 12 wala box is not in any
price list spelled that way. The agent matches it anyway, and
replies in Hindi."

## Case 3 - photo, the agent asks (40-55s)

Shot: the handwritten list photo. OCR text appears line by line.
Shot: terminal, case-03. Two lines match. The "Cheeni - 5" line has
no unit, so the agent asks instead of guessing.
Voiceover: "A photo of a handwritten list. Two lines are clear. The
third says Cheeni 5, with no unit. Five kilos, or five one-kilo
packs? The agent asks. It never guesses."

## Case 4 - the hold (55-70s)

Shot: terminal, case-04. 80 cartons of biscuits against 70 in stock,
total Rs 41700 against a Rs 15000 credit limit. Decision HOLD.
The reply explains both reasons.
Voiceover: "A big order that breaks two rules at once. Stock and
credit both fail, so the order is held and the customer is told why.
No money moves until a person decides."

## Case 5 - UPI reconciliation (70-82s)

Shot: the UPI export CSV. Two payments match invoices, one for
Rs 9999 has no invoice and is flagged.
Voiceover: "And the money side. UPI payments are matched to
invoices. One payment matches nothing, so it is flagged, not
assumed."

## Close (82-90s)

Shot: the five ledger JSON files, then the SIE calls list from the
live run (encode, extract, OCR, rerank, guard).
Voiceover: "Five cases, three input formats, two languages. Every
step runs on Superlinked SIE. The closest product, Khatabook, keeps
the ledger. This agent reads the order in the first place."

## Recording notes

- Record the terminal live, not a slideshow: the SIE calls and the
  verdicts must be visible on screen.
- Use the real handwritten photo for case 3, not the synthetic
  sample in data/. The sample exists only so the OCR path runs.
- Keep the voice note audio in the video; the transcript on screen
  is the same text the agent works from.
- No background music over the voiceover. Keep it plain.
