import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _tint(rgb, factor):
    """factor > 0 lightens toward white; factor < 0 darkens toward black."""
    if factor >= 0:
        return np.clip(rgb + (1.0 - rgb) * factor, 0.0, 1.0)
    return np.clip(rgb * (1.0 + factor), 0.0, 1.0)


def _get_colors():
    recolor_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor_palette:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        c_red = pal[0]
        c_blue = pal[1]
        c_yellow = pal[2]
        c_gray = pal[3]
        c_line_p1 = pal[0]
        c_line_s1 = pal[1]
        c_p1_dark = pal[0]
        c_p1_light = "#" + "".join(
            f"{int(v * 255):02X}" for v in _tint(_hex_to_rgb(pal[0]), 0.58)
        )
        c_s1_dark = pal[1]
        c_s1_light = "#" + "".join(
            f"{int(v * 255):02X}" for v in _tint(_hex_to_rgb(pal[1]), 0.55)
        )
        c_ribbon_blue = pal[1]
        c_ribbon_gray = pal[4]
        c_orange = pal[5]
    else:
        c_red = "#CB534A"
        c_blue = "#5E82C1"
        c_yellow = "#D9C658"
        c_gray = "#58595B"
        c_line_p1 = "#CC2529"
        c_line_s1 = "#1F77B4"
        c_p1_dark = "#CE2A2B"
        c_p1_light = "#F7B2B1"
        c_s1_dark = "#1F77B4"
        c_s1_light = "#A6A3F5"
        c_ribbon_blue = "#5895CE"
        c_ribbon_gray = "#AEB1B5"
        c_orange = "#DC4822"
    return {
        "red": c_red,
        "blue": c_blue,
        "yellow": c_yellow,
        "gray": c_gray,
        "line_p1": c_line_p1,
        "line_s1": c_line_s1,
        "p1_dark": c_p1_dark,
        "p1_light": c_p1_light,
        "s1_dark": c_s1_dark,
        "s1_light": c_s1_light,
        "ribbon_blue": c_ribbon_blue,
        "ribbon_gray": c_ribbon_gray,
        "orange": c_orange,
        "recolor": recolor_palette,
        "cmap_name": cmap_name,
    }


def _render_ribbon_image(base_hex, accent_hex, seed=42, res=320, show_core=True):
    """Render a procedural 3D shaded coiled-ribbon structure via z-buffered tubes."""
    rng = np.random.default_rng(seed)
    base_rgb = _hex_to_rgb(base_hex)
    accent_rgb = _hex_to_rgb(accent_hex)
    silver_rgb = _hex_to_rgb("#E3E5E8")

    # Build 3D tubular curves resembling folded helical coils + loops
    segments = []
    # Asymmetric globular helical coils with connecting loops
    helices = [
        (np.array([-0.72, 0.08, 0.15]), np.array([-0.18, 0.62, -0.08]), 0.14, 2.5, 0.046),
        (np.array([-0.08, 0.72, 0.10]), np.array([0.48, 0.32, -0.18]), 0.13, 2.4, 0.046),
        (np.array([0.58, 0.22, 0.22]), np.array([0.66, -0.35, -0.05]), 0.13, 2.2, 0.044),
        (np.array([-0.66, -0.22, -0.12]), np.array([-0.12, -0.58, 0.24]), 0.14, 2.4, 0.046),
        (np.array([0.08, -0.55, -0.22]), np.array([0.52, -0.22, -0.32]), 0.12, 1.9, 0.042),
        (np.array([-0.34, 0.16, -0.36]), np.array([0.24, 0.42, -0.34]), 0.12, 2.0, 0.042),
        (np.array([-0.26, -0.18, 0.32]), np.array([0.18, -0.34, 0.36]), 0.11, 1.6, 0.040),
    ]
    for p0, p1, rad, turns, thick in helices:
        d = p1 - p0
        length = np.linalg.norm(d)
        u = d / length
        ref = np.array([0.0, 0.0, 1.0])
        if abs(np.dot(u, ref)) > 0.9:
            ref = np.array([0.0, 1.0, 0.0])
        v = np.cross(u, ref)
        v /= np.linalg.norm(v)
        w = np.cross(u, v)
        ts = np.linspace(0, 1, 105)
        ang = ts * turns * 2 * np.pi + rng.uniform(0, 2 * np.pi)
        pts = (
            p0[None, :]
            + ts[:, None] * d[None, :]
            + rad * (np.cos(ang)[:, None] * v[None, :] + np.sin(ang)[:, None] * w[None, :])
        )
        for i, p in enumerate(pts):
            col = base_rgb
            if i < 7 or i > len(pts) - 7:
                col = 0.65 * base_rgb + 0.35 * silver_rgb
            segments.append((p[0], p[1], p[2], thick, col))

    # Connecting smooth loops
    loop_specs = [
        (np.array([-0.72, 0.08, 0.15]), np.array([-0.86, -0.18, 0.0]), np.array([-0.66, -0.22, -0.12])),
        (np.array([-0.18, 0.62, -0.08]), np.array([-0.08, 0.85, 0.08]), np.array([-0.08, 0.72, 0.10])),
        (np.array([0.48, 0.32, -0.18]), np.array([0.82, 0.34, 0.08]), np.array([0.58, 0.22, 0.22])),
        (np.array([0.66, -0.35, -0.05]), np.array([0.58, -0.72, -0.14]), np.array([0.52, -0.22, -0.32])),
        (np.array([-0.12, -0.58, 0.24]), np.array([0.15, -0.76, 0.12]), np.array([0.66, -0.35, -0.05])),
        # Lower protruding silver tails like the reference
        (np.array([0.52, -0.22, -0.32]), np.array([0.74, -0.58, -0.22]), np.array([0.68, -0.82, -0.10])),
        (np.array([-0.38, -0.45, -0.14]), np.array([-0.62, -0.72, -0.08]), np.array([-0.52, -0.86, 0.02])),
    ]
    for idx, (a, c, b) in enumerate(loop_specs):
        ts = np.linspace(0, 1, 60)
        pts = ((1 - ts) ** 2)[:, None] * a + (2 * (1 - ts) * ts)[:, None] * c + (ts**2)[:, None] * b
        col = silver_rgb if idx >= 5 else _tint(base_rgb, 0.20)
        for p in pts:
            segments.append((p[0], p[1], p[2], 0.027, col))

    # Central yellow ring scaffold (core unit)
    if show_core:
        core_pts = []
        for ang in np.linspace(0, 2 * np.pi, 36, endpoint=False):
            core_pts.append((0.18 * np.cos(ang), 0.04 * np.sin(ang) - 0.02, 0.22 + 0.12 * np.sin(ang)))
        for ang in [0, np.pi / 2, np.pi, 3 * np.pi / 2]:
            for s in np.linspace(0.0, 0.22, 12):
                core_pts.append((s * np.cos(ang), 0.04 * np.sin(ang) - 0.02, 0.22 + 0.12 * s * np.sin(ang)))
        for cx, cy, cz in core_pts:
            segments.append((cx, cy, cz, 0.032, accent_rgb))
        # Tiny red nodes attached to core
        for rx, ry, rz in [(-0.08, -0.12, 0.34), (0.09, -0.10, 0.34)]:
            segments.append((rx, ry, rz, 0.038, _hex_to_rgb("#E03B2E")))

    # Z-buffer rasterize spheres with smooth Phong lighting
    img = np.ones((res, res, 4), dtype=float)
    img[:, :, 3] = 0.0
    zbuf = np.full((res, res), -1e9, dtype=float)
    light = np.array([-0.42, 0.56, 0.71])
    light /= np.linalg.norm(light)
    half = light + np.array([0.0, 0.0, 1.0])
    half /= np.linalg.norm(half)

    # Sort coarse back-to-front isn't needed with exact z-buffer
    extent = 0.96
    for cx, cy, cz, rad, col in segments:
        px = (cx + extent) / (2 * extent) * (res - 1)
        py = (extent - cy) / (2 * extent) * (res - 1)
        pr = rad / (2 * extent) * (res - 1)
        x0 = max(0, int(np.floor(px - pr - 1)))
        x1 = min(res - 1, int(np.ceil(px + pr + 1)))
        y0 = max(0, int(np.floor(py - pr - 1)))
        y1 = min(res - 1, int(np.ceil(py + pr + 1)))
        if x1 < x0 or y1 < y0:
            continue
        yy, xx = np.mgrid[y0 : y1 + 1, x0 : x1 + 1]
        dx = (xx - px) / pr
        dy = (py - yy) / pr
        r2 = dx * dx + dy * dy
        mask = r2 <= 1.0
        if not np.any(mask):
            continue
        dz = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
        z = cz + rad * dz
        sub_z = zbuf[y0 : y1 + 1, x0 : x1 + 1]
        vis = mask & (z > sub_z)
        if not np.any(vis):
            continue
        sub_z[vis] = z[vis]
        # Lighting
        ndotl = np.clip(dx * light[0] + dy * light[1] + dz * light[2], 0.0, 1.0)
        ndoth = np.clip(dx * half[0] + dy * half[1] + dz * half[2], 0.0, 1.0)
        # Rim outline darkening for crisp ribbon separation
        rim = np.clip(dz ** 0.45, 0.25, 1.0)
        diff = 0.30 + 0.70 * ndotl
        spec = 0.32 * (ndoth ** 18)
        rgb = np.clip(col[None, None, :] * diff[:, :, None] * rim[:, :, None] + spec[:, :, None], 0.0, 1.0)
        sub_img = img[y0 : y1 + 1, x0 : x1 + 1]
        sub_img[vis, :3] = rgb[vis]
        sub_img[vis, 3] = 1.0

    # Subtle crisp outer edge shadow where ribbon touches background
    return img


def _render_cavity_surface(colors, w=260, h=200):
    """Render a smooth 3D concave pocket surface with Phong shading."""
    x = np.linspace(-1.0, 1.0, w)
    y = np.linspace(-1.0, 1.0, h)
    xx, yy = np.meshgrid(x, y)

    # Concave cavity with sculptural multi-scale molecular surface bumps
    blobs = [
        (-0.82, 0.62, 0.34, 1.05), (-0.42, 0.80, 0.30, 0.95), (-0.02, 0.72, 0.28, 0.85),
        (0.36, 0.82, 0.32, 1.02), (0.76, 0.56, 0.34, 1.08), (0.86, 0.12, 0.30, 0.92),
        (0.76, -0.42, 0.32, 1.02), (0.48, -0.78, 0.30, 0.95), (0.04, -0.84, 0.28, 0.88),
        (-0.42, -0.74, 0.32, 1.05), (-0.78, -0.44, 0.34, 1.12), (-0.86, 0.08, 0.30, 0.96),
        (-0.56, 0.28, 0.22, 0.68), (0.52, 0.26, 0.24, 0.74), (-0.18, -0.46, 0.22, 0.62),
        (0.24, -0.42, 0.22, 0.64), (-0.28, 0.44, 0.20, 0.55), (0.28, 0.46, 0.21, 0.58),
    ]
    z = np.zeros_like(xx)
    for bx, by, br, ba in blobs:
        z += ba * np.exp(-((xx - bx) ** 2 + (yy - by) ** 2) / (2 * br * br))
    # Carve central pocket
    z -= 1.08 * np.exp(-((xx + 0.02) ** 2 / 0.20 + (yy - 0.02) ** 2 / 0.11))
    # Crisp sculptural ripples
    z += 0.14 * np.sin(7.4 * xx + 1.8 * yy) * np.cos(6.2 * yy - 1.1 * xx)

    # Normals (steeper for crisp molecular surface relief)
    gy, gx = np.gradient(z, y, x)
    nx, ny, nz = -gx * 1.15, -gy * 1.15, np.ones_like(z)
    nlen = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx /= nlen
    ny /= nlen
    nz /= nlen

    # Surface potential color field (red pocket left/bottom, blue outer/top, neutral gray center)
    pot = (
        0.95 * np.exp(-((xx + 0.55) ** 2 + (yy + 0.42) ** 2) / 0.28)
        + 0.75 * np.exp(-((xx + 0.48) ** 2 + (yy - 0.12) ** 2) / 0.18)
        + 0.70 * np.exp(-((xx - 0.38) ** 2 + (yy + 0.32) ** 2) / 0.16)
        - 0.90 * np.exp(-((xx - 0.55) ** 2 + (yy - 0.52) ** 2) / 0.34)
        - 0.85 * np.exp(-((xx + 0.12) ** 2 + (yy - 0.68) ** 2) / 0.32)
        - 0.78 * np.exp(-((xx - 0.05) ** 2 + (yy + 0.78) ** 2) / 0.26)
        - 0.65 * np.exp(-((xx - 0.82) ** 2 + (yy + 0.18) ** 2) / 0.28)
    )
    pot = np.clip((pot + 0.9) / 1.8, 0.0, 1.0)

    if colors["cmap_name"]:
        cm = plt.get_cmap(colors["cmap_name"])
        base_rgb = cm(pot)[:, :, :3]
    elif colors["recolor"]:
        c_lo = _hex_to_rgb(colors["blue"])
        c_hi = _hex_to_rgb(colors["red"])
        c_mid = _hex_to_rgb("#C9CACD")
        base_rgb = np.zeros((h, w, 3))
        m1 = pot < 0.5
        t1 = (pot / 0.5)[:, :, None]
        t2 = ((pot - 0.5) / 0.5)[:, :, None]
        base_rgb = np.where(
            m1[:, :, None],
            c_lo[None, None, :] * (1 - t1) + c_mid[None, None, :] * t1,
            c_mid[None, None, :] * (1 - t2) + c_hi[None, None, :] * t2,
        )
    else:
        c_lo = _hex_to_rgb("#3F78B8")
        c_mid = _hex_to_rgb("#CFD1D4")
        c_hi = _hex_to_rgb("#BC2E28")
        t1 = np.clip(pot / 0.5, 0, 1)[:, :, None]
        t2 = np.clip((pot - 0.5) / 0.5, 0, 1)[:, :, None]
        base_rgb = np.where(
            (pot < 0.5)[:, :, None],
            c_lo[None, None, :] * (1 - t1) + c_mid[None, None, :] * t1,
            c_mid[None, None, :] * (1 - t2) + c_hi[None, None, :] * t2,
        )

    # Vivid glossy Phong shading with deep cavity ambient occlusion
    ao = np.clip(0.24 + 0.86 * (z - z.min()) / (z.max() - z.min() + 1e-6), 0.14, 1.0)
    light1 = np.array([-0.38, 0.52, 0.76])
    light1 /= np.linalg.norm(light1)
    half1 = light1 + np.array([0.0, 0.0, 1.0])
    half1 /= np.linalg.norm(half1)
    ndotl = np.clip(nx * light1[0] + ny * light1[1] + nz * light1[2], 0.0, 1.0)
    ndoth = np.clip(nx * half1[0] + ny * half1[1] + nz * half1[2], 0.0, 1.0)

    rgb = base_rgb * (0.34 + 0.88 * ndotl[:, :, None]) * ao[:, :, None]
    rgb += 0.44 * (ndoth[:, :, None] ** 18)
    return np.clip(rgb, 0.0, 1.0)


def _draw_core_scaffold(ax, cx=0.0, cy=0.0, sx=1.0, sy=1.0, lw=2.2, with_arms=False, arm_color="#9CBAD9", yellow="#F5D826"):
    """Draw a clean 3D-styled planar 4-ring scaffold ligand (purely geometric)."""
    # Horizontal main planar frame + inner rungs
    pts_outer = [
        (-0.56, -0.05), (-0.30, -0.14), (0.30, -0.14), (0.56, -0.05),
        (0.46, 0.10), (0.24, 0.15), (-0.24, 0.15), (-0.46, 0.10), (-0.56, -0.05),
    ]
    xs = [cx + px * sx for px, py in pts_outer]
    ys = [cy + py * sy for px, py in pts_outer]
    ax.plot(xs, ys, color="#2D2B14", lw=lw + 1.1, solid_capstyle="round", solid_joinstyle="round", zorder=6)
    ax.plot(xs, ys, color=yellow, lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=7)

    # Cross bars / inner ring spokes
    bars = [
        ((-0.26, -0.09), (0.26, -0.09)),
        ((-0.20, 0.09), (0.20, 0.09)),
        ((-0.18, -0.09), (-0.12, 0.09)),
        ((0.18, -0.09), (0.12, 0.09)),
        ((0.0, -0.09), (0.0, 0.09)),
    ]
    for (x0, y0), (x1, y1) in bars:
        ax.plot([cx + x0 * sx, cx + x1 * sx], [cy + y0 * sy, cy + y1 * sy],
                color="#2D2B14", lw=lw * 0.72 + 0.9, solid_capstyle="round", zorder=6)
        ax.plot([cx + x0 * sx, cx + x1 * sx], [cy + y0 * sy, cy + y1 * sy],
                color=yellow, lw=lw * 0.72, solid_capstyle="round", zorder=7)

    # Foreground pendant legs with tiny red spheres
    legs = [
        ((-0.19, -0.13), (-0.28, -0.34), (-0.16, -0.42)),
        ((0.19, -0.13), (0.31, -0.30), (0.42, -0.36)),
    ]
    for p0, p1, p2 in legs:
        lx = [cx + p0[0] * sx, cx + p1[0] * sx, cx + p2[0] * sx]
        ly = [cy + p0[1] * sy, cy + p1[1] * sy, cy + p2[1] * sy]
        ax.plot(lx, ly, color="#2D2B14", lw=lw * 0.65 + 0.8, solid_capstyle="round", zorder=6)
        ax.plot(lx, ly, color=yellow, lw=lw * 0.65, solid_capstyle="round", zorder=7)
        for ox, oy in [p2, (p1[0] - 0.04, p1[1] - 0.07)]:
            ax.scatter([cx + ox * sx], [cy + oy * sy], s=26 * sx, color="#DF2F26",
                       edgecolor="#4A1412", linewidth=0.55, zorder=9)

    if with_arms:
        # Upper flanking ring arm
        u_arm = [(-0.08, 0.25), (-0.12, 0.44), (0.04, 0.60), (0.24, 0.56), (0.26, 0.36), (0.08, 0.26), (-0.08, 0.25)]
        ux = [cx + p[0] * sx for p in u_arm]
        uy = [cy + p[1] * sy for p in u_arm]
        ax.plot(ux, uy, color="#2D3944", lw=lw * 0.82 + 0.9, solid_capstyle="round", solid_joinstyle="round", zorder=6)
        ax.plot(ux, uy, color=arm_color, lw=lw * 0.82, solid_capstyle="round", solid_joinstyle="round", zorder=7)
        # Stem extending up-right
        ax.plot([cx + 0.24 * sx, cx + 0.36 * sx], [cy + 0.56 * sy, cy + 0.72 * sy],
                color="#2D3944", lw=lw * 0.72 + 0.9, solid_capstyle="round", zorder=6)
        ax.plot([cx + 0.24 * sx, cx + 0.36 * sx], [cy + 0.56 * sy, cy + 0.72 * sy],
                color=arm_color, lw=lw * 0.72, solid_capstyle="round", zorder=7)
        # Lower flanking ring arm
        l_arm = [(-0.06, -0.22), (-0.18, -0.38), (-0.12, -0.58), (0.08, -0.60), (0.16, -0.40), (0.04, -0.24), (-0.06, -0.22)]
        lx = [cx + p[0] * sx for p in l_arm]
        ly = [cy + p[1] * sy for p in l_arm]
        ax.plot(lx, ly, color="#2D3944", lw=lw * 0.82 + 0.9, solid_capstyle="round", solid_joinstyle="round", zorder=6)
        ax.plot(lx, ly, color=arm_color, lw=lw * 0.82, solid_capstyle="round", solid_joinstyle="round", zorder=7)
        # Connecting faint dashed coordination line
        ax.plot([cx, cx - 0.02 * sx], [cy - 0.22 * sy, cy + 0.25 * sy],
                color="#B66BC8", lw=1.0, ls="--", zorder=8)


def _render_cluster_blob(colors, seed=1, res=170):
    """Render a compact vivid 3D multi-colored cluster blob using z-buffered shaded spheres."""
    rng = np.random.default_rng(seed)
    if colors["recolor"]:
        pal_rgbs = [
            _hex_to_rgb(colors["gray"]),
            _hex_to_rgb(colors["red"]),
            _hex_to_rgb(colors["blue"]),
            _hex_to_rgb(colors["yellow"]),
        ]
    else:
        pal_rgbs = [
            _hex_to_rgb("#686A6E"),
            _hex_to_rgb("#EE3E38"),
            _hex_to_rgb("#2C7CE0"),
            _hex_to_rgb("#F7DA28"),
        ]
    probs = [0.30, 0.25, 0.27, 0.18]

    # Generate dense bumpy irregular cluster of smaller spheres
    n_spheres = 165
    centers = []
    for _ in range(n_spheres):
        v = rng.normal(size=3)
        v /= np.linalg.norm(v) + 1e-6
        r = rng.uniform(0.14, 0.68)
        p = v * r * np.array([rng.uniform(0.82, 1.18), rng.uniform(0.85, 1.22), 0.92])
        rad = rng.uniform(0.11, 0.175)
        ci = rng.choice(4, p=probs)
        centers.append((p[0], p[1], p[2], rad, pal_rgbs[ci]))

    # Group into small vivid domain patches like the reference molecular clusters
    patch_centers = [
        (rng.normal(scale=0.38, size=3), pal_rgbs[i % 4]) for i in range(26)
    ]
    final_spheres = []
    for x, y, z, rad, _ in centers:
        p = np.array([x, y, z])
        dists = [np.linalg.norm(p - pc) for pc, _ in patch_centers]
        col = patch_centers[int(np.argmin(dists))][1]
        final_spheres.append((x, y, z, rad, col))

    img = np.ones((res, res, 4), dtype=float)
    img[:, :, 3] = 0.0
    zbuf = np.full((res, res), -1e9, dtype=float)
    light = np.array([-0.38, 0.56, 0.74])
    light /= np.linalg.norm(light)
    half = light + np.array([0.0, 0.0, 1.0])
    half /= np.linalg.norm(half)
    extent = 0.98

    for cx, cy, cz, rad, col in final_spheres:
        px = (cx + extent) / (2 * extent) * (res - 1)
        py = (extent - cy) / (2 * extent) * (res - 1)
        pr = rad / (2 * extent) * (res - 1)
        x0 = max(0, int(np.floor(px - pr - 1)))
        x1 = min(res - 1, int(np.ceil(px + pr + 1)))
        y0 = max(0, int(np.floor(py - pr - 1)))
        y1 = min(res - 1, int(np.ceil(py + pr + 1)))
        if x1 < x0 or y1 < y0:
            continue
        yy, xx = np.mgrid[y0 : y1 + 1, x0 : x1 + 1]
        dx = (xx - px) / pr
        dy = (py - yy) / pr
        r2 = dx * dx + dy * dy
        mask = r2 <= 1.0
        if not np.any(mask):
            continue
        dz = np.sqrt(np.clip(1.0 - r2, 0.0, 1.0))
        z = cz + rad * dz
        sub_z = zbuf[y0 : y1 + 1, x0 : x1 + 1]
        vis = mask & (z > sub_z)
        if not np.any(vis):
            continue
        sub_z[vis] = z[vis]
        ndotl = np.clip(dx * light[0] + dy * light[1] + dz * light[2], 0.0, 1.0)
        ndoth = np.clip(dx * half[0] + dy * half[1] + dz * half[2], 0.0, 1.0)
        ao = np.clip(0.68 + 0.32 * (cz + 0.65) / 1.3, 0.56, 1.0)
        rgb = col[None, None, :] * (0.48 + 0.64 * ndotl[:, :, None]) * ao + 0.16 * (ndoth[:, :, None] ** 14)
        sub_img = img[y0 : y1 + 1, x0 : x1 + 1]
        sub_img[vis, :3] = np.clip(rgb[vis], 0.0, 1.0)
        sub_img[vis, 3] = 1.0
    return img


def _build_bead_sequence(n_len, box_starts, box_len, rng, key_rate=0.05, red_prob=0.14, blue_prob=0.22):
    """Build a realistic sequence row of states with 5-bead framed windows."""
    # States: 0=gray, 1=red, 2=blue, 3=yellow
    seq = rng.choice([0, 1, 2], size=n_len, p=[1.0 - red_prob - blue_prob, red_prob, blue_prob])
    # Inside each framed window place 1-2 yellow key beads flanked by gray/red/blue
    for bs in box_starts:
        if bs + box_len <= n_len:
            seg = rng.choice([0, 1, 2], size=box_len, p=[0.62, 0.20, 0.18])
            if rng.random() < 0.72:
                kpos = rng.choice([1, 2, 3])
                seg[kpos] = 3
            else:
                seg[rng.choice([0, 1])] = 3
                seg[rng.choice([3, 4])] = 3
            seq[bs : bs + box_len] = seg
    # Occasional yellow outside boxes
    for i in range(n_len):
        if not any(bs <= i < bs + box_len for bs in box_starts):
            if rng.random() < key_rate * 0.45:
                seq[i] = 3
    return seq


def _draw_sequence_group(fig, y_top, label, rows_spec, colors, seed=10):
    """Draw a horizontal multi-row bead sequence panel with framed 5-bead windows."""
    rng = np.random.default_rng(seed)
    c_map = {
        0: colors["gray"],
        1: colors["red"],
        2: colors["blue"],
        3: colors["yellow"],
    }
    ax = fig.add_axes([0.006, y_top - 0.105, 0.988, 0.108])
    ax.set_xlim(-0.5, 117.5)
    ax.set_ylim(-0.6, 3.15)
    ax.axis("off")

    ax.text(0.0, 2.75, label, fontsize=10.5, fontweight="bold", va="bottom", ha="left", color="#1A1A1A")
    row_ys = [2.25, 1.25, 0.25]
    for ry, (n_len, box_starts, red_p, blue_p) in zip(row_ys, rows_spec):
        seq = _build_bead_sequence(n_len, box_starts, 5, rng, key_rate=0.055, red_prob=red_p, blue_prob=blue_p)
        xs = np.arange(n_len)
        ys = np.full(n_len, ry)
        cs = [c_map[s] for s in seq]
        ax.scatter(xs, ys, s=33, c=cs, edgecolors="none", zorder=3)
        for bs in box_starts:
            rect = Rectangle(
                (bs - 0.52, ry - 0.34),
                5.04,
                0.68,
                linewidth=0.88,
                edgecolor="#262626",
                facecolor="none",
                zorder=4,
            )
            ax.add_patch(rect)
    return ax


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    colors = _get_colors()
    rng = np.random.default_rng(2026)

    fig = plt.figure(figsize=(10.25, 10.0), facecolor="#FFFFFF")

    # Invisible edge anchor so tight bbox keeps exact AR close to 1.025
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    bg_ax.set_xlim(0, 1)
    bg_ax.set_ylim(0, 1)
    bg_ax.axis("off")

    # Panel labels (bold lowercase Nature style)
    fig.text(0.006, 0.985, "a", fontsize=14.5, fontweight="bold", va="top", ha="left")
    fig.text(0.006, 0.766, "b", fontsize=14.5, fontweight="bold", va="top", ha="left")
    fig.text(0.006, 0.526, "c", fontsize=14.5, fontweight="bold", va="top", ha="left")
    fig.text(0.006, 0.222, "d", fontsize=14.5, fontweight="bold", va="top", ha="left")

    # =========================================================================
    # PANEL A: 3D Ribbon + Cavity Surface + Core Unit + Two Bar Charts
    # =========================================================================
    ax_rib_a = fig.add_axes([0.015, 0.802, 0.195, 0.170])
    rib_a_img = _render_ribbon_image(colors["ribbon_blue"], "#F5D826", seed=17, res=300, show_core=True)
    ax_rib_a.imshow(rib_a_img, interpolation="bilinear")
    ax_rib_a.axis("off")
    # Small dashed callout box on the ribbon core
    core_rect = Rectangle((105, 128), 80, 56, lw=0.9, ls="--", edgecolor="#1A1A1A", facecolor="none")
    ax_rib_a.add_patch(core_rect)

    # Middle zoomed cavity box
    cav_pos = [0.238, 0.822, 0.165, 0.125]
    ax_cav = fig.add_axes(cav_pos)
    cav_img = _render_cavity_surface(colors, w=260, h=200)
    ax_cav.imshow(cav_img, extent=[-1, 1, -1, 1], aspect="auto", interpolation="bilinear")
    _draw_core_scaffold(ax_cav, cx=0.0, cy=-0.02, sx=1.18, sy=1.10, lw=2.6, with_arms=False, yellow="#F6DA26")
    ax_cav.set_xlim(-1, 1)
    ax_cav.set_ylim(-1, 1)
    ax_cav.set_xticks([])
    ax_cav.set_yticks([])
    for sp in ax_cav.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(1.55)
        sp.set_edgecolor("#141414")
    fig.text(cav_pos[0] + cav_pos[2] / 2, cav_pos[1] + cav_pos[3] + 0.013, "局域环境",
             fontsize=11.0, ha="center", va="bottom", color="#1A1A1A")

    # Right zoomed key unit box
    key_pos = [0.438, 0.831, 0.106, 0.105]
    ax_key = fig.add_axes(key_pos)
    ax_key.set_facecolor("#FFFFFF")
    _draw_core_scaffold(ax_key, cx=0.0, cy=0.0, sx=1.12, sy=1.12, lw=2.1, with_arms=True,
                        arm_color="#94B5D7", yellow="#F5D826")
    ax_key.set_xlim(-0.92, 0.92)
    ax_key.set_ylim(-0.92, 0.92)
    ax_key.set_xticks([])
    ax_key.set_yticks([])
    for sp in ax_key.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(1.55)
        sp.set_edgecolor("#141414")
    fig.text(key_pos[0] + key_pos[2] / 2, key_pos[1] + key_pos[3] + 0.013, "关键节点",
             fontsize=11.0, ha="center", va="bottom", color="#1A1A1A")

    # Dashed callout connector lines in Panel a
    for (x0, y0), (x1, y1) in [
        ((0.145, 0.903), (cav_pos[0], cav_pos[1] + cav_pos[3])),
        ((0.145, 0.867), (cav_pos[0], cav_pos[1])),
        ((cav_pos[0] + cav_pos[2], cav_pos[1] + cav_pos[3]), (key_pos[0], key_pos[1] + key_pos[3])),
        ((cav_pos[0] + cav_pos[2], cav_pos[1]), (key_pos[0], key_pos[1])),
    ]:
        bg_ax.plot([x0, x1], [y0, y1], color="#1A1A1A", lw=1.25, ls="--", zorder=2)

    # Scale bars under cavity & key boxes
    for cx_s, half_w in [(cav_pos[0] + cav_pos[2] / 2, 0.028), (key_pos[0] + key_pos[2] / 2, 0.015)]:
        sy_bar = 0.788
        bg_ax.plot([cx_s - half_w, cx_s + half_w], [sy_bar, sy_bar], color="#1A1A1A", lw=1.35)
        bg_ax.plot([cx_s - half_w, cx_s - half_w], [sy_bar - 0.005, sy_bar + 0.005], color="#1A1A1A", lw=1.35)
        bg_ax.plot([cx_s + half_w, cx_s + half_w], [sy_bar - 0.005, sy_bar + 0.005], color="#1A1A1A", lw=1.35)

    # Bar chart 1: Key nodes
    ax_bar1 = fig.add_axes([0.608, 0.803, 0.066, 0.156])
    k_labels = ["A", "B", "C", "D"]
    k_vals = [0.688, 0.180, 0.105, 0.056]
    k_cols = [colors["blue"], colors["gray"], colors["red"], colors["gray"]]
    ax_bar1.bar(np.arange(4), k_vals, width=0.72, color=k_cols, edgecolor="none")
    ax_bar1.set_xticks(np.arange(4))
    ax_bar1.set_xticklabels(k_labels, fontsize=9.5)
    ax_bar1.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax_bar1.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8"], fontsize=9.5)
    ax_bar1.set_ylim(0, 0.80)
    ax_bar1.set_ylabel("频次", fontsize=10.5, labelpad=6)
    ax_bar1.set_title("关键\n节点", fontsize=10.5, pad=6, linespacing=1.15)
    ax_bar1.spines["top"].set_visible(False)
    ax_bar1.spines["right"].set_visible(False)
    ax_bar1.spines["left"].set_linewidth(0.8)
    ax_bar1.spines["bottom"].set_linewidth(0.8)
    ax_bar1.tick_params(axis="both", length=3, width=0.8)

    # Bar chart 2: Environment nodes (20 bars)
    ax_bar2 = fig.add_axes([0.738, 0.803, 0.236, 0.156])
    m_labels = list("ABCDEFGHIJKLMNOPQRST")
    m_vals = [
        0.078, 0.024, 0.014, 0.118, 0.062,  # 5 red
        0.024, 0.032, 0.070, 0.054, 0.051, 0.062,  # 6 gray
        0.049, 0.054, 0.049, 0.045, 0.029, 0.034, 0.041,  # 7 blue
        0.044, 0.044,  # 2 yellow
    ]
    m_cols = (
        [colors["red"]] * 5
        + [colors["gray"]] * 6
        + [colors["blue"]] * 7
        + [colors["yellow"]] * 2
    )
    ax_bar2.bar(np.arange(20), m_vals, width=0.80, color=m_cols, edgecolor="none")
    ax_bar2.set_xticks(np.arange(20))
    ax_bar2.set_xticklabels(m_labels, fontsize=8.3)
    ax_bar2.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8])
    ax_bar2.set_yticklabels(["0", "0.2", "0.4", "0.6", "0.8"], fontsize=9.5)
    ax_bar2.set_ylim(0, 0.80)
    ax_bar2.set_xlim(-0.7, 19.7)
    ax_bar2.set_title("环境\n节点", fontsize=10.5, pad=6, linespacing=1.15)
    ax_bar2.spines["top"].set_visible(False)
    ax_bar2.spines["right"].set_visible(False)
    ax_bar2.spines["left"].set_linewidth(0.8)
    ax_bar2.spines["bottom"].set_linewidth(0.8)
    ax_bar2.tick_params(axis="both", length=3, width=0.8)
    ax_bar2.tick_params(axis="x", pad=2)

    # Inline color dot legends inside bar chart 2
    ax_bar2.scatter([3.7, 5.7], [0.62, 0.62], s=140, c=[colors["red"], colors["gray"]], zorder=5)
    ax_bar2.text(4.7, 0.47, "致密相", fontsize=9.2, ha="center", va="center", color="#1A1A1A")
    ax_bar2.scatter([13.2, 15.2], [0.62, 0.62], s=140, c=[colors["blue"], colors["yellow"]], zorder=5)
    ax_bar2.text(14.2, 0.47, "舒展相", fontsize=9.2, ha="center", va="center", color="#1A1A1A")

    # =========================================================================
    # PANEL B: Structure-Based Design vs Segmental Attribute Design
    # =========================================================================
    fig.text(0.215, 0.742, "构型驱动设计", fontsize=11.0, ha="center", va="bottom", color="#1A1A1A")
    fig.text(0.680, 0.742, "分段属性分布设计", fontsize=11.0, ha="center", va="bottom", color="#1A1A1A")

    # Silver ribbon coil on left
    ax_rib_b = fig.add_axes([0.008, 0.558, 0.165, 0.160])
    rib_b_img = _render_ribbon_image(colors["ribbon_gray"], "#E5C636", seed=29, res=300, show_core=True)
    ax_rib_b.imshow(rib_b_img, interpolation="bilinear")
    ax_rib_b.axis("off")
    rect_b = Rectangle((98, 128), 66, 56, lw=1.1, edgecolor="#1A1A1A", facecolor="none")
    ax_rib_b.add_patch(rect_b)

    # Zoomed backbone schematic box
    sch_pos = [0.158, 0.568, 0.254, 0.148]
    ax_sch = fig.add_axes(sch_pos)
    ax_sch.set_facecolor("#FFFFFF")
    ax_sch.set_xlim(0.0, 10.0)
    ax_sch.set_ylim(-0.22, 5.50)
    ax_sch.set_xticks([])
    ax_sch.set_yticks([])
    for sp in ax_sch.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(1.55)
        sp.set_edgecolor("#141414")

    # Solid connector lines from silver ribbon square to schematic box
    bg_ax.plot([0.095, sch_pos[0]], [0.652, sch_pos[1] + sch_pos[3]], color="#1A1A1A", lw=1.35)
    bg_ax.plot([0.095, sch_pos[0]], [0.618, sch_pos[1]], color="#1A1A1A", lw=1.35)

    # Skeletal zig-zag repeating unit topology (domain-desensitized labels)
    x_nodes = [0.6, 1.3, 2.0, 2.7, 3.4, 4.1, 4.8, 5.5, 6.2, 6.9, 7.6, 8.3, 9.0, 9.5]
    y_nodes = [2.62, 3.12, 2.62, 3.12, 2.62, 3.12, 2.62, 3.12, 2.62, 3.12, 2.62, 3.12, 2.62, 3.12]
    ax_sch.plot(x_nodes, y_nodes, color="#141414", lw=1.55, zorder=2)
    # Terminal vertical cuts
    ax_sch.plot([0.55, 0.65], [1.90, 3.35], color="#141414", lw=1.55)
    ax_sch.plot([9.45, 9.55], [1.90, 3.35], color="#141414", lw=1.55)
    # Upper double bars
    for xd in [2.7, 5.5, 8.3]:
        ax_sch.plot([xd - 0.08, xd - 0.08], [3.12, 3.84], color="#141414", lw=1.3)
        ax_sch.plot([xd + 0.08, xd + 0.08], [3.12, 3.84], color="#141414", lw=1.3)
        ax_sch.text(xd, 3.96, "G", fontsize=8.5, ha="center", va="bottom", color="#1A1A1A")
    # Lower double bars
    for xd in [1.3, 4.1, 6.9]:
        ax_sch.plot([xd - 0.08, xd - 0.08], [2.42, 3.12], color="#141414", lw=1.3)
        ax_sch.plot([xd + 0.08, xd + 0.08], [2.42, 3.12], color="#141414", lw=1.3)
        ax_sch.text(xd, 2.30, "G", fontsize=8.5, ha="center", va="top", color="#1A1A1A")
    # Link labels on backbone vertices
    for xd in [2.0, 4.8, 7.6]:
        ax_sch.text(xd, 2.38, "J", fontsize=8.0, ha="center", va="top", color="#1A1A1A")
    for xd in [3.4, 6.2]:
        ax_sch.text(xd, 3.34, "J", fontsize=8.0, ha="center", va="bottom", color="#1A1A1A")

    # Left forked pendant (black)
    poly_w = Polygon([[1.92, 2.62], [2.08, 2.62], [2.0, 3.68]], closed=True, facecolor="#141414", edgecolor="#141414")
    ax_sch.add_patch(poly_w)
    ax_sch.plot([2.0, 1.5], [3.68, 4.22], color="#141414", lw=1.5)
    ax_sch.plot([2.0, 2.5], [3.68, 4.22], color="#141414", lw=1.5)

    # Middle-left gold pendant (pointing down, generous gap above S2)
    gold_c = colors["yellow"] if not colors["recolor"] else colors["red"]
    ax_sch.plot([4.8, 4.8], [2.62, 2.02], color=gold_c, lw=1.55)
    ax_sch.plot([4.8, 4.25, 4.25], [2.02, 1.66, 1.24], color=gold_c, lw=1.55)
    ax_sch.plot([4.8, 5.26], [2.02, 1.66], color=gold_c, lw=1.45)
    ax_sch.plot([4.86, 5.32], [2.08, 1.72], color=gold_c, lw=1.45)
    ax_sch.text(4.25, 0.96, "$Q_1$", fontsize=8.8, ha="center", va="center", color="#B89B14")
    ax_sch.text(5.54, 1.56, "K", fontsize=8.0, ha="center", va="center", color="#B89B14")

    # Middle-right gold pendant (pointing up, double-bond branch angled right to clear G)
    ax_sch.plot([6.2, 6.2], [3.12, 3.74], color=gold_c, lw=1.55)
    ax_sch.plot([6.2, 6.78, 6.78], [3.74, 4.10, 4.62], color=gold_c, lw=1.55)
    ax_sch.plot([6.2, 6.72], [3.74, 3.52], color=gold_c, lw=1.45)
    ax_sch.plot([6.24, 6.76], [3.81, 3.59], color=gold_c, lw=1.45)
    ax_sch.text(6.78, 4.92, "$Q_1$", fontsize=8.8, ha="center", va="center", color="#B89B14")
    ax_sch.text(7.02, 3.46, "K", fontsize=8.0, ha="center", va="center", color="#B89B14")

    # Right pendant (black fork with terminal label)
    ax_sch.plot([8.3, 8.3], [3.12, 1.94], color="#141414", lw=1.5)
    ax_sch.plot([8.3, 8.85], [1.94, 1.52], color="#141414", lw=1.5)
    ax_sch.plot([8.3, 7.82], [1.94, 1.52], color="#141414", lw=1.5)
    ax_sch.text(9.05, 1.38, "$Q_2$", fontsize=8.5, ha="center", va="center", color="#1A1A1A")

    # Bottom sequence token labels (neutral, generous clearance below $Q_1$)
    for tx, tl, tc in [(1.8, "S1", "#1A1A1A"), (4.0, "S2", "#C4A014"), (6.1, "S2", "#C4A014"), (8.0, "S3", "#1A1A1A")]:
        ax_sch.text(tx, 0.22, tl, fontsize=10.0, fontweight="bold", ha="center", va="center", color=tc)

    # Four 3D multi-color cluster blobs (2x2 grid)
    blob_specs = [
        ([0.452, 0.642, 0.088, 0.086], 101),
        ([0.548, 0.642, 0.086, 0.084], 202),
        ([0.455, 0.550, 0.088, 0.086], 303),
        ([0.548, 0.550, 0.086, 0.084], 404),
    ]
    for pos, sd in blob_specs:
        ax_b = fig.add_axes(pos)
        ax_b.imshow(_render_cluster_blob(colors, seed=sd, res=140), interpolation="bilinear")
        ax_b.axis("off")

    # Right bordered schematic box (branch units + simulated flanking sequences)
    rbox_pos = [0.648, 0.562, 0.335, 0.160]
    ax_rb = fig.add_axes(rbox_pos)
    ax_rb.set_facecolor("#FFFFFF")
    ax_rb.set_xlim(0.0, 10.0)
    ax_rb.set_ylim(0.0, 5.2)
    ax_rb.set_xticks([])
    ax_rb.set_yticks([])
    for sp in ax_rb.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(1.55)
        sp.set_edgecolor("#141414")

    # Dashed callout lines from blob cluster area to right box
    bg_ax.plot([0.625, rbox_pos[0]], [0.715, rbox_pos[1] + rbox_pos[3]], color="#1A1A1A", lw=1.25, ls="--")
    bg_ax.plot([0.625, rbox_pos[0]], [0.578, rbox_pos[1]], color="#1A1A1A", lw=1.25, ls="--")

    # Repeating backbone schematic on top-left inside rbox
    ax_rb.plot([0.35, 2.52], [4.55, 4.55], color="#141414", lw=1.5)
    for bx in [0.95, 1.85]:
        ax_rb.plot([bx, bx], [4.55, 4.92], color="#141414", lw=1.4)
        ax_rb.plot([bx, bx], [4.55, 3.85], color="#141414", lw=1.4)
    # Repeat brackets
    ax_rb.plot([0.62, 0.50, 0.50, 0.62], [4.88, 4.88, 4.18, 4.18], color="#141414", lw=1.1)
    ax_rb.plot([2.20, 2.32, 2.32, 2.20], [4.88, 4.88, 4.18, 4.18], color="#141414", lw=1.1)
    ax_rb.text(0.95, 3.68, "R", fontsize=9.0, ha="center", va="top", color="#1A1A1A")
    # Main gold pendant branch
    p_gold = colors["yellow"] if not colors["recolor"] else colors["red"]
    ax_rb.plot([1.85, 1.85, 2.40, 2.40], [4.15, 3.55, 3.25, 2.55], color=p_gold, lw=1.5)
    ax_rb.plot([1.85, 1.48], [3.85, 3.62], color=p_gold, lw=1.35)
    ax_rb.plot([1.91, 1.54], [3.91, 3.68], color=p_gold, lw=1.35)
    ax_rb.text(2.40, 2.32, "$Q_0$", fontsize=8.8, ha="center", va="center", color="#C4A018")

    # Right side: R = three colored branch motifs
    ax_rb.text(3.26, 4.55, "R =", fontsize=10.5, ha="center", va="center", color="#1A1A1A")
    # Branch 1 (gray)
    ax_rb.plot([3.9, 4.55], [4.62, 4.62], color="#141414", lw=3.0)
    ax_rb.plot([4.22, 4.22], [4.62, 3.92], color=colors["gray"], lw=1.45)
    ax_rb.plot([4.22, 4.62], [3.92, 3.62], color=colors["gray"], lw=1.45)
    ax_rb.plot([4.16, 3.85], [3.95, 3.72], color=colors["gray"], lw=1.35)
    ax_rb.text(5.05, 4.52, "或", fontsize=9.5, ha="center", va="center", color="#1A1A1A")

    # Branch 2 (blue zig-zag repeat)
    ax_rb.plot([5.55, 6.20], [4.62, 4.62], color="#141414", lw=3.0)
    ax_rb.plot([5.88, 5.88], [4.62, 3.95], color=colors["blue"], lw=1.45)
    ax_rb.plot([5.88, 6.30, 5.95, 6.42, 6.80], [3.95, 3.65, 3.25, 2.95, 2.60], color=colors["blue"], lw=1.45)
    ax_rb.plot([6.25, 6.55], [3.42, 3.12], color=colors["blue"], lw=1.0, ls=":")
    ax_rb.text(6.92, 2.66, "n", fontsize=9.0, ha="center", va="center", color=colors["blue"])
    ax_rb.text(7.25, 4.52, "或", fontsize=9.5, ha="center", va="center", color="#1A1A1A")

    # Branch 3 (orange/red forked)
    ax_rb.plot([7.78, 8.43], [4.62, 4.62], color="#141414", lw=3.0)
    ax_rb.plot([8.10, 8.10], [4.62, 3.92], color=colors["orange"], lw=1.45)
    ax_rb.plot([8.10, 8.58, 8.58, 9.15, 9.35], [3.92, 3.62, 3.12, 2.82, 2.42], color=colors["orange"], lw=1.45)
    ax_rb.plot([8.58, 8.15, 8.15], [3.12, 2.80, 2.40], color=colors["orange"], lw=1.45)

    # Lower half: simulated flanking sequences
    ax_rb.text(5.15, 1.88, "仿真邻接序列", fontsize=10.5, ha="center", va="center", color="#1A1A1A")
    flank_rows = [
        (1.32, [colors["red"], colors["yellow"], colors["gray"], colors["gray"]]),
        (0.84, [colors["blue"], colors["yellow"], colors["yellow"], colors["gray"]]),
        (0.36, [colors["gray"], colors["yellow"], colors["gray"], colors["red"]]),
    ]
    for fy, dot_cols in flank_rows:
        ax_rb.plot([2.55, 3.95], [fy, fy], color="#262626", lw=1.5, ls=(0, (1.2, 1.8)))
        ax_rb.plot([6.25, 7.65], [fy, fy], color="#262626", lw=1.5, ls=(0, (1.2, 1.8)))
        ax_rb.scatter([4.35, 4.88, 5.41, 5.94], [fy] * 4, s=110, c=dot_cols, edgecolors="none", zorder=4)

    # =========================================================================
    # PANEL C: Bead Sequence Comparison (SYS-P1 vs SYS-S1)
    # =========================================================================
    # Legend row at top of Panel c
    leg_items = [
        (0.088, colors["gray"], "致密态"),
        (0.285, colors["red"], "强致密态"),
        (0.515, colors["blue"], "舒展态"),
        (0.708, colors["yellow"], "关键单元"),
    ]
    for lx, lc, lt in leg_items:
        bg_ax.scatter([lx], [0.506], s=185, c=lc, edgecolors="none", zorder=4)
        bg_ax.text(lx + 0.017, 0.506, lt, fontsize=11.0, va="center", ha="left", color="#1A1A1A")

    p1_rows = [
        (112, [18, 35, 46, 61, 72, 92], 0.14, 0.24),
        (104, [11, 27, 45, 54, 70, 79], 0.15, 0.23),
        (95, [21, 36, 48, 60, 71, 76], 0.14, 0.24),
    ]
    _draw_sequence_group(fig, 0.482, "SYS-P1", p1_rows, colors, seed=31)

    # Centered downward gray arrow
    arr = FancyArrowPatch(
        (0.488, 0.376), (0.488, 0.340),
        mutation_scale=13, lw=1.6, color="#808184",
        arrowstyle="-|>", transform=fig.transFigure,
    )
    fig.patches.append(arr)

    s1_rows = [
        (76, [0, 21, 26, 36, 44, 57], 0.15, 0.21),
        (108, [10, 16, 26, 32, 42, 54, 63, 73, 88], 0.16, 0.22),
        (105, [0, 15, 22, 31, 41, 52, 62, 77, 82], 0.16, 0.21),
    ]
    _draw_sequence_group(fig, 0.342, "SYS-S1", s1_rows, colors, seed=42)

    # =========================================================================
    # PANEL D: Balance Index Line Plot + Two PCA Scatter Plots
    # =========================================================================
    # Left: Line plot (HLB -> 平衡指数)
    ax_hlb = fig.add_axes([0.058, 0.048, 0.278, 0.158])
    pos = np.arange(91)
    # Construct smooth-yet-jagged curves closely matching reference shape
    base_p1 = np.interp(
        pos,
        [0, 2, 6, 12, 18, 22, 26, 32, 38, 44, 48, 53, 58, 64, 69, 75, 81, 86, 90],
        [8.7, 7.1, 8.9, 9.2, 8.4, 9.3, 9.9, 9.3, 8.1, 8.5, 9.4, 10.1, 9.4, 10.8, 9.4, 8.0, 8.5, 9.3, 9.0],
    ) + rng.normal(0, 0.22, size=len(pos))
    base_s1 = np.interp(
        pos,
        [0, 4, 8, 13, 19, 24, 28, 34, 40, 46, 51, 55, 61, 66, 72, 77, 82, 87, 90],
        [8.7, 8.8, 9.4, 8.4, 8.1, 9.6, 10.8, 9.5, 8.2, 7.5, 10.6, 11.0, 9.1, 7.5, 8.8, 10.3, 8.7, 9.6, 11.7],
    ) + rng.normal(0, 0.24, size=len(pos))
    base_p1[0] = base_s1[0] = 8.7

    ax_hlb.plot(pos, base_p1, color=colors["line_p1"], lw=1.2, marker="D", markersize=3.0,
                label="SYS-P1", zorder=3)
    ax_hlb.plot(pos, base_s1, color=colors["line_s1"], lw=1.2, marker="s", markersize=2.9,
                label="SYS-S1", zorder=2)
    ax_hlb.set_xlim(-1.0, 92.5)
    ax_hlb.set_ylim(4.5, 15.5)
    ax_hlb.set_xticks([0, 20, 40, 60, 80])
    ax_hlb.set_yticks([5, 10, 15])
    ax_hlb.tick_params(axis="both", labelsize=9.5, length=3.5, width=0.8)
    ax_hlb.set_xlabel("单元位置", fontsize=10.5, labelpad=4)
    ax_hlb.set_ylabel("平衡指数", fontsize=10.5, labelpad=4)
    ax_hlb.spines["top"].set_visible(False)
    ax_hlb.spines["right"].set_visible(False)
    ax_hlb.spines["left"].set_linewidth(0.8)
    ax_hlb.spines["bottom"].set_linewidth(0.8)
    ax_hlb.legend(loc="upper left", frameon=False, fontsize=9.8, handlelength=2.4,
                  bbox_to_anchor=(0.01, 0.99))

    # Middle: PCA scatter SYS-P1
    ax_p1 = fig.add_axes([0.398, 0.048, 0.262, 0.158])
    n_p1_no = 420
    n_p1_yes = 1150
    x_p1_no = rng.normal(-2.15, 0.72, n_p1_no)
    y_p1_no = rng.normal(0.08, 1.05, n_p1_no) - 0.12 * (x_p1_no + 2.15)
    x_p1_yes = rng.normal(-0.05, 1.18, n_p1_yes) + 0.35 * np.abs(rng.normal(0, 0.65, n_p1_yes))
    y_p1_yes = rng.normal(-0.05, 1.12, n_p1_yes) - 0.15 * x_p1_yes
    # Crisp boundary separation with slight overlap matching reference
    mask_keep_no = x_p1_no < rng.normal(-1.05, 0.28, n_p1_no)
    mask_keep_yes = x_p1_yes > rng.normal(-1.12, 0.30, n_p1_yes)

    ax_p1.scatter(x_p1_no[mask_keep_no], y_p1_no[mask_keep_no], s=13, marker="*",
                  color=colors["p1_light"], alpha=0.86, linewidths=0.0, label="无基元项", zorder=2)
    ax_p1.scatter(x_p1_yes[mask_keep_yes], y_p1_yes[mask_keep_yes], s=10.5, marker="o",
                  color=colors["p1_dark"], alpha=0.84, linewidths=0.0, label="含基元项", zorder=3)
    ax_p1.text(0.02, 0.96, "SYS-P1", transform=ax_p1.transAxes, fontsize=10.5, fontweight="bold",
               va="top", ha="left", color="#1A1A1A")
    ax_p1.set_xlim(-4.3, 5.2)
    ax_p1.set_ylim(-3.8, 4.3)
    ax_p1.set_xticks([])
    ax_p1.set_yticks([])
    ax_p1.set_xlabel("PC1", fontsize=10.5, labelpad=4)
    ax_p1.set_ylabel("PC2", fontsize=10.5, labelpad=4)
    ax_p1.spines["top"].set_visible(False)
    ax_p1.spines["right"].set_visible(False)
    ax_p1.spines["left"].set_linewidth(0.8)
    ax_p1.spines["bottom"].set_linewidth(0.8)
    ax_p1.legend(loc="upper right", frameon=False, fontsize=9.5, markerscale=1.45,
                 handletextpad=0.35, bbox_to_anchor=(1.02, 1.00))

    # Right: PCA scatter SYS-S1
    ax_s1 = fig.add_axes([0.710, 0.048, 0.262, 0.158])
    n_s1_no = 360
    n_s1_yes = 1650
    x_s1_no = rng.normal(-2.55, 0.56, n_s1_no)
    y_s1_no = rng.normal(0.08, 0.98, n_s1_no)
    x_s1_yes = rng.normal(-0.35, 1.15, n_s1_yes) + 0.52 * np.abs(rng.normal(0, 0.85, n_s1_yes))
    y_s1_yes = rng.normal(-0.08, 1.05, n_s1_yes) - 0.18 * x_s1_yes
    mask_s_no = x_s1_no < rng.normal(-1.68, 0.22, n_s1_no)
    mask_s_yes = x_s1_yes > rng.normal(-1.75, 0.25, n_s1_yes)

    ax_s1.scatter(x_s1_no[mask_s_no], y_s1_no[mask_s_no], s=13, marker="*",
                  color=colors["s1_light"], alpha=0.86, linewidths=0.0, label="无基元项", zorder=2)
    ax_s1.scatter(x_s1_yes[mask_s_yes], y_s1_yes[mask_s_yes], s=10.5, marker="o",
                  color=colors["s1_dark"], alpha=0.84, linewidths=0.0, label="含基元项", zorder=3)
    ax_s1.text(0.02, 0.96, "SYS-S1", transform=ax_s1.transAxes, fontsize=10.5, fontweight="bold",
               va="top", ha="left", color="#1A1A1A")
    ax_s1.set_xlim(-4.3, 5.2)
    ax_s1.set_ylim(-3.8, 4.3)
    ax_s1.set_xticks([])
    ax_s1.set_yticks([])
    ax_s1.set_xlabel("PC1", fontsize=10.5, labelpad=4)
    ax_s1.set_ylabel("PC2", fontsize=10.5, labelpad=4)
    ax_s1.spines["top"].set_visible(False)
    ax_s1.spines["right"].set_visible(False)
    ax_s1.spines["left"].set_linewidth(0.8)
    ax_s1.spines["bottom"].set_linewidth(0.8)
    ax_s1.legend(loc="upper right", frameon=False, fontsize=9.5, markerscale=1.45,
                 handletextpad=0.35, bbox_to_anchor=(1.02, 1.00))

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
