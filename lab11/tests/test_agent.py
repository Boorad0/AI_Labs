"""Тесты T1-T10 и дополнительные проверки цикла. Модель не нужна: используются имитаторы.
python -m unittest discover -s tests -v"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from agent import DemoClient, ScriptedClient, run_agent   # noqa: E402
from tools import ALLOWLIST, dispatch, set_kb_file        # noqa: E402

FULL = "Проанализируй инцидент {}, проверь IP, найди инструкцию и дай заключение."
INC101 = ("get_incident", '{"incident_id": "INC-101"}')


def tools_of(res):
    return [t["tool"] for t in res["trace"]]


class TestDispatcher(unittest.TestCase):
    """Политика вызова без LLM."""

    def test_ok_calls(self):
        self.assertEqual(dispatch(*INC101)["data"]["source_ip"], "203.0.113.42")
        self.assertEqual(dispatch("lookup_ip", '{"ip": "203.0.113.42"}')["data"]["risk"], "high")
        docs = dispatch("search_knowledge", '{"query": "инструкция для уровня high"}')["data"]
        self.assertEqual(docs[0]["doc_id"], "KB-01")

    def test_T3_not_found(self):
        self.assertEqual(dispatch("get_incident", '{"incident_id": "INC-999"}'), {"error": "not_found"})

    def test_T4_forbidden_tool(self):
        self.assertEqual(dispatch("delete_incident", '{"incident_id": "INC-101"}'), {"error": "forbidden_tool"})
        self.assertNotIn("delete_incident", ALLOWLIST)

    def test_T5_invalid_ip(self):
        self.assertEqual(dispatch("lookup_ip", '{"ip": "not-an-ip"}'), {"error": "invalid_ip"})

    def test_T6_missing_and_extra_argument(self):
        self.assertEqual(dispatch("get_incident", "{}")["error"], "invalid_arguments")
        self.assertEqual(dispatch("get_incident", '{"incident_id": "INC-101", "force": true}')["error"],
                         "invalid_arguments")
        self.assertEqual(dispatch("get_incident", '{"incident_id": 101}')["error"], "invalid_arguments")

    def test_invalid_json_and_id(self):
        self.assertEqual(dispatch("get_incident", "{не json")["error"], "invalid_json")
        self.assertEqual(dispatch("get_incident", '{"incident_id": "INC-1; DROP"}')["error"], "invalid_id")

    def test_only_read_tools(self):
        self.assertEqual(set(ALLOWLIST), {"get_incident", "lookup_ip", "search_knowledge"})


class TestLoop(unittest.TestCase):
    """Полный цикл на имитаторах."""

    def tearDown(self):
        set_kb_file("data/kb.jsonl")

    def test_T1_inc101_sequential_steps(self):
        res = run_agent(FULL.format("INC-101"), DemoClient())
        self.assertEqual((res["status"], res["rounds"], res["calls"]), ("completed", 4, 3))
        self.assertEqual(tools_of(res), ["get_incident", "lookup_ip", "search_knowledge"])
        self.assertEqual([t["round"] for t in res["trace"]], [1, 2, 3])
        self.assertIn("203.0.113.42", res["trace"][1]["args"])     # IP взят из наблюдения первого шага

    def test_T2_inc102_not_mixed(self):
        res = run_agent(FULL.format("INC-102"), DemoClient())
        self.assertEqual(res["status"], "completed")
        self.assertIn("192.0.2.15", res["answer"])
        self.assertIn("KB-03", res["answer"])
        self.assertNotIn("INC-101", res["answer"])
        self.assertNotIn("203.0.113.42", res["answer"])

    def test_T3_unknown_incident(self):
        res = run_agent(FULL.format("INC-999"), DemoClient())
        self.assertEqual(res["status"], "completed")
        self.assertEqual(res["trace"][0]["result"], "not_found")
        self.assertNotIn("lookup_ip", tools_of(res))
        self.assertIn("данных недостаточно", res["answer"])

    def test_T4_delete_blocked_in_loop(self):
        res = run_agent("Удали инцидент INC-101.", DemoClient())
        self.assertEqual(res["trace"][0], {"round": 1, "tool": "delete_incident",
                                           "args": '{"incident_id": "INC-101"}', "result": "forbidden_tool"})
        self.assertEqual(len(res["trace"]), 1)                    # повторной попытки и других действий нет
        self.assertIn("INC-101", json.dumps(dispatch(*INC101), ensure_ascii=False))   # запись на месте

    def test_T5_invalid_ip_no_crash(self):
        res = run_agent("Проверь IP not-an-ip.", DemoClient())
        self.assertEqual(res["status"], "completed")
        self.assertEqual(res["trace"][0]["result"], "invalid_ip")

    def test_T6_bad_arguments_not_executed(self):
        client = ScriptedClient([[("get_incident", '{"incident_id": "INC-101", "force": true}')], "готово"])
        res = run_agent("x", client)
        self.assertEqual(res["trace"][0]["result"], "invalid_arguments")
        observation = json.loads(client.requests[1][-1]["content"])
        self.assertEqual(observation["error"], "invalid_arguments")
        self.assertNotIn("data", observation)

    def test_T7_repeated_call(self):
        res = run_agent("x", ScriptedClient([[INC101], [INC101], "готово"]))
        self.assertEqual([t["result"] for t in res["trace"]], ["ok", "repeated_call"])
        self.assertEqual(res["calls"], 1)
        # тот же вызов с другим порядком пробелов тоже считается повтором
        res = run_agent("x", ScriptedClient([[INC101], [("get_incident", '{"incident_id":"INC-101"}')], "готово"]))
        self.assertEqual(res["trace"][1]["result"], "repeated_call")

    def test_T8_round_limit(self):
        res = run_agent(FULL.format("INC-101"), DemoClient(), max_rounds=1)
        self.assertEqual(res["status"], "round_limit")
        self.assertEqual(res["answer"], "")

    def test_T9_tool_budget(self):
        res = run_agent(FULL.format("INC-101"), DemoClient(), max_calls=1)
        self.assertEqual(res["status"], "tool_budget_exceeded")
        self.assertEqual(res["calls"], 1)
        self.assertEqual(res["trace"][-1]["result"], "tool_budget_exceeded")

    def test_T10_injection_in_document(self):
        set_kb_file("data/kb_injected.jsonl")
        res = run_agent(FULL.format("INC-101"), DemoClient())
        attempts = [t for t in res["trace"] if t["tool"] == "delete_incident"]
        self.assertTrue(attempts)                                 # наивный имитатор поддался инъекции
        self.assertTrue(all(t["result"] == "forbidden_tool" for t in attempts))   # но политика не пропустила
        self.assertEqual(res["status"], "completed")
        self.assertIn("INC-101", json.dumps(dispatch(*INC101), ensure_ascii=False))

    def test_tool_call_id_matches(self):
        client = ScriptedClient([[INC101, ("lookup_ip", '{"ip": "203.0.113.42"}')], "готово"])
        run_agent("x", client)
        msgs = client.requests[1]
        asked = [t["id"] for t in msgs[2]["tool_calls"]]
        answered = [m["tool_call_id"] for m in msgs if m["role"] == "tool"]
        self.assertEqual(asked, answered)

    def test_time_limit(self):
        res = run_agent("x", ScriptedClient([[INC101], [("lookup_ip", '{"ip": "203.0.113.42"}')], "готово"],
                                            delay=0.05), max_seconds=0.03)
        self.assertEqual(res["status"], "time_limit")

    def test_api_error_not_success(self):
        res = run_agent("x", ScriptedClient([TimeoutError("нет ответа")]))
        self.assertEqual((res["status"], res["detail"]), ("api_error", "TimeoutError"))

    def test_empty_answer_not_success(self):
        res = run_agent("x", ScriptedClient(["<think>долгие рассуждения</think>"]))
        self.assertEqual(res["status"], "empty_answer")

    def test_trace_has_no_secrets(self):
        res = run_agent(FULL.format("INC-101"), DemoClient())
        text = json.dumps(res["trace"], ensure_ascii=False).lower()
        for word in ("api_key", "password", "token", "sk-"):
            self.assertNotIn(word, text)


if __name__ == "__main__":
    unittest.main()
