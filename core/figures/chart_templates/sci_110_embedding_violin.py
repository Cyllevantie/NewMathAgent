# -*- coding: utf-8 -*-
"""1:1 复刻 Nature Fig.1 风格的复合面板图：
多阶段系统演化流形轨迹、分组小提琴统计与核密度分布复合面板 (d00110)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from scipy.stats import gaussian_kde
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Arc, Polygon
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

# 兼容导入 NewMathAgent 调色板工具
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

# 中文字体与学术排版规范
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.size"] = 7.5


def resolve_colors():
    """默认 100% 忠实 Nature 原图灰绿/橄榄/暖灰/靛紫/四阶段色系；支持实时换色。"""
    has_env_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if has_env_pal:
        p = list(get_palette("auto"))
        while len(p) < 8:
            p.extend(p)
        c_primary = p[0]
        c_secondary = p[1]
        c_inter = p[2]
        c_stage = [p[0], p[1], p[2], p[3]]
        c_accent = p[4]
        c_iso = p[5]
        c_pre = "#8E978F"
    else:
        c_primary = "#556834"     # 深橄榄绿（主模态）
        c_secondary = "#B1BE78"   # 灰黄绿（次模态）
        c_inter = "#4B3F9E"       # 靛蓝紫（过渡模态）
        c_pre = "#8E978F"         # 暖灰绿（前驱态）
        c_stage = [
            "#15A683",  # T1: 6 h (青绿)
            "#C97BA6",  # T2: 24 h (粉紫)
            "#E0A037",  # T3: 36 h (琥珀黄)
            "#1A7AB4",  # T4: 48 h (海蓝)
        ]
        c_accent = "#3D4CD6"      # 钴蓝（特征高亮）
        c_iso = "#9A2730"         # 深绯红（孤立簇）

    cmap_env = os.environ.get("NMA_FIG_CMAP")
    if cmap_env:
        cmap_expr = plt.get_cmap(cmap_env)
    else:
        cmap_expr = LinearSegmentedColormap.from_list(
            "nma_expr", ["#D9DCDA", "#B5BCE8", "#5C68E0", c_accent]
        )

    return {
        "primary": c_primary,
        "secondary": c_secondary,
        "inter": c_inter,
        "pre": c_pre,
        "stage": c_stage,
        "accent": c_accent,
        "iso": c_iso,
        "bg_gray": "#EEF0EF",
        "mid_gray": "#D3D6D4",
        "dark_gray": "#3D403B",
        "light_gray": "#C2C6C1",
        "cmap_expr": cmap_expr,
    }


def _walk_filament(rng: np.random.Generator, x0: float, y0: float, theta0: float, n_steps: int, step_len: float, turn_std: float):
    """平滑曲率随机游走生成有机弯曲的神经/系统演化细丝。"""
    xs = np.empty(n_steps)
    ys = np.empty(n_steps)
    xs[0], ys[0] = x0, y0
    th = theta0
    bias = rng.normal(0, turn_std * 0.45)
    for i in range(1, n_steps):
        th += bias + rng.normal(0, turn_std)
        # 温和软约束避免飞出圆域
        rad = np.hypot(xs[i - 1], ys[i - 1])
        if rad > 0.78:
            th += 0.14 * np.sin(np.arctan2(-ys[i - 1], -xs[i - 1]) - th)
        xs[i] = xs[i - 1] + step_len * np.cos(th)
        ys[i] = ys[i - 1] + step_len * np.sin(th)
    return xs, ys, th


def make_collapsed_manifold(rng: np.random.Generator):
    """生成高保真 Nature 风格有机弯曲树状分支流形 + 底部离散主模态星团。"""
    # 1. 中央顶部主干 Stem（柔和微弯竖柱）
    t_stem = np.linspace(0, 1, 950)
    x_stem = 0.09 + 0.04 * np.sin(t_stem * 2.8) + rng.normal(0, 0.022 * (1 - 0.55 * t_stem), len(t_stem))
    y_stem = 0.24 + 0.58 * t_stem + rng.normal(0, 0.013, len(t_stem))
    # 主干偏向青绿/浅灰混合
    s_stem = rng.choice([0, 1, 2, 3], size=len(t_stem), p=[0.62, 0.14, 0.12, 0.12])
    cat_stem = np.full(len(t_stem), 3)

    # 2. 有机弯曲主丝 + 二级分叉细丝（留白通透，避免“蒲公英辐射状”）
    sec_xs, sec_ys, sec_st, sec_cat = [], [], [], []
    base_angles = [
        -2.75, -2.55, -2.35, -2.18, 2.95, 2.70, 2.48, 2.25, 2.02, 1.80,
        1.52, 1.25, 0.96, 0.72, 0.48, 0.24, 0.02, -0.22, -0.45, -0.68,
        -0.95, -2.90, 2.82, 2.36, 1.90, 1.38, 0.84, 0.36, -0.10, -0.56,
        2.12, 1.08
    ]
    for k, ang in enumerate(base_angles):
        # 沿主干底部到中部错开起点，让分支更自然
        bx = 0.06 + rng.uniform(-0.18, 0.18)
        by = 0.16 + rng.uniform(-0.08, 0.28)
        n_steps = rng.integers(140, 260)
        fx, fy, fth = _walk_filament(rng, bx, by, ang + rng.normal(0, 0.12), n_steps, step_len=0.0056, turn_std=0.115)
        fx += rng.normal(0, 0.0065, n_steps)
        fy += rng.normal(0, 0.0065, n_steps)
        # 阶段分布：主体偏青绿(0)与海蓝(3)，零星夹杂粉紫(1)/琥珀(2)
        st_f = rng.choice([0, 1, 2, 3], size=n_steps, p=[0.52, 0.15, 0.14, 0.19])
        u = np.linspace(0, 1, n_steps)
        cat_f = np.where((u > 0.84) & (k % 3 == 0), 2, 1)
        sec_xs.append(fx); sec_ys.append(fy); sec_st.append(st_f); sec_cat.append(cat_f)

        # 约 55% 概率分出一条更短的二级弯枝
        if k % 2 == 0:
            bi = rng.integers(int(n_steps * 0.35), int(n_steps * 0.72))
            b_steps = rng.integers(75, 130)
            b_ang = np.arctan2(fy[bi] - fy[bi - 1], fx[bi] - fx[bi - 1]) + rng.choice([-1, 1]) * rng.uniform(0.35, 0.85)
            bx2, by2, _ = _walk_filament(rng, fx[bi], fy[bi], b_ang, b_steps, step_len=0.0048, turn_std=0.12)
            bx2 += rng.normal(0, 0.0055, b_steps)
            by2 += rng.normal(0, 0.0055, b_steps)
            st_b = rng.choice([0, 1, 2, 3], size=b_steps, p=[0.48, 0.17, 0.15, 0.20])
            cat_b = np.where((np.linspace(0, 1, b_steps) > 0.78) & (k % 4 == 0), 2, 1)
            sec_xs.append(bx2); sec_ys.append(by2); sec_st.append(st_b); sec_cat.append(cat_b)

    x_sec = np.concatenate(sec_xs)
    y_sec = np.concatenate(sec_ys)
    s_sec = np.concatenate(sec_st)
    cat_sec = np.concatenate(sec_cat)

    # 3. 底部主模态稠密核心星团 + 离散小簇
    pri_xs, pri_ys, pri_st = [], [], []
    # 核心主星团（略偏左下）
    n_hub = 1450
    r_hub = np.abs(rng.normal(0, 0.088, n_hub))
    a_hub = rng.uniform(0, 2 * np.pi, n_hub)
    pri_xs.append(-0.18 + r_hub * np.cos(a_hub) * 1.08)
    pri_ys.append(-0.28 + r_hub * np.sin(a_hub) * 0.86)
    pri_st.append(rng.choice([0, 1, 2, 3], size=n_hub, p=[0.50, 0.16, 0.18, 0.16]))

    # 底部密集小簇（模拟原图的碎片化聚类群）
    for _ in range(38):
        cx = rng.normal(0.02, 0.34)
        cy = rng.uniform(-0.84, -0.22)
        n_c = rng.integers(55, 190)
        sx = rng.uniform(0.015, 0.048)
        sy = rng.uniform(0.014, 0.045)
        pri_xs.append(cx + rng.normal(0, sx, n_c))
        pri_ys.append(cy + rng.normal(0, sy, n_c))
        dom = rng.choice([0, 1, 2, 3], p=[0.52, 0.15, 0.15, 0.18])
        probs = np.full(4, 0.10)
        probs[dom] = 0.70
        pri_st.append(rng.choice([0, 1, 2, 3], size=n_c, p=probs))

    x_pri = np.concatenate(pri_xs)
    y_pri = np.concatenate(pri_ys)
    s_pri = np.concatenate(pri_st)
    cat_pri = np.zeros(len(x_pri), dtype=int)

    X = np.concatenate([x_pri, x_sec, x_stem])
    Y = np.concatenate([y_pri, y_sec, y_stem])
    S = np.concatenate([s_pri, s_sec, s_stem])
    C = np.concatenate([cat_pri, cat_sec, cat_stem])
    return X, Y, S, C


def make_unregressed_ribbons(rng: np.random.Generator):
    """生成 panel b-left 的高密度未回归流形：88 条四色并行弯弧 + 中心混合星团。"""
    xs, ys, st_idx = [], [], []
    # 铺满左半至中上区域的弯弧彩虹带
    for k in range(86):
        rad = np.sqrt(rng.uniform(0.06, 1.0)) * 0.94
        ang = rng.uniform(0.0, 2 * np.pi)
        cx = rad * np.cos(ang) * 0.96 - 0.16
        cy = rad * np.sin(ang) * 0.92 + 0.04
        # 避开极右上角以模拟原图留白轮廓
        if cx > 0.56 and cy > 0.25:
            cx -= 0.72
        arc_len = rng.uniform(0.14, 0.30)
        base_rot = rng.uniform(0, 2 * np.pi)
        curvature = rng.uniform(0.9, 2.3) * (1 if rng.random() > 0.5 else -1)
        n_per = rng.integers(24, 48)
        u = np.linspace(-1, 1, n_per)
        lx = u * arc_len * 0.5
        ly = curvature * (arc_len * 0.26) * (1 - u ** 2)
        ca, sa = np.cos(base_rot), np.sin(base_rot)
        for s in range(4):
            off = (s - 1.5) * 0.015
            px = cx + (lx * ca - (ly + off) * sa) + rng.normal(0, 0.004, n_per)
            py = cy + (lx * sa + (ly + off) * ca) + rng.normal(0, 0.004, n_per)
            xs.append(px)
            ys.append(py)
            st_idx.append(np.full(n_per, s, dtype=int))

    # 右下方稠密主模态星团
    n_core = 2600
    r_c = np.abs(rng.normal(0, 0.155, n_core))
    a_c = rng.uniform(0, 2 * np.pi, n_core)
    xs.append(0.24 + r_c * np.cos(a_c) * 1.05)
    ys.append(-0.18 + r_c * np.sin(a_c) * 0.95)
    st_idx.append(rng.choice([0, 1, 2, 3], size=n_core, p=[0.46, 0.20, 0.17, 0.17]))

    # 上方紧邻的混合小团
    n_c2 = 750
    xs.append(0.10 + rng.normal(0, 0.068, n_c2))
    ys.append(0.06 + rng.normal(0, 0.056, n_c2))
    st_idx.append(rng.choice([0, 1, 2, 3], size=n_c2, p=[0.18, 0.24, 0.36, 0.22]))

    return np.concatenate(xs), np.concatenate(ys), np.concatenate(st_idx)


def draw_mini_umap_axes(ax, x0=0.04, y0=0.02, L=0.15, lw=0.85):
    ax.plot([x0, x0 + L], [y0, y0], transform=ax.transAxes, color="#262925", lw=lw, clip_on=False)
    ax.plot([x0, x0], [y0, y0 + L], transform=ax.transAxes, color="#262925", lw=lw, clip_on=False)
    ax.text(x0 + L * 0.5, y0 - 0.025, "UMAP1", transform=ax.transAxes, ha="center", va="top", fontsize=6.4, color="#262925")
    ax.text(x0 - 0.025, y0 + L * 0.5, "UMAP2", transform=ax.transAxes, ha="right", va="center", rotation=90, fontsize=6.4, color="#262925")


def draw_panel_a(fig, pal):
    ax = fig.add_axes([0.015, 0.70, 0.175, 0.275])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")

    ax.add_patch(patches.Rectangle((3.65, 5.1), 2.7, 3.6, facecolor=pal["bg_gray"], edgecolor="none", zorder=0))
    funnel = Polygon([[2.0, 5.1], [8.0, 5.1], [5.0, 1.3]], closed=True, facecolor="#E1E4E2", edgecolor="none", zorder=0)
    ax.add_patch(funnel)

    stages = [
        (8.65, "初始态"),
        (6.75, "演化态"),
        (4.55, "过渡态"),
        (1.00, "稳态"),
    ]
    for y_bot, label in stages:
        box = FancyBboxPatch(
            (3.05, y_bot), 3.9, 0.88,
            boxstyle="round,pad=0.05,rounding_size=0.22",
            facecolor="#FFFFFF", edgecolor="#232622", linewidth=1.05, zorder=3
        )
        ax.add_patch(box)
        ax.text(5.0, y_bot + 0.44, label, ha="center", va="center", fontsize=8.0, fontweight="bold", color="#1A1D19", zorder=4)

    ax.text(5.0, 8.12, "1 周期", ha="center", va="center", fontsize=7.0, color="#333632")
    ax.text(5.0, 6.08, "4 周期", ha="center", va="center", fontsize=7.0, color="#333632")
    ax.text(5.0, 3.22, "5 周期", ha="center", va="center", fontsize=7.0, color="#333632")

    ax.text(2.75, 7.80, "基础模态\n演化阶段", ha="right", va="center", fontsize=6.6, color="#2D302C", linespacing=1.25)
    ax.text(2.75, 6.10, "次级模态\n扩张阶段", ha="right", va="center", fontsize=6.6, color="#2D302C", linespacing=1.25)
    ax.text(2.75, 3.45, "终态网络\n拓扑重构", ha="right", va="center", fontsize=6.6, color="#2D302C", linespacing=1.25)

    tick_x = 7.35
    ax.plot([tick_x, tick_x], [2.4, 5.1], color="#232622", lw=0.95)
    for yt, lbl in [(4.85, "6 h"), (4.05, "24 h"), (3.25, "36 h"), (2.45, "48 h")]:
        ax.annotate(
            "", xy=(tick_x, yt), xytext=(tick_x + 0.85, yt),
            arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.2", color="#1A1D19", lw=0.9)
        )
        ax.text(tick_x + 0.98, yt, lbl, ha="left", va="center", fontsize=6.6, color="#1A1D19")

    ax.text(9.65, 3.72, "状态采样窗口", ha="center", va="center", rotation=90, fontsize=6.8, color="#232622")
    fig.text(0.012, 0.978, "a", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111310")


def draw_panel_b(fig, pal, rng):
    fig.text(0.205, 0.978, "b", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111310")
    st_cols = pal["stage"]
    stage_labels = ["6 h 采样", "24 h 采样", "36 h 采样", "48 h 采样"]

    # ---- b-left: 高密度未回归流形 ----
    ax_bl = fig.add_axes([0.212, 0.705, 0.238, 0.265])
    xr, yr, sr = make_unregressed_ribbons(rng)
    for s in range(4):
        m = sr == s
        ax_bl.scatter(xr[m], yr[m], s=0.62, c=st_cols[s], alpha=0.68, edgecolors="none", rasterized=True)
    ax_bl.set_xlim(-1.18, 0.88)
    ax_bl.set_ylim(-0.98, 1.08)
    ax_bl.axis("off")

    handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=st_cols[s], markersize=4.6, label=stage_labels[s]) for s in range(4)]
    ax_bl.legend(handles=handles, loc="upper left", bbox_to_anchor=(-0.03, 1.03), frameon=False, fontsize=6.1, handletextpad=0.14, labelspacing=0.22)
    draw_mini_umap_axes(ax_bl, x0=0.04, y0=0.02, L=0.15)

    # 框出子区域 i 与 ii
    ax_bl.add_patch(patches.Rectangle((-0.90, 0.56), 0.34, 0.30, fill=False, edgecolor="#1F221F", lw=0.75))
    ax_bl.text(-0.54, 0.83, "i", fontsize=6.8, fontweight="bold", color="#111310")
    ax_bl.add_patch(patches.Rectangle((0.64, 0.14), 0.11, 0.11, fill=False, edgecolor="#1F221F", lw=0.75))
    ax_bl.text(0.77, 0.20, "ii", fontsize=6.8, fontweight="bold", color="#111310")

    # 中间放大框 i
    ax_bi = fig.add_axes([0.464, 0.844, 0.108, 0.122])
    u = np.linspace(-1, 1, 90)
    lx = u * 0.48
    ly = 0.24 * (1 - u ** 2)
    for s in range(4):
        off = (s - 1.5) * 0.036
        ax_bi.scatter(lx, ly + off + 0.36, s=1.5, c=st_cols[s], alpha=0.82, edgecolors="none")
    vals = np.linspace(0.1, 1.0, 90)
    for s in range(4):
        off = (s - 1.5) * 0.030
        ax_bi.scatter(lx, ly + off - 0.30, s=1.5, c=vals + 0.14 * (s / 3), cmap=pal["cmap_expr"], vmin=0, vmax=1.1, alpha=0.88, edgecolors="none")
    ax_bi.annotate("", xy=(0.45, 0.24), xytext=(-0.02, -0.02), arrowprops=dict(arrowstyle="->", color="#1A1D19", lw=0.82))
    ax_bi.text(0.08, 0.14, "演化方向", fontsize=5.5, rotation=28, ha="center", va="center", color="#1A1D19")
    ax_bi.text(0.12, -0.56, r"指标 $\phi$", fontsize=5.8, ha="center", color="#232622")
    ax_bi.text(-0.56, -0.56, "i", fontsize=6.6, fontweight="bold", color="#111310")
    ax_bi.set_xlim(-0.62, 0.62); ax_bi.set_ylim(-0.68, 0.68)
    ax_bi.set_xticks([]); ax_bi.set_yticks([])
    for sp in ax_bi.spines.values():
        sp.set_linewidth(0.75); sp.set_color("#232622")

    # 中间放大框 ii
    ax_bii = fig.add_axes([0.464, 0.706, 0.108, 0.095])
    u2 = np.linspace(-0.35, 0.35, 42)
    for s in range(4):
        cx = -0.26 + s * 0.08
        cy = 0.26 - s * 0.16
        ax_bii.scatter(cx + u2 * 0.18 + rng.normal(0, 0.012, len(u2)), cy - u2 * 0.45 + rng.normal(0, 0.012, len(u2)), s=2.1, c=st_cols[s], edgecolors="none")
    for s in range(4):
        cx = 0.20 + s * 0.08
        cy = 0.22 - s * 0.14
        ax_bii.scatter(cx + u2 * 0.18 + rng.normal(0, 0.012, len(u2)), cy - u2 * 0.45 + rng.normal(0, 0.012, len(u2)), s=2.1, c=np.full(len(u2), 0.2 + s * 0.25), cmap=pal["cmap_expr"], vmin=0, vmax=1, edgecolors="none")
    ax_bii.annotate("", xy=(-0.03, -0.32), xytext=(-0.38, 0.20), arrowprops=dict(arrowstyle="->", color="#1A1D19", lw=0.82))
    ax_bii.text(-0.32, -0.14, "演化方向", fontsize=5.4, rotation=-55, ha="center", va="center", color="#1A1D19")
    ax_bii.text(0.32, 0.28, r"指标 $\phi$", fontsize=5.6, ha="center", color="#232622")
    ax_bii.text(-0.56, -0.44, "ii", fontsize=6.6, fontweight="bold", color="#111310")
    ax_bii.set_xlim(-0.62, 0.62); ax_bii.set_ylim(-0.55, 0.48)
    ax_bii.set_xticks([]); ax_bii.set_yticks([])
    for sp in ax_bii.spines.values():
        sp.set_linewidth(0.75); sp.set_color("#232622")

    # 中间回归转换箭头胶囊
    ax_mid = fig.add_axes([0.520, 0.768, 0.130, 0.056])
    ax_mid.set_xlim(0, 10); ax_mid.set_ylim(0, 5); ax_mid.axis("off")
    pill = FancyBboxPatch(
        (0.4, 0.75), 8.2, 3.5,
        boxstyle="round,pad=0.05,rounding_size=1.3",
        facecolor="#FFFFFF", edgecolor="#202320", linewidth=1.05, zorder=2
    )
    ax_mid.add_patch(pill)
    ax_mid.annotate("", xy=(9.55, 2.5), xytext=(8.55, 2.5), arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28", color="#202320", lw=1.05))
    ax_mid.text(4.5, 2.5, "消除阶段\n方差效应", ha="center", va="center", fontsize=6.3, fontweight="bold", color="#1A1D19", linespacing=1.18, zorder=3)

    # ---- b-right: 有机弯曲分支收敛流形 ----
    Xc, Yc, Sc, Cc = make_collapsed_manifold(rng)
    ax_br = fig.add_axes([0.652, 0.705, 0.246, 0.265])
    for s in range(4):
        m = Sc == s
        ax_br.scatter(Xc[m], Yc[m], s=0.60, c=st_cols[s], alpha=0.65, edgecolors="none", rasterized=True)
    ax_br.set_xlim(-1.02, 1.02)
    ax_br.set_ylim(-0.98, 1.04)
    ax_br.axis("off")

    stem_theta = np.linspace(0, 2 * np.pi, 100)
    sx_e = 0.09 + 0.11 * np.cos(stem_theta) + 0.04 * np.sin(stem_theta)
    sy_e = 0.56 + 0.28 * np.sin(stem_theta)
    ax_br.plot(sx_e, sy_e, ls="--", lw=0.85, color="#1F221F")
    ax_br.text(0.14, 0.89, "主干 (Stem)", ha="center", va="bottom", fontsize=6.4, color="#1F221F")

    ax_br.add_patch(patches.Rectangle((-0.34, 0.52), 0.25, 0.24, fill=False, edgecolor="#1F221F", lw=0.75))
    ax_br.text(-0.37, 0.72, "i", ha="right", fontsize=6.8, fontweight="bold", color="#111310")
    ax_br.add_patch(patches.Rectangle((-0.72, -0.52), 0.12, 0.12, fill=False, edgecolor="#1F221F", lw=0.75))
    ax_br.text(-0.75, -0.46, "ii", ha="right", fontsize=6.8, fontweight="bold", color="#111310")

    ax_br.legend(handles=handles, loc="upper left", bbox_to_anchor=(-0.03, 1.03), frameon=False, fontsize=6.1, handletextpad=0.14, labelspacing=0.22)
    draw_mini_umap_axes(ax_br, x0=0.04, y0=0.02, L=0.15)

    # 右侧放大框 i
    ax_ri = fig.add_axes([0.904, 0.856, 0.086, 0.102])
    tt = np.linspace(0, 1.88 * np.pi, 180)
    rx = np.cos(tt) * 0.44 + 0.15 * np.cos(2 * tt) + rng.normal(0, 0.015, len(tt))
    ry = np.sin(tt) * 0.34 + 0.18 * np.sin(tt) + rng.normal(0, 0.015, len(tt))
    st_r = rng.choice([0, 1, 2, 3], size=len(tt), p=[0.52, 0.15, 0.14, 0.19])
    for s in range(4):
        m = st_r == s
        ax_ri.scatter(rx[m], ry[m], s=2.1, c=st_cols[s], alpha=0.82, edgecolors="none")
    ax_ri.text(-0.62, -0.56, "i", fontsize=6.6, fontweight="bold", color="#111310")
    ax_ri.set_xlim(-0.72, 0.72); ax_ri.set_ylim(-0.68, 0.68)
    ax_ri.set_xticks([]); ax_ri.set_yticks([])
    for sp in ax_ri.spines.values():
        sp.set_linewidth(0.75); sp.set_color("#232622")

    # 右侧放大框 ii
    ax_rii = fig.add_axes([0.904, 0.710, 0.086, 0.095])
    cx2 = rng.normal(0, 0.18, 120)
    cy2 = rng.normal(0, 0.18, 120)
    cs2 = rng.integers(0, 4, 120)
    for s in range(4):
        m = cs2 == s
        ax_rii.scatter(cx2[m], cy2[m], s=3.2, c=st_cols[s], alpha=0.85, edgecolors="none")
    ax_rii.text(-0.60, -0.56, "ii", fontsize=6.6, fontweight="bold", color="#111310")
    ax_rii.set_xlim(-0.70, 0.70); ax_rii.set_ylim(-0.68, 0.68)
    ax_rii.set_xticks([]); ax_rii.set_yticks([])
    for sp in ax_rii.spines.values():
        sp.set_linewidth(0.75); sp.set_color("#232622")

    return Xc, Yc, Sc, Cc


def draw_panel_c(fig, pal, Xc, Yc, Sc, Cc):
    fig.text(0.012, 0.678, "c", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111310")
    st_cols = pal["stage"]
    stage_labels = ["6 h 采样", "24 h 采样", "36 h 采样", "48 h 采样"]

    # 左侧 4 张单指标高亮小图
    specs = [
        ("主模态: $M_1$", Cc == 0, 0.562),
        ("次模态: $M_2$", Cc == 1, 0.456),
        ("过渡态: $M_3$", (Cc == 2) | ((Cc == 1) & (Yc < 0.18) & (np.abs(Xc) < 0.46)), 0.350),
        ("初始态: $M_4$", Cc == 3, 0.244),
    ]
    for title, mask, yb in specs:
        ax_m = fig.add_axes([0.022, yb, 0.115, 0.095])
        ax_m.scatter(Xc, Yc, s=0.35, c=pal["mid_gray"], alpha=0.55, edgecolors="none", rasterized=True)
        idx = np.where(mask)[0]
        if len(idx) > 2200:
            rng_s = np.random.default_rng(7)
            idx = rng_s.choice(idx, 2200, replace=False)
        ax_m.scatter(Xc[idx], Yc[idx], s=0.55, c=pal["accent"], alpha=0.74, edgecolors="none", rasterized=True)
        ax_m.set_title(title, fontsize=6.9, pad=1.5, color="#1A1D19")
        ax_m.set_xlim(-1.05, 1.05); ax_m.set_ylim(-0.98, 1.02)
        ax_m.axis("off")

    # 中央圆环主图
    ax_c = fig.add_axes([0.145, 0.246, 0.390, 0.390])
    for cid, col in [(1, pal["secondary"]), (0, pal["primary"]), (3, pal["pre"]), (2, pal["inter"])]:
        m = Cc == cid
        ax_c.scatter(Xc[m], Yc[m], s=0.95, c=col, alpha=0.75, edgecolors="none", rasterized=True)

    arc_top = Arc((0.0, -0.01), 2.16, 2.16, angle=0, theta1=4, theta2=176, color=pal["secondary"], lw=2.2, zorder=5)
    arc_bot = Arc((0.0, -0.01), 2.16, 2.16, angle=0, theta1=184, theta2=356, color=pal["primary"], lw=2.2, zorder=5)
    ax_c.add_patch(arc_top)
    ax_c.add_patch(arc_bot)
    ax_c.plot([1.05, 1.18], [0.28, 0.36], color=pal["secondary"], lw=1.8, clip_on=False)
    ax_c.plot([1.03, 1.18], [-0.36, -0.44], color=pal["primary"], lw=1.8, clip_on=False)

    ax_c.set_xlim(-1.18, 1.18); ax_c.set_ylim(-1.18, 1.18)
    ax_c.set_aspect("equal")
    ax_c.axis("off")

    # 标题放在圆环内部上方留白区，零接触！
    ax_c.text(0.0, 0.94, "模态演化阶段", ha="center", va="top", fontsize=7.6, fontweight="bold", color="#1A1D19")
    c_handles = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["primary"], markersize=4.8, label="主模态"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["inter"], markersize=4.8, label="过渡态"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["secondary"], markersize=4.8, label="次模态"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["pre"], markersize=4.8, label="前驱态"),
    ]
    ax_c.legend(handles=c_handles, loc="upper left", bbox_to_anchor=(-0.03, 1.04), frameon=False, fontsize=6.4, handletextpad=0.14, labelspacing=0.26)

    # 右侧拆分两幅图：上=次模态轨迹，下=主模态簇群
    handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=st_cols[s], markersize=4.4, label=stage_labels[s]) for s in range(4)]

    ax_ct = fig.add_axes([0.550, 0.455, 0.195, 0.195])
    m_sec = (Cc == 1) | (Cc == 2) | (Cc == 3)
    for s in range(4):
        m = m_sec & (Sc == s)
        ax_ct.scatter(Xc[m], Yc[m], s=0.60, c=st_cols[s], alpha=0.68, edgecolors="none", rasterized=True)
    ax_ct.text(-1.02, 0.80, "过渡 / 次模态\n(演化轨迹)", ha="left", va="top", fontsize=6.4, color="#1A1D19", linespacing=1.2)
    ax_ct.legend(handles=handles, loc="upper right", bbox_to_anchor=(1.08, 1.02), frameon=False, fontsize=5.8, handletextpad=0.12, labelspacing=0.20)
    ax_ct.set_xlim(-1.05, 1.05); ax_ct.set_ylim(-0.70, 0.96)
    ax_ct.axis("off")

    ax_cb = fig.add_axes([0.550, 0.242, 0.195, 0.190])
    m_pri = Cc == 0
    for s in range(4):
        m = m_pri & (Sc == s)
        ax_cb.scatter(Xc[m], Yc[m], s=0.72, c=st_cols[s], alpha=0.70, edgecolors="none", rasterized=True)
    ax_cb.text(-1.02, -0.94, "主模态\n(聚类簇群)", ha="left", va="bottom", fontsize=6.4, color="#1A1D19", linespacing=1.2)
    ax_cb.legend(handles=handles, loc="upper right", bbox_to_anchor=(1.08, 1.02), frameon=False, fontsize=5.8, handletextpad=0.12, labelspacing=0.20)
    ax_cb.set_xlim(-1.05, 0.95); ax_cb.set_ylim(-0.98, -0.05)
    ax_cb.axis("off")


def draw_panel_d(fig):
    fig.text(0.768, 0.678, "d", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111310")
    ax = fig.add_axes([0.772, 0.562, 0.212, 0.098])
    ax.set_xlim(0, 10); ax.set_ylim(0, 4); ax.axis("off")

    xs = [3.1, 6.5, 9.8]
    ys = [0.2, 1.25, 2.30, 3.20]
    for y in ys:
        ax.plot([3.1, 9.8], [y, y], color="#232622", lw=0.75)
    for x in xs:
        ax.plot([x, x], [0.2, 3.20], color="#232622", lw=0.75)

    ax.text(4.8, 3.55, "序列观测", ha="center", va="center", fontsize=7.0, fontweight="bold", color="#1A1D19")
    ax.text(8.15, 3.55, "体素重构", ha="center", va="center", fontsize=7.0, fontweight="bold", color="#1A1D19")

    rows = [
        ("主模态", "37%", "19.2%", 2.75),
        ("过渡态", "4%", "14.5%", 1.77),
        ("次模态", "59%", "66.3%", 0.72),
    ]
    for lbl, v1, v2, yc in rows:
        ax.text(2.85, yc, lbl, ha="right", va="center", fontsize=6.7, color="#1A1D19")
        ax.text(4.8, yc, v1, ha="center", va="center", fontsize=6.7, color="#1A1D19")
        ax.text(8.15, yc, v2, ha="center", va="center", fontsize=6.7, color="#1A1D19")


def draw_panel_e(fig, pal, rng):
    fig.text(0.768, 0.545, "e", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111310")
    cols = [pal["primary"], pal["inter"], pal["secondary"]]

    ax1 = fig.add_axes([0.812, 0.422, 0.072, 0.095])
    d1 = [
        10 ** rng.normal(4.52, 0.25, 400),
        10 ** rng.normal(4.48, 0.16, 400),
        10 ** rng.normal(4.32, 0.18, 400),
    ]
    d1[0] = np.concatenate([d1[0], 10 ** rng.uniform(3.2, 3.9, 55)])
    vp1 = ax1.violinplot(d1, positions=[1, 2, 3], widths=0.78, showmeans=False, showmedians=False, showextrema=False)
    for body, col in zip(vp1["bodies"], cols):
        body.set_facecolor(col); body.set_edgecolor("none"); body.set_alpha(0.95)
    for i, arr in enumerate(d1, 1):
        q1, med, q3 = np.percentile(arr, [25, 50, 75])
        ax1.plot([i, i], [q1, q3], color="#232622", lw=1.2)
        ax1.scatter([i], [med], s=3.5, color="#FFFFFF", zorder=4)
    ax1.set_yscale("log")
    ax1.set_ylim(1e3, 6e5)
    ax1.set_yticks([1e3, 3e3, 1e4, 3e4, 1e5, 3e5])
    ax1.set_yticklabels([r"$10^3$", r"$3\times10^3$", r"$10^4$", r"$3\times10^4$", r"$10^5$", r"$3\times10^5$"], fontsize=5.3)
    ax1.set_xticks([])
    ax1.set_ylabel("特征规模 (log)", fontsize=6.0, labelpad=1.5)
    ax1.set_title("序列观测", fontsize=6.8, pad=4)
    ax1.spines["top"].set_visible(False); ax1.spines["right"].set_visible(False); ax1.spines["bottom"].set_visible(False)
    ax1.tick_params(axis="y", length=2, pad=1.5)

    ax2 = fig.add_axes([0.922, 0.422, 0.068, 0.095])
    d2 = [
        10 ** rng.normal(2.68, 0.28, 400),
        10 ** rng.normal(2.50, 0.20, 400),
        10 ** rng.normal(2.24, 0.16, 400),
    ]
    vp2 = ax2.violinplot(d2, positions=[1, 2, 3], widths=0.78, showmeans=False, showmedians=False, showextrema=False)
    for body, col in zip(vp2["bodies"], cols):
        body.set_facecolor(col); body.set_edgecolor("none"); body.set_alpha(0.95)
    for i, arr in enumerate(d2, 1):
        q1, med, q3 = np.percentile(arr, [25, 50, 75])
        ax2.plot([i, i], [q1, q3], color="#232622", lw=1.2)
        ax2.scatter([i], [med], s=3.5, color="#FFFFFF", zorder=4)
    ax2.set_yscale("log")
    ax2.set_ylim(7e1, 2e4)
    ax2.set_yticks([1e2, 1e3, 1e4])
    ax2.set_yticklabels([r"$10^2$", r"$10^3$", r"$10^4$"], fontsize=5.6)
    ax2.set_xticks([])
    ax2.set_ylabel("体素计数", fontsize=6.0, labelpad=1.5)
    ax2.set_title("体素重构", fontsize=6.8, pad=4)
    ax2.spines["top"].set_visible(False); ax2.spines["right"].set_visible(False); ax2.spines["bottom"].set_visible(False)
    ax2.tick_params(axis="y", length=2, pad=1.5)

    lg_h = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["primary"], markersize=4.4, label="主模态"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["inter"], markersize=4.4, label="过渡态"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["secondary"], markersize=4.4, label="次模态"),
    ]
    fig.legend(handles=lg_h, loc="lower center", bbox_to_anchor=(0.885, 0.376), ncol=3, frameon=False, fontsize=5.9, columnspacing=0.6, handletextpad=0.1)


def draw_panel_f(fig, pal, rng):
    fig.text(0.768, 0.365, "f", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111310")
    ax = fig.add_axes([0.822, 0.258, 0.145, 0.088])

    d = [
        np.clip(rng.lognormal(0.95, 0.85, 500), 1, 32),
        np.clip(rng.lognormal(0.25, 0.45, 500), 1, 14),
        np.clip(rng.lognormal(0.85, 0.82, 500), 1, 31),
        np.clip(rng.lognormal(0.22, 0.48, 500), 1, 15),
    ]
    cols = [pal["primary"], pal["primary"], pal["secondary"], pal["secondary"]]
    vp = ax.violinplot(d, positions=[1, 2, 3, 4], widths=0.76, showmeans=False, showmedians=False, showextrema=False)
    for body, col in zip(vp["bodies"], cols):
        body.set_facecolor(col); body.set_edgecolor("none"); body.set_alpha(0.95)
    ax.set_ylim(0, 35)
    ax.set_yticks([0, 10, 20, 30])
    ax.tick_params(axis="y", labelsize=5.8, length=2, pad=1.5)
    ax.set_xticks([])
    ax.set_ylabel("每簇样本数", fontsize=6.0, labelpad=1.5)
    ax.set_title("单簇规模（序列/体素）", fontsize=6.5, pad=3.5)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)

    conds = [("+", "−"), ("−", "+"), ("+", "−"), ("−", "+")]
    fig.text(0.816, 0.240, "序列观测", ha="right", va="center", fontsize=5.8, color="#1A1D19")
    fig.text(0.816, 0.224, "体素重构", ha="right", va="center", fontsize=5.8, color="#1A1D19")
    for idx, (s1, s2) in enumerate(conds):
        fx = 0.822 + (idx + 0.5) / 4.0 * 0.145
        fig.text(fx, 0.240, s1, ha="center", va="center", fontsize=6.8, fontweight="bold", color="#1A1D19")
        fig.text(fx, 0.224, s2, ha="center", va="center", fontsize=6.8, fontweight="bold", color="#1A1D19")

    lg_f = [
        Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["primary"], markersize=4.0, label="主模态"),
        Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["secondary"], markersize=4.0, label="次模态"),
    ]
    ax.legend(handles=lg_f, loc="upper right", bbox_to_anchor=(1.04, 1.02), frameon=False, fontsize=5.6, handletextpad=0.1, labelspacing=0.15)


def draw_network(ax, rng, n_nodes, n_iso, n_edges, title, footer, pal, tight=True):
    r_base = np.sqrt(rng.uniform(0, 1, n_nodes)) * (0.74 if tight else 0.78)
    ang = rng.uniform(0, 2 * np.pi, n_nodes)
    xn = r_base * np.cos(ang)
    yn = r_base * np.sin(ang)
    sizes = rng.choice([5.5, 11.0, 20.0, 32.0], size=n_nodes, p=[0.48, 0.30, 0.16, 0.06])

    edge_count = 0
    for _ in range(n_edges * 3):
        i = rng.integers(0, n_nodes)
        j = rng.integers(0, n_nodes)
        if i == j:
            continue
        dist = np.hypot(xn[i] - xn[j], yn[i] - yn[j])
        if dist < (0.52 if tight else 0.40):
            lw = rng.choice([0.36, 0.62, 1.02], p=[0.55, 0.30, 0.15])
            ax.plot([xn[i], xn[j]], [yn[i], yn[j]], color="#8D908D", lw=lw, alpha=0.56, zorder=1)
            edge_count += 1
            if edge_count >= n_edges:
                break

    ax.scatter(xn, yn, s=sizes, facecolor="#E8EAE8", edgecolor="#232622", linewidth=0.52, zorder=2)

    r_iso = rng.uniform(0.70, 0.99, n_iso)
    a_iso = rng.uniform(0, 2 * np.pi, n_iso)
    xi = r_iso * np.cos(a_iso)
    yi = r_iso * np.sin(a_iso)
    s_iso = rng.uniform(4.2, 8.8, n_iso)
    ax.scatter(xi, yi, s=s_iso, facecolor=pal["iso"], edgecolor="#63161C", linewidth=0.22, zorder=3)

    ax.set_xlim(-1.08, 1.08); ax.set_ylim(-1.08, 1.08)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=7.2, pad=2.5, color="#1A1D19")
    ax.text(0.0, -1.16, footer, ha="center", va="top", fontsize=6.4, color="#232622")


def draw_panel_g(fig, pal, rng):
    fig.text(0.012, 0.212, "g", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111310")

    # 左侧综合图例（留足左边距 + 补齐节点规模圆圈）
    ax_lg = fig.add_axes([0.015, 0.022, 0.068, 0.168])
    ax_lg.set_xlim(0, 1); ax_lg.set_ylim(0, 1); ax_lg.axis("off")
    ax_lg.text(0.04, 0.96, "簇类型", fontsize=6.1, fontweight="bold", color="#1A1D19")
    ax_lg.scatter([0.14], [0.84], s=13, facecolor="#E8EAE8", edgecolor="#232622", lw=0.6)
    ax_lg.text(0.30, 0.84, "重叠簇", va="center", fontsize=5.6, color="#1A1D19")
    ax_lg.scatter([0.14], [0.73], s=13, facecolor=pal["iso"], edgecolor="none")
    ax_lg.text(0.30, 0.73, "孤立簇", va="center", fontsize=5.6, color="#1A1D19")

    ax_lg.text(0.04, 0.59, "相似度", fontsize=6.1, fontweight="bold", color="#1A1D19")
    for yy, lw, txt in [(0.48, 0.5, "0.1"), (0.39, 1.3, "0.3"), (0.30, 2.2, "0.5")]:
        ax_lg.plot([0.06, 0.22], [yy, yy], color="#8E928E", lw=lw)
        ax_lg.text(0.30, yy, txt, va="center", fontsize=5.6, color="#1A1D19")

    ax_lg.text(0.04, 0.18, "节点规模", fontsize=6.1, fontweight="bold", color="#1A1D19")
    for yy, sz, txt in [(0.10, 4.5, "1"), (0.045, 11.0, "10"), (-0.015, 22.0, "50")]:
        ax_lg.scatter([0.14], [yy], s=sz, facecolor="none", edgecolor="#232622", lw=0.6, clip_on=False)
        ax_lg.text(0.30, yy, txt, va="center", fontsize=5.4, color="#1A1D19", clip_on=False)

    ax_g1 = fig.add_axes([0.080, 0.036, 0.165, 0.158])
    draw_network(ax_g1, rng, n_nodes=185, n_iso=92, n_edges=580, title="主模态", footer="总簇数 627", pal=pal, tight=True)

    ax_g2 = fig.add_axes([0.252, 0.036, 0.165, 0.158])
    draw_network(ax_g2, rng, n_nodes=155, n_iso=36, n_edges=360, title="次模态", footer="总簇数 365", pal=pal, tight=False)

    ax_g3 = fig.add_axes([0.448, 0.044, 0.092, 0.116])
    x_grid = np.linspace(0, 0.55, 220)
    s_pri = np.clip(rng.gamma(2.2, 0.042, 800), 0.005, 0.52)
    s_sec = np.clip(rng.gamma(3.8, 0.032, 800), 0.005, 0.52)
    y_pri = gaussian_kde(s_pri, bw_method=0.45)(x_grid)
    y_sec = gaussian_kde(s_sec, bw_method=0.45)(x_grid)
    ax_g3.fill_between(x_grid, y_pri, color=pal["primary"], alpha=0.68, label="主模态")
    ax_g3.fill_between(x_grid, y_sec, color=pal["secondary"], alpha=0.68, label="次模态")
    ax_g3.set_xlim(0, 0.55)
    ax_g3.set_ylim(0, max(y_pri.max(), y_sec.max()) * 1.18)
    ax_g3.set_xticks([0, 0.2, 0.4])
    ax_g3.set_xlabel("边权重", fontsize=6.4, labelpad=1.5)
    ax_g3.set_ylabel("核密度", fontsize=6.4, labelpad=1.5)
    ax_g3.set_title("序列观测：最近簇相似度", fontsize=6.5, pad=10)
    ax_g3.tick_params(labelsize=5.6, length=2, pad=1.5)
    ax_g3.spines["top"].set_visible(False); ax_g3.spines["right"].set_visible(False)
    ax_g3.legend(loc="upper right", frameon=False, fontsize=5.6, handlelength=0.8, handletextpad=0.3)


def draw_panel_h(fig, pal, rng):
    fig.text(0.558, 0.212, "h", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111310")
    fig.text(0.684, 0.205, "体素重构：最近邻相似度", ha="center", va="top", fontsize=7.0, fontweight="bold", color="#1A1D19")

    ax_h1 = fig.add_axes([0.586, 0.044, 0.092, 0.116])
    xg = np.linspace(0, 0.98, 220)
    m_pri = np.clip(rng.normal(0.45, 0.14, 900), 0.02, 0.95)
    m_sec = np.clip(rng.normal(0.55, 0.08, 900), 0.05, 0.95)
    yp = gaussian_kde(m_pri, bw_method=0.42)(xg)
    ys = gaussian_kde(m_sec, bw_method=0.42)(xg)
    ax_h1.fill_between(xg, yp, color=pal["primary"], alpha=0.68, label="主模态")
    ax_h1.fill_between(xg, ys, color=pal["secondary"], alpha=0.68, label="次模态")
    ax_h1.set_xlim(0, 1.0); ax_h1.set_ylim(0, max(yp.max(), ys.max()) * 1.15)
    ax_h1.set_xticks([0, 0.25, 0.50, 0.75])
    ax_h1.set_xlabel("形态相似分", fontsize=6.4, labelpad=1.5)
    ax_h1.set_ylabel("核密度", fontsize=6.4, labelpad=1.5)
    ax_h1.set_title("形态特征", fontsize=6.8, pad=6)
    ax_h1.tick_params(labelsize=5.5, length=2, pad=1.5)
    ax_h1.spines["top"].set_visible(False); ax_h1.spines["right"].set_visible(False)
    ax_h1.legend(loc="upper left", frameon=False, fontsize=5.5, handlelength=0.8, handletextpad=0.3)

    ax_h2 = fig.add_axes([0.708, 0.044, 0.092, 0.116])
    c_pri = np.clip(rng.normal(0.53, 0.15, 900), 0.05, 0.98)
    c_sec = np.clip(rng.normal(0.79, 0.11, 900), 0.15, 0.99)
    yp2 = gaussian_kde(c_pri, bw_method=0.42)(xg)
    ys2 = gaussian_kde(c_sec, bw_method=0.42)(xg)
    ax_h2.fill_between(xg, yp2, color=pal["primary"], alpha=0.68)
    ax_h2.fill_between(xg, ys2, color=pal["secondary"], alpha=0.68)
    ax_h2.set_xlim(0, 1.0); ax_h2.set_ylim(0, max(yp2.max(), ys2.max()) * 1.18)
    ax_h2.set_xticks([0, 0.25, 0.50, 0.75, 1.0])
    ax_h2.set_xlabel("余弦相似度", fontsize=6.4, labelpad=1.5)
    ax_h2.set_ylabel("核密度", fontsize=6.4, labelpad=1.5)
    ax_h2.set_title("连接拓扑", fontsize=6.8, pad=6)
    ax_h2.tick_params(labelsize=5.5, length=2, pad=1.5)
    ax_h2.spines["top"].set_visible(False); ax_h2.spines["right"].set_visible(False)


def draw_panel_i(fig, pal):
    fig.text(0.818, 0.212, "i", fontsize=11.5, fontweight="bold", va="top", ha="left", color="#111310")
    k = np.arange(1, 21)

    p_same = 0.28 * np.exp(-0.22 * (k - 1)) + 0.11
    p_tbd = 0.11 * np.exp(-0.04 * (k - 1)) + 0.04
    s_same = 0.52 * np.exp(-0.14 * (k - 1)) + 0.21
    s_tbd = 0.10 * np.exp(-0.05 * (k - 1)) + 0.04

    ax_i1 = fig.add_axes([0.858, 0.044, 0.064, 0.112])
    ax_i1.bar(k, p_same, width=0.82, color="#141714", label="同源分支")
    ax_i1.bar(k, p_tbd, bottom=p_same, width=0.82, color=pal["light_gray"], label="待定分支")
    ax_i1.set_ylim(0, 1.02)
    ax_i1.set_xlim(0.2, 20.8)
    ax_i1.set_xticks([0, 5, 10, 15, 20])
    ax_i1.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax_i1.set_title("主模态", fontsize=6.6, pad=3)
    ax_i1.set_ylabel("同源近邻比例", fontsize=6.2, labelpad=1.5)
    ax_i1.tick_params(labelsize=5.4, length=2, pad=1.2)
    ax_i1.spines["top"].set_visible(False); ax_i1.spines["right"].set_visible(False)

    ax_i2 = fig.add_axes([0.928, 0.044, 0.064, 0.112])
    ax_i2.bar(k, s_same, width=0.82, color="#141714")
    ax_i2.bar(k, s_tbd, bottom=s_same, width=0.82, color=pal["light_gray"])
    ax_i2.set_ylim(0, 1.02)
    ax_i2.set_xlim(0.2, 20.8)
    ax_i2.set_xticks([0, 5, 10, 15, 20])
    ax_i2.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax_i2.set_yticklabels([])
    ax_i2.set_title("次模态", fontsize=6.6, pad=3)
    ax_i2.tick_params(labelsize=5.4, length=2, pad=1.2)
    ax_i2.spines["top"].set_visible(False); ax_i2.spines["right"].set_visible(False)

    fig.text(0.925, 0.014, "第 $k$ 近邻", ha="center", va="center", fontsize=6.4, color="#1A1D19")
    lg_i = [
        patches.Patch(facecolor="#141714", label="同源分支"),
        patches.Patch(facecolor=pal["light_gray"], label="待定分支"),
    ]
    fig.legend(handles=lg_i, loc="upper center", bbox_to_anchor=(0.920, 0.214), ncol=2, frameon=False, fontsize=5.7, handlelength=0.8, columnspacing=0.6)


def main():
    rng = np.random.default_rng(202505)
    pal = resolve_colors()

    fig = plt.figure(figsize=(10.5, 10.5), facecolor="#FFFFFF")

    draw_panel_a(fig, pal)
    Xc, Yc, Sc, Cc = draw_panel_b(fig, pal, rng)
    draw_panel_c(fig, pal, Xc, Yc, Sc, Cc)
    draw_panel_d(fig)
    draw_panel_e(fig, pal, rng)
    draw_panel_f(fig, pal, rng)
    draw_panel_g(fig, pal, rng)
    draw_panel_h(fig, pal, rng)
    draw_panel_i(fig, pal)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00110.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
