"""Обращение к модели через родной API Ollama (POST /api/chat). Ответ приводится к простому виду:
{"content": str, "tool_calls": [{"id", "name", "arguments"}]}, где arguments это JSON-строка."""
import json
import os
import re
from pathlib import Path

import requests

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("LLM_MODEL", "qwen:latest")


def complete(messages, tools=None):
    """Один запрос к модели. tools передаются в формате JSON Schema, модель может предложить вызовы."""
    payload = {"model": MODEL, "messages": messages, "stream": False, "options": {"temperature": 0}}
    if tools:
        payload["tools"] = tools
    r = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=600)
    r.raise_for_status()
    msg = r.json()["message"]
    calls = []
    for i, c in enumerate(msg.get("tool_calls") or [], 1):
        args = c["function"].get("arguments", {})
        calls.append({"id": f"call_{i}", "name": c["function"]["name"],
                      "arguments": args if isinstance(args, str) else json.dumps(args, ensure_ascii=False)})
    content = re.sub(r"<think>.*?</think>", "", msg.get("content") or "", flags=re.S).strip()
    return {"content": content, "tool_calls": calls}
