"""Credit, stock and policy rules. No money is ever committed by code.

Decisions: CONFIRM (everything checks out), ASK (something is unclear
and the agent must ask the customer, never guess), HOLD (a rule blocks
the order; a person decides). The ledger entry is only marked committed
when the decision is CONFIRM.
"""

from .catalogue import CUSTOMERS


def check_stock(item, qty):
    if qty <= item["stock"]:
        return True, ""
    return False, (
        "%s: asked %d %s, only %d in stock"
        % (item["name_en"], qty, item["unit"], item["stock"])
    )


def check_credit(customer, total):
    after = customer["outstanding"] + total
    if after <= customer["credit_limit"]:
        return True, ""
    return False, (
        "credit: outstanding Rs %d + this order Rs %d = Rs %d, "
        "over the Rs %d limit"
        % (
            customer["outstanding"],
            total,
            after,
            customer["credit_limit"],
        )
    )


def decide(customer_id, matched, unresolved):
    """matched: list of {item, qty, confidence}. unresolved: phrases.

    Returns (decision, reasons list, total or None).
    """
    customer = CUSTOMERS[customer_id]
    reasons = []
    if unresolved:
        for phrase in unresolved:
            reasons.append("unclear: '%s' could match more than one item" % phrase)
        return "ASK", reasons, None
    if not matched:
        return "ASK", ["no items found in the message"], None
    total = 0
    for line in matched:
        item = line["item"]
        total += item["price"] * line["qty"]
        ok, reason = check_stock(item, line["qty"])
        if not ok:
            reasons.append(reason)
    ok, reason = check_credit(customer, total)
    if not ok:
        reasons.append(reason)
    if reasons:
        return "HOLD", reasons, total
    return "CONFIRM", ["in stock, within credit"], total
