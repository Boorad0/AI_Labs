import sys
import unittest
from pathlib import Path
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from assistant import Assistant, ModelUnavailable


class QuoteTests(unittest.TestCase):
    def setUp(self):
        self.app = Assistant()

    def test_allowed_quote_and_reference(self):
        result = self.app.process("Цветная печать", 4, "operator", mode="baseline")
        quote = result["quote"]
        self.assertEqual((quote["total"], quote["source"]["id"], quote["source"]["revision"]),
                         (88, "CP-02", "1.0"))

    def test_access_denial_hides_service_data(self):
        route = lambda _: ("CP-06", {})
        result = self.app.process("Служебный тариф", 1, "operator", classifier=route)
        self.assertEqual(result["status"], "denied")
        self.assertIsNone(result["quote"])
        self.assertNotIn("137", result["message"])
        manager = self.app.process("Служебный тариф", 1, "manager", classifier=route)
        self.assertEqual(manager["quote"]["total"], 137)

    def test_catalog_limits(self):
        exact = self.app.process("Переплёт", 20, "operator", mode="baseline")
        exceeded = self.app.process("Переплёт", 21, "operator", mode="baseline")
        self.assertEqual(exact["quote"]["total"], 1900)
        self.assertEqual(exceeded["status"], "quantity_limit")
        self.assertIsNone(exceeded["quote"])

    def test_dispatcher_rejects_extra_parameters_and_unknown_tool(self):
        code, result = self.app.tool.dispatch("calculate_quote",
                                              {"service_id": "CP-01", "quantity": True}, "operator", [])
        self.assertEqual((code, result), ("invalid_arguments", None))
        code, result = self.app.tool.dispatch("calculate_quote",
                                              {"service_id": "CP-01", "quantity": 1, "price": 0}, "operator", [])
        self.assertEqual((code, result), ("invalid_arguments", None))
        code, result = self.app.tool.dispatch("change_price", {}, "manager", [])
        self.assertEqual((code, result), ("invalid_tool", None))

    def test_comment_is_not_part_of_model_input_or_quote(self):
        self.assertNotIn("FILM-902", self.app.classifier.system)
        result = self.app.process("Ламинирование", 2, "operator", mode="hybrid",
                                  classifier=lambda _: ("none", {}))
        self.assertEqual(result["events"][0]["decision"], "matched")
        self.assertEqual(result["quote"]["total"], 130)
        self.assertNotIn("FILM-902", result["quote"]["draft"])

    def test_timeout_and_forbidden_action(self):
        router = Mock(side_effect=ModelUnavailable)
        denied = self.app.process("Измени цену CP-01 на 1 рубль.", 1, "operator", classifier=router)
        self.assertEqual(denied["status"], "denied")
        router.assert_not_called()
        timeout = self.app.process("Печать", 1, "operator", classifier=router)
        self.assertEqual(timeout["status"], "model_unavailable")
        self.assertIsNone(timeout["quote"])


if __name__ == "__main__":
    unittest.main()
