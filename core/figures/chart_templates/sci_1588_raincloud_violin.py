# -*- coding: utf-8 -*-
"""d09143: 四面板小提琴-均值标准差-散点分布对比图（中文化、领域脱敏、纯代码复刻）."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch
import numpy as np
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


def _blend_with_white(hex_color, amount=0.72):
    """Blend a hex or RGB color toward white by `amount` in [0, 1]."""
    rgb = np.array(matplotlib.colors.to_rgb(hex_color), dtype=float)
    mixed = rgb * (1.0 - amount) + np.ones(3) * amount
    return tuple(np.clip(mixed, 0.0, 1.0))


def _resolve_colors():
    """Return default reference swatches or active theme palette when recoloring."""
    default_left = "#DD6F4B"
    default_right = "#4E8DC1"
    default_left_fill = "#EFD9D0"
    default_right_fill = "#D9EAF6"

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            c_left, c_right = pal[0], pal[1]
            # If the selected palette's first two entries are close to default,
            # shift to later entries only if requested palette produces tiny diff.
            return (
                c_left,
                c_right,
                _blend_with_white(c_left, 0.72),
                _blend_with_white(c_right, 0.74),
            )
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        c_left = matplotlib.colors.to_hex(cm(0.22))
        c_right = matplotlib.colors.to_hex(cm(0.78))
        return (
            c_left,
            c_right,
            _blend_with_white(c_left, 0.72),
            _blend_with_white(c_right, 0.74),
        )
    return default_left, default_right, default_left_fill, default_right_fill


def _make_violin_density(rng, y_grid, spec):
    """Build smooth KDE density curve on [0, 1] matching each group's shape profile."""
    parts = []
    for weight, mean, std, kind in spec:
        n_pts = max(80, int(round(900 * weight)))
        if kind == "normal":
            vals = rng.normal(mean, std, size=n_pts)
        elif kind == "lognorm":
            # `mean` is median, `std` is sigma in log-space
            vals = rng.lognormal(np.log(max(mean, 1e-4)), std, size=n_pts)
        elif kind == "beta":
            a, b = mean, std
            vals = rng.beta(a, b, size=n_pts)
        else:
            vals = rng.normal(mean, std, size=n_pts)
        parts.append(vals)
    data = np.concatenate(parts)
    data = data[(data >= -0.05) & (data <= 1.05)]
    kde = gaussian_kde(data, bw_method=0.34)
    dens = kde(y_grid)
    # Gently taper density to zero at exact 0.0 and 1.0 boundaries if needed
    dens = np.where(dens > 1e-4 * dens.max(), dens, 0.0)
    max_d = dens.max()
    if max_d > 0:
        dens = dens / max_d
    return dens


def _build_panels():
    """Return panel definitions: title, column side, dot values (4x6), KDE specs."""
    panels = [
        {
            "title": "指标 A1",
            "side": "left",
            "dots": [
                [0.21, 0.30, 0.51, 0.57, 0.69, 0.82],
                [0.20, 0.29, 0.44, 0.50, 0.52, 0.71],
                [0.20, 0.21, 0.32, 0.37, 0.54, 0.56],
                [0.16, 0.20, 0.28, 0.33, 0.39, 0.44],
            ],
            "kde_specs": [
                [(0.55, 0.26, 0.14, "normal"), (0.35, 0.58, 0.18, "normal"), (0.10, 0.88, 0.10, "normal")],
                [(0.60, 0.23, 0.11, "normal"), (0.32, 0.47, 0.14, "normal"), (0.08, 0.78, 0.12, "normal")],
                [(0.65, 0.21, 0.09, "normal"), (0.28, 0.41, 0.12, "normal"), (0.07, 0.72, 0.14, "normal")],
                [(0.70, 0.20, 0.08, "normal"), (0.25, 0.36, 0.09, "normal"), (0.05, 0.66, 0.14, "normal")],
            ],
            "top_clip": [1.02, 1.01, 0.99, 0.95],
        },
        {
            "title": "指标 B1",
            "side": "right",
            "dots": [
                [0.03, 0.05, 0.06, 0.08, 0.12, 0.37],
                [0.04, 0.06, 0.12, 0.19, 0.20, 0.54],
                [0.05, 0.06, 0.13, 0.21, 0.29, 0.58],
                [0.05, 0.06, 0.11, 0.23, 0.37, 0.59],
            ],
            "kde_specs": [
                [(0.78, 0.065, 0.045, "normal"), (0.17, 0.18, 0.07, "normal"), (0.05, 0.36, 0.09, "normal")],
                [(0.62, 0.095, 0.055, "normal"), (0.28, 0.23, 0.09, "normal"), (0.10, 0.44, 0.12, "normal")],
                [(0.48, 0.11, 0.070, "normal"), (0.37, 0.27, 0.11, "normal"), (0.15, 0.48, 0.13, "normal")],
                [(0.42, 0.13, 0.085, "normal"), (0.40, 0.31, 0.11, "normal"), (0.18, 0.50, 0.13, "normal")],
            ],
            "top_clip": [0.58, 0.72, 0.82, 0.85],
        },
        {
            "title": "指标 A2",
            "side": "left",
            "dots": [
                [0.09, 0.15, 0.15, 0.21, 0.30, 0.60],
                [0.07, 0.12, 0.15, 0.19, 0.23, 0.43],
                [0.05, 0.10, 0.16, 0.17, 0.18, 0.43],
                [0.04, 0.08, 0.14, 0.16, 0.21, 0.31],
            ],
            "kde_specs": [
                [(0.58, 0.12, 0.065, "normal"), (0.30, 0.26, 0.10, "normal"), (0.12, 0.52, 0.16, "normal")],
                [(0.64, 0.11, 0.058, "normal"), (0.28, 0.23, 0.09, "normal"), (0.08, 0.45, 0.14, "normal")],
                [(0.68, 0.10, 0.052, "normal"), (0.26, 0.21, 0.08, "normal"), (0.06, 0.42, 0.14, "normal")],
                [(0.72, 0.09, 0.048, "normal"), (0.23, 0.20, 0.07, "normal"), (0.05, 0.38, 0.12, "normal")],
            ],
            "top_clip": [0.95, 0.88, 0.84, 0.76],
        },
        {
            "title": "指标 B2",
            "side": "right",
            "dots": [
                [0.02, 0.05, 0.06, 0.07, 0.08, 0.09],
                [0.03, 0.08, 0.16, 0.18, 0.20, 0.21],
                [0.03, 0.04, 0.19, 0.25, 0.27, 0.39],
                [0.04, 0.11, 0.26, 0.32, 0.36, 0.45],
            ],
            "kde_specs": [
                [(0.86, 0.045, 0.030, "normal"), (0.14, 0.11, 0.045, "normal")],
                [(0.66, 0.085, 0.050, "normal"), (0.24, 0.20, 0.08, "normal"), (0.10, 0.38, 0.12, "normal")],
                [(0.52, 0.105, 0.060, "normal"), (0.33, 0.24, 0.10, "normal"), (0.15, 0.46, 0.15, "normal")],
                [(0.45, 0.125, 0.075, "normal"), (0.36, 0.29, 0.12, "normal"), (0.19, 0.54, 0.15, "normal")],
            ],
            "top_clip": [0.35, 0.68, 0.82, 0.90],
        },
    ]
    return panels


def build_figure(out_png: Path):
    rng = np.random.default_rng(20260914)
    c_left, c_right, fill_left, fill_right = _resolve_colors()
    ink = "#1D1D1D"

    # Match reference image aspect ratio: 1529 x 1076 (AR = 1.421)
    fig = plt.figure(figsize=(8.0, 5.63), facecolor="#FFFFFF")

    left_m = 0.134
    right_m = 0.974
    bottom_m = 0.116
    top_m = 0.878

    gs = fig.add_gridspec(
        2,
        2,
        left=left_m,
        right=right_m,
        bottom=bottom_m,
        top=top_m,
        wspace=0.046,
        hspace=0.050,
    )

    panels = _build_panels()
    y_grid = np.linspace(0.0, 1.0, 260)

    # Fixed organic horizontal offsets for the 6 hollow dots per group
    jitter_patterns = [
        np.array([-0.08, 0.12, 0.02, -0.14, 0.05, 0.01]),
        np.array([0.06, -0.11, 0.04, -0.09, -0.04, 0.02]),
        np.array([-0.05, -0.12, -0.07, 0.09, 0.11, 0.03]),
        np.array([-0.14, -0.07, 0.02, 0.13, 0.04, 0.08]),
    ]

    axes = []
    for idx, pinfo in enumerate(panels):
        row, col = divmod(idx, 2)
        ax = fig.add_subplot(gs[row, col])
        axes.append(ax)
        ax.set_facecolor("#FFFFFF")

        main_c = c_left if pinfo["side"] == "left" else c_right
        fill_c = fill_left if pinfo["side"] == "left" else fill_right

        for g_idx in range(4):
            # 1. Violin density body
            dens = _make_violin_density(rng, y_grid, pinfo["kde_specs"][g_idx])
            y_hi = pinfo["top_clip"][g_idx]
            mask = (y_grid >= 0.0) & (y_grid <= y_hi)
            yg = y_grid[mask]
            dg = dens[mask].copy()
            # Ensure smooth pinch at upper edge without harsh horizontal flat cut
            if y_hi < 0.99 and dg.size > 6:
                taper = np.linspace(1.0, 0.0, 18)
                taper_n = min(len(taper), dg.size)
                dg[-taper_n:] *= taper[-taper_n:]
            half_w = 0.43 * dg
            ax.fill_betweenx(
                yg,
                g_idx - half_w,
                g_idx + half_w,
                facecolor=fill_c,
                edgecolor="none",
                alpha=0.95,
                zorder=1,
            )

            # 2. Group mean and SD crossbar
            pts = np.asarray(pinfo["dots"][g_idx], dtype=float)
            mu = float(np.mean(pts))
            sd = float(np.std(pts, ddof=1))

            # Vertical SD stem + caps
            cap_hw = 0.145
            ax.plot(
                [g_idx, g_idx],
                [mu - sd, mu + sd],
                color=main_c,
                linewidth=2.3,
                solid_capstyle="butt",
                zorder=2.5,
            )
            ax.plot(
                [g_idx - cap_hw, g_idx + cap_hw],
                [mu + sd, mu + sd],
                color=main_c,
                linewidth=2.3,
                solid_capstyle="butt",
                zorder=2.5,
            )
            ax.plot(
                [g_idx - cap_hw, g_idx + cap_hw],
                [mu - sd, mu - sd],
                color=main_c,
                linewidth=2.3,
                solid_capstyle="butt",
                zorder=2.5,
            )
            # Thick horizontal mean bar
            mean_hw = 0.34
            ax.plot(
                [g_idx - mean_hw, g_idx + mean_hw],
                [mu, mu],
                color=main_c,
                linewidth=4.3,
                solid_capstyle="butt",
                zorder=3.0,
            )

            # 3. Individual hollow circle markers
            jit = jitter_patterns[(g_idx + idx) % len(jitter_patterns)]
            xs = g_idx + jit
            ax.scatter(
                xs,
                pts,
                s=34,
                facecolors="none",
                edgecolors=main_c,
                linewidths=1.45,
                zorder=4.0,
            )

        # Axes limits and ticks
        ax.set_xlim(-0.54, 3.54)
        ax.set_ylim(-0.055, 1.055)
        ax.set_xticks([])
        ax.set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
        if col == 0:
            ax.set_yticklabels(["0.0", "", "0.5", "", "1.0"], fontsize=14.8, color=ink)
        else:
            ax.set_yticklabels([])
        ax.tick_params(
            axis="y",
            which="major",
            direction="out",
            length=5.2,
            width=1.7,
            color=ink,
            pad=3.5,
            right=False,
            left=True,
        )

        # Crisp 4-sided frame spines
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color(ink)
            sp.set_linewidth(1.6)

        # Panel metric label (top-left)
        ax.text(
            0.032,
            0.950,
            pinfo["title"],
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=18.5,
            color=ink,
            fontweight="normal",
        )

        # Statistical test annotation (top-right)
        ax.text(
            0.955,
            0.945,
            "方差分析:\np < 0.0001",
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=14.2,
            color=ink,
            linespacing=1.18,
        )

    # Top-left panel index letter "I"
    fig.text(
        0.046,
        top_m + 0.028,
        "I",
        ha="left",
        va="bottom",
        fontsize=19.5,
        fontweight="bold",
        color=ink,
    )

    # Centered suptitle above the horizontal rule
    fig.text(
        0.5 * (left_m + right_m),
        top_m + 0.030,
        "目标簇群样本单元",
        ha="center",
        va="bottom",
        fontsize=19.0,
        color=ink,
    )

    # Horizontal rule spanning exact width of the 2x2 grid
    rule = Line2D(
        [left_m, right_m],
        [top_m + 0.017, top_m + 0.017],
        transform=fig.transFigure,
        color=ink,
        linewidth=1.7,
    )
    fig.add_artist(rule)

    # Shared vertical Y-axis label
    fig.text(
        0.048,
        0.5 * (bottom_m + top_m),
        "归一化响应强度",
        ha="center",
        va="center",
        rotation=90,
        fontsize=18.5,
        color=ink,
    )

    # Shared bottom X-axis directional descriptor with crisp vector arrows
    y_bot = 0.056
    t_prox = fig.text(
        left_m,
        y_bot,
        "近端",
        ha="left",
        va="center",
        fontsize=18.5,
        color=ink,
    )
    t_mid = fig.text(
        0.5 * (left_m + right_m),
        y_bot,
        "距扩展参考区域距离",
        ha="center",
        va="center",
        fontsize=18.5,
        color=ink,
    )
    t_dist = fig.text(
        right_m,
        y_bot,
        "远端",
        ha="right",
        va="center",
        fontsize=18.5,
        color=ink,
    )

    # Measure rendered text boxes to position thick black arrows with zero overlap
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    inv_fig = fig.transFigure.inverted()

    bb_prox = t_prox.get_window_extent(renderer=renderer).transformed(inv_fig)
    bb_mid = t_mid.get_window_extent(renderer=renderer).transformed(inv_fig)
    bb_dist = t_dist.get_window_extent(renderer=renderer).transformed(inv_fig)

    pad_arrow = 0.018
    # Left-pointing arrow: starts near center label, points toward "近端"
    arr_left = FancyArrowPatch(
        (bb_mid.x0 - pad_arrow, y_bot),
        (bb_prox.x1 + pad_arrow, y_bot),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=8.8,head_width=6.0",
        color=ink,
        linewidth=2.6,
        mutation_scale=1.55,
        shrinkA=0,
        shrinkB=0,
    )
    # Right-pointing arrow: starts near center label, points toward "远端"
    arr_right = FancyArrowPatch(
        (bb_mid.x1 + pad_arrow, y_bot),
        (bb_dist.x0 - pad_arrow, y_bot),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=8.8,head_width=6.0",
        color=ink,
        linewidth=2.6,
        mutation_scale=1.55,
        shrinkA=0,
        shrinkB=0,
    )
    fig.add_artist(arr_left)
    fig.add_artist(arr_right)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        out_png,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.14,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()
