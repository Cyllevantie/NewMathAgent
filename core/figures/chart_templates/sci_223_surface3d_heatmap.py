import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import FancyArrowPatch, Polygon, Circle, Arc, Rectangle, Wedge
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
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or cust_env)

    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 3)[:6]
        colors = {
            "yellow": pal[0],
            "red": pal[1],
            "magenta": pal[2],
            "green": pal[3],
            "bfp_inner": pal[0],
            "bfp_outer": pal[1],
            "lens1": pal[4],
            "lens2": pal[5],
            "lens3": pal[2],
            "text_yellow": pal[0],
        }
    else:
        colors = {
            "yellow": "#E0DF03",
            "red": "#F20909",
            "magenta": "#E113DD",
            "green": "#2AC81B",
            "bfp_inner": "#FFF800",
            "bfp_outer": "#F20909",
            "lens1": "#7C86C9",
            "lens2": "#B4A8DC",
            "lens3": "#8C82B5",
            "text_yellow": "#B0A600",
        }

    if cmap_env:
        cmap_fwd = plt.get_cmap(cmap_env)
        cmap_bwd = plt.get_cmap(cmap_env)
    else:
        # Exact reference colorbars sampled from original figure
        cmap_fwd = LinearSegmentedColormap.from_list(
            "ref_green",
            [
                (0.00, "#030A00"),
                (0.16, "#164800"),
                (0.34, "#2F9600"),
                (0.54, "#4FE005"),
                (0.72, "#87EA55"),
                (0.88, "#C8F5B0"),
                (1.00, "#FFFFFF"),
            ],
        )
        cmap_bwd = LinearSegmentedColormap.from_list(
            "ref_magenta",
            [
                (0.00, "#070108"),
                (0.14, "#360738"),
                (0.30, "#751277"),
                (0.47, "#AC1EAF"),
                (0.63, "#D536D6"),
                (0.79, "#E87BE9"),
                (0.91, "#F6BDF7"),
                (1.00, "#FFFFFF"),
            ],
        )
    return colors, cmap_fwd, cmap_bwd


def _draw_thick_arrow(ax, p0, p1, color, lw=4.2, head_len=11, head_w=6.2,
                      shrinkA=0, shrinkB=0, zorder=5, ls="-", alpha=1.0):
    arr = FancyArrowPatch(
        p0, p1,
        arrowstyle=f"-|>,head_length={head_len},head_width={head_w}",
        color=color, linewidth=lw, linestyle=ls,
        shrinkA=shrinkA, shrinkB=shrinkB,
        capstyle="round", joinstyle="round",
        mutation_scale=1.0, zorder=zorder, alpha=alpha,
    )
    ax.add_patch(arr)
    return arr


def _draw_double_arrow(ax, p0, p1, color="#111111", lw=1.0, hl=2.8, hw=1.9, zorder=10):
    arr = FancyArrowPatch(
        p0, p1,
        arrowstyle=f"<|-|>,head_length={hl},head_width={hw}",
        color=color, linewidth=lw, shrinkA=0, shrinkB=0,
        mutation_scale=1.0, zorder=zorder,
    )
    ax.add_patch(arr)
    return arr


def _draw_polarization_state(ax, cx, cy, r, mode, fc="white", ec="#111111",
                             lw=1.1, arrow_lw=0.85, hl=2.1, hw=1.5, zorder=8):
    """Draw a polarization state disk (linear, circular, radial, azimuthal)."""
    circ = Circle((cx, cy), r, facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zorder)
    ax.add_patch(circ)
    if mode == "linear":
        # 6 staggered vertical double-headed arrows
        offsets = [
            (-0.56, 0.0, 0.30),
            (-0.20, 0.34, 0.28),
            (-0.20, -0.34, 0.28),
            (0.20, 0.34, 0.28),
            (0.20, -0.34, 0.28),
            (0.56, 0.0, 0.30),
        ]
        for ox, oy, half in offsets:
            _draw_double_arrow(
                ax,
                (cx + ox * r, cy + (oy - half) * r),
                (cx + ox * r, cy + (oy + half) * r),
                color="#111111", lw=arrow_lw, hl=hl, hw=hw, zorder=zorder + 1,
            )
    elif mode == "circular":
        rr = 0.56 * r
        cr = 0.20 * r
        for k in range(6):
            ang = np.deg2rad(90 + k * 60)
            c = Circle((cx + rr * np.cos(ang), cy + rr * np.sin(ang)), cr,
                       facecolor="none", edgecolor="#111111", linewidth=arrow_lw, zorder=zorder + 1)
            ax.add_patch(c)
    elif mode == "radial":
        r_in, r_out = 0.14 * r, 0.80 * r
        for k in range(6):
            ang = np.deg2rad(90 + k * 60)
            p0 = (cx + r_in * np.cos(ang), cy + r_in * np.sin(ang))
            p1 = (cx + r_out * np.cos(ang), cy + r_out * np.sin(ang))
            _draw_double_arrow(ax, p0, p1, color="#111111", lw=arrow_lw, hl=hl, hw=hw, zorder=zorder + 1)
    elif mode == "azimuthal":
        rr = 0.60 * r
        half = 0.28 * r
        for k in range(6):
            ang = np.deg2rad(90 + k * 60)
            tx, ty = -np.sin(ang), np.cos(ang)
            mx, my = cx + rr * np.cos(ang), cy + rr * np.sin(ang)
            p0 = (mx - half * tx, my - half * ty)
            p1 = (mx + half * tx, my + half * ty)
            _draw_double_arrow(ax, p0, p1, color="#111111", lw=arrow_lw, hl=hl, hw=hw, zorder=zorder + 1)


def _draw_bfp_inset(ax_hm, x_frac, y_frac, r_frac, inner_mode, outer_mode, colors):
    """Draw a concentric back-focal-plane polarization inset inside a square heatmap axes."""
    x0, x1 = ax_hm.get_xlim()
    y0, y1 = ax_hm.get_ylim()
    dx = x1 - x0
    dy = y1 - y0
    cx = x0 + x_frac * dx
    cy = y0 + y_frac * dy
    rx = r_frac * dx
    ry = r_frac * dy

    # Because heatmap axes is square in figure space, dx and dy map equally to screen inches
    # Use inset_axes for strictly circular shapes regardless of data range!
    bbox = ax_hm.get_position()
    w = r_frac * 2.0 * bbox.width
    h = r_frac * 2.0 * bbox.height
    ax_in = ax_hm.figure.add_axes([
        bbox.x0 + x_frac * bbox.width - w / 2.0,
        bbox.y0 + y_frac * bbox.height - h / 2.0,
        w, h,
    ])
    ax_in.set_xlim(-1.08, 1.08)
    ax_in.set_ylim(-1.08, 1.08)
    ax_in.set_aspect("equal")
    ax_in.axis("off")

    # Outer red ring (S)
    outer = Circle((0, 0), 1.0, facecolor=colors["bfp_outer"], edgecolor="#111111", linewidth=0.95, zorder=1)
    ax_in.add_patch(outer)

    # Outer ring polarization markers at 4 crisp cardinal positions (readable at inset scale)
    r_mid = 0.78
    half = 0.19
    for k in range(4):
        ang = np.deg2rad(k * 90)
        mx, my = r_mid * np.cos(ang), r_mid * np.sin(ang)
        if outer_mode == "linear":
            ux, uy = 0.0, 1.0
        elif outer_mode == "radial":
            ux, uy = np.cos(ang), np.sin(ang)
        else:  # azimuthal
            ux, uy = -np.sin(ang), np.cos(ang)
        _draw_double_arrow(
            ax_in,
            (mx - half * ux, my - half * uy),
            (mx + half * ux, my + half * uy),
            color="#111111", lw=0.82, hl=2.1, hw=1.45, zorder=3,
        )

    # White gap ring between outer S and inner p
    gap = Circle((0, 0), 0.56, facecolor="#FFFFFF", edgecolor="#111111", linewidth=0.80, zorder=4)
    ax_in.add_patch(gap)

    # Inner yellow disk (p)
    _draw_polarization_state(
        ax_in, 0.0, 0.0, 0.48, inner_mode,
        fc=colors["bfp_inner"], ec="#111111", lw=0.80,
        arrow_lw=0.72, hl=1.65, hw=1.15, zorder=5,
    )


def _draw_top_geometries(fig, colors):
    ax = fig.add_axes([0.0, 0.675, 1.0, 0.320])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Main top title
    ax.text(0.50, 0.962, "典型反向四波混频三维相位匹配几何构型",
            ha="center", va="center", fontsize=11.0, color="#111111", fontweight="normal")

    # ── Panel a: Counterpropagating ──────────────────────────────────────
    ax.text(0.056, 0.875, "a", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    ax.text(0.082, 0.878, "反向传播", fontsize=10.5, ha="left", va="center", color="#111111")
    # ⇄ icon
    _draw_thick_arrow(ax, (0.178, 0.888), (0.207, 0.888), "#111111", lw=1.2, head_len=3.6, head_w=2.4)
    _draw_thick_arrow(ax, (0.207, 0.868), (0.178, 0.868), "#111111", lw=1.2, head_len=3.6, head_w=2.4)

    # Coordinates for panel a
    a_base = (0.075, 0.145)
    a_top = (0.075, 0.835)
    a_mid = (0.075, 0.425)
    a_right = (0.268, 0.275)

    # Vertical dashed axis
    ax.plot([a_base[0], a_base[0]], [a_base[1], 0.56], ls=(0, (2, 2)), color="#111111", lw=1.1, zorder=2)

    # Ground projection line + opposing black arrows
    ax.plot([a_right[0], a_right[0]], [a_right[1], 0.068], ls=(0, (1.5, 2.2)), color="#444444", lw=0.9, zorder=1)
    ax.plot([a_base[0], a_base[0]], [a_base[1], 0.068], ls=(0, (1.5, 2.2)), color="#444444", lw=0.9, zorder=1)
    ax.add_patch(patches.Ellipse((a_base[0] + 0.004, 0.068), 0.018, 0.022, facecolor="#111111", edgecolor="none", zorder=4))
    _draw_thick_arrow(ax, (a_base[0] + 0.004, 0.068), (a_right[0], 0.068), "#111111", lw=2.3, head_len=6.0, head_w=3.8, zorder=4)
    _draw_thick_arrow(ax, (a_right[0], 0.068), (a_base[0] + 0.014, 0.068), "#111111", lw=2.3, head_len=6.0, head_w=3.8, zorder=4)

    # Vectors in panel a
    _draw_thick_arrow(ax, a_base, a_top, colors["yellow"], lw=5.2, head_len=11.0, head_w=6.8, zorder=5)
    _draw_thick_arrow(ax, (a_top[0] + 0.006, a_top[1] - 0.004), (a_mid[0] + 0.006, a_mid[1]),
                      colors["magenta"], lw=5.0, head_len=11.0, head_w=6.8, zorder=6)
    _draw_thick_arrow(ax, a_base, a_right, colors["red"], lw=4.8, head_len=10.5, head_w=6.5, zorder=5)
    _draw_thick_arrow(ax, a_right, (a_mid[0] + 0.002, a_mid[1] + 0.005),
                      colors["red"], lw=4.8, head_len=10.5, head_w=6.5, zorder=5)

    # Angle arc θ2
    ang_r = np.rad2deg(np.arctan2(a_right[1] - a_base[1], a_right[0] - a_base[0]))
    arc_a = Arc(a_base, 0.072, 0.28, angle=0, theta1=ang_r + 12, theta2=90, color="#111111", lw=1.1, zorder=7)
    ax.add_patch(arc_a)
    ax.text(0.104, 0.258, r"$\theta_2$", fontsize=11.0, ha="center", va="center", color="#111111",
            bbox=dict(boxstyle="square,pad=0.06", facecolor="white", edgecolor="none", alpha=0.85), zorder=8)

    # Colored formula k_cS + k_p = k_S1 + k_S2
    fx, fy = 0.130, 0.655
    ax.text(fx, fy, r"$k_{\mathrm{cS}}$", color=colors["magenta"], fontsize=10.5, ha="left", va="center")
    ax.text(fx + 0.029, fy, "+", color="#111111", fontsize=10.5, ha="left", va="center")
    ax.text(fx + 0.044, fy, r"$k_{\mathrm{p}}$", color=colors["text_yellow"], fontsize=10.5, ha="left", va="center")
    ax.text(fx + 0.063, fy, "=", color="#111111", fontsize=10.5, ha="left", va="center")
    ax.text(fx + 0.079, fy, r"$k_{\mathrm{S1}}$", color=colors["red"], fontsize=10.5, ha="left", va="center")
    ax.text(fx + 0.107, fy, "+", color="#111111", fontsize=10.5, ha="left", va="center")
    ax.text(fx + 0.123, fy, r"$k_{\mathrm{S2}}$", color=colors["red"], fontsize=10.5, ha="left", va="center")

    ax.text(0.188, 0.455, "共面", fontsize=10.5, ha="center", va="center", color="#111111")

    # ── Panel b: Copropagating ───────────────────────────────────────────
    ax.text(0.398, 0.875, "b", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    ax.text(0.425, 0.878, "同向传播", fontsize=10.5, ha="left", va="center", color="#111111")
    # ⇉ icon
    _draw_thick_arrow(ax, (0.520, 0.888), (0.549, 0.888), "#111111", lw=1.2, head_len=3.6, head_w=2.4)
    _draw_thick_arrow(ax, (0.520, 0.868), (0.549, 0.868), "#111111", lw=1.2, head_len=3.6, head_w=2.4)

    b_base = (0.392, 0.165)
    b_top = (0.538, 0.680)
    b_mid = (0.525, 0.415)
    b_right = (0.660, 0.482)

    # Projection base coordinates
    b_p0 = (0.392, 0.080)
    b_pm = (0.525, 0.165)
    b_pt = (0.538, 0.085)
    b_pr = (0.660, 0.080)

    # Vertical dashed line at origin and drop lines
    ax.plot([b_base[0], b_base[0]], [b_base[1], 0.36], ls=(0, (2, 2)), color="#111111", lw=1.1, zorder=2)
    ax.plot([b_mid[0], b_mid[0]], [b_mid[1], b_pm[1]], ls=(0, (1.5, 2.2)), color="#444444", lw=0.85, zorder=1)
    ax.plot([b_top[0], b_top[0]], [b_top[1], b_pt[1]], ls=(0, (1.5, 2.2)), color="#444444", lw=0.85, zorder=1)
    ax.plot([b_right[0], b_right[0]], [b_right[1], b_pr[1]], ls=(0, (1.5, 2.2)), color="#444444", lw=0.85, zorder=1)

    # Projection black arrows forming triangle
    _draw_thick_arrow(ax, b_p0, b_pm, "#111111", lw=2.3, head_len=5.8, head_w=3.6, zorder=3)
    _draw_thick_arrow(ax, b_pm, b_pr, "#111111", lw=2.3, head_len=5.8, head_w=3.6, zorder=3)
    _draw_thick_arrow(ax, b_p0, b_pt, "#111111", lw=2.3, head_len=5.8, head_w=3.6, zorder=3)
    _draw_thick_arrow(ax, b_pr, b_pt, "#111111", lw=2.3, head_len=5.8, head_w=3.6, zorder=3)

    # Vectors in panel b
    _draw_thick_arrow(ax, b_base, b_top, colors["yellow"], lw=5.0, head_len=10.5, head_w=6.5, zorder=5)
    _draw_thick_arrow(ax, b_base, b_mid, colors["red"], lw=4.8, head_len=10.5, head_w=6.5, zorder=5)
    _draw_thick_arrow(ax, b_mid, b_right, colors["red"], lw=4.8, head_len=10.5, head_w=6.5, zorder=5)
    _draw_thick_arrow(ax, b_right, b_top, colors["magenta"], lw=5.0, head_len=10.5, head_w=6.5, zorder=6)

    # Horizontal dashed line from b_top going left (Forward / Backward separator)
    ax.plot([0.398, b_top[0]], [b_top[1], b_top[1]], ls=(0, (2, 2)), color="#111111", lw=1.3, zorder=2)
    ax.text(0.425, b_top[1] + 0.042, "前向", fontsize=10.5, color=colors["green"], ha="center", va="center")
    ax.text(0.425, b_top[1] - 0.048, "反向", fontsize=10.5, color=colors["magenta"], ha="center", va="center")

    # Angle arc θ1
    arc_b = Arc(b_base, 0.072, 0.34, angle=0, theta1=50, theta2=90, color="#111111", lw=1.1, zorder=7)
    ax.add_patch(arc_b)
    ax.text(0.415, 0.308, r"$\theta_1$", fontsize=11.0, ha="center", va="center", color="#111111",
            bbox=dict(boxstyle="square,pad=0.06", facecolor="white", edgecolor="none", alpha=0.85), zorder=8)

    # Labels on vectors in panel b
    ax.text(0.456, 0.458, "p", color=colors["text_yellow"], fontsize=11.0, ha="center", va="center")
    ax.text(0.478, 0.365, "S", color=colors["red"], fontsize=11.0, ha="center", va="center")
    ax.text(0.578, 0.482, "S", color=colors["red"], fontsize=11.0, ha="center", va="center")
    ax.text(0.618, 0.618, "cS", color=colors["magenta"], fontsize=11.0, ha="center", va="center")
    ax.text(0.600, 0.312, r"$\theta_1 < \theta_2$", fontsize=11.0, ha="center", va="center", color="#111111")

    # Out-of-plane double arrow between b and c
    _draw_double_arrow(ax, (0.665, 0.390), (0.785, 0.390), color="#111111", lw=1.2, hl=5.0, hw=3.4, zorder=6)
    ax.text(0.725, 0.390, "离面", fontsize=10.2, ha="center", va="center", color="#111111",
            bbox=dict(boxstyle="square,pad=0.18", facecolor="white", edgecolor="none"), zorder=7)

    # ── Panel c: Orthogonal ──────────────────────────────────────────────
    ax.text(0.742, 0.875, "c", fontsize=13.5, fontweight="bold", ha="left", va="center", color="#111111")
    ax.text(0.768, 0.878, "正交传播", fontsize=10.5, ha="left", va="center", color="#111111")
    # Right-angle arrow icon
    ax.plot([0.858, 0.858, 0.877], [0.902, 0.869, 0.869], color="#111111", lw=1.25, zorder=5)
    _draw_thick_arrow(ax, (0.858, 0.892), (0.858, 0.916), "#111111", lw=1.2, head_len=3.4, head_w=2.2)
    _draw_thick_arrow(ax, (0.864, 0.869), (0.888, 0.869), "#111111", lw=1.2, head_len=3.4, head_w=2.2)

    # xy-plane parallelogram
    plane = Polygon(
        [(0.748, 0.042), (0.950, 0.042), (0.930, 0.285), (0.778, 0.285)],
        closed=True, facecolor="#FFFFFF", edgecolor="#111111", linewidth=1.0, zorder=1,
    )
    ax.add_patch(plane)
    ax.text(0.818, 0.252, r"$xy$ 平面", fontsize=10.0, ha="center", va="center", color="#111111")

    c_base = (0.922, 0.095)
    c_top = (0.925, 0.818)
    c_mid = (0.845, 0.455)
    c_left = (0.785, 0.678)

    c_p0 = (0.922, 0.095)
    c_pm = (0.845, 0.232)
    c_pl = (0.790, 0.105)

    # Vertical dotted drop lines
    ax.plot([c_mid[0], c_mid[0]], [c_mid[1], c_pm[1]], ls=(0, (1.5, 2.2)), color="#444444", lw=0.85, zorder=2)
    ax.plot([c_left[0], c_left[0]], [c_left[1], c_pl[1]], ls=(0, (1.5, 2.2)), color="#444444", lw=0.85, zorder=2)

    # Base black triangle arrows
    ax.add_patch(patches.Ellipse(c_p0, 0.018, 0.022, facecolor="#111111", edgecolor="none", zorder=4))
    _draw_thick_arrow(ax, c_p0, c_pm, "#111111", lw=2.3, head_len=5.8, head_w=3.6, zorder=3)
    _draw_thick_arrow(ax, c_pm, c_pl, "#111111", lw=2.3, head_len=5.8, head_w=3.6, zorder=3)
    _draw_thick_arrow(ax, c_pl, c_p0, "#111111", lw=2.3, head_len=5.8, head_w=3.6, zorder=3)

    # Orthogonal vectors
    _draw_thick_arrow(ax, c_base, c_top, colors["yellow"], lw=5.0, head_len=10.5, head_w=6.5, zorder=5)
    _draw_thick_arrow(ax, c_base, c_mid, colors["red"], lw=4.8, head_len=10.5, head_w=6.5, zorder=5)
    _draw_thick_arrow(ax, c_mid, c_left, colors["red"], lw=4.8, head_len=10.5, head_w=6.5, zorder=5)
    _draw_thick_arrow(ax, c_left, c_top, colors["magenta"], lw=5.0, head_len=10.5, head_w=6.5, zorder=6)

    # Curved dark angle indicator at bend c_mid
    arc_c = Arc((0.848, 0.440), 0.068, 0.145, angle=0, theta1=105, theta2=255, color="#111111", lw=1.1, zorder=7)
    ax.add_patch(arc_c)
    ax.add_patch(patches.Ellipse((0.838, 0.438), 0.014, 0.020, angle=-20, facecolor="#111111", zorder=7))


def _make_heatmap_data():
    """Generate physics-informed smooth 2D power maps matching all 6 reference panels."""
    # Row 1 Col 1: Forward (theta_max,p in [20,80], theta_min,S in [0,40]), range 0..100
    xp_f = np.linspace(20, 80, 31)
    ys_f = np.linspace(0, 40, 21)
    XF, YF = np.meshgrid(xp_f, ys_f)
    # Smooth monotonic rise toward bottom-right (high theta_max,p, low theta_min,S)
    u = (XF - 20.0) / 60.0
    v = (40.0 - YF) / 40.0
    fwd = 100.0 * np.clip((0.60 * u + 0.48 * v) ** 0.96 + 0.12 * u * v - 0.06 * (1 - u) * (1 - v), 0.0, 1.0)
    fwd = np.clip(fwd, 0.0, 100.0)

    # Backward grid: theta_max,p in [20,80], theta_min,S in [40,70], discrete 16x31 grid
    xp = np.linspace(20, 80, 31)
    ys = np.linspace(40, 70, 16)
    X, Y = np.meshgrid(xp, ys)

    # Subtle lower envelope rising strongly toward theta_min,S ~ 55-66°
    low_env = np.clip((Y - 37.0) / 22.0, 0.0, 1.0) ** 1.05

    # R1C2: Backward (Linear + Radial), range ~1.8..11.2, broad luminous peak around (50, 62)
    b1 = (
        1.8
        + 9.6 * (np.exp(-((X - 52.0) / 29.0) ** 2 - ((Y - 62.5) / 19.0) ** 2) ** 0.85)
        * (0.55 + 0.45 * low_env)
    )
    b1 = np.where(Y > 67.5, b1 * 0.68 + 0.9, b1)
    b1 = np.clip(b1, 1.8, 11.2)

    # R1C3: Backward (Linear + Azimuthal), range ~2..27, peak near (32, 65) with broad right shoulder
    b2 = (
        2.0
        + 21.5 * np.exp(-((X - 31.5) / 18.0) ** 2 - ((Y - 64.5) / 14.5) ** 2)
        + 13.5 * np.exp(-((X - 60.0) / 31.0) ** 2 - ((Y - 61.0) / 17.5) ** 2)
    )
    b2 = np.where(Y > 67.5, b2 * 0.54 + 1.6, b2)
    b2 = np.clip(b2, 2.0, 26.8)

    # R2C1: Backward (Circular + Azimuthal), range ~3..27, bright peak near (29, 64.5)
    b3 = (
        3.0
        + 21.5 * np.exp(-((X - 29.0) / 15.5) ** 2 - ((Y - 64.0) / 13.5) ** 2)
        + 14.0 * np.exp(-((X - 56.0) / 31.0) ** 2 - ((Y - 61.5) / 17.0) ** 2)
    )
    b3 = np.where(Y > 67.5, b3 * 0.52 + 1.8, b3)
    b3 = np.clip(b3, 3.0, 26.5)

    # R2C2: Backward (Radial + Radial), range ~1..19, broad peak near (58, 61.5)
    b4 = (
        1.0
        + 18.2 * (np.exp(-((X - 59.0) / 26.0) ** 2 - ((Y - 61.5) / 17.5) ** 2) ** 0.88)
        * (0.55 + 0.45 * low_env)
    )
    b4 = np.where(Y > 67.5, b4 * 0.68 + 0.8, b4)
    b4 = np.clip(b4, 1.0, 18.8)

    # R2C3: Backward (Azimuthal + Azimuthal), range ~4..35, broad bright plateau near (39, 63.5)
    b5 = (
        4.0
        + 27.5 * np.exp(-((X - 38.5) / 22.0) ** 2 - ((Y - 63.8) / 15.0) ** 2)
        + 17.5 * np.exp(-((X - 66.0) / 28.0) ** 2 - ((Y - 61.8) / 17.0) ** 2)
    )
    b5 = np.where(Y > 67.5, b5 * 0.56 + 2.0, b5)
    b5 = np.clip(b5, 4.0, 35.0)

    return fwd, b1, b2, b3, b4, b5


def _draw_heatmaps(fig, colors, cmap_fwd, cmap_bwd):
    # Section header
    fig.text(0.50, 0.662, "前向与反向响应功率随偏振态的分布",
             ha="center", va="center", fontsize=11.0, color="#111111")
    fig.text(0.157, 0.642, "前向", ha="center", va="center", fontsize=10.5, color=colors["green"])
    fig.text(0.680, 0.642, "反向", ha="center", va="center", fontsize=10.5, color=colors["magenta"])

    fwd, b1, b2, b3, b4, b5 = _make_heatmap_data()

    specs = [
        # (x0, y0, data, extent, xticks, yticks, vmin, vmax, cbticks, cmap, inner_mode, outer_mode, ix, iy, ylabel, arrow_exp)
        (0.051, 0.449, fwd, [19, 81, -1, 41], [20, 40, 60, 80], [0, 10, 20, 30, 40],
         0, 100, [20, 40, 60, 80, 100], cmap_fwd, "linear", "linear", 0.22, 0.78, True, False),
        (0.397, 0.449, b1, [19, 81, 39, 71], [20, 40, 60, 80], [40, 50, 60, 70],
         1.8, 11.2, [2, 4, 6, 8, 10], cmap_bwd, "linear", "radial", 0.76, 0.24, False, False),
        (0.740, 0.449, b2, [19, 81, 39, 71], [20, 40, 60, 80], [40, 50, 60, 70],
         2.0, 26.8, [5, 10, 15, 20, 25], cmap_bwd, "linear", "azimuthal", 0.76, 0.24, False, False),
        (0.051, 0.215, b3, [19, 81, 39, 71], [20, 40, 60, 80], [40, 50, 60, 70],
         3.0, 26.5, [5, 10, 15, 20, 25], cmap_bwd, "circular", "azimuthal", 0.76, 0.24, True, True),
        (0.397, 0.215, b4, [19, 81, 39, 71], [20, 40, 60, 80], [40, 50, 60, 70],
         1.0, 18.8, [2, 6, 10, 14, 18], cmap_bwd, "radial", "radial", 0.76, 0.24, False, False),
        (0.740, 0.215, b5, [19, 81, 39, 71], [20, 40, 60, 80], [40, 50, 60, 70],
         4.0, 35.0, [5, 15, 25, 35], cmap_bwd, "azimuthal", "azimuthal", 0.76, 0.24, False, False),
    ]

    w_hm = 0.212
    h_hm = 0.184
    w_cb = 0.015
    gap_cb = 0.010

    for (x0, y0, data, extent, xticks, yticks, vmin, vmax, cbticks, cmap,
         inner_m, outer_m, ix, iy, show_ylabel, show_exp) in specs:
        ax = fig.add_axes([x0, y0, w_hm, h_hm])
        im = ax.imshow(
            data, origin="lower", aspect="auto", extent=extent,
            interpolation="nearest", cmap=cmap, vmin=vmin, vmax=vmax,
        )
        ax.set_xticks(xticks)
        ax.set_yticks(yticks)
        ax.tick_params(axis="both", which="major", labelsize=8.8, length=2.5, pad=2.5, color="#111111")
        ax.set_xlabel(r"$\theta_{\max,\mathrm{p}}\ (^\circ)$", fontsize=9.8, labelpad=2.0)
        if show_ylabel:
            ax.set_ylabel(r"$\theta_{\min,\mathrm{S}}\ (^\circ)$", fontsize=9.8, labelpad=3.0)
        for sp in ax.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#111111")

        # Colorbar
        cax = fig.add_axes([x0 + w_hm + gap_cb, y0, w_cb, h_hm])
        cb = fig.colorbar(im, cax=cax)
        cb.set_ticks(cbticks)
        cb.ax.tick_params(labelsize=8.4, length=2.2, pad=2.0, color="#111111")
        cb.outline.set_linewidth(0.80)
        cb.outline.set_edgecolor("#111111")

        # Inset polarization icon
        _draw_bfp_inset(ax, ix, iy, 0.215, inner_m, outer_m, colors)

        # Experiment callout arrow on R2C1
        if show_exp:
            ax.annotate(
                "实验区",
                xy=(31.0, 64.5), xytext=(44.0, 58.2),
                fontsize=9.2, color="#FFFFFF", fontweight="normal",
                ha="left", va="center",
                arrowprops=dict(
                    arrowstyle="-|>,head_length=0.55,head_width=0.35",
                    facecolor="#FFFFFF", edgecolor="#111111", lw=0.75,
                    shrinkA=2, shrinkB=2,
                ),
            )


def _draw_bottom_section(fig, colors):
    ax = fig.add_axes([0.0, 0.0, 1.0, 0.165])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Helper to keep circles truly circular given fig aspect ratio (8.674 / 10.0)
    ax_bfp = fig.add_axes([0.02, 0.008, 0.96, 0.155])
    ax_bfp.set_aspect("equal")
    # Effective box width:height in figure inches = (0.96 * 8.674) / (0.155 * 10.0) = 5.372
    ax_bfp.set_xlim(0.0, 5.372)
    ax_bfp.set_ylim(0.0, 1.0)
    ax_bfp.axis("off")

    # ── Bottom-left: Polarization states 2×2 legend ──────────────────────
    ax_bfp.text(0.54, 0.855, "偏振态", fontsize=10.5, ha="center", va="center", color="#111111")
    r_leg = 0.125
    items = [
        (0.28, 0.60, "linear", "线偏振"),
        (0.95, 0.60, "circular", "圆偏振"),
        (0.28, 0.21, "radial", "径向偏振"),
        (0.95, 0.21, "azimuthal", "角向偏振"),
    ]
    for cx, cy, mode, label in items:
        _draw_polarization_state(
            ax_bfp, cx, cy, r_leg, mode,
            fc="#FFFFFF", ec="#111111", lw=1.05,
            arrow_lw=0.80, hl=1.8, hw=1.25, zorder=5,
        )
        ax_bfp.text(cx + r_leg + 0.055, cy, label, fontsize=9.8, ha="left", va="center", color="#111111")

    # ── Bottom-center: Back-focal plane diagram ──────────────────────────
    bfp_cx, bfp_cy = 2.26, 0.455
    R_out = 0.44
    R_in = 0.24
    ax_bfp.text(bfp_cx, 0.945, "后焦面", fontsize=10.5, ha="center", va="center", color="#111111")

    ax_bfp.add_patch(Circle((bfp_cx, bfp_cy), R_out, facecolor=colors["bfp_outer"], edgecolor="#111111", lw=1.1, zorder=2))
    ax_bfp.add_patch(Circle((bfp_cx, bfp_cy), R_in, facecolor=colors["bfp_inner"], edgecolor="#111111", lw=1.0, zorder=3))

    # Horizontal dashed radius (0° to 80°)
    ax_bfp.plot([bfp_cx, bfp_cx + R_out], [bfp_cy, bfp_cy], ls=(0, (2.2, 1.8)), color="#111111", lw=1.2, zorder=5)
    # θ_min,p dashed radius (up-left)
    a_p = np.deg2rad(132)
    ax_bfp.plot([bfp_cx, bfp_cx + R_in * np.cos(a_p)], [bfp_cy, bfp_cy + R_in * np.sin(a_p)],
                ls=(0, (2.2, 1.8)), color="#111111", lw=1.1, zorder=5)
    # θ_min,S dashed radius (left-up)
    a_s = np.deg2rad(158)
    ax_bfp.plot([bfp_cx, bfp_cx + R_out * np.cos(a_s)], [bfp_cy, bfp_cy + R_out * np.sin(a_s)],
                ls=(0, (2.2, 1.8)), color="#111111", lw=1.1, zorder=5)

    # Labels inside/around BFP circle (clearly separated from edges & dashed lines)
    ax_bfp.text(bfp_cx + 0.01, bfp_cy - 0.105, r"$0^\circ$", fontsize=9.2, ha="center", va="center", color="#111111", zorder=6)
    ax_bfp.text(bfp_cx + R_out + 0.04, bfp_cy - 0.01, r"$80^\circ$", fontsize=9.2, ha="left", va="center", color="#111111", zorder=6)
    ax_bfp.text(bfp_cx + 0.21, bfp_cy - 0.115, r"$\theta$", fontsize=9.8, ha="center", va="center", color="#111111", zorder=6)
    ax_bfp.text(bfp_cx - 0.13, bfp_cy - 0.095, "p", fontsize=9.5, ha="center", va="center", color="#111111", zorder=6)
    ax_bfp.text(bfp_cx - 0.16, bfp_cy - 0.30, "S", fontsize=9.5, ha="center", va="center", color="#111111", zorder=6)
    ax_bfp.text(bfp_cx + 0.09, bfp_cy + 0.10, r"$\theta_{\min,\mathrm{p}}$", fontsize=8.4, ha="center", va="center", color="#111111", zorder=6)
    ax_bfp.text(bfp_cx - 0.335, bfp_cy + 0.04, r"$\theta_{\min,\mathrm{S}}$", fontsize=8.4, ha="center", va="center", color="#111111", zorder=6)

    # ── Bottom-right: Objective lens cutaway schematic ───────────────────
    # Connecting projection dashed lines from BFP circle to objective BFP plane
    bfp_x = 3.55
    ax_bfp.plot([bfp_cx + 0.12, bfp_x], [bfp_cy + R_out - 0.02, 0.80], ls=(0, (3, 2.5)), color="#111111", lw=1.0, zorder=1)
    ax_bfp.plot([bfp_cx + 0.12, bfp_x], [bfp_cy - R_out + 0.02, 0.11], ls=(0, (3, 2.5)), color="#111111", lw=1.0, zorder=1)

    # Outer objective metallic barrel (left gray housing)
    barrel_gray = [
        Rectangle((3.10, 0.14), 0.16, 0.63, facecolor="#A6A6A6", edgecolor="none", zorder=2),
        Rectangle((3.26, 0.08), 0.12, 0.75, facecolor="#8E8E8E", edgecolor="none", zorder=2),
        Rectangle((3.38, 0.05), 0.16, 0.81, facecolor="#BFBFBF", edgecolor="none", zorder=2),
        Rectangle((3.54, 0.05), 0.13, 0.81, facecolor="#A2A2A2", edgecolor="none", zorder=2),
        Rectangle((3.67, 0.08), 0.11, 0.75, facecolor="#D6D6D6", edgecolor="none", zorder=2),
        Rectangle((3.78, 0.04), 0.09, 0.83, facecolor="#BDBDBD", edgecolor="none", zorder=2),
        # Dark right barrel & tapered nosecone
        Rectangle((3.87, 0.07), 0.23, 0.77, facecolor="#0B0B0B", edgecolor="none", zorder=2),
        Polygon([(4.10, 0.07), (4.35, 0.20), (4.35, 0.71), (4.10, 0.84)], closed=True, facecolor="#0B0B0B", edgecolor="none", zorder=2),
        Polygon([(4.35, 0.20), (4.42, 0.34), (4.42, 0.57), (4.35, 0.71)], closed=True, facecolor="#1A1A1A", edgecolor="none", zorder=2),
    ]
    for p in barrel_gray:
        ax_bfp.add_patch(p)

    # Highlight white groove stripes on black barrel
    for gx in [3.95, 4.02, 4.19, 4.26]:
        ax_bfp.plot([gx, gx], [0.09 if gx < 4.1 else 0.15, 0.82 if gx < 4.1 else 0.76],
                    color="#FFFFFF", lw=1.0, zorder=3)

    # Cutaway white interior cavity on left side of objective
    ax_bfp.add_patch(Rectangle((3.08, 0.22), 0.78, 0.47, facecolor="#FFFFFF", edgecolor="none", zorder=3))
    # Subtle outer metallic cutaway bevels
    for (x, y, w, h, fc) in [
        (3.12, 0.70, 0.74, 0.07, "#D0D0D0"),
        (3.12, 0.14, 0.74, 0.07, "#D0D0D0"),
        (3.26, 0.74, 0.42, 0.06, "#9A9A9A"),
        (3.26, 0.11, 0.42, 0.06, "#9A9A9A"),
    ]:
        ax_bfp.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor="none", zorder=3))

    # Internal lens elements (cool translucent blue/lavender)
    lenses = [
        [(3.18, 0.26), (3.25, 0.26), (3.28, 0.455), (3.25, 0.65), (3.18, 0.65), (3.15, 0.455)],
        [(3.30, 0.24), (3.40, 0.24), (3.42, 0.455), (3.40, 0.67), (3.30, 0.67), (3.28, 0.455)],
        [(3.45, 0.21), (3.58, 0.21), (3.60, 0.455), (3.58, 0.70), (3.45, 0.70), (3.43, 0.455)],
        [(3.62, 0.24), (3.73, 0.24), (3.76, 0.455), (3.73, 0.67), (3.62, 0.67), (3.60, 0.455)],
        [(3.77, 0.29), (3.85, 0.29), (3.86, 0.455), (3.85, 0.62), (3.77, 0.62), (3.75, 0.455)],
    ]
    lcols = [colors["lens1"], colors["lens2"], colors["lens1"], colors["lens3"], colors["lens2"]]
    for pts, lc in zip(lenses, lcols):
        ax_bfp.add_patch(Polygon(pts, closed=True, facecolor=lc, edgecolor="#5A5F8C", lw=0.6, alpha=0.82, zorder=4))

    # Internal beam cone (yellow core + red outer cone) passing through cutaway
    ax_bfp.add_patch(Polygon([(3.08, 0.36), (3.86, 0.36), (3.86, 0.55), (3.08, 0.55)],
                             closed=True, facecolor=colors["bfp_inner"], alpha=0.22, edgecolor="none", zorder=5))
    ax_bfp.add_patch(Polygon([(3.08, 0.24), (3.86, 0.24), (3.86, 0.36), (3.08, 0.36)],
                             closed=True, facecolor=colors["bfp_outer"], alpha=0.18, edgecolor="none", zorder=5))
    ax_bfp.add_patch(Polygon([(3.08, 0.55), (3.86, 0.55), (3.86, 0.67), (3.08, 0.67)],
                             closed=True, facecolor=colors["bfp_outer"], alpha=0.18, edgecolor="none", zorder=5))

    # Vertical thick dashed line indicating Back-focal plane inside objective
    ax_bfp.plot([bfp_x, bfp_x], [0.02, 0.90], ls=(0, (1.4, 1.3)), color="#111111", lw=3.0, zorder=6)

    # Focusing red & yellow cone exiting right nosecone tip
    focal_x, focal_y = 4.58, 0.455
    ax_bfp.add_patch(Polygon([(4.42, 0.33), (focal_x, focal_y), (4.42, 0.58)],
                             closed=True, facecolor=colors["bfp_outer"], edgecolor="none", zorder=4))
    ax_bfp.add_patch(Polygon([(4.42, 0.40), (focal_x, focal_y), (4.42, 0.51)],
                             closed=True, facecolor=colors["bfp_inner"], edgecolor="none", zorder=5))

    # Backward magenta dashed arrow pointing left & Forward green dashed arrow pointing right
    _draw_thick_arrow(ax_bfp, (4.55, 0.455), (4.24, 0.455), colors["magenta"],
                      lw=2.6, head_len=6.5, head_w=4.4, ls=(0, (1.6, 1.3)), zorder=7)
    ax_bfp.text(4.02, 0.455, "反向", fontsize=9.8, color=colors["magenta"], ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.14", facecolor="#FFFFFF", edgecolor="none", alpha=0.88), zorder=8)

    _draw_thick_arrow(ax_bfp, (4.60, 0.455), (4.89, 0.455), colors["green"],
                      lw=2.6, head_len=6.5, head_w=4.4, ls=(0, (1.6, 1.3)), zorder=7)
    ax_bfp.text(5.12, 0.455, "前向", fontsize=9.8, color=colors["green"], ha="center", va="center", zorder=8)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00223.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, cmap_fwd, cmap_bwd = _resolve_colors()

    fig = plt.figure(figsize=(8.674, 10.0), facecolor="#FFFFFF")
    _draw_top_geometries(fig, colors)
    _draw_heatmaps(fig, colors, cmap_fwd, cmap_bwd)
    _draw_bottom_section(fig, colors)

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
