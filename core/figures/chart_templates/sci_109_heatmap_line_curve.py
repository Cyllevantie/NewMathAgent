# -*- coding: utf-8 -*-
"""d00109: 多组参数相关曲线与耦合反馈循环机理组合图 (1:1 复刻版)"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import LineCollection
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch, Polygon
import numpy as np

# 兼容导入 NewMathAgent 调色板系统
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_colormap, get_palette
except Exception:
    get_palette = None
    get_colormap = None

# 全局字体与公式排版设置（避免 RuntimeWarning）
plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认 100% 忠实原图配色；环境变量存在时切换至 NewMathAgent 实时换色。"""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if has_pal and get_palette is not None:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        return {
            "c_core": pal[0],
            "c_chan": pal[1],
            "c_tip": pal[2],
            "c_pair": pal[3],
            "dart_in": pal[4] if len(pal) > 4 else pal[1],
            "dart_out": pal[2],
            "body_fill": "#C2C3C7",
            "body_edge": "#38363A",
            "dot_dark": "#1E1D20",
            "dot_light": "#848589",
            "ink": "#222024",
            "arc_dark": "#1B1A1D",
            "arc_light": "#E1E2E4",
        }
    return {
        "c_core": "#233D8B",     # 深靛蓝：响应速率 vs 核心态
        "c_chan": "#9B1C5F",     # 绯紫红：响应速率 vs 通道态
        "c_tip": "#00A0E3",      # 天蓝：响应速率 vs 端态
        "c_pair": "#74B852",     # 鲜绿：核心态 vs 端态
        "dart_in": "#C6354B",    # 绯红：回缩/阻尼箭头
        "dart_out": "#00A8E6",   # 天蓝：扩张/驱动箭头
        "body_fill": "#BDBEC2",  # 银灰节点腔体
        "body_edge": "#3A383D",  # 深灰轮廓
        "dot_dark": "#1E1D20",   # 集聚态粒子
        "dot_light": "#8A8B8F",  # 耗散态粒子
        "ink": "#222024",
        "arc_dark": "#1B1A1D",
        "arc_light": "#DEDFE2",
    }


def _make_dart_polygon(tip_xy, dir_deg: float, length: float = 0.085, width: float = 0.056, notch: float = 0.28):
    """生成锐利的燕尾飞镖式箭头多边形（忠实还原原图速度箭头形态）。"""
    rad = np.deg2rad(dir_deg)
    u = np.array([np.cos(rad), np.sin(rad)])
    v = np.array([-np.sin(rad), np.cos(rad)])
    tip = np.array(tip_xy, dtype=float)
    p_left = tip - length * u + (width * 0.5) * v
    p_notch = tip - length * (1.0 - notch) * u
    p_right = tip - length * u - (width * 0.5) * v
    return np.vstack([tip, p_left, p_notch, p_right])


def _draw_gradient_arc(ax, center, radius_x, radius_y, theta_start_deg, theta_end_deg, c_light, c_dark, lw=3.0):
    """绘制从浅灰平滑过渡到炭黑的弧形循环箭头（含锐利燕尾箭头）。"""
    n = 160
    ths = np.deg2rad(np.linspace(theta_start_deg, theta_end_deg, n))
    xs = center[0] + radius_x * np.cos(ths)
    ys = center[1] + radius_y * np.sin(ths)
    pts = np.array([xs, ys]).T.reshape(-1, 1, 2)
    segs = np.concatenate([pts[:-1], pts[1:]], axis=1)

    cmap = mcolors.LinearSegmentedColormap.from_list("arc_grad", [c_light, c_dark])
    vals = np.linspace(0.0, 1.0, n - 1) ** 0.85
    lc = LineCollection(segs, colors=cmap(vals), linewidths=lw, capstyle="round", zorder=2)
    ax.add_collection(lc)

    # 切向箭头（放在弧线末端）
    dx = xs[-1] - xs[-4]
    dy = ys[-1] - ys[-4]
    ang_deg = np.rad2deg(np.arctan2(dy, dx))
    poly = _make_dart_polygon((xs[-1] + 0.008 * np.cos(np.deg2rad(ang_deg)),
                               ys[-1] + 0.008 * np.sin(np.deg2rad(ang_deg))),
                              ang_deg, length=0.056, width=0.036, notch=0.28)
    ax.add_patch(Polygon(poly, closed=True, facecolor=c_dark, edgecolor="none", zorder=3))


def _draw_smooth_closed_shape(ax, ctrl_pts, facecolor, edgecolor, lw=1.1, zorder=2):
    """使用平滑三次/二次样条逼近多支路谐振腔体的柔和有机轮廓。"""
    pts = np.asarray(ctrl_pts, dtype=float)
    n = len(pts)
    verts = []
    codes = []
    # 通过中点二次贝塞尔连接控制点，生成无比流畅圆润的连续边界
    mid_last = 0.5 * (pts[-1] + pts[0])
    verts.append(mid_last)
    codes.append(MplPath.MOVETO)
    for i in range(n):
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]
        mid = 0.5 * (p_curr + p_next)
        verts.append(p_curr)
        codes.append(MplPath.CURVE3)
        verts.append(mid)
        codes.append(MplPath.CURVE3)
    verts.append(mid_last)
    codes.append(MplPath.CLOSEPOLY)
    path = MplPath(verts, codes)
    patch = PathPatch(path, facecolor=facecolor, edgecolor=edgecolor, lw=lw, joinstyle="round", zorder=zorder)
    ax.add_patch(patch)
    return patch


def _draw_wave_crest(ax, base_xy, scale_x=1.0, scale_y=1.0, rot_deg=0.0, edgecolor="#38363A"):
    """绘制轻盈精致的多峰行波前锋波包（柔和浅灰渐变，贴合腔体/通道外缘）。"""
    local = np.array([
        [-0.048, 0.000],
        [-0.036, 0.022],
        [-0.024, 0.013],
        [-0.009, 0.048],
        [ 0.006, 0.017],
        [ 0.022, 0.028],
        [ 0.040, 0.008],
        [ 0.055, 0.000],
    ])
    local[:, 0] *= scale_x
    local[:, 1] *= scale_y
    rad = np.deg2rad(rot_deg)
    R = np.array([[np.cos(rad), -np.sin(rad)], [np.sin(rad), np.cos(rad)]])
    world = local @ R.T + np.array(base_xy)

    poly = Polygon(world, closed=True, facecolor="none", edgecolor=edgecolor, lw=0.85, joinstyle="round", zorder=5)
    grad = np.linspace(0.62, 0.14, 128).reshape(1, -1)
    xmin, ymin = world.min(axis=0)
    xmax, ymax = world.max(axis=0)
    im = ax.imshow(
        grad, cmap="Greys", vmin=0.0, vmax=1.0,
        extent=[xmin, xmax, ymin, ymax], origin="lower", aspect="auto", zorder=4, alpha=0.88
    )
    ax.add_patch(poly)
    im.set_clip_path(poly)


def _draw_panel_a(fig, colors):
    """Panel a 左侧：四组参数互相关滞后曲线（含峰值/谷值虚线统计标注与顶部图例）。"""
    ax = fig.add_axes([0.112, 0.155, 0.312, 0.590])
    ax.set_facecolor("#FFFFFF")

    lags = np.arange(-50, 51, 4, dtype=float)
    if lags[-1] < 50:
        lags = np.append(lags, 50.0)

    def _gauss(x, mu, sig, amp):
        return amp * np.exp(-0.5 * ((x - mu) / sig) ** 2)

    # 1. 端态 vs 速率（天蓝）：-16 谷 (-0.10), +4 峰 (+0.272)
    y_tip = (
        _gauss(lags, 5.2, 7.6, 0.272)
        - _gauss(lags, -15.5, 7.0, 0.112)
        - _gauss(lags, 29.0, 6.0, 0.015)
        + 0.008 * np.sin(lags / 14.0) * np.exp(-(lags / 45.0) ** 2)
    )
    # 2. 核心态 vs 端态（鲜绿）：-20 峰 (+0.082), 0 谷 (-0.105), +20 峰 (+0.062), 右尾微正
    y_pair = (
        _gauss(lags, -20.5, 7.4, 0.088)
        - _gauss(lags, -0.5, 6.8, 0.110)
        + _gauss(lags, 20.5, 6.8, 0.052)
        + 0.025 / (1.0 + np.exp(-(lags - 15.0) / 5.0))
        + 0.006 * np.cos(lags / 12.0) * np.exp(-(lags / 48.0) ** 2)
    )
    # 3. 通道态 vs 速率（绯紫）：-5 谷 (-0.12), +16 峰 (+0.088)
    y_chan = (
        - _gauss(lags, -5.8, 6.6, 0.122)
        + _gauss(lags, 15.8, 6.5, 0.094)
        + _gauss(lags, -29.0, 6.5, 0.022)
        - _gauss(lags, 35.0, 6.5, 0.010)
        + 0.005 * np.sin(lags / 11.0)
    )
    # 4. 核心态 vs 速率（深蓝）：-16 峰 (+0.063), +4 谷 (-0.072), +24 峰 (+0.045)
    y_core = (
        _gauss(lags, -16.2, 6.8, 0.068)
        - _gauss(lags, 4.0, 6.6, 0.075)
        + _gauss(lags, 24.5, 6.2, 0.048)
        + 0.007 * np.exp(-((lags + 42.0) / 10.0) ** 2)
    )

    for ys, col, hw in [(y_pair, colors["c_pair"], 0.010), (y_core, colors["c_core"], 0.009),
                        (y_chan, colors["c_chan"], 0.010), (y_tip, colors["c_tip"], 0.012)]:
        ax.fill_between(lags, ys - hw, ys + hw, color=col, alpha=0.075, linewidth=0, zorder=1)

    ax.axhline(0.0, color=colors["ink"], ls=(0, (3.2, 2.4)), lw=1.05, zorder=2)
    ax.axvline(0.0, color=colors["ink"], ls=(0, (3.2, 2.4)), lw=1.05, zorder=2)

    lw = 1.65
    l1, = ax.plot(lags, y_core, color=colors["c_core"], lw=lw, label="响应速率 vs 核心态变量变化", zorder=4)
    l2, = ax.plot(lags, y_chan, color=colors["c_chan"], lw=lw, label="响应速率 vs 通道态变量变化", zorder=5)
    l3, = ax.plot(lags, y_tip, color=colors["c_tip"], lw=lw, label="响应速率 vs 端态变量变化", zorder=6)
    l4, = ax.plot(lags, y_pair, color=colors["c_pair"], lw=lw, label="核心态 vs 端态变量变化", zorder=3)

    def _val_at(ys, x0):
        return float(np.interp(x0, lags, ys))

    ann_up = [
        (-20, _val_at(y_pair, -20), 0.340, colors["c_pair"], "−20"),
        (-16, _val_at(y_core, -16), 0.285, colors["c_core"], "−16"),
        (  4, _val_at(y_tip,   4),  0.340, colors["c_tip"],  "4"),
        ( 16, _val_at(y_chan, 16),  0.285, colors["c_chan"], "16"),
        ( 20, _val_at(y_pair, 20),  0.340, colors["c_pair"], "20"),
        ( 24, _val_at(y_core, 24),  0.285, colors["c_core"], "24"),
    ]
    for xv, yv, ytop, col, txt in ann_up:
        ax.plot([xv, xv], [yv, ytop], color=col, ls=(0, (2.2, 1.8)), lw=1.25, zorder=2)
        ax.text(xv, ytop + 0.012, txt, color=col, fontsize=9.8, ha="center", va="bottom", fontweight="normal")

    ann_dn = [
        (-16, _val_at(y_tip,  -16), -0.168, colors["c_tip"],  "−16"),
        ( -4, _val_at(y_chan,  -4), -0.168, colors["c_chan"], "−4"),
        (  0, _val_at(y_pair,   0), -0.205, colors["c_pair"], "0"),
        (  4, _val_at(y_core,   4), -0.168, colors["c_core"], "4"),
    ]
    for xv, yv, ybot, col, txt in ann_dn:
        ax.plot([xv, xv], [yv, ybot], color=col, ls=(0, (2.2, 1.8)), lw=1.25, zorder=2)
        kw_bbox = {"bbox": dict(facecolor="#FFFFFF", edgecolor="none", pad=0.9)} if xv == 0 else {}
        ax.text(xv, ybot - 0.012, txt, color=col, fontsize=9.8, ha="center", va="top",
                fontweight="normal", zorder=7, **kw_bbox)

    ax.set_xlim(-50, 50)
    ax.set_ylim(-0.285, 0.415)
    ax.set_xticks([-40, -20, 0, 20, 40])
    ax.set_yticks([-0.2, 0.0, 0.2, 0.4])
    ax.set_yticklabels(["−0.2", "0", "0.2", "0.4"])

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(colors["ink"])
    ax.spines["bottom"].set_color(colors["ink"])
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.tick_params(axis="both", direction="out", length=5.0, width=0.9, labelsize=10.5, pad=5, colors=colors["ink"])

    ax.set_xlabel(r"时间滞后 $\tau$ (min)", fontsize=11.5, labelpad=7, color=colors["ink"])
    ax.set_ylabel("互相关系数", fontsize=11.5, labelpad=8, color=colors["ink"])

    ax.legend(
        handles=[l1, l2, l3, l4],
        loc="lower left",
        bbox_to_anchor=(-0.14, 1.045),
        frameon=False,
        handlelength=1.1,
        handletextpad=0.6,
        labelspacing=0.45,
        fontsize=10.2,
    )


def _draw_panel_b(fig, colors):
    """Panel b 右侧：脱敏的耦合谐振节点双稳态反馈循环机理图（回缩相 ↔ 扩张相）。"""
    ax = fig.add_axes([0.455, 0.045, 0.535, 0.895])
    ax.set_facecolor("none")
    ax.set_xlim(0.0, 1.05)
    ax.set_ylim(0.0, 1.05)
    ax.axis("off")

    # 顶部速度图例：演化速率 ▶ 高 ▸ 低
    ax.text(0.320, 0.885, "演化速率", fontsize=11.2, ha="right", va="center", color=colors["ink"])
    ax.add_patch(Polygon(_make_dart_polygon((0.415, 0.885), 0, length=0.068, width=0.046, notch=0.28),
                         closed=True, facecolor=colors["ink"], edgecolor="none", zorder=5))
    ax.text(0.428, 0.885, "高", fontsize=11.0, ha="left", va="center", color=colors["ink"])
    ax.add_patch(Polygon(_make_dart_polygon((0.520, 0.885), 0, length=0.036, width=0.025, notch=0.28),
                         closed=True, facecolor=colors["ink"], edgecolor="none", zorder=5))
    ax.text(0.532, 0.885, "低", fontsize=11.0, ha="left", va="center", color=colors["ink"])

    # 上下平滑渐变循环弧箭头
    _draw_gradient_arc(ax, (0.455, 0.515), 0.255, 0.265, 130, 50, colors["arc_light"], colors["arc_dark"], lw=3.2)
    _draw_gradient_arc(ax, (0.455, 0.425), 0.255, 0.265, -50, -130, colors["arc_light"], colors["arc_dark"], lw=3.2)

    # ===== 左侧状态：回缩相（紧凑腔体 + 三大绯红向内箭头 + 小天蓝向右箭头） =====
    left_ctrl = [
        # 中心左上 -> 左上支路
        (0.185, 0.525), (0.145, 0.560), (0.105, 0.615), (0.072, 0.655),
        (0.088, 0.668), (0.118, 0.628), (0.160, 0.575), (0.205, 0.555),
        # 顶部支路（略高、略弯）
        (0.222, 0.615), (0.215, 0.675), (0.200, 0.708), (0.222, 0.702),
        (0.242, 0.665), (0.246, 0.600), (0.258, 0.545),
        # 右侧中等水平主通道（带小分叉末端）
        (0.320, 0.495), (0.388, 0.492), (0.416, 0.510), (0.432, 0.506),
        (0.422, 0.486), (0.438, 0.480), (0.414, 0.468), (0.385, 0.465),
        (0.322, 0.462), (0.262, 0.450),
        # 底部短锚支路
        (0.248, 0.395), (0.236, 0.342), (0.225, 0.335), (0.216, 0.348),
        (0.212, 0.405), (0.188, 0.432),
        # 左下支路（带微小尾叉）
        (0.148, 0.418), (0.102, 0.382), (0.068, 0.365), (0.055, 0.376),
        (0.072, 0.398), (0.048, 0.406), (0.065, 0.424), (0.105, 0.432),
        (0.155, 0.452), (0.178, 0.488),
    ]
    _draw_smooth_closed_shape(ax, left_ctrl, colors["body_fill"], colors["body_edge"], lw=1.15, zorder=2)

    # 左腔体内部密集深色集聚态粒子簇
    rng = np.random.default_rng(2026)
    cx_l, cy_l = 0.215, 0.495
    dots_x, dots_y = [], []
    while len(dots_x) < 26:
        dx, dy = rng.normal(0, 0.032), rng.normal(0, 0.034)
        if (dx / 0.052) ** 2 + (dy / 0.058) ** 2 < 1.0:
            dots_x.append(cx_l + dx)
            dots_y.append(cy_l + dy)
    ax.scatter(dots_x, dots_y, s=9.5, color=colors["dot_dark"], alpha=0.92, zorder=4)

    # 左腔体右侧边缘轻盈行波波包
    _draw_wave_crest(ax, (0.270, 0.528), scale_x=0.52, scale_y=0.52, rot_deg=-58, edgecolor=colors["body_edge"])

    # 左侧三个大绯红向内箭头 + 一个小天蓝向右箭头
    ax.add_patch(Polygon(_make_dart_polygon((0.088, 0.605), -34, length=0.066, width=0.046, notch=0.28),
                         closed=True, facecolor=colors["dart_in"], edgecolor="none", zorder=5))
    ax.add_patch(Polygon(_make_dart_polygon((0.286, 0.618), -102, length=0.066, width=0.046, notch=0.28),
                         closed=True, facecolor=colors["dart_in"], edgecolor="none", zorder=5))
    ax.add_patch(Polygon(_make_dart_polygon((0.155, 0.402), 54, length=0.066, width=0.046, notch=0.28),
                         closed=True, facecolor=colors["dart_in"], edgecolor="none", zorder=5))
    ax.add_patch(Polygon(_make_dart_polygon((0.415, 0.425), 0, length=0.034, width=0.024, notch=0.28),
                         closed=True, facecolor=colors["dart_out"], edgecolor="none", zorder=5))

    # ===== 右侧状态：扩张相（向右大幅延伸主通道 + 三小绯红向内箭头 + 大天蓝向右箭头） =====
    right_ctrl = [
        # 左上支路
        (0.608, 0.530), (0.562, 0.568), (0.520, 0.618), (0.482, 0.652),
        (0.495, 0.665), (0.532, 0.630), (0.578, 0.580), (0.625, 0.558),
        # 顶部支路
        (0.642, 0.618), (0.638, 0.678), (0.625, 0.715), (0.648, 0.708),
        (0.668, 0.668), (0.672, 0.602), (0.684, 0.548),
        # 大幅向右延伸的水平输出通道 + 多瓣扩散端口
        (0.750, 0.496), (0.838, 0.495), (0.910, 0.498),
        (0.928, 0.518), (0.942, 0.536), (0.948, 0.522),
        (0.940, 0.506), (0.968, 0.518), (0.960, 0.500),
        (0.986, 0.494), (0.976, 0.480), (0.952, 0.480),
        (0.970, 0.464), (0.950, 0.456), (0.938, 0.470),
        (0.922, 0.448), (0.912, 0.462), (0.892, 0.468),
        (0.818, 0.468), (0.742, 0.462), (0.684, 0.450),
        # 底部短锚支路
        (0.670, 0.392), (0.658, 0.335), (0.645, 0.328), (0.636, 0.342),
        (0.632, 0.402), (0.608, 0.432),
        # 左下支路
        (0.568, 0.415), (0.525, 0.378), (0.488, 0.355), (0.475, 0.368),
        (0.492, 0.392), (0.468, 0.402), (0.485, 0.422), (0.525, 0.430),
        (0.578, 0.450), (0.602, 0.492),
    ]
    _draw_smooth_closed_shape(ax, right_ctrl, colors["body_fill"], colors["body_edge"], lw=1.15, zorder=2)

    # 右腔体内部较稀疏、浅色耗散态粒子簇
    rng2 = np.random.default_rng(777)
    cx_r, cy_r = 0.638, 0.494
    rdx, rdy = [], []
    while len(rdx) < 22:
        dx, dy = rng2.normal(0, 0.032), rng2.normal(0, 0.034)
        if (dx / 0.052) ** 2 + (dy / 0.058) ** 2 < 1.0:
            rdx.append(cx_r + dx)
            rdy.append(cy_r + dy)
    ax.scatter(rdx, rdy, s=9.0, color=colors["dot_light"], alpha=0.80, zorder=4)

    # 沿输出通道上缘传播的轻盈行波前锋
    _draw_wave_crest(ax, (0.768, 0.495), scale_x=0.62, scale_y=0.58, rot_deg=-3, edgecolor=colors["body_edge"])

    # 右侧三个小绯红向内箭头 + 一个大天蓝向右箭头
    ax.add_patch(Polygon(_make_dart_polygon((0.548, 0.592), -34, length=0.035, width=0.025, notch=0.28),
                         closed=True, facecolor=colors["dart_in"], edgecolor="none", zorder=5))
    ax.add_patch(Polygon(_make_dart_polygon((0.692, 0.618), -102, length=0.035, width=0.025, notch=0.28),
                         closed=True, facecolor=colors["dart_in"], edgecolor="none", zorder=5))
    ax.add_patch(Polygon(_make_dart_polygon((0.576, 0.398), 54, length=0.035, width=0.025, notch=0.28),
                         closed=True, facecolor=colors["dart_in"], edgecolor="none", zorder=5))
    ax.add_patch(Polygon(_make_dart_polygon((0.916, 0.415), 0, length=0.072, width=0.050, notch=0.28),
                         closed=True, facecolor=colors["dart_out"], edgecolor="none", zorder=5))

    # 指示线与精炼中文标注（充足白边、零重叠）
    ax.plot([0.095, 0.188], [0.495, 0.495], color=colors["ink"], lw=1.0, zorder=6)
    ax.text(0.088, 0.495, "局域\n集聚簇", fontsize=10.0, ha="right", va="center", linespacing=1.22, color=colors["ink"])

    ax.text(0.398, 0.578, "行波\n前锋", fontsize=10.0, ha="center", va="bottom", linespacing=1.22, color=colors["ink"])
    ax.plot([0.365, 0.290], [0.570, 0.538], color=colors["ink"], lw=1.0, zorder=6)
    ax.plot([0.432, 0.742], [0.570, 0.512], color=colors["ink"], lw=1.0, zorder=6)

    # 下方相位状态名
    ax.text(0.228, 0.275, "回缩相", fontsize=11.5, ha="center", va="top", color=colors["ink"])
    ax.text(0.678, 0.275, "扩张相", fontsize=11.5, ha="center", va="top", color=colors["ink"])


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    colors = _resolve_colors()

    # 匹配原图纵横比 1266 / 722 = 1.7535
    fig = plt.figure(figsize=(10.52, 6.00), facecolor="#FFFFFF")

    # 面板编号 a, b（顶刊粗体小写）
    fig.text(0.036, 0.945, "a", fontsize=17.5, fontweight="bold", ha="left", va="top", color=colors["ink"])
    fig.text(0.478, 0.945, "b", fontsize=17.5, fontweight="bold", ha="left", va="top", color=colors["ink"])

    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
