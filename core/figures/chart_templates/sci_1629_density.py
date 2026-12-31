import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse, FancyArrowPatch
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
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return pal[0], pal[1], pal[2], pal[3], "#F0F2F5"
        c0 = pal[0] if pal else "#E64B35"
        c1 = pal[1 % len(pal)] if pal else "#4DBBD5"
        c2 = pal[2 % len(pal)] if pal else "#00A087"
        return c0, c1, c2, "#6E7B8B", "#F0F2F5"
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.18), cmap(0.55), cmap(0.85), "#6E7B8B", "#EFEFEF"
    return "#90579D", "#447CB9", "#EEAB2D", "#858382", "#EBEBEB"


def _draw_triad(ax, cx, cy, r, color, aspect_w_over_h, edge="#1A1A1A", lw=1.25):
    """Draw a 3-circle cluster icon with geometrically round circles."""
    offsets = [(-0.88, -0.58), (0.88, -0.58), (0.0, 0.78)]
    ry = r * aspect_w_over_h
    for dx, dy in offsets:
        ell = Ellipse(
            (cx + dx * r, cy + dy * ry),
            width=2.0 * r,
            height=2.0 * ry,
            facecolor=color,
            edgecolor=edge,
            linewidth=lw,
            zorder=5,
        )
        ax.add_patch(ell)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_left, c_right_blue, c_right_orange, c_ctrl, c_bg = _resolve_colors()
    ink = "#1E1E1E"

    fig_w, fig_h = 7.72, 6.30  # Exact AR = 1.225 matching 1158 x 945
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    labels = [
        "指标 M1",
        "指标 M2",
        "指标 M3",
        "指标 M4",
        "空白/对照",
        "指标 M5",
        "指标 M6",
        "指标 M7",
        "指标 M8",
    ]

    # Left panel data (range [-5.3, 5.2], ticks [-5.0, -2.5, 0.0, 2.5, 5.0])
    left_data = [
        np.array([-2.82, -2.35, -0.78, -0.52, -0.22, 1.68]),
        np.array([-2.72, -2.08, -1.94, -1.20, -0.92, 0.98]),
        np.array([-2.08, -1.96, -1.48, -1.32, -0.90, 0.85]),
        np.array([-1.46, -0.44, -0.22, 0.36, 0.72, 1.05]),
        np.array([
            -2.14, -2.02, -1.86, -1.35, -1.04, -0.75, -0.45, -0.30, -0.18,
            0.02, 0.14, 0.25, 0.34, 0.44, 0.56, 0.72, 0.88, 0.96, 1.06,
            1.15, 1.28, 1.44, 1.56, 1.80, 1.92, 2.04, 2.30, 2.42, 3.28, 3.74,
        ]),
        np.array([-1.06, -0.28, -0.16, -0.05, 0.20, 1.38, 2.74]),
        np.array([-4.82, -1.10, 0.34, 0.46, 2.04]),
        np.array([-0.22, 0.62, 1.56, 1.98, 3.28]),
        np.array([0.24, 1.20, 1.60, 1.76, 2.22, 2.74]),
    ]

    # Right panel data (range [-4.75, 4.95], ticks [-2.5, 0.0, 2.5])
    right_data = [
        np.array([-4.28, -2.08, -0.80, -0.52, 0.32, 1.64]),
        np.array([-3.32, -1.72, -1.52, -0.68, 0.48]),
        np.array([-2.16, -1.04, -0.08, 0.58, 1.18]),
        np.array([-0.70, -0.38, -0.22, -0.08, 0.66]),
        np.array([
            -1.38, -1.16, -0.92, -0.78, -0.50, -0.36, -0.18, -0.06, 0.06,
            0.16, 0.25, 0.34, 0.44, 0.52, 0.62, 0.70, 0.78, 0.86, 0.94,
            1.04, 1.16, 1.32, 1.56, 1.88, 2.26, 2.66, 3.36,
        ]),
        np.array([-2.15, 0.38, 1.32, 1.48, 2.08, 4.48]),
        np.array([-2.60, -1.12, 0.20, 0.56, 0.88]),
        np.array([-1.08, -0.70, -0.28, 0.36, 1.64, 2.72]),
        np.array([0.28, 0.72, 1.02, 1.64, 2.64]),
    ]

    # Layout coordinates
    strip_h = 0.0545
    strip_gap = 0.0160
    top_y = 0.778
    strip_w = 0.258

    panels = [
        {
            "x0": 0.193,
            "data": left_data,
            "xlim": (-5.30, 5.20),
            "xticks": [-5.0, -2.5, 0.0, 2.5, 5.0],
            "xticklabels": ["-5.0", "-2.5", "0.0", "2.5", "5.0"],
            "c_pos": c_right_blue,
            "right_label": "响应态",
        },
        {
            "x0": 0.672,
            "data": right_data,
            "xlim": (-4.75, 4.95),
            "xticks": [-2.5, 0.0, 2.5],
            "xticklabels": ["-2.5", "0.0", "2.5"],
            "c_pos": c_right_orange,
            "right_label": "终末态",
        },
    ]

    for p in panels:
        x0 = p["x0"]
        xlim = p["xlim"]
        c_pos = p["c_pos"]
        for i, (lbl, vals) in enumerate(zip(labels, p["data"])):
            y0 = top_y - (i + 1) * strip_h - i * strip_gap
            ax = fig.add_axes([x0, y0, strip_w, strip_h], facecolor=c_bg)
            ax.set_xlim(*xlim)
            ax.set_ylim(0.0, 1.0)

            is_ctrl = (i == 4)
            if is_ctrl:
                ax.vlines(vals, 0.0, 1.0, colors=c_ctrl, linewidth=1.05, alpha=0.92, zorder=3)
            else:
                neg = vals[vals < 0]
                pos = vals[vals >= 0]
                if len(neg):
                    ax.vlines(neg, 0.0, 1.0, colors=c_left, linewidth=2.85, zorder=3)
                if len(pos):
                    ax.vlines(pos, 0.0, 1.0, colors=c_pos, linewidth=2.85, zorder=3)

            for spine in ax.spines.values():
                spine.set_color(ink)
                spine.set_linewidth(1.15)
                spine.set_zorder(5)

            ax.set_yticks([0.5])
            ax.set_yticklabels([lbl], fontsize=13.0, color=ink)
            ax.tick_params(axis="y", length=3.5, width=1.15, color=ink, pad=5)

            if i == len(labels) - 1:
                ax.set_xticks(p["xticks"])
                ax.set_xticklabels(p["xticklabels"], fontsize=12.5, color=ink)
                ax.tick_params(axis="x", length=4.5, width=1.15, color=ink, pad=4)
                ax.set_xlabel(r"扰动变化倍数 ($\log_2$)", fontsize=13.5, color=ink, labelpad=6)
            else:
                ax.set_xticks([])
                ax.tick_params(axis="x", length=0)

    # Header overlay axis for panel letter, condition titles, triad icons, and double-headed arrows
    ax_hdr = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False, zorder=10)
    ax_hdr.set_xlim(0.0, 1.0)
    ax_hdr.set_ylim(0.0, 1.0)
    ax_hdr.set_xticks([])
    ax_hdr.set_yticks([])

    # Panel identifier
    ax_hdr.text(
        0.044, 0.922, "G",
        fontsize=27, fontweight="bold", color=ink,
        ha="left", va="center",
    )

    aspect = fig_w / fig_h
    r_dot = 0.0125
    y_hdr = 0.854
    y_title = 0.922

    for p in panels:
        cx = p["x0"] + strip_w / 2.0
        ax_hdr.text(
            cx, y_title, "长周期，高负荷",
            fontsize=14.0, color=ink,
            ha="center", va="center",
        )

        # Left triad (baseline state)
        _draw_triad(ax_hdr, cx - 0.148, y_hdr, r_dot, c_left, aspect, edge=ink, lw=1.2)
        ax_hdr.text(
            cx - 0.078, y_hdr - 0.001, "基准态",
            fontsize=11.5, color=ink,
            ha="center", va="center",
        )

        # Double-headed arrow
        arrow = FancyArrowPatch(
            (cx - 0.036, y_hdr - 0.001),
            (cx + 0.036, y_hdr - 0.001),
            arrowstyle="<|-|>",
            mutation_scale=11.0,
            linewidth=1.55,
            color=ink,
            shrinkA=0,
            shrinkB=0,
            zorder=6,
        )
        ax_hdr.add_patch(arrow)

        # Right state label + triad
        ax_hdr.text(
            cx + 0.078, y_hdr - 0.001, p["right_label"],
            fontsize=11.5, color=ink,
            ha="center", va="center",
        )
        _draw_triad(ax_hdr, cx + 0.148, y_hdr, r_dot, p["c_pos"], aspect, edge=ink, lw=1.2)

    # Invisible corner anchors to stabilize tight bbox aspect ratio at ~1.225
    ax_hdr.plot([0.005, 0.995], [0.005, 0.995], alpha=0.0)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
