import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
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


def _blend_rgb(c1_hex, c2_hex, t=0.5):
    r1 = np.array(mcolors.to_rgb(c1_hex))
    r2 = np.array(mcolors.to_rgb(c2_hex))
    return mcolors.to_hex(np.clip(r1 * (1.0 - t) + r2 * t, 0.0, 1.0))


def _resolve_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_theme:
        pal = get_palette("auto")
        col_a = pal[0]
        col_b = pal[1] if len(pal) > 1 else pal[0]
        fill_a = _blend_rgb(col_a, "#FFFFFF", 0.36)
        fill_b = _blend_rgb(col_b, "#FFFFFF", 0.36)
        fill_ov = _blend_rgb(col_a, col_b, 0.45)
        box_a = col_a
        box_b = col_b
    else:
        col_a = "#BE00BE"
        col_b = "#666666"
        fill_a = "#D669D6"
        fill_b = "#A3A3A3"
        fill_ov = "#B041B0"
        box_a = "#BE00BE"
        box_b = "#666666"
    return {
        "col_a": col_a,
        "col_b": col_b,
        "fill_a": fill_a,
        "fill_b": fill_b,
        "fill_ov": fill_ov,
        "box_a": box_a,
        "box_b": box_b,
    }


def _style_axis(ax, spine_lw=0.75):
    ax.set_facecolor("#FFFFFF")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#1F1F1F")
    ax.spines["bottom"].set_color("#1F1F1F")
    ax.spines["left"].set_linewidth(spine_lw)
    ax.spines["bottom"].set_linewidth(spine_lw)
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=3.2,
        width=spine_lw,
        color="#1F1F1F",
        labelsize=9.0,
        pad=2.5,
    )
    ax.tick_params(
        axis="both",
        which="minor",
        direction="out",
        length=1.8,
        width=0.55,
        color="#1F1F1F",
    )


def _draw_overlap_hist(
    ax,
    edges,
    h_a,
    h_b,
    colors,
    ybase=0.0,
    log_y=True,
    edge_lw=0.45,
):
    """Draw crisp three-region (A-only, B-only, overlap) histogram bars."""
    edges = np.asarray(edges, dtype=float)
    h_a = np.asarray(h_a, dtype=float)
    h_b = np.asarray(h_b, dtype=float)
    widths = np.diff(edges)
    lefts = edges[:-1]
    ec = "#1E1E1E"

    for x0, w, ha, hb in zip(lefts, widths, h_a, h_b):
        if log_y:
            ha_ok = ha > ybase
            hb_ok = hb > ybase
        else:
            ha_ok = ha > 0.0
            hb_ok = hb > 0.0
        if not ha_ok and not hb_ok:
            continue
        if ha_ok and hb_ok:
            lo = min(ha, hb)
            hi = max(ha, hb)
            ax.bar(
                x0,
                lo - ybase,
                width=w,
                bottom=ybase,
                align="edge",
                color=colors["fill_ov"],
                edgecolor=ec,
                linewidth=edge_lw,
                zorder=3,
            )
            if hi > lo * (1.015 if log_y else 1.002) and (hi - lo) > (1e-4 if log_y else 1e-3):
                top_col = colors["fill_a"] if ha > hb else colors["fill_b"]
                ax.bar(
                    x0,
                    hi - lo,
                    width=w,
                    bottom=lo,
                    align="edge",
                    color=top_col,
                    edgecolor=ec,
                    linewidth=edge_lw,
                    zorder=3,
                )
        elif ha_ok:
            ax.bar(
                x0,
                ha - ybase,
                width=w,
                bottom=ybase,
                align="edge",
                color=colors["fill_a"],
                edgecolor=ec,
                linewidth=edge_lw,
                zorder=3,
            )
        else:
            ax.bar(
                x0,
                hb - ybase,
                width=w,
                bottom=ybase,
                align="edge",
                color=colors["fill_b"],
                edgecolor=ec,
                linewidth=edge_lw,
                zorder=3,
            )


def _draw_top_summary(ax, med_a, q25_a, q75_a, med_b, q25_b, q75_b, colors):
    """Draw median dot + IQR horizontal bar above a histogram panel."""
    # Grey (B) lower line, Magenta (A) upper line in axes-y coordinates
    for y_pos, med, q1, q3, col in (
        (1.065, med_b, q25_b, q75_b, colors["col_b"]),
        (1.135, med_a, q25_a, q75_a, colors["col_a"]),
    ):
        ax.plot(
            [q1, q3],
            [y_pos, y_pos],
            color=col,
            linewidth=1.55,
            solid_capstyle="round",
            transform=ax.get_xaxis_transform(),
            clip_on=False,
            zorder=6,
        )
        ax.plot(
            [med],
            [y_pos],
            marker="o",
            markersize=4.6,
            markerfacecolor=col,
            markeredgecolor=col,
            markeredgewidth=0.4,
            linestyle="none",
            transform=ax.get_xaxis_transform(),
            clip_on=False,
            zorder=7,
        )


def _configure_log_y(ax, show_labels=True, y_min=0.001, y_max=1.0):
    ax.set_yscale("log")
    ax.set_ylim(y_min, y_max)
    ax.yaxis.set_major_locator(mticker.FixedLocator([t for t in (1e-2, 1e-1, 1.0) if t <= y_max]))
    if show_labels:
        ax.yaxis.set_major_formatter(
            mticker.FixedFormatter([r"$10^{-2}$", r"$10^{-1}$", r"$10^{0}$"][:3 if y_max >= 1 else 2])
        )
    else:
        ax.yaxis.set_major_formatter(mticker.NullFormatter())
    subs = [2, 3, 4, 5, 6, 7, 8, 9]
    minor_ticks = []
    for exp in (-3, -2, -1):
        for s in subs:
            val = s * (10.0 ** exp)
            if y_min <= val <= y_max:
                minor_ticks.append(val)
    ax.yaxis.set_minor_locator(mticker.FixedLocator(minor_ticks))
    ax.yaxis.set_minor_formatter(mticker.NullFormatter())


def _draw_paired_boxline(ax, data_b, data_a, colors, y_lim, y_ticks, y_label, x_label="环境尺度 (m)"):
    """
    data_b, data_a: list of 5 tuples (whisk_low, q25, median, mean, q75, whisk_high)
    """
    xs = np.arange(5, dtype=float)
    off = 0.145
    bw = 0.232

    # Draw connecting lines behind boxes (tracing mean values)
    means_b = [d[3] for d in data_b]
    means_a = [d[3] for d in data_a]
    ax.plot(
        xs - off,
        means_b,
        color=colors["col_b"],
        linewidth=1.55,
        zorder=2,
        solid_capstyle="round",
    )
    ax.plot(
        xs + off,
        means_a,
        color=colors["col_a"],
        linewidth=1.55,
        zorder=3,
        solid_capstyle="round",
    )

    for grp_data, dx, col in ((data_b, -off, colors["box_b"]), (data_a, off, colors["box_a"])):
        for x, (wl, q1, med, _mean, q3, wh) in zip(xs, grp_data):
            xc = x + dx
            # Whisker line (no caps)
            ax.plot([xc, xc], [wl, wh], color=col, linewidth=1.25, zorder=4)
            # IQR box
            box_h = max(q3 - q1, (y_lim[1] - y_lim[0]) * 0.012)
            box_y = q1 if (q3 - q1) >= box_h else (med - box_h * 0.5)
            rect = mpatches.Rectangle(
                (xc - bw * 0.5, box_y),
                bw,
                box_h,
                facecolor=col,
                edgecolor=col,
                linewidth=0.5,
                zorder=5,
            )
            ax.add_patch(rect)
            # Thick black median tick
            ax.plot(
                [xc - bw * 0.48, xc + bw * 0.48],
                [med, med],
                color="#000000",
                linewidth=3.2,
                solid_capstyle="butt",
                zorder=6,
            )

    ax.set_xlim(-0.50, 4.50)
    ax.set_xticks(xs)
    ax.set_xticklabels(["6", "15", "130", "180", "200"], fontsize=7.8)
    ax.set_ylim(*y_lim)
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([str(t) for t in y_ticks], fontsize=7.8)
    ax.set_ylabel(y_label, fontsize=9.0, labelpad=3.5, linespacing=1.15)
    ax.set_xlabel(x_label, fontsize=9.0, labelpad=3.5)
    ax.yaxis.set_minor_locator(mticker.NullLocator())
    ax.xaxis.set_minor_locator(mticker.NullLocator())
    _style_axis(ax, spine_lw=0.75)


def build_figure(out_png: Path):
    colors = _resolve_colors()
    fig = plt.figure(figsize=(11.4, 7.0), facecolor="#FFFFFF")

    # Exact layout geometry matching reference 2161x1325 (AR=1.6309)
    hist_x0 = np.array([211,551,890,1230,1593,1921])/2161
    hist_w = np.array([218,218,221,221,218,221])/2161
    row1_y0, row1_h = 997/1325, 233/1325
    row2_y0, row2_h = 581/1325, 233/1325

    # Top-left horizontal legend above panel a
    leg_handles = [
        mpatches.Patch(facecolor=colors["col_a"], edgecolor="#1F1F1F", linewidth=0.55, label="模块A"),
        mpatches.Patch(facecolor=colors["col_b"], edgecolor="#1F1F1F", linewidth=0.55, label="模块B"),
    ]
    fig.legend(
        handles=leg_handles,
        loc="upper left",
        bbox_to_anchor=(0.091, 1.01),
        ncol=2,
        frameon=False,
        handlelength=1.45,
        handleheight=0.78,
        handletextpad=0.45,
        columnspacing=1.25,
        fontsize=9.0,
    )

    # Row labels on the far left
    fig.text(
        0.006,
        row1_y0 + row1_h * 0.50,
        "批次 1\n130 m",
        ha="left",
        va="center",
        fontsize=9.0,
        color="#111111",
        linespacing=1.35,
    )
    fig.text(
        0.006,
        row2_y0 + row2_h * 0.48,
        "全部\n批次\n130 m\n180 m\n200 m",
        ha="left",
        va="center",
        fontsize=9.0,
        color="#111111",
        linespacing=1.30,
    )

    # ------------------------------------------------------------------
    # Histogram data (Rows 1 & 2, Panels a–f)
    # ------------------------------------------------------------------
    # Approximate bar tops digitized from the published figure, not raw observations.
    # Each row uses its own log-axis calibration. None/zero means no bar.
    def heights(i, row, tops):
        y = np.asarray(tops, float)
        base = 328 + 416*row
        step = [77.5,86.2,0,81.5,77.5,81.5][i]
        values = (base-y)/466 if i == 2 else 10**(-3+(base-y)/step)
        return np.where(y>0, values, 0)

    edges_a = np.arange(.5,16,1)
    edges_b = np.arange(21)
    edges_c = np.linspace(-1,1,21)
    edges_d = np.arange(13)/2
    edges_e = np.arange(17)*5
    edges_f = np.arange(16)*.05
    a_r1_a = heights(0,0,[106,151,182]+[0]*12)
    a_r1_b = heights(0,0,[122,160,161,178,207,230,213,213,220,244,244,244,0,0,0])
    a_r2_a = heights(0,1,[522,568,605,670,707,707]+[0]*9)
    a_r2_b = heights(0,1,[552,570,578,593,603,615,622,618,620,646,657,660,663,697,655])
    b_r1_a = heights(1,0,[0,192,139,126,140,137,146,180,203,192,0,244,0,269,0,0,0,0,0,0])
    b_r1_b = heights(1,0,[274,169,136,136,135,141,163,160,192,210,233,248,259,0,300,300,248,0,0,0])
    b_r2_a = heights(1,1,[0,598,549,542,553,558,569,598,614,629,648,689,715,715,715,0,0,715,0,0])
    b_r2_b = heights(1,1,[684,580,552,550,552,562,576,595,606,617,636,652,672,682,715,712,712,734,734,734])
    c_r1_a = heights(2,0,[0]*9+[313,325,325,318,312,295,304,295,257,248,144])
    c_r1_b = heights(2,0,[0]*9+[319,314,319,314,308,305,262,280,265,243,211])
    c_r2_a = heights(2,1,[0]*9+[734,741,742,735,732,719,717,716,681,649,552])
    c_r2_b = heights(2,1,[0]*9+[740,737,735,733,721,715,697,687,680,647,624])
    d_r1_a = heights(3,0,[0,0,237,223,166,137,132,129,181,177,262,0])
    d_r1_b = heights(3,0,[206,159,161,156,154,159,152,154,186,200,0,0])
    d_r2_a = heights(3,1,[0,0,666,656,597,567,554,548,564,575,627,681])
    d_r2_b = heights(3,1,[625,581,576,564,558,568,576,589,610,635,680,0])
    e_r1_a = heights(4,0,[118,129,174,228]+[0]*12)
    e_r1_b = heights(4,0,[128,144,159,186,213,213,220,244,220,230,267,267,244,0,267,0])
    e_r2_a = heights(4,1,[526,554,612,661,0,0,707]+[0]*9)
    e_r2_b = heights(4,1,[545,556,581,601,613,625,631,643,648,660,689,697,678,720,689,0])
    f_r1_a = heights(5,0,[154,108,135,194,263,0,238]+[0]*8)
    f_r1_b = heights(5,0,[147,131,146,167,183,187,196,180,225,216,240,240,264,264,240])
    f_r2_a = heights(5,1,[537,530,566,625,706,0,667]+[0]*8)
    f_r2_b = heights(5,1,[581,550,558,572,584,607,611,612,640,632,644,659,670,687,695])

    panel_specs = [
        # (letter, edges, r1_a, r1_b, r2_a, r2_b, p1, p2, s1, s2, xlim, xticks, xticklabels, xlabel, log_y, show_ylabels)
        (
            "a", edges_a, a_r1_a, a_r1_b, a_r2_a, a_r2_b,
            r"$P = 2 \times 10^{-10}$", r"$P = 4 \times 10^{-56}$",
            (1.0, 1.0, 2.0, 2.0, 1.0, 4.0),
            (1.0, 1.0, 2.0, 3.0, 1.0, 5.2),
            (0, 15.5), [1, 10], ["1", "10"],
            "单向响应区数量", True, True,
        ),
        (
            "b", edges_b, b_r1_a, b_r1_b, b_r2_a, b_r2_b,
            r"$P = 0.53$", r"$P = 0.66$",
            (4.3, 3.0, 6.2, 4.2, 3.0, 6.2),
            (4.3, 3.0, 6.3, 4.2, 3.0, 6.4),
            (-1, 20), [0, 10, 20], ["0", "10", "20"],
            "响应区尺度 (m)", True, True,
        ),
        (
            "c", edges_c, c_r1_a, c_r1_b, c_r2_a, c_r2_b,
            r"$P = 4 \times 10^{-3}$", r"$P = 8 \times 10^{-9}$",
            (0.87, 0.72, 0.96, 0.78, 0.58, 0.91),
            (0.88, 0.73, 0.96, 0.79, 0.59, 0.92),
            (-1, 1), [-1, 0, 1], ["-1", "0", "1"],
            "稳定性：前后半程\n（空间分布相关性）", False, True,
        ),
        (
            "d", edges_d, d_r1_a, d_r1_b, d_r2_a, d_r2_b,
            r"$P = 6 \times 10^{-11}$", r"$P = 1 \times 10^{-72}$",
            (3.40, 2.75, 4.05, 2.40, 1.50, 3.25),
            (3.60, 2.90, 4.30, 2.30, 1.50, 3.10),
            (0, 6), [0, 5], ["0", "5"],
            "空间信息量\n(比特/事件)", True, True,
        ),
        (
            "e", edges_e, e_r1_a, e_r1_b, e_r2_a, e_r2_b,
            r"$P = 5 \times 10^{-5}$", r"$P = 9 \times 10^{-31}$",
            (5.5, 3.5, 10.5, 11.0, 5.5, 20.5),
            (5.0, 3.2, 9.5, 10.5, 5.0, 19.0),
            (0, 80), [0, 20, 40, 60, 80], ["0", "20", "40", "60", "80"],
            "覆盖率 (%)", True, True,
        ),
        (
            "f", edges_f, f_r1_a, f_r1_b, f_r2_a, f_r2_b,
            r"$P = 1 \times 10^{-8}$", r"$P = 7 \times 10^{-59}$",
            (0.08, 0.05, 0.13, 0.15, 0.08, 0.27),
            (0.07, 0.04, 0.12, 0.15, 0.08, 0.26),
            (0, 1), [0, 0.5, 1.0], ["0", "0.5", "1.0"],
            "稀疏度", True, True,
        ),
    ]

    for idx, spec in enumerate(panel_specs):
        (
            letter, edges, r1_a, r1_b, r2_a, r2_b,
            p1, p2, s1, s2, xlim, xticks, xticklabels,
            xlabel, log_y, show_ylabels,
        ) = spec

        for row_idx, (y0, h, ha, hb, ptxt, summ) in enumerate((
            (row1_y0, row1_h, r1_a, r1_b, p1, s1),
            (row2_y0, row2_h, r2_a, r2_b, p2, s2),
        )):
            ax = fig.add_axes([hist_x0[idx], y0, hist_w[idx], h])
            ybase = 0.001 if log_y else 0.0
            _draw_overlap_hist(ax, edges, ha, hb, colors, ybase=ybase, log_y=log_y, edge_lw=0.42)
            ax.set_xlim(*xlim)
            ax.set_xticks(xticks)
            ax.set_xticklabels(xticklabels, fontsize=7.8)
            ax.xaxis.set_minor_locator(mticker.NullLocator())

            if log_y:
                _configure_log_y(ax, show_labels=show_ylabels, y_min=0.001, y_max=10**(233/[77.5,86.2,1,81.5,77.5,81.5][idx]-3))
            else:
                ax.set_ylim(0.0, 0.50)
                ax.set_yticks([0.0, 0.25, 0.50])
                ax.set_yticklabels(["0", "0.25", "0.50"], fontsize=7.8)
                ax.yaxis.set_minor_locator(mticker.NullLocator())

            if idx == 0:
                ax.set_ylabel("概率", fontsize=9.0, labelpad=3.5)

            ax.set_xlabel(xlabel, fontsize=9.0, labelpad=3.2, linespacing=1.18)

            # P-value text positioned cleanly inside upper area
            p_x = [[.71,.71,.46,.85,.74,.75],[.61,.67,.46,.90,.72,.70]][row_idx][idx]
            p_y = .94 if idx==3 else .89
            ax.text(
                p_x, p_y, ptxt,
                transform=ax.transAxes,
                ha="center", va="center",
                fontsize=9.7,
                color="#111111",
                zorder=8,
            )

            # Median dot + IQR horizontal bar above axes
            _draw_top_summary(ax, *summ, colors)
            _style_axis(ax, spine_lw=0.75)

            # Bold lowercase panel label ONLY on row 1
            if row_idx == 0:
                lx = hist_x0[idx] - ([100,61,66,61,61,60][idx]/2161)
                fig.text(
                    lx,
                    row1_y0 + row1_h + 0.018,
                    letter,
                    fontsize=12.4,
                    fontweight="bold",
                    ha="left",
                    va="bottom",
                    color="#111111",
                )

    # ------------------------------------------------------------------
    # Row 3: 5 paired box-and-line panels (g–k)
    # ------------------------------------------------------------------
    b_x0 = np.array([115,545,972,1402,1856])/2161
    b_w = 308/2161
    b_y0, b_h = 80/1325, 290/1325

    # (whisk_low, q25, median, mean, q75, whisk_high)
    g_b = [
        (1.0, 1.0, 1.0, 1.05, 1.15, 1.8),
        (1.0, 1.0, 1.0, 1.15, 1.25, 2.1),
        (1.0, 1.0, 2.0, 3.1, 4.0, 6.8),
        (1.0, 1.0, 2.0, 3.2, 4.2, 7.8),
        (1.0, 2.0, 3.0, 4.6, 7.0, 10.0),
    ]
    g_a = [
        (1.0, 1.0, 1.0, 1.12, 1.08, 1.9),
        (1.0, 1.0, 1.0, 1.15, 1.10, 2.0),
        (1.0, 1.0, 1.0, 1.34, 2.05, 2.05),
        (1.0, 1.0, 1.0, 1.33, 1.25, 2.0),
        (1.0, 1.0, 1.0, 1.55, 2.05, 3.0),
    ]

    h_b = [
        (0.7, 0.75, 1.4, 1.45, 2.15, 2.45),
        (0.8, 1.8, 2.4, 3.0, 3.8, 5.4),
        (2, 2.8, 4.3, 4.7, 6, 7.85),
        (2, 2.8, 4.1, 4.6, 5.7, 7.7),
        (2.2, 3.05, 4.5, 5.3, 6.6, 9.2),
    ]
    h_a = [
        (0.4, 0.7, 1.0, 1.2, 1.6, 2.2),
        (0.9, 2.1, 2.8, 3.5, 4.7, 6.4),
        (2.7, 3.4, 4.35, 4.9, 6.15, 7.85),
        (2.2, 2.75, 4.05, 4.6, 5.8, 7.7),
        (2.7, 3.4, 4.3, 4.5, 5.5, 6.4),
    ]

    i_b = [
        (12, 22, 40, 39, 53, 68),
        (6, 12, 22, 26, 37, 61),
        (3, 6, 7.5, 12, 13, 27),
        (2, 4.5, 5.5, 9.5, 11, 24),
        (2, 4, 8.5, 14, 18.5, 35),
    ]
    i_a = [
        (14, 17, 21, 32, 40, 80),
        (6, 12, 20, 25, 37, 51),
        (2.5, 3.5, 5.0, 7.0, 8.5, 18),
        (1.5, 2.5, 3.5, 4.2, 5.0, 10),
        (2.0, 2.8, 4.0, 4.8, 6.0, 11),
    ]

    j_b = [
        (34, 37, 42, 41, 45, 46),
        (62, 63, 64, 64, 65, 65),
        (58, 58, 62, 65, 67, 67),
        (60, 67, 77, 76, 80, 80),
        (50, 68, 90, 84, 95, 99),
    ]
    j_a = [
        (30, 31, 31.5, 31.5, 32, 33),
        (18.5, 19.3, 20, 20, 20.8, 21.5),
        (60, 61, 61.5, 61.5, 62, 63),
        (51, 51, 52, 52, 53, 53),
        (83, 83, 84, 84, 85, 85),
    ]

    k_b = [
        (69, 87, 100, 87, 100, 100),
        (76, 77, 78, 78, 79, 80),
        (38, 38, 42, 44, 46, 46),
        (17, 24, 38, 36, 50, 54),
        (5, 9, 17, 17, 24, 31),
    ]
    k_a = [
        (82, 82, 83, 83, 84, 84),
        (83, 83, 84, 84, 85, 85),
        (72, 72, 73, 73, 74, 74),
        (64, 67, 72, 75, 81, 86),
        (64, 64, 65, 65, 66, 66),
    ]

    bottom_specs = [
        ("g", g_b, g_a, (0.0, 10.0), [1, 5, 10], "单向响应区数量"),
        ("h", h_b, h_a, (0.0, 10.0), [0, 5, 10], "响应区尺度 (m)"),
        ("i", i_b, i_a, (0.0, 80.0), [0, 20, 40, 60, 80], "覆盖率 (%)"),
        ("j", j_b, j_a, (0.0, 100.0), [0, 100], "有效节点占比 (%)"),
        ("k", k_b, k_a, (0.0, 100.0), [0, 100], "单响应区分布\n占比 (%)"),
    ]

    for idx, (letter, db, da, ylim, yticks, ylabel) in enumerate(bottom_specs):
        ax = fig.add_axes([b_x0[idx], b_y0, b_w, b_h])
        _draw_paired_boxline(ax, db, da, colors, ylim, yticks, ylabel)
        fig.text(
            b_x0[idx] - 0.052,
            b_y0 + b_h + 0.012,
            letter,
            fontsize=12.4,
            fontweight="bold",
            ha="left",
            va="bottom",
            color="#111111",
        )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.012, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    build_figure(out_png)


if __name__ == "__main__":
    main()

