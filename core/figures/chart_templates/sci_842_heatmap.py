# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Arc, Circle, FancyArrowPatch, Polygon, Wedge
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


def _resolve_colors():
    """Return diverging colormap plus accent/pie colors respecting theme overrides."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_low = cmap(0.12)
        c_high = cmap(0.88)
        pie_a = cmap(0.28)
        pie_b = cmap(0.76)
        return cmap, c_low, c_high, pie_a, pie_b, c_low, c_high

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#D9534F", "#2B6CB0"]
        c_low = pal[0]
        c_high = pal[1] if len(pal) > 1 else "#2B6CB0"
        c_mid = "#ECEBF0"
        cmap = LinearSegmentedColormap.from_list(
            "custom_div", [c_low, c_mid, c_high], N=256
        )
        pie_a = cmap(0.24)
        pie_b = cmap(0.76)
        return cmap, c_low, c_high, pie_a, pie_b, c_low, c_high

    # Exact reference palette (Min -> Mid -> Max)
    stops = [
        (0.00, "#E9506A"),
        (0.22, "#CA7F95"),
        (0.50, "#D6D1DA"),
        (0.78, "#8B9EC9"),
        (1.00, "#3D5B9E"),
    ]
    cmap = LinearSegmentedColormap.from_list("ref_div", stops, N=256)
    return cmap, "#C93351", "#41649A", "#FBC2C4", "#B0B5EF", "#D1435E", "#3F65A6"


def _hex_vertices(cx, cy, radius):
    """Pointy-top hexagon vertices (angles 90, 150, 210, 270, 330, 30 deg)."""
    angles = np.deg2rad([90, 150, 210, 270, 330, 30])
    return np.column_stack([cx + radius * np.cos(angles), cy + radius * np.sin(angles)])


def _point_in_hex_mask(X, Y, R):
    """Vectorized inside-test for a pointy-top hexagon centered at (0, 0)."""
    ax = np.abs(X)
    ay = np.abs(Y)
    w = np.sqrt(3.0) * 0.5 * R
    return (ax <= w) & (ay + ax / np.sqrt(3.0) <= R)


def _fluid_cutout_mask(X, Y, R):
    """White circular cutouts at 30, 150, 270 deg (large) and tiny arcs at 90, 210, 330 deg."""
    inside = _point_in_hex_mask(X, Y, R)
    # Large scatterers centered at the 3 vertices (30, 150, 270 deg)
    r_big = 0.44 * R
    for ang_deg in (30.0, 150.0, 270.0):
        ang = np.deg2rad(ang_deg)
        sx = R * np.cos(ang)
        sy = R * np.sin(ang)
        inside &= ((X - sx) ** 2 + (Y - sy) ** 2) >= r_big ** 2
    # Smaller notches centered at the other 3 vertices (90, 210, 330 deg)
    r_small = 0.165 * R
    for ang_deg in (90.0, 210.0, 330.0):
        ang = np.deg2rad(ang_deg)
        sx = R * np.cos(ang)
        sy = R * np.sin(ang)
        inside &= ((X - sx) ** 2 + (Y - sy) ** 2) >= r_small ** 2
    return inside


def _fluid_fields(X, Y, R, mode="p_minus"):
    """Analytical surrogate fields for fluid-domain pressure and velocity flux."""
    xn = X / R
    yn = Y / R
    r = np.hypot(xn, yn)
    theta = np.arctan2(yn, xn)

    if mode == "p_minus":
        # Central coral-red region extending slightly left/right, deep blue at 90, 210, 330 deg
        tri_lobe = np.cos(3.0 * (theta - np.pi / 2.0))
        field = (
            -0.88 * np.exp(-(r / 0.44) ** 2)
            + 1.05 * (r ** 1.45) * (0.48 + 0.52 * tri_lobe)
            + 0.16 * np.exp(-((xn + 0.18) ** 2 + (yn - 0.18) ** 2) / 0.14)
            - 0.22 * np.exp(-((xn - 0.05) ** 2 + (yn + 0.22) ** 2) / 0.14)
        )
        # Normalize to [-0.95, 0.96]
        field = np.clip(field * 0.95, -0.96, 0.96)
        # Velocity arrows: strong leftward flow in upper half, gentle inward/swirling below
        vx = -0.78 * np.exp(-((yn - 0.20) / 0.42) ** 2) + 0.25 * yn - 0.18 * xn * np.exp(-r ** 2 / 0.35)
        vy = -0.40 * xn * np.exp(-((yn + 0.10) / 0.45) ** 2) + 0.22 * np.sin(2.5 * xn) * np.exp(-(r / 0.72) ** 2)
        # Local vortex-like swirl around bottom-center
        dx = xn + 0.02
        dy = yn + 0.18
        rs2 = dx ** 2 + dy ** 2 + 0.05
        vx += -0.18 * dy / rs2 * np.exp(-rs2 / 0.20)
        vy += 0.18 * dx / rs2 * np.exp(-rs2 / 0.20)
        return field, vx, vy
    else:
        # q+ mode: deep red circular peak at center, pink ring, deep blue outer lobes (90, 210, 330)
        tri_lobe = np.cos(3.0 * (theta - np.pi / 2.0))
        field = (
            -1.08 * np.exp(-(r / 0.33) ** 2)
            + 0.98 * np.clip((r - 0.22) / 0.68, 0.0, 1.3) ** 1.15 * (0.68 + 0.32 * tri_lobe)
            - 0.10 * np.exp(-(r / 0.56) ** 2)
        )
        field = np.clip(field * 0.95, -0.98, 0.98)
        # Clean CCW circular vortex around center
        ang_w = np.exp(-((r - 0.46) / 0.36) ** 2) + 0.28
        vx = -np.sin(theta) * ang_w - 0.10 * np.cos(3.0 * theta)
        vy = np.cos(theta) * ang_w - 0.10 * np.sin(3.0 * theta)
        return field, vx, vy


def _solid_fields(X, Y, R, row, phi):
    """Analytical harmonic Z-displacement and in-plane displacement vectors for 2x6 solid grid."""
    xn = X / R
    yn = Y / R
    r = np.hypot(xn, yn)
    # Corner basis Gaussians aligned to pointy-top hexagon vertices
    def blob(ang_deg, rad_f=0.80, sigma=0.38):
        ang = np.deg2rad(ang_deg)
        cx = rad_f * np.cos(ang)
        cy = rad_f * np.sin(ang)
        return np.exp(-((xn - cx) ** 2 + (yn - cy) ** 2) / (2.0 * sigma ** 2))

    # Basis functions for top (90), LR (330), LL (210), L (180), R (0), B (270)
    b_T = blob(90.0, 0.86, 0.34)
    b_LR = blob(330.0, 0.86, 0.34)
    b_LL = blob(210.0, 0.86, 0.34)
    b_L = blob(180.0, 0.78, 0.35)
    b_R = blob(0.0, 0.78, 0.35)
    b_B = blob(270.0, 0.84, 0.35)
    b_UL = blob(150.0, 0.78, 0.36)
    b_UR = blob(30.0, 0.78, 0.36)

    c = np.cos(phi)
    s = np.sin(phi)

    if row == 0:
        # Row 1 (CW red arrow):
        # pi/3, 2pi/3 -> Blue at T, Red at LR
        # pi -> soft Blue at LL, soft Red at LR
        # 4pi/3, 5pi/3 -> Red at T, Blue at LR
        # 2pi -> Red at LL, Blue at LR
        v_s = 1.18 * b_T - 1.12 * b_LR + 0.16 * b_LL
        v_c = -0.68 * b_LL + 0.62 * b_LR - 0.18 * b_T + 0.15 * b_UR - 0.15 * b_UL
        field = v_c * c + v_s * s
        # Subtle edge emphasis so center stays calm silver-lavender
        field *= 0.25 + 0.85 * np.clip(r, 0.0, 1.0) ** 0.75
        # In-plane vectors: pure horizontal at pi (right) & 2pi (left); swirling vertical-diag at pi/3..5pi/3
        ux_c = -0.95 * (1.0 - 0.22 * r ** 2)
        uy_c = 0.28 * xn * yn
        ux_s = 0.58 * yn - 0.28 * np.sin(2.5 * xn) * np.cos(1.8 * yn)
        uy_s = -0.92 * np.abs(xn) * np.sign(xn + 1e-6) * 0.25 - 0.85 * np.cos(1.9 * xn) * (0.3 + 0.7 * yn)
        ux_s = 0.62 * np.sin(2.2 * yn) - 0.30 * xn
        uy_s = -0.78 * np.exp(-(xn / 0.62) ** 2) + 0.42 * xn * yn + 0.25 * (xn ** 2 - 0.25)
        ux = ux_c * c + ux_s * s
        uy = uy_c * c + uy_s * s
    else:
        # Row 2 (CCW blue arrow):
        # pi/3 -> Red on L, Blue on R
        # 2pi/3 -> Blue at B (& soft T), Red on R
        # pi -> Blue on L, Red on R
        # 4pi/3 -> Red at B, Blue on L & R
        # 5pi/3 -> Red at B, Blue on L & R
        # 2pi -> Red on L, Blue on R
        # Slight phase offset (+0.18 rad) gives the exact asymmetric 2pi/3 & 5pi/3 transition
        u_c = -1.18 * b_L + 1.14 * b_R - 0.22 * b_UL + 0.20 * b_UR
        u_s = 1.24 * b_B - 0.44 * b_R - 0.46 * b_L + 0.36 * b_T
        field = u_c * np.cos(phi + 0.14) + u_s * np.sin(phi + 0.14)
        field *= 0.28 + 0.88 * np.clip(r, 0.0, 1.0) ** 0.82
        # In-plane vectors: rotating quadrupole/shear + dipole flow matching reference
        ux_c = -0.58 * yn + 0.68 * np.sin(2.0 * yn)
        uy_c = 0.80 * np.sin(2.2 * xn) - 0.25 * xn
        ux_s = -0.72 * np.cos(2.1 * yn)
        uy_s = -0.82 * np.sign(xn) * np.exp(-((np.abs(xn) - 0.42) / 0.38) ** 2) * np.sign(yn + 0.05)
        ux = ux_c * np.cos(phi + 0.35) + ux_s * np.sin(phi + 0.35)
        uy = uy_c * np.cos(phi + 0.35) + uy_s * np.sin(phi + 0.35)

    field = np.clip(field * 0.96, -0.98, 0.98)
    return field, ux, uy


def _draw_curved_arrow(ax, cx, cy, r, color, clockwise=False):
    """Draw a bold circular arc arrow with a crisp solid triangular head."""
    if clockwise:
        # Gap on upper-right, arc sweeps clockwise, head points downward-right at ~50 deg
        theta1, theta2 = 42.0, 322.0
        arc = Arc(
            (cx, cy), 2 * r, 2 * r, angle=0, theta1=theta1, theta2=theta2,
            color=color, lw=2.8, capstyle="round", zorder=6
        )
        ax.add_patch(arc)
        ang = np.deg2rad(theta1)
        x_end = cx + r * np.cos(ang)
        y_end = cy + r * np.sin(ang)
        tx, ty = np.sin(ang), -np.cos(ang)
        nx, ny = np.cos(ang), np.sin(ang)
    else:
        # Counter-clockwise arc, gap on upper-right, head points upward-left at ~42 deg
        theta1, theta2 = 42.0, 322.0
        arc = Arc(
            (cx, cy), 2 * r, 2 * r, angle=0, theta1=theta1, theta2=theta2,
            color=color, lw=2.8, capstyle="round", zorder=6
        )
        ax.add_patch(arc)
        ang = np.deg2rad(theta1)
        x_end = cx + r * np.cos(ang)
        y_end = cy + r * np.sin(ang)
        tx, ty = -np.sin(ang), np.cos(ang)
        nx, ny = np.cos(ang), np.sin(ang)

    head_len = 0.50 * r
    head_w = 0.28 * r
    tip = (x_end + 0.18 * r * tx, y_end + 0.18 * r * ty)
    left_pt = (x_end - head_len * 0.65 * tx + head_w * nx, y_end - head_len * 0.65 * ty + head_w * ny)
    right_pt = (x_end - head_len * 0.65 * tx - head_w * nx, y_end - head_len * 0.65 * ty - head_w * ny)
    ax.add_patch(Polygon([tip, left_pt, right_pt], closed=True, facecolor=color, edgecolor="none", zorder=7))


def _draw_fluid_hex(ax, cx, cy, R, mode, cmap):
    """Draw a fluid-domain hexagon with circular scatterer cutouts and black flux arrows."""
    verts = _hex_vertices(cx, cy, R)
    # High-res grid in local coordinates
    n = 260
    xs = np.linspace(-R, R, n)
    ys = np.linspace(-R, R, n)
    X, Y = np.meshgrid(xs, ys)
    mask = _fluid_cutout_mask(X, Y, R)
    field, _, _ = _fluid_fields(X, Y, R, mode=mode)
    field_masked = np.ma.array(field, mask=~mask)

    ax.imshow(
        field_masked,
        extent=[cx - R, cx + R, cy - R, cy + R],
        origin="lower",
        cmap=cmap,
        vmin=-1.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=2,
    )

    # Outer hexagon dashed boundary
    hex_patch = Polygon(
        verts, closed=True, facecolor="none", edgecolor="#222222",
        lw=0.65, ls="--", zorder=4
    )
    ax.add_patch(hex_patch)

    # Crisp thin borders along the 3 large cutouts and 3 small notches, clipped to hexagon
    for ang_deg, r_frac in ((30.0, 0.44), (150.0, 0.44), (270.0, 0.44), (90.0, 0.165), (210.0, 0.165), (330.0, 0.165)):
        ang = np.deg2rad(ang_deg)
        sx = cx + R * np.cos(ang)
        sy = cy + R * np.sin(ang)
        circ = Circle((sx, sy), r_frac * R, facecolor="#FFFFFF", edgecolor="#222222", lw=0.60, zorder=3)
        circ.set_clip_path(Polygon(verts, closed=True, transform=ax.transData))
        ax.add_patch(circ)

    # Quiver arrows placed on a dense hexagonal lattice inside the fluid cavity
    qxs, qys = [], []
    step = 0.185 * R
    for iy in range(-6, 7):
        y0 = iy * step * 0.866
        x_shift = (0.5 * step) if (iy % 2 != 0) else 0.0
        for ix in range(-6, 7):
            x0 = ix * step + x_shift
            if not _fluid_cutout_mask(np.array([x0]), np.array([y0]), R * 0.985)[0]:
                continue
            ok = True
            for ang_deg, r_frac in ((30.0, 0.48), (150.0, 0.48), (270.0, 0.48), (90.0, 0.20), (210.0, 0.20), (330.0, 0.20)):
                ang = np.deg2rad(ang_deg)
                if np.hypot(x0 - R * np.cos(ang), y0 - R * np.sin(ang)) < r_frac * R:
                    ok = False
                    break
            if ok:
                qxs.append(x0)
                qys.append(y0)
    qxs = np.array(qxs)
    qys = np.array(qys)
    _, vx, vy = _fluid_fields(qxs, qys, R, mode=mode)
    mag = np.hypot(vx, vy)
    mag_safe = np.where(mag < 1e-6, 1.0, mag)
    scale_len = (0.195 * R) * (0.56 + 0.44 * np.clip(mag / np.percentile(mag, 90), 0.30, 1.15))
    u_plot = vx / mag_safe * scale_len
    v_plot = vy / mag_safe * scale_len

    ax.quiver(
        cx + qxs, cy + qys, u_plot, v_plot,
        color="#111111", angles="xy", scale_units="xy", scale=1.0,
        width=0.00105, headwidth=3.6, headlength=4.8, headaxislength=4.1,
        minlength=0.5, pivot="mid", zorder=5
    )


def _draw_solid_hex(ax, cx, cy, R, row, phi, cmap):
    """Draw a solid-domain hexagon with white scatterer outline arcs and black arrows."""
    verts = _hex_vertices(cx, cy, R)
    n = 180
    xs = np.linspace(-R, R, n)
    ys = np.linspace(-R, R, n)
    X, Y = np.meshgrid(xs, ys)
    mask = _point_in_hex_mask(X, Y, R)
    field, _, _ = _solid_fields(X, Y, R, row=row, phi=phi)
    field_masked = np.ma.array(field, mask=~mask)

    ax.imshow(
        field_masked,
        extent=[cx - R, cx + R, cy - R, cy + R],
        origin="lower",
        cmap=cmap,
        vmin=-1.0,
        vmax=1.0,
        interpolation="bilinear",
        zorder=2,
    )

    hex_patch = Polygon(
        verts, closed=True, facecolor="none", edgecolor="#1E1E1E",
        lw=0.62, zorder=4
    )
    ax.add_patch(hex_patch)

    # Thin white circular arcs inside hexagon marking the 3 pillar positions
    for ang_deg in (30.0, 150.0, 270.0):
        ang = np.deg2rad(ang_deg)
        sx = cx + R * np.cos(ang)
        sy = cy + R * np.sin(ang)
        circ = Circle((sx, sy), 0.44 * R, facecolor="none", edgecolor="#FFFFFF", lw=0.72, alpha=0.92, zorder=3)
        circ.set_clip_path(Polygon(verts, closed=True, transform=ax.transData))
        ax.add_patch(circ)

    # Quiver grid inside solid hexagon (slender dense needles matching Nat Mater style)
    qxs, qys = [], []
    step = 0.228 * R
    for iy in range(-5, 6):
        y0 = iy * step * 0.866
        x_shift = (0.5 * step) if (iy % 2 != 0) else 0.0
        for ix in range(-5, 6):
            x0 = ix * step + x_shift
            if _point_in_hex_mask(np.array([x0]), np.array([y0]), R * 0.89)[0]:
                qxs.append(x0)
                qys.append(y0)
    qxs = np.array(qxs)
    qys = np.array(qys)
    _, vx, vy = _solid_fields(qxs, qys, R, row=row, phi=phi)
    mag = np.hypot(vx, vy)
    mag_safe = np.where(mag < 1e-6, 1.0, mag)
    p90 = np.percentile(mag, 90) if len(mag) else 1.0
    scale_len = (0.245 * R) * (0.50 + 0.50 * np.clip(mag / max(p90, 1e-6), 0.30, 1.15))
    u_plot = vx / mag_safe * scale_len
    v_plot = vy / mag_safe * scale_len

    ax.quiver(
        cx + qxs, cy + qys, u_plot, v_plot,
        color="#111111", angles="xy", scale_units="xy", scale=1.0,
        width=0.00088, headwidth=3.3, headlength=4.5, headaxislength=3.9,
        minlength=0.5, pivot="mid", zorder=5
    )


def _draw_colorbar(fig, rect, cmap, label_text, label_x_pad=0.008):
    """Draw a clean vertical colorbar with Chinese Max/Min ticks and rotated title."""
    x0, y0, w, h = rect
    cax = fig.add_axes([x0, y0, w, h])
    grad = np.linspace(0.0, 1.0, 256).reshape(-1, 1)
    cax.imshow(grad, aspect="auto", origin="lower", cmap=cmap, extent=[0, 1, 0, 1])
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#1F1F1F")
        sp.set_linewidth(0.85)
    # Top/bottom labels directly on figure canvas to keep clean spacing
    fig.text(x0 + w * 0.5, y0 + h + 0.015, "最大", ha="center", va="bottom", fontsize=10.5, color="#1A1A1A")
    fig.text(x0 + w * 0.5, y0 - 0.015, "最小", ha="center", va="top", fontsize=10.5, color="#1A1A1A")
    fig.text(
        x0 + w + label_x_pad, y0 + h * 0.5, label_text,
        ha="left", va="center", rotation=270, fontsize=11.4, color="#1A1A1A"
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, arrow_cw_col, arrow_ccw_col, pie_a, pie_b, p_lbl_col, q_lbl_col = _resolve_colors()

    # Exact reference aspect ratio: 1322 / 628 = 2.1051
    W_u, H_u = 1322.0, 628.0
    fig = plt.figure(figsize=(10.525, 5.0), facecolor="#FFFFFF")

    # Full-canvas coordinate axes in reference-pixel units (origin bottom-left)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, W_u)
    ax.set_ylim(0.0, H_u)
    ax.set_aspect("equal")
    ax.axis("off")

    # Invisible white corner anchors lock exact aspect ratio under bbox_inches="tight"
    ax.plot([0.0, W_u], [0.0, H_u], color="#FFFFFF", alpha=0.01, lw=0.5, zorder=0)

    # ----- Left: Fluid field (two stacked pointy-top hexagons) -----
    fx = 208.0
    R_fluid = 107.0
    fy_top = H_u - 236.0
    fy_bot = H_u - 468.0

    _draw_fluid_hex(ax, fx, fy_top, R_fluid, mode="p_minus", cmap=cmap)
    _draw_fluid_hex(ax, fx, fy_bot, R_fluid, mode="q_plus", cmap=cmap)

    # Mode labels (top-left of each fluid hex)
    ax.text(fx - 95.0, fy_top + 78.0, r"$p^-$", fontsize=15.5, color=p_lbl_col, ha="center", va="center", zorder=8)
    ax.text(fx - 95.0, fy_bot + 79.0, r"$q^+$", fontsize=15.5, color=q_lbl_col, ha="center", va="center", zorder=8)

    # Curved CCW blue arrow beside q+ fluid hex
    _draw_curved_arrow(ax, 78.0, fy_bot, 24.0, color=arrow_ccw_col, clockwise=False)

    # Left section title
    ax.text(fx, H_u - 56.0, r"$h_{\mathrm{W}} \approx h_{\mathrm{C}}$", fontsize=14.0, color="#111111", ha="center", va="center")
    ax.text(fx, H_u - 94.0, "流体域", fontsize=13.5, color="#111111", ha="center", va="center")

    # Left colorbar (Acoustic pressure -> 声压)
    _draw_colorbar(fig, (319.0 / W_u, (H_u - 463.0) / H_u, 15.0 / W_u, 265.0 / H_u), cmap, "声压", label_x_pad=0.008)

    # ----- Right: Solid field (2 x 6 pointy-top hexagons) -----
    ax.text(398.0, H_u - 58.0, "f", fontsize=17.5, fontweight="bold", color="#111111", ha="center", va="center")

    cxs = [500.0, 628.0, 756.0, 884.0, 1012.0, 1140.0]
    phases = [np.pi / 3, 2 * np.pi / 3, np.pi, 4 * np.pi / 3, 5 * np.pi / 3, 2 * np.pi]
    phase_labels = [r"$\pi/3$", r"$2\pi/3$", r"$\pi$", r"$4\pi/3$", r"$5\pi/3$", r"$2\pi$"]

    R_solid = 71.0
    sy_top = H_u - 228.0
    sy_bot = H_u - 418.0

    for j, (cx, phi) in enumerate(zip(cxs, phases)):
        _draw_solid_hex(ax, cx, sy_top, R_solid, row=0, phi=phi, cmap=cmap)
        _draw_solid_hex(ax, cx, sy_bot, R_solid, row=1, phi=phi, cmap=cmap)

    # Curved rotation arrows left of Row 1 (red CW) and Row 2 (blue CCW)
    _draw_curved_arrow(ax, 405.0, sy_top, 19.0, color=arrow_cw_col, clockwise=True)
    _draw_curved_arrow(ax, 405.0, sy_bot, 18.5, color=arrow_ccw_col, clockwise=False)

    # Right section title
    ax.text(np.mean(cxs), H_u - 56.0, r"$h_{\mathrm{W}} \approx h_{\mathrm{C}}$", fontsize=14.0, color="#111111", ha="center", va="center")
    ax.text(np.mean(cxs), H_u - 94.0, "固体域", fontsize=13.5, color="#111111", ha="center", va="center")

    # Right colorbar (Z displacement -> Z向位移)
    _draw_colorbar(fig, (1219.0 / W_u, (H_u - 462.0) / H_u, 15.0 / W_u, 274.0 / H_u), cmap, "Z向位移", label_x_pad=0.008)

    # Bottom row of phase pie charts & phase labels
    py_pie = H_u - 544.0
    r_pie = 22.5
    for cx, phi, lbl in zip(cxs, phases, phase_labels):
        deg = np.rad2deg(phi)
        if deg >= 359.9:
            ax.add_patch(Circle((cx, py_pie), r_pie, facecolor=pie_a, edgecolor="#141414", lw=1.25, zorder=5))
        else:
            # Pastel pink sweeps CCW from 0 deg by phi; pastel blue fills remaining
            ax.add_patch(Wedge((cx, py_pie), r_pie, 0.0, deg, facecolor=pie_a, edgecolor="none", zorder=4))
            ax.add_patch(Wedge((cx, py_pie), r_pie, deg, 360.0, facecolor=pie_b, edgecolor="none", zorder=4))
            ax.add_patch(Circle((cx, py_pie), r_pie, facecolor="none", edgecolor="#141414", lw=1.25, zorder=5))
        ax.text(cx, H_u - 590.0, lbl, fontsize=13.6, color="#141414", ha="center", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
