import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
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


def resolve_colors():
    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = get_palette("auto")
        c_primary = pal[0]
        c_secondary = pal[1] if len(pal) > 1 else pal[0]
        c_line = pal[2] if len(pal) > 2 else pal[0]
        c_edge = "#2E2E2E"
        c_ref = c_primary
        line_alpha = 0.85
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_primary = cmap(0.22)
        c_secondary = cmap(0.78)
        c_line = cmap(0.48)
        c_edge = "#2E2E2E"
        c_ref = cmap(0.65)
        line_alpha = 0.85
    else:
        # 1:1 matched to reference image swatches and sampled circle fills
        c_primary = "#8EA6B7"
        c_secondary = "#BBDEB5"
        c_line = "#96999B"
        c_edge = "#3E3E3E"
        c_ref = "#757779"
        line_alpha = 0.88

    return c_primary, c_secondary, c_line, c_edge, c_ref, line_alpha


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_primary, c_secondary, c_line, c_edge, c_ref, line_alpha = resolve_colors()

    # Left panel data: paired values across 2 conditions (log10 scale, ceiling = 1.0)
    left_a = np.array([
        0.0028, 0.0040, 0.0048, 0.0052, 0.0055,
        0.0059, 0.0063, 0.0066, 0.0070, 0.0074,
    ])
    left_b = np.ones_like(left_a)

    # Right panel data: 12 paired trajectories across 4 conditions (log10 scale, ceiling = 50.0)
    # Columns: [B过渡态, B扰动态, A改造型, C参考态]
    right_data = np.array([
        [1.000, 50.0, 50.0, 50.0],
        [0.420, 24.5, 50.0, 10.5],
        [0.120, 10.6, 50.0,  2.40],
        [0.098,  9.0, 50.0,  1.72],
        [0.052, 50.0, 50.0,  0.30],
        [0.044,  6.2, 50.0,  0.21],
        [0.039, 50.0, 50.0,  0.15],
        [0.035,  2.4, 50.0,  0.12],
        [0.029,  0.92, 50.0, 0.28],
        [0.024,  0.29, 10.8, 0.14],
        [0.021,  0.25, 50.0, 0.20],
        [0.013,  0.26, 10.6, 0.20],
    ])

    fig = plt.figure(figsize=(3.76, 4.05), facecolor="#FFFFFF")
    gs = fig.add_gridspec(
        1, 2,
        width_ratios=[1.0, 2.02],
        wspace=0.48,
        left=0.22,
        right=0.94,
        top=0.84,
        bottom=0.21,
    )

    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1])

    spine_color = "#2E2E2E"
    text_color = "#1A1A1A"

    # ---------------- Left panel ----------------
    x1 = np.array([0.0, 1.0])
    ax1.axhline(1.0, color=c_ref, linestyle=(0, (1.4, 1.4)), linewidth=0.75, zorder=1)

    for va, vb in zip(left_a, left_b):
        ax1.plot(x1, [va, vb], color=c_line, linewidth=0.85, alpha=line_alpha, zorder=2)

    ax1.scatter(
        np.zeros_like(left_a), left_a,
        s=34, facecolor=c_primary, edgecolor=c_edge, linewidth=0.68, zorder=4
    )
    ax1.scatter(
        np.ones_like(left_b), left_b,
        s=34, facecolor=c_primary, edgecolor=c_edge, linewidth=0.68, zorder=4
    )

    ax1.set_yscale("log")
    ax1.set_xlim(-0.50, 1.50)
    ax1.set_ylim(0.001, 1.85)
    ax1.set_yticks([0.001, 0.01, 0.1, 1.0])
    ax1.set_yticklabels(["0.001", "0.01", "0.1", "1"], fontsize=8.3, color=text_color)
    left_minor = [
        m * p for p in (0.001, 0.01, 0.1) for m in range(2, 10)
    ]
    ax1.yaxis.set_minor_locator(mticker.FixedLocator(left_minor))
    ax1.yaxis.set_minor_formatter(mticker.NullFormatter())

    ax1.set_xticks(x1)
    ax1.set_xticklabels(
        ["基准型\nA", "A 失活\n对照"],
        ha="center", va="top",
        fontsize=7.3, color=text_color, linespacing=1.22,
    )
    ax1.set_ylabel(r"半幅响应阈值 $T_{50}$ (a.u.)", fontsize=9.0, color=text_color, labelpad=4)

    # ---------------- Right panel ----------------
    x2 = np.array([0.0, 1.0, 2.0, 3.0])
    ax2.axhline(50.0, color=c_ref, linestyle=(0, (1.4, 1.4)), linewidth=0.75, zorder=1)

    for row in right_data:
        ax2.plot(x2, row, color=c_line, linewidth=0.85, alpha=line_alpha, zorder=2)

    for j in range(4):
        fill_c = c_secondary if j == 3 else c_primary
        ax2.scatter(
            np.full(right_data.shape[0], x2[j]), right_data[:, j],
            s=34, facecolor=fill_c, edgecolor=c_edge, linewidth=0.68, zorder=4
        )

    ax2.set_yscale("log")
    ax2.set_xlim(-0.50, 3.50)
    ax2.set_ylim(0.01, 88.0)
    ax2.set_yticks([0.01, 0.1, 1.0, 10.0, 50.0])
    ax2.set_yticklabels(["0.01", "0.1", "1", "10", "50"], fontsize=8.3, color=text_color)
    right_minor = (
        [m * p for p in (0.01, 0.1, 1.0) for m in range(2, 10)]
        + [20.0, 30.0, 40.0]
    )
    ax2.yaxis.set_minor_locator(mticker.FixedLocator(right_minor))
    ax2.yaxis.set_minor_formatter(mticker.NullFormatter())

    ax2.set_xticks(x2)
    ax2.set_xticklabels(
        ["B 型\n过渡态", "B 型\n扰动态", "A 型\n改造型", "C 型\n参考态"],
        ha="center", va="top",
        fontsize=7.3, color=text_color, linespacing=1.22,
    )

    # ---------------- Shared axis styling ----------------
    for ax in (ax1, ax2):
        ax.set_facecolor("#FFFFFF")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(spine_color)
        ax.spines["bottom"].set_color(spine_color)
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["bottom"].set_linewidth(0.95)
        ax.tick_params(
            axis="both", which="major", direction="out",
            length=3.4, width=0.9, color=spine_color, pad=3.0,
        )
        ax.tick_params(
            axis="y", which="minor", direction="out",
            length=2.0, width=0.75, color=spine_color,
        )

    # Panel label F
    fig.text(0.06, 0.895, "F", fontsize=13.5, fontweight="bold",
             color=text_color, ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
