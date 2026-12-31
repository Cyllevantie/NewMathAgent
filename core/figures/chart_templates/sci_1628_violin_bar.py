import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch
from scipy.stats import gaussian_kde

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


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )


def _build_colors():
    recolor = _is_recolor_mode()
    if recolor:
        cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
        if cmap_name and not (
            os.environ.get("NMA_FIG_PALETTE", "").strip()
            or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        ):
            cm = plt.get_cmap(cmap_name)
            b_cols = [cm(v) for v in (0.15, 0.40, 0.65, 0.88)]
            c_cols = [cm(v) for v in np.linspace(0.10, 0.90, 6)]
            d_cols = [cm(v) for v in np.linspace(0.08, 0.94, 7)]
            scatter_grey = cm(0.50)
        else:
            pal = get_palette("auto")
            if len(pal) < 8:
                pal = (list(pal) * 4)[:12]
            b_cols = [pal[0], pal[1], pal[2], pal[3]]
            c_cols = [pal[i % len(pal)] for i in range(6)]
            d_cols = [pal[(i + 1) % len(pal)] for i in range(7)]
            scatter_grey = pal[2]
        return b_cols, c_cols, d_cols, scatter_grey

    # Probed reference colors from d09184.png
    b_cols = ["#E3221C", "#009988", "#367EB8", "#FFA61A"]
    c_cols = ["#EA565B", "#A056A7", "#68A12C", "#2B3189", "#75501D", "#00ADC5"]
    d_cols = ["#EA565B", "#FFA61A", "#A056A7", "#F781BF", "#2B3189", "#75501D", "#00ADC5"]
    scatter_grey = "#B9B8B8"
    return b_cols, c_cols, d_cols, scatter_grey


def _sample_dist(rng, n, mean_val, spread, tail_hi=None):
    """Generate realistic positive right-skewed normalized expression values."""
    if mean_val <= 0.03 and spread <= 0.06:
        vals = np.abs(rng.normal(0.015, max(0.015, spread), size=n))
        return np.clip(vals, 0.0, 0.35)
    # Gamma-like skewed distribution centered near mean_val
    vals = rng.normal(mean_val, spread, size=n)
    # Add mild positive tail for realism
    if tail_hi is not None and tail_hi > mean_val:
        hi_mask = rng.random(n) < 0.18
        vals[hi_mask] = rng.uniform(mean_val, tail_hi, size=hi_mask.sum())
    vals = np.clip(vals, 0.0, tail_hi if tail_hi is not None else max(0.5, mean_val + 2.5 * spread))
    # Keep a few near-zero points for very low expression cases
    if mean_val < 0.25:
        zero_mask = rng.random(n) < 0.30
        vals[zero_mask] = np.clip(np.abs(rng.normal(0.01, 0.025, size=zero_mask.sum())), 0.0, 0.12)
    return vals


def _draw_violin(
    ax,
    x_pos,
    vals,
    color,
    width=0.72,
    dot_size=5.2,
    mean_size=11.0,
    err_lw=0.75,
    rng=None,
    edge_lw=0.45,
    show_dots=True,
    ymax_clip=3.2,
    zorder_base=2,
):
    """Draw a Nature-style borderless filled KDE violin with hollow dots and black mean±SEM."""
    vals = np.asarray(vals, dtype=float)
    n = vals.size
    if n == 0:
        return

    vmin, vmax = float(vals.min()), float(vals.max())
    if vmax - vmin < 1e-4 or np.std(vals) < 1e-4:
        # Degenerate sliver at near-zero
        y_line = np.array([max(0.0, vmin - 0.02), min(ymax_clip, vmax + 0.04)])
        half = width * 0.42
        ax.fill_betweenx(y_line, x_pos - half, x_pos + half, color=color, lw=0, zorder=zorder_base)
    else:
        pad = max(0.06, 0.28 * np.std(vals))
        lo = max(0.0, vmin - 0.35 * pad)
        hi = min(ymax_clip, vmax + 0.75 * pad)
        if hi <= lo + 0.05:
            hi = lo + 0.08
        grid = np.linspace(lo, hi, 80)
        try:
            bw = 0.52 if n >= 8 else 0.72
            kde = gaussian_kde(vals, bw_method=bw)
            dens = kde(grid)
        except Exception:
            dens = np.exp(-0.5 * ((grid - vals.mean()) / max(0.08, np.std(vals))) ** 2)
        dmax = dens.max()
        if dmax > 0:
            dens = dens / dmax * (width * 0.5)
        ax.fill_betweenx(
            grid,
            x_pos - dens,
            x_pos + dens,
            color=color,
            edgecolor="none",
            linewidth=0,
            alpha=0.98,
            zorder=zorder_base,
        )

    if show_dots and rng is not None:
        jit = rng.normal(0.0, width * 0.13, size=n)
        jit = np.clip(jit, -width * 0.34, width * 0.34)
        ax.scatter(
            x_pos + jit,
            vals,
            s=dot_size,
            facecolors="none",
            edgecolors="#303030",
            linewidths=edge_lw,
            alpha=0.80,
            zorder=zorder_base + 1,
        )

    mean_v = float(np.mean(vals))
    sem_v = float(np.std(vals, ddof=1) / np.sqrt(n)) if n > 1 else 0.0
    if sem_v > 0.015:
        ax.errorbar(
            x_pos,
            mean_v,
            yerr=sem_v,
            fmt="o",
            color="#000000",
            ecolor="#000000",
            elinewidth=err_lw,
            capsize=1.8,
            capthick=err_lw,
            markersize=np.sqrt(mean_size),
            zorder=zorder_base + 2,
        )
    else:
        ax.scatter(
            [x_pos],
            [mean_v],
            s=mean_size,
            color="#000000",
            zorder=zorder_base + 2,
        )


def _clean_axes(ax, show_left=True, show_bottom=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(show_left)
    ax.spines["bottom"].set_visible(show_bottom)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#181818")
        ax.spines[sp].set_linewidth(0.75)
    ax.tick_params(direction="out", length=2.8, width=0.7, colors="#181818", pad=2.0)


def _build_panel_a(fig, scatter_grey, rng):
    """Panel a: Mean signal level comparison between zones."""
    # Common cloud of ~68 background signals with realistic positive correlation
    n_bg = 68
    base_low = rng.beta(1.1, 4.0, size=40) * 0.42
    base_mid = rng.beta(1.6, 2.2, size=28) * 1.45
    x_colon = np.concatenate([base_low, base_mid])
    y_air = np.clip(x_colon * rng.uniform(0.55, 1.05, size=n_bg) + rng.normal(0.02, 0.09, size=n_bg), 0.0, 1.25)
    # Match a few characteristic outliers seen in reference
    extra_x = np.array([1.15, 1.40, 1.65, 2.22, 0.96, 1.04, 0.72, 0.56, 0.45])
    extra_y = np.array([0.82, 1.15, 0.99, 1.20, 0.80, 0.59, 0.58, 0.52, 0.70])
    x_colon = np.concatenate([x_colon, extra_x])
    y_air = np.concatenate([y_air, extra_y])

    x_si = np.clip(x_colon * rng.uniform(0.78, 1.18, size=x_colon.size) + rng.normal(0.0, 0.04, size=x_colon.size), 0.0, 2.26)
    x_si[-extra_x.size:] = np.array([1.05, 1.33, 1.63, 2.22, 0.75, 1.10, 0.55, 0.45, 0.36])

    fig.text(
        0.242,
        0.972,
        "单元群中各类信号的平均响应水平",
        ha="center",
        va="top",
        fontsize=10.2,
        color="#111111",
    )

    specs = [
        {
            "rect": [0.044, 0.735, 0.180, 0.198],
            "x": x_colon,
            "y": y_air,
            "xlabel": "下游区",
            "ylabel": "通道一",
            "highlights": [
                ("指标A", 0.16, 1.25, (0.24, 1.27), "left", "bottom"),
                ("指标C", 0.34, 0.04, (0.20, 0.14), "left", "bottom"),
                ("指标B", 0.93, 0.05, (1.03, 0.08), "left", "bottom"),
            ],
        },
        {
            "rect": [0.262, 0.735, 0.180, 0.198],
            "x": x_si,
            "y": y_air,
            "xlabel": "上游区",
            "ylabel": "通道一",
            "highlights": [
                ("指标A", 0.14, 1.25, (0.22, 1.27), "left", "bottom"),
                ("指标B", 0.39, 0.05, (0.18, 0.15), "left", "bottom"),
                ("指标C", 1.05, 0.04, (1.13, 0.07), "left", "bottom"),
            ],
        },
    ]

    for sp in specs:
        ax = fig.add_axes(sp["rect"])
        _clean_axes(ax)
        ax.scatter(sp["x"], sp["y"], s=11, color=scatter_grey, alpha=0.88, edgecolors="none", zorder=2)
        for label, hx, hy, (tx, ty), ha, va in sp["highlights"]:
            ax.scatter([hx], [hy], s=18, color="#000000", edgecolors="none", zorder=4)
            ax.text(
                tx,
                ty,
                label,
                fontsize=8.8,
                color="#111111",
                ha=ha,
                va=va,
                zorder=5,
                bbox=dict(boxstyle="square,pad=0.06", facecolor="#FFFFFF", edgecolor="none", alpha=0.82),
            )
        ax.set_xlim(-0.12, 2.38)
        ax.set_ylim(-0.08, 1.48)
        ax.set_xticks([0, 0.5, 1.0, 1.5, 2.0])
        ax.set_xticklabels(["0", "0.5", "1.0", "1.5", "2.0"], fontsize=8.0)
        ax.set_yticks([0, 0.5, 1.0, 1.5])
        ax.set_yticklabels(["0", "0.5", "1.0", "1.5"], fontsize=8.0)
        ax.set_xlabel(sp["xlabel"], fontsize=9.2, labelpad=2.5, color="#111111")
        ax.set_ylabel(sp["ylabel"], fontsize=9.2, labelpad=2.5, color="#111111")


def _build_panel_b(fig, b_cols, rng):
    """Panel b: 6x2 grid of grouped violin panels across 12 zones and 6 cluster groups."""
    # Legend above right panel (matching original layout)
    sig_names = ["指标A", "指标B", "指标C", "指标D"]
    leg_x0 = 0.492
    leg_y = 0.955
    for idx, (sname, scol) in enumerate(zip(sig_names, b_cols)):
        bx = leg_x0 + idx * 0.056
        rect = FancyBboxPatch(
            (bx, leg_y),
            0.0095,
            0.021,
            boxstyle="square,pad=0",
            transform=fig.transFigure,
            facecolor=scol,
            edgecolor="none",
            clip_on=False,
        )
        fig.patches.append(rect)
        # Tiny black dot inside swatch (just like original!)
        fig.text(bx + 0.00475, leg_y + 0.0102, "●", fontsize=3.8, color="#000000", ha="center", va="center")
        fig.text(bx + 0.013, leg_y + 0.0102, sname, fontsize=8.8, color="#111111", ha="left", va="center")

    cluster_labels = ["簇群1", "簇群2", "调节簇", "甲类其他", "乙类存量", "乙类驻留"]

    # Data table: dict[facet_name] -> list of 6 cluster entries, each entry is list of 4 tuples (mean, spread, tail_hi, n) or None
    # Colors order: [指标A (red), 指标B (teal), 指标C (blue), 指标D (orange)]
    z = (0.02, 0.03, 0.14, 10)
    z_tiny = (0.04, 0.04, 0.22, 10)

    def _entry(a=z, b=z, c=z, d=z):
        return [a, b, c, d]

    facets = [
        # Row 0
        (
            0, 0, "通道一",
            [
                None,  # 簇群1 missing
                _entry(a=(0.58, 0.34, 1.75, 13), b=z, c=z, d=z),
                _entry(a=(0.64, 0.32, 1.65, 14), b=(0.14, 0.14, 0.72, 12), c=z, d=z),
                _entry(a=(0.24, 0.22, 1.08, 12), b=z_tiny, c=z, d=z),
                _entry(a=(0.35, 0.36, 1.98, 14), b=(0.12, 0.12, 0.58, 12), c=z, d=z),
                _entry(a=(1.60, 0.38, 2.85, 16), b=z, c=z, d=z_tiny),
            ],
        ),
        (
            0, 1, "顶层域",
            [
                _entry(a=(0.12, 0.12, 0.62, 10), b=z, c=z, d=z),
                None,
                _entry(a=(0.28, 0.28, 1.48, 12), b=(0.10, 0.10, 0.48, 10), c=z, d=z),
                _entry(a=(0.14, 0.13, 0.58, 10), b=z, c=z, d=z),
                _entry(a=(0.12, 0.11, 0.52, 10), b=z, c=z, d=z),
                _entry(a=(0.22, 0.24, 1.52, 12), b=z, c=z, d=z),
            ],
        ),
        # Row 1
        (
            1, 0, "核心区 P+ (内层)",
            [
                _entry(a=(1.05, 0.55, 2.75, 15), b=z, c=z, d=z),
                _entry(a=(0.90, 0.45, 2.42, 14), b=z, c=z, d=z),
                _entry(a=(1.02, 0.50, 2.65, 16), b=(0.38, 0.34, 1.72, 12), c=z, d=z),
                _entry(a=(0.72, 0.48, 2.45, 14), b=(0.10, 0.12, 0.68, 10), c=z, d=z),
                _entry(a=(0.14, 0.16, 1.02, 12), b=z, c=z, d=z),
                _entry(a=(0.16, 0.18, 1.15, 12), b=z, c=z, d=z),
            ],
        ),
        (
            1, 1, "接口区",
            [
                _entry(a=(0.34, 0.28, 1.32, 12), b=(0.14, 0.14, 0.65, 11), c=z, d=z),
                _entry(a=(0.72, 0.40, 2.08, 14), b=(0.82, 0.52, 2.75, 14), c=z, d=z),
                _entry(a=(0.70, 0.40, 2.15, 14), b=(0.34, 0.30, 1.58, 12), c=z, d=z),
                _entry(a=(0.35, 0.30, 1.48, 12), b=(0.24, 0.22, 1.05, 11), c=z, d=z),
                _entry(a=(0.14, 0.14, 0.68, 10), b=(0.44, 0.32, 1.55, 12), c=z, d=z),
                _entry(a=(0.32, 0.28, 1.42, 12), b=(0.34, 0.32, 1.62, 12), c=z, d=z),
            ],
        ),
        # Row 2
        (
            2, 0, "核心区 P- (外层)",
            [
                _entry(a=(0.66, 0.36, 1.88, 13), b=z, c=z, d=z),
                _entry(a=(0.52, 0.36, 1.85, 13), b=z, c=z, d=z),
                _entry(a=(0.46, 0.34, 1.80, 13), b=z, c=z, d=z),
                _entry(a=(0.34, 0.28, 1.45, 12), b=z_tiny, c=z, d=z),
                _entry(a=(0.70, 0.34, 1.82, 13), b=z, c=z, d=z),
                _entry(a=(1.02, 0.40, 2.40, 15), b=z, c=z, d=z),
            ],
        ),
        (
            2, 1, "上游区",
            [
                _entry(a=(0.14, 0.12, 0.55, 11), b=(0.24, 0.20, 0.88, 12), c=(0.95, 0.34, 1.85, 14), d=z),
                _entry(a=(0.18, 0.15, 0.72, 11), b=(0.20, 0.18, 0.82, 11), c=(0.82, 0.38, 2.15, 14), d=z),
                _entry(a=(0.10, 0.10, 0.42, 10), b=(0.16, 0.14, 0.62, 10), c=(0.72, 0.34, 1.78, 13), d=z),
                _entry(a=(0.06, 0.07, 0.32, 10), b=(0.14, 0.12, 0.52, 10), c=(0.46, 0.26, 1.32, 12), d=z),
                _entry(a=(0.08, 0.08, 0.38, 10), b=(0.18, 0.16, 0.68, 11), c=(0.85, 0.34, 1.98, 14), d=z),
                _entry(a=(0.08, 0.08, 0.40, 10), b=(0.22, 0.18, 0.76, 11), c=(0.94, 0.34, 2.02, 14), d=z),
            ],
        ),
        # Row 3
        (
            3, 0, "中枢段",
            [
                _entry(a=(0.24, 0.16, 0.72, 10), b=z, c=z, d=z),
                _entry(a=(0.56, 0.30, 1.42, 12), b=z, c=z, d=z),
                _entry(a=(0.50, 0.32, 1.62, 12), b=z, c=(0.22, 0.22, 1.15, 10), d=z),
                _entry(a=(0.24, 0.18, 0.85, 11), b=z, c=z, d=z),
                _entry(a=(0.42, 0.28, 1.38, 12), b=z, c=z, d=z),
                _entry(a=(0.72, 0.32, 1.72, 13), b=z, c=z, d=z),
            ],
        ),
        (
            3, 1, "下游区",
            [
                None,
                _entry(a=(0.08, 0.08, 0.35, 10), b=(0.22, 0.18, 0.78, 11), c=(0.38, 0.26, 1.25, 12), d=z),
                _entry(a=(0.14, 0.12, 0.52, 10), b=(0.42, 0.26, 1.35, 12), c=(0.12, 0.11, 0.48, 10), d=z),
                _entry(a=(0.08, 0.08, 0.32, 10), b=(0.22, 0.18, 0.72, 11), c=(0.15, 0.14, 0.58, 10), d=z),
                _entry(a=(0.14, 0.12, 0.48, 10), b=(0.82, 0.32, 1.48, 14), c=(0.12, 0.11, 0.52, 10), d=z),
                _entry(a=(0.08, 0.08, 0.34, 10), b=(0.86, 0.34, 1.78, 14), c=(0.20, 0.18, 0.82, 11), d=z),
            ],
        ),
        # Row 4
        (
            4, 0, "缓冲层",
            [
                _entry(a=(0.18, 0.16, 0.78, 10), b=z, c=z, d=z),
                _entry(a=(0.94, 0.48, 2.35, 13), b=z, c=z, d=z),
                _entry(a=(0.14, 0.12, 0.55, 10), b=z, c=z, d=z),
                _entry(a=(0.14, 0.13, 0.62, 10), b=z, c=z, d=z),
                _entry(a=(0.12, 0.10, 0.48, 10), b=z, c=z, d=z),
                _entry(a=(0.40, 0.36, 2.15, 12), b=z, c=z, d=z),
            ],
        ),
        (
            4, 1, "表层域",
            [
                _entry(a=z, b=z, c=None, d=(0.46, 0.24, 1.15, 11)),
                None,
                _entry(a=z, b=(0.14, 0.14, 0.62, 10), c=None, d=(0.72, 0.42, 2.18, 13)),
                _entry(a=z, b=(0.12, 0.12, 0.55, 10), c=None, d=(0.38, 0.26, 1.32, 11)),
                _entry(a=z, b=(0.42, 0.34, 1.82, 12), c=None, d=(0.24, 0.22, 1.28, 11)),
                _entry(a=z, b=(0.82, 0.46, 2.58, 14), c=None, d=(0.24, 0.22, 1.15, 11)),
            ],
        ),
        # Row 5
        (
            5, 0, "分支节点",
            [
                _entry(a=(0.62, 0.34, 1.75, 12), b=z, c=z, d=z),
                None,
                _entry(a=(0.46, 0.28, 1.48, 12), b=z, c=z, d=z),
                _entry(a=(0.40, 0.24, 1.28, 11), b=z, c=z, d=z),
                _entry(a=(0.20, 0.18, 0.92, 10), b=z, c=z, d=z),
                _entry(a=(0.86, 0.42, 2.42, 14), b=z, c=z, d=z),
            ],
        ),
        (
            5, 1, "主干道",
            [
                None,
                _entry(a=(0.14, 0.12, 0.58, 10), b=(0.26, 0.18, 0.85, 11), c=(0.26, 0.18, 0.82, 11), d=(0.74, 0.45, 2.65, 13)),
                _entry(a=(0.12, 0.10, 0.48, 10), b=(0.34, 0.24, 1.32, 12), c=(0.16, 0.14, 0.65, 10), d=(0.40, 0.30, 1.72, 12)),
                _entry(a=(0.06, 0.06, 0.28, 10), b=(0.10, 0.09, 0.42, 10), c=(0.10, 0.09, 0.42, 10), d=(0.12, 0.10, 0.45, 10)),
                _entry(a=(0.06, 0.06, 0.28, 10), b=(0.14, 0.12, 0.52, 10), c=(0.14, 0.12, 0.55, 10), d=(0.14, 0.12, 0.55, 10)),
                _entry(a=(0.06, 0.06, 0.28, 10), b=(0.10, 0.09, 0.42, 10), c=(0.10, 0.09, 0.42, 10), d=(0.10, 0.09, 0.42, 10)),
            ],
        ),
    ]

    col_x = [0.492, 0.744]
    ax_w = 0.244
    ax_h = 0.112
    row_y = [0.818, 0.675, 0.532, 0.389, 0.246, 0.103]
    offsets = [-0.30, -0.10, 0.10, 0.30]

    for r_idx, c_idx, title, entries in facets:
        ax = fig.add_axes([col_x[c_idx], row_y[r_idx], ax_w, ax_h])
        _clean_axes(ax, show_left=(c_idx == 0), show_bottom=True)

        for g_idx, g_entry in enumerate(entries):
            if g_entry is None:
                continue
            for s_idx, spec in enumerate(g_entry):
                if spec is None:
                    continue
                mean_v, spread, tail_hi, n_pts = spec
                vals = _sample_dist(rng, n_pts, mean_v, spread, tail_hi=tail_hi)
                _draw_violin(
                    ax,
                    g_idx + offsets[s_idx],
                    vals,
                    b_cols[s_idx],
                    width=0.25,
                    dot_size=3.8,
                    mean_size=8.2,
                    err_lw=0.68,
                    edge_lw=0.38,
                    rng=rng,
                    ymax_clip=3.18,
                )

        ax.set_xlim(-0.52, 5.52)
        ax.set_ylim(-0.18, 3.25)
        ax.set_title(title, fontsize=9.2, pad=2.5, color="#111111")

        if c_idx == 0:
            ax.set_yticks([0, 1, 2, 3])
            ax.set_yticklabels(["0", "1", "2", "3"], fontsize=7.8)
        else:
            ax.set_yticks([])

        if r_idx == 5:
            ax.set_xticks(range(6))
            ax.set_xticklabels(
                cluster_labels,
                rotation=36,
                ha="right",
                rotation_mode="anchor",
                fontsize=8.2,
                color="#111111",
            )
            ax.tick_params(axis="x", length=0, pad=2.5)
        else:
            ax.set_xticks([])

    # Shared y-axis label for panel b
    fig.text(
        0.463,
        0.515,
        "归一化响应强度",
        rotation=90,
        ha="center",
        va="center",
        fontsize=9.6,
        color="#111111",
    )


def _build_panel_c(fig, c_cols, rng):
    """Panel c: 指标A across 6 zones (17 violins total) with subtype labels and bracket bars."""
    ax = fig.add_axes([0.038, 0.476, 0.402, 0.178])
    _clean_axes(ax)

    groups = [
        ("通道一", c_cols[0], [("高活态", 0.92, 0.58, 2.95, 16), ("常稳态", 0.34, 0.30, 1.55, 13), ("输出态", 0.36, 0.25, 1.15, 11)]),
        ("核心区", c_cols[1], [("高活态", 0.65, 0.35, 1.58, 13), ("常稳态", 0.32, 0.26, 1.32, 12), ("输出态", 0.36, 0.26, 1.05, 12)]),
        ("中枢段", c_cols[2], [("高活态", 0.14, 0.08, 0.42, 9), ("常稳态", 0.06, 0.04, 0.18, 9), ("输出态", 0.44, 0.26, 1.32, 12)]),
        ("上游区", c_cols[3], [("高活态", 0.30, 0.32, 1.48, 10), ("常稳态", 0.10, 0.14, 0.68, 10), ("输出态", 0.05, 0.06, 0.28, 9)]),
        ("下游区", c_cols[4], [("高活态", 0.18, 0.22, 1.02, 11), ("常稳态", 0.12, 0.14, 0.65, 10), ("输出态", 0.12, 0.16, 0.72, 10)]),
        ("主干道", c_cols[5], [("常稳态", 0.08, 0.09, 0.45, 9), ("输出态", 0.52, 0.55, 2.75, 14)]),
    ]

    xs = []
    xlabels = []
    brackets = []
    cur = 0.0
    for gname, gcol, items in groups:
        g_start = cur
        for s_label, mv, sp, th, n_pts in items:
            vals = _sample_dist(rng, n_pts, mv, sp, tail_hi=th)
            _draw_violin(
                ax,
                cur,
                vals,
                gcol,
                width=0.78,
                dot_size=5.0,
                mean_size=12.0,
                err_lw=0.78,
                edge_lw=0.45,
                rng=rng,
                ymax_clip=3.15,
            )
            xs.append(cur)
            xlabels.append(s_label)
            cur += 1.0
        g_end = cur - 1.0
        brackets.append((g_start - 0.35, g_end + 0.35, gname))
        cur += 0.55

    ax.set_xlim(-0.62, cur - 0.93)
    ax.set_ylim(-0.18, 3.25)
    ax.set_yticks([0, 1, 2, 3])
    ax.set_yticklabels(["0", "1", "2", "3"], fontsize=8.0)
    ax.set_ylabel("指标A", fontsize=9.2, labelpad=2.5, color="#111111")
    ax.set_xticks(xs)
    ax.set_xticklabels(xlabels, rotation=90, ha="center", va="top", fontsize=7.6, color="#111111")
    ax.tick_params(axis="x", length=0, pad=2.5)

    # Bracket bars & zone labels directly beneath rotated subtype labels
    trans = ax.get_xaxis_transform()
    for bx0, bx1, gname in brackets:
        ax.plot([bx0, bx1], [-0.36, -0.36], transform=trans, color="#181818", lw=0.85, clip_on=False)
        ax.text(
            0.5 * (bx0 + bx1),
            -0.41,
            gname,
            transform=trans,
            ha="center",
            va="top",
            fontsize=8.2,
            color="#111111",
            clip_on=False,
        )


def _build_panel_d(fig, d_cols, rng):
    """Panel d: 指标A across 7 zones (27 violins total) with subtype labels and bracket bars."""
    ax = fig.add_axes([0.038, 0.128, 0.402, 0.172])
    _clean_axes(ax)

    groups = [
        ("通道一", d_cols[0], [("态1", 1.25, 0.48, 2.38, 13), ("态2", 0.68, 0.36, 1.55, 11), ("态3", 1.48, 0.52, 3.20, 14), ("态4", 0.72, 0.34, 1.65, 12), ("态5", 0.55, 0.25, 1.25, 10)]),
        ("核心区\n(早期)", d_cols[1], [("态2", 1.20, 0.40, 2.28, 13), ("态4", 0.62, 0.32, 1.58, 11), ("态5", 0.64, 0.34, 1.62, 11)]),
        ("核心区", d_cols[2], [("态1", 0.18, 0.15, 0.68, 10), ("态3", 0.45, 0.28, 1.28, 11), ("态4", 0.35, 0.24, 1.12, 11)]),
        ("上游区\n(早期)", d_cols[3], [("态1", 0.28, 0.22, 0.92, 10), ("态2+", 0.68, 0.48, 2.45, 12), ("态2", 0.58, 0.32, 1.45, 11), ("态4", 0.18, 0.14, 0.58, 10), ("态5", 0.18, 0.16, 0.68, 10)]),
        ("上游区", d_cols[4], [("态1", 0.12, 0.14, 0.68, 10), ("态2", 0.20, 0.22, 1.18, 11), ("态3", 0.14, 0.14, 0.62, 10), ("态4", 0.10, 0.11, 0.52, 10)]),
        ("下游区", d_cols[5], [("态1", 0.22, 0.22, 1.12, 10), ("态2", 0.18, 0.16, 0.72, 10), ("态4", 0.18, 0.16, 0.68, 10)]),
        ("主干道", d_cols[6], [("态1", 0.08, 0.08, 0.35, 9), ("态2", 0.06, 0.06, 0.28, 9), ("态3", 0.14, 0.14, 0.65, 10), ("态4", 0.08, 0.08, 0.32, 9)]),
    ]

    xs = []
    xlabels = []
    brackets = []
    cur = 0.0
    for gname, gcol, items in groups:
        g_start = cur
        for s_label, mv, sp, th, n_pts in items:
            vals = _sample_dist(rng, n_pts, mv, sp, tail_hi=th)
            _draw_violin(
                ax,
                cur,
                vals,
                gcol,
                width=0.76,
                dot_size=4.2,
                mean_size=10.5,
                err_lw=0.72,
                edge_lw=0.40,
                rng=rng,
                ymax_clip=3.35,
            )
            xs.append(cur)
            xlabels.append(s_label)
            cur += 1.0
        g_end = cur - 1.0
        brackets.append((g_start - 0.36, g_end + 0.36, gname))
        cur += 0.58

    ax.set_xlim(-0.62, cur - 0.96)
    ax.set_ylim(-0.18, 3.55)
    ax.set_yticks([0, 1, 2, 3])
    ax.set_yticklabels(["0", "1", "2", "3"], fontsize=8.0)
    ax.set_ylabel("指标A", fontsize=9.2, labelpad=2.5, color="#111111")
    ax.set_xticks(xs)
    ax.set_xticklabels(xlabels, rotation=90, ha="center", va="top", fontsize=7.6, color="#111111")
    ax.tick_params(axis="x", length=0, pad=2.2)

    trans = ax.get_xaxis_transform()
    for bx0, bx1, gname in brackets:
        ax.plot([bx0, bx1], [-0.27, -0.27], transform=trans, color="#181818", lw=0.85, clip_on=False)
        ax.text(
            0.5 * (bx0 + bx1),
            -0.33,
            gname,
            transform=trans,
            ha="center",
            va="top",
            fontsize=7.9,
            color="#111111",
            linespacing=1.15,
            clip_on=False,
        )


def main():
    rng = np.random.default_rng(20260401)
    b_cols, c_cols, d_cols, scatter_grey = _build_colors()

    fig = plt.figure(figsize=(13.0, 7.96), facecolor="#FFFFFF")

    _build_panel_a(fig, scatter_grey, rng)
    _build_panel_b(fig, b_cols, rng)
    _build_panel_c(fig, c_cols, rng)
    _build_panel_d(fig, d_cols, rng)

    # Bold lowercase Nature-style panel labels
    for tag, (px, py) in [
        ("a", (0.006, 0.975)),
        ("b", (0.456, 0.975)),
        ("c", (0.006, 0.668)),
        ("d", (0.006, 0.315)),
    ]:
        fig.text(px, py, tag, fontsize=12.5, fontweight="bold", ha="left", va="top", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
