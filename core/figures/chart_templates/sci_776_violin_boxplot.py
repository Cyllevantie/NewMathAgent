# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.stats import gaussian_kde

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


def _hex_to_rgb(h: str) -> np.ndarray:
    h = h.lstrip("#")
    return np.array([int(h[i : i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _rgb_to_hex(rgb: np.ndarray) -> str:
    rgb = np.clip(rgb, 0.0, 1.0)
    return "#{:02X}{:02X}{:02X}".format(int(round(rgb[0] * 255)), int(round(rgb[1] * 255)), int(round(rgb[2] * 255)))


def _mix(c1: str, c2: str, t: float) -> str:
    """Linearly interpolate color c1 toward c2 by fraction t in [0, 1]."""
    return _rgb_to_hex((1.0 - t) * _hex_to_rgb(c1) + t * _hex_to_rgb(c2))


def _resolve_colors():
    """Return palette dict for both panels; respects NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP."""
    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = get_palette("auto")
        c_left = pal[0]
        c_right = pal[1] if len(pal) > 1 else pal[0]
        return {
            "left_violin": _mix(c_left, "#FFFFFF", 0.42),
            "left_boxes": [
                _mix(c_left, "#FFFFFF", 0.58),
                _mix(c_left, "#FFFFFF", 0.12),
                _mix(c_left, "#000000", 0.32),
            ],
            "right_violin": _mix(c_right, "#FFFFFF", 0.42),
            "right_boxes": [
                _mix(c_right, "#FFFFFF", 0.58),
                _mix(c_right, "#FFFFFF", 0.12),
                _mix(c_right, "#000000", 0.32),
            ],
            "edge": "#2B2B2B",
            "median_line": "#1A1A1A",
            "ref_line": _mix(c_left, "#555555", 0.45),
        }

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_left = _rgb_to_hex(np.array(cmap(0.28)[:3]))
        c_right = _rgb_to_hex(np.array(cmap(0.76)[:3]))
        return {
            "left_violin": _mix(c_left, "#FFFFFF", 0.38),
            "left_boxes": [
                _mix(c_left, "#FFFFFF", 0.56),
                c_left,
                _mix(c_left, "#000000", 0.32),
            ],
            "right_violin": _mix(c_right, "#FFFFFF", 0.38),
            "right_boxes": [
                _mix(c_right, "#FFFFFF", 0.56),
                c_right,
                _mix(c_right, "#000000", 0.32),
            ],
            "edge": "#2B2B2B",
            "median_line": "#1A1A1A",
            "ref_line": "#7D7A7F",
        }

    # Exact reference colors (soft lavender/purple left, neutral greys right)
    return {
        "left_violin": "#E5CAF3",
        "left_boxes": ["#F0DCF8", "#BD74DB", "#892FB5"],
        "right_violin": "#CBCACC",
        "right_boxes": ["#CBCACC", "#969497", "#5F5A61"],
        "edge": "#333333",
        "median_line": "#1A1A1A",
        "ref_line": "#7D7A7F",
    }


def _sample_distribution(rng: np.random.Generator, spec: dict, size: int = 12000) -> np.ndarray:
    """Generate realistic multi-modal long-tailed signal distribution matching reference summary stats."""
    comps = spec["comps"]
    weights = np.array([c[0] for c in comps], dtype=float)
    weights /= weights.sum()
    counts = rng.multinomial(size, weights)
    parts = [rng.normal(loc=mu, scale=sd, size=cnt) for (_, mu, sd), cnt in zip(comps, counts)]
    arr = np.concatenate(parts)
    arr = np.clip(arr, spec["lo"], spec["hi"])
    return arr


def _draw_violin_box(
    ax: plt.Axes,
    x: float,
    samples: np.ndarray,
    violin_color: str,
    box_color: str,
    edge_color: str,
    n_label: str,
    max_half_width: float = 0.42,
    box_width: float = 0.22,
) -> float:
    """Draw one custom KDE violin + thick-median boxplot + vertical n label. Returns sample median."""
    lo, hi = float(np.min(samples)), float(np.max(samples))
    grid = np.linspace(lo, hi, 320)
    kde = gaussian_kde(samples, bw_method=0.145)
    density = kde(grid)
    density_scaled = density / density.max() * max_half_width

    # Violin polygon (zorder=2 hides dashed reference line behind violin, matching reference)
    ax.fill_betweenx(
        grid,
        x - density_scaled,
        x + density_scaled,
        color=violin_color,
        edgecolor="none",
        linewidth=0.0,
        zorder=2,
    )

    q1, med, q3 = np.percentile(samples, [25, 50, 75])
    iqr = q3 - q1
    w_lo = float(np.min(samples[samples >= q1 - 1.5 * iqr]))
    w_hi = float(np.max(samples[samples <= q3 + 1.5 * iqr]))

    # Whisker line
    ax.plot([x, x], [w_lo, w_hi], color=edge_color, linewidth=1.35, solid_capstyle="butt", zorder=3)

    # Box rectangle
    box_rect = Rectangle(
        (x - box_width / 2.0, q1),
        box_width,
        q3 - q1,
        facecolor=box_color,
        edgecolor=edge_color,
        linewidth=1.35,
        zorder=4,
    )
    ax.add_patch(box_rect)

    # Thick median bar matching Nature boxplot style
    med_h = 0.36
    med_rect = Rectangle(
        (x - box_width / 2.0, med - med_h / 2.0),
        box_width,
        med_h,
        facecolor=edge_color,
        edgecolor=edge_color,
        linewidth=0.4,
        zorder=5,
    )
    ax.add_patch(med_rect)

    # Vertical sample count label next to lower whisker
    ax.text(
        x - 0.13,
        11.35,
        n_label,
        rotation=90,
        ha="right",
        va="bottom",
        fontsize=9.4,
        color="#111111",
        zorder=6,
    )
    return float(med)


def _draw_sig_bracket(ax: plt.Axes, x1: float, x2: float, y: float, text: str, is_text: bool = False):
    """Draw sleek horizontal significance bar without vertical ticks."""
    ax.plot([x1, x2], [y, y], color="#111111", linewidth=1.5, solid_capstyle="round", zorder=6)
    ax.text(
        0.5 * (x1 + x2),
        y + (0.26 if is_text else 0.04),
        text,
        ha="center",
        va="bottom",
        fontsize=9.0 if is_text else 11.2,
        fontweight="normal" if is_text else "bold",
        color="#111111",
        zorder=6,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    rng = np.random.default_rng(20260776)

    # Synthetic multi-modal distributions matched to reference medians/IQRs/whiskers/tails
    panels = [
        {
            "title": "基准组",
            "violin_color": colors["left_violin"],
            "box_colors": colors["left_boxes"],
            "groups": [
                {
                    "x": 2.0,
                    "n": "$n$ = 57,499",
                    "lo": 12.0,
                    "hi": 27.3,
                    "comps": [
                        (0.47, 17.55, 1.25),
                        (0.24, 19.45, 1.45),
                        (0.14, 15.30, 1.25),
                        (0.075, 22.05, 1.25),
                        (0.038, 24.30, 0.65),
                        (0.024, 13.75, 0.70),
                        (0.013, 27.05, 0.28),
                    ],
                },
                {
                    "x": 3.0,
                    "n": "$n$ = 57,900",
                    "lo": 12.7,
                    "hi": 29.0,
                    "comps": [
                        (0.44, 19.35, 1.45),
                        (0.24, 21.25, 1.60),
                        (0.15, 17.30, 1.40),
                        (0.088, 23.70, 1.35),
                        (0.042, 26.60, 0.75),
                        (0.027, 15.10, 0.95),
                        (0.013, 27.95, 0.45),
                    ],
                },
                {
                    "x": 4.0,
                    "n": "$n$ = 55,162",
                    "lo": 13.2,
                    "hi": 28.8,
                    "comps": [
                        (0.45, 19.30, 1.40),
                        (0.24, 21.20, 1.55),
                        (0.15, 17.35, 1.35),
                        (0.085, 23.60, 1.30),
                        (0.040, 26.45, 0.75),
                        (0.024, 15.20, 0.90),
                        (0.011, 27.75, 0.45),
                    ],
                },
            ],
            "brackets": [
                (2.00, 2.77, 29.25, "****", False),
                (3.23, 4.00, 29.25, "***", False),
            ],
        },
        {
            "title": "调控组",
            "violin_color": colors["right_violin"],
            "box_colors": colors["right_boxes"],
            "groups": [
                {
                    "x": 2.0,
                    "n": "$n$ = 57,205",
                    "lo": 12.0,
                    "hi": 27.4,
                    "comps": [
                        (0.48, 17.40, 1.25),
                        (0.23, 19.15, 1.45),
                        (0.14, 15.20, 1.25),
                        (0.072, 21.75, 1.25),
                        (0.033, 24.00, 0.65),
                        (0.030, 13.65, 0.70),
                        (0.015, 27.10, 0.30),
                    ],
                },
                {
                    "x": 3.0,
                    "n": "$n$ = 57,595",
                    "lo": 12.0,
                    "hi": 27.8,
                    "comps": [
                        (0.47, 17.65, 1.30),
                        (0.24, 19.55, 1.50),
                        (0.13, 15.35, 1.30),
                        (0.075, 22.10, 1.30),
                        (0.040, 24.65, 0.70),
                        (0.029, 13.75, 0.70),
                        (0.016, 27.45, 0.34),
                    ],
                },
                {
                    "x": 4.0,
                    "n": "$n$ = 57,015",
                    "lo": 12.0,
                    "hi": 27.7,
                    "comps": [
                        (0.47, 17.65, 1.30),
                        (0.24, 19.55, 1.50),
                        (0.13, 15.35, 1.30),
                        (0.075, 22.05, 1.30),
                        (0.040, 24.60, 0.70),
                        (0.029, 13.80, 0.70),
                        (0.016, 27.35, 0.34),
                    ],
                },
            ],
            "brackets": [
                (2.00, 2.77, 29.25, "****", False),
                (3.23, 4.00, 29.25, "无显著", True),
            ],
        },
    ]

    # Match reference aspect ratio 592 x 692 = 0.8555
    fig, axes = plt.subplots(1, 2, figsize=(4.80, 5.61), sharey=True, facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.205, right=0.935, top=0.875, bottom=0.165, wspace=0.075)

    for idx, (ax, pdata) in enumerate(zip(axes, panels)):
        ax.set_facecolor("#FFFFFF")

        # Dashed baseline behind violins
        ax.axhline(
            18.0,
            color=colors["ref_line"],
            linestyle=(0, (2.4, 4.4)),
            linewidth=1.35,
            zorder=1,
        )

        xs = []
        medians = []
        for grp, bcol in zip(pdata["groups"], pdata["box_colors"]):
            samples = _sample_distribution(rng, grp)
            med = _draw_violin_box(
                ax,
                x=grp["x"],
                samples=samples,
                violin_color=pdata["violin_color"],
                box_color=bcol,
                edge_color=colors["edge"],
                n_label=grp["n"],
            )
            xs.append(grp["x"])
            medians.append(med)

        # Solid line connecting medians across time points
        ax.plot(xs, medians, color=colors["median_line"], linewidth=1.65, solid_capstyle="round", zorder=5.5)

        # Significance bars
        for x1, x2, y_bar, label, is_text in pdata["brackets"]:
            _draw_sig_bracket(ax, x1, x2, y_bar, label, is_text=is_text)

        # Axes limits, ticks, labels, and spines
        ax.set_xlim(1.40, 4.60)
        ax.set_ylim(11.0, 30.9)
        ax.set_xticks([2, 3, 4])
        ax.set_xticklabels(["2", "3", "4"], fontsize=11.0, color="#111111")
        ax.set_yticks([15, 20, 25, 30])
        ax.set_yticklabels(["15", "20", "25", "30"], fontsize=11.0, color="#111111")

        ax.tick_params(axis="x", direction="out", length=4.5, width=0.9, pad=5, colors="#222222")
        if idx == 0:
            ax.tick_params(axis="y", direction="out", length=4.5, width=0.9, pad=5, colors="#222222")
            ax.set_ylabel(r"$\log_2$[信号强度响应值]", fontsize=11.5, color="#111111", labelpad=8)
        else:
            ax.tick_params(axis="y", length=0, width=0, labelleft=False)

        ax.set_title(pdata["title"], fontsize=11.5, color="#111111", pad=7)

        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#222222")
            spine.set_linewidth(0.9)

    # Shared x-axis label centered beneath both panels
    fig.text(0.57, 0.068, "采样时间 (min)", ha="center", va="center", fontsize=11.5, color="#111111")

    # Top-left panel tag matching reference
    fig.text(0.065, 0.916, "j", ha="left", va="center", fontsize=19, fontweight="bold", color="#000000")

    # Subtle invisible corner anchors to lock exact figure aspect ratio under bbox_inches="tight"
    fig.text(0.004, 0.004, ".", color="#FFFFFF", fontsize=1)
    fig.text(0.996, 0.996, ".", color="#FFFFFF", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
