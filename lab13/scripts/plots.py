"""Диаграммы по results/summary.csv.
Запуск: python scripts/plots.py [results/summary.csv] [results/charts]
Нужен matplotlib (pip install matplotlib).
"""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INTENTS = ["брендовый", "информационный", "коммерческий", "сравнительный", "риски"]
COLORS = {"Gemini": "#2a6f97", "Алиса": "#e07a3f"}


def num(v):
    try:
        return float(v)
    except ValueError:
        return None


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return {(r["system"], r["intent"]): r for r in csv.DictReader(f)}


def systems_of(data):
    return [s for s in sorted({s for s, _ in data}) if s != "ВСЕ"]


def bars(ax, data, systems, cats, metric, labels=None):
    width = 0.8 / max(len(systems), 1)
    for i, s in enumerate(systems):
        xs, hs, notes = [], [], []
        for j, c in enumerate(cats):
            r = data.get((s, c))
            v = num(r[metric]) if r else None
            xs.append(j + (i - (len(systems) - 1) / 2) * width)
            hs.append(v or 0)
            notes.append("н/д" if v is None else
                         f"{v:g}%\n{r['mentioned' if metric == 'mention_%' else 'cited']}/{r['answered']}"
                         if metric in ("mention_%", "own_citation_%") else f"{v:g}%")
        ax.bar(xs, hs, width, label=s, color=COLORS.get(s))
        for x, h, n in zip(xs, hs, notes):
            ax.text(x, h + 1.5, n, ha="center", va="bottom", fontsize=8)
    ax.set_xticks(range(len(cats)))
    ax.set_xticklabels(labels or cats)
    ax.set_ylim(0, 115)
    ax.set_ylabel("%")
    ax.legend()


def main():
    src = Path(sys.argv[1] if len(sys.argv) > 1 else "results/summary.csv")
    out = Path(sys.argv[2] if len(sys.argv) > 2 else "results/charts")
    out.mkdir(parents=True, exist_ok=True)
    data = load(src)
    systems = systems_of(data)

    fig, ax = plt.subplots(figsize=(9, 4.5))
    bars(ax, data, systems, INTENTS, "mention_%")
    ax.set_title("Mention Rate по типам запросов (подпись: доля и упоминания/успешные)")
    fig.tight_layout()
    fig.savefig(out / "mention_by_intent.png", dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5))
    segs = ["брендовые", "небрендовые"]
    bars(axes[0], data, systems, segs, "mention_%")
    axes[0].set_title("Mention Rate")
    bars(axes[1], data, systems, segs, "own_citation_%")
    axes[1].set_title("Owned Citation Rate")
    fig.suptitle("Брендовые и небрендовые запросы отдельно")
    fig.tight_layout()
    fig.savefig(out / "brand_vs_nonbrand.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    names, parts = [], []
    for s in systems + ["ВСЕ"]:
        r = data.get((s, "ИТОГО"))
        if not r:
            continue
        names.append(f"{s}\nфактов: {r['claims_checked']}")
        parts.append([int(r["claims_true"]), int(r["claims_false"]), int(r["claims_unknown"])])
    bottom = [0] * len(parts)
    for k, (lab, col) in enumerate((("верно", "#4c956c"), ("ложно", "#c0392b"),
                                     ("не подтверждено", "#b0b0b0"))):
        vals = [p[k] for p in parts]
        ax.bar(names, vals, bottom=bottom, label=lab, color=col)
        top = max(sum(p) for p in parts) or 1
        for i, v in enumerate(vals):
            if v >= top * 0.06:
                ax.text(i, bottom[i] + v / 2, str(v), ha="center", va="center", color="white")
            elif v:
                ax.text(i + 0.42, bottom[i] + v / 2, str(v), ha="left", va="center", color=col)
        bottom = [b + v for b, v in zip(bottom, vals)]
    ax.set_ylim(0, max(bottom + [1]) * 1.15)
    ax.set_ylabel("число утверждений")
    ax.set_title("Проверка фактических утверждений")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "claims.png", dpi=150)
    plt.close(fig)
    print("Диаграммы записаны в", out)


if __name__ == "__main__":
    main()
