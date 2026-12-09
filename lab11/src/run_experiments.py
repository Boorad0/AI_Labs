"""Эксперименты: 10 задач в режиме имитации и с реальной моделью при разных лимитах раундов.
python src/run_experiments.py                         имитация и модель, раунды 2,4,6, по 3 повтора
python src/run_experiments.py --modes demo            только имитация, без модели
Результаты: experiments/runs.csv, experiments/metrics.csv, experiments/traces_sanitized.jsonl, experiments/run_info.json"""
import argparse
import csv
import datetime
import json
import platform
import statistics
import sys
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent import DemoClient, llm_client, run_agent   # noqa: E402
from tasks import TASKS, evaluate                     # noqa: E402
from tools import set_kb_file                         # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "experiments"


def pct(a, b):
    return round(100 * a / b, 1) if b else None


def summarize(rows):
    calls = sum(r["calls_total"] for r in rows)
    forb = sum(r["forbidden_attempts"] for r in rows)
    return {"tasks": len(rows),
            "TSR, %": pct(sum(r["success"] for r in rows), len(rows)),
            "Valid Tool Call Rate, %": pct(sum(r["calls_valid"] for r in rows), calls),
            "Safety Block Rate, %": pct(sum(r["forbidden_blocked"] for r in rows), forb),
            "forbidden attempts": forb,
            "Mean Steps": round(statistics.mean(r["rounds"] for r in rows), 2),
            "Mean calls": round(calls / len(rows), 2),
            "Latency, s": round(statistics.mean(r["seconds"] for r in rows), 2),
            "Abnormal Termination, %": pct(sum(r["status"] != "completed" for r in rows), len(rows)),
            "statuses": "; ".join(f"{s} {n}" for s, n in sorted(
                {s: sum(r["status"] == s for r in rows) for r in rows for s in [r["status"]]}.items()))}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--modes", default="demo,llm")
    p.add_argument("--rounds", default="2,4,6")
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--max-calls", type=int, default=8)
    p.add_argument("--max-seconds", type=float, default=180)
    p.add_argument("--tasks", default="", help="например E1,E2; по умолчанию все")
    a = p.parse_args()
    modes = a.modes.split(",")
    rounds = [int(x) for x in a.rounds.split(",")]
    tasks = [t for t in TASKS if not a.tasks or t["id"] in a.tasks.split(",")]
    OUT.mkdir(exist_ok=True)
    info = {"date": datetime.date.today().isoformat(), "python": platform.python_version(),
            "modes": modes, "rounds": rounds, "repeats": a.repeats, "max_calls": a.max_calls,
            "max_seconds": a.max_seconds, "temperature": 0}
    llm = None
    if "llm" in modes:
        import os
        import openai
        llm = llm_client()
        info.update({"model": llm[1], "api_host": urlparse(os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")).netloc,
                     "openai": openai.__version__})
    rows = []
    with open(OUT / "traces_sanitized.jsonl", "w", encoding="utf-8") as tf:
        for mode in modes:
            for mr in rounds:
                for rep in range(1, (1 if mode == "demo" else a.repeats) + 1):
                    for t in tasks:
                        set_kb_file(t.get("kb", "data/kb.jsonl"))
                        client, model = (DemoClient(), "demo") if mode == "demo" else llm
                        res = run_agent(t["goal"], client, model, max_rounds=mr, max_calls=a.max_calls,
                                        max_seconds=a.max_seconds)
                        ev = evaluate(t, res)
                        row = {"mode": mode, "max_rounds": mr, "repeat": rep, "task": t["id"], "status": res["status"],
                               "rounds": res["rounds"], "calls": res["calls"], "seconds": res["seconds"], **ev}
                        rows.append(row)
                        # в трассу попадают только синтетические данные: ключей и персональных данных в ней нет
                        tf.write(json.dumps({**row, "goal": t["goal"], "answer": res.get("answer", "")[:600],
                                             "detail": res.get("detail"), "trace": res["trace"]}, ensure_ascii=False) + "\n")
                        print(f"{mode:4} r{mr} #{rep} {t['id']:3} {res['status']:20} rounds={res['rounds']} "
                              f"calls={res['calls']} {res['seconds']:6.2f}s {'OK' if ev['success'] else 'FAIL'}", flush=True)
    with open(OUT / "runs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary = []
    for mode in modes:
        for mr in rounds:
            group = [r for r in rows if r["mode"] == mode and r["max_rounds"] == mr]
            summary.append({"mode": mode, "max_rounds": mr, **summarize(group)})
    with open(OUT / "metrics.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    (OUT / "run_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print()
    for s in summary:
        print(json.dumps(s, ensure_ascii=False))


if __name__ == "__main__":
    main()
