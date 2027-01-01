# -*- coding: utf-8 -*-
"""
d08917 — 酶筛选流程图与分子相似性网络图 (高密复合数据面板, Cell 风格)
1:1 纯代码 Matplotlib 复刻（全中文脱敏版，零外部数据依赖，支持主题换色）
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
import numpy as np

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

# Original reference aspect ratio: 2972 x 2612 (AR = 1.137825)
FIG_W = 12.4
FIG_H = FIG_W * (2612.0 / 2972.0)
X_MAX = 100.0
Y_MAX = 100.0 * (2612.0 / 2972.0)  # 87.887


def xf(frac: float) -> float:
    return frac * X_MAX


def yf(frac_from_top: float) -> float:
    return (1.0 - frac_from_top) * Y_MAX


def build_colors():
    """Return default reference palette or theme-recolored palette when env vars are set."""
    recolor_on = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_on or cmap_name:
        if cmap_name:
            cm = plt.get_cmap(cmap_name)
            pal = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.12, 0.90, 9)]
        else:
            raw = list(get_palette("auto"))
            while len(raw) < 9:
                raw.extend(raw)
            pal = raw[:9]
        return {
            "recolor": True,
            "teal": pal[0],
            "teal_dark": pal[0],
            "teal_bar": pal[0],
            "salmon": pal[1],
            "salmon_dark": pal[1],
            "grey_node": pal[2],
            "grey_edge": "#B8C0CC",
            "mod_dot": pal[3],
            "c_3a": pal[4],
            "c_7a": pal[0],
            "c_12a": pal[1],
            "c_3b": pal[5],
            "c_7b": pal[6],
            "c_12b": pal[7],
            "arrow_fill": pal[0],
            "recomb_fill": "#CFD8E3",
            "dash_line": pal[2],
            "ssn_border": pal[0],
            "chrom_grey": pal[8],
        }

    return {
        "recolor": False,
        "teal": "#7DB6B5",
        "teal_dark": "#569B9A",
        "teal_bar": "#6EA3A3",
        "salmon": "#F4ABA6",
        "salmon_dark": "#E68D88",
        "grey_node": "#545557",
        "grey_edge": "#C8CACA",
        "mod_dot": "#80C66D",
        "c_3a": "#2C653A",
        "c_7a": "#285BAA",
        "c_12a": "#EE2A2B",
        "c_3b": "#F89132",
        "c_7b": "#8F262B",
        "c_12b": "#A75BA5",
        "arrow_fill": "#8A8C8E",
        "recomb_fill": "#C9CBCD",
        "dash_line": "#B5B7B9",
        "ssn_border": "#B8BABA",
        "chrom_grey": "#8C8E90",
    }


def draw_gene_arrow(ax, x0, x1, yc, h, head_w, facecolor, label="", fontsize=8.5,
                    edgecolor="#1A1A1A", lw=1.05, text_color="#111111", z=5):
    """Horizontal block arrow representing a functional module."""
    y0, y1 = yc - h / 2.0, yc + h / 2.0
    xs = x1 - head_w
    pts = [
        (x0, y0),
        (xs, y0),
        (xs, y0 - h * 0.24),
        (x1, yc),
        (xs, y1 + h * 0.24),
        (xs, y1),
        (x0, y1),
    ]
    poly = Polygon(pts, closed=True, facecolor=facecolor, edgecolor=edgecolor, lw=lw, zorder=z)
    ax.add_patch(poly)
    if label:
        ax.text(
            (x0 + xs) / 2.0,
            yc,
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            fontweight="bold",
            color=text_color,
            zorder=z + 1,
        )


def draw_promoter(ax, x, y_base, h=2.3, w=1.45, label="", fontsize=7.6, lw=1.0, z=6):
    """Bent promoter arrow above a DNA backbone."""
    ax.plot([x, x, x + w], [y_base, y_base + h, y_base + h], color="#1A1A1A", lw=lw, zorder=z)
    ax.annotate(
        "",
        xy=(x + w + 0.45, y_base + h),
        xytext=(x + w - 0.15, y_base + h),
        arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=lw, mutation_scale=7.5),
        zorder=z,
    )
    if label:
        ax.text(x - 0.25, y_base + h + 0.35, label, ha="right", va="bottom",
                fontsize=fontsize, fontweight="bold", color="#1A1A1A", zorder=z + 1)


def draw_dna_breaks(ax, x_left, x_right, yc, lw=1.1, z=4):
    """DNA backbone line with double-slash breaks at both ends."""
    ax.plot([x_left, x_right], [yc, yc], color="#1A1A1A", lw=lw, zorder=z)
    for xb in (x_left + 0.35, x_right - 0.35):
        for dx in (-0.28, 0.28):
            ax.plot([xb + dx - 0.35, xb + dx + 0.35], [yc - 1.05, yc + 1.05],
                    color="#FFFFFF", lw=2.3, zorder=z + 2)
            ax.plot([xb + dx - 0.35, xb + dx + 0.35], [yc - 1.05, yc + 1.05],
                    color="#1A1A1A", lw=0.95, zorder=z + 3)


def draw_peak_trace(ax, x0, x1, y_base, h_max, peaks, split_x=None, c_left=None, c_right=None, lw=1.25):
    """Draw a smooth Gaussian/skewed chromatographic trace."""
    t = np.linspace(0.0, 1.0, 260)
    y = np.zeros_like(t)
    for pos, amp, sigma in peaks:
        y += amp * np.exp(-0.5 * ((t - pos) / sigma) ** 2)
    xs = x0 + t * (x1 - x0)
    ys = y_base + y * h_max
    if split_x is None:
        ax.plot(xs, ys, color=c_left, lw=lw, solid_capstyle="round", zorder=5)
    else:
        idx = np.searchsorted(t, split_x)
        ax.plot(xs[: idx + 1], ys[: idx + 1], color=c_left, lw=lw, solid_capstyle="round", zorder=5)
        ax.plot(xs[idx:], ys[idx:], color=c_right, lw=lw, solid_capstyle="round", zorder=5)


def draw_polycyclic_2d(ax, ox, oy, scale=1.0, lw=1.25):
    """Draw generic fused 6-6-6-5 core scaffold (Panel B)."""
    s = scale
    # Hexagon vertex offset
    dx = s * 0.866
    dy = s * 0.50

    # Ring A (bottom-left)
    A0 = (ox, oy)
    A1 = (ox, oy + s)
    A2 = (ox + dx, oy + s + dy)
    A3 = (ox + 2 * dx, oy + s)
    A4 = (ox + 2 * dx, oy)
    A5 = (ox + dx, oy - dy)

    # Ring B (fused to A3-A4)
    B1 = (ox + 3 * dx, oy + s + dy)
    B2 = (ox + 4 * dx, oy + s)
    B3 = (ox + 4 * dx, oy)
    B4 = (ox + 3 * dx, oy - dy)

    # Ring C (fused to B1-B2, shifted up-right)
    C1 = (ox + 3 * dx, oy + 2 * s + dy)
    C2 = (ox + 4 * dx, oy + 2 * s + 2 * dy)
    C3 = (ox + 5 * dx, oy + 2 * s + dy)
    C4 = (ox + 5 * dx, oy + s + dy)

    # Ring D (5-membered ring fused to C3-C4)
    D1 = (ox + 5 * dx + 0.96 * s, oy + 2 * s + 0.84 * dy)
    D2 = (ox + 5 * dx + 1.54 * s, oy + 1.48 * s + 0.98 * dy)
    D3 = (ox + 5 * dx + 0.96 * s, oy + s + 0.14 * dy)

    bonds = [
        (A0, A1), (A1, A2), (A2, A3), (A3, A4), (A4, A5), (A5, A0),
        (A3, B1), (B1, B2), (B2, B3), (B3, B4), (B4, A4),
        (B1, C1), (C1, C2), (C2, C3), (C3, C4), (C4, B2),
        (C3, D1), (D1, D2), (D2, D3), (D3, C4),
    ]
    for p, q in bonds:
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#111111", lw=lw, solid_capstyle="round", zorder=5)

    # Solid wedge methyls at A3 and C3
    for base, tip in [
        (A3, (A3[0], A3[1] + 0.95 * s)),
        (C3, (C3[0], C3[1] + 0.95 * s)),
    ]:
        w = Polygon([base, (tip[0] - 0.17 * s, tip[1]), (tip[0] + 0.17 * s, tip[1])],
                    closed=True, facecolor="#111111", edgecolor="#111111", lw=0.4, zorder=6)
        ax.add_patch(w)

    # Dashed wedge at D1 pointing up-right
    d1_tip = (D1[0] + 0.36 * s, D1[1] + 0.96 * s)
    for k in range(1, 6):
        frac = k / 5.5
        cx = D1[0] + frac * (d1_tip[0] - D1[0])
        cy = D1[1] + frac * (d1_tip[1] - D1[1])
        half = 0.14 * s * frac
        ax.plot([cx - half, cx + half * 0.9], [cy + half * 0.3, cy - half * 0.3],
                color="#111111", lw=0.95, zorder=6)

    # Side chain from D1 -> C22 -> C23 -> C24(=O)-OH
    SC1 = d1_tip
    SC2 = (SC1[0] + 0.92 * s, SC1[1] - 0.25 * s)
    SC3 = (SC2[0] + 0.68 * s, SC2[1] + 0.62 * s)
    SC4 = (SC3[0] + 0.92 * s, SC3[1] - 0.25 * s)
    SC_O = (SC4[0] + 0.32 * s, SC4[1] + 0.72 * s)
    SC_OH = (SC4[0] + 0.18 * s, SC4[1] - 0.78 * s)
    # Methyl branch at SC1
    SC_ME = (SC1[0] - 0.56 * s, SC1[1] + 0.56 * s)

    for p, q in [(SC1, SC_ME), (SC1, SC2), (SC2, SC3), (SC3, SC4), (SC4, SC_OH)]:
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#111111", lw=lw, solid_capstyle="round", zorder=5)
    # Double bond C=O
    for off in (-0.09 * s, 0.09 * s):
        ax.plot([SC4[0] + off, SC_O[0] + off], [SC4[1], SC_O[1]], color="#111111", lw=lw * 0.85, zorder=5)

    # Substituents R1, R2, R3
    ax.plot([A0[0], A0[0] - 0.62 * s], [A0[1], A0[1] - 0.35 * s], color="#111111", lw=lw, zorder=5)
    ax.text(A0[0] - 0.72 * s, A0[1] - 0.42 * s, "R1", ha="right", va="top", fontsize=9.0, fontweight="bold")

    ax.plot([B4[0], B4[0] + 0.58 * s], [B4[1], B4[1] - 0.40 * s], color="#111111", lw=lw, zorder=5)
    ax.text(B4[0] + 0.66 * s, B4[1] - 0.44 * s, "R2", ha="left", va="top", fontsize=9.0, fontweight="bold")

    ax.plot([C2[0], C2[0]], [C2[1], C2[1] + 0.62 * s], color="#111111", lw=lw, zorder=5)
    ax.text(C2[0], C2[1] + 0.76 * s, "R3", ha="center", va="bottom", fontsize=9.0, fontweight="bold")

    ax.text(SC_O[0] + 0.05 * s, SC_O[1] + 0.15 * s, "O", ha="left", va="bottom", fontsize=8.5, fontweight="bold")
    ax.text(SC_OH[0] + 0.08 * s, SC_OH[1] - 0.10 * s, "OH", ha="left", va="top", fontsize=8.5, fontweight="bold")

    # Stereocenter H marks (matching Cell diagram density)
    ax.plot([A4[0], A4[0]], [A4[1], A4[1] - 0.56 * s], color="#111111", lw=lw * 0.85, zorder=5)
    ax.text(A4[0], A4[1] - 0.64 * s, "H", ha="center", va="top", fontsize=7.6, fontweight="bold")
    ax.text(B1[0] - 0.15 * s, B1[1] - 0.25 * s, "H", ha="right", va="top", fontsize=7.2, fontweight="bold")
    ax.text(B2[0] - 0.18 * s, B2[1] + 0.20 * s, "H", ha="right", va="bottom", fontsize=7.2, fontweight="bold")
    ax.text(C4[0] - 0.15 * s, C4[1] + 0.18 * s, "H", ha="right", va="bottom", fontsize=7.2, fontweight="bold")


def draw_polycyclic_3d(ax, ox, oy, scale=1.0, c_alpha="#569B9A", c_beta="#E68D88", lw=1.4):
    """Draw 3D chair-conformation four-ring skeleton with C3/C7/C12 α/β indicators (Panel C)."""
    s = scale
    # Ring A chair (left)
    A0 = (ox + 0.15 * s, oy + 0.95 * s)   # C3 (leftmost tip)
    A1 = (ox + 1.05 * s, oy + 2.15 * s)   # C2
    A2 = (ox + 2.35 * s, oy + 2.00 * s)   # C1
    A3 = (ox + 2.85 * s, oy + 3.05 * s)   # C10
    A4 = (ox + 1.75 * s, oy + 0.50 * s)   # C4
    A5 = (ox + 3.05 * s, oy + 1.60 * s)   # C5

    # Ring B chair (bottom-middle; C7 clearly exposed on lower-front edge)
    B1 = (ox + 4.05 * s, oy + 0.95 * s)   # C6
    B2 = (ox + 5.15 * s, oy + 2.05 * s)   # C7 (front-exposed, generous space below C12!)
    B3 = (ox + 4.95 * s, oy + 3.25 * s)   # C8
    B4 = (ox + 3.85 * s, oy + 2.85 * s)   # C9

    # Ring C chair (upper-right)
    C1 = (ox + 4.75 * s, oy + 4.30 * s)   # C11
    C2 = (ox + 6.20 * s, oy + 4.25 * s)   # C12
    C3 = (ox + 7.20 * s, oy + 3.85 * s)   # C13
    C4 = (ox + 6.35 * s, oy + 2.95 * s)   # C14

    # Ring D 5-membered (right)
    D1 = (ox + 8.15 * s, oy + 3.50 * s)   # C17
    D2 = (ox + 8.75 * s, oy + 2.45 * s)   # C16
    D3 = (ox + 7.55 * s, oy + 2.20 * s)   # C15

    # Draw chair rings
    pts_a = [A0, A4, A5, A3, A2, A1]
    for i in range(len(pts_a)):
        p, q = pts_a[i], pts_a[(i + 1) % len(pts_a)]
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#111111", lw=lw, solid_capstyle="round", zorder=5)

    for p, q in [(A5, B1), (B1, B2), (B2, B3), (B3, B4), (B4, A3)]:
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#111111", lw=lw, solid_capstyle="round", zorder=5)

    for p, q in [(B4, C1), (C1, C2), (C2, C3), (C3, C4), (C4, B3)]:
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#111111", lw=lw, solid_capstyle="round", zorder=5)

    for p, q in [(C3, D1), (D1, D2), (D2, D3), (D3, C4)]:
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#111111", lw=lw, solid_capstyle="round", zorder=5)

    # Angular methyls at C10 (A3) and C13 (C3)
    for base, h_up in [(A3, 1.50 * s), (C3, 1.45 * s)]:
        ax.plot([base[0], base[0]], [base[1], base[1] + h_up], color="#111111", lw=lw * 1.15, zorder=6)

    # Side chain off D1
    SC0 = D1
    SC1 = (SC0[0] + 0.55 * s, SC0[1] + 1.05 * s)
    SC_ME = (SC1[0] - 0.55 * s, SC1[1] + 0.68 * s)
    SC2 = (SC1[0] + 1.05 * s, SC1[1] + 0.35 * s)
    SC3 = (SC2[0] + 0.85 * s, SC2[1] - 0.45 * s)
    SC4 = (SC3[0] + 0.90 * s, SC3[1] + 0.30 * s)
    SC_O = (SC4[0] + 0.08 * s, SC4[1] + 0.98 * s)
    SC_OH = (SC4[0] + 0.55 * s, SC4[1] - 0.70 * s)

    for k in range(1, 5):
        frac = k / 4.8
        cx = SC0[0] + frac * (SC1[0] - SC0[0])
        cy = SC0[1] + frac * (SC1[1] - SC0[1])
        ax.plot([cx - 0.14 * s, cx + 0.14 * s], [cy + 0.08 * s, cy - 0.08 * s],
                color="#111111", lw=1.05, zorder=6)
    for p, q in [(SC1, SC_ME), (SC1, SC2), (SC2, SC3), (SC3, SC4), (SC4, SC_OH)]:
        ax.plot([p[0], q[0]], [p[1], q[1]], color="#111111", lw=lw, solid_capstyle="round", zorder=5)
    for off in (-0.11 * s, 0.11 * s):
        ax.plot([SC4[0] + off, SC_O[0] + off], [SC4[1], SC_O[1]], color="#111111", lw=lw * 0.85, zorder=5)
    ax.text(SC_O[0], SC_O[1] + 0.16 * s, "O", ha="center", va="bottom", fontsize=9.2, fontweight="bold")
    ax.text(SC_OH[0] + 0.06 * s, SC_OH[1] - 0.10 * s, "OH", ha="left", va="top", fontsize=9.2, fontweight="bold")

    # C3 axial/equatorial α / β labels (wide clean separation)
    ax.plot([A0[0], A0[0] - 0.72 * s], [A0[1], A0[1] + 0.65 * s], color="#111111", lw=lw, zorder=6)
    ax.plot([A0[0], A0[0]], [A0[1], A0[1] - 0.90 * s], color="#111111", lw=lw, zorder=6)
    ax.text(A0[0] - 0.78 * s, A0[1] + 0.70 * s, r"$\beta$", ha="right", va="bottom",
            fontsize=11.8, fontweight="bold", color=c_beta, zorder=7)
    ax.text(A0[0], A0[1] - 0.98 * s, r"$\alpha$", ha="center", va="top",
            fontsize=11.8, fontweight="bold", color=c_alpha, zorder=7)
    ax.text(A0[0] + 0.25 * s, A0[1] - 0.22 * s, "3", ha="left", va="top",
            fontsize=10.2, fontweight="bold", color="#111111", zorder=7)

    # C7 axial/equatorial α / β labels (wide clean separation, zero overlap!)
    ax.plot([B2[0], B2[0] + 0.85 * s], [B2[1], B2[1] + 0.15 * s], color="#111111", lw=lw, zorder=6)
    ax.plot([B2[0], B2[0]], [B2[1], B2[1] - 1.05 * s], color="#111111", lw=lw, zorder=6)
    ax.text(B2[0] + 0.96 * s, B2[1] + 0.18 * s, r"$\beta$", ha="left", va="center",
            fontsize=11.8, fontweight="bold", color=c_beta, zorder=7)
    ax.text(B2[0], B2[1] - 1.15 * s, r"$\alpha$", ha="center", va="top",
            fontsize=11.8, fontweight="bold", color=c_alpha, zorder=7)
    ax.text(B2[0] - 0.22 * s, B2[1] - 0.28 * s, "7", ha="right", va="top",
            fontsize=10.2, fontweight="bold", color="#111111", zorder=7)

    # C12 axial/equatorial α / β labels (wide clean separation)
    ax.plot([C2[0], C2[0] + 0.38 * s], [C2[1], C2[1] + 0.85 * s], color="#111111", lw=lw, zorder=6)
    ax.plot([C2[0], C2[0]], [C2[1], C2[1] - 0.92 * s], color="#111111", lw=lw, zorder=6)
    ax.text(C2[0] + 0.44 * s, C2[1] + 0.90 * s, r"$\beta$", ha="left", va="bottom",
            fontsize=11.8, fontweight="bold", color=c_beta, zorder=7)
    ax.text(C2[0], C2[1] - 1.00 * s, r"$\alpha$", ha="center", va="top",
            fontsize=11.8, fontweight="bold", color=c_alpha, zorder=7)
    ax.text(C2[0] - 0.26 * s, C2[1] + 0.20 * s, "12", ha="right", va="bottom",
            fontsize=10.2, fontweight="bold", color="#111111", zorder=7)


def generate_ssn_cluster(rng, cx, cy, rx, ry, n_nodes, edge_prob=0.14, n_mod=0,
                         special_specs=None, max_edge_dist=None):
    """Generate one organic force-like SSN cluster with edges, MOD green dots, and colored hits."""
    # Sample nodes slightly denser near core, avoiding degenerate stacking
    angles = rng.uniform(0, 2 * np.pi, n_nodes)
    radii = rng.beta(1.25, 1.35, n_nodes)
    px = cx + np.cos(angles) * radii * rx
    py = cy + np.sin(angles) * radii * ry
    # Gentle repulsion relaxation for crisp visual packing
    if n_nodes > 3:
        min_d = max(0.32, min(rx, ry) / max(np.sqrt(n_nodes) * 0.85, 1.5))
        for _ in range(8):
            dx = px[:, None] - px[None, :]
            dy = py[:, None] - py[None, :]
            d2 = dx * dx + dy * dy + 1e-6
            d = np.sqrt(d2)
            mask = (d < min_d) & (d > 1e-3)
            if not np.any(mask):
                break
            push = np.where(mask, (min_d - d) * 0.28 / d, 0.0)
            px += (dx * push).sum(axis=1)
            py += (dy * push).sum(axis=1)
            # soft pull back to ellipse
            nx = (px - cx) / max(rx, 1e-3)
            ny = (py - cy) / max(ry, 1e-3)
            r_norm = np.sqrt(nx * nx + ny * ny)
            over = np.maximum(0.0, r_norm - 1.0)
            px -= (nx * over * 0.35 * rx)
            py -= (ny * over * 0.35 * ry)

    pts = np.column_stack([px, py])
    edges = []
    if n_nodes >= 2:
        if max_edge_dist is None:
            max_edge_dist = max(rx, ry) * (0.62 if n_nodes > 40 else 0.92)
        for i in range(n_nodes):
            for j in range(i + 1, n_nodes):
                dist = np.hypot(pts[i, 0] - pts[j, 0], pts[i, 1] - pts[j, 1])
                if dist <= max_edge_dist and rng.random() < edge_prob:
                    edges.append((pts[i], pts[j]))
        # Ensure minimum spanning connectivity hint
        if n_nodes <= 30 and len(edges) < n_nodes - 1:
            for i in range(1, n_nodes):
                j = int(np.argmin(np.hypot(pts[:i, 0] - pts[i, 0], pts[:i, 1] - pts[i, 1])))
                edges.append((pts[i], pts[j]))

    mod_idx = []
    if n_mod > 0:
        mod_idx = list(rng.choice(n_nodes, size=min(n_mod, n_nodes), replace=False))

    specials = []
    if special_specs:
        # special_specs = list of (color_key, rel_dx, rel_dy)
        for ckey, rdx, rdy in special_specs:
            specials.append((ckey, cx + rdx * rx, cy + rdy * ry))

    return pts, edges, mod_idx, specials


def draw_ssn_panel(ax, C):
    """Draw the bottom dense Sequence Similarity Network (SSN) panel and its legend."""
    rng = np.random.default_rng(202408917)

    # Outer frame
    bx0, bx1 = xf(0.008), xf(0.992)
    by0, by1 = yf(0.992), yf(0.706)
    ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0,
                           facecolor="#FFFFFF", edgecolor=C["ssn_border"], lw=1.25, zorder=1))

    all_edges = []
    grey_x, grey_y = [], []
    mod_x, mod_y = [], []
    spec_pts = []  # (ckey, x, y)

    # Helper to add cluster specified in fractional coords
    def add_cl(fx, fy, frx, fry, n, ep=0.14, n_mod=0, specs=None, med=None):
        cx, cy = xf(fx), yf(fy)
        rx, ry = frx * X_MAX, fry * Y_MAX
        pts, edges, midx, sp = generate_ssn_cluster(
            rng, cx, cy, rx, ry, n, edge_prob=ep, n_mod=n_mod, special_specs=specs,
            max_edge_dist=med * X_MAX if med is not None else None,
        )
        all_edges.extend(edges)
        mset = set(midx)
        for i in range(len(pts)):
            if i in mset:
                mod_x.append(pts[i, 0])
                mod_y.append(pts[i, 1])
            else:
                grey_x.append(pts[i, 0])
                grey_y.append(pts[i, 1])
        spec_pts.extend(sp)

    # === Row 1: Giant hero clusters (yf = 0.715..0.818) ===
    # Main mega cluster on left
    add_cl(0.100, 0.768, 0.072, 0.050, 390, ep=0.11, n_mod=6,
           specs=[("c_3a", -0.35, -0.52), ("c_3a", -0.22, -0.60)], med=0.044)
    # Left satellite puff
    add_cl(0.032, 0.728, 0.015, 0.014, 22, ep=0.28, n_mod=1)
    # Bridge link from mega cluster right
    add_cl(0.184, 0.752, 0.008, 0.009, 4, ep=0.65, n_mod=0)

    # Cluster 2 (7α blue cluster)
    add_cl(0.246, 0.758, 0.031, 0.030, 74, ep=0.17, n_mod=2,
           specs=[("c_7a", -0.10, -0.50), ("c_7a", 0.08, -0.45), ("c_7a", -0.18, -0.72), ("c_7a", -0.02, -0.66)])
    # Cluster 3
    add_cl(0.335, 0.760, 0.024, 0.025, 46, ep=0.20, n_mod=2)
    # Cluster 4 (sparse irregular)
    add_cl(0.425, 0.761, 0.028, 0.022, 30, ep=0.18, n_mod=2)
    # Cluster 5 (7α blue upper)
    add_cl(0.517, 0.758, 0.031, 0.027, 58, ep=0.18, n_mod=2,
           specs=[("c_7a", -0.18, 0.42), ("c_7a", 0.04, 0.34), ("c_7a", -0.02, 0.56)])
    # Loose 3β orange bridge cluster
    add_cl(0.594, 0.755, 0.018, 0.018, 5, ep=0.45, n_mod=2,
           specs=[("c_3b", -0.45, 0.25)])
    # Cluster 6
    add_cl(0.660, 0.759, 0.024, 0.025, 48, ep=0.19, n_mod=2)
    # Cluster 7 (dense oval)
    add_cl(0.750, 0.764, 0.036, 0.030, 92, ep=0.15, n_mod=4)
    # Cluster 8 (3α green upper)
    add_cl(0.831, 0.758, 0.021, 0.024, 44, ep=0.21, n_mod=2,
           specs=[("c_3a", -0.18, 0.72), ("c_3a", 0.14, 0.80)])
    # Cluster 9
    add_cl(0.896, 0.759, 0.021, 0.021, 34, ep=0.22, n_mod=1)
    # Cluster 10
    add_cl(0.958, 0.761, 0.019, 0.018, 28, ep=0.22, n_mod=1)

    # === Row 2: Medium clusters (yf = 0.822..0.862) ===
    row2 = [
        (0.036, 0.836, 0.020, 0.018, 28, 1, None),
        (0.088, 0.838, 0.017, 0.014, 18, 1, None),
        (0.132, 0.838, 0.017, 0.014, 22, 1, None),
        (0.178, 0.838, 0.018, 0.013, 19, 1, None),
        (0.226, 0.838, 0.018, 0.014, 20, 0, None),
        (0.278, 0.838, 0.020, 0.015, 25, 1, None),
        (0.326, 0.839, 0.018, 0.014, 18, 1, None),
        (0.372, 0.839, 0.015, 0.013, 14, 0, None),
        (0.418, 0.840, 0.018, 0.014, 17, 1, [("c_7a", -0.25, -0.30), ("c_7a", 0.25, -0.35), ("c_7a", 0.05, -0.60)]),
        (0.464, 0.839, 0.016, 0.013, 16, 1, None),
        (0.510, 0.839, 0.016, 0.012, 14, 1, None),
        (0.556, 0.839, 0.015, 0.012, 13, 0, None),
        (0.598, 0.838, 0.016, 0.013, 12, 1, [("c_3b", -0.55, 0.45), ("c_3b", 0.15, 0.50)]),
        (0.648, 0.839, 0.017, 0.013, 16, 1, None),
        (0.696, 0.840, 0.016, 0.012, 13, 0, None),
        (0.742, 0.840, 0.015, 0.012, 13, 1, None),
        (0.786, 0.839, 0.014, 0.012, 11, 0, None),
        (0.832, 0.839, 0.017, 0.014, 18, 1, [("c_3a", -0.30, -0.35), ("c_3a", 0.20, -0.45), ("c_3a", 0.45, -0.20)]),
        (0.882, 0.840, 0.016, 0.013, 14, 1, None),
        (0.928, 0.840, 0.014, 0.012, 11, 0, None),
        (0.969, 0.840, 0.014, 0.012, 12, 1, None),
    ]
    for fx, fy, frx, fry, n, nmod, sp in row2:
        add_cl(fx, fy, frx, fry, n, ep=0.28, n_mod=nmod, specs=sp)

    # === Row 3: Small clusters with multiple functional hits (yf = 0.867..0.896) ===
    n_r3 = 26
    r3_xs = np.linspace(0.025, 0.975, n_r3)
    r3_specials = {
        2: [("c_3a", -0.1, 0.2), ("c_3a", 0.35, -0.2)],
        5: [("c_7a", -0.35, 0.2), ("c_7a", 0.05, 0.4), ("c_7a", 0.30, -0.25), ("c_7a", -0.10, -0.35)],
        7: [("c_7a", -0.15, -0.35), ("c_7a", 0.25, -0.45)],
        9: [("c_3a", 0.0, 0.2)],
        12: [("c_3a", -0.2, 0.2)],
        14: [("c_3a", 0.1, 0.2)],
        16: [("c_12a", -0.35, -0.1), ("c_12a", 0.15, 0.35), ("c_12a", 0.30, -0.30)],
        18: [("c_3b", -0.25, -0.25), ("c_3b", 0.20, -0.35), ("c_3b", 0.05, 0.15)],
        20: [("c_3b", -0.30, 0.25), ("c_3b", 0.15, 0.35), ("c_3b", 0.30, -0.20), ("c_3b", -0.15, -0.30)],
        22: [("c_3b", -0.20, 0.35), ("c_3b", 0.25, 0.15), ("c_3b", 0.05, -0.30)],
    }
    for i, fx in enumerate(r3_xs):
        fy = 0.878 + rng.uniform(-0.004, 0.005)
        n = int(rng.integers(7, 13))
        nmod = 1 if rng.random() < 0.55 else 0
        add_cl(fx, fy, 0.0115, 0.010, n, ep=0.38, n_mod=nmod, specs=r3_specials.get(i))

    # === Row 4: Tiny pairs/triplets/quads (yf = 0.900..0.916) ===
    n_r4 = 42
    r4_xs = np.linspace(0.020, 0.980, n_r4)
    r4_specials = {
        8: [("c_7b", -0.15, 0.2), ("c_7b", 0.35, -0.2)],
        11: [("c_3a", 0.0, 0.0)],
        12: [("c_7a", 0.15, 0.1)],
    }
    for i, fx in enumerate(r4_xs):
        fy = 0.908 + rng.uniform(-0.0025, 0.0025)
        n = int(rng.integers(2, 6))
        nmod = 1 if rng.random() < 0.30 else 0
        add_cl(fx, fy, 0.0068, 0.0055, n, ep=0.65, n_mod=nmod, specs=r4_specials.get(i))

    # === Row 5: Dense neat grid of isolated singletons (3 lines, yf = 0.922, 0.933, 0.944) ===
    s_xs = np.linspace(0.018, 0.982, 88)
    for r_idx, fy in enumerate((0.922, 0.9325, 0.943)):
        for c_idx, fx in enumerate(s_xs):
            px = xf(fx) + rng.uniform(-0.08, 0.08)
            py = yf(fy) + rng.uniform(-0.06, 0.06)
            if rng.random() < 0.065:
                mod_x.append(px)
                mod_y.append(py)
            else:
                grey_x.append(px)
                grey_y.append(py)
            if r_idx == 1 and c_idx == 17:
                spec_pts.append(("c_7b", px, py))
            if r_idx == 1 and c_idx == 18:
                spec_pts.append(("c_7b", px, py))
            if r_idx == 0 and c_idx == 79:
                spec_pts.append(("c_12b", px, py))

    # Render intra-cluster edges cleanly via LineCollection
    if all_edges:
        lc = LineCollection(all_edges, colors=C["grey_edge"], linewidths=0.60, alpha=0.78, zorder=2)
        ax.add_collection(lc)

    # Render dark grey nodes (in recolor mode they shift strongly to palette[2]!)
    ax.scatter(grey_x, grey_y, s=22.0, c=C["grey_node"], edgecolors="none", zorder=3)
    # Render bright green MOD dots
    ax.scatter(mod_x, mod_y, s=28.0, c=C["mod_dot"], edgecolors="#FFFFFF", linewidths=0.25, zorder=4)
    # Render colored functional hits with crisp black rim
    for ckey, px, py in spec_pts:
        ax.scatter([px], [py], s=92.0, c=C[ckey], edgecolors="#111111", linewidths=1.25, zorder=6)

    # Bottom Legend inside SSN box (single crisp horizontal row)
    leg_y = yf(0.973)
    leg_items = [
        ("mod_dot", "MOD", False, 0.036),
        ("c_3a", r"3$\alpha$-型", True, 0.145),
        ("c_7a", r"7$\alpha$-型", True, 0.285),
        ("c_12a", r"12$\alpha$-型", True, 0.432),
        ("c_3b", r"3$\beta$-型", True, 0.590),
        ("c_7b", r"7$\beta$-型", True, 0.735),
        ("c_12b", r"12$\beta$-型", True, 0.875),
    ]
    for ckey, txt, rim, fx in leg_items:
        lx = xf(fx)
        if rim:
            ax.scatter([lx], [leg_y], s=132.0, c=C[ckey], edgecolors="#111111", linewidths=1.35, zorder=7)
        else:
            ax.scatter([lx], [leg_y], s=44.0, c=C[ckey], edgecolors="none", zorder=7)
        ax.text(lx + 1.65, leg_y, txt, ha="left", va="center",
                fontsize=11.8, fontweight="bold", color="#111111", zorder=7)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    C = build_colors()

    fig = plt.figure(figsize=(FIG_W, FIG_H), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, X_MAX)
    ax.set_ylim(0.0, Y_MAX)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    ax.add_patch(Rectangle((0, 0), X_MAX, Y_MAX, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    # =========================================================================
    # PANEL A: 载体平台优化
    # =========================================================================
    ax.text(xf(0.013), yf(0.028), "A", fontsize=14.5, fontweight="bold", ha="left", va="center", color="#111111")
    ax.text(xf(0.044), yf(0.028), "载体平台优化", fontsize=12.0, fontweight="bold", ha="left", va="center", color="#111111")
    ax.text(xf(0.015), yf(0.068), "1) 通道 M1 表达", fontsize=9.8, fontweight="bold", ha="left", va="center", color="#111111")

    # Chromatogram header labels
    tx_p1 = xf(0.184)
    tx_p2 = xf(0.228)
    ax.text(tx_p1 - 0.3, yf(0.105), "P-7O\n(产物)", fontsize=8.0, fontweight="bold",
            ha="center", va="center", color=C["teal_dark"], linespacing=1.15)
    ax.text(tx_p2 + 0.3, yf(0.105), "S-01\n(底物)", fontsize=8.0, fontweight="bold",
            ha="center", va="center", color=C["chrom_grey"], linespacing=1.15)

    # Vertical dashed guide lines through peaks
    ax.plot([tx_p1, tx_p1], [yf(0.352), yf(0.128)], color="#222222", lw=0.9, ls=(0, (4, 3)), zorder=2)
    ax.plot([tx_p2, tx_p2], [yf(0.352), yf(0.128)], color="#222222", lw=0.9, ls=(0, (4, 3)), zorder=2)

    cx0, cx1 = xf(0.162), xf(0.254)
    # Row 1: WT (1)
    ax.text(xf(0.016), yf(0.156), "基准平台 WT", fontsize=9.2, fontweight="bold", ha="left", va="center", color="#111111")
    draw_peak_trace(ax, cx0, cx1, yf(0.172), 4.0,
                    [(0.24, 0.85, 0.042), (0.72, 0.65, 0.052)],
                    split_x=0.46, c_left=C["teal_dark"], c_right=C["chrom_grey"])

    # Row 2: M1+
    ax.text(xf(0.016), yf(0.205), "优化平台 ", fontsize=9.8, fontweight="bold", ha="left", va="center", color="#111111")
    ax.text(xf(0.088), yf(0.205), "M1+", fontsize=9.8, fontweight="bold", ha="left", va="center", color=C["teal_dark"])
    draw_peak_trace(ax, cx0, cx1, yf(0.220), 4.0,
                    [(0.24, 0.96, 0.040), (0.72, 0.07, 0.045)],
                    split_x=0.46, c_left=C["teal_dark"], c_right=C["chrom_grey"], lw=1.45)

    # Sub-header 2
    ax.text(xf(0.015), yf(0.248), "2) 模块 H1 敲除", fontsize=10.4, fontweight="bold", ha="left", va="center", color="#111111")

    # Row 3: WT (2)
    ax.text(xf(0.016), yf(0.292), "基准平台 WT", fontsize=9.8, fontweight="bold", ha="left", va="center", color="#111111")
    draw_peak_trace(ax, cx0, cx1, yf(0.306), 3.8,
                    [(0.24, 0.76, 0.042), (0.72, 0.90, 0.052)],
                    split_x=0.46, c_left=C["teal_dark"], c_right=C["chrom_grey"], lw=1.45)

    # Row 4: ΔH1
    ax.text(xf(0.016), yf(0.340), "优化平台 ", fontsize=9.8, fontweight="bold", ha="left", va="center", color="#111111")
    ax.text(xf(0.088), yf(0.340), r"$\Delta$H1", fontsize=10.2, fontweight="bold", ha="left", va="center", color=C["salmon_dark"])
    draw_peak_trace(ax, cx0, cx1, yf(0.354), 3.8,
                    [(0.24, 0.04, 0.040), (0.72, 0.88, 0.052)],
                    split_x=0.46, c_left=C["teal_dark"], c_right=C["chrom_grey"], lw=1.45)

    # X axis for Panel A chromatograms
    ax.plot([cx0 + 0.4, cx1 - 0.5], [yf(0.355), yf(0.355)], color="#111111", lw=1.0, zorder=4)
    ax.plot([tx_p1, tx_p1], [yf(0.355), yf(0.362)], color="#111111", lw=1.0, zorder=4)
    ax.plot([tx_p2, tx_p2], [yf(0.355), yf(0.362)], color="#111111", lw=1.0, zorder=4)
    ax.text(xf(0.145), yf(0.371), "min", fontsize=8.2, fontweight="bold", ha="center", va="top", color="#111111")
    ax.text(tx_p1, yf(0.368), "4.5", fontsize=8.2, fontweight="bold", ha="center", va="top", color="#111111")
    ax.text(tx_p2, yf(0.368), "5", fontsize=8.2, fontweight="bold", ha="center", va="top", color="#111111")

    # Dashed connector bracket from chromatograms down to construct box A
    ax.plot([xf(0.008), xf(0.008), xf(0.015)], [yf(0.356), yf(0.382), yf(0.402)],
            color=C["dash_line"], lw=1.6, ls=(0, (3, 2)), zorder=1)
    ax.plot([xf(0.258), xf(0.258), xf(0.248)], [yf(0.356), yf(0.382), yf(0.402)],
            color=C["dash_line"], lw=1.6, ls=(0, (3, 2)), zorder=1)

    # Teal vertical bars framing Panel A construct zone
    ax.plot([xf(0.015), xf(0.015)], [yf(0.635), yf(0.402)], color=C["teal_bar"], lw=2.4, solid_capstyle="butt", zorder=3)
    ax.plot([xf(0.248), xf(0.248)], [yf(0.635), yf(0.402)], color=C["teal_bar"], lw=2.4, solid_capstyle="butt", zorder=3)

    # Construct 1: M1 expression
    ax.text(xf(0.025), yf(0.415), "1) 通道 M1 表达", fontsize=9.2, fontweight="bold", ha="left", va="center", color="#111111")
    y_c1 = yf(0.464)
    draw_dna_breaks(ax, xf(0.036), xf(0.228), y_c1)
    draw_promoter(ax, xf(0.068), y_c1 + 0.1, h=2.0, w=1.4, label="P1", fontsize=8.0)
    draw_gene_arrow(ax, xf(0.088), xf(0.180), y_c1, h=2.1, head_w=1.8, facecolor=C["teal"], label="M1", fontsize=9.0)

    # Construct 2: H1 deletion (homologous recombination)
    ax.text(xf(0.025), yf(0.506), "2) 模块 H1 敲除", fontsize=9.2, fontweight="bold", ha="left", va="center", color="#111111")
    y_c2u = yf(0.542)
    y_c2d = yf(0.606)

    # Recombination grey trapezoids
    rec_left = Polygon([
        (xf(0.038), y_c2u - 1.05),
        (xf(0.072), y_c2u - 1.05),
        (xf(0.086), y_c2d + 1.05),
        (xf(0.056), y_c2d + 1.05),
    ], closed=True, facecolor=C["recomb_fill"], edgecolor="none", alpha=0.85, zorder=2)
    rec_right = Polygon([
        (xf(0.160), y_c2u - 1.05),
        (xf(0.214), y_c2u - 1.05),
        (xf(0.162), y_c2d + 1.05),
        (xf(0.118), y_c2d + 1.05),
    ], closed=True, facecolor=C["recomb_fill"], edgecolor="none", alpha=0.85, zorder=2)
    ax.add_patch(rec_left)
    ax.add_patch(rec_right)

    draw_dna_breaks(ax, xf(0.028), xf(0.236), y_c2u)
    ax.add_patch(Rectangle((xf(0.038), y_c2u - 1.05), xf(0.034), 2.1,
                           facecolor=C["salmon"], edgecolor="#1A1A1A", lw=1.05, zorder=5))
    draw_gene_arrow(ax, xf(0.076), xf(0.158), y_c2u, h=2.1, head_w=1.6, facecolor=C["teal"], label="R1", fontsize=8.4)
    draw_gene_arrow(ax, xf(0.162), xf(0.228), y_c2u, h=2.1, head_w=1.6, facecolor=C["salmon"], label="H1", fontsize=8.4)

    draw_dna_breaks(ax, xf(0.044), xf(0.205), y_c2d)
    draw_promoter(ax, xf(0.058), y_c2d + 0.1, h=1.8, w=1.2, label="", fontsize=7.5)
    draw_gene_arrow(ax, xf(0.078), xf(0.166), y_c2d, h=2.1, head_w=1.6, facecolor=C["salmon"], label="H1", fontsize=8.4)
    ax.text(xf(0.128), yf(0.631), r"内源 7$\alpha$-节点", fontsize=8.8, fontweight="bold", ha="center", va="center", color="#111111")

    # Panel A bottom caption
    ax.text(xf(0.132), yf(0.668), "用于目标体系筛选的\n优化底盘平台", fontsize=9.8, fontweight="bold",
            ha="center", va="center", color="#111111", linespacing=1.35)

    # =========================================================================
    # TRANSITION A -> B
    # =========================================================================
    ax.text(xf(0.312), yf(0.514), "异源表达\n导入", fontsize=9.5, fontweight="bold",
            ha="center", va="center", color="#111111", linespacing=1.28)
    ax.annotate("", xy=(xf(0.348), yf(0.548)), xytext=(xf(0.274), yf(0.548)),
                arrowprops=dict(arrowstyle="->", color="#111111", lw=1.25, mutation_scale=13))

    # =========================================================================
    # PANEL B: 底物导入与相似性网络
    # =========================================================================
    ax.text(xf(0.366), yf(0.028), "B", fontsize=14.5, fontweight="bold", ha="left", va="center", color="#111111")
    ax.text(xf(0.394), yf(0.028), "底物导入与相似性网络", fontsize=11.8, fontweight="bold", ha="left", va="center", color="#111111")

    # 2D polycyclic core scaffold
    draw_polycyclic_2d(ax, xf(0.386), yf(0.214), scale=2.62, lw=1.45)

    ax.text(xf(0.486), yf(0.262), "46 种候选分子底物", fontsize=10.8, fontweight="bold",
            ha="center", va="center", color="#111111")

    # Thick downward "导入" arrow
    aw_pts = [
        (xf(0.463), yf(0.282)),
        (xf(0.509), yf(0.282)),
        (xf(0.509), yf(0.338)),
        (xf(0.520), yf(0.338)),
        (xf(0.486), yf(0.371)),
        (xf(0.452), yf(0.338)),
        (xf(0.463), yf(0.338)),
    ]
    ax.add_patch(Polygon(aw_pts, closed=True, facecolor=C["arrow_fill"], edgecolor="#222222", lw=1.35, zorder=4))
    ax.text(xf(0.486), yf(0.319), "导入", fontsize=10.5, fontweight="bold",
            ha="center", va="center", color="#111111", rotation=-90, zorder=5)

    # Dashed flaring lines into construct box B
    ax.plot([xf(0.435), xf(0.376)], [yf(0.374), yf(0.402)],
            color=C["dash_line"], lw=1.9, ls=(0, (3, 2)), zorder=1)
    ax.plot([xf(0.537), xf(0.594)], [yf(0.374), yf(0.402)],
            color=C["dash_line"], lw=1.9, ls=(0, (3, 2)), zorder=1)

    # Teal vertical bars framing Panel B construct zone
    ax.plot([xf(0.376), xf(0.376)], [yf(0.635), yf(0.402)], color=C["teal_bar"], lw=2.6, solid_capstyle="butt", zorder=3)
    ax.plot([xf(0.594), xf(0.594)], [yf(0.635), yf(0.402)], color=C["teal_bar"], lw=2.6, solid_capstyle="butt", zorder=3)

    # Label "优化平台 M1+, ΔH1"
    ax.text(xf(0.466), yf(0.415), "优化平台 ", fontsize=9.8, fontweight="bold", ha="right", va="center", color="#111111")
    ax.text(xf(0.468), yf(0.415), "M1+,", fontsize=9.8, fontweight="bold", ha="left", va="center", color=C["teal_dark"])
    ax.text(xf(0.514), yf(0.415), r"$\Delta$H1", fontsize=10.0, fontweight="bold", ha="left", va="center", color=C["salmon_dark"])

    # MOD-1 construct
    yb1 = yf(0.466)
    draw_dna_breaks(ax, xf(0.398), xf(0.574), yb1)
    draw_promoter(ax, xf(0.422), yb1 + 0.1, h=2.0, w=1.4, label="P0", fontsize=8.0)
    draw_gene_arrow(ax, xf(0.442), xf(0.550), yb1, h=2.2, head_w=1.8, facecolor=C["salmon"], label="MOD-1", fontsize=8.8)

    # Crisp vector vertical ellipsis (3 dots — avoids missing Unicode glyph)
    for dy_dot in (0.506, 0.520, 0.534):
        ax.scatter([xf(0.486)], [yf(dy_dot)], s=10.0, c="#111111", zorder=5)

    # MOD-207 construct
    yb2 = yf(0.578)
    draw_dna_breaks(ax, xf(0.398), xf(0.574), yb2)
    draw_promoter(ax, xf(0.422), yb2 + 0.1, h=2.0, w=1.4, label="P0", fontsize=8.0)
    draw_gene_arrow(ax, xf(0.442), xf(0.550), yb2, h=2.2, head_w=1.8, facecolor=C["salmon"], label="MOD-207", fontsize=8.6)

    # Panel B bottom caption
    ax.text(xf(0.485), yf(0.668), "来自样本库的 207 个\n候选功能模块", fontsize=9.8, fontweight="bold",
            ha="center", va="center", color="#111111", linespacing=1.35)

    # Dashed flaring connectors from Panel B caption to SSN box corners
    ax.plot([xf(0.365), xf(0.012)], [yf(0.678), yf(0.706)],
            color=C["dash_line"], lw=1.7, ls=(0, (4, 2.5)), zorder=1)
    ax.plot([xf(0.605), xf(0.988)], [yf(0.678), yf(0.706)],
            color=C["dash_line"], lw=1.7, ls=(0, (4, 2.5)), zorder=1)

    # =========================================================================
    # TRANSITION B -> C
    # =========================================================================
    ax.text(xf(0.652), yf(0.514), "谱学分析、\n结构解析", fontsize=9.5, fontweight="bold",
            ha="center", va="center", color="#111111", linespacing=1.28)
    ax.annotate("", xy=(xf(0.684), yf(0.548)), xytext=(xf(0.618), yf(0.548)),
                arrowprops=dict(arrowstyle="->", color="#111111", lw=1.25, mutation_scale=13))

    # =========================================================================
    # PANEL C: 功能判定与构型归属
    # =========================================================================
    ax.text(xf(0.668), yf(0.028), "C", fontsize=14.5, fontweight="bold", ha="left", va="center", color="#111111")
    ax.text(xf(0.828), yf(0.028), "1) 判定节点功能类型", fontsize=11.4, fontweight="bold", ha="center", va="center", color="#111111")

    # Top reaction pair: RT 4.93 -> RT 4.69
    ax.text(xf(0.712), yf(0.068), "已知底物\nRT: 4.93 min", fontsize=8.3, fontweight="bold",
            ha="center", va="center", color=C["chrom_grey"], linespacing=1.2)
    ax.text(xf(0.908), yf(0.068), "已知产物\nRT: 4.69 min", fontsize=8.3, fontweight="bold",
            ha="center", va="center", color=C["teal_dark"], linespacing=1.2)

    # Top left chromatogram
    c1x0, c1x1 = xf(0.668), xf(0.742)
    yc_top = yf(0.168)
    ax.plot([c1x0, c1x1], [yc_top, yc_top], color="#111111", lw=1.0)
    ax.plot([xf(0.706), xf(0.706)], [yc_top, yc_top - 0.7], color="#111111", lw=1.0)
    ax.text(xf(0.706), yc_top - 0.95, "5", fontsize=8.2, fontweight="bold", ha="center", va="top")
    draw_peak_trace(ax, c1x0, c1x1, yc_top, 5.2, [(0.45, 0.94, 0.065)], c_left=C["chrom_grey"], lw=1.35)
    ax.text(xf(0.720), yf(0.125), "底物 A", fontsize=8.2, fontweight="bold", ha="left", va="center", color="#111111")

    # Top right chromatogram
    c2x0, c2x1 = xf(0.865), xf(0.945)
    ax.plot([c2x0, c2x1], [yc_top, yc_top], color="#111111", lw=1.0)
    ax.plot([xf(0.905), xf(0.905)], [yc_top, yc_top - 0.7], color="#111111", lw=1.0)
    ax.text(xf(0.905), yc_top - 0.95, "5", fontsize=8.2, fontweight="bold", ha="center", va="top")
    draw_peak_trace(ax, c2x0, c2x1, yc_top, 5.2, [(0.42, 0.94, 0.065)], c_left=C["teal_dark"], lw=1.35)
    ax.text(xf(0.922), yf(0.125), "3-氧代\n底物 A", fontsize=8.0, fontweight="bold", ha="left", va="center", color="#111111", linespacing=1.15)

    # Top curved arrow + label
    arr_top = FancyArrowPatch(
        (xf(0.752), yf(0.166)),
        (xf(0.862), yf(0.166)),
        connectionstyle="arc3,rad=0.22",
        arrowstyle="->,head_width=4.0,head_length=4.8",
        color="#111111",
        lw=1.45,
        zorder=5,
    )
    ax.add_patch(arr_top)
    ax.text(xf(0.808), yf(0.150), r"3$\alpha$-节点", fontsize=9.6, fontweight="bold", ha="center", va="center", color="#111111")

    # Central MOD-023 construct
    ym = yf(0.214)
    draw_dna_breaks(ax, xf(0.718), xf(0.898), ym)
    draw_promoter(ax, xf(0.742), ym + 0.1, h=1.85, w=1.35, label="P0", fontsize=8.2)
    draw_gene_arrow(ax, xf(0.764), xf(0.874), ym, h=2.3, head_w=1.8, facecolor=C["salmon"], label="MOD-023", fontsize=9.0)

    # Bottom curved arrow + label
    arr_bot = FancyArrowPatch(
        (xf(0.752), yf(0.264)),
        (xf(0.862), yf(0.264)),
        connectionstyle="arc3,rad=-0.22",
        arrowstyle="->,head_width=4.0,head_length=4.8",
        color="#111111",
        lw=1.45,
        zorder=5,
    )
    ax.add_patch(arr_bot)
    ax.text(xf(0.808), yf(0.278), r"3$\alpha$-节点", fontsize=9.6, fontweight="bold", ha="center", va="center", color="#111111")

    # Bottom reaction pair: RT 4.48 -> RT 4.38
    ax.text(xf(0.712), yf(0.292), "已知底物\nRT: 4.48 min", fontsize=8.3, fontweight="bold",
            ha="center", va="center", color=C["chrom_grey"], linespacing=1.2)
    ax.text(xf(0.908), yf(0.292), "未知产物\nRT: 4.38 min", fontsize=8.3, fontweight="bold",
            ha="center", va="center", color=C["salmon_dark"], linespacing=1.2)

    yc_bot = yf(0.386)
    ax.plot([c1x0, c1x1], [yc_bot, yc_bot], color="#111111", lw=1.0)
    ax.plot([xf(0.692), xf(0.692)], [yc_bot, yc_bot - 0.7], color="#111111", lw=1.0)
    ax.text(xf(0.692), yc_bot - 0.95, "4", fontsize=8.2, fontweight="bold", ha="center", va="top")
    draw_peak_trace(ax, c1x0, c1x1, yc_bot, 4.9, [(0.48, 0.92, 0.065)], c_left=C["chrom_grey"], lw=1.35)
    ax.text(xf(0.722), yf(0.348), "底物 B\n(Nor-A)", fontsize=8.0, fontweight="bold", ha="left", va="center", color="#111111", linespacing=1.15)

    ax.plot([c2x0, c2x1], [yc_bot, yc_bot], color="#111111", lw=1.0)
    ax.plot([xf(0.892), xf(0.892)], [yc_bot, yc_bot - 0.7], color="#111111", lw=1.0)
    ax.text(xf(0.892), yc_bot - 0.95, "4", fontsize=8.2, fontweight="bold", ha="center", va="top")
    draw_peak_trace(ax, c2x0, c2x1, yc_bot, 4.9, [(0.46, 0.92, 0.065)], c_left=C["salmon_dark"], lw=1.35)
    ax.text(xf(0.922), yf(0.348), "3-氧代\nNor-A", fontsize=8.0, fontweight="bold", ha="left", va="center", color="#111111", linespacing=1.15)

    # Sub 2 header + 3D chair polycyclic skeleton
    ax.text(xf(0.828), yf(0.428), "2) 归属“隐匿”异构信号", fontsize=11.6, fontweight="bold",
            ha="center", va="center", color="#111111")

    draw_polycyclic_3d(ax, xf(0.692), yf(0.614), scale=2.48, c_alpha=C["teal_dark"], c_beta=C["salmon_dark"], lw=1.45)

    # Panel C bottom caption
    ax.text(xf(0.830), yf(0.670), r"何种功能？$\alpha$ 或 $\beta$？C3、C7 或 C12？" + "\n对应何种构型信号？",
            fontsize=10.2, fontweight="bold", ha="center", va="center", color="#111111", linespacing=1.35)

    # =========================================================================
    # BOTTOM PANEL: Sequence Similarity Network (SSN)
    # =========================================================================
    draw_ssn_panel(ax, C)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
