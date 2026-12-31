import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def build_figure() -> plt.Figure:
    labels = [
        "默认模块",
        "环境模块",
        "执行模块",
        "全局控制",
        "辅助聚焦",
        "成像通道",
        "定向聚焦",
        "驱动模块",
        "显著检测",
        "状态缓存",
        "副驱动端",
        "声学通道",
    ]

    bar_heights = np.array(
        [1.25, 0.95, 0.67, 0.67, 0.54, 0.50, 0.44, 0.37, 0.34, 0.33, 0.09, 0.04],
        dtype=float,
    )

    scatter_data = [
        # 默认模块
        [0.16, 0.21, 0.43, 0.96, 1.18, 1.32, 2.11, 3.06, 3.27],
        # 环境模块
        [0.00, 0.26, 0.50, 0.58, 0.70, 0.95, 1.05, 1.13, 1.27, 1.49, 1.64],
        # 执行模块
        [0.17, 0.22, 0.27, 0.46, 0.58, 0.68, 0.90, 1.13, 2.20, 3.07],
        # 全局控制
        [0.31, 0.48, 0.56, 0.62, 0.69, 0.78, 0.85, 0.98, 1.13, 1.25],
        # 辅助聚焦
        [0.08, 0.12, 0.32, 0.48, 0.57, 0.78, 0.83, 1.11, 1.73, 2.59],
        # 成像通道
        [0.00, 0.16, 0.28, 0.36, 0.46, 1.14, 1.19, 1.26, 1.44, 1.75],
        # 定向聚焦
        [0.04, 0.09, 0.17, 0.28, 0.41, 0.55, 0.87, 0.99, 1.30, 2.16],
        # 驱动模块
        [0.15, 0.23, 0.28, 0.33, 0.38, 0.42, 0.81, 0.88, 3.55],
        # 显著检测
        [0.00, 0.17, 0.25, 0.37, 0.48, 0.59, 0.79, 0.94, 1.19, 1.24, 2.19],
        # 状态缓存
        [0.00, 0.05, 0.11, 0.18, 0.26, 0.40, 0.47, 0.53, 0.59, 0.69, 2.01],
        # 副驱动端
        [0.03, 0.08, 0.12, 0.19, 0.27, 0.34, 1.99, 2.20],
        # 声学通道
        [0.00, 0.06, 0.11, 0.15, 0.19, 0.24, 0.33],
    ]

    # 主题换色适配（默认严格保持原图红+浅灰配色）
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        hi_color = pal[0]
        lo_color = pal[1] if len(pal) > 1 else pal[0]
        ring_color = pal[2] if len(pal) > 2 else pal[0]
        star_color = pal[0]
    elif cmap_env:
        cm = plt.get_cmap(cmap_env)
        hi_color = cm(0.85)
        lo_color = cm(0.32)
        ring_color = cm(0.62)
        star_color = "#111111"
    else:
        hi_color = "#FB0606"
        lo_color = "#CACACA"
        ring_color = "#8C8B8B"
        star_color = "#000000"

    bar_colors = [hi_color] + [lo_color] * (len(labels) - 1)

    fig, ax = plt.subplots(figsize=(6.6, 5.74), facecolor="#FFFFFF")
    ax.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.215, right=0.955, top=0.755, bottom=0.285)

    x = np.arange(len(labels), dtype=float)
    ax.bar(
        x,
        bar_heights,
        width=0.73,
        color=bar_colors,
        edgecolor="none",
        zorder=2,
    )

    xs_all = []
    ys_all = []
    for i, vals in enumerate(scatter_data):
        xs_all.extend([x[i]] * len(vals))
        ys_all.extend(vals)

    ax.scatter(
        xs_all,
        ys_all,
        s=108,
        facecolors="none",
        edgecolors=ring_color,
        linewidths=1.25,
        clip_on=False,
        zorder=3,
    )

    # 显著性标记 "**"
    ax.text(
        0.0,
        3.66,
        "**",
        ha="center",
        va="bottom",
        fontsize=14,
        fontweight="medium",
        color=star_color,
        clip_on=False,
        zorder=4,
    )

    # 坐标轴与刻度设置
    ax.set_xlim(-1.0, 12.0)
    ax.set_ylim(0.0, 3.55)
    ax.set_yticks([1, 2, 3])
    ax.set_yticklabels(["1", "2", "3"], fontsize=13, color="#000000")
    ax.tick_params(
        axis="y",
        direction="in",
        length=4.5,
        width=1.5,
        colors="#000000",
        pad=6,
    )

    ax.set_xticks(x)
    ax.set_xticklabels(
        labels,
        rotation=72,
        ha="right",
        va="center",
        rotation_mode="anchor",
        fontsize=10.0,
        color="#000000",
    )
    ax.tick_params(axis="x", length=0, pad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.6)
    ax.spines["bottom"].set_linewidth(1.6)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    ax.set_ylabel(
        "网络特征变化\n(欧氏距离)",
        fontsize=13,
        color="#000000",
        labelpad=12,
        linespacing=1.28,
    )

    # 居中标题与左上角子图编号
    fig.text(
        0.585,
        0.915,
        "工况扰动：各子网络变化",
        ha="center",
        va="center",
        fontsize=13.5,
        color="#000000",
    )
    fig.text(
        0.075,
        0.918,
        "d",
        ha="left",
        va="center",
        fontsize=17,
        fontweight="bold",
        color="#000000",
    )

    return fig


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.38, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
