"""1:1 publication-grade replication of d00267 (Nature dot plot / bubble matrix)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_colormap, get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colormap():
    """Return exact reference colormap by default, honoring NMA recolor env hooks."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        return get_colormap(cmap_env)
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("nma_recolor", ["#FFFFFF", pal[0], pal[2], pal[1]])
        if len(pal) >= 2:
            return LinearSegmentedColormap.from_list("nma_recolor", ["#FFFFFF", pal[0], pal[1]])
        return LinearSegmentedColormap.from_list("nma_recolor", ["#FFFFFF", pal[0]])
    return plt.get_cmap("Reds")


def _resolve_legend_circle_color():
    """Neutral gray by default, tinted when palette recolor hook is active."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if pal:
            return pal[0]
    if cmap_env:
        return get_colormap(cmap_env)(0.65)
    return "#818181"


def build_figure() -> plt.Figure:
    # Desensitized, domain-neutral Chinese labels matching the 6 x 15 matrix structure
    row_labels = [
        "基础簇",      # bottom (y=0)
        "过渡簇",      # y=1
        "中枢调控簇",  # y=2
        "触发簇",      # y=3
        "稳态簇",      # y=4
        "终末簇",      # top (y=5)
    ]
    col_labels = [
        "特征01",
        "指标01", "指标02", "指标03", "指标04",
        "通道01", "通道02", "通道03", "通道04", "通道05",
        "信号01", "信号02",
        "响应01",
        "输出01", "输出02",
    ]

    # Fraction of samples active in group (%), shape (6 rows, 15 cols), row 0 = bottom
    pct = np.array([
        [70, 22, 46, 26, 44, 30, 12, 76, 12, 28,  4,  8,  1.1, 42, 66],  # 基础簇
        [66, 14, 34, 20, 26, 36, 30, 100, 66, 58, 5,  9,  1.1, 48, 76],  # 过渡簇
        [62,  4,  7, 13,  9, 46, 10, 52, 13, 60, 14, 18,  1.5, 38, 68],  # 中枢调控簇
        [58, 10,  9, 11, 11, 42, 11, 56, 16, 54,  4,  6, 26.0, 34, 62],  # 触发簇
        [24,  2,  5,  4,  4, 20,  3, 36, 11, 78,  6,  7,  1.1, 44, 80],  # 稳态簇
        [22,  3,  7,  7,  8, 18,  6, 28, 12, 22,  8,  9,  1.1, 80, 98],  # 终末簇
    ], dtype=float)

    # Normalized mean signal intensity in group [0, 1], shape (6 rows, 15 cols)
    val = np.array([
        [1.00, 1.00, 1.00, 1.00, 1.00, 0.39, 0.26, 0.56, 0.04, 0.04, 0.04, 0.06, 0.65, 0.07, 0.22],
        [0.61, 0.42, 0.59, 0.52, 0.51, 0.30, 1.00, 1.00, 1.00, 0.45, 0.06, 0.06, 0.60, 0.09, 0.29],
        [0.57, 0.05, 0.05, 0.22, 0.07, 1.00, 0.10, 0.08, 0.03, 0.59, 1.00, 1.00, 0.60, 0.05, 0.12],
        [0.32, 0.30, 0.09, 0.10, 0.18, 0.28, 0.09, 0.05, 0.04, 0.51, 0.03, 0.03, 1.00, 0.06, 0.03],
        [0.04, 0.15, 0.03, 0.06, 0.03, 0.22, 0.15, 0.04, 0.07, 1.00, 0.05, 0.06, 0.60, 0.15, 0.50],
        [0.04, 0.05, 0.04, 0.09, 0.09, 0.08, 0.08, 0.05, 0.04, 0.06, 0.07, 0.08, 0.65, 1.00, 1.00],
    ], dtype=float)

    cmap = _resolve_colormap()
    norm = Normalize(vmin=0.0, vmax=1.0)
    legend_color = _resolve_legend_circle_color()

    fig = plt.figure(figsize=(10.30, 4.35), dpi=240, facecolor="#FFFFFF")

    # Main dot plot axes positioned cleanly without excess top dead whitespace
    ax = fig.add_axes([0.210, 0.250, 0.545, 0.620])
    ax.set_facecolor("#FFFFFF")

    nrows, ncols = pct.shape
    xs, ys = np.meshgrid(np.arange(ncols), np.arange(nrows))
    sizes = (pct.ravel() / 100.0) * 470.0
    colors = cmap(norm(val.ravel()))

    # Subtle group highlight rectangles behind bubbles (matching reference thin gray frames)
    highlight_boxes = [
        (0.55, -0.37, 3.90, 0.74),   # 基础簇: 指标01-04
        (4.52,  0.53, 4.96, 0.94),   # 过渡簇: 通道01-05
        (9.52,  1.54, 1.96, 0.92),   # 中枢调控簇: 信号01-02
        (12.48, 4.52, 2.04, 0.96),   # 终末簇: 输出01-02
    ]
    for bx, by, bw, bh in highlight_boxes:
        ax.add_patch(
            Rectangle(
                (bx, by), bw, bh,
                fill=False, edgecolor="#C0C0C0", linewidth=0.9, zorder=1,
            )
        )

    ax.scatter(
        xs.ravel(), ys.ravel(),
        s=sizes,
        c=colors,
        edgecolors="#222222",
        linewidths=0.55,
        zorder=3,
    )

    ax.set_xlim(-0.82, ncols - 0.15)
    ax.set_ylim(-0.58, nrows - 0.45)

    ax.set_xticks(np.arange(ncols))
    ax.set_xticklabels(col_labels, rotation=90, ha="center", va="top", fontsize=11.5, color="#111111")
    ax.set_yticks(np.arange(nrows))
    ax.set_yticklabels(row_labels, fontsize=12.5, color="#111111")

    ax.tick_params(axis="x", length=5.5, width=0.85, color="#111111", pad=6)
    ax.tick_params(axis="y", length=5.5, width=0.85, color="#111111", pad=7)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    # Right-side size legend axes ("组内占比 (%)")
    ax_leg = fig.add_axes([0.775, 0.575, 0.180, 0.255])
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    ax_leg.text(
        0.50, 0.84, "组内占比 (%)",
        ha="center", va="center", fontsize=12.0, color="#111111",
    )

    leg_vals = [20, 40, 60, 80, 100]
    leg_xs = [0.09, 0.27, 0.46, 0.67, 0.89]
    leg_sizes = [(v / 100.0) * 235.0 for v in leg_vals]
    ax_leg.scatter(
        leg_xs, [0.55] * len(leg_vals),
        s=leg_sizes,
        c=legend_color,
        edgecolors="#111111",
        linewidths=0.85,
        clip_on=False,
    )
    for lx, lv in zip(leg_xs, leg_vals):
        ax_leg.text(
            lx, 0.25, f"{lv}",
            ha="center", va="center", fontsize=11.0, color="#111111",
        )

    # Right-side horizontal colorbar ("组内特征 / 归一化均值") — pure vector so SVG live-recolors cleanly
    cax = fig.add_axes([0.806, 0.260, 0.118, 0.055])
    grad = np.linspace(0.0, 1.0, 64).reshape(1, -1)
    cax.pcolormesh(np.linspace(0.0, 1.0, 65), [0.0, 1.0], grad, cmap=cmap, vmin=0.0, vmax=1.0, shading="flat", rasterized=False)
    cax.set_yticks([])
    cax.set_xticks([0.0, 0.5, 1.0])
    cax.set_xticklabels(["0", "0.5", "1.0"], fontsize=11.0, color="#111111")
    cax.tick_params(axis="x", length=0, pad=6)
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.95)
        sp.set_color("#111111")

    cax.set_title("组内特征\n归一化均值", fontsize=12.0, color="#111111", pad=8, linespacing=1.18)

    # Bold lowercase panel label 'a' positioned cleanly near top of plot
    fig.text(0.048, 0.940, "a", fontsize=21, fontweight="bold", ha="left", va="top", color="#000000")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
