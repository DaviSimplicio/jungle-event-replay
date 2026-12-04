import copy
import json
import random
from datetime import datetime, timedelta, timezone


def load_scenario(path):
    with open(path, encoding="utf-8") as arquivo:
        return json.load(arquivo)


def build_messages(scenario):
    wallets = scenario["wallets"]
    start = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    messages = []
    for position, tx in enumerate(scenario["transactions"]):
        wallet = wallets[tx["wallet"]]
        data = {
            "providerId": scenario["providerId"],
            "externalTransactionId": tx["ref"],
            "playerId": wallet["playerId"],
            "walletId": wallet["walletId"],
            "roundId": tx["round"],
            "gameId": scenario.get("gameId", "game-1"),
            "kind": tx["kind"],
            "money": {"amount": tx["amount"], "currency": wallet["currency"]},
            "idempotencyKey": "idem-" + tx["ref"],
        }
        if tx.get("reference"):
            data["referenceExternalTransactionId"] = tx["reference"]
        occurred = start + timedelta(seconds=position)
        messages.append(
            {
                "messageId": "msg-" + tx["ref"],
                "type": "WagerTransactionRequested",
                "occurredAt": occurred.isoformat().replace("+00:00", "Z"),
                "data": data,
            }
        )
    return messages


def apply_chaos(messages, seed, duplicate_rate=0.0, window=1, conflicts=0):
    rng = random.Random(seed)
    result = []
    duplicated = []
    for message in messages:
        result.append(message)
        if rng.random() < duplicate_rate:
            result.append(copy.deepcopy(message))
            duplicated.append(message["messageId"])
    if window > 1:
        shuffled = []
        for start in range(0, len(result), window):
            chunk = result[start : start + window]
            rng.shuffle(chunk)
            shuffled.extend(chunk)
        result = shuffled
    conflicting = []
    candidates = [m for m in messages if m["data"]["kind"] in ("BET", "WIN")]
    for message in rng.sample(candidates, min(conflicts, len(candidates))):
        changed = copy.deepcopy(message)
        changed["data"]["money"]["amount"] = "999.99"
        result.append(changed)
        conflicting.append(message["messageId"])
    report = {
        "total": len(result),
        "duplicated": duplicated,
        "conflicting": conflicting,
        "seed": seed,
    }
    return result, report


def write_jsonl(messages, path):
    with open(path, "w", encoding="utf-8") as arquivo:
        for message in messages:
            arquivo.write(json.dumps(message, ensure_ascii=False) + "\n")
