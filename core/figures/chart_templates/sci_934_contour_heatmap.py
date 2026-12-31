# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _build_default_cmap():
    colors = [
        (0.00, "#FFFFFF"),
        (0.10, "#ECECFE"),
        (0.26, "#D4D6FC"),
        (0.44, "#ADB1FA"),
        (0.60, "#8C8BFB"),
        (0.76, "#6564FA"),
        (0.90, "#3937F7"),
        (1.00, "#0505C8"),
    ]
    return LinearSegmentedColormap.from_list("arpes_blue", colors, N=256)


def _resolve_colors():
    has_pal_override = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal_override:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = (list(pal) * 4)[:4]
        bz_color = pal[1]
        contour_color = pal[0]
        scatter_e_color = pal[2]
        scatter_f_color = pal[3]
    else:
        bz_color = "#B92E2E"
        contour_color = "#4A94BF"
        scatter_e_color = "#DC5C3E"
        scatter_f_color = "#EA932E"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    elif has_pal_override:
        cmap = LinearSegmentedColormap.from_list(
            "override_seq", ["#FFFFFF", pal[0]], N=256
        )
    else:
        cmap = _build_default_cmap()

    return cmap, bz_color, contour_color, scatter_e_color, scatter_f_color


def _style_axes(ax, ticks, xticklabels, yticklabels, lim):
    ax.set_xlim(lim)
    ax.set_ylim(lim)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xticklabels(xticklabels, fontsize=9.2)
    ax.set_yticklabels(yticklabels, fontsize=9.2)
    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        top=True,
        right=True,
        bottom=True,
        left=True,
        length=3.2,
        width=0.75,
        pad=3.2,
    )
    for spine in ax.spines.values():
        spine.set_linewidth(0.8)
        spine.set_color("#222222")
    ax.set_xlabel(r"$k_x$ (1/Å)", fontsize=10.5, labelpad=2.5)
    ax.set_ylabel(r"$k_y$ (1/Å)", fontsize=10.5, labelpad=2.0)


def _draw_bz_and_center(ax, bz_color, center_label, corner_label, bz_half=0.8, corner_offset=(0.035, 0.03), corner_size=10.2):
    rect = patches.Rectangle(
        (-bz_half, -bz_half),
        2 * bz_half,
        2 * bz_half,
        fill=False,
        edgecolor=bz_color,
        linewidth=0.85,
        zorder=5,
    )
    ax.add_patch(rect)
    ax.plot(0.0, 0.0, "o", color=bz_color, markersize=4.6, markeredgewidth=0.0, zorder=6)
    ax.text(
        0.0,
        0.11 if bz_half / (ax.get_xlim()[1]) > 0.65 else 0.13,
        center_label,
        fontsize=11.0,
        ha="center",
        va="bottom",
        color="#111111",
        zorder=6,
    )
    ax.text(
        bz_half + corner_offset[0],
        bz_half + corner_offset[1],
        corner_label,
        fontsize=corner_size,
        ha="left",
        va="bottom",
        color="#111111",
        zorder=6,
    )


def _make_panel_c_data(rng, n=320):
    grid = np.linspace(-1.58, 1.58, n)
    xx, yy = np.meshgrid(grid, grid)

    # Rotated ARPES scan window matching source silhouette
    u = (xx + yy) / np.sqrt(2.0)
    v = (yy - xx) / np.sqrt(2.0)
    mask = (u > -1.42) & (u < 1.24) & (v > -1.48) & (v < 1.15)
    # Soft corner bevel on top and bottom edges matching plot clipping
    mask &= (yy > -1.56) & (yy < 1.56) & (xx > -1.56) & (xx < 1.56)

    # Base smooth background stronger in lower-central region
    bg = 0.30 + 0.14 * np.exp(-((xx + 0.05) ** 2 / 2.0 + (yy + 0.32) ** 2 / 1.6))
    # Subtle gradient falling off toward upper-right & outer left corners
    bg *= 1.0 - 0.18 * np.clip((xx + yy - 0.55) / 1.8, 0.0, 1.0)
    bg *= 1.0 - 0.20 * np.clip((v - 0.55) / 0.85, 0.0, 1.0)

    # Diagonal bands & bright Fermi-surface spectral weight features
    feat = np.zeros_like(xx)
    # Prominent double-lobe dark blue feature in 4th quadrant (around x=0.40, y=-0.22)
    d1 = (xx - 0.42) * 0.72 + (yy + 0.20) * 0.69
    p1 = -(xx - 0.42) * 0.69 + (yy + 0.20) * 0.72
    feat += 0.40 * np.exp(-(d1 ** 2 / 0.018 + p1 ** 2 / 0.135))
    feat += 0.18 * np.exp(-((xx - 0.35) ** 2 / 0.08 + (yy + 0.28) ** 2 / 0.09))

    # Secondary diagonal band curving beneath origin toward (0.15, -0.55) and (-0.25, -0.82)
    d2 = (xx - 0.08) * 0.55 + (yy + 0.45) * 0.84
    p2 = -(xx - 0.08) * 0.84 + (yy + 0.45) * 0.55
    feat += 0.23 * np.exp(-(d2 ** 2 / 0.025 + p2 ** 2 / 0.28))

    # Dark blue spot along bottom edge of BZ around (0.02, -0.80)
    feat += 0.24 * np.exp(-((xx - 0.02) ** 2 / 0.055 + (yy + 0.80) ** 2 / 0.032))

    # Broad diagonal faint band running from (-0.65, -0.60) to (0.85, 0.72)
    diag_dist = (yy - 0.88 * xx + 0.05) / np.sqrt(1 + 0.88 ** 2)
    feat += 0.14 * np.exp(-(diag_dist ** 2 / 0.18)) * np.exp(-((xx - 0.10) ** 2 + (yy + 0.05) ** 2) / 1.9)

    # Upper-right faint arc near M (0.4, 0.65)
    feat += 0.20 * np.exp(-((xx - 0.35) ** 2 / 0.18 + (yy - 0.75) ** 2 / 0.085))
    feat += 0.16 * np.exp(-((xx + 0.35) ** 2 / 0.18 + (yy - 0.20) ** 2 / 0.15))

    # Lower-left faint shadow extending from (-0.8, -0.4) toward (-0.5, -1.1)
    feat += 0.18 * np.exp(-((xx + 0.45) ** 2 / 0.19 + (yy + 0.95) ** 2 / 0.16))

    # Subtle hyperbolic Fermi-surface weight modulation
    for sx in (-1, 1):
        for sy in (-1, 1):
            qx = np.abs(xx - sx * 0.8) / 0.64
            qy = np.abs(yy - sy * 0.8) / 0.64
            rr = (qx ** 2.6 + qy ** 2.6) ** (1.0 / 2.6)
            w_dir = 0.09 if (sx == 1 and sy == -1) else 0.05
            feat += w_dir * np.exp(-((rr - 1.0) ** 2) / 0.045)

    # Realistic ARPES diagonal scan striations and smoothed grain
    stripe = gaussian_filter(rng.normal(0.0, 0.06, size=(n, n)), sigma=(1.2, 7.5))
    grain = gaussian_filter(rng.normal(0.0, 0.075, size=(n, n)), sigma=1.15)
    fine = gaussian_filter(rng.normal(0.0, 0.045, size=(n, n)), sigma=0.55)

    # Slightly rotate striations along scan direction
    s_u = np.sin(10.5 * u + 0.4) * 0.022 + np.cos(17.0 * u - 0.2) * 0.015

    # Taper intensity softly near outer top-left & right-side boundaries
    edge_fade = np.clip((1.16 - v) / 0.30, 0.0, 1.0) * np.clip((1.25 - u) / 0.34, 0.0, 1.0)

    data = (bg + feat + stripe + grain + fine + s_u) * (0.45 + 0.55 * edge_fade)
    # Soft white cap near top corner (-0.05, 1.48)
    data *= 1.0 - 0.50 * np.exp(-((xx + 0.05) ** 2 / 0.25 + (yy - 1.48) ** 2 / 0.14))
    data = np.clip(data, 0.04, 1.0)
    data = np.where(mask, data, np.nan)
    return data, [-1.58, 1.58, -1.58, 1.58]


def _make_panel_d_data(rng, n=320):
    grid = np.linspace(-1.58, 1.02, n)
    xx, yy = np.meshgrid(grid, grid)

    # Rotated ARPES scan window matching Panel D silhouette
    u = (xx + yy) / np.sqrt(2.0)
    v = (yy - xx) / np.sqrt(2.0)
    mask = (u > -1.82) & (u < 0.72) & (v > -0.96) & (v < 0.98)
    mask &= (yy > -1.56) & (yy < 0.92) & (xx > -1.56) & (xx < 1.00)

    # Smooth background stronger on lower-left half, fading toward right corner
    bg = 0.26 + 0.16 * np.exp(-((xx + 0.52) ** 2 / 0.95 + (yy + 0.58) ** 2 / 0.95))
    bg *= np.clip(1.0 - 0.42 * np.clip((xx - 0.10) / 0.75, 0.0, 1.0), 0.20, 1.0)

    feat = np.zeros_like(xx)
    # Bright dark-blue ridge right along upper-right diagonal edge near A/top
    d_top = (xx - 0.04) * 0.68 + (yy - 0.56) * 0.73
    p_top = -(xx - 0.04) * 0.73 + (yy - 0.56) * 0.68
    feat += 0.52 * np.exp(-(d_top ** 2 / 0.013 + p_top ** 2 / 0.25))
    feat += 0.26 * np.exp(-((xx + 0.05) ** 2 / 0.065 + (yy - 0.78) ** 2 / 0.028))

    # Dark blue broad lobe near bottom-left (-0.92, -0.78)
    feat += 0.25 * np.exp(-((xx + 0.90) ** 2 / 0.16 + (yy + 0.76) ** 2 / 0.10))
    feat += 0.18 * np.exp(-((xx + 0.65) ** 2 / 0.19 + (yy + 1.12) ** 2 / 0.15))

    # Faint diamond pocket spectral weight around Z (0, 0)
    rd = ((np.abs(xx) / 0.50) ** 1.45 + (np.abs(yy) / 0.50) ** 1.45) ** (1.0 / 1.45)
    feat += 0.14 * np.exp(-((rd - 1.0) ** 2) / 0.055)
    # Small darker patch at bottom-left edge of Z pocket
    feat += 0.18 * np.exp(-((xx + 0.28) ** 2 / 0.06 + (yy + 0.45) ** 2 / 0.07))
    # Subtle localized bright spot around (-0.34, -0.14)
    feat += 0.13 * np.exp(-((xx + 0.34) ** 2 / 0.009 + (yy + 0.14) ** 2 / 0.016))
    # Right side of pocket slightly stronger near (0.28, -0.15)
    feat += 0.14 * np.exp(-((xx - 0.20) ** 2 / 0.08 + (yy + 0.12) ** 2 / 0.09))

    # Diffuse intensity in lower-left corner near (-1.2, -1.0)
    feat += 0.16 * np.exp(-((xx + 1.15) ** 2 / 0.25 + (yy + 1.05) ** 2 / 0.25))

    # Realistic ARPES grain & subtle diagonal scan ripples
    grain = gaussian_filter(rng.normal(0.0, 0.075, size=(n, n)), sigma=1.15)
    fine = gaussian_filter(rng.normal(0.0, 0.05, size=(n, n)), sigma=0.55)
    stripe = gaussian_filter(rng.normal(0.0, 0.055, size=(n, n)), sigma=(6.5, 1.3))
    s_u = np.sin(11.0 * u - 0.5) * 0.020

    # Fade cleanly toward right boundary near (0.75, -0.2)
    right_fade = np.clip((0.76 - u) / 0.38, 0.0, 1.0) * np.clip((xx - 0.86) / (-0.42), 0.15, 1.0)
    # Keep top-right dark edge strong
    top_boost = np.exp(-((d_top ** 2) / 0.018)) * (yy > 0.20)

    data = (bg + feat + grain + fine + stripe + s_u) * np.clip(0.38 + 0.62 * right_fade + 0.45 * top_boost, 0.15, 1.0)
    data = np.clip(data, 0.04, 1.0)
    data = np.where(mask, data, np.nan)
    return data, [-1.58, 1.02, -1.58, 1.02]


def _draw_colorbar(fig, rect, cmap):
    cax = fig.add_axes(rect)
    grad = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    cax.imshow(
        grad,
        aspect="auto",
        origin="lower",
        cmap=cmap,
        extent=[0.0, 1.0, 0.0, 1.0],
        vmin=0.0,
        vmax=1.0,
        interpolation="bilinear",
    )
    cax.set_xticks([])
    cax.set_yticks([])
    for spine in cax.spines.values():
        spine.set_linewidth(0.45)
        spine.set_color("#888888")
    cax.text(0.5, 1.06, "高", fontsize=8.2, ha="center", va="bottom", color="#111111", transform=cax.transAxes)
    cax.text(0.5, -0.05, "低", fontsize=8.2, ha="center", va="top", color="#111111", transform=cax.transAxes)


def _panel_e_contours_and_data(rng):
    # Superellipse corner arcs centered at (±0.8, ±0.8): ((0.8-|x|)/0.64)^p + ((0.8-|y|)/0.64)^p = 1
    p = 2.75
    r = 0.64
    t = np.linspace(0.0, np.pi / 2.0, 200)
    dx = r * (np.cos(t) ** (2.0 / p))
    dy = r * (np.sin(t) ** (2.0 / p))
    arcs = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            ax_pts = sx * (0.8 - dx)
            ay_pts = sy * (0.8 - dy)
            arcs.append((ax_pts, ay_pts))

    # Hollow circle scatter points matching the 3 populated quadrants in Panel E
    pts_x, pts_y = [], []

    # Top-right arc: along curve from (0.18, 0.64) to (0.58, 0.14)
    ts_tr = np.linspace(0.08, 1.38, 25)
    for ti in ts_tr:
        bx = 0.8 - r * (np.cos(ti) ** (2.0 / p))
        by = 0.8 - r * (np.sin(ti) ** (2.0 / p))
        pts_x.append(bx + rng.normal(-0.008, 0.014))
        pts_y.append(by + rng.normal(-0.005, 0.014))
    # Extra slight cluster near (0.44, 0.12)
    for _ in range(7):
        pts_x.append(rng.uniform(0.39, 0.56))
        pts_y.append(rng.uniform(0.09, 0.17))

    # Bottom-right arc: slightly left of vertical branch & above horizontal branch
    ts_br_v = np.linspace(0.10, 0.62, 12)
    for ti in ts_br_v:
        bx = 0.8 - r * (np.cos(ti) ** (2.0 / p))
        by = -(0.8 - r * (np.sin(ti) ** (2.0 / p)))
        pts_x.append(bx - rng.uniform(0.03, 0.07))
        pts_y.append(by + rng.normal(0.0, 0.015))
    ts_br_h = np.linspace(0.75, 1.48, 13)
    for ti in ts_br_h:
        bx = 0.8 - r * (np.cos(ti) ** (2.0 / p))
        by = -(0.8 - r * (np.sin(ti) ** (2.0 / p)))
        pts_x.append(bx + rng.normal(0.0, 0.015))
        pts_y.append(by + rng.uniform(0.02, 0.05))

    # Bottom-left arc: hugging inside/above curve from (-0.58, -0.09) to (-0.12, -0.75)
    ts_bl = np.linspace(0.08, 1.42, 22)
    for ti in ts_bl:
        bx = -(0.8 - r * (np.cos(ti) ** (2.0 / p)))
        by = -(0.8 - r * (np.sin(ti) ** (2.0 / p)))
        pts_x.append(bx + rng.uniform(0.01, 0.055))
        pts_y.append(by + rng.uniform(0.01, 0.055))

    return arcs, np.array(pts_x), np.array(pts_y)


def _panel_f_contours_and_data(rng):
    # Central rounded diamond around Z (0, 0)
    a = 0.52
    p = 1.42
    theta = np.linspace(0.0, 2.0 * np.pi, 320)
    ct, st = np.cos(theta), np.sin(theta)
    dx = a * np.sign(ct) * (np.abs(ct) ** (2.0 / p))
    dy = a * np.sign(st) * (np.abs(st) ** (2.0 / p))

    # Four small corner pockets centered at (±0.8, ±0.8), radius 0.225
    r_corner = 0.225
    t = np.linspace(0.0, np.pi / 2.0, 80)
    corners = []
    for sx in (-1.0, 1.0):
        for sy in (-1.0, 1.0):
            cx = sx * (0.8 - r_corner * np.cos(t))
            cy = sy * (0.8 - r_corner * np.sin(t))
            corners.append((cx, cy))

    # Hollow amber-orange circles hugging inside the diamond + bottom-left corner row
    pts_x, pts_y = [], []

    # Top-left side of diamond
    s1 = np.linspace(0.08, 0.88, 11)
    for u in s1:
        pts_x.append(-0.49 + u * 0.42 + rng.normal(0.0, 0.010))
        pts_y.append(-0.07 + u * 0.43 + rng.normal(0.0, 0.010))

    # Top-right side of diamond
    s2 = np.linspace(0.10, 0.88, 10)
    for u in s2:
        pts_x.append(0.09 + u * 0.36 + rng.normal(0.0, 0.010))
        pts_y.append(0.35 - u * 0.28 + rng.normal(0.0, 0.010))

    # Bottom-left side of diamond
    s3 = np.linspace(0.06, 0.90, 12)
    for u in s3:
        pts_x.append(-0.48 + u * 0.44 + rng.normal(0.0, 0.010))
        pts_y.append(-0.08 - u * 0.34 + rng.normal(0.0, 0.010))

    # Bottom-right side of diamond
    s4 = np.linspace(0.15, 0.85, 7)
    for u in s4:
        pts_x.append(0.16 + u * 0.28 + rng.normal(0.0, 0.012))
        pts_y.append(-0.30 + u * 0.22 + rng.normal(0.0, 0.012))

    # Bottom-left corner pocket row near y = -0.62
    for xv in np.linspace(-0.79, -0.63, 6):
        pts_x.append(xv + rng.normal(0.0, 0.008))
        pts_y.append(-0.62 + rng.normal(0.0, 0.008))

    return (dx, dy), corners, np.array(pts_x), np.array(pts_y)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260934)
    cmap, bz_color, contour_color, scatter_e_color, scatter_f_color = _resolve_colors()

    fig = plt.figure(figsize=(5.84, 5.70), facecolor="#FFFFFF")

    # Exact square axes coordinates in figure-normalized units (AR = 5.84 / 5.70)
    ar_fig = 5.84 / 5.70
    w_ax = 0.330
    h_ax = w_ax * ar_fig  # visually exact square

    rect_c = [0.140, 0.568, w_ax, h_ax]
    rect_d = [0.140, 0.114, w_ax, h_ax]
    rect_e = [0.635, 0.568, w_ax, h_ax]
    rect_f = [0.635, 0.114, w_ax, h_ax]

    # --- Panel C (top-left) ---
    ax_c = fig.add_axes(rect_c)
    data_c, ext_c = _make_panel_c_data(rng)
    ax_c.imshow(
        data_c,
        origin="lower",
        extent=ext_c,
        cmap=cmap,
        vmin=0.0,
        vmax=0.96,
        interpolation="bilinear",
        zorder=1,
    )
    _style_axes(
        ax_c,
        ticks=[-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5],
        xticklabels=["", "-1.0", "", "0.0", "", "1.0", ""],
        yticklabels=["", "-1.0", "-0.5", "0.0", "0.5", "1.0", ""],
        lim=(-1.58, 1.58),
    )
    _draw_bz_and_center(ax_c, bz_color, "Γ", "M", bz_half=0.8, corner_offset=(0.05, 0.04), corner_size=10.5)
    ax_c.text(1.00, -1.30, r"$k_z = 0$", fontsize=10.5, ha="center", va="center", color="#111111", zorder=6)
    _draw_colorbar(fig, [rect_c[0] + w_ax + 0.015, rect_c[1] + 0.024, 0.018, 0.104], cmap)

    # --- Panel D (bottom-left) ---
    ax_d = fig.add_axes(rect_d)
    data_d, ext_d = _make_panel_d_data(rng)
    ax_d.imshow(
        data_d,
        origin="lower",
        extent=ext_d,
        cmap=cmap,
        vmin=0.0,
        vmax=0.96,
        interpolation="bilinear",
        zorder=1,
    )
    _style_axes(
        ax_d,
        ticks=[-1.5, -1.0, -0.5, 0.0, 0.5, 1.0],
        xticklabels=["", "-1.0", "-0.5", "0.0", "0.5", "1.0"],
        yticklabels=["", "-1.0", "-0.5", "0.0", "0.5", "1.0"],
        lim=(-1.58, 1.08),
    )
    _draw_bz_and_center(ax_d, bz_color, "Z", "A", bz_half=0.8, corner_offset=(0.025, 0.025), corner_size=9.5)
    ax_d.text(0.58, -1.32, r"$k_z = \pi$", fontsize=10.5, ha="center", va="center", color="#111111", zorder=6)
    _draw_colorbar(fig, [rect_d[0] + w_ax + 0.015, rect_d[1] + 0.024, 0.018, 0.104], cmap)

    # --- Panel E (top-right) ---
    ax_e = fig.add_axes(rect_e)
    arcs_e, ex_pts, ey_pts = _panel_e_contours_and_data(rng)
    for ax_pts, ay_pts in arcs_e:
        ax_e.plot(ax_pts, ay_pts, color=contour_color, linewidth=1.25, zorder=3)
    ax_e.scatter(
        ex_pts,
        ey_pts,
        s=17,
        facecolors="none",
        edgecolors=scatter_e_color,
        linewidths=0.75,
        zorder=4,
    )
    _style_axes(
        ax_e,
        ticks=[-1.0, -0.5, 0.0, 0.5, 1.0],
        xticklabels=["-1.0", "-0.5", "0.0", "0.5", "1.0"],
        yticklabels=["-1.0", "-0.5", "0.0", "0.5", "1.0"],
        lim=(-1.08, 1.08),
    )
    _draw_bz_and_center(ax_e, bz_color, "Γ", "M", bz_half=0.8, corner_offset=(0.025, 0.025), corner_size=9.8)
    ax_e.text(0.46, -0.94, r"$k_z = 0$", fontsize=10.5, ha="center", va="center", color="#111111", zorder=6)

    # --- Panel F (bottom-right) ---
    ax_f = fig.add_axes(rect_f)
    (fdx, fdy), corners_f, fx_pts, fy_pts = _panel_f_contours_and_data(rng)
    ax_f.plot(fdx, fdy, color=contour_color, linewidth=1.25, zorder=3)
    for cx, cy in corners_f:
        ax_f.plot(cx, cy, color=contour_color, linewidth=1.25, zorder=3)
    ax_f.scatter(
        fx_pts,
        fy_pts,
        s=17,
        facecolors="none",
        edgecolors=scatter_f_color,
        linewidths=0.75,
        zorder=4,
    )
    _style_axes(
        ax_f,
        ticks=[-1.0, -0.5, 0.0, 0.5, 1.0],
        xticklabels=["-1.0", "-0.5", "0.0", "0.5", "1.0"],
        yticklabels=["-1.0", "-0.5", "0.0", "0.5", "1.0"],
        lim=(-1.08, 1.08),
    )
    _draw_bz_and_center(ax_f, bz_color, "Z", "A", bz_half=0.8, corner_offset=(0.025, 0.025), corner_size=9.8)
    ax_f.text(-0.44, -0.94, r"$k_z = \pi$", fontsize=10.5, ha="center", va="center", color="#111111", zorder=6)

    # Panel labels (bold uppercase matching source positions)
    fig.text(0.064, rect_c[1] + h_ax + 0.022, "C", fontsize=12.5, fontweight="bold", ha="left", va="bottom", color="#111111")
    fig.text(0.064, rect_d[1] + h_ax + 0.022, "D", fontsize=12.5, fontweight="bold", ha="left", va="bottom", color="#111111")
    fig.text(0.562, rect_e[1] + h_ax + 0.022, "E", fontsize=12.5, fontweight="bold", ha="left", va="bottom", color="#111111")
    fig.text(0.562, rect_f[1] + h_ax + 0.022, "F", fontsize=12.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.16, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
