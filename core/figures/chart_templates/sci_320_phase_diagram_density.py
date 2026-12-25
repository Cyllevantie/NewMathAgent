import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.lines as mlines
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

SQRT3_2 = np.sqrt(3.0) / 2.0


def ternary_to_xy(target, nontarget, contam):
    """Sub-triangle mapping: target in [40, 100], nontarget in [0, 60], contam in [0, 60]."""
    t = (np.asarray(target, dtype=float) - 40.0) / 60.0
    c = np.asarray(contam, dtype=float) / 60.0
    # At height y = t * SQRT3_2, left edge is x = t * 0.5, right edge is x = 1 - t * 0.5
    x = c + 0.5 * t
    y = t * SQRT3_2
    return x, y


def get_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    use_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference palette for top composition swatches (13 items)
    ref_swatches = [
        "#A6CEE3",  # row1 col1
        "#33A02C",  # row1 col2
        "#F1EEF6",  # row1 col3
        "#DF65B0",  # row1 col4
        "#980043",  # row1 col5
        "#1F78B4",  # row2 col1
        "#FB9A99",  # row2 col2
        "#D7B5D8",  # row2 col3
        "#DD1C77",  # row2 col4
        "#4D4D4D",  # row2 col5
        "#B2DF8A",  # row3 col1
        "#E31A1C",  # row3 col2
        "#C994C7",  # row3 col3
    ]
    # Exact Okabe-Ito-style colors for the 5 ternary bale categories
    ref_series = {
        "hdpe": "#0072B2",
        "pp": "#D55E00",
        "film": "#CC79A7",
        "m37": "#009E73",
        "mixed": "#009E73",
    }

    if use_theme:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:8]
        # Distinct series colors from active palette
        series = {
            "hdpe": pal[0],
            "pp": pal[1],
            "film": pal[2],
            "m37": pal[3],
            "mixed": pal[4 % len(pal)],
        }
        # Map top legend swatches through palette / optional cmap for clear theme shift
        if use_cmap:
            cmap = plt.get_cmap(use_cmap)
            swatches = [
                matplotlib.colors.to_hex(cmap(v))
                for v in np.linspace(0.08, 0.92, len(ref_swatches))
            ]
        else:
            swatches = [pal[i % len(pal)] for i in range(len(ref_swatches))]
        return swatches, series, True

    if use_cmap:
        cmap = plt.get_cmap(use_cmap)
        vals = np.linspace(0.10, 0.90, 5)
        series = {
            "hdpe": matplotlib.colors.to_hex(cmap(vals[0])),
            "pp": matplotlib.colors.to_hex(cmap(vals[1])),
            "film": matplotlib.colors.to_hex(cmap(vals[2])),
            "m37": matplotlib.colors.to_hex(cmap(vals[3])),
            "mixed": matplotlib.colors.to_hex(cmap(vals[4])),
        }
        swatches = [
            matplotlib.colors.to_hex(cmap(v))
            for v in np.linspace(0.08, 0.92, len(ref_swatches))
        ]
        return swatches, series, True

    return ref_swatches, ref_series, False


def build_figure():
    swatches, series_colors, _ = get_colors()

    # Target reference aspect ratio: 1151 / 937 = 1.2284
    fig = plt.figure(figsize=(9.60, 8.20), facecolor="#FFFFFF")

    # Main ternary axes sized to fill canvas vertically and match reference ratio
    ax = fig.add_axes([0.075, 0.085, 0.720, 0.740])
    ax.set_facecolor("#FFFFFF")
    ax.set_aspect("equal")
    ax.axis("off")

    # Slight padding so edge markers and labels are never clipped
    ax.set_xlim(-0.11, 1.11)
    ax.set_ylim(-0.105, SQRT3_2 + 0.060)

    # Panel label 'c' aligned top-left level with the top vertex
    fig.text(
        0.032,
        0.790,
        "c",
        fontsize=20,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # --- Top composition swatch legend (5 cols x 3 rows) ---
    top_ax = fig.add_axes([0.085, 0.855, 0.675, 0.125])
    top_ax.set_xlim(0, 1)
    top_ax.set_ylim(0, 1)
    top_ax.axis("off")

    # (col, row, swatch_idx, label)
    top_items = [
        (0, 0, 0, "轻质膜料"),
        (1, 0, 1, "刚性材料B"),
        (2, 0, 2, "纤维织物"),
        (3, 0, 3, "金属残渣"),
        (4, 0, 4, "复合杂件"),
        (0, 1, 5, "高密材料A"),
        (1, 1, 6, "聚酯材料C"),
        (2, 1, 7, "纸质碎屑"),
        (3, 1, 8, "橡胶弹性体"),
        (4, 1, 9, "多层覆合材"),
        (0, 2, 10, "柔性膜料B"),
        (1, 2, 11, "其他组分"),
        (2, 2, 12, "机电残余"),
    ]
    col_xs = [0.010, 0.195, 0.398, 0.588, 0.790]
    row_ys = [0.73, 0.40, 0.07]
    # Keep swatches visually square given top_ax physical dimensions
    sw_h = 0.22
    top_w_in = 0.675 * 9.60
    top_h_in = 0.125 * 8.20
    sw_w = sw_h * (top_h_in / top_w_in)
    for c_idx, r_idx, s_idx, label in top_items:
        x0 = col_xs[c_idx]
        y0 = row_ys[r_idx]
        rect = mpatches.Rectangle(
            (x0, y0),
            sw_w,
            sw_h,
            facecolor=swatches[s_idx],
            edgecolor="none",
            transform=top_ax.transAxes,
        )
        top_ax.add_patch(rect)
        top_ax.text(
            x0 + sw_w + 0.012,
            y0 + sw_h * 0.48,
            label,
            fontsize=11.8,
            color="#111111",
            ha="left",
            va="center",
        )

    # --- Ternary internal gridlines ---
    grid_kw = dict(color="#D4D4D4", linewidth=1.3, zorder=1, solid_capstyle="round")
    for val in (60.0, 80.0):
        # Constant target polymer (horizontal)
        x1, y1 = ternary_to_xy(val, 100.0 - val, 0.0)
        x2, y2 = ternary_to_xy(val, 0.0, 100.0 - val)
        ax.plot([x1, x2], [y1, y2], **grid_kw)

    for nt in (20.0, 40.0):
        # Constant non-target polymer
        x1, y1 = ternary_to_xy(100.0 - nt, nt, 0.0)
        x2, y2 = ternary_to_xy(40.0, nt, 60.0 - nt)
        ax.plot([x1, x2], [y1, y2], **grid_kw)

    for ct in (20.0, 40.0):
        # Constant contamination
        x1, y1 = ternary_to_xy(100.0 - ct, 0.0, ct)
        x2, y2 = ternary_to_xy(40.0, 60.0 - ct, ct)
        ax.plot([x1, x2], [y1, y2], **grid_kw)

    # --- Outer thick triangle frame ---
    vx, vy = ternary_to_xy([40.0, 100.0, 40.0], [60.0, 0.0, 0.0], [0.0, 0.0, 60.0])
    ax.plot(
        np.append(vx, vx[0]),
        np.append(vy, vy[0]),
        color="#000000",
        linewidth=2.8,
        solid_joinstyle="miter",
        zorder=2,
    )

    # --- Vertex & edge tick labels ---
    tick_fs = 13.5
    # Non-target polymer (%) along left edge: 0 (top) -> 60 (bottom-left)
    for nt_val in (0, 20, 40, 60):
        px, py = ternary_to_xy(100.0 - nt_val, nt_val, 0.0)
        dx = -0.042 if nt_val == 0 else -0.025
        dy = 0.012 if nt_val == 0 else 0.008
        ha = "right"
        va = "center"
        if nt_val == 60:
            dx, dy = -0.018, 0.008
        ax.text(px + dx, py + dy, f"{nt_val}", fontsize=tick_fs, color="#111111", ha=ha, va=va)

    # Target polymer (%) along right edge: 40 (bottom-right) -> 100 (top)
    for t_val in (40, 60, 80, 100):
        px, py = ternary_to_xy(t_val, 0.0, 100.0 - t_val)
        dx = 0.042 if t_val == 100 else 0.025
        dy = 0.012 if t_val == 100 else 0.008
        if t_val == 40:
            dx, dy = 0.022, 0.008
        ax.text(px + dx, py + dy, f"{t_val}", fontsize=tick_fs, color="#111111", ha="left", va="center")

    # Contamination (%) along bottom edge: 0 (bottom-left) -> 60 (bottom-right)
    for c_val in (0, 20, 40, 60):
        px, py = ternary_to_xy(40.0, 60.0 - c_val, c_val)
        ax.text(px, py - 0.030, f"{c_val}", fontsize=tick_fs, color="#111111", ha="center", va="center")

    # --- Axis titles ---
    label_fs = 14.8
    # Left edge: Non-target polymer (%)
    lx, ly = ternary_to_xy(70.0, 30.0, 0.0)
    ax.text(
        lx - 0.078,
        ly + 0.025,
        "非目标组分 (%)",
        fontsize=label_fs,
        color="#111111",
        rotation=60,
        rotation_mode="anchor",
        ha="center",
        va="center",
    )
    # Right edge: Target polymer (%)
    rx, ry = ternary_to_xy(70.0, 0.0, 30.0)
    ax.text(
        rx + 0.078,
        ry + 0.025,
        "目标组分 (%)",
        fontsize=label_fs,
        color="#111111",
        rotation=-60,
        rotation_mode="anchor",
        ha="center",
        va="center",
    )
    # Bottom edge: Contamination (%)
    bx, by = ternary_to_xy(40.0, 30.0, 30.0)
    ax.text(
        bx,
        by - 0.078,
        "杂质含量 (%)",
        fontsize=label_fs,
        color="#111111",
        ha="center",
        va="center",
    )

    # --- Data points: (category, target, nontarget, contam, is_open, is_large, z) ---
    # Exact ternary positions digitized from reference image
    points = [
        # HDPE / A类包料 (blue circles)
        ("hdpe", 99.0, 0.5, 0.5, False, False, 3),
        ("hdpe", 98.0, 0.0, 2.0, True, False, 4),
        ("hdpe", 96.6, 3.4, 0.0, False, False, 4),
        ("hdpe", 95.8, 0.2, 4.0, False, False, 4),
        ("hdpe", 95.0, 0.0, 5.0, False, False, 4),
        ("hdpe", 92.0, 7.5, 0.5, False, False, 4),
        ("hdpe", 91.2, 0.0, 8.8, False, False, 4),
        ("hdpe", 88.9, 5.8, 5.3, False, False, 4),
        ("hdpe", 88.0, 10.9, 1.1, False, False, 4),
        ("hdpe", 83.0, 15.6, 1.4, False, False, 4),
        ("hdpe", 80.0, 20.0, 0.0, True, False, 7),
        ("hdpe", 80.1, 10.7, 9.2, False, True, 6),
        ("hdpe", 81.1, 3.2, 15.7, True, True, 8),
        # PP / B类包料 (orange squares)
        ("pp", 90.0, 5.8, 4.2, False, False, 5),
        ("pp", 90.6, 4.0, 5.4, False, False, 5),
        ("pp", 70.2, 24.9, 4.9, False, False, 5),
        ("pp", 85.9, 2.6, 11.5, False, True, 6),
        ("pp", 80.5, 1.4, 18.1, True, True, 7),
        ("pp", 98.1, 1.3, 0.6, True, False, 9),
        # Film / 膜料包 (pink/mauve triangles)
        ("film", 89.5, 0.0, 10.5, False, False, 5),
        ("film", 66.2, 25.4, 8.4, False, True, 6),
        ("film", 60.0, 19.7, 20.3, False, False, 6),
        ("film", 70.4, 10.2, 19.4, True, True, 7),
        ("film", 51.9, 31.5, 16.6, True, False, 7),
        # #3-7 / 3-7类包料 (teal filled plus)
        ("m37", 75.0, 0.0, 25.0, False, False, 5),
        ("m37", 63.9, 18.0, 18.1, False, False, 5),
        ("m37", 60.0, 20.4, 19.6, False, False, 5),
        ("m37", 50.8, 35.8, 13.4, False, False, 5),
        ("m37", 49.6, 37.5, 12.9, False, False, 5),
        # Mixed / 混合包料 (teal diamonds)
        ("mixed", 42.2, 38.7, 19.1, False, False, 5),
        ("mixed", 80.1, 6.2, 13.7, False, True, 5),
        ("mixed", 54.1, 3.8, 42.1, True, True, 7),
    ]

    marker_map = {
        "hdpe": "o",
        "pp": "s",
        "film": "^",
        "m37": "P",
        "mixed": "D",
    }
    # Marker sizes calibrated visually to reference
    size_small = {
        "hdpe": 11.2,
        "pp": 11.0,
        "film": 12.2,
        "m37": 11.5,
        "mixed": 11.8,
    }
    size_large = {
        "hdpe": 22.0,
        "pp": 20.5,
        "film": 22.5,
        "m37": 20.5,
        "mixed": 23.0,
    }

    for cat, t_val, nt_val, c_val, is_open, is_large, z in points:
        x, y = ternary_to_xy(t_val, nt_val, c_val)
        col = series_colors[cat]
        mk = marker_map[cat]
        ms = size_large[cat] if is_large else size_small[cat]
        if is_open:
            fc = "#FFFFFF"
            ec = col
            mew = 2.0 if is_large else 1.8
        else:
            fc = col
            ec = col
            mew = 0.6
        ax.plot(
            x,
            y,
            marker=mk,
            markersize=ms,
            markerfacecolor=fc,
            markeredgecolor=ec,
            markeredgewidth=mew,
            linestyle="None",
            clip_on=False,
            zorder=z,
        )

    # --- Right-side symbol & category legend ---
    gray = "#7E7E7E"
    leg_handles = [
        mlines.Line2D([], [], color="none", marker="o", markersize=15, markerfacecolor=gray, markeredgecolor=gray, label="源流I（实心）"),
        mlines.Line2D([], [], color="none", marker="o", markersize=14, markerfacecolor="#FFFFFF", markeredgecolor=gray, markeredgewidth=2.6, label="源流II（空心）"),
        mlines.Line2D([], [], color="none", marker="o", markersize=26, markerfacecolor=gray, markeredgecolor=gray, label="本研究（大号）"),
        mlines.Line2D([], [], color="none", marker="o", markersize=15, markerfacecolor=gray, markeredgecolor=gray, label="其他研究（小号）"),
        mlines.Line2D([], [], color="none", marker="o", markersize=13, markerfacecolor=series_colors["hdpe"], markeredgecolor=series_colors["hdpe"], label="A类包料"),
        mlines.Line2D([], [], color="none", marker="s", markersize=12.5, markerfacecolor=series_colors["pp"], markeredgecolor=series_colors["pp"], label="B类包料"),
        mlines.Line2D([], [], color="none", marker="^", markersize=14, markerfacecolor=series_colors["film"], markeredgecolor=series_colors["film"], label="膜料包"),
        mlines.Line2D([], [], color="none", marker="P", markersize=13.5, markerfacecolor=series_colors["m37"], markeredgecolor=series_colors["m37"], label="3-7类包料"),
        mlines.Line2D([], [], color="none", marker="D", markersize=13.5, markerfacecolor=series_colors["mixed"], markeredgecolor=series_colors["mixed"], label="混合包料"),
    ]

    leg_ax = fig.add_axes([0.705, 0.375, 0.255, 0.495])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")

    # Draw legend rows explicitly to mirror exact vertical spacing of large/small symbols
    y_positions = [0.92, 0.815, 0.695, 0.57, 0.46, 0.35, 0.24, 0.13, 0.02]
    for yp, h in zip(y_positions, leg_handles):
        leg_ax.plot(
            0.13,
            yp,
            marker=h.get_marker(),
            markersize=h.get_markersize(),
            markerfacecolor=h.get_markerfacecolor(),
            markeredgecolor=h.get_markeredgecolor(),
            markeredgewidth=h.get_markeredgewidth(),
            linestyle="None",
            clip_on=False,
        )
        leg_ax.text(
            0.265,
            yp,
            h.get_label(),
            fontsize=13.6,
            color="#111111",
            ha="left",
            va="center",
        )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
