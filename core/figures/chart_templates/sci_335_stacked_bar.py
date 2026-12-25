import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    # Default exact sampled colors for R1 (top/olive), R2 (green), R3 (blue), R4 (bottom/magenta)
    default_colors = ["#B79F00", "#00B939", "#609BFF", "#F563E2"]
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        if len(pal) >= 4:
            return list(pal[:4])
        cmap = plt.get_cmap(cmap_name or "viridis")
        return [matplotlib.colors.to_hex(cmap(v)) for v in (0.15, 0.42, 0.68, 0.90)]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in (0.15, 0.42, 0.68, 0.90)]
    return default_colors


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_r1, c_r2, c_r3, c_r4 = resolve_colors()
    series_labels = ["组 1", "组 2", "组 3", "组 4"]
    series_colors = [c_r1, c_r2, c_r3, c_r4]  # top-to-bottom legend order

    # Stacked counts measured directly from reference image (bottom->top: R4, R3, R2, R1)
    r4 = np.array([117.0, 54.0, 38.0, 31.0, 18.0, 16.0, 8.0, 7.0])
    r3 = np.array([106.0, 54.0, 36.0, 20.0, 25.0, 19.0, 19.0, 19.0])
    r2 = np.array([36.0, 15.0, 15.0, 12.0, 2.0, 7.0, 6.0, 4.0])
    r1 = np.array([13.0, 4.0, 2.0, 11.0, 1.0, 2.0, 2.0, 2.0])

    n_cols = len(r4)
    x = np.arange(n_cols, dtype=float)
    bar_width = 0.70

    # UpSet membership matrix (rows: top->bottom)
    row_labels = ["工况 A", "工况 B", "工况 C"]
    membership = np.array([
        [1, 1, 1, 0, 0, 0, 1, 0],  # 工况 A
        [1, 1, 0, 1, 1, 0, 0, 0],  # 工况 B
        [1, 0, 1, 1, 0, 1, 0, 0],  # 工况 C
    ], dtype=int)

    # Exact aspect ratio 1000 / 862 = 1.160
    fig = plt.figure(figsize=(5.8, 5.0), facecolor="#FFFFFF")

    # Axes geometry tuned to match reference proportions 1:1
    left = 0.285
    width = 0.675
    xlim = (-0.60, 7.72)

    # Upper panel: stacked intersection bar chart
    ax_bar = fig.add_axes([left, 0.302, width, 0.542], facecolor="#FFFFFF")
    ax_bar.bar(x, r4, width=bar_width, color=c_r4, edgecolor="none", linewidth=0, zorder=2)
    ax_bar.bar(x, r3, bottom=r4, width=bar_width, color=c_r3, edgecolor="none", linewidth=0, zorder=2)
    ax_bar.bar(x, r2, bottom=r4 + r3, width=bar_width, color=c_r2, edgecolor="none", linewidth=0, zorder=2)
    ax_bar.bar(x, r1, bottom=r4 + r3 + r2, width=bar_width, color=c_r1, edgecolor="none", linewidth=0, zorder=2)

    ax_bar.set_xlim(*xlim)
    ax_bar.set_ylim(0, 276)
    ax_bar.set_yticks([0, 100, 200])
    ax_bar.set_yticklabels(["0", "100", "200"], fontsize=17.5, color="#000000")
    ax_bar.set_xticks([])
    ax_bar.tick_params(axis="y", which="major", direction="out", length=6.5, width=2.2, pad=4, color="#000000")
    ax_bar.set_ylabel("交集规模", fontsize=19.5, color="#000000", labelpad=9)

    for spine in ax_bar.spines.values():
        spine.set_visible(True)
        spine.set_color("#000000")
        spine.set_linewidth(2.2)

    # Lower panel: UpSet dot matrix
    ax_mat = fig.add_axes([left, 0.032, width, 0.252], facecolor="none")
    ax_mat.set_xlim(*xlim)
    ax_mat.set_ylim(-0.48, 2.48)
    ax_mat.set_xticks([])
    ax_mat.set_yticks([])
    for spine in ax_mat.spines.values():
        spine.set_visible(False)

    # Alternating subtle gray horizontal band behind middle row (drawn inside ax_mat at zorder=0)
    stripe = Rectangle(
        (-3.10, 0.52),
        xlim[1] - (-3.10),
        0.96,
        facecolor="#F1F1F1",
        edgecolor="none",
        clip_on=False,
        zorder=0,
    )
    ax_mat.add_patch(stripe)

    # Row labels (right-aligned just left of the bar frame)
    row_y = [2.0, 1.0, 0.0]
    for ry, lbl in zip(row_y, row_labels):
        ax_mat.text(
            -0.80,
            ry,
            lbl,
            ha="right",
            va="center",
            fontsize=17.0,
            color="#000000",
            clip_on=False,
            zorder=5,
        )

    # Dots and vertical connecting segments
    for ci in range(n_cols):
        active_rows = [ri for ri in range(3) if membership[ri, ci] == 1]
        for ri in range(3):
            ry = row_y[ri]
            if membership[ri, ci] == 1:
                ax_mat.scatter(
                    [ci], [ry], s=125, facecolor="#000000", edgecolor="#000000",
                    linewidths=0.8, zorder=4,
                )
            else:
                ax_mat.scatter(
                    [ci], [ry], s=118, facecolor="#E0E0E0", edgecolor="#B5B5B5",
                    linewidths=1.4, zorder=3,
                )
        if len(active_rows) >= 2:
            ys = [row_y[ri] for ri in active_rows]
            ax_mat.plot(
                [ci, ci], [min(ys), max(ys)],
                color="#000000", linewidth=2.8, solid_capstyle="round", zorder=2,
            )

    # Top horizontal legend centered above plot box (R1, R2, R3, R4 order)
    handles = [
        Patch(facecolor=col, edgecolor="#1A1A1A", linewidth=1.0, label=lbl)
        for col, lbl in zip(series_colors, series_labels)
    ]
    fig.legend(
        handles=handles,
        loc="upper center",
        bbox_to_anchor=(left + width * 0.49, 0.946),
        ncol=4,
        frameon=False,
        handlelength=1.22,
        handleheight=1.22,
        handletextpad=0.38,
        columnspacing=0.95,
        fontsize=15.5,
    )

    # Panel label "B" at upper left
    fig.text(0.030, 0.905, "B", fontsize=28, fontweight="bold", ha="left", va="center", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
