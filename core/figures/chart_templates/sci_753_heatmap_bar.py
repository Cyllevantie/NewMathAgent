# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.patches import Polygon
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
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


def _make_white_to_color_cmap(name, hex_colors):
    return LinearSegmentedColormap.from_list(name, hex_colors, N=512)


def _get_colors():
    """Return left/right colormaps and 3 class colors, honoring env overrides."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )

    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
        vals_l = base_cmap(np.linspace(0.22, 0.96, 256))
        colors_l = np.vstack([[1.0, 1.0, 1.0, 1.0], vals_l])
        cmap_l = LinearSegmentedColormap.from_list("env_left", colors_l, N=512)
        try:
            rev_cmap = plt.get_cmap(env_cmap + "_r")
        except ValueError:
            rev_cmap = base_cmap
        vals_r = rev_cmap(np.linspace(0.22, 0.96, 256))
        colors_r = np.vstack([[1.0, 1.0, 1.0, 1.0], vals_r])
        cmap_r = LinearSegmentedColormap.from_list("env_right", colors_r, N=512)
        if use_pal:
            pal = get_palette("auto")
            c_cls = [pal[0 % len(pal)], pal[1 % len(pal)], pal[2 % len(pal)]]
        else:
            c_cls = [base_cmap(0.25), "#9AA0A6", base_cmap(0.85)]
        return cmap_l, cmap_r, c_cls

    if use_pal:
        pal = get_palette("auto")
        c0 = pal[0 % len(pal)]
        c1 = pal[1 % len(pal)]
        cmap_l = _make_white_to_color_cmap("pal_left", ["#F6F7F9", c0])
        cmap_r = _make_white_to_color_cmap("pal_right", ["#F9F6F5", c1])
        c_cls = [
            pal[2 % len(pal)],
            pal[3 % len(pal)],
            pal[4 % len(pal)],
        ]
        return cmap_l, cmap_r, c_cls

    # Default exact Nature reference palette (inspired by provided swatches)
    cmap_l = _make_white_to_color_cmap(
        "ref_blue",
        ["#F2F4F8", "#D2DAEA", "#8598C3", "#526DA4", "#28509B", "#143D8C"],
    )
    cmap_r = _make_white_to_color_cmap(
        "ref_orange",
        ["#FBF2EE", "#F4C2AC", "#EE936D", "#EE7240", "#E85622"],
    )
    c_cls = ["#0E9F58", "#9AA0A6", "#8B2299"]
    return cmap_l, cmap_r, c_cls


def _build_left_matrix(seed=42):
    """Synthesize 1000x11 baseline-system projection matrix matching reference structure."""
    rng = np.random.default_rng(seed)
    mat = np.full((1000, 11), np.nan, dtype=float)

    # Block 1: rows 0..118, col 0 only (sorted ascending top->bottom)
    n1 = 118
    mat[:n1, 0] = np.geomspace(0.11, 52.0, n1) * rng.uniform(0.95, 1.05, n1)

    # Block 2: rows 118..842, col 1 dominant, col 0 dense striated, col 2 sparse striated
    s2, e2 = 118, 842
    n2 = e2 - s2
    mat[s2:e2, 1] = np.geomspace(0.12, 34.0, n2) * rng.uniform(0.96, 1.04, n2)
    # Col 0 dense barcode stripes with mild upward trend toward bottom
    mask0 = rng.random(n2) < 0.62
    idx0 = np.where(mask0)[0]
    trend0 = np.linspace(0.0, 1.0, n2)[idx0]
    vals0 = np.power(10.0, rng.uniform(-0.75, 0.85, len(idx0)) + 0.55 * trend0)
    # Slight brighter band near rows 120..220 and denser lower half
    mat[s2 + idx0, 0] = np.clip(vals0, 0.09, 65.0)
    # Ensure a crisp horizontal line at top of block 2 in col 2 (as in reference)
    mask2 = rng.random(n2) < 0.14
    idx2 = np.where(mask2)[0]
    mat[s2 + idx2, 2] = np.power(10.0, rng.uniform(-0.85, 0.25, len(idx2)))
    mat[s2:s2 + 6, 2] = np.geomspace(1.2, 8.5, 6)

    # Block 3: tiny B-class (CT-like) block, rows 842..858
    s3, e3 = 842, 858
    n3 = e3 - s3
    mat[s3:e3, 0] = np.geomspace(0.45, 5.8, n3)
    mat[s3:e3, 3] = np.geomspace(1.5, 22.0, n3)

    # Block 4a: C-class (PT-like) main block, rows 858..976
    s4, e4 = 858, 976
    n4 = e4 - s4
    mat[s4:e4, 0] = np.geomspace(0.16, 48.0, n4) * rng.uniform(0.95, 1.05, n4)
    # Col 3 (TH-like): dense striations
    m = rng.random(n4) < 0.62
    mat[s4 + np.where(m)[0], 3] = np.power(10.0, rng.uniform(-0.6, 1.05, m.sum()))
    # Col 4 (AMY-like): sparse mostly top half
    m = rng.random(n4) < 0.15
    mat[s4 + np.where(m)[0], 4] = np.power(10.0, rng.uniform(-0.9, -0.05, m.sum()))
    # Col 5 (HY-like): moderate lower 80%
    m = (rng.random(n4) < 0.44) & (np.arange(n4) > 12)
    mat[s4 + np.where(m)[0], 5] = np.power(10.0, rng.uniform(-0.7, 0.45, m.sum()))
    # Col 6 (PG-like): moderate-dense lower 85%
    m = (rng.random(n4) < 0.56) & (np.arange(n4) > 10)
    mat[s4 + np.where(m)[0], 6] = np.power(10.0, rng.uniform(-0.65, 0.75, m.sum()))
    # Col 7 (PAG-like): nearly empty (2 faint ticks)
    mat[s4 + 88, 7] = 0.25
    mat[s4 + 92, 7] = 0.38
    # Col 8 (SNr-like): moderate-sparse lower 75%
    m = (rng.random(n4) < 0.32) & (np.arange(n4) > 25)
    mat[s4 + np.where(m)[0], 8] = np.power(10.0, rng.uniform(-0.8, 0.35, m.sum()))
    # Col 9 (SCm-like): moderate-dense lower 90%
    m = (rng.random(n4) < 0.54) & (np.arange(n4) > 8)
    mat[s4 + np.where(m)[0], 9] = np.power(10.0, rng.uniform(-0.65, 0.85, m.sum()))
    # Col 10 (HB-like): sparse
    m = (rng.random(n4) < 0.16) & (np.arange(n4) > 15)
    mat[s4 + np.where(m)[0], 10] = np.power(10.0, rng.uniform(-0.85, 0.15, m.sum()))

    # Block 4b: bottom sub-block, rows 976..1000
    s5, e5 = 976, 1000
    n5 = e5 - s5
    mat[s5:e5, 0] = np.geomspace(1.2, 26.0, n5)
    mat[s5:e5, 1] = np.geomspace(0.7, 16.0, n5)
    m = rng.random(n5) < 0.50
    mat[s5 + np.where(m)[0], 2] = np.power(10.0, rng.uniform(-0.5, 0.6, m.sum()))
    m = rng.random(n5) < 0.65
    mat[s5 + np.where(m)[0], 4] = np.power(10.0, rng.uniform(-0.6, 0.55, m.sum()))

    # Add crisp rows near example ticks (i), (ii), (iii)
    mat[142, [0, 2]] = [3.5, 2.2]
    mat[775, [0, 1]] = [14.0, 18.0]
    mat[925, [0, 3, 5, 6, 8, 9, 10]] = [12.0, 4.5, 1.4, 2.2, 1.1, 2.8, 0.9]

    return mat


def _build_right_matrix(seed=108):
    """Synthesize 1000x11 target-system projection matrix matching reference structure."""
    rng = np.random.default_rng(seed)
    mat = np.full((1000, 11), np.nan, dtype=float)

    # Block 1: rows 0..46, col 0 only
    n1 = 46
    mat[:n1, 0] = np.geomspace(0.08, 12.5, n1) * rng.uniform(0.94, 1.06, n1)

    # Block 2: rows 46..140, col 2 dominant, col 0 sparse striated
    s2, e2 = 46, 140
    n2 = e2 - s2
    mat[s2:e2, 2] = np.geomspace(0.05, 6.2, n2) * rng.uniform(0.95, 1.05, n2)
    m = rng.random(n2) < 0.30
    mat[s2 + np.where(m)[0], 0] = np.power(10.0, rng.uniform(-1.15, -0.1, m.sum()))

    # Block 3: rows 140..746, col 1 dominant, col 0 moderate striated, col 2 very sparse
    s3, e3 = 140, 746
    n3 = e3 - s3
    mat[s3:e3, 1] = np.geomspace(0.045, 7.8, n3) * rng.uniform(0.95, 1.05, n3)
    m0 = rng.random(n3) < 0.50
    idx0 = np.where(m0)[0]
    trend0 = np.linspace(0.0, 1.0, n3)[idx0]
    vals0 = np.power(10.0, rng.uniform(-1.1, 0.2, len(idx0)) + 0.55 * trend0)
    mat[s3 + idx0, 0] = np.clip(vals0, 0.04, 14.0)
    m2 = rng.random(n3) < 0.11
    mat[s3 + np.where(m2)[0], 2] = np.power(10.0, rng.uniform(-1.25, -0.35, m2.sum()))

    # Block 4: B-class (CT-like) block, rows 746..788
    s4, e4 = 746, 788
    n4 = e4 - s4
    mat[s4 + 6:e4, 0] = np.geomspace(0.25, 3.6, n4 - 6)
    mat[s4:e4, 3] = np.geomspace(0.55, 6.8, n4)
    mat[s4 + 18, 1] = 0.25

    # Block 5a: C-class (PT-like) main block, rows 788..948
    s5, e5 = 788, 948
    n5 = e5 - s5
    mat[s5:e5, 0] = np.geomspace(0.11, 5.2, n5) * rng.uniform(0.94, 1.06, n5)
    # Col 2 small block near rows 920..948
    mat[920:948, 2] = np.geomspace(0.18, 4.8, 28)
    # Col 3 (TH-like): dense
    m = rng.random(n5) < 0.72
    mat[s5 + np.where(m)[0], 3] = np.power(10.0, rng.uniform(-0.85, 0.45, m.sum()))
    # Col 4 (AMY-like): moderate
    m = (rng.random(n5) < 0.48) & (np.arange(n5) > 8)
    mat[s5 + np.where(m)[0], 4] = np.power(10.0, rng.uniform(-0.95, 0.15, m.sum()))
    # Col 5 (HY-like): moderate
    m = (rng.random(n5) < 0.48) & (np.arange(n5) > 10)
    mat[s5 + np.where(m)[0], 5] = np.power(10.0, rng.uniform(-0.95, 0.12, m.sum()))
    # Col 6 (PG-like): moderate-dense
    m = (rng.random(n5) < 0.58) & (np.arange(n5) > 8)
    mat[s5 + np.where(m)[0], 6] = np.power(10.0, rng.uniform(-0.90, 0.22, m.sum()))
    # Col 7 (PAG-like): moderate-dense (prominent difference vs left panel!)
    m = rng.random(n5) < 0.60
    mat[s5 + np.where(m)[0], 7] = np.power(10.0, rng.uniform(-0.90, 0.25, m.sum()))
    # Col 8 (SNr-like): moderate
    m = (rng.random(n5) < 0.44) & (np.arange(n5) > 14)
    mat[s5 + np.where(m)[0], 8] = np.power(10.0, rng.uniform(-0.95, 0.12, m.sum()))
    # Col 9 (SCm-like): sparse
    m = (rng.random(n5) < 0.26) & (np.arange(n5) > 18)
    mat[s5 + np.where(m)[0], 9] = np.power(10.0, rng.uniform(-1.05, -0.05, m.sum()))
    # Col 10 (HB-like): very sparse
    m = (rng.random(n5) < 0.14) & (np.arange(n5) > 22)
    mat[s5 + np.where(m)[0], 10] = np.power(10.0, rng.uniform(-1.10, -0.15, m.sum()))

    # Block 5b: bottom sub-block, rows 948..1000
    s6, e6 = 948, 1000
    n6 = e6 - s6
    mat[s6:e6, 0] = np.geomspace(0.55, 6.2, n6)
    mat[s6:e6, 1] = np.geomspace(0.28, 7.5, n6)
    m = (rng.random(n6) < 0.85) & (np.arange(n6) > 8)
    mat[s6 + np.where(m)[0], 4] = np.power(10.0, rng.uniform(-0.75, 0.10, m.sum()))

    # Ensure crisp rows at example ticks
    mat[125, [0, 2]] = [1.4, 2.5]
    mat[712, [0, 1]] = [4.2, 5.1]
    mat[870, [0, 3, 4, 5, 6, 7, 8, 9, 10]] = [1.6, 1.4, 0.65, 0.72, 0.95, 1.15, 0.58, 0.45, 0.35]

    return mat


def _draw_curly_brace(fig, x_left, y_bot, y_top, color, lw=1.35, width=0.0065):
    """Draw a sleek right-pointing curly brace in figure coordinates."""
    y_mid = 0.5 * (y_bot + y_top)
    span = y_top - y_bot
    r = min(width, span * 0.25)
    # Build smooth cubic Bezier brace opening left, tip pointing right
    x0 = x_left
    x1 = x_left + width * 0.48
    x2 = x_left + width

    if span < 0.025:
        verts = [
            (x0, y_bot),
            (x1, y_bot),
            (x1, y_mid),
            (x2, y_mid),
            (x1, y_mid),
            (x1, y_top),
            (x0, y_top),
        ]
        codes = [
            MplPath.MOVETO,
            MplPath.CURVE3, MplPath.CURVE3,
            MplPath.LINETO,
            MplPath.LINETO,
            MplPath.CURVE3, MplPath.CURVE3,
        ]
    else:
        verts = [
            (x0, y_bot),
            (x1, y_bot), (x1, y_bot + r * 0.8), (x1, y_bot + r * 1.9),
            (x1, y_mid - r * 1.2),
            (x1, y_mid - r * 0.2), (x1 + 0.15 * width, y_mid), (x2, y_mid),
            (x1 + 0.15 * width, y_mid), (x1, y_mid + r * 0.2), (x1, y_mid + r * 1.2),
            (x1, y_top - r * 1.9),
            (x1, y_top - r * 0.8), (x1, y_top), (x0, y_top),
        ]
        codes = [
            MplPath.MOVETO,
            MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
            MplPath.LINETO,
            MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
            MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
            MplPath.LINETO,
            MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        ]
    patch = PathPatch(
        MplPath(verts, codes),
        transform=fig.transFigure,
        facecolor="none",
        edgecolor=color,
        linewidth=lw,
        capstyle="round",
        clip_on=False,
    )
    fig.patches.append(patch)


def _draw_schematic(ax, title, node_label, targets, region_labels):
    """Draw a minimal Nature-style schematic diagram of a node's projection targets."""
    ax.set_xlim(-0.7, 10.9)
    ax.set_ylim(-0.08, 1.05)
    ax.axis("off")

    # Panel title at top-left
    ax.text(
        -0.55, 0.98, title,
        fontsize=9.4, color="#1A1A1A", ha="left", va="top",
    )

    # Hollow black equilateral triangle (source node)
    cx = 4.65
    y_base = 0.62
    half_w = 1.08
    height = 0.30
    tri = Polygon(
        [(cx - half_w, y_base), (cx + half_w, y_base), (cx, y_base + height)],
        closed=True, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=1.55,
        zorder=3,
    )
    ax.add_patch(tri)

    # Description to the right of triangle
    ax.text(
        cx + 1.62, y_base + height * 0.45, node_label,
        fontsize=8.8, color="#1A1A1A", ha="left", va="center", linespacing=1.22,
    )

    # Vertical stem from triangle base midpoint
    y_stem = 0.54
    ax.plot([cx, cx], [y_base, y_stem], color="#1A1A1A", linewidth=1.1, zorder=2)

    # Branch lines + small filled triangular terminal markers
    y_term = 0.285
    for idx in targets:
        tx = float(idx) + 0.14
        ax.plot([cx, tx], [y_stem, y_term], color="#1A1A1A", linewidth=1.0, zorder=2)
        ax.scatter(
            [tx], [y_term],
            marker="v", s=12.0, color="#1A1A1A", linewidths=0, zorder=4,
        )

    # Target region labels along the bottom, rotated
    for i, lbl in enumerate(region_labels):
        ax.text(
            float(i) + 0.20, 0.215, lbl,
            fontsize=8.0, color="#1A1A1A",
            rotation=42, ha="right", va="top", rotation_mode="anchor",
        )


def main():
    cmap_l, cmap_r, cls_colors = _get_colors()
    cmap_l.set_bad("#FFFFFF")
    cmap_r.set_bad("#FFFFFF")

    mat_l = _build_left_matrix()
    mat_r = _build_right_matrix()

    region_labels = [f"域{c}" for c in "ABCDEFGHIJK"]

    fig = plt.figure(figsize=(10.0, 6.8), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact figure aspect ratio under bbox_inches='tight'
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_anchor.axis("off")
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=1, color="#FFFFFF", alpha=1.0, linewidths=0)

    # Subfigure tag
    fig.text(0.036, 0.946, "b", fontsize=14, fontweight="bold", color="#111111", ha="left", va="top")

    # Layout constants
    hm_y = 0.355
    hm_h = 0.505
    hm_w = 0.312
    xl = 0.094
    xr = 0.562

    # ---------------- Left heatmap (Baseline system) ----------------
    ax_l = fig.add_axes([xl, hm_y, hm_w, hm_h])
    norm_l = LogNorm(vmin=0.075, vmax=125.0)
    im_l = ax_l.imshow(
        mat_l, cmap=cmap_l, norm=norm_l,
        aspect="auto", interpolation="nearest", origin="upper",
    )
    ax_l.set_xlim(-0.5, 10.5)
    ax_l.set_ylim(999.5, -0.5)
    for spine in ax_l.spines.values():
        spine.set_visible(False)

    ax_l.set_xticks(np.arange(11))
    ax_l.set_xticklabels(
        region_labels, rotation=42, ha="right", va="top",
        rotation_mode="anchor", fontsize=8.6, color="#111111",
    )
    ax_l.tick_params(axis="x", length=0, pad=3)

    y_ticks_l = [0, 142, 775, 925, 999]
    y_labels_l = ["1", "(i)", "(ii)", "(iii)", "1,000"]
    ax_l.set_yticks(y_ticks_l)
    ax_l.set_yticklabels(y_labels_l, fontsize=9.0, color="#111111")
    ax_l.tick_params(axis="y", length=0, pad=9)
    # Draw crisp short ticks only for (i), (ii), (iii)
    for yt in (142, 775, 925):
        ax_l.plot([-0.74, -0.46], [yt, yt], color="#222222", linewidth=0.85, clip_on=False)

    fig.text(xl - 0.056, hm_y + hm_h * 0.5, "编码索引", rotation=90,
             ha="center", va="center", fontsize=9.8, color="#111111")
    fig.text(xl + hm_w * 0.5, hm_y + hm_h + 0.056, "基准系统",
             ha="center", va="bottom", fontsize=10.6, color="#111111")

    # Class legend (A类 / B类 / C类) in upper-right empty space of left heatmap
    leg_x = xl + hm_w - 0.072
    leg_ys = [hm_y + hm_h - 0.015, hm_y + hm_h - 0.048, hm_y + hm_h - 0.081]
    leg_names = ["A类", "B类", "C类"]
    for ly, lname, lcol in zip(leg_ys, leg_names, cls_colors):
        fig.lines.append(
            plt.Line2D([leg_x, leg_x + 0.023], [ly, ly],
                       transform=fig.transFigure, color=lcol, linewidth=1.7)
        )
        fig.text(leg_x + 0.029, ly, lname, ha="left", va="center", fontsize=9.0, color="#111111")

    # Curly braces for left heatmap
    def _row_to_fig_y(row):
        return hm_y + hm_h * (1.0 - row / 1000.0)

    bx_l = xl + hm_w + 0.004
    _draw_curly_brace(fig, bx_l, _row_to_fig_y(842), _row_to_fig_y(4), cls_colors[0], lw=1.4, width=0.0068)
    _draw_curly_brace(fig, bx_l, _row_to_fig_y(858), _row_to_fig_y(844), cls_colors[1], lw=1.3, width=0.0058)
    _draw_curly_brace(fig, bx_l, _row_to_fig_y(998), _row_to_fig_y(860), cls_colors[2], lw=1.4, width=0.0068)

    # Left colorbar
    cax_l = fig.add_axes([xl + hm_w + 0.022, hm_y, 0.019, hm_h])
    cb_l = fig.colorbar(im_l, cax=cax_l, orientation="vertical")
    cb_l.outline.set_visible(False)
    cb_l.set_ticks([0.1, 1.0, 10.0, 100.0])
    cb_l.set_ticklabels([r"$10^{-1}$", r"$10^{0}$", r"$10^{1}$", r"$10^{2}$"])
    cax_l.tick_params(axis="y", which="major", labelsize=8.8, length=3.2, width=0.75, pad=3, color="#222222")
    cax_l.tick_params(axis="y", which="minor", length=2.0, width=0.6, color="#444444")
    fig.text(xl + hm_w + 0.0315, hm_y + hm_h + 0.018, "归一化\n编码计数",
             ha="center", va="bottom", fontsize=8.8, color="#111111", linespacing=1.18)

    # ---------------- Right heatmap (Target system) ----------------
    ax_r = fig.add_axes([xr, hm_y, hm_w, hm_h])
    norm_r = LogNorm(vmin=0.035, vmax=24.0)
    im_r = ax_r.imshow(
        mat_r, cmap=cmap_r, norm=norm_r,
        aspect="auto", interpolation="nearest", origin="upper",
    )
    ax_r.set_xlim(-0.5, 10.5)
    ax_r.set_ylim(999.5, -0.5)
    for spine in ax_r.spines.values():
        spine.set_visible(False)

    ax_r.set_xticks(np.arange(11))
    ax_r.set_xticklabels(
        region_labels, rotation=42, ha="right", va="top",
        rotation_mode="anchor", fontsize=8.6, color="#111111",
    )
    ax_r.tick_params(axis="x", length=0, pad=3)

    y_ticks_r = [0, 125, 712, 870, 999]
    y_labels_r = ["1", "(i)", "(ii)", "(iii)", "1,000"]
    ax_r.set_yticks(y_ticks_r)
    ax_r.set_yticklabels(y_labels_r, fontsize=9.0, color="#111111")
    ax_r.tick_params(axis="y", length=0, pad=9)
    for yt in (125, 712, 870):
        ax_r.plot([-0.74, -0.46], [yt, yt], color="#222222", linewidth=0.85, clip_on=False)

    fig.text(xr - 0.056, hm_y + hm_h * 0.5, "编码索引", rotation=90,
             ha="center", va="center", fontsize=9.8, color="#111111")
    fig.text(xr + hm_w * 0.5, hm_y + hm_h + 0.056, "目标系统",
             ha="center", va="bottom", fontsize=10.6, color="#111111")

    # Curly braces for right heatmap
    bx_r = xr + hm_w + 0.004
    _draw_curly_brace(fig, bx_r, _row_to_fig_y(746), _row_to_fig_y(4), cls_colors[0], lw=1.4, width=0.0068)
    _draw_curly_brace(fig, bx_r, _row_to_fig_y(788), _row_to_fig_y(748), cls_colors[1], lw=1.3, width=0.0058)
    _draw_curly_brace(fig, bx_r, _row_to_fig_y(998), _row_to_fig_y(790), cls_colors[2], lw=1.4, width=0.0068)

    # Right colorbar
    cax_r = fig.add_axes([xr + hm_w + 0.032, hm_y, 0.019, hm_h])
    cb_r = fig.colorbar(im_r, cax=cax_r, orientation="vertical")
    cb_r.outline.set_visible(False)
    cb_r.set_ticks([0.1, 1.0, 10.0])
    cb_r.set_ticklabels([r"$10^{-1}$", r"$10^{0}$", r"$10^{1}$"])
    cax_r.tick_params(axis="y", which="major", labelsize=8.8, length=3.2, width=0.75, pad=3, color="#222222")
    cax_r.tick_params(axis="y", which="minor", length=2.0, width=0.6, color="#444444")
    fig.text(xr + hm_w + 0.0415, hm_y + hm_h + 0.018, "归一化\n编码计数",
             ha="center", va="bottom", fontsize=8.8, color="#111111", linespacing=1.18)

    # ---------------- Bottom row: 3 schematic diagrams ----------------
    sch_specs = [
        ([0.072, 0.030, 0.278, 0.236], "示例 (i)", "源区\n(A类节点)", [0, 2]),
        ([0.362, 0.030, 0.278, 0.236], "示例 (ii)", "源区\n(A类节点)", [0, 1]),
        ([0.652, 0.030, 0.278, 0.236], "示例 (iii)", "源区\n(C类节点)", [0, 3, 4, 5, 6, 7, 8, 9, 10]),
    ]
    for rect, title, nlabel, targets in sch_specs:
        ax_s = fig.add_axes(rect)
        _draw_schematic(ax_s, title, nlabel, targets, region_labels)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
