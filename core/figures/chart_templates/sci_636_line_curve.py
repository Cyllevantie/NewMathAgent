# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Polygon
import numpy as np
from scipy.interpolate import PchipInterpolator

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


def _smooth_curve(pts, n=240):
    arr = np.asarray(pts, dtype=float)
    t = np.linspace(0.0, 1.0, len(arr))
    ts = np.linspace(0.0, 1.0, n)
    xs = PchipInterpolator(t, arr[:, 0])(ts)
    ys = PchipInterpolator(t, arr[:, 1])(ts)
    return xs, ys


def _blend_white(hex_color, alpha):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(rgb * alpha + (1.0 - alpha))


def _resolve_colors():
    custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if custom or pal_name:
        pal = get_palette("auto")
        c_alloy = pal[0]
        c_stiff = pal[1 % len(pal)]
        c_flex = pal[2 % len(pal)]
        c_region = _blend_white(pal[0], 0.20)
        c_arrow_l = _blend_white(pal[1 % len(pal)], 0.55)
        c_arrow_r = pal[2 % len(pal)]
        return c_alloy, c_stiff, c_flex, c_region, c_arrow_l, c_arrow_r
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_alloy = mcolors.to_hex(cmap(0.85))
        c_stiff = mcolors.to_hex(cmap(0.50))
        c_flex = mcolors.to_hex(cmap(0.20))
        c_region = _blend_white(cmap(0.35), 0.22)
        c_arrow_l = mcolors.to_hex(cmap(0.25))
        c_arrow_r = mcolors.to_hex(cmap(0.80))
        return c_alloy, c_stiff, c_flex, c_region, c_arrow_l, c_arrow_r

    return "#F20505", "#F2AA44", "#3B9B80", "#E0E1E1", "#C6C7CA", "#7AAFFF"


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_alloy, c_stiff, c_flex, c_region, c_arrow_l, c_arrow_r = _resolve_colors()

    # Exact aspect ratio matching reference image (757 x 827, AR = 0.9154)
    fig = plt.figure(figsize=(5.80, 6.336), dpi=240, facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact figure aspect ratio with bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    ax = fig.add_axes([0.160, 0.145, 0.775, 0.675])
    ax.set_facecolor("#FFFFFF")

    x_min, x_max = 0.0, 10.0
    y_min, y_max = 0.0, 2.25
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)

    # Panel label (top-left)
    fig.text(
        0.068,
        0.935,
        "b",
        fontsize=17,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # Shaded L-shaped background region ("高强且刚性" + "低强且柔性")
    bound_pts = [
        (2.53, 2.25),
        (2.57, 1.85),
        (2.67, 1.48),
        (2.87, 1.18),
        (3.16, 0.96),
        (3.55, 0.79),
        (4.08, 0.66),
        (4.78, 0.56),
        (5.65, 0.49),
        (6.75, 0.445),
        (8.10, 0.425),
        (10.0, 0.415),
    ]
    bx, by = _smooth_curve(bound_pts, n=260)
    poly_xy = np.vstack([[0.0, 0.0], [10.0, 0.0], np.column_stack([bx[::-1], by[::-1]]), [0.0, 2.25]])
    ax.add_patch(Polygon(poly_xy, closed=True, facecolor=c_region, edgecolor="none", zorder=1))

    # --- Group 1: Stiff alloys (amber/orange) ---
    stiff_curves = [
        # 弹簧钢
        (
            [(0.0, 0.0), (0.18, 0.38), (0.37, 0.79), (0.56, 1.18), (0.63, 1.32), (0.69, 1.365)],
            [(0.69, 1.365), (0.80, 1.392), (0.93, 1.406), (1.03, 1.412)],
        ),
        # 钛合金
        (
            [(0.0, 0.0), (0.28, 0.25), (0.58, 0.53), (0.85, 0.78), (0.99, 0.90), (1.06, 0.928)],
            [(1.06, 0.928), (1.28, 0.938), (1.55, 0.935), (1.83, 0.926)],
        ),
        # 铝合金
        (
            [(0.0, 0.0), (0.15, 0.12), (0.32, 0.26), (0.47, 0.375), (0.54, 0.408)],
            [(0.54, 0.408), (0.65, 0.422), (0.82, 0.428)],
        ),
        # 镁合金
        (
            [(0.0, 0.0), (0.12, 0.07), (0.24, 0.135), (0.36, 0.175), (0.45, 0.192)],
            [(0.45, 0.192), (0.63, 0.205), (0.85, 0.212), (1.06, 0.213)],
        ),
    ]
    for solid_pts, dash_pts in stiff_curves:
        sx, sy = _smooth_curve(solid_pts, n=120)
        dx, dy = _smooth_curve(dash_pts, n=60)
        ax.plot(sx, sy, color=c_stiff, lw=2.3, solid_capstyle="round", zorder=3)
        ax.plot(dx, dy, color=c_stiff, lw=1.7, ls=(0, (3.2, 2.0)), dash_capstyle="round", zorder=3)

    # --- Group 2: Flexible polymers & composites (teal/green) ---
    flex_curves = [
        # 层压纤维
        (
            [(0.0, 0.0), (0.42, 0.08), (0.88, 0.165), (1.32, 0.245), (1.66, 0.305)],
            [(1.66, 0.305), (1.86, 0.338), (2.06, 0.355)],
        ),
        # 复合材料 (FRP)
        (
            [(0.0, 0.0), (0.45, 0.055), (0.95, 0.105), (1.38, 0.135), (1.58, 0.142)],
            [(1.58, 0.142), (1.80, 0.144), (2.03, 0.140)],
        ),
        # PEEK
        (
            [(0.0, 0.0), (0.9, 0.026), (1.8, 0.052), (2.8, 0.077), (3.8, 0.094), (4.65, 0.100)],
            [(4.65, 0.100), (5.55, 0.101), (6.52, 0.100)],
        ),
        # PPS
        (
            [(0.0, 0.0), (0.8, 0.020), (1.6, 0.039), (2.5, 0.057), (3.45, 0.071)],
            [(3.45, 0.071), (4.9, 0.075), (6.72, 0.074)],
        ),
    ]
    for solid_pts, dash_pts in flex_curves:
        sx, sy = _smooth_curve(solid_pts, n=120)
        dx, dy = _smooth_curve(dash_pts, n=60)
        ax.plot(sx, sy, color=c_flex, lw=2.0, solid_capstyle="round", zorder=3)
        ax.plot(dx, dy, color=c_flex, lw=1.65, ls=(0, (3.2, 2.0)), dash_capstyle="round", zorder=3)

    # --- Group 3: Target dual-phase alloy hysteresis loops (bright red) ---
    wire_load = [
        (0.0, 0.0), (1.0, 0.088), (2.0, 0.220), (3.0, 0.395), (4.0, 0.610),
        (5.0, 0.875), (6.0, 1.175), (7.0, 1.495), (7.75, 1.735), (8.07, 1.825),
    ]
    wire_unload = [
        (8.07, 1.825), (7.65, 1.630), (6.90, 1.295), (6.05, 0.945), (5.15, 0.640),
        (4.25, 0.415), (3.30, 0.245), (2.30, 0.125), (1.20, 0.048), (0.0, 0.0),
    ]
    wire_dash = [(8.07, 1.825), (8.32, 1.855), (8.64, 1.868), (8.98, 1.872)]

    plate_load = [
        (0.0, 0.0), (1.0, 0.072), (2.0, 0.165), (3.0, 0.285), (4.0, 0.435),
        (5.0, 0.610), (6.0, 0.805), (7.0, 1.028), (7.75, 1.215), (8.16, 1.312),
    ]
    plate_unload = [
        (8.16, 1.312), (7.65, 1.105), (6.80, 0.835), (5.85, 0.590), (4.85, 0.395),
        (3.80, 0.248), (2.75, 0.135), (1.60, 0.056), (0.0, 0.0),
    ]
    plate_dash = [(8.16, 1.312), (8.36, 1.324), (8.62, 1.328)]

    for pts in (wire_load, wire_unload, plate_load, plate_unload):
        xs, ys = _smooth_curve(pts, n=220)
        ax.plot(xs, ys, color=c_alloy, lw=2.05, solid_capstyle="round", zorder=4)
    for pts in (wire_dash, plate_dash):
        xs, ys = _smooth_curve(pts, n=60)
        ax.plot(xs, ys, color=c_alloy, lw=1.9, ls=(0, (3.2, 2.0)), dash_capstyle="round", zorder=4)

    # --- Text annotations ---
    halo = [pe.withStroke(linewidth=2.6, foreground="#FFFFFF")]
    halo_grey = [pe.withStroke(linewidth=2.4, foreground=c_region)]

    # Corner regime labels
    ax.text(
        0.92, 2.04, "高强\n且刚性",
        fontsize=10.5, color="#000000", ha="center", va="center",
        linespacing=1.18, path_effects=halo, zorder=6,
    )
    ax.text(
        9.05, 2.03, "高强\n且柔性",
        fontsize=10.5, color="#000000", ha="center", va="center",
        linespacing=1.18, zorder=6,
    )
    ax.text(
        9.05, 0.18, "低强\n且柔性",
        fontsize=10.5, color="#000000", ha="center", va="center",
        linespacing=1.18, path_effects=halo, zorder=6,
    )

    # Stiff material labels (rotated along curves)
    ax.text(1.22, 1.56, "弹簧钢", fontsize=10.5, color="#000000", rotation=49,
            ha="center", va="center", zorder=6)
    ax.text(1.30, 1.09, "钛合金", fontsize=10.5, color="#000000", rotation=41,
            ha="center", va="center", zorder=6)
    ax.text(1.28, 0.67, "铝合金", fontsize=10.5, color="#000000", rotation=38,
            ha="center", va="center", zorder=6)
    ax.text(1.33, 0.39, "镁合金", fontsize=10.2, color="#000000", rotation=36,
            ha="center", va="center", zorder=6)

    # Flexible material labels
    ax.text(2.82, 0.58, "层压纤维", fontsize=10.2, color="#000000", rotation=36,
            ha="center", va="center", zorder=6)

    # FRP / 复合材料 with arrow pointing from dashed curve tip
    ax.annotate(
        "",
        xy=(3.68, 0.165),
        xytext=(1.96, 0.140),
        arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.36", color="#2B2B2B", lw=1.15),
        zorder=5,
    )
    ax.text(4.56, 0.20, "复合材料", fontsize=9.8, color="#000000", rotation=30,
            ha="center", va="center", path_effects=halo_grey, zorder=6)

    ax.text(6.14, 0.24, "PEEK", fontsize=10.0, color="#000000", rotation=38,
            ha="center", va="center", path_effects=halo_grey, zorder=6)
    ax.text(7.15, 0.21, "PPS", fontsize=10.0, color="#000000", rotation=38,
            ha="center", va="center", path_effects=halo_grey, zorder=6)

    # Target alloy labels
    ax.text(6.10, 1.77, "新型双相合金", fontsize=11.0, color="#000000",
            ha="center", va="center", zorder=6)
    ax.text(8.88, 1.73, "(丝材)", fontsize=10.8, color="#000000",
            ha="center", va="center", zorder=6)
    ax.text(8.88, 1.48, r"$\sigma_{\mathrm{y}} \approx 1.8$ GPa" + "\n" + r"$\varepsilon_{\mathrm{re}} \approx 8\%$",
            fontsize=10.4, color="#000000", ha="center", va="center", linespacing=1.22, zorder=6)

    ax.text(8.88, 1.20, "(板材)", fontsize=10.8, color="#000000",
            ha="center", va="center", zorder=6)
    ax.text(8.88, 0.96, r"$\sigma_{\mathrm{y}} \approx 1.3$ GPa" + "\n" + r"$\varepsilon_{\mathrm{re}} \approx 8\%$",
            fontsize=10.4, color="#000000", ha="center", va="center", linespacing=1.22, zorder=6)

    # --- Axes styling & ticks ---
    ax.set_xticks([0, 2, 4, 6, 8, 10])
    ax.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax.set_yticklabels(["0", "0.5", "1.0", "1.5", "2.0"])
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.0,
        width=1.05,
        color="#000000",
        labelsize=10.5,
        pad=4.0,
        top=True,
        right=False,
        labeltop=False,
        labelright=False,
    )
    ax.tick_params(axis="x", which="major", top=True, length=4.0, width=1.05)

    for spine in ax.spines.values():
        spine.set_color("#000000")
        spine.set_linewidth(1.1)

    ax.set_xlabel(r"应变, $\varepsilon$ (%)", fontsize=11.5, color="#000000", labelpad=6.0)
    ax.set_ylabel(r"应力, $\sigma$ (GPa)", fontsize=11.5, color="#000000", labelpad=8.0)

    # "低强" / "高强" vertical indicators aligned along the left edge
    fig.text(
        0.071,
        0.195,
        "低强",
        fontsize=11.0,
        color="#000000",
        rotation=90,
        ha="center",
        va="center",
    )
    fig.text(
        0.071,
        0.770,
        "高强",
        fontsize=11.0,
        color="#000000",
        rotation=90,
        ha="center",
        va="center",
    )

    # --- Top gradient double-headed arrow ("刚性" <---> "柔性") ---
    arrow_y = 0.855
    x0_fig, x1_fig = 0.145, 0.942
    grad_cmap = mcolors.LinearSegmentedColormap.from_list("stiff_flex", [c_arrow_l, c_arrow_r])
    n_seg = 120
    xs_arr = np.linspace(x0_fig, x1_fig, n_seg + 1)
    for i in range(n_seg):
        col = grad_cmap(i / (n_seg - 1))
        fig.lines.append(
            plt.Line2D(
                [xs_arr[i], xs_arr[i + 1]],
                [arrow_y, arrow_y],
                transform=fig.transFigure,
                color=col,
                lw=2.6,
                solid_capstyle="butt",
                zorder=5,
            )
        )

    # Arrowheads at both ends
    head_l = FancyArrowPatch(
        (x0_fig + 0.015, arrow_y),
        (x0_fig - 0.028, arrow_y),
        transform=fig.transFigure,
        arrowstyle="-|>,head_width=4.6,head_length=7.0",
        color=c_arrow_l,
        lw=0.0,
        mutation_scale=1.0,
        zorder=6,
    )
    head_r = FancyArrowPatch(
        (x1_fig - 0.015, arrow_y),
        (x1_fig + 0.028, arrow_y),
        transform=fig.transFigure,
        arrowstyle="-|>,head_width=4.6,head_length=7.0",
        color=c_arrow_r,
        lw=0.0,
        mutation_scale=1.0,
        zorder=6,
    )
    fig.patches.extend([head_l, head_r])

    fig.text(0.165, 0.880, "刚性", fontsize=11.0, color="#000000", ha="left", va="center")
    fig.text(0.928, 0.880, "柔性", fontsize=11.0, color="#000000", ha="right", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
