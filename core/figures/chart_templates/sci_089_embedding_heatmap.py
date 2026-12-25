#!/usr/bin/env python3
"""d00089: 多批次高维流形整合 UMAP 与三联特征矩阵热图复合面板 (Nat Comput Sci 风格 1:1 复刻)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Ellipse
import numpy as np

# 兼容导入 NewMathAgent 配色工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 从原图精确采样的 12 类流形色板 (索引 0 为未选中灰)
_ORIG_CLUSTER_COLORS = [
    "#DCDCDC",  # 0: 未选中
    "#7BB66A",  # 1: 类别 C1 (草绿)
    "#E44849",  # 2: 类别 C2 (珊瑚红)
    "#4B79C5",  # 3: 类别 C3 (钴蓝)
    "#5BC4C8",  # 4: 类别 C4 (青碧)
    "#A04FA4",  # 5: 类别 C5 (兰紫)
    "#F38E36",  # 6: 类别 C6 (暖橙)
    "#6DAEE2",  # 7: 类别 C7 (天蓝)
    "#AC99C8",  # 8: 类别 C8 (淡紫)
    "#1C4B99",  # 9: 类别 C9 (深海蓝)
    "#367D42",  # 10: 其他 (深绿)
    "#EEE24D",  # 11: 未归类 (明黄)
]
_CLUSTER_LABELS = [
    "未选中", "类别 C1", "类别 C2", "类别 C3", "类别 C4", "类别 C5",
    "类别 C6", "类别 C7", "类别 C8", "类别 C9", "其他", "未归类",
]

# 从原图精确采样的 c/d 曲线主色
_ORIG_LINE_COLORS = ["#ED1C24", "#09A14B", "#2456A6"]

# 与原图一致的深紫-钢蓝-青绿-明黄连续热图色带
_ORIG_HEATMAP_CMAP = LinearSegmentedColormap.from_list(
    "orig_ncs_consistency",
    [
        (0.00, "#43274D"),
        (0.18, "#46356C"),
        (0.38, "#356184"),
        (0.58, "#39958B"),
        (0.78, "#7CC468"),
        (1.00, "#ECE74A"),
    ],
)

_MATRIX_LABELS = [
    "基态", "核心A", "核心B", "边缘A", "边缘B", "桥接簇",
    "双态簇", "稀疏簇", "枢纽簇", "响应簇", "特异簇", "调控簇", "未知",
]


def _resolve_theme():
    use_custom_pal = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_custom_pal and get_palette is not None:
        base_pal = list(get_palette("auto"))
        cmap_ext = plt.get_cmap("tab20")
        ext = [matplotlib.colors.to_hex(cmap_ext(i)) for i in range(20)]
        full = (base_pal + ext)[:12]
        cluster_colors = ["#DCDCDC"] + full[:11]
        line_colors = (base_pal + ["#D62728", "#2CA02C", "#1F77B4"])[:3]
    else:
        cluster_colors = list(_ORIG_CLUSTER_COLORS)
        line_colors = list(_ORIG_LINE_COLORS)

    env_cmap = os.environ.get("NMA_FIG_CMAP")
    if env_cmap:
        try:
            hm_cmap = plt.get_cmap(env_cmap)
        except Exception:
            hm_cmap = get_colormap() if get_colormap is not None else _ORIG_HEATMAP_CMAP
    else:
        hm_cmap = _ORIG_HEATMAP_CMAP

    return cluster_colors, line_colors, hm_cmap


def _sample_blob(rng: np.random.Generator, n: int, cx: float, cy: float,
                 sx: float, sy: float, angle_deg: float = 0.0,
                 warp: float = 0.0) -> tuple[np.ndarray, np.ndarray]:
    """生成带轻微旋转、非线性弯曲与紧致轮廓的二维高密度有机散点簇。"""
    u = rng.normal(0.0, 1.0, size=n)
    v = rng.normal(0.0, 1.0, size=n)
    # 更紧致截断，复刻原图雕塑感 UMAP 岛屿锐利边缘
    r = np.hypot(u, v)
    keep = np.where(r > 2.05, (2.05 * (0.94 + 0.06 * rng.random(n))) / np.maximum(r, 1e-6), 1.0)
    u = u * keep * sx * 0.84
    v = v * keep * sy * 0.84
    if warp != 0.0:
        u = u + warp * (v ** 2 - (sy * 0.84) ** 2)
    th = np.deg2rad(angle_deg)
    x = cx + u * np.cos(th) - v * np.sin(th)
    y = cy + u * np.sin(th) + v * np.cos(th)
    return x, y


def _build_umap_row_a(rng: np.random.Generator):
    """合成同域持续整合（Row a）的有机 UMAP 流形坐标与类别标签。"""
    specs = [
        # (n, cx, cy, sx, sy, angle, warp, label)
        # 主中心左叶（大云团）
        (3600, -0.55, 2.05, 0.72, 0.85, -18, 0.05, 2),   # C2 红上叶
        (1400, -0.95, 1.10, 0.60, 0.65, 12, -0.05, 2),   # C2 过渡
        (1500, -1.65, 0.15, 0.55, 0.34, -22, 0.08, 3),   # C3 蓝左翼
        (1900, -0.65, -0.78, 0.68, 0.42, -16, -0.08, 3), # C3 蓝下弧
        (680, -2.05, 0.72, 0.30, 0.45, 25, 0.0, 2),      # 红/蓝外小耳
        (480, -0.05, 0.35, 0.30, 0.42, -10, 0.0, 11),    # 未归类 黄口袋
        (980, 0.18, -1.18, 0.45, 0.38, -28, 0.0, 8),     # C8 淡紫右下
        (420, -1.15, -0.15, 0.45, 0.55, 5, 0.0, 2),      # 核心混杂
        (450, 0.10, 2.65, 0.38, 0.32, 30, 0.0, 11),      # 顶小黄点
        # 右上倾斜液滴岛
        (2100, 2.35, 1.15, 0.55, 0.82, 16, 0.05, 7),     # C7 天蓝主体
        (460, 1.80, 0.28, 0.30, 0.36, -24, 0.0, 5),      # C5 兰紫边
        (260, 1.50, -0.35, 0.20, 0.18, 25, 0.0, 4),      # C4 青小尾
        (320, 1.98, 0.55, 0.25, 0.30, 0, 0.0, 8),        # C8 淡紫
        # 底部独立小岛
        (1350, 0.15, -3.42, 0.42, 0.56, 8, -0.04, 1),    # C1 草绿主体
        (220, -0.06, -2.72, 0.18, 0.20, -12, 0.0, 6),    # C6 暖橙顶
        (160, 0.04, -2.98, 0.16, 0.15, 15, 0.0, 4),      # C4 青小核
        (140, 0.38, -3.65, 0.15, 0.15, 0, 0.0, 10),      # 其他 深绿
    ]
    xs, ys, ls = [], [], []
    for n, cx, cy, sx, sy, ang, w, lab in specs:
        x, y = _sample_blob(rng, n, cx, cy, sx, sy, ang, w)
        xs.append(x)
        ys.append(y)
        ls.append(np.full(n, lab, dtype=int))
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ls)


def _build_umap_row_b(rng: np.random.Generator):
    """合成跨域持续整合（Row b）的有机 UMAP 流形坐标与类别标签。"""
    specs = [
        # 主中心左宽云团 (花生/C型)
        (3400, -1.25, 1.38, 0.78, 0.92, -24, 0.06, 2),   # C2 红上左叶
        (1400, -0.58, 0.45, 0.62, 0.60, 15, -0.05, 2),   # C2 过渡
        (1700, -1.55, -0.78, 0.65, 0.45, -32, -0.10, 3), # C3 蓝左下弯
        (1100, -0.55, -0.92, 0.55, 0.38, 12, 0.05, 3),   # C3 蓝下沿
        (820, 0.12, -0.25, 0.40, 0.48, -18, 0.0, 8),     # C8 淡紫右翼
        (460, -0.35, -1.15, 0.34, 0.28, -20, 0.0, 11),   # 未归类 黄斑
        # 右上竖向液滴岛
        (1850, 2.35, 1.72, 0.52, 0.80, -12, 0.04, 7),    # C7 天蓝主体
        (460, 2.22, 0.65, 0.30, 0.38, 12, 0.0, 5),       # C5 兰紫颈
        (320, 2.02, -0.28, 0.20, 0.24, -10, 0.0, 9),     # C9 深蓝上方先导簇
        # 底部右侧岛 + 竖向细颈桥（核心簇/周期簇）
        (1450, 2.32, -3.55, 0.54, 0.44, -8, 0.0, 1),     # C1 草绿主体
        (260, 1.92, -2.55, 0.14, 0.36, -6, 0.0, 6),      # C6 暖橙细颈左（核心簇）
        (230, 2.06, -2.50, 0.13, 0.34, 4, 0.0, 4),       # C4 青细颈右（周期簇）
        (240, 2.68, -2.75, 0.18, 0.18, 0, 0.0, 9),       # C9 深蓝下方先导簇
        (140, 2.25, -3.35, 0.18, 0.16, 0, 0.0, 10),      # 其他 深绿
    ]
    xs, ys, ls = [], [], []
    for n, cx, cy, sx, sy, ang, w, lab in specs:
        x, y = _sample_blob(rng, n, cx, cy, sx, sy, ang, w)
        xs.append(x)
        ys.append(y)
        ls.append(np.full(n, lab, dtype=int))
    return np.concatenate(xs), np.concatenate(ys), np.concatenate(ls)


def _build_consistency_matrix(rng: np.random.Generator, variant: str) -> np.ndarray:
    """合成 13×13 离线基准 vs 迁移预测一致性矩阵（复刻原图深紫背景与黄绿对角结构）。"""
    n = 13
    mat = rng.uniform(0.015, 0.065, size=(n, n))
    # 沿对角线放置高一致性亮块
    if variant == "ours":
        diag_vals = [0.91, 0.94, 0.89, 0.85, 0.83, 0.87, 0.84, 0.88, 0.86, 0.92, 0.34, 0.78, 0.18]
        extras = [(10, 1, 0.32), (10, 2, 0.18), (10, 9, 0.25), (6, 1, 0.14), (11, 10, 0.12)]
    elif variant == "gen":
        diag_vals = [0.89, 0.92, 0.86, 0.80, 0.84, 0.85, 0.81, 0.84, 0.86, 0.89, 0.36, 0.68, 0.22]
        extras = [(10, 1, 0.38), (6, 1, 0.22), (6, 12, 0.28), (10, 12, 0.20), (4, 12, 0.16)]
    else:  # transfer
        diag_vals = [0.88, 0.76, 0.84, 0.78, 0.81, 0.74, 0.76, 0.82, 0.78, 0.85, 0.30, 0.60, 0.19]
        extras = [(10, 1, 0.42), (1, 10, 0.20), (6, 1, 0.26), (11, 9, 0.24), (7, 12, 0.22), (10, 12, 0.25)]

    for i, v in enumerate(diag_vals):
        mat[i, i] = v
    for r, c, v in extras:
        mat[r, c] = v
    return np.clip(mat, 0.0, 1.0)


def _draw_umap_panel(ax, x, y, labels, active_probs, cluster_colors, rng, title_top, title_sub, xlim, ylim):
    """绘制单个矩形边框无刻度 UMAP 面板。"""
    # 底层统一淡灰未选中点云
    ax.scatter(x, y, c=cluster_colors[0], s=0.82, alpha=0.85, linewidths=0, rasterized=True, zorder=1)
    # 顶层按当前阶段采样率叠加着色类别
    mask = np.zeros(len(x), dtype=bool)
    for cls_id, prob in active_probs.items():
        if prob <= 0:
            continue
        cls_idx = np.where(labels == cls_id)[0]
        if len(cls_idx) == 0:
            continue
        if prob >= 0.999:
            chosen = cls_idx
        else:
            k = max(1, int(len(cls_idx) * prob))
            chosen = rng.choice(cls_idx, size=k, replace=False)
        mask[chosen] = True

    active_idx = np.where(mask)[0]
    rng.shuffle(active_idx)
    if len(active_idx) > 0:
        cols = [cluster_colors[c] for c in labels[active_idx]]
        ax.scatter(
            x[active_idx], y[active_idx], c=cols, s=0.95, alpha=0.90,
            linewidths=0, rasterized=True, zorder=2
        )

    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_color("#555555")
        sp.set_linewidth(0.75)

    ax.text(
        0.5, 1.092, title_top, transform=ax.transAxes,
        ha="center", va="bottom", fontsize=9.0, color="#1A1A1A"
    )
    ax.text(
        0.5, 1.026, title_sub, transform=ax.transAxes,
        ha="center", va="bottom", fontsize=8.4, color="#1A1A1A"
    )


def build_figure() -> plt.Figure:
    cluster_colors, line_colors, hm_cmap = _resolve_theme()
    rng = np.random.default_rng(2025)

    # 匹配原图 2020x2618 (AR = 0.7716)
    fig = plt.figure(figsize=(8.0, 10.37), facecolor="#FFFFFF")

    # 生成两套 UMAP 底座点云
    xa, ya, la = _build_umap_row_a(rng)
    xb, yb, lb = _build_umap_row_b(rng)

    # ------------------------------------------------------------------
    # Row a: 同域持续流形整合 (4 个正方形 UMAP 面板)
    # ------------------------------------------------------------------
    fig.text(0.016, 0.982, "a", fontsize=13.5, fontweight="bold", color="#111111", va="top")
    fig.text(0.517, 0.978, "同域持续流形整合", fontsize=9.5, color="#1A1A1A", ha="center", va="center")
    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (0.375, 0.964), (0.660, 0.964),
            arrowstyle="-|>", mutation_scale=8.5, linewidth=0.9, color="#222222",
            transform=fig.transFigure
        )
    )

    x_cols = [0.056, 0.289, 0.522, 0.755]
    pw, ph = 0.218, 0.168  # 8.0*0.218=1.744" ≈ 10.37*0.168=1.742" (完美正方形)
    row_a_y = 0.756
    row_a_titles = [
        ("$t$ = 0", "基准集 (M1+M2+M3)"),
        ("$t$ = 1", "批次 A (M1+M2)"),
        ("$t$ = 2", "批次 B (M1+M3)"),
        ("$t$ = 3", "批次 C (M2+M3)"),
    ]
    row_a_probs = [
        {i: 0.97 for i in range(1, 12)},
        {2: 0.78, 3: 0.02, 1: 0.02},
        {2: 0.20, 3: 0.34, 8: 0.28, 1: 0.32, 11: 0.24, 6: 0.22, 4: 0.18},
        {2: 0.24, 3: 0.26, 8: 0.24, 7: 0.14, 5: 0.18, 1: 0.26, 6: 0.16, 4: 0.14},
    ]
    for i in range(4):
        ax = fig.add_axes([x_cols[i], row_a_y, pw, ph])
        _draw_umap_panel(
            ax, xa, ya, la, row_a_probs[i], cluster_colors, rng,
            row_a_titles[i][0], row_a_titles[i][1], (-3.45, 4.15), (-5.15, 4.15)
        )

    # ------------------------------------------------------------------
    # Row b: 跨域持续流形整合 (4 个正方形 UMAP 面板 + 虚线圈注释)
    # ------------------------------------------------------------------
    fig.text(0.016, 0.726, "b", fontsize=13.5, fontweight="bold", color="#111111", va="top")
    fig.text(0.517, 0.722, "跨域持续流形整合", fontsize=9.5, color="#1A1A1A", ha="center", va="center")
    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (0.375, 0.708), (0.660, 0.708),
            arrowstyle="-|>", mutation_scale=8.5, linewidth=0.9, color="#222222",
            transform=fig.transFigure
        )
    )

    row_b_y = 0.500
    row_b_titles = [
        ("$t$ = 0", "源域基准 (M1+M2+M3)"),
        ("$t$ = 1", "目标域 A (M2)"),
        ("$t$ = 2", "目标域 B (M1+M3)"),
        ("$t$ = 3", "目标域 C (M2)"),
    ]
    row_b_probs = [
        {i: 0.97 for i in range(1, 12)},
        {2: 0.08, 3: 0.03, 1: 0.45, 6: 0.95, 4: 0.95, 7: 0.02},
        {2: 0.14, 3: 0.20, 7: 0.44, 5: 0.42, 9: 0.95, 8: 0.16, 1: 0.05},
        {2: 0.18, 3: 0.20, 8: 0.24, 7: 0.16, 1: 0.36, 4: 0.10},
    ]
    row_b_axes = []
    for i in range(4):
        ax = fig.add_axes([x_cols[i], row_b_y, pw, ph])
        _draw_umap_panel(
            ax, xb, yb, lb, row_b_probs[i], cluster_colors, rng,
            row_b_titles[i][0], row_b_titles[i][1], (-3.55, 4.15), (-5.05, 3.85)
        )
        row_b_axes.append(ax)

    # Row b, t=1 红色虚线椭圆与引线标注
    ax_b1 = row_b_axes[1]
    ax_b1.add_patch(
        Ellipse((1.98, -2.52), width=0.88, height=1.38, fill=False,
                edgecolor="#C02E34", linestyle="--", linewidth=0.9, zorder=5)
    )
    ax_b1.annotate(
        "核心簇", xy=(1.82, -2.42), xytext=(-1.70, -2.65),
        fontsize=7.6, color="#1A1A1A", ha="center", va="center",
        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.65),
    )
    ax_b1.annotate(
        "周期簇", xy=(2.12, -2.46), xytext=(2.90, -1.35),
        fontsize=7.6, color="#1A1A1A", ha="center", va="center",
        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.65),
    )

    # Row b, t=2 双红色虚线圆与引线标注
    ax_b2 = row_b_axes[2]
    ax_b2.add_patch(
        Ellipse((2.02, -0.28), width=0.80, height=0.84, fill=False,
                edgecolor="#C02E34", linestyle="--", linewidth=0.9, zorder=5)
    )
    ax_b2.add_patch(
        Ellipse((2.68, -2.75), width=0.76, height=0.76, fill=False,
                edgecolor="#C02E34", linestyle="--", linewidth=0.9, zorder=5)
    )
    ax_b2.annotate(
        "先导簇", xy=(1.82, -0.66), xytext=(0.40, -1.85),
        fontsize=7.6, color="#1A1A1A", ha="center", va="center",
        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.65),
    )
    ax_b2.annotate(
        "", xy=(2.32, -2.62), xytext=(0.95, -1.96),
        arrowprops=dict(arrowstyle="-", color="#222222", lw=0.65),
    )

    # ------------------------------------------------------------------
    # Row b 下方共享圆点图例（类别标签）
    # ------------------------------------------------------------------
    fig.text(0.165, 0.467, "类别标签", fontsize=8.8, color="#222222", ha="right", va="center")
    leg_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=cluster_colors[i],
               markeredgecolor="none", markersize=6.8, label=_CLUSTER_LABELS[i])
        for i in range(12)
    ]
    fig.legend(
        handles=leg_handles, loc="center left", bbox_to_anchor=(0.178, 0.467),
        ncol=6, frameon=False, fontsize=8.1, handletextpad=0.35, columnspacing=1.15
    )

    # ------------------------------------------------------------------
    # Row c & d: 邻域重叠率随邻域规模变化曲线
    # ------------------------------------------------------------------
    xs_line = np.array([0, 500, 1000, 2500, 5000, 7500, 10000, 12500, 15000], dtype=float)
    y_c_ours = np.array([0.12, 0.30, 0.35, 0.43, 0.505, 0.555, 0.59, 0.618, 0.642])
    y_c_gen = np.array([0.055, 0.155, 0.185, 0.25, 0.32, 0.375, 0.415, 0.445, 0.468])
    y_c_trans = np.array([0.055, 0.13, 0.155, 0.205, 0.265, 0.312, 0.348, 0.376, 0.400])

    y_d_ours = np.array([0.10, 0.27, 0.31, 0.39, 0.468, 0.525, 0.562, 0.588, 0.608])
    y_d_gen = np.array([0.045, 0.182, 0.198, 0.245, 0.312, 0.372, 0.415, 0.450, 0.478])
    y_d_trans = np.array([0.095, 0.150, 0.165, 0.198, 0.242, 0.278, 0.302, 0.322, 0.338])

    curve_specs = [
        ("c", "源域基准（新增批次→全局）", (y_c_ours, y_c_gen, y_c_trans), [0.098, 0.280, 0.382, 0.132], True),
        ("d", "跨域迁移（新增批次→全局）", (y_d_ours, y_d_gen, y_d_trans), [0.568, 0.280, 0.382, 0.132], False),
    ]
    for tag, title, (yo, yg, yt), pos, show_ylabel in curve_specs:
        ax = fig.add_axes(pos)
        ax.plot(xs_line, yo, color=line_colors[0], lw=1.65, ls="-", label="本文方法")
        ax.plot(xs_line, yg, color=line_colors[1], lw=1.55, ls=(0, (3.2, 1.4)), label="通用泛化版")
        ax.plot(xs_line, yt, color=line_colors[2], lw=1.55, ls="-.", label="迁移微调版")

        ax.set_xlim(-250, 15450)
        ax.set_ylim(0.02, 0.72)
        ax.set_xticks([0, 2500, 5000, 7500, 10000, 12500, 15000])
        ax.set_xticklabels(["0", "2,500", "5,000", "7,500", "10,000", "12,500", "15,000"], fontsize=7.9)
        ax.set_yticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7])
        ax.set_yticklabels(["0", "0.1", "0.2", "0.3", "0.4", "0.5", "0.6", "0.7"], fontsize=7.9)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#333333")
        ax.spines["bottom"].set_color("#333333")
        ax.spines["left"].set_linewidth(0.8)
        ax.spines["bottom"].set_linewidth(0.8)
        ax.tick_params(length=3.2, width=0.75, color="#333333")

        ax.set_title(title, fontsize=9.0, color="#1A1A1A", pad=7)
        ax.set_xlabel("邻域规模", fontsize=8.8, color="#1A1A1A", labelpad=5)
        if show_ylabel:
            ax.set_ylabel("邻域重叠率", fontsize=8.8, color="#1A1A1A", labelpad=5)
        ax.legend(
            loc="lower right", frameon=False, fontsize=8.0,
            handlelength=2.2, labelspacing=0.45, borderaxespad=0.6
        )

    fig.text(0.016, 0.434, "c", fontsize=13.5, fontweight="bold", color="#111111", va="top")
    fig.text(0.500, 0.434, "d", fontsize=13.5, fontweight="bold", color="#111111", va="top")

    # ------------------------------------------------------------------
    # Row e, f, g: 三联 13×13 一致性矩阵热图 + 共享右侧色条
    # ------------------------------------------------------------------
    hm_specs = [
        ("e", "本文方法", "ours", 0.104, True),
        ("f", "通用泛化版", "gen", 0.398, False),
        ("g", "迁移微调版", "transfer", 0.692, False),
    ]
    hm_y = 0.058
    hm_w, hm_h = 0.184, 0.142  # 8.0*0.184=1.472" ≈ 10.37*0.142=1.473" (完美正方形)
    im_ref = None
    for tag, title, var, x0, show_ylabel in hm_specs:
        ax = fig.add_axes([x0, hm_y, hm_w, hm_h])
        mat = _build_consistency_matrix(rng, var)
        im_ref = ax.imshow(mat, cmap=hm_cmap, vmin=0.0, vmax=1.0, origin="lower", aspect="equal")

        ax.set_xticks(np.arange(13))
        ax.set_xticklabels(_MATRIX_LABELS, rotation=90, fontsize=6.6, color="#222222")
        ax.set_yticks(np.arange(13))
        ax.set_yticklabels(_MATRIX_LABELS, fontsize=6.6, color="#222222")
        ax.tick_params(length=2.6, width=0.65, color="#333333", pad=2.0)

        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#333333")
            sp.set_linewidth(0.7)

        ax.set_title(title, fontsize=9.0, color="#1A1A1A", pad=6)
        ax.set_xlabel("迁移预测标签", fontsize=8.4, color="#1A1A1A", labelpad=5)
        if show_ylabel:
            ax.set_ylabel("离线基准标签", fontsize=8.4, color="#1A1A1A", labelpad=6)

        fig.text(x0 - 0.088, 0.214, tag, fontsize=13.5, fontweight="bold", color="#111111", va="top")

    # 共享竖向一致性色条
    cax = fig.add_axes([0.898, 0.081, 0.017, 0.095])
    cbar = fig.colorbar(im_ref, cax=cax)
    cbar.set_ticks([0.0, 0.25, 0.50, 0.75, 1.0])
    cbar.set_ticklabels(["0", "0.25", "0.50", "0.75", "1.00"])
    cbar.ax.tick_params(labelsize=7.3, length=2.5, width=0.65, color="#333333")
    cbar.outline.set_linewidth(0.65)
    cbar.outline.set_edgecolor("#333333")
    cax.set_title("一致性", fontsize=8.1, color="#1A1A1A", pad=6)

    return fig


def main() -> None:
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00089.png"
    )
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
