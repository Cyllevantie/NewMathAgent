# -*- coding: utf-8 -*-
"""d00020: 24小时周期负荷与系统相位分布极坐标玫瑰图（1:1 复刻 Nature 经典布局）"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, Wedge

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette
except Exception:
    def get_palette(name: str = "auto"):
        return ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]


def _configure_style() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    use_dynamic = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_dynamic:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            c_day = str(pal[0])
            c_night = str(pal[1])
            c_bar = str(pal[2])
        elif len(pal) >= 2:
            c_day, c_night, c_bar = str(pal[0]), str(pal[1]), "#475569"
        else:
            c_day, c_night, c_bar = "#FFEE60", "#929DFE", "#5B5C6F"
    else:
        # 原图精确采样主色：亮黄 #FFEE60、淡紫蓝 #929DFE、深灰紫 #5B5C6F
        c_day = "#FFEE60"
        c_night = "#929DFE"
        c_bar = "#5B5C6F"

    return {
        "day": c_day,
        "night": c_night,
        "bar": c_bar,
        "ring_outer": "#D9DBE2",
        "ink": "#141418",
        "white": "#FFFFFF",
    }


def main() -> None:
    _configure_style()
    colors = _resolve_colors()

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00020.png"
    )

    # ── 1. 24 小时周期相位频次数据（每 15° 一格，0=正北 00:00 顺时针） ──
    # 精确复刻原图各扇区柱高分布与西北象限主峰形态
    counts = np.array([
        112,  # 00:00–01:00 (0°–15°)
        126,  # 01:00–02:00 (15°–30°)
        74,   # 02:00–03:00 (30°–45°)
        116,  # 03:00–04:00 (45°–60°)
        110,  # 04:00–05:00 (60°–75°)
        142,  # 05:00–06:00 (75°–90°)
        98,   # 06:00–07:00 (90°–105°)
        54,   # 07:00–08:00 (105°–120°)
        66,   # 08:00–09:00 (120°–135°)
        98,   # 09:00–10:00 (135°–150°, 东南小尖角)
        60,   # 10:00–11:00 (150°–165°)
        38,   # 11:00–12:00 (165°–180°)
        26,   # 12:00–13:00 (180°–195°)
        22,   # 13:00–14:00 (195°–210°)
        20,   # 14:00–215° (210°–225°)
        24,   # 15:00–16:00 (225°–240°)
        26,   # 16:00–17:00 (240°–255°)
        32,   # 17:00–18:00 (255°–270°)
        62,   # 18:00–19:00 (270°–285°, 黄区贴水平线上缘)
        298,  # 19:00–20:00 (285°–300°, 蓝区首格次峰)
        424,  # 20:00–21:00 (300°–315°, 全场最高主峰)
        304,  # 21:00–22:00 (315°–330°)
        206,  # 22:00–23:00 (330°–345°)
        112,  # 23:00–24:00 (345°–360°)
    ], dtype=float)

    n_bins = 24
    bin_width = 2.0 * np.pi / n_bins
    # 每个柱中心角度：7.5°, 22.5°, ..., 352.5°
    thetas = (np.arange(n_bins) + 0.5) * bin_width

    r_max = 446.0

    # ── 2. 精确按原图 541×587 (aspect=0.922) 构建极坐标画布 ──
    fig = plt.figure(figsize=(5.41, 5.87), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.180, 0.132, 0.742, 0.654], projection="polar")
    ax.set_facecolor("#FFFFFF")
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_ylim(0.0, r_max)

    # 关闭默认极坐标网格与边框，改为精确分层矢量绘制
    ax.grid(False)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.spines["polar"].set_visible(False)

    # ── 3. 双态背景扇区（07:00–19:00 亮黄高负荷态，19:00–07:00 淡紫蓝低负荷态） ──
    theta_day = np.linspace(np.deg2rad(105.0), np.deg2rad(285.0), 240)
    ax.fill_between(
        theta_day,
        0.0,
        r_max,
        color=colors["day"],
        alpha=0.95,
        linewidth=0,
        zorder=1.0,
    )
    theta_night = np.linspace(np.deg2rad(285.0), np.deg2rad(465.0), 240)
    ax.fill_between(
        theta_night,
        0.0,
        r_max,
        color=colors["night"],
        alpha=0.95,
        linewidth=0,
        zorder=1.0,
    )

    # ── 4. 白色同心圆环网格（r = 100, 200, 300, 400）与 24 小时辐射白线 ──
    t_full = np.linspace(0.0, 2.0 * np.pi, 400)
    for r_ring in (100.0, 200.0, 300.0, 400.0):
        ax.plot(
            t_full,
            np.full_like(t_full, r_ring),
            color=colors["white"],
            lw=2.15,
            zorder=2.0,
        )

    # 辐射白线：排除 0/90/180/270（黑十字线）与 105/285（双态色彩分界）
    skip_deg = {0, 90, 105, 180, 270, 285}
    for deg in range(0, 360, 15):
        if deg in skip_deg:
            continue
        ang = np.deg2rad(deg)
        ax.plot(
            [ang, ang],
            [0.0, r_max],
            color=colors["white"],
            lw=2.05,
            zorder=2.0,
        )

    # ── 5. 十字细黑基准线（0°–180° 与 90°–270°）与最外圈浅灰细边框 ──
    for deg in (0, 90, 180, 270):
        ang = np.deg2rad(deg)
        ax.plot(
            [ang, ang],
            [0.0, r_max],
            color=colors["ink"],
            lw=0.88,
            zorder=2.5,
        )
    ax.plot(
        t_full,
        np.full_like(t_full, r_max),
        color=colors["ring_outer"],
        lw=1.35,
        zorder=2.6,
    )

    # ── 6. 玫瑰扇形柱（半透明深灰填充 + 纯黑细轮廓，复刻底层网格微透质感） ──
    bar_rgba = mcolors.to_rgba(colors["bar"], alpha=0.85)
    ax.bar(
        thetas,
        counts,
        width=bin_width,
        bottom=0.0,
        align="center",
        color=bar_rgba,
        edgecolor=colors["ink"],
        linewidth=1.15,
        zorder=4.0,
    )

    # 叠加极轻的底层网格轮廓呼应原图“微透白环”层次感
    for r_ring in (100.0, 200.0, 300.0, 400.0):
        ax.plot(
            t_full,
            np.full_like(t_full, r_ring),
            color=colors["white"],
            lw=0.95,
            alpha=0.26,
            zorder=4.2,
        )

    ax.scatter([0.0], [0.0], s=18, color=colors["ink"], zorder=5.0)

    # ── 7. 径向刻度与指标标注 ──
    ax.text(
        np.deg2rad(186.5),
        136.0,
        "100",
        fontsize=13.2,
        color=colors["ink"],
        ha="right",
        va="center",
        zorder=6.0,
    )
    ax.text(
        np.deg2rad(183.0),
        398.0,
        "400",
        fontsize=13.2,
        color=colors["ink"],
        ha="right",
        va="center",
        zorder=6.0,
    )
    ax.text(
        np.deg2rad(175.0),
        262.0,
        "#P",
        fontsize=13.8,
        color=colors["ink"],
        ha="left",
        va="center",
        zorder=6.0,
    )

    # ── 8. 顶部/底部相位时刻标注（简洁脱敏，字长匹配原图 12 a.m. / 12 p.m.） ──
    cx = 0.180 + 0.742 * 0.5
    fig.text(
        cx,
        0.822,
        "00:00 低谷",
        fontsize=13.8,
        color=colors["ink"],
        ha="center",
        va="center",
    )
    fig.text(
        cx,
        0.098,
        "12:00 高峰",
        fontsize=13.8,
        color=colors["ink"],
        ha="center",
        va="center",
    )

    # ── 9. 左上角面板字母 b ──
    fig.text(
        0.068,
        0.928,
        "b",
        fontsize=20.0,
        fontweight="bold",
        color="#050507",
        ha="left",
        va="top",
    )

    # ── 10. 保留四边轻量透明定位点以锁定 541×587 精准纵横比 ──
    fig.add_artist(
        plt.Line2D([0.004, 0.996], [0.004, 0.004], transform=fig.transFigure, alpha=0.0)
    )
    fig.add_artist(
        plt.Line2D([0.004, 0.996], [0.996, 0.996], transform=fig.transFigure, alpha=0.0)
    )

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
