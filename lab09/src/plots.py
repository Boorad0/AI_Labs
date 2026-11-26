"""Два графика: Hit@4 и MRR от размера фрагмента; качество ответа и средняя длина контекста.
Запуск: python src/plots.py  (нужны results/summary.csv и results/answers_summary.csv)"""
import csv

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from common import ROOT

RES, FIG = ROOT / "results", ROOT / "figures"


def read(name):
    with open(RES / name, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def chunk_size_plot():
    rows = [r for r in read("summary.csv") if r["search_mode"] == "dense" and r["overlap"] == "100" and r["top_k"] == "4"]
    rows.sort(key=lambda r: int(r["chunk_size"]))
    x = [r["chunk_size"] for r in rows]
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot(x, [float(r["hit_at_k"]) for r in rows], marker="o", label="Hit@4")
    ax.plot(x, [float(r["mrr_at_k"]) for r in rows], marker="s", label="MRR")
    ax.set_xlabel("Размер фрагмента, символов (overlap 100, k = 4, dense)")
    ax.set_ylabel("Значение метрики")
    ax.set_ylim(0, 1.05)
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "metric_by_chunk_size.png", dpi=150)


def quality_context_plot():
    rows = read("answers_summary.csv")
    rows = [r for r in rows if "|staff" not in r["experiment_id"]]
    fig, ax = plt.subplots(figsize=(6, 4))
    for r in rows:                                          # подпись конфигурации вынесена в легенду, чтобы точки не путались
        ax.scatter(float(r["avg_context_chars"]), float(r["correctness_0_2"]), s=60, label=r["experiment_id"])
    ax.set_xlabel("Средняя длина контекста, символов")
    ax.set_ylabel("Средняя корректность ответа, 0-2")
    ax.set_ylim(max(0.0, min(float(r["correctness_0_2"]) for r in rows) - 0.3), 2.05)
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="lower right")
    fig.tight_layout()
    fig.savefig(FIG / "quality_vs_context.png", dpi=150)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    chunk_size_plot()
    quality_context_plot()
    print("графики сохранены в figures/")
