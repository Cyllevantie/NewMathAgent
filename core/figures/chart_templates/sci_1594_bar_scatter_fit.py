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


# 原图精确配色（来自参考图色板）
DEFAULT_BAR_COLORS = [
    "#F3F3F2",  # 基准组（浅灰白）
    "#DCBF7B",  # 工况 A（暖金色）
    "#7DC8BD",  # 工况 B（青绿色）
    "#9D5D1A",  # 联合 A+B（赭棕色）
    "#E1E1E1",  # 工况 C-1（浅中性灰）
    "#E1E1E1",  # 工况 D-2（浅中性灰）
    "#E1E1E1",  # 联合 C+D（浅中性灰）
]

GROUPS = [
    "基准组",
    "工况A",
    "工况B",
    "联合A+B",
    "工况C-1",
    "工况D-2",
    "联合C+D",
]


def _resolve_bar_colors(n: int) -> list:
    """默认严格使用原图配色；换色模式下自动切换主题色板或连续色图。"""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [cmap(v) for v in np.linspace(0.15, 0.85, n)]

    if pal_name or custom_colors:
        pal = get_palette("auto")
        if pal:
            return [pal[i % len(pal)] for i in range(n)]

    return DEFAULT_BAR_COLORS[:n]


def _generate_beeswarm_x(y_vals: np.ndarray, center_x: float, half_width: float, rng: np.random.Generator) -> np.ndarray:
    """生成近似蜂群分布的散点横坐标，避免完全重叠并贴近原图紧凑点云形态。"""
    order = np.argsort(y_vals)
    y_sorted = y_vals[order]
    y_span = float(np.max(y_sorted) - np.min(y_sorted)) if len(y_sorted) > 1 else 1.0
    bin_step = max(y_span / 11.0, 1e-6)

    x_out = np.zeros_like(y_vals, dtype=float)
    placed_x = []
    placed_y = []

    for idx_pos, y in zip(order, y_sorted):
        # 在当前高度附近统计已放置点，交替向左右偏移
        nearby = [px for px, py in zip(placed_x, placed_y) if abs(py - y) < bin_step * 0.95]
        if not nearby:
            ox = rng.uniform(-0.04, 0.04) * half_width
        else:
            candidates = np.linspace(-half_width, half_width, 25)
            # 偏向靠近中心且远离邻近点
            scores = []
            for c in candidates:
                min_dist = min(abs(c - px) for px in nearby)
                score = min_dist - 0.18 * abs(c) + rng.uniform(-0.015, 0.015) * half_width
                scores.append(score)
            ox = float(candidates[int(np.argmax(scores))])
        placed_x.append(ox)
        placed_y.append(y)
        x_out[idx_pos] = center_x + ox

    return x_out


def _synthesize_panel1_data(rng: np.random.Generator) -> list[np.ndarray]:
    """合成左面板（30 min 时 R/R0）各组观测分布，复现原图均值与离散度。"""
    specs = [
        # (样本数, 目标均值, 标准差, 最小值, 最大值)
        (25, 1.09, 0.095, 0.90, 1.28),   # 基准组
        (24, 1.16, 0.095, 0.98, 1.38),   # 工况 A
        (26, 1.03, 0.125, 0.81, 1.34),   # 工况 B
        (34, 1.18, 0.145, 0.97, 1.47),   # 联合 A+B
        (25, 1.08, 0.072, 0.95, 1.23),   # 工况 C-1
        (23, 1.08, 0.088, 0.88, 1.23),   # 工况 D-2
        (32, 1.10, 0.118, 0.82, 1.34),   # 联合 C+D
    ]
    data = []
    for n, target_mean, std, lo, hi in specs:
        vals = rng.normal(target_mean, std, size=n)
        vals = np.clip(vals, lo, hi)
        # 微调至精确目标均值
        vals = vals + (target_mean - np.mean(vals))
        vals = np.clip(vals, lo, hi)
        data.append(vals)
    # 保证两个极端低点贴近原图底轴附近，同时保持均值稳定
    data[2][0] = 0.82
    data[2][1] = 1.33
    data[6][0] = 0.82
    data[6][1] = 1.33
    return data


def _synthesize_panel2_data(rng: np.random.Generator) -> list[np.ndarray]:
    """合成右面板（特征直径 cm）各组观测分布，复现原图均值与离散度。"""
    specs = [
        (26, 4.35, 0.44, 3.52, 5.45),   # 基准组
        (26, 4.65, 0.43, 3.92, 5.52),   # 工况 A
        (26, 4.38, 0.43, 3.56, 5.20),   # 工况 B
        (26, 3.88, 0.36, 2.95, 4.42),   # 联合 A+B
        (26, 4.30, 0.42, 3.12, 4.96),   # 工况 C-1
        (26, 4.08, 0.44, 2.96, 4.78),   # 工况 D-2
        (26, 4.42, 0.50, 2.80, 5.22),   # 联合 C+D
    ]
    data = []
    for n, target_mean, std, lo, hi in specs:
        vals = rng.normal(target_mean, std, size=n)
        vals = np.clip(vals, lo, hi)
        vals = vals + (target_mean - np.mean(vals))
        vals = np.clip(vals, lo, hi)
        data.append(vals)
    data[6][0] = 2.82
    data[3][0] = 2.96
    return data


def _draw_panel(
    ax: plt.Axes,
    datasets: list[np.ndarray],
    bar_colors: list,
    baseline: float,
    ylim: tuple[float, float],
    yticks: list[float],
    yticklabels: list[str],
    ylabel: str,
    annotations: list[tuple[str, float, bool]],
    rng: np.random.Generator,
) -> None:
    """绘制单个柱状 + 蜂群散点叠图面板。"""
    n_groups = len(datasets)
    x_pos = np.arange(n_groups, dtype=float)
    bar_width = 0.76
    recolor_active = bool(
        os.environ.get("NMA_FIG_CMAP", "").strip()
        or os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    means = np.array([float(np.mean(d)) for d in datasets])
    sems = np.array([float(np.std(d, ddof=1) / np.sqrt(len(d))) for d in datasets])

    # 绘制柱体（从基线起算，匹配左面板非零起点及右面板零起点）
    ax.bar(
        x_pos,
        means - baseline,
        bottom=baseline,
        width=bar_width,
        color=bar_colors,
        edgecolor="#2C2C2A",
        linewidth=0.85,
        zorder=2,
    )

    # 绘制均值 ± 标准误误差线（置于散点层下方以贴近原图外观）
    ax.errorbar(
        x_pos,
        means,
        yerr=sems,
        fmt="none",
        ecolor="#262624",
        elinewidth=0.9,
        capsize=1.9,
        capthick=0.85,
        zorder=3,
    )

    # 叠加蜂群风格个体散点
    dot_face = "#F2EFE8" if not recolor_active else "#FFFFFF"
    for i, vals in enumerate(datasets):
        sx = _generate_beeswarm_x(vals, x_pos[i], half_width=bar_width * 0.34, rng=rng)
        ax.scatter(
            sx,
            vals,
            s=10.0,
            facecolor=dot_face,
            edgecolor="#222220",
            linewidth=0.60,
            zorder=4,
            clip_on=False,
        )

    # 统计显著性标注（第 0 组为基准对照不标注）
    for i, (label_text, y_annot, vertical) in enumerate(annotations):
        if not label_text:
            continue
        if vertical:
            ax.text(
                x_pos[i],
                y_annot,
                label_text,
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=9.4,
                color="#141414",
                clip_on=False,
            )
        else:
            ax.text(
                x_pos[i],
                y_annot,
                label_text,
                ha="center",
                va="bottom",
                fontsize=9.2,
                color="#141414",
                clip_on=False,
            )

    # 坐标轴与刻度精调
    ax.set_xlim(-0.72, n_groups - 0.28)
    ax.set_ylim(*ylim)
    ax.set_yticks(yticks)
    ax.set_yticklabels(yticklabels, fontsize=9.8, color="#141414")
    ax.set_ylabel(ylabel, fontsize=10.2, color="#141414", labelpad=5.5)

    ax.set_xticks(x_pos)
    ax.set_xticklabels(
        GROUPS,
        rotation=78,
        ha="right",
        va="center",
        rotation_mode="anchor",
        fontsize=8.8,
        color="#141414",
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.2)
    ax.spines["left"].set_color("#141414")
    ax.spines["bottom"].set_linewidth(1.2)
    ax.spines["bottom"].set_color("#141414")

    ax.tick_params(axis="y", direction="out", length=4.2, width=1.15, colors="#141414", pad=3.5)
    ax.tick_params(axis="x", direction="out", length=3.8, width=1.1, colors="#141414", pad=4.5)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20250409)
    bar_colors = _resolve_bar_colors(len(GROUPS))

    data_p1 = _synthesize_panel1_data(rng)
    data_p2 = _synthesize_panel2_data(rng)

    fig = plt.figure(figsize=(6.35, 5.55), facecolor="#FFFFFF")

    # 精确双面板定位，保持与原图一致的近方形绘图区与充裕底部标签留白
    ax1 = fig.add_axes([0.145, 0.260, 0.345, 0.495])
    ax2 = fig.add_axes([0.620, 0.260, 0.345, 0.495])

    ann1 = [
        ("", 0.0, False),
        ("NS", 1.54, False),
        ("NS", 1.54, False),
        (r"$P = 0.015$", 1.53, True),
        ("NS", 1.54, False),
        ("NS", 1.54, False),
        ("NS", 1.54, False),
    ]
    _draw_panel(
        ax=ax1,
        datasets=data_p1,
        bar_colors=bar_colors,
        baseline=0.80,
        ylim=(0.80, 2.22),
        yticks=[1.0, 1.5, 2.0],
        yticklabels=["1", "", "2"],
        ylabel=r"30 min 时 $R/R_0$",
        annotations=ann1,
        rng=rng,
    )

    ann2 = [
        ("", 0.0, False),
        ("NS", 6.08, False),
        ("NS", 6.08, False),
        (r"$P = 0.047$", 5.35, True),
        ("NS", 6.08, False),
        ("NS", 6.08, False),
        ("NS", 6.08, False),
    ]
    _draw_panel(
        ax=ax2,
        datasets=data_p2,
        bar_colors=bar_colors,
        baseline=0.0,
        ylim=(0.0, 8.30),
        yticks=[0, 2, 4, 6, 8],
        yticklabels=["0", "2", "4", "6", "8"],
        ylabel="特征直径 (cm)",
        annotations=ann2,
        rng=rng,
    )

    # 粗体无衬线面板标签（对齐原图左上角留白位置）
    fig.text(0.055, 0.892, "a", fontsize=18.5, fontweight="heavy", color="#000000", ha="left", va="top")
    fig.text(0.532, 0.892, "b", fontsize=18.5, fontweight="heavy", color="#000000", ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
