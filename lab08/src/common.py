"""Общие функции: чтение данных, эмбеддинги через Ollama, настройки из .env."""
import json
import os
from pathlib import Path

import numpy as np
import requests
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen:latest")
TOP_K = int(os.getenv("TOP_K", "4"))


def read_jsonl(name):
    """Читает data/<name>: по одному JSON-объекту в строке."""
    lines = (ROOT / "data" / name).read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def embed(texts):
    """Матрица N x D с нормализованными векторами (как в ЛР 7). Тексты уходят в Ollama пачками по 16."""
    vectors = []
    for i in range(0, len(texts), 16):
        answer = requests.post(f"{OLLAMA_URL}/api/embed",
                               json={"model": EMBED_MODEL, "input": texts[i:i + 16]}, timeout=300)
        answer.raise_for_status()
        vectors += answer.json()["embeddings"]
    matrix = np.array(vectors, dtype=np.float32)
    return matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
