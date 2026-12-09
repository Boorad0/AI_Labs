"""ЛР № 13. Подсчёт показателей GEO-аудита из ручной разметки.

Запуск: python scripts/geo_audit.py data/responses.csv [results/summary.csv]
Результат: summary.csv. Только стандартная библиотека Python.

Основа - анализатор из методических указаний. Добавлено: сегменты
«брендовые» и «небрендовые», строки по всем системам вместе и путь вывода.
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

REQUIRED = {
    "query_id", "intent", "system", "run", "status",
    "brand_mentioned", "brand_cited", "claims_true",
    "claims_false", "claims_unknown",
}
BRAND_INTENT = "брендовый"


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or REQUIRED - set(reader.fieldnames):
            raise ValueError("Нет столбцов: " + ", ".join(
                sorted(REQUIRED - set(reader.fieldnames or []))))
        rows = list(reader)
    if not rows:
        raise ValueError("Таблица пуста")
    for idx, row in enumerate(rows, start=2):
        if row["status"] not in {"ok", "error", "unavailable"}:
            raise ValueError(f"Строка {idx}: неверный status")
        if row["status"] == "ok":
            for flag in ("brand_mentioned", "brand_cited"):
                if row[flag] not in {"0", "1"}:
                    raise ValueError(f"Строка {idx}: {flag} должен быть 0 или 1")
            for field in ("claims_true", "claims_false", "claims_unknown"):
                if not row[field].isdigit():
                    raise ValueError(f"Строка {idx}: {field} не число")
    return rows


def safe_pct(numerator, denominator):
    return round(100 * numerator / denominator, 1) if denominator else "н/д"


def segment(row):
    return "брендовые" if row["intent"] == BRAND_INTENT else "небрендовые"


def summarize(system, intent, block):
    ok = [r for r in block if r["status"] == "ok"]
    counts = {c: sum(int(r[c]) for r in ok)
              for c in ("claims_true", "claims_false", "claims_unknown")}
    inspected = sum(counts.values())
    mentioned = sum(int(r["brand_mentioned"]) for r in ok)
    cited = sum(int(r["brand_cited"]) for r in ok)
    return {
        "system": system, "intent": intent,
        "attempts": len(block), "answered": len(ok),
        "mentioned": mentioned, "cited": cited,
        "claims_checked": inspected,
        "claims_true": counts["claims_true"],
        "claims_false": counts["claims_false"],
        "claims_unknown": counts["claims_unknown"],
        "completion_%": safe_pct(len(ok), len(block)),
        "mention_%": safe_pct(mentioned, len(ok)),
        "own_citation_%": safe_pct(cited, len(ok)),
        "verified_claim_%": safe_pct(counts["claims_true"], inspected),
        "false_claim_%": safe_pct(counts["claims_false"], inspected),
    }


def calculate(rows):
    groups = defaultdict(list)
    seen = set()
    for row in rows:
        key = (row["query_id"], row["system"], row["run"])
        if key in seen:
            raise ValueError(f"Повтор уникального измерения: {key}")
        seen.add(key)
        for system in (row["system"], "ВСЕ"):
            groups[(system, row["intent"])].append(row)
            groups[(system, segment(row))].append(row)
            groups[(system, "ИТОГО")].append(row)
    return [summarize(s, i, b) for (s, i), b in sorted(groups.items())]


def main():
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "responses.csv")
    dst = Path(sys.argv[2] if len(sys.argv) > 2 else "summary.csv")
    summary = calculate(read_rows(src))
    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    for row in summary:
        if row["intent"] in ("ИТОГО", "брендовые", "небрендовые"):
            print(row)
    print(f"Файл {dst} записан. Интерпретируйте сегменты отдельно!")


if __name__ == "__main__":
    main()
