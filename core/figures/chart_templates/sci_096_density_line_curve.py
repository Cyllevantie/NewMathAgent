# -*- coding: utf-8 -*-
"""
多参数敏感性不确定度密度分布与预测置信带复合面板
(1:1 像素级风格复刻自 Nature Climate Change 复合面板，脱敏为通用数理建模敏感性分析)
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
import matplotlib.gridspec as gridspec
import matplotlib.ticker as mticker

# 兼容导入 NewMathAgent 实时换色调色板
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette
except Exception:
    get_palette = None

# 全局字体与出版级排版参数
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.95
plt.rcParams["xtick.major.width"] = 0.95
plt.rcParams["ytick.major.width"] = 0.95
plt.rcParams["xtick.major.size"] = 4.2
plt.rcParams["ytick.major.size"] = 4.2


def _resolve_colors() -> tuple[str, str, str]:
    """默认 100% 忠实原图配色（珊瑚红 / 电光青绿 / 暖灰置信带）；支持环境变量实时换色。"""
    use_env = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_env and get_palette is not None:
        pal = get_palette("auto")
        if len(pal) >= 2:
            c_short = pal[0]
            c_long = pal[1]
            c_band = "#C4C6CA"
            return c_short, c_long, c_band
    return "#FA7468", "#00BFC4", "#C8C8CA"


def _style_clean_ax(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(axis="both", which="major", colors="#1A1A1A", labelsize=9.8, pad=4)
    ax.tick_params(axis="both", which="minor", length=0)
    ax.grid(False)


def _panel_tag(ax: plt.Axes, letter: str, dx: float = -0.155, dy: float = 0.975) -> None:
    ax.text(
        dx, dy, letter,
        transform=ax.transAxes,
        fontsize=14.8,
        fontweight="bold",
        fontfamily="DejaVu Sans",
        color="#111111",
        va="bottom",
        ha="left",
    )


def _set_log_y(ax: plt.Axes) -> None:
    ax.set_yscale("log")
    ax.set_ylim(10 ** (-0.61), 10 ** (1.09))
    ticks = [10 ** (-0.5), 1.0, 10 ** (0.5), 10.0]
    labels = [r"$10^{-0.5}$", r"$10^{0}$", r"$10^{0.5}$", r"$10^{1}$"]
    ax.set_yticks(ticks)
    ax.set_yticklabels(labels, fontsize=9.8)
    ax.yaxis.set_minor_locator(mticker.NullLocator())
    ax.set_ylabel("归一化代价", fontsize=10.8, labelpad=4, color="#141414")


def _draw_band_curve(
    ax: plt.Axes,
    x: np.ndarray,
    log_y: np.ndarray,
    log_hw: np.ndarray,
    color: str,
    band_color: str,
    lw: float = 2.15,
) -> None:
    y_med = 10.0 ** log_y
    y_lo = 10.0 ** (log_y - log_hw)
    y_hi = 10.0 ** (log_y + log_hw)
    ax.fill_between(x, y_lo, y_hi, color=band_color, alpha=0.58, linewidth=0, zorder=1)
    ax.plot(x, y_med, color=color, linewidth=lw, solid_capstyle="round", zorder=3)


def main() -> None:
    rng = np.random.default_rng(202604667)
    c_short, c_long, c_band = _resolve_colors()

    # 精确匹配原图 1626 x 1660 (ar=0.980)
    fig = plt.figure(figsize=(8.6, 8.78), facecolor="#FFFFFF")

    # 3 行 x 2 列布局：顶部面板 a 居中（与原图一样略收窄于下方双列总宽）
    gs_outer = gridspec.GridSpec(
        3, 1,
        height_ratios=[1.48, 1.0, 1.0],
        hspace=0.38,
        left=0.095, right=0.975, top=0.958, bottom=0.068,
    )
    gs_top = gridspec.GridSpecFromSubplotSpec(
        1, 3, subplot_spec=gs_outer[0], width_ratios=[0.17, 1.0, 0.11], wspace=0.0
    )
    gs_mid = gridspec.GridSpecFromSubplotSpec(
        1, 2, subplot_spec=gs_outer[1], wspace=0.255
    )
    gs_bot = gridspec.GridSpecFromSubplotSpec(
        1, 2, subplot_spec=gs_outer[2], wspace=0.255
    )

    ax_a = fig.add_subplot(gs_top[1])
    ax_b = fig.add_subplot(gs_mid[0])
    ax_c = fig.add_subplot(gs_mid[1])
    ax_d = fig.add_subplot(gs_bot[0])
    ax_e = fig.add_subplot(gs_bot[1])

    # ==================== 面板 a: 对数坐标密度分布 + 边缘地毯图 (Rug) ====================
    _style_clean_ax(ax_a)
    _panel_tag(ax_a, "a", dx=-0.042, dy=0.992)

    # 合成两组与原图形态 1:1 对应的对数空间样本
    # 短期响应 (珊瑚红): 集中于 10^0 附近，峰值 ~1.52，轻微右偏拖尾
    s_short_main = rng.normal(loc=-0.03, scale=0.22, size=2400)
    s_short_tail = rng.normal(loc=0.58, scale=0.34, size=340)
    log_short = np.concatenate([s_short_main, s_short_tail])
    log_short = log_short[(log_short >= -1.2) & (log_short <= 1.65)]

    # 长期响应 (电光青绿): 宽峰位于 10^-0.28，峰值 ~0.50，明显右偏长尾延展至 10^2.6
    s_long_1 = rng.normal(loc=-0.42, scale=0.47, size=1500)
    s_long_2 = rng.normal(loc=0.38, scale=0.58, size=1100)
    s_long_3 = rng.normal(loc=1.22, scale=0.52, size=360)
    log_long = np.concatenate([s_long_1, s_long_2, s_long_3])
    log_long = log_long[(log_long >= -1.78) & (log_long <= 2.68)]

    gx = np.linspace(-1.82, 2.75, 600)
    kde_short = gaussian_kde(log_short, bw_method=0.30)
    kde_long = gaussian_kde(log_long, bw_method=0.32)
    y_short = kde_short(gx)
    y_long = kde_long(gx)
    # 精确锚定峰值高度至原图 1.52 与 0.50
    y_short = y_short * (1.515 / np.max(y_short))
    y_long = y_long * (0.495 / np.max(y_long))

    ax_a.set_xscale("log")
    ax_a.plot(10.0 ** gx, y_short, color=c_short, linewidth=2.85, label="短期响应", zorder=4)
    ax_a.plot(10.0 ** gx, y_long, color=c_long, linewidth=2.85, label="长期响应", zorder=3)

    # 边缘 Rug 刻度（上下分列，复刻原图沿 y=0 的双色密集地毯线）
    rug_short = rng.choice(log_short, size=min(980, len(log_short)), replace=False)
    rug_long = rng.choice(log_long, size=min(1150, len(log_long)), replace=False)
    ax_a.plot(
        [10.0 ** (-1.80), 10.0 ** (2.78)], [0.0, 0.0],
        color=c_short, linewidth=1.05, alpha=0.88, zorder=2
    )
    ax_a.vlines(10.0 ** rug_short, 0.0, 0.028, colors=c_short, linewidth=0.72, alpha=0.80, zorder=2)
    ax_a.vlines(10.0 ** rug_long, -0.032, 0.0, colors=c_long, linewidth=0.72, alpha=0.82, zorder=2)

    ax_a.set_xlim(10.0 ** (-2.75), 10.0 ** (2.76))
    ax_a.set_ylim(-0.085, 1.62)
    ax_a.set_xticks([1e-2, 1e-1, 1e0, 1e1, 1e2])
    ax_a.set_xticklabels([r"$10^{-2}$", r"$10^{-1}$", r"$10^{0}$", r"$10^{1}$", r"$10^{2}$"], fontsize=9.8)
    ax_a.xaxis.set_minor_locator(mticker.NullLocator())
    ax_a.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax_a.set_yticklabels(["0", "0.5", "1.0", "1.5"], fontsize=9.8)
    ax_a.set_xlabel("归一化现值代价", fontsize=10.8, labelpad=4, color="#141414")
    ax_a.set_ylabel("概率密度", fontsize=10.8, labelpad=5, color="#141414")

    leg = ax_a.legend(
        loc="upper right",
        bbox_to_anchor=(0.74, 0.99),
        frameon=False,
        fontsize=10.6,
        handlelength=1.05,
        handletextpad=0.5,
        labelspacing=0.35,
    )
    for line in leg.get_lines():
        line.set_linewidth(2.3)

    # ==================== 面板 b: 折现率 (%) ====================
    _style_clean_ax(ax_b)
    _set_log_y(ax_b)
    _panel_tag(ax_b, "b")

    xb = np.linspace(1.0, 7.0, 160)
    # 长期响应：陡峭凹向上递减，约 x=3.45 处与短期响应交叉
    yb_long = 0.87 - 0.392 * (xb - 1.0) + 0.051 * (xb - 1.0) ** 2 - 0.0035 * (xb - 1.0) ** 3
    yb_long_hw = 0.068 - 0.032 * np.exp(-((xb - 3.45) / 1.4) ** 2) + 0.004 * (xb - 1.0)
    # 短期响应：平缓近似线性微降
    yb_short = 0.165 - 0.043 * (xb - 1.0) + 0.0008 * (xb - 1.0) ** 2
    yb_short_hw = 0.026 + 0.006 * np.abs(xb - 3.5) / 3.5

    _draw_band_curve(ax_b, xb, yb_long, yb_long_hw, c_long, c_band)
    _draw_band_curve(ax_b, xb, yb_short, yb_short_hw, c_short, c_band)

    ax_b.set_xlim(0.7, 7.3)
    ax_b.set_xticks([2, 4, 6])
    ax_b.set_xticklabels(["2", "4", "6"], fontsize=9.8)
    ax_b.set_xlabel("折现率 (%)", fontsize=10.8, labelpad=4, color="#141414")

    # ==================== 面板 c: 年策略失效概率 (对数 X) ====================
    _style_clean_ax(ax_c)
    _set_log_y(ax_c)
    _panel_tag(ax_c, "c")

    xc_log = np.linspace(-4.0, -1.0, 160)
    xc = 10.0 ** xc_log
    t = xc_log + 4.0  # 0..3
    # 长期响应：左端平缓位于 -0.22，过 10^-3 后急速抬升至 +0.72，约 3.5e-3 处交叉
    raw_c = 1.0 / (1.0 + np.exp(-2.35 * (t - 2.08))) + 0.16 * np.maximum(0.0, t - 1.75)
    yc_long = -0.22 + 0.94 * (raw_c - raw_c[0]) / (raw_c[-1] - raw_c[0])
    yc_long_hw = 0.092 * np.exp(-((t - 0.0) / 0.95) ** 2) + 0.026 + 0.088 * np.exp(-((t - 3.0) / 0.78) ** 2)

    # 短期响应：左端水平贴近 10^0，右端温和上翘至 ~0.23
    yc_short = -0.025 + 0.008 * np.maximum(0.0, t - 1.1) + 0.245 * (np.maximum(0.0, t - 1.35) / 1.65) ** 2.15
    yc_short_hw = 0.056 * np.exp(-((t - 0.0) / 0.6) ** 2) + 0.018 + 0.028 * (t / 3.0) ** 2

    ax_c.set_xscale("log")
    _draw_band_curve(ax_c, xc, yc_long, yc_long_hw, c_long, c_band)
    _draw_band_curve(ax_c, xc, yc_short, yc_short_hw, c_short, c_band)

    ax_c.set_xlim(10.0 ** (-4.14), 10.0 ** (-0.86))
    ax_c.set_xticks([1e-4, 1e-3, 1e-2, 1e-1])
    ax_c.set_xticklabels([r"$10^{-4}$", r"$10^{-3}$", r"$10^{-2}$", r"$10^{-1}$"], fontsize=9.8)
    ax_c.xaxis.set_minor_locator(mticker.NullLocator())
    ax_c.set_xlabel("年策略失效概率", fontsize=10.8, labelpad=4, color="#141414")

    # ==================== 面板 d: 控制倾角 (°) ====================
    _style_clean_ax(ax_d)
    _set_log_y(ax_d)
    _panel_tag(ax_d, "d")

    xd = np.linspace(1.5, 40.5, 160)
    td = (xd - 1.5) / 39.0
    # 长期响应：平滑微凸上升，约 x=8.2 处交叉，末端 ~0.68
    yd_long = -0.27 + 1.18 * (td ** 0.78) - 0.23 * td ** 2
    yd_long_hw = 0.078 * np.exp(-((td - 0.0) / 0.16) ** 2) + 0.024 + 0.105 * (td ** 1.45)

    # 短期响应：平稳上升至 ~0.31
    yd_short = -0.058 + 0.295 * td + 0.075 * td ** 2.3
    yd_short_hw = 0.026 * (1.0 - 0.4 * td) + 0.052 * (td ** 1.7)

    _draw_band_curve(ax_d, xd, yd_long, yd_long_hw, c_long, c_band)
    _draw_band_curve(ax_d, xd, yd_short, yd_short_hw, c_short, c_band)

    ax_d.set_xlim(0.2, 41.8)
    ax_d.set_xticks([10, 20, 30, 40])
    ax_d.set_xticklabels(["10", "20", "30", "40"], fontsize=9.8)
    ax_d.set_xlabel("控制倾角 (°)", fontsize=10.8, labelpad=4, color="#141414")

    # ==================== 面板 e: 扰动损失系数 ====================
    _style_clean_ax(ax_e)
    _set_log_y(ax_e)
    _panel_tag(ax_e, "e")

    xe = np.linspace(0.0, 4.12, 180)
    # 长期响应：0 处陡起（-0.43），0.53 处交叉，随后逐渐饱和趋平于 ~0.63
    ye_long = -0.43 + 1.07 * (1.0 - np.exp(-xe / 0.92)) + 0.015 * np.sin(np.minimum(xe, 3.0) * 1.1)
    ye_long_hw = 0.052 * np.exp(-((xe - 0.0) / 0.28) ** 2) + 0.032 + 0.115 * (xe / 4.12) ** 0.95

    # 短期响应：平滑缓慢上升趋平于 ~0.27
    ye_short = -0.095 + 0.378 * (1.0 - np.exp(-xe / 1.85))
    ye_short_hw = 0.018 + 0.030 * (xe / 4.12) ** 0.85

    _draw_band_curve(ax_e, xe, ye_long, ye_long_hw, c_long, c_band)
    _draw_band_curve(ax_e, xe, ye_short, ye_short_hw, c_short, c_band)

    ax_e.set_xlim(-0.22, 4.24)
    ax_e.set_xticks([0, 1, 2, 3, 4])
    ax_e.set_xticklabels(["0", "1", "2", "3", "4"], fontsize=9.8)
    ax_e.set_xlabel(r"扰动损失系数 (% 产出 $\mathrm{K}^{-2}$)", fontsize=10.8, labelpad=4, color="#141414")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00096.png")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
