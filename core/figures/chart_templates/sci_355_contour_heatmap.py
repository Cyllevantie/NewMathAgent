import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.patches import Polygon
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _latent_fraction(tu: np.ndarray, rh: np.ndarray, offset: float = 0.0) -> np.ndarray:
    """Smooth psychrometric proxy for latent heat load fraction (%) in [0, 100]."""
    score = (rh - 63.0) * 3.6 - (tu - 26.0) * 7.5 + offset
    return np.clip(score, 0.0, 100.0)


def _sample_mixture(rng: np.random.Generator, components, n_total: int,
                    t_bounds, r_bounds) -> tuple[np.ndarray, np.ndarray]:
    """Sample a 2D clipped Gaussian mixture."""
    weights = np.array([c[0] for c in components], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_total, weights)
    ts, rs = [], []
    for cnt, (_, mu, cov) in zip(counts, components):
        if cnt <= 0:
            continue
        pts = rng.multivariate_normal(mu, cov, size=cnt)
        ts.append(pts[:, 0])
        rs.append(pts[:, 1])
    t = np.concatenate(ts)
    r = np.concatenate(rs)
    t = np.clip(t, t_bounds[0], t_bounds[1])
    r = np.clip(r, r_bounds[0], r_bounds[1])
    return t, r


def _bin_2d(t: np.ndarray, r: np.ndarray, t_edges: np.ndarray, r_edges: np.ndarray,
            scale_to_max: float | None = None, min_raw_count: int = 2):
    """Bin daily points onto regular grid centers and return (xc, yc, counts)."""
    hist, xe, ye = np.histogram2d(t, r, bins=[t_edges, r_edges])
    xc = 0.5 * (xe[:-1] + xe[1:])
    yc = 0.5 * (ye[:-1] + ye[1:])
    xx, yy = np.meshgrid(xc, yc, indexing="ij")
    mask = hist >= min_raw_count
    if not np.any(mask):
        mask = hist > 0
    cnt = hist[mask].astype(float)
    if scale_to_max is not None and cnt.max() > 0:
        cnt = cnt * (scale_to_max / cnt.max())
    return xx[mask], yy[mask], cnt


def _build_city_configs():
    """Define city panel axes, distributions, and grid bins matching the reference 1:1."""
    return [
        {
            "label": "b",
            "name": "胡布利，印度",
            "xlim": (21.5, 43.0),
            "ylim": (24.0, 96.0),
            "xticks": [25.4, 30.1, 34.9, 39.6],
            "yticks": [32.9, 50.6, 68.4, 86.1],
            "dT": 0.90,
            "dR": 3.2,
            "lhf_offset": 2.0,
            "min_raw": 3,
            "max_cnt_past": 88.0,
            "max_cnt_fut": 96.0,
            "past": [
                (0.62, [24.6, 87.0], [[0.72, -0.45], [-0.45, 9.5]]),
                (0.22, [27.4, 75.5], [[3.0, -8.5], [-8.5, 50.0]]),
                (0.16, [31.8, 56.5], [[7.5, -20.0], [-20.0, 82.0]]),
            ],
            "fut": [
                (0.60, [27.7, 87.4], [[0.82, -0.5], [-0.5, 9.5]]),
                (0.22, [31.0, 73.5], [[4.0, -11.0], [-11.0, 62.0]]),
                (0.18, [34.8, 55.5], [[8.0, -22.0], [-22.0, 95.0]]),
            ],
            "t_clip": (23.0, 41.8),
            "r_clip": (28.0, 93.0),
        },
        {
            "label": "c",
            "name": "圣保罗，巴西",
            "xlim": (14.0, 36.0),
            "ylim": (35.0, 100.0),
            "xticks": [17.5, 22.5, 27.5, 32.5],
            "yticks": [42.8, 58.2, 73.8, 89.2],
            "dT": 0.95,
            "dR": 3.2,
            "lhf_offset": -2.0,
            "min_raw": 4,
            "max_cnt_past": 42.0,
            "max_cnt_fut": 38.0,
            "past": [
                (0.54, [24.5, 84.5], [[3.0, -2.0], [-2.0, 26.0]]),
                (0.30, [24.8, 72.5], [[4.6, -5.0], [-5.0, 48.0]]),
                (0.16, [27.0, 61.0], [[4.5, -5.5], [-5.5, 50.0]]),
            ],
            "fut": [
                (0.52, [27.4, 84.0], [[3.2, -2.0], [-2.0, 28.0]]),
                (0.32, [27.9, 71.5], [[4.8, -5.2], [-5.2, 48.0]]),
                (0.16, [30.0, 60.0], [[4.8, -5.5], [-5.5, 48.0]]),
            ],
            "t_clip": (15.5, 34.8),
            "r_clip": (39.0, 95.0),
        },
        {
            "label": "d",
            "name": "菲尼克斯，亚利桑那",
            "xlim": (17.5, 45.0),
            "ylim": (4.0, 74.0),
            "xticks": [22.1, 28.4, 34.6, 40.9],
            "yticks": [13.5, 30.5, 47.5, 64.5],
            "dT": 1.25,
            "dR": 3.5,
            "lhf_offset": -8.0,
            "min_raw": 5,
            "max_cnt_past": 36.0,
            "max_cnt_fut": 36.0,
            "past": [
                (0.42, [34.5, 16.0], [[9.5, -5.5], [-5.5, 25.0]]),
                (0.34, [31.2, 26.0], [[15.0, -14.0], [-14.0, 72.0]]),
                (0.24, [28.0, 38.0], [[14.0, -16.0], [-16.0, 125.0]]),
            ],
            "fut": [
                (0.48, [36.0, 14.5], [[9.5, -5.0], [-5.0, 22.0]]),
                (0.32, [33.2, 24.0], [[15.0, -14.0], [-14.0, 70.0]]),
                (0.20, [29.4, 35.0], [[14.0, -16.0], [-16.0, 115.0]]),
            ],
            "t_clip": (19.0, 43.5),
            "r_clip": (7.5, 67.5),
        },
        {
            "label": "e",
            "name": "迈阿密，佛罗里达",
            "xlim": (25.7, 35.6),
            "ylim": (56.0, 91.0),
            "xticks": [27.1, 29.4, 31.6, 33.9],
            "yticks": [60.2, 68.8, 77.2, 85.8],
            "dT": 0.45,
            "dR": 1.8,
            "lhf_offset": -10.0,
            "min_raw": 4,
            "max_cnt_past": 46.0,
            "max_cnt_fut": 42.0,
            "past": [
                (0.78, [29.4, 71.8], [[0.55, -0.75], [-0.75, 14.5]]),
                (0.15, [28.4, 78.4], [[0.72, -1.0], [-1.0, 16.5]]),
                (0.07, [30.1, 66.2], [[0.60, -0.5], [-0.5, 10.0]]),
            ],
            "fut": [
                (0.76, [32.1, 71.6], [[0.58, -0.7], [-0.7, 14.0]]),
                (0.15, [30.7, 78.2], [[0.92, -1.4], [-1.4, 18.0]]),
                (0.09, [32.4, 66.4], [[0.68, -0.6], [-0.6, 11.0]]),
            ],
            "t_clip": (26.2, 34.8),
            "r_clip": (58.0, 88.0),
        },
        {
            "label": "f",
            "name": "仰光，缅甸",
            "xlim": (25.3, 39.6),
            "ylim": (45.0, 97.0),
            "xticks": [27.6, 30.9, 34.1, 37.4],
            "yticks": [50.6, 63.9, 77.1, 90.4],
            "dT": 0.65,
            "dR": 2.55,
            "lhf_offset": 0.0,
            "min_raw": 3,
            "max_cnt_past": 86.0,
            "max_cnt_fut": 82.0,
            "past": [
                (0.65, [28.2, 89.4], [[0.58, -0.85], [-0.85, 8.2]]),
                (0.22, [30.3, 79.0], [[1.6, -6.2], [-6.2, 42.0]]),
                (0.13, [33.4, 62.0], [[2.8, -9.5], [-9.5, 70.0]]),
            ],
            "fut": [
                (0.63, [30.9, 89.4], [[0.62, -0.9], [-0.9, 8.2]]),
                (0.23, [32.8, 79.5], [[1.8, -6.2], [-6.2, 42.0]]),
                (0.14, [35.5, 62.0], [[2.9, -9.5], [-9.5, 70.0]]),
            ],
            "t_clip": (26.3, 38.6),
            "r_clip": (48.0, 94.0),
        },
        {
            "label": "g",
            "name": "辛塞莱霍，哥伦比亚",
            "xlim": (24.5, 41.8),
            "ylim": (32.0, 95.0),
            "xticks": [27.0, 31.0, 35.0, 39.0],
            "yticks": [38.9, 54.6, 70.4, 86.1],
            "dT": 0.78,
            "dR": 2.95,
            "lhf_offset": -2.0,
            "min_raw": 4,
            "max_cnt_past": 82.0,
            "max_cnt_fut": 54.0,
            "past": [
                (0.58, [28.3, 86.4], [[1.0, -1.9], [-1.9, 10.5]]),
                (0.30, [30.6, 77.2], [[1.8, -5.4], [-5.4, 28.0]]),
                (0.12, [33.0, 67.2], [[1.9, -5.8], [-5.8, 36.0]]),
            ],
            "fut": [
                (0.36, [31.5, 79.2], [[1.9, -4.8], [-4.8, 22.0]]),
                (0.42, [34.1, 68.5], [[2.6, -8.5], [-8.5, 46.0]]),
                (0.22, [36.4, 56.5], [[3.0, -9.5], [-9.5, 58.0]]),
            ],
            "t_clip": (25.6, 40.6),
            "r_clip": (36.0, 92.0),
        },
    ]


def _make_diverging_cmap():
    """Panel a custom brown-gold -> cream -> teal -> deep green diverging colormap."""
    colors = [
        (0.00, "#C99F54"),
        (0.16, "#DEC387"),
        (0.32, "#EFEBE0"),
        (0.48, "#C6E3DA"),
        (0.68, "#5DB9A4"),
        (0.84, "#0F7A6D"),
        (1.00, "#024436"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("city_lhf_div", colors, N=256)


def _day_to_size(days: np.ndarray | float) -> np.ndarray | float:
    return np.asarray(days) * 0.56


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    use_recolor = bool(pal_env or custom_env)
    pal = get_palette("auto") if use_recolor else []

    if use_recolor and len(pal) >= 4:
        tu_color = pal[0]
        rh_color = pal[1]
        ref_color = pal[3]
    else:
        tu_color = "#FF7F0E"
        rh_color = "#1F77B4"
        ref_color = "#8E9196"

    if cmap_env:
        cmap_div = plt.get_cmap(cmap_env)
        cmap_lhf_base = plt.get_cmap(cmap_env)
    else:
        cmap_div = _make_diverging_cmap()
        cmap_lhf_base = plt.get_cmap("viridis")

    # Discrete 10-bin colormap for latent heat load fraction (0..100 step 10)
    bounds = np.linspace(0, 100, 11)
    bin_colors = [cmap_lhf_base(x) for x in np.linspace(0.0, 1.0, 10)]
    cmap_lhf = mcolors.ListedColormap(bin_colors, name="lhf_disc")
    norm_lhf = mcolors.BoundaryNorm(bounds, cmap_lhf.N)

    # Create figure matching reference aspect ratio 1661 / 1910 = 0.8696
    fig = plt.figure(figsize=(10.0, 11.5), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel a: Vertical diverging colorbar + city triangle markers
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.048, 0.460, 0.030, 0.415])
    cb_vals = np.linspace(-41.0, 86.0, 256).reshape(-1, 1)
    ax_a.imshow(
        cb_vals,
        origin="lower",
        aspect="auto",
        cmap=cmap_div,
        extent=[0.0, 1.0, -41.0, 86.0],
        vmin=-41.0,
        vmax=86.0,
    )
    ax_a.set_xticks([])
    ax_a.set_yticks([80, 60, 40, 20, 0, -20, -40])
    ax_a.set_yticklabels(["80", "60", "40", "20", "0", "−20", "−40"], fontsize=9.5, color="#1A1A1A")
    ax_a.tick_params(axis="y", which="major", left=True, right=True, direction="in", length=4.5, width=0.8, pad=5)
    for spine in ax_a.spines.values():
        spine.set_linewidth(0.8)
        spine.set_color("#1A1A1A")

    # Title and panel letter 'a'
    fig.text(0.010, 0.991, "a", fontsize=14, fontweight="bold", ha="left", va="top", color="#000000")
    fig.text(0.012, 0.916, "潜热负荷占比\n变化量 (%)", fontsize=10.5, ha="left", va="top", linespacing=1.35, color="#1A1A1A")

    # City markers along right edge of panel a
    city_markers = [
        (42.0, "胡布利，印度", 0.0),
        (21.0, "圣保罗，巴西", 0.0),
        (0.0, "菲尼克斯，亚利桑那\n迈阿密，佛罗里达", 0.0),
        (-13.0, "仰光，缅甸", 0.0),
        (-36.0, "辛塞莱霍，哥伦比亚", 0.0),
    ]
    for yval, cname, dy in city_markers:
        # Left-pointing black triangle with thin white outline right at x=1.0
        tri = Polygon(
            [[0.70, yval], [1.06, yval + 1.55], [1.06, yval - 1.55]],
            closed=True,
            facecolor="#111111",
            edgecolor="#FFFFFF",
            linewidth=0.7,
            clip_on=False,
            zorder=5,
        )
        ax_a.add_patch(tri)
        ax_a.text(
            1.28,
            yval + dy,
            cname,
            fontsize=8.7,
            ha="left",
            va="center",
            color="#1A1A1A",
            linespacing=1.32,
            clip_on=False,
        )

    # ------------------------------------------------------------------
    # Legends below Panel a (Kernel density + Number of days)
    # ------------------------------------------------------------------
    ax_leg = fig.add_axes([0.005, 0.110, 0.220, 0.265])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    # Kernel density legend
    ax_leg.text(0.03, 0.90, "核密度", fontsize=10.5, ha="left", va="center", color="#1A1A1A")
    ax_leg.text(0.13, 0.80, r"$T_{\mathrm{u}}$", fontsize=9.8, ha="center", va="center", color="#1A1A1A")
    ax_leg.text(0.41, 0.80, "RH", fontsize=9.5, ha="center", va="center", color="#1A1A1A")

    # 2015-2024 dotted lines
    ax_leg.plot([0.03, 0.24], [0.71, 0.71], color=tu_color, lw=1.7, ls=(0, (1.4, 1.4)))
    ax_leg.plot([0.30, 0.52], [0.71, 0.71], color=rh_color, lw=1.7, ls=(0, (1.4, 1.4)))
    ax_leg.text(0.58, 0.71, "2015–2024", fontsize=9.0, ha="left", va="center", color="#1A1A1A")

    # 2090-2099 solid lines
    ax_leg.plot([0.03, 0.24], [0.59, 0.59], color=tu_color, lw=1.9, ls="-")
    ax_leg.plot([0.30, 0.52], [0.59, 0.59], color=rh_color, lw=1.9, ls="-")
    ax_leg.text(0.58, 0.59, "2090–2099", fontsize=9.0, ha="left", va="center", color="#1A1A1A")

    # Number of days legend
    ax_leg.text(0.03, 0.40, "天数", fontsize=10.5, ha="left", va="center", color="#1A1A1A")
    x_cols = [0.09, 0.27, 0.46]
    day_vals = [10, 50, 100]
    for xv, dv in zip(x_cols, day_vals):
        ax_leg.text(xv, 0.30, str(dv), fontsize=9.2, ha="center", va="center", color="#1A1A1A")
        ax_leg.scatter(
            [xv], [0.205],
            s=_day_to_size(dv),
            marker="D",
            facecolors="none",
            edgecolors="#70757A",
            linewidths=0.95,
        )
        ax_leg.scatter(
            [xv], [0.095],
            s=_day_to_size(dv),
            marker="o",
            facecolors="#858A8F",
            edgecolors="none",
        )
    ax_leg.text(0.58, 0.205, "2015–2024", fontsize=9.0, ha="left", va="center", color="#1A1A1A")
    ax_leg.text(0.58, 0.095, "2090–2099", fontsize=9.0, ha="left", va="center", color="#1A1A1A")

    # ------------------------------------------------------------------
    # Right 2x3 City Grid (b-g) with top/right marginal KDEs
    # ------------------------------------------------------------------
    rng = np.random.default_rng(20260405)
    configs = _build_city_configs()

    col_left = [0.312, 0.700]
    row_bot = [0.752, 0.442, 0.132]
    ax_w = 0.256
    ax_h = 0.205
    marg_h = 0.034
    marg_w = 0.034

    for idx, cfg in enumerate(configs):
        r_idx = idx // 2
        c_idx = idx % 2
        x0 = col_left[c_idx]
        y0 = row_bot[r_idx]

        ax = fig.add_axes([x0, y0, ax_w, ax_h])
        ax_top = fig.add_axes([x0, y0 + ax_h, ax_w, marg_h])
        ax_right = fig.add_axes([x0 + ax_w, y0, marg_w, ax_h])

        # Sample daily points for both periods (10 years ≈ 3650 days)
        t_past, r_past = _sample_mixture(rng, cfg["past"], 3650, cfg["t_clip"], cfg["r_clip"])
        t_fut, r_fut = _sample_mixture(rng, cfg["fut"], 3650, cfg["t_clip"], cfg["r_clip"])

        # Grid bins
        t_edges = np.arange(cfg["xlim"][0], cfg["xlim"][1] + cfg["dT"], cfg["dT"])
        r_edges = np.arange(cfg["ylim"][0], cfg["ylim"][1] + cfg["dR"], cfg["dR"])

        xp, yp, cp = _bin_2d(t_past, r_past, t_edges, r_edges, scale_to_max=cfg["max_cnt_past"], min_raw_count=cfg["min_raw"])
        xf, yf, cf = _bin_2d(t_fut, r_fut, t_edges, r_edges, scale_to_max=cfg["max_cnt_fut"], min_raw_count=cfg["min_raw"])

        # Latent heat load fraction color values
        lhf_p = _latent_fraction(xp, yp, cfg["lhf_offset"])
        lhf_f = _latent_fraction(xf, yf, cfg["lhf_offset"])

        # Faint grid
        ax.set_xlim(cfg["xlim"])
        ax.set_ylim(cfg["ylim"])
        ax.set_xticks(cfg["xticks"])
        ax.set_xticklabels([f"{v:.1f}" for v in cfg["xticks"]])
        ax.set_yticks(cfg["yticks"])
        ax.set_yticklabels([f"{v:.1f}" for v in cfg["yticks"]])
        ax.grid(True, which="major", color="#EBECEF", linewidth=0.65, zorder=0)
        ax.minorticks_on()
        ax.grid(True, which="minor", color="#F3F4F6", linewidth=0.45, zorder=0)
        ax.tick_params(axis="both", which="minor", length=0)
        ax.tick_params(axis="both", which="major", labelsize=8.8, length=3.0, width=0.75, pad=3.5, colors="#1A1A1A")

        # Dashed reference lines at T_u = 27 °C and RH = 65%
        ax.axvline(27.0, color=ref_color, linestyle=(0, (4.2, 2.2)), linewidth=1.85, zorder=2, alpha=0.82)
        ax.axhline(65.0, color=ref_color, linestyle=(0, (4.2, 2.2)), linewidth=1.85, zorder=2, alpha=0.82)

        # Future period: filled circles
        ax.scatter(
            xf, yf,
            s=_day_to_size(cf),
            c=lhf_f,
            cmap=cmap_lhf,
            norm=norm_lhf,
            marker="o",
            edgecolors="none",
            alpha=0.90,
            zorder=3,
        )

        # Past period: hollow diamonds
        sc_colors_p = cmap_lhf(norm_lhf(lhf_p))
        ax.scatter(
            xp, yp,
            s=_day_to_size(cp),
            marker="D",
            facecolors="none",
            edgecolors=sc_colors_p,
            linewidths=0.72,
            alpha=0.95,
            zorder=4,
        )

        # Spines
        for spine in ax.spines.values():
            spine.set_linewidth(0.8)
            spine.set_color("#1A1A1A")

        # Labels
        ax.set_xlabel(r"$T_{\mathrm{u}}$ (°C)", fontsize=10.0, labelpad=4.0, color="#1A1A1A")
        ax.set_ylabel("相对湿度 (%)", fontsize=9.8, labelpad=4.0, color="#1A1A1A")

        # City name inside bottom-left
        ax.text(
            0.028, 0.022,
            cfg["name"],
            transform=ax.transAxes,
            fontsize=9.4,
            ha="left",
            va="bottom",
            color="#111111",
            zorder=6,
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", alpha=0.85, pad=1.2),
        )

        # Panel letter aligned left of top marginal axis
        fig.text(
            x0 - 0.056,
            y0 + ax_h + marg_h + 0.002,
            cfg["label"],
            fontsize=13.5,
            fontweight="bold",
            ha="left",
            va="top",
            color="#000000",
        )

        # Top marginal KDE (T_u)
        tx = np.linspace(cfg["xlim"][0], cfg["xlim"][1], 240)
        kde_tp = gaussian_kde(t_past, bw_method="scott")(tx)
        kde_tf = gaussian_kde(t_fut, bw_method="scott")(tx)
        tmax = max(kde_tp.max(), kde_tf.max()) * 1.12
        ax_top.plot(tx, kde_tp, color=tu_color, lw=1.45, ls=(0, (1.4, 1.3)))
        ax_top.plot(tx, kde_tf, color=tu_color, lw=1.65, ls="-")
        ax_top.set_xlim(cfg["xlim"])
        ax_top.set_ylim(0.0, tmax)
        ax_top.axis("off")

        # Right marginal KDE (RH)
        ry = np.linspace(cfg["ylim"][0], cfg["ylim"][1], 240)
        kde_rp = gaussian_kde(r_past, bw_method="scott")(ry)
        kde_rf = gaussian_kde(r_fut, bw_method="scott")(ry)
        rmax = max(kde_rp.max(), kde_rf.max()) * 1.12
        ax_right.plot(kde_rp, ry, color=rh_color, lw=1.45, ls=(0, (1.4, 1.3)))
        ax_right.plot(kde_rf, ry, color=rh_color, lw=1.65, ls="-")
        ax_right.set_ylim(cfg["ylim"])
        ax_right.set_xlim(0.0, rmax)
        ax_right.axis("off")

    # ------------------------------------------------------------------
    # Bottom discrete colorbar spanning columns b-g
    # ------------------------------------------------------------------
    ax_cb = fig.add_axes([0.358, 0.046, 0.515, 0.023])
    cb_img = np.linspace(0, 100, 10).reshape(1, -1)
    ax_cb.imshow(
        cb_img,
        origin="lower",
        aspect="auto",
        cmap=cmap_lhf,
        norm=norm_lhf,
        extent=[0, 100, 0, 1],
    )
    ax_cb.set_yticks([])
    ax_cb.set_xticks([0, 20, 40, 60, 80, 100])
    ax_cb.set_xticklabels(["0", "20", "40", "60", "80", "100"], fontsize=9.5, color="#1A1A1A")
    ax_cb.tick_params(axis="x", which="major", bottom=True, top=False, length=4.5, width=0.8, pad=4.0)
    for spine in ax_cb.spines.values():
        spine.set_linewidth(0.8)
        spine.set_color("#1A1A1A")
    ax_cb.set_xlabel("潜热负荷占比 (%)", fontsize=10.5, labelpad=5.5, color="#1A1A1A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
