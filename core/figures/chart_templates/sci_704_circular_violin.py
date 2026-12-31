# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Wedge, Polygon, Circle, Rectangle
from matplotlib.colors import ListedColormap, LinearSegmentedColormap
from matplotlib.path import Path as MplPath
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


# ---------------------------------------------------------------------------
# Color & theme resolution (exact original defaults + env recolor support)
# ---------------------------------------------------------------------------
def _resolve_colors():
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference colors
    colors = {
        "a1": "#236F78",       # deep teal (P1 -> A1)
        "a2": "#6EA7B0",       # light teal (P2 -> A2)
        "b1": "#AE5A2B",       # deep brown (M1 -> B1)
        "b2": "#DDA17F",       # light peach (M2 -> B2)
        "obs_grey": "#8C8E90", # observed sparse grey bar
        "ref_hi": "#CA2D2A",   # reference panel highlight red
        "sym_mag": "#C92D73",  # reconstructed magenta symbol
        "sym_cyan": "#00ADEF", # reference-imputed cyan symbol
        "tri_blue": "#3B739E", # inner marker blue
        "tri_org": "#E68745",  # inner marker orange
        "v_raw": "#EEF09E",    # violin directly detected
        "v_imp": "#89CA89",    # violin imputed
        "sw_no": "#2C7BB2",    # swarm No (blue)
        "sw_yes": "#E32626",   # swarm Yes (red)
        "heat_colors": ["#2E74A8", "#91C69B", "#F0F2B4", "#EC9D5B", "#CA2D2A"],
        "cmap": None,
    }

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * 4)[:8]
        colors["a1"] = pal[0]
        colors["a2"] = pal[4] if len(pal) > 4 else pal[1]
        colors["b1"] = pal[2]
        colors["b2"] = pal[5] if len(pal) > 5 else pal[3]
        colors["obs_grey"] = pal[6] if len(pal) > 6 else pal[1]
        colors["ref_hi"] = pal[3]
        colors["sym_mag"] = pal[3]
        colors["sym_cyan"] = pal[1]
        colors["tri_blue"] = pal[0]
        colors["tri_org"] = pal[2]
        colors["v_raw"] = pal[4]
        colors["v_imp"] = pal[1]
        colors["sw_no"] = pal[0]
        colors["sw_yes"] = pal[3]
        colors["heat_colors"] = [pal[0], pal[1], pal[4], pal[2], pal[3]]

    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        colors["cmap"] = cm
        colors["heat_colors"] = [cm(v) for v in (0.10, 0.30, 0.52, 0.74, 0.92)]
        if not has_discrete:
            colors["a1"] = cm(0.15)
            colors["a2"] = cm(0.35)
            colors["b1"] = cm(0.75)
            colors["b2"] = cm(0.58)
            colors["v_raw"] = cm(0.45)
            colors["v_imp"] = cm(0.80)
            colors["sw_no"] = cm(0.18)
            colors["sw_yes"] = cm(0.88)
            colors["tri_blue"] = cm(0.20)
            colors["tri_org"] = cm(0.82)

    colors["heat_cmap"] = ListedColormap(colors["heat_colors"])
    return colors


# ---------------------------------------------------------------------------
# Panel a: Dual-source sequence reconstruction & reference template schematic
# ---------------------------------------------------------------------------
def _draw_capsule_bar(ax, cx, y0, y1, w, color, split_frac=None, color_bottom=None, zorder=3):
    """Draw a vertical rounded capsule bar, optionally two-tone split."""
    r = w / 2.0
    if split_frac is None or color_bottom is None:
        patch = FancyBboxPatch(
            (cx - w / 2.0, y0),
            w, y1 - y0,
            boxstyle=f"round,pad=0,rounding_size={r}",
            linewidth=0, facecolor=color, zorder=zorder,
        )
        ax.add_patch(patch)
    else:
        ys = y0 + (y1 - y0) * split_frac
        # Full capsule clip path
        outer = FancyBboxPatch(
            (cx - w / 2.0, y0),
            w, y1 - y0,
            boxstyle=f"round,pad=0,rounding_size={r}",
            linewidth=0, facecolor="none", zorder=zorder,
        )
        ax.add_patch(outer)
        top_r = Rectangle((cx - w / 2.0 - 0.002, ys), w + 0.004, y1 - ys + 0.002,
                          linewidth=0, facecolor=color, zorder=zorder)
        bot_r = Rectangle((cx - w / 2.0 - 0.002, y0 - 0.002), w + 0.004, ys - y0 + 0.002,
                          linewidth=0, facecolor=color_bottom, zorder=zorder)
        top_r.set_clip_path(outer)
        bot_r.set_clip_path(outer)
        ax.add_patch(top_r)
        ax.add_patch(bot_r)


def _draw_panel_a(fig, C):
    ax = fig.add_axes([0.02, 0.642, 0.96, 0.342])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    bar_w = 0.0175
    bar_h = 0.330
    n_pos = 10
    dy = (bar_h - 0.056) / (n_pos - 1)

    def _y_positions(y0):
        return [y0 + bar_h - 0.028 - i * dy for i in range(n_pos)]

    def _draw_col_symbols(x, y0, syms, colors_list=None, fontsize=6.8):
        ys = _y_positions(y0)
        for idx, (y, s) in enumerate(zip(ys, syms)):
            col = "#222222" if colors_list is None else colors_list[idx]
            if s == ".":
                ax.add_patch(Circle((x, y), 0.0024, facecolor=col, edgecolor="none", zorder=5))
            else:
                ax.text(x, y, s, color=col, fontsize=fontsize, ha="center", va="center",
                        fontweight="normal", family="DejaVu Sans", zorder=5)

    # ---- Left: Observed sparse sequence (grey double bars) ----
    gx = 0.115
    gy0 = 0.315
    _draw_capsule_bar(ax, gx - 0.018, gy0, gy0 + bar_h, bar_w, C["obs_grey"])
    _draw_capsule_bar(ax, gx + 0.018, gy0, gy0 + bar_h, bar_w, C["obs_grey"])
    obs_pairs = [
        ("dot", "dot"), ("dot", "dot"), ("0/2", None), ("dot", "dot"), ("dot", "dot"),
        ("1/3", None), ("dot", "dot"), ("2/3", None), ("dot", "dot"), ("0/1", None),
    ]
    ys_g = _y_positions(gy0)
    ox = gx + 0.044
    for y, (p1, p2) in zip(ys_g, obs_pairs):
        if p1 == "dot":
            ax.add_patch(Circle((ox - 0.007, y), 0.0022, facecolor="#222222", edgecolor="none", zorder=5))
            ax.text(ox, y, "/", color="#222222", fontsize=6.3, ha="center", va="center", family="DejaVu Sans")
            ax.add_patch(Circle((ox + 0.007, y), 0.0022, facecolor="#222222", edgecolor="none", zorder=5))
        else:
            ax.text(ox, y, p1, color="#222222", fontsize=6.3, ha="center", va="center",
                    fontweight="normal", family="DejaVu Sans")
    ax.text(gx + 0.004, gy0 - 0.068, "观测端稀疏\n符号序列", ha="center", va="top",
            fontsize=8.2, color="#1A1A1A", linespacing=1.28)

    # ---- Top-left: Source A state chains ----
    ax_x = 0.300
    ay0 = 0.625
    _draw_capsule_bar(ax, ax_x - 0.018, ay0, ay0 + bar_h, bar_w, C["a1"])
    _draw_capsule_bar(ax, ax_x + 0.018, ay0, ay0 + bar_h, bar_w, C["a2"])
    a_left = ["2", ".", "0", ".", "1", "3", "2", "0", "0", "."]
    a_right = ["2", ".", "2", ".", "1", "0", "3", "2", "1", "."]
    _draw_col_symbols(ax_x - 0.036, ay0, a_left)
    _draw_col_symbols(ax_x + 0.036, ay0, a_right)
    ax.text(ax_x, ay0 + bar_h + 0.030, "来源 A 状态链", ha="center", va="bottom",
            fontsize=8.3, color="#1A1A1A")

    # ---- Bottom-left: Source B state chains ----
    bx_x = 0.300
    by0 = 0.058
    _draw_capsule_bar(ax, bx_x - 0.018, by0, by0 + bar_h, bar_w, C["b1"])
    _draw_capsule_bar(ax, bx_x + 0.018, by0, by0 + bar_h, bar_w, C["b2"])
    b_left = ["3", ".", "2", ".", "0", "0", "1", "3", "2", "1"]
    b_right = ["3", ".", "2", ".", "0", "3", "3", "3", "1", "."]
    _draw_col_symbols(bx_x - 0.036, by0, b_left)
    _draw_col_symbols(bx_x + 0.036, by0, b_right)
    ax.text(bx_x, by0 - 0.034, "来源 B 状态链", ha="center", va="top",
            fontsize=8.3, color="#1A1A1A")

    # ---- Middle: Reconstructed chimeric chains ----
    mx = 0.475
    my0 = 0.315
    _draw_capsule_bar(ax, mx - 0.018, my0, my0 + bar_h, bar_w, C["a1"],
                      split_frac=0.22, color_bottom=C["a2"])
    _draw_capsule_bar(ax, mx + 0.018, my0, my0 + bar_h, bar_w, C["b1"],
                      split_frac=0.28, color_bottom=C["b2"])
    m_left = ["2", ".", "0", ".", "1", "3", "2", "0", "0", "1"]
    m_left_c = ["#222222", "#222222", "#222222", "#222222", C["sym_mag"], C["sym_mag"],
                C["sym_mag"], C["sym_mag"], C["sym_mag"], C["sym_mag"]]
    m_right = ["3", ".", "2", ".", "0", "0", "1", "3", "1", "0"]
    m_right_c = [C["sym_mag"], "#222222", "#222222", "#222222", C["sym_mag"], C["sym_mag"],
                 C["sym_mag"], C["sym_mag"], C["sym_mag"], "#222222"]
    _draw_col_symbols(mx - 0.036, my0, m_left, m_left_c)
    _draw_col_symbols(mx + 0.036, my0, m_right, m_right_c)

    # ---- Top-right: Reference template library (5 bordered capsules) ----
    rx_center = 0.660
    ry0 = 0.625
    ref_cols = [
        ("2", "2", "0", "1", "0", "1", "3", "2", "3", "1"),
        ("2", "2", "3", "0", "1", "3", "2", "0", "0", "1"),
        ("3", "1", "0", "0", "0", "1", "3", "2", "1", "1"),
        ("3", "3", "2", "1", "0", "0", "1", "3", "1", "0"),
        ("2", "1", "0", "2", "0", "3", "1", "1", "0", "0"),
    ]
    ref_hi = [False, True, False, True, False]
    spacing = 0.0255
    xs_ref = [rx_center + (i - 2) * spacing for i in range(5)]
    for i, (rx, col_syms, hi) in enumerate(zip(xs_ref, ref_cols, ref_hi)):
        ec = C["ref_hi"] if hi else "#222222"
        lw = 1.3 if hi else 1.0
        box = FancyBboxPatch(
            (rx - 0.0105, ry0), 0.021, bar_h,
            boxstyle="round,pad=0,rounding_size=0.010",
            linewidth=lw, edgecolor=ec, facecolor="#FFFFFF", zorder=3,
        )
        ax.add_patch(box)
        ys_r = _y_positions(ry0)
        for j, (yr, s) in enumerate(zip(ys_r, col_syms)):
            sc = C["sym_cyan"] if j in (1, 3) else "#222222"
            ax.text(rx, yr, s, color=sc, fontsize=6.2, ha="center", va="center",
                    fontweight="normal", family="DejaVu Sans", zorder=5)
    ax.text(rx_center, ry0 + bar_h + 0.022, "参考模板库\n特征序列", ha="center", va="bottom",
            fontsize=8.2, color="#1A1A1A", linespacing=1.22)

    # ---- Far-right: Completed dual chains ----
    fx = 0.815
    fy0 = 0.315
    _draw_capsule_bar(ax, fx - 0.018, fy0, fy0 + bar_h, bar_w, C["a1"],
                      split_frac=0.22, color_bottom=C["a2"])
    _draw_capsule_bar(ax, fx + 0.018, fy0, fy0 + bar_h, bar_w, C["b1"],
                      split_frac=0.28, color_bottom=C["b2"])
    f_left = ["2", "2", "0", "0", "1", "3", "2", "0", "0", "1"]
    f_left_c = ["#222222", C["sym_cyan"], "#222222", C["sym_cyan"], C["sym_mag"], C["sym_mag"],
                C["sym_mag"], C["sym_mag"], C["sym_mag"], C["sym_cyan"]]
    f_right = ["3", "3", "2", "1", "0", "0", "1", "3", "1", "0"]
    f_right_c = [C["sym_mag"], C["sym_cyan"], "#222222", C["sym_cyan"], C["sym_mag"], C["sym_mag"],
                 C["sym_mag"], C["sym_mag"], C["sym_mag"], "#222222"]
    _draw_col_symbols(fx - 0.036, fy0, f_left, f_left_c)
    _draw_col_symbols(fx + 0.036, fy0, f_right, f_right_c)

    # ---- Merging & imputation arrows ----
    arrow_kw = dict(arrowstyle="-|>,head_length=0.45,head_width=0.25",
                    color="#1A1A1A", lw=1.35, mutation_scale=10, zorder=2)
    # Main straight arrow from observed to middle
    ax.add_patch(FancyArrowPatch((gx + 0.072, 0.475), (mx - 0.056, 0.475), **arrow_kw))
    # Curve from top source A into main arrow
    p_top = FancyArrowPatch((ax_x, ay0 - 0.012), (0.378, 0.475),
                            connectionstyle="arc3,rad=0.35",
                            arrowstyle="-", color="#1A1A1A", lw=1.35, zorder=2)
    ax.add_patch(p_top)
    # Curve from bottom source B into main arrow
    p_bot = FancyArrowPatch((bx_x, by0 + bar_h + 0.012), (0.378, 0.475),
                            connectionstyle="arc3,rad=-0.35",
                            arrowstyle="-", color="#1A1A1A", lw=1.35, zorder=2)
    ax.add_patch(p_bot)
    # Main straight arrow from middle to final
    ax.add_patch(FancyArrowPatch((mx + 0.056, 0.475), (fx - 0.056, 0.475), **arrow_kw))
    # Curve from reference library into second arrow
    p_ref = FancyArrowPatch((rx_center, ry0 - 0.012), (0.725, 0.475),
                            connectionstyle="arc3,rad=0.32",
                            arrowstyle="-", color="#1A1A1A", lw=1.35, zorder=2)
    ax.add_patch(p_ref)


# ---------------------------------------------------------------------------
# Shared Circos geometry for panels b & c (22 sectors)
# ---------------------------------------------------------------------------
SECTOR_LENS = np.array([
    249, 243, 198, 191, 181, 171, 159, 145, 138, 134, 135,
    133, 114, 107, 102, 90, 83, 80, 59, 64, 48, 51
], dtype=float)


def _compute_sector_angles(gap_top_deg=26.0, gap_deg=1.35):
    """Return list of (theta_start_deg, theta_end_deg) going clockwise from top-right."""
    n = len(SECTOR_LENS)
    total_span = 360.0 - gap_top_deg - (n - 1) * gap_deg
    angles = []
    cur = 90.0 - gap_top_deg / 2.0  # start just clockwise of 12 o'clock
    for L in SECTOR_LENS:
        span = total_span * (L / SECTOR_LENS.sum())
        t_start = cur
        t_end = cur - span
        angles.append((t_start, t_end))
        cur = t_end - gap_deg
    return angles


def _draw_ideogram_ring(ax, angles, r_in=0.77, r_out=0.815, seed=101, red_band_color="#C9332F"):
    rng = np.random.default_rng(seed)
    grey_shades = ["#FFFFFF", "#E2E2E2", "#B5B5B5", "#767676", "#383838", "#111111"]
    for idx, ((t0, t1), L) in enumerate(zip(angles, SECTOR_LENS)):
        span = t0 - t1
        # Generate cytogenetic-style striped sub-bands
        n_bands = max(6, int(L / 10))
        cuts = np.linspace(0.0, 1.0, n_bands + 1)
        cent_idx = int(n_bands * rng.uniform(0.28, 0.45))
        for b in range(n_bands):
            a0 = t0 - cuts[b + 1] * span
            a1 = t0 - cuts[b] * span
            if b == cent_idx:
                fc = red_band_color
            else:
                # Realistic light/dark stripe alternation
                if b % 3 == 0:
                    fc = grey_shades[0]
                else:
                    fc = rng.choice(grey_shades[1:], p=[0.22, 0.25, 0.22, 0.16, 0.15])
            ax.add_patch(Wedge((0, 0), r_out, a0, a1, width=r_out - r_in,
                               facecolor=fc, edgecolor="none", zorder=2))
        # Outer thin border around whole sector
        ax.add_patch(Wedge((0, 0), r_out, t1, t0, width=r_out - r_in,
                           facecolor="none", edgecolor="#222222", linewidth=0.45, zorder=4))

        # Radial scale ticks & numeric labels (smart spacing to avoid any overlap)
        step = 25.0
        # For shorter sectors or very dense areas, keep labels crisp & tiny
        last_deg = -1e9
        tvals = np.arange(0.0, L + 0.1, step)
        for tv in tvals:
            ang_deg = t0 - (tv / L) * span
            rad = np.deg2rad(ang_deg)
            x0, y0 = r_out * np.cos(rad), r_out * np.sin(rad)
            x1, y1 = (r_out + 0.017) * np.cos(rad), (r_out + 0.017) * np.sin(rad)
            ax.plot([x0, x1], [y0, y1], color="#222222", lw=0.45, zorder=3)

            # Enforce minimum angular separation (~2.4 deg) for tick text
            if abs(ang_deg - last_deg) >= 2.6 or tv == 0:
                tx = (r_out + 0.028) * np.cos(rad)
                ty = (r_out + 0.028) * np.sin(rad)
                rot = ang_deg
                ha = "left"
                if 90 < (ang_deg % 360) < 270:
                    rot = ang_deg + 180
                    ha = "right"
                ax.text(tx, ty, f"{int(tv)}", fontsize=3.45, color="#1A1A1A",
                        ha=ha, va="center", rotation=rot, rotation_mode="anchor",
                        family="DejaVu Sans")
                last_deg = ang_deg

        # Sector numeric label further outside
        mid_deg = 0.5 * (t0 + t1)
        mrad = np.deg2rad(mid_deg)
        lx = (r_out + 0.125) * np.cos(mrad)
        ly = (r_out + 0.125) * np.sin(mrad)
        rot_l = mid_deg - 90
        if -180 < rot_l < -90 or -270 < rot_l < -180:
            rot_l += 180
        ax.text(lx, ly, f"{idx + 1}", fontsize=6.8, color="#1A1A1A",
                ha="center", va="center", rotation=rot_l, family="DejaVu Sans")


# ---------------------------------------------------------------------------
# Panel b: Circos density heatmap (2 rings + inner triangle markers)
# ---------------------------------------------------------------------------
def _draw_panel_b(fig, C):
    ax = fig.add_axes([0.008, 0.270, 0.490, 0.352])
    ax.set_aspect("equal")
    ax.set_xlim(-0.985, 0.985)
    ax.set_ylim(-0.985, 0.985)
    ax.axis("off")

    angles = _compute_sector_angles(gap_top_deg=26.5, gap_deg=1.35)
    _draw_ideogram_ring(ax, angles, r_in=0.77, r_out=0.815, seed=101,
                        red_band_color=C["ref_hi"])

    rng = np.random.default_rng(2025)
    cmap = C["heat_cmap"]

    # Track radii: Raw (outer), Imputed (inner)
    r_raw_in, r_raw_out = 0.640, 0.720
    r_imp_in, r_imp_out = 0.550, 0.628

    for idx, ((t0, t1), L) in enumerate(zip(angles, SECTOR_LENS)):
        span = t0 - t1
        n_bins = max(22, int(L / 1.4))
        edges = np.linspace(0.0, 1.0, n_bins + 1)
        # Raw density: mostly low-to-mid values (blue, green, yellow, some orange)
        base_raw = rng.uniform(0.18, 0.52, size=n_bins)
        # Add mild local clustering
        for k in range(3):
            c = rng.uniform(0.1, 0.9)
            base_raw += rng.uniform(0.10, 0.32) * np.exp(-((edges[:-1] - c) / 0.08) ** 2)
        base_raw = np.clip(base_raw, 0.0, 0.92)
        # Slight sector-specific modulation (e.g. sparser blue/green near sector 8-9, richer orange near 1-3)
        if idx in (0, 1, 2, 3, 4):
            base_raw = np.clip(base_raw + 0.08, 0.0, 0.95)
        elif idx in (7, 8, 17, 18):
            base_raw = np.clip(base_raw - 0.14, 0.02, 0.85)

        # Imputed density: predominantly high values (red / orange) with sparse dips
        base_imp = rng.uniform(0.76, 1.00, size=n_bins)
        dip_mask = rng.random(n_bins) < 0.09
        base_imp[dip_mask] = rng.uniform(0.20, 0.72, size=dip_mask.sum())
        # Slight centromeric gap simulation
        cent_pos = rng.uniform(0.32, 0.50)
        gap_mask = np.abs(edges[:-1] - cent_pos) < 0.022
        base_imp[gap_mask] = np.nan

        for b in range(n_bins):
            a0 = t0 - edges[b + 1] * span
            a1 = t0 - edges[b] * span
            # Raw wedge
            v_r = base_raw[b]
            ax.add_patch(Wedge((0, 0), r_raw_out, a0, a1, width=r_raw_out - r_raw_in,
                               facecolor=cmap(v_r), edgecolor="none", zorder=2))
            # Imputed wedge
            v_i = base_imp[b]
            if not np.isnan(v_i):
                ax.add_patch(Wedge((0, 0), r_imp_out, a0, a1, width=r_imp_out - r_imp_in,
                                   facecolor=cmap(v_i), edgecolor="none", zorder=2))

    # Inner triangle markers ("目标")
    r_tri = 0.495
    n_markers = 68
    m_sectors = rng.choice(len(angles), size=n_markers, p=SECTOR_LENS / SECTOR_LENS.sum())
    for s_idx in m_sectors:
        t0, t1 = angles[s_idx]
        ang = rng.uniform(t1 + 0.3, t0 - 0.3)
        rad = np.deg2rad(ang)
        cx, cy = r_tri * np.cos(rad), r_tri * np.sin(rad)
        col = C["tri_org"] if rng.random() < 0.68 else C["tri_blue"]
        # Small inward-pointing triangle
        sz = 0.017
        ux, uy = np.cos(rad), np.sin(rad)
        px, py = -np.sin(rad), np.cos(rad)
        pts = [
            (cx - sz * ux, cy - sz * uy),
            (cx + sz * 0.7 * ux + sz * 0.65 * px, cy + sz * 0.7 * uy + sz * 0.65 * py),
            (cx + sz * 0.7 * ux - sz * 0.65 * px, cy + sz * 0.7 * uy - sz * 0.65 * py),
        ]
        ax.add_patch(Polygon(pts, closed=True, facecolor=col, edgecolor="none", zorder=3))

    # Gap labels at 12 o'clock (inside the 26.5-deg gap)
    ax.text(0.0, 0.680, "原始", fontsize=6.2, color="#1A1A1A", ha="center", va="center")
    ax.text(0.0, 0.589, "补全", fontsize=6.2, color="#1A1A1A", ha="center", va="center")
    ax.text(0.0, 0.495, "目标", fontsize=6.2, color="#1A1A1A", ha="center", va="center")

    # Center legend: discrete 5-block colorbar
    ax.text(0.0, 0.145, "单位窗口信号分布", fontsize=7.6, color="#1A1A1A",
            ha="center", va="center")
    bw, bh = 0.118, 0.105
    x_start = -2.5 * bw
    y_bot = -0.058
    for i, col in enumerate(C["heat_colors"]):
        ax.add_patch(Rectangle((x_start + i * bw, y_bot), bw, bh,
                               facecolor=col, edgecolor="none", zorder=4))
    ticks_lbl = ["1", "100", "200", "300", "400", "500"]
    for i, tl in enumerate(ticks_lbl):
        ax.text(x_start + i * bw, y_bot + bh + 0.036, tl, fontsize=6.4,
                color="#1A1A1A", ha="center", va="center", family="DejaVu Sans")


# ---------------------------------------------------------------------------
# Panel c: Circos dual-chain state blocks (4 concentric paired tracks)
# ---------------------------------------------------------------------------
def _draw_panel_c(fig, C):
    ax = fig.add_axes([0.502, 0.270, 0.490, 0.352])
    ax.set_aspect("equal")
    ax.set_xlim(-0.985, 0.985)
    ax.set_ylim(-0.985, 0.985)
    ax.axis("off")

    angles = _compute_sector_angles(gap_top_deg=30.5, gap_deg=1.35)
    _draw_ideogram_ring(ax, angles, r_in=0.77, r_out=0.815, seed=303,
                        red_band_color=C["ref_hi"])

    rng = np.random.default_rng(404)
    # 4 tracks, each composed of an outer sub-ring (A1/A2) and inner sub-ring (B1/B2)
    tracks = [
        (0.655, 0.728, 0.15),  # High interference - sampled
        (0.562, 0.635, 0.12),  # High interference - measured
        (0.452, 0.525, 0.18),  # Low interference - sampled
        (0.358, 0.431, 0.14),  # Low interference - measured
    ]

    for idx, ((t0, t1), L) in enumerate(zip(angles, SECTOR_LENS)):
        span = t0 - t1
        # Shared segment breakpoints across the 4 tracks with subtle variations
        n_seg = max(1, int(rng.integers(1, 4))) if L > 95 else int(rng.integers(1, 3))
        if n_seg == 1:
            cuts_base = np.array([0.0, 1.0])
        else:
            inner = np.sort(rng.uniform(0.22, 0.78, size=n_seg - 1))
            cuts_base = np.concatenate([[0.0], inner, [1.0]])

        a_base = rng.choice([C["a1"], C["a2"]], size=len(cuts_base) - 1)
        b_base = rng.choice([C["b1"], C["b2"]], size=len(cuts_base) - 1)

        for tr_i, (r_in, r_out, flip_p) in enumerate(tracks):
            r_mid = 0.5 * (r_in + r_out)
            # Outer half-ring: A1/A2, inner half-ring: B1/B2
            for s in range(len(cuts_base) - 1):
                c0, c1 = cuts_base[s], cuts_base[s + 1]
                a0 = t0 - c1 * span
                a1 = t0 - c0 * span
                col_a = a_base[s]
                col_b = b_base[s]
                if tr_i == 1 and rng.random() < flip_p:
                    col_b = C["b2"] if col_b == C["b1"] else C["b1"]
                if tr_i >= 2 and rng.random() < flip_p:
                    col_a = C["a2"] if col_a == C["a1"] else C["a1"]
                if tr_i == 3 and rng.random() < 0.08:
                    col_b = C["b2"] if col_b == C["b1"] else C["b1"]
                ax.add_patch(Wedge((0, 0), r_out, a0, a1, width=r_out - r_mid,
                                   facecolor=col_a, edgecolor="none", zorder=2))
                ax.add_patch(Wedge((0, 0), r_mid, a0, a1, width=r_mid - r_in,
                                   facecolor=col_b, edgecolor="none", zorder=2))

    # Dashed circular separator between track 2 and track 3
    r_dash = 0.5435
    theta_arc = np.linspace(np.deg2rad(90 - 14.0), np.deg2rad(90 - 346.0), 400)
    ax.plot(r_dash * np.cos(theta_arc), r_dash * np.sin(theta_arc),
            color="#1A1A1A", lw=1.05, linestyle=(0, (5.5, 4.0)), zorder=4)

    # Labels in 12 o'clock gap (compact, well-separated radially)
    ax.text(0.0, 0.700, "高干扰\n采样", fontsize=5.2, color="#1A1A1A",
            ha="center", va="center", linespacing=1.05)
    ax.text(0.0, 0.598, "高干扰\n实测", fontsize=5.2, color="#1A1A1A",
            ha="center", va="center", linespacing=1.05)
    ax.text(0.0, 0.488, "低干扰\n采样", fontsize=5.2, color="#1A1A1A",
            ha="center", va="center", linespacing=1.05)
    ax.text(0.0, 0.394, "低干扰\n实测", fontsize=5.2, color="#1A1A1A",
            ha="center", va="center", linespacing=1.05)

    # Center 2x2 legend
    ax.text(0.0, 0.145, "状态分区", fontsize=7.6, color="#1A1A1A",
            ha="center", va="center")
    sw_w, sw_h = 0.088, 0.105
    items = [
        (-0.105, -0.020, "A1", C["a1"]),
        (-0.105, -0.155, "A2", C["a2"]),
        (0.115,  -0.020, "B1", C["b1"]),
        (0.115,  -0.155, "B2", C["b2"]),
    ]
    for lx, ly, lbl, col in items:
        ax.text(lx - 0.068, ly, lbl, fontsize=6.8, color="#1A1A1A",
                ha="center", va="center", family="DejaVu Sans")
        ax.add_patch(Rectangle((lx - 0.028, ly - sw_h / 2.0), sw_w, sw_h,
                               facecolor=col, edgecolor="none", zorder=4))


# ---------------------------------------------------------------------------
# Panel d: Split/paired violin plot (Coverage comparison)
# ---------------------------------------------------------------------------
def _draw_panel_d(fig, C):
    ax = fig.add_axes([0.072, 0.042, 0.352, 0.195])
    rng = np.random.default_rng(777)

    # Directly detected: broad bottom near 0.01-0.12, tapering peak to ~0.27
    d1 = np.concatenate([
        rng.uniform(0.005, 0.032, 120),
        rng.normal(0.075, 0.038, 130),
        rng.normal(0.145, 0.028, 70),
        rng.uniform(0.175, 0.278, 16),
    ])
    d1 = np.clip(d1, 0.002, 0.278)

    # Imputed: broad flat top near 0.90-0.985, narrowing tail down to ~0.50
    d2 = np.concatenate([
        rng.uniform(0.925, 0.988, 165),
        rng.normal(0.915, 0.038, 115),
        rng.normal(0.815, 0.055, 50),
        rng.uniform(0.495, 0.720, 26),
    ])
    d2 = np.clip(d2, 0.495, 0.988)

    for xpos, data, fc in [(1.0, d1, C["v_raw"]), (2.0, d2, C["v_imp"])]:
        kde = gaussian_kde(data, bw_method=0.28)
        ygrid = np.linspace(data.min(), data.max(), 260)
        dens = kde(ygrid)
        dens = dens / dens.max() * 0.375
        ax.fill_betweenx(ygrid, xpos - dens, xpos + dens,
                         facecolor=fc, edgecolor="#222222", linewidth=0.85, zorder=3)

    ax.set_xlim(0.45, 2.55)
    ax.set_ylim(-0.025, 1.035)
    ax.set_xticks([1.0, 2.0])
    ax.set_xticklabels(["直接观测", "联合补全"], fontsize=8.4, color="#1A1A1A")
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=7.6, color="#1A1A1A")
    ax.set_ylabel("信号覆盖率", fontsize=8.8, color="#1A1A1A", labelpad=5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.tick_params(axis="both", width=0.75, length=3.5, color="#222222")


# ---------------------------------------------------------------------------
# Panel e: Beeswarm concordance plot + narrow right genotype strip
# ---------------------------------------------------------------------------
def _pack_beeswarm(ys, y_span, x_center, x_step=0.017, max_half_w=0.36):
    """Deterministic greedy beeswarm packing matching seaborn/prism style."""
    order = np.argsort(ys)[::-1]
    placed_x = np.zeros(len(ys))
    placed_y = ys.copy()
    # Grid bin height scaled to data span
    tol_y = y_span * 0.016
    done = []
    for idx in order:
        yi = ys[idx]
        # Candidate horizontal offsets symmetrically around 0
        best_x = 0.0
        for step_k in range(0, 45):
            if step_k == 0:
                cands = [0.0]
            else:
                off = step_k * x_step
                if off > max_half_w:
                    cands = [0.0]
                    break
                cands = [off, -off]
            found = False
            for cx in cands:
                conflict = False
                for px, py in done:
                    if abs(py - yi) < tol_y and abs(px - cx) < x_step * 0.92:
                        conflict = True
                        break
                if not conflict:
                    best_x = cx
                    found = True
                    break
            if found:
                break
        placed_x[idx] = x_center + best_x
        done.append((best_x, yi))
    return placed_x, placed_y


def _draw_panel_e(fig, C):
    ax_l = fig.add_axes([0.525, 0.042, 0.312, 0.195])
    ax_r = fig.add_axes([0.848, 0.042, 0.088, 0.195])
    rng = np.random.default_rng(515)

    # Left panel data: Source B (Maternal) and Source A (Paternal)
    # Source B: dense blue near 0.97-1.00, few down to 0.76, 3 red near 0.30-0.39
    yb_blue = np.concatenate([
        rng.uniform(0.985, 1.000, 48),
        rng.uniform(0.960, 0.986, 20),
        np.array([0.949, 0.942, 0.935, 0.930, 0.892, 0.822, 0.768, 0.760]),
    ])
    yb_red = np.array([0.388, 0.376, 0.301])
    yb_all = np.concatenate([yb_blue, yb_red])
    cb_all = [C["sw_no"]] * len(yb_blue) + [C["sw_yes"]] * len(yb_red)
    xb_all, yb_all = _pack_beeswarm(yb_all, y_span=0.76, x_center=0.0, x_step=0.024, max_half_w=0.38)

    # Source A: very tight horizontal band near 0.996-1.000 + 1 blue at 0.87 + 1 red at 0.685
    ya_blue = np.concatenate([
        rng.uniform(0.996, 1.000, 52),
        rng.uniform(0.990, 0.997, 8),
        np.array([0.865]),
    ])
    ya_red = np.array([0.999, 0.998, 0.994, 0.684])
    ya_all = np.concatenate([ya_blue, ya_red])
    ca_all = [C["sw_no"]] * len(ya_blue) + [C["sw_yes"]] * len(ya_red)
    xa_all, ya_all = _pack_beeswarm(ya_all, y_span=0.76, x_center=1.0, x_step=0.021, max_half_w=0.40)

    ax_l.scatter(xb_all, yb_all, s=7.2, c=cb_all, edgecolors="none", zorder=3)
    ax_l.scatter(xa_all, ya_all, s=7.2, c=ca_all, edgecolors="none", zorder=3)

    ax_l.set_xlim(-0.55, 1.55)
    ax_l.set_ylim(0.27, 1.04)
    ax_l.set_xticks([0.0, 1.0])
    ax_l.set_xticklabels(["来源 B", "来源 A"], fontsize=8.4, color="#1A1A1A")
    ax_l.set_yticks([0.4, 0.6, 0.8, 1.0])
    ax_l.set_yticklabels(["0.4", "0.6", "0.8", "1.0"], fontsize=7.6, color="#1A1A1A")
    ax_l.set_ylabel("序列一致性", fontsize=8.8, color="#1A1A1A", labelpad=5)

    ax_l.spines["top"].set_visible(False)
    ax_l.spines["right"].set_visible(False)
    ax_l.spines["left"].set_linewidth(0.75)
    ax_l.spines["bottom"].set_linewidth(0.75)
    ax_l.tick_params(axis="both", width=0.75, length=3.5, color="#222222")

    # Legend cleanly above left sub-panel (zero overlap with data points)
    leg_handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=C["sw_no"],
                   markersize=4.6, label="否"),
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=C["sw_yes"],
                   markersize=4.6, label="是"),
    ]
    ax_l.legend(handles=leg_handles, title="高背景干扰", loc="lower center",
                bbox_to_anchor=(0.48, 1.015), ncol=2, frameon=False,
                fontsize=7.6, title_fontsize=7.8, handletextpad=0.15, columnspacing=0.9)
    # Put legend title on the same horizontal row via manual text for tighter original look
    ax_l.get_legend().remove()
    fig.text(0.530, 0.250, "高背景干扰", fontsize=8.0, color="#1A1A1A", va="center", ha="left")
    fig.text(0.630, 0.250, "●", fontsize=7.6, color=C["sw_no"], va="center", ha="center")
    fig.text(0.642, 0.250, "否", fontsize=8.0, color="#1A1A1A", va="center", ha="left")
    fig.text(0.692, 0.250, "●", fontsize=7.6, color=C["sw_yes"], va="center", ha="center")
    fig.text(0.704, 0.250, "是", fontsize=8.0, color="#1A1A1A", va="center", ha="left")

    # Right narrow strip: Genotype concordance -> 编码一致性
    yr_blue = np.concatenate([
        rng.uniform(0.972, 1.000, 32),
        rng.uniform(0.940, 0.973, 18),
        rng.uniform(0.892, 0.941, 6),
    ])
    yr_red = np.array([0.862, 0.831, 0.802])
    yr_all = np.concatenate([yr_blue, yr_red])
    cr_all = [C["sw_no"]] * len(yr_blue) + [C["sw_yes"]] * len(yr_red)
    xr_all, yr_all = _pack_beeswarm(yr_all, y_span=0.22, x_center=0.0, x_step=0.145, max_half_w=0.72)

    ax_r.scatter(xr_all, yr_all, s=7.2, c=cr_all, edgecolors="none", zorder=3)
    ax_r.set_xlim(-0.98, 0.98)
    ax_r.set_ylim(0.790, 1.012)
    ax_r.set_xticks([])
    ax_r.yaxis.tick_right()
    ax_r.yaxis.set_label_position("right")
    ax_r.set_yticks([0.80, 0.85, 0.90, 0.95, 1.00])
    ax_r.set_yticklabels(["0.80", "0.85", "0.90", "0.95", "1.00"], fontsize=7.4, color="#1A1A1A")
    ax_r.set_ylabel("编码一致性", fontsize=8.6, color="#1A1A1A", rotation=270, labelpad=13)
    for sp in ax_r.spines.values():
        sp.set_linewidth(0.75)
        sp.set_color("#222222")
    ax_r.tick_params(axis="y", width=0.75, length=3.0, color="#222222")


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------
def main():
    C = _resolve_colors()

    # Exact aspect ratio of reference (1883 x 2700 -> AR = 0.6974)
    fig = plt.figure(figsize=(10.0, 14.34), facecolor="#FFFFFF")

    # Invisible corner anchors to lock tight bounding box & preserve exact aspect ratio
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=0)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], marker=".", markersize=0.5,
               linestyle="none", color="#FEFEFE")

    _draw_panel_a(fig, C)
    _draw_panel_b(fig, C)
    _draw_panel_c(fig, C)
    _draw_panel_d(fig, C)
    _draw_panel_e(fig, C)

    # Panel labels (bold lowercase, matching Nature style)
    lbl_kw = dict(fontsize=13.5, fontweight="bold", color="#111111",
                  ha="left", va="top", family="DejaVu Sans")
    fig.text(0.015, 0.985, "a", **lbl_kw)
    fig.text(0.015, 0.625, "b", **lbl_kw)
    fig.text(0.502, 0.625, "c", **lbl_kw)
    fig.text(0.015, 0.258, "d", **lbl_kw)
    fig.text(0.482, 0.258, "e", **lbl_kw)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
