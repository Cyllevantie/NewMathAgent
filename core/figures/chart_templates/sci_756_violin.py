# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter, LogLocator, NullFormatter
import numpy as np
from scipy.stats import gaussian_kde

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


# Reference-matched 11-category palette (alternating saturated / soft pairs across spectrum)
_REF_COLORS = [
    "#3AD080",  # 前端域 (green)
    "#9CF0A3",  # 外沿域 (pale mint)
    "#20CEFB",  # 内环域 (bright cyan)
    "#9DC8E2",  # 内核域 (soft dusty blue)
    "#99CE54",  # 中心存储域 (lime green)
    "#F95B3E",  # 中继枢纽 (coral red-orange)
    "#FC4E12",  # 动态调控域 (deep orange-red)
    "#F856DA",  # 中段核心 (vivid magenta)
    "#FCA8CB",  # 底层输出 (soft pink)
    "#FFBF21",  # 桥接层 (amber gold)
    "#FFE008",  # 协同阵列 (bright yellow)
]

_CATEGORIES = [
    "前端域",
    "外沿域",
    "内环域",
    "内核域",
    "存储域",
    "中继域",
    "调控域",
    "中段域",
    "底层域",
    "桥接层",
    "协同域",
]


def _lighten(hex_or_rgb, factor=0.38):
    rgb = np.array(to_rgb(hex_or_rgb), dtype=float)
    return tuple(np.clip(rgb + (1.0 - rgb) * factor, 0.0, 1.0))


def _resolve_colors(n: int) -> list:
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [cmap(v) for v in np.linspace(0.06, 0.94, n)]
    if pal_env or cust_env:
        base = list(get_palette("auto"))
        if len(base) >= n:
            return base[:n]
        if len(base) >= 2:
            cmap = LinearSegmentedColormap.from_list("nma_custom", base)
            cols = [cmap(v) for v in np.linspace(0.03, 0.97, n)]
            return [cols[i] if i not in (1, 3, 8) else _lighten(cols[i], 0.25) for i in range(n)]
        c0 = base[0]
        return [_lighten(c0, 0.08 * (i % 4)) for i in range(n)]
    return _REF_COLORS[:n]


def _sample_mixture(rng, specs, n_total, clip_lo=None, clip_hi=None, outliers=None):
    """Draw a synthetic sample from a Gaussian mixture with optional outlier points."""
    weights = np.array([s[0] for s in specs], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(n_total, weights)
    parts = [rng.normal(mu, sd, size=c) for (_, mu, sd), c in zip(specs, counts) if c > 0]
    if outliers:
        for om, osd, oc in outliers:
            parts.append(rng.normal(om, osd, size=oc))
    vals = np.concatenate(parts)
    if clip_lo is not None or clip_hi is not None:
        lo = clip_lo if clip_lo is not None else -np.inf
        hi = clip_hi if clip_hi is not None else np.inf
        vals = np.clip(vals, lo, hi)
    return vals


def _generate_data(seed: int = 42):
    rng = np.random.default_rng(seed)

    # Row 0: log10(脉冲频率 / Hz)
    rate_specs = [
        # 前端域: wide lower bulb ~0.4-3 Hz, med ~2.6
        ([(0.44, 0.14, 0.42), (0.36, 0.65, 0.42), (0.20, 1.25, 0.30)], -0.92, 1.90, [(1.65, 0.10, 6)]),
        # 外沿域: similar lower bulb, med ~2.6
        ([(0.44, 0.16, 0.40), (0.36, 0.64, 0.44), (0.20, 1.22, 0.28)], -0.92, 1.85, None),
        # 内环域: wide bottom bulb ~0.3-2.5, skinny tall upper tail to 130
        ([(0.58, 0.16, 0.38), (0.24, 0.72, 0.34), (0.18, 1.56, 0.30)], -0.90, 2.16, [(1.98, 0.08, 12)]),
        # 内核域: shifted high, med ~19, broad lower tail
        ([(0.22, 0.32, 0.55), (0.42, 1.20, 0.34), (0.36, 1.56, 0.26)], -0.92, 2.16, [(2.06, 0.10, 5)]),
        # 中心存储域: bell-shaped around 5 Hz
        ([(0.25, 0.02, 0.42), (0.52, 0.72, 0.34), (0.23, 1.18, 0.30)], -0.92, 1.92, None),
        # 中继枢纽: dense middle ~6-10 Hz with skinny upper tail to 120
        ([(0.24, 0.08, 0.44), (0.54, 0.88, 0.32), (0.22, 1.48, 0.34)], -0.92, 2.15, [(1.98, 0.09, 10)]),
        # 动态调控域: dense rounded core around 6.5 Hz
        ([(0.22, 0.22, 0.42), (0.56, 0.84, 0.32), (0.22, 1.28, 0.30)], -0.88, 2.02, [(-0.72, 0.10, 4)]),
        # 中段核心: tall broad violin spanning 0.3-120
        ([(0.28, 0.24, 0.45), (0.40, 0.96, 0.36), (0.32, 1.50, 0.32)], -0.90, 2.15, None),
        # 底层输出: shifted slightly higher, med ~12
        ([(0.22, 0.32, 0.45), (0.42, 1.08, 0.36), (0.36, 1.58, 0.32)], -0.90, 2.22, [(2.08, 0.08, 6)]),
        # 桥接层: med ~12, dense upper core
        ([(0.22, 0.38, 0.42), (0.46, 1.10, 0.34), (0.32, 1.56, 0.28)], -0.88, 2.12, [(2.12, 0.08, 4)]),
        # 协同阵列: distinctly bimodal (lower lobe ~2 Hz, tall upper lobe ~25-150 Hz)
        ([(0.52, 0.26, 0.36), (0.22, 0.98, 0.32), (0.26, 1.72, 0.34)], -0.58, 2.34, [(2.18, 0.08, 14)]),
    ]
    rate_data = [
        10.0 ** _sample_mixture(rng, sp, n_total=1150, clip_lo=lo, clip_hi=hi, outliers=out)
        for sp, lo, hi, out in rate_specs
    ]

    # Row 1: 峰谷时宽 (ms)
    trough_specs = [
        # 前端域: plump lobe ~0.72, smaller lower shoulder ~0.25
        ([(0.16, 0.24, 0.09), (0.64, 0.72, 0.19), (0.20, 1.08, 0.16)], 0.06, 1.46, None),
        # 外沿域: lobe ~0.68, small lower shoulder ~0.26, sparse high dots
        ([(0.18, 0.26, 0.09), (0.68, 0.67, 0.17), (0.14, 1.05, 0.15)], 0.07, 1.42, [(1.62, 0.12, 5)]),
        # 内环域: tall broad spread 0.1-1.6
        ([(0.28, 0.32, 0.13), (0.40, 0.72, 0.20), (0.32, 1.18, 0.22)], 0.05, 1.65, [(1.74, 0.03, 4)]),
        # 内核域: plump bottom teardrop ~0.28, long sparse upper tail
        ([(0.66, 0.26, 0.08), (0.24, 0.48, 0.16), (0.10, 0.85, 0.20)], 0.07, 1.35, [(1.18, 0.09, 5)]),
        # 中心存储域: lobe ~0.48, upper shoulder ~0.85-1.25
        ([(0.50, 0.36, 0.14), (0.34, 0.64, 0.16), (0.16, 1.04, 0.18)], 0.07, 1.45, None),
        # 中继枢纽: plump lobe ~0.55, lower shoulder ~0.24, tail up to 1.25
        ([(0.14, 0.24, 0.08), (0.72, 0.55, 0.14), (0.14, 0.90, 0.18)], 0.06, 1.30, [(1.48, 0.04, 2)]),
        # 动态调控域: wide bottom lobe ~0.24, narrow tail up to 1.0
        ([(0.62, 0.23, 0.06), (0.26, 0.50, 0.12), (0.12, 0.75, 0.14)], 0.07, 1.12, [(1.38, 0.06, 3)]),
        # 中段核心: very plump bottom ~0.22, skinny tail up to 1.05, high outliers
        ([(0.66, 0.21, 0.06), (0.22, 0.44, 0.14), (0.12, 0.76, 0.16)], 0.07, 1.08, [(1.38, 0.14, 6), (1.72, 0.03, 2)]),
        # 底层输出: very wide bottom ~0.19, thin neck up to 1.0
        ([(0.70, 0.19, 0.05), (0.20, 0.38, 0.14), (0.10, 0.72, 0.16)], 0.07, 1.06, [(1.25, 0.06, 4)]),
        # 桥接层: compact wide bottom bulb 0.12-0.42
        ([(0.78, 0.20, 0.06), (0.18, 0.38, 0.10), (0.04, 0.58, 0.10)], 0.08, 0.84, None),
        # 协同阵列: strongly bimodal! wide bottom bulb 0.22 + elongated upper lobe 0.85-1.50
        ([(0.56, 0.21, 0.07), (0.16, 0.55, 0.16), (0.28, 1.02, 0.26)], 0.07, 1.72, [(1.62, 0.08, 6)]),
    ]
    trough_data = [
        _sample_mixture(rng, sp, n_total=1150, clip_lo=lo, clip_hi=hi, outliers=out)
        for sp, lo, hi, out in trough_specs
    ]

    # Row 2: 间隔变异系数 (CV)
    cv_specs = [
        # 前端域
        ([(0.78, 0.82, 0.22), (0.22, 0.92, 0.30)], 0.32, 1.62, [(0.06, 0.03, 5)]),
        # 外沿域
        ([(0.82, 0.94, 0.19), (0.18, 0.90, 0.26)], 0.38, 1.56, None),
        # 内环域: upper plump core ~1.0, thin downward tail
        ([(0.72, 1.00, 0.20), (0.28, 0.68, 0.25)], 0.12, 1.58, [(0.06, 0.03, 5), (1.70, 0.03, 2)]),
        # 内核域
        ([(0.74, 0.64, 0.22), (0.26, 0.82, 0.26)], 0.15, 1.40, None),
        # 中心存储域
        ([(0.72, 1.00, 0.24), (0.28, 1.12, 0.28)], 0.38, 1.75, [(0.22, 0.03, 2)]),
        # 中继枢纽
        ([(0.76, 0.94, 0.20), (0.24, 0.86, 0.32)], 0.16, 1.58, [(1.68, 0.05, 4), (1.98, 0.02, 1)]),
        # 动态调控域
        ([(0.74, 0.90, 0.21), (0.26, 0.66, 0.22)], 0.16, 1.52, None),
        # 中段核心
        ([(0.72, 0.76, 0.25), (0.28, 0.88, 0.30)], 0.06, 1.56, [(1.80, 0.09, 5)]),
        # 底层输出
        ([(0.72, 0.71, 0.24), (0.28, 0.84, 0.30)], 0.06, 1.50, [(1.64, 0.04, 2)]),
        # 桥接层
        ([(0.82, 0.66, 0.21), (0.18, 0.84, 0.24)], 0.20, 1.40, None),
        # 协同阵列: diamond-shaped dense bulb around 0.85 with narrow tails
        ([(0.72, 0.84, 0.14), (0.28, 0.78, 0.34)], 0.14, 1.62, [(1.52, 0.06, 5)]),
    ]
    cv_data = [
        _sample_mixture(rng, sp, n_total=1150, clip_lo=lo, clip_hi=hi, outliers=out)
        for sp, lo, hi, out in cv_specs
    ]

    return [rate_data, trough_data, cv_data]


def _draw_sina_violin_row(ax, datasets, colors, rng, is_log=False, ylim=None):
    """Draw a row of Cell-style dense translucent sina-violin scatter clouds + IQR box + median dot."""
    max_half_w = 0.425
    box_w = 0.21
    spine_color = "#363632"

    for i, vals in enumerate(datasets):
        col = colors[i]
        # Compute KDE in display space (log10 for log axis, linear otherwise)
        coord = np.log10(vals) if is_log else vals
        lo, hi = float(np.percentile(coord, 0.1)), float(np.percentile(coord, 99.9))
        grid = np.linspace(lo, hi, 220)
        kde = gaussian_kde(coord, bw_method=0.21)
        dens_grid = kde(grid)
        dmax = dens_grid.max() if dens_grid.max() > 0 else 1.0
        dens = np.interp(coord, grid, dens_grid) / dmax

        # Smooth edge modulation for crisp watercolor-violin contour
        hw = max_half_w * (dens ** 0.86)
        hw = np.maximum(hw, 0.016)

        u = rng.uniform(-1.0, 1.0, size=len(vals))
        xs = i + u * hw
        ax.scatter(
            xs,
            vals,
            s=40,
            color=col,
            alpha=0.11,
            edgecolors="none",
            linewidths=0,
            zorder=2,
            rasterized=True,
        )

        # Overlay compact box-and-whisker stats
        q25, med, q75 = np.percentile(coord, [25, 50, 75])
        iqr = q75 - q25
        w_lo_c = max(float(coord.min()), q25 - 1.5 * iqr)
        w_hi_c = min(float(coord.max()), q75 + 1.5 * iqr)

        if is_log:
            y_q25, y_med, y_q75 = 10.0 ** q25, 10.0 ** med, 10.0 ** q75
            y_wlo, y_whi = 10.0 ** w_lo_c, 10.0 ** w_hi_c
        else:
            y_q25, y_med, y_q75 = q25, med, q75
            y_wlo, y_whi = w_lo_c, w_hi_c

        # Whisker line
        ax.plot([i, i], [y_wlo, y_whi], color="#42423E", lw=1.75, solid_capstyle="butt", zorder=4)
        # Gray IQR bar
        ax.add_patch(
            Rectangle(
                (i - box_w / 2.0, y_q25),
                box_w,
                y_q75 - y_q25,
                facecolor="#8F8F8B",
                edgecolor="none",
                zorder=5,
            )
        )
        # White median circle with dark ring
        ax.scatter(
            [i],
            [y_med],
            s=74,
            facecolor="#FFFFFF",
            edgecolor="#141414",
            linewidths=2.0,
            zorder=6,
        )

    ax.set_xlim(-0.68, len(datasets) - 0.56)
    if ylim is not None:
        ax.set_ylim(*ylim)

    # Clean Cell-style axes (left & bottom spines only, inward ticks)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(spine_color)
    ax.spines["bottom"].set_color(spine_color)
    ax.spines["left"].set_linewidth(1.9)
    ax.spines["bottom"].set_linewidth(1.9)

    ax.tick_params(
        axis="both",
        which="major",
        direction="in",
        length=4.5,
        width=1.75,
        color=spine_color,
        labelsize=13.5,
        pad=5,
    )
    ax.tick_params(
        axis="y",
        which="minor",
        direction="in",
        length=2.8,
        width=1.1,
        color=spine_color,
    )
    ax.set_xticks(np.arange(len(datasets)))


def _build_figure(seed: int = 42):
    # Match reference image aspect ratio: 1229 x 1435 (AR = 0.856)
    fig = plt.figure(figsize=(6.85, 8.0), facecolor="#FFFFFF")

    # Exact row positions matching reference spine coordinates
    left = 0.205
    width = 0.752
    height = 0.220
    bottoms = [0.712, 0.450, 0.184]  # top, middle, bottom

    axes = [fig.add_axes([left, b, width, height]) for b in bottoms]
    colors = _resolve_colors(len(_CATEGORIES))
    all_data = _generate_data(seed=seed)
    rng = np.random.default_rng(seed + 101)

    # Row 0: log-scale pulse rate
    ax0 = axes[0]
    ax0.set_yscale("log")
    _draw_sina_violin_row(ax0, all_data[0], colors, rng, is_log=True, ylim=(0.115, 240.0))
    ax0.yaxis.set_major_locator(FixedLocator([1.0, 10.0, 100.0]))
    ax0.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{int(round(y))}" if y >= 1 else f"{y:g}"))
    ax0.yaxis.set_minor_locator(LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=24))
    ax0.yaxis.set_minor_formatter(NullFormatter())
    ax0.set_ylabel("脉冲频率 (Hz)", fontsize=14.5, color="#232320", labelpad=8)
    ax0.set_xticklabels([])

    # Row 1: peak-to-trough duration
    ax1 = axes[1]
    _draw_sina_violin_row(ax1, all_data[1], colors, rng, is_log=False, ylim=(0.0, 1.86))
    ax1.yaxis.set_major_locator(FixedLocator([0.0, 0.5, 1.0, 1.5]))
    ax1.yaxis.set_major_formatter(FuncFormatter(lambda y, _: "0" if y == 0 else ("1" if y == 1.0 else f"{y:g}")))
    ax1.set_ylabel("峰谷时宽 (ms)", fontsize=14.5, color="#232320", labelpad=8)
    ax1.set_xticklabels([])

    # Row 2: CV of inter-event interval
    ax2 = axes[2]
    _draw_sina_violin_row(ax2, all_data[2], colors, rng, is_log=False, ylim=(0.0, 2.06))
    ax2.yaxis.set_major_locator(FixedLocator([0.0, 0.5, 1.0, 1.5, 2.0]))
    ax2.yaxis.set_major_formatter(FuncFormatter(lambda y, _: f"{int(round(y))}" if abs(y - round(y)) < 1e-6 else f"{y:g}"))
    ax2.set_ylabel("间隔变异系数 (CV)", fontsize=14.5, color="#232320", labelpad=8)
    ax2.set_xticklabels(_CATEGORIES, rotation=58, ha="right", va="top", fontsize=11.0, color="#1F1F1D")
    ax2.tick_params(axis="x", which="major", pad=10)

    # Top-left bold panel label (matching reference placement)
    fig.text(0.036, 0.955, "K", fontsize=23, fontweight="bold", color="#0B0B0B", ha="left", va="center")

    # Tiny invisible corner anchors so bbox_inches="tight" locks the exact 0.856 aspect ratio
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = _build_figure(seed=42)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
