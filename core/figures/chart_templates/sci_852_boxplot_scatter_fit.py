# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    default_colors = ["#08919E", "#6F9FBF", "#BE3F52"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return pal[:3]
    return default_colors


def _mixture(rng, components, floor=5.82, ceil=None):
    parts = []
    for n, mode, p1, p2 in components:
        if mode == "uniform":
            parts.append(rng.uniform(p1, p2, size=n))
        elif mode == "normal":
            parts.append(rng.normal(p1, p2, size=n))
        elif mode == "choice":
            parts.append(np.asarray(p1, dtype=float))
    arr = np.concatenate(parts)
    arr = np.maximum(arr, floor)
    if ceil is not None:
        arr = np.minimum(arr, ceil)
    return arr


def _build_panels():
    rng = np.random.default_rng(20250852)

    # Panel A (top-left): bimodal NT, tight floor N, high dense T with small floor tail
    p1_n = _mixture(rng, [(115, "normal", 6.02, 0.08), (12, "uniform", 5.85, 6.26)], floor=5.82, ceil=6.28)
    p1_nt = _mixture(
        rng,
        [
            (38, "normal", 6.02, 0.09),
            (6, "uniform", 5.85, 6.32),
            (28, "normal", 11.05, 0.58),
            (1, "choice", [13.12], 0),
        ],
        floor=5.82,
        ceil=13.25,
    )
    p1_t = _mixture(
        rng,
        [
            (7, "uniform", 5.86, 6.65),
            (92, "normal", 12.22, 1.15),
            (8, "uniform", 13.6, 15.15),
        ],
        floor=5.82,
        ceil=15.30,
    )

    # Panel B (top-right)
    p2_n = _mixture(rng, [(65, "normal", 6.02, 0.09), (8, "uniform", 5.86, 6.28)], floor=5.82, ceil=6.30)
    p2_nt = _mixture(
        rng,
        [
            (16, "normal", 6.05, 0.14),
            (26, "normal", 11.10, 0.95),
            (2, "uniform", 8.5, 9.6),
            (2, "uniform", 12.4, 12.85),
        ],
        floor=5.82,
        ceil=12.95,
    )
    p2_t = _mixture(
        rng,
        [
            (9, "uniform", 5.85, 6.42),
            (46, "normal", 11.95, 0.88),
            (2, "uniform", 15.15, 15.22),
        ],
        floor=5.82,
        ceil=15.35,
    )

    # Panel C (mid-left)
    p3_n = _mixture(rng, [(80, "normal", 6.02, 0.08), (10, "uniform", 5.86, 6.25)], floor=5.82, ceil=6.28)
    p3_nt = _mixture(
        rng,
        [
            (13, "normal", 6.02, 0.11),
            (18, "normal", 11.08, 0.48),
            (3, "uniform", 9.6, 10.2),
            (2, "uniform", 12.15, 12.92),
        ],
        floor=5.82,
        ceil=13.05,
    )
    p3_t = _mixture(
        rng,
        [
            (5, "uniform", 5.90, 6.12),
            (38, "normal", 11.82, 0.82),
            (2, "uniform", 14.18, 14.26),
        ],
        floor=5.82,
        ceil=14.35,
    )

    # Panel D (mid-right): NT box stays flat near floor (<25% in upper cloud)
    p4_n = _mixture(rng, [(68, "normal", 6.02, 0.08), (8, "uniform", 5.86, 6.25)], floor=5.82, ceil=6.28)
    p4_nt = _mixture(
        rng,
        [
            (36, "normal", 6.06, 0.16),
            (8, "normal", 11.15, 0.85),
            (2, "choice", [13.18, 13.22], 0),
        ],
        floor=5.82,
        ceil=13.30,
    )
    p4_t = _mixture(
        rng,
        [
            (7, "uniform", 5.86, 6.60),
            (29, "normal", 11.55, 1.25),
            (2, "uniform", 13.8, 14.52),
        ],
        floor=5.82,
        ceil=14.60,
    )

    # Panel E (bot-left): N box stays flat near floor (>76% near floor, dense upper band)
    p5_n = _mixture(
        rng,
        [
            (205, "normal", 6.02, 0.09),
            (30, "uniform", 5.86, 6.52),
            (62, "normal", 11.20, 1.00),
            (5, "uniform", 13.4, 14.10),
        ],
        floor=5.82,
        ceil=14.20,
    )
    p5_nt = _mixture(
        rng,
        [
            (11, "normal", 6.05, 0.14),
            (13, "normal", 10.65, 0.72),
            (5, "uniform", 14.1, 16.0),
            (1, "choice", [17.22], 0),
        ],
        floor=5.82,
        ceil=17.30,
    )
    p5_t = _mixture(
        rng,
        [
            (32, "normal", 16.35, 0.85),
            (3, "uniform", 14.2, 14.8),
            (4, "uniform", 17.6, 18.12),
        ],
        floor=14.0,
        ceil=18.20,
    )

    # Panel F (bot-right)
    p6_n = _mixture(
        rng,
        [
            (74, "normal", 6.02, 0.08),
            (6, "uniform", 5.86, 6.24),
            (4, "choice", [9.82, 9.95, 10.08, 10.18], 0),
        ],
        floor=5.82,
        ceil=10.25,
    )
    p6_nt = _mixture(
        rng,
        [
            (18, "normal", 6.02, 0.10),
            (25, "normal", 12.15, 0.98),
            (3, "uniform", 13.6, 14.15),
        ],
        floor=5.82,
        ceil=14.20,
    )
    p6_t = _mixture(
        rng,
        [
            (3, "choice", [5.95, 6.00, 6.04], 0),
            (3, "choice", [10.05, 10.08, 11.05], 0),
            (34, "normal", 12.95, 0.65),
            (3, "uniform", 14.2, 14.55),
        ],
        floor=5.82,
        ceil=14.65,
    )

    return [
        {
            "title": "队列 A",
            "ylabel": r"$\log_2$(指标 M1 强度)",
            "panel_tag": "d",
            "data": [p1_n, p1_nt, p1_t],
            "ylim": (5.55, 20.55),
            "yticks": [10, 15, 20],
            "brackets": [(0, 2, 17.55, r"$1.22 \times 10^{-59}$"), (1, 2, 15.80, r"$9.29 \times 10^{-17}$")],
            "label_offset": 0.25,
        },
        {
            "title": "队列 B",
            "ylabel": r"$\log_2$(指标 M1 强度)",
            "panel_tag": None,
            "data": [p2_n, p2_nt, p2_t],
            "ylim": (5.55, 20.55),
            "yticks": [10, 15, 20],
            "brackets": [(0, 2, 17.55, r"$7.19 \times 10^{-26}$"), (1, 2, 15.80, r"$0.00836$")],
            "label_offset": 0.25,
        },
        {
            "title": "队列 C",
            "ylabel": r"$\log_2$(指标 M1 强度)",
            "panel_tag": None,
            "data": [p3_n, p3_nt, p3_t],
            "ylim": (5.45, 18.65),
            "yticks": [10, 15],
            "brackets": [(0, 2, 16.20, r"$1.55 \times 10^{-25}$"), (1, 2, 14.50, r"$3.55 \times 10^{-6}$")],
            "label_offset": 0.24,
        },
        {
            "title": "队列 D",
            "ylabel": r"$\log_2$(指标 M1 强度)",
            "panel_tag": None,
            "data": [p4_n, p4_nt, p4_t],
            "ylim": (5.45, 18.65),
            "yticks": [10, 15],
            "brackets": [(0, 2, 16.20, r"$3.6 \times 10^{-18}$"), (1, 2, 14.50, r"$3.28 \times 10^{-5}$")],
            "label_offset": 0.24,
        },
        {
            "title": "队列 E",
            "ylabel": r"$\log_2$(指标 M2 强度)",
            "panel_tag": "e",
            "data": [p5_n, p5_nt, p5_t],
            "ylim": (5.55, 25.55),
            "yticks": [10, 15, 20, 25],
            "brackets": [(0, 2, 21.70, r"$6.84 \times 10^{-19}$"), (1, 2, 19.70, r"$8.57 \times 10^{-6}$")],
            "label_offset": 0.34,
        },
        {
            "title": "队列 F（扩展采样）",
            "ylabel": r"$\log_2$(指标 M3 强度)",
            "panel_tag": "f",
            "data": [p6_n, p6_nt, p6_t],
            "ylim": (5.50, 19.80),
            "yticks": [10, 15],
            "brackets": [(0, 2, 17.30, r"$6.4 \times 10^{-25}$"), (1, 2, 15.80, r"$0.00835$")],
            "label_offset": 0.26,
        },
    ]


def _draw_panel(ax, spec, colors, jitter_rng):
    data = spec["data"]
    positions = [0, 1, 2]

    # Plot jittered scatter points behind box outlines so edges & medians stay crisp
    for pos, vals, col in zip(positions, data, colors):
        # Slightly wider jitter for dense floor bands to match reference density
        n = len(vals)
        is_floor = vals < 6.45
        jitter = np.empty(n, dtype=float)
        nf = int(np.sum(is_floor))
        if nf > 0:
            jitter[is_floor] = jitter_rng.uniform(-0.18, 0.18, size=nf)
        if n - nf > 0:
            jitter[~is_floor] = jitter_rng.uniform(-0.145, 0.145, size=n - nf)
        ax.scatter(
            pos + jitter,
            vals,
            s=17.5,
            color=col,
            edgecolors="none",
            alpha=0.92,
            zorder=2,
            linewidths=0,
        )

    # Overlay crisp hollow boxplots with colored edges, thick median, no caps, no fliers
    bp = ax.boxplot(
        data,
        positions=positions,
        widths=0.60,
        patch_artist=True,
        showfliers=False,
        showcaps=False,
        whis=1.5,
        zorder=3,
    )
    for idx, col in enumerate(colors):
        patch = bp["boxes"][idx]
        patch.set_facecolor("none")
        patch.set_edgecolor(col)
        patch.set_linewidth(1.65)
        bp["medians"][idx].set_color(col)
        bp["medians"][idx].set_linewidth(2.8)
        bp["whiskers"][2 * idx].set_color(col)
        bp["whiskers"][2 * idx].set_linewidth(1.3)
        bp["whiskers"][2 * idx + 1].set_color(col)
        bp["whiskers"][2 * idx + 1].set_linewidth(1.3)

    # Significance horizontal brackets (pure horizontal bars, matching Nature style)
    dy = spec["label_offset"]
    for x0, x1, y, label in spec["brackets"]:
        ax.plot([x0, x1], [y, y], color="#1D1D1D", linewidth=0.98, solid_capstyle="butt", zorder=4)
        ax.text(
            0.5 * (x0 + x1),
            y + dy,
            label,
            ha="center",
            va="bottom",
            fontsize=10.6,
            color="#111111",
            zorder=5,
        )

    ax.set_title(spec["title"], loc="left", fontsize=11.4, pad=6.5, color="#111111")
    ax.set_ylabel(spec["ylabel"], fontsize=10.9, labelpad=4, color="#111111")
    ax.set_xlim(-0.62, 2.62)
    ax.set_ylim(*spec["ylim"])
    ax.set_xticks(positions)
    ax.set_xticklabels(["基准", "过渡", "目标"], fontsize=10.6, color="#111111")
    ax.set_yticks(spec["yticks"])
    ax.set_yticklabels([str(t) for t in spec["yticks"]], fontsize=10.5, color="#111111")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#222222")
    ax.spines["left"].set_linewidth(0.92)
    ax.spines["bottom"].set_color("#222222")
    ax.spines["bottom"].set_linewidth(0.92)
    ax.tick_params(axis="both", direction="out", length=3.5, width=0.92, colors="#222222", pad=3.5)

    if spec["panel_tag"] is not None:
        ax.text(
            -0.25,
            1.145,
            spec["panel_tag"],
            transform=ax.transAxes,
            fontsize=16.5,
            fontweight="bold",
            va="top",
            ha="left",
            color="#000000",
        )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    panels = _build_panels()
    jitter_rng = np.random.default_rng(77123)

    # Match reference aspect ratio (849x1099 -> AR=0.7725)
    fig, axes = plt.subplots(3, 2, figsize=(6.35, 8.22), dpi=240, facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.125, right=0.975, bottom=0.050, top=0.935, wspace=0.30, hspace=0.34)

    for ax, spec in zip(axes.flat, panels):
        _draw_panel(ax, spec, colors, jitter_rng)

    # Corner invisible anchors to lock exact figure aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, " ", fontsize=1, alpha=0.0)
    fig.text(0.998, 0.998, " ", fontsize=1, alpha=0.0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
