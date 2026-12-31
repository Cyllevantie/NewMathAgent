# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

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


def _resolve_colors():
    default_colors = [
        "#FFBD00",  # 区域 A - 实心菱形
        "#FF5400",  # 区域 B - 实心上三角
        "#FF0054",  # 区域 C - 实心圆
        "#D90429",  # 区域 D - 空心菱形
        "#73D2DE",  # 区域 E - 空心上三角
        "#0000F5",  # 区域 F - 空心圆
    ]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 6:
            return pal[:6]
        return [pal[i % len(pal)] for i in range(6)]
    return default_colors


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    series_labels = ["区域 A", "区域 B", "区域 C", "区域 D", "区域 E", "区域 F"]
    markers = ["D", "^", "o", "D", "^", "o"]
    filled = [True, True, True, False, False, False]
    marker_sizes = [5.8, 6.8, 5.6, 5.8, 6.8, 5.8]

    # 四个分面的数据：(面板标题, 自下而上各水平标签, 每个水平的数据列表；None表示基准水平0)
    # 每条记录为 (点估计, 置信区间下界, 置信区间上界)
    panels = [
        {
            "facet": "主导主体",
            "labels": ["企业主体", "公共机构"],
            "ylim": (-0.98, 1.80),
            "rect": [0.194, 0.8202, 0.5993, 0.1748],
            "data": [
                # 企业主体
                [
                    (-0.246, -0.316, -0.175),
                    (-0.098, -0.172, -0.027),
                    (-0.105, -0.180, -0.027),
                    (-0.036, -0.119,  0.048),
                    (-0.056, -0.144,  0.031),
                    (-0.088, -0.166, -0.011),
                ],
                # 公共机构（基准组）
                None,
            ],
        },
        {
            "facet": "流程公平性",
            "labels": ["多方公众协商", "专家评估协商", "无协商机制"],
            "ylim": (-0.81, 2.81),
            "rect": [0.194, 0.5768, 0.5993, 0.2307],
            "data": [
                # 多方公众协商
                [
                    (1.362, 1.241, 1.483),
                    (1.459, 1.335, 1.583),
                    (1.296, 1.180, 1.413),
                    (1.688, 1.541, 1.839),
                    (1.032, 0.893, 1.171),
                    (1.196, 1.066, 1.327),
                ],
                # 专家评估协商
                [
                    (1.259, 1.141, 1.377),
                    (1.377, 1.252, 1.502),
                    (1.271, 1.155, 1.385),
                    (1.545, 1.399, 1.694),
                    (1.068, 0.929, 1.207),
                    (1.194, 1.063, 1.324),
                ],
                # 无协商机制（基准组）
                None,
            ],
        },
        {
            "facet": "分配公平性",
            "labels": ["无商业化收益", "多方收益共享", "单一主体独享"],
            "ylim": (-0.81, 2.81),
            "rect": [0.194, 0.3206, 0.5993, 0.2307],
            "data": [
                # 无商业化收益
                [
                    (0.815, 0.701, 0.929),
                    (0.836, 0.721, 0.952),
                    (0.680, 0.573, 0.790),
                    (0.889, 0.754, 1.021),
                    (0.327, 0.195, 0.459),
                    (0.512, 0.393, 0.623),
                ],
                # 多方收益共享
                [
                    (0.940, 0.829, 1.052),
                    (0.890, 0.776, 1.004),
                    (0.682, 0.571, 0.793),
                    (1.237, 1.102, 1.372),
                    (0.759, 0.618, 0.879),
                    (0.644, 0.523, 0.760),
                ],
                # 单一主体独享（基准组）
                None,
            ],
        },
        {
            "facet": "处理容量等级",
            "labels": ["高处理容量", "中处理容量", "低处理容量"],
            "ylim": (-0.81, 2.81),
            "rect": [0.194, 0.0614, 0.5993, 0.2307],
            "data": [
                # 高处理容量
                [
                    (0.718, 0.568, 0.865),
                    (0.928, 0.782, 1.074),
                    (0.936, 0.782, 1.091),
                    (0.617, 0.454, 0.782),
                    (1.016, 0.846, 1.188),
                    (0.237, 0.090, 0.384),
                ],
                # 中处理容量
                [
                    (0.361, 0.212, 0.509),
                    (0.543, 0.401, 0.685),
                    (0.558, 0.407, 0.707),
                    (0.476, 0.312, 0.640),
                    (0.820, 0.654, 0.985),
                    (0.181, 0.037, 0.326),
                ],
                # 低处理容量（基准组）
                None,
            ],
        },
    ]

    # 画布尺寸与参考图纵横比 (1500/1335 = 1.1236) 严格一致
    fig = plt.figure(figsize=(9.0, 8.01), facecolor="#FFFFFF")

    # 隐形角点锚点锁定 tight bbox 纵横比
    fig.patches.append(
        Rectangle((0.0, 0.0), 0.002, 0.002, transform=fig.transFigure, facecolor="#FFFFFF", edgecolor="#FFFFFF", linewidth=0)
    )
    fig.patches.append(
        Rectangle((0.998, 0.998), 0.002, 0.002, transform=fig.transFigure, facecolor="#FFFFFF", edgecolor="#FFFFFF", linewidth=0)
    )

    offsets = np.linspace(0.375, -0.375, 6)
    xticks = [-0.5, 0.0, 0.5, 1.0, 1.5, 2.0]
    xtick_labels = ["-0.5", "0", "0.5", "1.0", "1.5", "2.0"]

    for pidx, panel in enumerate(panels):
        ax = fig.add_axes(panel["rect"])
        ax.set_facecolor("#FFFFFF")

        # 边框样式
        for spine in ax.spines.values():
            spine.set_color("#222222")
            spine.set_linewidth(0.85)

        # 零效应参考虚线
        ax.axvline(0.0, color="#6E6E6E", linestyle=(0, (4.5, 3.8)), linewidth=1.15, zorder=1)

        n_levels = len(panel["labels"])
        y_positions = np.arange(n_levels)

        # 绘制各水平、各区域的点估计与95%置信区间
        for lvl_idx, row in enumerate(panel["data"]):
            y_base = y_positions[lvl_idx]
            for s_idx in range(6):
                y = y_base + offsets[s_idx]
                c = colors[s_idx]
                mk = markers[s_idx]
                ms = marker_sizes[s_idx]
                mfc = c if filled[s_idx] else "none"
                mew = 0.7 if filled[s_idx] else 1.25

                if row is None:
                    ax.plot(
                        0.0,
                        y,
                        marker=mk,
                        markersize=ms,
                        markerfacecolor=mfc,
                        markeredgecolor=c,
                        markeredgewidth=mew,
                        linestyle="none",
                        zorder=4,
                    )
                else:
                    est, lo, hi = row[s_idx]
                    ax.errorbar(
                        est,
                        y,
                        xerr=[[est - lo], [hi - est]],
                        fmt=mk,
                        color=c,
                        ecolor=c,
                        elinewidth=1.25,
                        capsize=2.2,
                        capthick=1.1,
                        markersize=ms,
                        markerfacecolor=mfc,
                        markeredgecolor=c,
                        markeredgewidth=mew,
                        zorder=3,
                    )

        ax.set_xlim(-0.5, 2.0)
        ax.set_ylim(panel["ylim"])
        ax.set_yticks(y_positions)
        ax.set_yticklabels(panel["labels"], fontsize=10.5, color="#1A1A1A")
        ax.tick_params(axis="y", direction="out", length=4.5, width=0.8, color="#222222", pad=6)

        if pidx == len(panels) - 1:
            ax.set_xticks(xticks)
            ax.set_xticklabels(xtick_labels, fontsize=10.5, color="#1A1A1A")
            ax.tick_params(axis="x", direction="out", length=4.5, width=0.8, color="#222222", pad=5)
        else:
            ax.set_xticks([])
            ax.tick_params(axis="x", length=0)

        # 右侧旋转分面标签
        ry = panel["rect"][1] + panel["rect"][3] / 2.0
        fig.text(
            0.818,
            ry,
            panel["facet"],
            rotation=-90,
            va="center",
            ha="center",
            fontsize=11.0,
            color="#1A1A1A",
        )

    # 共享坐标轴标题
    fig.text(
        0.028,
        0.50,
        "四类系统配置属性的不同水平",
        rotation=90,
        va="center",
        ha="center",
        fontsize=12.0,
        color="#1A1A1A",
    )
    fig.text(
        0.194 + 0.5993 / 2.0,
        0.014,
        "平均边际效应 (AMCE)",
        va="center",
        ha="center",
        fontsize=12.0,
        color="#1A1A1A",
    )

    # 右侧无框图例（含横线以还原森林图图例样式）
    handles = []
    for s_idx in range(6):
        c = colors[s_idx]
        mk = markers[s_idx]
        ms = marker_sizes[s_idx]
        mfc = c if filled[s_idx] else "none"
        mew = 0.7 if filled[s_idx] else 1.25
        handles.append(
            Line2D(
                [0],
                [0],
                color=c,
                linewidth=1.3,
                marker=mk,
                markersize=ms,
                markerfacecolor=mfc,
                markeredgecolor=c,
                markeredgewidth=mew,
                label=series_labels[s_idx],
            )
        )

    leg = fig.legend(
        handles=handles,
        title="评估区域",
        loc="center left",
        bbox_to_anchor=(0.868, 0.50),
        frameon=False,
        fontsize=10.2,
        title_fontsize=11.2,
        handlelength=1.45,
        handletextpad=0.65,
        labelspacing=0.58,
        borderaxespad=0.0,
    )
    leg._legend_box.align = "left"

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
