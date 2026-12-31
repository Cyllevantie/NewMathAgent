import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle, Wedge
import numpy as np
from scipy.stats import gaussian_kde

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

_PAL_ENV = os.environ.get("NMA_FIG_PALETTE", "").strip()
_CUS_ENV = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
_CMAP_ENV = os.environ.get("NMA_FIG_CMAP", "").strip()
IS_RECOLOR = bool(_PAL_ENV or _CUS_ENV or _CMAP_ENV)


def _resolve_theme_colors(n=6):
    if _PAL_ENV or _CUS_ENV:
        raw = list(get_palette("auto"))
        if len(raw) == 0:
            raw = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
        return [raw[i % len(raw)] for i in range(n)]
    if _CMAP_ENV:
        cmap = plt.get_cmap(_CMAP_ENV)
        return [cmap(v) for v in np.linspace(0.15, 0.88, n)]
    return None


THEME = _resolve_theme_colors(6)


def _c_pair_violin():
    if IS_RECOLOR:
        return [THEME[0], THEME[1]]
    return ["#8FD7F7", "#62A3CD"]


def _c_coat_violins():
    if IS_RECOLOR:
        return [THEME[0], THEME[2], THEME[3], THEME[4]]
    return ["#D62B28", "#232323", "#F4B400", "#8C3D00"]


def _c_scatter_pair():
    if IS_RECOLOR:
        return [THEME[0], THEME[1]]
    return ["#4F96C8", "#24618D"]


def _c_bar_trio():
    if IS_RECOLOR:
        return [THEME[2], THEME[1], THEME[0]]
    return ["#FFFFFF", "#707070", "#0E0E0E"]


def _c_errbar(idx=0):
    if IS_RECOLOR:
        return THEME[idx % len(THEME)]
    return "#111111"


def _clean_axes(ax, left=True, bottom=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(1.15)
        ax.spines[sp].set_color("#181818")
    ax.tick_params(axis="both", which="major", direction="out", length=3.2, width=1.05, colors="#181818", labelsize=7.5)
    ax.set_facecolor("none")


def _draw_unit_badge(ax, kind, pos=(0.86, 0.115), size=0.14):
    """Draw compact neutral geometric system-class emblem in bottom-right of Panel A axes."""
    cx, cy = pos
    # Convert aspect ratio so the badge is visually circular on screen
    pos_box = ax.get_position()
    fig = ax.figure
    fw, fh = fig.get_size_inches()
    ax_w = pos_box.width * fw
    ax_h = pos_box.height * fh
    rx = size * 0.5
    ry = rx * (ax_w / max(ax_h, 1e-6))

    bg_map = {
        "A1": "#2C3034",
        "A2": "#2C3034",
        "B": "#DFC495",
        "C": "#2B2D30",
        "D": "#C8BFA8",
    }
    ring_map = {
        "A1": "#7A8289",
        "A2": "#7A8289",
        "B": "#A8844A",
        "C": "#6A7076",
        "D": "#6E6655",
    }
    accent = _c_errbar({"A1": 0, "A2": 1, "B": 2, "C": 3, "D": 4}[kind]) if IS_RECOLOR else ring_map[kind]
    bg = bg_map[kind] if not IS_RECOLOR else matplotlib.colors.to_rgba(accent, alpha=0.22)

    # Outer soft circular plate
    plate = mpatches.Ellipse(
        (cx, cy), width=2.0 * rx, height=2.0 * ry,
        facecolor=bg, edgecolor=accent, linewidth=0.95,
        transform=ax.transAxes, zorder=4, clip_on=False,
    )
    ax.add_patch(plate)

    # Distinct inner minimalist geometric mark for each model class
    if kind in ("A1", "A2"):
        # Concentric module node + diagonal twin bars
        inner = mpatches.Ellipse(
            (cx, cy), width=1.18 * rx, height=1.18 * ry,
            facecolor="#D8DCDF" if not IS_RECOLOR else accent,
            edgecolor="none", transform=ax.transAxes, zorder=5,
        )
        core = mpatches.Ellipse(
            (cx, cy), width=0.52 * rx, height=0.52 * ry,
            facecolor="#2C3034" if not IS_RECOLOR else "#FFFFFF",
            edgecolor="none", transform=ax.transAxes, zorder=6,
        )
        ax.add_patch(inner)
        ax.add_patch(core)
        if kind == "A2":
            # Tiny outer tick indicator to distinguish validation set
            dot = mpatches.Ellipse(
                (cx + 0.56 * rx, cy + 0.56 * ry), width=0.40 * rx, height=0.40 * ry,
                facecolor="#7BB7D6" if not IS_RECOLOR else THEME[0],
                edgecolor="#FFFFFF", linewidth=0.5, transform=ax.transAxes, zorder=7,
            )
            ax.add_patch(dot)
    elif kind == "B":
        # Diamond core
        pts = [
            (cx, cy + 0.65 * ry),
            (cx + 0.62 * rx, cy),
            (cx, cy - 0.65 * ry),
            (cx - 0.62 * rx, cy),
        ]
        poly = Polygon(
            pts, closed=True,
            facecolor="#9A7138" if not IS_RECOLOR else accent,
            edgecolor="#FFFFFF", linewidth=0.55,
            transform=ax.transAxes, zorder=5,
        )
        ax.add_patch(poly)
    elif kind == "C":
        # Rounded square chip
        box = FancyBboxPatch(
            (cx - 0.44 * rx, cy - 0.44 * ry), 0.88 * rx, 0.88 * ry,
            boxstyle="round,pad=0.0,rounding_size=0.012",
            facecolor="#E6A13C" if not IS_RECOLOR else accent,
            edgecolor="#FFFFFF", linewidth=0.5,
            transform=ax.transAxes, zorder=5,
        )
        ax.add_patch(box)
        core = mpatches.Ellipse(
            (cx, cy), width=0.34 * rx, height=0.34 * ry,
            facecolor="#2B2D30", edgecolor="none",
            transform=ax.transAxes, zorder=6,
        )
        ax.add_patch(core)
    else:
        # Three stacked horizontal bars (compact class D)
        for dy, w_f in [(0.34, 0.85), (0.0, 1.05), (-0.34, 0.68)]:
            r = Rectangle(
                (cx - 0.5 * w_f * rx, cy + (dy - 0.11) * ry),
                w_f * rx, 0.22 * ry,
                facecolor="#3A3832" if not IS_RECOLOR else accent,
                edgecolor="none", transform=ax.transAxes, zorder=5,
            )
            ax.add_patch(r)


def _draw_violin_with_box(ax, data, pos, width, facecolor, edgecolor, box_face=None, lw=1.15):
    arr = np.asarray(data, dtype=float)
    dmin, dmax = arr.min(), arr.max()
    ys = np.linspace(dmin, dmax, 240)
    kde = gaussian_kde(arr)
    dens = kde(ys)
    # Smooth taper at ends so violin tips are crisp like ggplot2
    dens = dens / max(dens.max(), 1e-12) * (width * 0.5)

    xs_left = pos - dens
    xs_right = pos + dens
    ax.fill_betweenx(ys, xs_left, xs_right, facecolor=facecolor, edgecolor=edgecolor, linewidth=lw, zorder=2)

    q1, med, q3 = np.percentile(arr, [25, 50, 75])
    iqr = q3 - q1
    wlo = arr[arr >= q1 - 1.5 * iqr].min()
    whi = arr[arr <= q3 + 1.5 * iqr].max()

    box_w = min(width * 0.30, 0.28)
    # Whiskers
    ax.plot([pos, pos], [wlo, q1], color="#1A1A1A", linewidth=0.95, zorder=3)
    ax.plot([pos, pos], [q3, whi], color="#1A1A1A", linewidth=0.95, zorder=3)
    # IQR box
    bf = facecolor if box_face is None else box_face
    rect = Rectangle(
        (pos - box_w * 0.5, q1), box_w, q3 - q1,
        facecolor=bf, edgecolor="#1A1A1A", linewidth=0.95, zorder=4,
    )
    ax.add_patch(rect)
    # Median line
    ax.plot([pos - box_w * 0.5, pos + box_w * 0.5], [med, med], color="#1A1A1A", linewidth=1.35, zorder=5)


def _add_bracket(ax, x1, x2, y, h, text, fontsize=7.5):
    ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color="#1A1A1A", linewidth=0.9, clip_on=False)
    ax.text(0.5 * (x1 + x2), y + 0.08, text, ha="center", va="bottom", fontsize=fontsize, color="#1A1A1A", fontweight="bold")


def _synthesize_violin_samples(rng):
    # Panel B: Guide dog vs Pet (left vs right)
    # Left (导向型): wide belly around 7.5-9.2, tail up to 14.1, bottom ~4.9
    g_core = rng.normal(8.25, 1.55, 220)
    g_hi = rng.normal(11.1, 1.25, 48)
    guide = np.concatenate([g_core, g_hi])
    guide = np.clip(guide, 4.9, 14.1)

    # Right (常规型): wide belly around 5.3-6.4, long narrow upper tail to 14.6, bottom ~2.9
    p_core = rng.normal(5.75, 1.05, 360)
    p_mid = rng.normal(7.5, 1.15, 95)
    p_tail = rng.uniform(9.0, 14.6, 28)
    pet = np.concatenate([p_core, p_mid, p_tail])
    pet = np.clip(pet, 2.9, 14.6)

    # Panel C: Coat categories (Red, Black, Yellow, Chocolate)
    red = rng.uniform(4.15, 6.58, 120)
    red = 0.6 * red + 0.4 * np.clip(rng.normal(5.35, 0.72, 120), 4.15, 6.58)

    b_core = rng.normal(5.95, 1.35, 260)
    b_lo = rng.normal(4.0, 0.55, 40)
    b_hi = rng.normal(8.9, 1.85, 55)
    b_tail = rng.uniform(11.2, 14.55, 10)
    black = np.clip(np.concatenate([b_core, b_lo, b_hi, b_tail]), 2.85, 14.6)

    y_core = rng.normal(5.85, 0.95, 280)
    y_hi = rng.normal(8.2, 1.65, 70)
    y_tail = rng.uniform(10.8, 14.2, 12)
    yellow = np.clip(np.concatenate([y_core, y_hi, y_tail]), 3.55, 14.25)

    c_core = rng.normal(6.95, 1.25, 240)
    c_hi = rng.normal(9.4, 1.45, 55)
    c_lo = rng.normal(4.7, 0.58, 30)
    choc = np.clip(np.concatenate([c_core, c_hi, c_lo]), 3.4, 12.5)

    return guide, pet, [red, black, yellow, choc]


def _synthesize_scatter(rng, n, x_low, x_high, slope, intercept, noise_sd, y_min, y_max, mode="low"):
    if mode == "low":
        # Denser at x in [60, 92] with realistic banded discrete response levels
        x1 = rng.uniform(54, 92, int(n * 0.72))
        x2 = rng.uniform(35, 97, n - int(n * 0.72))
        x = np.concatenate([x1, x2])
    else:
        x1 = rng.uniform(58, 92, int(n * 0.68))
        x2 = rng.uniform(39, 97, n - int(n * 0.68))
        x = np.concatenate([x1, x2])
    # Slightly clustered discrete horizontal bands around 0.5 steps like scored index
    base_y = intercept + slope * x + rng.normal(0, noise_sd, n)
    banded = np.round(base_y * 2.0) / 2.0
    y = 0.45 * banded + 0.55 * base_y
    # Add realistic upper outliers matching reference
    if mode == "low":
        y[:4] = np.array([7.65, 7.22, 6.85, 6.55])
        x[:4] = np.array([50.0, 56.0, 44.0, 62.0])
    else:
        y[:6] = np.array([8.05, 8.05, 8.02, 7.90, 7.82, 7.95])
        x[:6] = np.array([58.0, 61.0, 86.0, 92.0, 48.0, 52.0])
    y = np.clip(y, y_min, y_max)
    # Match exact reported regression slope while keeping organic scatter variation
    b1_cur, b0_cur = np.polyfit(x, y, 1)
    y = y + (slope - b1_cur) * (x - x.mean())
    y = np.clip(y, y_min, y_max)
    return x, y


def main():
    rng = np.random.default_rng(20250401)
    fig = plt.figure(figsize=(8.0, 10.26), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A — 2 x 5 grid of quintile error-bar plots
    # =========================================================================
    col_titles = [
        "模型组A\n（探索集）",
        "模型组A\n（验证集）",
        "模型组B",
        "模型组C",
        "模型组D",
    ]
    badge_kinds = ["A1", "A2", "B", "C", "D"]
    xs_q = np.array([1, 2, 3, 4, 5])

    # Row 1: 残差指标Ⅰ / 指标Ⅰ
    r1_stats = [
        (r"$p < 2\mathrm{e}{-16}$****, $\beta$ = 0.64", "n = 201"),
        (r"$p = 2.65\mathrm{e}{-05}$****, $\beta$ = 0.16", "n = 323"),
        (r"$p = 0.0078$**, $\beta$ = 0.041", "n = 1765"),
        (r"$p = 0.47$, $\beta$ = 0.029", "n = 198"),
        (r"$p = 0.31$, $\beta = -0.066$", "n = 139"),
    ]
    r1_y = [
        [4.52, 5.04, 5.42, 6.04, 7.22],
        [5.12, 5.30, 5.42, 5.51, 5.82],
        [5.53, 5.66, 5.67, 5.69, 5.74],
        [4.95, 5.03, 5.20, 5.10, 5.04],
        [6.75, 6.66, 6.58, 6.52, 6.51],
    ]
    r1_e = [
        [0.20, 0.24, 0.26, 0.29, 0.34],
        [0.22, 0.21, 0.30, 0.25, 0.22],
        [0.10, 0.09, 0.09, 0.09, 0.10],
        [0.26, 0.30, 0.24, 0.25, 0.27],
        [0.42, 0.38, 0.39, 0.38, 0.50],
    ]

    # Row 2: 残差负荷量 / 负荷量
    r2_stats = [
        (r"$p < 2\mathrm{e}{-16}$****, $\beta$ = 2.89", "n = 196"),
        (r"$p = 1.3\mathrm{e}{-07}$****, $\beta$ = 1.02", "n = 315"),
        (r"$p = 0.0036$**, $\beta$ = 0.57", "n = 2191"),
        (r"$p = 0.60$, $\beta$ = 0.093", "n = 342"),
        (r"$\beta$ = 0.15, $p = 0.051$", "n = 143"),
    ]
    r2_y = [
        [27.0, 30.2, 31.6, 34.8, 39.3],
        [27.5, 30.1, 30.9, 32.0, 31.6],
        [30.8, 31.0, 31.3, 31.2, 31.4],
        [31.2, 30.9, 32.0, 31.6, 31.3],
        [8.02, 8.48, 8.53, 8.52, 8.83],
    ]
    r2_e = [
        [1.00, 1.20, 1.50, 1.80, 2.40],
        [0.95, 1.20, 1.40, 1.30, 1.00],
        [0.50, 0.55, 0.55, 0.50, 0.55],
        [1.30, 1.20, 1.00, 1.20, 1.10],
        [0.48, 0.44, 0.50, 0.62, 0.55],
    ]

    # Exact manual coordinates for Panel A (left, bottom, width, height)
    col_lefts = [0.068, 0.238, 0.408, 0.578, 0.798]
    col_w = 0.154
    row1_b, row1_h = 0.742, 0.186
    row2_b, row2_h = 0.525, 0.186

    for j in range(5):
        # Row 1
        ax1 = fig.add_axes([col_lefts[j], row1_b, col_w, row1_h])
        _clean_axes(ax1, left=True, bottom=False)
        ec = _c_errbar(j)
        ax1.errorbar(
            xs_q, r1_y[j], yerr=r1_e[j],
            fmt="o", color=ec, ecolor=ec,
            markersize=4.4, elinewidth=1.8, capsize=3.3, capthick=1.7,
            zorder=3,
        )
        ax1.set_xlim(0.45, 5.65)
        ax1.set_xticks([])
        if j < 4:
            ax1.set_ylim(3.85, 8.05)
            ax1.set_yticks([4, 5, 6, 7])
            if j == 0:
                ax1.set_ylabel("残差指标Ⅰ", fontsize=8.8, fontweight="bold", labelpad=4)
            else:
                ax1.set_yticklabels([])
        else:
            ax1.set_ylim(3.85, 8.05)
            ax1.set_yticks([4, 5, 6, 7])
            ax1.set_ylabel("指标Ⅰ", fontsize=8.8, fontweight="bold", labelpad=3)

        # Column title centered nicely above row 1
        ax1.set_title(col_titles[j], fontsize=9.0, fontweight="bold", pad=10, linespacing=1.22, color="#111111")
        st_line, n_line = r1_stats[j]
        ax1.text(0.04, 0.985, st_line, transform=ax1.transAxes, ha="left", va="top", fontsize=6.1, color="#111111")
        ax1.text(0.04, 0.905, n_line, transform=ax1.transAxes, ha="left", va="top", fontsize=6.1, color="#111111")
        _draw_unit_badge(ax1, badge_kinds[j], pos=(0.87, 0.105), size=0.17)

        # Row 2
        ax2 = fig.add_axes([col_lefts[j], row2_b, col_w, row2_h])
        _clean_axes(ax2, left=True, bottom=True)
        ax2.errorbar(
            xs_q, r2_y[j], yerr=r2_e[j],
            fmt="o", color=ec, ecolor=ec,
            markersize=4.4, elinewidth=1.8, capsize=3.3, capthick=1.7,
            zorder=3,
        )
        ax2.set_xlim(0.45, 5.65)
        ax2.set_xticks([1, 2, 3, 4, 5])
        ax2.set_xticklabels(["1", "2", "3", "4", "5"], fontsize=7.8)
        if j < 4:
            ax2.set_ylim(25.2, 46.2)
            ax2.set_yticks([30, 35, 40, 45])
            if j == 0:
                ax2.set_ylabel("残差负荷量 (kg)", fontsize=8.8, fontweight="bold", labelpad=4)
            else:
                ax2.set_yticklabels([])
        else:
            ax2.set_ylim(7.35, 12.45)
            ax2.set_yticks([8, 10, 12])
        st_line2, n_line2 = r2_stats[j]
        ax2.text(0.04, 0.975, st_line2, transform=ax2.transAxes, ha="left", va="top", fontsize=6.1, color="#111111")
        ax2.text(0.04, 0.895, n_line2, transform=ax2.transAxes, ha="left", va="top", fontsize=6.1, color="#111111")
        _draw_unit_badge(ax2, badge_kinds[j], pos=(0.87, 0.105), size=0.17)

    # Panel A label & shared x-axis title
    fig.text(0.015, 0.972, "A", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.51, 0.493, "综合评分五分位", fontsize=8.9, fontweight="bold", ha="center", va="center", color="#111111")

    # Divider line 1
    line1 = plt.Line2D([0.025, 0.968], [0.470, 0.470], color="#8E8E8E", linewidth=0.95, transform=fig.transFigure)
    fig.add_artist(line1)

    # =========================================================================
    # PANELS B, C, D — Middle band
    # =========================================================================
    guide_s, pet_s, coat_list = _synthesize_violin_samples(rng)

    # Panel B
    axB = fig.add_axes([0.088, 0.305, 0.242, 0.132])
    _clean_axes(axB)
    bc = _c_pair_violin()
    _draw_violin_with_box(axB, guide_s, pos=1.0, width=0.88, facecolor=bc[0], edgecolor="#1A1A1A", lw=1.05)
    _draw_violin_with_box(axB, pet_s, pos=2.0, width=0.88, facecolor=bc[1], edgecolor="#1A1A1A", lw=1.05)
    axB.set_xlim(0.45, 2.55)
    axB.set_ylim(2.2, 17.4)
    axB.set_yticks([4, 8, 12, 16])
    axB.set_xticks([1.0, 2.0])
    axB.set_xticklabels(["导向型", "常规型"], fontsize=8.0)
    axB.set_ylabel("综合评分", fontsize=8.6, fontweight="bold", labelpad=4)
    axB.set_xlabel("系统类型", fontsize=8.6, fontweight="bold", labelpad=3)
    axB.text(0.99, 0.965, r"$p = 2.098\mathrm{e}{-12}$****", transform=axB.transAxes, ha="right", va="top", fontsize=6.8, color="#111111")
    fig.text(0.015, 0.455, "B", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    # Panel C
    axC = fig.add_axes([0.402, 0.305, 0.238, 0.132])
    _clean_axes(axC)
    cc = _c_coat_violins()
    coat_labels = ["红系", "黑系", "黄系", "棕系"]
    for idx, (arr, col) in enumerate(zip(coat_list, cc), start=1):
        fill_col = "#FFFFFF" if not IS_RECOLOR else matplotlib.colors.to_rgba(col, alpha=0.22)
        _draw_violin_with_box(axC, arr, pos=float(idx), width=0.82, facecolor=fill_col, edgecolor=col, box_face="#FFFFFF", lw=1.25)
    axC.set_xlim(0.42, 4.58)
    axC.set_ylim(0.0, 22.8)
    axC.set_yticks([0, 5, 10, 15, 20])
    axC.set_xticks([1, 2, 3, 4])
    axC.set_xticklabels(coat_labels, fontsize=7.8)
    axC.set_ylabel("综合评分", fontsize=8.6, fontweight="bold", labelpad=4)
    axC.set_xlabel("特征类别", fontsize=8.6, fontweight="bold", labelpad=3)
    axC.text(0.03, 0.98, r"$p = 0.00077$***", transform=axC.transAxes, ha="left", va="top", fontsize=6.8, color="#111111")
    _add_bracket(axC, 1.0, 4.0, 18.5, 0.55, "**", fontsize=7.0)
    _add_bracket(axC, 2.0, 4.0, 16.7, 0.55, "****", fontsize=7.0)
    _add_bracket(axC, 3.0, 4.0, 14.9, 0.55, "**", fontsize=7.0)
    fig.text(0.348, 0.455, "C", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    # Panel D
    axD = fig.add_axes([0.715, 0.305, 0.252, 0.132])
    _clean_axes(axD)
    d_y = np.array([65.5, 66.2, 70.7, 70.1, 73.0])
    d_e = np.array([4.6, 4.9, 4.6, 4.9, 7.1])
    dc = _c_errbar(3)
    axD.errorbar(
        xs_q, d_y, yerr=d_e,
        fmt="o", color=dc, ecolor=dc,
        markersize=4.8, elinewidth=1.85, capsize=6.2, capthick=1.8,
        zorder=3,
    )
    axD.set_xlim(0.45, 5.55)
    axD.set_ylim(59.5, 83.2)
    axD.set_yticks([60, 65, 70, 75, 80])
    axD.set_xticks([1, 2, 3, 4, 5])
    axD.set_xticklabels(["1", "2", "3", "4", "5"], fontsize=7.8)
    axD.set_ylabel("残差驱动强度", fontsize=8.6, fontweight="bold", labelpad=4)
    axD.set_xlabel("综合评分五分位", fontsize=8.6, fontweight="bold", labelpad=3)
    axD.text(0.05, 0.965, r"$p = 0.03$*, $\beta$ = 1.86", transform=axD.transAxes, ha="left", va="top", fontsize=6.8, color="#111111")
    fig.text(0.658, 0.455, "D", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    # Divider line 2
    line2 = plt.Line2D([0.025, 0.968], [0.244, 0.244], color="#8E8E8E", linewidth=0.95, transform=fig.transFigure)
    fig.add_artist(line2)

    # =========================================================================
    # PANEL E — Two faceted scatter + regression + CI ribbon plots
    # =========================================================================
    sc_cols = _c_scatter_pair()
    e_specs = [
        {
            "left": 0.068,
            "title": "低风险评分",
            "stat": r"$p = 0.14$, $\beta = -0.0069$",
            "n": 152, "slope": -0.0072, "intercept": 5.58, "sd": 0.72,
            "mode": "low", "color": sc_cols[0], "show_y": True,
        },
        {
            "left": 0.256,
            "title": "高风险评分",
            "stat": r"$p = 0.0077$**, $\beta = -0.020$",
            "n": 112, "slope": -0.0208, "intercept": 7.22, "sd": 0.92,
            "mode": "high", "color": sc_cols[1], "show_y": False,
        },
    ]
    e_bottom, e_h, e_w = 0.058, 0.142, 0.172
    for sp in e_specs:
        axE = fig.add_axes([sp["left"], e_bottom, e_w, e_h])
        _clean_axes(axE, left=sp["show_y"], bottom=True)
        sx, sy = _synthesize_scatter(
            rng, sp["n"], 35, 97, sp["slope"], sp["intercept"], sp["sd"], 3.35, 8.20, mode=sp["mode"]
        )
        # Fit OLS line and 95% confidence band
        x_grid = np.linspace(sx.min(), sx.max(), 80)
        b1, b0 = np.polyfit(sx, sy, 1)
        y_fit = b0 + b1 * x_grid
        resid = sy - (b0 + b1 * sx)
        s_err = np.sqrt(np.sum(resid ** 2) / (len(sx) - 2))
        x_mean = sx.mean()
        sxx = np.sum((sx - x_mean) ** 2)
        se_line = s_err * np.sqrt(1.0 / len(sx) + (x_grid - x_mean) ** 2 / sxx)
        ci = 1.96 * se_line

        ribbon_col = "#B8B8B8" if not IS_RECOLOR else matplotlib.colors.to_rgba(sp["color"], alpha=0.28)
        axE.fill_between(x_grid, y_fit - ci, y_fit + ci, facecolor=ribbon_col, edgecolor="none", alpha=0.62 if not IS_RECOLOR else 0.35, zorder=2)
        axE.scatter(sx, sy, s=7.5, color=sp["color"], alpha=0.86, edgecolors="none", zorder=3)
        axE.plot(x_grid, y_fit, color=sp["color"], linewidth=2.0, zorder=4)

        axE.set_xlim(32, 102)
        axE.set_xticks([40, 60, 80, 100])
        axE.set_ylim(2.9, 9.05)
        axE.set_yticks([4, 6, 8])
        if sp["show_y"]:
            axE.set_ylabel("残差指标Ⅰ", fontsize=8.6, fontweight="bold", labelpad=4)
        else:
            axE.set_yticks([])

        axE.text(0.5, 0.97, sp["stat"], transform=axE.transAxes, ha="center", va="top", fontsize=6.4, color="#111111")

        # Facet header box (matching Science ggplot2 strip style)
        hdr = Rectangle(
            (sp["left"], e_bottom + e_h + 0.004), e_w, 0.028,
            facecolor="#FFFFFF", edgecolor="#181818", linewidth=1.0,
            transform=fig.transFigure, zorder=5,
        )
        fig.add_artist(hdr)
        fig.text(
            sp["left"] + 0.5 * e_w, e_bottom + e_h + 0.018, sp["title"],
            ha="center", va="center", fontsize=8.0, fontweight="bold", color="#111111", zorder=6,
        )

    fig.text(0.248, 0.018, "管控指数", fontsize=8.6, fontweight="bold", ha="center", va="center", color="#111111")
    fig.text(0.015, 0.232, "E", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    # =========================================================================
    # PANEL F — Three faceted bar charts
    # =========================================================================
    bar_cols = _c_bar_trio()
    f_specs = [
        {"left": 0.506, "title": "正常区间", "vals": [43.8, 38.2, 18.0], "hdr_h": 0.028, "show_y": True},
        {"left": 0.666, "title": "偏高区间", "vals": [23.6, 27.0, 49.4], "hdr_h": 0.028, "show_y": False},
        {"left": 0.826, "title": "显著偏高/\n超限区间", "vals": [0.0, 27.2, 72.8], "hdr_h": 0.044, "show_y": False},
    ]
    f_bottom, f_h, f_w = 0.058, 0.142, 0.148
    bar_x = np.array([0, 1, 2])
    for sp in f_specs:
        axF = fig.add_axes([sp["left"], f_bottom, f_w, f_h])
        _clean_axes(axF, left=sp["show_y"], bottom=True)
        for k, (val, col) in enumerate(zip(sp["vals"], bar_cols)):
            if val > 0:
                axF.bar(
                    bar_x[k], val, width=0.80,
                    color=col, edgecolor="#111111", linewidth=1.35, zorder=3,
                )
        axF.set_xlim(-0.58, 2.58)
        axF.set_ylim(0, 77)
        axF.set_xticks([0, 1, 2])
        axF.set_xticklabels(["低", "中", "高"], fontsize=7.8)
        axF.set_yticks([0, 20, 40, 60])
        if sp["show_y"]:
            axF.set_ylabel("各组占比 (%)", fontsize=8.6, fontweight="bold", labelpad=3)
        else:
            axF.set_yticks([])

        hdr = Rectangle(
            (sp["left"], f_bottom + f_h + 0.004), f_w, sp["hdr_h"],
            facecolor="#FFFFFF", edgecolor="#181818", linewidth=1.0,
            transform=fig.transFigure, zorder=5,
        )
        fig.add_artist(hdr)
        fig.text(
            sp["left"] + 0.5 * f_w, f_bottom + f_h + 0.004 + 0.5 * sp["hdr_h"], sp["title"],
            ha="center", va="center", fontsize=7.9, fontweight="bold", linespacing=1.18, color="#111111", zorder=6,
        )

    fig.text(0.740, 0.018, "综合评分风险分组", fontsize=8.6, fontweight="bold", ha="center", va="center", color="#111111")
    fig.text(0.452, 0.232, "F", fontsize=12.5, fontweight="bold", ha="left", va="top", color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.08)
    plt.close(fig)


if __name__ == "__main__":
    main()
