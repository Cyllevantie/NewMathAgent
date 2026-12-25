import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Wedge
from matplotlib.path import Path as MplPath
import matplotlib.patches as mpatches
import matplotlib.colors as mcolors
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(hex_color, factor=0.52):
    rgb = np.array(mcolors.to_rgb(hex_color))
    # Shift slightly toward a richer deep tone while preserving hue
    hsv = mcolors.rgb_to_hsv(rgb)
    hsv[1] = min(1.0, hsv[1] * 1.18 + 0.12)
    hsv[2] = max(0.18, hsv[2] * factor)
    return mcolors.to_hex(mcolors.hsv_to_rgb(hsv))


def _resolve_colors():
    # Original exact sampled colors from Nature Fig. 2
    c_blue = "#8CCEEA"
    c_pink = "#EF8889"
    c_blue_dark = "#273A80"
    c_pink_dark = "#6E2874"
    c_icon = "#08080A"
    c_divider = "#8E9298"
    c_axis = "#23252A"
    c_text = "#0B0C0E"

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 2:
            c_blue = pal[0]
            c_pink = pal[1]
            c_blue_dark = _darken(c_blue, 0.46)
            c_pink_dark = _darken(c_pink, 0.46)
        if len(pal) >= 4:
            c_icon = _darken(pal[3], 0.42)
        elif len(pal) >= 3:
            c_icon = _darken(pal[2], 0.42)
    elif env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c_blue = mcolors.to_hex(cmap(0.22))
        c_pink = mcolors.to_hex(cmap(0.78))
        c_blue_dark = _darken(c_blue, 0.46)
        c_pink_dark = _darken(c_pink, 0.46)
        c_icon = _darken(mcolors.to_hex(cmap(0.45)), 0.36)

    return {
        "blue": c_blue,
        "pink": c_pink,
        "blue_dark": c_blue_dark,
        "pink_dark": c_pink_dark,
        "icon": c_icon,
        "divider": c_divider,
        "axis": c_axis,
        "text": c_text,
    }


def _sample_strip(rng, center, ci_lo, ci_hi, pill_lo, pill_hi, tail_lo, tail_hi, n=1800):
    """Generate a dense posterior-like horizontal pill distribution matching the Nature strip look."""
    n_core = int(n * 0.74)
    n_mid = int(n * 0.21)
    n_tail = n - n_core - n_mid

    # Dense uniform-like inner core tapered smoothly with Beta(1.8, 1.8)
    u = rng.beta(1.65, 1.65, size=n_core)
    x_core = pill_lo + u * (pill_hi - pill_lo)

    # Wider fill between pill edges and near-tail bounds
    u2 = rng.beta(2.6, 2.6, size=n_mid)
    x_mid = tail_lo + u2 * (tail_hi - tail_lo)

    # Sparse outer outliers mimicking MCMC extreme draws
    n_l = n_tail // 2
    n_r = n_tail - n_l
    left_span = max(0.03, (pill_lo - tail_lo))
    right_span = max(0.03, (tail_hi - pill_hi))
    x_l = pill_lo - rng.exponential(scale=left_span * 0.55, size=n_l)
    x_r = pill_hi + rng.exponential(scale=right_span * 0.55, size=n_r)
    x_l = np.clip(x_l, tail_lo - left_span * 0.35, pill_lo)
    x_r = np.clip(x_r, pill_hi, tail_hi + right_span * 0.35)

    x = np.concatenate([x_core, x_mid, x_l, x_r])
    # Slightly taper vertical height near extreme outer edges while keeping a crisp flat-topped pill body
    norm_dist = np.abs(x - center) / max(1e-6, max(center - pill_lo, pill_hi - center))
    taper = np.where(norm_dist <= 0.86, 1.0, np.clip(1.0 - 0.62 * (norm_dist - 0.86) / 0.55, 0.22, 1.0))
    y_jit = rng.uniform(-1.0, 1.0, size=n) * 0.058 * taper
    return x, y_jit


def _make_icon_mapper(ax, fig, cx, cy, scale_in):
    """Map local icon coords (u, v) in [-1, 1] to undistorted data coords inside ax."""
    pos = ax.get_position()
    fw, fh = fig.get_size_inches()
    aw_in = pos.width * fw
    ah_in = pos.height * fh
    xlim = ax.get_xlim()
    ylim = ax.get_ylim()
    dx_per_in = (xlim[1] - xlim[0]) / aw_in
    dy_per_in = (ylim[1] - ylim[0]) / ah_in

    def xy(u, v):
        return (cx + u * scale_in * dx_per_in, cy + v * scale_in * dy_per_in)

    def dxy(du, dv):
        return (du * scale_in * dx_per_in, dv * scale_in * dy_per_in)

    return xy, dxy


def _poly(ax, xy_fn, pts, color, z=3, ec="none", lw=0.0):
    mapped = [xy_fn(u, v) for u, v in pts]
    ax.add_patch(Polygon(mapped, closed=True, facecolor=color, edgecolor=ec, linewidth=lw, zorder=z, joinstyle="round"))


def _ellipse(ax, xy_fn, dxy_fn, u, v, r_u, r_v=None, color="#000000", z=3, ec="none", lw=0.0):
    if r_v is None:
        r_v = r_u
    cx, cy = xy_fn(u, v)
    w, h = dxy_fn(2.0 * r_u, 2.0 * r_v)
    ax.add_patch(mpatches.Ellipse((cx, cy), w, h, facecolor=color, edgecolor=ec, linewidth=lw, zorder=z))


def _draw_emblem_structure(ax, fig, cx, cy, scale_in, color):
    """Row 1: Clean geometric layered hierarchy / hexagonal cluster emblem (domain-neutral)."""
    xy, dxy = _make_icon_mapper(ax, fig, cx, cy, scale_in)

    def hex_pts(u0, v0, r):
        ang = np.deg2rad(np.array([30, 90, 150, 210, 270, 330]))
        return [(u0 + r * np.cos(a), v0 + r * np.sin(a)) for a in ang]

    # Outer concentric structural frame rings (back layer)
    _poly(ax, xy, hex_pts(-0.22, 0.34, 0.44), color=color, z=2)
    _poly(ax, xy, hex_pts(-0.22, 0.34, 0.25), color="#FFFFFF", z=3)
    _poly(ax, xy, hex_pts(-0.22, 0.34, 0.12), color=color, z=4)

    # Flared support column under back module
    _poly(ax, xy, [(-0.31, -0.06), (-0.13, -0.06), (-0.10, -0.44), (-0.34, -0.44)], color=color, z=2)

    # Front overlapping hexagon module with crisp white halo separation
    _poly(ax, xy, hex_pts(0.28, -0.04, 0.47), color="#FFFFFF", z=4)
    _poly(ax, xy, hex_pts(0.28, -0.04, 0.38), color=color, z=5)
    _poly(ax, xy, hex_pts(0.28, -0.04, 0.20), color="#FFFFFF", z=6)
    _poly(ax, xy, hex_pts(0.28, -0.04, 0.09), color=color, z=7)

    # Front flared pedestal
    _poly(
        ax, xy,
        [(0.20, -0.38), (0.36, -0.38), (0.39, -0.68), (0.49, -0.82), (0.07, -0.82), (0.17, -0.68)],
        color=color, z=5, ec="#FFFFFF", lw=1.2,
    )

    # Lower-left minimal stepped geometric signal bars / diamond node triad
    bar_specs = [
        (-0.74, -0.66, 0.16, 0.24),
        (-0.50, -0.66, 0.16, 0.40),
        (-0.26, -0.66, 0.16, 0.56),
    ]
    for u0, v_b, w, h in bar_specs:
        _poly(ax, xy, [(u0 - 0.04, v_b - 0.04), (u0 + w + 0.04, v_b - 0.04),
                       (u0 + w + 0.04, v_b + h + 0.04), (u0 - 0.04, v_b + h + 0.04)], color="#FFFFFF", z=6)
        _poly(ax, xy, [(u0, v_b), (u0 + w, v_b), (u0 + w, v_b + h), (u0, v_b + h)], color=color, z=7)
    # Base datum bar connecting the mini triad
    _poly(ax, xy, [(-0.78, -0.80), (-0.04, -0.80), (-0.04, -0.71), (-0.78, -0.71)], color=color, z=7)
    # Small diamond highlight node atop right bar
    _poly(ax, xy, [(-0.18, 0.05), (-0.08, -0.05), (-0.18, -0.15), (-0.28, -0.05)], color="#FFFFFF", z=7)
    _poly(ax, xy, [(-0.18, 0.02), (-0.11, -0.05), (-0.18, -0.12), (-0.25, -0.05)], color=color, z=8)


def _draw_emblem_route(ax, fig, cx, cy, scale_in, color):
    """Row 2: Winding S-corridor between three minimalist geometric station blocks."""
    xy, dxy = _make_icon_mapper(ax, fig, cx, cy, scale_in)

    # Winding perspective S-curve corridor (left edge & right edge in local coords)
    t = np.linspace(0.0, 1.0, 90)
    # Centerline sweeps left-right-left as it rises from bottom to top
    x_c = 0.06 + 0.30 * np.sin(np.pi * (t - 0.10)) - 0.24 * (t ** 1.4)
    y_c = -0.84 + 1.38 * t
    half_w = 0.34 * (1.0 - 0.68 * t) ** 0.85 + 0.035

    left_edge = list(zip(x_c - half_w, y_c))
    right_edge = list(zip(x_c + half_w, y_c))[::-1]
    _poly(ax, xy, left_edge + right_edge, color=color, z=2)

    # Crisp white center stripe tapering toward top
    stripe_hw = 0.048 * (1.0 - 0.55 * t)
    s_left = list(zip(x_c - stripe_hw, y_c))
    s_right = list(zip(x_c + stripe_hw, y_c))[::-1]
    _poly(ax, xy, s_left + s_right, color="#FFFFFF", z=3)

    # Helper for minimalist pitched-roof geometric station block
    def draw_station(u0, v0, sc):
        # White halo background
        halo = [
            (u0 - 0.27 * sc, v0 + 0.06 * sc),
            (u0, v0 + 0.33 * sc),
            (u0 + 0.27 * sc, v0 + 0.06 * sc),
            (u0 + 0.20 * sc, v0 + 0.03 * sc),
            (u0 + 0.20 * sc, v0 - 0.27 * sc),
            (u0 - 0.20 * sc, v0 - 0.27 * sc),
            (u0 - 0.20 * sc, v0 + 0.03 * sc),
        ]
        _poly(ax, xy, halo, color="#FFFFFF", z=4, ec="#FFFFFF", lw=1.8)
        # Main block body
        body = [
            (u0 - 0.17 * sc, v0 + 0.06 * sc),
            (u0 + 0.17 * sc, v0 + 0.06 * sc),
            (u0 + 0.17 * sc, v0 - 0.24 * sc),
            (u0 - 0.17 * sc, v0 - 0.24 * sc),
        ]
        _poly(ax, xy, body, color=color, z=5)
        # Crisp pitched roof with overhang
        roof = [
            (u0 - 0.25 * sc, v0 + 0.04 * sc),
            (u0, v0 + 0.29 * sc),
            (u0 + 0.25 * sc, v0 + 0.04 * sc),
            (u0 + 0.20 * sc, v0 + 0.01 * sc),
            (u0, v0 + 0.20 * sc),
            (u0 - 0.20 * sc, v0 + 0.01 * sc),
        ]
        _poly(ax, xy, roof, color=color, z=6)
        # Small white window cutout inside body
        win = [
            (u0 - 0.055 * sc, v0 - 0.01 * sc),
            (u0 + 0.055 * sc, v0 - 0.01 * sc),
            (u0 + 0.055 * sc, v0 - 0.12 * sc),
            (u0 - 0.055 * sc, v0 - 0.12 * sc),
        ]
        _poly(ax, xy, win, color="#FFFFFF", z=6)
        # Bottom door slot cutout
        door = [
            (u0 - 0.045 * sc, v0 - 0.14 * sc),
            (u0 + 0.045 * sc, v0 - 0.14 * sc),
            (u0 + 0.045 * sc, v0 - 0.25 * sc),
            (u0 - 0.045 * sc, v0 - 0.25 * sc),
        ]
        _poly(ax, xy, door, color="#FFFFFF", z=6)

    draw_station(-0.42, 0.56, 0.90)
    draw_station(0.45, 0.16, 1.05)
    draw_station(-0.56, -0.34, 1.24)


def _draw_emblem_progress(ax, fig, cx, cy, scale_in, color):
    """Row 3: Three minimalist ascending geometric node-pillars over a rising diagonal arrow."""
    xy, dxy = _make_icon_mapper(ax, fig, cx, cy, scale_in)

    # Diagonal rising arrow beneath the pillars
    shaft = [
        (-0.84, -0.78),
        (0.56, -0.26),
        (0.53, -0.14),
        (-0.87, -0.66),
    ]
    _poly(ax, xy, shaft, color=color, z=3)
    head = [
        (0.45, -0.02),
        (0.88, -0.06),
        (0.56, -0.40),
    ]
    _poly(ax, xy, head, color=color, z=3)

    # Three crisp geometric node-pillars aligned parallel to the slope
    pillars = [
        (-0.46, 0.02, 0.88),  # u, base_offset, height_scale
        (0.02, 0.14, 0.80),
        (0.44, 0.26, 0.72),
    ]
    # Actually give strong progressive contrast (left shorter -> right taller matches rising arrow cleanly,
    # while filling the exact same upper-left to upper-right silhouette balance!)
    specs = [
        (-0.52, -0.42, 0.72, 0.22),
        (-0.04, -0.24, 0.84, 0.23),
        (0.44, -0.04, 0.94, 0.24),
    ]
    # Override to mirror iconic tall-left to neat-right perspective spacing? Wait, ascending looks super crisp for 发展指数!
    for u0, v_bot, h_bar, w_half in specs:
        v_top = v_bot + h_bar
        # Rounded torso/bar block
        bar_pts = [
            (u0 - w_half * 0.72, v_bot),
            (u0 + w_half * 0.72, v_bot),
            (u0 + w_half * 0.72, v_top - 0.18),
            (u0 + w_half * 0.98, v_top - 0.14),
            (u0 + w_half * 0.98, v_top + 0.06),
            (u0 + w_half * 0.62, v_top + 0.14),
            (u0 - w_half * 0.62, v_top + 0.14),
            (u0 - w_half * 0.98, v_top + 0.06),
            (u0 - w_half * 0.98, v_top - 0.14),
            (u0 - w_half * 0.72, v_top - 0.18),
        ]
        _poly(ax, xy, bar_pts, color=color, z=4, ec="#FFFFFF", lw=1.2)
        # Subtle inner slot lines to echo minimalist stepped structure
        p_l1, p_l2 = xy(u0 - w_half * 0.50, v_bot + 0.04), xy(u0 - w_half * 0.50, v_top - 0.22)
        p_r1, p_r2 = xy(u0 + w_half * 0.50, v_bot + 0.04), xy(u0 + w_half * 0.50, v_top - 0.22)
        ax.plot([p_l1[0], p_l2[0]], [p_l1[1], p_l2[1]], color="#FFFFFF", lw=1.0, zorder=5)
        ax.plot([p_r1[0], p_r2[0]], [p_r1[1], p_r2[1]], color="#FFFFFF", lw=1.0, zorder=5)
        # Top circular node cap
        _ellipse(ax, xy, dxy, u0, v_top + 0.29, 0.125, color="#FFFFFF", z=4)
        _ellipse(ax, xy, dxy, u0, v_top + 0.29, 0.105, color=color, z=5)


def _draw_emblem_density(ax, fig, cx, cy, scale_in, color):
    """Row 4: Staggered 3-row matrix of crisp geometric node-unit silhouettes."""
    xy, dxy = _make_icon_mapper(ax, fig, cx, cy, scale_in)

    def draw_unit(u0, v0, sc, z_base):
        # Rounded dome shoulder block + circular node cap with crisp white separation halo
        hw = 0.20 * sc
        sh_top = v0 + 0.08 * sc
        sh_bot = v0 - 0.23 * sc
        body = [
            (u0 - hw, sh_bot),
            (u0 + hw, sh_bot),
            (u0 + hw, sh_top - 0.08 * sc),
            (u0 + 0.16 * sc, sh_top),
            (u0 - 0.16 * sc, sh_top),
            (u0 - hw, sh_top - 0.08 * sc),
        ]
        _poly(ax, xy, body, color="#FFFFFF", z=z_base, ec="#FFFFFF", lw=2.3)
        _poly(ax, xy, body, color=color, z=z_base + 1)
        _ellipse(ax, xy, dxy, u0, v0 + 0.22 * sc, 0.145 * sc, color="#FFFFFF", z=z_base)
        _ellipse(ax, xy, dxy, u0, v0 + 0.22 * sc, 0.112 * sc, color=color, z=z_base + 1)

    # Row 1 (back): 4 evenly spaced nodes
    for i, u0 in enumerate([-0.54, -0.18, 0.18, 0.54]):
        v0 = 0.50 if i in (0, 3) else 0.56
        draw_unit(u0, v0, 0.88, z_base=2)

    # Row 2 (middle): 4 neatly staggered nodes (symmetric bounds)
    for u0 in [-0.57, -0.19, 0.19, 0.57]:
        draw_unit(u0, 0.02, 0.94, z_base=4)

    # Row 3 (front): 4 bold nodes cleanly aligned
    for u0 in [-0.56, -0.19, 0.19, 0.56]:
        draw_unit(u0, -0.52, 1.00, z_base=6)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cols = _resolve_colors()
    rng = np.random.default_rng(202505)

    # Match exact aspect ratio of original (1049 x 1082 -> ar = 0.9695)
    fig = plt.figure(figsize=(7.2, 7.42), facecolor="#FFFFFF")

    # Layout coordinates tuned for 1:1 visual proportions with original Nature Fig. 2
    ax = fig.add_axes([0.34, 0.105, 0.59, 0.805])
    ax_icon = fig.add_axes([0.005, 0.105, 0.335, 0.805])
    ax_leg = fig.add_axes([0.16, 0.912, 0.81, 0.062])

    # ---- Top Legend ----
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    fw, fh = fig.get_size_inches()
    leg_pos = ax_leg.get_position()
    r_pt_x = 0.023
    r_pt_y = r_pt_x * (leg_pos.width * fw) / (leg_pos.height * fh)

    ax_leg.add_patch(mpatches.Ellipse((0.065, 0.52), 2 * r_pt_x, 2 * r_pt_y, facecolor=cols["blue"], edgecolor="none"))
    ax_leg.text(0.108, 0.52, "响应触发概率", fontsize=14.2, color=cols["text"], va="center", ha="left", fontweight="normal")

    ax_leg.add_patch(mpatches.Ellipse((0.535, 0.52), 2 * r_pt_x, 2 * r_pt_y, facecolor=cols["pink"], edgecolor="none"))
    ax_leg.text(0.578, 0.52, "事件发生频次", fontsize=14.2, color=cols["text"], va="center", ha="left", fontweight="normal")

    # ---- Forest / Strip Data Specification (top to bottom -> row_idx 3, 2, 1, 0) ----
    # Exact visually calibrated coordinates against [-2, -1, 0, 1, 2]
    rows = [
        {
            "label": "结构指数",
            "row": 3,
            "blue": {"mean": 0.28, "ci": (0.06, 0.51), "pill": (-0.15, 0.72), "tail": (-0.30, 0.86)},
            "pink": {"mean": 0.12, "ci": (0.02, 0.23), "pill": (-0.10, 0.35), "tail": (-0.13, 0.39)},
        },
        {
            "label": "阻隔指数",
            "row": 2,
            "blue": {"mean": 0.20, "ci": (-0.18, 0.58), "pill": (-0.55, 0.90), "tail": (-0.75, 1.03)},
            "pink": {"mean": 0.55, "ci": (0.12, 0.98), "pill": (-0.20, 1.30), "tail": (-0.52, 1.58)},
        },
        {
            "label": "发展指数",
            "row": 1,
            "blue": {"mean": -0.32, "ci": (-0.66, 0.03), "pill": (-0.92, 0.28), "tail": (-1.02, 0.37)},
            "pink": {"mean": 0.12, "ci": (-0.12, 0.34), "pill": (-0.35, 0.56), "tail": (-0.42, 0.64)},
        },
        {
            "label": "密度指数",
            "row": 0,
            "blue": {"mean": 0.18, "ci": (-0.08, 0.43), "pill": (-0.28, 0.68), "tail": (-0.36, 0.77)},
            "pink": {"mean": -0.09, "ci": (-0.21, 0.04), "pill": (-0.34, 0.17), "tail": (-0.39, 0.21)},
        },
    ]

    ax.set_xlim(-2.15, 2.15)
    ax.set_ylim(0.08, 4.02)

    # Vertical dashed zero reference line
    ax.plot([0.0, 0.0], [0.08, 3.96], color=cols["axis"], lw=1.05, linestyle=(0, (6, 4.5)), zorder=1)

    # Horizontal gray row dividers extending right to the plot boundary
    for y_div in (1.0, 2.0, 3.0):
        ax.plot([-2.15, 2.15], [y_div, y_div], color=cols["divider"], lw=0.85, zorder=1)

    # Draw posterior jitter strips, CI segments, and diamond point estimates
    for item in rows:
        k = item["row"]
        for key, y_center, c_dots, c_accent in [
            ("blue", k + 0.80, cols["blue"], cols["blue_dark"]),
            ("pink", k + 0.26, cols["pink"], cols["pink_dark"]),
        ]:
            spec = item[key]
            xs, ys = _sample_strip(
                rng,
                center=spec["mean"],
                ci_lo=spec["ci"][0],
                ci_hi=spec["ci"][1],
                pill_lo=spec["pill"][0],
                pill_hi=spec["pill"][1],
                tail_lo=spec["tail"][0],
                tail_hi=spec["tail"][1],
                n=1650,
            )
            ax.scatter(
                xs,
                y_center + ys,
                s=4.5,
                c=c_dots,
                alpha=0.82,
                edgecolors="none",
                linewidths=0,
                rasterized=False,
                zorder=2,
            )
            # Thick rounded CI line
            ax.plot(
                [spec["ci"][0], spec["ci"][1]],
                [y_center, y_center],
                color=c_accent,
                lw=2.65,
                solid_capstyle="round",
                zorder=4,
            )
            # Center diamond estimate
            ax.scatter(
                [spec["mean"]],
                [y_center],
                marker="D",
                s=52,
                c=c_accent,
                edgecolors="none",
                zorder=5,
            )

    # Clean bottom-only axis matching Nature style
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_color(cols["axis"])
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["bottom"].set_bounds(-2, 2)

    ax.set_yticks([])
    ax.set_xticks([-2, -1, 0, 1, 2])
    ax.set_xticklabels(["−2", "−1", "0", "1", "2"], fontsize=13.5, color=cols["text"])
    ax.tick_params(axis="x", which="major", length=14.0, width=0.85, color=cols["axis"], pad=6)
    ax.set_xlabel("效应量", fontsize=14.2, color=cols["text"], labelpad=8)

    # ---- Left Column: Category Labels, Vertical Divider Spine, and Vector Emblems ----
    ax_icon.set_xlim(0.0, 1.0)
    ax_icon.set_ylim(0.08, 4.02)
    ax_icon.axis("off")

    # Vertical thin spine connecting the 3 horizontal gray dividers
    ax_icon.plot([1.0, 1.0], [0.46, 3.56], color=cols["axis"], lw=0.95, clip_on=False, zorder=5)
    # Extend the 3 gray horizontal dividers slightly left to meet the vertical spine cleanly
    for y_div in (1.0, 2.0, 3.0):
        ax_icon.plot([1.0, 1.005], [y_div, y_div], color=cols["divider"], lw=0.85, clip_on=False, zorder=2)

    # Category labels vertically centered cleanly inside each metric band
    for item in rows:
        k = item["row"]
        y_lbl = k + 0.52
        ax_icon.text(
            0.915,
            y_lbl,
            item["label"],
            fontsize=12.6,
            color=cols["text"],
            va="center",
            ha="right",
        )

    # Four undistorted domain-neutral geometric vector emblems
    _draw_emblem_structure(ax_icon, fig, cx=0.31, cy=3.48, scale_in=0.69, color=cols["icon"])
    _draw_emblem_route(ax_icon, fig, cx=0.31, cy=2.48, scale_in=0.67, color=cols["icon"])
    _draw_emblem_progress(ax_icon, fig, cx=0.31, cy=1.50, scale_in=0.66, color=cols["icon"])
    _draw_emblem_density(ax_icon, fig, cx=0.31, cy=0.50, scale_in=0.67, color=cols["icon"])

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
