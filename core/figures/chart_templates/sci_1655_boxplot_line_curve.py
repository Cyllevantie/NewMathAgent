import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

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


def _resolve_colors():
    """Return default exact reference colors, or theme palette when overridden."""
    has_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )
    if has_override:
        cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
        if cmap_name and not (
            os.environ.get("NMA_FIG_PALETTE", "").strip()
            or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        ):
            cm = plt.get_cmap(cmap_name)
            cols = [matplotlib.colors.to_hex(cm(v)) for v in (0.18, 0.42, 0.68, 0.88)]
        else:
            pal = list(get_palette("auto"))
            while len(pal) < 4:
                pal.extend(pal)
            cols = [matplotlib.colors.to_hex(c) for c in pal[:4]]
        return cols, True

    return ["#87C4BB", "#106870", "#F9E0D9", "#DE967B"], False


def _gen_paired(rng, n, med_pre, iqr_pre, range_pre, med_post, iqr_post, range_post, corr=0.35, outliers_pre=(), outliers_post=()):
    """Generate realistic paired observations matching visual quartiles & ranges."""
    def _shape(n_pts, med, iqr, vmin, vmax, extra_out):
        lo_q, hi_q = iqr
        n_core = max(4, n_pts - len(extra_out))
        half = n_core // 2
        left_q = np.linspace(lo_q, med, max(2, n_core // 4 + 1), endpoint=False)
        right_q = np.linspace(med, hi_q, max(2, n_core // 4 + 1))[1:]
        low_tail = np.linspace(vmin, lo_q, max(2, half - len(left_q) + 1), endpoint=False)
        high_tail = np.linspace(hi_q, vmax, max(2, n_core - len(low_tail) - len(left_q) - len(right_q) + 1))[1:]
        vals = np.concatenate([low_tail, left_q, right_q, high_tail])
        if len(vals) < n_core:
            vals = np.concatenate([vals, rng.uniform(lo_q, hi_q, n_core - len(vals))])
        elif len(vals) > n_core:
            idx = np.linspace(0, len(vals) - 1, n_core).round().astype(int)
            vals = vals[idx]
        jitter = rng.normal(0, max(1.0, (hi_q - lo_q) * 0.08), size=n_core)
        vals = np.clip(vals + jitter, vmin, vmax)
        if extra_out:
            vals = np.concatenate([vals, np.asarray(extra_out, dtype=float)])
        return vals[:n_pts]

    pre = _shape(n, med_pre, iqr_pre, range_pre[0], range_pre[1], outliers_pre)
    post = _shape(n, med_post, iqr_post, range_post[0], range_post[1], outliers_post)
    pre_sorted = np.sort(pre)
    post_sorted = np.sort(post)
    perm_base = rng.permutation(n)
    order_pre = perm_base
    # Blend partial rank correlation between Pre and Post pairs
    noise_rank = rng.normal(0, 1.0, size=n)
    z_pre = (np.arange(n) - (n - 1) / 2.0) / max(1.0, n / 3.0)
    score = corr * z_pre + np.sqrt(max(0.0, 1.0 - corr ** 2)) * noise_rank
    order_post = perm_base[np.argsort(score)]
    pre_out = np.empty(n)
    post_out = np.empty(n)
    pre_out[order_pre] = pre_sorted
    post_out[order_post] = post_sorted
    return pre_out, post_out


def _draw_bracket(ax, x1, x2, y, tick_h, label, text_offset, fontsize=8.8):
    ax.plot(
        [x1, x1, x2, x2],
        [y - tick_h, y, y, y - tick_h],
        color="#000000",
        linewidth=1.15,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        clip_on=False,
        zorder=5,
    )
    if label == "ns":
        ax.text(
            0.5 * (x1 + x2),
            y + text_offset * 1.15,
            label,
            ha="center",
            va="bottom",
            fontsize=fontsize,
            color="#000000",
            fontweight="normal",
            zorder=6,
        )
    else:
        ax.text(
            0.5 * (x1 + x2),
            y + text_offset * 0.45,
            label,
            ha="center",
            va="bottom",
            fontsize=fontsize + 0.5,
            color="#000000",
            fontweight="medium",
            zorder=6,
        )


def _draw_panel(ax, spec, colors, is_recolor):
    sd_pre, sd_post, or_pre, or_post = spec["data"]
    groups = [sd_pre, sd_post, or_pre, or_post]
    positions = [0, 1, 2, 3]

    # Paired connecting lines behind boxes and points
    line_color = colors[1] if is_recolor else "#BEBDBE"
    line_alpha = 0.35 if is_recolor else 0.90
    for i in range(len(sd_pre)):
        ax.plot([0, 1], [sd_pre[i], sd_post[i]], color=line_color, linewidth=1.22, alpha=line_alpha, zorder=1)
    for i in range(len(or_pre)):
        ax.plot([2, 3], [or_pre[i], or_post[i]], color=line_color, linewidth=1.22, alpha=line_alpha, zorder=1)

    # Boxplots: thick colored outlines, hollow interior in default mode, tinted fill in recolor mode
    box_width = 0.44
    for pos, vals, col in zip(positions, groups, colors):
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        iqr = q3 - q1
        w_lo = vals[vals >= q1 - 1.5 * iqr].min()
        w_hi = vals[vals <= q3 + 1.5 * iqr].max()
        fc = matplotlib.colors.to_rgba(col, 0.38) if is_recolor else "none"
        rect = mpatches.Rectangle(
            (pos - box_width / 2.0, q1),
            box_width,
            max(q3 - q1, 1e-6),
            facecolor=fc,
            edgecolor=col,
            linewidth=2.0,
            zorder=2,
        )
        ax.add_patch(rect)
        # Median line
        ax.plot(
            [pos - box_width / 2.0, pos + box_width / 2.0],
            [med, med],
            color=col,
            linewidth=2.6,
            solid_capstyle="butt",
            zorder=2.5,
        )
        # Whiskers (no end caps, matching reference ggpubr/ggplot style)
        ax.plot([pos, pos], [q3, w_hi], color=col, linewidth=1.7, solid_capstyle="butt", zorder=2)
        ax.plot([pos, pos], [w_lo, q1], color=col, linewidth=1.7, solid_capstyle="butt", zorder=2)

    # Scatter points on top of boxes and lines
    for pos, vals, col in zip(positions, groups, colors):
        ax.scatter(
            np.full(len(vals), pos, dtype=float),
            vals,
            s=17,
            color=col,
            edgecolors="none",
            alpha=0.98,
            zorder=3,
        )

    # Significance brackets
    y_min, y_max = spec["ylim"]
    y_span = y_max - y_min
    tick_h = y_span * 0.013
    text_off = y_span * 0.018
    b_sd, b_or, b_pre, b_post = spec["brackets"]
    _draw_bracket(ax, 0, 1, b_sd[0], tick_h, b_sd[1], text_off)
    _draw_bracket(ax, 2, 3, b_or[0], tick_h, b_or[1], text_off)
    _draw_bracket(ax, 0, 2, b_pre[0], tick_h, b_pre[1], text_off)
    _draw_bracket(ax, 1, 3, b_post[0], tick_h, b_post[1], text_off)

    # Axes styling
    ax.set_xlim(-0.56, 3.56)
    ax.set_ylim(y_min, y_max)
    ax.set_yticks(spec["yticks"])
    ax.set_yticklabels([f"{int(v)}" for v in spec["yticks"]], fontsize=8.5, color="#111111")
    ax.set_xticks(positions)
    ax.set_xticklabels(
        ["稳态\n前期", "稳态\n后期", "响应\n前期", "响应\n后期"],
        fontsize=8.2,
        color="#111111",
        linespacing=1.08,
    )

    ax.set_title(spec["title"], fontsize=9.8, fontweight="bold", color="#111111", pad=7)
    if spec.get("ylabel"):
        ax.set_ylabel(spec["ylabel"], fontsize=9.8, color="#111111", labelpad=6)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.85)
    ax.spines["bottom"].set_linewidth(1.85)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")
    ax.tick_params(axis="both", which="major", direction="out", length=3.5, width=1.4, colors="#000000", pad=3)

    if is_recolor:
        ax.set_facecolor(matplotlib.colors.to_rgba(colors[0], 0.05))


def build_figure():
    rng = np.random.default_rng(20250921)
    colors, is_recolor = _resolve_colors()

    n_sd, n_or = 14, 25

    specs = [
        {
            "title": "抑控核心簇",
            "ylabel": "相对面积",
            "ylim": (-420, 8600),
            "yticks": [0, 2000, 4000, 6000, 8000],
            "brackets": [
                (2920, "ns"),
                (3850, "**"),
                (6100, "ns"),
                (7050, "***"),
            ],
            "data": (
                *_gen_paired(
                    rng, n_sd,
                    500, (240, 830), (60, 1620),
                    660, (390, 960), (180, 1460),
                    corr=0.25,
                ),
                *_gen_paired(
                    rng, n_or,
                    750, (340, 1280), (90, 2750),
                    1350, (960, 1880), (180, 3620),
                    corr=0.30,
                ),
            ),
        },
        {
            "title": "核心基准簇",
            "ylabel": "",
            "ylim": (-650, 14400),
            "yticks": [0, 5000, 10000],
            "brackets": [
                (6750, "*"),
                (6750, "****"),
                (10250, "ns"),
                (11950, "***"),
            ],
            "data": (
                *_gen_paired(
                    rng, n_sd,
                    3300, (1950, 3900), (720, 4950),
                    1880, (1480, 2180), (1200, 2850),
                    corr=0.42,
                ),
                *_gen_paired(
                    rng, n_or,
                    3400, (2400, 4650), (350, 6050),
                    850, (380, 1220), (80, 3250),
                    corr=0.32, outliers_post=(2950, 3250),
                ),
            ),
        },
        {
            "title": "框架支撑簇",
            "ylabel": "",
            "ylim": (-420, 9600),
            "yticks": [0, 2500, 5000, 7500],
            "brackets": [
                (4520, "****"),
                (4520, "****"),
                (6850, "ns"),
                (7950, "****"),
            ],
            "data": (
                *_gen_paired(
                    rng, n_sd,
                    380, (120, 1400), (20, 2050),
                    3000, (2550, 3550), (1850, 4280),
                    corr=0.38, outliers_pre=(3520,),
                ),
                *_gen_paired(
                    rng, n_or,
                    310, (140, 520), (30, 1450),
                    1950, (1480, 2260), (60, 3050),
                    corr=0.18, outliers_pre=(2450, 3280),
                ),
            ),
        },
        {
            "title": "调控活跃簇",
            "ylabel": "",
            "ylim": (-550, 13000),
            "yticks": [0, 5000, 10000],
            "brackets": [
                (6100, "ns"),
                (6100, "*"),
                (9450, "ns"),
                (10950, "****"),
            ],
            "data": (
                *_gen_paired(
                    rng, n_sd,
                    2450, (1000, 4100), (110, 5550),
                    1180, (760, 1520), (60, 1850),
                    corr=0.22,
                ),
                *_gen_paired(
                    rng, n_or,
                    1480, (460, 2820), (90, 5180),
                    2980, (2180, 3620), (220, 4560),
                    corr=0.18,
                ),
            ),
        },
        {
            "title": "框架/核心比值",
            "ylabel": "",
            "ylim": (-210, 4350),
            "yticks": [0, 1000, 2000, 3000, 4000],
            "brackets": [
                (1980, "**"),
                (1980, "ns"),
                (3080, "ns"),
                (3620, "****"),
            ],
            "data": (
                *_gen_paired(
                    rng, n_sd,
                    105, (40, 520), (10, 1180),
                    810, (660, 960), (290, 1100),
                    corr=0.35, outliers_pre=(1550,),
                ),
                *_gen_paired(
                    rng, n_or,
                    85, (38, 175), (8, 420),
                    165, (95, 290), (20, 470),
                    corr=0.10, outliers_pre=(1640, 1820),
                ),
            ),
        },
        {
            "title": "抑控/调控比值",
            "ylabel": "",
            "ylim": (-195, 4050),
            "yticks": [0, 1000, 2000, 3000, 4000],
            "brackets": [
                (1890, "*"),
                (1890, "**"),
                (2880, "ns"),
                (3420, "****"),
            ],
            "data": (
                *_gen_paired(
                    rng, n_sd,
                    280, (110, 810), (15, 1650),
                    42, (18, 82), (4, 270),
                    corr=0.30,
                ),
                *_gen_paired(
                    rng, n_or,
                    195, (75, 345), (12, 740),
                    580, (170, 745), (30, 1220),
                    corr=0.22, outliers_post=(1750,),
                ),
            ),
        },
    ]

    fig, axes = plt.subplots(2, 3, figsize=(8.6, 5.79), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.160, right=0.945, bottom=0.105, top=0.905, wspace=0.225, hspace=0.325)

    for ax, spec in zip(axes.flat, specs):
        _draw_panel(ax, spec, colors, is_recolor)

    # Top-left bold panel label matching reference layout
    fig.text(0.042, 0.935, "D", fontsize=22, fontweight="bold", color="#000000", ha="left", va="top")

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
