# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as patches
from matplotlib.lines import Line2D
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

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
# Color & theme handling (exact reference palette by default)
# ---------------------------------------------------------------------------
def _resolve_colors():
    """Return group A/B solid colors, 11-zone summary colors, and highlight color."""
    default_a = "#F47B20"  # vibrant orange (ref swatches: #F6A366 / #F6C299 / #FBDDC7)
    default_b = "#1E9EA9"  # vibrant teal   (ref swatches: #7CC5CB / #B2DDE0)
    default_zones = {
        "beam": "#52BE96",      # green-teal
        "hinge": "#249FA8",     # teal blue
        "cap": "#DF6B68",       # coral red
        "base": "#E37DB4",      # rose pink
        "joint": "#6D92D6",     # periwinkle blue
        "effector": "#93C447",  # lime green
        "support": "#A579C6",   # lavender purple
        "midbay": "#F0933D",    # warm amber-orange
        "link": "#6A9E7E",      # muted sage
        "frontbay": "#E6C744",  # warm yellow
        "panel": "#A7A9AC",     # cool gray
    }

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            col_a = pal[0]
            # Pick a well-separated second color
            col_b = pal[1] if len(pal) < 4 else pal[1]
            # Ensure palette covers 11 series
            zone_keys = list(default_zones.keys())
            zones = {k: pal[i % len(pal)] for i, k in enumerate(zone_keys)}
            return col_a, col_b, zones, col_a

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        col_a = cmap(0.18)
        col_b = cmap(0.78)
        zone_keys = list(default_zones.keys())
        vals = np.linspace(0.08, 0.92, len(zone_keys))
        zones = {k: cmap(v) for k, v in zip(zone_keys, vals)}
        return col_a, col_b, zones, col_a

    return default_a, default_b, default_zones, default_a


def _darken(color, factor=0.86):
    rgba = matplotlib.colors.to_rgba(color)
    return (rgba[0] * factor, rgba[1] * factor, rgba[2] * factor, 1.0)


# ---------------------------------------------------------------------------
# Smooth curve & derivative generator
# ---------------------------------------------------------------------------
def _build_curve(x_grid, ctrl_x, ctrl_y, ci_x, ci_w, smooth_sigma=2.2):
    interp = PchipInterpolator(ctrl_x, ctrl_y)
    y = interp(x_grid)
    if smooth_sigma > 0:
        y = gaussian_filter1d(y, sigma=smooth_sigma, mode="nearest")
    y = np.clip(y, 0.0, None)
    ci_interp = PchipInterpolator(ci_x, ci_w)
    hw = np.clip(ci_interp(x_grid), 0.05, None)
    dy = np.gradient(y, x_grid)
    if smooth_sigma > 0:
        dy = gaussian_filter1d(dy, sigma=1.6, mode="nearest")
    return y, hw, dy


# ---------------------------------------------------------------------------
# Domain-desensitized minimalist modular chassis schematic icon
# ---------------------------------------------------------------------------
def _draw_chassis_icon(ax, zone_key, hi_color, side="left"):
    """Draw a compact vector-style modular unit schematic inside panel axes."""
    if side == "left":
        x0, y0, w, h = 0.028, 0.42, 0.145, 0.54
    else:
        x0, y0, w, h = 0.825, 0.42, 0.145, 0.54

    iax = ax.inset_axes([x0, y0, w, h])
    iax.set_xlim(-1.05, 1.05)
    iax.set_ylim(-0.08, 2.22)
    iax.set_aspect("equal")
    iax.set_xticks([])
    iax.set_yticks([])
    iax.axis("off")

    fill_base = "#EAECEA"
    edge_col = "#5A5C5A"
    lw = 0.65

    def _poly(pts, fc=fill_base, ec=edge_col, z=2):
        p = patches.Polygon(pts, closed=True, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=z)
        iax.add_patch(p)

    def _rect(x, y, rw, rh, fc=fill_base, ec=edge_col, z=2):
        p = patches.Rectangle((x, y), rw, rh, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=z)
        iax.add_patch(p)

    def _circ(cx, cy, r, fc=fill_base, ec=edge_col, z=2):
        p = patches.Circle((cx, cy), r, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=z)
        iax.add_patch(p)

    # Outer frame silhouette (abstract articulated sensor rig / unit)
    # 1. Top dome / cap module
    _circ(0.0, 1.92, 0.19, fc=fill_base)
    # 2. Neck coupler
    _rect(-0.085, 1.65, 0.17, 0.11, fc=fill_base)
    # 3. Main torso chassis (trapezoidal industrial housing)
    _poly([
        (-0.34, 1.65), (0.34, 1.65), (0.30, 1.02),
        (0.24, 0.86), (-0.24, 0.86), (-0.30, 1.02),
    ], fc=fill_base)
    # 4. Left & right articulated linkage arms
    _poly([(-0.34, 1.64), (-0.48, 1.54), (-0.64, 1.02), (-0.54, 0.99), (-0.38, 1.44), (-0.32, 1.44)], fc=fill_base)
    _poly([(0.34, 1.64), (0.48, 1.54), (0.64, 1.02), (0.54, 0.99), (0.38, 1.44), (0.32, 1.44)], fc=fill_base)
    # End effector pads
    _rect(-0.69, 0.86, 0.15, 0.14, fc=fill_base)
    _rect(0.54, 0.86, 0.15, 0.14, fc=fill_base)
    # 5. Left & right support pillars (legs)
    _poly([(-0.24, 0.86), (-0.04, 0.86), (-0.07, 0.10), (-0.22, 0.10)], fc=fill_base)
    _poly([(0.04, 0.86), (0.24, 0.86), (0.22, 0.10), (0.07, 0.10)], fc=fill_base)
    # Foot pads
    _rect(-0.27, 0.01, 0.21, 0.09, fc=fill_base)
    _rect(0.06, 0.01, 0.21, 0.09, fc=fill_base)

    # Subtle internal mechanical seam lines
    for yline in (1.42, 1.18):
        iax.plot([-0.26, 0.26], [yline, yline], color="#B1B3B0", lw=0.45, zorder=3)
    iax.plot([-0.15, -0.15], [0.15, 0.82], color="#C8CAC7", lw=0.4, zorder=3)
    iax.plot([0.15, 0.15], [0.15, 0.82], color="#C8CAC7", lw=0.4, zorder=3)

    # Zone-specific highlight overlay
    hi_edge = _darken(hi_color, 0.72)
    if zone_key == "beam":
        _rect(-0.18, 1.00, 0.36, 0.42, fc=hi_color, ec=hi_edge, z=4)
        iax.plot([0.0, 0.0], [1.00, 1.42], color="#FFFFFF", lw=0.6, zorder=5)
    elif zone_key == "hinge":
        _rect(-0.22, 0.42, 0.15, 0.15, fc=hi_color, ec=hi_edge, z=4)
        _rect(0.07, 0.42, 0.15, 0.15, fc=hi_color, ec=hi_edge, z=4)
    elif zone_key == "cap":
        w_patch = patches.Wedge((0.0, 1.94), 0.18, 18, 162, facecolor=hi_color, edgecolor=hi_edge, linewidth=lw, zorder=4)
        iax.add_patch(w_patch)
    elif zone_key == "base":
        _poly([(-0.28, 1.00), (-0.04, 1.00), (-0.09, 0.84), (-0.25, 0.84)], fc=hi_color, ec=hi_edge, z=4)
        _poly([(0.28, 1.00), (0.04, 1.00), (0.09, 0.84), (0.25, 0.84)], fc=hi_color, ec=hi_edge, z=4)
    elif zone_key == "joint":
        _rect(-0.10, 1.65, 0.20, 0.11, fc=hi_color, ec=hi_edge, z=4)
        _rect(-0.34, 1.54, 0.16, 0.10, fc=hi_color, ec=hi_edge, z=4)
        _rect(0.18, 1.54, 0.16, 0.10, fc=hi_color, ec=hi_edge, z=4)
    elif zone_key == "effector":
        _rect(-0.69, 0.86, 0.15, 0.14, fc=hi_color, ec=hi_edge, z=4)
        _rect(0.54, 0.86, 0.15, 0.14, fc=hi_color, ec=hi_edge, z=4)
    elif zone_key == "support":
        _rect(-0.27, 0.01, 0.21, 0.10, fc=hi_color, ec=hi_edge, z=4)
        _rect(0.06, 0.01, 0.21, 0.10, fc=hi_color, ec=hi_edge, z=4)
    elif zone_key == "midbay":
        e = patches.Ellipse((0.0, 1.18), 0.34, 0.30, facecolor=hi_color, edgecolor=hi_edge, linewidth=lw, zorder=4)
        iax.add_patch(e)
    elif zone_key == "link":
        _rect(-0.56, 1.24, 0.14, 0.11, fc=hi_color, ec=hi_edge, z=4)
        _rect(0.42, 1.24, 0.14, 0.11, fc=hi_color, ec=hi_edge, z=4)
    elif zone_key == "frontbay":
        _rect(-0.24, 1.38, 0.21, 0.18, fc=hi_color, ec=hi_edge, z=4)
        _rect(0.03, 1.38, 0.21, 0.18, fc=hi_color, ec=hi_edge, z=4)
    elif zone_key == "panel":
        _rect(-0.14, 1.84, 0.28, 0.12, fc=hi_color, ec=hi_edge, z=4)


# ---------------------------------------------------------------------------
# Panel data definitions (11 zones across 4x3 grid minus (0,0))
# ---------------------------------------------------------------------------
X_GRID = np.linspace(5.0, 100.0, 381)

PANEL_SPECS = [
    {
        "key": "beam",
        "grid": (0, 1),
        "title": "主梁区 (n = 4,916,144)",
        "short": "主梁区",
        "side": "left",
        "ylim": (0, 51.0),
        "yticks": [0, 10, 20, 30, 40, 50],
        "dylim": (-0.08, 1.18),
        "dyticks": [0, 0.5, 1.0],
        "dytick_labels": ["0%", "0.5%", "1.0%"],
        "a_ctrl": ([5, 12, 21, 30, 42, 55, 70, 85, 100], [7.5, 13.5, 22.8, 30.8, 35.0, 36.8, 38.6, 42.0, 46.8]),
        "a_ci": ([5, 30, 60, 85, 100], [1.1, 1.6, 2.2, 3.8, 5.2]),
        "b_ctrl": ([5, 13, 23, 33, 45, 60, 80, 92, 100], [6.5, 11.2, 18.2, 25.5, 29.8, 31.2, 32.0, 31.6, 31.2]),
        "b_ci": ([5, 30, 60, 85, 100], [1.0, 1.5, 2.0, 2.9, 3.8]),
        "a_tri": (21, (0, 10)),
        "a_cir": (100, (-5, 10)),
        "b_tri": (23, (5, -13)),
        "b_cir": (80, (0, 10)),
    },
    {
        "key": "hinge",
        "grid": (0, 2),
        "title": "铰链区 (n = 2,024,850)",
        "short": "铰链区",
        "side": "left",
        "ylim": (0, 51.0),
        "yticks": [0, 10, 20, 30, 40, 50],
        "dylim": (-0.12, 0.72),
        "dyticks": [0, 0.2, 0.4, 0.6],
        "dytick_labels": ["0%", "0.2%", "0.4%", "0.6%"],
        "a_ctrl": ([5, 20, 35, 50, 65, 80, 92, 100], [4.4, 8.8, 15.8, 24.8, 32.8, 38.2, 40.4, 41.2]),
        "a_ci": ([5, 35, 65, 88, 100], [0.8, 1.3, 2.1, 3.4, 4.6]),
        "b_ctrl": ([5, 20, 32, 40, 55, 70, 82, 92, 100], [4.4, 8.8, 14.0, 18.0, 24.2, 28.0, 29.3, 28.9, 28.2]),
        "b_ci": ([5, 35, 65, 88, 100], [0.8, 1.2, 1.8, 2.7, 3.6]),
        "a_tri": (50, (0, 10)),
        "a_cir": (100, (-5, 10)),
        "b_tri": (40, (0, 10)),
        "b_cir": (82, (0, 10)),
    },
    {
        "key": "cap",
        "grid": (1, 0),
        "title": "顶盖区 (n = 3,739,910)",
        "short": "顶盖区",
        "side": "right",
        "ylim": (0, 51.0),
        "yticks": [0, 10, 20, 30, 40, 50],
        "dylim": (-0.78, 1.65),
        "dyticks": [0, 1.0],
        "dytick_labels": ["0%", "1.0%"],
        "a_ctrl": ([5, 10, 15, 23, 34, 46, 60, 75, 90, 100], [10.0, 15.8, 22.8, 32.5, 38.0, 34.0, 24.5, 15.8, 9.8, 7.6]),
        "a_ci": ([5, 20, 40, 70, 100], [1.4, 2.0, 2.5, 2.2, 1.5]),
        "b_ctrl": ([5, 11, 16, 25, 38, 52, 68, 84, 100], [7.5, 10.8, 14.0, 18.6, 21.2, 18.2, 12.2, 6.8, 3.4]),
        "b_ci": ([5, 20, 40, 70, 100], [1.0, 1.4, 1.8, 1.5, 1.0]),
        "a_tri": (15, (0, 10)),
        "a_cir": (34, (-3, 10)),
        "b_tri": (16, (2, 10)),
        "b_cir": (38, (2, 10)),
    },
    {
        "key": "base",
        "grid": (1, 1),
        "title": "基座区 (n = 2,096,716)",
        "short": "基座区",
        "side": "left",
        "ylim": (0, 31.5),
        "yticks": [0, 10, 20, 30],
        "dylim": (-0.06, 0.56),
        "dyticks": [0, 0.2, 0.4],
        "dytick_labels": ["0%", "0.2%", "0.4%"],
        "a_ctrl": ([5, 18, 30, 42, 56, 72, 86, 100], [1.6, 4.4, 8.8, 14.8, 21.0, 25.4, 27.1, 27.6]),
        "a_ci": ([5, 30, 60, 85, 100], [0.4, 0.9, 1.9, 3.2, 4.0]),
        "b_ctrl": ([5, 20, 35, 52, 66, 80, 91, 100], [1.3, 3.0, 6.4, 12.2, 16.8, 19.6, 20.2, 19.9]),
        "b_ci": ([5, 30, 60, 85, 100], [0.4, 0.8, 1.6, 2.6, 3.2]),
        "a_tri": (42, (-2, 10)),
        "a_cir": (100, (-5, 9)),
        "b_tri": (52, (0, 10)),
        "b_cir": (91, (0, 9)),
    },
    {
        "key": "joint",
        "grid": (1, 2),
        "title": "转接区 (n = 2,355,438)",
        "short": "转接区",
        "side": "left",
        "ylim": (0, 31.5),
        "yticks": [0, 10, 20, 30],
        "dylim": (-0.26, 0.68),
        "dyticks": [0, 0.5],
        "dytick_labels": ["0%", "0.5%"],
        "a_ctrl": ([5, 15, 30, 45, 61, 75, 90, 100], [5.5, 8.8, 16.5, 23.6, 26.2, 25.0, 22.8, 21.0]),
        "a_ci": ([5, 30, 60, 85, 100], [0.8, 1.3, 1.8, 2.3, 2.8]),
        "b_ctrl": ([5, 15, 32, 46, 63, 76, 90, 100], [5.0, 7.6, 13.8, 19.0, 21.2, 20.0, 17.5, 15.2]),
        "b_ci": ([5, 30, 60, 85, 100], [0.7, 1.1, 1.5, 1.9, 2.3]),
        "a_tri": (30, (0, 10)),
        "a_cir": (61, (-3, 9)),
        "b_tri": (32, (3, -13)),
        "b_cir": (63, (4, 9)),
    },
    {
        "key": "effector",
        "grid": (2, 0),
        "title": "末端区 (n = 1,477,684)",
        "short": "末端区",
        "side": "left",
        "ylim": (0, 31.5),
        "yticks": [0, 10, 20, 30],
        "dylim": (-0.38, 0.62),
        "dyticks": [0, 0.5],
        "dytick_labels": ["0%", "0.5%"],
        "a_ctrl": ([5, 20, 35, 49, 60, 72, 86, 100], [1.6, 3.6, 8.2, 14.8, 19.4, 21.3, 19.4, 15.2]),
        "a_ci": ([5, 30, 55, 75, 100], [0.4, 0.8, 1.8, 2.5, 3.0]),
        "b_ctrl": ([5, 20, 35, 52, 62, 72, 86, 100], [1.5, 3.2, 5.8, 10.2, 12.6, 13.6, 12.0, 9.2]),
        "b_ci": ([5, 30, 55, 75, 100], [0.4, 0.7, 1.4, 1.9, 2.2]),
        "a_tri": (49, (-2, 10)),
        "a_cir": (72, (-2, 10)),
        "b_tri": (52, (4, -13)),
        "b_cir": (72, (4, 10)),
    },
    {
        "key": "support",
        "grid": (2, 1),
        "title": "支脚区 (n = 1,456,938)",
        "short": "支脚区",
        "side": "left",
        "ylim": (0, 31.5),
        "yticks": [0, 10, 20, 30],
        "dylim": (-0.38, 0.64),
        "dyticks": [0, 0.5],
        "dytick_labels": ["0%", "0.5%"],
        "a_ctrl": ([5, 20, 32, 40, 55, 71, 86, 100], [2.2, 5.4, 10.6, 14.8, 21.2, 23.8, 21.8, 17.8]),
        "a_ci": ([5, 30, 55, 75, 100], [0.5, 1.0, 2.1, 2.9, 3.4]),
        "b_ctrl": ([5, 20, 32, 39, 55, 74, 88, 100], [2.2, 4.9, 8.2, 10.6, 15.2, 17.6, 16.4, 14.8]),
        "b_ci": ([5, 30, 55, 75, 100], [0.5, 0.9, 1.6, 2.2, 2.7]),
        "a_tri": (40, (0, 10)),
        "a_cir": (71, (-3, 10)),
        "b_tri": (39, (0, -14)),
        "b_cir": (74, (4, 10)),
    },
    {
        "key": "midbay",
        "grid": (2, 2),
        "title": "中舱区 (n = 2,655,669)",
        "short": "中舱区",
        "side": "right",
        "ylim": (0, 21.0),
        "yticks": [0, 5, 10, 15, 20],
        "dylim": (-0.33, 0.56),
        "dyticks": [-0.2, 0, 0.2, 0.4],
        "dytick_labels": ["-0.2%", "0%", "0.2%", "0.4%"],
        "a_ctrl": ([5, 9, 15, 23, 35, 50, 66, 82, 100], [11.6, 13.8, 16.2, 17.4, 15.0, 11.2, 9.2, 8.6, 8.4]),
        "a_ci": ([5, 25, 50, 75, 100], [0.9, 1.2, 1.1, 1.1, 1.4]),
        "b_ctrl": ([5, 15, 30, 46, 62, 78, 92, 100], [9.6, 9.1, 8.8, 8.6, 7.6, 6.1, 4.5, 4.0]),
        "b_ci": ([5, 25, 50, 75, 100], [0.7, 0.8, 0.7, 0.7, 0.8]),
        "a_tri": (9, (4, 8)),
        "a_cir": (23, (0, 9)),
        "b_tri": None,
        "b_cir": (5, (6, -12)),
    },
    {
        "key": "link",
        "grid": (3, 0),
        "title": "连杆区 (n = 1,189,271)",
        "short": "连杆区",
        "side": "left",
        "ylim": (0, 21.0),
        "yticks": [0, 5, 10, 15, 20],
        "dylim": (-0.38, 0.62),
        "dyticks": [0, 0.5],
        "dytick_labels": ["0%", "0.5%"],
        "a_ctrl": ([5, 15, 26, 37, 48, 59, 72, 86, 100], [0.4, 1.5, 4.0, 8.8, 13.6, 15.2, 12.8, 8.6, 5.2]),
        "a_ci": ([5, 25, 45, 65, 85, 100], [0.2, 0.5, 1.1, 1.8, 1.6, 1.2]),
        "b_ctrl": ([5, 15, 26, 37, 48, 58, 72, 86, 100], [0.5, 1.8, 4.3, 8.0, 11.8, 13.2, 10.6, 6.5, 3.4]),
        "b_ci": ([5, 25, 45, 65, 85, 100], [0.2, 0.4, 0.9, 1.5, 1.3, 0.9]),
        "a_tri": (37, (0, 10)),
        "a_cir": (59, (0, 10)),
        "b_tri": (37, (0, -14)),
        "b_cir": (58, (3, -13)),
    },
    {
        "key": "frontbay",
        "grid": (3, 1),
        "title": "前舱区 (n = 1,330,842)",
        "short": "前舱区",
        "side": "left",
        "ylim": (0, 21.0),
        "yticks": [0, 5, 10, 15, 20],
        "dylim": (-0.06, 0.28),
        "dyticks": [0, 0.1, 0.2],
        "dytick_labels": ["0%", "0.1%", "0.2%"],
        "a_ctrl": ([5, 20, 35, 50, 62, 76, 90, 100], [4.6, 7.1, 9.2, 10.6, 11.0, 11.8, 13.8, 15.8]),
        "a_ci": ([5, 30, 60, 85, 100], [0.6, 1.0, 1.8, 3.0, 4.2]),
        "b_ctrl": ([5, 16, 31, 44, 55, 70, 85, 100], [2.6, 4.7, 8.2, 11.0, 11.9, 11.5, 11.2, 10.8]),
        "b_ci": ([5, 30, 60, 85, 100], [0.5, 0.9, 1.7, 2.5, 3.1]),
        "a_tri": (100, (-6, 10)),
        "a_cir": None,
        "b_tri": (31, (0, 10)),
        "b_cir": (55, (0, 10)),
    },
    {
        "key": "panel",
        "grid": (3, 2),
        "title": "面板区 (n = 1,622,382)",
        "short": "面板区",
        "side": "left",
        "ylim": (0, 4.55),
        "yticks": [0, 1, 2, 3, 4],
        "dylim": (-0.065, 0.062),
        "dyticks": [0],
        "dytick_labels": ["0%"],
        "a_ctrl": ([5, 13, 21, 33, 45, 60, 75, 90, 100], [0.98, 1.42, 1.86, 2.34, 2.52, 2.15, 1.62, 1.05, 0.72]),
        "a_ci": ([5, 22, 45, 70, 100], [0.30, 0.78, 1.42, 1.05, 0.55]),
        "b_ctrl": ([5, 14, 28, 41, 58, 76, 92, 100], [0.85, 1.02, 1.15, 1.22, 1.04, 0.74, 0.50, 0.44]),
        "b_ci": ([5, 22, 45, 70, 100], [0.22, 0.52, 0.88, 0.58, 0.30]),
        "a_tri": (21, (0, 9)),
        "a_cir": (45, (0, 9)),
        "b_tri": (14, (0, -13)),
        "b_cir": (41, (0, 9)),
    },
]


def _style_clean_axis(ax, hide_x=False):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#333333")
    ax.spines["bottom"].set_color("#333333")
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)
    ax.tick_params(axis="both", which="major", labelsize=8.0, length=3.0, width=0.75, color="#333333", labelcolor="#222222", pad=2.5)
    if hide_x:
        ax.tick_params(axis="x", labelbottom=False)


def main():
    col_a, col_b, zone_colors, hi_color = _resolve_colors()
    col_a_txt = _darken(col_a, 0.85)
    col_b_txt = _darken(col_b, 0.80)

    # Exact aspect ratio matching 2164x2117 (AR = 1.0222)
    fig = plt.figure(figsize=(11.2, 10.95), facecolor="#FFFFFF")

    # Invisible full-figure anchor to lock aspect ratio under bbox_inches='tight'
    anchor_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    anchor_ax.set_xticks([])
    anchor_ax.set_yticks([])
    anchor_ax.set_xlim(0, 1)
    anchor_ax.set_ylim(0, 1)
    anchor_ax.plot([0.002, 0.998], [0.002, 0.998], marker=".", markersize=0.6, linestyle="none", color="#FFFFFF", alpha=0.01)

    outer = gridspec.GridSpec(
        4, 3,
        figure=fig,
        left=0.068, right=0.985,
        top=0.962, bottom=0.105,
        wspace=0.19, hspace=0.29,
    )

    # Precompute curves for all 11 panels
    computed = {}
    for spec in PANEL_SPECS:
        ya, hwa, dya = _build_curve(X_GRID, spec["a_ctrl"][0], spec["a_ctrl"][1], spec["a_ci"][0], spec["a_ci"][1])
        yb, hwb, dyb = _build_curve(X_GRID, spec["b_ctrl"][0], spec["b_ctrl"][1], spec["b_ci"][0], spec["b_ci"][1])
        computed[spec["key"]] = (ya, hwa, dya, yb, hwb, dyb)

    # ------------------------------------------------------------------
    # Panel (0, 0): Combined overview (all 11 zones, both groups mean)
    # ------------------------------------------------------------------
    ax0 = fig.add_subplot(outer[0, 0])
    _style_clean_axis(ax0)
    ax0.set_xlim(5, 100)
    ax0.set_ylim(0, 51.5)
    ax0.set_xticks([10, 20, 30, 40, 50, 60, 70, 80, 90, 100])
    ax0.set_yticks([0, 10, 20, 30, 40])
    ax0.set_yticklabels(["0%", "10%", "20%", "30%", "40%"])
    ax0.set_title("全测点汇总（双组）", fontsize=10.2, color="#1A1A1A", pad=7)
    ax0.set_ylabel("预估触发率", fontsize=9.4, color="#1A1A1A", labelpad=5)

    # Legend ordering: 3 columns matching original row/col scan
    legend_order = [
        "beam", "hinge", "cap",
        "base", "joint", "effector",
        "support", "midbay", "link",
        "frontbay", "panel",
    ]
    spec_by_key = {s["key"]: s for s in PANEL_SPECS}
    handles = []
    for k in legend_order:
        ya, hwa, _, yb, hwb, _ = computed[k]
        ym = 0.5 * (ya + yb)
        hm = 0.36 * (hwa + hwb)
        c = zone_colors[k]
        ax0.fill_between(X_GRID, np.clip(ym - hm, 0, None), ym + hm, color=c, alpha=0.14, linewidth=0, zorder=2)
        ln, = ax0.plot(X_GRID, ym, color=c, linewidth=1.75, label=spec_by_key[k]["short"], zorder=3)
        handles.append(ln)

    ax0.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(-0.01, 1.04),
        ncol=3,
        frameon=False,
        fontsize=7.7,
        handlelength=1.1,
        handletextpad=0.45,
        columnspacing=0.95,
        labelspacing=0.30,
    )

    # ------------------------------------------------------------------
    # Remaining 11 panels (each split into upper curve + lower derivative)
    # ------------------------------------------------------------------
    xticks = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    for spec in PANEL_SPECS:
        r, c = spec["grid"]
        sub_gs = gridspec.GridSpecFromSubplotSpec(
            2, 1, subplot_spec=outer[r, c],
            height_ratios=[2.75, 1.0],
            hspace=0.22,
        )
        ax_top = fig.add_subplot(sub_gs[0])
        ax_bot = fig.add_subplot(sub_gs[1])

        _style_clean_axis(ax_top, hide_x=False)
        _style_clean_axis(ax_bot, hide_x=False)

        ya, hwa, dya, yb, hwb, dyb = computed[spec["key"]]

        # Top subplot: curve + CI band
        ax_top.set_xlim(5, 100)
        ax_top.set_ylim(*spec["ylim"])
        ax_top.set_xticks(xticks)
        ax_top.set_xticklabels([str(v) for v in xticks], fontsize=7.6)
        ax_top.set_yticks(spec["yticks"])
        ax_top.set_yticklabels([f"{v}%" for v in spec["yticks"]])
        ax_top.set_title(spec["title"], fontsize=10.2, color="#1A1A1A", pad=7)

        ax_top.fill_between(X_GRID, np.clip(ya - hwa, 0, None), ya + hwa, color=col_a, alpha=0.22, linewidth=0, zorder=2)
        ax_top.fill_between(X_GRID, np.clip(yb - hwb, 0, None), yb + hwb, color=col_b, alpha=0.20, linewidth=0, zorder=2)
        ax_top.plot(X_GRID, ya, color=col_a, linewidth=2.55, zorder=4)
        ax_top.plot(X_GRID, yb, color=col_b, linewidth=2.55, zorder=3)

        # Lower subplot: derivative (change per year)
        ax_bot.set_xlim(5, 100)
        ax_bot.set_ylim(*spec["dylim"])
        ax_bot.set_xticks(xticks)
        ax_bot.set_xticklabels(["" for _ in xticks])
        ax_bot.tick_params(axis="x", length=0)
        ax_bot.set_yticks(spec["dyticks"])
        ax_bot.set_yticklabels(spec["dytick_labels"])
        ax_bot.axhline(0.0, color="#B1B3B0", linewidth=1.35, zorder=1)
        ax_bot.plot(X_GRID, dya, color=col_a, linewidth=1.65, zorder=4)
        ax_bot.plot(X_GRID, dyb, color=col_b, linewidth=1.65, zorder=3)

        # Place markers & vertical dashed lines using exact annotated ages
        def _annotate_marker(ax_u, ax_l, x_arr, y_arr, dy_arr, spec_pt, mkr, color, txt_color, is_peak_val):
            if spec_pt is None:
                return
            age_val, (dx, dy) = spec_pt
            idx = int(np.argmin(np.abs(x_arr - age_val)))
            xv = x_arr[idx]
            yv = y_arr[idx]
            dyv = dy_arr[idx]

            if is_peak_val:
                # Vertical dashed line in upper plot from curve down to 0%
                ax_u.plot([xv, xv], [0.0, yv], linestyle="--", linewidth=1.25, color=color, zorder=3.5)
            else:
                # Vertical dashed line in lower plot from derivative curve down to 0%
                ax_l.plot([xv, xv], [0.0, dyv], linestyle="--", linewidth=1.15, color=color, zorder=2.5)

            ax_u.plot(
                [xv], [yv],
                marker=mkr,
                markersize=6.2 if mkr == "o" else 6.8,
                markerfacecolor="#FFFFFF",
                markeredgecolor=color,
                markeredgewidth=1.85,
                zorder=6,
                clip_on=False,
            )

            # Avoid right-edge clipping for age=100
            ha = "center"
            if age_val >= 98:
                ha = "right"
            elif age_val <= 6:
                ha = "left"

            ax_u.annotate(
                f"{age_val}",
                xy=(xv, yv),
                xytext=(dx, dy),
                textcoords="offset points",
                fontsize=7.8,
                color=txt_color,
                ha=ha,
                va="center",
                zorder=7,
            )

        _annotate_marker(ax_top, ax_bot, X_GRID, ya, dya, spec["a_tri"], "^", col_a, col_a_txt, False)
        _annotate_marker(ax_top, ax_bot, X_GRID, ya, dya, spec["a_cir"], "o", col_a, col_a_txt, True)
        _annotate_marker(ax_top, ax_bot, X_GRID, yb, dyb, spec["b_tri"], "^", col_b, col_b_txt, False)
        _annotate_marker(ax_top, ax_bot, X_GRID, yb, dyb, spec["b_cir"], "o", col_b, col_b_txt, True)

        # Inset modular unit schematic icon
        _draw_chassis_icon(ax_top, spec["key"], hi_color=hi_color, side=spec["side"])

        # Row-edge Y-axis labels (col 0 only)
        if c == 0:
            ax_top.set_ylabel("预估触发率", fontsize=9.4, color="#1A1A1A", labelpad=5)
            ax_bot.set_ylabel("年均变化率", fontsize=9.0, color="#1A1A1A", labelpad=5)

        # Bottom-row X-axis labels
        if r == 3:
            ax_bot.set_xlabel("服役周期", fontsize=9.4, color="#1A1A1A", labelpad=5)

    # ------------------------------------------------------------------
    # Global bottom legend (matching original 2-tier layout)
    # ------------------------------------------------------------------
    leg_ax = fig.add_axes([0.24, 0.012, 0.56, 0.068], frameon=False)
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.set_xticks([])
    leg_ax.set_yticks([])

    # Tier 1: Group A (orange) and Group B (teal) swatches
    def _draw_group_swatch(x, y, label, col):
        rect = patches.Rectangle((x, y - 0.10), 0.032, 0.21, facecolor=col, alpha=0.25, edgecolor=col, linewidth=0.75)
        leg_ax.add_patch(rect)
        leg_ax.plot([x + 0.002, x + 0.030], [y + 0.005, y + 0.005], color=col, linewidth=2.2)
        leg_ax.text(x + 0.044, y + 0.002, label, fontsize=9.6, color="#1A1A1A", va="center", ha="left")

    _draw_group_swatch(0.30, 0.72, "组别 A", col_a)
    _draw_group_swatch(0.49, 0.72, "组别 B", col_b)

    # Tier 2: Marker definitions (stacked orange/teal triangle and circle)
    def _draw_marker_key(x, y, mkr, line1, line2):
        ms = 6.2 if mkr == "o" else 6.8
        leg_ax.plot([x], [y + 0.09], marker=mkr, markersize=ms, markerfacecolor="#FFFFFF", markeredgecolor=col_a, markeredgewidth=1.8)
        leg_ax.plot([x], [y - 0.10], marker=mkr, markersize=ms, markerfacecolor="#FFFFFF", markeredgecolor=col_b, markeredgewidth=1.8)
        leg_ax.text(x + 0.024, y + 0.085, line1, fontsize=8.8, color="#1A1A1A", va="center", ha="left")
        leg_ax.text(x + 0.024, y - 0.105, line2, fontsize=8.8, color="#1A1A1A", va="center", ha="left")

    _draw_marker_key(0.22, 0.23, "^", "最大年增率", "对应周期")
    _draw_marker_key(0.48, 0.23, "o", "峰值触发率", "对应周期")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
