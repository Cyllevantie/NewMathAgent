import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.transforms as mtransforms
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, Polygon, Rectangle
from scipy.interpolate import make_interp_spline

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


def _blend_with_white(hex_color, amount=0.82):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple((1.0 - amount) * rgb + amount * np.ones(3))


def _darken(hex_color, factor=0.72):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _lighten(hex_color, amount=0.58):
    return _blend_with_white(hex_color, amount=amount)


def _ff_ideal_curve(voc, n_id=1.0, vt=0.025852):
    v = voc / (n_id * vt)
    return (v - np.log(v + 0.72)) / (v + 1.0)


def _draw_glossy_scatter(ax, x, y, color="#0E0E0E", edge="#000000", size=88, zorder=4):
    """Draw publication-style glossy 3D-like spherical scatter markers."""
    base_rgb = np.array(mcolors.to_rgb(color))
    mid_rgb = np.clip(base_rgb * 0.55 + 0.45 * np.array([0.62, 0.62, 0.62]), 0, 1)
    hi_rgb = np.clip(base_rgb * 0.12 + 0.88 * np.ones(3), 0, 1)

    ax.scatter(
        x, y, s=size, c=[color], edgecolors=edge, linewidths=0.45, zorder=zorder
    )
    # Subtle upper-left midtone sheen for glossy obsidian look
    off_mid = mtransforms.offset_copy(
        ax.transData, fig=ax.figure, x=-0.85, y=0.95, units="points"
    )
    ax.scatter(
        x, y, s=size * 0.22, c=[mid_rgb], edgecolors="none",
        alpha=0.46, transform=off_mid, zorder=zorder + 0.1,
    )
    # Crisp bright specular highlight
    off_hi = mtransforms.offset_copy(
        ax.transData, fig=ax.figure, x=-1.10, y=1.30, units="points"
    )
    ax.scatter(
        x, y, s=size * 0.088, c=[hi_rgb], edgecolors="none",
        alpha=0.96, transform=off_hi, zorder=zorder + 0.2,
    )


def _draw_glossy_legend_sphere(ax, x, y, color="#141414", r=0.015, aspect=1.0):
    """Placeholder helper unused directly; legend uses custom handler-like patch."""
    pass


def _make_radial_cloud(width_px, height_px, xlim, ylim, blobs):
    """
    Create an RGBA image containing soft radial Gaussian-like charge density clouds.
    Each blob is (cx, cy, r_core, r_fade, color_hex, max_alpha).
    """
    xs = np.linspace(xlim[0], xlim[1], width_px)
    ys = np.linspace(ylim[0], ylim[1], height_px)
    X, Y = np.meshgrid(xs, ys)

    canvas = np.zeros((height_px, width_px, 4), dtype=np.float64)
    for cx, cy, r_core, r_fade, col_hex, max_alpha in blobs:
        d = np.hypot(X - cx, Y - cy)
        t = np.clip((d - r_core) / max(r_fade, 1e-6), 0.0, 1.0)
        # Smooth cosine/quintic falloff matching Illustrator radial feather
        alpha = max_alpha * (1.0 - t * t * (3.0 - 2.0 * t)) ** 1.35
        rgb = np.array(mcolors.to_rgb(col_hex))
        # Alpha-over compositing
        out_a = alpha + canvas[..., 3] * (1.0 - alpha)
        safe = np.where(out_a > 1e-8, out_a, 1.0)
        for ch in range(3):
            canvas[..., ch] = (
                rgb[ch] * alpha + canvas[..., ch] * canvas[..., 3] * (1.0 - alpha)
            ) / safe
        canvas[..., 3] = out_a
    return np.clip(canvas, 0.0, 1.0)


def _generate_organic_data():
    """Generate realistic dense photovoltaic dataset matching the reference distributions."""
    rng = np.random.default_rng(20250915)

    # Panel a: (Voc, FF) cluster centered around (0.85, 0.62) with characteristic spread
    # Main dense core
    n_core = 95
    voc_core = rng.normal(0.845, 0.072, n_core)
    ff_core = rng.normal(0.645, 0.088, n_core)
    # Upper peak near (0.86, 0.78)
    n_top = 20
    voc_top = rng.normal(0.865, 0.032, n_top)
    ff_top = rng.normal(0.755, 0.032, n_top)
    # Lower tail down to ~0.30
    n_low = 32
    voc_low = rng.normal(0.855, 0.115, n_low)
    ff_low = rng.uniform(0.31, 0.56, n_low)
    # Left sparse tail (0.52..0.72)
    voc_left = np.array([0.53, 0.53, 0.57, 0.60, 0.61, 0.64, 0.68, 0.69, 0.70, 0.70, 0.71, 0.72, 0.73])
    ff_left = np.array([0.44, 0.51, 0.61, 0.59, 0.56, 0.64, 0.57, 0.40, 0.50, 0.71, 0.64, 0.43, 0.38])
    # Right tail (0.98..1.11)
    voc_right = np.array([0.99, 1.00, 1.01, 1.02, 1.02, 1.03, 1.03, 1.04, 1.05, 1.07, 1.08, 1.11])
    ff_right = np.array([0.62, 0.57, 0.50, 0.70, 0.54, 0.49, 0.51, 0.46, 0.75, 0.45, 0.39, 0.64])
    # Exact bottom outlier point
    voc_bot = np.array([0.96, 0.87, 0.89, 0.93, 0.76, 0.79])
    ff_bot = np.array([0.27, 0.33, 0.32, 0.32, 0.42, 0.37])

    voc_a = np.concatenate([voc_core, voc_top, voc_low, voc_left, voc_right, voc_bot])
    ff_a = np.concatenate([ff_core, ff_top, ff_low, ff_left, ff_right, ff_bot])
    # Clip strictly beneath n_id=2 curve (except a tiny realistic touch near top)
    voc_a = np.clip(voc_a, 0.52, 1.12)
    upper_lim = _ff_ideal_curve(voc_a, n_id=2.0) + 0.015
    ff_a = np.clip(ff_a, 0.27, upper_lim)
    # Remove any accidental tight overlap below 0.35
    keep_a = np.ones(len(voc_a), dtype=bool)
    for i in range(len(voc_a)):
        if ff_a[i] < 0.34 and voc_a[i] < 0.82:
            keep_a[i] = False
    voc_a, ff_a = voc_a[keep_a], ff_a[keep_a]

    # Panel b: (Eopt/q - Voc, FF) cluster inside the curved envelope
    n_b_core = 105
    eloss_core = rng.normal(0.71, 0.125, n_b_core)
    ff_b_core = rng.normal(0.605, 0.098, n_b_core)

    n_b_left = 34
    eloss_left = rng.uniform(0.49, 0.62, n_b_left)
    ff_b_left = rng.normal(0.66, 0.095, n_b_left)

    eloss_extra = np.array([
        0.47, 0.48, 0.50, 0.51, 0.52, 0.53, 0.54, 0.55, 0.56,
        0.60, 0.64, 0.68, 0.70, 0.74, 0.78, 0.81, 0.85, 0.89,
        0.92, 0.94, 0.95, 0.98, 1.01, 1.06, 1.07, 1.09,
    ])
    ff_extra = np.array([
        0.51, 0.49, 0.59, 0.77, 0.74, 0.79, 0.80, 0.81, 0.75,
        0.72, 0.38, 0.41, 0.32, 0.42, 0.33, 0.37, 0.43, 0.42,
        0.38, 0.61, 0.66, 0.63, 0.44, 0.55, 0.60, 0.51,
    ])
    eloss_b = np.concatenate([eloss_core, eloss_left, eloss_extra])
    ff_b = np.concatenate([ff_b_core, ff_b_left, ff_extra])
    eloss_b = np.clip(eloss_b, 0.46, 1.11)

    # Envelope cap matching the guide curve in panel b
    def env_cap(x):
        out = np.empty_like(x, dtype=float)
        left = x < 0.54
        out[left] = 0.835 - 12.0 * (0.54 - x[left]) ** 1.75
        out[~left] = 0.835 - 0.66 * (x[~left] - 0.54) ** 1.85
        return out

    ff_b = np.clip(ff_b, 0.31, env_cap(eloss_b) - 0.012)
    # Keep a clean pocket around the 4 investigated red points and their labels
    inv_x = np.array([0.520, 0.514, 0.538, 0.482])
    inv_y = np.array([0.672, 0.584, 0.592, 0.270])
    clear_b = np.ones(len(eloss_b), dtype=bool)
    for ix, iy in zip(inv_x, inv_y):
        dist = np.hypot((eloss_b - ix) / 0.042, (ff_b - iy) / 0.040)
        clear_b &= dist > 1.0
    # Also clear slight pocket for labels 2 & 3 so digits read cleanly
    clear_b &= np.hypot((eloss_b - 0.478) / 0.032, (ff_b - 0.584) / 0.032) > 1.0
    clear_b &= np.hypot((eloss_b - 0.568) / 0.030, (ff_b - 0.592) / 0.030) > 1.0
    eloss_b, ff_b = eloss_b[clear_b], ff_b[clear_b]
    return voc_a, ff_a, eloss_b, ff_b, inv_x, inv_y


def _glossy_legend_handle(color, edge="#050505", size=8.2):
    return Line2D(
        [0], [0], marker="o", linestyle="None",
        markersize=size, markerfacecolor=color,
        markeredgecolor=edge, markeredgewidth=0.55,
    )


def build_figure(out_png):
    recolor_active = bool(
        os.environ.get("NMA_FIG_PALETTE")
        or os.environ.get("NMA_FIG_CUSTOM_COLORS")
        or os.environ.get("NMA_FIG_CMAP")
    )
    if recolor_active:
        pal = get_palette("auto")
        if not pal or len(pal) < 2:
            pal = ["#2A6F97", "#D1495B", "#2E8B57", "#8E44AD", "#E67E22", "#34495E"]
        p0 = pal[0 % len(pal)]
        p1 = pal[1 % len(pal)]
        p2 = pal[2 % len(pal)]
        p3 = pal[3 % len(pal)]
        p4 = pal[4 % len(pal)]
        p5 = pal[5 % len(pal)]
        col_si = p0
        col_pero_a = p1
        col_pero_b = _darken(p1, 0.72)
        col_org = _darken(p2, 0.65)
        col_org_edge = _darken(p2, 0.35)
        col_inv = p3
        col_inv_edge = _darken(p3, 0.55)
        col_nid1 = _darken(p5, 0.5)
        col_nid2 = _lighten(p5, 0.38)
        col_guide = _darken(p5, 0.45)
        col_cloud_pos = p1
        col_cloud_neg = p0
        col_bg_left = _blend_with_white(p1, 0.86)
        col_bg_right = _blend_with_white(p0, 0.84)
        col_arrow_red = p1
        col_arrow_ext = _darken(p5, 0.4)
        col_arrow_comp = p4
    else:
        col_si = "#0A149E"
        col_pero_a = "#9E0059"
        col_pero_b = "#780000"
        col_org = "#0E0E0E"
        col_org_edge = "#000000"
        col_inv = "#D9261C"
        col_inv_edge = "#7E0E08"
        col_nid1 = "#0D0D0D"
        col_nid2 = "#8C8F94"
        col_guide = "#0B0B0B"
        col_cloud_pos = "#AB3A29"
        col_cloud_neg = "#13679E"
        col_bg_left = "#FBF0EE"
        col_bg_right = "#E5F1F8"
        col_arrow_red = "#AB3A29"
        col_arrow_ext = "#121212"
        col_arrow_comp = "#D07F2C"

    fig = plt.figure(figsize=(10.58, 9.47), dpi=100, facecolor="#FFFFFF")

    voc_a, ff_a, eloss_b, ff_b, inv_x, inv_y = _generate_organic_data()

    # Exact subplot boxes matching reference geometry (W=1058, H=947)
    ax_a = fig.add_axes([0.096, 0.532, 0.354, 0.321])
    ax_b = fig.add_axes([0.587, 0.532, 0.354, 0.321])
    ax_c = fig.add_axes([0.040, 0.008, 0.920, 0.405])

    # ================= Panel a =================
    voc_curve = np.linspace(0.50, 1.20, 260)
    ff_n1 = _ff_ideal_curve(voc_curve, n_id=1.0)
    ff_n2 = _ff_ideal_curve(voc_curve, n_id=2.0)

    ax_a.plot(voc_curve, ff_n1, color=col_nid1, lw=1.35, zorder=2)
    ax_a.plot(voc_curve, ff_n2, color=col_nid2, lw=1.35, ls=(0, (3.2, 2.2)), zorder=2)

    _draw_glossy_scatter(ax_a, voc_a, ff_a, color=col_org, edge=col_org_edge, size=88, zorder=4)
    # Reference Silicon & Perovskite squares
    ax_a.scatter([0.75], [0.85], s=76, marker="s", c=[col_si], edgecolors="none", zorder=6)
    ax_a.scatter([1.13], [0.86], s=76, marker="s", c=[col_pero_a], edgecolors="none", zorder=6)

    ax_a.set_xlim(0.50, 1.20)
    ax_a.set_ylim(0.25, 0.90)
    ax_a.set_xticks(np.arange(0.5, 1.21, 0.1))
    ax_a.set_xticks(np.arange(0.55, 1.20, 0.1), minor=True)
    ax_a.set_yticks(np.arange(0.3, 0.91, 0.1))
    ax_a.set_yticks(np.arange(0.25, 0.91, 0.1), minor=True)
    ax_a.set_xticklabels(["0.5", "0.6", "0.7", "0.8", "0.9", "1.0", "1.1", "1.2"])
    ax_a.set_yticklabels(["0.3", "0.4", "0.5", "0.6", "0.7", "0.8", "0.9"])
    ax_a.tick_params(axis="both", which="major", labelsize=12.5, length=6, width=0.95, pad=6, direction="out")
    ax_a.tick_params(axis="both", which="minor", length=3.2, width=0.8, direction="out")
    ax_a.set_xlabel(r"$V_{\mathrm{OC}}$ (V)", fontsize=14, labelpad=7)
    ax_a.set_ylabel("填充因子 FF", fontsize=14, labelpad=9)
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#1A1A1A")

    # Legend above panel a (2 columns mimicking exact Nat Photonics layout)
    leg_a_left = [
        Line2D([0], [0], color=col_nid1, lw=2.3, label=r"$n_{\mathrm{id}} = 1$"),
        Line2D([0], [0], color=col_nid2, lw=1.6, ls=(0, (3.2, 2.2)), label=r"$n_{\mathrm{id}} = 2$"),
    ]
    leg_a_right = [
        Line2D([0], [0], marker="s", linestyle="None", markersize=11.5, markerfacecolor=col_si, markeredgecolor="none", label="硅基体系"),
        Line2D([0], [0], marker="s", linestyle="None", markersize=11.5, markerfacecolor=col_pero_a, markeredgecolor="none", label="钙钛矿体系"),
        _glossy_legend_handle(col_org, col_org_edge, size=8.6),
    ]
    leg_a_right[2].set_label("有机体系")

    fig.legend(
        handles=leg_a_left, loc="upper left", bbox_to_anchor=(0.068, 0.990),
        frameon=False, fontsize=13.5, handlelength=1.25, handletextpad=0.6,
        labelspacing=0.72,
    )
    fig.legend(
        handles=leg_a_right, loc="upper left", bbox_to_anchor=(0.242, 0.990),
        frameon=False, fontsize=13.5, handlelength=1.2, handletextpad=0.65,
        labelspacing=0.62,
    )

    # ================= Panel b =================
    # Smooth two-segment guide curve with subtle peak break matching reference
    x_l = np.array([0.422, 0.426, 0.433, 0.448, 0.470, 0.495, 0.520])
    y_l = np.array([0.305, 0.430, 0.545, 0.658, 0.752, 0.812, 0.838])
    spl_l = make_interp_spline(y_l, x_l, k=3)
    yy_l = np.linspace(0.305, 0.838, 120)
    xx_l = spl_l(yy_l)

    x_r = np.array([0.544, 0.620, 0.720, 0.820, 0.920, 1.020, 1.125])
    y_r = np.array([0.840, 0.828, 0.805, 0.774, 0.730, 0.674, 0.606])
    spl_r = make_interp_spline(x_r, y_r, k=3)
    xx_r = np.linspace(0.544, 1.125, 160)
    yy_r = spl_r(xx_r)

    ax_b.plot(xx_l, yy_l, color=col_guide, lw=2.8, solid_capstyle="round", zorder=2)
    ax_b.plot(xx_r, yy_r, color=col_guide, lw=2.8, solid_capstyle="round", zorder=2)

    _draw_glossy_scatter(ax_b, eloss_b, ff_b, color=col_org, edge=col_org_edge, size=88, zorder=4)
    # Highlighted investigated organic spheres (red)
    _draw_glossy_scatter(ax_b, inv_x, inv_y, color=col_inv, edge=col_inv_edge, size=94, zorder=6)

    # Numbered labels 1..4 cleanly positioned near the 4 red points
    label_offsets = [
        (0.002, -0.044, "center", "top"),    # 1 (below)
        (-0.025, 0.002, "right", "center"),  # 2 (left)
        (0.024, 0.002, "left", "center"),    # 3 (right)
        (-0.008, 0.036, "right", "bottom"),  # 4 (above-left)
    ]
    for idx, (dx, dy, ha, va) in enumerate(label_offsets, start=1):
        ax_b.text(
            inv_x[idx - 1] + dx, inv_y[idx - 1] + dy, str(idx),
            fontsize=13.5, color="#121212", ha=ha, va=va, zorder=8,
            bbox=dict(boxstyle="square,pad=0.05", facecolor="none", edgecolor="none"),
        )

    # Silicon & Perovskite squares
    ax_b.scatter([0.37], [0.85], s=76, marker="s", c=[col_si], edgecolors="none", zorder=7)
    ax_b.scatter([0.47], [0.86], s=76, marker="s", c=[col_pero_b], edgecolors="none", zorder=7)

    ax_b.set_xlim(0.35, 1.20)
    ax_b.set_ylim(0.25, 0.90)
    ax_b.set_xticks(np.arange(0.4, 1.21, 0.1))
    ax_b.set_xticks(np.arange(0.35, 1.20, 0.1), minor=True)
    ax_b.set_yticks(np.arange(0.3, 0.91, 0.1))
    ax_b.set_yticks(np.arange(0.25, 0.91, 0.1), minor=True)
    ax_b.set_xticklabels(["0.4", "0.5", "0.6", "0.7", "0.8", "0.9", "1.0", "1.1", "1.2"])
    ax_b.set_yticklabels(["0.3", "0.4", "0.5", "0.6", "0.7", "0.8", "0.9"])
    ax_b.tick_params(axis="both", which="major", labelsize=12.5, length=6, width=0.95, pad=6, direction="out")
    ax_b.tick_params(axis="both", which="minor", length=3.2, width=0.8, direction="out")
    ax_b.set_xlabel(r"$E_{\mathrm{opt}}/q - V_{\mathrm{OC}}$ (V)", fontsize=14, labelpad=7)
    ax_b.set_ylabel("填充因子 FF", fontsize=14, labelpad=9)
    for sp in ax_b.spines.values():
        sp.set_linewidth(0.95)
        sp.set_color("#1A1A1A")

    # Legend above panel b
    leg_b_left = [
        Line2D([0], [0], marker="s", linestyle="None", markersize=11.5, markerfacecolor=col_si, markeredgecolor="none", label="硅基体系"),
        Line2D([0], [0], marker="s", linestyle="None", markersize=11.5, markerfacecolor=col_pero_b, markeredgecolor="none", label="钙钛矿体系"),
        _glossy_legend_handle(col_org, col_org_edge, size=8.6),
    ]
    leg_b_left[2].set_label("有机体系")
    leg_b_right = [
        Line2D([0], [0], color=col_guide, lw=2.5, label="趋势引导线"),
        _glossy_legend_handle(col_inv, col_inv_edge, size=8.8),
    ]
    leg_b_right[1].set_label("重点研究体系")

    fig.legend(
        handles=leg_b_left, loc="upper left", bbox_to_anchor=(0.562, 0.990),
        frameon=False, fontsize=13.5, handlelength=1.2, handletextpad=0.65,
        labelspacing=0.62,
    )
    fig.legend(
        handles=leg_b_right, loc="upper left", bbox_to_anchor=(0.745, 0.990),
        frameon=False, fontsize=13.5, handlelength=1.35, handletextpad=0.65,
        labelspacing=0.72,
    )

    # Panel letters a, b, c
    fig.text(0.010, 0.985, "a", fontsize=19.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.502, 0.985, "b", fontsize=19.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.010, 0.425, "c", fontsize=19.5, fontweight="bold", ha="left", va="top", color="#111111")

    # ================= Panel c (Carrier Dynamics Schematic) =================
    # Use a clean aspect-matched coordinate system: width 10.58 * 0.92 = 9.7336 in,
    # height 9.47 * 0.405 = 3.835 in -> aspect = 2.538
    cx_max = 9.734
    cy_max = 3.835
    ax_c.set_xlim(0, cx_max)
    ax_c.set_ylim(0, cy_max)
    ax_c.set_aspect("equal")
    ax_c.axis("off")

    # Shaded background zones matching reference
    band_y0 = 1.12
    band_y1 = 3.60
    band_h = band_y1 - band_y0
    x_left_edge = 0.42
    x_split = 6.42
    x_right_edge = 9.48

    ax_c.add_patch(
        Rectangle((x_left_edge, band_y0), x_split - x_left_edge, band_h,
                  facecolor=col_bg_left, edgecolor="none", zorder=0)
    )
    ax_c.add_patch(
        Rectangle((x_split, band_y0), x_right_edge - x_split, band_h,
                  facecolor=col_bg_right, edgecolor="none", zorder=0)
    )

    # Radial soft gradient clouds for Exciton, CT state, Free charge
    cloud_y = 2.38
    # Exciton center
    ex_x, ex_y = 1.62, cloud_y
    # CT state center
    ct_x, ct_y = 4.55, cloud_y
    # Free charge centers
    fc_px, fc_py = 7.12, cloud_y
    fc_nx, fc_ny = 8.42, cloud_y

    # Render smooth RGBA cloud image inside the band
    blobs = [
        # Exciton: blue outer halo + red core
        (ex_x, ex_y, 0.48, 0.54, col_cloud_neg, 0.98),
        (ex_x, ex_y, 0.27, 0.26, col_cloud_pos, 0.98),
        # CT state: overlapping blue (right, larger) + red (left)
        (ct_x + 0.34, ct_y, 0.44, 0.50, col_cloud_neg, 0.98),
        (ct_x - 0.40, ct_y, 0.27, 0.26, col_cloud_pos, 0.96),
        # Free charge: separated red (left) and blue (right)
        (fc_px, fc_py, 0.28, 0.25, col_cloud_pos, 0.98),
        (fc_nx, fc_ny, 0.43, 0.45, col_cloud_neg, 0.98),
    ]
    cloud_img = _make_radial_cloud(
        920, 260, (x_left_edge, x_right_edge), (band_y0, band_y1), blobs
    )
    ax_c.imshow(
        cloud_img, extent=(x_left_edge, x_right_edge, band_y0, band_y1),
        origin="lower", interpolation="bilinear", zorder=1,
    )

    # Dashed black boundary outlines matching reference
    ax_c.add_patch(
        Circle((ex_x, ex_y), 0.72, facecolor="none", edgecolor="#121212",
               linewidth=1.55, linestyle=(0, (3.6, 3.0)), zorder=3)
    )
    ax_c.add_patch(
        Ellipse((ct_x - 0.06, ct_y), 1.66, 1.24, facecolor="none", edgecolor="#121212",
                linewidth=1.55, linestyle=(0, (3.6, 3.0)), zorder=3)
    )
    ax_c.add_patch(
        Circle((fc_px, fc_py), 0.42, facecolor="none", edgecolor="#121212",
               linewidth=1.55, linestyle=(0, (3.6, 3.0)), zorder=3)
    )
    ax_c.add_patch(
        Circle((fc_nx, fc_ny), 0.63, facecolor="none", edgecolor="#121212",
               linewidth=1.55, linestyle=(0, (3.6, 3.0)), zorder=3)
    )

    # Charge symbols inside clouds
    txt_kw = dict(color="#FFFFFF", fontsize=14.5, ha="center", va="center", zorder=5)
    ax_c.text(ex_x - 0.16, ex_y + 0.01, r"$\delta^+$", **txt_kw)
    ax_c.text(ex_x + 0.19, ex_y + 0.01, r"$\delta^-$", **txt_kw)
    ax_c.text(ct_x - 0.42, ct_y + 0.01, r"$\delta^+$", **txt_kw)
    ax_c.text(ct_x + 0.34, ct_y + 0.01, r"$\delta^-$", **txt_kw)
    ax_c.text(fc_px, fc_py + 0.01, r"$\delta^+$", **txt_kw)
    ax_c.text(fc_nx, fc_ny + 0.01, r"$\delta^-$", **txt_kw)

    # State headers
    hdr_y = 3.30
    hdr_kw = dict(color="#111111", fontsize=14.8, ha="center", va="center", zorder=5)
    ax_c.text(ex_x, hdr_y, "激子态", **hdr_kw)
    ax_c.text(ct_x - 0.06, hdr_y, "电荷转移态", **hdr_kw)
    ax_c.text(7.78, hdr_y, "自由电荷", **hdr_kw)

    # Kinetic arrows (1..7)
    arr_style = "-|>,head_length=0.52,head_width=0.25"
    def _arrow(p0, p1, color, lw=1.75):
        ax_c.add_patch(
            FancyArrowPatch(
                p0, p1, arrowstyle=arr_style, color=color,
                linewidth=lw, mutation_scale=13, shrinkA=0, shrinkB=0, zorder=4
            )
        )

    # 1 & 3 between Exciton and CT state
    _arrow((2.50, 2.48), (3.42, 2.48), col_arrow_red)
    _arrow((3.42, 2.31), (2.50, 2.31), col_arrow_red)
    ax_c.text(2.96, 2.58, "1", fontsize=13.5, color="#121212", ha="center", va="bottom", zorder=5)
    ax_c.text(2.96, 2.21, "3", fontsize=13.5, color="#121212", ha="center", va="top", zorder=5)

    # 5 & 6 between CT state and Free charge
    _arrow((5.58, 2.48), (6.52, 2.48), col_arrow_red)
    _arrow((6.52, 2.31), (5.58, 2.31), col_arrow_red)
    ax_c.text(6.05, 2.58, "5", fontsize=13.5, color="#121212", ha="center", va="bottom", zorder=5)
    ax_c.text(6.05, 2.21, "6", fontsize=13.5, color="#121212", ha="center", va="top", zorder=5)

    # 2 & 4 downward to Recombination
    recomb_x, recomb_y = 3.22, 0.50
    _arrow((1.96, 1.72), (2.82, 0.72), col_arrow_red)
    _arrow((4.40, 1.78), (3.55, 0.72), col_arrow_red)
    ax_c.text(2.14, 1.07, "2", fontsize=13.5, color="#121212", ha="right", va="center", zorder=5)
    ax_c.text(4.20, 1.07, "4", fontsize=13.5, color="#121212", ha="left", va="center", zorder=5)

    # 7 downward to Extraction
    ext_x, ext_y = 7.78, 0.50
    _arrow((7.78, 1.78), (7.78, 0.76), col_arrow_ext)
    ax_c.text(7.97, 1.27, "7", fontsize=13.5, color="#121212", ha="left", va="center", zorder=5)

    # Bottom process labels
    ax_c.text(recomb_x, recomb_y, "复合损失", fontsize=15.0, color="#111111", ha="center", va="center", zorder=5)
    ax_c.text(ext_x, ext_y, "载流子提取", fontsize=15.0, color="#111111", ha="center", va="center", zorder=5)

    # Hollow double-headed competition arrow (exact polygon matching reference style)
    arrow_y = 0.50
    x_tip_l, x_neck_l = 4.66, 5.20
    x_tip_r, x_neck_r = 7.02, 6.48
    hw_head = 0.21
    hw_shaft = 0.085
    poly_pts = [
        (x_tip_l, arrow_y),
        (x_neck_l, arrow_y + hw_head),
        (x_neck_l, arrow_y + hw_shaft),
        (x_neck_r, arrow_y + hw_shaft),
        (x_neck_r, arrow_y + hw_head),
        (x_tip_r, arrow_y),
        (x_neck_r, arrow_y - hw_head),
        (x_neck_r, arrow_y - hw_shaft),
        (x_neck_l, arrow_y - hw_shaft),
        (x_neck_l, arrow_y - hw_head),
    ]
    ax_c.add_patch(
        Polygon(poly_pts, closed=True, facecolor="#FFFFFF",
                edgecolor=col_arrow_comp, linewidth=1.75, zorder=4)
    )
    ax_c.text(5.84, 0.80, "FF", fontsize=14.2, color="#111111", ha="center", va="center", zorder=5)
    ax_c.text(5.84, 0.20, "竞争关系", fontsize=14.5, color="#111111", ha="center", va="center", zorder=5)

    # Keep exact full canvas bounds under bbox_inches="tight"
    out_path = Path(out_png)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_png = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    build_figure(out_png)
