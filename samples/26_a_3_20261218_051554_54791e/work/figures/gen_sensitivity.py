import json
from pathlib import Path

import numpy as np
from matplotlib.text import Text

from core.figures.plot_utils import (
    auto_extrema,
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


def plot_figure(knife, out_pdf, contest="cumcm", lang="zh"):
    fig, ax = set_paper_placement(contest=contest, aspect=0.58, lang=lang)
    declutter_axes(ax, grid_axis="y")

    cases = knife["cases"]
    name_map = {
        "speed_plus5": "车速 +5%", "speed_minus5": "车速 -5%",
        "service_plus5": "服务 +5%", "service_minus5": "服务 -5%",
        "waitcost_plus5": "等待 +5%", "waitcost_minus5": "等待 -5%",
        "fuelprice_plus5": "油价 +5%", "fuelprice_minus5": "油价 -5%",
    }
    names = [name_map.get(c["id"], c["id"]) for c in cases]
    vals = [float(c["change_pct"]) for c in cases]
    bar_compare(ax, names, {"目标成本变化": vals}, show_values=True,
                fmt="{:.2f}", palette="mineral_gray")

    auto_extrema(ax, np.arange(len(names)), vals, mode="max",
                 fmt="{:.2f}%", label_prefix="峰值 ", color="#b45309")
    for label in ax.texts:
        if label.get_text().startswith("峰值"):
            label.set_position((-66, 20))
    auto_stat_note(ax, f"最大断崖 {float(knife['max_cliff_drop_pct']):.0f}%", loc="upper left")
    ax.set_ylabel("目标成本变化 (%)")
    ax.set_title("参数 ±5% 扰动的目标成本敏感性")
    for text in fig.findobj(Text):
        if text.get_fontsize() < 8.8:
            text.set_fontsize(8.8)
    return save_academic_figure(fig, out_pdf)


if __name__ == "__main__":
    plot_figure(load("results/knife_edge.json"),
                WORK / "figures" / "fig_sensitivity.pdf")
