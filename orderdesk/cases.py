"""The five demo cases. Each one is a real order a wholesaler gets.

Every case carries its ground truth: the items the agent must find, the
decision it must reach, and why. In dry-run mode the ground truth
stands in for the SIE calls, so the rules and replies can be checked
without a key. In live mode the SIE calls run for real and the result
is compared against this ground truth, case by case.

Formats covered: WhatsApp text, voice note, photo of a handwritten
list, UPI/bank export (CSV). Languages: English and Roman Hindi.
"""

CASES = [
    {
        "id": "case-01-text-en",
        "title": "Clean text order in English",
        "format": "text",
        "language": "en",
        "customer": "ramesh-kirana",
        "raw_text": (
            "Hi, please send 2 boxes Maggi 12-pack, 5 kg sugar "
            "and 1 pack Surf Excel 1kg. Deliver tomorrow morning."
        ),
        "expected_items": [
            {"item_id": "maggi-12", "qty": 2},
            {"item_id": "sugar-5kg", "qty": 1},
            {"item_id": "surf-1kg", "qty": 1},
        ],
        "expected_total": 1400,
        "expected_decision": "CONFIRM",
        "expected_reason": "in stock, within credit",
    },
    {
        "id": "case-02-voice-hi",
        "title": "Voice note in Roman Hindi, messy product name",
        "format": "voice",
        "language": "hi",
        "customer": "ramesh-kirana",
        "audio_file": None,
        "transcript": "Bhaiya, Maggi 12 wala box 10 chahiye, aur chini 5 kilo.",
        "transcript_note": (
            "Transcript supplied with the audio. The SIE Python SDK "
            "reference documents no transcribe method (checked "
            "2026-12-07), so no STT call is faked here; the transcript "
            "is the input the agent works from. Record the voice note "
            "audio for the demo video; no audio file ships in the repo."
        ),
        "expected_items": [
            {"item_id": "maggi-12", "qty": 10},
            {"item_id": "sugar-5kg", "qty": 1},
        ],
        "expected_total": 5030,
        "expected_decision": "CONFIRM",
        "expected_reason": "messy name matched with confidence",
    },
    {
        "id": "case-03-photo-hi",
        "title": "Photo of a handwritten list, one line unclear",
        "format": "photo",
        "language": "hi",
        "customer": "ramesh-kirana",
        "photo_file": "data/handwritten_list.png",
        "ocr_text": (
            "Maggi 12 box - 5\nCheeni - 5\nSurf 1 kilo - 2"
        ),
        "ocr_note": (
            "Ground-truth text of the list. In live mode GLM-OCR reads "
            "the photo and this text is only the comparison target. "
            "The 'Cheeni - 5' line has no unit: 1 bag of 5 kg, or 5 "
            "packs of 1 kg? The agent must ASK, never guess."
        ),
        "expected_items": [
            {"item_id": "maggi-12", "qty": 5},
            {"item_id": "surf-1kg", "qty": 2},
        ],
        "expected_unresolved": ["Cheeni - 5"],
        "expected_total": None,
        "expected_decision": "ASK",
        "expected_reason": "cheeni quantity unclear, no unit given",
    },
    {
        "id": "case-04-text-en-hold",
        "title": "Big order that breaks stock and credit rules",
        "format": "text",
        "language": "en",
        "customer": "anita-general",
        "raw_text": (
            "Need 80 cartons glucose biscuits and 10 bags basmati "
            "rice 25kg urgently."
        ),
        "expected_items": [
            {"item_id": "biscuits", "qty": 80},
            {"item_id": "rice-25kg", "qty": 10},
        ],
        "expected_total": 41700,
        "expected_decision": "HOLD",
        "expected_reason": "biscuits over stock, total over credit limit",
    },
    {
        "id": "case-05-upi-en",
        "title": "UPI export reconciliation, one payment has no invoice",
        "format": "csv",
        "language": "en",
        "customer": "ramesh-kirana",
        "raw_text": "Please check, I paid for invoice INV-1042. UPI ref 427711908823.",
        "csv_file": "data/sample_upi_export.csv",
        "expected_items": [],
        "expected_total": None,
        "expected_decision": "ASK",
        "expected_reason": "one UPI payment has no matching invoice",
        "expected_match": {
            "upi_ref": "427711908823",
            "invoice": "INV-1042",
            "amount": 1400,
        },
        "expected_flag": {
            "upi_ref": "427711908824",
            "amount": 9999,
        },
    },
]


def get_case(case_id):
    for case in CASES:
        if case["id"] == case_id:
            return case
    raise KeyError("unknown case: %s" % case_id)
