import json
from pathlib import Path

import numpy as np
from matplotlib.text import Text

from core.figures.plot_utils import (
    auto_stat_note,
    bar_compare,
    declutter_axes,
    get_palette,
    save_academic_figure,
    set_paper_placement,
)

WORK = Path(__file__).resolve().parents[1]


def load(rel_path):
    with (WORK / rel_path).open(encoding="utf-8-sig") as fh:
        return json.load(fh)


def plot_figure(q3, out_pdf, contest="cumcm", lang="zh"):
    fig, ax1 = set_paper_placement(contest=contest, aspect=0.58, lang=lang)
    declutter_axes(ax1, grid_axis="y")

    events = q3["events"]
    name_map = {
        "cancel": "订单取消", "new_order": "新订单",
        "address_change": "改址", "window_change": "时窗变更",
    }
    names = [name_map.get(e["event"], e["event"]) for e in events]
    savings = [float(e["saving_vs_no_adjust_CNY"]) for e in events]
    completion = [float(e["service_completion_rate"]) for e in events]

    bar_compare(ax1, names, {"节省额": savings}, show_values=False, palette="slate_teal")
    for idx, value in enumerate(savings):
        if value >= 0:
            ax1.text(idx, value + 4.0, f"{value:.1f}", ha="center", va="bottom",
                     fontsize=8.0, color="#1e293b")
        else:
            ax1.text(idx, value - 5.0, f"{value:.1f}", ha="center", va="top",
                     fontsize=8.0, color="#1e293b")

    ax2 = ax1.twinx()
    colors = get_palette("slate_teal")
    ax2.plot(np.arange(len(names)), completion, marker="o", linestyle="--",
             color=colors[3], linewidth=1.6, markersize=5.5, label="完成率", zorder=6)
    ax2.set_ylim(0.0, 1.35)
    ax2.set_ylabel("服务完成率")
    ax2.tick_params(top=False, right=False)
    ax2.spines["top"].set_visible(False)

    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, loc="upper center", ncol=2,
               fontsize=8.5, frameon=True, framealpha=0.92)

    auto_stat_note(ax1, f"合计节省 {float(q3['total_saving_CNY']):,.0f} 元", loc="upper right")
    ax1.set_ylabel("节省额 (元)")
    ax1.set_title("Q3 四类事件响应收益与完成率")
    for text in fig.findobj(Text):
        if text.get_fontsize() < 8.8:
            text.set_fontsize(8.8)
    return save_academic_figure(fig, out_pdf)


if __name__ == "__main__":
    plot_figure(load("results/q3.json"), WORK / "figures" / "fig_q3_events.pdf")
