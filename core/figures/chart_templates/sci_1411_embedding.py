# -*- coding: utf-8 -*-
"""
d08955: 时间轴叠加双组 PCoA 置信椭圆 (高密复合数据面板)
Pure-code Chinese-localized & domain-desensitized 1:1 matplotlib replication.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse, PathPatch, Rectangle
from matplotlib.path import Path as MplPath
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    return np.array(mcolors.to_rgb(h), dtype=float)


def _shade_color(hex_color, factor):
    """Darken (factor < 1) or lighten (factor > 1) a hex color."""
    rgb = _hex_to_rgb(hex_color)
    if factor < 1.0:
        out = rgb * factor
    else:
        out = rgb + (1.0 - rgb) * (factor - 1.0)
    return mcolors.to_hex(np.clip(out, 0.0, 1.0))


def _resolve_colors():
    """Return exact reference palette by default, or recolor when env palette is set."""
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette or has_custom:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#2B6CB0", "#D97706"]
        c_a = pal[0]
        c_b = pal[1]
        return {
            "A_2": _shade_color(c_a, 1.05),
            "A_7": _shade_color(c_a, 0.72),
            "A_12": _shade_color(c_a, 0.42),
            "B_2": _shade_color(c_b, 1.05),
            "B_7": _shade_color(c_b, 0.70),
            "B_12": _shade_color(c_b, 0.40),
            "A_legend": c_a,
            "B_legend": c_b,
            "bar_fill": _shade_color(c_a, 1.75),
            "bar_block": _shade_color(c_a, 0.48),
            "icon_fill": _shade_color(c_b, 1.45),
        }
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_a = mcolors.to_hex(cmap(0.20))
        c_b = mcolors.to_hex(cmap(0.80))
        return {
            "A_2": _shade_color(c_a, 1.05),
            "A_7": _shade_color(c_a, 0.72),
            "A_12": _shade_color(c_a, 0.42),
            "B_2": _shade_color(c_b, 1.05),
            "B_7": _shade_color(c_b, 0.70),
            "B_12": _shade_color(c_b, 0.40),
            "A_legend": c_a,
            "B_legend": c_b,
            "bar_fill": _shade_color(c_a, 1.75),
            "bar_block": _shade_color(c_a, 0.48),
            "icon_fill": _shade_color(c_b, 1.45),
        }
    return {
        "A_2": "#FF6861",
        "A_7": "#C03A35",
        "A_12": "#681614",
        "B_2": "#8ECAAF",
        "B_7": "#5C8472",
        "B_12": "#2F4038",
        "A_legend": "#FF726B",
        "B_legend": "#8ECAAF",
        "bar_fill": "#FFFFFF",
        "bar_block": "#1A1A1A",
        "icon_fill": "#FFFFFF",
    }


def _draw_sampling_icon(ax, cx, base_y, width=0.58, height=0.56, facecolor="#FFFFFF", edgecolor="#1A1A1A"):
    """Draw a clean, domain-neutral geometric sampling checkpoint pin icon."""
    # Inverted triangular pointer base meeting the checkpoint bar
    pin_w = 0.44 * width
    tip_y = base_y
    neck_y = base_y + 0.34 * height
    tri_xs = [cx - pin_w * 0.65, cx + pin_w * 0.65, cx]
    tri_ys = [neck_y, neck_y, tip_y]
    ax.fill(tri_xs, tri_ys, facecolor=edgecolor, edgecolor=edgecolor, linewidth=0.8, zorder=4)

    # Crisp circular sensor/marker head
    r_x = 0.42 * width
    r_y = 0.37 * height
    cy = base_y + 0.60 * height
    t = np.linspace(0.0, 2.0 * np.pi, 48)
    ax.fill(
        cx + r_x * np.cos(t), cy + r_y * np.sin(t),
        facecolor=facecolor, edgecolor=edgecolor, linewidth=1.25, zorder=5,
    )
    # Inner concentric dot to denote active sampling event
    ax.fill(
        cx + 0.16 * width * np.cos(t), cy + 0.14 * height * np.sin(t),
        facecolor=edgecolor, edgecolor="none", zorder=6,
    )


def _draw_group_spider(ax, pts, color, ell_params, marker_size=14, edge_lw=0.55,
                       spider_lw=0.65, ell_lw=1.7, plus_size=7.8, plus_mew=1.05,
                       centroid_override=None, zorder_base=3):
    """Plot cluster points, spider lines to centroid, black '+' centroid, and ellipse."""
    pts = np.asarray(pts, dtype=float)
    centroid = pts.mean(axis=0) if centroid_override is None else np.asarray(centroid_override, dtype=float)

    # Spider lines
    for p in pts:
        ax.plot(
            [centroid[0], p[0]], [centroid[1], p[1]],
            color=color, linewidth=spider_lw, alpha=0.82, zorder=zorder_base,
        )

    # Confidence ellipse
    ex, ey, ew, eh, eang = ell_params
    ell = Ellipse(
        xy=(ex, ey), width=ew, height=eh, angle=eang,
        facecolor="none", edgecolor=color, linewidth=ell_lw,
        alpha=0.96, zorder=zorder_base + 2,
    )
    ax.add_patch(ell)

    # Sample points
    ax.scatter(
        pts[:, 0], pts[:, 1],
        s=marker_size, facecolor=color, edgecolor="#1A1A1A",
        linewidths=edge_lw, zorder=zorder_base + 3,
    )

    # Centroid crosshair
    ax.plot(
        centroid[0], centroid[1],
        marker="+", markersize=plus_size, markeredgewidth=plus_mew,
        color="#111111", linestyle="none", zorder=zorder_base + 5,
    )


def _build_left_data():
    """Return realistic point clouds + ellipse geometry matching reference left panel."""
    # Group A - 2m (light coral, narrow near-vertical ellipse)
    a2_pts = np.array([
        [-0.045, 0.190], [-0.070, 0.168], [-0.032, 0.155], [-0.052, 0.130],
        [-0.015, 0.118], [-0.092, 0.088], [-0.068, 0.072], [-0.058, 0.048],
        [-0.098, 0.025], [-0.075, 0.008], [-0.110, -0.015], [-0.092, -0.042],
        [-0.145, -0.035], [-0.038, 0.095],
    ])
    a2_ell = (-0.070, 0.068, 0.115, 0.285, -16.0)
    a2_ctr = (-0.066, 0.062)

    # Group A - 7m (mid crimson, very wide horizontal ellipse)
    a7_pts = np.array([
        [-0.110, 0.162], [-0.090, 0.148], [-0.082, 0.128], [-0.070, 0.112],
        [-0.018, 0.125], [-0.025, 0.098], [0.005, 0.092], [-0.085, 0.085],
        [-0.045, 0.040], [0.452, 0.140], [0.472, 0.102], [0.510, 0.062],
    ])
    a7_ell = (0.058, 0.124, 0.855, 0.215, -2.5)
    a7_ctr = (0.080, 0.110)

    # Group A - 12m (dark maroon, upper-left oval with 1 distant outlier)
    a12_pts = np.array([
        [-0.095, 0.192], [-0.080, 0.175], [-0.108, 0.162], [-0.088, 0.158],
        [-0.042, 0.166], [-0.018, 0.146], [-0.098, 0.130], [-0.075, 0.128],
        [0.452, 0.140],
    ])
    a12_ell = (-0.095, 0.152, 0.325, 0.152, 4.0)
    a12_ctr = (-0.010, 0.142)

    # Group B - 2m (light mint, lower-center vertical ellipse)
    b2_pts = np.array([
        [-0.078, -0.048], [-0.042, -0.058], [-0.088, -0.078], [-0.058, -0.088],
        [-0.025, -0.095], [-0.072, -0.108], [-0.048, -0.118], [-0.095, -0.125],
        [-0.065, -0.135], [-0.012, -0.132], [-0.118, -0.142], [-0.092, -0.155],
        [-0.052, -0.158], [-0.032, -0.168], [-0.120, -0.165], [-0.072, -0.178],
        [-0.038, -0.025],
    ])
    b2_ell = (-0.072, -0.102, 0.215, 0.240, 12.0)
    b2_ctr = (-0.068, -0.102)

    # Group B - 7m (mid sage, large oval spanning middle-lower area)
    b7_pts = np.array([
        [-0.142, -0.038], [-0.115, -0.045], [-0.065, -0.028], [-0.048, -0.012],
        [-0.022, -0.035], [-0.002, -0.065], [-0.062, -0.072], [-0.098, -0.088],
        [-0.055, -0.105], [-0.018, -0.098], [0.468, -0.088], [0.440, -0.132],
    ])
    b7_ell = (-0.032, -0.032, 0.505, 0.285, -14.0)
    b7_ctr = (-0.012, -0.042)

    # Group B - 12m (dark forest, smaller tilted inner oval with 1 outlier right)
    b12_pts = np.array([
        [-0.052, -0.018], [-0.042, -0.032], [-0.028, -0.048], [-0.045, -0.062],
        [-0.020, -0.070], [-0.058, -0.085], [-0.035, -0.095], [-0.012, -0.088],
        [-0.090, -0.095], [0.505, -0.012],
    ])
    b12_ell = (-0.042, -0.052, 0.145, 0.228, 22.0)
    b12_ctr = (0.015, -0.045)

    return [
        ("A_7", a7_pts, a7_ell, a7_ctr, 14.5, 0.65, 0.72, 2.10),
        ("B_7", b7_pts, b7_ell, b7_ctr, 14.5, 0.65, 0.72, 2.10),
        ("A_12", a12_pts, a12_ell, a12_ctr, 15.0, 0.65, 0.72, 2.00),
        ("B_12", b12_pts, b12_ell, b12_ctr, 15.0, 0.65, 0.72, 2.00),
        ("B_2", b2_pts, b2_ell, b2_ctr, 15.0, 0.65, 0.72, 1.90),
        ("A_2", a2_pts, a2_ell, a2_ctr, 15.5, 0.65, 0.72, 2.00),
    ]


def _build_right_data():
    """Return points + ellipse geometry matching reference right panel."""
    # Group A (coral) - 7 points
    a_pts = np.array([
        [-0.020, 0.180],
        [-0.010, 0.155],
        [-0.012, 0.082],
        [0.190, 0.132],
        [0.300, 0.095],
        [0.295, -0.012],
        [0.090, -0.165],
    ])
    a_ell = (0.119, 0.088, 0.482, 0.258, -22.0)

    # Group B (mint-green) - 9 points
    b_pts = np.array([
        [-0.190, 0.092],
        [-0.195, 0.052],
        [-0.155, 0.058],
        [-0.105, 0.045],
        [-0.030, 0.065],
        [0.035, -0.065],
        [-0.135, -0.045],
        [-0.175, -0.250],
        [0.100, -0.335],
    ])
    b_ell = (-0.110, -0.008, 0.415, 0.232, -62.0)

    return a_pts, a_ell, b_pts, b_ell


def main():
    colors = _resolve_colors()

    # Exact aspect ratio of reference image (1137 / 813 = 1.3985)
    fig = plt.figure(figsize=(9.10, 6.50), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel letter "B" (top-left, bold)
    # ------------------------------------------------------------------
    fig.text(
        0.025, 0.922, "B",
        fontsize=32, fontweight="bold", color="#111111",
        ha="left", va="center",
    )

    # ------------------------------------------------------------------
    # Top timeline schematic
    # ------------------------------------------------------------------
    ax_tl = fig.add_axes([0.445, 0.790, 0.405, 0.175], facecolor="none")
    ax_tl.set_xlim(-0.35, 13.0)
    ax_tl.set_ylim(-0.35, 3.15)
    ax_tl.axis("off")

    bar_len = 12.25
    bar_h = 0.56
    y_top_bar = 1.50
    y_bot_bar = 0.56

    # Horizontal timeline bars (Group A top, Group B bottom)
    for y_bar in (y_top_bar, y_bot_bar):
        ax_tl.add_patch(
            Rectangle(
                (0.0, y_bar), bar_len, bar_h,
                facecolor=colors["bar_fill"], edgecolor="#1A1A1A",
                linewidth=1.35, zorder=2,
            )
        )

    # Vertical sampling checkpoint blocks at months 2, 6, 12
    blk_w = 0.62
    blk_positions = [
        (2.00 - blk_w / 2.0, 2.00, "2"),
        (6.00 - blk_w / 2.0, 6.00, "6"),
        (bar_len - blk_w, bar_len - blk_w / 2.0, "12"),
    ]
    for bx, cx, _ in blk_positions:
        for y_bar in (y_top_bar, y_bot_bar):
            ax_tl.add_patch(
                Rectangle(
                    (bx, y_bar), blk_w, bar_h,
                    facecolor=colors["bar_block"], edgecolor="#1A1A1A",
                    linewidth=0.9, zorder=3,
                )
            )
        # Clean monochrome sampling pin icon above top bar
        _draw_sampling_icon(
            ax_tl, cx, y_top_bar + bar_h + 0.05,
            width=0.92, height=0.88,
            facecolor=colors["icon_fill"], edgecolor="#1A1A1A",
        )

    # Row labels (right-aligned just left of the bars)
    ax_tl.text(
        -0.42, y_top_bar + bar_h / 2.0, "实验组 A",
        fontsize=17.5, color="#111111", ha="right", va="center",
        clip_on=False,
    )
    ax_tl.text(
        -0.42, y_bot_bar + bar_h / 2.0, "对照组 B",
        fontsize=17.5, color="#111111", ha="right", va="center",
        clip_on=False,
    )

    # Time axis tick labels below bottom bar
    label_y = y_bot_bar - 0.16
    ax_tl.text(0.00, label_y, "0", fontsize=16.0, color="#111111", ha="center", va="top")
    ax_tl.text(2.00, label_y, "2", fontsize=16.0, color="#111111", ha="center", va="top")
    ax_tl.text(6.00, label_y, "6", fontsize=16.0, color="#111111", ha="center", va="top")
    ax_tl.text(bar_len - blk_w / 2.0 - 0.25, label_y, "12 个月", fontsize=16.0, color="#111111", ha="left", va="top", clip_on=False)

    # ------------------------------------------------------------------
    # Shared legend row below timeline
    # ------------------------------------------------------------------
    legend_handles = [
        Line2D(
            [0], [0], color=colors["A_legend"], linewidth=2.0,
            marker="o", markersize=13.0,
            markerfacecolor=colors["A_legend"],
            markeredgecolor=colors["A_legend"],
            label="实验组 A",
        ),
        Line2D(
            [0], [0], color=colors["B_legend"], linewidth=2.0,
            marker="o", markersize=13.0,
            markerfacecolor=colors["B_legend"],
            markeredgecolor=colors["B_legend"],
            label="对照组 B",
        ),
    ]
    fig.legend(
        handles=legend_handles,
        loc="center",
        bbox_to_anchor=(0.515, 0.742),
        ncol=2,
        frameon=False,
        fontsize=17.5,
        handlelength=2.2,
        handletextpad=0.65,
        columnspacing=3.8,
    )

    # ------------------------------------------------------------------
    # Left PCoA panel: 外围样本
    # ------------------------------------------------------------------
    ax_l = fig.add_axes([0.132, 0.130, 0.392, 0.505], facecolor="#FFFFFF")

    left_groups = _build_left_data()
    for key, pts, ell, ctr, ms, elw, slw, ell_lw in left_groups:
        _draw_group_spider(
            ax_l, pts, colors[key], ell,
            marker_size=ms, edge_lw=elw, spider_lw=slw,
            ell_lw=ell_lw, plus_size=9.2, plus_mew=1.25,
            centroid_override=ctr,
        )

    # Timepoint labels and clean non-overlapping leader lines
    # 12月 -> dark maroon & dark forest
    ax_l.text(-0.342, 0.056, "12月", fontsize=14.8, fontstyle="italic", color="#111111",
              ha="center", va="center", zorder=12)
    ax_l.plot([-0.305, -0.228], [0.075, 0.128], color="#111111", linewidth=1.6, zorder=11)
    ax_l.plot([-0.302, -0.112], [0.036, -0.025], color="#111111", linewidth=1.6, zorder=11)

    # 7月 -> mid crimson & mid sage
    ax_l.text(-0.342, -0.060, "7月", fontsize=14.8, fontstyle="italic", color="#111111",
              ha="center", va="center", zorder=12)
    ax_l.plot([-0.308, -0.278], [-0.036, 0.045], color="#111111", linewidth=1.6, zorder=11)
    ax_l.plot([-0.306, -0.238], [-0.072, -0.095], color="#111111", linewidth=1.6, zorder=11)

    # 2月 -> light coral & light mint
    ax_l.text(-0.275, -0.156, "2月", fontsize=14.8, fontstyle="italic", color="#111111",
              ha="center", va="center", zorder=12)
    ax_l.plot([-0.248, -0.132], [-0.132, -0.020], color="#111111", linewidth=1.6, zorder=11)
    ax_l.plot([-0.240, -0.162], [-0.165, -0.190], color="#111111", linewidth=1.6, zorder=11)

    ax_l.text(0.355, -0.180, "$P < 0.01$", fontsize=17.0, color="#111111",
              ha="center", va="center")

    ax_l.set_title("外围样本", fontsize=19.0, fontweight="bold", color="#111111", pad=10)
    ax_l.set_xlabel("主坐标 1  29.16%", fontsize=17.0, color="#111111", labelpad=8)
    ax_l.set_ylabel("主坐标 2  10.69%", fontsize=17.0, color="#111111", labelpad=7)

    ax_l.set_xlim(-0.415, 0.555)
    ax_l.set_ylim(-0.228, 0.242)
    ax_l.set_xticks([-0.4, -0.2, 0.0, 0.2, 0.4])
    ax_l.set_xticklabels(["-0.4", "-0.2", "0", "0.2", "0.4"], fontsize=15.5)
    ax_l.set_yticks([-0.2, -0.1, 0.0, 0.1, 0.2])
    ax_l.set_yticklabels(["-0.2", "-0.1", "0", "0.1", "0.2"], fontsize=15.5)
    ax_l.tick_params(axis="both", length=5.0, width=1.35, direction="out", colors="#111111", pad=4)

    for sp in ("top", "right"):
        ax_l.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_l.spines[sp].set_linewidth(1.55)
        ax_l.spines[sp].set_color("#111111")

    # ------------------------------------------------------------------
    # Right PCoA panel: 核心样本
    # ------------------------------------------------------------------
    ax_r = fig.add_axes([0.625, 0.130, 0.345, 0.505], facecolor="#FFFFFF")

    a_pts, a_ell, b_pts, b_ell = _build_right_data()
    _draw_group_spider(
        ax_r, b_pts, colors["B_2"], b_ell,
        marker_size=46, edge_lw=1.0, spider_lw=0.88,
        ell_lw=2.55, plus_size=12.5, plus_mew=1.45, zorder_base=3,
    )
    _draw_group_spider(
        ax_r, a_pts, colors["A_2"], a_ell,
        marker_size=46, edge_lw=1.0, spider_lw=0.88,
        ell_lw=2.55, plus_size=12.5, plus_mew=1.45, zorder_base=6,
    )

    ax_r.text(0.205, -0.305, "$P < 0.01$", fontsize=17.0, color="#111111",
              ha="center", va="center")

    ax_r.set_title("核心样本", fontsize=19.0, fontweight="bold", color="#111111", pad=10)
    ax_r.set_xlabel("主坐标 1  21.18%", fontsize=17.0, color="#111111", labelpad=8)
    ax_r.set_ylabel("主坐标 2  17.82%", fontsize=17.0, color="#111111", labelpad=7)

    ax_r.set_xlim(-0.285, 0.365)
    ax_r.set_ylim(-0.365, 0.282)
    ax_r.set_xticks([-0.2, 0.0, 0.2])
    ax_r.set_xticklabels(["-0.2", "0", "0.2"], fontsize=15.5)
    ax_r.set_yticks([-0.2, 0.0, 0.2])
    ax_r.set_yticklabels(["-0.2", "0", "0.2"], fontsize=15.5)
    ax_r.tick_params(axis="both", length=5.0, width=1.35, direction="out", colors="#111111", pad=4)

    for sp in ("top", "right"):
        ax_r.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_r.spines[sp].set_linewidth(1.55)
        ax_r.spines[sp].set_color("#111111")

    # Invisible corner anchors to guarantee exact AR = 1.400 with bbox_inches="tight"
    fig.patches.append(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure,
                  facecolor="none", edgecolor="none", linewidth=0.0)
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
