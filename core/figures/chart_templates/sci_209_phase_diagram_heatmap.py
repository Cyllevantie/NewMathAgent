import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Polygon, FancyArrowPatch, Rectangle
import matplotlib.patheffects as pe
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def _mix_with_white(rgb: np.ndarray, frac: float) -> np.ndarray:
    return np.clip(rgb * (1.0 - frac) + frac, 0.0, 1.0)


def _get_colors():
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_pal:
        pal = get_palette("auto")
        if len(pal) < 5:
            pal = (list(pal) * 3)[:6]
        c_curve = pal[0]
        c_dots = pal[0]
        c_green_arr = pal[2] if len(pal) > 2 else pal[0]
        c_red_arr = pal[1]
        c_box_prom = _mix_with_white(_hex_to_rgb(pal[3] if len(pal) > 3 else pal[0]), 0.55)
        c_box_drv = _mix_with_white(_hex_to_rgb(pal[2] if len(pal) > 2 else pal[0]), 0.50)
        c_box_inh = _mix_with_white(_hex_to_rgb(pal[1]), 0.28)
        c_box_deg = _mix_with_white(_hex_to_rgb(pal[4] if len(pal) > 4 else pal[1]), 0.40)
        c_mk_hi = pal[2] if len(pal) > 2 else pal[0]
        c_mk_lo = pal[1]
    else:
        c_curve = "#0485B4"
        c_dots = "#299FC9"
        c_green_arr = "#2F8216"
        c_red_arr = "#B80F0A"
        c_box_prom = _hex_to_rgb("#FFF4D2")
        c_box_drv = _hex_to_rgb("#C7E8BA")
        c_box_inh = _hex_to_rgb("#DC655F")
        c_box_deg = _hex_to_rgb("#F9C890")
        c_mk_hi = "#157F1A"
        c_mk_lo = "#A70708"

    if cmap_name:
        cm = plt.get_cmap(cmap_name)
        bg_turb = _mix_with_white(np.array(cm(0.18)[:3]), 0.30)
        bg_osc = _mix_with_white(np.array(cm(0.42)[:3]), 0.28)
        bg_pulse = _mix_with_white(np.array(cm(0.68)[:3]), 0.25)
        bg_bend = _mix_with_white(np.array(cm(0.92)[:3]), 0.22)
        bg_quiet = _mix_with_white(np.array(cm(0.05)[:3]), 0.45)
    elif use_pal:
        pal = get_palette("auto")
        bg_turb = _mix_with_white(_hex_to_rgb(pal[2 % len(pal)]), 0.55)
        bg_osc = _mix_with_white(_hex_to_rgb(pal[0]), 0.55)
        bg_pulse = _mix_with_white(_hex_to_rgb(pal[4 % len(pal)]), 0.48)
        bg_bend = _mix_with_white(_hex_to_rgb(pal[3 % len(pal)]), 0.62)
        bg_quiet = _mix_with_white(_hex_to_rgb(pal[1 % len(pal)]), 0.65)
    else:
        bg_turb = _hex_to_rgb("#C8F6C2")
        bg_osc = _hex_to_rgb("#B2B1FA")
        bg_pulse = _hex_to_rgb("#F5A4EE")
        bg_bend = _hex_to_rgb("#FFFCD1")
        bg_quiet = _hex_to_rgb("#FCDBE2")

    return {
        "curve": c_curve,
        "dots": c_dots,
        "green_arr": c_green_arr,
        "red_arr": c_red_arr,
        "box_prom": c_box_prom,
        "box_drv": c_box_drv,
        "box_inh": c_box_inh,
        "box_deg": c_box_deg,
        "mk_hi": c_mk_hi,
        "mk_lo": c_mk_lo,
        "bg_turb": bg_turb,
        "bg_osc": bg_osc,
        "bg_pulse": bg_pulse,
        "bg_bend": bg_bend,
        "bg_quiet": bg_quiet,
    }


def _draw_fiber_rod(ax, x0, y0, length, height, z=3):
    """Draw a textured gray tubular fiber bundle mimicking a helical filament rod."""
    nx, ny = 90, 20
    # Subtle cylindrical vertical shading + helical diagonal bead pattern
    gx = np.linspace(0, 1, nx)
    gy = np.linspace(0, 1, ny)
    X, Y = np.meshgrid(gx, gy)
    cyl = 0.62 - 0.14 * (2.0 * Y - 1.0) ** 2
    helix = 0.095 * np.sin(2.0 * np.pi * (X * 14.0 + Y * 1.4)) + 0.065 * np.sin(2.0 * np.pi * (Y * 3.8 - X * 3.2))
    shade = np.clip(cyl + helix, 0.28, 0.78)
    rgb = np.stack([shade, shade * 1.01, shade * 1.02], axis=-1)
    ax.imshow(
        rgb,
        extent=(x0, x0 + length, y0, y0 + height),
        aspect="auto",
        origin="lower",
        zorder=z,
        interpolation="bilinear",
    )
    # Soft rounded end caps
    for ex in (x0, x0 + length):
        cap = mpatches.Ellipse((ex, y0 + height * 0.5), width=height * 0.55, height=height * 0.96,
                               facecolor="#7B7E82", edgecolor="#5A5D61", linewidth=0.45, zorder=z + 0.05)
        ax.add_patch(cap)
    # Subtle dark edge outline top/bottom
    ax.plot([x0, x0 + length], [y0, y0], color="#585B5F", lw=0.45, zorder=z + 0.1)
    ax.plot([x0, x0 + length], [y0 + height, y0 + height], color="#585B5F", lw=0.45, zorder=z + 0.1)


def _draw_schematic(ax, col):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Panel label 'e'
    ax.text(0.028, 0.845, "e", fontsize=16, fontweight="bold", ha="left", va="top", color="#000000")

    # Horizontal backbone lines
    y_mid = 0.490
    ax.plot([0.105, 0.575], [y_mid, y_mid], color="#000000", lw=3.0, solid_capstyle="butt", zorder=1)
    ax.plot([0.625, 0.955], [y_mid, y_mid], color="#000000", lw=3.0, solid_capstyle="butt", zorder=1)

    # Helper for pentagon gate arrow
    def draw_gate(x_left, width, h, label):
        tip = width * 0.27
        verts = [
            (x_left, y_mid - h / 2),
            (x_left + width - tip, y_mid - h / 2),
            (x_left + width, y_mid),
            (x_left + width - tip, y_mid + h / 2),
            (x_left, y_mid + h / 2),
        ]
        poly = Polygon(verts, closed=True, facecolor=col["box_prom"], edgecolor="#000000", lw=1.4, zorder=3)
        ax.add_patch(poly)
        ax.text(x_left + (width - tip * 0.35) / 2, y_mid, label,
                ha="center", va="center", fontsize=11.5, color="#000000", zorder=4)

    draw_gate(0.150, 0.130, 0.175, r"$\mathrm{G}_{70}$")
    draw_gate(0.662, 0.130, 0.175, r"$\mathrm{G}_{28}$")

    # Green driver module box
    bx_drv = FancyBboxPatch(
        (0.285, y_mid - 0.087), 0.278, 0.174,
        boxstyle="round,pad=0.0,rounding_size=0.028",
        facecolor=col["box_drv"], edgecolor="#000000", lw=1.4, zorder=3
    )
    ax.add_patch(bx_drv)
    ax.text(0.424, y_mid, "驱动单元 M-α", ha="center", va="center", fontsize=11.2, color="#000000", zorder=4)

    # Red inhibitor module box
    bx_inh = FancyBboxPatch(
        (0.798, y_mid - 0.087), 0.098, 0.174,
        boxstyle="round,pad=0.0,rounding_size=0.028",
        facecolor=col["box_inh"], edgecolor="#000000", lw=1.4, zorder=3
    )
    ax.add_patch(bx_inh)
    ax.text(0.847, y_mid, r"$\mathrm{R}_1$", ha="center", va="center", fontsize=12.0, fontweight="bold", color="#FFFFFF", zorder=4)

    # Orange clearance/decay module box
    bx_deg = FancyBboxPatch(
        (0.646, 0.025), 0.294, 0.218,
        boxstyle="round,pad=0.0,rounding_size=0.028",
        facecolor=col["box_deg"], edgecolor="#000000", lw=1.5, zorder=3
    )
    ax.add_patch(bx_deg)
    ax.text(0.793, 0.134, "全局衰减\n清除单元", ha="center", va="center", fontsize=11.3, linespacing=1.18, color="#000000", zorder=4)

    # Staggered fiber bundle rods (top right)
    _draw_fiber_rod(ax, 0.728, 0.722, 0.180, 0.044, z=3)
    _draw_fiber_rod(ax, 0.798, 0.671, 0.180, 0.044, z=3.2)
    _draw_fiber_rod(ax, 0.715, 0.622, 0.180, 0.044, z=3.4)
    ax.text(0.845, 0.802, "纤维束", ha="center", va="bottom", fontsize=11.2, color="#000000", zorder=4)

    # Green curved activation arrows from driver box to fiber bundles
    arr_g1 = FancyArrowPatch(
        (0.415, y_mid + 0.092), (0.722, 0.744),
        connectionstyle="arc3,rad=-0.24",
        arrowstyle="-|>,head_length=7.2,head_width=4.8",
        color=col["green_arr"], lw=2.8, zorder=4
    )
    arr_g2 = FancyArrowPatch(
        (0.422, y_mid + 0.092), (0.710, 0.644),
        connectionstyle="arc3,rad=-0.26",
        arrowstyle="-|>,head_length=7.2,head_width=4.8",
        color=col["green_arr"], lw=2.8, zorder=4
    )
    ax.add_patch(arr_g1)
    ax.add_patch(arr_g2)
    ax.text(0.588, 0.778, "定向流", ha="center", va="bottom", fontsize=11.2, fontweight="bold", color=col["green_arr"], zorder=5)

    # Red curved repression arc with flat T-bar below circuit
    arr_r = FancyArrowPatch(
        (0.847, y_mid - 0.092), (0.188, y_mid - 0.125),
        connectionstyle="arc3,rad=-0.145",
        arrowstyle="-",
        color=col["red_arr"], lw=3.0, zorder=4
    )
    ax.add_patch(arr_r)
    # T-bar head right beneath G70
    ax.plot([0.156, 0.220], [y_mid - 0.125, y_mid - 0.125], color=col["red_arr"], lw=3.2, solid_capstyle="butt", zorder=5)

    # Dashed gray degradation arrows
    arr_d1 = FancyArrowPatch(
        (0.562, y_mid - 0.056), (0.764, 0.256),
        connectionstyle="arc3,rad=-0.24",
        arrowstyle="-|>,head_length=6.8,head_width=4.4",
        linestyle=(0, (3.8, 2.2)),
        color="#5A5D60", lw=2.4, zorder=2.5
    )
    arr_d2 = FancyArrowPatch(
        (0.896, y_mid - 0.054), (0.818, 0.256),
        connectionstyle="arc3,rad=0.25",
        arrowstyle="-|>,head_length=6.8,head_width=4.4",
        linestyle=(0, (3.8, 2.2)),
        color="#5A5D60", lw=2.4, zorder=2.5
    )
    ax.add_patch(arr_d1)
    ax.add_patch(arr_d2)


def _draw_oscillation_panel(ax, col, rng):
    # Control points closely matching the experimental oscillation trajectory
    t_ctrl = np.array([
        0.05, 0.22, 0.42, 0.68, 0.92, 1.15, 1.38, 1.62, 1.85, 2.08,
        2.35, 2.66, 2.90, 3.12, 3.28, 3.45, 3.65, 3.88, 4.08, 4.26,
        4.43, 4.60, 4.82, 5.04, 5.26, 5.46, 5.66, 5.82, 6.00, 6.20,
        6.40, 6.60, 6.82, 6.98, 7.18, 7.34, 7.52, 7.72, 7.92, 8.12,
        8.28, 8.48, 8.68, 8.90, 9.12, 9.34, 9.52, 9.72, 9.95,
    ])
    v_ctrl = np.array([
        0.038, 0.024, 0.022, 0.037, 0.024, 0.038, 0.035, 0.050, 0.132, 0.218,
        0.258, 0.275, 0.345, 0.484, 0.488, 0.456, 0.378, 0.296, 0.342, 0.456,
        0.508, 0.468, 0.432, 0.362, 0.318, 0.364, 0.448, 0.466, 0.422, 0.388,
        0.390, 0.370, 0.415, 0.452, 0.442, 0.448, 0.392, 0.378, 0.382, 0.432,
        0.454, 0.434, 0.390, 0.352, 0.332, 0.368, 0.398, 0.386, 0.412,
    ])

    interp = PchipInterpolator(t_ctrl, v_ctrl)
    t_dense = np.linspace(0.05, 9.96, 450)
    v_smooth = gaussian_filter(interp(t_dense), sigma=1.6)

    # Generate realistic noisy raw replicate scatter around smooth mean
    n_pts = 560
    t_pts = rng.uniform(0.04, 9.97, size=n_pts)
    v_base = interp(t_pts)
    # Slightly higher spread around peak oscillations (t=3.0..8.8)
    spread = 0.015 + 0.022 * np.exp(-((t_pts - 3.25) / 0.35) ** 2) + 0.018 * np.exp(-((t_pts - 4.42) / 0.35) ** 2)
    spread += 0.013 * (v_base > 0.33)
    v_pts = np.clip(v_base + rng.normal(0.0, spread), 0.008, 0.592)

    ax.scatter(
        t_pts, v_pts,
        s=15, facecolor=col["dots"], edgecolor="none",
        alpha=0.25, zorder=2, rasterized=False
    )
    ax.plot(t_dense, v_smooth, color=col["curve"], lw=2.15, solid_capstyle="round", zorder=3)

    ax.set_xlim(0.0, 10.0)
    ax.set_ylim(0.0, 0.60)
    ax.set_xticks([0, 2, 4, 6, 8, 10])
    ax.set_xticklabels(["0", "2", "4", "6", "8", "10"], fontsize=10.5, color="#000000")
    ax.set_yticks([0.0, 0.2, 0.4, 0.6])
    ax.set_yticklabels(["0", "0.2", "0.4", "0.6"], fontsize=10.5, color=col["curve"])

    ax.set_xlabel("时间 (h)", fontsize=11.5, color="#000000", labelpad=4)
    ax.set_ylabel(r"速率 $v\ (\mu\mathrm{m}\ \mathrm{s}^{-1})$", fontsize=11.5, color=col["curve"], labelpad=6)

    ax.tick_params(axis="x", which="major", direction="in", length=5.0, width=0.9, colors="#000000", pad=4)
    ax.tick_params(axis="y", which="major", direction="in", length=5.0, width=0.95, colors=col["curve"], pad=4)

    # Match reference spine styling: left & top in curve blue, bottom & right in dark charcoal/black
    ax.spines["left"].set_color(col["curve"])
    ax.spines["top"].set_color(col["curve"])
    ax.spines["bottom"].set_color("#111111")
    ax.spines["right"].set_color("#111111")
    for sp in ax.spines.values():
        sp.set_linewidth(0.95)


def _draw_phase_panel(ax, col):
    x_min, x_max = 0.085, 20.5
    y_min, y_max = 2.0, 6.0

    # Smooth 2D background phase field in (log10(x), y) space
    nx, ny = 360, 260
    lx = np.linspace(np.log10(x_min), np.log10(x_max), nx)
    yy = np.linspace(y_min, y_max, ny)
    LX, YY = np.meshgrid(lx, yy)

    # Empirical boundary curves anchored to the experimental transition data
    bx_knots = np.array([-1.10, -0.85, -0.55, -0.24, -0.05, 0.24, 0.55, 0.73, 0.98, 1.20, 1.36])
    y_lo_knots = np.array([3.32, 3.48, 3.68, 3.92, 3.90, 3.74, 3.55, 3.38, 3.05, 2.66, 2.40])
    y_hi_knots = np.array([4.26, 4.38, 4.62, 4.92, 4.84, 4.68, 4.42, 4.20, 3.80, 3.24, 2.90])

    f_lo = PchipInterpolator(bx_knots, y_lo_knots)
    f_hi = PchipInterpolator(bx_knots, y_hi_knots)
    y_lo_grid = f_lo(LX)
    y_hi_grid = f_hi(LX)

    # Soft sigmoid weights for vertical bands
    def sigmoid(z):
        return 1.0 / (1.0 + np.exp(-np.clip(z, -20.0, 20.0)))

    w_quiet = sigmoid((y_lo_grid - YY) / 0.14)
    w_top = sigmoid((YY - y_hi_grid) / 0.14)
    w_bend = np.clip(1.0 - w_quiet - w_top, 0.0, 1.0)

    # Soft horizontal split across the three upper regimes: turbulence | oscillations | pulses
    w_turb = sigmoid((-0.56 - LX) / 0.13)
    w_pulse = sigmoid((LX - 0.36) / 0.16)
    w_osc = np.clip(1.0 - w_turb - w_pulse, 0.0, 1.0)

    top_rgb = (
        w_turb[..., None] * col["bg_turb"]
        + w_osc[..., None] * col["bg_osc"]
        + w_pulse[..., None] * col["bg_pulse"]
    )
    rgb = (
        w_quiet[..., None] * col["bg_quiet"]
        + w_bend[..., None] * col["bg_bend"]
        + w_top[..., None] * top_rgb
    )
    # Apply gentle Gaussian blur for silky airbrushed transitions
    for c in range(3):
        rgb[:, :, c] = gaussian_filter(rgb[:, :, c], sigma=7.5)
    rgb = np.clip(rgb, 0.0, 1.0)

    ax.imshow(
        rgb,
        extent=(np.log10(x_min), np.log10(x_max), y_min, y_max),
        aspect="auto",
        origin="lower",
        zorder=0.5,
        interpolation="bilinear",
    )

    # Vertical minor grid lines (dashed) at 0.09, 0.2..0.9, 2..9
    minor_vals = [0.09] + [k * 0.1 for k in range(2, 10)] + [float(k) for k in range(2, 10)]
    for mv in minor_vals:
        ax.axvline(np.log10(mv), color="#5C5C5C", linestyle=(0, (2.2, 2.0)), lw=0.85, alpha=0.68, zorder=1.5)
    # Faint major grid lines
    for maj in (0.1, 1.0, 10.0):
        ax.axvline(np.log10(maj), color="#6E6E6E", linestyle="-", lw=0.55, alpha=0.55, zorder=1.5)
    ax.axhline(4.0, color="#6E6E6E", linestyle="-", lw=0.65, alpha=0.65, zorder=1.5)

    # Experimental transition data points & vertical error bars
    x_pts = np.array([0.09, 0.58, 0.88, 1.75, 5.30, 16.0])
    lx_pts = np.log10(x_pts)

    y_hi = np.array([4.30, 5.02, 4.78, 4.68, 4.18, 3.22])
    err_hi = np.array([0.11, 0.46, 0.31, 0.16, 0.09, 0.16])

    y_lo = np.array([3.22, 3.62, 3.52, 3.35, 3.22, 2.48])
    err_lo = np.array([0.48, 0.26, 0.37, 0.60, 0.54, 0.42])

    ax.errorbar(
        lx_pts, y_hi, yerr=err_hi,
        fmt="s", markersize=5.8, color=col["mk_hi"], ecolor=col["mk_hi"],
        elinewidth=1.45, capsize=3.5, capthick=1.25, zorder=4,
    )
    ax.errorbar(
        lx_pts, y_lo, yerr=err_lo,
        fmt="o", markersize=5.8, color=col["mk_lo"], ecolor=col["mk_lo"],
        elinewidth=1.45, capsize=3.5, capthick=1.25, zorder=4,
    )

    # Regime labels with subtle soft white halo for crisp readability
    halo = [pe.withStroke(linewidth=2.0, foreground="#FFFFFF", alpha=0.35)]
    ax.text(np.log10(0.185), 5.22, "活性\n湍流区", ha="center", va="center", fontsize=11.0,
            linespacing=1.18, color="#121212", path_effects=halo, zorder=5)
    ax.text(np.log10(0.84), 5.58, "振荡区", ha="center", va="center", fontsize=11.0,
            color="#121212", path_effects=halo, zorder=5)
    ax.text(np.log10(7.4), 4.86, "脉冲区", ha="center", va="center", fontsize=11.0,
            color="#121212", path_effects=halo, zorder=5)
    ax.text(np.log10(0.285), 4.24, "弯曲\n失稳区", ha="center", va="center", fontsize=11.0,
            linespacing=1.18, color="#121212", path_effects=halo, zorder=5)
    ax.text(np.log10(0.72), 2.55, "静态区", ha="center", va="center", fontsize=11.0,
            color="#121212", path_effects=halo, zorder=5)

    ax.set_xlim(np.log10(x_min), np.log10(x_max))
    ax.set_ylim(y_min, y_max)

    # Major ticks at 10^-1, 10^0, 10^1; minor ticks on log scale
    ax.set_xticks([-1.0, 0.0, 1.0])
    ax.set_xticklabels([r"$10^{-1}$", r"$10^{0}$", r"$10^{1}$"], fontsize=10.5, color="#000000")
    minor_pos = [np.log10(v) for v in minor_vals]
    ax.set_xticks(minor_pos, minor=True)
    ax.set_yticks([2, 4, 6])
    ax.set_yticklabels(["2", "4", "6"], fontsize=10.5, color="#000000")
    ax.set_ylabel("时间 (h)", fontsize=11.5, color="#000000", labelpad=6)

    ax.tick_params(axis="x", which="major", direction="in", length=5.0, width=0.9, colors="#000000", pad=4)
    ax.tick_params(axis="x", which="minor", direction="in", length=2.8, width=0.7, colors="#000000")
    ax.tick_params(axis="y", which="major", direction="in", length=5.0, width=0.9, colors="#000000", pad=4)

    for sp in ax.spines.values():
        sp.set_color("#111111")
        sp.set_linewidth(0.95)


def build_figure(out_png: Path):
    rng = np.random.default_rng(42)
    col = _get_colors()

    # Exact aspect ratio match to 760x1420 (ar = 0.5352)
    fig = plt.figure(figsize=(5.352, 10.0), facecolor="#FFFFFF")

    # Axes positioned to match the exact visual proportions of the reference
    ax_top = fig.add_axes([0.045, 0.725, 0.905, 0.258])
    ax_mid = fig.add_axes([0.214, 0.488, 0.698, 0.235])
    ax_bot = fig.add_axes([0.166, 0.067, 0.743, 0.353])

    _draw_schematic(ax_top, col)
    _draw_oscillation_panel(ax_mid, col, rng)
    _draw_phase_panel(ax_bot, col)

    # Panel label 'f' aligned cleanly with 'e' outside top-left of phase diagram
    fig.text(0.068, 0.427, "f", fontsize=16, fontweight="bold", ha="left", va="top", color="#000000")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
