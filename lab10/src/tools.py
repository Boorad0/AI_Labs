"""Инструменты и их описания. Все инструменты только читают синтетические данные из data/."""
import ipaddress
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

INCIDENT_RE = re.compile(r"^INC-\d{3}$")
ALERT_RE = re.compile(r"^ALR-\d{3}$")
MAX_QUERY = 200


def _load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def get_incident(incident_id):
    if not INCIDENT_RE.match(incident_id):
        raise ValueError("incident_id должен иметь вид INC-123")
    return _load("incidents.json").get(incident_id, {"error": "not_found"})


def lookup_ip(ip):
    addr = ipaddress.ip_address(ip)          # ValueError для неверного адреса
    return _load("ip_reputation.json").get(str(addr), {"error": "not_found"})


def get_alert(alert_id):
    if not ALERT_RE.match(alert_id):
        raise ValueError("alert_id должен иметь вид ALR-123")
    return _load("alerts.json").get(alert_id, {"error": "not_found"})


def search_knowledge_base(query):
    query = query.strip()
    if not 1 <= len(query) <= MAX_QUERY:
        raise ValueError(f"query должен быть длиной от 1 до {MAX_QUERY} символов")
    from kb_search import search
    return search(query)


def _schema(name, description, prop, prop_desc):
    return {"type": "function", "function": {
        "name": name, "description": description,
        "parameters": {"type": "object", "properties": {prop: {"type": "string", "description": prop_desc}},
                       "required": [prop], "additionalProperties": False}}}


TOOLS = [
    _schema("get_incident", "Прочитать учебный инцидент по идентификатору", "incident_id", "Идентификатор вида INC-101"),
    _schema("lookup_ip", "Получить учебную оценку риска IP-адреса", "ip", "IPv4 или IPv6 адрес"),
    _schema("search_knowledge_base", "Найти фрагменты инструкций в учебной базе знаний", "query", "Текст запроса на русском языке"),
    _schema("get_alert", "Прочитать сведения об учебном оповещении по идентификатору", "alert_id", "Идентификатор вида ALR-001"),
]

# реестр: имя -> (функция, имя единственного параметра). Других вызываемых функций нет.
REGISTRY = {
    "get_incident": (get_incident, "incident_id"),
    "lookup_ip": (lookup_ip, "ip"),
    "search_knowledge_base": (search_knowledge_base, "query"),
    "get_alert": (get_alert, "alert_id"),
}
