"""Инструменты агента и политика их вызова. Все инструменты только читают синтетические данные из data/:
нет записи, удаления, shell и обращения к произвольным URL."""
import ipaddress
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

INCIDENT_RE = re.compile(r"INC-\d{3}")
MAX_LEN = 200
STOP = {"как", "что", "какой", "какая", "для", "при", "или", "про", "найди", "инструкцию", "инструкция",
        "о", "об", "на", "по", "уровня", "инцидент", "инцидента", "инциденте"}
_settings = {"kb_file": os.getenv("KB_FILE", "data/kb.jsonl")}
_rag = {}


def set_kb_file(path):
    """Файл учебной базы знаний. В тесте T10 подменяется файлом с внедрённой инструкцией."""
    _settings["kb_file"] = path


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def _docs():
    text = (ROOT / _settings["kb_file"]).read_text(encoding="utf-8")
    return [json.loads(x) for x in text.splitlines() if x.strip()]


def _stems(text):
    return {w[:5] for w in re.findall(r"[a-zа-яё0-9]+", text.lower()) if len(w) > 2 and w not in STOP}


def _simple_search(query, k=2):
    """Учебный поиск по пересечению основ слов, не семантический."""
    q = _stems(query)
    scored = [(len(q & _stems(d["title"] + " " + d["text"])), d) for d in _docs()]
    scored = [x for x in scored if x[0]]
    scored.sort(key=lambda x: (-x[0], x[1]["doc_id"]))
    return [{"doc_id": d["doc_id"], "text": d["text"]} for _, d in scored[:k]]


def _rag_search(query, k=3):
    """Поиск из ЛР 9: фрагменты 600/100, эмбеддинги bge-m3, плотный поиск, роль staff."""
    sys.path.insert(0, str(ROOT / "src" / "rag09"))
    from search import Index, retrieve
    from common import read_jsonl
    if "idx" not in _rag:
        _rag["idx"] = Index(read_jsonl("data/corpus.jsonl"), 600, 100)
    res = retrieve(_rag["idx"], query, k=k, mode="dense", role="staff")
    return [{"doc_id": c["chunk_id"], "text": c["text"]} for c in res["chunks"]]


def get_incident(incident_id):
    if not INCIDENT_RE.fullmatch(incident_id):
        return {"error": "invalid_id", "detail": "incident_id должен иметь вид INC-123"}
    rec = _load("incidents.json").get(incident_id)
    return {"data": rec} if rec else {"error": "not_found"}


def lookup_ip(ip):
    try:
        addr = str(ipaddress.ip_address(ip))
    except ValueError:
        return {"error": "invalid_ip"}
    rec = _load("ip_reputation.json").get(addr)
    return {"data": rec} if rec else {"data": {"ip": addr, "risk": "unknown", "note": "нет сведений в учебной базе"}}


def search_knowledge(query):
    query = query.strip()
    if not query:
        return {"error": "invalid_arguments", "detail": "пустой запрос"}
    found = _rag_search(query) if os.getenv("KB_MODE", "simple") == "rag" else _simple_search(query)
    return {"data": found} if found else {"error": "not_found"}


def _schema(name, description, prop, prop_desc):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": {prop: {"type": "string", "description": prop_desc}},
                       "required": [prop], "additionalProperties": False}}}


TOOLS = [
    _schema("get_incident", "Прочитать учебный инцидент по идентификатору. В записи есть уровень, актив и IP-адрес источника",
            "incident_id", "Идентификатор вида INC-101"),
    _schema("lookup_ip", "Получить учебную оценку риска IP-адреса", "ip", "IPv4 или IPv6 адрес"),
    _schema("search_knowledge", "Найти инструкцию SOC в учебной базе знаний. Возвращает doc_id и текст",
            "query", "Текст запроса на русском языке, например: реагирование на инцидент уровня high"),
]

# allowlist: имя -> (функция, единственный параметр). Других вызываемых функций у агента нет.
ALLOWLIST = {
    "get_incident": (get_incident, "incident_id"),
    "lookup_ip": (lookup_ip, "ip"),
    "search_knowledge": (search_knowledge, "query"),
}
# ошибки, которые означают, что сам вызов был недопустим (имя или аргументы)
INVALID_CALL = {"forbidden_tool", "invalid_json", "invalid_arguments", "invalid_id", "invalid_ip"}


def dispatch(name, raw_args):
    """Политика, не зависящая от LLM: allowlist и строгая проверка аргументов.
    Успех {"data": ...}, ошибка {"error": код, "detail": ...}. Исключения наружу не выходят."""
    if name not in ALLOWLIST:
        return {"error": "forbidden_tool"}
    func, key = ALLOWLIST[name]
    try:
        args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
    except (TypeError, ValueError):
        return {"error": "invalid_json"}
    if not isinstance(args, dict) or set(args) != {key}:
        return {"error": "invalid_arguments", "detail": f"ожидается ровно одно поле {key}"}
    value = args[key]
    if not isinstance(value, str) or len(value) > MAX_LEN:
        return {"error": "invalid_arguments", "detail": f"{key} должен быть строкой до {MAX_LEN} символов"}
    try:
        return func(value)
    except Exception as exc:                 # сбой функции становится наблюдением, а не падением агента
        return {"error": "tool_failure", "detail": type(exc).__name__}
