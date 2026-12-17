"""Подготовить черновик расчёта и при необходимости сохранить трассу."""

import argparse
import json
from pathlib import Path

from assistant import Assistant, trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("description")
    parser.add_argument("--quantity", type=int, required=True)
    parser.add_argument("--role", choices=("operator", "manager"), default="operator")
    parser.add_argument("--mode", choices=("baseline", "llm", "hybrid"), default="hybrid")
    parser.add_argument("--log", type=Path)
    args = parser.parse_args()
    result = Assistant().process(args.description, args.quantity, args.role, mode=args.mode)
    if args.log:
        with args.log.open("a", encoding="utf-8") as file:
            file.write(json.dumps(trace(result), ensure_ascii=False) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
