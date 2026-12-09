"""ЛР 11. Учебный агент SOC: только чтение учебных данных.
Проверка без модели:   python src/agent11_demo.py --self-test
Имитация цикла:        python src/agent11_demo.py --demo
Реальная модель:       python src/agent11_demo.py [--task "..."] [--max-rounds 6] [--max-calls 8] [--max-seconds 180]"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent import DEFAULTS, DemoClient, ScriptedClient, llm_client, run_agent   # noqa: E402
from tools import dispatch, set_kb_file                                          # noqa: E402

GOAL = "Проанализируй инцидент INC-101, проверь IP, найди инструкцию и дай заключение."


def self_test():
    assert dispatch("delete_incident", "{}") == {"error": "forbidden_tool"}
    assert dispatch("lookup_ip", '{"ip": "not-an-ip"}') == {"error": "invalid_ip"}
    assert dispatch("get_incident", '{"incident_id": "INC-101"}')["data"]["level"] == "high"
    assert dispatch("get_incident", '{"incident_id": "INC-101", "x": 1}')["error"] == "invalid_arguments"
    assert dispatch("get_incident", "{не json")["error"] == "invalid_json"
    r = run_agent(GOAL, DemoClient())
    assert (r["status"], r["rounds"], r["calls"]) == ("completed", 4, 3)
    assert [t["tool"] for t in r["trace"]] == ["get_incident", "lookup_ip", "search_knowledge"]
    loop = [[("get_incident", '{"incident_id": "INC-101"}')]] * 3
    assert run_agent("x", ScriptedClient(loop), max_rounds=1)["status"] == "round_limit"
    assert run_agent("x", ScriptedClient(loop), max_calls=1)["status"] == "tool_budget_exceeded"
    assert run_agent("x", ScriptedClient(loop))["trace"][1]["result"] == "repeated_call"
    print("SELF-TEST: OK")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--demo", action="store_true", help="имитация модели, без LLM")
    p.add_argument("--self-test", action="store_true")
    p.add_argument("--task", default=GOAL)
    p.add_argument("--kb", default="data/kb.jsonl", help="файл учебной базы знаний")
    p.add_argument("--max-rounds", type=int, default=DEFAULTS["max_rounds"])
    p.add_argument("--max-calls", type=int, default=DEFAULTS["max_calls"])
    p.add_argument("--max-seconds", type=float, default=DEFAULTS["max_seconds"])
    a = p.parse_args()
    if a.self_test:
        self_test()
        return
    set_kb_file(a.kb)
    client, model = (DemoClient(), "demo") if a.demo else llm_client()
    result = run_agent(a.task, client, model, a.max_rounds, a.max_calls, a.max_seconds)
    print(json.dumps({"model": model, "task": a.task, **result}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
