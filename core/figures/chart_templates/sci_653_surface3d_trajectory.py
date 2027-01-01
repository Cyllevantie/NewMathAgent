# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, PathPatch, Rectangle
from matplotlib.path import Path as MplPath
from matplotlib.colors import to_rgb
import numpy as np
from scipy.interpolate import CubicSpline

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


# ---------------------------------------------------------------------------
# Color / Theme Resolution
# ---------------------------------------------------------------------------
def _blend(hex_a, hex_b, t):
    a = np.array(to_rgb(hex_a))
    b = np.array(to_rgb(hex_b))
    c = np.clip((1.0 - t) * a + t * b, 0.0, 1.0)
    return tuple(c)


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()
                   or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 5:
            pal = pal + pal
        return dict(
            recolor=True,
            red=pal[0],
            purple=pal[1],
            green=pal[2],
            blue=pal[3],
            orange=pal[4],
            sph_hi=_blend("#FFFFFF", pal[2], 0.14),
            sph_mid=_blend("#EFEFEF", pal[0], 0.24),
            sph_lo=_blend("#D5D5D5", pal[3], 0.34),
            sph_rim=_blend("#9A9A9A", pal[1], 0.45),
            box_bg=_blend("#E8E8E8", pal[3], 0.32),
            box_fg=_blend("#3A3A3A", pal[1], 0.38),
            grid=_blend("#B8B8B8", pal[3], 0.35),
        )
    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        vals = [cm(v) for v in np.linspace(0.12, 0.88, 5)]
        return dict(
            recolor=True,
            red=vals[4],
            purple=vals[3],
            green=vals[1],
            blue=vals[0],
            orange=vals[2],
            sph_hi=_blend("#FFFFFF", vals[0], 0.14),
            sph_mid=_blend("#EFEFEF", vals[2], 0.24),
            sph_lo=_blend("#D5D5D5", vals[1], 0.34),
            sph_rim=_blend("#9A9A9A", vals[4], 0.45),
            box_bg=_blend("#E8E8E8", vals[1], 0.32),
            box_fg=_blend("#3A3A3A", vals[4], 0.38),
            grid=_blend("#B8B8B8", vals[0], 0.35),
        )
    return dict(
        recolor=False,
        red="#EA6B60",
        purple="#8663AB",
        green="#68B868",
        blue="#5A94C3",
        orange="#FD8012",
        sph_hi="#F8F8F8",
        sph_mid="#E0E0E0",
        sph_lo="#B8B8B8",
        sph_rim="#858585",
        box_bg="#CACACA",
        box_fg="#4A4A4A",
        grid="#AEAEAE",
    )


# ---------------------------------------------------------------------------
# 3D Orthographic Camera Projection
# ---------------------------------------------------------------------------
AZ_RAD = np.deg2rad(45.0)
EL_RAD = np.deg2rad(34.0)

CAM_U = np.array([-np.sin(AZ_RAD), np.cos(AZ_RAD), 0.0])
CAM_W = np.array([
    np.cos(EL_RAD) * np.cos(AZ_RAD),
    np.cos(EL_RAD) * np.sin(AZ_RAD),
    np.sin(EL_RAD),
])
CAM_V = np.cross(CAM_W, CAM_U)


def proj(pts):
    """Project (..., 3) points to (u, v, w) where w > 0 is front hemisphere."""
    pts = np.asarray(pts, dtype=float)
    u = pts @ CAM_U
    v = pts @ CAM_V
    w = pts @ CAM_W
    return u, v, w


def sph_to_cart(phi_deg, theta_deg):
    """phi: polar angle from +S3; theta: azimuth from +S1 toward +S2."""
    phi = np.deg2rad(phi_deg)
    th = np.deg2rad(theta_deg)
    return np.stack([
        np.sin(phi) * np.cos(th),
        np.sin(phi) * np.sin(th),
        np.cos(phi),
    ], axis=-1)


def interp_sphere_curve(ctrl_sph, n_samples=420, closed=True):
    """Smooth cubic spline interpolation in 3D, re-normalized to unit sphere."""
    ctrl = np.array([sph_to_cart(p, t) for p, t in ctrl_sph], dtype=float)
    if closed:
        ctrl = np.vstack([ctrl, ctrl[0]])
        diffs = np.linalg.norm(np.diff(ctrl, axis=0), axis=1)
        s = np.concatenate([[0.0], np.cumsum(diffs)])
        s = s / s[-1]
        cs = CubicSpline(s, ctrl, bc_type="periodic")
        t_eval = np.linspace(0.0, 1.0, n_samples, endpoint=True)
    else:
        diffs = np.linalg.norm(np.diff(ctrl, axis=0), axis=1)
        s = np.concatenate([[0.0], np.cumsum(diffs)])
        s = s / s[-1]
        cs = CubicSpline(s, ctrl, bc_type="not-a-knot")
        t_eval = np.linspace(0.0, 1.0, n_samples, endpoint=True)
    pts = cs(t_eval)
    norms = np.linalg.norm(pts, axis=1, keepdims=True)
    return pts / norms


def draw_sphere_curve(ax, pts, color, lw_front=2.55, lw_back=1.85,
                      alpha_front=0.98, alpha_back=0.38,
                      z_front=14, z_back=4):
    """Split curve into front (w>=0) and back (w<0) segments for authentic 3D depth."""
    u, v, w = proj(pts)
    n = len(u)
    i = 0
    while i < n - 1:
        is_front = w[i] >= 0.0
        j = i + 1
        while j < n and (w[j] >= 0.0) == is_front:
            j += 1
        end = min(j + 1, n)
        if is_front:
            ax.plot(u[i:end], v[i:end], color=color, lw=lw_front,
                    alpha=alpha_front, solid_capstyle="round",
                    solid_joinstyle="round", zorder=z_front)
        else:
            ax.plot(u[i:end], v[i:end], color=color, lw=lw_back,
                    alpha=alpha_back, solid_capstyle="round",
                    solid_joinstyle="round", zorder=z_back)
        i = j


def draw_curve_arrow(ax, pts, frac, color, size=1.0, alpha=None,
                     reverse=False, z_front=16, z_back=5):
    """Draw a crisp tangent arrowhead directly on a projected 3D sphere curve."""
    u, v, w = proj(pts)
    idx = int(np.clip(round(frac * (len(u) - 1)), 2, len(u) - 3))
    step = -2 if reverse else 2
    dx = u[idx + step] - u[idx - step]
    dy = v[idx + step] - v[idx - step]
    norm = np.hypot(dx, dy) + 1e-12
    dx, dy = dx / norm, dy / norm
    is_front = w[idx] >= 0.0
    if alpha is None:
        alpha = 0.98 if is_front else 0.44
    z = z_front if is_front else z_back
    span = 0.055 * size
    p0 = (u[idx] - dx * span, v[idx] - dy * span)
    p1 = (u[idx] + dx * span * 0.65, v[idx] + dy * span * 0.65)
    arr = FancyArrowPatch(
        p0, p1,
        arrowstyle=f"-|>,head_length={7.8 * size:.2f},head_width={4.2 * size:.2f}",
        facecolor=color, edgecolor=color, alpha=alpha, lw=0.6,
        mutation_scale=1.0, shrinkA=0, shrinkB=0, zorder=z
    )
    ax.add_patch(arr)


def draw_sphere_shading(ax, colors, res=480):
    """Smooth matte-glass 3D sphere shading image clipped to unit disk."""
    yy, xx = np.mgrid[-1.0:1.0:complex(res), -1.0:1.0:complex(res)]
    r2 = xx ** 2 + yy ** 2
    mask = r2 <= 1.0
    zz = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))

    # Upper-left soft directional light matching the reference
    light_dir = np.array([-0.42, 0.48, 0.77])
    light_dir = light_dir / np.linalg.norm(light_dir)
    ndotl = np.clip(xx * light_dir[0] + yy * light_dir[1] + zz * light_dir[2], 0.0, 1.0)

    # Subtle specular lobe + rim darkening
    half_vec = light_dir + np.array([0.0, 0.0, 1.0])
    half_vec = half_vec / np.linalg.norm(half_vec)
    spec = np.clip(xx * half_vec[0] + yy * half_vec[1] + zz * half_vec[2], 0.0, 1.0) ** 14
    rim = (1.0 - zz) ** 1.65

    c_hi = np.array(to_rgb(colors["sph_hi"]))
    c_mid = np.array(to_rgb(colors["sph_mid"]))
    c_lo = np.array(to_rgb(colors["sph_lo"]))

    # Map shading value smoothly across lo -> mid -> hi
    shade = np.clip(0.22 + 0.68 * ndotl + 0.25 * spec - 0.22 * rim, 0.0, 1.0)
    rgb = np.zeros((res, res, 4), dtype=float)
    t_lo = np.clip(shade * 2.0, 0.0, 1.0)
    t_hi = np.clip((shade - 0.5) * 2.0, 0.0, 1.0)
    base = np.where(
        shade[..., None] < 0.5,
        c_lo[None, None, :] * (1.0 - t_lo[..., None]) + c_mid[None, None, :] * t_lo[..., None],
        c_mid[None, None, :] * (1.0 - t_hi[..., None]) + c_hi[None, None, :] * t_hi[..., None],
    )
    rgb[..., :3] = np.clip(base, 0.0, 1.0)
    rgb[..., 3] = np.where(mask, 0.78, 0.0)

    # Soft translucent base layer behind back curves, and very subtle sheen in front
    ax.imshow(rgb, extent=[-1.0, 1.0, -1.0, 1.0], origin="lower",
              interpolation="bicubic", zorder=2)

    # Crisp thin outer rim contour
    rim_circle = Circle((0.0, 0.0), 1.0, fill=False,
                        edgecolor=colors["sph_rim"], lw=0.95, zorder=10)
    ax.add_patch(rim_circle)

    # Faint translucent front glaze so back curves look genuinely inside glass
    glaze = Circle((0.0, 0.0), 1.0, facecolor=colors["sph_hi"],
                   edgecolor="none", alpha=0.07, zorder=8)
    ax.add_patch(glaze)


def draw_grid_lines(ax, colors):
    """Subtle dashed equator, latitudes, and meridians."""
    th = np.linspace(0.0, 2.0 * np.pi, 240)
    # Equator
    eq = sph_to_cart(np.full_like(th, 90.0), np.rad2deg(th))
    draw_sphere_curve(ax, eq, colors["grid"], lw_front=0.85, lw_back=0.70,
                      alpha_front=0.68, alpha_back=0.40, z_front=9, z_back=3)
    # Latitude circles (+/-45 deg)
    for phi_d in (45.0, 135.0):
        lat = sph_to_cart(np.full_like(th, phi_d), np.rad2deg(th))
        draw_sphere_curve(ax, lat, colors["grid"], lw_front=0.55, lw_back=0.45,
                          alpha_front=0.38, alpha_back=0.22, z_front=9, z_back=3)
    # Meridians (S1-S3 and S2-S3 planes, plus 45 deg diagonals)
    phi_arr = np.linspace(0.0, 180.0, 160)
    for th_d in (0.0, 90.0, 180.0, 270.0):
        mer = sph_to_cart(phi_arr, np.full_like(phi_arr, th_d))
        u, v, w = proj(mer)
        # Dotted subtle meridian
        for flag, al, z in ((True, 0.42, 9), (False, 0.24, 3)):
            seg = w >= 0.0 if flag else w < 0.0
            uu = np.where(seg, u, np.nan)
            vv = np.where(seg, v, np.nan)
            ax.plot(uu, vv, color=colors["grid"], ls=":", lw=0.65, alpha=al, zorder=z)


def draw_curly_brace(fig, x0, x1, y_base, height, color="#111111", lw=1.6):
    """Draw a wide horizontal publication-grade curly brace pointing upward."""
    xm = 0.5 * (x0 + x1)
    r = 0.018
    verts = [
        (x0, y_base),
        (x0, y_base + height * 0.65),
        (x0 + r * 0.3, y_base + height * 0.65),
        (x0 + r, y_base + height * 0.65),
        (xm - r * 1.4, y_base + height * 0.65),
        (xm - r * 0.4, y_base + height * 0.65),
        (xm, y_base + height),
        (xm + r * 0.4, y_base + height * 0.65),
        (xm + r * 1.4, y_base + height * 0.65),
        (x1 - r, y_base + height * 0.65),
        (x1 - r * 0.3, y_base + height * 0.65),
        (x1, y_base + height * 0.65),
        (x1, y_base),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE3, MplPath.CURVE3,
        MplPath.LINETO,
        MplPath.CURVE3, MplPath.CURVE3,
        MplPath.CURVE3,
        MplPath.CURVE3, MplPath.CURVE3,
        MplPath.LINETO,
        MplPath.CURVE3, MplPath.CURVE3,
        MplPath.CURVE3,
    ]
    # Use clean 4-part cubic bezier for crisp symmetric peak & rounded ends
    dx = x1 - x0
    k = 0.015 * dx / 0.87
    path_verts = [
        (x0, y_base),
        (x0, y_base + height * 0.55),
        (x0 + k * 0.5, y_base + height * 0.55),
        (x0 + k, y_base + height * 0.55),
        (xm - k * 1.6, y_base + height * 0.55),
        (xm - k * 0.4, y_base + height * 0.55),
        (xm, y_base + height),
        (xm + k * 0.4, y_base + height * 0.55),
        (xm + k * 1.6, y_base + height * 0.55),
        (x1 - k, y_base + height * 0.55),
        (x1 - k * 0.5, y_base + height * 0.55),
        (x1, y_base + height * 0.55),
        (x1, y_base),
    ]
    # Build polyline smoothly with cubic segments
    v_smooth = [
        (x0, y_base),
        (x0, y_base + height * 0.52), (x0 + k * 0.35, y_base + height * 0.55), (x0 + k * 1.1, y_base + height * 0.55),
        (xm - k * 1.4, y_base + height * 0.55),
        (xm - k * 0.45, y_base + height * 0.55), (xm - k * 0.12, y_base + height * 0.72), (xm, y_base + height),
        (xm + k * 0.12, y_base + height * 0.72), (xm + k * 0.45, y_base + height * 0.55), (xm + k * 1.4, y_base + height * 0.55),
        (x1 - k * 1.1, y_base + height * 0.55),
        (x1 - k * 0.35, y_base + height * 0.55), (x1, y_base + height * 0.52), (x1, y_base),
    ]
    c_smooth = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
    ]
    _ = verts, codes, path_verts
    patch = PathPatch(
        MplPath(v_smooth, c_smooth),
        transform=fig.transFigure,
        facecolor="none", edgecolor=color, lw=lw,
        capstyle="round", joinstyle="round", clip_on=False
    )
    fig.add_artist(patch)


# ---------------------------------------------------------------------------
# Polarization / Vector State Inset Boxes
# ---------------------------------------------------------------------------
def add_state_box(fig, cx, cy, size_w, kind, colors,
                  label_top=None, label_bot=None):
    """Draw a square inset box with white crosshairs and dark state glyph."""
    fig_w, fig_h = fig.get_size_inches()
    size_h = size_w * (fig_w / fig_h)
    iax = fig.add_axes([cx - size_w / 2.0, cy - size_h / 2.0, size_w, size_h])
    iax.set_xlim(-1.0, 1.0)
    iax.set_ylim(-1.0, 1.0)
    iax.set_aspect("equal")
    iax.axis("off")

    bg = colors["box_bg"]
    fg = colors["box_fg"]
    iax.add_patch(Rectangle((-1.0, -1.0), 2.0, 2.0, facecolor=bg, edgecolor="none", zorder=0))
    # Crisp white crosshair
    iax.plot([-1.0, 1.0], [0.0, 0.0], color="#FFFFFF", lw=1.05, zorder=1)
    iax.plot([0.0, 0.0], [-1.0, 1.0], color="#FFFFFF", lw=1.05, zorder=1)

    lw_sym = 2.45
    if kind == "right":
        arr = FancyArrowPatch((-0.78, 0.0), (0.82, 0.0),
                              arrowstyle="-|>,head_length=7.2,head_width=4.4",
                              color=fg, lw=lw_sym, mutation_scale=1.0, zorder=3)
        iax.add_patch(arr)
    elif kind == "up":
        arr = FancyArrowPatch((0.0, -0.78), (0.0, 0.82),
                              arrowstyle="-|>,head_length=7.2,head_width=4.4",
                              color=fg, lw=lw_sym, mutation_scale=1.0, zorder=3)
        iax.add_patch(arr)
    elif kind == "diag_up":
        arr = FancyArrowPatch((-0.62, -0.62), (0.66, 0.66),
                              arrowstyle="-|>,head_length=7.2,head_width=4.4",
                              color=fg, lw=lw_sym, mutation_scale=1.0, zorder=3)
        iax.add_patch(arr)
    elif kind == "diag_down":
        arr = FancyArrowPatch((-0.62, 0.62), (0.66, -0.66),
                              arrowstyle="-|>,head_length=7.2,head_width=4.4",
                              color=fg, lw=lw_sym, mutation_scale=1.0, zorder=3)
        iax.add_patch(arr)
    elif kind == "ccw_circle":
        r = 0.72
        th = np.linspace(0, 2 * np.pi, 180)
        iax.plot(r * np.cos(th), r * np.sin(th), color=fg, lw=lw_sym, zorder=3)
        ang = np.deg2rad(-50.0)
        ang2 = np.deg2rad(-26.0)
        arr = FancyArrowPatch((r * np.cos(ang), r * np.sin(ang)),
                              (r * np.cos(ang2), r * np.sin(ang2)),
                              arrowstyle="-|>,head_length=6.4,head_width=3.9",
                              color=fg, lw=1.0, mutation_scale=1.0, zorder=4)
        iax.add_patch(arr)
    elif kind == "cw_circle":
        r = 0.72
        th = np.linspace(0, 2 * np.pi, 180)
        iax.plot(r * np.cos(th), r * np.sin(th), color=fg, lw=lw_sym, zorder=3)
        ang = np.deg2rad(-26.0)
        ang2 = np.deg2rad(-56.0)
        arr = FancyArrowPatch((r * np.cos(ang), r * np.sin(ang)),
                              (r * np.cos(ang2), r * np.sin(ang2)),
                              arrowstyle="-|>,head_length=6.4,head_width=3.9",
                              color=fg, lw=1.0, mutation_scale=1.0, zorder=4)
        iax.add_patch(arr)
    elif kind == "h_ellipse":
        rx, ry = 0.76, 0.34
        th = np.linspace(0, 2 * np.pi, 180)
        iax.plot(rx * np.cos(th), ry * np.sin(th), color=fg, lw=lw_sym, zorder=3)
        ang = np.deg2rad(-44.0)
        ang2 = np.deg2rad(-10.0)
        arr = FancyArrowPatch((rx * np.cos(ang), ry * np.sin(ang)),
                              (rx * np.cos(ang2), ry * np.sin(ang2)),
                              arrowstyle="-|>,head_length=6.0,head_width=3.6",
                              color=fg, lw=1.0, mutation_scale=1.0, zorder=4)
        iax.add_patch(arr)
    elif kind == "v_ellipse":
        rx, ry = 0.34, 0.76
        th = np.linspace(0, 2 * np.pi, 180)
        iax.plot(rx * np.cos(th), ry * np.sin(th), color=fg, lw=lw_sym, zorder=3)
        ang = np.deg2rad(72.0)
        ang2 = np.deg2rad(32.0)
        arr = FancyArrowPatch((rx * np.cos(ang), ry * np.sin(ang)),
                              (rx * np.cos(ang2), ry * np.sin(ang2)),
                              arrowstyle="-|>,head_length=6.0,head_width=3.6",
                              color=fg, lw=1.0, mutation_scale=1.0, zorder=4)
        iax.add_patch(arr)

    if label_top:
        fig.text(cx, cy + size_h / 2.0 + 0.015, label_top,
                 ha="center", va="bottom", fontsize=11.8, color="#1A1A1A")
    if label_bot:
        fig.text(cx, cy - size_h / 2.0 - 0.015, label_bot,
                 ha="center", va="top", fontsize=11.8, color="#1A1A1A")


# ---------------------------------------------------------------------------
# Main Plot
# ---------------------------------------------------------------------------
def build_figure():
    colors = _resolve_colors()
    fig = plt.figure(figsize=(6.4, 7.2), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact AR=0.889 with bbox_inches="tight"
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")
    ax_bg.scatter([0.005, 0.995], [0.005, 0.995], s=1, color="#FFFFFF", alpha=0.01, lw=0)

    # Top horizontal curly brace
    draw_curly_brace(fig, 0.072, 0.946, 0.938, 0.022, color="#111111", lw=1.65)

    # Panel label 'e'
    fig.text(0.044, 0.896, "e", fontsize=17.0, fontweight="bold",
             color="#111111", ha="left", va="center")

    # Top-right Legend (hollow orange diamond + hollow black square)
    leg_x = 0.818
    ax_bg.scatter([leg_x], [0.896], s=74, marker="D", facecolor="#FFFFFF",
                  edgecolor=colors["orange"], linewidths=2.2, zorder=20)
    fig.text(leg_x + 0.028, 0.896, r"奇点 $\mathrm{P}_1$", fontsize=11.5,
             color="#1A1A1A", ha="left", va="center")

    ax_bg.scatter([leg_x], [0.854], s=72, marker="s", facecolor="#FFFFFF",
                  edgecolor="#141414", linewidths=2.2, zorder=20)
    fig.text(leg_x + 0.028, 0.854, r"奇点 $\mathrm{P}_2$", fontsize=11.5,
             color="#1A1A1A", ha="left", va="center")

    # Main 3D sphere axes (exact circle centered at (0.500, 0.484), radius rx=0.305)
    sph_cx, sph_cy = 0.500, 0.484
    sph_r_in = 0.305 * 6.4  # inches
    lim = 1.24
    half_w = sph_r_in * lim / 6.4
    half_h = sph_r_in * lim / 7.2
    ax = fig.add_axes([sph_cx - half_w, sph_cy - half_h, 2.0 * half_w, 2.0 * half_h])
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axis("off")

    # 1. Sphere surface & subtle grid
    draw_sphere_shading(ax, colors, res=480)
    draw_grid_lines(ax, colors)

    # 2. Coordinate Axes (S1, S2, S3)
    axis_col = "#4A4A4A"
    # Negative extensions slightly beyond rim
    for vec, lneg, lpos, lbl, loff in [
        (np.array([1.0, 0.0, 0.0]), 1.08, 1.24, r"$S_1$", (-0.09, -0.06)),
        (np.array([0.0, 1.0, 0.0]), 1.08, 1.22, r"$S_2$", (0.04, -0.11)),
        (np.array([0.0, 0.0, 1.0]), 1.32, 1.37, r"$S_3$", (0.105, -0.01)),
    ]:
        u0, v0, _ = proj(-lneg * vec)
        u1, v1, _ = proj(lpos * vec)
        ax.plot([u0, u1], [v0, v1], color=axis_col, lw=1.15, zorder=11)
        # Arrowhead at positive end
        ua, va, _ = proj((lpos - 0.07) * vec)
        arr = FancyArrowPatch((ua, va), (u1, v1),
                              arrowstyle="-|>,head_length=10.0,head_width=5.4",
                              color="#222222", lw=1.1, mutation_scale=1.0, zorder=12)
        ax.add_patch(arr)
        ax.text(u1 + loff[0], v1 + loff[1], lbl, fontsize=13.0,
                color="#1A1A1A", ha="center", va="center", zorder=25)

    # 3. Reference ray to X1 & angle arcs (phi, theta)
    x1_sph = (132.0, 86.0)
    x1_pt = sph_to_cart(*x1_sph)
    u_x1, v_x1, _ = proj(x1_pt)
    arr_x1 = FancyArrowPatch((0.0, 0.0), (u_x1, v_x1),
                             arrowstyle="-|>,head_length=6.8,head_width=3.6",
                             color="#6A6A6A", lw=0.95, mutation_scale=1.0, zorder=11)
    ax.add_patch(arr_x1)

    # Polar angle phi arc (from +S3 to X1 ray in the plane of +S3 and X1)
    phi_arc_ang = np.linspace(0.0, x1_sph[0], 70)
    phi_arc_pts = 0.45 * sph_to_cart(phi_arc_ang, np.full_like(phi_arc_ang, x1_sph[1]))
    up, vp, _ = proj(phi_arc_pts)
    ax.plot(up, vp, color="#2D2D2D", lw=1.0, zorder=12)
    arr_phi = FancyArrowPatch((up[-3], vp[-3]), (up[-1], vp[-1]),
                              arrowstyle="-|>,head_length=5.5,head_width=3.0",
                              color="#2D2D2D", lw=0.9, mutation_scale=1.0, zorder=12)
    ax.add_patch(arr_phi)
    um, vm, _ = proj(0.55 * sph_to_cart(58.0, x1_sph[1]))
    ax.text(um, vm, r"$\phi$", fontsize=12.5, color="#1A1A1A", ha="center", va="center", zorder=25)

    # Azimuthal angle theta arc (in equatorial plane from +S1 toward X1 azimuth)
    th_arc_ang = np.linspace(0.0, x1_sph[1] * 0.86, 60)
    th_arc_pts = 0.46 * sph_to_cart(np.full_like(th_arc_ang, 90.0), th_arc_ang)
    ut, vt, _ = proj(th_arc_pts)
    ax.plot(ut, vt, color="#2D2D2D", lw=1.0, zorder=12)
    arr_th = FancyArrowPatch((ut[-3], vt[-3]), (ut[-1], vt[-1]),
                             arrowstyle="-|>,head_length=5.5,head_width=3.0",
                             color="#2D2D2D", lw=0.9, mutation_scale=1.0, zorder=12)
    ax.add_patch(arr_th)
    umt, vmt, _ = proj(0.58 * sph_to_cart(90.0, 32.0))
    ax.text(umt - 0.02, vmt - 0.03, r"$\vartheta$", fontsize=12.5,
            color="#1A1A1A", ha="center", va="center", zorder=25)

    # 4. Four Smooth 3D Spherical Trajectories
    # --- Red Trajectory (closed loop through black dot (90,90) and X2) ---
    x2_red_sph = (44.0, -86.0)
    red_ctrl = [
        (90.0, 90.0),    # black dot (+S2)
        (93.0, 128.0),   # outer right bulge touching rim
        (74.0, 146.0),   # curving up-right (goes to back)
        (46.0, 162.0),   # back upper-right
        (20.0, 200.0),   # back top arching behind P2
        x2_red_sph,      # X2 (red dot on upper front-left)
        (56.0, -56.0),   # drops steeply down-left
        (76.0, -32.0),   # front-left rim
        (94.0, -6.0),    # crosses near +S1
        (100.0, 24.0),   # broad lower front sweep
        (97.0, 58.0),    # approaching black dot from lower-left
    ]
    red_pts = interp_sphere_curve(red_ctrl, n_samples=480, closed=True)
    draw_sphere_curve(ax, red_pts, colors["red"], lw_front=2.5, lw_back=1.8,
                      alpha_front=0.96, alpha_back=0.40)
    draw_curve_arrow(ax, red_pts, frac=0.025, color=colors["red"], size=0.98, reverse=True)
    draw_curve_arrow(ax, red_pts, frac=0.525, color=colors["red"], size=0.98, reverse=False)

    # --- Purple Trajectory (front arc +S1 -> X2 -> PS2 -> black dot; back arc X2 -> back-right -> black dot) ---
    x2_pur_sph = (40.0, -74.0)
    pur_front_ctrl = [
        (90.0, 0.0),     # +S1
        (70.0, -18.0),   # front-left rising
        (52.0, -44.0),   # front upper-left
        x2_pur_sph,      # X2 (purple dot)
        (22.0, -38.0),   # arching over upper-front
        (11.0, 26.0),    # passing right across top of P2
        (26.0, 74.0),    # front-right descending
        (58.0, 86.0),    # approaching black dot
        (90.0, 90.0),    # black dot (+S2)
    ]
    pur_front = interp_sphere_curve(pur_front_ctrl, n_samples=320, closed=False)
    draw_sphere_curve(ax, pur_front, colors["purple"], lw_front=2.55, lw_back=1.85)
    draw_curve_arrow(ax, pur_front, frac=0.055, color=colors["purple"], size=0.98, reverse=True)
    draw_curve_arrow(ax, pur_front, frac=0.445, color=colors["purple"], size=0.96, reverse=True)

    pur_back_ctrl = [
        x2_pur_sph,
        (28.0, -135.0),
        (34.0, 185.0),
        (56.0, 148.0),
        (76.0, 122.0),
        (90.0, 90.0),
    ]
    pur_back = interp_sphere_curve(pur_back_ctrl, n_samples=260, closed=False)
    draw_sphere_curve(ax, pur_back, colors["purple"], lw_front=2.2, lw_back=1.85,
                      alpha_front=0.92, alpha_back=0.42)
    draw_curve_arrow(ax, pur_back, frac=0.60, color=colors["purple"], size=0.94, reverse=False, alpha=0.46)

    # --- Green Trajectory (X1 -> bottom-front -> +S1, X1 -> black dot -> back-right, X1 -> faded PS1) ---
    x1_grn_sph = (128.0, 94.0)
    grn_front_ctrl = [
        (90.0, 0.0),     # +S1
        (116.0, 22.0),
        (132.0, 56.0),
        x1_grn_sph,      # X1 (green dot)
        (116.0, 100.0),
        (90.0, 90.0),    # black dot (+S2)
    ]
    grn_front = interp_sphere_curve(grn_front_ctrl, n_samples=320, closed=False)
    draw_sphere_curve(ax, grn_front, colors["green"], lw_front=2.55, lw_back=1.85)
    draw_curve_arrow(ax, grn_front, frac=0.075, color=colors["green"], size=0.98, reverse=True)

    grn_back_ctrl = [
        (90.0, 90.0),    # black dot (+S2)
        (78.0, 118.0),
        (68.0, 145.0),
        (80.0, 174.0),
    ]
    grn_back = interp_sphere_curve(grn_back_ctrl, n_samples=180, closed=False)
    draw_sphere_curve(ax, grn_back, colors["green"], lw_front=2.1, lw_back=1.85,
                      alpha_front=0.88, alpha_back=0.42)
    draw_curve_arrow(ax, grn_back, frac=0.58, color=colors["green"], size=0.94, reverse=False, alpha=0.48)

    # Faded green connector curving from X1 to PS1 (-S3)
    grn_ps1_ctrl = [
        x1_grn_sph,
        (146.0, 78.0),
        (164.0, 52.0),
        (180.0, 0.0),
    ]
    grn_ps1 = interp_sphere_curve(grn_ps1_ctrl, n_samples=140, closed=False)
    up1, vp1, _ = proj(grn_ps1)
    ax.plot(up1, vp1, color=colors["green"], lw=1.8, alpha=0.38, solid_capstyle="round", zorder=4)
    draw_curve_arrow(ax, grn_ps1, frac=0.72, color=colors["green"], size=0.90, alpha=0.42)

    # --- Blue Trajectory (tight closed loop on lower front-right connecting black dot & X1) ---
    x1_blu_sph = (130.0, 82.0)
    blu_ctrl = [
        (90.0, 90.0),    # black dot (+S2)
        (104.0, 66.0),   # left bulge toward center-front
        (119.0, 54.0),
        (131.0, 64.0),
        x1_blu_sph,      # X1 (blue dot)
        (124.0, 102.0),  # right side returning up
        (106.0, 118.0),  # slight right loop
        (92.0, 108.0),
    ]
    blu_pts = interp_sphere_curve(blu_ctrl, n_samples=320, closed=True)
    draw_sphere_curve(ax, blu_pts, colors["blue"], lw_front=2.45, lw_back=1.75)
    draw_curve_arrow(ax, blu_pts, frac=0.048, color=colors["blue"], size=0.98, reverse=True)

    # 5. Key Markers on the Sphere
    # Black solid reference dot at +S2 = (0, 1, 0)
    ub, vb, _ = proj(np.array([0.0, 1.0, 0.0]))
    ax.scatter([ub], [vb], s=54, color="#141414", edgecolor="#141414", zorder=22)

    # X1 dots (blue & green)
    ux1b, vx1b, _ = proj(sph_to_cart(*x1_blu_sph))
    ux1g, vx1g, _ = proj(sph_to_cart(*x1_grn_sph))
    ax.scatter([ux1b], [vx1b], s=54, color=colors["blue"], edgecolor=colors["blue"], zorder=22)
    ax.scatter([ux1g], [vx1g], s=54, color=colors["green"], edgecolor=colors["green"], zorder=22)
    ax.text(0.5 * (ux1b + ux1g) + 0.01, 0.5 * (vx1b + vx1g) - 0.14, r"$X_1$",
            fontsize=13.0, color="#1A1A1A", ha="center", va="center", zorder=25)

    # X2 dots (red & purple)
    ux2r, vx2r, _ = proj(sph_to_cart(*x2_red_sph))
    ux2p, vx2p, _ = proj(sph_to_cart(*x2_pur_sph))
    ax.scatter([ux2r], [vx2r], s=54, color=colors["red"], edgecolor=colors["red"], zorder=22)
    ax.scatter([ux2p], [vx2p], s=54, color=colors["purple"], edgecolor=colors["purple"], zorder=22)
    ax.text(0.5 * (ux2r + ux2p) - 0.09, 0.5 * (vx2r + vx2p) + 0.15, r"$X_2$",
            fontsize=13.0, color="#1A1A1A", ha="center", va="center", zorder=25)

    # Hollow black square P2 at +S3 (0, 0, 1)
    up2, vp2, _ = proj(np.array([0.0, 0.0, 1.0]))
    ax.scatter([up2], [vp2], s=98, marker="s", facecolor="none",
               edgecolor="#141414", linewidths=2.4, zorder=23)

    # Hollow orange diamond P1 at -S3 (0, 0, -1)
    up1m, vp1m, _ = proj(np.array([0.0, 0.0, -1.0]))
    ax.scatter([up1m], [vp1m], s=104, marker="D", facecolor="none",
               edgecolor=colors["orange"], linewidths=2.5, zorder=23)

    # 6. Eight Polarization / State Inset Boxes around the sphere
    bw = 0.096
    add_state_box(fig, 0.499, 0.882, bw, "right", colors, label_bot=r"$|\,1\,\rangle$")
    add_state_box(fig, 0.275, 0.829, bw, "h_ellipse", colors)
    add_state_box(fig, 0.112, 0.683, bw, "ccw_circle", colors, label_bot=r"$|\,$逆旋$\,\rangle$")
    add_state_box(fig, 0.887, 0.683, bw, "diag_down", colors)
    add_state_box(fig, 0.111, 0.285, bw, "diag_up", colors)
    add_state_box(fig, 0.888, 0.285, bw, "cw_circle", colors, label_top="基准态", label_bot=r"$|\,$顺旋$\,\rangle$")
    add_state_box(fig, 0.723, 0.138, bw, "v_ellipse", colors)
    add_state_box(fig, 0.499, 0.085, bw, "up", colors, label_top=r"$|\,2\,\rangle$")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
