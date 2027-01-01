# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FixedFormatter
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


def _resolve_theme():
    """Return gate colors and contour styling respecting NMA theme env vars."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor_discrete = bool(pal_env or custom_env)
    recolor_cmap = bool(cmap_env)

    # Default Nature-faithful colors (from source image)
    gate_top = "#9B0A0A"
    gate_bot = "#1B4AA6"
    contour_cmap = LinearSegmentedColormap.from_list(
        "flow_gray", ["#8E8E8E", "#6F6F6F", "#535353", "#3D3D3D"]
    )
    fill_cmap = None
    outlier_color = "#4B4B4B"
    gate_fill_alpha = 0.0

    if recolor_discrete:
        pal = get_palette("auto")
        if len(pal) >= 2:
            gate_top = pal[0]
            gate_bot = pal[1]
        elif len(pal) == 1:
            gate_top = pal[0]
            gate_bot = pal[0]
        # Give a noticeable themed contour + subtle gate tint when palette overridden
        contour_cmap = LinearSegmentedColormap.from_list(
            "flow_pal_contour", ["#7A7A7A", gate_top]
        )
        fill_cmap = LinearSegmentedColormap.from_list(
            "flow_pal_fill", ["#FFFFFF", gate_top]
        )
        gate_fill_alpha = 0.10

    if recolor_cmap:
        base_cmap = plt.get_cmap(cmap_env)
        contour_cmap = LinearSegmentedColormap.from_list(
            "flow_user_contour", [base_cmap(v) for v in np.linspace(0.35, 0.95, 16)]
        )
        fill_cmap = LinearSegmentedColormap.from_list(
            "flow_user_fill", [base_cmap(v) for v in np.linspace(0.05, 0.90, 64)]
        )
        gate_top = base_cmap(0.85)
        gate_bot = base_cmap(0.25)
        outlier_color = base_cmap(0.75)

    return {
        "gate_top": gate_top,
        "gate_bot": gate_bot,
        "contour_cmap": contour_cmap,
        "fill_cmap": fill_cmap,
        "outlier_color": outlier_color,
        "gate_fill_alpha": gate_fill_alpha,
        "recolor_cmap": recolor_cmap,
        "recolor_discrete": recolor_discrete,
    }


def _make_biexp_ticks(c, vmin, vmax):
    """Build exact asinh-transformed major/minor ticks matching flow cytometry axes."""
    def fwd(x):
        return np.arcsinh(x / c)

    major_raw = [0.0, 1e4, 1e6]
    major_pos = [fwd(v) for v in major_raw if fwd(v) >= vmin - 1e-6 and fwd(v) <= vmax + 1e-6]
    major_lbl = ["0", r"$10^4$", r"$10^6$"]

    minor_raw = []
    # Negative decade ticks
    for d in (1e2, 1e3, 1e4):
        for k in range(1, 10):
            minor_raw.append(-k * d)
    # Positive ticks between 0 and 1e6
    for d in (1e2, 1e3, 1e4, 1e5):
        for k in range(1, 10):
            val = k * d
            if val not in major_raw:
                minor_raw.append(val)
    minor_pos = [fwd(v) for v in minor_raw if vmin < fwd(v) < vmax]
    return major_pos, major_lbl, minor_pos


def _sample_gmm(rng, components, n_total):
    """Sample 2D points in normalized [0, 1]^2 panel coordinates from a GMM."""
    weights = np.array([comp[0] for comp in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_total, weights)
    pts = []
    for cnt, (_, mu, cov) in zip(counts, components):
        if cnt > 0:
            pts.append(rng.multivariate_normal(mu, cov, size=cnt))
    return np.vstack(pts)


def _cov_rot(sx, sy, angle_deg):
    th = np.deg2rad(angle_deg)
    c, s = np.cos(th), np.sin(th)
    R = np.array([[c, -s], [s, c]])
    D = np.diag([sx ** 2, sy ** 2])
    return R @ D @ R.T


def _draw_flow_panel(ax, pts, gate_rect, gate_color, pct_text, pct_pos, pct_ha,
                     axis_cfg, theme, rng, is_bottom_panel=False):
    """Render a 2D flow cytometry contour plot with outlier dots and gate box."""
    # Map normalized [0, 1] points to panel transformed coordinate space [vmin, vmax]
    xmin, xmax = axis_cfg["xlim"]
    ymin, ymax = axis_cfg["ylim"]
    x = xmin + pts[:, 0] * (xmax - xmin)
    y = ymin + pts[:, 1] * (ymax - ymin)

    # Gate bounds in data space
    gx0, gy0, gw, gh = gate_rect
    rx0 = xmin + gx0 * (xmax - xmin)
    ry0 = ymin + gy0 * (ymax - ymin)
    rw = gw * (xmax - xmin)
    rh = gh * (ymax - ymin)

    # 2D density grid via fine histogram + Gaussian smoothing
    nbins = 160
    H, xedges, yedges = np.histogram2d(x, y, bins=nbins, range=[[xmin, xmax], [ymin, ymax]])
    H_s = gaussian_filter(H.T, sigma=2.4)
    H_max = H_s.max()
    if H_max > 0:
        H_n = H_s / H_max
    else:
        H_n = H_s

    xc = 0.5 * (xedges[:-1] + xedges[1:])
    yc = 0.5 * (yedges[:-1] + yedges[1:])
    X, Y = np.meshgrid(xc, yc)

    # FlowJo-like multi-level contour spacing (smooth, airy outer rings, dense core)
    low_level = 0.040
    levels = np.array([
        0.040, 0.070, 0.112, 0.165, 0.228, 0.300, 0.380,
        0.468, 0.560, 0.655, 0.750, 0.840, 0.918, 0.970
    ])

    # Optional filled contour when themed cmap / palette active
    if theme["fill_cmap"] is not None:
        fill_levels = np.linspace(0.025, 1.0, 20)
        alpha_f = 0.78 if theme["recolor_cmap"] else 0.42
        ax.contourf(X, Y, H_n, levels=fill_levels, cmap=theme["fill_cmap"], alpha=alpha_f, zorder=1)
        if theme["recolor_cmap"]:
            # Tint faint outer background smoothly for strong theme differentiation
            ax.set_facecolor(theme["fill_cmap"](0.08))

    # Outlier dots below lowest contour threshold
    ix = np.clip(np.searchsorted(xedges, x) - 1, 0, nbins - 1)
    iy = np.clip(np.searchsorted(yedges, y) - 1, 0, nbins - 1)
    dens_at_pt = H_n[iy, ix]
    out_mask = dens_at_pt < (low_level * 1.18)
    ox, oy = x[out_mask], y[out_mask]
    if len(ox) > 1200:
        keep = rng.choice(len(ox), size=1200, replace=False)
        ox, oy = ox[keep], oy[keep]
    ax.scatter(
        ox, oy,
        s=0.42, c=theme["outlier_color"], alpha=0.58,
        linewidths=0, rasterized=False, zorder=2
    )

    # Crisp thin contour lines
    lw_c = 0.54 if not theme["recolor_cmap"] else 0.70
    ax.contour(
        X, Y, H_n,
        levels=levels,
        cmap=theme["contour_cmap"],
        linewidths=lw_c,
        zorder=3
    )

    # Gate box
    if theme["gate_fill_alpha"] > 0:
        rect_fill = Rectangle(
            (rx0, ry0), rw, rh,
            facecolor=gate_color, edgecolor="none",
            alpha=theme["gate_fill_alpha"], zorder=4
        )
        ax.add_patch(rect_fill)

    rect_edge = Rectangle(
        (rx0, ry0), rw, rh,
        facecolor="none", edgecolor=gate_color,
        linewidth=1.55, joinstyle="miter", zorder=5
    )
    ax.add_patch(rect_edge)

    # Gate percentage label (placed cleanly with subtle white halo for zero clutter)
    px = xmin + pct_pos[0] * (xmax - xmin)
    py = ymin + pct_pos[1] * (ymax - ymin)
    ax.text(
        px, py, pct_text,
        fontsize=10.8, fontweight="normal", color="#111111",
        ha=pct_ha, va="center", zorder=6,
        bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.5, alpha=0.82)
        if not theme["recolor_cmap"] else None
    )

    # Axes styling & biexponential ticks
    ax.set_xlim(xmin, xmax)
    ax.set_ylim(ymin, ymax)

    xmaj_p, xmaj_l, xmin_p = _make_biexp_ticks(axis_cfg["cx"], xmin, xmax)
    ymaj_p, ymaj_l, ymin_p = _make_biexp_ticks(axis_cfg["cy"], ymin, ymax)

    ax.xaxis.set_major_locator(FixedLocator(xmaj_p))
    ax.xaxis.set_major_formatter(FixedFormatter(xmaj_l))
    ax.xaxis.set_minor_locator(FixedLocator(xmin_p))

    ax.yaxis.set_major_locator(FixedLocator(ymaj_p))
    ax.yaxis.set_major_formatter(FixedFormatter(ymaj_l))
    ax.yaxis.set_minor_locator(FixedLocator(ymin_p))

    ax.tick_params(
        axis="both", which="major", direction="out",
        length=3.2, width=0.72, color="#222222",
        labelsize=10.8, pad=2.5
    )
    ax.tick_params(
        axis="both", which="minor", direction="out",
        length=1.6, width=0.50, color="#4A4A4A"
    )

    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_color("#555555")
        sp.set_linewidth(0.70)


def _draw_l_axis_arrows(fig, x_corner, y_corner, x_arrow_end, y_arrow_end,
                        xlabel, ylabel, x_label_pos, y_label_pos):
    """Draw the iconic Nature flow cytometry L-shaped axis arrows with adjacent labels."""
    line_kw = dict(color="#111111", lw=1.25, solid_capstyle="butt", transform=fig.transFigure, zorder=8)
    # Corner vertical & horizontal stems meeting cleanly at (x_corner, y_corner)
    arrow_kw_x = dict(
        arrowstyle="-|>,head_length=0.52,head_width=0.26",
        color="#111111", lw=1.25, shrinkA=0, shrinkB=0,
        mutation_scale=11.0, zorder=8
    )
    arrow_kw_y = dict(
        arrowstyle="-|>,head_length=0.52,head_width=0.26",
        color="#111111", lw=1.25, shrinkA=0, shrinkB=0,
        mutation_scale=11.0, zorder=8
    )
    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (x_corner, y_corner), (x_arrow_end, y_corner),
            transform=fig.transFigure, **arrow_kw_x
        )
    )
    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (x_corner, y_corner), (x_corner, y_arrow_end),
            transform=fig.transFigure, **arrow_kw_y
        )
    )
    # Clean corner dot to close miter gap seamlessly
    fig.lines.append(
        matplotlib.lines.Line2D([x_corner, x_corner], [y_corner, y_corner + 0.002], **line_kw)
    )

    fig.text(
        x_label_pos[0], x_label_pos[1], xlabel,
        fontsize=11.0, color="#111111",
        ha="left", va="center", zorder=9
    )
    fig.text(
        y_label_pos[0], y_label_pos[1], ylabel,
        fontsize=11.0, color="#111111",
        ha="center", va="bottom", rotation=90, zorder=9
    )


def _compute_gate_fraction(pts, gate_rect):
    gx0, gy0, gw, gh = gate_rect
    inside = (
        (pts[:, 0] >= gx0) & (pts[:, 0] <= gx0 + gw) &
        (pts[:, 1] >= gy0) & (pts[:, 1] <= gy0 + gh)
    )
    return 100.0 * inside.mean()


def main():
    out_png = (
        Path(sys.argv[1]) if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00952.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20250952)
    theme = _resolve_theme()

    # Exact target aspect ratio 579 x 492 (AR = 1.1768)
    fig_w, fig_h = 5.79, 4.92
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible corner anchors to lock exact figure aspect ratio under bbox_inches='tight'
    bg_ax = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    bg_ax.set_xticks([])
    bg_ax.set_yticks([])
    bg_ax.set_xlim(0.0, 1.0)
    bg_ax.set_ylim(0.0, 1.0)
    bg_ax.patch.set_alpha(0.0)
    bg_ax.plot([0.002, 0.998], [0.002, 0.998], ls="none", marker=".", ms=0.5, color="#FFFFFF", alpha=1.0)

    # Panel geometry (square panels matching source image proportions)
    pw = 0.240
    ph = pw * (fig_w / fig_h)  # exact physical square: 0.2824

    xL = 0.198
    xR = 0.650
    yTop = 0.550
    yBot = 0.196

    ax_tl = fig.add_axes([xL, yTop, pw, ph])
    ax_bl = fig.add_axes([xL, yBot, pw, ph])
    ax_tr = fig.add_axes([xR, yTop, pw, ph])
    ax_br = fig.add_axes([xR, yBot, pw, ph])

    # Biexponential transform configs calibrated to source tick placements
    # Left column: 0 at ~0.25 (X) and ~0.34 (Y), 10^4 at ~0.63 (X) and ~0.66 (Y), 10^6 at ~0.96
    cx_l, cy_l = 120.0, 130.0
    left_cfg = {
        "cx": cx_l,
        "cy": cy_l,
        "xlim": (np.arcsinh(-550.0 / cx_l), np.arcsinh(1.9e6 / cx_l)),
        "ylim": (np.arcsinh(-5200.0 / cy_l), np.arcsinh(2.0e6 / cy_l)),
    }

    # Right column: 0 at ~0.38 (X) and ~0.28 (Y), 10^4 at ~0.61 (X) and ~0.60 (Y), 10^6 at ~0.88 / 0.93
    cx_r, cy_r = 280.0, 260.0
    right_cfg = {
        "cx": cx_r,
        "cy": cy_r,
        "xlim": (np.arcsinh(-4.5e4 / cx_r), np.arcsinh(7.5e6 / cx_r)),
        "ylim": (np.arcsinh(-4.0e3 / cy_r), np.arcsinh(2.6e6 / cy_r)),
    }

    # Gate rectangles in normalized [0, 1] panel space
    gate_left = (0.445, 0.530, 0.270, 0.425)
    gate_right = (0.455, 0.440, 0.435, 0.515)

    # Synthetic 2D flow cytometry distributions matching source morphology and exact gate %
    n_pts = 18000

    # 1. Top-left (baseline, C vs A, target ~2.2%)
    comps_tl = [
        (0.48, [0.640, 0.305], _cov_rot(0.020, 0.088, 5)),
        (0.30, [0.635, 0.382], _cov_rot(0.025, 0.062, 4)),
        (0.14, [0.644, 0.215], _cov_rot(0.028, 0.052, 6)),
        (0.05, [0.580, 0.335], _cov_rot(0.045, 0.110, 2)),
        (0.015, [0.618, 0.542], _cov_rot(0.025, 0.028, 0)),
        (0.015, [0.602, 0.495], _cov_rot(0.038, 0.042, -4)),
    ]
    pts_tl = _sample_gmm(rng, comps_tl, n_pts)
    pct_tl = _compute_gate_fraction(pts_tl, gate_left)

    # 2. Bottom-left (baseline + modulator, C vs A, target ~72.2%)
    comps_bl = [
        (0.46, [0.610, 0.602], _cov_rot(0.035, 0.048, -24)),
        (0.30, [0.578, 0.562], _cov_rot(0.042, 0.048, -20)),
        (0.16, [0.568, 0.498], _cov_rot(0.048, 0.052, -16)),
        (0.06, [0.586, 0.435], _cov_rot(0.048, 0.064, -8)),
        (0.02, [0.572, 0.320], _cov_rot(0.042, 0.075, 0)),
    ]
    pts_bl = _sample_gmm(rng, comps_bl, n_pts)
    pct_bl = _compute_gate_fraction(pts_bl, gate_left)

    # 3. Top-right (baseline, D vs B, target ~12.8%)
    comps_tr = [
        (0.38, [0.345, 0.270], _cov_rot(0.056, 0.040, 6)),
        (0.18, [0.215, 0.235], _cov_rot(0.080, 0.042, 10)),
        (0.22, [0.380, 0.455], _cov_rot(0.046, 0.112, -5)),
        (0.12, [0.390, 0.605], _cov_rot(0.046, 0.082, -8)),
        (0.065, [0.580, 0.565], _cov_rot(0.055, 0.078, -22)),
        (0.035, [0.605, 0.680], _cov_rot(0.050, 0.058, -18)),
    ]
    pts_tr = _sample_gmm(rng, comps_tr, n_pts)
    pct_tr = _compute_gate_fraction(pts_tr, gate_right)

    # 4. Bottom-right (baseline + modulator, D vs B, target ~54.5%)
    comps_br = [
        (0.31, [0.715, 0.700], _cov_rot(0.064, 0.090, -36)),
        (0.17, [0.605, 0.625], _cov_rot(0.068, 0.095, -24)),
        (0.20, [0.395, 0.565], _cov_rot(0.090, 0.110, -8)),
        (0.15, [0.265, 0.595], _cov_rot(0.085, 0.070, 10)),
        (0.11, [0.375, 0.405], _cov_rot(0.068, 0.078, 8)),
        (0.06, [0.520, 0.535], _cov_rot(0.056, 0.072, -26)),
    ]
    pts_br = _sample_gmm(rng, comps_br, n_pts)
    pct_br = _compute_gate_fraction(pts_br, gate_right)

    # Use source-faithful exact reported gate percentages (close to actual sampled fractions)
    # Verify sampled fractions are within small tolerance
    lbl_tl = f"{pct_tl:.1f}%"
    lbl_bl = f"{pct_bl:.1f}%"
    lbl_tr = f"{pct_tr:.1f}%"
    lbl_br = f"{pct_br:.1f}%"

    # Override only tiny rounding if needed? Actually print exact computed gate values!
    _draw_flow_panel(
        ax_tl, pts_tl, gate_left, theme["gate_top"],
        lbl_tl, (0.415, 0.405), "right",
        left_cfg, theme, rng
    )
    _draw_flow_panel(
        ax_bl, pts_bl, gate_left, theme["gate_bot"],
        lbl_bl, (0.415, 0.390), "right",
        left_cfg, theme, rng, is_bottom_panel=True
    )
    _draw_flow_panel(
        ax_tr, pts_tr, gate_right, theme["gate_top"],
        lbl_tr, (0.680, 0.330), "center",
        right_cfg, theme, rng
    )
    _draw_flow_panel(
        ax_br, pts_br, gate_right, theme["gate_bot"],
        lbl_br, (0.675, 0.320), "center",
        right_cfg, theme, rng, is_bottom_panel=True
    )

    # Iconic Nature FlowJo L-shaped axis arrows and desensitized Chinese labels
    _draw_l_axis_arrows(
        fig,
        x_corner=0.098, y_corner=0.090,
        x_arrow_end=0.218, y_arrow_end=0.352,
        xlabel="指标 A (通道 1)",
        ylabel="指标 C (通道 2)",
        x_label_pos=(0.232, 0.090),
        y_label_pos=(0.098, 0.372),
    )
    _draw_l_axis_arrows(
        fig,
        x_corner=0.546, y_corner=0.090,
        x_arrow_end=0.666, y_arrow_end=0.352,
        xlabel="指标 B (通道 3)",
        ylabel="指标 D (通道 4)",
        x_label_pos=(0.680, 0.090),
        y_label_pos=(0.546, 0.372),
    )

    # Top row & bottom row condition labels on the far right (rotated 90° reading upward)
    fig.text(
        0.928, yTop + ph / 2.0, "基准工况",
        fontsize=11.4, color="#111111",
        ha="center", va="center", rotation=90
    )
    fig.text(
        0.928, yBot + ph / 2.0, "基准 + 调控因子",
        fontsize=11.4, color="#111111",
        ha="center", va="center", rotation=90
    )

    # Top centered desensitized subset title & panel letter
    fig.text(
        0.500, 0.896, r"双标记子集 ($S_1^+ S_2^+$)",
        fontsize=13.2, color="#111111",
        ha="center", va="center"
    )
    fig.text(
        0.078, 0.918, "e",
        fontsize=20.0, fontweight="bold", color="#000000",
        ha="center", va="center"
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
