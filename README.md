# Jungle Event Replay

Ferramenta pequena em Python para testar o consumidor de mensagens do projeto distributed wagering processor com entregas duplicadas, fora de ordem e com conflito de conteúdo.

## Problema

Filas como o SQS entregam cada mensagem pelo menos uma vez. O consumidor do Jungle usa uma tabela de inbox e chaves de idempotência para não aplicar a mesma aposta duas vezes. Testar isso na mão é lento. Esta ferramenta gera lotes de mensagens com defeitos controlados e calcula qual deveria ser o saldo final de cada carteira.

## Quem usa

Quem quer conferir o comportamento do Jungle depois de uma mudança, ou estudar como idempotência e inbox funcionam na prática.

## Como funciona

1. Um cenário em JSON descreve carteiras, saldos iniciais e transações.
2. O comando generate monta as mensagens no formato que o consumidor valida e aplica os defeitos pedidos, sempre a partir de uma semente fixa para o resultado se repetir.
3. O comando expect calcula o saldo e o status esperados de cada transação com Decimal.
4. O comando compare lê os saldos reais exportados do banco e mostra as diferenças.

Os defeitos disponíveis são duplicatas idênticas, troca de ordem dentro de uma janela e conflito, que reaproveita o messageId com outro valor e deve ir para a fila de mensagens mortas.

## Requisitos

Python 3.10 ou superior e pytest para os testes.

## Execução

```
python -m pip install -r requirements.txt
python -m replay.cli expect scenarios/basico.json
python -m replay.cli generate scenarios/basico.json --out mensagens.jsonl --report relatorio.json --seed 7 --duplicate-rate 0.3 --window 3 --conflicts 1
python -m replay.cli compare scenarios/basico.json saldos_reais.json
```

O arquivo saldos_reais.json é um objeto com o id de cada carteira e o saldo como texto, por exemplo {"7d3c1f6e-2b1a-4c58-9a10-1b6f0f6d0a11": "120.00"}.

## Testes

```
python -m pytest -q
```

Os 23 testes cobrem o modelo de saldo, o formato das mensagens, a repetição pela semente, duplicatas, embaralhamento, conflitos e os três comandos.

## Decisões

1. O formato das mensagens foi copiado da validação do consumidor em src/messaging/wager-queue.consumer.ts, linhas 38 a 47, e do esquema em src/wagering/wager-request.schema.ts.
2. O cálculo usa Decimal com duas casas, como o Jungle usa centavos inteiros.
3. A ferramenta não fala com o SQS. Ela gera um arquivo e você escolhe como enviar.
4. Sem dependências além do pytest.

## Limitações

1. Nunca foi executada contra um Jungle rodando. As mensagens seguem o contrato lido no código, mas o envio real não foi testado.
2. O modelo de saldo segue o que foi lido em settle-wager.ts e wager-transaction.ts. A direção dos lançamentos de ROLLBACK (crédito ao desfazer aposta, débito ao desfazer ganho ou reembolso) foi deduzida dessas regras e não confirmada com o banco.
3. O prazo de espera por referência que ainda não chegou não é simulado. Uma referência inexistente é tratada como rejeitada.
4. A troca de ordem ignora o agrupamento por MessageGroupId de uma fila FIFO, então serve para testar o consumidor e não para reproduzir a ordem real do SQS.

## Próximos passos

1. Enviar o arquivo gerado para a fila de teste do Jungle e comparar os saldos reais.
2. Simular o prazo de referência pendente.
3. Exportar também o status esperado para comparar com a tabela de transações.
