# -*- coding: utf-8 -*-
"""1:1 replication of d00432: t-SNE cluster embedding and spatial domain segmentation map."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Exact palette sampled from the reference figure (tab10 clusters 1-8)
DEFAULT_CLUSTER_COLORS = [
    "#1F78B4",  # 1
    "#FE7F0E",  # 2
    "#2BA02D",  # 3
    "#D52728",  # 4
    "#9467BC",  # 5
    "#8C564A",  # 6
    "#E377C2",  # 7
    "#7F7F7F",  # 8
]


def _resolve_colors() -> list[str]:
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 8:
            return pal[:8]
        # Pad if a shorter custom palette is supplied
        out = []
        for i in range(8):
            out.append(pal[i % len(pal)])
        return out
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [mcolors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, 8)]
    return list(DEFAULT_CLUSTER_COLORS)


def _generate_tsne_data(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate synthetic 2D t-SNE coordinates matching the two-lobe manifold geometry."""
    specs = [
        # (cluster_id, n_pts, cx, cy, sx, sy, angle_deg)
        # Upper-right lobe: 2 (orange) dome over 5 (purple), 6 (brown), 4 (red), 8 (gray)
        (2, 210, 0.69, 0.80, 0.115, 0.088, -12),
        (2, 45, 0.56, 0.77, 0.045, 0.055, 18),
        (2, 25, 0.86, 0.73, 0.045, 0.032, -25),
        (5, 95, 0.70, 0.58, 0.090, 0.068, -15),
        (5, 22, 0.55, 0.57, 0.045, 0.055, 10),
        (6, 90, 0.60, 0.42, 0.125, 0.036, 8),
        (6, 18, 0.46, 0.41, 0.045, 0.032, 22),
        (4, 65, 0.83, 0.44, 0.068, 0.055, -20),
        (4, 15, 0.86, 0.34, 0.035, 0.025, 15),
        (8, 22, 0.89, 0.31, 0.045, 0.022, -18),
        # Lower-left lobe: 7 (pink) over 1 (blue), tapering to 3 (green) tail
        (7, 195, 0.27, 0.32, 0.115, 0.058, 10),
        (7, 55, 0.13, 0.28, 0.055, 0.048, -10),
        (7, 24, 0.42, 0.36, 0.042, 0.045, 35),
        (1, 155, 0.25, 0.16, 0.105, 0.048, -18),
        (1, 40, 0.13, 0.21, 0.048, 0.030, -25),
        (1, 22, 0.42, 0.09, 0.042, 0.022, -18),
        (3, 42, 0.58, 0.052, 0.030, 0.016, -10),
        # Sparse bridge between lobes
        (2, 12, 0.48, 0.56, 0.045, 0.075, 10),
        (5, 10, 0.49, 0.48, 0.045, 0.060, 5),
        (7, 10, 0.41, 0.47, 0.035, 0.045, 15),
    ]

    xs, ys, cs = [], [], []
    for cid, n, cx, cy, sx, sy, ang in specs:
        th = np.deg2rad(ang)
        pts = rng.normal(size=(n, 2))
        px = pts[:, 0] * sx
        py = pts[:, 1] * sy
        rx = cx + px * np.cos(th) - py * np.sin(th)
        ry = cy + px * np.sin(th) + py * np.cos(th)
        xs.append(rx)
        ys.append(ry)
        cs.append(np.full(n, cid, dtype=int))

    x_all = np.concatenate(xs)
    y_all = np.concatenate(ys)
    c_all = np.concatenate(cs)

    # Shuffle draw order so overlapping boundary clusters intermix naturally
    order = rng.permutation(len(x_all))
    return x_all[order], y_all[order], c_all[order]


def _generate_spatial_map(
    rng: np.random.Generator, width: int = 720, height: int = 475
) -> np.ndarray:
    """Procedurally generate an organic rounded cluster segmentation map (0=void, 1..8=clusters)."""
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float64)
    nx = xx / (width - 1.0)
    ny = 1.0 - yy / (height - 1.0)  # ny=0 bottom, ny=1 top

    # Fine multi-scale domain warping so packed Voronoi units stay lumpy & scalloped
    wx1 = gaussian_filter(rng.standard_normal((height, width)), sigma=16.0)
    wy1 = gaussian_filter(rng.standard_normal((height, width)), sigma=16.0)
    wx2 = gaussian_filter(rng.standard_normal((height, width)), sigma=6.5)
    wy2 = gaussian_filter(rng.standard_normal((height, width)), sigma=6.5)
    wx = wx1 / (wx1.std() + 1e-8) * 0.014 + wx2 / (wx2.std() + 1e-8) * 0.0085
    wy = wy1 / (wy1.std() + 1e-8) * 0.014 + wy2 / (wy2.std() + 1e-8) * 0.0085
    ux = nx + wx
    uy = ny + wy

    # Macro domain probability potentials (0=black void, 1..8=clusters)
    # List of (label, cx, cy, sx, sy, weight)
    domains = [
        # Cluster 1 (blue): upper-left main zone + lower-left fingers
        (1, 0.18, 0.82, 0.22, 0.22, 2.35),
        (1, 0.37, 0.85, 0.13, 0.17, 1.95),
        (1, 0.36, 0.61, 0.13, 0.14, 1.85),
        (1, 0.20, 0.56, 0.11, 0.11, 1.45),
        (1, 0.10, 0.20, 0.095, 0.12, 1.50),
        (1, 0.18, 0.14, 0.065, 0.07, 1.25),
        (1, 0.04, 0.16, 0.055, 0.07, 1.20),
        # Cluster 2 (orange): upper-right large block + lower-right corner
        (2, 0.73, 0.81, 0.23, 0.21, 2.45),
        (2, 0.89, 0.72, 0.15, 0.19, 2.15),
        (2, 0.61, 0.66, 0.12, 0.13, 1.95),
        (2, 0.93, 0.55, 0.10, 0.11, 1.75),
        (2, 0.94, 0.29, 0.085, 0.12, 1.90),
        (2, 0.96, 0.18, 0.055, 0.075, 1.35),
        # Cluster 3 (green): top-edge accent + bottom-right inner arch
        (3, 0.29, 0.96, 0.046, 0.052, 2.00),
        (3, 0.27, 0.89, 0.032, 0.040, 1.65),
        (3, 0.63, 0.18, 0.078, 0.068, 2.00),
        (3, 0.57, 0.06, 0.060, 0.062, 1.80),
        (3, 0.69, 0.055, 0.050, 0.055, 1.75),
        (3, 0.75, 0.13, 0.058, 0.060, 1.80),
        # Cluster 4 (red): bottom-right concentric outer arch + mid-right flecks
        (4, 0.59, 0.28, 0.09, 0.080, 1.65),
        (4, 0.53, 0.21, 0.072, 0.070, 1.65),
        (4, 0.85, 0.20, 0.085, 0.11, 1.85),
        (4, 0.79, 0.06, 0.065, 0.058, 1.55),
        (4, 0.91, 0.09, 0.060, 0.078, 1.55),
        (4, 0.71, 0.52, 0.042, 0.040, 1.40),
        (4, 0.44, 0.45, 0.044, 0.032, 1.40),
        (4, 0.74, 0.78, 0.025, 0.025, 1.30),
        # Cluster 5 (purple): upper-blue/orange seam + mid-right islands + orange pockets
        (5, 0.51, 0.91, 0.048, 0.072, 1.70),
        (5, 0.60, 0.87, 0.046, 0.056, 1.75),
        (5, 0.57, 0.73, 0.036, 0.036, 1.50),
        (5, 0.86, 0.62, 0.034, 0.034, 1.45),
        (5, 0.55, 0.40, 0.080, 0.072, 1.85),
        (5, 0.83, 0.40, 0.095, 0.068, 1.90),
        (5, 0.71, 0.43, 0.055, 0.048, 1.45),
        (5, 0.69, 0.57, 0.042, 0.040, 1.38),
        # Cluster 6 (brown): bottom-center bridge + scattered mid flecks
        (6, 0.41, 0.12, 0.098, 0.108, 2.05),
        (6, 0.47, 0.25, 0.070, 0.070, 1.65),
        (6, 0.36, 0.22, 0.062, 0.058, 1.55),
        (6, 0.50, 0.04, 0.054, 0.046, 1.60),
        (6, 0.23, 0.05, 0.042, 0.038, 1.35),
        (6, 0.94, 0.04, 0.046, 0.042, 1.38),
        (6, 0.51, 0.38, 0.036, 0.030, 1.30),
        (6, 0.31, 0.29, 0.032, 0.032, 1.28),
        # Cluster 7 (pink): dominant middle-left and bottom-left lobe
        (7, 0.25, 0.35, 0.16, 0.16, 2.35),
        (7, 0.10, 0.50, 0.11, 0.15, 2.00),
        (7, 0.06, 0.67, 0.075, 0.105, 1.80),
        (7, 0.07, 0.08, 0.085, 0.090, 1.85),
        (7, 0.27, 0.09, 0.090, 0.090, 1.80),
        (7, 0.43, 0.56, 0.080, 0.11, 1.78),
        (7, 0.47, 0.72, 0.048, 0.075, 1.48),
        (7, 0.17, 0.68, 0.034, 0.034, 1.48),
        (7, 0.04, 0.34, 0.060, 0.085, 1.70),
        # Cluster 8 (gray): pockets nested inside bottom-right red/green arch
        (8, 0.68, 0.30, 0.035, 0.078, 1.85),
        (8, 0.85, 0.12, 0.044, 0.052, 1.75),
        (8, 0.75, 0.05, 0.045, 0.048, 1.75),
        (8, 0.63, 0.27, 0.038, 0.038, 1.50),
        (8, 0.53, 0.03, 0.034, 0.036, 1.45),
        # Label 0 (black interstitial voids)
        (0, 0.24, 0.86, 0.062, 0.086, 2.40),
        (0, 0.025, 0.49, 0.030, 0.045, 1.95),
        (0, 0.30, 0.56, 0.036, 0.042, 1.78),
        (0, 0.39, 0.21, 0.028, 0.032, 1.65),
        (0, 0.15, 0.27, 0.030, 0.034, 1.65),
        (0, 0.66, 0.16, 0.038, 0.040, 2.15),
        (0, 0.73, 0.19, 0.036, 0.034, 2.10),
        (0, 0.58, 0.09, 0.028, 0.032, 1.85),
        (0, 0.75, 0.08, 0.030, 0.028, 1.85),
        (0, 0.81, 0.24, 0.024, 0.026, 1.65),
        (0, 0.68, 0.84, 0.016, 0.015, 1.65),
        (0, 0.90, 0.87, 0.015, 0.016, 1.60),
        (0, 0.94, 0.62, 0.016, 0.014, 1.60),
        (0, 0.64, 0.64, 0.015, 0.015, 1.55),
        (0, 0.50, 0.60, 0.018, 0.015, 1.60),
        (0, 0.14, 0.03, 0.024, 0.024, 1.60),
        (0, 0.30, 0.44, 0.028, 0.024, 1.60),
        (0, 0.59, 0.49, 0.024, 0.022, 1.60),
    ]

    scores = np.full((9, height, width), -1.0, dtype=np.float64)
    for lbl, cx, cy, sx, sy, w in domains:
        d2 = ((ux - cx) / sx) ** 2 + ((uy - cy) / sy) ** 2
        val = w * np.exp(-0.5 * d2)
        scores[lbl] = np.maximum(scores[lbl], val)

    # Subtle local perturbation for organic pocket distribution
    for lbl in range(1, 9):
        n_loc = gaussian_filter(rng.standard_normal((height, width)), sigma=6.5)
        scores[lbl] += 0.20 * (n_loc / (n_loc.std() + 1e-8))
    n_void = gaussian_filter(rng.standard_normal((height, width)), sigma=5.0)
    scores[0] += 0.14 * (n_void / (n_void.std() + 1e-8))

    # Dense jittered Voronoi seeds for authentic packed-unit scalloped texture
    gx, gy = np.meshgrid(np.linspace(0.008, 0.992, 52), np.linspace(0.008, 0.992, 34))
    sx_pts = np.clip(gx.ravel() + rng.uniform(-0.0085, 0.0085, gx.size), 0.0, 1.0)
    sy_pts = np.clip(gy.ravel() + rng.uniform(-0.0125, 0.0125, gy.size), 0.0, 1.0)

    # Sample domain score at each seed
    ix = np.clip((sx_pts * (width - 1)).astype(int), 0, width - 1)
    iy = np.clip(((1.0 - sy_pts) * (height - 1)).astype(int), 0, height - 1)
    seed_scores = scores[:, iy, ix]  # (9, N)
    seed_labels = np.argmax(seed_scores, axis=0)

    # Rich local mosaic mixing matching reference tissue/cluster interspersion
    n_seeds = len(seed_labels)
    for idx in rng.choice(n_seeds, size=int(0.115 * n_seeds), replace=False):
        lbl = seed_labels[idx]
        if lbl == 2:
            seed_labels[idx] = rng.choice([5, 4, 0], p=[0.46, 0.22, 0.32])
        elif lbl == 1:
            seed_labels[idx] = rng.choice([7, 0, 3], p=[0.50, 0.44, 0.06])
        elif lbl == 7:
            seed_labels[idx] = rng.choice([1, 6, 0], p=[0.44, 0.28, 0.28])
        elif lbl in (4, 5, 6):
            seed_labels[idx] = rng.choice([4, 5, 6, 8, 0], p=[0.22, 0.24, 0.22, 0.14, 0.18])
        elif lbl == 3:
            seed_labels[idx] = rng.choice([0, 4, 8], p=[0.60, 0.22, 0.18])

    # Query warped pixel coords against dense Voronoi seeds
    aspect = height / float(width)
    tree = cKDTree(np.column_stack([sx_pts, sy_pts * aspect]))
    q_pts = np.column_stack([ux.ravel(), uy.ravel() * aspect])
    _, nearest = tree.query(q_pts, k=1)
    raw_labels = seed_labels[nearest].reshape(height, width)

    # Crisp yet organically rounded scalloped lobes via light Gaussian argmax
    probs = np.zeros((9, height, width), dtype=np.float32)
    for lbl in range(9):
        mask = (raw_labels == lbl).astype(np.float32)
        probs[lbl] = gaussian_filter(mask, sigma=2.15)

    seg = np.argmax(probs, axis=0)
    return seg


def build_figure() -> plt.Figure:
    rng = np.random.default_rng(20260432)
    colors = _resolve_colors()

    # Reference canvas: 1581 x 846 (ar = 1.869); sized so tight bbox matches ~1.869
    fig = plt.figure(figsize=(10.25, 5.75), facecolor="#FFFFFF")

    # Panel label & localized, de-biomed title
    fig.text(
        0.042,
        0.892,
        "D ii",
        fontsize=22,
        fontweight="bold",
        color="#000000",
        va="center",
        ha="left",
    )
    fig.text(
        0.125,
        0.892,
        "按特征指标划分的 t-SNE 簇群",
        fontsize=17.5,
        fontweight="normal",
        color="#111111",
        va="center",
        ha="left",
    )

    # ── Left panel: t-SNE scatter plot (axes-free) ──────────────────────
    ax_tsne = fig.add_axes([0.045, 0.238, 0.242, 0.468], facecolor="none")
    tx, ty, tc = _generate_tsne_data(rng)
    pt_colors = [colors[c - 1] for c in tc]
    ax_tsne.scatter(
        tx,
        ty,
        c=pt_colors,
        s=6.8,
        linewidths=0.0,
        alpha=0.92,
        rasterized=False,
    )
    ax_tsne.set_xlim(0.0, 1.0)
    ax_tsne.set_ylim(0.0, 1.0)
    ax_tsne.axis("off")

    # Compact vertical legend box inside top-left of t-SNE panel
    ax_lleg = fig.add_axes([0.049, 0.594, 0.021, 0.118], facecolor="#ECECEC")
    ax_lleg.set_xlim(0, 1)
    ax_lleg.set_ylim(0, 8)
    ax_lleg.set_xticks([])
    ax_lleg.set_yticks([])
    for sp in ax_lleg.spines.values():
        sp.set_edgecolor("#CCCCCC")
        sp.set_linewidth(0.55)
    for i in range(8):
        y_top = 8 - i
        rect = mpatches.Rectangle(
            (0.11, y_top - 0.78),
            0.40,
            0.56,
            facecolor=colors[i],
            edgecolor="none",
        )
        ax_lleg.add_patch(rect)
        ax_lleg.text(
            0.74,
            y_top - 0.50,
            str(i + 1),
            fontsize=4.8,
            color="#333333",
            ha="center",
            va="center",
        )

    # ── Right panel: spatial cluster segmentation map ───────────────────
    ax_map = fig.add_axes([0.292, 0.052, 0.608, 0.785], facecolor="#000000")
    seg = _generate_spatial_map(rng, width=720, height=475)
    cmap_list = ["#000000"] + colors
    cmap = mcolors.ListedColormap(cmap_list)
    ax_map.imshow(
        seg,
        cmap=cmap,
        vmin=-0.5,
        vmax=8.5,
        interpolation="nearest",
        aspect="auto",
        extent=[0.0, 1.0, 0.0, 1.0],
    )
    ax_map.set_xlim(0.0, 1.0)
    ax_map.set_ylim(0.0, 1.0)
    ax_map.axis("off")

    # Crisp white horizontal scale bar near bottom-left of spatial map
    scale_bar = mpatches.Rectangle(
        (0.033, 0.064),
        0.128,
        0.014,
        facecolor="#FFFFFF",
        edgecolor="none",
        zorder=10,
    )
    ax_map.add_patch(scale_bar)

    # ── Right-edge cluster legend bar (1–8) ─────────────────────────────
    ax_rleg = fig.add_axes([0.900, 0.052, 0.053, 0.785], facecolor="#ECECEC")
    ax_rleg.set_xlim(0, 1)
    ax_rleg.set_ylim(0, 8)
    ax_rleg.set_xticks([])
    ax_rleg.set_yticks([])
    for sp in ax_rleg.spines.values():
        sp.set_edgecolor("#CFCFCF")
        sp.set_linewidth(0.8)
    for i in range(8):
        y_top = 8 - i
        swatch = mpatches.Rectangle(
            (0.08, y_top - 0.76),
            0.52,
            0.52,
            facecolor=colors[i],
            edgecolor="none",
        )
        ax_rleg.add_patch(swatch)
        ax_rleg.text(
            0.79,
            y_top - 0.50,
            str(i + 1),
            fontsize=11.5,
            color="#444444",
            ha="center",
            va="center",
        )

    return fig


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    # Keep outer margins faithful to reference aspect ratio (1.869)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
