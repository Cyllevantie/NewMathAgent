import json
from pathlib import Path

import numpy as np
from matplotlib.patches import Circle

from core.figures.plot_utils import (
    auto_legend,
    auto_stat_note,
    declutter_axes,
    get_palette,
    save_academic_figure,
    set_paper_placement,
)

WORK = Path(__file__).resolve().parents[1]


def load(rel_path):
    with (WORK / rel_path).open(encoding="utf-8-sig") as fh:
        return json.load(fh)


def plot_figure(data, profile, out_pdf, contest="cumcm", lang="zh"):
    fig, ax = set_paper_placement(contest=contest, aspect=0.82, lang=lang)
    declutter_axes(ax, grid_axis="both")
    colors = get_palette("sage_terracotta")

    zone = profile["derived_facts"]["green_zone"]
    center = tuple(float(v) for v in zone["center_km"])
    radius = float(zone["radius_km"])
    ax.add_patch(Circle(center, radius, facecolor=colors[0], edgecolor=colors[0],
                        alpha=0.10, linewidth=1.3, zorder=1, label="绿色配送区"))

    depot = data["depot"]
    ax.scatter([depot["x"]], [depot["y"]], marker="s", s=78, color="#0f172a",
               edgecolor="white", linewidth=0.9, zorder=6, label="配送中心")

    customers = data["customers"]
    in_ids = {int(v) for v in zone["customer_ids"]}
    for group, ids, color, size, label in (
        ("in", in_ids, colors[0], 34, "区内客户"),
        ("out", set(), colors[2], 30, "区外客户"),
    ):
        pts = []
        for key, cust in customers.items():
            cid = int(cust["id"])
            hit = cid in in_ids
            if (group == "in" and hit) or (group == "out" and not hit):
                pts.append((float(cust["x"]), float(cust["y"])))
        if pts:
            arr = np.asarray(pts, dtype=float)
            ax.scatter(arr[:, 0], arr[:, 1], s=size, color=color, alpha=0.82,
                       edgecolor="white", linewidth=0.5, zorder=5, label=label)

    ax.set_xlabel("横坐标 (km)")
    ax.set_ylabel("纵坐标 (km)")
    ax.set_title("客户空间分布与绿色配送区")
    ax.set_aspect("equal", adjustable="box")
    auto_stat_note(ax, f"区内 {zone['customer_count']} 户，含订单 {zone['with_orders']} 户", loc="upper left")
    auto_legend(ax, loc="lower right", ncol=2)
    return save_academic_figure(fig, out_pdf)


if __name__ == "__main__":
    plot_figure(load("results/preprocessed.json"), load("reports/DATA_PROFILE.json"),
                WORK / "figures" / "fig_spatial.pdf")
