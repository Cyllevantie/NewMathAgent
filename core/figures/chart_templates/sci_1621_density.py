import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as MplPath
from matplotlib.ticker import LogLocator, NullFormatter, FixedLocator, FixedFormatter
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


def _build_density_cmap_and_gate_color():
    """Return (colormap, gate_edgecolor) honoring env-based theme overrides."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        gate_color = cmap(0.88)
        return cmap, gate_color

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#2E86AB", "#F6AE2D", "#F26419", "#33658A"]
        cmap = LinearSegmentedColormap.from_list("nma_theme_density", pal[:5], N=256)
        gate_color = pal[1] if len(pal) > 1 else pal[0]
        return cmap, gate_color

    # Reference FlowJo-style pseudocolor density ramp anchored on reference swatches
    stops = [
        (0.00, "#0A0EE8"),
        (0.18, "#1117E3"),
        (0.32, "#2055E8"),
        (0.45, "#00B8E6"),
        (0.57, "#1CE338"),
        (0.68, "#5DEE35"),
        (0.76, "#D8F20F"),
        (0.84, "#FFB300"),
        (0.91, "#E76D03"),
        (1.00, "#DC0000"),
    ]
    cmap = LinearSegmentedColormap.from_list("ref_flow_density", stops, N=256)
    return cmap, "#E20000"


def _sample_bivariate(rng, n, mean_x, mean_y, sx, sy, rho):
    cov = np.array([[sx * sx, rho * sx * sy], [rho * sx * sy, sy * sy]])
    pts = rng.multivariate_normal([mean_x, mean_y], cov, size=n)
    return pts[:, 0], pts[:, 1]


def _apply_left_skew(lx, strength=0.32):
    """Slightly tighten the right edge and elongate the left halo to match flow scatter."""
    med = np.median(lx)
    diff = lx - med
    return np.where(diff > 0, med + diff * (1.0 - strength), med + diff * (1.0 + 0.18 * strength))


def _compute_density(lx, ly, bins=130, sigma=2.0, xlim=(1.60, 4.03), ylim=(1.60, 5.10)):
    hist, xedges, yedges = np.histogram2d(lx, ly, bins=bins, range=[xlim, ylim])
    hist = gaussian_filter(hist, sigma=sigma)
    ix = np.clip(np.searchsorted(xedges, lx, side="right") - 1, 0, bins - 1)
    iy = np.clip(np.searchsorted(yedges, ly, side="right") - 1, 0, bins - 1)
    d = hist[ix, iy]
    d_max = float(np.max(d)) if d.size else 1.0
    if d_max <= 0:
        return np.zeros_like(d)
    # Slight sub-linear compression broadens blue halo while keeping red core tight
    return np.power(np.clip(d / d_max, 0.0, 1.0), 0.72)


def _generate_panel_data(seed, spec, gate_log_path, target_pct):
    rng = np.random.default_rng(seed)
    n_total = spec["n_total"]
    xs, ys = [], []
    for comp in spec["components"]:
        cx, cy = _sample_bivariate(
            rng,
            comp["n"],
            comp["mx"],
            comp["my"],
            comp["sx"],
            comp["sy"],
            comp["rho"],
        )
        if comp.get("skew_left", 0.0) > 0:
            cx = _apply_left_skew(cx, comp["skew_left"])
        xs.append(cx)
        ys.append(cy)

    lx = np.concatenate(xs)
    ly = np.concatenate(ys)

    # Trim extreme outliers beyond axis bounds
    in_view = (lx > 1.63) & (lx < 3.98) & (ly > 1.65) & (ly < 5.04)
    lx, ly = lx[in_view], ly[in_view]

    # Calibrate exact in-gate fraction subtly near boundary without distorting visual silhouette
    pts = np.column_stack([lx, ly])
    inside = gate_log_path.contains_points(pts)
    n_use = min(n_total, len(lx))
    want_in = int(round(n_use * target_pct / 100.0))
    want_out = n_use - want_in

    idx_in = np.flatnonzero(inside)
    idx_out = np.flatnonzero(~inside)

    if len(idx_in) >= want_in and len(idx_out) >= want_out:
        pick_in = rng.choice(idx_in, size=want_in, replace=False)
        pick_out = rng.choice(idx_out, size=want_out, replace=False)
        pick = np.concatenate([pick_in, pick_out])
    else:
        pick = np.arange(len(lx))

    lx, ly = lx[pick], ly[pick]
    actual_pct = 100.0 * float(np.mean(gate_log_path.contains_points(np.column_stack([lx, ly]))))
    return lx, ly, actual_pct


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, gate_color = _build_density_cmap_and_gate_color()

    # Exact figure aspect ratio matching reference (1905 x 785, AR = 2.427)
    fig = plt.figure(figsize=(12.135, 5.0), facecolor="#FFFFFF")

    # Shared gate polygon in log10(x), log10(y) coordinates across all 5 panels
    gate_log = np.array([
        [1.72, 4.91],   # top-left
        [3.77, 4.89],   # top-right
        [3.56, 3.21],   # bottom-right
        [1.98, 2.43],   # bottom-left
    ])
    gate_log_path = MplPath(gate_log)
    gate_data = np.power(10.0, gate_log)

    xlim = (42.0, 1.06e4)
    ylim = (42.0, 1.25e5)
    log_xlim = (np.log10(xlim[0]), np.log10(xlim[1]))
    log_ylim = (np.log10(ylim[0]), np.log10(ylim[1]))

    # Domain-desensitized Chinese panel specifications
    panels = [
        {
            "title": "基线对照",
            "title_y": 1.065,
            "target_pct": 0.01,
            "seed": 91761,
            "spec": {
                "n_total": 18000,
                "components": [
                    {"n": 13500, "mx": 3.16, "my": 2.52, "sx": 0.145, "sy": 0.110, "rho": 0.72, "skew_left": 0.10},
                    {"n": 5500,  "mx": 2.90, "my": 2.31, "sx": 0.205, "sy": 0.145, "rho": 0.62, "skew_left": 0.05},
                    {"n": 1600,  "mx": 2.72, "my": 2.18, "sx": 0.240, "sy": 0.175, "rho": 0.35, "skew_left": 0.0},
                    {"n": 900,   "mx": 3.28, "my": 2.66, "sx": 0.115, "sy": 0.095, "rho": 0.65, "skew_left": 0.20},
                    {"n": 25,    "mx": 3.00, "my": 3.25, "sx": 0.220, "sy": 0.240, "rho": 0.0,  "skew_left": 0.0},
                ],
            },
        },
        {
            "title": "无偏置组",
            "title_y": 1.065,
            "target_pct": 99.66,
            "seed": 91762,
            "spec": {
                "n_total": 18000,
                "components": [
                    {"n": 14500, "mx": 3.07, "my": 3.59, "sx": 0.170, "sy": 0.160, "rho": 0.30, "skew_left": 0.22},
                    {"n": 4000,  "mx": 2.97, "my": 3.54, "sx": 0.245, "sy": 0.225, "rho": 0.16, "skew_left": 0.16},
                    {"n": 1400,  "mx": 2.86, "my": 3.56, "sx": 0.295, "sy": 0.255, "rho": 0.08, "skew_left": 0.0},
                    {"n": 420,   "mx": 3.00, "my": 2.92, "sx": 0.160, "sy": 0.240, "rho": 0.0,  "skew_left": 0.0},
                ],
            },
        },
        {
            "title": "复合偏置\n双阶方案",
            "title_y": 1.032,
            "target_pct": 98.49,
            "seed": 91763,
            "spec": {
                "n_total": 18000,
                "components": [
                    {"n": 14200, "mx": 2.99, "my": 3.39, "sx": 0.168, "sy": 0.170, "rho": 0.28, "skew_left": 0.22},
                    {"n": 4200,  "mx": 2.90, "my": 3.34, "sx": 0.240, "sy": 0.230, "rho": 0.14, "skew_left": 0.16},
                    {"n": 1500,  "mx": 2.84, "my": 3.22, "sx": 0.275, "sy": 0.270, "rho": 0.06, "skew_left": 0.0},
                    {"n": 900,   "mx": 2.94, "my": 2.75, "sx": 0.175, "sy": 0.260, "rho": 0.05, "skew_left": 0.0},
                ],
            },
        },
        {
            "title": "双阶方案A",
            "title_y": 1.065,
            "target_pct": 99.85,
            "seed": 91764,
            "spec": {
                "n_total": 18000,
                "components": [
                    {"n": 14600, "mx": 3.05, "my": 3.72, "sx": 0.165, "sy": 0.158, "rho": 0.40, "skew_left": 0.24},
                    {"n": 4000,  "mx": 2.95, "my": 3.67, "sx": 0.250, "sy": 0.225, "rho": 0.22, "skew_left": 0.18},
                    {"n": 1200,  "mx": 2.80, "my": 3.73, "sx": 0.295, "sy": 0.265, "rho": 0.12, "skew_left": 0.0},
                    {"n": 240,   "mx": 2.94, "my": 2.98, "sx": 0.145, "sy": 0.265, "rho": 0.0,  "skew_left": 0.0},
                ],
            },
        },
        {
            "title": "双阶方案B",
            "title_y": 1.065,
            "target_pct": 99.69,
            "seed": 91765,
            "spec": {
                "n_total": 18000,
                "components": [
                    {"n": 14400, "mx": 3.03, "my": 3.85, "sx": 0.172, "sy": 0.168, "rho": 0.34, "skew_left": 0.22},
                    {"n": 4200,  "mx": 2.93, "my": 3.80, "sx": 0.255, "sy": 0.240, "rho": 0.20, "skew_left": 0.16},
                    {"n": 1200,  "mx": 2.79, "my": 3.86, "sx": 0.295, "sy": 0.275, "rho": 0.10, "skew_left": 0.0},
                    {"n": 260,   "mx": 2.96, "my": 2.75, "sx": 0.130, "sy": 0.420, "rho": 0.0,  "skew_left": 0.0},
                ],
            },
        },
    ]

    # Exact manual axes geometry matching reference spacing and aspect
    left_margin = 0.068
    panel_w = 0.144
    gap_w = 0.047
    bottom_margin = 0.148
    panel_h = 0.625

    for idx, cfg in enumerate(panels):
        x0 = left_margin + idx * (panel_w + gap_w)
        ax = fig.add_axes([x0, bottom_margin, panel_w, panel_h])
        ax.set_facecolor("#FFFFFF")

        lx, ly, actual_pct = _generate_panel_data(
            cfg["seed"], cfg["spec"], gate_log_path, cfg["target_pct"]
        )

        # Clip softly inside gate right wall? No, natural skew already captures flow shape.
        dens = _compute_density(lx, ly, bins=130, sigma=2.1, xlim=log_xlim, ylim=log_ylim)
        order = np.argsort(dens)

        x_vals = np.power(10.0, lx[order])
        y_vals = np.power(10.0, ly[order])
        c_vals = dens[order]

        # Plot density-colored points (highest density on top)
        ax.scatter(
            x_vals,
            y_vals,
            c=c_vals,
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            s=2.4,
            marker="o",
            edgecolors="none",
            linewidths=0.0,
            alpha=1.0,
            rasterized=True,
            zorder=2,
        )

        # Red polygon gate
        closed_gate = np.vstack([gate_data, gate_data[0]])
        ax.plot(
            closed_gate[:, 0],
            closed_gate[:, 1],
            color=gate_color,
            linewidth=1.55,
            solid_joinstyle="miter",
            zorder=5,
        )

        # Log-log scales and exact ticks matching reference
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xlim(xlim)
        ax.set_ylim(ylim)

        xticks = [1e2, 1e3, 1e4]
        yticks = [1e2, 1e3, 1e4, 1e5]
        ax.xaxis.set_major_locator(FixedLocator(xticks))
        ax.xaxis.set_major_formatter(FixedFormatter([r"$10^2$", r"$10^3$", r"$10^4$"]))
        ax.yaxis.set_major_locator(FixedLocator(yticks))
        ax.yaxis.set_major_formatter(FixedFormatter([r"$10^2$", r"$10^3$", r"$10^4$", r"$10^5$"]))

        ax.xaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=12))
        ax.yaxis.set_minor_formatter(NullFormatter())

        ax.tick_params(axis="both", which="major", direction="out", length=5.5, width=1.6, pad=5, labelsize=14.2, colors="#000000")
        ax.tick_params(axis="both", which="minor", direction="out", length=2.8, width=1.1, colors="#000000")

        # Rotate Y tick labels vertically bottom-to-top to match reference exactly
        for lbl in ax.get_yticklabels():
            lbl.set_rotation(90)
            lbl.set_verticalalignment("center")
            lbl.set_horizontalalignment("right")

        # Clean left & bottom spines only
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(1.6)
        ax.spines["bottom"].set_linewidth(1.6)
        ax.spines["left"].set_color("#000000")
        ax.spines["bottom"].set_color("#000000")

        # Panel title (bold Chinese, single or two lines matching reference rhythm)
        ax.text(
            0.50,
            cfg["title_y"],
            cfg["title"],
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=18.5,
            fontweight="bold",
            color="#000000",
            linespacing=1.18,
        )

        # In-gate label with subtle translucent white backdrop (authentic to ref panels 4 & 5)
        pct_text = f"目标信号+\n{actual_pct:.2f} %"
        ax.text(
            0.075,
            0.90,
            pct_text,
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=12.4,
            fontweight="bold",
            color="#000000",
            linespacing=1.32,
            bbox=dict(facecolor="#FFFFFF", alpha=0.76, edgecolor="none", pad=1.8),
            zorder=6,
        )

    # Subtle invisible anchor box preserves exact overall canvas AR under bbox_inches="tight"
    fig.text(0.002, 0.005, " ", fontsize=1)
    fig.text(0.998, 0.995, " ", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
