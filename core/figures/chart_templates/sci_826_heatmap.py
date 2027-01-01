# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
    Arc,
)
from matplotlib.ticker import FixedLocator, FixedFormatter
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


def _build_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        c_blue = pal[0]
        c_red = pal[1]
        c_green = pal[2]
        c_purple = pal[3]
        c_darkred = pal[4]
        c_gray = pal[5]
        c_gold = pal[2] if len(pal) > 2 else "#E6C25E"
        c_light_blue = mcolors.to_hex(0.65 * np.array(mcolors.to_rgb("#FFFFFF")) + 0.35 * np.array(mcolors.to_rgb(c_blue)))
        c_light_red = mcolors.to_hex(0.65 * np.array(mcolors.to_rgb("#FFFFFF")) + 0.35 * np.array(mcolors.to_rgb(c_red)))
    else:
        c_blue = "#1E74E8"
        c_red = "#EF3A2C"
        c_green = "#1B8A2F"
        c_purple = "#7A1FA2"
        c_darkred = "#8C1D24"
        c_gray = "#7D7D82"
        c_gold = "#F2CE5B"
        c_light_blue = "#A6CEFA"
        c_light_red = "#F9B8B4"

    if cmap_env:
        cmap_b = plt.get_cmap(cmap_env)
        cmap_c = plt.get_cmap(cmap_env)
        cmap_grad = plt.get_cmap(cmap_env)
    elif has_pal:
        cmap_b = mcolors.LinearSegmentedColormap.from_list(
            "pal_div_b", [c_blue, "#F8F6F8", c_red], N=256
        )
        cmap_c = mcolors.LinearSegmentedColormap.from_list(
            "pal_div_c", [c_blue, "#FFFFFF", c_red], N=256
        )
        cmap_grad = mcolors.LinearSegmentedColormap.from_list(
            "pal_grad", [c_light_blue, "#FFFFFF", c_light_red], N=256
        )
    else:
        # Reference Nature Physics blue-white-red palette (for linear Normalize vmin=-0.65, vmax=0.22 -> v=0 at 0.747)
        cmap_b = mcolors.LinearSegmentedColormap.from_list(
            "np_b",
            [
                (0.00, "#0507B8"),
                (0.22, "#1E26E6"),
                (0.50, "#6979F7"),
                (0.70, "#EAE8F2"),
                (0.76, "#FAD4D4"),
                (0.88, "#F25A52"),
                (1.00, "#E00E18"),
            ],
            N=256,
        )
        cmap_c = mcolors.LinearSegmentedColormap.from_list(
            "np_c",
            [
                (0.00, "#0505C4"),
                (0.26, "#1424EB"),
                (0.42, "#8EA5FA"),
                (0.50, "#F8F5F7"),
                (0.58, "#FAD0CE"),
                (0.74, "#F52A24"),
                (1.00, "#E3000E"),
            ],
            N=256,
        )
        cmap_grad = mcolors.LinearSegmentedColormap.from_list(
            "np_grad",
            [(0.0, "#9ED0FA"), (0.5, "#FFFFFF"), (1.0, "#F59EA4")],
            N=256,
        )

    return {
        "blue": c_blue,
        "red": c_red,
        "green": c_green,
        "purple": c_purple,
        "darkred": c_darkred,
        "gray": c_gray,
        "gold": c_gold,
        "light_blue": c_light_blue,
        "light_red": c_light_red,
        "black": "#111111",
        "cmap_b": cmap_b,
        "cmap_c": cmap_c,
        "cmap_grad": cmap_grad,
        "has_pal": has_pal or bool(cmap_env),
    }


def _wavy_arrow(ax, p0, p1, amp=0.015, n_waves=4.0, color="#555555", lw=1.4, head_len=0.032, zorder=5):
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    v = p1 - p0
    L = np.hypot(v[0], v[1])
    if L < 1e-6:
        return
    u = v / L
    n = np.array([-u[1], u[0]])
    s = np.linspace(0, max(L - head_len * 0.8, 0.01), 120)
    wave = amp * np.sin(2.0 * np.pi * n_waves * s / max(L - head_len * 0.8, 0.01))
    pts = p0 + np.outer(s, u) + np.outer(wave, n)
    ax.plot(pts[:, 0], pts[:, 1], color=color, lw=lw, solid_capstyle="round", zorder=zorder)
    arrow = FancyArrowPatch(
        pts[-2], p1,
        arrowstyle="-|>,head_length=4.5,head_width=2.8",
        color=color, lw=lw, mutation_scale=1.0, zorder=zorder + 1,
    )
    ax.add_patch(arrow)


def _draw_spin_plate(ax, x0, y0, scale, col, show_b_arrow=True, b_label=r"$B = 5\,\mathrm{T}$"):
    # Tilted gold substrate slab
    pts_top = np.array([
        [x0 + 0.00 * scale, y0 + 0.00 * scale],
        [x0 + 0.30 * scale, y0 + 0.02 * scale],
        [x0 + 0.38 * scale, y0 + 0.14 * scale],
        [x0 + 0.08 * scale, y0 + 0.12 * scale],
    ])
    pts_side1 = np.array([pts_top[0], pts_top[1], pts_top[1] - [0, 0.022 * scale], pts_top[0] - [0, 0.022 * scale]])
    pts_side2 = np.array([pts_top[1], pts_top[2], pts_top[2] - [0, 0.022 * scale], pts_top[1] - [0, 0.022 * scale]])

    ax.add_patch(Polygon(pts_top, closed=True, facecolor=col["gold"], edgecolor="#5E4915", lw=0.7, zorder=2))
    ax.add_patch(Polygon(pts_side1, closed=True, facecolor="#D6AD38", edgecolor="#5E4915", lw=0.7, zorder=2))
    ax.add_patch(Polygon(pts_side2, closed=True, facecolor="#BD9526", edgecolor="#5E4915", lw=0.7, zorder=2))

    # Triangular lattice dashed lines on top
    uv_pts = [
        (0.18, 0.18), (0.50, 0.18), (0.82, 0.18),
        (0.32, 0.55), (0.64, 0.55), (0.90, 0.55),
        (0.20, 0.86), (0.52, 0.86), (0.80, 0.86),
    ]

    def bilerp(u, v):
        bot = pts_top[0] * (1 - u) + pts_top[1] * u
        top = pts_top[3] * (1 - u) + pts_top[2] * u
        return bot * (1 - v) + top * v

    coords = [bilerp(u, v) for (u, v) in uv_pts]
    edges = [
        (0, 1), (1, 2), (3, 4), (4, 5), (6, 7), (7, 8),
        (0, 3), (3, 6), (1, 3), (1, 4), (4, 6), (4, 7), (2, 4), (2, 5), (5, 7), (5, 8),
    ]
    for i, j in edges:
        ax.plot([coords[i][0], coords[j][0]], [coords[i][1], coords[j][1]],
                ls="--", lw=0.6, color="#2C2C2C", alpha=0.8, zorder=3)

    # Blue spin spheres + up arrows
    for idx in [0, 1, 2, 3, 4, 6, 7]:
        cx, cy = coords[idx]
        ax.add_patch(Circle((cx, cy + 0.008 * scale), 0.017 * scale, facecolor=col["blue"],
                            edgecolor="#111C6E", lw=0.5, zorder=5))
        ax.annotate(
            "", xy=(cx, cy + 0.068 * scale), xytext=(cx, cy - 0.028 * scale),
            arrowprops=dict(arrowstyle="-|>,head_length=0.30,head_width=0.18", color="#1A12B8", lw=1.25),
            zorder=6,
        )

    if show_b_arrow:
        bx = x0 - 0.018 * scale
        ax.annotate(
            "", xy=(bx, y0 + 0.16 * scale), xytext=(bx, y0 - 0.04 * scale),
            arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28", color="#111111", lw=1.6),
            zorder=7,
        )
    ax.text(x0 + 0.08 * scale, y0 - 0.085 * scale, b_label, fontsize=9.2, color="#111111", ha="center", va="center")


def _draw_band_schematic_a(ax, col):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Incoming linearly polarized light
    _wavy_arrow(ax, (0.04, 0.56), (0.20, 0.72), amp=0.016, n_waves=3.5, color="#555555", lw=1.4)
    ax.plot([0.04, 0.18], [0.64, 0.78], color="#777777", lw=0.85, ls="-", alpha=0.8)
    ax.text(0.14, 0.84, "线偏振激发", fontsize=8.8, color="#222222", ha="center", va="center", linespacing=1.15)
    ax.text(0.04, 0.52, r"$\pi$", fontsize=10.5, color="#444444", ha="center", va="center")

    _draw_spin_plate(ax, 0.04, 0.25, 0.92, col, show_b_arrow=True, b_label=r"$B = 5\,\mathrm{T}$")

    # Valleys K+ (left) and K- (right)
    # Conduction bands
    x1 = np.linspace(-0.125, 0.125, 100)
    x_kp, x_km = 0.555, 0.825

    # K+ conduction (outer red spin up, inner blue spin down)
    y_kp_red = 0.65 + 18.0 * (x1 ** 2)
    y_kp_blue = 0.56 + 18.0 * (x1 ** 2)
    mask_kp_fill = y_kp_blue <= 0.605
    ax.fill_between(x_kp + x1[mask_kp_fill], y_kp_blue[mask_kp_fill], 0.605, color=col["light_blue"], alpha=0.75, zorder=1)
    ax.plot(x_kp + x1, y_kp_red, color=col["red"], lw=1.35, zorder=3)
    ax.fill_between(x_kp + x1, y_kp_red, 0.91, color=col["light_red"], alpha=0.55, zorder=0)
    ax.plot(x_kp + x1, y_kp_blue, color=col["blue"], lw=1.35, zorder=3)
    ax.plot([x_kp - 0.10, x_kp + 0.10], [0.605, 0.605], color=col["blue"], lw=0.7, ls="-", zorder=2)

    # K- conduction (outer blue spin down, inner red spin up, strongly filled)
    y_km_blue = 0.62 + 18.0 * (x1 ** 2)
    y_km_red = 0.51 + 18.0 * (x1 ** 2)
    mask_km_fill = y_km_red <= 0.605
    ax.fill_between(x_km + x1[mask_km_fill], y_km_red[mask_km_fill], 0.605, color=col["light_red"], alpha=0.80, zorder=1)
    ax.plot(x_km + x1, y_km_blue, color=col["blue"], lw=1.35, zorder=3)
    ax.fill_between(x_km + x1, y_km_blue, 0.91, color=col["light_blue"], alpha=0.55, zorder=0)
    ax.plot(x_km + x1, y_km_red, color=col["red"], lw=1.35, zorder=3)
    ax.plot([x_km - 0.10, x_km + 0.10], [0.605, 0.605], color=col["red"], lw=0.7, ls="-", zorder=2)

    # Dashed Fermi line connecting K+ and K-
    ax.plot([x_kp - 0.11, x_km + 0.11], [0.605, 0.605], color="#333333", lw=0.7, ls="--", zorder=2)

    # Valence bands
    xv = np.linspace(-0.115, 0.115, 100)
    yv_kp = 0.30 - 20.0 * (xv ** 2)
    yv_km = 0.23 - 20.0 * (xv ** 2)
    ax.fill_between(x_kp + xv, yv_kp, 0.03, color=col["light_red"], alpha=0.75, zorder=1)
    ax.plot(x_kp + xv, yv_kp, color=col["red"], lw=1.35, zorder=3)
    ax.fill_between(x_km + xv, yv_km, 0.03, color=col["light_blue"], alpha=0.75, zorder=1)
    ax.plot(x_km + xv, yv_km, color=col["blue"], lw=1.35, zorder=3)

    # Valley labels
    ax.text(x_kp, 0.945, r"$\mathrm{K}^+$", fontsize=10.5, color=col["red"], ha="center", va="center")
    ax.text(x_km, 0.945, r"$\mathrm{K}^-$", fontsize=10.5, color=col["blue"], ha="center", va="center")

    # Spin arrows beside bands
    ax.annotate("", xy=(0.415, 0.87), xytext=(0.415, 0.72), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["red"], lw=1.5))
    ax.annotate("", xy=(0.415, 0.50), xytext=(0.415, 0.64), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["blue"], lw=1.5))
    ax.annotate("", xy=(0.968, 0.71), xytext=(0.968, 0.86), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["blue"], lw=1.5))
    ax.annotate("", xy=(0.968, 0.65), xytext=(0.968, 0.50), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["red"], lw=1.5))
    ax.annotate("", xy=(0.415, 0.25), xytext=(0.415, 0.11), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["red"], lw=1.5))
    ax.annotate("", xy=(0.968, 0.08), xytext=(0.968, 0.22), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["blue"], lw=1.5))

    # Exciton ellipses & charges
    ax.add_patch(Ellipse((x_kp, 0.475), width=0.075, height=0.45, facecolor="none", edgecolor=col["red"], ls="--", lw=1.1, zorder=4))
    ax.add_patch(Ellipse((x_km, 0.425), width=0.075, height=0.48, facecolor="none", edgecolor=col["blue"], ls="--", lw=1.1, zorder=4))

    # K+ electron (-) & hole (+)
    ax.add_patch(Circle((x_kp, 0.65), 0.025, facecolor=col["red"], edgecolor="#8A0E12", lw=0.6, zorder=6))
    ax.text(x_kp, 0.65, "−", fontsize=10, color="white", ha="center", va="center", fontweight="bold", zorder=7)
    ax.add_patch(Circle((x_kp, 0.30), 0.025, facecolor="white", edgecolor=col["red"], lw=1.1, zorder=6))
    ax.text(x_kp, 0.30, "+", fontsize=9.5, color=col["red"], ha="center", va="center", fontweight="bold", zorder=7)

    # K- electron (-) & hole (+)
    ax.add_patch(Circle((x_km, 0.62), 0.025, facecolor=col["blue"], edgecolor="#0D2C8A", lw=0.6, zorder=6))
    ax.text(x_km, 0.62, "−", fontsize=10, color="white", ha="center", va="center", fontweight="bold", zorder=7)
    ax.add_patch(Circle((x_km, 0.23), 0.025, facecolor="white", edgecolor=col["blue"], lw=1.1, zorder=6))
    ax.text(x_km, 0.23, "+", fontsize=9.5, color=col["blue"], ha="center", va="center", fontweight="bold", zorder=7)

    # Curved AP_T and AP_S coupling arrows
    arr_apt = FancyArrowPatch(
        (x_kp + 0.025, 0.665), (x_km - 0.025, 0.635),
        connectionstyle="arc3,rad=-0.28",
        arrowstyle="-|>,head_length=4.0,head_width=2.6",
        color=col["red"], lw=1.15, zorder=5,
    )
    ax.add_patch(arr_apt)
    ax.text(0.692, 0.80, r"$\mathrm{AP_T}$", fontsize=9.5, color=col["green"], ha="center", va="center")

    arr_aps = FancyArrowPatch(
        (x_kp + 0.012, 0.56), (x_km - 0.018, 0.515),
        connectionstyle="arc3,rad=0.22",
        arrowstyle="-|>,head_length=4.0,head_width=2.6",
        color=col["red"], lw=1.15, zorder=5,
    )
    ax.add_patch(arr_aps)
    ax.text(0.668, 0.445, r"$\mathrm{AP_S}$", fontsize=9.5, color=col["darkred"], ha="center", va="center")

    # Emitted photons
    _wavy_arrow(ax, (0.48, 0.34), (0.37, 0.23), amp=0.013, n_waves=2.6, color=col["red"], lw=1.3)
    ax.text(0.365, 0.325, r"$\sigma^+$", fontsize=10, color=col["red"], ha="center", va="center")
    _wavy_arrow(ax, (0.76, 0.27), (0.65, 0.16), amp=0.013, n_waves=2.6, color=col["blue"], lw=1.3)
    ax.text(0.68, 0.27, r"$\sigma^-$", fontsize=10, color=col["blue"], ha="center", va="center")


def _draw_band_schematic_h(ax, col):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Incoming circularly polarized light
    _wavy_arrow(ax, (0.04, 0.62), (0.28, 0.72), amp=0.018, n_waves=3.5, color=col["red"], lw=1.5)
    # Small circular polarization ellipse
    ax.add_patch(Ellipse((0.12, 0.65), width=0.055, height=0.14, angle=-20, facecolor="none", edgecolor=col["red"], lw=1.1, zorder=5))
    ax.text(0.15, 0.85, "圆偏振激发", fontsize=8.8, color=col["red"], ha="center", va="center")
    ax.text(0.06, 0.73, r"$\sigma^+$", fontsize=10.5, color=col["red"], ha="center", va="center")

    _draw_spin_plate(ax, 0.04, 0.25, 0.96, col, show_b_arrow=False, b_label=r"$B = 0$")

    x1 = np.linspace(-0.125, 0.125, 100)
    x_kp, x_km = 0.565, 0.845

    # K+ conduction
    y_kp_red = 0.62 + 18.0 * (x1 ** 2)
    y_kp_blue = 0.53 + 18.0 * (x1 ** 2)
    mask_kp = y_kp_blue <= 0.575
    ax.fill_between(x_kp + x1[mask_kp], y_kp_blue[mask_kp], 0.575, color=col["light_blue"], alpha=0.75, zorder=1)
    ax.plot(x_kp + x1, y_kp_red, color=col["red"], lw=1.35, zorder=3)
    ax.fill_between(x_kp + x1, y_kp_red, 0.91, color=col["light_red"], alpha=0.55, zorder=0)
    ax.plot(x_kp + x1, y_kp_blue, color=col["blue"], lw=1.35, zorder=3)

    # K- conduction (red filled more strongly)
    y_km_blue = 0.62 + 18.0 * (x1 ** 2)
    y_km_red = 0.53 + 18.0 * (x1 ** 2)
    mask_km = y_km_red <= 0.615
    ax.fill_between(x_km + x1[mask_km], y_km_red[mask_km], 0.615, color=col["light_red"], alpha=0.82, zorder=1)
    ax.plot(x_km + x1, y_km_blue, color=col["blue"], lw=1.35, zorder=3)
    ax.fill_between(x_km + x1, y_km_blue, 0.91, color=col["light_blue"], alpha=0.55, zorder=0)
    ax.plot(x_km + x1, y_km_red, color=col["red"], lw=1.35, zorder=3)

    # Valence bands
    xv = np.linspace(-0.115, 0.115, 100)
    yv = 0.27 - 20.0 * (xv ** 2)
    ax.fill_between(x_kp + xv, yv, 0.03, color=col["light_red"], alpha=0.75, zorder=1)
    ax.plot(x_kp + xv, yv, color=col["red"], lw=1.35, zorder=3)
    ax.fill_between(x_km + xv, yv, 0.03, color=col["light_blue"], alpha=0.75, zorder=1)
    ax.plot(x_km + xv, yv, color=col["blue"], lw=1.35, zorder=3)

    ax.text(x_kp, 0.945, r"$\mathrm{K}^+$", fontsize=10.5, color=col["red"], ha="center", va="center")
    ax.text(x_km, 0.945, r"$\mathrm{K}^-$", fontsize=10.5, color=col["blue"], ha="center", va="center")

    # Spin arrows
    ax.annotate("", xy=(0.415, 0.87), xytext=(0.415, 0.72), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["red"], lw=1.5))
    ax.annotate("", xy=(0.415, 0.51), xytext=(0.415, 0.65), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["blue"], lw=1.5))
    ax.annotate("", xy=(0.985, 0.72), xytext=(0.985, 0.87), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["blue"], lw=1.5))
    ax.annotate("", xy=(0.985, 0.65), xytext=(0.985, 0.51), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["red"], lw=1.5))
    ax.annotate("", xy=(0.415, 0.23), xytext=(0.415, 0.09), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["red"], lw=1.5))
    ax.annotate("", xy=(0.985, 0.09), xytext=(0.985, 0.23), arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.22", color=col["blue"], lw=1.5))

    # K+ exciton
    ax.add_patch(Ellipse((x_kp, 0.445), width=0.075, height=0.44, facecolor="none", edgecolor=col["red"], ls="--", lw=1.1, zorder=4))
    ax.add_patch(Circle((x_kp, 0.62), 0.025, facecolor=col["red"], edgecolor="#8A0E12", lw=0.6, zorder=6))
    ax.text(x_kp, 0.62, "−", fontsize=10, color="white", ha="center", va="center", fontweight="bold", zorder=7)
    ax.add_patch(Circle((x_kp, 0.27), 0.025, facecolor="white", edgecolor=col["red"], lw=1.1, zorder=6))
    ax.text(x_kp, 0.27, "+", fontsize=9.5, color=col["red"], ha="center", va="center", fontweight="bold", zorder=7)

    # Optical orientation arrow
    arr_oo = FancyArrowPatch(
        (x_kp + 0.015, 0.535), (x_km - 0.06, 0.47),
        connectionstyle="arc3,rad=0.20",
        arrowstyle="-|>,head_length=4.0,head_width=2.6",
        color=col["blue"], lw=1.25, zorder=5,
    )
    ax.add_patch(arr_oo)
    ax.text(0.71, 0.37, "光致定向", fontsize=8.8, color="#222222", ha="center", va="center")

    # Emitted sigma+
    _wavy_arrow(ax, (0.49, 0.31), (0.37, 0.14), amp=0.014, n_waves=3.0, color=col["red"], lw=1.35)
    ax.text(0.39, 0.27, r"$\sigma^+$", fontsize=10, color=col["red"], ha="center", va="center")


def _synth_reflectance_map(E, ne, is_sigma_plus=True, seed=42):
    rng = np.random.default_rng(seed)
    EE, NN = np.meshgrid(E, ne)
    # Very weak positive background fading with ne
    Z = 0.045 * np.exp(-np.maximum(NN, 0) / 8.0) + 0.012
    # Slightly positive background below ne=0
    Z[NN < 0] = 0.040

    # Resonance shifts for sigma- vs sigma+
    shift_aps = -0.45 if is_sigma_plus else +0.45
    shift_apt = -0.75 if is_sigma_plus else +0.75
    shift_x = -0.50 if is_sigma_plus else +0.50

    # Mask turning on sharply above ne = 0
    turn_on = 0.5 * (1.0 + np.tanh(NN / 0.38))

    # AP_S sharp vertical negative dip around 1695.2 meV
    e_aps = 1695.2 + shift_aps - 0.06 * np.maximum(NN, 0)
    amp_aps = (0.28 if is_sigma_plus else 0.42) * turn_on * np.exp(-((NN - 5.5) ** 2) / 55.0)
    # Subtle faint tail above ne=8
    Z -= amp_aps * np.exp(-((EE - e_aps) / 0.85) ** 2)
    # Slight positive flank
    Z += 0.08 * amp_aps * np.exp(-((EE - (e_aps - 1.5)) / 1.1) ** 2)

    # AP_T sharp vertical negative dip around 1702.5 meV
    e_apt = 1702.5 + shift_apt - 0.08 * np.maximum(NN, 0)
    amp_apt = (0.50 if is_sigma_plus else 0.30) * turn_on * (0.45 + 0.55 * np.exp(-((NN - 7.5) ** 2) / 36.0))
    Z -= amp_apt * np.exp(-((EE - e_apt) / 0.90) ** 2)
    Z += 0.09 * amp_apt * np.exp(-((EE - (e_apt - 1.6)) / 1.15) ** 2)

    # Exciton X curving right with ne (blueshift)
    e_x = 1733.5 + shift_x + 1.02 * np.maximum(NN, 0) + 0.022 * np.maximum(NN, 0) ** 2
    w_x = 1.9 + 0.16 * np.maximum(NN, 0)
    amp_x = 0.65 * (0.65 + 0.35 * np.exp(-np.maximum(NN, 0) / 14.0))
    Z -= amp_x * np.exp(-((EE - e_x) / w_x) ** 2)
    Z += 0.10 * amp_x * np.exp(-((EE - (e_x + w_x * 1.45)) / (w_x * 1.1)) ** 2)

    # Small negative band right below ne=0 at X
    neg_tail = 0.5 * (1.0 - np.tanh(NN / 0.35))
    Z -= 0.45 * neg_tail * np.exp(-((EE - (1733.2 + shift_x)) / 2.0) ** 2)

    # Slight experimental speckle
    Z += rng.normal(0, 0.004, size=Z.shape)
    return Z


def _synth_deriv_map(E, ne, is_sigma_plus=True, seed=101):
    rng = np.random.default_rng(seed)
    EE, NN = np.meshgrid(E, ne)
    turn_on = 0.5 * (1.0 + np.tanh(NN / 0.25))

    shift_aps = -0.45 if is_sigma_plus else +0.45
    shift_apt = -0.75 if is_sigma_plus else +0.75
    shift_x = -0.50 if is_sigma_plus else +0.50

    def second_deriv_gauss(x, x0, w):
        u = (x - x0) / w
        return (1.0 - 2.0 * u ** 2) * np.exp(-u ** 2)

    Z = np.zeros_like(EE)

    # AP_S sharp vertical bipolar stripe
    e_aps = 1695.2 + shift_aps - 0.06 * np.maximum(NN, 0)
    amp_aps = (58.0 if is_sigma_plus else 86.0) * turn_on
    Z -= amp_aps * second_deriv_gauss(EE, e_aps, 1.05)

    # AP_T sharp vertical bipolar stripe
    e_apt = 1702.5 + shift_apt - 0.08 * np.maximum(NN, 0)
    amp_apt = (95.0 if is_sigma_plus else 68.0) * turn_on
    Z -= amp_apt * second_deriv_gauss(EE, e_apt, 1.10)

    # WP_S slanted ridge emerging from AP_T/WP_S region
    e_wps = 1706.0 + 1.85 * np.maximum(NN, 0)
    amp_wps = (16.0 if is_sigma_plus else 28.0) * turn_on * np.exp(-np.maximum(NN - 5.0, 0) / 5.5)
    Z -= amp_wps * second_deriv_gauss(EE, e_wps, 1.6)

    # WP_T slanted ridge
    e_wpt = 1711.0 + 2.05 * np.maximum(NN, 0)
    amp_wpt = (26.0 if is_sigma_plus else 16.0) * turn_on * np.exp(-np.maximum(NN - 5.5, 0) / 6.0)
    Z -= amp_wpt * second_deriv_gauss(EE, e_wpt, 1.7)

    # Strong broad X diagonal ridge
    e_x = 1733.5 + shift_x + 1.02 * np.maximum(NN, 0) + 0.022 * np.maximum(NN, 0) ** 2
    w_x = 2.6 + 0.16 * np.maximum(NN, 0)
    amp_x = 115.0 * turn_on * (0.7 + 0.3 * np.exp(-np.maximum(NN, 0) / 14.0))
    Z -= amp_x * second_deriv_gauss(EE, e_x, w_x)

    # Faint U_X ridge at higher energy side of X
    e_ux = 1738.0 + 2.60 * np.maximum(NN, 0)
    amp_ux = 18.0 * turn_on * np.exp(-np.maximum(NN - 4.5, 0) / 6.5)
    Z -= amp_ux * second_deriv_gauss(EE, e_ux, 2.2)

    # Slight broad red halo on the right of X
    Z += 16.0 * turn_on * np.exp(-((EE - (e_x + 8.0)) / 9.0) ** 2) * (NN / 12.0)

    # Subtle realistic measurement noise
    noise = rng.normal(0, 3.2, size=Z.shape)
    Z += noise
    return np.clip(Z, -95.0, 95.0)


def _add_break_marks(ax_left, ax_right, d=0.018):
    kwargs = dict(color="#111111", clip_on=False, lw=1.0)
    ax_left.plot((1 - d, 1 + d), (-d, +d), transform=ax_left.transAxes, **kwargs)
    ax_left.plot((1 - d, 1 + d), (1 - d, 1 + d), transform=ax_left.transAxes, **kwargs)
    ax_right.plot((-d, +d), (-d, +d), transform=ax_right.transAxes, **kwargs)
    ax_right.plot((-d, +d), (1 - d, 1 + d), transform=ax_right.transAxes, **kwargs)


def _draw_bracket(ax, x0, x1, y, h, color, label, label_y_offset=-0.025, fontsize=8.8):
    ax.plot([x0, x0, x1, x1], [y + h, y, y, y + h], color=color, lw=1.3, clip_on=False)
    ax.text((x0 + x1) / 2.0, y + label_y_offset, label, color=color, fontsize=fontsize,
            ha="center", va="top", clip_on=False)


def _draw_zeeman_arrows(ax, x0, x1, y_bot, y_top, label, fontsize=8.8):
    ax.plot([x0, x0], [y_bot, y_top], ls="--", lw=0.85, color=ax._c_red_ref, zorder=1)
    ax.plot([x1, x1], [y_bot, y_top], ls="--", lw=0.85, color=ax._c_blue_ref, zorder=1)
    dx = max((x1 - x0) * 1.15, 0.9)
    ya = y_top + (y_top - y_bot) * 0.012
    ax.annotate("", xy=(x0, ya), xytext=(x0 - dx, ya),
                arrowprops=dict(arrowstyle="-|>,head_length=0.25,head_width=0.16", color="#111111", lw=0.9),
                clip_on=False)
    ax.annotate("", xy=(x1, ya), xytext=(x1 + dx, ya),
                arrowprops=dict(arrowstyle="-|>,head_length=0.25,head_width=0.16", color="#111111", lw=0.9),
                clip_on=False)
    ax.text((x0 + x1) / 2.0, ya + (y_top - y_bot) * 0.028, label, fontsize=fontsize,
            color="#111111", ha="center", va="bottom", clip_on=False)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    col = _build_colors()

    fig = plt.figure(figsize=(13.8, 10.0), facecolor="#FFFFFF")

    # Invisible corner anchors to stabilize tight-bbox aspect ratio at exactly 1.38
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # Top super-titles
    fig.text(0.37, 0.976, "磁场调控有序态自旋分布", fontsize=11.5, color="#111111", ha="center", va="center")
    fig.text(0.86, 0.976, "光场调控有序态自旋分布", fontsize=11.5, color="#111111", ha="center", va="center")

    # Panel letters
    panel_labels = [
        ("a", 0.008, 0.946),
        ("f", 0.340, 0.946),
        ("g", 0.594, 0.946),
        ("h", 0.728, 0.946),
        ("b", 0.008, 0.662),
        ("d", 0.464, 0.662),
        ("i", 0.742, 0.662),
        ("c", 0.008, 0.334),
        ("e", 0.464, 0.334),
        ("j", 0.742, 0.334),
    ]
    for txt, px, py in panel_labels:
        fig.text(px, py, txt, fontsize=13.5, fontweight="bold", color="#111111", ha="left", va="top")

    # ===================== Panel a =====================
    ax_a = fig.add_axes([0.012, 0.706, 0.295, 0.252])
    _draw_band_schematic_a(ax_a, col)

    # ===================== Panel f (two side-by-side) =====================
    ax_fl = fig.add_axes([0.382, 0.728, 0.100, 0.212])
    ax_fr = fig.add_axes([0.486, 0.728, 0.100, 0.212])

    rng = np.random.default_rng(7)
    ne_f = np.linspace(0.05, 5.95, 28)
    z_x = 4.65 - 0.52 * ne_f + 0.065 * ne_f ** 2 + rng.normal(0, 0.08, len(ne_f))
    z_apt = 3.75 + 0.12 * ne_f + 0.048 * ne_f ** 2 + rng.normal(0, 0.08, len(ne_f))
    z_aps = 4.18 - 0.34 * ne_f + 0.005 * ne_f ** 2 + rng.normal(0, 0.07, len(ne_f))

    ax_fl.axhline(0, color="#222222", lw=0.8)
    ax_fl.plot(ne_f, z_x, "-", color=col["black"], lw=1.0, zorder=3)
    ax_fl.plot(ne_f, z_x, "o", ms=3.2, mfc="white", mec=col["black"], mew=0.9, label="X", zorder=4)
    ax_fl.plot(ne_f, z_apt, "-", color=col["green"], lw=1.0, zorder=3)
    ax_fl.plot(ne_f, z_apt, "o", ms=3.2, mfc="white", mec=col["green"], mew=0.9, label=r"$\mathrm{AP_T}$", zorder=4)
    ax_fl.plot(ne_f, z_aps, "-", color=col["darkred"], lw=1.0, zorder=3)
    ax_fl.plot(ne_f, z_aps, "o", ms=3.2, mfc="white", mec=col["darkred"], mew=0.9, label=r"$\mathrm{AP_S}$", zorder=4)

    ax_fl.set_xlim(-0.2, 6.2)
    ax_fl.set_ylim(-8, 8)
    ax_fl.set_yticks([-8, -4, 0, 4, 8])
    ax_fl.set_xticks([0, 2, 4, 6])
    ax_fl.tick_params(axis="both", labelsize=8.5, direction="in", top=True, right=True, length=3)
    ax_fl.set_ylabel("塞曼劈裂\n" + r"$(\mu_\mathrm{B} \times 5\,\mathrm{T})$", fontsize=9.2, labelpad=4)
    ax_fl.legend(loc="lower right", frameon=False, fontsize=8.0, handletextpad=0.35, labelspacing=0.25, borderaxespad=0.35)

    # Right subpanel gradient background (blue bottom, red top)
    grad_v = np.linspace(0, 1, 256).reshape(256, 1)
    ax_fr.imshow(grad_v, extent=[-0.2, 6.2, -8, 8], origin="lower", aspect="auto", cmap=col["cmap_grad"], alpha=0.92, zorder=0)
    ax_fr.axhline(0, color="#222222", lw=0.8, zorder=1)

    ne_wpt = np.array([1.2, 1.9, 2.7, 3.4, 4.0])
    z_wpt = np.array([5.1, 4.1, 4.0, 4.5, 4.0])
    e_wpt = np.array([0.75, 0.45, 0.65, 0.60, 0.55])

    ne_wps = np.array([2.2, 2.8, 3.3, 4.1, 5.0])
    z_wps = np.array([1.8, 1.2, 0.85, 3.1, 4.2])
    e_wps = np.array([1.25, 0.65, 0.55, 0.45, 0.60])

    ne_ux = np.array([2.1, 2.9, 3.5, 4.2])
    z_ux = np.array([-2.3, -3.8, -2.1, -3.2])
    e_ux = np.array([0.45, 0.40, 0.55, 0.50])

    ax_fr.errorbar(ne_wpt, z_wpt, yerr=e_wpt, fmt="o-", color=col["green"], ms=3.8, mfc="white",
                   mew=1.0, lw=0.9, capsize=2.0, elinewidth=0.9, zorder=4)
    ax_fr.errorbar(ne_wps, z_wps, yerr=e_wps, fmt="o--", color=col["darkred"], ms=3.8, mfc="white",
                   mew=1.0, lw=0.9, capsize=2.0, elinewidth=0.9, zorder=4)
    ax_fr.errorbar(ne_ux, z_ux, yerr=e_ux, fmt="o-", color=col["black"], ms=3.8, mfc="white",
                   mew=1.0, lw=0.9, capsize=2.0, elinewidth=0.9, zorder=4)

    ax_fr.text(1.85, 6.25, r"$\mathrm{WP_T}$", fontsize=8.5, color=col["green"], ha="center")
    ax_fr.text(4.85, 1.75, r"$\mathrm{WP_S}$", fontsize=8.5, color=col["darkred"], ha="center")
    ax_fr.text(4.75, -1.65, r"$\mathrm{U_X}$", fontsize=8.5, color=col["black"], ha="center")

    ax_fr.set_xlim(-0.2, 6.2)
    ax_fr.set_ylim(-8, 8)
    ax_fr.set_yticks([-8, -4, 0, 4, 8])
    ax_fr.set_yticklabels([])
    ax_fr.set_xticks([0, 2, 4, 6])
    ax_fr.tick_params(axis="both", labelsize=8.5, direction="in", top=True, right=True, length=3)

    fig.text(0.484, 0.692, r"$n_\mathrm{e}\ (\times 10^{11}\,\mathrm{cm}^{-2})$", fontsize=9.2, ha="center", va="center")

    # ===================== Panel g =====================
    ax_g = fig.add_axes([0.614, 0.728, 0.102, 0.212])
    grad_h = np.linspace(1.0, 0.0, 256).reshape(1, 256)
    ax_g.imshow(grad_h, extent=[-1.0, 1.0, -4.2, 4.2], origin="lower", aspect="auto", cmap=col["cmap_grad"], alpha=0.92, zorder=0)
    ax_g.axvline(0.0, color="#222222", lw=0.9, zorder=1)

    vx = np.linspace(-1.0, 1.0, 200)
    vy = -2.85 * np.tanh(2.5 * vx)
    ax_g.plot(vx, vy, color=col["purple"], lw=1.9, zorder=3)

    # Use axes fraction transform for perfectly round circular insets
    def add_round_inset(ax, fx, fy, r, is_ux=True):
        # Convert axis coords to data aspect by using a small sub-axes
        bbox = ax.get_position()
        w_fig = bbox.width * r * 2.0
        h_fig = w_fig * 1.38  # aspect correction
        sub = fig.add_axes([bbox.x0 + bbox.width * fx - w_fig / 2, bbox.y0 + bbox.height * fy - h_fig / 2, w_fig, h_fig])
        sub.set_xlim(-1.1, 1.1)
        sub.set_ylim(-1.1, 1.1)
        sub.axis("off")
        if is_ux:
            sub.add_patch(Circle((0, 0), 1.0, facecolor=col["light_blue"], edgecolor="#2A3E7A", lw=0.9, alpha=0.55))
            sub.add_patch(Circle((0, 0), 0.56, facecolor="#FFFFFF", edgecolor="none", zorder=2))
            # Center exciton pair
            sub.add_patch(Circle((-0.18, 0.0), 0.21, facecolor="white", edgecolor=col["purple"], lw=1.1, zorder=4))
            sub.text(-0.18, 0.0, "+", color=col["purple"], fontsize=8.0, ha="center", va="center", fontweight="bold", zorder=5)
            sub.add_patch(Circle((0.20, 0.0), 0.21, facecolor=col["purple"], edgecolor="#4A0A70", lw=0.6, zorder=4))
            sub.text(0.20, 0.0, "−", color="white", fontsize=8.5, ha="center", va="center", fontweight="bold", zorder=5)
            for ang in np.linspace(0.3, 2 * np.pi - 0.3, 7):
                sub.add_patch(Circle((0.78 * np.cos(ang), 0.78 * np.sin(ang)), 0.14, facecolor=col["blue"], edgecolor="#112266", lw=0.4, zorder=3))
        else:
            sub.add_patch(Circle((0, 0), 1.0, facecolor="#F3ECEE", edgecolor="#3A3A3A", lw=0.9, alpha=0.95))
            sub.add_patch(Ellipse((0, 0), 1.35, 0.85, facecolor=col["purple"], edgecolor="#111111", lw=1.2, alpha=0.9, zorder=2))
            sub.add_patch(Ellipse((0, 0), 0.92, 0.52, facecolor="#FFFFFF", edgecolor="none", zorder=3))
            sub.add_patch(Circle((-0.20, 0.0), 0.19, facecolor="white", edgecolor=col["purple"], lw=1.0, zorder=4))
            sub.text(-0.20, 0.0, "+", color=col["purple"], fontsize=7.5, ha="center", va="center", fontweight="bold", zorder=5)
            sub.add_patch(Circle((0.20, 0.0), 0.19, facecolor=col["blue"], edgecolor="#112266", lw=0.5, zorder=4))
            sub.text(0.20, 0.0, "−", color="white", fontsize=8.0, ha="center", va="center", fontweight="bold", zorder=5)
            for ang, cc in [(0.5, "#F27935"), (1.4, "#222222"), (2.3, "#F27935"), (3.5, "#222222"), (4.5, "#F27935"), (5.6, "#222222")]:
                sub.add_patch(Circle((0.76 * np.cos(ang), 0.72 * np.sin(ang)), 0.12, facecolor=cc, edgecolor="#111111", lw=0.35, zorder=3))

    add_round_inset(ax_g, 0.74, 0.73, 0.21, is_ux=True)
    add_round_inset(ax_g, 0.26, 0.27, 0.21, is_ux=False)

    ax_g.text(0.56, 0.15, r"$\mathrm{U_X}$", fontsize=8.8, color="#111111", ha="center")
    ax_g.text(-0.56, -0.35, r"$\mathrm{WP}$", fontsize=8.8, color="#111111", ha="center")

    ax_g.set_xlim(-1.0, 1.0)
    ax_g.set_ylim(-4.2, 4.2)
    ax_g.set_xticks([0.0])
    ax_g.set_xticklabels(["0"], fontsize=8.8)
    ax_g.set_yticks([])
    ax_g.text(-0.55, -5.05, "吸引", fontsize=8.8, color="#111111", ha="center", va="center", clip_on=False)
    ax_g.text(0.55, -5.05, "排斥", fontsize=8.8, color="#111111", ha="center", va="center", clip_on=False)
    ax_g.text(0.0, -5.85, r"$V_\mathrm{X}$", fontsize=9.5, color="#111111", ha="center", va="center", clip_on=False)
    ax_g.tick_params(axis="x", direction="in", length=3)

    # ===================== Panel h =====================
    ax_h = fig.add_axes([0.732, 0.706, 0.258, 0.252])
    _draw_band_schematic_h(ax_h, col)

    # ===================== Panel b (two 2D reflectance maps) =====================
    E_map = np.linspace(1682, 1762, 220)
    ne_map = np.linspace(-1.6, 12.2, 180)
    Z_bm = _synth_reflectance_map(E_map, ne_map, is_sigma_plus=False, seed=11)
    Z_bp = _synth_reflectance_map(E_map, ne_map, is_sigma_plus=True, seed=12)

    if col["has_pal"]:
        norm_b = mcolors.TwoSlopeNorm(vmin=-0.65, vcenter=0.0, vmax=0.22)
    else:
        norm_b = mcolors.Normalize(vmin=-0.65, vmax=0.22)
    ax_bl = fig.add_axes([0.056, 0.410, 0.184, 0.220])
    ax_br = fig.add_axes([0.244, 0.410, 0.184, 0.220])

    im_b = ax_bl.imshow(Z_bm, extent=[E_map[0], E_map[-1], ne_map[0], ne_map[-1]],
                        origin="lower", aspect="auto", cmap=col["cmap_b"], norm=norm_b, interpolation="bilinear")
    ax_br.imshow(Z_bp, extent=[E_map[0], E_map[-1], ne_map[0], ne_map[-1]],
                 origin="lower", aspect="auto", cmap=col["cmap_b"], norm=norm_b, interpolation="bilinear")

    for ax, is_plus in [(ax_bl, False), (ax_br, True)]:
        ax.axhline(0, color="#444444", ls="--", lw=0.75)
        ax.set_xlim(1682, 1762)
        ax.set_ylim(-1.6, 12.2)
        ax.set_xticks([1700, 1740])
        ax.set_xticklabels(["1,700", "1,740"], fontsize=8.5)
        ax.set_yticks([0, 4, 8, 12])
        ax.tick_params(axis="both", direction="in", top=True, right=True, length=3.2, labelsize=8.5)
        ax.text(1759.5, 10.6, r"$B = 5\,\mathrm{T}$", fontsize=8.4, color="#111111", ha="right", va="center")
        ax.text(1690.5, 8.7, r"$\mathrm{AP_S}$", fontsize=8.4, color=col["darkred"], ha="center", va="center")
        ax.text(1710.5, 8.3, r"$\mathrm{AP_T}$", fontsize=8.4, color=col["green"], ha="center", va="center")
        ax.text(1733.5, 4.3, r"$\mathrm{X}$", fontsize=8.8, color="#111111", ha="center", va="center")
        # Colored bottom-left annotation
        ax.text(1684.5, -0.75, "激发" + r"$\pi$/探测", fontsize=7.8, color="#111111", ha="left", va="center")
        ax.text(1707.2, -0.75, r"$\sigma^+$" if is_plus else r"$\sigma^-$", fontsize=8.6,
                color=col["red"] if is_plus else col["blue"], ha="left", va="center", fontweight="bold")
        ax.set_xlabel("光子能量 (meV)", fontsize=9.2, labelpad=3)

    ax_bl.set_ylabel(r"$n_\mathrm{e}\ (\times 10^{11}\,\mathrm{cm}^{-2})$", fontsize=9.2, labelpad=4)
    ax_br.set_yticklabels([])

    cax_b = fig.add_axes([0.165, 0.640, 0.155, 0.008])
    cb_b = fig.colorbar(im_b, cax=cax_b, orientation="horizontal")
    cb_b.set_ticks([-0.5, 0.0])
    cb_b.ax.xaxis.set_ticks_position("top")
    cb_b.ax.tick_params(labelsize=8.5, length=2, pad=2)
    cax_b.set_title(r"$\Delta R/R_0$", fontsize=9.5, pad=11)

    # ===================== Panel c (two 2D second-derivative maps) =====================
    Z_cm = _synth_deriv_map(E_map, ne_map, is_sigma_plus=False, seed=21)
    Z_cp = _synth_deriv_map(E_map, ne_map, is_sigma_plus=True, seed=22)

    norm_c = mcolors.TwoSlopeNorm(vmin=-85.0, vcenter=0.0, vmax=85.0)
    ax_cl = fig.add_axes([0.056, 0.072, 0.184, 0.220])
    ax_cr = fig.add_axes([0.244, 0.072, 0.184, 0.220])

    im_c = ax_cl.imshow(Z_cm, extent=[E_map[0], E_map[-1], ne_map[0], ne_map[-1]],
                        origin="lower", aspect="auto", cmap=col["cmap_c"], norm=norm_c, interpolation="bilinear")
    ax_cr.imshow(Z_cp, extent=[E_map[0], E_map[-1], ne_map[0], ne_map[-1]],
                 origin="lower", aspect="auto", cmap=col["cmap_c"], norm=norm_c, interpolation="bilinear")

    ne_guide = np.linspace(0.0, 11.8, 60)
    for ax, is_plus in [(ax_cl, False), (ax_cr, True)]:
        shift_aps = -0.45 if is_plus else +0.45
        shift_apt = -0.75 if is_plus else +0.75
        shift_x = -0.50 if is_plus else +0.50
        ax.plot(1695.2 + shift_aps - 0.06 * ne_guide, ne_guide, color=col["darkred"], lw=0.85)
        ax.plot(1702.5 + shift_apt - 0.08 * ne_guide, ne_guide, color=col["green"], lw=0.85)
        ax.plot(1733.5 + shift_x + 1.02 * ne_guide + 0.022 * ne_guide ** 2, ne_guide, color="#111111", lw=0.95)
        # Dashed WP_S, WP_T, U_X guide lines
        ng_wp = np.linspace(0.0, 7.5, 40)
        ax.plot(1706.0 + 1.85 * ng_wp, ng_wp, color=col["darkred"], ls="--", lw=0.85)
        ax.plot(1711.0 + 2.05 * ng_wp, ng_wp, color=col["green"], ls="--", lw=0.85)
        ax.plot(1738.0 + 2.60 * ng_wp, ng_wp, color="#111111", ls="--", lw=0.85)

        ax.axhline(0, color="#444444", ls="--", lw=0.75)
        ax.set_xlim(1682, 1762)
        ax.set_ylim(-1.6, 12.2)
        ax.set_xticks([1700, 1740])
        ax.set_xticklabels(["1,700", "1,740"], fontsize=8.5)
        ax.set_yticks([0, 4, 8, 12])
        ax.tick_params(axis="both", direction="in", top=True, right=True, length=3.2, labelsize=8.5)
        ax.text(1759.5, -0.75, r"$B = 5\,\mathrm{T}$", fontsize=8.2, color="#111111", ha="right", va="center")
        ax.text(1689.5, 7.3, r"$\mathrm{AP_S}$", fontsize=8.4, color=col["darkred"], ha="center", va="center")
        ax.text(1708.5, 9.6, r"$\mathrm{AP_T}$", fontsize=8.4, color=col["green"], ha="center", va="center")
        if not is_plus:
            ax.text(1720.0, 7.6, r"$\mathrm{WP_S}$", fontsize=8.0, color=col["darkred"], ha="center", va="center")
        else:
            ax.text(1725.5, 7.4, r"$\mathrm{WP_T}$", fontsize=8.0, color=col["green"], ha="center", va="center")
        ax.text(1738.0, 9.9, r"$\mathrm{X}$", fontsize=9.8, color="#111111", ha="center", va="center")
        ax.text(1755.5, 3.6, r"$\mathrm{U_X}$", fontsize=8.2, color="#111111", ha="center", va="center")
        ax.text(1684.5, -0.75, "激发" + r"$\pi$/探测", fontsize=7.8, color="#111111", ha="left", va="center")
        ax.text(1707.2, -0.75, r"$\sigma^+$" if is_plus else r"$\sigma^-$", fontsize=8.6,
                color=col["red"] if is_plus else col["blue"], ha="left", va="center", fontweight="bold")
        ax.set_xlabel("光子能量 (meV)", fontsize=9.2, labelpad=3)

    ax_cl.set_ylabel(r"$n_\mathrm{e}\ (\times 10^{11}\,\mathrm{cm}^{-2})$", fontsize=9.2, labelpad=4)
    ax_cr.set_yticklabels([])

    cax_c = fig.add_axes([0.165, 0.302, 0.155, 0.008])
    cb_c = fig.colorbar(im_c, cax=cax_c, orientation="horizontal")
    cb_c.set_ticks([-80, -40, 0, 40, 80])
    cb_c.ax.xaxis.set_ticks_position("top")
    cb_c.ax.tick_params(labelsize=8.2, length=2, pad=2)
    cax_c.set_title(r"$\mathrm{d}^2(\Delta R/R_0)/\mathrm{d}V_\mathrm{TG}\mathrm{d}E\ (\mathrm{V}^{-1}\,\mathrm{eV}^{-1})$", fontsize=8.6, pad=11)

    # ===================== Panel d (broken x-axis line plot) =====================
    ax_dl = fig.add_axes([0.506, 0.410, 0.098, 0.220])
    ax_dr = fig.add_axes([0.610, 0.410, 0.098, 0.220])
    for ax in (ax_dl, ax_dr):
        ax._c_red_ref = col["red"]
        ax._c_blue_ref = col["blue"]

    el_d = np.linspace(1691.5, 1707.5, 42)
    er_d = np.linspace(1724.5, 1741.5, 42)

    def lorentz(x, x0, g, a):
        return a * (g ** 2) / ((x - x0) ** 2 + g ** 2)

    y_dl_p = 0.015 - lorentz(el_d, 1694.8, 0.55, 0.18) - lorentz(el_d, 1701.7, 0.62, 0.31)
    y_dl_m = 0.015 - lorentz(el_d, 1695.7, 0.58, 0.29) - lorentz(el_d, 1703.2, 0.60, 0.17)
    y_dr_p = 0.075 - lorentz(er_d, 1732.3, 1.85, 0.42)
    y_dr_m = 0.075 - lorentz(er_d, 1733.3, 1.95, 0.39)

    ax_dl.plot(el_d, y_dl_p, "-o", color=col["red"], ms=3.2, mfc="white", mew=0.9, lw=1.1, label=r"探测 $\sigma^+$")
    ax_dl.plot(el_d, y_dl_m, "-o", color=col["blue"], ms=3.2, mfc="white", mew=0.9, lw=1.1, label=r"探测 $\sigma^-$")
    ax_dr.plot(er_d, y_dr_p, "-o", color=col["red"], ms=3.2, mfc="white", mew=0.9, lw=1.1, label=r"探测 $\sigma^+$")
    ax_dr.plot(er_d, y_dr_m, "-o", color=col["blue"], ms=3.2, mfc="white", mew=0.9, lw=1.1, label=r"探测 $\sigma^-$")

    _draw_zeeman_arrows(ax_dl, 1694.8, 1695.7, -0.40, 0.12, r"$\Delta_\mathrm{Z}(\mathrm{AP_S})$", fontsize=7.9)
    _draw_zeeman_arrows(ax_dl, 1701.7, 1703.2, -0.40, 0.12, r"$\Delta_\mathrm{Z}(\mathrm{AP_T})$", fontsize=7.9)
    _draw_zeeman_arrows(ax_dr, 1732.3, 1733.3, -0.40, 0.12, r"$\Delta_\mathrm{Z}(\mathrm{X})$", fontsize=7.9)

    _draw_bracket(ax_dl, 1694.0, 1696.4, -0.255, 0.022, col["darkred"], r"$\mathrm{AP_S}$", label_y_offset=-0.015, fontsize=8.1)
    _draw_bracket(ax_dl, 1700.9, 1704.0, -0.340, 0.022, col["green"], r"$\mathrm{AP_T}$", label_y_offset=-0.014, fontsize=8.1)
    _draw_bracket(ax_dr, 1731.1, 1734.5, -0.365, 0.020, col["black"], r"$\mathrm{X}$", label_y_offset=-0.012, fontsize=8.3)

    ax_dr.text(1725.3, -0.025, r"$\times \frac{1}{2}$", fontsize=8.8, color="#111111", ha="left", va="center")
    ax_dr.text(1740.8, 0.075, r"$B = 5\,\mathrm{T}$", fontsize=8.0, color="#111111", ha="right", va="center")
    ax_dr.legend(loc="lower right", frameon=False, fontsize=7.5, handletextpad=0.3, labelspacing=0.22, bbox_to_anchor=(1.02, 0.10))

    ax_dl.set_xlim(1691.5, 1707.5)
    ax_dr.set_xlim(1724.5, 1741.5)
    ax_dl.set_ylim(-0.41, 0.12)
    ax_dr.set_ylim(-0.41, 0.12)
    ax_dl.set_xticks([1695, 1705])
    ax_dl.set_xticklabels(["1,695", "1,705"], fontsize=8.2)
    ax_dr.set_xticks([1725, 1735])
    ax_dr.set_xticklabels(["1,725", "1,735"], fontsize=8.2)
    ax_dl.set_yticks([-0.4, -0.2, 0.0])
    ax_dr.set_yticks([-0.4, -0.2, 0.0])
    ax_dr.set_yticklabels([])
    ax_dl.spines["right"].set_visible(False)
    ax_dr.spines["left"].set_visible(False)
    ax_dl.tick_params(axis="both", direction="in", top=True, right=False, length=3, labelsize=8.3)
    ax_dr.tick_params(axis="both", direction="in", top=True, left=False, right=True, length=3, labelsize=8.3)
    _add_break_marks(ax_dl, ax_dr, d=0.024)
    ax_dl.set_ylabel(r"$\Delta R/R_0$", fontsize=9.2, labelpad=3)
    fig.text(0.607, 0.370, "光子能量 (meV)", fontsize=9.2, ha="center", va="center")

    # ===================== Panel e (broken x-axis 2nd deriv) =====================
    ax_el = fig.add_axes([0.506, 0.072, 0.098, 0.220])
    ax_er = fig.add_axes([0.610, 0.072, 0.098, 0.220])
    for ax in (ax_el, ax_er):
        ax._c_red_ref = col["red"]
        ax._c_blue_ref = col["blue"]

    el_e = np.linspace(1705.2, 1723.8, 36)
    er_e = np.linspace(1735.5, 1755.5, 38)

    def wp_prof(x, x1, a1, x2, a2):
        # Smooth Mexican-hat like derivative dip profile
        g1 = a1 * (1.0 - 2.0 * ((x - x1) / 2.2) ** 2) * np.exp(-((x - x1) / 2.2) ** 2)
        g2 = a2 * (1.0 - 2.0 * ((x - x2) / 2.4) ** 2) * np.exp(-((x - x2) / 2.4) ** 2)
        return -(g1 + g2)

    y_el_p = wp_prof(el_e, 1708.8, 16.0, 1715.8, 25.0)
    y_el_m = wp_prof(el_e, 1709.1, 14.0, 1717.5, 14.0)

    def ux_prof(x, x0, a0, x_tail=1738.5):
        tail = 72.0 * np.exp(-np.maximum(x - x_tail, -2.0) / 1.45)
        dip = -a0 * (1.0 - 1.5 * ((x - x0) / 2.8) ** 2) * np.exp(-((x - x0) / 3.4) ** 2)
        return tail + dip

    y_er_p = ux_prof(er_e, 1742.0, 32.0)
    y_er_m = ux_prof(er_e, 1740.8, 18.0)

    ax_el.plot(el_e, y_el_p, "-o", color=col["red"], ms=3.2, mfc="white", mew=0.9, lw=1.1)
    ax_el.plot(el_e, y_el_m, "-o", color=col["blue"], ms=3.2, mfc="white", mew=0.9, lw=1.1)
    ax_er.plot(er_e, y_er_p, "-o", color=col["red"], ms=3.2, mfc="white", mew=0.9, lw=1.1, label=r"探测 $\sigma^+$")
    ax_er.plot(er_e, y_er_m, "-o", color=col["blue"], ms=3.2, mfc="white", mew=0.9, lw=1.1, label=r"探测 $\sigma^-$")

    _draw_zeeman_arrows(ax_el, 1708.8, 1709.5, -44, 52, r"$\Delta_\mathrm{Z}(\mathrm{WP_S})$", fontsize=7.6)
    _draw_zeeman_arrows(ax_el, 1715.8, 1717.5, -44, 52, r"$\Delta_\mathrm{Z}(\mathrm{WP_T})$", fontsize=7.6)
    _draw_zeeman_arrows(ax_er, 1740.8, 1742.0, -44, 52, r"$\Delta_\mathrm{Z}(\mathrm{U_X})$", fontsize=7.6)

    _draw_bracket(ax_el, 1707.2, 1711.2, -21.0, 3.8, col["darkred"], r"$\mathrm{WP_S}$", label_y_offset=-2.5, fontsize=7.9)
    _draw_bracket(ax_el, 1714.4, 1718.6, -33.0, 3.8, col["green"], r"$\mathrm{WP_T}$", label_y_offset=-2.5, fontsize=7.9)
    ax_er.text(1738.8, -32.0, r"$\mathrm{U_X}$", fontsize=8.2, color="#111111", ha="center")

    ax_er.text(1754.8, 38.0, r"$B = 5\,\mathrm{T}$", fontsize=8.0, color="#111111", ha="right", va="center")
    ax_er.legend(loc="lower right", frameon=False, fontsize=7.6, handletextpad=0.3, labelspacing=0.22)

    ax_el.set_xlim(1705.2, 1723.8)
    ax_er.set_xlim(1735.5, 1755.5)
    ax_el.set_ylim(-48, 52)
    ax_er.set_ylim(-48, 52)
    ax_el.set_xticks([1710, 1720])
    ax_el.set_xticklabels(["1,710", "1,720"], fontsize=8.2)
    ax_er.set_xticks([1740, 1750])
    ax_er.set_xticklabels(["1,740", "1,750"], fontsize=8.2)
    ax_el.set_yticks([-40, 0, 40])
    ax_er.set_yticks([-40, 0, 40])
    ax_er.set_yticklabels([])
    ax_el.spines["right"].set_visible(False)
    ax_er.spines["left"].set_visible(False)
    ax_el.tick_params(axis="both", direction="in", top=True, right=False, length=3, labelsize=8.3)
    ax_er.tick_params(axis="both", direction="in", top=True, left=False, right=True, length=3, labelsize=8.3)
    _add_break_marks(ax_el, ax_er, d=0.024)
    ax_el.set_ylabel(r"$\mathrm{d}^2(\Delta R/R_0)/\mathrm{d}V_\mathrm{TG}\mathrm{d}E\ (\mathrm{V}^{-1}\,\mathrm{eV}^{-1})$", fontsize=8.5, labelpad=2)
    fig.text(0.607, 0.032, "光子能量 (meV)", fontsize=9.2, ha="center", va="center")

    # ===================== Panel i (B=0 reflectance broken x-axis) =====================
    ax_il = fig.add_axes([0.785, 0.410, 0.098, 0.220])
    ax_ir = fig.add_axes([0.889, 0.410, 0.098, 0.220])

    el_i = np.linspace(1690.2, 1707.0, 42)
    er_i = np.linspace(1724.5, 1740.0, 40)

    y_il_sig = 0.022 - lorentz(el_i, 1694.8, 0.62, 0.11) - lorentz(el_i, 1701.5, 0.68, 0.35)
    y_il_pi = 0.022 - lorentz(el_i, 1694.8, 0.62, 0.14) - lorentz(el_i, 1701.5, 0.68, 0.26)
    y_ir_sig = 0.075 - lorentz(er_i, 1732.0, 1.95, 0.42)
    y_ir_pi = 0.075 - lorentz(er_i, 1732.0, 1.95, 0.38)

    ax_il.axvline(1694.8, ls="--", lw=0.85, color=col["darkred"], zorder=1)
    ax_il.axvline(1701.5, ls="--", lw=0.85, color=col["green"], zorder=1)
    ax_ir.axvline(1732.0, ls="--", lw=0.85, color="#111111", zorder=1)

    ax_il.plot(el_i, y_il_pi, "-o", color=col["gray"], ms=3.2, mfc="white", mew=0.9, lw=1.0, label=r"激发 $\pi$")
    ax_il.plot(el_i, y_il_sig, "-o", color=col["red"], ms=3.2, mfc="white", mew=0.9, lw=1.1, label=r"激发 $\sigma^+$")
    ax_ir.plot(er_i, y_ir_pi, "-o", color=col["gray"], ms=3.2, mfc="white", mew=0.9, lw=1.0, label=r"激发 $\pi$")
    ax_ir.plot(er_i, y_ir_sig, "-o", color=col["red"], ms=3.2, mfc="white", mew=0.9, lw=1.1, label=r"激发 $\sigma^+$")

    ax_il.text(1692.7, -0.10, r"$\mathrm{AP_S}$", fontsize=8.2, color=col["darkred"], ha="center")
    ax_il.text(1703.8, -0.16, r"$\mathrm{AP_T}$", fontsize=8.2, color=col["green"], ha="center")
    ax_ir.text(1734.8, -0.22, r"$\mathrm{X}$", fontsize=8.8, color="#111111", ha="center")
    ax_ir.text(1725.5, -0.025, r"$\times \frac{1}{2}$", fontsize=8.8, color="#111111", ha="left", va="center")
    ax_ir.text(1739.4, 0.075, r"$B = 0$", fontsize=8.2, color="#111111", ha="right", va="center")
    ax_il.legend(loc="lower left", frameon=False, fontsize=7.6, handletextpad=0.3, labelspacing=0.22)

    ax_il.set_xlim(1690.2, 1707.0)
    ax_ir.set_xlim(1724.5, 1740.0)
    ax_il.set_ylim(-0.41, 0.12)
    ax_ir.set_ylim(-0.41, 0.12)
    ax_il.set_xticks([1690, 1700])
    ax_il.set_xticklabels(["1,690", "1,700"], fontsize=8.2)
    ax_ir.set_xticks([1730, 1740])
    ax_ir.set_xticklabels(["1,730", "1,740"], fontsize=8.2)
    ax_il.set_yticks([-0.4, -0.2, 0.0])
    ax_ir.set_yticks([-0.4, -0.2, 0.0])
    ax_ir.set_yticklabels([])
    ax_il.spines["right"].set_visible(False)
    ax_ir.spines["left"].set_visible(False)
    ax_il.tick_params(axis="both", direction="in", top=True, right=False, length=3, labelsize=8.3)
    ax_ir.tick_params(axis="both", direction="in", top=True, left=False, right=True, length=3, labelsize=8.3)
    _add_break_marks(ax_il, ax_ir, d=0.024)
    ax_il.set_ylabel(r"$\Delta R/R_0$", fontsize=9.2, labelpad=3)
    fig.text(0.886, 0.370, "光子能量 (meV)", fontsize=9.2, ha="center", va="center")

    # ===================== Panel j (B=0 2nd deriv broken x-axis) =====================
    ax_jl = fig.add_axes([0.785, 0.072, 0.098, 0.220])
    ax_jr = fig.add_axes([0.889, 0.072, 0.098, 0.220])

    rng_j = np.random.default_rng(31)
    el_j = np.linspace(1703.2, 1720.8, 30)
    er_j = np.linspace(1734.5, 1750.5, 28)

    y_jl_sig_sm = wp_prof(el_j, 1706.5, 17.0, 1715.5, 29.0)
    y_jl_pi_sm = wp_prof(el_j, 1706.5, 7.0, 1715.5, 19.0)
    y_jr_sig_sm = ux_prof(er_j, 1740.8, 16.0, x_tail=1738.0)
    y_jr_pi_sm = ux_prof(er_j, 1740.8, 14.0, x_tail=1738.0)

    ax_jl.axvline(1706.5, ls="--", lw=0.85, color=col["darkred"], zorder=1)
    ax_jl.axvline(1715.5, ls="--", lw=0.85, color=col["green"], zorder=1)
    ax_jr.axvline(1740.8, ls="--", lw=0.85, color="#111111", zorder=1)

    ax_jl.plot(el_j, y_jl_pi_sm, "-", color=col["gray"], lw=1.0, zorder=2)
    ax_jl.plot(el_j, y_jl_pi_sm + rng_j.normal(0, 3.8, len(el_j)), "o", ms=3.2, mfc="white", mec=col["gray"], mew=0.9, zorder=3)
    ax_jl.plot(el_j, y_jl_sig_sm, "-", color=col["red"], lw=1.1, zorder=2)
    ax_jl.plot(el_j, y_jl_sig_sm + rng_j.normal(0, 3.8, len(el_j)), "o", ms=3.2, mfc="white", mec=col["red"], mew=0.9, zorder=3)

    ax_jr.plot(er_j, y_jr_pi_sm, "-", color=col["gray"], lw=1.0, label=r"激发 $\pi$", zorder=2)
    ax_jr.plot(er_j, y_jr_pi_sm + rng_j.normal(0, 3.8, len(er_j)), "o", ms=3.2, mfc="white", mec=col["gray"], mew=0.9, zorder=3)
    ax_jr.plot(er_j, y_jr_sig_sm, "-", color=col["red"], lw=1.1, label=r"激发 $\sigma^+$", zorder=2)
    ax_jr.plot(er_j, y_jr_sig_sm + rng_j.normal(0, 3.8, len(er_j)), "o", ms=3.2, mfc="white", mec=col["red"], mew=0.9, zorder=3)

    ax_jl.text(1709.0, -24.0, r"$\mathrm{WP_S}$", fontsize=8.0, color=col["darkred"], ha="center")
    ax_jl.text(1718.3, -24.0, r"$\mathrm{WP_T}$", fontsize=8.0, color=col["green"], ha="center")
    ax_jr.text(1744.2, -11.0, r"$\mathrm{U_X}$", fontsize=8.2, color="#111111", ha="center")
    ax_jr.text(1749.8, 38.0, r"$B = 0$", fontsize=8.2, color="#111111", ha="right", va="center")
    ax_jr.legend(loc="lower right", frameon=False, fontsize=7.6, handletextpad=0.3, labelspacing=0.22)

    ax_jl.set_xlim(1703.2, 1720.8)
    ax_jr.set_xlim(1734.5, 1750.5)
    ax_jl.set_ylim(-48, 52)
    ax_jr.set_ylim(-48, 52)
    ax_jl.set_xticks([1705, 1715])
    ax_jl.set_xticklabels(["1,705", "1,715"], fontsize=8.2)
    ax_jr.set_xticks([1740, 1750])
    ax_jr.set_xticklabels(["1,740", "1,750"], fontsize=8.2)
    ax_jl.set_yticks([-40, 0, 40])
    ax_jr.set_yticks([-40, 0, 40])
    ax_jr.set_yticklabels([])
    ax_jl.spines["right"].set_visible(False)
    ax_jr.spines["left"].set_visible(False)
    ax_jl.tick_params(axis="both", direction="in", top=True, right=False, length=3, labelsize=8.3)
    ax_jr.tick_params(axis="both", direction="in", top=True, left=False, right=True, length=3, labelsize=8.3)
    _add_break_marks(ax_jl, ax_jr, d=0.024)
    ax_jl.set_ylabel(r"$\mathrm{d}^2(\Delta R/R_0)/\mathrm{d}V_\mathrm{TG}\mathrm{d}E\ (\mathrm{V}^{-1}\,\mathrm{eV}^{-1})$", fontsize=8.5, labelpad=2)
    fig.text(0.886, 0.032, "光子能量 (meV)", fontsize=9.2, ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
