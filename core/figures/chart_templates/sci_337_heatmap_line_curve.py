# -*- coding: utf-8 -*-
"""
d00337: Nature multi-panel figure replication (desensitized Chinese edition)
Layout: 6 panels (a: domain schematic, b: selection workflow, c: dual-metric
clustered heatmap, d: 2x2 dose-response curves, e: trend scatter + shaded
summary table, f: kinetic shift curves + Kd table).
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Ellipse, Circle, Polygon, Rectangle
from matplotlib.colors import LinearSegmentedColormap, ListedColormap, BoundaryNorm
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Return theme palette and cmaps respecting NMA_FIG_* environment hooks."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or cust_env)

    # Default reference palette (exact Nature figure hues)
    default_variants = [
        "#E41A1C",  # 1.1 red
        "#377EB8",  # 1.4 blue
        "#29B829",  # 1.5 green
        "#8E44AD",  # 1.6 purple
        "#FF7F00",  # 1.7 orange
        "#9E5B24",  # 1.8 brown
    ]
    if recolor:
        auto_pal = list(get_palette("auto"))
        while len(auto_pal) < 8:
            auto_pal.extend(auto_pal)
        variants = auto_pal[:6]
        probe_a = auto_pal[0]
        probe_b = auto_pal[1]
        banner_peach = matplotlib.colors.to_hex(
            np.array(matplotlib.colors.to_rgb(auto_pal[2])) * 0.25 + 0.75
        )
        banner_ctrl = matplotlib.colors.to_hex(
            np.array(matplotlib.colors.to_rgb(auto_pal[3])) * 0.2 + 0.8
        )
        tbl_gray = matplotlib.colors.to_hex(
            np.array(matplotlib.colors.to_rgb(auto_pal[4])) * 0.22 + 0.78
        )
        domain_dark = auto_pal[4]
        band_color = matplotlib.colors.to_rgba(auto_pal[1], 0.22)
    else:
        variants = default_variants
        probe_a = "#ED1C24"
        probe_b = "#00AEEF"
        banner_peach = "#F5DDD0"
        banner_ctrl = "#E6E6E6"
        tbl_gray = "#C9CACD"
        domain_dark = "#5B5F66"
        band_color = "#E0E1E4"

    # Heatmap & table colormaps
    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        react_colors = [base_cmap(x) for x in np.linspace(0.05, 0.95, 7)]
        cmap_react = ListedColormap(react_colors)
        cmap_inhib = ListedColormap([base_cmap(x) for x in np.linspace(0.95, 0.10, 7)])
        # Continuous purple table cmap replaced by active cmap
        cmap_tbl = LinearSegmentedColormap.from_list(
            "tbl_recolor", ["#FFFFFF", base_cmap(0.45), base_cmap(0.85)]
        )
    else:
        # Discrete 7-step navy (Reactivity) and crimson (Inhibition)
        react_hex = ["#FFFFFF", "#E6EBF5", "#C4D0E6", "#96AACF", "#5F7EB5", "#2B4F91", "#0C215C"]
        inhib_hex = ["#FFFFFF", "#FDE8E8", "#F9C5C5", "#F09090", "#E05252", "#C41E1E", "#960808"]
        cmap_react = ListedColormap(react_hex)
        cmap_inhib = ListedColormap(inhib_hex)
        cmap_tbl = LinearSegmentedColormap.from_list(
            "tbl_purple", ["#FFFFFF", "#D8A4DE", "#AD54B8", "#8A2898", "#6B1278"]
        )

    return {
        "variants": variants,
        "probe_a": probe_a,
        "probe_b": probe_b,
        "banner_peach": banner_peach,
        "banner_ctrl": banner_ctrl,
        "tbl_gray": tbl_gray,
        "domain_dark": domain_dark,
        "band_color": band_color,
        "cmap_react": cmap_react,
        "cmap_inhib": cmap_inhib,
        "cmap_tbl": cmap_tbl,
        "recolor": recolor,
        "cmap_env": cmap_env,
    }


def _draw_antibody_y(ax, cx, cy, scale=1.0, angle_deg=0.0, color="#ED1C24", lw=2.2, zorder=5):
    """Draw a clean stylized Y-shaped connector icon centered at (cx, cy)."""
    ang = np.deg2rad(angle_deg)
    R = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])

    def tf(pts):
        p = np.asarray(pts, dtype=float) * scale
        return (p @ R.T) + np.array([cx, cy])

    # Stem + two main arms + two short parallel light arms
    segs = [
        [(-0.07, -0.55), (-0.07, 0.0), (-0.42, 0.42)],
        [(0.07, -0.55), (0.07, 0.0), (0.42, 0.42)],
        [(-0.22, 0.03), (-0.54, 0.36)],
        [(0.22, 0.03), (0.54, 0.36)],
    ]
    for s in segs:
        p = tf(s)
        ax.plot(p[:, 0], p[:, 1], color=color, lw=lw, solid_capstyle="round",
                solid_joinstyle="round", zorder=zorder)


def _draw_panel_a(fig, theme):
    """Panel a: Structural backbone block diagram."""
    ax = fig.add_axes([0.008, 0.765, 0.415, 0.22])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 42)
    ax.axis("off")

    # Backbone line
    ax.plot([3, 96], [23.5, 23.5], color="#111111", lw=1.6, zorder=1)

    # Top labels & bracket
    ax.text(16.0, 35.8, "前端复合区段", ha="center", va="center", fontsize=10.0, color="#111111")
    ax.plot([2.5, 2.5, 31.0, 31.0], [29.8, 31.6, 31.6, 29.8], color="#111111", lw=0.9)
    ax.text(72.0, 35.8, "主链结构", ha="center", va="center", fontsize=10.5, color="#111111")

    # Domain blocks: (x, width, height, label, face, text_color, style)
    blocks = [
        (1.6, 4.4, 11.2, "S0", "#FFFFFF", "#111111", "capsule"),
        (9.2, 8.8, 7.6, "Dα", "#FFFFFF", "#111111", "round"),
        (19.0, 13.5, 7.8, "M1", theme["domain_dark"], "#FFFFFF", "round"),
        (33.5, 8.8, 7.6, "Dβ", "#FFFFFF", "#111111", "round"),
        (43.2, 7.5, 7.6, "D1", "#FFFFFF", "#111111", "round"),
        (51.4, 7.5, 7.6, "D2", "#FFFFFF", "#111111", "round"),
        (59.6, 9.6, 7.6, "M2", "#FFFFFF", "#111111", "round"),
        (69.9, 7.5, 7.6, "D3", "#FFFFFF", "#111111", "round"),
    ]
    for x, w, h, lbl, fc, tc, style in blocks:
        y = 23.5 - h / 2.0
        if style == "capsule":
            p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=2.2",
                               facecolor=fc, edgecolor="#111111", lw=1.4, zorder=3)
            ax.add_patch(p)
            ax.text(x + w / 2, 23.5, lbl, ha="center", va="center", fontsize=8.8,
                    color=tc, rotation=90, fontweight="medium", zorder=4)
        else:
            p = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=2.6",
                               facecolor=fc, edgecolor="#111111", lw=1.4, zorder=3)
            ax.add_patch(p)
            ax.text(x + w / 2, 23.5, lbl, ha="center", va="center", fontsize=9.2,
                    color=tc, fontweight="medium", zorder=4)

    # Small black transmembrane/spacer bar
    ax.add_patch(Rectangle((78.2, 19.7), 2.8, 7.6, facecolor="#111111", edgecolor="#111111", lw=1.0, zorder=3))
    # Terminal domain box
    term = FancyBboxPatch((81.0, 19.7), 16.5, 7.6, boxstyle="round,pad=0.0,rounding_size=0.6",
                          facecolor="#FFFFFF", edgecolor="#111111", lw=1.4, zorder=3)
    ax.add_patch(term)
    ax.text(89.25, 23.5, "终端区", ha="center", va="center", fontsize=9.5, color="#111111", zorder=4)

    # Vertical dashed link lines to Anchor ellipse
    ax.plot([24.6, 24.6], [19.4, 12.2], color="#111111", lw=1.2, ls="--", zorder=2)
    ax.plot([26.8, 26.8], [19.4, 12.2], color="#111111", lw=1.2, ls="--", zorder=2)
    epcr = Ellipse((25.7, 8.2), width=16.5, height=9.2, facecolor="#FFFFFF",
                   edgecolor="#111111", lw=1.5, zorder=3)
    ax.add_patch(epcr)
    ax.text(25.7, 8.2, "锚点R", ha="center", va="center", fontsize=10.0, color="#111111", zorder=4)

    fig.text(0.008, 0.968, "a", fontsize=13.5, fontweight="bold", ha="left", va="top")


def _draw_panel_b(fig, theme):
    """Panel b: 3-step selection & sorting workflow schematic."""
    ax = fig.add_axes([0.008, 0.515, 0.415, 0.25])
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 48)
    ax.axis("off")

    # Step titles
    ax.text(14.5, 41.5, "筛选 M1\n单域候选变体", ha="center", va="center", fontsize=9.6, color="#111111", linespacing=1.25)
    ax.text(47.5, 41.5, "以 M1 探针\n分选响应单元", ha="center", va="center", fontsize=9.6, color="#111111", linespacing=1.25)
    ax.text(83.5, 41.5, "分离高选择性\n结合单元", ha="center", va="center", fontsize=9.6, color="#111111", linespacing=1.25)

    # Arrows
    ax.add_patch(FancyArrowPatch((23.5, 22.0), (35.5, 22.0), arrowstyle="-|>",
                                 mutation_scale=11, lw=1.1, color="#333333"))
    ax.add_patch(FancyArrowPatch((61.5, 22.0), (73.5, 22.0), arrowstyle="-|>",
                                 mutation_scale=11, lw=1.1, color="#333333"))

    # Step 1: two circles
    for cy, color, lbl in [(28.0, theme["probe_a"], "变体 1.1"), (14.5, theme["probe_b"], "变体 1.4")]:
        c = Circle((6.8, cy), radius=4.2, facecolor=color, edgecolor="#111111", lw=1.4, zorder=3)
        ax.add_patch(c)
        ax.text(12.5, cy, lbl, ha="left", va="center", fontsize=9.5, color="#111111")

    # Step 2: two response units with Y-receptors catching tetramer probes
    def draw_unit_and_probe(ux, uy, px, py, color):
        outer = Circle((ux, uy), radius=5.6, facecolor="#FCE5C2", edgecolor="#111111", lw=1.5, zorder=2)
        inner = Circle((ux - 1.1, uy - 1.0), radius=3.5, facecolor="#F5C982", edgecolor="#111111", lw=1.1, zorder=3)
        ax.add_patch(outer)
        ax.add_patch(inner)

        # Receptor Y pointing toward probe
        dx, dy = px - ux, py - uy
        ang_deg = np.rad2deg(np.arctan2(dy, dx)) - 90.0
        dist = np.hypot(dx, dy)
        rx = ux + dx * (6.2 / dist)
        ry = uy + dy * (6.2 / dist)
        _draw_antibody_y(ax, rx, ry, scale=3.1, angle_deg=ang_deg, color="#111111", lw=1.35, zorder=4)

        # Diamond hub (tetramer)
        s = 2.9
        dia = Polygon([(px, py + s), (px + s, py), (px, py - s), (px - s, py)],
                      closed=True, facecolor="#888D96", edgecolor="#111111", lw=1.1, zorder=4)
        ax.add_patch(dia)
        for ox, oy in [(0, s + 1.5), (s + 1.5, 0), (0, -(s + 1.5)), (-(s + 1.5), 0)]:
            bead = Circle((px + ox, py + oy), radius=1.55, facecolor=color, edgecolor="#111111", lw=1.0, zorder=5)
            ax.add_patch(bead)

    draw_unit_and_probe(42.0, 26.8, 54.0, 30.8, theme["probe_a"])
    draw_unit_and_probe(42.5, 11.2, 54.2, 16.5, theme["probe_b"])

    # Step 3: isolated pairs of Y-shaped units
    _draw_antibody_y(ax, 81.2, 20.5, scale=7.2, angle_deg=2.0, color=theme["probe_a"], lw=2.5, zorder=4)
    _draw_antibody_y(ax, 89.2, 20.5, scale=7.2, angle_deg=-2.0, color=theme["probe_b"], lw=2.5, zorder=4)

    fig.text(0.008, 0.768, "b", fontsize=13.5, fontweight="bold", ha="left", va="top")


def _build_panel_c_data():
    """Construct 7 row-groups x 2 sub-rows x 39 columns discrete matrix (0..6)."""
    # Groups: 1.1(8), 1.4(8), 1.5(3), 1.6(6), 1.7(5), 1.8(5), Ctrl(4) -> 39 cols
    rows_react = [
        # S7
        [0, 0, 0, 0, 0, 0, 0, 0] + [6, 6, 6, 6, 6, 6, 6, 6] + [6, 6, 6] +
        [5, 4, 3, 4, 4, 4] + [5, 5, 4, 5, 5] + [5, 4, 3, 3, 2] + [0, 0, 0, 0],
        # S62
        [0, 0, 0, 0, 0, 0, 0, 0] + [6, 5, 6, 6, 5, 6, 5, 6] + [6, 6, 5] +
        [5, 4, 3, 3, 3, 2] + [5, 4, 4, 5, 5] + [4, 3, 2, 4, 5] + [0, 0, 0, 0],
        # S74
        [0, 0, 0, 0, 0, 0, 0, 0] + [6, 6, 6, 6, 6, 6, 6, 6] + [6, 6, 6] +
        [6, 5, 5, 5, 4, 4] + [6, 5, 5, 6, 6] + [5, 4, 5, 5, 6] + [0, 0, 0, 0],
        # S50
        [0, 0, 6, 0, 0, 0, 0, 0] + [0, 0, 3, 2, 0, 3, 0, 0] + [0, 0, 0] +
        [3, 3, 0, 0, 0, 0] + [3, 3, 0, 4, 3] + [0, 0, 0, 0, 0] + [0, 0, 0, 0],
        # B57
        [0, 0, 0, 0, 0, 0, 0, 0] + [0, 0, 6, 0, 1, 6, 0, 0] + [0, 0, 0] +
        [0, 5, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0],
        # B59
        [0, 3, 0, 0, 0, 0, 0, 0] + [0, 0, 5, 5, 0, 0, 6, 6] + [0, 0, 0] +
        [0, 0, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0],
        # A50
        [0, 0, 5, 0, 0, 0, 6, 0] + [0, 0, 0, 2, 0, 0, 0, 0] + [0, 6, 0] +
        [0, 0, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0],
    ]
    rows_inhib = [
        # S7
        [0, 0, 0, 0, 0, 0, 0, 0] + [6, 5, 5, 5, 5, 5, 5, 5] + [6, 6, 6] +
        [4, 4, 3, 4, 4, 4] + [5, 5, 5, 5, 5] + [5, 4, 4, 4, 4] + [0, 0, 0, 0],
        # S62
        [0, 0, 0, 0, 0, 0, 0, 0] + [6, 6, 5, 5, 4, 5, 6, 5] + [6, 5, 5] +
        [4, 4, 3, 4, 4, 3] + [5, 4, 3, 5, 4] + [4, 3, 2, 3, 4] + [0, 0, 0, 0],
        # S74
        [0, 0, 0, 0, 0, 0, 0, 0] + [5, 5, 6, 5, 6, 6, 5, 6] + [6, 5, 6] +
        [5, 5, 4, 5, 4, 4] + [5, 5, 5, 6, 5] + [5, 4, 4, 5, 4] + [0, 0, 0, 0],
        # S50
        [0, 0, 5, 0, 0, 0, 0, 0] + [0, 0, 2, 1, 0, 2, 0, 0] + [0, 0, 0] +
        [2, 2, 0, 0, 0, 0] + [2, 2, 0, 3, 2] + [0, 0, 0, 0, 0] + [0, 0, 0, 0],
        # B57
        [0, 0, 0, 0, 0, 0, 0, 0] + [0, 0, 5, 0, 0, 4, 0, 0] + [0, 0, 0] +
        [0, 3, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0],
        # B59
        [0, 1, 0, 0, 0, 0, 0, 0] + [0, 0, 5, 4, 0, 0, 3, 3] + [0, 0, 0] +
        [0, 0, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0],
        # A50
        [0, 0, 2, 0, 0, 0, 1, 0] + [0, 0, 0, 0, 0, 0, 0, 0] + [0, 2, 0] +
        [0, 0, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0, 0] + [0, 0, 0, 0],
    ]
    return np.array(rows_react, dtype=int), np.array(rows_inhib, dtype=int)


def _draw_panel_c(fig, theme):
    """Panel c: Dual-row clustered heatmap matrix with top banners & dual colorbars."""
    fig.text(0.435, 0.968, "c", fontsize=13.5, fontweight="bold", ha="left", va="top")

    row_labels = ["S7", "S62", "S74", "S50", "B57", "B59", "A50"]
    react_mat, inhib_mat = _build_panel_c_data()
    n_rows, n_cols = react_mat.shape  # 7, 39

    # Plot axes positioned to leave room for left labels, top banners, bottom colorbars
    ax = fig.add_axes([0.492, 0.608, 0.498, 0.282])
    ax.set_xlim(0, n_cols)
    ax.set_ylim(0, n_rows * 2.45 - 0.45)  # gap of 0.45 between row groups
    ax.invert_yaxis()
    ax.axis("off")

    norm = BoundaryNorm(np.arange(-0.5, 7.5, 1.0), 7)
    cmap_r = theme["cmap_react"]
    cmap_i = theme["cmap_inhib"]

    # Draw individual cell rectangles
    for r in range(n_rows):
        y_top = r * 2.45
        for c in range(n_cols):
            val_r = react_mat[r, c]
            val_i = inhib_mat[r, c]
            ax.add_patch(Rectangle((c, y_top), 1.0, 1.0,
                                   facecolor=cmap_r(norm(val_r)),
                                   edgecolor="#666A70", lw=0.45, zorder=2))
            ax.add_patch(Rectangle((c, y_top + 1.0), 1.0, 1.0,
                                   facecolor=cmap_i(norm(val_i)),
                                   edgecolor="#666A70", lw=0.45, zorder=2))
        # Outer border per row group
        ax.add_patch(Rectangle((0, y_top), n_cols, 2.0,
                               facecolor="none", edgecolor="#222222", lw=0.85, zorder=3))
        # Row label on the left
        ax.text(-0.55, y_top + 1.0, row_labels[r], ha="right", va="center",
                fontsize=9.4, color="#111111")

    # Thick vertical group divider lines spanning all rows
    group_splits = [8, 16, 19, 25, 30, 35, 36]
    total_h = n_rows * 2.45 - 0.45
    for gs in group_splits:
        ax.plot([gs, gs], [-0.25, total_h + 0.05], color="#000000", lw=1.45, zorder=5, clip_on=False)

    # Top banners and group labels (drawn in figure coordinates aligned with ax)
    bbox = ax.get_position()
    x0, y0, w, h = bbox.x0, bbox.y0, bbox.width, bbox.height
    def col_to_figx(col):
        return x0 + (col / n_cols) * w

    # Main peach banner (cols 0..35)
    bx_main = col_to_figx(0)
    bw_main = col_to_figx(35) - bx_main
    fig.patches.append(Rectangle((bx_main, y0 + h + 0.036), bw_main - 0.002, 0.025,
                                 facecolor=theme["banner_peach"], edgecolor="none",
                                 transform=fig.transFigure))
    fig.text(bx_main + bw_main / 2, y0 + h + 0.0485, "结合型 M1 变体集",
             ha="center", va="center", fontsize=10.2, color="#111111")

    # Control gray banner (cols 35..39)
    bx_ctrl = col_to_figx(35) + 0.002
    bw_ctrl = col_to_figx(39) - bx_ctrl
    fig.patches.append(Rectangle((bx_ctrl, y0 + h + 0.036), bw_ctrl, 0.025,
                                 facecolor=theme["banner_ctrl"], edgecolor="none",
                                 transform=fig.transFigure))
    fig.text(bx_ctrl + bw_ctrl / 2, y0 + h + 0.0485, "对照",
             ha="center", va="center", fontsize=10.0, color="#111111")

    # Column group sub-headers
    subgroups = [(0, 8, "1.1"), (8, 16, "1.4"), (16, 19, "1.5"),
                 (19, 25, "1.6"), (25, 30, "1.7"), (30, 35, "1.8")]
    for c1, c2, lbl in subgroups:
        cx = (col_to_figx(c1) + col_to_figx(c2)) / 2
        fig.text(cx, y0 + h + 0.014, lbl, ha="center", va="center", fontsize=10.0, color="#111111")

    # Control labels
    fig.text((col_to_figx(35) + col_to_figx(36)) / 2, y0 + h + 0.018, "基线",
             ha="center", va="center", fontsize=8.0, color="#111111", rotation=90)
    fig.text((col_to_figx(36) + col_to_figx(39)) / 2, y0 + h + 0.024, "M2",
             ha="center", va="center", fontsize=8.6, color="#111111")
    for idx, ch in enumerate(["2", "5", "6"]):
        fig.text((col_to_figx(36 + idx) + col_to_figx(37 + idx)) / 2, y0 + h + 0.0085, ch,
                 ha="center", va="center", fontsize=8.6, color="#111111")

    # Vertical y-axis title on left
    fig.text(0.451, y0 + h / 2, "筛选结合单元", ha="center", va="center",
             rotation=90, fontsize=10.4, color="#111111")

    # Dual horizontal discrete colorbars below heatmap
    def add_discrete_cbar(cx_left, cw, cmap, title, lo_lbl, hi_lbl):
        cax = fig.add_axes([cx_left, 0.562, cw, 0.0155])
        arr = np.arange(7).reshape(1, 7)
        cax.imshow(arr, aspect="auto", cmap=cmap, vmin=-0.5, vmax=6.5)
        cax.set_yticks([])
        cax.set_xticks([])
        for s in range(1, 7):
            cax.axvline(s - 0.5, color="#333333", lw=0.65)
        for sp in cax.spines.values():
            sp.set_edgecolor("#222222")
            sp.set_linewidth(0.85)
        fig.text(cx_left + cw / 2, 0.589, title, ha="center", va="center", fontsize=9.8, color="#111111")
        fig.text(cx_left - 0.005, 0.5695, lo_lbl, ha="right", va="center", fontsize=9.2, color="#111111")
        fig.text(cx_left + cw + 0.005, 0.5695, hi_lbl, ha="left", va="center", fontsize=9.2, color="#111111")

    add_discrete_cbar(0.578, 0.095, cmap_r, r"响应强度 (均值 $\times 10^3$)", "0", "25")
    add_discrete_cbar(0.778, 0.095, cmap_i, "抑制率 (%)", "0", "100")


def _hill(x, top, ec50, h, bot=0.0):
    return bot + (top - bot) / (1.0 + (ec50 / np.maximum(x, 1e-12)) ** h)


def _draw_panel_d(fig, theme):
    """Panel d: 2x2 dose-response curves with legend above."""
    fig.text(0.008, 0.506, "d", fontsize=13.5, fontweight="bold", ha="left", va="top")
    colors = theme["variants"]
    labels = [
        "1.1 (V-20)", "1.4 (V-05)", "1.5 (V-14)",
        "1.6 (V-02)", "1.7 (V-22)", "1.8 (V-03)",
    ]

    # Title + 2-col legend manually placed for crisp alignment
    fig.text(0.205, 0.486, "M1 变体类别", ha="center", va="center", fontsize=10.4, color="#111111")
    leg_ax = fig.add_axes([0.055, 0.398, 0.305, 0.075])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    for idx, (col, lbl) in enumerate(zip(colors, labels)):
        c_i = idx // 3
        r_i = idx % 3
        lx = 0.02 + c_i * 0.52
        ly = 0.80 - r_i * 0.33
        leg_ax.plot([lx, lx + 0.09], [ly, ly], color=col, lw=1.4)
        leg_ax.plot(lx + 0.045, ly, marker="o", ms=4.5, color=col, mec=col)
        leg_ax.text(lx + 0.12, ly, lbl, ha="left", va="center", fontsize=8.8, color="#111111")

    rng = np.random.default_rng(33701)
    x_pts = np.logspace(-2, 1.8, 13)
    x_smooth = np.logspace(-2, 1.9, 200)

    # (row, col) parameters for each curve: (top, ec50, h, bot, noise_sd)
    specs = {
        (0, 0): {  # S7 reactivity (0..25)
            "ylabel": "S7 响应强度\n" + r"(均值 $\times 10^3$)",
            "ylim": (0, 26),
            "yticks": [0, 5, 10, 15, 20, 25],
            "curves": [
                (0.2, 1.0, 1.0, 0.0, 0.15),   # 1.1 flat
                (23.6, 0.075, 1.45, 0.0, 0.45),  # 1.4
                (21.2, 0.055, 1.40, 0.0, 1.15),  # 1.5
                (20.6, 0.42, 1.35, 0.0, 0.55),   # 1.6
                (23.2, 0.10, 1.50, 0.0, 0.45),   # 1.7
                (22.4, 0.36, 1.25, 0.0, 0.50),   # 1.8
            ],
        },
        (0, 1): {  # S7 inhibition (0..100)
            "ylabel": "S7 抑制率 (%)",
            "ylim": (0, 104),
            "yticks": [0, 25, 50, 75, 100],
            "curves": [
                (2.5, 5.0, 1.0, 0.0, 2.8),    # 1.1 flat low
                (100.0, 0.40, 1.25, 0.0, 2.5),  # 1.4
                (99.0, 0.08, 1.15, 0.0, 3.0),   # 1.5
                (98.5, 1.25, 1.30, 0.0, 2.0),   # 1.6
                (100.0, 0.16, 1.20, 0.0, 2.2),  # 1.7
                (99.0, 0.72, 1.20, 0.0, 2.2),   # 1.8
            ],
        },
        (1, 0): {  # S74 reactivity (0..25)
            "ylabel": "S74 响应强度\n" + r"(均值 $\times 10^3$)",
            "ylim": (0, 26),
            "yticks": [0, 5, 10, 15, 20, 25],
            "curves": [
                (0.2, 1.0, 1.0, 0.0, 0.12),   # 1.1 flat
                (23.5, 0.11, 1.35, 0.0, 0.45),  # 1.4
                (21.2, 0.12, 1.15, 0.0, 0.85),  # 1.5
                (22.2, 0.45, 1.30, 0.0, 0.50),  # 1.6
                (23.2, 0.16, 1.35, 0.0, 0.45),  # 1.7
                (22.8, 2.20, 1.20, 0.0, 0.55),  # 1.8
            ],
        },
        (1, 1): {  # S74 inhibition (0..100)
            "ylabel": "S74 抑制率 (%)",
            "ylim": (0, 104),
            "yticks": [0, 25, 50, 75, 100],
            "curves": [
                (3.0, 0.5, 0.9, 0.0, 2.2),    # 1.1 very low
                (100.0, 0.55, 1.25, 0.0, 2.0),  # 1.4
                (100.0, 0.16, 1.20, 0.0, 2.2),  # 1.5
                (99.0, 0.95, 1.45, 0.0, 1.8),   # 1.6
                (100.0, 0.28, 1.25, 0.0, 1.8),  # 1.7
                (99.5, 3.80, 1.30, 0.0, 1.8),   # 1.8
            ],
        },
    }

    positions = {
        (0, 0): [0.062, 0.262, 0.106, 0.124],
        (0, 1): [0.228, 0.262, 0.106, 0.124],
        (1, 0): [0.062, 0.088, 0.106, 0.124],
        (1, 1): [0.228, 0.088, 0.106, 0.124],
    }

    for (r, c), pos in positions.items():
        ax = fig.add_axes(pos)
        sp = specs[(r, c)]
        ax.set_xscale("log")
        ax.set_xlim(0.008, 100)
        ax.set_ylim(*sp["ylim"])
        ax.set_yticks(sp["yticks"])
        ax.set_xticks([1e-2, 1e-1, 1, 1e1, 1e2])
        if r == 0:
            ax.set_xticklabels([])
        else:
            ax.set_xticklabels([r"$10^{-2}$", "", r"$10^{0}$", "", r"$10^{2}$"], fontsize=8.4)
            ax.set_xlabel("输入浓度\n" + r"($\mu\mathrm{g\ ml}^{-1}$)", fontsize=9.2, labelpad=3)
        ax.tick_params(axis="both", labelsize=8.4, length=3, width=0.8)
        ax.set_ylabel(sp["ylabel"], fontsize=9.0, labelpad=3)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)

        for idx, (top, ec50, h, bot, nsd) in enumerate(sp["curves"]):
            col = colors[idx]
            ys = _hill(x_smooth, top, ec50, h, bot)
            yp = _hill(x_pts, top, ec50, h, bot) + rng.normal(0, nsd, size=x_pts.shape)
            yp = np.clip(yp, 0.0, sp["ylim"][1] * 0.99)
            ax.plot(x_smooth, ys, color=col, lw=1.25, zorder=2)
            ax.scatter(x_pts, yp, s=9.5, color=col, edgecolors="none", zorder=3)


def _draw_panel_e(fig, theme):
    """Panel e: Scatter + smooth trend band (left) + purple-shaded summary table (right)."""
    fig.text(0.360, 0.512, "e", fontsize=13.5, fontweight="bold", ha="left", va="top")

    # Left scatter + LOWESS-like trend
    ax = fig.add_axes([0.408, 0.328, 0.132, 0.155])
    rng = np.random.default_rng(33702)

    # Synthetic data matching exact age distribution & trend
    n_pts = 72
    log_x = np.concatenate([
        rng.uniform(np.log2(1.0), np.log2(3.5), 14),
        rng.uniform(np.log2(3.5), np.log2(10.0), 20),
        rng.uniform(np.log2(10.0), np.log2(22.0), 20),
        rng.uniform(np.log2(22.0), np.log2(62.0), 18),
    ])
    x_data = 2.0 ** log_x
    # Smooth underlying mean curve
    mu_true = np.interp(log_x, [0, 1.5, 3.0, 3.8, 4.8, 5.5, 6.0], [12, 22, 46, 56, 48, 36, 26])
    y_data = np.clip(mu_true + rng.normal(0, 17.5, size=n_pts), 0.5, 86.0)
    # Keep very low points at x < 3 like reference
    y_data[:6] = rng.uniform(0.0, 3.0, 6)

    # Gaussian kernel smooth for curve + 95% band
    gx = np.linspace(0.05, 5.95, 120)
    gy_mean = np.zeros_like(gx)
    gy_se = np.zeros_like(gx)
    bw = 0.72
    for i, x0 in enumerate(gx):
        w = np.exp(-0.5 * ((log_x - x0) / bw) ** 2)
        ws = w.sum()
        m = (w * y_data).sum() / ws
        v = (w * (y_data - m) ** 2).sum() / ws
        n_eff = ws ** 2 / (w ** 2).sum()
        gy_mean[i] = m
        gy_se[i] = 1.65 * np.sqrt(v / max(n_eff, 2.0))

    gx_lin = 2.0 ** gx
    ax.fill_between(gx_lin, np.clip(gy_mean - gy_se, 0, 100),
                    np.clip(gy_mean + gy_se, 0, 100),
                    color=theme["band_color"], edgecolor="none", zorder=1)
    ax.plot(gx_lin, gy_mean, color="#111111", lw=1.15, zorder=2)
    ax.scatter(x_data, y_data, s=4.5, color="#111111", edgecolors="none", zorder=3)

    ax.set_xscale("log", base=2)
    ax.set_xlim(0.85, 68)
    ax.set_ylim(-3, 102)
    ax.set_xticks([1, 2, 4, 8, 16, 32, 64])
    ax.set_xticklabels(["1", "2", "4", "8", "16", "32", "64"], fontsize=8.4)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.tick_params(axis="y", labelsize=8.4, length=3, width=0.8)
    ax.tick_params(axis="x", labelsize=8.4, length=3, width=0.8)
    ax.set_xlabel("周期标度", fontsize=9.6, labelpad=3)
    ax.set_ylabel("平均衰减率 (%)", fontsize=9.6, labelpad=3)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)

    # Right purple-shaded summary table
    tax = fig.add_axes([0.558, 0.285, 0.432, 0.215])
    tax.set_xlim(0, 1.0)
    tax.set_ylim(0, 1.0)
    tax.axis("off")

    col_w = [0.228, 0.095, 0.110, 0.110, 0.110, 0.110, 0.110, 0.127]
    col_x = np.concatenate([[0.0], np.cumsum(col_w)])
    row_h = [0.132, 0.132, 0.132, 0.132, 0.132, 0.132]
    top_y = 0.785
    row_y = [top_y - (i + 1) * row_h[i] for i in range(6)]

    headers = ["周期 (n)", "1.1", "1.4", "1.5", "1.6", "1.7", "1.8",
               "S7 等效\n" + r"($\mu\mathrm{g\ ml}^{-1}$)"]
    # Header super-label "M1 变体"
    tax.text((col_x[1] + col_x[7]) / 2, 0.945, "M1 变体", ha="center", va="center",
             fontsize=10.2, fontweight="medium", color="#111111")
    for ci, htxt in enumerate(headers):
        cx = (col_x[ci] + col_x[ci + 1]) / 2
        ha = "right" if ci == 0 else "center"
        tx = col_x[ci + 1] - 0.012 if ci == 0 else cx
        ty = 0.876 if ci == 7 else 0.832
        tax.text(tx, ty, htxt, ha=ha, va="center", fontsize=8.4, color="#111111", linespacing=1.12)

    table_rows = [
        ["1 (n = 11)",           "3 (±4)",   "5 (±8)",   "0 (±0)",   "5 (±11)",  "8 (±18)",  "1 (±3)",   "0.0 (±0.0)"],
        ["2–4 (n = 16)",         "5 (±11)",  "33 (±27)", "15 (±27)", "28 (±21)", "31 (±26)", "13 (±14)", "0.5 (±0.5)"],
        ["5–9 (n = 25)",         "11 (±20)", "64 (±17)", "40 (±30)", "43 (±21)", "63 (±25)", "26 (±24)", "1.8 (±1.4)"],
        ["10–15 (n = 20)",       "13 (±15)", "65 (±18)", "50 (±22)", "44 (±15)", "60 (±24)", "35 (±19)", "1.3 (±0.7)"],
        ["16–60 (n = 21)",       "11 (±15)", "51 (±25)", "36 (±32)", "24 (±20)", "47 (±26)", "21 (±20)", "0.5 (±0.5)"],
        ["1.4 亲和组分 (n = 1)", "12",       "82",       "52",       "81",       "98",       "95",       "ND"],
    ]
    # Numeric values for shading cols 1.4..1.8 (indices 2..6)
    shade_vals = [
        [0, 0, 0, 0, 0],
        [33, 15, 28, 31, 13],
        [64, 40, 43, 63, 26],
        [65, 50, 44, 60, 35],
        [51, 36, 24, 47, 21],
        [82, 52, 81, 98, 95],
    ]
    cmap_tbl = theme["cmap_tbl"]

    for ri, rvals in enumerate(table_rows):
        ry = row_y[ri]
        rh = row_h[ri]
        for ci, txt in enumerate(rvals):
            cx = (col_x[ci] + col_x[ci + 1]) / 2
            # Background shading for cols 2..6
            if 2 <= ci <= 6:
                v = shade_vals[ri][ci - 2]
                norm_v = np.clip(v / 100.0, 0.0, 1.0)
                fc = "#FFFFFF" if (ri == 0 or v <= 4) else cmap_tbl(norm_v)
                tax.add_patch(Rectangle((col_x[ci], ry), col_w[ci], rh,
                                        facecolor=fc, edgecolor="none", zorder=1))
                # White text on dark cells (row 5 high values or very dark cmap)
                rgb = matplotlib.colors.to_rgb(fc)
                lum = 0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]
                tc = "#FFFFFF" if (lum < 0.44 or (ri == 5 and v >= 52)) else "#111111"
            else:
                tc = "#111111"
            ha = "right" if ci == 0 else "center"
            tx = col_x[ci + 1] - 0.012 if ci == 0 else cx
            tax.text(tx, ry + rh / 2, txt, ha=ha, va="center", fontsize=8.05, color=tc, zorder=3)

    # Crisp table divider lines
    y_bot = row_y[-1]
    tax.plot([0.0, 1.0], [top_y, top_y], color="#111111", lw=1.05, zorder=4)
    tax.plot([0.0, 1.0], [y_bot, y_bot], color="#111111", lw=1.05, zorder=4)
    tax.plot([col_x[1], col_x[1]], [y_bot, 0.878], color="#111111", lw=1.05, zorder=4)
    tax.plot([col_x[7], col_x[7]], [y_bot, 0.940], color="#111111", lw=1.05, zorder=4)


def _kinetics_curve(t, amp, k_on, k_off, drift=0.0):
    """Association (t <= 300) and dissociation (t > 300) kinetic response."""
    t_assoc = np.minimum(t, 300.0)
    y_assoc = amp * (1.0 - np.exp(-k_on * t_assoc))
    y_300 = amp * (1.0 - np.exp(-k_on * 300.0))
    dt = np.maximum(t - 300.0, 0.0)
    y_diss = y_300 * np.exp(-k_off * dt) + drift * (dt / 300.0)
    return np.where(t <= 300.0, y_assoc, y_diss)


def _draw_panel_f(fig, theme):
    """Panel f: Binding kinetics shift curves + Kd (nM) summary table."""
    fig.text(0.376, 0.258, "f", fontsize=13.5, fontweight="bold", ha="left", va="top")

    c_var = theme["variants"]
    # Legend spanning above the two kinetic subplots
    # Format: (col_idx, row_idx, color, linestyle, label)
    leg_items = [
        (0, 0, c_var[1], "-",  "1.4 (G94-2)"),
        (0, 1, c_var[1], "--", "1.4 (G024)"),
        (0, 2, c_var[2], "-",  "1.5 (G65-2)"),
        (0, 3, c_var[2], "--", "1.5 (G013)"),
        (1, 0, c_var[3], "-",  "1.6 (G019)"),
        (1, 1, c_var[3], "--", "1.6 (V02)"),
        (1, 2, c_var[4], "-",  "1.7 (G83-7)"),
        (1, 3, c_var[4], "--", "1.7 (G83-1)"),
        (2, 0, c_var[5], "-",  "1.8 (G65-3)"),
        (2, 1, c_var[5], "--", "1.8 (G53-3)"),
        (2, 2, c_var[5], ":",  "1.8 (G02-3)"),
    ]
    lax = fig.add_axes([0.435, 0.194, 0.340, 0.070])
    lax.set_xlim(0, 1)
    lax.set_ylim(0, 1)
    lax.axis("off")
    for ci, ri, col, ls, lbl in leg_items:
        lx = ci * 0.345
        ly = 0.84 - ri * 0.25
        lax.plot([lx, lx + 0.055], [ly, ly], color=col, lw=1.35, ls=ls)
        lax.text(lx + 0.072, ly, lbl, ha="left", va="center", fontsize=8.0, color="#111111")

    t = np.linspace(0, 600, 300)

    # Left subplot: S7 shift (nm)
    curves_s7 = [
        (c_var[1], "-",  0.93, 0.025, 0.0001, 0.02),
        (c_var[1], "--", 0.99, 0.024, 0.0002, 0.01),
        (c_var[2], "-",  0.76, 0.013, 0.0001, 0.005),
        (c_var[2], "--", 0.82, 0.011, 0.0002, 0.002),
        (c_var[3], "-",  1.12, 0.014, -0.0001, 0.01),
        (c_var[3], "--", 1.07, 0.022, -0.0001, 0.008),
        (c_var[4], "-",  0.88, 0.020, 0.0001, 0.008),
        (c_var[4], "--", 1.02, 0.019, 0.0001, 0.005),
        (c_var[5], "-",  0.50, 0.011, 0.0003, 0.00),
        (c_var[5], "--", 0.56, 0.009, 0.0002, 0.00),
        (c_var[5], ":",  0.79, 0.016, 0.0001, 0.00),
    ]
    # Right subplot: S74 shift (nm)
    curves_s74 = [
        (c_var[1], "-",  0.94, 0.023, 0.0001, 0.00),
        (c_var[1], "--", 0.88, 0.020, 0.0001, 0.00),
        (c_var[2], "-",  0.49, 0.008, 0.0003, 0.00),
        (c_var[2], "--", 0.72, 0.009, 0.0003, 0.00),
        (c_var[3], "-",  1.12, 0.016, -0.0001, 0.01),
        (c_var[3], "--", 1.11, 0.015, 0.0002, 0.00),
        (c_var[4], "-",  0.84, 0.015, 0.0003, 0.00),
        (c_var[4], "--", 0.89, 0.021, 0.0002, 0.00),
        (c_var[5], "-",  0.29, 0.007, 0.0008, 0.00),
        (c_var[5], "--", 0.27, 0.006, 0.0006, 0.00),
        (c_var[5], ":",  0.59, 0.009, 0.0004, 0.00),
    ]

    for pos, ylabel, curves in [
        ([0.405, 0.068, 0.160, 0.118], "S7 响应位移 (nm)", curves_s7),
        ([0.608, 0.068, 0.160, 0.118], "S74 响应位移 (nm)", curves_s74),
    ]:
        ax = fig.add_axes(pos)
        ax.axvline(300, color="#111111", lw=0.95, ls="--", zorder=1)
        for col, ls, amp, kon, koff, drift in curves:
            y = _kinetics_curve(t, amp, kon, koff, drift)
            ax.plot(t, y, color=col, ls=ls, lw=1.18, zorder=3)
        ax.set_xlim(0, 605)
        ax.set_ylim(0, 1.52)
        ax.set_xticks([0, 300, 600])
        ax.set_yticks([0, 0.5, 1.0, 1.5])
        ax.set_yticklabels(["0", "0.5", "1.0", "1.5"], fontsize=8.4)
        ax.tick_params(axis="both", labelsize=8.4, length=3, width=0.8)
        ax.set_xlabel("时间 (s)", fontsize=9.2, labelpad=3)
        ax.set_ylabel(ylabel, fontsize=9.2, labelpad=3)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)

    # Right Kd (nM) table
    kax = fig.add_axes([0.788, 0.056, 0.204, 0.195])
    kax.set_xlim(0, 1.0)
    kax.set_ylim(0, 1.0)
    kax.axis("off")

    kax.text(0.755, 0.92, r"$K_d$ (nM)", ha="center", va="center", fontsize=10.2, color="#111111")
    kax.plot([0.55, 0.96], [0.855, 0.855], color="#111111", lw=0.85)
    kax.text(0.02, 0.77, "M1 变体", ha="left", va="center", fontsize=9.4, color="#111111")
    kax.text(0.64, 0.77, "S7", ha="center", va="center", fontsize=9.4, color="#111111")
    kax.text(0.87, 0.77, "S74", ha="center", va="center", fontsize=9.4, color="#111111")

    kd_rows = [
        ("1.1", "(V20)", "–",    "–"),
        ("1.4", "(V03)", "0.1",  "2.8"),
        ("1.5", "(V13)", "0.9",  "1.2"),
        ("1.6", "(V35)", "4.8",  "3.0"),
        ("1.7", "(V22)", "3.2",  "3.0"),
        ("1.8", "(V29)", "17.7", "26.0"),
    ]
    rh = 0.118
    for i, (code, sub, v7, v74) in enumerate(kd_rows):
        ry = 0.695 - (i + 1) * rh
        if i % 2 == 1:
            kax.add_patch(Rectangle((0.0, ry), 1.0, rh, facecolor=theme["tbl_gray"], edgecolor="none", zorder=0))
        cy = ry + rh / 2
        kax.text(0.02, cy, code, ha="left", va="center", fontsize=9.0, color="#111111")
        kax.text(0.16, cy, sub, ha="left", va="center", fontsize=7.6, color="#222222")
        kax.text(0.64, cy, v7, ha="center", va="center", fontsize=9.0, color="#111111")
        kax.text(0.87, cy, v74, ha="center", va="center", fontsize=9.0, color="#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _resolve_theme()
    fig = plt.figure(figsize=(13.13, 10.0), facecolor="#FFFFFF")

    _draw_panel_a(fig, theme)
    _draw_panel_b(fig, theme)
    _draw_panel_c(fig, theme)
    _draw_panel_d(fig, theme)
    _draw_panel_e(fig, theme)
    _draw_panel_f(fig, theme)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
