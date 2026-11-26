"""Общие функции: настройки, чтение данных, эмбеддинги и обращение к LLM через Ollama.
Для отладки без Ollama можно задать EMBED_BACKEND=fake и LLM_BACKEND=fake в .env: тогда
используются простые заглушки, результаты при этом не имеют отношения к реальным моделям."""
import hashlib
import json
import math
import os
import re
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen:latest")
EMBED_BACKEND = os.getenv("EMBED_BACKEND", "ollama")
LLM_BACKEND = os.getenv("LLM_BACKEND", "ollama")


def read_jsonl(path):
    """Читает JSONL относительно корня проекта: один JSON-объект на строку."""
    lines = (ROOT / path).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def write_jsonl(path, rows):
    (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
    with open(ROOT / path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def file_version(*paths):
    """Короткий отпечаток входных файлов, чтобы в журнале была версия корпуса и вопросов."""
    h = hashlib.sha256()
    for p in paths:
        h.update((ROOT / p).read_bytes())
    return h.hexdigest()[:8]


def _normalize(v):
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


def _fake_vector(text, dim=256):
    t = " ".join(text.lower().split())
    v = [0.0] * dim
    for n in (3, 4):
        for i in range(len(t) - n + 1):
            v[int(hashlib.md5(t[i:i + n].encode("utf-8")).hexdigest(), 16) % dim] += 1.0
    return _normalize(v)


_cache = {}


def embed(texts):
    """Возвращает список нормализованных векторов (длина 1: косинус равен скалярному произведению).
    Повторные тексты берутся из кэша процесса, чтобы не считать их заново в разных конфигурациях."""
    missing = [t for t in dict.fromkeys(texts) if t not in _cache]
    if EMBED_BACKEND == "fake":
        for t in missing:
            _cache[t] = _fake_vector(t)
    else:
        for i in range(0, len(missing), 16):
            batch = missing[i:i + 16]
            r = requests.post(f"{OLLAMA_URL}/api/embed", json={"model": EMBED_MODEL, "input": batch}, timeout=300)
            r.raise_for_status()
            for t, v in zip(batch, r.json()["embeddings"]):
                _cache[t] = _normalize(v)
    return [_cache[t] for t in texts]


def words(text):
    return re.findall(r"[a-zа-яё0-9]+", text.lower())
