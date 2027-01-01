import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle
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


def _blend_with_white(color, alpha=0.45):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb * alpha + (1.0 - alpha))


def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_palette:
        pal = get_palette("auto")
        if len(pal) < 3:
            pal = list(pal) + ["#1F77B4", "#2CA02C", "#D62728"]
        edges = [pal[0], pal[1], pal[2]]
        fills = [_blend_with_white(c, 0.58) for c in edges]
        dots = [pal[0], pal[1], pal[2]]
        err_color = "#111111"
        banner_edge = pal[0]
        return edges, fills, dots, err_color, banner_edge

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        edges = [mcolors.to_hex(cmap(v)) for v in (0.18, 0.52, 0.84)]
        fills = [_blend_with_white(c, 0.55) for c in edges]
        dots = list(edges)
        err_color = "#111111"
        banner_edge = edges[0]
        return edges, fills, dots, err_color, banner_edge

    # Default: exact original palette matching reference swatches
    edges = ["#111111", "#969595", "#EA1E24"]
    fills = ["#767575", "#CBCACA", "#F79D9D"]
    dots = ["#111111", "#8E8D8D", "#E61E25"]
    err_color = "#111111"
    banner_edge = "#111111"
    return edges, fills, dots, err_color, banner_edge


def _gen_points(rng, target_mean, target_sem, n, low_clip, high_clip, outliers=None):
    target_std = target_sem * np.sqrt(n)
    raw = rng.normal(loc=0.0, scale=1.0, size=n)
    raw = (raw - raw.mean()) / (raw.std(ddof=1) + 1e-12)
    pts = target_mean + raw * target_std
    if outliers:
        for idx, val in outliers:
            if 0 <= idx < n:
                pts[idx] = val
    pts = np.clip(pts, low_clip, high_clip)
    # Re-center lightly so mean matches target closely
    shift = target_mean - pts.mean()
    pts = np.clip(pts + shift, low_clip, high_clip)
    return pts


def _beeswarm_offsets(values, y_span, width=0.52, n_bins=11):
    """Deterministic symmetric horizontal spread resembling GraphPad Prism columns."""
    order = np.argsort(values)
    offsets = np.zeros(len(values), dtype=float)
    y_tol = y_span / float(n_bins)

    placed_y = []
    placed_x = []
    for idx in order:
        yv = values[idx]
        neighbors = [px for py, px in zip(placed_y, placed_x) if abs(py - yv) < y_tol]
        if not neighbors:
            xv = 0.0
        else:
            step = width / 6.0
            candidates = [0.0]
            for k in range(1, 7):
                candidates.extend([k * step, -k * step])
            best_x = 0.0
            best_dist = -1.0
            for c in candidates:
                if abs(c) > width * 0.5:
                    continue
                d = min(abs(c - nx) for nx in neighbors)
                if d > best_dist + 1e-9:
                    best_dist = d
                    best_x = c
            xv = best_x
        offsets[idx] = xv
        placed_y.append(yv)
        placed_x.append(xv)
    return offsets


def _draw_sig(ax, x1, x2, y, label, y_span):
    ax.plot([x1, x2], [y, y], color="#111111", lw=2.3, solid_capstyle="butt", zorder=6)
    if label == "ns":
        ax.text(
            0.5 * (x1 + x2),
            y + 0.015 * y_span,
            label,
            ha="center",
            va="bottom",
            fontsize=11.0,
            fontweight="bold",
            color="#111111",
            zorder=7,
        )
    else:
        ax.text(
            0.5 * (x1 + x2),
            y - 0.002 * y_span,
            label,
            ha="center",
            va="bottom",
            fontsize=12.8,
            fontweight="bold",
            color="#111111",
            zorder=7,
        )


def _draw_panel(ax, panel_data, edges, fills, dots, err_color, show_legend=False):
    x_positions = [0.00, 0.96, 2.12, 3.08, 4.24, 5.20]
    bar_w = 0.72
    y_max = panel_data["ylim"][1]
    y_ticks = panel_data["yticks"]

    for pair_idx in range(3):
        ec = edges[pair_idx]
        fc_exp = fills[pair_idx]
        dc = dots[pair_idx]

        for sub_idx in range(2):
            bar_idx = pair_idx * 2 + sub_idx
            x0 = x_positions[bar_idx]
            pts = panel_data["groups"][bar_idx]
            mean_val = float(np.mean(pts))
            sem_val = float(np.std(pts, ddof=1) / np.sqrt(len(pts)))
            fc = "#FFFFFF" if sub_idx == 0 else fc_exp

            # Bar
            ax.bar(
                x0,
                mean_val,
                width=bar_w,
                color=fc,
                edgecolor=ec,
                linewidth=2.3,
                zorder=2,
            )

            # Beeswarm scatter points
            x_off = _beeswarm_offsets(pts, y_span=y_max, width=0.50, n_bins=18)
            ax.scatter(
                x0 + x_off,
                pts,
                s=15.0,
                color=dc,
                edgecolors="none",
                alpha=0.96,
                zorder=4,
            )

            # Mean ± SEM error bar
            ax.errorbar(
                x0,
                mean_val,
                yerr=sem_val,
                fmt="none",
                ecolor=err_color,
                elinewidth=2.1,
                capsize=5.2,
                capthick=2.1,
                zorder=5,
            )

    # Significance brackets
    for pair_idx, (sig_y, sig_lbl) in enumerate(panel_data["sigs"]):
        _draw_sig(
            ax,
            x_positions[pair_idx * 2],
            x_positions[pair_idx * 2 + 1],
            sig_y,
            sig_lbl,
            y_max,
        )

    # Axes styling
    ax.set_xlim(-0.62, 5.82)
    ax.set_ylim(0, y_max)
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([str(t) for t in y_ticks], fontsize=12.0, fontweight="bold", color="#111111")
    ax.set_ylabel(panel_data["ylabel"], fontsize=12.8, fontweight="bold", color="#111111", labelpad=5)

    group_centers = [0.48, 2.60, 4.72]
    ax.set_xticks(group_centers)
    ax.set_xticklabels(["主+辅", "仅主", "仅辅"], fontsize=10.8, fontweight="bold", color="#111111")
    ax.tick_params(axis="x", which="both", length=0, pad=6)
    ax.tick_params(axis="y", which="both", direction="out", length=5.0, width=1.9, color="#111111", pad=4)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.9)
    ax.spines["bottom"].set_linewidth(1.9)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.set_facecolor("#FFFFFF")

    if show_legend:
        handles = [
            Patch(facecolor="#FFFFFF", edgecolor=edges[0], linewidth=2.2, label="基准"),
            Patch(facecolor="#FFFFFF", edgecolor=edges[1], linewidth=2.2, label="基准-主"),
            Patch(facecolor="#FFFFFF", edgecolor=edges[2], linewidth=2.2, label="基准-辅"),
            Patch(facecolor=fills[0], edgecolor=edges[0], linewidth=2.2, label="实验"),
            Patch(facecolor=fills[1], edgecolor=edges[1], linewidth=2.2, label="实验-主"),
            Patch(facecolor=fills[2], edgecolor=edges[2], linewidth=2.2, label="实验-辅"),
        ]
        leg = ax.legend(
            handles=handles,
            loc="upper right",
            bbox_to_anchor=(1.01, 1.035),
            ncol=2,
            frameon=False,
            handlelength=1.08,
            handleheight=1.0,
            columnspacing=0.80,
            handletextpad=0.35,
            labelspacing=0.32,
            borderaxespad=0.2,
            prop={"size": 9.8, "weight": "bold"},
        )
        for text in leg.get_texts():
            text.set_color("#111111")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    edges, fills, dots, err_color, banner_edge = _resolve_colors()
    rng = np.random.default_rng(20260409)

    # Synthetic data matching original distributions & visual statistics
    d1_groups = [
        _gen_points(rng, 38.8, 1.75, 18, 27.5, 53.8, outliers=[(0, 53.5), (1, 50.8)]),
        _gen_points(rng, 18.2, 1.55, 17, 6.8, 28.0, outliers=[(0, 27.5)]),
        _gen_points(rng, 9.7, 1.05, 15, 3.2, 16.5),
        _gen_points(rng, 10.1, 1.15, 15, 3.2, 18.0),
        _gen_points(rng, 26.2, 1.35, 13, 15.8, 35.0, outliers=[(0, 34.8)]),
        _gen_points(rng, 10.3, 1.05, 12, 5.2, 16.0),
    ]
    d2_groups = [
        _gen_points(rng, 39.2, 2.05, 18, 22.8, 50.8),
        _gen_points(rng, 17.0, 1.55, 17, 6.2, 28.0),
        _gen_points(rng, 12.6, 1.85, 14, 4.0, 31.2, outliers=[(0, 31.0)]),
        _gen_points(rng, 13.0, 1.65, 14, 5.2, 26.5),
        _gen_points(rng, 22.6, 2.05, 13, 10.5, 38.2, outliers=[(0, 38.0)]),
        _gen_points(rng, 8.9, 0.90, 12, 4.5, 13.5),
    ]
    e1_groups = [
        _gen_points(rng, 183.0, 10.8, 16, 108.0, 262.0, outliers=[(0, 260.0)]),
        _gen_points(rng, 139.0, 6.0, 15, 108.0, 180.0),
        _gen_points(rng, 65.0, 5.2, 12, 28.0, 92.0),
        _gen_points(rng, 76.0, 5.5, 11, 55.0, 106.0),
        _gen_points(rng, 145.0, 8.2, 10, 106.0, 184.0),
        _gen_points(rng, 86.0, 6.2, 11, 60.0, 115.0),
    ]
    e2_groups = [
        _gen_points(rng, 185.0, 12.5, 15, 84.0, 262.0, outliers=[(0, 261.0)]),
        _gen_points(rng, 145.0, 7.8, 15, 102.0, 185.0),
        _gen_points(rng, 78.0, 7.5, 11, 42.0, 123.0),
        _gen_points(rng, 88.0, 9.2, 11, 52.0, 138.0),
        _gen_points(rng, 133.0, 7.5, 10, 78.0, 172.0),
        _gen_points(rng, 79.0, 11.8, 10, 26.0, 143.0),
    ]

    panels = [
        {
            "rect": [0.095, 0.140, 0.165, 0.628],
            "ylabel": "响应幅值 (mV)",
            "ylim": (0, 60),
            "yticks": [0, 20, 40, 60],
            "groups": d1_groups,
            "sigs": [(55.8, "****"), (20.8, "ns"), (37.6, "****")],
            "legend": True,
        },
        {
            "rect": [0.315, 0.140, 0.165, 0.628],
            "ylabel": "等效增益系数",
            "ylim": (0, 60),
            "yticks": [0, 20, 40, 60],
            "groups": d2_groups,
            "sigs": [(53.2, "****"), (34.2, "ns"), (40.8, "****")],
            "legend": False,
        },
        {
            "rect": [0.558, 0.140, 0.165, 0.628],
            "ylabel": "响应电流 (nA)",
            "ylim": (0, 300),
            "yticks": [0, 100, 200, 300],
            "groups": e1_groups,
            "sigs": [(274.0, "**"), (120.0, "ns"), (198.0, "***")],
            "legend": False,
        },
        {
            "rect": [0.783, 0.140, 0.165, 0.628],
            "ylabel": "等效增益系数",
            "ylim": (0, 300),
            "yticks": [0, 100, 200, 300],
            "groups": e2_groups,
            "sigs": [(276.0, "*"), (154.0, "ns"), (188.0, "*")],
            "legend": False,
        },
    ]

    # Match reference AR = 1737/560 = 3.102 closely
    fig = plt.figure(figsize=(13.6, 4.38), facecolor="#FFFFFF")

    for p in panels:
        ax = fig.add_axes(p["rect"])
        _draw_panel(ax, p, edges, fills, dots, err_color, show_legend=p["legend"])

    # Banner boxes & panel tags (D / E) matching original sci adv layout
    banners = [
        ("D", 0.095, 0.480, "低载荷工况 (0.4 单位)"),
        ("E", 0.558, 0.948, "高载荷工况 (1.8 单位)"),
    ]
    banner_y = 0.816
    banner_h = 0.078
    for tag, x_left, x_right, title_txt in banners:
        fig.text(
            x_left - 0.056,
            banner_y + banner_h * 0.50,
            tag,
            fontsize=17.5,
            fontweight="bold",
            color="#111111",
            va="center",
            ha="left",
        )
        rect = Rectangle(
            (x_left, banner_y),
            x_right - x_left,
            banner_h,
            transform=fig.transFigure,
            facecolor="#FFFFFF",
            edgecolor=banner_edge,
            linewidth=2.4,
            zorder=5,
        )
        fig.add_artist(rect)
        fig.text(
            0.5 * (x_left + x_right),
            banner_y + banner_h * 0.50,
            title_txt,
            fontsize=12.2,
            fontweight="bold",
            color="#111111",
            va="center",
            ha="center",
            zorder=6,
        )

    # Invisible corner anchors so bbox_inches="tight" preserves the exact 3.102 aspect ratio
    fig.add_artist(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure, facecolor="none", edgecolor="none")
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
