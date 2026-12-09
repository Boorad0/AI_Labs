"""Поиск по базе знаний. KB_MODE=simple: учебный поиск по пересечению слов (не семантический).
KB_MODE=rag: поиск из ЛР 9 (фрагменты, эмбеддинги bge-m3, плотный поиск), интерфейс функции тот же."""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOP_K = 3
CHUNK_SIZE, CHUNK_OVERLAP, RAG_MODE = 600, 100, "dense"   # базовая конфигурация ЛР 9
STOP = {"как", "что", "какой", "для", "при", "или", "про", "найди", "инструкцию", "инструкция", "о", "об", "на", "по"}
_index = {}


def kb_file():
    return os.getenv("KB_FILE", "data/kb.jsonl")


def _docs(path):
    return [json.loads(x) for x in (ROOT / path).read_text(encoding="utf-8").splitlines() if x.strip()]


def _stems(text):
    return {w[:5] for w in re.findall(r"[a-zа-яё0-9]+", text.lower()) if len(w) > 2 and w not in STOP}


def _simple(query):
    q = _stems(query)
    scored = []
    for d in _docs(kb_file()):
        s = len(q & _stems(d["title"] + " " + d["text"]))
        if s:
            scored.append((s, d))
    scored.sort(key=lambda x: (-x[0], x[1]["doc_id"]))
    return [{"doc_id": d["doc_id"], "text": d["text"]} for _, d in scored[:TOP_K]]


def _rag(query):
    sys.path.insert(0, str(ROOT / "src" / "rag09"))
    from search import Index, retrieve
    from common import read_jsonl
    if "idx" not in _index:
        _index["idx"] = Index(read_jsonl("data/corpus.jsonl"), CHUNK_SIZE, CHUNK_OVERLAP)
    res = retrieve(_index["idx"], query, k=TOP_K, mode=RAG_MODE, role="staff")
    return [{"doc_id": c["chunk_id"], "text": c["text"]} for c in res["chunks"]]


def search(query):
    """Возвращает список {doc_id, text}. В режиме rag роль staff: закрытые документы не выдаются."""
    return _rag(query) if os.getenv("KB_MODE", "simple") == "rag" else _simple(query)
