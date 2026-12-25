# -*- coding: utf-8 -*-
"""1:1 publication-grade replication of Cancer Cell Figure 1 (d00204).
Localized to Chinese with generic engineering / reliability terminology.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.lines import Line2D
import numpy as np
from scipy.interpolate import PchipInterpolator

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact original palette by default, or recolor cleanly when env vars are set."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom or env_cmap)

    if recolor:
        pal = get_palette("auto")
        # Pick two strongly contrasting colors from active palette
        primary = pal[1] if len(pal) > 1 else "#3C5488"
        acquired = pal[0] if len(pal) > 0 else "#E64B35"
        if env_cmap:
            cm = plt.get_cmap(env_cmap)
            forest_cols = [cm(v) for v in (0.22, 0.42, 0.65, 0.88)]
            band_bg = matplotlib.colors.to_rgba(cm(0.15), alpha=0.12)
        else:
            forest_cols = [
                pal[i % len(pal)] for i in range(4)
            ]
            band_bg = matplotlib.colors.to_rgba(primary, alpha=0.09)
        curve_a = primary
        curve_b = pal[3] if len(pal) > 3 else primary
        return {
            "primary": primary,
            "acquired": acquired,
            "curve_a": curve_a,
            "curve_b": curve_b,
            "forest": forest_cols,
            "band_bg": band_bg,
            "text_dark": "#111111",
            "recolor": True,
        }

    return {
        "primary": "#2B314C",      # Deep slate navy (primary resistance / 原发失效)
        "acquired": "#B58299",     # Dusty mauve rose (acquired resistance / 继发失效)
        "curve_a": "#1C2744",      # Panel A dark navy curve
        "curve_b": "#16213B",      # Panel B deep midnight contour
        "forest": [
            "#7D818F",             # >= 6 mo (lightest slate)
            "#5B6274",             # >= 12 mo
            "#353E57",             # >= 24 mo
            "#182038",             # >= 36 mo (darkest navy)
        ],
        "band_bg": "#EFEFEF",      # Panel D horizontal strip gray
        "text_dark": "#111111",
        "recolor": False,
    }


def _style_clean_ax(ax, left=True, bottom=True, lw=1.25):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)
    if left:
        ax.spines["left"].set_linewidth(lw)
        ax.spines["left"].set_color("#111111")
    if bottom:
        ax.spines["bottom"].set_linewidth(lw)
        ax.spines["bottom"].set_color("#111111")
    ax.tick_params(axis="both", which="major", direction="out",
                   length=4.2, width=lw, colors="#111111", labelsize=9.2)


def _panel_a(fig, col):
    """Panel A: Cumulative incidence step curve with milestone callouts & risk table."""
    ax = fig.add_axes([0.088, 0.742, 0.382, 0.215])
    _style_clean_ax(ax, left=True, bottom=True, lw=1.35)

    # Synthetic realistic step-wise cumulative incidence matching exact landmarks
    rng = np.random.default_rng(42)
    anchors_x = np.array([0.0, 2.2, 4.0, 6.0, 8.0, 10.0, 12.0,
                          15.0, 18.0, 21.0, 24.0, 28.0, 31.0, 36.0,
                          43.0, 46.5, 48.0, 56.0, 56.5, 60.0])
    anchors_y = np.array([0.0, 0.0, 4.5, 9.8, 16.5, 22.8, 26.0,
                          32.5, 41.2, 45.8, 49.0, 50.8, 54.0, 55.0,
                          55.0, 57.0, 57.0, 57.0, 61.0, 61.0])

    # Expand into crisp fine staircase resembling real clinical KM/CIF curve
    xs, ys = [0.0], [0.0]
    for i in range(len(anchors_x) - 1):
        x0, x1 = anchors_x[i], anchors_x[i + 1]
        y0, y1 = anchors_y[i], anchors_y[i + 1]
        if abs(y1 - y0) < 0.05:
            xs.append(x1)
            ys.append(y1)
            continue
        n_steps = max(2, int(round((x1 - x0) * 3.0)))
        sub_x = np.sort(rng.uniform(x0 + 0.05, x1 - 0.05, size=n_steps - 1))
        sub_x = np.concatenate([[x0], sub_x, [x1]])
        # Monotonic incremental rises
        w = rng.uniform(0.3, 1.5, size=n_steps)
        w = w / w.sum() * (y1 - y0)
        cur_y = y0
        for j in range(n_steps):
            xs.append(sub_x[j + 1])
            ys.append(cur_y)
            cur_y += w[j]
            xs.append(sub_x[j + 1])
            ys.append(cur_y)
    xs = np.array(xs)
    ys = np.array(ys)

    ax.plot(xs, ys, color=col["curve_a"], lw=2.3, solid_joinstyle="miter", zorder=3)

    # Subtle censoring ticks along curve (especially 10..60 mo)
    censor_x = np.array([
        1.5, 3.2, 5.1, 7.3, 9.2, 11.4, 13.5, 14.8, 17.2, 19.6, 21.8, 23.1,
        25.4, 26.8, 28.5, 30.2, 32.0, 33.4, 34.9, 37.2, 38.6, 40.3, 41.5,
        42.8, 44.2, 45.6, 49.4, 51.0, 52.8, 54.5, 58.0
    ])
    censor_y = np.interp(censor_x, xs, ys)
    ax.scatter(censor_x, censor_y, marker="|", s=28, linewidths=1.1,
               color=col["curve_a"], zorder=4)

    # Vertical dashed lines & hollow circular milestone markers
    milestones = [(12, 26), (24, 49), (36, 55), (48, 57), (60, 61)]
    for mx, my in milestones:
        ax.plot([mx, mx], [0, my], linestyle="--", color="#1C1C1C",
                lw=2.0, dashes=(4.0, 2.5), zorder=2)
        ax.plot(mx, my, marker="o", markersize=6.2,
                markerfacecolor="#FFFFFF", markeredgecolor=col["curve_a"],
                markeredgewidth=2.0, zorder=5)
        offset_x = -1.6 if mx == 12 else -1.5
        offset_y = 3.8 if mx != 12 else 3.5
        ax.text(mx + offset_x, my + offset_y, f"{my}%",
                fontsize=9.5, color="#111111", ha="center", va="bottom",
                fontweight="normal", zorder=6)

    ax.set_xlim(0, 61.5)
    ax.set_ylim(0, 100)
    ax.set_xticks([0, 12, 24, 36, 48, 60])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_xlabel("时间（月）", fontsize=10.2, labelpad=3.5, color="#111111")
    ax.set_ylabel("累计偏移比例 (%)", fontsize=10.5, labelpad=5.0, color="#111111")

    # Risk table directly underneath x ticks
    ax.text(0, -0.195, "在测样本数", transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=9.0, fontweight="bold", color="#111111",
            clip_on=False)
    at_risk = [243, 154, 65, 25, 15, 6]
    for tx, val in zip([0, 12, 24, 36, 48, 60], at_risk):
        ax.text(tx, -0.265, str(val), transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=9.3, color="#111111", clip_on=False)


def _panel_b(fig, col):
    """Panel B: Mirrored horizontal density contour (violin-style) with interval %."""
    ax = fig.add_axes([0.598, 0.742, 0.368, 0.215])
    _style_clean_ax(ax, left=True, bottom=True, lw=1.35)

    # Outer symmetric envelope control points matching exact profile in reference
    ox = np.array([0.0, 1.5, 3.0, 4.5, 6.0, 7.6, 8.8, 10.2, 12.0,
                   14.0, 16.0, 18.0, 20.0, 22.0, 24.0, 26.2, 28.0,
                   30.8, 33.6, 36.2, 38.5, 40.8])
    oy = np.array([0.0, 0.65, 2.2, 6.2, 10.2, 12.5, 13.0, 10.4, 6.5,
                   6.8, 7.7, 8.2, 6.9, 5.0, 3.6, 2.0, 1.55,
                   2.25, 0.85, 0.88, 0.72, 0.45])
    f_out = PchipInterpolator(ox, oy)
    x_grid = np.linspace(0.0, 40.8, 420)
    y_out = np.clip(f_out(x_grid), 0.0, None)

    # Inner slit loop from ~27.8 to ~40.8 creating the characteristic double-pinched tail
    ix = np.array([27.5, 28.8, 30.8, 33.0, 35.0, 37.0, 39.2, 40.8])
    iy = np.array([0.0, 0.85, 1.18, 0.82, 0.34, 0.28, 0.24, 0.20])
    f_in = PchipInterpolator(ix, iy)
    x_in = np.linspace(27.5, 40.8, 180)
    y_in = np.clip(f_in(x_in), 0.0, None)

    # Light translucent wash in recolor mode so theme change is visually dramatic
    if col["recolor"]:
        mask_main = x_grid <= 27.8
        ax.fill_between(x_grid[mask_main], -y_out[mask_main], y_out[mask_main],
                        color=col["curve_b"], alpha=0.18, zorder=1)
        ax.fill_between(x_in, y_in, np.interp(x_in, x_grid, y_out),
                        color=col["curve_b"], alpha=0.18, zorder=1)
        ax.fill_between(x_in, -np.interp(x_in, x_grid, y_out), -y_in,
                        color=col["curve_b"], alpha=0.18, zorder=1)

    ax.plot(x_grid, y_out, color=col["curve_b"], lw=2.1, zorder=3)
    ax.plot(x_grid, -y_out, color=col["curve_b"], lw=2.1, zorder=3)
    ax.plot(x_in, y_in, color=col["curve_b"], lw=1.7, zorder=3)
    ax.plot(x_in, -y_in, color=col["curve_b"], lw=1.7, zorder=3)

    # Vertical dashed interval dividers (with clean gap around y=0 text labels)
    for dx in (6.0, 12.0, 24.0):
        yh = float(f_out(dx))
        gap = 1.65
        ax.plot([dx, dx], [gap, yh], linestyle="--", color="#1A1A1A",
                lw=1.35, dashes=(3.5, 2.5), zorder=2)
        ax.plot([dx, dx], [-yh, -gap], linestyle="--", color="#1A1A1A",
                lw=1.35, dashes=(3.5, 2.5), zorder=2)

    # Percentage labels centered on y=0 in each interval
    labels = [(3.65, "19%"), (9.0, "33%"), (18.0, "39%"), (30.9, "6%")]
    for lx, txt in labels:
        # Subtle white halo behind labels so contour never clips digits
        ax.text(lx, 0.0, txt, ha="center", va="center", fontsize=9.8,
                fontweight="bold", color="#111111", zorder=5,
                bbox=dict(boxstyle="square,pad=0.14", facecolor="#FFFFFF",
                          edgecolor="none", alpha=0.96))

    ax.set_xlim(-0.2, 41.2)
    ax.set_ylim(-14.2, 14.2)
    ax.set_xticks([0, 6, 12, 18, 24, 30, 36])
    ax.set_yticks([-12, -8, -4, 0, 4, 8, 12])
    ax.set_yticklabels(["12", "8", "4", "0", "4", "8", "12"])
    ax.set_xlabel("失稳耗时（月）", fontsize=10.2, labelpad=3.5, color="#111111")
    ax.set_ylabel("样本数量", fontsize=10.5, labelpad=4.0, color="#111111")


def _panel_c(fig, col):
    """Panel C: Forest plot of Relative Risk (RR) with diamond markers & CI table."""
    ax = fig.add_axes([0.128, 0.422, 0.268, 0.198])
    _style_clean_ax(ax, left=True, bottom=True, lw=1.35)

    rows = [
        ("稳态 ≥ 6月\n对比全组延滞", 0.93, 0.79, 1.11, col["forest"][0]),
        ("稳态 ≥ 12月\n对比全组延滞", 0.75, 0.60, 0.94, col["forest"][1]),
        ("稳态 ≥ 24月\n对比全组延滞", 0.37, 0.21, 0.61, col["forest"][2]),
        ("稳态 ≥ 36月\n对比全组延滞", 0.33, 0.13, 0.70, col["forest"][3]),
    ]
    ys = np.array([3.0, 2.0, 1.0, 0.0])

    # Vertical dotted null line at RR = 1.0
    ax.plot([1.0, 1.0], [-0.45, 3.55], linestyle=":", color="#111111",
            lw=1.7, dashes=(1.2, 2.0), zorder=1)

    for (label, est, lo, hi, c), y in zip(rows, ys):
        ax.errorbar(
            est, y,
            xerr=[[est - lo], [hi - est]],
            fmt="D", color=c, ecolor=c,
            markersize=9.8, elinewidth=1.8,
            capsize=6.0, capthick=1.7,
            zorder=3,
        )
        ax.text(
            1.47, y, f"{est:.2f} ({lo:.2f} - {hi:.2f})",
            ha="center", va="center", fontsize=8.9, color="#111111",
            clip_on=False,
        )

    # Underlined column header right above CI table
    ax.text(
        1.47, 3.50, "RR (95% 置信区间)",
        ha="center", va="bottom", fontsize=9.0, fontweight="bold",
        color="#111111", clip_on=False,
    )
    # Draw crisp underline under header
    ax.plot([1.22, 1.72], [3.47, 3.47], color="#111111", lw=0.95, clip_on=False)

    ax.set_xlim(0.0, 1.22)
    ax.set_ylim(-0.52, 3.55)
    ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2])
    ax.set_xticklabels(["0.0", "0.2", "0.4", "0.6", "0.8", "1.0", "1.2"])
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows], fontsize=9.2, linespacing=1.18)
    ax.tick_params(axis="y", length=5.0, pad=5.0)
    ax.set_xlabel("相对风险比 (RR)", fontsize=10.2, labelpad=4.0, color="#111111")


def _panel_d(fig, col):
    """Panel D: Horizontal dot/bubble strip comparison of baseline features."""
    ax = fig.add_axes([0.642, 0.405, 0.300, 0.206])
    _style_clean_ax(ax, left=False, bottom=True, lw=1.25)

    # (label, primary_pct, acquired_pct, sig, p_label_outside, a_label_inside)
    features = [
        ("高龄工况\n≥ 65 阶段", 57, 58, False, True),
        ("初始模式\n配置", 22, 46, True, False),
        ("核心浓度\n> 3.5 单位", 72, 81, True, False),
        ("历史负载\n暴露", 81, 88, False, True),
        ("阈值指标\n≥ 50%", 28, 55, True, False),
    ]
    ys = np.array([4.0, 3.0, 2.0, 1.0, 0.0])

    # Alternating / uniform subtle horizontal bands
    band_h = 0.66
    for y in ys:
        rect = patches.Rectangle(
            (0, y - band_h / 2), 100, band_h,
            facecolor=col["band_bg"], edgecolor="none", zorder=0
        )
        ax.add_patch(rect)

    # Large clean scatter circles matching band height visually
    marker_s = 820
    for (lbl, p_val, a_val, sig, p_outside), y in zip(features, ys):
        # Draw primary behind, acquired in front with crisp white ring
        ax.scatter([p_val], [y], s=marker_s, color=col["primary"],
                   edgecolor="#FFFFFF", linewidth=1.15, zorder=2)
        ax.scatter([a_val], [y], s=marker_s, color=col["acquired"],
                   edgecolor="#FFFFFF", linewidth=1.15, zorder=3)

        if p_outside:
            # Dark value placed cleanly to the left of the overlapping pair
            ax.text(p_val - 8.4, y, f"{p_val}%",
                    ha="right", va="center", fontsize=8.4,
                    color=col["primary"], fontweight="normal", zorder=4)
            ax.text(a_val, y, f"{a_val}%",
                    ha="center", va="center", fontsize=8.2,
                    color="#FFFFFF", fontweight="normal", zorder=4)
        else:
            # Both percentages sit cleanly inside their own circles
            px = p_val - 1.9 if (a_val - p_val) < 12 else p_val
            ax.text(px, y, f"{p_val}%",
                    ha="center", va="center", fontsize=7.9,
                    color="#FFFFFF", fontweight="normal", zorder=4)
            ax.text(a_val, y, f"{a_val}%",
                    ha="center", va="center", fontsize=7.9,
                    color="#FFFFFF", fontweight="normal", zorder=4)

        if sig:
            ax.text(104.2, y - 0.04, "*",
                    ha="left", va="center", fontsize=17.0,
                    fontweight="bold", color="#111111", clip_on=False)

    ax.set_xlim(0, 100)
    ax.set_ylim(-0.46, 4.46)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xticklabels(["0%", "20%", "40%", "60%", "80%", "100%"], fontsize=8.9)
    ax.set_yticks(ys)
    ax.set_yticklabels([f[0] for f in features], fontsize=9.0, linespacing=1.12)
    ax.tick_params(axis="y", length=0, pad=6.0)
    ax.set_title("基线特征分布", fontsize=10.3, pad=6.5, color="#111111")

    # Legend below x-axis
    handles = [
        Line2D([0], [0], marker="o", linestyle="none", markersize=6.0,
               markerfacecolor=col["primary"], markeredgecolor="none", label="原发失效"),
        Line2D([0], [0], marker="o", linestyle="none", markersize=6.0,
               markerfacecolor=col["acquired"], markeredgecolor="none", label="继发失效"),
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.48, -0.175),
              ncol=2, frameon=False, fontsize=9.2, handletextpad=0.35, columnspacing=1.8)


def _panel_e(fig, col):
    """Panel E: Grouped vertical bar chart of progression nodes with significance brackets."""
    ax = fig.add_axes([0.088, 0.082, 0.398, 0.228])
    _style_clean_ax(ax, left=True, bottom=True, lw=1.35)

    categories = [
        "主控单元",
        "承力结构/\n柔性层",
        "主通道",
        "包覆层",
        "辅助阀",
        "汇流节点",
    ]
    prim_vals = np.array([31, 37, 60, 19, 15, 48])
    acq_vals = np.array([7, 17, 46, 5, 16, 49])
    sigs = [True, True, True, True, False, False]

    x = np.arange(len(categories))
    w = 0.36

    ax.bar(x - w / 2, prim_vals, width=w, color=col["primary"],
           edgecolor="none", label="原发失效", zorder=2)
    ax.bar(x + w / 2, acq_vals, width=w, color=col["acquired"],
           edgecolor="none", label="继发失效", zorder=2)

    # Value labels above each bar
    for xi, pv, av, sig in zip(x, prim_vals, acq_vals, sigs):
        dx = w * 0.56 if abs(pv - av) <= 3 else w * 0.50
        ax.text(xi - dx, pv + 1.5, f"{pv}%", ha="center", va="bottom",
                fontsize=7.9, color=col["primary"], fontweight="normal")
        ax.text(xi + dx, av + 1.5, f"{av}%", ha="center", va="bottom",
                fontsize=7.9, color=col["acquired"], fontweight="normal")
        if sig:
            y_bar = max(pv, av) + 7.2
            ax.plot([xi - w * 0.9, xi + w * 0.9], [y_bar, y_bar],
                    color="#111111", lw=1.45, solid_capstyle="butt", zorder=3)
            ax.text(xi, y_bar + 0.1, "*", ha="center", va="bottom",
                    fontsize=16.5, fontweight="bold", color="#111111", zorder=4)

    ax.set_xlim(-0.58, len(categories) - 0.42)
    ax.set_ylim(0, 100)
    ax.set_xticks(x)
    ax.set_xticklabels(categories, fontsize=8.8, linespacing=1.12)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("样本占比 (%)", fontsize=10.5, labelpad=4.5, color="#111111")
    ax.set_xlabel("失稳时刻主要异常节点分布", fontsize=9.8, labelpad=6.0, color="#111111")

    ax.legend(loc="upper left", bbox_to_anchor=(0.01, 0.99),
              frameon=False, fontsize=9.5, handlelength=1.4, handletextpad=0.55,
              labelspacing=0.45)


def _make_km_curve(x_anchors, y_anchors, censor_xs, seed=7):
    """Build realistic fine KM step curve and matching censoring dot coordinates."""
    rng = np.random.default_rng(seed)
    xs, ys = [x_anchors[0]], [y_anchors[0]]
    for i in range(len(x_anchors) - 1):
        x0, x1 = x_anchors[i], x_anchors[i + 1]
        y0, y1 = y_anchors[i], y_anchors[i + 1]
        if abs(y1 - y0) < 0.15:
            xs.append(x1)
            ys.append(y1)
            continue
        n_steps = max(2, int(round((x1 - x0) * 2.2)))
        sub_x = np.sort(rng.uniform(x0 + 0.05, x1 - 0.05, size=n_steps - 1))
        sub_x = np.concatenate([[x0], sub_x, [x1]])
        w = rng.uniform(0.35, 1.5, size=n_steps)
        w = w / w.sum() * (y0 - y1)
        cur_y = y0
        for j in range(n_steps):
            xs.append(sub_x[j + 1])
            ys.append(cur_y)
            cur_y -= w[j]
            xs.append(sub_x[j + 1])
            ys.append(cur_y)
    xs = np.array(xs)
    ys = np.array(ys)
    cy = np.interp(censor_xs, xs, ys)
    return xs, ys, censor_xs, cy


def _panel_f(fig, col):
    """Panel F: Post-progression retention KM curves with median callouts & risk table."""
    ax = fig.add_axes([0.625, 0.082, 0.340, 0.228])
    _style_clean_ax(ax, left=True, bottom=True, lw=1.35)

    # Acquired resistance (upper mauve curve, median = 18.9 mo)
    acq_xa = np.array([0, 3, 6, 9, 12, 16, 18.9, 22, 26, 32, 42, 52.5, 55.2, 57.5])
    acq_ya = np.array([100, 88, 77, 69, 63, 55, 50, 43, 42, 40, 40, 40, 20, 20])
    acq_cx = np.array([2.2, 4.1, 6.2, 7.8, 9.5, 11.2, 13.0, 14.8, 16.5, 18.0,
                       20.2, 21.8, 24.0, 26.5, 29.0, 31.8, 34.5, 37.5, 40.5,
                       44.0, 47.5, 51.0, 55.5, 57.3])
    ax_x, ax_y, ac_x, ac_y = _make_km_curve(acq_xa, acq_ya, acq_cx, seed=11)

    # Primary resistance (lower dark navy curve, median = 4.4 mo)
    pri_xa = np.array([0, 1.5, 3.0, 4.4, 7.0, 10.0, 12.0, 16.0, 20.0,
                       24.0, 30.0, 36.0, 42.0, 52.0, 60.0])
    pri_ya = np.array([100, 77, 60, 50, 37, 27, 22, 14.5, 12.0,
                       10.5, 8.8, 6.8, 4.5, 2.0, 1.8])
    pri_cx = np.array([1.2, 2.5, 3.8, 5.2, 6.8, 8.5, 10.5, 12.4, 14.5, 16.8,
                       19.2, 21.5, 24.2, 27.0, 29.8, 32.5, 35.0, 38.0, 40.5,
                       42.5, 51.8, 60.0])
    px_x, px_y, pc_x, pc_y = _make_km_curve(pri_xa, pri_ya, pri_cx, seed=23)

    ax.plot(ax_x, ax_y, color=col["acquired"], lw=2.3, zorder=3)
    ax.scatter(ac_x, ac_y, s=22, color=col["acquired"], edgecolor="none", zorder=4)

    ax.plot(px_x, px_y, color=col["primary"], lw=2.3, zorder=3)
    ax.scatter(pc_x, pc_y, s=20, color=col["primary"], edgecolor="none", zorder=4)

    # Median annotations matching original placement
    ax.text(39.0, 30.5, "中位值 18.9 月", ha="center", va="center",
            fontsize=9.3, fontweight="bold", color=col["acquired"])
    ax.text(20.5, 4.5, "中位值 4.4 月", ha="center", va="center",
            fontsize=9.3, fontweight="bold", color=col["primary"])

    # Legend in empty top-right quadrant
    handles = [
        Line2D([0], [0], color=col["acquired"], lw=2.0, marker="o", markersize=4.8,
               label="继发失效"),
        Line2D([0], [0], color=col["primary"], lw=2.0, marker="o", markersize=4.8,
               label="原发失效"),
    ]
    ax.legend(handles=handles, loc="upper right", bbox_to_anchor=(0.99, 0.99),
              frameon=False, fontsize=9.2, handlelength=2.1, handletextpad=0.55,
              labelspacing=0.45)

    ax.set_xlim(0, 60.8)
    ax.set_ylim(0, 100)
    ax.set_xticks([0, 12, 24, 36, 48, 60])
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.set_xlabel("时间（月）", fontsize=10.2, labelpad=3.0, color="#111111")
    ax.set_ylabel("失稳后留存率 (%)", fontsize=10.5, labelpad=4.5, color="#111111")

    # Two-row color-coded risk table below x ticks
    ax.text(-3.2, -0.195, "在测样本数", transform=ax.get_xaxis_transform(),
            ha="left", va="top", fontsize=8.6, fontweight="bold", color="#111111",
            clip_on=False)
    acq_risk = [118, 56, 21, 10, 5, 1]
    pri_risk = [510, 105, 30, 10, 3, 2]
    for tx, av, pv in zip([0, 12, 24, 36, 48, 60], acq_risk, pri_risk):
        ax.text(tx, -0.265, str(av), transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=9.0, color=col["acquired"], clip_on=False)
        ax.text(tx, -0.335, str(pv), transform=ax.get_xaxis_transform(),
                ha="center", va="top", fontsize=9.0, color=col["primary"], clip_on=False)


def build_figure(out_png: Path):
    col = _resolve_colors()
    # Aspect ratio matched precisely to reference 2917 x 3204 (0.9104)
    fig = plt.figure(figsize=(10.0, 10.98), facecolor="#FFFFFF")

    _panel_a(fig, col)
    _panel_b(fig, col)
    _panel_c(fig, col)
    _panel_d(fig, col)
    _panel_e(fig, col)
    _panel_f(fig, col)

    # Panel letters A-F aligned identically to reference columns & rows
    panel_labels = [
        ("A", 0.012, 0.976),
        ("B", 0.538, 0.976),
        ("C", 0.012, 0.650),
        ("D", 0.538, 0.650),
        ("E", 0.012, 0.328),
        ("F", 0.538, 0.328),
    ]
    for letter, lx, ly in panel_labels:
        fig.text(lx, ly, letter, fontsize=14.5, fontweight="bold",
                 color="#111111", ha="left", va="top")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08,
                facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
