import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.transforms as mtransforms
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, PathPatch, Polygon
from matplotlib.path import Path as MplPath
from scipy.ndimage import gaussian_filter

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


def _build_cmap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap), True
    # Sampled verbatim from reference image spectral density slices
    # Richer violet/purple/magenta/red-orange band with compact bright yellow core
    stops = [
        (0.00, "#FAF9FC"),
        (0.10, "#F6F4FA"),
        (0.20, "#E8D2FC"),
        (0.34, "#C589FD"),
        (0.48, "#932DF3"),
        (0.60, "#7D15C8"),
        (0.71, "#A61E9F"),
        (0.82, "#E14C12"),
        (0.92, "#FF8A08"),
        (1.00, "#FFE20A"),
    ]
    return LinearSegmentedColormap.from_list("ref_slice_spectral", stops, N=256), False


def _get_accent_colors(recolor_mode: bool):
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_pal or recolor_mode:
        pal = get_palette("auto")
        if len(pal) >= 3:
            return pal[0], pal[1], pal[2]
    return "#FA00D8", "#EE2D1C", "#1E1D1F"


def _make_projector():
    """Exact oblique-perspective 3D -> 2D projection matching reference framing.

    Coordinates:
      x = k_y in [-0.55, 0.55]  (horizontal width, left -> right slightly up)
      y = k_x in [-0.55, 0.55]  (depth, front = -0.55 -> back = +0.55)
      z = E   in [-2.05, 0.25]  (vertical energy axis)
    """
    # Calibrated to fill the 0.651 aspect canvas tightly like the Nature original
    origin = np.array([0.558, 0.748], dtype=float)
    vx = np.array([0.515, 0.044], dtype=float)     # d/dk_y (right, slightly up)
    vy = np.array([-0.182, 0.090], dtype=float)    # d/dk_x (into page, left-up)
    vz = np.array([0.000, 0.314], dtype=float)     # d/dE (vertical)

    def proj(x, y, z):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        z = np.asarray(z, dtype=float)
        px = origin[0] + x * vx[0] + y * vy[0] + z * vz[0]
        py = origin[1] + x * vx[1] + y * vy[1] + z * vz[1]
        return px, py

    return proj, origin, vx, vy, vz


def _generate_slice_field(
    ky_grid: np.ndarray,
    kx_grid: np.ndarray,
    level_idx: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Synthesize trigonal-warped Dirac-like crescent spectral density + subtle ARPES texture."""
    # Center shifted slightly back near the parallel bars
    xc = 0.0
    yc = 0.025
    dx = ky_grid - xc
    dy = kx_grid - yc
    r = np.sqrt(dx * dx + dy * dy)
    theta = np.arctan2(dy, dx)  # -pi/2 is front (negative k_x)

    if level_idx == 0:
        # E = 0.0: compact bright core with rich violet outer halo
        core = np.exp(-((dx / 0.048) ** 2 + (dy / 0.038) ** 2))
        mid = np.exp(-((dx / 0.088) ** 2 + (dy / 0.068) ** 2))
        halo = np.exp(-((dx / 0.155) ** 2 + (dy / 0.115) ** 2))
        z = 0.56 * core + 0.34 * mid + 0.24 * halo
        noise_amp = 0.37
    elif level_idx == 1:
        # E = -0.5: broadened oval slightly curving downward
        curve_y = dy + 0.026 - 0.35 * dx * dx
        core = np.exp(-((curve_y / 0.032) ** 2 + (dx / 0.058) ** 2))
        ring = np.exp(-((curve_y / 0.055) ** 2 + (dx / 0.115) ** 2))
        halo = np.exp(-((curve_y / 0.095) ** 2 + (dx / 0.185) ** 2))
        z = 0.44 * core + 0.46 * ring + 0.22 * halo
        noise_amp = 0.39
    elif level_idx == 2:
        # E = -1.0: clear U-shaped crescent arc opening upward
        r0 = 0.168 * (1.0 - 0.042 * np.cos(3.0 * (theta + np.pi / 2)))
        w_core = 0.026 + 0.008 * np.abs(np.cos(theta))
        w_halo = 0.062 + 0.014 * np.abs(np.cos(theta))
        arc_core = np.exp(-((r - r0) / w_core) ** 2)
        arc_halo = np.exp(-((r - r0) / w_halo) ** 2)
        env = np.clip(0.46 - 0.88 * np.sin(theta), 0.0, 1.0) ** 0.72
        asym = 0.94 + 0.24 * np.exp(-((theta + 0.35) / 0.50) ** 2)
        z = (0.58 * arc_core + 0.44 * arc_halo) * env * asym
        noise_amp = 0.40
    elif level_idx == 3:
        # E = -1.5: wider horseshoe crescent extending past bars into faint upper tips
        r0 = 0.258 * (1.0 - 0.065 * np.cos(3.0 * (theta + np.pi / 2)))
        w_core = 0.024 + 0.010 * np.abs(np.cos(theta))
        w_halo = 0.058 + 0.018 * np.abs(np.cos(theta))
        arc_core = np.exp(-((r - r0) / w_core) ** 2)
        arc_halo = np.exp(-((r - r0) / w_halo) ** 2)
        env_front = np.clip(0.42 - 0.90 * np.sin(theta), 0.0, 1.0) ** 0.70
        horn_r = 0.78 * np.exp(-((theta - 0.18) / 0.44) ** 2)
        horn_l = 0.50 * np.exp(-((theta - (np.pi - 0.28)) / 0.38) ** 2)
        env = np.clip(env_front + horn_r * 0.58 + horn_l * 0.42, 0.0, 1.08)
        asym = 0.90 + 0.28 * np.exp(-((theta + 0.32) / 0.48) ** 2)
        z = (0.56 * arc_core + 0.45 * arc_halo) * env * asym
        # Outer subtle purple patch on lower-right like original
        z += 0.36 * np.exp(-(((dx - 0.28) / 0.10) ** 2 + ((dy + 0.16) / 0.065) ** 2))
        noise_amp = 0.42
    else:
        # E = -1.96: widest trigonal-warped arc with soft upper arch & vivid front edge
        r0 = 0.352 * (1.0 - 0.082 * np.cos(3.0 * (theta + np.pi / 2)))
        w_core = 0.024 + 0.010 * np.abs(np.cos(theta))
        w_halo = 0.064 + 0.018 * np.abs(np.cos(theta))
        arc_core = np.exp(-((r - r0) / w_core) ** 2)
        arc_halo = np.exp(-((r - r0) / w_halo) ** 2)
        env_front = np.clip(0.40 - 0.96 * np.sin(theta), 0.0, 1.0) ** 0.65
        upper_arch = 0.42 * np.exp(-((theta - np.pi / 2) / 1.10) ** 2)
        horn_l = 0.62 * np.exp(-((theta - 2.62) / 0.50) ** 2)
        horn_r = 0.66 * np.exp(-((theta - 0.42) / 0.48) ** 2)
        env = np.clip(env_front + upper_arch + horn_l * 0.52 + horn_r * 0.52, 0.0, 1.06)
        z = (0.56 * arc_core + 0.46 * arc_halo) * env
        # Slight hot ridge right along lower center
        hot_bot = np.exp(-(((dx + 0.01) / 0.15) ** 2 + ((dy + 0.305) / 0.024) ** 2))
        z = np.maximum(z, 0.94 * hot_bot)
        noise_amp = 0.42

    # Authentic mottled lavender-purple ARPES background blobs across front half
    raw_big = rng.normal(0.0, 1.0, ky_grid.shape)
    blobs_big = gaussian_filter(raw_big, sigma=(6.5, 8.0))
    blobs_big = (blobs_big - blobs_big.mean()) / (blobs_big.std() + 1e-9)
    raw_mid = rng.normal(0.0, 1.0, ky_grid.shape)
    blobs_mid = gaussian_filter(raw_mid, sigma=(3.2, 4.2))
    blobs_mid = (blobs_mid - blobs_mid.mean()) / (blobs_mid.std() + 1e-9)
    speckle = np.clip(0.65 * blobs_big + 0.45 * blobs_mid - 0.18, 0.0, 1.8) / 1.8
    front_mask = np.clip((0.10 - kx_grid) / 0.22, 0.0, 1.0)
    back_mask = 0.12 * np.clip((kx_grid - 0.16) / 0.36, 0.0, 1.0)
    # Keep background noise strictly below magenta/orange threshold (<= 0.44)
    z_bg = np.clip(noise_amp * speckle * (front_mask + back_mask), 0.0, 0.44)
    z = np.maximum(z, z_bg)

    # Soft vignette so slice edges stay crisp near-white
    edge_x = np.clip((0.55 - np.abs(ky_grid)) / 0.05, 0.0, 1.0)
    edge_y = np.clip((0.55 - np.abs(kx_grid)) / 0.05, 0.0, 1.0)
    z *= (0.40 + 0.60 * edge_x * edge_y)

    return np.clip(z, 0.0, 1.0)


def _draw_gradient_bars(ax, proj, z_val, base_color, zorder=10):
    """Draw the two parallel dark-to-light-gray fading horizontal reference bars."""
    n_seg = 120
    ys = np.linspace(-0.505, 0.505, n_seg + 1)
    # Parse base dark color
    r0, g0, b0 = matplotlib.colors.to_rgb(base_color)
    # Two parallel bars flanking the k_x = 0 corridor
    for kx_bar in (-0.015, 0.090):
        px, py = proj(ys, np.full_like(ys, kx_bar), np.full_like(ys, z_val))
        pts = np.column_stack([px, py]).reshape(-1, 1, 2)
        segs = np.concatenate([pts[:-1], pts[1:]], axis=1)
        y_mid = 0.5 * (ys[:-1] + ys[1:])
        # Smooth fade: solid dark for |k_y| > 0.26, translucent silver-gray at k_y = 0
        fade = np.clip((np.abs(y_mid) - 0.015) / 0.255, 0.0, 1.0) ** 0.72
        light = 0.86
        cols = np.zeros((n_seg, 4), dtype=float)
        cols[:, 0] = light * (1.0 - fade) + r0 * fade
        cols[:, 1] = light * (1.0 - fade) + g0 * fade
        cols[:, 2] = light * (1.0 - fade) + b0 * fade
        cols[:, 3] = 0.42 + 0.58 * fade
        lc = LineCollection(segs, colors=cols, linewidths=3.1, capstyle="butt", zorder=zorder)
        ax.add_collection(lc)


def _draw_slice_patch(ax, field, proj, z_val, cmap, recolor_mode, zorder=6):
    """Render a 2D spectral slice as a crisp affine-warped image clipped to the 3D parallelogram."""
    x_min, x_max = -0.54, 0.54
    y_min, y_max = -0.54, 0.54
    # Compute 3 corners in data coordinates of the 2D canvas:
    # bottom-left (x_min, y_min), bottom-right (x_max, y_min), top-left (x_min, y_max)
    p00 = np.array(proj(x_min, y_min, z_val))
    p10 = np.array(proj(x_max, y_min, z_val))
    p01 = np.array(proj(x_min, y_max, z_val))
    p11 = np.array(proj(x_max, y_max, z_val))

    # Draw subtle bright backing polygon to cleanly occlude wall gridlines behind slice
    bg_face = cmap(0.0)[:3] if recolor_mode else "#FCFCFD"
    poly = Polygon(
        [p00, p10, p11, p01],
        closed=True,
        facecolor=bg_face,
        edgecolor="#EAEAEF" if not recolor_mode else "#D0D0D8",
        linewidth=0.45,
        zorder=zorder - 0.5,
    )
    ax.add_patch(poly)

    # Map unit square [0,1]x[0,1] (imshow extent=[0,1,0,1], origin='lower') -> parallelogram
    u = p10 - p00
    v = p01 - p00
    mat = np.array([
        [u[0], v[0], p00[0]],
        [u[1], v[1], p00[1]],
        [0.0,  0.0,  1.0],
    ], dtype=float)
    affine = mtransforms.Affine2D(mat) + ax.transData

    im = ax.imshow(
        field,
        origin="lower",
        extent=[0.0, 1.0, 0.0, 1.0],
        cmap=cmap,
        vmin=0.0,
        vmax=0.98,
        interpolation="bilinear",
        aspect="auto",
        transform=affine,
        clip_path=poly,
        clip_on=True,
        zorder=zorder,
    )
    # Re-apply edge alpha subtly so grid behind looks clean
    im.set_alpha(0.98)


def main():
    out_png = Path(
        sys.argv[1]
        if len(sys.argv) > 1
        else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, recolor_mode = _build_cmap()
    hex_color, arrow_color, bar_color = _get_accent_colors(recolor_mode)

    # Exact target aspect ratio 788 / 1210 = 0.6512
    fig = plt.figure(figsize=(6.512, 10.0), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()

    proj, origin, vx, vy, vz = _make_projector()

    x0, x1 = -0.54, 0.54
    y0, y1 = -0.54, 0.54
    z_top = 0.25
    z_bot = -2.02

    # ── 1. Subtle 3D bounding walls & gridlines ──
    # Back wall (y = y1 = +0.54)
    bw_pts = np.array([
        proj(x0, y1, z_bot),
        proj(x1, y1, z_bot),
        proj(x1, y1, z_top),
        proj(x0, y1, z_top),
    ])
    ax.add_patch(
        Polygon(bw_pts, closed=True, facecolor="#FCFCFD", edgecolor="none", zorder=0.5)
    )
    # Right wall (x = x1 = +0.54) — subtly tinted cool gray like reference
    rw_pts = np.array([
        proj(x1, y1, z_bot),
        proj(x1, y0, z_bot),
        proj(x1, y0, z_top),
        proj(x1, y1, z_top),
    ])
    ax.add_patch(
        Polygon(rw_pts, closed=True, facecolor="#F3F3F5", edgecolor="none", zorder=0.6)
    )
    # Floor plane (z = z_bot)
    fl_pts = np.array([
        proj(x0, y0, z_bot),
        proj(x1, y0, z_bot),
        proj(x1, y1, z_bot),
        proj(x0, y1, z_bot),
    ])
    ax.add_patch(
        Polygon(fl_pts, closed=True, facecolor="#F7F7F9", edgecolor="none", zorder=0.4)
    )

    grid_col = "#A8A8AE"
    # Horizontal gridlines at E = 0, -0.5, -1.0, -1.5 across back & right walls
    for zg in (0.0, -0.5, -1.0, -1.5):
        p_bl = proj(x0, y1, zg)
        p_br = proj(x1, y1, zg)
        p_fr = proj(x1, y0, zg)
        ax.plot([p_bl[0], p_br[0]], [p_bl[1], p_br[1]], color=grid_col, lw=0.80, zorder=1.0)
        ax.plot([p_br[0], p_fr[0]], [p_br[1], p_fr[1]], color=grid_col, lw=0.85, zorder=1.0)

    # Vertical gridlines on back wall (at k_y = -0.4, 0, 0.4)
    for xg in (-0.4, 0.0, 0.4):
        p_t = proj(xg, y1, z_top)
        p_b = proj(xg, y1, z_bot)
        ax.plot([p_t[0], p_b[0]], [p_t[1], p_b[1]], color="#C6C6CC", lw=0.68, zorder=1.0)

    # Vertical gridlines on right wall (at k_x = 0.4, 0, -0.4)
    for yg in (0.4, 0.0, -0.4):
        p_t = proj(x1, yg, z_top)
        p_b = proj(x1, yg, z_bot)
        ax.plot([p_t[0], p_b[0]], [p_t[1], p_b[1]], color=grid_col, lw=0.85, zorder=1.0)

    # Outer frame spines (crisp dark charcoal like reference)
    spine_col = "#1E1E20"
    # Back-left vertical axis (E axis)
    p_bl_t, p_bl_b = proj(x0, y1, z_top), proj(x0, y1, z_bot)
    ax.plot([p_bl_t[0], p_bl_b[0]], [p_bl_t[1], p_bl_b[1]], color=spine_col, lw=1.05, zorder=2.0)
    # Front-left bottom axis (k_x - K_0 axis)
    p_fl_b = proj(x0, y0, z_bot)
    ax.plot([p_bl_b[0], p_fl_b[0]], [p_bl_b[1], p_fl_b[1]], color=spine_col, lw=1.05, zorder=2.0)
    # Front bottom axis (k_y axis)
    p_fr_b = proj(x1, y0, z_bot)
    ax.plot([p_fl_b[0], p_fr_b[0]], [p_fl_b[1], p_fr_b[1]], color=spine_col, lw=1.05, zorder=2.0)
    # Subtle back-right & front-right vertical edges
    p_br_t, p_br_b = proj(x1, y1, z_top), proj(x1, y1, z_bot)
    p_fr_t = proj(x1, y0, z_top)
    ax.plot([p_br_t[0], p_br_b[0]], [p_br_t[1], p_br_b[1]], color="#AEAEB3", lw=0.75, zorder=1.2)
    ax.plot([p_fr_t[0], p_fr_b[0]], [p_fr_t[1], p_fr_b[1]], color="#8F8F95", lw=0.80, zorder=1.2)

    # ── 2. Five stacked spectral density slices (bottom -> top for exact occlusion) ──
    z_levels = [-1.96, -1.50, -1.00, -0.50, 0.00]
    slice_indices = [4, 3, 2, 1, 0]
    n_grid = 220
    ky_1d = np.linspace(-0.54, 0.54, n_grid)
    kx_1d = np.linspace(-0.54, 0.54, n_grid)
    ky_grid, kx_grid = np.meshgrid(ky_1d, kx_1d)

    rng = np.random.default_rng(20250411)

    for order_i, (z_val, lvl_idx) in enumerate(zip(z_levels, slice_indices)):
        field = _generate_slice_field(ky_grid, kx_grid, lvl_idx, rng)
        zo = 5.0 + order_i * 4.0
        _draw_slice_patch(ax, field, proj, z_val, cmap, recolor_mode, zorder=zo)
        _draw_gradient_bars(ax, proj, z_val, bar_color, zorder=zo + 1.2)

        # Bottom slice (E = -1.96): dashed gray Brillouin-zone chevron boundary
        if lvl_idx == 4:
            # Corner slightly behind center (k_y = -0.02, k_x = +0.03), sloping out-forward
            chev_x = np.array([-0.52, -0.015, 0.51])
            chev_y = np.array([-0.34, 0.035, -0.25])
            cx, cy = proj(chev_x, chev_y, np.full_like(chev_x, z_val))
            ax.plot(
                cx,
                cy,
                color="#737278",
                linestyle=(0, (2.2, 1.5)),
                linewidth=2.3,
                solid_capstyle="butt",
                zorder=zo + 2.0,
            )

    # ── 3. Top schematic: Brillouin zone magenta hexagon + ROI black parallelogram ──
    z_hex = 0.34
    angles = np.deg2rad(np.array([0, 60, 120, 180, 240, 300, 0]) + 18)
    hex_r_x = 0.148
    hex_r_y = 0.180
    hx = 0.01 + hex_r_x * np.cos(angles)
    hy = 0.10 + hex_r_y * np.sin(angles)
    px_h, py_h = proj(hx, hy, np.full_like(hx, z_hex))
    ax.plot(px_h, py_h, color=hex_color, lw=2.5, solid_joinstyle="miter", zorder=30)

    # Small black tilted ROI parallelogram over top-left vertex of hexagon
    roi_x = np.array([-0.125, -0.005, 0.042, -0.078, -0.125])
    roi_y = np.array([0.27, 0.32, 0.21, 0.16, 0.27])
    px_r, py_r = proj(roi_x, roi_y, np.full_like(roi_x, z_hex + 0.02))
    ax.plot(px_r, py_r, color="#18181A", lw=1.05, zorder=31)

    # ── 4. Top-left polarization double-headed red arrow + label ──
    p_a1 = proj(-0.47, 0.02, 0.27)
    p_a2 = proj(-0.26, 0.02, 0.27)
    arrow = FancyArrowPatch(
        p_a1,
        p_a2,
        arrowstyle="<|-|>,head_length=6.0,head_width=3.2",
        color=arrow_color,
        lw=2.1,
        mutation_scale=1.0,
        zorder=30,
    )
    ax.add_patch(arrow)
    ax.text(
        0.5 * (p_a1[0] + p_a2[0]),
        0.5 * (p_a1[1] + p_a2[1]) + 0.018,
        r"激励 $\mathbf{E}_{\mathrm{ex}}$",
        fontsize=11.0,
        color="#141416",
        ha="center",
        va="bottom",
        zorder=31,
    )

    # ── 5. Ticks & localized Chinese axis labels (generous spacing -> 0 overlaps) ──
    # Vertical energy axis ticks (E = 0, -0.5, -1.0, -1.5)
    for zv, label in [(0.0, "0"), (-0.5, "−0.5"), (-1.0, "−1.0"), (-1.5, "−1.5")]:
        p_in = proj(x0, y1, zv)
        ax.plot([p_in[0], p_in[0] - 0.014], [p_in[1], p_in[1] - 0.002], color=spine_col, lw=1.0, zorder=25)
        ax.text(
            p_in[0] - 0.024,
            p_in[1] - 0.002,
            label,
            fontsize=11.5,
            color="#18181A",
            ha="right",
            va="center",
            zorder=25,
        )

    # Energy axis label (centered vertically beside tick column)
    p_emid = proj(x0, y1, -0.78)
    ax.text(
        p_emid[0] - 0.132,
        p_emid[1],
        r"相对能量 $E - E_0$ (eV)",
        fontsize=12.5,
        color="#111113",
        rotation=90,
        ha="center",
        va="center",
        zorder=25,
    )

    # Front-left k_x - K_0 axis ticks (0.4, 0, -0.4)
    for yv, label in [(0.4, "0.4"), (0.0, "0"), (-0.4, "−0.4")]:
        p_in = proj(x0, yv, z_bot)
        ax.plot([p_in[0], p_in[0] - 0.014], [p_in[1], p_in[1] - 0.003], color=spine_col, lw=1.0, zorder=25)
        ax.text(
            p_in[0] - 0.026,
            p_in[1] - 0.004,
            label,
            fontsize=11.0,
            color="#18181A",
            ha="right",
            va="center",
            zorder=25,
        )

    # k_x axis title (well left of the ticks so zero overlap)
    p_kx_mid = proj(x0, 0.02, z_bot)
    ax.text(
        p_kx_mid[0] - 0.115,
        p_kx_mid[1] - 0.048,
        r"波矢 $k_x - K_0$ ($\mathrm{\AA}^{-1}$)",
        fontsize=12.0,
        color="#111113",
        ha="center",
        va="top",
        zorder=25,
    )

    # Front k_y axis ticks (-0.4, 0, 0.4)
    for xv, label in [(-0.4, "−0.4"), (0.0, "0"), (0.4, "0.4")]:
        p_in = proj(xv, y0, z_bot)
        ax.plot([p_in[0], p_in[0] + 0.004], [p_in[1], p_in[1] - 0.011], color=spine_col, lw=1.0, zorder=25)
        ax.text(
            p_in[0] + 0.008,
            p_in[1] - 0.018,
            label,
            fontsize=11.0,
            color="#18181A",
            ha="center",
            va="top",
            zorder=25,
        )

    # k_y axis title angled subtly parallel to front axis
    p_ky_mid = proj(0.0, y0, z_bot)
    ax.text(
        p_ky_mid[0] + 0.014,
        p_ky_mid[1] - 0.052,
        r"波矢 $k_y$ ($\mathrm{\AA}^{-1}$)",
        fontsize=12.0,
        color="#111113",
        rotation=3.2,
        ha="center",
        va="top",
        zorder=25,
    )

    # ── 6. Panel label 'a' (top left, Nature bold sans) ──
    ax.text(
        0.045,
        0.968,
        "a",
        fontsize=19.0,
        fontweight="bold",
        color="#0E0E10",
        ha="left",
        va="top",
        zorder=40,
    )

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
