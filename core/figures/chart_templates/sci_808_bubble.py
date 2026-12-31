# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return (bubble_a, text_a, bubble_s, text_s, grey_legend)."""
    default_bubble_a = "#902261"
    default_text_a = "#871455"
    default_bubble_s = "#3BA116"
    default_text_s = "#2E9208"
    default_grey = "#9A9B99"

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        ca = cmap(0.22)
        cs = cmap(0.78)
        return ca, ca, cs, cs, "#888888"

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 2:
            ca = pal[0]
            cs = pal[1] if len(pal) < 4 else pal[2]
            if str(cs).lower() == str(ca).lower():
                cs = pal[-1]
            return ca, ca, cs, cs, "#888888"

    return default_bubble_a, default_text_a, default_bubble_s, default_text_s, default_grey


def _build_data():
    """Deterministic bubble data matching the spatial density and counts."""
    # Module A: (x_ratio, neg_log10_padj, count)
    pts_a = [
        # Top row
        (0.037, 3.17, 6.5),
        (0.066, 3.17, 11.5),
        (0.103, 3.17, 16.8),
        # Upper cluster (2.70 - 3.00)
        (0.042, 2.94, 6.2),
        (0.037, 2.88, 5.8),
        (0.053, 2.98, 8.8),
        (0.059, 2.98, 8.8),
        (0.053, 2.90, 8.0),
        (0.059, 2.88, 10.6),
        (0.065, 2.88, 10.6),
        (0.089, 2.98, 12.2),
        (0.091, 2.88, 13.0),
        (0.078, 2.81, 11.8),
        (0.065, 2.80, 9.6),
        (0.065, 2.74, 9.2),
        (0.055, 2.78, 8.4),
        (0.049, 2.73, 7.2),
        (0.042, 2.75, 7.0),
        (0.042, 2.70, 6.8),
        (0.031, 2.76, 4.8),
        # Mid-upper gap (2.50 - 2.65)
        (0.042, 2.55, 7.4),
        (0.065, 2.56, 11.5),
        # Mid cluster (2.08 - 2.42)
        (0.025, 2.29, 4.6),
        (0.025, 2.22, 4.2),
        (0.019, 2.24, 3.4),
        (0.019, 2.19, 3.4),
        (0.031, 2.35, 5.4),
        (0.037, 2.35, 6.2),
        (0.042, 2.22, 6.8),
        (0.049, 2.36, 7.8),
        (0.059, 2.37, 10.5),
        (0.059, 2.32, 10.5),
        (0.071, 2.35, 11.8),
        (0.065, 2.28, 11.0),
        (0.065, 2.20, 10.5),
        (0.059, 2.14, 9.6),
        (0.065, 2.14, 10.2),
        (0.078, 2.20, 12.2),
        (0.025, 2.12, 4.4),
        (0.031, 2.12, 5.2),
        # Lower-mid cluster (1.60 - 2.06)
        (0.019, 2.04, 3.4),
        (0.025, 2.02, 4.4),
        (0.019, 1.99, 3.4),
        (0.025, 1.98, 4.4),
        (0.019, 1.94, 3.4),
        (0.038, 2.04, 6.2),
        (0.038, 1.96, 6.4),
        (0.031, 1.93, 5.4),
        (0.037, 1.92, 6.2),
        (0.042, 1.89, 6.8),
        (0.048, 1.81, 7.4),
        (0.053, 1.78, 8.2),
        (0.059, 1.90, 9.8),
        (0.065, 1.88, 11.0),
        (0.065, 1.82, 10.5),
        (0.077, 1.98, 12.0),
        (0.077, 1.94, 12.0),
        (0.077, 1.90, 11.0),
        (0.071, 1.78, 10.5),
        (0.099, 1.74, 9.2),
        (0.025, 1.76, 4.4),
        (0.029, 1.76, 4.8),
        (0.025, 1.70, 4.2),
        (0.031, 1.72, 5.4),
        (0.037, 1.70, 6.2),
        (0.042, 1.70, 6.8),
        (0.042, 1.66, 6.6),
        (0.055, 1.63, 8.8),
        (0.065, 1.68, 10.2),
        # Bottom band (1.39 - 1.59)
        (0.019, 1.56, 3.4),
        (0.025, 1.56, 4.4),
        (0.025, 1.51, 4.4),
        (0.031, 1.53, 5.0),
        (0.031, 1.48, 5.0),
        (0.037, 1.56, 5.8),
        (0.042, 1.56, 6.4),
        (0.042, 1.49, 6.4),
        (0.019, 1.43, 3.6),
        (0.024, 1.43, 4.4),
        (0.025, 1.41, 4.8),
        (0.031, 1.43, 5.4),
        (0.037, 1.43, 6.0),
        (0.041, 1.43, 6.8),
        (0.044, 1.42, 7.2),
        (0.044, 1.46, 6.8),
        (0.049, 1.44, 7.4),
        (0.055, 1.44, 9.2),
    ]

    # Module S: (x_ratio, neg_log10_padj, count)
    pts_s = [
        (0.048, 1.385, 2.2),
        (0.066, 1.425, 2.4),
        (0.071, 1.385, 4.0),
        (0.094, 1.385, 4.2),
        (0.099, 1.425, 4.0),
        (0.099, 1.625, 4.0),
        (0.131, 1.425, 4.2),
    ]
    return np.asarray(pts_a, dtype=float), np.asarray(pts_s, dtype=float)


def _count_to_size(counts):
    return np.clip(counts, 1.5, 20.0) * 14.5


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    bubble_a, text_a, bubble_s, text_s, grey_legend = _resolve_colors()
    pts_a, pts_s = _build_data()

    fig = plt.figure(figsize=(5.96, 5.68), dpi=240, facecolor="#FFFFFF")

    ax = fig.add_axes([0.172, 0.178, 0.742, 0.678], zorder=2)
    ax.set_facecolor("#FFFFFF")

    # Scatter bubbles (Module A then Module S)
    ax.scatter(
        pts_a[:, 0],
        pts_a[:, 1],
        s=_count_to_size(pts_a[:, 2]),
        color=bubble_a,
        alpha=0.68,
        edgecolors="none",
        linewidths=0,
        zorder=3,
    )
    ax.scatter(
        pts_s[:, 0],
        pts_s[:, 1],
        s=_count_to_size(pts_s[:, 2]),
        color=bubble_s,
        alpha=0.72,
        edgecolors="none",
        linewidths=0,
        zorder=4,
    )

    # Axes styling
    ax.set_xlim(-0.013, 0.285)
    ax.set_ylim(1.23, 3.43)
    ax.set_xticks([0.04, 0.12, 0.20])
    ax.set_xticklabels(["0.04", "0.12", "0.20"], fontsize=13.0, color="#111111")
    ax.set_yticks([1.5, 3.0])
    ax.set_yticklabels(["1.5", "3"], fontsize=13.0, color="#111111")

    ax.tick_params(axis="both", which="major", length=5.5, width=0.95, color="#222222", pad=6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.95)

    ax.set_xlabel("特征占比", fontsize=13.5, color="#111111", labelpad=8)
    ax.set_ylabel(r"$-\log_{10}[P_{\mathrm{adj}}]$", fontsize=13.5, color="#111111", labelpad=8)

    # Panel label "c"
    fig.text(0.072, 0.912, "c", fontsize=22, fontweight="bold", color="#000000", ha="left", va="center")

    # Top custom legend bar (Counts 4, 8, 12, 16 + Module: A S)
    leg_y = 0.908
    ax_leg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=10)
    ax_leg.patch.set_visible(False)
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    # Invisible tiny white corner anchors to preserve exact 5.96:5.68 AR under bbox_inches="tight"
    ax_leg.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF")

    ax_leg.text(0.242, leg_y, "计数", fontsize=11.0, color="#111111", ha="left", va="center")

    legend_specs = [
        (0.320, "4", 4.0, 0.356),
        (0.386, "8", 8.0, 0.426),
        (0.456, "12", 12.0, 0.514),
        (0.550, "16", 16.0, 0.614),
    ]
    for tx, lbl, cnt, cx in legend_specs:
        ax_leg.text(tx, leg_y, lbl, fontsize=11.0, color="#111111", ha="left", va="center")
        ax_leg.scatter(
            [cx],
            [leg_y],
            s=_count_to_size(np.array([cnt])),
            color=grey_legend,
            alpha=0.92,
            edgecolors="none",
            linewidths=0,
        )

    ax_leg.text(0.674, leg_y, "模块:", fontsize=11.0, color="#111111", ha="left", va="center")
    ax_leg.text(0.768, leg_y, "A", fontsize=11.5, fontweight="normal", color=text_a, ha="left", va="center")
    ax_leg.text(0.806, leg_y, "S", fontsize=11.5, fontweight="normal", color=text_s, ha="left", va="center")

    # Leader line style
    line_kw = dict(color="#444444", linewidth=0.72, zorder=2, solid_capstyle="round")

    # Vertical rotated annotations on the far left of the plot area
    # (1) Branch extension
    ax.plot([0.002, 0.025], [2.56, 2.02], **line_kw)
    ax.text(
        -0.001,
        2.62,
        "分支结构延展",
        fontsize=10.6,
        color=text_a,
        rotation=90,
        ha="center",
        va="bottom",
        zorder=6,
    )

    # (2) Core subregion evolution
    ax.plot([0.006, 0.025], [1.39, 1.43], **line_kw)
    ax.text(
        -0.001,
        1.43,
        "核心子区演化",
        fontsize=10.6,
        color=text_a,
        rotation=90,
        ha="center",
        va="bottom",
        zorder=6,
    )

    # Module A horizontal annotations: (text, xy_point, xy_text, ha, va)
    ann_a = [
        ("脉冲响应过程", (0.056, 2.91), (0.006, 3.37), "left", "center"),
        ("跨节点信号传导调控", (0.103, 3.17), (0.105, 3.37), "left", "center"),
        ("核心单元正向调控", (0.059, 2.90), (0.072, 3.09), "left", "center"),
        ("单元间界面耦合", (0.066, 2.57), (0.100, 2.91), "left", "center"),
        ("感知通道结构演化", (0.026, 1.76), (0.112, 2.71), "left", "center"),
        ("单元状态识别", (0.026, 1.69), (0.125, 2.55), "left", "center"),
        ("级联信号通路，\n平面极性分布调控", (0.044, 1.66), (0.132, 2.34), "left", "center"),
        ("边缘子系统演化", (0.056, 1.76), (0.122, 2.13), "left", "center"),
        ("节点连接拓扑组装", (0.071, 1.78), (0.134, 1.98), "left", "center"),
        ("主干链路导向调控", (0.099, 1.74), (0.138, 1.84), "left", "center"),
    ]
    for label, (px, py), (tx, ty), ha, va in ann_a:
        # Compute clean leader line start near label edge
        if ty > py + 0.15 and abs(tx - px) < 0.03:
            sx, sy = tx + 0.015, ty - 0.055
        elif label == "跨节点信号传导调控":
            sx, sy = tx + 0.004, ty - 0.055
        elif label == "脉冲响应过程":
            sx, sy = tx + 0.026, ty - 0.055
        else:
            sx, sy = tx - 0.004, ty
        ax.plot([sx, px], [sy, py], **line_kw)
        ax.text(tx, ty, label, fontsize=10.3, color=text_a, ha=ha, va=va, linespacing=1.18, zorder=6)

    # Module S horizontal annotations (green)
    ann_s = [
        ("界面信号介导\n末端分支拓展", (0.066, 1.425), (0.130, 1.64), "left", "center", (0.126, 1.64)),
        ("长时程增益响应", (0.099, 1.425), (0.145, 1.50), "left", "center", (0.141, 1.50)),
        ("脉冲响应过程", (0.094, 1.385), (0.178, 1.39), "left", "center", (0.173, 1.39)),
        ("关键因子级联信号转导", (0.071, 1.385), (0.012, 1.30), "left", "center", (0.054, 1.335)),
    ]
    for label, (px, py), (tx, ty), ha, va, (sx, sy) in ann_s:
        ax.plot([sx, px], [sy, py], **line_kw)
        ax.text(tx, ty, label, fontsize=10.2, color=text_s, ha=ha, va=va, linespacing=1.16, zorder=6)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
