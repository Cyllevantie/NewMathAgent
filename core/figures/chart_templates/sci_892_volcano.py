# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import Rectangle
import numpy as np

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


def _resolve_colors():
    """Return colors honoring reference defaults and NMA recolor environment variables."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            col_sig_outer = pal[0]
            col_sig_inner = pal[1]
            col_ns = pal[2]
        elif len(pal) >= 2:
            col_sig_outer = pal[0]
            col_sig_inner = pal[1]
            col_ns = "#7A869A"
        else:
            col_sig_outer = pal[0]
            col_sig_inner = "#2A9D8F"
            col_ns = "#7A869A"
        return {
            "sig_outer": col_sig_outer,
            "sig_inner": col_sig_inner,
            "ns": col_ns,
            "grid": "#EDE9EA",
            "spine": "#1A1A1A",
            "tick_text": "#3C3839",
            "hline": "#636162",
            "arrow": "#181818",
            "label": "#161616",
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return {
            "sig_outer": matplotlib.colors.to_hex(cmap(0.84)),
            "sig_inner": matplotlib.colors.to_hex(cmap(0.18)),
            "ns": matplotlib.colors.to_hex(cmap(0.50)),
            "grid": "#EDE9EA",
            "spine": "#1A1A1A",
            "tick_text": "#3C3839",
            "hline": "#636162",
            "arrow": "#181818",
            "label": "#161616",
        }

    return {
        "sig_outer": "#D02828",
        "sig_inner": "#1514F7",
        "ns": "#949398",
        "grid": "#EDE9EA",
        "spine": "#1A1A1A",
        "tick_text": "#3C3839",
        "hline": "#636162",
        "arrow": "#181818",
        "label": "#161616",
    }


def _generate_volcano_data(seed=202509):
    """Synthesize high-density volcano plot data matching reference distribution."""
    rng = np.random.default_rng(seed)

    # Non-significant band (y < 1.3)
    n_ns_core = 1900
    x_ns_core = rng.normal(0.0, 1.35, n_ns_core)
    x_ns_core = np.clip(x_ns_core, -4.9, 4.7)
    y_ns_core = rng.uniform(0.05, 1.30, n_ns_core)

    n_ns_wide = 350
    x_ns_wide = rng.uniform(-5.0, 4.7, n_ns_wide)
    y_ns_wide = rng.uniform(0.10, 1.28, n_ns_wide)

    x_ns = np.concatenate([x_ns_core, x_ns_wide])
    y_ns = np.concatenate([y_ns_core, y_ns_wide])

    # Inner significant points (|x| < 1.5, y >= 1.3) with central V-notch
    n_in_l = 1250
    u_l = rng.beta(1.15, 2.5, n_in_l)
    x_in_l = -1.5 + (1.5 - 0.10) * (u_l ** 1.35)
    # Tight upper envelope rising from center toward -1.5
    dist_l = np.abs(x_in_l)
    cap_l = 1.3 + 24.5 * (dist_l ** 1.75)
    y_in_l = 1.3 + rng.exponential(scale=np.maximum(0.8, 0.22 * cap_l), size=n_in_l)
    y_in_l = np.minimum(y_in_l, cap_l + rng.uniform(-1.5, 4.5, n_in_l))
    mask_l = (x_in_l > -1.49) & (x_in_l < -0.10) & (y_in_l >= 1.30) & (y_in_l <= 1.3 + 16.5 * dist_l + 14.0)
    x_in_l, y_in_l = x_in_l[mask_l], y_in_l[mask_l]

    n_in_r = 1250
    u_r = rng.beta(1.15, 2.5, n_in_r)
    x_in_r = 1.5 - (1.5 - 0.10) * (u_r ** 1.35)
    dist_r = np.abs(x_in_r)
    cap_r = 1.3 + 26.0 * (dist_r ** 1.75)
    y_in_r = 1.3 + rng.exponential(scale=np.maximum(0.8, 0.23 * cap_r), size=n_in_r)
    y_in_r = np.minimum(y_in_r, cap_r + rng.uniform(-1.5, 5.5, n_in_r))
    mask_r = (x_in_r < 1.49) & (x_in_r > 0.10) & (y_in_r >= 1.30) & (y_in_r <= 1.3 + 18.0 * dist_r + 16.0)
    x_in_r, y_in_r = x_in_r[mask_r], y_in_r[mask_r]

    # Sparse inner blue upper points matching reference
    x_in_extra = np.array([-1.44, -1.42, -1.30, -1.24, -1.45, -1.38, -1.20, -1.10, -0.95, -0.82,
                           1.42, 1.30, 1.25, 1.15, 1.46, 1.35, 1.18, 1.05, 0.92, 0.85])
    y_in_extra = np.array([34.5, 31.8, 33.2, 27.5, 25.2, 24.0, 22.8, 20.5, 19.0, 16.5,
                           30.5, 45.2, 31.2, 29.5, 26.0, 24.5, 23.0, 21.5, 20.0, 18.5])

    x_in = np.concatenate([x_in_l, x_in_r, x_in_extra])
    y_in = np.concatenate([y_in_l, y_in_r, y_in_extra])

    # Outer significant LEFT (x <= -1.5, y >= 1.3): moderate cloud with sleek curved tail
    n_ol_base = 460
    x_ol_base = -1.5 - rng.exponential(scale=1.10, size=n_ol_base)
    y_ol_base = 1.3 + rng.exponential(scale=3.2, size=n_ol_base)
    tail_lift = np.clip((-x_ol_base - 4.0) * 1.6, 0.0, 7.0)
    y_ol_base = y_ol_base + tail_lift * rng.uniform(0.35, 1.0, n_ol_base)

    n_ol_mid = 125
    x_ol_mid = -1.5 - rng.exponential(scale=1.35, size=n_ol_mid)
    y_ol_mid = rng.uniform(5.0, 23.0, n_ol_mid)

    n_ol_hi = 36
    x_ol_hi = -1.5 - rng.gamma(shape=1.3, scale=1.25, size=n_ol_hi)
    y_ol_hi = rng.uniform(19.0, 44.0, n_ol_hi)

    n_ol_tail = 42
    x_ol_tail = rng.uniform(-7.9, -4.6, n_ol_tail)
    y_ol_tail = 2.8 + np.clip((-x_ol_tail - 4.6) * 2.2, 0.0, 9.0) + rng.exponential(scale=3.5, size=n_ol_tail)
    y_ol_tail = np.clip(y_ol_tail, 2.2, 19.5)

    x_ol = np.concatenate([x_ol_base, x_ol_mid, x_ol_hi, x_ol_tail])
    y_ol = np.concatenate([y_ol_base, y_ol_mid, y_ol_hi, y_ol_tail])
    m_ol = (x_ol >= -8.1) & (x_ol <= -1.505) & (y_ol >= 1.30) & (y_ol <= 76.0)
    x_ol, y_ol = x_ol[m_ol], y_ol[m_ol]

    # Outer significant RIGHT (x >= 1.5, y >= 1.3): denser and higher than left, airy above y=15
    n_or_base = 620
    x_or_base = 1.5 + rng.exponential(scale=1.00, size=n_or_base)
    y_or_base = 1.3 + rng.exponential(scale=4.5, size=n_or_base)

    n_or_pillar = 135
    x_or_pillar = 1.5 + rng.exponential(scale=0.62, size=n_or_pillar)
    y_or_pillar = rng.uniform(6.0, 38.0, n_or_pillar)

    n_or_mid = 145
    x_or_mid = 1.5 + rng.gamma(shape=1.4, scale=1.05, size=n_or_mid)
    y_or_mid = rng.uniform(8.5, 31.0, n_or_mid)

    n_or_hi = 58
    x_or_hi = 1.5 + rng.gamma(shape=1.5, scale=0.88, size=n_or_hi)
    y_or_hi = rng.uniform(28.0, 56.0, n_or_hi)

    n_or_tail = 42
    x_or_tail = rng.uniform(4.3, 6.9, n_or_tail)
    y_or_tail = 2.4 + np.clip((x_or_tail - 4.3) * 2.0, 0.0, 5.5) + rng.exponential(scale=2.8, size=n_or_tail)
    y_or_tail = np.clip(y_or_tail, 2.0, 14.5)

    x_or = np.concatenate([x_or_base, x_or_pillar, x_or_mid, x_or_hi, x_or_tail])
    y_or = np.concatenate([y_or_base, y_or_pillar, y_or_mid, y_or_hi, y_or_tail])
    m_or = (x_or <= 7.0) & (x_or >= 1.505) & (y_or >= 1.30) & (y_or <= 86.0)
    x_or, y_or = x_or[m_or], y_or[m_or]

    # Key landmark outliers matching reference silhouette
    x_landmarks = np.array([
        -8.18, -8.18, -6.98, -6.92, -5.38, -4.45, -3.72, -2.02, -1.72, -1.90,
        -2.65, -3.32, -4.95, -6.20, -6.78, -7.80, -7.52, -7.15, -5.85, -3.85,
         3.76,  2.56,  2.52,  6.20,  2.30,  3.20,  4.40,  2.05,  2.26,  2.00,
         1.62,  4.24,  5.45,  4.88,  3.65,  2.78,  1.88,  3.95,  4.62,  5.18,
         2.85,  2.42,  2.12,  1.78,  4.35,  3.35,  2.68,  3.82,  4.75,  5.52,
    ])
    y_landmarks = np.array([
         79.2,  31.6,  22.6,  16.0,  14.2,  60.6,  74.6,  72.6,  70.5,   4.6,
         58.8,  43.2,  25.8,  20.5,  17.5,  12.2,   8.0,  18.2,  21.4,  28.5,
        120.2,  83.6,  65.6,  66.2,  62.4,  59.2,  51.4,  52.0,  50.0,  49.5,
         26.0,  15.2,  42.0,  36.8,  38.5,  47.2,  41.8,  29.2,  31.0,  22.5,
         44.5,  39.0,  35.2,  38.4,  33.2,  27.4,  29.6,  25.0,  20.2,  12.8,
    ])

    x_out = np.concatenate([x_ol, x_or, x_landmarks])
    y_out = np.concatenate([y_ol, y_or, y_landmarks])

    return (x_ns, y_ns), (x_in, y_in), (x_out, y_out)


def build_figure(out_png: Path):
    colors = _resolve_colors()
    (x_ns, y_ns), (x_in, y_in), (x_out, y_out) = _generate_volcano_data()

    # Target reference size: 1115 x 987 (AR = 1.1297)
    fig = plt.figure(figsize=(6.78, 6.00), dpi=240, facecolor="#FFFFFF")

    # Invisible full-figure border anchor to keep bbox_inches="tight" aspect ratio exact
    fig.patches.append(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FEFEFE",
            linewidth=0.3,
            zorder=-10,
        )
    )

    ax = fig.add_axes([0.155, 0.140, 0.805, 0.600], facecolor="#FFFFFF")

    # Gridlines: major and minor light grey grid (ggplot2 theme_bw style)
    ax.set_axisbelow(True)
    ax.set_xticks([-10, -5, 0, 5])
    ax.set_xticks([-7.5, -2.5, 2.5, 7.5], minor=True)
    ax.set_yticks([0, 40, 80, 120])
    ax.set_yticks([20, 60, 100], minor=True)

    ax.grid(which="major", color=colors["grid"], linewidth=2.2, linestyle="-", zorder=0)
    ax.grid(which="minor", color=colors["grid"], linewidth=1.05, linestyle="-", zorder=0)

    # Dashed fold-change threshold lines
    ax.axvline(-1.5, color=colors["spine"], linestyle=(0, (4.5, 2.8)), linewidth=1.15, zorder=1.2)
    ax.axvline(1.5, color=colors["spine"], linestyle=(0, (4.5, 2.8)), linewidth=1.15, zorder=1.2)
    ax.axhline(1.301, color=colors["hline"], linestyle=(0, (4.5, 2.8)), linewidth=1.15, zorder=2.6)

    # Scatter layers
    ax.scatter(
        x_ns, y_ns, s=6.5, c=colors["ns"], alpha=0.80, edgecolors="none",
        rasterized=False, zorder=2.0,
    )
    ax.scatter(
        x_in, y_in, s=7.8, c=colors["sig_inner"], alpha=0.88, edgecolors="none",
        rasterized=False, zorder=3.0,
    )
    ax.scatter(
        x_out, y_out, s=8.6, c=colors["sig_outer"], alpha=0.88, edgecolors="none",
        rasterized=False, zorder=3.2,
    )

    # 8 desensitized callout annotations with arrows pointing dot -> label
    annotations = [
        # (label, dot_xy, arrow_tip_xy, text_xy, ha, va)
        ("指标 L3", (-6.98, 22.6), (-7.50, 68.0), (-7.18, 73.2), "center", "center"),
        ("指标 L2", (-8.18, 31.6), (-8.92, 43.0), (-9.05, 48.2), "center", "center"),
        ("指标 L1", (-6.92, 16.0), (-7.92, 19.2), (-9.12, 23.0), "center", "center"),
        ("指标 L4", (-5.38, 14.2), (-5.54, 31.8), (-5.28, 36.8), "center", "center"),
        ("指标 L5", (-1.90,  4.6), (-2.58, 54.6), (-2.80, 60.0), "center", "center"),
        ("指标 H1", ( 2.52, 65.6), ( 4.16, 81.8), ( 4.44, 87.2), "center", "center"),
        ("指标 H2", ( 1.62, 26.0), ( 5.38, 51.8), ( 5.90, 57.2), "center", "center"),
        ("指标 H3", ( 4.24, 15.2), ( 6.72, 32.2), ( 7.12, 37.6), "center", "center"),
    ]

    halo = [pe.withStroke(linewidth=3.2, foreground="#FFFFFF")]
    for text, dot_xy, tip_xy, text_xy, ha, va in annotations:
        ax.scatter(
            [dot_xy[0]], [dot_xy[1]], s=11.0, c=colors["sig_outer"],
            edgecolors="none", zorder=4.0,
        )
        ax.annotate(
            "",
            xy=tip_xy,
            xytext=dot_xy,
            arrowprops=dict(
                arrowstyle="-|>,head_length=0.36,head_width=0.22",
                color=colors["arrow"],
                lw=1.70,
                shrinkA=2.0,
                shrinkB=0.6,
            ),
            zorder=5.0,
        )
        ax.text(
            text_xy[0],
            text_xy[1],
            text,
            fontsize=12.4,
            fontweight="bold",
            color=colors["label"],
            ha=ha,
            va=va,
            path_effects=halo,
            zorder=6.0,
        )

    # Axes limits and spines
    ax.set_xlim(-10.6, 9.25)
    ax.set_ylim(-5.8, 131.5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(colors["spine"])
    ax.spines["bottom"].set_color(colors["spine"])
    ax.spines["left"].set_linewidth(1.75)
    ax.spines["bottom"].set_linewidth(1.75)

    # Ticks styling
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=5.2,
        width=1.65,
        colors=colors["tick_text"],
        labelsize=14.2,
        pad=5.5,
    )
    ax.tick_params(axis="both", which="minor", length=0)

    # Chinese-localized & domain-desensitized axis labels
    ax.set_xlabel(r"$\log_2$ 变化倍数", fontsize=15.8, color=colors["label"], labelpad=7.0)
    ax.set_ylabel(r"$-\log_{10}$ 校正 $p$ 值", fontsize=15.8, color=colors["label"], labelpad=9.0)

    # Panel tag and title matching reference composition
    fig.text(
        0.042, 0.916, "D",
        fontsize=28.0, fontweight="bold", color="#000000",
        ha="left", va="center",
    )
    fig.text(
        0.545, 0.816, "实验组与对照组对比（96 h）",
        fontsize=20.0, fontweight="normal", color="#1A1A1A",
        ha="center", va="center",
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
