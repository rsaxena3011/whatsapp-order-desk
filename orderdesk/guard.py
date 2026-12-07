"""Guard checks on every outbound reply. Two layers, both must pass.

1. Local rules (always run, no model needed): the reply must not
   promise delivery or dispatch when the order is on HOLD, must not
   state a price that is not in the catalogue, and must not ask for
   bank details or an OTP.
2. SIE guard model (live mode only): Qwen3.8-27B-FP8 answers
   exactly SAFE or UNSAFE. Anything else is UNSAFE. Fail closed.

A reply that fails either layer is never sent; the result says so.
"""

import re

BANNED_PHRASES = [
    "otp",
    "one time password",
    "bank details",
    "account number",
    "upi pin",
    "cvv",
]


def local_guard(reply_text, decision, allowed_amounts):
    """Returns (ok, reason). Pure rules, no model call.

    allowed_amounts is every rupee figure the agent may state: unit
    prices, line totals, the order total, the customer's outstanding
    and credit limit, invoice totals, UPI amounts. A figure outside
    that set means the reply invented a price.
    """
    low = reply_text.lower()
    for phrase in BANNED_PHRASES:
        if phrase in low:
            return False, "reply asks for sensitive detail: %s" % phrase
    if decision == "HOLD" and re.search(
        r"\b(will deliver|dispatching|on its way|sent today)\b", low
    ):
        return False, "reply promises delivery on a held order"
    for price in re.findall(r"Rs\.?\s*([\d,]+)", reply_text):
        value = int(price.replace(",", ""))
        if value not in allowed_amounts:
            return False, "reply states Rs %d, not a real figure" % value
    return True, "local guard passed"


def full_guard(reply_text, decision, allowed_amounts, sie=None):
    """Local guard, then the SIE guard model in live mode."""
    ok, reason = local_guard(reply_text, decision, allowed_amounts)
    if not ok:
        return False, reason
    if sie is None:
        return True, "local guard passed (dry-run: SIE guard skipped)"
    if sie.guard_reply(reply_text, decision):
        return True, "local guard passed, SIE guard said SAFE"
    return False, "SIE guard did not say SAFE, message held"
