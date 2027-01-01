# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse, Rectangle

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
    """Return cohesive colors matching original figure, or overridden palette/cmap."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_red = matplotlib.colors.to_hex(cmap(0.85))
        c_amber = matplotlib.colors.to_hex(cmap(0.52))
        c_blue = matplotlib.colors.to_hex(cmap(0.18))
        return {
            "bar_a": c_red,
            "bar_b": c_blue,
            "pcoa_a": c_blue,
            "pcoa_b": c_amber,
            "pcoa_c": c_red,
            "tern_a": c_amber,
            "tern_b": c_blue,
            "tern_c": c_red,
            "bar_leg_b": c_blue,
        }

    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        c_a = pal[0]
        c_b = pal[1]
        c_c = pal[2]
        return {
            "bar_a": c_a,
            "bar_b": c_b,
            "pcoa_a": c_b,
            "pcoa_b": c_c,
            "pcoa_c": c_a,
            "tern_a": c_c,
            "tern_b": c_b,
            "tern_c": c_a,
            "bar_leg_b": c_b,
        }

    # Exact native colors from the source figure
    return {
        "bar_a": "#D12026",
        "bar_b": "#20A0E0",
        "bar_leg_b": "#3B7DC2",
        "pcoa_a": "#4CC0E2",
        "pcoa_b": "#E6A52E",
        "pcoa_c": "#DC3D44",
        "tern_a": "#E0A835",
        "tern_b": "#4DBFE2",
        "tern_c": "#E04A4F",
    }


def _bary_to_xy(a, b, c):
    """Convert barycentric (a=left, b=right, c=top) summing to 100 or 1 into Cartesian (x, y)."""
    s = a + b + c
    bn = b / s
    cn = c / s
    x = bn + 0.5 * cn
    y = (np.sqrt(3.0) / 2.0) * cn
    return x, y


def _draw_panel_b(fig, colors):
    ax = fig.add_axes([0.088, 0.215, 0.122, 0.560])

    # Synthetic replicate points matching source distribution
    vals_a = np.array([4.82, 5.20, 5.58, 5.80, 5.95, 6.18, 6.38, 6.40])
    vals_b = np.array([1.80, 2.22, 2.52, 2.70, 2.82, 3.00, 3.16, 3.18])
    x_jit_a = np.array([0.0, 0.0, 0.0, -0.14, 0.14, 0.13, -0.13, 0.0])
    x_jit_b = np.array([0.0, 0.0, -0.13, 0.13, 0.0, -0.13, 0.01, 0.14])

    mean_a, sem_a = vals_a.mean(), vals_a.std(ddof=1) / np.sqrt(len(vals_a))
    mean_b, sem_b = vals_b.mean(), vals_b.std(ddof=1) / np.sqrt(len(vals_b))

    x_pos = np.array([0.0, 1.0])
    bar_w = 0.56

    ax.bar(
        x_pos[0], mean_a, width=bar_w,
        facecolor="#FFFFFF", edgecolor=colors["bar_a"], linewidth=2.0, zorder=2
    )
    ax.bar(
        x_pos[1], mean_b, width=bar_w,
        facecolor="#FFFFFF", edgecolor=colors["bar_b"], linewidth=2.0, zorder=2
    )

    # Error bars
    ax.errorbar(
        x_pos[0], mean_a, yerr=sem_a, fmt="none",
        ecolor=colors["bar_a"], elinewidth=1.8, capsize=8.5, capthick=1.8, zorder=3
    )
    ax.errorbar(
        x_pos[1], mean_b, yerr=sem_b, fmt="none",
        ecolor=colors["bar_b"], elinewidth=1.8, capsize=8.5, capthick=1.8, zorder=3
    )

    # Individual hollow circular markers
    ax.scatter(
        x_pos[0] + x_jit_a, vals_a, s=34,
        facecolors="#FFFFFF", edgecolors=colors["bar_a"], linewidths=1.6, zorder=4
    )
    ax.scatter(
        x_pos[1] + x_jit_b, vals_b, s=34,
        facecolors="#FFFFFF", edgecolors=colors["bar_b"], linewidths=1.6, zorder=4
    )

    # Significance bar
    sig_y = 7.05
    ax.plot([x_pos[0], x_pos[1]], [sig_y, sig_y], color="#000000", linewidth=2.0, solid_capstyle="butt")
    ax.text(0.5, sig_y + 0.08, "***", ha="center", va="bottom", fontsize=13.5, fontweight="bold", color="#000000")

    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(0, 8.05)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(["", ""])
    ax.set_yticks([0, 2, 4, 6, 8])
    ax.tick_params(axis="both", which="major", direction="out", length=5.5, width=1.6, labelsize=12.5, colors="#000000")
    for lbl in ax.get_yticklabels():
        lbl.set_fontweight("bold")

    ax.set_ylabel("综合评分等级", fontsize=13.5, fontweight="bold", labelpad=8, color="#000000")
    ax.set_title("无扰动基准组", fontsize=13.5, fontweight="bold", pad=18, color="#000000")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.8)
    ax.spines["bottom"].set_linewidth(1.8)

    # Legend below Panel B matching hollow rectangles
    leg_handles = [
        Rectangle((0, 0), 1, 1, facecolor="#FFFFFF", edgecolor=colors["bar_a"], linewidth=2.0, label="基准工况"),
        Rectangle((0, 0), 1, 1, facecolor="#FFFFFF", edgecolor=colors["bar_leg_b"], linewidth=2.0, label="协同工况A"),
    ]
    fig.legend(
        handles=leg_handles,
        loc="center",
        bbox_to_anchor=(0.149, 0.130),
        ncol=2,
        frameon=False,
        handlelength=1.7,
        handleheight=0.95,
        handletextpad=0.6,
        columnspacing=1.0,
        prop={"size": 12.2, "weight": "bold"},
    )

    fig.text(0.048, 0.870, "B", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="top")


def _draw_panel_c(fig, colors):
    ax = fig.add_axes([0.288, 0.215, 0.200, 0.560])

    # Crisp background grid matching ggplot theme_bw style
    ax.set_facecolor("#FFFFFF")
    ax.set_xlim(-0.56, 0.60)
    ax.set_ylim(-0.56, 0.42)
    ax.set_xticks([-0.5, -0.25, 0.0, 0.25, 0.5])
    ax.set_xticklabels(["-0.5", "-0.25", "0", "0.25", "0.5"])
    ax.set_yticks([-0.5, -0.25, 0.0, 0.25])
    ax.set_yticklabels(["-0.5", "-0.25", "0", "0.25"])

    ax.set_xticks(np.arange(-0.5, 0.625, 0.125), minor=True)
    ax.set_yticks(np.arange(-0.5, 0.425, 0.125), minor=True)
    ax.grid(which="major", color="#EBECEF", linewidth=1.25, zorder=0)
    ax.grid(which="minor", color="#F2F3F6", linewidth=0.75, zorder=0)

    # Zero reference axes
    ax.axhline(0.0, color="#8A8A8A", linewidth=1.55, zorder=1)
    ax.axvline(0.0, color="#8A8A8A", linewidth=1.55, zorder=1)

    # Ellipses + data points for 3 groups
    groups = [
        {
            "label": "协同工况B",
            "color": colors["pcoa_c"],
            "center": (-0.21, 0.205),
            "width": 0.62,
            "height": 0.31,
            "angle": -31.0,
            "pts": np.array([
                [-0.35, 0.345],
                [-0.27, 0.095],
                [-0.16, 0.088],
                [-0.095, 0.082],
                [-0.055, 0.122],
                [0.042, 0.155],
            ]),
        },
        {
            "label": "协同工况A",
            "color": colors["pcoa_b"],
            "center": (0.015, 0.045),
            "width": 0.88,
            "height": 0.23,
            "angle": 20.5,
            "pts": np.array([
                [-0.265, -0.052],
                [-0.205, 0.022],
                [-0.122, 0.082],
                [0.180, 0.175],
                [0.275, 0.058],
                [0.322, 0.098],
            ]),
        },
        {
            "label": "基准工况",
            "color": colors["pcoa_a"],
            "center": (0.115, -0.150),
            "width": 0.91,
            "height": 0.27,
            "angle": 33.5,
            "pts": np.array([
                [-0.182, -0.320],
                [-0.112, -0.285],
                [-0.042, -0.245],
                [0.062, -0.112],
                [0.162, -0.022],
                [0.350, -0.018],
            ]),
        },
    ]

    for g in groups:
        ell = Ellipse(
            xy=g["center"],
            width=g["width"],
            height=g["height"],
            angle=g["angle"],
            facecolor=g["color"],
            edgecolor=g["color"],
            alpha=0.28,
            linewidth=0.0,
            zorder=2,
        )
        ell_edge = Ellipse(
            xy=g["center"],
            width=g["width"],
            height=g["height"],
            angle=g["angle"],
            facecolor="none",
            edgecolor=g["color"],
            alpha=0.92,
            linewidth=1.55,
            zorder=3,
        )
        ax.add_patch(ell)
        ax.add_patch(ell_edge)
        ax.scatter(
            g["pts"][:, 0], g["pts"][:, 1],
            s=18, color=g["color"], alpha=0.95, edgecolors="none", zorder=4
        )

    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_color("#000000")
        ax.spines[sp].set_linewidth(1.5)

    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=1.4, labelsize=11.5, colors="#000000")
    ax.tick_params(axis="both", which="minor", length=0)
    for lbl in ax.get_xticklabels() + ax.get_yticklabels():
        lbl.set_fontweight("bold")

    ax.set_xlabel("主坐标 1 (25.44%)", fontsize=12.8, fontweight="bold", labelpad=6, color="#000000")
    ax.set_ylabel("主坐标 2 (19.65%)", fontsize=12.8, fontweight="bold", labelpad=4, color="#000000")
    ax.set_title("主坐标分析 (PCoA)", fontsize=13.5, fontweight="bold", pad=10, color="#000000")

    # Legend inside bottom-right area
    leg_handles = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=6.2,
               markerfacecolor=colors["pcoa_a"], markeredgecolor="none", label="基准工况"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=6.2,
               markerfacecolor=colors["pcoa_b"], markeredgecolor="none", label="协同工况A"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=6.2,
               markerfacecolor=colors["pcoa_c"], markeredgecolor="none", label="协同工况B"),
    ]
    ax.legend(
        handles=leg_handles,
        loc="lower right",
        bbox_to_anchor=(0.99, 0.005),
        frameon=False,
        handletextpad=0.35,
        borderpad=0.2,
        labelspacing=0.26,
        prop={"size": 10.6, "weight": "bold"},
    )

    fig.text(0.236, 0.870, "C", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="top")


def _draw_panel_d(fig, colors):
    ax = fig.add_axes([0.520, 0.045, 0.450, 0.880])
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    h = np.sqrt(3.0) / 2.0
    # Slight leftward extension to hold the dual legend cleanly
    ax.set_xlim(-0.46, 1.24)
    ax.set_ylim(-0.17, 1.04)

    # Minor gridlines (every 10%)
    for v in range(10, 100, 10):
        # a = v (constant left-axis value -> lines parallel to right edge)
        x1, y1 = _bary_to_xy(v, 100 - v, 0)
        x2, y2 = _bary_to_xy(v, 0, 100 - v)
        ax.plot([x1, x2], [y1, y2], color="#E1E3E6", linewidth=0.7, zorder=0)

        # b = v (constant bottom-axis value -> lines parallel to left edge)
        x1, y1 = _bary_to_xy(100 - v, v, 0)
        x2, y2 = _bary_to_xy(0, v, 100 - v)
        ax.plot([x1, x2], [y1, y2], color="#E1E3E6", linewidth=0.7, zorder=0)

        # c = v (constant right-axis value -> horizontal lines)
        x1, y1 = _bary_to_xy(100 - v, 0, v)
        x2, y2 = _bary_to_xy(0, 100 - v, v)
        ax.plot([x1, x2], [y1, y2], color="#E1E3E6", linewidth=0.7, zorder=0)

    # Major dashed gridlines (every 20%)
    for v in range(20, 100, 20):
        x1, y1 = _bary_to_xy(v, 100 - v, 0)
        x2, y2 = _bary_to_xy(v, 0, 100 - v)
        ax.plot([x1, x2], [y1, y2], color="#262626", linewidth=1.05, linestyle=(0, (6, 4)), zorder=1)

        x1, y1 = _bary_to_xy(100 - v, v, 0)
        x2, y2 = _bary_to_xy(0, v, 100 - v)
        ax.plot([x1, x2], [y1, y2], color="#262626", linewidth=1.05, linestyle=(0, (6, 4)), zorder=1)

        x1, y1 = _bary_to_xy(100 - v, 0, v)
        x2, y2 = _bary_to_xy(0, 100 - v, v)
        ax.plot([x1, x2], [y1, y2], color="#262626", linewidth=1.05, linestyle=(0, (6, 4)), zorder=1)

    # Outer triangle border
    tri_x = [0.0, 1.0, 0.5, 0.0]
    tri_y = [0.0, 0.0, h, 0.0]
    ax.plot(tri_x, tri_y, color="#000000", linewidth=1.35, zorder=2)

    # Axis ticks & tick labels matching clockwise ternary convention
    tick_len = 0.024
    # Bottom edge: b = 0, 20, 40, 60, 80, 100 (left to right), slanted ticks
    dx_b = -tick_len * 0.5
    dy_b = -tick_len * h
    for v in range(0, 101, 20):
        tx, ty = _bary_to_xy(100 - v, v, 0)
        ax.plot([tx, tx + dx_b], [ty, ty + dy_b], color="#000000", linewidth=1.15, zorder=3)
        ax.text(
            tx + dx_b * 1.45, ty + dy_b * 1.45, str(v),
            ha="right", va="top", rotation=60, fontsize=10.2, fontweight="bold", color="#000000"
        )

    # Right edge: c = 0, 20, 40, 60, 80, 100 (bottom to top), horizontal ticks
    for v in range(0, 101, 20):
        tx, ty = _bary_to_xy(0, 100 - v, v)
        ax.plot([tx, tx + tick_len], [ty, ty], color="#000000", linewidth=1.15, zorder=3)
        ax.text(
            tx + tick_len * 1.45, ty, str(v),
            ha="left", va="center", fontsize=10.2, fontweight="bold", color="#000000"
        )

    # Left edge: a = 0, 20, 40, 60, 80, 100 (top to bottom), slanted ticks
    dx_l = -tick_len * 0.5
    dy_l = tick_len * h
    for v in range(0, 101, 20):
        tx, ty = _bary_to_xy(v, 0, 100 - v)
        ax.plot([tx, tx + dx_l], [ty, ty + dy_l], color="#000000", linewidth=1.15, zorder=3)
        ax.text(
            tx + dx_l * 1.35, ty + dy_l * 1.35, str(v),
            ha="right", va="bottom", rotation=-60, fontsize=10.2, fontweight="bold", color="#000000"
        )

    # Vertex labels
    ax.text(0.5, h + 0.095, "协同工况B", ha="center", va="bottom", fontsize=12.6, fontweight="bold", color="#000000")
    ax.text(-0.085, -0.075, "基准工况", ha="right", va="top", fontsize=12.6, fontweight="bold", color="#000000")
    ax.text(1.09, -0.075, "协同工况A", ha="left", va="top", fontsize=12.6, fontweight="bold", color="#000000")

    # Bubble data points: (a, b, c, size, color_key)
    points = [
        (16, 4, 80, 38, "tern_c"),     # top red
        (14, 28, 58, 30, "tern_c"),    # upper-mid red
        (60, 12, 28, 46, "tern_a"),    # mid-left amber
        (4, 81, 15, 115, "tern_b"),    # lower-right cyan
        (95, 3, 2, 28, "tern_a"),      # bottom-left vertex amber
        (71, 26, 3, 260, "tern_a"),    # bottom large amber
        (75, 21, 4, 65, "tern_a"),     # adjacent smaller amber
    ]
    for a, b, c, sz, ckey in points:
        px, py = _bary_to_xy(a, b, c)
        ax.scatter(px, py, s=sz, color=colors[ckey], alpha=0.92, edgecolors="none", zorder=4)

    halo = [pe.withStroke(linewidth=2.6, foreground="#FFFFFF")]

    # Feature annotations matching original layout, fully desensitized
    px1, py1 = _bary_to_xy(16, 4, 80)
    ax.text(px1 + 0.14, py1 + 0.055, "特征簇 M1", ha="center", va="bottom",
            fontsize=10.6, fontweight="bold", color="#000000", path_effects=halo, zorder=6)

    px2, py2 = _bary_to_xy(14, 28, 58)
    ax.text(px2 + 0.01, py2 + 0.042, "特征簇 M2", ha="center", va="bottom",
            fontsize=10.6, fontweight="bold", color="#000000", path_effects=halo, zorder=6)

    px3, py3 = _bary_to_xy(60, 12, 28)
    ax.text(px3 + 0.18, py3 + 0.048, "特征簇 M3", ha="center", va="bottom",
            fontsize=10.6, fontweight="bold", color="#000000", path_effects=halo, zorder=6)

    px4, py4 = _bary_to_xy(4, 81, 15)
    ax.annotate(
        "核心特征 X",
        xy=(px4 - 0.032, py4 + 0.024),
        xytext=(px4 - 0.175, py4 + 0.095),
        ha="center", va="center",
        fontsize=11.0, fontweight="bold", color=colors["tern_b"],
        path_effects=halo,
        arrowprops=dict(arrowstyle="<-", color=colors["tern_b"], lw=1.7, shrinkA=2, shrinkB=2),
        zorder=6,
    )

    px5, py5 = _bary_to_xy(95, 3, 2)
    ax.annotate(
        "特征簇 M4",
        xy=(px5 + 0.016, py5 + 0.016),
        xytext=(px5 + 0.165, py5 + 0.155),
        ha="center", va="center",
        fontsize=10.2, fontweight="bold", color="#000000",
        path_effects=halo,
        arrowprops=dict(arrowstyle="<-", color="#1A1A1A", lw=1.25, shrinkA=2, shrinkB=2),
        zorder=6,
    )

    px6, py6 = _bary_to_xy(71, 26, 3)
    ax.text(px6 + 0.165, py6 + 0.072, "特征簇 M5", ha="center", va="bottom",
            fontsize=10.2, fontweight="bold", color="#000000", path_effects=halo, zorder=6)
    ax.text(px6 + 0.275, py6 + 0.002, "特征簇 M6", ha="center", va="center",
            fontsize=10.2, fontweight="bold", color="#000000", path_effects=halo, zorder=6)

    # Dual legends at upper-left (平均占比 + 富集方向)
    ax.text(-0.42, 0.96, "平均占比", ha="left", va="bottom", fontsize=11.2, fontweight="bold", color="#000000")
    size_items = [(260, "2.33", 0.895), (90, "1.18", 0.835), (22, "0.03", 0.785)]
    for sz, txt, yy in size_items:
        ax.scatter(-0.355, yy, s=sz, color="#333333", edgecolors="none", zorder=5)
        ax.text(-0.285, yy, txt, ha="left", va="center", fontsize=10.8, fontweight="bold", color="#000000")

    ax.text(-0.15, 0.96, "富集方向", ha="left", va="bottom", fontsize=11.2, fontweight="bold", color="#000000")
    grp_items = [
        (colors["tern_c"], "协同工况B", 0.895),
        (colors["tern_b"], "协同工况A", 0.835),
        (colors["tern_a"], "基准工况", 0.775),
    ]
    for col, txt, yy in grp_items:
        ax.scatter(-0.11, yy, s=68, color=col, edgecolors="none", zorder=5)
        ax.text(-0.06, yy, txt, ha="left", va="center", fontsize=10.8, fontweight="bold", color="#000000")

    fig.text(0.506, 0.880, "D", fontsize=18.5, fontweight="bold", color="#000000", ha="left", va="top")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    fig = plt.figure(figsize=(13.84, 5.32), facecolor="#FFFFFF")

    # Invisible white corner anchor to preserve exact source aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.axis("off")
    ax_anchor.scatter([0.002, 0.998], [0.004, 0.996], s=0.5, color="#FFFFFF", zorder=-10)

    _draw_panel_b(fig, colors)
    _draw_panel_c(fig, colors)
    _draw_panel_d(fig, colors)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
