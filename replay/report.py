def compare_balances(expected, actual):
    differences = []
    for wallet_id, value in expected["balances"].items():
        found = actual.get(wallet_id)
        if found is None:
            differences.append({"walletId": wallet_id, "expected": value, "actual": None})
        elif found != value:
            differences.append({"walletId": wallet_id, "expected": value, "actual": found})
    return differences
