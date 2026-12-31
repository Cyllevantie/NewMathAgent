# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import FancyArrowPatch, Rectangle
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _hex_to_rgb(h):
    return np.array(mcolors.to_rgb(h), dtype=float)


def _mix(c1, c2, t):
    return tuple(np.clip((1.0 - t) * np.array(c1) + t * np.array(c2), 0.0, 1.0))


def _build_flow_style():
    """Return (cmap_top, cmap_bot, line_top, line_bot, edge_top, edge_bot, dot_top, dot_bot, arr_top, arr_bot)."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        base_cmap = plt.get_cmap(env_cmap)
        top_cols = [base_cmap(v) for v in np.linspace(0.20, 0.58, 7)]
        bot_cols = [base_cmap(v) for v in np.linspace(0.55, 0.96, 7)]
        cmap_top = mcolors.ListedColormap(top_cols)
        cmap_bot = mcolors.ListedColormap(bot_cols)
        return (
            cmap_top, cmap_bot,
            "#FFFFFF", "#FFFFFF",
            base_cmap(0.18), base_cmap(0.62),
            base_cmap(0.25), base_cmap(0.72),
            base_cmap(0.32), base_cmap(0.78),
        )

    if env_pal or env_custom:
        pal = get_palette("auto")
        c_bot = _hex_to_rgb(pal[0])
        c_top = _hex_to_rgb(pal[1] if len(pal) > 1 else pal[0])
        white = np.array([1.0, 1.0, 1.0])
        # Dark outer contour stepping toward light inner core
        top_cols = [_mix(c_top * 0.78, white, t) for t in np.linspace(0.05, 0.80, 7)]
        bot_cols = [_mix(c_bot * 0.82, white, t) for t in np.linspace(0.02, 0.82, 7)]
        cmap_top = mcolors.ListedColormap(top_cols)
        cmap_bot = mcolors.ListedColormap(bot_cols)
        return (
            cmap_top, cmap_bot,
            "#FFFFFF", "#FFFFFF",
            tuple(np.clip(c_top * 0.75, 0, 1)), tuple(np.clip(c_bot * 0.78, 0, 1)),
            tuple(c_top), tuple(c_bot),
            tuple(c_top), tuple(c_bot),
        )

    # Default exact reference colors (Cell figure swatches) — crisp high-key FlowJo ramp
    top_hex = ["#7D7D7E", "#949495", "#AAAAAA", "#C0C0C1", "#D4D3D6", "#E5E4E7", "#F3F2F4"]
    bot_hex = ["#7A2FCC", "#8E43DB", "#9D5AE1", "#B179E7", "#C59EED", "#DAC1F3", "#EFE5FA"]
    cmap_top = mcolors.ListedColormap(top_hex)
    cmap_bot = mcolors.ListedColormap(bot_hex)
    return (
        cmap_top, cmap_bot,
        "#FFFFFF", "#FFFFFF",
        "#6E6E6F", "#6B21BA",
        "#828183", "#8834DC",
        "#8B8B8C", "#954FDD",
    )


def _gauss_2d(xx, yy, cx, cy, sx, sy, theta_deg=0.0, amp=1.0):
    th = np.deg2rad(theta_deg)
    dx = xx - cx
    dy = yy - cy
    xr = dx * np.cos(th) + dy * np.sin(th)
    yr = -dx * np.sin(th) + dy * np.cos(th)
    return amp * np.exp(-0.5 * ((xr / sx) ** 2 + (yr / sy) ** 2))


def _make_grid(n=260):
    x = np.linspace(0.0, 1.0, n)
    y = np.linspace(0.0, 1.0, n)
    return np.meshgrid(x, y)


def _density_from_components(comps, xx, yy, rng, n_scatter=900, smooth=2.4, jitter=0.0):
    """Build smooth density field plus realistic flow-cytometry outlier coordinates."""
    z = np.zeros_like(xx, dtype=float)
    pts_x, pts_y = [], []
    total_amp = sum(c["amp"] for c in comps)
    for c in comps:
        z += _gauss_2d(
            xx, yy,
            c["cx"], c["cy"],
            c["sx"], c["sy"],
            c.get("theta", 0.0),
            c["amp"],
        )
        m = max(12, int(n_scatter * c["amp"] / total_amp))
        th = np.deg2rad(c.get("theta", 0.0))
        u = rng.normal(0.0, c["sx"] * c.get("spread", 1.55), m)
        v = rng.normal(0.0, c["sy"] * c.get("spread", 1.55), m)
        px = c["cx"] + u * np.cos(th) - v * np.sin(th)
        py = c["cy"] + u * np.sin(th) + v * np.cos(th)
        pts_x.append(px)
        pts_y.append(py)
    if jitter > 0.0:
        # Subtle organic finite-sample contour texture like FlowJo KDE
        fine = gaussian_filter(rng.normal(0.0, 1.0, z.shape), sigma=4.0)
        fine = fine / (np.std(fine) + 1e-12)
        z = np.clip(z * (1.0 + jitter * fine), 0.0, None)
    z = gaussian_filter(z, sigma=smooth)
    z = z / (z.max() + 1e-12)
    pts_x = np.concatenate(pts_x)
    pts_y = np.concatenate(pts_y)
    return z, pts_x, pts_y


def _render_contour_panel(ax, z, pts_x, pts_y, extra_pts, cmap, line_color, edge_color, dot_color,
                          base_level=0.055, n_levels=8, rng=None):
    n = z.shape[0]
    x = np.linspace(0.0, 1.0, n)
    y = np.linspace(0.0, 1.0, n)

    # Non-linear level spacing gives crisp FlowJo-style layered rings across the whole blob
    fracs = np.linspace(0.0, 1.0, n_levels + 1)
    levels = base_level + (1.01 - base_level) * (fracs ** 1.02)

    # Filter outlier points strictly outside lowest contour threshold
    ix = np.clip((pts_x * (n - 1)).astype(int), 0, n - 1)
    iy = np.clip((pts_y * (n - 1)).astype(int), 0, n - 1)
    in_bounds = (pts_x > 0.02) & (pts_x < 0.98) & (pts_y > 0.02) & (pts_y < 0.98)
    outside = in_bounds & (z[iy, ix] < base_level * 1.15)

    if np.any(outside):
        ax.scatter(
            pts_x[outside], pts_y[outside],
            s=1.9, marker="s", linewidths=0,
            color=dot_color, alpha=0.88, zorder=1, rasterized=False,
        )

    if extra_pts is not None and len(extra_pts[0]) > 0:
        ex, ey = extra_pts
        ax.scatter(
            ex, ey,
            s=2.0, marker="s", linewidths=0,
            color=dot_color, alpha=0.92, zorder=1,
        )

    # Filled contour bands (outer dark -> inner light)
    ax.contourf(x, y, z, levels=levels, cmap=cmap, zorder=2, antialiased=True)

    # Subtle internal white contour lines for crisp layered FlowJo appearance
    ax.contour(x, y, z, levels=levels[1:-1], colors=[line_color], linewidths=0.42, alpha=0.90, zorder=3)

    # Crisp thin outer rim
    ax.contour(x, y, z, levels=[levels[0]], colors=[edge_color], linewidths=0.45, alpha=0.85, zorder=3)


def _asinh_pos(vals, cofactor=350.0, vmin=-1600.0, vmax=240000.0):
    fmin = np.arcsinh(vmin / cofactor)
    fmax = np.arcsinh(vmax / cofactor)
    return (np.arcsinh(np.asarray(vals, dtype=float) / cofactor) - fmin) / (fmax - fmin)


def _make_minor_ticks_pos(cofactor=350.0, vmin=-1600.0, vmax=240000.0):
    neg = np.array([-1000, -500, -200, -100, 0])
    pos1 = np.arange(100, 1000, 100)
    pos2 = np.arange(2000, 10000, 1000)
    pos3 = np.arange(20000, 100000, 10000)
    pos4 = np.array([200000])
    raw = np.concatenate([neg, pos1, pos2, pos3, pos4])
    t = _asinh_pos(raw, cofactor=cofactor, vmin=vmin, vmax=vmax)
    return t[(t >= 0.0) & (t <= 1.0)]


def _asinh_sym(vals, cofactor=1800.0, vmax=28000.0):
    fmax = np.arcsinh(vmax / cofactor)
    return 0.5 + 0.5 * (np.arcsinh(np.asarray(vals, dtype=float) / cofactor) / fmax)


def _make_minor_ticks_sym(cofactor=1800.0, vmax=28000.0):
    pos = np.concatenate([
        np.arange(100, 1000, 100),
        np.arange(1000, 10000, 1000),
        np.array([20000]),
    ])
    raw = np.concatenate([-pos[::-1], [0], pos])
    t = _asinh_sym(raw, cofactor=cofactor, vmax=vmax)
    return t[(t >= 0.0) & (t <= 1.0)]


def _style_axes(ax, xticks, xlabels, xminor, yticks, ylabels, yminor,
                show_xlabel=False, xlabel="", tick_fs=9.5, label_fs=12.5):
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_facecolor("#FFFFFF")
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#222222")
        sp.set_linewidth(0.75)

    ax.set_xticks(xticks)
    ax.set_xticklabels(xlabels, fontsize=tick_fs, color="#111111")
    ax.set_xticks(xminor, minor=True)

    ax.set_yticks(yticks)
    ax.set_yticklabels(ylabels, fontsize=tick_fs, color="#111111")
    ax.set_yticks(yminor, minor=True)

    ax.tick_params(axis="both", which="major", direction="out", length=3.8, width=0.72, pad=2.5, colors="#111111")
    ax.tick_params(axis="both", which="minor", direction="out", length=2.2, width=0.52, colors="#222222")
    ax.tick_params(axis="both", which="both", top=False, right=False)

    if show_xlabel and xlabel:
        ax.set_xlabel(xlabel, fontsize=label_fs, color="#111111", labelpad=5.5)


def _col3_x_ticks():
    # Matches reference FlowJo compressed-negative biexponential axis: -10^4, 0, 10^4, 10^6
    major = [0.16, 0.33, 0.67, 0.91]
    labels = [r"$-10^{4}$", "0", r"$10^{4}$", r"$10^{6}$"]
    # Dense ticks around 0, geometric spacing across positive decades
    m_neg = np.linspace(0.06, 0.32, 10)
    m_mid = 0.33 + 0.34 * np.array([0.08, 0.14, 0.19, 0.23, 0.27, 0.30, 0.42, 0.52, 0.61, 0.69, 0.76, 0.82, 0.88, 0.94])
    m_hi = 0.67 + 0.24 * np.array([0.16, 0.28, 0.38, 0.46, 0.54, 0.61, 0.68, 0.76, 0.84, 0.92])
    minor = np.concatenate([m_neg, m_mid, m_hi])
    return major, labels, minor


def main():
    rng = np.random.default_rng(20260900)
    (
        cmap_top, cmap_bot,
        line_top, line_bot,
        edge_top, edge_bot,
        dot_top, dot_bot,
        arr_top, arr_bot,
    ) = _build_flow_style()

    # Exact reference aspect ratio: 2049 / 937 = 2.18677
    fig_w, fig_h = 10.935, 5.00
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact aspect ratio under bbox_inches="tight"
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=-10)
    bg_ax.set_xlim(0.0, 1.0)
    bg_ax.set_ylim(0.0, 1.0)
    bg_ax.axis("off")
    bg_ax.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.6, color="#FFFFFF", alpha=0.01)

    # Panel geometry (square plots in visual inches)
    side_in = 1.54
    pw = side_in / fig_w          # 0.1408
    ph = side_in / fig_h          # 0.3080
    xs = [0.144, 0.369, 0.594, 0.819]
    y_top = 0.558                 # top row bottom edge -> top at 0.866
    y_bot = 0.142                 # bottom row bottom edge -> top at 0.450

    # Shared axis tick definitions
    t_pos = _asinh_pos([0, 1e3, 1e4, 1e5], cofactor=260.0, vmin=-2100.0, vmax=260000.0)
    l_pos = ["0", r"$10^{3}$", r"$10^{4}$", r"$10^{5}$"]
    m_pos = _make_minor_ticks_pos(cofactor=260.0, vmin=-2100.0, vmax=260000.0)

    t_sym = _asinh_sym([-1e4, 0, 1e4], cofactor=2000.0, vmax=29000.0)
    l_sym = [r"$-10^{4}$", "0", r"$10^{4}$"]
    m_sym = _make_minor_ticks_sym(cofactor=2000.0, vmax=29000.0)

    t_c3, l_c3, m_c3 = _col3_x_ticks()

    # Slightly tighter vertical scale for y axes so ticks sit cleanly like reference
    ty_pos = _asinh_pos([0, 1e3, 1e4, 1e5], cofactor=320.0, vmin=-2600.0, vmax=230000.0)
    my_pos = _make_minor_ticks_pos(cofactor=320.0, vmin=-2600.0, vmax=230000.0)

    x_specs = [
        (t_pos, l_pos, m_pos, "通道 A · 响应度"),
        (t_sym, l_sym, m_sym, "通道 C · 偏移量"),
        (t_pos, l_pos, m_pos, "通道 E · 展宽"),
        (t_c3,  l_c3,  m_c3,  "通道 G · 衰减"),
    ]
    y_labels = [
        "通道 B · 基准值",
        "通道 D · 幅值",
        "通道 F · 相位",
        "通道 H · 增益",
    ]

    xx, yy = _make_grid(260)

    # Synthetic multi-modal densities matching the 8 reference panels 1:1
    data_cfg = {
        (0, 0): {  # Std, Col 0 (clear bimodal peanut band, 52% in right box)
            "comps": [
                {"cx": 0.27, "cy": 0.67, "sx": 0.100, "sy": 0.068, "amp": 1.08, "theta": -2},
                {"cx": 0.62, "cy": 0.67, "sx": 0.108, "sy": 0.066, "amp": 1.02, "theta": -3},
                {"cx": 0.44, "cy": 0.67, "sx": 0.085, "sy": 0.056, "amp": 0.24, "theta": 0},
            ],
            "n_scatter": 1050,
            "smooth": 1.8,
            "base": 0.068,
            "jitter": 0.075,
            "extra": None,
        },
        (1, 0): {  # Opt, Col 0 (strong left lobe + distinct right lobe, 40% in right box)
            "comps": [
                {"cx": 0.28, "cy": 0.62, "sx": 0.102, "sy": 0.054, "amp": 1.15, "theta": 0},
                {"cx": 0.56, "cy": 0.63, "sx": 0.095, "sy": 0.056, "amp": 0.90, "theta": 2},
                {"cx": 0.42, "cy": 0.625, "sx": 0.072, "sy": 0.048, "amp": 0.22, "theta": 0},
            ],
            "n_scatter": 1400,
            "smooth": 1.7,
            "base": 0.064,
            "jitter": 0.080,
            "extra": None,
        },
        (0, 1): {  # Std, Col 1 (upper-left inverted-cone teardrop 55% + lower-right diagonal oval)
            "comps": [
                {"cx": 0.40, "cy": 0.65, "sx": 0.072, "sy": 0.078, "amp": 1.15, "theta": 4},
                {"cx": 0.36, "cy": 0.70, "sx": 0.082, "sy": 0.046, "amp": 0.52, "theta": -10},
                {"cx": 0.42, "cy": 0.48, "sx": 0.030, "sy": 0.095, "amp": 0.46, "theta": 2},
                {"cx": 0.41, "cy": 0.30, "sx": 0.020, "sy": 0.070, "amp": 0.26, "theta": -2},
                {"cx": 0.72, "cy": 0.14, "sx": 0.082, "sy": 0.130, "amp": 0.96, "theta": -22},
                {"cx": 0.77, "cy": 0.05, "sx": 0.072, "sy": 0.082, "amp": 0.60, "theta": -18},
            ],
            "n_scatter": 700,
            "smooth": 1.9,
            "base": 0.060,
            "jitter": 0.070,
            "extra": None,
        },
        (1, 1): {  # Opt, Col 1 (compact upper-left oval 99% + sparse right dots)
            "comps": [
                {"cx": 0.40, "cy": 0.62, "sx": 0.050, "sy": 0.088, "amp": 1.25, "theta": -6},
                {"cx": 0.40, "cy": 0.51, "sx": 0.034, "sy": 0.068, "amp": 0.42, "theta": -4},
                {"cx": 0.43, "cy": 0.69, "sx": 0.046, "sy": 0.046, "amp": 0.34, "theta": 16},
            ],
            "n_scatter": 620,
            "smooth": 1.7,
            "base": 0.060,
            "jitter": 0.075,
            "extra": (
                np.concatenate([
                    rng.uniform(0.55, 0.85, 22),
                    rng.normal(0.86, 0.05, 34),
                    rng.normal(0.41, 0.03, 18),
                ]),
                np.concatenate([
                    rng.normal(0.52, 0.08, 22),
                    rng.uniform(0.06, 0.38, 34),
                    rng.uniform(0.26, 0.42, 18),
                ]),
            ),
        },
        (0, 2): {  # Std, Col 2 (distinct lower horizontal band + upper cloud, 25% top-right)
            "comps": [
                {"cx": 0.30, "cy": 0.24, "sx": 0.110, "sy": 0.052, "amp": 1.15, "theta": -2},
                {"cx": 0.46, "cy": 0.26, "sx": 0.088, "sy": 0.048, "amp": 0.82, "theta": 5},
                {"cx": 0.47, "cy": 0.52, "sx": 0.125, "sy": 0.075, "amp": 0.92, "theta": 10},
                {"cx": 0.32, "cy": 0.48, "sx": 0.095, "sy": 0.070, "amp": 0.60, "theta": 0},
                {"cx": 0.59, "cy": 0.55, "sx": 0.078, "sy": 0.060, "amp": 0.55, "theta": 18},
                {"cx": 0.36, "cy": 0.37, "sx": 0.135, "sy": 0.062, "amp": 0.38, "theta": 4},
            ],
            "n_scatter": 1050,
            "smooth": 1.9,
            "base": 0.062,
            "jitter": 0.085,
            "extra": None,
        },
        (1, 2): {  # Opt, Col 2 (compact diagonal upper-right teardrop 97% clear of label + slim bottom tail)
            "comps": [
                {"cx": 0.62, "cy": 0.57, "sx": 0.076, "sy": 0.102, "amp": 1.28, "theta": -28},
                {"cx": 0.52, "cy": 0.46, "sx": 0.062, "sy": 0.082, "amp": 0.72, "theta": -34},
                {"cx": 0.42, "cy": 0.33, "sx": 0.048, "sy": 0.052, "amp": 0.38, "theta": -45},
                {"cx": 0.33, "cy": 0.24, "sx": 0.050, "sy": 0.026, "amp": 0.26, "theta": 18},
            ],
            "n_scatter": 1000,
            "smooth": 1.7,
            "base": 0.062,
            "jitter": 0.075,
            "extra": (
                np.concatenate([
                    rng.uniform(0.18, 0.52, 48),
                    rng.normal(0.62, 0.07, 20),
                ]),
                np.concatenate([
                    rng.normal(0.24, 0.05, 48),
                    rng.uniform(0.40, 0.66, 20),
                ]),
            ),
        },
        (0, 3): {  # Std, Col 3 (compact oval straddling crosshair, 57% top-left)
            "comps": [
                {"cx": 0.47, "cy": 0.59, "sx": 0.076, "sy": 0.088, "amp": 1.18, "theta": -34},
                {"cx": 0.53, "cy": 0.64, "sx": 0.052, "sy": 0.062, "amp": 0.52, "theta": -25},
                {"cx": 0.41, "cy": 0.53, "sx": 0.056, "sy": 0.058, "amp": 0.44, "theta": -18},
            ],
            "n_scatter": 820,
            "smooth": 1.8,
            "base": 0.060,
            "jitter": 0.080,
            "extra": None,
        },
        (1, 3): {  # Opt, Col 3 (compact inverted-teardrop in top-left quadrant, 99%)
            "comps": [
                {"cx": 0.34, "cy": 0.55, "sx": 0.072, "sy": 0.098, "amp": 1.25, "theta": 8},
                {"cx": 0.35, "cy": 0.44, "sx": 0.044, "sy": 0.064, "amp": 0.55, "theta": 4},
                {"cx": 0.28, "cy": 0.59, "sx": 0.050, "sy": 0.054, "amp": 0.42, "theta": -16},
            ],
            "n_scatter": 780,
            "smooth": 1.7,
            "base": 0.060,
            "jitter": 0.075,
            "extra": (
                np.concatenate([
                    rng.normal(0.55, 0.07, 24),
                    rng.normal(0.32, 0.09, 18),
                ]),
                np.concatenate([
                    rng.uniform(0.50, 0.78, 24),
                    rng.uniform(0.24, 0.42, 18),
                ]),
            ),
        },
    }

    # Gate lines and percentage labels
    pct_labels = {
        (0, 0): ("52", 0.65, 0.26),
        (1, 0): ("40", 0.61, 0.26),
        (0, 1): ("55", 0.07, 0.89),
        (1, 1): ("99", 0.07, 0.89),
        (0, 2): ("25", 0.94, 0.89),
        (1, 2): ("97", 0.94, 0.90),
        (0, 3): ("57", 0.07, 0.89),
        (1, 3): ("99", 0.07, 0.89),
    }

    axes_grid = {}
    for row in range(2):
        y0 = y_top if row == 0 else y_bot
        cmap = cmap_top if row == 0 else cmap_bot
        lcol = line_top if row == 0 else line_bot
        ecol = edge_top if row == 0 else edge_bot
        dcol = dot_top if row == 0 else dot_bot

        for col in range(4):
            ax = fig.add_axes([xs[col], y0, pw, ph])
            axes_grid[(row, col)] = ax

            cfg = data_cfg[(row, col)]
            z, px, py = _density_from_components(
                cfg["comps"], xx, yy, rng,
                n_scatter=cfg["n_scatter"], smooth=cfg["smooth"],
                jitter=cfg.get("jitter", 0.0),
            )
            _render_contour_panel(
                ax, z, px, py, cfg["extra"],
                cmap=cmap, line_color=lcol, edge_color=ecol, dot_color=dcol,
                base_level=cfg["base"], n_levels=8, rng=rng,
            )

            # Draw crisp black flow gates matching reference geometry
            if col == 0:
                rect = Rectangle((0.39, 0.37), 0.54, 0.58, fill=False, edgecolor="#111111", linewidth=0.82, zorder=5)
                ax.add_patch(rect)
            elif col == 1:
                kx, ky = 0.57, 0.39
                ax.plot([0.0, kx, 1.0], [0.34, ky, 0.45], color="#111111", linewidth=0.82, zorder=5)
                ax.plot([0.52, kx, 0.76], [0.0, ky, 1.0], color="#111111", linewidth=0.82, zorder=5)
            elif col == 2:
                kx, ky = 0.36, 0.38
                ax.plot([0.0, kx, 1.0], [0.34, ky, 0.34], color="#111111", linewidth=0.82, zorder=5)
                ax.plot([0.38, kx, 0.41], [0.0, ky, 1.0], color="#111111", linewidth=0.82, zorder=5)
            elif col == 3:
                ax.plot([0.0, 1.0], [0.35, 0.35], color="#111111", linewidth=0.82, zorder=5)
                ax.plot([0.52, 0.52], [0.0, 1.0], color="#111111", linewidth=0.82, zorder=5)

            # Percentage annotation
            txt, tx, ty = pct_labels[(row, col)]
            ha = "center" if col == 0 else ("right" if col == 2 else "left")
            if col == 2:
                tx = 0.93
            ax.text(tx, ty, txt, fontsize=13.0, color="#111111", ha=ha, va="center", zorder=6)

            xt, xl, xm, xlab = x_specs[col]
            _style_axes(
                ax, xt, xl, xm, ty_pos, l_pos, my_pos,
                show_xlabel=(row == 1), xlabel=xlab,
                tick_fs=9.2, label_fs=11.6,
            )

    # Panel identifier and row labels
    fig.text(0.025, 0.918, "B", fontsize=21, fontweight="bold", color="#111111", va="center", ha="left")
    fig.text(0.056, y_top + ph * 0.50, "标准组", fontsize=14.0, color="#111111", va="center", ha="center")
    fig.text(0.056, y_bot + ph * 0.50, "优化组", fontsize=14.0, color="#111111", va="center", ha="center")

    # Vertical channel labels (beside bottom row) + upward black arrows (beside top row)
    ylabel_offsets = [0.044, 0.044, 0.044, 0.044]
    for col in range(4):
        lx = xs[col] - ylabel_offsets[col]
        fig.text(
            lx, y_bot + ph * 0.50, y_labels[col],
            rotation=90, va="center", ha="center",
            fontsize=12.0, color="#111111",
        )
        arrow_up = FancyArrowPatch(
            (lx, y_top + 0.015), (lx, y_top + ph - 0.005),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=6.2,head_width=3.8",
            linewidth=2.0, color="#111111", zorder=10,
        )
        fig.add_artist(arrow_up)

    # Horizontal gating progression arrows across columns
    arrow_specs = [
        # (row, from_col, x_start_in_ax, y_in_ax, x_end_in_gap_offset)
        (0, 0, 0.72, 0.37, 0.012),
        (1, 0, 0.74, 0.26, 0.012),
        (0, 1, 0.53, 0.87, 0.010),
        (1, 1, 0.53, 0.84, 0.010),
        (0, 2, 0.82, 0.57, 0.010),
        (1, 2, 0.82, 0.42, 0.010),
    ]
    for row, c_from, xf, yf, x_end_pad in arrow_specs:
        y0 = y_top if row == 0 else y_bot
        col_c = arr_top if row == 0 else arr_bot
        px_start = xs[c_from] + pw * xf
        py_pos = y0 + ph * yf
        # End just before next column's vertical arrow / label strip
        px_end = xs[c_from + 1] - 0.044 - x_end_pad
        arr = FancyArrowPatch(
            (px_start, py_pos), (px_end, py_pos),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=6.5,head_width=4.0",
            linewidth=2.0, color=col_c, zorder=12,
        )
        fig.add_artist(arr)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
