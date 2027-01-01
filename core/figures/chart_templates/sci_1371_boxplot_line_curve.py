"""d08914: 跨邻域分布箱线与置信带曲线 (Nat Cities 1:1 pure-code replication)."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle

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


def _blend_with_white(color: str, factor: float) -> str:
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    blended = rgb * (1.0 - factor) + np.ones(3) * factor
    return mcolors.to_hex(np.clip(blended, 0.0, 1.0))


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        c_blue = pal[0]
        c_orange = pal[1]
        c_low = pal[2]
        c_high = pal[3]
        return {
            "blue_line": c_blue,
            "sim_dot": c_blue,
            "blue_band": _blend_with_white(c_blue, 0.62),
            "orange_dot": c_orange,
            "orange_line": c_orange,
            "hist_fill": _blend_with_white(c_blue, 0.50),
            "hist_edge": "#262626",
            "inset_high": c_high,
            "inset_low": c_low,
            "ink": "#141414",
        }
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        c_blue = mcolors.to_hex(cm(0.22))
        c_orange = mcolors.to_hex(cm(0.78))
        c_low = mcolors.to_hex(cm(0.35))
        c_high = mcolors.to_hex(cm(0.88))
        return {
            "blue_line": c_blue,
            "sim_dot": c_blue,
            "blue_band": _blend_with_white(c_blue, 0.62),
            "orange_dot": c_orange,
            "orange_line": c_orange,
            "hist_fill": _blend_with_white(c_blue, 0.50),
            "hist_edge": "#262626",
            "inset_high": c_high,
            "inset_low": c_low,
            "ink": "#141414",
        }
    # Original reference palette
    return {
        "blue_line": "#0000FF",
        "sim_dot": "#4F51F8",
        "blue_band": "#CBCBFE",
        "orange_dot": "#FFA117",
        "orange_line": "#F5A825",
        "hist_fill": "#CCCCCB",
        "hist_edge": "#222222",
        "inset_high": "#C93838",
        "inset_low": "#2E8B32",
        "ink": "#111111",
    }


def _draw_rank_size_inset(ax, colors, mode="both", show_labels=True):
    """Log-log rank-size mini plot matching original insets."""
    ranks = np.logspace(0, np.log10(60), 80)
    size_high = 4.6e5 * ranks ** (-1.92)
    size_low = 7.6e4 * ranks ** (-0.45)

    ax.set_facecolor("#FFFFFF")
    if mode in ("both", "low"):
        ax.plot(ranks, size_low, color=colors["inset_low"], lw=1.35, solid_capstyle="round")
    if mode in ("both", "high"):
        ax.plot(ranks, size_high, color=colors["inset_high"], lw=1.35, solid_capstyle="round")

    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.75, 72)
    ax.set_ylim(160, 7.5e5)
    ax.set_xticks([1, 10])
    ax.set_xticklabels([r"$10^0$", r"$10^1$"], fontsize=7.5)
    ax.set_yticks([1e3, 1e4, 1e5])
    ax.set_yticklabels([r"$10^3$", r"$10^4$", r"$10^5$"], fontsize=7.5)
    ax.minorticks_off()
    ax.tick_params(axis="both", which="major", length=2.8, width=0.7, pad=2.0, color="#222222")
    ax.set_xlabel("位次", fontsize=8.5, labelpad=1.5)
    ax.set_ylabel("规模", fontsize=8.5, labelpad=1.5)
    for sp in ax.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#222222")

    if show_labels:
        if mode == "both":
            ax.text(3.1, 2.0e5, r"高 $s$", fontsize=7.6, color="#111111", va="center", ha="left")
            ax.text(14.5, 3.0e4, r"低 $s$", fontsize=7.6, color="#111111", va="bottom", ha="left")
        elif mode == "low":
            ax.text(1.5, 2.2e5, r"低 $s$", fontsize=8.0, color="#111111", va="center", ha="left")
        elif mode == "high":
            ax.text(9.0, 6.2e4, r"高 $s$", fontsize=8.0, color="#111111", va="center", ha="left")


def _draw_house(ax, x, y, w, h, roof_h, flip=False, detail=True):
    """Small gabled ink-line suburban house in 2-point perspective."""
    s = -1.0 if flip else 1.0
    depth_x = s * w * 0.48
    depth_y = h * 0.28

    # Front wall (white)
    front = Polygon(
        [(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
        closed=True,
        facecolor="#FFFFFF",
        edgecolor="#111111",
        linewidth=0.52,
        zorder=4,
    )
    ax.add_patch(front)

    # Side gable wall (light gray/hatched)
    gx_base = x + w if not flip else x
    gx_far = gx_base + depth_x
    side = Polygon(
        [
            (gx_base, y),
            (gx_far, y + depth_y),
            (gx_far, y + h + depth_y),
            ((gx_base + gx_far) * 0.5, y + h + depth_y * 0.5 + roof_h),
            (gx_base, y + h),
        ],
        closed=True,
        facecolor="#E5E5E5",
        edgecolor="#111111",
        linewidth=0.50,
        zorder=3.8,
    )
    ax.add_patch(side)

    # Front roof slope
    ridge_x1 = x + depth_x * 0.5
    ridge_y1 = y + h + depth_y * 0.5 + roof_h
    ridge_x2 = x + w + depth_x * 0.5
    ridge_y2 = y + h + depth_y * 0.5 + roof_h
    roof = Polygon(
        [(x - w * 0.06, y + h), (x + w * 1.06, y + h), (ridge_x2, ridge_y2), (ridge_x1, ridge_y1)],
        closed=True,
        facecolor="#F2F2F2",
        edgecolor="#111111",
        linewidth=0.55,
        zorder=4.2,
    )
    ax.add_patch(roof)

    # Subtle roof line hatching
    if detail and w > 0.045:
        for frac in (0.33, 0.66):
            lx1 = x + (ridge_x1 - x) * frac
            ly1 = y + h + (ridge_y1 - (y + h)) * frac
            lx2 = x + w + (ridge_x2 - (x + w)) * frac
            ly2 = y + h + (ridge_y2 - (y + h)) * frac
            ax.plot([lx1, lx2], [ly1, ly2], color="#555555", lw=0.25, zorder=4.3)
        # Windows and door on front wall
        win_w = w * 0.22
        win_h = h * 0.28
        for wx_f in (0.14, 0.62):
            rect = Rectangle(
                (x + w * wx_f, y + h * 0.52),
                win_w,
                win_h,
                facecolor="#FFFFFF",
                edgecolor="#111111",
                lw=0.38,
                zorder=4.4,
            )
            ax.add_patch(rect)
            ax.plot(
                [x + w * wx_f + win_w * 0.5, x + w * wx_f + win_w * 0.5],
                [y + h * 0.52, y + h * 0.52 + win_h],
                color="#111111",
                lw=0.28,
                zorder=4.5,
            )
        door = Rectangle(
            (x + w * 0.42, y),
            w * 0.16,
            h * 0.44,
            facecolor="#D4D4D4",
            edgecolor="#111111",
            lw=0.38,
            zorder=4.4,
        )
        ax.add_patch(door)
        # Side wall shading lines
        for sf in (0.28, 0.56, 0.80):
            ax.plot(
                [gx_base + depth_x * sf, gx_base + depth_x * sf],
                [y + depth_y * sf, y + h + depth_y * sf],
                color="#666666",
                lw=0.25,
                zorder=3.9,
            )


def _draw_suburban_sketch(ax):
    """Monochrome pen-and-ink illustration of dispersed low-rise neighborhood (Low s)."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_facecolor("#FFFFFF")
    for sp in ax.spines.values():
        sp.set_linewidth(0.65)
        sp.set_color("#333333")

    rng = np.random.default_rng(101)

    # Distant horizon curve & low treeline
    hx = np.linspace(0.0, 1.0, 80)
    hy = 0.67 + 0.03 * np.sin(hx * 2.8 + 0.4) - 0.04 * (hx - 0.35) ** 2
    ax.plot(hx, hy, color="#333333", lw=0.55, zorder=1)
    # Soft rolling hills behind
    ax.plot(hx, hy + 0.045 + 0.018 * np.cos(hx * 4.1), color="#777777", lw=0.38, zorder=0.8)

    # Main curving road (S-bend receding to top-left horizon)
    t = np.linspace(0.0, 1.0, 90)
    cx = 0.54 - 0.46 * (t ** 1.15) + 0.14 * np.sin(t * np.pi * 1.15)
    cy = -0.02 + 0.72 * (t ** 0.88)
    half_w = 0.115 * (1.0 - 0.88 * t) + 0.008

    # Sidewalk / curb outer band
    left_out = np.column_stack([cx - half_w * 1.28, cy])
    right_out = np.column_stack([cx + half_w * 1.28, cy])[::-1]
    ax.add_patch(
        Polygon(
            np.vstack([left_out, right_out]),
            closed=True,
            facecolor="#EFEFEF",
            edgecolor="#222222",
            linewidth=0.50,
            zorder=1.5,
        )
    )
    # Asphalt edge lines
    ax.plot(cx - half_w, cy, color="#111111", lw=0.85, zorder=2.0)
    ax.plot(cx + half_w, cy, color="#111111", lw=0.85, zorder=2.0)
    # Road centerline dashes
    ax.plot(cx, cy, color="#333333", lw=0.55, ls=(0, (4, 4)), zorder=2.1)

    # Secondary cross streets branching right
    for base_t, dx_end, dy_end in [(0.18, 0.55, 0.14), (0.42, 0.62, 0.08), (0.66, 0.55, 0.04)]:
        idx = int(base_t * 89)
        x0, y0 = cx[idx] + half_w[idx], cy[idx]
        s_t = np.linspace(0, 1, 25)
        sx = x0 + dx_end * s_t
        sy = y0 + dy_end * (s_t ** 0.9) - 0.04 * np.sin(s_t * np.pi)
        sw = 0.022 * (1.0 - 0.55 * base_t) * (1.0 - 0.45 * s_t)
        ax.plot(sx, sy + sw, color="#222222", lw=0.50, zorder=1.8)
        ax.plot(sx, sy - sw, color="#222222", lw=0.50, zorder=1.8)

    # Small left branch street
    s_t = np.linspace(0, 1, 25)
    lx = 0.30 - 0.34 * s_t
    ly = 0.34 + 0.11 * s_t
    ax.plot(lx, ly + 0.015, color="#222222", lw=0.45, zorder=1.8)
    ax.plot(lx, ly - 0.015, color="#222222", lw=0.45, zorder=1.8)

    # Ground yard texture strokes
    segs = []
    for _ in range(95):
        px = rng.uniform(0.02, 0.98)
        py = rng.uniform(0.03, 0.65)
        dist_road = np.min(np.hypot(cx - px, cy - py))
        if dist_road > 0.09:
            l = rng.uniform(0.012, 0.038)
            segs.append([(px, py), (px + l, py + rng.uniform(-0.004, 0.004))])
    ax.add_collection(LineCollection(segs, colors="#888888", linewidths=0.28, zorder=1.2))

    # Distant background tiny houses (back-to-front order)
    far_houses = [
        (0.06, 0.63, 0.036, 0.022, 0.015, False),
        (0.14, 0.64, 0.034, 0.020, 0.014, True),
        (0.32, 0.63, 0.038, 0.022, 0.015, False),
        (0.41, 0.62, 0.042, 0.024, 0.016, True),
        (0.51, 0.61, 0.042, 0.024, 0.016, False),
        (0.61, 0.60, 0.045, 0.026, 0.018, False),
        (0.72, 0.59, 0.046, 0.026, 0.018, True),
        (0.83, 0.58, 0.046, 0.027, 0.018, False),
        (0.92, 0.56, 0.045, 0.027, 0.018, True),
    ]
    mid_houses = [
        (0.03, 0.49, 0.060, 0.036, 0.022, False),
        (0.13, 0.47, 0.062, 0.038, 0.024, False),
        (0.34, 0.50, 0.062, 0.038, 0.024, True),
        (0.46, 0.47, 0.066, 0.040, 0.025, False),
        (0.60, 0.45, 0.068, 0.042, 0.026, True),
        (0.75, 0.43, 0.072, 0.044, 0.028, False),
        (0.89, 0.40, 0.068, 0.042, 0.026, True),
    ]
    near_houses = [
        (0.04, 0.23, 0.095, 0.062, 0.036, False),
        (0.18, 0.16, 0.105, 0.068, 0.040, False),
        (0.03, 0.05, 0.118, 0.076, 0.044, False),
        (0.62, 0.24, 0.100, 0.065, 0.038, True),
        (0.79, 0.18, 0.108, 0.070, 0.042, True),
        (0.68, 0.03, 0.122, 0.080, 0.046, True),
    ]
    for grp, det in [(far_houses, False), (mid_houses, True), (near_houses, True)]:
        for x, y, w, h, rh, fl in grp:
            _draw_house(ax, x, y, w, h, rh, flip=fl, detail=det)

    # Small ink shrub/tree circles dotted beside houses
    trees = [
        (0.16, 0.31, 0.020), (0.31, 0.24, 0.017), (0.58, 0.33, 0.020),
        (0.76, 0.30, 0.018), (0.87, 0.12, 0.023), (0.29, 0.10, 0.022),
        (0.11, 0.42, 0.015), (0.43, 0.56, 0.013), (0.69, 0.53, 0.014),
        (0.84, 0.52, 0.014), (0.24, 0.57, 0.012), (0.94, 0.31, 0.018),
    ]
    for tx, ty, tr in trees:
        circ = mpatches.Circle(
            (tx, ty), tr, facecolor="#E8E8E8", edgecolor="#111111", lw=0.45, zorder=4.6
        )
        ax.add_patch(circ)
        ax.plot([tx, tx], [ty - tr * 1.45, ty - tr * 0.7], color="#111111", lw=0.45, zorder=4.5)


def _draw_skyscraper(ax, x, y, w, h, depth_x=0.022, depth_y=0.016, shade_side=True, windows=True):
    """High-contrast ink-style skyscraper with lit front and dark shaded side."""
    # Front face
    front = Polygon(
        [(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
        closed=True,
        facecolor="#FFFFFF",
        edgecolor="#0D0D0D",
        linewidth=0.58,
        zorder=4.0,
    )
    ax.add_patch(front)

    # Shaded right side face
    side_color = "#1A1A1A" if shade_side else "#444444"
    side = Polygon(
        [(x + w, y), (x + w + depth_x, y + depth_y), (x + w + depth_x, y + h + depth_y), (x + w, y + h)],
        closed=True,
        facecolor=side_color,
        edgecolor="#0D0D0D",
        linewidth=0.52,
        zorder=3.9,
    )
    ax.add_patch(side)

    # Roof cap
    roof = Polygon(
        [(x, y + h), (x + w, y + h), (x + w + depth_x, y + h + depth_y), (x + depth_x, y + h + depth_y)],
        closed=True,
        facecolor="#E0E0E0",
        edgecolor="#0D0D0D",
        linewidth=0.48,
        zorder=4.1,
    )
    ax.add_patch(roof)

    # Fine vertical stripes / window grid on front face
    if windows and w >= 0.022 and h >= 0.08:
        segs = []
        n_cols = max(2, int(w / 0.012))
        for ic in range(1, n_cols):
            lx = x + w * ic / n_cols
            segs.append([(lx, y + 0.006), (lx, y + h - 0.006)])
        n_rows = max(3, int(h / 0.026))
        for ir in range(1, n_rows):
            ly = y + h * ir / n_rows
            segs.append([(x + 0.003, ly), (x + w - 0.003, ly)])
        ax.add_collection(LineCollection(segs, colors="#222222", linewidths=0.25, zorder=4.2))
        # Dark accent edge strip
        if shade_side:
            ax.plot(
                [x + w - 0.002, x + w - 0.002],
                [y, y + h],
                color="#0D0D0D",
                lw=0.45,
                zorder=4.25,
            )


def _draw_urban_sketch(ax):
    """Monochrome pen-and-ink illustration of extreme skyscraper concentration (High s)."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_facecolor("#FFFFFF")
    for sp in ax.spines.values():
        sp.set_linewidth(0.65)
        sp.set_color("#333333")

    # Distant horizon curve
    hx = np.linspace(0.0, 1.0, 60)
    hy = 0.62 + 0.02 * np.sin(hx * 3.0)
    ax.plot(hx, hy, color="#444444", lw=0.45, zorder=1)

    # Curving road on the bottom-left (same visual motif as suburban sketch)
    t = np.linspace(0.0, 1.0, 80)
    cx = 0.30 - 0.25 * (t ** 1.1) + 0.08 * np.sin(t * np.pi)
    cy = -0.02 + 0.64 * (t ** 0.88)
    half_w = 0.095 * (1.0 - 0.85 * t) + 0.006
    left_out = np.column_stack([cx - half_w * 1.25, cy])
    right_out = np.column_stack([cx + half_w * 1.25, cy])[::-1]
    ax.add_patch(
        Polygon(
            np.vstack([left_out, right_out]),
            closed=True,
            facecolor="#EFEFEF",
            edgecolor="#111111",
            linewidth=0.50,
            zorder=1.5,
        )
    )
    ax.plot(cx - half_w, cy, color="#111111", lw=0.90, zorder=2.0)
    ax.plot(cx + half_w, cy, color="#111111", lw=0.90, zorder=2.0)
    ax.plot(cx, cy, color="#222222", lw=0.50, ls=(0, (4, 4)), zorder=2.1)

    # Cross avenues into downtown grid
    for y0, slope in [(0.10, 0.22), (0.24, 0.16), (0.39, 0.10), (0.52, 0.05)]:
        ax.plot([0.22, 0.99], [y0, y0 + slope], color="#111111", lw=0.70, zorder=1.9)
        ax.plot([0.22, 0.99], [y0 - 0.024, y0 + slope - 0.024], color="#111111", lw=0.55, zorder=1.9)

    # Low-rise foreground houses flanking the left curving road
    low_houses = [
        (0.02, 0.45, 0.048, 0.030, 0.018, False),
        (0.03, 0.29, 0.064, 0.040, 0.024, False),
        (0.02, 0.11, 0.082, 0.052, 0.030, False),
        (0.42, 0.04, 0.088, 0.054, 0.030, True),
        (0.60, 0.03, 0.092, 0.056, 0.032, True),
        (0.79, 0.02, 0.096, 0.058, 0.034, True),
    ]
    for x, y, w, h, rh, fl in low_houses:
        _draw_house(ax, x, y, w, h, rh, flip=fl, detail=True)

    # Background skyline row (tallest towers, dark dramatic contrast)
    back_towers = [
        (0.24, 0.56, 0.032, 0.18, 0.014, 0.010),
        (0.29, 0.55, 0.040, 0.26, 0.016, 0.012),
        (0.35, 0.54, 0.035, 0.21, 0.014, 0.010),
        (0.40, 0.53, 0.048, 0.34, 0.018, 0.014),
        (0.47, 0.52, 0.038, 0.25, 0.016, 0.012),
        (0.53, 0.52, 0.052, 0.40, 0.022, 0.016),
        (0.60, 0.51, 0.044, 0.31, 0.018, 0.014),
        (0.67, 0.50, 0.050, 0.38, 0.020, 0.015),
        (0.74, 0.49, 0.046, 0.33, 0.020, 0.015),
        (0.81, 0.48, 0.054, 0.43, 0.022, 0.016),
        (0.89, 0.47, 0.045, 0.28, 0.018, 0.014),
        (0.94, 0.46, 0.048, 0.34, 0.018, 0.014),
    ]
    for x, y, w, h, dx, dy in back_towers:
        _draw_skyscraper(ax, x, y, w, h, depth_x=dx, depth_y=dy, shade_side=True, windows=True)
        # Add spires on a few flagship towers
        if h > 0.36:
            cx_top = x + w * 0.5
            ax.plot([cx_top, cx_top], [y + h + dy * 0.5, y + h + dy * 0.5 + 0.065], color="#0D0D0D", lw=0.85, zorder=4.5)

    # Midground dense cluster
    mid_towers = [
        (0.32, 0.36, 0.036, 0.16, 0.016, 0.012),
        (0.38, 0.34, 0.046, 0.24, 0.020, 0.014),
        (0.45, 0.33, 0.040, 0.20, 0.018, 0.013),
        (0.51, 0.31, 0.054, 0.33, 0.022, 0.016),
        (0.59, 0.29, 0.048, 0.27, 0.020, 0.014),
        (0.66, 0.28, 0.052, 0.34, 0.022, 0.016),
        (0.74, 0.26, 0.046, 0.24, 0.019, 0.014),
        (0.82, 0.24, 0.058, 0.36, 0.024, 0.017),
        (0.90, 0.22, 0.054, 0.26, 0.022, 0.016),
    ]
    for x, y, w, h, dx, dy in mid_towers:
        _draw_skyscraper(ax, x, y, w, h, depth_x=dx, depth_y=dy, shade_side=True, windows=True)

    # Stepped foreground mid-rises connecting downtown to low houses
    front_blocks = [
        (0.36, 0.16, 0.050, 0.12, 0.018, 0.012),
        (0.47, 0.15, 0.058, 0.16, 0.022, 0.014),
        (0.59, 0.14, 0.052, 0.14, 0.020, 0.013),
        (0.71, 0.12, 0.062, 0.19, 0.024, 0.015),
        (0.86, 0.10, 0.068, 0.21, 0.025, 0.016),
    ]
    for x, y, w, h, dx, dy in front_blocks:
        _draw_skyscraper(ax, x, y, w, h, depth_x=dx, depth_y=dy, shade_side=True, windows=True)


def build_figure(out_png: Path):
    colors = _resolve_colors()
    rng = np.random.default_rng(20250412)

    # Reference aspect ratio: 1821 / 1104 = 1.6495
    fig = plt.figure(figsize=(11.55, 7.00), facecolor="#FFFFFF")

    # Explicit axes layout matching reference geometry
    ax_a = fig.add_axes([0.068, 0.565, 0.296, 0.390])
    ax_b = fig.add_axes([0.068, 0.090, 0.296, 0.372])
    ax_c = fig.add_axes([0.436, 0.090, 0.548, 0.865])

    # Panel labels (a, b, c)
    fig.text(0.012, 0.972, "a", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.012, 0.482, "b", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.386, 0.972, "c", fontsize=14.5, fontweight="bold", ha="left", va="top", color="#111111")

    # ---------------- Panel a: Histogram of across-neighborhood disparity s ----------------
    bin_edges = np.linspace(0.23, 3.03, 22)
    bin_counts = np.array(
        [9, 33, 62, 57, 82, 80, 81, 62, 50, 45, 28, 21, 15, 12, 8, 7, 8, 8, 4, 0, 1.5],
        dtype=float,
    )
    bin_widths = np.diff(bin_edges)

    ax_a.bar(
        bin_edges[:-1],
        bin_counts,
        width=bin_widths,
        align="edge",
        facecolor=colors["hist_fill"],
        edgecolor=colors["hist_edge"],
        linewidth=0.72,
        zorder=2,
    )
    mean_s = 1.163
    ax_a.axvline(
        mean_s,
        color=colors["orange_line"],
        linestyle=(0, (4.5, 2.5)),
        linewidth=2.2,
        zorder=4,
    )
    # Legend line for Mean = 1.163 in upper-right of panel a
    mean_handle = Line2D(
        [0], [0], color=colors["orange_line"], lw=2.2, ls=(0, (4.5, 2.5)), label="均值 = 1.163"
    )
    ax_a.legend(
        handles=[mean_handle],
        loc="upper right",
        bbox_to_anchor=(0.985, 0.965),
        frameon=False,
        fontsize=10.5,
        handlelength=2.1,
        handletextpad=0.6,
    )

    ax_a.set_xlim(0.0, 3.0)
    ax_a.set_ylim(0.0, 88.0)
    ax_a.set_xticks([0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
    ax_a.set_xticklabels(["0", "0.5", "1.0", "1.5", "2.0", "2.5", "3.0"], fontsize=9.8)
    ax_a.set_yticks([0, 20, 40, 60, 80])
    ax_a.set_yticklabels(["0", "20", "40", "60", "80"], fontsize=9.8)
    ax_a.set_xlabel(r"跨邻域差异系数 ($s$)", fontsize=11.0, labelpad=6)
    ax_a.set_ylabel("城市数量", fontsize=11.0, labelpad=6)
    ax_a.spines["top"].set_visible(False)
    ax_a.spines["right"].set_visible(False)
    ax_a.spines["left"].set_linewidth(0.8)
    ax_a.spines["bottom"].set_linewidth(0.8)
    ax_a.tick_params(axis="both", length=4.5, width=0.8, color="#222222")

    # Inset in Panel a (both high s and low s rank-size curves)
    ax_a_in = fig.add_axes([0.258, 0.720, 0.102, 0.122])
    _draw_rank_size_inset(ax_a_in, colors, mode="both", show_labels=True)

    # ---------------- Panel b: Strip + Boxplot (Observed vs Simulated) ----------------
    # Generate Observed distribution matching Q1=0.842, med=0.883, Q3=0.949, range=[0.663, 1.028]
    n_obs = 148
    obs_core = np.concatenate(
        [
            rng.uniform(0.665, 0.842, 37),
            rng.uniform(0.842, 0.883, 37),
            rng.uniform(0.883, 0.949, 37),
            rng.uniform(0.949, 1.026, 37),
        ]
    )
    # Shape density slightly to mimic natural clustering around 0.85-0.98
    obs_vals = np.clip(
        np.concatenate(
            [
                rng.normal(0.955, 0.025, 36),
                rng.normal(0.892, 0.032, 58),
                rng.normal(0.838, 0.035, 34),
                rng.uniform(0.663, 0.790, 20),
            ]
        ),
        0.662,
        1.028,
    )
    # Rescale quantiles gently so boxplot sits right on reference quartiles
    obs_q1, obs_med, obs_q3 = np.percentile(obs_vals, [25, 50, 75])
    obs_vals = np.where(
        obs_vals <= obs_med,
        0.883 - (obs_med - obs_vals) * ((0.883 - 0.842) / max(obs_med - obs_q1, 1e-6)),
        0.883 + (obs_vals - obs_med) * ((0.949 - 0.883) / max(obs_q3 - obs_med, 1e-6)),
    )
    obs_vals = np.clip(obs_vals, 0.662, 1.026)

    # Generate Simulated distribution matching Q1=0.882, med=0.910, Q3=0.940, range=[0.668, 1.054]
    n_sim = 1050
    sim_vals = np.concatenate(
        [
            rng.normal(0.911, 0.044, 960),
            rng.normal(0.985, 0.028, 55),
            rng.uniform(0.668, 0.820, 35),
        ]
    )
    sim_q1, sim_med, sim_q3 = np.percentile(sim_vals, [25, 50, 75])
    sim_vals = np.where(
        sim_vals <= sim_med,
        0.910 - (sim_med - sim_vals) * ((0.910 - 0.882) / max(sim_med - sim_q1, 1e-6)),
        0.910 + (sim_vals - sim_med) * ((0.940 - 0.910) / max(sim_q3 - sim_med, 1e-6)),
    )
    sim_vals = np.clip(sim_vals, 0.668, 1.056)

    # Jittered strip plots
    obs_jitter = rng.normal(0.0, 0.046, size=len(obs_vals))
    sim_jitter = rng.normal(0.0, 0.046, size=len(sim_vals))

    ax_b.scatter(
        1.0 + obs_jitter,
        obs_vals,
        s=62,
        color=colors["orange_dot"],
        alpha=0.50,
        edgecolors="none",
        zorder=2,
    )
    ax_b.scatter(
        2.0 + sim_jitter,
        sim_vals,
        s=64,
        color=colors["sim_dot"],
        alpha=0.088,
        edgecolors="none",
        zorder=2,
    )

    # Crisp unfilled black boxplots overlaid
    bp = ax_b.boxplot(
        [obs_vals, sim_vals],
        positions=[1.0, 2.0],
        widths=0.165,
        patch_artist=False,
        showfliers=False,
        whis=1.5,
        medianprops=dict(color="#111111", linewidth=1.15),
        boxprops=dict(color="#111111", linewidth=1.05),
        whiskerprops=dict(color="#111111", linewidth=1.05),
        capprops=dict(color="#111111", linewidth=1.05),
        zorder=4,
    )
    _ = bp

    ax_b.set_xlim(0.50, 2.50)
    ax_b.set_ylim(0.60, 1.10)
    ax_b.set_xticks([1.0, 2.0])
    ax_b.set_xticklabels(["观测值", "模拟值"], fontsize=11.0)
    ax_b.set_yticks([0.6, 0.7, 0.8, 0.9, 1.0, 1.1])
    ax_b.set_yticklabels(["0.6", "0.7", "0.8", "0.9", "1.0", "1.1"], fontsize=9.8)
    ax_b.set_ylabel(r"标度指数 $\beta$", fontsize=11.0, labelpad=6)
    ax_b.spines["top"].set_visible(True)
    ax_b.spines["right"].set_visible(True)
    for sp in ax_b.spines.values():
        sp.set_linewidth(0.8)
        sp.set_color("#222222")
    ax_b.tick_params(axis="both", length=4.5, width=0.8, color="#222222")
    ax_b.tick_params(axis="x", length=5.0, pad=8)

    # ---------------- Panel c: Across-city scaling coef beta vs disparity s ----------------
    log2_knots = np.array(
        [-1.40, -1.20, -1.00, -0.80, -0.60, -0.40, -0.20, 0.00, 0.20, 0.40, 0.60, 0.80, 1.00, 1.20, 1.40, 1.60, 1.80, 2.00]
    )
    med_knots = np.array(
        [0.986, 0.985, 0.981, 0.975, 0.969, 0.959, 0.946, 0.928, 0.912, 0.892, 0.869, 0.844, 0.818, 0.795, 0.777, 0.761, 0.754, 0.751]
    )
    q25_knots = np.array(
        [0.961, 0.957, 0.952, 0.949, 0.942, 0.931, 0.915, 0.896, 0.875, 0.855, 0.830, 0.805, 0.782, 0.764, 0.750, 0.742, 0.743, 0.746]
    )
    q75_knots = np.array(
        [1.002, 1.001, 0.998, 0.995, 0.991, 0.985, 0.976, 0.963, 0.948, 0.932, 0.912, 0.889, 0.865, 0.838, 0.812, 0.782, 0.766, 0.758]
    )

    log2_s = np.linspace(-1.40, 2.00, 140)
    beta_med = np.interp(log2_s, log2_knots, med_knots)
    beta_q25 = np.interp(log2_s, log2_knots, q25_knots)
    beta_q75 = np.interp(log2_s, log2_knots, q75_knots)

    # Tiny smooth organic Monte-Carlo ripple on band edges and median
    ripple_scale = np.sin(np.linspace(0, np.pi, len(log2_s)))
    kernel = np.hanning(7)
    kernel /= kernel.sum()
    n_med = np.convolve(rng.normal(0, 0.0015, len(log2_s)), kernel, mode="same") * ripple_scale
    n_q25 = np.convolve(rng.normal(0, 0.0038, len(log2_s)), kernel, mode="same") * ripple_scale
    n_q75 = np.convolve(rng.normal(0, 0.0038, len(log2_s)), kernel, mode="same") * ripple_scale

    beta_med = beta_med + n_med
    beta_q25 = np.minimum(beta_q25 + n_q25, beta_med - 0.003)
    beta_q75 = np.maximum(beta_q75 + n_q75, beta_med + 0.003)

    s_vals = 2.0 ** log2_s

    # Dashed reference limits at beta = 1.00 and beta = 0.75
    ax_c.axhline(
        1.00,
        color=colors["orange_line"],
        linestyle=(0, (5.5, 3.0)),
        linewidth=2.3,
        zorder=1.5,
    )
    ax_c.axhline(
        0.75,
        color=colors["orange_line"],
        linestyle=(0, (5.5, 3.0)),
        linewidth=2.3,
        zorder=1.5,
    )

    # Shaded IQR band (25th-75th percentile)
    ax_c.fill_between(
        s_vals,
        beta_q25,
        beta_q75,
        color=colors["blue_band"],
        alpha=0.90,
        edgecolor="none",
        zorder=2.0,
    )
    # Theoretical median line
    ax_c.plot(
        s_vals,
        beta_med,
        color=colors["blue_line"],
        linewidth=2.3,
        solid_capstyle="round",
        zorder=3.2,
    )
    # Observed point (s = 1.163, beta = 0.90)
    obs_s, obs_b = 1.163, 0.90
    ax_c.scatter(
        [obs_s],
        [obs_b],
        s=155,
        color=colors["orange_dot"],
        edgecolors="none",
        zorder=4.5,
    )

    # Annotation for observed point
    ax_c.text(
        1.06,
        0.903,
        r"$(s = 1.16,\ \beta = 0.9)$",
        fontsize=10.5,
        color="#111111",
        ha="right",
        va="center",
        zorder=5.5,
    )
    # Bottom dashed line annotation
    ax_c.text(
        0.355,
        0.754,
        r"跨邻域标度系数 $\delta = 0.75$",
        fontsize=10.2,
        color="#111111",
        ha="left",
        va="bottom",
        zorder=5.5,
    )

    ax_c.set_xscale("log", base=2)
    ax_c.set_xlim(2.0 ** (-1.55), 2.0 ** 2.13)
    ax_c.set_ylim(0.73, 1.022)
    ax_c.set_xticks([0.5, 1.0, 2.0, 4.0])
    ax_c.set_xticklabels([r"$2^{-1}$", r"$2^{0}$", r"$2^{1}$", r"$2^{2}$"], fontsize=10.5)
    ax_c.minorticks_off()
    ax_c.set_yticks([0.75, 0.80, 0.85, 0.90, 0.95, 1.00])
    ax_c.set_yticklabels(["0.75", "0.80", "0.85", "0.90", "0.95", "1.00"], fontsize=10.0)
    ax_c.set_xlabel(r"跨邻域差异系数 ($s$)", fontsize=11.2, labelpad=7)
    ax_c.set_ylabel(r"跨城市标度系数 $\beta$", fontsize=11.2, labelpad=6)
    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.8)
    ax_c.spines["bottom"].set_linewidth(0.8)
    ax_c.tick_params(axis="both", length=4.5, width=0.8, color="#222222")

    # Legend in upper-right of panel c
    leg_handles = [
        mpatches.Patch(facecolor=colors["blue_band"], edgecolor="none", label="第25-75百分位"),
        Line2D([0], [0], color=colors["blue_line"], lw=2.3, label=r"理论值 $\beta$"),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=colors["orange_dot"],
            markeredgecolor="none",
            markersize=10.5,
            label="观测值",
        ),
    ]
    ax_c.legend(
        handles=leg_handles,
        loc="upper right",
        bbox_to_anchor=(0.955, 0.905),
        frameon=False,
        fontsize=10.8,
        labelspacing=0.65,
        handletextpad=0.65,
        handlelength=1.9,
    )

    # Double-headed dashed arrow connecting suburban and urban sketches
    arrow = FancyArrowPatch(
        posA=(0.352, 0.460),
        posB=(0.728, 0.460),
        transform=ax_c.transAxes,
        arrowstyle="<|-|>,head_length=5.5,head_width=3.2",
        linestyle=(0, (4.2, 2.8)),
        linewidth=1.55,
        color="#111111",
        zorder=6.0,
    )
    ax_c.add_patch(arrow)

    # Architectural sketch insets inside Panel c
    # Left sketch (Low s - suburban dispersed)
    ax_sk_l = fig.add_axes([0.436 + 0.074 * 0.548, 0.090 + 0.365 * 0.865, 0.270 * 0.548, 0.190 * 0.865])
    _draw_suburban_sketch(ax_sk_l)
    # Right sketch (High s - urban skyscraper concentration)
    ax_sk_r = fig.add_axes([0.436 + 0.734 * 0.548, 0.090 + 0.365 * 0.865, 0.258 * 0.548, 0.190 * 0.865])
    _draw_urban_sketch(ax_sk_r)

    # Matching rank-size insets below each sketch
    ax_in_l = fig.add_axes([0.436 + 0.120 * 0.548, 0.090 + 0.195 * 0.865, 0.175 * 0.548, 0.125 * 0.865])
    _draw_rank_size_inset(ax_in_l, colors, mode="low", show_labels=True)

    ax_in_r = fig.add_axes([0.436 + 0.835 * 0.548, 0.090 + 0.210 * 0.865, 0.160 * 0.548, 0.120 * 0.865])
    _draw_rank_size_inset(ax_in_r, colors, mode="high", show_labels=True)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d08914.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
