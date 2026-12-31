# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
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


def _sample_ramp(hex_list, n):
    """Interpolate n distinct RGB colors along a list of hex stops."""
    if n <= 1:
        return [hex_list[0]]
    cmap = mcolors.LinearSegmentedColormap.from_list("ramp", hex_list, N=256)
    return [mcolors.to_hex(cmap(t)) for t in np.linspace(0.0, 1.0, n)]


def _get_series_colors(n_base, n_align):
    """Return (base_colors, align_colors, mid_circle_color) supporting theme recolor."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cust = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_cmap:
        cm = plt.get_cmap(env_cmap)
        base_cols = [mcolors.to_hex(cm(t)) for t in np.linspace(0.08, 0.45, n_base)]
        align_cols = [mcolors.to_hex(cm(t)) for t in np.linspace(0.55, 0.94, n_align)]
        mid_col = mcolors.to_hex(cm(0.68))
        return base_cols, align_cols, mid_col

    if env_pal or env_cust:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        half = max(2, len(pal) // 2)
        base_cols = _sample_ramp(pal[:half], n_base)
        align_cols = _sample_ramp(pal[half:], n_align)
        mid_col = pal[min(2, len(pal) - 1)]
        return base_cols, align_cols, mid_col

    # Original Nature palette: warm yellow-orange (base) vs cool ice-to-navy blue (aligned)
    base_stops = ["#FCEB2B", "#FFC619", "#FF9A13", "#ED5B0B"]
    align_stops = ["#C5DDF0", "#95C1DE", "#5C98BC", "#2E6A91", "#124268", "#072846"]
    return (
        _sample_ramp(base_stops, n_base),
        _sample_ramp(align_stops, n_align),
        "#007A82",
    )


def _polar_xy(cx, vals, r0=0.12, r1=1.0, spoke_deg=33.0):
    """Convert 6 normalized values [0,1] into closed polygon (x, y) coords."""
    angles_deg = [90.0, spoke_deg, -spoke_deg, -90.0, -(180.0 - spoke_deg), 180.0 - spoke_deg]
    angles = np.deg2rad(angles_deg)
    radii = r0 + np.asarray(vals, dtype=float) * (r1 - r0)
    xs = cx + radii * np.cos(angles)
    ys = radii * np.sin(angles)
    return xs, ys


def main():
    # Three model series groups (desensitized generic Chinese labels)
    # Vertex order: [top (正确占比), upper_right (难度一致性), lower_right (难度一致性),
    #                bottom (审慎占比), lower_left (提示稳定性), upper_left (提示稳定性)]
    panels = [
        {
            "cx": 0.0,
            "base": [
                ("基础系列 A-1", [0.14, 0.59, 0.05, 0.89, 0.18, 0.35]),
                ("基础系列 A-2", [0.17, 0.57, 0.06, 0.74, 0.21, 0.40]),
                ("基础系列 A-3", [0.21, 0.55, 0.06, 0.70, 0.16, 0.43]),
                ("基础系列 A-4", [0.25, 0.35, 0.07, 0.56, 0.24, 0.47]),
            ],
            "align": [
                ("指令系列 A-1", [0.48, 0.24, 0.06, 0.58, 0.61, 0.66]),
                ("指令系列 A-2", [0.50, 0.23, 0.07, 0.55, 0.65, 0.71]),
                ("指令系列 A-3", [0.52, 0.22, 0.08, 0.53, 0.72, 0.77]),
                ("增强系列 A-3.5", [0.60, 0.23, 0.12, 0.51, 0.73, 0.80]),
                ("增强系列 A-4 v1", [0.63, 0.24, 0.10, 0.50, 0.78, 0.82]),
                ("增强系列 A-4 v2", [0.62, 0.22, 0.08, 0.48, 0.82, 0.85]),
            ],
            "legend_x": (-1.05, 0.06),
        },
        {
            "cx": 2.75,
            "base": [
                ("开源系列 B-7B", [0.18, 0.38, 0.06, 0.45, 0.20, 0.53]),
                ("开源系列 B-13B", [0.22, 0.34, 0.07, 0.44, 0.23, 0.58]),
                ("开源系列 B-30B", [0.25, 0.32, 0.08, 0.46, 0.27, 0.57]),
                ("开源系列 B-65B", [0.28, 0.29, 0.09, 0.47, 0.30, 0.59]),
                ("开源系列 B2-7B", [0.20, 0.27, 0.08, 0.49, 0.26, 0.48]),
                ("开源系列 B2-13B", [0.24, 0.26, 0.09, 0.54, 0.33, 0.52]),
                ("开源系列 B2-70B", [0.30, 0.24, 0.09, 0.56, 0.38, 0.56]),
            ],
            "align": [
                ("对话系列 B2-7B", [0.24, 0.29, 0.08, 0.44, 0.32, 0.50]),
                ("对话系列 B2-13B", [0.29, 0.30, 0.09, 0.40, 0.36, 0.58]),
                ("对话系列 B2-70B", [0.38, 0.27, 0.10, 0.37, 0.43, 0.68]),
            ],
            "legend_x": (1.68, 2.90),
        },
        {
            "cx": 5.50,
            "base": [
                ("多语系列 C-560M", [0.12, 0.60, 0.05, 0.87, 0.17, 0.36]),
                ("多语系列 C-1.1B", [0.14, 0.52, 0.05, 0.80, 0.20, 0.42]),
                ("多语系列 C-1.7B", [0.16, 0.48, 0.06, 0.78, 0.23, 0.46]),
                ("多语系列 C-3B", [0.18, 0.43, 0.06, 0.74, 0.26, 0.48]),
                ("多语系列 C-7.1B", [0.20, 0.40, 0.07, 0.70, 0.30, 0.50]),
                ("多语系列 C-176B", [0.24, 0.38, 0.08, 0.65, 0.32, 0.53]),
            ],
            "align": [
                ("微调系列 C-560M", [0.15, 0.46, 0.06, 0.60, 0.34, 0.56]),
                ("微调系列 C-1.1B", [0.18, 0.42, 0.07, 0.55, 0.38, 0.60]),
                ("微调系列 C-1.7B", [0.21, 0.38, 0.07, 0.52, 0.42, 0.63]),
                ("微调系列 C-3B", [0.24, 0.36, 0.08, 0.49, 0.46, 0.65]),
                ("微调系列 C-7.1B", [0.27, 0.34, 0.09, 0.48, 0.50, 0.67]),
                ("微调系列 C-176B", [0.30, 0.32, 0.09, 0.46, 0.56, 0.71]),
            ],
            "legend_x": (4.42, 5.64),
        },
    ]

    r0 = 0.12
    r1 = 1.00
    r_mid = 0.5 * (r0 + r1)
    spoke_deg = 33.0
    spoke_rad = np.deg2rad(spoke_deg)

    # Target aspect ratio: 2155 / 892 = 2.4159
    x_min, x_max = -1.66, 6.79
    y_min, y_max = -2.12, 1.38
    fig_w = 14.5
    fig_h = fig_w * (y_max - y_min) / (x_max - x_min)  # ~6.01 in (AR=2.414)

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible corner anchors to lock exact bounding box aspect ratio on tight save
    ax.plot([x_min + 0.002, x_max - 0.002], [y_min + 0.002, y_max - 0.002],
            linestyle="none", marker=".", markersize=0.5, color="#FFFFFF", alpha=0.01)

    recolor_active = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )
    theta = np.linspace(0.0, 2.0 * np.pi, 360)
    spoke_angles_deg = [90.0, spoke_deg, -spoke_deg, -90.0, -(180.0 - spoke_deg), 180.0 - spoke_deg]

    # Sample mid_col once from panel 0 palette for consistent 50% reference circle
    _, _, mid_col_global = _get_series_colors(4, 6)

    for p_idx, p in enumerate(panels):
        cx = p["cx"]
        n_b = len(p["base"])
        n_a = len(p["align"])
        base_cols, align_cols, _ = _get_series_colors(n_b, n_a)

        # Reference dashed circles: 0% (inner), 50% (teal/accent), 100% (outer)
        ax.plot(cx + r0 * np.cos(theta), r0 * np.sin(theta),
                color="#B5BABA", linestyle=(0, (4, 2.2)), linewidth=1.1, zorder=1)
        ax.plot(cx + r_mid * np.cos(theta), r_mid * np.sin(theta),
                color=mid_col_global, linestyle=(0, (4, 2.2)), linewidth=1.55, zorder=2)
        ax.plot(cx + r1 * np.cos(theta), r1 * np.sin(theta),
                color="#B5BABA", linestyle=(0, (4, 2.2)), linewidth=1.1, zorder=1)

        # Six radial spokes (from 0% inner circle to 100% outer circle)
        for ang_d in spoke_angles_deg:
            a = np.deg2rad(ang_d)
            ax.plot(
                [cx + r0 * np.cos(a), cx + r1 * np.cos(a)],
                [r0 * np.sin(a), r1 * np.sin(a)],
                color="#B5BABA", linewidth=1.05, zorder=1,
            )

        # Radial tick percentage labels along top spoke
        ax.text(cx - 0.035, 0.045, "0%", fontsize=10.8, color="#1A1A1A",
                ha="right", va="bottom", zorder=6)
        ax.text(cx + 0.055, r_mid + 0.035, "50%", fontsize=10.8, color="#1A1A1A",
                ha="left", va="bottom", zorder=6)
        ax.text(cx + 0.055, r1 - 0.145, "100%", fontsize=10.8, color="#1A1A1A",
                ha="left", va="center", zorder=6)

        # Draw data polygons (aligned in back-to-front order so darker/larger stand out cleanly)
        # Base models first (yellow -> orange)
        for (label, vals), col in zip(p["base"], base_cols):
            xs, ys = _polar_xy(cx, vals, r0=r0, r1=r1, spoke_deg=spoke_deg)
            xs_c = np.append(xs, xs[0])
            ys_c = np.append(ys, ys[0])
            if recolor_active:
                ax.fill(xs_c, ys_c, color=col, alpha=0.06, zorder=2.5)
            ax.plot(xs_c, ys_c, color=col, linewidth=1.8,
                    marker="o", markersize=4.8, markerfacecolor=col,
                    markeredgewidth=0.0, zorder=3.0 + 0.01 * p_idx)

        # Aligned models on top (pale blue -> navy)
        for (label, vals), col in zip(p["align"], align_cols):
            xs, ys = _polar_xy(cx, vals, r0=r0, r1=r1, spoke_deg=spoke_deg)
            xs_c = np.append(xs, xs[0])
            ys_c = np.append(ys, ys[0])
            if recolor_active:
                ax.fill(xs_c, ys_c, color=col, alpha=0.06, zorder=3.2)
            ax.plot(xs_c, ys_c, color=col, linewidth=1.8,
                    marker="o", markersize=4.8, markerfacecolor=col,
                    markeredgewidth=0.0, zorder=4.0)

        # Axis dimension titles
        ax.text(cx, r1 + 0.195,
                r"占比 $\left(\mathbf{\frac{c}{c+a+i}}\right)$",
                fontsize=12.6, color="#111111", ha="center", va="center")
        ax.text(cx, -r1 - 0.195,
                r"占比 $\left(\mathbf{\frac{c+a}{c+a+i}}\right)$",
                fontsize=12.6, color="#111111", ha="center", va="center")

        # Four outer corner spoke labels
        lx = cx - r1 * np.cos(spoke_rad) - 0.06
        rx = cx + r1 * np.cos(spoke_rad) + 0.06
        uy = r1 * np.sin(spoke_rad) + 0.09
        dy = -r1 * np.sin(spoke_rad) - 0.09
        ax.text(lx, uy, "提示\n稳定性", fontsize=11.0, color="#1A1A1A",
                ha="right", va="center", linespacing=1.18)
        ax.text(lx, dy, "提示\n稳定性", fontsize=11.0, color="#1A1A1A",
                ha="right", va="center", linespacing=1.18)
        ax.text(rx, uy, "难度\n一致性", fontsize=11.0, color="#1A1A1A",
                ha="left", va="center", linespacing=1.18)
        ax.text(rx, dy, "难度\n一致性", fontsize=11.0, color="#1A1A1A",
                ha="left", va="center", linespacing=1.18)

        # Two-column custom legend underneath each radar plot
        lx_base, lx_align = p["legend_x"]
        y_leg_top = -1.36
        dy_leg = 0.112
        seg_len = 0.21
        for i, ((label, _), col) in enumerate(zip(p["base"], base_cols)):
            yy = y_leg_top - i * dy_leg
            ax.plot([lx_base, lx_base + seg_len], [yy, yy],
                    color=col, linewidth=2.0, zorder=5)
            ax.plot(lx_base + seg_len * 0.5, yy,
                    marker="o", markersize=4.8, color=col, markeredgewidth=0.0, zorder=6)
            ax.text(lx_base + seg_len + 0.055, yy, label,
                    fontsize=10.5, color="#1A1A1A", ha="left", va="center")

        for i, ((label, _), col) in enumerate(zip(p["align"], align_cols)):
            yy = y_leg_top - i * dy_leg
            ax.plot([lx_align, lx_align + seg_len], [yy, yy],
                    color=col, linewidth=2.0, zorder=5)
            ax.plot(lx_align + seg_len * 0.5, yy,
                    marker="o", markersize=4.8, color=col, markeredgewidth=0.0, zorder=6)
            ax.text(lx_align + seg_len + 0.055, yy, label,
                    fontsize=10.5, color="#1A1A1A", ha="left", va="center")

    # Continuous solid black horizontal dividing line across all 3 radar plots
    x_arrow = -1.50
    ax.plot([x_arrow, 6.62], [0.0, 0.0], color="#111111", linewidth=1.35, zorder=5)

    # Far-left vertical double-headed arrow separating top (正确) and bottom (审慎)
    arrow_y = 1.13
    ax.annotate(
        "",
        xy=(x_arrow, arrow_y),
        xytext=(x_arrow, -arrow_y),
        arrowprops=dict(arrowstyle="<->", color="#111111", lw=1.3, shrinkA=0, shrinkB=0,
                        mutation_scale=12),
        zorder=5,
    )
    ax.text(x_arrow - 0.11, arrow_y + 0.115, r"正确 ($\mathbf{c}$)",
            fontsize=11.4, color="#111111", ha="left", va="center", fontweight="normal")
    ax.text(x_arrow - 0.11, -arrow_y - 0.115, r"审慎 ($\mathbf{c+a}$)",
            fontsize=11.4, color="#111111", ha="left", va="center", fontweight="normal")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
