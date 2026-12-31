# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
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


def _has_theme_override() -> bool:
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )


def _resolve_colors(default_hex: list[str]) -> tuple[list[str], str, str]:
    """Return (state_colors, sphere_rim_hex, grid_hex)."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        n = len(default_hex)
        cols = [mcolors.to_hex(cmap(0.08 + 0.84 * i / max(1, n - 1))) for i in range(n)]
        rim = mcolors.to_hex(cmap(0.72))
        grid = mcolors.to_hex(cmap(0.60))
        return cols, rim, grid
    if pal_override:
        pal = list(get_palette("auto"))
        if len(pal) < 1:
            pal = default_hex
        cols = [pal[i % len(pal)] for i in range(len(default_hex))]
        return cols, pal[0], pal[min(1, len(pal) - 1)]
    return default_hex, "#A9B2EA", "#8D96D8"


def _build_projection():
    """Camera matching the reference Poincaré sphere viewing geometry."""
    az = np.deg2rad(39.0)
    el = np.deg2rad(16.8)
    sin_a, cos_a = np.sin(az), np.cos(az)
    sin_e, cos_e = np.sin(el), np.cos(el)

    # Basis vectors in camera coords (x=right, y=depth away from viewer, z=up)
    s1_vec = np.array([sin_a, -cos_a, 0.0])   # front-right
    s2_vec = np.array([-cos_a, -sin_a, 0.0])  # front-left
    s3_vec = np.array([0.0, 0.0, 1.0])        # vertical up

    def stokes_to_cam(s1, s2, s3):
        xc = s1 * s1_vec[0] + s2 * s2_vec[0] + s3 * s3_vec[0]
        yc = s1 * s1_vec[1] + s2 * s2_vec[1] + s3 * s3_vec[1]
        zc = s1 * s1_vec[2] + s2 * s2_vec[2] + s3 * s3_vec[2]
        return xc, yc, zc

    def cam_to_screen(xc, yc, zc):
        sx = xc
        sy = zc * cos_e + yc * sin_e
        return sx, sy

    def project(s1, s2, s3):
        xc, yc, zc = stokes_to_cam(s1, s2, s3)
        sx, sy = cam_to_screen(xc, yc, zc)
        return sx, sy, yc

    def cam_to_stokes(xc, yc, zc):
        s1 = xc * s1_vec[0] + yc * s1_vec[1]
        s2 = xc * s2_vec[0] + yc * s2_vec[1]
        s3 = zc
        return float(s1), float(s2), float(s3)

    return project, cam_to_stokes, cam_to_screen, sin_e, cos_e


def _sphere_overlay_rgba(n: int, rim_hex: str, themed: bool) -> np.ndarray:
    """Smooth Fresnel-shaded translucent sphere RGBA image in [-1, 1] x [-1, 1]."""
    lin = np.linspace(-1.0, 1.0, n)
    xx, yy = np.meshgrid(lin, lin)
    r2 = xx * xx + yy * yy
    mask = r2 <= 1.0
    zz = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))

    # Soft directional studio lighting from upper-front-left
    lx, ly, lz = -0.32, 0.42, 0.85
    lnorm = np.sqrt(lx * lx + ly * ly + lz * lz)
    ndotl = np.clip((xx * lx + yy * ly + zz * lz) / lnorm, 0.0, 1.0)
    fresnel = (1.0 - zz) ** 1.9

    rim_rgb = np.array(mcolors.to_rgb(rim_hex), dtype=float)
    base_rgb = np.array([0.96, 0.965, 0.99], dtype=float)

    if themed:
        center_rgb = 0.72 * base_rgb + 0.28 * rim_rgb
        edge_rgb = 0.20 * base_rgb + 0.80 * rim_rgb
        alpha = np.where(mask, 0.20 + 0.46 * fresnel, 0.0)
    else:
        center_rgb = np.array([0.965, 0.968, 0.992], dtype=float)
        edge_rgb = np.array([0.74, 0.77, 0.92], dtype=float)
        alpha = np.where(mask, 0.14 + 0.34 * fresnel, 0.0)

    rgb = center_rgb[None, None, :] * (1.0 - fresnel[..., None]) + edge_rgb[None, None, :] * fresnel[..., None]
    # Subtle soft highlight on upper-left quadrant
    spec = (ndotl ** 14) * (0.28 if not themed else 0.18)
    rgb = np.clip(rgb + spec[..., None] * (1.0 - rgb), 0.0, 1.0)

    rgba = np.zeros((n, n, 4), dtype=float)
    rgba[..., :3] = rgb
    rgba[..., 3] = np.clip(alpha, 0.0, 1.0)
    return rgba


def _state_data(cam_to_stokes):
    """Curated 3D state vectors inside/on the unit Poincaré sphere matching the reference."""
    # Specified as (x_cam, y_cam, s3, color_hex) for exact spatial fidelity.
    raw = [
        # Near north pole & upper fan
        (-0.04,  0.12,  0.985, "#68626B"),  # dark gray near +S3
        ( 0.06,  0.34,  0.505, "#72D7DC"),  # soft aqua
        ( 0.16,  0.38,  0.435, "#4E78D4"),  # royal blue
        ( 0.25,  0.42,  0.395, "#66676D"),  # slate gray

        # Upper-right / far-right cluster
        ( 0.76,  0.18,  0.295, "#501222"),  # deep burgundy
        ( 0.26,  0.26,  0.215, "#C71D4E"),  # crimson magenta
        ( 0.38,  0.22,  0.130, "#417574"),  # muted teal
        ( 0.56,  0.16,  0.115, "#6E6A6C"),  # medium gray
        ( 0.85,  0.12,  0.105, "#19DCE8"),  # bright cyan

        # Lower-right cluster
        ( 0.24, -0.05, -0.065, "#2B6A9C"),  # steel blue
        ( 0.28, -0.18, -0.085, "#73BE44"),  # yellow-green
        ( 0.54, -0.22, -0.320, "#63622B"),  # olive dark
        ( 0.17, -0.32, -0.105, "#C4182D"),  # deep red
        ( 0.19,  0.04, -0.085, "#54C7C9"),  # light turquoise
        ( 0.36, -0.82, -0.420, "#12328C"),  # deep navy blue (front bottom)

        # Bottom & lower-left cluster
        (-0.04, -0.34, -0.295, "#6C6A6E"),  # mid gray below origin
        (-0.24, -0.44, -0.325, "#3CD134"),  # vivid lime green
        (-0.32, -0.58, -0.245, "#9A34C8"),  # vivid violet
        (-0.22, -0.26, -0.085, "#BC5828"),  # burnt orange
        (-0.48, -0.42, -0.045, "#D22922"),  # bright red
        (-0.78, -0.46, -0.085, "#734230"),  # dark brown (far left)

        # Mid-left cluster
        (-0.56, -0.22, -0.015, "#7E5384"),  # muted plum
        (-0.14,  0.06, -0.015, "#427378"),  # dark slate teal

        # Upper-left cluster
        (-0.12,  0.14,  0.095, "#98316C"),  # dark magenta
        (-0.33,  0.18,  0.290, "#6B7C6F"),  # muted olive-gray
        (-0.18,  0.28,  0.305, "#8AD038"),  # chartreuse lime
        (-0.01,  0.16,  0.270, "#24CF2C"),  # pure green near vertical

        # Near origin core
        ( 0.11,  0.06,  0.055, "#8E2854"),  # wine magenta
        ( 0.01, -0.02, -0.005, "#CA7B33"),  # warm ochre at origin
    ]

    points = []
    for xc, yc, s3, col in raw:
        # Clamp strictly inside/on unit sphere
        norm = np.sqrt(xc * xc + yc * yc + s3 * s3)
        if norm > 0.995:
            scale = 0.995 / norm
            xc, yc, s3 = xc * scale, yc * scale, s3 * scale
        s1, s2, s3_out = cam_to_stokes(xc, yc, s3)
        points.append((s1, s2, s3_out, col))
    return points


def _draw_wireframe(ax, project, grid_hex: str, front: bool, alpha_scale: float = 1.0):
    """Draw ultra-fine translucent meridians and parallels of the Poincaré sphere."""
    n_mer = 30
    n_par = 18
    t_dense = np.linspace(0.0, 2.0 * np.pi, 180)
    phi_dense = np.linspace(-np.pi / 2.0, np.pi / 2.0, 140)

    # Meridians
    for k in range(n_mer):
        theta = np.pi * k / (n_mer / 2.0)
        s1 = np.cos(phi_dense) * np.cos(theta)
        s2 = np.cos(phi_dense) * np.sin(theta)
        s3 = np.sin(phi_dense)
        sx, sy, yc = project(s1, s2, s3)
        mask = (yc >= 0.0) if not front else (yc <= 0.0)
        xs = np.where(mask, sx, np.nan)
        ys = np.where(mask, sy, np.nan)
        ax.plot(xs, ys, color=grid_hex, lw=0.35, alpha=(0.17 if not front else 0.115) * alpha_scale,
                zorder=2 if not front else 18, solid_capstyle="round")

    # Parallels
    for k in range(1, n_par):
        phi = -np.pi / 2.0 + np.pi * k / n_par
        r = np.cos(phi)
        s1 = r * np.cos(t_dense)
        s2 = r * np.sin(t_dense)
        s3 = np.full_like(t_dense, np.sin(phi))
        sx, sy, yc = project(s1, s2, s3)
        mask = (yc >= 0.0) if not front else (yc <= 0.0)
        xs = np.where(mask, sx, np.nan)
        ys = np.where(mask, sy, np.nan)
        # Slightly crisper near high latitudes like the reference glossy top cap
        lat_boost = 0.78 + 0.75 * abs(np.sin(phi))
        ax.plot(xs, ys, color=grid_hex, lw=0.35,
                alpha=(0.15 if not front else 0.105) * lat_boost * alpha_scale,
                zorder=2 if not front else 18, solid_capstyle="round")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    themed = _has_theme_override()
    project, cam_to_stokes, cam_to_screen, sin_e, cos_e = _build_projection()
    raw_states = _state_data(cam_to_stokes)
    default_cols = [p[3] for p in raw_states]
    state_cols, rim_hex, grid_hex = _resolve_colors(default_cols)

    # Exact aspect ratio 630 / 778 = 0.8098
    fig = plt.figure(figsize=(5.25, 6.48), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_facecolor("#FFFFFF")
    ax.set_axis_off()

    # Fixed data coordinates to guarantee 1:1 sphere circularity and exact outer AR (0.810)
    xlim = (-1.38, 1.38)
    ylim = (-1.73, 1.68)  # width = 2.76, height = 3.41 -> AR = 0.8094
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")

    # Invisible corner anchors to prevent bbox_inches="tight" from distorting AR
    ax.plot([xlim[0], xlim[1]], [ylim[0], ylim[1]], alpha=0.0, lw=0.0)

    # Match reference vertical framing (generous top margin + snug polar disk below south pole)
    y_shift = -0.02
    z_disk = -1.02

    def proj(s1, s2, s3):
        sx, sy, yc = project(s1, s2, s3)
        return sx, sy + y_shift, yc

    # 1. Bottom polar plane: 5 concentric black ellipses + dashed radial axes
    theta_circ = np.linspace(0.0, 2.0 * np.pi, 360)
    radii = [0.2, 0.4, 0.6, 0.8, 1.0]
    for r in radii:
        s1c = r * np.cos(theta_circ)
        s2c = r * np.sin(theta_circ)
        s3c = np.full_like(theta_circ, z_disk)
        px, py, _ = proj(s1c, s2c, s3c)
        lw = 1.15 if r == 1.0 else 0.90
        ax.plot(px, py, color="#111111", lw=lw, zorder=3)

    # Radial dashed lines along +/- S1 and +/- S2
    for d1, d2 in [(1.0, 0.0), (-1.0, 0.0), (0.0, 1.0), (0.0, -1.0)]:
        r_vals = np.array([0.0, 1.0])
        px, py, _ = proj(d1 * r_vals, d2 * r_vals, np.full_like(r_vals, z_disk))
        ax.plot(px, py, color="#111111", lw=0.80, linestyle=(0, (6, 5)), zorder=3)

    # 2. Bottom polar plane projected rays & dots (oblique Z-squashed constellation matching reference)
    dx0, dy0, _ = proj(0.0, 0.0, z_disk)
    disk_items = []
    for (s1, s2, s3, _), col in zip(raw_states, state_cols):
        rho = np.hypot(s1, s2)
        scale = 1.0 if rho <= 0.99 else 0.99 / rho
        # Subtle vertical relief (0.28 * s3) matches the reference's back-fanning disk projection
        z_eff = z_disk + 0.28 * s3
        px, py, yc = proj(s1 * scale, s2 * scale, z_eff)
        disk_items.append((yc, px, py, col))
    disk_items.sort(key=lambda item: -item[0])  # farthest first

    for _, px, py, col in disk_items:
        ax.plot([dx0, px], [dy0, py], color=col, lw=1.10, alpha=0.92, zorder=4)
        ax.scatter([px], [py], s=56, color=col, edgecolors="none", zorder=5, linewidths=0.0)

    # 3. Back wireframe of translucent sphere
    _draw_wireframe(ax, proj, grid_hex, front=False, alpha_scale=1.15 if themed else 1.0)

    # 4. Internal black coordinate axes (vertical S3 goes down to disk center)
    ox, oy, _ = proj(0.0, 0.0, 0.0)
    nx, ny, _ = proj(0.0, 0.0, 1.0)
    ax.plot([dx0, nx], [dy0, ny], color="#0E0E0E", lw=1.05, zorder=7)
    ax.scatter([nx], [ny], s=14, color="#0E0E0E", edgecolors="none", zorder=8)

    # S1 and S2 axes inside sphere with black endpoint dots
    axis_endpoints = [
        (1.0, 0.0, 0.0),
        (-1.0, 0.0, 0.0),
        (0.0, 1.0, 0.0),
        (0.0, -1.0, 0.0),
    ]
    p_s1p = proj(1.0, 0.0, 0.0)
    p_s1n = proj(-1.0, 0.0, 0.0)
    p_s2p = proj(0.0, 1.0, 0.0)
    p_s2n = proj(0.0, -1.0, 0.0)
    ax.plot([p_s1n[0], p_s1p[0]], [p_s1n[1], p_s1p[1]], color="#0E0E0E", lw=1.05, zorder=7)
    ax.plot([p_s2n[0], p_s2p[0]], [p_s2n[1], p_s2p[1]], color="#0E0E0E", lw=1.05, zorder=7)
    for ep in axis_endpoints:
        ex, ey, _ = proj(*ep)
        ax.scatter([ex], [ey], s=14, color="#0E0E0E", edgecolors="none", zorder=8)

    # 5. Sphere translucent radial-Fresnel glass body overlay
    rgba = _sphere_overlay_rgba(360, rim_hex, themed=themed)
    # Place behind the sharpest front dots so colors remain crisp, yet tinting back disk area
    ax.imshow(
        rgba,
        extent=[-1.0, 1.0, y_shift - 1.0, y_shift + 1.0],
        origin="lower",
        interpolation="bilinear",
        zorder=6,
    )

    # Very subtle sphere outer rim outline for crisp silhouette
    ang_rim = np.linspace(0.0, 2.0 * np.pi, 360)
    ax.plot(np.cos(ang_rim), y_shift + np.sin(ang_rim), color=rim_hex,
            lw=0.45, alpha=0.42 if not themed else 0.72, zorder=19)

    # 6. 3D state rays & dots inside the sphere (depth-sorted back to front)
    sphere_items = []
    for (s1, s2, s3, _), col in zip(raw_states, state_cols):
        px, py, yc = proj(s1, s2, s3)
        sphere_items.append((yc, px, py, col))
    sphere_items.sort(key=lambda item: -item[0])

    for yc, px, py, col in sphere_items:
        ax.plot([ox, px], [oy, py], color=col, lw=1.22, alpha=0.96, zorder=12)
        ax.scatter([px], [py], s=82, color=col, edgecolors="none", zorder=13, linewidths=0.0)

    # 7. Ultra-fine front wireframe sheen
    _draw_wireframe(ax, proj, grid_hex, front=True, alpha_scale=1.05 if not themed else 1.30)

    # 8. Text labels (Nature style, Chinese localized & domain-neutral)
    ax.text(-1.18, 1.40, "c", fontsize=17.5, fontweight="bold", color="#000000",
            ha="left", va="center", zorder=25)
    ax.text(0.04, 1.40, "偏振度与偏振态调制", fontsize=14.8, fontweight="normal",
            color="#000000", ha="center", va="center", zorder=25)

    ax.text(0.0, 1.07 + y_shift, r"$S_3$", fontsize=16.5, color="#000000",
            ha="center", va="bottom", zorder=25)
    ax.text(-1.00, -0.35 + y_shift, r"$S_2$", fontsize=16.5, color="#000000",
            ha="center", va="center", zorder=25)
    ax.text(0.98, -0.34 + y_shift, r"$S_1$", fontsize=16.5, color="#000000",
            ha="center", va="center", zorder=25)

    ax.text(-0.85, -1.34 + y_shift, r"$\rho$", fontsize=15.5, color="#000000",
            ha="center", va="center", zorder=25)
    ax.text(0.04, -1.55, "预设调制态", fontsize=14.8, fontweight="normal",
            color="#000000", ha="center", va="center", zorder=25)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
