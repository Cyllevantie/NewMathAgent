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
    """Return colors matching reference swatches, or recolored palette when requested."""
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = get_palette("auto")
        c0 = pal[0]
        c1 = pal[1] if len(pal) > 1 else pal[0]
        return {
            "bars": [c0, c1, c0, c1],
            "dot_face": [c0, c1, c0, c1],
            "dot_edge": ["#222222", "#222222", "#222222", "#222222"],
            "err": ["#333333", "#333333", "#333333", "#333333"],
        }
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        c0 = cmap(0.25)
        c1 = cmap(0.78)
        return {
            "bars": [c0, c1, c0, c1],
            "dot_face": [c0, c1, c0, c1],
            "dot_edge": ["#222222", "#222222", "#222222", "#222222"],
            "err": ["#333333", "#333333", "#333333", "#333333"],
        }
    return {
        "bars": ["#BCBCBC", "#FFDB49", "#BCBCBC", "#FFDB49"],
        "dot_face": ["#969696", "#FFDB49", "#969696", "#FFDB49"],
        "dot_edge": ["#262626", "#E59819", "#262626", "#E59819"],
        "err": ["#4F4F4F", "#CC8B18", "#4F4F4F", "#CC8B18"],
    }


def _build_datasets():
    """Construct reproducible sample arrays matching the reference distributions."""
    # Group 1 (基线方案), condition 8 — mean ~1248, range 1100..1450 (n=32)
    g0 = np.array([
        1100, 1108, 1142, 1158, 1166, 1172, 1178, 1180,
        1185, 1188, 1192, 1195, 1198, 1202, 1206, 1210,
        1214, 1220, 1228, 1236, 1245, 1255, 1268, 1284,
        1305, 1320, 1345, 1358, 1368, 1378, 1418, 1448,
    ], dtype=float)
    # Group 1 (基线方案), condition 1 — mean ~848, range 640..1040 (n=32)
    g1 = np.array([
        640, 658, 672, 705, 722, 735, 745, 760,
        772, 780, 788, 795, 818, 825, 835, 842,
        850, 858, 868, 875, 882, 890, 898, 908,
        918, 926, 940, 956, 972, 988, 996, 1040,
    ], dtype=float)
    # Group 2 (优化方案), condition 8 — mean ~1225, range 930..1445 (n=33)
    g2 = np.array([
        930, 1028, 1072, 1105, 1118, 1128, 1138, 1148,
        1156, 1164, 1172, 1178, 1185, 1190, 1196, 1204,
        1212, 1218, 1226, 1234, 1244, 1255, 1266, 1280,
        1296, 1312, 1326, 1342, 1375, 1384, 1406, 1434,
        1445,
    ], dtype=float)
    # Group 2 (优化方案), condition 1 — mean ~735, range 495..982 (n=34)
    g3 = np.array([
        495, 498, 520, 535, 542, 578, 598, 608,
        625, 650, 668, 676, 684, 692, 700, 708,
        716, 725, 734, 742, 750, 758, 766, 778,
        792, 808, 852, 860, 868, 898, 902, 976,
        980, 982,
    ], dtype=float)
    return [g0, g1, g2, g3]


def _beeswarm_offsets(values, x_span_in, y_span_in, xlim_span, ylim_span, marker_d_pt=4.4, max_offset=0.28):
    """Symmetric greedy beeswarm x-offsets computed in physical inches."""
    sx = x_span_in / xlim_span  # inches per x unit
    sy = y_span_in / ylim_span  # inches per y unit
    min_dist = (marker_d_pt / 72.0) * 0.90

    order = np.argsort(values)
    xs = np.zeros(len(values), dtype=float)
    placed_x = []
    placed_y = []

    for idx in order:
        yv = values[idx]
        # Candidate offsets ordered from center outward, alternating sides
        best_x = 0.0
        best_cost = None
        candidates = [0.0]
        step = 0.012
        k = 1
        while k * step <= max_offset:
            candidates.append(k * step)
            candidates.append(-k * step)
            k += 1

        found = False
        for cx in candidates:
            ok = True
            for px, py in zip(placed_x, placed_y):
                dx = (cx - px) * sx
                dy = (yv - py) * sy
                if dx * dx + dy * dy < min_dist * min_dist:
                    ok = False
                    break
            if ok:
                best_x = cx
                found = True
                break

        if not found:
            # Choose candidate minimizing overlap depth
            for cx in candidates:
                max_pen = 0.0
                for px, py in zip(placed_x, placed_y):
                    dx = (cx - px) * sx
                    dy = (yv - py) * sy
                    d = np.sqrt(dx * dx + dy * dy)
                    if d < min_dist:
                        max_pen = max(max_pen, min_dist - d)
                cost = max_pen + 0.015 * abs(cx)
                if best_cost is None or cost < best_cost:
                    best_cost = cost
                    best_x = cx

        xs[idx] = best_x
        placed_x.append(best_x)
        placed_y.append(yv)

    return xs


def _draw_bracket(ax, x1, x2, y_top, y_left, y_right, text, text_y, lw=0.95, fontsize=10.5):
    ax.plot(
        [x1, x1, x2, x2],
        [y_left, y_top, y_top, y_right],
        color="#111111",
        linewidth=lw,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        clip_on=False,
        zorder=5,
    )
    ax.text(
        0.5 * (x1 + x2),
        text_y,
        text,
        ha="center",
        va="bottom",
        fontsize=fontsize,
        color="#111111",
        clip_on=False,
        zorder=6,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    datasets = _build_datasets()

    fig_w, fig_h = 3.88, 5.42
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Axes geometry tuned so 1800 tick sits around ~0.77 of figure height and tight AR ~ 0.662
    ax_rect = [0.375, 0.195, 0.535, 0.660]
    ax = fig.add_axes(ax_rect)
    ax.set_facecolor("#FFFFFF")

    xs = np.array([0.0, 1.0, 2.0, 3.0])
    bar_width = 0.66
    xlim = (-0.66, 3.66)
    ylim = (0.0, 2110.0)

    x_span_in = ax_rect[2] * fig_w
    y_span_in = ax_rect[3] * fig_h

    for i, vals in enumerate(datasets):
        mean_v = float(np.mean(vals))
        sem_v = float(np.std(vals, ddof=1) / np.sqrt(len(vals)))

        # Solid bar
        ax.bar(
            xs[i],
            mean_v,
            width=bar_width,
            color=colors["bars"][i],
            edgecolor="none",
            zorder=2,
        )

        # Subtle SEM error bar near bar top
        ax.errorbar(
            xs[i],
            mean_v,
            yerr=sem_v,
            fmt="none",
            ecolor=colors["err"][i],
            elinewidth=0.9,
            capsize=4.5,
            capthick=0.9,
            zorder=3,
        )

        # Symmetric beeswarm scatter overlay
        jitter = _beeswarm_offsets(
            vals,
            x_span_in=x_span_in,
            y_span_in=y_span_in,
            xlim_span=xlim[1] - xlim[0],
            ylim_span=ylim[1] - ylim[0],
            marker_d_pt=4.5,
            max_offset=0.27,
        )
        ax.scatter(
            xs[i] + jitter,
            vals,
            s=19,
            facecolor=colors["dot_face"][i],
            edgecolor=colors["dot_edge"][i],
            linewidths=0.72,
            alpha=0.92 if i in (0, 2) else 0.86,
            zorder=4,
        )

    # Statistical significance brackets matching reference geometry & asymmetric legs
    _draw_bracket(ax, 0.0, 1.0, y_top=1545, y_left=1495, y_right=1092, text="<0.0001", text_y=1568, lw=0.95, fontsize=10.2)
    _draw_bracket(ax, 2.0, 3.0, y_top=1545, y_left=1495, y_right=1035, text="<0.0001", text_y=1568, lw=0.95, fontsize=10.2)
    _draw_bracket(ax, 1.0, 3.0, y_top=1785, y_left=1722, y_right=1722, text="0.0011", text_y=1808, lw=0.95, fontsize=10.2)
    _draw_bracket(ax, 0.0, 2.0, y_top=1972, y_left=1722, y_right=1918, text="0.9014", text_y=1995, lw=0.95, fontsize=10.2)

    # Axes limits, ticks, spines
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)

    yticks = np.arange(0, 1801, 200)
    ax.set_yticks(yticks)
    ax.set_yticklabels([f"{int(v):,}" for v in yticks], fontsize=10.2, color="#111111")

    ax.set_xticks(xs)
    ax.set_xticklabels(["8", "1", "8", "1"], fontsize=10.8, color="#111111")
    ax.tick_params(axis="x", which="major", length=0, pad=7)
    ax.tick_params(axis="y", which="major", length=4.2, width=0.95, direction="out", color="#111111", pad=4)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["left"].set_color("#111111")
    ax.spines["left"].set_bounds(0, 1800)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["bottom"].set_color("#111111")

    # Y-axis label positioned cleanly next to the bounded 0-1800 spine
    y_label_fig_y = ax_rect[1] + ax_rect[3] * (900.0 / 2110.0)
    fig.text(
        0.135,
        y_label_fig_y,
        r"试样质量 ($\mu\mathrm{g}$)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=11.0,
        color="#111111",
    )

    # Secondary grouped x-axis underlines & labels (domain-desensitized Chinese)
    line_y = -0.088
    trans = ax.get_xaxis_transform()
    ax.plot([-0.33, 1.33], [line_y, line_y], color="#111111", linewidth=0.95, transform=trans, clip_on=False)
    ax.plot([1.67, 3.33], [line_y, line_y], color="#111111", linewidth=0.95, transform=trans, clip_on=False)

    ax.text(0.5, -0.115, "基线方案", ha="center", va="top", fontsize=10.2, color="#111111", transform=trans, clip_on=False)
    ax.text(2.5, -0.115, "优化方案", ha="center", va="top", fontsize=10.2, color="#111111", transform=trans, clip_on=False)

    # Left-side row descriptors for the x-axis hierarchy (well separated from tick '0', '8', and each other)
    ax.text(-0.78, -0.032, "输入浓度\n(%)", ha="right", va="top", fontsize=8.5, linespacing=1.08, color="#111111", transform=trans, clip_on=False)
    ax.text(-0.78, -0.118, "工况 >", ha="right", va="top", fontsize=9.2, color="#111111", transform=trans, clip_on=False)

    # Bold lowercase panel label 'b' at top-left
    fig.text(
        0.155,
        0.905,
        "b",
        ha="left",
        va="top",
        fontsize=18,
        fontweight="bold",
        color="#000000",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.09, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
