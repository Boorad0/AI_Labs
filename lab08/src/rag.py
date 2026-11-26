"""Полный RAG: вопрос -> поиск -> контекст -> LLM -> ответ с источниками. Каждый запуск пишется в results/runs.jsonl.
Запуск: python src/rag.py "Как долго хранятся журналы событий серверов?" --k 4 --role security"""
import argparse
import json
import time

from common import LLM_MODEL, ROOT, TOP_K
from llm import llm_chat
from prompt import SYSTEM_PROMPT, build_context, check_citations, is_refusal
from retrieve import ROLE_ACCESS, retrieve


def generate_answer(question, context):
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"CONTEXT:\n{context}\n\nQUESTION:\n{question}"}]
    return llm_chat(messages)


def rag_answer(question, k=TOP_K, role="security", log=True):
    t0 = time.perf_counter()
    retrieved = retrieve(question, k=k, role=role)
    t1 = time.perf_counter()
    context = build_context(retrieved)
    answer, _ = generate_answer(question, context)
    t2 = time.perf_counter()
    run = {"question": question, "k": k, "role": role, "llm": LLM_MODEL,
           "retrieved": retrieved, "context_chars": len(context), "answer": answer,
           "citations": check_citations(answer, len(retrieved)), "refusal": is_refusal(answer),
           "retrieve_s": round(t1 - t0, 3), "generate_s": round(t2 - t1, 3), "total_s": round(t2 - t0, 3)}
    if log:
        with open(ROOT / "results" / "runs.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(run, ensure_ascii=False) + "\n")
    return run


def sources_block(run):
    """Источники строит приложение из метаданных найденных фрагментов, а не модель."""
    return "\n".join(f"[S{i}] {r['source']}, {r['section']} (id {r['chunk_id']}, сходство {r['score']}): {r['text']}"
                     for i, r in enumerate(run["retrieved"], start=1))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--k", type=int, default=TOP_K)
    parser.add_argument("--role", choices=list(ROLE_ACCESS), default="security")
    args = parser.parse_args()
    run = rag_answer(args.question, args.k, args.role)
    print("ОТВЕТ:\n" + run["answer"])
    print("\nФРАГМЕНТЫ, ПЕРЕДАННЫЕ МОДЕЛИ:\n" + sources_block(run))
    print(f"\nссылки в ответе: {run['citations']}, отказ: {run['refusal']}, время: {run['total_s']} с")


if __name__ == "__main__":
    main()
