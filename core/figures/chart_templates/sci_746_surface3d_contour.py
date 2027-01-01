# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.path as mpath
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Polygon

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


def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c), dtype=np.float64)


def _shade_rgb(rgb, factor):
    return np.clip(rgb * factor, 0.0, 1.0)


def _tint_rgb(rgb, frac):
    return np.clip(rgb * (1.0 - frac) + frac, 0.0, 1.0)


def _resolve_theme():
    """Return colors respecting NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        pos_hex = pal[0]
        neg_hex = pal[1]
        sph_a = pal[2]
        sph_b = pal[3]
        sph_c = pal[4]
        div_cmap = LinearSegmentedColormap.from_list(
            "theme_div",
            [neg_hex, _tint_rgb(_hex_to_rgb(neg_hex), 0.50), "#FFFFFF",
             _tint_rgb(_hex_to_rgb(pos_hex), 0.50), pos_hex],
            N=512,
        )
    elif cmap_env:
        base_cmap = plt.get_cmap(cmap_env)
        neg_hex = mcolors.to_hex(base_cmap(0.12))
        pos_hex = mcolors.to_hex(base_cmap(0.88))
        sph_a = mcolors.to_hex(base_cmap(0.32))
        sph_b = mcolors.to_hex(base_cmap(0.68))
        sph_c = "#C8CDD4"
        div_cmap = base_cmap
    else:
        pos_hex = "#F80404"
        neg_hex = "#0608F8"
        sph_a = "#7C1CE2"
        sph_b = "#3D7E80"
        sph_c = "#C9CDD3"
        div_cmap = LinearSegmentedColormap.from_list(
            "ref_bwr",
            ["#0002FF", "#4E52FF", "#B4B6FA", "#FFFFFF", "#F8B2B2", "#FF4A4A", "#FE0000"],
            N=512,
        )

    return {
        "pos": _hex_to_rgb(pos_hex),
        "neg": _hex_to_rgb(neg_hex),
        "pos_hex": pos_hex,
        "neg_hex": neg_hex,
        "sph_a": _hex_to_rgb(sph_a),
        "sph_b": _hex_to_rgb(sph_b),
        "sph_c": _hex_to_rgb(sph_c),
        "div_cmap": div_cmap,
        "dash_hex": "#ECE000" if not (has_pal or cmap_env) else mcolors.to_hex(_tint_rgb(_hex_to_rgb(pos_hex), 0.15)),
    }


# ---------------------------------------------------------------------------
# Panel A: Glossy 3D Spheres, 3D Arrows, Hexagonal Lattice, Curved Switch Arrows
# ---------------------------------------------------------------------------
def _draw_glossy_sphere(ax, cx, cy, r, base_rgb, alpha=1.0, zorder=10, edge_alpha=0.22):
    n = 48
    u = np.linspace(-1.0, 1.0, n)
    xx, yy = np.meshgrid(u, u)
    rr2 = xx * xx + yy * yy
    mask = rr2 <= 1.0
    zz = np.sqrt(np.maximum(1.0 - rr2, 0.0))

    # Light from upper-left-front
    lx, ly, lz = -0.40, 0.46, 0.79
    diff = np.clip(xx * lx + yy * ly + zz * lz, 0.0, 1.0)
    hx, hy, hz = lx, ly, lz + 1.0
    hn = np.sqrt(hx * hx + hy * hy + hz * hz)
    spec = np.clip((xx * hx + yy * hy + zz * hz) / hn, 0.0, 1.0) ** 26

    # Ambient + diffuse + specular + subtle rim darkening
    ambient = 0.24
    img = np.zeros((n, n, 4), dtype=np.float64)
    col = base_rgb[None, None, :] * (ambient + 0.80 * diff[:, :, None]) + 0.90 * spec[:, :, None]
    rim = np.clip((rr2 - 0.78) / 0.22, 0.0, 1.0)
    col = col * (1.0 - edge_alpha * rim[:, :, None])
    img[:, :, :3] = np.clip(col, 0.0, 1.0)
    # Anti-aliased circle alpha
    edge_aa = np.clip((1.0 - np.sqrt(rr2)) * (n * 0.42), 0.0, 1.0)
    img[:, :, 3] = edge_aa * alpha

    ax.imshow(
        img,
        extent=(cx - r, cx + r, cy - r, cy + r),
        origin="lower",
        interpolation="bilinear",
        zorder=zorder,
    )


def _draw_3d_arrow(ax, cx, y_mid, half_len, direction, base_rgb, zorder=15):
    """Draw a vertical glossy 3D cylinder + cone arrow as a single seamless RGBA raster."""
    ny, nx = 96, 64
    head_w = 0.128
    shaft_w = 0.066
    head_frac = 0.44  # fraction of total height occupied by the arrowhead cone

    # Coordinates in normalized box: x in [-head_w, head_w], y in [0, 1] (0=tail, 1=tip)
    uy = np.linspace(0.0, 1.0, ny)[:, None]
    ux = np.linspace(-head_w, head_w, nx)[None, :]

    # Half-width profile along y
    in_shaft = uy < (1.0 - head_frac)
    t_cone = np.clip((uy - (1.0 - head_frac)) / head_frac, 0.0, 1.0)
    hw = np.where(in_shaft, shaft_w, head_w * (1.0 - t_cone))
    # Tiny rounded tail endcap (bottom 5% of arrow)
    tail_round = uy < 0.045
    hw = np.where(tail_round, shaft_w * np.sqrt(np.clip(1.0 - ((0.045 - uy) / 0.045) ** 2, 0.0, 1.0)), hw)

    dist = np.abs(ux)
    safe_hw = np.maximum(hw, 1e-4)
    local_u = np.clip(ux / safe_hw, -1.0, 1.0)
    nz = np.sqrt(np.maximum(1.0 - local_u * local_u, 0.0))

    # Smooth glossy cylindrical/conical Phong lighting
    lx, ly, lz = -0.42, 0.18, 0.89
    diff = np.clip(local_u * lx + np.where(in_shaft, 0.0, 0.30) * ly + nz * lz, 0.0, 1.0)
    spec = np.clip(local_u * (-0.30) + nz * 0.95, 0.0, 1.0) ** 20

    # Subtle dark flange shadow right beneath the arrowhead cone
    neck_shadow = np.where(
        in_shaft & (uy > (1.0 - head_frac - 0.075)),
        0.58 + 0.42 * ((1.0 - head_frac - uy) / 0.075),
        1.0,
    )
    rgb = base_rgb[None, None, :] * ((0.26 + 0.82 * diff[:, :, None]) * neck_shadow[:, :, None]) + 0.78 * spec[:, :, None]
    # Darken very rim slightly for 3D crispness
    rim = np.clip((np.abs(local_u) - 0.82) / 0.18, 0.0, 1.0)
    rgb = np.clip(rgb * (1.0 - 0.25 * rim[:, :, None]), 0.0, 1.0)

    # Smooth anti-aliased alpha silhouette
    aa_px = (2.0 * head_w) / nx
    alpha = np.clip((hw - dist) / (aa_px * 1.25) + 0.5, 0.0, 1.0)
    alpha = np.where(hw <= 1e-3, 0.0, alpha)

    rgba = np.zeros((ny, nx, 4), dtype=np.float64)
    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = alpha

    if direction < 0:
        rgba = rgba[::-1, :, :]

    ax.imshow(
        rgba,
        extent=(cx - head_w, cx + head_w, y_mid - half_len, y_mid + half_len),
        origin="lower",
        interpolation="bilinear",
        zorder=zorder,
    )


def _draw_crystal_hex(ax, cx, cy, R, theme, state="plus"):
    """Draw pointy-top hexagonal lattice cell with spheres and 4 bold 3D arrows."""
    angs = np.deg2rad([90, 30, -30, -90, -150, 150])
    vx = cx + R * np.cos(angs)
    vy = cy + R * np.sin(angs)
    poly = Polygon(
        np.column_stack([vx, vy]), closed=True,
        facecolor="none", edgecolor="#181818", linewidth=1.35, zorder=5,
    )
    ax.add_patch(poly)

    # Background translucent sublattice spheres (behind arrows)
    back_r = 0.150 * R
    # Exact match of Sci Adv Fig 1A bottom-left/right arrow polarities:
    # state=="plus": TL=red(up), TR=blue(down), BL=blue(up), BR=red(down)
    if state == "plus":
        c_tl, c_tr, c_bl, c_br = theme["pos"], theme["neg"], theme["neg"], theme["pos"]
        dirs = (+1, -1, +1, -1)
    else:
        c_tl, c_tr, c_bl, c_br = theme["neg"], theme["pos"], theme["pos"], theme["neg"]
        dirs = (-1, +1, -1, +1)

    ax_off = 0.205 * R
    ay_off = 0.305 * R
    for sx, sy, col in [
        (cx - ax_off, cy + ay_off, c_tl),
        (cx + ax_off, cy + ay_off, c_tr),
        (cx - ax_off, cy - ay_off, c_bl),
        (cx + ax_off, cy - ay_off, c_br),
    ]:
        _draw_glossy_sphere(ax, sx, sy, back_r, col, alpha=0.58, zorder=7, edge_alpha=0.12)

    # Silver (Node C) spheres
    sc_r = 0.118 * R
    silver_pts = [
        (cx - 0.56 * R, cy),
        (cx + 0.56 * R, cy),
        (cx - 0.39 * R, cy + 0.34 * R),
        (cx + 0.39 * R, cy + 0.34 * R),
        (cx - 0.39 * R, cy - 0.34 * R),
        (cx + 0.39 * R, cy - 0.34 * R),
    ]
    for sx, sy in silver_pts[:2]:
        _draw_glossy_sphere(ax, sx, sy, sc_r, theme["sph_c"], alpha=1.0, zorder=11)
    for sx, sy in silver_pts[2:]:
        _draw_glossy_sphere(ax, sx, sy, sc_r * 0.94, theme["sph_c"], alpha=0.82, zorder=8)

    # Teal (Node B) spheres inside mid-plane
    tb_r = 0.132 * R
    _draw_glossy_sphere(ax, cx - 0.31 * R, cy, tb_r, theme["sph_b"], alpha=1.0, zorder=12)
    _draw_glossy_sphere(ax, cx + 0.31 * R, cy, tb_r, theme["sph_b"], alpha=1.0, zorder=12)

    # 4 vertical glossy 3D arrows
    arrow_half = 0.255 * R
    _draw_3d_arrow(ax, cx - ax_off, cy + ay_off, arrow_half, dirs[0], c_tl, zorder=16)
    _draw_3d_arrow(ax, cx + ax_off, cy + ay_off, arrow_half, dirs[1], c_tr, zorder=16)
    _draw_3d_arrow(ax, cx - ax_off, cy - ay_off, arrow_half, dirs[2], c_bl, zorder=16)
    _draw_3d_arrow(ax, cx + ax_off, cy - ay_off, arrow_half, dirs[3], c_br, zorder=16)

    # Corner purple (Node A) spheres on vertices
    pa_r = 0.125 * R
    for px, py in zip(vx, vy):
        _draw_glossy_sphere(ax, px, py, pa_r, theme["sph_a"], alpha=1.0, zorder=14)


def _draw_gradient_arc_arrow(ax, x_start, x_end, y_base, arc_h, base_rgb, direction=1):
    """Draw smooth tapered curved switching arrow with light-center gradient."""
    n = 140
    t = np.linspace(0.0, 1.0, n)
    xs = x_start + (x_end - x_start) * t
    ys = y_base + arc_h * np.sin(np.pi * t)

    # Tapered ribbon polygon + clean triangle arrowhead
    t_body = t[:-10]
    xb = xs[:-10]
    yb = ys[:-10]
    dx = np.gradient(xs)
    dy = np.gradient(ys)
    norm = np.hypot(dx, dy) + 1e-12
    nx = -dy / norm
    ny = dx / norm

    # Plot gradient segments
    segs = []
    cols = []
    lws = []
    for i in range(len(xb) - 1):
        segs.append([(xb[i], yb[i]), (xb[i + 1], yb[i + 1])])
        # Fade gently in the middle, rich color near arrowhead
        frac = 0.50 * (1.0 - t_body[i]) if direction > 0 else 0.50 * t_body[i]
        cols.append(_tint_rgb(base_rgb, frac * 0.72))
        w = 2.0 + 3.2 * (t_body[i] if direction > 0 else (1.0 - t_body[i]))
        lws.append(w)

    lc = LineCollection(segs, colors=cols, linewidths=lws, capstyle="round", zorder=10)
    ax.add_collection(lc)

    # Arrowhead at the destination end
    if direction > 0:
        px, py = xs[-1], ys[-1]
        tx, ty = xs[-1] - xs[-8], ys[-1] - ys[-8]
    else:
        px, py = xs[0], ys[0]
        tx, ty = xs[0] - xs[7], ys[0] - ys[7]
    tn = np.hypot(tx, ty) + 1e-12
    tx, ty = tx / tn, ty / tn
    pxn, pyn = -ty, tx
    head_len = 0.24
    head_w = 0.088
    tri = np.array([
        [px, py],
        [px - head_len * tx + head_w * pxn, py - head_len * ty + head_w * pyn],
        [px - head_len * tx * 0.72, py - head_len * ty * 0.72],
        [px - head_len * tx - head_w * pxn, py - head_len * ty - head_w * pyn],
    ])
    ax.add_patch(Polygon(tri, closed=True, facecolor=base_rgb, edgecolor="none", zorder=11))


def _render_panel_a(fig, theme):
    ax = fig.add_axes([0.02, 0.705, 0.96, 0.285])
    ax.set_xlim(0.0, 8.2)
    ax.set_ylim(0.0, 2.25)
    ax.set_aspect("equal")
    ax.axis("off")

    # Legend on top left
    leg_items = [
        (0.42, 1.98, theme["sph_a"], "节点 A"),
        (0.42, 1.62, theme["sph_b"], "节点 B"),
        (0.42, 1.26, theme["sph_c"], "节点 C"),
    ]
    for sx, sy, col, label in leg_items:
        _draw_glossy_sphere(ax, sx, sy, 0.115, col, zorder=10)
        ax.text(sx + 0.22, sy, label, va="center", ha="left", fontsize=11.0, color="#151515")

    # 3D coordinate triad on bottom left
    ox, oy = 1.00, 0.24
    ax.annotate("", xy=(ox + 0.62, oy), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#181818", lw=1.35, mutation_scale=11))
    ax.annotate("", xy=(ox, oy + 0.62), xytext=(ox, oy),
                arrowprops=dict(arrowstyle="-|>", color="#181818", lw=1.35, mutation_scale=11))
    ax.add_patch(mpatches.Circle((ox, oy), 0.088, facecolor="white", edgecolor="#181818", lw=1.25, zorder=10))
    ax.plot(ox, oy, "o", color="#181818", markersize=3.0, zorder=11)
    ax.text(ox + 0.70, oy, r"$x$", va="center", ha="left", fontsize=12.0, color="#181818")
    ax.text(ox, oy + 0.70, r"$y$", va="bottom", ha="center", fontsize=12.0, color="#181818")
    ax.text(ox - 0.12, oy - 0.14, r"$z$", va="top", ha="right", fontsize=11.5, color="#181818")

    # Left & Right Hexagonal Cells
    R = 0.90
    _draw_crystal_hex(ax, 2.55, 1.02, R, theme, state="plus")
    _draw_crystal_hex(ax, 6.70, 1.02, R, theme, state="minus")

    # Center labels & switching arrows
    ax.text(4.62, 1.88, "序参量 180° 翻转", va="center", ha="center",
            fontsize=12.5, fontweight="bold", color="#151515")
    ax.text(3.68, 1.00, r"$n_+$", va="center", ha="center", fontsize=13.5, color="#151515")
    ax.text(5.58, 1.00, r"$n_-$", va="center", ha="center", fontsize=13.5, color="#151515")

    _draw_gradient_arc_arrow(ax, 3.62, 5.62, 1.24, +0.34, theme["pos"], direction=1)
    _draw_gradient_arc_arrow(ax, 3.62, 5.62, 0.76, -0.34, theme["neg"], direction=-1)


# ---------------------------------------------------------------------------
# Panels B & D: 3D Raymarched Multi-Sheet Fermi Surface + 2D Hex Cross-Section
# ---------------------------------------------------------------------------
def _eval_3d_fields(kx, ky, kz):
    """Evaluate intricate hollow multi-sheet 3D Fermi surface (negative inside solid sheets).
    Returns e_plus, e_minus where each sheet is assigned red/blue via altermagnetic splitting.
    """
    r = np.sqrt(kx * kx + ky * ky + 1e-8)
    ang = np.arctan2(ky, kx)
    az = np.abs(kz)

    # 1. Central smooth spheroid egg around Gamma (compact like Sci Adv, framed by crisp cavity!)
    s_egg = (kx / 0.21) ** 2 + (ky / 0.21) ** 2 + (kz / 0.27) ** 2 - 1.0

    # 2. Inner fluted ring collar around the egg at kz=0 (leaves crisp white window around egg!)
    collar_r = 0.62 + 0.11 * np.cos(4.0 * ang) + 0.08 * np.cos(4.5 * kz)
    s_collar = np.maximum(np.abs(r - collar_r) - 0.056, az - 0.34)
    # Carve vertical side openings so the central egg sits inside an open frame
    s_collar = np.maximum(s_collar, 0.36 - np.abs(kx))

    # 3. Thin pleated horizontal scalloped discs/fins at three heights (gives iconic Sci Adv look!)
    # Disc 1 (mid, |kz| ~ 0.44): scalloped wavy sheet reaching outer prism wall
    z1 = 0.44 + 0.065 * np.cos(6.0 * ang) + 0.045 * np.cos(3.5 * kx)
    s_fin1 = np.maximum(np.abs(az - z1) - 0.072, r - 0.94)
    # Punch crisp symmetric inner holes so the central cavity breathes
    s_fin1 = np.maximum(s_fin1, 0.28 - r)

    # Disc 2 (upper-mid, |kz| ~ 0.72): deeply folded star/spiky shelf
    z2 = 0.72 + 0.095 * np.cos(6.0 * ang + np.pi / 6.0) + 0.055 * np.sin(5.0 * r)
    s_fin2 = np.maximum(np.abs(az - z2) - 0.080, r - 0.98)

    # Disc 3 (top/bottom crown, |kz| ~ 1.00): spiky faceted pyramidal caps
    z3 = 1.01 + 0.085 * np.cos(6.0 * ang) - 0.055 * np.cos(4.5 * kx)
    s_fin3 = np.maximum(np.abs(az - z3) - 0.090, r - 0.99)
    # Carve central dimple in top/bottom crown
    s_fin3 = np.maximum(s_fin3, 0.18 - r + 0.08 * (1.14 - az))

    # 4. Crisp faceted vertical corner ribbons / pyramidal spikes near prism corners
    r_spike = 0.76 + 0.18 * np.cos(6.0 * ang) - 0.16 * np.cos(5.4 * kz)
    s_spikes = np.maximum(np.abs(r - r_spike) - 0.085, 0.46 - az)
    # Carve open vertical notches between spikes
    s_spikes = np.maximum(s_spikes, -np.cos(5.2 * kz) - 0.35)

    # 5. Diagonal cross-struts connecting mid fins to upper crown
    strut_z = az - 0.58
    strut_r = np.abs(np.abs(kx) - 0.48 - 0.22 * np.sin(4.2 * strut_z))
    s_struts = np.maximum(strut_r - 0.075, np.abs(az - 0.62) - 0.36)
    s_struts = np.maximum(s_struts, r - 0.94)

    # Union of all crisp hollow manifolds
    geom = np.minimum(s_egg, s_collar)
    geom = np.minimum(geom, np.minimum(s_fin1, s_fin2))
    geom = np.minimum(geom, np.minimum(s_fin3, s_spikes))
    geom = np.minimum(geom, s_struts)

    # Altermagnetic color sign (+1 -> RED, -1 -> BLUE in state B):
    # Match exact reference B: egg is RED on left, BLUE on right;
    # Mid & upper outer shelves alternate cleanly red/blue across kx=0!
    sign_egg = -np.sign(kx + 1e-6)
    sign_outer = np.where(
        az < 0.34,
        np.sign(kx + 0.05 * np.cos(5.0 * ky) + 1e-6),
        np.where(
            az < 0.60,
            np.sign(kx + 1e-6),
            np.where(
                az < 0.88,
                -np.sign(kx - 0.05 * np.sin(6.0 * ang) + 1e-6),
                np.sign(kx + 0.04 * np.cos(5.0 * ang) + 1e-6),
            ),
        ),
    )
    # Subtle extra opposing wedge accents near outer corners (matching Sci Adv!)
    corner_flip = np.where((r > 0.72) & (az > 0.38) & (az < 0.86) & (np.cos(5.8 * kz) > 0.25), -1.0, 1.0)
    spin_sign = np.where(s_egg < 0.14, sign_egg, sign_outer * corner_flip)

    # Encode exact surface for plus (red) and minus (blue)
    e_plus = np.where(spin_sign >= 0.0, geom, 1.0)
    e_minus = np.where(spin_sign < 0.0, geom, 1.0)
    return e_plus, e_minus


def _raymarch_fermi_prism(nx=270, ny=330):
    """Fast vectorized raymarch inside a flat-face-forward hexagonal BZ prism.
    Returns hit_mask, hit_is_plus (bool), shading intensity [0,1], front_edges, back_edges.
    """
    R = 1.0
    ap = np.sqrt(3.0) / 2.0  # flat-face distance = 0.866
    z_half = 1.14

    # Slight upward tilt matching Sci Adv figure
    tilt = np.deg2rad(8.5)
    ct, st = np.cos(tilt), np.sin(tilt)
    # Camera basis: view along +y (with slight tilt), horizontal axis = x, vertical = z
    # Right = (1, 0, 0), Up = (0, st, ct), Forward (from eye into scene) = (0, ct, -st)
    view_dir = np.array([0.0, ct, -st])
    right = np.array([1.0, 0.0, 0.0])
    up = np.array([0.0, st, ct])

    u = np.linspace(-1.08, 1.08, nx)
    v = np.linspace(-1.38, 1.38, ny)
    uu, vv = np.meshgrid(u, v)

    # Ray origin on plane y = -3.0
    p0x = uu * right[0] + vv * up[0] - 3.0 * view_dir[0]
    p0y = uu * right[1] + vv * up[1] - 3.0 * view_dir[1]
    p0z = uu * right[2] + vv * up[2] - 3.0 * view_dir[2]

    dx, dy, dz = view_dir

    # Clip ray against hexagonal prism: 3 pairs of vertical faces + top/bottom planes
    # Flat-top hexagon: vertices at 0, 60, 120, 180, 240, 300 -> face normals at 30, 90, 150, ...
    normals = [
        (0.0, 1.0, 0.0, ap),
        (0.0, -1.0, 0.0, ap),
        (np.cos(np.deg2rad(30)), np.sin(np.deg2rad(30)), 0.0, ap),
        (-np.cos(np.deg2rad(30)), np.sin(np.deg2rad(30)), 0.0, ap),
        (np.cos(np.deg2rad(30)), -np.sin(np.deg2rad(30)), 0.0, ap),
        (-np.cos(np.deg2rad(30)), -np.sin(np.deg2rad(30)), 0.0, ap),
        (0.0, 0.0, 1.0, z_half),
        (0.0, 0.0, -1.0, z_half),
    ]
    t_enter = np.full_like(uu, -1e6)
    t_exit = np.full_like(uu, 1e6)
    for ax_n, ay_n, az_n, d_n in normals:
        denom = ax_n * dx + ay_n * dy + az_n * dz
        num = d_n - (ax_n * p0x + ay_n * p0y + az_n * p0z)
        if abs(denom) < 1e-8:
            outside = num < 0.0
            t_enter = np.where(outside, 1e6, t_enter)
        elif denom > 0:
            t_exit = np.minimum(t_exit, num / denom)
        else:
            t_enter = np.maximum(t_enter, num / denom)

    valid = t_exit > t_enter

    # Coarse raymarch (76 steps) inside [t_enter, t_exit] for razor-sharp thin sheets
    n_steps = 76
    t_best = np.full_like(uu, 1e6)
    hit_any = np.zeros_like(uu, dtype=bool)
    hit_plus = np.zeros_like(uu, dtype=bool)

    dt = np.where(valid, (t_exit - t_enter) / n_steps, 0.0)
    prev_p = np.full_like(uu, 1.0)
    prev_m = np.full_like(uu, 1.0)
    prev_t = t_enter.copy()

    for i in range(n_steps + 1):
        ti = t_enter + i * dt
        kx = p0x + ti * dx
        ky = p0y + ti * dy
        kz = p0z + ti * dz
        ep, em = _eval_3d_fields(kx, ky, kz)
        if i == 0:
            # Slice capped by prism face (only where actual solid sheet meets wall!)
            cap_p = valid & (ep <= 0.0)
            cap_m = valid & (em <= 0.0)
            cap = cap_p | cap_m
            t_best = np.where(cap, ti, t_best)
            hit_plus = np.where(cap, cap_p & ((~cap_m) | (ep <= em)), hit_plus)
            hit_any |= cap
        else:
            active = valid & (~hit_any)
            cross_p = active & (prev_p > 0.0) & (ep <= 0.0)
            cross_m = active & (prev_m > 0.0) & (em <= 0.0)
            cross = cross_p | cross_m
            fp = prev_p / np.maximum(prev_p - ep, 1e-8)
            fm = prev_m / np.maximum(prev_m - em, 1e-8)
            tp = prev_t + np.clip(fp, 0.0, 1.0) * dt
            tm = prev_t + np.clip(fm, 0.0, 1.0) * dt
            use_p = cross_p & ((~cross_m) | (tp <= tm))
            t_hit = np.where(use_p, tp, tm)
            t_best = np.where(cross, t_hit, t_best)
            hit_plus = np.where(cross, use_p, hit_plus)
            hit_any |= cross
        prev_p, prev_m, prev_t = ep, em, ti

    # Compute surface normals via central difference at hit point (use smooth combined geom!)
    hx = p0x + t_best * dx
    hy = p0y + t_best * dy
    hz = p0z + t_best * dz
    eps = 0.015

    def _f_geom(x, y, z):
        ep, em = _eval_3d_fields(x, y, z)
        return np.minimum(ep, em)

    # Check if hit was directly on the prism boundary cap
    on_cap = hit_any & (np.abs(t_best - t_enter) < 1e-4)

    gx = _f_geom(hx + eps, hy, hz) - _f_geom(hx - eps, hy, hz)
    gy = _f_geom(hx, hy + eps, hz) - _f_geom(hx, hy - eps, hz)
    gz = _f_geom(hx, hy, hz + eps) - _f_geom(hx, hy, hz - eps)
    gn = np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-10
    nx_s, ny_s, nz_s = gx / gn, gy / gn, gz / gn

    # For cap faces, use outward flat face normal (facing camera)
    nx_s = np.where(on_cap, -dx, nx_s)
    ny_s = np.where(on_cap, -dy, ny_s)
    nz_s = np.where(on_cap, -dz, nz_s)

    # Ensure normal faces camera
    ndotv = -(nx_s * dx + ny_s * dy + nz_s * dz)
    flip = ndotv < 0
    nx_s = np.where(flip, -nx_s, nx_s)
    ny_s = np.where(flip, -ny_s, ny_s)
    nz_s = np.where(flip, -nz_s, nz_s)

    # High-contrast faceted DFT Fermi surface lighting (vivid faces + deep dark folds!)
    l1 = np.array([-0.24, -0.84, 0.48])
    l1 /= np.linalg.norm(l1)
    l2 = np.array([0.45, -0.76, -0.46])
    l2 /= np.linalg.norm(l2)
    diff1 = np.clip(nx_s * l1[0] + ny_s * l1[1] + nz_s * l1[2], 0.0, 1.0)
    diff2 = np.clip(nx_s * l2[0] + ny_s * l2[1] + nz_s * l2[2], 0.0, 1.0)
    h1 = l1 - view_dir
    h1 /= np.linalg.norm(h1)
    spec = np.clip(nx_s * h1[0] + ny_s * h1[1] + nz_s * h1[2], 0.0, 1.0) ** 24

    # Strong AO inside recessed pockets for deep burgundy/indigo shadows matching Sci Adv
    depth_ao = np.clip(1.0 - 0.56 * np.clip((t_best - t_enter) / 1.35, 0.0, 1.0), 0.16, 1.0)
    # Crisp grazing darkening along silhouette folds
    grazing = np.clip(np.abs(ndotv) ** 0.48, 0.22, 1.0)
    shade = np.clip((0.12 + 0.88 * diff1 + 0.22 * diff2) * depth_ao * grazing, 0.10, 1.08)

    # Project hexagonal prism wireframe edges
    angs = np.deg2rad([0, 60, 120, 180, 240, 300])
    pts_bot = np.column_stack([R * np.cos(angs), R * np.sin(angs), np.full(6, -z_half)])
    pts_top = np.column_stack([R * np.cos(angs), R * np.sin(angs), np.full(6, z_half)])

    def _proj(pt):
        return (pt[0] * right[0] + pt[1] * right[1] + pt[2] * right[2],
                pt[0] * up[0] + pt[1] * up[1] + pt[2] * up[2])

    front_edges = []
    back_edges = []
    for i in range(6):
        j = (i + 1) % 6
        for a, b in [(pts_bot[i], pts_bot[j]), (pts_top[i], pts_top[j]), (pts_bot[i], pts_top[i])]:
            mid = 0.5 * (a + b)
            seg = [_proj(a), _proj(b)]
            if mid[1] <= 0.05:
                front_edges.append(seg)
            else:
                back_edges.append(seg)

    return hit_any, hit_plus, shade, spec, front_edges, back_edges


def _compose_fermi_rgba(hit_any, hit_plus, shade, spec, pos_rgb, neg_rgb, swap=False):
    is_pos = (~hit_plus) if swap else hit_plus
    base = np.where(is_pos[:, :, None], pos_rgb[None, None, :], neg_rgb[None, None, :])
    rgb = np.clip(base * shade[:, :, None] + 0.42 * spec[:, :, None], 0.0, 1.0)
    rgba = np.ones((hit_any.shape[0], hit_any.shape[1], 4), dtype=np.float64)
    rgba[:, :, :3] = np.where(hit_any[:, :, None], rgb, 1.0)
    rgba[:, :, 3] = np.where(hit_any, 1.0, 0.0)
    return rgba


def _plot_2d_slice(ax, theme, swap=False, show_axes=True):
    """Exact 2D kz=0 Fermi surface cross-section inside flat-top hexagon."""
    R = 1.0
    angs = np.deg2rad([0, 60, 120, 180, 240, 300])
    vx = R * np.cos(angs)
    vy = R * np.sin(angs)
    # White background polygon strictly BELOW contour lines (zorder=1)!
    hex_poly = Polygon(np.column_stack([vx, vy]), closed=True,
                       facecolor="white", edgecolor="none", zorder=1)
    ax.add_patch(hex_poly)

    n = 380
    xs = np.linspace(-1.04, 1.04, n)
    ys = np.linspace(-0.92, 0.92, n)
    XX, YY = np.meshgrid(xs, ys)

    mask_hex = (np.abs(YY) <= np.sqrt(3) / 2.0 + 0.02) & (
        0.5 * np.sqrt(3) * np.abs(XX) + 0.5 * np.abs(YY) <= np.sqrt(3) / 2.0 + 0.02
    )

    def _band_field(kx, ky, sign=1.0):
        # 1. Central near-circular pocket (radius ~0.125)
        f_center = np.hypot(kx, ky) - 0.125

        # 2. Elongated tilted diagonal oval lobe (angle +-58 deg matching Sci Adv!)
        th = np.deg2rad(58.0 * sign)
        u = kx * np.cos(th) + ky * np.sin(th)
        v = -kx * np.sin(th) + ky * np.cos(th)
        f_lobe = (u / 0.46) ** 2 + (v / 0.115) ** 2 - 1.0

        # 3. Outer wavy vertical ribbon sheet matching opposite symmetry across x=0
        f_rib_r = kx - (0.58 + 0.075 * np.sin(3.7 * ky * sign) - 0.032 * np.cos(6.4 * ky))
        f_rib_l = -kx - (0.58 - 0.075 * np.sin(3.7 * ky * sign) - 0.032 * np.cos(6.4 * ky))

        # 4. Tiny corner pocket arcs right around +-K vertices
        f_k1 = ((kx - 0.97) / 0.15) ** 2 + ((ky - sign * 0.06) / 0.135) ** 2 - 1.0
        f_k2 = ((kx + 0.97) / 0.15) ** 2 + ((ky + sign * 0.06) / 0.135) ** 2 - 1.0

        return f_center, f_lobe, f_rib_r, f_rib_l, f_k1, f_k2

    c_pos = theme["neg_hex"] if swap else theme["pos_hex"]
    c_neg = theme["pos_hex"] if swap else theme["neg_hex"]

    clip_patch = Polygon(np.column_stack([vx, vy]), closed=True, transform=ax.transData)

    for sign, col in [(+1.0, c_pos), (-1.0, c_neg)]:
        fc, fl, fr1, fr2, fk1, fk2 = _band_field(XX, YY, sign=sign)
        for fld in (fl, fr1, fr2, fk1, fk2):
            cs = ax.contour(XX, YY, np.where(mask_hex, fld, np.nan),
                            levels=[0.0], colors=[col], linewidths=1.22, zorder=4)
            cs.set_clip_path(clip_patch)
        # Central circle half-arcs cleanly alternating colors by quadrant
        fc_half = np.where((sign * XX * YY >= -0.002) & mask_hex, fc, np.nan)
        cs_c = ax.contour(XX, YY, fc_half, levels=[0.0], colors=[col], linewidths=1.18, zorder=4)
        cs_c.set_clip_path(clip_patch)

    # Crisp outer hexagonal frame on top
    hex_border = Polygon(np.column_stack([vx, vy]), closed=True,
                         facecolor="none", edgecolor="#121212", linewidth=1.25, zorder=6)
    ax.add_patch(hex_border)

    ax.set_xlim(-1.18, 1.06)
    ax.set_ylim(-1.12, 0.94)
    ax.set_aspect("equal")
    ax.axis("off")

    if show_axes:
        ox, oy = -1.04, -0.88
        ax.annotate("", xy=(ox + 0.50, oy), xytext=(ox, oy),
                    arrowprops=dict(arrowstyle="-|>", color="#121212", lw=1.15, mutation_scale=9))
        ax.annotate("", xy=(ox, oy + 0.50), xytext=(ox, oy),
                    arrowprops=dict(arrowstyle="-|>", color="#121212", lw=1.15, mutation_scale=9))
        ax.text(ox + 0.57, oy, r"$k_x$", va="center", ha="left", fontsize=11.0, color="#121212")
        ax.text(ox, oy + 0.56, r"$k_y$", va="bottom", ha="center", fontsize=11.0, color="#121212")


# ---------------------------------------------------------------------------
# Panels C & E: Berry Curvature Hexagonal Heatmap (Lorentzian Avoided Crossings)
# ---------------------------------------------------------------------------
def _compute_berry_curvature(kx, ky):
    """Synthesize authentic sharp DFT-like Berry curvature field inside flat-top hexagon."""
    r2 = kx * kx + ky * ky
    r = np.sqrt(r2 + 1e-8)
    ang = np.arctan2(ky, kx)

    omega = np.zeros_like(kx)

    # 1. Very sharp core around Gamma: tiny white dot -> blue star -> thin red halo
    omega -= 1550.0 * np.exp(-((r - 0.088) / 0.048) ** 2) * (0.88 + 0.25 * np.cos(4.0 * ang + 0.5))
    omega += 1250.0 * np.exp(-(r / 0.040) ** 2)

    # 2. Inner crisp dipolar butterfly / swirling petals around r ~ 0.20..0.46
    def _lorentz_arc(x0, y0, ra, rb, phi_deg, a_start, a_end, amp, width=0.055):
        ph = np.deg2rad(phi_deg)
        xr = (kx - x0) * np.cos(ph) + (ky - y0) * np.sin(ph)
        yr = -(kx - x0) * np.sin(ph) + (ky - y0) * np.cos(ph)
        rr = np.sqrt((xr / ra) ** 2 + (yr / rb) ** 2 + 1e-6)
        tt = np.arctan2(yr / rb, xr / ra)
        # Smooth angular window
        d_ang = np.arctan2(np.sin(tt - 0.5 * (a_start + a_end)), np.cos(tt - 0.5 * (a_start + a_end)))
        half_span = 0.5 * (a_end - a_start)
        ang_w = np.exp(-np.maximum(np.abs(d_ang) - half_span * 0.65, 0.0) ** 2 / 0.16)
        dist = rr - 1.0
        return amp * ang_w * (width ** 2) / (dist * dist + width ** 2)

    # Lower-left dramatic blue sweeping wing + upper-right/lower-right dramatic red wings
    omega -= _lorentz_arc(-0.04, 0.02, 0.27, 0.25, 0, np.deg2rad(145), np.deg2rad(265), 1480.0, 0.20)
    omega += _lorentz_arc(0.03, -0.02, 0.28, 0.26, 0, np.deg2rad(-95), np.deg2rad(-5), 1460.0, 0.19)
    omega += _lorentz_arc(-0.02, 0.03, 0.26, 0.29, 15, np.deg2rad(20), np.deg2rad(125), 1320.0, 0.18)
    omega -= _lorentz_arc(0.02, 0.04, 0.21, 0.24, -10, np.deg2rad(88), np.deg2rad(158), 1150.0, 0.17)

    # Secondary sharp crossed avoided-crossing ridges further out (r ~ 0.45..0.85)
    # Left/right swirling filaments like real Wannier curvature hotspots
    omega += 1050.0 * (0.045 ** 2) / (((kx - 0.14 - 0.18 * np.sin(3.4 * ky)) ** 2 + (ky - 0.15) ** 2) ** 0.8 + 0.045 ** 2) * (ky > 0.02)
    omega -= 1100.0 * (0.045 ** 2) / (((kx + 0.16 + 0.18 * np.sin(3.4 * ky)) ** 2 + (ky + 0.15) ** 2) ** 0.8 + 0.045 ** 2) * (ky < -0.02)

    # Sharp knife-edge blue & red streaks near right +K and left -K corners
    for sx in (1.0, -1.0):
        # Outer K hotspots
        d1 = ((kx - sx * 0.83) / 0.11) ** 2 + ((ky - sx * 0.06) / 0.08) ** 2
        d2 = ((kx - sx * 0.77) / 0.09) ** 2 + ((ky + sx * 0.08) / 0.07) ** 2
        d3 = ((kx - sx * 0.65) / 0.13) ** 2 + ((ky - sx * 0.18) / 0.07) ** 2
        omega += 1280.0 * np.exp(-d1) - 1340.0 * np.exp(-d2) + 860.0 * np.exp(-d3)

        # Sharp curved ribbon hotspots sweeping from mid-edge into corner
        ridge_a = kx - sx * (0.52 + 0.24 * np.cos(2.8 * ky - sx * 0.5))
        omega += sx * 720.0 * (0.032 ** 2) / (ridge_a ** 2 + 0.032 ** 2) * np.exp(-((ky + sx * 0.26) / 0.18) ** 2)

        # Sharp mid-lower wedge (like the crisp blue triangle at (0.38, -0.35) in C)
        ridge_b = (ky + sx * 0.34) - sx * 0.85 * (kx - sx * 0.38)
        omega -= sx * 920.0 * (0.034 ** 2) / (ridge_b ** 2 + 0.034 ** 2) * np.exp(-((kx - sx * 0.42) / 0.11) ** 2)

    # Upper/lower sharp red/blue wisps near M2 / M1 directions
    omega += 840.0 * np.exp(-(((kx + 0.24) / 0.075) ** 2 + ((ky - 0.52) / 0.16) ** 2))
    omega -= 880.0 * np.exp(-(((kx - 0.28) / 0.08) ** 2 + ((ky + 0.50) / 0.16) ** 2))
    omega -= 660.0 * np.exp(-(((kx - 0.50) / 0.09) ** 2 + ((ky - 0.40) / 0.12) ** 2))
    omega += 660.0 * np.exp(-(((kx + 0.50) / 0.09) ** 2 + ((ky + 0.40) / 0.12) ** 2))

    # Broad soft salmon-pink & periwinkle-blue background washes matching Sci Adv Fig 1C
    wash = (
        -340.0 * np.exp(-(((kx + 0.34) / 0.30) ** 2 + ((ky - 0.26) / 0.32) ** 2))
        + 360.0 * np.exp(-(((kx - 0.32) / 0.30) ** 2 + ((ky - 0.26) / 0.30) ** 2))
        + 380.0 * np.exp(-(((kx + 0.24) / 0.36) ** 2 + ((ky + 0.44) / 0.28) ** 2))
        - 360.0 * np.exp(-(((kx - 0.34) / 0.30) ** 2 + ((ky + 0.44) / 0.28) ** 2))
        - 220.0 * np.exp(-(((kx + 0.58) / 0.22) ** 2 + ((ky + 0.04) / 0.28) ** 2))
        + 260.0 * np.exp(-(((kx - 0.60) / 0.22) ** 2 + ((ky - 0.02) / 0.28) ** 2))
    )
    # Subtle fine texture perturbation from hexagonal harmonics
    ripple = 95.0 * np.sin(5.2 * kx + 2.1 * np.cos(4.4 * ky)) * np.cos(4.8 * ky - 1.6 * kx)
    # Crisp pure-white nodal zones around Berry curvature hotspots (matching Sci Adv Fig 1C/E!)
    omega = omega + wash + ripple * np.exp(-((r - 0.55) / 0.35) ** 2)
    omega = 1000.0 * np.tanh(omega / 580.0)
    omega = np.where(np.abs(omega) < 115.0, np.sign(omega) * (np.abs(omega) ** 1.35) / (115.0 ** 0.35), omega)
    return np.clip(omega, -1000.0, 1000.0)


def _render_berry_panel(ax, omega, XX, YY, theme, show_axes=True, cb_ax=None):
    R = 1.0
    angs = np.deg2rad([0, 60, 120, 180, 240, 300])
    vx = R * np.cos(angs)
    vy = R * np.sin(angs)
    hex_verts = np.column_stack([vx, vy])
    hex_clip = Polygon(hex_verts, closed=True, transform=ax.transData)

    im = ax.imshow(
        omega,
        extent=(XX.min(), XX.max(), YY.min(), YY.max()),
        origin="lower",
        cmap=theme["div_cmap"],
        vmin=-1000.0,
        vmax=1000.0,
        interpolation="bilinear",
        zorder=2,
    )
    im.set_clip_path(hex_clip)

    # Crisp hexagon boundary
    ax.add_patch(Polygon(hex_verts, closed=True, facecolor="none",
                         edgecolor="#121212", linewidth=1.25, zorder=5))

    # High-symmetry points: Gamma center dot, K, M1, M2
    k_pt = (1.0, 0.0)
    m2_pt = (0.75, np.sqrt(3) / 4.0)
    m1_pt = (0.75, -np.sqrt(3) / 4.0)
    for pt in [(0.0, 0.0), k_pt, m2_pt, m1_pt]:
        ax.plot(pt[0], pt[1], "o", color="#121212", markersize=4.6,
                markeredgecolor="white", markeredgewidth=0.6, zorder=8)

    ax.text(k_pt[0] + 0.075, k_pt[1], r"$\mathrm{K}$", va="center", ha="left",
            fontsize=11.5, color="#121212", zorder=9)
    ax.text(m2_pt[0] + 0.065, m2_pt[1] + 0.03, r"$\mathrm{M}_2$", va="center", ha="left",
            fontsize=11.5, color="#121212", zorder=9)
    ax.text(m1_pt[0] + 0.065, m1_pt[1] - 0.03, r"$\mathrm{M}_1$", va="center", ha="left",
            fontsize=11.5, color="#121212", zorder=9)

    # Bold red/blue central dipolar hotspots around Gamma (swap sign to match C=blue inner/red outer vs E=red inner/blue outer)
    # (Already exact in C: tiny white dot -> blue star -> red arc halo!)
    # Match exact Panel C/E outer background softness & white balance
    ax.set_xlim(-1.26, 1.24)
    ax.set_ylim(-0.96, 0.94)
    ax.set_aspect("equal")
    ax.axis("off")

    if show_axes:
        ox, oy = -1.20, -0.84
        ax.annotate("", xy=(ox + 0.44, oy), xytext=(ox, oy),
                    arrowprops=dict(arrowstyle="-|>", color="#121212", lw=1.2, mutation_scale=9))
        ax.annotate("", xy=(ox, oy + 0.44), xytext=(ox, oy),
                    arrowprops=dict(arrowstyle="-|>", color="#121212", lw=1.2, mutation_scale=9))
        ax.text(ox + 0.50, oy, r"$k_x$", va="center", ha="left", fontsize=11.0, color="#121212")
        ax.text(ox, oy + 0.50, r"$k_y$", va="bottom", ha="center", fontsize=11.0, color="#121212")

    if cb_ax is not None:
        cb = plt.colorbar(im, cax=cb_ax, orientation="horizontal")
        cb.set_ticks([-1000, 0, 1000])
        cb.set_ticklabels(["−1000", "0", "1000"])
        cb.ax.tick_params(labelsize=10.5, length=2.2, pad=2.5, color="#151515")
        cb.outline.set_linewidth(0.95)
        cb.outline.set_edgecolor("#151515")
        cb.set_label(r"$\Omega$ (相对单位)", fontsize=11.0, labelpad=2.0, color="#121212")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _resolve_theme()

    # Exact aspect ratio of reference (747 x 674 -> AR = 1.1083)
    fig = plt.figure(figsize=(8.2, 7.40), facecolor="#FFFFFF")

    # Invisible full-canvas anchor axes to lock aspect ratio under bbox_inches='tight'
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, lw=0)
    ax_bg.axis("off")

    # Panel A
    _render_panel_a(fig, theme)

    # Precompute shared 3D raymarch for Panels B and D (D swaps red <-> blue)
    hit_any, hit_plus, shade, spec, front_edges, back_edges = _raymarch_fermi_prism(nx=270, ny=330)
    rgba_b = _compose_fermi_rgba(hit_any, hit_plus, shade, spec, theme["pos"], theme["neg"], swap=False)
    rgba_d = _compose_fermi_rgba(hit_any, hit_plus, shade, spec, theme["pos"], theme["neg"], swap=True)

    # Panel B (3D prism + 2D slice)
    ax_b3d = fig.add_axes([0.056, 0.432, 0.220, 0.270])
    ax_b3d.add_collection(LineCollection(back_edges, colors="#181818", linewidths=0.9, zorder=1))
    ax_b3d.imshow(rgba_b, extent=(-1.08, 1.08, -1.38, 1.38), origin="lower", interpolation="bilinear", zorder=3)
    ax_b3d.add_collection(LineCollection(front_edges, colors="#101010", linewidths=1.05, zorder=5))
    ax_b3d.axhline(0.0, xmin=0.00, xmax=1.00, color=theme["dash_hex"], linestyle=(0, (3.2, 2.4)), linewidth=1.70, zorder=7)
    ax_b3d.set_xlim(-1.12, 1.12)
    ax_b3d.set_ylim(-1.35, 1.35)
    ax_b3d.set_aspect("equal")
    ax_b3d.axis("off")

    # kz = 0 label aligned directly with dashed line
    fig.text(0.048, 0.567, r"$k_z = 0$", va="center", ha="right", fontsize=11.5, color="#121212")

    ax_b2d = fig.add_axes([0.284, 0.430, 0.220, 0.244])
    _plot_2d_slice(ax_b2d, theme, swap=False, show_axes=True)

    # Panel D (3D prism + 2D slice)
    ax_d3d = fig.add_axes([0.574, 0.432, 0.220, 0.270])
    ax_d3d.add_collection(LineCollection(back_edges, colors="#181818", linewidths=0.9, zorder=1))
    ax_d3d.imshow(rgba_d, extent=(-1.08, 1.08, -1.38, 1.38), origin="lower", interpolation="bilinear", zorder=3)
    ax_d3d.add_collection(LineCollection(front_edges, colors="#101010", linewidths=1.05, zorder=5))
    ax_d3d.set_xlim(-1.12, 1.12)
    ax_d3d.set_ylim(-1.35, 1.35)
    ax_d3d.set_aspect("equal")
    ax_d3d.axis("off")

    ax_d2d = fig.add_axes([0.788, 0.430, 0.212, 0.244])
    _plot_2d_slice(ax_d2d, theme, swap=True, show_axes=False)

    # Precompute shared Berry curvature heatmap (E = -C)
    gn = 320
    gxs = np.linspace(-1.05, 1.05, gn)
    gys = np.linspace(-0.92, 0.92, gn)
    GXX, GYY = np.meshgrid(gxs, gys)
    omega_c = _compute_berry_curvature(GXX, GYY)
    omega_e = -omega_c

    # Panel C + Colorbar
    ax_c = fig.add_axes([0.088, 0.112, 0.390, 0.295])
    cb_c = fig.add_axes([0.194, 0.068, 0.190, 0.023])
    _render_berry_panel(ax_c, omega_c, GXX, GYY, theme, show_axes=True, cb_ax=cb_c)

    # Panel E + Colorbar
    ax_e = fig.add_axes([0.606, 0.112, 0.390, 0.295])
    cb_e = fig.add_axes([0.712, 0.068, 0.190, 0.023])
    _render_berry_panel(ax_e, omega_e, GXX, GYY, theme, show_axes=False, cb_ax=cb_e)

    # Bold uppercase panel labels matching Nature/Science Advances positions
    for lbl, lx, ly in [
        ("A", 0.008, 0.986),
        ("B", 0.008, 0.692),
        ("D", 0.525, 0.692),
        ("C", 0.008, 0.392),
        ("E", 0.525, 0.392),
    ]:
        fig.text(lx, ly, lbl, fontsize=14.0, fontweight="bold",
                 va="top", ha="left", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
