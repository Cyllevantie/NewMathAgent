"""
1:1 Replication of d00073 (Nature Materials):
四联能量切片空间光致发光强度热图面板
Supports live NewMathAgent palette / colormap switching via environment variables:
  - NMA_FIG_CMAP / NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS
  - NMA_FIG_OUT_PNG
"""
import os
import sys
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

# --- NewMathAgent plot_utils integration ---
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    get_palette = None
    get_colormap = None

# --- Chinese + STIX mathtext typography contract ---
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_default_cmap():
    """Exact sampled plum-indigo-steel-peach-copper-burgundy colormap from original."""
    stops = [
        (0.00, "#3C1033"),
        (0.14, "#2B2C5F"),
        (0.28, "#356C9A"),
        (0.42, "#89B0C7"),
        (0.51, "#D0D4D4"),
        (0.60, "#E4BEA0"),
        (0.74, "#BA5D2D"),
        (0.87, "#741C18"),
        (1.00, "#3B0A1F"),
    ]
    return LinearSegmentedColormap.from_list("natmat_pl_slice", stops, N=512)


def _resolve_colormap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_cmap:
        if get_colormap is not None:
            try:
                return get_colormap(env_cmap)
            except Exception:
                pass
        try:
            return plt.get_cmap(env_cmap)
        except Exception:
            pass
    if (env_pal or env_custom) and get_palette is not None:
        try:
            pal = get_palette("auto")
            if pal and len(pal) >= 2:
                return LinearSegmentedColormap.from_list("nma_live_pal", list(pal), N=512)
        except Exception:
            pass
    return _build_default_cmap()


def _gaussian_2d(xx, yy, cx, cy, sx, sy, amp, theta=0.0):
    dx = xx - cx
    dy = yy - cy
    ct, st = np.cos(theta), np.sin(theta)
    u = dx * ct + dy * st
    v = -dx * st + dy * ct
    return amp * np.exp(-0.5 * ((u / sx) ** 2 + (v / sy) ** 2))


def _poly_mask(xx, yy, poly):
    """Ray-casting point-in-polygon mask (pure numpy, no extra deps)."""
    inside = np.zeros(xx.shape, dtype=bool)
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]
        x2, y2 = poly[(i + 1) % n]
        cond = ((y1 > yy) != (y2 > yy)) & (
            xx < (x2 - x1) * (yy - y1) / ((y2 - y1) + 1e-12) + x1
        )
        inside ^= cond
    return inside


def _generate_slices(nx=50, ny=64):
    """Synthesize 4 high-fidelity pixelated PL spatial intensity maps."""
    rng = np.random.default_rng(202406)
    xs = np.linspace(0.0, 1.0, nx)
    ys = np.linspace(0.0, 1.0, ny)
    xx, yy = np.meshgrid(xs, ys)

    # Polygonal heterostructure flake boundary (identical across all 4 panels)
    flake_poly = np.array([
        [0.03, 0.97],
        [0.11, 0.97],
        [0.26, 0.91],
        [0.62, 0.72],
        [0.76, 0.59],
        [0.88, 0.23],
        [0.49, 0.03],
    ])
    flake_mask = _poly_mask(xx, yy, flake_poly)

    # Reference pixelated circular contour mask (identical across all 4 panels)
    ref_cx, ref_cy = 0.555, 0.228
    ref_dist = ((xx - ref_cx) / 0.068) ** 2 + ((yy - ref_cy) / 0.056) ** 2
    ref_mask = (ref_dist <= 1.0).astype(bool)

    # Precompute exact orthogonal pixel-edge staircase segments for ref_mask
    x_edges = np.linspace(0.0, 1.0, nx + 1)
    y_edges = np.linspace(0.0, 1.0, ny + 1)
    stair_segs = []
    for iy in range(ny):
        for ix in range(nx):
            if ref_mask[iy, ix]:
                if ix == 0 or not ref_mask[iy, ix - 1]:
                    stair_segs.append(([x_edges[ix], x_edges[ix]], [y_edges[iy], y_edges[iy + 1]]))
                if ix == nx - 1 or not ref_mask[iy, ix + 1]:
                    stair_segs.append(([x_edges[ix + 1], x_edges[ix + 1]], [y_edges[iy], y_edges[iy + 1]]))
                if iy == 0 or not ref_mask[iy - 1, ix]:
                    stair_segs.append(([x_edges[ix], x_edges[ix + 1]], [y_edges[iy], y_edges[iy]]))
                if iy == ny - 1 or not ref_mask[iy + 1, ix]:
                    stair_segs.append(([x_edges[ix], x_edges[ix + 1]], [y_edges[iy + 1], y_edges[iy + 1]]))

    # Slice 1: 1.42 eV — mottled indigo background + blazing hotspot inside reference contour
    s1 = np.full((ny, nx), 0.145)
    # gentle low-frequency spatial mottling matching real microscopy background
    raw_n = rng.normal(0.0, 0.026, size=(ny, nx))
    smooth_n = (
        raw_n
        + np.roll(raw_n, 1, axis=0)
        + np.roll(raw_n, -1, axis=0)
        + np.roll(raw_n, 1, axis=1)
        + np.roll(raw_n, -1, axis=1)
    ) / 5.0
    s1 += 0.65 * raw_n + 0.85 * smooth_n
    s1 += _gaussian_2d(xx, yy, 0.45, 0.45, 0.28, 0.34, 0.042)
    s1 += _gaussian_2d(xx, yy, 0.555, 0.228, 0.043, 0.035, 0.78)
    s1 += _gaussian_2d(xx, yy, 0.548, 0.230, 0.022, 0.019, 0.14)
    s1 = np.clip(s1, 0.0, 1.0)

    # Slice 2: 1.39 eV — dark plum background + 4-5 distinct spots
    s2 = np.full((ny, nx), 0.015) + 0.018 * flake_mask
    s2 += rng.normal(0.0, 0.008, size=(ny, nx))
    s2 += _gaussian_2d(xx, yy, 0.34, 0.73, 0.050, 0.042, 0.18)
    s2 += _gaussian_2d(xx, yy, 0.36, 0.56, 0.052, 0.045, 0.42)
    s2 += _gaussian_2d(xx, yy, 0.42, 0.37, 0.054, 0.045, 0.84)
    s2 += _gaussian_2d(xx, yy, 0.62, 0.39, 0.058, 0.044, 0.25)
    s2 += _gaussian_2d(xx, yy, 0.555, 0.228, 0.048, 0.038, 0.30)
    s2 = np.clip(s2, 0.0, 1.0)

    # Slice 3: 1.34 eV — crisp dark background + multi-peak migration
    s3 = np.full((ny, nx), 0.010) + 0.014 * flake_mask
    s3 += rng.normal(0.0, 0.006, size=(ny, nx))
    s3 += _gaussian_2d(xx, yy, 0.38, 0.73, 0.055, 0.036, 0.62)
    s3 += _gaussian_2d(xx, yy, 0.39, 0.58, 0.050, 0.040, 0.54)
    s3 += _gaussian_2d(xx, yy, 0.45, 0.44, 0.072, 0.046, 0.20, theta=-0.4)
    s3 += _gaussian_2d(xx, yy, 0.68, 0.45, 0.068, 0.044, 0.26, theta=0.2)
    s3 += _gaussian_2d(xx, yy, 0.69, 0.30, 0.052, 0.042, 0.21)
    s3 += _gaussian_2d(xx, yy, 0.525, 0.21, 0.070, 0.044, 0.86, theta=0.12)
    s3 += _gaussian_2d(xx, yy, 0.555, 0.228, 0.034, 0.026, 0.12)
    s3 = np.clip(s3, 0.0, 1.0)

    # Slice 4: 1.30 eV — dark background + edge peak + top peak
    s4 = np.full((ny, nx), 0.009) + 0.012 * flake_mask
    s4 += rng.normal(0.0, 0.006, size=(ny, nx))
    s4 += _gaussian_2d(xx, yy, 0.36, 0.73, 0.060, 0.036, 0.89)
    s4 += _gaussian_2d(xx, yy, 0.52, 0.61, 0.088, 0.044, 0.23, theta=-0.35)
    s4 += _gaussian_2d(xx, yy, 0.63, 0.49, 0.068, 0.036, 0.24)
    s4 += _gaussian_2d(xx, yy, 0.76, 0.47, 0.064, 0.038, 0.74, theta=-0.2)
    s4 += _gaussian_2d(xx, yy, 0.76, 0.27, 0.054, 0.044, 0.22)
    s4 += _gaussian_2d(xx, yy, 0.58, 0.20, 0.054, 0.046, 0.54)
    s4 += _gaussian_2d(xx, yy, 0.56, 0.065, 0.052, 0.040, 0.25)
    s4 = np.clip(s4, 0.0, 1.0)

    # Closed polygon for crisp plotting
    closed_poly = np.vstack([flake_poly, flake_poly[0]])
    return [s1, s2, s3, s4], closed_poly, stair_segs


def main():
    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00073_out.png"
    )

    cmap = _resolve_colormap()
    slices, flake_poly, stair_segs = _generate_slices(nx=50, ny=64)
    energies = ["1.42", "1.39", "1.34", "1.30"]

    # Exact aspect ratio matching original 1600 x 715 (ar = 2.238)
    fig = plt.figure(figsize=(10.0, 4.468), facecolor="#FFFFFF")

    # Precise manual panel geometry matching original margins & thin white inter-panel gaps
    panel_y0 = 0.215
    panel_h = 0.675
    left_m = 0.042
    total_w = 0.822
    gap = 0.0022
    panel_w = (total_w - 3 * gap) / 4.0

    im = None
    axes_list = []
    for i, (data, eng) in enumerate(zip(slices, energies)):
        x0 = left_m + i * (panel_w + gap)
        ax = fig.add_axes([x0, panel_y0, panel_w, panel_h])
        axes_list.append(ax)

        im = ax.imshow(
            data,
            origin="lower",
            extent=[0.0, 1.0, 0.0, 1.0],
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            interpolation="nearest",
            aspect="auto",
        )

        # White dashed polygonal flake outline
        ax.plot(
            flake_poly[:, 0],
            flake_poly[:, 1],
            color="#FFFFFF",
            linestyle=(0, (5.5, 4.0)),
            linewidth=1.65,
            solid_capstyle="butt",
        )

        # Crisp orthogonal pixel-edge staircase white outline (authentic microscopy contour)
        for sx, sy in stair_segs:
            ax.plot(sx, sy, color="#FFFFFF", linewidth=1.35, solid_capstyle="projecting")

        # Frameless clean panel spines & no ticks
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])

    # Shared horizontal energy axis line with right-pointing arrowhead below panels
    ax_bar = fig.add_axes([left_m, 0.03, total_w + 0.02, 0.165], facecolor="none")
    ax_bar.set_xlim(left_m, left_m + total_w + 0.02)
    ax_bar.set_ylim(0.0, 1.0)
    ax_bar.axis("off")

    arrow_y = 0.80
    ax_bar.annotate(
        "",
        xy=(left_m + total_w + 0.002, arrow_y),
        xytext=(left_m, arrow_y),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.22", color="#111111", lw=1.25),
    )

    for i, eng in enumerate(energies):
        cx = left_m + i * (panel_w + gap) + panel_w / 2.0
        ax_bar.plot([cx, cx], [arrow_y - 0.10, arrow_y + 0.10], color="#111111", lw=1.25)
        ax_bar.text(
            cx,
            0.52,
            eng,
            ha="center",
            va="top",
            fontsize=11.0,
            color="#111111",
        )

    ax_bar.text(
        left_m + 0.011,
        0.52,
        r"$E_{\mathrm{IX}}$:",
        ha="center",
        va="top",
        fontsize=11.5,
        color="#111111",
    )
    ax_bar.text(
        left_m + total_w / 2.0,
        0.29,
        "光子能量 (eV)",
        ha="center",
        va="top",
        fontsize=12.2,
        color="#111111",
    )

    # Right-side crisp vertical colorbar
    cax = fig.add_axes([left_m + total_w + 0.020, panel_y0, 0.015, panel_h])
    cbar = fig.colorbar(im, cax=cax)
    cbar.set_ticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    cbar.set_ticklabels(["0", "0.2", "0.4", "0.6", "0.8", "1.0"])
    cbar.ax.tick_params(labelsize=10.2, width=1.0, length=3.2, color="#111111", pad=4)
    cbar.outline.set_linewidth(1.1)
    cbar.outline.set_edgecolor("#111111")
    cbar.set_label("光致发光强度 (a.u.)", fontsize=12.0, color="#111111", labelpad=10)

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
