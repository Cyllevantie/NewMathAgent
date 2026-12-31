import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch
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


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_ctrl = cmap(0.28)
        c_trt = cmap(0.78)
        return {
            "ctrl_face": c_ctrl,
            "trt_face": c_trt,
            "ctrl_line": c_ctrl,
            "trt_line": c_trt,
            "ctrl_edge": c_ctrl,
            "trt_edge": c_trt,
            "ctrl_stat": c_ctrl,
            "trt_stat": c_trt,
            "recolor": True,
        }
    if has_pal:
        pal = get_palette("auto")
        c_ctrl = pal[0]
        c_trt = pal[1] if len(pal) > 1 else pal[0]
        return {
            "ctrl_face": c_ctrl,
            "trt_face": c_trt,
            "ctrl_line": c_ctrl,
            "trt_line": c_trt,
            "ctrl_edge": c_ctrl,
            "trt_edge": c_trt,
            "ctrl_stat": c_ctrl,
            "trt_stat": c_trt,
            "recolor": True,
        }
    return {
        "ctrl_face": "#D3D3D3",
        "trt_face": "#1D5A2D",
        "ctrl_line": "#111111",
        "trt_line": "#111111",
        "ctrl_edge": "#111111",
        "trt_edge": "#111111",
        "ctrl_stat": "#111111",
        "trt_stat": "#111111",
        "recolor": False,
    }


class _DownArrowHandle:
    pass


class _DownArrowHandler(HandlerBase):
    def create_artists(self, legend, orig_handle, xdescent, ydescent, width, height, fontsize, trans):
        cx = xdescent + width * 0.5
        y_top = ydescent + height * 1.60
        y_bot = ydescent - height * 0.40
        arrow = FancyArrowPatch(
            (cx, y_top),
            (cx, y_bot),
            arrowstyle="-|>,head_length=3.4,head_width=2.2",
            linewidth=1.2,
            color="#000000",
            transform=trans,
            mutation_scale=1.0,
        )
        return [arrow]


def _style_axis(ax, hide_x=False):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.15)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_linewidth(1.15)
    ax.spines["bottom"].set_color("#000000")
    ax.tick_params(axis="y", direction="out", length=3.6, width=1.1, labelsize=12.0, pad=3.5, colors="#000000")
    if hide_x:
        ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
    else:
        ax.tick_params(axis="x", direction="out", length=3.6, width=1.1, labelsize=12.0, pad=4.0, colors="#000000")


def _draw_growth_panel(
    ax,
    x_ctrl, y_ctrl, err_ctrl,
    x_trt, y_trt, err_trt,
    ylim, yticks,
    arrow_x, arrow_y_top, arrow_y_bot,
    sig_text,
    colors,
):
    _style_axis(ax, hide_x=False)
    ax.set_xlim(0, 15.0)
    ax.set_xticks([0, 5, 10, 15])
    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    ax.set_xlabel("运行天数（介入后）", fontsize=12.8, labelpad=6.0, color="#000000")
    ax.set_ylabel("累积响应体积 ($\\mathrm{mm}^3$)", fontsize=12.8, labelpad=6.0, color="#000000")

    edge_w = 1.05
    line_w = 1.15 if not colors["recolor"] else 1.55
    ms = 7.8

    # Plot treatment first so overlapping day-0 and day-6 control markers match reference layering
    ax.errorbar(
        x_trt, y_trt, yerr=err_trt,
        fmt="o-",
        color=colors["trt_line"],
        ecolor=colors["trt_stat"],
        elinewidth=1.05,
        capsize=3.2,
        capthick=1.0,
        linewidth=line_w,
        markersize=ms,
        markerfacecolor=colors["trt_face"],
        markeredgecolor=colors["trt_edge"],
        markeredgewidth=edge_w,
        clip_on=False,
        zorder=3,
    )
    ax.errorbar(
        x_ctrl, y_ctrl, yerr=err_ctrl,
        fmt="o-",
        color=colors["ctrl_line"],
        ecolor=colors["ctrl_stat"],
        elinewidth=1.05,
        capsize=3.2,
        capthick=1.0,
        linewidth=line_w,
        markersize=ms,
        markerfacecolor=colors["ctrl_face"],
        markeredgecolor=colors["ctrl_edge"],
        markeredgewidth=edge_w,
        clip_on=False,
        zorder=4,
    )

    # Downward intervention arrow
    ax.annotate(
        "",
        xy=(arrow_x, arrow_y_bot),
        xytext=(arrow_x, arrow_y_top),
        arrowprops=dict(
            arrowstyle="-|>,head_length=0.45,head_width=0.25",
            lw=1.35,
            color="#000000",
        ),
        zorder=5,
    )

    # Vertical significance bar at day 14
    y_lo = y_trt[-1]
    y_hi = y_ctrl[-1]
    x_bar = 14.70
    ax.plot([x_bar, x_bar], [y_lo, y_hi], color="#000000", lw=1.2, clip_on=False, zorder=5)
    ax.text(
        15.32,
        0.5 * (y_lo + y_hi),
        sig_text,
        rotation=90,
        va="center",
        ha="center",
        fontsize=15.0,
        fontweight="bold",
        color="#000000",
        clip_on=False,
    )

    # Legend matching reference layout
    h_ctrl = Line2D(
        [0], [0],
        color=colors["ctrl_line"], lw=line_w,
        marker="o", markersize=7.0,
        markerfacecolor=colors["ctrl_face"],
        markeredgecolor=colors["ctrl_edge"],
        markeredgewidth=edge_w,
    )
    h_trt = Line2D(
        [0], [0],
        color=colors["trt_line"], lw=line_w,
        marker="o", markersize=7.0,
        markerfacecolor=colors["trt_face"],
        markeredgecolor=colors["trt_edge"],
        markeredgewidth=edge_w,
    )
    h_arr = _DownArrowHandle()
    leg = ax.legend(
        [h_ctrl, h_trt, h_arr],
        ["对照组", "实验组", "开始每日输入"],
        handler_map={_DownArrowHandle: _DownArrowHandler()},
        loc="upper left",
        bbox_to_anchor=(0.01, 1.01),
        frameon=False,
        fontsize=11.8,
        handlelength=1.4,
        handletextpad=0.65,
        labelspacing=0.62,
        borderaxespad=0.25,
    )
    for text in leg.get_texts():
        text.set_color("#000000")


def _draw_dot_panel(
    ax,
    x_ctrl, y_ctrl,
    x_trt, y_trt,
    ylim, yticks, yticklabels,
    p_text,
    p_line_y, p_text_y,
    colors,
):
    _style_axis(ax, hide_x=True)
    ax.set_xlim(-0.62, 1.62)
    ax.set_ylim(ylim)
    ax.set_yticks(yticks)
    if yticklabels is not None:
        ax.set_yticklabels(yticklabels)
    ax.set_ylabel("终端质量指标 ($\\mathrm{g}$)", fontsize=12.8, labelpad=6.0, color="#000000")

    # Individual dots
    ax.scatter(
        x_ctrl, y_ctrl,
        s=54,
        facecolor=colors["ctrl_face"],
        edgecolor=colors["ctrl_edge"],
        linewidth=1.05,
        zorder=3,
        clip_on=False,
    )
    ax.scatter(
        x_trt, y_trt,
        s=54,
        facecolor=colors["trt_face"],
        edgecolor=colors["trt_edge"],
        linewidth=1.05,
        zorder=3,
        clip_on=False,
    )

    # Mean +/- SEM bars (drawn on top of dots matching reference)
    for xc, vals, stat_col in ((0.0, y_ctrl, colors["ctrl_stat"]), (1.0, y_trt, colors["trt_stat"])):
        mu = float(np.mean(vals))
        sem = float(np.std(vals, ddof=1) / np.sqrt(len(vals)))
        bar_hw = 0.35
        cap_hw = 0.19
        lw = 1.25 if not colors["recolor"] else 1.6
        ax.plot([xc - bar_hw, xc + bar_hw], [mu, mu], color=stat_col, lw=lw + 0.15, zorder=5)
        ax.plot([xc, xc], [mu - sem, mu + sem], color=stat_col, lw=lw, zorder=5)
        ax.plot([xc - cap_hw, xc + cap_hw], [mu - sem, mu - sem], color=stat_col, lw=lw, zorder=5)
        ax.plot([xc - cap_hw, xc + cap_hw], [mu + sem, mu + sem], color=stat_col, lw=lw, zorder=5)

    # Top p-value bar
    ax.plot([0.0, 1.0], [p_line_y, p_line_y], color="#000000", lw=1.2, clip_on=False, zorder=5)
    ax.text(
        0.5,
        p_text_y,
        p_text,
        ha="center",
        va="bottom",
        fontsize=10.6,
        color="#000000",
        clip_on=False,
    )


def build_figure():
    colors = _resolve_colors()

    # Exact aspect ratio of reference image: 1436 / 1552 = 0.92526
    fig = plt.figure(figsize=(7.18, 7.76), facecolor="#FFFFFF")

    # Section divider lines and headers (figure coordinates)
    divider_x0, divider_x1 = 0.046, 0.954

    # Top section (C)
    fig.text(0.50, 0.946, "系统模型 A（稳态模式）", ha="center", va="center", fontsize=14.8, color="#000000")
    fig.add_artist(Line2D([divider_x0, divider_x1], [0.920, 0.920], color="#000000", lw=1.15, transform=fig.transFigure))
    fig.text(0.046, 0.903, "C", ha="left", va="top", fontsize=18.5, fontweight="bold", color="#000000")

    # Bottom section (F)
    fig.text(0.50, 0.449, "系统模型 B（稳态模式）", ha="center", va="center", fontsize=14.8, color="#000000")
    fig.add_artist(Line2D([divider_x0, divider_x1], [0.424, 0.424], color="#000000", lw=1.15, transform=fig.transFigure))
    fig.text(0.046, 0.407, "F", ha="left", va="top", fontsize=18.5, fontweight="bold", color="#000000")

    # Explicit axes placement closely matching measured reference coordinates
    ax_c_curve = fig.add_axes([0.205, 0.614, 0.415, 0.252])
    ax_c_dot = fig.add_axes([0.788, 0.614, 0.136, 0.252])

    ax_f_curve = fig.add_axes([0.205, 0.119, 0.415, 0.252])
    ax_f_dot = fig.add_axes([0.788, 0.119, 0.136, 0.252])

    # Panel C data
    c_x_ctrl = np.array([0.0, 6.0, 8.0, 10.0, 12.0, 14.0])
    c_y_ctrl = np.array([0.0, 160.0, 420.0, 940.0, 1400.0, 2180.0])
    c_e_ctrl = np.array([0.0, 0.0, 35.0, 110.0, 195.0, 315.0])

    c_x_trt = np.array([0.0, 6.0, 8.0, 10.0, 12.0, 14.0])
    c_y_trt = np.array([0.0, 160.0, 260.0, 600.0, 850.0, 1370.0])
    c_e_trt = np.array([0.0, 0.0, 25.0, 50.0, 85.0, 165.0])

    _draw_growth_panel(
        ax_c_curve,
        c_x_ctrl, c_y_ctrl, c_e_ctrl,
        c_x_trt, c_y_trt, c_e_trt,
        ylim=(0, 3000),
        yticks=[0, 1000, 2000, 3000],
        arrow_x=6.0, arrow_y_top=680.0, arrow_y_bot=330.0,
        sig_text="**",
        colors=colors,
    )

    c_dot_x_ctrl = np.array([-0.24, 0.24, 0.0, -0.24, 0.24, 0.0])
    c_dot_y_ctrl = np.array([1.40, 1.40, 2.00, 2.70, 2.70, 4.70])
    c_dot_x_trt = np.array([0.80, 1.24, 0.80, 1.24, 0.80, 1.00])
    c_dot_y_trt = np.array([0.70, 0.85, 1.25, 1.50, 1.70, 2.00])

    _draw_dot_panel(
        ax_c_dot,
        c_dot_x_ctrl, c_dot_y_ctrl,
        c_dot_x_trt, c_dot_y_trt,
        ylim=(0, 5.0),
        yticks=[0, 1, 2, 3, 4, 5],
        yticklabels=["0", "1", "2", "3", "4", "5"],
        p_text="0.0662",
        p_line_y=5.12,
        p_text_y=5.27,
        colors=colors,
    )

    # Panel F data
    f_x_ctrl = np.array([0.0, 8.0, 10.0, 12.0, 14.0])
    f_y_ctrl = np.array([0.0, 380.0, 540.0, 900.0, 1480.0])
    f_e_ctrl = np.array([0.0, 0.0, 30.0, 90.0, 95.0])

    f_x_trt = np.array([0.0, 8.0, 10.0, 12.0, 14.0])
    f_y_trt = np.array([0.0, 350.0, 420.0, 690.0, 1080.0])
    f_e_trt = np.array([0.0, 0.0, 25.0, 50.0, 65.0])

    _draw_growth_panel(
        ax_f_curve,
        f_x_ctrl, f_y_ctrl, f_e_ctrl,
        f_x_trt, f_y_trt, f_e_trt,
        ylim=(0, 2000),
        yticks=[0, 500, 1000, 1500, 2000],
        arrow_x=8.0, arrow_y_top=710.0, arrow_y_bot=475.0,
        sig_text="***",
        colors=colors,
    )

    f_dot_x_ctrl = np.array([-0.14, 0.14, -0.24, 0.0, 0.24, 0.0, 0.0])
    f_dot_y_ctrl = np.array([1.30, 1.30, 1.70, 1.70, 1.70, 1.90, 2.30])
    f_dot_x_trt = np.array([1.00, 1.26, 0.76, 1.00, 0.78, 1.22, 1.00, 1.00])
    f_dot_y_trt = np.array([0.20, 0.70, 0.80, 1.10, 1.40, 1.40, 1.70, 2.10])

    _draw_dot_panel(
        ax_f_dot,
        f_dot_x_ctrl, f_dot_y_ctrl,
        f_dot_x_trt, f_dot_y_trt,
        ylim=(0, 2.5),
        yticks=[0.0, 0.5, 1.0, 1.5, 2.0, 2.5],
        yticklabels=["0.0", "0.5", "1.0", "1.5", "2.0", "2.5"],
        p_text="0.0644",
        p_line_y=2.56,
        p_text_y=2.64,
        colors=colors,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
