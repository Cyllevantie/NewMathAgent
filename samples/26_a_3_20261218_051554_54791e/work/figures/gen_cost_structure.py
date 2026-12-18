import json
from pathlib import Path

from matplotlib.text import Text

from core.figures.plot_utils import (
    auto_legend,
    auto_stat_note,
    bar_compare,
    declutter_axes,
    save_academic_figure,
    set_paper_placement,
)

WORK = Path(__file__).resolve().parents[1]


def load(rel_path):
    with (WORK / rel_path).open(encoding="utf-8-sig") as fh:
        return json.load(fh)


def plot_figure(q1, q2, out_pdf, contest="cumcm", lang="zh"):
    fig, ax = set_paper_placement(contest=contest, aspect=0.60, lang=lang)
    declutter_axes(ax, grid_axis="y")

    keys = ["startup_CNY", "fuel_cost_CNY", "electric_cost_CNY", "carbon_cost_CNY", "tw_cost_CNY"]
    names = ["启停", "燃油", "电力", "碳排", "时间窗"]
    series = {
        "Q1 基准": [float(q1["cost_breakdown"][k]) for k in keys],
        "Q2 限行": [float(q2["cost_breakdown"][k]) for k in keys],
    }
    bar_compare(ax, names, series, show_values=False, palette="slate_teal")
    for si, vals in enumerate(series.values()):
        for idx, value in enumerate(vals):
            ax.annotate(
                f"{value:.0f}",
                xy=(idx + (-0.18 if si == 0 else 0.18), value),
                xytext=(0, 4 if si == 0 else 16),
                textcoords="offset points",
                ha="center", va="bottom", fontsize=8.8, color="#1e293b",
            )

    delta = float(q2["impact"]["delta_cost_CNY"])
    auto_stat_note(ax, f"总成本 +{delta:,.0f} 元", loc="upper right")
    auto_legend(ax, loc="upper center", ncol=2)
    ax.set_ylabel("成本 (元)")
    ax.set_title("Q1 与 Q2 成本构成对比")
    for text in fig.findobj(Text):
        if text.get_fontsize() < 8.8:
            text.set_fontsize(8.8)
    return save_academic_figure(fig, out_pdf)


if __name__ == "__main__":
    plot_figure(load("results/q1.json"), load("results/q2.json"),
                WORK / "figures" / "fig_cost_structure.pdf")
