# -*- coding: utf-8 -*-
"""
d00541: 双轴时序监测分区图（独立纯代码复刻，已中文化与去域化）
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator, make_interp_spline

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认严格还原原图配色；换色环境变量启用时切换到目标主题色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    is_recolor = bool(pal_env or custom_env or cmap_env)

    if not is_recolor:
        return {
            "is_recolor": False,
            "primary": "#535352",
            "secondary": "#F15D5D",
            "axis_gray": "#737374",
            "label_gray": "#535352",
            "icon": "#737374",
            "band": "#FCEEE4",
            "band_alpha": 0.72,
            "title": "#0D0D0D",
            "text": "#0D0D0D",
            "bg_tint": None,
        }

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#4DBBD5", "#00A087", "#3C5488", "#F39B7F"]
        c_primary = pal[1]
        c_secondary = pal[0]
        c_band = pal[2]
        c_icon = pal[3]
    else:
        cmap = plt.get_cmap(cmap_env)
        c_primary = cmap(0.22)
        c_secondary = cmap(0.82)
        c_band = cmap(0.55)
        c_icon = cmap(0.35)

    return {
        "is_recolor": True,
        "primary": c_primary,
        "secondary": c_secondary,
        "axis_gray": c_primary,
        "label_gray": c_primary,
        "icon": c_icon,
        "band": c_band,
        "band_alpha": 0.34,
        "title": c_primary,
        "text": c_primary,
        "bg_tint": None,
    }


def _smooth_xy(x, y, n=360, method="pchip", clip_min=None, clip_max=None):
    xs = np.linspace(x[0], x[-1], n)
    if method == "pchip":
        ys = PchipInterpolator(x, y)(xs)
    else:
        ys = make_interp_spline(x, y, k=3)(xs)
    if clip_min is not None or clip_max is not None:
        ys = np.clip(ys, clip_min, clip_max)
    return xs, ys


def _draw_device_glyph(ax, cx, cy, color):
    """在原图左上图标区域绘制极简抽象监测终端轮廓（中性几何符号）。"""
    # 主机身（微收腰圆角柱体）
    body_pts = [
        (cx - 0.022, cy - 0.036),
        (cx + 0.022, cy - 0.036),
        (cx + 0.027, cy - 0.012),
        (cx + 0.024, cy + 0.030),
        (cx + 0.016, cy + 0.048),
        (cx - 0.016, cy + 0.048),
        (cx - 0.024, cy + 0.030),
        (cx - 0.027, cy - 0.012),
    ]
    ax.add_patch(Polygon(body_pts, closed=True, facecolor=color, edgecolor="none", zorder=3))
    # 顶部传感器探头穹顶
    ax.add_patch(Circle((cx, cy + 0.056), radius=0.016, facecolor=color, edgecolor="none", zorder=3))
    # 底部双支撑脚
    ax.add_patch(FancyBboxPatch(
        (cx - 0.016, cy - 0.068), 0.010, 0.034,
        boxstyle="round,pad=0.002,rounding_size=0.004",
        facecolor=color, edgecolor="none", zorder=3,
    ))
    ax.add_patch(FancyBboxPatch(
        (cx + 0.006, cy - 0.068), 0.010, 0.034,
        boxstyle="round,pad=0.002,rounding_size=0.004",
        facecolor=color, edgecolor="none", zorder=3,
    ))
    # 底座横托
    ax.add_patch(FancyBboxPatch(
        (cx - 0.020, cy - 0.072), 0.040, 0.007,
        boxstyle="round,pad=0.001,rounding_size=0.003",
        facecolor=color, edgecolor="none", zorder=3,
    ))


def build_figure():
    c = _resolve_colors()

    # 参考图尺寸 1011x917 (AR = 1.1025)
    fig = plt.figure(figsize=(7.60, 6.89), facecolor="#FFFFFF")

    # 覆盖全画布的透明背景层用于放置顶部标题、子图字母、抽象设备图标
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")

    # 顶部居中标题（对应原图顶部居中标题位置）
    ax_bg.text(
        0.550, 0.935, "双通道时序监测",
        ha="center", va="center", fontsize=19, color=c["title"], fontweight="normal",
    )

    # 左上子图编号、中性监测终端图标与工况标题
    ax_bg.text(
        0.060, 0.800, "G",
        ha="center", va="center", fontsize=30, fontweight="bold", color=c["title"],
    )
    _draw_device_glyph(ax_bg, cx=0.205, cy=0.805, color=c["icon"])
    ax_bg.text(
        0.292, 0.788, "瞬态波动工况",
        ha="left", va="center", fontsize=22, fontweight="bold", color=c["title"],
    )

    # 共享横坐标采样点（与原图 10 个方形标记和 8 个刻度完全对齐）
    x_pts = np.array([0.25, 1.00, 1.75, 3.00, 3.50, 4.00, 4.75, 5.50, 6.25, 7.00])
    x_ticks = np.arange(0, 8, 1)
    xlim = (-0.25, 7.50)

    # 上方子图：工作温度 (°C)
    ax_top = fig.add_axes([0.239, 0.526, 0.552, 0.162], facecolor="#FFFFFF")
    temp_y = np.array([36.02, 36.22, 35.82, 35.63, 35.72, 36.24, 35.62, 36.08, 36.64, 35.78])
    xs_t, ys_t = _smooth_xy(x_pts, temp_y, n=320, method="spline")

    ax_top.plot(xs_t, ys_t, color=c["primary"], linewidth=1.35, zorder=2)
    ax_top.scatter(
        x_pts, temp_y, s=16, marker="s", color=c["primary"], edgecolors="none", zorder=3,
    )
    ax_top.set_xlim(*xlim)
    ax_top.set_ylim(33.1, 38.9)
    ax_top.set_xticks(x_ticks)
    ax_top.set_xticklabels([])
    ax_top.set_yticks([34, 36, 38])
    ax_top.tick_params(axis="x", direction="out", length=4.5, width=0.9, color=c["axis_gray"])
    ax_top.tick_params(
        axis="y", direction="out", length=4.5, width=0.9,
        color=c["axis_gray"], labelcolor=c["label_gray"], labelsize=20, pad=6,
    )
    ax_top.set_ylabel("工作温度 (°C)", fontsize=16, color=c["label_gray"], labelpad=14)
    for sp in ax_top.spines.values():
        sp.set_color(c["axis_gray"])
        sp.set_linewidth(1.0)

    # 下方子图：双轴主/副通道信号幅值
    ax_bot = fig.add_axes([0.239, 0.063, 0.552, 0.387], facecolor="#FFFFFF")
    ax_right = ax_bot.twinx()

    # 3 个淡色纵向高亮事件分区带
    bands = [(3.98, 4.38), (4.95, 5.36), (6.16, 6.56)]
    for x0, x1 in bands:
        ax_bot.add_patch(Rectangle(
            (x0, -55), x1 - x0, 1605,
            facecolor=c["band"], edgecolor="none", alpha=c["band_alpha"], zorder=0,
        ))

    # 主通道数据（左侧坐标轴，0 ~ 1500）
    ch1_y = np.array([105, 138, 162, 1232, 920, 908, 120, 124, 302, 560], dtype=float)
    xs_1, ys_1 = _smooth_xy(x_pts, ch1_y, n=420, method="pchip", clip_min=15.0, clip_max=1480.0)

    # 副通道数据（右侧坐标轴，0 ~ 60）
    ch2_y = np.array([4.0, 6.1, 5.0, 29.8, 28.5, 29.5, 10.0, 8.6, 4.7, 13.6], dtype=float)
    xs_2, ys_2 = _smooth_xy(x_pts, ch2_y, n=420, method="pchip", clip_min=1.0, clip_max=58.0)

    ax_bot.plot(xs_1, ys_1, color=c["primary"], linewidth=1.35, zorder=2)
    ax_bot.scatter(
        x_pts, ch1_y, s=16, marker="s", color=c["primary"], edgecolors="none", zorder=4,
    )

    ax_right.plot(xs_2, ys_2, color=c["secondary"], linewidth=1.25, zorder=3)
    ax_right.scatter(
        x_pts, ch2_y, s=16, marker="s", color=c["secondary"], edgecolors="none", zorder=5,
    )

    # 轴范围、刻度与边框
    ax_bot.set_xlim(*xlim)
    ax_bot.set_ylim(-50, 1550)
    ax_bot.set_xticks(x_ticks)
    ax_bot.set_xticklabels([])
    ax_bot.set_yticks([0, 500, 1000, 1500])
    ax_bot.tick_params(axis="x", direction="out", length=4.5, width=0.9, color=c["axis_gray"])
    ax_bot.tick_params(
        axis="y", direction="out", length=4.5, width=0.9,
        color=c["axis_gray"], labelcolor=c["label_gray"], labelsize=20, pad=6,
    )
    ax_bot.set_ylabel("主通道幅值 (a.u.)", fontsize=17.5, color=c["label_gray"], labelpad=8)

    ax_right.set_ylim(-2.0, 62.0)
    ax_right.set_yticks([0, 20, 40, 60])
    ax_right.tick_params(
        axis="y", direction="out", length=4.5, width=0.9,
        color=c["secondary"], labelcolor=c["secondary"], labelsize=20, pad=8,
    )
    ax_right.set_ylabel("副通道幅值 (a.u.)", fontsize=17.5, color=c["secondary"], labelpad=14)

    for sp_name, sp in ax_bot.spines.items():
        if sp_name == "right":
            sp.set_visible(False)
        else:
            sp.set_color(c["axis_gray"])
            sp.set_linewidth(1.0)
    for sp_name, sp in ax_right.spines.items():
        if sp_name == "right":
            sp.set_color(c["axis_gray"])
            sp.set_linewidth(1.0)
        else:
            sp.set_visible(False)

    # 图内工况事件标注（与曲线保持充裕净空）
    ax_right.text(
        4.05, 54.6, "热扰动峰值",
        ha="center", va="center", fontsize=16.5, color=c["text"], zorder=6,
    )
    ax_right.text(
        3.12, 4.2, "低频振荡",
        ha="center", va="center", fontsize=16.5, color=c["text"], zorder=6,
    )
    ax_right.text(
        6.35, 41.5, "高频抖动、\n低频振荡与\n基线毛刺",
        ha="center", va="center", fontsize=14.5, color=c["text"], linespacing=1.30, zorder=6,
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
