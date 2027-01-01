# -*- coding: utf-8 -*-
"""
d09145: 风险比森林图（1:1 复刻，全中文化与领域脱敏版）
依赖: 仅标准库 + numpy + matplotlib（及 nma_runtime.core.figures.plot_utils）
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch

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


def _resolve_colors():
    """默认严格使用原图配色；换色模式下切换为 get_palette('auto') / NMA_FIG_CMAP。"""
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if not pal:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        dot_color = pal[0]
        bar_color = pal[1 % len(pal)]
        ref_color = pal[3 % len(pal)] if len(pal) > 3 else pal[1 % len(pal)]
        spine_color = ref_color
        arrow_color = pal[2 % len(pal)] if len(pal) > 2 else bar_color
        text_color = ref_color
        return dot_color, bar_color, ref_color, spine_color, arrow_color, text_color

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        dot_color = cmap(0.82)
        bar_color = cmap(0.28)
        ref_color = cmap(0.18)
        spine_color = cmap(0.18)
        arrow_color = cmap(0.45)
        text_color = cmap(0.15)
        return dot_color, bar_color, ref_color, spine_color, arrow_color, text_color

    # 原图精确配色：纯红圆点 + 纯黑线框与文字
    return "#E61410", "#000000", "#000000", "#000000", "#000000", "#000000"


def build_figure() -> plt.Figure:
    dot_color, bar_color, ref_color, spine_color, arrow_color, text_color = _resolve_colors()

    # 自下而上排列：与原图 4 条因素行一一对应
    records = [
        ("影响渗透深度\n(S3-S4 vs. S1-S2)", 2.00, 1.31, 3.03),
        ("节点响应状态\n(C1-C3 vs. C0)", 1.89, 1.25, 2.87),
        ("系统分期\n(III/IV vs. I/II)", 1.98, 1.33, 3.01),
        ("指标 M1\n(高值 vs. 低值)", 1.89, 1.27, 2.82),
    ]

    fig = plt.figure(figsize=(6.40, 4.90), facecolor="#FFFFFF")
    # 精确匹配原图 (1072x820, AR=1.307) 的数据区比例
    ax = fig.add_axes([0.395, 0.215, 0.552, 0.655], facecolor="#FFFFFF")

    y_vals = np.arange(len(records), dtype=float)
    y_bottom = -0.74
    y_top_ref = 3.68
    y_arrow = 4.08

    # 隐藏全部默认边框
    for side in ("top", "right", "left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])

    # 手绘底部 X 轴主线与朝下刻度（0, 1, 2, 3, 4）
    lw_axis = 1.80
    ax.plot([0.0, 4.0], [y_bottom, y_bottom], color=spine_color, lw=lw_axis, solid_capstyle="projecting", clip_on=False, zorder=2)
    tick_len_x = 0.165
    for xt in (0, 1, 2, 3, 4):
        ax.plot([xt, xt], [y_bottom, y_bottom - tick_len_x], color=spine_color, lw=lw_axis, clip_on=False, zorder=2)
        ax.text(
            xt,
            y_bottom - 0.26,
            str(xt),
            ha="center",
            va="top",
            fontsize=15.5,
            color=text_color,
        )

    # X 轴标题
    ax.text(
        2.0,
        y_bottom - 0.78,
        "风险比 HR (95% CI)",
        ha="center",
        va="top",
        fontsize=16.5,
        color=text_color,
    )

    # 手绘 x = 1 垂直参考线及朝左刻度
    ax.plot([1.0, 1.0], [y_bottom, y_top_ref], color=ref_color, lw=lw_axis, solid_capstyle="butt", clip_on=False, zorder=2)
    tick_len_y = 0.12
    cap_half = 0.175

    # 绘制置信区间误差棒、端帽、红色圆点与左侧行标签
    for y, (label, est, lo, hi) in zip(y_vals, records):
        # 垂直参考线上的朝左刻度
        ax.plot([1.0 - tick_len_y, 1.0], [y, y], color=ref_color, lw=lw_axis, solid_capstyle="butt", zorder=2)

        # 水平置信区间线段
        ax.plot([lo, hi], [y, y], color=bar_color, lw=1.85, solid_capstyle="butt", zorder=3)
        # 左右竖直端帽
        ax.plot([lo, lo], [y - cap_half, y + cap_half], color=bar_color, lw=1.85, solid_capstyle="butt", zorder=3)
        ax.plot([hi, hi], [y - cap_half, y + cap_half], color=bar_color, lw=1.85, solid_capstyle="butt", zorder=3)

        # 点估计实心圆点
        ax.scatter(
            [est],
            [y],
            s=235,
            facecolor=dot_color,
            edgecolor=dot_color,
            linewidths=0.4,
            zorder=4,
        )

        # 左侧双行标签（右对齐，位置贴近 x=0.22，复刻原图紧凑对齐）
        ax.text(
            0.22,
            y,
            label,
            ha="right",
            va="center",
            fontsize=15.5,
            linespacing=1.18,
            color=text_color,
            clip_on=False,
        )

    # 顶部双向箭头（自 x=1 两侧留出小缝隙分别向左/向右延伸）
    left_arrow = FancyArrowPatch(
        (0.97, y_arrow),
        (0.30, y_arrow),
        arrowstyle="-|>,head_length=9.5,head_width=6.2",
        lw=1.60,
        color=arrow_color,
        shrinkA=0,
        shrinkB=0,
        clip_on=False,
        zorder=3,
    )
    right_arrow = FancyArrowPatch(
        (1.03, y_arrow),
        (1.70, y_arrow),
        arrowstyle="-|>,head_length=9.5,head_width=6.2",
        lw=1.60,
        color=arrow_color,
        shrinkA=0,
        shrinkB=0,
        clip_on=False,
        zorder=3,
    )
    ax.add_patch(left_arrow)
    ax.add_patch(right_arrow)

    # 顶部方向说明双行文字（底行与箭头水平对齐）
    ax.text(
        0.22,
        y_arrow - 0.16,
        "有利\n状态趋势",
        ha="right",
        va="bottom",
        fontsize=15.5,
        linespacing=1.16,
        color=text_color,
        clip_on=False,
    )
    ax.text(
        1.78,
        y_arrow - 0.16,
        "不利\n状态趋势",
        ha="left",
        va="bottom",
        fontsize=15.5,
        linespacing=1.16,
        color=text_color,
        clip_on=False,
    )

    ax.set_xlim(0.0, 4.0)
    ax.set_ylim(y_bottom, 4.30)

    # 左上角面板标签 G（并加透明角标以稳固 tight bbox 比例接近 1.307）
    fig.text(0.036, 0.955, "G", fontsize=25.5, fontweight="bold", ha="left", va="top", color=text_color)
    fig.text(0.012, 0.988, " ", fontsize=2, alpha=0.0)
    fig.text(0.988, 0.012, " ", fontsize=2, alpha=0.0)

    return fig


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
