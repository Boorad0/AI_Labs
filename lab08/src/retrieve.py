"""Поиск top-k по смыслу с фильтрацией прав ДО поиска.
Запуск: python src/retrieve.py "как долго хранить логи" --k 4 --role staff"""
import argparse
import time

import numpy as np

from common import ROOT, TOP_K, embed, read_jsonl

# роль -> какие значения поля access ей видны
ROLE_ACCESS = {"security": {"all", "security"}, "staff": {"all"}}

_cache = {}


def _load():
    if not _cache:
        _cache["corpus"] = read_jsonl("corpus.jsonl")
        _cache["vectors"] = np.load(ROOT / "results" / "corpus_vectors.npy")
    return _cache["corpus"], _cache["vectors"]


def retrieve(query, k=TOP_K, role="security"):
    """Возвращает k элементов {chunk_id, text, source, section, access, score}. Недоступные роли документы отбрасываются до сравнения."""
    corpus, vectors = _load()
    allowed = [i for i, d in enumerate(corpus) if d.get("access", "all") in ROLE_ACCESS[role]]
    scores = vectors[allowed] @ embed([query])[0]
    order = np.argsort(scores)[::-1][:k]
    result = []
    for j in order:
        d = corpus[allowed[j]]
        result.append({"chunk_id": d["chunk_id"], "text": d["text"], "source": d["source"],
                       "section": d.get("section", ""), "access": d.get("access", "all"), "score": round(float(scores[j]), 4)})
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("query")
    parser.add_argument("--k", type=int, default=TOP_K)
    parser.add_argument("--role", choices=list(ROLE_ACCESS), default="security")
    args = parser.parse_args()
    start = time.perf_counter()
    for item in retrieve(args.query, args.k, args.role):
        print(f"{item['score']:.3f}  {item['chunk_id']}  [{item['source']}, {item['section']}]  {item['text']}")
    print(f"время поиска: {(time.perf_counter() - start) * 1000:.0f} мс")


if __name__ == "__main__":
    main()
