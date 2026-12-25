import os
import sys
from pathlib import Path

import numpy as np
from scipy.interpolate import PchipInterpolator
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

# NewMathAgent palette integration
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    def get_palette(name="auto"):
        return ["#5C3484", "#F2AE72", "#4A80B5", "#21853C", "#C4B333", "#DE6A70"]
    def get_colormap(name=None):
        return plt.get_cmap(name or "viridis")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return 1:1 faithful Nature Sustainability colors by default; switch on NMA env vars."""
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c_purple = pal[0]
        c_green = pal[1]
        c_coral = pal[2]
        c_blue = pal[3]
        c_gold = pal[4]
        c_peach = pal[5]
    else:
        c_purple = "#5C3484"
        c_peach = "#F2AE72"
        c_blue = "#4A80B5"
        c_green = "#21853C"
        c_gold = "#C4B333"
        c_coral = "#DE6A70"

    if cmap_name:
        try:
            cm = plt.get_cmap(cmap_name)
        except Exception:
            cm = get_colormap(cmap_name)
        c_band = cm(0.62)
        c_band_alpha = 0.28
        c_dotted = cm(0.28)
        c_bg = "#F6F7FA"
    else:
        c_band = "#D4D5DA"
        c_band_alpha = 0.65
        c_dotted = "#64666D"
        c_bg = "#F6F6FB"

    return {
        "purple": c_purple,
        "peach": c_peach,
        "blue": c_blue,
        "green": c_green,
        "gold": c_gold,
        "coral": c_coral,
        "band": c_band,
        "band_alpha": c_band_alpha,
        "dotted": c_dotted,
        "bg": c_bg,
        "ink": "#1A1A1E",
    }


def pchip(xs, ys, years):
    return PchipInterpolator(xs, ys)(years)


def build_fan_from_anchors(years, rates, anchor_years, low_vals, high_vals, gamma=1.0):
    """Build smooth monotonic rate-family curves spanning [low_vals, high_vals]."""
    y_low = pchip(anchor_years, low_vals, years)
    y_high = pchip(anchor_years, high_vals, years)
    r_min, r_max = rates[0], rates[-1]
    curves = {}
    for r in rates:
        w = ((r - r_min) / (r_max - r_min)) ** gamma
        curves[round(float(r), 2)] = y_low + w * (y_high - y_low)
    return curves, y_low, y_high


def style_axes(ax, colors, xticks=True, show_xlabel=True):
    ax.set_facecolor(colors["bg"])
    for sp in ax.spines.values():
        sp.set_edgecolor(colors["ink"])
        sp.set_linewidth(0.7)
    ax.tick_params(axis="both", which="major", direction="out", length=2.8, width=0.65,
                   colors=colors["ink"], labelsize=8.1, pad=2.2)
    ax.set_xlim(2030, 2100)
    ax.set_xticks(np.arange(2030, 2101, 10))
    if xticks:
        ax.set_xticklabels([str(y) for y in range(2030, 2101, 10)])
        if show_xlabel:
            ax.set_xlabel("年份", fontsize=8.4, labelpad=2.0, color=colors["ink"])
    else:
        ax.set_xticklabels([])
        ax.tick_params(axis="x", length=0)
    ax.grid(False)


def plot_rate_bundle(ax, years, marker_idx, curves, y_low, y_high,
                     r_green, r_gold, r_coral, colors, yerr_scale=0.0):
    # Grey uncertainty band
    ax.fill_between(years, y_low, y_high, color=colors["band"], alpha=colors["band_alpha"],
                    linewidth=0, zorder=1)
    # All dotted rate lines
    for r, y in curves.items():
        ax.plot(years, y, linestyle=(0, (1.1, 1.3)), linewidth=0.58,
                color=colors["dotted"], alpha=0.82, zorder=2)

    ym = years[marker_idx]
    # Highlighted 3 key scenarios with delicate error ticks & distinct markers
    series = [
        (r_gold, colors["gold"], "s", 3.3, "#F5F2DC"),
        (r_coral, colors["coral"], "*", 5.0, colors["coral"]),
        (r_green, colors["green"], "d", 3.9, "#CFE8D5"),
    ]
    for z, (r_key, col, mk, ms, mfc) in enumerate(series, start=3):
        y = curves[round(float(r_key), 2)]
        ax.plot(years, y, color=col, linewidth=1.2, zorder=z)
        y_pts = y[marker_idx]
        if yerr_scale > 0:
            yerr = yerr_scale * (0.35 + 0.65 * ((ym - 2030.0) / 70.0))
            ax.errorbar(ym, y_pts, yerr=yerr, fmt="none", ecolor=col,
                        elinewidth=0.85, capsize=0, zorder=z)
        if mk == "*":
            ax.plot(ym, y_pts, linestyle="none", marker=mk, markersize=ms,
                    markerfacecolor=col, markeredgecolor=col, markeredgewidth=0.55, zorder=z + 0.2)
        else:
            ax.plot(ym, y_pts, linestyle="none", marker=mk, markersize=ms,
                    markerfacecolor=mfc, markeredgecolor=col, markeredgewidth=0.95, zorder=z + 0.2)


def add_panel_title(fig, x, y, letter, title, ink="#1A1A1E"):
    fig.text(x, y, letter, fontsize=11.5, fontweight="bold", va="bottom", ha="left",
             color=ink, family="DejaVu Sans")
    fig.text(x + 0.023, y + 0.001, title, fontsize=8.8, fontweight="normal", va="bottom",
             ha="left", color=ink)


def main():
    colors = resolve_colors()
    years = np.arange(2030, 2101)
    marker_idx = np.arange(0, len(years), 5)

    rates_s1 = np.round(np.arange(0.5, 1.401, 0.1), 2)
    rates_s2 = np.round(np.arange(0.8, 2.001, 0.1), 2)

    # Exact aspect ratio of original 1489 x 2379 (ar = 0.6259)
    fig = plt.figure(figsize=(8.6, 13.74), facecolor="#FFFFFF")

    left_x = 0.112
    right_x = 0.592
    col_w = 0.388

    # ================================================================
    # ROW 1 & 2: Relative scale evolution (a, b, c, d)
    # ================================================================
    top_h = 0.174
    y_row1 = 0.798  # a, b -> top at 0.972
    y_row2 = 0.578  # c, d -> top at 0.752

    # Panel a: Global total S1-L1
    ax_a = fig.add_axes([left_x, y_row1, col_w, top_h])
    style_axes(ax_a, colors)
    curves_a, lo_a, hi_a = build_fan_from_anchors(
        years, rates_s1,
        [2030, 2045, 2060, 2075, 2090, 2100],
        [1.12, 1.03, 0.97, 0.92, 0.84, 0.80],
        [1.12, 1.15, 1.21, 1.28, 1.29, 1.30],
    )
    demand_a = pchip([2030, 2050, 2070, 2088, 2100], [0.97, 0.99, 1.02, 1.06, 1.11], years)
    ax_a.plot(years, demand_a, color=colors["blue"], linewidth=1.25, zorder=2.6)
    plot_rate_bundle(ax_a, years, marker_idx, curves_a, lo_a, hi_a,
                     1.2, 0.8, 1.0, colors, yerr_scale=0.025)
    ax_a.set_ylim(0.7, 2.0)
    ax_a.set_yticks([0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0])
    ax_a.set_ylabel("相对基准年规模\n（无量纲）", fontsize=8.3, labelpad=4, color=colors["ink"])
    add_panel_title(fig, left_x - 0.088, y_row1 + top_h + 0.008, "a", "全局总量  情景 S1–L1", colors["ink"])

    # Panel b: Global total S2-H2
    ax_b = fig.add_axes([right_x, y_row1, col_w, top_h])
    style_axes(ax_b, colors)
    curves_b, lo_b, hi_b = build_fan_from_anchors(
        years, rates_s2,
        [2030, 2045, 2060, 2075, 2090, 2100],
        [1.14, 1.12, 1.12, 1.11, 1.07, 1.05],
        [1.14, 1.27, 1.46, 1.65, 1.77, 1.85],
    )
    demand_b = pchip([2030, 2045, 2060, 2080, 2100], [1.07, 1.14, 1.18, 1.16, 1.12], years)
    ax_b.plot(years, demand_b, color=colors["blue"], linewidth=1.25, zorder=2.6)
    plot_rate_bundle(ax_b, years, marker_idx, curves_b, lo_b, hi_b,
                     1.8, 1.1, 1.6, colors, yerr_scale=0.025)
    ax_b.set_ylim(0.7, 2.0)
    ax_b.set_yticks([0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0])
    add_panel_title(fig, right_x - 0.048, y_row1 + top_h + 0.007, "b", "全局总量  情景 S2–H2", colors["ink"])

    # Panel c: High-latitude S1-L1
    ax_c = fig.add_axes([left_x, y_row2, col_w, top_h])
    style_axes(ax_c, colors)
    curves_c, lo_c, hi_c = build_fan_from_anchors(
        years, rates_s1,
        [2030, 2042, 2055, 2070, 2085, 2100],
        [1.04, 0.85, 0.72, 0.65, 0.59, 0.56],
        [1.04, 0.94, 0.89, 0.95, 1.00, 1.06],
    )
    demand_c = pchip([2030, 2045, 2060, 2085, 2100], [1.04, 1.00, 0.99, 1.04, 1.03], years)
    ax_c.plot(years, demand_c, color=colors["blue"], linewidth=1.25, zorder=2.6)
    plot_rate_bundle(ax_c, years, marker_idx, curves_c, lo_c, hi_c,
                     1.2, 0.8, 1.0, colors, yerr_scale=0.032)
    ax_c.set_ylim(0.3, 2.2)
    ax_c.set_yticks([0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2])
    ax_c.set_ylabel("相对基准年规模\n（无量纲）", fontsize=8.3, labelpad=4, color=colors["ink"])
    add_panel_title(fig, left_x - 0.088, y_row2 + top_h + 0.008, "c", "高纬区域  情景 S1–L1", colors["ink"])

    # Panel d: High-latitude S2-H2
    ax_d = fig.add_axes([right_x, y_row2, col_w, top_h])
    style_axes(ax_d, colors)
    curves_d, lo_d, hi_d = build_fan_from_anchors(
        years, rates_s2,
        [2030, 2045, 2058, 2075, 2090, 2100],
        [1.10, 0.94, 0.88, 0.92, 0.94, 0.92],
        [1.10, 1.07, 1.18, 1.54, 1.86, 2.09],
    )
    demand_d = pchip([2030, 2048, 2065, 2085, 2100], [1.05, 1.02, 1.00, 0.98, 0.96], years)
    ax_d.plot(years, demand_d, color=colors["blue"], linewidth=1.25, zorder=2.6)
    plot_rate_bundle(ax_d, years, marker_idx, curves_d, lo_d, hi_d,
                     1.8, 1.1, 1.6, colors, yerr_scale=0.032)
    ax_d.set_ylim(0.3, 2.2)
    ax_d.set_yticks([0.4, 0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2])
    add_panel_title(fig, right_x - 0.048, y_row2 + top_h + 0.007, "d", "高纬区域  情景 S2–H2", colors["ink"])

    # ================================================================
    # LEGEND 1 (below panels c & d, clean frameless two-column)
    # ================================================================
    def make_legend1_handles():
        return [
            Line2D([0], [0], color=colors["blue"], lw=1.35),
            Line2D([0], [0], color=colors["green"], lw=1.25, marker="d", markersize=4.4,
                   markerfacecolor="#CFE8D5", markeredgecolor=colors["green"], markeredgewidth=1.0),
            Line2D([0], [0], color=colors["gold"], lw=1.25, marker="s", markersize=4.0,
                   markerfacecolor="#F5F2DC", markeredgecolor=colors["gold"], markeredgewidth=1.0),
            Line2D([0], [0], color=colors["coral"], lw=1.25, marker="*", markersize=5.8,
                   markerfacecolor=colors["coral"], markeredgecolor=colors["coral"], markeredgewidth=0.6),
            Line2D([0], [0], color=colors["ink"], lw=1.15, linestyle=(0, (1.2, 1.2))),
        ]

    leg1_l = [
        "目标需求基线",
        "推荐方案（增速 1.2%）",
        "保守基准（方案 A，0.8%）",
        "均衡基准（方案 B，1.0%）",
        "增速区间 0.5%–1.4%（步长 0.1%）",
    ]
    leg1_r = [
        "目标需求基线",
        "推荐方案（增速 1.8%）",
        "保守基准（方案 A，1.1%）",
        "均衡基准（方案 B，1.6%）",
        "增速区间 0.8%–2.0%（步长 0.1%）",
    ]
    fig.legend(make_legend1_handles(), leg1_l, loc="upper left",
               bbox_to_anchor=(left_x - 0.005, 0.538), frameon=False,
               fontsize=7.8, handlelength=1.4, labelspacing=0.30, handletextpad=0.6)
    fig.legend(make_legend1_handles(), leg1_r, loc="upper left",
               bbox_to_anchor=(right_x - 0.005, 0.538), frameon=False,
               fontsize=7.8, handlelength=1.4, labelspacing=0.30, handletextpad=0.6)

    # ================================================================
    # ROW 3 & 4: Dual-panel Mismatch bar + Scale curves (e, f, g, h)
    # ================================================================
    # Row 3 (e, f)
    ef_bot_y, ef_bot_h = 0.285, 0.101
    ef_top_y, ef_top_h = ef_bot_y + ef_bot_h + 0.006, 0.045

    # Panel e: Global total S1-L1
    curves_e, lo_e, hi_e = build_fan_from_anchors(
        years, rates_s1,
        [2030, 2045, 2060, 2075, 2090, 2100],
        [2360, 2240, 2140, 2040, 1920, 1840],
        [2360, 2570, 2860, 3180, 3400, 3530],
    )
    target_e = pchip([2030, 2055, 2080, 2100], [4630, 4660, 4695, 4715], years)
    green_e = curves_e[1.20]
    diff_e = target_e - green_e

    ax_et = fig.add_axes([left_x, ef_top_y, col_w, ef_top_h])
    style_axes(ax_et, colors, xticks=False, show_xlabel=False)
    bar_cols_e = [colors["purple"] if d >= 0 else colors["peach"] for d in diff_e]
    ax_et.bar(years, np.abs(diff_e), width=0.68, color=bar_cols_e, edgecolor="none", zorder=2)
    ax_et.set_ylim(0, 2550)
    ax_et.set_yticks([0, 1000, 2000])
    ax_et.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax_et.set_ylabel("供需偏差\n（百万单位）", fontsize=7.3, linespacing=1.08, labelpad=3, color=colors["ink"])
    add_panel_title(fig, left_x - 0.088, ef_top_y + ef_top_h + 0.007, "e", "全局总量  情景 S1–L1", colors["ink"])

    ax_eb = fig.add_axes([left_x, ef_bot_y, col_w, ef_bot_h])
    style_axes(ax_eb, colors)
    ax_eb.plot(years, target_e, color=colors["purple"], linewidth=1.25, zorder=2.6)
    plot_rate_bundle(ax_eb, years, marker_idx, curves_e, lo_e, hi_e,
                     1.2, 0.8, 1.0, colors, yerr_scale=110.0)
    ax_eb.set_ylim(1200, 7400)
    ax_eb.set_yticks([2000, 3000, 4000, 5000, 6000, 7000])
    ax_eb.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    ax_eb.set_ylabel("系统规模\n（百万单位）", fontsize=7.8, linespacing=1.1, labelpad=3, color=colors["ink"])

    # Panel f: Global total S2-H2
    curves_f, lo_f, hi_f = build_fan_from_anchors(
        years, rates_s2,
        [2030, 2045, 2060, 2075, 2090, 2100],
        [2420, 2480, 2590, 2650, 2610, 2580],
        [2420, 2900, 3760, 4660, 5580, 6220],
    )
    target_f = pchip([2030, 2055, 2080, 2100], [4630, 4740, 4900, 5025], years)
    green_f = curves_f[1.80]
    diff_f = target_f - green_f

    ax_ft = fig.add_axes([right_x, ef_top_y, col_w, ef_top_h])
    style_axes(ax_ft, colors, xticks=False, show_xlabel=False)
    bar_cols_f = [colors["purple"] if d >= 0 else colors["peach"] for d in diff_f]
    ax_ft.bar(years, np.abs(diff_f), width=0.68, color=bar_cols_f, edgecolor="none", zorder=2)
    ax_ft.set_ylim(0, 2550)
    ax_ft.set_yticks([0, 1000, 2000])
    ax_ft.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
    add_panel_title(fig, right_x - 0.048, ef_top_y + ef_top_h + 0.007, "f", "全局总量  情景 S2–H2", colors["ink"])

    ax_fb = fig.add_axes([right_x, ef_bot_y, col_w, ef_bot_h])
    style_axes(ax_fb, colors)
    ax_fb.plot(years, target_f, color=colors["purple"], linewidth=1.25, zorder=2.6)
    plot_rate_bundle(ax_fb, years, marker_idx, curves_f, lo_f, hi_f,
                     1.8, 1.1, 1.6, colors, yerr_scale=110.0)
    ax_fb.set_ylim(1200, 7400)
    ax_fb.set_yticks([2000, 3000, 4000, 5000, 6000, 7000])
    ax_fb.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))

    # Row 4 (g, h)
    gh_bot_y, gh_bot_h = 0.099, 0.088
    gh_top_y, gh_top_h = gh_bot_y + gh_bot_h + 0.006, 0.039

    # Panel g: High-latitude S1-L1
    curves_g, lo_g, hi_g = build_fan_from_anchors(
        years, rates_s1,
        [2030, 2042, 2055, 2070, 2085, 2100],
        [240, 200, 173, 155, 139, 128],
        [240, 222, 216, 232, 244, 256],
    )
    target_g = pchip([2030, 2055, 2080, 2100], [386, 405, 406, 406], years)
    green_g = curves_g[1.20]
    diff_g = target_g - green_g

    ax_gt = fig.add_axes([left_x, gh_top_y, col_w, gh_top_h])
    style_axes(ax_gt, colors, xticks=False, show_xlabel=False)
    bar_cols_g = [colors["purple"] if d >= 0 else colors["peach"] for d in diff_g]
    ax_gt.bar(years, np.abs(diff_g), width=0.68, color=bar_cols_g, edgecolor="none", zorder=2)
    ax_gt.set_ylim(0, 325)
    ax_gt.set_yticks([0, 100, 200, 300])
    ax_gt.set_ylabel("供需偏差\n（百万单位）", fontsize=7.0, linespacing=1.06, labelpad=3, color=colors["ink"])
    add_panel_title(fig, left_x - 0.088, gh_top_y + gh_top_h + 0.007, "g", "高纬区域  情景 S1–L1", colors["ink"])

    ax_gb = fig.add_axes([left_x, gh_bot_y, col_w, gh_bot_h])
    style_axes(ax_gb, colors)
    ax_gb.plot(years, target_g, color=colors["purple"], linewidth=1.25, zorder=2.6)
    plot_rate_bundle(ax_gb, years, marker_idx, curves_g, lo_g, hi_g,
                     1.2, 0.8, 1.0, colors, yerr_scale=9.0)
    ax_gb.set_ylim(100, 740)
    ax_gb.set_yticks([200, 300, 400, 500, 600, 700])
    ax_gb.set_ylabel("系统规模\n（百万单位）", fontsize=7.8, linespacing=1.1, labelpad=3, color=colors["ink"])

    # Panel h: High-latitude S2-H2
    curves_h, lo_h, hi_h = build_fan_from_anchors(
        years, rates_s2,
        [2030, 2045, 2058, 2075, 2090, 2100],
        [250, 216, 204, 204, 204, 202],
        [250, 246, 272, 355, 438, 495],
    )
    target_h = pchip([2030, 2055, 2085, 2100], [396, 464, 610, 610], years)
    green_h = curves_h[1.80]
    diff_h = target_h - green_h

    ax_ht = fig.add_axes([right_x, gh_top_y, col_w, gh_top_h])
    style_axes(ax_ht, colors, xticks=False, show_xlabel=False)
    bar_cols_h = [colors["purple"] if d >= 0 else colors["peach"] for d in diff_h]
    ax_ht.bar(years, np.abs(diff_h), width=0.68, color=bar_cols_h, edgecolor="none", zorder=2)
    ax_ht.set_ylim(0, 325)
    ax_ht.set_yticks([0, 100, 200, 300])
    add_panel_title(fig, right_x - 0.048, gh_top_y + gh_top_h + 0.007, "h", "高纬区域  情景 S2–H2", colors["ink"])

    ax_hb = fig.add_axes([right_x, gh_bot_y, col_w, gh_bot_h])
    style_axes(ax_hb, colors)
    ax_hb.plot(years, target_h, color=colors["purple"], linewidth=1.25, zorder=2.6)
    plot_rate_bundle(ax_hb, years, marker_idx, curves_h, lo_h, hi_h,
                     1.8, 1.1, 1.6, colors, yerr_scale=9.0)
    ax_hb.set_ylim(100, 740)
    ax_hb.set_yticks([200, 300, 400, 500, 600, 700])

    # ================================================================
    # LEGEND 2 (below panels g & h, clean frameless two-column)
    # ================================================================
    def make_legend2_handles():
        return [
            Patch(facecolor=colors["purple"], edgecolor="none"),
            Patch(facecolor=colors["peach"], edgecolor="none"),
            Line2D([0], [0], color=colors["purple"], lw=1.35),
            Line2D([0], [0], color=colors["green"], lw=1.25, marker="d", markersize=4.4,
                   markerfacecolor="#CFE8D5", markeredgecolor=colors["green"], markeredgewidth=1.0),
            Line2D([0], [0], color=colors["gold"], lw=1.25, marker="s", markersize=4.0,
                   markerfacecolor="#F5F2DC", markeredgecolor=colors["gold"], markeredgewidth=1.0),
            Line2D([0], [0], color=colors["coral"], lw=1.25, marker="*", markersize=5.8,
                   markerfacecolor=colors["coral"], markeredgecolor=colors["coral"], markeredgewidth=0.6),
            Line2D([0], [0], color=colors["ink"], lw=1.15, linestyle=(0, (1.2, 1.2))),
        ]

    leg2_l = [
        r"供需偏差（$S_{\mathrm{E}} > S_{\mathrm{W}}$）",
        r"供需偏差（$S_{\mathrm{W}} > S_{\mathrm{E}}$）",
        r"目标容量 $S_{\mathrm{E}}$—S1–L1",
        r"供给容量 $S_{\mathrm{W}}$（推荐方案，1.2%）",
        r"供给容量 $S_{\mathrm{W}}$（方案 A，0.8%）",
        r"供给容量 $S_{\mathrm{W}}$（方案 B，1.0%）",
        r"供给容量 $S_{\mathrm{W}}$（0.5%–1.4%，步长 0.1%）",
    ]
    leg2_r = [
        r"供需偏差（$S_{\mathrm{E}} > S_{\mathrm{W}}$）",
        r"供需偏差（$S_{\mathrm{W}} > S_{\mathrm{E}}$）",
        r"目标容量 $S_{\mathrm{E}}$—S2–H2",
        r"供给容量 $S_{\mathrm{W}}$（推荐方案，1.8%）",
        r"供给容量 $S_{\mathrm{W}}$（方案 A，1.1%）",
        r"供给容量 $S_{\mathrm{W}}$（方案 B，1.6%）",
        r"供给容量 $S_{\mathrm{W}}$（0.8%–2.0%，步长 0.1%）",
    ]
    fig.legend(make_legend2_handles(), leg2_l, loc="upper left",
               bbox_to_anchor=(left_x - 0.005, 0.064), frameon=False,
               fontsize=7.3, handlelength=1.4, labelspacing=0.26, handletextpad=0.6)
    fig.legend(make_legend2_handles(), leg2_r, loc="upper left",
               bbox_to_anchor=(right_x - 0.005, 0.064), frameon=False,
               fontsize=7.3, handlelength=1.4, labelspacing=0.26, handletextpad=0.6)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.06)
    plt.close(fig)


if __name__ == "__main__":
    main()
