"""d00543: 原子晶格势场热力分布图 (1:1 Nature-style matplotlib replication)."""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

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

# Original Nature figure colorbar stops: t=0.0 (-1.0e-4 e) -> t=1.0 (0 e)
_DEFAULT_CMAP_STOPS = [
    (0.00, "#2A3D98"),
    (0.07, "#633493"),
    (0.13, "#842A90"),
    (0.20, "#A7228E"),
    (0.26, "#BF2386"),
    (0.32, "#D0347D"),
    (0.38, "#E04473"),
    (0.44, "#E9596E"),
    (0.50, "#F16F6A"),
    (0.56, "#F38167"),
    (0.63, "#F6996C"),
    (0.69, "#F5AC73"),
    (0.75, "#F4BD7E"),
    (0.81, "#F1D194"),
    (0.87, "#F1E0AA"),
    (0.93, "#F3EFC5"),
    (1.00, "#FCFBF1"),
]


def _resolve_colormap():
    """Return exact reference colormap by default, or recolored cmap under theme env."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        return plt.get_cmap(env_cmap)
    if env_pal or env_custom:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            return LinearSegmentedColormap.from_list("nma_theme_pal", pal[: min(6, len(pal))])
    return LinearSegmentedColormap.from_list("lattice_potential_ref", _DEFAULT_CMAP_STOPS)


def _charge_field(r: np.ndarray, r_core: float = 9.45, width: float = 6.35, power: float = 1.44) -> np.ndarray:
    """Normalized radial screening field t in [0, 1] (0 = deep blue core, 1 = neutral outer)."""
    dr = np.maximum(r - r_core, 0.0)
    t = 1.0 - np.exp(-((dr / width) ** power))
    return np.clip(t, 0.0, 1.0)


def _render_hex_sphere_lattice(
    cmap,
    n_cols: int = 32,
    width_units: float = 32.0,
    height_units: float = 27.15,
    px_w: int = 1040,
    px_h: int = 882,
) -> np.ndarray:
    """Render close-packed 3D-shaded triangular lattice spheres via exact nearest-center z-buffer."""
    a = 1.0
    dy_row = a * np.sqrt(3.0) / 2.0
    r_sph = 0.525 * a  # slight overlap closes interstitial gaps smoothly like tight-packed spheres

    n_rows = int(np.ceil(height_units / dy_row)) + 3
    centers_x = []
    centers_y = []
    for row in range(-1, n_rows):
        y0 = (row + 0.5) * dy_row - 0.15
        x_shift = 0.5 * a if (row % 2) else 0.0
        for col in range(-1, n_cols + 2):
            x0 = col * a + x_shift + 0.25
            centers_x.append(x0)
            centers_y.append(y0)
    cx_arr = np.asarray(centers_x, dtype=np.float64)
    cy_arr = np.asarray(centers_y, dtype=np.float64)

    # Center of the circular potential well inside the cropped field of view
    field_xc = 0.5 * width_units
    field_yc = 0.5 * height_units
    atom_r = np.hypot(cx_arr - field_xc, cy_arr - field_yc)
    atom_t = _charge_field(atom_r)
    atom_rgb = cmap(atom_t)[:, :3]

    # Build lookup grid indexed by (row_idx, col_idx) for O(1) neighbor queries per pixel
    row_min, row_max = -1, n_rows - 1
    col_min, col_max = -1, n_cols + 1
    grid_rows = row_max - row_min + 1
    grid_cols = col_max - col_min + 1
    grid_cx = np.zeros((grid_rows, grid_cols), dtype=np.float64)
    grid_cy = np.zeros((grid_rows, grid_cols), dtype=np.float64)
    grid_rgb = np.zeros((grid_rows, grid_cols, 3), dtype=np.float64)
    grid_r = np.zeros((grid_rows, grid_cols), dtype=np.float64)

    idx = 0
    for row in range(row_min, row_max + 1):
        ir = row - row_min
        for col in range(col_min, col_max + 1):
            ic = col - col_min
            grid_cx[ir, ic] = cx_arr[idx]
            grid_cy[ir, ic] = cy_arr[idx]
            grid_rgb[ir, ic] = atom_rgb[idx]
            grid_r[ir, ic] = atom_r[idx]
            idx += 1

    # Pixel coordinates (origin='lower' -> y increases upward)
    xs = np.linspace(0.0, width_units, px_w, dtype=np.float64)
    ys = np.linspace(0.0, height_units, px_h, dtype=np.float64)
    px, py = np.meshgrid(xs, ys)

    # Approximate row index for each pixel
    est_row = np.round((py + 0.15) / dy_row - 0.5).astype(np.int64) - row_min

    best_d2 = np.full((px_h, px_w), 1e9, dtype=np.float64)
    best_dx = np.zeros((px_h, px_w), dtype=np.float64)
    best_dy = np.zeros((px_h, px_w), dtype=np.float64)
    best_rgb = np.zeros((px_h, px_w, 3), dtype=np.float64)

    # Search 3x3 lattice neighborhood around each pixel
    for dro in (-1, 0, 1):
        rr = np.clip(est_row + dro, 0, grid_rows - 1)
        row_parity = (rr + row_min) % 2
        x_shift = 0.5 * a * row_parity
        est_col = np.round((px - x_shift - 0.25) / a).astype(np.int64) - col_min
        for dco in (-1, 0, 1):
            cc = np.clip(est_col + dco, 0, grid_cols - 1)
            dx = px - grid_cx[rr, cc]
            dy = py - grid_cy[rr, cc]
            d2 = dx * dx + dy * dy
            mask = d2 < best_d2
            best_d2 = np.where(mask, d2, best_d2)
            best_dx = np.where(mask, dx, best_dx)
            best_dy = np.where(mask, dy, best_dy)
            for ch in range(3):
                best_rgb[:, :, ch] = np.where(mask, grid_rgb[rr, cc, ch], best_rgb[:, :, ch])

    # Exact spherical surface normal + Lambertian diffuse + soft Phong specular + crevice AO
    rr_norm2 = best_d2 / (r_sph * r_sph)
    inside = rr_norm2 <= 1.0
    nx = np.where(inside, best_dx / r_sph, 0.0)
    ny = np.where(inside, best_dy / r_sph, 0.0)
    nz = np.sqrt(np.clip(1.0 - rr_norm2, 0.0, 1.0))

    # Upper-left illumination matching Nature reference (soft velvety atomic spheres)
    lx, ly, lz = -0.28, 0.42, 0.86
    ln = np.hypot(np.hypot(lx, ly), lz)
    lx, ly, lz = lx / ln, ly / ln, lz / ln

    ndotl = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    # Half-vector with view direction (0, 0, 1)
    hx, hy, hz = lx, ly, lz + 1.0
    hn = np.hypot(np.hypot(hx, hy), hz)
    ndoth = np.clip((nx * hx + ny * hy + nz * hz) / hn, 0.0, 1.0)
    specular = 0.15 * (ndoth ** 10.0)

    # Gentle crevice darkening near sphere edges preserves vivid hue matching the colorbar
    edge_ao = 0.62 + 0.38 * np.power(np.clip(nz, 0.0, 1.0), 0.55)
    shade = (0.48 + 0.64 * ndotl) * edge_ao

    img = best_rgb * shade[:, :, None] + specular[:, :, None] * np.array([1.0, 0.99, 0.97])
    # Subtle soft shadow in any tiny uncovered interstitial pits
    pit_mask = ~inside
    if np.any(pit_mask):
        img[pit_mask] = best_rgb[pit_mask] * 0.42

    # Very subtle vertical lighting drift matching the reference well contrast
    macro = 0.97 + 0.04 * (1.0 - py / height_units)
    img *= macro[:, :, None]
    return np.clip(img, 0.0, 1.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _resolve_colormap()

    fig = plt.figure(figsize=(4.58, 4.15), facecolor="#FFFFFF")

    # Exact layout ratios derived from 458x415 reference image
    ax_lat = fig.add_axes([0.092, 0.165, 0.562, 0.530])
    img = _render_hex_sphere_lattice(cmap)
    ax_lat.imshow(img, origin="lower", interpolation="bicubic", aspect="auto")
    ax_lat.set_xticks([])
    ax_lat.set_yticks([])
    for sp in ax_lat.spines.values():
        sp.set_visible(False)

    # Subtle vertical borderless colorbar on the right matching reference geometry
    ax_cb = fig.add_axes([0.734, 0.165, 0.048, 0.530])
    grad = np.linspace(0.0, 1.0, 512)[:, None]
    ax_cb.imshow(grad, origin="lower", cmap=cmap, aspect="auto", vmin=0.0, vmax=1.0)
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])
    for sp in ax_cb.spines.values():
        sp.set_visible(False)

    # Panel label 'b'
    fig.text(
        0.090,
        0.848,
        "b",
        fontsize=18.5,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    # Two-line Chinese-localized physics header centered over lattice
    cx_lat = 0.092 + 0.562 / 2.0
    fig.text(
        cx_lat,
        0.806,
        r"屏蔽长度 $\ell_{\mathrm{TF}} = 15$ Å",
        fontsize=12.0,
        color="#111111",
        ha="center",
        va="center",
    )
    fig.text(
        cx_lat,
        0.742,
        r"势能 $\mu = \pm\,0.05\ \mathrm{eV}$",
        fontsize=12.0,
        color="#111111",
        ha="center",
        va="center",
    )

    # Colorbar top and bottom labels
    cx_cb = 0.734 + 0.048 / 2.0
    fig.text(
        cx_cb,
        0.742,
        r"$0\ e$",
        fontsize=12.0,
        color="#111111",
        ha="center",
        va="center",
    )
    fig.text(
        cx_cb,
        0.114,
        r"$-1.0 \times 10^{-4}\ e$",
        fontsize=12.0,
        color="#111111",
        ha="center",
        va="center",
    )

    # White anchor corners preserve exact 4.58:4.15 canvas AR under bbox_inches="tight"
    fig.text(0.015, 0.015, ".", color="#FFFFFF", fontsize=1, alpha=0.01)
    fig.text(0.985, 0.985, ".", color="#FFFFFF", fontsize=1, alpha=0.01)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
