"""Оценка RAG на контрольном наборе: поиск (Recall@k, MRR), ответы (авто-признаки + ручные оценки), эксперимент с top-k, проверка доступа.
Полный прогон:     python src/evaluate.py
Итоги по ручным оценкам (после заполнения results/manual_scores.csv):  python src/evaluate.py --summary"""
import argparse
import csv
import json
import statistics as st

from common import EMBED_MODEL, LLM_MODEL, ROOT, read_jsonl
from rag import rag_answer

KS = (2, 4, 8)
CRITERIA = ("correctness", "completeness", "grounding", "citation", "refusal_behavior")
RES = ROOT / "results"


def retrieval_metrics(retrieved, relevant):
    """Recall@k, rank первого верного в выдаче и обратный ранг (0, если верного нет среди k)."""
    ids = [r["chunk_id"] for r in retrieved]
    hits = sum(1 for i in ids if i in relevant)
    ranks = [n + 1 for n, i in enumerate(ids) if i in relevant]
    return (hits / len(relevant) if relevant else None, ranks[0] if ranks else "", 1 / ranks[0] if ranks else 0)


def run_all():
    questions = read_jsonl("questions.jsonl")
    corpus = {d["chunk_id"]: d for d in read_jsonl("corpus.jsonl")}
    (RES / "runs.jsonl").write_text("", encoding="utf-8")
    rows = []

    def one(q, k, role, kind):
        run = rag_answer(q["question"], k=k, role=role)
        rel = set(q["relevant"])
        recall, rank, rr = retrieval_metrics(run["retrieved"], rel)
        cit = run["citations"]
        rows.append({"run_no": len(rows) + 1, "kind": kind, "question_id": q["id"], "type": q["type"], "role": role, "k": k,
                     "has_answer": bool(rel), "found_in_topk": (rank != "") if rel else "", "first_rank": rank,
                     "recall": recall if recall is not None else "", "reciprocal_rank": rr if rel else "",
                     "retrieved_ids": " ".join(r["chunk_id"] for r in run["retrieved"]),
                     "context_chars": run["context_chars"], "refusal": run["refusal"],
                     "citations": " ".join(f"S{n}" for n in cit["cited"]), "invalid_citations": " ".join(map(str, cit["invalid"])),
                     "time_s": run["total_s"], "answer": run["answer"]})
        print(f"#{rows[-1]['run_no']} {q['id']} k={k} role={role} refusal={run['refusal']} {run['total_s']} с")

    for k in KS:                                                   # основной эксперимент: роль security видит весь корпус
        for q in questions:
            one(q, k, "security", "основной")
    for q in questions:                                            # проверка доступа: ответ только в документах security
        rel = q["relevant"]
        if rel and all(corpus[i]["access"] == "security" for i in rel):
            one(q, 4, "staff", "проверка доступа")

    with open(RES / "search_results.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows(rows)
    with open(RES / "manual_scores.csv", "w", newline="", encoding="utf-8-sig") as f:   # шаблон для ручной оценки 0/1/2
        w = csv.DictWriter(f, fieldnames=["run_no", "kind", "question_id", "k", "role", "answer", *CRITERIA], delimiter=";")
        w.writeheader()
        for r in rows:
            w.writerow({"run_no": r["run_no"], "kind": r["kind"], "question_id": r["question_id"], "k": r["k"],
                        "role": r["role"], "answer": r["answer"], **{c: "" for c in CRITERIA}})
    summarize(rows)


def mean(values):
    values = [v for v in values if v != ""]
    return round(st.mean(values), 3) if values else None


def summarize(rows=None):
    if rows is None:
        with open(RES / "search_results.csv", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f, delimiter=";"))
        for r in rows:
            for key in ("k", "run_no"):
                r[key] = int(r[key])
            for key in ("recall", "reciprocal_rank", "context_chars", "time_s"):
                r[key] = float(r[key]) if r[key] != "" else ""
            r["has_answer"] = r["has_answer"] == "True"
            r["refusal"] = r["refusal"] == "True"
    scores = {}
    try:
        with open(RES / "manual_scores.csv", encoding="utf-8-sig") as f:
            for s in csv.DictReader(f, delimiter=";"):
                if all(s[c].strip() != "" for c in CRITERIA):
                    scores[int(s["run_no"])] = sum(int(s[c]) for c in CRITERIA)
    except FileNotFoundError:
        pass
    summary = {"embed_model": EMBED_MODEL, "llm": LLM_MODEL, "configs": {}}
    for k in KS:
        part = [r for r in rows if r["kind"] == "основной" and r["k"] == k]
        answerable = [r for r in part if r["has_answer"]]
        noanswer = [r for r in part if not r["has_answer"]]
        manual = [scores[r["run_no"]] for r in part if r["run_no"] in scores]
        summary["configs"][f"k={k}"] = {
            "questions": len(part),
            "recall@k": mean([r["recall"] for r in answerable]),
            "mrr": mean([r["reciprocal_rank"] for r in answerable]),
            "mean_context_chars": mean([r["context_chars"] for r in part]),
            "mean_time_s": mean([r["time_s"] for r in part]),
            "mean_answer_score_of_10": mean(manual) if manual else "не заполнено",
            "auto_refusal_share_no_answer_%": round(100 * sum(1 for r in noanswer if r["refusal"]) / len(noanswer), 1) if noanswer else None,
            "invalid_citation_runs": sum(1 for r in part if r["invalid_citations"]),
        }
    (RES / "metrics.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--summary", action="store_true", help="пересчитать итоги по уже сохранённым результатам и ручным оценкам")
    args = parser.parse_args()
    summarize() if args.summary else run_all()
