# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    PathPatch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path as MplPath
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


def _mix_hex(c1, c2, t):
    r1 = np.array(mcolors.to_rgb(c1))
    r2 = np.array(mcolors.to_rgb(c2))
    return mcolors.to_hex(np.clip(r1 * (1.0 - t) + r2 * t, 0.0, 1.0))


def _resolve_colors():
    """Return full color dictionary; supports NMA_FIG_PALETTE / CUSTOM_COLORS / CMAP."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    default = {
        # Panel headers and subtle backgrounds
        "hdr_a": "#D6E3F9", "bg_a": "#F4F7FC",
        "hdr_b": "#FBE0CB", "bg_b": "#FCF7F2",
        "hdr_c": "#E6D2F2", "bg_c": "#F8F4FC",
        "hdr_d": "#D2F2D6", "bg_d": "#F4FBF5",
        # Panel A source colors
        "src_s1": "#00A859", "src_s2": "#78A8F0", "src_s3": "#2278E6",
        "src_s4": "#00A6A6", "src_s5": "#0A1498", "src_s6": "#C4C7CE",
        "hist_a": "#6C8EDB",
        # Panel B colors
        "b_base": "#B5BCC2", "b_base_dark": "#6E757C",
        "b_alt": "#D6AC70", "b_alt_dark": "#8C6232",
        "hist_b": "#E0BE7C",
        # Panel C lineage / clone colors
        "c_dark": "#3E0060", "c_mag": "#A2008A", "c_mid": "#9B8DA6",
        "c_lav": "#CF8CE8", "c_vio": "#8E2EC8", "c_grey": "#BFC2C8",
        "c_grey_dk": "#969AA2",
        # Panel D region colors
        "d_body": "#ECECE6", "d_edge": "#B8BCB4",
        "d_r1": "#4E9DB0", "d_r2": "#B87A1E", "d_r3": "#607C88", "d_r4": "#68304E",
        "hist_d": "#549DB0",
        # Sankey Sample nodes (12)
        "s_hm": "#7397E6", "s_cbl": "#E4C280", "s_c": "#E0BC7A", "s_cmix": "#DEB97A",
        "s_ipsc": "#CA8CE8", "s_fib": "#C280E6",
        "s_d1a": "#4E9DB0", "s_d1b": "#B87A1E", "s_d2a": "#4E9DB0",
        "s_d2c": "#607C88", "s_d3d": "#68304E", "s_d4d": "#68304E",
        # Sankey Assay group colors
        "a_wgs": "#EC5D66", "a_rna": "#CA70CE",
        "a_dup": "#2E5BB2", "a_epi": "#CC941C", "a_me": "#4CA22E",
        # Sankey Platform nodes (7)
        "p_sa": "#9BC4F6", "p_sb": "#5B9CE8", "p_sc": "#0EA018", "p_sd": "#DC64BE",
        "p_la": "#9892D0", "p_lb": "#F6C22C", "p_lc": "#EA8218",
    }

    override_list = None
    if pal_env or cust_env:
        raw = list(get_palette("auto"))
        if len(raw) >= 1:
            override_list = [raw[i % len(raw)] for i in range(10)]
    elif cmap_env:
        cm = plt.get_cmap(cmap_env)
        override_list = [mcolors.to_hex(cm(v)) for v in np.linspace(0.12, 0.90, 10)]

    if override_list is not None:
        p = override_list
        c = dict(default)
        c["hdr_a"] = _mix_hex(p[0], "#FFFFFF", 0.72)
        c["bg_a"] = _mix_hex(p[0], "#FFFFFF", 0.92)
        c["hdr_b"] = _mix_hex(p[1], "#FFFFFF", 0.72)
        c["bg_b"] = _mix_hex(p[1], "#FFFFFF", 0.92)
        c["hdr_c"] = _mix_hex(p[2], "#FFFFFF", 0.72)
        c["bg_c"] = _mix_hex(p[2], "#FFFFFF", 0.92)
        c["hdr_d"] = _mix_hex(p[3], "#FFFFFF", 0.72)
        c["bg_d"] = _mix_hex(p[3], "#FFFFFF", 0.92)
        c["src_s1"], c["src_s2"], c["src_s3"] = p[3], p[0], p[4]
        c["src_s4"], c["src_s5"] = p[5], _mix_hex(p[4], "#000000", 0.35)
        c["hist_a"] = p[0]
        c["b_alt"] = p[1]
        c["b_alt_dark"] = _mix_hex(p[1], "#000000", 0.32)
        c["hist_b"] = _mix_hex(p[1], "#FFFFFF", 0.12)
        c["c_dark"] = _mix_hex(p[2], "#000000", 0.38)
        c["c_mag"] = p[2]
        c["c_lav"] = _mix_hex(p[2], "#FFFFFF", 0.30)
        c["c_vio"] = p[6]
        c["d_r1"], c["d_r2"], c["d_r3"], c["d_r4"] = p[3], p[1], p[5], p[7]
        c["hist_d"] = p[3]
        c["s_hm"] = p[0]
        c["s_cbl"], c["s_c"], c["s_cmix"] = _mix_hex(p[1], "#FFFFFF", 0.18), p[1], _mix_hex(p[1], "#000000", 0.08)
        c["s_ipsc"], c["s_fib"] = _mix_hex(p[2], "#FFFFFF", 0.18), p[2]
        c["s_d1a"], c["s_d1b"], c["s_d2a"] = p[3], p[7], p[3]
        c["s_d2c"], c["s_d3d"], c["s_d4d"] = p[5], p[8], p[9]
        c["a_wgs"], c["a_rna"], c["a_dup"], c["a_epi"], c["a_me"] = p[1], p[2], p[0], p[6], p[3]
        c["p_sa"], c["p_sb"], c["p_sc"], c["p_sd"] = _mix_hex(p[0], "#FFFFFF", 0.22), p[4], p[3], p[2]
        c["p_la"], c["p_lb"], c["p_lc"] = p[5], p[1], p[7]
        return c

    return default


def _draw_person_icon(ax, cx, cy, scale, facecolor, edgecolor="none", lw=0.0):
    """Minimal geometric silhouette icon (head + torso + legs/arms)."""
    head_r = 0.56 * scale
    ax.add_patch(Circle((cx, cy + 1.55 * scale), head_r, facecolor=facecolor, edgecolor=edgecolor, lw=lw, zorder=5))
    # Torso + flared lower silhouette
    verts = [
        (cx - 0.62 * scale, cy + 0.88 * scale),
        (cx + 0.62 * scale, cy + 0.88 * scale),
        (cx + 0.92 * scale, cy - 0.18 * scale),
        (cx + 0.66 * scale, cy - 0.26 * scale),
        (cx + 0.48 * scale, cy + 0.45 * scale),
        (cx + 0.42 * scale, cy - 0.65 * scale),
        (cx + 0.46 * scale, cy - 1.92 * scale),
        (cx + 0.12 * scale, cy - 1.92 * scale),
        (cx + 0.04 * scale, cy - 0.72 * scale),
        (cx - 0.04 * scale, cy - 0.72 * scale),
        (cx - 0.12 * scale, cy - 1.92 * scale),
        (cx - 0.46 * scale, cy - 1.92 * scale),
        (cx - 0.42 * scale, cy - 0.65 * scale),
        (cx - 0.48 * scale, cy + 0.45 * scale),
        (cx - 0.66 * scale, cy - 0.26 * scale),
        (cx - 0.92 * scale, cy - 0.18 * scale),
        (cx - 0.62 * scale, cy + 0.88 * scale),
    ]
    ax.add_patch(Polygon(verts, closed=True, facecolor=facecolor, edgecolor=edgecolor, lw=lw, zorder=4))


def _draw_donor_silhouette(ax, cx, cy, w, h, facecolor, edgecolor):
    """Tall minimalist rounded silhouette for Panel D."""
    head_r = w * 0.23
    # Head
    ax.add_patch(Circle((cx, cy + h * 0.40), head_r, facecolor=facecolor, edgecolor=edgecolor, lw=1.0, zorder=3))
    # Shoulders, arms, torso, legs as one closed smooth polygon
    pts = [
        (cx - w * 0.16, cy + h * 0.28),
        (cx - w * 0.34, cy + h * 0.25),
        (cx - w * 0.46, cy + h * 0.17),
        (cx - w * 0.48, cy - h * 0.12),
        (cx - w * 0.44, cy - h * 0.15),
        (cx - w * 0.38, cy - h * 0.14),
        (cx - w * 0.34, cy + h * 0.09),
        (cx - w * 0.31, cy + h * 0.10),
        (cx - w * 0.29, cy - h * 0.14),
        (cx - w * 0.29, cy - h * 0.48),
        (cx - w * 0.08, cy - h * 0.48),
        (cx - w * 0.05, cy - h * 0.18),
        (cx + w * 0.05, cy - h * 0.18),
        (cx + w * 0.08, cy - h * 0.48),
        (cx + w * 0.29, cy - h * 0.48),
        (cx + w * 0.29, cy - h * 0.14),
        (cx + w * 0.31, cy + h * 0.10),
        (cx + w * 0.34, cy + h * 0.09),
        (cx + w * 0.38, cy - h * 0.14),
        (cx + w * 0.44, cy - h * 0.15),
        (cx + w * 0.48, cy - h * 0.12),
        (cx + w * 0.46, cy + h * 0.17),
        (cx + w * 0.34, cy + h * 0.25),
        (cx + w * 0.16, cy + h * 0.28),
    ]
    ax.add_patch(Polygon(pts, closed=True, facecolor=facecolor, edgecolor=edgecolor, lw=1.0, zorder=3))


def _draw_region_pair(ax, cx, cy, s, color):
    """Stylized paired lobe icon (domain A)."""
    ax.plot([cx, cx], [cy + 0.65 * s, cy + 0.1 * s], color="#5B6E74", lw=0.8, zorder=4)
    ax.plot([cx, cx - 0.35 * s], [cy + 0.32 * s, cy + 0.10 * s], color="#5B6E74", lw=0.7, zorder=4)
    ax.plot([cx, cx + 0.35 * s], [cy + 0.32 * s, cy + 0.10 * s], color="#5B6E74", lw=0.7, zorder=4)
    for side in (-1, 1):
        ax.add_patch(Ellipse((cx + side * 0.56 * s, cy - 0.10 * s), 0.78 * s, 1.25 * s,
                             angle=side * 12, facecolor=color, edgecolor="#3B5D68", lw=0.5, alpha=0.88, zorder=5))


def _draw_region_wedge(ax, cx, cy, s, color):
    """Stylized triangular wedge icon (domain B)."""
    pts = [(cx - 0.65 * s, cy + 0.15 * s), (cx + 0.55 * s, cy + 0.20 * s),
           (cx + 0.35 * s, cy - 0.15 * s), (cx - 0.52 * s, cy - 0.48 * s)]
    ax.add_patch(Polygon(pts, closed=True, facecolor=color, edgecolor="#744B10", lw=0.5, alpha=0.92, zorder=6))


def _draw_region_block(ax, cx, cy, s, color):
    """Stylized folded band icon (domain C)."""
    ax.add_patch(FancyBboxPatch((cx - 0.58 * s, cy - 0.50 * s), 1.16 * s, 0.90 * s,
                                boxstyle="round,pad=0.05,rounding_size=0.22",
                                facecolor=color, edgecolor="#3C4E58", lw=0.5, zorder=6))
    for k in (-0.22, 0.0, 0.22):
        ax.plot([cx - 0.38 * s, cx + 0.38 * s], [cy + k * s - 0.05 * s, cy + k * s - 0.05 * s],
                color="#42545E", lw=0.65, zorder=7)


def _draw_region_node(ax, cx, cy, s, color):
    """Stylized top core icon (domain D)."""
    ax.add_patch(Ellipse((cx, cy), 1.15 * s, 0.85 * s, facecolor=color, edgecolor="#401D30", lw=0.5, zorder=6))
    for dx, dy in ((-0.26, 0.08), (0.04, 0.16), (0.28, -0.02), (-0.12, -0.16), (0.14, -0.14)):
        ax.add_patch(Circle((cx + dx * s, cy + dy * s), 0.11 * s, facecolor="#8E5676", edgecolor="none", zorder=7))


def _bezier_ribbon(ax, x0, y0_bot, y0_top, x1, y1_bot, y1_top, color, alpha=0.52, z=2):
    xm = 0.5 * (x0 + x1)
    dx = (x1 - x0) * 0.45
    verts = [
        (x0, y0_bot),
        (x0 + dx, y0_bot), (x1 - dx, y1_bot), (x1, y1_bot),
        (x1, y1_top),
        (x1 - dx, y1_top), (x0 + dx, y0_top), (x0, y0_top),
        (x0, y0_bot),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    ax.add_patch(PathPatch(MplPath(verts, codes), facecolor=color, edgecolor="none", alpha=alpha, zorder=z))


def _style_log_hist_ax(hax, yticks, ylabels, ylabel, xlabel="信号占比", xlim=(0.05, 110.0), ylim=None):
    hax.set_xscale("log")
    hax.set_xlim(*xlim)
    if ylim is not None:
        hax.set_ylim(*ylim)
    hax.set_xticks([0.1, 1, 10, 100])
    hax.set_xticklabels(["0.1%", "1%", "10%", "100%"], fontsize=6.6, color="#22252A")
    hax.set_yticks(yticks)
    hax.set_yticklabels(ylabels, fontsize=6.6, color="#22252A")
    hax.tick_params(axis="both", which="major", length=2.8, width=0.7, pad=2.0, color="#22252A")
    hax.tick_params(axis="x", which="minor", length=1.6, width=0.5, color="#666A70")
    hax.spines["top"].set_visible(False)
    hax.spines["right"].set_visible(False)
    hax.spines["left"].set_linewidth(0.75)
    hax.spines["bottom"].set_linewidth(0.75)
    hax.spines["left"].set_color("#22252A")
    hax.spines["bottom"].set_color("#22252A")
    hax.set_facecolor("none")
    hax.set_xlabel(xlabel, fontsize=7.0, labelpad=1.8, color="#1A1D21")
    hax.text(0.0, 1.04, ylabel, transform=hax.transAxes, fontsize=7.0,
             ha="left", va="bottom", color="#1A1D21")


def _draw_panel_frame(ax, x, y, w, h, hdr_h, hdr_col, bg_col, tag, title):
    ax.add_patch(Rectangle((x, y), w, h - hdr_h, facecolor=bg_col, edgecolor="none", zorder=0))
    ax.add_patch(Rectangle((x, y + h - hdr_h), w, hdr_h, facecolor=hdr_col, edgecolor="none", zorder=1))
    ax.text(x + 1.0, y + h - hdr_h * 0.5, tag, fontsize=11.5, fontweight="bold",
            ha="left", va="center", color="#111318", zorder=3)
    ax.text(x + 3.2, y + h - hdr_h * 0.5, title, fontsize=8.3, fontweight="bold",
            ha="left", va="center", color="#1A1D21", zorder=3)


def main():
    rng = np.random.default_rng(42)
    c = _resolve_colors()

    fig_w, fig_h = 10.58, 10.00
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 105.8)
    ax.set_ylim(0.0, 100.0)
    ax.axis("off")

    # Near-invisible bounding frame to lock exact aspect ratio under bbox_inches="tight"
    ax.add_patch(Rectangle((0.1, 0.1), 105.6, 99.8, facecolor="none", edgecolor="#FEFEFE", lw=0.4, zorder=0))

    # =====================================================================
    # PANEL A — Multi-source standard mixture
    # =====================================================================
    px, py, pw, ph = 0.8, 74.4, 51.5, 24.8
    _draw_panel_frame(ax, px, py, pw, ph, 3.0, c["hdr_a"], c["bg_a"], "A", "[基准混样] 多源标准混合体系")

    # Center container (beaker/tube)
    cx_t, cy_t, tw, th = 12.8, 77.6, 6.2, 9.0
    # Layered particles inside cylinder
    band_specs = [
        (c["src_s6"], 52, 0.05, 0.62),
        (c["src_s5"], 20, 0.62, 0.78),
        (c["src_s4"], 10, 0.78, 0.86),
        (c["src_s3"], 7, 0.86, 0.92),
        (c["src_s2"], 6, 0.92, 0.96),
        (c["src_s1"], 4, 0.96, 1.00),
    ]
    for col, n_dot, f0, f1 in band_specs:
        for _ in range(n_dot):
            dx = rng.uniform(cx_t - tw * 0.42, cx_t + tw * 0.42)
            dy = rng.uniform(cy_t + th * f0, cy_t + th * f1 - 0.12)
            ax.add_patch(Circle((dx, dy), 0.34, facecolor=col, edgecolor="none", alpha=0.92, zorder=3))
    # Cylinder outline & rim
    ax.plot([cx_t - tw / 2, cx_t - tw / 2], [cy_t + 0.3, cy_t + th], color="#2C3036", lw=1.2, zorder=4)
    ax.plot([cx_t + tw / 2, cx_t + tw / 2], [cy_t + 0.3, cy_t + th], color="#2C3036", lw=1.2, zorder=4)
    ax.add_patch(Ellipse((cx_t, cy_t + th), tw, 1.15, facecolor="none", edgecolor="#2C3036", lw=1.2, zorder=5))
    ax.add_patch(Ellipse((cx_t, cy_t + 0.3), tw, 1.05, facecolor="none", edgecolor="#2C3036", lw=1.0, zorder=4))

    # 6 source icons around cylinder: (sx, sy, sc, col, lbl, lpos, pct, p0, p1, rad, ppos)
    sources = [
        (6.0, 91.3, 1.02, c["src_s1"], "S01", (6.0, 93.8), "0.5%", (7.5, 91.2), (11.6, 87.3), 0.16, (8.6, 88.0)),
        (19.6, 91.3, 1.02, c["src_s2"], "S02", (19.6, 93.8), "2%", (18.1, 91.2), (14.0, 87.3), -0.16, (17.0, 88.0)),
        (3.4, 84.3, 1.02, c["src_s3"], "S03", (3.4, 86.8), "2%", (4.8, 84.3), (9.2, 84.1), -0.15, (6.9, 82.5)),
        (22.2, 84.3, 1.02, c["src_s4"], "S04", (22.2, 86.8), "2%", (20.8, 84.3), (16.4, 84.1), 0.15, (18.7, 82.5)),
        (6.1, 77.6, 1.02, c["src_s5"], "S05", (3.5, 76.9), "10%", (7.5, 78.2), (9.6, 80.5), -0.18, (8.1, 81.1)),
        (19.7, 77.6, 1.02, c["src_s6"], "S06", (22.6, 76.9), "83.5%", (18.3, 78.2), (16.1, 80.5), 0.18, (18.0, 81.1)),
    ]
    for sx, sy, sc, col, lbl, lpos, pct, p0, p1, rad, ppos in sources:
        _draw_person_icon(ax, sx, sy, sc, col)
        ax.text(lpos[0], lpos[1], lbl, fontsize=6.6, ha="center", va="bottom", color="#1A1D21")
        ax.add_patch(FancyArrowPatch(p0, p1, connectionstyle=f"arc3,rad={rad}",
                                     arrowstyle="-|>,head_length=3.5,head_width=2.2",
                                     color=col, lw=1.6, alpha=0.88, zorder=4))
        ax.text(ppos[0], ppos[1], pct, fontsize=6.8, fontweight="bold", ha="center", va="center", color="#1A1D21")

    # Simulated mosaicism tracks
    tx0, tx1 = 27.6, 35.8
    ax.text((tx0 + tx1) / 2, 93.8, "模拟混合结构", fontsize=7.0, fontweight="bold",
            ha="center", va="center", color="#1A1D21")
    track_y = [90.7, 87.9, 85.1, 82.3, 79.5, 76.7]
    track_cols = [c["src_s6"], c["src_s5"], c["src_s4"], c["src_s3"], c["src_s2"], c["src_s1"]]
    track_marks = [
        [(0.32, "s"), (0.76, "o")],
        [(0.24, "o"), (0.60, "D")],
        [(0.38, "s"), (0.82, "s")],
        [(0.20, "s"), (0.66, "o")],
        [(0.45, "o"), (0.78, "s")],
        [(0.28, "s"), (0.84, "D")],
    ]
    for ty, col, marks in zip(track_y, track_cols, track_marks):
        for off, sub_lbl in ((0.45, "T1"), (-0.55, "T2")):
            ax.plot([tx0, tx1], [ty + off, ty + off], color=col, lw=1.35, zorder=3)
            ax.text(tx0 - 0.5, ty + off, sub_lbl, fontsize=5.8, ha="right", va="center", color="#3A3E44")
        for idx_m, (frac, mk) in enumerate(marks):
            mx = tx0 + frac * (tx1 - tx0)
            my = ty + (0.45 if idx_m == 0 else -0.55)
            ax.plot([mx], [my], marker=mk, markersize=3.2, color=col, zorder=5)

    # Panel A Histogram (log scale, sharp peaks around ~1.3% and ~5% and ~12%)
    hax_a = fig.add_axes([39.6 / 105.8, 77.6 / 100.0, 11.4 / 105.8, 15.0 / 100.0])
    bins_a = np.logspace(np.log10(0.06), np.log10(80.0), 68)
    centers_a = np.sqrt(bins_a[:-1] * bins_a[1:])
    lc_a = np.log10(centers_a)
    counts_a = (
        290000 * np.exp(-0.5 * ((lc_a - np.log10(1.25)) / 0.11) ** 2)
        + 215000 * np.exp(-0.5 * ((lc_a - np.log10(5.2)) / 0.10) ** 2)
        + 98000 * np.exp(-0.5 * ((lc_a - np.log10(12.5)) / 0.14) ** 2)
        + 42000 * np.exp(-0.5 * ((lc_a - np.log10(0.45)) / 0.24) ** 2)
        + 36000 * np.exp(-0.5 * ((lc_a - np.log10(2.6)) / 0.13) ** 2)
    )
    counts_a = np.maximum(0.0, counts_a * (0.86 + 0.28 * rng.random(len(counts_a))))
    # Enforce tiny left tail & sharp notch at ~2.5%
    counts_a[centers_a < 0.15] *= 0.15
    counts_a[(centers_a > 2.2) & (centers_a < 3.4)] *= 0.35
    hax_a.bar(bins_a[:-1], counts_a, width=np.diff(bins_a), align="edge",
              color=c["hist_a"], edgecolor="none", alpha=0.92, zorder=3)
    _style_log_hist_ax(hax_a, [0, 100000, 200000, 300000], ["0", "100K", "200K", "300K"],
                       "特征数", ylim=(0, 325000))

    # =====================================================================
    # PANEL B — Two-state gradient mixture
    # =====================================================================
    px, py = 53.5, 74.4
    _draw_panel_frame(ax, px, py, pw, ph, 3.0, c["hdr_b"], c["bg_b"], "B", "[对比混样] 双态体系梯度混合")

    # Top organic cluster (base)
    for ox, oy, rx, ry in [(56.6, 92.2, 2.2, 1.4), (58.6, 93.0, 2.0, 1.3), (58.1, 91.2, 2.3, 1.4), (60.2, 91.8, 1.9, 1.3)]:
        ax.add_patch(Ellipse((ox, oy), rx * 1.15, ry * 1.15, facecolor=c["b_base"], edgecolor="#969CA2", lw=0.45, alpha=0.9, zorder=3))
        ax.add_patch(Circle((ox + rng.uniform(-0.3, 0.3), oy + rng.uniform(-0.2, 0.2)), 0.36, facecolor=c["b_base_dark"], edgecolor="none", alpha=0.75, zorder=4))
    ax.text(62.8, 92.4, "基态样本\nM-BL", fontsize=7.0, ha="left", va="center", color="#1A1D21", linespacing=1.25)

    # Middle organic cluster (alt)
    for ox, oy, rx, ry in [(59.0, 87.2, 2.1, 1.3), (61.2, 87.6, 2.2, 1.4), (60.4, 86.0, 2.1, 1.3), (62.4, 86.2, 1.7, 1.2)]:
        ax.add_patch(Ellipse((ox, oy), rx * 1.15, ry * 1.15, facecolor=c["b_alt"], edgecolor="#B08448", lw=0.45, alpha=0.9, zorder=3))
        ax.add_patch(Circle((ox + rng.uniform(-0.3, 0.3), oy + rng.uniform(-0.2, 0.2)), 0.35, facecolor=c["b_alt_dark"], edgecolor="none", alpha=0.78, zorder=4))
    ax.text(64.8, 86.8, "异态样本\nM-ALT", fontsize=7.0, ha="left", va="center", color="#1A1D21", linespacing=1.25)

    # Down arrow 49:1
    ax.add_patch(FancyArrowPatch((58.3, 89.2), (58.3, 81.2), arrowstyle="-|>,head_length=4.0,head_width=2.6",
                                 color="#3A3E44", lw=1.2, zorder=4))
    ax.text(59.6, 83.2, "49:1", fontsize=7.0, fontweight="bold", ha="left", va="center", color="#1A1D21")

    # Dish container at bottom
    dx_c, dy_c, dw, dh = 58.9, 76.2, 7.6, 4.4
    ax.add_patch(Ellipse((dx_c, dy_c + 0.5), dw, 1.4, facecolor="#EAECEE", edgecolor="#2C3036", lw=0.8, zorder=2))
    for i in range(62):
        r_ang = rng.uniform(0, 2 * np.pi)
        rr = np.sqrt(rng.random()) * 0.44
        px_d = dx_c + dw * rr * np.cos(r_ang)
        py_d = dy_c + 0.8 + dh * 0.42 * rng.random() + 0.3 * np.sin(r_ang)
        col = c["b_alt"] if i < 6 else c["b_base"]
        ax.add_patch(Circle((px_d, py_d), 0.30, facecolor=col, edgecolor="#5F6368", lw=0.25, zorder=3))
    ax.plot([dx_c - dw / 2, dx_c - dw / 2], [dy_c + 0.5, dy_c + dh], color="#2C3036", lw=1.1, zorder=4)
    ax.plot([dx_c + dw / 2, dx_c + dw / 2], [dy_c + 0.5, dy_c + dh], color="#2C3036", lw=1.1, zorder=4)
    ax.add_patch(Ellipse((dx_c, dy_c + dh), dw, 1.4, facecolor="none", edgecolor="#2C3036", lw=1.1, zorder=5))
    ax.text(64.2, 79.4, "M-MIX50\n双态混合", fontsize=7.0, ha="left", va="center", color="#1A1D21", linespacing=1.25)

    # 4 track schemas in Panel B
    bx0, bx1 = 79.0, 86.4
    b_groups = [
        (92.4, "基态参考", [("T1", c["b_base"], None), ("T2", c["b_base"], None)]),
        (87.8, "新增偏移", [("T1'", c["b_base"], 0.72), ("T2", c["b_base"], None)]),
        (83.2, "通道倍增", [("T1'", c["b_base"], 0.72), ("T1'", c["b_base"], 0.72), ("T2", c["b_base"], None)]),
        (78.2, "杂合缺失", [("T1'", c["b_base"], 0.72), ("T1'", c["b_base"], 0.72)]),
    ]
    for gy, gtitle, lines in b_groups:
        ax.text((bx0 + bx1) / 2, gy + 1.15, gtitle, fontsize=6.7, fontweight="bold",
                ha="center", va="center", color="#1A1D21")
        for idx_l, (lb, lcol, mfrac) in enumerate(lines):
            ly = gy - idx_l * 1.15
            ax.plot([bx0, bx1], [ly, ly], color=lcol, lw=1.6, zorder=3)
            ax.text(bx0 - 0.5, ly, lb, fontsize=5.8, ha="right", va="center", color="#3A3E44")
            if mfrac is not None:
                ax.plot([bx0 + mfrac * (bx1 - bx0)], [ly], marker="s", markersize=3.0, color=c["b_alt"], zorder=5)

    # Panel B Histogram (sharp unimodal peak near 1.5% reaching ~3900)
    hax_b = fig.add_axes([92.2 / 105.8, 77.6 / 100.0, 11.4 / 105.8, 15.0 / 100.0])
    bins_b = np.logspace(np.log10(0.06), np.log10(80.0), 66)
    centers_b = np.sqrt(bins_b[:-1] * bins_b[1:])
    lc_b = np.log10(centers_b)
    counts_b = (
        3850 * np.exp(-0.5 * ((lc_b - np.log10(1.55)) / 0.16) ** 2)
        + 680 * np.exp(-0.5 * ((lc_b - np.log10(0.58)) / 0.25) ** 2)
        + 560 * np.exp(-0.5 * ((lc_b - np.log10(3.5)) / 0.20) ** 2)
    )
    counts_b = np.maximum(0.0, counts_b * (0.90 + 0.18 * rng.random(len(counts_b))))
    counts_b[centers_b > 12] *= 0.08
    hax_b.bar(bins_b[:-1], counts_b, width=np.diff(bins_b), align="edge",
              color=c["hist_b"], edgecolor="none", alpha=0.95, zorder=3)
    _style_log_hist_ax(hax_b, [0, 1000, 2000, 3000, 4000], ["0", "1000", "2000", "3000", "4000"],
                       "特征数", ylim=(0, 4250))

    # =====================================================================
    # PANEL C — Homologous lineage & clonal sub-series
    # =====================================================================
    px, py = 0.8, 48.4
    _draw_panel_frame(ax, px, py, pw, ph, 3.0, c["hdr_c"], c["bg_c"], "C", "[同源簇] 同源基群与克隆子系")

    # Branching lineage tree
    root = (5.0, 58.6)
    l1 = [(7.0, 62.4, c["c_dark"]), (7.0, 54.6, c["c_grey_dk"])]
    l2 = [(9.4, 64.4, c["c_dark"]), (9.4, 60.4, c["c_mag"]),
          (9.4, 56.6, c["c_grey_dk"]), (9.4, 52.8, c["c_grey_dk"])]
    l3 = [(12.2, 65.8, c["c_dark"]), (12.2, 63.4, c["c_dark"]), (12.2, 61.2, c["c_dark"]),
          (12.2, 59.4, c["c_mag"]), (12.2, 57.6, c["c_lav"]),
          (12.2, 55.6, c["c_vio"]), (12.2, 53.6, c["c_grey"]), (12.2, 51.4, c["c_grey"])]

    for (x1, y1, col) in l1:
        ax.plot([root[0], x1], [root[1], y1], color="#6E7278", lw=0.85, zorder=2)
    for idx_p, (x0, y0, _) in enumerate(l1):
        for (x1, y1, col) in l2[idx_p * 2:idx_p * 2 + 2]:
            ax.plot([x0, x1], [y0, y1], color="#6E7278", lw=0.85, zorder=2)
    edges_23 = [(0, 0), (0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (3, 6), (3, 7)]
    for i2, i3 in edges_23:
        ax.plot([l2[i2][0], l3[i3][0]], [l2[i2][1], l3[i3][1]], color="#6E7278", lw=0.75, zorder=2)

    ax.add_patch(Circle(root, 1.55, facecolor="#FFFFFF", edgecolor="#7D8188", lw=0.95, zorder=5))
    ax.text(root[0], root[1], "起点", fontsize=6.4, ha="center", va="center", color="#22252A", zorder=6)
    for grp in (l1, l2, l3):
        for (nx, ny, col) in grp:
            ax.add_patch(Circle((nx, ny), 0.56, facecolor=col, edgecolor="#FFFFFF", lw=0.35, zorder=5))

    # Matrix of circles ("基群样本")
    ax.text(17.7, 67.8, "基群样本", fontsize=7.0, fontweight="bold", ha="center", va="center", color="#1A1D21")
    cols_n, rows_n = 7, 17
    gx0, gy0 = 14.8, 50.6
    dx_g, dy_g = 0.94, 0.96
    for r in range(rows_n):
        for col_i in range(cols_n):
            if r >= 11:
                ccol = c["c_dark"]
            elif r >= 8:
                ccol = c["c_mag"]
            elif r == 7:
                ccol = c["c_lav"] if col_i < 2 else c["c_grey"]
            elif r == 5 and col_i == 0:
                ccol = c["c_vio"]
            else:
                ccol = c["c_grey"]
            ax.add_patch(Circle((gx0 + col_i * dx_g, gy0 + r * dy_g), 0.43,
                                facecolor=ccol, edgecolor="none", zorder=4))

    # 5 radiating wedges + clonal sub-clusters + Fraction table
    ax.text(26.6, 67.8, "子系样本", fontsize=7.0, fontweight="bold", ha="center", va="center", color="#1A1D21")
    ax.text(35.8, 67.8, "占比", fontsize=7.0, fontweight="bold", ha="center", va="center", color="#1A1D21")
    clones = [
        (65.0, c["c_dark"], "C2-1", "50%", 64.5),
        (61.5, c["c_mag"], "C2-52", "26%", 60.2),
        (58.0, c["c_lav"], "C2-4", "0.6%", 57.5),
        (54.5, c["c_vio"], "C2-60", "0.2%", 55.2),
        (51.0, c["c_grey"], "C2-2", "14%", 52.0),
    ]
    for cy_cl, col, cname, frac, sy_src in clones:
        wedge_pts = [(20.9, sy_src), (25.0, cy_cl + 0.85), (25.0, cy_cl - 0.85)]
        ax.add_patch(Polygon(wedge_pts, closed=True, facecolor=col, edgecolor="none", alpha=0.45, zorder=2))
        for _ in range(14):
            cx_dot = rng.uniform(24.7, 26.5)
            cy_dot = rng.uniform(cy_cl - 0.55, cy_cl + 0.55)
            ax.add_patch(Circle((cx_dot, cy_dot), 0.24, facecolor=col, edgecolor="none", alpha=0.92, zorder=4))
        ax.text(27.8, cy_cl, cname, fontsize=7.0, ha="left", va="center", color="#1A1D21")
        ax.text(35.8, cy_cl, frac, fontsize=7.0, ha="center", va="center", color="#1A1D21")

    # Panel C multi-series histogram
    hax_c = fig.add_axes([40.0 / 105.8, 51.4 / 100.0, 11.2 / 105.8, 15.2 / 100.0])
    bins_c = np.logspace(np.log10(0.06), np.log10(90.0), 70)
    cc_c = np.sqrt(bins_c[:-1] * bins_c[1:])
    lc_c = np.log10(cc_c)
    s_lav = 440 * np.exp(-0.5 * ((lc_c - np.log10(0.14)) / 0.08) ** 2) + 210 * np.exp(-0.5 * ((lc_c - np.log10(0.32)) / 0.14) ** 2)
    s_mag = 520 * np.exp(-0.5 * ((lc_c - np.log10(13.0)) / 0.07) ** 2) + 180 * np.exp(-0.5 * ((lc_c - np.log10(6.2)) / 0.10) ** 2)
    s_dk = 580 * np.exp(-0.5 * ((lc_c - np.log10(26.0)) / 0.08) ** 2) + 260 * np.exp(-0.5 * ((lc_c - np.log10(17.5)) / 0.09) ** 2)
    s_gry = 160 * np.exp(-0.5 * ((lc_c - np.log10(7.8)) / 0.12) ** 2)
    # Apply sparse peak masking for authentic discrete spike feel
    mask_l = (rng.random(len(cc_c)) > 0.25)
    hax_c.bar(bins_c[:-1], s_lav * mask_l, width=np.diff(bins_c), align="edge", color=c["c_lav"], alpha=0.80, zorder=3)
    hax_c.bar(bins_c[:-1], s_gry * (rng.random(len(cc_c)) > 0.35), width=np.diff(bins_c), align="edge", color=c["c_grey_dk"], alpha=0.72, zorder=4)
    hax_c.bar(bins_c[:-1], s_mag * (rng.random(len(cc_c)) > 0.30), width=np.diff(bins_c), align="edge", color=c["c_mag"], alpha=0.85, zorder=5)
    hax_c.bar(bins_c[:-1], s_dk * (rng.random(len(cc_c)) > 0.28), width=np.diff(bins_c), align="edge", color=c["c_dark"], alpha=0.90, zorder=6)
    _style_log_hist_ax(hax_c, [0, 200, 400, 600], ["0", "200", "400", "600"], "特征数", ylim=(0, 640))

    # =====================================================================
    # PANEL D — Multi-domain observation samples
    # =====================================================================
    px, py = 53.5, 48.4
    _draw_panel_frame(ax, px, py, pw, ph, 3.0, c["hdr_d"], c["bg_d"], "D", "[多域样本] 跨工况观测样本")

    ax.text(56.6, 68.0, "来源", fontsize=7.0, ha="left", va="center", color="#1A1D21")
    ax.text(56.6, 65.8, "周期", fontsize=7.0, ha="left", va="center", color="#1A1D21")

    donors = [
        (64.0, "D01", "22", ["A", "B"]),
        (70.5, "D02", "74", ["A", "C"]),
        (77.0, "D03", "22", ["D"]),
        (83.5, "D04", "73", ["D"]),
    ]
    for dx, did, age, regs in donors:
        ax.text(dx, 68.0, did, fontsize=7.2, fontweight="bold", ha="center", va="center", color="#1A1D21")
        ax.text(dx, 65.8, age, fontsize=7.0, ha="center", va="center", color="#1A1D21")
        _draw_donor_silhouette(ax, dx, 56.6, 6.2, 13.8, c["d_body"], c["d_edge"])
        if "A" in regs:
            _draw_region_pair(ax, dx, 59.3, 1.35, c["d_r1"])
        if "B" in regs:
            _draw_region_wedge(ax, dx - 0.15, 57.6, 1.35, c["d_r2"])
        if "C" in regs:
            _draw_region_block(ax, dx, 56.5, 1.35, c["d_r3"])
        if "D" in regs:
            _draw_region_node(ax, dx, 62.2, 1.32, c["d_r4"])

    # Panel D Histogram (sparse discrete bars peaking at 10)
    hax_d = fig.add_axes([92.2 / 105.8, 51.4 / 100.0, 11.4 / 105.8, 15.2 / 100.0])
    bins_d = np.logspace(np.log10(0.06), np.log10(80.0), 62)
    cc_d = np.sqrt(bins_d[:-1] * bins_d[1:])
    lc_d = np.log10(cc_d)
    raw_d = 9.5 * np.exp(-0.5 * ((lc_d - np.log10(1.15)) / 0.22) ** 2)
    counts_d = np.round(raw_d * (0.45 + 0.78 * rng.random(len(cc_d))))
    counts_d[(cc_d < 0.18) | (cc_d > 16)] = 0
    # Guarantee peak == 10 near 1%
    pk_idx = int(np.argmin(np.abs(cc_d - 1.1)))
    counts_d[pk_idx] = 10
    hax_d.bar(bins_d[:-1], counts_d, width=np.diff(bins_d), align="edge",
              color=c["hist_d"], edgecolor="none", alpha=0.92, zorder=3)
    _style_log_hist_ax(hax_d, [0, 5, 10], ["0", "5", "10"], "特征数 D01 域A", ylim=(0, 10.9))

    # =====================================================================
    # PANEL E — Sankey flow diagram (Sample -> Assay -> Platform)
    # =====================================================================
    ax.text(1.5, 45.2, "E", fontsize=11.5, fontweight="bold", ha="left", va="center", color="#111318")
    ax.text(10.4, 45.8, "样本", fontsize=8.0, fontweight="bold", ha="center", va="center", color="#1A1D21")
    ax.text(56.0, 45.8, "检测方案", fontsize=8.0, fontweight="bold", ha="center", va="center", color="#1A1D21")
    ax.text(101.2, 45.8, "采集平台", fontsize=8.0, fontweight="bold", ha="center", va="center", color="#1A1D21")

    # Node definitions: (key, label, height, color, text_color)
    left_nodes = [
        ("hm", "基准混样", 3.2, c["s_hm"], "#1A1D21"),
        ("cbl", "基态样本", 1.7, c["s_cbl"], "#1A1D21"),
        ("c", "异态样本", 1.5, c["s_c"], "#1A1D21"),
        ("cmix", "双态混样", 4.1, c["s_cmix"], "#1A1D21"),
        ("ipsc", "子系样本", 1.7, c["s_ipsc"], "#1A1D21"),
        ("fib", "基群样本", 1.8, c["s_fib"], "#1A1D21"),
        ("d1a", "D01 域A", 3.6, c["s_d1a"], "#1A1D21"),
        ("d1b", "D01 域B", 3.4, c["s_d1b"], "#1A1D21"),
        ("d2a", "D02 域A", 3.2, c["s_d2a"], "#1A1D21"),
        ("d2c", "D02 域C", 3.4, c["s_d2c"], "#FFFFFF"),
        ("d3d", "D03 域D", 3.1, c["s_d3d"], "#FFFFFF"),
        ("d4d", "D04 域D", 3.1, c["s_d4d"], "#FFFFFF"),
    ]
    mid_nodes = [
        ("wgs", "广域全谱", 11.4, c["a_wgs"], "#1A1D21"),
        ("fibseq", "纤维测序", 1.25, c["a_wgs"], "#1A1D21"),
        ("pta", "单点扩增", 1.25, c["a_wgs"], "#1A1D21"),
        ("rna", "常规转录", 4.6, c["a_rna"], "#1A1D21"),
        ("kinnex", "长联转录", 1.25, c["a_rna"], "#1A1D21"),
        ("storm", "脉冲转录", 1.25, c["a_rna"], "#1A1D21"),
        ("codec", "双端纠错", 1.35, c["a_dup"], "#FFFFFF"),
        ("comp", "复合双端", 1.35, c["a_dup"], "#FFFFFF"),
        ("hidef", "高精双端", 1.35, c["a_dup"], "#FFFFFF"),
        ("nano", "微纳双端", 1.35, c["a_dup"], "#FFFFFF"),
        ("ppm", "低错双端", 1.35, c["a_dup"], "#FFFFFF"),
        ("vista", "定向双端", 1.35, c["a_dup"], "#FFFFFF"),
        ("atac", "开放探测", 1.25, c["a_epi"], "#1A1D21"),
        ("hic", "构象捕获", 1.25, c["a_epi"], "#1A1D21"),
        ("cut", "锚定标记", 1.25, c["a_epi"], "#1A1D21"),
        ("ehat", "长读标记", 1.25, c["a_me"], "#1A1D21"),
        ("l1", "动态追踪", 1.25, c["a_me"], "#1A1D21"),
        ("tenc", "特征捕获", 1.25, c["a_me"], "#1A1D21"),
    ]
    right_nodes = [
        ("sa", "平台 S-A", 19.6, c["p_sa"], "#1A1D21"),
        ("sb", "平台 S-B", 1.4, c["p_sb"], "#1A1D21"),
        ("sc", "平台 S-C", 1.4, c["p_sc"], "#FFFFFF"),
        ("sd", "平台 S-D", 1.4, c["p_sd"], "#1A1D21"),
        ("la", "平台 L-A", 8.8, c["p_la"], "#1A1D21"),
        ("lb", "平台 L-B", 4.6, c["p_lb"], "#1A1D21"),
        ("lc", "平台 L-C", 1.8, c["p_lc"], "#1A1D21"),
    ]

    def _layout_col(nodes, y_top, y_bot, gaps_extra=None):
        gaps_extra = gaps_extra or {}
        total_h = sum(n[2] for n in nodes)
        n_gaps = len(nodes) - 1
        extra_sum = sum(gaps_extra.values())
        base_gap = max(0.32, ((y_top - y_bot) - total_h - extra_sum) / n_gaps)
        pos = {}
        cur = y_top
        for i, (k, lbl, h, col, tc) in enumerate(nodes):
            yb = cur - h
            pos[k] = (yb, cur, h, lbl, col, tc)
            cur = yb - base_gap - gaps_extra.get(i, 0.0)
        return pos

    pos_l = _layout_col(left_nodes, 43.2, 1.8, {5: 1.45})
    pos_m = _layout_col(mid_nodes, 44.2, 0.7, {2: 0.75, 5: 0.75, 11: 0.75})
    pos_r = _layout_col(right_nodes, 43.4, 2.0, {3: 1.55})

    # Left-to-Middle flows (proportional weights)
    lm_flows = [
        ("hm", [("wgs", 0.44), ("fibseq", 0.08), ("pta", 0.06), ("rna", 0.14), ("codec", 0.06), ("comp", 0.04), ("hidef", 0.05), ("nano", 0.04), ("ppm", 0.05), ("vista", 0.04)]),
        ("cbl", [("wgs", 0.42), ("rna", 0.22), ("codec", 0.09), ("hidef", 0.08), ("nano", 0.07), ("atac", 0.06), ("hic", 0.06)]),
        ("c", [("wgs", 0.42), ("rna", 0.22), ("codec", 0.09), ("hidef", 0.08), ("nano", 0.07), ("atac", 0.06), ("cut", 0.06)]),
        ("cmix", [("wgs", 0.40), ("fibseq", 0.06), ("rna", 0.12), ("kinnex", 0.05), ("storm", 0.05), ("codec", 0.06), ("comp", 0.05), ("hidef", 0.05), ("nano", 0.05), ("ppm", 0.06), ("vista", 0.05)]),
        ("ipsc", [("wgs", 0.36), ("pta", 0.14), ("rna", 0.18), ("atac", 0.08), ("hic", 0.08), ("cut", 0.08), ("ehat", 0.08)]),
        ("fib", [("wgs", 0.32), ("pta", 0.16), ("rna", 0.18), ("atac", 0.09), ("hic", 0.09), ("l1", 0.08), ("tenc", 0.08)]),
        ("d1a", [("wgs", 0.28), ("fibseq", 0.07), ("rna", 0.15), ("kinnex", 0.06), ("codec", 0.06), ("hidef", 0.06), ("nano", 0.06), ("atac", 0.06), ("hic", 0.05), ("ehat", 0.05), ("l1", 0.05), ("tenc", 0.05)]),
        ("d1b", [("wgs", 0.28), ("rna", 0.16), ("storm", 0.06), ("comp", 0.07), ("ppm", 0.07), ("vista", 0.07), ("atac", 0.06), ("cut", 0.06), ("ehat", 0.06), ("l1", 0.05), ("tenc", 0.06)]),
        ("d2a", [("wgs", 0.28), ("rna", 0.16), ("kinnex", 0.06), ("codec", 0.07), ("hidef", 0.07), ("nano", 0.07), ("atac", 0.06), ("hic", 0.06), ("ehat", 0.06), ("l1", 0.05), ("tenc", 0.06)]),
        ("d2c", [("wgs", 0.28), ("rna", 0.16), ("storm", 0.06), ("comp", 0.07), ("ppm", 0.07), ("vista", 0.07), ("atac", 0.06), ("cut", 0.06), ("ehat", 0.06), ("l1", 0.05), ("tenc", 0.06)]),
        ("d3d", [("wgs", 0.28), ("rna", 0.16), ("kinnex", 0.07), ("codec", 0.07), ("hidef", 0.06), ("nano", 0.06), ("atac", 0.06), ("hic", 0.06), ("ehat", 0.06), ("l1", 0.06), ("tenc", 0.06)]),
        ("d4d", [("wgs", 0.28), ("rna", 0.16), ("storm", 0.07), ("comp", 0.07), ("ppm", 0.06), ("vista", 0.06), ("atac", 0.06), ("cut", 0.06), ("ehat", 0.06), ("l1", 0.06), ("tenc", 0.06)]),
    ]

    # Precompute incoming totals at middle nodes for exact stacking
    mid_in_tot = {k: 0.0 for k in pos_m}
    for lk, tgts in lm_flows:
        lh = pos_l[lk][2]
        for mk, w in tgts:
            mid_in_tot[mk] += lh * w

    lx_r, mx_l, mx_r, rx_l = 17.2, 49.4, 62.6, 97.6
    l_cur = {k: pos_l[k][1] for k in pos_l}
    m_in_cur = {k: pos_m[k][1] for k in pos_m}

    for lk, tgts in lm_flows:
        lcol = pos_l[lk][4]
        lh = pos_l[lk][2]
        for mk, w in tgts:
            fh = lh * w
            y0_top = l_cur[lk]
            y0_bot = y0_top - fh
            l_cur[lk] = y0_bot

            mt = mid_in_tot[mk]
            mh = pos_m[mk][2]
            fh_m = mh * (fh / mt) if mt > 0 else 0.0
            y1_top = m_in_cur[mk]
            y1_bot = y1_top - fh_m
            m_in_cur[mk] = y1_bot

            _bezier_ribbon(ax, lx_r, y0_bot, y0_top, mx_l, y1_bot, y1_top, lcol, alpha=0.50, z=2)

    # Middle-to-Right flows
    mr_flows = [
        ("wgs", [("sa", 0.56), ("sb", 0.04), ("sc", 0.05), ("sd", 0.03), ("la", 0.16), ("lb", 0.11), ("lc", 0.05)]),
        ("fibseq", [("la", 0.72), ("lb", 0.28)]),
        ("pta", [("sa", 0.85), ("sc", 0.15)]),
        ("rna", [("sa", 0.68), ("sb", 0.10), ("sd", 0.08), ("lb", 0.14)]),
        ("kinnex", [("la", 1.0)]),
        ("storm", [("sa", 0.55), ("sd", 0.45)]),
        ("codec", [("sa", 0.88), ("sb", 0.12)]),
        ("comp", [("sa", 0.75), ("la", 0.25)]),
        ("hidef", [("la", 1.0)]),
        ("nano", [("sa", 0.78), ("sc", 0.22)]),
        ("ppm", [("sa", 0.82), ("sd", 0.18)]),
        ("vista", [("sa", 0.84), ("lb", 0.16)]),
        ("atac", [("sa", 0.80), ("sb", 0.20)]),
        ("hic", [("sa", 0.82), ("sc", 0.18)]),
        ("cut", [("sa", 0.85), ("sd", 0.15)]),
        ("ehat", [("lb", 0.55), ("lc", 0.45)]),
        ("l1", [("lb", 0.62), ("lc", 0.38)]),
        ("tenc", [("lb", 0.50), ("lc", 0.50)]),
    ]

    r_in_tot = {k: 0.0 for k in pos_r}
    for mk, tgts in mr_flows:
        mh = pos_m[mk][2]
        for rk, w in tgts:
            r_in_tot[rk] += mh * w

    m_out_cur = {k: pos_m[k][1] for k in pos_m}
    r_in_cur = {k: pos_r[k][1] for k in pos_r}

    for mk, tgts in mr_flows:
        mcol = pos_m[mk][4]
        mh = pos_m[mk][2]
        for rk, w in tgts:
            fh = mh * w
            y0_top = m_out_cur[mk]
            y0_bot = y0_top - fh
            m_out_cur[mk] = y0_bot

            rt = r_in_tot[rk]
            rh = pos_r[rk][2]
            fh_r = rh * (fh / rt) if rt > 0 else 0.0
            y1_top = r_in_cur[rk]
            y1_bot = y1_top - fh_r
            r_in_cur[rk] = y1_bot

            _bezier_ribbon(ax, mx_r, y0_bot, y0_top, rx_l, y1_bot, y1_top, mcol, alpha=0.52, z=2)

    # Draw node boxes on top
    for col_pos, x0, nw in ((pos_l, 3.6, 13.6), (pos_m, 49.4, 13.2), (pos_r, 97.6, 7.2)):
        for k, (yb, yt, h, lbl, col, tc) in col_pos.items():
            rs = min(0.35, h * 0.28)
            ax.add_patch(FancyBboxPatch((x0, yb), nw, h,
                                        boxstyle=f"round,pad=0.0,rounding_size={rs}",
                                        facecolor=col, edgecolor="#464A52", lw=0.65, zorder=5))
            fs = 7.4 if h >= 2.5 else (6.5 if h >= 1.3 else 6.1)
            ax.text(x0 + nw / 2, yb + h / 2, lbl, fontsize=fs, fontweight="normal",
                    ha="center", va="center", color=tc, zorder=6)

    # Group bracket vertical lines + vertical Chinese labels
    def _group_bar(bx, y0, y1, lbl):
        ax.plot([bx, bx], [y0, y1], color="#52565E", lw=2.0, solid_capstyle="round", zorder=6)
        ax.text(bx - 1.2, (y0 + y1) / 2, lbl, fontsize=7.6, fontweight="bold",
                ha="center", va="center", rotation=90, color="#1A1D21", zorder=6)

    _group_bar(2.6, pos_l["fib"][0], pos_l["hm"][1], "合成体系")
    _group_bar(2.6, pos_l["d4d"][0], pos_l["d1a"][1], "域样本")
    _group_bar(48.3, pos_m["pta"][0], pos_m["wgs"][1], "全谱")
    _group_bar(48.3, pos_m["storm"][0], pos_m["rna"][1], "转录")
    _group_bar(48.3, pos_m["vista"][0], pos_m["codec"][1], "双链")
    _group_bar(48.3, pos_m["tenc"][0], pos_m["atac"][1], "表观与动态")
    _group_bar(96.5, pos_r["sd"][0], pos_r["sa"][1], "短读长")
    _group_bar(96.5, pos_r["lc"][0], pos_r["la"][1], "长读长")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
