# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _blend(hex_color, target, amount):
    """Blend hex_color toward target RGB tuple by amount in [0, 1]."""
    c = np.array(mcolors.to_rgb(hex_color))
    t = np.array(target)
    return mcolors.to_hex(np.clip((1.0 - amount) * c + amount * t, 0.0, 1.0))


def _resolve_colors():
    """Return palette dict preserving exact reference hues unless recolor env is set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env:
        raw = list(get_palette("auto"))
        if len(raw) < 4:
            raw = (raw * 4)[:4]
        c_coral, c_blue, c_gold, c_purple = raw[0], raw[1], raw[2], raw[3]
        return {
            "coral_bar": _blend(c_coral, (1, 1, 1), 0.12),
            "coral_box": _blend(c_coral, (0, 0, 0), 0.08),
            "coral_vfill": _blend(c_coral, (1, 1, 1), 0.18),
            "coral_vedge": _blend(c_coral, (0, 0, 0), 0.22),
            "blue_bar": _blend(c_blue, (1, 1, 1), 0.12),
            "blue_box": _blend(c_blue, (0, 0, 0), 0.08),
            "blue_vfill": _blend(c_blue, (1, 1, 1), 0.18),
            "blue_vedge": _blend(c_blue, (0, 0, 0), 0.22),
            "gold_bar": _blend(c_gold, (1, 1, 1), 0.12),
            "gold_box": _blend(c_gold, (0, 0, 0), 0.10),
            "gold_vfill": _blend(c_gold, (1, 1, 1), 0.18),
            "gold_vedge": _blend(c_gold, (0, 0, 0), 0.24),
            "purple_edge": _blend(c_purple, (0, 0, 0), 0.18),
            "purple_vfill": _blend(c_purple, (1, 1, 1), 0.30),
            "b_fills": [
                _blend(c_coral, (1, 1, 1), 0.38),
                _blend(c_blue, (1, 1, 1), 0.35),
                _blend(c_gold, (1, 1, 1), 0.38),
                _blend(c_purple, (1, 1, 1), 0.35),
            ],
        }
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        cols = [mcolors.to_hex(cm(v)[:3]) for v in (0.15, 0.42, 0.68, 0.90)]
        c_coral, c_blue, c_gold, c_purple = cols
        return {
            "coral_bar": _blend(c_coral, (1, 1, 1), 0.12),
            "coral_box": _blend(c_coral, (0, 0, 0), 0.08),
            "coral_vfill": _blend(c_coral, (1, 1, 1), 0.18),
            "coral_vedge": _blend(c_coral, (0, 0, 0), 0.22),
            "blue_bar": _blend(c_blue, (1, 1, 1), 0.12),
            "blue_box": _blend(c_blue, (0, 0, 0), 0.08),
            "blue_vfill": _blend(c_blue, (1, 1, 1), 0.18),
            "blue_vedge": _blend(c_blue, (0, 0, 0), 0.22),
            "gold_bar": _blend(c_gold, (1, 1, 1), 0.12),
            "gold_box": _blend(c_gold, (0, 0, 0), 0.10),
            "gold_vfill": _blend(c_gold, (1, 1, 1), 0.18),
            "gold_vedge": _blend(c_gold, (0, 0, 0), 0.24),
            "purple_edge": _blend(c_purple, (0, 0, 0), 0.18),
            "purple_vfill": _blend(c_purple, (1, 1, 1), 0.30),
            "b_fills": [
                _blend(c_coral, (1, 1, 1), 0.38),
                _blend(c_blue, (1, 1, 1), 0.35),
                _blend(c_gold, (1, 1, 1), 0.38),
                _blend(c_purple, (1, 1, 1), 0.35),
            ],
        }

    # Exact reference palette (Nature Climate Change swatches)
    return {
        "coral_bar": "#F9A198",
        "coral_box": "#F28277",
        "coral_vfill": "#F6A59A",
        "coral_vedge": "#D9665B",
        "blue_bar": "#94BBFD",
        "blue_box": "#6FA4F8",
        "blue_vfill": "#94BBFD",
        "blue_vedge": "#5A82CD",
        "gold_bar": "#E0B454",
        "gold_box": "#CC9826",
        "gold_vfill": "#D7AD4F",
        "gold_vedge": "#AB780C",
        "purple_edge": "#5F4BA3",
        "purple_vfill": "#A99DD8",
        "b_fills": [
            "#F5C0BC",  # Day-to-day temp var (soft coral-pink)
            "#A8C4F7",  # Monthly precip dev (soft blue)
            "#E5C88B",  # Wet days (soft tan/ochre)
            "#B6A8DE",  # Extreme precip (soft purple)
        ],
    }


def _build_kde_violin(rng, center, lo_cap, hi_cap, lo_ext, hi_ext, peak_shift=0.0,
                      tail_frac=0.22, bw_scale=0.85, n_samples=1600):
    """Generate deterministic KDE density profile matching exact summary bounds."""
    half_iqr = max((hi_cap - lo_cap) * 0.5, 0.08)
    n_core = int(n_samples * (1.0 - tail_frac))
    n_lo = (n_samples - n_core) // 2
    n_hi = n_samples - n_core - n_lo

    core = rng.normal(loc=center + peak_shift, scale=half_iqr * 0.85, size=n_core)
    # Skewed/stretched lower and upper tails matching reference violin silhouettes
    lo_span = max(center - lo_ext, 0.15)
    hi_span = max(hi_ext - center, 0.15)
    lo_tail = center - lo_span * rng.beta(1.5, 2.8, size=n_lo)
    hi_tail = center + hi_span * rng.beta(1.5, 3.0, size=n_hi)

    samples = np.concatenate([core, lo_tail, hi_tail])
    samples = np.clip(samples, lo_ext, hi_ext)

    kde = gaussian_kde(samples, bw_method=lambda k: k.scotts_factor() * bw_scale)
    y_grid = np.linspace(lo_ext, hi_ext, 240)
    dens = kde(y_grid)
    # Smoothly taper endpoints to exact whisker tips
    taper = np.sin(np.linspace(0.0, np.pi, len(y_grid))) ** 0.35
    dens = dens * taper
    if dens.max() > 0:
        dens = dens / dens.max()
    return y_grid, dens


def _draw_violin(ax, x_pos, y_grid, dens, max_hw, mean_val, lo_cap, hi_cap,
                 lo_ext, hi_ext, fill_col, edge_col, fill_alpha=0.52, cap_hw=0.064):
    """Draw one vertical KDE violin with whisker, IQR/SD caps, and center dot."""
    w = dens * max_hw
    ax.fill_betweenx(
        y_grid, x_pos - w, x_pos + w,
        facecolor=fill_col, edgecolor="none", alpha=fill_alpha, zorder=2.5,
    )
    ax.plot(x_pos - w, y_grid, color=edge_col, lw=0.68, zorder=3.0)
    ax.plot(x_pos + w, y_grid, color=edge_col, lw=0.68, zorder=3.0)

    # Full whisker line
    ax.plot([x_pos, x_pos], [lo_ext, hi_ext], color=edge_col, lw=0.72, zorder=3.4)
    # Horizontal caps
    ax.plot([x_pos - cap_hw, x_pos + cap_hw], [lo_cap, lo_cap],
            color=edge_col, lw=0.90, solid_capstyle="butt", zorder=3.8)
    ax.plot([x_pos - cap_hw, x_pos + cap_hw], [hi_cap, hi_cap],
            color=edge_col, lw=0.90, solid_capstyle="butt", zorder=3.8)
    # Center point marker
    ax.scatter([x_pos], [mean_val], s=26, color=edge_col, edgecolor=edge_col,
               linewidths=0.4, zorder=4.5)


def _draw_top_legend_item(fig, x_center, y_center, box_fill, box_edge, label,
                          font_size=8.6, box_w=0.0175, box_h=0.025, line_ext=0.0045):
    """Draw iconic Nature-style legend glyph (filled box + horizontal line + dot) + label."""
    x0 = x_center
    # Vertical whisker hint inside/slightly beyond box? Original has crisp box + horizontal line + dot
    rect = mpatches.Rectangle(
        (x0, y_center - box_h / 2), box_w, box_h,
        transform=fig.transFigure, facecolor=box_fill, edgecolor=box_edge,
        linewidth=0.78, zorder=10,
    )
    fig.add_artist(rect)
    line = plt.Line2D(
        [x0 - line_ext * 0.6, x0 + box_w + line_ext * 0.6],
        [y_center, y_center],
        transform=fig.transFigure, color=box_edge, linewidth=0.95, zorder=11,
    )
    fig.add_artist(line)
    dot = mpatches.Ellipse(
        (x0 + box_w / 2, y_center), width=0.0072, height=0.0072 * 1.483,
        transform=fig.transFigure, facecolor=box_edge, edgecolor="none", zorder=12,
    )
    fig.add_artist(dot)
    fig.text(
        x0 + box_w + 0.008, y_center, label,
        transform=fig.transFigure, ha="left", va="center",
        fontsize=font_size, color="#1F1F1F", linespacing=1.18,
    )


def _draw_bar_legend_item(fig, x_start, y_center, swatch_col, label,
                          font_size=8.4, sw_w=0.0155, sw_h=0.026):
    """Draw clean borderless rectangle swatch + text label for variance panels c & d."""
    rect = mpatches.Rectangle(
        (x_start, y_center - sw_h / 2), sw_w, sw_h,
        transform=fig.transFigure, facecolor=swatch_col, edgecolor="none", zorder=10,
    )
    fig.add_artist(rect)
    fig.text(
        x_start + sw_w + 0.0075, y_center, label,
        transform=fig.transFigure, ha="left", va="center",
        fontsize=font_size, color="#1F1F1F", linespacing=1.18,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal = _resolve_colors()
    rng = np.random.default_rng(752)

    # Exact canvas aspect ratio matching reference image (2171 x 1464, AR = 1.483)
    fig = plt.figure(figsize=(11.864, 8.0), facecolor="#FFFFFF")

    # Invisible corner anchors to lock tight bounding-box aspect ratio exactly to 1.483
    fig.add_artist(mpatches.Rectangle(
        (0.001, 0.001), 0.998, 0.998,
        transform=fig.transFigure, facecolor="none", edgecolor="#FFFFFF", linewidth=0.6, zorder=0,
    ))

    # ------------------------------------------------------------------
    # Top legends for panels a and b
    # ------------------------------------------------------------------
    y_top_leg = 0.962
    _draw_top_legend_item(fig, 0.056, y_top_leg, _blend(pal["coral_vfill"], (1, 1, 1), 0.25),
                          pal["coral_vedge"], "全部指标")
    _draw_top_legend_item(fig, 0.160, y_top_leg, _blend(pal["blue_vfill"], (1, 1, 1), 0.25),
                          pal["blue_vedge"], "年均温度")
    _draw_top_legend_item(fig, 0.264, y_top_leg, _blend(pal["gold_vfill"], (1, 1, 1), 0.25),
                          pal["gold_vedge"], "年均降水")
    _draw_top_legend_item(fig, 0.368, y_top_leg, _blend(pal["purple_vfill"], (1, 1, 1), 0.25),
                          pal["purple_edge"], "变率与极值")

    _draw_top_legend_item(fig, 0.517, y_top_leg, pal["b_fills"][0],
                          pal["purple_edge"], "逐日温度\n变率")
    _draw_top_legend_item(fig, 0.640, y_top_leg, pal["b_fills"][1],
                          pal["purple_edge"], "月度降水\n偏差")
    _draw_top_legend_item(fig, 0.764, y_top_leg, pal["b_fills"][2],
                          pal["purple_edge"], "湿润\n日数")
    _draw_top_legend_item(fig, 0.880, y_top_leg, pal["b_fills"][3],
                          pal["purple_edge"], "极端\n降水")

    # ------------------------------------------------------------------
    # Panel a: Global indicator impact (%) - main components
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.058, 0.558, 0.432, 0.326])
    fig.text(0.008, 0.896, "a", fontsize=14.5, fontweight="bold", ha="left", va="center", color="#000000")

    ax_a.axhline(0.0, color="#3A3A3A", linestyle=(0, (4, 3)), linewidth=1.0, zorder=1)
    ax_a.axhline(-10.0, color="#BDBDBD", linestyle=(0, (4, 3)), linewidth=0.95, zorder=1)
    ax_a.axhline(-26.2, color="#BDBDBD", linestyle=(0, (4, 3)), linewidth=0.95, zorder=1)

    # Reference line annotations (domain-desensitized, zero country/historical names)
    ax_a.text(1.36, -10.9, "典型区域收缩参考线\n（高扰动工况 A）",
              ha="center", va="top", fontsize=7.9, color="#737373", linespacing=1.22, zorder=2)
    ax_a.text(1.24, -25.4, "极端情景 B 跌幅（系统性冲击参考线）",
              ha="center", va="bottom", fontsize=7.9, color="#737373", zorder=2)

    # Data specs: (mean, lo_cap, hi_cap, lo_ext, hi_ext, peak_shift, tail_frac, bw_scale)
    data_a = {
        1: [
            (-3.1, -4.8, -1.3, -15.8, 1.3, 0.35, 0.25, 0.82),   # All indicators
            (-3.1, -4.9, -1.4, -14.5, 1.2, 0.30, 0.24, 0.82),   # Annual temp
            (0.05, -0.25, 0.35, -2.3, 2.5, 0.0, 0.20, 0.65),    # Annual precip
            (0.00, -0.35, 0.35, -4.5, 3.2, 0.0, 0.26, 0.65),    # Var & ext
        ],
        2: [
            (-5.4, -8.4, -2.5, -18.8, 1.2, 0.45, 0.26, 0.84),
            (-5.5, -8.5, -2.7, -17.8, 0.8, 0.40, 0.25, 0.84),
            (0.02, -0.30, 0.35, -2.2, 2.3, 0.0, 0.20, 0.65),
            (0.00, -0.40, 0.40, -4.6, 2.8, 0.0, 0.26, 0.65),
        ],
        3: [
            (-9.9, -14.9, -5.4, -27.5, 0.5, 0.55, 0.28, 0.86),
            (-10.0, -14.9, -5.5, -27.2, 0.2, 0.50, 0.28, 0.86),
            (0.05, -0.30, 0.40, -2.0, 2.5, 0.0, 0.20, 0.65),
            (-0.10, -0.50, 0.35, -5.5, 3.2, 0.0, 0.26, 0.65),
        ],
    }
    offsets = [-0.215, -0.072, 0.072, 0.215]
    a_fills = [pal["coral_vfill"], pal["blue_vfill"], pal["gold_vfill"], pal["purple_vfill"]]
    a_edges = [pal["coral_vedge"], pal["blue_vedge"], pal["gold_vedge"], pal["purple_edge"]]
    a_max_hws = [0.058, 0.058, 0.052, 0.056]

    purple_tops_a = []
    for gx in (1, 2, 3):
        for j, spec in enumerate(data_a[gx]):
            mean_v, lo_c, hi_c, lo_e, hi_e, psh, tf, bws = spec
            yg, dens = _build_kde_violin(rng, mean_v, lo_c, hi_c, lo_e, hi_e,
                                         peak_shift=psh, tail_frac=tf, bw_scale=bws)
            xp = gx + offsets[j]
            _draw_violin(ax_a, xp, yg, dens, a_max_hws[j], mean_v, lo_c, hi_c, lo_e, hi_e,
                         a_fills[j], a_edges[j], fill_alpha=0.52, cap_hw=0.056)
            if j == 3:
                purple_tops_a.append((xp, hi_e))

    ax_a.set_xlim(0.42, 3.58)
    ax_a.set_ylim(-29.2, 4.8)
    ax_a.set_xticks([1, 2, 3])
    ax_a.set_xticklabels(["1.5", "2", "3"], fontsize=8.8, color="#1A1A1A")
    ax_a.set_yticks([0, -10, -20])
    ax_a.set_yticklabels(["0", "-10", "-20"], fontsize=8.8, color="#1A1A1A")
    ax_a.set_ylabel("全局指标影响 (%)", fontsize=9.8, color="#1A1A1A", labelpad=6)
    ax_a.set_xlabel("全局温升水平 (°C)", fontsize=9.8, color="#1A1A1A", labelpad=6)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_color("#2A2A2A")
    ax_a.spines["bottom"].set_color("#2A2A2A")
    ax_a.spines["left"].set_linewidth(0.85)
    ax_a.spines["bottom"].set_linewidth(0.85)
    ax_a.tick_params(axis="both", which="major", length=3.5, width=0.8, color="#2A2A2A", pad=4)

    # ------------------------------------------------------------------
    # Panel b: Disaggregation of variability and extremes
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.562, 0.558, 0.428, 0.326])
    fig.text(0.506, 0.896, "b", fontsize=14.5, fontweight="bold", ha="left", va="center", color="#000000")

    ax_b.axhline(0.0, color="#3A3A3A", linestyle=(0, (4, 3)), linewidth=1.0, zorder=1)
    ax_b.axhline(-1.32, color="#BDBDBD", linestyle=(0, (4, 3)), linewidth=0.95, zorder=1)
    ax_b.axhline(-3.15, color="#BDBDBD", linestyle=(0, (4, 3)), linewidth=0.95, zorder=1)

    # Vertical thin connector line pointing from -1.32 reference line up to label A
    ax_b.plot([1.45, 1.45], [-1.32, 2.58], color="#BDBDBD", linewidth=0.95, zorder=1)
    ax_b.text(1.45, 2.75, "全局收缩参考线 A\n（系统波动事件）",
              ha="center", va="bottom", fontsize=7.9, color="#737373", linespacing=1.22, zorder=2)
    ax_b.text(1.45, -3.35, "全局收缩参考线 B\n（极端外部冲击）",
              ha="center", va="top", fontsize=7.9, color="#737373", linespacing=1.22, zorder=2)

    data_b = {
        1: [
            (0.06, -0.28, 0.42, -2.35, 2.35, 0.00, 0.24, 0.72),   # Day-to-day temp var
            (-0.02, -0.25, 0.22, -4.10, 2.40, 0.00, 0.26, 0.68),  # Monthly precip dev
            (0.09, -0.25, 0.45, -1.50, 2.10, 0.04, 0.22, 0.78),   # Wet days
            (-0.08, -0.18, 0.05, -1.10, 0.72, 0.00, 0.22, 0.72),  # Extreme precip
        ],
        2: [
            (0.10, -0.25, 0.48, -2.85, 3.00, 0.00, 0.25, 0.72),
            (-0.06, -0.35, 0.22, -3.30, 3.40, 0.00, 0.26, 0.68),
            (0.12, -0.28, 0.55, -1.85, 2.45, 0.06, 0.22, 0.80),
            (-0.14, -0.28, 0.02, -1.40, 0.80, 0.00, 0.22, 0.72),
        ],
        3: [
            (0.11, -0.42, 0.62, -3.30, 2.30, 0.00, 0.25, 0.74),
            (-0.22, -0.58, 0.16, -4.55, 4.45, 0.00, 0.27, 0.66),
            (0.26, -0.18, 0.72, -1.95, 2.95, 0.12, 0.24, 0.80),
            (-0.23, -0.42, -0.05, -1.65, 1.00, 0.00, 0.22, 0.74),
        ],
    }

    b_tops = []
    for gx in (1, 2, 3):
        for j, spec in enumerate(data_b[gx]):
            mean_v, lo_c, hi_c, lo_e, hi_e, psh, tf, bws = spec
            yg, dens = _build_kde_violin(rng, mean_v, lo_c, hi_c, lo_e, hi_e,
                                         peak_shift=psh, tail_frac=tf, bw_scale=bws)
            xp = gx + offsets[j]
            _draw_violin(ax_b, xp, yg, dens, 0.058, mean_v, lo_c, hi_c, lo_e, hi_e,
                         pal["b_fills"][j], pal["purple_edge"], fill_alpha=0.58, cap_hw=0.056)
        b_tops.append(gx)

    ax_b.set_xlim(0.42, 3.58)
    ax_b.set_ylim(-4.8, 4.8)
    ax_b.set_xticks([1, 2, 3])
    ax_b.set_xticklabels(["1.5", "2", "3"], fontsize=8.8, color="#1A1A1A")
    ax_b.set_yticks([-2.5, 0, 2.5])
    ax_b.set_yticklabels(["-2.5", "0", "2.5"], fontsize=8.8, color="#1A1A1A")
    ax_b.set_ylabel("全局指标影响 (%)", fontsize=9.8, color="#1A1A1A", labelpad=5)
    ax_b.set_xlabel("全局温升水平 (°C)", fontsize=9.8, color="#1A1A1A", labelpad=6)
    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["left"].set_color("#2A2A2A")
    ax_b.spines["bottom"].set_color("#2A2A2A")
    ax_b.spines["left"].set_linewidth(0.85)
    ax_b.spines["bottom"].set_linewidth(0.85)
    ax_b.tick_params(axis="both", which="major", length=3.5, width=0.8, color="#2A2A2A", pad=4)

    # ------------------------------------------------------------------
    # Dashed connecting bracket from panel a purple violins to panel b
    # ------------------------------------------------------------------
    fig.canvas.draw()
    inv_fig = fig.transFigure.inverted()

    y_bridge = 0.896
    x_a_pts = []
    for xp, hi_e in purple_tops_a:
        fx, fy = inv_fig.transform(ax_a.transData.transform((xp, hi_e)))
        x_a_pts.append(fx)
        fig.add_artist(plt.Line2D(
            [fx, fx], [min(fy + 0.008, y_bridge - 0.004), y_bridge],
            transform=fig.transFigure, color="#C8C8C8", linestyle=(0, (3.2, 2.6)), linewidth=1.0, zorder=2,
        ))

    x_b_pts = []
    for gx in b_tops:
        fx, _ = inv_fig.transform(ax_b.transData.transform((gx, 4.8)))
        x_b_pts.append(fx)
        fig.add_artist(plt.Line2D(
            [fx, fx], [0.876, y_bridge],
            transform=fig.transFigure, color="#C8C8C8", linestyle=(0, (3.2, 2.6)), linewidth=1.0, zorder=2,
        ))

    # Horizontal spanning dashed line
    fig.add_artist(plt.Line2D(
        [x_a_pts[0], x_b_pts[-1]], [y_bridge, y_bridge],
        transform=fig.transFigure, color="#C8C8C8", linestyle=(0, (3.2, 2.6)), linewidth=1.0, zorder=2,
    ))

    # Label centered above panel b's bracket span (two-color text, no unsupported font weight)
    mid_b = 0.5 * (x_b_pts[0] + x_b_pts[-1])
    fig.text(mid_b - 0.016, 0.916, "变率与极值", transform=fig.transFigure,
             ha="right", va="center", fontsize=9.8, fontweight="normal", color=pal["purple_edge"])
    fig.text(mid_b - 0.012, 0.916, "的指标细分拆解", transform=fig.transFigure,
             ha="left", va="center", fontsize=9.8, color="#7A7A7A")

    # ------------------------------------------------------------------
    # Legends for panels c and d
    # ------------------------------------------------------------------
    y_cd_leg = 0.440
    _draw_bar_legend_item(fig, 0.106, y_cd_leg, pal["coral_bar"], "响应函数\n不确定性")
    _draw_bar_legend_item(fig, 0.236, y_cd_leg, pal["blue_bar"], "内部\n变率")
    _draw_bar_legend_item(fig, 0.348, y_cd_leg, pal["gold_bar"], "模型结构\n不确定性")

    _draw_bar_legend_item(fig, 0.612, y_cd_leg, pal["coral_bar"], "响应函数\n不确定性")
    _draw_bar_legend_item(fig, 0.742, y_cd_leg, pal["blue_bar"], "内部\n变率")
    _draw_bar_legend_item(fig, 0.854, y_cd_leg, pal["gold_bar"], "模型结构\n不确定性")

    # ------------------------------------------------------------------
    # Helper to draw 4-facet stacked variance decomposition panel
    # ------------------------------------------------------------------
    def draw_variance_panel(x_start, total_w, panel_label, facets_data):
        fig.text(x_start - 0.050, 0.398, panel_label, fontsize=14.5, fontweight="bold",
                 ha="left", va="center", color="#000000")

        y_bot = 0.072
        h_bars = 0.270
        h_strip = 0.052
        gap = 0.011
        fw = (total_w - 3 * gap) / 4.0

        for idx, (title_text, rows, labels) in enumerate(facets_data):
            fx0 = x_start + idx * (fw + gap)
            ax = fig.add_axes([fx0, y_bot, fw, h_bars])

            # Facet title strip box directly above bars axis
            strip = mpatches.Rectangle(
                (fx0, y_bot + h_bars + 0.002), fw, h_strip,
                transform=fig.transFigure, facecolor="#FFFFFF", edgecolor="#222222",
                linewidth=0.78, zorder=5,
            )
            fig.add_artist(strip)
            fig.text(
                fx0 + fw / 2, y_bot + h_bars + 0.002 + h_strip / 2, title_text,
                transform=fig.transFigure, ha="center", va="center",
                fontsize=8.3, color="#1A1A1A", linespacing=1.18, zorder=6,
            )

            xs = np.array([0, 1, 2], dtype=float)
            bar_w = 0.84
            seg_cols = [pal["gold_bar"], pal["blue_bar"], pal["coral_bar"]]
            box_cols = [pal["gold_box"], pal["blue_box"], pal["coral_box"]]

            for bi in range(3):
                vals = np.array(rows[bi], dtype=float)
                lbls = labels[bi]
                # Normalize slightly so all stacks cleanly reach 100
                heights = vals * (100.0 / vals.sum())
                bottom = 0.0
                for si in range(3):
                    h = heights[si]
                    ax.bar(xs[bi], h, width=bar_w, bottom=bottom,
                           color=seg_cols[si], edgecolor="none", zorder=2)

                    cy = bottom + h * 0.5
                    # Keep tiny top-segment boxed labels cleanly centered near y=99..101 without clipping
                    if si == 2 and h < 10.5:
                        cy = 99.6
                    elif si == 0 and h < 8.5:
                        cy = max(cy, 4.4)
                    elif si == 1 and h < 14.0:
                        cy = bottom + h * 0.5

                    fs_lbl = 6.5 if len(lbls[si]) >= 5 else 7.5
                    ax.text(
                        xs[bi], cy, lbls[si],
                        ha="center", va="center", fontsize=fs_lbl, color="#0E0E0E",
                        bbox=dict(
                            boxstyle="square,pad=0.16",
                            facecolor=box_cols[si],
                            edgecolor="#1A1A1A",
                            linewidth=0.72,
                        ),
                        zorder=4, clip_on=False,
                    )
                    bottom += h

            ax.set_xlim(-0.56, 2.56)
            ax.set_ylim(-3.8, 106.5)
            ax.set_xticks([0, 1, 2])
            ax.set_xticklabels(["1.5", "2", "3"], fontsize=8.6, color="#1A1A1A")
            ax.spines["top"].set_visible(False)
            ax.spines["right"].set_visible(False)
            ax.spines["bottom"].set_color("#2A2A2A")
            ax.spines["bottom"].set_linewidth(0.85)
            ax.tick_params(axis="x", which="major", length=3.5, width=0.8, color="#2A2A2A", pad=4)

            if idx == 0:
                ax.set_yticks([0, 25, 50, 75, 100])
                ax.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=8.6, color="#1A1A1A")
                ax.set_ylabel("方差占比 (%)", fontsize=9.8, color="#1A1A1A", labelpad=5)
                ax.spines["left"].set_color("#2A2A2A")
                ax.spines["left"].set_linewidth(0.85)
                ax.tick_params(axis="y", which="major", length=3.5, width=0.8, color="#2A2A2A", pad=4)
            else:
                ax.set_yticks([])
                ax.spines["left"].set_visible(False)

        # Shared X-axis label centered across the 4 facets
        fig.text(x_start + total_w / 2, 0.024, "全局温升水平 (°C)",
                 transform=fig.transFigure, ha="center", va="center", fontsize=9.8, color="#1A1A1A")

    # Exact percentages transcribed 1:1 from reference figure
    facets_c = [
        ("全部指标",
         [[9, 41, 50], [6, 23, 71], [4, 14, 82]],
         [["9%", "41%", "50%"], ["6%", "23%", "71%"], ["4%", "14%", "82%"]]),
        ("年均温度",
         [[7, 40, 53], [5, 22, 73], [4, 12, 84]],
         [["7%", "40%", "53%"], ["5%", "22%", "73%"], ["4%", "12%", "84%"]]),
        ("年均降水",
         [[13, 83, 4], [22, 69, 9], [25, 56, 19]],
         [["13%", "83%", "4%"], ["22%", "69%", "9%"], ["25%", "56%", "19%"]]),
        ("变率与极值",
         [[12, 86, 2], [7, 88, 4], [16, 72, 12]],
         [["12%", "86%", "2%"], ["7%", "88%", "4%"], ["16%", "72%", "12%"]]),
    ]
    facets_d = [
        ("逐日\n温度变率",
         [[20, 80, 0.44], [25, 75, 1], [48, 51, 1]],
         [["20%", "80%", "0.44%"], ["25%", "75%", "1%"], ["48%", "51%", "1%"]]),
        ("月度\n降水偏差",
         [[11, 82, 7], [13, 71, 16], [9, 63, 28]],
         [["11%", "82%", "7%"], ["13%", "71%", "16%"], ["9%", "63%", "28%"]]),
        ("湿润\n日数",
         [[14, 86, 1], [30, 69, 1], [46, 49, 5]],
         [["14%", "86%", "1%"], ["30%", "69%", "1%"], ["46%", "49%", "5%"]]),
        ("极端\n降水",
         [[7, 87, 6], [15, 70, 14], [23, 47, 31]],
         [["7%", "87%", "6%"], ["15%", "70%", "14%"], ["23%", "47%", "31%"]]),
    ]

    draw_variance_panel(0.058, 0.432, "c", facets_c)
    draw_variance_panel(0.562, 0.428, "d", facets_d)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
