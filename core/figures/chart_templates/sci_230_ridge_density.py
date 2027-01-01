import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(hex_or_rgba, factor=0.45):
    rgb = np.array(matplotlib.colors.to_rgb(hex_or_rgba))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _lighten(hex_or_rgba, amount=0.35):
    rgb = np.array(matplotlib.colors.to_rgb(hex_or_rgba))
    return tuple(np.clip(rgb + (1.0 - rgb) * amount, 0.0, 1.0))


def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        col_a_fill = pal[0]
        col_a_edge = _darken(pal[0], 0.42)
        col_b_fill = pal[1]
        col_b_edge = _darken(pal[1], 0.55)
        wave_a_dev = _darken(pal[0], 0.72)
        wave_a_std = _lighten(pal[0], 0.28)
        wave_b_dev = pal[1]
        wave_b_std = pal[2] if len(pal) > 2 else _lighten(pal[1], 0.35)
        sensor_dot = pal[1]
        stripe_col = _lighten(pal[3], 0.85) if cmap_name == "" else _lighten(plt.get_cmap(cmap_name)(0.25), 0.78)
    else:
        col_a_fill = "#C076D2"
        col_a_edge = "#493160"
        col_b_fill = "#95C4E8"
        col_b_edge = "#4652AF"
        wave_a_dev = "#7D2C88"
        wave_a_std = "#BA47F0"
        wave_b_dev = "#2230E8"
        wave_b_std = "#22DEFF"
        sensor_dot = "#0E9EFF"
        stripe_col = "#ECECEE"

    if cmap_name and not has_palette:
        cm = plt.get_cmap(cmap_name)
        col_a_fill = cm(0.18)
        col_a_edge = _darken(cm(0.18), 0.45)
        col_b_fill = cm(0.75)
        col_b_edge = _darken(cm(0.75), 0.55)
        wave_a_dev = cm(0.15)
        wave_a_std = cm(0.35)
        wave_b_dev = cm(0.72)
        wave_b_std = cm(0.92)
        sensor_dot = cm(0.60)
        stripe_col = _lighten(cm(0.5), 0.82)

    return dict(
        col_a_fill=col_a_fill,
        col_a_edge=col_a_edge,
        col_b_fill=col_b_fill,
        col_b_edge=col_b_edge,
        wave_a_dev=wave_a_dev,
        wave_a_std=wave_a_std,
        wave_b_dev=wave_b_dev,
        wave_b_std=wave_b_std,
        sensor_dot=sensor_dot,
        stripe_col=stripe_col,
    )


def _draw_panel_a(fig, colors):
    # Left schematic: sequential visual pulse trial
    ax_task = fig.add_axes([0.008, 0.648, 0.270, 0.290])
    ax_task.set_xlim(0.0, 1.0)
    ax_task.set_ylim(0.0, 1.0)
    ax_task.axis("off")

    # 5 overlapping light-grey stimulus frames stacked diagonally with clean spacing
    frames = [
        (0.008, 0.425, "vertical", "50 ms"),
        (0.180, 0.335, "cross_thin", "350 ms"),
        (0.352, 0.245, "cross_bold", "200 ms"),
        (0.524, 0.155, "diagonal", "50 ms"),
        (0.696, 0.065, "cross_thin", "550 ms"),
    ]
    fw, fh = 0.238, 0.175
    for idx, (fx, fy, kind, dur) in enumerate(frames):
        z = idx * 2 + 1
        rect = Rectangle(
            (fx, fy),
            fw,
            fh,
            facecolor="#D4D4D6",
            edgecolor="#303034",
            linewidth=0.75,
            zorder=z,
        )
        ax_task.add_patch(rect)
        cx, cy = fx + fw / 2.0, fy + fh / 2.0

        if kind == "vertical":
            # Thin center crosshair + two flanking vertical black bars
            ax_task.plot([cx - 0.012, cx + 0.012], [cy, cy], color="#222226", lw=0.75, zorder=z + 1)
            ax_task.plot([cx, cx], [cy - 0.012, cy + 0.012], color="#222226", lw=0.75, zorder=z + 1)
            ax_task.add_patch(Rectangle((cx - 0.092, cy - 0.054), 0.035, 0.108, facecolor="#0B0B0D", zorder=z + 1))
            ax_task.add_patch(Rectangle((cx + 0.057, cy - 0.054), 0.035, 0.108, facecolor="#0B0B0D", zorder=z + 1))
        elif kind == "cross_thin":
            ax_task.plot([cx - 0.011, cx + 0.011], [cy, cy], color="#2A2A2E", lw=0.7, zorder=z + 1)
            ax_task.plot([cx, cx], [cy - 0.011, cy + 0.011], color="#2A2A2E", lw=0.7, zorder=z + 1)
        elif kind == "cross_bold":
            ax_task.plot([cx - 0.017, cx + 0.017], [cy, cy], color="#111114", lw=2.3, zorder=z + 1)
            ax_task.plot([cx, cx], [cy - 0.017, cy + 0.017], color="#111114", lw=2.3, zorder=z + 1)
        elif kind == "diagonal":
            ax_task.plot([cx - 0.011, cx + 0.011], [cy, cy], color="#222226", lw=0.75, zorder=z + 1)
            ax_task.plot([cx, cx], [cy - 0.011, cy + 0.011], color="#222226", lw=0.75, zorder=z + 1)
            # Symmetric inward-tilted bars
            ang = np.deg2rad(42)
            for side in (-1, 1):
                bcx = cx + side * 0.066
                bcy = cy + 0.008
                half_l, half_w = 0.056, 0.0165
                s_ang = -ang if side == -1 else ang
                u = np.array([np.cos(s_ang), np.sin(s_ang)])
                v = np.array([-np.sin(s_ang), np.cos(s_ang)])
                pts = [
                    [bcx, bcy] + half_l * u + half_w * v,
                    [bcx, bcy] + half_l * u - half_w * v,
                    [bcx, bcy] - half_l * u - half_w * v,
                    [bcx, bcy] - half_l * u + half_w * v,
                ]
                ax_task.add_patch(Polygon(pts, closed=True, facecolor="#0B0B0D", edgecolor="none", zorder=z + 1))

        # Duration label positioned cleanly above each card's exposed upper edge
        if idx == 0:
            tx, ty = fx + fw * 0.72, fy + fh + 0.022
        elif idx == 1:
            tx, ty = fx + fw * 0.68, fy + fh + 0.022
        elif idx == 2:
            tx, ty = fx + fw * 0.66, fy + fh + 0.022
        elif idx == 3:
            tx, ty = fx + fw * 0.60, fy + fh + 0.022
        else:
            tx, ty = fx + fw * 0.66, fy + fh + 0.022
        ax_task.text(tx, ty, dur, fontsize=9.2, ha="center", va="bottom", color="#111114", zorder=20)

    # First bracket lifted well above card labels
    ax_task.plot([0.075, 0.092, 0.592, 0.575], [0.815, 0.842, 0.582, 0.555], color="#111114", lw=1.05, zorder=15)
    # Break marks between the two brackets
    ax_task.plot([0.598, 0.630], [0.556, 0.584], color="#111114", lw=1.05, zorder=15)
    ax_task.plot([0.620, 0.652], [0.544, 0.572], color="#111114", lw=1.05, zorder=15)
    # Second bracket spanning cards 4 and 5, clear of all labels
    ax_task.plot([0.648, 0.665, 0.945, 0.928], [0.478, 0.505, 0.365, 0.338], color="#111114", lw=1.05, zorder=15)

    ax_task.text(0.455, 0.778, "单周期 = 600 ms", fontsize=9.4, ha="center", va="center", color="#111114")
    ax_task.text(0.815, 0.532, "单周期 = 600 ms", fontsize=8.1, ha="center", va="center", color="#111114")

    # Right schematic: circular sensor array (desensitized generic grid)
    ax_arr = fig.add_axes([0.262, 0.728, 0.190, 0.208])
    ax_arr.set_xlim(-1.28, 1.28)
    ax_arr.set_ylim(-1.12, 1.26)
    ax_arr.set_aspect("equal")
    ax_arr.axis("off")

    # Main outer ring
    ring = Circle((0, 0), 0.95, facecolor="#FFFFFF", edgecolor="#18181B", linewidth=1.05, zorder=1)
    ax_arr.add_patch(ring)
    # Subtle top orientation notch
    ax_arr.plot([-0.10, 0.0, 0.10], [0.94, 1.15, 0.94], color="#18181B", lw=1.05, zorder=0)
    # Side reference arcs (abstract sensor mounts)
    theta_r = np.linspace(-0.42 * np.pi, 0.42 * np.pi, 50)
    ax_arr.plot(0.95 + 0.11 * np.cos(theta_r), 0.19 * np.sin(theta_r), color="#18181B", lw=1.0, zorder=0)
    ax_arr.plot(-0.95 - 0.11 * np.cos(theta_r), 0.19 * np.sin(theta_r), color="#18181B", lw=1.0, zorder=0)

    # Carefully spaced sensor grid (53 nodes with generous clearances so zero label overlaps)
    rows = [
        (0.88, [-0.28, 0.28], ["A1", "A2"]),
        (0.68, [-0.46, -0.18, 0.18, 0.46], ["B1", "B2", "B3", "B4"]),
        (0.45, [-0.75, -0.46, -0.22, 0.0, 0.22, 0.46, 0.75], ["C1", "C2", "C3", "C4", "C5", "C6", "C7"]),
        (0.22, [-0.88, -0.60, -0.34, -0.11, 0.11, 0.34, 0.60, 0.88], ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8"]),
        (0.00, [-0.94, -0.66, -0.38, -0.14, 0.14, 0.38, 0.66, 0.94], ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"]),
        (-0.22, [-0.88, -0.60, -0.34, -0.11, 0.11, 0.34, 0.60, 0.88], ["F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"]),
        (-0.45, [-0.75, -0.46, -0.22, 0.0, 0.22, 0.46, 0.75], ["G1", "G2", "G3", "G4", "G5", "G6", "G7"]),
        (-0.68, [-0.52, -0.24, 0.0, 0.24, 0.52], ["H1", "H2", "H3", "H4", "H5"]),
        (-0.88, [-0.26, 0.0, 0.26], ["J1", "J2", "J3"]),
    ]
    xs, ys, labels = [], [], []
    for y, xlist, lbls in rows:
        for x, lbl in zip(xlist, lbls):
            xs.append(x)
            ys.append(y)
            labels.append(lbl)

    ax_arr.scatter(xs, ys, s=16, color=colors["sensor_dot"], edgecolors="none", zorder=4)
    # Minimal sparse side/mid labels for crisp legibility & zero overlap
    sparse_show = {
        "A1", "A2", "B2", "B3",
        "C1", "C4", "C7",
        "D1", "D3", "D6", "D8",
        "E1", "E4", "E5", "E8",
        "F1", "F3", "F6", "F8",
        "G1", "G4", "G7",
        "H1", "H3", "H5",
        "J2",
    }
    for x, y, lbl in zip(xs, ys, labels):
        if lbl in sparse_show:
            dy = -0.075 if y >= -0.7 else 0.068
            ax_arr.text(x, y + dy, lbl, fontsize=4.3, ha="center", va="center", color="#222226", zorder=5)


def _smooth_curve(t_ctrl, y_ctrl, t_eval):
    f = PchipInterpolator(t_ctrl, y_ctrl)
    return f(t_eval)


def _draw_panel_b(fig, colors):
    ax = fig.add_axes([0.505, 0.692, 0.478, 0.222])

    t = np.linspace(-50, 450, 500)

    # Control points carefully matching reference waveform shapes (note: inverted y-axis!)
    t_a_dev = np.array([-50, -30, -10, 8, 22, 42, 65, 82, 95, 112, 128, 142, 158, 172, 192, 215, 232, 258, 282, 310, 336, 360, 385, 412, 435, 450])
    y_a_dev = np.array([0.03, -0.07, 0.14, 0.22, -0.02, 0.37, -0.09, 0.20, -0.68, -1.52, -1.30, -1.06, -0.45, 0.08, 0.56, 1.04, 1.18, 0.99, 1.24, 1.18, 1.33, 1.02, 0.66, 0.72, 0.55, 0.47])

    t_b_dev = np.array([-50, -30, -10, 12, 32, 52, 72, 92, 110, 128, 148, 165, 185, 208, 232, 258, 282, 304, 328, 355, 380, 405, 430, 450])
    y_b_dev = np.array([0.02, -0.16, 0.15, 0.12, 0.25, -0.05, 0.02, 0.09, -0.16, 0.06, 0.36, 0.53, 0.63, 1.01, 1.16, 1.33, 1.15, 1.32, 1.12, 0.90, 0.74, 0.89, 0.92, 0.62])

    t_a_std = np.array([-50, -25, 0, 25, 50, 75, 92, 112, 132, 152, 175, 198, 222, 248, 275, 302, 330, 360, 392, 422, 450])
    y_a_std = np.array([0.09, 0.04, 0.10, -0.06, 0.14, 0.06, -0.24, -1.16, -0.84, -0.44, 0.18, 0.72, 0.96, 1.06, 0.90, 0.84, 0.64, 0.49, 0.48, 0.42, 0.39])

    t_b_std = np.array([-50, -25, 0, 25, 50, 75, 92, 112, 135, 160, 185, 208, 232, 258, 285, 315, 345, 375, 405, 432, 450])
    y_b_std = np.array([0.05, -0.04, 0.03, -0.09, -0.13, -0.05, -0.06, -0.26, -0.13, 0.22, 0.68, 1.21, 1.02, 0.95, 0.82, 0.90, 0.74, 0.56, 0.68, 0.56, 0.48])

    w_a_dev = _smooth_curve(t_a_dev, y_a_dev, t)
    w_b_dev = _smooth_curve(t_b_dev, y_b_dev, t)
    w_a_std = _smooth_curve(t_a_std, y_a_std, t)
    w_b_std = _smooth_curve(t_b_std, y_b_std, t)

    ax.plot(t, w_a_dev, color=colors["wave_a_dev"], lw=1.15, ls="-", label="状态 A 异常", zorder=5)
    ax.plot(t, w_b_dev, color=colors["wave_b_dev"], lw=1.15, ls="-", label="状态 B 异常", zorder=4)
    ax.plot(t, w_a_std, color=colors["wave_a_std"], lw=1.15, ls=(0, (5, 3)), label="状态 A 基准", zorder=3)
    ax.plot(t, w_b_std, color=colors["wave_b_std"], lw=1.15, ls=(0, (5, 3)), label="状态 B 基准", zorder=2)

    ax.set_xlim(-50, 450)
    ax.set_ylim(1.36, -1.56)  # Inverted axis (negative up)
    ax.set_xticks(np.arange(-50, 451, 50))
    ax.set_yticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0])
    ax.set_yticklabels(["−1.5", "−1.0", "−0.5", "0", "0.5", "1.0"])
    ax.tick_params(axis="both", labelsize=9.2, direction="out", length=3.0, color="#66666A", pad=3)

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#606066")
        spine.set_linewidth(0.75)

    ax.set_ylabel("幅值 (μV)", fontsize=10.2, labelpad=6, color="#141418")
    ax.set_xlabel("时间 (ms)", fontsize=10.2, labelpad=6, color="#141418")

    leg = ax.legend(
        loc="upper right",
        bbox_to_anchor=(0.995, 0.99),
        frameon=False,
        fontsize=9.3,
        handlelength=1.45,
        handletextpad=0.65,
        labelspacing=0.38,
    )
    for txt in leg.get_texts():
        txt.set_color("#141418")


def _make_kde_curve(rng, x_grid, comps, bw_scale=1.0):
    """Build smooth realistic KDE curve from weighted Gaussian mixture samples."""
    samples = []
    total_n = 1400
    for mu, sd, w in comps:
        n = max(12, int(round(total_n * w)))
        samples.append(rng.normal(mu, sd, size=n))
    data = np.concatenate(samples)
    data = np.clip(data, -2.1, 3.1)
    kde = gaussian_kde(data, bw_method="scott")
    kde.set_bandwidth(kde.factor * bw_scale)
    y = kde(x_grid)
    # Taper softly outside observed range so curve touches baseline cleanly at ends
    lo = np.min(data) - 0.15
    hi = np.max(data) + 0.15
    mask = np.clip((x_grid - lo) / 0.18, 0, 1) * np.clip((hi - x_grid) / 0.18, 0, 1)
    return y * mask


def _draw_panel_c(fig, colors):
    rng = np.random.default_rng(20260401)
    latencies = [90, 100, 110, 120, 130, 140, 150, 160, 170, 180]
    x_grid = np.linspace(-2.05, 3.05, 260)

    # Carefully tuned Gaussian mixtures reproducing each facet's exact height, shoulders, and bimodality
    spec_a = {
        90:  [(0.02, 0.36, 0.80), (-0.70, 0.30, 0.14), (0.65, 0.25, 0.06)],
        100: [(-0.02, 0.27, 0.72), (-0.65, 0.22, 0.12), (-1.45, 0.22, 0.10), (0.65, 0.22, 0.06)],
        110: [(-0.06, 0.38, 0.82), (-0.82, 0.26, 0.12), (-1.52, 0.20, 0.06)],
        120: [(-0.02, 0.29, 0.78), (-0.72, 0.28, 0.14), (-1.80, 0.15, 0.04), (0.70, 0.22, 0.04)],
        130: [(-0.02, 0.32, 0.65), (-0.72, 0.24, 0.26), (-1.85, 0.16, 0.04), (0.72, 0.22, 0.05)],
        140: [(-0.08, 0.21, 0.68), (-0.78, 0.22, 0.26), (0.65, 0.20, 0.06)],
        150: [(-0.18, 0.17, 0.56), (-0.86, 0.22, 0.26), (0.28, 0.26, 0.14), (0.92, 0.18, 0.04)],
        160: [(-0.12, 0.32, 0.72), (-0.82, 0.26, 0.20), (0.55, 0.26, 0.08)],
        170: [(-0.06, 0.32, 0.68), (-0.82, 0.24, 0.22), (0.62, 0.28, 0.07), (2.45, 0.18, 0.03)],
        180: [(0.02, 0.26, 0.68), (-0.76, 0.24, 0.24), (1.70, 0.20, 0.05), (0.55, 0.20, 0.03)],
    }

    spec_b = {
        90:  [(0.12, 0.62, 0.84), (-0.82, 0.34, 0.10), (2.10, 0.35, 0.06)],
        100: [(0.14, 0.36, 0.64), (1.28, 0.32, 0.20), (-0.62, 0.30, 0.12), (2.25, 0.24, 0.04)],
        110: [(0.18, 0.35, 0.64), (1.42, 0.28, 0.18), (-0.78, 0.32, 0.16), (-1.60, 0.20, 0.02)],
        120: [(0.22, 0.42, 0.62), (-0.90, 0.30, 0.26), (1.35, 0.34, 0.12)],
        130: [(-0.72, 0.32, 0.44), (0.42, 0.36, 0.42), (1.42, 0.28, 0.10), (-1.52, 0.20, 0.04)],
        140: [(-0.55, 0.42, 0.48), (0.28, 0.36, 0.36), (1.45, 0.34, 0.11), (2.40, 0.25, 0.05)],
        150: [(-0.82, 0.34, 0.42), (0.28, 0.36, 0.42), (1.12, 0.26, 0.08), (2.35, 0.30, 0.08)],
        160: [(-0.26, 0.48, 0.68), (0.58, 0.32, 0.22), (-1.20, 0.28, 0.06), (2.65, 0.22, 0.04)],
        170: [(-0.72, 0.38, 0.46), (0.26, 0.38, 0.42), (0.98, 0.28, 0.07), (2.68, 0.22, 0.05)],
        180: [(-0.58, 0.40, 0.48), (0.42, 0.36, 0.36), (1.58, 0.30, 0.12), (2.60, 0.20, 0.04)],
    }

    # Exact target peak heights to guarantee visual parity with reference
    peak_a = {90: 0.87, 100: 1.00, 110: 0.81, 120: 0.96, 130: 0.76, 140: 1.22, 150: 1.31, 160: 0.81, 170: 0.81, 180: 1.01}
    peak_b = {90: 0.49, 100: 0.67, 110: 0.71, 120: 0.58, 130: 0.48, 140: 0.41, 150: 0.43, 160: 0.45, 170: 0.37, 180: 0.39}

    left0 = 0.088
    width = 0.144
    xgap = 0.0155
    height = 0.224
    row_ys = [0.322, 0.058]

    for idx, lat in enumerate(latencies):
        row = idx // 5
        col = idx % 5
        ax = fig.add_axes([left0 + col * (width + xgap), row_ys[row], width, height])

        # Vertical stripe bands centered at integer ticks -2, -1, 0, 1, 2, 3
        for xv in (-2, -1, 0, 1, 2, 3):
            ax.axvspan(xv - 0.11, xv + 0.11, color=colors["stripe_col"], linewidth=0, zorder=0)

        ya = _make_kde_curve(rng, x_grid, spec_a[lat], bw_scale=0.78)
        yb = _make_kde_curve(rng, x_grid, spec_b[lat], bw_scale=0.88)
        if np.max(ya) > 0:
            ya = ya * (peak_a[lat] / np.max(ya))
        if np.max(yb) > 0:
            yb = yb * (peak_b[lat] / np.max(yb))

        # Layer A (purple, dark stroke) behind, B (blue, semi-transparent fill + thick stroke) in front
        ax.fill_between(x_grid, 0, ya, color=colors["col_a_fill"], alpha=0.86, linewidth=0, zorder=2)
        ax.plot(x_grid, ya, color=colors["col_a_edge"], lw=4.1, solid_capstyle="round", solid_joinstyle="round", zorder=3)

        ax.fill_between(x_grid, 0, yb, color=colors["col_b_fill"], alpha=0.56, linewidth=0, zorder=4)
        ax.plot(x_grid, yb, color=colors["col_b_edge"], lw=4.1, solid_capstyle="round", solid_joinstyle="round", zorder=5)

        ax.set_xlim(-2.15, 3.15)
        ax.set_ylim(-0.02, 1.38)
        ax.set_title(f"{lat}", fontsize=10.2, pad=5, color="#141418")

        for spine in ax.spines.values():
            spine.set_visible(False)

        ax.tick_params(length=0, color="#141418")
        if col == 0:
            ax.set_yticks([0.0, 0.5, 1.0])
            ax.set_yticklabels(["0", "0.5", "1.0"], fontsize=9.6, color="#141418")
        else:
            ax.set_yticks([])

        if row == 1:
            ax.set_xticks([-2, -1, 0, 1, 2, 3])
            ax.set_xticklabels(["−2", "−1", "0", "1", "2", "3"], fontsize=9.6, color="#141418")
        else:
            ax.set_xticks([])

    # Shared panel C axis labels
    mid_x = left0 + 2.5 * width + 2.0 * xgap
    fig.text(mid_x, 0.592, "延迟窗口 (ms)", fontsize=11.0, ha="center", va="center", color="#141418")
    fig.text(0.036, 0.305, "概率密度", fontsize=11.0, ha="center", va="center", rotation=90, color="#141418")
    fig.text(mid_x, 0.014, "异常 − 基准幅值 (μV)", fontsize=10.8, ha="center", va="center", color="#141418")

    # Right legend for panel C
    ax_leg = fig.add_axes([0.875, 0.238, 0.112, 0.115])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")
    ax_leg.text(0.02, 0.80, "状态分组", fontsize=10.8, ha="left", va="center", color="#141418")
    ax_leg.add_patch(
        Rectangle((0.03, 0.44), 0.16, 0.20, facecolor=colors["col_a_fill"], edgecolor=colors["col_a_edge"], linewidth=0.9)
    )
    ax_leg.text(0.27, 0.54, "状态 A", fontsize=10.4, ha="left", va="center", color="#141418")
    ax_leg.add_patch(
        Rectangle((0.03, 0.14), 0.16, 0.20, facecolor=colors["col_b_fill"], edgecolor=colors["col_b_edge"], linewidth=0.9)
    )
    ax_leg.text(0.27, 0.24, "状态 B", fontsize=10.4, ha="left", va="center", color="#141418")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    fig = plt.figure(figsize=(10.45, 10.0), facecolor="#FFFFFF")

    # Panel letters & titles (exact Nature Mental Health layout)
    fig.text(0.008, 0.968, "a", fontsize=15.0, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.031, 0.968, "时序脉冲响应任务流程", fontsize=12.4, ha="left", va="center", color="#111114")

    fig.text(0.450, 0.968, "b", fontsize=15.0, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.478, 0.968, "罕见异常与基准响应对比：状态 B（蓝）与状态 A（紫）", fontsize=12.0, ha="left", va="center", color="#111114")

    fig.text(0.008, 0.625, "c", fontsize=15.0, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.031, 0.625, "不同延迟窗口下状态 B（蓝）与状态 A（紫）的差值分布", fontsize=12.2, ha="left", va="center", color="#111114")

    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)
    _draw_panel_c(fig, colors)

    # Invisible corner anchors to guarantee exact aspect ratio matching reference (1.045)
    fig.text(0.002, 0.002, " ", fontsize=1)
    fig.text(0.998, 0.992, " ", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
