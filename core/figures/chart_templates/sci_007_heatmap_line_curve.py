# -*- coding: utf-8 -*-
"""d00007: 二维调制能级频谱伪彩热图与特征切片曲线（1:1 复刻 Nature 经典朗道扇形能级谱）"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
from matplotlib import pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import FancyArrowPatch, Polygon
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

try:
    from core.figures.plot_utils import get_colormap  # noqa: E402
except Exception:
    get_colormap = None

# ── 全局出版级中文排版设置 ──────────────────────────────────────────────────────
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.95


def _resolve_theme():
    """默认 100% 忠实原图取色，环境变量触发实时换色。"""
    use_custom_pal = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_custom_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        colors = {
            "curve": pal[0],
            "fan_left": pal[1],
            "fan_right": pal[0],
            "peak_dot": pal[1],
            "lattice": pal[2],
            "lattice_edge": pal[3],
            "band_top": pal[2],
            "band_bot": pal[4],
        }
    else:
        colors = {
            "curve": "#0C1CA0",
            "fan_left": "#CE1F2D",
            "fan_right": "#242F9C",
            "peak_dot": "#D92626",
            "lattice": "#0D8F7C",
            "lattice_edge": "#B7D5A4",
            "band_top": "#3CAAB5",
            "band_bot": "#D43C8E",
        }

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        try:
            cmap = plt.get_cmap(cmap_env)
        except Exception:
            cmap = get_colormap() if callable(get_colormap) else plt.get_cmap("viridis")
    else:
        # 严格对齐原图：深紫黑(仅极低谷) -> 饱满暗梅紫 -> 绛紫红 -> 绯红 -> 炽橙 -> 金黄 -> 亮白黄
        stops = [
            (0.00, "#0F0414"),
            (0.10, "#2E0C30"),
            (0.22, "#541341"),
            (0.36, "#7A1744"),
            (0.50, "#A01939"),
            (0.64, "#CE3626"),
            (0.77, "#EA7A16"),
            (0.87, "#F5A61C"),
            (0.95, "#FCCC2E"),
            (1.00, "#FFF08A"),
        ]
        cmap = LinearSegmentedColormap.from_list("orig_landau_v3", stops, N=512)

    return colors, cmap


def _build_top_curve(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """构造顶部 B=8 T 切片特征曲线及局部极大值红点坐标（精准贴合原图幅值与双峰）。"""
    # 缓升基线 (-250 ~ -2)
    rise_left = 0.5 * (1.0 + np.tanh((x + 236.0) / 7.5))
    ramp = np.clip((x + 225.0) / 225.0, 0.0, 1.0)
    baseline = (0.68 + 0.56 * ramp ** 1.08) * rise_left

    # 左侧宽肩峰 (-225 附近，峰值精准控制在 ~1.42)
    left_shoulder = 0.72 * np.exp(-((x + 226.0) / 14.0) ** 2) + 0.16 * np.exp(-((x + 215.0) / 7.0) ** 2)
    y = baseline + left_shoulder

    # -215 ~ -15 朗道震荡小波纹
    osc_peaks = np.array([
        -204.0, -193.0, -182.0, -171.0, -160.0, -149.0, -138.0, -127.0,
        -116.0, -105.0, -94.0, -83.0, -72.0, -61.0, -50.0, -39.0,
        -28.0, -16.5,
    ])
    osc_amps = np.array([
        0.13, 0.15, 0.16, 0.19, 0.21, 0.22, 0.24, 0.25,
        0.26, 0.27, 0.29, 0.30, 0.31, 0.33, 0.33, 0.35,
        0.38, 0.54,
    ])
    for px, pa in zip(osc_peaks, osc_amps):
        y += pa * np.exp(-((x - px) / 3.2) ** 2)

    # -3.5 mV 处窄谷压低至 ~0.82（与热图深黑能隙对齐）
    valley = -0.52 * np.exp(-((x + 3.8) / 4.8) ** 2)
    y += valley

    # 右侧急升强峰 (0 ~ 50 mV，干净利落双峰顶 ~6.5 / 6.38，尾部缓降至 ~4.6)
    rise = 0.5 * (1.0 + np.tanh((x - 7.8) / 3.6))
    main_body = 5.42 * rise * np.exp(-np.maximum(0.0, x - 20.5) / 115.0)
    double_pk = (
        1.16 * np.exp(-((x - 17.8) / 3.4) ** 2)
        + 0.94 * np.exp(-((x - 26.6) / 3.5) ** 2)
        + 0.26 * np.exp(-((x - 35.8) / 3.2) ** 2)
        + 0.16 * np.exp(-((x - 44.5) / 2.9) ** 2)
    )
    y = y * (1.0 - 0.89 * rise) + main_body + double_pk
    y = np.clip(y, 0.08, 6.65)

    # 红色峰位小圆点（微浮于曲线之上，弧度贴合原图）
    dot_xs = np.array([
        -214.0, -203.0, -191.5, -180.5, -169.5, -158.0, -147.0, -135.5,
        -124.5, -113.5, -102.0, -90.5, -79.0, -68.0, -56.5, -45.5,
        -34.0, -24.0, -15.5, 1.5, 17.8, 26.6, 42.5,
    ])
    dot_ys = np.interp(dot_xs, x, y) + np.where(dot_xs < 4.0, 0.36, 0.15)
    mid_mask = (dot_xs >= -205.0) & (dot_xs <= -12.0)
    dot_ys[mid_mask] = np.maximum(
        dot_ys[mid_mask],
        1.20 + 0.88 * ((dot_xs[mid_mask] + 205.0) / 193.0),
    )
    return y, dot_xs, dot_ys


def _build_heatmap_field(nx: int = 880, ny: int = 600):
    """合成高分辨率二维朗道扇形干涉伪彩频谱矩阵（饱满紫红底 + 连贯炽热金黄光柱）。"""
    xs = np.linspace(-250.0, 50.0, nx)
    ys = np.linspace(3.0, 8.0, ny)
    X, Y = np.meshgrid(xs, ys)
    rng = np.random.default_rng(202507)

    # 饱满的紫红—绯红基底（还原原图高饱和暗绛红层次，绝不发黑）
    Z = 0.30 + 0.16 * np.exp(-((X + 165.0) / 115.0) ** 2)
    Z += 0.08 * np.exp(-((X + 55.0) / 68.0) ** 2)
    # 底部到顶部微提亮
    Z *= (0.91 + 0.16 * (Y - 3.0) / 5.0)

    # 扇形发散原点 (x0 = -222, y0 = 0)
    x0 = -222.0
    slope = (X - x0) / (Y + 0.14)

    # 组 1：左侧极密陡直亮红扇纹 (-230 ~ -90)
    mask_l = np.exp(-((X + 190.0) / 66.0) ** 2)
    phase_1 = slope * 1.55 - 0.006 * slope ** 2
    fan_1 = np.power(0.5 + 0.5 * np.cos(2.0 * np.pi * phase_1), 1.25)
    Z += 0.21 * mask_l * (fan_1 - 0.42)

    # 组 2：全宽斜向舒展主扇纹 (-210 ~ +50)
    u_fan = (X - x0) / np.power(Y + 0.32, 0.91)
    phase_2 = 0.85 * u_fan - 0.0038 * np.maximum(u_fan, 0.0) ** 1.52
    fan_2 = np.cos(2.0 * np.pi * phase_2)
    ridge_2 = 0.5 + 0.5 * np.tanh(1.55 * fan_2)
    env_2 = 0.5 * (1.0 + np.tanh((X + 228.0) / 12.0))
    Z += 0.17 * env_2 * (ridge_2 - 0.48)

    # 组 3：交错次级干涉菱纹
    u_cross = (X + 214.0) / (Y + 0.68)
    phase_3 = 1.42 * u_cross + 0.07 * Y
    fan_3 = np.cos(2.0 * np.pi * phase_3)
    env_3 = np.exp(-((X + 100.0) / 96.0) ** 2)
    Z += 0.08 * env_3 * fan_3

    # 左边缘 (x < -226) 柔和渐暗至暗梅紫
    left_fade = 0.5 * (1.0 + np.tanh((X + 223.0) / 9.5))
    Z *= (0.64 + 0.36 * left_fade)

    # -6.5 ~ -1.5 mV 深黑垂直能隙暗带（锐利衬托右侧炽热光柱）
    x_gap = -5.2 + 0.22 * (Y - 3.0)
    gap_dip = 1.0 - 0.90 * np.exp(-((X - x_gap) / 4.4) ** 2)
    Z *= gap_dip

    # 右侧炽热金黄—烈焰橙垂直光柱（宽厚饱满连贯，橙黄层次分明不过曝）
    x_col = 10.6 + 0.18 * (Y - 3.0)
    dx_col = X - x_col
    w_col = np.where(dx_col < 0, 6.2, 11.8)
    col_main = 0.62 * np.exp(-(dx_col / w_col) ** 2)
    col_core = 0.10 * np.exp(-(dx_col / 4.2) ** 4)
    col_sub = 0.24 * np.exp(-((X - (23.6 + 0.16 * (Y - 3.0))) / 5.8) ** 2)

    # 轻柔斜纹切痕（仅浅切 0.12，保持光柱连贯炽亮，重现原图金橙纹理）
    pillar_cut = 1.0 - 0.12 * np.power(np.clip(0.5 - 0.5 * fan_2, 0.0, 1.0), 1.35)
    pillar_ripple = 1.0 + 0.036 * np.sin(2.0 * np.pi * (Y * 2.1 + 0.03 * X))
    Z += (col_main + col_core + col_sub) * pillar_cut * pillar_ripple

    # x > 30 回到饱和暗紫红带微斜纹
    right_zone = 0.5 * (1.0 + np.tanh((X - 31.5) / 4.0))
    Z = Z * (1.0 - 0.22 * right_zone) + 0.048 * right_zone * ridge_2

    # 细微实验扫描质感与轻柔颗粒
    scan_lines = 0.012 * np.sin(2.0 * np.pi * Y * 10.5 + 0.3)
    noise = gaussian_filter(rng.normal(0.0, 0.028, size=Z.shape), sigma=(0.75, 0.85))
    Z = gaussian_filter(Z + scan_lines + noise, sigma=(0.55, 0.55))
    Z = np.clip((Z - 0.02) / 1.06, 0.0, 1.0)
    return xs, ys, Z


def _build_segmented_fan_lines(x0: float = -220.0):
    """生成左红右蓝清晰分界的高密梳齿状理论朗道扇形短斜线段（覆盖 y=0..8）。"""
    # 红色左扇（集中于左段，鲜红分明）
    red_slopes = np.linspace(-0.26, 7.6, 17)
    # 蓝色右扇（紧接红色右侧，向右展开至 x≈-98 @ y=2.7）
    k = np.arange(1, 24, dtype=float)
    blue_slopes = 7.9 + 1.05 * k + 0.038 * (k ** 2)

    dy_step = 0.333
    dy_seg = 0.218

    red_white, red_heat = [], []
    blue_white, blue_heat = [], []

    for lvl in range(24):
        y1 = lvl * dy_step + 0.02
        y2 = min(y1 + dy_seg, 8.0)
        if y1 >= 8.0:
            break

        max_red = min(len(red_slopes), 10 + int(lvl * 1.1))
        for s in red_slopes[:max_red]:
            xa = x0 + s * y1
            xb = x0 + s * y2
            if xb < -248 or xa > 48:
                continue
            seg = [(xa, y1), (xb, y2)]
            if y1 < 2.95:
                red_white.append(seg)
            else:
                red_heat.append(seg)

        max_blue = min(len(blue_slopes), 10 + int(lvl * 1.45))
        for s in blue_slopes[:max_blue]:
            xa = x0 + s * y1
            xb = x0 + s * y2
            if xb < -248 or xa > 48:
                continue
            seg = [(xa, y1), (xb, y2)]
            if y1 < 2.95:
                blue_white.append(seg)
            else:
                blue_heat.append(seg)

    return red_white, red_heat, blue_white, blue_heat


def _draw_hex_lattice_inset(ax, colors):
    """在主图左下空白区绘制二维六角晶格与垂直控制场 B 箭头。"""
    cx, cy = -129.0, 0.58
    rx, ry = 29.0, 0.165
    angles = np.deg2rad([0, 60, 120, 180, 240, 300])
    outer = np.column_stack([cx + rx * np.cos(angles), cy + ry * np.sin(angles)])

    for i in range(6):
        p1, p2 = outer[i], outer[(i + 1) % 6]
        ax.plot([p1[0], p2[0]], [p1[1], p2[1]], color=colors["lattice_edge"], lw=1.0, zorder=3)
        ax.plot([cx, p1[0]], [cy, p1[1]], color=colors["lattice_edge"], lw=0.95, zorder=3)

    pts = np.vstack([outer, [[cx, cy]]])
    ax.scatter(pts[:, 0], pts[:, 1], s=44, color=colors["lattice"], edgecolors="none", zorder=5)
    ax.scatter(pts[:, 0] - 0.85, pts[:, 1] + 0.012, s=8, color="#8CE6D5", edgecolors="none", zorder=6)

    arrow = FancyArrowPatch(
        (cx, cy + 0.02), (cx, cy + 0.72),
        arrowstyle="-|>,head_length=5,head_width=2.8",
        color="#111111", lw=1.25, zorder=7,
    )
    ax.add_patch(arrow)
    ax.text(cx + 1.5, cy + 0.76, "$B$", fontsize=11.5, ha="center", va="bottom", color="#111111")


def _draw_band_diagram_inset(fig, ax_main, colors):
    """在主图右下空白区嵌入双抛物能带与拓扑交叉色散曲线示意图（零压线、精致对齐）。"""
    disp_ll = ax_main.transData.transform((-82.0, 0.14))
    disp_ur = ax_main.transData.transform((42.0, 2.06))
    fig_ll = fig.transFigure.inverted().transform(disp_ll)
    fig_ur = fig.transFigure.inverted().transform(disp_ur)
    ax_b = fig.add_axes([fig_ll[0], fig_ll[1], fig_ur[0] - fig_ll[0], fig_ur[1] - fig_ll[1]])
    ax_b.set_xlim(-1.05, 1.05)
    ax_b.set_ylim(-0.88, 1.12)
    ax_b.axis("off")

    g_grad = np.linspace(0.0, 1.0, 128).reshape(-1, 1)
    top_cmap = LinearSegmentedColormap.from_list("top_band", ["#EBF7F8", colors["band_top"]])
    bot_cmap = LinearSegmentedColormap.from_list("bot_band", [colors["band_bot"], "#FCEBF4"])

    def _fill_parabola(xc, y0, a, width, y_cap, is_top=True):
        xx = np.linspace(xc - width, xc + width, 120)
        yy = y0 + a * (xx - xc) ** 2
        if is_top:
            yy = np.minimum(yy, y_cap)
            verts = np.vstack([[xx[0], y_cap], np.column_stack([xx, yy]), [xx[-1], y_cap]])
            extent = [xx.min(), xx.max(), yy.min(), y_cap]
            cm = top_cmap
        else:
            yy = np.maximum(yy, y_cap)
            verts = np.vstack([[xx[0], y_cap], np.column_stack([xx, yy]), [xx[-1], y_cap]])
            extent = [xx.min(), xx.max(), y_cap, yy.max()]
            cm = bot_cmap
        poly = Polygon(verts, closed=True, facecolor="none", edgecolor="none", zorder=2)
        ax_b.add_patch(poly)
        im = ax_b.imshow(g_grad, aspect="auto", extent=extent, origin="lower", cmap=cm, alpha=0.88, zorder=1)
        im.set_clip_path(poly)
        ax_b.plot(xx, yy, color="#2D2D2D", lw=0.72, zorder=3)

    # 上方宽弧倒置抛物面（上能带）与下方正置抛物面（下能带，底部略上移让 δE 坐于干净白底）
    _fill_parabola(-0.62, 0.32, 3.8, 0.36, 0.90, is_top=True)
    _fill_parabola(0.62, 0.32, 3.8, 0.36, 0.90, is_top=True)
    _fill_parabola(-0.62, 0.14, -3.4, 0.36, -0.44, is_top=False)
    _fill_parabola(0.62, 0.14, -3.4, 0.36, -0.44, is_top=False)

    # 平滑红蓝交错反交叉曲线
    k_p = np.linspace(-0.78, 0.78, 300)
    red_y = -0.02 - 0.38 * np.exp(-((k_p + 0.14) / 0.20) ** 2) + 0.32 * np.tanh((k_p - 0.01) / 0.14) + 0.24 * np.exp(-((k_p + 0.58) / 0.22) ** 2)
    blu_y = -0.06 - 0.36 * np.exp(-((k_p - 0.13) / 0.19) ** 2) - 0.32 * np.tanh((k_p + 0.01) / 0.14) + 0.24 * np.exp(-((k_p - 0.58) / 0.22) ** 2)
    red_y = np.interp(red_y, [red_y.min(), red_y.max()], [-0.26, 0.39])
    blu_y = np.interp(blu_y, [blu_y.min(), blu_y.max()], [-0.38, 0.39])

    ax_b.plot(k_p, blu_y, color=colors["fan_right"], lw=1.6, zorder=5)
    ax_b.plot(k_p, red_y, color=colors["fan_left"], lw=1.6, zorder=6)

    # 坐标轴（带箭头，底部留足呼吸空间给 δE / δk）
    y_axis_base = -0.70
    ax_b.add_patch(FancyArrowPatch((-1.00, y_axis_base), (0.94, y_axis_base),
                                   arrowstyle="-|>,head_length=4.5,head_width=2.3", color="#111111", lw=1.0, zorder=7))
    ax_b.add_patch(FancyArrowPatch((0.0, y_axis_base), (0.0, 0.92),
                                   arrowstyle="-|>,head_length=4.5,head_width=2.3", color="#111111", lw=1.0, zorder=7))
    ax_b.text(0.96, y_axis_base, "$k$", fontsize=10.5, ha="left", va="center", color="#111111")
    ax_b.text(0.0, 0.96, "$E(k)$", fontsize=10.0, ha="center", va="bottom", color="#111111")

    # δE 与 δk 虚线及双向箭头（完全坐落于纯白底区域，零压线）
    ax_b.plot([-0.38, -0.02], [-0.18, -0.18], ls="--", lw=0.62, color="#333333", zorder=4)
    ax_b.plot([-0.38, 0.14], [-0.38, -0.38], ls="--", lw=0.62, color="#333333", zorder=4)
    ax_b.add_patch(FancyArrowPatch((-0.24, -0.39), (-0.24, -0.17),
                                   arrowstyle="<->,head_length=2.4,head_width=1.7", color="#111111", lw=0.75, zorder=7))
    ax_b.text(-0.24, -0.47, r"$\delta E$", fontsize=8.8, ha="center", va="top", color="#111111")

    ax_b.plot([0.14, 0.14], [-0.38, -0.62], ls="--", lw=0.55, color="#333333", zorder=4)
    ax_b.add_patch(FancyArrowPatch((0.00, -0.56), (0.14, -0.56),
                                   arrowstyle="<->,head_length=2.2,head_width=1.5", color="#111111", lw=0.75, zorder=7))
    ax_b.text(0.18, -0.56, r"$\delta k$", fontsize=8.8, ha="left", va="center", color="#111111")

    # 能带名称直接置入抛物面宽阔区内部（无边框底框）
    ax_b.text(-0.62, 0.68, "上能带", fontsize=8.6, ha="center", va="center", color="#111111", zorder=8)
    ax_b.text(0.62, -0.29, "下能带", fontsize=8.6, ha="center", va="center", color="#111111", zorder=8)


def main():
    colors, cmap = _resolve_theme()

    # 原图 864 x 1562 -> aspect = 0.553
    fig = plt.figure(figsize=(5.40, 9.75), facecolor="#FFFFFF")

    gs = fig.add_gridspec(
        2, 1,
        height_ratios=[1.0, 6.25],
        hspace=0.015,
        left=0.13, right=0.93, top=0.96, bottom=0.070,
    )

    ax_top = fig.add_subplot(gs[0])
    ax_main = fig.add_subplot(gs[1], sharex=ax_top)

    # ── 顶部特征切片曲线 ──────────────────────────────────────────────────────
    x_curve = np.linspace(-250.0, 50.0, 1200)
    y_curve, dot_xs, dot_ys = _build_top_curve(x_curve)

    ax_top.plot(x_curve, y_curve, color=colors["curve"], lw=1.75, solid_capstyle="round", zorder=3)
    ax_top.scatter(dot_xs, dot_ys, s=6.5, color=colors["peak_dot"], edgecolors="none", zorder=4)
    ax_top.set_xlim(-250.0, 50.0)
    ax_top.set_ylim(0.0, 7.1)
    ax_top.set_yticks([0, 2, 4, 6])
    ax_top.set_xticks([-250, -200, -150, -100, -50, 0, 50])
    ax_top.tick_params(axis="x", direction="in", length=5.0, width=0.9, labelbottom=False, top=False)
    ax_top.tick_params(axis="y", direction="in", length=4.5, width=0.9, labelsize=10.2, pad=5)
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["left"].set_linewidth(0.95)
    ax_top.spines["bottom"].set_linewidth(0.95)
    ax_top.text(-239.0, 5.72, r"$B = 8\ \mathrm{T}$", fontsize=11.0, ha="left", va="center", color="#111111")
    ax_top.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: "" if abs(v) < 1e-6 else f"{int(v)}"))

    # ── 主图上半部：二维高分辨率伪彩热图 ──────────────────────────────────────
    xs, ys, Z = _build_heatmap_field(nx=880, ny=600)
    ax_main.imshow(
        Z,
        origin="lower",
        extent=[xs[0], xs[-1], ys[0], ys[-1]],
        aspect="auto",
        cmap=cmap,
        norm=Normalize(vmin=0.0, vmax=1.0),
        interpolation="bilinear",
        zorder=1,
    )

    # ── 叠加高密分层梳齿状红/蓝理论朗道扇形短斜线 ─────────────────────────────
    red_white, red_heat, blue_white, blue_heat = _build_segmented_fan_lines(x0=-220.0)
    ax_main.add_collection(LineCollection(red_white, colors=colors["fan_left"], linewidths=0.68, alpha=0.92, zorder=4))
    ax_main.add_collection(LineCollection(blue_white, colors=colors["fan_right"], linewidths=0.62, alpha=0.88, zorder=4))
    ax_main.add_collection(LineCollection(red_heat, colors=colors["fan_left"], linewidths=0.58, alpha=0.62, zorder=3))
    ax_main.add_collection(LineCollection(blue_heat, colors=colors["fan_right"], linewidths=0.54, alpha=0.48, zorder=3))

    # ── 主图右下空白区嵌入紧凑水平色条 ───────────────────────────────────────
    disp_c1 = ax_main.transData.transform((8.5, 2.28))
    disp_c2 = ax_main.transData.transform((33.5, 2.51))
    fc1 = fig.transFigure.inverted().transform(disp_c1)
    fc2 = fig.transFigure.inverted().transform(disp_c2)
    cax = fig.add_axes([fc1[0], fc1[1], fc2[0] - fc1[0], fc2[1] - fc1[1]])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=cmap, extent=[0, 1, 0, 1])
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)
    cax.text(0.5, 1.45, r"$\Delta(\mathrm{d}I/\mathrm{d}V)$", fontsize=9.8, ha="center", va="bottom",
             transform=cax.transAxes, color="#111111")
    cax.text(-0.14, 0.45, "低", fontsize=9.2, ha="right", va="center", transform=cax.transAxes, color="#111111")
    cax.text(1.14, 0.45, "高", fontsize=9.2, ha="left", va="center", transform=cax.transAxes, color="#111111")

    # ── 主图下半部两个机制示意图 ─────────────────────────────────────────────
    _draw_hex_lattice_inset(ax_main, colors)
    _draw_band_diagram_inset(fig, ax_main, colors)

    # ── 主图坐标轴精修（消除左下角 -250 与 0 重叠）──────────────────────────
    ax_main.set_xlim(-250.0, 50.0)
    ax_main.set_ylim(0.0, 8.0)
    ax_main.set_yticks([0, 1, 2, 3, 4, 5, 6, 7, 8])
    ax_main.set_xticks([-250, -200, -150, -100, -50, 0, 50])
    ax_main.tick_params(axis="x", direction="in", length=5.2, width=0.95, labelsize=10.2, pad=7.5, top=False)
    ax_main.tick_params(axis="y", direction="in", length=4.8, width=0.95, labelsize=10.2, pad=6.5, right=False)
    # 轻微抬高 y=0 刻度文字使其与底线齐平（完全对齐原图且彻底与 -250 分离）
    for lbl in ax_main.get_yticklabels():
        if lbl.get_text() == "0":
            lbl.set_verticalalignment("bottom")
    ax_main.spines["top"].set_visible(False)
    ax_main.spines["right"].set_visible(False)
    ax_main.spines["left"].set_linewidth(0.95)
    ax_main.spines["bottom"].set_linewidth(0.95)
    ax_main.set_xlabel("偏置能量 $E$ (mV)", fontsize=11.2, labelpad=7, color="#111111")
    ax_main.set_ylabel("调制场强 $B$ (T)", fontsize=10.8, labelpad=5, color="#111111")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00007.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
