"""1:1 replicated multi-panel UMAP + swarm + heatmap composite figure (d00599).

All text localized to Chinese and domain-desensitized into generic system/signal
terminology. Pure matplotlib/numpy/scipy implementation with theme-recolor hook.
"""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """Return exact reference colors by default, or recolor when env hook is set."""
    recolor_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_on:
        pal = get_palette("auto")
        # Ensure at least 6 distinct colors
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        c1_pi, c2_pi, c3_pi = pal[0], pal[1], pal[2]

        def _lighten(hex_c, frac=0.62):
            hc = hex_c.lstrip("#")
            r, g, b = int(hc[0:2], 16), int(hc[2:4], 16), int(hc[4:6], 16)
            r = int(r + (255 - r) * frac)
            g = int(g + (255 - g) * frac)
            b = int(b + (255 - b) * frac)
            return f"#{r:02X}{g:02X}{b:02X}"

        c1_n = _lighten(c1_pi, 0.58)
        c2_n = _lighten(c2_pi, 0.58)
        c3_n = _lighten(c3_pi, 0.58)
        bar_short = pal[3]
        bar_long = pal[4]
        stem_grey = "#B5BDC4"
    else:
        c1_n = "#F9C7D6"    # Baseline C1 (soft rose pink)
        c2_n = "#A6D9F0"    # Baseline C2 (soft sky blue)
        c3_n = "#F6DF9E"    # Baseline C3 (soft warm cream)
        c1_pi = "#B81D53"   # Perturbed C1 (deep raspberry magenta)
        c2_pi = "#14619B"   # Perturbed C2 (rich cobalt blue)
        c3_pi = "#C88E18"   # Perturbed C3 (ochre gold)
        bar_short = "#F89B1F"
        bar_long = "#E71C44"
        stem_grey = "#BEBEBE"

    cmap = plt.get_cmap(cmap_name) if cmap_name else plt.get_cmap("inferno")
    return {
        "c1_n": c1_n,
        "c2_n": c2_n,
        "c3_n": c3_n,
        "c1_pi": c1_pi,
        "c2_pi": c2_pi,
        "c3_pi": c3_pi,
        "bar_short": bar_short,
        "bar_long": bar_long,
        "stem_grey": stem_grey,
        "cmap": cmap,
    }


def _farthest_point_indices(pts, k, rng):
    """Greedy farthest-point sampling for evenly distributed meta-nodes."""
    n = len(pts)
    if k >= n:
        return np.arange(n)
    selected = np.empty(k, dtype=int)
    selected[0] = rng.integers(0, n)
    diff = pts - pts[selected[0]]
    min_d2 = np.sum(diff * diff, axis=1)
    for i in range(1, k):
        # Slight stochasticity so it doesn't only pick extreme corners
        top_pool = np.argsort(min_d2)[-max(3, n // (k * 2)):]
        pick = rng.choice(top_pool)
        selected[i] = pick
        diff = pts - pts[pick]
        d2 = np.sum(diff * diff, axis=1)
        min_d2 = np.minimum(min_d2, d2)
    return selected


def _beeswarm_offsets(y, max_spread=0.11, y_bin_frac=0.055, seed=0):
    """Deterministic compact jitter resembling a beeswarm strip."""
    rng = np.random.default_rng(seed)
    y_min, y_max = float(np.min(y)), float(np.max(y))
    span = max(y_max - y_min, 1e-6)
    bin_w = span * y_bin_frac
    bins = np.round((y - y_min) / bin_w).astype(int)
    dx = np.zeros_like(y, dtype=float)
    for b in np.unique(bins):
        idx = np.where(bins == b)[0]
        m = len(idx)
        if m == 1:
            dx[idx[0]] = rng.uniform(-0.02, 0.02)
        else:
            order = idx[rng.permutation(m)]
            offsets = np.linspace(-1.0, 1.0, m) * min(max_spread, 0.032 * m)
            dx[order] = offsets + rng.uniform(-0.008, 0.008, size=m)
    return dx


def _generate_t1_umap(rng):
    """Generate dense triangular manifold matching Panel A left (T1)."""
    # Perturbed C1 (magenta): large left-center triangular lobe
    n_c1_pi = 2200
    a = rng.beta(1.5, 1.4, n_c1_pi)
    b = rng.beta(1.4, 1.6, n_c1_pi)
    x = -0.58 + 1.05 * a - 0.10 * b + rng.normal(0, 0.085, n_c1_pi)
    y = -0.45 + 1.18 * b + 0.08 * np.sin(2.5 * a) + rng.normal(0, 0.085, n_c1_pi)
    # Trim lower-right edge to give curved diagonal boundary with C2
    mask = (x - 0.65 * y) < 0.34
    x, y = x[mask], y[mask]
    # Add upper wing
    x2 = rng.normal(-0.05, 0.24, 650)
    y2 = rng.normal(0.45, 0.19, 650)
    c1_pi = np.column_stack([np.concatenate([x, x2]), np.concatenate([y, y2])])

    # Baseline C1 (pink): upper ridge + right upper lobe + soft backing
    n_c1_n = 1900
    a = rng.beta(1.6, 1.5, n_c1_n)
    b = rng.beta(1.8, 1.3, n_c1_n)
    xn = -0.42 + 1.12 * a + rng.normal(0, 0.09, n_c1_n)
    yn = 0.05 + 0.72 * b + rng.normal(0, 0.08, n_c1_n)
    # Soft extension down-right behind C2 upper edge
    xnb = rng.normal(0.42, 0.17, 500)
    ynb = rng.normal(0.18, 0.22, 500)
    # Soft sprinkle inside C1_PI
    xnc = rng.normal(-0.05, 0.26, 450)
    ync = rng.normal(0.32, 0.22, 450)
    c1_n = np.column_stack([
        np.concatenate([xn, xnb, xnc]),
        np.concatenate([yn, ynb, ync]),
    ])

    # Clip upper top edge softly like a flat-rounded cap
    for arr_name in ("c1_pi", "c1_n"):
        arr = c1_pi if arr_name == "c1_pi" else c1_n
        top_cap = 0.80 - 0.12 * np.abs(arr[:, 0] - 0.08) + rng.normal(0, 0.025, len(arr))
        keep = arr[:, 1] <= top_cap
        if arr_name == "c1_pi":
            c1_pi = arr[keep]
        else:
            c1_n = arr[keep]

    # Perturbed C2 (deep blue): lower-right curved wedge
    n_c2_pi = 1200
    t = rng.beta(1.3, 1.3, n_c2_pi)
    u = rng.beta(1.5, 1.8, n_c2_pi)
    xb = 0.02 + 0.68 * t + 0.10 * np.sin(np.pi * u) + rng.normal(0, 0.068, n_c2_pi)
    yb = -0.78 + 0.72 * u - 0.18 * (t - 0.5) ** 2 + rng.normal(0, 0.068, n_c2_pi)
    # Keep crescent curving down-right
    keep = (xb + 0.22 * yb) > 0.02
    c2_pi = np.column_stack([xb[keep], yb[keep]])

    # Baseline C2 (light blue): slightly right and upper halo around C2_PI
    n_c2_n = 1150
    t = rng.beta(1.6, 1.2, n_c2_n)
    u = rng.beta(1.5, 1.5, n_c2_n)
    xlb = 0.08 + 0.72 * t + rng.normal(0, 0.072, n_c2_n)
    ylb = -0.62 + 0.78 * u + rng.normal(0, 0.072, n_c2_n)
    keep = ((xlb - 0.35) ** 2 / 0.22 + (ylb + 0.20) ** 2 / 0.28) < 1.15
    c2_n = np.column_stack([xlb[keep], ylb[keep]])

    # Perturbed C3 (gold): tapering bottom-left spike
    n_c3_pi = 800
    s = rng.beta(1.2, 1.7, n_c3_pi)
    w = rng.normal(0, 1, n_c3_pi) * (0.045 + 0.16 * s)
    xg = -0.98 + 0.78 * s - 0.45 * w
    yg = -0.90 + 0.78 * s + 0.85 * w
    # Occasional outliers along bottom
    xo = rng.uniform(-0.62, 0.08, 65)
    yo = rng.uniform(-0.82, -0.35, 65)
    c3_pi = np.column_stack([np.concatenate([xg, xo]), np.concatenate([yg, yo])])

    # Baseline C3 (light yellow): nestled inside upper part of C3 spike
    n_c3_n = 550
    s = rng.beta(1.5, 1.4, n_c3_n)
    w = rng.normal(0, 1, n_c3_n) * (0.038 + 0.13 * s)
    xly = -0.82 + 0.62 * s - 0.45 * w
    yly = -0.74 + 0.66 * s + 0.85 * w
    c3_n = np.column_stack([xly, yly])

    return c1_n, c1_pi, c2_n, c2_pi, c3_n, c3_pi


def _generate_t2_umap(rng):
    """Generate irregular winged manifold + detached right tail (Panel A right, T2)."""
    # Perturbed C1 (magenta): large lower-left/central body
    n_c1_pi = 1550
    ang = rng.uniform(0, 2 * np.pi, n_c1_pi)
    rad = np.sqrt(rng.beta(1.1, 1.2, n_c1_pi))
    x = -0.28 + 0.44 * rad * np.cos(ang) + rng.normal(0, 0.045, n_c1_pi)
    y = -0.20 + 0.56 * rad * np.sin(ang) + rng.normal(0, 0.045, n_c1_pi)
    # Taper bottom tip down-right slightly
    y -= 0.18 * (x + 0.25)
    # Keep tilted diagonal boundary from C2
    keep = (x + 0.55 * y) < 0.08
    x, y = x[keep], y[keep]
    # Add small bottom-left ear
    xe = rng.normal(-0.34, 0.14, 300)
    ye = rng.normal(-0.56, 0.18, 300)
    c1_pi = np.column_stack([np.concatenate([x, xe]), np.concatenate([y, ye])])

    # Baseline C1 (pink): soft inner edge and bottom fringe
    n_c1_n = 750
    xn = rng.normal(-0.18, 0.22, n_c1_n)
    yn = rng.normal(-0.22, 0.28, n_c1_n)
    keep = ((xn + 0.20) ** 2 / 0.14 + (yn + 0.22) ** 2 / 0.26) < 1.05
    c1_n = np.column_stack([xn[keep], yn[keep]])

    # Perturbed C2 (deep blue): curved upper-right crest & right shoulder
    n_c2_pi = 680
    u = rng.beta(1.4, 1.4, n_c2_pi)
    xb = -0.32 + 0.72 * u + rng.normal(0, 0.075, n_c2_pi)
    yb = 0.20 + 0.48 * np.sin(np.pi * u) - 0.12 * u + rng.normal(0, 0.075, n_c2_pi)
    # Plus downward right shoulder
    xb2 = rng.normal(0.28, 0.11, 180)
    yb2 = rng.normal(0.24, 0.18, 180)
    c2_pi = np.column_stack([np.concatenate([xb, xb2]), np.concatenate([yb, yb2])])

    # Baseline C2 (light blue): pocket between magenta and deep blue
    n_c2_n = 480
    xlb = rng.normal(0.02, 0.20, n_c2_n)
    ylb = rng.normal(0.22, 0.18, n_c2_n)
    keep = ((xlb - 0.02) ** 2 / 0.12 + (ylb - 0.22) ** 2 / 0.11) < 1.05
    c2_n = np.column_stack([xlb[keep], ylb[keep]])

    # Detached right tail: C3 (gold + light yellow)
    n_c3_pi = 260
    s = rng.beta(1.3, 1.3, n_c3_pi)
    xg = 0.46 + 0.56 * s + rng.normal(0, 0.045, n_c3_pi)
    yg = -0.02 - 0.22 * s + rng.normal(0, 0.055, n_c3_pi)
    c3_pi = np.column_stack([xg, yg])

    n_c3_n = 160
    s = rng.beta(1.3, 1.3, n_c3_n)
    xly = 0.50 + 0.46 * s + rng.normal(0, 0.045, n_c3_n)
    yly = -0.04 - 0.19 * s + rng.normal(0, 0.050, n_c3_n)
    c3_n = np.column_stack([xly, yly])

    return c1_n, c1_pi, c2_n, c2_pi, c3_n, c3_pi


def _draw_schematic(ax, colors):
    """Draw domain-desensitized Panel A top schematic banner."""
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2.75)
    ax.axis("off")

    # Title above node array
    ax.text(2.45, 2.38, "表层阵列节点 (特征 S1+，S2-)", ha="center", va="center",
            fontsize=11.0, color="#111111")

    # Dashed selection rectangle enclosing top horizontal array
    rect = patches.Rectangle((0.35, 1.28), 4.18, 0.62, fill=False,
                             edgecolor="#222222", linewidth=1.05, linestyle=(0, (5, 3)))
    ax.add_patch(rect)

    # Top horizontal node rows (2 symmetric wings of pink + blue + center gold)
    r_node = 0.115
    # Left wing
    for i in range(5):
        cx = 0.62 + i * 0.22
        ax.add_patch(patches.Circle((cx, 1.66), r_node, fc=colors["c1_n"], ec="#222222", lw=0.65, zorder=3))
        ax.add_patch(patches.Circle((cx, 1.44), r_node, fc=colors["c1_n"], ec="#222222", lw=0.65, zorder=3))
    for i in range(2):
        cx = 1.72 + i * 0.22
        ax.add_patch(patches.Circle((cx, 1.66), r_node, fc=colors["c2_n"], ec="#222222", lw=0.65, zorder=3))
        ax.add_patch(patches.Circle((cx, 1.44), r_node, fc=colors["c2_n"], ec="#222222", lw=0.65, zorder=3))
    # Right wing
    for i in range(2):
        cx = 2.94 + i * 0.22
        ax.add_patch(patches.Circle((cx, 1.66), r_node, fc=colors["c2_n"], ec="#222222", lw=0.65, zorder=3))
        ax.add_patch(patches.Circle((cx, 1.44), r_node, fc=colors["c2_n"], ec="#222222", lw=0.65, zorder=3))
    for i in range(5):
        cx = 3.38 + i * 0.22
        ax.add_patch(patches.Circle((cx, 1.66), r_node, fc=colors["c1_n"], ec="#222222", lw=0.65, zorder=3))
        ax.add_patch(patches.Circle((cx, 1.44), r_node, fc=colors["c1_n"], ec="#222222", lw=0.65, zorder=3))

    # Central junction yellow nodes (neck)
    neck_pts = [(2.16, 1.56), (2.25, 1.35), (2.72, 1.56), (2.63, 1.35)]
    for cx, cy in neck_pts:
        ax.add_patch(patches.Circle((cx, cy), r_node, fc=colors["c3_n"], ec="#222222", lw=0.65, zorder=4))

    # Two descending neutral stem branches
    for j in range(6):
        t = j / 5.0
        xl = 2.26 - 0.56 * t
        yl = 1.15 - 0.90 * t
        xr = 2.62 + 0.56 * t
        yr = 1.15 - 0.90 * t
        ax.add_patch(patches.Circle((xl, yl), r_node * 0.95, fc=colors["stem_grey"], ec="#222222", lw=0.6, zorder=2))
        ax.add_patch(patches.Circle((xr, yr), r_node * 0.95, fc=colors["stem_grey"], ec="#222222", lw=0.6, zorder=2))

    # Horizontal transition arrow
    ax.annotate("", xy=(6.55, 1.52), xytext=(4.85, 1.52),
                arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.38",
                                color="#111111", lw=1.2))
    ax.text(5.70, 1.82, "多维探测", ha="center", va="center", fontsize=11.0, color="#111111")
    ax.text(5.70, 1.18, "T1, T2", ha="center", va="center", fontsize=10.5, color="#111111")

    # Right swatch legend (2 rows x 3 cols)
    sq_w, sq_h = 0.34, 0.32
    xs = [7.18, 7.82, 8.46]
    # Top row: 基线状态
    ax.text(7.99, 2.48, "基线状态", ha="center", va="center", fontsize=10.8, color="#111111")
    ax.plot([7.15, 7.15, 8.83, 8.83], [2.13, 2.22, 2.22, 2.13], color="#222222", lw=0.85)
    for x, c in zip(xs, [colors["c1_n"], colors["c2_n"], colors["c3_n"]]):
        ax.add_patch(patches.Rectangle((x, 1.72), sq_w, sq_h, fc=c, ec="#111111", lw=0.8))

    # Bottom row: 扰动状态
    ax.text(7.99, 1.33, "扰动状态", ha="center", va="center", fontsize=10.8, color="#111111")
    ax.plot([7.15, 7.15, 8.83, 8.83], [0.98, 1.07, 1.07, 0.98], color="#222222", lw=0.85)
    for x, c in zip(xs, [colors["c1_pi"], colors["c2_pi"], colors["c3_pi"]]):
        ax.add_patch(patches.Rectangle((x, 0.56), sq_w, sq_h, fc=c, ec="#111111", lw=0.8))


def _plot_umap_panel(ax, data_tuple, colors, meta_counts, seed=42):
    """Plot layered UMAP scatter plus black-outlined meta-node circles."""
    rng = np.random.default_rng(seed)
    c1_n, c1_pi, c2_n, c2_pi, c3_n, c3_pi = data_tuple
    layers = [
        (c1_n, colors["c1_n"], meta_counts[0]),
        (c2_n, colors["c2_n"], meta_counts[1]),
        (c3_n, colors["c3_n"], meta_counts[2]),
        (c1_pi, colors["c1_pi"], meta_counts[3]),
        (c2_pi, colors["c2_pi"], meta_counts[4]),
        (c3_pi, colors["c3_pi"], meta_counts[5]),
    ]
    # Interleave subtle background points for authentic mixing
    for pts, col, _ in layers[:3]:
        ax.scatter(pts[:, 0], pts[:, 1], s=7.0, c=col, alpha=0.92,
                   edgecolors="none", rasterized=True, zorder=1)
    for pts, col, _ in layers[3:]:
        ax.scatter(pts[:, 0], pts[:, 1], s=7.2, c=col, alpha=0.94,
                   edgecolors="none", rasterized=True, zorder=2)

    # Overlay soft fraction of baseline over perturbed edge for natural blend
    for pts, col, _ in layers[:2]:
        idx = rng.choice(len(pts), size=len(pts) // 5, replace=False)
        ax.scatter(pts[idx, 0], pts[idx, 1], s=5.8, c=col, alpha=0.58,
                   edgecolors="none", rasterized=True, zorder=2.5)

    # Meta-node circles with crisp thin black rim
    for pts, col, k in layers:
        idx = _farthest_point_indices(pts, k, rng)
        ax.scatter(pts[idx, 0], pts[idx, 1], s=30, c=col,
                   edgecolors="#111111", linewidths=0.72, zorder=4)

    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)


def _plot_strip_panel(ax, data_groups, colors, ylim, yticks, title_text, sig_labels,
                      show_ylabel=False, seed=0):
    """Plot a paired strip/beeswarm panel (3 categories x Baseline/Perturbed)."""
    pair_colors = [
        (colors["c1_n"], colors["c1_pi"]),
        (colors["c2_n"], colors["c2_pi"]),
        (colors["c3_n"], colors["c3_pi"]),
    ]
    for g_idx, ((y_n, y_pi), (cn, cp)) in enumerate(zip(data_groups, pair_colors)):
        dx_n = _beeswarm_offsets(y_n, max_spread=0.095, y_bin_frac=0.06, seed=seed + g_idx * 10 + 1)
        dx_p = _beeswarm_offsets(y_pi, max_spread=0.095, y_bin_frac=0.06, seed=seed + g_idx * 10 + 2)
        ax.scatter(g_idx - 0.19 + dx_n, y_n, s=22, c=cn, edgecolors="#222222",
                   linewidths=0.45, zorder=3, clip_on=False)
        ax.scatter(g_idx + 0.19 + dx_p, y_pi, s=22, c=cp, edgecolors="#222222",
                   linewidths=0.45, zorder=3, clip_on=False)

    ax.set_xlim(-0.55, 2.55)
    ax.set_ylim(ylim[0], ylim[1])
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["C1", "C2", "C3"], fontsize=9.8, color="#111111")
    ax.set_yticks(yticks)
    ax.tick_params(axis="y", labelsize=9.2, length=3.2, width=0.85, colors="#111111", pad=2.5)
    ax.tick_params(axis="x", length=3.0, width=0.85, colors="#111111", pad=3.0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    if show_ylabel:
        ax.set_ylabel("平均响应强度\n(归一化单位)", fontsize=9.8, color="#111111", labelpad=4)

    ax.set_title(title_text, fontsize=10.5, color="#111111", pad=12, linespacing=1.22)

    # Significance brackets
    y_br_top = ylim[1] * 0.945
    y_br_bot = ylim[1] * 0.915
    for g_idx, lab in enumerate(sig_labels):
        ax.plot([g_idx - 0.30, g_idx - 0.30, g_idx + 0.30, g_idx + 0.30],
                [y_br_bot, y_br_top, y_br_top, y_br_bot],
                color="#222222", lw=0.75, clip_on=False)
        fs = 12.0 if lab == "*" else 9.0
        va_off = ylim[1] * (0.005 if lab == "*" else 0.014)
        ax.text(g_idx, y_br_top + va_off, lab, ha="center", va="bottom",
                fontsize=fs, color="#111111", fontweight="bold" if lab == "*" else "normal")


def _make_heatmap_matrix(n_rows, n_cols_left, n_cols_right, mean_l, mean_r, std_l, std_r, rng):
    """Generate realistic Z-scored normalized accessibility-like matrix."""
    row_bias = rng.normal(0.0, 0.22, size=(n_rows, 1))
    row_scale = rng.uniform(0.75, 1.25, size=(n_rows, 1))
    col_bias_l = rng.normal(0.0, 0.14, size=(1, n_cols_left))
    col_bias_r = rng.normal(0.0, 0.14, size=(1, n_cols_right))

    # Mild vertical ordering effect like clustered domains
    vert_grad = np.linspace(-0.18, 0.20, n_rows).reshape(-1, 1)

    left = rng.normal(mean_l, std_l, size=(n_rows, n_cols_left)) * row_scale + row_bias + col_bias_l - 0.4 * vert_grad
    right = rng.normal(mean_r, std_r, size=(n_rows, n_cols_right)) * row_scale + row_bias + col_bias_r + 0.5 * vert_grad

    # Subtle bright/dark domain blocks for organic visual texture
    for _ in range(max(4, n_rows // 14)):
        r0 = rng.integers(0, n_rows - 4)
        rh = rng.integers(2, 6)
        right[r0:r0 + rh, :] += rng.normal(0.18, 0.22)
        left[r0:r0 + rh, :] -= rng.normal(0.10, 0.18)

    mat = np.concatenate([left, right], axis=1)
    return np.clip(mat, -1.5, 1.5)


def build_figure(out_png):
    rng = np.random.default_rng(20250599)
    colors = _resolve_colors()

    # Exact target aspect ratio: 1585 / 1020 = 1.5539
    fig = plt.figure(figsize=(11.2, 7.20), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel labels (A, B, C)
    # ------------------------------------------------------------------
    fig.text(0.008, 0.968, "A", fontsize=16, fontweight="bold", color="#111111", va="top")
    fig.text(0.008, 0.304, "B", fontsize=16, fontweight="bold", color="#111111", va="top")
    fig.text(0.622, 0.968, "C", fontsize=16, fontweight="bold", color="#111111", va="top")

    # ------------------------------------------------------------------
    # Panel A: Top Schematic Banner
    # ------------------------------------------------------------------
    ax_sch = fig.add_axes([0.045, 0.816, 0.558, 0.168])
    _draw_schematic(ax_sch, colors)

    # ------------------------------------------------------------------
    # Panel A: Two UMAP-like Scatter Manifolds
    # ------------------------------------------------------------------
    t1_data = _generate_t1_umap(rng)
    t2_data = _generate_t2_umap(rng)

    ax_u1 = fig.add_axes([0.068, 0.402, 0.256, 0.335])
    _plot_umap_panel(ax_u1, t1_data, colors, meta_counts=(30, 17, 15, 36, 17, 20), seed=101)
    ax_u1.set_xlim(-1.12, 0.92)
    ax_u1.set_ylim(-0.98, 0.90)

    # Title above left manifold
    fig.text(0.128, 0.774, "阶段一 (T1)\n$n = 10,728$ 样本", ha="center", va="center",
             fontsize=10.6, color="#111111", linespacing=1.20)

    # Direct labels with clean leader lines on T1
    ax_u1.annotate("核心簇\n(C1)", xy=(0.15, 0.70), xytext=(0.45, 0.92),
                   ha="center", va="bottom", fontsize=10.0, color="#111111",
                   linespacing=1.16, annotation_clip=False,
                   arrowprops=dict(arrowstyle="-", color="#111111", lw=0.85, shrinkA=2, shrinkB=2))
    ax_u1.annotate("边缘簇\n(C3)", xy=(-0.66, -0.45), xytext=(-1.12, -0.02),
                   ha="center", va="bottom", fontsize=10.0, color="#111111",
                   linespacing=1.16, annotation_clip=False,
                   arrowprops=dict(arrowstyle="-", color="#111111", lw=0.85, shrinkA=2, shrinkB=2))
    ax_u1.annotate("过渡簇\n(C2)", xy=(0.44, -0.58), xytext=(0.64, -0.92),
                   ha="center", va="top", fontsize=10.0, color="#111111",
                   linespacing=1.16, annotation_clip=False,
                   arrowprops=dict(arrowstyle="-", color="#111111", lw=0.85, shrinkA=2, shrinkB=2))

    ax_u2 = fig.add_axes([0.362, 0.415, 0.238, 0.328])
    _plot_umap_panel(ax_u2, t2_data, colors, meta_counts=(12, 7, 5, 16, 7, 6), seed=202)
    ax_u2.set_xlim(-0.85, 1.15)
    ax_u2.set_ylim(-0.88, 0.80)

    fig.text(0.481, 0.774, "阶段二 (T2)\n$n = 4,476$ 样本", ha="center", va="center",
             fontsize=10.6, color="#111111", linespacing=1.20)

    # Meta-node legend key cleanly in white space below T2
    ax_u2.scatter([0.14], [-0.14], s=44, facecolors="none", edgecolors="#111111",
                  linewidths=0.95, transform=ax_u2.transAxes, clip_on=False)
    ax_u2.text(0.19, -0.14, "1 聚合簇 ≈ 75 相似样本", transform=ax_u2.transAxes,
               ha="left", va="center", fontsize=10.0, color="#111111", clip_on=False)

    # ------------------------------------------------------------------
    # Panel B: Four Strip / Beeswarm Plots
    # ------------------------------------------------------------------
    t1_short = [
        (rng.uniform(2.0, 4.7, 30), np.clip(rng.normal(7.2, 1.65, 36), 4.1, 10.6)),
        (rng.uniform(2.1, 5.2, 17), np.clip(rng.normal(9.1, 1.55, 17), 6.2, 11.8)),
        (rng.uniform(3.9, 7.2, 15), np.clip(rng.normal(8.4, 1.65, 20), 5.8, 12.4)),
    ]
    t1_long = [
        (np.clip(rng.normal(3.6, 0.95, 30), 1.9, 6.0), np.clip(rng.normal(12.2, 2.2, 36), 8.2, 17.0)),
        (np.clip(rng.normal(4.1, 1.25, 17), 2.0, 7.0), np.clip(rng.normal(14.5, 2.3, 17), 9.8, 18.6)),
        (np.clip(rng.normal(3.5, 0.85, 15), 2.0, 5.2), np.clip(rng.normal(9.0, 1.95, 20), 5.4, 13.4)),
    ]
    t2_short = [
        (np.clip(rng.normal(2.0, 0.35, 12), 1.3, 2.9), np.clip(rng.normal(2.1, 0.35, 16), 1.4, 3.0)),
        (np.clip(rng.normal(1.85, 0.28, 7), 1.4, 2.4), np.clip(rng.normal(1.85, 0.32, 7), 1.2, 2.6)),
        (np.clip(rng.normal(4.7, 0.35, 5), 4.1, 5.3), np.clip(rng.normal(4.3, 0.55, 6), 3.4, 5.4)),
    ]
    t2_long = [
        (np.clip(rng.normal(3.3, 0.95, 12), 1.9, 5.8), np.clip(rng.normal(7.7, 1.55, 16), 4.7, 10.4)),
        (np.clip(rng.normal(2.9, 0.72, 7), 1.6, 4.1), np.clip(rng.normal(6.3, 1.15, 7), 3.8, 8.0)),
        (np.clip(rng.normal(4.5, 0.65, 5), 3.4, 5.5), np.clip(rng.normal(6.6, 0.95, 6), 5.1, 8.2)),
    ]

    ax_b1 = fig.add_axes([0.072, 0.052, 0.105, 0.198])
    _plot_strip_panel(ax_b1, t1_short, colors, ylim=(0, 20.6), yticks=[0, 5, 10, 15, 20],
                      title_text="阶段一 (T1)\n短期响应", sig_labels=["*", "*", "*"],
                      show_ylabel=True, seed=11)

    ax_b2 = fig.add_axes([0.198, 0.052, 0.105, 0.198])
    _plot_strip_panel(ax_b2, t1_long, colors, ylim=(0, 20.6), yticks=[0, 5, 10, 15, 20],
                      title_text="阶段一 (T1)\n长期响应", sig_labels=["*", "*", "*"],
                      show_ylabel=False, seed=22)

    ax_b3 = fig.add_axes([0.372, 0.052, 0.105, 0.198])
    _plot_strip_panel(ax_b3, t2_short, colors, ylim=(0, 11.4), yticks=[0, 2, 4, 6, 8, 10],
                      title_text="阶段二 (T2)\n短期响应", sig_labels=["ns", "ns", "ns"],
                      show_ylabel=True, seed=33)

    ax_b4 = fig.add_axes([0.498, 0.052, 0.105, 0.198])
    _plot_strip_panel(ax_b4, t2_long, colors, ylim=(0, 11.4), yticks=[0, 2, 4, 6, 8, 10],
                      title_text="阶段二 (T2)\n长期响应", sig_labels=["*", "*", "*"],
                      show_ylabel=False, seed=44)

    # ------------------------------------------------------------------
    # Panel C: Colorbar + Group Strips + 2x2 Heatmaps
    # ------------------------------------------------------------------
    cmap = colors["cmap"]
    norm = Normalize(vmin=-1.5, vmax=1.5)

    # Colorbar at top of Panel C
    ax_cb = fig.add_axes([0.715, 0.916, 0.215, 0.025])
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap=cmap), cax=ax_cb, orientation="horizontal")
    cb.set_ticks([-1.5, 1.5])
    cb.ax.set_xticklabels(["-1.5", "1.5"], fontsize=9.8, color="#111111")
    cb.ax.tick_params(length=2.8, width=0.8, pad=2)
    cb.outline.set_linewidth(0.85)
    cb.outline.set_edgecolor("#111111")
    ax_cb.set_title("标准化响应值 (Z-score)", fontsize=10.8, color="#111111", pad=7)

    # Column geometry for heatmaps
    x_t1, w_t1 = 0.668, 0.172
    x_t2, w_t2 = 0.850, 0.136

    # Top thin color annotation strips
    y_strip, h_strip = 0.788, 0.017
    strips = [
        (x_t1, w_t1 / 2, colors["c1_n"], "T1\nC1 (基线)"),
        (x_t1 + w_t1 / 2, w_t1 / 2, colors["c1_pi"], "T1\nC1 (扰动)"),
        (x_t2, w_t2 / 2, colors["c1_n"], "T2\nC1 (基线)"),
        (x_t2 + w_t2 / 2, w_t2 / 2, colors["c1_pi"], "T2\nC1 (扰动)"),
    ]
    for sx, sw, sc, slabel in strips:
        ax_s = fig.add_axes([sx, y_strip, sw, h_strip])
        ax_s.add_patch(patches.Rectangle((0, 0), 1, 1, fc=sc, ec="#111111", lw=0.85))
        ax_s.set_xlim(0, 1)
        ax_s.set_ylim(0, 1)
        ax_s.axis("off")
        fig.text(sx + sw / 2, y_strip + h_strip + 0.012, slabel,
                 ha="center", va="bottom", fontsize=9.2, color="#111111", linespacing=1.18)

    # Row geometry for heatmaps
    y_short, h_short = 0.376, 0.402
    y_long, h_long = 0.028, 0.324

    # Left vertical bars (短期驻留域 / 长期驻留域)
    ax_bar_s = fig.add_axes([0.646, y_short, 0.013, h_short])
    ax_bar_s.add_patch(patches.Rectangle((0, 0), 1, 1, fc=colors["bar_short"], ec="#111111", lw=0.85))
    ax_bar_s.set_xlim(0, 1)
    ax_bar_s.set_ylim(0, 1)
    ax_bar_s.axis("off")
    fig.text(0.635, y_short + h_short / 2, "短期驻留域", rotation=90,
             ha="center", va="center", fontsize=10.5, color="#111111")

    ax_bar_l = fig.add_axes([0.646, y_long, 0.013, h_long])
    ax_bar_l.add_patch(patches.Rectangle((0, 0), 1, 1, fc=colors["bar_long"], ec="#111111", lw=0.85))
    ax_bar_l.set_xlim(0, 1)
    ax_bar_l.set_ylim(0, 1)
    ax_bar_l.axis("off")
    fig.text(0.635, y_long + h_long / 2, "长期驻留域", rotation=90,
             ha="center", va="center", fontsize=10.5, color="#111111")

    # Heatmap matrices
    m_t1_s = _make_heatmap_matrix(88, 36, 36, mean_l=-0.34, mean_r=0.36, std_l=0.68, std_r=0.68, rng=rng)
    m_t2_s = _make_heatmap_matrix(88, 13, 13, mean_l=-0.06, mean_r=0.09, std_l=0.82, std_r=0.82, rng=rng)
    m_t1_l = _make_heatmap_matrix(68, 36, 36, mean_l=-0.62, mean_r=0.68, std_l=0.60, std_r=0.62, rng=rng)
    m_t2_l = _make_heatmap_matrix(68, 13, 13, mean_l=-0.50, mean_r=0.58, std_l=0.66, std_r=0.66, rng=rng)

    hm_specs = [
        (x_t1, y_short, w_t1, h_short, m_t1_s),
        (x_t2, y_short, w_t2, h_short, m_t2_s),
        (x_t1, y_long, w_t1, h_long, m_t1_l),
        (x_t2, y_long, w_t2, h_long, m_t2_l),
    ]
    for hx, hy, hw, hh, mat in hm_specs:
        ax_h = fig.add_axes([hx, hy, hw, hh])
        ax_h.imshow(mat, cmap=cmap, norm=norm, aspect="auto", interpolation="nearest")
        ax_h.set_xticks([])
        ax_h.set_yticks([])
        for sp in ax_h.spines.values():
            sp.set_visible(True)
            sp.set_color("#111111")
            sp.set_linewidth(0.85)

    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
