"""1:1 replication of Nat Cell Biol UpSet composite plot (d00290)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors(n_sets: int, n_intersections: int):
    pal_env = (os.environ.get("NMA_FIG_PALETTE", "") or "").strip()
    custom_env = (os.environ.get("NMA_FIG_CUSTOM_COLORS", "") or "").strip()
    cmap_env = (os.environ.get("NMA_FIG_CMAP", "") or "").strip()

    # Exact default palette sampled from reference
    default_set_colors = [
        "#FFFF33",  # top row (yellow)
        "#FF7F00",  # orange
        "#984EA3",  # purple
        "#4DAF4A",  # green
        "#377DB8",  # blue
        "#E51A1D",  # bottom row (red)
    ]
    default_bar_color = "#2D3E50"
    default_dot_active = "#000000"
    default_dot_inactive = "#E0E0E0"
    default_stripe_odd = "#F5F5F5"
    default_stripe_even = "#FFFFFF"

    recolored = bool(pal_env or custom_env or cmap_env)
    if not recolored:
        return (
            default_set_colors[:n_sets],
            [default_bar_color] * n_intersections,
            default_dot_active,
            default_dot_inactive,
            default_stripe_odd,
            default_stripe_even,
        )

    pal = list(get_palette("auto")) if (pal_env or custom_env) else []
    if len(pal) < n_sets and cmap_env:
        cmap = plt.get_cmap(cmap_env)
        pal = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.15, 0.90, max(n_sets, 6))]
    elif not pal:
        pal = list(get_palette("npg"))

    set_colors = [pal[i % len(pal)] for i in range(n_sets)]

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        bar_colors = [
            matplotlib.colors.to_hex(cmap(v))
            for v in np.linspace(0.20, 0.85, n_intersections)
        ]
    else:
        bar_colors = [pal[0]] * n_intersections

    dot_active = pal[0]
    dot_inactive = "#D8DEE6"
    # Soft tint on alternating stripes to clearly reflect active theme
    rgb0 = matplotlib.colors.to_rgb(pal[0])
    stripe_odd = matplotlib.colors.to_hex(tuple(0.92 + 0.08 * c for c in rgb0))
    return set_colors, bar_colors, dot_active, dot_inactive, stripe_odd, default_stripe_even


def main():
    # Desensitized & localized set labels (ordered top -> bottom)
    set_labels = [
        "高尺度态对比低尺度态",
        "中尺度态对比高尺度态",
        "中尺度态对比低尺度态",
        "高尺度态对比基准态",
        "中尺度态对比基准态",
        "低尺度态对比基准态",
    ]
    # Total set sizes measured from left horizontal bars (top -> bottom)
    set_sizes = [197, 249, 410, 548, 548, 561]

    # Top 40 intersections (size, bitmask over rows 0..5 top->bottom)
    intersections = [
        (138, "...###"),
        (75,  "...#.."),
        (56,  ".#.###"),
        (54,  "..####"),
        (51,  ".#####"),
        (43,  "..####"),
        (38,  ".....#"),
        (35,  "....#."),
        (32,  "#.#..#"),
        (31,  "...#.#"),
        (22,  "...##."),
        (22,  ".###.#"),
        (19,  "..#.#."),
        (16,  "###.##"),
        (16,  "######"),
        (15,  "..#..."),
        (15,  "..#..#"),
        (14,  "....##"),
        (14,  ".##.##"),
        (10,  "#....#"),
        (10,  "..##.#"),
        (10,  ".#.###"),
        (10,  "##.###"),
        (9,   "#..#.."),
        (9,   "..###."),
        (8,   "#....."),
        (8,   "##.#.."),
        (7,   ".####."),
        (5,   ".#..#."),
        (5,   ".#..##"),
        (4,   ".#...."),
        (4,   ".###.."),
        (4,   ".##..#"),
        (4,   "#.#.##"),
        (4,   "#..###"),
        (3,   "#.#..."),
        (3,   ".##..."),
        (2,   "#..##."),
        (2,   "#.###."),
        (2,   "##...#"),
    ]

    n_sets = len(set_labels)
    n_inter = len(intersections)
    heights = np.array([item[0] for item in intersections], dtype=float)
    matrix = np.array(
        [[1 if ch == "#" else 0 for ch in item[1]] for item in intersections],
        dtype=int,
    )  # shape (n_inter, n_sets), col 0 = top row

    set_colors, bar_colors, dot_active, dot_inactive, stripe_odd, stripe_even = _resolve_colors(
        n_sets, n_inter
    )

    # Exact aspect ratio of reference (1338 x 866 -> 1.545)
    fig = plt.figure(figsize=(10.0, 6.472), facecolor="#FFFFFF")

    # Axes positions in figure coordinates carefully matched to reference layout
    # Left bar chart: x in [0.042, 0.211], y in [0.150, 0.352]
    ax_left = fig.add_axes([0.042, 0.150, 0.169, 0.202])
    # Label pane sits centered in x in [0.211, 0.415]
    # Intersection matrix: x in [0.415, 0.958], y in [0.150, 0.352]
    ax_mat = fig.add_axes([0.415, 0.150, 0.543, 0.202])
    # Upper intersection bar chart: x in [0.415, 0.958], y in [0.361, 0.935]
    ax_top = fig.add_axes([0.415, 0.361, 0.543, 0.574])

    # Keep consistent white canvas margins matching reference
    fig.patch.set_facecolor("#FFFFFF")

    x_pos = np.arange(n_inter, dtype=float)

    # ---------------- Upper intersection size bar chart ----------------
    ax_top.bar(
        x_pos,
        heights,
        width=0.62,
        color=bar_colors,
        edgecolor="none",
        zorder=3,
        align="center",
    )
    ax_top.set_xlim(-0.85, n_inter - 0.15)
    ax_top.set_ylim(0, 160)
    ax_top.set_yticks([0, 50, 100, 150])
    ax_top.set_yticklabels(["0", "50", "100", "150"], fontsize=11.0, color="#111111")
    ax_top.set_xticks([])
    ax_top.set_ylabel("交集规模", fontsize=13.0, color="#111111", labelpad=9)
    ax_top.tick_params(axis="y", length=4.5, width=0.9, color="#222222", pad=4)

    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["bottom"].set_visible(False)
    ax_top.spines["left"].set_linewidth(0.9)
    ax_top.spines["left"].set_color("#222222")
    ax_top.set_facecolor("#FFFFFF")

    # ---------------- Lower intersection dot matrix ----------------
    ax_mat.set_xlim(-0.85, n_inter - 0.15)
    ax_mat.set_ylim(-0.5, n_sets - 0.5)
    ax_mat.axis("off")

    # Row index mapping: top row (r=0) -> y = n_sets - 1, bottom row (r=5) -> y = 0
    for r in range(n_sets):
        y_row = (n_sets - 1) - r
        bg = stripe_odd if (r % 2 == 1) else stripe_even
        if bg != "#FFFFFF":
            ax_mat.add_patch(
                Rectangle(
                    (-0.75, y_row - 0.5),
                    n_inter + 0.55,
                    1.0,
                    facecolor=bg,
                    edgecolor="none",
                    zorder=0,
                )
            )

    # Draw inactive dots across entire matrix
    xx, yy = np.meshgrid(x_pos, np.arange(n_sets, dtype=float))
    ax_mat.scatter(
        xx.ravel(),
        yy.ravel(),
        s=46,
        color=dot_inactive,
        edgecolors="none",
        zorder=2,
        linewidths=0,
    )

    # Draw active dots and vertical connecting lines
    for c in range(n_inter):
        active_ys = [(n_sets - 1) - r for r in range(n_sets) if matrix[c, r] == 1]
        if len(active_ys) >= 2:
            ax_mat.plot(
                [c, c],
                [min(active_ys), max(active_ys)],
                color=dot_active,
                linewidth=2.05,
                solid_capstyle="round",
                zorder=3,
            )
        if active_ys:
            ax_mat.scatter(
                [c] * len(active_ys),
                active_ys,
                s=46,
                color=dot_active,
                edgecolors="none",
                zorder=4,
                linewidths=0,
            )

    # ---------------- Centered set labels between left bars and matrix ----------------
    y_fig_bottom = 0.150
    y_fig_height = 0.202
    x_label_center = 0.313  # midpoint between ax_left right (0.211) and ax_mat left (0.415)
    for r, label in enumerate(set_labels):
        y_row = (n_sets - 1) - r
        y_fig = y_fig_bottom + ((y_row + 0.5) / n_sets) * y_fig_height
        fig.text(
            x_label_center,
            y_fig,
            label,
            ha="center",
            va="center",
            fontsize=10.5,
            color="#111111",
        )

    # ---------------- Left horizontal set size bar chart ----------------
    y_rows = np.array([(n_sets - 1) - r for r in range(n_sets)], dtype=float)
    ax_left.barh(
        y_rows,
        set_sizes,
        height=0.52,
        color=set_colors,
        edgecolor="none",
        zorder=3,
        align="center",
    )
    ax_left.set_xlim(585, 0)
    ax_left.set_ylim(-0.5, n_sets - 0.5)
    ax_left.set_xticks([0, 200, 400])
    ax_left.set_xticklabels(["0", "200", "400"], fontsize=11.0, color="#111111")
    ax_left.set_yticks([])
    ax_left.set_xlabel("集合规模", fontsize=12.5, color="#111111", labelpad=6)
    ax_left.tick_params(axis="x", length=4.5, width=0.9, color="#222222", pad=4)

    ax_left.spines["top"].set_visible(False)
    ax_left.spines["right"].set_visible(False)
    ax_left.spines["left"].set_visible(False)
    ax_left.spines["bottom"].set_linewidth(0.9)
    ax_left.spines["bottom"].set_color("#222222")
    ax_left.set_facecolor("#FFFFFF")

    # Invisible corner anchors preserving exact native whitespace / aspect ratio
    fig.text(0.002, 0.002, " ", fontsize=1)
    fig.text(0.998, 0.998, " ", fontsize=1)

    out_png = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
