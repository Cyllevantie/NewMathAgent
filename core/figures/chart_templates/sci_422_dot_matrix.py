import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormap():
    """Return active colormap, honoring NMA_FIG_CMAP / NMA_FIG_PALETTE hooks."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        return plt.get_cmap(cmap_env)
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            colors = [pal[2], "#F6F7F8", pal[1], pal[0]]
        elif len(pal) == 2:
            colors = [pal[1], "#F6F7F8", pal[0]]
        else:
            colors = ["#D9E7EB", "#F6F7F8", pal[0]]
        return mcolors.LinearSegmentedColormap.from_list("nma_dot_recolor", colors, N=256)

    # Default: exact Nature reference diverging blue-white-coral-crimson scale
    stops = [
        (0.00, "#D2E4EA"),
        (0.19, "#F7F8F8"),
        (0.45, "#F6A68D"),
        (0.73, "#ED5652"),
        (1.00, "#E41E1D"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("ref_dot_cmap", stops, N=256)


def _generate_data():
    """Construct realistic 7x49 block-diagonal expression matrix matching the reference."""
    rng = np.random.default_rng(422)

    clusters = [
        "核心状态簇",
        "协同调控簇",
        "高速响应簇",
        "稳态缓冲簇",
        "结构支撑簇",
        "界面传导簇",
        "外围边界簇",
    ]

    group_prefixes = ["A", "B", "C", "D", "E", "F", "G"]
    indicators = [f"指标{p}{i}" for p in group_prefixes for i in range(1, 8)]

    n_rows = len(clusters)
    n_cols = len(indicators)

    # Baseline low background expression (tiny cool pale dots)
    pct = rng.uniform(2.0, 6.2, size=(n_rows, n_cols))
    zscore = rng.uniform(-0.50, -0.18, size=(n_rows, n_cols))

    # Diagonal 7x7 blocks (exact visual size & intensity progression from reference)
    diag_pct = [
        [82, 83, 82, 79, 71, 69, 60],  # row 0: 核心状态簇
        [62, 71, 67, 65, 55, 61, 49],  # row 1: 协同调控簇
        [58, 44, 43, 47, 67, 68, 44],  # row 2: 高速响应簇
        [28, 30, 33, 55, 25, 22, 22],  # row 3: 稳态缓冲簇
        [61, 71, 75, 69, 61, 76, 63],  # row 4: 结构支撑簇
        [71, 67, 75, 67, 55, 73, 71],  # row 5: 界面传导簇
        [63, 51, 45, 57, 62, 67, 77],  # row 6: 外围边界簇
    ]
    diag_z = [
        [2.20, 2.22, 2.18, 2.16, 2.12, 2.16, 2.10],
        [2.16, 2.20, 2.18, 2.15, 2.12, 2.18, 2.10],
        [2.16, 2.12, 2.10, 2.14, 2.20, 2.22, 2.10],
        [2.12, 2.15, 2.14, 2.22, 2.08, 2.06, 2.08],
        [2.18, 2.22, 2.20, 2.16, 2.14, 2.20, 2.18],
        [2.18, 2.16, 2.20, 2.18, 2.12, 2.20, 2.22],
        [2.18, 2.15, 2.14, 2.18, 2.20, 2.22, 2.25],
    ]

    for g in range(n_rows):
        c0 = g * 7
        for k in range(7):
            pct[g, c0 + k] = diag_pct[g][k]
            zscore[g, c0 + k] = diag_z[g][k]

    # Subtle authentic off-diagonal secondary signals matching the reference image
    off_diag = [
        # (row, col, pct, z)
        (0, 13, 8.0, -0.35),
        (0, 22, 7.5, -0.38),
        (0, 31, 9.5, -0.36),
        (0, 33, 14.0, -0.32),
        (0, 40, 12.0, -0.35),
        (0, 44, 9.0, -0.34),
        (0, 45, 22.0, -0.32),
        (0, 46, 10.0, -0.25),
        (0, 48, 36.0, -0.38),
        (1, 33, 14.5, -0.34),
        (1, 48, 8.5, -0.30),
        (2, 33, 7.5, -0.32),
        (3, 9, 8.0, -0.20),
        (3, 10, 9.5, -0.18),
        (4, 12, 11.0, -0.22),
        (4, 40, 14.0, -0.34),
        (4, 43, 10.5, -0.32),
        (4, 47, 45.0, 0.56),
        (4, 48, 59.0, 0.24),
        (5, 2, 11.0, -0.24),
        (5, 28, 12.0, -0.30),
        (5, 33, 12.0, -0.32),
        (5, 47, 17.5, -0.38),
        (5, 48, 35.0, -0.40),
        (6, 28, 15.0, -0.32),
        (6, 29, 10.5, -0.30),
        (6, 31, 41.0, 0.16),
        (6, 33, 66.0, -0.10),
        (6, 34, 34.0, -0.24),
        (6, 39, 38.0, 0.26),
    ]
    for r, c, p, z in off_diag:
        pct[r, c] = p
        zscore[r, c] = z

    return clusters, indicators, pct, zscore


def _pct_to_area(pct):
    """Map expressed percentage [0, 100] to scatter marker area in points^2."""
    return np.clip(pct, 0.5, 100.0) * 1.38


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    clusters, indicators, pct, zscore = _generate_data()
    n_rows, n_cols = pct.shape

    cmap = _build_colormap()
    vmin, vmax = -0.58, 2.38
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax)

    # Exact target aspect ratio 1495 / 580 = 2.578
    fig = plt.figure(figsize=(10.35, 4.01), facecolor="#FFFFFF")

    # Main dot-plot axes (equal aspect: 49x7 matrix -> width/height ≈ 7.0)
    ax = fig.add_axes([0.118, 0.440, 0.858, 0.320])
    ax.set_facecolor("#FFFFFF")

    xs, ys = np.meshgrid(np.arange(n_cols), np.arange(n_rows))
    ax.scatter(
        xs.ravel(),
        ys.ravel(),
        s=_pct_to_area(pct.ravel()),
        c=zscore.ravel(),
        cmap=cmap,
        norm=norm,
        edgecolors="none",
        linewidths=0.0,
        zorder=3,
        clip_on=True,
    )

    ax.set_xlim(-0.72, n_cols - 0.28)
    ax.set_ylim(n_rows - 0.30, -0.70)
    ax.set_aspect("equal", adjustable="box")

    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(indicators, rotation=90, ha="center", va="top", fontsize=7.6, color="#1A1A1A")
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(clusters, fontsize=9.3, color="#1A1A1A")

    ax.tick_params(axis="x", which="major", length=3.2, width=0.72, color="#222222", pad=2.6, top=False)
    ax.tick_params(axis="y", which="major", length=3.2, width=0.72, color="#222222", pad=4.0, right=False)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#222222")
        spine.set_linewidth(0.78)

    # Top group brackets spanning each 7-indicator block
    bracket_y0 = -0.78
    bracket_y1 = -1.24
    for g in range(7):
        x0 = g * 7 - 0.22
        x1 = g * 7 + 6 + 0.22
        ax.plot(
            [x0, x0, x1, x1],
            [bracket_y0, bracket_y1, bracket_y1, bracket_y0],
            color="#222222",
            linewidth=0.80,
            solid_capstyle="projecting",
            solid_joinstyle="miter",
            clip_on=False,
        )

    # Main title centered above the brackets
    fig.text(
        0.547,
        0.816,
        "多维观测矩阵（101 个样本）",
        ha="center",
        va="bottom",
        fontsize=10.8,
        color="#1A1A1A",
    )

    # Panel label top-left
    fig.text(
        0.025,
        0.868,
        "d",
        ha="left",
        va="center",
        fontsize=15.0,
        fontweight="bold",
        color="#111111",
    )

    # Bottom-left size legend (表达占比)
    leg_y = 0.175
    ax_leg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])

    ax_leg.text(0.398, leg_y, "表达占比", ha="right", va="center", fontsize=9.4, color="#1A1A1A")
    legend_items = [
        (25, 0.415, 0.425),
        (50, 0.456, 0.469),
        (75, 0.502, 0.518),
    ]
    for val, x_dot, x_txt in legend_items:
        ax_leg.scatter(
            [x_dot],
            [leg_y],
            s=_pct_to_area(val),
            c="#000000",
            edgecolors="none",
            zorder=4,
        )
        ax_leg.text(x_txt, leg_y, f"{val}", ha="left", va="center", fontsize=9.0, color="#1A1A1A")

    # Bottom-right continuous colorbar (平均强度 z 分数)
    ax_leg.text(
        0.770,
        leg_y,
        "平均强度（$z$ 分数）",
        ha="right",
        va="center",
        fontsize=9.4,
        color="#1A1A1A",
    )

    cax = fig.add_axes([0.782, 0.151, 0.136, 0.049])
    grad = np.linspace(vmin, vmax, 512)[np.newaxis, :]
    cax.imshow(grad, aspect="auto", cmap=cmap, norm=norm, extent=[vmin, vmax, 0, 1])
    cax.set_yticks([])
    cax.set_xticks([0, 1, 2])
    cax.set_xticklabels(["0", "1", "2"], fontsize=8.8, color="#1A1A1A")
    cax.tick_params(axis="x", which="major", length=3.0, width=0.72, color="#222222", pad=2.5, top=False)
    for spine in cax.spines.values():
        spine.set_visible(True)
        spine.set_color("#222222")
        spine.set_linewidth(0.72)

    # Invisible full-canvas margin guard to keep exact 2.578 aspect ratio with bbox_inches="tight"
    ax_leg.add_patch(Rectangle((0.0, 0.0), 1.0, 1.0, facecolor="none", edgecolor="none", linewidth=0))

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
