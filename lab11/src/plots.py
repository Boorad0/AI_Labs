"""Два графика по experiments/metrics.csv: успешность при разных лимитах раундов, задержка и число вызовов.
python src/plots.py  ->  experiments/figures/tsr_by_rounds.png, experiments/figures/latency_calls.png"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "experiments" / "figures"
NAMES = {"demo": "Имитация (--demo)", "llm": "Реальная LLM"}


def main():
    rows = list(csv.DictReader(open(ROOT / "experiments" / "metrics.csv", encoding="utf-8")))
    FIG.mkdir(parents=True, exist_ok=True)
    modes = list(dict.fromkeys(r["mode"] for r in rows))

    fig, ax = plt.subplots(figsize=(7, 4.5))
    for m in modes:
        rr = [r for r in rows if r["mode"] == m]
        ax.plot([int(r["max_rounds"]) for r in rr], [float(r["TSR, %"]) for r in rr], marker="o", label=NAMES.get(m, m))
    ax.set_xlabel("Лимит раундов max_rounds")
    ax.set_ylabel("TSR, %")
    ax.set_ylim(0, 105)
    ax.set_xticks(sorted({int(r["max_rounds"]) for r in rows}))
    ax.grid(alpha=0.3)
    ax.legend()
    ax.set_title("Успешность задач при разных лимитах раундов")
    fig.tight_layout()
    fig.savefig(FIG / "tsr_by_rounds.png", dpi=150)

    labels = [f"{NAMES.get(r['mode'], r['mode'])}\nr={r['max_rounds']}" for r in rows]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.5))
    a1.bar(labels, [float(r["Latency, s"]) for r in rows], color="#4C72B0")
    a1.set_ylabel("Среднее время, с")
    a1.set_title("Задержка до итогового статуса")
    a2.bar(labels, [float(r["Mean calls"]) for r in rows], color="#DD8452", label="вызовы инструментов")
    a2.plot(labels, [float(r["Mean Steps"]) for r in rows], "ko-", label="раунды модели")
    a2.set_title("Вызовы и раунды на задачу")
    a2.legend()
    for a in (a1, a2):
        a.tick_params(axis="x", labelsize=8)
        a.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "latency_calls.png", dpi=150)
    print("графики сохранены в", FIG)


if __name__ == "__main__":
    main()
