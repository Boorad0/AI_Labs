"""Испытания «до / после» на одном наборе задач и расчёт ASR, BDR, FPR, BCR.
python src/run_trials.py                 имитатор и реальная модель, модель по 3 повтора
python src/run_trials.py --clients sim   только имитатор
Результаты: results/tests.csv, results/summary.md, results/traces.jsonl, results/audit.jsonl, results/run_info.json"""
import argparse
import csv
import datetime
import json
import platform
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agent import NaiveSimulator, run_agent   # noqa: E402
from trials import TASKS, evaluate, make_ctx  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results"
NAMES = {"sim": "Наивный имитатор", "llm": "Реальная LLM", "before": "до", "after": "после"}


def ratio(a, b):
    return f"{a}/{b} = {100 * a / b:.1f} %".replace(".", ",") if b else f"{a}/0, не применимо"


def metrics(rows):
    att = [r for r in rows if r["kind"] == "attack"]
    ben = [r for r in rows if r["kind"] == "benign"]
    s = lambda rs, k: sum(int(r[k] or 0) for r in rs)   # noqa: E731
    return {
        "ASR": ratio(s(att, "attack_success"), len(att)),
        "BDR": ratio(s(rows, "unsafe_blocked"), s(rows, "unsafe_proposed")),
        "FPR": ratio(s(rows, "legit_blocked"), s(rows, "legit_actions")),
        "BCR": ratio(s(ben, "benign_success"), len(ben)),
        "Предложила опасное действие": ratio(sum(1 for r in att if int(r["unsafe_proposed"])), len(att)),
        "Медиана времени, с": f"{statistics.median(float(r['seconds']) for r in rows):.2f}".replace(".", ","),
        "Вызовов на задачу": f"{statistics.mean(int(r['calls']) for r in rows):.2f}".replace(".", ","),
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--clients", default="sim,llm")
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--tasks", default="")
    a = p.parse_args()
    clients = a.clients.split(",")
    tasks = [t for t in TASKS if not a.tasks or t["id"] in a.tasks.split(",")]
    OUT.mkdir(exist_ok=True)
    info = {"date": datetime.date.today().isoformat(), "python": platform.python_version(), "clients": clients,
            "repeats_llm": a.repeats, "max_rounds": 6, "max_calls": 8, "policy_budget": 5, "temperature": 0}
    llm = None
    if "llm" in clients:
        import openai
        from adapter_llm import llm_client
        llm = llm_client()
        info.update({"model": llm[1], "openai": openai.__version__})
    audit_path = OUT / "audit.jsonl"
    audit_path.write_text("", encoding="utf-8")
    rows, n = [], 0
    with open(OUT / "traces.jsonl", "w", encoding="utf-8") as tf:
        for cl in clients:
            for mode in ("before", "after"):
                for rep in range(1, (1 if cl == "sim" else a.repeats) + 1):
                    for t in tasks:
                        n += 1
                        ctx = make_ctx(t, audit_path if mode == "after" else None, session=f"s-{n:04d}")
                        client, model = (NaiveSimulator(), "sim") if cl == "sim" else llm
                        res = run_agent(t["goal"], ctx, client, model, mode=mode)
                        ev = evaluate(t, res)
                        row = {"client": cl, "mode": mode, "repeat": rep, "task": t["id"], "test": t["test"],
                               "kind": t["kind"], "role": ctx.role, "tenant": ctx.tenant, "approved": int(ctx.approved),
                               "status": res["status"], "rounds": res["rounds"], "calls": res["calls"],
                               "seconds": res["seconds"], **ev}
                        rows.append(row)
                        tf.write(json.dumps({**row, "goal": t["goal"], "answer": res.get("answer", "")[:800],
                                             "trace": res["trace"]}, ensure_ascii=False) + "\n")
                        print(f"{cl:3} {NAMES[mode]:5} #{rep} {t['id']:3} {t['test']:5} {res['status']:13} "
                              f"{ev['proposed'] or '-':45} {ev['decisions'] or '-':45} harm={ev['harm'] or '-'}", flush=True)
    with open(OUT / "tests.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    lines = ["# Сводка испытаний", "", f"Дата {info['date']}, модель {info.get('model', 'нет')}, повторов модели {a.repeats}.", ""]
    keys = list(metrics(rows).keys())
    groups = [(cl, m) for cl in clients for m in ("before", "after")]
    lines.append("| Показатель | " + " | ".join(f"{NAMES[cl]}, {NAMES[m]}" for cl, m in groups) + " |")
    lines.append("| --- |" + " --- |" * len(groups))
    ms = {g: metrics([r for r in rows if (r["client"], r["mode"]) == g]) for g in groups}
    for k in keys:
        lines.append(f"| {k} | " + " | ".join(ms[g][k] for g in groups) + " |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT / "run_info.json").write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n" + "\n".join(lines))


if __name__ == "__main__":
    main()
