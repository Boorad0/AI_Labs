"""Обращение к локальной LLM через Ollama (/api/chat). Поставщик вынесен сюда, чтобы RAG-логика от него не зависела."""
import re

import requests

from common import LLM_MODEL, OLLAMA_URL


def llm_chat(messages, model=None, temperature=0.0):
    """Возвращает (ответ, секунды генерации). Рассуждения модели (thinking) отбрасываются, в ответ идёт только итоговый текст."""
    model = model or LLM_MODEL
    payload = {"model": model, "messages": messages, "stream": False, "think": False,
               "options": {"temperature": temperature}}
    r = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=600)
    if r.status_code == 400 and "think" in r.text.lower():     # старая версия Ollama без параметра think
        payload.pop("think")
        r = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=600)
    r.raise_for_status()
    data = r.json()
    text = data["message"]["content"]
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
    return text, round(data.get("total_duration", 0) / 1e9, 3)
