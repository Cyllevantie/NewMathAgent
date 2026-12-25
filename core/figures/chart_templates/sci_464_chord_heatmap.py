# -*- coding: utf-8 -*-
"""1:1 pure-code Matplotlib replication of Nat Cell Biol Fig 4 (d00464).

Chinese-localized and domain-desensitized spatial multi-modal atlas combining:
  a: 3D-shaded translucent volumetric structure with focal region zoom inset
  b: UMAP embedding + 2x2 spatial slice cluster maps with yellow zoom windows
  c: Grouped dot plot (36 indicators x 5 states) with size/color legends
  d: Functional module pie-chart network graph with node-size & state legends
  e: Trajectory progression scatter with skeleton tree & directional arrows
  f: Circos-style chord interaction ring with translucent Bezier ribbons
  g: Multi-domain spatial field gallery (light metabolite-like maps + dark field tiles)
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import (
    Circle,
    FancyArrowPatch,
    FancyBboxPatch,
    PathPatch,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# ---------------------------------------------------------------------------
# Color & theme management (strict reference defaults + env recolor hook)
# ---------------------------------------------------------------------------
_PALETTE_ENV = bool(
    os.environ.get("NMA_FIG_PALETTE", "").strip()
    or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
)
_CMAP_ENV = os.environ.get("NMA_FIG_CMAP", "").strip()

# Reference exact cluster colors (5 states)
# [簇群-1 (bright green), 簇群-2 (dark green), 前体态 (teal), 间质态 (blue), 离散态 (pink)]
DEFAULT_GROUP_COLORS = ["#39AA3A", "#1B7A3B", "#099BC0", "#136CB5", "#EEB0B3"]

if _PALETTE_ENV:
    _auto = get_palette("auto")
    GROUP_COLORS = [_auto[i % len(_auto)] for i in range(5)]
    ARROW_COLOR = _auto[3 % len(_auto)]
    ZOOM_BOX_COLOR = _auto[4 % len(_auto)]
    BG_RIGHT_BLUE = "#E3ECF3"
    BG_LEFT_LAV = "#E6E8EE"
else:
    GROUP_COLORS = list(DEFAULT_GROUP_COLORS)
    ARROW_COLOR = "#D62828"
    ZOOM_BOX_COLOR = "#E2BE42"
    BG_RIGHT_BLUE = "#DCEEF9"
    BG_LEFT_LAV = "#EAEAF2"

BG_GRAY = "#F4F4F4"
SLICE_GRAY = "#BDBDBE"
GROUP_NAMES = ["簇群-1", "簇群-2", "前体态", "间质态", "离散态"]

# Continuous colormaps
if _CMAP_ENV:
    _override_cmap = plt.get_cmap(_CMAP_ENV)
    CMAP_DOT = _override_cmap
    CMAP_PSEUDO = _override_cmap
    CMAP_LIGHT = _override_cmap
    CMAP_DARK = _override_cmap
else:
    CMAP_DOT = LinearSegmentedColormap.from_list(
        "dot_green", ["#EEF4EC", "#B8DFAC", "#6FC05B", "#2F9A29", "#1A721A"]
    )
    CMAP_PSEUDO = plt.get_cmap("plasma")
    CMAP_LIGHT = LinearSegmentedColormap.from_list(
        "spatial_light",
        ["#364B9A", "#578EC1", "#A8D5E5", "#F6E89F", "#F1A65A", "#DC5336", "#A51426"],
    )
    CMAP_DARK = LinearSegmentedColormap.from_list(
        "spatial_dark",
        ["#3C3080", "#4A499C", "#4277B5", "#60B5AD", "#C6DD73", "#F6B947", "#D8342A"],
    )


# ---------------------------------------------------------------------------
# Shared procedural C-shaped spatial slice mask generator
# ---------------------------------------------------------------------------
def _make_ellipse_field(X: np.ndarray, Y: np.ndarray, cx: float, cy: float,
                        rx: float, ry: float, angle: float = 0.0) -> np.ndarray:
    ca, sa = np.cos(angle), np.sin(angle)
    xr = ca * (X - cx) + sa * (Y - cy)
    yr = -sa * (X - cx) + ca * (Y - cy)
    return 1.0 - np.sqrt((xr / rx) ** 2 + (yr / ry) ** 2 + 1e-8)


def _smax(a: np.ndarray, b: np.ndarray, k: float = 0.14) -> np.ndarray:
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return a * (1.0 - h) + b * h + k * h * (1.0 - h)


def _smin(a: np.ndarray, b: np.ndarray, k: float = 0.08) -> np.ndarray:
    return -_smax(-a, -b, k=k)


def make_slice_mask(nx: int = 128, ny: int = 128, variant: int = 0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate the iconic curved C-shaped anatomical-like abstract mask + X,Y grids."""
    # Small shape variation per slice variant (for b: 1..4; for g: 0)
    rot_map = {0: 0.0, 1: -0.05, 2: 0.04, 3: -0.08, 4: 0.03}
    sx_map = {0: 1.0, 1: 1.04, 2: 0.96, 3: 1.06, 4: 0.98}
    sy_map = {0: 1.0, 1: 0.97, 2: 1.03, 3: 0.95, 4: 1.02}
    ang = rot_map.get(variant, 0.0)
    sx, sy = sx_map.get(variant, 1.0), sy_map.get(variant, 1.0)

    x = np.linspace(-0.92, 0.92, nx)
    y = np.linspace(-0.92, 0.92, ny)
    X0, Y0 = np.meshgrid(x, y)
    ca, sa = np.cos(ang), np.sin(ang)
    X = (ca * X0 + sa * Y0) / sx
    Y = (-sa * X0 + ca * Y0) / sy

    # Compose smooth C-shaped main outer arc from overlapping lobes
    d = _make_ellipse_field(X, Y, 0.02, 0.42, 0.62, 0.40, angle=0.18)          # top crown
    d = _smax(d, _make_ellipse_field(X, Y, 0.45, 0.02, 0.42, 0.56, angle=-0.12), 0.16)  # right spine
    d = _smax(d, _make_ellipse_field(X, Y, 0.25, -0.50, 0.48, 0.34, angle=0.25), 0.16)  # bottom curl
    d = _smax(d, _make_ellipse_field(X, Y, -0.22, -0.62, 0.34, 0.24, angle=-0.20), 0.14)  # lower tip
    d = _smax(d, _make_ellipse_field(X, Y, -0.44, 0.18, 0.36, 0.28, angle=0.38), 0.15)  # upper-left lobe
    d = _smax(d, _make_ellipse_field(X, Y, -0.32, -0.18, 0.30, 0.24, angle=-0.15), 0.12)  # mid-left core bulge

    # Carve outer concave bay on bottom-left (gives the iconic C silhouette)
    bay1 = _make_ellipse_field(X, Y, -0.66, -0.46, 0.42, 0.32, angle=0.30)
    d = _smin(d, -bay1 + 0.06, 0.08)
    bay2 = _make_ellipse_field(X, Y, -0.82, 0.02, 0.26, 0.26, angle=0.0)
    d = _smin(d, -bay2 + 0.05, 0.07)

    # Carve inner dark-free cavities (matching white voids inside the slice)
    if variant in (0, 1, 2, 3, 4):
        cav1 = _make_ellipse_field(X, Y, -0.05, 0.16, 0.24, 0.14, angle=-0.22)
        cav2 = _make_ellipse_field(X, Y, 0.12, -0.08, 0.13, 0.20, angle=0.32)
        cav3 = _make_ellipse_field(X, Y, 0.02, 0.56, 0.14, 0.07, angle=0.10)
        cav4 = _make_ellipse_field(X, Y, 0.34, -0.42, 0.11, 0.09, angle=0.4)
        # Keep focal cluster area around (-0.08..0.28, -0.25..0.10) filled nicely for b
        d_raw = d.copy()
        if variant == 0:
            cavs = _smax(cav1, cav2, 0.05)
            cavs = _smax(cavs, cav3, 0.04)
            cavs = _smax(cavs, cav4, 0.04)
            d = np.minimum(d, -cavs + 0.10)
        elif variant == 1:
            cavs = _smax(_make_ellipse_field(X, Y, 0.00, 0.28, 0.22, 0.12, -0.15),
                         _make_ellipse_field(X, Y, 0.28, -0.35, 0.15, 0.10, 0.3), 0.04)
            d = np.minimum(d, -cavs + 0.12)
        elif variant == 2:
            cavs = _smax(_make_ellipse_field(X, Y, -0.06, 0.34, 0.20, 0.10, 0.12),
                         _make_ellipse_field(X, Y, 0.32, -0.18, 0.12, 0.18, -0.2), 0.04)
            d = np.minimum(d, -cavs + 0.11)
        elif variant == 3:
            cavs = _smax(_make_ellipse_field(X, Y, -0.12, 0.22, 0.25, 0.12, -0.25),
                         _make_ellipse_field(X, Y, 0.22, -0.45, 0.16, 0.10, 0.2), 0.04)
            d = np.minimum(d, -cavs + 0.12)
        else:
            cavs = _smax(_make_ellipse_field(X, Y, 0.04, 0.26, 0.18, 0.11, -0.10),
                         _make_ellipse_field(X, Y, 0.30, 0.05, 0.12, 0.16, 0.15), 0.04)
            d = np.minimum(d, -cavs + 0.12)

    # Subtle curved slit matching outer dorsal layer in panel g
    if variant == 0:
        r_arc = np.sqrt((X - 0.02) ** 2 + (Y - 0.02) ** 2)
        ang_arc = np.arctan2(Y - 0.02, X - 0.02)
        slit = (np.abs(r_arc - 0.56) < 0.022) & (ang_arc > -0.75) & (ang_arc < 1.35)
        mask = (d > 0.06) & (~slit)
    else:
        mask = d > 0.06

    return mask, X, Y


# ---------------------------------------------------------------------------
# Panel A: 3D-shaded translucent volumetric structure + focal zoom inset
# ---------------------------------------------------------------------------
def draw_panel_a(fig: plt.Figure) -> None:
    ax = fig.add_axes([0.008, 0.785, 0.122, 0.200])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Render pseudo-3D translucent sculpture into an RGBA buffer
    H, W = 320, 260
    xs = np.linspace(-1.0, 1.0, W)
    ys = np.linspace(-1.15, 1.15, H)
    X, Y = np.meshgrid(xs, ys)
    rgba = np.ones((H, W, 4), dtype=float)
    rgba[:, :, :3] = 1.0

    # Outer translucent C-hull
    d_out = _make_ellipse_field(X, Y, -0.02, 0.38, 0.62, 0.52, angle=0.22)
    d_out = _smax(d_out, _make_ellipse_field(X, Y, 0.42, -0.08, 0.38, 0.58, angle=-0.08), 0.18)
    d_out = _smax(d_out, _make_ellipse_field(X, Y, 0.12, -0.60, 0.52, 0.34, angle=0.18), 0.18)
    d_out = _smax(d_out, _make_ellipse_field(X, Y, -0.25, -0.45, 0.36, 0.30, angle=-0.25), 0.16)
    d_out = _smax(d_out, _make_ellipse_field(X, Y, -0.38, 0.08, 0.42, 0.38, angle=0.35), 0.16)
    m_out = d_out > 0.05

    # Lighting from normal of outer shell
    gy, gx = np.gradient(np.maximum(d_out, 0))
    nz = 0.22
    norm = np.sqrt(gx ** 2 + gy ** 2 + nz ** 2)
    nx_v, ny_v, nz_v = -gx / norm, gy / norm, nz / norm
    light = np.clip(0.45 * nx_v + 0.55 * ny_v + 0.70 * nz_v, 0.0, 1.0)
    rim = np.clip(1.0 - nz_v, 0.0, 1.0) ** 1.6

    # Layer 1: translucent mauve/lavender outer cortex
    shell_col = np.array([0.62, 0.44, 0.72]) if not _PALETTE_ENV else np.array(matplotlib.colors.to_rgb(GROUP_COLORS[4])) * 0.85
    c_shell = shell_col[None, None, :] * (0.55 + 0.55 * light[:, :, None]) + 0.25 * rim[:, :, None]
    alpha_shell = np.where(m_out, np.clip(0.28 + 0.42 * rim + 0.18 * (1 - np.clip(d_out, 0, 1)), 0, 0.78), 0.0)
    rgba[:, :, :3] = rgba[:, :, :3] * (1 - alpha_shell[:, :, None]) + np.clip(c_shell, 0, 1) * alpha_shell[:, :, None]

    # Layer 2: inner magenta/rose arc tube (top-right curved cortex)
    d_arc = _make_ellipse_field(X, Y, 0.16, 0.36, 0.44, 0.32, angle=-0.30)
    d_arc = _smin(d_arc, -_make_ellipse_field(X, Y, 0.04, 0.26, 0.30, 0.22, -0.25) + 0.12, 0.08)
    m_arc = d_arc > 0.06
    arc_col = np.array([0.82, 0.45, 0.74]) if not _PALETTE_ENV else np.array(matplotlib.colors.to_rgb(GROUP_COLORS[0])) * 0.7 + 0.2
    alpha_arc = np.where(m_arc, 0.55, 0.0)
    rgba[:, :, :3] = rgba[:, :, :3] * (1 - alpha_arc[:, :, None]) + np.clip(arc_col[None, None, :] * (0.65 + 0.45 * light[:, :, None]), 0, 1) * alpha_arc[:, :, None]

    # Layer 3: blue-cyan interior chambers
    d_blu = _make_ellipse_field(X, Y, 0.30, -0.05, 0.22, 0.42, angle=-0.10)
    d_blu = _smax(d_blu, _make_ellipse_field(X, Y, -0.10, -0.52, 0.30, 0.20, angle=0.15), 0.08)
    m_blu = d_blu > 0.06
    blu_col = np.array(matplotlib.colors.to_rgb(GROUP_COLORS[3]))
    alpha_blu = np.where(m_blu, 0.60, 0.0)
    rgba[:, :, :3] = rgba[:, :, :3] * (1 - alpha_blu[:, :, None]) + np.clip(blu_col[None, None, :] * (0.60 + 0.50 * light[:, :, None]), 0, 1) * alpha_blu[:, :, None]

    # Layer 4: warm ochre/cream inner ring
    d_yel = _make_ellipse_field(X, Y, -0.28, 0.16, 0.24, 0.24, angle=0.25)
    m_yel = d_yel > 0.08
    yel_col = np.array([0.88, 0.80, 0.46])
    alpha_yel = np.where(m_yel, 0.55, 0.0)
    rgba[:, :, :3] = rgba[:, :, :3] * (1 - alpha_yel[:, :, None]) + np.clip(yel_col[None, None, :] * (0.65 + 0.45 * light[:, :, None]), 0, 1) * alpha_yel[:, :, None]

    # Layer 5: focal dark green 3D lobe (target core domain)
    d_core = _make_ellipse_field(X, Y, 0.05, -0.08, 0.22, 0.15, angle=0.15)
    d_core = _smax(d_core, _make_ellipse_field(X, Y, -0.08, -0.18, 0.16, 0.12, angle=-0.3), 0.07)
    m_core = d_core > 0.06
    core_gy, core_gx = np.gradient(np.maximum(d_core, 0))
    cn = np.sqrt(core_gx ** 2 + core_gy ** 2 + 0.12 ** 2)
    cl = np.clip(-0.4 * core_gx / cn + 0.55 * core_gy / cn + 0.72 * 0.12 / cn, 0.0, 1.0)
    core_col = np.array(matplotlib.colors.to_rgb(GROUP_COLORS[1]))
    rgba[:, :, :3] = np.where(
        m_core[:, :, None],
        np.clip(core_col[None, None, :] * (0.35 + 0.90 * cl[:, :, None]) + 0.08 * (cl[:, :, None] ** 3), 0, 1),
        rgba[:, :, :3],
    )

    # Subtle outer outline curve for crispness
    ax.imshow(rgba, origin="lower", extent=[0.04, 0.96, 0.34, 0.96], aspect="auto")

    # Black zoom rectangle around the core green domain
    zx, zy, zw, zh = 0.36, 0.56, 0.34, 0.15
    ax.add_patch(Rectangle((zx, zy), zw, zh, fill=False, ec="#111111", lw=1.2, zorder=5))
    # Connector lines down to inset box
    bx, by, bw, bh = 0.08, 0.015, 0.84, 0.27
    ax.plot([zx, bx], [zy, by + bh], color="#111111", lw=1.1, zorder=4)
    ax.plot([zx + zw, bx + bw], [zy, by + bh], color="#111111", lw=1.1, zorder=4)
    ax.add_patch(Rectangle((bx, by), bw, bh, fill=True, fc="#FFFFFF", ec="#111111", lw=1.2, zorder=3))

    # Zoomed 3D-shaded organic dark green lobe inside inset
    Hz, Wz = 160, 260
    xz = np.linspace(-1.0, 1.0, Wz)
    yz = np.linspace(-0.7, 0.7, Hz)
    Xz, Yz = np.meshgrid(xz, yz)
    dz = _make_ellipse_field(Xz, Yz, -0.05, 0.02, 0.62, 0.36, angle=0.14)
    dz = _smax(dz, _make_ellipse_field(Xz, Yz, 0.42, -0.10, 0.36, 0.26, angle=-0.35), 0.14)
    dz = _smax(dz, _make_ellipse_field(Xz, Yz, -0.45, -0.14, 0.34, 0.22, angle=0.45), 0.14)
    dz = _smax(dz, _make_ellipse_field(Xz, Yz, 0.08, 0.30, 0.28, 0.18, angle=-0.10), 0.12)
    dz = _smin(dz, -_make_ellipse_field(Xz, Yz, 0.18, -0.36, 0.28, 0.18, 0.1) + 0.08, 0.08)
    mz = dz > 0.05
    zgy, zgx = np.gradient(gaussian_filter(np.maximum(dz, 0), sigma=1.6))
    zn = np.sqrt(zgx ** 2 + zgy ** 2 + 0.09 ** 2)
    z_nx, z_ny, z_nz = -zgx / zn, zgy / zn, 0.09 / zn
    diff = np.clip(0.35 * z_nx + 0.60 * z_ny + 0.72 * z_nz, 0.0, 1.0)
    spec = np.clip(0.25 * z_nx + 0.48 * z_ny + 0.84 * z_nz, 0.0, 1.0) ** 10
    zbuf = np.ones((Hz, Wz, 3), dtype=float)
    base = core_col * 0.68
    zbuf[mz] = np.clip(base * (0.28 + 1.08 * diff[mz, None]) + 0.32 * spec[mz, None], 0.0, 1.0)
    ax.imshow(zbuf, origin="lower", extent=[bx + 0.02, bx + bw - 0.02, by + 0.02, by + bh - 0.02], aspect="auto", zorder=4)
    ax.text(bx + bw / 2, by + bh - 0.015, "核心域", ha="center", va="top", fontsize=7.8, fontweight="bold", color="#1A1A1A", zorder=6)


# ---------------------------------------------------------------------------
# Panel B: UMAP scatter + 2x2 spatial slices with zoom boxes
# ---------------------------------------------------------------------------
def draw_panel_b(fig: plt.Figure) -> None:
    rng = np.random.default_rng(42)

    # --- Left: UMAP scatter ---
    ax_u = fig.add_axes([0.145, 0.805, 0.145, 0.170])
    # Construct iconic boomerang / L-shape clusters
    # Group 0 (bright green): left-bottom arm extending down-left
    n0 = 260
    t0 = rng.uniform(0, 1, n0)
    x0 = -0.35 - 0.70 * t0 + rng.normal(0, 0.06, n0)
    y0 = 0.08 - 0.58 * t0 + rng.normal(0, 0.055, n0)
    # Group 1 (dark green): core vertical ridge
    n1 = 680
    t1 = rng.beta(1.8, 1.5, n1)
    x1 = -0.18 + 0.25 * (t1 - 0.5) + rng.normal(0, 0.065, n1)
    y1 = -0.05 + 0.88 * t1 + rng.normal(0, 0.06, n1)
    # Group 2 (teal): upper-left cap & diagonal wing
    n2 = 420
    t2 = rng.uniform(0, 1, n2)
    x2 = -0.95 + 0.92 * t2 + rng.normal(0, 0.09, n2)
    y2 = 0.35 + 0.36 * t2 + rng.normal(0, 0.11, n2)
    # Group 3 (blue): right-side body next to dark green
    n3 = 520
    t3 = rng.uniform(0, 1, n3)
    x3 = 0.06 + 0.22 * np.sin(t3 * 2.5) + rng.normal(0, 0.075, n3)
    y3 = -0.26 + 0.75 * t3 + rng.normal(0, 0.09, n3)
    # Group 4 (pink): narrow sweeping tail curving down-right
    n4 = 240
    t4 = rng.beta(1.1, 1.3, n4)
    x4 = 0.22 + 0.58 * t4 + rng.normal(0, 0.045 + 0.035 * t4, n4)
    y4 = -0.22 - 1.15 * t4 + 0.15 * np.sin(t4 * 4.0) + rng.normal(0, 0.05, n4)

    for grp_idx, (gx, gy, sz) in enumerate(
        [(x0, y0, 3.8), (x1, y1, 3.8), (x2, y2, 3.8), (x3, y3, 3.8), (x4, y4, 3.8)]
    ):
        ax_u.scatter(gx, gy, s=sz, c=GROUP_COLORS[grp_idx], lw=0, alpha=0.92, rasterized=True)

    ax_u.set_xlim(-1.25, 1.00)
    ax_u.set_ylim(-1.45, 0.98)
    ax_u.axis("off")

    # Top horizontal arrow (UMAP1) & left vertical arrow (UMAP2)
    ax_u.annotate("", xy=(0.88, 0.96), xytext=(-0.92, 0.96),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.4, mutation_scale=11),
                  annotation_clip=False)
    ax_u.text(-0.02, 1.02, "UMAP1", ha="center", va="bottom", fontsize=8.0, color="#111111")
    ax_u.annotate("", xy=(-1.23, 0.78), xytext=(-1.23, -0.58),
                  arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.4, mutation_scale=11),
                  annotation_clip=False)
    ax_u.text(-1.29, 0.10, "UMAP2", ha="right", va="center", rotation=90, fontsize=8.0, color="#111111")

    # Legend below UMAP
    ax_leg = fig.add_axes([0.140, 0.742, 0.165, 0.068])
    ax_leg.axis("off")
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    for i, name in enumerate(GROUP_NAMES):
        yy = 0.88 - i * 0.205
        ax_leg.scatter([0.07], [yy], s=22, c=GROUP_COLORS[i], lw=0)
        ax_leg.text(0.15, yy, name, ha="left", va="center", fontsize=7.4, color="#222222")

    # --- Right: 2x2 Spatial slices (切片_3..切片_6) ---
    slice_specs = [
        ("切片_3", 1, [0.312, 0.868, 0.246, 0.112], (0.04, -0.02)),
        ("切片_4", 2, [0.568, 0.868, 0.246, 0.112], (-0.02, -0.06)),
        ("切片_5", 3, [0.312, 0.744, 0.246, 0.112], (0.02, 0.02)),
        ("切片_6", 4, [0.568, 0.744, 0.246, 0.112], (-0.04, -0.04)),
    ]

    for sidx, (title, variant, rect, (cx, cy)) in enumerate(slice_specs):
        ax_s = fig.add_axes(rect)
        ax_s.set_xlim(0, 2.08)
        ax_s.set_ylim(0, 1.0)
        ax_s.axis("off")

        mask, X, Y = make_slice_mask(nx=96, ny=96, variant=variant)
        # Assign discrete cluster colors inside a localized region around (cx, cy)
        img = np.ones((96, 96, 3), dtype=float)
        gray_rgb = np.array(matplotlib.colors.to_rgb(SLICE_GRAY))
        img[mask] = gray_rgb

        # Build cluster sub-patches mimicking spatial organization
        r_loc = np.sqrt((X - cx) ** 2 + (Y - cy) ** 2)
        noise = gaussian_filter(rng.normal(0, 1, (96, 96)), sigma=1.1)
        g_rgb = [np.array(matplotlib.colors.to_rgb(c)) for c in GROUP_COLORS]

        if variant in (1, 2, 4):
            m_dark = mask & (r_loc + 0.06 * noise < 0.19) & (X > cx - 0.14)
            m_bright = mask & (r_loc + 0.06 * noise < 0.14) & (X < cx + 0.04) & (Y < cy + 0.02)
            m_teal = mask & (np.sqrt((X - (cx - 0.06)) ** 2 + (Y - (cy + 0.16)) ** 2) + 0.05 * noise < 0.11)
            m_blue = mask & (np.sqrt((X - (cx + 0.05)) ** 2 + (Y - (cy + 0.08)) ** 2) + 0.06 * noise < 0.13)
            m_pink = mask & (np.sqrt((X - (cx + 0.14)) ** 2 + (Y - (cy + 0.02)) ** 2) + 0.04 * noise < 0.09)
            img[m_blue] = g_rgb[3]
            img[m_teal] = g_rgb[2]
            img[m_pink] = g_rgb[4]
            img[m_dark] = g_rgb[1]
            img[m_bright] = g_rgb[0]
        else:
            # Variant 3 has two separated blue/teal clusters + lower green patch
            m_teal = mask & (np.sqrt((X - (cx - 0.04)) ** 2 + (Y - (cy + 0.14)) ** 2) + 0.05 * noise < 0.13)
            m_blue = mask & (np.sqrt((X - (cx + 0.06)) ** 2 + (Y - (cy + 0.05)) ** 2) + 0.05 * noise < 0.11)
            m_green = mask & (np.sqrt((X - (cx + 0.03)) ** 2 + (Y - (cy - 0.28)) ** 2) + 0.05 * noise < 0.11)
            img[m_blue] = g_rgb[3]
            img[m_teal] = g_rgb[2]
            img[m_green] = g_rgb[0]

        # Plot full silhouette on left half [0.02, 0.98]
        ax_s.imshow(img, origin="lower", extent=[0.02, 0.98, 0.02, 0.96], interpolation="nearest")
        ax_s.text(0.06, 0.94, title, ha="left", va="top", fontsize=8.0, color="#222222")
        # Small red scale bar bottom-right of whole slice
        ax_s.add_patch(Rectangle((0.83, 0.05), 0.11, 0.025, fc="#D62828", ec="none"))

        # Yellow zoom box in data coords of left image
        zx0, zy0, zsz = 0.34, 0.27, 0.36
        ax_s.add_patch(Rectangle((zx0, zy0), zsz, zsz, fill=False, ec=ZOOM_BOX_COLOR, lw=1.1, zorder=5))

        # Connector lines to right zoomed inset [1.06, 2.02]
        rx0, ry0, rsz = 1.07, 0.02, 0.94
        ax_s.plot([zx0 + zsz, rx0], [zy0 + zsz, ry0 + rsz], color=ZOOM_BOX_COLOR, ls="--", lw=0.85, zorder=4)
        ax_s.plot([zx0 + zsz, rx0], [zy0, ry0], color=ZOOM_BOX_COLOR, ls="--", lw=0.85, zorder=4)

        # Zoomed crop of img
        c0 = int((zx0 - 0.02) / 0.96 * 96)
        c1 = int((zx0 + zsz - 0.02) / 0.96 * 96)
        r0 = int((zy0 - 0.02) / 0.94 * 96)
        r1 = int((zy0 + zsz - 0.02) / 0.94 * 96)
        crop = img[max(0, r0):min(96, r1), max(0, c0):min(96, c1)]
        ax_s.imshow(crop, origin="lower", extent=[rx0, rx0 + rsz, ry0, ry0 + rsz], interpolation="nearest")
        ax_s.add_patch(Rectangle((rx0, ry0), rsz, rsz, fill=False, ec="#CCCCCC", lw=0.6, zorder=5))
        # Large red scale bar inside zoomed view
        ax_s.add_patch(Rectangle((rx0 + rsz - 0.30, ry0 + 0.03), 0.26, 0.028, fc="#D62828", ec="none", zorder=6))


# ---------------------------------------------------------------------------
# Panel C: Grouped indicator dot plot (36 rows x 5 states)
# ---------------------------------------------------------------------------
def draw_panel_c(fig: plt.Figure) -> None:
    rng = np.random.default_rng(101)
    n_rows = 36
    n_cols = 5

    # Row group membership: top 18 (grp 1 dark green), next 4 (grp 2 teal),
    # next 8 (grp 3 blue), bottom 6 (grp 4 pink)
    row_groups = [1] * 18 + [2] * 4 + [3] * 8 + [4] * 6
    row_labels = [f"特征-{i + 1:02d}" for i in range(n_rows)]

    # Generate realistic block-diagonal mean & percentage matrices
    pct = rng.uniform(5, 32, (n_rows, n_cols))
    avg = rng.uniform(-0.85, 0.15, (n_rows, n_cols))
    for i, g in enumerate(row_groups):
        if g == 1:  # shared by grp 0 and grp 1 (cluster-1 & cluster-2)
            pct[i, 0] = rng.uniform(55, 98)
            pct[i, 1] = rng.uniform(45, 95)
            avg[i, 0] = rng.uniform(0.55, 1.35)
            avg[i, 1] = rng.uniform(0.35, 1.25)
            if i < 6:
                pct[i, 2] = rng.uniform(25, 65)
                avg[i, 2] = rng.uniform(-0.1, 0.65)
        elif g == 2:
            pct[i, 2] = rng.uniform(62, 99)
            avg[i, 2] = rng.uniform(0.70, 1.45)
        elif g == 3:
            pct[i, 3] = rng.uniform(58, 98)
            avg[i, 3] = rng.uniform(0.75, 1.45)
        else:
            pct[i, 4] = rng.uniform(68, 99)
            avg[i, 4] = rng.uniform(0.85, 1.50)

    ax = fig.add_axes([0.900, 0.630, 0.088, 0.350])
    norm = Normalize(vmin=-1.0, vmax=1.2)
    for r in range(n_rows):
        y = n_rows - 1 - r
        for c in range(n_cols):
            val = avg[r, c]
            sz = (pct[r, c] / 100.0) * 76.0 + 3.0
            ax.scatter([c], [y], s=sz, c=[CMAP_DOT(norm(val))], ec="none", zorder=3)

    # Colored vertical group bar on left edge of dot matrix
    y_cursor = n_rows - 0.5
    for g_id, count in [(1, 18), (2, 4), (3, 8), (4, 6)]:
        ax.add_patch(Rectangle((-0.68, y_cursor - count), 0.17, count,
                               fc=GROUP_COLORS[g_id], ec="none", clip_on=False))
        y_cursor -= count

    ax.set_xlim(-0.55, n_cols - 0.45)
    ax.set_ylim(-0.6, n_rows - 0.4)
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(row_labels[::-1], fontsize=5.8, color="#222222")
    ax.tick_params(axis="y", length=0, pad=10)
    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(GROUP_NAMES, rotation=50, ha="right", rotation_mode="anchor", fontsize=5.8, color="#222222")
    ax.tick_params(axis="x", length=0, pad=2)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.75)
        ax.spines[sp].set_color("#555555")

    # Size & Color legends placed to the LEFT of panel C (well below panel B's 切片_6)
    ax_cl = fig.add_axes([0.795, 0.598, 0.068, 0.132])
    ax_cl.set_xlim(0, 1)
    ax_cl.set_ylim(0, 1)
    ax_cl.axis("off")
    ax_cl.text(0.05, 0.98, "占比(%)", ha="left", va="top", fontsize=6.8, color="#222222")
    for idx, pval in enumerate([25, 50, 75, 100]):
        yy = 0.78 - idx * 0.105
        ax_cl.scatter([0.14], [yy], s=(pval / 100.0) * 70.0 + 3.0, c="#111111", lw=0)
        ax_cl.text(0.36, yy, f"{pval}", ha="left", va="center", fontsize=6.2, color="#222222")

    ax_cl.text(0.05, 0.36, "平均强度", ha="left", va="top", fontsize=6.8, color="#222222")
    grad = np.linspace(1.0, 0.0, 128)[:, None]
    ax_cl.imshow(grad, cmap=CMAP_DOT, aspect="auto", extent=[0.07, 0.23, 0.02, 0.24])
    ax_cl.text(0.32, 0.22, "1", ha="left", va="center", fontsize=6.0, color="#222222")
    ax_cl.text(0.32, 0.13, "0", ha="left", va="center", fontsize=6.0, color="#222222")
    ax_cl.text(0.32, 0.04, "-1", ha="left", va="center", fontsize=6.0, color="#222222")


# ---------------------------------------------------------------------------
# Panel D: Functional module pie-chart network graph
# ---------------------------------------------------------------------------
def draw_panel_d(fig: plt.Figure) -> None:
    ax = fig.add_axes([0.008, 0.488, 0.478, 0.242])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Nodes: (x, y, size_val, pie_weights [grp0, grp1, grp2, grp3, grp4], label, dx, dy, ha)
    nodes = [
        # Upper-left cluster (structural matrix organization)
        (0.24, 0.87, 30, [0, 0, 0, 1, 0], "外层构型组织", 0.0, 0.065, "center"),
        (0.27, 0.80, 26, [0, 0.25, 0, 0.75, 0], "基质结构组分", -0.02, 0.060, "center"),
        (0.18, 0.76, 36, [0, 0.35, 0, 0.65, 0], "外层矩阵编排", -0.01, -0.075, "center"),
        (0.29, 0.74, 18, [0, 0.2, 0, 0.8, 0], "纤维三聚体", 0.01, -0.055, "center"),
        (0.39, 0.71, 56, [0, 0.48, 0, 0.52, 0], "外层含基质域", 0.0, -0.088, "center"),
        (0.12, 0.60, 10, [0, 0.5, 0, 0.5, 0], "基底边界层", 0.0, 0.048, "center"),
        (0.08, 0.46, 12, [0.4, 0.6, 0, 0, 0], "顶端边界层", 0.0, 0.052, "center"),
        (0.19, 0.40, 10, [0, 0.2, 0, 0.8, 0], "驱动因子结合", 0.0, 0.048, "center"),
        (0.13, 0.35, 14, [0, 0, 0, 1, 0], "硬化调控", -0.01, -0.055, "center"),
        (0.16, 0.26, 20, [0, 0, 0, 1, 0], "表层增殖调控", 0.0, -0.062, "center"),
        (0.24, 0.22, 16, [0, 0, 0, 1, 0], "腔室形态演化", 0.01, -0.060, "center"),
        (0.21, 0.09, 10, [0, 0, 0, 1, 0], "信号通路调控", 0.0, -0.052, "center"),
        # Upper-right cluster (energy & steady-state conversion)
        (0.51, 0.88, 12, [0.5, 0.5, 0, 0, 0], "稳态均衡", 0.0, 0.052, "center"),
        (0.60, 0.78, 34, [0.65, 0.35, 0, 0, 0], "基础单元转换", 0.01, 0.072, "center"),
        (0.67, 0.72, 32, [0.55, 0.45, 0, 0, 0], "小分子拆解", 0.02, 0.068, "center"),
        (0.56, 0.55, 48, [0.55, 0.45, 0, 0, 0], "单元转换过程", 0.01, -0.082, "center"),
        (0.66, 0.58, 12, [0.2, 0.5, 0.3, 0, 0], "表层结构演化", 0.06, 0.048, "left"),
        (0.75, 0.52, 8, [0.4, 0.6, 0, 0, 0], "通道稳态调控", 0.0, -0.050, "center"),
        # Lower-right cluster (carrier & buffer clearing)
        (0.58, 0.44, 18, [0, 0, 0, 0, 1], "载体复合物", 0.0, 0.058, "center"),
        (0.51, 0.28, 16, [0, 0, 0, 0, 1], "耦合复合物", -0.03, 0.052, "right"),
        (0.55, 0.20, 18, [0.3, 0.1, 0, 0, 0.6], "清除缓冲", -0.02, -0.058, "right"),
        (0.47, 0.12, 12, [0, 0, 0, 0, 1], "载体结合", -0.02, -0.050, "right"),
        (0.64, 0.15, 22, [0.25, 0.25, 0, 0, 0.5], "过氧化拆解", 0.03, -0.055, "left"),
        (0.53, 0.06, 12, [0, 0, 0, 0, 1], "介质结合", 0.0, -0.048, "center"),
        # Isolated nodes
        (0.36, 0.46, 14, [0, 0.2, 0, 0.8, 0], "支路状态调节", 0.0, 0.052, "center"),
        (0.73, 0.33, 10, [0, 0, 0.5, 0.5, 0], "分支构型演化", 0.02, 0.048, "center"),
        (0.38, 0.05, 16, [0, 0.3, 0.7, 0, 0], "边界拓展演化", 0.02, -0.050, "center"),
    ]

    # Edges: (idx_a, idx_b, width)
    edges = [
        (0, 1, 2.2), (0, 2, 2.8), (0, 3, 2.0), (0, 4, 2.5),
        (1, 2, 3.0), (1, 3, 2.4), (1, 4, 2.0), (2, 3, 2.2), (2, 4, 2.5), (3, 4, 1.8),
        (2, 5, 1.4), (5, 6, 1.5), (6, 7, 1.4), (7, 8, 1.5), (8, 9, 1.5), (9, 10, 1.6), (10, 11, 1.4),
        (12, 13, 1.6), (13, 14, 1.8), (13, 15, 2.2), (14, 15, 1.8), (15, 16, 1.5), (16, 17, 1.3),
        (15, 18, 1.6),
        (18, 19, 2.4), (18, 20, 3.0), (18, 22, 2.6), (19, 20, 2.8), (19, 21, 1.8),
        (20, 21, 2.2), (20, 22, 2.5), (20, 23, 2.2), (21, 23, 1.6), (22, 23, 2.0),
    ]

    for a, b, w in edges:
        xa, ya = nodes[a][0], nodes[a][1]
        xb, yb = nodes[b][0], nodes[b][1]
        ax.plot([xa, xb], [ya, yb], color="#9B9B9B", lw=w, solid_capstyle="round", zorder=1)

    # Aspect ratio correction for true circular pie wedges
    pos = ax.get_position()
    fig_w, fig_h = fig.get_size_inches()
    aspect_xy = (pos.height * fig_h) / (pos.width * fig_w)  # scale y radius vs x radius

    for x, y, sz, weights, label, dx, dy, ha in nodes:
        r_x = 0.0085 + 0.0036 * np.sqrt(sz)
        r_y = r_x / aspect_xy
        # Draw pie slices manually as Polygon patches so circles stay round under fig aspect
        total = sum(weights)
        theta0 = 90.0
        for g_i, wt in enumerate(weights):
            if wt <= 0:
                continue
            dtheta = 360.0 * wt / total
            angs = np.deg2rad(np.linspace(theta0, theta0 + dtheta, max(12, int(dtheta / 8) + 2)))
            xs_p = np.concatenate([[x], x + r_x * np.cos(angs)])
            ys_p = np.concatenate([[y], y + r_y * np.sin(angs)])
            poly = matplotlib.patches.Polygon(
                np.column_stack([xs_p, ys_p]), closed=True,
                fc=GROUP_COLORS[g_i], ec="#FFFFFF", lw=0.4, zorder=3
            )
            ax.add_patch(poly)
            theta0 += dtheta

        ax.text(x + dx, y + dy, label, ha=ha, va="center", fontsize=6.7, color="#1D1D1D",
                bbox=dict(fc="#FFFFFF", ec="none", alpha=0.72, pad=0.45), zorder=5)

    # Nested node size legend (54, 24, 6) at top-right of panel d
    lx, ly_base = 0.87, 0.72
    for sval in (54, 24, 6):
        rx = 0.0085 + 0.0036 * np.sqrt(sval)
        ry = rx / aspect_xy
        ell = matplotlib.patches.Ellipse(
            (lx, ly_base + ry), width=2 * rx, height=2 * ry,
            fill=False, ec="#222222", lw=0.85, zorder=4
        )
        ax.add_patch(ell)
        ax.plot([lx, lx + 0.055], [ly_base + 2 * ry, ly_base + 2 * ry], color="#222222", lw=0.6, zorder=4)
        ax.text(lx + 0.062, ly_base + 2 * ry, str(sval), ha="left", va="center", fontsize=6.6, color="#222222")

    # Color swatch legend at bottom-right of panel d (matches reference order!)
    leg_order = [0, 1, 4, 2, 3]
    for i, g_i in enumerate(leg_order):
        yy = 0.25 - i * 0.058
        ax.add_patch(Rectangle((0.77, yy - 0.019), 0.028, 0.038, fc=GROUP_COLORS[g_i], ec="none", zorder=4))
        ax.text(0.810, yy, GROUP_NAMES[g_i], ha="left", va="center", fontsize=7.0, color="#222222")


# ---------------------------------------------------------------------------
# Panel E: Trajectory progression scatter (演进序) + arrows
# ---------------------------------------------------------------------------
def draw_panel_e(fig: plt.Figure) -> None:
    rng = np.random.default_rng(77)
    ax = fig.add_axes([0.525, 0.592, 0.215, 0.145])

    # Build branching Y-curve trajectory matching reference shape
    n_main = 900
    t = rng.beta(1.3, 1.1, n_main)
    xm = 0.65 - 0.42 * t + 0.08 * np.sin(t * 3.8) + rng.normal(0, 0.032 + 0.025 * (1 - abs(t - 0.5)), n_main)
    ym = -0.05 + 0.90 * t + rng.normal(0, 0.030, n_main)
    pt_m = 0.2 + 2.5 * t + rng.normal(0, 0.25, n_main)

    # Branch left (upper arm curving left)
    n_bl = 520
    tb = rng.uniform(0, 1, n_bl)
    xl = 0.24 - 0.48 * tb + rng.normal(0, 0.045 * (1 - 0.4 * tb), n_bl)
    yl = 0.52 + 0.14 * np.sin(tb * 2.2) - 0.06 * tb + rng.normal(0, 0.042, n_bl)
    pt_l = 1.6 + 1.1 * tb + rng.normal(0, 0.22, n_bl)

    # Branch up-right (apex plume)
    n_bu = 520
    tu = rng.uniform(0, 1, n_bu)
    xu = 0.28 + 0.18 * tu + rng.normal(0, 0.06 * (1 - 0.3 * tu), n_bu)
    yu = 0.55 + 0.48 * tu + rng.normal(0, 0.05, n_bu)
    pt_u = 2.0 + 1.3 * tu + rng.normal(0, 0.22, n_bu)

    xs = np.concatenate([xm, xl, xu])
    ys = np.concatenate([ym, yl, yu])
    pts = np.clip(np.concatenate([pt_m, pt_l, pt_u]), 0.0, 3.4)

    sc = ax.scatter(xs, ys, c=pts, cmap=CMAP_PSEUDO, s=2.6, lw=0, alpha=0.90, vmin=0, vmax=3.4, rasterized=True)

    # Principal skeleton tree (thin dark curves)
    ax.plot([0.55, 0.44, 0.32, 0.26, 0.28, 0.34, 0.42], [0.06, 0.22, 0.38, 0.54, 0.72, 0.86, 0.96],
            color="#222222", lw=0.75, alpha=0.85, zorder=4)
    ax.plot([0.26, 0.12, -0.05, -0.22], [0.54, 0.62, 0.58, 0.48],
            color="#222222", lw=0.75, alpha=0.85, zorder=4)
    ax.plot([0.32, 0.14, 0.02], [0.38, 0.44, 0.35],
            color="#222222", lw=0.70, alpha=0.80, zorder=4)

    # Yellow numbered node "1"
    ax.scatter([0.33], [0.36], s=32, c="#F4D03F", ec="#997700", lw=0.6, zorder=6)
    ax.text(0.33, 0.36, "1", ha="center", va="center", fontsize=5.2, fontweight="bold", color="#222222", zorder=7)

    # Red curved directional arrows
    arrow_specs = [
        ((0.44, 0.34), (0.39, 0.86), 0.18),
        ((0.30, 0.46), (-0.18, 0.52), 0.25),
        ((0.22, 0.40), (0.04, 0.70), 0.20),
    ]
    for p0, p1, rad in arrow_specs:
        arr = FancyArrowPatch(
            p0, p1, connectionstyle=f"arc3,rad={rad}",
            arrowstyle="-|>,head_length=4.5,head_width=2.6",
            color=ARROW_COLOR, lw=1.25, zorder=6
        )
        ax.add_patch(arr)

    ax.set_xlim(-0.32, 0.72)
    ax.set_ylim(-0.10, 1.08)
    ax.axis("off")

    # Colorbar on the right
    cax = fig.add_axes([0.742, 0.640, 0.014, 0.072])
    cb = fig.colorbar(sc, cax=cax)
    cb.outline.set_visible(False)
    cb.set_ticks([0, 1, 2, 3])
    cb.ax.tick_params(labelsize=6.0, length=0, pad=2)
    cax.set_title("演进序", fontsize=6.8, pad=5, loc="left", color="#222222")


# ---------------------------------------------------------------------------
# Panel F: Circos-style chord diagram with Bezier ribbons
# ---------------------------------------------------------------------------
def _bezier_ribbon(ax: plt.Figure, a1: float, a2: float, b1: float, b2: float,
                   r: float, color: str, alpha: float = 0.62) -> None:
    p1 = (r * np.cos(a1), r * np.sin(a1))
    p2 = (r * np.cos(a2), r * np.sin(a2))
    q1 = (r * np.cos(b1), r * np.sin(b1))
    q2 = (r * np.cos(b2), r * np.sin(b2))

    arc_a = np.linspace(a1, a2, 16)
    arc_b = np.linspace(b1, b2, 16)

    verts = []
    codes = []
    # Arc A
    for i, ang in enumerate(arc_a):
        verts.append((r * np.cos(ang), r * np.sin(ang)))
        codes.append(MplPath.MOVETO if i == 0 else MplPath.LINETO)
    # Bezier to B start
    verts.extend([(0.0, 0.0), q1])
    codes.extend([MplPath.CURVE3, MplPath.CURVE3])
    # Arc B
    for ang in arc_b[1:]:
        verts.append((r * np.cos(ang), r * np.sin(ang)))
        codes.append(MplPath.LINETO)
    # Bezier back to A start
    verts.extend([(0.0, 0.0), p1])
    codes.extend([MplPath.CURVE3, MplPath.CURVE3])
    verts.append(p1)
    codes.append(MplPath.CLOSEPOLY)

    ax.add_patch(PathPatch(MplPath(verts, codes), fc=color, ec="none", alpha=alpha, zorder=2))


def draw_panel_f(fig: plt.Figure) -> None:
    ax = fig.add_axes([0.398, 0.386, 0.285, 0.206])
    ax.set_xlim(-1.42, 1.42)
    ax.set_ylim(-1.38, 1.38)
    ax.set_aspect("equal")
    ax.axis("off")

    # Segments: (start_deg, end_deg, group_idx, label)
    segs = [
        # Right-top arc (teal - 前体态)
        (18, 108, 2, "信宿N2"),
        (6, 16, 2, "信宿N3"),
        # Middle-right (blue - 间质态)
        (352, 364, 3, "信宿M1"),
        (338, 350, 3, "信宿N2"),
        (324, 336, 3, "信宿N3"),
        # Bottom-right (bright green - 簇群-1)
        (246, 320, 0, "信源D1"),
        # Bottom (dark green - 簇群-2)
        (232, 243, 1, "信源H1"),
        (216, 230, 1, "信源D1"),
        # Left (blue - 间质态)
        (178, 212, 3, "信源D1"),
        (164, 176, 3, "信源H1"),
        # Left-top (pink - 离散态)
        (150, 162, 4, "信源H1"),
        (140, 148, 4, "信源D1"),
        # Top-left (blue - 间质态)
        (112, 136, 3, "信宿N2"),
        (98, 110, 3, "信宿M1"),
    ]
    # Re-tune non-overlapping clean segment layout around full 360 deg
    segs = [
        (12, 92, 2, "信宿N2"),
        (2, 10, 2, "信宿N3"),
        (348, 360, 3, "信宿M1"),
        (336, 346, 3, "信宿N2"),
        (324, 334, 3, "信宿N3"),
        (250, 318, 0, "信源D1"),
        (236, 247, 1, "信源H1"),
        (220, 234, 1, "信源D1"),
        (178, 214, 3, "信源D1"),
        (165, 176, 3, "信源H1"),
        (154, 163, 4, "信源H1"),
        (145, 152, 4, "信源D1"),
        (114, 141, 3, "信宿N2"),
        (96, 112, 3, "信宿M1"),
    ]

    r_out = 1.00
    r_mid = 0.90
    r_in = 0.86

    for s0, s1, g_idx, label in segs:
        col = GROUP_COLORS[g_idx]
        ax.add_patch(Wedge((0, 0), r_out, s0, s1, width=0.065, fc=col, ec="#FFFFFF", lw=0.6, zorder=4))
        ax.add_patch(Wedge((0, 0), r_mid, s0, s1, width=0.028, fc=col, ec="#FFFFFF", lw=0.4, alpha=0.85, zorder=4))

        mid = 0.5 * (s0 + s1) % 360
        rad = np.deg2rad(mid)
        tx, ty = 1.06 * np.cos(rad), 1.06 * np.sin(rad)
        rot = mid if (mid <= 90 or mid >= 270) else mid - 180
        ha = "left" if (mid <= 90 or mid >= 270) else "right"
        ax.text(tx, ty, label, ha=ha, va="center", rotation=rot, rotation_mode="anchor",
                fontsize=6.5, color="#222222", zorder=5)

    # Smooth translucent chords connecting sources -> targets
    chords = [
        # Bright green (簇群-1) ribbons spanning up to teal/blue targets
        (254, 286, 46, 84, 0, 0.58),
        (288, 306, 22, 42, 0, 0.55),
        (308, 316, 337, 345, 0, 0.58),
        # Dark green (簇群-2) ribbons
        (221, 233, 325, 333, 1, 0.62),
        (237, 246, 349, 358, 1, 0.60),
        (223, 229, 13, 21, 1, 0.55),
        # Blue (间质态) ribbons across to teal/blue
        (182, 206, 116, 138, 3, 0.60),
        (206, 213, 3, 9, 3, 0.52),
        (166, 175, 97, 108, 3, 0.60),
        (185, 198, 25, 40, 3, 0.45),
        # Pink (离散态) thin ribbons
        (155, 162, 106, 111, 4, 0.72),
        (146, 151, 338, 342, 4, 0.68),
        # Teal self/cross highlight
        (48, 66, 119, 130, 2, 0.38),
    ]
    for a1, a2, b1, b2, g_idx, alp in chords:
        _bezier_ribbon(ax, np.deg2rad(a1), np.deg2rad(a2), np.deg2rad(b1), np.deg2rad(b2),
                       r=r_in - 0.01, color=GROUP_COLORS[g_idx], alpha=alp)


# ---------------------------------------------------------------------------
# Panel G: Multi-domain spatial field gallery
# ---------------------------------------------------------------------------
def _make_spatial_field(X: np.ndarray, Y: np.ndarray, mask: np.ndarray, rng: np.random.Generator,
                        style: str = "warm", vmax: float = 4.0) -> np.ndarray:
    """Create realistic smoothly-varying + textured spatial intensity field."""
    base = gaussian_filter(rng.normal(0, 1, X.shape), sigma=6.5)
    base = (base - base.min()) / (base.max() - base.min() + 1e-8)
    tex = gaussian_filter(rng.normal(0, 1, X.shape), sigma=1.1)
    tex = (tex - tex.min()) / (tex.max() - tex.min() + 1e-8)

    if style == "cool_rim":
        field = 0.25 * base + 0.30 * tex + 0.25 * np.clip(0.6 - Y, 0, 1)
    elif style == "hot_full":
        field = 0.72 + 0.20 * base + 0.16 * tex + 0.10 * np.clip(X + 0.2, 0, 1)
    elif style == "warm_top":
        field = 0.36 + 0.35 * base + 0.22 * tex + 0.15 * np.clip(Y + 0.3, 0, 1)
    elif style == "amber_mid":
        field = 0.38 + 0.28 * base + 0.28 * tex
    elif style == "green_spot":
        spot = np.exp(-((X - 0.08) ** 2 + (Y + 0.05) ** 2) / 0.18)
        field = 0.22 + 0.32 * spot + 0.24 * base + 0.25 * tex
    elif style == "hot_left":
        grad = np.exp(-((X + 0.05) ** 2 + (Y - 0.02) ** 2) / 0.36)
        field = 0.42 + 0.42 * grad + 0.18 * tex
    elif style == "cool_noisy":
        field = 0.10 + 0.28 * base + 0.42 * tex
    elif style == "indigo_rim":
        # Like PC(14:0/18:4) - vivid dark indigo body with hot orange/yellow thin outer edge
        r = np.sqrt((X - 0.05) ** 2 + (Y + 0.05) ** 2)
        rim = np.clip((r - 0.48) * 3.2, 0.0, 1.0)
        field = 0.03 + 0.14 * (rng.random(X.shape) > 0.78) * rng.uniform(0.3, 1.0, X.shape) + 0.85 * rim * (0.45 + 0.55 * base)
    elif style == "aqua_spot":
        spot = np.exp(-((X - 0.12) ** 2 + (Y + 0.12) ** 2) / 0.22)
        field = 0.14 + 0.30 * spot + 0.25 * base + 0.26 * tex
    elif style == "lav_indigo":
        # Soft purple-blue interior with gentle yellow/white speckles (left-bottom zone)
        sparse = rng.random(X.shape)
        field = 0.06 + 0.08 * base + 0.38 * (sparse > 0.88) * rng.uniform(0.25, 0.95, X.shape)
    else:  # "dark_sparse"
        sparse = rng.random(X.shape)
        field = 0.05 + 0.11 * base + 0.36 * (sparse > 0.82) * rng.uniform(0.25, 0.95, X.shape)
        if rng.random() > 0.25:
            sx0, sy0 = rng.uniform(-0.25, 0.32), rng.uniform(-0.28, 0.28)
            field += 0.36 * np.exp(-((X - sx0) ** 2 + (Y - sy0) ** 2) / 0.09) * (sparse > 0.42)

    field = np.clip(field, 0.0, 1.0) * vmax
    out = np.full(X.shape, np.nan)
    out[mask] = field[mask]
    return out


def _draw_spatial_card(fig: plt.Figure, rect: list[float], data: np.ndarray,
                       title: str, subtitle: str | None, cmap, vmax: float,
                       ticks: list[float], dark_bg: bool = False,
                       bg_color: str = "#F4F4F4") -> None:
    x0, y0, w, h = rect
    # Map title slightly above image
    ax_t = fig.add_axes([x0, y0 + h * 0.78, w, h * 0.22])
    ax_t.set_xlim(0, 1)
    ax_t.set_ylim(0, 1)
    ax_t.axis("off")
    if subtitle:
        ax_t.text(0.5, 0.76, title, ha="center", va="center", fontsize=7.0, color="#1D1D1D")
        ax_t.text(0.5, 0.34, subtitle, ha="center", va="center", fontsize=5.5, color="#444444")
    else:
        ax_t.text(0.5, 0.52, title, ha="center", va="center", fontsize=6.6, style="italic", color="#1D1D1D")

    # Compact horizontal colorbar
    cb_w = w * 0.86
    cb_x = x0 + (w - cb_w) * 0.5
    cb_y = y0 + h * 0.71
    cb_h = h * 0.042
    ax_cb = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    grad = np.linspace(0, vmax, 128)[None, :]
    ax_cb.imshow(grad, cmap=cmap, aspect="auto", extent=[0, vmax, 0, 1])
    ax_cb.set_yticks([])
    ax_cb.set_xticks(ticks)
    ax_cb.set_xticklabels([f"{t:g}" for t in ticks], fontsize=5.2, color="#222222")
    ax_cb.tick_params(axis="x", length=0, pad=1)
    for sp in ax_cb.spines.values():
        sp.set_visible(False)

    # Spatial image axes
    im_h = h * 0.65
    ax_im = fig.add_axes([x0 + w * 0.03, y0, w * 0.94, im_h])
    ax_im.set_facecolor("#050508" if dark_bg else bg_color)
    cmap_copy = cmap.copy()
    cmap_copy.set_bad(color="#050508" if dark_bg else bg_color)
    ax_im.imshow(data, origin="lower", cmap=cmap_copy, vmin=0, vmax=vmax,
                 interpolation="nearest", aspect="equal")
    ax_im.set_xticks([])
    ax_im.set_yticks([])
    for sp in ax_im.spines.values():
        sp.set_visible(False)


def draw_panel_g(fig: plt.Figure) -> None:
    rng = np.random.default_rng(2025)
    mask, X, Y = make_slice_mask(nx=84, ny=84, variant=0)

    # Background pastel zones matching exact probed reference boundaries
    bg_specs = [
        ([0.014, 0.200, 0.246, 0.273], BG_GRAY),        # Left upper (light gray)
        ([0.014, 0.008, 0.246, 0.184], BG_LEFT_LAV),    # Left lower (soft lavender)
        ([0.285, 0.008, 0.376, 0.373], BG_GRAY),        # Center (light gray)
        ([0.692, 0.008, 0.292, 0.578], BG_RIGHT_BLUE),  # Right tall (soft sky blue)
    ]
    for rect, col in bg_specs:
        ax_bg = fig.add_axes(rect, zorder=-10)
        ax_bg.set_xlim(0, 1)
        ax_bg.set_ylim(0, 1)
        ax_bg.add_patch(Rectangle((0, 0), 1, 1, fc=col, ec="none"))
        ax_bg.axis("off")

    # Vertical rotated zone titles
    fig.text(0.025, 0.336, "不饱和组分合成域", rotation=90, ha="center", va="center", fontsize=8.0, color="#222222")
    fig.text(0.025, 0.100, "基础循环通道域", rotation=90, ha="center", va="center", fontsize=8.0, color="#222222")
    fig.text(0.326, 0.330, "主缓冲\n转化域", ha="center", va="center", fontsize=8.0, color="#222222", linespacing=1.2)
    fig.text(0.706, 0.196, "酯化耦合域", rotation=90, ha="center", va="center", fontsize=8.0, color="#222222")

    # --- Zone 1: Left upper 3x2 light spatial maps ---
    z1_items = [
        ("组分α", "s/z 277.2173", "cool_rim", 3, [0, 1, 2, 3]),
        ("组分β", "s/z 303.2324", "warm_top", 4, [0, 1, 2, 3, 4]),
        ("组分γ", "s/z 279.2330", "amber_mid", 3, [0, 1, 2, 3]),
        ("组分δ", "s/z 283.2643", "amber_mid", 4, [0, 1, 2, 3, 4]),
        ("组分ε", "s/z 327.2324", "green_spot", 4, [0, 1, 2, 3, 4]),
        ("组分ζ", "s/z 305.2481", "hot_left", 5, [0, 1, 2, 3, 4, 5]),
    ]
    for idx, (tit, sub, sty, vmax, ticks) in enumerate(z1_items):
        r, c = divmod(idx, 2)
        rect = [0.044 + c * 0.104, 0.382 - r * 0.088, 0.098, 0.084]
        dat = _make_spatial_field(X, Y, mask, rng, style=sty, vmax=vmax)
        _draw_spatial_card(fig, rect, dat, tit, sub, CMAP_LIGHT, vmax, ticks, dark_bg=False, bg_color=BG_GRAY)

    # --- Zone 2: Left lower 2x2 lavender-background indigo spatial maps ---
    z2_items = [
        ("通道A1", 1.2, [0, 0.4, 0.8, 1.2]),
        ("通道A2", 1.6, [0, 0.4, 0.8, 1.2, 1.6]),
        ("通道A3", 1.5, [0, 0.5, 1.0, 1.5]),
        ("通道A4", 1.5, [0, 0.5, 1.0, 1.5]),
    ]
    for idx, (tit, vmax, ticks) in enumerate(z2_items):
        r, c = divmod(idx, 2)
        rect = [0.044 + c * 0.104, 0.100 - r * 0.088, 0.098, 0.084]
        dat = _make_spatial_field(X, Y, mask, rng, style="lav_indigo", vmax=vmax)
        _draw_spatial_card(fig, rect, dat, tit, None, CMAP_DARK, vmax, ticks, dark_bg=False, bg_color=BG_LEFT_LAV)

    # --- Zone 3: Center top 1x3 light maps + bottom 3x4 dark maps ---
    z3_top = [
        ("主态S1", "s/z 306.0765", "hot_full", 5, [0, 1, 2, 3, 4, 5]),
        ("氧化态S2", "s/z 611.1447", "warm_top", 5, [0, 1, 2, 3, 4, 5]),
        ("衍生S3", "s/z 274.1039", "cool_rim", 5, [0, 1, 2, 3, 4, 5]),
    ]
    for c, (tit, sub, sty, vmax, ticks) in enumerate(z3_top):
        rect = [0.368 + c * 0.095, 0.285, 0.092, 0.088]
        dat = _make_spatial_field(X, Y, mask, rng, style=sty, vmax=vmax)
        _draw_spatial_card(fig, rect, dat, tit, sub, CMAP_LIGHT, vmax, ticks, dark_bg=False, bg_color=BG_GRAY)

    z3_vmaxs = [1.0, 1.0, 2.0, 2.0, 1.6, 1.5, 1.5, 2.0, 1.0, 1.5, 1.5, 2.0]
    z3_ticks = [
        [0, 0.5, 1.0], [0, 0.5, 1.0], [0, 0.5, 1.0, 1.5, 2.0], [0, 0.5, 1.0, 1.5, 2.0],
        [0, 0.4, 0.8, 1.2, 1.6], [0, 0.5, 1.0, 1.5], [0, 0.5, 1.0, 1.5], [0, 0.5, 1.0, 1.5, 2.0],
        [0, 0.5, 1.0], [0, 0.5, 1.0, 1.5], [0, 0.5, 1.0, 1.5], [0, 1, 2],
    ]
    for idx in range(12):
        r, c = divmod(idx, 4)
        rect = [0.294 + c * 0.090, 0.192 - r * 0.088, 0.086, 0.084]
        dat = _make_spatial_field(X, Y, mask, rng, style="dark_sparse", vmax=z3_vmaxs[idx])
        _draw_spatial_card(fig, rect, dat, f"因子G{idx + 1:02d}", None, CMAP_DARK, z3_vmaxs[idx], z3_ticks[idx], dark_bg=True)

    # --- Zone 4: Right top 2x2 light maps + bottom 4x3 dark maps ---
    z4_top = [
        ("极性体P1", "s/z 445.0531", "cool_rim", 3, [0, 1, 2, 3]),
        ("极性体P2", "s/z 214.0486", "green_spot", 3, [0, 1, 2, 3]),
        ("双链体P3", "s/z 724.4917", "indigo_rim", 4, [0, 1, 2, 3, 4]),
        ("醚链体P4", "s/z 750.5438", "aqua_spot", 3, [0, 1, 2, 3]),
    ]
    for idx, (tit, sub, sty, vmax, ticks) in enumerate(z4_top):
        r, c = divmod(idx, 2)
        rect = [0.715 + c * 0.130, 0.482 - r * 0.104, 0.122, 0.098]
        dat = _make_spatial_field(X, Y, mask, rng, style=sty, vmax=vmax)
        use_cmap = CMAP_DARK if sty == "indigo_rim" else CMAP_LIGHT
        _draw_spatial_card(fig, rect, dat, tit, sub, use_cmap, vmax, ticks, dark_bg=False, bg_color=BG_RIGHT_BLUE)

    z4_vmaxs = [2.0, 2.0, 1.5, 2.0, 1.5, 1.5, 2.0, 1.5, 1.5, 2.0, 1.5, 1.5]
    z4_ticks = [
        [0, 0.5, 1.0, 1.5, 2.0], [0, 0.5, 1.0, 1.5, 2.0], [0, 0.5, 1.0, 1.5],
        [0, 0.5, 1.0, 1.5, 2.0], [0, 0.5, 1.0, 1.5], [0, 0.5, 1.0, 1.5],
        [0, 0.5, 1.0, 1.5, 2.0], [0, 0.5, 1.0, 1.5], [0, 0.5, 1.0, 1.5],
        [0, 0.5, 1.0, 1.5, 2.0], [0, 0.5, 1.0, 1.5], [0, 0.5, 1.0, 1.5],
    ]
    for idx in range(12):
        r, c = divmod(idx, 3)
        rect = [0.718 + c * 0.087, 0.282 - r * 0.088, 0.083, 0.084]
        dat = _make_spatial_field(X, Y, mask, rng, style="dark_sparse", vmax=z4_vmaxs[idx])
        _draw_spatial_card(fig, rect, dat, f"因子L{idx + 1:02d}", None, CMAP_DARK, z4_vmaxs[idx], z4_ticks[idx], dark_bg=True)


# ---------------------------------------------------------------------------
# Main build
# ---------------------------------------------------------------------------
def build_figure() -> plt.Figure:
    # Exact reference aspect ratio: 2167 / 2568 = 0.8438
    fig = plt.figure(figsize=(15.0, 17.78), facecolor="#FFFFFF")

    draw_panel_a(fig)
    draw_panel_b(fig)
    draw_panel_c(fig)
    draw_panel_d(fig)
    draw_panel_e(fig)
    draw_panel_f(fig)
    draw_panel_g(fig)

    # Panel letters (bold lowercase sans-serif matching Nature Cell Biology)
    panel_labels = [
        ("a", 0.010, 0.985),
        ("b", 0.140, 0.985),
        ("c", 0.848, 0.985),
        ("d", 0.010, 0.728),
        ("e", 0.512, 0.728),
        ("f", 0.422, 0.585),
        ("g", 0.010, 0.480),
    ]
    for letter, lx, ly in panel_labels:
        fig.text(lx, ly, letter, ha="left", va="top", fontsize=14.5, fontweight="bold", color="#111111")

    return fig


def main() -> None:
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00464.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
