import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.tri as mtri
import numpy as np
from matplotlib.patches import Polygon
from scipy.spatial import Delaunay

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_colormap():
    """Return default Nat Energy red->orange->yellow->green colormap or env override."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        return plt.get_cmap(cmap_env)
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return mcolors.LinearSegmentedColormap.from_list("nma_pal_cmap", pal[: min(6, len(pal))])

    stops = [
        (0.00, "#F52424"),
        (0.14, "#F65836"),
        (0.28, "#F5862A"),
        (0.42, "#F0A828"),
        (0.56, "#E3CC32"),
        (0.68, "#B4BE32"),
        (0.82, "#6D9332"),
        (1.00, "#245226"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("nat_energy_jcrit", stops, N=512)


def _get_highlight_color():
    """Return default vivid red highlight color or palette accent on theme override."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 1:
            return pal[0]
    return "#DF0000"


def _build_field_mesh():
    """Construct the exact (H, S) parameter domain triangulation and critical current density field."""
    # Exact outer polygon boundary in (H [um], S [um])
    boundary = np.array([
        [5.0, 35.0],
        [15.0, 38.0],
        [25.0, 48.0],
        [75.0, 150.0],
        [150.0, 900.0],
        [5.0, 150.0],
    ], dtype=float)

    # Clean, well-spaced triangulation nodes (eliminating sliver facets while keeping exact ridge)
    ctrl_pts = np.array([
        # Outer boundary & edges
        [5.0, 35.0, 4.92],
        [5.0, 100.0, 4.05],
        [5.0, 150.0, 3.16],
        [16.0, 38.0, 4.36],
        [26.0, 50.0, 3.55],
        [45.0, 88.0, 2.98],
        [75.0, 150.0, 2.38],
        # Top-left diagonal (5,150) -> (150,900)
        [32.0, 290.0, 2.82],
        [68.0, 476.0, 2.32],
        [108.0, 683.0, 1.72],
        [150.0, 900.0, 1.05],
        # Bottom-right diagonal (75,150) -> (150,900)
        [100.0, 400.0, 1.94],
        [125.0, 650.0, 1.48],
        # Clean ridge inside overlapping region running (5,35) -> (26,145)
        [15.0, 90.0, 4.62],
        [26.0, 145.0, 4.46],
        [21.0, 185.0, 3.35],
        [36.0, 150.0, 3.40],
        [54.0, 150.0, 2.75],
        [36.0, 210.0, 3.00],
        [58.0, 275.0, 2.58],
    ], dtype=float)

    xy = ctrl_pts[:, :2]
    z = ctrl_pts[:, 2]

    delaunay = Delaunay(xy)
    from matplotlib.path import Path as MplPath
    from scipy.ndimage import gaussian_filter

    poly_path = MplPath(boundary)
    tri_idx = delaunay.simplices
    centroids = xy[tri_idx].mean(axis=1)
    inside = poly_path.contains_points(centroids, radius=1e-6)
    tri_filtered = mtri.Triangulation(xy[:, 0], xy[:, 1], tri_idx[inside])

    # Interpolate onto a high-res normalized grid and apply gentle isotropic Gaussian smoothing
    # (normalized to grid coords) to remove triangular crease spokes while preserving exact ridge
    n_grid = 560
    h_grid = np.linspace(5.0, 150.0, n_grid)
    s_grid = np.linspace(35.0, 900.0, n_grid)
    HH, SS = np.meshgrid(h_grid, s_grid)
    interp = mtri.LinearTriInterpolator(tri_filtered, z)
    ZZ = np.array(interp(HH, SS).filled(np.nan), dtype=float)

    # Normalized convolution Gaussian smoothing inside the polygon mask only
    valid = np.isfinite(ZZ).astype(float)
    z0 = np.where(valid > 0.5, ZZ, 0.0)
    num = gaussian_filter(z0, sigma=11.0, mode="nearest")
    den = gaussian_filter(valid, sigma=11.0, mode="nearest")
    ZZ_smooth = np.where(valid > 0.5, num / np.maximum(den, 1e-8), np.nan)
    return HH, SS, ZZ_smooth, boundary, tri_filtered, z


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00363.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_colormap()
    accent = _get_highlight_color()

    # Exact figure proportions matching reference 915 x 663 (ar = 1.3801)
    # Main axes is strictly square (469 x 469 px in reference)
    fig = plt.figure(figsize=(9.15, 6.63), dpi=100, facecolor="#FFFFFF")
    ax = fig.add_axes([0.274, 0.200, 0.513, 0.707])
    cax = fig.add_axes([0.810, 0.200, 0.022, 0.707])

    HH, SS, ZZ, boundary, tri, z = _build_field_mesh()

    # Draw smooth high-res field clipped cleanly to the exact outer polygon
    norm = mcolors.Normalize(vmin=0.0, vmax=5.0)
    clip_poly = Polygon(boundary, closed=True, transform=ax.transData, facecolor="none", edgecolor="none")
    ax.add_patch(clip_poly)
    pm = ax.pcolormesh(HH, SS, ZZ, shading="gouraud", cmap=cmap, norm=norm, rasterized=False, zorder=1)
    pm.set_clip_path(clip_poly)

    # Overlapping region dashed polygon (exact visual trace in (H, S) data coords)
    overlap_pts = np.array([
        [5.0, 36.0],
        [15.0, 40.0],
        [34.5, 96.0],
        [34.5, 282.0],
        [5.0, 148.0],
    ], dtype=float)
    overlap_patch = Polygon(
        overlap_pts,
        closed=True,
        facecolor="none",
        edgecolor=accent,
        linewidth=2.7,
        linestyle=(0, (5.2, 2.8)),
        joinstyle="round",
        zorder=4,
    )
    ax.add_patch(overlap_patch)

    # Axis limits, ticks, spines
    ax.set_xlim(0.0, 150.0)
    ax.set_ylim(0.0, 900.0)
    ax.set_xticks([0, 30, 60, 90, 120, 150])
    ax.set_yticks([0, 150, 300, 450, 600, 750, 900])
    ax.tick_params(axis="both", which="major", direction="out", length=5.0, width=1.0, labelsize=14.5, pad=6, color="#1A1A1A")

    for spine in ax.spines.values():
        spine.set_color("#1A1A1A")
        spine.set_linewidth(1.0)

    # Chinese labels (despecialized / electrochemistry standard)
    ax.set_xlabel("峰高 ($H$) (μm)", fontsize=16.5, labelpad=10, color="#111111")
    ax.set_ylabel("峰间距 ($S$) (μm)", fontsize=16.5, labelpad=12, color="#111111")

    # Colorbar with smooth vertical gradient and right-side rotated label close to ticks
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.set_ticks([0, 1, 2, 3, 4, 5])
    cb.ax.tick_params(axis="y", which="major", direction="out", length=4.0, width=1.0, labelsize=14.0, pad=5, color="#1A1A1A")
    cb.outline.set_linewidth(1.0)
    cb.outline.set_edgecolor("#1A1A1A")
    cb.set_label("剥离临界电流密度\n(mA cm$^{-2}$)", rotation=270, va="center", labelpad=30, fontsize=15.5, color="#111111")

    # Panel label 'e' aligned tightly to top-left of the plot frame (just left of y=900)
    fig.text(0.180, 0.892, "e", fontsize=22, fontweight="bold", ha="left", va="bottom", color="#000000")

    # Separate text & arrow so text bounding box never intersects tick "0"
    ax.text(
        0.055,
        -0.145,
        "重叠区域",
        transform=ax.transAxes,
        fontsize=16.0,
        color="#111111",
        ha="right",
        va="center",
        clip_on=False,
        zorder=5,
    )
    ax.annotate(
        "",
        xy=(15.5, 42.0),
        xycoords="data",
        xytext=(0.052, -0.105),
        textcoords="axes fraction",
        annotation_clip=False,
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.55,head_width=0.28",
            color=accent,
            lw=2.1,
            shrinkA=2,
            shrinkB=2,
        ),
        zorder=5,
    )

    # Save preserving aspect ratio and standard tight border contract
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
