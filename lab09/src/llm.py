"""Обращение к языковой модели. Поставщик вынесен в этот файл, RAG-логика от него не зависит."""
import re

import requests

from common import LLM_BACKEND, LLM_MODEL, OLLAMA_URL, words

REFUSAL = "В предоставленных источниках недостаточно информации"


def chat(messages, temperature=0.0):
    """Возвращает ответ модели. Блок рассуждений (thinking) отбрасывается, остаётся только итоговый текст."""
    if LLM_BACKEND == "fake":
        return _fake_chat(messages)
    payload = {"model": LLM_MODEL, "messages": messages, "stream": False, "think": False,
               "options": {"temperature": temperature}}
    r = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=600)
    if r.status_code == 400 and "think" in r.text.lower():      # версия Ollama без параметра think
        payload.pop("think")
        r = requests.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=600)
    r.raise_for_status()
    text = r.json()["message"]["content"]
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()


def _fake_chat(messages):
    """Заглушка для отладки конвейера: берёт первое предложение лучшего по совпадению слов блока контекста."""
    user = messages[-1]["content"]
    context, question = user.split("\n\nQUESTION:\n")
    q = {w[:5] for w in words(question) if len(w) > 3}
    best, best_n = None, 0
    for block in context.replace("CONTEXT:\n", "").split("\n\n"):
        label = block.split(" ", 1)[0]
        n = len(q & {w[:5] for w in words(block)})
        if n > best_n:
            best, best_n = (label, block.split("\n", 1)[-1]), n
    if not best or best_n < 2:
        return REFUSAL + "."
    return best[1].split(". ")[0].strip() + " " + best[0]
