import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patheffects import withStroke
from scipy.ndimage import binary_fill_holes, gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _sample_ellipse(rng, n, cx, cy, rx, ry, angle_deg=0.0, radial_power=0.55, noise=0.0):
    """Sample a soft organic 2D cluster inside/around a rotated ellipse."""
    theta = rng.uniform(0.0, 2.0 * np.pi, n)
    # Mix uniform-area disk with slightly denser core and soft outer feathering
    u = rng.random(n)
    r = u ** radial_power
    if noise > 0.0:
        r = r + rng.normal(0.0, noise, n)
        r = np.clip(r, 0.0, 1.45)
    x0 = rx * r * np.cos(theta)
    y0 = ry * r * np.sin(theta)
    ang = np.deg2rad(angle_deg)
    ca, sa = np.cos(ang), np.sin(ang)
    x = cx + ca * x0 - sa * y0
    y = cy + sa * x0 + ca * y0
    return x, y


def _sample_gauss(rng, n, cx, cy, sx, sy, angle_deg=0.0, clip_r=None):
    """Sample a rotated bivariate Gaussian cluster."""
    u = rng.normal(0.0, 1.0, n)
    v = rng.normal(0.0, 1.0, n)
    if clip_r is not None:
        rad = np.hypot(u, v)
        mask = rad > clip_r
        if np.any(mask):
            scale = clip_r * (0.75 + 0.25 * rng.random(mask.sum())) / rad[mask]
            u[mask] *= scale
            v[mask] *= scale
    x0 = sx * u
    y0 = sy * v
    ang = np.deg2rad(angle_deg)
    ca, sa = np.cos(ang), np.sin(ang)
    return cx + ca * x0 - sa * y0, cy + sa * x0 + ca * y0


def _tint_points(rng, base_hex, n, spread=0.045, dark_bias=0.0):
    """Generate subtle per-point RGB variation matching single-cell density shading."""
    rgb = np.array(to_rgb(base_hex), dtype=float)
    delta = rng.normal(dark_bias, spread, (n, 1))
    jitter = rng.normal(0.0, spread * 0.35, (n, 3))
    cols = np.clip(rgb + delta + jitter, 0.0, 1.0)
    return cols


def _resolve_colors():
    """Return exact original palette by default, or recolored palette when env hook is set."""
    orig = {
        "hepatocyte": "#A47056",
        "hepatocyte_dark": "#8D5A42",
        "lsec": "#C0B7AE",
        "central_ec": "#DAD894",
        "portal_ec": "#FA9132",
        "hsc": "#9D74C2",
        "cholangiocyte": "#247A24",
        "plasma": "#82BBE0",
        "b_upper": "#84BBE0",
        "b_lower": "#DCEEFF",
        "mast": "#8A5648",
        "resident_nk": "#C058A0",
        "circ_nk": "#F4A9BA",
        "t_cell": "#F2B8F0",
        "dc": "#F8D878",
        "lam": "#EEAC95",
        "kc": "#A33E2B",
        "monocyte": "#D2AE54",
        "neutrophil": "#D4BCBC",
    }

    recolor_flag = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if not recolor_flag and not cmap_name:
        return orig

    keys = [
        "hepatocyte", "lsec", "central_ec", "portal_ec", "hsc", "cholangiocyte",
        "plasma", "b_upper", "b_lower", "mast", "resident_nk", "circ_nk",
        "t_cell", "dc", "lam", "kc", "monocyte", "neutrophil",
    ]
    out = {}
    if recolor_flag:
        pal = get_palette("auto")
        if not pal:
            pal = ["#E64B35", "#4DBBD5", "#00A087", "#3C5488", "#F39B7F", "#8491B4", "#91D1C2", "#DC0000"]
        for i, k in enumerate(keys):
            out[k] = pal[i % len(pal)]
        # Make darker twin for hepatocyte shading
        c0 = np.array(to_rgb(out["hepatocyte"])) * 0.80
        out["hepatocyte_dark"] = matplotlib.colors.to_hex(np.clip(c0, 0, 1))
    else:
        cmap = plt.get_cmap(cmap_name)
        for i, k in enumerate(keys):
            out[k] = matplotlib.colors.to_hex(cmap(0.08 + 0.84 * i / max(1, len(keys) - 1)))
        c0 = np.array(to_rgb(out["hepatocyte"])) * 0.80
        out["hepatocyte_dark"] = matplotlib.colors.to_hex(np.clip(c0, 0, 1))
    return out


def _draw_group_contour(ax, xs, ys, bins=260, sigma=4.2, level=0.14, pad=0.015, lw=1.15, color="#141414", dashes=(2.2, 2.0), extra_blobs=None):
    """Draw a smooth organic dashed boundary hugging a supergroup of points."""
    x_min, x_max = 0.0, 1.0
    y_min, y_max = 0.0, 1.0
    H, xedges, yedges = np.histogram2d(xs, ys, bins=bins, range=[[x_min, x_max], [y_min, y_max]])
    if extra_blobs:
        xc_grid = 0.5 * (xedges[:-1] + xedges[1:])
        yc_grid = 0.5 * (yedges[:-1] + yedges[1:])
        XX, YY = np.meshgrid(xc_grid, yc_grid, indexing="ij")
        for (bx, by, brx, bry, amp) in extra_blobs:
            H += amp * np.exp(-0.5 * (((XX - bx) / brx) ** 2 + ((YY - by) / bry) ** 2))
    # Convert to occupancy-like smooth density so low-density lobes still get smooth margins
    H_bin = np.clip(H / max(1.0, np.percentile(H[H > 0], 65)), 0.0, 1.3)
    H_smooth = gaussian_filter(H_bin, sigma=sigma)
    # Fill any tiny interior density pinholes so contours form clean outer silhouettes
    mask = binary_fill_holes(H_smooth >= level).astype(float)
    mask_smooth = gaussian_filter(mask, sigma=1.15)
    xc = 0.5 * (xedges[:-1] + xedges[1:])
    yc = 0.5 * (yedges[:-1] + yedges[1:])
    cs = ax.contour(
        xc, yc, mask_smooth.T,
        levels=[0.5],
        colors=[color],
        linewidths=[lw],
        linestyles=[(0, dashes)],
        zorder=20,
    )
    return cs


def build_figure(out_png: Path):
    rng = np.random.default_rng(4302026)
    colors = _resolve_colors()

    # Exact aspect ratio matched to reference 1206x1177 (1.0246)
    fig = plt.figure(figsize=(7.6, 7.42), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], facecolor="#FFFFFF")
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")

    # Anchor corners softly inside canvas so bbox_inches="tight" keeps exact 1.025 aspect ratio
    ax.scatter([0.028, 0.972], [0.028, 0.972], s=1, c="#FFFFFF", alpha=0.01, edgecolors="none")

    # ------------------------------------------------------------------
    # 1. Generate synthetic single-cell UMAP clusters (matching topology)
    # ------------------------------------------------------------------
    # Group A: Hepatic CD45- equivalent -> 基础结构簇群
    # Hepatocyte (tilted brown main oval + soft wisps)
    hx1, hy1 = _sample_ellipse(rng, 13000, 0.160, 0.562, 0.052, 0.106, angle_deg=26.0, radial_power=0.49, noise=0.05)
    hx2, hy2 = _sample_ellipse(rng, 3200, 0.143, 0.618, 0.025, 0.042, angle_deg=34.0, radial_power=0.52, noise=0.08)
    hx3, hy3 = _sample_gauss(rng, 2200, 0.172, 0.530, 0.032, 0.048, angle_deg=20.0, clip_r=2.0)
    hx_spr, hy_spr = _sample_gauss(rng, 800, 0.166, 0.562, 0.044, 0.068, angle_deg=24.0, clip_r=2.3)
    hep_x = np.concatenate([hx1, hx2, hx3, hx_spr])
    hep_y = np.concatenate([hy1, hy2, hy3, hy_spr])

    # LSEC (gray rounded top lobe)
    lx1, ly1 = _sample_ellipse(rng, 8400, 0.302, 0.692, 0.048, 0.064, angle_deg=-8.0, radial_power=0.50, noise=0.06)
    lx2, ly2 = _sample_gauss(rng, 2800, 0.300, 0.706, 0.030, 0.036, angle_deg=0.0, clip_r=2.0)
    lsec_x = np.concatenate([lx1, lx2])
    lsec_y = np.concatenate([ly1, ly2])

    # Central vein EC (soft olive-yellow band right side of LSEC down to Portal)
    cx1, cy1 = _sample_ellipse(rng, 4000, 0.352, 0.635, 0.025, 0.048, angle_deg=12.0, radial_power=0.52, noise=0.07)
    cx2, cy2 = _sample_gauss(rng, 1500, 0.362, 0.652, 0.014, 0.028, angle_deg=20.0, clip_r=2.0)
    cec_x = np.concatenate([cx1, cx2])
    cec_y = np.concatenate([cy1, cy2])

    # Portal vein EC (compact vibrant orange cluster)
    px1, py1 = _sample_ellipse(rng, 3400, 0.348, 0.578, 0.025, 0.024, angle_deg=18.0, radial_power=0.49, noise=0.07)
    px2, py2 = _sample_gauss(rng, 1100, 0.340, 0.576, 0.020, 0.016, angle_deg=-10.0, clip_r=2.0)
    pec_x = np.concatenate([px1, px2])
    pec_y = np.concatenate([py1, py2])

    # HSC (small lavender purple cluster with upper-right tiny tail)
    sx1, sy1 = _sample_ellipse(rng, 1700, 0.318, 0.508, 0.015, 0.018, angle_deg=-15.0, radial_power=0.52, noise=0.08)
    sx2, sy2 = _sample_gauss(rng, 520, 0.335, 0.520, 0.009, 0.013, angle_deg=-35.0, clip_r=2.1)
    hsc_x = np.concatenate([sx1, sx2])
    hsc_y = np.concatenate([sy1, sy2])

    # Cholangiocyte (rich forest green bottom lobe + right sparse spray)
    ch1, ch_y1 = _sample_ellipse(rng, 8500, 0.342, 0.372, 0.042, 0.054, angle_deg=10.0, radial_power=0.49, noise=0.06)
    ch2, ch_y2 = _sample_gauss(rng, 2000, 0.345, 0.365, 0.026, 0.034, angle_deg=12.0, clip_r=2.0)
    ch3, ch_y3 = _sample_gauss(rng, 420, 0.390, 0.378, 0.020, 0.014, angle_deg=-12.0, clip_r=2.4)
    chol_x = np.concatenate([ch1, ch2, ch3])
    chol_y = np.concatenate([ch_y1, ch_y2, ch_y3])

    # Group B: B lymphocyte equivalent -> 中枢调控群
    # Upper B cell lobe (sky blue)
    bu1, bu_y1 = _sample_ellipse(rng, 3800, 0.468, 0.598, 0.026, 0.026, angle_deg=15.0, radial_power=0.52, noise=0.07)
    bu2, bu_y2 = _sample_gauss(rng, 1300, 0.460, 0.620, 0.017, 0.015, angle_deg=-20.0, clip_r=2.0)
    bu_x = np.concatenate([bu1, bu2])
    bu_y = np.concatenate([bu_y1, bu_y2])

    # Plasma cell (lower-left sky blue lobe)
    pl1, pl_y1 = _sample_ellipse(rng, 4200, 0.428, 0.508, 0.028, 0.034, angle_deg=-28.0, radial_power=0.52, noise=0.07)
    pl2, pl_y2 = _sample_gauss(rng, 1000, 0.410, 0.492, 0.016, 0.018, angle_deg=-20.0, clip_r=2.0)
    pl_x = np.concatenate([pl1, pl2])
    pl_y = np.concatenate([pl_y1, pl_y2])

    # Lower-right B cell belly (very soft pale ice-blue)
    bl1, bl_y1 = _sample_ellipse(rng, 5800, 0.500, 0.528, 0.036, 0.048, angle_deg=10.0, radial_power=0.49, noise=0.06)
    bl2, bl_y2 = _sample_ellipse(rng, 2600, 0.482, 0.558, 0.026, 0.035, angle_deg=-15.0, radial_power=0.52, noise=0.06)
    bl_x = np.concatenate([bl1, bl2])
    bl_y = np.concatenate([bl_y1, bl_y2])

    # Mast cell (small dark brown speck cluster, no outline)
    ma1, ma_y1 = _sample_ellipse(rng, 820, 0.594, 0.570, 0.024, 0.008, angle_deg=-20.0, radial_power=0.52, noise=0.12)
    ma2, ma_y2 = _sample_gauss(rng, 260, 0.582, 0.578, 0.010, 0.007, angle_deg=-15.0, clip_r=2.2)
    mast_x = np.concatenate([ma1, ma2])
    mast_y = np.concatenate([ma_y1, ma_y2])

    # Group C: T and NK equivalent -> 协同响应簇群
    # Circulating NK/NKT (blush pink left lobe)
    cn1, cn_y1 = _sample_ellipse(rng, 12500, 0.522, 0.788, 0.080, 0.110, angle_deg=26.0, radial_power=0.49, noise=0.04)
    cn2, cn_y2 = _sample_ellipse(rng, 5200, 0.556, 0.752, 0.066, 0.070, angle_deg=12.0, radial_power=0.50, noise=0.04)
    cn_x = np.concatenate([cn1, cn2])
    cn_y = np.concatenate([cn_y1, cn_y2])

    # Resident NK (magenta curved top-right cap)
    rn1, rn_y1 = _sample_ellipse(rng, 9200, 0.648, 0.880, 0.080, 0.048, angle_deg=-26.0, radial_power=0.47, noise=0.045)
    rn2, rn_y2 = _sample_ellipse(rng, 4000, 0.602, 0.902, 0.046, 0.036, angle_deg=-18.0, radial_power=0.50, noise=0.05)
    rn3, rn_y3 = _sample_ellipse(rng, 3000, 0.688, 0.848, 0.042, 0.038, angle_deg=-15.0, radial_power=0.50, noise=0.05)
    rn_x = np.concatenate([rn1, rn2, rn3])
    rn_y = np.concatenate([rn_y1, rn_y2, rn_y3])

    # T cell (large soft lilac-pink right/lower heart lobe)
    tc1, tc_y1 = _sample_ellipse(rng, 22000, 0.696, 0.692, 0.122, 0.106, angle_deg=18.0, radial_power=0.48, noise=0.035)
    tc2, tc_y2 = _sample_ellipse(rng, 11500, 0.628, 0.728, 0.084, 0.090, angle_deg=-15.0, radial_power=0.49, noise=0.035)
    tc3, tc_y3 = _sample_ellipse(rng, 8200, 0.746, 0.726, 0.070, 0.064, angle_deg=-12.0, radial_power=0.50, noise=0.04)
    tc4, tc_y4 = _sample_ellipse(rng, 5800, 0.652, 0.630, 0.062, 0.046, angle_deg=10.0, radial_power=0.50, noise=0.04)
    tc_x = np.concatenate([tc1, tc2, tc3, tc4])
    tc_y = np.concatenate([tc_y1, tc_y2, tc_y3, tc_y4])

    # Group D: Myeloid cell equivalent -> 动态演进簇群
    # DC (butter yellow vertical crescent + upper-left thumb)
    dc1, dc_y1 = _sample_ellipse(rng, 11500, 0.652, 0.425, 0.056, 0.076, angle_deg=12.0, radial_power=0.49, noise=0.04)
    dc2, dc_y2 = _sample_ellipse(rng, 4000, 0.608, 0.498, 0.028, 0.030, angle_deg=35.0, radial_power=0.50, noise=0.05)
    dc3, dc_y3 = _sample_ellipse(rng, 4000, 0.692, 0.398, 0.038, 0.052, angle_deg=-10.0, radial_power=0.50, noise=0.05)
    dc_x = np.concatenate([dc1, dc2, dc3])
    dc_y = np.concatenate([dc_y1, dc_y2, dc_y3])

    # LAM (soft peach-salmon bridge between DC and KC)
    lm1, lm_y1 = _sample_ellipse(rng, 11500, 0.772, 0.428, 0.060, 0.084, angle_deg=-14.0, radial_power=0.49, noise=0.04)
    lm2, lm_y2 = _sample_ellipse(rng, 4000, 0.742, 0.486, 0.038, 0.040, angle_deg=-30.0, radial_power=0.50, noise=0.05)
    lm3, lm_y3 = _sample_ellipse(rng, 3400, 0.790, 0.388, 0.044, 0.040, angle_deg=8.0, radial_power=0.50, noise=0.05)
    lam_x = np.concatenate([lm1, lm2, lm3])
    lam_y = np.concatenate([lm_y1, lm_y2, lm_y3])

    # KC (deep brick-red large rightmost egg lobe)
    kc1, kc_y1 = _sample_ellipse(rng, 18500, 0.874, 0.448, 0.070, 0.090, angle_deg=18.0, radial_power=0.48, noise=0.05)
    kc2, kc_y2 = _sample_ellipse(rng, 5200, 0.828, 0.488, 0.040, 0.042, angle_deg=-18.0, radial_power=0.50, noise=0.06)
    kc3, kc_y3 = _sample_gauss(rng, 1800, 0.865, 0.442, 0.046, 0.062, angle_deg=16.0, clip_r=2.0)
    kc_x = np.concatenate([kc1, kc2, kc3])
    kc_y = np.concatenate([kc_y1, kc_y2, kc_y3])

    # Monocyte (ochre-gold bottom-left bean + neck bridge to DC)
    mo1, mo_y1 = _sample_ellipse(rng, 10000, 0.556, 0.332, 0.064, 0.044, angle_deg=8.0, radial_power=0.49, noise=0.05)
    mo2, mo_y2 = _sample_ellipse(rng, 3200, 0.620, 0.312, 0.032, 0.034, angle_deg=-20.0, radial_power=0.50, noise=0.05)
    mo3, mo_y3 = _sample_ellipse(rng, 2200, 0.602, 0.365, 0.028, 0.028, angle_deg=25.0, radial_power=0.52, noise=0.05)
    mo_x = np.concatenate([mo1, mo2, mo3])
    mo_y = np.concatenate([mo_y1, mo_y2, mo_y3])

    # Sparse bridging spray dots between T cell / Myeloid / KC like real UMAP
    sp_x, sp_y = _sample_gauss(rng, 280, 0.72, 0.545, 0.06, 0.03, angle_deg=20.0, clip_r=2.2)

    # Group E: Neutrophil equivalent -> 外围瞬态簇 (no dashed contour)
    ne1, ne_y1 = _sample_ellipse(rng, 12500, 0.518, 0.165, 0.070, 0.064, angle_deg=-10.0, radial_power=0.50, noise=0.05)
    ne2, ne_y2 = _sample_gauss(rng, 3000, 0.516, 0.215, 0.034, 0.034, angle_deg=15.0, clip_r=2.1)
    ne3, ne_y3 = _sample_gauss(rng, 520, 0.538, 0.258, 0.018, 0.025, angle_deg=-18.0, clip_r=2.4)
    neut_x = np.concatenate([ne1, ne2, ne3])
    neut_y = np.concatenate([ne_y1, ne_y2, ne_y3])

    # ------------------------------------------------------------------
    # 2. Render clusters in carefully layered z-order
    # ------------------------------------------------------------------
    def _plot_pts(x, y, hex_col, s=0.68, alpha=0.80, spread=0.030, dark_bias=0.0, z=5):
        cols = _tint_points(rng, hex_col, len(x), spread=spread, dark_bias=dark_bias)
        ax.scatter(x, y, s=s, c=cols, alpha=alpha, edgecolors="none", linewidths=0, rasterized=True, zorder=z)

    # Neutrophil (soft dusty mauve-gray)
    _plot_pts(neut_x, neut_y, colors["neutrophil"], s=0.72, alpha=0.78, spread=0.025, z=3)

    # Group A: Hepatic CD45-
    _plot_pts(lsec_x, lsec_y, colors["lsec"], s=0.68, alpha=0.76, spread=0.040, dark_bias=-0.01, z=4)
    _plot_pts(cec_x, cec_y, colors["central_ec"], s=0.68, alpha=0.74, spread=0.035, z=5)
    _plot_pts(pec_x, pec_y, colors["portal_ec"], s=0.74, alpha=0.84, spread=0.038, z=7)
    _plot_pts(hsc_x, hsc_y, colors["hsc"], s=0.74, alpha=0.84, spread=0.038, z=7)
    _plot_pts(hep_x, hep_y, colors["hepatocyte"], s=0.70, alpha=0.84, spread=0.042, dark_bias=-0.012, z=6)
    _plot_pts(chol_x, chol_y, colors["cholangiocyte"], s=0.74, alpha=0.86, spread=0.048, dark_bias=-0.01, z=7)

    # Group B: B lymphocyte
    _plot_pts(bl_x, bl_y, colors["b_lower"], s=0.68, alpha=0.82, spread=0.020, z=4)
    _plot_pts(bu_x, bu_y, colors["b_upper"], s=0.72, alpha=0.84, spread=0.032, z=6)
    _plot_pts(pl_x, pl_y, colors["plasma"], s=0.72, alpha=0.84, spread=0.032, z=6)

    # Mast cell
    _plot_pts(mast_x, mast_y, colors["mast"], s=0.82, alpha=0.84, spread=0.055, z=8)

    # Group C: T and NK (Circulating NK slightly behind T cell edge, Resident NK rich cap on top)
    _plot_pts(cn_x, cn_y, colors["circ_nk"], s=0.68, alpha=0.80, spread=0.018, z=5)
    _plot_pts(tc_x, tc_y, colors["t_cell"], s=0.68, alpha=0.82, spread=0.016, z=6)
    _plot_pts(rn_x, rn_y, colors["resident_nk"], s=0.72, alpha=0.86, spread=0.028, z=7)

    # Group D: Myeloid (soft layering DC -> LAM -> KC + Monocyte + sparse spray)
    _plot_pts(sp_x, sp_y, colors["lam"], s=0.58, alpha=0.56, spread=0.038, z=3)
    _plot_pts(mo_x, mo_y, colors["monocyte"], s=0.72, alpha=0.82, spread=0.030, z=5)
    _plot_pts(dc_x, dc_y, colors["dc"], s=0.70, alpha=0.84, spread=0.022, z=6)
    _plot_pts(lam_x, lam_y, colors["lam"], s=0.70, alpha=0.82, spread=0.024, z=7)
    _plot_pts(kc_x, kc_y, colors["kc"], s=0.74, alpha=0.86, spread=0.038, dark_bias=-0.015, z=8)

    # ------------------------------------------------------------------
    # 3. Draw smooth organic dashed boundary contours around 4 supergroups
    # ------------------------------------------------------------------
    # Group A contour (tight organic fit enclosing Hepatocyte, EC, HSC, Cholangiocyte)
    ga_x = np.concatenate([hep_x, lsec_x, cec_x, pec_x, hsc_x, chol_x])
    ga_y = np.concatenate([hep_y, lsec_y, cec_y, pec_y, hsc_y, chol_y])
    _draw_group_contour(
        ax, ga_x, ga_y,
        bins=240, sigma=3.1, level=0.22, lw=1.08, dashes=(2.3, 2.0),
        extra_blobs=[
            (0.242, 0.565, 0.042, 0.068, 0.65),  # smoothly bridge Hepatocyte waist to EC
            (0.278, 0.445, 0.042, 0.046, 0.60),  # smoothly connect HSC down to Cholangiocyte
        ],
    )

    # Group B contour (tight butterfly contour around B cell + Plasma cell)
    gb_x = np.concatenate([bl_x, bu_x, pl_x])
    gb_y = np.concatenate([bl_y, bu_y, pl_y])
    _draw_group_contour(ax, gb_x, gb_y, bins=240, sigma=2.8, level=0.26, lw=1.08, dashes=(2.3, 2.0))

    # Group C contour (tight clover/heart contour around T and NK with crisp right notch)
    gc_x = np.concatenate([cn_x, rn_x, tc_x])
    gc_y = np.concatenate([cn_y, rn_y, tc_y])
    _draw_group_contour(ax, gc_x, gc_y, bins=240, sigma=3.0, level=0.24, lw=1.08, dashes=(2.3, 2.0))

    # Group D contour (tight organic contour around DC, LAM, KC, Monocyte with crisp bottom notch)
    gd_x = np.concatenate([dc_x, lam_x, kc_x, mo_x])
    gd_y = np.concatenate([dc_y, lam_y, kc_y, mo_y])
    _draw_group_contour(ax, gd_x, gd_y, bins=240, sigma=2.9, level=0.25, lw=1.08, dashes=(2.3, 2.0))

    # ------------------------------------------------------------------
    # 4. Panel label, sanitized Chinese supergroup & cluster labels
    # ------------------------------------------------------------------
    ax.text(0.082, 0.946, "c", fontsize=17.5, fontweight="bold", color="#000000", ha="center", va="center", zorder=30)

    # Major supergroup labels (outside contours)
    sg_kw = dict(fontsize=11.6, fontweight="normal", color="#111111", ha="center", va="center", zorder=30)
    ax.text(0.195, 0.816, "基础结构簇群", **sg_kw)
    ax.text(0.840, 0.858, "协同响应簇群", **sg_kw)
    ax.text(0.454, 0.415, "中枢调控群", **sg_kw)
    ax.text(0.795, 0.258, "动态演进簇群", **sg_kw)

    # Cluster labels (clean sanitized terminology, subtle white halo over dark clusters)
    cl_kw = dict(fontsize=9.2, color="#191919", ha="center", va="center", zorder=30)
    halo = [withStroke(linewidth=2.0, foreground="#FFFFFFAA")]

    # Group A
    ax.text(0.302, 0.706, "边界节点群", **cl_kw)
    ax.text(0.338, 0.642, "中心通道群", **cl_kw)
    ax.text(0.344, 0.578, "输入通道群", **cl_kw)
    ax.text(0.160, 0.562, "主体单元群", path_effects=halo, **cl_kw)
    ax.text(0.306, 0.506, "支撑节点群", path_effects=halo, **cl_kw)
    ax.text(0.342, 0.376, "输出导流群", path_effects=halo, **cl_kw)

    # Group B
    ax.text(0.428, 0.508, "激发态簇", **cl_kw)
    ax.text(0.508, 0.532, "基态簇", **cl_kw)

    # Mast cell
    ax.text(0.598, 0.576, "离散触发簇", path_effects=halo, **cl_kw)

    # Group C
    ax.text(0.646, 0.878, "常驻响应簇", path_effects=halo, **cl_kw)
    ax.text(0.505, 0.782, "流转响应簇", **cl_kw)
    ax.text(0.654, 0.722, "主导调控簇", **cl_kw)

    # Group D
    ax.text(0.642, 0.422, "感知信号簇", **cl_kw)
    ax.text(0.764, 0.415, "过渡状态簇", **cl_kw)
    ax.text(0.878, 0.448, "终态稳固簇", path_effects=halo, **cl_kw)
    ax.text(0.556, 0.332, "前驱迁移簇", **cl_kw)

    # Standalone bottom cluster
    ax.text(0.518, 0.155, "外围瞬态簇", **cl_kw)

    # Bottom-right total sample count
    ax.text(0.792, 0.152, "540,216 个样本", fontsize=11.6, color="#111111", ha="center", va="center", zorder=30)

    # ------------------------------------------------------------------
    # 5. Bottom-left L-shaped UMAP1 / UMAP2 coordinate arrows
    # ------------------------------------------------------------------
    ax_color = "#8C8C8C"
    origin_x, origin_y = 0.068, 0.070
    ax_len = 0.092
    ax.annotate(
        "",
        xy=(origin_x + ax_len, origin_y),
        xytext=(origin_x, origin_y),
        arrowprops=dict(arrowstyle="-|>", color=ax_color, lw=1.05, mutation_scale=9.5, shrinkA=0, shrinkB=0),
        zorder=25,
    )
    ax.annotate(
        "",
        xy=(origin_x, origin_y + ax_len),
        xytext=(origin_x, origin_y),
        arrowprops=dict(arrowstyle="-|>", color=ax_color, lw=1.05, mutation_scale=9.5, shrinkA=0, shrinkB=0),
        zorder=25,
    )
    ax.text(origin_x + ax_len * 0.48, origin_y - 0.020, "UMAP1", fontsize=10.5, color="#8C8C8C", ha="center", va="center", zorder=25)
    ax.text(origin_x - 0.020, origin_y + ax_len * 0.48, "UMAP2", fontsize=10.5, color="#8C8C8C", ha="center", va="center", rotation=90, zorder=25)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
