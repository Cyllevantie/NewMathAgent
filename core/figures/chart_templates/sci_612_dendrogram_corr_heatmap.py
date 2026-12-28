# -*- coding: utf-8 -*-
"""d00612: 双向聚类树 Z 分数相关性热图 (1:1 复刻, Nat Plants 风格, 中文脱敏版)"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np
from scipy.cluster.hierarchy import dendrogram

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_default_cmap():
    """构建原图特征双极色图: -3 蓝 -> 0⁻ 青 | 0⁺ 黄 -> +3 红 (零点锐利跳变)."""
    cdict = {
        "red": [
            (0.000, 0.00, 0.00),
            (0.250, 0.00, 0.00),
            (0.500, 0.00, 1.00),
            (0.750, 1.00, 1.00),
            (1.000, 1.00, 1.00),
        ],
        "green": [
            (0.000, 0.00, 0.00),
            (0.250, 0.49, 0.49),
            (0.500, 1.00, 1.00),
            (0.750, 0.51, 0.51),
            (1.000, 0.00, 0.00),
        ],
        "blue": [
            (0.000, 1.00, 1.00),
            (0.250, 1.00, 1.00),
            (0.500, 1.00, 0.00),
            (0.750, 0.00, 0.00),
            (1.000, 0.00, 0.00),
        ],
    }
    return LinearSegmentedColormap("CyanBlueYellowRed", cdict, N=512)


def _get_visual_config():
    """读取换色环境变量; 默认严格还原原图配色."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        c_strong_bar = pal[0]
        c_weak_bar = pal[1]
        c_base_bar = "#BDBDBD" if len(pal) < 4 else pal[3]
        c_strong_txt = pal[0]
        c_weak_txt = pal[1]
        c_base_txt = "#222222"
    else:
        c_base_bar = "#CCCCCC"
        c_weak_bar = "#9498FF"
        c_strong_bar = "#FF9999"
        c_base_txt = "#111111"
        c_weak_txt = "#1F28FF"
        c_strong_txt = "#F02424"

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    else:
        cmap = _build_default_cmap()

    return {
        "cmap": cmap,
        "bar_colors": {"B": c_base_bar, "W": c_weak_bar, "S": c_strong_bar},
        "leg_swatches": {"B": c_base_bar, "W": "#7E83FF" if not (env_pal or env_custom) else c_weak_bar, "S": "#FF7676" if not (env_pal or env_custom) else c_strong_bar},
        "leg_text": {"B": c_base_txt, "W": c_weak_txt, "S": c_strong_txt},
    }


# 15 行 (指标) × 21 列 (工况) 行标准化 Z 分数矩阵
Z_DATA = np.array(
    [
        [-0.20, -0.35,  1.10, -0.30, -0.10,  0.70, -0.30,  1.20,  1.10, -0.25, -0.20,  0.40, -0.75, -1.50, -2.45, -0.40,  1.90, -0.30,  0.30,  1.40, -0.70],
        [-0.80, -0.70, -0.10,  0.30,  0.80,  1.20, -0.95,  0.10,  0.90,  0.90,  0.20, -1.50, -1.00,  0.20, -1.50, -1.30,  1.70, -0.20,  0.40,  2.20, -0.10],
        [-0.70, -0.70,  0.20, -0.25, -0.30,  1.20, -1.00,  1.80,  1.10,  0.60, -1.00, -0.80,  0.80,  0.90, -1.00, -0.80, -0.80, -1.10,  0.80,  1.70, -2.30],
        [-0.90, -1.10, -0.80, -0.20, -0.60,  2.80,  0.25,  2.70,  0.60,  0.70, -0.80, -0.60, -0.20,  0.35,  0.20, -0.20, -0.50, -0.60, -0.90,  0.25, -0.60],
        [ 0.20, -0.20, -0.20,  0.50,  0.40,  1.50,  0.30,  2.40,  1.50,  0.80, -0.20, -0.80, -0.30, -0.10, -0.20, -0.90, -0.50, -1.60, -0.80,  0.40, -2.40],
        [-0.20,  0.30,  0.50,  0.70,  0.50,  1.50,  0.40,  1.80,  1.20,  1.40,  0.10, -1.10, -0.90, -1.00, -1.20, -1.20, -0.10, -1.40, -1.10,  1.30, -1.20],
        [-0.50,  0.20, -0.50,  0.90, -0.80,  1.20,  0.50,  0.60,  0.70, -0.60, -1.20, -0.90, -0.70,  1.80,  0.80,  0.30,  0.40, -1.70,  1.60,  1.70, -0.80],
        [ 0.20, -0.50,  0.80,  1.00,  1.30,  0.90, -1.00, -0.90, -1.10, -1.60, -1.00, -0.20, -0.40,  1.00, -0.90, -1.60,  0.40, -0.40,  1.60,  2.00, -0.30],
        [-1.30, -0.90,  0.50, -0.60, -0.10,  0.70, -0.80,  0.50,  1.80, -1.50, -1.30, -0.60,  1.20,  1.60, -0.40,  1.00,  0.30, -0.10,  1.00,  0.70, -1.10],
        [-0.40, -0.20, -0.30, -1.10, -0.60, -0.60, -1.80, -1.70,  0.40,  0.20, -0.40,  0.20,  1.60,  1.70,  0.70,  1.20,  1.10, -0.50,  0.80,  1.10, -1.10],
        [-0.70, -0.40, -0.60, -0.90, -0.80, -0.50, -1.00, -0.70,  0.60, -0.20, -0.50,  0.90,  1.00,  2.80,  1.00,  0.40,  0.70, -0.10, -0.10,  0.60, -1.00],
        [-0.80, -0.90,  0.30, -0.70, -0.40,  0.10, -0.50,  1.20,  0.90,  1.60, -0.20,  0.20,  0.90,  2.90, -0.40, -0.30, -0.40, -0.20, -0.20, -0.30, -0.90],
        [-0.90, -0.90,  0.20, -0.80, -0.70,  0.20,  0.20,  1.10,  0.70, -0.70, -1.30,  0.40,  0.60,  2.80, -0.80, -0.20,  0.50, -0.80,  0.30,  1.60, -1.80],
        [-0.90, -0.90,  0.30, -0.80, -0.90, -0.10, -0.60,  0.40,  0.30, -0.40, -0.40, -0.10,  1.20,  2.80, -0.30, -0.30,  2.20, -1.00, -0.20,  1.40, -1.40],
        [-0.80, -1.00, -0.40, -0.30, -0.60,  0.30, -0.80, -0.10, -0.30, -0.50, -0.40,  0.20,  0.90,  2.90,  0.20, -0.80,  1.90, -0.80,  0.20,  1.40, -1.40],
    ],
    dtype=float,
)

# 行标签 (完全脱敏并中文化, 保持原图加粗层级: 索引 3,4,5,9,10)
ROW_LABELS = [
    "指标01", "指标02", "指标03", "指标04", "指标05",
    "指标06", "指标07", "指标08", "指标09", "指标10",
    "指标11", "指标12", "指标13", "指标14", "指标15",
]
BOLD_ROWS = {3, 4, 5, 9, 10}

# 列标签与类别 (B: 基准组, W: 弱响应组, S: 强响应组)
COL_LABELS = [
    "工况01", "工况02", "工况03", "工况04", "工况05",
    "工况06", "工况07", "工况08", "工况09", "工况10",
    "工况11", "工况12", "工况13", "工况14", "工况15",
    "工况16", "工况17", "工况18", "工况19", "基准组",
    "工况20",
]
COL_TYPES = list("WWSWWBWSBWWBWWWWSWBSW")
# 修正为与原图底部色带 1:1 对应的 21 列类别 (10 弱 + 10 强 + 1 基准)
COL_TYPES = [
    "W", "S", "W", "W", "W",
    "W", "W", "W", "W", "W",
    "S", "S", "S", "S", "S",
    "W", "S", "S", "S", "B",
    "S",
]

# 左侧行聚类树 linkage 矩阵 (15 个叶节点, 严格对应原图拓扑)
# 注: matplotlib 左侧树叶节点从下到上编号 0..14; 因此此处传入翻转后行序映射
ROW_LINKAGE = np.array(
    [
        # 底部 clade: (0,1)=指标15,14 -> +2=指标13 -> +3=指标12
        [0,  1,  0.22,  2],   # 15: (0, 1)
        [15, 2,  0.42,  3],   # 16: (15, 2)  -> (0,1) 在最底部
        [16, 3,  0.50,  4],   # 17: (16, 3)
        # (4,5)=指标11,10 -> +6=指标09
        [4,  5,  0.38,  2],   # 18: (4, 5)
        [18, 6,  0.62,  3],   # 19: (18, 6)  -> (4,5) 在 6 下方
        # 合并底部 7 项
        [17, 19, 0.68,  7],   # 20: (17, 19)
        # (7,8)=指标08,07
        [7,  8,  0.69,  2],   # 21: (7, 8)
        # 合并下部 9 项
        [20, 21, 0.89,  9],   # 22: (20, 21)
        # 上部 clade: (9,10)=指标06,05 -> + (11,12)=指标04,03
        [9,  10, 0.36,  2],   # 23: (9, 10)
        [11, 12, 0.54,  2],   # 24: (11, 12)
        [23, 24, 0.60,  4],   # 25: (23, 24)
        # (13,14)=指标02,01
        [13, 14, 0.57,  2],   # 26: (13, 14)
        # 合并上部 6 项
        [25, 26, 0.80,  6],   # 27: (25, 26)
        # 根节点合并
        [22, 27, 1.05, 15],   # 28: root
    ],
    dtype=float,
)

# 顶部列聚类树 linkage 矩阵 (21 个叶节点, 严格对应原图 11+10 分支拓扑)
COL_LINKAGE = np.array(
    [
        # 左支 (0..10)
        [6,  7,  0.10,  2],   # 21: (6, 7)
        [5,  21, 0.14,  3],   # 22: (5, (6,7))
        [3,  4,  0.16,  2],   # 23: (3, 4)
        [0,  1,  0.16,  2],   # 24: (0, 1)
        [9,  10, 0.18,  2],   # 25: (9, 10)
        [2,  23, 0.24,  3],   # 26: (2, (3,4))
        [24, 26, 0.26,  5],   # 27: (0..4)
        [8,  25, 0.27,  3],   # 28: (8..10)
        [22, 28, 0.37,  6],   # 29: (5..10)
        [27, 29, 0.42, 11],   # 30: LEFT (0..10)
        # 右支 (11..20)
        [12, 13, 0.11,  2],   # 31: (12, 13)
        [11, 31, 0.14,  3],   # 32: (11..13)
        [14, 15, 0.16,  2],   # 33: (14, 15)
        [32, 33, 0.23,  5],   # 34: (11..15)
        [16, 17, 0.18,  2],   # 35: (16, 17)
        [19, 20, 0.17,  2],   # 36: (19, 20)
        [18, 36, 0.24,  3],   # 37: (18..20)
        [35, 37, 0.36,  5],   # 38: (16..20)
        [34, 38, 0.62, 10],   # 39: RIGHT (11..20)
        # 根节点合并
        [30, 39, 1.00, 21],   # 40: root
    ],
    dtype=float,
)


def build_figure():
    cfg = _get_visual_config()
    cmap = cfg["cmap"]
    n_rows, n_cols = Z_DATA.shape

    # 原图尺寸 758 x 800, AR = 0.9475
    fig = plt.figure(figsize=(7.58, 8.00), facecolor="#FFFFFF")

    # 精确坐标 (以原图 758x800 像素比例 1:1 对齐, 留出充裕右侧中文标签边距)
    hm_x, hm_y, hm_w, hm_h = 0.312, 0.194, 0.562, 0.498
    ax_hm = fig.add_axes([hm_x, hm_y, hm_w, hm_h])
    ax_top = fig.add_axes([hm_x, hm_y + hm_h + 0.008, hm_w, 0.212])
    ax_left = fig.add_axes([0.072, hm_y, hm_x - 0.072 - 0.008, hm_h])
    ax_strip = fig.add_axes([hm_x, 0.052, hm_w, hm_y - 0.052 - 0.006])
    ax_cb = fig.add_axes([0.100, 0.778, 0.156, 0.102])

    # 1. 热图主体
    im = ax_hm.imshow(
        Z_DATA,
        cmap=cmap,
        vmin=-3.0,
        vmax=3.0,
        aspect="auto",
        interpolation="nearest",
        origin="upper",
    )
    ax_hm.set_xlim(-0.5, n_cols - 0.5)
    ax_hm.set_ylim(n_rows - 0.5, -0.5)
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])
    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # 右侧指标标签 (指定关键行加粗)
    ax_hm.yaxis.tick_right()
    ax_hm.set_yticks(np.arange(n_rows))
    ax_hm.set_yticklabels(ROW_LABELS, fontsize=11.5, color="#111111")
    ax_hm.tick_params(axis="y", which="both", length=0, pad=8)
    for idx, lbl in enumerate(ax_hm.get_yticklabels()):
        if idx in BOLD_ROWS:
            lbl.set_fontweight("bold")

    # 2. 顶部列聚类树
    dendrogram(
        COL_LINKAGE,
        ax=ax_top,
        orientation="top",
        no_labels=True,
        color_threshold=0,
        above_threshold_color="#111111",
    )
    ax_top.set_ylim(0.0, 1.04)
    ax_top.axis("off")
    for coll in ax_top.collections:
        coll.set_linewidth(0.95)
        coll.set_color("#111111")

    # 3. 左侧行聚类树
    dendrogram(
        ROW_LINKAGE,
        ax=ax_left,
        orientation="left",
        no_labels=True,
        color_threshold=0,
        above_threshold_color="#111111",
    )
    ax_left.set_xlim(1.09, 0.0)
    ax_left.axis("off")
    for coll in ax_left.collections:
        coll.set_linewidth(0.95)
        coll.set_color("#111111")

    # 4. 底部工况分组色带与竖排中文标签
    ax_strip.set_xlim(-0.5, n_cols - 0.5)
    ax_strip.set_ylim(0.0, 1.0)
    ax_strip.axis("off")
    for c in range(n_cols):
        bar_c = cfg["bar_colors"][COL_TYPES[c]]
        rect = Rectangle(
            (c - 0.495, 0.0),
            0.99,
            1.0,
            facecolor=bar_c,
            edgecolor="#FFFFFF",
            linewidth=0.65,
        )
        ax_strip.add_patch(rect)
        ax_strip.text(
            c,
            0.92,
            COL_LABELS[c],
            rotation=90,
            ha="center",
            va="top",
            fontsize=11.0,
            color="#111111",
        )

    # 5. 左上角色标 (Colorbar)
    cb_grad = np.linspace(-3.0, 3.0, 512).reshape(1, -1)
    ax_cb.imshow(
        cb_grad,
        cmap=cmap,
        vmin=-3.0,
        vmax=3.0,
        aspect="auto",
        extent=[-3.0, 3.0, 0.0, 1.0],
        interpolation="nearest",
    )
    ax_cb.set_yticks([])
    ax_cb.set_xticks([-3, -2, -1, 0, 1, 2, 3])
    ax_cb.set_xticklabels(["-3", "-2", "-1", "0", "1", "2", "3"], rotation=90, fontsize=11.0, color="#111111")
    ax_cb.tick_params(axis="x", length=3.0, width=0.85, pad=3, color="#111111")
    for sp in ax_cb.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.95)
        sp.set_color("#111111")
    ax_cb.set_title("色标", fontsize=13.5, pad=7, color="#111111")
    ax_cb.set_xlabel("行 Z 分数", fontsize=12.5, labelpad=6, color="#111111")

    # 6. 左上角子图编号 "f"
    fig.text(0.055, 0.942, "f", fontsize=21, fontweight="bold", ha="left", va="top", color="#000000")

    # 7. 左下角分组图例
    legend_items = [
        ("B", "基准组", 0.123),
        ("W", "弱响应组", 0.095),
        ("S", "强响应组", 0.067),
    ]
    sw_x, sw_w, sw_h = 0.114, 0.020, 0.0115
    for key, label, ly in legend_items:
        fig.add_artist(
            Rectangle(
                (sw_x, ly - sw_h / 2.0),
                sw_w,
                sw_h,
                transform=fig.transFigure,
                facecolor=cfg["leg_swatches"][key],
                edgecolor="none",
            )
        )
        fig.text(
            sw_x + sw_w + 0.012,
            ly,
            label,
            fontsize=12.2,
            color=cfg["leg_text"][key],
            ha="left",
            va="center",
        )

    # 添加隐形角点锚定画布比例，确保 bbox_inches='tight' 后仍 1:1 保持 AR≈0.948
    fig.text(0.008, 0.008, ".", color="#FFFFFF", fontsize=1, alpha=0.01)
    fig.text(0.992, 0.992, ".", color="#FFFFFF", fontsize=1, alpha=0.01)

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
