"""Эксперименты по поиску: все конфигурации из configs/experiments.json на вопросах с ответом (метрики по doc_id).
Запуск: python src/evaluate.py
Результаты: results/summary.csv, results/search_runs.jsonl, results/experiments.jsonl"""
import csv
import datetime
import json

from common import EMBED_MODEL, ROOT, file_version, read_jsonl, write_jsonl
from metrics import doc_metrics, unique_docs
from search import Index, retrieve

COLUMNS = ["experiment_id", "chunk_size", "overlap", "search_mode", "candidate_n", "top_k", "n_chunks", "n_questions",
           "hit_at_k", "doc_recall_at_k", "mrr_at_k", "hit_at_candidates", "avg_context_chars", "avg_unique_docs",
           "avg_search_ms", "avg_rerank_ms"]


def mean(values):
    return sum(values) / len(values) if values else 0.0


def main():
    (ROOT / "results").mkdir(exist_ok=True)
    cfg = json.loads((ROOT / "configs" / "experiments.json").read_text(encoding="utf-8"))
    docs = read_jsonl("data/corpus.jsonl")
    questions = [q for q in read_jsonl("data/questions.jsonl") if q["answerable"]]   # отказы проверяются отдельно
    version = file_version("data/corpus.jsonl", "data/questions.jsonl")
    indexes, summary, runs, log = {}, [], [], []
    for e in cfg["experiments"]:
        key = (e["chunk_size"], e["overlap"])
        if key not in indexes:                                   # индекс строится заново для каждого размера и перекрытия
            indexes[key] = Index(docs, *key)
        index = indexes[key]
        rows = []
        for q in questions:
            res = retrieve(index, q["question"], e["top_k"], e["search_mode"], "security", e["candidate_n"])
            m = doc_metrics(res["chunks"], q["gold_doc_ids"])
            if res["candidates"] is not None:
                m["hit_cand"] = doc_metrics(res["candidates"], q["gold_doc_ids"])["hit"]
            m.update(question_id=q["id"], search_ms=res["search_ms"], rerank_ms=res["rerank_ms"])
            rows.append(m)
            runs.append({"experiment_id": e["experiment_id"], "question_id": q["id"], "gold_doc_ids": q["gold_doc_ids"],
                         "found_chunks": [{"chunk_id": c["chunk_id"], "score": c["score"]} for c in res["chunks"]],
                         "found_doc_ids": unique_docs(res["chunks"]), "hit": m["hit"], "recall": m["recall"],
                         "rr": m["rr"], "context_chars": m["context_chars"], "search_ms": res["search_ms"],
                         "rerank_ms": res["rerank_ms"]})
        row = {k: e[k] for k in ("experiment_id", "chunk_size", "overlap", "search_mode", "candidate_n", "top_k")}
        row.update(n_chunks=len(index.chunks), n_questions=len(rows),
                   hit_at_k=round(mean([r["hit"] for r in rows]), 3), doc_recall_at_k=round(mean([r["recall"] for r in rows]), 3),
                   mrr_at_k=round(mean([r["rr"] for r in rows]), 3),
                   hit_at_candidates=round(mean([r["hit_cand"] for r in rows]), 3) if "hit_cand" in rows[0] else "",
                   avg_context_chars=round(mean([r["context_chars"] for r in rows]), 1),
                   avg_unique_docs=round(mean([r["unique_docs"] for r in rows]), 2),
                   avg_search_ms=round(mean([r["search_ms"] for r in rows]), 2),
                   avg_rerank_ms=round(mean([r["rerank_ms"] for r in rows]), 2))
        summary.append(row)
        log.append(dict(e, corpus_version=version, embedding_model=EMBED_MODEL, prompt_version=cfg["prompt_version"],
                        date=datetime.date.today().isoformat(), metrics={k: row[k] for k in COLUMNS[8:]}))
        print(row["experiment_id"], row["n_chunks"], "фрагментов", "Hit", row["hit_at_k"], "MRR", row["mrr_at_k"])
    with open(ROOT / "results" / "summary.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(summary)
    write_jsonl("results/search_runs.jsonl", runs)
    write_jsonl("results/experiments.jsonl", log)


if __name__ == "__main__":
    main()
