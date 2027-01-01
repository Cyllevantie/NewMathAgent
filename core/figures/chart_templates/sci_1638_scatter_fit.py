import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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


# ---------------------------------------------------------------------------
# Color configuration (original sampled hexes + optional theme override)
# ---------------------------------------------------------------------------
KEYS_ORDER = [
    "baseline",
    "c01",
    "c02",
    "c03",
    "c04",
    "c05",
    "c06",
    "c07",
    "c08",
    "c09",
    "c10",
    "c11",
    "c12",
    "c13",
]

LABELS = {
    "baseline": "基线态",
    "c01": "工况 01",
    "c02": "工况 02",
    "c03": "工况 03",
    "c04": "工况 04",
    "c05": "工况 05",
    "c06": "工况 06",
    "c07": "工况 07",
    "c08": "工况 08",
    "c09": "工况 09",
    "c10": "工况 10",
    "c11": "工况 11",
    "c12": "工况 12",
    "c13": "工况 13",
}

DEFAULT_COLORS = {
    "baseline": "#262626",
    "c01": "#C5C751",
    "c02": "#EF48A1",
    "c03": "#684A90",
    "c04": "#418BBF",
    "c05": "#269B9B",
    "c06": "#6BC263",
    "c07": "#F69141",
    "c08": "#4CAD63",
    "c09": "#DB4948",
    "c10": "#3FC8D5",
    "c11": "#A17FB8",
    "c12": "#9C7067",
    "c13": "#DD8EBC",
}


def resolve_colors():
    use_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if use_pal:
        pal = list(get_palette("auto"))
        colors = {}
        for i, k in enumerate(KEYS_ORDER):
            colors[k] = pal[i % len(pal)]
        diag_color = pal[0]
        bound_color = pal[min(1, len(pal) - 1)]
        return colors, diag_color, bound_color, True
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        vals = np.linspace(0.08, 0.92, len(KEYS_ORDER))
        colors = {k: matplotlib.colors.to_hex(cmap(v)) for k, v in zip(KEYS_ORDER, vals)}
        diag_color = matplotlib.colors.to_hex(cmap(0.35))
        bound_color = matplotlib.colors.to_hex(cmap(0.75))
        return colors, diag_color, bound_color, True
    return dict(DEFAULT_COLORS), "#BEBEBE", "#555555", False


# ---------------------------------------------------------------------------
# Simulated/digitized benchmark datasets (domain-desensitized)
# Tuple format: (key, x_channel_B_fold, y_channel_A_fold, zorder)
# ---------------------------------------------------------------------------
PANEL_A_DATA = [
    ("baseline", 1.00, 1.00, 10),
    ("c01", 2.65, 0.78, 10),
    ("c10", 6.80, 2.55, 6),   # slightly behind purple/green/pink
    ("c06", 10.6, 2.00, 7),
    ("c02", 3.10, 1.95, 8),
    ("c03", 6.30, 1.72, 9),
    ("c04", 3.65, 5.45, 10),
    ("c12", 7.35, 12.6, 10),
    ("c13", 13.6, 21.8, 10),
    ("c05", 16.5, 0.65, 10),
    ("c07", 24.5, 5.20, 10),
    ("c08", 63.0, 42.0, 10),
    ("c09", 690.0, 21.5, 10),
    ("c11", 15000.0, 360.0, 11),
]
PANEL_A_LEGEND_KEYS = [
    "baseline", "c01", "c02", "c03", "c04", "c05", "c06",
    "c07", "c08", "c09", "c10", "c11", "c12", "c13",
]

PANEL_B_DATA = [
    ("c12", 0.130, 0.56, 11),
    ("baseline", 1.00, 1.00, 10),
    ("c04", 1.48, 1.68, 10),
    ("c13", 1.88, 3.30, 10),
    ("c02", 24.5, 15.6, 8),
    ("c05", 27.5, 14.0, 9),
    ("c03", 54.0, 31.0, 9),
    ("c06", 76.0, 28.5, 10),
    ("c09", 140.0, 136.0, 8),  # occluded at upper measurement limit
    ("c07", 140.0, 136.0, 10),
    ("c11", 140.0, 275.0, 11),
]
PANEL_B_LEGEND_KEYS = [
    "baseline", "c02", "c03", "c04", "c05", "c06",
    "c07", "c09", "c11", "c12", "c13",
]


def style_axes(ax, xticks, yticks, xlim, ylim):
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(xlim)
    ax.set_ylim(ylim)
    ax.set_xticks(xticks)
    ax.set_yticks(yticks)
    ax.minorticks_off()
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=3.6,
        width=0.9,
        color="#1A1A1A",
        labelsize=12.5,
        pad=4.5,
    )
    ax.set_facecolor("#FFFFFF")


def build_legend(fig, keys, colors, x_anchor, y_center, marker_size=8.2, label_fs=11.0, spacing=0.36):
    handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=colors[k],
            markeredgecolor="#1E1E1E",
            markeredgewidth=1.05,
            markersize=marker_size,
            label=LABELS[k],
        )
        for k in keys
    ]
    leg = fig.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(x_anchor, y_center),
        bbox_transform=fig.transFigure,
        frameon=False,
        fontsize=label_fs,
        handletextpad=0.32,
        handlelength=1.1,
        labelspacing=spacing,
        borderaxespad=0.0,
        borderpad=0.0,
    )
    for text in leg.get_texts():
        text.set_color("#1A1A1A")
    return leg


def make_figure(out_png: Path):
    colors, diag_color, bound_color, is_themed = resolve_colors()

    fig = plt.figure(figsize=(10.27, 4.59), facecolor="#FFFFFF")

    # Axes geometry tuned to reference (1232x551)
    ax_a = fig.add_axes([0.145, 0.258, 0.246, 0.456])
    ax_b = fig.add_axes([0.578, 0.260, 0.258, 0.456])

    # ---------------- Panel A ----------------
    xlim_a = (0.50, 2.15e4)
    ylim_a = (0.50, 1.85e4)
    x_cap_a = 1.50e4
    style_axes(
        ax_a,
        xticks=[1e0, 1e1, 1e2, 1e3, 1e4],
        yticks=[1e0, 1e1, 1e2, 1e3, 1e4],
        xlim=xlim_a,
        ylim=ylim_a,
    )

    # Diagonal y = x reference line & upper-bound vertical dashed line
    ax_a.plot(
        [0.50, x_cap_a],
        [0.50, x_cap_a],
        color=diag_color,
        linewidth=2.0,
        linestyle=(0, (4.2, 2.6)),
        zorder=1,
    )
    ax_a.plot(
        [x_cap_a, x_cap_a],
        [ylim_a[0], x_cap_a],
        color=bound_color,
        linewidth=1.15,
        linestyle=(0, (4.0, 2.8)),
        zorder=2,
    )

    for key, xv, yv, z in PANEL_A_DATA:
        edge_c = "#2B2B2B" if (key == "baseline" and not is_themed) else "#1E1E1E"
        ax_a.scatter(
            [xv],
            [yv],
            s=118,
            facecolor=colors[key],
            edgecolor=edge_c,
            linewidth=1.2,
            zorder=z,
            clip_on=False,
        )

    ax_a.set_ylabel(
        "通道 A 响应倍率\n（相对于基线态）",
        fontsize=12.5,
        color="#1A1A1A",
        labelpad=10,
        linespacing=1.25,
    )
    fig.text(
        0.145 + 0.246 / 2.0,
        0.788,
        "亚群 A\n（基准模式 I）",
        ha="center",
        va="center",
        fontsize=13.0,
        color="#1A1A1A",
        linespacing=1.22,
    )

    # ---------------- Panel B ----------------
    xlim_b = (0.125, 320.0)
    ylim_b = (0.16, 360.0)
    x_cap_b = 140.0
    y_cap_b = 275.0
    style_axes(
        ax_b,
        xticks=[1e0, 1e1, 1e2],
        yticks=[1e0, 1e1, 1e2],
        xlim=xlim_b,
        ylim=ylim_b,
    )

    ax_b.plot(
        [0.125, 320.0],
        [0.125, 320.0],
        color=diag_color,
        linewidth=2.0,
        linestyle=(0, (4.2, 2.6)),
        zorder=1,
    )
    ax_b.plot(
        [x_cap_b, x_cap_b],
        [ylim_b[0], y_cap_b],
        color=bound_color,
        linewidth=1.15,
        linestyle=(0, (4.0, 2.8)),
        zorder=2,
    )
    ax_b.plot(
        [xlim_b[0], x_cap_b],
        [y_cap_b, y_cap_b],
        color=bound_color,
        linewidth=1.15,
        linestyle=(0, (4.0, 2.8)),
        zorder=2,
    )

    for key, xv, yv, z in PANEL_B_DATA:
        edge_c = "#2B2B2B" if (key == "baseline" and not is_themed) else "#1E1E1E"
        ax_b.scatter(
            [xv],
            [yv],
            s=118,
            facecolor=colors[key],
            edgecolor=edge_c,
            linewidth=1.2,
            zorder=z,
            clip_on=False,
        )

    fig.text(
        0.578 + 0.258 / 2.0,
        0.788,
        "亚群 B\n（基准模式 II）",
        ha="center",
        va="center",
        fontsize=13.0,
        color="#1A1A1A",
        linespacing=1.22,
    )

    # ---------------- Shared labels & panel tag ----------------
    fig.text(
        0.055,
        0.838,
        "g",
        ha="left",
        va="center",
        fontsize=17.5,
        fontweight="bold",
        color="#000000",
    )
    fig.text(
        (0.145 + 0.578 + 0.258) / 2.0,
        0.132,
        "通道 B 响应倍率（相对于基线态）",
        ha="center",
        va="center",
        fontsize=12.8,
        color="#1A1A1A",
    )

    # ---------------- Legends ----------------
    build_legend(
        fig,
        PANEL_A_LEGEND_KEYS,
        colors,
        x_anchor=0.417,
        y_center=0.558,
        marker_size=8.4,
        label_fs=11.0,
        spacing=0.33,
    )
    build_legend(
        fig,
        PANEL_B_LEGEND_KEYS,
        colors,
        x_anchor=0.848,
        y_center=0.524,
        marker_size=8.4,
        label_fs=11.0,
        spacing=0.40,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    # Preserve exact 10.27x4.59 aspect ratio while keeping crisp white outer margins
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    make_figure(out_png)


if __name__ == "__main__":
    main()
