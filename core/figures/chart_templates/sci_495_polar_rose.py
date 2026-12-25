# -*- coding: utf-8 -*-
"""Replication of d00495: Polar surplus bounds & scenario envelope bands (Nat Sustain)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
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


def _mix_hex(hex_color: str, target_rgb=(1.0, 1.0, 1.0), frac: float = 0.0) -> tuple:
    rgb = np.array(mcolors.to_rgb(hex_color), dtype=float)
    tgt = np.array(target_rgb, dtype=float)
    out = np.clip(rgb * (1.0 - frac) + tgt * frac, 0.0, 1.0)
    return tuple(out)


def _make_four_shades(base_hex: str) -> list:
    """Return 4 shades from lightest (max applied) to darkest (min removed)."""
    r, g, b = mcolors.to_rgb(base_hex)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if lum < 0.12:
        # Near-black base: distinct gray ramp matching reference
        return ["#BDBDBD", "#919191", "#555555", "#1F1F1F"]
    s0 = _mix_hex(base_hex, (1.0, 1.0, 1.0), 0.62)  # Max applied (lightest)
    s1 = _mix_hex(base_hex, (1.0, 1.0, 1.0), 0.34)  # Min applied
    s2 = _mix_hex(base_hex, (0.0, 0.0, 0.0), 0.02)  # Max removed
    s3 = _mix_hex(base_hex, (0.0, 0.0, 0.0), 0.28)  # Min removed (darkest)
    return [s0, s1, s2, s3]


def _build_theme_colors(orig_cat_colors: list, orig_scen_dots: list, orig_scen_fills: list):
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env:
        base_pal = list(get_palette("auto"))
        if not base_pal:
            base_pal = list(orig_cat_colors)
        n_pal = len(base_pal)
        if cmap_env:
            cm = plt.get_cmap(cmap_env)
            cat_colors = [mcolors.to_hex(cm(i / max(len(orig_cat_colors) - 1, 1))) for i in range(len(orig_cat_colors))]
        else:
            cat_colors = [base_pal[i % n_pal] for i in range(len(orig_cat_colors))]
        scen_dots = [base_pal[i % n_pal] for i in range(3)]
        scen_fills = [_mix_hex(c, (1.0, 1.0, 1.0), 0.68) for c in scen_dots]
        gw_color = _mix_hex(base_pal[min(3, n_pal - 1)], (0.9, 0.9, 0.9), 0.65)
        return cat_colors, scen_dots, scen_fills, gw_color, True

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        cat_colors = [mcolors.to_hex(cm(i / max(len(orig_cat_colors) - 1, 1))) for i in range(len(orig_cat_colors))]
        scen_dots = [mcolors.to_hex(cm(v)) for v in (0.15, 0.50, 0.85)]
        scen_fills = [_mix_hex(c, (1.0, 1.0, 1.0), 0.66) for c in scen_dots]
        gw_color = (0.88, 0.88, 0.88)
        return cat_colors, scen_dots, scen_fills, gw_color, True

    return list(orig_cat_colors), list(orig_scen_dots), list(orig_scen_fills), "#E2E2E2", False


def _expand_to_eight(vals: list, vmin: float, vmax: float, rng: np.random.Generator) -> np.ndarray:
    """Ensure exactly 8 case values spanning [vmin, vmax] while preserving sampled anchors."""
    arr = sorted(set(round(float(v), 1) for v in vals if vmin - 0.5 <= v <= vmax + 0.5))
    if len(arr) >= 8:
        # Keep min and max plus 6 spread values
        idx = np.linspace(0, len(arr) - 1, 8).round().astype(int)
        return np.array([arr[i] for i in idx], dtype=float)
    base = list(arr)
    if vmin not in base:
        base.append(float(vmin))
    if vmax not in base:
        base.append(float(vmax))
    base = sorted(set(base))
    while len(base) < 8:
        if vmax - vmin < 3.0:
            base.append(float(rng.uniform(vmin, vmax)))
        else:
            # Fill largest gap first for realistic spread
            diffs = np.diff(base)
            gi = int(np.argmax(diffs))
            mid = 0.5 * (base[gi] + base[gi + 1]) + rng.uniform(-0.12, 0.12) * diffs[gi]
            base.append(float(np.clip(mid, vmin, vmax)))
        base.sort()
    return np.array(base[:8], dtype=float)


def main():
    rng = np.random.default_rng(42)

    # 17 domain-desensitized Chinese system/unit labels
    labels = [
        "复合单元与辅助区",
        "标准单元 B",
        "轻载单元 C",
        "双态单元（含衍生）",
        "稳态单元 E",
        "缓冲单元 F",
        "高密单元 G",
        "主干单元 H",
        "峰值单元 I",
        "离散单元 J",
        "均质单元 K",
        "基线单元 L",
        "过渡单元 M",
        "低扰单元 N",
        "耦合单元（含旁路）",
        "中载单元 P",
        "收敛单元 Q",
    ]
    n_cat = len(labels)

    # Exact colors sampled from reference image legend swatches
    orig_cat_colors = [
        "#1B5FAA",  # 0
        "#E1662A",  # 1
        "#6EC6EA",  # 2
        "#EA1E63",  # 3
        "#00828F",  # 4
        "#E85C29",  # 5
        "#F2C538",  # 6
        "#F0A32F",  # 7
        "#8A2FC8",  # 8
        "#9B30B4",  # 9
        "#F5A623",  # 10
        "#5D4038",  # 11
        "#A2232A",  # 12
        "#FF8B00",  # 13
        "#000000",  # 14
        "#8DC73F",  # 15
        "#6ABF4A",  # 16
    ]

    orig_scen_dots = ["#E6841E", "#3B86C4", "#2DA043"]
    orig_scen_fills = ["#F4DFBE", "#C9DFF5", "#BCE8D2"]

    cat_colors, scen_dots, scen_fills, gw_color, themed = _build_theme_colors(
        orig_cat_colors, orig_scen_dots, orig_scen_fills
    )

    # Panel a data: (max_applied, min_applied, max_removed, min_removed) per category
    # Carefully matched to reference radial profiles (scale 0..300)
    applied_removed_bounds = [
        (165, 118, 128, 72),    # 0 Blue (12:00+)
        (72, 42, 65, 36),       # 1 Orange-red
        (132, 85, 86, 48),      # 2 Light blue
        (170, 115, 120, 62),    # 3 Pink
        (285, 228, 225, 168),   # 4 Teal (HUGE right ~3:00)
        (235, 162, 132, 82),    # 5 Coral
        (215, 152, 112, 72),    # 6 Yellow
        (182, 124, 115, 68),    # 7 Amber
        (272, 212, 248, 185),   # 8 Purple (LONG down ~6:00)
        (268, 208, 185, 112),   # 9 Magenta-purple (LONG down)
        (162, 108, 92, 52),     # 10 Gold
        (182, 138, 155, 112),   # 11 Brown
        (142, 92, 118, 72),     # 12 Dark red
        (192, 148, 132, 86),    # 13 Bright orange (~9:00)
        (225, 175, 148, 102),   # 14 Black/gray (~10:00)
        (285, 228, 220, 165),   # 15 Yellow-green (HUGE ~11:00)
        (232, 178, 195, 138),   # 16 Green (~11:30)
    ]

    mean_based_bounds = [
        (142, 102, 118, 66),    # 0 Blue
        (68, 38, 56, 30),       # 1 Orange-red
        (120, 74, 72, 42),      # 2 Light blue
        (145, 96, 105, 56),     # 3 Pink
        (246, 196, 205, 154),   # 4 Teal
        (206, 142, 118, 70),    # 5 Coral
        (198, 138, 98, 62),     # 6 Yellow
        (165, 112, 98, 58),     # 7 Amber
        (262, 196, 206, 150),   # 8 Purple
        (236, 178, 162, 96),    # 9 Magenta-purple
        (146, 98, 84, 48),      # 10 Gold
        (170, 126, 140, 100),   # 11 Brown
        (126, 82, 104, 62),     # 12 Dark red
        (182, 138, 120, 78),    # 13 Bright orange
        (208, 158, 136, 92),    # 14 Black/gray
        (258, 202, 196, 145),   # 15 Yellow-green
        (220, 165, 184, 128),   # 16 Green
    ]

    # Panel b sampled data (exact ranges & anchor dots from probe across 17 categories)
    raw_o = [
        [55.1, 63.1, 81.7, 100.9, 108.9],
        [42.6, 70.4, 97.3],
        [6.1, 21.6, 26.1, 30.8, 37.5, 49.6, 57.4],
        [9.2, 23.6, 48.4, 70.7, 92.8],
        [1.9, 23.9, 46.5, 67.0, 83.6, 103.7],
        [8.9, 29.0, 46.2, 66.0, 85.7, 102.9, 123.0],
        [97.9, 118.1, 157.2, 178.7],
        [96.6, 146.3],
        [21.5, 66.9, 149.1],
        [11.5, 29.4, 48.2, 66.5, 79.8, 97.5],
        [59.0],
        [22.4, 41.0],
        [15.0, 76.0],
        [64.7, 128.1],
        [15.7, 52.6, 79.8, 124.0],
        [23.2, 44.7, 92.6, 126.0],
        [12.5, 37.8],
    ]
    raw_b = [
        [55.6, 63.3, 82.7, 101.6, 109.6],
        [66.7, 86.5, 101.1, 121.4],
        [14.1, 38.5, 64.1],
        [10.4, 21.8, 39.8, 64.3, 86.4, 108.8],
        [6.4, 25.1, 35.4, 56.2, 76.8, 93.2, 113.4],
        [16.4, 36.4, 53.5, 73.4, 93.1, 110.3, 130.4],
        [110.7, 130.6, 169.9, 190.0],
        [118.3, 167.0],
        [208.0, 240.8, 266.4, 348.4],
        [15.8, 36.5, 55.5, 73.8, 86.7, 105.0],
        [60.7],
        [54.4, 76.4],
        [31.9, 48.8, 107.1],
        [72.7, 136.7],
        [18.6, 60.8, 87.9, 132.3],
        [25.7, 51.5, 99.4, 132.5],
        [11.2, 24.4, 47.2],
    ]
    raw_g = [
        [56.1, 64.3, 82.9, 106.0],
        [90.5, 110.7, 124.8, 145.1],
        [22.8, 39.3, 47.8, 56.5, 68.6, 76.6],
        [21.8, 36.3, 55.8, 80.1, 102.4, 124.6],
        [13.3, 33.4, 45.1, 65.7, 86.4, 102.8, 122.9],
        [23.7, 43.8, 61.0, 80.6, 100.5, 117.7, 137.8],
        [123.1, 143.2, 182.4, 202.6],
        [141.3, 189.8],
        [441.3, 479.8, 505.9, 587.9],
        [16.7, 27.4, 43.9, 62.8, 81.3, 93.9, 112.3],
        [61.0],
        [84.7, 95.1, 114.5],
        [57.3, 81.9, 139.4],
        [81.6, 145.9],
        [24.7, 69.1, 96.3, 140.3],
        [31.6, 58.3, 106.1, 139.5],
        [16.1, 34.9, 56.8],
    ]

    # Exact envelope min/max bounds for the 3 scenario bands
    env_o_lo = np.array([min(v) - (1.0 if len(v) == 1 else 0.0) for v in raw_o])
    env_o_hi = np.array([max(v) + (1.0 if len(v) == 1 else 0.0) for v in raw_o])
    env_b_lo = np.array([min(v) - (1.0 if len(v) == 1 else 0.0) for v in raw_b])
    env_b_hi = np.array([max(v) + (1.0 if len(v) == 1 else 0.0) for v in raw_b])
    env_g_lo = np.array([min(v) - (1.0 if len(v) == 1 else 0.0) for v in raw_g])
    env_g_hi = np.array([max(v) + (1.0 if len(v) == 1 else 0.0) for v in raw_g])

    # Small tweaks to match smooth reference envelope heights at Sunflower
    env_o_lo[10], env_o_hi[10] = 56.0, 62.0
    env_b_lo[10], env_b_hi[10] = 58.0, 63.5
    env_g_lo[10], env_g_hi[10] = 59.5, 65.0

    # Match reference aspect ratio: 1816 / 1598 = 1.1364
    fig = plt.figure(figsize=(10.5, 9.24), facecolor="#FFFFFF")

    # ---- Panel a: two polar rose charts + legends ----
    ax_p1 = fig.add_axes([0.032, 0.622, 0.278, 0.314], projection="polar")
    ax_p2 = fig.add_axes([0.346, 0.622, 0.278, 0.314], projection="polar")

    sector_deg = 360.0 / n_cat
    # Start slightly right of 12 o'clock matching reference
    start_deg = 8.0
    bar_w_deg = 7.0
    pair_offset_deg = 3.8

    def draw_polar(ax, bounds, title_str):
        ax.set_facecolor("#FFFFFF")
        ax.set_theta_offset(np.pi / 2.0)
        ax.set_theta_direction(-1)
        ax.set_ylim(0, 300)
        ax.set_yticks([50, 100, 150, 200, 250, 300])
        ax.set_yticklabels(["50", "100", "150", "200", "250", "300"], fontsize=9.0, color="#1A1A1A")
        ax.set_rlabel_position(22)
        ax.set_xticks([])
        ax.xaxis.grid(False)
        ax.yaxis.grid(True, color="#CFCFCF", linewidth=0.75, linestyle="-")
        ax.spines["polar"].set_color("#B0B0B0")
        ax.spines["polar"].set_linewidth(0.9)

        bar_w = np.deg2rad(bar_w_deg)
        off = np.deg2rad(pair_offset_deg)

        for i in range(n_cat):
            theta_c = np.deg2rad(start_deg + i * sector_deg)
            shades = _make_four_shades(cat_colors[i])
            max_app, min_app, max_rem, min_rem = bounds[i]

            # Applied pair (slightly clockwise-left): max underneath (lightest), min on top
            ax.bar(
                theta_c - off, max_app, width=bar_w, bottom=0.0,
                color=shades[0], edgecolor="none", zorder=2, alpha=0.95
            )
            ax.bar(
                theta_c - off, min_app, width=bar_w * 0.88, bottom=0.0,
                color=shades[1], edgecolor="none", zorder=3, alpha=0.95
            )

            # Removed pair (slightly clockwise-right): max underneath, min on top (darkest)
            ax.bar(
                theta_c + off, max_rem, width=bar_w, bottom=0.0,
                color=shades[2], edgecolor="none", zorder=2.5, alpha=0.95
            )
            ax.bar(
                theta_c + off, min_rem, width=bar_w * 0.88, bottom=0.0,
                color=shades[3], edgecolor="none", zorder=3.5, alpha=0.95
            )

        # Crisp title directly above polar ring
        ax.text(
            0.5, 1.07, title_str,
            transform=ax.transAxes, ha="center", va="bottom",
            fontsize=11.6, color="#111111", fontweight="normal"
        )
        # Unit label near top-right outside 300 ring (clear of both 300 and legend)
        ax.text(
            0.85, 0.965, r"$\mathrm{kg\ ha^{-1}\ yr^{-1}}$",
            transform=ax.transAxes, ha="left", va="center",
            fontsize=8.6, color="#111111"
        )

    draw_polar(ax_p1, applied_removed_bounds, "投入/移除边界")
    draw_polar(ax_p2, mean_based_bounds, "均值基准边界")

    # ---- Panel a legends (right side, aligned with polar title baseline) ----
    ax_leg = fig.add_axes([0.692, 0.618, 0.298, 0.352])
    ax_leg.set_axis_off()
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)

    ax_leg.text(0.01, 0.975, "单元类别（基础色）", fontsize=10.5, color="#111111", va="top", ha="left")

    row_h = 0.056
    y_top_l = 0.875
    sw_w = 0.044
    sw_h = 0.042

    for i in range(n_cat):
        if i < 9:
            x0 = 0.01
            y0 = y_top_l - i * row_h
        else:
            x0 = 0.545
            y0 = y_top_l - (i - 9) * row_h
        rect = mpatches.Rectangle(
            (x0, y0), sw_w, sw_h,
            facecolor=cat_colors[i], edgecolor="none",
            transform=ax_leg.transAxes
        )
        ax_leg.add_patch(rect)
        ax_leg.text(
            x0 + sw_w + 0.018, y0 + sw_h * 0.48, labels[i],
            fontsize=8.3, color="#1A1A1A", va="center", ha="left",
            transform=ax_leg.transAxes
        )

    # Shades legend below
    ax_leg.text(0.01, 0.330, "深浅梯度（浅 → 深）", fontsize=10.5, color="#111111", va="top", ha="left")
    shade_items = [
        ("#BDBDBD", "最大投入"),
        ("#949494", "最小投入"),
        ("#6B6B6B", "最大移除"),
        ("#3B3B3B", "最小移除"),
    ]
    if themed:
        # Derive visible gray-to-theme tint ramp so swatch legend aligns smoothly
        base_t = cat_colors[0]
        shade_items = [
            (_mix_hex(base_t, (1.0, 1.0, 1.0), 0.65), "最大投入"),
            (_mix_hex(base_t, (1.0, 1.0, 1.0), 0.38), "最小投入"),
            (_mix_hex(base_t, (0.0, 0.0, 0.0), 0.05), "最大移除"),
            (_mix_hex(base_t, (0.0, 0.0, 0.0), 0.35), "最小移除"),
        ]
    for j, (sc, slbl) in enumerate(shade_items):
        y0 = 0.232 - j * 0.055
        rect = mpatches.Rectangle(
            (0.01, y0), sw_w, sw_h * 0.96,
            facecolor=sc, edgecolor="none",
            transform=ax_leg.transAxes
        )
        ax_leg.add_patch(rect)
        ax_leg.text(
            0.01 + sw_w + 0.018, y0 + sw_h * 0.46, slbl,
            fontsize=8.6, color="#1A1A1A", va="center", ha="left",
            transform=ax_leg.transAxes
        )

    # ---- Panel b: scenario envelopes across 8 cases per input level ----
    ax_b = fig.add_axes([0.072, 0.175, 0.905, 0.388])
    ax_b.set_facecolor("#FFFFFF")

    xs = np.arange(n_cat, dtype=float)

    # Protection range band (horizontal background band)
    ax_b.axhspan(12.0, 50.0, color=gw_color, alpha=0.88, zorder=0, lw=0)

    # Envelope filled bands
    ax_b.fill_between(xs, env_o_lo, env_o_hi, color=scen_fills[0], alpha=0.68, lw=0, zorder=1.0)
    ax_b.fill_between(xs, env_b_lo, env_b_hi, color=scen_fills[1], alpha=0.64, lw=0, zorder=1.2)
    ax_b.fill_between(xs, env_g_lo, env_g_hi, color=scen_fills[2], alpha=0.66, lw=0, zorder=1.4)

    # Dashed horizontal reference line near 28
    ax_b.axhline(28.0, color="#1A1A1A", linestyle=(0, (4.2, 3.0)), linewidth=1.15, zorder=2.2)

    # Scatter 8 case dots per level per category with crisp horizontal separation
    for i in range(n_cat):
        vo = _expand_to_eight(raw_o[i], env_o_lo[i], env_o_hi[i], rng)
        vb = _expand_to_eight(raw_b[i], env_b_lo[i], env_b_hi[i], rng)
        vg = _expand_to_eight(raw_g[i], env_g_lo[i], env_g_hi[i], rng)

        xo = i - 0.085 + rng.uniform(-0.025, 0.025, size=8)
        xb = i + 0.000 + rng.uniform(-0.025, 0.025, size=8)
        xg = i + 0.085 + rng.uniform(-0.025, 0.025, size=8)

        ax_b.scatter(xo, vo, s=17.5, color=scen_dots[0], edgecolors="none", alpha=0.98, zorder=3.0)
        ax_b.scatter(xb, vb, s=17.5, color=scen_dots[1], edgecolors="none", alpha=0.98, zorder=3.2)
        ax_b.scatter(xg, vg, s=17.5, color=scen_dots[2], edgecolors="none", alpha=0.98, zorder=3.4)

    # Axes styling
    ax_b.set_xlim(-0.62, n_cat - 0.38)
    ax_b.set_ylim(0.0, 620.0)
    ax_b.set_yticks([0, 100, 200, 300, 400, 500, 600])
    ax_b.set_yticklabels(["0", "100", "200", "300", "400", "500", "600"], fontsize=9.8, color="#1A1A1A")
    ax_b.set_xticks(xs)
    ax_b.set_xticklabels(labels, rotation=90, ha="center", va="top", fontsize=9.3, color="#1A1A1A")
    ax_b.tick_params(axis="x", length=4.5, width=0.85, color="#333333", pad=6)
    ax_b.tick_params(axis="y", length=4.5, width=0.85, color="#333333", pad=5)
    ax_b.grid(False)

    for spine in ("top", "right", "bottom", "left"):
        ax_b.spines[spine].set_color("#333333")
        ax_b.spines[spine].set_linewidth(0.85)
        ax_b.spines[spine].set_visible(True)

    ax_b.set_ylabel(
        r"指标盈余（潜在流失通量）($\mathrm{kg\ ha^{-1}\ yr^{-1}}$)",
        fontsize=10.6, color="#111111", labelpad=8
    )
    ax_b.set_title(
        "各投入水平下八种工况的情景包络带",
        fontsize=11.8, color="#111111", pad=10, fontweight="normal"
    )

    # Panel b legend (inside top-right, frameless)
    leg_handles = [
        mpatches.Patch(facecolor=scen_fills[0], edgecolor="none", alpha=0.82, label="零投入水平：范围"),
        mpatches.Patch(facecolor=scen_fills[1], edgecolor="none", alpha=0.82, label="半投入水平：范围"),
        mpatches.Patch(facecolor=scen_fills[2], edgecolor="none", alpha=0.82, label="全投入水平：范围"),
        mpatches.Patch(facecolor=gw_color, edgecolor="none", alpha=0.92, label="安全保护阈值带"),
    ]
    ax_b.legend(
        handles=leg_handles,
        loc="upper right",
        bbox_to_anchor=(0.985, 0.965),
        frameon=False,
        fontsize=9.6,
        handlelength=1.15,
        handleheight=1.15,
        labelspacing=0.65,
        handletextpad=0.65,
    )

    # ---- Nature-style bold lowercase panel tags ----
    fig.text(0.012, 0.976, "a", fontsize=15.5, fontweight="bold", color="#000000", va="top", ha="left")
    fig.text(0.012, 0.594, "b", fontsize=15.5, fontweight="bold", color="#000000", va="top", ha="left")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
