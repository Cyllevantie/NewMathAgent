# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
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


def _build_cluster_colors(n_clusters: int = 20):
    orig_colors = [
        "#F3847D",  # C1  salmon
        "#F29557",  # C2  orange
        "#D0AF18",  # C3  ochre gold
        "#A9B82C",  # C4  olive yellow-green
        "#48B9AD",  # C5  teal
        "#5EB947",  # C6  bright green
        "#29B8EE",  # C7  sky blue
        "#EB6FA4",  # C8  rose pink
        "#4AB66E",  # C9  emerald green
        "#47B58C",  # C10 sea green
        "#EBA718",  # C11 amber
        "#D672AB",  # C12 orchid pink
        "#3BC2D9",  # C13 cyan
        "#81BC40",  # C14 lime olive
        "#6EADE2",  # C15 cornflower blue
        "#BA8EBF",  # C16 mauve
        "#9C9AC9",  # C17 periwinkle
        "#CE74B0",  # C18 dusty magenta
        "#31BEF0",  # C19 vivid cyan-blue
        "#CA82B8",  # C20 lilac pink
    ]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(n_clusters)]
    return orig_colors[:n_clusters]


def _build_heatmap_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    # Match Nature reference: pure white from -3 to 0, smooth salmon->red ramp from 0 to 3
    nodes = [
        (0.00, "#FFFFFF"),
        (0.47, "#FFFFFF"),
        (0.55, "#FBE1E0"),
        (0.65, "#F49E9B"),
        (0.76, "#EE5952"),
        (0.86, "#ED1E19"),
        (1.00, "#FC0000"),
    ]
    return LinearSegmentedColormap.from_list("nature_white_red", nodes, N=512)


def _generate_data(seed: int = 20260672):
    rng = np.random.default_rng(seed)

    time_labels = ["1", "2", "5", "8", "13", "18", "20", "23", "32", "48", "54", "60", "66", "72"]
    n_cols = len(time_labels)

    # Row counts per cluster (sum = 420 -> Block1=130 [31.0%], Block2=139 [33.1%], Block3=151 [35.9%])
    counts = [
        33, 24, 33, 24, 16,      # C1..C5   (Block 1: cols 0..2)
        13, 21, 30, 38, 15, 22,  # C6..C11  (Block 2: cols 3..7)
        13, 44, 13, 4, 8, 10, 29, 13, 17,  # C12..C20 (Block 3: cols 8..13)
    ]

    # Mean z-score profiles across the 14 time points for each cluster C1..C20
    profiles = np.array([
        # 1     2     5     8    13    18    20    23    32    48    54    60    66    72
        [2.6,  0.4,  0.2, -0.2, -0.2, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3],  # C1
        [0.5,  2.4,  0.6, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3],  # C2
        [2.1,  1.8,  1.7,  0.6,  0.1, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3],  # C3
        [1.4,  1.3,  1.3,  0.1, -0.3, -0.4, -0.4, -0.4, -0.2,  0.1,  0.3,  0.7,  1.2,  1.4],  # C4
        [0.3,  0.3,  2.5,  0.4, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3],  # C5
        [-0.3, -0.3, -0.2,  2.5,  0.4, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3], # C6
        [-0.3, -0.2, -0.1,  0.8,  1.7,  0.8,  1.1,  0.6, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3], # C7
        [0.9,  0.0, -0.2,  1.2,  1.5,  1.3,  1.2,  1.1, -0.2, -0.3, -0.3, -0.3, -0.3, -0.3],  # C8
        [-0.3, -0.3, -0.3,  0.5,  1.5,  1.6,  1.5,  1.7,  0.4,  0.3,  0.2,  0.1,  0.1,  0.1],  # C9
        [0.5, -0.2, -0.2, -0.1,  0.3,  1.2,  1.0,  1.7,  0.0,  0.0, -0.1,  0.0,  0.2,  0.4],  # C10
        [0.8, -0.1, -0.3, -0.2,  0.2,  0.9,  0.8,  1.4,  0.1,  0.2,  0.4,  0.7,  1.1,  1.4],  # C11
        [-0.3,  0.2,  0.2, -0.2, -0.3, -0.1, -0.1,  0.0,  2.4,  0.5,  0.0, -0.1, -0.1, -0.1], # C12
        [-0.3, -0.3, -0.3, -0.3, -0.1,  0.5,  0.6,  0.7,  1.1,  1.2,  1.1,  1.2,  1.1,  1.1], # C13
        [0.4,  0.0, -0.2, -0.2, -0.3, -0.3, -0.3, -0.3,  0.1,  2.4,  0.5, -0.1, -0.2, -0.2], # C14
        [-0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.1,  0.6,  2.2,  0.4, -0.1, -0.1], # C15
        [-0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.2,  0.2,  2.5,  0.4,  0.0,  0.0], # C16
        [-0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.2,  0.0,  0.3,  2.4,  0.6,  0.1], # C17
        [-0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.2, -0.1,  0.2,  0.8,  1.0,  1.4,  1.7,  1.9], # C18
        [-0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.1,  0.0,  0.4,  2.5,  0.7], # C19
        [-0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.3, -0.2, -0.1,  0.0,  0.4,  2.5], # C20
    ], dtype=float)

    n_rows = sum(counts)
    data = np.zeros((n_rows, n_cols), dtype=float)
    row_clusters = np.zeros(n_rows, dtype=int)

    cursor = 0
    for cid, (cnt, prof) in enumerate(zip(counts, profiles)):
        # Subtle per-row horizontal stripe baseline + per-cell noise to replicate fine silky Nature texture
        row_shift = rng.normal(0.0, 0.14, size=(cnt, 1))
        noise = rng.normal(0.0, 0.25, size=(cnt, n_cols))
        block = prof[None, :] + row_shift + noise

        # Sharpen strong diagonal peak clusters slightly for crisp Nature contrast
        if cid in (0, 1, 4, 5, 11, 13, 15, 16, 18, 19):
            peak_col = int(np.argmax(prof))
            block[:, peak_col] = np.clip(rng.normal(2.55, 0.22, size=cnt), 2.0, 3.0)
        # Add realistic sub-band structure inside C3, C4, C8, C9, C13, C18
        if cid == 2:  # C3: top rows strongest at col 0-1, bottom rows slightly more at col 2
            grad = np.linspace(0.30, -0.20, cnt)[:, None]
            block[:, 0:2] += grad
            block[:, 2:3] -= 0.45 * grad
        if cid == 3:  # C4: upper half slightly higher at 1-5h, lower half stronger at 60-72h
            half = cnt // 2
            block[half:, 11:] += 0.30
            block[:half, 11:] -= 0.20
        if cid == 7:  # C8: top half brighter at col 0 (1h)
            half = cnt // 2
            block[:half, 0] += 0.45
            block[half:, 0] -= 0.55
        if cid == 12:  # C13: slight wave of mid-range activity across 18-23h on middle rows
            mid_lo, mid_hi = cnt // 5, int(cnt * 0.78)
            block[:mid_lo, 5:8] -= 0.45
            block[mid_hi:, 5:8] -= 0.35
            block[mid_lo:mid_hi, 8:] += 0.12
        if cid == 17:  # C18: upper half slightly lower at 48-54h, lower half stronger at 54-72h
            block[:, 11:] += np.linspace(-0.18, 0.22, cnt)[:, None]

        # Delicate background speckles across inactive entries
        bg_mask = prof < 0.0
        block[:, bg_mask] += rng.normal(0.0, 0.10, size=(cnt, int(np.sum(bg_mask))))

        data[cursor:cursor + cnt, :] = np.clip(block, -3.0, 3.0)
        row_clusters[cursor:cursor + cnt] = cid
        cursor += cnt

    # Add a very subtle global background offset distribution so ~65% sits <= 0 (clean white)
    return data, row_clusters, counts, time_labels


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    data, row_clusters, counts, time_labels = _generate_data()
    n_rows, n_cols = data.shape
    cluster_colors = _build_cluster_colors(len(counts))
    hm_cmap = _build_heatmap_cmap()

    # Exact reference aspect ratio: 538 x 825 (AR = 0.6521)
    fig = plt.figure(figsize=(5.38, 8.25), facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact aspect ratio under bbox_inches="tight"
    fig.add_artist(
        plt.Line2D(
            [0.002, 0.998],
            [0.002, 0.998],
            transform=fig.transFigure,
            linestyle="None",
            marker=".",
            markersize=0.5,
            color="#FFFFFF",
            alpha=0.01,
        )
    )

    # Panel geometry (figure coordinates matching reference layout)
    y_bot = 0.115
    h_main = 0.790  # top = 0.905
    ax_strip = fig.add_axes([0.078, y_bot, 0.039, h_main])
    ax_hm = fig.add_axes([0.132, y_bot, 0.493, h_main])

    # Panel label 'a'
    fig.text(
        0.075,
        0.916,
        "a",
        fontsize=20,
        fontweight="bold",
        color="#000000",
        va="bottom",
        ha="left",
    )

    # Left cluster color strip (exact row-aligned bands with thin black border)
    strip_rgb = np.zeros((n_rows, 1, 3), dtype=float)
    for r in range(n_rows):
        strip_rgb[r, 0, :] = matplotlib.colors.to_rgb(cluster_colors[row_clusters[r]])
    ax_strip.imshow(strip_rgb, aspect="auto", interpolation="nearest", origin="upper")
    ax_strip.set_xticks([])
    ax_strip.set_yticks([])
    for sp in ax_strip.spines.values():
        sp.set_visible(True)
        sp.set_color("#000000")
        sp.set_linewidth(1.4)

    # Main heatmap
    im = ax_hm.imshow(
        data,
        aspect="auto",
        cmap=hm_cmap,
        vmin=-3.0,
        vmax=3.0,
        interpolation="nearest",
        origin="upper",
    )

    # Outer frame border
    for sp in ax_hm.spines.values():
        sp.set_visible(True)
        sp.set_color("#000000")
        sp.set_linewidth(1.5)

    # 3 diagonal phase block rectangles matching reference staircase
    b1_rows = sum(counts[:5])     # C1..C5
    b2_rows = sum(counts[:11])    # C1..C11
    blocks = [
        (-0.5, -0.5, 3.0, b1_rows),                   # Block 1: cols 1..5h
        (2.5, b1_rows - 0.5, 5.0, b2_rows - b1_rows), # Block 2: cols 8..23h
        (7.5, b2_rows - 0.5, 6.0, n_rows - b2_rows),  # Block 3: cols 32..72h
    ]
    for (x0, y0, w, h) in blocks:
        rect = Rectangle(
            (x0, y0),
            w,
            h,
            fill=False,
            edgecolor="#000000",
            linewidth=1.55,
            zorder=5,
            clip_on=False,
        )
        ax_hm.add_patch(rect)

    # X-axis ticks (vertical time labels) & localized axis title
    ax_hm.set_xticks(np.arange(n_cols))
    ax_hm.set_xticklabels(time_labels, rotation=90, fontsize=9.8, color="#000000")
    ax_hm.tick_params(axis="x", length=0, pad=4)
    ax_hm.set_yticks([])
    ax_hm.set_xlabel("时间 (h)", fontsize=11.5, labelpad=7, color="#000000")

    # Right-side desensitized Chinese feature annotations (2 + 5 + 4 matching exact vertical spacing)
    ann_specs = [
        # Block 1 (2 indicators)
        (0.115, "指标 A1"),
        (0.160, "指标 A2"),
        # Block 2 (5 indicators)
        (0.395, "指标 B1"),
        (0.440, "指标 B2"),
        (0.485, "指标 B3"),
        (0.530, "指标 B4"),
        (0.575, "指标 B5"),
        # Block 3 (4 indicators)
        (0.755, "指标 C1"),
        (0.800, "指标 C2"),
        (0.845, "指标 C3"),
        (0.890, "指标 C4"),
    ]
    for frac_from_top, label in ann_specs:
        y_fig = y_bot + h_main * (1.0 - frac_from_top)
        fig.text(
            0.638,
            y_fig,
            label,
            fontsize=9.9,
            color="#000000",
            va="center",
            ha="left",
        )

    # Right-side cluster legend (C1..C20)
    leg_x = 0.798
    fig.text(
        leg_x,
        0.826,
        "特征\n簇群",
        fontsize=11.0,
        color="#000000",
        va="bottom",
        ha="left",
        linespacing=1.16,
    )

    swatch_top = 0.795
    swatch_step = 0.0235
    swatch_h = 0.0205
    swatch_w = 0.036
    ax_leg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-1)
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    for i in range(len(counts)):
        yc = swatch_top - i * swatch_step
        ax_leg.add_patch(
            Rectangle(
                (leg_x, yc),
                swatch_w,
                swatch_h,
                facecolor=cluster_colors[i],
                edgecolor="none",
                transform=fig.transFigure,
                clip_on=False,
            )
        )
        fig.text(
            leg_x + swatch_w + 0.011,
            yc + swatch_h * 0.48,
            f"C{i + 1}",
            fontsize=9.8,
            color="#000000",
            va="center",
            ha="left",
        )

    # Bottom-right colorbar ('$z$ 分数')
    cb_left = 0.808
    cb_bot = 0.115
    cb_w = 0.043
    cb_h = 0.145
    fig.text(
        0.796,
        cb_bot + cb_h + 0.013,
        "$z$ 分数",
        fontsize=11.2,
        color="#000000",
        va="bottom",
        ha="left",
    )
    cax = fig.add_axes([cb_left, cb_bot, cb_w, cb_h])
    cbar = fig.colorbar(im, cax=cax, orientation="vertical")
    cbar.set_ticks([-3, -2, -1, 0, 1, 2, 3])
    cbar.set_ticklabels(["-3", "-2", "-1", "0", "1", "2", "3"])
    cbar.ax.tick_params(labelsize=9.8, length=0, pad=5, colors="#000000")
    cbar.outline.set_edgecolor("#000000")
    cbar.outline.set_linewidth(1.4)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
