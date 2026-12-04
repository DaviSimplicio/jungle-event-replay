from decimal import Decimal

CREDIT_REFERENCES = {"BET": "CREDIT", "WIN": "DEBIT", "REFUND": "DEBIT"}
REVERSALS = ("REFUND", "ROLLBACK")


def expected_state(scenario):
    wallets = scenario["wallets"]
    balances = {w["walletId"]: Decimal(w["opening"]) for w in wallets}
    status = {}
    reversed_refs = set()
    processed = {}
    for tx in scenario["transactions"]:
        wallet = wallets[tx["wallet"]]
        wallet_id = wallet["walletId"]
        amount = Decimal(tx["amount"])
        kind = tx["kind"]
        reference = tx.get("reference")
        direction = None
        if kind == "BET":
            direction = "DEBIT"
        elif kind == "WIN":
            direction = "CREDIT"
        elif kind == "REFUND":
            direction = "CREDIT"
        if reference:
            target = processed.get(reference)
            if target is None:
                status[tx["ref"]] = "REJECTED_REFERENCE_NOT_FOUND"
                continue
            if target["kind"] not in allowed_targets(kind):
                status[tx["ref"]] = "REJECTED_REFERENCE_KIND_NOT_ALLOWED"
                continue
            if target["wallet"] != wallet_id or target["round"] != tx["round"]:
                status[tx["ref"]] = "REJECTED_REFERENCE_MISMATCH"
                continue
            if kind in REVERSALS and target["amount"] != amount:
                status[tx["ref"]] = "REJECTED_REFERENCE_AMOUNT_MISMATCH"
                continue
            if kind in REVERSALS and reference in reversed_refs:
                status[tx["ref"]] = "REJECTED_REFERENCE_ALREADY_REVERSED"
                continue
            if kind == "ROLLBACK":
                direction = "CREDIT" if CREDIT_REFERENCES[target["kind"]] == "CREDIT" else "DEBIT"
        if direction == "DEBIT" and balances[wallet_id] < amount:
            status[tx["ref"]] = "REJECTED_INSUFFICIENT_FUNDS"
            continue
        if direction == "DEBIT":
            balances[wallet_id] -= amount
        elif direction == "CREDIT":
            balances[wallet_id] += amount
        if kind in REVERSALS and reference:
            reversed_refs.add(reference)
        processed[tx["ref"]] = {
            "kind": kind,
            "wallet": wallet_id,
            "round": tx["round"],
            "amount": amount,
        }
        status[tx["ref"]] = "PROCESSED"
    return {
        "balances": {k: format(v, ".2f") for k, v in balances.items()},
        "status": status,
    }


def allowed_targets(kind):
    if kind == "WIN" or kind == "LOSS" or kind == "REFUND":
        return ("BET",)
    if kind == "ROLLBACK":
        return ("BET", "WIN", "REFUND")
    return ()
