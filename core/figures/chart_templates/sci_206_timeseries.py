# -*- coding: utf-8 -*-
"""
d00206 — Nat Microbiol 风格 | 上下联动双轴事件标注时序图
1:1 复刻并术语脱敏中文化，支持 NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP 换色钩子。
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认严格使用原图精确配色；传入换色环境变量时动态切换。"""
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_theme:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            cmap = plt.get_cmap(cmap_name or "viridis")
            pal = [matplotlib.colors.to_hex(cmap(v)) for v in (0.12, 0.40, 0.68, 0.90)]
        col_len = pal[0]
        col_a = pal[1]
        col_b = pal[2]
        col_delta = pal[3]
        col_ev1 = pal[0]
        col_ev2 = pal[3]
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        col_len = matplotlib.colors.to_hex(cmap(0.10))
        col_a = matplotlib.colors.to_hex(cmap(0.42))
        col_b = matplotlib.colors.to_hex(cmap(0.68))
        col_delta = matplotlib.colors.to_hex(cmap(0.92))
        col_ev1 = col_len
        col_ev2 = col_delta
    else:
        col_len = "#080808"
        col_a = "#C424C5"
        col_b = "#28C4C5"
        col_delta = "#FBB43E"
        col_ev1 = "#080808"
        col_ev2 = "#F39752"

    return {
        "len": col_len,
        "a": col_a,
        "b": col_b,
        "delta": col_delta,
        "ev1": col_ev1,
        "ev2": col_ev2,
        "zero": "#7F7F7F",
        "spine": "#1A1A1A",
    }


def _interp_noisy(t, xp, yp, rng, noise_before, noise_after, t_split=45.0):
    base = np.interp(t, xp, yp)
    sigma = np.where(t < t_split, noise_before, noise_after)
    return base + rng.normal(0.0, sigma, size=t.shape)


def _generate_data():
    rng = np.random.default_rng(202606)
    # 约 161 个采样点，精准还原原图连线+细微圆点的密度
    t = np.linspace(0.0, 100.0, 161)

    t_ev1 = 21.7
    t_ev2 = 41.0

    # 上面板左轴：特征长度 (μm)
    xp_len = np.array([
        0, 3, 6, 10, 14, 18, 21.7, 25, 29, 32, 34, 36, 37.5, 39,
        40.5, 41.5, 43, 46, 50, 60, 70, 80, 90, 100
    ])
    yp_len = np.array([
        3.25, 3.48, 3.66, 4.00, 4.44, 4.78, 5.10, 5.42, 5.82, 6.14, 6.26, 6.44, 6.32, 6.16,
        5.96, 5.82, 5.68, 5.61, 5.58, 5.55, 5.53, 5.52, 5.50, 5.47
    ])
    y_len = _interp_noisy(t, xp_len, yp_len, rng, 0.030, 0.012, t_split=45.0)
    # 确保峰值尖锐度和平台平滑度
    y_len = np.clip(y_len, 2.8, 7.2)

    # 上面板右轴：通道 A 归一化均值信号 (原 mScarlet-I)
    xp_a = np.array([
        0, 3, 6, 7.5, 9, 12, 16, 19, 21.7, 25, 28, 31, 34, 37,
        38.5, 39.5, 40.5, 41.5, 43, 46, 50, 55, 60, 66, 72, 79, 86, 93, 100
    ])
    yp_a = np.array([
        0.485, 0.505, 0.542, 0.548, 0.505, 0.482, 0.485, 0.480, 0.468, 0.460, 0.452, 0.468, 0.478, 0.488,
        0.520, 0.580, 0.655, 0.720, 0.770, 0.822, 0.875, 0.922, 0.955, 0.988, 1.002, 0.996, 0.986, 0.968, 0.945
    ])
    y_a = _interp_noisy(t, xp_a, yp_a, rng, 0.006, 0.004, t_split=42.0)

    # 上面板右轴：通道 B 归一化均值信号 (原 mTagBFP2)
    xp_b = np.array([
        0, 3, 7, 12, 17, 21.7, 26, 30, 34, 36.5, 38.5, 40.0, 41.5,
        44, 47, 51, 56, 61, 66, 72, 78, 84, 89, 95, 100
    ])
    yp_b = np.array([
        0.872, 0.852, 0.800, 0.762, 0.738, 0.710, 0.688, 0.675, 0.680, 0.692, 0.745, 0.815, 0.880,
        0.945, 0.985, 0.998, 1.008, 0.992, 0.970, 0.938, 0.900, 0.864, 0.828, 0.790, 0.760
    ])
    y_b = _interp_noisy(t, xp_b, yp_b, rng, 0.007, 0.004, t_split=42.0)

    # 下面板：内外层信号差 Δ(外层,内层)_A
    xp_d = np.array([
        0, 1.5, 3.5, 5.5, 8, 11.5, 14.5, 18, 21.7, 26, 30,
        31.5, 33.5, 35.5, 37, 38.5, 39.2, 40.0, 41.0, 42.2,
        44, 47, 51, 56, 62, 68, 75, 83, 91, 96, 100
    ])
    yp_d = np.array([
        228, 282, 272, 250, 268, 290, 276, 272, 268, 262, 255,
        204, 188, 165, 205, 232, 262, -238, -320, -358,
        -384, -398, -408, -418, -424, -430, -426, -420, -412, -404, -392
    ])
    y_delta = _interp_noisy(t, xp_d, yp_d, rng, 7.5, 3.0, t_split=42.0)
    # 精准保留 t=39.2 尖峰到 t=40.0 悬崖骤降的干净过渡
    cliff_mask = (t >= 38.5) & (t <= 41.5)
    y_delta[cliff_mask] = np.interp(t[cliff_mask], xp_d, yp_d)

    return t, y_len, y_a, y_b, y_delta, t_ev1, t_ev2


def build_figure():
    cols = _resolve_colors()
    t, y_len, y_a, y_b, y_delta, t_ev1, t_ev2 = _generate_data()

    # 严格对齐原图宽高比 714x672 (ar = 1.0625)
    fig = plt.figure(figsize=(5.5, 5.18), facecolor="#FFFFFF")

    # 精确手工布局：留足左侧双轴/差值标签、右侧归一化标签、顶部事件三角、底部时间轴
    ax_left = 0.215
    ax_width = 0.595
    ax_bot = fig.add_axes([ax_left, 0.165, ax_width, 0.340])
    ax_top = fig.add_axes([ax_left, 0.525, ax_width, 0.330], sharex=ax_bot)
    ax_top_r = ax_top.twinx()

    # 统一样式
    for ax in (ax_top, ax_top_r, ax_bot):
        for spine in ax.spines.values():
            spine.set_color(cols["spine"])
            spine.set_linewidth(1.15)
        ax.set_facecolor("#FFFFFF")

    # ── 上面板：左轴特征长度 + 右轴两路归一化均值信号 ──
    ax_top.axvline(
        t_ev1, color=cols["ev1"], linestyle=(0, (4.2, 3.0)), linewidth=1.35, zorder=1
    )
    ax_top.axvline(
        t_ev2, color=cols["ev2"], linestyle=(0, (4.2, 3.0)), linewidth=1.35, zorder=1
    )

    l_len, = ax_top.plot(
        t, y_len, color=cols["len"], linewidth=2.15,
        marker="o", markersize=2.4, markeredgewidth=0.0,
        label="特征长度", zorder=4,
    )
    l_a, = ax_top_r.plot(
        t, y_a, color=cols["a"], linewidth=2.15,
        marker="o", markersize=2.4, markeredgewidth=0.0,
        label="通道 A", zorder=3,
    )
    l_b, = ax_top_r.plot(
        t, y_b, color=cols["b"], linewidth=2.15,
        marker="o", markersize=2.4, markeredgewidth=0.0,
        label="通道 B", zorder=2,
    )

    ax_top.set_xlim(0, 100)
    ax_top.set_ylim(2.6, 7.7)
    ax_top.set_yticks([4, 6])
    ax_top.set_ylabel("特征长度 (μm)", fontsize=12.0, labelpad=7, color="#111111")
    ax_top.tick_params(axis="y", direction="out", length=4.2, width=1.05, labelsize=11.0, colors="#111111")
    ax_top.tick_params(axis="x", direction="out", length=4.2, width=1.05, labelbottom=False, colors="#111111")
    ax_top.set_xticks([0, 20, 40, 60, 80, 100])

    ax_top_r.set_ylim(0.38, 1.24)
    ax_top_r.set_yticks([0.4, 0.6, 0.8, 1.0, 1.2])
    ax_top_r.set_yticklabels(["0.4", "0.6", "0.8", "1.0", "1.2"])
    ax_top_r.set_ylabel(
        "归一化均值信号", fontsize=12.0, labelpad=11, rotation=-90, va="bottom", color="#111111"
    )
    ax_top_r.tick_params(axis="y", direction="out", length=4.2, width=1.05, labelsize=11.0, colors="#111111")

    # 防止 twin axis 覆盖顶部事件与左轴刻度
    ax_top.set_zorder(ax_top_r.get_zorder() + 1)
    ax_top.patch.set_visible(False)

    # 上面板图例：右下空白区，无边框
    handles = [l_len, l_a, l_b]
    labels = [h.get_label() for h in handles]
    leg = ax_top.legend(
        handles, labels,
        loc="lower right",
        bbox_to_anchor=(0.955, 0.045),
        frameon=False,
        fontsize=10.5,
        handlelength=1.45,
        handletextpad=0.55,
        labelspacing=0.45,
        markerscale=1.05,
    )
    for txt in leg.get_texts():
        txt.set_color("#111111")

    # 顶部事件向下三角及标注（置于 axes 上方，对齐垂直虚线）
    xform = ax_top.get_xaxis_transform()
    ax_top.plot(
        [t_ev1], [1.038], marker="v", markersize=12.5,
        color=cols["ev1"], markeredgewidth=0.0, clip_on=False, transform=xform, zorder=10,
    )
    ax_top.text(
        t_ev1, 1.110, "扰动注入",
        ha="center", va="bottom", fontsize=11.0, color=cols["ev1"],
        clip_on=False, transform=xform, zorder=10,
    )
    ax_top.plot(
        [t_ev2], [1.038], marker="v", markersize=12.5,
        color=cols["ev2"], markeredgewidth=0.0, clip_on=False, transform=xform, zorder=10,
    )
    ax_top.text(
        t_ev2 + 4.0, 1.040, "边界跃迁",
        ha="left", va="center", fontsize=11.0, color=cols["ev2"],
        clip_on=False, transform=xform, zorder=10,
    )

    # ── 下面板：内外层信号差值时序 ──
    ax_bot.axhline(
        0.0, color=cols["zero"], linestyle=(0, (1.2, 1.8)), linewidth=1.2, zorder=1
    )
    ax_bot.axvline(
        t_ev2, color=cols["ev2"], linestyle=(0, (1.2, 1.8)), linewidth=1.45, zorder=2
    )
    ax_bot.plot(
        t, y_delta, color=cols["delta"], linewidth=2.15,
        marker="o", markersize=2.4, markeredgewidth=0.0, zorder=3,
    )

    ax_bot.set_xlim(0, 100)
    ax_bot.set_ylim(-500, 350)
    ax_bot.set_yticks([-400, -200, 0, 200])
    ax_bot.set_xticks([0, 20, 40, 60, 80, 100])
    ax_bot.set_xlabel("时间 (min)", fontsize=12.0, labelpad=7, color="#111111")
    ax_bot.set_ylabel("Δ(外层,内层)$_{\\mathrm{A}}$", fontsize=12.0, labelpad=7, color="#111111")
    ax_bot.tick_params(axis="both", direction="out", length=4.2, width=1.05, labelsize=11.0, colors="#111111")

    # 子图左上角标号
    fig.text(0.072, 0.942, "g", fontsize=19, fontweight="bold", ha="left", va="top", color="#080808")

    return fig


def main():
    out_png = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
