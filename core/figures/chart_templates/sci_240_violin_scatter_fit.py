import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import to_rgb
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(color, factor=0.70):
    r, g, b = to_rgb(color)
    return (max(0.0, r * factor), max(0.0, g * factor), max(0.0, b * factor))


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        fills = [pal[0], pal[2] if len(pal) > 2 else pal[1], pal[1]]
        # Ensure 3 distinct crisp discrete hues
        if len(pal) >= 4:
            fills = [pal[0], pal[1], pal[3]]
        pts = [_darken(c, 0.72) for c in fills]
        return fills, pts

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        fills = [cmap(0.22), cmap(0.55), cmap(0.86)]
        pts = [_darken(c, 0.68) for c in fills]
        return fills, pts

    # Exact reference palette (neutral gray, leaf green, warm amber-gold)
    fills = ["#B0B0B0", "#89BE5A", "#F2CE5E"]
    pts = ["#707070", "#55962A", "#E09E0C"]
    return fills, pts


def _sina_jitter(y_vals, kde_func, max_half_width, rng):
    """Density-bounded horizontal scatter positions matching ggforce::geom_sina."""
    y_grid = np.linspace(y_vals.min(), y_vals.max(), 256)
    d_max = float(kde_func(y_grid).max())
    if d_max <= 0:
        return np.zeros_like(y_vals)
    dens = kde_func(y_vals)
    local_w = (dens / d_max) * max_half_width * 0.90
    # Slight push toward outer shell & interior balance for clean visual texture
    u = rng.uniform(-1.0, 1.0, size=len(y_vals))
    return u * local_w


def _draw_violin_sina(ax, positions, datasets, fills, pts, rng,
                      max_half_width=0.39, dot_size=12.5,
                      violin_alpha=0.68, dot_alpha=0.88,
                      bw_scale=1.0, bar_half_width=0.105):
    for x0, raw_y, fill_c, pt_c in zip(positions, datasets, fills, pts):
        y = np.asarray(raw_y, dtype=float)
        kde = gaussian_kde(y)
        kde.set_bandwidth(kde.factor * bw_scale)

        # Untrimmed tails (similar to ggplot2 geom_violin trim=FALSE)
        bw_val = float(kde.factor * np.std(y, ddof=1))
        y_lo = y.min() - 2.6 * bw_val
        y_hi = y.max() + 2.6 * bw_val
        y_grid = np.linspace(y_lo, y_hi, 300)
        d = kde(y_grid)
        d_max = float(d.max())
        if d_max > 0:
            half_w = (d / d_max) * max_half_width
        else:
            half_w = np.zeros_like(d)

        ax.fill_betweenx(
            y_grid,
            x0 - half_w,
            x0 + half_w,
            facecolor=fill_c,
            edgecolor="none",
            alpha=violin_alpha,
            zorder=2,
        )

        # Sina-style jittered data points inside violin body
        dx = _sina_jitter(y, kde, max_half_width, rng)
        ax.scatter(
            x0 + dx,
            y,
            s=dot_size,
            color=pt_c,
            edgecolors="none",
            alpha=dot_alpha,
            zorder=3,
            rasterized=False,
        )

        # Crisp white horizontal summary bar (median)
        med = float(np.median(y))
        ax.plot(
            [x0 - bar_half_width, x0 + bar_half_width],
            [med, med],
            color="#FFFFFF",
            linewidth=3.0,
            solid_capstyle="butt",
            zorder=4,
        )


def _generate_data(rng):
    # Panel 1: count-like integer distributions (~55-66 samples per group)
    p1_v = np.round(np.clip(rng.normal(17.7, 2.05, 52), 12.5, 22.4))
    p1_v = np.concatenate([p1_v, np.array([15, 16, 17, 17, 18, 19, 20, 21])])
    p1_l = np.round(np.clip(rng.normal(23.6, 2.55, 58), 18.0, 30.2))
    p1_l = np.concatenate([p1_l, np.array([29, 30, 33, 34])])
    p1_p = np.round(np.clip(rng.normal(17.4, 2.25, 52), 12.2, 23.6))
    p1_p = np.concatenate([p1_p, np.array([13, 14, 16, 17, 18, 20, 22])])

    # Small vertical jitter on integer counts to mimic natural scatter while retaining bands
    p1_v = p1_v + rng.uniform(-0.14, 0.14, len(p1_v))
    p1_l = p1_l + rng.uniform(-0.14, 0.14, len(p1_l))
    p1_p = p1_p + rng.uniform(-0.14, 0.14, len(p1_p))

    # Panel 2: ratio distributions (~52-60 samples per group)
    p2_v = np.clip(rng.normal(1.03, 0.16, 52), 0.62, 1.48)
    p2_v = np.concatenate([p2_v, np.array([0.62, 0.72, 1.32, 1.38, 1.52])])
    p2_l = np.clip(rng.normal(1.38, 0.25, 54), 0.88, 1.98)
    p2_l = np.concatenate([p2_l, np.array([0.92, 1.05, 1.88, 1.92, 2.16])])
    p2_p = np.clip(rng.normal(0.95, 0.18, 48), 0.62, 1.46)
    p2_p = np.concatenate([p2_p, np.array([0.66, 0.72, 1.30, 1.40, 1.48])])

    # Panel 3: migration front / length (denser, ~105-120 samples per group)
    p3_v = np.clip(rng.normal(0.46, 0.105, 108), 0.22, 0.72)
    p3_v = np.concatenate([p3_v, np.array([0.24, 0.27, 0.63, 0.68, 0.71])])
    p3_l = np.clip(rng.normal(0.69, 0.125, 114), 0.37, 0.99)
    p3_l = np.concatenate([p3_l, np.array([0.38, 0.41, 0.92, 0.96, 0.98])])
    p3_p = np.clip(rng.normal(0.455, 0.098, 106), 0.25, 0.72)
    p3_p = np.concatenate([p3_p, np.array([0.27, 0.30, 0.65, 0.68, 0.73])])

    return [
        (p1_v, p1_l, p1_p),
        (p2_v, p2_l, p2_p),
        (p3_v, p3_l, p3_p),
    ]


def _draw_stats_table(ax, rows):
    """Draw neat two-column pairwise comparison table beneath x-axis labels."""
    y_positions = [-0.180, -0.242, -0.304]
    x_label = 0.105
    x_p = 0.455
    x_val = 0.488
    fs = 10.2
    for y_pos, (pair_str, val_str) in zip(y_positions, rows):
        ax.text(
            x_label,
            y_pos,
            pair_str,
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=fs,
            color="#111111",
            clip_on=False,
        )
        ax.text(
            x_p,
            y_pos,
            "p",
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=fs,
            fontstyle="italic",
            color="#111111",
            clip_on=False,
        )
        ax.text(
            x_val,
            y_pos,
            val_str,
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=fs,
            color="#111111",
            clip_on=False,
        )


def main():
    rng = np.random.default_rng(20240240)
    fills, pts = _resolve_colors()
    datasets = _generate_data(rng)

    # Match reference aspect ratio (1744 x 856 -> ~2.037)
    fig, axes = plt.subplots(
        1,
        3,
        figsize=(10.2, 4.95),
        facecolor="#FFFFFF",
    )
    fig.subplots_adjust(
        left=0.072,
        right=0.985,
        top=0.815,
        bottom=0.268,
        wspace=0.215,
    )

    panel_specs = [
        {
            "title": "激活态单元数量",
            "ylabel": "单元计数 / 标准域",
            "ylim": (8.5, 37.5),
            "major_y": [10, 20, 30],
            "minor_y": [15, 25, 35],
            "dot_size": 12.5,
            "bw_scale": 0.92,
            "stats": [
                ("基线 - L7:", " < 0.0001 ***"),
                ("基线 - PL7:", " = 0.9838"),
                ("L7 - PL7:", " < 0.0001 ***"),
            ],
        },
        {
            "title": "响应态 / 激活态比值",
            "ylabel": "比值",
            "ylim": (0.40, 2.52),
            "major_y": [0.5, 1.0, 1.5, 2.0, 2.5],
            "minor_y": [0.75, 1.25, 1.75, 2.25],
            "dot_size": 12.5,
            "bw_scale": 0.95,
            "stats": [
                ("基线 - L7:", " = 0.0021 **"),
                ("基线 - PL7:", " = 0.7765"),
                ("L7 - PL7:", " = 0.0004 ***"),
            ],
        },
        {
            "title": "响应前沿迁移",
            "ylabel": "迁移前沿 / 标准域长度",
            "ylim": (0.12, 1.09),
            "major_y": [0.3, 0.6, 0.9],
            "minor_y": [0.15, 0.45, 0.75, 1.05],
            "dot_size": 10.5,
            "bw_scale": 0.98,
            "stats": [
                ("基线 - L7:", " < 0.0001 ***"),
                ("基线 - PL7:", " = 0.9999"),
                ("L7 - PL7:", " < 0.0001 ***"),
            ],
        },
    ]

    x_positions = [0, 1, 2]
    x_labels = ["基线", "L7", "PL7"]

    for ax, data_tuple, spec in zip(axes, datasets, panel_specs):
        ax.set_facecolor("#FFFFFF")
        ax.set_axisbelow(True)

        # Clean ggplot2 theme_minimal gridlines
        ax.set_xlim(-0.52, 2.52)
        ax.set_ylim(*spec["ylim"])
        ax.set_xticks(x_positions)
        ax.set_xticklabels(x_labels, fontsize=11.5, color="#1A1A1A")
        ax.set_yticks(spec["major_y"])
        ax.set_yticks(spec["minor_y"], minor=True)
        ax.tick_params(axis="y", which="major", labelsize=10.8, colors="#333333", length=0, pad=5)
        ax.tick_params(axis="y", which="minor", length=0)
        ax.tick_params(axis="x", which="major", length=0, pad=6)

        ax.grid(axis="x", which="major", color="#EBEBEB", linewidth=1.0, zorder=0)
        ax.grid(axis="y", which="major", color="#E6E6E6", linewidth=1.05, zorder=0)
        ax.grid(axis="y", which="minor", color="#F1F1F1", linewidth=0.7, zorder=0)

        for spine in ax.spines.values():
            spine.set_visible(False)

        _draw_violin_sina(
            ax,
            x_positions,
            data_tuple,
            fills,
            pts,
            rng,
            max_half_width=0.43,
            dot_size=spec["dot_size"] + 1.0,
            violin_alpha=0.71,
            dot_alpha=0.92,
            bw_scale=spec["bw_scale"],
            bar_half_width=0.115,
        )

        ax.set_title(spec["title"], fontsize=13.5, color="#111111", pad=10, fontweight="normal")
        ax.set_ylabel(spec["ylabel"], fontsize=11.3, color="#111111", labelpad=4)

        _draw_stats_table(ax, spec["stats"])

    # Overall title matching reference placement (slightly left of center)
    fig.text(
        0.34,
        0.925,
        "动态扩展特征 — 定量分析",
        ha="center",
        va="center",
        fontsize=14.8,
        fontweight="bold",
        color="#111111",
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
