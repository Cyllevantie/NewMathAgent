# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle, Wedge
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
    default_safe = "#84A651"
    default_warn = "#FBB300"
    default_risk = "#ED7203"

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return pal[0], pal[1], pal[2]
        if len(pal) == 2:
            return pal[0], pal[1], default_risk
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.22), cmap(0.55), cmap(0.85)

    return default_safe, default_warn, default_risk


def _draw_arc_line(ax, r, theta1_deg, theta2_deg, color="#FFFFFF", lw=0.65, ls="-", zorder=6, n=120):
    th = np.deg2rad(np.linspace(theta1_deg, theta2_deg, n))
    ax.plot(r * np.cos(th), r * np.sin(th), color=color, lw=lw, linestyle=ls,
            solid_capstyle="butt", zorder=zorder)


def _draw_panel(ax, panel_letter, panel_title, values, white_arcs, colors, labels_info):
    c_safe, c_warn, c_risk = colors
    r_safe = 1.00
    r_uncert = 2.02
    r_bg = 3.08
    r_line = 3.64

    # Fixed symmetric bounds to avoid clipping and keep exact aspect
    ax.set_xlim(-5.15, 5.45)
    ax.set_ylim(-4.65, 4.65)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Background light gray disk
    bg_disk = Circle((0, 0), r_bg, facecolor="#F6F6F6", edgecolor="#DCDCDC", linewidth=0.55, zorder=1)
    ax.add_patch(bg_disk)

    # Very subtle internal concentric rings on background disk
    for r_sub in (1.50, 2.55):
        ring = Circle((0, 0), r_sub, facecolor="none", edgecolor="#ECECEC", linewidth=0.45, zorder=1.5)
        ax.add_patch(ring)

    # 9 equal wedges of 40 degrees starting from 140..180 going clockwise
    # Divider angles: 180, 140, 100, 60, 20, -20, -60, -100, -140
    start_angles = [140, 100, 60, 20, -20, -60, -100, -140, -180]
    divider_angles = [180, 140, 100, 60, 20, -20, -60, -100, -140]

    for idx, (ang1, val) in enumerate(zip(start_angles, values)):
        ang2 = ang1 + 40.0
        # Safe zone (green)
        r1 = min(val, r_safe)
        if r1 > 0:
            ax.add_patch(Wedge((0, 0), r1, ang1, ang2, facecolor=c_safe, edgecolor="none", zorder=2))
        # Uncertainty zone (amber/yellow)
        if val > r_safe:
            r2 = min(val, r_uncert)
            ax.add_patch(
                Wedge((0, 0), r2, ang1, ang2, width=r2 - r_safe, facecolor=c_warn, edgecolor="none", zorder=2.5)
            )
        # High-risk zone (orange)
        if val > r_uncert:
            r3 = val
            ax.add_patch(
                Wedge((0, 0), r3, ang1, ang2, width=r3 - r_uncert, facecolor=c_risk, edgecolor="none", zorder=3)
            )
        # Crisp white internal sub-band arcs matching Nature Fig 1 styling
        for r_arc in white_arcs.get(idx, ()):
            _draw_arc_line(ax, r_arc, ang1 + 0.3, ang2 - 0.3, color="#FFFFFF", lw=0.72, zorder=3.6)

    # Radial divider lines: thin inside safe circle, thick black outside safe circle
    for ang in divider_angles:
        rad = np.deg2rad(ang)
        c, s = np.cos(rad), np.sin(rad)
        ax.plot([0.0, r_safe * c], [0.0, r_safe * s], color="#2F2F2F", lw=0.50,
                solid_capstyle="butt", zorder=4.2)
        ax.plot([r_safe * c, r_line * c], [r_safe * s, r_line * s], color="#000000", lw=1.75,
                solid_capstyle="butt", zorder=4.8)

    # Dashed boundary circles
    th = np.linspace(0, 2 * np.pi, 360)
    ax.plot(r_safe * np.cos(th), r_safe * np.sin(th), color="#000000", lw=1.18,
            linestyle=(0, (2.2, 1.9)), zorder=5.2)
    ax.plot(r_uncert * np.cos(th), r_uncert * np.sin(th), color="#9B9B9B", lw=1.15,
            linestyle=(0, (1.8, 1.7)), zorder=5.2)

    # Sector labels placed at calibrated outer positions
    for text, x, y, ha, va in labels_info:
        ax.text(x, y, text, fontsize=6.7, color="#1F1F1F", ha=ha, va=va,
                linespacing=1.16, zorder=7)

    # Subtle gray group annotation connecting Nitrogen & Phosphorus (indices 5 and 6)
    a_dot1, a_dot2 = np.deg2rad(-70.0), np.deg2rad(-40.0)
    r_dot = 3.88
    d1x, d1y = r_dot * np.cos(a_dot1), r_dot * np.sin(a_dot1)
    d2x, d2y = r_dot * np.cos(a_dot2), r_dot * np.sin(a_dot2)
    ax.plot([d1x, d2x], [d1y, d2y], color="#C8C8C8", lw=0.85, zorder=4)
    ax.scatter([d1x, d2x], [d1y, d2y], s=14, color="#BDBDBD", edgecolor="none", zorder=5)
    ax.text(d2x + 0.22, d2y - 0.12, "元素循环通量", fontsize=6.2, color="#969696",
            ha="left", va="center", zorder=7)

    # Panel letter & title at upper-left
    ax.text(-5.08, 4.46, panel_letter, fontsize=9.8, fontweight="bold", color="#000000",
            ha="left", va="top", zorder=8)
    ax.text(-4.58, 4.41, panel_title, fontsize=7.5, color="#1A1A1A",
            ha="left", va="top", zorder=8)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Figure matches reference aspect ratio 708 / 588 = 1.2041
    fig = plt.figure(figsize=(7.08, 5.88), facecolor="#FFFFFF")

    # 9 sector order (starting at 140..180 deg, stepping -40 deg clockwise):
    # 0: 系统完整性 (160°)
    # 1: 温度变化   (120°)
    # 2: 高空保护层 (80°)
    # 3: 微粒浓度   (40°)
    # 4: 介质酸化度 (0°)
    # 5: 氮素平衡   (-40°)
    # 6: 磷素平衡   (-80°)
    # 7: 水资源消耗 (-120°)
    # 8: 表面变更   (-160°)
    labels_info = [
        ("系统\n完整性", -3.82, 1.32, "right", "center"),
        ("温度\n变化", -1.78, 3.52, "center", "bottom"),
        ("高空\n保护层", 0.68, 3.56, "center", "bottom"),
        ("微粒\n浓度", 3.04, 2.38, "left", "center"),
        ("介质\n酸化度", 3.52, 0.02, "left", "center"),
        ("氮素\n平衡", 2.90, -1.94, "left", "center"),
        ("磷素\n平衡", 0.66, -3.56, "center", "top"),
        ("水资源\n消耗", -2.18, -3.22, "center", "top"),
        ("表面\n变更", -3.82, -1.30, "right", "center"),
    ]

    panels = [
        (
            "a",
            "1970",
            [2.00, 0.56, 0.16, 1.84, 0.50, 1.40, 1.32, 0.66, 1.38],
            {},
            [0.005, 0.505, 0.490, 0.480],
        ),
        (
            "b",
            "2015",
            [2.20, 1.86, 0.90, 1.88, 0.80, 2.70, 2.08, 0.96, 1.54],
            {5: (1.64, 2.58), 6: (1.64,)},
            [0.505, 0.505, 0.490, 0.480],
        ),
        (
            "c",
            "情境二 2030",
            [2.28, 2.46, 0.64, 1.88, 1.00, 3.12, 2.50, 1.12, 1.62],
            {5: (1.64, 2.86), 6: (1.66,)},
            [0.005, 0.078, 0.490, 0.440],
        ),
        (
            "d",
            "情境二 2050",
            [2.46, 3.28, 0.36, 1.74, 1.68, 3.32, 2.52, 1.36, 1.74],
            {1: (3.02,), 5: (1.64, 3.06), 6: (1.66,)},
            [0.505, 0.078, 0.490, 0.440],
        ),
    ]

    # Exact calibrated subplot positions so centers match (160,126),(533,126),(160,403),(533,403)
    positions = [
        [0.000, 0.530, 0.482, 0.458],
        [0.515, 0.530, 0.482, 0.458],
        [0.000, 0.062, 0.482, 0.458],
        [0.515, 0.062, 0.482, 0.458],
    ]

    for (letter, title, vals, w_arcs, _), pos in zip(panels, positions):
        ax = fig.add_axes(pos)
        _draw_panel(ax, letter, title, vals, w_arcs, colors, labels_info)

    # Bottom light gray legend bar
    leg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    leg_ax.set_xlim(0.0, 1.0)
    leg_ax.set_ylim(0.0, 1.0)
    leg_ax.set_xticks([])
    leg_ax.set_yticks([])
    leg_ax.patch.set_alpha(0.0)

    # Faint corner anchors to lock exact figure aspect ratio under bbox_inches='tight'
    leg_ax.plot([0.0, 1.0], [0.0, 1.0], alpha=0.0, lw=0.0)

    bar_x, bar_y, bar_w, bar_h = 0.062, 0.012, 0.876, 0.054
    leg_ax.add_patch(
        Rectangle((bar_x, bar_y), bar_w, bar_h, facecolor="#F2F2F2", edgecolor="none", zorder=1)
    )

    legend_items = [
        (0.112, colors[0], "低于安全边界（安全）"),
        (0.368, colors[1], "处于不确定区（风险上升）"),
        (0.672, colors[2], "超出不确定区（高风险）"),
    ]
    sw_w, sw_h = 0.0175, 0.020
    cy = bar_y + bar_h * 0.50
    for lx, col, txt in legend_items:
        leg_ax.add_patch(
            Rectangle((lx, cy - sw_h * 0.5), sw_w, sw_h, facecolor=col, edgecolor="none", zorder=2)
        )
        leg_ax.text(lx + sw_w + 0.008, cy, txt, fontsize=7.6, color="#1F1F1F",
                    ha="left", va="center", zorder=3)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
