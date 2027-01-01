import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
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


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_colors():
    recolor = _is_recolor_mode()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        bar_col = pal[0]
        ctrl_col = pal[1]
        exp_col = pal[2]
        band_col = pal[3]
        gene_col = pal[0]
        curve_col = pal[2]
        volcano_col = pal[1]
        if cmap_env:
            gsea_cmap = plt.get_cmap(cmap_env)
        else:
            gsea_cmap = LinearSegmentedColormap.from_list(
                "recolor_gsea", [pal[1], "#F2F0F5", pal[0]]
            )
    else:
        bar_col = "#477FB2"
        ctrl_col = "#EE7260"
        exp_col = "#1BB09D"
        band_col = "#FCE2B3"
        gene_col = "#242C80"
        curve_col = "#20E020"
        volcano_col = "#FA2020"
        if cmap_env:
            gsea_cmap = plt.get_cmap(cmap_env)
        else:
            gsea_cmap = LinearSegmentedColormap.from_list(
                "orig_gsea",
                [
                    (0.00, "#FB4448"),
                    (0.28, "#FB4852"),
                    (0.32, "#F989A5"),
                    (0.55, "#F9BDD0"),
                    (0.58, "#E3DFF0"),
                    (0.82, "#B3B0E6"),
                    (0.86, "#7A74CF"),
                    (0.96, "#4133AD"),
                    (1.00, "#2E208E"),
                ],
            )
    return {
        "bar": bar_col,
        "ctrl": ctrl_col,
        "exp": exp_col,
        "band": band_col,
        "gene": gene_col,
        "curve": curve_col,
        "volcano": volcano_col,
        "gsea_cmap": gsea_cmap,
    }


def _make_signal(x, peaks, rng, noise_scale=0.025, baseline=0.012):
    y = np.full_like(x, baseline, dtype=float)
    y += rng.gamma(1.6, noise_scale, size=x.shape) * (0.45 + 0.55 * rng.random(x.shape))
    for center, amp, width in peaks:
        dist = (x - center) / width
        y += amp * np.exp(-0.5 * dist * dist)
        # Fine jagged sub-structure for authentic ATAC-like silhouette
        jagged = 0.72 + 0.52 * rng.random(x.shape)
        y += amp * 0.22 * np.exp(-0.5 * (dist * 1.45) ** 2) * jagged
    # Occasional sharp thin spikes
    for _ in range(18):
        pos = rng.uniform(x[0], x[-1])
        amp = rng.uniform(0.03, 0.11)
        w = (x[-1] - x[0]) * rng.uniform(0.0015, 0.004)
        y += amp * np.exp(-0.5 * ((x - pos) / w) ** 2)
    y = np.clip(y, 0.0, 1.0)
    return y


def _draw_track_panel(fig, rect, spec, colors, rng):
    """Draw one multi-track signal + structure + peaks composite subpanel."""
    x0, y0, w, h = rect
    # Vertical splits inside [0, h]:
    # bottom axis & peaks: [0.00, 0.14]
    # gene/structure row: [0.14, 0.34]
    # exp (bottom signal): [0.34, 0.67]
    # ctrl (top signal):   [0.67, 1.00]
    h_peaks = 0.145 * h
    h_gene = 0.225 * h
    h_sig = 0.315 * h

    ax_ctrl = fig.add_axes([x0, y0 + h_peaks + h_gene + h_sig, w, h_sig])
    ax_exp = fig.add_axes([x0, y0 + h_peaks + h_gene, w, h_sig])
    ax_annot = fig.add_axes([x0, y0, w, h_peaks + h_gene])

    xmin, xmax = spec["xlim"]
    xs = np.linspace(xmin, xmax, 420)

    y_ctrl = _make_signal(
        xs, spec["ctrl_peaks"], rng,
        noise_scale=spec.get("noise_c", 0.022),
        baseline=0.008,
    )
    y_exp = _make_signal(
        xs, spec["exp_peaks"], rng,
        noise_scale=spec.get("noise_e", 0.022),
        baseline=0.008,
    )

    for ax, yvals, col, grp_label in [
        (ax_ctrl, y_ctrl, colors["ctrl"], "基准组"),
        (ax_exp, y_exp, colors["exp"], "实验组"),
    ]:
        # Highlight bands behind peaks
        for bx0, bx1 in spec["bands"]:
            ax.axvspan(bx0, bx1, color=colors["band"], alpha=0.60, lw=0, zorder=0)
        ax.fill_between(xs, 0, yvals, color=col, alpha=0.92, lw=0, zorder=2)
        ax.plot(xs, yvals, color=col, lw=0.35, alpha=0.95, zorder=3)
        ax.set_xlim(xmin, xmax)
        ax.set_ylim(0, 1.05)
        ax.set_yticks([])
        ax.set_xticks([])
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_color("#333333")
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_color("#B8B8B8")
        ax.spines["bottom"].set_linewidth(0.6)
        ax.text(
            0.03,
            0.84,
            grp_label,
            transform=ax.transAxes,
            fontsize=7.5,
            va="top",
            ha="left",
            color="#111111",
            zorder=5,
        )

    ax_exp.spines["bottom"].set_color("#333333")
    ax_exp.spines["bottom"].set_linewidth(0.75)

    if spec.get("header"):
        ax_ctrl.text(
            0.5,
            1.08,
            spec["header"],
            transform=ax_ctrl.transAxes,
            fontsize=8.2,
            ha="center",
            va="bottom",
            color="#111111",
        )

    # Shared signal Y-label centered across both signal tracks
    fig.text(
        x0 - 0.011,
        y0 + h_peaks + h_gene + h_sig,
        spec["ylabel"],
        fontsize=7.8,
        rotation=90,
        ha="right",
        va="center",
        color="#111111",
        linespacing=1.18,
    )

    # Bottom annotation axis: structures + peaks
    ax_annot.set_xlim(xmin, xmax)
    ax_annot.set_ylim(0, 1.0)
    for sp in ("top", "right"):
        ax_annot.spines[sp].set_visible(False)
    ax_annot.spines["left"].set_color("#333333")
    ax_annot.spines["left"].set_linewidth(0.75)
    ax_annot.spines["bottom"].set_color("#333333")
    ax_annot.spines["bottom"].set_linewidth(0.75)
    ax_annot.set_yticks([])

    # Draw structure diagrams
    span = xmax - xmin
    for struct in spec["structures"]:
        sx0, sx1 = struct["span"]
        sy = struct["y"]
        ax_annot.plot([sx0, sx1], [sy, sy], color=colors["gene"], lw=0.75, zorder=2)
        for ex0, ex1, eh in struct["exons"]:
            rect_patch = mpatches.Rectangle(
                (ex0, sy - eh / 2.0),
                max(ex1 - ex0, span * 0.006),
                eh,
                facecolor=colors["gene"],
                edgecolor=colors["gene"],
                lw=0.4,
                zorder=3,
            )
            ax_annot.add_patch(rect_patch)
        # Tiny direction chevrons along intron
        n_chev = struct.get("chevrons", 0)
        if n_chev > 0:
            cxs = np.linspace(sx0 + span * 0.03, sx1 - span * 0.03, n_chev)
            direction = struct.get("dir", 1)
            for cx in cxs:
                dx = span * 0.008 * direction
                ax_annot.plot(
                    [cx - dx, cx, cx - dx],
                    [sy + 0.025, sy, sy - 0.025],
                    color=colors["gene"],
                    lw=0.45,
                    zorder=2,
                )
        lx, ly = struct["label_pos"]
        ax_annot.text(
            lx,
            ly,
            struct["name"],
            fontsize=7.6,
            style="italic",
            ha="center",
            va="center",
            color="#111111",
        )

    # Draw peaks bars
    for px0, px1 in spec["peak_bars"]:
        ax_annot.plot(
            [px0, max(px1, px0 + span * 0.015)],
            [0.14, 0.14],
            color="#7E8285",
            lw=1.35,
            solid_capstyle="butt",
            zorder=3,
        )

    # Side labels for 结构段 and 峰值段
    ax_annot.text(
        -0.055,
        0.74,
        "结构段",
        transform=ax_annot.transAxes,
        fontsize=6.2,
        rotation=90,
        ha="right",
        va="center",
        color="#111111",
    )
    ax_annot.text(
        -0.055,
        0.10,
        "峰值段",
        transform=ax_annot.transAxes,
        fontsize=6.2,
        rotation=90,
        ha="right",
        va="center",
        color="#111111",
    )

    ax_annot.set_xticks(spec["xticks"])
    ax_annot.set_xticklabels(spec["xticklabels"], fontsize=6.9, color="#111111")
    ax_annot.tick_params(axis="x", length=3.2, width=0.7, pad=2.5, color="#333333")
    ax_annot.set_xlabel(spec["xlabel"], fontsize=7.9, labelpad=4.0, color="#111111")


def _draw_gsea_panel(fig, rect, spec, colors, rng):
    """Draw one enrichment/gain curve panel with hits barcode & gradient strip."""
    x0, y0, w, h = rect
    # Vertical stack:
    # legend strip below y0 (drawn via figure text/lines)
    # heatmap strip: [0.00, 0.06]
    # hits barcode:  [0.06, 0.25]
    # curve plot:    [0.25, 1.00]
    h_heat = 0.065 * h
    h_hits = 0.215 * h
    h_curve = 0.720 * h

    ax_curve = fig.add_axes([x0, y0 + h_heat + h_hits, w, h_curve])
    ax_hits = fig.add_axes([x0, y0 + h_heat, w, h_hits])
    ax_heat = fig.add_axes([x0, y0, w, h_heat])

    # Generate realistic ES curve
    n_pts = 260
    xs = np.linspace(0, 1, n_pts)
    nadir_x = spec["nadir_x"]
    nadir_y = spec["nadir_y"]

    ys = np.zeros_like(xs)
    left_mask = xs <= nadir_x
    t_left = xs[left_mask] / nadir_x
    ys[left_mask] = nadir_y * (t_left ** 1.03)
    # Add realistic tiny upward jumps at left hits
    for hx in spec["hits"]:
        if hx < nadir_x:
            idx = np.searchsorted(xs, hx)
            ys[idx:np.sum(left_mask)] += rng.uniform(0.014, 0.028) * np.linspace(1.0, 0.3, max(1, np.sum(left_mask) - idx))
    # Re-scale left part so start=0 and nadir exact
    if ys[left_mask][-1] != 0:
        ys[left_mask] = ys[left_mask] * (nadir_y / ys[left_mask][-1])

    right_idx = np.where(~left_mask)[0]
    hit_rights = sorted([hx for hx in spec["hits"] if hx > nadir_x])
    cur = nadir_y
    step_vals = np.linspace(nadir_y, 0.0, len(hit_rights) + 1)
    h_ptr = 0
    for i in right_idx:
        xv = xs[i]
        while h_ptr < len(hit_rights) and xv >= hit_rights[h_ptr]:
            cur = step_vals[h_ptr + 1] + rng.uniform(-0.015, 0.02)
            h_ptr += 1
        cur -= 0.0025
        ys[i] = cur
    # Ensure curve returns cleanly to 0 near right end
    ys[-1] = 0.0
    ys = np.clip(ys, nadir_y - 0.03, 0.005)
    # Anchor end climb cleanly
    for i in range(max(0, len(xs) - 10), len(xs)):
        frac = (i - (len(xs) - 10)) / 9.0
        ys[i] = ys[i] * (1.0 - frac)

    ax_curve.axhline(0, color="#7A7A7A", lw=0.7, zorder=1)
    for ytick in spec["yticks"]:
        if ytick != 0:
            ax_curve.axhline(ytick, color="#EAEAEA", lw=0.55, zorder=0)

    ax_curve.plot(xs, ys, color=colors["curve"], lw=1.55, zorder=3)
    ax_curve.set_xlim(0, 1.0)
    ax_curve.set_ylim(spec["ylim"][0], spec["ylim"][1])
    ax_curve.set_yticks(spec["yticks"])
    ax_curve.set_yticklabels(spec["yticklabels"], fontsize=7.0, color="#111111")
    ax_curve.set_xticks([])
    ax_curve.tick_params(axis="y", length=2.8, width=0.65, pad=2.5, color="#444444")
    for sp in ("top", "right"):
        ax_curve.spines[sp].set_visible(False)
    ax_curve.spines["left"].set_color("#666666")
    ax_curve.spines["left"].set_linewidth(0.7)
    ax_curve.spines["bottom"].set_color("#999999")
    ax_curve.spines["bottom"].set_linewidth(0.6)

    if spec.get("ylabel"):
        ax_curve.set_ylabel(spec["ylabel"], fontsize=7.9, labelpad=4.0, color="#111111")

    ax_curve.set_title(
        spec["title"],
        fontsize=8.3,
        pad=5.5,
        color="#111111",
        linespacing=1.22,
    )

    ax_curve.text(
        0.58,
        0.59,
        spec["stats_text"],
        transform=ax_curve.transAxes,
        fontsize=7.3,
        ha="left",
        va="center",
        color="#111111",
        linespacing=1.35,
    )
    ax_curve.text(
        0.06,
        0.15,
        spec["bottom_text"],
        transform=ax_curve.transAxes,
        fontsize=7.3,
        ha="left",
        va="center",
        color="#111111",
    )

    # Hits barcode
    ax_hits.set_xlim(0, 1.0)
    ax_hits.set_ylim(0, 1.0)
    ax_hits.set_xticks([])
    ax_hits.set_yticks([])
    for hx in spec["hits"]:
        ax_hits.plot([hx, hx], [0.02, 0.98], color="#222222", lw=0.65, alpha=0.85)
    for sp in ("top", "bottom"):
        ax_hits.spines[sp].set_visible(False)
    for sp in ("left", "right"):
        ax_hits.spines[sp].set_color("#999999")
        ax_hits.spines[sp].set_linewidth(0.6)

    # Heatmap strip
    grad = np.linspace(0, 1, 256).reshape(1, -1)
    ax_heat.imshow(grad, aspect="auto", cmap=colors["gsea_cmap"], extent=[0, 1, 0, 1])
    ax_heat.set_xticks([])
    ax_heat.set_yticks([])
    for sp in ("top", "bottom", "left", "right"):
        ax_heat.spines[sp].set_color("#999999")
        ax_heat.spines[sp].set_linewidth(0.55)

    # Legend cleanly beneath heatmap
    leg_y = y0 - 0.026
    ax_leg_x1 = x0 + 0.01 * w
    ax_leg_x2 = x0 + 0.65 * w
    fig.add_artist(
        Line2D([ax_leg_x1, ax_leg_x1 + 0.020], [leg_y, leg_y], color=colors["curve"], lw=1.8, transform=fig.transFigure)
    )
    fig.text(ax_leg_x1 + 0.025, leg_y, "增益曲线", fontsize=7.5, va="center", ha="left", color="#111111")
    fig.add_artist(
        Line2D([ax_leg_x2, ax_leg_x2 + 0.020], [leg_y, leg_y], color="#111111", lw=1.6, transform=fig.transFigure)
    )
    fig.text(ax_leg_x2 + 0.025, leg_y, "命中位置", fontsize=7.5, va="center", ha="left", color="#111111")


def build_figure(out_png: Path):
    rng = np.random.default_rng(202612)
    colors = _get_colors()

    fig = plt.figure(figsize=(13.34, 6.0), facecolor="#FFFFFF")

    # =========================================================
    # Subtle global header above j
    # =========================================================
    fig.text(0.455, 0.905, "簇群编号", fontsize=8.4, ha="center", va="center", color="#111111")

    # Panel letters (bold lowercase matching Nature Nanotechnology style)
    fig.text(0.032, 0.892, "i", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.236, 0.892, "j", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.744, 0.876, "k", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.032, 0.440, "l", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.281, 0.440, "m", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#000000")
    fig.text(0.474, 0.440, "n", fontsize=12.5, fontweight="bold", ha="left", va="center", color="#000000")

    # =========================================================
    # Panel i: Relative cluster composition bar chart
    # =========================================================
    ax_i = fig.add_axes([0.068, 0.562, 0.155, 0.285])
    clusters = np.arange(1, 14)
    vals = np.array([25, -33, -8, -18, 33, 53, 30, -26, 12, -15, 20, -4, -80], dtype=float)

    ax_i.yaxis.grid(True, color="#EAEAEA", lw=0.6, zorder=0)
    ax_i.xaxis.grid(True, color="#F0F0F0", lw=0.5, zorder=0)
    ax_i.axhline(0, color="#666666", lw=0.75, zorder=2)

    ax_i.bar(clusters, vals, width=0.84, color=colors["bar"], edgecolor="#FFFFFF", lw=0.35, zorder=3)

    for cx, v in zip(clusters, vals):
        if v >= 0:
            ax_i.text(
                cx,
                v + 2.2,
                f"{int(v)}",
                fontsize=6.4,
                fontweight="bold",
                ha="center",
                va="bottom",
                color="#000000",
                zorder=4,
            )
        else:
            offset = 2.6 if v > -60 else 2.2
            ax_i.text(
                cx,
                v - offset,
                f"{int(v)}",
                fontsize=6.4,
                fontweight="bold",
                ha="center",
                va="top",
                color="#000000",
                zorder=4,
            )

    ax_i.set_xlim(0.4, 13.6)
    ax_i.set_ylim(-91, 62)
    ax_i.set_xticks(clusters)
    ax_i.set_xticklabels([str(c) for c in clusters], fontsize=6.8, color="#111111")
    ax_i.set_yticks([-50, -25, 0, 25, 50])
    ax_i.set_yticklabels(["−50", "−25", "0", "25", "50"], fontsize=7.0, color="#111111")
    ax_i.tick_params(axis="both", length=0, pad=3.0)
    for sp in ("top", "right", "left", "bottom"):
        ax_i.spines[sp].set_visible(False)

    ax_i.set_title("相对簇群构成 (%)", fontsize=8.4, pad=7.5, color="#111111")
    ax_i.set_xlabel("簇群", fontsize=8.0, labelpad=3.5, color="#111111")
    ax_i.set_ylabel("相对变化 (%)", fontsize=8.0, labelpad=3.5, color="#111111")

    # =========================================================
    # Panel j: 3 signal + structure + peaks tracks
    # =========================================================
    j_specs = [
        {
            "xlim": (52246000, 52293000),
            "header": "全部簇群",
            "ylabel": "归一化信号\n(范围 0–2,000)",
            "xlabel": "序列11 位置 (索引)",
            "xticks": [52250000, 52270000, 52290000],
            "xticklabels": ["52250000", "52270000", "52290000"],
            "bands": [
                (52257800, 52259200),
                (52263800, 52265300),
                (52270600, 52272300),
                (52283000, 52284500),
            ],
            "ctrl_peaks": [
                (52258500, 0.56, 360),
                (52264500, 0.85, 420),
                (52271400, 0.42, 480),
                (52283700, 0.48, 420),
            ],
            "exp_peaks": [
                (52258500, 0.52, 340),
                (52264500, 0.90, 420),
                (52271400, 0.72, 460),
                (52283700, 0.40, 380),
            ],
            "structures": [
                {
                    "name": "M-A7",
                    "span": (52255000, 52285000),
                    "y": 0.78,
                    "exons": [(52255000, 52255800, 0.09), (52263000, 52263500, 0.08), (52269000, 52269500, 0.08), (52284000, 52285000, 0.11)],
                    "chevrons": 7,
                    "dir": 1,
                    "label_pos": (52269000, 0.90),
                },
                {
                    "name": "S-265",
                    "span": (52250500, 52271500),
                    "y": 0.37,
                    "exons": [(52268000, 52271500, 0.12)],
                    "chevrons": 4,
                    "dir": -1,
                    "label_pos": (52260500, 0.52),
                },
            ],
            "peak_bars": [(52258000, 52259200), (52263900, 52265100), (52270800, 52272000), (52283200, 52284300)],
        },
        {
            "xlim": (164059000, 164083500),
            "header": "全部簇群",
            "ylabel": "归一化信号\n(范围 0–1,100)",
            "xlabel": "序列1 位置 (索引)",
            "xticks": [164060000, 164070000, 164080000],
            "xticklabels": ["164060000", "164070000", "164080000"],
            "bands": [
                (164060200, 164061000),
                (164067800, 164068700),
                (164069300, 164070100),
                (164071000, 164071800),
                (164073200, 164074000),
            ],
            "ctrl_peaks": [
                (164060600, 0.38, 170),
                (164068200, 0.72, 200),
                (164069700, 0.85, 220),
                (164071400, 0.76, 200),
                (164073600, 0.62, 210),
                (164066500, 0.35, 190),
            ],
            "exp_peaks": [
                (164060600, 0.34, 160),
                (164068200, 0.88, 200),
                (164069700, 0.62, 210),
                (164071400, 0.82, 200),
                (164073600, 0.60, 220),
                (164075500, 0.32, 180),
            ],
            "structures": [
                {
                    "name": "M-B1",
                    "span": (164060000, 164081500),
                    "y": 0.44,
                    "exons": [
                        (164061200, 164061600, 0.08),
                        (164065200, 164065700, 0.08),
                        (164069500, 164069900, 0.08),
                        (164076500, 164080500, 0.13),
                    ],
                    "chevrons": 6,
                    "dir": 1,
                    "label_pos": (164068500, 0.62),
                },
            ],
            "peak_bars": [
                (164060300, 164061000),
                (164067800, 164068600),
                (164069300, 164070100),
                (164071000, 164071800),
                (164073200, 164074000),
                (164077800, 164078500),
            ],
        },
        {
            "xlim": (99141000, 99156800),
            "header": "全部簇群",
            "ylabel": "归一化信号\n(范围 0–2,700)",
            "xlabel": "序列11 位置 (索引)",
            "xticks": [99145000, 99150000, 99155000],
            "xticklabels": ["99145000", "", "99155000"],
            "bands": [
                (99145500, 99146400),
                (99148700, 99149600),
                (99153800, 99154700),
            ],
            "ctrl_peaks": [
                (99146000, 0.30, 150),
                (99149200, 0.90, 170),
                (99154200, 0.56, 170),
            ],
            "exp_peaks": [
                (99146000, 0.25, 140),
                (99149200, 0.88, 170),
                (99154200, 0.34, 160),
            ],
            "structures": [
                {
                    "name": "M-C7",
                    "span": (99143800, 99154800),
                    "y": 0.44,
                    "exons": [
                        (99144200, 99146000, 0.12),
                        (99148600, 99149000, 0.08),
                        (99153800, 99154500, 0.09),
                    ],
                    "chevrons": 5,
                    "dir": -1,
                    "label_pos": (99148500, 0.64),
                },
            ],
            "peak_bars": [(99145600, 99146300), (99148800, 99149500), (99153800, 99154600)],
        },
    ]
    j_xs = [0.278, 0.446, 0.614]
    for jx, spec in zip(j_xs, j_specs):
        _draw_track_panel(fig, [jx, 0.556, 0.114, 0.295], spec, colors, rng)

    # =========================================================
    # Panel k: GSEA plot top-right
    # =========================================================
    k_spec = {
        "title": "簇群 3 与 6\n增益曲线: 特征集 A",
        "ylabel": "",
        "ylim": (-0.84, 0.03),
        "yticks": [0.0, -0.1, -0.2, -0.3, -0.4, -0.5, -0.6, -0.7, -0.8],
        "yticklabels": ["0", "−0.1", "−0.2", "−0.3", "−0.4", "−0.5", "−0.6", "−0.7", "−0.8"],
        "nadir_x": 0.87,
        "nadir_y": -0.80,
        "hits": [0.11, 0.41, 0.44, 0.61, 0.62, 0.87, 0.89, 0.90, 0.91, 0.93, 0.95, 0.96, 0.97],
        "stats_text": "NES: −1.49\n$P$ 值: 0.015\nFDR: 0.032",
        "bottom_text": "实验组 vs 基准组",
    }
    _draw_gsea_panel(fig, [0.774, 0.558, 0.186, 0.285], k_spec, colors, rng)

    # =========================================================
    # Panel l: GSEA plot bottom-left
    # =========================================================
    l_spec = {
        "title": "簇群 3 与 6\n增益曲线: 特征集 B",
        "ylabel": "增益得分 (ES)",
        "ylim": (-0.88, 0.03),
        "yticks": [0.0, -0.1, -0.2, -0.3, -0.4, -0.5, -0.6, -0.7, -0.8],
        "yticklabels": ["0", "−0.1", "−0.2", "−0.3", "−0.4", "−0.5", "−0.6", "−0.7", "−0.8"],
        "nadir_x": 0.86,
        "nadir_y": -0.85,
        "hits": [0.36, 0.41, 0.42, 0.56, 0.63, 0.69, 0.85, 0.87, 0.88, 0.90, 0.91, 0.93, 0.94, 0.96, 0.97, 0.98, 0.99],
        "stats_text": "NES: −1.60\n$P$ 值: 0.002\nFDR: 0.011",
        "bottom_text": "实验组 vs 基准组",
    }
    _draw_gsea_panel(fig, [0.078, 0.112, 0.186, 0.285], l_spec, colors, rng)

    # =========================================================
    # Panel m: Broken X-axis volcano-like scatter plot
    # =========================================================
    ax_m1 = fig.add_axes([0.332, 0.145, 0.106, 0.242])
    ax_m2 = fig.add_axes([0.443, 0.145, 0.020, 0.242], sharey=ax_m1)

    # Synthetic clustered points matching density and envelope
    n_up = 82
    x_up = rng.lognormal(mean=1.05, sigma=0.52, size=n_up)
    x_up = np.clip(x_up, 1.25, 11.2)
    y_up = rng.gamma(shape=2.6, scale=0.14, size=n_up) + 0.37
    y_up = np.clip(y_up, 0.38, 1.18)

    n_dn = 68
    x_dn = rng.lognormal(mean=1.02, sigma=0.50, size=n_dn)
    x_dn = np.clip(x_dn, 1.25, 10.6)
    y_dn = -(rng.gamma(shape=2.6, scale=0.14, size=n_dn) + 0.38)
    y_dn = np.clip(y_dn, -1.20, -0.38)

    # Specific highlighted coordinates
    pts_named = {
        "R-1B2": (2.75, 0.89),
        "P-D01": (2.25, 0.72),
        "I-C05": (1.85, 0.43),
        "N-4A1": (2.10, -0.45),
    }

    for ax in (ax_m1, ax_m2):
        ax.axhline(0, color="#D8D8D8", ls=":", lw=0.8, zorder=0)
        ax.set_ylim(-1.5, 1.5)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_color("#333333")
        ax.spines["bottom"].set_linewidth(0.75)

    ax_m1.scatter(x_up, y_up, s=11, color=colors["volcano"], alpha=0.92, edgecolors="none", zorder=3)
    ax_m1.scatter(x_dn, y_dn, s=11, color=colors["volcano"], alpha=0.92, edgecolors="none", zorder=3)
    for px, py in pts_named.values():
        ax_m1.scatter([px], [py], s=14, color=colors["volcano"], alpha=1.0, edgecolors="none", zorder=4)

    # Outlier point on broken right panel
    ax_m2.scatter([44.2], [0.85], s=13, color=colors["volcano"], alpha=0.95, edgecolors="none", zorder=3)

    # Annotations with leader lines (well separated from points & each other)
    annot_specs = [
        ("R-1B2", (2.75, 0.89), (4.6, 1.25), "center", "bottom"),
        ("P-D01", (2.25, 0.72), (0.85, 1.13), "left", "bottom"),
        ("I-C05", (1.85, 0.43), (0.70, 0.14), "left", "top"),
        ("N-4A1", (2.10, -0.45), (3.15, -0.18), "center", "bottom"),
    ]
    for label, xy, xytext, ha, va in annot_specs:
        ax_m1.annotate(
            label,
            xy=xy,
            xytext=xytext,
            fontsize=6.8,
            ha=ha,
            va=va,
            color="#111111",
            arrowprops=dict(arrowstyle="-", color="#333333", lw=0.65, shrinkA=1, shrinkB=2),
            zorder=5,
        )

    ax_m1.set_xlim(-0.2, 11.8)
    ax_m1.set_xticks([0, 2.5, 5.0, 7.5, 10.0])
    ax_m1.set_xticklabels(["0", "2.5", "5.0", "7.5", "10.0"], fontsize=6.9, color="#111111")
    ax_m1.set_yticks([-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5])
    ax_m1.set_yticklabels(["−1.5", "−1.0", "−0.5", "0", "0.5", "1.0", "1.5"], fontsize=7.0, color="#111111")
    ax_m1.spines["left"].set_color("#333333")
    ax_m1.spines["left"].set_linewidth(0.75)
    ax_m1.tick_params(axis="both", length=2.8, width=0.65, pad=2.5, color="#333333")
    ax_m1.set_ylabel(r"$\log_2$[变化倍数]" + "\n(基准组 vs 实验组)", fontsize=7.9, labelpad=3.5, color="#111111")

    ax_m2.set_xlim(37, 51)
    ax_m2.set_xticks([40, 50])
    ax_m2.set_xticklabels(["40", "50"], fontsize=6.9, color="#111111")
    ax_m2.spines["left"].set_visible(False)
    ax_m2.tick_params(axis="y", left=False, labelleft=False)
    ax_m2.tick_params(axis="x", length=2.8, width=0.65, pad=2.5, color="#333333")

    # Small vertical break ticks at bottom gap
    d_h = 0.045
    ax_m1.plot([1, 1], [-d_h, d_h], transform=ax_m1.transAxes, color="#333333", lw=0.75, clip_on=False)
    ax_m2.plot([0, 0], [-d_h, d_h], transform=ax_m2.transAxes, color="#333333", lw=0.75, clip_on=False)

    # Shared xlabel centered across broken segments
    fig.text(
        0.398,
        0.095,
        r"$-\log_{10}$[校正 $P$ 值]",
        fontsize=8.0,
        ha="center",
        va="center",
        color="#111111",
    )

    # =========================================================
    # Panel n: 3 signal + structure + peaks tracks (bottom-right)
    # =========================================================
    n_specs = [
        {
            "xlim": (101254000, 101282000),
            "ylabel": "归一化信号\n(范围 0–920)",
            "xlabel": "序列15 位置 (索引)",
            "xticks": [101260000, 101270000, 101280000],
            "xticklabels": ["101260000", "101270000", "101280000"],
            "bands": [(101257200, 101258600)],
            "ctrl_peaks": [
                (101257900, 0.85, 290),
                (101267600, 0.72, 270),
                (101274000, 0.16, 280),
            ],
            "exp_peaks": [
                (101257900, 0.56, 270),
                (101267600, 0.82, 270),
                (101274000, 0.22, 260),
            ],
            "structures": [
                {
                    "name": "N-4A1",
                    "span": (101267800, 101277000),
                    "y": 0.44,
                    "exons": [(101268200, 101268600, 0.08), (101271500, 101272200, 0.09), (101275500, 101276400, 0.08)],
                    "chevrons": 3,
                    "dir": 1,
                    "label_pos": (101272800, 0.65),
                },
            ],
            "peak_bars": [(101257400, 101258600), (101263000, 101264000), (101267000, 101268300)],
        },
        {
            "xlim": (94037500, 94055500),
            "ylabel": "归一化信号\n(范围 0–330)",
            "xlabel": "序列1 位置 (索引)",
            "xticks": [94040000, 94050000],
            "xticklabels": ["94040000", "94050000"],
            "bands": [(94040800, 94041700)],
            "ctrl_peaks": [
                (94041250, 0.84, 170),
                (94047200, 0.30, 190),
                (94052000, 0.50, 210),
                (94054100, 0.28, 170),
            ],
            "exp_peaks": [
                (94041250, 0.65, 170),
                (94047200, 0.22, 180),
                (94052000, 0.78, 190),
                (94054100, 0.34, 160),
            ],
            "structures": [
                {
                    "name": "P-D01",
                    "span": (94039000, 94052500),
                    "y": 0.44,
                    "exons": [(94039200, 94040200, 0.08), (94041200, 94041700, 0.08), (94042300, 94042700, 0.08)],
                    "chevrons": 4,
                    "dir": -1,
                    "label_pos": (94050000, 0.63),
                },
            ],
            "peak_bars": [(94040800, 94041700), (94042800, 94043600), (94049500, 94052500), (94053800, 94054800)],
        },
        {
            "xlim": (61052300, 61057400),
            "ylabel": "归一化信号\n(范围 0–290)",
            "xlabel": "序列1 位置 (索引)",
            "xticks": [61053000, 61055000, 61057000],
            "xticklabels": ["61053000", "61055000", "61057000"],
            "bands": [(61054400, 61055050)],
            "ctrl_peaks": [
                (61054620, 0.80, 145),
                (61054880, 0.62, 130),
                (61055350, 0.30, 110),
                (61056600, 0.25, 110),
            ],
            "exp_peaks": [
                (61054620, 0.72, 150),
                (61054880, 0.45, 130),
                (61055500, 0.22, 115),
                (61056600, 0.20, 110),
            ],
            "structures": [
                {
                    "name": "I-C05",
                    "span": (61054500, 61055400),
                    "y": 0.46,
                    "exons": [(61054650, 61055250, 0.04)],
                    "chevrons": 0,
                    "dir": 1,
                    "label_pos": (61054950, 0.63),
                },
            ],
            "peak_bars": [(61054450, 61055350)],
        },
    ]
    n_xs = [0.514, 0.682, 0.848]
    for nx, spec in zip(n_xs, n_specs):
        _draw_track_panel(fig, [nx, 0.112, 0.112, 0.295], spec, colors, rng)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
