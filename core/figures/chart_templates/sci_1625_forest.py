import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Ellipse, FancyBboxPatch, Polygon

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


def _blend_with_white(color: str, alpha: float) -> tuple[float, float, float]:
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    return tuple((1.0 - alpha) * 1.0 + alpha * rgb)


def _darken(color: str, factor: float = 0.86) -> tuple[float, float, float]:
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors() -> dict:
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        c_wild = pal[0]
        c_purch = pal[1]
        c_cult = pal[2]
        c_band0_base = pal[3 % len(pal)]
        c_band1_base = pal[0]
        return {
            "wild": c_wild,
            "purchased": c_purch,
            "cultivated": c_cult,
            "wild_text": _darken(c_wild, 0.84),
            "purchased_text": _darken(c_purch, 0.88),
            "cultivated_text": _darken(c_cult, 0.80),
            "strip_row0": _blend_with_white(c_band0_base, 0.30),
            "panel_row0": _blend_with_white(c_band0_base, 0.14),
            "strip_row_green": _blend_with_white(c_band1_base, 0.28),
            "panel_row_green": _blend_with_white(c_band1_base, 0.13),
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_wild = mcolors.to_hex(cmap(0.22))
        c_purch = mcolors.to_hex(cmap(0.55))
        c_cult = mcolors.to_hex(cmap(0.84))
        return {
            "wild": c_wild,
            "purchased": c_purch,
            "cultivated": c_cult,
            "wild_text": _darken(c_wild, 0.84),
            "purchased_text": _darken(c_purch, 0.88),
            "cultivated_text": _darken(c_cult, 0.80),
            "strip_row0": _blend_with_white(c_wild, 0.26),
            "panel_row0": _blend_with_white(c_wild, 0.12),
            "strip_row_green": _blend_with_white(c_cult, 0.28),
            "panel_row_green": _blend_with_white(c_cult, 0.13),
        }

    # Default: exact palette sampled from reference figure
    return {
        "wild": "#F47234",
        "purchased": "#D42029",
        "cultivated": "#E69C23",
        "wild_text": "#D9662A",
        "purchased_text": "#C62128",
        "cultivated_text": "#C8891E",
        "strip_row0": "#CDE0DE",
        "panel_row0": "#ECF2F2",
        "strip_row_green": "#C7E5CD",
        "panel_row_green": "#E2F0E3",
    }


def _sample_bezier_chain(segments: list[tuple], n_per_seg: int = 16) -> np.ndarray:
    """Sample a closed sequence of quadratic or linear segments into smooth polygon vertices."""
    pts = []
    for seg in segments:
        if len(seg) == 2:
            p0, p1 = np.array(seg[0], dtype=float), np.array(seg[1], dtype=float)
            t = np.linspace(0.0, 1.0, max(2, n_per_seg // 3), endpoint=False)[:, None]
            pts.append((1.0 - t) * p0 + t * p1)
        elif len(seg) == 3:
            p0, p1, p2 = (
                np.array(seg[0], dtype=float),
                np.array(seg[1], dtype=float),
                np.array(seg[2], dtype=float),
            )
            t = np.linspace(0.0, 1.0, n_per_seg, endpoint=False)[:, None]
            pts.append(((1.0 - t) ** 2) * p0 + 2.0 * (1.0 - t) * t * p1 + (t ** 2) * p2)
    return np.vstack(pts)


def _draw_money_bag(ax, cx: float, cy: float, w: float, h: float, zorder: int = 5) -> None:
    """Minimalist flat-illustrated income sack icon in data coords."""
    # Main pear-shaped sack body (pure smooth polygon, zero Curve3 artifacts)
    body_pts = _sample_bezier_chain(
        [
            ((cx - 0.16 * w, cy + 0.18 * h), (cx - 0.37 * w, cy - 0.02 * h), (cx - 0.43 * w, cy - 0.25 * h)),
            ((cx - 0.43 * w, cy - 0.25 * h), (cx - 0.46 * w, cy - 0.44 * h), (cx, cy - 0.46 * h)),
            ((cx, cy - 0.46 * h), (cx + 0.46 * w, cy - 0.44 * h), (cx + 0.43 * w, cy - 0.25 * h)),
            ((cx + 0.43 * w, cy - 0.25 * h), (cx + 0.37 * w, cy - 0.02 * h), (cx + 0.16 * w, cy + 0.18 * h)),
            ((cx + 0.16 * w, cy + 0.18 * h), (cx - 0.16 * w, cy + 0.18 * h)),
        ],
        n_per_seg=18,
    )
    ax.add_patch(
        Polygon(
            body_pts,
            closed=True,
            facecolor="#CFAF96",
            edgecolor="#8B6B52",
            linewidth=0.9,
            zorder=zorder,
        )
    )

    # Soft right-side shadow crescent inside body
    shadow_pts = _sample_bezier_chain(
        [
            ((cx + 0.10 * w, cy + 0.14 * h), (cx + 0.30 * w, cy - 0.08 * h), (cx + 0.24 * w, cy - 0.42 * h)),
            ((cx + 0.24 * w, cy - 0.42 * h), (cx + 0.43 * w, cy - 0.40 * h), (cx + 0.41 * w, cy - 0.24 * h)),
            ((cx + 0.41 * w, cy - 0.24 * h), (cx + 0.35 * w, cy - 0.02 * h), (cx + 0.15 * w, cy + 0.17 * h)),
            ((cx + 0.15 * w, cy + 0.17 * h), (cx + 0.10 * w, cy + 0.14 * h)),
        ],
        n_per_seg=14,
    )
    ax.add_patch(
        Polygon(
            shadow_pts,
            closed=True,
            facecolor="#B8957B",
            edgecolor="none",
            alpha=0.58,
            zorder=zorder + 0.1,
        )
    )

    # Ruffled top collar
    top_pts = _sample_bezier_chain(
        [
            ((cx - 0.14 * w, cy + 0.20 * h), (cx - 0.27 * w, cy + 0.36 * h)),
            ((cx - 0.27 * w, cy + 0.36 * h), (cx - 0.19 * w, cy + 0.46 * h), (cx - 0.09 * w, cy + 0.41 * h)),
            ((cx - 0.09 * w, cy + 0.41 * h), (cx + 0.02 * w, cy + 0.50 * h), (cx + 0.11 * w, cy + 0.41 * h)),
            ((cx + 0.11 * w, cy + 0.41 * h), (cx + 0.21 * w, cy + 0.46 * h), (cx + 0.26 * w, cy + 0.34 * h)),
            ((cx + 0.26 * w, cy + 0.34 * h), (cx + 0.14 * w, cy + 0.20 * h)),
            ((cx + 0.14 * w, cy + 0.20 * h), (cx - 0.14 * w, cy + 0.20 * h)),
        ],
        n_per_seg=10,
    )
    ax.add_patch(
        Polygon(
            top_pts,
            closed=True,
            facecolor="#D8BCA5",
            edgecolor="#8B6B52",
            linewidth=0.85,
            zorder=zorder + 0.2,
        )
    )

    # Crease lines at top
    ax.plot(
        [cx - 0.06 * w, cx - 0.10 * w],
        [cy + 0.22 * h, cy + 0.37 * h],
        color="#8B6B52",
        lw=0.65,
        zorder=zorder + 0.3,
    )
    ax.plot(
        [cx + 0.05 * w, cx + 0.09 * w],
        [cy + 0.22 * h, cy + 0.38 * h],
        color="#8B6B52",
        lw=0.65,
        zorder=zorder + 0.3,
    )

    # Cinched rope tie band
    tie = FancyBboxPatch(
        (cx - 0.17 * w, cy + 0.155 * h),
        0.34 * w,
        0.058 * h,
        boxstyle="round,pad=0.0,rounding_size=0.015",
        facecolor="#9C6E49",
        edgecolor="#6E492D",
        linewidth=0.7,
        zorder=zorder + 0.4,
    )
    ax.add_patch(tie)

    # Tiny crease lines on belly
    ax.plot(
        [cx - 0.26 * w, cx - 0.19 * w],
        [cy - 0.09 * h, cy - 0.30 * h],
        color="#96745A",
        lw=0.6,
        alpha=0.65,
        zorder=zorder + 0.3,
    )

    # Crisp vector currency symbol (¥) inside belly
    sy = cy - 0.14 * h
    sw = 0.095 * w
    sh = 0.125 * h
    col_sym = "#5D4029"
    ax.plot([cx - sw, cx, cx + sw], [sy + sh, sy + 0.05 * sh, sy + sh], color=col_sym, lw=1.1, solid_capstyle="round", zorder=zorder + 0.5)
    ax.plot([cx, cx], [sy + 0.05 * sh, sy - sh], color=col_sym, lw=1.1, solid_capstyle="round", zorder=zorder + 0.5)
    ax.plot([cx - sw * 0.9, cx + sw * 0.9], [sy + 0.02 * sh, sy + 0.02 * sh], color=col_sym, lw=0.95, solid_capstyle="round", zorder=zorder + 0.5)
    ax.plot([cx - sw * 0.9, cx + sw * 0.9], [sy - 0.38 * sh, sy - 0.38 * sh], color=col_sym, lw=0.95, solid_capstyle="round", zorder=zorder + 0.5)


def _draw_single_log(
    ax,
    x0: float,
    y0: float,
    length: float,
    angle_deg: float,
    rx: float,
    ry: float,
    bark_color: str,
    bark_dark: str,
    end_color: str,
    zorder: float,
) -> None:
    """Draw a cylindrical firewood log accounting for ax_strip physical aspect ratio."""
    ang = np.deg2rad(angle_deg)
    # Physical unit ratio: 1 x-unit = 3.35 y-units on ax_strip
    aspect_xy = 3.35
    dx = length * np.cos(ang)
    dy = length * np.sin(ang) * aspect_xy

    # Screen-perpendicular vector converted back to data coords
    ux = dx
    uy = dy / aspect_xy
    ulen = np.hypot(ux, uy) + 1e-12
    px_phys = -uy / ulen
    py_phys = ux / ulen
    nx = px_phys * (ry / aspect_xy)
    ny = py_phys * ry

    poly_pts = [
        (x0 + nx, y0 + ny),
        (x0 + dx + nx, y0 + dy + ny),
        (x0 + dx + rx * 0.72, y0 + dy + 0.16 * ry),
        (x0 + dx - nx, y0 + dy - ny),
        (x0 - nx, y0 - ny),
    ]
    ax.add_patch(
        Polygon(
            poly_pts,
            closed=True,
            facecolor=bark_color,
            edgecolor="#59321C",
            linewidth=0.65,
            zorder=zorder,
        )
    )

    # Lower shaded bark half
    shade_pts = [
        (x0, y0),
        (x0 + dx, y0 + dy),
        (x0 + dx - nx, y0 + dy - ny),
        (x0 - nx, y0 - ny),
    ]
    ax.add_patch(
        Polygon(
            shade_pts,
            closed=True,
            facecolor=bark_dark,
            edgecolor="none",
            alpha=0.38,
            zorder=zorder + 0.05,
        )
    )

    # Subtle bark grain streaks
    for frac in (0.38, -0.35):
        ax.plot(
            [x0 + 0.22 * dx + frac * nx, x0 + 0.78 * dx + frac * nx],
            [y0 + 0.22 * dy + frac * ny, y0 + 0.78 * dy + frac * ny],
            color="#4E2A16",
            lw=0.45,
            alpha=0.55,
            zorder=zorder + 0.08,
        )

    # Cut-face ellipse at left front end (round visually)
    end_cap = Ellipse(
        (x0, y0),
        width=2.0 * rx,
        height=2.0 * ry,
        angle=0.0,
        facecolor=end_color,
        edgecolor="#5E361E",
        linewidth=0.72,
        zorder=zorder + 0.12,
    )
    ax.add_patch(end_cap)

    # Inner growth ring
    ring = Ellipse(
        (x0, y0),
        width=1.08 * rx,
        height=1.08 * ry,
        angle=0.0,
        facecolor="none",
        edgecolor="#A87A50",
        linewidth=0.55,
        zorder=zorder + 0.15,
    )
    ax.add_patch(ring)

    # Tiny center pith dot
    pith = Ellipse(
        (x0, y0),
        width=0.32 * rx,
        height=0.32 * ry,
        angle=0.0,
        facecolor="#946842",
        edgecolor="none",
        alpha=0.7,
        zorder=zorder + 0.17,
    )
    ax.add_patch(pith)


def _draw_firewood(ax, cx: float, cy: float, w: float, h: float, zorder: int = 5) -> None:
    """Chubby stacked firewood bundle icon with round cut faces."""
    # Physical circle in ax_strip data coords: ry ≈ rx * 3.35
    rx = 0.020
    ry = rx * 3.35
    L = 0.122
    ang = 11.0

    # Back-to-front 3-tier pyramid stack matching reference
    logs = [
        # Top tier (1 front + 1 back right)
        (cx - 0.005, cy + 0.125, "#A86337", "#723D1E", "#E0C4A0", zorder + 0.0),
        (cx + 0.030, cy + 0.098, "#8E502A", "#5E3117", "#D4B48C", zorder + 0.1),
        # Middle tier (3 logs)
        (cx + 0.033, cy - 0.005, "#8B4D28", "#5C3016", "#D2B189", zorder + 0.3),
        (cx - 0.008, cy + 0.004, "#B06A3C", "#784121", "#E2C6A2", zorder + 0.5),
        (cx - 0.044, cy - 0.014, "#985730", "#653519", "#D7B890", zorder + 0.7),
        # Bottom tier (4 logs)
        (cx + 0.029, cy - 0.122, "#7C4222", "#512913", "#CEAE86", zorder + 0.9),
        (cx - 0.008, cy - 0.135, "#A96438", "#733E1F", "#DFC29D", zorder + 1.1),
        (cx - 0.043, cy - 0.135, "#8F502A", "#5F3117", "#D5B58E", zorder + 1.3),
        (cx - 0.076, cy - 0.110, "#B46E40", "#7D4422", "#E3C8A6", zorder + 1.5),
    ]
    for lx, ly, bc, bd, ec, zo in logs:
        _draw_single_log(ax, lx, ly, L, ang, rx, ry, bc, bd, ec, zo)


def _draw_mango(ax, cx: float, cy: float, w: float, h: float, zorder: int = 5) -> None:
    """Minimalist golden mango fruit with two green leaves (pure smooth Polygons)."""
    aspect_xy = 3.35

    def _pt(ux: float, uy: float) -> tuple[float, float]:
        # Scale physical circle/shape coords centered at (cx, cy)
        return (cx + ux * w, cy + uy * w * aspect_xy)

    # Woody stem curving up-left
    s0 = _pt(-0.02, 0.24)
    s1 = _pt(-0.10, 0.44)
    ax.plot([s0[0], s1[0]], [s0[1], s1[1]], color="#6E4E2E", lw=1.4, solid_capstyle="round", zorder=zorder)

    # Back leaf (slender, pointing left-up)
    leaf1 = _sample_bezier_chain(
        [
            (_pt(-0.08, 0.34), _pt(-0.34, 0.40), _pt(-0.56, 0.44)),
            (_pt(-0.56, 0.44), _pt(-0.34, 0.28), _pt(-0.08, 0.34)),
        ],
        n_per_seg=14,
    )
    ax.add_patch(
        Polygon(
            leaf1,
            closed=True,
            facecolor="#5B914B",
            edgecolor="#3E6B33",
            linewidth=0.45,
            zorder=zorder + 0.1,
        )
    )

    # Front leaf (darker olive, pointing upper-left)
    leaf2 = _sample_bezier_chain(
        [
            (_pt(-0.07, 0.35), _pt(-0.20, 0.56), _pt(-0.30, 0.72)),
            (_pt(-0.30, 0.72), _pt(-0.08, 0.54), _pt(-0.07, 0.35)),
        ],
        n_per_seg=14,
    )
    ax.add_patch(
        Polygon(
            leaf2,
            closed=True,
            facecolor="#3C7336",
            edgecolor="#2B5526",
            linewidth=0.45,
            zorder=zorder + 0.2,
        )
    )

    # Mango plump tilted teardrop body (parametric smooth closed curve)
    th = np.linspace(0.0, 2.0 * np.pi, 64, endpoint=True)
    # Teardrop/kidney curve in local frame before rotating ~24 deg counter-clockwise
    lx = 0.255 * np.cos(th) + 0.032 * np.sin(2.0 * th)
    ly = 0.335 * np.sin(th) - 0.028 * np.cos(th)
    ang = np.deg2rad(22.0)
    rx = lx * np.cos(ang) - ly * np.sin(ang)
    ry = lx * np.sin(ang) + ly * np.cos(ang) - 0.04
    body_pts = np.column_stack([cx + rx * w, cy + ry * w * aspect_xy])

    ax.add_patch(
        Polygon(
            body_pts,
            closed=True,
            facecolor="#F8BA2D",
            edgecolor="#D98F16",
            linewidth=0.55,
            zorder=zorder + 0.3,
        )
    )

    # Warm orange blush on lower-right cheek
    bx = (0.10 + 0.145 * np.cos(th)) * np.cos(ang) - (-0.06 + 0.21 * np.sin(th)) * np.sin(ang)
    by = (0.10 + 0.145 * np.cos(th)) * np.sin(ang) + (-0.06 + 0.21 * np.sin(th)) * np.cos(ang) - 0.04
    blush_pts = np.column_stack([cx + bx * w, cy + by * w * aspect_xy])
    ax.add_patch(
        Polygon(
            blush_pts,
            closed=True,
            facecolor="#F09420",
            edgecolor="none",
            alpha=0.52,
            zorder=zorder + 0.35,
        )
    )

    # Soft yellow highlight on upper-left cheek
    hx = (-0.08 + 0.075 * np.cos(th)) * np.cos(ang) - (0.05 + 0.14 * np.sin(th)) * np.sin(ang)
    hy = (-0.08 + 0.075 * np.cos(th)) * np.sin(ang) + (0.05 + 0.14 * np.sin(th)) * np.cos(ang) - 0.04
    hi_pts = np.column_stack([cx + hx * w, cy + hy * w * aspect_xy])
    ax.add_patch(
        Polygon(
            hi_pts,
            closed=True,
            facecolor="#FEE27F",
            edgecolor="none",
            alpha=0.62,
            zorder=zorder + 0.38,
        )
    )


def main() -> None:
    colors = _resolve_colors()

    # Exact reference aspect ratio: 3362 x 1976 (AR = 1.7014)
    fig = plt.figure(figsize=(13.6, 7.994), dpi=240, facecolor="#FFFFFF")

    # Normalized panel geometry directly matched to reference image
    x_strip_l = 0.047
    x_p1_l = 0.301
    p_w = 0.343
    gap = 0.011
    x_p2_l = x_p1_l + p_w + gap
    y_bot = 0.281
    p_h = 0.660

    ax_strip = fig.add_axes([x_strip_l, y_bot, x_p1_l - x_strip_l, p_h])
    ax1 = fig.add_axes([x_p1_l, y_bot, p_w, p_h])
    ax2 = fig.add_axes([x_p2_l, y_bot, p_w, p_h])
    ax_leg = fig.add_axes([x_strip_l, 0.006, (x_p2_l + p_w) - x_strip_l, 0.160])

    # Rows ordered top (i=0, y=4) to bottom (i=4, y=0)
    rows = [
        {
            "label": "燃料 + 收益",
            "icons": ("money", "wood"),
            "is_row0": True,
            "dry": {
                "wild": (0.000, -0.024, 0.022, None),
                "purchased": (-0.052, -0.122, 0.021, None),
                "cultivated": (0.049, -0.018, 0.118, None),
            },
            "wet": {
                "wild": (-0.039, -0.060, -0.018, "-0.04***"),
                "purchased": (-0.008, -0.078, 0.061, None),
                "cultivated": (0.051, -0.012, 0.116, None),
            },
        },
        {
            "label": "食物",
            "icons": ("mango",),
            "is_row0": False,
            "dry": {
                "wild": (0.000, -0.024, 0.024, None),
                "purchased": (-0.192, -0.256, -0.127, "-0.19***"),
                "cultivated": (0.181, 0.119, 0.244, "0.18***"),
            },
            "wet": {
                "wild": (-0.029, -0.049, -0.009, "-0.03**"),
                "purchased": (-0.091, -0.157, -0.029, "-0.09**"),
                "cultivated": (0.120, 0.057, 0.186, None),
            },
        },
        {
            "label": "食物 + 收益",
            "icons": ("mango", "money"),
            "is_row0": False,
            "dry": {
                "wild": (0.021, -0.008, 0.048, None),
                "purchased": (-0.252, -0.340, -0.165, "-0.25***"),
                "cultivated": (0.231, 0.148, 0.312, "0.23***"),
            },
            "wet": {
                "wild": (-0.021, -0.048, 0.006, "-0.02 +"),
                "purchased": (-0.039, -0.125, 0.046, None),
                "cultivated": (0.070, -0.016, 0.155, "0.12***"),
            },
        },
        {
            "label": "食物 + 燃料",
            "icons": ("mango", "wood"),
            "is_row0": False,
            "dry": {
                "wild": (0.000, -0.024, 0.021, None),
                "purchased": (-0.182, -0.245, -0.116, "-0.18***"),
                "cultivated": (0.172, 0.114, 0.237, "0.18***"),
            },
            "wet": {
                "wild": (-0.031, -0.051, -0.010, "-0.03**"),
                "purchased": (-0.048, -0.111, 0.017, None),
                "cultivated": (0.070, 0.012, 0.132, "0.07*"),
            },
        },
        {
            "label": "食物 + 燃料\n+ 收益",
            "icons": ("mango", "money", "wood"),
            "is_row0": False,
            "dry": {
                "wild": (0.008, -0.018, 0.029, None),
                "purchased": (-0.172, -0.244, -0.098, "-0.17***"),
                "cultivated": (0.160, 0.095, 0.228, "0.16***"),
            },
            "wet": {
                "wild": (-0.038, -0.058, -0.017, "-0.04***"),
                "purchased": (-0.009, -0.078, 0.055, None),
                "cultivated": (0.052, -0.011, 0.115, None),
            },
        },
    ]

    ylim = (-0.56, 4.56)
    band_half_h = 0.395
    series_offsets = {
        "wild": 0.185,
        "purchased": 0.0,
        "cultivated": -0.185,
    }
    xlim = (-0.388, 0.388)
    major_ticks = [-0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3]
    tick_labels = ["-0.3", "-0.2", "-0.1", "0", "0.1", "0.2", "0.3"]
    minor_ticks = [-0.35, -0.25, -0.15, -0.05, 0.05, 0.15, 0.25, 0.35]

    # Configure left label + icon strip
    ax_strip.set_xlim(0.0, 1.0)
    ax_strip.set_ylim(*ylim)
    ax_strip.set_facecolor("#FFFFFF")
    for sp in ax_strip.spines.values():
        sp.set_visible(False)
    ax_strip.set_xticks([])
    ax_strip.set_yticks([])

    # Left rotated vertical title
    fig.text(
        0.018,
        y_bot + p_h * 0.50,
        "按林木用途划分的农户分组",
        rotation=90,
        va="center",
        ha="center",
        fontsize=15.5,
        fontweight="normal",
        color="#1A1A1A",
    )

    for idx, row in enumerate(rows):
        yc = 4.0 - idx
        bg_strip = colors["strip_row0"] if row["is_row0"] else colors["strip_row_green"]
        ax_strip.add_patch(
            mpatches.Rectangle(
                (0.0, yc - band_half_h),
                1.0,
                2.0 * band_half_h,
                facecolor=bg_strip,
                edgecolor="none",
                zorder=1,
            )
        )
        ax_strip.text(
            0.042,
            yc,
            row["label"],
            va="center",
            ha="left",
            fontsize=14.2,
            color="#1D1D1D",
            linespacing=1.22,
            zorder=4,
        )

        # Icon placement aligned right-side of strip just like original (clean right margin before panel border)
        icons = row["icons"]
        if icons == ("money", "wood"):
            _draw_money_bag(ax_strip, 0.618, yc - 0.01, 0.160, 0.55, zorder=5)
            _draw_firewood(ax_strip, 0.805, yc + 0.01, 0.255, 0.44, zorder=5)
        elif icons == ("mango",):
            _draw_mango(ax_strip, 0.820, yc - 0.02, 0.145, 0.48, zorder=5)
        elif icons == ("mango", "money"):
            _draw_mango(ax_strip, 0.680, yc - 0.02, 0.145, 0.48, zorder=5)
            _draw_money_bag(ax_strip, 0.855, yc - 0.01, 0.160, 0.55, zorder=5)
        elif icons == ("mango", "wood"):
            _draw_mango(ax_strip, 0.605, yc - 0.02, 0.145, 0.48, zorder=5)
            _draw_firewood(ax_strip, 0.805, yc + 0.01, 0.255, 0.44, zorder=5)
        elif icons == ("mango", "money", "wood"):
            _draw_mango(ax_strip, 0.478, yc - 0.02, 0.145, 0.48, zorder=5)
            _draw_money_bag(ax_strip, 0.625, yc - 0.01, 0.160, 0.55, zorder=5)
            _draw_firewood(ax_strip, 0.805, yc + 0.01, 0.255, 0.44, zorder=5)

    # Draw both forest plot panels
    panel_specs = [
        (ax1, "dry", "旱季"),
        (ax2, "wet", "雨季"),
    ]

    for ax, season_key, title in panel_specs:
        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_facecolor("#FFFFFF")

        # Horizontal alternating pastel bands
        for idx, row in enumerate(rows):
            yc = 4.0 - idx
            bg_panel = colors["panel_row0"] if row["is_row0"] else colors["panel_row_green"]
            ax.add_patch(
                mpatches.Rectangle(
                    (xlim[0], yc - band_half_h),
                    xlim[1] - xlim[0],
                    2.0 * band_half_h,
                    facecolor=bg_panel,
                    edgecolor="none",
                    zorder=0.5,
                )
            )
            # Subtle horizontal gridlines aligned with the 3 series
            for off in (series_offsets["wild"], series_offsets["purchased"], series_offsets["cultivated"]):
                ax.axhline(
                    yc + off,
                    color="#E8ECE9" if not row["is_row0"] else "#E6ECEC",
                    linewidth=0.65,
                    zorder=1.0,
                )

        # Vertical gridlines (major & minor)
        for mx in minor_ticks:
            ax.axvline(mx, color="#EAECEB", linewidth=0.6, zorder=1.1)
        for gx in major_ticks:
            if abs(gx) > 1e-6:
                ax.axvline(gx, color="#D8DDD9", linewidth=0.8, zorder=1.2)

        # Reference vertical dashed line at x = 0
        ax.axvline(0.0, color="#4F4F4F", linestyle=(0, (4.2, 3.0)), linewidth=1.05, zorder=2.2)

        # Plot point estimates and 95% CIs
        for idx, row in enumerate(rows):
            yc = 4.0 - idx
            season_data = row[season_key]
            for sk in ("wild", "purchased", "cultivated"):
                est, lo, hi, lbl = season_data[sk]
                yp = yc + series_offsets[sk]
                c_line = colors[sk]
                c_txt = colors[f"{sk}_text"]

                ax.plot([lo, hi], [yp, yp], color=c_line, linewidth=2.35, solid_capstyle="butt", zorder=3.5)
                ax.scatter(
                    [est],
                    [yp],
                    s=46,
                    facecolor="#FFFFFF",
                    edgecolor=c_line,
                    linewidth=2.0,
                    zorder=4.2,
                )

                if lbl is not None:
                    # Match exact label offset of reference figure (keep clear of borders and zero line)
                    if season_key == "dry" and idx == 2 and sk == "cultivated":
                        tx, ty, ha, va = 0.278, yp + 0.135, "left", "center"
                    elif season_key == "dry" and idx == 4 and sk == "purchased":
                        tx, ty, ha, va = -0.009, yp + 0.005, "right", "center"
                    elif season_key == "wet" and idx == 1 and sk == "purchased":
                        tx, ty, ha, va = hi + 0.036, yp + 0.005, "left", "center"
                    elif season_key == "wet" and idx == 0 and sk == "wild":
                        tx, ty, ha, va = 0.010, yp + 0.005, "left", "center"
                    elif season_key == "wet" and idx == 1 and sk == "wild":
                        tx, ty, ha, va = 0.010, yp + 0.005, "left", "center"
                    elif season_key == "wet" and idx == 2 and sk == "wild":
                        tx, ty, ha, va = 0.018, yp + 0.005, "left", "center"
                    elif season_key == "wet" and idx == 3 and sk == "wild":
                        tx, ty, ha, va = 0.009, yp + 0.005, "left", "center"
                    elif season_key == "wet" and idx == 4 and sk == "wild":
                        tx, ty, ha, va = 0.009, yp + 0.005, "left", "center"
                    else:
                        tx, ty, ha, va = hi + 0.014, yp + 0.003, "left", "center"

                    ax.text(
                        tx,
                        ty,
                        lbl,
                        color=c_txt,
                        fontsize=10.2,
                        fontweight="medium",
                        ha=ha,
                        va=va,
                        zorder=5.0,
                    )

        # Panel titles
        ax.set_title(title, fontsize=17.5, fontweight="normal", color="#1A1A1A", pad=12)

        # Clean spines & ticks
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_edgecolor("#4A4A4A")
            sp.set_linewidth(0.95)
            sp.set_zorder(6.0)

        ax.set_xticks(major_ticks)
        ax.set_xticklabels(tick_labels, fontsize=12.0, color="#1F1F1F")
        ax.tick_params(axis="x", length=3.5, width=0.8, color="#4A4A4A", pad=5)
        ax.set_yticks([])

    # Shared x-axis label centered beneath both panels
    fig.text(
        0.5 * (x_p1_l + x_p2_l + p_w),
        0.214,
        "系数估计值及 95% 置信区间",
        ha="center",
        va="center",
        fontsize=17.0,
        fontweight="normal",
        color="#1A1A1A",
    )

    # Bottom framed legend box
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.set_facecolor("#FFFFFF")
    ax_leg.set_xticks([])
    ax_leg.set_yticks([])
    for sp in ax_leg.spines.values():
        sp.set_visible(True)
        sp.set_edgecolor("#4A4A4A")
        sp.set_linewidth(0.95)

    # Top row inside legend box: label + 3 large colored circles with labels
    y_row_leg = 0.655
    ax_leg.text(
        0.255,
        y_row_leg,
        "食物来源：",
        ha="center",
        va="center",
        fontsize=16.0,
        color="#1A1A1A",
    )

    leg_items = [
        (0.352, colors["wild"], "野生"),
        (0.506, colors["purchased"], "购买"),
        (0.676, colors["cultivated"], "种植"),
    ]
    for cx_dot, dot_color, dot_label in leg_items:
        ax_leg.scatter(
            [cx_dot],
            [y_row_leg],
            s=760,
            color=dot_color,
            edgecolor="none",
            zorder=3,
        )
        ax_leg.text(
            cx_dot + 0.030,
            y_row_leg,
            dot_label,
            ha="left",
            va="center",
            fontsize=16.0,
            color="#1A1A1A",
        )

    # Bottom subtitle inside legend box
    ax_leg.text(
        0.50,
        0.245,
        "各类来源占每日食物消费条目的比例（%）",
        ha="center",
        va="center",
        fontsize=14.0,
        color="#2B2B2B",
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Fixed canvas dimensions matching reference AR strictly
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
