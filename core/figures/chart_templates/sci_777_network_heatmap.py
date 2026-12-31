# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.collections import PolyCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize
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


def _build_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        # Ensure distinct entries
        while len(pal) < 4:
            pal.append(pal[0])
        accent = pal[0]
        track_a = pal[1]
        track_b = pal[2]
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
        else:
            cmap = LinearSegmentedColormap.from_list(
                "custom_hic",
                ["#FFFFFF", "#F7F7F7", pal[3 % len(pal)], pal[0]],
                N=256,
            )
    else:
        # Exact reference colors from lib1_02489_p02.png
        accent = "#C6403C"       # red pointer, dashed lines, locus bar, target marker
        track_a = "#345736"      # dark forest green (top 2 tracks)
        track_b = "#7D82AA"      # muted slate-periwinkle (bottom 2 tracks)
        if cmap_env:
            cmap = plt.get_cmap(cmap_env)
        else:
            cmap = LinearSegmentedColormap.from_list(
                "ref_hic",
                [
                    (0.00, "#FFFFFF"),
                    (0.10, "#FCE7E1"),
                    (0.26, "#F6B2A3"),
                    (0.46, "#EE7C6A"),
                    (0.68, "#C6403C"),
                    (0.86, "#882224"),
                    (1.00, "#521013"),
                ],
                N=256,
            )
    return cmap, accent, track_a, track_b


def _synthesize_contact_matrix(n=98, seed=2025):
    rng = np.random.default_rng(seed)
    i_idx, j_idx = np.meshgrid(np.arange(n), np.arange(n), indexing="ij")
    dist = np.abs(j_idx - i_idx).astype(float)

    # Distance decay keeping lively salmon/coral texture all the way to the apex
    base = 0.86 * np.exp(-dist / 42.0) + 0.17 * np.exp(-dist / 120.0)

    # Structural interaction domains (matching reference TAD geometry)
    # Softly tapered transition around bin 62-64 so boundary looks natural, not razor-cut
    left_w = 1.0 / (1.0 + np.exp((j_idx - 62.5) / 2.6)) * 1.0 / (1.0 + np.exp((i_idx - 62.5) / 2.6))
    right_w = 1.0 / (1.0 + np.exp(-(i_idx - 62.5) / 2.6)) * 1.0 / (1.0 + np.exp(-(j_idx - 62.5) / 2.6))
    cross_w = 1.0 - np.clip(left_w + right_w, 0.0, 1.0)

    # Sub-domain enrichments inside left block and right block
    b_core = ((i_idx >= 18) & (i_idx < 62) & (j_idx >= 18) & (j_idx < 62)).astype(float)
    b_r_mid = ((i_idx >= 63) & (i_idx < 85) & (j_idx >= 63) & (j_idx < 85)).astype(float)

    # Rich diagonal streaks along constant i and constant j (characteristic of Hi-C contact maps)
    stripe_i = np.zeros((n, n))
    stripe_j = np.zeros((n, n))
    for pos, strength, wid in [
        (6, 0.10, 4.0), (14, 0.09, 5.0), (22, 0.13, 6.0), (30, 0.12, 4.5),
        (37, 0.16, 6.5), (43, 0.15, 5.5), (51, 0.12, 5.0), (59, 0.14, 4.5),
        (69, 0.10, 5.0), (77, 0.11, 5.5), (88, 0.09, 4.5),
    ]:
        stripe_i += strength * np.exp(-((i_idx - pos) ** 2) / wid)
        stripe_j += strength * np.exp(-((j_idx - pos) ** 2) / wid)

    # Slight pale pocket on lower-left off-diagonal matching reference
    left_pocket = np.exp(-(((i_idx - 6) ** 2) / 55.0 + ((j_idx - 22) ** 2) / 65.0))
    # Localized dark enrichment clusters inside the left-center domain and apex
    hot = (
        0.24 * np.exp(-(((i_idx - 20) ** 2) + ((j_idx - 48) ** 2)) / 60.0)
        + 0.26 * np.exp(-(((i_idx - 34) ** 2) + ((j_idx - 46) ** 2)) / 48.0)
        + 0.20 * np.exp(-(((i_idx - 10) ** 2) + ((j_idx - 40) ** 2)) / 65.0)
        + 0.22 * np.exp(-(((i_idx - 46) ** 2) + ((j_idx - 61) ** 2)) / 36.0)
        + 0.18 * np.exp(-(((i_idx - 14) ** 2) + ((j_idx - 76) ** 2)) / 95.0)
    )

    mat = (
        base
        + 0.14 * left_w
        + 0.09 * b_core
        + 0.11 * right_w
        + 0.07 * b_r_mid
        - 0.19 * cross_w
        - 0.11 * left_pocket
        + 0.62 * (stripe_i + stripe_j) * np.exp(-dist / 68.0)
        + hot
    )

    # Very strong dark maroon band along the bottom (near diagonal)
    near_diag = np.exp(-(dist ** 2) / 14.0)
    mat = mat * (1.0 - 0.68 * near_diag) + 1.0 * (0.68 * near_diag)

    # High-contrast speckled Hi-C texture across the entire triangle
    speckle = rng.normal(0.0, 0.23, size=(n, n))
    # Sparse crisp white & dark maroon dots like real normalized contact maps
    drop_white = rng.random((n, n)) < 0.11
    drop_dark = rng.random((n, n)) < 0.08
    speckle = np.where(drop_white, speckle - 0.28, speckle)
    speckle = np.where(drop_dark, speckle + 0.28, speckle)
    # Also sprinkle occasional salmon-red speckles into the upper-right cross region
    upper_boost = (cross_w > 0.45) & (rng.random((n, n)) < 0.26)
    speckle = np.where(upper_boost, speckle + 0.22, speckle)

    speckle_scale = np.clip((dist - 1.5) / 4.5, 0.14, 1.0)
    mat = mat + speckle * speckle_scale

    mat = 0.5 * (mat + mat.T)
    mat = np.clip(mat, 0.0, 1.0)
    return np.power(mat, 1.02)


def _build_peak_profile(x, peaks, seed=0):
    rng = np.random.default_rng(seed)
    y = np.full_like(x, 0.015)
    for center, width, height, kind in peaks:
        if kind == "gauss":
            y += height * np.exp(-((x - center) ** 2) / (2.0 * width ** 2))
        elif kind == "box":
            mask = np.abs(x - center) <= width
            y += height * mask.astype(float)
        elif kind == "asym":
            d = x - center
            s = np.where(d < 0, width * 0.7, width * 1.4)
            y += height * np.exp(-(d ** 2) / (2.0 * s ** 2))
    # Stepped high-frequency jagged texture like real signal tracks
    coarse = np.interp(x, np.linspace(0, 1, 80), rng.uniform(-0.18, 0.22, 80))
    fine = np.interp(x, np.linspace(0, 1, 240), rng.uniform(-0.14, 0.18, 240))
    y = y * (1.0 + 0.90 * coarse + 0.65 * fine)
    # Discretize into narrow bins for authentic dense signal-track silhouette
    step_bins = 260
    edges = np.linspace(0.0, 1.0, step_bins + 1)
    idx = np.clip(np.digitize(x, edges) - 1, 0, step_bins - 1)
    y_step = np.zeros_like(y)
    for b in range(step_bins):
        m = idx == b
        if np.any(m):
            y_step[m] = np.mean(y[m])
    return np.clip(y_step, 0.020, 0.96)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, accent, track_a, track_b = _build_colors()

    # Exact reference canvas aspect ratio: 1060 x 893 -> AR = 1.1870
    fig = plt.figure(figsize=(10.6, 8.93), facecolor="#FFFFFF")

    # Invisible full-canvas anchor axis to preserve exact aspect ratio under bbox_inches="tight"
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.set_xticks([])
    ax_ov.set_yticks([])
    ax_ov.plot([0.002, 0.998], [0.002, 0.998], linestyle="", marker=".", markersize=0.6, color="#FEFEFE")

    # Panel label 'c' (top left)
    ax_ov.text(
        0.041, 0.958, "c",
        fontsize=24, fontweight="bold", color="#000000",
        ha="left", va="top", family="sans-serif",
    )

    # Coordinate geometry for triangular heatmap
    # Reference base spans x in [0.116, 0.956], base at y = 0.411, apex at y = 0.906
    x_left, x_right = 0.116, 0.956
    y_base = 0.411
    tri_w = x_right - x_left
    tri_h = 0.495  # exact 45-degree right isosceles triangle visually (0.495 / (0.840*1.187) = 0.496)

    n = 98
    mat = _synthesize_contact_matrix(n=n, seed=2025)

    # Draw rotated diamond cells directly in normalized figure-data coords on ax_hm
    ax_hm = fig.add_axes([x_left, y_base, tri_w, tri_h], frameon=False)
    ax_hm.set_xlim(0.0, float(n))
    ax_hm.set_ylim(0.0, float(n) / 2.0)
    ax_hm.set_xticks([])
    ax_hm.set_yticks([])

    verts = []
    vals = []
    for i in range(n):
        for j in range(i, n):
            cx = 0.5 * (i + j + 1)
            cy = 0.5 * (j - i)
            if j == i:
                # Diagonal clipped cleanly at baseline y=0 with crisp tiny upward sawtooth gaps
                hw = 0.34
                verts.append([(cx - hw, 0.0), (cx, 0.51), (cx + hw, 0.0)])
            else:
                verts.append([
                    (cx - 0.51, cy),
                    (cx, cy + 0.51),
                    (cx + 0.51, cy),
                    (cx, cy - 0.51),
                ])
            vals.append(mat[i, j])

    norm = Normalize(vmin=0.0, vmax=1.0)
    pc = PolyCollection(
        verts,
        array=np.asarray(vals, dtype=float),
        cmap=cmap,
        norm=norm,
        edgecolors="face",
        linewidths=0.18,
        antialiased=True,
    )
    ax_hm.add_collection(pc)

    # Crisp thin outer diagonal borders of the triangle (no bottom line, matching sawtooth base)
    ax_hm.plot([0.0, n / 2.0, n], [0.0, n / 2.0, 0.0], color="#111111", lw=1.05, solid_capstyle="butt", zorder=5)

    # Mask corners slightly outside exact triangle line so edge cells stay razor-sharp
    tri_left_mask = patches.Polygon(
        [(0.0, 0.0), (0.0, n / 2.0), (n / 2.0, n / 2.0)],
        closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=4,
    )
    tri_right_mask = patches.Polygon(
        [(n, 0.0), (n, n / 2.0), (n / 2.0, n / 2.0)],
        closed=True, facecolor="#FFFFFF", edgecolor="none", zorder=4,
    )
    ax_hm.add_patch(tri_left_mask)
    ax_hm.add_patch(tri_right_mask)

    # Small vertical colorbar beside the lower-right slope
    cax = fig.add_axes([0.888, 0.525, 0.0155, 0.056])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.set_ticks([0.0, 1.0])
    cb.set_ticklabels(["0", "1"])
    cb.ax.tick_params(labelsize=14, length=4.5, width=0.95, pad=3.5, color="#111111")
    for sp in cb.ax.spines.values():
        sp.set_edgecolor("#111111")
        sp.set_linewidth(0.85)

    # Genomic coordinate mapping: x_left = 35,935,000, x_right = 36,422,000
    coord_min = 35935000.0
    coord_max = 36422000.0

    def c2x(val):
        return x_left + (val - coord_min) / (coord_max - coord_min) * tri_w

    # Left axis header label (desensitized)
    ax_ov.text(
        0.114, 0.391, "通道 10:",
        fontsize=13.5, color="#111111", ha="right", va="center",
    )

    # Coordinate ticks and numbers (tick sits immediately to the right of each label)
    ticks = [36000000, 36100000, 36200000, 36300000, 36400000]
    for tv in ticks:
        tx = c2x(tv)
        ax_ov.plot([tx, tx], [0.396, 0.409], color="#222222", lw=0.85)
        ax_ov.text(
            tx - 0.004, 0.391, f"{tv}",
            fontsize=13.5, color="#111111", ha="right", va="center",
        )

    # Left-side marker annotations (desensitized replacements for gene symbols)
    # 节点A (leftmost, black bar-tick glyph)
    xa = c2x(35933000)
    ax_ov.text(xa - 0.004, 0.354, "节点A", fontsize=12.5, style="italic", color="#111111", ha="right", va="center")
    ax_ov.plot([xa, xa + 0.011], [0.356, 0.356], color="#111111", lw=0.8)
    for dx in (0.005, 0.009):
        ax_ov.plot([xa + dx, xa + dx], [0.348, 0.364], color="#111111", lw=1.15)

    # 节点B (slightly lower, black)
    xb = c2x(35958000)
    ax_ov.text(xb - 0.004, 0.329, "节点B", fontsize=12.5, style="italic", color="#111111", ha="right", va="center")
    ax_ov.plot([xb, xb + 0.006], [0.331, 0.331], color="#111111", lw=0.8)
    for dx in (0.002, 0.005):
        ax_ov.plot([xb + dx, xb + dx], [0.322, 0.338], color="#111111", lw=1.15)

    # 目标C (red highlight matching FZD8)
    xc = c2x(35985000)
    ax_ov.text(xc - 0.004, 0.354, "目标C", fontsize=12.5, style="italic", color=accent, ha="right", va="center")
    ax_ov.plot([xc + 0.003, xc + 0.003], [0.346, 0.362], color="#111111", lw=2.0)

    # 区段D (matching FW312330)
    xd = c2x(36038000)
    ax_ov.text(xd, 0.354, "区段D", fontsize=12.5, style="italic", color="#111111", ha="center", va="center")

    # Zoomed target locus pointer triangle at 36,238,730
    x_ptr = c2x(36238730)
    bar_left = 0.415
    bar_right = 0.950
    bar_y = 0.273
    bar_h = 0.0125

    ptr_tri = patches.Polygon(
        [(x_ptr, y_base - 0.001), (x_ptr - 0.0095, y_base - 0.032), (x_ptr + 0.0095, y_base - 0.032)],
        closed=True, facecolor=accent, edgecolor="none", zorder=6,
    )
    ax_ov.add_patch(ptr_tri)

    # Dashed red zoom connector lines from pointer to ends of red bar
    ax_ov.plot(
        [x_ptr - 0.006, bar_left],
        [y_base - 0.032, bar_y + bar_h + 0.001],
        color=accent, lw=1.9, linestyle=(0, (4.2, 2.8)), solid_capstyle="butt", zorder=5,
    )
    ax_ov.plot(
        [x_ptr + 0.006, bar_right],
        [y_base - 0.032, bar_y + bar_h + 0.001],
        color=accent, lw=1.9, linestyle=(0, (4.2, 2.8)), solid_capstyle="butt", zorder=5,
    )

    # Locus annotation text centered between dashed lines above red bar
    x_mid_bar = 0.5 * (bar_left + bar_right)
    ax_ov.text(
        x_mid_bar, 0.333, "关键区段",
        fontsize=13.5, style="italic", color="#111111", ha="center", va="center",
    )
    ax_ov.text(
        x_mid_bar, 0.302, "通道 10: 36238421–36239039",
        fontsize=13.5, color="#111111", ha="center", va="center",
    )

    # Thick solid red bar across top of signal tracks
    locus_bar = patches.Rectangle(
        (bar_left, bar_y), bar_right - bar_left, bar_h,
        facecolor=accent, edgecolor="none", zorder=5,
    )
    ax_ov.add_patch(locus_bar)

    # Four signal peak tracks directly under the red bar
    x_sig = np.linspace(0.0, 1.0, 600)

    # Track 1: 工况A - 特征M1 (green)
    y1 = _build_peak_profile(
        x_sig,
        [
            (0.03, 0.028, 0.14, "gauss"),
            (0.11, 0.032, 0.10, "gauss"),
            (0.19, 0.030, 0.12, "gauss"),
            (0.28, 0.032, 0.30, "box"),
            (0.35, 0.026, 0.34, "gauss"),
            (0.41, 0.025, 0.38, "gauss"),
            (0.49, 0.036, 0.78, "asym"),
            (0.55, 0.024, 0.36, "gauss"),
            (0.63, 0.042, 0.38, "gauss"),
            (0.71, 0.035, 0.38, "gauss"),
            (0.79, 0.038, 0.26, "gauss"),
            (0.87, 0.028, 0.18, "gauss"),
            (0.94, 0.022, 0.10, "gauss"),
        ],
        seed=101,
    )

    # Track 2: 工况A - 特征M2 (green)
    y2 = _build_peak_profile(
        x_sig,
        [
            (0.06, 0.020, 0.09, "gauss"),
            (0.11, 0.020, 0.18, "gauss"),
            (0.23, 0.028, 0.38, "gauss"),
            (0.29, 0.020, 0.44, "box"),
            (0.34, 0.022, 0.22, "gauss"),
            (0.39, 0.028, 0.42, "gauss"),
            (0.46, 0.026, 0.16, "gauss"),
            (0.53, 0.025, 0.44, "gauss"),
            (0.58, 0.020, 0.30, "gauss"),
            (0.635, 0.014, 0.80, "box"),
            (0.67, 0.020, 0.36, "gauss"),
            (0.75, 0.026, 0.38, "gauss"),
            (0.81, 0.020, 0.16, "gauss"),
            (0.86, 0.022, 0.24, "gauss"),
            (0.94, 0.024, 0.30, "gauss"),
        ],
        seed=202,
    )

    # Track 3: 工况B - 特征M1 (slate-periwinkle)
    y3 = _build_peak_profile(
        x_sig,
        [
            (0.022, 0.011, 0.84, "box"),
            (0.048, 0.013, 0.60, "box"),
            (0.14, 0.018, 0.09, "gauss"),
            (0.25, 0.026, 0.24, "box"),
            (0.31, 0.020, 0.12, "box"),
            (0.375, 0.024, 0.50, "box"),
            (0.48, 0.022, 0.18, "box"),
            (0.56, 0.016, 0.14, "box"),
            (0.64, 0.024, 0.14, "box"),
            (0.75, 0.022, 0.16, "box"),
            (0.84, 0.026, 0.22, "box"),
            (0.93, 0.032, 0.40, "box"),
            (0.985, 0.018, 0.46, "box"),
        ],
        seed=303,
    )

    # Track 4: 工况B - 特征M2 (slate-periwinkle)
    y4 = _build_peak_profile(
        x_sig,
        [
            (0.07, 0.016, 0.10, "gauss"),
            (0.11, 0.016, 0.18, "gauss"),
            (0.155, 0.018, 0.36, "gauss"),
            (0.195, 0.017, 0.46, "box"),
            (0.235, 0.018, 0.34, "gauss"),
            (0.32, 0.022, 0.20, "gauss"),
            (0.37, 0.018, 0.16, "gauss"),
            (0.42, 0.016, 0.18, "gauss"),
            (0.51, 0.016, 0.14, "gauss"),
            (0.59, 0.017, 0.68, "box"),
            (0.625, 0.016, 0.38, "gauss"),
            (0.735, 0.020, 0.50, "box"),
            (0.80, 0.018, 0.16, "gauss"),
            (0.87, 0.016, 0.26, "gauss"),
            (0.945, 0.018, 0.40, "box"),
        ],
        seed=404,
    )

    track_specs = [
        (0.215, 0.036, y1, track_a, "特征M1"),
        (0.158, 0.036, y2, track_a, "特征M2"),
        (0.101, 0.036, y3, track_b, "特征M1"),
        (0.045, 0.036, y4, track_b, "特征M2"),
    ]

    track_left = bar_left + 0.002
    track_width = bar_right - bar_left + 0.006

    for y0, th, y_vals, col, lbl in track_specs:
        ax_t = fig.add_axes([track_left, y0, track_width, th], frameon=False)
        ax_t.set_xlim(0.0, 1.0)
        ax_t.set_ylim(0.0, 1.0)
        ax_t.set_xticks([])
        ax_t.set_yticks([])

        ax_t.fill_between(x_sig, 0.0, y_vals, color=col, linewidth=0.0, alpha=0.98)
        # L-shaped axis frame + tiny top tick matching reference
        ax_t.plot([0.0, 0.0, 1.0], [1.0, 0.0, 0.0], color="#555555", lw=0.85, clip_on=False)
        ax_t.plot([0.0, 0.012], [1.0, 1.0], color="#555555", lw=0.85, clip_on=False)

        ax_ov.text(
            0.291, y0 + 0.46 * th, lbl,
            fontsize=13.5, color="#111111", ha="left", va="center",
        )

    # Group labels (工况A / 工况B) and vertical "峰值" labels
    ax_ov.text(0.170, 0.214, "工况A", fontsize=14.0, color="#111111", ha="left", va="center")
    ax_ov.text(0.152, 0.123, "工况B", fontsize=14.0, color="#111111", ha="left", va="center")

    ax_ov.text(
        0.397, 0.203, "峰值",
        fontsize=13.5, color=track_a, ha="center", va="center", rotation=90,
    )
    ax_ov.text(
        0.397, 0.090, "峰值",
        fontsize=13.5, color=track_b, ha="center", va="center", rotation=90,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
