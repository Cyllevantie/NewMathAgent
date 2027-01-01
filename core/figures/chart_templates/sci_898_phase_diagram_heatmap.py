# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Polygon, Rectangle, FancyArrowPatch, Circle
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


def _mix_hex(c1, c2, t):
    r1 = np.array(mcolors.to_rgb(c1))
    r2 = np.array(mcolors.to_rgb(c2))
    return mcolors.to_hex(np.clip((1.0 - t) * r1 + t * r2, 0.0, 1.0))


def _resolve_theme():
    """Return theme dict supporting exact reference colors and NMA recolor modes."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    recolor = bool(env_cmap or env_pal or env_custom)
    if not recolor:
        # Exact reference gradient from VII (light periwinkle) through X to XXII (deep navy blue)
        grad_stops = [
            (0.00, "#C2CCE4"),
            (0.13, "#B9C4E0"),
            (0.26, "#9FAED2"),
            (0.39, "#8496C3"),
            (0.52, "#6E82B5"),
            (0.65, "#596FA8"),
            (0.78, "#475E9C"),
            (0.91, "#395393"),
            (1.00, "#334A84"),
        ]
        grad_cmap = mcolors.LinearSegmentedColormap.from_list("ref_ice_grad", grad_stops)
        return {
            "recolor": False,
            "grad_cmap": grad_cmap,
            "c_xxii": "#334A84",
            "c_vii": "#C2CCE4",
            "c_viii": "#C6DAEC",
            "c_vi": "#D9E8F4",
            "c_ih": "#F1FBFD",
            "c_iii": "#EAF8FD",
            "c_ii": "#E7F8FC",
            "c_v": "#EDF7FD",
            "c_liquid": "#FFFFFF",
            "c_text": "#12203B",
            "c_text_dark": "#0F1A30",
            "c_atom_main": "#6FB9CD",
            "c_atom_mid": "#EBC9CF",
            "c_bond_main": "#9EC6D6",
            "c_bond_mid": "#E5CDD3",
            "c_triad_c": "#0026E6",
            "c_triad_b": "#00C800",
            "c_triad_a": "#CC1818",
        }

    # Recolor mode: ensure prominent color shift across background gradient, discrete phases, and crystals
    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
        stops = np.linspace(0.18, 0.92, 9)
        grad_cmap = mcolors.LinearSegmentedColormap.from_list(
            "recolor_grad", [base_cmap(s) for s in stops]
        )
        c_vii = mcolors.to_hex(grad_cmap(0.05))
        c_xxii = mcolors.to_hex(grad_cmap(0.98))
        c_viii = _mix_hex(c_vii, "#FFFFFF", 0.14)
        c_vi = _mix_hex(c_vii, "#FFFFFF", 0.38)
        c_ih = _mix_hex(c_vii, "#FFFFFF", 0.72)
        c_iii = _mix_hex(c_vii, "#FFFFFF", 0.60)
        c_ii = _mix_hex(c_vii, "#FFFFFF", 0.52)
        c_v = _mix_hex(c_vii, "#FFFFFF", 0.64)
        c_atom_main = mcolors.to_hex(base_cmap(0.45))
        c_atom_mid = mcolors.to_hex(base_cmap(0.85))
    else:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = list(pal) + ["#D95F02", "#1B9E77", "#7570B3"]
        c_light = _mix_hex(pal[0], "#FFFFFF", 0.45)
        c_mid = pal[1]
        c_dark = _mix_hex(pal[2], "#111111", 0.25)
        grad_cmap = mcolors.LinearSegmentedColormap.from_list(
            "recolor_pal", [c_light, pal[0], c_mid, c_dark]
        )
        c_vii = c_light
        c_xxii = c_dark
        c_viii = _mix_hex(pal[1], "#FFFFFF", 0.52)
        c_vi = _mix_hex(pal[0], "#FFFFFF", 0.65)
        c_ih = _mix_hex(pal[0], "#FFFFFF", 0.85)
        c_iii = _mix_hex(pal[1], "#FFFFFF", 0.78)
        c_ii = _mix_hex(pal[2], "#FFFFFF", 0.72)
        c_v = _mix_hex(pal[0], "#FFFFFF", 0.78)
        c_atom_main = pal[0]
        c_atom_mid = _mix_hex(pal[1], "#FFFFFF", 0.35)

    # Adaptive contrast for label text on XXII
    lum = np.dot(mcolors.to_rgb(c_xxii), [0.299, 0.587, 0.114])
    c_text_dark = "#111827" if lum > 0.38 else "#F8FAFC"

    return {
        "recolor": True,
        "grad_cmap": grad_cmap,
        "c_xxii": c_xxii,
        "c_vii": c_vii,
        "c_viii": c_viii,
        "c_vi": c_vi,
        "c_ih": c_ih,
        "c_iii": c_iii,
        "c_ii": c_ii,
        "c_v": c_v,
        "c_liquid": "#FFFFFF",
        "c_text": "#172033",
        "c_text_dark": c_text_dark,
        "c_atom_main": c_atom_main,
        "c_atom_mid": c_atom_mid,
        "c_bond_main": _mix_hex(c_atom_main, "#FFFFFF", 0.35),
        "c_bond_mid": _mix_hex(c_atom_mid, "#FFFFFF", 0.20),
        "c_triad_c": "#0026E6",
        "c_triad_b": "#00B800",
        "c_triad_a": "#CC1818",
    }


def _pressure_to_u(p, u_split=0.4112):
    """Piecewise map: log10 [0.1, 10] -> [0, u_split], linear [10, 500] -> [u_split, 1]."""
    p = np.asarray(p, dtype=float)
    u = np.where(
        p <= 10.0,
        u_split * (np.log10(np.maximum(p, 1e-6)) + 1.0) / 2.0,
        u_split + (1.0 - u_split) * (p - 10.0) / 490.0,
    )
    return u


def _temp_to_v(t):
    return (np.asarray(t, dtype=float) - 240.0) / 100.0


def _composite_rgba(dst, src, x0, y0):
    """Alpha-composite src RGBA float [0,1] onto dst RGBA float [0,1] at pixel (x0, y0)."""
    h, w, _ = src.shape
    H, W, _ = dst.shape
    dx0 = max(0, x0)
    dy0 = max(0, y0)
    dx1 = min(W, x0 + w)
    dy1 = min(H, y0 + h)
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sx0 = dx0 - x0
    sy0 = dy0 - y0
    sx1 = sx0 + (dx1 - dx0)
    sy1 = sy0 + (dy1 - dy0)

    s_rgb = src[sy0:sy1, sx0:sx1, :3]
    s_a = src[sy0:sy1, sx0:sx1, 3:4]
    d_rgb = dst[dy0:dy1, dx0:dx1, :3]
    d_a = dst[dy0:dy1, dx0:dx1, 3:4]

    out_a = s_a + d_a * (1.0 - s_a)
    safe_a = np.where(out_a > 1e-6, out_a, 1.0)
    out_rgb = (s_rgb * s_a + d_rgb * d_a * (1.0 - s_a)) / safe_a
    dst[dy0:dy1, dx0:dx1, :3] = out_rgb
    dst[dy0:dy1, dx0:dx1, 3:4] = out_a


def _make_sphere_sprite(radius_px, base_hex, is_pink=False):
    """Render a photorealistic 3D Blinn-Phong glossy sphere RGBA sprite."""
    size = int(np.ceil(radius_px * 2)) + 4
    if size % 2 == 0:
        size += 1
    cy = cx = (size - 1) / 2.0
    yy, xx = np.mgrid[0:size, 0:size]
    nx = (xx - cx) / radius_px
    ny = (cy - yy) / radius_px  # +y up
    r2 = nx * nx + ny * ny
    r = np.sqrt(r2)

    # Anti-aliased edge
    aa = np.clip((radius_px + 0.7 - r * radius_px) / 1.4, 0.0, 1.0)
    nz = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))

    # Key light from upper-left front, gentle fill from lower-right
    lx, ly, lz = -0.36, 0.50, 0.79
    l_norm = np.sqrt(lx * lx + ly * ly + lz * lz)
    lx, ly, lz = lx / l_norm, ly / l_norm, lz / l_norm

    ndotl = np.clip(nx * lx + ny * ly + nz * lz, 0.0, 1.0)
    # Halfway vector for Blinn-Phong specular (view dir = (0, 0, 1))
    hx, hy, hz = lx, ly, lz + 1.0
    h_norm = np.sqrt(hx * hx + hy * hy + hz * hz)
    ndoth = np.clip((nx * hx + ny * hy + nz * hz) / h_norm, 0.0, 1.0)

    spec_pow = 28.0 if not is_pink else 22.0
    spec_str = 0.72 if not is_pink else 0.55
    spec = (ndoth ** spec_pow) * spec_str

    base_rgb = np.array(mcolors.to_rgb(base_hex))
    # Subtle rim/ambient occlusion at edges
    ambient = 0.36 if not is_pink else 0.48
    diffuse = (0.72 if not is_pink else 0.62) * ndotl
    rim = 0.14 * ((1.0 - nz) ** 2.2)

    # Cool blue-slate shade tint near bottom for main spheres, warm-mauve for pink spheres
    shade_rgb = base_rgb * (0.42 if not is_pink else 0.62)
    hi_rgb = np.array([0.92, 0.98, 1.00]) if not is_pink else np.array([1.00, 0.96, 0.97])

    rgb = (
        shade_rgb[None, None, :] * (1.0 - np.clip(ambient + diffuse, 0.0, 1.0))[..., None]
        + base_rgb[None, None, :] * np.clip(ambient + diffuse, 0.0, 1.0)[..., None] * 1.05
    )
    rgb = rgb + rim[..., None] * np.array([0.16, 0.22, 0.26])[None, None, :]
    rgb = rgb * (1.0 - spec[..., None]) + hi_rgb[None, None, :] * spec[..., None]
    rgb = np.clip(rgb, 0.0, 1.0)

    rgba = np.zeros((size, size, 4), dtype=float)
    rgba[:, :, :3] = rgb
    rgba[:, :, 3] = aa
    return rgba


def _draw_bond_cylinder(canvas, p1, p2, half_width, color_end, color_mid):
    """Draw a 3D-shaded cylindrical bond between p1 and p2 (in pixel coords)."""
    H, W, _ = canvas.shape
    x1, y1 = p1
    x2, y2 = p2
    dx = x2 - x1
    dy = y2 - y1
    length = np.hypot(dx, dy)
    if length < 1e-4:
        return
    ux, uy = dx / length, dy / length
    px, py = -uy, ux  # perpendicular unit vector

    pad = half_width + 2.0
    ix0 = max(0, int(np.floor(min(x1, x2) - pad)))
    ix1 = min(W, int(np.ceil(max(x1, x2) + pad)))
    iy0 = max(0, int(np.floor(min(y1, y2) - pad)))
    iy1 = min(H, int(np.ceil(max(y1, y2) + pad)))
    if ix1 <= ix0 or iy1 <= iy0:
        return

    yy, xx = np.mgrid[iy0:iy1, ix0:ix1]
    rx = xx - x1
    ry = yy - y1
    along = rx * ux + ry * uy
    perp = rx * px + ry * py

    t = np.clip(along / length, 0.0, 1.0)
    mask_len = (along >= 0.0) & (along <= length)
    aa_perp = np.clip((half_width + 0.65 - np.abs(perp)) / 1.3, 0.0, 1.0)
    alpha = aa_perp * mask_len.astype(float)
    if not np.any(alpha > 0.01):
        return

    # Cylindrical normal shading across perpendicular axis
    sn = np.clip(perp / max(half_width, 1e-4), -1.0, 1.0)
    nz = np.sqrt(np.clip(1.0 - sn * sn, 0.0, 1.0))
    # Light slightly toward negative perp (top/left depending on orientation)
    bias = -0.35 if abs(ux) >= abs(uy) else -0.38
    shade = np.clip(0.45 + 0.50 * (nz * 0.85 + sn * bias), 0.28, 1.08)
    spec = (np.clip(nz * 0.90 + sn * bias * 1.15, 0.0, 1.0) ** 10) * 0.35

    c_end = np.array(mcolors.to_rgb(color_end))
    c_mid = np.array(mcolors.to_rgb(color_mid))
    # Smooth gradient: cyan near main atom (t < 0.26), pale pink toward midpoint atom (t > 0.38)
    blend = np.clip((t - 0.19) / 0.20, 0.0, 1.0)
    # Symmetrical around midpoint if bond spans atom-to-atom
    base_rgb = (1.0 - blend[..., None]) * c_end + blend[..., None] * c_mid
    rgb = np.clip(base_rgb * shade[..., None] + spec[..., None], 0.0, 1.0)

    src = np.zeros((iy1 - iy0, ix1 - ix0, 4), dtype=float)
    src[:, :, :3] = rgb
    src[:, :, 3] = alpha
    _composite_rgba(canvas, src, ix0, iy0)


def _render_crystal_rgba(grid_norm, bond_mid_offsets, theme, width_px=520, height_px=520):
    """
    Render a 4x4 ball-and-stick crystal lattice into an RGBA numpy array.
    grid_norm: array of shape (4, 4, 2) with normalized coordinates in [0, 1] (origin bottom-left).
    bond_mid_offsets: dict with optional offsets for midpoint pink spheres.
    """
    canvas = np.zeros((height_px, width_px, 4), dtype=float)
    margin_x = 0.085 * width_px
    margin_y = 0.085 * height_px
    span_x = width_px - 2.0 * margin_x
    span_y = height_px - 2.0 * margin_y

    def to_px(pt):
        # Image row 0 is top -> flip y
        return (margin_x + pt[0] * span_x, margin_y + (1.0 - pt[1]) * span_y)

    r_main = 0.044 * min(width_px, height_px)
    r_mid = 0.0175 * min(width_px, height_px)
    bond_hw = 0.0112 * min(width_px, height_px)

    pts = np.zeros((4, 4, 2), dtype=float)
    for r in range(4):
        for c in range(4):
            pts[r, c] = to_px(grid_norm[r, c])

    # Layer 1: draw bonds (two half-bonds meeting at midpoint pink sphere)
    mid_points = []
    # Horizontal bonds
    for r in range(4):
        for c in range(3):
            p1 = pts[r, c]
            p2 = pts[r, c + 1]
            off = bond_mid_offsets.get(("h", r, c), (0.0, 0.0))
            pm = (0.5 * (p1[0] + p2[0]) + off[0] * span_x,
                  0.5 * (p1[1] + p2[1]) - off[1] * span_y)
            _draw_bond_cylinder(canvas, p1, pm, bond_hw, theme["c_bond_main"], theme["c_bond_mid"])
            _draw_bond_cylinder(canvas, p2, pm, bond_hw, theme["c_bond_main"], theme["c_bond_mid"])
            mid_points.append(pm)

    # Vertical bonds
    for r in range(3):
        for c in range(4):
            p1 = pts[r, c]
            p2 = pts[r + 1, c]
            off = bond_mid_offsets.get(("v", r, c), (0.0, 0.0))
            pm = (0.5 * (p1[0] + p2[0]) + off[0] * span_x,
                  0.5 * (p1[1] + p2[1]) - off[1] * span_y)
            _draw_bond_cylinder(canvas, p1, pm, bond_hw, theme["c_bond_main"], theme["c_bond_mid"])
            _draw_bond_cylinder(canvas, p2, pm, bond_hw, theme["c_bond_main"], theme["c_bond_mid"])
            mid_points.append(pm)

    # Layer 2: small pink midpoint spheres
    mid_sprite = _make_sphere_sprite(r_mid, theme["c_atom_mid"], is_pink=True)
    mh, mw, _ = mid_sprite.shape
    for pm in mid_points:
        _composite_rgba(canvas, mid_sprite, int(round(pm[0] - mw / 2.0)), int(round(pm[1] - mh / 2.0)))

    # Layer 3: large cyan-blue spheres on top
    main_sprite = _make_sphere_sprite(r_main, theme["c_atom_main"], is_pink=False)
    bh, bw, _ = main_sprite.shape
    for r in range(4):
        for c in range(4):
            p = pts[r, c]
            _composite_rgba(canvas, main_sprite, int(round(p[0] - bw / 2.0)), int(round(p[1] - bh / 2.0)))

    return canvas


def _draw_triad(ax, u0, v0, du, dv, theme):
    """Draw crystallographic a/b/c coordinate axis triad in (u, v) plot coordinates."""
    # +c arrow (blue, vertical)
    arr_c = FancyArrowPatch(
        (u0, v0), (u0, v0 + dv),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        color=theme["c_triad_c"], linewidth=1.6, zorder=10,
    )
    ax.add_patch(arr_c)
    ax.text(u0, v0 + dv + 0.012, "c", color="#111111", fontsize=10.5,
            fontstyle="italic", ha="center", va="bottom", zorder=11)

    # +b arrow (green, horizontal)
    arr_b = FancyArrowPatch(
        (u0, v0), (u0 + du, v0),
        arrowstyle="-|>,head_length=5.5,head_width=3.2",
        color=theme["c_triad_b"], linewidth=1.6, zorder=10,
    )
    ax.add_patch(arr_b)
    ax.text(u0 + du + 0.008, v0, "b", color="#111111", fontsize=10.5,
            fontstyle="italic", ha="left", va="center", zorder=11)

    # +a axis dot (red sphere pointing out of page) with white rim and centered italic 'a'
    ax.scatter([u0], [v0], s=86, color=theme["c_triad_a"],
               edgecolors="#FFFFFF", linewidths=0.7, zorder=12)
    ax.text(u0, v0 - 0.0005, "a", color="#FFFFFF", fontsize=8.0,
            fontstyle="italic", fontweight="bold", ha="center", va="center", zorder=13)


def main():
    theme = _resolve_theme()
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Reference image aspect ratio: 1053 x 837 -> AR = 1.2580
    fig = plt.figure(figsize=(8.424, 6.696), dpi=240, facecolor="#FFFFFF")

    # Invisible full-canvas anchor frame so bbox_inches="tight" preserves exact 1.258 aspect ratio
    fig.patches.append(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure,
                  facecolor="none", edgecolor="#FEFEFE", linewidth=0.4, zorder=0)
    )

    # Plot axes box closely matching reference margins (left=0.097, right=0.953, bottom=0.090, top=0.983)
    ax = fig.add_axes([0.100, 0.088, 0.864, 0.892])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_facecolor(theme["c_liquid"])

    # 1. Background gradient spanning VII -> X -> XXII (u from 0.266 to 1.000)
    nx_grad = 600
    u_grid = np.linspace(0.266, 1.0, nx_grad)
    # Ramp smoothly from u=0.411 (10 GPa) to u=0.790 (transition into XXII), flat before & after
    s = np.clip((u_grid - 0.411) / (0.790 - 0.411), 0.0, 1.0)
    grad_img = theme["grad_cmap"](s)[None, :, :3]
    # Subtle tonal darkening inside XXII (u >= 0.790) matching the reference step
    xxii_mask = u_grid >= 0.790
    if not theme["recolor"]:
        grad_img[0, xxii_mask, :] = mcolors.to_rgb(theme["c_xxii"])
    else:
        grad_img[0, xxii_mask, :] = grad_img[0, xxii_mask, :] * 0.94

    ax.imshow(
        np.repeat(grad_img, 4, axis=0),
        extent=[0.266, 1.0, 0.0, 1.0],
        origin="lower",
        aspect="auto",
        interpolation="bilinear",
        zorder=1,
    )

    # 2. Exact phase region polygons in (u, v) normalized coordinates
    # Liquid covers left side up to VI melting curve (white background already set)
    vi_melt = np.array([
        [0.1643, 0.326],
        [0.1731, 0.380],
        [0.1765, 0.400],
        [0.1920, 0.500],
        [0.2131, 0.650],
        [0.2360, 0.820],
        [0.2568, 1.000],
    ])
    vi_vii_edge = np.array([
        [0.2664, 0.000],
        [0.2675, 0.100],
        [0.2697, 0.200],
        [0.2719, 0.300],
        [0.2730, 0.400],
        [0.2741, 0.500],
        [0.2752, 0.650],
        [0.2764, 0.800],
        [0.2772, 1.000],
    ])

    # Liquid white polygon explicitly masks gradient left of VI/VII
    poly_liquid = np.vstack([
        [[0.0, 0.244]],
        [[0.010, 0.233], [0.020, 0.213], [0.030, 0.193], [0.040, 0.175],
         [0.050, 0.155], [0.060, 0.125], [0.0666, 0.111],
         [0.080, 0.121], [0.090, 0.133], [0.100, 0.145], [0.110, 0.152],
         [0.120, 0.179], [0.130, 0.211], [0.140, 0.244], [0.150, 0.278],
         [0.160, 0.311], [0.1643, 0.326]],
        vi_melt[1:],
        [[0.0, 1.0]],
    ])
    ax.add_patch(Polygon(poly_liquid, closed=True, facecolor=theme["c_liquid"],
                         edgecolor="none", zorder=2))

    # Ih
    ih_curve = np.array([
        [0.000, 0.244],
        [0.010, 0.233],
        [0.020, 0.213],
        [0.030, 0.193],
        [0.040, 0.175],
        [0.050, 0.155],
        [0.060, 0.125],
        [0.0666, 0.111],
    ])
    poly_ih = np.vstack([[[0.0, 0.0]], ih_curve, [[0.0666, 0.0]]])
    ax.add_patch(Polygon(poly_ih, closed=True, facecolor=theme["c_ih"],
                         edgecolor="none", zorder=2))

    # III
    iii_curve = np.array([
        [0.0666, 0.111],
        [0.080, 0.121],
        [0.090, 0.133],
        [0.100, 0.145],
        [0.110, 0.152],
    ])
    poly_iii = np.vstack([
        [[0.0666, 0.0]],
        iii_curve,
        [[0.110, 0.084], [0.0725, 0.0]],
    ])
    ax.add_patch(Polygon(poly_iii, closed=True, facecolor=theme["c_iii"],
                         edgecolor="none", zorder=2))

    # II
    poly_ii = np.array([
        [0.0725, 0.0],
        [0.110, 0.084],
        [0.124, 0.0],
    ])
    ax.add_patch(Polygon(poly_ii, closed=True, facecolor=theme["c_ii"],
                         edgecolor="none", zorder=2))

    # V
    v_curve = np.array([
        [0.110, 0.152],
        [0.120, 0.179],
        [0.130, 0.211],
        [0.140, 0.244],
        [0.150, 0.278],
        [0.160, 0.311],
        [0.1643, 0.326],
    ])
    poly_v = np.vstack([
        [[0.124, 0.0], [0.110, 0.084]],
        v_curve,
        [[0.1643, 0.0]],
    ])
    ax.add_patch(Polygon(poly_v, closed=True, facecolor=theme["c_v"],
                         edgecolor="none", zorder=2))

    # VI
    poly_vi = np.vstack([
        [[0.1643, 0.0]],
        vi_melt,
        vi_vii_edge[::-1],
    ])
    ax.add_patch(Polygon(poly_vi, closed=True, facecolor=theme["c_vi"],
                         edgecolor="none", zorder=2))

    # VIII
    viii_top_right = np.array([
        [0.2730, 0.3910],
        [0.3100, 0.3915],
        [0.3520, 0.3915],
        [0.3680, 0.3910],
        [0.3800, 0.3865],
        [0.3920, 0.3780],
        [0.4025, 0.3675],
        [0.4105, 0.3540],
        [0.4148, 0.3100],
        [0.4182, 0.2550],
        [0.4204, 0.2000],
        [0.4223, 0.1450],
        [0.4242, 0.0850],
        [0.4254, 0.0250],
        [0.4260, 0.0000],
    ])
    poly_viii = np.vstack([[[0.2664, 0.0]], viii_top_right])
    ax.add_patch(Polygon(poly_viii, closed=True, facecolor=theme["c_viii"],
                         edgecolor="none", zorder=2))

    # 3. Crisp phase boundary lines
    lc = "#151920"
    lw = 1.05
    # Melting curve Ih -> III -> V -> VI
    ax.plot(ih_curve[:, 0], ih_curve[:, 1], color=lc, lw=lw, zorder=4)
    ax.plot(iii_curve[:, 0], iii_curve[:, 1], color=lc, lw=lw, zorder=4)
    ax.plot(v_curve[:, 0], v_curve[:, 1], color=lc, lw=lw, zorder=4)
    ax.plot(vi_melt[:, 0], vi_melt[:, 1], color=lc, lw=lw, zorder=4)
    # Solid-solid vertical/slanted boundaries
    ax.plot([0.0666, 0.0666], [0.0, 0.111], color=lc, lw=lw, zorder=4)
    ax.plot([0.110, 0.110], [0.084, 0.152], color=lc, lw=lw, zorder=4)
    ax.plot([0.0725, 0.110], [0.0, 0.084], color=lc, lw=lw, zorder=4)
    ax.plot([0.110, 0.124], [0.084, 0.0], color=lc, lw=lw, zorder=4)
    ax.plot([0.1643, 0.1643], [0.0, 0.326], color=lc, lw=lw, zorder=4)
    ax.plot(vi_vii_edge[:, 0], vi_vii_edge[:, 1], color=lc, lw=lw, zorder=4)
    # VIII upper/right boundary with a very faint soft halo matching the crossover edge
    ax.plot(viii_top_right[:, 0], viii_top_right[:, 1], color="#63708A", lw=2.4, alpha=0.35, zorder=3)
    ax.plot(viii_top_right[:, 0], viii_top_right[:, 1], color=lc, lw=lw, zorder=4)

    # Dashed boundary between X and XXII
    ax.plot([0.7902, 0.7902], [0.465, 0.734], color="#0B0F17",
            lw=1.7, dashes=(5.2, 3.2), zorder=4)

    # 4. Inlaid 3D crystal lattice diagrams (Phase X & Phase XXII)
    # Phase X: perfectly square 4x4 grid
    xs_x = np.linspace(0.03, 0.97, 4)
    ys_x = np.linspace(0.03, 0.97, 4)
    grid_x = np.zeros((4, 4, 2), dtype=float)
    for r in range(4):
        for c in range(4):
            grid_x[r, c] = (xs_x[c], ys_x[r])

    img_x = _render_crystal_rgba(grid_x, {}, theme, width_px=540, height_px=540)
    # Keep physical square pixel aspect by matching box width/height to plot box ratio
    ax.imshow(img_x, extent=[0.468, 0.708, 0.150, 0.442],
              origin="upper", aspect="auto", interpolation="bicubic", zorder=6)

    # Phase XXII: staggered/buckled 4x4 grid reproducing the distorted lattice (straight bonds)
    grid_xxii = np.array([
        [[0.032, 0.036], [0.336, 0.036], [0.640, 0.036], [0.944, 0.036]],  # row 0 (bottom)
        [[0.062, 0.344], [0.366, 0.346], [0.670, 0.344], [0.974, 0.346]],  # row 1
        [[0.008, 0.654], [0.312, 0.652], [0.616, 0.654], [0.920, 0.652]],  # row 2
        [[0.068, 0.962], [0.372, 0.962], [0.676, 0.962], [0.980, 0.962]],  # row 3 (top)
    ], dtype=float)

    img_xxii = _render_crystal_rgba(grid_xxii, {}, theme, width_px=540, height_px=540)
    ax.imshow(img_xxii, extent=[0.778, 0.996, 0.156, 0.442],
              origin="upper", aspect="auto", interpolation="bicubic", zorder=6, clip_on=True)

    # 5. Crystallographic a/b/c coordinate axis triads
    _draw_triad(ax, u0=0.456, v0=0.125, du=0.043, dv=0.056, theme=theme)
    _draw_triad(ax, u0=0.764, v0=0.140, du=0.043, dv=0.056, theme=theme)

    # 6. Phase labels (Chinese for Liquid -> 液相, universal Roman numerals for ice phases)
    ct = theme["c_text"]
    cd = theme["c_text_dark"]
    ax.text(0.080, 0.625, "液相", color=ct, fontsize=14.0, ha="center", va="center", zorder=8)
    ax.text(0.032, 0.082, "Ih", color=ct, fontsize=12.5, ha="center", va="center", zorder=8)
    ax.text(0.088, 0.085, "III", color=ct, fontsize=11.5, ha="center", va="center", zorder=8)
    ax.text(0.104, 0.025, "II", color=ct, fontsize=11.0, ha="center", va="center", zorder=8)
    ax.text(0.140, 0.112, "V", color=ct, fontsize=11.8, ha="center", va="center", zorder=8)
    ax.text(0.233, 0.450, "VI", color=ct, fontsize=13.0, ha="center", va="center", zorder=8)
    ax.text(0.368, 0.625, "VII", color=ct, fontsize=13.2, ha="center", va="center", zorder=8)
    ax.text(0.348, 0.174, "VIII", color=ct, fontsize=13.0, ha="center", va="center", zorder=8)
    ax.text(0.606, 0.625, "X", color=cd if theme["recolor"] else ct, fontsize=13.2,
            ha="center", va="center", zorder=8)
    ax.text(0.916, 0.625, "XXII", color=cd, fontsize=13.0,
            ha="center", va="center", zorder=8)

    # 7. Axes frame, inward ticks, slanted break markers at P = 10 GPa
    for sp in ("top", "bottom", "left", "right"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_linewidth(1.4)
        ax.spines[sp].set_color("#181818")
        ax.spines[sp].set_zorder(15)

    # Ticks matching exact piecewise pressure scale (u_split = 0.4112)
    p_ticks = [0.1, 1, 10, 100, 200, 300, 400, 500]
    u_ticks = _pressure_to_u(p_ticks, u_split=0.4112)
    p_labels = ["0.1", "1", "10", "100", "200", "300", "400", "500"]
    ax.set_xticks(u_ticks)
    ax.set_xticklabels(p_labels, fontsize=13.0, color="#111111")

    t_ticks = [240, 260, 280, 300, 320, 340]
    v_ticks = _temp_to_v(t_ticks)
    ax.set_yticks(v_ticks)
    ax.set_yticklabels([str(t) for t in t_ticks], fontsize=13.0, color="#111111")

    ax.tick_params(axis="x", which="major", direction="in", length=8.5, width=1.25,
                   top=False, bottom=True, pad=10, color="#181818")
    ax.tick_params(axis="y", which="major", direction="in", length=8.5, width=1.25,
                   left=True, right=False, pad=8, color="#181818")
    ax.tick_params(axis="both", which="minor", length=0)

    # Hide the right-most x tick stick overlapping right spine & left-most tick overlapping left spine
    ax.xaxis.get_major_ticks()[0].tick1line.set_visible(False)
    ax.xaxis.get_major_ticks()[-1].tick1line.set_visible(False)

    # Classic slanted axis break mark '/' at P = 10 GPa on both bottom and top spines
    u_brk = 0.4112
    brk_dx = 0.0105
    brk_dy = 0.0175
    ax.plot([u_brk - brk_dx, u_brk + brk_dx], [-brk_dy, brk_dy],
            color="#111111", lw=1.45, clip_on=False, zorder=20)
    ax.plot([u_brk - brk_dx, u_brk + brk_dx], [1.0 - brk_dy, 1.0 + brk_dy],
            color="#111111", lw=1.45, clip_on=False, zorder=20)

    # Clean Chinese axis titles
    ax.set_xlabel("压强 (GPa)", fontsize=14.8, color="#111111", labelpad=9)
    ax.set_ylabel("温度 (K)", fontsize=14.8, color="#111111", labelpad=10)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
