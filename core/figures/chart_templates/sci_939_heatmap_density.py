# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
from matplotlib.patches import FancyArrowPatch, Polygon, Rectangle
import numpy as np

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


def _blend_hex(hex_a: str, hex_b: str, t: float) -> str:
    ra, ga, ba = mcolors.to_rgb(hex_a)
    rb, gb, bb = mcolors.to_rgb(hex_b)
    r = ra * (1.0 - t) + rb * t
    g = ga * (1.0 - t) + gb * t
    b = ba * (1.0 - t) + bb * t
    return mcolors.to_hex((r, g, b))


def _resolve_colors() -> dict:
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_r = mcolors.to_hex(cmap(0.22))
        c_r_line = mcolors.to_hex(cmap(0.28))
        c_s = mcolors.to_hex(cmap(0.78))
        c_s_line = mcolors.to_hex(cmap(0.72))
        chamber_bg = _blend_hex("#FFFFFF", mcolors.to_hex(cmap(0.50)), 0.22)
        end_right = _blend_hex("#FFFFFF", mcolors.to_hex(cmap(0.88)), 0.28)
        end_mid = _blend_hex("#E0E2E6", mcolors.to_hex(cmap(0.60)), 0.25)
        end_left = _blend_hex("#FFFFFF", c_s, 0.35)
        traj_color = _blend_hex("#222222", mcolors.to_hex(cmap(0.38)), 0.35)
        mean_color = _blend_hex("#111111", mcolors.to_hex(cmap(0.12)), 0.25)
        port_tint = mcolors.to_hex(cmap(0.50))
        return {
            "c_r": c_r,
            "c_r_line": c_r_line,
            "c_r_dark": _blend_hex(c_r, "#18222B", 0.38),
            "c_s": c_s,
            "c_s_line": c_s_line,
            "c_s_dark": _blend_hex(c_s, "#2B1818", 0.38),
            "chamber_bg": chamber_bg,
            "chamber_edge": "#3C3334",
            "traj_color": traj_color,
            "end_top": end_right,
            "end_right": end_right,
            "end_mid": end_mid,
            "end_left": end_left,
            "mean_color": mean_color,
            "port_edge": "#6F6E70",
            "port_mid": _blend_hex("#FFFFFF", port_tint, 0.14),
            "port_dark": _blend_hex("#8E8D90", port_tint, 0.30),
        }

    if has_discrete:
        pal = get_palette("auto")
        c_r = mcolors.to_hex(pal[0])
        c_s = mcolors.to_hex(pal[1 % len(pal)])
        c_accent = mcolors.to_hex(pal[2 % len(pal)])
        chamber_bg = _blend_hex("#F0F1F3", c_accent, 0.20)
        end_right = _blend_hex("#FFFFFF", c_s, 0.24)
        end_mid = _blend_hex("#DCDFE3", c_accent, 0.24)
        end_left = _blend_hex("#FFFFFF", c_s, 0.42)
        traj_color = _blend_hex("#222222", c_r, 0.32)
        return {
            "c_r": c_r,
            "c_r_line": _blend_hex(c_r, "#FFFFFF", 0.08),
            "c_r_dark": _blend_hex(c_r, "#162028", 0.36),
            "c_s": c_s,
            "c_s_line": _blend_hex(c_s, "#FFFFFF", 0.06),
            "c_s_dark": _blend_hex(c_s, "#261818", 0.36),
            "chamber_bg": chamber_bg,
            "chamber_edge": "#3C3334",
            "traj_color": traj_color,
            "end_top": end_right,
            "end_right": end_right,
            "end_mid": end_mid,
            "end_left": end_left,
            "mean_color": "#161616",
            "port_edge": "#757376",
            "port_mid": _blend_hex("#F7F7F8", c_accent, 0.12),
            "port_dark": _blend_hex("#969497", c_accent, 0.28),
        }

    # Exact original source colors
    return {
        "c_r": "#4E97BF",
        "c_r_line": "#5AA4CC",
        "c_r_dark": "#1D5E82",
        "c_s": "#A85950",
        "c_s_line": "#BD5F54",
        "c_s_dark": "#23495D",
        "chamber_bg": "#E5E6E8",
        "chamber_edge": "#3C3334",
        "traj_color": "#262626",
        "end_top": "#F1F2F4",
        "end_right": "#F0F1F3",
        "end_mid": "#CFD2D5",
        "end_left": "#E8D2CE",
        "mean_color": "#141414",
        "port_edge": "#7A7779",
        "port_mid": "#F5F5F6",
        "port_dark": "#9E9B9D",
    }


def _draw_gradient_port(ax, x0: float, y0: float, w: float, h: float, col: dict) -> None:
    """Draw a recessed metallic-gradient sensor port outside a chamber wall."""
    n_rows = 48
    t = np.linspace(0.0, 1.0, n_rows)
    # Bright horizontal band near center, darker top & bottom
    shade = np.exp(-((t - 0.5) / 0.30) ** 2)
    rgb_mid = np.array(mcolors.to_rgb(col["port_mid"]))
    rgb_dark = np.array(mcolors.to_rgb(col["port_dark"]))
    grad = rgb_dark[None, :] * (1.0 - shade[:, None]) + rgb_mid[None, :] * shade[:, None]
    grad = grad[:, None, :]
    ax.imshow(
        grad,
        extent=[x0, x0 + w, y0, y0 + h],
        origin="lower",
        aspect="auto",
        zorder=2,
        interpolation="bilinear",
    )
    rect = Rectangle(
        (x0, y0), w, h,
        facecolor="none", edgecolor=col["port_edge"], linewidth=0.95, zorder=3
    )
    ax.add_patch(rect)


def _generate_trajectories_r(rng: np.random.Generator, n: int = 310):
    # Onset dots densely packed across left half (x ~ 0.07..0.56)
    x0 = rng.beta(2.1, 2.3, size=n) * 0.50 + 0.062
    # Occasional strays right of main cloud
    stray_idx = rng.choice(n, size=7, replace=False)
    x0[stray_idx] = rng.uniform(0.55, 0.64, size=7)

    # Vertical profile wide and richly filled
    y_spread = 0.22 + 0.05 * np.sin(np.pi * np.clip((x0 - 0.05) / 0.53, 0.0, 1.0))
    y0 = 0.50 + rng.normal(0.0, 1.0, size=n) * y_spread
    y0 = np.clip(y0, 0.08, 0.92)
    left_mask = x0 < 0.13
    y0[left_mask] = 0.50 + (y0[left_mask] - 0.50) * 0.72

    # End dots tightly funneled right at the right port
    x1 = np.clip(rng.normal(0.973, 0.0085, size=n), 0.946, 0.990)
    y1 = np.clip(rng.normal(0.502, 0.025, size=n), 0.435, 0.575)
    # Match a few stray end dots visible in source image
    x1[0], y1[0] = 0.768, 0.780
    x1[1], y1[1] = 0.812, 0.628
    x1[2], y1[2] = 0.962, 0.215
    x1[3], y1[3] = 0.955, 0.548

    # Build wide horizontal corridor that funnels sharply near the right port
    n_steps = 30
    u = np.linspace(0.0, 1.0, n_steps)
    segments = []
    for i in range(n):
        ux = u + rng.normal(0.0, 0.008, size=n_steps) * np.sin(np.pi * u)
        ux = np.clip(ux, 0.0, 1.0)
        xs = x0[i] + (x1[i] - x0[i]) * (ux ** 0.90)
        if i < 3:
            ys = y0[i] + (y1[i] - y0[i]) * ux
        else:
            # Stay in a broad band (~0.32..0.68) across mid-chamber, then pinch near x->0.95
            band_y = 0.50 + (y0[i] - 0.50) * 0.42
            mid_y = band_y + rng.normal(0.0, 0.035) * np.sin(np.pi * ux)
            blend_start = np.clip((ux - 0.0) / 0.22, 0.0, 1.0) ** 1.2
            blend_end = np.clip((xs - 0.78) / 0.19, 0.0, 1.0) ** 1.8
            ys = y0[i] * (1.0 - blend_start) + mid_y * blend_start
            ys = ys * (1.0 - blend_end) + y1[i] * blend_end
        wobble = np.cumsum(rng.normal(0.0, 0.014, size=n_steps))
        wobble -= wobble[0] + (wobble[-1] - wobble[0]) * u
        ys = np.clip(ys + wobble * np.sin(np.pi * u) * 0.95, 0.04, 0.96)
        xs[0], ys[0] = x0[i], y0[i]
        xs[-1], ys[-1] = x1[i], y1[i]
        segments.append(np.column_stack([xs, ys]))

    # Add extra dense background corridor traces
    for _ in range(90):
        sx = rng.uniform(0.08, 0.52)
        sy = rng.uniform(0.28, 0.72)
        ex = rng.uniform(0.86, 0.98)
        ey = rng.normal(0.50, 0.055)
        xs = sx + (ex - sx) * u
        ys = sy * (1.0 - u ** 3.2) + ey * (u ** 3.2) + rng.normal(0.0, 0.018, size=n_steps) * np.sin(np.pi * u)
        segments.append(np.column_stack([np.clip(xs, 0.02, 0.99), np.clip(ys, 0.08, 0.92)]))

    # Delicate wandering traces in the edges
    for _ in range(36):
        sx = rng.uniform(0.05, 0.45)
        sy = rng.uniform(0.10, 0.90)
        dx = np.cumsum(rng.normal(0.006, 0.022, size=22))
        dy = np.cumsum(rng.normal(0.0, 0.036, size=22))
        xs = np.clip(sx + dx, 0.02, 0.96)
        ys = np.clip(sy + dy, 0.04, 0.96)
        segments.append(np.column_stack([xs, ys]))

    return x0, y0, x1, y1, segments


def _generate_trajectories_s(rng: np.random.Generator, n: int = 325):
    # Onset dots densely packed across left half (x ~ 0.07..0.54)
    x0 = rng.beta(2.1, 2.2, size=n) * 0.47 + 0.068
    y0 = 0.50 + rng.normal(0.0, 0.22, size=n)
    y0 = np.clip(y0, 0.09, 0.91)
    left_mask = x0 < 0.13
    y0[left_mask] = 0.50 + (y0[left_mask] - 0.50) * 0.78

    # End dots: broad right cluster (~67%) + corridor transition dots (~33%)
    n_right = int(n * 0.67)
    n_mid = n - n_right
    x1_right = np.clip(rng.normal(0.885, 0.050, size=n_right), 0.74, 0.980)
    y1_right = np.clip(rng.normal(0.50, 0.175, size=n_right), 0.14, 0.86)
    x1_mid = rng.uniform(0.530, 0.79, size=n_mid)
    y1_mid = np.clip(rng.normal(0.50, 0.185, size=n_mid), 0.15, 0.86)
    x1 = np.concatenate([x1_right, x1_mid])
    y1 = np.concatenate([y1_right, y1_mid])
    perm = rng.permutation(n)
    x1, y1 = x1[perm], y1[perm]

    n_steps = 28
    u = np.linspace(0.0, 1.0, n_steps)
    segments = []
    for i in range(n):
        xs = x0[i] + (x1[i] - x0[i]) * u
        base_y = y0[i] + (y1[i] - y0[i]) * u
        pinch = 0.24 * np.sin(np.pi * u)
        ys = base_y * (1.0 - pinch) + 0.50 * pinch
        wobble = np.cumsum(rng.normal(0.0, 0.017, size=n_steps))
        wobble -= wobble[0] + (wobble[-1] - wobble[0]) * u
        ys = np.clip(ys + wobble * np.sin(np.pi * u) * 0.95, 0.04, 0.96)
        xs[0], ys[0] = x0[i], y0[i]
        xs[-1], ys[-1] = x1[i], y1[i]
        segments.append(np.column_stack([xs, ys]))

    # Extra corridor density
    for _ in range(80):
        sx = rng.uniform(0.10, 0.50)
        sy = rng.uniform(0.24, 0.76)
        ex = rng.uniform(0.68, 0.94)
        ey = rng.uniform(0.26, 0.74)
        xs = sx + (ex - sx) * u
        ys = sy + (ey - sy) * u + rng.normal(0.0, 0.022, size=n_steps) * np.sin(np.pi * u)
        segments.append(np.column_stack([np.clip(xs, 0.02, 0.98), np.clip(ys, 0.06, 0.94)]))

    for _ in range(36):
        sx = rng.uniform(0.04, 0.80)
        sy = rng.uniform(0.12, 0.88)
        dx = np.cumsum(rng.normal(0.004, 0.022, size=20))
        dy = np.cumsum(rng.normal(0.0, 0.040, size=20))
        xs = np.clip(sx + dx, 0.015, 0.96)
        ys = np.clip(sy + dy, 0.05, 0.95)
        segments.append(np.column_stack([xs, ys]))

    return x0, y0, x1, y1, segments


def _generate_latency_curves(rng: np.random.Generator):
    t = np.array([
        0.00, 0.13, 0.25, 0.38, 0.50, 0.625, 0.75, 0.875,
        1.00, 1.125, 1.25, 1.375, 1.50, 1.625, 1.75, 1.875, 2.00
    ])
    # Condition R: 12 individual traces peaking sharply near 0.625-0.75 s
    curves_r = np.array([
        [0, 0, 0, 0.015, 0.140, 0.405, 0.240, 0.075, 0.030, 0.015, 0.010, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0.000, 0.075, 0.340, 0.295, 0.105, 0.040, 0.015, 0.005, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0.000, 0.025, 0.305, 0.385, 0.065, 0.025, 0.005, 0.010, 0.020, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0.000, 0.060, 0.275, 0.220, 0.105, 0.020, 0.005, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0.000, 0.035, 0.225, 0.275, 0.115, 0.065, 0.010, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0.000, 0.105, 0.365, 0.125, 0.060, 0.015, 0.005, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0.000, 0.000, 0.185, 0.295, 0.090, 0.030, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0.000, 0.045, 0.260, 0.195, 0.080, 0.135, 0.175, 0.030, 0.005, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0.000, 0.000, 0.155, 0.235, 0.155, 0.085, 0.025, 0.010, 0.000, 0.020, 0.010, 0.000, 0.000, 0.000],
        [0, 0, 0, 0.000, 0.080, 0.290, 0.155, 0.045, 0.005, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0.000, 0.055, 0.245, 0.205, 0.030, 0.015, 0.010, 0.015, 0.000, 0.010, 0.055, 0.000, 0.000, 0.025],
        [0, 0, 0, 0.000, 0.035, 0.210, 0.105, 0.055, 0.065, 0.025, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
    ], dtype=float)

    # Condition S: mostly near 0 with sparse small spikes around 0.9-1.9 s
    curves_s = np.array([
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.000, 0.000, 0.000, 0.160, 0.075, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0, 0, 0.022, 0.005, 0.000, 0.000, 0.000, 0.000, 0.000, 0.010, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.000, 0.068, 0.012, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.018, 0.000, 0.000, 0.000, 0.000, 0.045, 0.015, 0.000, 0.000, 0.000],
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.025, 0.010, 0.000, 0.040],
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.000, 0.020, 0.000, 0.000, 0.000, 0.000, 0.000, 0.032, 0.000, 0.000],
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.045, 0.000, 0.000, 0.000],
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.038, 0.018],
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.015, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
        [0, 0, 0, 0, 0, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000],
    ], dtype=float)

    # Tiny deterministic polish for organic variation without changing peaks
    _ = rng
    return t, curves_r, curves_s


def _draw_split_hexagon(ax, cx: float, cy: float, rx: float, ry: float, left_col: str, right_col: str) -> None:
    """Draw a vertically split hexagon legend icon matching the original style."""
    angles = np.deg2rad([90, 150, 210, 270, 330, 30])
    vx = cx + rx * np.cos(angles)
    vy = cy + ry * np.sin(angles)
    left_pts = np.array([
        [vx[0], vy[0]],
        [vx[1], vy[1]],
        [vx[2], vy[2]],
        [vx[3], vy[3]],
    ])
    right_pts = np.array([
        [vx[0], vy[0]],
        [vx[3], vy[3]],
        [vx[4], vy[4]],
        [vx[5], vy[5]],
    ])
    ax.add_patch(Polygon(left_pts, closed=True, facecolor=left_col, edgecolor="none", zorder=5))
    ax.add_patch(Polygon(right_pts, closed=True, facecolor=right_col, edgecolor="none", zorder=5))
    ax.add_patch(Polygon(np.column_stack([vx, vy]), closed=True, facecolor="none", edgecolor="#141414", linewidth=1.05, zorder=6))


def _draw_white_hexagon(ax, cx: float, cy: float, rx: float, ry: float, face_col: str) -> None:
    angles = np.deg2rad([90, 150, 210, 270, 330, 30])
    pts = np.column_stack([cx + rx * np.cos(angles), cy + ry * np.sin(angles)])
    ax.add_patch(Polygon(pts, closed=True, facecolor=face_col, edgecolor="#141414", linewidth=1.05, zorder=6))


def build_figure(out_png: Path) -> None:
    rng = np.random.default_rng(20260939)
    col = _resolve_colors()

    fig = plt.figure(figsize=(8.81, 5.30), dpi=240, facecolor="#FFFFFF")

    # Full-figure canvas axes for exact aspect-ratio anchoring, panel label, legend, ports, arrow
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    # Nearly invisible corner anchors lock bbox_inches="tight" to exact 1.662 AR
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.6, color="#FFFFFF", alpha=0.01)

    # Panel letter
    ax_bg.text(0.042, 0.892, "e", fontsize=20, fontweight="bold", color="#111111", va="center", ha="left")

    # Shared geometry for chambers
    ch_x0, ch_w = 0.114, 0.454
    ch_h = 0.256
    ch_top_y0 = 0.520
    ch_bot_y0 = 0.214

    # Left title & custom legend
    ax_bg.text(ch_x0 + ch_w * 0.5, 0.902, "端点轨迹追踪", fontsize=15.0, color="#141414", ha="center", va="center")

    leg_y = 0.828
    hx_rx, hx_ry = 0.0108, 0.0180
    _draw_split_hexagon(ax_bg, 0.146, leg_y, hx_rx, hx_ry, col["c_r_dark"], col["c_s"])
    ax_bg.text(0.167, leg_y, "信号触发时", fontsize=13.4, color="#1A1A1A", ha="left", va="center")

    _draw_white_hexagon(ax_bg, 0.362, leg_y, hx_rx, hx_ry, "#FFFFFF")
    ax_bg.text(0.383, leg_y, "迁移后 2 s", fontsize=13.4, color="#1A1A1A", ha="left", va="center")

    # Recessed metallic ports on left and right of both chambers
    port_w = 0.025
    port_h = 0.112
    port_gap = 0.007
    for cy0 in (ch_top_y0, ch_bot_y0):
        py0 = cy0 + (ch_h - port_h) * 0.5
        _draw_gradient_port(ax_bg, ch_x0 - port_gap - port_w, py0, port_w, port_h, col)
        _draw_gradient_port(ax_bg, ch_x0 + ch_w + port_gap, py0, port_w, port_h, col)

    # Vertical condition labels on left side
    ax_bg.text(0.056, ch_top_y0 + ch_h * 0.5, "信号 R", fontsize=13.4, color=col["c_r_line"],
               rotation=90, ha="center", va="center")
    ax_bg.text(0.056, ch_bot_y0 + ch_h * 0.5, "信号 S", fontsize=13.4, color=col["c_s_line"],
               rotation=90, ha="center", va="center")

    # Shuttle direction arrow and caption below bottom chamber
    arr_cx = ch_x0 + ch_w * 0.5
    arrow = FancyArrowPatch(
        (arr_cx - 0.058, 0.156),
        (arr_cx + 0.058, 0.156),
        arrowstyle="-|>,head_length=5.8,head_width=3.8",
        color="#181818",
        linewidth=2.4,
        mutation_scale=1.2,
        zorder=4,
    )
    ax_bg.add_patch(arrow)
    ax_bg.text(arr_cx, 0.095, "迁移方向", fontsize=14.0, color="#1A1A1A", ha="center", va="center")

    # --- Top chamber: Condition R ---
    ax_r_ch = fig.add_axes([ch_x0, ch_top_y0, ch_w, ch_h], facecolor=col["chamber_bg"])
    x0_r, y0_r, x1_r, y1_r, segs_r = _generate_trajectories_r(rng)
    lc_r = LineCollection(segs_r, colors=col["traj_color"], linewidths=0.82, alpha=0.095, zorder=1)
    ax_r_ch.add_collection(lc_r)
    ax_r_ch.scatter(x0_r, y0_r, s=54, facecolor=col["c_r"], edgecolor="#111111", linewidths=1.08, zorder=3)
    ax_r_ch.scatter(x1_r, y1_r, s=54, facecolor=col["end_top"], edgecolor="#111111", linewidths=1.08, zorder=4)
    ax_r_ch.set_xlim(0.0, 1.0)
    ax_r_ch.set_ylim(0.0, 1.0)
    ax_r_ch.set_xticks([])
    ax_r_ch.set_yticks([])
    for sp in ax_r_ch.spines.values():
        sp.set_color(col["chamber_edge"])
        sp.set_linewidth(1.1)

    # --- Bottom chamber: Condition S ---
    ax_s_ch = fig.add_axes([ch_x0, ch_bot_y0, ch_w, ch_h], facecolor=col["chamber_bg"])
    x0_s, y0_s, x1_s, y1_s, segs_s = _generate_trajectories_s(rng)
    lc_s = LineCollection(segs_s, colors=col["traj_color"], linewidths=0.82, alpha=0.090, zorder=1)
    ax_s_ch.add_collection(lc_s)
    ax_s_ch.scatter(x0_s, y0_s, s=54, facecolor=col["c_s"], edgecolor="#111111", linewidths=1.08, zorder=3)

    # Smooth subtle shading across end dots from pale rose (transition) to light gray to bright off-white
    end_colors_s = []
    for xv in x1_s:
        if xv < 0.62:
            t_col = np.clip((xv - 0.53) / 0.09, 0.0, 1.0)
            end_colors_s.append(_blend_hex(col["end_left"], col["end_mid"], t_col))
        else:
            t_col = np.clip((xv - 0.62) / 0.22, 0.0, 1.0)
            end_colors_s.append(_blend_hex(col["end_mid"], col["end_right"], t_col))
    ax_s_ch.scatter(x1_s, y1_s, s=54, facecolor=end_colors_s, edgecolor="#111111", linewidths=1.08, zorder=4)
    ax_s_ch.set_xlim(0.0, 1.0)
    ax_s_ch.set_ylim(0.0, 1.0)
    ax_s_ch.set_xticks([])
    ax_s_ch.set_yticks([])
    for sp in ax_s_ch.spines.values():
        sp.set_color(col["chamber_edge"])
        sp.set_linewidth(1.1)

    # --- Right column: Latency probability curves ---
    lp_x0, lp_w = 0.754, 0.178
    t, curves_r, curves_s = _generate_latency_curves(rng)

    ax_bg.text(lp_x0 + lp_w * 0.5, 0.876, "首次触发\n潜伏期分布", fontsize=14.6, color="#141414",
               ha="center", va="center", linespacing=1.22)
    ax_bg.text(0.654, 0.495, "首次触发概率", fontsize=14.2, color="#1A1A1A",
               rotation=90, ha="center", va="center")
    ax_bg.text(lp_x0 + lp_w * 0.5, 0.095, "迁移耗时 (s)", fontsize=14.0, color="#1A1A1A",
               ha="center", va="center")

    def _style_latency_axis(ax, show_xticklabels: bool):
        ax.set_xlim(0.0, 2.02)
        ax.set_ylim(-0.008, 0.422)
        ax.set_xticks([0, 1, 2])
        ax.set_yticks([0.0, 0.2, 0.4])
        ax.set_yticklabels(["0", "0.2", "0.4"], fontsize=12.0, color="#1A1A1A")
        if show_xticklabels:
            ax.set_xticklabels(["0", "1", "2"], fontsize=12.0, color="#1A1A1A")
        else:
            ax.set_xticklabels([])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#222222")
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["left"].set_bounds(0.0, 0.4)
        ax.spines["bottom"].set_color("#222222")
        ax.spines["bottom"].set_linewidth(0.95)
        ax.spines["bottom"].set_bounds(0.0, 2.0)
        ax.tick_params(axis="both", which="major", direction="out", length=4.2, width=0.95, color="#222222", pad=4)

    # Top latency plot (Condition R)
    ax_lr = fig.add_axes([lp_x0, ch_top_y0, lp_w, ch_h], facecolor="none")
    for row in curves_r:
        ax_lr.plot(t, row, color=col["c_r_line"], linewidth=1.25, alpha=0.86, zorder=2, solid_capstyle="round")
    ax_lr.plot(t, curves_r.mean(axis=0), color=col["mean_color"], linewidth=2.55, zorder=4, solid_capstyle="round")
    ax_lr.text(1.56, 0.345, "信号 R", fontsize=13.2, color=col["c_r_line"], ha="center", va="center")
    _style_latency_axis(ax_lr, show_xticklabels=False)

    # Bottom latency plot (Condition S)
    ax_ls = fig.add_axes([lp_x0, ch_bot_y0, lp_w, ch_h], facecolor="none")
    for row in curves_s:
        ax_ls.plot(t, row, color=col["c_s_line"], linewidth=1.35, alpha=0.88, zorder=2, solid_capstyle="round")
    ax_ls.plot(t, curves_s.mean(axis=0), color=col["mean_color"], linewidth=2.55, zorder=4, solid_capstyle="round")
    ax_ls.text(1.56, 0.345, "信号 S", fontsize=13.2, color=col["c_s_line"], ha="center", va="center")
    _style_latency_axis(ax_ls, show_xticklabels=True)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
