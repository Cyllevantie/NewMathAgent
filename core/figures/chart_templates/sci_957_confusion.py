# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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


def _resolve_cmap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap)
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("custom_div", [pal[0], "#F0F0F0", pal[1], pal[2]])
        elif len(pal) >= 2:
            return LinearSegmentedColormap.from_list("custom_div", [pal[0], "#F0F0F0", pal[1]])
    return plt.get_cmap("coolwarm")


def build_data():
    row_labels = [
        "主框架结构",
        "细丝支路 A",
        "中继连接支路",
        "枢纽节点",
        "主干通道",
        "外边界接口",
        "基础介质区",
        "网状传输层",
        "分拣调度模块",
        "微包单元",
        "内收缓存区",
        "清洗回收池",
        "反应处理站",
        "储能簇群区",
        "供能核心模块",
        "内核均质区",
        "内核聚集单元",
        "内核包络界面",
        "内核散斑簇群",
        "次级核心",
        "次级核心内区",
    ]
    col_labels = row_labels + ["-"]

    # 21 x 22 confusion matrix frequencies (range 0.00 - 0.75)
    mat = np.array([
        # 0: 主框架结构
        [0.00, 0.00, 0.00, 0.00, 0.01, 0.00, 0.01, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        # 1: 细丝支路 A
        [0.04, 0.16, 0.01, 0.02, 0.05, 0.05, 0.17, 0.03, 0.01, 0.01, 0.01, 0.01, 0.00, 0.00, 0.01, 0.06, 0.01, 0.00, 0.00, 0.01, 0.00, 0.33],
        # 2: 中继连接支路
        [0.05, 0.04, 0.01, 0.02, 0.07, 0.13, 0.24, 0.04, 0.04, 0.03, 0.02, 0.02, 0.01, 0.00, 0.03, 0.10, 0.01, 0.01, 0.01, 0.02, 0.00, 0.28],
        # 3: 枢纽节点
        [0.02, 0.02, 0.01, 0.22, 0.05, 0.05, 0.11, 0.02, 0.02, 0.02, 0.01, 0.01, 0.01, 0.00, 0.01, 0.06, 0.01, 0.01, 0.00, 0.02, 0.00, 0.25],
        # 4: 主干通道
        [0.06, 0.01, 0.01, 0.01, 0.16, 0.09, 0.22, 0.02, 0.01, 0.01, 0.01, 0.01, 0.00, 0.00, 0.02, 0.09, 0.01, 0.00, 0.00, 0.01, 0.00, 0.20],
        # 5: 外边界接口
        [0.01, 0.01, 0.01, 0.01, 0.01, 0.51, 0.08, 0.02, 0.01, 0.01, 0.02, 0.01, 0.00, 0.00, 0.01, 0.04, 0.01, 0.00, 0.00, 0.01, 0.00, 0.20],
        # 6: 基础介质区
        [0.01, 0.01, 0.00, 0.01, 0.02, 0.05, 0.59, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.02, 0.05, 0.01, 0.01, 0.01, 0.01, 0.00, 0.14],
        # 7: 网状传输层
        [0.01, 0.01, 0.00, 0.01, 0.01, 0.06, 0.07, 0.48, 0.02, 0.02, 0.01, 0.01, 0.01, 0.01, 0.02, 0.08, 0.01, 0.01, 0.01, 0.03, 0.01, 0.17],
        # 8: 分拣调度模块
        [0.01, 0.01, 0.00, 0.01, 0.02, 0.10, 0.09, 0.04, 0.33, 0.02, 0.04, 0.03, 0.01, 0.01, 0.02, 0.07, 0.01, 0.01, 0.00, 0.01, 0.00, 0.21],
        # 9: 微包单元
        [0.02, 0.02, 0.01, 0.01, 0.02, 0.12, 0.15, 0.05, 0.04, 0.08, 0.10, 0.09, 0.02, 0.02, 0.02, 0.09, 0.02, 0.02, 0.01, 0.02, 0.01, 0.23],
        # 10: 内收缓存区
        [0.01, 0.01, 0.00, 0.01, 0.09, 0.06, 0.05, 0.00, 0.01, 0.05, 0.61, 0.03, 0.00, 0.00, 0.02, 0.05, 0.00, 0.00, 0.00, 0.00, 0.00, 0.08],
        # 11: 清洗回收池
        [0.02, 0.08, 0.00, 0.00, 0.06, 0.08, 0.14, 0.00, 0.01, 0.07, 0.04, 0.29, 0.00, 0.00, 0.02, 0.04, 0.00, 0.00, 0.00, 0.00, 0.00, 0.15],
        # 12: 反应处理站
        [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.73, 0.00, 0.08, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        # 13: 储能簇群区
        [0.00, 0.00, 0.00, 0.00, 0.04, 0.04, 0.00, 0.04, 0.00, 0.00, 0.04, 0.04, 0.04, 0.51, 0.04, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.14],
        # 14: 供能核心模块
        [0.01, 0.01, 0.00, 0.00, 0.02, 0.05, 0.06, 0.02, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.62, 0.04, 0.01, 0.01, 0.00, 0.01, 0.00, 0.10],
        # 15: 内核均质区
        [0.01, 0.01, 0.00, 0.01, 0.02, 0.04, 0.05, 0.02, 0.01, 0.01, 0.01, 0.01, 0.01, 0.00, 0.02, 0.60, 0.01, 0.01, 0.01, 0.01, 0.00, 0.11],
        # 16: 内核聚集单元
        [0.01, 0.01, 0.01, 0.01, 0.05, 0.05, 0.18, 0.01, 0.01, 0.01, 0.02, 0.01, 0.01, 0.01, 0.01, 0.09, 0.05, 0.02, 0.04, 0.02, 0.01, 0.44],
        # 17: 内核包络界面
        [0.01, 0.01, 0.01, 0.01, 0.03, 0.08, 0.13, 0.02, 0.02, 0.02, 0.01, 0.01, 0.01, 0.00, 0.01, 0.07, 0.01, 0.24, 0.02, 0.02, 0.01, 0.27],
        # 18: 内核散斑簇群
        [0.01, 0.02, 0.01, 0.01, 0.04, 0.08, 0.16, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.00, 0.01, 0.36, 0.01, 0.02, 0.16, 0.04, 0.00, 0.24],
        # 19: 次级核心
        [0.01, 0.01, 0.00, 0.01, 0.04, 0.06, 0.12, 0.01, 0.01, 0.01, 0.01, 0.01, 0.00, 0.00, 0.01, 0.07, 0.01, 0.01, 0.01, 0.25, 0.01, 0.33],
        # 20: 次级核心内区
        [0.01, 0.02, 0.02, 0.02, 0.07, 0.05, 0.20, 0.02, 0.01, 0.02, 0.01, 0.02, 0.01, 0.01, 0.02, 0.16, 0.04, 0.02, 0.04, 0.09, 0.01, 0.39],
    ], dtype=float)

    return row_labels, col_labels, mat


def main():
    row_labels, col_labels, mat = build_data()
    cmap = _resolve_cmap()

    fig = plt.figure(figsize=(8.80, 7.44), facecolor="#FFFFFF")

    # Lock aspect ratio with invisible corner anchors
    fig.text(0.001, 0.001, ".", fontsize=1, alpha=0.0)
    fig.text(0.999, 0.999, ".", fontsize=1, alpha=0.0)

    # Panel label
    fig.text(0.045, 0.935, "f", fontsize=17, fontweight="bold", ha="left", va="center", color="#000000")

    # Main heatmap axes (exact proportions matched to 1158x979 source)
    ax_left, ax_bottom, ax_w, ax_h = 0.240, 0.255, 0.592, 0.620
    ax = fig.add_axes([ax_left, ax_bottom, ax_w, ax_h])

    im = ax.imshow(
        mat,
        cmap=cmap,
        vmin=0.0,
        vmax=0.75,
        aspect="auto",
        interpolation="nearest",
    )

    n_rows, n_cols = mat.shape
    # Ultra-subtle cell boundary lines matching pcolormesh seam texture
    for r in range(n_rows + 1):
        ax.axhline(r - 0.5, color="#FFFFFF", linewidth=0.30, alpha=0.14)
    for c in range(n_cols + 1):
        ax.axvline(c - 0.5, color="#FFFFFF", linewidth=0.30, alpha=0.14)

    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(
        col_labels,
        rotation=90,
        ha="center",
        va="top",
        fontsize=9.6,
        color="#111111",
    )
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(row_labels, fontsize=9.8, color="#111111")
    ax.tick_params(axis="both", which="both", length=0, pad=5)

    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.set_title("主基准混淆矩阵", fontsize=13.0, pad=10, color="#111111", fontweight="normal")

    # Axis titles positioned cleanly outside ticks
    fig.text(
        0.085,
        ax_bottom + ax_h * 0.5,
        "参考分类标签",
        fontsize=13.0,
        rotation=90,
        ha="center",
        va="center",
        color="#111111",
    )
    fig.text(
        ax_left + ax_w * 0.5,
        0.055,
        "目标分类标签",
        fontsize=13.0,
        ha="center",
        va="center",
        color="#111111",
    )

    # Top-aligned compact colorbar spanning top 13 of 21 rows (matching source)
    cbar_h = ax_h * (13.0 / 21.0)
    cbar_bottom = ax_bottom + ax_h - cbar_h
    cax = fig.add_axes([ax_left + ax_w + 0.010, cbar_bottom, 0.025, cbar_h])
    cbar = fig.colorbar(im, cax=cax)
    cbar.set_ticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
    cbar.set_ticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6", "0.7"])
    cbar.ax.tick_params(labelsize=10.5, length=3.0, width=0.8, pad=4, color="#222222")
    cbar.outline.set_linewidth(0.8)
    cbar.outline.set_edgecolor("#222222")
    cbar.ax.set_ylabel("频次", rotation=270, labelpad=19, fontsize=12.5, color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
