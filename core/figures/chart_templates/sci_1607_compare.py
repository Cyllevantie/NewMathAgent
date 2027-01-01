import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.legend_handler import HandlerBase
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


def _blend_color(color, target="#FFFFFF", alpha=0.72):
    c1 = np.array(mcolors.to_rgb(color))
    c2 = np.array(mcolors.to_rgb(target))
    return mcolors.to_hex(c1 * (1.0 - alpha) + c2 * alpha)


def _darken_color(color, factor=0.80):
    c = np.array(mcolors.to_rgb(color)) * factor
    return mcolors.to_hex(np.clip(c, 0.0, 1.0))


def _resolve_colors():
    # Default exact Sci Adv reference palette matching d09162.png
    defaults = {
        "peak1_bot": "#F0C1C1",
        "peak1_top": "#FFF1F1",
        "peak2_bot": "#EE7F7F",
        "peak2_top": "#FFDCDC",
        "cond_bot": "#8CBBE8",
        "cond_top": "#EBF3FC",
        "thick_bot": "#88DFC0",
        "thick_top": "#ECFAF4",
        "axis_red": "#EE1C25",
        "axis_green": "#00A373",
        "axis_blue": "#4D8FD6",
    }
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#E69F00", "#56B4E9", "#009E73", "#CC79A7"]
        c0, c1, c2, c3 = pal[0], pal[1], pal[2], pal[3]
        return {
            "peak1_bot": _blend_color(c0, "#FFFFFF", 0.35),
            "peak1_top": _blend_color(c0, "#FFFFFF", 0.85),
            "peak2_bot": c0,
            "peak2_top": _blend_color(c0, "#FFFFFF", 0.68),
            "cond_bot": c1,
            "cond_top": _blend_color(c1, "#FFFFFF", 0.72),
            "thick_bot": c2,
            "thick_top": _blend_color(c2, "#FFFFFF", 0.74),
            "axis_red": _darken_color(c0, 0.86),
            "axis_green": _darken_color(c2, 0.86),
            "axis_blue": _darken_color(c1, 0.86),
        }
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        c0 = mcolors.to_hex(cmap(0.20))
        c1 = mcolors.to_hex(cmap(0.55))
        c2 = mcolors.to_hex(cmap(0.82))
        return {
            "peak1_bot": _blend_color(c0, "#FFFFFF", 0.35),
            "peak1_top": _blend_color(c0, "#FFFFFF", 0.85),
            "peak2_bot": c0,
            "peak2_top": _blend_color(c0, "#FFFFFF", 0.68),
            "cond_bot": c1,
            "cond_top": _blend_color(c1, "#FFFFFF", 0.72),
            "thick_bot": c2,
            "thick_top": _blend_color(c2, "#FFFFFF", 0.74),
            "axis_red": _darken_color(c0, 0.86),
            "axis_green": _darken_color(c2, 0.86),
            "axis_blue": _darken_color(c1, 0.86),
        }
    return defaults


class _GradientPatch(mpatches.Rectangle):
    def __init__(self, c_bottom, c_top, edgecolor="#5A5A5A", lw=0.6, **kwargs):
        super().__init__((0, 0), 1, 1, **kwargs)
        self.c_bottom = c_bottom
        self.c_top = c_top
        self.edge_color = edgecolor
        self.edge_lw = lw


class _GradientHandler(HandlerBase):
    def create_artists(
        self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans
    ):
        n_steps = 28
        c_bot = np.array(mcolors.to_rgb(orig_handle.c_bottom))
        c_top = np.array(mcolors.to_rgb(orig_handle.c_top))
        artists = []
        dh = height / n_steps
        for i in range(n_steps):
            t = i / max(n_steps - 1, 1)
            rgb = c_bot * (1.0 - t) + c_top * t
            rect = mpatches.Rectangle(
                (xdescent, ydescent + i * dh),
                width,
                dh * 1.15,
                facecolor=rgb,
                edgecolor="none",
                linewidth=0.0,
                transform=trans,
                antialiased=False,
            )
            artists.append(rect)
        # Keep top edge crisp
        border = mpatches.Rectangle(
            (xdescent, ydescent),
            width,
            height,
            facecolor="none",
            edgecolor=orig_handle.edge_color,
            linewidth=orig_handle.edge_lw,
            transform=trans,
        )
        artists.append(border)
        return artists


def _draw_gradient_bar(
    ax,
    x_center,
    width,
    y0,
    y1,
    color_bottom,
    color_top,
    is_log=False,
    edge_color="#595959",
    lw=0.62,
    n_steps=64,
    zorder=2,
):
    x_left = x_center - width / 2.0
    c_bot = np.array(mcolors.to_rgb(color_bottom))
    c_top = np.array(mcolors.to_rgb(color_top))

    if is_log:
        ys = np.logspace(np.log10(y0), np.log10(y1), n_steps + 1)
        for i in range(n_steps):
            t = i / max(n_steps - 1, 1)
            rgb = c_bot * (1.0 - t) + c_top * t
            y_lo = ys[i]
            y_hi = ys[i + 1] * (1.015 if i < n_steps - 1 else 1.0)
            ax.add_patch(
                mpatches.Rectangle(
                    (x_left, y_lo),
                    width,
                    y_hi - y_lo,
                    facecolor=rgb,
                    edgecolor="none",
                    linewidth=0.0,
                    antialiased=False,
                    zorder=zorder,
                )
            )
    else:
        ys = np.linspace(y0, y1, n_steps + 1)
        dy = ys[1] - ys[0]
        for i in range(n_steps):
            t = i / max(n_steps - 1, 1)
            rgb = c_bot * (1.0 - t) + c_top * t
            h = dy * (1.08 if i < n_steps - 1 else 1.0)
            ax.add_patch(
                mpatches.Rectangle(
                    (x_left, ys[i]),
                    width,
                    h,
                    facecolor=rgb,
                    edgecolor="none",
                    linewidth=0.0,
                    antialiased=False,
                    zorder=zorder,
                )
            )

    # Outer border (top/left/right/bottom clean hairline)
    border = mpatches.Rectangle(
        (x_left, y0),
        width,
        y1 - y0,
        facecolor="none",
        edgecolor=edge_color,
        linewidth=lw,
        zorder=zorder + 1,
    )
    ax.add_patch(border)


def main():
    pal = _resolve_colors()

    # Exact aspect ratio 522 / 274 = 1.9051
    fig = plt.figure(figsize=(7.62, 4.00), facecolor="#FFFFFF")

    # Manual axes placement carefully matching original margins and central gap
    # Left panel [left, bottom, width, height]
    ax1 = fig.add_axes([0.108, 0.165, 0.285, 0.725])
    ax2 = fig.add_axes([0.558, 0.165, 0.285, 0.725])

    # ================= Panel N: 超声处理时间 vs 颗粒粒径 / 电导率 =================
    x1 = np.arange(4, dtype=float)
    w1 = 0.245
    x1_labels = ["15", "30", "45", "60"]

    peak1_y = np.array([0.49, 0.39, 0.39, 0.29])
    peak1_err = np.array([0.055, 0.045, 0.045, 0.055])

    peak2_y = np.array([3.32, 1.50, 0.88, 0.68])
    peak2_err = np.array([0.24, 0.15, 0.13, 0.09])

    cond1_y = np.array([1.05e6, 8.0e5, 6.4e5, 4.15e5])
    cond1_err_lo = np.array([2.2e5, 1.4e5, 1.1e5, 1.0e5])
    cond1_err_hi = np.array([2.6e5, 1.6e5, 1.3e5, 1.25e5])

    for i in range(len(x1)):
        _draw_gradient_bar(
            ax1, x1[i] - w1, w1, 0.0, peak1_y[i],
            pal["peak1_bot"], pal["peak1_top"], is_log=False
        )
        _draw_gradient_bar(
            ax1, x1[i], w1, 0.0, peak2_y[i],
            pal["peak2_bot"], pal["peak2_top"], is_log=False
        )

    ax1.errorbar(
        x1 - w1, peak1_y, yerr=peak1_err,
        fmt="none", ecolor="#4D4D4D", elinewidth=0.75, capsize=2.0, capthick=0.75, zorder=5
    )
    ax1.errorbar(
        x1, peak2_y, yerr=peak2_err,
        fmt="none", ecolor="#4D4D4D", elinewidth=0.75, capsize=2.0, capthick=0.75, zorder=5
    )

    ax1_r = ax1.twinx()
    ax1_r.set_yscale("log")
    for i in range(len(x1)):
        _draw_gradient_bar(
            ax1_r, x1[i] + w1, w1, 1e3, cond1_y[i],
            pal["cond_bot"], pal["cond_top"], is_log=True
        )
    ax1_r.errorbar(
        x1 + w1, cond1_y, yerr=[cond1_err_lo, cond1_err_hi],
        fmt="none", ecolor="#4D4D4D", elinewidth=0.75, capsize=2.0, capthick=0.75, zorder=5
    )

    # Axes limits & ticks (Panel N)
    ax1.set_xlim(-0.58, 3.58)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(x1_labels, fontsize=10.2, fontweight="bold", color="#2B2B2B")
    ax1.tick_params(axis="x", which="major", direction="out", length=3.2, width=1.0, pad=3.5, color="#2B2B2B")
    ax1.set_xlabel("超声处理时间 (min)", fontsize=10.5, fontweight="bold", color="#3A3A3A", labelpad=4.5)

    ax1.set_ylim(0.0, 4.82)
    ax1.set_yticks([0, 1, 2, 3, 4])
    ax1.set_yticks([0.5, 1.5, 2.5, 3.5, 4.5], minor=True)
    ax1.set_yticklabels(["0", "1", "2", "3", "4"], fontsize=10.2, fontweight="bold", color=pal["axis_red"])
    ax1.tick_params(axis="y", which="major", direction="out", length=3.6, width=1.4, pad=2.5, colors=pal["axis_red"])
    ax1.tick_params(axis="y", which="minor", direction="out", length=2.0, width=1.0, colors=pal["axis_red"])
    ax1.set_ylabel("颗粒粒径 ($\\mu$m)", fontsize=10.5, fontweight="bold", color="#3A3A3A", labelpad=4.5)

    ax1_r.set_ylim(1e3, 1.18e7)
    ax1_r.yaxis.set_major_locator(mticker.LogLocator(base=10.0, numticks=8))
    ax1_r.set_yticks([1e3, 1e4, 1e5, 1e6, 1e7])
    ax1_r.set_yticklabels(
        [r"$\mathbf{10^{3}}$", r"$\mathbf{10^{4}}$", r"$\mathbf{10^{5}}$", r"$\mathbf{10^{6}}$", r"$\mathbf{10^{7}}$"],
        fontsize=10.0, fontweight="bold", color=pal["axis_blue"]
    )
    ax1_r.yaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=100))
    ax1_r.yaxis.set_minor_formatter(mticker.NullFormatter())
    ax1_r.tick_params(axis="y", which="major", direction="out", length=3.4, width=1.4, pad=2.0, colors=pal["axis_blue"])
    ax1_r.tick_params(axis="y", which="minor", direction="out", length=1.8, width=0.9, colors=pal["axis_blue"])
    ax1_r.set_ylabel("电导率 (S/m)", fontsize=10.5, fontweight="bold", color="#3A3A3A", labelpad=3.5)

    # Spines styling (Panel N)
    ax1.spines["top"].set_color("#222222")
    ax1.spines["top"].set_linewidth(1.0)
    ax1.spines["bottom"].set_color("#222222")
    ax1.spines["bottom"].set_linewidth(1.1)
    ax1.spines["left"].set_color(pal["axis_red"])
    ax1.spines["left"].set_linewidth(1.85)
    ax1.spines["right"].set_visible(False)

    ax1_r.spines["top"].set_visible(False)
    ax1_r.spines["bottom"].set_visible(False)
    ax1_r.spines["left"].set_visible(False)
    ax1_r.spines["right"].set_color(pal["axis_blue"])
    ax1_r.spines["right"].set_linewidth(1.85)

    # Legend (Panel N)
    handles1 = [
        _GradientPatch(pal["peak1_bot"], pal["peak1_top"], edgecolor="#595959", lw=0.6),
        _GradientPatch(pal["peak2_bot"], pal["peak2_top"], edgecolor="#595959", lw=0.6),
        _GradientPatch(pal["cond_bot"], pal["cond_top"], edgecolor="#595959", lw=0.6),
    ]
    labels1 = ["第一粒径峰", "第二粒径峰", "电导率"]
    ax1_r.legend(
        handles1,
        labels1,
        handler_map={_GradientPatch: _GradientHandler()},
        loc="upper right",
        bbox_to_anchor=(0.985, 0.995),
        frameon=False,
        handlelength=1.45,
        handleheight=0.82,
        handletextpad=0.55,
        labelspacing=0.32,
        prop={"size": 8.8, "weight": "bold"},
        labelcolor="#333333",
    )

    # ================= Panel O: 自组装循环次数 vs 厚度 / 电导率 =================
    x2 = np.arange(4, dtype=float)
    w2 = 0.275
    x2_labels = ["1", "2", "3", "4"]

    thick_y = np.array([1.56, 2.66, 3.65, 4.15])
    thick_err = np.array([0.14, 0.15, 0.22, 0.34])

    cond2_y = np.array([1.95e5, 1.05e6, 1.08e6, 8.8e5])
    cond2_err_lo = np.array([0.85e5, 0.16e6, 0.12e6, 0.16e6])
    cond2_err_hi = np.array([1.45e5, 0.19e6, 0.14e6, 0.19e6])

    for i in range(len(x2)):
        _draw_gradient_bar(
            ax2, x2[i] - w2 / 2.0, w2, 0.0, thick_y[i],
            pal["thick_bot"], pal["thick_top"], is_log=False
        )
    ax2.errorbar(
        x2 - w2 / 2.0, thick_y, yerr=thick_err,
        fmt="none", ecolor="#4D4D4D", elinewidth=0.75, capsize=2.0, capthick=0.75, zorder=5
    )

    ax2_r = ax2.twinx()
    ax2_r.set_yscale("log")
    for i in range(len(x2)):
        _draw_gradient_bar(
            ax2_r, x2[i] + w2 / 2.0, w2, 1e2, cond2_y[i],
            pal["cond_bot"], pal["cond_top"], is_log=True
        )
    ax2_r.errorbar(
        x2 + w2 / 2.0, cond2_y, yerr=[cond2_err_lo, cond2_err_hi],
        fmt="none", ecolor="#4D4D4D", elinewidth=0.75, capsize=2.0, capthick=0.75, zorder=5
    )

    # Axes limits & ticks (Panel O)
    ax2.set_xlim(-0.76, 3.88)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(x2_labels, fontsize=10.2, fontweight="bold", color="#2B2B2B")
    ax2.tick_params(axis="x", which="major", direction="out", length=3.2, width=1.0, pad=3.5, color="#2B2B2B")
    ax2.set_xlabel("自组装循环次数", fontsize=10.5, fontweight="bold", color="#3A3A3A", labelpad=4.5)

    ax2.set_ylim(0.0, 5.95)
    ax2.set_yticks([0, 1, 2, 3, 4, 5])
    ax2.set_yticks([0.5, 1.5, 2.5, 3.5, 4.5, 5.5], minor=True)
    ax2.set_yticklabels(["0", "1", "2", "3", "4", "5"], fontsize=10.2, fontweight="bold", color=pal["axis_green"])
    ax2.tick_params(axis="y", which="major", direction="out", length=3.6, width=1.4, pad=2.5, colors=pal["axis_green"])
    ax2.tick_params(axis="y", which="minor", direction="out", length=2.0, width=1.0, colors=pal["axis_green"])
    ax2.set_ylabel("厚度 ($\\mu$m)", fontsize=10.5, fontweight="bold", color="#3A3A3A", labelpad=4.5)

    ax2_r.set_ylim(1e2, 1.25e7)
    ax2_r.set_yticks([1e2, 1e3, 1e4, 1e5, 1e6, 1e7])
    ax2_r.set_yticklabels(
        [r"$\mathbf{10^{2}}$", r"$\mathbf{10^{3}}$", r"$\mathbf{10^{4}}$", r"$\mathbf{10^{5}}$", r"$\mathbf{10^{6}}$", r"$\mathbf{10^{7}}$"],
        fontsize=10.0, fontweight="bold", color=pal["axis_blue"]
    )
    ax2_r.yaxis.set_minor_locator(mticker.LogLocator(base=10.0, subs=np.arange(2, 10) * 0.1, numticks=100))
    ax2_r.yaxis.set_minor_formatter(mticker.NullFormatter())
    ax2_r.tick_params(axis="y", which="major", direction="out", length=3.4, width=1.4, pad=2.0, colors=pal["axis_blue"])
    ax2_r.tick_params(axis="y", which="minor", direction="out", length=1.8, width=0.9, colors=pal["axis_blue"])
    ax2_r.set_ylabel("电导率 (S/m)", fontsize=10.5, fontweight="bold", color="#3A3A3A", labelpad=3.5)

    # Spines styling (Panel O)
    ax2.spines["top"].set_color("#222222")
    ax2.spines["top"].set_linewidth(1.0)
    ax2.spines["bottom"].set_color("#222222")
    ax2.spines["bottom"].set_linewidth(1.1)
    ax2.spines["left"].set_color(pal["axis_green"])
    ax2.spines["left"].set_linewidth(1.85)
    ax2.spines["right"].set_visible(False)

    ax2_r.spines["top"].set_visible(False)
    ax2_r.spines["bottom"].set_visible(False)
    ax2_r.spines["left"].set_visible(False)
    ax2_r.spines["right"].set_color(pal["axis_blue"])
    ax2_r.spines["right"].set_linewidth(1.85)

    # Legend (Panel O)
    handles2 = [
        _GradientPatch(pal["thick_bot"], pal["thick_top"], edgecolor="#595959", lw=0.6),
        _GradientPatch(pal["cond_bot"], pal["cond_top"], edgecolor="#595959", lw=0.6),
    ]
    labels2 = ["厚度", "电导率"]
    ax2_r.legend(
        handles2,
        labels2,
        handler_map={_GradientPatch: _GradientHandler()},
        loc="upper left",
        bbox_to_anchor=(0.04, 0.995),
        frameon=False,
        handlelength=1.45,
        handleheight=0.82,
        handletextpad=0.55,
        labelspacing=0.35,
        prop={"size": 8.8, "weight": "bold"},
        labelcolor="#333333",
    )

    # Ensure axes layer order so spines draw crisply above bar edges
    for a in (ax1, ax1_r, ax2, ax2_r):
        for sp in a.spines.values():
            sp.set_zorder(10)

    # Panel letters placed clearly to the left of each top tick mark
    fig.text(0.056, 0.892, "N", fontsize=13.5, fontweight="bold", color="#000000", ha="center", va="top")
    fig.text(0.506, 0.892, "O", fontsize=13.5, fontweight="bold", color="#000000", ha="center", va="top")

    # Add subtle invisible white corner pads? Not needed if bbox_inches="tight" gives exact AR.
    # Let's check bbox_inches="tight" AR when verifying.
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
