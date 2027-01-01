import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    """Return (non_diag_color, diag_color, line_color) with theme-recolor support."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return cmap(0.25), cmap(0.75), "#2E2E2E"

    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 2:
            return pal[0], pal[1], "#2E2E2E"
        return pal[0], "#3C3C3C", "#2E2E2E"

    # Default reference palette matched 1:1 to d08952.png
    # Non-diagonal coral/salmon (#E59575 / #DD967B family) & diagonal sky cyan (#69C1DB)
    return "#EC9B7A", "#68C2E0", "#444444"


def _make_stats(spec):
    """Build matplotlib bxp stats dict list from compact tuples.

    Each entry: (whislo, q1, med, q3, whishi, fliers)
    """
    stats = []
    for whislo, q1, med, q3, whishi, fliers in spec:
        stats.append(
            {
                "whislo": float(whislo),
                "q1": float(q1),
                "med": float(med),
                "q3": float(q3),
                "whishi": float(whishi),
                "fliers": [float(v) for v in fliers],
            }
        )
    return stats


def _build_panels_data():
    """Exact panel-by-panel boxplot summary statistics reconstructed 1:1 from reference."""
    labels = ["C1", "C2", "C3", "C5", "C6", "C7"]

    panels = [
        {
            "title": "簇群 1\n序列",
            "diag_idx": 0,
            "yticks": [1, 2, 3, 4, 5, 6, 7, 8],
            "ylim": (0.82, 8.72),
            "stats": _make_stats(
                [
                    (1.28, 1.98, 2.32, 2.80, 3.56, [4.08]),
                    (2.80, 3.84, 4.40, 5.02, 6.62, [1.88]),
                    (3.84, 4.35, 4.60, 4.90, 5.62, []),
                    (4.56, 5.38, 5.72, 5.92, 6.46, [3.86, 3.94, 4.02, 4.10, 4.44, 4.50]),
                    (5.46, 6.66, 7.00, 7.64, 8.34, []),
                    (3.08, 4.04, 4.42, 4.74, 5.62, []),
                ]
            ),
        },
        {
            "title": "簇群 2\n序列",
            "diag_idx": 1,
            "yticks": [1, 2, 3, 4, 5, 6, 7, 8],
            "ylim": (0.05, 8.22),
            "stats": _make_stats(
                [
                    (2.94, 3.80, 4.18, 4.64, 5.48, []),
                    (0.42, 1.44, 2.02, 2.62, 4.06, []),
                    (2.82, 3.92, 4.34, 4.72, 5.16, []),
                    (4.74, 5.86, 6.44, 6.94, 7.70, []),
                    (2.68, 4.14, 4.72, 5.34, 7.00, [7.32]),
                    (2.30, 3.20, 3.55, 3.86, 4.64, []),
                ]
            ),
        },
        {
            "title": "簇群 3\n序列",
            "diag_idx": 2,
            "yticks": [1, 2, 3, 4, 5, 6, 7, 8],
            "ylim": (0.78, 8.24),
            "stats": _make_stats(
                [
                    (3.48, 4.40, 4.82, 5.28, 6.32, [2.66, 2.74]),
                    (2.18, 4.10, 5.06, 5.92, 7.42, []),
                    (
                        1.18,
                        1.80,
                        2.05,
                        2.36,
                        3.14,
                        [3.28, 3.44, 3.60, 3.74, 3.92, 4.08, 4.22, 4.36, 4.46, 5.08, 5.24],
                    ),
                    (4.98, 5.62, 5.96, 6.32, 7.28, []),
                    (4.14, 5.42, 5.96, 6.62, 7.82, [3.36]),
                    (2.22, 2.82, 3.22, 3.60, 4.22, [4.72]),
                ]
            ),
        },
        {
            "title": "簇群 5\n序列",
            "diag_idx": 3,
            "yticks": [1, 2, 3, 4, 5, 6, 7, 8],
            "ylim": (0.90, 8.26),
            "stats": _make_stats(
                [
                    (4.55, 5.00, 5.24, 5.46, 5.84, [4.20]),
                    (4.42, 5.72, 6.22, 6.82, 7.48, []),
                    (3.48, 4.40, 4.60, 4.84, 5.48, []),
                    (1.32, 1.80, 2.30, 2.84, 3.70, []),
                    (3.94, 5.40, 6.14, 6.62, 7.78, []),
                    (4.48, 5.38, 5.70, 6.06, 6.62, []),
                ]
            ),
        },
        {
            "title": "簇群 6\n序列",
            "diag_idx": 4,
            "yticks": [1, 2, 3, 4, 5, 6],
            "ylim": (0.24, 6.72),
            "stats": _make_stats(
                [
                    (4.04, 4.50, 4.68, 4.78, 5.12, [5.32, 5.38]),
                    (2.18, 2.82, 3.52, 3.72, 4.48, []),
                    (4.36, 4.90, 5.12, 5.32, 5.42, [3.38, 3.72]),
                    (4.10, 4.98, 5.42, 5.95, 6.45, []),
                    (0.55, 1.02, 1.55, 1.90, 2.70, []),
                    (1.86, 2.42, 2.68, 3.02, 3.42, []),
                ]
            ),
        },
        {
            "title": "簇群 7\n序列",
            "diag_idx": 5,
            "yticks": [1, 2, 3, 4, 5, 6, 7],
            "ylim": (0.86, 7.26),
            "stats": _make_stats(
                [
                    (3.84, 4.04, 4.22, 4.32, 4.56, []),
                    (2.92, 3.18, 3.68, 4.12, 5.18, []),
                    (3.04, 3.34, 3.48, 3.64, 3.92, []),
                    (6.48, 6.55, 6.68, 6.76, 6.92, []),
                    (2.36, 2.55, 3.38, 3.55, 4.42, []),
                    (1.18, 1.68, 1.92, 2.12, 2.32, []),
                ]
            ),
        },
    ]
    return labels, panels


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_other, c_diag, c_line = _resolve_colors()
    labels, panels = _build_panels_data()

    # Exact aspect ratio matching 1950 x 560 (AR = 3.482)
    fig, axes = plt.subplots(1, 6, figsize=(13.6, 3.905), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.068, right=0.972, top=0.705, bottom=0.19, wspace=0.24)

    for idx, (ax, pdata) in enumerate(zip(axes, panels)):
        ax.set_facecolor("#FFFFFF")
        positions = np.arange(1, len(labels) + 1)

        bxp = ax.bxp(
            pdata["stats"],
            positions=positions,
            widths=0.72,
            patch_artist=True,
            showmeans=False,
            showfliers=True,
            boxprops=dict(linewidth=0.9, edgecolor=c_line),
            whiskerprops=dict(linewidth=0.9, color=c_line, linestyle="-"),
            capprops=dict(linewidth=0.9, color=c_line),
            medianprops=dict(linewidth=0.95, color=c_line),
            flierprops=dict(
                marker="o",
                markersize=3.8,
                markerfacecolor="none",
                markeredgecolor=c_line,
                markeredgewidth=0.85,
            ),
        )

        for b_i, patch in enumerate(bxp["boxes"]):
            patch.set_facecolor(c_diag if b_i == pdata["diag_idx"] else c_other)
            patch.set_edgecolor(c_line)
            patch.set_linewidth(0.9)

        ax.set_xlim(0.38, 6.62)
        ax.set_ylim(*pdata["ylim"])
        ax.set_xticks(positions)
        ax.set_xticklabels(labels, fontsize=10.5, color="#111111")
        ax.set_yticks(pdata["yticks"])
        ax.set_yticklabels([str(t) for t in pdata["yticks"]], fontsize=10.5, color="#111111")

        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=2.8,
            width=0.8,
            pad=2.5,
            colors="#111111",
            top=False,
            right=False,
        )

        for spine in ("top", "right", "left", "bottom"):
            ax.spines[spine].set_visible(True)
            ax.spines[spine].set_color("#333333")
            ax.spines[spine].set_linewidth(0.85)

        ax.set_title(
            pdata["title"],
            fontsize=14.8,
            fontweight="normal",
            color="#111111",
            linespacing=1.02,
            pad=5.5,
        )
        ax.set_xlabel("结构类型", fontsize=14.0, color="#111111", labelpad=5)
        if idx == 0:
            ax.set_ylabel("界面评分", fontsize=14.8, color="#111111", labelpad=7)

    # Panel label D at top-left matching reference
    fig.text(
        0.043,
        0.845,
        "D",
        fontsize=29,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="center",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.23, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
