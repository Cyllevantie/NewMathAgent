# -*- coding: utf-8 -*-
"""1:1 复刻 d00492: 交互信号通道气泡热图矩阵 (去敏中文化纯代码实现)."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = (
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if cmap_env:
        return plt.get_cmap(cmap_env)
    if pal_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return LinearSegmentedColormap.from_list("nma_auto_seq", pal[:6], N=256)
    # 严格还原原图色阶：深紫 -> 靛蓝 -> 青绿 -> 翠绿 -> 黄绿 -> 亮黄
    ref_stops = [
        (0.00, "#270341"),
        (0.18, "#3A2D70"),
        (0.36, "#2D6A8E"),
        (0.52, "#288985"),
        (0.70, "#51B564"),
        (0.86, "#9CCD3B"),
        (1.00, "#F1F313"),
    ]
    return LinearSegmentedColormap.from_list("ref_signal_map", ref_stops, N=256)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00492.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_cmap()
    norm = Normalize(vmin=0.0, vmax=1.0)

    # 去敏与中文化标签（保留与原图匹配的字符长度分布）
    row_labels = [
        "簇A → 簇A",
        "簇A → 簇B",
        "簇B → 簇A",
        "簇B → 簇B",
    ]
    col_labels = [
        "邻接A",
        "引导B",
        "锚定C",
        "门控D",
        "聚合E",
        "主干耦合F",
        "节点桥接G",
        "边界H",
        "链路I",
        "直连J",
        "缓冲K",
        "增益L",
        "紧联M",
        "层级支撑N",
        "阻尼O",
        "协同联P",
        "闭锁Q",
        "外围稳态R",
        "调控S",
        "导向T",
        "标识U",
    ]

    # 矩阵数据：(行索引, 列索引, 大小等级 'L'=P<0.01 / 'S'=P<0.05, 归一化概率值)
    records = [
        # Row 0: 簇A → 簇A
        (0, 0, "L", 0.65),
        (0, 2, "L", 0.19),
        (0, 3, "L", 0.54),
        (0, 4, "L", 1.00),
        (0, 5, "L", 0.89),
        (0, 6, "L", 0.87),
        (0, 8, "L", 0.84),
        (0, 9, "L", 0.17),
        (0, 10, "L", 0.78),
        (0, 11, "L", 0.44),
        (0, 12, "L", 0.72),
        (0, 13, "L", 0.84),
        (0, 14, "L", 0.34),
        (0, 15, "L", 0.44),
        (0, 16, "L", 0.35),
        (0, 17, "L", 0.56),
        (0, 18, "L", 0.14),
        # Row 1: 簇A → 簇B
        (1, 0, "L", 0.67),
        (1, 2, "L", 0.05),
        (1, 3, "L", 0.32),
        (1, 4, "L", 0.83),
        (1, 5, "L", 0.87),
        (1, 6, "L", 0.76),
        (1, 8, "L", 0.82),
        (1, 9, "L", 0.03),
        (1, 10, "S", 0.56),
        (1, 11, "L", 0.30),
        (1, 12, "L", 0.57),
        (1, 13, "L", 0.67),
        (1, 14, "L", 0.24),
        (1, 15, "S", 0.39),
        (1, 17, "L", 0.49),
        (1, 18, "S", 0.04),
        (1, 20, "L", 0.44),
        # Row 2: 簇B → 簇A
        (2, 1, "S", 0.79),
        (2, 2, "L", 0.05),
        (2, 3, "L", 0.32),
        (2, 4, "L", 0.83),
        (2, 5, "S", 0.66),
        (2, 6, "S", 0.73),
        (2, 9, "L", 0.06),
        (2, 10, "L", 0.48),
        (2, 11, "L", 0.28),
        (2, 12, "L", 0.57),
        (2, 13, "L", 0.61),
        (2, 14, "L", 0.24),
        (2, 17, "L", 0.51),
        (2, 18, "S", 0.04),
        (2, 19, "L", 0.51),
        # Row 3: 簇B → 簇B
        (3, 7, "L", 0.58),
    ]

    fig = plt.figure(figsize=(8.34, 5.11), facecolor="#FFFFFF")

    # 精确匹配原图主坐标框归一化位置: x=[174,793]/834, y=[76,205]/511
    ax = fig.add_axes([0.208, 0.598, 0.742, 0.252])
    ax.set_facecolor("#FFFFFF")

    xs = np.array([r[1] for r in records], dtype=float)
    ys = np.array([r[0] for r in records], dtype=float)
    vs = np.array([r[3] for r in records], dtype=float)
    # 实测原图气泡饱满度：调大面积使行内相邻大气泡间隙与原图 1:1 吻合
    sizes = np.array([325.0 if r[2] == "L" else 118.0 for r in records], dtype=float)

    ax.scatter(
        xs,
        ys,
        s=sizes,
        c=vs,
        cmap=cmap,
        norm=norm,
        edgecolors="none",
        linewidths=0.0,
        zorder=3,
        clip_on=False,
    )

    ax.set_xlim(-0.58, len(col_labels) - 1 + 0.60)
    ax.set_ylim(len(row_labels) - 1 + 0.58, -0.58)

    ax.set_xticks(np.arange(len(col_labels)))
    ax.set_xticklabels(
        col_labels,
        rotation=90,
        ha="center",
        va="top",
        fontsize=10.2,
        color="#111111",
    )
    ax.set_yticks(np.arange(len(row_labels)))
    ax.set_yticklabels(row_labels, fontsize=12.5, color="#111111")

    ax.tick_params(axis="x", which="major", top=False, bottom=True, length=6.0, width=1.05, pad=5.0, color="#111111")
    ax.tick_params(axis="y", which="major", right=False, left=True, length=6.0, width=1.05, pad=5.0, color="#111111")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.05)
        spine.set_color("#111111")

    # 顶部标题（对齐原图 Ligand -> receptor 和 Signaling pathway）
    fig.text(0.068, 0.875, "源端 → 宿端", fontsize=13.5, color="#111111", ha="left", va="bottom")
    fig.text(0.579, 0.875, "交互信号通道", fontsize=13.5, color="#111111", ha="center", va="bottom")

    # 底部左侧：显著性图例
    fig.text(0.312, 0.242, "显著性", fontsize=13.5, color="#111111", ha="center", va="bottom")
    legend_handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor="#000000",
            markeredgecolor="none",
            markersize=10.6,
            label="$P < 0.05$",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor="#000000",
            markeredgecolor="none",
            markersize=17.6,
            label="$P < 0.01$",
        ),
    ]
    fig.legend(
        handles=legend_handles,
        loc="center",
        bbox_to_anchor=(0.312, 0.145),
        ncol=2,
        frameon=False,
        handletextpad=0.35,
        columnspacing=1.35,
        fontsize=11.5,
    )

    # 底部右侧：平均概率色条（精准对齐原图 x=[473,774]/834, y=[398,468]/511）
    fig.text(0.747, 0.246, "平均概率", fontsize=13.5, color="#111111", ha="center", va="bottom")
    cax = fig.add_axes([0.567, 0.084, 0.361, 0.137])
    grad = np.linspace(0.0, 1.0, 512).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=cmap, norm=norm, interpolation="bilinear", origin="lower")
    cax.set_xticks([])
    cax.set_yticks([])
    for spine in cax.spines.values():
        spine.set_visible(False)

    # 根据色条两端亮度自适应文字颜色，保证高对比可读
    lum_left = float(np.dot(cmap(0.0)[:3], [0.299, 0.587, 0.114]))
    lum_right = float(np.dot(cmap(1.0)[:3], [0.299, 0.587, 0.114]))
    cax.text(
        0.022,
        0.50,
        "最小",
        transform=cax.transAxes,
        color="#FFFFFF" if lum_left < 0.55 else "#111111",
        fontsize=11.8,
        ha="left",
        va="center",
    )
    cax.text(
        0.978,
        0.50,
        "最大",
        transform=cax.transAxes,
        color="#FFFFFF" if lum_right < 0.55 else "#111111",
        fontsize=11.8,
        ha="right",
        va="center",
    )

    # 锁定画布边界锚点以保持 1:1 纵横比与四周留白
    fig.patches.append(
        plt.Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure, facecolor="none", edgecolor="none")
    )
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
