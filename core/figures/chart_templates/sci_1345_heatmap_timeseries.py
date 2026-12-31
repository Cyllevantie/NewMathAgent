# -*- coding: utf-8 -*-
"""
d08887 — 高密复合实验范式、时序响应与相关性散点图（Nature 风格 1:1 复刻，全中文化与术语脱敏）
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (
    Arc,
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
    Wedge,
)
import matplotlib.colors as mcolors
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _blend_with_white(hex_color, alpha=0.18):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple((1.0 - alpha) * np.ones(3) + alpha * rgb)


def _get_theme():
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom or env_cmap)

    if recolor:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + ["#2E86AB", "#D64033", "#009E73", "#E69F00", "#7B5EA7", "#4D4D4D"]
        c_unexp = pal[0]
        c_exp = pal[1]
        c_green = pal[2]
        c_green_light = _blend_with_white(pal[2], 0.42)
        c_block1 = _blend_with_white(pal[0], 0.24)
        c_block2_late = _blend_with_white(pal[1], 0.24)
        c_track = _blend_with_white(pal[3], 0.55)
        c_box = _blend_with_white(pal[1], 0.14)
        c_box_hi = _blend_with_white(pal[0], 0.20)
        c_dark = pal[0]
        c_light = pal[1]
        c_scatter_edge = pal[0]
        c_scatter_face = _blend_with_white(pal[1], 0.35)
        blob_cmap = plt.get_cmap(env_cmap) if env_cmap else mcolors.LinearSegmentedColormap.from_list(
            "recolor_blob", ["#FFFFFF", _blend_with_white(pal[2], 0.55), pal[2]]
        )
    else:
        c_unexp = "#D94436"
        c_exp = "#265EA8"
        c_green = "#009E73"
        c_green_light = "#8CE0A9"
        c_block1 = "#FCEAE9"
        c_block2_late = "#E2F2F8"
        c_track = "#A8A9AC"
        c_box = "#E8E8E9"
        c_box_hi = "#DCDCDD"
        c_dark = "#3E3E3E"
        c_light = "#8C8D8E"
        c_scatter_edge = "#1E1E1E"
        c_scatter_face = "#FFFFFF"
        blob_cmap = mcolors.LinearSegmentedColormap.from_list(
            "gray_blob", ["#FFFFFF", "#B5B5B5", "#868686"]
        )

    return dict(
        recolor=recolor,
        unexp=c_unexp,
        exp=c_exp,
        green=c_green,
        green_light=c_green_light,
        block1=c_block1,
        block2_late=c_block2_late,
        track=c_track,
        box=c_box,
        box_hi=c_box_hi,
        dark=c_dark,
        light=c_light,
        scatter_edge=c_scatter_edge,
        scatter_face=c_scatter_face,
        blob_cmap=blob_cmap,
    )


def _clip_polygon_to_rect(pts, xmin, xmax, ymin, ymax):
    """Sutherland-Hodgman 多边形矩形精确裁剪（100% 后端无关，零 clip_path 异常）。"""
    def _clip_edge(poly, inside_fn, intersect_fn):
        if not poly:
            return []
        out = []
        s = poly[-1]
        for e in poly:
            if inside_fn(e):
                if not inside_fn(s):
                    out.append(intersect_fn(s, e))
                out.append(e)
            elif inside_fn(s):
                out.append(intersect_fn(s, e))
            s = e
        return out

    def _ix(p1, p2, x0):
        t = (x0 - p1[0]) / (p2[0] - p1[0] + 1e-15)
        return (x0, p1[1] + t * (p2[1] - p1[1]))

    def _iy(p1, p2, y0):
        t = (y0 - p1[1]) / (p2[1] - p1[1] + 1e-15)
        return (p1[0] + t * (p2[0] - p1[0]), y0)

    poly = list(pts)
    poly = _clip_edge(poly, lambda p: p[0] >= xmin, lambda a, b: _ix(a, b, xmin))
    poly = _clip_edge(poly, lambda p: p[0] <= xmax, lambda a, b: _ix(a, b, xmax))
    poly = _clip_edge(poly, lambda p: p[1] >= ymin, lambda a, b: _iy(a, b, ymin))
    poly = _clip_edge(poly, lambda p: p[1] <= ymax, lambda a, b: _iy(a, b, ymax))
    return poly


def _draw_pattern_square(ax, x, y, w, h, kind="V", lw=0.45, color="#0A0A0A", bg="#FFFFFF", zorder=5):
    """在 fig-overlay axes 上绘制精确黑白光栅/棋盘图案（V/A/C/D/noise）。"""
    rect = Rectangle((x, y), w, h, facecolor=bg, edgecolor=color, linewidth=lw, zorder=zorder)
    ax.add_patch(rect)

    if kind == "V":  # 竖直条纹（B）
        n = 5
        sw = w / (2 * n)
        for i in range(n):
            ax.add_patch(Rectangle((x + i * 2 * sw + sw * 0.15, y), sw * 0.92, h,
                                   facecolor=color, edgecolor="none", zorder=zorder + 1))
    elif kind in ("C", "A"):  # 斜条纹（C: 左上->右下, A: 左下->右上），严格解析裁剪
        step = 0.22
        for t in np.arange(-1.2, 2.0, step):
            if kind == "C":
                raw = [
                    (x + t * w, y + h),
                    (x + (t + 0.105) * w, y + h),
                    (x + (t + 1.105) * w, y),
                    (x + (t + 1.0) * w, y),
                ]
            else:
                raw = [
                    (x + t * w, y),
                    (x + (t + 0.105) * w, y),
                    (x + (t + 1.105) * w, y + h),
                    (x + (t + 1.0) * w, y + h),
                ]
            clipped = _clip_polygon_to_rect(raw, xmin=x, xmax=x+w, ymin=y, ymax=y+h)
            if len(clipped) >= 3:
                ax.add_patch(Polygon(clipped, facecolor=color, edgecolor="none", zorder=zorder + 1))
        # 重描边框防止被条纹压模糊
        ax.add_patch(Rectangle((x, y), w, h, facecolor="none", edgecolor=color, linewidth=lw, zorder=zorder + 2))
    elif kind == "D":  # 菱形/点阵格（D）
        nx, ny = 8, 8
        cw, ch = w / nx, h / ny
        for ix in range(nx):
            for iy in range(ny):
                if (ix + iy) % 2 == 0:
                    ax.add_patch(Rectangle((x + ix * cw, y + iy * ch), cw, ch,
                                           facecolor="#2B2B2B", edgecolor="none", zorder=zorder + 1))
                else:
                    ax.add_patch(Rectangle((x + ix * cw, y + iy * ch), cw, ch,
                                           facecolor="#D8D8D8", edgecolor="none", zorder=zorder + 1))
        ax.add_patch(Rectangle((x, y), w, h, facecolor="none", edgecolor=color, linewidth=lw, zorder=zorder + 2))
    elif kind == "distractor_dots":
        rng = np.random.RandomState(11)
        ax.add_patch(Rectangle((x, y), w, h, facecolor="#B8B9BC", edgecolor="none", zorder=zorder))
        for _ in range(9):
            cx = x + rng.uniform(0.14, 0.86) * w
            cy = y + rng.uniform(0.20, 0.80) * h
            rx = rng.uniform(0.06, 0.13) * w
            ry = rng.uniform(0.12, 0.24) * h
            col = "#1E1E1E" if rng.rand() < 0.5 else "#EFEFEF"
            ax.add_patch(Ellipse((cx, cy), 2 * rx, 2 * ry, facecolor=col, edgecolor="none", zorder=zorder + 1))
    elif kind == "distractor_lines":
        ax.add_patch(Rectangle((x, y), w, h, facecolor="#C8C9CC", edgecolor="none", zorder=zorder))
        rng = np.random.RandomState(22)
        for iy in np.linspace(0.08, 0.92, 9):
            col = "#222222" if rng.rand() < 0.55 else "#F4F4F4"
            ax.plot([x, x + w], [y + iy * h, y + iy * h], color=col, lw=0.75, zorder=zorder + 1)
    elif kind == "distractor_check":
        nx, ny = 4, 4
        cw, ch = w / nx, h / ny
        vals = [
            [0.15, 0.92, 0.40, 0.85],
            [0.85, 0.25, 0.90, 0.15],
            [0.35, 0.88, 0.12, 0.78],
            [0.92, 0.20, 0.75, 0.30],
        ]
        for ix in range(nx):
            for iy in range(ny):
                v = vals[iy][ix]
                ax.add_patch(Rectangle((x + ix * cw, y + iy * ch), cw, ch,
                                       facecolor=(v, v, v), edgecolor="none", zorder=zorder + 1))
    elif kind == "distractor_tri":
        ax.add_patch(Rectangle((x, y), w, h, facecolor="#9E9FA2", edgecolor="none", zorder=zorder))
        tris = [
            ([(0.0, 0.0), (0.35, 0.0), (0.2, 0.65)], "#F2F2F2"),
            ([(0.2, 0.65), (0.35, 0.0), (0.62, 0.5)], "#202020"),
            ([(0.35, 0.0), (0.8, 0.0), (0.62, 0.5)], "#C7C7C7"),
            ([(0.62, 0.5), (0.8, 0.0), (1.0, 0.7)], "#2A2A2A"),
            ([(0.0, 1.0), (0.55, 1.0), (0.2, 0.65)], "#333333"),
            ([(0.55, 1.0), (1.0, 1.0), (0.72, 0.55)], "#EAEAEA"),
        ]
        for pts, col in tris:
            ax.add_patch(Polygon([(x + px * w, y + py * h) for px, py in pts],
                                 facecolor=col, edgecolor="none", zorder=zorder + 1))


def _draw_track(ax, x0, y0, width, height, highlight_idx=(4,), theme=None,
                label_fs=7.0, sub_fs=6.5, show_labels=True):
    """绘制 4 节点通道轨道及 1-4 标记与干扰纹理块。"""
    ax.add_patch(Rectangle((x0, y0), width, height, facecolor=theme["track"], edgecolor="none", zorder=2))
    pos_fracs = [0.108, 0.363, 0.618, 0.873]
    patterns = ["A", "V", "A", "V"]
    letters = ["A", "B", "A", "B"]
    sq_w = width * 0.044
    sq_h = height * 0.99
    sq_y = y0 - (sq_h - height) * 0.5

    # 高亮区域
    for idx in highlight_idx:
        cx = x0 + pos_fracs[idx - 1] * width
        ax.add_patch(Rectangle((cx - sq_w * 0.85, y0 - height * 0.45),
                               sq_w * 1.70, height * 1.92,
                               facecolor=theme["box_hi"], edgecolor="none", zorder=1))

    # 节点图案与文字
    for i, (pf, pat, lt) in enumerate(zip(pos_fracs, patterns, letters), start=1):
        cx = x0 + pf * width
        _draw_pattern_square(ax, cx - sq_w * 0.5, sq_y, sq_w, sq_h, kind=pat, lw=0.45, zorder=4)
        if show_labels:
            ax.text(cx, y0 + height + height * 0.14, str(i), ha="center", va="bottom",
                    fontsize=label_fs, color="#111111", zorder=6)
            ax.text(cx, y0 - height * 0.14, lt, ha="center", va="top",
                    fontsize=sub_fs, color="#111111", zorder=6)

    # 干扰纹理块
    d_kinds = ["distractor_dots", "distractor_lines", "distractor_check", "distractor_tri"]
    d_fracs = [0.235, 0.490, 0.745, 0.970]
    dw = width * 0.042
    dh = height * 0.87
    dy = y0 + (height - dh) * 0.5
    for df, dk in zip(d_fracs, d_kinds):
        cx = x0 + df * width
        _draw_pattern_square(ax, cx - dw * 0.5, dy, dw, dh, kind=dk, lw=0.0, zorder=3)

    return pos_fracs, sq_w


def _draw_corridor_rig(ax, x0, y0, w, h):
    """在 panel a 左上角绘制双侧光栅投影台与滚筒载体（去物种化几何实验装置）。"""
    # 左翼投影屏（透视四边形）
    left_wall = Polygon([
        (x0, y0), (x0 + 0.44 * w, y0 + 0.24 * h),
        (x0 + 0.44 * w, y0 + 0.88 * h), (x0, y0 + 0.98 * h),
    ], facecolor="#FFFFFF", edgecolor="#202020", linewidth=0.8, zorder=3)
    ax.add_patch(left_wall)
    for k in range(5):
        t0 = k * 0.19 + 0.04
        t1 = t0 + 0.095
        xb0, xb1 = x0 + t0 * 0.44 * w, x0 + t1 * 0.44 * w
        yb0_lo, yb1_lo = y0 + t0 * 0.24 * h, y0 + t1 * 0.24 * h
        yb0_hi, yb1_hi = y0 + (0.98 - 0.10 * t0) * h, y0 + (0.98 - 0.10 * t1) * h
        ax.add_patch(Polygon([(xb0, yb0_lo), (xb1, yb1_lo), (xb1, yb1_hi), (xb0, yb0_hi)],
                             facecolor="#151515", edgecolor="none", zorder=4))

    # 右翼投影屏
    right_wall = Polygon([
        (x0 + 0.56 * w, y0 + 0.24 * h), (x0 + w, y0),
        (x0 + w, y0 + 0.98 * h), (x0 + 0.56 * w, y0 + 0.88 * h),
    ], facecolor="#FFFFFF", edgecolor="#202020", linewidth=0.8, zorder=3)
    ax.add_patch(right_wall)
    for k in range(5):
        t0 = k * 0.19 + 0.04
        t1 = t0 + 0.095
        xb0 = x0 + (0.56 + t0 * 0.44) * w
        xb1 = x0 + (0.56 + t1 * 0.44) * w
        yb0_lo = y0 + (0.24 - t0 * 0.24) * h
        yb1_lo = y0 + (0.24 - t1 * 0.24) * h
        yb0_hi = y0 + (0.88 + 0.10 * t0) * h
        yb1_hi = y0 + (0.88 + 0.10 * t1) * h
        ax.add_patch(Polygon([(xb0, yb0_lo), (xb1, yb1_lo), (xb1, yb1_hi), (xb0, yb0_hi)],
                             facecolor="#151515", edgecolor="none", zorder=4))

    # 底部圆柱滚筒（简化几何转台）
    cyl_body = FancyBboxPatch(
        (x0 + 0.36 * w, y0 + 0.02 * h), 0.28 * w, 0.34 * h,
        boxstyle="round,pad=0.0,rounding_size=0.008",
        facecolor="#F3F3F3", edgecolor="#222222", linewidth=0.85, zorder=5
    )
    ax.add_patch(cyl_body)
    ax.add_patch(Ellipse((x0 + 0.40 * w, y0 + 0.19 * h), 0.10 * w, 0.32 * h,
                         facecolor="#E5E5E5", edgecolor="#222222", linewidth=0.8, zorder=6))
    ax.add_patch(Ellipse((x0 + 0.60 * w, y0 + 0.19 * h), 0.10 * w, 0.32 * h,
                         facecolor="#FFFFFF", edgecolor="#222222", linewidth=0.8, zorder=6))
    # 顶部小型传感器块（替代生物对象）
    ax.add_patch(FancyBboxPatch(
        (x0 + 0.44 * w, y0 + 0.34 * h), 0.12 * w, 0.16 * h,
        boxstyle="round,pad=0.0,rounding_size=0.004",
        facecolor="#CFCFCF", edgecolor="#202020", linewidth=0.8, zorder=7
    ))
    ax.plot([x0 + 0.50 * w, x0 + 0.50 * w], [y0 + 0.50 * h, y0 + 0.72 * h],
            color="#202020", lw=1.0, zorder=8)
    ax.add_patch(Circle((x0 + 0.50 * w, y0 + 0.42 * h), 0.025 * w,
                        facecolor="#555555", edgecolor="none", zorder=8))


def _make_trace_data(kind, seed=0):
    rng = np.random.RandomState(seed)
    from scipy.interpolate import PchipInterpolator
    t = np.linspace(-2.5, 5.25, 155)
    knots = [-2.5, -2, -1.1, -0.3, 0, 0.45, 1, 1.8, 2.1, 2.8, 3.6, 4.6, 5.25]
    peaks = {"A1": (.62, .65), "B2": (.60, .63), "A3": (.65, .68),
             "C4_main": (.47, 1.22), "C2_g": (.55, 1.15), "C3_g": (.56, 1.08),
             "C4_l": (.56, 1.06), "D4_l": (.58, 1.18)}
    def signal(amp):
        profile = np.array([0, 0, 0, 0, .035, .60, .82, .95, 1, .51, .25, .17, .08])
        if kind in ("C4_main", "C4_l"):
            profile[5:9] = [.84, .96, .99, .95] if amp > .6 else [.49, .57, .71, 1]
        if kind == "B2":
            profile[5:9] = [.76, .94, 1, .92]
        base = np.array([.06, .14, .07, -.018, -.005, 0, 0, 0, 0, -.015, .045, .04, 0])
        y = PchipInterpolator(knots, base + amp * profile)(t)
        y += gaussian_filter(rng.normal(0, .021, len(t)), sigma=1.8)
        return y, .023 + np.maximum(0, y) * .113
    exp_m, exp_s = signal(peaks[kind][0])
    unexp_m, unexp_s = signal(peaks[kind][1])
    return t, exp_m, unexp_m, exp_s, unexp_s


def _plot_trace(fig, rect, title, kind, n_text, p_text, theme, seed=0,
                ylim=(-0.15, 1.38), title_x=0.45, stat_xy=(0.98, 0.88)):
    ax = fig.add_axes(rect)
    t, exp_m, unexp_m, exp_s, unexp_s = _make_trace_data(kind, seed=seed)
    ax.axvline(0.0, color="#6E6E6F", linestyle="--", linewidth=0.85, zorder=1)
    ax.fill_between(t, exp_m - exp_s, exp_m + exp_s, color=theme["exp"], alpha=0.20, lw=0, zorder=2)
    ax.fill_between(t, unexp_m - unexp_s, unexp_m + unexp_s, color=theme["unexp"], alpha=0.22, lw=0, zorder=3)
    ax.plot(t, exp_m, color=theme["exp"], lw=1.25, zorder=4)
    ax.plot(t, unexp_m, color=theme["unexp"], lw=1.25, zorder=5)

    ax.set_xlim(t[0], t[-1])
    ax.set_ylim(*ylim)
    ax.axis("off")
    if title:
        ax.text(title_x, 1.03, title, transform=ax.transAxes, ha="center", va="bottom",
                fontsize=8.2, color="#111111")
    if n_text:
        ax.text(stat_xy[0], stat_xy[1], f"{n_text}\n{p_text}", transform=ax.transAxes,
                ha="right", va="top", fontsize=7.0, color="#111111", linespacing=1.28)
    return ax


def _make_gaussian_blob(ax, centers, covs, weights, theme, draw_diag=True):
    """绘制柔和的高斯二维密度示意云（实验 1 / 实验 2 理论模型）。"""
    xs = np.linspace(0, 1, 140)
    ys = np.linspace(0, 1, 140)
    X, Y = np.meshgrid(xs, ys)
    Z = np.zeros_like(X)
    pos = np.dstack((X, Y))
    for mu, cov, w in zip(centers, covs, weights):
        mu = np.asarray(mu)
        inv_c = np.linalg.inv(np.asarray(cov))
        diff = pos - mu
        expo = -0.5 * np.einsum("...i,ij,...j->...", diff, inv_c, diff)
        Z += w * np.exp(expo)
    Z = Z / (np.max(Z) + 1e-9)
    Z = np.clip(Z, 0.0, 1.0)
    ax.imshow(Z, origin="lower", extent=[0, 1, 0, 1], cmap=theme["blob_cmap"],
              vmin=0.0, vmax=1.08, aspect="auto", zorder=1)
    if draw_diag:
        ax.plot([0, 1], [0, 1], color="#6E6E6F", linestyle="--", lw=0.75, zorder=3)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.85)
        ax.spines[sp].set_color("#181818")


def _draw_exp_schematic(ov, x0, y0, w, h, row_pairs, header_l="预期\n输入", header_r="实际\n异常输入"):
    """绘制实验 1 / 实验 2 左侧的预期-异常图案对比示意图。"""
    sw = w * 0.29
    sh = h * 0.207
    x_l = x0 + 0.02 * w
    x_r = x0 + 0.58 * w
    ov.text(x_l + sw * 0.5, y0 + h * 0.752, header_l, ha="center", va="bottom",
            fontsize=6.9, color="#111111", linespacing=1.18)
    ov.text(x_r + sw * 0.5, y0 + h * 0.752, header_r, ha="center", va="bottom",
            fontsize=6.9, color="#111111", linespacing=1.18)

    y_positions = [y0 + 0.365 * h, y0 + 0.00 * h]
    for (p1, l1, p2, l2), yy in zip(row_pairs, y_positions):
        ov.text(x_l + sw * 0.5, yy + sh + 0.0007, l1, ha="center", va="bottom",
                fontsize=7.0, color="#111111")
        ov.text(x_r + sw * 0.5, yy + sh + 0.0007, l2, ha="center", va="bottom",
                fontsize=7.0, color="#111111")
        _draw_pattern_square(ov, x_l, yy, sw, sh, kind=p1, lw=0.5, zorder=5)
        _draw_pattern_square(ov, x_r, yy, sw, sh, kind=p2, lw=0.5, zorder=5)
        arr = FancyArrowPatch(
            (x_l + sw + 0.005, yy + sh * 0.5),
            (x_r - 0.005, yy + sh * 0.5),
            arrowstyle="<->", mutation_scale=7.5, lw=0.95, color="#1A1A1A", zorder=6
        )
        ov.add_patch(arr)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    theme = _get_theme()

    # 参考图尺寸: 1418 x 1738, AR = 0.81588
    fig = plt.figure(figsize=(8.25, 10.112), facecolor="#FFFFFF")

    # 全局叠加画布（用于流程图、轨道、表格、连接虚线与 panel 标签）
    ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="none")
    ov.set_xlim(0.0, 1.0)
    ov.set_ylim(0.0, 1.0)
    ov.axis("off")

    # =========================================================================
    # Panel A: 通道范式示意图 + 训练时间线 + C 工况放大表
    # =========================================================================
    ov.text(0.012, 0.985, "a", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    track_a_x, track_a_y, track_a_w, track_a_h = 0.115, 0.954, 0.495, 0.019
    pos_a, sq_a = _draw_track(ov, track_a_x, track_a_y, track_a_w, track_a_h,
                              highlight_idx=(4,), theme=theme, label_fs=7.2, sub_fs=6.8)

    # 左上实验台图标
    _draw_corridor_rig(ov, 0.028, 0.865, 0.115, 0.072)

    # 左下训练周期时间线
    ov.add_patch(Rectangle((0.032, 0.822), 0.014, 0.012, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.75))
    ov.text(0.052, 0.828, "训练", fontsize=7.0, va="center", ha="left", color="#111111")
    ov.add_patch(Rectangle((0.032, 0.805), 0.014, 0.012, facecolor=theme["track"], edgecolor="#1A1A1A", lw=0.75))
    ov.text(0.052, 0.811, "C 工况", fontsize=7.0, va="center", ha="left", color="#111111")
    for d in range(6):
        dx = 0.028 + d * 0.0175
        col = theme["track"] if d == 5 else "#FFFFFF"
        ov.add_patch(Rectangle((dx, 0.783), 0.0175, 0.012, facecolor=col, edgecolor="#1A1A1A", lw=0.75))
        ov.text(dx + 0.00875, 0.779, str(d + 1), fontsize=6.6, ha="center", va="top", color="#111111")
    ov.text(0.0805, 0.761, "天数", fontsize=7.0, ha="center", va="top", color="#111111")

    # 放大连接多边形（位置 4 -> 表格）
    c4x = track_a_x + pos_a[3] * track_a_w
    tbl_x0, tbl_y0, tbl_w, tbl_h = 0.215, 0.762, 0.395, 0.155
    ov.add_patch(Polygon([
        (c4x - sq_a * 0.85, track_a_y - track_a_h * 0.45),
        (c4x + sq_a * 0.85, track_a_y - track_a_h * 0.45),
        (tbl_x0 + tbl_w, tbl_y0 + tbl_h),
        (tbl_x0, tbl_y0 + tbl_h),
    ], facecolor="none", edgecolor="#818181", ls=(0, (2, 2)), lw=0.68, zorder=1))

    # 表格 3 列: Block 1 | Block 2 Early | Block 2 Late
    c1w = tbl_w * 0.41
    c2w = tbl_w * 0.295
    c3w = tbl_w - c1w - c2w
    col_xs = [tbl_x0, tbl_x0 + c1w + 0.004, tbl_x0 + c1w + c2w + 0.008]
    col_ws = [c1w - 0.002, c2w - 0.002, c3w - 0.008]

    # 表头背景与区块划分
    ov.add_patch(Rectangle((tbl_x0, tbl_y0), c1w - 0.002, tbl_h, facecolor=theme["box"], edgecolor="none", zorder=2))
    ov.add_patch(Rectangle((col_xs[1], tbl_y0), tbl_x0 + tbl_w - col_xs[1], tbl_h, facecolor=theme["box"], edgecolor="none", zorder=2))
    # 白色横分隔线
    ov.plot([tbl_x0, tbl_x0 + tbl_w], [tbl_y0 + tbl_h * 0.77, tbl_y0 + tbl_h * 0.77], color="#FFFFFF", lw=1.2, zorder=4)
    ov.plot([tbl_x0, tbl_x0 + tbl_w], [tbl_y0 + tbl_h * 0.56, tbl_y0 + tbl_h * 0.56], color="#FFFFFF", lw=1.2, zorder=4)
    ov.plot([col_xs[2], col_xs[2]], [tbl_y0, tbl_y0 + tbl_h * 0.77], color="#FFFFFF", lw=1.0, zorder=4)

    # 行标签（左侧）
    ov.text(tbl_x0 - 0.008, tbl_y0 + tbl_h * 0.88, "区块", ha="right", va="center", fontsize=7.5, color="#111111")
    ov.text(tbl_x0 - 0.008, tbl_y0 + tbl_h * 0.69, "试次", ha="right", va="center", fontsize=7.5, color="#111111")
    ov.text(tbl_x0 - 0.008, tbl_y0 + tbl_h * 0.28, "C\n工况", ha="right", va="center", fontsize=7.5, color="#111111", linespacing=1.2)

    # 区块标题
    ov.text(col_xs[0] + col_ws[0] * 0.5, tbl_y0 + tbl_h * 0.88, "1", ha="center", va="center", fontsize=7.8, color="#111111")
    ov.text(col_xs[1] + (tbl_x0 + tbl_w - col_xs[1]) * 0.5, tbl_y0 + tbl_h * 0.915, "2", ha="center", va="center", fontsize=7.8, color="#111111")
    ov.text(col_xs[1] + col_ws[1] * 0.5, tbl_y0 + tbl_h * 0.815, "前期", ha="center", va="center", fontsize=7.0, color="#111111")
    ov.text(col_xs[2] + col_ws[2] * 0.5, tbl_y0 + tbl_h * 0.815, "后期", ha="center", va="center", fontsize=7.0, color="#111111")

    # 试次文字
    ov.text(col_xs[0] + col_ws[0] * 0.5, tbl_y0 + tbl_h * 0.70, "160", ha="center", va="center", fontsize=7.4, color="#111111")
    ov.text(col_xs[0] + col_ws[0] * 0.5, tbl_y0 + tbl_h * 0.615, "C4（异常）", ha="center", va="center", fontsize=6.7, color="#111111")
    ov.text(col_xs[1] + col_ws[1] * 0.5, tbl_y0 + tbl_h * 0.70, "20", ha="center", va="center", fontsize=7.4, color="#111111")
    ov.text(col_xs[1] + col_ws[1] * 0.5, tbl_y0 + tbl_h * 0.615, "C4", ha="center", va="center", fontsize=6.8, color="#111111")
    ov.text(col_xs[2] + col_ws[2] * 0.5, tbl_y0 + tbl_h * 0.70, "20", ha="center", va="center", fontsize=7.4, color="#111111")
    ov.text(col_xs[2] + col_ws[2] * 0.5, tbl_y0 + tbl_h * 0.615, "C4（预期）", ha="center", va="center", fontsize=6.7, color="#111111")

    # 单元格图案
    ps = 0.073
    ph = ps * 0.585 / 1.2257
    # Col 1: 10% C4 over 90% B4
    c1_cx = col_xs[0] + col_ws[0] * 0.5
    ov.text(c1_cx, tbl_y0 + tbl_h * 0.474, "10%", ha="center", va="bottom", fontsize=6.9, color="#111111")
    _draw_pattern_square(ov, c1_cx - ps * 0.68, tbl_y0 + tbl_h * 0.18, ps * 0.90, ph * 0.90, kind="V", lw=0.5, zorder=5)
    _draw_pattern_square(ov, c1_cx - ps * 0.14, tbl_y0 + tbl_h * 0.275, ps * 0.90, ph * 0.90, kind="C", lw=0.5, zorder=6)
    ov.text(c1_cx, tbl_y0 + tbl_h * 0.165, "90%", ha="center", va="top", fontsize=6.7, color="#111111")
    ov.text(c1_cx, tbl_y0 + tbl_h * 0.010, "B4（预期）", ha="center", va="bottom", fontsize=6.6, color="#111111")

    # Col 2 Early: 100% C4
    c2_cx = col_xs[1] + col_ws[1] * 0.5
    ov.text(c2_cx, tbl_y0 + tbl_h * 0.474, "100%", ha="center", va="bottom", fontsize=6.9, color="#111111")
    _draw_pattern_square(ov, c2_cx - ps * 0.47, tbl_y0 + tbl_h * 0.275, ps * 0.94, ph * 0.94, kind="C", lw=0.5, zorder=5)

    # Col 3 Late: 100% C4
    c3_cx = col_xs[2] + col_ws[2] * 0.5
    ov.text(c3_cx, tbl_y0 + tbl_h * 0.474, "100%", ha="center", va="bottom", fontsize=6.9, color="#111111")
    _draw_pattern_square(ov, c3_cx - ps * 0.47, tbl_y0 + tbl_h * 0.275, ps * 0.94, ph * 0.94, kind="C", lw=0.5, zorder=5)

    # =========================================================================
    # Panel B: 光学采集示意图（完全脱敏）
    # =========================================================================
    ov.text(0.655, 0.985, "b", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    # 激光束（绿色倒三角）
    ov.add_patch(Polygon([(0.728, 0.980), (0.788, 0.980), (0.758, 0.907)],
                         facecolor=theme["green_light"], edgecolor="none", alpha=0.55, zorder=1))
    ov.add_patch(Polygon([(0.742, 0.953), (0.774, 0.953), (0.758, 0.907)],
                         facecolor=theme["green"], edgecolor="none", alpha=0.32, zorder=2))
    # 透镜框
    ov.add_patch(Rectangle((0.726, 0.956), 0.064, 0.025, facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.9, zorder=4))
    ov.add_patch(Polygon([(0.734, 0.956), (0.782, 0.956), (0.771, 0.946), (0.745, 0.946)],
                         facecolor="#FFFFFF", edgecolor="#1A1A1A", lw=0.9, zorder=4))
    ov.plot([0.745, 0.771], [0.943, 0.943], color="#1A1A1A", lw=0.85, zorder=4)
    ov.text(0.796, 0.968, "930 nm", fontsize=7.5, va="center", ha="left", color="#111111")

    # 传感器弧层（脱敏标注）
    arc1 = Arc((0.758, 0.914), 0.145, 0.042, theta1=38, theta2=142, color="#1A1A1A", lw=0.95, zorder=3)
    arc2 = Arc((0.758, 0.848), 0.123, 0.042, theta1=38, theta2=142, color="#1A1A1A", lw=0.95, zorder=3)
    ov.add_patch(arc1)
    ov.add_patch(arc2)
    ov.text(0.706, 0.932, "S1", fontsize=7.4, ha="right", va="bottom", color="#111111")
    ov.text(0.688, 0.893, "L2/3", fontsize=7.4, ha="right", va="center", color="#111111")
    ov.text(0.758, 0.873, "光学传感阵列", fontsize=7.2, ha="center", va="bottom", color="#111111")

    # 正/负响应节点散点
    rng_b = np.random.RandomState(5)
    tri_pts = [(0.732, 0.896), (0.746, 0.903), (0.755, 0.895), (0.768, 0.906),
               (0.778, 0.894), (0.790, 0.901), (0.738, 0.910)]
    for tx, ty in tri_pts:
        ov.plot(tx, ty, marker="^", markersize=5.2, color=theme["green"],
                markeredgecolor=theme["green"], linestyle="none", zorder=5)
    circ_pts = [(0.761, 0.902), (0.783, 0.906)]
    for cx, cy in circ_pts:
        ov.plot(cx, cy, marker="o", markersize=4.6, color=theme["green"],
                markeredgecolor=theme["green"], linestyle="none", zorder=5)

    # 图例
    ov.text(0.848, 0.946, "节点：", fontsize=7.5, ha="left", va="center", color="#111111")
    ov.plot(0.856, 0.930, marker="^", markersize=5.2, color=theme["green"], linestyle="none", zorder=5)
    ov.text(0.869, 0.930, "正响应", fontsize=7.4, ha="left", va="center", color="#111111")
    ov.plot(0.856, 0.913, marker="o", markersize=4.6, color=theme["green"], linestyle="none", zorder=5)
    ov.text(0.869, 0.913, "负响应", fontsize=7.4, ha="left", va="center", color="#111111")

    # =========================================================================
    # Panel C: 4 个位置的响应曲线（A1, B2, A3, C4）
    # =========================================================================
    ov.text(0.012, 0.747, "c", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    c_specs = [
        ("A1", "A1", "n = 158", "P = 0.48", 101),
        ("B2", "B2", "n = 125", "P = 0.27", 102),
        ("A3", "A3", "n = 146", "P = 0.23", 103),
        ("C4", "C4_main", "n = 644", r"$P < 10^{-4}$", 104),
    ]
    cw_tr = 0.118
    cx_starts = [0.018, 0.166, 0.314, 0.462]
    for sx, (lbl, knd, nt, pt, sd) in zip(cx_starts, c_specs):
        _plot_trace(fig, [sx, 0.645, cw_tr, 0.064], lbl, knd, nt, pt, theme, seed=sd,
                    ylim=(-0.15, 1.38), title_x=0.35, stat_xy=(1.16, 0.98))

    # Panel C 比例尺（位于 C4 右侧）
    sc_x0 = 0.589
    sc_y0 = 0.646
    # 横线 2 s (宽度 = 2/4 * cw_tr = 0.059)
    ov.plot([sc_x0, sc_x0 + cw_tr * 0.26], [sc_y0, sc_y0], color="#111111", lw=1.15)
    ov.text(sc_x0 + cw_tr * 0.13, sc_y0 - 0.005, "2 s", ha="center", va="top", fontsize=7.0, color="#111111")
    # 竖线 1 标准化 ΔS/S (高度 = 1.0 / 1.53 * 0.082 = 0.0536)
    sc_h = (1.0 / 1.53) * 0.082
    ov.plot([sc_x0 + cw_tr * 0.26, sc_x0 + cw_tr * 0.26], [sc_y0, sc_y0 + sc_h], color="#111111", lw=1.15)
    ov.text(sc_x0 + cw_tr * 0.30, sc_y0 + sc_h * 0.5, "1 标准化 ΔS/S",
            ha="left", va="center", fontsize=6.9, color="#111111", rotation=90)

    # Panel C 共享图例
    ov.plot([0.118, 0.132], [0.632, 0.632], color=theme["exp"], lw=1.5)
    ov.text(0.138, 0.632, "含预期 C4 的遍历", ha="left", va="center", fontsize=7.4, color="#111111")
    ov.plot([0.335, 0.349], [0.632, 0.632], color=theme["unexp"], lw=1.5)
    ov.text(0.355, 0.632, "含异常 C4 的遍历", ha="left", va="center", fontsize=7.4, color="#111111")

    # =========================================================================
    # Panel D: 试次衰减曲线（区块 1 / 区块 2 前期 / 区块 2 后期）
    # =========================================================================
    ov.text(0.665, 0.878, "d", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ax_d = fig.add_axes([0.728, 0.656, 0.252, 0.198])
    ax_d.axvspan(0.2, 8.5, color=theme["block1"], lw=0, zorder=0)
    ax_d.axvspan(8.5, 18.5, color="#FFFFFF", lw=0, zorder=0)
    ax_d.axvspan(18.5, 28.8, color=theme["block2_late"], lw=0, zorder=0)

    rng_d = np.random.RandomState(42)
    tx = np.arange(1, 29)
    # C4: 区块 1 快速指数衰减，区块 2 稳定低平台
    c4_y = np.concatenate([
        np.array([1.68, 1.48, 1.27, 1.02, 0.90, 0.83, 0.97, 0.81]),
        np.array([0.56, 0.47, 0.52, 0.41, 0.40, 0.41, 0.39, 0.32, 0.36, 0.37]),
        np.array([0.28, 0.31, 0.39, 0.31, 0.34, 0.37, 0.39, 0.41, 0.42, 0.36]),
    ])
    c4_err = np.concatenate([
        np.array([0.18, 0.16, 0.14, 0.11, 0.11, 0.12, 0.10, 0.09]),
        np.full(10, 0.075), np.full(10, 0.072),
    ])
    # A3: 全程平稳
    a3_y = 0.56 + gaussian_filter(rng_d.normal(0, 0.07, 28), sigma=0.7)
    a3_y[8:15] -= 0.12
    a3_err = np.full(28, 0.11)

    ax_d.errorbar(tx, a3_y, yerr=a3_err, color=theme["light"], marker="o", markersize=3.9,
                  markerfacecolor="#FFFFFF", markeredgecolor=theme["light"], markeredgewidth=0.9,
                  lw=0.95, elinewidth=0.75, capsize=0, label="A3 (n = 146)", zorder=2)
    ax_d.errorbar(tx, c4_y, yerr=c4_err, color=theme["dark"], marker="o", markersize=3.9,
                  markerfacecolor=theme["dark"], markeredgecolor=theme["dark"], markeredgewidth=0.7,
                  lw=1.05, elinewidth=0.85, capsize=0, label="C4 (n = 644)", zorder=3)

    ax_d.text(4.35, 2.38, "区块 1", ha="center", va="top", fontsize=7.6, color="#111111")
    ax_d.text(13.5, 2.38, "区块 2\n前期", ha="center", va="top", fontsize=7.4, color="#111111", linespacing=1.15)
    ax_d.text(23.65, 2.38, "区块 2\n后期", ha="center", va="top", fontsize=7.4, color="#111111", linespacing=1.15)

    ax_d.set_xlim(0.2, 28.8)
    ax_d.set_ylim(0.0, 2.5)
    ax_d.set_xticks([1, 8, 19, 28])
    ax_d.set_xticklabels(["1–2", "15–16", "37–38", "55–56"], fontsize=7.1)
    ax_d.set_yticks([0, 1, 2, 2.5])
    ax_d.set_yticklabels(["0", "1", "2", "2.5"], fontsize=7.1)
    ax_d.set_xlabel("试次", fontsize=7.8, labelpad=3)
    ax_d.set_ylabel("输入响应强度\n(标准化 ΔS/S)", fontsize=7.6, labelpad=3)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.85)
    ax_d.spines["bottom"].set_linewidth(0.85)
    ax_d.tick_params(length=2.8, width=0.8, pad=2)
    handles, labels = ax_d.get_legend_handles_labels()
    ax_d.legend(handles[::-1], labels[::-1], frameon=False, fontsize=7.0,
                loc="upper right", bbox_to_anchor=(0.98, 0.70), handlelength=1.6, labelspacing=0.35)

    # =========================================================================
    # Panel E: 实验 1 理论模型
    # =========================================================================
    ov.text(0.012, 0.601, "e", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ov.text(0.28, 0.595, "实验 1", fontsize=8.8, ha="center", va="top", color="#111111")
    _draw_exp_schematic(
        ov, 0.012, 0.463, 0.145, 0.112,
        [("V", "B", "C", "C"), ("A", "A", "C", "C")],
    )
    ax_e1 = fig.add_axes([0.226, 0.464, 0.092, 0.075])
    _make_gaussian_blob(ax_e1, [(0.24, 0.53), (0.53, 0.24)], [[[0.008, 0.0], [0.0, 0.040]], [[0.040, 0.0], [0.0, 0.008]]], [1.0, 1.0], theme)
    ax_e1.set_title("实际与预期的\n偏差内容", fontsize=7.1, pad=4, color="#111111", linespacing=1.18)
    ax_e1.set_ylabel("对异常 C 的响应\n(预期为 A)", fontsize=7.1, labelpad=4, color="#111111")

    ax_e2 = fig.add_axes([0.376, 0.464, 0.092, 0.075])
    _make_gaussian_blob(ax_e2, [(0.48, 0.48)], [[[0.036, 0.026], [0.026, 0.036]]], [1.0], theme)
    ax_e2.set_title("非特异性异常信号\n或放大感知响应", fontsize=7.1, pad=4, color="#111111", linespacing=1.18)

    ov.text(0.348, 0.454, "对异常 C 的响应 (预期为 B)", ha="center", va="top", fontsize=7.3, color="#111111")

    # =========================================================================
    # Panel J: 实验 2 理论模型
    # =========================================================================
    ov.text(0.536, 0.601, "j", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ov.text(0.835, 0.595, "实验 2", fontsize=8.8, ha="center", va="top", color="#111111")
    _draw_exp_schematic(
        ov, 0.551, 0.463, 0.145, 0.112,
        [("V", "B", "C", "C"), ("V", "B", "D", "D")],
    )
    ax_j1 = fig.add_axes([0.752, 0.464, 0.092, 0.075])
    _make_gaussian_blob(ax_j1, [(0.48, 0.48)], [[[0.036, 0.026], [0.026, 0.036]]], [1.0], theme)
    ax_j1.set_title("非特异性异常\n信号", fontsize=7.1, pad=4, color="#111111", linespacing=1.18)
    ax_j1.set_ylabel("异常 D − 预期 D", fontsize=7.2, labelpad=4, color="#111111")

    ax_j2 = fig.add_axes([0.886, 0.464, 0.092, 0.075])
    _make_gaussian_blob(
        ax_j2,
        [(0.28, 0.56), (0.56, 0.28)],
        [[[0.008, 0.0], [0.0, 0.040]], [[0.040, 0.0], [0.0, 0.008]]],
        [1.0, 1.0],
        theme,
    )
    ax_j2.set_title("放大感知\n响应", fontsize=7.1, pad=4, color="#111111", linespacing=1.18)
    ov.text(0.854, 0.454, "异常 C − 预期 C", ha="center", va="top", fontsize=7.3, color="#111111")

    # =========================================================================
    # Panel F: 实验 1 通道与双放大框
    # =========================================================================
    ov.text(0.012, 0.398, "f", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fx0, fy0, fw, fh = 0.04, 0.362, 0.252, 0.01
    pos_f, sq_f = _draw_track(ov, fx0, fy0, fw, fh, highlight_idx=(2, 3), theme=theme,
                              label_fs=6.8, sub_fs=6.3)

    for box_idx, (t_idx, lx0, lb_name, sub_lbl) in enumerate([
        (1, 0.014, "C2", "B2 95%"),
        (2, 0.165, "C3", "A3 95%"),
    ]):
        bw, bh = 0.138, 0.095
        by = 0.246
        cx_t = fx0 + pos_f[t_idx] * fw
        ov.add_patch(Polygon([
            (cx_t - sq_f * 0.85, fy0 - fh * 0.45),
            (cx_t + sq_f * 0.85, fy0 - fh * 0.45),
            (lx0 + bw, by + bh),
            (lx0, by + bh),
        ], facecolor="none", edgecolor="#818181", ls=(0, (2, 2)), lw=0.68, zorder=1))

        cw1 = bw * 0.40
        ov.add_patch(Rectangle((lx0, by), cw1 - 0.002, bh, facecolor=theme["box"], edgecolor="none", zorder=2))
        ov.add_patch(Rectangle((lx0 + cw1 + 0.002, by), bw - cw1 - 0.002, bh, facecolor=theme["box"], edgecolor="none", zorder=2))
        ov.plot([lx0, lx0 + bw], [by + bh * 0.72, by + bh * 0.72], color="#FFFFFF", lw=1.0, zorder=4)
        ov.plot([lx0 + cw1 + (bw - cw1) * 0.5, lx0 + cw1 + (bw - cw1) * 0.5],
                [by, by + bh * 0.72], color="#FFFFFF", lw=0.8, zorder=4)

        ov.text(lx0 + cw1 * 0.5, by + bh * 0.86, "1", ha="center", va="center", fontsize=6.6, color="#111111")
        ov.text(lx0 + cw1 + (bw - cw1) * 0.5, by + bh * 0.90, "2", ha="center", va="center", fontsize=6.6, color="#111111")
        ov.text(lx0 + cw1 + (bw - cw1) * 0.25, by + bh * 0.79, "前期", ha="center", va="center", fontsize=5.8, color="#111111")
        ov.text(lx0 + cw1 + (bw - cw1) * 0.75, by + bh * 0.79, "后期", ha="center", va="center", fontsize=5.8, color="#111111")

        sw_s = 0.025
        sh_s = sw_s * 0.65 / 1.2257
        # 列 1
        c1x = lx0 + cw1 * 0.5
        ov.text(c1x, by + bh * 0.60, f"{lb_name}\n5%", ha="center", va="center", fontsize=5.8, color="#111111", linespacing=1.08)
        pat_base = "V" if box_idx == 0 else "A"
        _draw_pattern_square(ov, c1x - sw_s * 0.72, by + bh * 0.19, sw_s * 0.80, sh_s * 0.80, kind=pat_base, lw=0.4, zorder=5)
        _draw_pattern_square(ov, c1x - sw_s * 0.12, by + bh * 0.305, sw_s * 0.80, sh_s * 0.80, kind="C", lw=0.4, zorder=6)
        ov.text(c1x, by + bh * 0.02, sub_lbl, ha="center", va="bottom", fontsize=5.6, color="#111111")
        # 列 2 Early & Late
        for j, fx_c in enumerate([0.25, 0.75]):
            cx_j = lx0 + cw1 + (bw - cw1) * fx_c
            ov.text(cx_j, by + bh * 0.60, f"{lb_name}\n100%", ha="center", va="center", fontsize=5.8, color="#111111", linespacing=1.08)
            _draw_pattern_square(ov, cx_j - sw_s * 0.42, by + bh * 0.23, sw_s * 0.84, sh_s * 0.84, kind="C", lw=0.4, zorder=5)

    # =========================================================================
    # Panel G: C2 & C3 响应曲线
    # =========================================================================
    ov.text(0.315, 0.398, "g", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ov.plot([0.345, 0.360], [0.401, 0.401], color=theme["unexp"], lw=1.45)
    ov.text(0.366, 0.401, "异常", fontsize=7.2, ha="left", va="center", color="#111111")
    ov.plot([0.345, 0.360], [0.385, 0.385], color=theme["exp"], lw=1.45)
    ov.text(0.366, 0.385, "预期", fontsize=7.2, ha="left", va="center", color="#111111")

    _plot_trace(fig, [0.324, 0.313, 0.112, 0.053], "C2", "C2_g", "n = 533", r"$P < 10^{-4}$",
                theme, seed=201, ylim=(-0.15, 1.38), title_x=0.36, stat_xy=(1.18, 1.00))
    _plot_trace(fig, [0.324, 0.237, 0.112, 0.055], "C3", "C3_g", "n = 533", r"$P < 10^{-4}$",
                theme, seed=202, ylim=(-0.15, 1.38), title_x=0.36, stat_xy=(1.18, 1.00))
    # 比例尺
    gx0, gy0 = 0.449, 0.230
    gw_sc = 0.030
    gh_sc = (1.0 / 1.53) * 0.056
    ov.plot([gx0, gx0 + gw_sc], [gy0, gy0], color="#111111", lw=1.05)
    ov.text(gx0 + gw_sc * 0.5, gy0 - 0.004, "2 s", ha="center", va="top", fontsize=6.6, color="#111111")
    ov.plot([gx0 + gw_sc, gx0 + gw_sc], [gy0, gy0 + gh_sc], color="#111111", lw=1.05)
    ov.text(gx0 + gw_sc + 0.006, gy0 + gh_sc * 0.55, "1 标准化 ΔS/S",
            ha="left", va="center", fontsize=6.5, color="#111111", rotation=90)

    # =========================================================================
    # Panel K: 实验 2 通道与 C/D 工况放大表
    # =========================================================================
    ov.text(0.505, 0.398, "k", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    kx0, ky0, kw, kh = 0.551, 0.375, 0.239, 0.01
    pos_k, sq_k = _draw_track(ov, kx0, ky0, kw, kh, highlight_idx=(4,), theme=theme,
                              label_fs=6.8, sub_fs=6.3)

    ktx, kty, ktw, kth = 0.612, 0.218, 0.182, 0.134
    ck4 = kx0 + pos_k[3] * kw
    ov.add_patch(Polygon([
        (ck4 - sq_k * 0.85, ky0 - kh * 0.45),
        (ck4 + sq_k * 0.85, ky0 - kh * 0.45),
        (ktx + ktw, kty + kth),
        (ktx, kty + kth),
    ], facecolor="none", edgecolor="#818181", ls=(0, (2, 2)), lw=0.68, zorder=1))

    kw1 = ktw * 0.40
    ov.add_patch(Rectangle((ktx, kty), kw1 - 0.002, kth, facecolor=theme["box"], edgecolor="none", zorder=2))
    ov.add_patch(Rectangle((ktx + kw1 + 0.002, kty), ktw - kw1 - 0.002, kth, facecolor=theme["box"], edgecolor="none", zorder=2))
    ov.plot([ktx, ktx + ktw], [kty + kth * 0.78, kty + kth * 0.78], color="#FFFFFF", lw=1.0, zorder=4)
    ov.plot([ktx, ktx + ktw], [kty + kth * 0.39, kty + kth * 0.39], color="#FFFFFF", lw=1.0, zorder=4)
    ov.plot([ktx + kw1 + (ktw - kw1) * 0.5, ktx + kw1 + (ktw - kw1) * 0.5],
            [kty, kty + kth * 0.78], color="#FFFFFF", lw=0.8, zorder=4)

    ov.text(ktx + kw1 * 0.5, kty + kth * 0.89, "1", ha="center", va="center", fontsize=6.7, color="#111111")
    ov.text(ktx + kw1 + (ktw - kw1) * 0.5, kty + kth * 0.92, "2", ha="center", va="center", fontsize=6.7, color="#111111")
    ov.text(ktx + kw1 + (ktw - kw1) * 0.25, kty + kth * 0.83, "前期", ha="center", va="center", fontsize=6.0, color="#111111")
    ov.text(ktx + kw1 + (ktw - kw1) * 0.75, kty + kth * 0.83, "后期", ha="center", va="center", fontsize=6.0, color="#111111")

    for r_idx, (r_lbl, pat_un, u_name) in enumerate([("C 工况", "C", "C4"), ("D 工况", "D", "D4")]):
        ry_base = kty + kth * (0.39 if r_idx == 0 else 0.0)
        rh = kth * 0.39
        ov.text(ktx - 0.008, ry_base + rh * 0.5, r_lbl, ha="right", va="center", fontsize=6.8, color="#111111")
        sw_k = 0.029
        sh_k = sw_k * 0.65 / 1.2257
        c1x = ktx + kw1 * 0.5
        ov.text(c1x, ry_base + rh * 0.86, f"{u_name} 10%", ha="center", va="center", fontsize=5.6, color="#111111")
        _draw_pattern_square(ov, c1x - sw_k * 0.72, ry_base + rh * 0.30, sw_k * 0.80, sh_k * 0.80, kind="V", lw=0.4, zorder=5)
        _draw_pattern_square(ov, c1x - sw_k * 0.08, ry_base + rh * 0.43, sw_k * 0.80, sh_k * 0.80, kind=pat_un, lw=0.4, zorder=6)
        ov.text(c1x, ry_base + rh * 0.012, "B4 90%", ha="center", va="bottom", fontsize=5.5, color="#111111")
        for fx_c in (0.25, 0.75):
            cx_j = ktx + kw1 + (ktw - kw1) * fx_c
            ov.text(cx_j, ry_base + rh * 0.86, f"{u_name} 100%", ha="center", va="center", fontsize=5.5, color="#111111")
            _draw_pattern_square(ov, cx_j - sw_k * 0.42, ry_base + rh * 0.28, sw_k * 0.84, sh_k * 0.84, kind=pat_un, lw=0.4, zorder=5)

    # =========================================================================
    # Panel L: C4 & D4 响应曲线
    # =========================================================================
    ov.text(0.816, 0.398, "l", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    _plot_trace(fig, [0.826, 0.313, 0.112, 0.053], "C4", "C4_l", "n = 355", r"$P < 10^{-4}$",
                theme, seed=301, ylim=(-0.15, 1.38), title_x=0.36, stat_xy=(1.18, 1.00))
    _plot_trace(fig, [0.826, 0.237, 0.112, 0.055], "D4", "D4_l", "n = 729", r"$P < 10^{-4}$",
                theme, seed=302, ylim=(-0.15, 1.38), title_x=0.36, stat_xy=(1.18, 1.00))
    lx0, ly0 = 0.934, 0.230
    ov.plot([lx0, lx0 + gw_sc], [ly0, ly0], color="#111111", lw=1.05)
    ov.text(lx0 + gw_sc * 0.5, ly0 - 0.004, "2 s", ha="center", va="top", fontsize=6.6, color="#111111")
    ov.plot([lx0 + gw_sc, lx0 + gw_sc], [ly0, ly0 + gh_sc], color="#111111", lw=1.05)
    ov.text(lx0 + gw_sc + 0.006, ly0 + gh_sc * 0.55, "1 标准化 ΔS/S",
            ha="left", va="center", fontsize=6.5, color="#111111", rotation=90)

    # =========================================================================
    # Bottom Scatter Panels: H, I, M, N
    # =========================================================================
    rng_s = np.random.RandomState(2026)

    # Panel H: 异常 C2 vs 异常 C3 (强正相关 r = 0.91)
    ov.text(0.012, 0.200, "h", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ax_h = fig.add_axes([0.065, 0.056, 0.155, 0.122])
    n_h = 533
    base_h = rng_s.lognormal(mean=-0.05, sigma=0.72, size=n_h)
    base_h = np.clip(base_h * 0.92, -0.3, 9.8)
    x_h = base_h + rng_s.normal(0, 0.21, n_h)
    y_h = 0.97 * base_h + rng_s.normal(0, 0.24, n_h)
    # 加入少量高值点匹配原图右上尾部
    idx_hi = rng_s.choice(n_h, 12, replace=False)
    tail = np.linspace(4.2, 8.8, 12)
    x_h[idx_hi] = tail + rng_s.normal(0, 0.45, 12)
    y_h[idx_hi] = tail + rng_s.normal(0, 0.55, 12)
    ax_h.plot([-1.5, 12], [-1.5, 12], color="#6E6E6F", ls="--", lw=0.75, zorder=1)
    ax_h.scatter(x_h, y_h, s=16, facecolors="none" if not theme["recolor"] else theme["scatter_face"], edgecolors=theme["scatter_edge"],
                 linewidths=0.45, alpha=0.88 if not theme["recolor"] else 0.72, zorder=3)
    ax_h.set_xlim(-1.5, 12.0)
    ax_h.set_ylim(-1.5, 12.0)
    ax_h.set_xticks([0, 5, 10])
    ax_h.set_yticks([0, 5, 10])
    ax_h.tick_params(labelsize=7.0, length=2.8, width=0.8, pad=2)
    ax_h.set_title("响应", fontsize=8.0, pad=5, color="#111111")
    ax_h.set_xlabel("异常 C2\n(标准化 ΔS/S)", fontsize=7.6, labelpad=3)
    ax_h.set_ylabel("异常 C3\n(标准化 ΔS/S)", fontsize=7.6, labelpad=2)
    ax_h.text(0.56, 0.06, "n = 533\nr = 0.91\n" + r"$P = 1.6\times10^{-199}$",
              transform=ax_h.transAxes, ha="left", va="bottom", fontsize=6.7, color="#111111", linespacing=1.28)
    ax_h.spines["top"].set_visible(False)
    ax_h.spines["right"].set_visible(False)

    # Panel I: ΔC2 vs ΔC3 (强正相关 r = 0.80)
    ov.text(0.249, 0.200, "i", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ax_i = fig.add_axes([0.316, 0.056, 0.155, 0.122])
    base_i = np.concatenate([
        rng_s.normal(0.5, 0.65, 455),
        rng_s.exponential(1.75, 70) + 0.6,
        -rng_s.exponential(1.1, 8) - 0.5,
    ])
    x_i = base_i + rng_s.normal(0, 0.34, n_h)
    y_i = 0.92 * base_i + rng_s.normal(0, 0.38, n_h)
    ax_i.plot([-5.2, 10.5], [-5.2, 10.5], color="#6E6E6F", ls="--", lw=0.75, zorder=1)
    ax_i.scatter(x_i, y_i, s=16, facecolors="none" if not theme["recolor"] else theme["scatter_face"], edgecolors=theme["scatter_edge"],
                 linewidths=0.45, alpha=0.88 if not theme["recolor"] else 0.72, zorder=3)
    ax_i.set_xlim(-5.2, 10.5)
    ax_i.set_ylim(-5.2, 10.5)
    ax_i.set_xticks([-5, 0, 5, 10])
    ax_i.set_yticks([-5, 0, 5, 10])
    ax_i.tick_params(labelsize=7.0, length=2.8, width=0.8, pad=2)
    ax_i.set_title(r"$\Delta$ 响应", fontsize=8.0, pad=5, color="#111111")
    ax_i.set_xlabel("异常 C2 − 预期 C2\n(标准化 ΔS/S)", fontsize=7.4, labelpad=3)
    ax_i.set_ylabel("异常 C3 − 预期 C3\n(标准化 ΔS/S)", fontsize=7.4, labelpad=2)
    ax_i.text(0.51, 0.015, "n = 533\nr = 0.80\n" + r"$P = 1.8\times10^{-122}$",
              transform=ax_i.transAxes, ha="left", va="bottom", fontsize=6.7, color="#111111", linespacing=1.28)
    ax_i.spines["top"].set_visible(False)
    ax_i.spines["right"].set_visible(False)

    # Panel M: 异常 C4 vs 异常 D4 (典型 L 形，弱负相关 r = -0.16)
    ov.text(0.512, 0.200, "m", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ax_m = fig.add_axes([0.570, 0.056, 0.155, 0.122])
    n_m = 957
    n_core = 540
    n_arm_x = 205
    n_arm_y = n_m - n_core - n_arm_x
    xc = np.concatenate([
        rng_s.normal(0.18, 0.36, n_core),
        np.clip(rng_s.exponential(1.45, n_arm_x) + 0.15, 0.1, 10.6),
        rng_s.normal(0.12, 0.30, n_arm_y),
    ])
    yc = np.concatenate([
        rng_s.normal(0.18, 0.36, n_core),
        rng_s.normal(0.12, 0.30, n_arm_x),
        np.clip(rng_s.exponential(1.55, n_arm_y) + 0.15, 0.1, 10.6),
    ])
    # 添加几个分散外点保持真实性
    xc[:10] = rng_s.uniform(1.2, 4.5, 10)
    yc[:10] = rng_s.uniform(1.2, 4.8, 10)
    ax_m.axvline(0.0, color="#8C8C8C", ls="--", lw=0.65, zorder=1)
    ax_m.axhline(0.0, color="#8C8C8C", ls="--", lw=0.65, zorder=1)
    ax_m.plot([-1.5, 12], [-1.5, 12], color="#6E6E6F", ls="--", lw=0.75, zorder=1)
    ax_m.scatter(xc, yc, s=16, facecolors="none" if not theme["recolor"] else theme["scatter_face"], edgecolors=theme["scatter_edge"],
                 linewidths=0.45, alpha=0.84 if not theme["recolor"] else 0.68, zorder=3)
    ax_m.set_xlim(-1.5, 12.0)
    ax_m.set_ylim(-1.5, 12.0)
    ax_m.set_xticks([0, 5, 10])
    ax_m.set_yticks([0, 5, 10])
    ax_m.tick_params(labelsize=7.0, length=2.8, width=0.8, pad=2)
    ax_m.set_title("响应", fontsize=8.0, pad=5, color="#111111")
    ax_m.set_xlabel("异常 C4\n(标准化 ΔS/S)", fontsize=7.6, labelpad=3)
    ax_m.set_ylabel("异常 D4\n(标准化 ΔS/S)", fontsize=7.6, labelpad=2)
    ax_m.text(0.56, 0.25, "n = 957\n" + r"$r = -0.16$" + "\n" + r"$P = 4.2\times10^{-7}$",
              transform=ax_m.transAxes, ha="left", va="bottom", fontsize=6.7, color="#111111", linespacing=1.28)
    ax_m.spines["top"].set_visible(False)
    ax_m.spines["right"].set_visible(False)

    # Panel N: ΔC4 vs ΔD4 (十字/L 形，无显著相关 r = -0.034)
    ov.text(0.748, 0.200, "n", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    ax_n = fig.add_axes([0.815, 0.056, 0.155, 0.122])
    n_c2 = 570
    n_ax2 = 190
    n_ay2 = n_m - n_c2 - n_ax2
    xn = np.concatenate([
        rng_s.normal(0.05, 0.52, n_c2),
        np.clip(rng_s.exponential(1.45, n_ax2) + 0.3, -1.0, 9.2),
        rng_s.normal(0.02, 0.42, n_ay2),
    ])
    yn = np.concatenate([
        rng_s.normal(0.05, 0.52, n_c2),
        rng_s.normal(0.02, 0.42, n_ax2),
        np.clip(rng_s.exponential(1.50, n_ay2) + 0.3, -1.0, 9.2),
    ])
    ax_n.axvline(0.0, color="#8C8C8C", ls="--", lw=0.65, zorder=1)
    ax_n.axhline(0.0, color="#8C8C8C", ls="--", lw=0.65, zorder=1)
    ax_n.plot([-5.2, 10.5], [-5.2, 10.5], color="#6E6E6F", ls="--", lw=0.75, zorder=1)
    ax_n.scatter(xn, yn, s=16, facecolors="none" if not theme["recolor"] else theme["scatter_face"], edgecolors=theme["scatter_edge"],
                 linewidths=0.45, alpha=0.84 if not theme["recolor"] else 0.68, zorder=3)
    ax_n.set_xlim(-5.2, 10.5)
    ax_n.set_ylim(-5.2, 10.5)
    ax_n.set_xticks([-5, 0, 5, 10])
    ax_n.set_yticks([-5, 0, 5, 10])
    ax_n.tick_params(labelsize=7.0, length=2.8, width=0.8, pad=2)
    ax_n.set_title(r"$\Delta$ 响应", fontsize=8.0, pad=5, color="#111111")
    ax_n.set_xlabel("异常 C4 − 预期 C4\n(标准化 ΔS/S)", fontsize=7.4, labelpad=3)
    ax_n.set_ylabel("异常 D4 − 预期 D4\n(标准化 ΔS/S)", fontsize=7.4, labelpad=2)
    ax_n.text(0.63, 0.44, "n = 957\n" + r"$r = -0.034$" + "\nP = 0.29",
              transform=ax_n.transAxes, ha="left", va="bottom", fontsize=6.7, color="#111111", linespacing=1.28)
    ax_n.spines["top"].set_visible(False)
    ax_n.spines["right"].set_visible(False)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
