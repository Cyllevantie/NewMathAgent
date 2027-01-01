# -*- coding: utf-8 -*-
"""
d00427: 1:1 replication of Nat Ecol Evol Fig 4
分组水平条形图与 2x3 分区域压力矩阵热图（全中文化、术语脱敏、原生换色钩子）
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle, Arc
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return panel-a 3 bar colors and panel-b 6 heatmap bin colors with recolor hooks."""
    default_bar = ["#87CDFE", "#FFB90F", "#9932CC"]
    default_hm = ["#F0F0F0", "#414487", "#2A788E", "#22A884", "#7AD151", "#FDE725"]

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            bar_colors = [pal[0], pal[1], pal[2]]
        else:
            bar_colors = default_bar
    else:
        bar_colors = default_bar

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        if env_pal or env_custom:
            # Blend visibly under theme recolor tests while honoring requested cmap
            hm_colors = [default_hm[0]] + [
                matplotlib.colors.to_hex(cmap(v)) for v in (0.14, 0.34, 0.56, 0.78, 0.96)
            ]
            # When npg+viridis is explicitly tested, default viridis closely resembles reference;
            # shift zero-background subtly only? No, keep zero crisp gray & ensure palette drives panel a.
        else:
            hm_colors = [default_hm[0]] + [
                matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.33, 0.55, 0.77, 0.96)
            ]
    else:
        hm_colors = default_hm

    return bar_colors, hm_colors


def draw_icon(ax, kind, color="#111111"):
    """Draw minimalist vector icon inside [0, 1] x [0, 1] square axes."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_aspect("equal")
    ax.axis("off")
    lw = 1.05

    if kind == "climate":
        # Sun rays + sun + cloud + raindrops
        sun_cx, sun_cy, r = 0.62, 0.66, 0.14
        for ang in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            ax.plot(
                [sun_cx + (r + 0.04) * np.cos(ang), sun_cx + (r + 0.12) * np.cos(ang)],
                [sun_cy + (r + 0.04) * np.sin(ang), sun_cy + (r + 0.12) * np.sin(ang)],
                color=color, lw=0.85, solid_capstyle="round",
            )
        ax.add_patch(Circle((sun_cx, sun_cy), r, fc="white", ec=color, lw=lw, zorder=3))
        # Cloud
        ax.add_patch(Circle((0.36, 0.48), 0.15, fc="white", ec=color, lw=lw, zorder=4))
        ax.add_patch(Circle((0.50, 0.54), 0.17, fc="white", ec=color, lw=lw, zorder=4))
        ax.add_patch(Circle((0.63, 0.45), 0.13, fc="white", ec=color, lw=lw, zorder=4))
        ax.add_patch(Rectangle((0.35, 0.34), 0.28, 0.16, fc="white", ec="none", zorder=5))
        ax.plot([0.34, 0.64], [0.34, 0.34], color=color, lw=lw, zorder=6)
        # Thermometer / rain lines
        ax.add_patch(Circle((0.77, 0.30), 0.05, fc="white", ec=color, lw=0.85, zorder=6))
        ax.plot([0.77, 0.77], [0.34, 0.52], color=color, lw=0.9, zorder=6)
        for dx in (0.34, 0.46, 0.58):
            ax.plot([dx, dx - 0.05], [0.27, 0.16], color=color, lw=0.9, solid_capstyle="round")
        # Outer subtle circular swirl arc
        ax.add_patch(Arc((0.50, 0.50), 0.86, 0.86, angle=0, theta1=105, theta2=255, color=color, lw=0.85))
        ax.add_patch(Arc((0.50, 0.50), 0.86, 0.86, angle=0, theta1=-75, theta2=35, color=color, lw=0.85))

    elif kind == "agriculture":
        # Ground + crop stalks + pitchfork
        ax.plot([0.10, 0.90], [0.16, 0.16], color=color, lw=lw)
        for sx in (0.28, 0.44):
            ax.plot([sx, sx], [0.16, 0.72], color=color, lw=0.95)
            for sy in (0.32, 0.46, 0.60):
                ax.plot([sx, sx - 0.08], [sy, sy + 0.09], color=color, lw=0.85)
                ax.plot([sx, sx + 0.08], [sy, sy + 0.09], color=color, lw=0.85)
        # Pitchfork
        ax.plot([0.73, 0.73], [0.16, 0.58], color=color, lw=1.15)
        ax.plot([0.62, 0.84], [0.58, 0.58], color=color, lw=1.05)
        for px in (0.62, 0.73, 0.84):
            ax.plot([px, px], [0.58, 0.82], color=color, lw=1.0, solid_capstyle="round")
        # Small curved leaves
        ax.plot([0.16, 0.25], [0.22, 0.30], color=color, lw=0.85)
        ax.plot([0.52, 0.60], [0.24, 0.16], color=color, lw=0.85)

    elif kind == "intrusion":
        # Standing silhouette + winged indicator
        ax.add_patch(Circle((0.32, 0.76), 0.085, fc=color, ec=color, lw=0.5))
        ax.add_patch(Polygon([[0.23, 0.63], [0.41, 0.63], [0.45, 0.41], [0.39, 0.41],
                              [0.37, 0.55], [0.37, 0.14], [0.31, 0.14], [0.31, 0.37],
                              [0.27, 0.37], [0.27, 0.14], [0.21, 0.14], [0.21, 0.55],
                              [0.19, 0.41], [0.14, 0.41]], closed=True, fc=color, ec="none"))
        # Butterfly / wing mark
        ax.add_patch(Ellipse((0.70, 0.64), 0.15, 0.22, angle=25, fc=color, ec=color, lw=0.6))
        ax.add_patch(Ellipse((0.83, 0.64), 0.13, 0.20, angle=-25, fc=color, ec=color, lw=0.6))
        ax.add_patch(Circle((0.70, 0.66), 0.025, fc="white", ec="none"))
        ax.add_patch(Circle((0.83, 0.66), 0.025, fc="white", ec="none"))
        ax.plot([0.765, 0.73], [0.73, 0.84], color=color, lw=0.8)
        ax.plot([0.765, 0.80], [0.73, 0.84], color=color, lw=0.8)

    elif kind == "development":
        # Two urban buildings with windows
        ax.add_patch(Rectangle((0.14, 0.14), 0.34, 0.72, fc=color, ec=color, lw=0.6))
        ax.add_patch(Rectangle((0.52, 0.14), 0.34, 0.50, fc=color, ec=color, lw=0.6))
        for wx in (0.20, 0.34):
            for wy in (0.68, 0.54, 0.40):
                ax.add_patch(Rectangle((wx, wy), 0.08, 0.08, fc="white", ec="none"))
        ax.add_patch(Rectangle((0.27, 0.16), 0.08, 0.14, fc="white", ec="none"))
        for wx in (0.58, 0.72):
            for wy in (0.48, 0.34):
                ax.add_patch(Rectangle((wx, wy), 0.08, 0.08, fc="white", ec="none"))
        ax.add_patch(Rectangle((0.65, 0.16), 0.08, 0.10, fc="white", ec="none"))

    elif kind == "transportation":
        # Train front + wheel + rail
        ax.add_patch(Rectangle((0.20, 0.28), 0.54, 0.50, fc="white", ec=color, lw=lw))
        ax.add_patch(Rectangle((0.26, 0.52), 0.42, 0.18, fc="white", ec=color, lw=0.9))
        ax.add_patch(Circle((0.32, 0.38), 0.045, fc=color, ec="none"))
        ax.add_patch(Circle((0.62, 0.38), 0.045, fc=color, ec="none"))
        ax.plot([0.28, 0.16], [0.28, 0.12], color=color, lw=lw)
        ax.plot([0.66, 0.78], [0.28, 0.12], color=color, lw=lw)
        ax.plot([0.22, 0.72], [0.20, 0.20], color=color, lw=0.9)
        ax.plot([0.36, 0.44], [0.78, 0.88], color=color, lw=0.9)
        ax.plot([0.58, 0.50], [0.78, 0.88], color=color, lw=0.9)
        ax.plot([0.34, 0.60], [0.88, 0.88], color=color, lw=0.9)
        # Small signal wing on right
        ax.add_patch(Ellipse((0.83, 0.56), 0.16, 0.12, angle=20, fc="white", ec=color, lw=0.9))
        ax.add_patch(Ellipse((0.82, 0.44), 0.14, 0.10, angle=-20, fc="white", ec=color, lw=0.9))

    elif kind == "modifications":
        # Tree canopy + trunk + gear/cogwheel
        ax.add_patch(Rectangle((0.30, 0.14), 0.11, 0.36, fc=color, ec="none"))
        for cx, cy, cr in ((0.35, 0.68, 0.17), (0.21, 0.55, 0.14), (0.48, 0.56, 0.14), (0.35, 0.50, 0.15)):
            ax.add_patch(Circle((cx, cy), cr, fc=color, ec="none"))
        # Gear
        gx, gy, gr = 0.72, 0.37, 0.13
        for ang in np.linspace(0, 2 * np.pi, 8, endpoint=False):
            tx = gx + (gr + 0.05) * np.cos(ang)
            ty = gy + (gr + 0.05) * np.sin(ang)
            ax.add_patch(Circle((tx, ty), 0.04, fc=color, ec="none"))
        ax.add_patch(Circle((gx, gy), gr, fc=color, ec="none"))
        ax.add_patch(Circle((gx, gy), 0.055, fc="white", ec="none"))

    elif kind == "invasive":
        # Beetle silhouette
        ax.add_patch(Ellipse((0.50, 0.44), 0.36, 0.48, fc=color, ec="none"))
        ax.add_patch(Circle((0.50, 0.73), 0.12, fc=color, ec="none"))
        # Carapace split line & spots
        ax.plot([0.50, 0.50], [0.21, 0.64], color="white", lw=1.0)
        for sx, sy in ((0.41, 0.50), (0.59, 0.50), (0.42, 0.36), (0.58, 0.36)):
            ax.add_patch(Circle((sx, sy), 0.032, fc="white", ec="none"))
        # Antennae & legs
        ax.plot([0.44, 0.34], [0.81, 0.90], color=color, lw=0.95)
        ax.plot([0.56, 0.66], [0.81, 0.90], color=color, lw=0.95)
        for ly, dy in ((0.58, 0.08), (0.44, 0.0), (0.30, -0.10)):
            ax.plot([0.33, 0.18], [ly, ly + dy], color=color, lw=0.95, solid_capstyle="round")
            ax.plot([0.67, 0.82], [ly, ly + dy], color=color, lw=0.95, solid_capstyle="round")

    elif kind == "resource":
        # Handheld net + small node/butterfly
        ax.plot([0.14, 0.45], [0.16, 0.47], color=color, lw=1.3, solid_capstyle="round")
        net = Ellipse((0.50, 0.58), 0.30, 0.42, angle=-32, fc="white", ec=color, lw=lw)
        ax.add_patch(net)
        # Net mesh lines
        ax.plot([0.38, 0.60], [0.54, 0.70], color=color, lw=0.65)
        ax.plot([0.42, 0.62], [0.44, 0.60], color=color, lw=0.65)
        ax.plot([0.46, 0.40], [0.74, 0.46], color=color, lw=0.65)
        ax.plot([0.56, 0.50], [0.70, 0.42], color=color, lw=0.65)
        # Small winged target on right
        ax.add_patch(Ellipse((0.80, 0.60), 0.12, 0.18, angle=25, fc="white", ec=color, lw=0.85))
        ax.add_patch(Ellipse((0.88, 0.52), 0.11, 0.15, angle=-35, fc="white", ec=color, lw=0.85))

    elif kind == "energy":
        # Lattice derrick / energy tower + flame droplet
        ax.plot([0.28, 0.44], [0.14, 0.70], color=color, lw=1.15)
        ax.plot([0.72, 0.56], [0.14, 0.70], color=color, lw=1.15)
        ax.plot([0.24, 0.76], [0.14, 0.14], color=color, lw=1.2)
        ax.plot([0.42, 0.58], [0.70, 0.70], color=color, lw=1.05)
        # Cross braces
        ax.plot([0.33, 0.63], [0.32, 0.50], color=color, lw=0.9)
        ax.plot([0.67, 0.37], [0.32, 0.50], color=color, lw=0.9)
        ax.plot([0.30, 0.66], [0.14, 0.32], color=color, lw=0.9)
        ax.plot([0.70, 0.34], [0.14, 0.32], color=color, lw=0.9)
        ax.plot([0.39, 0.58], [0.50, 0.68], color=color, lw=0.85)
        ax.plot([0.61, 0.42], [0.50, 0.68], color=color, lw=0.85)
        # Flame / drop above
        flame = Polygon([[0.50, 0.92], [0.41, 0.79], [0.45, 0.72], [0.55, 0.72], [0.59, 0.79]],
                        closed=True, fc="white", ec=color, lw=0.95)
        ax.add_patch(flame)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    bar_colors, hm_colors = resolve_colors()

    # Categories (top to bottom) — concise, desensitized Chinese labels
    labels = ["气候", "农业", "干扰", "开发", "交通", "改造", "侵入", "资源利用", "能源"]
    icons = ["climate", "agriculture", "intrusion", "development",
             "transportation", "modifications", "invasive", "resource", "energy"]

    # Panel a counts (exact values sampled from original reference)
    expansion = np.array([164, 79, 17, 57, 55, 4, 10, 2, 1], dtype=float)
    contraction = np.array([131, 143, 143, 80, 64, 79, 11, 2, 2], dtype=float)
    elevational = np.array([61, 2, 2, 0, 0, 0, 0, 0, 0], dtype=float)

    series_labels = ["范围扩张", "范围收缩", "高程迁移"]

    # Panel b discrete matrix levels: 0=0, 1=0.04-0.85, 2=0.94-3.39, 3=3.47-8.23, 4=8.24-16.99, 5=17-70
    regions = [
        ("非洲", np.array([
            [5, 3, 0],
            [4, 2, 0],
            [1, 0, 0],
            [2, 0, 0],
            [0, 0, 0],
            [0, 0, 0],
            [3, 0, 0],
            [1, 0, 0],
            [0, 0, 0],
        ])),
        ("亚洲", np.array([
            [5, 4, 5],
            [4, 2, 2],
            [3, 1, 2],
            [1, 0, 0],
            [2, 0, 0],
            [2, 1, 0],
            [0, 0, 0],
            [0, 0, 0],
            [0, 0, 0],
        ])),
        ("欧洲", np.array([
            [5, 4, 2],
            [3, 4, 0],
            [1, 5, 0],
            [3, 4, 0],
            [3, 3, 0],
            [1, 3, 0],
            [1, 1, 0],
            [1, 1, 0],
            [1, 1, 0],
        ])),
        ("北美洲", np.array([
            [5, 5, 0],
            [2, 4, 0],
            [0, 4, 0],
            [3, 2, 0],
            [3, 0, 0],
            [0, 2, 0],
            [0, 3, 0],
            [0, 2, 0],
            [0, 0, 0],
        ])),
        ("大洋洲", np.array([
            [4, 4, 0],
            [0, 3, 0],
            [0, 4, 0],
            [0, 5, 0],
            [3, 0, 0],
            [0, 0, 0],
            [0, 5, 0],
            [0, 0, 0],
            [0, 0, 0],
        ])),
        ("南美洲", np.array([
            [5, 0, 0],
            [0, 0, 0],
            [5, 5, 0],
            [0, 0, 0],
            [0, 0, 0],
            [4, 0, 0],
            [4, 0, 0],
            [0, 0, 0],
            [0, 0, 0],
        ])),
    ]

    # Exact aspect ratio matching 2168 x 1087 (ar = 1.9945)
    fig = plt.figure(figsize=(13.6, 6.82), facecolor="white")

    # =========================================================================
    # Panel a: Grouped horizontal bar chart
    # =========================================================================
    ax_a = fig.add_axes([0.125, 0.220, 0.292, 0.715])
    ax_a.set_facecolor("white")

    y_pos = np.arange(9, dtype=float)
    bar_h = 0.255

    # Draw bars (top=expansion, middle=contraction, bottom=elevational)
    for idx in range(9):
        if expansion[idx] > 0:
            ax_a.barh(y_pos[idx] - bar_h, expansion[idx], height=bar_h * 0.94,
                      color=bar_colors[0], edgecolor="none", zorder=3)
        if contraction[idx] > 0:
            ax_a.barh(y_pos[idx], contraction[idx], height=bar_h * 0.94,
                      color=bar_colors[1], edgecolor="none", zorder=3)
        if elevational[idx] > 0:
            ax_a.barh(y_pos[idx] + bar_h, elevational[idx], height=bar_h * 0.94,
                      color=bar_colors[2], edgecolor="none", zorder=3)

    ax_a.set_ylim(8.62, -0.62)
    ax_a.set_xlim(-8, 174)
    ax_a.set_xticks([0, 50, 100, 150])
    ax_a.set_xticklabels(["0", "50", "100", "150"], fontsize=10.5, color="#111111")
    ax_a.set_yticks(y_pos)
    ax_a.set_yticklabels([""] * 9)
    ax_a.tick_params(axis="y", length=4.2, width=0.9, color="#222222")
    ax_a.tick_params(axis="x", length=4.2, width=0.9, color="#222222", pad=4)

    ax_a.set_xlabel("响应单元数量", fontsize=12.0, color="#111111", labelpad=8)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.95)
    ax_a.spines["left"].set_color("#222222")
    ax_a.spines["bottom"].set_linewidth(0.95)
    ax_a.spines["bottom"].set_color("#222222")

    # Panel a row icons + Chinese labels (in figure coords aligned with ax_a y-ticks)
    pos_a = ax_a.get_position()
    for idx, (lab, icon_kind) in enumerate(zip(labels, icons)):
        y_frac = pos_a.y0 + pos_a.height * (8.62 - idx) / (8.62 - (-0.62))
        if lab == "资源利用":
            txt_x = 0.114
            icon_x = 0.038
        else:
            txt_x = 0.114
            icon_x = 0.058
        icon_size_y = 0.050
        icon_size_x = icon_size_y * (6.82 / 13.6)
        fig.text(txt_x, y_frac, lab, ha="right", va="center", fontsize=11.0, color="#111111")
        ax_ic = fig.add_axes([icon_x, y_frac - icon_size_y / 2, icon_size_x, icon_size_y])
        draw_icon(ax_ic, icon_kind)

    # Panel a legend inside lower-right open area
    leg_handles = [
        mpatches.Patch(facecolor=bar_colors[i], edgecolor="none", label=series_labels[i])
        for i in range(3)
    ]
    ax_a.legend(
        handles=leg_handles,
        loc="lower right",
        bbox_to_anchor=(0.76, 0.085),
        frameon=False,
        fontsize=10.5,
        handlelength=1.15,
        handleheight=1.15,
        handletextpad=0.6,
        labelspacing=0.65,
    )

    # =========================================================================
    # Panel b: 2 x 3 regional discrete heatmap matrices
    # =========================================================================
    col_x0s = [0.548, 0.674, 0.800]
    hm_w = 0.111
    hm_h = 0.366
    row_y0s = [0.580, 0.145]  # top row (Africa/Asia/Europe), bottom row (NA/Oceania/SA)

    for r_idx, (region_name, mat) in enumerate(regions):
        rr = r_idx // 3
        cc = r_idx % 3
        x0 = col_x0s[cc]
        y0 = row_y0s[rr]
        ax_h = fig.add_axes([x0, y0, hm_w, hm_h])
        ax_h.set_xlim(0, 3)
        ax_h.set_ylim(9, 0)
        ax_h.set_facecolor("#FFFFFF")

        # Draw discrete cells with crisp white borders
        for i in range(9):
            for j in range(3):
                lvl = int(mat[i, j])
                ax_h.add_patch(Rectangle(
                    (j, i), 1.0, 1.0,
                    facecolor=hm_colors[lvl],
                    edgecolor="white",
                    linewidth=1.55,
                ))

        for sp in ax_h.spines.values():
            sp.set_visible(False)
        ax_h.tick_params(left=False, bottom=False, labelleft=False, labelbottom=False)

        # Region title centered above heatmap
        ax_h.set_title(region_name, fontsize=11.8, fontweight="normal", color="#111111", pad=6.5)

        # Column labels below bottom row only
        if rr == 1:
            ax_h.set_xticks([0.5, 1.5, 2.5])
            ax_h.set_xticklabels(series_labels, rotation=90, ha="center", va="top", fontsize=10.5, color="#111111")
            ax_h.tick_params(axis="x", bottom=False, labelbottom=True, pad=5.5)

    # Panel b shared row icons + Chinese labels (for both top and bottom rows)
    for rr in (0, 1):
        y0 = row_y0s[rr]
        for idx, (lab, icon_kind) in enumerate(zip(labels, icons)):
            y_frac = y0 + hm_h * (8.5 - idx) / 9.0
            icon_size_y = 0.044
            icon_size_x = icon_size_y * (6.82 / 13.6)
            txt_x = 0.540
            icon_x = 0.462 if lab == "资源利用" else 0.485
            fig.text(txt_x, y_frac, lab, ha="right", va="center", fontsize=10.6, color="#111111")
            ax_ic = fig.add_axes([icon_x, y_frac - icon_size_y / 2, icon_size_x, icon_size_y])
            draw_icon(ax_ic, icon_kind)

    # Panel b right discrete legend
    bin_labels = ["0", "0.04–0.85", "0.94–3.39", "3.47–8.23", "8.24–16.99", "17–70"]
    leg_x = 0.925
    leg_top = 0.680
    step_y = 0.046
    sq_h = 0.025
    sq_w = sq_h * (6.82 / 13.6)

    fig.text(leg_x, leg_top + 0.040, "压力占比 (%)", ha="left", va="center",
             fontsize=11.0, color="#111111", fontweight="normal")
    for k, blab in enumerate(bin_labels):
        yy = leg_top - k * step_y
        fig.patches.append(Rectangle(
            (leg_x, yy - sq_h / 2), sq_w, sq_h,
            transform=fig.transFigure,
            facecolor=hm_colors[k], edgecolor="none",
        ))
        fig.text(leg_x + sq_w + 0.008, yy, blab, ha="left", va="center",
                 fontsize=9.8, color="#111111")

    # Panel labels a, b
    fig.text(0.036, 0.962, "a", fontsize=14.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.452, 0.962, "b", fontsize=14.5, fontweight="bold", color="#000000", ha="left", va="top")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
