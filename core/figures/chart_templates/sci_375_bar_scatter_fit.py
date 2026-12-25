import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# Colors: exact sampled RGB from reference image
_DEFAULT_COLORS = ["#2AA7DE", "#F6BD21", "#CA0E12", "#25377F"]
_HAS_THEME = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
if _HAS_THEME:
    _pal = list(get_palette("auto"))
    COLORS = [_pal[i % len(_pal)] for i in range(4)]
else:
    COLORS = list(_DEFAULT_COLORS)

LABELS = ["高收入组", "中高收入组", "中低收入组", "低收入组"]


def _cluster(rng, n, cx, cy, sx, sy, xlo=None, xhi=None, ylo=None, yhi=None):
    x = rng.normal(cx, sx, n)
    y = rng.normal(cy, sy, n)
    if xlo is not None or xhi is not None:
        x = np.clip(x, -1e9 if xlo is None else xlo, 1e9 if xhi is None else xhi)
    if ylo is not None or yhi is not None:
        y = np.clip(y, -1e9 if ylo is None else ylo, 1e9 if yhi is None else yhi)
    return x, y


def _cat(*parts):
    return np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts])


def _shared_left_pill(rng):
    # Shared leftmost vertical yellow pill at x ~ 1.78, y ~ 690..980 across a-d
    x = rng.normal(1.78, 0.045, 22)
    y = np.concatenate([
        rng.uniform(690, 760, 7),
        rng.uniform(885, 980, 15),
    ])
    return x, y


def _build_top_data(rng):
    pill = _shared_left_pill(rng)

    # Panel a: 4 groups (indigo empty/minimal)
    a_high = _cat(
        _cluster(rng, 18, 2.55, 340, 0.22, 85, 2.15, 3.0, 150, 490),
        _cluster(rng, 22, 3.25, 260, 0.35, 95, 2.4, 3.9, 120, 480),
        _cluster(rng, 28, 3.95, 580, 0.25, 130, 3.4, 4.4, 320, 820),
        _cluster(rng, 42, 4.35, 910, 0.24, 155, 3.8, 4.9, 600, 1230),
        _cluster(rng, 28, 5.15, 760, 0.32, 160, 4.6, 5.9, 530, 1080),
    )
    a_upmid = _cat(
        pill,
        _cluster(rng, 26, 4.25, 1340, 0.22, 105, 3.85, 4.7, 1140, 1540),
        _cluster(rng, 16, 5.50, 1535, 0.28, 32, 4.95, 6.1, 1470, 1600),
        _cluster(rng, 18, 5.55, 1940, 0.30, 65, 5.05, 6.2, 1860, 2110),
        _cluster(rng, 14, 7.25, 1715, 0.26, 48, 6.75, 7.75, 1640, 1820),
        _cluster(rng, 16, 7.22, 2135, 0.26, 58, 6.75, 7.75, 2050, 2270),
    )
    a_lowmid = _cat(
        _cluster(rng, 14, 3.02, 1025, 0.14, 35, 2.75, 3.3, 960, 1090),
        _cluster(rng, 14, 3.05, 1310, 0.13, 35, 2.8, 3.35, 1245, 1380),
    )
    a_low = (np.array([]), np.array([]))

    # Panel b
    b_high = _cat(
        _cluster(rng, 18, 3.4, 380, 0.72, 135, 2.2, 4.9, 150, 610),
        _cluster(rng, 10, 5.3, 410, 0.25, 125, 4.8, 5.8, 260, 600),
        _cluster(rng, 32, 6.65, 1180, 0.38, 210, 6.05, 7.5, 900, 1600),
        _cluster(rng, 45, 7.35, 1620, 0.42, 200, 6.25, 8.2, 1180, 1980),
        _cluster(rng, 42, 8.25, 1400, 0.55, 250, 7.2, 9.25, 950, 1900),
        _cluster(rng, 16, 8.65, 1650, 0.35, 190, 7.9, 9.28, 1250, 1920),
    )
    b_upmid = _cat(
        pill,
        _cluster(rng, 18, 7.25, 2105, 0.28, 45, 6.75, 7.8, 2020, 2190),
        _cluster(rng, 22, 7.35, 2560, 0.32, 160, 6.8, 7.9, 2320, 2900),
        _cluster(rng, 24, 8.45, 2480, 0.38, 130, 7.75, 9.25, 2220, 2720),
        _cluster(rng, 22, 8.55, 2055, 0.42, 65, 7.75, 9.25, 1960, 2180),
    )
    b_lowmid = _cat(
        _cluster(rng, 15, 7.15, 1755, 0.28, 42, 6.6, 7.7, 1680, 1835),
        _cluster(rng, 16, 7.15, 2230, 0.28, 48, 6.6, 7.7, 2145, 2340),
    )
    b_low = (np.array([]), np.array([]))

    # Panel c
    c_high = _cat(
        _cluster(rng, 18, 3.3, 355, 0.65, 120, 2.2, 4.7, 170, 560),
        _cluster(rng, 14, 4.95, 360, 0.28, 120, 4.3, 5.4, 180, 580),
        _cluster(rng, 36, 5.65, 1120, 0.48, 220, 4.7, 6.6, 750, 1520),
        _cluster(rng, 44, 6.75, 1380, 0.55, 280, 5.7, 7.9, 820, 1920),
        _cluster(rng, 42, 8.15, 1420, 0.58, 260, 7.1, 9.25, 860, 1890),
    )
    c_upmid = _cat(
        pill,
        _cluster(rng, 16, 7.05, 1700, 0.25, 42, 6.6, 7.6, 1620, 1785),
        _cluster(rng, 18, 7.25, 2070, 0.30, 55, 6.65, 7.9, 1970, 2180),
        _cluster(rng, 22, 7.35, 2480, 0.35, 155, 6.8, 8.0, 2250, 2850),
        _cluster(rng, 22, 8.45, 2520, 0.40, 125, 7.75, 9.25, 2320, 2720),
        _cluster(rng, 20, 8.55, 2035, 0.42, 58, 7.8, 9.25, 1950, 2145),
    )
    c_lowmid = _cat(
        _cluster(rng, 14, 7.00, 1720, 0.28, 38, 6.5, 7.55, 1650, 1790),
        _cluster(rng, 16, 6.95, 2190, 0.28, 45, 6.45, 7.55, 2100, 2300),
    )
    c_low = (np.array([]), np.array([]))

    # Panel d: all 4 groups strongly present
    d_high = _cat(
        _cluster(rng, 18, 2.75, 300, 0.32, 105, 2.15, 3.3, 100, 490),
        _cluster(rng, 20, 3.65, 280, 0.38, 110, 2.9, 4.4, 100, 520),
        _cluster(rng, 34, 4.45, 760, 0.28, 175, 3.9, 5.0, 450, 1120),
        _cluster(rng, 28, 5.20, 740, 0.35, 165, 4.6, 5.9, 480, 1080),
        _cluster(rng, 22, 4.35, 1080, 0.25, 130, 3.8, 4.85, 860, 1320),
    )
    d_low = _cat(
        _cluster(rng, 22, 4.48, 1060, 0.16, 175, 4.15, 4.82, 760, 1380),
        _cluster(rng, 18, 4.62, 1620, 0.18, 140, 4.25, 5.0, 1360, 1880),
        _cluster(rng, 10, 4.45, 1340, 0.15, 95, 4.15, 4.78, 1180, 1520),
    )
    d_lowmid = _cat(
        _cluster(rng, 10, 2.85, 1265, 0.14, 42, 2.55, 3.15, 1180, 1340),
        _cluster(rng, 10, 2.92, 1595, 0.14, 48, 2.6, 3.22, 1510, 1690),
        _cluster(rng, 8, 2.95, 965, 0.12, 32, 2.7, 3.2, 910, 1020),
        _cluster(rng, 22, 4.65, 1600, 0.38, 210, 4.0, 5.3, 1220, 1980),
        _cluster(rng, 14, 5.55, 2060, 0.18, 45, 5.2, 5.9, 1980, 2140),
        _cluster(rng, 14, 5.58, 1650, 0.22, 52, 5.15, 6.0, 1550, 1750),
    )
    d_upmid = _cat(
        pill,
        _cluster(rng, 24, 4.55, 1500, 0.32, 220, 3.9, 5.2, 1020, 1940),
        _cluster(rng, 16, 5.15, 1460, 0.28, 65, 4.65, 5.7, 1360, 1590),
        _cluster(rng, 14, 7.25, 1615, 0.28, 48, 6.75, 7.8, 1540, 1740),
        _cluster(rng, 14, 7.22, 2015, 0.26, 55, 6.75, 7.75, 1930, 2140),
    )

    return [
        [a_high, a_upmid, a_lowmid, a_low],
        [b_high, b_upmid, b_lowmid, b_low],
        [c_high, c_upmid, c_lowmid, c_low],
        [d_high, d_upmid, d_lowmid, d_low],
    ]


def _diag_cloud(rng, n, x0, x1, slope, spread_y, ylo=1, yhi=420):
    x = rng.uniform(x0, x1, n)
    y = x * slope + rng.normal(0, spread_y, n)
    y = np.clip(y, ylo, yhi)
    return x, y


def _build_bottom_data(rng):
    # Panel e
    e_high = _diag_cloud(rng, 32, 0.09, 0.22, 165, 6.0, 8, 44)
    e_lowmid = _diag_cloud(rng, 16, 0.025, 0.06, 250, 3.2, 3, 20)
    e_upmid = _cat(
        _diag_cloud(rng, 12, 0.012, 0.045, 220, 2.0, 2, 12),
        _cluster(rng, 22, 0.54, 155, 0.075, 24, 0.45, 0.76, 118, 236),
    )
    e_low = _diag_cloud(rng, 5, 0.006, 0.025, 190, 1.5, 1, 7)

    # Panel f
    f_high = _diag_cloud(rng, 42, 0.17, 0.34, 215, 9.5, 26, 78)
    f_lowmid = _diag_cloud(rng, 18, 0.055, 0.11, 285, 4.5, 10, 34)
    f_upmid = _cat(
        _diag_cloud(rng, 12, 0.012, 0.05, 225, 2.2, 2, 14),
        _cluster(rng, 24, 1.00, 282, 0.14, 48, 0.84, 1.38, 222, 415),
    )
    f_low = _diag_cloud(rng, 5, 0.006, 0.025, 190, 1.5, 1, 8)

    # Panel g (similar to f, slightly higher blue cluster floor)
    g_high = _diag_cloud(rng, 42, 0.17, 0.34, 222, 9.2, 30, 78)
    g_lowmid = _diag_cloud(rng, 18, 0.055, 0.11, 290, 4.5, 11, 35)
    g_upmid = _cat(
        _diag_cloud(rng, 12, 0.012, 0.05, 225, 2.2, 2, 14),
        _cluster(rng, 24, 1.00, 285, 0.14, 48, 0.84, 1.38, 222, 415),
    )
    g_low = _diag_cloud(rng, 5, 0.006, 0.025, 190, 1.5, 1, 8)

    # Panel h
    h_high = _diag_cloud(rng, 32, 0.05, 0.175, 185, 5.5, 6, 36)
    h_lowmid = _diag_cloud(rng, 24, 0.10, 0.18, 335, 6.2, 26, 65)
    h_upmid = _cat(
        _diag_cloud(rng, 10, 0.010, 0.04, 210, 2.0, 2, 11),
        _cluster(rng, 22, 0.54, 150, 0.072, 22, 0.46, 0.74, 112, 222),
    )
    h_low = _diag_cloud(rng, 12, 0.012, 0.058, 240, 2.8, 2, 18)

    return [
        [e_high, e_upmid, e_lowmid, e_low],
        [f_high, f_upmid, f_lowmid, f_low],
        [g_high, g_upmid, g_lowmid, g_low],
        [h_high, h_upmid, h_lowmid, h_low],
    ]


def main():
    rng = np.random.default_rng(202503)

    # Exact aspect ratio matching reference image (1785x1490 -> ar = 1.198)
    fig = plt.figure(figsize=(11.98, 10.0), facecolor="#FFFFFF")

    left = 0.078
    right = 0.988
    wgap = 0.030
    col_w = (right - left - 3 * wgap) / 4.0
    xs = [left + i * (col_w + wgap) for i in range(4)]

    top_data = _build_top_data(rng)
    bot_data = _build_bottom_data(rng)

    # Row 1: a-d
    y1, h1 = 0.676, 0.296
    for i in range(4):
        ax = fig.add_axes([xs[i], y1, col_w, h1])
        # Plot order: high, upper-middle, lower-middle, low (matches visual layering)
        for g_idx in [0, 1, 2, 3]:
            px, py = top_data[i][g_idx]
            if len(px) == 0:
                continue
            ax.scatter(
                px, py,
                s=17,
                c=COLORS[g_idx],
                edgecolors="#FFFFFF",
                linewidths=0.38,
                alpha=0.90,
                zorder=2 + g_idx,
            )
        ax.set_xlim(-0.45 if i == 0 else -0.22, 9.65)
        ax.set_ylim(0, 2950)
        ax.set_xticks([0, 2, 4, 6, 8])
        ax.set_yticks([0, 500, 1000, 1500, 2000, 2500])
        ax.tick_params(axis="both", which="major", labelsize=10, length=4, width=0.8, color="#222222", pad=4)
        for spine in ax.spines.values():
            spine.set_linewidth(0.85)
            spine.set_color("#222222")
        if i == 0:
            ax.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))
            ax.set_ylabel("单位净经济效益（美元/吨）", fontsize=11, labelpad=8, color="#111111")
        else:
            ax.set_yticklabels([])
        ax.set_xlabel("单位气候效益\n（吨 $\\mathrm{CO_2}$ 当量/吨）", fontsize=10.2, labelpad=7, color="#111111")
        fig.text(xs[i] - 0.015, y1 + h1 + 0.005, chr(ord("a") + i), fontsize=13.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    # Row 2: e-h
    y2, h2 = 0.274, 0.296
    for i in range(4):
        ax = fig.add_axes([xs[i], y2, col_w, h2])
        for g_idx in [0, 1, 2, 3]:
            px, py = bot_data[i][g_idx]
            if len(px) == 0:
                continue
            ax.scatter(
                px, py,
                s=15,
                c=COLORS[g_idx],
                edgecolors="#FFFFFF",
                linewidths=0.35,
                alpha=0.86,
                zorder=2 + g_idx,
            )
        ax.set_xlim(-0.03, 1.44)
        ax.set_ylim(0, 425)
        ax.set_xticks([0, 0.5, 1.0])
        ax.set_xticklabels(["0", "0.5", "1.0"])
        ax.set_yticks([0, 50, 100, 150, 200, 250, 300, 350, 400])
        ax.tick_params(axis="both", which="major", labelsize=10, length=4, width=0.8, color="#222222", pad=4)
        for spine in ax.spines.values():
            spine.set_linewidth(0.85)
            spine.set_color("#222222")
        if i == 0:
            ax.set_ylabel("累计净经济效益（十亿美元）", fontsize=11, labelpad=8, color="#111111")
        else:
            ax.set_yticklabels([])
        ax.set_xlabel("累计气候效益\n（十亿吨 $\\mathrm{CO_2}$ 当量）", fontsize=10.2, labelpad=7, color="#111111")
        fig.text(xs[i] - 0.015, y2 + h2 + 0.005, chr(ord("e") + i), fontsize=13.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    # Rows 3 & 4: Stacked horizontal 100% bar charts
    econ_pcts = [
        [23.5, 70.8, 5.5, 0.2],   # i
        [29.3, 65.4, 5.1, 0.2],   # j
        [28.7, 66.1, 5.0, 0.2],   # k
        [23.2, 52.6, 22.5, 1.7],  # l
    ]
    clim_pcts = [
        [39.4, 56.7, 3.7, 0.2],   # m
        [38.2, 57.3, 4.3, 0.2],   # n
        [37.6, 58.0, 4.2, 0.2],   # o
        [36.2, 45.9, 16.4, 1.5],  # p
    ]

    bar_specs = [
        (0.118, 0.031, econ_pcts, "经济效益占比（%）", ["i", "j", "k", "l"]),
        (0.055, 0.031, clim_pcts, "气候效益占比（%）", ["m", "n", "o", "p"]),
    ]
    for yb, hb, rows_data, title_txt, letters in bar_specs:
        for i in range(4):
            ax = fig.add_axes([xs[i], yb, col_w, hb])
            vals = rows_data[i]
            cum = 0.0
            for g_idx, v in enumerate(vals):
                ax.barh([0], [v], left=cum, height=1.0, color=COLORS[g_idx], edgecolor="none")
                if v >= 10.0:
                    ax.text(
                        cum + v * 0.5, 0.0,
                        f"{v:.1f}",
                        ha="center", va="center",
                        fontsize=10.2,
                        color="#111111",
                    )
                cum += v
            ax.set_xlim(0, 100)
            ax.set_ylim(-0.5, 0.5)
            ax.set_xticks([])
            ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)
            ax.set_title(title_txt, fontsize=10.3, pad=5, color="#111111")
            fig.text(xs[i] - 0.015, yb + hb + 0.006, letters[i], fontsize=13.5, fontweight="bold", ha="left", va="bottom", color="#111111")

    # Bottom legend centered across figure width
    handles = [
        Line2D(
            [0], [0],
            marker="o",
            color="none",
            markerfacecolor=COLORS[g_idx],
            markeredgecolor="#111111",
            markeredgewidth=1.0,
            markersize=9.5,
            label=LABELS[g_idx],
        )
        for g_idx in range(4)
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.515, 0.006),
        ncol=4,
        frameon=False,
        fontsize=10.5,
        handletextpad=0.35,
        columnspacing=8.0,
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
