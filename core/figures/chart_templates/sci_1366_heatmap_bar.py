import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyBboxPatch,
    PathPatch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path as MplPath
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


def _hex_to_rgb01(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _rgb01_to_hex(rgb: np.ndarray) -> str:
    r, g, b = [int(np.clip(round(v * 255), 0, 255)) for v in rgb]
    return f"#{r:02X}{g:02X}{b:02X}"


def _blend_hex(c1: str, c2: str, t: float) -> str:
    """Linearly interpolate from c1 toward c2 by fraction t in [0, 1]."""
    return _rgb01_to_hex(_hex_to_rgb01(c1) * (1.0 - t) + _hex_to_rgb01(c2) * t)


def _to_hex(c) -> str:
    if isinstance(c, str):
        if c.startswith("#") and len(c) == 7:
            return c
        rgba = matplotlib.colors.to_rgb(c)
        return _rgb01_to_hex(np.array(rgba))
    arr = np.array(c[:3], dtype=float)
    return _rgb01_to_hex(arr)


def _get_theme_colors():
    """Return exact reference colors by default; harmonize fully when theme env is active."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env:
        pal = [_to_hex(c) for c in get_palette("auto")]
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        c0, c1, c2 = pal[0], pal[1], pal[2]
        return {
            "bars": [c0, c1, c2],
            "panel_gray": _blend_hex(c0, "#FFFFFF", 0.87),
            "chart_bg": _blend_hex(c1, "#FFFFFF", 0.86),
            "peach_box": _blend_hex(c2, "#FFFFFF", 0.72),
            "pill_bg": _blend_hex(c2, "#FFFFFF", 0.85),
            "prompt_bg": _blend_hex(c0, "#FFFFFF", 0.85),
            "sim_left": c2,
            "sim_right": c0,
            "green_arrow": c1,
            "green_arrow_edge": _blend_hex(c1, "#000000", 0.42),
            "right_border": _blend_hex(c0, "#000000", 0.35),
            "gt_text": _blend_hex(c1, "#000000", 0.30),
            "check": _blend_hex(c1, "#000000", 0.15),
            "cross": _blend_hex(c0, "#000000", 0.18),
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c0 = _to_hex(cmap(0.18))
        c1 = _to_hex(cmap(0.52))
        c2 = _to_hex(cmap(0.84))
        return {
            "bars": [c0, c1, c2],
            "panel_gray": _blend_hex(c0, "#FFFFFF", 0.87),
            "chart_bg": _blend_hex(c1, "#FFFFFF", 0.86),
            "peach_box": _blend_hex(c2, "#FFFFFF", 0.72),
            "pill_bg": _blend_hex(c2, "#FFFFFF", 0.85),
            "prompt_bg": _blend_hex(c0, "#FFFFFF", 0.85),
            "sim_left": c2,
            "sim_right": c0,
            "green_arrow": c1,
            "green_arrow_edge": _blend_hex(c1, "#000000", 0.42),
            "right_border": _blend_hex(c0, "#000000", 0.35),
            "gt_text": _blend_hex(c1, "#000000", 0.30),
            "check": _blend_hex(c1, "#000000", 0.15),
            "cross": _blend_hex(c0, "#000000", 0.18),
        }

    # Default: 1:1 faithful original palette from d08909.jpg
    return {
        "bars": ["#6A51C9", "#36729A", "#E2812D"],
        "panel_gray": "#F2F2F2",
        "chart_bg": "#EAEAF2",
        "peach_box": "#FCE4D4",
        "pill_bg": "#FBF2EB",
        "prompt_bg": "#ECECEC",
        "sim_left": "#FFBE02",
        "sim_right": "#C14E17",
        "green_arrow": "#57D85C",
        "green_arrow_edge": "#2B7A34",
        "right_border": "#222222",
        "gt_text": "#2D7D2E",
        "check": "#13A342",
        "cross": "#BA0000",
    }


# ---------------------------------------------------------------------------
# Coordinate helper: work in (x_in, y_from_top_in) on 10.10 x 5.35 canvas
# ---------------------------------------------------------------------------
FIG_W = 10.10
FIG_H = 5.35


def _ym(y_top: float) -> float:
    return FIG_H - y_top


def _rounded_box(
    ax,
    x: float,
    y_top: float,
    w: float,
    h: float,
    r: float,
    facecolor: str,
    edgecolor: str = "none",
    lw: float = 1.0,
    zorder: float = 1,
):
    patch = FancyBboxPatch(
        (x + r, _ym(y_top + h) + r),
        w - 2 * r,
        h - 2 * r,
        boxstyle=f"round,pad={r},rounding_size={r}",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=zorder,
    )
    ax.add_patch(patch)
    return patch


# ---------------------------------------------------------------------------
# Vector Icon Library (clean solid silhouettes matching d08909 1:1)
# ---------------------------------------------------------------------------
def _draw_icon(ax, kind: str, cx: float, cy_top: float, size: float, color="#050505", bg="#FFFFFF", zorder=6):
    """Draw crisp monochrome vector icon centered at (cx, cy_top) with span ~ size."""
    cy = _ym(cy_top)
    s = size / 2.0  # half-width unit

    def pt(dx, dy):
        # dx right, dy up in normalized [-1, 1] icon coordinates
        return (cx + dx * s, cy + dy * s)

    if kind == "briefcase":
        # Rounded body
        body = FancyBboxPatch(
            pt(-0.84, -0.72),
            1.68 * s,
            1.14 * s,
            boxstyle=f"round,pad={0.04 * s},rounding_size={0.14 * s}",
            facecolor=color,
            edgecolor="none",
            zorder=zorder,
        )
        ax.add_patch(body)
        # Top handle arch
        handle = FancyBboxPatch(
            pt(-0.34, 0.32),
            0.68 * s,
            0.38 * s,
            boxstyle=f"round,pad={0.02 * s},rounding_size={0.12 * s}",
            facecolor="none",
            edgecolor=color,
            linewidth=max(1.2, size * 5.2),
            zorder=zorder,
        )
        ax.add_patch(handle)
        # Horizontal seam line
        ax.plot([cx - 0.90 * s, cx + 0.90 * s], [cy - 0.08 * s, cy - 0.08 * s],
                color=bg, linewidth=max(0.8, size * 2.5), zorder=zorder + 0.2)
        # Center clasp
        clasp = Rectangle(pt(-0.18, -0.22), 0.36 * s, 0.26 * s, facecolor=bg, edgecolor="none", zorder=zorder + 0.3)
        ax.add_patch(clasp)
        clasp_in = Rectangle(pt(-0.10, -0.15), 0.20 * s, 0.13 * s, facecolor=color, edgecolor="none", zorder=zorder + 0.4)
        ax.add_patch(clasp_in)

    elif kind == "umbrella":
        # Tilted canopy wedge (beach umbrella facing slightly left)
        theta_c = 114
        canopy = Wedge(pt(-0.06, 0.00), 0.88 * s, theta_c - 86, theta_c + 86,
                       facecolor=color, edgecolor="none", zorder=zorder + 0.2)
        ax.add_patch(canopy)
        # Curved white ribs dividing canopy segments
        for ang in [theta_c - 31, theta_c + 31]:
            rad = np.deg2rad(ang)
            ax.plot(
                [cx - 0.06 * s, cx - 0.06 * s + 0.92 * s * np.cos(rad)],
                [cy + 0.00 * s, cy + 0.00 * s + 0.92 * s * np.sin(rad)],
                color=bg,
                linewidth=max(0.95, size * 2.7),
                zorder=zorder + 0.3,
            )
        # Angled pole
        ax.plot([cx - 0.06 * s, cx + 0.24 * s], [cy - 0.02 * s, cy - 0.72 * s],
                color=color, linewidth=max(1.5, size * 5.2), solid_capstyle="round", zorder=zorder)
        # Ground line
        ax.plot([cx - 0.78 * s, cx + 0.82 * s], [cy - 0.74 * s, cy - 0.74 * s],
                color=color, linewidth=max(1.3, size * 4.5), solid_capstyle="round", zorder=zorder)
        # Rounded sand mound
        mound = Wedge(pt(0.08, -0.74), 0.56 * s, 0, 180, facecolor=color, edgecolor="none", zorder=zorder + 0.1)
        ax.add_patch(mound)
        # Flatten mound slightly with white clip base
        ax.add_patch(Rectangle(pt(-0.70, -0.96), 1.44 * s, 0.22 * s, facecolor=bg, edgecolor="none", zorder=zorder + 0.12))

    elif kind == "bird":
        # Stylized flying dove facing right
        verts = [
            pt(-0.78, 0.04),   # tail tip top
            pt(-0.46, -0.02),  # tail root
            pt(-0.56, 0.36),   # wing base back
            pt(-0.36, 0.86),   # upper wing peak
            pt(-0.14, 0.56),   # wing scallop 1
            pt(-0.08, 0.76),   # wing tip 2
            pt(0.18, 0.32),    # wing front
            pt(0.32, 0.42),    # neck back
            pt(0.46, 0.56),    # head top
            pt(0.64, 0.48),    # forehead
            pt(0.84, 0.42),    # beak tip
            pt(0.66, 0.34),    # beak bottom
            pt(0.62, 0.12),    # chest front
            pt(0.44, -0.26),   # belly front
            pt(0.08, -0.50),   # belly low
            pt(-0.26, -0.46),  # underside back
            pt(-0.44, -0.72),  # lower tail tip
            pt(-0.68, -0.56),  # lower tail mid
            pt(-0.88, -0.24),  # tail notch
            pt(-0.78, 0.04),
        ]
        bird_poly = Polygon(verts, closed=True, facecolor=color, edgecolor="none", zorder=zorder)
        ax.add_patch(bird_poly)
        # Wing inner curve highlight
        w2 = Polygon(
            [pt(-0.18, 0.18), pt(-0.42, 0.60), pt(-0.24, 0.58), pt(0.06, 0.24)],
            closed=True, facecolor=color, edgecolor="none", zorder=zorder,
        )
        ax.add_patch(w2)
        # Subtle eye dot
        eye = Circle(pt(0.50, 0.43), 0.045 * s, facecolor=bg, edgecolor="none", zorder=zorder + 0.2)
        ax.add_patch(eye)

    elif kind == "people":
        # Left & right side persons (behind)
        for sx in (-0.64, 0.64):
            h_c = Circle(pt(sx, 0.22), 0.23 * s, facecolor=color, edgecolor="none", zorder=zorder)
            ax.add_patch(h_c)
            sh = Wedge(pt(sx, -0.48), 0.38 * s, 0, 180, facecolor=color, edgecolor="none", zorder=zorder)
            ax.add_patch(sh)
        # White halo behind center person for crisp separation
        ch_halo = Circle(pt(0, 0.32), 0.34 * s, facecolor=bg, edgecolor="none", zorder=zorder + 0.1)
        csh_halo = Wedge(pt(0, -0.62), 0.54 * s, 0, 180, facecolor=bg, edgecolor="none", zorder=zorder + 0.1)
        ax.add_patch(ch_halo)
        ax.add_patch(csh_halo)
        # Center person (foreground)
        ch = Circle(pt(0, 0.32), 0.28 * s, facecolor=color, edgecolor="none", zorder=zorder + 0.2)
        csh = Wedge(pt(0, -0.62), 0.46 * s, 0, 180, facecolor=color, edgecolor="none", zorder=zorder + 0.2)
        ax.add_patch(ch)
        ax.add_patch(csh)

    elif kind == "tools":
        # Crossed screwdriver / hammer + wrench
        # Wrench (top-left to bottom-right)
        ax.plot([cx - 0.52 * s, cx + 0.58 * s], [cy + 0.48 * s, cy - 0.58 * s],
                color=color, linewidth=max(2.0, size * 7.8), solid_capstyle="round", zorder=zorder)
        # Wrench head top-left
        wh = Circle(pt(-0.56, 0.52), 0.27 * s, facecolor=color, edgecolor="none", zorder=zorder)
        ax.add_patch(wh)
        wn = Polygon([pt(-0.88, 0.80), pt(-0.54, 0.48), pt(-0.42, 0.60), pt(-0.76, 0.92)],
                     closed=True, facecolor=bg, edgecolor="none", zorder=zorder + 0.1)
        ax.add_patch(wn)
        # White separator around second tool
        ax.plot([cx - 0.58 * s, cx + 0.58 * s], [cy - 0.58 * s, cy + 0.58 * s],
                color=bg, linewidth=max(2.8, size * 10.0), solid_capstyle="round", zorder=zorder + 0.2)
        # Second tool shaft (bottom-left to top-right)
        ax.plot([cx - 0.56 * s, cx + 0.46 * s], [cy - 0.56 * s, cy + 0.46 * s],
                color=color, linewidth=max(1.5, size * 5.2), solid_capstyle="round", zorder=zorder + 0.3)
        # Hammer/wrench head top-right
        hh = FancyBboxPatch(
            pt(0.28, 0.30), 0.36 * s, 0.50 * s,
            boxstyle=f"round,pad={0.01 * s},rounding_size={0.06 * s}",
            facecolor=color, edgecolor="none", zorder=zorder + 0.3,
        )
        t_rot = matplotlib.transforms.Affine2D().rotate_deg_around(cx + 0.46 * s, cy + 0.55 * s, 45) + ax.transData
        hh.set_transform(t_rot)
        ax.add_patch(hh)
        # Screwdriver handle bottom-left
        ax.plot([cx - 0.60 * s, cx - 0.26 * s], [cy - 0.60 * s, cy - 0.26 * s],
                color=color, linewidth=max(2.5, size * 8.6), solid_capstyle="round", zorder=zorder + 0.3)

    elif kind == "clock":
        disk = Circle(pt(0, 0), 0.84 * s, facecolor=color, edgecolor="none", zorder=zorder)
        ax.add_patch(disk)
        # Crisp white clock hands (12:00 and ~4:30)
        ax.plot([cx, cx], [cy, cy + 0.54 * s],
                color=bg, linewidth=max(1.3, size * 5.0), solid_capstyle="round", zorder=zorder + 0.2)
        ax.plot([cx, cx + 0.40 * s], [cy, cy - 0.24 * s],
                color=bg, linewidth=max(1.3, size * 5.0), solid_capstyle="round", zorder=zorder + 0.2)

    elif kind == "weather":
        # Sun behind top-left
        sun_cx, sun_cy = cx - 0.30 * s, cy + 0.28 * s
        sun_r = 0.28 * s
        sun = Circle((sun_cx, sun_cy), sun_r, facecolor=color, edgecolor="none", zorder=zorder)
        ax.add_patch(sun)
        for ang in range(0, 360, 45):
            rad = np.deg2rad(ang)
            tx = sun_cx + 0.56 * s * np.cos(rad)
            ty = sun_cy + 0.56 * s * np.sin(rad)
            bx1 = sun_cx + 0.34 * s * np.cos(rad + 0.22)
            by1 = sun_cy + 0.34 * s * np.sin(rad + 0.22)
            bx2 = sun_cx + 0.34 * s * np.cos(rad - 0.22)
            by2 = sun_cy + 0.34 * s * np.sin(rad - 0.22)
            ax.add_patch(Polygon([(bx1, by1), (tx, ty), (bx2, by2)], closed=True,
                                 facecolor=color, edgecolor="none", zorder=zorder))
        # White halo for cloud foreground
        halo_parts = [
            Circle(pt(-0.18, -0.26), 0.35 * s, facecolor=bg, edgecolor="none", zorder=zorder + 0.1),
            Circle(pt(0.22, -0.10), 0.44 * s, facecolor=bg, edgecolor="none", zorder=zorder + 0.1),
            Circle(pt(0.56, -0.30), 0.31 * s, facecolor=bg, edgecolor="none", zorder=zorder + 0.1),
            Rectangle(pt(-0.18, -0.61), 0.74 * s, 0.38 * s, facecolor=bg, edgecolor="none", zorder=zorder + 0.1),
        ]
        for p in halo_parts:
            ax.add_patch(p)
        # Solid cloud foreground
        cloud_parts = [
            Circle(pt(-0.18, -0.26), 0.28 * s, facecolor=color, edgecolor="none", zorder=zorder + 0.2),
            Circle(pt(0.22, -0.10), 0.37 * s, facecolor=color, edgecolor="none", zorder=zorder + 0.2),
            Circle(pt(0.56, -0.30), 0.24 * s, facecolor=color, edgecolor="none", zorder=zorder + 0.2),
            Rectangle(pt(-0.18, -0.54), 0.74 * s, 0.31 * s, facecolor=color, edgecolor="none", zorder=zorder + 0.2),
        ]
        for p in cloud_parts:
            ax.add_patch(p)

    elif kind == "gesture":
        # Bold stylized kneeling/bowing figure facing left (matches reference icon 1:1)
        head = Circle(pt(-0.22, 0.62), 0.24 * s, facecolor=color, edgecolor="none", zorder=zorder)
        ax.add_patch(head)
        # Thick rounded torso + bent hip
        torso = Polygon([
            pt(-0.08, 0.36), pt(0.24, 0.30), pt(0.44, -0.18),
            pt(0.24, -0.32), pt(-0.18, 0.08),
        ], closed=True, facecolor=color, edgecolor="none", zorder=zorder)
        ax.add_patch(torso)
        # Forward folded arm gesture
        ax.plot([cx - 0.14 * s, cx - 0.44 * s, cx - 0.28 * s],
                [cy + 0.20 * s, cy - 0.02 * s, cy + 0.16 * s],
                color=color, linewidth=max(1.7, size * 5.8), solid_capstyle="round", solid_joinstyle="round", zorder=zorder)
        # Thick kneeling thigh + shin resting cleanly flat
        ax.plot([cx + 0.26 * s, cx - 0.30 * s], [cy - 0.26 * s, cy - 0.56 * s],
                color=color, linewidth=max(2.6, size * 9.0), solid_capstyle="round", zorder=zorder)
        ax.plot([cx - 0.30 * s, cx + 0.32 * s], [cy - 0.58 * s, cy - 0.66 * s],
                color=color, linewidth=max(2.5, size * 8.6), solid_capstyle="round", zorder=zorder)


# ---------------------------------------------------------------------------
# Rich Procedural Scene Thumbnails (100% pure code, zero external files)
# ---------------------------------------------------------------------------
def _draw_thumb_racing(ax):
    """Stylized racing track photo: horses+jockeys foreground left, white car right."""
    H, W = 120, 120
    yy, xx = np.mgrid[0:H, 0:W]
    img = np.zeros((H, W, 3), dtype=float)
    # Sky + background trees
    img[0:38, :] = [0.68, 0.78, 0.85]
    # Distant greenery & fence
    foliage = np.sin(xx * 0.21) * 6 + np.cos(xx * 0.09) * 5 + 34
    tree_mask = (yy < 58) & (yy > foliage - 22)
    img[tree_mask] = [0.24, 0.35, 0.22]
    # Grassy field
    grass_mask = yy >= 55
    tex = 0.04 * np.sin(xx * 0.7 + yy * 0.4) + 0.03 * np.cos(xx * 0.25 - yy * 0.6)
    img[grass_mask, 0] = 0.42 + tex[grass_mask]
    img[grass_mask, 1] = 0.58 + tex[grass_mask]
    img[grass_mask, 2] = 0.23 + tex[grass_mask] * 0.6
    # Sandy dirt patch behind car
    dirt = (yy >= 48) & (yy < 66) & (xx > 50)
    img[dirt] = [0.72, 0.70, 0.62]
    img = np.clip(img, 0, 1)
    ax.imshow(img, extent=(0, 1, 0, 1), aspect="auto", interpolation="bilinear", zorder=0)

    # White stadium rail
    ax.plot([0, 1], [0.56, 0.56], color="#F4F4F0", lw=1.6, zorder=1)
    for rx in np.linspace(0.06, 0.94, 8):
        ax.plot([rx, rx], [0.49, 0.56], color="#E5E5DF", lw=1.0, zorder=1)

    # White sedan car (right half - clearly matches query "car"!)
    car_body = Polygon([(0.48, 0.22), (0.98, 0.22), (0.99, 0.38), (0.86, 0.41),
                        (0.73, 0.52), (0.56, 0.51), (0.47, 0.39)],
                       closed=True, facecolor="#E6ECF0", edgecolor="#7B8894", lw=0.7, zorder=2)
    ax.add_patch(car_body)
    # Windshield
    ws = Polygon([(0.58, 0.49), (0.72, 0.49), (0.79, 0.40), (0.54, 0.40)],
                 closed=True, facecolor="#4C5D6E", edgecolor="none", zorder=3)
    ax.add_patch(ws)
    # Headlight & grille
    ax.add_patch(Polygon([(0.49, 0.34), (0.61, 0.34), (0.60, 0.29), (0.49, 0.30)],
                         closed=True, facecolor="#363D44", zorder=3))
    ax.add_patch(Rectangle((0.63, 0.32), 0.14, 0.045, facecolor="#D6E4F0", edgecolor="#80909E", lw=0.4, zorder=3))
    ax.add_patch(Circle((0.63, 0.21), 0.065, facecolor="#242424", zorder=4))
    ax.add_patch(Circle((0.88, 0.21), 0.065, facecolor="#242424", zorder=4))

    # Three background/foreground stylized horses + jockeys (richer silhouettes)
    horses = [
        (0.55, 0.45, "#8C522E", "#1F4E8C", "#FFFFFF", 0.78),  # back right horse
        (0.40, 0.39, "#6E3A1C", "#C92D2D", "#F4F4F4", 0.92),  # middle horse
        (0.24, 0.32, "#3D251A", "#2C4C8B", "#EBF0F7", 1.02),  # lead foreground horse
    ]
    for hx, hy, hcol, cap_col, silk_col, sc in horses:
        # Rounded muscular barrel & chest
        body = Ellipse((hx, hy), 0.36 * sc, 0.21 * sc, angle=8, facecolor=hcol, edgecolor="#22140D", lw=0.45, zorder=5)
        ax.add_patch(body)
        ax.add_patch(Ellipse((hx - 0.12 * sc, hy + 0.02 * sc), 0.18 * sc, 0.19 * sc, facecolor=hcol, zorder=5.05))
        # Neck + tapered head
        neck = Polygon([
            (hx + 0.08 * sc, hy + 0.05 * sc),
            (hx + 0.17 * sc, hy + 0.24 * sc),
            (hx + 0.27 * sc, hy + 0.14 * sc),
            (hx + 0.22 * sc, hy + 0.09 * sc),
            (hx + 0.14 * sc, hy - 0.03 * sc),
        ], closed=True, facecolor=hcol, edgecolor="#22140D", lw=0.4, zorder=5.2)
        ax.add_patch(neck)
        # White blaze stripe
        ax.plot([hx + 0.20 * sc, hx + 0.25 * sc], [hy + 0.20 * sc, hy + 0.13 * sc], color="#EDE8DF", lw=0.9 * sc, zorder=5.3)
        # Galloping legs with natural thickness
        ax.plot([hx - 0.11 * sc, hx - 0.21 * sc], [hy - 0.05 * sc, hy - 0.27 * sc], color=hcol, lw=3.8 * sc, solid_capstyle="round", zorder=4.8)
        ax.plot([hx - 0.03 * sc, hx - 0.09 * sc], [hy - 0.06 * sc, hy - 0.28 * sc], color=hcol, lw=3.4 * sc, solid_capstyle="round", zorder=4.8)
        ax.plot([hx + 0.09 * sc, hx + 0.19 * sc], [hy - 0.04 * sc, hy - 0.25 * sc], color=hcol, lw=3.4 * sc, solid_capstyle="round", zorder=4.8)
        # Jockey torso + helmet + number cloth
        ax.add_patch(Ellipse((hx + 0.02 * sc, hy + 0.22 * sc), 0.17 * sc, 0.20 * sc, angle=-20, facecolor=silk_col, edgecolor="#333333", lw=0.4, zorder=6))
        ax.add_patch(Circle((hx + 0.08 * sc, hy + 0.34 * sc), 0.06 * sc, facecolor=cap_col, edgecolor="#222222", lw=0.4, zorder=6.2))
        ax.add_patch(Rectangle((hx - 0.09 * sc, hy - 0.03 * sc), 0.12 * sc, 0.09 * sc, facecolor="#DDE7F4", edgecolor="#555555", lw=0.3, zorder=5.8))

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")


def _draw_thumb_road(ax):
    """Stylized forest country road with parked motorcycle on left shoulder."""
    H, W = 120, 120
    yy, xx = np.mgrid[0:H, 0:W]
    img = np.zeros((H, W, 3), dtype=float)
    # Overcast pale sky
    sky_g = np.clip(1.0 - yy / 55.0, 0, 1)
    img[:, :, 0] = 0.80 + 0.10 * sky_g
    img[:, :, 1] = 0.83 + 0.08 * sky_g
    img[:, :, 2] = 0.88 + 0.05 * sky_g
    # Background dry grass / bush horizon
    bush = yy >= 50
    img[bush] = [0.58, 0.56, 0.44]
    # Road perspective trapezoid
    xl = 0.0 + (yy - 120) * (54 - 0) / (50 - 120)
    xr = 120.0 + (yy - 120) * (76 - 120) / (50 - 120)
    road_mask = (yy >= 52) & (xx >= xl) & (xx <= xr)
    noise = 0.03 * np.sin(xx * 0.9 + yy * 0.7)
    img[road_mask, 0] = 0.56 + noise[road_mask]
    img[road_mask, 1] = 0.52 + noise[road_mask]
    img[road_mask, 2] = 0.49 + noise[road_mask]
    img = np.clip(img, 0, 1)
    ax.imshow(img, extent=(0, 1, 0, 1), aspect="auto", interpolation="bilinear", zorder=0)

    # Shoulder dirt patches
    ax.add_patch(Polygon([(0, 0), (0.36, 0.56), (0, 0.56)], closed=True, facecolor="#9E8F6E", zorder=1))
    ax.add_patch(Polygon([(1, 0), (0.64, 0.56), (1, 0.56)], closed=True, facecolor="#8E865E", zorder=1))

    # Flanking tree canopies & trunks
    tree_specs = [
        (0.08, 0.80, 0.24, 0.34, "#4A5236"),
        (0.24, 0.74, 0.20, 0.26, "#5B6443"),
        (0.38, 0.67, 0.14, 0.17, "#6A704E"),
        (0.92, 0.79, 0.26, 0.36, "#4D553A"),
        (0.76, 0.72, 0.20, 0.24, "#5E6846"),
        (0.65, 0.64, 0.12, 0.14, "#6C7252"),
    ]
    for tx, ty, tw, th, tcol in tree_specs:
        ax.add_patch(Ellipse((tx, ty), tw, th, facecolor=tcol, edgecolor="none", zorder=2))
        ax.add_patch(Ellipse((tx + 0.03, ty + 0.04), tw * 0.6, th * 0.5, facecolor=_blend_hex(tcol, "#D8D6C0", 0.22), zorder=2.1))
    for lx in [0.06, 0.16, 0.28, 0.37, 0.71, 0.82, 0.93]:
        ax.plot([lx, lx + 0.01], [0.46, 0.70], color="#4E4239", lw=2.1, zorder=1.8)

    # Peeking yellow warning sign on far left edge
    sign = Polygon([(0.0, 0.43), (0.075, 0.52), (0.0, 0.61)], closed=True, facecolor="#D6A320", edgecolor="#222222", lw=0.6, zorder=4)
    ax.add_patch(sign)

    # Parked dark motorcycle on left shoulder
    # Shadow
    ax.add_patch(Ellipse((0.18, 0.11), 0.28, 0.06, facecolor="#3A3531", alpha=0.55, zorder=3))
    # Rear & front wheels
    ax.add_patch(Ellipse((0.10, 0.18), 0.11, 0.20, angle=6, facecolor="#1F1F21", edgecolor="#555555", lw=0.9, zorder=4))
    ax.add_patch(Ellipse((0.23, 0.19), 0.10, 0.18, angle=10, facecolor="#242426", edgecolor="#5A5A5A", lw=0.8, zorder=4))
    # Chassis + tank + seat
    moto = Polygon([(0.07, 0.24), (0.12, 0.39), (0.25, 0.42), (0.29, 0.32), (0.19, 0.18)],
                   closed=True, facecolor="#2C2C30", edgecolor="#121214", lw=0.6, zorder=4.5)
    ax.add_patch(moto)
    ax.add_patch(Polygon([(0.13, 0.36), (0.24, 0.39), (0.21, 0.31), (0.12, 0.30)],
                         closed=True, facecolor="#D8DDE2", edgecolor="#555555", lw=0.4, zorder=4.6))
    # Handlebars & windscreen
    ax.plot([0.16, 0.26], [0.43, 0.47], color="#1D1D1F", lw=1.8, zorder=4.8)
    ax.plot([0.17, 0.14], [0.43, 0.51], color="#303030", lw=1.0, zorder=4.8)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")


def _draw_thumb_train(ax):
    """Stylized maroon/crimson vintage train carriage under station roof."""
    H, W = 120, 120
    img = np.ones((H, W, 3), dtype=float) * np.array([0.74, 0.72, 0.70])
    # Station vaulted ceiling top
    img[0:32, :] = [0.22, 0.21, 0.23]
    # Bright arch opening left
    img[18:55, 0:26] = [0.85, 0.86, 0.88]
    # Platform floor bottom
    img[88:120, :] = [0.68, 0.67, 0.66]
    ax.imshow(img, extent=(0, 1, 0, 1), aspect="auto", interpolation="bilinear", zorder=0)

    # Overhead iron canopy ribs + clock
    for rx in np.linspace(0.08, 0.92, 7):
        ax.plot([0.52, rx], [0.86, 1.0], color="#4D4A4E", lw=1.2, zorder=1)
    ax.add_patch(Circle((0.46, 0.84), 0.045, facecolor="#E8E4DC", edgecolor="#2E2D2C", lw=0.9, zorder=2))
    # Dark station pillar
    ax.add_patch(Rectangle((0.12, 0.28), 0.06, 0.72, facecolor="#3A3839", zorder=1.5))

    # Maroon train carriage body
    train_body = Polygon([(0.05, 0.24), (1.0, 0.24), (1.0, 0.69), (0.10, 0.72), (0.04, 0.56)],
                         closed=True, facecolor="#962328", edgecolor="#421013", lw=0.8, zorder=3)
    ax.add_patch(train_body)
    # Curved roof
    roof = Polygon([(0.08, 0.72), (1.0, 0.69), (1.0, 0.77), (0.13, 0.79)],
                   closed=True, facecolor="#605C5C", edgecolor="#3A3737", lw=0.6, zorder=3.1)
    ax.add_patch(roof)
    # Yellow side stripe
    ax.plot([0.08, 0.99], [0.47, 0.44], color="#E5BF3C", lw=2.4, zorder=3.4)
    ax.plot([0.08, 0.99], [0.33, 0.30], color="#70181C", lw=2.0, zorder=3.4)
    # Side windows
    for wx in [0.16, 0.32, 0.48, 0.64, 0.80]:
        ax.add_patch(FancyBboxPatch((wx, 0.50), 0.11, 0.15,
                                    boxstyle="round,pad=0.01,rounding_size=0.02",
                                    facecolor="#4E5860", edgecolor="#D8D4CC", lw=0.7, zorder=3.5))
    # Train doors / diagonal yellow band
    ax.add_patch(Rectangle((0.56, 0.25), 0.12, 0.42, facecolor="#821C20", edgecolor="#380C0F", lw=0.6, zorder=3.3))
    ax.plot([0.56, 0.68], [0.39, 0.46], color="#E5BF3C", lw=2.8, zorder=3.6)
    # Yellow front buffer edge
    ax.add_patch(Rectangle((0.05, 0.28), 0.04, 0.30, facecolor="#D6B02C", edgecolor="#421013", lw=0.5, zorder=3.6))
    # Concrete platform foreground edge stripe
    ax.plot([0, 1], [0.23, 0.23], color="#D6D2C8", lw=2.0, zorder=4)
    ax.plot([0, 1], [0.18, 0.18], color="#9D9992", lw=0.9, zorder=4)

    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")


def _add_thumb_axes(fig, x_in, y_top_in, w_in, h_in, drawer, zorder=5, border_color="none", border_lw=0.0):
    rect = [x_in / FIG_W, (FIG_H - y_top_in - h_in) / FIG_H, w_in / FIG_W, h_in / FIG_H]
    ax_t = fig.add_axes(rect, zorder=zorder)
    drawer(ax_t)
    if border_color != "none" and border_lw > 0:
        for sp in ax_t.spines.values():
            sp.set_visible(True)
            sp.set_edgecolor(border_color)
            sp.set_linewidth(border_lw)
    return ax_t


def _draw_checkmark(ax, cx, cy_top, size, color="#13A342", zorder=6):
    cy = _ym(cy_top)
    xs = [cx - 0.50 * size, cx - 0.12 * size, cx + 0.55 * size]
    ys = [cy - 0.02 * size, cy - 0.46 * size, cy + 0.48 * size]
    ax.plot(xs, ys, color=color, lw=3.0, solid_capstyle="round", solid_joinstyle="round", zorder=zorder)


def _draw_cross(ax, cx, cy_top, size, color="#BA0000", zorder=6):
    cy = _ym(cy_top)
    d = 0.34 * size
    ax.plot([cx - d, cx + d], [cy - d, cy + d], color=color, lw=3.1, solid_capstyle="round", zorder=zorder)
    ax.plot([cx - d, cx + d], [cy + d, cy - d], color=color, lw=3.1, solid_capstyle="round", zorder=zorder)


def build_figure(out_png: Path):
    tc = _get_theme_colors()

    fig = plt.figure(figsize=(FIG_W, FIG_H), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=1)
    ax.set_xlim(0.0, FIG_W)
    ax.set_ylim(0.0, FIG_H)
    ax.set_facecolor("#FFFFFF")
    ax.axis("off")

    # =========================================================================
    # 1. Top-Left Rounded Gray Panel: 属性聚焦图像检索
    # =========================================================================
    _rounded_box(ax, 0.08, 0.06, 4.46, 2.76, 0.18, facecolor=tc["panel_gray"], edgecolor="none", zorder=1)

    ax.text(2.31, _ym(0.36), "属性聚焦图像检索", ha="center", va="center",
            fontsize=16.5, fontweight="bold", color="#0D0D0D", zorder=5)

    # Subtitle with highlighted bold keyword "车辆"
    ax.text(2.31, _ym(0.69), "查询：请查找包含任意【车辆】的图像。", ha="center", va="center",
            fontsize=11.0, fontweight="medium", color="#1C1C1C", zorder=5)

    # Three photo thumbnails (rendered procedurally in pure code)
    tw, th, ty = 1.29, 1.27, 0.87
    _add_thumb_axes(fig, 0.24, ty, tw, th, _draw_thumb_racing, zorder=4)
    _add_thumb_axes(fig, 1.66, ty, tw, th, _draw_thumb_road, zorder=4)
    _add_thumb_axes(fig, 3.08, ty, tw, th, _draw_thumb_train, zorder=4)

    # Labels & check/cross marks beneath thumbnails
    ax.text(0.885, _ym(2.34), "真实标签", ha="center", va="center",
            fontsize=13.2, fontweight="bold", color=tc["gt_text"], zorder=5)
    _draw_checkmark(ax, 0.885, 2.61, 0.22, color=tc["check"], zorder=5)

    ax.text(2.305, _ym(2.34), "CLIP", ha="center", va="center",
            fontsize=13.5, fontweight="bold", color="#0D0D0D", zorder=5)
    _draw_cross(ax, 2.305, 2.61, 0.22, color=tc["cross"], zorder=5)

    ax.text(3.725, _ym(2.36), "VLM2Vec\n无提示词", ha="center", va="center",
            fontsize=11.2, fontweight="bold", color="#0D0D0D", linespacing=1.18, zorder=5)
    _draw_cross(ax, 3.725, 2.67, 0.19, color=tc["cross"], zorder=5)

    # =========================================================================
    # 2. Middle Arrow & Sources Connector
    # =========================================================================
    ax.annotate(
        "",
        xy=(5.45, _ym(0.62)),
        xytext=(4.60, _ym(0.62)),
        arrowprops=dict(arrowstyle="->,head_width=0.22,head_length=0.24", color="#1A1A1A", lw=1.35),
        zorder=5,
    )
    ax.text(5.01, _ym(0.42), "× 9,112", ha="center", va="center",
            fontsize=11.2, fontweight="medium", color="#141414", zorder=5)
    ax.text(5.01, _ym(1.13), "描述与\n问答来源：", ha="center", va="center",
            fontsize=10.6, fontweight="bold", color="#141414", linespacing=1.28, zorder=5)
    ax.text(5.01, _ym(1.88), "MSCOCO\nVisual7W\nVisDial\nCOCO-Stuff", ha="center", va="center",
            fontsize=9.1, fontweight="normal", color="#222222", linespacing=1.34, zorder=5)

    # =========================================================================
    # 3. Top-Right White Rounded Panel: COCO-Facet 评测基准
    # =========================================================================
    _rounded_box(ax, 5.49, 0.08, 4.50, 2.72, 0.24, facecolor="#FFFFFF", edgecolor=tc["right_border"], lw=1.25, zorder=1)
    ax.text(7.74, _ym(0.40), "COCO-Facet 评测基准", ha="center", va="center",
            fontsize=16.5, fontweight="bold", color="#0D0D0D", zorder=5)

    grid_cols = [6.10, 7.19, 8.28, 9.37]
    row1_items = [
        ("briefcase", "物体"),
        ("umbrella", "场景"),
        ("bird", "飞鸟"),
        ("people", "人数"),
    ]
    row2_items = [
        ("tools", "材质"),
        ("clock", "时间"),
        ("weather", "天气"),
        ("gesture", "姿态"),
    ]
    for cx, (ikind, label) in zip(grid_cols, row1_items):
        _draw_icon(ax, ikind, cx, 1.05, 0.60, color="#070707", bg="#FFFFFF", zorder=6)
        ax.text(cx, _ym(1.52), label, ha="center", va="center", fontsize=11.8, color="#141414", zorder=6)

    for cx, (ikind, label) in zip(grid_cols, row2_items):
        _draw_icon(ax, ikind, cx, 2.04, 0.60, color="#070707", bg="#FFFFFF", zorder=6)
        ax.text(cx, _ym(2.53), label, ha="center", va="center", fontsize=11.8, color="#141414", zorder=6)

    # =========================================================================
    # 4. Bottom-Left Diagram: VLM2Vec Embedding & Similarity
    # =========================================================================
    # Green thick angled arrow pointing up-left to Ground Truth checkmark
    arrow_verts = [
        (1.83, _ym(3.14)),
        (1.74, _ym(3.25)),
        (1.36, _ym(2.97)),
        (1.30, _ym(3.04)),
        (1.21, _ym(2.83)),
        (1.46, _ym(2.84)),
        (1.40, _ym(2.91)),
        (1.83, _ym(3.14)),
    ]
    ax.add_patch(Polygon(arrow_verts, closed=True, facecolor=tc["green_arrow"],
                         edgecolor=tc["green_arrow_edge"], lw=1.05, zorder=6))

    # Yellow & brown similarity blocks + dashed line + label
    ax.plot([1.06, 3.98], [_ym(3.38), _ym(3.38)], ls="--", lw=1.2, color="#262626", zorder=2)
    ax.add_patch(Rectangle((0.72, _ym(3.46)), 0.34, 0.16, facecolor=tc["sim_left"], edgecolor="#2A2A2A", lw=0.75, zorder=5))
    ax.add_patch(Rectangle((4.00, _ym(3.46)), 0.34, 0.16, facecolor=tc["sim_right"], edgecolor="#2A2A2A", lw=0.75, zorder=5))
    ax.text(2.53, _ym(3.38), "  余弦相似度  ", ha="center", va="center",
            fontsize=11.6, fontweight="medium", color="#141414",
            bbox=dict(boxstyle="square,pad=0.12", facecolor="#FFFFFF", edgecolor="none"), zorder=5)

    # Short upward arrows connecting embedder box and similarity blocks
    ax.annotate("", xy=(0.89, _ym(3.47)), xytext=(0.89, _ym(3.72)),
                arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.20", color="#111111", lw=1.15), zorder=5)
    ax.annotate("", xy=(4.17, _ym(3.47)), xytext=(4.17, _ym(3.72)),
                arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.20", color="#111111", lw=1.15), zorder=5)

    # Peach rounded box: Embedder
    _rounded_box(ax, 0.12, 3.72, 4.53, 0.43, 0.09, facecolor=tc["peach_box"], edgecolor="#222222", lw=1.05, zorder=4)
    ax.text(2.385, _ym(3.935), "多模态通用表征编码器 (VLM2Vec)", ha="center", va="center",
            fontsize=12.4, fontweight="medium", color="#141414", zorder=5)

    # Input row: stacked images + "+" + Prompt box + Query
    ax.annotate("", xy=(0.89, _ym(4.15)), xytext=(0.89, _ym(4.36)),
                arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.20", color="#111111", lw=1.15), zorder=5)
    ax.annotate("", xy=(4.17, _ym(4.15)), xytext=(4.17, _ym(4.36)),
                arrowprops=dict(arrowstyle="-|>,head_width=0.16,head_length=0.20", color="#111111", lw=1.15), zorder=5)

    # Stacked mini thumbnails (3 overlapping copies)
    for idx, (ox, oy) in enumerate([(0.30, 4.26), (0.21, 4.34), (0.12, 4.42)]):
        _add_thumb_axes(fig, ox, oy, 0.48, 0.46, _draw_thumb_racing,
                        zorder=3 + idx * 0.5, border_color="#FFFFFF", border_lw=0.8)

    ax.text(0.91, _ym(4.58), "+", ha="center", va="center", fontsize=14.5, fontweight="medium", color="#141414", zorder=5)

    # Prompt gray rounded box
    _rounded_box(ax, 1.07, 4.28, 2.22, 0.58, 0.05, facecolor=tc["prompt_bg"], edgecolor="none", zorder=3)
    ax.text(1.56, _ym(4.57), "提示词", ha="center", va="center",
            fontsize=14.0, fontweight="bold", color="#141414", zorder=5)
    ax.text(2.60, _ym(4.57), "该图像中\n包含哪些\n目标物体？", ha="center", va="center",
            fontsize=9.8, fontweight="normal", color="#222222", linespacing=1.22, zorder=5)

    # Query label
    ax.text(4.17, _ym(4.58), "查询", ha="center", va="center",
            fontsize=14.0, fontweight="medium", color="#141414", zorder=5)

    # Bottom two soft peach pills
    _rounded_box(ax, 0.14, 4.95, 2.38, 0.31, 0.05, facecolor=tc["pill_bg"], edgecolor="none", zorder=3)
    ax.text(1.33, _ym(5.105), "预处理嵌入特征", ha="center", va="center",
            fontsize=11.0, color="#1D1D1D", zorder=5)
    _rounded_box(ax, 2.68, 4.95, 2.02, 0.31, 0.05, facecolor=tc["pill_bg"], edgecolor="none", zorder=3)
    ax.text(3.69, _ym(5.105), "线性近似", ha="center", va="center",
            fontsize=11.0, color="#1D1D1D", zorder=5)

    # =========================================================================
    # 5. Bottom-Right Grouped Bar Chart: 召回率@5 (%)
    # =========================================================================
    # Bar order matches original d08909.jpg exactly:
    # [bird, umbrella, briefcase, people, tools, clock, weather, gesture]
    bar_icons = ["bird", "umbrella", "briefcase", "people", "tools", "clock", "weather", "gesture"]
    vals_clip = np.array([98.5, 80.2, 71.8, 12.6, 10.5, 9.6, 13.4, 17.6])
    vals_wo = np.array([99.6, 90.0, 90.6, 36.2, 17.6, 12.1, 18.2, 26.6])
    vals_w = np.array([98.8, 95.8, 92.2, 91.4, 48.0, 81.8, 35.8, 38.8])

    chart_x, chart_y_top, chart_w, chart_h = 5.52, 3.20, 4.43, 1.70
    ax_bar = fig.add_axes(
        [chart_x / FIG_W, (FIG_H - chart_y_top - chart_h) / FIG_H, chart_w / FIG_W, chart_h / FIG_H],
        zorder=3,
    )
    ax_bar.set_facecolor(tc["chart_bg"])

    x = np.arange(len(bar_icons))
    bw = 0.265
    b1 = ax_bar.bar(x - 0.275, vals_clip, width=bw, color=tc["bars"][0], edgecolor=tc["chart_bg"], linewidth=0.35, label="CLIP", zorder=3)
    b2 = ax_bar.bar(x + 0.000, vals_wo, width=bw, color=tc["bars"][1], edgecolor=tc["chart_bg"], linewidth=0.35, label="无提示词", zorder=3)
    b3 = ax_bar.bar(x + 0.275, vals_w, width=bw, color=tc["bars"][2], edgecolor=tc["chart_bg"], linewidth=0.35, label="有提示词", zorder=3)

    ax_bar.set_ylim(0, 110)
    ax_bar.set_xlim(-0.58, len(bar_icons) - 0.42)
    ax_bar.set_yticks([0, 20, 40, 60, 80, 100])
    ax_bar.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=10.6, color="#2A2A2A")
    ax_bar.set_ylabel("召回率@5 (%)", fontsize=12.6, color="#262626", labelpad=5)
    ax_bar.set_xticks([])
    ax_bar.tick_params(axis="both", length=0, pad=5)

    for sp in ax_bar.spines.values():
        sp.set_visible(False)

    # Legend centered cleanly above the gray plot area
    ax_bar.legend(
        handles=[b1, b2, b3],
        labels=["CLIP", "无提示词", "有提示词"],
        loc="lower center",
        bbox_to_anchor=(0.50, 1.00),
        ncol=3,
        frameon=False,
        fontsize=10.6,
        handlelength=1.6,
        handletextpad=0.45,
        columnspacing=1.35,
    )

    # Draw crisp small black vector icons underneath each bar group on main canvas
    x_min, x_max = ax_bar.get_xlim()
    for i, ikind in enumerate(bar_icons):
        cx = chart_x + ((i - x_min) / (x_max - x_min)) * chart_w
        _draw_icon(ax, ikind, cx, 5.08, 0.29, color="#050505", bg="#FFFFFF", zorder=6)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    build_figure(out_png)


if __name__ == "__main__":
    main()
