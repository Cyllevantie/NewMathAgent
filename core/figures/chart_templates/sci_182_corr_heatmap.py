# -*- coding: utf-8 -*-
"""
d00182: 多基准数据集算法性能指标相关性热图矩阵与综合评估面板
1:1 复刻自 Nature Methods Fig. 4 (ar ≈ 0.602)
支持 NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS 实时换色。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_theme():
    """根据环境变量构建默认或重着色后的连续色图与离散分类色。"""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    has_pal_override = bool(pal_env or custom_env)

    # 原图精确配色（Viridis 系：深紫 — 靛蓝 — 青绿 — 翠绿 — 黄绿 — 亮黄）
    default_cmap = LinearSegmentedColormap.from_list(
        "orig_viridis",
        [
            (0.00, "#440154"),
            (0.20, "#414487"),
            (0.42, "#2A788E"),
            (0.65, "#22A884"),
            (0.83, "#7AD151"),
            (1.00, "#FDE725"),
        ],
    )
    default_ds_colors = {
        "merfish": "#259036",
        "starmap": "#268F34",
        "brain_stereo": "#218D32",
        "breast_xenium": "#E8B01E",
        "embryo_stereo": "#3F3FFD",
        "lung_cosmx": "#E63235",
        "pancreas_cosmx": "#85229F",
        "high": "#009900",
        "anti": "#D20000",
    }

    if cmap_env and cmap_env.lower() not in ("viridis", "orig_viridis"):
        cmap = plt.get_cmap(cmap_env)
    elif has_pal_override:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = ["#3C5488", "#00A087", "#F39B7F", "#E64B35"]
        # 选取高对比度节点构成连续色图，确保换色模式下显著差异
        stops = pal[:5] if len(pal) >= 5 else pal
        cmap = LinearSegmentedColormap.from_list("nma_pal_cmap", stops)
    else:
        cmap = default_cmap

    if has_pal_override:
        pal = list(get_palette("auto"))
        while len(pal) < 9:
            pal = pal + pal
        ds_colors = {
            "merfish": pal[2],
            "starmap": pal[2],
            "brain_stereo": pal[2],
            "breast_xenium": pal[4],
            "embryo_stereo": pal[1],
            "lung_cosmx": pal[0],
            "pancreas_cosmx": pal[5],
            "high": pal[2],
            "anti": pal[0],
        }
    else:
        ds_colors = default_ds_colors

    return cmap, ds_colors


# ---------------------------------------------------------------------------
# 脱敏指标标签与各基准数据集相关系数矩阵（范围 [-0.5, 1.0]，反对角线为 1.0）
# ---------------------------------------------------------------------------
def _sym_antidiag(mat):
    a = np.array(mat, dtype=float)
    n = a.shape[0]
    b = a[::-1, ::-1].T
    out = 0.5 * (a + b)
    for i in range(n):
        out[i, n - 1 - i] = 1.0
    return np.clip(out, -0.5, 1.0)


# 面板 a - 第 1 行左：基准A - 方案M (7×7)
MAT_A_L1 = _sym_antidiag([
    [0.451, 0.533, -0.435, 0.533, 0.850, 0.997, 1.000],
    [0.439, 0.510, -0.430, 0.557, 0.850, 1.000, 0.997],
    [0.563, 0.486, -0.500, 0.568, 1.000, 0.850, 0.850],
    [0.598, 0.498, -0.300, 1.000, 0.568, 0.557, 0.533],
    [-0.277, -0.447, 1.000, -0.300, -0.500, -0.430, -0.435],
    [0.762, 1.000, -0.447, 0.498, 0.486, 0.510, 0.533],
    [1.000, 0.762, -0.277, 0.598, 0.563, 0.439, 0.451],
])
LAB_A_L1 = [
    "特征层质控",
    "样本层质控",
    "簇群构成相似性",
    "全局统计特征",
    "空间分布多样性",
    "信号响应纯度",
    "降维轮廓系数",
]

# 面板 a - 第 1 行右：基准A - 方案S+ (8×8)
MAT_A_R1 = _sym_antidiag([
    [-0.066, 0.169, -0.095, -0.248, -0.424, -0.412, -0.500, 1.000],
    [0.345, 0.492, 0.574, 0.821, 0.909, 0.921, 1.000, -0.500],
    [0.316, 0.621, 0.686, 0.827, 0.985, 1.000, 0.921, -0.412],
    [0.351, 0.604, 0.615, 0.792, 1.000, 0.985, 0.909, -0.424],
    [0.557, 0.463, 0.621, 1.000, 0.792, 0.827, 0.821, -0.248],
    [0.392, 0.334, 1.000, 0.621, 0.615, 0.686, 0.574, -0.095],
    [-0.324, 1.000, 0.334, 0.463, 0.604, 0.621, 0.492, 0.169],
    [1.000, -0.324, 0.392, 0.557, 0.351, 0.316, 0.345, -0.066],
])
LAB_A_R1 = [
    "信号响应纯度",
    "簇群构成相似性",
    "特征层质控",
    "样本层质控",
    "全局统计特征",
    "降维轮廓系数",
    "空间信号纯度",
    "形态结构特征",
]

# 面板 a - 第 2 行左：基准A - 方案T (8×8)
MAT_A_L2 = _sym_antidiag([
    [0.08, 0.08, 0.14, 0.14, 0.08, 0.10, 0.34, 1.00],
    [0.10, 0.06, 0.16, 0.16, 0.02, -0.14, 1.00, 0.34],
    [0.52, 0.48, 0.06, 0.16, -0.50, 1.00, -0.14, 0.10],
    [0.04, 0.04, -0.26, -0.28, 1.00, -0.50, 0.02, 0.08],
    [0.78, 0.74, 0.56, 1.00, -0.28, 0.16, 0.16, 0.14],
    [0.50, 0.52, 1.00, 0.56, -0.26, 0.06, 0.16, 0.14],
    [0.95, 1.00, 0.52, 0.74, 0.04, 0.48, 0.06, 0.08],
    [1.00, 0.95, 0.50, 0.78, 0.04, 0.52, 0.10, 0.08],
])
LAB_A_L2 = [
    "空间分布多样性",
    "形态结构特征",
    "降维轮廓系数",
    "信号响应纯度",
    "簇群构成相似性",
    "全局统计特征",
    "特征层质控",
    "样本层质控",
]

# 面板 a - 第 2 行右：基准B - 方案X (8×8)
MAT_A_R2 = _sym_antidiag([
    [0.480, 0.439, 0.439, 0.040, -0.130, 0.533, 0.839, 1.000],
    [0.674, 0.416, 0.416, -0.013, -0.154, 0.686, 1.000, 0.839],
    [0.263, 0.334, 0.539, 0.375, -0.500, 1.000, 0.686, 0.533],
    [0.275, 0.087, -0.019, 0.287, 1.000, -0.500, -0.154, -0.130],
    [0.275, 0.469, 0.674, 1.000, 0.287, 0.375, -0.013, 0.040],
    [0.745, 0.938, 1.000, 0.674, -0.019, 0.539, 0.416, 0.439],
    [0.856, 1.000, 0.938, 0.469, 0.087, 0.334, 0.416, 0.439],
    [1.000, 0.856, 0.745, 0.275, 0.275, 0.263, 0.674, 0.480],
])
LAB_A_R2 = [
    "信号响应纯度",
    "形态结构特征",
    "空间信号纯度",
    "全局统计特征",
    "簇群构成相似性",
    "特征层质控",
    "样本层质控",
    "降维轮廓系数",
]

# 面板 a - 第 3 行左：基准C - 方案T (8×8)
MAT_A_L3 = _sym_antidiag([
    [0.480, 0.727, 0.592, 0.428, 0.304, 0.604, 0.639, 1.000],
    [0.240, 0.610, -0.171, 0.821, 0.662, 0.304, 1.000, 0.639],
    [-0.183, 0.134, 0.721, 0.028, -0.095, 1.000, 0.304, 0.604],
    [0.122, 0.287, -0.500, 0.962, 1.000, -0.095, 0.662, 0.304],
    [0.122, 0.369, -0.453, 1.000, 0.962, 0.028, 0.821, 0.428],
    [0.492, 0.428, 1.000, -0.453, -0.500, 0.721, -0.171, 0.592],
    [0.833, 1.000, 0.428, 0.369, 0.287, 0.134, 0.610, 0.727],
    [1.000, 0.833, 0.492, 0.122, 0.122, -0.183, 0.240, 0.480],
])
LAB_A_L3 = [
    "信号响应纯度",
    "簇群构成相似性",
    "全局统计特征",
    "特征层质控",
    "样本层质控",
    "形态结构特征",
    "降维轮廓系数",
    "空间信号纯度",
]

# 面板 a - 第 3 行右：基准D - 方案C (8×8)
MAT_A_R3 = _sym_antidiag([
    [0.304, 0.023, 0.058, 0.275, -0.318, 0.122, -0.353, 1.000],
    [0.416, 0.621, 0.715, 0.040, 0.304, -0.218, 1.000, -0.353],
    [0.263, 0.263, 0.158, 0.058, -0.071, 1.000, -0.218, 0.122],
    [0.375, 0.428, 0.316, -0.500, 1.000, -0.071, 0.304, -0.318],
    [-0.130, -0.248, -0.148, 1.000, -0.500, 0.058, 0.040, 0.275],
    [0.886, 0.956, 1.000, -0.148, 0.316, 0.158, 0.715, 0.058],
    [0.932, 1.000, 0.956, -0.248, 0.428, 0.263, 0.621, 0.023],
    [1.000, 0.932, 0.886, -0.130, 0.375, 0.263, 0.416, 0.304],
])
LAB_A_R3 = [
    "信号响应纯度",
    "全局统计特征",
    "空间信号纯度",
    "降维轮廓系数",
    "形态结构特征",
    "簇群构成相似性",
    "样本层质控",
    "特征层质控",
]

# 面板 a - 第 4 行左：基准E - 方案C (5×5)
MAT_A_L4 = _sym_antidiag([
    [0.058, -0.500, 0.991, 0.997, 1.000],
    [0.058, -0.500, 0.991, 1.000, 0.997],
    [0.017, -0.482, 1.000, 0.991, 0.991],
    [0.158, 1.000, -0.482, -0.500, -0.500],
    [1.000, 0.158, 0.017, 0.058, 0.058],
])
LAB_A_L4 = [
    "特征层质控",
    "样本层质控",
    "簇群构成相似性",
    "信号响应纯度",
    "全局统计特征",
]

# 面板 b - 左：全基准数据集平均 (4×4)
MAT_B_L = _sym_antidiag([
    [-0.383, -0.500, -0.453, 1.000],
    [0.075, 0.269, 1.000, -0.453],
    [0.739, 1.000, 0.269, -0.500],
    [1.000, 0.739, 0.075, -0.383],
])
LAB_B_L = [
    "信号响应纯度",
    "全局统计特征",
    "簇群构成相似性",
    "样本层质控",
]

# 面板 b - 右：全性能指标平均 (8×8)
MAT_B_R = _sym_antidiag([
    [-0.30, -0.34, -0.26, -0.36, -0.46, -0.28, -0.30, 1.00],
    [-0.28, -0.28, -0.26, -0.26, -0.20, -0.14, 1.00, -0.30],
    [0.04, 0.08, 0.10, 0.14, -0.24, 1.00, -0.14, -0.28],
    [0.16, 0.20, 0.24, 0.18, 1.00, -0.24, -0.20, -0.46],
    [0.24, 0.68, 0.86, 1.00, 0.18, 0.14, -0.26, -0.36],
    [0.28, 0.88, 1.00, 0.86, 0.24, 0.10, -0.26, -0.26],
    [0.30, 1.00, 0.88, 0.68, 0.20, 0.08, -0.28, -0.34],
    [1.00, 0.30, 0.28, 0.24, 0.16, 0.04, -0.28, -0.30],
])
LAB_B_R = [
    "信号响应纯度",
    "形态结构特征",
    "空间分布多样性",
    "全局统计特征",
    "簇群构成相似性",
    "特征层质控",
    "样本层质控",
    "降维轮廓系数",
]


def _draw_heatmap(fig, rect, mat, labels, cmap, label_colors=None, ds_label=None,
                  ds_color="#222222", ds_x=None, title=None, fs_tick=8.8, fs_ds=9.6,
                  fs_title=9.8):
    """在指定归一化坐标矩形 rect=(left, bottom, width, height) 绘制热图。"""
    ax = fig.add_axes(rect)
    ax.imshow(mat, cmap=cmap, vmin=-0.5, vmax=1.0, aspect="auto", interpolation="nearest")
    n = mat.shape[0]
    ax.set_yticks(np.arange(n))
    ax.set_yticklabels(labels, fontsize=fs_tick, color="#111111")
    ax.set_xticks([])
    ax.tick_params(axis="y", length=0, pad=6)
    for sp in ax.spines.values():
        sp.set_visible(False)

    if label_colors is not None:
        for tick_lbl, col in zip(ax.get_yticklabels(), label_colors):
            tick_lbl.set_color(col)

    if title is not None:
        ax.set_title(title, fontsize=fs_title, color="#111111", pad=7)

    if ds_label is not None and ds_x is not None:
        cy = rect[1] + rect[3] * 0.5
        fig.text(
            ds_x, cy, ds_label,
            rotation=90, ha="center", va="center",
            fontsize=fs_ds, color=ds_color,
        )
    return ax


def build_figure(out_png: Path):
    cmap, ds_colors = _build_theme()

    # 画布纵横比严格贴合原图 1529 × 2540 (ar = 0.602)
    fig = plt.figure(figsize=(7.645, 12.70), facecolor="#FFFFFF")

    # 顶部与底部面板标签 a / b
    fig.text(0.012, 0.986, "a", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.012, 0.214, "b", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    # 面板 a：7 个基准数据集相关系数热图
    # 第 1 行
    _draw_heatmap(
        fig, (0.204, 0.805, 0.267, 0.184), MAT_A_L1, LAB_A_L1, cmap,
        ds_label="基准A - 方案M", ds_color=ds_colors["merfish"], ds_x=0.022,
    )
    _draw_heatmap(
        fig, (0.722, 0.802, 0.268, 0.184), MAT_A_R1, LAB_A_R1, cmap,
        ds_label="基准A - 方案S+", ds_color=ds_colors["starmap"], ds_x=0.548,
    )

    # 第 2 行
    _draw_heatmap(
        fig, (0.204, 0.602, 0.267, 0.184), MAT_A_L2, LAB_A_L2, cmap,
        ds_label="基准A - 方案T", ds_color=ds_colors["brain_stereo"], ds_x=0.022,
    )
    _draw_heatmap(
        fig, (0.722, 0.599, 0.268, 0.184), MAT_A_R2, LAB_A_R2, cmap,
        ds_label="基准B - 方案X", ds_color=ds_colors["breast_xenium"], ds_x=0.548,
    )

    # 第 3 行
    _draw_heatmap(
        fig, (0.204, 0.382, 0.267, 0.186), MAT_A_L3, LAB_A_L3, cmap,
        ds_label="基准C - 方案T", ds_color=ds_colors["embryo_stereo"], ds_x=0.022,
    )
    _draw_heatmap(
        fig, (0.722, 0.379, 0.268, 0.185), MAT_A_R3, LAB_A_R3, cmap,
        ds_label="基准D - 方案C", ds_color=ds_colors["lung_cosmx"], ds_x=0.548,
    )

    # 第 4 行左：5×5 热图（单元格尺寸与 8×8 等比例）
    _draw_heatmap(
        fig, (0.204, 0.242, 0.167, 0.115), MAT_A_L4, LAB_A_L4, cmap,
        ds_label="基准E - 方案C", ds_color=ds_colors["pancreas_cosmx"], ds_x=0.022,
    )

    # 第 4 行右：水平连续色条（对应 [-0.5, 0, 1.0]）
    cax = fig.add_axes((0.588, 0.289, 0.155, 0.017))
    grad = np.linspace(0, 1, 256)[None, :]
    cax.imshow(grad, cmap=cmap, aspect="auto", extent=[-0.5, 1.0, 0.0, 1.0])
    cax.set_yticks([])
    cax.set_xticks([-0.5, 0.0, 1.0])
    cax.set_xticklabels(["−0.5", "0", "1.0"], fontsize=8.4, color="#111111")
    cax.xaxis.set_ticks_position("top")
    cax.tick_params(axis="x", length=0, pad=4)
    for sp in cax.spines.values():
        sp.set_visible(False)
    fig.text(0.6655, 0.326, "相关系数", ha="center", va="bottom", fontsize=9.8, color="#111111")

    # 面板 b：左侧全基准数据集平均（4×4）+ 强正/负相关图例
    b_l_colors = [
        ds_colors["anti"],
        "#111111",
        ds_colors["high"],
        ds_colors["high"],
    ]
    _draw_heatmap(
        fig, (0.220, 0.097, 0.140, 0.095), MAT_B_L, LAB_B_L, cmap,
        label_colors=b_l_colors, title="全基准数据集平均", fs_tick=8.9, fs_title=9.8,
    )

    # 面板 b 左侧下方图例
    leg_ax = fig.add_axes((0.172, 0.044, 0.22, 0.038))
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    leg_ax.add_patch(Rectangle((0.04, 0.60), 0.095, 0.29, facecolor=ds_colors["high"], edgecolor="none"))
    leg_ax.text(0.17, 0.745, "强正相关", fontsize=8.6, va="center", ha="left", color="#111111")
    leg_ax.add_patch(Rectangle((0.04, 0.16), 0.095, 0.29, facecolor=ds_colors["anti"], edgecolor="none"))
    leg_ax.text(0.17, 0.305, "负相关", fontsize=8.6, va="center", ha="left", color="#111111")

    # 面板 b：右侧全性能指标平均（8×8）
    b_r_colors = [
        ds_colors["anti"],
        "#111111",
        "#111111",
        "#111111",
        ds_colors["high"],
        ds_colors["high"],
        ds_colors["high"],
        "#111111",
    ]
    _draw_heatmap(
        fig, (0.701, 0.008, 0.272, 0.184), MAT_B_R, LAB_B_R, cmap,
        label_colors=b_r_colors, title="全性能指标平均", fs_tick=8.9, fs_title=9.8,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # 固定画布尺寸输出，保证与原图 ar=0.602 极度吻合
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
