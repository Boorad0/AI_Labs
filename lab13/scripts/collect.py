"""Переносит поля протокола из evidence/*.txt в data/responses.csv.
Ручная разметка (brand_mentioned, brand_cited, claims_*, notes) сохраняется.
Запуск: python scripts/collect.py
"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data" / "responses.csv"
META = ("status", "checked_at", "search_mode", "region", "language", "model_version")
URL = re.compile(r"https?://.+?(?=https?://|\s|$)")
DOMAIN = re.compile(r"^[\w.-]+\.[\w-]+(/\S*)?$")


def parse(path):
    text = path.read_text(encoding="utf-8")
    head, _, rest = text.partition("--- ОТВЕТ ---")
    answer, _, links = rest.partition("--- ССЫЛКИ ---")
    meta = {}
    for line in head.splitlines():
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    meta["answer_chars"] = len(answer.strip())
    found = []
    for token in links.split():
        if "://" in token:
            found += URL.findall(token)
        elif DOMAIN.match(token):
            found.append(token)
    meta["source_urls"] = " ".join(dict.fromkeys(found))
    return meta


def main():
    with open(CSV, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames
        rows = list(reader)
    problems = []
    for row in rows:
        path = ROOT / row["answer_file"]
        if not path.exists():
            problems.append(f"нет файла {row['answer_file']}")
            continue
        meta = parse(path)
        for key in META:
            row[key] = meta.get(key, "")
        row["source_urls"] = meta["source_urls"]
        if row["status"] == "ok" and meta["answer_chars"] == 0:
            problems.append(f"{row['answer_file']}: status=ok, но ответ пустой")
        if not row["checked_at"]:
            problems.append(f"{row['answer_file']}: не заполнен checked_at")
    with open(CSV, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Обновлено строк: {len(rows)}")
    for p in problems:
        print("!", p)


if __name__ == "__main__":
    main()
