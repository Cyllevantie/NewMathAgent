# -*- coding: utf-8 -*-
"""
d00160: 三组特征得分小提琴分布、箱线核与显著性检验横排统计联图
原图参考: Cell 三联特征签名小提琴统计图 (1277x575, ar=2.221)
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


def resolve_colors():
    """默认严格使用原图采样主色（深森绿/朱红/宝蓝）；换色模式下实时替换。"""
    default_colors = ["#1C6335", "#E42127", "#3A53A2"]
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal or has_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            # 优先选取色相区分度高的前 3 色
            return [pal[0], pal[1], pal[2]]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [matplotlib.colors.to_hex(cmap(v)) for v in (0.18, 0.55, 0.85)]
    return default_colors


def darken_hex(hex_color, factor=0.58):
    rgb = np.array(matplotlib.colors.to_rgb(hex_color))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def synthesize_distributions(seed=20250412):
    """合成与原图小提琴轮廓、分位数及显著性趋势 1:1 吻合的三组特征得分样本。"""
    rng = np.random.default_rng(seed)

    # Panel 1: 活跃/扩增状态特征得分 (右偏 + 长细拖尾 + 顶部小鼓包)
    p1_ctrl = np.concatenate([
        rng.normal(0.305, 0.055, 420),
        rng.normal(0.375, 0.065, 160),
        rng.gamma(shape=3.0, scale=0.088, size=90) + 0.33,
        rng.normal(0.83, 0.042, 22),
    ])
    p1_ctrl = np.clip(p1_ctrl, 0.16, 0.99)

    p1_a = np.concatenate([
        rng.normal(0.335, 0.062, 360),
        rng.normal(0.455, 0.085, 180),
        rng.gamma(shape=2.5, scale=0.105, size=110) + 0.40,
        rng.normal(0.88, 0.042, 36),
    ])
    p1_a = np.clip(p1_a, 0.15, 1.015)

    p1_b = np.concatenate([
        rng.normal(0.308, 0.058, 410),
        rng.normal(0.395, 0.072, 155),
        rng.gamma(shape=2.8, scale=0.09, size=85) + 0.37,
        rng.normal(0.79, 0.038, 30),
    ])
    p1_b = np.clip(p1_b, 0.17, 0.925)

    # Panel 2: 早期衰减状态特征得分 (厚实纺锤形 + 对照/工况B 底部细尾)
    p2_ctrl = np.concatenate([
        rng.normal(1.78, 0.175, 580),
        rng.normal(1.88, 0.145, 140),
        rng.normal(1.52, 0.14, 70),
        rng.uniform(1.01, 1.42, 16),
    ])
    p2_ctrl = np.clip(p2_ctrl, 1.01, 2.38)

    p2_a = np.concatenate([
        rng.normal(1.73, 0.185, 540),
        rng.normal(1.88, 0.16, 170),
        rng.normal(1.52, 0.12, 55),
    ])
    p2_a = np.clip(p2_a, 1.27, 2.34)

    p2_b = np.concatenate([
        rng.normal(1.60, 0.175, 520),
        rng.normal(1.75, 0.15, 155),
        rng.normal(1.98, 0.085, 38),
        rng.normal(1.42, 0.13, 85),
        rng.uniform(1.03, 1.32, 18),
    ])
    p2_b = np.clip(p2_b, 1.03, 2.20)

    # Panel 3: 末期衰减状态特征得分 (宽阔纺锤形，整体无显著差异)
    p3_ctrl = np.concatenate([
        rng.normal(0.08, 0.15, 340),
        rng.normal(0.28, 0.13, 240),
        rng.normal(-0.08, 0.11, 75),
    ])
    p3_ctrl = np.clip(p3_ctrl, -0.36, 0.60)

    p3_a = np.concatenate([
        rng.normal(0.11, 0.165, 390),
        rng.normal(0.28, 0.14, 195),
        rng.normal(-0.09, 0.11, 60),
        rng.normal(0.49, 0.07, 22),
    ])
    p3_a = np.clip(p3_a, -0.38, 0.66)

    p3_b = np.concatenate([
        rng.normal(0.12, 0.16, 330),
        rng.normal(0.32, 0.15, 225),
        rng.normal(0.56, 0.095, 45),
        rng.normal(-0.06, 0.09, 45),
    ])
    p3_b = np.clip(p3_b, -0.26, 0.80)

    return [
        [p1_ctrl, p1_a, p1_b],
        [p2_ctrl, p2_a, p2_b],
        [p3_ctrl, p3_a, p3_b],
    ]


def draw_violin_with_box(ax, data, pos, color, max_half_width=0.39, bw_adjust=0.92, box_width=0.20):
    """绘制出版级小提琴主体、细暗轮廓、须线、白色箱线核与加粗中位线。"""
    vals = np.asarray(data, dtype=float)
    vmin, vmax = float(vals.min()), float(vals.max())
    kde = gaussian_kde(vals)
    kde.set_bandwidth(bw_method=kde.factor * bw_adjust)

    y_grid = np.linspace(vmin, vmax, 320)
    dens = kde(y_grid)
    dens_max = float(dens.max())
    if dens_max > 0:
        half_w = dens / dens_max * max_half_width
    else:
        half_w = np.zeros_like(y_grid)

    edge_col = darken_hex(color, factor=0.52)
    ax.fill_betweenx(
        y_grid,
        pos - half_w,
        pos + half_w,
        facecolor=color,
        edgecolor=edge_col,
        linewidth=0.72,
        zorder=2,
    )

    q1, med, q3 = np.percentile(vals, [25, 50, 75])
    iqr = q3 - q1
    whisker_low = max(vmin, q1 - 1.5 * iqr)
    whisker_high = min(vmax, q3 + 1.5 * iqr)

    # 须线
    ax.plot(
        [pos, pos],
        [whisker_low, whisker_high],
        color="#1A1A1A",
        linewidth=0.75,
        solid_capstyle="butt",
        zorder=3,
    )

    # 内部白色箱线核
    box = mpatches.Rectangle(
        (pos - box_width / 2.0, q1),
        box_width,
        max(q3 - q1, 1e-6),
        facecolor="#FFFFFF",
        edgecolor="#1A1A1A",
        linewidth=0.88,
        zorder=4,
    )
    ax.add_patch(box)

    # 中位线
    ax.plot(
        [pos - box_width / 2.0, pos + box_width / 2.0],
        [med, med],
        color="#111111",
        linewidth=1.75,
        solid_capstyle="butt",
        zorder=5,
    )


def draw_sig_bracket(ax, x1, x2, y_top, leg_len, label, text_pad, fontsize=11.0):
    """绘制顶部显著性检验括号（clip_on=False 允许延伸至主脊线之上）。"""
    xs = [x1, x1, x2, x2]
    ys = [y_top - leg_len, y_top, y_top, y_top - leg_len]
    ax.plot(xs, ys, color="#111111", linewidth=1.35, solid_capstyle="butt",
            solid_joinstyle="miter", clip_on=False, zorder=6)
    ax.text(
        (x1 + x2) / 2.0,
        y_top + text_pad,
        label,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        color="#111111",
        clip_on=False,
        zorder=7,
    )


def build_figure():
    colors = resolve_colors()
    all_groups = synthesize_distributions()
    group_labels = ["对照", "工况A", "工况B"]

    panel_specs = [
        {
            "title": "活跃/扩增状态\n特征得分",
            "ylabel": "特征响应水平",
            "yticks": [0.25, 0.50, 0.75, 1.00],
            "ylim": (0.11, 1.08),
            "bw_adjust": 0.72,
            "brackets": [
                (0, 1, 1.095, 0.048, r"$P = 1.6 \times 10^{-11}$", 0.016),
                (0, 2, 1.230, 0.048, "ns", 0.016),
            ],
            "title_pad": 54,
        },
        {
            "title": "早期衰减状态\n特征得分",
            "ylabel": None,
            "yticks": [1.2, 1.6, 2.0, 2.4],
            "ylim": (0.93, 2.47),
            "bw_adjust": 0.90,
            "brackets": [
                (0, 1, 2.485, 0.075, "ns", 0.025),
                (0, 2, 2.705, 0.075, r"$P = 2.2 \times 10^{-16}$", 0.025),
            ],
            "title_pad": 54,
        },
        {
            "title": "末期衰减状态\n特征得分",
            "ylabel": None,
            "yticks": [-0.4, 0.0, 0.4, 0.8],
            "ylim": (-0.46, 0.89),
            "bw_adjust": 0.95,
            "brackets": [
                (0, 1, 0.905, 0.068, "ns", 0.022),
                (0, 2, 1.095, 0.068, "ns", 0.022),
            ],
            "title_pad": 54,
        },
    ]

    # 精确匹配原图内容块纵横比 1277x575 = 2.221
    fig, axes = plt.subplots(1, 3, figsize=(9.4, 4.42), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.125, right=0.975, bottom=0.125, top=0.655, wspace=0.38)

    for ax, groups, spec in zip(axes, all_groups, panel_specs):
        ax.set_facecolor("#FFFFFF")
        for idx, (vals, col) in enumerate(zip(groups, colors)):
            draw_violin_with_box(
                ax,
                vals,
                pos=idx,
                color=col,
                max_half_width=0.415,
                bw_adjust=spec["bw_adjust"],
                box_width=0.205,
            )

        ax.set_xlim(-0.68, 2.68)
        ax.set_ylim(*spec["ylim"])
        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels(group_labels, fontsize=12.0, color="#111111")
        ax.set_yticks(spec["yticks"])
        if spec["yticks"][0] == 0.25:
            ax.set_yticklabels([f"{v:.2f}" for v in spec["yticks"]], fontsize=12.0, color="#111111")
        else:
            ax.set_yticklabels([f"{v:.1f}" for v in spec["yticks"]], fontsize=12.0, color="#111111")

        if spec["ylabel"]:
            ax.set_ylabel(spec["ylabel"], fontsize=13.5, color="#111111", labelpad=8)

        # 去掉右、上边框，保持顶刊清爽 L 型轴线
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(1.3)
        ax.spines["left"].set_color("#111111")
        ax.spines["bottom"].set_linewidth(1.3)
        ax.spines["bottom"].set_color("#111111")

        ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=1.25,
                       color="#111111", pad=5)

        for x1, x2, y_top, leg_len, label, text_pad in spec["brackets"]:
            draw_sig_bracket(ax, x1, x2, y_top, leg_len, label, text_pad, fontsize=11.5)

        ax.set_title(
            spec["title"],
            fontsize=13.4,
            color="#111111",
            pad=spec["title_pad"],
            linespacing=1.26,
            fontweight="normal",
        )

    # 左上角面板标识（与原图构图对齐，留出充裕呼吸感）
    fig.text(0.038, 0.908, "F", fontsize=15.5, fontweight="bold", color="#111111", va="top", ha="left")
    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
