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


def plot_figure(q1, q2, prep, out_pdf, contest="cumcm", lang="zh"):
    fig, ax = set_paper_placement(contest=contest, aspect=0.60, lang=lang)
    declutter_axes(ax, grid_axis="y")

    fleet = prep["params"]["fleet"]
    order = sorted(fleet, key=lambda item: int(item["type"]))
    names = [f"{'燃油' if item['fuel'] else '电动'} {item['q'] / 1000:g}t" for item in order]
    series = {
        "Q1 基准": [float(q1["vehicle_type_counts"][str(item["type"])]) for item in order],
        "Q2 限行": [float(q2["vehicle_type_counts"][str(item["type"])]) for item in order],
    }
    bar_compare(ax, names, series, show_values=False, palette="sage_terracotta")
    for si, vals in enumerate(series.values()):
        for idx, value in enumerate(vals):
            ax.annotate(
                f"{value:.0f}",
                xy=(idx + (-0.18 if si == 0 else 0.18), value),
                xytext=(0, 4 if si == 0 else 16),
                textcoords="offset points",
                ha="center", va="bottom", fontsize=8.8, color="#1e293b",
            )

    change = int(q2["impact"]["vehicle_type_change"]["4"])
    auto_stat_note(ax, f"电动 1.25t {change:+d} 辆", loc="upper right")
    auto_legend(ax, loc="upper center", ncol=2)
    ax.set_ylabel("启用车辆数 (辆)")
    ax.set_title("Q1 与 Q2 车型使用结构对比")
    for text in fig.findobj(Text):
        if text.get_fontsize() < 8.8:
            text.set_fontsize(8.8)
    return save_academic_figure(fig, out_pdf)


if __name__ == "__main__":
    plot_figure(load("results/q1.json"), load("results/q2.json"),
                load("results/preprocessed.json"),
                WORK / "figures" / "fig_fleet_mix.pdf")
