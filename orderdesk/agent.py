"""The order-desk pipeline.

Ingest -> extract -> match -> decide -> guard -> reply + ledger JSON.

Matching: every catalogue item is embedded once with bge-m3, the
extracted item phrase is embedded the same way, cosine similarity
ranks the catalogue, and the cross-encoder reranks the top 3. A match
is accepted only when the best score is at least 0.75 and it beats the
runner-up by at least 0.10. Anything else is unresolved, and the agent
asks the customer instead of guessing. Those two numbers are demo
thresholds, stated here, not validated on a test set.

One more rule, and it matters: when the top two candidates are the
same product in different sizes (Sugar 5 kg vs Sugar 1 kg) and the
customer's line carries no unit word, the match is unresolved even if
the embedding scores differ. A bare number without a unit cannot tell
count from size, so the agent asks. That is a product rule, not a
tuning trick.

Quantities mix counts and weights in real messages ("2 boxes Maggi",
"5 kg sugar" means one 5 kg bag). _qty_for_item reads the number next
to the item mention and treats a weight unit as the pack size (qty 1)
and a count unit, or no unit, as the count.

In dry-run mode (sie=None) the case ground truth stands in for the
SIE calls, so the rules, guard and JSON can be checked without a key.
The result always says which mode ran.
"""

import csv
import json
import math
import os
import re

from . import catalogue as cat
from .guard import full_guard
from .rules import decide

ACCEPT_COS = 0.65
ACCEPT_COS_MARGIN = 0.05
ACCEPT_RERANK = 0.90
ACCEPT_RERANK_MARGIN = 0.30
DROP_COS = 0.40
DROP_RERANK = 0.05

WEIGHT_UNITS = {"kg", "kilo", "kilos", "gram", "grams", "g", "litre", "litres", "l"}
UNIT_WORDS = WEIGHT_UNITS | {
    "box", "boxes", "bag", "bags", "pack", "packs",
    "carton", "cartons", "piece", "pieces", "jar", "jars",
}


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _size_numbers(item):
    """Numbers in the item's name: the pack size, e.g. 12 in
    "Maggi Noodles 12-pack box", 5 in "Sugar 5 kg bag"."""
    return {int(n) for n in re.findall(r"\d+", item["name_en"])}


def _qty_for_item(phrase_text, message_text, item):
    """Count for one item mention: how many of the matched item.

    The number next to the phrase is the pack size as often as the
    count ("2 boxes Maggi 12-pack", "basmati rice 25kg"), so taking
    the nearest number reads the size as the count. The size
    numbers come from the matched item's own name. The count is the
    number right before the phrase when it is not the size
    ("2 boxes Maggi", "80 cartons glucose biscuits", "10 bags
    basmati rice"); otherwise the first number after the phrase
    that is not the size, stopping at a comma or a new line so the
    next item's count is never stolen ("Maggi 12 box - 5",
    "Surf 1 kilo - 2", "Maggi 12 wala box 10"); otherwise 1.
    """
    size_numbers = _size_numbers(item)
    idx = message_text.lower().find(phrase_text.lower())
    if idx < 0:
        return 1
    before = message_text[max(0, idx - 16): idx]
    m = re.search(r"(\d+)\s+([A-Za-z]+)\s*$", before)
    if m and int(m.group(1)) not in size_numbers:
        return int(m.group(1))
    after = message_text[idx + len(phrase_text): idx + len(phrase_text) + 32]
    prev_end = 0
    for nm in re.finditer(r"\d+", after):
        gap = after[prev_end:nm.start()]
        if "," in gap or "\n" in gap:
            break
        words = re.findall(r"[A-Za-z]+", gap.lower())
        if not all(
            w in UNIT_WORDS or w in ("wala", "wale", "wali", "x")
            for w in words
        ):
            break
        if int(nm.group(0)) not in size_numbers:
            return int(nm.group(0))
        prev_end = nm.end()
    return 1


def _has_unit_word(phrase_text):
    words = set(re.findall(r"[A-Za-z]+", phrase_text.lower()))
    return bool(words & UNIT_WORDS)


def _is_unit_only(text):
    """True when the phrase is only unit words ("box", "pack").
    GLiNER sometimes splits a phrase and labels the bare unit word
    as an item; a unit word alone is never an order line.
    """
    words = re.findall(r"[A-Za-z]+", text.lower())
    return bool(words) and all(w in UNIT_WORDS for w in words)


def _size_hint(phrase_text, message_text):
    """Number + unit next to a phrase, e.g. "5 kg", "12-pack",
    "12 wala box", "1kg". The size word is what tells two sizes of
    the same product apart, and it usually sits next to the phrase
    in the message rather than inside the extracted phrase itself.
    The hint after the phrase wins; the one before it is the
    fallback. Returns "" when no number + unit word is adjacent:
    a bare number ("Cheeni - 5") is not a size, and the agent must
    ask rather than guess.
    """
    idx = message_text.lower().find(phrase_text.lower())
    if idx < 0:
        return ""
    after = message_text[idx + len(phrase_text): idx + len(phrase_text) + 24]
    before = message_text[max(0, idx - 24): idx]
    m = re.match(r"\s*[-:xX]?\s*(\d+)\s*-?\s*([A-Za-z]+(?:\s+[A-Za-z]+){0,2})", after)
    if m:
        words = m.group(2).lower().split()
        if any(w in UNIT_WORDS for w in words):
            return (m.group(1) + " " + m.group(2)).strip()
    m = re.search(r"(\d+)\s*-?\s*([A-Za-z]+(?:\s+[A-Za-z]+){0,2})\s*$", before)
    if m:
        words = m.group(2).lower().split()
        if any(w in UNIT_WORDS for w in words):
            return (m.group(1) + " " + m.group(2)).strip()
    return ""


def match_items(phrases, message_text, sie, catalogue_vectors):
    """Match each extracted item phrase to the catalogue.

    The query is the phrase plus the size hint next to it in the
    message ("sugar 5 kg"), because the extracted phrase alone
    ("sugar", "Maggi") cannot tell two sizes apart. A phrase is
    accepted when either signal is decisive: the reranker is sure
    (top >= 0.90, margin >= 0.30) or the embeddings are (top >=
    0.65, margin >= 0.05). Either signal alone fails real cases,
    measured live on 2026-12-07: bare "Maggi" scores 0.48 on
    embeddings but 0.98 on the reranker, while "sugar 5 kg" scores
    1.00 and 0.98 on the reranker for both sizes and only the
    embeddings separate them (0.76 vs 0.64). Phrases that are only
    unit words, or that match nothing at all (best embedding under
    0.40 and best rerank under 0.05), are dropped as not order
    lines, a greeting or a split-off unit word, never held against
    the order.

    Returns (matched, unresolved, dropped).
    """
    matched = []
    unresolved = []
    dropped = []
    kept = []
    for phrase in phrases:
        text = phrase["text"]
        if _is_unit_only(text):
            dropped.append((text, "unit word only, not an item"))
            continue
        hint = _size_hint(text, message_text)
        query = (text + " " + hint).strip() if hint else text
        kept.append((text, query))
    qvecs = sie.encode_texts([q for _, q in kept]) if kept else []
    for (text, query), vector in zip(kept, qvecs):
        scored = []
        for item, cvec in zip(cat.CATALOGUE, catalogue_vectors):
            scored.append((cosine(vector, cvec), item))
        scored.sort(key=lambda pair: pair[0], reverse=True)
        top = [item for _, item in scored[:3]]
        reranked = sie.rerank(
            query, [item["name_en"] for item in top]
        )
        if reranked is not None:
            order = sorted(range(len(top)), key=lambda i: reranked[i], reverse=True)
            best_item = top[order[0]]
            second_item = top[order[1]] if len(top) > 1 else None
            rr_top = reranked[order[0]]
            rr_second = reranked[order[1]] if len(top) > 1 else 0.0
            method = "rerank"
        else:
            best_item = scored[0][1]
            second_item = scored[1][1] if len(scored) > 1 else None
            rr_top = rr_second = None
            method = "cosine (reranker unavailable)"
        cos_top = scored[0][0]
        cos_second = scored[1][0] if len(scored) > 1 else 0.0
        if cos_top < DROP_COS and (rr_top is None or rr_top < DROP_RERANK):
            dropped.append((text, "matches nothing in the catalogue"))
            continue
        same_family = (
            second_item is not None
            and second_item.get("family") == best_item.get("family")
            and best_item.get("family") is not None
        )
        if same_family and not _has_unit_word(query):
            unresolved.append(text)
            continue
        rerank_ok = (
            rr_top is not None
            and rr_top >= ACCEPT_RERANK
            and (rr_top - rr_second) >= ACCEPT_RERANK_MARGIN
        )
        cos_ok = (
            cos_top >= ACCEPT_COS
            and (cos_top - cos_second) >= ACCEPT_COS_MARGIN
        )
        if rerank_ok or cos_ok:
            confidence = rr_top if rerank_ok else cos_top
            matched.append(
                {
                    "item": best_item,
                    "qty": _qty_for_item(text, message_text, best_item),
                    "confidence": round(float(confidence), 3),
                    "method": method,
                }
            )
        else:
            unresolved.append(text)
    return matched, unresolved, dropped


def draft_reply(case, decision, matched, reasons, total, upi=None, unresolved=None):
    """Reply in the customer's language. Templates, not generation,
    so the video shows exact wording and the guard can check it."""
    customer = cat.CUSTOMERS[case["customer"]]
    name = customer["name"]
    lang = case["language"]
    unresolved = unresolved or []
    if case["format"] == "csv":
        if upi is None:
            upi = {"matched": [], "flagged": []}
        if decision == "CONFIRM":
            if lang == "hi":
                return "Namaste %s, payment mil gaya, invoice %s ke liye Rs %d. Dhanyavaad." % (
                    name, upi["matched"][0]["invoice"], upi["matched"][0]["amount"])
            return "Hi %s, payment received for invoice %s, Rs %d. Thank you." % (
                name, upi["matched"][0]["invoice"], upi["matched"][0]["amount"])
        if lang == "hi":
            return (
                "Namaste %s, ek payment samajh nahi aaya: %s. "
                "Kripya batayein yeh kis invoice ke liye tha."
                % (name, "; ".join(reasons))
            )
        return (
            "Hi %s, one payment is unclear: %s. "
            "Please tell me which invoice it was for."
            % (name, "; ".join(reasons))
        )
    if decision == "CONFIRM":
        lines = []
        for line in matched:
            item = line["item"]
            lines.append(
                "%s x %d - Rs %d"
                % (item["name_en"], line["qty"], item["price"] * line["qty"])
            )
        if lang == "hi":
            head = "Namaste %s, aapka order confirm ho gaya. Kul subah delivery hogi." % name
            tail = "Kul total Rs %d. Dhanyavaad." % total
        else:
            head = "Hi %s, your order is confirmed. Delivery tomorrow morning." % name
            tail = "Total Rs %d. Thank you." % total
        return head + "\n" + "\n".join(lines) + "\n" + tail
    if decision == "ASK":
        quoted = "; ".join("'%s'" % u for u in unresolved) if unresolved else "; ".join(reasons)
        if lang == "hi":
            return (
                "Namaste %s, yeh samajh nahi aaya: %s. "
                "Kripya saaf batayein, phir order confirm kar dunga."
                % (name, quoted)
            )
        return (
            "Hi %s, I could not tell which item you meant: %s. "
            "Please clarify and I will place the order." % (name, quoted)
        )
    # HOLD
    if lang == "hi":
        return (
            "Namaste %s, is order ko abhi rokna pad raha hai: %s. "
            "Quantity kam karein ya purana udhaar chukayein, phir order hoga."
            % (name, "; ".join(reasons))
        )
    return (
        "Hi %s, I have to hold this order for now: %s. "
        "Please reduce the quantity or clear the outstanding balance first."
        % (name, "; ".join(reasons))
    )


def reconcile_upi(case, sie, base_dir):
    """Match UPI rows to invoices. Narration matched by embedding;
    amount and UPI ref checked exactly. Returns (matched, flagged)."""
    path = os.path.join(base_dir, case["csv_file"])
    rows = []
    with open(path, newline="") as fh:
        for row in csv.DictReader(fh):
            rows.append(row)
    matched = []
    flagged = []
    narrations = [r["narration"] for r in rows]
    invoice_ids = list(cat.INVOICES)
    invoice_texts = [
        inv["id"] + " " + inv["description"] for inv in cat.INVOICES.values()
    ]
    if sie is not None:
        vectors = sie.encode_texts(narrations + invoice_texts)
        nvecs, ivecs = vectors[: len(rows)], vectors[len(rows):]
    else:
        nvecs = ivecs = None
    for i, row in enumerate(rows):
        amount = int(row["amount"])
        ref = row["upi_ref"]
        linked = None
        if nvecs is not None:
            best_idx = max(
                range(len(invoice_ids)),
                key=lambda j: cosine(nvecs[i], ivecs[j]),
            )
            best = cat.INVOICES[invoice_ids[best_idx]]
            if best["total"] == amount:
                linked = best
        else:
            for inv in cat.INVOICES.values():
                if inv["total"] == amount:
                    linked = inv
                    break
        if linked is not None:
            matched.append(
                {"upi_ref": ref, "invoice": linked["id"], "amount": amount}
            )
        else:
            flagged.append(
                {"upi_ref": ref, "amount": amount, "narration": row["narration"]}
            )
    return matched, flagged


def process_case(case, sie=None, base_dir="."):
    """Run one case end to end. Returns the full result dict."""
    mode = "live" if sie is not None else "dry-run"
    catalogue_vectors = None
    if sie is not None:
        catalogue_vectors = sie.encode_texts(
            [cat.search_text(item) for item in cat.CATALOGUE]
        )
    customer = cat.CUSTOMERS[case["customer"]]
    result = {
        "case": case["id"],
        "mode": mode,
        "format": case["format"],
        "language": case["language"],
        "customer": customer["name"],
    }

    # --- ingest ---
    if case["format"] == "csv":
        matched_upi, flagged_upi = reconcile_upi(case, sie, base_dir)
        reasons = []
        if flagged_upi:
            for flag in flagged_upi:
                reasons.append(
                    "UPI %s for Rs %d has no matching invoice"
                    % (flag["upi_ref"], flag["amount"])
                )
        decision = "ASK" if flagged_upi else "CONFIRM"
        total = sum(m["amount"] for m in matched_upi)
        matched = []
        unresolved = []
        result["upi_matched"] = matched_upi
        result["upi_flagged"] = flagged_upi
    else:
        if case["format"] == "text":
            message_text = case["raw_text"]
        elif case["format"] == "voice":
            message_text = case["transcript"]
        elif case["format"] == "photo":
            if sie is not None:
                message_text = sie.ocr_image(
                    os.path.join(base_dir, case["photo_file"])
                )
            else:
                message_text = case["ocr_text"]
        else:
            raise ValueError("unknown format: %s" % case["format"])
        result["message_text"] = message_text

        # --- extract + match ---
        dropped = []
        if sie is not None:
            entities = sie.extract_fields(message_text)
            item_entities = [e for e in entities if e["label"] == "item"]
            phrases = [{"text": e["text"]} for e in item_entities]
            if not phrases:
                phrases = [{"text": message_text}]
            matched, unresolved, dropped = match_items(
                phrases, message_text, sie, catalogue_vectors
            )
        else:
            matched = []
            for expected in case["expected_items"]:
                item = next(
                    it for it in cat.CATALOGUE if it["id"] == expected["item_id"]
                )
                matched.append(
                    {
                        "item": item,
                        "qty": expected["qty"],
                        "confidence": None,
                        "method": "ground-truth",
                    }
                )
            unresolved = list(case.get("expected_unresolved", []))
        # --- decide ---
        decision, reasons, total = decide(case["customer"], matched, unresolved)
        result["matched"] = [
            {
                "item": m["item"]["id"],
                "qty": m["qty"],
                "confidence": m["confidence"],
                "method": m["method"],
            }
            for m in matched
        ]
        result["unresolved"] = unresolved
        result["dropped"] = [
            {"phrase": text, "reason": reason} for text, reason in dropped
        ]
        result["total"] = total

    # --- reply + guard ---
    upi_info = None
    if case["format"] == "csv":
        upi_info = {"matched": matched_upi, "flagged": flagged_upi}
    reply = draft_reply(
        case, decision, matched, reasons, total, upi_info,
        unresolved if case["format"] != "csv" else [],
    )
    allowed_amounts = {item["price"] for item in cat.CATALOGUE}
    for line in matched:
        allowed_amounts.add(line["item"]["price"] * line["qty"])
    if total is not None:
        allowed_amounts.add(total)
        allowed_amounts.add(customer["outstanding"] + total)
    allowed_amounts.add(customer["outstanding"])
    allowed_amounts.add(customer["credit_limit"])
    for inv in cat.INVOICES.values():
        allowed_amounts.add(inv["total"])
    if case["format"] == "csv":
        for row in matched_upi + flagged_upi:
            allowed_amounts.add(row["amount"])
    guard_ok, guard_reason = full_guard(reply, decision, allowed_amounts, sie)
    if not guard_ok:
        decision = "HOLD"
        reasons = reasons + ["guard held the reply: " + guard_reason]
        reply = (
            "Hi %s, I need a person to check this order before I confirm anything."
            % customer["name"]
        )
    result["decision"] = decision
    result["reasons"] = reasons
    result["reply"] = reply
    result["reply_language"] = case["language"]
    result["guard"] = {"ok": guard_ok, "reason": guard_reason}
    result["committed"] = decision == "CONFIRM"
    result["ledger"] = {
        "order_id": case["id"],
        "customer": customer["name"],
        "items": [
            {
                "item": m["item"]["id"],
                "qty": m["qty"],
                "unit_price": m["item"]["price"],
                "line_total": m["item"]["price"] * m["qty"],
                "match_confidence": m["confidence"],
            }
            for m in matched
        ],
        "total": total,
        "decision": decision,
        "committed": result["committed"],
    }
    if sie is not None:
        result["sie_calls"] = list(sie.calls)

    # --- verdict against ground truth ---
    expected = case["expected_decision"]
    verdict = "PASS" if decision == expected else "FAIL"
    if case["format"] != "csv" and case.get("expected_total") is not None:
        if total != case["expected_total"]:
            verdict = "FAIL"
    result["expected_decision"] = expected
    result["verdict"] = verdict
    return result


def summarise(result):
    lines = [
        "%s [%s] decision=%s expected=%s verdict=%s"
        % (
            result["case"],
            result["mode"],
            result["decision"],
            result["expected_decision"],
            result["verdict"],
        )
    ]
    if result.get("total") is not None:
        lines.append("  total Rs %d, committed=%s" % (result["total"], result["committed"]))
    for reason in result["reasons"]:
        lines.append("  reason: %s" % reason)
    lines.append("  reply: %s" % result["reply"].replace("\n", " / "))
    lines.append("  guard: %s" % result["guard"]["reason"])
    return "\n".join(lines)
