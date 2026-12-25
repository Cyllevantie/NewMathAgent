import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, PathPatch, Rectangle
from matplotlib.path import Path as MplPath
from matplotlib.transforms import Affine2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hx: str) -> np.ndarray:
    hx = hx.lstrip("#")
    return np.array([int(hx[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _tint(hx: str, frac_white: float) -> tuple:
    rgb = _hex_to_rgb(hx)
    mixed = rgb * (1.0 - frac_white) + frac_white
    return tuple(np.clip(mixed, 0.0, 1.0))


def _resolve_colors():
    """Return ridge colors (3x4 bottom-to-top), cluster swatch colors (3), and bead color."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact colors sampled from reference lib1_12842_p04.png (col 0..2, t=2,4,6,10)
    default_ridges = [
        ["#FAF077", "#D3E074", "#AED582", "#90CD92"],  # 单载 (80S)
        ["#79C59F", "#74B2A7", "#70A0AA", "#7090A9"],  # 低载 (LMW)
        ["#6F7CA6", "#736AA1", "#735C90", "#6C4D77"],  # 高载 (HMW)
    ]
    default_swatches = ["#F4F6F3", "#F5999A", "#3C81BA"]
    default_bead = "#E4C199"

    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        ridges = []
        for ci in range(3):
            base = pal[ci]
            # Smooth lightness gradient across the 4 time layers
            ridges.append([_tint(base, w) for w in (0.42, 0.28, 0.14, 0.0)])
        swatches = [pal[3 % len(pal)], pal[4 % len(pal)], pal[5 % len(pal)]]
        bead = pal[1]
        return ridges, swatches, bead

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        ridges = []
        for ci in range(3):
            col_c = []
            for ti in range(4):
                v = 0.08 + 0.84 * (ci * 4 + ti) / 11.0
                col_c.append(cm(v))
            ridges.append(col_c)
        swatches = [cm(0.15), cm(0.50), cm(0.85)]
        bead = cm(0.75)
        return ridges, swatches, bead

    return default_ridges, default_swatches, default_bead


def _gmm_curve(x: np.ndarray, comps: list, target_peak: float = 1.0) -> np.ndarray:
    """Evaluate a deterministic Gaussian mixture curve scaled to target_peak."""
    y = np.zeros_like(x, dtype=float)
    for mu, sigma, weight in comps:
        y += weight * np.exp(-0.5 * ((x - mu) / sigma) ** 2) / (sigma * np.sqrt(2.0 * np.pi))
    m = y.max()
    if m > 0:
        y = y * (target_peak / m)
    return y


def _build_distributions():
    """Return nested dict [cluster_idx][col_idx][time_idx] -> (xmin, xmax, comps, peak_h)."""
    # Time index order: 0->t=2 (bottom), 1->t=4, 2->t=6, 3->t=10 (top)
    data = {
        # Cluster 3 (n = 2,232): tight centered unimodal in cols 0-1, broader bimodal in col 2
        0: {
            0: [  # 单载
                (-2.1, 2.3, [(0.00, 0.34, 0.88), (-0.45, 0.35, 0.12), (0.45, 0.38, 0.12)], 1.00),
                (-2.1, 2.3, [(0.05, 0.32, 0.80), (0.42, 0.32, 0.22), (-0.38, 0.30, 0.10)], 1.00),
                (-2.1, 2.3, [(-0.08, 0.30, 0.88), (0.35, 0.32, 0.18), (-0.48, 0.30, 0.08)], 1.02),
                (-2.1, 2.4, [(0.20, 0.36, 0.85), (-0.30, 0.34, 0.18), (0.65, 0.32, 0.15)], 0.96),
            ],
            1: [  # 低载
                (-2.2, 2.4, [(0.22, 0.34, 0.80), (0.58, 0.34, 0.24), (-0.25, 0.32, 0.12)], 0.96),
                (-2.2, 2.4, [(0.12, 0.30, 0.72), (0.52, 0.38, 0.36), (-0.28, 0.30, 0.10)], 1.02),
                (-2.2, 2.4, [(-0.04, 0.28, 0.86), (-0.42, 0.30, 0.16), (0.34, 0.30, 0.16)], 1.05),
                (-2.5, 2.6, [(0.45, 0.42, 0.65), (0.85, 0.38, 0.32), (-0.45, 0.48, 0.34), (-1.20, 0.38, 0.12)], 0.68),
            ],
            2: [  # 高载
                (-2.6, 2.7, [(-0.48, 0.38, 0.52), (0.58, 0.42, 0.56), (0.04, 0.22, 0.14)], 0.50),
                (-2.6, 2.7, [(-0.34, 0.36, 0.42), (0.48, 0.33, 0.68), (-0.82, 0.28, 0.14)], 0.68),
                (-2.6, 2.7, [(0.38, 0.30, 0.72), (-0.34, 0.34, 0.44), (-0.86, 0.26, 0.12)], 0.84),
                (-3.0, 3.0, [(-1.55, 0.38, 0.34), (-0.65, 0.38, 0.22), (0.20, 0.46, 0.46), (0.95, 0.36, 0.26)], 0.48),
            ],
        },
        # Cluster 6 (n = 659): strong positive shift, dip at t=6, surge at t=10
        1: {
            0: [  # 单载
                (0.4, 5.7, [(2.82, 0.36, 0.90), (2.40, 0.32, 0.18), (3.25, 0.30, 0.10)], 1.00),
                (0.4, 5.7, [(2.68, 0.36, 0.88), (2.30, 0.30, 0.18), (3.12, 0.32, 0.15)], 1.00),
                (0.3, 5.7, [(1.12, 0.34, 0.82), (1.62, 0.38, 0.32), (0.78, 0.26, 0.16)], 0.96),
                (0.4, 5.7, [(2.38, 0.38, 0.84), (2.82, 0.34, 0.30), (1.95, 0.30, 0.14)], 1.00),
            ],
            1: [  # 低载
                (0.3, 5.7, [(2.55, 0.34, 0.90), (2.22, 0.28, 0.14), (2.92, 0.30, 0.12)], 1.02),
                (0.3, 5.7, [(3.20, 0.38, 0.82), (3.62, 0.34, 0.26), (2.78, 0.32, 0.14)], 0.96),
                (0.3, 5.7, [(1.92, 0.32, 0.82), (2.38, 0.34, 0.32), (2.75, 0.28, 0.10)], 0.98),
                (0.3, 5.7, [(3.42, 0.40, 0.86), (3.85, 0.34, 0.24), (2.98, 0.32, 0.14)], 1.00),
            ],
            2: [  # 高载
                (0.2, 5.7, [(3.05, 0.36, 0.85), (2.60, 0.32, 0.22), (2.15, 0.28, 0.08), (3.45, 0.30, 0.12)], 1.00),
                (0.2, 5.7, [(3.35, 0.34, 0.88), (3.72, 0.30, 0.18), (2.95, 0.30, 0.14)], 1.02),
                (0.2, 5.7, [(2.05, 0.30, 0.86), (2.48, 0.30, 0.26), (2.88, 0.28, 0.08)], 1.04),
                (0.2, 5.7, [(3.95, 0.32, 0.72), (4.42, 0.34, 0.56), (3.55, 0.28, 0.16)], 0.96),
            ],
        },
        # Cluster 8 (n = 51): slightly bumpy multimodal, divergent col 0 (+) vs col 2 (-)
        2: {
            0: [  # 单载
                (-0.1, 3.6, [(0.48, 0.28, 0.72), (0.85, 0.28, 0.34), (1.35, 0.22, 0.14), (2.05, 0.20, 0.06)], 1.00),
                (-3.4, 3.6, [(0.92, 0.32, 0.78), (1.35, 0.30, 0.28), (2.02, 0.20, 0.08), (3.12, 0.18, 0.05)], 0.96),
                (-3.5, 3.5, [(0.86, 0.30, 0.78), (0.42, 0.26, 0.26), (1.28, 0.24, 0.16), (2.10, 0.18, 0.08)], 0.96),
                (-3.5, 3.5, [(1.14, 0.28, 0.78), (1.58, 0.26, 0.28), (0.78, 0.24, 0.16), (2.68, 0.18, 0.06)], 1.02),
            ],
            1: [  # 低载
                (-3.5, 3.4, [(-0.68, 0.38, 0.62), (-0.15, 0.32, 0.44), (-1.22, 0.28, 0.24), (-2.05, 0.24, 0.08)], 0.68),
                (-3.5, 3.4, [(0.08, 0.26, 0.78), (-0.38, 0.26, 0.28), (-0.80, 0.22, 0.10), (0.48, 0.24, 0.14)], 1.02),
                (-3.5, 3.4, [(-0.18, 0.26, 0.80), (-0.65, 0.24, 0.20), (0.28, 0.24, 0.18), (-1.10, 0.22, 0.06)], 1.02),
                (-3.5, 3.4, [(0.08, 0.28, 0.64), (0.58, 0.28, 0.48), (-0.42, 0.24, 0.12), (-0.88, 0.20, 0.06)], 0.90),
            ],
            2: [  # 高载
                (-3.6, 3.4, [(-1.32, 0.30, 0.74), (-1.78, 0.26, 0.34), (-2.22, 0.22, 0.10), (-0.85, 0.24, 0.14)], 0.92),
                (-3.6, 3.4, [(-1.30, 0.28, 0.78), (-1.72, 0.26, 0.26), (-2.12, 0.22, 0.08), (-0.90, 0.22, 0.14)], 0.96),
                (-3.6, 3.4, [(-1.50, 0.26, 0.80), (-1.92, 0.24, 0.18), (-2.42, 0.22, 0.12), (-0.85, 0.22, 0.10)], 1.00),
                (-3.6, 3.4, [(-1.18, 0.26, 0.68), (-1.98, 0.26, 0.30), (-0.75, 0.24, 0.16), (-0.28, 0.20, 0.09)], 0.96),
            ],
        },
    }
    return data


def _draw_node_icon(ax, n_nodes: int, tilt_deg: float, bead_color):
    """Draw abstract single-/low-/high-load schematic bar with circular two-lobe nodes."""
    ax.set_xlim(-1.02, 1.02)
    ax.set_ylim(-0.34, 0.46)
    ax.set_aspect("equal")
    ax.axis("off")

    trans = Affine2D().rotate_deg(tilt_deg) + ax.transData

    # Thin central axis line extending beyond the bar
    ax.plot([-0.86, 0.86], [0.0, 0.0], color="#1F1F1F", lw=1.05, solid_capstyle="round",
            transform=trans, zorder=1)
    # Thick dark bar body
    bar_w = 1.24
    bar_h = 0.25
    bar = FancyBboxPatch(
        (-bar_w / 2.0, -bar_h / 2.0), bar_w, bar_h,
        boxstyle="round,pad=0.0,rounding_size=0.018",
        facecolor="#161616", edgecolor="#161616", lw=0.4,
        transform=trans, zorder=2,
    )
    ax.add_patch(bar)

    if n_nodes == 1:
        xs = [0.03]
        r_bot, r_top = 0.145, 0.112
        tail_lens = [0.11]
    elif n_nodes == 2:
        xs = [-0.27, 0.27]
        r_bot, r_top = 0.140, 0.106
        tail_lens = [0.10, 0.16]
    else:
        xs = np.linspace(-0.50, 0.50, 5)
        r_bot, r_top = 0.122, 0.094
        tail_lens = [0.08, 0.12, 0.16, 0.20, 0.24]

    for x0, tlen in zip(xs, tail_lens):
        # Lower lobe
        c_bot = Circle((x0, -0.028), r_bot, facecolor=bead_color, edgecolor="#3B2E22",
                       lw=0.48, transform=trans, zorder=3)
        # Upper lobe (slightly shifted for classic two-part silhouette)
        c_top = Circle((x0 + r_bot * 0.12, r_bot * 0.54), r_top, facecolor=bead_color,
                       edgecolor="#3B2E22", lw=0.44, transform=trans, zorder=4)
        ax.add_patch(c_bot)
        ax.add_patch(c_top)
        # Subtle inner arc seam
        arc_x = np.linspace(x0 - r_top * 0.55, x0 + r_top * 0.65, 16)
        arc_y = r_bot * 0.06 - 0.028 * np.sin(np.linspace(0, np.pi, 16))
        ax.plot(arc_x, arc_y, color="#5E4632", lw=0.58, transform=trans, zorder=5)
        # Tiny squiggly signal tail rising from upper lobe
        ty0 = r_bot * 0.54 + r_top * 0.85
        verts = [
            (x0 + r_top * 0.22, ty0),
            (x0 + r_top * 0.22 + 0.065, ty0 + tlen * 0.35),
            (x0 + r_top * 0.22 - 0.055, ty0 + tlen * 0.72),
            (x0 + r_top * 0.22 + 0.042, ty0 + tlen * 1.05),
        ]
        codes = [MplPath.MOVETO, MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4]
        ax.add_patch(PathPatch(MplPath(verts, codes), fill=False, edgecolor="#1F1F1F",
                               lw=0.82, capstyle="round", transform=trans, zorder=5))


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    ridges_colors, swatches, bead_color = _resolve_colors()
    dist_data = _build_distributions()

    # Exact aspect ratio of reference (1820 x 1228 -> ar = 1.482)
    fig = plt.figure(figsize=(7.583, 5.117), facecolor="#FFFFFF")

    # Invisible full-bleed anchor so bbox_inches="tight" preserves the exact 1.482 aspect ratio
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0)

    # Panel label top-left
    fig.text(0.038, 0.916, "E", fontsize=17.5, fontweight="bold", color="#1A1A1A",
             ha="left", va="center")

    col_titles = ["单载", "低载", "高载"]
    col_n_nodes = [1, 2, 5]
    col_tilts = [-3.0, 1.8, -0.5]
    # Axes geometry calibrated to reference x=0 reference lines (0.2940, 0.5302, 0.7670)
    xlim = (-4.6, 6.6)
    ax_w = 0.214
    x0_frac = (0.0 - xlim[0]) / (xlim[1] - xlim[0])
    col_lefts = [0.2940 - x0_frac * ax_w, 0.5302 - x0_frac * ax_w, 0.7670 - x0_frac * ax_w]

    # Row baselines (bottom of t=2, step between times = 0.0508)
    row_base_y = [0.598, 0.383, 0.168]  # Cluster 3, 6, 8
    t_step = 0.0508
    ax_h = 4.25 * t_step  # covers t=2,4,6,10 plus peak height cleanly
    time_labels = ["2", "4", "6", "10"]

    cluster_meta = [
        ("簇群 3", "(n = 2,232)", swatches[0]),
        ("簇群 6", "(n = 659)", swatches[1]),
        ("簇群 8", "(n = 51)", swatches[2]),
    ]

    # Top column headers + abstract schematic icons
    for ci in range(3):
        cx = col_lefts[ci] + ax_w * 0.5
        fig.text(cx, 0.888, col_titles[ci], fontsize=13.5, color="#1A1A1A",
                 ha="center", va="center")
        icon_ax = fig.add_axes([col_lefts[ci] + 0.022, 0.798, ax_w - 0.044, 0.072], facecolor="none")
        _draw_node_icon(icon_ax, col_n_nodes[ci], col_tilts[ci], bead_color)

    # Left cluster swatch + label
    for ri, (cname, ntext, scol) in enumerate(cluster_meta):
        mid_y = row_base_y[ri] + 2.02 * t_step
        sw_size_w = 0.026
        sw_size_h = sw_size_w * (7.583 / 5.117)
        sw_ax = fig.add_axes([0.111, mid_y + 0.036, sw_size_w, sw_size_h], frameon=False)
        sw_ax.set_xlim(0, 1)
        sw_ax.set_ylim(0, 1)
        sw_ax.set_xticks([])
        sw_ax.set_yticks([])
        sw_ax.add_patch(Rectangle((0.02, 0.02), 0.96, 0.96, facecolor=scol,
                                  edgecolor="#222222", lw=0.85))
        fig.text(0.124, mid_y + 0.004, cname, fontsize=11.5, color="#1A1A1A",
                 ha="center", va="center")
        fig.text(0.124, mid_y - 0.038, ntext, fontsize=10.5, color="#262626",
                 ha="center", va="center")

    # Main 3x3 ridgeline panels
    x_grid = np.linspace(xlim[0], xlim[1], 600)
    scale_h = 0.98  # ridge height in time-step units

    for ri in range(3):
        for ci in range(3):
            ax = fig.add_axes([col_lefts[ci], row_base_y[ri] - 0.012, ax_w, ax_h],
                              facecolor="none")
            ax.set_xlim(*xlim)
            ax.set_ylim(-0.24, 4.08)

            # Vertical faint gridlines at ticks
            for gx in [-4, -2, 0, 2, 4, 6]:
                ax.axvline(gx, color="#E7E7E7", lw=0.85, zorder=0)
            # Horizontal faint gridlines at the 4 time baselines
            for ti in range(4):
                ax.axhline(ti, color="#E7E7E7", lw=0.85, zorder=0)

            # Draw 4 time ridges (front-most t=2 gets highest zorder among ridges)
            for ti in range(4):
                xmin, xmax, comps, peak_h = dist_data[ri][ci][ti]
                mask = (x_grid >= xmin) & (x_grid <= xmax)
                xd = x_grid[mask]
                yd = _gmm_curve(xd, comps, target_peak=peak_h * scale_h)
                # Ensure flat endpoints cleanly touch baseline
                yd[0] = 0.0
                yd[-1] = 0.0
                y_base = float(ti)
                z = 10 - ti * 2
                color = ridges_colors[ci][ti]

                ax.fill_between(xd, y_base, y_base + yd, color=color,
                                alpha=0.92, lw=0, zorder=z)
                ax.plot(xd, y_base + yd, color="#252525", lw=0.68,
                        solid_joinstyle="round", zorder=z + 0.5)

            # Bold x = 0 reference line drawn clearly across all ridges
            ax.axvline(0.0, color="#1F1F1F", lw=1.45, zorder=15)

            # Hide spines and y-ticks
            for sp in ax.spines.values():
                sp.set_visible(False)
            ax.set_yticks([])
            ax.tick_params(axis="x", length=0, pad=2)

            if ri == 2:
                ax.set_xticks([-4, -2, 0, 2, 4, 6])
                ax.set_xticklabels(["−4", "−2", "0", "2", "4", "6"],
                                   fontsize=10.8, color="#1A1A1A")
            else:
                ax.set_xticks([])

    # Right-side time labels strictly aligned to exact panel baselines
    ylim = (-0.24, 4.08)
    for ri in range(3):
        ay0 = row_base_y[ri] - 0.012
        for ti, tlab in enumerate(time_labels):
            ty = ay0 + (ti - ylim[0]) / (ylim[1] - ylim[0]) * ax_h
            fig.text(0.903, ty, tlab, fontsize=11.0, color="#1A1A1A",
                     ha="left", va="center")

    # Right vertical axis title
    fig.text(0.955, 0.456, "时间 (h)", fontsize=13.5, color="#1A1A1A",
             ha="center", va="center", rotation=-90)

    # Bottom shared x-axis title
    fig.text(col_lefts[1] + ax_w * 0.5, 0.088, r"相对响应得分 $\log_2(\mathrm{RS})$",
             fontsize=13.2, color="#1A1A1A", ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
