"""Создаёт пустые шаблоны ответов evidence/<query>_<A|B>_<run>.txt.
Запуск: python scripts/make_templates.py (существующие файлы не трогает).
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYSTEMS = {"A": "Gemini", "B": "Алиса"}

TEMPLATE = """query_id: {qid}
system: {system}
run: {run}
status: ok
checked_at: 
search_mode: 
model_version: не указана
region: RU, Омск
language: ru
query: {query}
--- ОТВЕТ ---

--- ССЫЛКИ ---

"""


def main():
    with open(ROOT / "data" / "queries.csv", encoding="utf-8-sig") as f:
        queries = list(csv.DictReader(f))
    made = 0
    for code, system in SYSTEMS.items():
        for q in queries:
            runs = ["1", "2"] if q["repeat_run2"] == "1" else ["1"]
            for run in runs:
                path = ROOT / "evidence" / f"{q['query_id']}_{code}_{run}.txt"
                if path.exists():
                    continue
                path.write_text(TEMPLATE.format(qid=q["query_id"], system=system,
                                                run=run, query=q["query"]), encoding="utf-8")
                made += 1
    print("Создано шаблонов:", made)


if __name__ == "__main__":
    main()
