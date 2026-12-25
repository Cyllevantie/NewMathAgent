# -*- coding: utf-8 -*-
"""d00056: 特征重要性秩次排序曲线与头部显著项引线标注图 (1:1 Cell Style Replica)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import FancyBboxPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402


def _darken(hex_color: str, factor: float = 0.78) -> str:
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors() -> dict[str, str]:
    has_override = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if has_override:
        pal = get_palette("auto")
        dot_color = pal[0]
        formula_color = _darken(pal[0], 0.80)
        top_dot_color = pal[1] if len(pal) > 1 else _darken(pal[0], 0.86)
        # 确保换色模式下头部高亮和主曲线明显区分且协调
        if top_dot_color.lower() == dot_color.lower():
            top_dot_color = _darken(dot_color, 0.84)
        accent_border = _darken(dot_color, 0.55)
    else:
        # 100% 忠实原图 Cell 藕粉/玫红配色
        dot_color = "#DC8EB7"
        top_dot_color = "#D87EAA"
        formula_color = "#CC5D96"
        accent_border = "#A54F7B"
    return {
        "dot": dot_color,
        "top_dot": top_dot_color,
        "formula": formula_color,
        "accent_border": accent_border,
        "ink": "#181818",
        "sphere_dark": "#4A4847",
        "sphere_mid": "#858280",
        "sphere_hi": "#D2D0CE",
    }


def _build_rank_curve() -> tuple[np.ndarray, np.ndarray]:
    """合成与原图 1:1 形状吻合的 86 个排序组合评分数据。"""
    # 分段锚点 (标准化 x 位置 0..1, 评分 y 0..1)
    anchors_x = np.array([
        0.00, 0.02, 0.04, 0.06, 0.12, 0.22, 0.34, 0.45,
        0.54, 0.61, 0.68, 0.76, 0.84, 0.90, 0.935, 0.955,
        0.972, 0.986, 1.00
    ])
    anchors_y = np.array([
        0.100, 0.108, 0.132, 0.172, 0.188, 0.214, 0.242, 0.258,
        0.278, 0.286, 0.318, 0.354, 0.370, 0.402, 0.422, 0.448,
        0.546, 0.582, 0.634
    ])

    n_main = 83
    u = np.linspace(0.0, 0.958, n_main)
    y_main = np.interp(u, anchors_x, anchors_y)

    # 加入微弱且单调的局部阶梯波动，再现真实排序分布的细微起伏感
    rng = np.random.default_rng(202504)
    jitter = rng.normal(0.0, 0.0038, size=n_main)
    y_main = np.sort(np.clip(y_main + jitter, 0.098, 0.468))

    # 微调前 4 个点和第 5 个小跃升点，贴合原图左端形态
    y_main[0] = 0.100
    y_main[1] = 0.108
    y_main[2] = 0.132
    y_main[3] = 0.171
    # 右端拐点前的抬升
    y_main[-2] = 0.452
    y_main[-1] = 0.466

    # 最右侧 3 个显著高分头部离群点
    u_top = np.array([0.972, 0.986, 1.000])
    y_top = np.array([0.546, 0.582, 0.634])

    x_all = np.concatenate([u, u_top])
    y_all = np.concatenate([y_main, y_top])
    # 映射到轴坐标 x in [0.092, 0.902]
    x_mapped = 0.092 + x_all * (0.902 - 0.092)
    return x_mapped, y_all


def _draw_glossy_sphere(ax: plt.Axes, x: float, y: float, dark: str, mid: str, hi: str) -> None:
    """绘制与原图 y 轴端点一致的极简 3D 灰阶金属球。"""
    ax.scatter([x], [y], s=118, facecolor=dark, edgecolor="#1A1A1A", linewidth=1.2, zorder=10, clip_on=False)
    ax.scatter([x - 0.0022], [y + 0.0038], s=54, facecolor=mid, edgecolor="none", zorder=11, clip_on=False)
    ax.scatter([x - 0.0046], [y + 0.0082], s=14, facecolor=hi, edgecolor="none", alpha=0.88, zorder=12, clip_on=False)


def main() -> None:
    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"

    colors = _resolve_colors()
    ink = colors["ink"]

    # 原图尺寸 955×808 (ar = 1.182)
    fig = plt.figure(figsize=(6.38, 5.40), facecolor="#FFFFFF")
    ax = fig.add_axes([0.172, 0.125, 0.790, 0.742])
    ax.set_facecolor("#FFFFFF")

    # 数据与主排序曲线（高密度珍珠串白边圆点）
    x_vals, y_vals = _build_rank_curve()

    # 普通主体点 (前 83 个)
    ax.scatter(
        x_vals[:-3],
        y_vals[:-3],
        s=155,
        facecolor=colors["dot"],
        edgecolor="#FFFFFF",
        linewidth=1.0,
        zorder=4,
    )
    # 头部显著 3 个高点（略强调色泽与层次）
    ax.scatter(
        x_vals[-3:],
        y_vals[-3:],
        s=168,
        facecolor=colors["top_dot"],
        edgecolor="#FFFFFF",
        linewidth=1.05,
        zorder=5,
    )

    # 坐标轴范围与极简 Cell 脊线风格
    ax.set_xlim(0.0, 1.00)
    ax.set_ylim(-0.008, 1.045)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.35)
    ax.spines["bottom"].set_linewidth(1.35)
    ax.spines["left"].set_color(ink)
    ax.spines["bottom"].set_color(ink)
    ax.spines["left"].set_bounds(0.0, 1.0)
    ax.spines["bottom"].set_bounds(0.0, 1.0)

    # 刻度：y 轴主刻度 0.0..1.0，次刻度 0.1..0.9；x 轴无刻度
    ax.set_xticks([])
    ax.set_yticks(np.linspace(0.0, 1.0, 6))
    ax.set_yticklabels([f"{v:.1f}" for v in np.linspace(0.0, 1.0, 6)], fontsize=13.5, color=ink)
    ax.set_yticks(np.linspace(0.1, 0.9, 5), minor=True)
    ax.tick_params(axis="y", which="major", length=6.8, width=1.3, direction="out", pad=6, color=ink)
    ax.tick_params(axis="y", which="minor", length=4.0, width=1.05, direction="out", color=ink)

    # 轴标题（简洁通用的中文数理建模术语）
    ax.set_ylabel("综合评分 $S$", fontsize=15.5, color=ink, labelpad=11)
    ax.set_xlabel("特征组合方案秩次排序", fontsize=15.5, color=ink, labelpad=12)

    # y 轴 0.0 和 1.0 端点的立体灰球
    _draw_glossy_sphere(ax, 0.0, 1.0, colors["sphere_dark"], colors["sphere_mid"], colors["sphere_hi"])
    _draw_glossy_sphere(ax, 0.0, 0.0, colors["sphere_dark"], colors["sphere_mid"], colors["sphere_hi"])

    # 端点虚线引出极值参数说明
    ax.plot([0.010, 0.100], [0.985, 0.870], linestyle=(0, (2.2, 2.0)), linewidth=1.1, color=ink, zorder=3)
    ax.text(0.108, 0.842, r"$D_{\mathrm{c}} = 0;\ \Omega_{\mathrm{c}} = 180^{\circ}$", fontsize=15.0, color=ink, va="center", ha="left")

    ax.plot([0.012, 0.186], [0.004, 0.048], linestyle=(0, (2.2, 2.0)), linewidth=1.1, color=ink, zorder=3)
    ax.text(0.194, 0.056, r"$D_{\mathrm{c}} = 100;\ \Omega_{\mathrm{c}} = 0^{\circ}$", fontsize=15.0, color=ink, va="center", ha="left")

    # 顶部圆角虚线公式框（与 1.0 灰球水平中心对齐）
    box_x, box_y, box_w, box_h = 0.212, 0.961, 0.630, 0.078
    formula_box = FancyBboxPatch(
        (box_x, box_y),
        box_w,
        box_h,
        boxstyle="round,pad=0.008,rounding_size=0.022",
        facecolor="#FFFFFF",
        edgecolor=ink,
        linewidth=1.5,
        linestyle=(0, (2.1, 1.9)),
        zorder=6,
        clip_on=False,
    )
    ax.add_patch(formula_box)
    ax.text(
        box_x + box_w / 2.0,
        box_y + box_h / 2.0,
        r"$S = a \cdot D_{\mathrm{c}} + b \cdot \Omega_{\mathrm{c}} + c$",
        fontsize=16.0,
        color=colors["formula"],
        ha="center",
        va="center",
        zorder=7,
    )

    # 左下基线方案引线标注（垂直向下黑箭头）
    ax.text(0.220, 0.362, "方案-PT-基准组", fontsize=14.6, color=ink, ha="center", va="center", zorder=7)
    ax.annotate(
        "",
        xy=(x_vals[0], y_vals[0] + 0.095),
        xytext=(x_vals[0], 0.320),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color=ink, lw=1.45),
        zorder=6,
    )

    # 右上头部显著项引线标注（水平向右黑箭头）
    ax.text(0.778, y_vals[-1], r"优选-G$_{2}$-S14", fontsize=14.6, color=ink, ha="right", va="center", zorder=7)
    ax.annotate(
        "",
        xy=(x_vals[-1] - 0.032, y_vals[-1]),
        xytext=(0.790, y_vals[-1]),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.28", color=ink, lw=1.45),
        zorder=6,
    )

    # 左上角面板号
    fig.text(0.036, 0.916, "H", fontsize=26, fontweight="bold", color=ink, ha="left", va="center")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
