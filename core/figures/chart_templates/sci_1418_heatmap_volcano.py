import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
    Wedge,
)
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch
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


def _mix(hex_a: str, hex_b: str, t: float) -> str:
    ca = np.array(mcolors.to_rgb(hex_a))
    cb = np.array(mcolors.to_rgb(hex_b))
    c = np.clip((1.0 - t) * ca + t * cb, 0.0, 1.0)
    return mcolors.to_hex(c)


def _get_theme():
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        pal = [mcolors.to_hex(cm(v)) for v in (0.18, 0.78, 0.42, 0.62, 0.30, 0.88)]
        return {
            "recolor": True,
            "primary": pal[0],
            "secondary": pal[1],
            "accent_warm": pal[2],
            "blue_sig": pal[3],
            "dark_teal": _mix(pal[0], "#111820", 0.35),
            "grey_pt": _mix(pal[4], "#9FA5A8", 0.45),
            "grey_bar": _mix(pal[4], "#C6CACE", 0.50),
            "thresh": _mix(pal[5], "#A33B2E", 0.30),
            "bg_cool": _mix(pal[0], "#FFFFFF", 0.80),
            "bg_warm": _mix(pal[1], "#FFFFFF", 0.82),
            "bg_mint": _mix(pal[2], "#FFFFFF", 0.80),
            "bg_sig": _mix(pal[0], "#FFFFFF", 0.82),
            "bg_inset_l": _mix(pal[0], "#FFFFFF", 0.74),
            "bg_inset_r": _mix(pal[2], "#FFFFFF", 0.74),
            "panel_a_l": _mix(pal[0], "#FFFFFF", 0.72),
            "panel_a_r": _mix(pal[1], "#FFFFFF", 0.72),
            "organ_a": _mix(pal[1], "#FFFFFF", 0.25),
            "organ_b": _mix(pal[5], "#1E1E1E", 0.10),
            "organ_c": _mix(pal[3], "#FFFFFF", 0.45),
            "ion": pal[0],
            "cys": pal[2],
            "surface_cool": _mix(pal[0], "#E5ECEA", 0.40),
            "surface_blue": _mix(pal[3], "#C8D6E0", 0.35),
            "surface_dark": _mix(pal[4], "#4A5255", 0.35),
            "surface_burg": _mix(pal[5], "#4A2A2D", 0.25),
            "ribbon": _mix(pal[0], "#5C686E", 0.45),
        }
    if recolor:
        raw = list(get_palette("auto"))
        if len(raw) < 6:
            raw = (raw * 6)[:6]
        return {
            "recolor": True,
            "primary": raw[0],
            "secondary": raw[1],
            "accent_warm": raw[2],
            "blue_sig": raw[3],
            "dark_teal": _mix(raw[0], "#0F1B24", 0.32),
            "grey_pt": _mix(raw[4], "#A5A8A8", 0.55),
            "grey_bar": _mix(raw[4], "#CFD3D6", 0.55),
            "thresh": raw[1],
            "bg_cool": _mix(raw[0], "#FFFFFF", 0.78),
            "bg_warm": _mix(raw[1], "#FFFFFF", 0.80),
            "bg_mint": _mix(raw[2], "#FFFFFF", 0.78),
            "bg_sig": _mix(raw[0], "#FFFFFF", 0.80),
            "bg_inset_l": _mix(raw[0], "#FFFFFF", 0.72),
            "bg_inset_r": _mix(raw[2], "#FFFFFF", 0.72),
            "panel_a_l": _mix(raw[0], "#FFFFFF", 0.70),
            "panel_a_r": _mix(raw[1], "#FFFFFF", 0.70),
            "organ_a": _mix(raw[1], "#FFFFFF", 0.22),
            "organ_b": raw[5],
            "organ_c": _mix(raw[3], "#FFFFFF", 0.42),
            "ion": raw[0],
            "cys": raw[2],
            "surface_cool": _mix(raw[0], "#E4ECEB", 0.38),
            "surface_blue": _mix(raw[3], "#BCD1E2", 0.35),
            "surface_dark": _mix(raw[4], "#4E575B", 0.35),
            "surface_burg": _mix(raw[5], "#4F262A", 0.25),
            "ribbon": _mix(raw[3], "#4F5A62", 0.40),
        }
    return {
        "recolor": False,
        "primary": "#168488",
        "secondary": "#985532",
        "accent_warm": "#E59A38",
        "blue_sig": "#145A9E",
        "dark_teal": "#12606B",
        "grey_pt": "#A5A8A8",
        "grey_bar": "#C2C6C8",
        "thresh": "#9B2C22",
        "bg_cool": "#DDE8F1",
        "bg_warm": "#F8E5D3",
        "bg_mint": "#D6ECE9",
        "bg_sig": "#E2ECF5",
        "bg_inset_l": "#DAE7F0",
        "bg_inset_r": "#D4E6E8",
        "panel_a_l": "#DBE8EF",
        "panel_a_r": "#F9E7D5",
        "organ_a": "#E7A5B1",
        "organ_b": "#A93B2C",
        "organ_c": "#CBB6CA",
        "ion": "#19858A",
        "cys": "#E7C547",
        "surface_cool": "#DCE7DF",
        "surface_blue": "#5A95BD",
        "surface_dark": "#6E7375",
        "surface_burg": "#6E3538",
        "ribbon": "#6E777C",
    }


def _draw_surface_blob(ax, cx, cy, rx, ry, base_col, seed=0, n_lobes=24, alpha=1.0, z=3):
    rng = np.random.default_rng(seed)
    dark = _mix(base_col, "#182026", 0.42)
    mid_d = _mix(base_col, "#20282E", 0.18)
    light = _mix(base_col, "#FFFFFF", 0.42)
    spec = _mix(base_col, "#FFFFFF", 0.68)

    pts = []
    for i in range(n_lobes):
        ang = 2 * np.pi * i / n_lobes + rng.uniform(-0.18, 0.18)
        rr = rng.uniform(0.40, 0.85)
        px = cx + rx * rr * np.cos(ang)
        py = cy + ry * rr * np.sin(ang)
        lr = rng.uniform(0.28, 0.50)
        pts.append((px, py, rx * lr, ry * lr, rng.uniform(0, 180)))

    # Outer dark ambient shell
    for px, py, w, h, rot in pts:
        ax.add_patch(
            Ellipse(
                (px, py),
                w * 1.18,
                h * 1.18,
                angle=rot,
                facecolor=dark,
                edgecolor="none",
                alpha=0.88 * alpha,
                zorder=z,
            )
        )
    # Interior fill clusters
    for i in range(16):
        ang = rng.uniform(0, 2 * np.pi)
        rr = rng.uniform(0.0, 0.55)
        px = cx + rx * rr * np.cos(ang)
        py = cy + ry * rr * np.sin(ang)
        w = rx * rng.uniform(0.32, 0.58)
        h = ry * rng.uniform(0.32, 0.58)
        col = mid_d if py < cy else base_col
        ax.add_patch(
            Ellipse(
                (px, py),
                w,
                h,
                angle=rng.uniform(0, 180),
                facecolor=col,
                edgecolor="none",
                alpha=alpha,
                zorder=z + 0.2,
            )
        )
    for px, py, w, h, rot in pts:
        col = base_col if py >= cy - 0.15 * ry else mid_d
        ax.add_patch(
            Ellipse(
                (px, py),
                w * 1.0,
                h * 1.0,
                angle=rot,
                facecolor=col,
                edgecolor="none",
                alpha=alpha,
                zorder=z + 0.3,
            )
        )
    # Highlight top-left lobes
    for px, py, w, h, rot in pts:
        if (py - cy) / max(ry, 1e-6) > 0.05 or (px - cx) / max(rx, 1e-6) < -0.15:
            ax.add_patch(
                Ellipse(
                    (px - w * 0.08, py + h * 0.08),
                    w * 0.62,
                    h * 0.58,
                    angle=rot,
                    facecolor=light,
                    edgecolor="none",
                    alpha=0.58 * alpha,
                    zorder=z + 0.5,
                )
            )
    ax.add_patch(
        Ellipse(
            (cx - rx * 0.18, cy + ry * 0.26),
            rx * 0.52,
            ry * 0.42,
            angle=20,
            facecolor=spec,
            edgecolor="none",
            alpha=0.45 * alpha,
            zorder=z + 0.7,
        )
    )


def _draw_ribbon_arch(
    ax,
    cx,
    cy,
    scale=1.0,
    tilt=0.0,
    ribbon_col="#6F787E",
    ion_col="#19858A",
    cys_col="#E7C547",
    show_ion=True,
    bound=True,
    open_gap=False,
    cys_open=False,
    z=5,
):
    """Draw a stylized 3D folded helical ribbon motif with coordination ion."""
    dark_r = _mix(ribbon_col, "#1A2024", 0.38)
    light_r = _mix(ribbon_col, "#FFFFFF", 0.42)
    gold_c = cys_col
    s = scale

    # Helper to rotate around (cx, cy)
    ct, st = np.cos(np.deg2rad(tilt)), np.sin(np.deg2rad(tilt))

    def tf(x, y):
        dx, dy = x * s, y * s
        return cx + dx * ct - dy * st, cy + dx * st + dy * ct

    if open_gap:
        # Unfolded / separated loops
        for sign in (-1, 1):
            t = np.linspace(0, 1, 28)
            xs = sign * (0.28 + 0.55 * t) + 0.14 * np.sin(t * 2.8 * np.pi)
            ys = -0.35 + 0.85 * t + 0.10 * np.cos(t * 3.0 * np.pi)
            px, py = zip(*(tf(xv, yv) for xv, yv in zip(xs, ys)))
            ax.plot(px, py, color=dark_r, lw=5.8 * s, solid_capstyle="round", zorder=z)
            ax.plot(px, py, color=ribbon_col, lw=4.0 * s, solid_capstyle="round", zorder=z + 0.1)
            ax.plot(px, py, color=light_r, lw=1.5 * s, solid_capstyle="round", zorder=z + 0.2)
            # Yellow sulfur tip dot
            tx, ty = tf(xs[10], ys[10])
            ax.add_patch(
                Circle((tx, ty), 0.11 * s, facecolor=gold_c, edgecolor="#443811", lw=0.6, zorder=z + 0.6)
            )
            tx2, ty2 = tf(xs[18], ys[18])
            ax.add_patch(
                Circle((tx2, ty2), 0.10 * s, facecolor=gold_c, edgecolor="#443811", lw=0.6, zorder=z + 0.6)
            )
        return

    # Back coil strand
    t = np.linspace(0, 2.2 * np.pi, 50)
    bx = -0.42 + 0.18 * np.cos(t) + 0.08 * t
    by = -0.25 + 0.42 * np.sin(t * 0.65) + 0.08 * np.cos(t)
    px, py = zip(*(tf(xv, yv) for xv, yv in zip(bx, by)))
    ax.plot(px, py, color=dark_r, lw=6.5 * s, solid_capstyle="round", zorder=z)
    ax.plot(px, py, color=_mix(ribbon_col, "#FFFFFF", 0.10), lw=4.6 * s, solid_capstyle="round", zorder=z + 0.1)
    ax.plot(px, py, color=light_r, lw=1.8 * s, solid_capstyle="round", zorder=z + 0.2)

    # Right helical curl
    t2 = np.linspace(0, 1.9 * np.pi, 45)
    rx = 0.25 + 0.34 * np.sin(t2 * 0.55) + 0.16 * np.cos(t2 * 1.4)
    ry = -0.28 + 0.58 * np.sin(t2 * 0.5) + 0.10 * np.sin(t2 * 2.0)
    px2, py2 = zip(*(tf(xv, yv) for xv, yv in zip(rx, ry)))
    ax.plot(px2, py2, color=dark_r, lw=6.8 * s, solid_capstyle="round", zorder=z + 0.3)
    ax.plot(px2, py2, color=ribbon_col, lw=4.8 * s, solid_capstyle="round", zorder=z + 0.4)
    ax.plot(px2, py2, color=light_r, lw=1.8 * s, solid_capstyle="round", zorder=z + 0.5)

    # Coordination anchor dots
    anchors = [(-0.22, -0.05), (0.04, 0.22), (0.28, -0.02), (0.08, -0.28)]
    if cys_open:
        anchors = [(-0.34, 0.08), (-0.08, 0.32), (0.34, 0.10), (0.18, -0.32)]
    for ax_x, ax_y in anchors:
        pxa, pya = tf(ax_x, ax_y)
        ax.add_patch(
            Circle((pxa, pya), 0.105 * s, facecolor=gold_c, edgecolor="#3F3412", lw=0.65, zorder=z + 0.9)
        )
        ax.add_patch(
            Circle((pxa - 0.025 * s, pya + 0.028 * s), 0.032 * s, facecolor="#FFF6C4", edgecolor="none", zorder=z + 1.0)
        )

    if show_ion and bound:
        ix, iy = tf(0.04, -0.02)
        ax.add_patch(
            Circle((ix, iy), 0.175 * s, facecolor=_mix(ion_col, "#0B2E30", 0.30), edgecolor="#12383A", lw=0.6, zorder=z + 1.1)
        )
        ax.add_patch(
            Circle((ix, iy), 0.155 * s, facecolor=ion_col, edgecolor="none", zorder=z + 1.15)
        )
        ax.add_patch(
            Circle((ix - 0.048 * s, iy + 0.050 * s), 0.052 * s, facecolor=_mix(ion_col, "#FFFFFF", 0.72), edgecolor="none", zorder=z + 1.2)
        )


def _draw_sphere_ion(ax, cx, cy, r, col="#19858A", z=7):
    ax.add_patch(Circle((cx, cy), r, facecolor=_mix(col, "#082428", 0.35), edgecolor="#102C30", lw=0.55, zorder=z))
    ax.add_patch(Circle((cx - r * 0.06, cy + r * 0.06), r * 0.84, facecolor=col, edgecolor="none", zorder=z + 0.1))
    ax.add_patch(Circle((cx - r * 0.28, cy + r * 0.30), r * 0.30, facecolor=_mix(col, "#FFFFFF", 0.72), edgecolor="none", zorder=z + 0.2))


def _draw_petri_icon(ax, cx, cy, r, liquid_col="#E7A5B1", z=5):
    ax.add_patch(Ellipse((cx, cy - r * 0.22), r * 2.15, r * 0.78, facecolor="#CBD2D6", edgecolor="#7B848A", lw=0.7, zorder=z))
    ax.add_patch(Ellipse((cx, cy - r * 0.14), r * 1.98, r * 0.62, facecolor=liquid_col, edgecolor="#B97B86", lw=0.5, zorder=z + 0.1))
    ax.add_patch(Ellipse((cx, cy - r * 0.02), r * 2.12, r * 0.72, facecolor="#F5F7F9", edgecolor="#8F989E", lw=0.65, alpha=0.55, zorder=z + 0.2))
    ax.add_patch(Ellipse((cx - r * 0.35, cy + r * 0.04), r * 0.65, r * 0.15, angle=-8, facecolor="#FFFFFF", edgecolor="none", alpha=0.65, zorder=z + 0.3))


def _draw_module_b_icon(ax, cx, cy, s, col="#A93B2C", z=5):
    # Stylized dual-lobed geometric terracotta module
    dark = _mix(col, "#240B07", 0.35)
    light = _mix(col, "#FFFFFF", 0.30)
    verts_l = [
        (cx - 0.95 * s, cy + 0.15 * s),
        (cx - 0.65 * s, cy + 0.58 * s),
        (cx + 0.20 * s, cy + 0.55 * s),
        (cx + 0.95 * s, cy + 0.35 * s),
        (cx + 0.55 * s, cy - 0.05 * s),
        (cx - 0.12 * s, cy - 0.55 * s),
        (cx - 0.85 * s, cy - 0.48 * s),
    ]
    ax.add_patch(Polygon(verts_l, closed=True, facecolor=col, edgecolor=dark, lw=0.8, zorder=z))
    ax.add_patch(Polygon([(cx - 0.65 * s, cy + 0.22 * s), (cx - 0.25 * s, cy + 0.48 * s), (cx + 0.38 * s, cy + 0.38 * s), (cx - 0.15 * s, cy + 0.08 * s)], closed=True, facecolor=light, edgecolor="none", alpha=0.42, zorder=z + 0.1))


def _draw_tile_cluster(ax, cx, cy, s, col="#9A8179", z=5):
    coords = [
        (0, 0), (-0.42, 0.22), (0.42, 0.22), (-0.42, -0.22), (0.42, -0.22),
        (0, 0.46), (0, -0.46), (-0.82, 0), (0.82, 0),
    ]
    for dx, dy in coords:
        ax.add_patch(Ellipse((cx + dx * s, cy + dy * s), 0.38 * s, 0.34 * s, facecolor=_mix(col, "#FFFFFF", 0.28), edgecolor=_mix(col, "#221815", 0.4), lw=0.65, zorder=z))
        ax.add_patch(Circle((cx + dx * s, cy + dy * s), 0.08 * s, facecolor=_mix(col, "#33221D", 0.35), edgecolor="none", zorder=z + 0.1))


def _draw_reservoir_icon(ax, cx, cy, s, col="#CBB6CA", z=5):
    dark = _mix(col, "#3C2D3B", 0.35)
    light = _mix(col, "#FFFFFF", 0.45)
    # Central soft funnel/shield
    ax.add_patch(Ellipse((cx, cy + 0.10 * s), 1.05 * s, 0.88 * s, facecolor=col, edgecolor=dark, lw=0.7, zorder=z))
    ax.add_patch(Polygon([(cx - 0.16 * s, cy - 0.15 * s), (cx + 0.16 * s, cy - 0.15 * s), (cx + 0.12 * s, cy - 0.65 * s), (cx - 0.12 * s, cy - 0.65 * s)], closed=True, facecolor=col, edgecolor=dark, lw=0.6, zorder=z))
    ax.add_patch(Ellipse((cx - 0.18 * s, cy + 0.28 * s), 0.35 * s, 0.24 * s, angle=20, facecolor=light, edgecolor="none", alpha=0.6, zorder=z + 0.1))


def _draw_network_nodes(ax, cx, cy, s, col="#BA9E90", z=5):
    pts = [
        (-0.55, 0.25), (0.05, 0.38), (0.62, 0.18), (-0.42, -0.25),
        (0.20, -0.10), (0.65, -0.32), (-0.12, -0.42),
    ]
    for dx, dy in pts:
        ang = np.arctan2(dy, dx) * 180 / np.pi
        ax.add_patch(Ellipse((cx + dx * s, cy + dy * s), 0.48 * s, 0.16 * s, angle=ang * 0.6, facecolor=_mix(col, "#FFFFFF", 0.28), edgecolor=_mix(col, "#2D211B", 0.45), lw=0.55, zorder=z))
        ax.add_patch(Circle((cx + dx * s, cy + dy * s), 0.055 * s, facecolor="#4A352D", edgecolor="none", zorder=z + 0.1))


def _draw_spectrometer(ax, x, y, w, h, accent="#19858A", z=5):
    # Main tower chassis
    ax.add_patch(FancyBboxPatch((x + 0.34 * w, y + 0.04 * h), 0.60 * w, 0.88 * h, boxstyle="round,pad=0.008,rounding_size=0.025", facecolor="#394047", edgecolor="#1E2328", lw=0.8, zorder=z))
    # Top silver hood
    ax.add_patch(FancyBboxPatch((x + 0.36 * w, y + 0.62 * h), 0.56 * w, 0.28 * h, boxstyle="round,pad=0.005,rounding_size=0.015", facecolor="#4D565F", edgecolor="#22272C", lw=0.6, zorder=z + 0.1))
    # Front glass/panel band
    ax.add_patch(Rectangle((x + 0.40 * w, y + 0.40 * h), 0.48 * w, 0.18 * h, facecolor="#24292E", edgecolor="#606970", lw=0.5, zorder=z + 0.2))
    ax.add_patch(Rectangle((x + 0.42 * w, y + 0.44 * h), 0.16 * w, 0.09 * h, facecolor=accent, edgecolor="none", alpha=0.85, zorder=z + 0.3))
    # Left metallic sample module
    ax.add_patch(FancyBboxPatch((x + 0.08 * w, y + 0.12 * h), 0.24 * w, 0.66 * h, boxstyle="round,pad=0.004,rounding_size=0.015", facecolor="#C8CFD4", edgecolor="#5E666C", lw=0.7, zorder=z))
    ax.add_patch(Rectangle((x + 0.11 * w, y + 0.38 * h), 0.18 * w, 0.22 * h, facecolor="#2D3338", edgecolor="#555E65", lw=0.5, zorder=z + 0.1))
    ax.add_patch(Circle((x + 0.20 * w, y + 0.24 * h), 0.042 * w, facecolor="#78828A", edgecolor="#383E42", lw=0.6, zorder=z + 0.2))
    # Monitor on left-top edge
    ax.add_patch(Polygon([(x + 0.00 * w, y + 0.55 * h), (x + 0.07 * w, y + 0.52 * h), (x + 0.07 * w, y + 0.72 * h), (x + 0.00 * w, y + 0.75 * h)], closed=True, facecolor="#2C3238", edgecolor="#161A1E", lw=0.6, zorder=z + 0.3))
    ax.add_patch(Polygon([(x + 0.008 * w, y + 0.57 * h), (x + 0.062 * w, y + 0.545 * h), (x + 0.062 * w, y + 0.70 * h), (x + 0.008 * w, y + 0.725 * h)], closed=True, facecolor="#DCE7EE", edgecolor="none", zorder=z + 0.4))
    # Decorative gold/silver side tube
    ax.plot([x + 0.32 * w, x + 0.36 * w], [y + 0.50 * h, y + 0.50 * h], color="#1D2226", lw=2.2, zorder=z + 0.2)
    ax.plot([x + 0.38 * w, x + 0.58 * w], [y + 0.70 * h, y + 0.70 * h], color="#707980", lw=1.2, zorder=z + 0.3)
    # Side gold/warm bezel stripe on main chassis
    ax.add_patch(Rectangle((x + 0.90 * w, y + 0.10 * h), 0.04 * w, 0.74 * h, facecolor="#C2A378", edgecolor="none", alpha=0.65, zorder=z + 0.2))


def _make_volcano_data(rng, n_bg, n_sig, side="right", max_y=10.0, max_x=5.5, p_only=False):
    # Tall crisp central neutral plume matching Cell volcano density
    bg_x = rng.normal(0.0, 0.30, n_bg)
    bg_y = rng.exponential(max_y * 0.19, n_bg)
    n_mid = n_bg // 3
    mid_x = rng.normal(0.0, 0.62, n_mid)
    mid_y = rng.exponential(max_y * 0.11, n_mid)
    n_wing = n_bg // 4
    wing_x = rng.normal(0.0, 1.15, n_wing)
    wing_y = rng.exponential(max_y * 0.06, n_wing)
    bg_x = np.concatenate([bg_x, mid_x, wing_x])
    bg_y = np.concatenate([bg_y, mid_y, wing_y])
    mask_bg = (np.abs(bg_x) <= max_x * 0.90) & (bg_y <= max_y * 0.85)
    bg_x, bg_y = bg_x[mask_bg], bg_y[mask_bg]

    # Remove points from strong sig quadrant so colors separate cleanly
    if side == "right":
        keep = ~((bg_x > 0.5) & (bg_y > 1.30))
    else:
        keep = ~((bg_x < -0.5) & (bg_y > 1.30))
    bg_x, bg_y = bg_x[keep], bg_y[keep]

    # Significant flare points with higher density near threshold + sweeping wing
    t = rng.beta(1.35, 2.5, n_sig)
    if side == "right":
        sx = 0.52 + t * (max_x * 0.72)
    else:
        sx = -0.52 - t * (max_x * 0.66)
    sy = 1.32 + (rng.gamma(1.5, 1.05, n_sig) * (0.26 + 0.74 * t) * (max_y / 6.4))
    sy = np.clip(sy, 1.32, max_y * 0.93)
    if p_only:
        is_adj = np.zeros(n_sig, dtype=bool)
    else:
        adj_prob = np.clip((sy - 1.35) / (0.24 * max_y), 0.18, 0.97)
        is_adj = rng.random(n_sig) < adj_prob
    return bg_x, bg_y, sx, sy, is_adj


def build_figure() -> plt.Figure:
    th = _get_theme()
    fig = plt.figure(figsize=(11.25, 13.96), facecolor="#FFFFFF")

    # Background artist canvas covering full figure for Panels A, B, D, and Panel E callouts
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])

    # =========================================================================
    # PANEL A: Feature Node Response Classification (top left)
    # =========================================================================
    ax_bg.text(0.008, 0.993, "A", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    pa_x, pa_y, pa_w, pa_h = 0.024, 0.794, 0.464, 0.194
    ax_a = fig.add_axes([pa_x, pa_y, pa_w, pa_h])
    ax_a.set_xlim(0.0, 10.0)
    ax_a.set_ylim(0.0, 4.1)
    ax_a.set_xticks([])
    ax_a.set_yticks([])

    # Horizontal gradient background (cool left -> warm right)
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    cmap_a = mcolors.LinearSegmentedColormap.from_list(
        "panel_a_bg", [th["panel_a_l"], "#F3F5F4", th["panel_a_r"]]
    )
    ax_a.imshow(grad, extent=[0, 10, 0, 4.1], aspect="auto", cmap=cmap_a, zorder=0)
    for sp in ax_a.spines.values():
        sp.set_edgecolor("#222222")
        sp.set_linewidth(1.1)

    # Dashed divider between Constitutive and Inducible
    ax_a.plot([3.32, 3.32], [0.0, 4.1], color="#222222", lw=1.2, ls=(0, (4, 3)), zorder=2)

    # Top centered title box
    title_box = FancyBboxPatch(
        (3.05, 3.55), 3.90, 0.46,
        boxstyle="round,pad=0.04,rounding_size=0.06",
        facecolor="#FFFFFF", edgecolor="#222222", lw=1.1, zorder=8
    )
    ax_a.add_patch(title_box)
    ax_a.text(5.00, 3.78, "特征节点响应分类", fontsize=11.0, fontweight="bold", ha="center", va="center", color="#111111", zorder=9)

    # Sub-headers left & right
    ax_a.text(1.62, 3.42, "稳态\n结构型", fontsize=11.0, fontweight="bold", ha="center", va="center", color="#111111", linespacing=1.08, zorder=8)
    ax_a.text(8.42, 3.42, "诱导\n调控型", fontsize=11.0, fontweight="bold", ha="center", va="center", color="#111111", linespacing=1.08, zorder=8)

    # Left-top: 结构锚定态 (Zinc Finger)
    _draw_surface_blob(ax_a, 1.30, 2.38, 0.92, 0.78, th["surface_cool"], seed=11, n_lobes=28, alpha=0.92, z=3)
    _draw_ribbon_arch(ax_a, 1.40, 2.36, scale=0.66, tilt=-18, ribbon_col=th["ribbon"], ion_col=th["ion"], cys_col=th["cys"], z=5)
    ax_a.text(2.58, 2.66, "结构\n锚定态", fontsize=8.4, fontweight="bold", ha="center", va="center", color="#1A1A1A", linespacing=1.08, zorder=9)

    # Left-bottom: 催化活性态 (Catalytic)
    _draw_surface_blob(ax_a, 1.25, 0.95, 0.72, 0.62, th["surface_blue"], seed=21, n_lobes=24, alpha=0.96, z=3)
    ax_a.add_patch(Circle((1.34, 0.92), 0.24, facecolor=th["cys"], edgecolor="#332A10", lw=0.7, zorder=6))
    ax_a.text(1.34, 0.92, "位点", fontsize=5.8, fontweight="bold", ha="center", va="center", color="#2B220A", zorder=7)
    _draw_sphere_ion(ax_a, 1.72, 0.92, 0.14, col=th["ion"], z=7)
    ax_a.add_patch(FancyBboxPatch((2.12, 0.96), 0.56, 0.24, boxstyle="round,pad=0.02,rounding_size=0.09", facecolor=th["accent_warm"], edgecolor="#5E3712", lw=0.7, zorder=6))
    diam = Polygon([(2.32, 0.55), (2.48, 0.72), (2.64, 0.55), (2.48, 0.38)], closed=True, facecolor=_mix(th["ion"], "#FFFFFF", 0.32), edgecolor="#184C4E", lw=0.7, zorder=6)
    ax_a.add_patch(diam)
    ax_a.add_patch(FancyArrowPatch((1.88, 0.94), (2.10, 1.04), arrowstyle="-|>", mutation_scale=7, lw=0.8, color="#333333", zorder=7))
    ax_a.add_patch(FancyArrowPatch((1.88, 0.88), (2.28, 0.62), arrowstyle="-|>", mutation_scale=7, lw=0.8, color="#333333", zorder=7))
    ax_a.text(1.70, 0.22, "催化活性态", fontsize=8.8, fontweight="bold", ha="center", va="center", color="#1A1A1A", zorder=9)

    # Center-left inset oval motif (core coordination)
    oval = Ellipse((3.34, 1.72), 1.32, 1.56, facecolor="#FFFFFF", edgecolor="#1E1E1E", lw=1.1, zorder=7)
    ax_a.add_patch(oval)
    _draw_sphere_ion(ax_a, 3.30, 1.98, 0.28, col=th["ion"], z=9)
    # L-shaped grey ligand bracket
    ax_a.plot([3.30, 3.30], [1.66, 1.30], color="#444444", lw=1.2, ls=(0, (2, 1.5)), zorder=8)
    ax_a.plot([3.02, 3.30, 3.58], [1.14, 1.32, 1.14], color="#6C7276", lw=4.0, solid_capstyle="round", zorder=8)
    ax_a.plot([3.02, 3.58], [1.14, 1.14], color="#484E52", lw=0.7, alpha=0.0, zorder=8)
    ax_a.add_patch(Circle((3.30, 1.32), 0.085, facecolor=th["cys"], edgecolor="#3B310F", lw=0.6, zorder=9))
    ax_a.add_patch(Circle((3.02, 1.14), 0.085, facecolor=th["secondary"], edgecolor="#3B1F11", lw=0.6, zorder=9))
    ax_a.add_patch(Circle((3.58, 1.14), 0.085, facecolor=th["secondary"], edgecolor="#3B1F11", lw=0.6, zorder=9))

    # Middle top: 通道输运态 (Transport)
    ax_a.text(4.12, 3.24, "通道输运", fontsize=8.8, fontweight="bold", ha="center", va="center", color="#1A1A1A", zorder=9)
    _draw_surface_blob(ax_a, 4.30, 2.58, 0.44, 0.50, "#97A5BC", seed=31, n_lobes=18, alpha=0.95, z=3)
    ax_a.add_patch(FancyArrowPatch((4.25, 2.95), (4.42, 2.15), arrowstyle="-|>", mutation_scale=8, lw=0.9, color="#333333", zorder=7))

    # Middle upper-right: 存储重分配 (Storage / Redistribution)
    _draw_surface_blob(ax_a, 5.75, 2.75, 0.62, 0.52, "#CFD5D9", seed=41, n_lobes=22, alpha=0.95, z=3)
    _draw_surface_blob(ax_a, 6.22, 2.42, 0.52, 0.48, "#C3CACE", seed=42, n_lobes=20, alpha=0.95, z=3.2)
    ax_a.add_patch(FancyArrowPatch((5.30, 2.38), (5.20, 1.98), arrowstyle="-|>", mutation_scale=7, lw=0.8, color="#333333", zorder=7))
    ax_a.add_patch(FancyArrowPatch((5.42, 2.02), (5.52, 2.42), arrowstyle="-|>", mutation_scale=7, lw=0.8, color="#333333", zorder=7))
    ax_a.text(5.78, 1.72, "存储/\n重分配", fontsize=8.6, fontweight="bold", ha="center", va="center", color="#1A1A1A", linespacing=1.05, zorder=9)

    # Middle bottom: 界面互作态 (Interface Interaction)
    _draw_surface_blob(ax_a, 4.82, 0.90, 0.68, 0.56, _mix(th["dark_teal"], "#3E5D66", 0.4), seed=51, n_lobes=24, alpha=0.96, z=3)
    _draw_surface_blob(ax_a, 5.82, 0.92, 0.68, 0.56, th["surface_burg"], seed=52, n_lobes=24, alpha=0.96, z=3.1)
    for (ix, iy) in [(5.18, 1.15), (5.48, 0.92), (5.22, 0.66)]:
        _draw_sphere_ion(ax_a, ix, iy, 0.11, col=th["ion"], z=7)
    for (cx_, cy_) in [(5.02, 1.05), (5.56, 1.12), (5.05, 0.72), (5.58, 0.72)]:
        ax_a.add_patch(Circle((cx_, cy_), 0.11, facecolor=th["cys"], edgecolor="#332A10", lw=0.55, zorder=6))
    ax_a.text(5.32, 0.22, "界面互作态", fontsize=8.8, fontweight="bold", ha="center", va="center", color="#1A1A1A", zorder=9)

    # Right top: 氧化还原开关 (Redox Switch)
    _draw_surface_blob(ax_a, 7.62, 2.52, 0.56, 0.50, th["surface_dark"], seed=61, n_lobes=22, alpha=0.96, z=3)
    _draw_surface_blob(ax_a, 9.10, 2.52, 0.56, 0.50, th["surface_dark"], seed=62, n_lobes=22, alpha=0.96, z=3)
    ax_a.add_patch(Circle((7.62, 2.52), 0.16, facecolor=th["cys"], edgecolor="#332A10", lw=0.6, zorder=6))
    ax_a.add_patch(Circle((9.10, 2.52), 0.16, facecolor=th["cys"], edgecolor="#332A10", lw=0.6, zorder=6))
    ax_a.add_patch(FancyArrowPatch((8.20, 2.62), (8.55, 2.62), arrowstyle="-|>", mutation_scale=7, lw=0.9, color="#222222", zorder=8))
    ax_a.add_patch(FancyArrowPatch((8.55, 2.42), (8.20, 2.42), arrowstyle="-|>", mutation_scale=7, lw=0.9, color="#222222", zorder=8))
    ax_a.text(8.36, 1.76, "氧化还原\n开关", fontsize=8.4, fontweight="bold", ha="center", va="center", color="#1A1A1A", linespacing=1.06, zorder=9)

    # Right bottom: 抑制阻断态 (Inhibition)
    _draw_surface_blob(ax_a, 8.08, 0.90, 0.58, 0.52, _mix(th["ion"], "#2C8E82", 0.3), seed=71, n_lobes=22, alpha=0.96, z=3)
    ax_a.add_patch(Circle((8.12, 0.88), 0.21, facecolor=th["cys"], edgecolor="#332A10", lw=0.65, zorder=6))
    _draw_sphere_ion(ax_a, 8.46, 0.94, 0.12, col=th["ion"], z=7)
    ax_a.add_patch(FancyBboxPatch((8.82, 0.98), 0.48, 0.22, boxstyle="round,pad=0.02,rounding_size=0.08", facecolor=th["accent_warm"], edgecolor="#5E3712", lw=0.65, zorder=6))
    ax_a.add_patch(Polygon([(8.98, 0.58), (9.12, 0.72), (9.26, 0.58), (9.12, 0.44)], closed=True, facecolor=_mix(th["ion"], "#FFFFFF", 0.32), edgecolor="#184C4E", lw=0.65, zorder=6))
    # Red X inhibition mark
    ax_a.plot([8.70, 9.35], [1.20, 0.45], color="#C83424", lw=3.0, solid_capstyle="round", zorder=10)
    ax_a.plot([8.70, 9.35], [0.45, 1.20], color="#C83424", lw=3.0, solid_capstyle="round", zorder=10)
    ax_a.text(8.62, 0.22, "抑制阻断态", fontsize=8.8, fontweight="bold", ha="center", va="center", color="#1A1A1A", zorder=9)

    # =========================================================================
    # PANEL B: Multi-Condition Sampling & Detection Workflow (top right)
    # =========================================================================
    ax_bg.text(0.498, 0.993, "B", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    pb_x, pb_y, pb_w, pb_h = 0.514, 0.794, 0.470, 0.194
    ax_b = fig.add_axes([pb_x, pb_y, pb_w, pb_h])
    ax_b.set_xlim(0.0, 10.0)
    ax_b.set_ylim(0.0, 4.1)
    ax_b.axis("off")

    # 3 top source boxes
    box_specs = [
        (0.15, 2.86, 1.20, 1.18, "体系甲\n样本"),
        (1.42, 2.86, 1.72, 1.18, "体系乙样本"),
        (3.22, 2.86, 1.78, 1.18, "体系丙样本"),
    ]
    for bx, by, bw, bh, lbl in box_specs:
        ax_b.add_patch(Rectangle((bx, by), bw, bh, facecolor="#FFFFFF", edgecolor="#3A3A3A", lw=0.75, zorder=1))
        ax_b.text(bx + bw * 0.5, by + bh - 0.18, lbl, fontsize=6.8, fontweight="bold", ha="center", va="top", color="#222222", linespacing=1.08, zorder=4)

    _draw_petri_icon(ax_b, 0.75, 3.20, 0.36, liquid_col=th["organ_a"], z=3)
    _draw_module_b_icon(ax_b, 1.88, 3.28, 0.42, col=th["organ_b"], z=3)
    _draw_tile_cluster(ax_b, 2.68, 3.25, 0.34, col=th["secondary"], z=3)
    _draw_reservoir_icon(ax_b, 3.66, 3.26, 0.40, col=th["organ_c"], z=3)
    _draw_network_nodes(ax_b, 4.46, 3.24, 0.42, col=th["secondary"], z=3)

    # Downward arrows from source boxes to workflow
    for xp in [0.75, 2.28, 4.10]:
        ax_b.add_patch(FancyArrowPatch((xp, 2.84), (xp, 2.48), arrowstyle="-|>", mutation_scale=7, lw=0.85, color="#555555", zorder=2))
    ax_b.plot([0.75, 4.10], [2.48, 2.48], color="#555555", lw=0.85, zorder=2)
    ax_b.add_patch(FancyArrowPatch((2.15, 2.48), (2.15, 2.15), arrowstyle="-|>", mutation_scale=7, lw=0.85, color="#555555", zorder=2))

    # Left equilibrium state diagram (bound <-> unbound)
    _draw_ribbon_arch(ax_b, 0.66, 1.74, scale=0.46, ribbon_col=th["ribbon"], ion_col=th["ion"], cys_col=th["cys"], bound=True, z=4)
    _draw_ribbon_arch(ax_b, 0.66, 0.48, scale=0.46, ribbon_col=th["ribbon"], ion_col=th["ion"], cys_col=th["cys"], bound=False, cys_open=True, z=4)
    _draw_sphere_ion(ax_b, 0.16, 1.05, 0.145, col=th["ion"], z=6)
    ax_b.text(0.16, 1.38, r"$\mathrm{M}^{2+}$", fontsize=7.4, fontweight="bold", ha="center", va="center", color="#111111")
    ax_b.add_patch(FancyArrowPatch((0.60, 1.32), (0.60, 0.86), arrowstyle="-|>", mutation_scale=6.5, lw=0.85, color="#222222"))
    ax_b.add_patch(FancyArrowPatch((0.72, 0.86), (0.72, 1.32), arrowstyle="-|>", mutation_scale=6.5, lw=0.85, color="#222222"))

    # Reagents step
    ax_b.text(1.50, 1.44, "试剂A\n试剂B", fontsize=7.2, fontweight="bold", ha="center", va="center", color="#111111", linespacing=1.18)
    ax_b.add_patch(FancyArrowPatch((1.06, 1.05), (1.92, 1.05), arrowstyle="-|>", mutation_scale=8, lw=0.95, color="#111111"))

    # Stylized probe molecule schematic (+ 探针P)
    ax_b.text(2.58, 0.60, "+ 探针P", fontsize=7.2, fontweight="bold", ha="center", va="center", color="#111111")
    mx = [1.98, 2.22, 2.42, 2.66, 2.86, 3.08, 3.24]
    my = [1.22, 1.32, 1.22, 1.34, 1.22, 1.32, 1.20]
    ax_b.plot(mx, my, color="#333333", lw=1.0, zorder=4)
    ax_b.plot([2.22, 2.22], [1.32, 1.54], color="#333333", lw=1.0, zorder=4)
    ax_b.plot([2.86, 2.86], [1.22, 1.46], color="#333333", lw=1.0, zorder=4)
    ax_b.add_patch(Circle((1.98, 1.22), 0.06, facecolor=th["accent_warm"], edgecolor="#4A2E0E", lw=0.5, zorder=5))
    ax_b.add_patch(Circle((2.22, 1.54), 0.055, facecolor=th["ion"], edgecolor="#113A3C", lw=0.5, zorder=5))
    ax_b.add_patch(Circle((3.24, 1.20), 0.06, facecolor=th["secondary"], edgecolor="#3B1D0D", lw=0.5, zorder=5))
    ax_b.text(2.60, 1.62, "官能基-P", fontsize=5.6, ha="center", va="center", color="#333333")

    # Right probe-labeled folded loop
    _draw_ribbon_arch(ax_b, 3.68, 0.56, scale=0.46, ribbon_col=th["ribbon"], ion_col=th["ion"], cys_col=th["cys"], bound=False, cys_open=True, z=4)
    ax_b.add_patch(FancyBboxPatch((3.92, 0.58), 0.42, 0.22, boxstyle="round,pad=0.02,rounding_size=0.08", facecolor=th["accent_warm"], edgecolor="#5C320E", lw=0.6, zorder=6))
    ax_b.text(4.13, 0.69, "P", fontsize=6.0, fontweight="bold", ha="center", va="center", color="#221104", zorder=7)

    # Processing steps arrow -> fragment column
    ax_b.add_patch(FancyArrowPatch((3.36, 1.05), (4.68, 1.05), arrowstyle="-|>", mutation_scale=8, lw=0.95, color="#111111"))
    ax_b.text(4.02, 1.66, "酶切分解\n标记+富集", fontsize=6.8, fontweight="bold", ha="center", va="center", color="#111111", linespacing=1.18)
    for (dx_, dy_, c_) in [(4.48, 1.26, "#888E92"), (4.58, 1.46, "#666C70")]:
        ax_b.add_patch(Circle((dx_, dy_), 0.09, facecolor=c_, edgecolor="#333333", lw=0.5, zorder=5))

    # Colored tagged fragment columns
    frag_colors = [th["primary"], th["secondary"], th["accent_warm"], th["blue_sig"], "#6B5B95", "#C44E52"]
    for i in range(9):
        yy = 0.28 + i * 0.34
        c1 = frag_colors[i % len(frag_colors)]
        c2 = frag_colors[(i + 2) % len(frag_colors)]
        ax_b.add_patch(Rectangle((5.02, yy), 0.46, 0.14, facecolor=c1, edgecolor="none", zorder=3, transform=ax_b.transData))
        ax_b.add_patch(Rectangle((5.68, yy + 0.08), 0.46, 0.14, facecolor=c2, edgecolor="none", zorder=3))
        if i % 2 == 0:
            ax_b.add_patch(Ellipse((5.42, yy + 0.07), 0.28, 0.18, facecolor=th["accent_warm"], edgecolor="#4D2C0F", lw=0.4, zorder=4))
            ax_b.text(5.42, yy + 0.07, "P", fontsize=4.2, fontweight="bold", ha="center", va="center", color="#221104", zorder=5)
        else:
            ax_b.add_patch(Ellipse((5.76, yy + 0.15), 0.28, 0.18, facecolor=th["accent_warm"], edgecolor="#4D2C0F", lw=0.4, zorder=4))
            ax_b.text(5.76, yy + 0.15, "P", fontsize=4.2, fontweight="bold", ha="center", va="center", color="#221104", zorder=5)

    ax_b.add_patch(FancyArrowPatch((6.22, 2.25), (6.52, 2.25), arrowstyle="-|>", mutation_scale=7.5, lw=0.95, color="#111111"))

    # Spectrometer instrument
    _draw_spectrometer(ax_b, 6.62, 2.24, 3.25, 1.72, accent=th["ion"], z=4)
    ax_b.text(8.18, 2.02, "多级质谱定量", fontsize=8.4, fontweight="bold", ha="center", va="center", color="#111111")

    # Mini intensity vs channel spectrum card
    ax_b.add_patch(FancyBboxPatch((6.80, 0.34), 1.38, 1.24, boxstyle="round,pad=0.02,rounding_size=0.06", facecolor="#FFFFFF", edgecolor="#3A3A3A", lw=0.7, zorder=2))
    spec_cols = ["#4C4C9D", "#3B70A4", "#2B9396", "#4BB37E", "#8FC45B", "#E4C948", "#EB9343", "#E05A47", "#B83B5E", "#7B3A6E", "#4A4E69", "#22223B"]
    spec_h = [0.22, 0.48, 0.72, 0.60, 0.36, 0.86, 0.96, 0.80, 0.56, 0.42, 0.30, 0.20]
    for j, (sh, sc) in enumerate(zip(spec_h, spec_cols)):
        ax_b.add_patch(Rectangle((6.95 + j * 0.095, 0.50), 0.062, sh * 0.82, facecolor=sc, edgecolor="none", zorder=3))
    ax_b.plot([6.92, 8.10], [0.50, 0.50], color="#222222", lw=0.7, zorder=4)
    ax_b.plot([6.92, 6.92], [0.50, 1.44], color="#222222", lw=0.7, zorder=4)
    ax_b.text(6.64, 0.98, "强度", fontsize=6.4, fontweight="bold", rotation=90, ha="center", va="center", color="#111111")
    ax_b.text(7.50, 0.16, "通道", fontsize=6.4, fontweight="bold", ha="center", va="center", color="#111111")

    # Mini condition scatter card
    ax_b.add_patch(FancyBboxPatch((8.54, 0.34), 1.38, 1.24, boxstyle="round,pad=0.02,rounding_size=0.06", facecolor="#FFFFFF", edgecolor="#3A3A3A", lw=0.7, zorder=2))
    ax_b.plot([8.66, 9.84], [0.50, 0.50], color="#222222", lw=0.7, zorder=4)
    ax_b.plot([8.66, 8.66], [0.50, 1.44], color="#222222", lw=0.7, zorder=4)
    rng_b = np.random.default_rng(7)
    for k, (x0, mean_y, c_pt) in enumerate([(8.92, 1.15, "#222222"), (9.26, 0.72, "#222222"), (9.60, 1.18, th["thresh"])]):
        ys_pt = np.clip(rng_b.normal(mean_y, 0.12, 18), 0.54, 1.40)
        xs_pt = rng_b.normal(x0, 0.055, 18)
        ax_b.scatter(xs_pt, ys_pt, s=2.2, color=c_pt, linewidths=0, zorder=5)
        ax_b.plot([x0 - 0.11, x0 + 0.11], [mean_y, mean_y], color=c_pt, lw=1.0, zorder=6)
    ax_b.text(8.36, 0.96, "位点\n可及性", fontsize=5.8, fontweight="bold", rotation=90, ha="center", va="center", color="#111111", linespacing=0.95)
    ax_b.text(9.25, 0.16, "工况", fontsize=6.4, fontweight="bold", ha="center", va="center", color="#111111")

    # =========================================================================
    # PANEL C: Unique Active Site Counts (middle left)
    # =========================================================================
    ax_bg.text(0.008, 0.774, "C", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    # C-left: Broken y-axis bar chart
    ax_ct = fig.add_axes([0.092, 0.730, 0.122, 0.042])  # top 100k..300k
    ax_cb = fig.add_axes([0.092, 0.622, 0.122, 0.098])  # bottom 0..60k
    x_c1 = np.arange(4)
    w_c1 = 0.66
    ident_vals = [900, 64500, 222000, 272000]
    quant_vals = [850, 58500, 0, 0]

    for ax_p in (ax_ct, ax_cb):
        ax_p.bar(x_c1, ident_vals, width=w_c1, color="#FFFFFF", edgecolor="#333333", lw=0.75, zorder=2)
        ax_p.bar(x_c1, quant_vals, width=w_c1, color=th["primary"], edgecolor="#1E282B", lw=0.75, zorder=3)
        ax_p.set_xlim(-0.55, 3.55)
        ax_p.spines["top"].set_visible(False)
        ax_p.spines["right"].set_visible(False)
        ax_p.tick_params(axis="y", labelsize=6.5, length=2.8, pad=2)

    ax_ct.set_ylim(100000, 300000)
    ax_ct.set_yticks([100000, 150000, 200000, 250000, 300000])
    ax_ct.set_xticks([])
    ax_ct.spines["bottom"].set_visible(False)
    ax_ct.spines["top"].set_visible(True)
    ax_ct.spines["top"].set_color("#222222")
    ax_ct.spines["top"].set_lw(0.75)

    ax_cb.set_ylim(0, 65000)
    ax_cb.set_yticks([0, 10000, 20000, 30000, 40000, 50000, 60000])
    ax_cb.set_xticks(x_c1)
    ax_cb.set_xticklabels(["基线文献\n(2013)", "本研究", "理论\n可检出", "参考库\n全集"], fontsize=6.6, rotation=32, ha="right", rotation_mode="anchor")
    ax_cb.get_xticklabels()[1].set_fontweight("bold")
    ax_cb.spines["top"].set_visible(False)

    # Diagonal break marks
    d = 0.018
    kwargs_bk = dict(color="#222222", lw=0.8, clip_on=False)
    ax_ct.plot((-d, +d), (-d * 2.2, +d * 2.2), transform=ax_ct.transAxes, **kwargs_bk)
    ax_cb.plot((-d, +d), (1 - d, 1 + d), transform=ax_cb.transAxes, **kwargs_bk)
    ax_ct.plot((1 - d, 1 + d), (-d * 2.2, +d * 2.2), transform=ax_ct.transAxes, **kwargs_bk)
    ax_cb.plot((1 - d, 1 + d), (1 - d, 1 + d), transform=ax_cb.transAxes, **kwargs_bk)

    # Bracket / arrow annotations inside C-left
    ax_cb.annotate("", xy=(0.14, 62000), xytext=(0.14, 2000), arrowprops=dict(arrowstyle="<->", lw=0.70, color="#111111"))
    ax_cb.text(0.14, 31000, "69倍", fontsize=5.8, rotation=90, ha="center", va="center", fontweight="bold", color="#111111", bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.92), zorder=6)
    ax_cb.annotate("", xy=(0.48, 59000), xytext=(0.48, 2000), arrowprops=dict(arrowstyle="<->", lw=0.70, color="#111111"))
    ax_cb.text(0.48, 31000, "65倍", fontsize=5.8, rotation=90, ha="center", va="center", fontweight="bold", color="#111111", bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.92), zorder=6)
    ax_cb.text(1.00, 29500, "已定量", fontsize=6.6, rotation=90, ha="center", va="center", fontweight="bold", color="#FFFFFF", zorder=6)
    ax_ct.text(0.48, 185000, "已识别", fontsize=6.6, fontweight="bold", ha="center", va="center", color="#111111")
    ax_ct.annotate("", xy=(1.0, 118000), xytext=(0.74, 152000), arrowprops=dict(arrowstyle="-|>", lw=0.7, color="#222222"))

    ax_bg.text(0.032, 0.692, "唯一位点数", fontsize=8.8, fontweight="bold", rotation=90, ha="center", va="center", color="#111111")

    # C-right: Stacked bar chart (Identified vs Quantified)
    ax_cr = fig.add_axes([0.284, 0.620, 0.114, 0.148])
    cats_r = ["体系甲", "体系乙", "体系丙", "总计"]
    xr = np.arange(4)
    q_r = np.array([52000, 24000, 18500, 58500])
    id_extra = np.array([2800, 3200, 5200, 5500])
    ax_cr.bar(xr, q_r, width=0.58, color=th["primary"], edgecolor="#1E282B", lw=0.65, label="已定量", zorder=3)
    ax_cr.bar(xr, id_extra, bottom=q_r, width=0.58, color=th["grey_bar"], edgecolor="#4A5054", lw=0.65, label="已识别", zorder=3)
    ax_cr.set_ylim(0, 65000)
    ax_cr.set_yticks([0, 10000, 20000, 30000, 40000, 50000, 60000])
    ax_cr.set_xticks(xr)
    ax_cr.set_xticklabels(cats_r, fontsize=6.8, rotation=32, ha="right", rotation_mode="anchor")
    ax_cr.tick_params(axis="y", labelsize=6.5, length=2.8, pad=2)
    ax_cr.spines["top"].set_visible(False)
    ax_cr.spines["right"].set_visible(False)
    handles, labels = ax_cr.get_legend_handles_labels()
    ax_cr.legend(handles[::-1], labels[::-1], loc="upper left", bbox_to_anchor=(0.02, 0.99), frameon=False, fontsize=6.8, handlelength=1.1, handletextpad=0.4)
    ax_bg.text(0.228, 0.692, "唯一位点数", fontsize=8.8, fontweight="bold", rotation=90, ha="center", va="center", color="#111111")

    # =========================================================================
    # PANEL D: Mechanism Diagram (middle right)
    # =========================================================================
    ax_bg.text(0.415, 0.774, "D", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")

    pd_x, pd_y, pd_w, pd_h = 0.422, 0.562, 0.562, 0.205
    ax_d = fig.add_axes([pd_x, pd_y, pd_w, pd_h])
    ax_d.set_xlim(0.0, 10.0)
    ax_d.set_ylim(0.0, 4.1)
    ax_d.axis("off")

    # Left vertical cream container
    ax_d.add_patch(FancyBboxPatch((0.08, 0.12), 1.66, 3.84, boxstyle="round,pad=0.04,rounding_size=0.18", facecolor=_mix(th["bg_warm"], "#FFFFFF", 0.35), edgecolor="none", zorder=1))
    ax_d.text(0.91, 3.68, "配位结合\n单元类型", fontsize=7.6, fontweight="bold", ha="center", va="center", color="#1A1A1A", linespacing=1.08, zorder=4)

    # 3 left ribbon icons
    _draw_ribbon_arch(ax_d, 0.91, 2.86, scale=0.48, ribbon_col=th["ribbon"], ion_col=th["ion"], cys_col=th["cys"], bound=True, z=5)
    ax_d.text(0.91, 2.34, "目标配位态", fontsize=6.4, ha="center", va="center", color="#222222", zorder=5)

    _draw_ribbon_arch(ax_d, 0.91, 1.72, scale=0.48, ribbon_col=th["ribbon"], ion_col="#6C5242", cys_col=th["cys"], bound=True, z=5)
    ax_d.text(0.91, 1.20, "泛配位态", fontsize=6.4, ha="center", va="center", color="#222222", zorder=5)

    _draw_ribbon_arch(ax_d, 0.91, 0.62, scale=0.48, ribbon_col=th["ribbon"], ion_col=th["ion"], cys_col=th["cys"], bound=False, cys_open=True, z=5)
    ax_d.text(0.91, 0.22, "诱导配位态", fontsize=6.4, ha="center", va="center", color="#222222", zorder=5)

    # 3 horizontal rounded bands
    rows_d = [
        (2.74, th["bg_cool"], "1", "试剂A", "#1E1E1E", "升高", "稳态目标\n配位态", True, False),
        (1.44, th["bg_warm"], "2", "试剂B", "#C03025", "升高", "稳态泛\n配位态", True, True),
        (0.14, th["bg_mint"], "3", "试剂C", th["primary"], "降低", "诱导目标\n配位态", False, False),
    ]
    for ry, rbg, num, reagent, arr_col, change_txt, right_title, is_inc, is_nonzn in rows_d:
        ax_d.add_patch(FancyBboxPatch((2.04, ry), 7.86, 1.14, boxstyle="round,pad=0.03,rounding_size=0.18", facecolor=rbg, edgecolor="none", zorder=1))
        # Step badge circle (avoid circled unicode glyphs)
        ax_d.add_patch(Circle((2.32, ry + 0.92), 0.14, facecolor="#FFFFFF", edgecolor="#333333", lw=0.75, zorder=4))
        ax_d.text(2.32, ry + 0.92, num, fontsize=6.4, fontweight="bold", ha="center", va="center", color="#111111", zorder=5)
        ax_d.text(2.42, ry + 0.56, reagent, fontsize=8.0, fontweight="bold", ha="center", va="center", color="#111111", zorder=5)
        ax_d.add_patch(FancyArrowPatch((1.96, ry + 0.36), (2.94, ry + 0.36), arrowstyle="-|>", mutation_scale=8, lw=1.1, color=arr_col, zorder=5))

        # Middle pill: Unchanged
        ax_d.add_patch(FancyBboxPatch((3.04, ry + 0.08), 2.52, 0.98, boxstyle="round,pad=0.02,rounding_size=0.15", facecolor="#C8CDD1", edgecolor="none", alpha=0.88, zorder=2))
        _draw_ribbon_arch(
            ax_d, 4.30, ry + 0.60, scale=0.44,
            ribbon_col=th["ribbon"], ion_col=("#6C5242" if is_nonzn else th["ion"]),
            cys_col=th["cys"], bound=(not is_inc and False) or (is_inc and not is_nonzn),
            cys_open=(not is_inc), z=5,
        )
        if not is_inc:
            _draw_sphere_ion(ax_d, 4.30, ry + 0.58, 0.095, col=th["ion"], z=7)
        ax_d.text(4.30, ry + 0.22, "位点可及性无变化", fontsize=6.4, ha="center", va="center", color="#1D1D1D", zorder=6)

        # Right pill: Changed (Increased / Decreased)
        ax_d.add_patch(FancyBboxPatch((5.72, ry + 0.08), 2.58, 0.98, boxstyle="round,pad=0.02,rounding_size=0.15", facecolor="#C8CDD1", edgecolor="none", alpha=0.88, zorder=2))
        _draw_ribbon_arch(ax_d, 6.22, ry + 0.72, scale=0.34, ribbon_col=th["ribbon"], ion_col=th["ion"], cys_col=th["cys"], bound=True, z=5)
        ax_d.add_patch(FancyArrowPatch((6.60, ry + 0.70), (7.02, ry + 0.70), arrowstyle="-|>", mutation_scale=6.5, lw=0.9, color=arr_col, zorder=6))
        if is_inc:
            _draw_ribbon_arch(ax_d, 7.64, ry + 0.66, scale=0.38, ribbon_col=th["ribbon"], ion_col=th["ion"], cys_col=th["cys"], open_gap=True, z=5)
        else:
            _draw_ribbon_arch(ax_d, 7.64, ry + 0.66, scale=0.38, ribbon_col=th["ribbon"], ion_col=th["ion"], cys_col=th["cys"], bound=True, z=5)
        ax_d.text(7.00, ry + 0.22, f"位点可及性{change_txt}", fontsize=6.4, fontweight="bold", ha="center", va="center", color="#111111", zorder=6)

        # Far right category label
        ax_d.text(9.08, ry + 0.56, right_title, fontsize=8.4, fontweight="bold", ha="center", va="center", color="#111111", linespacing=1.15, zorder=6)

    # =========================================================================
    # PANEL E: Multi-Cohort Volcano Plots & Summary Inset Boxes (bottom half)
    # =========================================================================
    ax_bg.text(0.008, 0.548, "E", fontsize=14, fontweight="bold", ha="left", va="top", color="#111111")
    ax_bg.text(0.156, 0.537, "稳态目标配位", fontsize=11.0, fontweight="bold", ha="center", va="center", color="#111111")
    ax_bg.text(0.878, 0.537, "诱导目标配位", fontsize=11.0, fontweight="bold", ha="center", va="center", color="#111111")

    rng_v = np.random.default_rng(2026)

    row_configs = [
        {
            "y0": 0.402, "h": 0.122,
            "cohort": "体系甲样本", "icon": "a",
            "l_ylim": (0, 11), "l_yticks": [0, 2, 4, 6, 8, 10], "l_xlim": (-6.2, 6.2), "l_xticks": [-6, -4, -2, 0, 2, 4, 6],
            "l_ylabel": r"$-\log_{10}(p.\mathrm{adj})$", "l_p_only": False, "l_n_sig": 980, "l_n_bg": 4600,
            "l_p_bar": (1420, 8800, [0, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000]),
            "l_c_bar": (4100, 42000, [0, 5000, 10000, 15000, 20000, 25000, 30000, 35000, 40000]),
            "r_ylim": (0, 17), "r_yticks": [0, 2, 4, 6, 8, 10, 12, 14, 16], "r_xlim": (-4.2, 4.2), "r_xticks": [-4, -3, -2, -1, 0, 1, 2, 3, 4],
            "r_ylabel": r"$-\log_{10}(p.\mathrm{adj})$", "r_p_only": False, "r_n_sig": 480, "r_n_bg": 4400,
            "r_p_bar": (320, 10500, [0, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000, 9000, 10000]),
            "r_c_bar": (1200, 52000, [0, 10000, 20000, 30000, 40000, 50000]),
        },
        {
            "y0": 0.226, "h": 0.122,
            "cohort": "体系乙样本", "icon": "b",
            "l_ylim": (0, 10), "l_yticks": [0, 2, 4, 6, 8, 10], "l_xlim": (-6.2, 6.2), "l_xticks": [-6, -4, -2, 0, 2, 4, 6],
            "l_ylabel": r"$-\log_{10}(p.\mathrm{adj})$", "l_p_only": False, "l_n_sig": 720, "l_n_bg": 4200,
            "l_p_bar": (880, 7400, [0, 1000, 2000, 3000, 4000, 5000, 6000, 7000]),
            "l_c_bar": (1950, 24500, [0, 2500, 5000, 7500, 10000, 12500, 15000, 17500, 20000, 22500]),
            "r_ylim": (0, 7.2), "r_yticks": [0, 1, 2, 3, 4, 5, 6, 7], "r_xlim": (-5.2, 5.2), "r_xticks": [-5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5],
            "r_ylabel": r"$-\log_{10}(p.\mathrm{adj})$", "r_p_only": False, "r_n_sig": 360, "r_n_bg": 3900,
            "r_p_bar": (380, 7400, [0, 1000, 2000, 3000, 4000, 5000, 6000, 7000]),
            "r_c_bar": (920, 24500, [0, 2500, 5000, 7500, 10000, 12500, 15000, 17500, 20000, 22500]),
        },
        {
            "y0": 0.050, "h": 0.122,
            "cohort": "体系丙样本", "icon": "c",
            "l_ylim": (0, 7.5), "l_yticks": [0, 2, 4, 6], "l_xlim": (-6.2, 6.2), "l_xticks": [-6, -4, -2, 0, 2, 4, 6],
            "l_ylabel": r"$-\log_{10}(p)$", "l_p_only": True, "l_n_sig": 340, "l_n_bg": 3600,
            "l_p_bar": (460, 6600, [0, 1000, 2000, 3000, 4000, 5000, 6000]),
            "l_c_bar": (880, 18800, [0, 2500, 5000, 7500, 10000, 12500, 15000, 17500]),
            "r_ylim": (0, 6.6), "r_yticks": [0, 1, 2, 3, 4, 5, 6], "r_xlim": (-4.2, 4.2), "r_xticks": [-4, -3, -2, -1, 0, 1, 2, 3, 4],
            "r_ylabel": r"$-\log_{10}(p)$", "r_p_only": True, "r_n_sig": 260, "r_n_bg": 3300,
            "r_p_bar": (380, 6600, [0, 1000, 2000, 3000, 4000, 5000, 6000]),
            "r_c_bar": (720, 18800, [0, 2500, 5000, 7500, 10000, 12500, 15000, 17500]),
        },
    ]

    lx0, lv_w = 0.052, 0.210
    rx0, rv_w = 0.774, 0.210
    lib_x0, ib_w = 0.282, 0.206
    rib_x0 = 0.512

    for ri, cfg in enumerate(row_configs):
        y0, hh = cfg["y0"], cfg["h"]
        by0 = y0 + 0.015
        bh = hh - 0.020

        # ---- Left volcano plot ----
        ax_vl = fig.add_axes([lx0, y0, lv_w, hh])
        bg_x, bg_y, sx, sy, is_adj = _make_volcano_data(
            rng_v, cfg["l_n_bg"], cfg["l_n_sig"], side="right",
            max_y=cfg["l_ylim"][1], max_x=cfg["l_xlim"][1], p_only=cfg["l_p_only"],
        )
        # Shaded significant quadrant
        ax_vl.add_patch(Rectangle((0.5, 1.30), cfg["l_xlim"][1] - 0.5, cfg["l_ylim"][1] - 1.30, facecolor=th["bg_sig"], edgecolor="none", zorder=0))
        ax_vl.scatter(bg_x, bg_y, s=2.4, color=th["grey_pt"], alpha=0.80, linewidths=0, rasterized=False, zorder=2)
        if cfg["l_p_only"]:
            ax_vl.scatter(sx, sy, s=3.4, color=th["blue_sig"], alpha=0.92, linewidths=0, zorder=3)
            ax_vl.text(0.03, 0.94, "p < 0.05", transform=ax_vl.transAxes, fontsize=7.2, fontweight="bold", color=th["blue_sig"], va="top", ha="left")
        else:
            ax_vl.scatter(sx[~is_adj], sy[~is_adj], s=3.0, color=th["primary"], alpha=0.88, linewidths=0, zorder=3)
            ax_vl.scatter(sx[is_adj], sy[is_adj], s=3.6, color=th["dark_teal"], alpha=0.94, linewidths=0, zorder=4)
            ax_vl.text(0.03, 0.95, "p.adj < 0.05", transform=ax_vl.transAxes, fontsize=7.0, fontweight="bold", color=th["dark_teal"], va="top", ha="left")
            ax_vl.text(0.03, 0.85, "p < 0.05", transform=ax_vl.transAxes, fontsize=7.0, fontweight="bold", color=th["primary"], va="top", ha="left")

        ax_vl.axhline(1.30, color=th["thresh"], lw=0.85, zorder=5)
        ax_vl.axvline(0.5, color=th["thresh"], lw=0.85, zorder=5)
        ax_vl.set_xlim(cfg["l_xlim"])
        ax_vl.set_ylim(cfg["l_ylim"])
        ax_vl.set_xticks(cfg["l_xticks"])
        ax_vl.set_yticks(cfg["l_yticks"])
        ax_vl.tick_params(labelsize=6.8, length=2.8, pad=2)
        ax_vl.set_ylabel(cfg["l_ylabel"], fontsize=9.0, fontweight="bold", labelpad=3)
        ax_vl.text(0.5, -0.155, r"$\log_{2}$(差异倍数)", transform=ax_vl.transAxes, fontsize=8.0, fontweight="bold", ha="center", va="top", color="#111111")
        ax_vl.text(0.5, -0.265, "(试剂A vs 对照)", transform=ax_vl.transAxes, fontsize=6.9, ha="center", va="top", color="#222222")

        # ---- Right volcano plot ----
        ax_vr = fig.add_axes([rx0, y0, rv_w, hh])
        bg_x2, bg_y2, sx2, sy2, is_adj2 = _make_volcano_data(
            rng_v, cfg["r_n_bg"], cfg["r_n_sig"], side="left",
            max_y=cfg["r_ylim"][1], max_x=cfg["r_xlim"][1], p_only=cfg["r_p_only"],
        )
        ax_vr.add_patch(Rectangle((cfg["r_xlim"][0], 1.30), -0.5 - cfg["r_xlim"][0], cfg["r_ylim"][1] - 1.30, facecolor=th["bg_sig"], edgecolor="none", zorder=0))
        ax_vr.scatter(bg_x2, bg_y2, s=2.4, color=th["grey_pt"], alpha=0.80, linewidths=0, zorder=2)
        if cfg["r_p_only"]:
            ax_vr.scatter(sx2, sy2, s=3.4, color=th["blue_sig"], alpha=0.92, linewidths=0, zorder=3)
            ax_vr.text(0.03, 0.94, "p < 0.05", transform=ax_vr.transAxes, fontsize=7.2, fontweight="bold", color=th["blue_sig"], va="top", ha="left")
        else:
            ax_vr.scatter(sx2[~is_adj2], sy2[~is_adj2], s=3.0, color=th["primary"], alpha=0.88, linewidths=0, zorder=3)
            ax_vr.scatter(sx2[is_adj2], sy2[is_adj2], s=3.6, color=th["dark_teal"], alpha=0.94, linewidths=0, zorder=4)
            ax_vr.text(0.03, 0.95, "p.adj < 0.05", transform=ax_vr.transAxes, fontsize=7.0, fontweight="bold", color=th["dark_teal"], va="top", ha="left")
            ax_vr.text(0.03, 0.85, "p < 0.05", transform=ax_vr.transAxes, fontsize=7.0, fontweight="bold", color=th["primary"], va="top", ha="left")

        ax_vr.axhline(1.30, color=th["thresh"], lw=0.85, zorder=5)
        ax_vr.axvline(-0.5, color=th["thresh"], lw=0.85, zorder=5)
        ax_vr.set_xlim(cfg["r_xlim"])
        ax_vr.set_ylim(cfg["r_ylim"])
        ax_vr.set_xticks(cfg["r_xticks"])
        ax_vr.set_yticks(cfg["r_yticks"])
        ax_vr.tick_params(labelsize=6.8, length=2.8, pad=2)
        ax_vr.set_ylabel(cfg["r_ylabel"], fontsize=9.0, fontweight="bold", labelpad=3)
        ax_vr.text(0.5, -0.155, r"$\log_{2}$(差异倍数)", transform=ax_vr.transAxes, fontsize=8.0, fontweight="bold", ha="center", va="top", color="#111111")
        ax_vr.text(0.5, -0.265, "(试剂C vs 对照)", transform=ax_vr.transAxes, fontsize=6.9, ha="center", va="top", color="#222222")

        # ---- Callout connector lines from volcano plots to inset boxes ----
        # Left connectors
        ax_bg.plot([lx0 + lv_w, lib_x0], [y0 + hh, by0 + bh], color="#555555", lw=0.75, zorder=1)
        ax_bg.plot([lx0 + lv_w, lib_x0], [y0 + hh * (1.30 / cfg["l_ylim"][1]), by0], color="#555555", lw=0.75, zorder=1)
        # Right connectors
        ax_bg.plot([rib_x0 + ib_w, rx0], [by0 + bh, y0 + hh], color="#555555", lw=0.75, zorder=1)
        ax_bg.plot([rib_x0 + ib_w, rx0], [by0, y0 + hh * (1.30 / cfg["r_ylim"][1])], color="#555555", lw=0.75, zorder=1)

        # ---- Left & Right inset summary boxes ----
        for (bx0, bg_c, p_spec, c_spec, x_lbl) in [
            (lib_x0, th["bg_inset_l"], cfg["l_p_bar"], cfg["l_c_bar"], "试剂A"),
            (rib_x0, th["bg_inset_r"], cfg["r_p_bar"], cfg["r_c_bar"], "试剂C"),
        ]:
            ax_bg.add_patch(
                Rectangle((bx0, by0), ib_w, bh, facecolor=bg_c, edgecolor="#2B2B2B", lw=0.8, zorder=1)
            )
            # Sub-bar 1: 单元数 (left y) / 占总单元比例 (right y)
            bar_specs = [
                (bx0 + 0.044, p_spec, "单元数", "占总单元%"),
                (bx0 + 0.146, c_spec, "位点数", "占总位点%"),
            ]
            for (sx_b, (val, ymax, yticks), l_lbl, r_lbl) in bar_specs:
                ax_sb = fig.add_axes([sx_b, by0 + 0.017, 0.023, bh - 0.026], facecolor="#FFFFFF")
                ax_sb.bar([0], [val], width=0.92, color=th["primary"], edgecolor="#1B2A2D", lw=0.55, zorder=3)
                ax_sb.set_xlim(-0.5, 0.5)
                ax_sb.set_ylim(0, ymax)
                ax_sb.set_yticks(yticks)
                ax_sb.set_xticks([0])
                ax_sb.set_xticklabels([x_lbl], fontsize=5.8, fontweight="bold")
                ax_sb.tick_params(axis="y", labelsize=5.2, length=1.8, pad=1.2)
                ax_sb.tick_params(axis="x", length=0, pad=1.8)
                for sp in ax_sb.spines.values():
                    sp.set_lw(0.6)
                    sp.set_color("#222222")
                ax_sb2 = ax_sb.twinx()
                ax_sb2.set_ylim(0, 100)
                ax_sb2.set_yticks([0, 20, 40, 60, 80, 100])
                ax_sb2.tick_params(axis="y", labelsize=5.2, length=1.8, pad=1.2)
                ax_sb2.spines["top"].set_visible(False)
                ax_sb2.spines["left"].set_visible(False)
                ax_sb2.spines["bottom"].set_visible(False)
                ax_sb2.spines["right"].set_lw(0.6)
                ax_sb2.spines["right"].set_color("#222222")
                # Vertical labels placed with generous spacing
                ax_bg.text(sx_b - 0.034, by0 + 0.017 + (bh - 0.026) * 0.5, l_lbl, fontsize=5.8, fontweight="bold", rotation=90, ha="center", va="center", color="#111111")
                ax_bg.text(sx_b + 0.045, by0 + 0.017 + (bh - 0.026) * 0.5, r_lbl, fontsize=5.6, fontweight="bold", rotation=90, ha="center", va="center", color="#111111")

        # ---- Center cohort title + mini icon transformation below inset boxes ----
        # Place in the clear band below inset boxes
        ax_bg.text(0.500, y0 - 0.008, cfg["cohort"], fontsize=10.2, fontweight="bold", ha="center", va="center", color="#111111")
        icon_y = y0 - 0.030
        if cfg["icon"] == "a":
            _draw_petri_icon(ax_bg, 0.466, icon_y, 0.0125, liquid_col=th["organ_a"], z=5)
            ax_bg.add_patch(FancyArrowPatch((0.486, icon_y), (0.514, icon_y), arrowstyle="-|>", mutation_scale=8, lw=1.1, color="#111111"))
            _draw_surface_blob(ax_bg, 0.534, icon_y, 0.013, 0.011, "#C99A90", seed=101, n_lobes=14, alpha=0.95, z=5)
        elif cfg["icon"] == "b":
            _draw_module_b_icon(ax_bg, 0.464, icon_y, 0.015, col=th["organ_b"], z=5)
            ax_bg.add_patch(FancyArrowPatch((0.486, icon_y), (0.514, icon_y), arrowstyle="-|>", mutation_scale=8, lw=1.1, color="#111111"))
            _draw_tile_cluster(ax_bg, 0.534, icon_y, 0.012, col=th["secondary"], z=5)
        else:
            _draw_reservoir_icon(ax_bg, 0.466, icon_y, 0.014, col=th["organ_c"], z=5)
            ax_bg.add_patch(FancyArrowPatch((0.486, icon_y), (0.514, icon_y), arrowstyle="-|>", mutation_scale=8, lw=1.1, color="#111111"))
            _draw_network_nodes(ax_bg, 0.534, icon_y, 0.016, col=th["secondary"], z=5)

    return fig


def main():
    fig = build_figure()
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
