# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Circle, Wedge, Polygon, Arc, FancyBboxPatch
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
    """Return colors matching reference swatches by default, or recolored palette via env."""
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        return {
            "group_a": cm(0.18),   # 组分项 (原 rose)
            "group_b": cm(0.78),   # 谱系项 (原 gold)
            "group_c": cm(0.50),   # 因子项 (原 gray)
            "group_d": cm(0.36),   # 主控项 (原 cyan)
            "accent": cm(0.06),    # 图标与分隔线 (原 deep teal)
            "ring": "#1A1A1A",
            "grid": "#E2E4E4",
        }
    if recolor:
        pal = get_palette("auto")
        # Ensure strong visual separation from reference muted tones
        return {
            "group_a": pal[0],
            "group_b": pal[1],
            "group_c": pal[2],
            "group_d": pal[3] if len(pal) > 3 else pal[0],
            "accent": pal[4] if len(pal) > 4 else pal[0],
            "ring": "#1A1A1A",
            "grid": "#E2E4E4",
        }
    return {
        "group_a": "#C57F7F",  # 组分项 (rose)
        "group_b": "#ECD28F",  # 谱系项 (gold)
        "group_c": "#DEDEDE",  # 因子项 (light gray)
        "group_d": "#BCE2E6",  # 主控项 (pale cyan)
        "accent": "#156082",   # 图标与分隔线 (deep ocean teal)
        "ring": "#000000",
        "grid": "#E4E6E6",
    }


def _draw_passive_icon(ax, accent_color):
    """Draw a circular badge representing passive collection mode (System A)."""
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.15, 1.15)
    ax.set_aspect("equal")
    ax.axis("off")

    ax.add_patch(Circle((0, 0), 1.0, facecolor=accent_color, edgecolor="none", zorder=1))
    ax.add_patch(Circle((0, 0), 0.94, facecolor="none", edgecolor="#FFFFFF", linewidth=1.1, alpha=0.85, zorder=2))

    # Stylized collector platform / hull
    hull = Polygon([(-0.56, -0.26), (0.62, -0.26), (0.50, -0.44), (-0.42, -0.44)],
                   closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=4)
    ax.add_patch(hull)
    # Cabin / sensor tower
    ax.add_patch(FancyBboxPatch((0.02, -0.25), 0.34, 0.30, boxstyle="round,pad=0.01,rounding_size=0.03",
                                facecolor="#FFFFFF", edgecolor="none", zorder=4))
    ax.add_patch(FancyBboxPatch((0.10, -0.10), 0.18, 0.10, boxstyle="square,pad=0",
                                facecolor=accent_color, edgecolor="none", zorder=5))
    # Mast and antenna boom
    ax.plot([-0.08, -0.08], [-0.26, 0.50], color="#FFFFFF", linewidth=2.2, solid_capstyle="round", zorder=4)
    ax.plot([-0.08, 0.24], [0.46, 0.20], color="#FFFFFF", linewidth=1.4, zorder=4)
    ax.plot([-0.08, -0.62], [0.48, 0.12], color="#FFFFFF", linewidth=1.4, zorder=4)

    # Mesh collector fan on the left
    fan_pts = [(-0.42, -0.34), (-0.70, 0.08), (-0.54, 0.16), (-0.28, -0.24)]
    ax.add_patch(Polygon(fan_pts, closed=True, facecolor="none", edgecolor="#FFFFFF", linewidth=1.1, zorder=3))
    for t in np.linspace(0.22, 0.78, 4):
        x0 = -0.42 + t * (-0.70 - (-0.42))
        y0 = -0.34 + t * (0.08 - (-0.34))
        x1 = -0.28 + t * (-0.54 - (-0.28))
        y1 = -0.24 + t * (0.16 - (-0.24))
        ax.plot([x0, x1], [y0, y1], color="#FFFFFF", linewidth=0.75, alpha=0.85, zorder=3)
    for t in np.linspace(0.25, 0.75, 3):
        x0 = -0.42 + t * (-0.28 - (-0.42))
        y0 = -0.34 + t * (-0.24 - (-0.34))
        x1 = -0.70 + t * (-0.54 - (-0.70))
        y1 = 0.08 + t * (0.16 - 0.08)
        ax.plot([x0, x1], [y0, y1], color="#FFFFFF", linewidth=0.75, alpha=0.85, zorder=3)

    # Signal wave lines underneath
    xs = np.linspace(-0.62, 0.66, 80)
    ys1 = -0.54 + 0.035 * np.sin(xs * 14.0)
    ys2 = -0.66 + 0.030 * np.sin(xs * 14.0 + 1.2)
    ax.plot(xs, ys1, color="#FFFFFF", linewidth=1.2, alpha=0.9, zorder=4)
    ax.plot(xs[8:-8], ys2[8:-8], color="#FFFFFF", linewidth=1.0, alpha=0.65, zorder=4)


def _draw_active_icon(ax, accent_color):
    """Draw a circular badge representing active regulation mode (System B)."""
    ax.set_xlim(-1.15, 1.15)
    ax.set_ylim(-1.15, 1.15)
    ax.set_aspect("equal")
    ax.axis("off")

    ax.add_patch(Circle((0, 0), 1.0, facecolor=accent_color, edgecolor="none", zorder=1))
    ax.add_patch(Circle((0, 0), 0.94, facecolor="none", edgecolor="#FFFFFF", linewidth=1.1, alpha=0.85, zorder=2))

    # Top elliptical control ring (chamber rim)
    ring_outer = mpatches.Ellipse((-0.02, 0.44), 1.28, 0.42, facecolor="none", edgecolor="#FFFFFF", linewidth=2.2, zorder=4)
    ring_inner = mpatches.Ellipse((-0.02, 0.44), 1.10, 0.30, facecolor="none", edgecolor="#FFFFFF", linewidth=0.9, alpha=0.8, zorder=4)
    ax.add_patch(ring_outer)
    ax.add_patch(ring_inner)

    # Tapered regulation mesh enclosure hanging below ring
    angles = np.linspace(np.pi, 2 * np.pi, 9)
    top_x = -0.02 + 0.56 * np.cos(angles)
    top_y = 0.40 + 0.14 * np.sin(angles)
    bot_x = -0.02 + 0.28 * np.cos(angles)
    bot_y = -0.08 + 0.08 * np.sin(angles)
    for tx, ty, bx, by in zip(top_x, top_y, bot_x, bot_y):
        ax.plot([tx, bx], [ty, by], color="#FFFFFF", linewidth=0.75, alpha=0.78, zorder=3)
    for frac in (0.28, 0.58, 0.86):
        mx = top_x + frac * (bot_x - top_x)
        my = top_y + frac * (bot_y - top_y)
        ax.plot(mx, my, color="#FFFFFF", linewidth=0.75, alpha=0.75, zorder=3)

    # Active circulation flow arcs & nodes inside chamber bottom
    nodes = [(-0.26, -0.36, 0.065), (0.04, -0.44, 0.055), (0.30, -0.28, 0.060), (-0.08, -0.64, 0.050), (0.24, -0.58, 0.048)]
    for nx, ny, nr in nodes:
        ax.add_patch(Circle((nx, ny), nr, facecolor="none", edgecolor="#FFFFFF", linewidth=1.3, zorder=4))
        ax.add_patch(Circle((nx, ny), nr * 0.35, facecolor="#FFFFFF", edgecolor="none", zorder=5))
    ax.add_patch(Arc((0.02, -0.46), 0.72, 0.44, angle=10, theta1=195, theta2=340,
                     color="#FFFFFF", linewidth=1.2, alpha=0.85, zorder=3))
    ax.add_patch(Arc((0.02, -0.46), 0.52, 0.30, angle=-12, theta1=20, theta2=165,
                     color="#FFFFFF", linewidth=1.0, alpha=0.75, zorder=3))


def _draw_polar_panel(ax, items, r_max, r_ticks, r_black, title_text, colors,
                      show_ylabel=False, panel_label=None):
    """Draw a circular grouped radial bar chart with outer labels and black threshold ring."""
    ax.set_aspect("equal")
    ax.axis("off")

    r_inner = 0.33
    r_outer = 1.00
    scale = (r_outer - r_inner) / r_max

    def r_map(val):
        return r_inner + val * scale

    # Concentric grid rings
    for rv in r_ticks:
        rr = r_map(rv)
        ax.add_patch(Circle((0, 0), rr, facecolor="none", edgecolor=colors["grid"],
                            linewidth=0.90, zorder=1))

    # Draw bars (wedges)
    bar_width_deg = 5.9
    for label, val, grp, ang_deg in items:
        r_tip = r_map(val)
        fc = colors[grp]
        w = Wedge((0, 0), r_tip, ang_deg - bar_width_deg / 2.0, ang_deg + bar_width_deg / 2.0,
                  width=r_tip - r_inner, facecolor=fc, edgecolor="#FFFFFF", linewidth=0.45, zorder=3)
        ax.add_patch(w)

    # Thick black reference ring
    r_blk = r_map(r_black)
    ax.add_patch(Circle((0, 0), r_blk, facecolor="none", edgecolor=colors["ring"],
                        linewidth=2.35, zorder=5))

    # Tick labels near top (~103 deg, in the clear gap between gray & gold clusters)
    tick_ang = np.deg2rad(103.5)
    for rv in r_ticks:
        rr = r_map(rv)
        tx = rr * np.cos(tick_ang)
        ty = rr * np.sin(tick_ang)
        if rv == 0:
            tx -= 0.01
            va = "center"
        elif rv == r_ticks[-1]:
            ty += 0.032
            va = "bottom"
        else:
            va = "bottom"
        ax.text(tx, ty, f"{rv}", fontsize=7.6, color="#1F2428",
                ha="center", va=va, zorder=8,
                bbox=dict(boxstyle="square,pad=0.05", facecolor="#FFFFFF", edgecolor="none", alpha=0.80))

    # Outer horizontal labels positioned cleanly outside bar tips with radial leader ticks where staggered
    # Horizontal text keeps rotated AABBs minimal and guarantees overlap_count == 0
    for idx, (label, val, grp, ang_deg) in enumerate(items):
        r_tip = r_map(val)
        base_r = max(r_tip, r_blk) + 0.045
        rad = np.deg2rad(ang_deg)
        norm_ang = ang_deg % 360.0

        # Apply gentle extra stagger in the near-vertical top/bottom arcs where |cos(θ)| is small
        extra = 0.0
        if 48.0 <= norm_ang <= 92.0:
            # 5 top gold bars: crisp staggered clearance
            top_order = {88: 0.14, 79: 0.04, 70: 0.16, 61: 0.02, 52: 0.15}
            extra = top_order.get(round(norm_ang), 0.06)
        elif 270.0 <= norm_ang <= 316.0:
            # bottom-right rose bars: alternate step so 组M2/组C3/组N1/组S1/组M3 have generous air
            bot_order = {311: 0.08, 302: 0.01, 293: 0.10, 284: 0.01, 275: 0.09}
            extra = bot_order.get(round(norm_ang), 0.03)

        r_lbl = base_r + extra
        lx = r_lbl * np.cos(rad)
        ly = r_lbl * np.sin(rad)

        # Draw subtle connector hairline when label is staggered outward
        if extra > 0.06:
            x0 = (max(r_tip, r_blk) + 0.010) * np.cos(rad)
            y0 = (max(r_tip, r_blk) + 0.010) * np.sin(rad)
            x1 = (r_lbl - 0.018) * np.cos(rad)
            y1 = (r_lbl - 0.018) * np.sin(rad)
            ax.plot([x0, x1], [y0, y1], color="#A8B0B6", linewidth=0.55, zorder=2)

        if 105.0 <= norm_ang <= 255.0:
            ha = "right"
            va = "center"
        elif norm_ang <= 75.0 or norm_ang >= 285.0:
            ha = "left"
            va = "center"
        elif 75.0 < norm_ang < 105.0:
            ha = "center"
            va = "bottom"
        else:
            ha = "center"
            va = "top"

        ax.text(lx, ly, label, fontsize=6.9, color="#1D2226",
                ha=ha, va=va, zorder=7)

    # Fit polar ring dramatically to match original Nature proportions
    lim = 1.12
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact aspect ratio of reference image (2046 x 2706 -> AR = 0.7561)
    fig = plt.figure(figsize=(8.525, 11.275), facecolor="#FFFFFF")

    # Invisible corner anchors to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.axis("off")
    ax_anchor.plot([0.0, 1.0], [0.0, 1.0], alpha=0.0, linewidth=0.1)

    # Full-height vertical divider line (matches exact divider x=0.492, deep teal)
    ax_anchor.plot([0.492, 0.492], [0.025, 0.990], color=colors["accent"], linewidth=1.6, zorder=10)

    # Panel labels a / b
    fig.text(0.012, 0.985, "a", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.012, 0.515, "b", fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")

    # Top circular badges & titles
    ax_icon_l = fig.add_axes([0.032, 0.908, 0.112, 0.085])
    _draw_passive_icon(ax_icon_l, colors["accent"])
    fig.text(0.165, 0.950, "系统工况 A（被动采集）", fontsize=9.8, fontweight="bold",
             color="#1A1F24", ha="left", va="center")

    ax_icon_r = fig.add_axes([0.506, 0.908, 0.112, 0.085])
    _draw_active_icon(ax_icon_r, colors["accent"])
    fig.text(0.638, 0.950, "系统工况 B（主动调控）", fontsize=9.8, fontweight="bold",
             color="#1A1F24", ha="left", va="center")

    # Vertical y-axis label for panel a
    fig.text(0.025, 0.730, "辅助子系统指标贡献占比 (%)", fontsize=8.8, color="#1A1F24",
             rotation=90, ha="center", va="center")

    # ------------------------------------------------------------------
    # Panel a: Polar grouped bar charts (30 indicators across 4 groups)
    # ------------------------------------------------------------------
    # Ordered angular positions (degrees, counter-clockwise from +x axis)
    # Cluster 1 (top, gold - 谱系项, 5 bars): 88 -> 52 deg
    ang_b = [88, 79, 70, 61, 52]
    # Cluster 2 (right to bottom, rose - 组分项, 13 bars): 23 -> -85 deg (9 deg spacing)
    ang_a = [23, 14, 5, -4, -13, -22, -31, -40, -49, -58, -67, -76, -85]
    # Cluster 3 (bottom-left, cyan - 主控项, 1 bar): -128 deg
    ang_d = [-128]
    # Cluster 4 (left to top-left, gray - 因子项, 11 bars): 208 -> 118 deg (9 deg spacing)
    ang_c = [208, 199, 190, 181, 172, 163, 154, 145, 136, 127, 118]

    # Values visually matched to reference image panel a (left: 0-60, black ring=25.5)
    items_left = [
        # 谱系项 (gold)
        ("谱M1", 5.5, "group_b", ang_b[0]),
        ("谱S6", 5.0, "group_b", ang_b[1]),
        ("谱A1", 6.2, "group_b", ang_b[2]),
        ("谱D2", 8.8, "group_b", ang_b[3]),
        ("谱S3", 12.2, "group_b", ang_b[4]),
        # 组分项 (rose)
        ("组Z1", 15.0, "group_a", ang_a[0]),
        ("组M0", 10.2, "group_a", ang_a[1]),
        ("组C1", 17.8, "group_a", ang_a[2]),
        ("组I1", 19.8, "group_a", ang_a[3]),
        ("组C2", 20.4, "group_a", ang_a[4]),
        ("组K1", 21.6, "group_a", ang_a[5]),
        ("组P1", 22.8, "group_a", ang_a[6]),
        ("组F1", 23.2, "group_a", ang_a[7]),
        ("组M2", 23.8, "group_a", ang_a[8]),
        ("组C3", 25.2, "group_a", ang_a[9]),
        ("组N1", 26.8, "group_a", ang_a[10]),
        ("组S1", 27.6, "group_a", ang_a[11]),
        ("组M3", 28.4, "group_a", ang_a[12]),
        # 主控项 (cyan)
        ("主控P", 16.5, "group_d", ang_d[0]),
        # 因子项 (gray)
        ("因D", 11.2, "group_c", ang_c[0]),
        ("因B6", 12.0, "group_c", ang_c[1]),
        ("因A", 12.6, "group_c", ang_c[2]),
        ("因B1", 12.2, "group_c", ang_c[3]),
        ("因B2", 16.2, "group_c", ang_c[4]),
        ("因B5", 16.8, "group_c", ang_c[5]),
        ("因B3", 17.5, "group_c", ang_c[6]),
        ("因B12", 22.0, "group_c", ang_c[7]),
        ("因E", 25.4, "group_c", ang_c[8]),
        ("因B9", 28.5, "group_c", ang_c[9]),
        ("因C", 34.0, "group_c", ang_c[10]),
    ]

    # Right panel a (0-100, black ring=35.0)
    items_right = [
        # 谱系项 (gold)
        ("谱M1", 9.5, "group_b", ang_b[0]),
        ("谱S6", 7.8, "group_b", ang_b[1]),
        ("谱A1", 19.5, "group_b", ang_b[2]),
        ("谱D2", 25.5, "group_b", ang_b[3]),
        ("谱S3", 29.0, "group_b", ang_b[4]),
        # 组分项 (rose)
        ("组Z1", 62.5, "group_a", ang_a[0]),
        ("组M0", 14.8, "group_a", ang_a[1]),
        ("组C1", 72.0, "group_a", ang_a[2]),
        ("组I1", 50.5, "group_a", ang_a[3]),
        ("组C2", 36.0, "group_a", ang_a[4]),
        ("组K1", 34.8, "group_a", ang_a[5]),
        ("组P1", 35.4, "group_a", ang_a[6]),
        ("组F1", 39.2, "group_a", ang_a[7]),
        ("组M2", 44.5, "group_a", ang_a[8]),
        ("组C3", 37.0, "group_a", ang_a[9]),
        ("组N1", 45.2, "group_a", ang_a[10]),
        ("组S1", 20.5, "group_a", ang_a[11]),
        ("组M3", 32.5, "group_a", ang_a[12]),
        # 主控项 (cyan)
        ("主控P", 24.0, "group_d", ang_d[0]),
        # 因子项 (gray)
        ("因D", 14.2, "group_c", ang_c[0]),
        ("因B6", 13.5, "group_c", ang_c[1]),
        ("因A", 17.5, "group_c", ang_c[2]),
        ("因B1", 17.0, "group_c", ang_c[3]),
        ("因B2", 26.5, "group_c", ang_c[4]),
        ("因B5", 19.2, "group_c", ang_c[5]),
        ("因B3", 30.2, "group_c", ang_c[6]),
        ("因B12", 48.0, "group_c", ang_c[7]),
        ("因E", 34.5, "group_c", ang_c[8]),
        ("因B9", 42.0, "group_c", ang_c[9]),
        ("因C", 53.0, "group_c", ang_c[10]),
    ]

    ax_pol_l = fig.add_axes([0.032, 0.518, 0.456, 0.415])
    _draw_polar_panel(ax_pol_l, items_left, r_max=60.0, r_ticks=[0, 20, 40, 60],
                      r_black=25.5, title_text="", colors=colors, show_ylabel=True)

    ax_pol_r = fig.add_axes([0.502, 0.518, 0.488, 0.415])
    _draw_polar_panel(ax_pol_r, items_right, r_max=100.0, r_ticks=[0, 20, 40, 60, 80, 100],
                      r_black=35.0, title_text="", colors=colors, show_ylabel=False)

    # ------------------------------------------------------------------
    # Panel b: Horizontal bar charts (30 indicators, fourth-root scale)
    # ------------------------------------------------------------------
    bar_labels = [
        "组分 S1", "因子 B12", "谱系 D2", "谱系 S3", "组分 I1",
        "组分 C1", "因子 B3", "组分 Z1", "主控项 P", "组分 P1",
        "组分 C3", "组分 N1", "组分 F1", "组分 M2", "组分 M3",
        "组分 K1", "因子 B6", "因子 B2", "因子 B5", "组分 C2",
        "因子 E", "因子 D", "因子 B1", "因子 B9", "因子 A",
        "因子 C", "组分 M0", "谱系 A1", "谱系 M1", "谱系 S6",
    ]
    bar_groups = [
        "group_a", "group_c", "group_b", "group_b", "group_a",
        "group_a", "group_c", "group_a", "group_d", "group_a",
        "group_a", "group_a", "group_a", "group_a", "group_a",
        "group_a", "group_c", "group_c", "group_c", "group_a",
        "group_c", "group_c", "group_c", "group_c", "group_c",
        "group_c", "group_a", "group_b", "group_b", "group_b",
    ]

    # Exact fourth-root transformed values measured from reference image pixel widths
    u_left = np.array([
        621, 500, 484, 465, 427, 377, 333, 305, 303, 285,
        261, 255, 242, 238, 230, 226, 222, 221, 215, 205,
        205, 199, 183, 179, 177, 145, 145, 137, 115, 99,
    ], dtype=float) / 87.5

    u_right = np.array([
        761, 803, 488, 490, 738, 615, 402, 532, 378, 362,
        483, 343, 376, 322, 345, 284, 262, 295, 271, 289,
        256, 281, 234, 243, 214, 197, 161, 194, 138, 127,
    ], dtype=float) / 96.5

    n_bars = len(bar_labels)
    y_pos = np.arange(n_bars)[::-1]  # top bar is index 0
    bar_colors = [colors[g] for g in bar_groups]

    ax_bl = fig.add_axes([0.145, 0.048, 0.325, 0.468])
    ax_bl.barh(y_pos, u_left, height=0.82, color=bar_colors, edgecolor="none", zorder=3)
    ax_bl.set_yticks(y_pos)
    ax_bl.set_yticklabels(bar_labels, fontsize=7.6, color="#1D2226")
    ax_bl.set_ylim(-0.7, n_bars - 0.3)
    ax_bl.set_xlim(-0.36, 7.55)
    ax_bl.set_xticks([0, 2, 4, 6])
    ax_bl.set_xticklabels(["0", "16", "256", "1,296"], fontsize=7.9, color="#1D2226")
    ax_bl.set_xlabel("年化等效指标产量（百万单位）", fontsize=8.4, color="#1A1F24", labelpad=4)
    ax_bl.spines["top"].set_visible(False)
    ax_bl.spines["right"].set_visible(False)
    ax_bl.spines["left"].set_linewidth(0.75)
    ax_bl.spines["left"].set_color("#333333")
    ax_bl.spines["bottom"].set_linewidth(0.75)
    ax_bl.spines["bottom"].set_color("#333333")
    ax_bl.tick_params(axis="y", length=3.0, width=0.65, color="#333333", pad=5)
    ax_bl.tick_params(axis="x", length=3.5, width=0.70, color="#333333", pad=3)
    ax_bl.xaxis.grid(False)

    ax_br = fig.add_axes([0.533, 0.048, 0.440, 0.468])
    ax_br.barh(y_pos, u_right, height=0.82, color=bar_colors, edgecolor="none", zorder=3)
    ax_br.set_yticks(y_pos)
    ax_br.set_yticklabels([])
    ax_br.set_ylim(-0.7, n_bars - 0.3)
    ax_br.set_xlim(-0.42, 9.05)
    ax_br.set_xticks([0, 2, 4, 6, 8])
    ax_br.set_xticklabels(["0", "16", "256", "1,296", "4,096"], fontsize=7.9, color="#1D2226")
    ax_br.set_xlabel("年化等效指标产量（百万单位）", fontsize=8.4, color="#1A1F24", labelpad=4)
    ax_br.spines["top"].set_visible(False)
    ax_br.spines["right"].set_visible(False)
    ax_br.spines["left"].set_linewidth(0.75)
    ax_br.spines["left"].set_color("#333333")
    ax_br.spines["bottom"].set_linewidth(0.75)
    ax_br.spines["bottom"].set_color("#333333")
    ax_br.tick_params(axis="y", length=3.0, width=0.65, color="#333333")
    ax_br.tick_params(axis="x", length=3.5, width=0.70, color="#333333", pad=3)
    ax_br.xaxis.grid(False)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
