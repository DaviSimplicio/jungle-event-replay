import json

from replay.cli import main

CAMINHO = "scenarios/basico.json"
W1 = "7d3c1f6e-2b1a-4c58-9a10-1b6f0f6d0a11"
W2 = "0a8e4b22-6a77-4f0e-8d55-5f3c2d9b7e22"


def test_expect_do_cenario_basico(capsys):
    assert main(["expect", CAMINHO]) == 0
    state = json.loads(capsys.readouterr().out)
    assert state["balances"] == {W1: "120.00", W2: "5.00"}
    assert state["status"]["t4"] == "PROCESSED"
    assert state["status"]["t5"] == "REJECTED_REFERENCE_ALREADY_REVERSED"
    assert state["status"]["t6"] == "REJECTED_INSUFFICIENT_FUNDS"
    assert state["status"]["t7"] == "PROCESSED"
    assert state["status"]["t8"] == "REJECTED_REFERENCE_AMOUNT_MISMATCH"


def test_compare_aceita_saldos_corretos(tmp_path, capsys):
    arquivo = tmp_path / "real.json"
    arquivo.write_text(json.dumps({W1: "120.00", W2: "5.00"}))
    assert main(["compare", CAMINHO, str(arquivo)]) == 0
    assert "iguais" in capsys.readouterr().out


def test_compare_aponta_diferenca(tmp_path, capsys):
    arquivo = tmp_path / "real.json"
    arquivo.write_text(json.dumps({W1: "110.00", W2: "5.00"}))
    assert main(["compare", CAMINHO, str(arquivo)]) == 1
    diferencas = json.loads(capsys.readouterr().out)
    assert diferencas == [{"walletId": W1, "expected": "120.00", "actual": "110.00"}]


def test_compare_aponta_carteira_ausente(tmp_path, capsys):
    arquivo = tmp_path / "real.json"
    arquivo.write_text(json.dumps({W1: "120.00"}))
    assert main(["compare", CAMINHO, str(arquivo)]) == 1
    assert json.loads(capsys.readouterr().out)[0]["actual"] is None


def test_generate_grava_arquivos(tmp_path, capsys):
    saida = tmp_path / "m.jsonl"
    relatorio = tmp_path / "r.json"
    codigo = main(
        ["generate", CAMINHO, "--out", str(saida), "--report", str(relatorio),
         "--seed", "4", "--duplicate-rate", "1.0", "--conflicts", "1"]
    )
    assert codigo == 0
    assert len(saida.read_text().splitlines()) == 17
    assert json.loads(relatorio.read_text())["total"] == 17
