import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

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
    # Default reference colors: [m+0, m+1, m+2, m+3]
    default_colors = ["#D6D6D6", "#97D594", "#546F68", "#0C225E"]
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        if pal and len(pal) >= 4:
            return [pal[0], pal[1], pal[2], pal[3]]
        elif pal:
            return [pal[i % len(pal)] for i in range(4)]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [cmap(v) for v in (0.18, 0.42, 0.68, 0.90)]
    return default_colors


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c_m0, c_m1, c_m2, c_m3 = _resolve_colors()

    # Desensitized sample groups: (group_title, [(label, m2_val, m3_sliver, m1_sliver, err)])
    groups = [
        (
            "基准对照组",
            [
                ("基01", 0.000, 0.000, 0.000, 0.000),
                ("基02", 0.000, 0.000, 0.000, 0.000),
                ("对03", 0.000, 0.000, 0.000, 0.000),
                ("对04", 0.000, 0.000, 0.000, 0.000),
            ],
        ),
        (
            "变异工况组 A",
            [
                ("A1", 0.000, 0.000, 0.000, 0.000),
                ("A2", 0.922, 0.004, 0.002, 0.008),
                ("A3", 0.412, 0.004, 0.002, 0.095),
                ("A4", 0.632, 0.004, 0.002, 0.105),
                ("A5", 0.802, 0.004, 0.002, 0.095),
                ("A6", 0.562, 0.004, 0.002, 0.150),
            ],
        ),
        (
            "标准工况组 B",
            [
                ("B1", 0.000, 0.000, 0.000, 0.000),
                ("B2", 0.809, 0.004, 0.002, 0.032),
                ("B3", 0.770, 0.004, 0.002, 0.094),
                ("B4", 0.819, 0.004, 0.002, 0.018),
                ("B5", 0.855, 0.004, 0.002, 0.030),
                ("B6", 0.669, 0.004, 0.002, 0.022),
                ("B7", 0.475, 0.004, 0.002, 0.132),
            ],
        ),
    ]

    xs = []
    labels = []
    m2_vals, m3_vals, m1_vals, m0_vals, errs = [], [], [], [], []
    group_spans = []

    gap = 0.68
    cur_x = 0.0
    for g_idx, (g_title, items) in enumerate(groups):
        if g_idx > 0:
            cur_x += gap
        start_x = cur_x
        for label, m2, m3, m1, err in items:
            m0 = max(0.0, 1.0 - (m2 + m3 + m1))
            xs.append(cur_x)
            labels.append(label)
            m2_vals.append(m2)
            m3_vals.append(m3)
            m1_vals.append(m1)
            m0_vals.append(m0)
            errs.append(err)
            cur_x += 1.0
        end_x = cur_x - 1.0
        group_spans.append((g_title, start_x, end_x))

    xs = np.array(xs)
    m2_vals = np.array(m2_vals)
    m3_vals = np.array(m3_vals)
    m1_vals = np.array(m1_vals)
    m0_vals = np.array(m0_vals)
    errs = np.array(errs)

    fig = plt.figure(figsize=(9.0, 6.13), facecolor="#FFFFFF")
    ax = fig.add_axes([0.145, 0.345, 0.695, 0.470])
    ax.set_facecolor("#FFFFFF")

    bar_w = 0.78
    edge_lw = 1.25

    # Draw stacked bars: bottom = m+2, tiny m+3 sliver, tiny m+1 sliver, top = m+0
    ax.bar(xs, m2_vals, width=bar_w, color=c_m2, edgecolor="#111111", linewidth=edge_lw, zorder=3)
    bot_m3 = m2_vals
    ax.bar(
        xs,
        m3_vals,
        width=bar_w,
        bottom=bot_m3,
        color=c_m3,
        edgecolor="#111111",
        linewidth=edge_lw * 0.7,
        zorder=3,
    )
    bot_m1 = bot_m3 + m3_vals
    ax.bar(
        xs,
        m1_vals,
        width=bar_w,
        bottom=bot_m1,
        color=c_m1,
        edgecolor="#111111",
        linewidth=edge_lw * 0.5,
        zorder=3,
    )
    bot_m0 = bot_m1 + m1_vals
    ax.bar(
        xs,
        m0_vals,
        width=bar_w,
        bottom=bot_m0,
        color=c_m0,
        edgecolor="#111111",
        linewidth=edge_lw,
        zorder=3,
    )

    # Upper-only error bars on both m+2(+m3+m1) interface and m+0 top (1.0)
    mask_err = errs > 0.0
    cap_half = 0.165
    err_lw = 1.1
    for x, y_mid, e in zip(xs[mask_err], bot_m0[mask_err], errs[mask_err]):
        # Mid interface upward whisker
        ax.plot([x, x], [y_mid, y_mid + e], color="#111111", linewidth=err_lw, zorder=4)
        ax.plot(
            [x - cap_half, x + cap_half],
            [y_mid + e, y_mid + e],
            color="#111111",
            linewidth=err_lw,
            zorder=4,
        )
        # Top (1.0) upward whisker
        ax.plot([x, x], [1.0, 1.0 + e], color="#111111", linewidth=err_lw, zorder=4)
        ax.plot(
            [x - cap_half, x + cap_half],
            [1.0 + e, 1.0 + e],
            color="#111111",
            linewidth=err_lw,
            zorder=4,
        )

    # Group bracket lines & labels sitting cleanly above bars/error bars
    line_y = 1.195
    label_y = 1.225
    for g_title, sx, ex in group_spans:
        x0 = sx - bar_w * 0.52
        x1 = ex + bar_w * 0.52
        ax.plot([x0, x1], [line_y, line_y], color="#111111", linewidth=1.6, clip_on=False, zorder=5)
        ax.text(
            0.5 * (x0 + x1),
            label_y,
            g_title,
            ha="center",
            va="bottom",
            fontsize=13.0,
            color="#111111",
            clip_on=False,
        )

    # Axis limits & Prism/Cell detached spines
    x_left_edge = xs[0] - bar_w * 0.5 - 0.60
    x_right_edge = xs[-1] + bar_w * 0.5 + 0.55
    ax.set_xlim(x_left_edge, x_right_edge)
    ax.set_ylim(-0.075, 1.22)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.35)
    ax.spines["left"].set_color("#111111")
    ax.spines["left"].set_bounds(0.0, 1.2)
    ax.spines["bottom"].set_linewidth(1.35)
    ax.spines["bottom"].set_color("#111111")
    ax.spines["bottom"].set_position(("data", -0.075))
    ax.spines["bottom"].set_bounds(xs[0] - bar_w * 0.5 - 0.48, xs[-1] + bar_w * 0.5 + 0.48)

    # Ticks
    y_ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2]
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([f"{t:.1f}" for t in y_ticks], fontsize=13.0, color="#111111")
    ax.tick_params(axis="y", which="major", length=5.0, width=1.35, color="#111111", pad=6)

    ax.set_xticks(xs)
    ax.set_xticklabels(labels, rotation=45, ha="right", va="top", fontsize=10.5, color="#111111")
    ax.tick_params(axis="x", which="major", length=4.5, width=1.35, color="#111111", pad=5)

    ax.set_ylabel("相对富集占比", fontsize=14.5, color="#111111", labelpad=14)

    # Legend (top-right outside plot, exact order m+0, m+1, m+2, m+3, no frame)
    legend_handles = [
        Patch(facecolor=c_m0, edgecolor="#111111", linewidth=1.25, label="层级 +0"),
        Patch(facecolor=c_m1, edgecolor="#111111", linewidth=1.25, label="层级 +1"),
        Patch(facecolor=c_m2, edgecolor="#111111", linewidth=1.25, label="层级 +2"),
        Patch(facecolor=c_m3, edgecolor="#111111", linewidth=1.25, label="层级 +3"),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.848, 0.822),
        frameon=False,
        fontsize=12.5,
        handlelength=1.45,
        handleheight=1.05,
        handletextpad=0.65,
        labelspacing=0.95,
        borderaxespad=0.0,
    )

    # Panel letters and centered titles (preserving J top row & K bottom row visual rhythm)
    fig.text(0.036, 0.905, "J", fontsize=18.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(
        0.492,
        0.905,
        r"源信号 $X_4 \rightarrow$ 目标指标 $Y_1$",
        fontsize=16.5,
        ha="center",
        va="center",
        color="#111111",
    )

    fig.text(0.036, 0.085, "K", fontsize=18.5, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(
        0.492,
        0.085,
        r"源信号 $X_4 \rightarrow$ 目标指标 $Y_2$",
        fontsize=16.5,
        ha="center",
        va="center",
        color="#111111",
    )

    # Invisible corner anchors to guarantee exact AR match with bbox_inches="tight"
    fig.text(0.005, 0.992, " ", fontsize=1)
    fig.text(0.992, 0.008, " ", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
