import os
import sys
from pathlib import Path
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.font_manager import FontProperties
from matplotlib.patches import PathPatch
from matplotlib.textpath import TextPath
from matplotlib.transforms import Affine2D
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
    """Return color configuration respecting NMA theme recolor env vars."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env or cmap_env)

    # Default exact colors matching the reference figure
    bar_colors = ["#EAA9A7", "#A33F3B", "#6382AD", "#2D3472"]
    dot_colors = ["#EDA7A5", "#CB4B43", "#8E211C", "#3A0D0C"]
    logo_colors = {
        "blue": "#7DAEE2",
        "purple": "#B7A0C8",
        "coral": "#EE8D8E",
        "teal": "#B8D9DA",
        "gold": "#E6D59D",
    }

    if recolor:
        if pal_env or custom_env:
            pal = list(get_palette("auto"))
        else:
            cmap = plt.get_cmap(cmap_env)
            pal = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 6)]
        if len(pal) < 5:
            cmap_fallback = plt.get_cmap(cmap_env or "viridis")
            pal = pal + [
                matplotlib.colors.to_hex(cmap_fallback(v))
                for v in np.linspace(0.15, 0.85, 5 - len(pal))
            ]
        bar_colors = [pal[0], pal[1], pal[2], pal[3]]
        dot_colors = [pal[0], pal[1], pal[2], pal[3]]
        logo_colors = {
            "blue": pal[0],
            "purple": pal[1],
            "coral": pal[2],
            "teal": pal[3],
            "gold": pal[4],
        }

    sym_map = {
        "Q": logo_colors["blue"],
        "N": logo_colors["blue"],
        "S": logo_colors["purple"],
        "T": logo_colors["purple"],
        "G": logo_colors["purple"],
        "K": logo_colors["coral"],
        "R": logo_colors["coral"],
        "H": logo_colors["coral"],
        "A": logo_colors["teal"],
        "P": logo_colors["teal"],
        "M": logo_colors["teal"],
        "L": logo_colors["teal"],
        "V": logo_colors["teal"],
        "I": logo_colors["teal"],
        "C": logo_colors["gold"],
        "Y": logo_colors["gold"],
        "W": logo_colors["gold"],
        "F": logo_colors["gold"],
    }
    return bar_colors, dot_colors, sym_map


def _beeswarm_x(ys, center, x_tol=0.055, y_tol=0.048, max_spread=0.41):
    """Deterministic greedy beeswarm horizontal offsets for 1D y values."""
    order = np.argsort(ys)
    placed_x = []
    placed_y = []
    xs_out = np.empty(len(ys), dtype=float)
    step = x_tol * 0.55

    for idx in order:
        y = float(ys[idx])
        best_dx = 0.0
        # Test candidate offsets outward symmetrically
        candidates = [0.0]
        k = 1
        while k * step <= max_spread:
            candidates.append(k * step)
            candidates.append(-k * step)
            k += 1
        found = False
        for dx in candidates:
            ok = True
            for px, py in zip(placed_x, placed_y):
                if abs(py - y) < y_tol:
                    if ((px - dx) / x_tol) ** 2 + ((py - y) / y_tol) ** 2 < 1.0:
                        ok = False
                        break
            if ok:
                best_dx = dx
                found = True
                break
        if not found:
            best_dx = candidates[idx % len(candidates)]
        placed_x.append(best_dx)
        placed_y.append(y)
        xs_out[idx] = center + best_dx
    return xs_out


def _make_swarm_data(rng):
    """Generate realistic bimodal response distributions across 5 conditions x 4 distances."""
    specs = [
        # Group 1: 1xxxx (工况A), dashed=0.72
        {
            3:  (60, 0.94, 0.08, 4, -0.05, 0.06, 10, 0.55, 0.22),
            6:  (36, 0.93, 0.09, 26, -0.09, 0.07, 13, 0.45, 0.25),
            9:  (24, 0.90, 0.11, 44, -0.09, 0.06, 12, 0.40, 0.24),
            12: (5,  0.76, 0.16, 68, -0.09, 0.04, 7,  0.22, 0.18),
        },
        # Group 2: x1xxx (工况B), dashed=1.00
        {
            3:  (56, 0.90, 0.13, 6,  -0.06, 0.08, 12, 0.52, 0.20),
            6:  (40, 0.89, 0.14, 21, -0.09, 0.06, 14, 0.44, 0.22),
            9:  (30, 0.86, 0.14, 38, -0.10, 0.07, 12, 0.40, 0.24),
            12: (16, 0.84, 0.14, 52, -0.11, 0.07, 12, 0.32, 0.25),
        },
        # Group 3: xx1xx (工况C), dashed=0.96
        {
            3:  (66, 0.98, 0.04, 0,  -0.08, 0.04, 8,  0.62, 0.14),
            6:  (47, 0.93, 0.11, 18, -0.08, 0.06, 10, 0.46, 0.24),
            9:  (24, 0.92, 0.09, 44, -0.08, 0.08, 12, 0.42, 0.26),
            12: (9,  0.86, 0.12, 62, -0.07, 0.06, 9,  0.28, 0.22),
        },
        # Group 4: xxx1x (工况D), dashed=0.00
        {
            3:  (20, 0.72, 0.28, 22, -0.22, 0.15, 32, 0.18, 0.30),
            6:  (10, 0.65, 0.25, 52, -0.24, 0.11, 13, 0.12, 0.20),
            9:  (12, 0.92, 0.22, 58, -0.25, 0.11, 10, 0.10, 0.22),
            12: (4,  0.82, 0.28, 72, -0.26, 0.10, 4,  0.08, 0.18),
        },
        # Group 5: xxxx1 (工况E), dashed=0.08
        {
            3:  (56, 0.86, 0.12, 8,  -0.06, 0.06, 10, 0.50, 0.24),
            6:  (30, 0.82, 0.18, 30, -0.08, 0.06, 15, 0.38, 0.24),
            9:  (18, 0.82, 0.20, 50, -0.09, 0.06, 12, 0.35, 0.24),
            12: (6,  0.76, 0.22, 66, -0.09, 0.07, 8,  0.20, 0.20),
        },
    ]

    data = []
    for g_idx, g_spec in enumerate(specs):
        g_dict = {}
        for d in (3, 6, 9, 12):
            nh, mh, sh, nl, ml, sl, nm, mm, sm = g_spec[d]
            parts = []
            if nh > 0:
                parts.append(rng.normal(mh, sh, nh))
            if nl > 0:
                parts.append(rng.normal(ml, sl, nl))
            if nm > 0:
                parts.append(rng.normal(mm, sm, nm))
            vals = np.concatenate(parts)
            # Clip realistically with occasional upper outliers matching reference
            vals = np.clip(vals, -0.49, 1.38)
            if g_idx == 3 and d == 3:
                vals = np.append(vals, [1.80, 1.24])
            elif g_idx == 3 and d == 6:
                vals = np.append(vals, [1.34])
            elif g_idx == 3 and d == 9:
                vals = np.append(vals, [1.33])
            elif g_idx == 4 and d == 3:
                vals = np.append(vals, [1.26])
            elif g_idx == 4 and d == 12:
                vals = np.append(vals, [1.15])
            elif g_idx == 1 and d == 6:
                vals = np.append(vals, [-0.50])
            elif g_idx == 1 and d == 9:
                vals = np.append(vals, [-0.46])
            g_dict[d] = vals
        data.append(g_dict)
    return data


def _draw_logo_stack(ax, x_center, width, stack, sym_map, font_prop):
    """Draw tightly stacked vector sequence logo letters using TextPath."""
    y_cursor = 0.0
    x_left = x_center - width * 0.5
    for ch, h in stack:
        if h <= 0.2:
            y_cursor += h
            continue
        tp = TextPath((0.0, 0.0), ch, size=1.0, prop=font_prop)
        bb = tp.get_extents()
        if bb.width <= 0 or bb.height <= 0:
            y_cursor += h
            continue
        sx = width / bb.width
        sy = h / bb.height
        trans = (
            Affine2D()
            .translate(-bb.x0, -bb.y0)
            .scale(sx, sy)
            .translate(x_left, y_cursor)
        )
        patch = PathPatch(
            trans.transform_path(tp),
            facecolor=sym_map.get(ch, "#A09EA9"),
            edgecolor="none",
            linewidth=0.0,
            zorder=3,
        )
        ax.add_patch(patch)
        y_cursor += h
    return y_cursor


def _sum_logo_panels(panels_list):
    """Sum symbol counts across individual condition logo panels."""
    n_pos = len(panels_list[0])
    total = []
    for pos_i in range(n_pos):
        counts = defaultdict(float)
        for p in panels_list:
            for ch, val in p[pos_i]:
                counts[ch] += val
        # Sort ascending so tallest sits on top (classic sequence logo convention)
        sorted_items = sorted(counts.items(), key=lambda kv: kv[1])
        total.append(sorted_items)
    return total


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    bar_colors, dot_colors, sym_map = _resolve_colors()
    rng = np.random.default_rng(20260410)

    # Exact aspect ratio match: 3335 x 2037 (AR = 1.6372)
    fig = plt.figure(figsize=(15.0, 9.16), facecolor="#FFFFFF")

    # Fine-tuned gridspec positioning matching reference proportions 1:1
    gs_a = gridspec.GridSpec(
        1, 1, left=0.056, right=0.285, top=0.952, bottom=0.684
    )
    gs_b = gridspec.GridSpec(
        1, 1, left=0.352, right=0.986, top=0.952, bottom=0.684
    )
    gs_c = gridspec.GridSpec(
        3, 2, left=0.056, right=0.986, top=0.554, bottom=0.074,
        hspace=0.265, wspace=0.085
    )

    # =========================================================================
    # Panel A: Grouped bar chart with error bars
    # =========================================================================
    ax_a = fig.add_subplot(gs_a[0, 0])
    distances = np.array([0, 1, 2, 3], dtype=float)
    dist_labels = ["3", "6", "9", "12"]
    model_names = ["CNN", "CNN + MPNN", "ESM", "ESM + MPNN"]

    means = np.array([
        [0.90, 0.91, 0.70, 0.43],  # CNN
        [0.83, 0.42, 0.41, 0.14],  # CNN + MPNN
        [0.92, 0.49, 0.10, 0.025], # ESM
        [0.89, 0.66, 0.50, 0.29],  # ESM + MPNN
    ])
    errs = np.array([
        [0.06, 0.06, 0.15, 0.18],
        [0.09, 0.17, 0.18, 0.08],
        [0.04, 0.13, 0.05, 0.02],
        [0.03, 0.08, 0.06, 0.02],
    ])

    bar_w = 0.195
    offsets = np.array([-1.5, -0.5, 0.5, 1.5]) * 0.205
    for m_idx in range(4):
        ax_a.bar(
            distances + offsets[m_idx],
            means[m_idx],
            width=bar_w,
            color=bar_colors[m_idx],
            edgecolor="#FFFFFF",
            linewidth=0.35,
            label=model_names[m_idx],
            zorder=3,
        )
        ax_a.errorbar(
            distances + offsets[m_idx],
            means[m_idx],
            yerr=errs[m_idx],
            fmt="none",
            ecolor="#1E1E1E",
            elinewidth=0.9,
            capsize=2.2,
            capthick=0.85,
            zorder=4,
        )

    ax_a.set_xlim(-0.56, 3.56)
    ax_a.set_ylim(0.0, 1.03)
    ax_a.set_xticks(distances)
    ax_a.set_xticklabels(dist_labels, fontsize=10.5, color="#1A1A1A")
    ax_a.set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax_a.set_yticklabels(["0.0", "0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=10.2, color="#1A1A1A")
    ax_a.set_xlabel("扰动距离", fontsize=11.0, labelpad=4, color="#1A1A1A")
    ax_a.set_ylabel("成功比例\n（指标高于检出限）", fontsize=10.8, labelpad=6, color="#1A1A1A")
    ax_a.tick_params(axis="both", length=3.2, width=0.8, color="#333333", pad=3)
    for sp in ax_a.spines.values():
        sp.set_color("#222222")
        sp.set_linewidth(0.85)

    leg_a = ax_a.legend(
        loc="upper center",
        bbox_to_anchor=(0.48, -0.225),
        ncol=4,
        frameon=True,
        facecolor="#FFFFFF",
        edgecolor="#D0D0D0",
        framealpha=0.96,
        fontsize=8.3,
        handlelength=1.4,
        handletextpad=0.45,
        columnspacing=0.9,
        borderpad=0.42,
    )
    leg_a.get_frame().set_linewidth(0.75)

    # =========================================================================
    # Panel B: 5-condition beeswarm / strip plots
    # =========================================================================
    ax_b = fig.add_subplot(gs_b[0, 0])
    cond_titles_b = [
        "1xxxx (工况A)",
        "x1xxx (工况B)",
        "xx1xx (工况C)",
        "xxx1x (工况D)",
        "xxxx1 (工况E)",
    ]
    dashed_levels = [0.72, 1.00, 0.96, 0.00, 0.08]
    swarm_data = _make_swarm_data(rng)

    # Light gray zone below zero threshold
    ax_b.axhspan(-0.92, 0.0, color="#F2F2F4", zorder=0)

    group_starts = np.array([0.0, 4.9, 9.8, 14.7, 19.6])
    xtick_pos = []
    xtick_lbl = []

    for g_idx, g_start in enumerate(group_starts):
        # Horizontal dashed reference line spanning each condition group
        ax_b.plot(
            [g_start - 0.42, g_start + 3.42],
            [dashed_levels[g_idx], dashed_levels[g_idx]],
            linestyle=(0, (4.0, 2.5)),
            linewidth=1.1,
            color="#1F1F1F",
            zorder=2,
        )
        # Group title centered above
        ax_b.text(
            g_start + 1.5,
            1.97,
            cond_titles_b[g_idx],
            ha="center",
            va="bottom",
            fontsize=10.6,
            color="#1A1A1A",
        )
        for d_idx, d in enumerate((3, 6, 9, 12)):
            cx = g_start + d_idx
            ys = swarm_data[g_idx][d]
            xs = _beeswarm_x(ys, cx, x_tol=0.14, y_tol=0.048, max_spread=0.45)
            ax_b.scatter(
                xs,
                ys,
                s=7.2,
                color=dot_colors[d_idx],
                edgecolors="#220C0C",
                linewidths=0.18,
                alpha=0.92,
                zorder=3,
            )
            xtick_pos.append(cx)
            xtick_lbl.append(str(d))

    ax_b.set_xlim(-0.85, 23.45)
    ax_b.set_ylim(-1.02, 1.90)
    ax_b.set_xticks(xtick_pos)
    ax_b.set_xticklabels(xtick_lbl, fontsize=9.8, color="#1A1A1A")
    ax_b.set_yticks([-1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
    ax_b.set_yticklabels(["-1.0", "-0.5", "0.0", "0.5", "1.0", "1.5"], fontsize=10.2, color="#1A1A1A")
    ax_b.set_xlabel("扰动步数", fontsize=11.0, labelpad=6, color="#1A1A1A")
    ax_b.set_ylabel("归一化响应值", fontsize=10.8, labelpad=6, color="#1A1A1A")
    ax_b.tick_params(axis="x", length=0, pad=5)
    ax_b.tick_params(axis="y", length=3.2, width=0.8, color="#333333", pad=3)
    for sp in ax_b.spines.values():
        sp.set_color("#222222")
        sp.set_linewidth(0.85)

    # =========================================================================
    # Panel C: 3 x 2 Sequence Logo Subplots
    # =========================================================================
    positions = ["472", "475", "477", "480", "518", "519", "546", "552"]
    wt_ref = ["Q", "S", "S", "G", "A", "S", "N", "N"]
    logo_font = FontProperties(family="DejaVu Sans", weight="bold")

    # Individual condition stacks (sorted bottom -> top, tallest on top)
    p1_10g = [
        [("K", 1.5), ("C", 4.5), ("T", 10.0), ("Q", 104.0)],
        [("K", 8.5), ("T", 7.5), ("S", 104.0)],
        [("R", 5.5), ("G", 5.5), ("T", 42.0), ("S", 67.0)],
        [("M", 4.0), ("A", 6.0), ("R", 13.0), ("G", 17.0), ("K", 80.0)],
        [("P", 3.0), ("A", 117.0)],
        [("R", 5.0), ("T", 8.0), ("S", 107.0)],
        [("H", 6.0), ("T", 14.0), ("N", 100.0)],
        [("L", 6.0), ("T", 8.0), ("M", 14.0), ("P", 27.0), ("N", 65.0)],
    ]
    p2_bl21 = [
        [("V", 5.0), ("I", 11.0), ("T", 21.0), ("Q", 105.0)],
        [("T", 7.0), ("K", 22.0), ("S", 113.0)],
        [("V", 8.0), ("T", 63.0), ("S", 71.0)],
        [("S", 6.0), ("A", 12.0), ("K", 52.0), ("T", 11.0), ("G", 61.0)],
        [("V", 5.0), ("A", 137.0)],
        [("R", 5.0), ("T", 10.0), ("S", 127.0)],
        [("H", 13.0), ("T", 18.0), ("L", 31.0), ("N", 80.0)],
        [("Y", 9.0), ("T", 11.0), ("C", 13.0), ("M", 20.0), ("P", 26.0), ("N", 63.0)],
    ]
    p3_bw = [
        [("K", 41.0), ("T", 36.0), ("Q", 65.0)],
        [("R", 8.0), ("K", 21.0), ("T", 16.0), ("S", 97.0)],
        [("V", 8.0), ("K", 14.0), ("T", 45.0), ("S", 75.0)],
        [("R", 8.0), ("A", 12.0), ("K", 21.0), ("S", 16.0), ("G", 85.0)],
        [("V", 4.0), ("A", 138.0)],
        [("M", 4.0), ("A", 8.0), ("S", 130.0)],
        [("Y", 10.0), ("T", 14.0), ("Q", 38.0), ("N", 80.0)],
        [("Y", 10.0), ("I", 12.0), ("M", 16.0), ("S", 26.0), ("N", 78.0)],
    ]
    p4_rfad = [
        [("T", 9.0), ("Q", 68.0)],
        [("T", 4.0), ("S", 73.0)],
        [("R", 11.0), ("T", 15.0), ("S", 51.0)],
        [("G", 6.0), ("R", 30.0), ("K", 41.0)],
        [("V", 4.0), ("A", 73.0)],
        [("T", 18.0), ("S", 59.0)],
        [("T", 21.0), ("N", 56.0)],
        [("A", 12.0), ("P", 24.0), ("N", 41.0)],
    ]
    p5_rfag = [
        [("T", 11.0), ("Q", 107.0)],
        [("K", 4.0), ("S", 114.0)],
        [("R", 16.0), ("T", 28.0), ("S", 74.0)],
        [("T", 14.0), ("R", 16.0), ("G", 26.0), ("K", 62.0)],
        [("V", 6.0), ("A", 56.0), ("R", 56.0)],
        [("M", 14.0), ("V", 24.0), ("S", 80.0)],
        [("T", 16.0), ("N", 102.0)],
        [("A", 22.0), ("P", 24.0), ("N", 72.0)],
    ]
    p6_all = _sum_logo_panels([p1_10g, p2_bl21, p3_bw, p4_rfad, p5_rfag])

    panel_specs = [
        (0, 0, "1xxxx (工况A)", p1_10g, 123, [0, 50, 100], True),
        (1, 0, "x1xxx (工况B)", p2_bl21, 145, [0, 50, 100], True),
        (2, 0, "xx1xx (工况C)", p3_bw, 145, [0, 50, 100], True),
        (0, 1, "xxx1x (工况D)", p4_rfad, 79, [0, 50], False),
        (1, 1, "xxxx1 (工况E)", p5_rfag, 121, [0, 50, 100], False),
        (2, 1, "全部目标工况", p6_all, 610, [0, 250, 500], False),
    ]

    for row, col, title, p_data, y_max, y_ticks, show_ylabel in panel_specs:
        ax_c = fig.add_subplot(gs_c[row, col])
        for pos_i, stack in enumerate(p_data):
            _draw_logo_stack(ax_c, float(pos_i), 0.87, stack, sym_map, logo_font)

        ax_c.set_xlim(-0.5, 7.5)
        ax_c.set_ylim(0.0, y_max)
        ax_c.set_yticks(y_ticks)
        ax_c.set_yticklabels([str(t) for t in y_ticks], fontsize=9.8, color="#1A1A1A")
        ax_c.set_title(title, fontsize=10.8, pad=4.5, color="#1A1A1A")

        if show_ylabel:
            ax_c.set_ylabel("观测频次", fontsize=10.6, labelpad=6, color="#1A1A1A")

        ax_c.tick_params(axis="y", length=3.0, width=0.8, color="#333333", pad=3)
        for sp in ax_c.spines.values():
            sp.set_color("#222222")
            sp.set_linewidth(0.85)

        if row == 2:
            ax_c.set_xticks(range(8))
            ax_c.set_xticklabels(positions, fontsize=10.0, color="#1A1A1A")
            ax_c.tick_params(axis="x", length=0, pad=5)
            # Baseline reference row ("基准：") positioned cleanly below tick numbers
            ax_c.text(
                -0.02,
                -0.31,
                "基准：",
                transform=ax_c.transAxes,
                ha="right",
                va="center",
                fontsize=10.0,
                color="#1A1A1A",
            )
            for pos_i, ch in enumerate(wt_ref):
                ax_c.text(
                    pos_i,
                    -0.31,
                    ch,
                    transform=ax_c.get_xaxis_transform(),
                    ha="center",
                    va="center",
                    fontsize=11.0,
                    fontweight="bold",
                    color=sym_map.get(ch, "#333333"),
                )
            ax_c.set_xlabel("位点编号", fontsize=10.8, labelpad=26, color="#1A1A1A")
        else:
            ax_c.set_xticks([])

    # =========================================================================
    # Bold panel letters A, B, C aligned cleanly with reference
    # =========================================================================
    fig.text(0.011, 0.968, "A", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.296, 0.968, "B", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.011, 0.585, "C", fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
