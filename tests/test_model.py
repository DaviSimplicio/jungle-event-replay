import copy

from replay.model import expected_state

W1 = "7d3c1f6e-2b1a-4c58-9a10-1b6f0f6d0a11"


def cenario(transactions, opening="100.00"):
    return {
        "providerId": "p",
        "wallets": [{"walletId": W1, "playerId": "a", "currency": "BRL", "opening": opening}],
        "transactions": transactions,
    }


def tx(ref, kind, amount, reference=None, round_id="r1"):
    item = {"ref": ref, "wallet": 0, "kind": kind, "amount": amount, "round": round_id}
    if reference:
        item["reference"] = reference
    return item


def test_aposta_debita_e_ganho_credita():
    state = expected_state(cenario([tx("a", "BET", "30.00"), tx("b", "WIN", "50.00", "a")]))
    assert state["balances"][W1] == "120.00"
    assert state["status"] == {"a": "PROCESSED", "b": "PROCESSED"}


def test_aposta_sem_saldo_e_rejeitada_e_nao_muda_saldo():
    state = expected_state(cenario([tx("a", "BET", "150.00")]))
    assert state["balances"][W1] == "100.00"
    assert state["status"]["a"] == "REJECTED_INSUFFICIENT_FUNDS"


def test_loss_nao_mexe_no_saldo():
    state = expected_state(cenario([tx("a", "BET", "10.00"), tx("b", "LOSS", "0.00", "a")]))
    assert state["balances"][W1] == "90.00"


def test_refund_devolve_a_aposta():
    state = expected_state(cenario([tx("a", "BET", "10.00"), tx("b", "REFUND", "10.00", "a")]))
    assert state["balances"][W1] == "100.00"


def test_segunda_reversao_da_mesma_aposta_e_rejeitada():
    state = expected_state(
        cenario(
            [
                tx("a", "BET", "10.00"),
                tx("b", "REFUND", "10.00", "a"),
                tx("c", "ROLLBACK", "10.00", "a"),
            ]
        )
    )
    assert state["status"]["c"] == "REJECTED_REFERENCE_ALREADY_REVERSED"
    assert state["balances"][W1] == "100.00"


def test_rollback_com_valor_diferente_e_rejeitado():
    state = expected_state(cenario([tx("a", "BET", "10.00"), tx("b", "ROLLBACK", "9.00", "a")]))
    assert state["status"]["b"] == "REJECTED_REFERENCE_AMOUNT_MISMATCH"


def test_rollback_de_ganho_debita():
    state = expected_state(
        cenario(
            [
                tx("a", "BET", "10.00"),
                tx("b", "WIN", "40.00", "a"),
                tx("c", "ROLLBACK", "40.00", "b"),
            ]
        )
    )
    assert state["balances"][W1] == "90.00"


def test_referencia_inexistente_e_rejeitada():
    state = expected_state(cenario([tx("b", "WIN", "5.00", "nao-existe")]))
    assert state["status"]["b"] == "REJECTED_REFERENCE_NOT_FOUND"


def test_rollback_sem_saldo_para_desfazer_ganho():
    state = expected_state(
        cenario(
            [
                tx("a", "BET", "10.00"),
                tx("b", "WIN", "40.00", "a"),
                tx("c", "BET", "80.00", round_id="r2"),
                tx("d", "ROLLBACK", "40.00", "b"),
            ],
            opening="60.00",
        )
    )
    assert state["status"]["d"] == "REJECTED_INSUFFICIENT_FUNDS"


def test_entrada_nao_e_alterada():
    original = cenario([tx("a", "BET", "10.00")])
    copia = copy.deepcopy(original)
    expected_state(original)
    assert original == copia
