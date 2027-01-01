# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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


# 8 discrete categories (column-major order matching reference 2x4 legend)
LABELS = [
    "簇群 A (活跃)",
    "簇群 A (基线)",
    "簇群 A (M1$^+$)",
    "簇群 A (M2$^+$)",
    "簇群 A (M3$^+$)",
    "簇群 B (过渡)",
    "簇群 C (稳态)",
    "簇群 C (M2$^+$)",
]

ORIG_COLORS = [
    "#1A28FF",  # 0: vivid blue
    "#00B8F0",  # 1: bright cyan
    "#FFCA00",  # 2: golden yellow
    "#FF4070",  # 3: coral rose pink
    "#C8008F",  # 4: vivid magenta
    "#1AA83A",  # 5: emerald green
    "#6E00D4",  # 6: deep violet purple
    "#C494FF",  # 7: soft lavender
]


def _resolve_colors():
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        raw = list(get_palette("auto"))
        if raw:
            return [raw[i % len(raw)] for i in range(len(ORIG_COLORS))]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [cmap(v) for v in np.linspace(0.08, 0.92, len(ORIG_COLORS))]
    return list(ORIG_COLORS)


def _sample_branch_band(rng, n, x_center, half_width, y_lo, y_hi, cat_probs, jitter_edge=0.0):
    """Sample points in a rectangular pseudotime branch band with subtle edge softness."""
    u = rng.uniform(-1.0, 1.0, size=n)
    x = x_center + half_width * u
    if jitter_edge > 0:
        x = x + rng.normal(0.0, jitter_edge, size=n)
    y = rng.uniform(y_lo, y_hi, size=n)
    probs = np.asarray(cat_probs, dtype=float)
    probs = probs / probs.sum()
    c = rng.choice(len(probs), size=n, p=probs)
    return x, y, c


def _sample_control_data(rng):
    """Synthetic pseudotime branch distribution for the baseline condition (基准工况)."""
    xs, ys, cs = [], [], []

    def add(x, y, c):
        xs.append(x)
        ys.append(y)
        cs.append(c)

    # Top trunk: x centered at 0.0
    # Upper cap (y: 102..119) — slightly airier density, rich in blue, magenta, pink
    add(*_sample_branch_band(
        rng, 145, 0.0, 0.21, 102.0, 119.0,
        [0.24, 0.14, 0.07, 0.23, 0.28, 0.02, 0.01, 0.01], jitter_edge=0.006,
    ))
    # Focal blue dot cluster near (0, 111.5)
    bx = rng.normal(0.0, 0.03, size=14)
    by = rng.normal(111.5, 2.2, size=14)
    add(bx, by, np.zeros(14, dtype=int))

    # Dense middle band of top trunk (y: 86..102) — magenta, yellow, pink, cyan
    add(*_sample_branch_band(
        rng, 320, 0.0, 0.215, 86.0, 102.0,
        [0.05, 0.12, 0.29, 0.22, 0.29, 0.02, 0.01, 0.00], jitter_edge=0.008,
    ))
    # Lower top trunk (y: 72..86) — sparser transition
    add(*_sample_branch_band(
        rng, 68, 0.0, 0.205, 72.0, 86.0,
        [0.03, 0.16, 0.24, 0.18, 0.19, 0.20, 0.00, 0.00], jitter_edge=0.005,
    ))
    # Small yellow/green cluster just right of split stem
    add(*_sample_branch_band(
        rng, 14, 0.03, 0.09, 68.5, 76.0,
        [0.00, 0.12, 0.38, 0.08, 0.08, 0.34, 0.00, 0.00],
    ))

    # Left branch: x centered at -0.50
    # Upper left (y: 48..66.5) — moderate green with cyan/yellow
    add(*_sample_branch_band(
        rng, 118, -0.50, 0.205, 48.0, 66.5,
        [0.02, 0.14, 0.10, 0.02, 0.01, 0.64, 0.03, 0.04], jitter_edge=0.005,
    ))
    # Middle left (y: 12..48) — airy green with scattered purple/lavender/cyan
    add(*_sample_branch_band(
        rng, 128, -0.50, 0.205, 12.0, 48.0,
        [0.01, 0.08, 0.02, 0.01, 0.00, 0.64, 0.16, 0.08], jitter_edge=0.005,
    ))
    # Transition just above bottom purple cap (y: 6.5..14)
    add(*_sample_branch_band(
        rng, 38, -0.50, 0.205, 6.5, 14.0,
        [0.00, 0.04, 0.00, 0.00, 0.00, 0.36, 0.42, 0.18],
    ))
    # Dense rectangular bottom cap (y: -4.8..6.2) — overwhelmingly purple + lavender
    add(*_sample_branch_band(
        rng, 300, -0.50, 0.215, -4.8, 6.2,
        [0.00, 0.02, 0.00, 0.00, 0.00, 0.03, 0.82, 0.13], jitter_edge=0.004,
    ))

    # Right branch: x centered at +0.50 — very dense rectangular block (y: 51.5..62.5)
    add(*_sample_branch_band(
        rng, 320, 0.50, 0.215, 51.5, 62.5,
        [0.04, 0.31, 0.40, 0.11, 0.08, 0.05, 0.00, 0.01], jitter_edge=0.004,
    ))
    # Stray points slightly above right block
    add(*_sample_branch_band(
        rng, 9, 0.50, 0.18, 62.5, 70.5,
        [0.00, 0.22, 0.22, 0.11, 0.00, 0.45, 0.00, 0.00],
    ))

    x = np.concatenate(xs)
    y = np.concatenate(ys)
    c = np.concatenate(cs)
    order = rng.permutation(len(x))
    return x[order], y[order], c[order]


def _sample_treated_data(rng):
    """Synthetic pseudotime branch distribution for the perturbed condition (扰动工况)."""
    xs, ys, cs = [], [], []

    def add(x, y, c):
        xs.append(x)
        ys.append(y)
        cs.append(c)

    # Top trunk: x centered at 0.0
    # Ultra-dense cap (y: 108..119) — dominated by magenta and blue
    add(*_sample_branch_band(
        rng, 490, 0.0, 0.215, 108.0, 119.0,
        [0.32, 0.07, 0.08, 0.15, 0.36, 0.01, 0.01, 0.00], jitter_edge=0.004,
    ))
    # Upper-mid band (y: 91..108) — dense yellow, pink, magenta, cyan
    add(*_sample_branch_band(
        rng, 250, 0.0, 0.21, 91.0, 108.0,
        [0.05, 0.14, 0.34, 0.20, 0.24, 0.02, 0.01, 0.00], jitter_edge=0.006,
    ))
    # Lower top trunk (y: 70.5..91) — moderate yellow, cyan, pink, green
    add(*_sample_branch_band(
        rng, 108, 0.0, 0.205, 70.5, 91.0,
        [0.04, 0.18, 0.29, 0.18, 0.14, 0.17, 0.00, 0.00], jitter_edge=0.005,
    ))

    # Left branch: x centered at -0.50 — MUCH denser than baseline throughout
    # Upper left (y: 48..66.5) — moderately dense green + cyan/yellow/pink
    add(*_sample_branch_band(
        rng, 185, -0.50, 0.208, 48.0, 66.5,
        [0.02, 0.14, 0.11, 0.06, 0.03, 0.56, 0.04, 0.04], jitter_edge=0.005,
    ))
    # Middle left (y: 22..48) — very dense green column
    add(*_sample_branch_band(
        rng, 320, -0.50, 0.212, 22.0, 48.0,
        [0.01, 0.06, 0.02, 0.02, 0.01, 0.72, 0.11, 0.05], jitter_edge=0.005,
    ))
    # Transition band (y: 10..24) — dense overlap of green and purple
    add(*_sample_branch_band(
        rng, 190, -0.50, 0.212, 10.0, 24.0,
        [0.00, 0.03, 0.00, 0.01, 0.00, 0.42, 0.40, 0.14], jitter_edge=0.005,
    ))
    # Dense bottom purple cap (y: -4.8..12)
    add(*_sample_branch_band(
        rng, 255, -0.50, 0.215, -4.8, 12.0,
        [0.00, 0.01, 0.00, 0.00, 0.00, 0.07, 0.78, 0.14], jitter_edge=0.004,
    ))

    # Right branch: x centered at +0.50 — dramatically sparser!
    add(*_sample_branch_band(
        rng, 36, 0.50, 0.205, 51.5, 62.5,
        [0.10, 0.24, 0.16, 0.22, 0.10, 0.10, 0.02, 0.06], jitter_edge=0.005,
    ))

    x = np.concatenate(xs)
    y = np.concatenate(ys)
    c = np.concatenate(cs)
    order = rng.permutation(len(x))
    return x[order], y[order], c[order]


def _draw_skeleton(ax):
    """Draw the forked pseudotime trajectory backbone matching the reference."""
    line_kw = dict(
        color="#2B2B2B",
        linewidth=1.1,
        solid_capstyle="round",
        solid_joinstyle="round",
        zorder=5,
        alpha=0.92,
    )
    # Main top vertical stem from split to top
    ax.plot([0.0, 0.0], [68.8, 113.0], **line_kw)

    # Left gently sloped shoulder down into left vertical branch
    t_left = np.array([
        [0.00, 68.8],
        [-0.22, 68.4],
        [-0.42, 67.9],
        [-0.48, 67.5],
        [-0.50, 66.2],
        [-0.50, 5.5],
    ])
    ax.plot(t_left[:, 0], t_left[:, 1], **line_kw)

    # Right gently sloped shoulder down into short right vertical stub
    t_right = np.array([
        [0.00, 68.8],
        [0.22, 68.4],
        [0.42, 67.9],
        [0.48, 67.5],
        [0.50, 66.2],
        [0.50, 56.8],
    ])
    ax.plot(t_right[:, 0], t_right[:, 1], **line_kw)


def build_figure():
    rng = np.random.default_rng(20250871)
    colors = _resolve_colors()

    # Exact aspect ratio matching 317x359 (AR = 0.883)
    fig = plt.figure(figsize=(4.415, 5.0), facecolor="#FFFFFF")

    # Invisible diagonal anchors to lock exact canvas AR under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.5, color="#FFFFFF")

    # Two side-by-side facet panels with narrow center gap
    left_margin = 0.228
    panel_w = 0.296
    panel_gap = 0.022
    panel_bottom = 0.175
    panel_h = 0.446
    strip_h = 0.044

    panel_specs = [
        ("基准工况", left_margin, _sample_control_data(rng), True),
        ("扰动工况", left_margin + panel_w + panel_gap, _sample_treated_data(rng), False),
    ]

    for title, x0, (px, py, pc), is_left in panel_specs:
        ax = fig.add_axes([x0, panel_bottom, panel_w, panel_h], facecolor="#FFFFFF")

        # Draw scatter points per category for crisp layering & recolor compatibility
        pt_colors = [colors[int(i)] for i in pc]
        ax.scatter(
            px,
            py,
            s=3.7,
            c=pt_colors,
            marker="o",
            linewidths=0.0,
            alpha=0.93,
            zorder=3,
            rasterized=False,
        )

        _draw_skeleton(ax)

        ax.set_xlim(-0.79, 0.79)
        ax.set_ylim(-10.0, 126.5)

        ax.set_xticks([-0.4, 0.0, 0.4])
        ax.set_xticklabels(["\u22120.4", "0.0", "0.4"], fontsize=8.8, color="#1A1A1A")
        ax.tick_params(axis="x", which="major", length=3.0, width=0.65, color="#333333", pad=2.5)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_linewidth(0.7)
        ax.spines["bottom"].set_color("#333333")

        if is_left:
            ax.set_yticks([0, 40, 80, 120])
            ax.set_yticklabels(["0", "40", "80", "120"], fontsize=8.8, color="#1A1A1A")
            ax.tick_params(axis="y", which="major", length=3.0, width=0.65, color="#333333", pad=2.5)
            ax.spines["left"].set_linewidth(0.7)
            ax.spines["left"].set_color("#333333")
            ax.set_ylabel("成分 2", fontsize=9.8, color="#111111", labelpad=4.0)
        else:
            ax.set_yticks([])
            ax.spines["left"].set_visible(False)

        # Grey facet header strip directly above panel (ggplot2 / Monocle style)
        strip_rect = Rectangle(
            (x0, panel_bottom + panel_h + 0.001),
            panel_w,
            strip_h,
            transform=fig.transFigure,
            facecolor="#D0D0D0",
            edgecolor="none",
            zorder=4,
        )
        fig.patches.append(strip_rect)
        fig.text(
            x0 + panel_w / 2.0,
            panel_bottom + panel_h + 0.001 + strip_h / 2.0,
            title,
            ha="center",
            va="center",
            fontsize=10.2,
            color="#111111",
            zorder=5,
        )

    # Shared X axis label centered under both panels
    center_x = left_margin + panel_w + panel_gap / 2.0
    fig.text(center_x, 0.116, "成分 1", ha="center", va="center", fontsize=9.8, color="#111111")

    # Panel label "G" aligned with top banner height on the left
    fig.text(
        0.145,
        panel_bottom + panel_h + strip_h * 0.62,
        "G",
        ha="center",
        va="center",
        fontsize=13.5,
        fontweight="bold",
        color="#000000",
    )

    # Top centered 2-column x 4-row boxed legend spanning slightly wider than panels
    handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=colors[i],
            markeredgecolor="none",
            markersize=4.7,
            label=LABELS[i],
        )
        for i in range(len(LABELS))
    ]
    leg = fig.legend(
        handles=handles,
        ncol=2,
        loc="center",
        bbox_to_anchor=(center_x, 0.790),
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#333333",
        fancybox=False,
        fontsize=8.6,
        handlelength=0.9,
        handletextpad=0.35,
        columnspacing=1.8,
        labelspacing=0.38,
        borderpad=0.55,
    )
    leg.get_frame().set_linewidth(0.65)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
