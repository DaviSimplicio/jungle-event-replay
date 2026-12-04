import json

from replay.generator import apply_chaos, build_messages, load_scenario, write_jsonl

CAMINHO = "scenarios/basico.json"
CAMPOS_DATA = {
    "providerId",
    "externalTransactionId",
    "playerId",
    "walletId",
    "roundId",
    "gameId",
    "kind",
    "money",
    "idempotencyKey",
}


def test_mensagem_tem_o_formato_do_consumidor():
    messages = build_messages(load_scenario(CAMINHO))
    assert len(messages) == 8
    for message in messages:
        assert set(message) == {"messageId", "type", "occurredAt", "data"}
        assert message["type"] == "WagerTransactionRequested"
        assert CAMPOS_DATA <= set(message["data"])
        assert set(message["data"]["money"]) == {"amount", "currency"}


def test_referencia_so_aparece_quando_existe():
    messages = build_messages(load_scenario(CAMINHO))
    com_referencia = [m["messageId"] for m in messages if "referenceExternalTransactionId" in m["data"]]
    assert com_referencia == ["msg-t2", "msg-t4", "msg-t5", "msg-t8"]


def test_mesma_semente_gera_a_mesma_saida():
    messages = build_messages(load_scenario(CAMINHO))
    a, _ = apply_chaos(messages, 7, duplicate_rate=0.5, window=3)
    b, _ = apply_chaos(messages, 7, duplicate_rate=0.5, window=3)
    assert a == b


def test_duplicata_repete_exatamente_a_mesma_mensagem():
    messages = build_messages(load_scenario(CAMINHO))
    result, report = apply_chaos(messages, 3, duplicate_rate=1.0)
    assert len(result) == 16
    assert len(report["duplicated"]) == 8
    ids = [m["messageId"] for m in result]
    assert len(set(ids)) == 8


def test_janela_embaralha_sem_perder_mensagens():
    messages = build_messages(load_scenario(CAMINHO))
    result, _ = apply_chaos(messages, 5, window=4)
    assert sorted(m["messageId"] for m in result) == sorted(m["messageId"] for m in messages)
    assert [m["messageId"] for m in result] != [m["messageId"] for m in messages]


def test_conflito_reusa_o_id_com_valor_diferente():
    messages = build_messages(load_scenario(CAMINHO))
    result, report = apply_chaos(messages, 2, conflicts=2)
    assert len(report["conflicting"]) == 2
    for message_id in report["conflicting"]:
        versoes = [m for m in result if m["messageId"] == message_id]
        assert len(versoes) == 2
        assert versoes[0]["data"]["money"] != versoes[1]["data"]["money"]


def test_sem_caos_a_saida_e_igual_a_entrada():
    messages = build_messages(load_scenario(CAMINHO))
    result, report = apply_chaos(messages, 1)
    assert result == messages
    assert report["duplicated"] == [] and report["conflicting"] == []


def test_jsonl_tem_uma_mensagem_por_linha(tmp_path):
    messages = build_messages(load_scenario(CAMINHO))
    destino = tmp_path / "saida.jsonl"
    write_jsonl(messages, str(destino))
    linhas = destino.read_text(encoding="utf-8").splitlines()
    assert len(linhas) == 8
    assert json.loads(linhas[0])["messageId"] == "msg-t1"
