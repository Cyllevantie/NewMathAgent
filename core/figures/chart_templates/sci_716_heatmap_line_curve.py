# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.patches import FancyArrowPatch, Polygon, Circle, Ellipse, Arc, Wedge
import matplotlib.pyplot as plt
import numpy as np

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


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )


def _mix_with_white(color, factor):
    r, g, b = mcolors.to_rgb(color)
    return (
        r * (1.0 - factor) + factor,
        g * (1.0 - factor) + factor,
        b * (1.0 - factor) + factor,
    )


def _mix_colors(c1, c2, t):
    r1, g1, b1 = mcolors.to_rgb(c1)
    r2, g2, b2 = mcolors.to_rgb(c2)
    return (
        r1 + (r2 - r1) * t,
        g1 + (g2 - g1) * t,
        b1 + (b2 - b1) * t,
    )


def _get_colors():
    if _is_recolor_mode():
        cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
        if cmap_name and not (
            os.environ.get("NMA_FIG_PALETTE", "").strip()
            or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        ):
            cm = plt.get_cmap(cmap_name)
            pal = [mcolors.to_hex(cm(v)) for v in (0.12, 0.30, 0.50, 0.68, 0.85, 0.95)]
        else:
            raw = get_palette("auto")
            pal = [mcolors.to_hex(c) for c in raw]
            while len(pal) < 6:
                pal.extend(pal)
        c_warm = pal[0]
        c_cool1 = pal[1]
        c_cool2 = pal[2]
        c_cool3 = pal[3]
        c_bar = pal[4]
        c_accent = pal[5]
        return {
            "recolor": True,
            "bg_stage1": _mix_with_white(c_warm, 0.52),
            "bg_stage2a": _mix_with_white(c_cool1, 0.58),
            "bg_stage2b": _mix_with_white(c_cool2, 0.58),
            "bg_stage3": _mix_with_white(c_cool3, 0.52),
            "top_bar": c_bar,
            "top_text": _mix_colors(c_bar, "#000000", 0.35),
            "s33_fill": c_warm,
            "o17_lit1": c_cool3,
            "o17_lit2": c_cool1,
            "o17_lit3": c_cool2,
            "o17_new1": c_cool3,
            "o17_new2": c_cool2,
            "line_s33": _mix_with_white(c_warm, 0.25),
            "line_o17": _mix_colors(c_accent, "#000000", 0.28),
            "env_dash": _mix_colors(c_accent, "#000000", 0.38),
            "curve_grey": _mix_colors(c_accent, "#444444", 0.35),
            "glacier": _mix_colors(c_warm, "#3B281E", 0.42),
            "oxic_left": c_cool3,
            "oxic_right": _mix_with_white(c_cool3, 0.35),
            "anoxic": _mix_with_white(c_warm, 0.35),
        }
    return {
        "recolor": False,
        "bg_stage1": "#F8DFD6",
        "bg_stage2a": "#E3F2ED",
        "bg_stage2b": "#E4F3E1",
        "bg_stage3": "#D4ECF5",
        "top_bar": "#1179A0",
        "top_text": "#0B4D70",
        "s33_fill": "#DF6E68",
        "o17_lit1": "#87C7DC",
        "o17_lit2": "#6AB3B3",
        "o17_lit3": "#67AA92",
        "o17_new1": "#7EC6DE",
        "o17_new2": "#5FAD9E",
        "line_s33": "#E59D97",
        "line_o17": "#5C798E",
        "env_dash": "#123C59",
        "curve_grey": "#8C9190",
        "glacier": "#7A5236",
        "oxic_left": "#4DA3B8",
        "oxic_right": "#BCE0EA",
        "anoxic": "#F6CEC3",
    }


def _make_bg_strip(colors, width=1000):
    """Create a horizontal RGBA strip (4.0 -> 0.0 Ga left to right) matching the 4 stage bands."""
    ages = np.linspace(4.0, 0.0, width)
    rgb = np.ones((1, width, 3), dtype=float)

    c1 = np.array(mcolors.to_rgb(colors["bg_stage1"]))
    c2a = np.array(mcolors.to_rgb(colors["bg_stage2a"]))
    c2b = np.array(mcolors.to_rgb(colors["bg_stage2b"]))
    c3 = np.array(mcolors.to_rgb(colors["bg_stage3"]))
    white = np.array([1.0, 1.0, 1.0])

    # Stage I: 4.0 -> 2.40 Ga (warm peach band with soft fade in/out)
    w1 = np.zeros_like(ages)
    m_in = (ages <= 4.0) & (ages > 3.72)
    w1[m_in] = np.clip((4.0 - ages[m_in]) / 0.28, 0, 1) * 0.92
    m_mid = (ages <= 3.72) & (ages > 2.65)
    w1[m_mid] = 0.96 - 0.14 * np.cos((ages[m_mid] - 3.18) * np.pi / 0.54)
    m_out = (ages <= 2.65) & (ages > 2.38)
    w1[m_out] = np.clip((ages[m_out] - 2.38) / 0.27, 0, 1) * 0.85

    # Stage II-a: 2.44 -> 1.08 Ga (soft mint band)
    w2a = np.zeros_like(ages)
    m = (ages <= 2.44) & (ages > 2.20)
    w2a[m] = np.clip((2.44 - ages[m]) / 0.24, 0, 1) * 0.95
    m = (ages <= 2.20) & (ages > 1.28)
    w2a[m] = 0.92 + 0.08 * np.sin((ages[m] - 1.28) / 0.92 * np.pi)
    m = (ages <= 1.28) & (ages > 1.07)
    w2a[m] = np.clip((ages[m] - 1.07) / 0.21, 0, 1) * 0.90

    # Stage II-b: 1.07 -> 0.41 Ga (soft sage green band)
    w2b = np.zeros_like(ages)
    m = (ages <= 1.07) & (ages > 0.92)
    w2b[m] = np.clip((1.07 - ages[m]) / 0.15, 0, 1) * 0.95
    m = (ages <= 0.92) & (ages > 0.52)
    w2b[m] = 0.95
    m = (ages <= 0.52) & (ages > 0.40)
    w2b[m] = np.clip((ages[m] - 0.40) / 0.12, 0, 1) * 0.95

    # Stage III: 0.42 -> 0.0 Ga (soft sky cyan band)
    w3 = np.zeros_like(ages)
    m = (ages <= 0.44) & (ages > 0.30)
    w3[m] = np.clip((0.44 - ages[m]) / 0.14, 0, 1) * 0.96
    m = ages <= 0.30
    w3[m] = 0.92 - 0.30 * np.clip((0.12 - ages[m]) / 0.12, 0, 1)

    for i in range(width):
        col = white.copy()
        col = col * (1 - w1[i]) + c1 * w1[i]
        col = col * (1 - w2a[i]) + c2a * w2a[i]
        col = col * (1 - w2b[i]) + c2b * w2b[i]
        col = col * (1 - w3[i]) + c3 * w3[i]
        rgb[0, i] = np.clip(col, 0, 1)
    return rgb


def _draw_gradient_bar(ax, x_start, x_fade_end, x_end, y, height, color, zorder=4):
    """Draw a horizontal bar fading in from transparent on the left (older age) to solid on the right."""
    n = 120
    xs = np.linspace(x_start, x_end, n)
    rgb = mcolors.to_rgb(color)
    rgba = np.zeros((1, n, 4))
    rgba[0, :, :3] = rgb
    denom = max(x_start - x_fade_end, 1e-6)
    alphas = np.clip((x_start - xs) / denom, 0.0, 1.0)
    rgba[0, :, 3] = alphas
    # imshow with extent [left, right, bottom, top]
    ax.imshow(
        rgba,
        aspect="auto",
        extent=[x_start, x_end, y - height / 2, y + height / 2],
        origin="lower",
        zorder=zorder,
        interpolation="bilinear",
    )


def _generate_data():
    rng = np.random.default_rng(20210716)

    # ---- Red circles: literature Δ33S (x=age Ga, y=Δ33S ‰) ----
    s33_x, s33_y = [], []

    def add_s_cluster(age_c, spread, n, y_low, y_high, skew=0.0):
        xs = np.clip(rng.normal(age_c, spread, n), 0.0, 3.96)
        u = rng.random(n)
        if skew > 0:
            ys = y_low + (y_high - y_low) * (u ** skew)
        elif skew < 0:
            ys = y_high - (y_high - y_low) * (u ** (-skew))
        else:
            ys = rng.uniform(y_low, y_high, n)
        s33_x.extend(xs)
        s33_y.extend(ys)

    # Archean early sparse points
    add_s_cluster(3.92, 0.01, 4, -0.1, 0.15)
    add_s_cluster(3.84, 0.012, 16, -0.4, 1.6, skew=1.4)
    add_s_cluster(3.75, 0.015, 22, -0.6, 3.4, skew=1.5)
    add_s_cluster(3.71, 0.008, 12, -0.3, 3.1, skew=1.4)
    add_s_cluster(3.64, 0.01, 8, -0.2, 0.8)
    add_s_cluster(3.52, 0.016, 26, -1.3, 2.2, skew=1.3)
    add_s_cluster(3.49, 0.009, 28, -0.8, 6.2, skew=1.8)
    add_s_cluster(3.41, 0.012, 32, -1.2, 3.5, skew=1.3)
    add_s_cluster(3.32, 0.01, 20, -0.9, 4.3, skew=1.5)
    # 3.25 Ga tall spike to +14.2
    add_s_cluster(3.25, 0.006, 28, -0.9, 10.5, skew=1.6)
    s33_x.extend([3.252, 3.251, 3.250, 3.249])
    s33_y.extend([11.8, 12.6, 13.5, 14.3])
    add_s_cluster(3.20, 0.012, 30, -1.2, 3.6, skew=1.4)
    add_s_cluster(3.04, 0.014, 24, -0.9, 1.7)
    add_s_cluster(2.97, 0.012, 30, -1.8, 1.9)
    add_s_cluster(2.92, 0.016, 32, -1.6, 2.2)
    add_s_cluster(2.87, 0.012, 22, -1.2, 1.2)
    # Massive Late Archean flare (2.78 -> 2.40 Ga)
    add_s_cluster(2.77, 0.018, 42, -1.8, 3.6, skew=1.5)
    add_s_cluster(2.72, 0.022, 68, -2.1, 5.2, skew=1.6)
    add_s_cluster(2.67, 0.022, 95, -2.4, 7.6, skew=1.5)
    add_s_cluster(2.62, 0.018, 135, -2.5, 10.4, skew=1.45)
    add_s_cluster(2.58, 0.014, 140, -2.4, 10.2, skew=1.35)
    add_s_cluster(2.55, 0.012, 130, -2.2, 9.4, skew=1.35)
    add_s_cluster(2.51, 0.008, 150, -3.5, 13.6, skew=1.35)
    s33_x.extend([2.512, 2.510, 2.509, 2.511, 2.508, 2.513])
    s33_y.extend([-5.1, -4.3, -3.8, 11.5, 12.6, 13.4])
    add_s_cluster(2.47, 0.015, 78, -2.6, 7.8, skew=1.6)
    add_s_cluster(2.43, 0.014, 64, -2.1, 5.8, skew=1.7)
    add_s_cluster(2.38, 0.012, 42, -1.5, 8.8, skew=2.1)
    add_s_cluster(2.33, 0.014, 24, -0.8, 2.3, skew=1.8)
    add_s_cluster(2.26, 0.018, 26, -0.5, 4.1, skew=2.2)
    add_s_cluster(2.21, 0.012, 12, -0.3, 1.5)
    # Post-GOE flat baseline near 0
    for age_c, n in [
        (2.14, 10), (2.06, 12), (1.96, 14), (1.88, 12), (1.67, 8),
        (1.48, 10), (1.35, 12), (1.04, 10), (0.91, 8), (0.81, 8),
        (0.64, 12), (0.52, 8), (0.35, 12), (0.21, 10), (0.08, 12),
    ]:
        xs = np.clip(rng.normal(age_c, 0.025, n), 0.01, 2.2)
        ys = rng.normal(0.0, 0.09, n)
        s33_x.extend(xs)
        s33_y.extend(ys)

    s33_x = np.array(s33_x)
    s33_y = np.array(s33_y)

    # ---- Colored circles: literature Δ'17O (in right-axis units ‰, mapped via *12.5) ----
    lit_x, lit_y, lit_c = [], [], []

    def add_o_lit(age_c, spread, n, y_low, y_high, color_idx):
        xs = np.clip(rng.normal(age_c, spread, n), 0.0, 3.6)
        ys = rng.uniform(y_low, y_high, n)
        lit_x.extend(xs)
        lit_y.extend(ys)
        lit_c.extend([color_idx] * n)

    # Archean small clusters
    add_o_lit(3.41, 0.005, 10, -0.14, 0.03, 0)
    add_o_lit(3.21, 0.005, 12, -0.16, 0.05, 0)
    # Stage II-a clusters
    add_o_lit(2.41, 0.004, 14, -0.22, -0.02, 0)
    add_o_lit(2.31, 0.006, 22, -0.40, -0.08, 1)
    add_o_lit(2.26, 0.005, 14, -0.34, -0.07, 1)
    add_o_lit(2.16, 0.005, 12, -0.35, -0.08, 2)
    add_o_lit(2.10, 0.005, 16, -0.38, -0.05, 2)
    add_o_lit(2.02, 0.005, 22, -0.78, -0.18, 2)
    add_o_lit(1.95, 0.004, 12, -0.42, -0.18, 1)
    add_o_lit(1.68, 0.005, 16, -0.68, -0.25, 2)
    add_o_lit(1.62, 0.005, 14, -0.28, -0.08, 1)
    add_o_lit(1.45, 0.005, 12, -0.24, -0.06, 0)
    # Deep 1.40 Ga plunge
    add_o_lit(1.405, 0.004, 30, -1.04, -0.20, 2)
    # Stage II-b clusters
    add_o_lit(0.95, 0.004, 14, -0.38, -0.09, 0)
    add_o_lit(0.89, 0.004, 16, -0.42, -0.11, 1)
    add_o_lit(0.82, 0.005, 18, -0.44, -0.10, 2)
    add_o_lit(0.75, 0.005, 16, -0.38, -0.12, 1)
    add_o_lit(0.71, 0.004, 12, -0.34, -0.10, 0)
    # Deep 0.635 Ga Marinoan column extending to -1.56‰ (fading lighter downward!)
    n_mar = 42
    mar_x = np.clip(rng.normal(0.638, 0.004, n_mar), 0.625, 0.65)
    mar_y = np.linspace(-1.56, -0.06, n_mar) + rng.normal(0, 0.012, n_mar)
    lit_x.extend(mar_x)
    lit_y.extend(mar_y)
    lit_c.extend([3 if y < -0.68 else 2 for y in mar_y])
    add_o_lit(0.57, 0.005, 18, -0.46, -0.10, 1)
    add_o_lit(0.52, 0.006, 20, -0.44, -0.09, 2)
    add_o_lit(0.45, 0.008, 18, -0.34, -0.06, 1)
    # Stage III (0.41 -> 0 Ga)
    add_o_lit(0.36, 0.015, 22, -0.26, -0.02, 0)
    add_o_lit(0.28, 0.015, 20, -0.24, -0.01, 0)
    add_o_lit(0.20, 0.018, 22, -0.25, -0.02, 0)
    add_o_lit(0.11, 0.018, 24, -0.20, -0.02, 0)
    add_o_lit(0.03, 0.016, 28, -0.18, 0.05, 0)

    lit_x = np.array(lit_x)
    lit_y = np.array(lit_y)
    lit_c = np.array(lit_c)

    # ---- Colored squares: this study Δ'17O ----
    new_x, new_y, new_c = [], [], []

    def add_o_new(age_c, spread, n, y_low, y_high, color_idx):
        xs = np.clip(rng.normal(age_c, spread, n), 0.0, 2.0)
        ys = rng.uniform(y_low, y_high, n)
        new_x.extend(xs)
        new_y.extend(ys)
        new_c.extend([color_idx] * n)

    add_o_new(1.63, 0.004, 14, -0.28, -0.07, 1)
    add_o_new(1.40, 0.005, 16, -0.44, -0.15, 1)
    add_o_new(0.95, 0.004, 12, -0.30, -0.10, 0)
    add_o_new(0.89, 0.004, 16, -0.36, -0.11, 1)
    add_o_new(0.82, 0.005, 20, -0.38, -0.10, 1)
    add_o_new(0.75, 0.005, 16, -0.32, -0.10, 0)
    add_o_new(0.64, 0.004, 18, -0.36, -0.06, 0)
    add_o_new(0.58, 0.010, 28, -0.38, -0.06, 0)
    add_o_new(0.53, 0.012, 34, -0.42, -0.06, 1)
    add_o_new(0.47, 0.012, 26, -0.34, -0.06, 1)
    add_o_new(0.40, 0.012, 22, -0.24, -0.03, 0)
    add_o_new(0.32, 0.015, 24, -0.22, -0.01, 0)
    add_o_new(0.24, 0.015, 20, -0.20, -0.01, 0)
    add_o_new(0.16, 0.016, 20, -0.18, -0.02, 0)
    add_o_new(0.08, 0.015, 18, -0.16, -0.01, 0)
    add_o_new(0.01, 0.008, 12, -0.16, 0.04, 0)

    new_x = np.array(new_x)
    new_y = np.array(new_y)
    new_c = np.array(new_c)

    return s33_x, s33_y, lit_x, lit_y, lit_c, new_x, new_y, new_c


def _draw_stylized_icons(ax):
    """Draw clean, delicate vector silhouettes in panel c's oxic zone matching original positions."""
    ink = "#2E4046"

    # Tiny micro-rings / spheres (Proterozoic 2.2 - 1.7 Ga)
    for cx, cy, r in [(2.21, 0.90, 0.014), (2.11, 0.94, 0.012), (2.00, 0.87, 0.009)]:
        ax.add_patch(Ellipse((cx, cy), r * 2.1, r * 4.5, facecolor="#DCEFF4", edgecolor=ink, lw=0.65, zorder=6))

    # Small spiral coils (1.83, 1.37 Ga)
    for cx, cy, scale in [(1.83, 0.91, 1.0), (1.37, 0.88, 0.9)]:
        theta = np.linspace(0.3, 3.2 * np.pi, 60)
        rad = 0.0018 * theta * scale
        sx = cx + rad * np.cos(theta) * 1.15
        sy = cy + rad * np.sin(theta) * 2.6
        ax.plot(sx, sy, color=ink, lw=0.65, zorder=6)

    # Small waving filaments (1.66, 1.50, 1.25 Ga)
    xs_f = np.linspace(1.72, 1.58, 40)
    ys_f = 0.88 + 0.03 * np.sin((xs_f - 1.72) * 35)
    ax.plot(xs_f, ys_f, color=ink, lw=0.75, zorder=6)
    ax.add_patch(Ellipse((1.65, 0.91), 0.035, 0.045, facecolor="#D6EDE6", edgecolor=ink, lw=0.55, zorder=5))

    # Curved segmented bean (1.48 Ga)
    ang = np.linspace(-0.4, 2.5, 20)
    bx = 1.48 + 0.018 * np.cos(ang)
    by = 0.90 + 0.048 * np.sin(ang)
    ax.plot(bx, by, color="#F2C8B6", lw=3.8, solid_capstyle="round", zorder=5)
    ax.plot(bx, by, color=ink, lw=0.65, solid_capstyle="round", zorder=6)

    # Tiny crescent ring (1.27 Ga)
    ax.add_patch(Arc((1.27, 0.89), 0.05, 0.09, angle=20, theta1=0, theta2=250, color=ink, lw=0.8, zorder=6))
    # Small blue U-arc (1.10 Ga)
    ax.add_patch(Arc((1.10, 0.88), 0.06, 0.09, angle=0, theta1=160, theta2=380, color="#2E7FB8", lw=2.2, zorder=6))
    ax.add_patch(Arc((1.10, 0.88), 0.06, 0.09, angle=0, theta1=160, theta2=380, color=ink, lw=0.55, zorder=7))

    # Wavy dark frond/kelp stalks (0.98, 0.90, 0.78 Ga)
    for dx in (-0.012, 0.0, 0.012):
        ys_k = np.linspace(0.76, 0.94, 15)
        xs_k = 0.90 + dx + 0.008 * np.sin((ys_k - 0.76) * 18)
        ax.plot(xs_k, ys_k, color="#27413D", lw=1.1, zorder=6)
    # Fan cluster (0.78 Ga)
    for ang_deg in np.linspace(-30, 30, 9):
        rad = np.deg2rad(ang_deg)
        x_tip = 0.77 + 0.055 * np.sin(rad)
        y_tip = 0.76 + 0.21 * np.cos(rad)
        ax.plot([0.77, x_tip], [0.76, y_tip], color="#1D5E2A", lw=1.5, solid_capstyle="round", zorder=6)
        ax.plot([0.77, x_tip], [0.76, y_tip], color="#0E3015", lw=0.35, zorder=7)

    # Stacked vase/cone (0.64 Ga)
    vase_x = [0.665, 0.652, 0.618, 0.608, 0.625, 0.648, 0.665]
    vase_y = [0.71, 0.85, 0.96, 0.93, 0.83, 0.70, 0.71]
    ax.add_patch(Polygon(list(zip(vase_x, vase_y)), closed=True, facecolor="#E8885C", edgecolor=ink, lw=0.65, zorder=6))
    for vy in (0.76, 0.81, 0.86, 0.91):
        ax.plot([0.628, 0.655], [vy, vy + 0.015], color="#9D4B28", lw=0.65, zorder=7)

    # Segmented oval carapace (0.45 Ga)
    cx, cy = 0.445, 0.69
    ax.add_patch(Ellipse((cx, cy), 0.125, 0.30, angle=26, facecolor="#E5E9EC", edgecolor=ink, lw=0.75, zorder=6))
    for i in range(-4, 5):
        dy = i * 0.025
        ax.plot(
            [cx - 0.048 + dy * 0.45, cx + 0.048 + dy * 0.45],
            [cy + dy - 0.012, cy + dy + 0.012],
            color="#4C585D",
            lw=0.65,
            zorder=7,
        )
    ax.plot([cx - 0.012, cx + 0.032], [cy - 0.13, cy + 0.13], color=ink, lw=0.8, zorder=7)

    # Streamlined swimmer silhouette (0.16 Ga)
    fx = [0.27, 0.23, 0.16, 0.09, 0.04, 0.02, 0.06, 0.13, 0.21, 0.27]
    fy = [0.64, 0.67, 0.56, 0.38, 0.24, 0.16, 0.26, 0.36, 0.48, 0.64]
    ax.add_patch(Polygon(list(zip(fx, fy)), closed=True, facecolor="#E4E7E0", edgecolor=ink, lw=0.75, zorder=6))
    # Tail fin
    tx = [0.06, 0.015, 0.045, 0.065]
    ty = [0.28, 0.20, 0.14, 0.22]
    ax.add_patch(Polygon(list(zip(tx, ty)), closed=True, facecolor="#CED6C8", edgecolor=ink, lw=0.6, zorder=5))
    # Lateral stripes
    for off in (-0.012, 0.0, 0.012):
        ax.plot([0.23, 0.08], [0.58 + off, 0.30 + off], color="#7C8E7A", lw=0.8, zorder=7)
    # Eye dot
    ax.add_patch(Circle((0.258, 0.625), 0.008, facecolor="#243033", zorder=8))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    colors = _get_colors()
    bg_strip = _make_bg_strip(colors)

    # Exact aspect ratio of reference: 2156 / 1951 = 1.10507
    fig_w, fig_h = 8.84, 8.00
    fig = plt.figure(figsize=(fig_w, fig_h), dpi=240, facecolor="#FFFFFF")

    # White corner anchors to lock aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", color="#FFFFFF", fontsize=1)
    fig.text(0.998, 0.998, ".", color="#FFFFFF", fontsize=1)

    left = 0.062
    width = 0.872

    # Three panels vertically stacked
    ax_a = fig.add_axes([left, 0.768, width, 0.214])
    ax_b = fig.add_axes([left, 0.278, width, 0.464])
    ax_c = fig.add_axes([left, 0.056, width, 0.198])

    # Panel labels a, b, c
    fig.text(0.008, 0.980, "a", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.008, 0.742, "b", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")
    fig.text(0.008, 0.253, "c", fontsize=12.5, fontweight="bold", va="top", ha="left", color="#111111")

    # =========================================================================
    # PANEL A: Atmospheric O2 evolution schematic
    # =========================================================================
    ax_a.set_xlim(4.0, 0.0)
    ax_a.set_ylim(0.0, 1.09)
    ax_a.imshow(bg_strip, extent=[4.0, 0.0, 0.0, 1.09], aspect="auto", zorder=0, interpolation="bilinear")

    # Top horizontal evolution bars (generalized, desensitized labels)
    bar_col = colors["top_bar"]
    txt_col = colors["top_text"]
    _draw_gradient_bar(ax_a, 3.16, 2.75, 0.0, 0.818, 0.032, bar_col, zorder=3)
    ax_a.text(3.08, 0.854, "产氧过程", fontsize=8.8, color=txt_col, ha="center", va="bottom")

    _draw_gradient_bar(ax_a, 2.02, 1.65, 0.0, 0.888, 0.032, bar_col, zorder=3)
    ax_a.text(2.26, 0.854, "复杂演化阶段", fontsize=8.8, color=txt_col, ha="center", va="bottom")

    _draw_gradient_bar(ax_a, 0.68, 0.50, 0.0, 0.954, 0.032, bar_col, zorder=3)
    ax_a.text(0.84, 0.920, "宏体群落", fontsize=8.8, color=txt_col, ha="center", va="bottom")

    _draw_gradient_bar(ax_a, 0.45, 0.28, 0.0, 1.020, 0.032, bar_col, zorder=3)
    ax_a.text(0.56, 0.986, "陆表群落", fontsize=8.8, color=txt_col, ha="center", va="bottom")

    # Glaciation vertical gradient bands (Sturtian & Marinoan)
    glac_rgb = mcolors.to_rgb(colors["glacier"])
    ys_g = np.linspace(0, 1, 100).reshape(-1, 1)
    # Strong in lower 45%, fading upward toward y=0.72
    alpha_g = np.clip((0.72 - ys_g) / 0.36, 0.0, 1.0) * 0.72
    rgba_g = np.zeros((100, 2, 4))
    rgba_g[:, :, :3] = glac_rgb
    rgba_g[:, :, 3] = alpha_g
    ax_a.imshow(rgba_g, extent=[0.715, 0.665, 0.0, 0.76], aspect="auto", origin="lower", zorder=1)
    ax_a.imshow(rgba_g, extent=[0.652, 0.635, 0.0, 0.76], aspect="auto", origin="lower", zorder=1)
    ax_a.text(0.690, 0.045, "低温期 I", rotation=90, fontsize=6.9, color="#FFFFFF", ha="center", va="bottom", fontweight="bold", zorder=6)
    ax_a.text(0.614, 0.045, "低温期 II", rotation=90, fontsize=6.9, color="#2A2A2A", ha="center", va="bottom", zorder=6)

    # Thick grey atmospheric pO2 curve
    cg = colors["curve_grey"]
    # 4.0 -> 2.95 Ga low baseline (fading transition 3.15 -> 2.95)
    ax_a.plot([4.0, 3.05], [0.068, 0.068], color=cg, lw=8.0, solid_capstyle="butt", zorder=3)
    # Soft gradient step up from 3.15 to 2.95 Ga
    n_step = 40
    xs_st = np.linspace(3.15, 2.90, n_step)
    rgba_st = np.zeros((1, n_step, 4))
    rgba_st[0, :, :3] = mcolors.to_rgb(cg)
    rgba_st[0, :, 3] = np.clip((3.15 - xs_st) / 0.25, 0.0, 1.0)
    ax_a.imshow(rgba_st, extent=[3.15, 2.90, 0.098, 0.168], aspect="auto", zorder=3)
    ax_a.plot([2.90, 2.43], [0.133, 0.133], color=cg, lw=8.0, solid_capstyle="butt", zorder=3)

    # Transient upward arrows ("whiffs") before GOE
    for ax_x, y_top, ls in [(2.71, 0.275, ":"), (2.61, 0.240, ":"), (2.50, 0.365, "-")]:
        ax_a.add_patch(FancyArrowPatch(
            (ax_x, 0.155), (ax_x, y_top),
            arrowstyle="-|>,head_length=5,head_width=3.2",
            color=cg, lw=1.7, linestyle=ls, zorder=4,
        ))

    # GOE rise (2.43 -> 2.02 Ga)
    gx = np.linspace(2.43, 2.02, 80)
    gy = 0.133 + 0.295 * (1.0 - np.exp(-(2.43 - gx) * 11.0))
    ax_a.plot(gx, gy, color=cg, lw=2.8, solid_capstyle="round", zorder=4)

    # Dotted overshoot arch during GOE (2.28 -> 2.05 Ga)
    ax_arch = np.linspace(2.29, 2.04, 60)
    ay_arch = 0.43 + 0.29 * np.sin((2.29 - ax_arch) / 0.25 * np.pi)
    ax_a.plot(ax_arch, ay_arch, color="#A8AEAC", lw=4.2, ls=(0, (0.9, 0.65)), zorder=3)
    # Two downward dotted arrows
    for dx, y1, y2 in [(2.24, 0.41, 0.22), (2.10, 0.41, 0.22)]:
        ax_a.add_patch(FancyArrowPatch(
            (dx, y1), (dx, y2),
            arrowstyle="-|>,head_length=4.8,head_width=3.0",
            color="#9FA5A3", lw=1.6, linestyle=":", zorder=4,
        ))
    ax_a.text(2.22, 0.145, "氧化跃迁", fontsize=8.8, color="#1D1D1D", ha="center", va="center")

    # Proterozoic box (2.02 -> 0.81 Ga) with soft upward gradient uncertainty plume
    ax_a.add_patch(mpatches.Rectangle((0.81, 0.355), 1.21, 0.125, facecolor=cg, edgecolor="none", zorder=4))
    ys_p = np.linspace(0.475, 0.645, 50).reshape(-1, 1)
    rgba_p = np.zeros((50, 2, 4))
    rgba_p[:, :, :3] = mcolors.to_rgb(cg)
    rgba_p[:, :, 3] = np.clip((0.645 - ys_p) / 0.17, 0.0, 1.0) ** 1.35 * 0.72
    ax_a.imshow(rgba_p, extent=[2.02, 0.81, 0.475, 0.645], aspect="auto", origin="lower", zorder=2)

    # Small upward arrows inside Proterozoic uncertainty band
    for ux in (1.99, 1.79, 1.56, 1.39, 1.09):
        ax_a.add_patch(FancyArrowPatch(
            (ux, 0.475), (ux, 0.585),
            arrowstyle="-|>,head_length=4.5,head_width=2.8",
            color="#7E8382", lw=1.35, zorder=5,
        ))
    ax_a.text(0.895, 0.415, "中期跃迁", fontsize=7.8, color="#1A1A1A", ha="center", va="center", zorder=6)

    # Neoproterozoic / NOE step-up & POE plateau (0.81 -> 0.40 Ga)
    nx = np.array([0.81, 0.80, 0.78, 0.75, 0.71, 0.66, 0.59, 0.52, 0.45, 0.40])
    ny = np.array([0.415, 0.515, 0.585, 0.582, 0.520, 0.495, 0.495, 0.495, 0.495, 0.515])
    ax_a.plot(nx, ny, color=cg, lw=5.6, solid_capstyle="round", solid_joinstyle="round", zorder=4)
    # Three tiny upward arrows around 0.62 - 0.52 Ga
    for ux in (0.625, 0.578, 0.530):
        ax_a.add_patch(FancyArrowPatch(
            (ux, 0.515), (ux, 0.610),
            arrowstyle="-|>,head_length=3.6,head_width=2.3",
            color="#A0A5A4", lw=1.0, zorder=5,
        ))
    ax_a.text(0.475, 0.435, "后期跃迁", fontsize=8.0, color="#1A1A1A", ha="center", va="center", zorder=6)

    # Phanerozoic rise (0.40 -> 0.0 Ga)
    px = np.array([0.40, 0.37, 0.33, 0.275, 0.23, 0.17, 0.08, 0.0])
    py = np.array([0.515, 0.615, 0.635, 0.710, 0.665, 0.665, 0.688, 0.682])
    ax_a.plot(px, py, color=cg, lw=6.0, solid_capstyle="round", solid_joinstyle="round", zorder=4)

    # Y-axes ticks & labels (left: log[pO2 (atm)], right: pO2 (PAL))
    ax_a.set_yticks([0.068, 0.215, 0.415, 0.625, 0.818])
    ax_a.set_yticklabels(["−14", "−7", "−3", "−1", "1"], fontsize=8.6)
    ax_a.set_ylabel(r"$\log[p_{\mathrm{O}_2}\ (\mathrm{atm})]$", fontsize=9.8, labelpad=4)
    ax_a.tick_params(axis="x", bottom=False, top=False, labelbottom=False)
    ax_a.tick_params(axis="y", direction="out", length=3.5, width=0.8)

    ax_a_r = ax_a.twinx()
    ax_a_r.set_ylim(0.0, 1.09)
    ax_a_r.set_yticks([0.075, 0.180, 0.265, 0.475, 0.682])
    ax_a_r.set_yticklabels([r"$10^{-13}$", r"$10^{-7}$", r"$10^{-4}$", r"$10^{-2}$", r"$10^{0}$"], fontsize=8.2)
    ax_a_r.set_ylabel(r"$p_{\mathrm{O}_2}\ (\mathrm{PAL})$", fontsize=9.8, rotation=270, labelpad=15)
    ax_a_r.tick_params(axis="y", direction="out", length=3.5, width=0.8)
    for sp in ("top", "bottom", "left"):
        ax_a_r.spines[sp].set_visible(False)

    for sp in ("top", "left", "right", "bottom"):
        ax_a.spines[sp].set_linewidth(0.75)
        ax_a.spines[sp].set_color("#333333")
    ax_a_r.spines["right"].set_linewidth(0.75)
    ax_a_r.spines["right"].set_color("#333333")

    # Axis break ticks "//" on left and right spines of panel a
    for bx in (0.0, 1.0):
        for by in (0.125, 0.305):
            ax_a.plot([bx - 0.008, bx + 0.008], [by - 0.012, by + 0.004],
                      transform=ax_a.transAxes, color="#FFFFFF", lw=3.0, clip_on=False, zorder=10)
            ax_a.plot([bx - 0.008, bx + 0.008], [by - 0.005, by + 0.011],
                      transform=ax_a.transAxes, color="#222222", lw=0.85, clip_on=False, zorder=11)
            ax_a.plot([bx - 0.008, bx + 0.008], [by - 0.020, by - 0.004],
                      transform=ax_a.transAxes, color="#222222", lw=0.85, clip_on=False, zorder=11)

    # =========================================================================
    # PANEL B: Dual-axis Δ33S and Δ'17O scatter plot
    # =========================================================================
    ax_b.set_xlim(4.0, 0.0)
    ax_b.set_ylim(-20.0, 15.0)
    ax_b.imshow(bg_strip, extent=[4.0, 0.0, -20.0, 15.0], aspect="auto", zorder=0, interpolation="bilinear")

    # Horizontal reference lines
    ax_b.axhline(0.0, color=colors["line_s33"], lw=0.85, zorder=2)
    ax_b.plot([3.52, 0.0], [-2.5, -2.5], color=colors["line_o17"], lw=0.85, zorder=2)
    ax_b.text(3.55, -2.5, "−0.2‰", fontsize=8.5, color="#222222", ha="right", va="center", zorder=5)

    # Generate & plot synthetic data matching exact Nature figure density & clusters
    s33_x, s33_y, lit_x, lit_y, lit_c, new_x, new_y, new_c = _generate_data()

    # 1. Literature Δ33S (red circles with thin white edge)
    ax_b.scatter(
        s33_x, s33_y,
        s=19, facecolor=colors["s33_fill"], edgecolor="#FFFFFF",
        linewidths=0.42, alpha=0.96, zorder=4,
    )

    # 2. Literature Δ'17O (right-axis values mapped via *12.5 to left-axis)
    o_cols = [
        colors["o17_lit1"],
        colors["o17_lit2"],
        colors["o17_lit3"],
        "#DAE5E2",  # pale faded points at deep Marinoan bottom
    ]
    for ci in (3, 2, 1, 0):
        mask = lit_c == ci
        ec = "#788582" if ci == 3 else "#2D3D40"
        ax_b.scatter(
            lit_x[mask], lit_y[mask] * 12.5,
            s=17, facecolor=o_cols[ci], edgecolor=ec,
            linewidths=0.42, alpha=0.94, zorder=5,
        )

    # Open white circle at (0.0, -0.38‰) matching original
    ax_b.scatter([0.005], [-0.38 * 12.5], s=19, facecolor="#FFFFFF", edgecolor="#222222", linewidths=0.75, zorder=6)

    # 3. This study Δ'17O (colored squares with crisp dark edge)
    n_cols = [colors["o17_new1"], colors["o17_new2"]]
    for ci in (1, 0):
        mask = new_c == ci
        ax_b.scatter(
            new_x[mask], new_y[mask] * 12.5,
            s=23, marker="s", facecolor=n_cols[ci], edgecolor="#253438",
            linewidths=0.48, alpha=0.95, zorder=6,
        )

    # Dashed dark-blue envelope curve & arrows ①, ②, ③
    dc = colors["env_dash"]
    ax_b.add_patch(FancyArrowPatch(
        (3.12, -3.05), (2.74, -3.05),
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color=dc, lw=1.05, linestyle=(0, (3.2, 2.2)), zorder=7,
    ))

    # Segment 1 (GOE plunge -> ①)
    x_seg1 = np.array([2.55, 2.48, 2.38, 2.22, 2.13, 2.075])
    y_seg1 = np.array([-2.8, -3.7, -5.2, -5.7, -7.2, -10.4])
    ax_b.plot(x_seg1[:-1], y_seg1[:-1], color=dc, lw=1.15, ls=(0, (3.2, 2.2)), zorder=7)
    ax_b.add_patch(FancyArrowPatch(
        (x_seg1[-2], y_seg1[-2]), (x_seg1[-1], y_seg1[-1]),
        arrowstyle="-|>,head_length=5.0,head_width=2.8",
        color=dc, lw=1.15, linestyle=(0, (3.2, 2.2)), zorder=7,
    ))

    # Segment 2 (Mid-Proterozoic trough -> rise ②)
    x_seg2 = np.array([2.05, 1.80, 1.46, 1.38, 1.28, 1.17, 1.07])
    y_seg2 = np.array([-10.5, -12.0, -13.9, -13.8, -11.6, -8.5, -5.4])
    ax_b.plot(x_seg2[:-1], y_seg2[:-1], color=dc, lw=1.15, ls=(0, (3.2, 2.2)), zorder=7)
    ax_b.add_patch(FancyArrowPatch(
        (x_seg2[-2], y_seg2[-2]), (x_seg2[-1], y_seg2[-1]),
        arrowstyle="-|>,head_length=5.0,head_width=2.8",
        color=dc, lw=1.15, linestyle=(0, (3.2, 2.2)), zorder=7,
    ))

    # Segment 3 (Neoproterozoic -> Phanerozoic recovery ③)
    x_seg3 = np.array([1.06, 0.85, 0.62, 0.54, 0.43, 0.34, 0.04])
    y_seg3 = np.array([-5.3, -6.5, -7.2, -6.0, -3.5, -3.05, -3.05])
    ax_b.plot(x_seg3[:-1], y_seg3[:-1], color=dc, lw=1.15, ls=(0, (3.2, 2.2)), zorder=7)
    ax_b.add_patch(FancyArrowPatch(
        (x_seg3[-2], y_seg3[-2]), (x_seg3[-1], y_seg3[-1]),
        arrowstyle="-|>,head_length=5.0,head_width=2.8",
        color=dc, lw=1.15, linestyle=(0, (3.2, 2.2)), zorder=7,
    ))

    # Circled numbers 1, 2, 3
    for cx, cy, lbl in [(2.24, -7.6, "1"), (1.11, -8.9, "2"), (0.51, -6.3, "3")]:
        ax_b.text(
            cx, cy, lbl,
            fontsize=7.8, color="#17384F", ha="center", va="center",
            bbox=dict(boxstyle="circle,pad=0.22", facecolor="none", edgecolor="#17384F", lw=0.75),
            zorder=8,
        )

    # Stage annotations (Chinese, clean spacing)
    stage_kw = dict(fontsize=8.3, color="#1E1E1E", ha="center", va="center", linespacing=1.35, zorder=8)
    ax_b.text(3.22, -10.3, "阶段 I\n(4.0–2.4 Ga)\n显著 S-MIF，无强 O-MIF\n无氧大气环境", **stage_kw)
    ax_b.text(1.62, 4.3, "阶段 II-a\n(2.4–1.0 Ga)\n无 S-MIF，强 O-MIF\n低水平、波动 $p_{\\mathrm{O}_2}$", **stage_kw)
    ax_b.text(0.79, 6.2, "阶段 II-b\n(1.0–0.41 Ga)\n无 S-MIF，强 O-MIF\n较高水平、波动 $p_{\\mathrm{O}_2}$", **stage_kw)
    ax_b.text(0.28, 11.4, "阶段 III\n(0.41–0 Ga)\n无 S-MIF，无强 O-MIF\n接近现代 $p_{\\mathrm{O}_2}$", **stage_kw)

    # Bottom inline legend inside panel b (matching original Nature styling)
    leg_y = -17.6
    ax_b.scatter([2.77], [leg_y], s=26, facecolor=colors["s33_fill"], edgecolor="#FFFFFF", linewidths=0.45, zorder=8)
    ax_b.text(2.71, leg_y, r"文献 $\Delta^{33}\mathrm{S}$ 数据", fontsize=8.4, color="#1F1F1F", ha="left", va="center", zorder=8)

    for ox, oc in [(2.12, colors["o17_lit1"]), (2.075, colors["o17_lit2"]), (2.03, colors["o17_lit3"])]:
        ax_b.scatter([ox], [leg_y], s=24, facecolor=oc, edgecolor="#2D3D40", linewidths=0.45, zorder=8)
    ax_b.text(1.97, leg_y, r"文献 $\Delta^{\prime 17}\mathrm{O}$ 数据", fontsize=8.4, color="#1F1F1F", ha="left", va="center", zorder=8)

    for sx, sc in [(1.36, colors["o17_new1"]), (1.312, colors["o17_new2"])]:
        ax_b.scatter([sx], [leg_y], s=26, marker="s", facecolor=sc, edgecolor="#253438", linewidths=0.48, zorder=8)
    ax_b.text(1.25, leg_y, r"本研究 $\Delta^{\prime 17}\mathrm{O}$ 数据", fontsize=8.4, color="#1F1F1F", ha="left", va="center", zorder=8)

    # Dual y-axes for panel b
    ax_b.set_yticks([-5, 0, 5, 10, 15])
    ax_b.set_yticklabels(["−5", "0", "5", "10", "15"], fontsize=8.8)
    ax_b.set_ylabel(r"$\Delta^{33}\mathrm{S}\ (‰)$", fontsize=10.2, labelpad=4)
    ax_b.tick_params(axis="x", bottom=False, top=False, labelbottom=False)
    ax_b.tick_params(axis="y", direction="out", length=3.5, width=0.8)

    ax_b_r = ax_b.twinx()
    ax_b_r.set_ylim(-1.6, 1.2)
    ax_b_r.set_yticks([-1.6, -1.2, -0.8, -0.4, 0.0])
    ax_b_r.set_yticklabels(["−1.6", "−1.2", "−0.8", "−0.4", "0"], fontsize=8.8)
    ax_b_r.set_ylabel(r"$\Delta^{\prime 17}\mathrm{O}$ (硫酸盐, ‰)", fontsize=10.0, rotation=270, labelpad=16)
    ax_b_r.tick_params(axis="y", direction="out", length=3.5, width=0.8)
    for sp in ("top", "bottom", "left"):
        ax_b_r.spines[sp].set_visible(False)

    for sp in ("top", "left", "right", "bottom"):
        ax_b.spines[sp].set_linewidth(0.75)
        ax_b.spines[sp].set_color("#333333")
    ax_b_r.spines["right"].set_linewidth(0.75)
    ax_b_r.spines["right"].set_color("#333333")

    # =========================================================================
    # PANEL C: Water redox conditions + geological timescale bar
    # =========================================================================
    ax_c.set_xlim(4.0, 0.0)
    ax_c.set_ylim(-0.36, 1.0)

    # Top redox strip [y: 0.0 -> 1.0] filled with oxic cyan-blue
    ax_c.add_patch(mpatches.Rectangle((0.0, 0.0), 4.0, 1.0, facecolor=colors["oxic_right"], edgecolor="none", zorder=0))

    # Leftmost white unrecorded wedge (4.0 -> 3.05 Ga)
    white_poly = [(4.0, 1.0), (3.85, 1.0), (3.75, 0.82), (3.30, 0.78), (3.15, 0.40), (3.06, 0.0), (4.0, 0.0)]
    ax_c.add_patch(Polygon(white_poly, closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=3))

    # Anoxic salmon-peach main body polygon
    anoxic_poly = [
        (3.85, 1.0), (2.35, 1.0), (2.35, 0.82),
        (1.07, 0.82), (1.07, 0.62),
        (0.42, 0.25), (0.38, 0.0), (3.06, 0.0),
        (3.15, 0.40), (3.30, 0.78), (3.75, 0.82),
    ]
    ax_c.add_patch(Polygon(anoxic_poly, closed=True, facecolor=colors["anoxic"], edgecolor="none", zorder=2))

    # Cover far-left upper oxic corner with white
    ax_c.add_patch(Polygon([(4.0, 1.0), (3.85, 1.0), (3.85, 0.90), (4.0, 0.90)], facecolor="#FFFFFF", edgecolor="none", zorder=4))

    # Late Archean shallow oxic stripes (2.72 -> 2.35 Ga)
    for sx in (2.70, 2.60, 2.50, 2.40):
        ax_c.add_patch(mpatches.Rectangle((sx - 0.018, 0.82), 0.036, 0.18, facecolor=colors["oxic_right"], edgecolor="none", zorder=4))

    # Neoproterozoic deepening oxic vertical stripes (1.07 -> 0.38 Ga)
    for sx in np.linspace(1.04, 0.42, 16):
        depth_bot = 0.62 - (1.04 - sx) / 0.62 * 0.46
        ax_c.add_patch(mpatches.Rectangle((sx - 0.010, depth_bot), 0.020, 0.83 - depth_bot, facecolor=colors["oxic_right"], edgecolor="none", zorder=4))

    # Dashed depth-zone dividers
    ax_c.plot([3.75, 2.95], [0.82, 0.82], color="#444444", lw=0.75, ls=(0, (3.2, 2.4)), zorder=5)
    ax_c.plot([3.16, 2.38], [0.41, 0.41], color="#444444", lw=0.75, ls=(0, (3.2, 2.4)), zorder=5)

    # Depth labels
    ax_c.text(3.35, 0.905, "浅层区", fontsize=8.8, color="#1D1D1D", ha="center", va="center", zorder=6)
    ax_c.text(2.85, 0.615, "中深层与边缘", fontsize=8.8, color="#1D1D1D", ha="center", va="center", zorder=6)
    ax_c.text(2.94, 0.195, "深层区", fontsize=8.8, color="#1D1D1D", ha="center", va="center", zorder=6)

    # Embedded Oxic / Anoxic legend on far left of panel c
    n_lg = 40
    xs_lg = np.linspace(3.92, 3.68, n_lg)
    rgba_lg = np.zeros((1, n_lg, 4))
    c_ox1 = np.array(mcolors.to_rgb(colors["oxic_left"]))
    c_ox2 = np.array(mcolors.to_rgb(colors["oxic_right"]))
    for i in range(n_lg):
        t = i / (n_lg - 1)
        rgba_lg[0, i, :3] = c_ox1 * (1 - t) + c_ox2 * t
        rgba_lg[0, i, 3] = 1.0
    ax_c.imshow(rgba_lg, extent=[3.92, 3.68, 0.45, 0.56], aspect="auto", zorder=6)
    ax_c.text(3.65, 0.505, "富氧态", fontsize=8.4, color="#1E1E1E", ha="left", va="center", zorder=6)

    ax_c.add_patch(mpatches.Rectangle((3.68, 0.28), 0.24, 0.11, facecolor=colors["anoxic"], edgecolor="none", zorder=6))
    ax_c.text(3.65, 0.335, "缺氧态", fontsize=8.4, color="#1E1E1E", ha="left", va="center", zorder=6)

    # Stylized evolution silhouettes inside oxic zone
    _draw_stylized_icons(ax_c)

    # Divider line between redox schematic and timescale table
    ax_c.plot([4.0, 0.0], [0.0, 0.0], color="#333333", lw=0.8, zorder=7)
    ax_c.plot([4.0, 0.54], [-0.18, -0.18], color="#333333", lw=0.65, zorder=7)

    # Eon labels (upper row, Phanerozoic spans both rows)
    eon_kw = dict(fontsize=8.6, color="#1A1A1A", ha="center", va="center", zorder=8)
    ax_c.text(3.25, -0.09, "太古宙", **eon_kw)
    ax_c.text(1.52, -0.09, "元古宙", **eon_kw)
    ax_c.text(0.27, -0.18, "显生宙", **eon_kw)
    for xv in (2.50, 0.54):
        ax_c.plot([xv, xv], [-0.36, 0.0], color="#333333", lw=0.65, zorder=7)

    # Era labels (lower row)
    eras = [
        (4.0, 3.6, "始太古"),
        (3.6, 3.2, "古太古"),
        (3.2, 2.8, "中太古"),
        (2.8, 2.5, "新太古"),
        (2.5, 1.6, "古元古"),
        (1.6, 1.0, "中元古"),
        (1.0, 0.54, "新元古"),
    ]
    for x1, x2, lbl in eras:
        ax_c.text((x1 + x2) / 2.0, -0.27, lbl, fontsize=8.0, color="#1A1A1A", ha="center", va="center", zorder=8)
        if x2 > 0.54:
            ax_c.plot([x2, x2], [-0.36, -0.18], color="#333333", lw=0.65, zorder=7)

    # Axes styling for panel c
    ax_c.set_xticks([4.0, 3.5, 3.0, 2.5, 2.0, 1.5, 1.0, 0.5, 0.0])
    ax_c.set_xticklabels(["4.0", "3.5", "3.0", "2.5", "2.0", "1.5", "1.0", "0.5", "0"], fontsize=8.8)
    ax_c.set_xlabel("年代 (Ga)", fontsize=9.8, labelpad=4)
    ax_c.set_yticks([])
    ax_c.set_ylabel("水体氧化\n还原状态", fontsize=9.5, labelpad=8)
    ax_c.tick_params(axis="x", direction="out", length=3.5, width=0.8, pad=3)

    for sp in ("top", "left", "right", "bottom"):
        ax_c.spines[sp].set_linewidth(0.75)
        ax_c.spines[sp].set_color("#333333")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
