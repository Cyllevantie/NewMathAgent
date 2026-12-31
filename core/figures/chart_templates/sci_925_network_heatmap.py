# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    PathPatch,
    Polygon,
    Rectangle,
)
from matplotlib.path import Path as MplPath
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
    """Resolve default colors and recolor hooks for palette/cmap swaps."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact discrete 5-bin palette inspired by the source figure (#FFF3B0 -> #0B0414)
    default_bins = ["#FFF3B0", "#F8A783", "#DB5872", "#612F6C", "#090410"]
    accent_green = "#5E9144"
    accent_blue = "#2B5F86"
    accent_purple = "#6C5FA8"
    hub_grey = "#989898"
    node_grey = "#C2C2C2"
    edge_grey = "#AEAFB0"
    ribbon_light = "#E2E0DD"
    ribbon_mid = "#CCCBCA"
    ribbon_dark = "#AEAFB0"

    recolored = bool(pal_env or custom_env or cmap_env)
    pal = None
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        heat_bins = [cm(v) for v in (0.16, 0.36, 0.56, 0.78, 0.96)]
        accent_green = cm(0.28)
        accent_blue = cm(0.75)
        accent_purple = cm(0.65)
        hub_grey = cm(0.60)
        node_grey = cm(0.32)
        edge_grey = cm(0.46)
    elif pal is not None:
        # Build a smooth 5-bin sequential ramp + strong accent swap
        ramp = LinearSegmentedColormap.from_list("nma_recolor", pal[:5], N=256)
        heat_bins = [ramp(v) for v in (0.05, 0.30, 0.55, 0.78, 0.98)]
        accent_green = pal[0]
        accent_blue = pal[1 % len(pal)]
        accent_purple = pal[2 % len(pal)]
        hub_grey = pal[1 % len(pal)]
        node_grey = pal[3 % len(pal)]
        edge_grey = pal[2 % len(pal)]
    else:
        heat_bins = default_bins

    if recolored and pal is not None and not cmap_env:
        ribbon_light = pal[0]
        ribbon_mid = pal[2 % len(pal)]
        ribbon_dark = pal[3 % len(pal)]
    elif recolored and cmap_env:
        cm = plt.get_cmap(cmap_env)
        ribbon_light = cm(0.18)
        ribbon_mid = cm(0.48)
        ribbon_dark = cm(0.72)

    return {
        "heat_bins": heat_bins,
        "accent_green": accent_green,
        "accent_blue": accent_blue,
        "accent_purple": accent_purple,
        "hub_grey": hub_grey,
        "node_grey": node_grey,
        "edge_grey": edge_grey,
        "ribbon_light": ribbon_light,
        "ribbon_mid": ribbon_mid,
        "ribbon_dark": ribbon_dark,
        "recolored": recolored,
    }


def _build_matrices():
    """Construct faithful sparse interaction matrices matching the source layout."""
    # 54 interface channel indices (matching source density)
    x_labels = [
        "2.37", "2.39", "2.40", "2.49", "2.50", "3.49",
        "3.50", "3.53", "3.54", "3.55", "3.56", "3.57",
        "3.58", "3.59", "3.60", "3.61", "4.49", "4.50",
        "4.51", "5.49", "5.50", "5.51", "5.54", "5.55",
        "5.56", "5.57", "5.58", "5.59", "5.60", "5.61",
        "5.64", "5.65", "5.66", "5.68", "5.69", "5.71",
        "5.72", "5.75", "6.29", "6.32", "6.33", "6.34",
        "6.36", "6.37", "6.38", "6.39", "6.40", "6.41",
        "6.44", "7.55", "7.56", "8.47", "8.48", "8.49",
    ]
    n_cols = len(x_labels)

    # 15 core axis H5 rows (bottom to top)
    h5_labels = [
        "H5.08", "H5.11", "H5.12", "H5.13", "H5.15",
        "H5.16", "H5.17", "H5.19", "H5.20", "H5.21",
        "H5.22", "H5.23", "H5.24", "H5.25", "H5.26",
    ]
    # 19 lower module unit rows (bottom to top)
    low_labels = [
        "U.A1.48", "U.A1.51", "U.A1.52", "U.A2.02", "U.A2.03",
        "U.B1.02", "U.B2.01", "U.B2.02", "U.B3.01", "U.B3.03",
        "U.C1.13", "U.C2.12", "U.C2.13", "U.C2.16", "U.C2.17",
        "U.C3.03", "U.C3.20", "U.C4.01", "U.C4.03",
    ]
    y_all_labels = low_labels + h5_labels

    # Values 1..5 represent bins (0=empty/white, 1=<=25, 2=25-50, 3=50-75, 4=75-100, 5=100-125)
    h5 = np.zeros((15, n_cols), dtype=float)

    def _set(row, entries):
        for c, v in entries:
            if 0 <= c < n_cols:
                h5[row, c] = v

    # H5.08 (row 0) - vertical orange tail at 3.57/3.58
    _set(0, [(18, 2), (19, 1)])
    # H5.11 (row 1)
    _set(1, [(18, 2), (19, 1)])
    # H5.12 (row 2)
    _set(2, [(10, 1), (11, 2), (12, 1), (15, 2), (16, 2), (17, 2), (18, 2), (27, 1)])
    # H5.13 (row 3)
    _set(3, [(27, 4), (30, 3), (31, 1)])
    # H5.15 (row 4)
    _set(4, [(16, 1), (17, 2), (18, 2), (20, 1)])
    # H5.16 (row 5)
    _set(5, [(9, 1), (10, 3), (11, 2), (13, 3), (14, 3), (15, 2), (16, 1),
             (23, 3), (27, 5), (28, 2), (30, 3), (31, 1)])
    # H5.17 (row 6)
    _set(6, [(11, 1), (12, 1), (28, 2), (29, 2), (30, 3), (33, 2), (34, 2)])
    # H5.19 (row 7)
    _set(7, [(9, 3), (10, 3), (13, 3), (14, 3), (19, 2), (20, 1), (29, 2), (32, 1)])
    # H5.20 (row 8) - green highlight box
    _set(8, [(10, 3), (14, 3), (20, 2), (22, 3), (23, 5), (26, 2), (27, 3),
             (28, 2), (31, 1), (34, 1), (37, 1)])
    # H5.21 (row 9)
    _set(9, [(51, 1), (52, 1), (53, 1)])
    # H5.22 (row 10)
    _set(10, [(2, 3), (3, 2), (5, 3), (13, 1), (50, 4), (51, 3), (52, 2)])
    # H5.23 (row 11) - iconic black hotspot around col 7-8
    _set(11, [(2, 3), (3, 2), (5, 2), (6, 3), (7, 3), (8, 5), (9, 4), (10, 3),
              (13, 3), (19, 1), (38, 2), (39, 1), (43, 2), (45, 3), (48, 1), (51, 3)])
    # H5.24 (row 12) - blue highlight box
    _set(12, [(37, 2), (38, 2), (39, 2), (40, 2), (41, 2), (42, 1), (43, 2),
              (44, 1), (45, 3), (46, 2), (47, 1), (48, 3), (50, 5), (51, 4), (52, 3), (53, 4)])
    # H5.25 (row 13)
    _set(13, [(9, 1), (13, 1), (19, 3), (22, 1), (23, 5), (24, 1), (26, 1),
              (38, 2), (39, 2), (40, 2), (42, 3), (43, 3), (44, 3), (45, 3)])
    # H5.26 (row 14)
    _set(14, [(23, 1), (26, 1), (27, 3), (28, 2), (30, 2), (31, 2), (34, 2),
              (38, 2), (39, 2), (41, 1), (42, 1)])

    low = np.zeros((19, n_cols), dtype=float)
    def _set_low(row, entries):
        for c, v in entries:
            if 0 <= c < n_cols:
                low[row, c] = v

    # Cluster near lower-center (U.A1..U.B3)
    _set_low(0, [(24, 1), (25, 1)])
    _set_low(1, [(23, 1), (24, 1)])
    _set_low(2, [(21, 2), (22, 1), (23, 2), (24, 1)])
    _set_low(3, [(21, 2), (22, 2)])
    _set_low(4, [(20, 1), (21, 2), (22, 1)])
    _set_low(5, [(18, 2), (19, 1)])
    _set_low(6, [(17, 1), (18, 2)])
    _set_low(7, [(18, 1)])
    _set_low(8, [(18, 1), (22, 1)])
    _set_low(9, [(18, 2), (22, 1)])

    # Cluster near mid-right (U.C1..U.C4)
    _set_low(10, [(37, 1), (38, 1)])
    _set_low(11, [(38, 1), (39, 1), (40, 1)])
    _set_low(12, [(39, 1), (40, 1)])
    _set_low(13, [(40, 1), (41, 1)])
    _set_low(14, [(41, 1), (42, 1)])
    _set_low(15, [(39, 2), (40, 1)])
    _set_low(16, [(33, 2), (35, 2), (39, 1), (41, 1)])

    full = np.vstack([low, h5])
    return full, h5, x_labels, y_all_labels, h5_labels


def _draw_helix_panel_a(ax, colors):
    """Draw a clean 3D-inspired coiled helix & ribbon schematic in pure Matplotlib."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    rng = np.random.default_rng(7)
    # Background coiled alpha-helix ribbons (layered translucent grey sinusoids)
    coils = [
        (0.28, 0.38, 0.24, 0.56, 0.055, 5.5, 0.0),
        (0.56, 0.44, 0.14, 0.48, 0.048, 5.0, 1.1),
        (0.68, 0.80, 0.16, 0.46, 0.045, 5.2, 2.0),
        (0.32, 0.66, 0.08, 0.28, 0.052, 4.0, 0.6),
        (0.18, 0.34, 0.42, 0.66, 0.040, 4.2, 1.6),
        (0.60, 0.85, 0.38, 0.58, 0.036, 3.8, 0.9),
    ]
    for x0, x1, y0, y1, amp, turns, ph in coils:
        t = np.linspace(0, 1, 220)
        cx = x0 + (x1 - x0) * t
        cy = y0 + (y1 - y0) * t
        dx = x1 - x0
        dy = y1 - y0
        norm = np.hypot(dx, dy) + 1e-9
        nx, ny = -dy / norm, dx / norm
        wave = np.sin(2 * np.pi * turns * t + ph)
        px = cx + amp * wave * nx
        py = cy + amp * wave * ny
        # Back stroke slightly darker
        ax.plot(px, py, color=colors["ribbon_mid"], lw=2.8, alpha=0.52,
                solid_capstyle="round", zorder=1)
        ax.plot(px, py, color=colors["ribbon_light"], lw=1.3, alpha=0.72,
                solid_capstyle="round", zorder=2)

    # Smooth connecting loops
    loop_pts = [
        [(0.18, 0.36), (0.28, 0.50), (0.42, 0.54)],
        [(0.42, 0.54), (0.56, 0.52), (0.72, 0.36)],
        [(0.34, 0.22), (0.50, 0.14), (0.68, 0.20)],
        [(0.28, 0.62), (0.40, 0.72), (0.54, 0.62)],
    ]
    for pts in loop_pts:
        verts = pts
        codes = [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3]
        ax.add_patch(PathPatch(MplPath(verts, codes), facecolor="none",
                               edgecolor=colors["ribbon_mid"], lw=2.2, alpha=0.65, zorder=2))

    # Central beta-sheet style arrows (crisp shaded grey polygons)
    sheet_arrows = [
        [(0.41, 0.44), (0.45, 0.44), (0.49, 0.60), (0.47, 0.63), (0.43, 0.59)],
        [(0.50, 0.46), (0.55, 0.46), (0.61, 0.61), (0.58, 0.64), (0.54, 0.60)],
        [(0.38, 0.58), (0.14, 0.53), (0.18, 0.49), (0.41, 0.53)],
        [(0.58, 0.42), (0.66, 0.26), (0.70, 0.28), (0.62, 0.44)],
    ]
    for poly in sheet_arrows:
        ax.add_patch(Polygon(poly, closed=True, facecolor=colors["ribbon_light"],
                             edgecolor=colors["ribbon_dark"], lw=0.7, alpha=0.92, zorder=3))

    # Prominent central H5 helix spine rising toward top-right
    t = np.linspace(0, 1, 240)
    cx = 0.44 + 0.16 * t
    cy = 0.36 + 0.51 * t
    wave = np.sin(2 * np.pi * 6.0 * t)
    # Helix ribbon shadow
    ax.plot(cx + 0.030 * wave, cy - 0.008 * wave, color="#78787C", lw=5.5,
            alpha=0.35, solid_capstyle="round", zorder=4)
    # Main H5 ribbon segments colored in subtle gradient + two highlighted caps
    for i in range(0, len(t) - 6, 4):
        seg_t = t[i]
        if 0.72 <= seg_t <= 0.84:
            col = colors["accent_green"]
            lw_s = 6.2
        elif 0.87 <= seg_t <= 0.99:
            col = colors["accent_blue"]
            lw_s = 6.2
        else:
            col = "#8C8C92" if wave[i] > 0 else "#C8C8CE"
            lw_s = 4.6
        ax.plot(
            cx[i:i + 5] + 0.028 * wave[i:i + 5],
            cy[i:i + 5] - 0.008 * wave[i:i + 5],
            color=col, lw=lw_s, solid_capstyle="round", zorder=5 if seg_t >= 0.72 else 4,
        )

    # Slight decorative scatter shading for delicate molecular texture
    sx = rng.normal(0.50, 0.16, 28)
    sy = rng.normal(0.42, 0.16, 28)
    ax.scatter(sx, sy, s=4, color=colors["ribbon_mid"], alpha=0.22, zorder=1)

    # Labels with generous breathing room around the central H5 helix
    ax.text(0.01, 0.70, "模块 α", fontsize=12.0, fontweight="bold",
            color="#88888C", va="center", ha="left")
    ax.text(0.60, 0.65, "H5", fontsize=13.5, fontweight="bold",
            color="#222222", va="center", ha="left",
            bbox=dict(boxstyle="round,pad=0.08", facecolor="#FFFFFF",
                      edgecolor="none", alpha=0.75))
    ax.text(0.41, 0.81, "锚点 A", fontsize=8.0, fontweight="bold",
            color=colors["accent_green"], va="center", ha="right")
    ax.text(0.69, 0.90, "锚点 B", fontsize=8.0, fontweight="bold",
            color=colors["accent_blue"], va="center", ha="left")


def _draw_schematic_panel_b(ax, colors):
    """Draw the stylized receptor-effector coupling icon and workflow label."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Top U-shaped interface dock
    dock_verts = [
        (0.07, 0.86), (0.12, 0.86), (0.12, 0.63),
        (0.24, 0.63), (0.24, 0.86), (0.29, 0.86),
        (0.29, 0.52), (0.07, 0.52), (0.07, 0.86),
    ]
    ax.add_patch(Polygon(dock_verts, closed=True, facecolor="#EBEBEB",
                         edgecolor="#222222", lw=1.15, joinstyle="round", zorder=3))
    # Subtle inner cavity fill
    ax.add_patch(Rectangle((0.12, 0.63), 0.12, 0.15, facecolor="#FFFFFF",
                           edgecolor="none", zorder=2))

    # Coupling connector arm (horizontal rounded bar)
    ax.add_patch(FancyBboxPatch((0.20, 0.50), 0.16, 0.055,
                                boxstyle="round,pad=0.01,rounding_size=0.02",
                                facecolor="#C8C8C8", edgecolor="#222222", lw=1.0, zorder=4))

    # Lower effector module (rounded body with notch)
    low_body = [
        (0.04, 0.44), (0.07, 0.50), (0.20, 0.49), (0.23, 0.43),
        (0.19, 0.37), (0.09, 0.36), (0.04, 0.44),
    ]
    ax.add_patch(Polygon(low_body, closed=True, facecolor="#9E9E9E",
                         edgecolor="#222222", lw=1.05, joinstyle="round", zorder=3))

    # Sub-module zig-zag base
    base_verts = [
        (0.09, 0.34), (0.26, 0.34), (0.29, 0.25), (0.24, 0.16),
        (0.11, 0.16), (0.07, 0.24), (0.09, 0.34),
    ]
    ax.add_patch(Polygon(base_verts, closed=True, facecolor="#B8B8B8",
                         edgecolor="#222222", lw=1.05, joinstyle="round", zorder=2))

    # Inner slot notches
    ax.plot([0.11, 0.24], [0.27, 0.27], color="#222222", lw=0.85, zorder=3)
    ax.plot([0.11, 0.24], [0.22, 0.22], color="#222222", lw=0.85, zorder=3)

    # Workflow arrow & text
    ax.text(0.64, 0.65, "接口 – 模块 α\n互作分析", fontsize=8.3, fontweight="bold",
            color="#222222", ha="center", va="center", linespacing=1.35)
    ax.add_patch(FancyArrowPatch((0.40, 0.47), (0.93, 0.47),
                                 arrowstyle="-|>,head_length=5,head_width=3",
                                 color="#666666", lw=1.35))
    ax.text(0.65, 0.28, "44 类独立节点\n135 组实测构型", fontsize=7.6,
            color="#333333", ha="center", va="center", linespacing=1.45)


def _draw_panel_c_network(ax, colors, ax_phys_aspect):
    """Draw the dense bipartite coupling network (250 interface nodes -> 4 core modules)."""
    x_span = 1.08
    y_span = 1.09
    ax.set_xlim(-0.04, 1.04)
    ax.set_ylim(-0.04, 1.05)
    ax.axis("off")
    # Convert data diameter -> physically circular Ellipse height/width
    data_aspect = ax_phys_aspect * (y_span / x_span)

    rng = np.random.default_rng(42)
    n_top = 120
    xs_top = np.linspace(0.03, 0.97, n_top)
    y_top = 0.87

    hubs = [
        (0.16, r"$\alpha_1$", "62", 62),
        (0.46, r"$\alpha_2$", "135", 135),
        (0.75, r"$\alpha_3$", "94", 94),
        (0.90, r"$\alpha_4$", "17", 17),
    ]
    y_bot = 0.28

    # Construct dense edges mirroring the proportional hub degrees
    edge_lists = {0: [], 1: [], 2: [], 3: []}
    for i in range(n_top):
        if i < 25:
            edge_lists[0].append(i)
            if rng.random() < 0.20:
                edge_lists[1].append(i)
        elif i < 72:
            edge_lists[1].append(i)
            if rng.random() < 0.14:
                edge_lists[0].append(i)
            if rng.random() < 0.16:
                edge_lists[2].append(i)
        elif i < 108:
            edge_lists[2].append(i)
            if rng.random() < 0.24:
                edge_lists[1].append(i)
            if rng.random() < 0.12:
                edge_lists[3].append(i)
        else:
            edge_lists[3].append(i)
            if rng.random() < 0.45:
                edge_lists[2].append(i)
            if rng.random() < 0.28:
                edge_lists[1].append(i)

    # Extra secondary cross-links for visual fidelity to source fan
    for idx in rng.choice(np.arange(15, 115), size=14, replace=False):
        target = int(rng.choice([0, 1, 2, 3], p=[0.18, 0.40, 0.28, 0.14]))
        if idx not in edge_lists[target]:
            edge_lists[target].append(int(idx))

    for h_idx, (hx, _, _, _) in enumerate(hubs):
        for t_idx in edge_lists[h_idx]:
            ax.plot([xs_top[t_idx], hx], [y_top - 0.012, y_bot + 0.055],
                    color=colors["edge_grey"], lw=0.45, alpha=0.58, zorder=1)

    # Top row of tiny open-center circles
    ax.scatter(xs_top, np.full(n_top, y_top), s=4.8,
               facecolor="#FFFFFF", edgecolor="#8F9094", linewidth=0.55, zorder=3)

    # Bottom 4 physically round hub circles
    hub_h = 0.145
    hub_w = hub_h / data_aspect
    for hx, label, deg, _ in hubs:
        c = Ellipse((hx, y_bot), width=hub_w, height=hub_h,
                    facecolor=colors["hub_grey"], edgecolor="#FFFFFF", lw=0.9, zorder=4)
        ax.add_patch(c)
        ax.text(hx, y_bot, label, fontsize=9.8, fontweight="bold",
                color="#FFFFFF", ha="center", va="center", zorder=5)
        ax.text(hx, 0.10, deg, fontsize=7.8, color="#333333",
                ha="center", va="center")

    # Text annotations matching source layout
    ax.text(0.50, 0.96, "接口节点", fontsize=10.5, fontweight="bold",
            color="#9B9B9E", ha="center", va="center")
    ax.text(0.50, 0.59,
            "250 个节点的主耦合\n功能标注网络\n(综合参考数据库)",
            fontsize=8.0, color="#525256", ha="center", va="center",
            linespacing=1.4,
            bbox=dict(boxstyle="round,pad=0.22", facecolor="#FFFFFF",
                      edgecolor="none", alpha=0.72),
            zorder=6)
    ax.text(-0.02, 0.10, "连接度", fontsize=7.6, color="#8C8C90",
            ha="left", va="center")
    ax.text(0.52, 0.00, "核心模块", fontsize=10.5, fontweight="bold",
            color="#88888C", ha="center", va="center")


def _draw_panel_d_left(ax, colors):
    """Draw desensitized system chassis diagram + dual-track channel schematic."""
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Desensitized vertical system tower silhouette (echoing the source's vertical balance)
    # Outer thin frame
    tower_outer = FancyBboxPatch((0.05, 0.09), 0.25, 0.80,
                                 boxstyle="round,pad=0.01,rounding_size=0.06",
                                 facecolor="#FAFAFB", edgecolor="#6F7075", lw=1.0, zorder=1)
    ax.add_patch(tower_outer)
    # Top cap & side bus bars (clean industrial schematic feel)
    ax.add_patch(FancyBboxPatch((0.125, 0.89), 0.10, 0.055,
                                boxstyle="round,pad=0.005,rounding_size=0.02",
                                facecolor="#F4F4F6", edgecolor="#6F7075", lw=0.9, zorder=2))
    ax.plot([0.11, 0.11], [0.16, 0.82], color="#D6D6DC", lw=0.8, zorder=1)
    ax.plot([0.24, 0.24], [0.16, 0.82], color="#D6D6DC", lw=0.8, zorder=1)
    ax.plot([0.175, 0.175], [0.14, 0.86], color="#E4E4E8", lw=0.7, ls="--", zorder=1)

    # Symmetric active purple sensor/sub-node units inside tower
    ac_p = colors["accent_purple"]
    active_blocks = [
        (0.155, 0.81, 0.040, 0.032),
        (0.152, 0.72, 0.046, 0.022),
        (0.095, 0.50, 0.055, 0.095),
        (0.200, 0.50, 0.055, 0.095),
        (0.140, 0.34, 0.070, 0.028),
    ]
    for x, y, w, h in active_blocks:
        ax.add_patch(FancyBboxPatch((x, y), w, h,
                                    boxstyle="round,pad=0.004,rounding_size=0.012",
                                    facecolor=ac_p, edgecolor="none", alpha=0.90, zorder=3))
    # Subtle horizontal rack guide lines
    for ry in (0.24, 0.44, 0.66):
        ax.plot([0.075, 0.275], [ry, ry], color="#DCDCE2", lw=0.65, zorder=1)

    # Small label beneath silhouette
    ax.text(0.175, 0.03, "系统机柜单元", fontsize=6.4, color="#6D6E73",
            ha="center", va="center")

    # Top-right dual-channel gating diagram (replacing maternal/paternal allele schematic)
    ax.text(0.41, 0.65, "S-A1", fontsize=8.8, fontweight="bold",
            style="italic", color="#222222", ha="center", va="center")

    # Track 1 (Active / purple)
    ax.plot([0.52, 0.94], [0.75, 0.75], color="#555558", lw=0.9, zorder=2)
    ax.add_patch(Rectangle((0.63, 0.705), 0.23, 0.09,
                           facecolor=ac_p, edgecolor="none", alpha=0.92, zorder=3))
    # Bent promoter-style arrow
    ax.plot([0.60, 0.60, 0.69], [0.75, 0.84, 0.84], color="#555558", lw=0.9, zorder=4)
    ax.add_patch(FancyArrowPatch((0.67, 0.84), (0.71, 0.84),
                                 arrowstyle="-|>,head_length=3.5,head_width=2.2",
                                 color="#555558", lw=0.9, zorder=4))
    ax.text(0.75, 0.91, "通道 A (启用)", fontsize=6.8, color=ac_p,
            fontweight="bold", ha="center", va="center")

    # Track 2 (Suppressed / grey)
    ax.plot([0.52, 0.94], [0.55, 0.55], color="#555558", lw=0.9, zorder=2)
    ax.add_patch(Rectangle((0.63, 0.505), 0.23, 0.09,
                           facecolor="#9E9FA3", edgecolor="none", zorder=3))
    ax.text(0.565, 0.565, "×××", fontsize=6.8, color="#66666A",
            ha="center", va="center", fontweight="bold")
    ax.plot([0.60, 0.60, 0.67], [0.55, 0.635, 0.635], color="#88888C", lw=0.8, zorder=4)
    ax.text(0.75, 0.435, "通道 B (抑制)", fontsize=6.8, color="#6D6E73",
            ha="center", va="center")

    # Lower analysis arrow & caption
    ax.text(0.67, 0.30, "信号谱分析", fontsize=8.0, fontweight="bold",
            color="#222222", ha="center", va="center")
    ax.add_patch(FancyArrowPatch((0.40, 0.22), (0.94, 0.22),
                                 arrowstyle="-|>,head_length=4.5,head_width=2.8",
                                 color="#666666", lw=1.25))
    ax.text(0.67, 0.11, "核心单元中的\n接口节点活性", fontsize=7.2,
            fontweight="bold", color=ac_p, ha="center", va="center", linespacing=1.35)


def _draw_panel_d_right(ax, colors, ax_phys_aspect):
    """Draw the 13-node activity table + bipartite graph to the 4 core modules."""
    x_span = 1.12
    y_span = 1.10
    ax.set_xlim(-0.08, 1.04)
    ax.set_ylim(-0.04, 1.06)
    ax.axis("off")
    data_aspect = ax_phys_aspect * (y_span / x_span)

    nodes = [
        ("R01", "0.23", "0"),
        ("R02", "0", "0.22"),
        ("R03", "1.61", "1.31"),
        ("R04", "0", "0.22"),
        ("R05", "0.23", "0.22"),
        ("R06", "0.23", "0"),
        ("R07", "0.46", "0.44"),
        ("R08", "0", "0.22"),
        ("R09", "0.44", "0"),
        ("R10", "0.69", "0.44"),
        ("R11", "0", "0.44"),
        ("R12", "0.69", "0.44"),
        ("R13", "0", "0.22"),
    ]
    n = len(nodes)
    xs = np.linspace(0.03, 0.97, n)
    y_node = 0.72
    y_hub = 0.24

    hubs = [
        (0.11, r"$\alpha_1$"),
        (0.45, r"$\alpha_2$"),
        (0.75, r"$\alpha_3$"),
        (0.89, r"$\alpha_4$"),
    ]

    # Exact bipartite coupling edges mirroring the source figure topology
    edges = [
        (0, 0), (1, 0), (2, 0),
        (3, 1), (4, 1), (5, 1), (6, 1), (7, 1),
        (7, 3),
        (8, 2),
        (9, 1), (9, 2), (9, 3),
        (10, 2),
        (11, 2), (11, 3),
        (12, 3),
    ]
    for ni, hi in edges:
        ax.plot([xs[ni], hubs[hi][0]], [y_node - 0.045, y_hub + 0.055],
                color=colors["edge_grey"], lw=1.45, alpha=0.82, zorder=1)

    # Top header and S1/S3 activity rows
    ax.text(0.50, 0.985, "接口节点", fontsize=10.5, fontweight="bold",
            color="#9B9B9E", ha="center", va="center")
    ax.text(-0.045, 0.895, "S1", fontsize=7.6, fontweight="bold",
            color="#333333", ha="center", va="center")
    ax.text(-0.045, 0.825, "S3", fontsize=7.6, fontweight="bold",
            color="#333333", ha="center", va="center")

    node_w = 0.068
    node_h = node_w * data_aspect
    for i, (name, s1, s3) in enumerate(nodes):
        ax.text(xs[i], 0.895, s1, fontsize=6.4, color="#222222",
                ha="center", va="center")
        ax.text(xs[i], 0.825, s3, fontsize=6.4, color="#222222",
                ha="center", va="center")
        circ = Ellipse((xs[i], y_node), width=node_w, height=node_h,
                       facecolor=colors["node_grey"], edgecolor="#FFFFFF", lw=0.7, zorder=3)
        ax.add_patch(circ)
        ax.text(xs[i], y_node, name, fontsize=5.3, fontweight="bold",
                color="#262628", ha="center", va="center", zorder=4)

    # Bottom 4 physically round hub circles
    hub_h = 0.145
    hub_w = hub_h / data_aspect
    for hx, label in hubs:
        circ = Ellipse((hx, y_hub), width=hub_w, height=hub_h,
                       facecolor=colors["hub_grey"], edgecolor="#FFFFFF", lw=0.9, zorder=4)
        ax.add_patch(circ)
        ax.text(hx, y_hub, label, fontsize=9.8, fontweight="bold",
                color="#FFFFFF", ha="center", va="center", zorder=5)

    ax.text(0.50, 0.00, "核心模块", fontsize=10.5, fontweight="bold",
            color="#88888C", ha="center", va="center")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    full_mat, h5_mat, x_labels, y_all_labels, h5_labels = _build_matrices()

    # Exact target aspect ratio: 800 x 529 -> AR = 1.5123
    fig = plt.figure(figsize=(10.0, 6.6125), facecolor="#FFFFFF")

    # Invisible full-canvas corner dots so bbox_inches="tight" locks exact AR
    fig.text(0.0, 0.0, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(1.0, 1.0, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # Build discrete colormap: 0 -> white, 1..5 -> heat_bins
    cmap_list = ["#FFFFFF"] + list(colors["heat_bins"])
    hm_cmap = ListedColormap(cmap_list)
    hm_norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5, 3.5, 4.5, 5.5], hm_cmap.N)

    # ── Panel A (top-left schematic) ──
    ax_a = fig.add_axes([0.015, 0.655, 0.195, 0.31])
    _draw_helix_panel_a(ax_a, colors)

    # ── Panel B (mid-left coupling schematic) ──
    ax_b = fig.add_axes([0.015, 0.435, 0.215, 0.23])
    _draw_schematic_panel_b(ax_b, colors)

    # ── Main Left Heatmap: Full Interface - Module α interactions ──
    ax_hl = fig.add_axes([0.278, 0.548, 0.348, 0.382])
    ax_hl.imshow(full_mat, aspect="auto", origin="lower",
                 cmap=hm_cmap, norm=hm_norm, interpolation="nearest")
    ax_hl.set_title("接口 – 模块 α 互作频次", fontsize=9.8, fontweight="bold",
                    color="#77777B", pad=7)
    ax_hl.set_ylabel("模块单元编号 (M-ID)", fontsize=8.4, color="#333333", labelpad=4)
    ax_hl.set_xlabel("接口通道编号", fontsize=8.4, color="#333333", labelpad=4)

    n_cols = len(x_labels)
    ax_hl.set_xticks(np.arange(0, n_cols, 2))
    ax_hl.set_xticklabels([x_labels[i] for i in range(0, n_cols, 2)],
                          rotation=90, fontsize=4.3, color="#444444")
    ax_hl.set_yticks(np.arange(len(y_all_labels)))
    ax_hl.set_yticklabels(y_all_labels, fontsize=4.4, color="#444444")
    ax_hl.tick_params(axis="both", length=1.8, width=0.5, pad=1.5, color="#888888")

    # Subtle internal grid
    ax_hl.set_xticks(np.arange(-0.5, n_cols, 1), minor=True)
    ax_hl.set_yticks(np.arange(-0.5, len(y_all_labels), 1), minor=True)
    ax_hl.grid(which="minor", color="#EFEFEF", linewidth=0.25, zorder=1)
    ax_hl.tick_params(which="minor", length=0)

    for sp in ax_hl.spines.values():
        sp.set_color("#808084")
        sp.set_linewidth(0.75)

    # Highlight box enclosing H5 region (rows 19..33)
    h5_rect = Rectangle((-0.5, 18.5), n_cols, 15.0,
                        facecolor="none", edgecolor="#8A8A8F", lw=1.1, zorder=5)
    ax_hl.add_patch(h5_rect)

    # ── Main Right Zoom Heatmap: Interface - Module α H5 interactions ──
    ax_hr = fig.add_axes([0.678, 0.548, 0.305, 0.382])
    ax_hr.imshow(h5_mat, aspect="auto", origin="lower",
                 cmap=hm_cmap, norm=hm_norm, interpolation="nearest")
    ax_hr.set_title("接口 – 模块 α 主轴 H5 互作", fontsize=9.8, fontweight="bold",
                    color="#77777B", pad=7)
    ax_hr.set_ylabel("模块单元编号 (M-ID)", fontsize=8.4, color="#333333", labelpad=4)
    ax_hr.set_xlabel("接口通道编号", fontsize=8.4, color="#333333", labelpad=4)

    ax_hr.set_xticks(np.arange(0, n_cols, 2))
    ax_hr.set_xticklabels([x_labels[i] for i in range(0, n_cols, 2)],
                          rotation=90, fontsize=4.3, color="#444444")
    ax_hr.set_yticks(np.arange(len(h5_labels)))
    ax_hr.set_yticklabels(h5_labels, fontsize=5.2, color="#444444")
    ax_hr.tick_params(axis="both", length=1.8, width=0.5, pad=1.5, color="#888888")

    ax_hr.set_xticks(np.arange(-0.5, n_cols, 1), minor=True)
    ax_hr.set_yticks(np.arange(-0.5, len(h5_labels), 1), minor=True)
    ax_hr.grid(which="minor", color="#EFEFEF", linewidth=0.35, zorder=1)
    ax_hr.tick_params(which="minor", length=0)

    for sp in ax_hr.spines.values():
        sp.set_color("#808084")
        sp.set_linewidth(0.75)

    # Highlighted anchor rows: H5.24 (row 12, blue) and H5.20 (row 8, green)
    ax_hr.add_patch(Rectangle((-0.45, 11.55), n_cols - 0.1, 0.90,
                              facecolor="none", edgecolor=colors["accent_blue"],
                              lw=2.1, zorder=6))
    ax_hr.add_patch(Rectangle((-0.45, 7.55), n_cols - 0.1, 0.90,
                              facecolor="none", edgecolor=colors["accent_green"],
                              lw=2.1, zorder=6))

    # Zoom-in connecting lines from left H5 box to right heatmap edges
    fig.add_artist(plt.Line2D([0.626, 0.678], [0.930, 0.930],
                              transform=fig.transFigure, color="#B2B2B6", lw=0.8))
    fig.add_artist(plt.Line2D([0.626, 0.678], [0.761, 0.548],
                              transform=fig.transFigure, color="#B2B2B6", lw=0.8))

    # ── Shared Discrete Legend Bar (below heatmaps) ──
    ax_cb = fig.add_axes([0.606, 0.435, 0.088, 0.032])
    # Reversed order: 125 (darkest) on left -> 25 (lightest) on right
    rev_bins = list(reversed(colors["heat_bins"]))
    for i, c in enumerate(rev_bins):
        ax_cb.add_patch(Rectangle((i, 0), 1, 1, facecolor=c, edgecolor="#FFFFFF", lw=0.4))
    ax_cb.set_xlim(0, 5)
    ax_cb.set_ylim(0, 1)
    ax_cb.set_yticks([])
    ax_cb.set_xticks([0.5, 1.5, 2.5, 3.5, 4.5])
    ax_cb.set_xticklabels(["125", "100", "75", "50", "25"],
                          rotation=90, fontsize=6.4, color="#222222")
    ax_cb.xaxis.tick_top()
    ax_cb.tick_params(axis="x", length=0, pad=2.5)
    for sp in ax_cb.spines.values():
        sp.set_visible(False)
    fig.text(0.598, 0.451, "样本数", fontsize=7.6, fontweight="bold",
             color="#222222", ha="right", va="center")

    # ── Panel C (bottom-left bipartite network) ──
    c_rect = [0.022, 0.042, 0.312, 0.352]
    ax_c = fig.add_axes(c_rect)
    fig_w, fig_h = fig.get_size_inches()
    _draw_panel_c_network(ax_c, colors, (c_rect[2] * fig_w) / (c_rect[3] * fig_h))

    # ── Panel D Left (system unit + channel gating schematic) ──
    ax_dl = fig.add_axes([0.348, 0.055, 0.215, 0.320])
    _draw_panel_d_left(ax_dl, colors)

    # ── Panel D Right (activity table + bipartite graph) ──
    dr_rect = [0.568, 0.042, 0.415, 0.352]
    ax_dr = fig.add_axes(dr_rect)
    _draw_panel_d_right(ax_dr, colors, (dr_rect[2] * fig_w) / (dr_rect[3] * fig_h))

    # ── Bold Panel Labels (A, B, C, D) ──
    fig.text(0.018, 0.962, "A", fontsize=13.5, fontweight="bold", color="#1A1A1A",
             ha="left", va="top")
    fig.text(0.018, 0.672, "B", fontsize=13.5, fontweight="bold", color="#1A1A1A",
             ha="left", va="top")
    fig.text(0.018, 0.402, "C", fontsize=13.5, fontweight="bold", color="#1A1A1A",
             ha="left", va="top")
    fig.text(0.352, 0.402, "D", fontsize=13.5, fontweight="bold", color="#1A1A1A",
             ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
