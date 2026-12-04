import argparse
import json
import sys

from replay.generator import apply_chaos, build_messages, load_scenario, write_jsonl
from replay.model import expected_state
from replay.report import compare_balances


def main(argv=None):
    parser = argparse.ArgumentParser(prog="replay")
    sub = parser.add_subparsers(dest="command", required=True)

    generate = sub.add_parser("generate")
    generate.add_argument("scenario")
    generate.add_argument("--out", required=True)
    generate.add_argument("--report")
    generate.add_argument("--seed", type=int, default=1)
    generate.add_argument("--duplicate-rate", type=float, default=0.0)
    generate.add_argument("--window", type=int, default=1)
    generate.add_argument("--conflicts", type=int, default=0)

    expect = sub.add_parser("expect")
    expect.add_argument("scenario")

    compare = sub.add_parser("compare")
    compare.add_argument("scenario")
    compare.add_argument("actual")

    args = parser.parse_args(argv)
    scenario = load_scenario(args.scenario)

    if args.command == "generate":
        messages = build_messages(scenario)
        messages, report = apply_chaos(
            messages, args.seed, args.duplicate_rate, args.window, args.conflicts
        )
        write_jsonl(messages, args.out)
        if args.report:
            with open(args.report, "w", encoding="utf-8") as arquivo:
                json.dump(report, arquivo, indent=2)
        print(f"{report['total']} mensagens gravadas em {args.out}")
        return 0

    state = expected_state(scenario)
    if args.command == "expect":
        print(json.dumps(state, indent=2))
        return 0

    with open(args.actual, encoding="utf-8") as arquivo:
        actual = json.load(arquivo)
    differences = compare_balances(state, actual)
    if differences:
        print(json.dumps(differences, indent=2))
        return 1
    print("saldos iguais ao esperado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
