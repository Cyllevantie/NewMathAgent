# -*- coding: utf-8 -*-
"""d00261: 气泡填充相变包络双联曲线 (1:1 Cell 风格复刻，脱敏中文化)"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.ticker import FixedLocator, FixedFormatter
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """默认严格使用原图采样色；换色模式下切换为 get_palette('auto') 与 NMA_FIG_CMAP。"""
    use_theme = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_theme:
        pal = get_palette("auto")
        # 保障至少 4 个主色
        while len(pal) < 4:
            pal = list(pal) + list(pal)
        c_blue = pal[0]
        c_orange = pal[2] if len(pal) > 2 else pal[1]
        c_green = pal[3] if len(pal) > 3 else pal[2]
        c_magenta = pal[1]
        c_p2_blue = pal[0]
        c_p2_magenta = pal[1]
        c_p2_green = pal[3] if len(pal) > 3 else pal[2]
        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
            c_bubble = cmap(0.55)
            bubble_alpha = 0.28
        else:
            c_bubble = c_magenta
            bubble_alpha = 0.22
    else:
        c_blue = "#0433FE"
        c_orange = "#ED8B03"
        c_green = "#02C705"
        c_magenta = "#BF36E7"
        c_p2_blue = "#0833FE"
        c_p2_magenta = "#CB38C5"
        c_p2_green = "#16AE36"
        c_bubble = "#E4E4E4"
        bubble_alpha = 0.92
        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
            c_bubble = cmap(0.55)
            bubble_alpha = 0.28
    return {
        "p1_blue": c_blue,
        "p1_orange": c_orange,
        "p1_green": c_green,
        "p1_magenta": c_magenta,
        "p2_blue": c_p2_blue,
        "p2_magenta": c_p2_magenta,
        "p2_green": c_p2_green,
        "bubble": c_bubble,
        "bubble_alpha": bubble_alpha,
        "use_theme": use_theme,
    }


def build_envelope_curve(x_log_grid):
    """构建平滑非对称相变包络曲线（x_log_grid = log2(x)）。"""
    # 控制点 (log2(x), y)，精确贴合原图曲线形态
    ctrl_log2x = np.array([
        -4.00, -3.00, -2.00, -1.65, -1.30, -0.95, -0.50,  0.00,
         0.50,  0.90,  1.25,  1.55,  1.95,  2.40,  2.85,  3.25,
         3.60,  3.88,  4.08,  4.25
    ])
    ctrl_y = np.array([
        0.030, 0.030, 0.031, 0.038, 0.072, 0.165, 0.345, 0.560,
        0.720, 0.798, 0.818, 0.808, 0.768, 0.708, 0.630, 0.530,
        0.415, 0.285, 0.165, 0.045
    ])
    interp = PchipInterpolator(ctrl_log2x, ctrl_y)
    y_vals = np.clip(interp(x_log_grid), 0.030, 0.835)
    return y_vals


def pack_envelope_bubbles(x_min_log, x_max_log, y_min, y_max, env_fn, seed=2025):
    """在归一化方形坐标 [0,1]x[0,1] 内进行确定性无重叠气泡填充，严格位于包络曲线下方。"""
    rng = np.random.default_rng(seed)

    def to_u(log2x):
        return (log2x - x_min_log) / (x_max_log - x_min_log)

    def to_v(y):
        return (y - y_min) / (y_max - y_min)

    def env_v_at_u(u):
        lx = x_min_log + u * (x_max_log - x_min_log)
        return to_v(float(env_fn(np.array([lx]))[0]))

    # 预置核心大气泡（营造原图饱满的凝聚液滴分布）
    preset = [
        (1.22, 0.675, 0.036),
        (1.85, 0.725, 0.025),
        (2.32, 0.618, 0.035),
        (0.75, 0.555, 0.030),
        (1.30, 0.548, 0.036),
        (1.82, 0.530, 0.022),
        (2.75, 0.505, 0.033),
        (0.32, 0.455, 0.035),
        (0.85, 0.372, 0.042),
        (1.52, 0.398, 0.038),
        (2.25, 0.382, 0.032),
        (3.15, 0.355, 0.020),
        (-0.08, 0.330, 0.028),
        (0.45, 0.275, 0.024),
        (1.12, 0.268, 0.029),
        (1.90, 0.240, 0.030),
        (2.65, 0.228, 0.027),
        (3.38, 0.220, 0.028),
        (-0.45, 0.165, 0.025),
        (0.18, 0.155, 0.023),
        (0.82, 0.168, 0.019),
        (1.42, 0.172, 0.018),
        (2.30, 0.165, 0.014),
        (3.05, 0.145, 0.016),
    ]

    circles = []  # (u, v, r)
    v_floor = to_v(0.055)
    pad_env = 0.020
    pad_gap = 0.008

    # 用包络边界采样来准确估算气泡到曲线的最小距离
    u_samples = np.linspace(0.15, 0.99, 400)
    v_samples = np.array([env_v_at_u(u) for u in u_samples])

    def fits(u, v, r):
        if v - r < v_floor or v + r > env_v_at_u(u) - pad_env:
            return False
        if u - r < 0.28 or u + r > 0.97:
            return False
        # 检查到曲线各点的距离，防止气泡斜向越出陡峭边缘
        dist_env = np.hypot(u_samples - u, v_samples - v)
        if np.any(dist_env < r + pad_env * 0.85):
            return False
        for cu, cv, cr in circles:
            if np.hypot(u - cu, v - cv) < r + cr + pad_gap:
                return False
        return True

    for lx, y, r in preset:
        u, v = to_u(lx), to_v(y)
        if fits(u, v, r):
            circles.append((u, v, r))
        elif fits(u, v, r * 0.82):
            circles.append((u, v, r * 0.82))

    # 随机填充中小微气泡，让包络内部疏密有致
    radii_schedule = [
        (0.025, 0.031, 220),
        (0.016, 0.024, 420),
        (0.010, 0.015, 700),
        (0.006, 0.009, 800),
    ]
    for r_lo, r_hi, n_try in radii_schedule:
        for _ in range(n_try):
            u = rng.uniform(0.32, 0.96)
            vmax = env_v_at_u(u) - pad_env
            if vmax <= v_floor + r_lo * 2:
                continue
            v = rng.uniform(v_floor + r_lo, vmax - r_lo)
            r = rng.uniform(r_lo, r_hi)
            if fits(u, v, r):
                circles.append((u, v, r))

    return circles


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors()

    # 画布纵横比严格贴合原图 (857 x 1451, ar = 0.5906)
    fig = plt.figure(figsize=(4.80, 8.13), facecolor="#FFFFFF")

    # 两个正方形主坐标轴，精确对齐原图相对位置与间距
    ax1 = fig.add_axes([0.275, 0.578, 0.620, 0.366])
    ax2 = fig.add_axes([0.275, 0.118, 0.620, 0.366])

    # ================= Panel A: 气泡填充相变包络曲线 =================
    x_min_log, x_max_log = -4.18, 4.42
    y1_min, y1_max = 0.0, 1.0

    # 对数底坐标 (log2) 绘图，确保气泡为正圆且刻度精确分布
    ax1.set_xlim(x_min_log, x_max_log)
    ax1.set_ylim(y1_min, y1_max)

    # 先绘气泡填充（置于曲线和散点下方）
    bubbles = pack_envelope_bubbles(x_min_log, x_max_log, y1_min, y1_max, build_envelope_curve)
    for u, v, r in bubbles:
        c = Circle(
            (u, v), r,
            transform=ax1.transAxes,
            facecolor=colors["bubble"],
            edgecolor="none",
            alpha=colors["bubble_alpha"],
            zorder=1,
            clip_on=True,
        )
        ax1.add_patch(c)

    # 主题换色模式下增加极浅包络底色提升辨识度
    log2_grid = np.linspace(x_min_log, 4.25, 400)
    y_env = build_envelope_curve(log2_grid)
    if colors["use_theme"] or os.environ.get("NMA_FIG_CMAP", "").strip():
        ax1.fill_between(
            log2_grid, 0.030, y_env,
            color=colors["bubble"], alpha=0.10, linewidth=0, zorder=0.5,
        )

    # 包络曲线（品红）
    ax1.plot(log2_grid, y_env, color=colors["p1_magenta"], linewidth=1.9, zorder=3)

    # 实测散点数据 (log2(x), y, yerr)
    x_pts_mag = np.array([0.0625, 0.125, 0.25, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 10.2, 12.0, 14.2])
    y_pts_mag = np.array([0.030,  0.025, 0.030, 0.122, 0.600, 0.742, 0.718, 0.682, 0.610, 0.490, 0.325, 0.138])
    e_pts_mag = np.array([0.008,  0.006, 0.010, 0.010, 0.012, 0.012, 0.012, 0.018, 0.022, 0.052, 0.045, 0.038])

    x_pts_flat = np.array([0.0625, 0.125, 0.25, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0, 14.0, 15.8])
    y_pts_blue = np.array([0.032,  0.024, 0.034, 0.030, 0.028, 0.028, 0.030, 0.030, 0.028, 0.026, 0.024, 0.024, 0.026])
    e_pts_blue = np.array([0.018,  0.008, 0.045, 0.016, 0.010, 0.008, 0.008, 0.008, 0.008, 0.008, 0.010, 0.012, 0.012])

    y_pts_org = np.array([0.030, 0.026, 0.025, 0.028, 0.038, 0.045, 0.032, 0.035, 0.034, 0.036, 0.042, 0.048, 0.052])
    e_pts_org = np.array([0.010, 0.008, 0.012, 0.012, 0.035, 0.018, 0.010, 0.008, 0.008, 0.012, 0.016, 0.018, 0.018])

    y_pts_grn = np.array([0.030, 0.028, 0.030, 0.028, 0.028, 0.030, 0.032, 0.032, 0.038, 0.042, 0.052, 0.068, 0.062])
    e_pts_grn = np.array([0.010, 0.008, 0.010, 0.010, 0.010, 0.010, 0.010, 0.010, 0.012, 0.014, 0.018, 0.024, 0.022])

    # 基线拟合线
    base_x = np.linspace(x_min_log, 4.25, 100)
    ax1.plot(base_x, np.full_like(base_x, 0.030), color=colors["p1_orange"], linewidth=1.35, zorder=2.2)
    ax1.plot(base_x, np.full_like(base_x, 0.033), color=colors["p1_green"], linewidth=1.35, zorder=2.3)
    ax1.plot(base_x, np.full_like(base_x, 0.028), color=colors["p1_blue"], linewidth=1.35, zorder=2.4)

    # 绘制误差棒与散点
    ax1.errorbar(
        np.log2(x_pts_flat), y_pts_org, yerr=e_pts_org,
        fmt="o", color=colors["p1_orange"], markersize=4.6,
        elinewidth=0.9, capsize=2.4, capthick=0.9, zorder=3.1,
    )
    ax1.errorbar(
        np.log2(x_pts_flat), y_pts_grn, yerr=e_pts_grn,
        fmt="o", color=colors["p1_green"], markersize=4.6,
        elinewidth=0.9, capsize=2.4, capthick=0.9, zorder=3.2,
    )
    ax1.errorbar(
        np.log2(x_pts_flat), y_pts_blue, yerr=e_pts_blue,
        fmt="o", color=colors["p1_blue"], markersize=4.6,
        elinewidth=0.9, capsize=2.4, capthick=0.9, zorder=3.3,
    )
    ax1.errorbar(
        np.log2(x_pts_mag), y_pts_mag, yerr=e_pts_mag,
        fmt="o", color=colors["p1_magenta"], markersize=4.8,
        elinewidth=0.95, capsize=2.4, capthick=0.95, zorder=3.6,
    )

    # 刻度与标签
    ax1.xaxis.set_major_locator(FixedLocator([-2, 0, 2, 4]))
    ax1.xaxis.set_major_formatter(FixedFormatter(["0.25", "1", "4", "16"]))
    ax1.yaxis.set_major_locator(FixedLocator([0.0, 0.2, 0.4, 0.6, 0.8, 1.0]))
    ax1.yaxis.set_major_formatter(FixedFormatter(["0.0", "0.2", "0.4", "0.6", "0.8", "1.0"]))
    ax1.tick_params(axis="both", which="major", direction="out", length=4.5, width=1.1, labelsize=12, pad=4)

    for spine in ax1.spines.values():
        spine.set_linewidth(1.1)
        spine.set_color("#111111")

    ax1.set_xlabel("输入介质浓度 (μM)", fontsize=12.5, labelpad=6, color="#111111")
    ax1.set_ylabel("目标组分\n凝聚态占比", fontsize=12.5, labelpad=7, color="#111111", linespacing=1.22)

    # 图内彩色纯文本图例（左上）
    legend_p1 = [
        ("45 单元 · 单相 A", colors["p1_blue"]),
        ("45 单元 · 双相 B", colors["p1_orange"]),
        ("45 单元 · 单相 C", colors["p1_green"]),
        ("45 单元 · 双相 D", colors["p1_magenta"]),
    ]
    for i, (txt, col) in enumerate(legend_p1):
        ax1.text(
            0.035, 0.930 - i * 0.078, txt,
            transform=ax1.transAxes,
            color=col, fontsize=10.5, fontweight="bold",
            va="center", ha="left", zorder=5,
        )

    # 面板编号 A
    ax1.text(
        -0.37, 0.995, "A",
        transform=ax1.transAxes,
        fontsize=20, fontweight="bold", color="#000000",
        va="top", ha="left",
    )

    # ================= Panel B: 饱和结合多曲线 =================
    ax2.set_xlim(-0.55, 11.8)
    ax2.set_ylim(-0.075, 1.20)

    # 零水平虚线
    ax2.axhline(0.0, color="#111111", linestyle=":", linewidth=1.05, zorder=1)

    # 21 单元 · 双相（蓝色）
    x_21 = np.array([0.0, 0.03, 0.06, 0.12, 0.18, 0.25, 0.34, 0.45, 0.66, 0.90,
                     1.35, 1.80, 2.25, 2.75, 3.20, 3.65, 4.60, 5.50, 6.40, 7.35, 9.10, 10.95])
    y_21 = np.array([0.000, 0.028, 0.058, 0.118, 0.162, 0.218, 0.328, 0.448, 0.630, 0.830,
                     0.980, 0.986, 0.988, 0.990, 0.992, 0.994, 0.995, 0.996, 0.998, 0.998, 0.998, 0.998])
    e_21 = np.array([0.004, 0.006, 0.008, 0.012, 0.014, 0.016, 0.022, 0.028, 0.030, 0.022,
                     0.014, 0.012, 0.010, 0.010, 0.010, 0.010, 0.010, 0.010, 0.010, 0.010, 0.010, 0.010])

    # 45 单元 · 双相（品红）
    x_45 = np.array([0.0, 0.12, 0.25, 0.36, 0.48, 0.68, 0.95, 1.35, 1.75, 2.20,
                     2.70, 3.20, 3.60, 4.60, 5.50, 7.35, 9.10, 10.95])
    y_45 = np.array([0.000, 0.160, 0.340, 0.542, 0.762, 0.942, 1.052, 1.062, 1.058, 1.052,
                     1.045, 1.042, 1.030, 1.018, 1.032, 0.996, 0.988, 0.972])
    e_45 = np.array([0.004, 0.015, 0.024, 0.028, 0.024, 0.018, 0.014, 0.012, 0.012, 0.012,
                     0.014, 0.014, 0.014, 0.022, 0.022, 0.014, 0.014, 0.014])

    # 100 单元 · 双相（绿色）
    x_100 = np.array([0.0, 0.12, 0.20, 0.28, 0.36, 0.48, 0.70, 0.90, 1.35, 2.75, 5.50, 9.10, 10.95])
    y_100 = np.array([0.000, 0.348, 0.540, 0.678, 0.870, 0.942, 0.958, 0.970, 0.982, 0.990, 0.992, 0.992, 0.992])
    e_100 = np.array([0.004, 0.022, 0.028, 0.026, 0.020, 0.015, 0.014, 0.012, 0.012, 0.010, 0.010, 0.010, 0.010])

    # 分段线性拟合理想曲线（黑细线，贴合原图风格）
    def plot_binding_fit(x_knee, y_plat, line_color="#111111"):
        xg = np.array([0.0, x_knee, 10.95])
        yg = np.array([0.0, y_plat, y_plat])
        ax2.plot(xg, yg, color=line_color, linewidth=0.85, zorder=2.0)

    plot_binding_fit(0.45, 0.988)
    plot_binding_fit(0.68, 1.015)
    plot_binding_fit(1.08, 0.994)

    # 误差棒与黑边实心圆点（先绿、后品红、再蓝，确保层次清晰）
    series_p2 = [
        (x_100, y_100, e_100, colors["p2_green"], 3.2),
        (x_45, y_45, e_45, colors["p2_magenta"], 3.4),
        (x_21, y_21, e_21, colors["p2_blue"], 3.6),
    ]
    for xs, ys, es, col, zo in series_p2:
        ax2.errorbar(
            xs, ys, yerr=es,
            fmt="none", ecolor="#111111", elinewidth=0.75,
            capsize=2.1, capthick=0.75, zorder=zo - 0.1,
        )
        ax2.plot(
            xs, ys,
            linestyle="none", marker="o", markersize=5.6,
            markerfacecolor=col, markeredgecolor="#000000",
            markeredgewidth=0.9, zorder=zo,
        )

    # 刻度与标签
    ax2.xaxis.set_major_locator(FixedLocator([0, 2, 4, 6, 8, 10]))
    ax2.yaxis.set_major_locator(FixedLocator([0.0, 0.3, 0.6, 0.9, 1.2]))
    ax2.yaxis.set_major_formatter(FixedFormatter(["0.0", "0.3", "0.6", "0.9", "1.2"]))
    ax2.tick_params(axis="both", which="major", direction="out", length=4.5, width=1.1, labelsize=12, pad=4)

    for spine in ax2.spines.values():
        spine.set_linewidth(1.1)
        spine.set_color("#111111")

    ax2.set_xlabel("摩尔配比（双相介质 / 基准）", fontsize=12.5, labelpad=6, color="#111111")
    ax2.set_ylabel("双相介质结合比例", fontsize=12.5, labelpad=8, color="#111111")

    # 图内彩色纯文本图例（中右）
    legend_p2 = [
        ("21 单元 · 双相", colors["p2_blue"]),
        ("45 单元 · 双相", colors["p2_magenta"]),
        ("100 单元 · 双相", colors["p2_green"]),
    ]
    for i, (txt, col) in enumerate(legend_p2):
        ax2.text(
            0.555, 0.725 - i * 0.088, txt,
            transform=ax2.transAxes,
            color=col, fontsize=10.5, fontweight="bold",
            va="center", ha="left", zorder=5,
        )

    # 面板编号 B
    ax2.text(
        -0.37, 1.11, "B",
        transform=ax2.transAxes,
        fontsize=20, fontweight="bold", color="#000000",
        va="top", ha="left",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
