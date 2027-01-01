import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
import numpy as np
from scipy.interpolate import PchipInterpolator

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


def _build_cmap():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        return plt.get_cmap(env_cmap)
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 2:
            return LinearSegmentedColormap.from_list(
                "recolor_div",
                [pal[0], "#F5F5F5", pal[1]],
                N=256,
            )
    return LinearSegmentedColormap.from_list(
        "purple_white_green",
        [
            (0.00, "#7E1B7E"),
            (0.20, "#A958A9"),
            (0.36, "#C290C2"),
            (0.455, "#E4D1E4"),
            (0.50, "#F8F8F7"),
            (0.555, "#DDECDD"),
            (0.70, "#B5CFB5"),
            (0.84, "#79BE7B"),
            (1.00, "#4DA856"),
        ],
        N=256,
    )


def _curve_fn(x):
    knots_x = np.array([-0.10, 0.00, 0.15, 0.30, 0.45, 0.56, 0.72, 0.90, 1.08, 1.25, 1.43])
    knots_y = np.array([0.11, 0.25, 0.41, 0.57, 0.74, 0.82, 0.89, 0.94, 0.985, 0.995, 0.98])
    interp = PchipInterpolator(knots_x, knots_y)
    return interp(x)


def _generate_scatter_cloud(rng):
    # Main dense body spanning x in [-0.07, 1.32]
    n_main = 1550
    u = rng.beta(1.08, 0.92, size=n_main)
    x_main = -0.055 + 1.335 * u

    # Upper and lower soft envelopes matching reference cloud silhouette
    y_upper = 1.24 + 0.34 * np.clip(x_main / 1.15, 0.0, 1.1)
    y_lower_mean = 0.02 + 0.25 * np.clip(x_main / 1.15, 0.0, 1.1)

    # Slight vertical skew: dense in the mid-to-upper region around the curve
    mode = rng.random(n_main)
    y_main = np.empty(n_main)
    for i in range(n_main):
        c = _curve_fn(x_main[i])
        if mode[i] < 0.36:
            # Green region above curve
            h = rng.beta(1.45, 1.85) * max(y_upper[i] - c, 0.18)
            y_main[i] = c + h + rng.normal(0, 0.045)
        elif mode[i] < 0.94:
            # Main purple body below curve
            d = rng.beta(1.30, 1.90) * max(c - y_lower_mean[i] + 0.16, 0.28)
            y_main[i] = c - d + rng.normal(0, 0.048)
        else:
            # Lower tail scatter (sparse outliers matching reference)
            y_main[i] = c - rng.gamma(2.0, 0.23) - 0.30

    # Vertical baseline cluster around x = 0 (characteristic pile-up in reference)
    n_zero = 260
    x_zero = rng.normal(0.0, 0.036, size=n_zero)
    y_zero = np.where(
        rng.random(n_zero) < 0.45,
        rng.uniform(0.15, 1.28, size=n_zero),
        rng.normal(-0.08, 0.33, size=n_zero),
    )

    # Right soft fringe around x in [1.10, 1.38]
    n_right = 140
    x_right = rng.normal(1.22, 0.085, size=n_right)
    c_r = _curve_fn(np.clip(x_right, -0.09, 1.42))
    y_right = np.where(
        rng.random(n_right) < 0.38,
        c_r + rng.uniform(0.02, 0.56, size=n_right),
        c_r - rng.uniform(0.02, 1.15, size=n_right),
    )

    # Sparse extreme outliers matching reference top green & bottom purple dots
    out_x = np.array([
        0.68, 0.84, 1.20, 0.90, 1.03, 1.12, 0.59, 0.39, 0.00, 0.01,
        -0.04, -0.03, 0.16, 0.22, 0.27, 0.57, 0.69, 1.20, 0.87, 0.92,
        1.43, 0.40, 0.61, 0.63,
    ])
    out_y = np.array([
        1.76, 1.84, 1.92, 1.65, 1.69, 1.66, 1.64, 1.56, 1.39, 1.38,
        -0.96, -0.82, -0.99, -0.80, -0.81, -0.74, -0.66, -0.52, -0.37, -0.38,
        0.81, -0.49, -0.53, -0.50,
    ])

    x = np.concatenate([x_main, x_zero, x_right])
    y = np.concatenate([y_main, y_zero, y_right])

    # Keep inside plot bounds cleanly
    mask = (x >= -0.09) & (x <= 1.44) & (y >= -0.995) & (y <= 1.95)
    x = x[mask]
    y = y[mask]

    # Slight vertical cap at high y so top edge has crisp natural envelope
    top_cap = 1.42 + 0.30 * np.clip(x, 0.0, 1.25)
    keep_top = (y <= top_cap) | (rng.random(len(x)) < 0.03)
    x = np.concatenate([x[keep_top], out_x])
    y = np.concatenate([y[keep_top], out_y])
    return x, y


def main():
    rng = np.random.default_rng(20261225)
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    fig = plt.figure(figsize=(4.53, 4.19), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.24, 0.23, 0.57, 0.62], facecolor="#FFFFFF")

    # Scatter cloud colored by vertical residual relative to the reference curve
    xs, ys = _generate_scatter_cloud(rng)
    resid = ys - _curve_fn(np.clip(xs, -0.10, 1.43))

    # Draw near-white points first so outer saturated points stay crisp
    order = np.argsort(np.abs(resid))
    xs, ys, resid = xs[order], ys[order], resid[order]

    cmap = _build_cmap()
    norm = TwoSlopeNorm(vmin=-1.15, vcenter=0.0, vmax=0.78)
    ax.scatter(
        xs,
        ys,
        c=resid,
        cmap=cmap,
        norm=norm,
        s=12.5,
        edgecolors="none",
        alpha=0.93,
        zorder=2,
        rasterized=False,
    )

    # Dashed reference gridlines at x=0, 1 and y=0, 1
    grid_kw = dict(color="#A3A3A3", linestyle=(0, (3.2, 2.0)), linewidth=1.2, zorder=3)
    for gx in (0.0, 1.0):
        ax.axvline(gx, **grid_kw)
    for gy in (0.0, 1.0):
        ax.axhline(gy, **grid_kw)

    # Smooth boundary curve
    cx = np.linspace(-0.085, 1.42, 300)
    cy = _curve_fn(cx)
    ax.plot(cx, cy, color="#0B0B0B", linewidth=1.75, solid_capstyle="round", zorder=4)

    # Highlighted summary markers (x, y, xerr, yerr)
    markers = np.array([
        [0.000, -0.020, 0.000, 0.000],
        [-0.006, 0.670, 0.000, 0.100],
        [0.000, 1.150, 0.000, 0.055],
        [0.025, 0.900, 0.000, 0.145],
        [0.095, 1.070, 0.000, 0.045],
        [0.135, 1.245, 0.068, 0.220],
        [0.232, 1.180, 0.000, 0.040],
        [0.238, 1.355, 0.000, 0.045],
        [0.345, 1.140, 0.000, 0.105],
        [0.475, 0.860, 0.048, 0.115],
        [0.578, 1.400, 0.145, 0.060],
        [0.602, 0.725, 0.000, 0.120],
        [0.720, 1.070, 0.065, 0.125],
        [0.765, 1.310, 0.000, 0.085],
        [0.905, 1.160, 0.000, 0.040],
        [0.912, 1.300, 0.052, 0.210],
        [0.935, 0.970, 0.000, 0.030],
        [1.152, 1.260, 0.000, 0.105],
    ])
    ax.errorbar(
        markers[:, 0],
        markers[:, 1],
        xerr=np.where(markers[:, 2] > 0, markers[:, 2], np.nan),
        yerr=np.where(markers[:, 3] > 0, markers[:, 3], np.nan),
        fmt="none",
        ecolor="#111111",
        elinewidth=1.2,
        capsize=0,
        zorder=5,
    )
    ax.scatter(
        markers[:, 0],
        markers[:, 1],
        s=36,
        facecolor="#F4F2DA",
        edgecolor="#151515",
        linewidths=0.95,
        zorder=6,
    )

    # Axes limits, ticks, and crisp full box frame
    ax.set_xlim(-0.20, 1.50)
    ax.set_ylim(-1.00, 2.00)
    ax.set_xticks([0, 1])
    ax.set_yticks([-1, 0, 1, 2])
    ax.tick_params(
        axis="both",
        which="major",
        labelsize=13,
        length=4.5,
        width=0.95,
        pad=5,
        color="#111111",
        labelcolor="#111111",
        direction="out",
    )
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.95)

    # Chinese-localized, domain-desensitized labels
    ax.set_xlabel("表层信号强度", fontsize=14, color="#111111", labelpad=10)
    ax.set_ylabel("通道 A 响应强度", fontsize=14, color="#111111", labelpad=9)

    ax_r = ax.twinx()
    ax_r.set_ylim(-1.00, 2.00)
    ax_r.set_yticks([])
    ax_r.set_ylabel("通道 B 响应强度", fontsize=14, color="#111111", labelpad=14)
    for spine in ax_r.spines.values():
        spine.set_visible(False)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
