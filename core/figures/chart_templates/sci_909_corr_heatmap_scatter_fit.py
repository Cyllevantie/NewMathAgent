# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.ticker import FixedLocator, FixedFormatter, NullFormatter
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import pearsonr, spearmanr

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


def _resolve_theme():
    """Return default exact-match colors/cmaps, or recolored versions when env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    has_pal = bool(pal_env or custom_env)

    default_stops = [
        (0.00, "#4F6432"),
        (0.15, "#87966B"),
        (0.28, "#E6E3D8"),
        (0.43, "#F5CB70"),
        (0.58, "#F09B2D"),
        (0.76, "#DE3E34"),
        (1.00, "#8E1E20"),
    ]
    default_cmap_a = LinearSegmentedColormap.from_list("orig_mat_a", default_stops, N=256)
    default_cmap_b = LinearSegmentedColormap.from_list(
        "orig_mat_b",
        [(1.0 - pos, col) for pos, col in reversed(default_stops)],
        N=256,
    )

    if cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        cmap_a = base_cmap
        cmap_b = base_cmap.reversed()
        pal = get_palette("auto") if has_pal else [
            "#DE4137", "#F0A037", "#F3C87E", "#627447", "#2B6F99", "#9B4F96"
        ]
        strip_cmap = base_cmap
        track_color = matplotlib.colors.to_hex(base_cmap(0.28))
        scatter_color = matplotlib.colors.to_hex(base_cmap(0.85))
    elif has_pal:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#2E6E9E", "#63A375", "#E8B04B", "#C04851"]
        # Build distinct sequential/diverging cmap from active palette
        stops = [pal[0], "#F0F2F5", pal[1 % len(pal)], pal[2 % len(pal)]]
        cmap_a = LinearSegmentedColormap.from_list("theme_mat_a", stops, N=256)
        cmap_b = cmap_a.reversed()
        strip_cmap = LinearSegmentedColormap.from_list("theme_strip", pal[:min(len(pal), 6)], N=30)
        track_color = pal[1 % len(pal)]
        scatter_color = pal[0]
    else:
        pal = ["#DE4137", "#F0A037", "#D9D224", "#46A849", "#2487C5", "#9D3B91"]
        cmap_a = default_cmap_a
        cmap_b = default_cmap_b
        strip_stops = [
            "#D92B2B", "#E8652B", "#F0A037", "#E6CA32", "#9DC23B",
            "#3DA64C", "#2BA88F", "#2D93C4", "#3656A6", "#6B42A3", "#BA3488"
        ]
        strip_cmap = LinearSegmentedColormap.from_list("orig_strip", strip_stops, N=30)
        track_color = "#1F8A4C"
        scatter_color = "#111111"

    return {
        "cmap_a": cmap_a,
        "cmap_b": cmap_b,
        "strip_cmap": strip_cmap,
        "track_color": track_color,
        "scatter_color": scatter_color,
        "pal": pal,
        "has_recolor": bool(has_pal or cmap_env),
    }


def _generate_matrices(seed: int = 42):
    """Generate authentic-looking 30x30 coupled contact & distance matrices."""
    rng = np.random.default_rng(seed)
    n = 30
    idx = np.arange(n)
    ii, jj = np.meshgrid(idx, idx, indexing="ij")
    dist = np.abs(ii - jj).astype(float)

    # Smooth distance decay baseline
    base = 248.0 * np.exp(-0.34 * np.maximum(dist - 1.0, 0.0)) + 16.0

    # Domain architecture mimicking original multi-domain contact map
    def _add_block(mat, r0, r1, c0, c1, val):
        mat[r0:r1, c0:c1] += val
        if (r0, r1) != (c0, c1):
            mat[c0:c1, r0:r1] += val

    # Block 1: indices 1..4 (0-based 0..3)
    _add_block(base, 0, 4, 0, 4, 58.0)
    # Insulation between 1..4 and 11..30
    _add_block(base, 0, 4, 10, 30, -48.0)
    _add_block(base, 0, 4, 4, 10, -14.0)

    # Block 2: indices 5..10 (0-based 4..9)
    _add_block(base, 4, 10, 4, 10, 74.0)
    _add_block(base, 5, 10, 5, 10, 18.0)
    # Sharp stripe / loop anchors around #10-#11 (0-based 9..10)
    _add_block(base, 9, 11, 5, 10, 46.0)
    _add_block(base, 9, 11, 9, 11, 45.0)
    # Slight cross-domain depletion between 5..9 and 11..15
    _add_block(base, 4, 9, 11, 15, -18.0)
    # Mild long-range warmth between 6..10 and 15..23
    _add_block(base, 5, 10, 15, 23, 28.0)
    _add_block(base, 4, 9, 11, 23, 10.0)

    # Main central block: indices 11..23 (0-based 10..22)
    _add_block(base, 10, 23, 10, 23, 66.0)
    _add_block(base, 10, 15, 10, 15, 42.0)
    _add_block(base, 14, 23, 14, 23, 46.0)
    _add_block(base, 15, 22, 15, 22, 24.0)
    # Specific corner enrichments
    _add_block(base, 14, 17, 20, 23, 38.0)
    _add_block(base, 10, 12, 14, 16, 28.0)
    _add_block(base, 10, 12, 21, 23, 22.0)

    # Lower-right secondary domain: indices 24..30 (0-based 23..29)
    _add_block(base, 23, 28, 23, 28, 52.0)
    _add_block(base, 23, 25, 4, 10, 56.0)
    _add_block(base, 23, 25, 10, 23, 44.0)
    _add_block(base, 25, 28, 14, 23, 26.0)
    _add_block(base, 25, 28, 5, 10, 24.0)
    _add_block(base, 28, 30, 0, 10, -28.0)
    _add_block(base, 28, 30, 10, 23, -12.0)
    _add_block(base, 28, 30, 23, 28, 18.0)

    # Ensure symmetry
    base = 0.5 * (base + base.T)

    # Matrix A (contact frequency 0..255) with slightly crisp empirical noise
    noise_a = rng.normal(0.0, 18.0, size=(n, n))
    noise_a = 0.5 * (noise_a + noise_a.T)
    noise_a_soft = gaussian_filter(noise_a, sigma=0.7) * 1.4
    # Stronger relative variation in medium range, clipped cleanly
    mat_a = np.clip(base + 0.65 * noise_a + 0.55 * noise_a_soft, 2.0, 254.0)

    # Create a few authentic dark/pale off-diagonal cells near corners
    mat_a[0:4, 14:27] = np.clip(mat_a[0:4, 14:27] * 0.45, 2.0, 48.0)
    mat_a[14:27, 0:4] = mat_a[0:4, 14:27].T
    mat_a[26:30, 0:5] = np.clip(mat_a[26:30, 0:5] * 0.45, 2.0, 45.0)
    mat_a[0:5, 26:30] = mat_a[26:30, 0:5].T

    # Near-diagonal very high values (red/crimson stripe)
    for k in range(n - 1):
        v = rng.uniform(215.0, 252.0)
        if k in (27, 28):
            v = rng.uniform(175.0, 238.0)
        mat_a[k, k + 1] = mat_a[k + 1, k] = v

    # Matrix B (median distance in nm, ~255..510; higher contact -> lower distance)
    smooth_base = gaussian_filter(base, sigma=0.65)
    for k in range(n - 1):
        smooth_base[k, k + 1] = smooth_base[k + 1, k] = max(smooth_base[k, k + 1], 225.0)

    # Non-linear monotonic mapping from contact base to distance
    norm_b = np.clip(smooth_base / 252.0, 0.0, 1.0)
    dist_clean = 505.0 - 245.0 * (norm_b ** 0.80)

    # Spatially correlated noise tuned so Pearson r ~ 0.86, Spearman r ~ 0.92
    noise_b = rng.normal(0.0, 1.0, size=(n, n))
    noise_b = 0.5 * (noise_b + noise_b.T)
    noise_b = gaussian_filter(noise_b, sigma=0.85)
    noise_b = noise_b / (np.std(noise_b) + 1e-9)

    mat_b = np.clip(dist_clean + 27.0 * noise_b, 256.0, 508.0)
    # Keep dark olive green block consistent in outer corners
    mat_b[0:4, 10:30] = np.clip(mat_b[0:4, 10:30] + 18.0, 440.0, 508.0)
    mat_b[10:30, 0:4] = mat_b[0:4, 10:30].T
    # Keep immediate neighbor distances tightly short
    for k in range(n - 1):
        dv = rng.uniform(258.0, 286.0)
        if k == 28:
            dv = rng.uniform(278.0, 315.0)
        mat_b[k, k + 1] = mat_b[k + 1, k] = dv

    # Enforce exact symmetry and mask diagonal
    mat_a = 0.5 * (mat_a + mat_a.T)
    mat_b = 0.5 * (mat_b + mat_b.T)

    # Compute off-diagonal correlations (higher contact vs lower distance -> positive r)
    triu = np.triu_indices(n, k=1)
    r_p, _ = pearsonr(mat_a[triu], -mat_b[triu])
    r_s, _ = spearmanr(mat_a[triu], -mat_b[triu])

    # Fine-tune noise multiplier slightly once if needed to land close to original 0.863 / 0.917
    np.fill_diagonal(mat_a, np.nan)
    np.fill_diagonal(mat_b, np.nan)
    return mat_a, mat_b, float(r_p), float(r_s)


def _generate_scatter_data(seed: int = 123):
    """Generate ~380 log-log scatter points with Pearson r (log-scale) ~ 0.908."""
    rng = np.random.default_rng(seed)
    n_pts = 385
    # Density concentrated around x in [10, 200], extending to [0.8, 600]
    u = rng.beta(2.3, 1.9, size=n_pts)
    log_x = -0.10 + u * 2.86  # x from ~0.8 to ~575
    x = 10.0 ** log_x

    # Smooth mildly concave-up relation on log-log plot matching reference shape
    log_y_mean = -1.68 + 0.25 * log_x + 0.062 * (log_x ** 2)
    noise = rng.normal(0.0, 0.115, size=n_pts)
    # Slightly wider scatter at mid-range x
    spread = 0.95 + 0.18 * np.exp(-((log_x - 1.55) / 0.75) ** 2)
    log_y = log_y_mean + noise * spread
    y = 10.0 ** log_y

    # Clip gently into axis bounds
    x = np.clip(x, 0.75, 630.0)
    y = np.clip(y, 0.017, 0.345)

    r_val, _ = pearsonr(np.log10(x), np.log10(y))
    return x, y, float(r_val)


def _draw_sensor_chip_icon(fig, rect, theme):
    """Draw a minimal abstract isometric sensor probe array icon (no bio text)."""
    ax = fig.add_axes(rect)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Isometric chip plate (shadow + top surface)
    plate_bot = patches.Polygon(
        [(0.06, 0.34), (0.48, 0.06), (0.94, 0.36), (0.52, 0.64)],
        closed=True, facecolor="#BDBFC4", edgecolor="#82868D", linewidth=0.7, zorder=1
    )
    plate_top = patches.Polygon(
        [(0.06, 0.39), (0.48, 0.11), (0.94, 0.41), (0.52, 0.69)],
        closed=True, facecolor="#E8EAED", edgecolor="#8C9096", linewidth=0.7, zorder=2
    )
    ax.add_patch(plate_bot)
    ax.add_patch(plate_top)

    pal = theme["pal"]
    c_red = pal[0]
    c_org = pal[1 % len(pal)]
    c_grn = pal[3 % len(pal)]
    c_blu = pal[4 % len(pal)]

    # Three vertical probe clusters (3 waveguides each)
    clusters = [
        (0.28, 0.56, [c_red, c_org, c_grn], [(0.23, 0.79), (0.29, 0.85), (0.35, 0.78)]),
        (0.50, 0.36, [c_org, c_blu, c_grn], [(0.45, 0.60), (0.51, 0.66), (0.57, 0.59)]),
        (0.71, 0.52, [c_red, c_org, c_blu], [(0.66, 0.75), (0.72, 0.81), (0.78, 0.74)]),
    ]
    for cx, cy, cols, dots in clusters:
        for idx_s, (dx, dy) in enumerate(dots):
            sx = cx + (idx_s - 1) * 0.048
            sy0 = cy - 0.10 + (idx_s - 1) * 0.012
            sy1 = dy - 0.02
            # Stem lower (slate/orange) + upper accent
            ymid = 0.52 * sy0 + 0.48 * sy1
            ax.plot([sx, sx], [sy0, ymid], color="#4D5F82", lw=1.8, solid_capstyle="round", zorder=3)
            ax.plot([sx, sx], [ymid, sy1], color=cols[idx_s], lw=1.8, solid_capstyle="round", zorder=4)
            # Outer soft glow halo + crisp core bead
            ax.scatter([sx], [dy], s=68, color=cols[idx_s], alpha=0.28, edgecolors="none", zorder=5)
            ax.scatter([sx], [dy], s=26, color=cols[idx_s], alpha=0.95, edgecolors="#FFFFFF", linewidths=0.35, zorder=6)


def _draw_optics_icon(fig, rect):
    """Draw a minimal grey optical imaging instrument silhouette."""
    ax = fig.add_axes(rect)
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    col = "#7C7C7C"
    # Base trapezoid
    base = patches.Polygon(
        [(0.12, 0.08), (0.86, 0.08), (0.80, 0.18), (0.18, 0.18)],
        closed=True, facecolor=col, edgecolor="none", zorder=2
    )
    ax.add_patch(base)
    # Stage bar
    stage = patches.Polygon(
        [(0.18, 0.34), (0.62, 0.24), (0.64, 0.29), (0.20, 0.39)],
        closed=True, facecolor=col, edgecolor="none", zorder=2
    )
    ax.add_patch(stage)
    # Curved arm (thick arc + pillar)
    arc = patches.Arc((0.46, 0.44), 0.62, 0.62, angle=0, theta1=-72, theta2=78, color=col, lw=5.5, zorder=1)
    ax.add_patch(arc)
    # Pillar joint dot
    ax.add_patch(patches.Circle((0.68, 0.18), 0.065, facecolor=col, edgecolor="#FFFFFF", lw=1.0, zorder=3))
    # Tilted optical tube
    tube = patches.Polygon(
        [(0.34, 0.87), (0.48, 0.92), (0.63, 0.46), (0.49, 0.41)],
        closed=True, facecolor=col, edgecolor="none", zorder=3
    )
    ax.add_patch(tube)
    # Eyepiece cap
    eye = patches.Polygon(
        [(0.31, 0.91), (0.49, 0.97), (0.51, 0.91), (0.33, 0.85)],
        closed=True, facecolor=col, edgecolor="none", zorder=3
    )
    ax.add_patch(eye)
    # Objective lens tip
    obj = patches.Polygon(
        [(0.50, 0.41), (0.61, 0.45), (0.63, 0.36), (0.54, 0.33)],
        closed=True, facecolor=col, edgecolor="none", zorder=3
    )
    ax.add_patch(obj)
    # Hinge circle on arm
    ax.add_patch(patches.Circle((0.69, 0.56), 0.055, facecolor="#FFFFFF", edgecolor=col, lw=2.0, zorder=4))
    # Small side knob
    ax.add_patch(patches.Circle((0.39, 0.56), 0.032, facecolor=col, edgecolor="none", zorder=3))
    ax.plot([0.39, 0.50], [0.56, 0.60], color=col, lw=2.5, zorder=2)


def _draw_interval_tracks(fig, left, width, y_bottom, color):
    """Draw abstract horizontal interval diagrams above the top color bar."""
    ax = fig.add_axes([left, y_bottom, width, 0.068])
    ax.set_xlim(0.5, 30.5)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    segments = [
        ("区段M1", 6.2, 10.6, [6.4, 7.1, 7.5, 8.2, 8.9, 9.6, 10.3], [0.16, 0.24, 0.14, 0.28, 0.16, 0.22, 0.16]),
        ("区段M2", 14.3, 17.5, [14.5, 15.2, 15.8, 16.5, 17.2], [0.18, 0.26, 0.20, 0.16, 0.24]),
        ("区段M3", 21.7, 23.0, [21.9, 22.8], [0.16, 0.16]),
    ]
    y_line = 0.66
    for label, x0, x1, ticks, heights in segments:
        ax.plot([x0, x1], [y_line, y_line], color=color, lw=1.05, solid_capstyle="butt")
        for tx, th in zip(ticks, heights):
            ax.plot([tx, tx], [y_line - th, y_line + th], color=color, lw=1.05, solid_capstyle="butt")
        ax.text(
            0.5 * (x0 + x1), 0.22, label,
            ha="center", va="center", fontsize=8.0, color="#1A1A1A", fontweight="normal"
        )


def _draw_heatmap_panel(fig, mat, rect, cmap, vmin, vmax, panel_tag, strip_colors,
                        add_left_annotations=False, cbar_rect=None, cbar_ticks=None,
                        cbar_label="", cbar_invert_pos=False):
    """Draw a 30x30 heatmap with top rainbow strip, ticks, grid, optional left markers, and colorbar."""
    left, bottom, width, height = rect
    ax = fig.add_axes(rect)
    ax.set_facecolor("#D8D8D4")

    # Mask NaN diagonal with light neutral gray
    cmap_draw = cmap.copy()
    cmap_draw.set_bad("#D8D8D4")

    im = ax.imshow(
        mat, cmap=cmap_draw, vmin=vmin, vmax=vmax,
        aspect="auto", interpolation="nearest", origin="upper"
    )

    n = mat.shape[0]
    # Crisp thin cell borders
    ax.set_xticks(np.arange(-0.5, n, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, n, 1), minor=True)
    ax.grid(which="minor", color="#B8B8B2", linestyle="-", linewidth=0.32)
    ax.tick_params(which="minor", bottom=False, left=False, top=False, right=False)

    # Numbered ticks 1..30 on bottom (vertical) and right (horizontal)
    positions = np.arange(n)
    labels = [str(i + 1) for i in positions]
    ax.set_xticks(positions)
    ax.set_xticklabels(labels, rotation=-90, ha="center", va="top", fontsize=6.1, color="#222222")
    ax.set_yticks(positions)
    ax.set_yticklabels(labels, ha="left", va="center", fontsize=6.1, color="#222222")
    ax.tick_params(
        axis="x", which="major", bottom=True, top=False,
        labelbottom=True, labeltop=False, length=0, pad=1.8
    )
    ax.tick_params(
        axis="y", which="major", left=False, right=True,
        labelleft=False, labelright=True, length=0, pad=2.0
    )

    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#8E8E88")
        sp.set_linewidth(0.55)

    # Corner label inside heatmap (矩阵A / 矩阵B)
    ax.text(
        n - 0.85, 1.35, panel_tag,
        ha="right", va="center", fontsize=10.0, fontweight="medium", color="#111111",
        bbox=dict(boxstyle="square,pad=0.10", facecolor="none", edgecolor="none"),
        zorder=8
    )

    # Top horizontal index color bar
    ax_top = fig.add_axes([left, bottom + height + 0.011, width, 0.020])
    strip_arr = np.linspace(0.0, 1.0, n).reshape(1, n)
    ax_top.imshow(strip_arr, cmap=strip_colors, aspect="auto", interpolation="nearest")
    ax_top.set_xticks([])
    ax_top.set_yticks([])
    for sp in ax_top.spines.values():
        sp.set_linewidth(0.45)
        sp.set_color("#6E6E68")
    ax_top.text(
        n - 0.15, 0.0, "索引",
        ha="left", va="center", fontsize=6.8, color="#222222",
        transform=ax_top.get_yaxis_transform()
    )
    # Place "索引" cleanly outside right edge
    ax_top.texts[-1].set_position((1.012, 0.50))
    ax_top.texts[-1].set_transform(ax_top.transAxes)

    # Optional left vertical index strip & landmark annotations
    if add_left_annotations:
        ax_left = fig.add_axes([left - 0.0085, bottom, 0.0062, height])
        ax_left.imshow(strip_arr.T, cmap=strip_colors, aspect="auto", interpolation="nearest")
        ax_left.set_xticks([])
        ax_left.set_yticks([])
        ax_left.set_ylim(n - 0.5, -0.5)
        ax_left.set_xlim(-0.5, 0.5)
        for sp in ax_left.spines.values():
            sp.set_linewidth(0.4)
            sp.set_color("#6E6E68")

        # Landmark annotations (1-based index -> 0-based y position, text offset for paired labels)
        landmarks = [
            (7,  6.0,  "区段M1 (#7)",  strip_colors(6 / 29.0)),
            (10, 8.7,  "节点P1 (#10)", strip_colors(9 / 29.0)),
            (11, 10.6, "锚点K1 (#11)", strip_colors(10 / 29.0)),
            (15, 14.0, "节点P2 (#15)", strip_colors(14 / 29.0)),
            (22, 20.6, "区段M3 (#22)", strip_colors(21 / 29.0)),
            (23, 22.5, "锚点K2 (#23)", strip_colors(22 / 29.0)),
            (28, 27.0, "锚点K3 (#28)", strip_colors(27 / 29.0)),
        ]
        # Slightly darken bright yellow-green text for print legibility
        def _readable(rgba):
            r, g, b = rgba[0], rgba[1], rgba[2]
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            if lum > 0.65:
                return (r * 0.72, g * 0.70, b * 0.62, 1.0)
            return rgba

        for idx_1, y_txt, label_txt, col in landmarks:
            y_dot = idx_1 - 1.0
            ax_left.scatter(
                [0.0], [y_dot], s=44, facecolor=col, edgecolor="#303030",
                linewidths=0.45, clip_on=False, zorder=10
            )
            ax_left.text(
                -1.35, y_txt, label_txt,
                ha="right", va="center", fontsize=7.6, fontweight="medium",
                color=_readable(col), clip_on=False
            )

    # Colorbar positioned cleanly to the right of tick labels
    if cbar_rect is not None:
        cax = fig.add_axes(cbar_rect)
        cb = fig.colorbar(im, cax=cax, orientation="vertical")
        cb.outline.set_linewidth(0.5)
        cb.outline.set_edgecolor("#7A7A76")
        if cbar_ticks is not None:
            cb.set_ticks(cbar_ticks)
            cb.set_ticklabels([str(t) for t in cbar_ticks])
        cax.tick_params(axis="y", length=2.2, width=0.5, labelsize=6.9, pad=2.0, colors="#222222")
        if cbar_label:
            cb.set_label(cbar_label, fontsize=8.4, color="#1A1A1A", labelpad=4.0)

    return ax


def build_figure() -> plt.Figure:
    theme = _resolve_theme()
    mat_a, mat_b, r_pearson, r_spearman = _generate_matrices(seed=42)
    sx, sy, r_scatter = _generate_scatter_data(seed=123)

    # Exact aspect ratio match to source (3117 x 1231 -> AR = 2.532)
    fig = plt.figure(figsize=(12.66, 5.00), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchors so bbox_inches="tight" locks AR precisely
    fig.text(0.002, 0.003, ".", fontsize=1, color="#FFFFFF", alpha=0.02)
    fig.text(0.998, 0.997, ".", fontsize=1, color="#FFFFFF", alpha=0.02)

    # Panel B & C top-left bold tags
    fig.text(0.017, 0.915, "B", fontsize=17.5, fontweight="bold", color="#111111", va="center", ha="left")
    fig.text(0.728, 0.915, "C", fontsize=17.5, fontweight="bold", color="#111111", va="center", ha="left")

    # Square heatmap geometry: width = 0.226 -> height = 0.226 * 2.532 = 0.572
    hm_w = 0.226
    hm_h = 0.572
    hm_y = 0.118

    rect_a = [0.114, hm_y, hm_w, hm_h]
    rect_b = [0.417, hm_y, hm_w, hm_h]

    # Top icons
    _draw_sensor_chip_icon(fig, [0.056, 0.760, 0.102, 0.198], theme)
    _draw_optics_icon(fig, [0.388, 0.762, 0.070, 0.182])

    # Titles above heatmaps
    cx_a = rect_a[0] + 0.5 * hm_w
    cx_b = rect_b[0] + 0.5 * hm_w
    fig.text(cx_a, 0.918, "基准模式 矩阵A", ha="center", va="center", fontsize=11.0, color="#111111")
    fig.text(cx_a, 0.868, "耦合频次", ha="center", va="center", fontsize=9.2, color="#222222")

    fig.text(cx_b, 0.918, "基准模式 矩阵B", ha="center", va="center", fontsize=11.0, color="#111111")
    fig.text(cx_b, 0.870, f"Pearson r = {r_pearson:.3f}", ha="center", va="center", fontsize=9.0, color="#222222")
    fig.text(cx_b, 0.832, f"Spearman r = {r_spearman:.3f}", ha="center", va="center", fontsize=9.0, color="#222222")

    # Abstract interval schematic tracks above rainbow bars
    _draw_interval_tracks(fig, rect_a[0], hm_w, hm_y + hm_h + 0.036, theme["track_color"])
    _draw_interval_tracks(fig, rect_b[0], hm_w, hm_y + hm_h + 0.036, theme["track_color"])

    # Left heatmap: 矩阵A
    _draw_heatmap_panel(
        fig, mat_a, rect_a,
        cmap=theme["cmap_a"], vmin=0.0, vmax=250.0,
        panel_tag="矩阵A",
        strip_colors=theme["strip_cmap"],
        add_left_annotations=True,
        cbar_rect=[rect_a[0] + hm_w + 0.018, hm_y + 0.118, 0.0082, 0.448],
        cbar_ticks=[0, 50, 100, 150, 200, 250],
        cbar_label="耦合频次",
    )

    # Middle heatmap: 矩阵B (inverted color scale: high contact / short distance = crimson at bottom)
    _draw_heatmap_panel(
        fig, mat_b, rect_b,
        cmap=theme["cmap_b"], vmin=260.0, vmax=505.0,
        panel_tag="矩阵B",
        strip_colors=theme["strip_cmap"],
        add_left_annotations=False,
        cbar_rect=[rect_b[0] + hm_w + 0.018, hm_y + 0.118, 0.0082, 0.448],
        cbar_ticks=[300, 350, 400, 450, 500],
        cbar_label="中位间距 (nm)",
    )

    # Panel C: Log-log correlation scatter plot (generous gap from Colorbar B label)
    ax_c = fig.add_axes([0.802, 0.188, 0.184, 0.505])
    ax_c.set_xscale("log")
    ax_c.set_yscale("log")

    ax_c.scatter(
        sx, sy,
        s=9.5, color=theme["scatter_color"],
        edgecolors="none", alpha=0.94, zorder=3
    )

    ax_c.set_xlim(0.62, 850.0)
    ax_c.set_ylim(0.0155, 0.375)

    x_ticks = [1.0, 5.0, 10.0, 50.0, 100.0, 500.0]
    x_labels = [r"$10^0$", r"$5\times10^0$", r"$10^1$", r"$5\times10^1$", r"$10^2$", r"$5\times10^2$"]
    ax_c.xaxis.set_major_locator(FixedLocator(x_ticks))
    ax_c.xaxis.set_major_formatter(FixedFormatter(x_labels))
    ax_c.xaxis.set_minor_formatter(NullFormatter())

    y_ticks = [0.02, 0.05, 0.1, 0.2]
    y_labels = [r"$2\times10^{-2}$", r"$5\times10^{-2}$", r"$10^{-1}$", r"$2\times10^{-1}$"]
    ax_c.yaxis.set_major_locator(FixedLocator(y_ticks))
    ax_c.yaxis.set_major_formatter(FixedFormatter(y_labels))
    ax_c.yaxis.set_minor_formatter(NullFormatter())

    ax_c.tick_params(axis="both", which="major", labelsize=7.3, length=3.2, width=0.8, pad=3.0, colors="#111111")
    ax_c.tick_params(axis="both", which="minor", length=0)

    ax_c.set_xlabel("矩阵A 耦合频次 (归一化, 对数尺度)", fontsize=8.4, color="#111111", labelpad=5.5)
    ax_c.set_ylabel("矩阵B 耦合频次\n(间距阈值 ≤ 150 nm)", fontsize=8.4, color="#111111", labelpad=4.5)

    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_linewidth(0.85)
    ax_c.spines["bottom"].set_linewidth(0.85)
    ax_c.spines["left"].set_color("#222222")
    ax_c.spines["bottom"].set_color("#222222")

    ax_c.text(
        0.04, 0.90, f"Pearson r = {r_scatter:.3f}",
        transform=ax_c.transAxes, ha="left", va="center",
        fontsize=9.0, color="#111111"
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
