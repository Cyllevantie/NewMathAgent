import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from scipy.stats import gaussian_kde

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
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())
    is_recolor = has_discrete or has_cmap

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#2A6F97", "#E64B35"]
        c_ctrl, c_treat = pal[0], pal[1]
        c_dot_ctrl, c_dot_treat = pal[0], pal[1]
        fill_ctrl = mcolors.to_rgba(c_ctrl, 0.42)
        fill_treat = mcolors.to_rgba(c_treat, 0.42)
        err_ctrl, err_treat = c_ctrl, c_treat
        star_color = c_treat
    elif has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        c_ctrl = mcolors.to_hex(cmap(0.25))
        c_treat = mcolors.to_hex(cmap(0.80))
        c_dot_ctrl, c_dot_treat = c_ctrl, c_treat
        fill_ctrl = mcolors.to_rgba(c_ctrl, 0.42)
        fill_treat = mcolors.to_rgba(c_treat, 0.42)
        err_ctrl, err_treat = c_ctrl, c_treat
        star_color = c_treat
    else:
        c_ctrl = "#000000"
        c_treat = "#EE1111"
        c_dot_ctrl = "#000000"
        c_dot_treat = "#000000"
        fill_ctrl = "#FFFFFF"
        fill_treat = "#FFFFFF"
        err_ctrl = "#000000"
        err_treat = "#000000"
        star_color = "#000000"

    return {
        "is_recolor": is_recolor,
        "c_ctrl": c_ctrl,
        "c_treat": c_treat,
        "c_dot_ctrl": c_dot_ctrl,
        "c_dot_treat": c_dot_treat,
        "fill_ctrl": fill_ctrl,
        "fill_treat": fill_treat,
        "err_ctrl": err_ctrl,
        "err_treat": err_treat,
        "star_color": star_color,
    }


def _style_prism_axes(ax):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(2.0)
    ax.spines["bottom"].set_linewidth(2.0)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=6.0,
        width=2.0,
        colors="#000000",
        pad=5,
    )
    ax.set_facecolor("#FFFFFF")


def _draw_truncated_violin(ax, x_pos, data, edge_color, fill_color, max_half_width=0.28, bw_method=0.42):
    y_min = float(np.min(data))
    y_max = float(np.max(data))
    y_grid = np.linspace(y_min, y_max, 240)
    kde = gaussian_kde(data, bw_method=bw_method)
    dens = kde(y_grid)
    dens_scaled = dens / np.max(dens) * max_half_width

    # Close polygon cleanly at y_min and y_max for Prism truncated violin style
    xs = np.concatenate([x_pos - dens_scaled, (x_pos + dens_scaled)[::-1]])
    ys = np.concatenate([y_grid, y_grid[::-1]])
    ax.fill(xs, ys, facecolor=fill_color, edgecolor=edge_color, linewidth=1.6, zorder=2, joinstyle="round")

    # Quartile and median lines clipped to local violin half-width
    q25, q50, q75 = np.percentile(data, [25, 50, 75])
    for val, ls, lw in [(q25, (0, (1.4, 1.8)), 1.35), (q50, (0, (3.2, 2.0)), 1.6), (q75, (0, (1.4, 1.8)), 1.35)]:
        hw = float(kde(val)[0]) / np.max(dens) * max_half_width
        hw = max(hw - 0.012, 0.03)
        ax.plot(
            [x_pos - hw, x_pos + hw],
            [val, val],
            color=edge_color,
            linestyle=ls,
            linewidth=lw,
            solid_capstyle="butt",
            zorder=3,
        )


def _draw_bar_scatter_panel(
    ax,
    vals_ctrl,
    vals_treat,
    jitter_ctrl,
    jitter_treat,
    ylabel,
    ylim,
    yticks,
    yticklabels,
    bracket_y0,
    bracket_y1,
    star_y,
    xlabels,
    colors,
    bar_width=0.62,
):
    mean_c = float(np.mean(vals_ctrl))
    sd_c = float(np.std(vals_ctrl, ddof=1))
    mean_t = float(np.mean(vals_treat))
    sd_t = float(np.std(vals_treat, ddof=1))

    # Bars (hollow white in default mode, softly tinted in recolor mode)
    ax.bar(
        0.0,
        mean_c,
        width=bar_width,
        facecolor=colors["fill_ctrl"],
        edgecolor=colors["c_ctrl"],
        linewidth=1.85,
        zorder=2,
    )
    ax.bar(
        1.0,
        mean_t,
        width=bar_width,
        facecolor=colors["fill_treat"],
        edgecolor=colors["c_treat"],
        linewidth=1.85,
        zorder=2,
    )

    # Upper-only SD error bars
    cap_half = 0.145
    for xp, m_val, sd_val, ec in [
        (0.0, mean_c, sd_c, colors["err_ctrl"]),
        (1.0, mean_t, sd_t, colors["err_treat"]),
    ]:
        top = m_val + sd_val
        ax.plot([xp, xp], [m_val, top], color=ec, linewidth=1.6, zorder=3)
        ax.plot([xp - cap_half, xp + cap_half], [top, top], color=ec, linewidth=1.6, zorder=3)

    # Individual replicate scatter points
    ax.scatter(
        0.0 + np.asarray(jitter_ctrl),
        vals_ctrl,
        s=58,
        color=colors["c_dot_ctrl"],
        edgecolors="none",
        zorder=4,
    )
    ax.scatter(
        1.0 + np.asarray(jitter_treat),
        vals_treat,
        s=58,
        color=colors["c_dot_treat"],
        edgecolors="none",
        zorder=4,
    )

    # Significance bracket and asterisk
    ax.plot(
        [0.0, 0.0, 1.0, 1.0],
        [bracket_y0, bracket_y1, bracket_y1, bracket_y0],
        color="#000000" if not colors["is_recolor"] else colors["star_color"],
        linewidth=1.5,
        clip_on=False,
        zorder=5,
    )
    ax.text(
        0.5,
        star_y,
        "*",
        ha="center",
        va="bottom",
        fontsize=20,
        fontweight="bold",
        color=colors["star_color"],
        clip_on=False,
    )

    ax.set_xlim(-0.62, 1.62)
    ax.set_ylim(*ylim)
    ax.set_xticks([0.0, 1.0])
    ax.set_xticklabels(xlabels, rotation=90, ha="center", va="top", fontsize=14, color="#000000")
    ax.set_yticks(yticks)
    ax.set_yticklabels(yticklabels, fontsize=14, color="#000000")
    ax.set_ylabel(ylabel, fontsize=14.5, color="#000000", labelpad=8, linespacing=1.18)
    ax.set_title("系统 M", fontsize=15.5, color="#000000", pad=26)
    _style_prism_axes(ax)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    # Exact target aspect ratio: 1359 / 830 = 1.637
    fig = plt.figure(figsize=(8.19, 5.00), facecolor="#FFFFFF")

    # Manual axes positioning matching reference spacing (3 narrow tall panels)
    y_bot = 0.255
    ax_h = 0.470
    ax_w = 0.132
    x_positions = [0.185, 0.515, 0.822]

    ax_e = fig.add_axes([x_positions[0], y_bot, ax_w, ax_h])
    ax_f = fig.add_axes([x_positions[1], y_bot, ax_w, ax_h])
    ax_g = fig.add_axes([x_positions[2], y_bot, ax_w, ax_h])

    # Panel E: Truncated violin plots (percentage metric)
    ctrl_e = np.array([
        11.6, 14.2, 16.8, 18.2, 19.3, 20.6, 21.8, 22.9, 24.4,
        26.6, 28.4, 31.2, 33.8, 34.8, 35.8, 36.6, 37.8, 39.0,
    ])
    treat_e = np.array([
        45.2, 51.0, 56.5, 61.5, 66.2, 68.8, 69.8, 70.3, 70.8,
        71.4, 72.0, 72.8, 73.5, 74.0, 74.6, 75.0, 75.5, 76.0,
    ])
    _draw_truncated_violin(
        ax_e, 0.0, ctrl_e, colors["c_ctrl"], colors["fill_ctrl"], max_half_width=0.28, bw_method=0.40
    )
    _draw_truncated_violin(
        ax_e, 1.0, treat_e, colors["c_treat"], colors["fill_treat"], max_half_width=0.28, bw_method=0.42
    )
    ax_e.text(
        1.0,
        79.5,
        "****",
        ha="center",
        va="bottom",
        fontsize=17,
        fontweight="bold",
        color=colors["star_color"],
        clip_on=False,
    )
    ax_e.set_xlim(-0.65, 1.65)
    ax_e.set_ylim(0, 100)
    ax_e.set_xticks([0.0, 1.0])
    ax_e.set_xticklabels(["对照组", "激励组-B"], rotation=90, ha="center", va="top", fontsize=14, color="#000000")
    ax_e.set_yticks([0, 20, 40, 60, 80, 100])
    ax_e.set_yticklabels(["0", "20", "40", "60", "80", "100"], fontsize=14, color="#000000")
    ax_e.set_ylabel("特征 A 信号\n占比 (%)", fontsize=14.5, color="#000000", labelpad=8, linespacing=1.18)
    ax_e.set_title("系统 M", fontsize=15.5, color="#000000", pad=26)
    _style_prism_axes(ax_e)

    # Panel F: Bar + individual scatter points (response mean metric)
    vals_f_ctrl = np.array([410.0, 460.0, 540.0])
    jit_f_ctrl = np.array([-0.24, 0.24, 0.0])
    vals_f_treat = np.array([875.0, 975.0, 1295.0])
    jit_f_treat = np.array([0.0, 0.0, 0.0])
    _draw_bar_scatter_panel(
        ax_f,
        vals_f_ctrl,
        vals_f_treat,
        jit_f_ctrl,
        jit_f_treat,
        ylabel="指标 C 均值\n(有效子集 $S^-$ 内)",
        ylim=(0, 1500),
        yticks=[0, 500, 1000, 1500],
        yticklabels=["0", "500", "1000", "1500"],
        bracket_y0=1350,
        bracket_y1=1420,
        star_y=1425,
        xlabels=["基准组", "激励组-B"],
        colors=colors,
    )

    # Panel G: Bar + individual scatter points (relative fold change metric)
    vals_g_ctrl = np.array([0.74, 0.82, 1.01, 1.41])
    jit_g_ctrl = np.array([-0.27, 0.27, 0.0, 0.0])
    vals_g_treat = np.array([1.28, 1.61, 1.66, 2.15])
    jit_g_treat = np.array([0.0, 0.27, -0.27, 0.0])
    _draw_bar_scatter_panel(
        ax_g,
        vals_g_ctrl,
        vals_g_treat,
        jit_g_ctrl,
        jit_g_treat,
        ylabel="相对指标 $\\beta$ 水平\n(变化倍率)",
        ylim=(0.0, 2.5),
        yticks=[0.0, 0.5, 1.0, 1.5, 2.0, 2.5],
        yticklabels=["0.0", "0.5", "1.0", "1.5", "2.0", "2.5"],
        bracket_y0=2.22,
        bracket_y1=2.34,
        star_y=2.35,
        xlabels=["基准组", "激励组-B"],
        colors=colors,
    )

    # Bold uppercase panel tags positioned above and left of each y-axis block
    for label, x_fig in [("E", 0.032), ("F", 0.348), ("G", 0.675)]:
        fig.text(x_fig, 0.848, label, fontsize=22, fontweight="bold", ha="left", va="bottom", color="#000000")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
