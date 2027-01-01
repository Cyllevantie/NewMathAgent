import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter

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


# ---------------------------------------------------------------------------
# Biexponential (arcsinh) coordinate transforms matching reference layout
# ---------------------------------------------------------------------------
WX = 72.0
WY = 400.0

U_MIN, U_MAX = -3.00, 11.40   # X transformed limits
V_MIN, V_MAX = -1.65, 7.45    # Y transformed limits

# Quadrant dividing lines in transformed coordinates
U_QUAD = U_MIN + 0.500 * (U_MAX - U_MIN)   # x_rel = 0.500
V_QUAD = float(np.arcsinh(1200.0 / WY))    # y_rel ≈ 0.381


def x_to_u(x):
    return np.arcsinh(np.asarray(x, dtype=float) / WX)


def y_to_v(y):
    return np.arcsinh(np.asarray(y, dtype=float) / WY)


def urel_to_u(u_rel):
    return U_MIN + u_rel * (U_MAX - U_MIN)


def vrel_to_v(v_rel):
    return V_MIN + v_rel * (V_MAX - V_MIN)


def _sample_rotated_gaussian(rng, n, mu_u, mu_v, sig_u, sig_v, angle_deg=0.0):
    """Draw n points from a rotated 2D Gaussian in (u_rel, v_rel) space."""
    if n <= 0:
        return np.empty((0, 2))
    z = rng.normal(size=(n, 2))
    z[:, 0] *= sig_u
    z[:, 1] *= sig_v
    th = np.deg2rad(angle_deg)
    c, s = np.cos(th), np.sin(th)
    rot = np.array([[c, -s], [s, c]])
    pts = z @ rot.T
    pts[:, 0] += mu_u
    pts[:, 1] += mu_v
    return pts


def _build_panel_density(rng, components, n_total=22000, grid_size=190, sigma=3.4):
    """
    Build a smooth organic 2D density grid in (u_rel, v_rel) in [0, 1]^2
    from weighted rotated Gaussian components plus subtle background noise.
    """
    pts_list = []
    weights = np.array([comp["w"] for comp in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_total, weights)

    for comp, cnt in zip(components, counts):
        if cnt == 0:
            continue
        pts = _sample_rotated_gaussian(
            rng,
            cnt,
            comp["mu"][0],
            comp["mu"][1],
            comp["sig"][0],
            comp["sig"][1],
            comp.get("ang", 0.0),
        )
        pts_list.append(pts)

    all_pts = np.vstack(pts_list)
    u_pts = urel_to_u(all_pts[:, 0])
    v_pts = vrel_to_v(all_pts[:, 1])

    hist, u_edges, v_edges = np.histogram2d(
        u_pts,
        v_pts,
        bins=grid_size,
        range=[[U_MIN, U_MAX], [V_MIN, V_MAX]],
    )
    # Normalize total mass to 1.0 so contour thresholds reflect relative population density
    hist = hist / max(hist.sum(), 1.0)
    smooth = gaussian_filter(hist, sigma=sigma)

    # Slight extra soft smoothing copy blended in for clean outer tails
    smooth_wide = gaussian_filter(hist, sigma=sigma * 1.45)
    density = 0.80 * smooth + 0.20 * smooth_wide

    uc = 0.5 * (u_edges[:-1] + u_edges[1:])
    vc = 0.5 * (v_edges[:-1] + v_edges[1:])
    uu, vv = np.meshgrid(uc, vc, indexing="ij")
    return uu, vv, density


def _make_panel_cmap(hex_color):
    """Build a crisp light-to-deep sequential colormap from a base hex color."""
    rgb = np.array(mcolors.to_rgb(hex_color))
    very_light = 0.14 * rgb + 0.86 * np.ones(3)
    mid_light = 0.55 * rgb + 0.45 * np.ones(3)
    deep = 0.58 * rgb
    return mcolors.LinearSegmentedColormap.from_list(
        "panel_seq",
        [very_light, mid_light, rgb, deep],
        N=256,
    )


def _darken(hex_color, factor=0.62):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return mcolors.to_hex(np.clip(rgb * factor, 0.0, 1.0))


def _style_ticks(ax, show_ylabels=False):
    """Apply biexponential FlowJo-style major & minor ticks."""
    # X major ticks: 0, 10^4, 10^5, 10^6
    x_major_vals = [0.0, 1e4, 1e5, 1e6]
    x_major_pos = x_to_u(x_major_vals)
    x_major_labels = ["0", r"$10^{4}$", r"$10^{5}$", r"$10^{6}$"]

    # X minor ticks: dense cluster around 0 + standard log decade ticks
    x_minor_vals = (
        [-500, -400, -300, -200, -150, -100, -70, -40, 40, 70, 100, 150, 200, 300, 400, 500]
        + [k * 1e4 for k in range(2, 10)]
        + [k * 1e5 for k in range(2, 10)]
        + [2e6, 3e6]
    )
    x_minor_pos = x_to_u(x_minor_vals)
    x_minor_pos = x_minor_pos[(x_minor_pos > U_MIN + 0.02) & (x_minor_pos < U_MAX - 0.02)]

    # Y major ticks: -10^3, 0, 10^3, 10^4, 10^5
    y_major_vals = [-1e3, 0.0, 1e3, 1e4, 1e5]
    y_major_pos = y_to_v(y_major_vals)
    y_major_labels = [r"$-10^{3}$", "0", r"$10^{3}$", r"$10^{4}$", r"$10^{5}$"]

    # Y minor ticks: dense cluster around 0 + standard log decade ticks
    y_minor_vals = (
        [-900, -700, -500, -300, -200, -100, -60, -30, 30, 60, 100, 200, 300, 500, 700, 900]
        + [k * 1e3 for k in range(2, 10)]
        + [k * 1e4 for k in range(2, 10)]
        + [2e5, 3e5]
    )
    y_minor_pos = y_to_v(y_minor_vals)
    y_minor_pos = y_minor_pos[(y_minor_pos > V_MIN + 0.02) & (y_minor_pos < V_MAX - 0.02)]

    ax.set_xticks(x_major_pos)
    ax.set_xticklabels(x_major_labels, fontsize=9.8, color="#1F1F1F")
    ax.set_xticks(x_minor_pos, minor=True)

    ax.set_yticks(y_major_pos)
    if show_ylabels:
        ax.set_yticklabels(y_major_labels, fontsize=9.8, color="#1F1F1F")
    else:
        ax.set_yticklabels([])
    ax.set_yticks(y_minor_pos, minor=True)

    ax.tick_params(axis="both", which="major", direction="out", length=5.0, width=1.0, color="#222222", pad=4)
    ax.tick_params(axis="both", which="minor", direction="out", length=2.8, width=0.75, color="#333333")
    ax.tick_params(axis="both", which="both", top=False, right=False)

    # Extra crisp short intermediate ticks near 0 matching biexp visual density
    # (already covered smoothly by minor ticks above)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_mode = bool(pal_env or cust_env or cmap_env)

    if recolor_mode:
        base_pal = list(get_palette("auto"))
        if len(base_pal) < 4:
            base_pal = (base_pal * 4)[:4]
    else:
        base_pal = ["#565455", "#565455", "#565455", "#565455"]

    rng = np.random.default_rng(202609)

    # Panel definitions (domain-desensitized & localized into Chinese)
    panels = [
        {
            "title": "宽谱导向",
            "quads": {"Q1": "34.5", "Q2": "9.00", "Q3": "12.8", "Q4": "43.7"},
            "components": [
                # Q1 main oval + subtle upward-right lean + bridge neck toward Q4
                {"w": 0.250, "mu": (0.265, 0.625), "sig": (0.044, 0.088), "ang": -12},
                {"w": 0.060, "mu": (0.285, 0.720), "sig": (0.036, 0.056), "ang": -18},
                {"w": 0.038, "mu": (0.255, 0.455), "sig": (0.030, 0.068), "ang": 0},
                # Q2 compact oval
                {"w": 0.090, "mu": (0.752, 0.605), "sig": (0.043, 0.068), "ang": -5},
                # Q3 compact oval
                {"w": 0.128, "mu": (0.748, 0.185), "sig": (0.045, 0.062), "ang": 2},
                # Q4 dense round/slightly wide cluster + faint upward bridge
                {"w": 0.404, "mu": (0.245, 0.175), "sig": (0.049, 0.064), "ang": 4},
                {"w": 0.030, "mu": (0.250, 0.305), "sig": (0.032, 0.052), "ang": 0},
            ],
            "sigma": 3.4,
        },
        {
            "title": "特征导向 A",
            "quads": {"Q1": "79.8", "Q2": "8.02", "Q3": "11.7", "Q4": "0.43"},
            "components": [
                # Q1 large dense tilted teardrop/oval (bottom-left -> top-right)
                {"w": 0.560, "mu": (0.310, 0.665), "sig": (0.046, 0.084), "ang": -24},
                {"w": 0.165, "mu": (0.268, 0.602), "sig": (0.046, 0.066), "ang": -16},
                {"w": 0.075, "mu": (0.340, 0.740), "sig": (0.034, 0.048), "ang": -28},
                # Q2 sparse oval
                {"w": 0.080, "mu": (0.750, 0.605), "sig": (0.042, 0.065), "ang": -4},
                # Q3 vertically elongated oval (slightly higher than Panel 1)
                {"w": 0.118, "mu": (0.748, 0.215), "sig": (0.042, 0.076), "ang": -3},
                # Tiny trace in Q4 (below contour threshold)
                {"w": 0.002, "mu": (0.240, 0.170), "sig": (0.045, 0.055), "ang": 0},
            ],
            "sigma": 3.5,
        },
        {
            "title": "对照导向",
            "quads": {"Q1": "73.8", "Q2": "25.5", "Q3": "0.18", "Q4": "0.50"},
            "components": [
                # Q1 large dense tilted oval
                {"w": 0.520, "mu": (0.305, 0.655), "sig": (0.046, 0.082), "ang": -24},
                {"w": 0.155, "mu": (0.265, 0.600), "sig": (0.046, 0.064), "ang": -15},
                {"w": 0.065, "mu": (0.335, 0.728), "sig": (0.034, 0.046), "ang": -26},
                # Q2 medium-large dense oval
                {"w": 0.255, "mu": (0.760, 0.615), "sig": (0.046, 0.071), "ang": -6},
                {"w": 0.005, "mu": (0.240, 0.170), "sig": (0.045, 0.055), "ang": 0},
            ],
            "sigma": 3.5,
        },
        {
            "title": "未处理对照",
            "quads": {"Q1": "77.1", "Q2": "22.6", "Q3": "0.059", "Q4": "0.21"},
            "components": [
                # Q1 large dense tilted oval
                {"w": 0.545, "mu": (0.305, 0.652), "sig": (0.046, 0.082), "ang": -24},
                {"w": 0.160, "mu": (0.262, 0.598), "sig": (0.045, 0.064), "ang": -16},
                {"w": 0.068, "mu": (0.334, 0.726), "sig": (0.034, 0.045), "ang": -26},
                # Q2 medium-large oval
                {"w": 0.225, "mu": (0.752, 0.615), "sig": (0.045, 0.070), "ang": -6},
                {"w": 0.002, "mu": (0.240, 0.170), "sig": (0.045, 0.055), "ang": 0},
            ],
            "sigma": 3.5,
        },
    ]

    # Pre-compute density fields so we can share a consistent FlowJo-style contour ladder
    densities = []
    for p in panels:
        uu, vv, dens = _build_panel_density(
            rng,
            p["components"],
            n_total=24000,
            grid_size=195,
            sigma=p["sigma"],
        )
        densities.append((uu, vv, dens))

    # Global reference peak so denser populations show more concentric rings
    global_peak = max(d[2].max() for d in densities)
    # Power-law contour levels matching FlowJo visual ring spacing
    base_fracs = np.power(np.linspace(0.036, 0.96, 15), 1.48)
    global_levels = np.unique(np.concatenate(([0.0085], base_fracs))) * global_peak

    # Exact figure geometry matching reference 2228 x 795 (AR = 2.803)
    fig = plt.figure(figsize=(11.20, 4.00), dpi=240, facecolor="#FFFFFF")

    w_ax = 0.194
    h_ax = 0.625
    y0_ax = 0.195
    x0_list = [0.090, 0.308, 0.526, 0.764]

    arrow_color = _darken(base_pal[0], 0.72) if recolor_mode else "#4A5664"
    bracket_color = _darken(base_pal[0], 0.78) if recolor_mode else "#262626"
    spine_color = _darken(base_pal[0], 0.65) if recolor_mode else "#2B2B2B"
    quad_line_color = _darken(base_pal[0], 0.58) if recolor_mode else "#1B1B1B"

    # Subtle invisible framing anchors so bbox_inches="tight" preserves exact aspect ratio
    fig.text(0.004, 0.992, " ", fontsize=1)
    fig.text(0.996, 0.008, " ", fontsize=1)

    for idx, (panel, (uu, vv, dens), x0) in enumerate(zip(panels, densities, x0_list)):
        ax = fig.add_axes([x0, y0_ax, w_ax, h_ax])
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(U_MIN, U_MAX)
        ax.set_ylim(V_MIN, V_MAX)

        # Keep only levels actually reached by this panel's density
        p_max = dens.max()
        p_levels = global_levels[global_levels < p_max * 0.995]
        # Slightly tighten top ring inside Panel 1 Q4/Q1 so contours stay balanced
        if len(p_levels) < 6:
            p_levels = np.linspace(p_max * 0.05, p_max * 0.92, 12)

        if recolor_mode:
            if cmap_env:
                pcmap = plt.get_cmap(cmap_env)
                line_col = "#222222"
            else:
                pcmap = _make_panel_cmap(base_pal[idx % len(base_pal)])
                line_col = _darken(base_pal[idx % len(base_pal)], 0.55)
            fill_levels = np.concatenate((p_levels, [p_max * 1.05]))
            ax.contourf(
                uu,
                vv,
                dens,
                levels=fill_levels,
                cmap=pcmap,
                alpha=0.88,
                zorder=2,
            )
            ax.contour(
                uu,
                vv,
                dens,
                levels=p_levels,
                colors=[line_col],
                linewidths=0.72,
                alpha=0.92,
                zorder=3,
            )
        else:
            # Pure crisp grayscale FlowJo contours matching reference 1:1
            n_lv = len(p_levels)
            grays = np.linspace(0.45, 0.25, n_lv)
            line_cols = [mcolors.to_hex((g, g, g)) for g in grays]
            ax.contour(
                uu,
                vv,
                dens,
                levels=p_levels,
                colors=line_cols,
                linewidths=0.72,
                zorder=3,
            )

        # Quadrant dividing lines
        ax.axvline(U_QUAD, color=quad_line_color, linewidth=1.02, zorder=4)
        ax.axhline(V_QUAD, color=quad_line_color, linewidth=1.02, zorder=4)

        # Quadrant labels (Q1..Q4 + percentage) as single multi-line texts
        q_kw = dict(fontsize=9.2, color="#1A1A1A", linespacing=1.22, zorder=6)
        ax.text(0.032, 0.955, f"Q1\n{panel['quads']['Q1']}", transform=ax.transAxes, ha="left", va="top", **q_kw)
        ax.text(0.968, 0.955, f"Q2\n{panel['quads']['Q2']}", transform=ax.transAxes, ha="right", va="top", **q_kw)
        ax.text(0.032, 0.045, f"Q4\n{panel['quads']['Q4']}", transform=ax.transAxes, ha="left", va="bottom", **q_kw)
        ax.text(0.968, 0.045, f"Q3\n{panel['quads']['Q3']}", transform=ax.transAxes, ha="right", va="bottom", **q_kw)

        # Box spines
        for side in ("top", "right", "bottom", "left"):
            ax.spines[side].set_visible(True)
            ax.spines[side].set_linewidth(0.85)
            ax.spines[side].set_color(spine_color)

        _style_ticks(ax, show_ylabels=(idx == 0))

        # Panel title centered above subplot
        title_col = _darken(base_pal[idx % len(base_pal)], 0.55) if recolor_mode else "#1B1B1B"
        ax.set_title(panel["title"], fontsize=11.0, color=title_col, pad=8.0, fontweight="normal")

    # ------------------------------------------------------------------
    # Group horizontal bar above Panels 1-3 + group title
    # ------------------------------------------------------------------
    bar_x0 = x0_list[0] + 0.008
    bar_x1 = x0_list[2] + w_ax + 0.010
    bar_y = 0.892
    fig.add_artist(
        plt.Line2D(
            [bar_x0, bar_x1],
            [bar_y, bar_y],
            transform=fig.transFigure,
            color=bracket_color,
            linewidth=1.15,
        )
    )
    fig.text(
        0.5 * (bar_x0 + bar_x1),
        bar_y + 0.018,
        "导向模块",
        ha="center",
        va="bottom",
        fontsize=11.4,
        color=bracket_color if recolor_mode else "#1A1A1A",
    )

    # Panel letter 'c' top-left
    fig.text(0.036, 0.945, "c", ha="left", va="top", fontsize=14.0, fontweight="bold", color="#111111")

    # ------------------------------------------------------------------
    # Left vertical axis arrow & label
    # ------------------------------------------------------------------
    arrow_left_x = 0.039
    y_arrow_start = y0_ax - 0.010
    y_arrow_end = y0_ax + h_ax - 0.004
    fig.add_artist(
        mpatches.FancyArrowPatch(
            (arrow_left_x, y_arrow_start),
            (arrow_left_x, y_arrow_end),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=5.5,head_width=3.2",
            linewidth=1.55,
            color=arrow_color,
            mutation_scale=1.0,
        )
    )
    fig.text(
        0.020,
        0.5 * (y_arrow_start + y_arrow_end),
        "通道 B 强度",
        rotation=90,
        ha="center",
        va="center",
        fontsize=10.8,
        color=arrow_color if recolor_mode else "#1F1F1F",
    )

    # ------------------------------------------------------------------
    # Bottom horizontal axis arrow & label
    # ------------------------------------------------------------------
    arrow_bot_y = 0.092
    x_arrow_start = x0_list[0] - 0.012
    x_arrow_end = x0_list[3] + w_ax + 0.014
    fig.add_artist(
        mpatches.FancyArrowPatch(
            (x_arrow_start, arrow_bot_y),
            (x_arrow_end, arrow_bot_y),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=5.5,head_width=3.2",
            linewidth=1.55,
            color=arrow_color,
            mutation_scale=1.0,
        )
    )
    fig.text(
        x0_list[0] - 0.004,
        0.056,
        r"通道 A 强度 ($\mathrm{A}^{+}$)",
        ha="left",
        va="center",
        fontsize=10.8,
        color=arrow_color if recolor_mode else "#1F1F1F",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
