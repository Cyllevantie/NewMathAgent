import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
from matplotlib.ticker import FixedLocator, NullFormatter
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


def _is_recolor_mode() -> bool:
    return any(
        bool(os.environ.get(k, "").strip())
        for k in ("NMA_FIG_PALETTE", "NMA_FIG_CUSTOM_COLORS", "NMA_FIG_CMAP")
    )


def _sample_gmm(rng: np.random.Generator, components, bounds):
    """Sample 2D points from a list of (weight, mean, cov) tuples and clip softly."""
    pts = []
    for w, mean, cov in components:
        n = int(round(w))
        if n <= 0:
            continue
        c = rng.multivariate_normal(mean=mean, cov=cov, size=n)
        pts.append(c)
    if not pts:
        return np.empty((0, 2))
    arr = np.vstack(pts)
    x0, x1, y0, y1 = bounds
    mask = (arr[:, 0] >= x0) & (arr[:, 0] <= x1) & (arr[:, 1] >= y0) & (arr[:, 1] <= y1)
    return arr[mask]


def _make_density_grid(points: np.ndarray, bounds, bins: int = 180, sigma: float = 2.6):
    x0, x1, y0, y1 = bounds
    H, xe, ye = np.histogram2d(
        points[:, 0], points[:, 1], bins=bins, range=[[x0, x1], [y0, y1]]
    )
    H = gaussian_filter(H.T, sigma=sigma)
    xc = 0.5 * (xe[:-1] + xe[1:])
    yc = 0.5 * (ye[:-1] + ye[1:])
    return xc, yc, H


def _pick_outlier_points(
    points: np.ndarray,
    xc: np.ndarray,
    yc: np.ndarray,
    H: np.ndarray,
    threshold: float,
    rng: np.random.Generator,
    max_pts: int = 2400,
):
    """Select points that fall outside (below) the lowest density contour."""
    if len(points) == 0:
        return points
    x0, x1 = xc[0], xc[-1]
    y0, y1 = yc[0], yc[-1]
    nx, ny = len(xc), len(yc)
    ix = np.clip(((points[:, 0] - x0) / (x1 - x0) * (nx - 1)).astype(int), 0, nx - 1)
    iy = np.clip(((points[:, 1] - y0) / (y1 - y0) * (ny - 1)).astype(int), 0, ny - 1)
    dens = H[iy, ix]
    out = points[dens <= threshold]
    if len(out) > max_pts:
        idx = rng.choice(len(out), size=max_pts, replace=False)
        out = out[idx]
    return out


def _draw_flow_panel(
    ax,
    points: np.ndarray,
    extra_scatter: np.ndarray,
    bounds,
    levels_frac,
    contour_color: str,
    dot_color: str,
    recolor_on: bool,
    cmap_obj,
    sigma: float = 2.6,
    bins: int = 180,
    max_outliers: int = 2200,
    dot_size: float = 1.9,
    contour_lw: float = 0.85,
    rng=None,
):
    xc, yc, H = _make_density_grid(points, bounds, bins=bins, sigma=sigma)
    hmax = float(H.max())
    if hmax <= 0:
        return
    levels = [hmax * f for f in levels_frac]

    if recolor_on:
        fill_levels = [levels[0] * 0.65] + levels + [hmax * 1.05]
        ax.contourf(
            xc,
            yc,
            H,
            levels=fill_levels,
            cmap=cmap_obj,
            alpha=0.68,
            zorder=1,
        )
        ax.contour(
            xc,
            yc,
            H,
            levels=levels,
            colors=[contour_color],
            linewidths=contour_lw,
            zorder=2,
        )
    else:
        # Solid white halo inside the lowest contour so density rings stay crisp
        ax.contourf(
            xc,
            yc,
            H,
            levels=[levels[0], hmax * 1.05],
            colors=["#FFFFFF"],
            zorder=1,
        )
        ax.contour(
            xc,
            yc,
            H,
            levels=levels,
            colors=[contour_color],
            linewidths=contour_lw,
            zorder=2,
        )

    out_pts = _pick_outlier_points(
        points, xc, yc, H, threshold=levels[0], rng=rng, max_pts=max_outliers
    )
    if len(extra_scatter) > 0:
        all_dots = np.vstack([out_pts, extra_scatter]) if len(out_pts) > 0 else extra_scatter
    else:
        all_dots = out_pts

    if len(all_dots) > 0:
        ax.scatter(
            all_dots[:, 0],
            all_dots[:, 1],
            s=dot_size,
            marker="s",
            c=dot_color,
            edgecolors="none",
            linewidths=0,
            alpha=1.0 if not recolor_on else 0.88,
            zorder=1.5,
            rasterized=True,
        )


def _biexp_minor_ticks_x():
    """Return minor tick positions in normalized [0, 1] space matching FlowJo biexponential X."""
    # Major ticks: -1e4 -> 0.16, 0 -> 0.31, 1e4 -> 0.47, 1e5 -> 0.65, 1e6 -> 0.82, 1e7 -> 0.99
    ticks = []
    # Negative linear region: -8e3..-2e3
    for v in np.linspace(0.16, 0.31, 6)[1:-1]:
        ticks.append(v)
    # Positive linear region: 2e3..8e3
    for v in np.linspace(0.31, 0.47, 6)[1:-1]:
        ticks.append(v)
    # Log decades: 1e4->1e5, 1e5->1e6, 1e6->1e7
    dec_edges = [(0.47, 0.65), (0.65, 0.82), (0.82, 0.99)]
    for a, b in dec_edges:
        for k in range(2, 10):
            ticks.append(a + (b - a) * np.log10(k))
    # One small edge tick below -1e4
    ticks.append(0.10)
    return ticks


def _biexp_minor_ticks_y():
    """Return minor tick positions in normalized [0, 1] space matching FlowJo biexponential Y."""
    # Major ticks: 0 -> 0.17, 1e4 -> 0.38, 1e5 -> 0.60, 1e6 -> 0.82
    ticks = []
    # Sub-zero minor ticks
    for v in [0.05, 0.09, 0.13]:
        ticks.append(v)
    # 0 -> 1e4 linear/quasi-log transition ticks
    for v in np.linspace(0.17, 0.38, 6)[1:-1]:
        ticks.append(v)
    # 1e4 -> 1e5 and 1e5 -> 1e6 log minor ticks
    for a, b in [(0.38, 0.60), (0.60, 0.82)]:
        for k in range(2, 10):
            ticks.append(a + (b - a) * np.log10(k))
    # Above 1e6
    for k in [2, 3]:
        val = 0.82 + 0.22 * np.log10(k)
        if val < 0.99:
            ticks.append(val)
    return ticks


def _draw_gate(ax, vertices, edgecolor, linewidth=0.9, fill_color=None, fill_alpha=0.0, zorder=4):
    if fill_color is not None and fill_alpha > 0:
        poly_fill = Polygon(
            vertices,
            closed=True,
            facecolor=fill_color,
            edgecolor="none",
            alpha=fill_alpha,
            zorder=0.6,
        )
        ax.add_patch(poly_fill)
    poly = Polygon(
        vertices,
        closed=True,
        facecolor="none",
        edgecolor=edgecolor,
        linewidth=linewidth,
        joinstyle="miter",
        zorder=zorder,
    )
    ax.add_patch(poly)


def _label_box(ax, x, y, text, color, fontsize=10.5, ha="center", va="center", weight="normal", box_bg="#F0F0F0", box_alpha=0.82, pad=0.10):
    ax.text(
        x,
        y,
        text,
        color=color,
        fontsize=fontsize,
        ha=ha,
        va=va,
        fontweight=weight,
        zorder=6,
        bbox=dict(
            facecolor=box_bg,
            edgecolor="none",
            alpha=box_alpha,
            pad=pad * 8.0,
            boxstyle="square,pad=0.12",
        ),
    )


def main():
    rng = np.random.default_rng(20261225)
    recolor_on = _is_recolor_mode()

    if recolor_on:
        pal = list(get_palette("auto"))
        if len(pal) < 6:
            pal = (pal * 6)[:6]
        red_col = pal[0]
        blue_col = pal[1]
        gray_txt_col = pal[2]
        contour_col = pal[3] if len(pal) > 3 else pal[0]
        dot_col = pal[4] if len(pal) > 4 else pal[1]
        gate_col = pal[0]
        cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
        if cmap_name:
            cmap_obj = plt.get_cmap(cmap_name)
        else:
            from matplotlib.colors import LinearSegmentedColormap

            cmap_obj = LinearSegmentedColormap.from_list(
                "recolor_seq", ["#F4F6FA", pal[2], pal[1], pal[0]]
            )
    else:
        red_col = "#ED1C1C"
        blue_col = "#2E62B6"
        gray_txt_col = "#707070"
        contour_col = "#000000"
        dot_col = "#000000"
        gate_col = "#111111"
        cmap_obj = None

    # Panel aspect ratio matches reference 1210x956 (AR = 1.266)
    fig = plt.figure(figsize=(10.0, 7.90), facecolor="#FFFFFF")

    # Precise layout coordinates matching original 2x3 grid
    pw = 0.258
    gap_x = 0.032
    x_starts = [0.118, 0.118 + pw + gap_x, 0.118 + 2 * (pw + gap_x)]
    ph = pw * (10.0 / 7.90) * 0.965  # near-square boxes (~1.03:1 width:height)

    y_bot_j = 0.575
    y_bot_m = 0.075

    titles = ["全量捕获", "标准转运", "局部截取"]

    # Panel letters matching original layout
    fig.text(0.048, y_bot_j + ph + 0.040, "j", fontsize=17, fontweight="bold", ha="left", va="bottom", color="#000000")
    fig.text(0.048, y_bot_m + ph + 0.036, "m", fontsize=17, fontweight="bold", ha="left", va="bottom", color="#000000")

    # =========================================================================
    # ROW j: Biexponential Flow Scatter + Contour Plots
    # =========================================================================
    j_bounds = (0.0, 1.0, 0.0, 1.0)

    # Gate definitions in normalized [0, 1] x [0, 1] coordinates
    gate_j_top = [
        (0.16, 0.32),
        (0.49, 0.35),
        (0.955, 0.93),
        (0.90, 0.945),
        (0.145, 0.955),
    ]
    gate_j_le = [
        (0.515, 0.35),
        (0.84, 0.375),
        (0.985, 0.92),
        (0.965, 0.925),
    ]
    gate_j_alt = [
        (0.145, 0.065),
        (0.465, 0.04),
        (0.505, 0.335),
        (0.195, 0.305),
        (0.145, 0.16),
    ]
    gate_j_br = [
        (0.515, 0.04),
        (0.85, 0.038),
        (0.965, 0.355),
        (0.525, 0.332),
    ]

    # Synthetic data for Row j (3 conditions)
    # 1) 全量捕获 (main diagonal cloud + upper tail + modest Alt lobe)
    j1_comps = [
        (5200, [0.610, 0.230], [[0.0056, 0.0024], [0.0024, 0.0036]]),
        (2800, [0.555, 0.190], [[0.0042, 0.0014], [0.0014, 0.0022]]),
        (1900, [0.670, 0.285], [[0.0032, 0.0015], [0.0015, 0.0028]]),
        (1450, [0.355, 0.165], [[0.0040, 0.0005], [0.0005, 0.0018]]),
        (850, [0.750, 0.435], [[0.0042, 0.0030], [0.0030, 0.0056]]),
        (380, [0.795, 0.545], [[0.0026, 0.0015], [0.0015, 0.0038]]),
    ]
    j1_extra = np.vstack([
        rng.multivariate_normal([0.81, 0.58], [[0.0026, 0.0016], [0.0016, 0.0042]], 220),
        rng.multivariate_normal([0.64, 0.39], [[0.0082, 0.0028], [0.0028, 0.0048]], 190),
        rng.uniform([0.22, 0.36], [0.85, 0.78], size=(28, 2)),
    ])

    # 2) 标准转运 (similar diagonal ridge, slightly narrower Alt, clear tail)
    j2_comps = [
        (5400, [0.610, 0.238], [[0.0054, 0.0026], [0.0026, 0.0038]]),
        (2600, [0.545, 0.192], [[0.0040, 0.0012], [0.0012, 0.0020]]),
        (1900, [0.680, 0.300], [[0.0030, 0.0015], [0.0015, 0.0028]]),
        (1250, [0.340, 0.162], [[0.0036, 0.0004], [0.0004, 0.0016]]),
        (920, [0.765, 0.455], [[0.0038, 0.0026], [0.0026, 0.0054]]),
        (360, [0.810, 0.575], [[0.0022, 0.0014], [0.0014, 0.0034]]),
    ]
    j2_extra = np.vstack([
        rng.multivariate_normal([0.81, 0.60], [[0.0022, 0.0013], [0.0013, 0.0038]], 195),
        rng.multivariate_normal([0.66, 0.43], [[0.0055, 0.0020], [0.0020, 0.0044]], 155),
        rng.uniform([0.22, 0.36], [0.84, 0.78], size=(24, 2)),
    ])

    # 3) 局部截取 (strong dense Alt peak, smaller right cluster, sparse upper tail)
    j3_comps = [
        (5200, [0.360, 0.172], [[0.0028, 0.0004], [0.0004, 0.0018]]),
        (2200, [0.382, 0.186], [[0.0017, 0.0002], [0.0002, 0.0011]]),
        (3800, [0.585, 0.222], [[0.0038, 0.0012], [0.0012, 0.0024]]),
        (1400, [0.648, 0.262], [[0.0022, 0.0010], [0.0010, 0.0018]]),
        (220, [0.715, 0.415], [[0.0048, 0.0022], [0.0022, 0.0062]]),
    ]
    j3_extra = np.vstack([
        rng.multivariate_normal([0.70, 0.47], [[0.0042, 0.0018], [0.0018, 0.0065]], 125),
        rng.uniform([0.22, 0.36], [0.80, 0.76], size=(22, 2)),
    ])

    j_specs = [
        {
            "comps": j1_comps,
            "extra": j1_extra,
            "top_pct": "1.50",
            "le_pct": "16.2",
            "le_name": "高态",
            "alt_pct": "15.8",
            "alt_name": "亚态",
            "br_pct": "63.6",
            "levels": [0.045, 0.095, 0.17, 0.28, 0.43, 0.60, 0.78],
            "max_out": 2000,
        },
        {
            "comps": j2_comps,
            "extra": j2_extra,
            "top_pct": "1.42",
            "le_pct": "17.4",
            "le_name": None,
            "alt_pct": "16.3",
            "alt_name": None,
            "br_pct": "61.2",
            "levels": [0.045, 0.095, 0.17, 0.28, 0.43, 0.60, 0.78],
            "max_out": 1850,
        },
        {
            "comps": j3_comps,
            "extra": j3_extra,
            "top_pct": "4.84",
            "le_pct": "4.08",
            "le_name": None,
            "alt_pct": "47.5",
            "alt_name": None,
            "br_pct": "39.7",
            "levels": [0.05, 0.105, 0.185, 0.30, 0.45, 0.62, 0.80],
            "max_out": 1200,
        },
    ]

    x_major = [0.16, 0.31, 0.47, 0.65, 0.99]
    x_labels = [r"$-10^4$", "0", r"$10^4$", r"$10^5$", r"$10^7$"]
    y_major = [0.17, 0.38, 0.60, 0.82]
    y_labels = ["0", r"$10^4$", r"$10^5$", r"$10^6$"]

    for col_idx, spec in enumerate(j_specs):
        ax = fig.add_axes([x_starts[col_idx], y_bot_j, pw, ph])
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(0.0, 1.0)

        pts = _sample_gmm(rng, spec["comps"], (0.08, 0.96, 0.05, 0.92))
        extra = spec["extra"]
        em = (extra[:, 0] >= 0.08) & (extra[:, 0] <= 0.96) & (extra[:, 1] >= 0.05) & (extra[:, 1] <= 0.92)
        extra = extra[em]

        _draw_flow_panel(
            ax,
            pts,
            extra,
            j_bounds,
            levels_frac=spec["levels"],
            contour_color=contour_col,
            dot_color=dot_col,
            recolor_on=recolor_on,
            cmap_obj=cmap_obj,
            sigma=2.7,
            bins=170,
            max_outliers=spec["max_out"],
            dot_size=4.6,
            contour_lw=1.18,
            rng=rng,
        )

        # Gates
        _draw_gate(ax, gate_j_top, gate_col, linewidth=0.95)
        _draw_gate(ax, gate_j_le, gate_col, linewidth=0.95, fill_color=blue_col if recolor_on else None, fill_alpha=0.10 if recolor_on else 0.0)
        _draw_gate(ax, gate_j_br, gate_col, linewidth=0.95)
        _draw_gate(ax, gate_j_alt, red_col, linewidth=2.85, fill_color=red_col if recolor_on else None, fill_alpha=0.14 if recolor_on else 0.0, zorder=5)

        # Labels (with light background boxes like FlowJo, avoiding overlaps)
        _label_box(ax, 0.275, 0.87, spec["top_pct"], gray_txt_col, fontsize=11.0, box_bg="#FFFFFF", box_alpha=0.75)
        if spec["le_name"]:
            _label_box(ax, 0.885, 0.675, spec["le_name"], blue_col, fontsize=10.5, box_bg="#F2F2F2", box_alpha=0.88)
        _label_box(ax, 0.855, 0.455, spec["le_pct"], blue_col, fontsize=11.0, box_bg="#F2F2F2", box_alpha=0.88)

        if spec["alt_name"]:
            _label_box(ax, 0.275, 0.220, spec["alt_pct"], red_col, fontsize=11.0, box_bg="#F2F2F2", box_alpha=0.88)
            _label_box(ax, 0.275, 0.118, spec["alt_name"], red_col, fontsize=10.5, box_bg="#F2F2F2", box_alpha=0.88)
        else:
            _label_box(ax, 0.275, 0.155, spec["alt_pct"], red_col, fontsize=11.0, box_bg="#F2F2F2", box_alpha=0.88)

        _label_box(ax, 0.725, 0.115, spec["br_pct"], gray_txt_col, fontsize=11.0, box_bg="#F2F2F2", box_alpha=0.85)

        # Ticks and spines
        ax.xaxis.set_major_locator(FixedLocator(x_major))
        ax.xaxis.set_major_formatter(plt.FixedFormatter(x_labels))
        ax.xaxis.set_minor_locator(FixedLocator(_biexp_minor_ticks_x()))
        ax.xaxis.set_minor_formatter(NullFormatter())

        ax.yaxis.set_major_locator(FixedLocator(y_major))
        if col_idx == 0:
            ax.yaxis.set_major_formatter(plt.FixedFormatter(y_labels))
            ax.set_ylabel("信号通道 Y1", fontsize=12.5, labelpad=8, color="#000000")
        else:
            ax.yaxis.set_major_formatter(NullFormatter())
        ax.yaxis.set_minor_locator(FixedLocator(_biexp_minor_ticks_y()))
        ax.yaxis.set_minor_formatter(NullFormatter())

        ax.tick_params(axis="both", which="major", length=4.5, width=0.85, color="#000000", labelsize=11.5, pad=4)
        ax.tick_params(axis="both", which="minor", length=2.4, width=0.65, color="#000000")
        ax.set_xlabel("信号通道 X1", fontsize=12.5, labelpad=7, color="#000000")
        ax.set_title(titles[col_idx], fontsize=13.0, pad=9, color="#000000")

        for sp in ax.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#000000")

    # =========================================================================
    # ROW m: Linear [0, 115] Scatter + Contour Plots
    # =========================================================================
    m_bounds = (0.0, 115.0, 0.0, 115.0)

    # Gate polygons matching original Row m
    gate_m_lyso = [
        (0.0, 72.0),
        (22.0, 104.0),
        (54.0, 109.0),
        (72.0, 103.0),
        (73.0, 50.0),
        (65.0, 30.0),
        (17.0, 30.0),
        (0.0, 52.0),
    ]
    gate_m_le = [
        (72.5, 103.5),
        (77.0, 109.5),
        (113.0, 110.0),
        (113.0, 62.0),
        (95.0, 55.0),
        (79.0, 58.0),
        (73.5, 73.0),
    ]
    gate_m_mid = [
        (82.0, 48.0),
        (96.0, 55.0),
        (112.0, 62.0),
        (108.0, 37.0),
        (94.0, 31.0),
        (82.0, 38.0),
    ]
    gate_m_em = [
        (82.0, 31.0),
        (107.0, 36.5),
        (108.0, 12.0),
        (86.0, 4.5),
        (76.0, 18.0),
    ]
    gate_m_r = [
        (66.5, 14.5),
        (76.0, 17.5),
        (85.0, 8.5),
        (76.0, 1.0),
        (66.0, 2.0),
    ]
    gate_m_alt = [
        (12.0, 29.5),
        (64.5, 29.0),
        (67.0, 15.0),
        (62.5, 1.0),
        (26.0, 1.0),
        (16.0, 8.0),
    ]

    # 1) 全量捕获 (dense rich cloud in Lysosome, strong vertical oval in LE, mid-right spot, Alt lobe)
    m1_comps = [
        (2500, [48.0, 86.0], [[160.0, 18.0], [18.0, 75.0]]),
        (1800, [30.0, 68.0], [[130.0, -10.0], [-10.0, 120.0]]),
        (2200, [43.0, 52.0], [[120.0, -20.0], [-20.0, 110.0]]),
        (1100, [20.0, 58.0], [[45.0, 8.0], [8.0, 70.0]]),
        (1100, [56.0, 68.0], [[80.0, 15.0], [15.0, 110.0]]),
        (1450, [37.0, 16.0], [[95.0, -8.0], [-8.0, 42.0]]),
        (600, [46.0, 32.0], [[65.0, 10.0], [10.0, 40.0]]),
        (1400, [88.5, 81.0], [[14.0, 0.5], [0.5, 82.0]]),
        (360, [96.0, 48.0], [[18.0, 4.0], [4.0, 24.0]]),
    ]
    m1_extra = np.vstack([
        rng.multivariate_normal([78.0, 32.0], [[55.0, -10.0], [-10.0, 80.0]], 260),
        rng.multivariate_normal([89.0, 20.0], [[38.0, 4.0], [4.0, 28.0]], 40),
        rng.multivariate_normal([72.0, 9.0], [[8.0, 0.0], [0.0, 6.0]], 24),
        rng.multivariate_normal([68.0, 88.0], [[28.0, 10.0], [10.0, 45.0]], 90),
    ])

    # 2) 标准转运 (strong upper peak + central lobe + clean vertical LE oval + Alt lobe)
    m2_comps = [
        (2600, [54.0, 88.0], [[110.0, -8.0], [-8.0, 72.0]]),
        (2100, [38.0, 56.0], [[105.0, -12.0], [-12.0, 140.0]]),
        (1500, [20.0, 59.0], [[36.0, 5.0], [5.0, 72.0]]),
        (1500, [55.0, 62.0], [[75.0, 10.0], [10.0, 110.0]]),
        (1350, [36.0, 16.0], [[82.0, -6.0], [-6.0, 38.0]]),
        (650, [48.0, 33.0], [[75.0, 10.0], [10.0, 45.0]]),
        (1250, [89.5, 81.5], [[11.0, 0.0], [0.0, 70.0]]),
        (400, [96.5, 47.0], [[16.0, 3.0], [3.0, 22.0]]),
    ]
    m2_extra = np.vstack([
        rng.multivariate_normal([76.0, 36.0], [[52.0, -10.0], [-10.0, 75.0]], 230),
        rng.multivariate_normal([72.0, 9.0], [[7.0, 0.0], [0.0, 5.0]], 22),
        rng.multivariate_normal([68.0, 90.0], [[26.0, 8.0], [8.0, 40.0]], 75),
    ])

    # 3) 局部截取 (sparse top, empty LE, heavy bottom Alt + adjacent ridge at (65, 29))
    m3_comps = [
        (3600, [37.0, 16.0], [[72.0, -4.0], [-4.0, 42.0]]),
        (1600, [38.0, 15.0], [[38.0, 2.0], [2.0, 22.0]]),
        (2900, [66.0, 28.0], [[62.0, 22.0], [22.0, 48.0]]),
        (1500, [52.0, 34.0], [[115.0, -10.0], [-10.0, 68.0]]),
        (950, [31.0, 37.0], [[95.0, 8.0], [8.0, 75.0]]),
        (360, [94.5, 43.0], [[14.0, 3.0], [3.0, 20.0]]),
        (180, [2.0, 58.0], [[4.5, 0.0], [0.0, 12.0]]),
    ]
    m3_extra = np.vstack([
        rng.multivariate_normal([45.0, 75.0], [[190.0, 10.0], [10.0, 155.0]], 220),
        rng.multivariate_normal([84.0, 70.0], [[55.0, 10.0], [10.0, 85.0]], 55),
        rng.multivariate_normal([73.0, 8.5], [[7.0, 0.0], [0.0, 5.0]], 20),
        rng.uniform([15.0, 52.0], [98.0, 98.0], size=(90, 2)),
    ])

    m_specs = [
        {
            "comps": m1_comps,
            "extra": m1_extra,
            "show_names": True,
            "le_pct": "12.4",
            "alt_pct": "14.9",
            "levels": [0.065, 0.13, 0.22, 0.34, 0.48, 0.64, 0.80, 0.92],
            "max_out": 2000,
        },
        {
            "comps": m2_comps,
            "extra": m2_extra,
            "show_names": False,
            "le_pct": "11.9",
            "alt_pct": "14.4",
            "levels": [0.065, 0.13, 0.22, 0.34, 0.48, 0.64, 0.80, 0.92],
            "max_out": 1900,
        },
        {
            "comps": m3_comps,
            "extra": m3_extra,
            "show_names": False,
            "le_pct": "1.95",
            "alt_pct": "37.4",
            "levels": [0.055, 0.115, 0.20, 0.32, 0.46, 0.62, 0.78, 0.91],
            "max_out": 1200,
        },
    ]

    m_ticks = [0, 20, 40, 60, 80, 100]

    for col_idx, spec in enumerate(m_specs):
        ax = fig.add_axes([x_starts[col_idx], y_bot_m, pw, ph])
        ax.set_facecolor("#FFFFFF")
        ax.set_xlim(0.0, 115.0)
        ax.set_ylim(0.0, 115.0)

        pts = _sample_gmm(rng, spec["comps"], (0.5, 113.5, 1.0, 112.0))
        extra = spec["extra"]
        em = (extra[:, 0] >= 0.5) & (extra[:, 0] <= 113.5) & (extra[:, 1] >= 1.0) & (extra[:, 1] <= 112.0)
        extra = extra[em]

        _draw_flow_panel(
            ax,
            pts,
            extra,
            m_bounds,
            levels_frac=spec["levels"],
            contour_color=contour_col,
            dot_color=dot_col,
            recolor_on=recolor_on,
            cmap_obj=cmap_obj,
            sigma=3.2,
            bins=175,
            max_outliers=spec["max_out"],
            dot_size=5.0,
            contour_lw=1.22,
            rng=rng,
        )

        # Gates
        _draw_gate(ax, gate_m_lyso, gate_col, linewidth=0.95)
        _draw_gate(ax, gate_m_le, gate_col, linewidth=0.95, fill_color=blue_col if recolor_on else None, fill_alpha=0.10 if recolor_on else 0.0)
        _draw_gate(ax, gate_m_mid, gate_col, linewidth=0.95)
        _draw_gate(ax, gate_m_em, gate_col, linewidth=0.95)
        _draw_gate(ax, gate_m_r, gate_col, linewidth=0.95)
        _draw_gate(ax, gate_m_alt, red_col, linewidth=2.85, fill_color=red_col if recolor_on else None, fill_alpha=0.14 if recolor_on else 0.0, zorder=5)

        # Labels
        _label_box(ax, 95.0, 96.5, spec["le_pct"], blue_col, fontsize=11.0, box_bg="#FFFFFF", box_alpha=0.82)
        if spec["show_names"]:
            _label_box(ax, 40.5, 62.5, "主簇", "#303030", fontsize=11.5, box_bg="#F2F2F2", box_alpha=0.92)
            _label_box(ax, 88.5, 73.5, "高态", blue_col, fontsize=10.5, box_bg="#F2F2F2", box_alpha=0.92)
            _label_box(ax, 38.5, 21.0, "亚态", red_col, fontsize=10.5, box_bg="#F2F2F2", box_alpha=0.92)
            _label_box(ax, 38.5, 10.5, spec["alt_pct"], red_col, fontsize=10.8, box_bg="#F2F2F2", box_alpha=0.92)
            _label_box(ax, 94.5, 19.0, "过渡区", "#111111", fontsize=9.8, box_bg="#FFFFFF", box_alpha=0.88, pad=0.06)
            _label_box(ax, 74.5, 8.5, "余区", "#111111", fontsize=9.5, box_bg="#FFFFFF", box_alpha=0.88, pad=0.06)
        else:
            _label_box(ax, 38.5, 14.5, spec["alt_pct"], red_col, fontsize=11.0, box_bg="#F2F2F2", box_alpha=0.92)

        ax.set_xticks(m_ticks)
        ax.set_yticks(m_ticks)
        if col_idx > 0:
            ax.set_yticklabels([])
        ax.tick_params(axis="both", which="major", length=4.5, width=0.85, color="#000000", labelsize=11.5, pad=4)
        ax.set_title(titles[col_idx], fontsize=13.0, pad=9, color="#000000")

        for sp in ax.spines.values():
            sp.set_linewidth(0.85)
            sp.set_color("#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
