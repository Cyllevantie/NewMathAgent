import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import numpy as np
from scipy.stats import gaussian_kde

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

DEFAULT_COLORS = ["#EC8487", "#6C97C8", "#38B57E"]


def resolve_colors(n=3):
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(n)]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [cmap(pos) for pos in np.linspace(0.2, 0.85, n)]
    return list(DEFAULT_COLORS[:n])


def sample_mixture(rng, n_samples, comps, vmax, y_clip_lo=0.0):
    """Draw deterministic mixture samples: comps = [(weight, loc, scale), ...]."""
    weights = np.array([c[0] for c in comps], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_samples, weights)
    parts = []
    for cnt, (_, loc, scale) in zip(counts, comps):
        if cnt <= 0:
            continue
        if scale <= 0.0:
            parts.append(np.full(cnt, loc, dtype=float))
        else:
            parts.append(rng.normal(loc=loc, scale=scale, size=cnt))
    vals = np.concatenate(parts) if parts else np.zeros(n_samples, dtype=float)
    return np.clip(vals, y_clip_lo, vmax)


def kde_profile(samples, vmax, bw_factor=0.32, y_min_grid=0.0, y_max_grid=None, n_grid=260, tail_thresh=0.006):
    """Compute smooth vertical KDE density curve normalized to peak=1.0."""
    if y_max_grid is None:
        y_max_grid = float(np.max(samples))
    y_max_grid = max(y_min_grid + 0.05 * vmax, min(vmax, y_max_grid))
    grid = np.linspace(y_min_grid, y_max_grid, n_grid)
    kde = gaussian_kde(samples, bw_method=bw_factor)
    dens = kde(grid)
    max_d = dens.max()
    if max_d > 0:
        dens = dens / max_d
    # Trim ultra-thin numerical tails so silhouette ends cleanly
    dens[dens < tail_thresh] = 0.0
    nz = np.where(dens > 0)[0]
    if nz.size > 0:
        hi = min(n_grid - 1, nz[-1] + 1)
        lo = max(0, nz[0])
        grid = grid[lo : hi + 1]
        dens = dens[lo : hi + 1]
    return grid, dens


def draw_violin(ax, x_center, y0, y1, vmax, half_w, grid, dens, facecolor, edgecolor="#4A4A4A", lw=0.65):
    """Draw a vertical flat-bottomed violin polygon inside [y0, y1]."""
    ys = y0 + (grid / vmax) * (y1 - y0)
    # Build closed polygon: left edge bottom->top, right edge top->bottom
    xs_left = x_center - dens * half_w
    xs_right = x_center + dens * half_w
    verts = np.vstack([
        np.column_stack([xs_left, ys]),
        np.column_stack([xs_right[::-1], ys[::-1]]),
    ])
    poly = Polygon(
        verts,
        closed=True,
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        joinstyle="round",
        zorder=3,
    )
    ax.add_patch(poly)


def draw_block_arrow(ax, x_center, y_start, y_end, shaft_w=0.044, head_w=0.148, head_frac=0.46, color="#000000"):
    """Draw a crisp publication-grade solid block arrow (vertical)."""
    dy = y_end - y_start
    head_len = dy * head_frac
    y_neck = y_end - head_len
    sw = shaft_w / 2.0
    hw = head_w / 2.0
    verts = [
        (x_center - sw, y_start),
        (x_center + sw, y_start),
        (x_center + sw, y_neck),
        (x_center + hw, y_neck),
        (x_center, y_end),
        (x_center - hw, y_neck),
        (x_center - sw, y_neck),
    ]
    ax.add_patch(Polygon(verts, closed=True, facecolor=color, edgecolor=color, linewidth=0.3, zorder=5))


def build_column_specs():
    """Return 3 columns x 5 rows reproducing the exact immunity violin matrix."""
    # Each row: (label, vmax, left_comps, right_comps, bw_left, bw_right, y_max_l, y_max_r, y_lo_l, y_lo_r, tail_l, tail_r)
    col1_rows = [
        # Apoe -> 指标 A1 (UP, 0-4.8): L needle+base flare, R big bulb at 2.6 + base flare
        (
            "指标 A1",
            4.8,
            [(0.84, 0.0, 0.05), (0.06, 1.3, 0.65), (0.06, 2.7, 0.75), (0.04, 3.8, 0.6)],
            [(0.28, 0.0, 0.08), (0.58, 2.55, 0.52), (0.10, 1.6, 0.35), (0.04, 3.7, 0.55)],
            0.28,
            0.30,
            4.65,
            4.65,
            0.0,
            0.0,
            0.008,
            0.008,
        ),
        # Ctsd -> 指标 A2 (UP, 0-6.0): L base flare + thin tapering spire, R base flare + plump bulb at 2.45
        (
            "指标 A2",
            6.0,
            [(0.64, 0.0, 0.09), (0.18, 1.5, 0.60), (0.13, 2.8, 0.62), (0.05, 4.1, 0.55)],
            [(0.26, 0.0, 0.12), (0.62, 2.42, 0.55), (0.08, 3.55, 0.55), (0.04, 4.5, 0.45)],
            0.29,
            0.32,
            5.15,
            5.05,
            0.0,
            0.0,
            0.008,
            0.008,
        ),
        # Mitf -> 指标 A3 (UP, 0-6.0): L base + tall oval bulb at 3.1, R small base + wider diamond bulb at 2.75
        (
            "指标 A3",
            6.0,
            [(0.25, 0.0, 0.14), (0.12, 1.35, 0.45), (0.55, 3.05, 0.62), (0.08, 4.15, 0.5)],
            [(0.18, 0.0, 0.14), (0.68, 2.70, 0.60), (0.10, 1.80, 0.42), (0.04, 3.9, 0.45)],
            0.31,
            0.31,
            5.10,
            4.65,
            0.0,
            0.0,
            0.008,
            0.008,
        ),
        # Sall1 -> 指标 A4 (DOWN, 0-6.0): L base + slender spindle at 2.9, R base + shorter slender spindle at 2.35
        (
            "指标 A4",
            6.0,
            [(0.52, 0.0, 0.10), (0.28, 2.75, 0.65), (0.14, 1.55, 0.48), (0.06, 4.1, 0.5)],
            [(0.64, 0.0, 0.09), (0.28, 2.30, 0.48), (0.08, 1.25, 0.40)],
            0.30,
            0.30,
            5.25,
            4.05,
            0.0,
            0.0,
            0.008,
            0.008,
        ),
        # P2ry12 -> 指标 A5 (DOWN, 0-6.0): L moderate base + large round bulb at 3.15, R base + wide lower bulb at 2.5
        (
            "指标 A5",
            6.0,
            [(0.22, 0.0, 0.14), (0.64, 3.12, 0.66), (0.10, 1.95, 0.48), (0.04, 4.2, 0.4)],
            [(0.24, 0.0, 0.15), (0.68, 2.46, 0.60), (0.08, 3.45, 0.40)],
            0.32,
            0.33,
            5.00,
            4.10,
            0.0,
            0.0,
            0.008,
            0.008,
        ),
    ]

    col2_rows = [
        # Homer1 -> 指标 B1 (UP, 0-4.8): L pear bulb at 1.65 + long tail, R plump wide bulb at 1.6
        (
            "指标 B1",
            4.8,
            [(0.12, 0.0, 0.09), (0.62, 1.60, 0.48), (0.18, 2.55, 0.55), (0.08, 3.6, 0.5)],
            [(0.12, 0.0, 0.09), (0.72, 1.56, 0.52), (0.12, 2.65, 0.50), (0.04, 3.55, 0.4)],
            0.30,
            0.32,
            4.55,
            4.20,
            0.0,
            0.0,
            0.008,
            0.008,
        ),
        # Sema3a -> 指标 B2 (UP, 0-3.6): L needle + wide base, R base + slight lower bulge + needle
        (
            "指标 B2",
            3.6,
            [(0.84, 0.0, 0.04), (0.10, 1.2, 0.6), (0.06, 2.4, 0.6)],
            [(0.66, 0.0, 0.05), (0.24, 0.95, 0.36), (0.07, 1.85, 0.45), (0.03, 2.8, 0.4)],
            0.26,
            0.28,
            3.35,
            3.35,
            0.0,
            0.0,
            0.007,
            0.007,
        ),
        # Slc17a7 -> 指标 B3 (DOWN, 0-3.6): L plump bulb at 1.72, R wider diamond bulb at 1.48
        (
            "指标 B3",
            3.6,
            [(0.14, 0.0, 0.08), (0.72, 1.72, 0.42), (0.10, 2.50, 0.38), (0.04, 3.1, 0.3)],
            [(0.10, 0.0, 0.07), (0.76, 1.46, 0.38), (0.10, 2.12, 0.32), (0.04, 2.65, 0.28)],
            0.31,
            0.31,
            3.42,
            3.02,
            0.0,
            0.0,
            0.008,
            0.008,
        ),
        # Slc38a2 -> 指标 B4 (DOWN, 0-3.6): L base + narrow oval bulb at 1.45, R base + medium bulb at 1.05 + long needle
        (
            "指标 B4",
            3.6,
            [(0.58, 0.0, 0.06), (0.30, 1.42, 0.36), (0.08, 2.25, 0.38), (0.04, 2.9, 0.35)],
            [(0.46, 0.0, 0.06), (0.42, 0.98, 0.34), (0.08, 1.95, 0.42), (0.04, 2.85, 0.4)],
            0.29,
            0.29,
            3.35,
            3.35,
            0.0,
            0.0,
            0.007,
            0.007,
        ),
        # Calm1 -> 指标 B5 (DOWN, 0-3.6): L smooth bell at 1.28 + tail, R wider bell at 1.08
        (
            "指标 B5",
            3.6,
            [(0.14, 0.0, 0.08), (0.72, 1.28, 0.40), (0.10, 2.15, 0.45), (0.04, 3.0, 0.38)],
            [(0.14, 0.0, 0.08), (0.78, 1.06, 0.38), (0.08, 1.90, 0.35)],
            0.32,
            0.33,
            3.52,
            2.92,
            0.0,
            0.0,
            0.008,
            0.008,
        ),
    ]

    col3_rows = [
        # Cadm1 -> 指标 C1 (UP, 0-4.8): L wide base + thin needle, R wide base + slender spindle at 2.3
        (
            "指标 C1",
            4.8,
            [(0.84, 0.0, 0.06), (0.10, 1.8, 0.75), (0.06, 3.2, 0.7)],
            [(0.58, 0.0, 0.07), (0.34, 2.32, 0.46), (0.08, 3.4, 0.45)],
            0.27,
            0.29,
            4.45,
            4.20,
            0.0,
            0.0,
            0.007,
            0.007,
        ),
        # Igf1r -> 指标 C2 (UP, 0-4.8): L wide base + slender stalk w/ tiny upper bulge, R base + classic teardrop at 2.2
        (
            "指标 C2",
            4.8,
            [(0.66, 0.0, 0.07), (0.24, 2.1, 0.55), (0.10, 3.15, 0.55)],
            [(0.28, 0.0, 0.11), (0.64, 2.20, 0.50), (0.08, 3.25, 0.42)],
            0.29,
            0.31,
            4.25,
            4.05,
            0.0,
            0.0,
            0.008,
            0.008,
        ),
        # Tubb4a -> 指标 C3 (DOWN, 0-6.0): L base + upper teardrop at 3.1, R smaller base + plump kite bulb at 2.55
        (
            "指标 C3",
            6.0,
            [(0.54, 0.0, 0.09), (0.36, 3.08, 0.55), (0.10, 1.85, 0.55)],
            [(0.24, 0.0, 0.12), (0.68, 2.48, 0.52), (0.08, 3.55, 0.42)],
            0.30,
            0.31,
            5.05,
            4.35,
            0.0,
            0.0,
            0.008,
            0.008,
        ),
        # Cnp -> 指标 C4 (DOWN, 0-6.0): L wide base + thin needle, R wide base + subtle slim bulge at 2.0
        (
            "指标 C4",
            6.0,
            [(0.84, 0.0, 0.07), (0.10, 2.2, 0.9), (0.06, 3.7, 0.7)],
            [(0.68, 0.0, 0.08), (0.24, 2.02, 0.58), (0.08, 3.35, 0.6)],
            0.27,
            0.28,
            4.75,
            4.80,
            0.0,
            0.0,
            0.007,
            0.007,
        ),
        # Plp1 -> 指标 C5 (DOWN, 0-7.2): floating high plump bulbs at 4.15 and 3.9
        (
            "指标 C5",
            7.2,
            [(0.04, 0.0, 0.05), (0.78, 4.15, 0.44), (0.18, 3.45, 0.55)],
            [(0.01, 0.0, 0.05), (0.82, 3.88, 0.44), (0.17, 3.25, 0.48)],
            0.30,
            0.32,
            5.75,
            5.40,
            0.0,
            0.0,
            0.010,
            0.010,
        ),
    ]

    return [
        {
            "title": "簇群 A",
            "n_up": 3,
            "rows": col1_rows,
            "row_y0": [0.695, 0.545, 0.395, 0.175, 0.025],
            "y_div": 0.368,
            "y_down_lbl": 0.340,
            "y_down_arr": (0.316, 0.242),
        },
        {
            "title": r"簇群 B$^{\mathrm{M}}$",
            "n_up": 2,
            "rows": col2_rows,
            "row_y0": [0.695, 0.545, 0.318, 0.172, 0.025],
            "y_div": 0.516,
            "y_down_lbl": 0.488,
            "y_down_arr": (0.472, 0.398),
        },
        {
            "title": "簇群 C",
            "n_up": 2,
            "rows": col3_rows,
            "row_y0": [0.695, 0.545, 0.318, 0.172, 0.025],
            "y_div": 0.516,
            "y_down_lbl": 0.488,
            "y_down_arr": (0.472, 0.398),
        },
    ]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors(3)
    rng = np.random.default_rng(20260916)

    # Match reference AR = 1317 / 1174 = 1.1218
    fig = plt.figure(figsize=(8.98, 8.0), facecolor="#FFFFFF")

    # Top-left panel tag
    fig.text(0.032, 0.946, "K", fontsize=28, fontweight="bold", color="#000000", ha="left", va="center")

    col_specs = build_column_specs()
    # [left, bottom, width, height] for the 3 tall boxed columns
    col_rects = [
        [0.142, 0.142, 0.154, 0.742],
        [0.456, 0.142, 0.154, 0.742],
        [0.764, 0.142, 0.154, 0.742],
    ]

    band_h = 0.118
    x_centers = (0.312, 0.688)
    half_w = 0.132
    n_samples = 2400

    for c_idx, (rect, spec) in enumerate(zip(col_rects, col_specs)):
        ax = fig.add_axes(rect, facecolor="#FFFFFF")
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.0)

        # Clean thick black box border
        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#000000")
            spine.set_linewidth(1.45)

        # Bottom x ticks aligned under the two violins (compact 2-char labels keep zero bbox overlap at 45 deg)
        ax.set_xticks(list(x_centers))
        ax.set_xticklabels(["对照", "扰动"], fontsize=13.5, color="#000000", rotation=40, ha="right", rotation_mode="anchor")
        ax.tick_params(axis="x", which="major", direction="out", length=5.5, width=1.3, pad=4, color="#000000")
        ax.tick_params(axis="y", which="both", left=False, right=False, labelleft=False, labelright=False)

        # Column header inside box
        ax.text(0.50, 0.946, spec["title"], fontsize=19.5, fontweight="normal", color="#000000", ha="center", va="center")

        # Upregulated section header + solid UP arrow
        ax.text(0.415, 0.858, "上调指标", fontsize=11.0, color="#000000", ha="center", va="center")
        draw_block_arrow(ax, x_center=0.845, y_start=0.838, y_end=0.908, shaft_w=0.052, head_w=0.162, head_frac=0.45)

        # Horizontal divider between UP and DOWN sections
        ax.plot([0.072, 0.928], [spec["y_div"], spec["y_div"]], color="#000000", linewidth=1.6, solid_capstyle="butt", zorder=4)

        # Downregulated section header + solid DOWN arrow
        ax.text(0.450, spec["y_down_lbl"], "下调指标", fontsize=11.0, color="#000000", ha="center", va="center")
        y_top_arr, y_bot_arr = spec["y_down_arr"]
        draw_block_arrow(ax, x_center=0.880, y_start=y_top_arr, y_end=y_bot_arr, shaft_w=0.052, head_w=0.162, head_frac=0.45)

        # Draw 5 stacked violin rows
        facecolor = colors[c_idx]
        for row_idx, row_data in enumerate(spec["rows"]):
            (
                label,
                vmax,
                left_comps,
                right_comps,
                bw_l,
                bw_r,
                ymax_l,
                ymax_r,
                ylo_l,
                ylo_r,
                tail_l,
                tail_r,
            ) = row_data
            y0 = spec["row_y0"][row_idx]
            y1 = y0 + band_h
            y_mid = 0.5 * (y0 + y1)

            # Left group violin
            s_left = sample_mixture(rng, n_samples, left_comps, vmax, y_clip_lo=ylo_l)
            g_left, d_left = kde_profile(
                s_left, vmax, bw_factor=bw_l, y_min_grid=ylo_l, y_max_grid=ymax_l, tail_thresh=tail_l
            )
            draw_violin(ax, x_centers[0], y0, y1, vmax, half_w, g_left, d_left, facecolor=facecolor)

            # Right group violin
            s_right = sample_mixture(rng, n_samples, right_comps, vmax, y_clip_lo=ylo_r)
            g_right, d_right = kde_profile(
                s_right, vmax, bw_factor=bw_r, y_min_grid=ylo_r, y_max_grid=ymax_r, tail_thresh=tail_r
            )
            draw_violin(ax, x_centers[1], y0, y1, vmax, half_w, g_right, d_right, facecolor=facecolor)

            # Left tick + indicator label (outside spine via axes transform)
            ax.plot([-0.052, 0.0], [y_mid, y_mid], color="#000000", linewidth=1.3, clip_on=False, transform=ax.transAxes)
            ax.text(-0.078, y_mid, label, fontsize=13.5, color="#000000", ha="right", va="center", transform=ax.transAxes)

            # Right ticks (0 and vmax) + numeric labels
            ax.plot([1.0, 1.052], [y0, y0], color="#000000", linewidth=1.2, clip_on=False, transform=ax.transAxes)
            ax.text(1.076, y0 + 0.004, "0", fontsize=11.5, color="#000000", ha="left", va="center", transform=ax.transAxes)

            ax.plot([1.0, 1.052], [y1, y1], color="#000000", linewidth=1.2, clip_on=False, transform=ax.transAxes)
            ax.text(1.076, y1 - 0.004, f"{vmax:.1f}", fontsize=11.5, color="#000000", ha="left", va="center", transform=ax.transAxes)

    # Invisible padding anchor matching exact reference margin proportions so bbox_inches="tight" preserves AR=1.122
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=-1)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    ax_bg.plot([0.015, 0.985], [0.015, 0.985], alpha=0.0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
