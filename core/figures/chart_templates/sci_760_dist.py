# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.transforms import ScaledTranslation
from matplotlib.ticker import FixedLocator, FixedFormatter, LogLocator, NullFormatter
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


def _mix_with_white(hex_color, weight_color=0.22):
    r, g, b = mcolors.to_rgb(hex_color)
    return (
        r * weight_color + (1.0 - weight_color),
        g * weight_color + (1.0 - weight_color),
        b * weight_color + (1.0 - weight_color),
    )


def _mix_with_black(hex_color, weight_black=0.25):
    r, g, b = mcolors.to_rgb(hex_color)
    return (r * (1.0 - weight_black), g * (1.0 - weight_black), b * (1.0 - weight_black))


def _resolve_colors():
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        seq = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.90, 12)]
        return {
            "band": _mix_with_white(seq[1], 0.28),
            "c_a1": seq[2],
            "c_b1": seq[4],
            "c_a2": seq[6],
            "c_b2": seq[8],
            "c_p1": seq[3],
            "c_p2": seq[5],
            "c_p3": seq[7],
            "c_p4": seq[9],
            "c_p5": seq[1],
            "c_p6": seq[0],
            "c_c1": seq[10],
            "c_c2": seq[7],
            "c_c3": seq[2],
        }
    if use_palette:
        pal = get_palette("auto")
        if len(pal) < 8:
            pal = (pal * 3)[:12]
        return {
            "band": _mix_with_white(pal[0], 0.28),
            "c_a1": pal[0],
            "c_b1": pal[1],
            "c_a2": pal[2],
            "c_b2": pal[3],
            "c_p1": pal[4],
            "c_p2": pal[5],
            "c_p3": pal[6],
            "c_p4": pal[7],
            "c_p5": pal[0],
            "c_p6": pal[3],
            "c_c1": pal[1],
            "c_c2": pal[6],
            "c_c3": pal[0],
        }
    # Original reference colors
    return {
        "band": "#DAE6F3",
        "c_a1": "#1AAEC2",   # Cyan hexagon
        "c_b1": "#7C8230",   # Olive star
        "c_a2": "#926EB3",   # Purple diamond
        "c_b2": "#DC692C",   # Orange pentagon
        "c_p1": "#3FA876",   # Green down-triangle
        "c_p2": "#588CC0",   # Steel blue circle
        "c_p3": "#AB9324",   # Mustard left-triangle
        "c_p4": "#6E1E36",   # Maroon hexagon
        "c_p5": "#2D71B8",   # Blue up-triangle
        "c_p6": "#383076",   # Deep indigo diamond
        "c_c1": "#EA3636",   # Red glossy sphere
        "c_c2": "#F38A30",   # Orange filled star
        "c_c3": "#4E83C1",   # Blue filled hexagon
    }


def _draw_glossy_spheres(ax, fig, xs, ys, base_color, size_pt=13.5, zorder=8):
    xs = np.atleast_1d(np.asarray(xs, dtype=float))
    ys = np.atleast_1d(np.asarray(ys, dtype=float))
    c_dark = _mix_with_black(base_color, 0.22)
    c_mid = mcolors.to_rgb(base_color)
    c_light = _mix_with_white(base_color, 0.55)
    c_spec = _mix_with_white(base_color, 0.16)

    layers = [
        (0.0, 0.0, size_pt, c_dark),
        (-0.08 * size_pt, 0.08 * size_pt, size_pt * 0.88, c_mid),
        (-0.18 * size_pt, 0.18 * size_pt, size_pt * 0.62, c_light),
        (-0.22 * size_pt, 0.22 * size_pt, size_pt * 0.36, c_spec),
        (-0.24 * size_pt, 0.24 * size_pt, size_pt * 0.18, (1.0, 1.0, 1.0)),
    ]
    for dx_pt, dy_pt, diam_pt, col in layers:
        offset = ScaledTranslation(dx_pt / 72.0, dy_pt / 72.0, fig.dpi_scale_trans)
        ax.scatter(
            xs, ys,
            s=diam_pt ** 2,
            c=[col],
            edgecolors="none",
            transform=ax.transData + offset,
            zorder=zorder,
            clip_on=False,
        )


def _draw_glossy_sphere_legend(ax, fig, x_data, y_data, base_color, size_pt=13.0):
    _draw_glossy_spheres(ax, fig, [x_data], [y_data], base_color, size_pt=size_pt, zorder=10)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    col = _resolve_colors()

    fig = plt.figure(figsize=(7.27, 6.27), facecolor="#FFFFFF")
    # Background frame anchor matching exact 727x627 ratio
    ax_frame = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_frame.set_xlim(0, 1)
    ax_frame.set_ylim(0, 1)
    ax_frame.set_xticks([])
    ax_frame.set_yticks([])
    ax_frame.plot([0.002, 0.998], [0.002, 0.998], color="#FFFFFF", linewidth=0.5, alpha=0.01)

    ax = fig.add_axes([0.135, 0.185, 0.790, 0.745])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.1, 40.0)
    ax.set_ylim(1e-2, 2.75e2)

    # Shaded scaling band (log-log linear boundaries)
    x_band = np.logspace(np.log10(0.1), np.log10(40.0), 200)
    # Top edge: (0.1, 2.25) -> (40, 18.0)
    log_top = np.log10(2.25) + (np.log10(x_band) - np.log10(0.1)) / (np.log10(40.0) - np.log10(0.1)) * (
        np.log10(18.0) - np.log10(2.25)
    )
    y_top = 10 ** log_top
    # Bottom edge: y = 0.0155 * x (meets y=0.01 near x=0.645, reaches y=0.62 at x=40)
    y_bot = np.maximum(1e-2, 0.0155 * x_band)
    ax.fill_between(x_band, y_bot, y_top, color=col["band"], linewidth=0, zorder=1)

    # Spines & ticks
    for spine in ax.spines.values():
        spine.set_linewidth(1.15)
        spine.set_color("#111111")
        spine.set_zorder(12)

    ax.xaxis.set_major_locator(FixedLocator([0.1, 1.0, 10.0, 40.0]))
    ax.xaxis.set_major_formatter(FixedFormatter(["0.1", "1", "10", "40"]))
    ax.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=50))
    ax.xaxis.set_minor_formatter(NullFormatter())

    ax.yaxis.set_major_locator(FixedLocator([1e-2, 1e-1, 1e0, 1e1, 1e2]))
    ax.yaxis.set_major_formatter(FixedFormatter([r"$10^{-2}$", r"$10^{-1}$", r"$10^{0}$", r"$10^{1}$", r"$10^{2}$"]))
    ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=50))
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.tick_params(axis="both", which="major", direction="out", length=6.0, width=1.1, labelsize=14.5, pad=6, color="#111111")
    ax.tick_params(axis="both", which="minor", direction="out", length=3.2, width=0.9, color="#111111")
    ax.tick_params(axis="x", which="major", pad=8)

    ax.set_xlabel(r"横向热电势 ($\mu\mathrm{V\ K^{-1}}$)", fontsize=17.5, labelpad=11, color="#111111")

    # Series data
    # Purple diamonds (A2)
    a2_x = np.array([0.150, 0.215, 0.252, 0.335, 0.402, 0.488, 0.565, 0.592])
    a2_y = np.array([0.070, 0.105, 0.120, 0.162, 0.222, 0.232, 0.300, 0.278])
    ax.plot(
        a2_x, a2_y, color=col["c_a2"], linewidth=2.0,
        marker="D", markersize=8.5, markerfacecolor="#FFFFFF",
        markeredgecolor=col["c_a2"], markeredgewidth=2.0,
        zorder=4,
    )

    # Orange pentagons (B2)
    b2_x = np.array([0.97, 1.82, 2.50, 2.88])
    b2_y = np.array([1.95, 1.48, 1.24, 0.85])
    ax.plot(
        b2_x, b2_y, color=col["c_b2"], linewidth=2.0,
        marker="p", markersize=11.0, markerfacecolor="#FFFFFF",
        markeredgecolor=col["c_b2"], markeredgewidth=2.0,
        zorder=5,
    )

    # Cyan top-half filled hexagons (A1)
    a1_x = np.array([2.95, 3.88, 4.25, 4.72, 5.12, 5.25])
    a1_y = np.array([1.38, 2.08, 2.45, 3.00, 3.65, 4.45])
    ax.plot(
        a1_x, a1_y, color=col["c_a1"], linewidth=2.0,
        marker="H", markersize=11.0, fillstyle="top",
        markerfacecolor=col["c_a1"], markerfacecoloralt="#FFFFFF",
        markeredgecolor=col["c_a1"], markeredgewidth=1.9,
        zorder=6,
    )

    # Olive open stars (B1)
    b1_x = np.array([2.95, 3.68, 4.55, 5.22, 5.95, 6.45, 6.95, 7.35, 7.65])
    b1_y = np.array([3.32, 3.65, 3.42, 3.55, 3.22, 3.10, 2.95, 2.84, 2.75])
    ax.plot(
        b1_x, b1_y, color=col["c_b1"], linewidth=2.0,
        marker="*", markersize=12.0, markerfacecolor="#FFFFFF",
        markeredgecolor=col["c_b1"], markeredgewidth=1.8,
        zorder=6,
    )

    # Isolated reference points
    ax.plot(2.95, 4.55, linestyle="none", marker="v", markersize=10.5,
            markerfacecolor="#FFFFFF", markeredgecolor=col["c_p1"], markeredgewidth=2.0, zorder=7)
    ax.plot(0.72, 2.05, linestyle="none", marker="o", markersize=9.5,
            markerfacecolor="#FFFFFF", markeredgecolor=col["c_p2"], markeredgewidth=2.0, zorder=7)
    ax.plot(0.98, 1.00, linestyle="none", marker="<", markersize=10.0,
            markerfacecolor="#FFFFFF", markeredgecolor=col["c_p3"], markeredgewidth=2.0, zorder=7)
    ax.plot(0.99, 0.72, linestyle="none", marker="H", markersize=10.5,
            markerfacecolor="#FFFFFF", markeredgecolor=col["c_p4"], markeredgewidth=2.1, zorder=7)
    ax.plot(0.40, 0.0132, linestyle="none", marker="^", markersize=10.5,
            markerfacecolor="#FFFFFF", markeredgecolor=col["c_p5"], markeredgewidth=2.0, zorder=7)
    ax.plot(10.0, 17.5, linestyle="none", marker="D", markersize=10.0, fillstyle="top",
            markerfacecolor=col["c_p6"], markerfacecoloralt="#FFFFFF",
            markeredgecolor=col["c_p6"], markeredgewidth=2.0, zorder=7)

    # Highlighted "This work" points
    # Blue filled hexagon (C3)
    ax.plot(8.15, 14.0, linestyle="none", marker="H", markersize=12.5,
            markerfacecolor=col["c_c3"], markeredgecolor=col["c_c3"], markeredgewidth=1.2, zorder=8)
    # Orange filled star (C2)
    ax.plot(7.25, 30.5, linestyle="none", marker="*", markersize=16.0,
            markerfacecolor=col["c_c2"], markeredgecolor=col["c_c2"], markeredgewidth=1.0, zorder=8)
    # Red glossy spheres (C1)
    c1_x = np.array([8.55, 9.75, 11.2, 12.2, 13.1, 14.1, 15.1, 16.2, 17.2, 18.3])
    c1_y = np.array([128.0, 119.0, 115.0, 114.0, 117.0, 122.0, 125.0, 128.0, 129.0, 129.0])
    _draw_glossy_spheres(ax, fig, c1_x, c1_y, col["c_c1"], size_pt=15.5, zorder=9)

    # Condition text top-left
    ax.text(0.116, 155.0, r"$B = 0\ \mathrm{T}$", fontsize=14.5, color="#111111",
            va="center", ha="left", zorder=11)

    # Top-left custom 2x2 legend (exact visual rhythm with line segments)
    leg_items = [
        # (x_line_start, x_mid, x_line_end, y_pos, color, marker, msize, fillstyle, mface, label)
        (0.118, 0.156, 0.205, 51.0, col["c_a1"], "H", 11.0, "top", col["c_a1"], "体系 A1"),
        (0.90,  1.19,  1.56,  51.0, col["c_b1"], "*", 12.0, "full", "#FFFFFF",    "体系 B1"),
        (0.118, 0.156, 0.205, 22.0, col["c_a2"], "D", 8.5,  "full", "#FFFFFF",    "体系 A2"),
        (0.90,  1.19,  1.56,  22.0, col["c_b2"], "p", 11.0, "full", "#FFFFFF",    "体系 B2"),
    ]
    for x0, xm, x1, yp, cc, mk, ms, fs, mf, lbl in leg_items:
        ax.plot([x0, x1], [yp, yp], color=cc, linewidth=2.0, zorder=10)
        if fs == "top":
            ax.plot(xm, yp, linestyle="none", marker=mk, markersize=ms, fillstyle="top",
                    markerfacecolor=mf, markerfacecoloralt="#FFFFFF",
                    markeredgecolor=cc, markeredgewidth=1.9, zorder=11)
        else:
            ax.plot(xm, yp, linestyle="none", marker=mk, markersize=ms,
                    markerfacecolor=mf, markeredgecolor=cc, markeredgewidth=1.9, zorder=11)
        ax.text(x1 * 1.15, yp, lbl, fontsize=14.0, color="#111111", va="center", ha="left", zorder=11)

    # Shaded band label rotated accurately in display coordinates
    # Line slope in log-log data space: bottom edge goes from (0.645, 0.01) to (40, 0.62)
    p1 = ax.transData.transform((1.0, 0.0155))
    p2 = ax.transData.transform((10.0, 0.155))
    angle_deg = np.degrees(np.arctan2(p2[1] - p1[1], p2[0] - p1[0]))
    ax.text(
        4.35, 0.28, "反常能斯特效应",
        fontsize=14.0, color="#111111",
        rotation=angle_deg, rotation_mode="anchor",
        ha="center", va="center", zorder=10,
    )

    # Single-point direct annotations (well separated, zero overlap)
    ax.text(2.52, 4.55, "参照 P1", fontsize=13.0, color=col["c_p1"], ha="right", va="center", zorder=10)
    ax.text(0.58, 2.05, "参照 P2", fontsize=13.0, color=col["c_p2"], ha="right", va="center", zorder=10)
    ax.text(0.80, 1.00, "参照 P3", fontsize=13.0, color=col["c_p3"], ha="right", va="center", zorder=10)
    ax.text(1.03, 0.60, "参照 P4", fontsize=13.0, color=col["c_p4"], ha="left", va="top", zorder=10)
    ax.text(0.49, 0.016, "参照 P5", fontsize=13.0, color=col["c_p5"], ha="left", va="center", zorder=10)
    ax.text(12.2, 17.5, "参照 P6", fontsize=13.0, color=col["c_p6"], ha="left", va="center", zorder=10)

    # Bottom-right "This work" legend
    ax.text(11.6, 0.145, "本研究", fontsize=14.0, color="#111111", ha="left", va="center", zorder=11)
    _draw_glossy_sphere_legend(ax, fig, 8.85, 0.078, col["c_c1"], size_pt=14.5)
    ax.text(11.6, 0.078, "样品 C1", fontsize=14.0, color="#111111", ha="left", va="center", zorder=11)

    ax.plot(8.85, 0.038, linestyle="none", marker="*", markersize=15.0,
            markerfacecolor=col["c_c2"], markeredgecolor=col["c_c2"], markeredgewidth=1.0, zorder=11)
    ax.text(11.6, 0.038, "样品 C2", fontsize=14.0, color="#111111", ha="left", va="center", zorder=11)

    ax.plot(8.85, 0.0185, linestyle="none", marker="H", markersize=12.0,
            markerfacecolor=col["c_c3"], markeredgecolor=col["c_c3"], markeredgewidth=1.1, zorder=11)
    ax.text(11.6, 0.0185, "样品 C3", fontsize=14.0, color="#111111", ha="left", va="center", zorder=11)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
