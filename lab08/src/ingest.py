"""Шаг подготовки: считает эмбеддинги фрагментов корпуса и сохраняет их в results/corpus_vectors.npy.
Запуск: python src/ingest.py"""
import json
import time

import numpy as np

from common import EMBED_MODEL, ROOT, embed, read_jsonl

REQUIRED = ("chunk_id", "text", "source")


def main():
    corpus = read_jsonl("corpus.jsonl")
    for d in corpus:
        missing = [f for f in REQUIRED if not d.get(f)]
        if missing:
            raise SystemExit(f"{d.get('chunk_id')}: нет обязательных полей {missing}")
    embed(["прогрев"])                                   # первый запрос загружает модель, в замер не входит
    start = time.perf_counter()
    vectors = embed([d["text"] for d in corpus])
    seconds = time.perf_counter() - start
    (ROOT / "results").mkdir(exist_ok=True)
    np.save(ROOT / "results" / "corpus_vectors.npy", vectors)
    info = {"model": EMBED_MODEL, "chunks": len(corpus), "dimension": int(vectors.shape[1]),
            "normalized": True, "build_time_s": round(seconds, 3)}
    (ROOT / "results" / "index_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print(info)


if __name__ == "__main__":
    main()
