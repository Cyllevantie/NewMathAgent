# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
import matplotlib.patheffects as pe
from scipy.interpolate import PchipInterpolator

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


def _resolve_colors():
    """Return colors for the 3 populations (primordial, stellar, midmass) and accents."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact colors sampled from reference image
    default_prim = "#C29BAA"
    default_stel = "#EE9414"
    default_mid = "#7EC1CA"
    default_curve = "#FFFFFF"
    default_epoch = "#9A9A9A"

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        c1 = matplotlib.colors.to_hex(cm(0.22))
        c2 = matplotlib.colors.to_hex(cm(0.55))
        c3 = matplotlib.colors.to_hex(cm(0.84))
        return c1, c2, c3, "#FFFFFF", "#B8B8B8", True

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return pal[0], pal[1], pal[2], "#FFFFFF", "#B8B8B8", True
        if len(pal) == 2:
            return pal[0], pal[1], pal[0], "#FFFFFF", "#B8B8B8", True
        if len(pal) == 1:
            return pal[0], "#F5D061", "#70E0EF", "#FFFFFF", "#B8B8B8", True

    return default_prim, default_stel, default_mid, default_curve, default_epoch, False


def _smooth_curve(pts, n=300):
    """Smooth parametric PCHIP interpolation in (logM, logz) space."""
    arr = np.asarray(pts, dtype=float)
    segs = np.hypot(np.diff(arr[:, 0]), np.diff(arr[:, 1]))
    t = np.concatenate([[0.0], np.cumsum(segs)])
    t_dense = np.linspace(0.0, t[-1], n)
    fx = PchipInterpolator(t, arr[:, 0])
    fy = PchipInterpolator(t, arr[:, 1])
    return fx(t_dense), fy(t_dense)


def _plot_with_gap(ax, x, y, gap_idx, **kwargs):
    """Plot a smooth curve with clean gaps given list of (i0, i1) slices to omit."""
    mask = np.ones(len(x), dtype=bool)
    for i0, i1 in gap_idx:
        mask[i0:i1] = False
    x_plot = np.where(mask, x, np.nan)
    y_plot = np.where(mask, y, np.nan)
    ax.plot(x_plot, y_plot, **kwargs)


def _jitter_colors(hex_color, n, rng, dark=0.55, light=1.18):
    """Create natural intensity variation on a black canvas matching alpha stacking."""
    base = np.array(matplotlib.colors.to_rgb(hex_color))
    s = rng.uniform(dark, light, size=n)[:, None]
    rgb = np.clip(base[None, :] * s, 0.0, 1.0)
    return rgb


def _tangent_angle_deg(x, y, idx, ax_aspect_ratio):
    """Compute true screen-space tangent angle (degrees) along curve in data coords."""
    i0 = max(0, idx - 6)
    i1 = min(len(x) - 1, idx + 6)
    dx = (x[i1] - x[i0]) * ax_aspect_ratio
    dy = y[i1] - y[i0]
    ang = np.degrees(np.arctan2(dy, dx))
    if ang > 90:
        ang -= 180
    elif ang < -90:
        ang += 180
    return float(ang)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_prim, c_stel, c_mid, c_curve, c_epoch, recolored = _resolve_colors()
    rng = np.random.default_rng(20260836)

    # Exact reference pixel mapping: W=1030, H=1049, AR=0.9819
    W, H = 1030.0, 1049.0
    fig_w = 8.0
    fig_h = fig_w * (H / W)

    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#000000")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#000000")

    # Pixel-to-log10 mapping from reference ticks:
    # x_px(logM) = 164.0 + 122.6 * (logM - 1.0)
    # y_px(logz) = 704.5 - 201.75 * logz
    def px_to_logm(x_px):
        return 1.0 + (x_px - 164.0) / 122.6

    def py_to_logz(y_px):
        return (704.5 - y_px) / 201.75

    xmin, xmax = px_to_logm(0.0), px_to_logm(W)
    ymin, ymax = py_to_logz(H), py_to_logz(0.0)
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)
    ax.set_axis_off()

    # Solid black background patch covering full figure to lock aspect ratio under tight bbox
    ax.add_patch(Rectangle((xmin, ymin), xmax - xmin, ymax - ymin,
                           facecolor="#000000", edgecolor="none", zorder=0))

    # ------------------------------------------------------------------
    # 1. Three synthetic scatter populations (matching density & envelope)
    # ------------------------------------------------------------------
    # A) Primordial (原初) — dense dusty rose top-left cloud
    n_p1 = 12500
    lm_p1 = rng.normal(1.02, 0.66, n_p1)
    lz_p1 = rng.uniform(1.30, 3.55, n_p1) + rng.normal(0.0, 0.25, n_p1)
    keep_p1 = (lm_p1 > -0.25) & (lm_p1 < 2.65) & (lz_p1 > 0.72) & (lz_p1 < 3.52)
    lm_p1, lz_p1 = lm_p1[keep_p1], lz_p1[keep_p1]

    n_p2 = 7500
    lm_p2 = rng.normal(1.18, 0.74, n_p2)
    lz_p2 = rng.normal(2.22, 0.92, n_p2)
    keep_p2 = (lm_p2 > -0.18) & (lm_p2 < 3.15) & (lz_p2 > 0.25) & (lz_p2 < 3.52)
    lm_p2, lz_p2 = lm_p2[keep_p2], lz_p2[keep_p2]

    # Sparser veil extending into middle-left and slightly rightward
    n_p3 = 2600
    lm_p3 = rng.normal(1.72, 0.76, n_p3)
    lz_p3 = rng.normal(1.15, 0.66, n_p3)
    keep_p3 = (lm_p3 > 0.05) & (lm_p3 < 3.65) & (lz_p3 > -0.05) & (lz_p3 < 2.68)
    lm_p3, lz_p3 = lm_p3[keep_p3], lz_p3[keep_p3]

    # Dense top-edge band under z=1000..3000
    n_p4 = 1600
    lm_p4 = rng.uniform(-0.15, 2.38, n_p4)
    lz_p4 = rng.uniform(2.82, 3.50, n_p4)

    lm_prim = np.concatenate([lm_p1, lm_p2, lm_p3, lm_p4])
    lz_prim = np.concatenate([lz_p1, lz_p2, lz_p3, lz_p4])
    prob_keep = np.clip(1.14 - 0.30 * np.maximum(lm_prim - 1.55, 0.0), 0.14, 1.0)
    sel_p = rng.random(len(lm_prim)) < prob_keep
    lm_prim, lz_prim = lm_prim[sel_p], lz_prim[sel_p]
    col_prim = _jitter_colors(c_prim, len(lm_prim), rng, dark=0.62, light=1.18)
    s_prim = rng.uniform(2.0, 5.2, len(lm_prim))
    ax.scatter(lm_prim, lz_prim, s=s_prim, c=col_prim, alpha=0.72 if not recolored else 0.80,
               edgecolors="none", linewidths=0, rasterized=True, zorder=1)

    # B) Intermediate-mass (中等质量) — flat top cut at z=20 (logz=1.301)
    n_m1 = 9800
    lm_m1 = rng.uniform(2.28, 3.88, n_m1) + rng.normal(0.0, 0.08, n_m1)
    lz_m1 = 1.301 - np.abs(rng.normal(0.0, 0.35, n_m1))
    keep_m1 = (lm_m1 > 2.24) & (lz_m1 > 0.15) & (lz_m1 <= 1.305)
    lm_m1, lz_m1 = lm_m1[keep_m1], lz_m1[keep_m1]

    n_m2 = 4800
    lm_m2 = rng.uniform(2.30, 5.00, n_m2)
    lz_m2 = 1.301 - np.abs(rng.normal(0.0, 0.56, n_m2))
    keep_m2 = (lz_m2 > -0.15) & (lz_m2 <= 1.305)
    lm_m2, lz_m2 = lm_m2[keep_m2], lz_m2[keep_m2]

    # Long faint right tail stretching to logM ~ 6.3
    n_m3 = 2200
    lm_m3 = rng.exponential(0.92, n_m3) + 2.95
    lz_m3 = 1.301 - rng.exponential(0.38, n_m3)
    keep_m3 = (lm_m3 < 6.45) & (lz_m3 > -0.45) & (lz_m3 <= 1.302)
    lm_m3, lz_m3 = lm_m3[keep_m3], lz_m3[keep_m3]

    # Sparse inner bridge slightly left/below core
    n_m4 = 1400
    lm_m4 = rng.normal(2.95, 0.55, n_m4)
    lz_m4 = rng.normal(0.50, 0.32, n_m4)
    keep_m4 = (lm_m4 > 2.15) & (lm_m4 < 4.50) & (lz_m4 > -0.25) & (lz_m4 <= 1.302)
    lm_m4, lz_m4 = lm_m4[keep_m4], lz_m4[keep_m4]

    lm_mid = np.concatenate([lm_m1, lm_m2, lm_m3, lm_m4])
    lz_mid = np.concatenate([lz_m1, lz_m2, lz_m3, lz_m4])
    p_mid = np.clip(1.0 - 0.16 * np.maximum(lm_mid - 3.3, 0.0), 0.18, 1.0)
    sel_m = rng.random(len(lm_mid)) < p_mid
    lm_mid, lz_mid = lm_mid[sel_m], lz_mid[sel_m]
    col_mid = _jitter_colors(c_mid, len(lm_mid), rng, dark=0.56, light=1.18)
    s_mid = rng.uniform(1.8, 4.6, len(lm_mid))
    ax.scatter(lm_mid, lz_mid, s=s_mid, c=col_mid, alpha=0.68 if not recolored else 0.80,
               edgecolors="none", linewidths=0, rasterized=True, zorder=2)

    # C) Stellar (恒星级) — dense glowing orange column on lower-left (soft organic edges)
    n_s1 = 12000
    lm_s1 = rng.normal(0.86, 0.06, n_s1) + np.abs(rng.normal(0.0, 0.25, n_s1))
    lz_s1 = rng.normal(0.28, 0.36, n_s1)
    keep_s1 = (lm_s1 > 0.62) & (lm_s1 < 1.88) & (lz_s1 > -0.98) & (lz_s1 < 1.08)
    lm_s1, lz_s1 = lm_s1[keep_s1], lz_s1[keep_s1]
    # Organic top fade near z ~ 6..11 (no sharp flat cut)
    p_s1 = np.clip(1.0 - 1.8 * np.maximum(lz_s1 - 0.62, 0.0), 0.08, 1.0)
    sel_s1 = rng.random(len(lm_s1)) < p_s1
    lm_s1, lz_s1 = lm_s1[sel_s1], lz_s1[sel_s1]

    n_s2 = 4800
    lm_s2 = rng.normal(0.80, 0.06, n_s2) + rng.gamma(2.0, 0.19, n_s2)
    lz_s2 = rng.normal(0.02, 0.48, n_s2)
    keep_s2 = (lm_s2 > 0.64) & (lm_s2 < 2.10) & (lz_s2 > -1.08) & (lz_s2 < 0.96)
    lm_s2, lz_s2 = lm_s2[keep_s2], lz_s2[keep_s2]

    # Soft lower-left and lower-right tail
    n_s3 = 2000
    lm_s3 = rng.normal(1.24, 0.34, n_s3)
    lz_s3 = rng.normal(-0.35, 0.34, n_s3)
    keep_s3 = (lm_s3 > 0.68) & (lm_s3 < 2.18) & (lz_s3 > -1.10) & (lz_s3 < 0.55)
    lm_s3, lz_s3 = lm_s3[keep_s3], lz_s3[keep_s3]

    lm_stel = np.concatenate([lm_s1, lm_s2, lm_s3])
    lz_stel = np.concatenate([lz_s1, lz_s2, lz_s3])
    col_stel = _jitter_colors(c_stel, len(lm_stel), rng, dark=0.62, light=1.16)
    s_stel = rng.uniform(2.0, 4.9, len(lm_stel))
    ax.scatter(lm_stel, lz_stel, s=s_stel, c=col_stel, alpha=0.68 if not recolored else 0.84,
               edgecolors="none", linewidths=0, rasterized=True, zorder=3)

    # ------------------------------------------------------------------
    # 2. Epoch horizontal dashed reference lines (right side)
    # ------------------------------------------------------------------
    x_ep0, x_ep1 = px_to_logm(702.0), px_to_logm(992.0)
    ep_z = [
        (np.log10(1100.0), "微波背景辐射\n约 38 万年", 112.0),
        (np.log10(20.0),   "首批恒星形成\n3–5 亿年",  465.0),
        (np.log10(0.50),   "恒星系统形成\n约 46 亿年", 792.0),
    ]
    for lz_ep, ep_label, y_text_px in ep_z:
        ax.plot([x_ep0, x_ep1], [lz_ep, lz_ep], color=c_epoch,
                lw=2.0, linestyle=(0, (4.8, 3.0)), zorder=4)
        ax.text(px_to_logm(950.0), py_to_logz(y_text_px), ep_label,
                color="#EFEFEF", fontsize=11.5, ha="right", va="top",
                linespacing=1.35, zorder=6)

    # Vertical downward arrow showing universe age direction (explicit shaft + filled head)
    ax_arr = px_to_logm(976.0)
    y_arr_top = py_to_logz(104.0)
    y_arr_tip = py_to_logz(594.0)
    head_h = 18.0 / 201.75
    head_w = 6.5 / 122.6
    ax.plot([ax_arr, ax_arr], [y_arr_top, y_arr_tip + head_h * 0.75],
            color="#FFFFFF", lw=1.9, solid_capstyle="butt", zorder=8)
    ax.fill([ax_arr - head_w, ax_arr + head_w, ax_arr],
            [y_arr_tip + head_h, y_arr_tip + head_h, y_arr_tip],
            color="#FFFFFF", edgecolor="none", zorder=8)
    ax.text(px_to_logm(960.0), py_to_logz(614.0), "宇宙\n演化\n年龄",
            color="#FFFFFF", fontsize=11.0, ha="center", va="top",
            linespacing=1.22, zorder=8)

    # Screen-space aspect scale for exact curve-tangent text rotation:
    # 1 unit of logM occupies 122.6 px; 1 unit of logz occupies 201.75 px
    tangent_ratio = 122.6 / 201.75
    halo = [pe.withStroke(linewidth=2.6, foreground="#000000", alpha=0.88)]

    # ------------------------------------------------------------------
    # 3. Five sensitivity-horizon curves (solid & dashed white lines)
    # ------------------------------------------------------------------
    # 1) 地基阵列 (ET, dashed, leftmost tall peak at z ~ 95)
    pts_et = [
        (0.59, -1.10), (0.68, -0.82), (0.79, -0.45), (0.87, -0.10),
        (0.92, 0.25),  (0.96, 0.55),  (1.01, 0.85),  (1.06, 1.18),
        (1.11, 1.52),  (1.16, 1.80),  (1.25, 1.95),  (1.36, 1.98),
        (1.55, 1.88),  (1.85, 1.66),  (2.18, 1.40),  (2.50, 1.10),
        (2.85, 0.78),  (3.22, 0.42),  (3.55, 0.05),  (3.82, -0.35),
        (4.02, -0.75), (4.14, -1.10),
    ]
    et_x, et_y = _smooth_curve(pts_et, n=320)
    _plot_with_gap(ax, et_x, et_y, [(86, 130)], color=c_curve, lw=2.2,
                   linestyle=(0, (5.5, 2.8)), solid_capstyle="round", zorder=5)

    # 2) 地基干涉 (LIGO, dashed, smaller lower-left peak at z ~ 3.6)
    pts_ligo = [
        (0.91, -1.10), (1.03, -0.82), (1.18, -0.50), (1.33, -0.18),
        (1.48, 0.12),  (1.63, 0.38),  (1.78, 0.53),  (1.94, 0.56),
        (2.15, 0.50),  (2.42, 0.36),  (2.68, 0.14),  (2.94, -0.14),
        (3.18, -0.46), (3.36, -0.78), (3.47, -1.10),
    ]
    lg_x, lg_y = _smooth_curve(pts_ligo, n=260)
    _plot_with_gap(ax, lg_x, lg_y, [(52, 98)], color=c_curve, lw=2.2,
                   linestyle=(0, (5.5, 2.8)), solid_capstyle="round", zorder=5)

    # 3) 空间原子 (AEDGE, solid, highest peak at z ~ 1650)
    pts_aedge = [
        (3.79, -1.10), (3.76, -0.75), (3.66, -0.35), (3.50, 0.02),
        (3.30, 0.40),  (3.04, 0.78),  (2.74, 1.12),  (2.45, 1.38),
        (2.26, 1.56),  (2.22, 1.80),  (2.15, 2.15),  (2.04, 2.55),
        (1.96, 2.90),  (2.00, 3.16),  (2.12, 3.22),  (2.38, 3.14),
        (2.72, 3.00),  (3.08, 2.84),  (3.38, 2.70),  (3.68, 2.48),
        (3.92, 2.26),  (4.18, 2.00),  (4.45, 1.72),  (4.78, 1.38),
        (5.12, 1.00),  (5.45, 0.60),  (5.76, 0.20),  (6.02, -0.18),
        (6.22, -0.56), (6.30, -0.92), (6.30, -1.10),
    ]
    ae_x, ae_y = _smooth_curve(pts_aedge, n=420)
    _plot_with_gap(ax, ae_x, ae_y, [(248, 298)], color=c_curve, lw=2.8,
                   solid_capstyle="round", zorder=5)

    # 4) 千米原子 (AION-km, solid, mid peak at z ~ 29)
    pts_aion = [
        (2.56, -1.10), (2.72, -0.82), (2.92, -0.45), (3.08, -0.08),
        (3.17, 0.30),  (3.20, 0.68),  (3.18, 1.05),  (3.24, 1.36),
        (3.40, 1.47),  (3.62, 1.44),  (3.86, 1.34),  (4.14, 1.12),
        (4.42, 0.88),  (4.72, 0.62),  (5.04, 0.34),  (5.38, 0.05),
        (5.70, -0.22), (6.00, -0.48), (6.26, -0.74),
    ]
    ai_x, ai_y = _smooth_curve(pts_aion, n=320)
    _plot_with_gap(ax, ai_x, ai_y, [(166, 220)], color=c_curve, lw=2.8,
                   solid_capstyle="round", zorder=5)

    # 5) 空间干涉 (LISA, dashed, upper-right peak at z ~ 800)
    pts_lisa = [
        (4.35, -1.10), (4.35, -0.65), (4.42, -0.20), (4.44, 0.25),
        (4.36, 0.68),  (4.20, 1.10),  (4.02, 1.50),  (3.88, 1.90),
        (3.76, 2.30),  (3.69, 2.66),  (3.76, 2.86),  (3.96, 2.90),
        (4.25, 2.83),  (4.56, 2.71),  (4.90, 2.55),  (5.26, 2.36),
        (5.60, 2.18),  (5.96, 1.98),  (6.30, 1.80),
    ]
    li_x, li_y = _smooth_curve(pts_lisa, n=320)
    _plot_with_gap(ax, li_x, li_y, [(216, 268)], color=c_curve, lw=2.2,
                   linestyle=(0, (5.5, 2.8)), solid_capstyle="round", zorder=5)

    # ------------------------------------------------------------------
    # 4. Curve & population labels
    # ------------------------------------------------------------------
    ax.text(px_to_logm(482.0), py_to_logz(48.0), "原初",
            color=c_prim if recolored else "#CCA3B2", fontsize=14.5,
            ha="center", va="center", path_effects=halo, zorder=7)
    ax.text(px_to_logm(274.0), py_to_logz(845.0), "恒星级",
            color=c_stel if recolored else "#F59C1A", fontsize=14.5,
            ha="center", va="center", path_effects=halo, zorder=7)
    ax.text(px_to_logm(526.0), py_to_logz(626.0), "中等质量",
            color=c_mid if recolored else "#8BD0D9", fontsize=14.5,
            ha="center", va="center", path_effects=halo, zorder=7)

    # Exact screen-tangent rotated curve labels placed cleanly in their line gaps
    label_specs = [
        (et_x, et_y, 108, "地基阵列", 11.4),
        (lg_x, lg_y, 75,  "地基干涉", 11.4),
        (ae_x, ae_y, 273, "空间原子", 12.0),
        (ai_x, ai_y, 193, "千米原子", 11.5),
        (li_x, li_y, 242, "空间干涉", 11.8),
    ]
    for cx, cy, mid_i, txt, fs in label_specs:
        ang = _tangent_angle_deg(cx, cy, mid_i, tangent_ratio)
        ax.text(cx[mid_i], cy[mid_i], txt, color="#FFFFFF", fontsize=fs,
                ha="center", va="center", rotation=ang, rotation_mode="anchor",
                path_effects=halo, zorder=7)

    # ------------------------------------------------------------------
    # 5. Detached Nature-style L-spines, ticks, and axis titles
    # ------------------------------------------------------------------
    x_spine_y = py_to_logz(952.0)
    y_spine_x = px_to_logm(119.0)
    tick_len_x = 11.0 / 122.6   # 11 px leftward tick on y-axis
    tick_len_y = 11.0 / 201.75  # 11 px downward tick on x-axis

    # Y-spine from z=0.1 to z=1000
    ax.plot([y_spine_x, y_spine_x], [-1.0, 3.0], color="#FFFFFF", lw=1.25, zorder=6)
    y_ticks = [(-1.0, "0.1"), (0.0, "1"), (1.0, "10"), (2.0, "100"), (3.0, "1,000")]
    for lz, lab in y_ticks:
        ax.plot([y_spine_x - tick_len_x, y_spine_x], [lz, lz], color="#FFFFFF", lw=1.25, zorder=6)
        ax.text(y_spine_x - tick_len_x - 0.06, lz, lab, color="#FFFFFF",
                fontsize=12.5, ha="right", va="center", zorder=6)

    # X-spine from M=10^1 to M=10^6
    ax.plot([1.0, 6.0], [x_spine_y, x_spine_y], color="#FFFFFF", lw=1.25, zorder=6)
    for lm in range(1, 7):
        ax.plot([lm, lm], [x_spine_y - tick_len_y, x_spine_y], color="#FFFFFF", lw=1.25, zorder=6)
        ax.text(lm, x_spine_y - tick_len_y - 0.06, rf"$10^{{{lm}}}$", color="#FFFFFF",
                fontsize=12.5, ha="center", va="top", zorder=6)

    # Axis titles
    ax.text(px_to_logm(28.0), py_to_logz(492.0), r"红移, $z$", color="#FFFFFF",
            fontsize=14.0, ha="center", va="center", rotation=90, zorder=6)
    ax.text(px_to_logm(471.0), py_to_logz(1016.0), r"并合质量 ($M_{\odot}$)", color="#FFFFFF",
            fontsize=14.0, ha="center", va="center", zorder=6)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#000000")
    plt.close(fig)


if __name__ == "__main__":
    main()
