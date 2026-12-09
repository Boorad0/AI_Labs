"""Один запрос к ассистенту.
С инструментами:  python src/lab10_demo.py "Покажи сведения об инциденте INC-101."
Без инструментов: python src/lab10_demo.py --no-tools "Привет! Кто ты?" """
import json
import sys

from assistant import answer

if __name__ == "__main__":
    args = sys.argv[1:]
    use_tools = "--no-tools" not in args
    text = " ".join(a for a in args if a != "--no-tools") or "Покажи сведения об инциденте INC-101."
    print(json.dumps(answer(text, use_tools=use_tools), ensure_ascii=False, indent=2))
