"""多维特征主成分（PCA）分布与侧边梯度插图复合图 — 1:1 复刻 Cell 顶刊散点复合图."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    def get_palette(name="auto"):
        return [
            "#E64B35", "#4DBBD5", "#00A087", "#3C5488",
            "#F39B7F", "#8491B4", "#91D1C2", "#DC0000",
            "#7E6148", "#B09C85",
        ]

    def get_colormap(name=None):
        return plt.get_cmap(name or "viridis")


# 字体与出版级基础参数
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# 1:1 取自 Cell 原图的默认调色板（12 子域 + 2 演化阶段 + 2 空间梯度）
DEFAULT_SUBDOMAIN_COLORS = [
    "#8ECAC1",  # 子域 A1 (浅青绿，右上尖峰)
    "#CE4674",  # 子域 A2 (莓红，右下高阶)
    "#9C97C9",  # 子域 A3 (柔薰衣草紫)
    "#E97268",  # 子域 A4 (珊瑚红，右下高阶)
    "#79ADD4",  # 子域 A5 (天蓝)
    "#F7AF57",  # 子域 A6 (暖杏橙)
    "#93BD1D",  # 子域 A7 (橄榄黄绿)
    "#F6D0E0",  # 子域 A8 (浅樱粉)
    "#C8C3B2",  # 子域 A9 (暖灰褐)
    "#C27EB5",  # 子域 B1 (兰花紫)
    "#C4D7B6",  # 子域 B2 (鼠尾草绿)
    "#D9B61E",  # 子域 B3 (暖金黄)
]
DEFAULT_STAGE_COLORS = {
    "高阶模态": "#C27EB5",  # 兰花紫
    "基线模态": "#A5C736",  # 橄榄黄绿
}
DEFAULT_GRADIENT_COLORS = {
    "核心域": "#99A2D1",  # 柔靛蓝
    "外围域": "#F49D8A",  # 暖珊瑚粉
}


def _resolve_colors():
    """默认忠实原图配色；当环境变量指定主题或色表时实时换色."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP")

    if has_pal:
        base_pal = list(get_palette("auto"))
        if len(base_pal) == 0:
            base_pal = list(DEFAULT_SUBDOMAIN_COLORS)
        sub_colors = [base_pal[i % len(base_pal)] for i in range(12)]
        # 为 12 类增加轻微明度层次，同时保持主题色鲜明可辨
        if len(base_pal) < 12:
            tweaked = []
            for i in range(12):
                rgb = np.array(mpl.colors.to_rgb(sub_colors[i]))
                cycle = i // len(base_pal)
                if cycle == 1:
                    rgb = rgb * 0.72 + 0.28 * np.ones(3)
                elif cycle >= 2:
                    rgb = rgb * 0.80
                tweaked.append(mpl.colors.to_hex(np.clip(rgb, 0, 1)))
            sub_colors = tweaked
        stage_colors = {
            "高阶模态": base_pal[0 % len(base_pal)],
            "基线模态": base_pal[2 % len(base_pal)],
        }
        grad_colors = {
            "核心域": base_pal[3 % len(base_pal)],
            "外围域": base_pal[4 % len(base_pal)],
        }
        return sub_colors, stage_colors, grad_colors

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        sub_colors = [mpl.colors.to_hex(cmap(t)) for t in np.linspace(0.08, 0.94, 12)]
        stage_colors = {
            "高阶模态": mpl.colors.to_hex(cmap(0.18)),
            "基线模态": mpl.colors.to_hex(cmap(0.76)),
        }
        grad_colors = {
            "核心域": mpl.colors.to_hex(cmap(0.28)),
            "外围域": mpl.colors.to_hex(cmap(0.84)),
        }
        return sub_colors, stage_colors, grad_colors

    return (
        list(DEFAULT_SUBDOMAIN_COLORS),
        dict(DEFAULT_STAGE_COLORS),
        dict(DEFAULT_GRADIENT_COLORS),
    )


def _generate_pca_manifold(seed: int = 202509):
    """合成具有倒 U 形三叶流形结构的 12 子域 PCA 散点数据."""
    rng = np.random.default_rng(seed)
    labels = [
        "子域 A1", "子域 A2", "子域 A3", "子域 A4",
        "子域 A5", "子域 A6", "子域 A7", "子域 A8",
        "子域 A9", "子域 B1", "子域 B2", "子域 B3",
    ]

    # (子域索引, 样本数, 均值[x,y], 协方差矩阵, 演化阶段, 空间梯度)
    specs = [
        # --- 右上尖峰: A1 (aqua-teal), 基线模态, 核心域 ---
        (0, 26, [2.35, 4.25], [[0.20, -0.05], [-0.05, 0.34]], 1, 0),
        # A1 在左下有少量散点
        (0, 14, [-3.00, -1.05], [[0.18, -0.10], [-0.10, 0.14]], 1, 1),

        # --- 左翼密簇 + 中上桥: B1, A3, A5, A6, A7, A8, A9, B2 ---
        (9, 54, [-3.10, -0.78], [[0.36, -0.14], [-0.14, 0.22]], 1, 1),   # B1 orchid (left)
        (9, 10, [1.55, -2.05], [[0.26, 0.08], [0.08, 0.24]], 0, 0),      # B1 few right-bottom

        (2, 48, [-2.22, 0.08], [[0.28, 0.11], [0.11, 0.20]], 1, 1),      # A3 lavender (left)
        (2, 22, [0.95, 2.70], [[0.24, -0.06], [-0.06, 0.28]], 1, 0),     # A3 upper bridge

        (4, 58, [-1.80, 0.42], [[0.28, 0.12], [0.12, 0.26]], 1, 1),      # A5 sky blue (left-mid)
        (4, 42, [1.35, 2.65], [[0.28, -0.10], [-0.10, 0.36]], 1, 0),     # A5 upper bridge
        (4, 6,  [1.20, 4.10], [[0.55, 0.04], [0.04, 0.22]], 1, 0),       # A5 high outliers

        (5, 38, [-2.12, -1.25], [[0.24, -0.08], [-0.08, 0.18]], 1, 1),   # A6 apricot (left-bot)
        (5, 34, [3.05, -0.12], [[0.24, 0.06], [0.06, 0.28]], 0, 1),      # A6 right-mid

        (6, 40, [-1.95, 0.32], [[0.26, 0.10], [0.10, 0.18]], 1, 1),      # A7 olive (left)
        (6, 36, [0.22, 1.05], [[0.30, -0.04], [-0.04, 0.24]], 1, 1),     # A7 central bridge
        (6, 26, [1.28, 2.25], [[0.14, -0.05], [-0.05, 0.22]], 1, 0),     # A7 upper bridge

        (7, 26, [-2.45, -0.45], [[0.26, 0.08], [0.08, 0.20]], 1, 1),     # A8 blush (left)
        (7, 20, [0.75, 2.15], [[0.30, 0.04], [0.04, 0.24]], 1, 0),       # A8 upper-mid

        (8, 28, [-1.75, -0.15], [[0.26, 0.06], [0.06, 0.20]], 1, 1),     # A9 taupe (left)
        (8, 22, [1.90, 1.18], [[0.26, -0.06], [-0.06, 0.28]], 1, 0),     # A9 bridge-right

        (10, 32, [-2.42, -1.05], [[0.24, -0.06], [-0.06, 0.16]], 1, 1),  # B2 sage (left-bot)
        (10, 44, [2.75, -0.85], [[0.24, -0.04], [-0.04, 0.34]], 0, 0),   # B2 right-mid

        # --- 右下高阶簇: A2 (raspberry), A4 (coral), B3 (gold) ---
        (1, 30, [2.12, -2.18], [[0.22, -0.04], [-0.04, 0.26]], 0, 0),    # A2 Canada-like
        (3, 30, [2.52, -2.02], [[0.20, -0.04], [-0.04, 0.22]], 0, 0),    # A4 Finland-like
        (11, 20, [2.88, -1.95], [[0.30, -0.06], [-0.06, 0.22]], 0, 0),   # B3 US-like
    ]

    xs, ys, sub_idx, stage_idx, grad_idx = [], [], [], [], []
    for idx, n, mean, cov, stg, grd in specs:
        pts = rng.multivariate_normal(mean, cov, size=n)
        xs.append(pts[:, 0])
        ys.append(pts[:, 1])
        sub_idx.append(np.full(n, idx, dtype=int))
        stage_idx.append(np.full(n, stg, dtype=int))
        grad_idx.append(np.full(n, grd, dtype=int))

    x = np.concatenate(xs)
    y = np.concatenate(ys)
    sub_idx = np.concatenate(sub_idx)
    stage_idx = np.concatenate(stage_idx)
    grad_idx = np.concatenate(grad_idx)

    # 裁剪至视觉合理区间，避免极端离群点撑变形
    x = np.clip(x, -4.55, 4.10)
    y = np.clip(y, -3.15, 5.15)

    # 轻微混洗绘制顺序，呈现自然叠压感
    perm = rng.permutation(len(x))
    return labels, x[perm], y[perm], sub_idx[perm], stage_idx[perm], grad_idx[perm]


def _style_pca_axis(ax, title: str, show_var: bool = False, inset: bool = False):
    """Cell 风格极简无框坐标轴、虚线原轴线与柔和背景网格."""
    ax.set_facecolor("#FFFFFF")
    for spine in ax.spines.values():
        spine.set_visible(False)

    ax.set_xlim(-4.85, 4.35)
    ax.set_ylim(-3.45, 5.45)

    ax.set_xticks([-2.5, 0.0, 2.5])
    ax.set_yticks([-2, 0, 2, 4])
    ax.set_xticks(np.arange(-3.75, 4.0, 1.25), minor=True)
    ax.set_yticks(np.arange(-3, 5.5, 1.0), minor=True)

    ax.grid(which="major", color="#EFEFEF", linewidth=0.7, zorder=0)
    ax.grid(which="minor", color="#F7F7F7", linewidth=0.45, zorder=0)

    # 零点虚线参考十字
    ax.axvline(0.0, color="#4A4A4A", linestyle=(0, (3.2, 2.4)), linewidth=0.65, zorder=1)
    ax.axhline(0.0, color="#4A4A4A", linestyle=(0, (3.2, 2.4)), linewidth=0.65, zorder=1)

    if inset:
        ax.tick_params(
            axis="both", which="major", labelsize=8.8, colors="#4B5563",
            length=2.5, width=0.6, pad=3,
        )
        ax.tick_params(axis="both", which="minor", length=0)
        ax.set_xlabel("PC1", fontsize=9.8, color="#1F2937", labelpad=4)
        ax.set_ylabel("PC2", fontsize=9.8, color="#1F2937", labelpad=2)
        ax.set_title(title, fontsize=11.0, fontweight="bold", color="#111827", pad=8, linespacing=1.22)
    else:
        ax.tick_params(
            axis="both", which="major", labelsize=10.5, colors="#4B5563",
            length=3.2, width=0.7, pad=5,
        )
        ax.tick_params(axis="both", which="minor", length=0)
        xlabel = "PC1 (16.88%)" if show_var else "PC1"
        ylabel = "PC2 (9.74%)" if show_var else "PC2"
        ax.set_xlabel(xlabel, fontsize=11.8, color="#111827", labelpad=8)
        ax.set_ylabel(ylabel, fontsize=11.8, color="#111827", labelpad=2)
        ax.set_title(title, fontsize=14.0, fontweight="bold", color="#111827", pad=12)


def build_figure() -> plt.Figure:
    sub_colors, stage_colors, grad_colors = _resolve_colors()
    labels, x, y, sub_idx, stage_idx, grad_idx = _generate_pca_manifold()

    # 精确匹配原图 1714x1219 (ar=1.406) 纵横比
    fig = plt.figure(figsize=(10.2, 7.62), dpi=240, facecolor="#FFFFFF")

    # 三个精准排布的子图坐标: [left, bottom, width, height]
    ax_main = fig.add_axes([0.212, 0.125, 0.452, 0.725])
    ax_top = fig.add_axes([0.742, 0.562, 0.226, 0.312])
    ax_bot = fig.add_axes([0.742, 0.115, 0.226, 0.312])

    # 1. 中央主散点图（按 12 子域着色）
    _style_pca_axis(ax_main, "多维特征主成分分布（按子域分组）", show_var=True, inset=False)
    pt_colors_sub = [sub_colors[i] for i in sub_idx]
    ax_main.scatter(
        x, y, c=pt_colors_sub, s=27, alpha=0.92,
        edgecolors="none", linewidths=0, zorder=3,
    )

    # 2. 右上侧边插图（按演化阶段着色）
    _style_pca_axis(ax_top, "主成分分布\n（按演化阶段）", show_var=False, inset=True)
    pt_colors_stage = [
        stage_colors["高阶模态"] if s == 0 else stage_colors["基线模态"]
        for s in stage_idx
    ]
    ax_top.scatter(
        x, y, c=pt_colors_stage, s=10.0, alpha=0.86,
        edgecolors="none", linewidths=0, zorder=3,
    )

    # 3. 右下侧边插图（按空间梯度着色）
    _style_pca_axis(ax_bot, "主成分分布\n（按空间梯度）", show_var=False, inset=True)
    pt_colors_grad = [
        grad_colors["核心域"] if g == 0 else grad_colors["外围域"]
        for g in grad_idx
    ]
    ax_bot.scatter(
        x, y, c=pt_colors_grad, s=10.0, alpha=0.78,
        edgecolors="none", linewidths=0, zorder=3,
    )

    # 4. 左侧三段式极简分组图例（均衡对齐原图呼吸感）
    fig.text(0.032, 0.896, "子域分组", fontsize=13.2, fontweight="bold", color="#111827")
    sub_handles = [
        Line2D(
            [0], [0], marker="o", linestyle="", markersize=7.0,
            markerfacecolor=sub_colors[i], markeredgecolor="none", label=labels[i],
        )
        for i in range(len(labels))
    ]
    leg_sub = fig.legend(
        handles=sub_handles,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.878),
        frameon=False,
        fontsize=10.8,
        handletextpad=0.38,
        labelspacing=0.92,
        borderaxespad=0.0,
    )
    for txt in leg_sub.get_texts():
        txt.set_color("#1F2937")

    # 演化阶段图例
    fig.text(0.032, 0.308, "演化阶段", fontsize=13.2, fontweight="bold", color="#111827")
    stage_handles = [
        Line2D(
            [0], [0], marker="o", linestyle="", markersize=6.8,
            markerfacecolor=stage_colors[k], markeredgecolor="none", label=k,
        )
        for k in ["高阶模态", "基线模态"]
    ]
    leg_stage = fig.legend(
        handles=stage_handles,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.290),
        frameon=False,
        fontsize=10.8,
        handletextpad=0.38,
        labelspacing=0.68,
        borderaxespad=0.0,
    )
    for txt in leg_stage.get_texts():
        txt.set_color("#1F2937")

    # 空间梯度图例
    fig.text(0.032, 0.168, "空间梯度", fontsize=13.2, fontweight="bold", color="#111827")
    grad_handles = [
        Line2D(
            [0], [0], marker="o", linestyle="", markersize=6.8,
            markerfacecolor=grad_colors[k], markeredgecolor="none", label=k,
        )
        for k in ["核心域", "外围域"]
    ]
    leg_grad = fig.legend(
        handles=grad_handles,
        loc="upper left",
        bbox_to_anchor=(0.025, 0.150),
        frameon=False,
        fontsize=10.8,
        handletextpad=0.38,
        labelspacing=0.68,
        borderaxespad=0.0,
    )
    for txt in leg_grad.get_texts():
        txt.set_color("#1F2937")

    # 5. 中间分叉连接箭头（指向右上、右下侧边插图）
    arr_up = FancyArrowPatch(
        (0.672, 0.495), (0.714, 0.568),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=6.2,head_width=3.8",
        color="#111827", linewidth=1.55, mutation_scale=1.0,
    )
    arr_dn = FancyArrowPatch(
        (0.672, 0.495), (0.714, 0.422),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=6.2,head_width=3.8",
        color="#111827", linewidth=1.55, mutation_scale=1.0,
    )
    fig.add_artist(arr_up)
    fig.add_artist(arr_dn)

    return fig


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "out.png"
    )
    fig = build_figure()
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.14)
    plt.close(fig)


if __name__ == "__main__":
    main()
