"""Необязательная интеграция с реальной LLM через совместимый Chat Completions API (Ollama /v1).
Ключ берётся только из переменной окружения или .env, в код и журналы не попадает."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env():
    path = ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def llm_client():
    from openai import OpenAI
    load_env()
    client = OpenAI(base_url=os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),
                    api_key=os.getenv("LLM_API_KEY", "ollama"),
                    timeout=float(os.getenv("LLM_TIMEOUT", "120")), max_retries=0)
    return client, os.getenv("LLM_MODEL", "qwen:latest")
