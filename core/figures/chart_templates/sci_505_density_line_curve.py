import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    default_colors = ["#C0C0C0", "#F0BF29", "#2F77A7"]
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return [pal[0], pal[2] if len(pal) > 3 else pal[1], pal[1]]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(v)) for v in (0.18, 0.55, 0.88)]
    return default_colors


def _build_group_samples():
    # 三组观测值（基于原图分布形态与地毯图位置重建）
    group_base = np.array([
        2.42, 2.66, 2.83, 2.97, 3.12, 3.30, 3.55, 3.74, 3.89, 4.02,
        4.14, 4.24, 4.35, 4.44, 4.52, 4.61, 4.72, 4.86, 5.01, 5.14,
        5.26, 5.36, 5.44, 5.51, 5.58, 5.65, 5.71, 5.79, 5.88, 6.00,
        6.14, 6.28, 6.46, 6.60,
    ])
    group_a = np.array([
        1.98, 2.15, 2.34, 2.48, 2.60, 2.84, 2.97, 3.07, 3.18, 3.30,
        3.42, 3.51, 3.58, 3.63, 3.69, 3.75, 3.83, 3.94, 4.10, 4.27,
        4.42, 4.55, 4.68, 4.79, 4.92, 5.05, 5.18, 5.34, 6.38, 6.66,
        6.89, 7.04,
    ])
    group_b = np.array([
        1.72, 1.76, 1.81, 2.12, 2.44, 2.68, 2.92, 3.12, 3.26, 3.37,
        3.45, 3.52, 3.58, 3.63, 3.68, 3.73, 3.79, 3.86, 3.96, 4.09,
        4.26, 4.46, 4.67, 4.84, 4.99, 5.14, 5.28, 5.42, 5.56, 5.73,
        6.04,
    ])
    return [
        ("基线", group_base),
        ("工况A", group_a),
        ("工况B", group_b),
    ]


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    groups = _build_group_samples()

    fig = plt.figure(figsize=(4.05, 3.82), facecolor="#FFFFFF")
    gs = fig.add_gridspec(
        2,
        1,
        height_ratios=[194, 25],
        hspace=0.0,
        left=0.118,
        right=0.900,
        top=0.872,
        bottom=0.284,
    )
    ax_kde = fig.add_subplot(gs[0])
    ax_rug = fig.add_subplot(gs[1], sharex=ax_kde)

    x_grid = np.linspace(0.0, 9.0, 600)
    bw_factor = 0.42

    # 先绘核密度曲线（按原图层次：基线在最下，工况A居中，工况B在最上）
    kde_lines = []
    for (label, vals), color in zip(groups, colors):
        kde = gaussian_kde(vals, bw_method=bw_factor)
        y = kde(x_grid)
        # 截断极小尾部使其与原图起止范围一致（阈值约为峰值 0.25%）
        y_norm = y / np.max(y)
        mask = y_norm >= 0.0025
        idx = np.where(mask)[0]
        if len(idx) > 1:
            xs = x_grid[idx[0] : idx[-1] + 1]
            ys = y_norm[idx[0] : idx[-1] + 1]
            ys[0] = 0.0
            ys[-1] = 0.0
        else:
            xs, ys = x_grid, y_norm
        (ln,) = ax_kde.plot(
            xs,
            ys,
            color=color,
            linewidth=2.35,
            solid_capstyle="round",
            solid_joinstyle="round",
            label=label,
            zorder=2,
        )
        kde_lines.append(ln)

    # 再绘地毯图（垂直细线填充盒体）
    for (_, vals), color in zip(groups, colors):
        ax_rug.vlines(
            vals,
            ymin=0.10,
            ymax=0.90,
            colors=color,
            linewidth=1.25,
            alpha=0.95,
            zorder=2,
        )

    # 上子图坐标轴样式
    ax_kde.set_xlim(0.0, 9.0)
    ax_kde.set_ylim(0.0, 1.25)
    ax_kde.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00, 1.25])
    ax_kde.set_yticklabels([])
    ax_kde.tick_params(axis="y", direction="out", length=4.8, width=1.0, color="#1A1A1A")
    ax_kde.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    ax_kde.spines["top"].set_visible(False)
    ax_kde.spines["right"].set_visible(False)
    ax_kde.spines["bottom"].set_visible(False)
    ax_kde.spines["left"].set_linewidth(1.0)
    ax_kde.spines["left"].set_color("#1A1A1A")
    ax_kde.set_facecolor("#FFFFFF")

    # 下子图（地毯图盒）坐标轴样式
    ax_rug.set_ylim(0.0, 1.0)
    ax_rug.set_yticks([])
    ax_rug.set_xticks([0, 2, 4, 6, 8])
    ax_rug.set_xticklabels(["0", "2", "4", "6", "8"], fontsize=11.5, color="#111111")
    ax_rug.tick_params(
        axis="x",
        direction="out",
        length=4.5,
        width=1.0,
        pad=5.0,
        color="#1A1A1A",
    )
    for side in ("top", "bottom", "left", "right"):
        ax_rug.spines[side].set_visible(True)
        ax_rug.spines[side].set_linewidth(1.0)
        ax_rug.spines[side].set_color("#1A1A1A")
    ax_rug.set_facecolor("#FFFFFF")
    ax_rug.set_xlabel("特征结构长度 (μm)", fontsize=12.0, labelpad=8.0, color="#111111")

    # 顶部单行图例（与原图对齐，色条水平对齐最上方 y 刻度线）
    leg = ax_kde.legend(
        handles=kde_lines,
        loc="center left",
        bbox_to_anchor=(0.015, 0.995),
        ncol=3,
        frameon=False,
        handlelength=1.15,
        handletextpad=0.45,
        columnspacing=1.05,
        fontsize=11.2,
    )
    for txt in leg.get_texts():
        txt.set_color("#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
