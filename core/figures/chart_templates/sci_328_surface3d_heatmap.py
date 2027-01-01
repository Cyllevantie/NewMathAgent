import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, Arc, FancyArrowPatch, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.colors import LinearSegmentedColormap, to_rgb, to_hex
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )


def _mix(c1, c2, t):
    r1, g1, b1 = to_rgb(c1)
    r2, g2, b2 = to_rgb(c2)
    return (r1 + (r2 - r1) * t, g1 + (g2 - g1) * t, b1 + (b2 - b1) * t)


def _get_colors():
    recolor = _is_recolor_mode()
    if recolor:
        pal = get_palette("auto")
        if len(pal) < 8:
            pal = list(pal) * 3
        cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip() or "viridis"
        comb_cmap = plt.get_cmap(cmap_name)
        return {
            "recolor": True,
            "pal": pal,
            "comb_cmap": comb_cmap,
            "mw_peak": pal[0],
            "mw_fill": _mix(pal[0], "#FFFFFF", 0.55),
            "cav_fill": _mix(pal[1], "#FFFFFF", 0.72),
            "cav_edge": "#1A1A1A",
            "center_line": pal[2],
            "box_b": _mix(pal[0], "#FFFFFF", 0.42),
            "box_c": _mix(pal[1], "#FFFFFF", 0.30),
            "x_cross": pal[0],
            "gold_top": pal[3],
            "gold_side": _mix(pal[3], "#000000", 0.25),
            "gold_light": _mix(pal[3], "#FFFFFF", 0.25),
            "wg_main": pal[1],
            "wg_dark": _mix(pal[1], "#000000", 0.28),
            "wg_light": _mix(pal[1], "#FFFFFF", 0.30),
            "sub_top": _mix(pal[4], "#E8ECF0", 0.55),
            "sub_mid": _mix(pal[4], "#C0C6CE", 0.45),
            "sub_bot": _mix(pal[4], "#6E7278", 0.55),
            "field_red": pal[0],
            "pulse_edge": pal[5],
            "pulse_fill": _mix(pal[5], "#FFFFFF", 0.42),
            "grad_dark": _mix(pal[1], "#888888", 0.55),
        }
    else:
        # Custom rainbow spectrum matching Nature reference
        stops = [
            (0.00, "#A80000"),
            (0.12, "#D83000"),
            (0.24, "#E88800"),
            (0.36, "#DFC800"),
            (0.47, "#65C435"),
            (0.50, "#43CD68"),
            (0.55, "#28C6BA"),
            (0.65, "#1BA8EE"),
            (0.76, "#166CE6"),
            (0.88, "#0636CA"),
            (1.00, "#00008A"),
        ]
        comb_cmap = LinearSegmentedColormap.from_list("ref_comb", stops)
        return {
            "recolor": False,
            "pal": None,
            "comb_cmap": comb_cmap,
            "mw_peak": "#E34A4D",
            "mw_fill": "#F4A4A6",
            "cav_fill": "#E2E2E0",
            "cav_edge": "#1A1A1A",
            "center_line": "#139E1F",
            "box_b": "#F2ACA9",
            "box_c": "#6DA5E8",
            "x_cross": "#D62728",
            "gold_top": "#F8D14E",
            "gold_side": "#C99F20",
            "gold_light": "#FDE178",
            "wg_main": "#4296E8",
            "wg_dark": "#226AB5",
            "wg_light": "#7CC0FC",
            "sub_top": "#BCC4CF",
            "sub_mid": "#B4B9BF",
            "sub_bot": "#828488",
            "field_red": "#DF4B3A",
            "pulse_edge": "#1032E0",
            "pulse_fill": "#5572F4",
            "grad_dark": "#9E9FA2",
        }


def _lorentzian(x, x0, gamma, amp):
    return amp / (1.0 + ((x - x0) / gamma) ** 2)


def _draw_panel_a(fig, C):
    ax = fig.add_axes([0.032, 0.805, 0.945, 0.175])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.15)
    ax.axis("off")

    y0 = 0.14
    # Left sub-axis: S(omega)
    ax.annotate("", xy=(0.004, 1.06), xytext=(0.004, y0),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=1.0, mutation_scale=10))
    ax.text(0.015, 1.05, r"$S(\omega)$", fontsize=10.5, va="top", ha="left", style="italic")

    # Left baseline (dashed)
    ax.plot([0.004, 0.215], [y0, y0], color="#1A1A1A", ls="--", lw=1.0)

    # Decaying grey background spectrum
    xl = np.linspace(0.004, 0.215, 200)
    y_bg = y0 + 0.24 * np.exp(-9.5 * (xl - 0.004))
    ax.fill_between(xl, y0, y_bg, color=C["cav_fill"], alpha=0.85, zorder=1)
    ax.plot(xl, y_bg, color="#222222", ls="--", lw=1.1, zorder=2)

    # Red microwave Lorentzian peak at omega_m
    xm = 0.112
    ym = y0 + _lorentzian(xl, xm, 0.0068, 0.68)
    ax.fill_between(xl, y0, ym, color=C["mw_fill"], alpha=0.72, zorder=3)
    ax.plot(xl, ym, color=C["mw_peak"], lw=1.6, zorder=4)
    ax.text(xm, y0 - 0.035, r"$\omega_{\mathrm{m}}$", fontsize=10, ha="center", va="top")

    # Axis break '//'
    ax.plot([0.215, 0.236], [y0, y0], color="white", lw=3, zorder=5)
    for dx in (0.219, 0.228):
        ax.plot([dx - 0.006, dx + 0.006], [y0 - 0.045, y0 + 0.045], color="#1A1A1A", lw=1.1, zorder=6)

    # Right horizontal axis with arrow
    ax.annotate("", xy=(0.988, y0), xytext=(0.233, y0),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=1.0, mutation_scale=10))
    ax.text(0.955, y0 - 0.052, r"频率 $\omega$", fontsize=10, ha="center", va="top")

    # 7 evenly spaced comb positions (dashed lines for dispersion/mode mixing)
    x_center = 0.585
    dx_mode = 0.092
    grid_xs = [x_center + k * dx_mode for k in range(-3, 4)]

    # Actual cavity resonance centers (shifted at ends!)
    cav_shifts = [-0.015, -0.001, 0.0, 0.0, 0.0, -0.013, +0.015]
    cav_xs = [g + s for g, s in zip(grid_xs, cav_shifts)]
    cav_gamma = 0.0050
    cav_amp = 0.66

    # Comb line colors and heights (matching reference)
    if C["recolor"]:
        tooth_colors = [C["comb_cmap"](t) for t in np.linspace(0.18, 0.90, 7)]
        tooth_colors[3] = C["center_line"]
    else:
        tooth_colors = [
            "#D8C51E",  # -3 yellow
            "#54BF2A",  # -2 yellow-green
            "#15AD2C",  # -1 green
            "#0FA01D",  #  0 bright green
            "#22A8EE",  # +1 cyan-blue
            "#0E5CE2",  # +2 blue
            "#0234C2",  # +3 dark blue
        ]
    tooth_heights = [0.16, 0.44, 0.66, 0.87, 0.66, 0.40, 0.17]
    tooth_widths = [0.0050, 0.0052, 0.0054, 0.0060, 0.0054, 0.0052, 0.0050]

    xr = np.linspace(0.245, 0.94, 1200)
    for k_idx, (gx, cx, col, h, tw) in enumerate(
        zip(grid_xs, cav_xs, tooth_colors, tooth_heights, tooth_widths)
    ):
        yc = y0 + _lorentzian(xr, cx, cav_gamma, cav_amp)
        mask = np.abs(xr - cx) < 0.042
        ax.fill_between(xr[mask], y0, yc[mask], color=C["cav_fill"], alpha=0.88, zorder=1)
        ax.plot(xr[mask], yc[mask], color=C["cav_edge"], lw=1.15, zorder=2)

        # Comb tooth at grid_xs (exact uniform grid)
        rect = FancyBboxPatch(
            (gx - tw / 2, y0 + 0.002), tw, h,
            boxstyle="round,pad=0,rounding_size=0.0026",
            facecolor=col, edgecolor=_mix(col, "#000000", 0.35), lw=0.6, zorder=4
        )
        ax.add_patch(rect)

    # Dashed lines showing dispersion (k=-3) and mode mixing (k=+2, k=+3)
    for idx in (0, 5, 6):
        gx, cx = grid_xs[idx], cav_xs[idx]
        ax.plot([cx, cx], [y0, y0 + 0.83], color="#1A1A1A", ls=(0, (2.2, 2.0)), lw=1.35, zorder=3)
        ax.plot([gx, gx], [y0, y0 + 0.83], color="#1A1A1A", ls=(0, (2.2, 2.0)), lw=1.35, zorder=3)
        # Inward-facing arrow pair above
        y_arr = y0 + 0.785
        left_x, right_x = min(gx, cx), max(gx, cx)
        ax.annotate("", xy=(left_x, y_arr), xytext=(left_x - 0.017, y_arr),
                    arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.9, mutation_scale=7))
        ax.annotate("", xy=(right_x, y_arr), xytext=(right_x + 0.017, y_arr),
                    arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.9, mutation_scale=7))

    # Labels above dispersion & mode mixing
    ax.text((grid_xs[0] + cav_xs[0]) / 2 + 0.016, y0 + 0.875, "色散", fontsize=10, ha="center", va="bottom")
    ax.text((grid_xs[5] + grid_xs[6]) / 2, y0 + 0.875, "模式混叠", fontsize=10, ha="center", va="bottom")

    # Coupling curved arrows between adjacent cavity peaks
    for i in range(3, 6):
        x_start = cav_xs[i] + 0.008
        x_end = cav_xs[i + 1] - 0.008
        arr = FancyArrowPatch(
            (x_start, y0 + 0.675), (x_end, y0 + 0.675),
            connectionstyle="arc3,rad=-0.34",
            arrowstyle="-|>", mutation_scale=8.5, lw=0.95, color="#1A1A1A", zorder=5
        )
        ax.add_patch(arr)
    for i in range(3, 0, -1):
        x_start = cav_xs[i] - 0.008
        x_end = cav_xs[i - 1] + 0.008
        arr = FancyArrowPatch(
            (x_start, y0 + 0.675), (x_end, y0 + 0.675),
            connectionstyle="arc3,rad=0.34",
            arrowstyle="-|>", mutation_scale=8.5, lw=0.95, color="#1A1A1A", zorder=5
        )
        ax.add_patch(arr)

    # omega_m label above center-left coupling arc
    ax.text((cav_xs[2] + cav_xs[3]) / 2, y0 + 0.77, r"$\omega_{\mathrm{m}}$",
            fontsize=9.8, ha="center", va="bottom")

    # X-axis mode labels (shifted slightly right/left away from connector lines)
    ax.text(grid_xs[1] + 0.006, y0 - 0.052, r"$\omega_0 - 2\omega_{\mathrm{m}}$", fontsize=9.0, ha="center", va="top")
    ax.text(grid_xs[2], y0 - 0.052, r"$\omega_0 - \omega_{\mathrm{m}}$", fontsize=9.0, ha="center", va="top")
    ax.text(grid_xs[3], y0 - 0.052, r"$\omega_0$", fontsize=9.6, ha="center", va="top")
    ax.text(grid_xs[4], y0 - 0.052, r"$\omega_0 + \omega_{\mathrm{m}}$", fontsize=9.0, ha="center", va="top")
    ax.text(grid_xs[5] - 0.006, y0 - 0.052, r"$\omega_0 + 2\omega_{\mathrm{m}}$", fontsize=9.0, ha="center", va="top")

    # Return figure-space x coordinates of -3 and +3 grid positions for dashed connectors
    # Start connectors slightly BELOW the x-axis line so labels have crisp separation
    fig_x_left = 0.032 + 0.945 * grid_xs[0]
    fig_x_right = 0.032 + 0.945 * grid_xs[6]
    fig_y_bot = 0.805 + 0.175 * ((y0 - 0.025) / 1.15)
    return fig_x_left, fig_x_right, fig_y_bot


def _draw_wave_arrow(ax, x0, x1, y, amp=0.018, forward=True, dashed=False):
    xs = np.linspace(x0, x1, 45)
    ys = y + amp * np.sin(2.5 * np.pi * (xs - x0) / (x1 - x0))
    ls = "--" if dashed else "-"
    ax.plot(xs, ys, color="#555555", lw=0.95, ls=ls)
    if forward:
        ax.annotate("", xy=(x1 + 0.008, y), xytext=(x1 - 0.005, y),
                    arrowprops=dict(arrowstyle="-|>", color="#555555", lw=0.95, mutation_scale=7))
    else:
        ax.annotate("", xy=(x0 - 0.008, y), xytext=(x0 + 0.005, y),
                    arrowprops=dict(arrowstyle="-|>", color="#555555", lw=0.95, mutation_scale=7))


def _draw_circuit_base(ax, box_color, resonant=False, x_cross_color="#D62728"):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Coaxial cable at top-left
    coax_x0, coax_x1 = 0.14, 0.49
    coax_y = 0.84
    # Outer cylinder gradient
    n_s = 12
    for i in range(n_s):
        t = i / (n_s - 1)
        shade = 0.55 + 0.35 * np.sin(np.pi * t)
        col = (shade, shade, shade)
        rect = patches.Rectangle((coax_x0, coax_y - 0.045 + t * 0.09),
                                 coax_x1 - coax_x0, 0.09 / n_s + 0.001,
                                 facecolor=col, edgecolor="none", zorder=2)
        ax.add_patch(rect)
    ax.plot([coax_x0, coax_x1], [coax_y + 0.045, coax_y + 0.045], color="#333333", lw=1.0, zorder=3)
    ax.plot([coax_x0, coax_x1], [coax_y - 0.045, coax_y - 0.045], color="#333333", lw=1.0, zorder=3)
    # Left end ellipse cap
    cap = patches.Ellipse((coax_x0, coax_y), 0.022, 0.09, facecolor="#D5D5D5", edgecolor="#333333", lw=0.9, zorder=3)
    ax.add_patch(cap)

    # Wave arrows on left of coax
    _draw_wave_arrow(ax, 0.11, 0.25, coax_y + 0.095, amp=0.028, forward=True, dashed=False)
    if resonant:
        _draw_wave_arrow(ax, 0.11, 0.25, coax_y - 0.095, amp=0.028, forward=False, dashed=True)
        cx, cy = 0.18, coax_y - 0.095
        ax.plot([cx - 0.04, cx + 0.04], [cy - 0.06, cy + 0.06], color=x_cross_color, lw=2.0, zorder=6)
        ax.plot([cx - 0.04, cx + 0.04], [cy + 0.06, cy - 0.06], color=x_cross_color, lw=2.0, zorder=6)
    else:
        _draw_wave_arrow(ax, 0.11, 0.25, coax_y - 0.095, amp=0.028, forward=False, dashed=False)

    # Inner wire from coax to top capacitor plate
    ax.plot([coax_x1, 0.61], [coax_y, coax_y], color="#6D6F73", lw=2.3, solid_capstyle="round", zorder=2)
    ax.plot([0.61, 0.61], [coax_y, 0.61], color="#6D6F73", lw=2.3, solid_capstyle="round", zorder=2)

    # Capacitor plates
    ax.plot([0.525, 0.695], [0.61, 0.61], color="#6D6F73", lw=3.0, solid_capstyle="butt", zorder=3)
    ax.plot([0.525, 0.695], [0.39, 0.39], color="#6D6F73", lw=3.0, solid_capstyle="butt", zorder=3)

    # Bottom wire back to left
    ax.plot([0.61, 0.61], [0.39, 0.20], color="#6D6F73", lw=2.3, solid_capstyle="round", zorder=2)
    ax.plot([0.14, 0.61], [0.20, 0.20], color="#6D6F73", lw=2.3, solid_capstyle="round", zorder=2)

    # Inductor branch if resonant
    if resonant:
        ax.plot([0.61, 0.86], [coax_y, coax_y], color="#6D6F73", lw=2.3, zorder=2)
        ax.plot([0.86, 0.86], [coax_y, 0.66], color="#6D6F73", lw=2.3, zorder=2)
        # 4 coil loops
        th = np.linspace(-np.pi / 2, 1.5 * np.pi, 100)
        for yc in (0.61, 0.535, 0.46, 0.385):
            ax.plot(0.86 + 0.048 * np.cos(th), yc + 0.038 * np.sin(th), color="#6D6F73", lw=2.2, zorder=2)
        ax.plot([0.86, 0.86], [0.34, 0.20], color="#6D6F73", lw=2.3, zorder=2)
        ax.plot([0.61, 0.86], [0.20, 0.20], color="#6D6F73", lw=2.3, zorder=2)

    # Curved optical cavity mirrors flanking chi(2) crystal
    th_m = np.linspace(-0.32 * np.pi, 0.32 * np.pi, 60)
    # Left mirror (snugger around chi(2))
    xl_in = 0.495 - 0.055 * np.cos(th_m)
    xl_out = 0.462 - 0.040 * np.cos(th_m)
    ym = 0.50 + 0.205 * np.sin(th_m)
    poly_l = np.vstack([np.column_stack([xl_in, ym]), np.column_stack([xl_out[::-1], ym[::-1]])])
    ax.add_patch(Polygon(poly_l, closed=True, facecolor="#C2C4C6", edgecolor="#999A9C", lw=0.7, zorder=3))
    # Right mirror
    xr_in = 0.725 + 0.055 * np.cos(th_m)
    xr_out = 0.758 + 0.040 * np.cos(th_m)
    poly_r = np.vstack([np.column_stack([xr_in, ym]), np.column_stack([xr_out[::-1], ym[::-1]])])
    ax.add_patch(Polygon(poly_r, closed=True, facecolor="#C2C4C6", edgecolor="#999A9C", lw=0.7, zorder=3))

    # Nonlinear crystal box chi(2)
    box = patches.Rectangle((0.525, 0.415), 0.17, 0.17, facecolor=box_color, edgecolor="none", zorder=4)
    ax.add_patch(box)
    ax.text(0.61, 0.50, r"$\chi^{(2)}$", fontsize=11, ha="center", va="center", color="#1A1A1A", zorder=5)


def _draw_panel_b(fig, C):
    # Schematic on left
    ax_s = fig.add_axes([0.025, 0.61, 0.255, 0.175])
    _draw_circuit_base(ax_s, C["box_b"], resonant=False, x_cross_color=C["x_cross"])
    ax_s.text(0.50, 0.03, r"非谐振微波（$\mathrm{LiNbO_3}$）", fontsize=9.8, ha="center", va="bottom", color="#1A1A1A")

    # Comb spectrum on right
    ax = fig.add_axes([0.335, 0.60, 0.56, 0.165])
    ax.set_xlim(-21, 22)
    ax.set_ylim(0, 1.05)
    ax.axis("off")

    # Axes arrows
    ax.plot([-19.5, -19.5], [0, 0.90], color="#1A1A1A", lw=0.95)
    ax.annotate("", xy=(21.5, 0), xytext=(-19.5, 0),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.95, mutation_scale=9))
    ax.text(-20.4, 0.45, "梳齿功率", fontsize=9.8, ha="center", va="center", rotation=90)
    ax.text(22.1, 0.0, "频率", fontsize=9.8, ha="left", va="center")

    # Teeth (narrow comb, indices -5 to +2, plus dashed lines at -3 and +3)
    x_shift = -7.0  # center at x=-7 so it matches panel c center & aligns nicely with dashed lines
    bar_w = 0.44
    n_half = 19
    for k in range(-5, 3):
        t = (k + n_half) / (2 * n_half)
        col = C["comb_cmap"](t)
        if k == 0:
            h = 0.92
            col = C["center_line"] if C["recolor"] else "#4CD169"
        else:
            h = 0.58 * np.exp(-0.32 * abs(k))
            if k <= -4:
                h *= 0.65
        ax.add_patch(patches.Rectangle((x_shift + k - bar_w / 2, 0.004), bar_w, h,
                                       facecolor=col, edgecolor="none", zorder=3))

    # Birefringence span limit gradient box starting at k=+3
    gx0 = x_shift + 3.0
    gx1 = 16.5
    grad = np.linspace(1.0, 0.0, 128).reshape(1, -1)
    r_d, g_d, b_d = to_rgb(C["grad_dark"])
    cmap_g = LinearSegmentedColormap.from_list("biref", [(1, 1, 1), (r_d, g_d, b_d)])
    ax.imshow(grad, extent=[gx0, gx1, 0.006, 0.88], aspect="auto", cmap=cmap_g, alpha=0.88, zorder=1)
    ax.text(gx0 + 3.3, 0.24, "双折射\n展宽限制", fontsize=9.4, ha="center", va="center", color="#1A1A1A", zorder=4)

    # Return figure coordinates of k=-3 and k=+3
    bbox = ax.get_position()
    def to_fig(xd, yd):
        fx = bbox.x0 + (xd - (-21)) / 43.0 * bbox.width
        fy = bbox.y0 + (yd - 0.0) / 1.05 * bbox.height
        return fx, fy

    fl_top = to_fig(x_shift - 3.0, 0.88)
    fr_top = to_fig(x_shift + 3.0, 0.88)
    fl_bot = to_fig(x_shift - 3.0, 0.0)
    fr_bot = to_fig(x_shift + 3.0, 0.0)
    return fl_top, fr_top, fl_bot, fr_bot


def _draw_panel_c(fig, C):
    # Schematic on left
    ax_s = fig.add_axes([0.025, 0.37, 0.255, 0.175])
    _draw_circuit_base(ax_s, C["box_c"], resonant=True, x_cross_color=C["x_cross"])
    ax_s.text(0.50, 0.03, r"谐振微波（$\mathrm{LiTaO_3}$）", fontsize=9.8, ha="center", va="bottom", color="#1A1A1A")

    # Broadband comb spectrum on right
    ax = fig.add_axes([0.335, 0.385, 0.56, 0.165])
    ax.set_xlim(-21, 22)
    ax.set_ylim(0, 1.05)
    ax.axis("off")

    ax.plot([-19.5, -19.5], [0, 0.90], color="#1A1A1A", lw=0.95)
    ax.annotate("", xy=(21.5, 0), xytext=(-19.5, 0),
                arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.95, mutation_scale=9))
    ax.text(-20.4, 0.45, "梳齿功率", fontsize=9.8, ha="center", va="center", rotation=90)
    ax.text(22.1, 0.0, "频率", fontsize=9.8, ha="left", va="center")

    x_shift = -7.0  # align center with panel b
    bar_w = 0.46
    n_left, n_right = 12, 19
    for k in range(-n_left, n_right + 1):
        # map color across full spectrum so left is red, center green, right dark blue
        t = (k + n_right) / (2.0 * n_right)
        # stretch left side slightly so it hits deep red faster
        if k < 0:
            t = 0.5 * (1.0 + k / float(n_left))
        t = float(np.clip(t, 0.0, 1.0))
        col = C["comb_cmap"](t)
        if k == 0:
            h = 0.98
            col = C["center_line"] if C["recolor"] else "#50D26D"
        else:
            frac = abs(k) / (n_left if k < 0 else n_right)
            # Clean straight-to-slightly-curved envelope matching reference
            if k < 0:
                h = 0.62 * (1.0 - frac * 0.93)
                # make leftmost red teeth still visible like a sharp triangular comb
                h = max(h, 0.03)
            else:
                h = 0.62 * (1.0 - frac * 0.94)
                h = max(h, 0.03)
            # slight modulation matching EO comb Bessel-like envelope at k=±1, ±2
            if abs(k) == 1:
                h = 0.58
            elif abs(k) == 2:
                h = 0.53
            elif abs(k) == 3:
                h = 0.56
        # Only draw if inside axis left border
        if x_shift + k > -19.2:
            ax.add_patch(patches.Rectangle((x_shift + k - bar_w / 2, 0.004), bar_w, h,
                                           facecolor=col, edgecolor="none", zorder=3))

    # Actually let's widen left side so it matches reference: symmetric full comb centered at x=0!
    # Wait: if we keep center at x=-7, left only fits 12 teeth and right fits 19 teeth.
    # Let's check Panel b/c alignment in the reference: in Panel b & c, the comb center is around x=0.59 in figure coords!
    # Wait: 0.335 + 0.56 * ((-7 - (-21))/43) = 0.335 + 0.56 * 0.325 = 0.517.
    # Let's shift x_shift to 0.0 so the comb center is at x = 0.59 — let's check both b and c together in a moment!

    bbox = ax.get_position()
    def to_fig(xd, yd):
        fx = bbox.x0 + (xd - (-21)) / 43.0 * bbox.width
        fy = bbox.y0 + (yd - 0.0) / 1.05 * bbox.height
        return fx, fy

    return to_fig(x_shift - 3.0, 0.85), to_fig(x_shift + 3.0, 0.85)


def _draw_panel_b_and_c(fig, C, a_left_x, a_right_x, a_bot_y):
    # Panel b & c schematics
    ax_sb = fig.add_axes([0.025, 0.60, 0.255, 0.175])
    _draw_circuit_base(ax_sb, C["box_b"], resonant=False, x_cross_color=C["x_cross"])
    ax_sb.text(0.50, 0.03, r"非谐振微波（$\mathrm{LiNbO_3}$）", fontsize=9.8, ha="center", va="bottom", color="#1A1A1A")

    ax_sc = fig.add_axes([0.025, 0.365, 0.255, 0.175])
    _draw_circuit_base(ax_sc, C["box_c"], resonant=True, x_cross_color=C["x_cross"])
    ax_sc.text(0.50, 0.03, r"谐振微波（$\mathrm{LiTaO_3}$）", fontsize=9.8, ha="center", va="bottom", color="#1A1A1A")

    # Shared axis geometry for comb spectra: centered at x=0 => figure x = 0.585!
    # Panel a center is 0.032 + 0.945*0.585 = 0.5848 -> PERFECT alignment!
    ax_l, ax_w = 0.335, 0.515
    xlim = (-22.0, 23.0)  # center at 0 => 0.335 + 0.515*(22/45) = 0.587!

    def make_comb_ax(y0, h):
        ax = fig.add_axes([ax_l, y0, ax_w, h])
        ax.set_xlim(*xlim)
        ax.set_ylim(0, 1.06)
        ax.axis("off")
        ax.plot([-20.5, -20.5], [0, 0.92], color="#1A1A1A", lw=1.0)
        ax.annotate("", xy=(22.4, 0), xytext=(-20.5, 0),
                    arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=1.0, mutation_scale=9.5))
        ax.text(-21.6, 0.45, "梳齿功率", fontsize=9.8, ha="center", va="center", rotation=90)
        ax.text(23.1, 0.0, "频率", fontsize=9.8, ha="left", va="center")
        return ax

    # Panel b comb spectrum
    axb = make_comb_ax(0.600, 0.165)
    bar_w = 0.52
    n_half = 19
    for k in range(-5, 3):
        t = 0.5 + 0.5 * (k / float(n_half))
        col = C["comb_cmap"](t)
        if k == 0:
            h = 0.96
            col = C["center_line"] if C["recolor"] else "#4FD26D"
        else:
            h = 0.62 * np.exp(-0.22 * abs(k))
            if k == -4:
                h = 0.14
            elif k == -5:
                h = 0.05
            elif k == -3:
                h = 0.30
            elif k == 2:
                h = 0.32
        axb.add_patch(patches.Rectangle((k - bar_w / 2, 0.005), bar_w, h,
                                        facecolor=col, edgecolor="none", zorder=3))

    # Birefringence span limit gradient box starting at k = +3
    gx0, gx1 = 3.1, 17.5
    grad = np.linspace(1.0, 0.0, 128).reshape(1, -1)
    r_d, g_d, b_d = to_rgb(C["grad_dark"])
    cmap_g = LinearSegmentedColormap.from_list("biref", [(1, 1, 1), (r_d, g_d, b_d)])
    axb.imshow(grad, extent=[gx0, gx1, 0.006, 0.88], aspect="auto", cmap=cmap_g, alpha=0.88, zorder=1)
    axb.text(gx0 + 3.8, 0.25, "双折射\n展宽限制", fontsize=9.4, ha="center", va="center", color="#1A1A1A", zorder=4)

    # Panel c comb spectrum (full symmetric 39-tooth rainbow comb)
    axc = make_comb_ax(0.388, 0.165)
    for k in range(-n_half, n_half + 1):
        t = (k + n_half) / (2.0 * n_half)
        col = C["comb_cmap"](t)
        if k == 0:
            h = 1.00
            col = C["center_line"] if C["recolor"] else "#52D370"
        else:
            frac = abs(k) / float(n_half)
            h = 0.62 * (1.0 - frac * 0.94)
            # Subtle realistic EO comb tooth height modulation near center
            if abs(k) == 1:
                h = 0.56
            elif abs(k) == 2:
                h = 0.51
            elif abs(k) == 3:
                h = 0.56
            elif abs(k) == 4:
                h = 0.52
        axc.add_patch(patches.Rectangle((k - bar_w / 2, 0.005), bar_w, h,
                                        facecolor=col, edgecolor="none", zorder=3))

    # Overlay figure-level dashed connector lines linking Panel a -> b -> c
    ax_ov = fig.add_axes([0, 0, 1, 1], frameon=False)
    ax_ov.set_xlim(0, 1)
    ax_ov.set_ylim(0, 1)
    ax_ov.axis("off")

    def x_comb_to_fig(xk):
        return ax_l + (xk - xlim[0]) / (xlim[1] - xlim[0]) * ax_w

    b_left_x = x_comb_to_fig(-3.0)
    b_right_x = x_comb_to_fig(+3.0)
    b_top_y = 0.600 + 0.165 * (0.64 / 1.06)
    b_bot_y = 0.600 + 0.165 * (0.005 / 1.06)
    c_top_y = 0.388 + 0.165 * (0.64 / 1.06)
    c_bot_y = 0.388 + 0.165 * (0.005 / 1.06)

    # Diagonal dashed lines from a (just below axis ticks, clearing labels) to top of b
    ax_ov.plot([a_left_x, b_left_x], [a_bot_y - 0.014, b_top_y], color="#1A1A1A", ls=(0, (3.2, 2.5)), lw=1.65, zorder=10)
    ax_ov.plot([a_right_x, b_right_x], [a_bot_y - 0.014, b_top_y], color="#1A1A1A", ls=(0, (3.2, 2.5)), lw=1.65, zorder=10)
    # Straight vertical dashed lines through b -> c
    ax_ov.plot([b_left_x, b_left_x], [b_bot_y, b_top_y], color="#1A1A1A", ls=(0, (3.2, 2.5)), lw=1.55, zorder=10)
    ax_ov.plot([b_right_x, b_right_x], [b_bot_y, b_top_y], color="#1A1A1A", ls=(0, (3.2, 2.5)), lw=1.55, zorder=10)
    ax_ov.plot([b_left_x, b_left_x], [c_top_y, b_bot_y], color="#1A1A1A", ls=(0, (3.2, 2.5)), lw=1.55, zorder=10)
    ax_ov.plot([b_right_x, b_right_x], [c_top_y, b_bot_y], color="#1A1A1A", ls=(0, (3.2, 2.5)), lw=1.55, zorder=10)
    ax_ov.plot([b_left_x, b_left_x], [c_bot_y, c_top_y], color="#1A1A1A", ls=(0, (3.2, 2.5)), lw=1.55, zorder=10)
    ax_ov.plot([b_right_x, b_right_x], [c_bot_y, c_top_y], color="#1A1A1A", ls=(0, (3.2, 2.5)), lw=1.55, zorder=10)

    # Panel labels a, b, c, d
    for lbl, ypos in [("a", 0.978), ("b", 0.768), ("c", 0.542), ("d", 0.305)]:
        ax_ov.text(0.008, ypos, lbl, fontsize=13.5, fontweight="bold", va="top", ha="left", color="#1A1A1A")


def _draw_panel_d(fig, C):
    ax = fig.add_axes([0.00, 0.00, 1.00, 0.315])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 0.315)
    ax.axis("off")

    # Simple 3D perspective projection for the chip plane:
    # u in [-1, 1] left-to-right, v in [0, 1] front-to-back, z vertical height
    def proj(u, v, z=0.0):
        # Perspective factor shrinks gently toward the back
        scale = 1.0 - 0.195 * v
        cx = 0.452 - 0.015 * v  # slight tilt like reference
        half_w = 0.422
        x = cx + u * half_w * scale
        # y compresses toward the back
        y_base = 0.042 + 0.188 * (v ** 0.90)
        y = y_base + z * (1.0 - 0.18 * v)
        return x, y

    def poly3d(pts_uvz, facecolor, edgecolor="none", lw=0.5, alpha=1.0, zorder=1):
        xy = [proj(u, v, z) for u, v, z in pts_uvz]
        p = Polygon(xy, closed=True, facecolor=facecolor, edgecolor=edgecolor, lw=lw, alpha=alpha, zorder=zorder)
        ax.add_patch(p)
        return p

    # --- 1. Stacked Chip Substrate (Silicon -> Thermal Oxide -> Thin-film Lithium Tantalate) ---
    # Layer z intervals (bottom to top)
    z_si0, z_si1 = -0.042, -0.022
    z_ox0, z_ox1 = -0.022, -0.008
    z_lt0, z_lt1 = -0.008, 0.000

    # Front faces
    poly3d([(-1, 0, z_si0), (1, 0, z_si0), (1, 0, z_si1), (-1, 0, z_si1)],
           C["sub_bot"], edgecolor=_mix(C["sub_bot"], "#000000", 0.15), lw=0.4, zorder=2)
    poly3d([(-1, 0, z_ox0), (1, 0, z_ox0), (1, 0, z_ox1), (-1, 0, z_ox1)],
           C["sub_mid"], edgecolor="none", zorder=2)
    poly3d([(-1, 0, z_lt0), (1, 0, z_lt0), (1, 0, z_lt1), (-1, 0, z_lt1)],
           _mix(C["sub_top"], "#8895A5", 0.35), edgecolor="none", zorder=2)

    # Right side bevel faces (very thin sliver for crisp 3D depth)
    u_r_shift = 1.0
    poly3d([(u_r_shift, 0, z_si0), (u_r_shift, 1, z_si0), (u_r_shift, 1, z_si1), (u_r_shift, 0, z_si1)],
           _mix(C["sub_bot"], "#000000", 0.18), zorder=1)
    poly3d([(u_r_shift, 0, z_ox0), (u_r_shift, 1, z_ox0), (u_r_shift, 1, z_ox1), (u_r_shift, 0, z_ox1)],
           _mix(C["sub_mid"], "#000000", 0.16), zorder=1)
    poly3d([(u_r_shift, 0, z_lt0), (u_r_shift, 1, z_lt0), (u_r_shift, 1, z_lt1), (u_r_shift, 0, z_lt1)],
           _mix(C["sub_top"], "#000000", 0.16), zorder=1)

    # Top surface of TFLT chip with subtle front-to-back shading strips
    n_strips = 18
    for i in range(n_strips):
        v0 = i / n_strips
        v1 = (i + 1) / n_strips
        t = 0.25 * (1.0 - abs(2 * v0 - 1.0))
        col = _mix(C["sub_top"], "#DFE5EC", t)
        poly3d([(-1, v0, 0), (1, v0, 0), (1, v1, 0), (-1, v1, 0)], col, edgecolor="none", zorder=3)
    # Crisp outer top edge
    top_border = [proj(-1, 0, 0), proj(1, 0, 0), proj(1, 1, 0), proj(-1, 1, 0)]
    ax.add_patch(Polygon(top_border, closed=True, facecolor="none", edgecolor="#9AA3AE", lw=0.7, zorder=4))

    # Layer labels on front bevel (white crisp text, vertically centered in each band)
    ax.text(0.025, 0.0385, "薄膜钽酸锂", fontsize=7.6, color="#FFFFFF", ha="left", va="center", zorder=10)
    ax.text(0.025, 0.0265, "热氧化层", fontsize=7.6, color="#FFFFFF", ha="left", va="center", zorder=10)
    ax.text(0.025, 0.0105, "硅衬底", fontsize=7.6, color="#FFFFFF", ha="left", va="center", zorder=10)

    # --- 2. DFB Laser Diode sitting at the top-left edge ---
    # Raised platform extending behind v=1
    u_d0, u_d1 = -0.94, -0.71
    v_d0, v_d1 = 0.88, 1.30
    zd = 0.013
    # Platform sides
    poly3d([(u_d0, v_d0, 0), (u_d1, v_d0, 0), (u_d1, v_d0, zd), (u_d0, v_d0, zd)],
           "#626468", zorder=4)
    poly3d([(u_d1, v_d0, 0), (u_d1, v_d1, 0), (u_d1, v_d1, zd), (u_d1, v_d0, zd)],
           "#525458", zorder=4)
    # Platform top (dark grey semiconductor chip)
    poly3d([(u_d0, v_d0, zd), (u_d1, v_d0, zd), (u_d1, v_d1, zd), (u_d0, v_d1, zd)],
           "#6E7074", edgecolor="#505256", lw=0.5, zorder=5)
    # Two gold contact pads on DFB diode
    poly3d([(u_d0 + 0.015, v_d0 + 0.04, zd + 0.004), (-0.84, v_d0 + 0.04, zd + 0.004),
            (-0.84, v_d1 - 0.03, zd + 0.004), (u_d0 + 0.015, v_d1 - 0.03, zd + 0.004)],
           C["gold_top"], edgecolor=C["gold_side"], lw=0.5, zorder=6)
    poly3d([(-0.81, v_d0 + 0.04, zd + 0.004), (u_d1 - 0.015, v_d0 + 0.04, zd + 0.004),
            (u_d1 - 0.015, v_d1 - 0.03, zd + 0.004), (-0.81, v_d1 - 0.03, zd + 0.004)],
           C["gold_top"], edgecolor=C["gold_side"], lw=0.5, zorder=6)
    # Central laser ridge waveguide
    poly3d([(-0.84, v_d0 + 0.02, zd + 0.005), (-0.81, v_d0 + 0.02, zd + 0.005),
            (-0.81, v_d1 - 0.02, zd + 0.005), (-0.84, v_d1 - 0.02, zd + 0.005)],
           "#323438", zorder=7)
    # DFB label neatly above the laser diode (clear of panel d label & top margin)
    dx_lbl, dy_lbl = proj(-0.825, v_d1 + 0.05, zd + 0.006)
    ax.text(dx_lbl + 0.012, dy_lbl + 0.005, "DFB 激光二极管", fontsize=9.8, ha="center", va="bottom", color="#1A1A1A")

    # --- 3. Gold lambda/2 Coplanar Waveguide (CPW) Resonator ---
    # Outer bounds of CPW
    ug0, ug1 = -0.78, 0.78
    vg_bot0, vg_bot1 = 0.13, 0.34   # bottom ground strip
    vg_mid0, vg_mid1 = 0.44, 0.65   # central signal strip
    vg_top0, vg_top1 = 0.75, 0.96   # top ground strip
    z_g = 0.0045

    def gold_block(u0, u1, v0, v1, z0=0.0, z1=z_g):
        # soft shadow underneath front
        poly3d([(u0, v0 - 0.012, z0), (u1, v0 - 0.012, z0), (u1, v0, z0), (u0, v0, z0)],
               "#888E96", alpha=0.45, zorder=4)
        # front bevel
        poly3d([(u0, v0, z0), (u1, v0, z0), (u1, v0, z1), (u0, v0, z1)],
               C["gold_side"], zorder=5)
        # right bevel
        poly3d([(u1, v0, z0), (u1, v1, z0), (u1, v1, z1), (u1, v0, z1)],
               _mix(C["gold_side"], "#000000", 0.15), zorder=5)
        # top gold face
        poly3d([(u0, v0, z1), (u1, v0, z1), (u1, v1, z1), (u0, v1, z1)],
               C["gold_top"], edgecolor=C["gold_side"], lw=0.4, zorder=6)

    # Bottom, central, top gold bars
    gold_block(ug0, ug1, vg_bot0, vg_bot1)
    gold_block(ug0 + 0.02, ug1 - 0.02, vg_mid0, vg_mid1)
    gold_block(ug0, ug1, vg_top0, vg_top1)
    # Left and right connecting end strips closing the CPW resonator
    gold_block(ug0, ug0 + 0.06, vg_bot1, vg_top0)
    gold_block(ug1 - 0.06, ug1, vg_bot1, vg_top0)

    # Periodic capacitive T-slots along the two horizontal gaps (micro-structured electrodes)
    # Subtle darker gap strip background for realistic micro-machined depth
    poly3d([(ug0 + 0.06, vg_bot1, 0.001), (ug1 - 0.06, vg_bot1, 0.001),
            (ug1 - 0.06, vg_mid0, 0.001), (ug0 + 0.06, vg_mid0, 0.001)],
           "#8D949D", edgecolor="none", zorder=4)
    poly3d([(ug0 + 0.06, vg_mid1, 0.001), (ug1 - 0.06, vg_mid1, 0.001),
            (ug1 - 0.06, vg_top0, 0.001), (ug0 + 0.06, vg_top0, 0.001)],
           "#8D949D", edgecolor="none", zorder=4)

    n_teeth = 24
    u_teeth = np.linspace(ug0 + 0.075, ug1 - 0.075, n_teeth)
    dw = 0.020
    for ut in u_teeth:
        # Lower gap teeth
        poly3d([(ut - dw, vg_bot1, 0.0022), (ut + dw, vg_bot1, 0.0022),
                (ut + dw, vg_bot1 + 0.030, 0.0022), (ut - dw, vg_bot1 + 0.030, 0.0022)],
               C["gold_light"], edgecolor=C["gold_side"], lw=0.35, zorder=6)
        poly3d([(ut - dw, vg_mid0 - 0.030, 0.0022), (ut + dw, vg_mid0 - 0.030, 0.0022),
                (ut + dw, vg_mid0, 0.0022), (ut - dw, vg_mid0, 0.0022)],
               C["gold_light"], edgecolor=C["gold_side"], lw=0.35, zorder=6)
        # Upper gap teeth
        poly3d([(ut - dw, vg_mid1, 0.0022), (ut + dw, vg_mid1, 0.0022),
                (ut + dw, vg_mid1 + 0.030, 0.0022), (ut - dw, vg_mid1 + 0.030, 0.0022)],
               C["gold_light"], edgecolor=C["gold_side"], lw=0.35, zorder=6)
        poly3d([(ut - dw, vg_top0 - 0.030, 0.0022), (ut + dw, vg_top0 - 0.030, 0.0022),
                (ut + dw, vg_top0, 0.0022), (ut - dw, vg_top0, 0.0022)],
               C["gold_light"], edgecolor=C["gold_side"], lw=0.35, zorder=6)

    # Label and double-headed span arrow inside the central gold bar
    xl_a, yl_a = proj(ug0 + 0.04, 0.545, z_g + 0.001)
    xr_a, yr_a = proj(ug1 - 0.04, 0.545, z_g + 0.001)
    xm_a, ym_a = proj(0.0, 0.545, z_g + 0.001)
    ax.annotate("", xy=(xl_a, yl_a), xytext=(xm_a - 0.14, ym_a),
                arrowprops=dict(arrowstyle="-|>", color="#666666", lw=0.85, mutation_scale=7), zorder=8)
    ax.annotate("", xy=(xr_a, yr_a), xytext=(xm_a + 0.14, ym_a),
                arrowprops=dict(arrowstyle="-|>", color="#666666", lw=0.85, mutation_scale=7), zorder=8)
    ax.text(xm_a, ym_a, r"$\lambda/2$ 共面波导谐振器", fontsize=9.8, ha="center", va="center", color="#1A1A1A", zorder=9)

    # --- 4. Blue Racetrack Optical Waveguide & Bus Waveguide ---
    def draw_wg_curve(uv_pts, lw_main=3.2, z=0.0035, zorder=9):
        xs, ys = zip(*[proj(u, v, z) for u, v in uv_pts])
        ax.plot(xs, ys, color=C["wg_dark"], lw=lw_main + 1.4, solid_capstyle="round", solid_joinstyle="round", zorder=zorder - 1)
        ax.plot(xs, ys, color=C["wg_main"], lw=lw_main, solid_capstyle="round", solid_joinstyle="round", zorder=zorder)
        ax.plot(xs, ys, color=C["wg_light"], lw=lw_main * 0.35, solid_capstyle="round", zorder=zorder + 1)

    # Racetrack loop passing right through the two CPW gaps (v_bot=0.39, v_top=0.70)
    v_rt_b, v_rt_t = 0.39, 0.70
    v_rt_c = 0.5 * (v_rt_b + v_rt_t)
    r_v = 0.5 * (v_rt_t - v_rt_b)
    r_u = 0.155
    u_rt_l, u_rt_r = -0.71, 0.71

    th_r = np.linspace(-np.pi / 2, np.pi / 2, 40)
    th_l = np.linspace(np.pi / 2, 1.5 * np.pi, 40)
    rt_pts = []
    # bottom straight
    for u in np.linspace(u_rt_l, u_rt_r, 40):
        rt_pts.append((u, v_rt_b))
    # right semicircle
    for th in th_r:
        rt_pts.append((u_rt_r + r_u * np.cos(th), v_rt_c + r_v * np.sin(th)))
    # top straight
    for u in np.linspace(u_rt_r, u_rt_l, 40):
        rt_pts.append((u, v_rt_t))
    # left semicircle
    for th in th_l:
        rt_pts.append((u_rt_l + r_u * np.cos(th), v_rt_c + r_v * np.sin(th)))
    draw_wg_curve(rt_pts, lw_main=3.2, z=0.0032, zorder=9)

    # Bus waveguide coming smoothly from DFB laser diode down the left, coupling near racetrack left bend, exiting right bottom
    # Smooth cubic Bezier curve from DFB (-0.825, 0.91) to horizontal exit line (-0.70, 0.065)
    ts = np.linspace(0, 1, 50)
    p0 = np.array([-0.825, 0.91])
    p1 = np.array([-0.865, 0.62])
    p2 = np.array([-0.935, 0.075])
    p3 = np.array([-0.68, 0.065])
    bus_pts = []
    for t in ts:
        pt = ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * (t ** 2) * p2 + (t ** 3) * p3
        bus_pts.append((float(pt[0]), float(pt[1])))
    # long straight exiting chip on the right
    for u in np.linspace(-0.68, 1.00, 40):
        bus_pts.append((u, 0.065))
    draw_wg_curve(bus_pts, lw_main=2.8, z=0.0035, zorder=10)

    # Four silver air-bridge pads centered cleanly where the racetrack crosses the gold end strips
    for uc in (ug0 + 0.03, ug1 - 0.03):
        for vc in (v_rt_b, v_rt_t):
            poly3d([(uc - 0.032, vc - 0.036, 0.0072), (uc + 0.032, vc - 0.036, 0.0072),
                    (uc + 0.032, vc + 0.036, 0.0072), (uc - 0.032, vc + 0.036, 0.0072)],
                   "#C5C8CC", edgecolor="#777A7F", lw=0.55, zorder=12)

    # --- 5. Standing-Wave Microwave Field Profile (Red Arches & Arrows) ---
    u_fw = np.linspace(ug0 + 0.05, ug1 - 0.05, 80)
    env = np.sin(np.pi * (u_fw - u_fw[0]) / (u_fw[-1] - u_fw[0]))

    # Top ground strip: red arch curving upward (toward back)
    v_top_base = vg_top0 + 0.03
    v_top_env = v_top_base + 0.165 * env
    xs_t, ys_t = zip(*[proj(u, v, z_g + 0.002) for u, v in zip(u_fw, v_top_env)])
    ax.plot(xs_t, ys_t, color=C["field_red"], lw=1.6, zorder=13)
    for idx in np.linspace(5, len(u_fw) - 6, 15, dtype=int):
        u_i = u_fw[idx]
        x0, y0 = proj(u_i, v_top_base, z_g + 0.002)
        x1, y1 = proj(u_i, v_top_env[idx], z_g + 0.002)
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color=C["field_red"], lw=0.9, mutation_scale=6), zorder=13)

    # Bottom ground strip: red arch curving downward (toward front)
    v_bot_base = vg_bot1 - 0.03
    v_bot_env = v_bot_base - 0.14 * env
    xs_b, ys_b = zip(*[proj(u, v, z_g + 0.002) for u, v in zip(u_fw, v_bot_env)])
    ax.plot(xs_b, ys_b, color=C["field_red"], lw=1.6, zorder=13)
    for idx in np.linspace(5, len(u_fw) - 6, 15, dtype=int):
        u_i = u_fw[idx]
        x0, y0 = proj(u_i, v_bot_base, z_g + 0.002)
        x1, y1 = proj(u_i, v_bot_env[idx], z_g + 0.002)
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                    arrowprops=dict(arrowstyle="-|>", color=C["field_red"], lw=0.9, mutation_scale=6), zorder=13)

    # --- 6. Two Propagating Blue Optical Pulses on the Racetrack ---
    def draw_pulse(u_c, v_c, direction=-1):
        px, py = proj(u_c, v_c, 0.004)
        u_rel = np.linspace(-0.042, 0.042, 80)
        g_h = 0.072 * np.exp(-(u_rel / 0.0115) ** 2)
        xs = px + u_rel
        ys = py + g_h
        ax.fill_between(xs, py, ys, color=C["pulse_fill"], alpha=0.58, zorder=15)
        ax.plot(xs, ys, color=C["pulse_edge"], lw=1.35, zorder=16)
        # Propagation arrow beside peak
        y_arr = py + 0.025
        if direction < 0:
            ax.annotate("", xy=(px - 0.036, y_arr), xytext=(px - 0.012, y_arr),
                        arrowprops=dict(arrowstyle="-|>", color=C["pulse_edge"], lw=1.1, mutation_scale=7), zorder=17)
        else:
            ax.annotate("", xy=(px + 0.036, y_arr), xytext=(px + 0.012, y_arr),
                        arrowprops=dict(arrowstyle="-|>", color=C["pulse_edge"], lw=1.1, mutation_scale=7), zorder=17)

    draw_pulse(-0.34, v_rt_t, direction=-1)   # upper pulse moving left
    draw_pulse(0.28, v_rt_b, direction=+1)    # lower pulse moving right

    # --- 7. Left Input Laser Inset Spectrum & Right Output Comb Inset Spectrum ---
    # Left inset (single green CW line)
    ax_in = fig.add_axes([0.008, 0.212, 0.075, 0.068])
    ax_in.set_xlim(-1, 1)
    ax_in.set_ylim(0, 1.05)
    ax_in.axis("off")
    ax_in.annotate("", xy=(-0.85, 0.96), xytext=(-0.85, 0.0),
                   arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.85, mutation_scale=7))
    ax_in.annotate("", xy=(0.95, 0.0), xytext=(-0.85, 0.0),
                   arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.85, mutation_scale=7))
    ax_in.plot([0.05, 0.05], [0.02, 0.88], color=C["center_line"] if C["recolor"] else "#46C956", lw=1.7)
    ax_in.text(-0.96, 0.48, "功率", fontsize=7.6, ha="right", va="center", rotation=90)
    ax_in.text(0.05, -0.10, "频率", fontsize=7.6, ha="center", va="top")

    # Right inset (mini broadband rainbow comb cleanly outside chip right bevel)
    ax_out = fig.add_axes([0.870, 0.050, 0.122, 0.070])
    ax_out.set_xlim(-14, 15)
    ax_out.set_ylim(0, 1.05)
    ax_out.axis("off")
    ax_out.annotate("", xy=(-13.2, 0.98), xytext=(-13.2, 0.0),
                    arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.85, mutation_scale=7))
    ax_out.annotate("", xy=(14.4, 0.0), xytext=(-13.2, 0.0),
                    arrowprops=dict(arrowstyle="-|>", color="#1A1A1A", lw=0.85, mutation_scale=7))
    n_m = 12
    for k in range(-n_m, n_m + 1):
        t = (k + n_m) / (2.0 * n_m)
        col = C["comb_cmap"](t)
        h = 0.90 if k == 0 else 0.56 * (1.0 - abs(k) / (n_m + 0.6))
        if k == 0:
            col = C["center_line"] if C["recolor"] else "#50D26D"
        ax_out.add_patch(patches.Rectangle((k - 0.25, 0.01), 0.5, h, facecolor=col, edgecolor="none"))
    ax_out.text(-13.8, 0.48, "功率", fontsize=7.6, ha="right", va="center", rotation=90)
    ax_out.text(0.5, -0.10, "频率", fontsize=7.6, ha="center", va="top")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    C = _get_colors()

    # Exact aspect ratio of reference: 2168 x 1976 (ar = 1.097)
    fig = plt.figure(figsize=(10.97, 10.0), facecolor="#FFFFFF")

    a_left_x, a_right_x, a_bot_y = _draw_panel_a(fig, C)
    _draw_panel_b_and_c(fig, C, a_left_x, a_right_x, a_bot_y)
    _draw_panel_d(fig, C)

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", pad_inches=0.05)
    plt.close(fig)


if __name__ == "__main__":
    main()
