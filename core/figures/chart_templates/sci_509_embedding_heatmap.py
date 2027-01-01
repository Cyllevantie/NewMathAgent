# -*- coding: utf-8 -*-
"""d00509: 复合系统信号组分演化与迁移轨迹综合面板 (1:1 纯代码复刻, 术语脱敏与中文化)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
from matplotlib.gridspec import GridSpec
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["axes.linewidth"] = 0.75
plt.rcParams["xtick.major.width"] = 0.75
plt.rcParams["ytick.major.width"] = 0.75


def _hex_list_extended(base_pal, n):
    """Extend a short discrete palette cleanly to n distinct colors."""
    if len(base_pal) >= n:
        return list(base_pal[:n])
    out = list(base_pal)
    cmap = plt.get_cmap(os.environ.get("NMA_FIG_CMAP", "").strip() or "turbo")
    extra_needed = n - len(out)
    for k in range(extra_needed):
        t = (k + 0.5) / max(extra_needed, 1)
        out.append(mcolors.to_hex(cmap(t)))
    return out


def _get_colors():
    pal_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    # Exact reference-matched default palette
    stack_colors_default = [
        "#1E78B4",  # 其他
        "#E31A1C",  # 分量 A1
        "#33A02C",  # 分量 B1
        "#1D3F9E",  # 分量 C1
        "#F58231",  # 分量 D1
        "#5E544C",  # 分量 E1
        "#F7DE3A",  # 分量 F1
        "#70B3D1",  # 分量 G1
        "#F06292",  # 分量 H1
        "#48A999",  # 分量 J1
        "#A58BB1",  # 分量 K1
        "#F4A582",  # 分量 L1
        "#9A9A2B",  # 分量 M1
        "#A6A8AB",  # 分量 N1
        "#9B4DB8",  # 分量 P1
        "#C51B8A",  # 分量 Q1
        "#4A3599",  # 分量 R1
        "#2E1A75",  # 分量 S1
    ]
    c_nr_default = "#ED6F67"       # 未响应组 / 参考源 (coral)
    c_r_default = "#1ABDC1"        # 响应组 / 共享 (teal)
    c_neither_default = "#749055"  # 均非 (olive)
    c_patient_default = "#A58BB1"  # 本单元 (purple)

    unit_colors_default = [
        "#8B1A1A",  # 单元 1
        "#2CA02C",  # 单元 11
        "#D62728",  # 单元 13
        "#F59E0B",  # 单元 3
        "#6366F1",  # 单元 4
        "#4F81BD",  # 单元 6
        "#ED6F67",  # 单元 7
        "#70B3D1",  # 单元 8
    ]
    tp_line_default = {
        "0 周": "#8B6914",
        "2 周": "#6A1B9A",
        "4 周": "#1E3A8A",
        "参考源": "#D97745",
    }
    volc_default = {
        "ns": "#7F8488",
        "fc": "#74B878",
        "pval": "#7D8B9A",
        "both": "#ED6F67",
    }

    if pal_override:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = _hex_list_extended(pal, 8)
        stack_colors = _hex_list_extended(pal, 18)
        # Ensure index 0 (dominant "Other" bar) visually shifts dramatically
        if mcolors.to_hex(stack_colors[0]).lower() == "#1e78b4":
            stack_colors = list(reversed(stack_colors))
        c_nr = pal[0]
        c_r = pal[1]
        c_neither = pal[2]
        c_patient = pal[3]
        unit_colors = [pal[i % len(pal)] for i in range(8)]
        tp_keys = ["0 周", "2 周", "4 周", "参考源"]
        tp_line = {k: pal[(i + 4) % len(pal)] for i, k in enumerate(tp_keys)}
        volc = {
            "ns": "#8C9296",
            "fc": pal[2],
            "pval": pal[3],
            "both": pal[0],
        }
    else:
        stack_colors = stack_colors_default
        c_nr = c_nr_default
        c_r = c_r_default
        c_neither = c_neither_default
        c_patient = c_patient_default
        unit_colors = unit_colors_default
        tp_line = tp_line_default
        volc = volc_default

    if cmap_name:
        hm_cmap = plt.get_cmap(cmap_name)
    else:
        hm_cmap = mcolors.LinearSegmentedColormap.from_list(
            "ref_div", ["#1D1B84", "#4A5BB0", "#D9D9E0", "#E88B84", "#D62728"], N=256
        )

    return {
        "stack": stack_colors,
        "nr": c_nr,
        "r": c_r,
        "neither": c_neither,
        "patient": c_patient,
        "units": unit_colors,
        "tp_line": tp_line,
        "volc": volc,
        "hm_cmap": hm_cmap,
    }


def _gen_panel_a_data(rng):
    """Build 10 facets totaling 32 stacked composition bars matching reference."""
    # Exact labels matching reference bar counts per facet
    facets = [
        ("1-R", ["0 周", "2 周", "4 周", "参考源"]),
        ("11-R", ["0 周", "4 周"]),
        ("12-NR", ["4 周"]),
        ("13-R", ["0 周", "4 周"]),
        ("3-R", ["0 周", "2 周", "4 周", "参考源"]),
        ("4-R", ["0 周", "2 周", "4 周", "参考源"]),
        ("5-NR", ["2 周", "4 周", "参考源"]),
        ("6-R", ["0 周", "2 周", "4 周", "参考源"]),
        ("7-R", ["0 周", "2 周", "4 周", "参考源"]),
        ("8-R", ["0 周", "2 周", "4 周", "参考源"]),
    ]

    # Hand-tuned realistic composition vectors (18 categories, index 0 = Other)
    # Order matches legend top->bottom; bars stack bottom->top (so reverse for plotting)
    def make_bar(other, a1=0.0, b1=0.0, c1=0.0, d1=0.0, e1=0.0, f1=0.0, g1=0.0,
                 h1=0.0, j1=0.0, k1=0.0, l1=0.0, m1=0.0, n1=0.0, p1=0.0, q1=0.0,
                 r1=0.0, s1=0.0):
        vec = np.array([other, a1, b1, c1, d1, e1, f1, g1, h1, j1, k1, l1, m1, n1, p1, q1, r1, s1], dtype=float)
        # Fill minor jitter so bars look naturally dense
        rem = 100.0 - vec.sum()
        if rem > 0:
            vec[0] += rem
        elif rem < 0:
            vec = vec / vec.sum() * 100.0
        return vec

    data = {
        "1-R": [
            make_bar(66, a1=1, d1=11, e1=1, f1=7, g1=1, j1=3, k1=6, m1=2, s1=1, r1=1),
            make_bar(79, a1=5, f1=4, g1=1, l1=3, n1=4, p1=2, s1=1, m1=1),
            make_bar(78, a1=5, f1=4, l1=4, n1=3, m1=2, p1=2, s1=1, q1=1),
            make_bar(68, a1=8, b1=4, d1=2, f1=3, h1=2, j1=2, k1=3, l1=2, m1=3, p1=1, r1=1, s1=1),
        ],
        "11-R": [
            make_bar(76, a1=7, d1=2, f1=4, g1=1, j1=3, l1=1, m1=2, p1=2, q1=1, r1=1),
            make_bar(79, a1=5, f1=4, j1=2, l1=2, m1=3, p1=2, r1=1, s1=2),
        ],
        "12-NR": [
            make_bar(75, a1=11, f1=2, j1=2, k1=2, m1=3, p1=2, r1=2, s1=1),
        ],
        "13-R": [
            make_bar(86, a1=3, b1=1, f1=3, g1=1, j1=1, k1=1, m1=1, e1=2, s1=1),
            make_bar(72, a1=6, b1=1, d1=2, f1=4, h1=2, j1=2, k1=2, l1=2, m1=3, p1=1, q1=1, r1=1, s1=1),
        ],
        "3-R": [
            make_bar(76, a1=6, d1=3, f1=4, g1=2, j1=2, k1=2, l1=1, m1=2, r1=1, s1=1),
            make_bar(75, a1=5, d1=3, f1=5, h1=1, j1=2, k1=3, m1=2, p1=2, r1=1, s1=1),
            make_bar(66, a1=11, b1=3, d1=2, f1=3, g1=2, j1=3, k1=3, l1=2, m1=2, p1=1, r1=1, s1=1),
            make_bar(55, a1=7, b1=3, c1=1, d1=4, f1=2, g1=2, h1=3, j1=5, k1=4, l1=4, m1=2, n1=2, p1=2, q1=2, r1=1, s1=1),
        ],
        "4-R": [
            make_bar(66, e1=6, f1=1, j1=3, k1=15, l1=2, m1=2, n1=1, p1=2, r1=1, s1=1),
            make_bar(87, a1=2, f1=3, j1=1, k1=2, l1=1, m1=2, r1=1, s1=1),
            make_bar(74, a1=5, d1=2, f1=3, h1=2, j1=2, k1=4, l1=2, m1=2, p1=1, q1=1, r1=1, s1=1),
            make_bar(62, a1=7, b1=2, c1=2, d1=3, e1=1, f1=3, g1=2, h1=2, j1=3, k1=4, l1=2, m1=2, p1=2, q1=1, r1=1, s1=1),
        ],
        "5-NR": [
            make_bar(87, a1=4, f1=2, g1=1, k1=2, m1=2, r1=1, s1=1),
            make_bar(68, a1=9, b1=1, d1=3, f1=2, h1=2, j1=3, k1=4, l1=2, m1=2, p1=2, r1=1, s1=1),
            make_bar(69, a1=8, b1=3, c1=2, d1=2, f1=3, h1=2, j1=2, k1=3, l1=1, m1=2, p1=1, q1=1, s1=1),
        ],
        "6-R": [
            make_bar(77, a1=3, d1=2, f1=4, g1=2, j1=4, k1=2, m1=1, p1=2, r1=2, s1=1),
            make_bar(82, a1=4, f1=5, g1=2, j1=2, k1=2, m1=1, s1=2),
            make_bar(71, a1=10, b1=2, f1=4, g1=2, j1=3, k1=3, l1=2, m1=1, p1=1, r1=1),
            make_bar(72, a1=7, b1=3, c1=2, d1=2, f1=3, h1=2, j1=2, k1=2, l1=2, m1=1, p1=1, r1=1),
        ],
        "7-R": [
            make_bar(77, a1=4, d1=2, f1=5, g1=2, j1=2, k1=3, l1=1, m1=2, p1=1, r1=1),
            make_bar(79, a1=4, d1=2, f1=4, g1=1, j1=2, k1=2, l1=2, m1=1, p1=1, r1=1, s1=1),
            make_bar(68, a1=9, b1=2, d1=3, f1=3, h1=2, j1=3, k1=3, l1=2, m1=2, p1=1, r1=1, s1=1),
            make_bar(55, a1=11, b1=3, c1=1, d1=3, e1=1, f1=3, g1=2, h1=2, j1=3, k1=4, l1=2, m1=3, p1=2, q1=2, r1=1, s1=2),
        ],
        "8-R": [
            make_bar(73, a1=5, d1=2, f1=4, g1=2, j1=3, k1=4, l1=1, m1=2, p1=1, q1=1, r1=1, s1=1),
            make_bar(67, a1=11, b1=2, d1=3, f1=3, h1=2, j1=3, k1=3, l1=1, m1=2, p1=1, r1=1, s1=1),
            make_bar(74, a1=5, d1=3, f1=3, g1=2, j1=2, k1=3, l1=2, m1=2, p1=1, q1=1, r1=1, s1=1),
            make_bar(69, a1=7, b1=3, c1=1, d1=2, f1=3, h1=2, j1=3, k1=3, l1=2, m1=2, p1=1, r1=1, s1=1),
        ],
    }

    # Add tiny organic perturbation to non-zero minor entries
    for k in data:
        for i in range(len(data[k])):
            v = data[k][i].copy()
            v[1:] = np.maximum(0.0, v[1:] + rng.uniform(-0.15, 0.15, size=17) * (v[1:] > 0))
            v[0] = max(0.0, 100.0 - v[1:].sum())
            data[k][i] = v

    comp_labels = [
        "其他", "分量 A1", "分量 B1", "分量 C1", "分量 D1", "分量 E1",
        "分量 F1", "分量 G1", "分量 H1", "分量 J1", "分量 K1", "分量 L1",
        "分量 M1", "分量 N1", "分量 P1", "分量 Q1", "分量 R1", "分量 S1",
    ]
    return facets, data, comp_labels


def _draw_styled_boxplot(ax, pos, vals, color, width=0.48, lw=1.6, alpha_pts=0.55,
                         show_points=True, zorder=3):
    bp = ax.boxplot(
        [vals],
        positions=[pos],
        widths=width,
        patch_artist=True,
        showfliers=False,
        zorder=zorder,
        boxprops=dict(facecolor="#FFFFFF", edgecolor=color, linewidth=lw),
        whiskerprops=dict(color=color, linewidth=lw),
        capprops=dict(color=color, linewidth=lw),
        medianprops=dict(color=color, linewidth=lw * 1.15),
    )
    if show_points:
        ax.scatter(
            np.full(len(vals), pos), vals,
            s=18, facecolors=color, edgecolors=color, alpha=alpha_pts,
            linewidths=0.6, zorder=zorder + 1,
        )
    return bp


def main():
    out_png = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20250509)
    C = _get_colors()

    # Exact aspect ratio tuned so bbox_inches="tight" renders ~0.760 AR
    fig = plt.figure(figsize=(14.4, 20.1), facecolor="#FFFFFF")

    # =========================================================================
    # PANEL A: 10-facet 100% stacked bar charts (top full width)
    # =========================================================================
    facets, panel_a_data, comp_labels = _gen_panel_a_data(rng)
    bar_counts = [len(tps) for _, tps in facets]
    total_bars = sum(bar_counts)

    ax_a_left = 0.055
    ax_a_right = 0.815
    ax_a_bottom = 0.844
    ax_a_top = 0.960
    facet_gap = 0.0085
    usable_w = (ax_a_right - ax_a_left) - facet_gap * (len(facets) - 1)

    fig.text(0.012, 0.996, "A", fontsize=19, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(ax_a_left, 0.996, "组分相对占比 (%)", fontsize=11.0, ha="left", va="top", color="#222222")

    cur_x = ax_a_left
    for f_idx, (fname, tps) in enumerate(facets):
        w = usable_w * (len(tps) / total_bars)
        ax = fig.add_axes([cur_x, ax_a_bottom, w, ax_a_top - ax_a_bottom])
        bars = panel_a_data[fname]
        xs = np.arange(len(tps))

        # Stack from bottom (index 17) to top (index 0 = Other)
        bottom = np.zeros(len(tps))
        for c_idx in range(17, -1, -1):
            heights = np.array([b[c_idx] for b in bars])
            ax.bar(
                xs, heights, bottom=bottom, width=0.82,
                color=C["stack"][c_idx], edgecolor="none", linewidth=0.0,
            )
            bottom += heights

        ax.set_ylim(0, 102)
        ax.set_xlim(-0.55, len(tps) - 0.45)
        ax.set_xticks(xs)
        ax.set_xticklabels(tps, rotation=90, fontsize=8.8, color="#222222")
        ax.tick_params(axis="x", length=2.5, pad=2.5, color="#666666")

        if f_idx == 0:
            ax.set_yticks([0, 25, 50, 75, 100])
            ax.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=9.0, color="#222222")
            ax.set_ylabel("相对占比 %", fontsize=10.5, labelpad=4, color="#111111")
            ax.tick_params(axis="y", length=3.0, pad=3.0)
        else:
            ax.set_yticks([])
            ax.spines["left"].set_visible(False)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_color("#999999")
        if f_idx == 0:
            ax.spines["left"].set_color("#666666")

        # Facet header grey box
        hdr_h = 0.014
        rect = mpatches.FancyBboxPatch(
            (cur_x, ax_a_top + 0.002), w, hdr_h,
            boxstyle="square,pad=0", transform=fig.transFigure,
            facecolor="#D4D9DC", edgecolor="none", clip_on=False,
        )
        fig.patches.append(rect)
        fig.text(
            cur_x + w / 2.0, ax_a_top + 0.002 + hdr_h / 2.0, fname,
            fontsize=8.3, ha="center", va="center", color="#222222",
        )
        cur_x += w + facet_gap

    # Panel A right-side vertical legend (18 items)
    ax_leg_a = fig.add_axes([0.822, 0.818, 0.145, 0.162])
    ax_leg_a.axis("off")
    handles_a = [
        mpatches.Patch(facecolor=C["stack"][i], edgecolor="none", label=comp_labels[i])
        for i in range(18)
    ]
    leg_a = ax_leg_a.legend(
        handles=handles_a, loc="upper left", frameon=False,
        fontsize=8.3, handlelength=1.15, handleheight=0.95,
        labelspacing=0.22, borderpad=0.1, handletextpad=0.5,
    )
    for txt in leg_a.get_texts():
        txt.set_color("#222222")

    # =========================================================================
    # PANEL B: Inverse diversity paired boxplots (middle-upper left)
    # =========================================================================
    fig.text(0.012, 0.800, "B", fontsize=19, fontweight="bold", ha="left", va="top", color="#111111")

    ax_b_nr = fig.add_axes([0.055, 0.578, 0.215, 0.202])
    ax_b_r = fig.add_axes([0.278, 0.578, 0.245, 0.202], sharey=ax_b_nr)

    # Non-Responder data
    nr_2w = np.array([22.2])
    nr_4w = np.array([4.1, 8.7, 13.4, 18.0, 22.6])
    nr_ref = np.array([16.5])
    ax_b_nr.plot([0, 1], [22.2, 22.6], color=C["nr"], lw=1.7, zorder=2)
    _draw_styled_boxplot(ax_b_nr, 0, nr_2w, C["nr"], width=0.26, lw=1.7)
    _draw_styled_boxplot(ax_b_nr, 1, nr_4w, C["nr"], width=0.26, lw=1.7)
    _draw_styled_boxplot(ax_b_nr, 2, nr_ref, C["nr"], width=0.26, lw=1.7)
    ax_b_nr.set_xlim(-0.52, 2.52)
    ax_b_nr.set_ylim(2.7, 28.1)
    ax_b_nr.set_xticks([0, 1, 2])
    ax_b_nr.set_xticklabels(["2 周", "4 周", "参考源"], fontsize=9.8, color="#222222")
    ax_b_nr.set_yticks([5, 10, 15, 20, 25])
    ax_b_nr.set_yticklabels(["5", "10", "15", "20", "25"], fontsize=9.5, color="#222222")
    ax_b_nr.set_ylabel("逆离散指数", fontsize=11.0, labelpad=6, color="#111111")
    for sp in ["top", "right", "bottom", "left"]:
        ax_b_nr.spines[sp].set_color("#555555")
        ax_b_nr.spines[sp].set_linewidth(0.85)
    ax_b_nr.spines["right"].set_visible(False)
    ax_b_nr.spines["top"].set_visible(False)

    # Responder paired trajectories (7 units)
    r_trajs = [
        (0, 23.6, 2, 25.2),
        (0, 18.6, 1, 16.5),
        (1, 16.5, 2, 20.6),
        (0, 11.4, 1, 8.7),
        (1, 8.7, 2, 4.4),
        (0, 9.8, 1, 16.2),
        (1, 16.2, 2, 12.6),
        (0, 5.2, 1, 15.8),
        (1, 15.8, 2, 22.8),
        (0, 3.8, 1, 11.2),
        (1, 11.2, 2, 21.8),
        (0, 3.9, 1, 4.7),
        (1, 4.7, 2, 8.3),
        (0, 3.9, 2, 7.6),
    ]
    for x0, y0, x1, y1 in r_trajs:
        ax_b_r.plot([x0, x1], [y0, y1], color=C["r"], lw=1.65, alpha=0.88, zorder=2)

    r_0w = np.array([3.8, 3.9, 5.2, 9.8, 11.4, 13.8, 18.6, 23.6])
    r_2w = np.array([4.7, 4.9, 8.7, 11.2, 15.8, 16.5, 17.2])
    r_4w = np.array([4.4, 7.6, 8.3, 12.6, 16.2, 20.6, 21.8, 22.8, 25.2])
    r_ref = np.array([15.5, 16.0, 17.2, 18.5, 18.8])
    _draw_styled_boxplot(ax_b_r, 0, r_0w, C["r"], width=0.34, lw=1.65)
    _draw_styled_boxplot(ax_b_r, 1, r_2w, C["r"], width=0.34, lw=1.65)
    _draw_styled_boxplot(ax_b_r, 2, r_4w, C["r"], width=0.34, lw=1.65)
    _draw_styled_boxplot(ax_b_r, 3, r_ref, C["r"], width=0.34, lw=1.65)

    # W0/W4 Wilcoxon bar
    ax_b_r.plot([0, 2], [27.0, 27.0], color="#111111", lw=1.8, zorder=5)
    ax_b_r.text(1.0, 26.62, "W0/W4 秩和检验, p = 0.28", fontsize=7.6,
                ha="center", va="top", color="#111111")

    ax_b_r.set_xlim(-0.52, 3.52)
    ax_b_r.set_xticks([0, 1, 2, 3])
    ax_b_r.set_xticklabels(["0 周", "2 周", "4 周", "参考源"], fontsize=9.8, color="#222222")
    ax_b_r.tick_params(axis="y", left=False, labelleft=False)
    for sp in ["top", "right", "left"]:
        ax_b_r.spines[sp].set_visible(False)
    ax_b_r.spines["bottom"].set_color("#555555")
    ax_b_r.spines["bottom"].set_linewidth(0.85)

    # Colored facet title banners above Panel B
    for x0, w, label, col in [
        (0.055, 0.215, "未响应组", C["nr"]),
        (0.278, 0.245, "响应组", C["r"]),
    ]:
        hdr = mpatches.Rectangle(
            (x0, 0.783), w, 0.0175, transform=fig.transFigure,
            facecolor="#FFFFFF", edgecolor=col, linewidth=1.8, clip_on=False,
        )
        fig.patches.append(hdr)
        fig.text(x0 + w / 2.0, 0.7917, label, fontsize=10.5, ha="center", va="center",
                 color=col, fontweight="bold")

    fig.text(0.288, 0.553, "时间点", fontsize=10.5, ha="center", va="top", color="#111111")

    # Right legend for Panel B
    ax_leg_b = fig.add_axes([0.526, 0.630, 0.105, 0.080])
    ax_leg_b.axis("off")
    for idx, (lab, col) in enumerate([("未响应组", C["nr"]), ("响应组", C["r"])]):
        y = 0.72 - idx * 0.42
        ax_leg_b.add_patch(mpatches.Rectangle(
            (0.06, y - 0.10), 0.18, 0.20, facecolor="#FFFFFF", edgecolor=col, lw=1.6
        ))
        ax_leg_b.plot([0.06, 0.24], [y, y], color=col, lw=1.6)
        ax_leg_b.plot([0.15, 0.15], [y + 0.10, y + 0.17], color=col, lw=1.2)
        ax_leg_b.plot([0.15, 0.15], [y - 0.17, y - 0.10], color=col, lw=1.2)
        ax_leg_b.text(0.32, y, lab, fontsize=9.8, va="center", ha="left", color="#222222")
    fig.text(0.530, 0.596, "Kruskal-Wallis,\np = 0.19", fontsize=8.8,
             ha="left", va="center", color="#222222")

    # =========================================================================
    # PANEL C: Dual PCoA Bray-Curtis trajectory plots (middle-lower left)
    # =========================================================================
    fig.text(0.012, 0.534, "C", fontsize=19, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.285, 0.530, "主坐标分析：干预后 Bray-Curtis 距离", fontsize=12.0,
             ha="center", va="top", color="#111111")

    ax_c1 = fig.add_axes([0.055, 0.365, 0.210, 0.146])
    ax_c2 = fig.add_axes([0.305, 0.365, 0.210, 0.146])

    tp_markers = {"0 周": "o", "2 周": "s", "4 周": "^", "参考源": "D"}
    tp_names = ["0 周", "2 周", "4 周", "参考源"]
    unit_names = ["单元 1", "单元 11", "单元 13", "单元 3", "单元 4", "单元 6", "单元 7", "单元 8"]

    # Panel C1 (2-week PCoA, spider lines to centroid of each timepoint)
    c1_centroids = {
        "0 周": np.array([0.02, -0.05]),
        "2 周": np.array([-0.04, 0.03]),
        "4 周": np.array([0.08, 0.01]),
        "参考源": np.array([0.16, 0.12]),
    }
    c1_pts = []
    for u_i, uname in enumerate(unit_names):
        for tp in ["0 周", "4 周", "参考源"]:
            if tp == "参考源" and u_i in (1, 2):
                continue
            base = c1_centroids[tp]
            offset = rng.normal(0.0, [0.16, 0.11])
            pt = base + offset
            # Spread nicely within plot limits
            pt[0] = np.clip(pt[0], -0.44, 0.36)
            pt[1] = np.clip(pt[1], -0.34, 0.29)
            c1_pts.append((u_i, tp, pt))
            ax_c1.plot([base[0], pt[0]], [base[1], pt[1]], color=C["tp_line"][tp], lw=1.05, alpha=0.85, zorder=2)
            ax_c1.scatter(pt[0], pt[1], marker=tp_markers[tp], s=36,
                          color=C["units"][u_i], edgecolors="none", zorder=4)

    ax_c1.text(0.04, 0.94, "p = 0.9487", transform=ax_c1.transAxes, fontsize=9.5,
               ha="left", va="top", color="#111111")
    ax_c1.set_xlim(-0.48, 0.40)
    ax_c1.set_ylim(-0.37, 0.32)
    ax_c1.set_xticks([-0.25, 0.00, 0.25])
    ax_c1.set_yticks([-0.2, 0.0, 0.2])
    ax_c1.set_xlabel("PCoA1 (19.17%)", fontsize=10.0, color="#111111", labelpad=3)
    ax_c1.set_ylabel("PCoA2 (15.7%)", fontsize=10.0, color="#111111", labelpad=3)
    ax_c1.tick_params(labelsize=8.2, colors="#222222")
    ax_c1.spines["top"].set_visible(False)
    ax_c1.spines["right"].set_visible(False)

    # Panel C2 (4-week PCoA, significant separation p=0.0349)
    c2_centroids = {
        "0 周": np.array([-0.14, 0.08]),
        "2 周": np.array([-0.18, -0.04]),
        "4 周": np.array([-0.03, -0.05]),
        "参考源": np.array([0.28, 0.05]),
    }
    for u_i, uname in enumerate(unit_names):
        for tp in ["0 周", "2 周", "4 周", "参考源"]:
            if tp == "参考源" and u_i in (1, 2):
                continue
            if tp == "2 周" and u_i in (1, 2):
                continue
            base = c2_centroids[tp]
            spread = [0.06, 0.14] if tp == "参考源" else [0.16, 0.15]
            pt = base + rng.normal(0.0, spread)
            pt[0] = np.clip(pt[0], -0.44, 0.39)
            pt[1] = np.clip(pt[1], -0.35, 0.33)
            ax_c2.plot([base[0], pt[0]], [base[1], pt[1]], color=C["tp_line"][tp], lw=1.05, alpha=0.85, zorder=2)
            ax_c2.scatter(pt[0], pt[1], marker=tp_markers[tp], s=36,
                          color=C["units"][u_i], edgecolors="none", zorder=4)

    ax_c2.text(0.04, 0.94, "p = 0.0349", transform=ax_c2.transAxes, fontsize=9.5,
               ha="left", va="top", color="#111111")
    ax_c2.set_xlim(-0.47, 0.42)
    ax_c2.set_ylim(-0.37, 0.36)
    ax_c2.set_xticks([-0.4, -0.2, 0.0, 0.2])
    ax_c2.set_yticks([-0.2, 0.0, 0.2])
    ax_c2.set_xlabel("PCoA1 (18.76%)", fontsize=10.0, color="#111111", labelpad=3)
    ax_c2.set_ylabel("PCoA2 (12.22%)", fontsize=10.0, color="#111111", labelpad=3)
    ax_c2.tick_params(labelsize=8.2, colors="#222222")
    ax_c2.spines["top"].set_visible(False)
    ax_c2.spines["right"].set_visible(False)

    # Panel C combined legend (right of C2)
    ax_leg_c = fig.add_axes([0.528, 0.365, 0.112, 0.150])
    ax_leg_c.axis("off")
    ax_leg_c.text(0.02, 0.97, "时间点", fontsize=9.2, color="#111111", va="top", fontweight="bold")
    for idx, tp in enumerate(tp_names):
        y = 0.85 - idx * 0.105
        ax_leg_c.scatter([0.10], [y], marker=tp_markers[tp], s=32, color="#222222", zorder=3)
        ax_leg_c.text(0.24, y, tp, fontsize=8.3, va="center", color="#222222")
        ax_leg_c.plot([0.62, 0.85], [y, y], color=C["tp_line"][tp], lw=1.4)

    ax_leg_c.text(0.02, 0.45, "单元", fontsize=9.2, color="#111111", va="top", fontweight="bold")
    for idx, uname in enumerate(unit_names):
        y = 0.36 - idx * 0.049
        ax_leg_c.scatter([0.10], [y], marker="o", s=26, color=C["units"][idx], zorder=3)
        ax_leg_c.text(0.24, y, uname, fontsize=7.9, va="center", color="#222222")

    # =========================================================================
    # PANEL D: Two stacked volcano plots (middle right)
    # =========================================================================
    fig.text(0.642, 0.800, "D", fontsize=19, fontweight="bold", ha="left", va="top", color="#111111")

    # Legend shared above top volcano
    ax_leg_d = fig.add_axes([0.665, 0.774, 0.315, 0.024])
    ax_leg_d.axis("off")
    d_leg_items = [
        (0.00, "无显著", C["volc"]["ns"]),
        (0.19, r"$\mathrm{Log}_2\ \mathrm{FC}$", C["volc"]["fc"]),
        (0.43, r"$p$ 值", C["volc"]["pval"]),
        (0.59, r"$p$ 值与 $\mathrm{Log}_2\ \mathrm{FC}$", C["volc"]["both"]),
    ]
    for x_pos, lab, col in d_leg_items:
        ax_leg_d.scatter([x_pos + 0.015], [0.5], s=32, color=col, edgecolors="none")
        ax_leg_d.text(x_pos + 0.046, 0.5, lab, fontsize=8.2, va="center", ha="left", color="#222222")

    def draw_volcano(ax, pts_x, pts_y, labels, right_tag, xticks, yticks, xlim, ylim):
        ax.axvline(-2.0, color="#666666", ls="--", lw=0.9, zorder=1)
        ax.axvline(2.0, color="#666666", ls="--", lw=0.9, zorder=1)
        ax.axhline(1.301, color="#666666", ls="--", lw=0.9, zorder=1)

        colors_pt = []
        for xv, yv in zip(pts_x, pts_y):
            sig_fc = abs(xv) >= 2.0
            sig_p = yv >= 1.301
            if sig_fc and sig_p:
                colors_pt.append(C["volc"]["both"])
            elif sig_fc:
                colors_pt.append(C["volc"]["fc"])
            elif sig_p:
                colors_pt.append(C["volc"]["pval"])
            else:
                colors_pt.append(C["volc"]["ns"])

        ax.scatter(pts_x, pts_y, s=12, c=colors_pt, alpha=0.88, edgecolors="none", zorder=3)

        # Callout labels positioned cleanly with zero overlap
        for tx, ty, lx, ly, txt, ha in labels:
            ax.annotate(
                txt, xy=(tx, ty), xytext=(lx, ly),
                fontsize=7.3, style="italic", color="#111111",
                ha=ha, va="center",
                arrowprops=dict(arrowstyle="-", color="#777777", lw=0.55, shrinkA=1, shrinkB=2),
                zorder=5,
            )

        ax.set_xlim(*xlim)
        ax.set_ylim(*ylim)
        ax.set_xticks(xticks)
        ax.set_yticks(yticks)
        ax.set_xlabel(r"$\mathrm{Log}_2$ 倍数变化", fontsize=10.2, color="#111111", labelpad=3)
        ax.set_ylabel(r"$-\mathrm{Log}_{10}\ P$", fontsize=10.2, color="#111111", labelpad=4)
        ax.tick_params(labelsize=8.4, colors="#222222")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.text(0.16, -0.20, "0 周", transform=ax.transAxes, fontsize=9.0,
                fontweight="bold", ha="center", va="top", color="#111111")
        ax.text(0.84, -0.20, right_tag, transform=ax.transAxes, fontsize=9.0,
                fontweight="bold", ha="center", va="top", color="#111111")

    ax_d1 = fig.add_axes([0.678, 0.592, 0.295, 0.175])
    # Generate dense background volcano cloud
    bg_x1 = np.concatenate([rng.normal(0.0, 1.35, 85), rng.uniform(-3.6, -2.05, 8), rng.uniform(2.05, 4.1, 9)])
    bg_y1 = np.concatenate([rng.exponential(0.52, 85), rng.uniform(0.05, 1.15, 8), rng.uniform(0.05, 1.18, 9)])
    bg_y1 = np.clip(bg_y1, 0.02, 2.2)
    sig_pts1_x = np.array([-4.45, -2.85, -2.55, -2.35, -2.15, -2.6, 2.65, 3.72, 3.15, 2.55, 2.15, 2.95])
    sig_pts1_y = np.array([4.35, 3.12, 2.45, 2.15, 1.75, 1.32, 4.10, 3.45, 2.85, 2.30, 1.90, 1.48])
    px1 = np.concatenate([bg_x1, sig_pts1_x])
    py1 = np.concatenate([bg_y1, sig_pts1_y])

    labels_d1 = [
        (-4.45, 4.35, -4.45, 4.88, "分量 M1", "center"),
        (-2.85, 3.12, -3.15, 3.58, "分量 U1", "right"),
        (-2.55, 2.45, -2.75, 2.82, "分量 V1", "right"),
        (-2.35, 2.15, -3.20, 2.12, "分量 W1", "right"),
        (-2.15, 1.75, -1.80, 1.98, "分量 C1", "left"),
        (-2.60, 1.32, -3.22, 1.24, "分量 S1", "right"),
        (2.65, 4.10, 2.05, 4.55, "分量 Q1", "center"),
        (3.72, 3.45, 4.08, 3.82, "分量 L1", "center"),
        (3.15, 2.85, 3.72, 2.95, "分量 X1", "left"),
        (2.55, 2.30, 3.18, 2.28, "分量 P1", "left"),
        (2.15, 1.90, 1.75, 1.56, "分量 R1", "right"),
        (2.95, 1.48, 3.55, 1.58, "分量 Y1", "left"),
    ]
    draw_volcano(
        ax_d1, px1, py1, labels_d1, "干预后 2 周",
        xticks=[-4, -2, 0, 2, 4], yticks=[0.0, 2.5, 5.0, 7.5],
        xlim=(-5.8, 5.8), ylim=(-0.3, 9.6),
    )

    ax_d2 = fig.add_axes([0.678, 0.365, 0.295, 0.175])
    bg_x2 = np.concatenate([rng.normal(0.0, 1.25, 65), rng.uniform(-3.0, -2.05, 7), rng.uniform(2.05, 3.6, 8)])
    bg_y2 = np.concatenate([rng.exponential(0.32, 65), rng.uniform(0.03, 0.95, 7), rng.uniform(0.03, 0.95, 8)])
    bg_y2 = np.clip(bg_y2, 0.02, 1.25)
    sig_pts2_x = np.array([-3.05, 3.45, 3.25, 2.95])
    sig_pts2_y = np.array([2.72, 2.48, 2.02, 1.56])
    px2 = np.concatenate([bg_x2, sig_pts2_x])
    py2 = np.concatenate([bg_y2, sig_pts2_y])

    labels_d2 = [
        (-3.05, 2.72, -3.55, 3.05, "分量 M1", "right"),
        (3.45, 2.48, 3.65, 2.86, "分量 Q1", "center"),
        (3.25, 2.02, 3.65, 2.15, "分量 Z1", "center"),
        (2.95, 1.56, 3.55, 1.56, "分量 K2", "center"),
    ]
    draw_volcano(
        ax_d2, px2, py2, labels_d2, "干预后 4 周",
        xticks=[-5.0, -2.5, 0.0, 2.5, 5.0], yticks=[0, 2, 4, 6],
        xlim=(-5.6, 6.2), ylim=(-0.25, 7.6),
    )

    # =========================================================================
    # PANEL E: 2x2 paired facet boxplots + bottom diverging heatmap
    # =========================================================================
    fig.text(0.012, 0.318, "E", fontsize=19, fontweight="bold", ha="left", va="top", color="#111111")

    e_specs = [
        ("分量 L1", [0.0, 1.0, 2.0, 3.0], (-0.12, 3.25),
         np.array([0.08, 1.5, 2.95]), np.array([0.0, 0.0, 0.02, 0.05, 0.08, 0.12]),
         np.array([0.05, 0.25, 0.85, 1.5, 2.1, 2.85])),
        ("分量 N1", [0, 2, 4, 6], (-0.25, 7.1),
         np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, 0.01, 0.02, 0.05]),
         np.array([0.0, 0.05, 0.22, 0.85, 1.65, 6.7])),
        ("分量 Q1", [0.0, 0.5, 1.0, 1.5], (-0.06, 1.62),
         np.array([0.0, 0.75, 1.48]), np.array([0.0, 0.0, 0.01, 0.02, 0.04]),
         np.array([0.01, 0.05, 0.12, 0.22, 0.35, 1.05])),
        ("分量 M1", [0, 5, 10], (-0.4, 11.4),
         np.array([0.0, 0.0, 0.0]), np.array([0.0, 0.0, 0.0, 0.15, 1.5, 10.6]),
         np.array([0.0, 0.0, 0.0, 0.01, 0.02, 0.04])),
    ]

    e_grid_pos = [
        (0.055, 0.246),
        (0.246, 0.246),
        (0.055, 0.144),
        (0.246, 0.144),
    ]
    sub_w = 0.072
    sub_gap = 0.005
    sub_h = 0.054

    for idx, (title, yticks, ylim, nr4, r0, r4) in enumerate(e_specs):
        gx, gy = e_grid_pos[idx]
        ax_nr = fig.add_axes([gx, gy, sub_w, sub_h])
        ax_r = fig.add_axes([gx + sub_w + sub_gap, gy, sub_w, sub_h], sharey=ax_nr)

        # NR facet
        _draw_styled_boxplot(ax_nr, 1.0, nr4, C["nr"], width=0.58, lw=1.05)
        ax_nr.set_xlim(0.05, 1.55)
        ax_nr.set_ylim(*ylim)
        ax_nr.set_xticks([0.5, 1.0])
        ax_nr.set_xticklabels(["0 周", "4 周"], fontsize=7.0, color="#222222")
        ax_nr.set_yticks(yticks)
        ax_nr.tick_params(axis="y", labelsize=7.2, colors="#222222", length=2.2, pad=2)
        ax_nr.tick_params(axis="x", length=2.0, pad=2)
        ax_nr.set_ylabel("相对占比 (%)", fontsize=7.5, labelpad=2.5, color="#111111")
        ax_nr.spines["top"].set_visible(False)
        ax_nr.spines["right"].set_visible(False)
        ax_nr.spines["left"].set_color("#888888")
        ax_nr.spines["bottom"].set_color("#888888")

        # R facet with dotted paired lines
        n_pairs = min(len(r0), len(r4))
        for p_i in range(n_pairs):
            ax_r.plot([0.4, 1.15], [r0[p_i], r4[p_i]], color="#222222", ls=":", lw=0.85, zorder=2)
        _draw_styled_boxplot(ax_r, 0.4, r0, C["r"], width=0.52, lw=1.05)
        _draw_styled_boxplot(ax_r, 1.15, r4, C["r"], width=0.52, lw=1.05)
        ax_r.set_xlim(0.0, 1.58)
        ax_r.set_xticks([0.4, 1.15])
        ax_r.set_xticklabels(["0 周", "4 周"], fontsize=7.0, color="#222222")
        ax_r.tick_params(axis="y", left=False, labelleft=False)
        ax_r.tick_params(axis="x", length=2.0, pad=2)
        for sp in ["top", "right", "left"]:
            ax_r.spines[sp].set_visible(False)
        ax_r.spines["bottom"].set_color("#888888")

        # Grey facet headers (NR / R)
        hdr_h = 0.011
        for hx, hw, htxt in [(gx, sub_w, "未响应"), (gx + sub_w + sub_gap, sub_w, "响应")]:
            rect = mpatches.Rectangle(
                (hx, gy + sub_h + 0.001), hw, hdr_h, transform=fig.transFigure,
                facecolor="#D4D9DC", edgecolor="none", clip_on=False,
            )
            fig.patches.append(rect)
            fig.text(hx + hw / 2.0, gy + sub_h + 0.001 + hdr_h / 2.0, htxt,
                     fontsize=6.8, ha="center", va="center", color="#222222")

        fig.text(gx + sub_w + sub_gap / 2.0, gy + sub_h + hdr_h + 0.003, title,
                 fontsize=8.2, ha="center", va="bottom", style="italic", color="#111111", fontweight="bold")
        fig.text(gx + sub_w + sub_gap / 2.0, gy - 0.013, "时间点",
                 fontsize=6.8, ha="center", va="top", color="#222222")

    # Bottom diverging heatmap in Panel E (12 rows × 2 cols)
    hm_rows = [
        "分量 Q1", "分量 M1", "分量 T1", "分量 Z1",
        "分量 S1", "分量 K2", "分量 L1", "分量 N1",
        "分量 G2", "分量 V1", "分量 U1", "分量 J2",
    ]
    hm_vals = np.array([
        [10.2, 8.8],
        [-8.6, -7.2],
        [4.2, 3.8],
        [3.6, 5.4],
        [-8.0, -7.4],
        [3.4, 2.8],
        [4.6, 3.1],
        [3.2, -1.5],
        [-4.5, -2.0],
        [-2.8, -5.0],
        [-3.0, -2.2],
        [-2.6, -1.8],
    ])
    hm_signs = [
        ["+", "+"], ["-", "-"], ["", ""], ["", ""],
        ["-", "-"], ["", ""], ["+", "+"], ["", ""],
        ["+", ""], ["", "-"], ["-", ""], ["", ""],
    ]

    ax_hm = fig.add_axes([0.055, 0.024, 0.050, 0.098])
    im = ax_hm.imshow(hm_vals, aspect="auto", cmap=C["hm_cmap"], vmin=-12, vmax=12, interpolation="nearest")
    ax_hm.set_xticks([0, 1])
    ax_hm.set_xticklabels(["W2", "W4"], fontsize=8.2, color="#111111")
    ax_hm.set_yticks(np.arange(12))
    ax_hm.set_yticklabels([])
    ax_hm.tick_params(axis="both", length=0, pad=2)
    for sp in ax_hm.spines.values():
        sp.set_color("#AAAAAA")
        sp.set_linewidth(0.6)

    for r_i in range(12):
        for c_i in range(2):
            sg = hm_signs[r_i][c_i]
            if sg:
                ax_hm.text(c_i, r_i, sg, ha="center", va="center", fontsize=8.0,
                           color="#111111", fontweight="bold")
        ax_hm.text(1.66, r_i, hm_rows[r_i], ha="left", va="center", fontsize=8.0,
                   style="italic", color="#111111")

    ax_cb = fig.add_axes([0.206, 0.024, 0.012, 0.098])
    cb = fig.colorbar(im, cax=ax_cb)
    cb.set_ticks([-10, -5, 0, 5, 10])
    cb.ax.tick_params(labelsize=7.5, length=2, colors="#222222")
    cb.outline.set_linewidth(0.5)
    cb.outline.set_edgecolor("#AAAAAA")

    # =========================================================================
    # PANEL F: 3x2 Origin Attribution Stacked Bar Charts (bottom right)
    # =========================================================================
    fig.text(0.456, 0.318, "F", fontsize=19, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.758, 0.314, "响应组组分来源占比 (%)", fontsize=12.0,
             ha="center", va="top", color="#111111")

    # Origin legend positioned between Panel E and Panel F (matches reference)
    ax_leg_f = fig.add_axes([0.415, 0.145, 0.088, 0.095])
    ax_leg_f.axis("off")
    ax_leg_f.text(0.02, 0.96, "来源归属", fontsize=9.8, color="#111111", va="top", fontweight="bold")
    f_leg_items = [
        ("参考源", C["nr"]),
        ("均非", C["neither"]),
        ("共享", C["r"]),
        ("本单元", C["patient"]),
    ]
    for idx, (lab, col) in enumerate(f_leg_items):
        y = 0.72 - idx * 0.205
        ax_leg_f.add_patch(mpatches.Rectangle((0.04, y - 0.075), 0.20, 0.15, facecolor=col, edgecolor="none"))
        ax_leg_f.text(0.32, y, lab, fontsize=9.0, va="center", ha="left", color="#222222")

    f_units = [
        ("单元 1", [
            [0, 21, 0, 79],    # 参考源
            [35, 62, 0, 3],    # 0 周
            [9, 21, 13, 57],   # 2 周
            [57, 22, 8, 13],   # 4 周
        ]),
        ("单元 3", [
            [0, 88, 0, 12],
            [58, 37, 2, 3],
            [60, 29, 4, 7],
            [43, 52, 2, 3],
        ]),
        ("单元 4", [
            [0, 26, 0, 74],
            [42, 57, 0, 1],
            [8, 60, 15, 17],
            [8, 28, 3, 61],
        ]),
        ("单元 6", [
            [0, 54, 0, 46],
            [82, 16, 0, 2],
            [60, 22, 6, 12],
            [34, 24, 22, 20],
        ]),
        ("单元 7", [
            [0, 51, 0, 49],
            [65, 34, 0, 1],
            [60, 22, 5, 13],
            [65, 21, 7, 7],
        ]),
        ("单元 8", [
            [0, 62, 0, 38],
            [65, 35, 0, 0],
            [52, 37, 4, 7],
            [50, 38, 3, 9],
        ]),
    ]

    f_cols = [C["patient"], C["r"], C["neither"], C["nr"]]
    f_x_positions = [0.558, 0.778]
    f_y_positions = [0.214, 0.118, 0.024]
    fw = 0.200
    fh = 0.072

    for idx, (uname, vals) in enumerate(f_units):
        row = idx // 2
        col = idx % 2
        ax = fig.add_axes([f_x_positions[col], f_y_positions[row], fw, fh])
        arr = np.array(vals, dtype=float)
        xs = np.arange(4)
        bottom = np.zeros(4)
        for s_i in range(4):
            ax.bar(xs, arr[:, s_i], bottom=bottom, width=0.88, color=f_cols[s_i], edgecolor="none")
            bottom += arr[:, s_i]

        ax.set_ylim(0, 102)
        ax.set_xlim(-0.52, 3.52)
        ax.set_xticks(xs)
        ax.set_xticklabels(["参考源", "0 周", "2 周", "4 周"], fontsize=8.4, color="#222222")
        ax.set_yticks([0, 25, 50, 75, 100])
        ax.set_yticklabels(["0", "25", "50", "75", "100"], fontsize=7.6, color="#222222")
        ax.tick_params(axis="x", length=2.0, pad=2)
        ax.tick_params(axis="y", length=2.2, pad=2)
        ax.set_title(uname, fontsize=9.8, loc="left", pad=3, color="#111111", fontweight="bold")
        if col == 0 and row == 1:
            ax.set_ylabel("% 来源占比", fontsize=9.5, labelpad=4, color="#111111")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color("#666666")
        ax.spines["bottom"].set_color("#666666")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
