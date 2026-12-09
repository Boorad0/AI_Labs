"""Устойчивость ответов при повторе (run 1 и run 2).
Запуск: python scripts/stability.py [data/responses.csv] [results/stability.csv]
Сравнивает упоминание, цитирование, пересечение доменов источников (Жаккар)
и сходство текста ответов (difflib). Только стандартная библиотека.
"""
import csv
import difflib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def domain(url):
    return url.split("://")[-1].split("/")[0].replace("www.", "")


def answer(path):
    text = (ROOT / path).read_text(encoding="utf-8")
    return text.partition("--- ОТВЕТ ---")[2].partition("--- ССЫЛКИ ---")[0]


def main():
    src = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "data" / "responses.csv")
    dst = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "results" / "stability.csv")
    with open(src, encoding="utf-8-sig") as f:
        rows = {(r["query_id"], r["system"], r["run"]): r for r in csv.DictReader(f)}
    out = []
    for (qid, system, run), r2 in sorted(rows.items()):
        if run != "2":
            continue
        r1 = rows[(qid, system, "1")]
        d1 = {domain(u) for u in r1["source_urls"].split()}
        d2 = {domain(u) for u in r2["source_urls"].split()}
        union = d1 | d2
        out.append({
            "system": system, "query_id": qid,
            "mentioned_run1": r1["brand_mentioned"], "mentioned_run2": r2["brand_mentioned"],
            "cited_run1": r1["brand_cited"], "cited_run2": r2["brand_cited"],
            "same_mention": int(r1["brand_mentioned"] == r2["brand_mentioned"]),
            "domains_jaccard": round(len(d1 & d2) / len(union), 2) if union else "н/д",
            "text_similarity": round(difflib.SequenceMatcher(
                None, answer(r1["answer_file"]), answer(r2["answer_file"])).ratio(), 2),
        })
    dst.parent.mkdir(parents=True, exist_ok=True)
    with open(dst, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    for r in out:
        print(r)


if __name__ == "__main__":
    main()
