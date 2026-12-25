# -*- coding: utf-8 -*-
"""
d00393: 3D费舍尔信息辐射方向瓣图 (Nat Mater 1:1 pure Matplotlib replication)
Template ID: sci_393_surface3d (1:1 Top-Journal Scientific Replication)
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.collections import PolyCollection
from matplotlib.patches import Polygon, Rectangle, Ellipse, FancyArrowPatch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_cmap:
        lobe_cmap = plt.get_cmap(env_cmap)
    else:
        # Exact blue -> ocean teal -> emerald green -> olive yellow-green gradient
        lobe_cmap = mcolors.LinearSegmentedColormap.from_list(
            "fisher_lobe",
            [
                (0.00, "#023B6B"),
                (0.20, "#036A8B"),
                (0.42, "#0E9A84"),
                (0.66, "#4AB051"),
                (0.84, "#B5CE2C"),
                (1.00, "#EEE642"),
            ],
        )

    if use_palette:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        plane_base = pal[0]
        plane_mid = pal[0]
        plane_back = pal[2] if len(pal) > 2 else pal[0]
        rod_color = pal[1]
        cap_color = pal[3] if len(pal) > 3 else pal[2]
        arrow_color = pal[3] if len(pal) > 3 else pal[2]
        label_blue = pal[3] if len(pal) > 3 else pal[2]
    else:
        plane_base = "#DE3539"
        plane_mid = "#E3585C"
        plane_back = "#E88285"
        rod_color = "#F3CA12"
        cap_color = "#2C95D6"
        arrow_color = "#32A0DF"
        label_blue = "#37A4E4"

    return {
        "lobe_cmap": lobe_cmap,
        "plane_base": plane_base,
        "plane_mid": plane_mid,
        "plane_back": plane_back,
        "rod_color": rod_color,
        "cap_color": cap_color,
        "arrow_color": arrow_color,
        "label_blue": label_blue,
    }


def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c), dtype=float)


def _shade_rgb(rgb, factor):
    if factor >= 1.0:
        t = min(1.0, factor - 1.0)
        return np.clip(rgb + (1.0 - rgb) * t * 0.55, 0.0, 1.0)
    return np.clip(rgb * max(0.0, factor), 0.0, 1.0)


def _make_basis(direction, up_hint=np.array([0.0, 1.0, 0.0])):
    d = np.asarray(direction, dtype=float)
    d = d / np.linalg.norm(d)
    u = np.cross(up_hint, d)
    if np.linalg.norm(u) < 1e-6:
        u = np.cross(np.array([1.0, 0.0, 0.0]), d)
    u = u / np.linalg.norm(u)
    v = np.cross(d, u)
    v = v / np.linalg.norm(v)
    return d, u, v


def _build_lobe_quads(
    origin_3d,
    direction,
    length,
    power=1.6,
    w_u=1.0,
    w_v=1.0,
    tilt_roll=0.0,
    n_alpha=24,
    n_phi=36,
    proj_fn=None,
    depth_fn=None,
    light_dir=None,
    cmap=None,
    val_bias=0.0,
    val_scale=1.0,
    wire_alpha=0.32,
):
    """Build depth-sortable 2D projected polygons for a 3D teardrop radiation lobe."""
    d, u, v = _make_basis(direction)
    if abs(tilt_roll) > 1e-6:
        cr, sr = np.cos(tilt_roll), np.sin(tilt_roll)
        u, v = cr * u + sr * v, -sr * u + cr * v

    # Concentrate grid slightly near origin pinch and near tip for smooth silhouette
    t = np.linspace(0.0, 1.0, n_alpha)
    alpha = (np.pi / 2.0) * (1.0 - 0.992 * (0.5 * (1.0 - np.cos(np.pi * t))))
    phi = np.linspace(0.0, 2.0 * np.pi, n_phi)
    AA, PP = np.meshgrid(alpha, phi, indexing="ij")

    ca = np.cos(AA)
    sa = np.sin(AA)
    r = length * np.power(np.maximum(ca, 0.0), power)

    lx = r * ca
    lu = r * sa * np.cos(PP) * w_u
    lv = r * sa * np.sin(PP) * w_v

    pts = (
        origin_3d[None, None, :]
        + lx[:, :, None] * d[None, None, :]
        + lu[:, :, None] * u[None, None, :]
        + lv[:, :, None] * v[None, None, :]
    )

    # Approximate outward normals via grid finite differences
    dp_a = np.zeros_like(pts)
    dp_a[1:-1] = pts[2:] - pts[:-2]
    dp_a[0] = pts[1] - pts[0]
    dp_a[-1] = pts[-1] - pts[-2]

    dp_p = np.zeros_like(pts)
    dp_p[:, 1:-1] = pts[:, 2:] - pts[:, :-2]
    dp_p[:, 0] = pts[:, 1] - pts[:, -2]
    dp_p[:, -1] = pts[:, 1] - pts[:, -2]

    normals = np.cross(dp_a, dp_p)
    nlen = np.linalg.norm(normals, axis=-1, keepdims=True)
    normals = np.where(nlen > 1e-10, normals / np.maximum(nlen, 1e-10), d[None, None, :])
    # Ensure normals point outward from lobe center
    lobe_center = origin_3d + 0.45 * length * d
    vec_out = pts - lobe_center[None, None, :]
    flip = np.sum(normals * vec_out, axis=-1, keepdims=True) < 0.0
    normals = np.where(flip, -normals, normals)

    # 2D projection & depth
    px, py = proj_fn(pts[..., 0], pts[..., 1], pts[..., 2])
    pz = depth_fn(pts[..., 0], pts[..., 1], pts[..., 2])

    quads = []
    # Light direction in 3D matching reference (front-bottom-right is bright yellow-green)
    ld = light_dir / np.linalg.norm(light_dir)

    for i in range(n_alpha - 1):
        for j in range(n_phi - 1):
            poly = np.array(
                [
                    [px[i, j], py[i, j]],
                    [px[i + 1, j], py[i + 1, j]],
                    [px[i + 1, j + 1], py[i + 1, j + 1]],
                    [px[i, j + 1], py[i, j + 1]],
                ]
            )
            z_avg = 0.25 * (pz[i, j] + pz[i + 1, j] + pz[i + 1, j + 1] + pz[i, j + 1])
            n_avg = 0.25 * (
                normals[i, j] + normals[i + 1, j] + normals[i + 1, j + 1] + normals[i, j + 1]
            )
            nn = np.linalg.norm(n_avg)
            if nn > 1e-9:
                n_avg = n_avg / nn
            r_norm = 0.25 * (r[i, j] + r[i + 1, j] + r[i + 1, j + 1] + r[i, j + 1]) / max(length, 1e-9)

            ndotl = float(np.dot(n_avg, ld))
            # Combine radial intensity + directional lighting for exact blue-teal-green-yellow gradient
            val = 0.38 * r_norm + 0.62 * (0.52 + 0.58 * ndotl)
            val = float(np.clip(val_bias + val_scale * val, 0.0, 1.0))

            rgba = list(cmap(val))
            # Luminous ambient + soft directional shading matching reference lobes
            shade = 0.86 + 0.20 * np.clip(0.5 + 0.5 * ndotl, 0.0, 1.0)
            rgb_shaded = np.clip(np.array(rgba[:3]) * shade, 0.0, 1.0)
            fc = (rgb_shaded[0], rgb_shaded[1], rgb_shaded[2], 1.0)
            ec = (0.04, 0.12, 0.10, wire_alpha)
            quads.append((z_avg, poly, fc, ec))

    return quads


def _draw_incident_plane(ax, bl, br, tr, tl, base_hex, alpha_base=0.62, border_color="#9EA0A2"):
    """Draw a silky-smooth translucent perspective rectangle with Gaussian beam shading (zero grid seams)."""
    rgb = _hex_to_rgb(base_hex)
    bl = np.array(bl, dtype=float)
    br = np.array(br, dtype=float)
    tr = np.array(tr, dtype=float)
    tl = np.array(tl, dtype=float)

    poly_patch = Polygon(
        [bl, br, tr, tl],
        closed=True,
        facecolor="none",
        edgecolor="none",
        zorder=2.5,
    )
    ax.add_patch(poly_patch)

    # Render smooth high-res RGBA gradient clipped strictly to the perspective polygon
    xs = [bl[0], br[0], tr[0], tl[0]]
    ys = [bl[1], br[1], tr[1], tl[1]]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = min(ys), max(ys)

    res = 128
    u = np.linspace(0.0, 1.0, res)
    v = np.linspace(0.0, 1.0, res)
    UU, VV = np.meshgrid(u, v)
    g = np.exp(-(((UU - 0.50) / 0.44) ** 2 + ((VV - 0.48) / 0.44) ** 2))

    rgba = np.zeros((res, res, 4), dtype=float)
    shade = 0.86 + 0.18 * (1.0 - g)
    for c in range(3):
        rgba[..., c] = np.clip(rgb[c] * shade, 0.0, 1.0)
    rgba[..., 3] = np.clip(alpha_base * (0.76 + 0.36 * g), 0.22, 0.88)

    im = ax.imshow(
        rgba,
        extent=[xmin, xmax, ymin, ymax],
        origin="lower",
        interpolation="bilinear",
        aspect="auto",
        zorder=2.5,
    )
    im.set_clip_path(poly_patch)

    border = Polygon(
        [bl, br, tr, tl],
        closed=True,
        facecolor="none",
        edgecolor=border_color,
        linewidth=0.70,
        alpha=0.80,
        zorder=2.6,
    )
    ax.add_patch(border)


def _draw_wavy_arrow_3d(ax, start, end, color_hex, amp=0.0085, waves=2.0, width=0.0115, head_len=0.022, head_w=0.024, z=12.0):
    """Draw a crisp 3D-extruded wavy electromagnetic/information radiation arrow."""
    p0 = np.array(start, dtype=float)
    p1 = np.array(end, dtype=float)
    # Work in aspect-corrected isotropic coordinates so widths & sine waves look natural
    ar = 604.0 / 482.0
    v = np.array([(p1[0] - p0[0]) * ar, p1[1] - p0[1]])
    dist = np.linalg.norm(v)
    if dist < 1e-6:
        return
    t_hat = v / dist
    n_hat = np.array([-t_hat[1], t_hat[0]])

    body_len = max(dist - head_len, dist * 0.55)
    n_pts = 56
    s = np.linspace(0.0, body_len, n_pts)
    phase = 2.0 * np.pi * waves * (s / body_len)
    # Taper wave amplitude smoothly right at start and before arrowhead
    env = np.sin(np.pi * np.clip(s / body_len, 0.0, 1.0)) ** 0.25
    wave = amp * np.sin(phase) * env

    center = np.array([p0[0] * ar, p0[1]])[None, :] + s[:, None] * t_hat[None, :] + wave[:, None] * n_hat[None, :]
    # Tangent along curve for constant ribbon width
    dc = np.gradient(center, axis=0)
    dn = np.linalg.norm(dc, axis=1, keepdims=True)
    tt = dc / np.maximum(dn, 1e-9)
    nn = np.stack([-tt[:, 1], tt[:, 0]], axis=1)

    upper = center + 0.5 * width * nn
    lower = center - 0.5 * width * nn

    # Arrowhead triangle at end
    base_pt = center[-1]
    tip_pt = np.array([p1[0] * ar, p1[1]])
    head_dir = tip_pt - base_pt
    hd_len = np.linalg.norm(head_dir)
    if hd_len > 1e-6:
        hd_t = head_dir / hd_len
    else:
        hd_t = t_hat
    hd_n = np.array([-hd_t[1], hd_t[0]])
    h_left = base_pt + 0.5 * head_w * hd_n
    h_right = base_pt - 0.5 * head_w * hd_n

    outline_iso = np.vstack([upper, [h_left, tip_pt, h_right], lower[::-1]])
    outline = np.column_stack([outline_iso[:, 0] / ar, outline_iso[:, 1]])

    rgb = _hex_to_rgb(color_hex)
    dark_rgb = _shade_rgb(rgb, 0.42)
    edge_rgb = _shade_rgb(rgb, 0.28)
    light_rgb = _shade_rgb(rgb, 1.25)

    # 3D extruded shadow underside
    shadow_shift = np.array([0.0020, -0.0042])
    ax.add_patch(
        Polygon(
            outline + shadow_shift,
            closed=True,
            facecolor=dark_rgb,
            edgecolor=edge_rgb,
            linewidth=0.55,
            joinstyle="round",
            zorder=z,
        )
    )
    # Main bright top face
    ax.add_patch(
        Polygon(
            outline,
            closed=True,
            facecolor=light_rgb,
            edgecolor=edge_rgb,
            linewidth=0.60,
            joinstyle="round",
            zorder=z + 0.2,
        )
    )


def _draw_inset_cylinder(ax, colors):
    """Draw the zoomed-in 3D yellow nanorod with blue end caps and radiating wavy arrows."""
    # Inset box matching exact reference boundaries
    bx0, by0, bw, bh = 0.070, 0.085, 0.332, 0.305
    # Zoom cone behind inset box (connecting cleanly to outer edge of lower-left lobe)
    cone_pts = [
        (bx0 + bw, by0 + bh),
        (0.468, 0.432),
        (0.474, 0.285),
        (bx0 + bw, by0),
    ]
    ax.add_patch(
        Polygon(cone_pts, closed=True, facecolor="#E6E7E9", edgecolor="none", alpha=0.52, zorder=4.2)
    )
    ax.plot([bx0 + bw, 0.468], [by0 + bh, 0.432], color="#1A1A1A", linewidth=0.95, zorder=8.2)
    ax.plot([bx0 + bw, 0.474], [by0, 0.285], color="#1A1A1A", linewidth=0.95, zorder=8.2)

    # White inset box frame
    ax.add_patch(
        Rectangle((bx0, by0), bw, bh, facecolor="#FFFFFF", edgecolor="#1A1A1A", linewidth=1.0, zorder=9.0)
    )

    # Radiating wavy arrows behind/around the cylinder (compact, punchy 3D style)
    arrow_c = colors["arrow_color"]
    # Left arrow (pointing left)
    _draw_wavy_arrow_3d(ax, (0.165, 0.214), (0.080, 0.216), arrow_c, amp=0.0080, waves=1.8, width=0.0105, head_len=0.022, head_w=0.024, z=10.5)
    # Front-left-bottom arrow (pointing down-left)
    _draw_wavy_arrow_3d(ax, (0.172, 0.194), (0.140, 0.125), arrow_c, amp=0.0075, waves=1.7, width=0.0105, head_len=0.022, head_w=0.024, z=11.0)
    # Bottom-middle arrow (pointing down-right)
    _draw_wavy_arrow_3d(ax, (0.205, 0.188), (0.242, 0.112), arrow_c, amp=0.0075, waves=1.9, width=0.0105, head_len=0.022, head_w=0.024, z=11.0)
    # Top-right arrow (pointing up-right)
    _draw_wavy_arrow_3d(ax, (0.305, 0.264), (0.354, 0.318), arrow_c, amp=0.0075, waves=1.8, width=0.0105, head_len=0.022, head_w=0.024, z=10.0)
    # Bottom-right arrow (pointing down-right)
    _draw_wavy_arrow_3d(ax, (0.308, 0.236), (0.368, 0.178), arrow_c, amp=0.0075, waves=2.0, width=0.0105, head_len=0.022, head_w=0.024, z=10.5)

    # 3D Cylinder geometry from front-left center to back-right center
    p_front = np.array([0.174, 0.214])
    p_back = np.array([0.300, 0.258])
    ar = 604.0 / 482.0
    v_iso = np.array([(p_back[0] - p_front[0]) * ar, p_back[1] - p_front[1]])
    v_hat = v_iso / np.linalg.norm(v_iso)
    n_hat = np.array([-v_hat[1], v_hat[0]])  # perpendicular pointing up-left

    rad_iso = 0.036  # half-thickness in isotropic height units
    off = np.array([n_hat[0] / ar, n_hat[1]]) * rad_iso
    t_step = np.array([v_hat[0] / ar, v_hat[1]])

    rod_rgb = _hex_to_rgb(colors["rod_color"])
    cap_rgb = _hex_to_rgb(colors["cap_color"])
    cap_dark = _shade_rgb(cap_rgb, 0.55)
    cap_edge = _shade_rgb(cap_rgb, 0.32)

    # Helper to draw a shaded cylindrical segment along axis [s0, s1]
    def draw_cyl_segment(p0, p1, base_rgb, n_strips=28, z_ord=11.5, cap_front=False, cap_front_color=None):
        thetas = np.linspace(-np.pi / 2.0, np.pi / 2.0, n_strips + 1)
        # Curvature squash along cylinder axis for 3D ellipse end perspective
        ell_squash = 0.34
        polys = []
        fcs = []
        for k in range(n_strips):
            th0, th1 = thetas[k], thetas[k + 1]
            thm = 0.5 * (th0 + th1)
            # 3D elliptical rim offsets (front rim bows toward -t_step, matching visible front face)
            r0 = off * np.sin(th0) - t_step * (rad_iso * ell_squash * np.cos(th0))
            r1 = off * np.sin(th1) - t_step * (rad_iso * ell_squash * np.cos(th1))
            r0_b = off * np.sin(th0) + t_step * (rad_iso * ell_squash * np.cos(th0))
            r1_b = off * np.sin(th1) + t_step * (rad_iso * ell_squash * np.cos(th1))
            polys.append([p0 + r0, p1 + r0_b, p1 + r1_b, p0 + r1])
            # Smooth specular highlight near top-middle (th ~ +0.35 rad)
            lit = 0.62 + 0.48 * np.cos(thm - 0.50)
            c = _shade_rgb(base_rgb, lit)
            fcs.append((c[0], c[1], c[2], 1.0))

        ax.add_collection(PolyCollection(polys, facecolors=fcs, edgecolors="none", antialiased=False, zorder=z_ord))

        # Back silhouette ellipse curve (outer side of cylinder end faces +t_step)
        th_full = np.linspace(-np.pi / 2.0, np.pi / 2.0, 48)
        back_arc = p1[None, :] + np.sin(th_full)[:, None] * off[None, :] + (rad_iso * ell_squash * np.cos(th_full))[:, None] * t_step[None, :]
        top_edge = np.vstack([p0 + off, p1 + off])
        bot_edge = np.vstack([p0 - off, p1 - off])
        ax.plot(back_arc[:, 0], back_arc[:, 1], color="#3A3A3A", linewidth=0.55, zorder=z_ord + 0.05)
        ax.plot(top_edge[:, 0], top_edge[:, 1], color="#3A3A3A", linewidth=0.55, zorder=z_ord + 0.05)
        ax.plot(bot_edge[:, 0], bot_edge[:, 1], color="#3A3A3A", linewidth=0.55, zorder=z_ord + 0.05)

        if cap_front:
            th_c = np.linspace(0.0, 2.0 * np.pi, 64)
            # Front end-cap ellipse
            rim = p0[None, :] + np.sin(th_c)[:, None] * off[None, :] - (rad_iso * ell_squash * np.cos(th_c))[:, None] * t_step[None, :]
            ax.add_patch(
                Polygon(
                    rim,
                    closed=True,
                    facecolor=cap_front_color,
                    edgecolor=cap_edge,
                    linewidth=0.65,
                    zorder=z_ord + 0.12,
                )
            )

    # Back blue end cap (slight overlap with yellow body to eliminate any subpixel gap)
    p_back_cap0 = p_back - 0.018 * t_step
    draw_cyl_segment(p_back_cap0 - 0.004 * t_step, p_back, cap_rgb, n_strips=24, z_ord=11.4)
    # Main yellow rod body
    draw_cyl_segment(p_front + 0.010 * t_step, p_back_cap0 + 0.005 * t_step, rod_rgb, n_strips=32, z_ord=11.6)
    # Front blue end cap with dark blue front circular face
    draw_cyl_segment(p_front, p_front + 0.014 * t_step, cap_rgb, n_strips=24, z_ord=11.8, cap_front=True, cap_front_color=cap_dark)

    # Label \Delta\varepsilon inside inset
    ax.text(
        0.194,
        0.305,
        r"$\Delta\varepsilon$",
        color=colors["label_blue"],
        fontsize=15.5,
        ha="center",
        va="center",
        zorder=13.0,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact aspect ratio of reference (604 x 482 -> 1.253)
    fig = plt.figure(figsize=(6.04, 4.82), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")
    fig.patch.set_facecolor("#FFFFFF")

    # 3D-to-2D projection calibrated directly to the reference axes geometry
    # Origin sits right on the vertical y-axis at (0.541, 0.495)
    ox, oy = 0.541, 0.495
    ar = 604.0 / 482.0  # width / height

    # Basis vectors in screen pixels (normalized to height=1.0)
    # +y straight up, +x up-right (~14°), +z down-right (~-21°)
    vx_s = np.array([np.cos(np.deg2rad(14.5)), np.sin(np.deg2rad(14.5))])
    vy_s = np.array([0.0, 1.0])
    vz_s = np.array([np.cos(np.deg2rad(-21.0)), np.sin(np.deg2rad(-21.0))])

    # Camera forward direction (points roughly toward viewer out of screen for depth sorting)
    # Right-handed-ish screen viewing vector: front is +z slightly +x slightly +y
    view_dir = np.array([-0.38, 0.14, 0.91])
    view_dir = view_dir / np.linalg.norm(view_dir)

    scale = 0.308

    def proj_fn(X, Y, Z):
        sx = (X * vx_s[0] + Y * vy_s[0] + Z * vz_s[0]) * scale
        sy = (X * vx_s[1] + Y * vy_s[1] + Z * vz_s[1]) * scale
        return ox + sx / ar, oy + sy

    def depth_fn(X, Y, Z):
        return X * view_dir[0] + Y * view_dir[1] + Z * view_dir[2]

    # ------------------------------------------------------------------
    # 1. Three translucent incident plane waves (parallel to xy, z < 0)
    # ------------------------------------------------------------------
    planes = [
        ((0.200, 0.530), (0.436, 0.600), (0.436, 0.830), (0.200, 0.760), colors["plane_back"], 0.48),
        ((0.258, 0.505), (0.495, 0.575), (0.495, 0.805), (0.258, 0.735), colors["plane_mid"], 0.56),
        ((0.318, 0.478), (0.555, 0.548), (0.555, 0.778), (0.318, 0.708), colors["plane_base"], 0.66),
    ]
    for bl, br, tr, tl, pcol, palpha in planes:
        _draw_incident_plane(ax, bl, br, tr, tl, pcol, alpha_base=palpha, border_color="#9EA0A2")

    # Negative z axis segment from front plane entering behind left lobe
    ax.plot([0.388, 0.498], [0.562, 0.514], color="#111111", linewidth=1.0, zorder=3.1)
    # Negative x axis segment protruding down-left behind left lobe
    ax.plot([0.368, 0.452], [0.415, 0.445], color="#111111", linewidth=1.0, zorder=3.1)

    # ------------------------------------------------------------------
    # 2. Four 3D Fisher Information Radiation Lobes (clean per-lobe painter's order, zero sawtooth seams)
    # ------------------------------------------------------------------
    def add_lobe(quads, z_ord):
        quads.sort(key=lambda item: item[0])
        ax.add_collection(
            PolyCollection(
                [q[1] for q in quads],
                facecolors=[q[2] for q in quads],
                edgecolors=[q[3] for q in quads],
                linewidths=0.20,
                antialiased=True,
                zorder=z_ord,
            )
        )

    # Back-right lobe (peeking cleanly right & slightly up behind main lobe)
    lobe_back_right = _build_lobe_quads(
        origin_3d=np.array([0.02, 0.02, -0.05]),
        direction=np.array([1.12, 0.02, 0.24]),
        length=1.22,
        power=1.38,
        w_u=0.56,
        w_v=0.40,
        tilt_roll=-0.10,
        n_alpha=30,
        n_phi=44,
        proj_fn=proj_fn,
        depth_fn=depth_fn,
        light_dir=np.array([0.45, -0.80, 0.35]),
        cmap=colors["lobe_cmap"],
        val_bias=-0.04,
        val_scale=1.08,
        wire_alpha=0.24,
    )
    add_lobe(lobe_back_right, z_ord=4.8)

    # Hero main forward-right lobe (large fat teardrop along +z)
    lobe_main = _build_lobe_quads(
        origin_3d=np.array([0.03, 0.00, 0.02]),
        direction=np.array([0.42, -0.06, 0.90]),
        length=1.15,
        power=1.28,
        w_u=0.70,
        w_v=0.52,
        tilt_roll=0.14,
        n_alpha=32,
        n_phi=48,
        proj_fn=proj_fn,
        depth_fn=depth_fn,
        light_dir=np.array([0.45, -0.78, 0.45]),
        cmap=colors["lobe_cmap"],
        val_bias=0.02,
        val_scale=1.10,
        wire_alpha=0.26,
    )
    add_lobe(lobe_main, z_ord=5.1)

    # Front-middle teardrop lobe (cleanly in front of Lobe 3, just right of y-axis)
    lobe_front_mid = _build_lobe_quads(
        origin_3d=np.array([-0.02, -0.01, 0.14]),
        direction=np.array([0.06, -0.60, 0.56]),
        length=0.80,
        power=1.30,
        w_u=0.68,
        w_v=0.52,
        tilt_roll=-0.22,
        n_alpha=30,
        n_phi=44,
        proj_fn=proj_fn,
        depth_fn=depth_fn,
        light_dir=np.array([0.55, -0.75, 0.42]),
        cmap=colors["lobe_cmap"],
        val_bias=-0.04,
        val_scale=1.08,
        wire_alpha=0.26,
    )
    add_lobe(lobe_front_mid, z_ord=5.4)

    # Far-left lobe (steeply vertical teardrop hanging just left of y-axis)
    lobe_left = _build_lobe_quads(
        origin_3d=np.array([-0.04, 0.01, 0.01]),
        direction=np.array([-0.16, -0.78, -0.08]),
        length=0.66,
        power=1.35,
        w_u=0.56,
        w_v=0.42,
        tilt_roll=0.25,
        n_alpha=30,
        n_phi=44,
        proj_fn=proj_fn,
        depth_fn=depth_fn,
        light_dir=np.array([-0.55, -0.68, 0.48]),
        cmap=colors["lobe_cmap"],
        val_bias=-0.02,
        val_scale=1.10,
        wire_alpha=0.26,
    )
    add_lobe(lobe_left, z_ord=5.7)

    # ------------------------------------------------------------------
    # 3. Coordinate axes & arrows (clean crisp vector black arrows)
    # ------------------------------------------------------------------
    ax.annotate(
        "",
        xy=(ox, 0.838),
        xytext=(ox, 0.055),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.05, mutation_scale=10.5, shrinkA=0, shrinkB=0),
        zorder=6.5,
    )
    ax.text(ox + 0.015, 0.816, "$y$", fontsize=14.5, color="#111111", ha="left", va="center", zorder=7.0)

    ax.annotate(
        "",
        xy=(0.908, 0.630),
        xytext=(0.815, 0.602),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.05, mutation_scale=10.5, shrinkA=0, shrinkB=0),
        zorder=6.6,
    )
    ax.text(0.850, 0.656, "$x$", fontsize=14.5, color="#111111", ha="center", va="center", zorder=7.0)

    ax.annotate(
        "",
        xy=(0.822, 0.312),
        xytext=(0.702, 0.382),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.05, mutation_scale=10.5, shrinkA=0, shrinkB=0),
        zorder=6.8,
    )
    ax.text(0.790, 0.382, "$z$", fontsize=14.5, color="#111111", ha="center", va="center", zorder=7.0)

    # ------------------------------------------------------------------
    # 4. Inset zoom box with 3D yellow cylinder & wavy radiation arrows
    # ------------------------------------------------------------------
    _draw_inset_cylinder(ax, colors)

    # ------------------------------------------------------------------
    # 5. Labels & titles (Chinese localized, zero biomedical terms)
    # ------------------------------------------------------------------
    # Panel letter b (bold sans-serif top-left)
    ax.text(0.072, 0.905, "b", fontsize=22, fontweight="bold", color="#000000", ha="left", va="center", zorder=15.0)

    # Main title (localized to Chinese)
    ax.text(
        0.505,
        0.908,
        "费舍尔信息辐射",
        fontsize=15.5,
        fontweight="normal",
        color="#111111",
        ha="center",
        va="center",
        zorder=15.0,
    )

    # Blue S_FI label below the main radiation lobes
    ax.text(
        0.695,
        0.165,
        r"$\mathbf{s}_{\mathrm{FI}}$",
        fontsize=16.5,
        color=colors["label_blue"],
        ha="center",
        va="center",
        zorder=15.0,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
