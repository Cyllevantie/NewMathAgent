import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter, LogLocator, NullFormatter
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


def _build_density_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or cust_env:
        colors = list(get_palette("auto"))
        if len(colors) >= 2:
            # Ensure rich gradient across theme colors
            return LinearSegmentedColormap.from_list("nma_theme_density", colors, N=256)

    # Exact rich FlowJo pseudocolor ramp anchored to reference swatches
    stops = [
        (0.00, "#1F2D7A"),  # deep indigo sparse outer rim & upper peak
        (0.20, "#3A4E98"),  # deep royal blue (close to swatch #475896)
        (0.38, "#5A84B8"),  # steel blue (close to swatch #6991BA)
        (0.52, "#39A9B5"),  # crisp cyan-teal band
        (0.64, "#74B83A"),  # rich lime green (close to swatch #84B93F)
        (0.76, "#D8D41C"),  # bright yellow-green
        (0.86, "#DC9A0B"),  # golden amber (close to swatch #D2990B)
        (0.94, "#EC5A12"),  # vibrant orange
        (1.00, "#CE1612"),  # compact crimson red core
    ]
    return LinearSegmentedColormap.from_list("ref_pseudocolor", stops, N=256)


def _sample_panel_cloud(
    rng: np.random.Generator,
    n_total: int,
    core_x: float,
    core_y: float,
    core_sx: float,
    core_sy: float,
    slope_peak: float,
    left_tail_weight: float,
    peak_weight: float,
    peak_x: float,
    peak_height: float,
    right_lobe_cfg: dict,
    y_cut: float = 2.24,
):
    """Generate a synthetic teardrop 2D log-log distribution matching reference geometry."""
    n_left = int(n_total * left_tail_weight)
    n_peak = int(n_total * peak_weight)
    n_right = int(n_total * right_lobe_cfg["weight"])
    n_sparse = int(n_total * right_lobe_cfg.get("sparse_weight", 0.004))
    n_core = n_total - n_left - n_peak - n_right - n_sparse

    # 1. Dense main core tilted up-and-right
    u = rng.normal(0.0, 1.0, n_core * 2)
    v = rng.normal(0.0, 1.0, n_core * 2)
    # Tilt correlation
    rho = 0.56
    lx_c = core_x + core_sx * (u * np.sqrt(1 - rho**2) + rho * v)
    ly_c = core_y + core_sy * v
    mask_c = ly_c >= y_cut
    lx_c = lx_c[mask_c][:n_core]
    ly_c = ly_c[mask_c][:n_core]
    while len(lx_c) < n_core:
        uu = rng.normal(0.0, 1.0, 1000)
        vv = rng.normal(0.0, 1.0, 1000)
        lx_tmp = core_x + core_sx * (uu * np.sqrt(1 - rho**2) + rho * vv)
        ly_tmp = core_y + core_sy * vv
        m = ly_tmp >= y_cut
        lx_c = np.concatenate([lx_c, lx_tmp[m]])[:n_core]
        ly_c = np.concatenate([ly_c, ly_tmp[m]])[:n_core]

    # 2. Narrowing triangular upper peak plume
    t = rng.beta(1.55, 1.75, n_peak)  # 0 at bottom -> 1 at peak apex
    ly_p = y_cut + t * peak_height
    mu_p = core_x + slope_peak * t * peak_height + (peak_x - core_x) * (t**1.3)
    # Width shrinks strongly as t -> 1
    sig_left = (0.34 * (1.0 - 0.72 * t) + 0.04)
    sig_right = (0.28 * (1.0 - 0.70 * t) + 0.045)
    z = rng.normal(0.0, 1.0, n_peak)
    lx_p = np.where(z < 0, mu_p + z * sig_left, mu_p + z * sig_right)

    # 3. Horizontal wispy left tail hugging the lower threshold
    tl = rng.beta(1.2, 3.0, n_left)
    lx_l = core_x - 0.15 - tl * (core_x - 0.55)
    ly_l = y_cut + np.abs(rng.normal(0.0, 0.025 + 0.095 * (1.0 - tl), n_left))

    # 4. Rightward shoulder / subpopulation lobe
    rcx = right_lobe_cfg["cx"]
    rcy = right_lobe_cfg["cy"]
    rsx = right_lobe_cfg["sx"]
    rsy = right_lobe_cfg["sy"]
    rrho = right_lobe_cfg.get("rho", -0.15)
    lx_r, ly_r = np.empty(0), np.empty(0)
    if n_right > 0:
        while len(lx_r) < n_right:
            m_n = max(500, n_right - len(lx_r)) * 2
            u2 = rng.normal(0.0, 1.0, m_n)
            v2 = rng.normal(0.0, 1.0, m_n)
            lx_tmp = rcx + rsx * (u2 * np.sqrt(1 - rrho**2) + rrho * v2)
            ly_tmp = rcy + rsy * v2
            keep = (ly_tmp >= y_cut) & (lx_tmp <= 4.78)
            lx_r = np.concatenate([lx_r, lx_tmp[keep]])[:n_right]
            ly_r = np.concatenate([ly_r, ly_tmp[keep]])[:n_right]

    # 5. Sparse outer halo / scatter specks
    lx_s = rng.uniform(right_lobe_cfg.get("sparse_xmin", core_x - 1.2), right_lobe_cfg.get("sparse_xmax", 3.95), n_sparse)
    ly_s = y_cut + rng.exponential(0.09, n_sparse)
    ly_s = np.clip(ly_s, y_cut, y_cut + peak_height * 1.04)

    lx = np.concatenate([lx_c, lx_p, lx_l, lx_r, lx_s])
    ly = np.concatenate([ly_c, ly_p, ly_l, ly_r, ly_s])

    # Crisp hardware threshold bottom floor with minimal jitter
    near_floor = ly < y_cut + 0.008
    ly[near_floor] = y_cut + rng.uniform(0.0, 0.008, int(near_floor.sum()))

    # Keep inside plot bounds
    keep_all = (lx >= 0.48) & (lx <= 5.08) & (ly >= y_cut) & (ly <= 2.94)
    return lx[keep_all], ly[keep_all]


def _compute_density_colors(lx, ly, xlim_log, ylim_log, bins=180, sigma=1.55):
    hist, xedges, yedges = np.histogram2d(
        lx, ly, bins=bins, range=[xlim_log, ylim_log]
    )
    hist_smooth = gaussian_filter(hist, sigma=sigma)

    xi = np.clip(np.searchsorted(xedges, lx, side="right") - 1, 0, bins - 1)
    yi = np.clip(np.searchsorted(yedges, ly, side="right") - 1, 0, bins - 1)
    dens = hist_smooth[xi, yi]

    # Power-law normalization matched to FlowJo: wide deep-blue outer dome + tight red-orange core
    d_max = np.percentile(dens, 99.6) if len(dens) else 1.0
    if d_max <= 0:
        d_max = 1.0
    norm_d = np.clip(dens / d_max, 0.0, 1.0)
    norm_d = np.power(norm_d, 0.78)
    return norm_d, dens


def _format_log10_tick(val, _pos):
    if val <= 0:
        return ""
    exp = int(np.round(np.log10(val)))
    if abs(np.log10(val) - exp) < 1e-6:
        return rf"$10^{{{exp}}}$"
    return ""


def _build_panel_axes(ax, xlim, ylim, show_ylabel=False):
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)

    # Spines: crisp full black rectangle
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1.25)
        spine.set_edgecolor("#111111")

    # Major labeled ticks
    ax.xaxis.set_major_locator(FixedLocator([1e1, 1e3, 1e5]))
    ax.xaxis.set_major_formatter(FuncFormatter(_format_log10_tick))
    # Minor ticks: all base-10 decades inside range
    ax.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(1, 10), numticks=12))
    ax.xaxis.set_minor_formatter(NullFormatter())

    ax.yaxis.set_major_locator(FixedLocator([1e2, 1e3]))
    ax.yaxis.set_major_formatter(FuncFormatter(_format_log10_tick))
    ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10), numticks=10))
    ax.yaxis.set_minor_formatter(NullFormatter())

    ax.tick_params(axis="x", which="major", direction="out", length=6.5, width=1.1, labelsize=13.5, pad=4, colors="#141414")
    ax.tick_params(axis="x", which="minor", direction="out", length=3.8, width=0.9, colors="#141414")
    ax.tick_params(axis="y", which="major", direction="out", length=6.5, width=1.1, labelsize=13.5, pad=3, colors="#141414")
    ax.tick_params(axis="y", which="minor", direction="out", length=3.8, width=0.9, colors="#141414")

    # Also emphasize unlabeled intermediate decade ticks (10^2, 10^4) slightly
    for dec in (1e2, 1e4):
        ax.plot([dec, dec], [ylim[0], ylim[0] * (10 ** -0.022)], color="#141414", lw=1.05, clip_on=False)

    ax.set_xlabel("响应强度（通道 E）", fontsize=14, labelpad=6, color="#141414")
    if show_ylabel:
        ax.set_ylabel("信号宽度", fontsize=14, labelpad=4, color="#141414")
    ax.set_facecolor("#FFFFFF")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _build_density_cmap()
    rng = np.random.default_rng(20260922)

    xlim_log = (0.42, 5.18)
    ylim_log = (2.00, 3.00)
    xlim = (10 ** xlim_log[0], 10 ** xlim_log[1])
    ylim = (10 ** ylim_log[0], 10 ** ylim_log[1])

    # Three panels matching exact visual morphology of reference image
    panels = [
        {
            "title": "基准对照组 + 响应标记",
            "show_ylabel": True,
            "n_total": 36000,
            "core_x": 2.66,
            "core_y": 2.290,
            "core_sx": 0.30,
            "core_sy": 0.072,
            "slope_peak": 0.38,
            "left_tail_weight": 0.075,
            "peak_weight": 0.48,
            "peak_x": 2.98,
            "peak_height": 0.44,
            "y_cut": 2.24,
            "right_lobe": {
                "weight": 0.040,
                "cx": 3.16,
                "cy": 2.34,
                "sx": 0.22,
                "sy": 0.072,
                "rho": -0.10,
                "sparse_weight": 0.008,
                "sparse_xmin": 1.05,
                "sparse_xmax": 3.85,
            },
            "gates": [
                {"x0": 3.66, "x1": 4.72, "y0": 2.21, "y1": 2.86, "label": "高响应区\n(0.065 %)"},
            ],
        },
        {
            "title": "目标工况组（无响应标记）",
            "show_ylabel": False,
            "n_total": 33000,
            "core_x": 2.36,
            "core_y": 2.290,
            "core_sx": 0.33,
            "core_sy": 0.070,
            "slope_peak": 0.46,
            "left_tail_weight": 0.095,
            "peak_weight": 0.44,
            "peak_x": 2.84,
            "peak_height": 0.42,
            "y_cut": 2.24,
            "right_lobe": {
                "weight": 0.075,
                "cx": 3.04,
                "cy": 2.35,
                "sx": 0.28,
                "sy": 0.088,
                "rho": -0.12,
                "sparse_weight": 0.011,
                "sparse_xmin": 0.80,
                "sparse_xmax": 3.88,
            },
            "gates": [
                {"x0": 3.66, "x1": 4.72, "y0": 2.21, "y1": 2.86, "label": "高响应区\n(0.014 %)"},
            ],
        },
        {
            "title": "目标工况组 + 响应标记",
            "show_ylabel": False,
            "n_total": 40000,
            "core_x": 2.70,
            "core_y": 2.288,
            "core_sx": 0.31,
            "core_sy": 0.074,
            "slope_peak": 0.42,
            "left_tail_weight": 0.070,
            "peak_weight": 0.42,
            "peak_x": 3.12,
            "peak_height": 0.47,
            "y_cut": 2.24,
            "right_lobe": {
                "weight": 0.220,
                "cx": 3.55,
                "cy": 2.365,
                "sx": 0.30,
                "sy": 0.090,
                "rho": -0.22,
                "sparse_weight": 0.010,
                "sparse_xmin": 0.95,
                "sparse_xmax": 4.30,
            },
            "gates": [
                {"x0": 1.72, "x1": 3.10, "y0": 2.21, "y1": 2.86, "label": "低响应区\n(33.9 %)"},
                {"x0": 3.64, "x1": 4.70, "y0": 2.21, "y1": 2.86, "label": "高响应区\n(3.04 %)"},
            ],
        },
    ]

    # Exact aspect ratio matching reference (1831 x 819 -> AR = 2.236)
    fig = plt.figure(figsize=(11.18, 5.10), facecolor="#FFFFFF")

    # Top-left bold panel tag with balanced top/left margin
    fig.text(0.032, 0.885, "A", fontsize=22, fontweight="bold", ha="left", va="center", color="#111111")

    pw = 0.246
    ph = 0.545
    bottom = 0.175
    lefts = [0.114, 0.422, 0.730]

    for idx, (cfg, left) in enumerate(zip(panels, lefts)):
        ax = fig.add_axes([left, bottom, pw, ph])
        _build_panel_axes(ax, xlim, ylim, show_ylabel=cfg["show_ylabel"])

        # Panel title aligned above top spine
        ax.set_title(cfg["title"], fontsize=14, fontweight="normal", pad=11, color="#141414")

        lx, ly = _sample_panel_cloud(
            rng=rng,
            n_total=cfg["n_total"],
            core_x=cfg["core_x"],
            core_y=cfg["core_y"],
            core_sx=cfg["core_sx"],
            core_sy=cfg["core_sy"],
            slope_peak=cfg["slope_peak"],
            left_tail_weight=cfg["left_tail_weight"],
            peak_weight=cfg["peak_weight"],
            peak_x=cfg["peak_x"],
            peak_height=cfg["peak_height"],
            right_lobe_cfg=cfg["right_lobe"],
            y_cut=cfg["y_cut"],
        )

        norm_d, _ = _compute_density_colors(lx, ly, xlim_log, ylim_log, bins=180, sigma=1.6)
        order = np.argsort(norm_d)  # low density drawn first, bright red core on top

        ax.scatter(
            10 ** lx[order],
            10 ** ly[order],
            c=norm_d[order],
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            s=2.05,
            marker=".",
            edgecolors="none",
            linewidths=0,
            alpha=1.0,
            rasterized=False,
            zorder=2,
        )

        # Draw gate rectangles & centered 2-line labels below each gate
        for g in cfg["gates"]:
            gx0, gx1 = 10 ** g["x0"], 10 ** g["x1"]
            gy0, gy1 = 10 ** g["y0"], 10 ** g["y1"]
            rect = Rectangle(
                (gx0, gy0),
                gx1 - gx0,
                gy1 - gy0,
                fill=False,
                edgecolor="#111111",
                linewidth=1.25,
                zorder=5,
            )
            ax.add_patch(rect)

            gx_mid = 10 ** (0.5 * (g["x0"] + g["x1"]))
            gy_txt = 10 ** (g["y0"] - 0.025)
            ax.text(
                gx_mid,
                gy_txt,
                g["label"],
                fontsize=12.5,
                color="#111111",
                ha="center",
                va="top",
                linespacing=1.18,
                zorder=6,
            )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
