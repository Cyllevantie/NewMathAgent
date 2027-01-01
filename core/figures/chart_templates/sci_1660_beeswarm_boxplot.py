import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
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


def _mix_with_white(hex_color: str, factor: float) -> tuple:
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple((1.0 - factor) * rgb + factor * 1.0)


def _resolve_colors(n_groups: int) -> list:
    # Exact sampled colors from the reference figure (edge/whisker hue for each group)
    ref_colors = ["#7E97C2", "#957EBE", "#C781C5", "#94BA6E", "#40849D"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(n_groups)]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        stops = np.linspace(0.15, 0.85, n_groups)
        return [mcolors.to_hex(cmap(s)) for s in stops]
    return ref_colors[:n_groups]


def _swarm_offsets(vals: np.ndarray, step: float = 0.088, max_span: float = 0.56) -> np.ndarray:
    """Deterministic centered horizontal swarm offsets for quantized y-values."""
    rounded = np.round(vals, 2)
    offsets = np.zeros(len(vals), dtype=float)
    for yv in np.unique(rounded):
        idx = np.where(rounded == yv)[0]
        k = len(idx)
        if k == 1:
            offsets[idx] = 0.0
        else:
            dx = min(step, max_span / max(k - 1, 1))
            pos = (np.arange(k) - (k - 1) / 2.0) * dx
            offsets[idx] = pos
    return offsets


def _draw_bracket(
    ax: plt.Axes,
    x1: float,
    x2: float,
    y_top: float,
    y_leg1: float,
    y_leg2: float,
    label: str,
    lw: float = 1.05,
) -> None:
    ax.plot(
        [x1, x1, x2, x2],
        [y_leg1, y_top, y_top, y_leg2],
        color="#000000",
        linewidth=lw,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        clip_on=False,
        zorder=6,
    )
    ax.text(
        0.5 * (x1 + x2),
        y_top + 0.0012,
        label,
        ha="center",
        va="bottom",
        fontsize=15.0,
        fontweight="bold",
        color="#000000",
        fontfamily="DejaVu Sans",
        clip_on=False,
        zorder=7,
    )


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Desensitized group labels echoing the original 5 experimental conditions
    labels = ["基准组", "高载组", "稳态组", "低耗组", "间歇组"]

    # Quantized (0.01 step) synthetic data faithful to reference point counts & quartiles
    data = [
        # 基准组: min=0.00, Q1=0.05, med=0.07, Q3=0.09, max=0.17 (n=24)
        np.array([
            0.00, 0.02, 0.02, 0.03, 0.04,
            0.05, 0.05, 0.05, 0.05, 0.06,
            0.07, 0.07, 0.07, 0.07, 0.07,
            0.08, 0.08, 0.09, 0.09, 0.10,
            0.10, 0.11, 0.14, 0.17,
        ]),
        # 高载组: min=0.03, Q1=0.09, med=0.105, Q3=0.12, max=0.17 (n=26)
        np.array([
            0.03, 0.03, 0.05, 0.05, 0.07,
            0.08, 0.09, 0.09, 0.09, 0.09,
            0.09, 0.10, 0.10, 0.11, 0.11,
            0.11, 0.12, 0.12, 0.12, 0.12,
            0.13, 0.14, 0.14, 0.14, 0.15,
            0.17,
        ]),
        # 稳态组: min=0.03, Q1=0.07, med=0.09, Q3=0.11, max=0.18 (n=25)
        np.array([
            0.03, 0.03, 0.05, 0.05, 0.06,
            0.07, 0.07, 0.07, 0.08, 0.09,
            0.09, 0.09, 0.09, 0.10, 0.10,
            0.10, 0.11, 0.11, 0.11, 0.12,
            0.12, 0.13, 0.14, 0.17, 0.18,
        ]),
        # 长时低耗: min=0.02, Q1=0.05, med=0.075, Q3=0.09, max=0.14 (n=26)
        np.array([
            0.02, 0.02, 0.04, 0.04, 0.05,
            0.05, 0.05, 0.05, 0.06, 0.07,
            0.07, 0.07, 0.07, 0.08, 0.08,
            0.08, 0.08, 0.09, 0.09, 0.09,
            0.09, 0.10, 0.12, 0.12, 0.13,
            0.14,
        ]),
        # 间歇组: min=0.03, Q1=0.06, med=0.08, Q3=0.09, max=0.18 (n=24)
        np.array([
            0.03, 0.04, 0.05, 0.05, 0.05,
            0.06, 0.07, 0.07, 0.07, 0.07,
            0.08, 0.08, 0.08, 0.08, 0.09,
            0.09, 0.09, 0.09, 0.09, 0.10,
            0.11, 0.12, 0.14, 0.18,
        ]),
    ]

    # Exact reference aspect ratio: 692 x 1084 (AR = 0.638)
    fig = plt.figure(figsize=(4.6, 7.2), facecolor="#FFFFFF")
    ax = fig.add_axes([0.265, 0.145, 0.68, 0.71])
    ax.set_facecolor("#FFFFFF")

    colors = _resolve_colors(len(data))
    box_w = 0.56
    cap_w = 0.32

    for i, (vals, base_hex) in enumerate(zip(data, colors)):
        q1, med, q3 = np.percentile(vals, [25, 50, 75])
        vmin, vmax = float(vals.min()), float(vals.max())

        fill_rgba = (*_mix_with_white(base_hex, 0.42), 0.72)
        edge_rgba = (*mcolors.to_rgb(base_hex), 0.85)
        dot_face_rgba = (*_mix_with_white(base_hex, 0.16), 0.72)

        # Whiskers (min to Q1, Q3 to max)
        ax.plot([i, i], [vmin, q1], color=edge_rgba, linewidth=2.8, solid_capstyle="butt", zorder=2)
        ax.plot([i, i], [q3, vmax], color=edge_rgba, linewidth=2.8, solid_capstyle="butt", zorder=2)

        # Min / max caps
        ax.plot(
            [i - cap_w / 2, i + cap_w / 2],
            [vmin, vmin],
            color=edge_rgba,
            linewidth=2.4,
            solid_capstyle="round",
            clip_on=False,
            zorder=2,
        )
        ax.plot(
            [i - cap_w / 2, i + cap_w / 2],
            [vmax, vmax],
            color=edge_rgba,
            linewidth=2.4,
            solid_capstyle="round",
            zorder=2,
        )

        # Box (Q1 to Q3)
        rect = mpatches.Rectangle(
            (i - box_w / 2, q1),
            box_w,
            max(q3 - q1, 0.002),
            facecolor=fill_rgba,
            edgecolor=edge_rgba,
            linewidth=2.8,
            joinstyle="miter",
            zorder=3,
        )
        ax.add_patch(rect)

        # Median line
        ax.plot(
            [i - box_w / 2, i + box_w / 2],
            [med, med],
            color=edge_rgba,
            linewidth=2.8,
            solid_capstyle="butt",
            zorder=3.5,
        )

        # Beeswarm points with crisp solid black outline and translucent group-colored fill
        dx = _swarm_offsets(vals, step=0.082, max_span=0.46)
        ax.scatter(
            i + dx,
            vals,
            s=90,
            facecolors=[dot_face_rgba] * len(vals),
            edgecolors="#000000",
            linewidths=2.2,
            clip_on=False,
            zorder=4.5,
        )

    # Significance brackets matching exact reference hierarchy and leg spans
    _draw_bracket(ax, 0.0, 1.0, 0.193, 0.178, 0.178, "****", lw=1.15)
    _draw_bracket(ax, 2.0, 3.0, 0.193, 0.186, 0.150, "*", lw=1.15)
    _draw_bracket(ax, 0.0, 2.0, 0.228, 0.213, 0.213, "**", lw=1.15)
    _draw_bracket(ax, 1.0, 3.0, 0.262, 0.242, 0.212, "***", lw=1.15)
    _draw_bracket(ax, 1.0, 4.0, 0.294, 0.275, 0.190, "**", lw=1.15)

    # Axes styling: y-spine cleanly bounded at [0.00, 0.20] like GraphPad Prism
    y_max_axis = 0.308
    ax.set_xlim(-0.56, 4.56)
    ax.set_ylim(0.0, y_max_axis)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#000000")
    ax.spines["left"].set_linewidth(2.0)
    ax.spines["left"].set_bounds(0.0, 0.20)
    ax.spines["bottom"].set_color("#000000")
    ax.spines["bottom"].set_linewidth(2.0)
    ax.spines["bottom"].set_bounds(-0.56, 4.56)

    yticks = [0.00, 0.05, 0.10, 0.15, 0.20]
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{v:.2f}" for v in yticks], fontsize=13.5, fontweight="bold", color="#000000")
    ax.tick_params(axis="y", which="major", direction="out", length=7.0, width=2.0, color="#000000", pad=4.5)

    ax.set_xticks(np.arange(len(labels)))
    ax.set_xticklabels(
        labels,
        fontsize=12.8,
        fontweight="bold",
        color="#000000",
        rotation=45,
        ha="right",
        rotation_mode="anchor",
    )
    ax.tick_params(axis="x", which="major", direction="out", length=7.0, width=2.0, color="#000000", pad=5.0)

    # Center y-label vertically on the [0.00, 0.20] y-axis spine
    ax.text(
        -0.235,
        0.10,
        "综合衰减指数",
        transform=ax.get_yaxis_transform(),
        rotation=90,
        ha="center",
        va="center",
        fontsize=18.5,
        fontweight="bold",
        color="#000000",
        clip_on=False,
    )

    # Panel label A (top-left) and two-line title centered over the plot axes
    fig.text(0.06, 0.958, "A", fontsize=24, fontweight="bold", color="#000000", ha="left", va="top")
    fig.text(0.605, 0.958, "衰减度", fontsize=24, fontweight="bold", color="#000000", ha="center", va="top")
    fig.text(0.605, 0.904, "(运行 3 个月后)", fontsize=19, fontweight="normal", color="#000000", ha="center", va="top")

    # Preserve exact 692x1084 canvas aspect ratio with comfortable balanced margin
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
