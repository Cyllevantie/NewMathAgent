# -*- coding: utf-8 -*-
"""1:1 复刻 d08931 (Nat Struct Mol Biol 高密复合数据面板)
完全中文化与领域脱敏，支持 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 换色。
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Ellipse, Polygon, FancyArrowPatch
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import gaussian_kde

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
    """默认严格使用原图精确配色；换色模式下切换至 get_palette("auto") 与 NMA_FIG_CMAP。"""
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        c_blue = pal[0]
        c_red = pal[1]
        c_green = pal[2]
        c_orange = pal[3]
        c_purple = pal[4]
        c_teal = pal[5]
        c_bar_gray = pal[6]
        c_violin_gray = pal[7]
        c_blue_band = c_blue
        c_orange_band = c_orange
        c_peach = pal[1]
        c_pink = pal[3]
        c_lav = pal[4]
        c_mint = pal[5]
        c_node_mint = pal[5]
        c_node_pink = pal[3]
        c_node_peach = pal[1]
        c_node_lav = pal[4]
        c_wedge_hi = c_blue
        c_wedge_lo = pal[5]
        c_k_fill = c_blue
        c_k_edge = "#222222"
        c_h_fill = c_orange
        c_h_edge = c_red
        c_j_fill = c_violin_gray
        c_j_edge = c_purple
        c_b_gray = c_bar_gray
        cmap_div = LinearSegmentedColormap.from_list("pal_div", [pal[0], "#F7F7F7", pal[1]])
        cmap_seq = LinearSegmentedColormap.from_list("pal_seq", [pal[4], pal[0], pal[2], pal[3]])
    else:
        c_blue = "#2B74A7"
        c_red = "#C84B43"
        c_green = "#1F9A44"
        c_orange = "#E67E22"
        c_purple = "#7D6B9E"
        c_teal = "#53B2A1"
        c_bar_gray = "#CECCCC"
        c_violin_gray = "#D5D7D9"
        c_blue_band = "#BBD5E8"
        c_orange_band = "#F5CDA7"
        c_peach = "#FAD8CD"
        c_pink = "#F9D6E6"
        c_lav = "#DFD3EE"
        c_mint = "#C9EBE5"
        c_node_mint = "#90CFC4"
        c_node_pink = "#E7A7C5"
        c_node_peach = "#E5AE9C"
        c_node_lav = "#B8A5D4"
        c_wedge_hi = "#2B74A7"
        c_wedge_lo = "#C5DBE9"
        c_k_fill = "#336D9A"
        c_k_edge = "#1E3F5A"
        c_h_fill = "#F3C394"
        c_h_edge = "#D9822B"
        c_j_fill = "#D6D8DA"
        c_j_edge = "#7E8287"
        c_b_gray = "#CFCDCD"
        cmap_div = LinearSegmentedColormap.from_list(
            "ref_div", ["#5B7CC0", "#8DA8DB", "#F2F2F2", "#EE9B7B", "#C63B32"]
        )
        cmap_seq = plt.get_cmap("viridis")

    if has_cmap:
        user_cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        cmap_div = user_cmap
        cmap_seq = user_cmap

    return {
        "has_pal": has_pal,
        "blue": c_blue,
        "red": c_red,
        "green": c_green,
        "orange": c_orange,
        "purple": c_purple,
        "teal": c_teal,
        "bar_gray": c_b_gray,
        "violin_gray": c_violin_gray,
        "blue_band": c_blue_band,
        "orange_band": c_orange_band,
        "peach": c_peach,
        "pink": c_pink,
        "lav": c_lav,
        "mint": c_mint,
        "node_mint": c_node_mint,
        "node_pink": c_node_pink,
        "node_peach": c_node_peach,
        "node_lav": c_node_lav,
        "wedge_hi": c_wedge_hi,
        "wedge_lo": c_wedge_lo,
        "k_fill": c_k_fill,
        "k_edge": c_k_edge,
        "h_fill": c_h_fill,
        "h_edge": c_h_edge,
        "j_fill": c_j_fill,
        "j_edge": c_j_edge,
        "cmap_div": cmap_div,
        "cmap_seq": cmap_seq,
    }


def _draw_network(ax, colors, cross_mode=None, origin=(0.0, 0.0), scale=1.0):
    """在指定 Axes 上绘制 4 个社群的模块化交互网络。
    cross_mode: None (面板 a), 'within' (示例 1), 'between' (示例 2)
    """
    ox, oy = origin
    s = scale

    def tf(pt):
        return (ox + pt[0] * s, oy + pt[1] * s)

    # 社群背景椭圆
    comm_specs = [
        ((0.18, 0.72), 0.34, 0.34, 15, colors["mint"], 0.85),
        ((0.77, 0.70), 0.30, 0.44, -20, colors["pink"], 0.80),
        ((0.22, 0.24), 0.34, 0.30, 12, colors["peach"], 0.85),
        ((0.63, 0.24), 0.30, 0.30, -10, colors["lav"], 0.82),
    ]
    for center, w, h, ang, col, alp in comm_specs:
        cx, cy = tf(center)
        ax.add_patch(
            Ellipse(
                (cx, cy), w * s, h * s, angle=ang,
                facecolor=col, edgecolor="none", alpha=alp, zorder=1
            )
        )

    # 节点坐标与颜色
    nodes = {
        "m1": ((0.10, 0.80), colors["node_mint"]),
        "m2": ((0.27, 0.82), colors["node_mint"]),
        "m3": ((0.25, 0.61), colors["node_mint"]),
        "hub": ((0.46, 0.56), "#FFFFFF"),
        "p1": ((0.69, 0.78), colors["node_pink"]),
        "p2": ((0.79, 0.88), colors["node_pink"]),
        "p3": ((0.90, 0.74), colors["node_pink"]),
        "p4": ((0.81, 0.53), colors["node_pink"]),
        "o1": ((0.12, 0.26), colors["node_peach"]),
        "o2": ((0.29, 0.35), colors["node_peach"]),
        "o3": ((0.21, 0.14), colors["node_peach"]),
        "l1": ((0.56, 0.32), colors["node_lav"]),
        "l2": ((0.53, 0.12), colors["node_lav"]),
        "l3": ((0.72, 0.24), colors["node_lav"]),
    }

    # 边: (u, v, is_as, width)
    edges = [
        ("m1", "m2", False, 1.8),
        ("m1", "m3", False, 1.8),
        ("m2", "m3", True, 5.2),
        ("m3", "hub", False, 1.8),
        ("hub", "o2", False, 1.8),
        ("hub", "l1", False, 1.8),
        ("p1", "p2", False, 1.8),
        ("p2", "p3", False, 1.8),
        ("p1", "p3", True, 2.8),
        ("p1", "p4", False, 1.8),
        ("p3", "p4", True, 3.0),
        ("p4", "l1", False, 1.8),
        ("p4", "l3", False, 1.8),
        ("o1", "o2", True, 2.6),
        ("o1", "o3", False, 1.8),
        ("o2", "o3", False, 1.8),
        ("o2", "l1", True, 3.3),
        ("l1", "l2", False, 1.8),
        ("l1", "l3", False, 1.8),
        ("l2", "l3", False, 1.8),
        ("m3", "o2", False, 1.6),
        ("p1", "hub", False, 1.6),
    ]

    for u, v, is_as, lw in edges:
        x1, y1 = tf(nodes[u][0])
        x2, y2 = tf(nodes[v][0])
        if is_as:
            # 高特异性边带轻微外轮廓增强视觉厚度
            ax.plot(
                [x1, x2], [y1, y2],
                color=colors["blue"], lw=lw * s, solid_capstyle="round", zorder=3
            )
            if lw > 4.5:
                ax.plot(
                    [x1, x2], [y1, y2],
                    color="#154A73" if not colors["has_pal"] else colors["k_edge"],
                    lw=(lw + 1.8) * s, solid_capstyle="round", zorder=2, alpha=0.35
                )
        else:
            ax.plot(
                [x1, x2], [y1, y2],
                color="#A6ADB3", lw=lw * s, solid_capstyle="round", zorder=2
            )

    # 节点
    node_r = 0.044 * s
    for _, (pt, col) in nodes.items():
        cx, cy = tf(pt)
        ax.add_patch(
            patches.Circle(
                (cx, cy), node_r,
                facecolor=col, edgecolor="#1A1A1A", linewidth=1.25 * max(s, 0.78), zorder=5
            )
        )

    # 移除标记 X
    if cross_mode == "within":
        x1, y1 = tf(nodes["m2"][0])
        x2, y2 = tf(nodes["m3"][0])
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.scatter(
            [mx], [my], marker="X", s=160 * (s ** 1.4),
            color="#111111", edgecolor="#FFFFFF", linewidth=0.9, zorder=8
        )
    elif cross_mode == "between":
        x1, y1 = tf(nodes["o2"][0])
        x2, y2 = tf(nodes["l1"][0])
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2
        ax.scatter(
            [mx], [my], marker="X", s=160 * (s ** 1.4),
            color="#111111", edgecolor="#FFFFFF", linewidth=0.9, zorder=8
        )


def _draw_tapered_wedge(ax, x0, y0, w, h, col_left, col_right, label_left="高", label_mid="", label_right="低"):
    """绘制高→低渐细三角形色带。"""
    n_seg = 40
    cmap = LinearSegmentedColormap.from_list("wedge", [col_left, col_right])
    for i in range(n_seg):
        t0 = i / n_seg
        t1 = (i + 1) / n_seg
        xl = x0 + t0 * w
        xr = x0 + t1 * w
        hl = h * (1.0 - 0.88 * t0)
        hr = h * (1.0 - 0.88 * t1)
        poly = Polygon(
            [(xl, y0), (xr, y0), (xr, y0 + hr), (xl, y0 + hl)],
            closed=True, facecolor=cmap(t0), edgecolor="none", zorder=2
        )
        ax.add_patch(poly)
    ax.text(x0, y0 - 0.14 * h - 0.18, label_left, fontsize=7.6, ha="left", va="top", color="#1A1A1A")
    ax.text(x0 + w, y0 - 0.14 * h - 0.18, label_right, fontsize=7.6, ha="right", va="top", color="#1A1A1A")
    if label_mid:
        ax.text(x0 + 0.5 * w, y0 - 0.14 * h - 0.18, label_mid, fontsize=7.2, ha="center", va="top", color="#2A2A2A")


def _draw_boxplot_stats(ax, data, pos, width=0.22, horizontal=False, lw=0.8, color="#222222", alpha=0.88):
    """在琴图内部叠加简约箱线图。"""
    q1, med, q3 = np.percentile(data, [25, 50, 75])
    iqr = q3 - q1
    lo = np.max([np.min(data), q1 - 1.5 * iqr])
    hi = np.min([np.max(data), q3 + 1.5 * iqr])
    hw = width / 2.0
    if horizontal:
        ax.plot([lo, hi], [pos, pos], color=color, lw=lw, zorder=5)
        ax.add_patch(
            patches.Rectangle(
                (q1, pos - hw), q3 - q1, width,
                facecolor="#FFFFFF", edgecolor=color, linewidth=lw, alpha=alpha, zorder=6
            )
        )
        ax.plot([med, med], [pos - hw, pos + hw], color=color, lw=lw * 1.4, zorder=7)
    else:
        ax.plot([pos, pos], [lo, hi], color=color, lw=lw, zorder=5)
        ax.add_patch(
            patches.Rectangle(
                (pos - hw, q1), width, q3 - q1,
                facecolor="#FFFFFF", edgecolor=color, linewidth=lw, alpha=alpha, zorder=6
            )
        )
        ax.plot([pos - hw, pos + hw], [med, med], color=color, lw=lw * 1.4, zorder=7)


def _panel_label(fig, x, y, letter, title=None):
    fig.text(x, y, letter, fontsize=11.5, fontweight="bold", ha="left", va="top", color="#111111")
    if title:
        fig.text(x + 0.022, y - 0.001, title, fontsize=8.8, ha="left", va="top", color="#1A1A1A")


def main():
    rng = np.random.default_rng(42)
    colors = _resolve_colors()

    # 精确匹配参考图纵横比 2084/2711 = 0.7687
    fig = plt.figure(figsize=(10.42, 13.555), facecolor="#FFFFFF")

    # =========================================================
    # Panel a: 接口级交互网络 + 图例
    # =========================================================
    _panel_label(fig, 0.012, 0.990, "a", "接口级交互网络")
    ax_a = fig.add_axes([0.008, 0.818, 0.342, 0.156])
    ax_a.set_xlim(0.0, 1.56)
    ax_a.set_ylim(0.0, 1.0)
    ax_a.axis("off")
    _draw_network(ax_a, colors, cross_mode=None, origin=(0.01, 0.02), scale=0.96)

    # Panel a 图例框
    leg_box = FancyBboxPatch(
        (0.99, 0.03), 0.548, 0.93,
        boxstyle="round,pad=0.012,rounding_size=0.025",
        facecolor="#FFFFFF", edgecolor="#333333", linewidth=0.95, zorder=2
    )
    ax_a.add_patch(leg_box)
    # 节点、边、社群
    ax_a.add_patch(patches.Circle((1.075, 0.855), 0.026, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=1.2, zorder=4))
    ax_a.text(1.13, 0.855, "节点（单元）", fontsize=7.2, va="center", ha="left", color="#1A1A1A")
    ax_a.plot([1.04, 1.11], [0.755, 0.755], color="#1A1A1A", lw=2.3, solid_capstyle="round", zorder=4)
    ax_a.text(1.13, 0.755, "连接（边）", fontsize=7.2, va="center", ha="left", color="#1A1A1A")
    for cx, cy, col in [(1.055, 0.665, colors["pink"]), (1.095, 0.665, colors["mint"]),
                        (1.055, 0.625, colors["peach"]), (1.095, 0.625, colors["lav"])]:
        ax_a.add_patch(patches.Circle((cx, cy), 0.021, facecolor=col, edgecolor="none", alpha=0.92, zorder=4))
    ax_a.text(1.13, 0.645, "社群（模块）", fontsize=7.2, va="center", ha="left", color="#1A1A1A")
    ax_a.plot([1.01, 1.518], [0.562, 0.562], ls="--", color="#555555", lw=0.85, zorder=3)
    ax_a.text(1.264, 0.472, "受动态调控影响的\n连接接口", fontsize=6.7, va="center", ha="center", color="#1A1A1A", linespacing=1.18)
    ax_a.plot([1.09, 1.19], [0.358, 0.358], color=colors["blue"], lw=3.2, solid_capstyle="round", zorder=4)
    ax_a.text(1.22, 0.358, "是", fontsize=7.2, va="center", ha="left", color="#1A1A1A")
    ax_a.plot([1.09, 1.19], [0.278, 0.278], color="#A6ADB3", lw=2.2, solid_capstyle="round", zorder=4)
    ax_a.text(1.22, 0.278, "否", fontsize=7.2, va="center", ha="left", color="#1A1A1A")
    ax_a.plot([1.01, 1.518], [0.215, 0.215], ls="--", color="#555555", lw=0.85, zorder=3)
    ax_a.text(1.264, 0.168, "节点状态特异性", fontsize=6.7, va="center", ha="center", color="#1A1A1A")
    # 渐细蓝楔
    n_s = 28
    w_cmap = LinearSegmentedColormap.from_list("aw", [colors["wedge_hi"], colors["wedge_lo"]])
    for i in range(n_s):
        t0, t1 = i / n_s, (i + 1) / n_s
        xl = 1.045 + t0 * 0.43
        xr = 1.045 + t1 * 0.43
        hl = 0.056 * (1.0 - 0.85 * t0)
        hr = 0.056 * (1.0 - 0.85 * t1)
        ax_a.add_patch(Polygon([(xl, 0.075), (xr, 0.075), (xr, 0.075 + hr), (xl, 0.075 + hl)],
                               closed=True, facecolor=w_cmap(t0), edgecolor="none", zorder=4))
    ax_a.text(1.045, 0.064, "高", fontsize=6.6, ha="left", va="top", color="#1A1A1A")
    ax_a.text(1.475, 0.064, "低", fontsize=6.6, ha="right", va="top", color="#1A1A1A")

    # =========================================================
    # Panel b: 双堆叠柱状图（各自独立 Y 轴）
    # =========================================================
    _panel_label(fig, 0.362, 0.990, "b")
    ax_b1 = fig.add_axes([0.415, 0.835, 0.044, 0.132])
    ax_b1.bar([0], [15450], width=0.52, color=colors["bar_gray"], edgecolor="none")
    ax_b1.bar([0], [2150], bottom=[15450], width=0.52, color=colors["blue"], edgecolor="none")
    ax_b1.set_xlim(-0.55, 0.55)
    ax_b1.set_ylim(0, 18600)
    ax_b1.set_xticks([0])
    ax_b1.set_xticklabels(["接口\n（边）"], fontsize=7.6)
    ax_b1.set_yticks([0, 5000, 10000, 15000])
    ax_b1.set_yticklabels(["0", "5,000", "10,000", "15,000"], fontsize=7.1)
    ax_b1.set_ylabel("计数 [n]", fontsize=8.0, labelpad=3)
    ax_b1.tick_params(axis="x", length=0, pad=4)
    ax_b1.tick_params(axis="y", length=3, width=0.8)
    for sp in ["top", "right", "bottom", "left"]:
        ax_b1.spines[sp].set_linewidth(0.8)
        ax_b1.spines[sp].set_color("#333333")

    ax_b2 = fig.add_axes([0.503, 0.835, 0.044, 0.132])
    ax_b2.bar([0], [6050], width=0.52, color=colors["bar_gray"], edgecolor="none")
    ax_b2.bar([0], [1780], bottom=[6050], width=0.52, color=colors["blue"], edgecolor="none")
    ax_b2.set_xlim(-0.55, 0.55)
    ax_b2.set_ylim(0, 8400)
    ax_b2.set_xticks([0])
    ax_b2.set_xticklabels(["单元\n（节点）"], fontsize=7.6)
    ax_b2.set_yticks([0, 2000, 4000, 6000, 8000])
    ax_b2.set_yticklabels(["0", "2,000", "4,000", "6,000", "8,000"], fontsize=7.1)
    ax_b2.tick_params(axis="x", length=0, pad=4)
    ax_b2.tick_params(axis="y", length=3, width=0.8)
    for sp in ["top", "right", "bottom", "left"]:
        ax_b2.spines[sp].set_linewidth(0.8)
        ax_b2.spines[sp].set_color("#333333")

    # =========================================================
    # Panel d: 渗流分析：主连通规模 (S)
    # =========================================================
    _panel_label(fig, 0.585, 0.990, "d")
    ax_d = fig.add_axes([0.642, 0.840, 0.312, 0.125])
    f_d = np.arange(0.0, 0.95, 0.1)
    ds_mean = np.array([0.0, 0.003, 0.020, 0.039, 0.050, 0.011, -0.044, -0.082, -0.072, -0.024])
    ds_ci = np.array([0.0, 0.005, 0.008, 0.009, 0.010, 0.009, 0.010, 0.011, 0.011, 0.011])
    ax_d.axhline(0.0, color="#6E6E6E", ls="--", lw=0.9, zorder=1)
    ax_d.plot(f_d, ds_mean, color=colors["red"], lw=1.6, marker="o", markersize=4.2, zorder=3, label="Δ均值（调控边 − 背景）")
    ax_d.fill_between(f_d, ds_mean - ds_ci, ds_mean + ds_ci, color=colors["blue_band"], alpha=0.55, lw=0, zorder=2, label="95% 置信区间")
    ax_d.set_title("渗流分析：主连通规模 (S)", fontsize=8.5, pad=6, color="#1A1A1A")
    ax_d.set_xlim(-0.04, 0.94)
    ax_d.set_ylim(-0.105, 0.076)
    ax_d.set_xticks([0, 0.2, 0.4, 0.6, 0.8])
    ax_d.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8"], fontsize=7.4)
    ax_d.set_yticks([-0.08, -0.04, 0.0, 0.04])
    ax_d.set_yticklabels(["-0.08", "-0.04", "0", "0.04"], fontsize=7.4)
    ax_d.set_xlabel("移除边比例 [f]", fontsize=8.0, labelpad=3)
    ax_d.set_ylabel("网络规模变化 [ΔS]", fontsize=8.0, labelpad=3)
    ax_d.legend(loc="upper right", fontsize=6.7, frameon=False, handlelength=1.8, borderaxespad=0.35)
    for sp in ["top", "right", "bottom", "left"]:
        ax_d.spines[sp].set_linewidth(0.8)
        ax_d.spines[sp].set_color("#333333")

    ax_dw = fig.add_axes([0.642, 0.793, 0.312, 0.022])
    ax_dw.set_xlim(0, 1)
    ax_dw.set_ylim(-0.9, 1.05)
    ax_dw.axis("off")
    _draw_tapered_wedge(ax_dw, 0.0, 0.22, 1.0, 0.68, "#9DA4AA", "#DCDFE2", "高", "按节点状态特异性降序移除", "低")

    # =========================================================
    # Panel c: 渗流分析流程说明 + 两个示例框
    # =========================================================
    _panel_label(fig, 0.012, 0.808, "c", "渗流分析")
    c_lines = (
        "1. 在完整网络中定义社群（功能模块）\n"
        "2. 按节点状态特异性对调控边进行排序\n"
        "3. 按特异性由高到低逐步移除调控边\n"
        "4. 移除过程中重算网络拓扑属性：\n"
        "     S = 主连通分量规模（节点占比）\n"
        "     E = 最短路径通信效率\n"
        "     跨社群边移除 = 所移边是否连接不同社群"
    )
    fig.text(0.018, 0.790, c_lines, fontsize=7.7, va="top", ha="left", color="#1E1E1E", linespacing=1.24)
    fig.text(0.018, 0.704, "两个示例：", fontsize=7.9, fontweight="bold", va="top", ha="left", color="#1E1E1E")

    # 两个示例子图框（与原图比例一致，饱满充实）
    ax_c1 = fig.add_axes([0.016, 0.562, 0.264, 0.128])
    ax_c1.set_xlim(0.0, 1.04)
    ax_c1.set_ylim(-0.02, 1.24)
    ax_c1.set_xticks([])
    ax_c1.set_yticks([])
    for sp in ["top", "right", "bottom", "left"]:
        ax_c1.spines[sp].set_linewidth(0.85)
        ax_c1.spines[sp].set_color("#333333")
    ax_c1.text(0.03, 1.20, "示例 1：社群内部边移除", fontsize=7.3, fontweight="bold", va="top", ha="left", color="#1A1A1A")
    ax_c1.text(0.03, 1.09, "主要引发局部重连；对主连通网络影响较小", fontsize=6.55, va="top", ha="left", color="#3A3A3A")
    _draw_network(ax_c1, colors, cross_mode="within", origin=(0.04, 0.02), scale=0.92)

    ax_c2 = fig.add_axes([0.292, 0.562, 0.264, 0.128])
    ax_c2.set_xlim(0.0, 1.04)
    ax_c2.set_ylim(-0.02, 1.24)
    ax_c2.set_xticks([])
    ax_c2.set_yticks([])
    for sp in ["top", "right", "bottom", "left"]:
        ax_c2.spines[sp].set_linewidth(0.85)
        ax_c2.spines[sp].set_color("#333333")
    ax_c2.text(0.03, 1.20, "示例 2：跨社群边移除", fontsize=7.3, fontweight="bold", va="top", ha="left", color="#1A1A1A")
    ax_c2.text(0.03, 1.09, "对跨社群连通性产生更强影响", fontsize=6.55, va="top", ha="left", color="#3A3A3A")
    _draw_network(ax_c2, colors, cross_mode="between", origin=(0.04, 0.02), scale=0.92)

    # 底部小图例框（位于 c1 与 c2 交界下方）
    ax_cleg = fig.add_axes([0.212, 0.542, 0.148, 0.022])
    ax_cleg.set_xlim(0, 1)
    ax_cleg.set_ylim(0, 1)
    ax_cleg.axis("off")
    ax_cleg.add_patch(
        FancyBboxPatch((0.02, 0.08), 0.96, 0.84, boxstyle="round,pad=0.02,rounding_size=0.08",
                       facecolor="#FFFFFF", edgecolor="#333333", linewidth=0.85, zorder=2)
    )
    ax_cleg.scatter([0.14], [0.50], marker="X", s=65, color="#111111", zorder=4)
    ax_cleg.text(0.24, 0.50, "已移除的调控边", fontsize=6.8, va="center", ha="left", color="#1A1A1A", zorder=4)

    # =========================================================
    # Panel e: 渗流分析：跨社群边
    # =========================================================
    _panel_label(fig, 0.585, 0.778, "e")
    ax_e = fig.add_axes([0.642, 0.630, 0.312, 0.120])
    f_e = np.arange(0.0, 0.95, 0.1)
    y_micro = np.array([0.0, 8.0, 15.0, 16.5, 18.2, 20.0, 21.5, 22.8, 25.0, 32.0])
    y_rand = np.array([0.0, 1.8, 3.6, 5.4, 7.6, 9.5, 11.4, 12.8, 14.3, 16.0])
    ci_lo = np.array([0.0, 0.1, 0.5, 1.0, 2.0, 3.2, 4.5, 5.8, 6.8, 8.0])
    ci_hi = np.array([0.0, 3.8, 7.0, 10.2, 13.0, 16.0, 18.5, 20.5, 22.8, 25.0])
    ax_e.fill_between(f_e, ci_lo, ci_hi, color=colors["blue_band"], alpha=0.52, lw=0, zorder=1, label="95% 置信区间")
    ax_e.plot(f_e, y_rand, color=colors["blue"], lw=1.6, zorder=2, label="随机移除")
    ax_e.plot(f_e, y_micro, color=colors["green"], lw=1.6, marker="o", markersize=3.8, zorder=3, label="关键微调控边")
    ax_e.set_title("渗流分析：跨社群边（仅微调控边）", fontsize=8.4, pad=6, color="#1A1A1A")
    ax_e.set_xlim(-0.04, 0.94)
    ax_e.set_ylim(-1.2, 34.5)
    ax_e.set_xticks([0, 0.2, 0.4, 0.6, 0.8])
    ax_e.set_xticklabels(["0", "0.2", "0.4", "0.6", "0.8"], fontsize=7.4)
    ax_e.set_yticks([0, 10, 20, 30])
    ax_e.set_yticklabels(["0", "10", "20", "30"], fontsize=7.4)
    ax_e.set_xlabel("移除边比例 [f]", fontsize=8.0, labelpad=3)
    ax_e.set_ylabel("移除的跨社群边数 [n]", fontsize=8.0, labelpad=3)
    ax_e.legend(loc="upper left", fontsize=6.7, frameon=False, handlelength=1.8)
    for sp in ["top", "right", "bottom", "left"]:
        ax_e.spines[sp].set_linewidth(0.8)
        ax_e.spines[sp].set_color("#333333")

    ax_ew = fig.add_axes([0.642, 0.583, 0.312, 0.022])
    ax_ew.set_xlim(0, 1)
    ax_ew.set_ylim(-0.9, 1.05)
    ax_ew.axis("off")
    _draw_tapered_wedge(ax_ew, 0.0, 0.22, 1.0, 0.68, "#9DA4AA", "#DCDFE2", "高", "按节点状态特异性降序移除", "低")

    # =========================================================
    # Panel g: 模块数量与动态调控程度（横向小提琴 + viridis 散点 + 箱线图）
    # =========================================================
    _panel_label(fig, 0.012, 0.530, "g")
    ax_g = fig.add_axes([0.068, 0.334, 0.160, 0.158])
    g_labels = ["1", "2", "3", "≥4"]
    g_params = [
        (0.08, 0.17, 1.3),
        (0.11, 0.20, 1.1),
        (0.15, 0.22, 1.0),
        (0.24, 0.24, 0.9),
    ]
    xs_grid = np.linspace(0.0, 0.85, 160)
    for idx, (loc, scale_v, alpha_skew) in enumerate(g_params):
        # 生成右偏分布模拟香农熵
        raw = rng.beta(1.25 + 0.45 * idx, 3.8 - 0.55 * idx, size=550)
        vals = np.clip(raw * 0.82, 0.0, 0.81)
        kde = gaussian_kde(vals, bw_method=0.28)
        dens = kde(xs_grid)
        dens = dens / dens.max() * 0.38
        ax_g.fill_between(xs_grid, idx - dens, idx + dens, color="#D8DCE0", alpha=0.52, edgecolor="#5E646A", lw=0.6, zorder=1)
        # 散点着色（模拟节点度 0-50）
        n_pts = 180
        px = rng.choice(vals, size=n_pts, replace=False)
        py_lim = np.interp(px, xs_grid, dens)
        py = idx + rng.uniform(-0.88, 0.88, size=n_pts) * py_lim
        deg_c = np.clip(rng.normal(12 + idx * 7.5 + px * 20, 10, size=n_pts), 0, 50)
        ax_g.scatter(px, py, c=deg_c, cmap=colors["cmap_seq"], vmin=0, vmax=50,
                     s=7.5, alpha=0.82, edgecolor="none", zorder=2, rasterized=True)
        _draw_boxplot_stats(ax_g, vals, idx, width=0.22, horizontal=True, lw=0.8, alpha=0.55)

    ax_g.set_title("模块数量与\n动态调控程度", fontsize=8.3, pad=6, color="#1A1A1A")
    ax_g.set_yticks([0, 1, 2, 3])
    ax_g.set_yticklabels(g_labels, fontsize=7.5)
    ax_g.set_ylim(-0.55, 3.55)
    ax_g.set_xlim(0.0, 0.85)
    ax_g.set_xticks([0, 0.25, 0.50, 0.75])
    ax_g.set_xticklabels(["0", "0.25", "0.50", "0.75"], fontsize=7.2)
    ax_g.set_ylabel("单元内模块数\n[结构域数, n]", fontsize=7.9, labelpad=3)
    ax_g.set_xlabel("动态调控程度\n[香农熵]", fontsize=7.9, labelpad=4)
    for sp in ["top", "right", "bottom", "left"]:
        ax_g.spines[sp].set_linewidth(0.8)
        ax_g.spines[sp].set_color("#333333")

    # g 的图例色条框
    ax_gc_box = fig.add_axes([0.048, 0.236, 0.145, 0.044])
    ax_gc_box.set_xlim(0, 1)
    ax_gc_box.set_ylim(0, 1)
    ax_gc_box.axis("off")
    ax_gc_box.add_patch(
        patches.Rectangle((0.02, 0.04), 0.96, 0.92, facecolor="#FFFFFF", edgecolor="#333333", linewidth=0.8)
    )
    ax_gc_box.text(0.50, 0.79, "交互节点数（度）", fontsize=6.9, ha="center", va="center", color="#1A1A1A")
    cax_g = fig.add_axes([0.068, 0.246, 0.105, 0.011])
    sm_g = ScalarMappable(cmap=colors["cmap_seq"], norm=Normalize(0, 50))
    sm_g.set_array([])
    cb_g = fig.colorbar(sm_g, cax=cax_g, orientation="horizontal")
    cb_g.set_ticks([0, 20, 40])
    cb_g.ax.tick_params(labelsize=6.6, length=2, pad=1)
    cb_g.outline.set_linewidth(0.5)

    # =========================================================
    # Panel h: 交互类型数量与动态调控程度（橙色小提琴 + 箱线图）
    # =========================================================
    _panel_label(fig, 0.268, 0.530, "h")
    ax_h = fig.add_axes([0.312, 0.408, 0.172, 0.088])
    h_labels = ["0", "1", "≥2"]
    ys_grid = np.linspace(0.0, 0.84, 150)
    for idx in range(3):
        raw = rng.beta(1.15 + 0.22 * idx, 3.3 - 0.35 * idx, size=500)
        vals = np.clip(raw * 0.82, 0.0, 0.81)
        kde = gaussian_kde(vals, bw_method=0.30)
        dens = kde(ys_grid)
        dens = dens / dens.max() * 0.34
        ax_h.fill_betweenx(ys_grid, idx - dens, idx + dens,
                           facecolor=colors["h_fill"], edgecolor=colors["h_edge"], alpha=0.62, lw=0.75, zorder=2)
        _draw_boxplot_stats(ax_h, vals, idx, width=0.16, horizontal=False, lw=0.75, alpha=0.92)
    ax_h.set_title("交互类型数量与\n动态调控程度", fontsize=8.2, pad=5, color="#1A1A1A")
    ax_h.set_xticks([0, 1, 2])
    ax_h.set_xticklabels(h_labels, fontsize=7.4)
    ax_h.set_xlim(-0.55, 2.55)
    ax_h.set_ylim(-0.02, 0.88)
    ax_h.set_yticks([0.0, 0.25, 0.50, 0.75])
    ax_h.set_yticklabels(["0.00", "0.25", "0.50", "0.75"], fontsize=7.2)
    ax_h.set_xlabel("交互类型数\n[A、B、C、D类, n]", fontsize=7.6, labelpad=3)
    ax_h.set_ylabel("动态调控程度\n[香农熵]", fontsize=7.6, labelpad=2)
    for sp in ["top", "right", "bottom", "left"]:
        ax_h.spines[sp].set_linewidth(0.8)
        ax_h.spines[sp].set_color("#333333")

    # =========================================================
    # Panel i: 节点类型中的调控与模块化（散点 + 标签）
    # =========================================================
    _panel_label(fig, 0.268, 0.365, "i")
    ax_i = fig.add_axes([0.312, 0.258, 0.220, 0.088])
    pts_i = [
        (0.089, 1.65, "核心汇总", (0, 8), "center"),
        (0.116, 1.48, "边界接口", (5, 5), "left"),
        (0.197, 1.57, "基础维护", (0, 8), "center"),
        (0.260, 1.82, "能量调度", (0, 8), "center"),
        (0.376, 1.88, "动力核心", (-6, -2), "right"),
        (0.418, 1.86, "输运通道", (-2, 9), "right"),
        (0.418, 2.13, "缓存接入", (-6, -2), "right"),
        (0.399, 2.27, "骨架支撑", (-6, 0), "right"),
        (0.415, 2.47, "信号传导", (-4, 8), "right"),
    ]
    xs_i = [p[0] for p in pts_i]
    ys_i = [p[1] for p in pts_i]
    ax_i.grid(True, color="#E4E7EA", lw=0.65, zorder=0)
    ax_i.scatter(xs_i, ys_i, color=colors["green"], edgecolor="#FFFFFF", lw=0.4, s=26, zorder=3)
    for xv, yv, lbl, (dx, dy), ha_a in pts_i:
        ax_i.annotate(
            lbl, (xv, yv), xytext=(dx, dy), textcoords="offset points",
            fontsize=6.55, ha=ha_a, va="center", color="#1A1A1A", zorder=4
        )
    ax_i.text(0.092, 2.63, "$R = 0.85,\\ P = 0.0034$", fontsize=7.2, va="top", ha="left", color="#1A1A1A")
    ax_i.set_title("节点类型中的调控与模块化", fontsize=8.2, pad=5, color="#1A1A1A")
    ax_i.set_xlim(0.072, 0.448)
    ax_i.set_ylim(1.42, 2.71)
    ax_i.set_xticks([0.1, 0.2, 0.3, 0.4])
    ax_i.set_xticklabels(["0.1", "0.2", "0.3", "0.4"], fontsize=7.2)
    ax_i.set_yticks([1.5, 2.0, 2.5])
    ax_i.set_yticklabels(["1.5", "2.0", "2.5"], fontsize=7.2)
    ax_i.set_xlabel("存在调控事件的节点比例", fontsize=7.6, labelpad=3)
    ax_i.set_ylabel("唯一结构域数 [n]", fontsize=7.6, labelpad=3)
    for sp in ["top", "right", "bottom", "left"]:
        ax_i.spines[sp].set_linewidth(0.8)
        ax_i.spines[sp].set_color("#333333")

    # =========================================================
    # Panel f: ΔS 预测因子气泡图（OLS）
    # =========================================================
    _panel_label(fig, 0.515, 0.548, "f")
    ax_f = fig.add_axes([0.652, 0.390, 0.268, 0.145])
    predictors = [
        ("节点特征长度", 0.96, -4.6, 200),
        ("所属社群", 1.08, -3.4, 48),
        ("调控活性强度", 1.72, 2.4, 300),
        ("复合体成员数", 1.98, 2.8, 210),
        ("无序区占比", 2.68, -4.0, 175),
        ("关联功能通路数", 4.65, 4.1, 130),
        ("结构域交互类型数 (n)", 5.15, 3.6, 170),
        ("唯一结构域数 (n)", 5.62, 3.8, 175),
        ("状态修饰数", 6.55, 4.4, 135),
        ("共享邻居数", 23.6, 5.2, 165),
    ]
    ax_f.axvline(1.301, ls="--", color="#7F858A", lw=0.95, zorder=1)
    y_pos = np.arange(len(predictors))
    xs_f = [p[1] for p in predictors]
    beta_f = [p[2] for p in predictors]
    sz_f = [p[3] for p in predictors]
    ax_f.scatter(
        xs_f, y_pos, s=sz_f, c=beta_f, cmap=colors["cmap_div"], vmin=-6.2, vmax=6.2,
        edgecolor="#1F1F1F", linewidth=0.75, zorder=3
    )
    ax_f.set_yticks(y_pos)
    ax_f.set_yticklabels([p[0] for p in predictors], fontsize=7.2)
    ax_f.set_xlim(-0.3, 25.0)
    ax_f.set_ylim(-0.7, len(predictors) - 0.3)
    ax_f.set_xticks([0, 5, 10, 15, 20])
    ax_f.set_xticklabels(["0", "5", "10", "15", "20"], fontsize=7.3)
    ax_f.set_xlabel("$-\\log_{10}$($P$ 值)", fontsize=8.0, labelpad=3)
    ax_f.set_title("$\\Delta S$ 预测因子（普通最小二乘法）", fontsize=8.5, pad=6, color="#1A1A1A")
    # 气泡图例框
    ax_f.text(
        18.1, -0.35, "气泡\n大小 = $\\log_{10}|\\beta|$\n颜色 = $\\beta$ 方向",
        fontsize=6.5, ha="left", va="bottom", color="#1A1A1A", linespacing=1.22,
        bbox=dict(boxstyle="square,pad=0.35", facecolor="#FFFFFF", edgecolor="#333333", lw=0.75)
    )
    for sp in ["top", "right", "bottom", "left"]:
        ax_f.spines[sp].set_linewidth(0.8)
        ax_f.spines[sp].set_color("#333333")

    cax_f = fig.add_axes([0.929, 0.390, 0.014, 0.145])
    sm_f = ScalarMappable(cmap=colors["cmap_div"], norm=Normalize(-6.2, 6.2))
    sm_f.set_array([])
    cb_f = fig.colorbar(sm_f, cax=cax_f)
    cb_f.set_ticks([-4, 0, 4])
    cb_f.ax.tick_params(labelsize=7.0, length=2)
    cb_f.set_label("带符号 $\\log_{10}(|\\beta|)$", fontsize=7.4, labelpad=2)
    cb_f.outline.set_linewidth(0.7)

    # =========================================================
    # Panel j: 分布位置数量与动态调控程度（灰色小提琴 + 箱线图）
    # =========================================================
    _panel_label(fig, 0.562, 0.352, "j")
    ax_j = fig.add_axes([0.625, 0.258, 0.330, 0.078])
    j_labels = ["1", "2", "3", "≥4"]
    for idx in range(4):
        raw = rng.beta(1.05 + 0.14 * idx, 3.2 - 0.18 * idx, size=550)
        vals = np.clip(raw * 0.82, 0.0, 0.81)
        kde = gaussian_kde(vals, bw_method=0.30)
        dens = kde(ys_grid)
        dens = dens / dens.max() * 0.34
        ax_j.fill_betweenx(ys_grid, idx - dens, idx + dens,
                           facecolor=colors["j_fill"], edgecolor=colors["j_edge"], alpha=0.80, lw=0.75, zorder=2)
        _draw_boxplot_stats(ax_j, vals, idx, width=0.14, horizontal=False, lw=0.7, alpha=0.90)
    ax_j.set_title("分布位置数量与动态调控程度", fontsize=8.3, pad=5, color="#1A1A1A")
    ax_j.set_xticks([0, 1, 2, 3])
    ax_j.set_xticklabels(j_labels, fontsize=7.4)
    ax_j.set_xlim(-0.55, 3.55)
    ax_j.set_ylim(-0.02, 0.86)
    ax_j.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax_j.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8"], fontsize=7.2)
    ax_j.set_xlabel("多域分布位置数量 [n]", fontsize=7.9, labelpad=3)
    ax_j.set_ylabel("动态调控程度\n[香农熵]", fontsize=7.6, labelpad=3)
    for sp in ["top", "right", "bottom", "left"]:
        ax_j.spines[sp].set_linewidth(0.8)
        ax_j.spines[sp].set_color("#333333")

    # =========================================================
    # Panel k: 分布多样性与动态调控程度（四分位深蓝小提琴）
    # =========================================================
    _panel_label(fig, 0.012, 0.214, "k")
    ax_k = fig.add_axes([0.068, 0.056, 0.252, 0.112])
    y_k_grid = np.linspace(-1.42, 1.55, 200)
    # 模拟多峰分布熵 z 分数（Q1–Q4 逐步上移）
    k_comps = [
        [(-1.28, 0.18, 0.22), (0.0, 0.24, 0.56), (1.05, 0.24, 0.22)],
        [(-1.24, 0.18, 0.20), (0.02, 0.25, 0.46), (1.02, 0.28, 0.34)],
        [(-1.20, 0.18, 0.18), (0.05, 0.26, 0.40), (1.04, 0.29, 0.42)],
        [(-1.12, 0.18, 0.12), (0.08, 0.24, 0.24), (0.95, 0.26, 0.64)],
    ]
    ax_k.axhline(0.0, ls="--", color="#E22A2A", lw=1.05, zorder=1)
    for idx, comps in enumerate(k_comps):
        vals = []
        for mu, sd, w in comps:
            vals.append(rng.normal(mu, sd, size=int(600 * w)))
        vals = np.clip(np.concatenate(vals), -1.38, 1.52)
        kde = gaussian_kde(vals, bw_method=0.25)
        dens = kde(y_k_grid)
        dens = dens / dens.max() * 0.38
        ax_k.fill_betweenx(y_k_grid, idx - dens, idx + dens,
                           facecolor=colors["k_fill"], edgecolor=colors["k_edge"], lw=0.75, alpha=0.95, zorder=2)
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        for qv, lstyle in [(q1, "--"), (med, "-"), (q3, "--")]:
            dw = np.interp(qv, y_k_grid, dens)
            ax_k.plot([idx - dw, idx + dw], [qv, qv], color="#18222B", ls=lstyle, lw=0.85, zorder=3)
    ax_k.set_title("分布多样性与动态调控程度\nKruskal-Wallis $H = 78.8,\\ P = 5.54\\times 10^{-17}$",
                   fontsize=8.0, pad=5, color="#1A1A1A", linespacing=1.22)
    ax_k.set_xticks([0, 1, 2, 3])
    ax_k.set_xticklabels(["Q1", "Q2", "Q3", "Q4"], fontsize=7.5)
    ax_k.set_xlim(-0.55, 3.55)
    ax_k.set_ylim(-1.45, 1.62)
    ax_k.set_yticks([-1.0, 0.0, 1.0])
    ax_k.set_yticklabels(["-1.0", "0", "1.0"], fontsize=7.3)
    ax_k.set_xlabel("动态调控程度\n[香农熵，四分位]", fontsize=7.8, labelpad=3)
    ax_k.set_ylabel("节点分布多样性\n[分布熵，z]", fontsize=7.8, labelpad=3)
    for sp in ["top", "right", "bottom", "left"]:
        ax_k.spines[sp].set_linewidth(0.8)
        ax_k.spines[sp].set_color("#333333")

    # =========================================================
    # Panel l: 分布多样性与动态调控程度（按模块化分组回归线）
    # =========================================================
    _panel_label(fig, 0.344, 0.214, "l")
    ax_l = fig.add_axes([0.402, 0.056, 0.212, 0.112])
    xl = np.linspace(0.0, 0.315, 60)
    y_lo = -0.24 + 0.92 * xl
    ci_lo_l = 0.12 + 0.65 * xl
    y_hi = -0.02 + 2.38 * xl
    ci_hi_l = 0.10 + 0.50 * xl
    ax_l.fill_between(xl, y_lo - ci_lo_l, y_lo + ci_lo_l, color=colors["blue_band"], alpha=0.45, lw=0, zorder=1)
    ax_l.fill_between(xl, y_hi - ci_hi_l, y_hi + ci_hi_l, color=colors["orange_band"], alpha=0.45, lw=0, zorder=1)
    ax_l.plot(xl, y_lo, color=colors["blue"], lw=1.8, zorder=2, label="低模块化节点")
    ax_l.plot(xl, y_hi, color=colors["orange"], lw=1.8, zorder=3, label="高模块化节点")
    ax_l.set_title("分布多样性与动态调控程度\n按节点模块化程度分组", fontsize=8.0, pad=5, color="#1A1A1A", linespacing=1.22)
    ax_l.set_xlim(-0.015, 0.33)
    ax_l.set_ylim(-0.42, 1.02)
    ax_l.set_xticks([0.0, 0.1, 0.2, 0.3])
    ax_l.set_xticklabels(["0", "0.1", "0.2", "0.3"], fontsize=7.3)
    ax_l.set_yticks([-0.4, 0.0, 0.4, 0.8])
    ax_l.set_yticklabels(["-0.4", "0", "0.4", "0.8"], fontsize=7.3)
    ax_l.set_xlabel("动态调控程度\n[香农熵]", fontsize=7.8, labelpad=3)
    ax_l.set_ylabel("节点分布多样性\n[分布熵，z]", fontsize=7.8, labelpad=3)
    ax_l.legend(loc="upper left", fontsize=6.9, frameon=False, handlelength=1.6)
    for sp in ["top", "right", "bottom", "left"]:
        ax_l.spines[sp].set_linewidth(0.8)
        ax_l.spines[sp].set_color("#333333")

    # =========================================================
    # Panel m: 分布多样性与跨社群交互
    # =========================================================
    _panel_label(fig, 0.635, 0.214, "m")
    ax_m = fig.add_axes([0.692, 0.056, 0.194, 0.112])
    qm = np.arange(4)
    y_true = np.array([0.217, 0.158, 0.198, 0.097])
    y_false = np.array([0.100, 0.068, 0.090, 0.041])
    ax_m.plot(qm, y_true, color=colors["green"], lw=1.4, marker="s", markersize=4.6, zorder=3, label="是")
    ax_m.plot(qm, y_false, color=colors["blue"], lw=1.4, marker="o", markersize=4.6, zorder=2, label="否")
    ax_m.set_title("分布多样性与跨社群交互\n对比含/不含微调控事件的节点", fontsize=8.0, pad=5, color="#1A1A1A", linespacing=1.22)
    ax_m.set_xticks(qm)
    ax_m.set_xticklabels(["Q1", "Q2", "Q3", "Q4"], fontsize=7.4)
    ax_m.set_xlim(-0.22, 3.22)
    ax_m.set_ylim(0.025, 0.242)
    ax_m.set_yticks([0.05, 0.10, 0.15, 0.20])
    ax_m.set_yticklabels(["0.05", "0.10", "0.15", "0.20"], fontsize=7.3)
    ax_m.set_xlabel("节点分布多样性\n[分布熵，四分位]", fontsize=7.8, labelpad=3)
    ax_m.set_ylabel("跨社群交互边数", fontsize=7.8, labelpad=3)
    leg_m = ax_m.legend(
        title="含微调控事件\n的节点",
        loc="center left", bbox_to_anchor=(1.03, 0.45),
        fontsize=6.9, title_fontsize=6.8, frameon=True,
        edgecolor="#333333", facecolor="#FFFFFF", handlelength=1.6, borderpad=0.55
    )
    leg_m.get_frame().set_linewidth(0.8)
    for sp in ["top", "right", "bottom", "left"]:
        ax_m.spines[sp].set_linewidth(0.8)
        ax_m.spines[sp].set_color("#333333")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
