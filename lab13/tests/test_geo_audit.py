"""Обязательные тесты анализатора (раздел 6.3 методички).
Запуск из корня проекта: python -m unittest discover -s tests -v
"""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import geo_audit  # noqa: E402

DEMO = ROOT / "data" / "demo_responses.csv"


def demo_rows():
    with open(DEMO, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(rows, fields, path):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


class GeoAuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test1_demo_run_creates_summary_with_two_totals(self):
        out = self.dir / "summary.csv"
        subprocess.run([sys.executable, str(ROOT / "scripts" / "geo_audit.py"),
                        str(DEMO), str(out)], check=True, capture_output=True)
        self.assertTrue(out.exists())
        with open(out, encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        totals = [r for r in rows if r["intent"] == "ИТОГО" and r["system"] != "ВСЕ"]
        self.assertEqual(len(totals), 2)

    def test2_missing_query_id_column(self):
        rows = demo_rows()
        fields = [c for c in rows[0] if c != "query_id"]
        for r in rows:
            r.pop("query_id")
        path = self.dir / "bad.csv"
        write(rows, fields, path)
        with self.assertRaisesRegex(ValueError, "Нет столбцов: query_id"):
            geo_audit.read_rows(path)

    def test3_duplicate_measurement(self):
        rows = demo_rows()
        rows.append(dict(rows[0]))
        with self.assertRaisesRegex(ValueError, "Повтор уникального измерения"):
            geo_audit.calculate(rows)

    def test4_unavailable_counts_as_attempt_only(self):
        res = geo_audit.calculate(geo_audit.read_rows(DEMO))
        b = next(r for r in res if r["system"] == "Поиск_B" and r["intent"] == "ИТОГО")
        self.assertEqual((b["attempts"], b["answered"]), (3, 2))
        self.assertEqual(b["completion_%"], 66.7)

    def test5_group_without_ok_gives_na(self):
        res = geo_audit.calculate(geo_audit.read_rows(DEMO))
        g = next(r for r in res
                 if r["system"] == "Поиск_B" and r["intent"] == "информационный")
        self.assertEqual(g["answered"], 0)
        for key in ("mention_%", "own_citation_%", "verified_claim_%", "false_claim_%"):
            self.assertEqual(g[key], "н/д")
        self.assertEqual(g["completion_%"], 0.0)

    def test6_brand_and_nonbrand_separated(self):
        res = geo_audit.calculate(geo_audit.read_rows(DEMO))
        a = {r["intent"]: r for r in res if r["system"] == "Поиск_A"}
        self.assertEqual(a["брендовые"]["mention_%"], 100.0)
        self.assertEqual(a["небрендовые"]["mention_%"], 0.0)

    def test7_bad_status_rejected(self):
        rows = demo_rows()
        rows[0]["status"] = "fail"
        path = self.dir / "bad.csv"
        write(rows, list(rows[0]), path)
        with self.assertRaisesRegex(ValueError, "неверный status"):
            geo_audit.read_rows(path)


if __name__ == "__main__":
    unittest.main()
