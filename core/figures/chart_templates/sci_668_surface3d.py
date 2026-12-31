# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from mpl_toolkits.mplot3d.art3d import Line3DCollection
import numpy as np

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


def _build_colormap():
    """Return the active continuous colormap, respecting theme override env vars."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        colors = list(get_palette("auto"))
        if len(colors) >= 2:
            return LinearSegmentedColormap.from_list("nma_theme_landscape", colors, N=512)

    # Exact reference gradient: luminous yellow -> pale lime -> vivid mint/cyan -> cerulean/periwinkle -> deep purple
    stops = [
        (0.00, "#FCF568"),
        (0.07, "#F5F270"),
        (0.15, "#CEF4A2"),
        (0.25, "#83E7D3"),
        (0.38, "#6ADBD9"),
        (0.50, "#6BAAD0"),
        (0.62, "#7C8AC4"),
        (0.76, "#865AB0"),
        (0.90, "#752F98"),
        (1.00, "#5C1B7E"),
    ]
    return LinearSegmentedColormap.from_list("ref_landscape", stops, N=512)


def _gauss2d(X, Y, cx, cy, sx, sy, amp, theta=0.0):
    ct, st = np.cos(theta), np.sin(theta)
    dx = X - cx
    dy = Y - cy
    xr = ct * dx + st * dy
    yr = -st * dx + ct * dy
    return amp * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _evaluate_landscape(X, Y):
    """Construct the smooth multi-peak local potential landscape over [-1, 1]^2."""
    # Combine major peaks with a gentle smooth-max so skirts blend lushly while peaks stay distinct
    g_tall = _gauss2d(X, Y, cx=0.40, cy=0.38, sx=0.220, sy=0.235, amp=1.02, theta=0.15)
    g_dome = _gauss2d(X, Y, cx=-0.20, cy=0.06, sx=0.355, sy=0.365, amp=0.73, theta=-0.18)
    g_shld = _gauss2d(X, Y, cx=0.28, cy=-0.02, sx=0.305, sy=0.285, amp=0.54, theta=-0.30)
    g_blef = _gauss2d(X, Y, cx=-0.58, cy=0.54, sx=0.195, sy=0.180, amp=0.27, theta=0.10)
    g_rgt  = _gauss2d(X, Y, cx=0.70, cy=-0.34, sx=0.155, sy=0.155, amp=0.19, theta=-0.20)
    g_fg   = _gauss2d(X, Y, cx=-0.42, cy=-0.58, sx=0.105, sy=0.102, amp=0.125, theta=0.20)
    g_wave = _gauss2d(X, Y, cx=0.78, cy=-0.68, sx=0.115, sy=0.115, amp=0.068, theta=0.10)

    k = 6.5
    stack = np.stack([g_tall, g_dome, g_shld, g_blef, g_rgt, g_fg, g_wave], axis=0)
    m = np.max(stack, axis=0)
    Z = m + (np.log(np.sum(np.exp(k * (stack - m)), axis=0)) - np.log(stack.shape[0])) / k
    Z = np.maximum(Z, 0.0)

    # Subtract constant floor offset introduced by soft-max far from peaks
    floor_bias = float(np.percentile(Z, 4))
    Z = np.maximum(Z - floor_bias, 0.0)

    # Add gentle sculpted vertical ridges/folds on the broad front turquoise-cyan flank
    Z += _gauss2d(X, Y, cx=-0.36, cy=-0.16, sx=0.110, sy=0.155, amp=0.11, theta=0.18)
    Z += _gauss2d(X, Y, cx=-0.04, cy=-0.26, sx=0.110, sy=0.165, amp=0.14, theta=-0.10)

    # Tiny right-edge wave trough casting the crisp crease shadow next to the right corner
    Z += _gauss2d(X, Y, cx=0.62, cy=-0.82, sx=0.105, sy=0.095, amp=-0.042, theta=0.0)
    Z = np.maximum(Z, -0.028)
    return Z


def _shade_surface(Z, dx, dy, cmap):
    """Compute smooth Phong/Lambertian shaded RGBA colors matching studio lighting."""
    z_max = float(Z.max())
    z_norm = np.clip((Z - 0.0) / max(z_max, 1e-6), 0.0, 1.0)
    base_rgb = cmap(z_norm)[..., :3]

    dz_dy, dz_dx = np.gradient(Z, dy, dx)
    nx = -dz_dx
    ny = -dz_dy
    nz = np.ones_like(Z)
    norm_len = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= norm_len
    ny /= norm_len
    nz /= norm_len

    # Primary light from front-right-above (SE) so left slopes carry cool olive/teal shade
    l1 = np.array([0.62, -0.60, 0.72], dtype=float)
    l1 /= np.linalg.norm(l1)
    diff1 = np.clip(nx * l1[0] + ny * l1[1] + nz * l1[2], 0.0, 1.0)

    # Soft fill light from front-top so cyan front flank stays luminous
    l2 = np.array([0.10, -0.78, 0.62], dtype=float)
    l2 /= np.linalg.norm(l2)
    diff2 = np.clip(nx * l2[0] + ny * l2[1] + nz * l2[2], 0.0, 1.0)

    # Camera view direction matching azim=-128, elev=24
    az = np.deg2rad(-128.0)
    el = np.deg2rad(24.0)
    view = np.array([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], dtype=float)
    view /= np.linalg.norm(view)

    half_vec = l1 + view
    half_vec /= np.linalg.norm(half_vec)
    spec = np.clip(nx * half_vec[0] + ny * half_vec[1] + nz * half_vec[2], 0.0, 1.0) ** 20

    # Velvety studio intensity: sunlit yellow stays luminous, left steep slopes darken cleanly
    intensity = 0.44 + 0.56 * diff1 + 0.22 * diff2
    rgb = base_rgb * intensity[..., None] + 0.08 * spec[..., None]

    # Deeper shadow contrast on steep left-facing slopes and right edge wave crease
    shadow_mask = np.clip(1.0 - diff1, 0.0, 1.0) * (1.0 - nz)
    rgb *= (1.0 - 0.22 * shadow_mask[..., None])

    rgb = np.clip(rgb, 0.0, 1.0)
    alpha = np.ones((Z.shape[0], Z.shape[1], 1), dtype=float)
    return np.concatenate([rgb, alpha], axis=-1)


def _add_base_grid(ax, z_grid=-0.075, n_cells=4):
    """Draw the crisp minimalist flat square wireframe grid strictly beneath the surface."""
    ticks = np.linspace(-1.0, 1.0, n_cells + 1)
    outer_segs = [
        [(-1.0, -1.0, z_grid), (1.0, -1.0, z_grid)],
        [(1.0, -1.0, z_grid), (1.0, 1.0, z_grid)],
        [(1.0, 1.0, z_grid), (-1.0, 1.0, z_grid)],
        [(-1.0, 1.0, z_grid), (-1.0, -1.0, z_grid)],
    ]
    inner_segs = []
    for t in ticks[1:-1]:
        inner_segs.append([(-1.0, t, z_grid), (1.0, t, z_grid)])
        inner_segs.append([(t, -1.0, z_grid), (t, 1.0, z_grid)])

    lc_inner = Line3DCollection(inner_segs, colors="#333333", linewidths=0.62, zorder=1)
    lc_outer = Line3DCollection(outer_segs, colors="#222222", linewidths=0.78, zorder=2)
    ax.add_collection3d(lc_inner)
    ax.add_collection3d(lc_outer)
    return lc_inner, lc_outer


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_colormap()

    # Exact reference aspect ratio: 760 x 738 (AR ≈ 1.0298)
    fig = plt.figure(figsize=(6.333, 6.15), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([-0.16, 0.07, 1.32, 0.90], projection="3d", facecolor="#FFFFFF")
    ax.computed_zorder = False

    # High-resolution smooth grid
    n = 210
    xs = np.linspace(-1.0, 1.0, n)
    ys = np.linspace(-1.0, 1.0, n)
    X, Y = np.meshgrid(xs, ys)
    Z = _evaluate_landscape(X, Y)

    dx = xs[1] - xs[0]
    dy = ys[1] - ys[0]
    facecolors = _shade_surface(Z, dx, dy, cmap)

    # Render flat base grid strictly underneath the landscape surface
    lc_inner, lc_outer = _add_base_grid(ax, z_grid=-0.075, n_cells=4)
    lc_inner.set_zorder(1)
    lc_outer.set_zorder(2)

    # Render smooth 3D surface without wireframe lines
    surf = ax.plot_surface(
        X, Y, Z,
        facecolors=facecolors,
        rstride=1,
        cstride=1,
        linewidth=0,
        edgecolor="none",
        antialiased=False,
        shade=False,
        zorder=10,
    )
    surf.set_zorder(10)

    # Camera geometry calibrated directly to reference image (full frame matching ref margins)
    ax.view_init(elev=25.5, azim=-128.0)
    ax.set_proj_type("ortho")
    ax.set_box_aspect((1.0, 1.0, 0.63))
    ax.set_xlim(-1.01, 1.01)
    ax.set_ylim(-1.01, 1.01)
    ax.set_zlim(-0.10, 1.08)
    ax.set_axis_off()

    # Desensitized & Chinese-localized top title and bottom caption
    fig.text(
        0.5, 0.955,
        "融合观测数据与物理机制\n的局部势能面表征模型",
        ha="center", va="top",
        fontsize=15.5, color="#111111", linespacing=1.35,
    )
    fig.text(
        0.5, 0.040,
        "局部势能面上的高精度预测\n($\\gg 10^{10}$ 状态样本)",
        ha="center", va="bottom",
        fontsize=15.5, color="#111111", linespacing=1.35,
    )

    # Invisible corner anchors to lock exact figure aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
