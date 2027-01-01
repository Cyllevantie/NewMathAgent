import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_theme = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_theme:
        pal = get_palette("auto")
        if len(pal) >= 4:
            # Assign high-contrast theme colors against original bright red & yellow
            c_fast, c_slow = pal[1], pal[3]
        elif len(pal) >= 2:
            c_fast, c_slow = pal[1], pal[0]
        else:
            c_fast, c_slow = pal[0], "#57534E"
        c_line = pal[2] if len(pal) >= 3 else "#6B7280"
        c_dot = pal[2] if len(pal) >= 3 else "#6B7280"
        c_ref = pal[0]
        return c_fast, c_slow, c_line, c_dot, c_ref
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_fast = cmap(0.22)
        c_slow = cmap(0.78)
        c_line = cmap(0.50)
        c_dot = cmap(0.45)
        c_ref = cmap(0.65)
        return c_fast, c_slow, c_line, c_dot, c_ref
    # Faithful original reference colors (vibrant Neuron red & lemon yellow)
    return "#ED1C24", "#F7E90B", "#9A9A9A", "#9E9E9E", "#807F7D"


def _draw_sig_bracket(ax, x0, x1, y_base, h_side, h_mid, label, color="#1E1D1B", lw=1.9):
    xm = 0.5 * (x0 + x1)
    y_top = y_base + h_side
    # Inverted U bracket with central upward stem (Neuron style)
    ax.plot(
        [x0, x0, x1, x1],
        [y_base, y_top, y_top, y_base],
        color=color,
        lw=lw,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        clip_on=False,
        zorder=8,
    )
    ax.plot(
        [xm, xm],
        [y_top, y_top + h_mid],
        color=color,
        lw=lw,
        solid_capstyle="butt",
        clip_on=False,
        zorder=8,
    )
    ax.text(
        xm,
        y_top + h_mid + h_side * 0.08,
        label,
        ha="center",
        va="bottom",
        fontsize=22,
        fontweight="bold",
        color=color,
        clip_on=False,
        zorder=9,
    )


def build_figure():
    c_fast, c_slow, c_line, c_dot, c_ref = _resolve_colors()
    c_ink = "#1E1D1B"

    # Left panel: 前序命中率 (%)  (n=19 paired observations matched to reference)
    left_fast = np.array([
        96.6, 89.0, 86.2, 85.1, 83.8, 83.3, 82.5, 80.7, 79.4,
        78.1, 75.8, 73.9, 72.7, 72.3, 71.7, 70.2, 67.6, 66.8, 60.5,
    ], dtype=float)
    left_slow = np.array([
        60.5, 55.6, 62.2, 64.4, 58.5, 62.0, 58.9, 62.6, 69.2,
        77.6, 64.5, 72.2, 70.4, 51.2, 72.3, 77.2, 82.6, 72.4, 77.8,
    ], dtype=float)

    # Right panel: 胜留负换更新 (%)  (n=19 paired observations matched to reference)
    right_fast = np.array([
        22.7, 19.1, 15.8, 11.7, 10.9, 9.6, 8.7, 8.1, 7.6,
        7.5, 7.0, 6.7, 6.3, 6.1, 5.8, 4.9, 3.8, 3.2, 0.3,
    ], dtype=float)
    right_slow = np.array([
        5.9, 5.8, 4.9, 3.8, 2.8, 3.2, 2.5, 2.3, 7.5,
        3.4, 4.1, 2.1, 2.9, 7.8, 2.4, 6.6, 10.6, 3.0, 9.2,
    ], dtype=float)

    fig = plt.figure(figsize=(7.29, 6.00), facecolor="#FFFFFF")

    # Precise manual axes placement matching reference proportions (1137x936)
    ax1 = fig.add_axes([0.160, 0.125, 0.322, 0.688])
    ax2 = fig.add_axes([0.628, 0.125, 0.322, 0.688])

    panels = [
        {
            "ax": ax1,
            "fast": left_fast,
            "slow": left_slow,
            "ylabel": "前序命中率 (%)",
            "ylim": (50.0, 100.0),
            "yticks": [50, 60, 70, 80, 90, 100],
            "xlim": (-0.43, 1.44),
            "ref_y": 74.2,
            "bracket": (101.6, 0.85, 0.85),
        },
        {
            "ax": ax2,
            "fast": right_fast,
            "slow": right_slow,
            "ylabel": "胜留负换更新 (%)",
            "ylim": (0.0, 23.0),
            "yticks": [0, 5, 10, 15, 20],
            "xlim": (-0.43, 1.44),
            "ref_y": None,
            "bracket": (23.736, 0.391, 0.391),
        },
    ]

    bar_w = 0.56
    x_pos = np.array([0.0, 1.0])

    for p in panels:
        ax = p["ax"]
        f_vals = p["fast"]
        s_vals = p["slow"]
        means = [float(np.mean(f_vals)), float(np.mean(s_vals))]
        sems = [
            float(np.std(f_vals, ddof=1) / np.sqrt(len(f_vals))),
            float(np.std(s_vals, ddof=1) / np.sqrt(len(s_vals))),
        ]

        ax.set_facecolor("#FFFFFF")

        # Bars
        ax.bar(
            x_pos,
            means,
            width=bar_w,
            color=[c_fast, c_slow],
            edgecolor=c_ink,
            linewidth=1.8,
            zorder=2,
        )

        # Optional horizontal dashed reference line
        if p["ref_y"] is not None:
            ax.plot(
                [p["xlim"][0], p["xlim"][1] + 0.14],
                [p["ref_y"], p["ref_y"]],
                color=c_ref,
                linestyle=(0, (2.2, 1.4)),
                linewidth=1.75,
                clip_on=False,
                zorder=3,
            )

        # Paired connecting lines
        for fv, sv in zip(f_vals, s_vals):
            ax.plot(
                x_pos,
                [fv, sv],
                color=c_line,
                alpha=0.45,
                linewidth=1.35,
                zorder=4,
            )

        # Individual data markers
        ax.scatter(
            np.zeros_like(f_vals),
            f_vals,
            s=36,
            facecolor=c_dot,
            edgecolor="#6E6E6E",
            linewidth=0.6,
            alpha=0.42,
            zorder=5,
        )
        ax.scatter(
            np.ones_like(s_vals),
            s_vals,
            s=36,
            facecolor=c_dot,
            edgecolor="#6E6E6E",
            linewidth=0.6,
            alpha=0.42,
            zorder=5,
        )

        # SEM error bars (no caps, crisp black stem)
        for xp, mu, se in zip(x_pos, means, sems):
            ax.plot(
                [xp, xp],
                [mu - se, mu + se],
                color=c_ink,
                linewidth=2.0,
                solid_capstyle="butt",
                zorder=6,
            )

        # Significance bracket with central tick
        yb, hs, hm = p["bracket"]
        _draw_sig_bracket(ax, 0.0, 1.0, yb, hs, hm, "**", color=c_ink, lw=1.9)

        # Axes styling
        ax.set_xlim(*p["xlim"])
        ax.set_ylim(*p["ylim"])
        ax.set_xticks(x_pos)
        ax.set_xticklabels(["快速", "慢速"], fontsize=16.5, fontweight="bold", color=c_ink)
        ax.set_yticks(p["yticks"])
        ax.set_yticklabels([str(t) for t in p["yticks"]], fontsize=15.0, fontweight="bold", color=c_ink)
        ax.set_ylabel(p["ylabel"], fontsize=17.5, fontweight="bold", color=c_ink, labelpad=8)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(c_ink)
        ax.spines["bottom"].set_color(c_ink)
        ax.spines["left"].set_linewidth(2.2)
        ax.spines["bottom"].set_linewidth(2.2)
        ax.spines["left"].set_bounds(p["ylim"][0], p["ylim"][1])
        ax.spines["bottom"].set_bounds(p["xlim"][0], p["xlim"][1])

        ax.tick_params(
            axis="both",
            which="major",
            direction="out",
            length=4.5,
            width=1.8,
            color=c_ink,
            pad=6,
        )

    # Panel identifier matching reference top-left placement
    fig.text(0.036, 0.908, "I", fontsize=23, fontweight="bold", color=c_ink, ha="left", va="center")

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00300.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
