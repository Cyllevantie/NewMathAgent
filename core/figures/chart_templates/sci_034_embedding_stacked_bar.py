# -*- coding: utf-8 -*-
"""1:1 像素级复刻模板 d00034：多状态聚类嵌入与堆叠柱状—占比扇区复合统计面板"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:
    get_palette = None
    get_colormap = None

# 全局字体与排版设置（零 RuntimeWarning）
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 从原图精确采样的默认配色
_ORIG_THEME = {
    "match": "#5AAE5A",      # 草绿
    "incorrect": "#EA2A36",  # 砖红/亮红
    "collision": "#ECE236",  # 柠檬黄
    "blank": "#28B5BE",      # 青蓝
    "rep1": "#1E124E",       # 深藏蓝
    "rep2": "#8E121E",       # 深酒红
    "gray": "#9E9E9E",       # 中性灰
    "outlier": "#EE2A36",    # 异常亮红
}

# 面板 h 多簇群默认配色（忠实原图草绿大簇 + 橄榄黄/浅粉/橙/蓝/青等小簇）
_ORIG_CLUSTER_COLORS = [
    "#1E9B47",  # 0 主簇深绿
    "#28AA52",  # 1 主簇亮绿
    "#C8D26E",  # 2 中左橄榄黄
    "#EBA7C2",  # 3 左下浅粉环
    "#3378B5",  # 4 上左蓝
    "#E88438",  # 5 右上橙
    "#1CA7B8",  # 6 中下青
    "#D9434E",  # 7 右侧红卫星
    "#9A9A9A",  # 8 灰卫星
    "#8A5CA8",  # 9 紫卫星
    "#A6D4E5",  # 10 浅冰蓝
    "#B88644",  # 11 赭石棕
    "#E5B24C",  # 12 琥珀黄
    "#58B368",  # 13 薄荷绿
    "#D97B9A",  # 14 玫瑰粉
    "#7A92A8",  # 15 蓝灰
]


def _resolve_colors():
    """解析实时换色环境变量；默认严格忠实原图配色。"""
    use_custom = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_custom and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        theme = {
            "match": pal[0],
            "incorrect": pal[1],
            "collision": pal[2],
            "blank": pal[3],
            "rep1": pal[0],
            "rep2": pal[1],
            "gray": "#A6AEB8",
            "outlier": pal[1],
        }
        # 扩展簇调色板
        ext = []
        for i in range(len(_ORIG_CLUSTER_COLORS)):
            ext.append(pal[i % len(pal)])
        cluster_colors = ext
    else:
        theme = dict(_ORIG_THEME)
        cluster_colors = list(_ORIG_CLUSTER_COLORS)
    return theme, cluster_colors


def _generate_umap_manifold(seed: int = 202505):
    """生成 1:1 紧凑岛屿式 2D 流形簇群散点（锐利多叶主簇 + 左中黄簇 + 左下粉环 + 微型卫星簇）。"""
    rng = np.random.default_rng(seed)

    xs_list, ys_list, cid_list, rep_list, out_list = [], [], [], [], []

    def add_blob(cx, cy, sx, sy, n, cid, angle=0.0, p_rep2=0.45, p_out=0.0, ring=False):
        if ring:
            th = rng.uniform(0, 2 * np.pi, n)
            rr = rng.normal(1.0, 0.13, n)
            u = sx * rr * np.cos(th)
            v = sy * rr * np.sin(th)
        else:
            u = rng.normal(0.0, sx, n)
            v = rng.normal(0.0, sy, n)
        ca, sa = np.cos(angle), np.sin(angle)
        x = cx + u * ca - v * sa
        y = cy + u * sa + v * ca
        xs_list.append(x)
        ys_list.append(y)
        cid_list.append(np.full(n, cid, dtype=int))
        rep_list.append((rng.random(n) < p_rep2).astype(int))
        out_list.append((rng.random(n) < p_out).astype(int))

    # 主右中紧凑不规则多叶大簇（模拟原图紧实轮廓与内部孔隙）
    add_blob(0.46, 0.14, 0.052, 0.125, 195, 0, angle=-0.22, p_rep2=0.40, p_out=0.0)
    add_blob(0.56, 0.28, 0.044, 0.088, 145, 0, angle=0.55, p_rep2=0.58, p_out=0.01)
    add_blob(0.41, 0.34, 0.036, 0.072, 105, 0, angle=-0.42, p_rep2=0.52, p_out=0.0)
    add_blob(0.52, 0.04, 0.040, 0.048, 85, 0, angle=0.18, p_rep2=0.44, p_out=0.0)
    add_blob(0.32, 0.10, 0.035, 0.032, 55, 0, angle=0.35, p_rep2=0.35, p_out=0.0)
    add_blob(0.52, 0.48, 0.028, 0.046, 65, 0, angle=-0.12, p_rep2=0.68, p_out=0.0)
    add_blob(0.61, 0.17, 0.028, 0.042, 48, 1, angle=0.25, p_rep2=0.55, p_out=0.0)
    add_blob(0.48, -0.05, 0.028, 0.026, 36, 2, angle=0.0, p_rep2=0.42, p_out=0.0)
    # 主簇下方紧密小叶与异常红点集群
    add_blob(0.37, -0.34, 0.030, 0.032, 48, 0, angle=0.15, p_rep2=0.46, p_out=0.88)
    add_blob(0.44, -0.52, 0.026, 0.036, 42, 5, angle=-0.35, p_rep2=0.38, p_out=0.0)
    add_blob(0.35, -0.68, 0.025, 0.034, 38, 6, angle=0.40, p_rep2=0.55, p_out=0.15)
    add_blob(0.28, -0.74, 0.024, 0.020, 26, 6, angle=0.20, p_rep2=0.60, p_out=0.0)

    # 左中橄榄黄紧凑双叶簇
    add_blob(-0.56, 0.06, 0.032, 0.055, 92, 2, angle=0.22, p_rep2=0.42, p_out=0.0)
    add_blob(-0.58, -0.07, 0.022, 0.026, 32, 2, angle=-0.35, p_rep2=0.52, p_out=0.0)
    add_blob(-0.62, -0.13, 0.014, 0.018, 14, 9, angle=0.0, p_rep2=0.20, p_out=0.0)

    # 左下浅粉紧凑环形簇
    add_blob(-0.22, -0.66, 0.056, 0.046, 86, 3, angle=0.22, p_rep2=0.44, p_out=0.0, ring=True)
    add_blob(-0.15, -0.73, 0.016, 0.016, 16, 3, angle=0.0, p_rep2=0.60, p_out=0.0)

    # 四周紧凑微型卫星簇（高留白比例）
    satellites = [
        (-0.46, 0.88, 0.018, 0.011, 18, 10, 0.25, 0.45, 0.0),
        (-0.22, 0.72, 0.020, 0.011, 22, 4, 0.40, 0.52, 0.0),
        (-0.25, 0.52, 0.018, 0.014, 24, 12, -0.25, 0.48, 0.90),
        (-0.88, 0.28, 0.016, 0.012, 14, 14, -0.5, 0.35, 0.0),
        (-0.78, -0.58, 0.017, 0.012, 14, 14, 0.3, 0.5, 0.0),
        (-0.50, -0.96, 0.020, 0.012, 18, 7, -0.6, 0.4, 0.94),
        (-0.18, -1.06, 0.016, 0.016, 16, 12, 0.2, 0.55, 0.0),
        (0.06, 0.16, 0.014, 0.014, 16, 8, 0.0, 0.3, 0.0),
        (0.32, -0.90, 0.018, 0.016, 18, 14, 0.4, 0.6, 0.0),
        (0.24, -1.16, 0.018, 0.015, 16, 10, -0.2, 0.45, 0.0),
        (0.64, 0.94, 0.015, 0.013, 14, 5, 0.3, 0.5, 0.0),
        (0.86, 0.64, 0.018, 0.014, 16, 5, -0.4, 0.3, 0.0),
        (1.00, 0.16, 0.018, 0.012, 14, 7, 0.15, 0.5, 0.0),
        (0.88, -0.42, 0.018, 0.012, 16, 7, -0.35, 0.6, 0.0),
        (0.96, -0.78, 0.016, 0.011, 12, 6, 0.2, 0.4, 0.0),
        (0.78, -0.90, 0.014, 0.012, 12, 13, 0.0, 0.5, 0.0),
        (0.56, -0.14, 0.016, 0.014, 16, 11, 0.2, 0.5, 0.0),
        (0.52, -0.78, 0.015, 0.012, 12, 9, -0.2, 0.4, 0.92),
        (0.08, -0.12, 0.015, 0.012, 12, 1, 0.1, 0.4, 0.0),
        (-0.36, 0.18, 0.014, 0.012, 14, 15, -0.2, 0.5, 0.0),
    ]
    for sat in satellites:
        add_blob(*sat)

    x = np.concatenate(xs_list)
    y = np.concatenate(ys_list)
    cid = np.concatenate(cid_list)
    rep = np.concatenate(rep_list)
    out = np.concatenate(out_list)
    return x, y, cid, rep, out


def _draw_umap_corner_axes(ax, x0=-1.08, y0=-1.36, length=0.48):
    """在 UMAP 子图左下角绘制简洁 L 形坐标箭头与轴标签。"""
    arrow_kw = dict(
        arrowstyle="-|>,head_length=0.28,head_width=0.14",
        color="#111827",
        linewidth=0.85,
        mutation_scale=10.0,
    )
    ax.annotate("", xy=(x0 + length, y0), xytext=(x0, y0), arrowprops=arrow_kw)
    ax.annotate("", xy=(x0, y0 + length), xytext=(x0, y0), arrowprops=arrow_kw)
    ax.text(
        x0 + length * 0.50,
        y0 - 0.065,
        "UMAP 1",
        ha="center",
        va="top",
        fontsize=8.2,
        color="#111827",
    )
    ax.text(
        x0 - 0.065,
        y0 + length * 0.50,
        "UMAP 2",
        ha="right",
        va="center",
        rotation=90,
        fontsize=8.2,
        color="#111827",
    )


def _draw_pie_with_labels(ax, values, colors, labels, title, label_specs, startangle=0.0):
    """绘制带纤细黑边、内部百分比与外部引线标注的精致扇区饼图。"""
    wedges, _ = ax.pie(
        values,
        colors=colors,
        startangle=startangle,
        counterclock=True,
        radius=0.92,
        wedgeprops=dict(edgecolor="#222222", linewidth=0.55),
    )
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9.2, color="#111827", pad=2.5, fontweight="normal")

    for spec in label_specs:
        txt = spec["text"]
        if spec["inside"]:
            ax.text(
                spec["xy"][0],
                spec["xy"][1],
                txt,
                ha="center",
                va="center",
                fontsize=7.3,
                color="#111111",
            )
        else:
            ax.annotate(
                txt,
                xy=spec["xy"],
                xytext=spec["xytext"],
                ha=spec.get("ha", "left"),
                va="center",
                fontsize=7.3,
                color="#111111",
                arrowprops=dict(
                    arrowstyle="-",
                    color="#222222",
                    linewidth=0.65,
                    shrinkA=1.0,
                    shrinkB=0.0,
                ),
            )


def build_figure() -> plt.Figure:
    """绘制 1:1 复刻五联横幅复合统计面板（h-l）。"""
    theme, cluster_colors = _resolve_colors()
    x, y, cid, rep, out = _generate_umap_manifold()

    # 原图 2308x728，纵横比 3.1703
    fig = plt.figure(figsize=(11.54, 3.64), dpi=240, facecolor="#FFFFFF")

    # ---------------- 面板 h, i, j：三联同源 UMAP 嵌入 ----------------
    umap_panels = [
        ("h", 0.030, 0.115, 0.184, 0.745),
        ("i", 0.228, 0.115, 0.184, 0.745),
        ("j", 0.426, 0.115, 0.184, 0.745),
    ]
    for letter, px, py, pw, ph in umap_panels:
        ax = fig.add_axes([px, py, pw, ph])
        ax.set_xlim(-1.26, 1.24)
        ax.set_ylim(-1.52, 1.24)
        ax.set_aspect("equal", adjustable="box")
        ax.set_axis_off()

        if letter == "h":
            pt_colors = [cluster_colors[c % len(cluster_colors)] for c in cid]
            ax.scatter(x, y, c=pt_colors, s=2.6, linewidths=0, alpha=0.92, rasterized=False)
        elif letter == "i":
            pt_colors = [theme["rep1"] if r == 0 else theme["rep2"] for r in rep]
            order = np.argsort(rep)
            ax.scatter(x[order], y[order], c=[pt_colors[k] for k in order], s=2.6, linewidths=0, alpha=0.92)
            leg_handles = [
                plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=theme["rep1"], markeredgecolor="none", markersize=6.0, label="批次 1"),
                plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=theme["rep2"], markeredgecolor="none", markersize=6.0, label="批次 2"),
            ]
            ax.legend(
                handles=leg_handles,
                loc="lower right",
                bbox_to_anchor=(1.02, -0.02),
                frameon=False,
                fontsize=8.2,
                handletextpad=0.35,
                labelspacing=0.35,
                borderaxespad=0.0,
            )
        else:
            # 面板 j：背景灰点先画，异常红点置顶凸显
            order = np.argsort(out)
            pt_colors = [theme["gray"] if o == 0 else theme["outlier"] for o in out[order]]
            ax.scatter(x[order], y[order], c=pt_colors, s=2.6, linewidths=0, alpha=0.92)
            leg_handles = [
                plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=theme["gray"], markeredgecolor="none", markersize=6.0, label="=4"),
                plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=theme["outlier"], markeredgecolor="none", markersize=6.0, label=">4"),
            ]
            ax.legend(
                handles=leg_handles,
                loc="lower right",
                bbox_to_anchor=(1.02, -0.02),
                frameon=False,
                fontsize=8.2,
                handletextpad=0.35,
                labelspacing=0.35,
                borderaxespad=0.0,
            )

        _draw_umap_corner_axes(ax)
        fig.text(px + 0.004, 0.892, letter, fontsize=11.5, fontweight="bold", color="#000000", ha="left", va="center")

    # ---------------- 面板 k：断轴排序柱状图（匹配/误判/冲突） ----------------
    bar_labels = [
        "F 1-G", "F 8-B", "F 1-47", "F 5-B", "C-150", "F 9-1",
        "F 8-4", "F 11-2", "F 5-21", "F 2-7", "F 9-2", "F 1-F",
        "F 2-B", "C-266", "F 10-1", "F 12-2", "C-371", "F 4-1",
        "C-178", "N-03", "C-52", "F 7-4", "F 16-1", "F 8-7",
    ]
    bar_heights = np.array([
        1390, 326, 188, 114, 96, 92,
        86, 82, 70, 66, 58, 52,
        40, 29, 25, 24, 18, 14,
        11, 9, 8, 7, 6, 5,
    ], dtype=float)
    bar_cats = [
        "match", "match", "match", "match", "collision", "match",
        "match", "match", "match", "incorrect", "match", "match",
        "match", "collision", "incorrect", "incorrect", "collision", "collision",
        "incorrect", "incorrect", "incorrect", "incorrect", "incorrect", "incorrect",
    ]
    bar_colors = [theme[c] for c in bar_cats]
    bx = np.arange(len(bar_labels))

    k_x0, k_w = 0.652, 0.220
    k_lo_y0, k_lo_h = 0.320, 0.335
    k_hi_y0, k_hi_h = 0.700, 0.155

    ax_k_hi = fig.add_axes([k_x0, k_hi_y0, k_w, k_hi_h])
    ax_k_lo = fig.add_axes([k_x0, k_lo_y0, k_w, k_lo_h])

    # 上半段 [1200, 1500]
    ax_k_hi.bar(bx, bar_heights, width=0.78, color=bar_colors, edgecolor="#111111", linewidth=0.52)
    ax_k_hi.set_xlim(-0.75, len(bar_labels) - 0.25)
    ax_k_hi.set_ylim(1200, 1500)
    ax_k_hi.set_yticks([1200, 1500])
    ax_k_hi.set_yticklabels(["1,200", "1,500"], fontsize=8.3, color="#111827")
    ax_k_hi.set_xticks([])
    ax_k_hi.spines["top"].set_visible(False)
    ax_k_hi.spines["right"].set_visible(False)
    ax_k_hi.spines["left"].set_linewidth(0.75)
    ax_k_hi.spines["bottom"].set_linewidth(0.75)
    ax_k_hi.tick_params(axis="y", length=3.2, width=0.65, color="#111827", pad=2.5)

    # 下半段 [0, 400]
    ax_k_lo.bar(bx, bar_heights, width=0.78, color=bar_colors, edgecolor="#111111", linewidth=0.52)
    ax_k_lo.set_xlim(-0.75, len(bar_labels) - 0.25)
    ax_k_lo.set_ylim(0, 400)
    ax_k_lo.set_yticks([0, 400])
    ax_k_lo.set_yticklabels(["0", "400"], fontsize=8.3, color="#111827")
    ax_k_lo.set_xticks(bx)
    ax_k_lo.set_xticklabels(bar_labels, rotation=90, ha="center", va="top", fontsize=6.2, color="#111827")
    ax_k_lo.spines["top"].set_visible(False)
    ax_k_lo.spines["right"].set_visible(False)
    ax_k_lo.spines["left"].set_linewidth(0.75)
    ax_k_lo.spines["bottom"].set_linewidth(0.75)
    ax_k_lo.tick_params(axis="y", length=3.2, width=0.65, color="#111827", pad=2.5)
    ax_k_lo.tick_params(axis="x", length=0, pad=2.5)

    # 共享 Y 轴标题与 X 轴标题
    fig.text(
        k_x0 - 0.048,
        0.555,
        "样本数量",
        rotation=90,
        ha="center",
        va="center",
        fontsize=9.1,
        color="#111827",
    )
    fig.text(
        k_x0 + k_w * 0.50,
        0.135,
        "特征类别",
        ha="center",
        va="center",
        fontsize=9.0,
        color="#111827",
    )

    # 面板 k 图例（右上角）
    k_handles = [
        mpatches.Patch(facecolor=theme["match"], edgecolor="#222222", linewidth=0.55, label="匹配"),
        mpatches.Patch(facecolor=theme["incorrect"], edgecolor="#222222", linewidth=0.55, label="误判"),
        mpatches.Patch(facecolor=theme["collision"], edgecolor="#222222", linewidth=0.55, label="冲突"),
    ]
    ax_k_lo.legend(
        handles=k_handles,
        loc="upper right",
        bbox_to_anchor=(0.99, 0.99),
        frameon=False,
        fontsize=8.4,
        handlelength=0.95,
        handleheight=0.95,
        handletextpad=0.45,
        labelspacing=0.40,
    )
    fig.text(k_x0 - 0.049, 0.892, "k", fontsize=11.5, fontweight="bold", color="#000000", ha="left", va="center")

    # ---------------- 面板 l：双占比饼图 + 四项垂直图例 ----------------
    fig.text(0.892, 0.892, "l", fontsize=11.5, fontweight="bold", color="#000000", ha="left", va="center")

    # 上饼图：输入特征（87% 匹配 / 13% 误判，红扇区精确落在右下 4 点方向）
    ax_p1 = fig.add_axes([0.876, 0.618, 0.095, 0.215])
    _draw_pie_with_labels(
        ax_p1,
        values=[87.0, 13.0],
        colors=[theme["match"], theme["incorrect"]],
        labels=["匹配", "误判"],
        title="输入特征",
        startangle=0.0,
        label_specs=[
            {"text": "87%", "inside": True, "xy": (-0.28, 0.14)},
            {"text": "13%", "inside": False, "xy": (0.85, -0.35), "xytext": (1.12, -0.78), "ha": "left"},
        ],
    )

    # 下饼图：总检出率（按逆时针 88.5% 匹配 -> 6.8% 冲突 -> 4.4% 误判 -> 0.3% 空白）
    ax_p2 = fig.add_axes([0.876, 0.365, 0.095, 0.215])
    _draw_pie_with_labels(
        ax_p2,
        values=[88.5, 6.8, 4.4, 0.3],
        colors=[theme["match"], theme["collision"], theme["incorrect"], theme["blank"]],
        labels=["匹配", "冲突", "误判", "空白"],
        title="总检出率",
        startangle=0.0,
        label_specs=[
            {"text": "88.5%", "inside": True, "xy": (-0.25, 0.14)},
            {"text": "0.3%", "inside": False, "xy": (0.92, -0.01), "xytext": (1.28, 0.06), "ha": "left"},
            {"text": "4.4%", "inside": False, "xy": (0.91, -0.14), "xytext": (1.28, -0.45), "ha": "left"},
            {"text": "6.8%", "inside": False, "xy": (0.80, -0.45), "xytext": (0.76, -1.24), "ha": "center"},
        ],
    )

    # 底部四项图例（匹配 / 误判 / 冲突 / 空白）
    ax_leg = fig.add_axes([0.878, 0.105, 0.108, 0.195])
    ax_leg.set_axis_off()
    l_handles = [
        mpatches.Patch(facecolor=theme["match"], edgecolor="#222222", linewidth=0.55, label="匹配"),
        mpatches.Patch(facecolor=theme["incorrect"], edgecolor="#222222", linewidth=0.55, label="误判"),
        mpatches.Patch(facecolor=theme["collision"], edgecolor="#222222", linewidth=0.55, label="冲突"),
        mpatches.Patch(facecolor=theme["blank"], edgecolor="#222222", linewidth=0.55, label="空白"),
    ]
    ax_leg.legend(
        handles=l_handles,
        loc="center left",
        bbox_to_anchor=(0.02, 0.50),
        frameon=False,
        fontsize=8.3,
        handlelength=0.95,
        handleheight=0.95,
        handletextpad=0.45,
        labelspacing=0.42,
    )

    # 隐形角标锚点，确保 bbox_inches='tight' 后仍精确维持原图 3.17:1 超宽横幅比例
    anchor_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    anchor_ax.set_axis_off()
    anchor_ax.plot([0.005, 0.995], [0.02, 0.98], alpha=0.0, color="#FFFFFF")

    return fig


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00034.png"
    )
    out_file = Path(out_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(
        str(out_file),
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.03,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
