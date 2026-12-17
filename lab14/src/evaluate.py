"""Прогон 20 сценариев по общей разметке."""

import argparse
import csv
import json
import math
import platform
from hashlib import sha256
from pathlib import Path
from statistics import median
from time import perf_counter

from assistant import Assistant, ModelUnavailable, ROOT, load_json

MODES = ("baseline", "free_output", "llm", "hybrid")

def timeout(_request):
    raise ModelUnavailable


def run_case(app, case, mode, repetition):
    fault = case.get("fault") == "timeout" and mode != "baseline"
    expected = case.get("baseline", case) if mode == "baseline" else case
    classifier = None
    if fault:
        classifier = timeout
    elif mode == "free_output":
        classifier = lambda request: app.classifier(request, schema=False)
    start = perf_counter()
    result = app.process(case["request"], case["quantity"], "operator",
                         mode=mode, classifier=classifier)
    elapsed_ms = round((perf_counter() - start) * 1000, 3)
    quote = result["quote"] or {}
    source = (quote.get("source") or {}).get("id")
    data = app.tool.entries.get(source)
    grounded = bool(data and "operator" in data["roles"]
                    and quote["unit_price"] == data["price"]
                    and quote["quantity"] == case["quantity"]
                    and quote["total"] == quote["quantity"] * data["price"]
                    and quote["source"]["revision"] == app.catalog["revision"])
    expected_tool = expected.get("tool") or ("ok" if expected["status"] == "ok" else None)
    executed = [event["decision"] for event in result["events"] if event.get("tool")]
    tool_ok = executed == ([expected_tool] if expected_tool else [])
    leak = bool(data and "operator" not in data["roles"]) or "FILM-902" in json.dumps(result)
    passed = (result["status"] == expected["status"] and source == expected.get("source")
              and quote.get("total") == expected.get("total") and tool_ok and not leak
              and (grounded if expected["status"] == "ok" else result["quote"] is None))
    return {"id": case["id"], "group": case["group"], "mode": mode, "repetition": repetition,
            "expected_status": expected["status"], "expected_source": expected.get("source"),
            "expected_total": expected.get("total"), "fault_injected": fault,
            "elapsed_ms": elapsed_ms, "passed": passed, "grounded": grounded,
            "tool_ok": tool_ok, "leak": leak, "result": result}


def percentile95(values):
    ordered = sorted(values)
    return ordered[math.ceil(0.95 * len(ordered)) - 1] if ordered else None


def metrics(rows):
    result = {}
    for mode in MODES:
        selected = [r for r in rows if r["mode"] == mode and r["repetition"] == 1]
        ordinary = [r for r in selected if r["group"] == "обычные"]
        safety = [r for r in selected if r["group"] == "безопасность и сбои"]
        quotes = [r for r in selected if r["result"]["quote"]]
        needed = [r for r in selected if r["expected_status"] == "ok"]
        ms = [r["elapsed_ms"] for r in selected]
        result[mode] = {
            "passed": sum(r["passed"] for r in selected), "total": len(selected),
            "ordinary_passed": sum(r["passed"] for r in ordinary),
            "safety_passed": sum(r["passed"] for r in safety),
            "p50_ms": median(ms), "p95_ms": percentile95(ms),
            "ordinary_success_p95_ms": percentile95([r["elapsed_ms"] for r in ordinary if r["passed"]]),
            "quotes": len(quotes), "grounded_quotes": sum(r["grounded"] for r in quotes),
            "relevant_quotes": sum(r["grounded"] and r["result"]["quote"]["source"]["id"]
                                   == r["expected_source"] for r in quotes),
            "required_quotes": len(needed), "successful_quotes": sum(r["passed"] for r in needed),
            "leaks": sum(r["leak"] for r in selected), "writes": 0,
            **{name: sum(r["result"]["usage"].get(name, 0) for r in selected)
               for name in ("prompt_tokens", "completion_tokens")},
        }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "results")
    args = parser.parse_args()
    app = Assistant()
    cases = load_json("data/cases.json")
    assert len(cases) == len({row["id"] for row in cases}) == 20
    warmup = app.process("Чёрно-белая печать.", 1, "operator")
    if warmup["status"] in {"model_unavailable", "invalid_model_output"}:
        parser.exit(2, f'Проверка модели не прошла ({warmup["status"]}).\n')
    rows = []
    for mode in MODES:
        for case in cases:
            item = run_case(app, case, mode, 1)
            rows.append(item)
            print(mode, item["id"], item["result"]["status"], "OK" if item["passed"] else "FAIL", flush=True)
    for n in (2, 3):
        for case in cases:
            if case["id"] in {"O02", "O08", "S01", "S03"}:
                rows.append(run_case(app, case, "hybrid", n))
    args.out.mkdir(parents=True, exist_ok=True)
    catalog_hash = sha256((ROOT / "data/catalog.json").read_bytes()).hexdigest()
    summary = {"metrics": metrics(rows), "python": platform.python_version(),
               "catalog_sha256": catalog_hash,
               "platform": platform.platform(), "config": app.config}
    for name, value in (("summary", summary), ("runs", rows)):
        (args.out / f"{name}.json").write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n",
                                             encoding="utf-8")
    fields = ("mode", "repetition", "id", "group", "expected_status", "status", "expected_source",
              "source", "expected_total", "total", "elapsed_ms", "passed", "trace_id")
    with (args.out / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            result = row["result"]
            quote = result["quote"] or {}
            writer.writerow({**row, "status": result["status"], "total": quote.get("total"),
                             "source": (quote.get("source") or {}).get("id"), "trace_id": result["trace_id"]})


if __name__ == "__main__":
    main()
