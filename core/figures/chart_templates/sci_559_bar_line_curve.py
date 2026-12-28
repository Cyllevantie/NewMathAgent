import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = get_palette("auto")
        treat_color = pal[0]
        ctrl_color = pal[1] if len(pal) > 1 else "#4DBBD5"
    else:
        treat_color = "#B02127"
        ctrl_color = "#5E5C5D"

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        bar_colors = [cmap(v) for v in np.linspace(0.88, 0.22, 10)]
        if not has_pal:
            treat_color = cmap(0.82)
            ctrl_color = cmap(0.28)
    elif has_pal:
        bar_colors = [treat_color] * 10
    else:
        bar_colors = ["#AF181D"] * 10

    return bar_colors, treat_color, ctrl_color


def _style_axes(ax, spine_lw=1.15, tick_len=4.2, tick_w=1.15, tick_pad=3.5, label_size=10.8):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.spines["left"].set_linewidth(spine_lw)
    ax.spines["bottom"].set_linewidth(spine_lw)
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=tick_len,
        width=tick_w,
        pad=tick_pad,
        colors="#111111",
        labelsize=label_size,
    )
    ax.set_facecolor("none")


def _plot_two_groups(ax, x, y_ctrl, e_ctrl, y_treat, e_treat, ctrl_color, treat_color,
                     line_lw=1.45, err_lw=1.15, capsize=2.8, ms_ctrl=3.6, ms_treat=3.5):
    ax.errorbar(
        x, y_ctrl, yerr=e_ctrl,
        color=ctrl_color, marker="o", markersize=ms_ctrl,
        linewidth=line_lw, elinewidth=err_lw, capsize=capsize, capthick=err_lw,
        clip_on=False, zorder=3,
    )
    ax.errorbar(
        x, y_treat, yerr=e_treat,
        color=treat_color, marker="s", markersize=ms_treat,
        linewidth=line_lw, elinewidth=err_lw, capsize=capsize, capthick=err_lw,
        clip_on=False, zorder=4,
    )


def build_figure():
    bar_colors, treat_color, ctrl_color = _resolve_colors()

    fig = plt.figure(figsize=(6.84, 9.00), facecolor="#FFFFFF")
    fig.patch.set_facecolor("#FFFFFF")

    # ------------------------------------------------------------------
    # Top section header & horizontal rule
    # ------------------------------------------------------------------
    fig.text(
        0.478, 0.946, "来自 (B) 的关键特征功能类别富集",
        ha="center", va="bottom", fontsize=11.6, color="#111111",
    )
    fig.add_artist(
        Line2D([0.086, 0.888], [0.937, 0.937], transform=fig.transFigure,
               color="#1A1A1A", linewidth=1.05)
    )

    # Panel label C
    fig.text(0.046, 0.922, "C", ha="left", va="top", fontsize=20.5,
             fontweight="bold", color="#000000")

    # ------------------------------------------------------------------
    # Panel C: Horizontal enrichment bar chart
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.628, 0.692, 0.194, 0.228])
    categories = [
        "基础单元转化过程",
        "载体介导跨界面传输",
        "弱酸与复合介质转运",
        "信号编码与指令转换",
        "基础单元定向传输",
        "游离介质响应单元",
        "耦合节点下游级联传导",
        "核心三环循环",
        "能量基线稳态调控",
        "链式前体合成路径",
    ]
    scores = np.array([12.35, 8.90, 8.60, 6.90, 6.72, 6.08, 5.20, 4.52, 3.22, 1.16])
    counts = [15, 14, 11, 7, 7, 6, 10, 5, 4, 3]

    y_pos = np.arange(len(categories))[::-1]
    ax_c.barh(
        y_pos, scores, height=0.58,
        color=bar_colors, edgecolor="#141414", linewidth=1.1, zorder=3,
    )
    ax_c.set_yticks(y_pos)
    ax_c.set_yticklabels(categories, fontsize=11.0, color="#111111")
    ax_c.set_xticks([0, 5, 10, 15])
    ax_c.set_xticklabels(["0", "5", "10", "15"], fontsize=10.8, color="#111111")
    ax_c.set_xlim(0, 15.2)
    ax_c.set_ylim(-0.68, len(categories) - 0.32)
    ax_c.set_xlabel(r"$-\mathrm{Log}_{10}$ (校正 $P$)", fontsize=11.0, labelpad=3.0, color="#111111")
    _style_axes(ax_c, spine_lw=1.15, tick_len=4.5, tick_w=1.1, tick_pad=4.0, label_size=10.6)

    for yp, cnt in zip(y_pos, counts):
        ax_c.text(
            17.0, yp, str(cnt),
            ha="center", va="center", fontsize=10.8, color="#111111", clip_on=False,
        )

    # ------------------------------------------------------------------
    # Middle section header & horizontal rule
    # ------------------------------------------------------------------
    fig.text(
        0.495, 0.614, "介质与基础单元摄取动态",
        ha="center", va="bottom", fontsize=11.8, color="#111111",
    )
    fig.add_artist(
        Line2D([0.086, 0.924], [0.605, 0.605], transform=fig.transFigure,
               color="#1A1A1A", linewidth=1.05)
    )

    # Panel labels D, E, F, G
    fig.text(0.046, 0.594, "D", ha="left", va="top", fontsize=20.5,
             fontweight="bold", color="#000000")
    fig.text(0.046, 0.378, "E", ha="left", va="top", fontsize=20.5,
             fontweight="bold", color="#000000")
    fig.text(0.506, 0.594, "F", ha="left", va="top", fontsize=20.5,
             fontweight="bold", color="#000000")
    fig.text(0.506, 0.378, "G", ha="left", va="top", fontsize=20.5,
             fontweight="bold", color="#000000")

    # ------------------------------------------------------------------
    # Legend above panel D curves (clean figure-level matching reference)
    # ------------------------------------------------------------------
    leg_handles = [
        Line2D([0], [0], color=ctrl_color, marker="o", markersize=3.6, lw=1.4, label="对照组"),
        Line2D([0], [0], color=treat_color, marker="s", markersize=3.5, lw=1.4, label="处理组"),
    ]
    fig.legend(
        handles=leg_handles,
        loc="upper left",
        bbox_to_anchor=(0.205, 0.592),
        frameon=False,
        fontsize=10.8,
        handlelength=1.2,
        handletextpad=0.45,
        labelspacing=0.40,
    )

    # ------------------------------------------------------------------
    # Panel D: Top-left curve (Stream component level vs time, no x labels)
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([0.214, 0.405, 0.246, 0.132])
    x_de = np.array([0.0, 1.0, 2.0])
    y_d_ctrl = np.array([108.0, 265.0, 432.0])
    e_d_ctrl = np.array([12.0, 16.0, 56.0])
    y_d_treat = np.array([108.0, 495.0, 960.0])
    e_d_treat = np.array([12.0, 22.0, 95.0])

    _plot_two_groups(ax_d, x_de, y_d_ctrl, e_d_ctrl, y_d_treat, e_d_treat, ctrl_color, treat_color)
    ax_d.set_xlim(0.0, 2.02)
    ax_d.set_ylim(0, 1200)
    ax_d.set_xticks([0, 1, 2])
    ax_d.set_xticklabels([])
    ax_d.set_yticks([0, 400, 800, 1200])
    ax_d.set_yticklabels(["0", "400", "800", "1200"])
    ax_d.set_ylabel("流态组分水平\n(mg/dL)", fontsize=10.8, labelpad=3.5, color="#111111")
    _style_axes(ax_d, label_size=10.6)

    ax_d.text(1.0, 560, "**", ha="center", va="bottom", fontsize=10.5, color="#111111", clip_on=False)
    ax_d.text(2.0, 1085, "****", ha="center", va="bottom", fontsize=10.5, color="#111111", clip_on=False)

    # ------------------------------------------------------------------
    # Panel E: Bottom-left curve (Relative response vs time)
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.214, 0.208, 0.246, 0.132])
    y_e_ctrl = np.array([1.0, 7.2, 13.5])
    e_e_ctrl = np.array([0.3, 1.8, 2.8])
    y_e_treat = np.array([1.0, 12.1, 28.0])
    e_e_treat = np.array([0.3, 1.1, 4.5])

    _plot_two_groups(ax_e, x_de, y_e_ctrl, e_e_ctrl, y_e_treat, e_e_treat, ctrl_color, treat_color)
    ax_e.set_xlim(0.0, 2.02)
    ax_e.set_ylim(0, 35)
    ax_e.set_xticks([0, 1, 2])
    ax_e.set_xticklabels(["0", "1", "2"])
    ax_e.set_yticks([0, 5, 10, 15, 20, 25, 30, 35])
    ax_e.set_yticklabels(["0", "5", "10", "15", "20", "25", "30", "35"])
    ax_e.set_xlabel("时间 (h)", fontsize=10.8, labelpad=3.5, color="#111111")
    ax_e.set_ylabel("相对响应强度", fontsize=10.6, labelpad=6.0, color="#111111")
    _style_axes(ax_e, label_size=10.4)

    ax_e.text(1.0, 14.3, "ns", ha="center", va="bottom", fontsize=10.8, color="#111111", clip_on=False)
    ax_e.text(2.0, 33.8, "***", ha="center", va="bottom", fontsize=10.5, color="#111111", clip_on=False)

    # ------------------------------------------------------------------
    # Panel F: Top-right curve (Normalized baseline vs time)
    # ------------------------------------------------------------------
    ax_f = fig.add_axes([0.674, 0.440, 0.246, 0.130])
    x_f = np.array([0.0, 10.0, 30.0])
    y_f_ctrl = np.array([1.00, 1.06, 0.98])
    e_f_ctrl = np.array([0.03, 0.045, 0.045])
    y_f_treat = np.array([1.00, 1.325, 1.305])
    e_f_treat = np.array([0.03, 0.10, 0.115])

    _plot_two_groups(ax_f, x_f, y_f_ctrl, e_f_ctrl, y_f_treat, e_f_treat, ctrl_color, treat_color)
    ax_f.set_xlim(0.0, 30.8)
    ax_f.set_ylim(0.8, 1.6)
    ax_f.set_xticks([0, 10, 20, 30])
    ax_f.set_xticklabels(["0", "10", "20", "30"])
    ax_f.set_yticks([0.8, 1.0, 1.2, 1.4, 1.6])
    ax_f.set_yticklabels(["0.8", "1.0", "1.2", "1.4", "1.6"])
    ax_f.set_xlabel("时间 (min)", fontsize=10.8, labelpad=3.5, color="#111111")
    ax_f.set_ylabel("基础单元水平\n(基线归一化)", fontsize=10.6, labelpad=3.5, color="#111111")
    _style_axes(ax_f, label_size=10.6)

    ax_f.text(10.0, 1.445, "**", ha="center", va="bottom", fontsize=10.5, color="#111111", clip_on=False)
    ax_f.text(30.0, 1.445, "**", ha="center", va="bottom", fontsize=10.5, color="#111111", clip_on=False)

    # ------------------------------------------------------------------
    # Panel G (Top): Tracer component A vs time
    # ------------------------------------------------------------------
    ax_g1 = fig.add_axes([0.674, 0.248, 0.246, 0.128])
    x_g = np.array([0.0, 10.0, 30.0, 60.0])
    y_g1_ctrl = np.array([38.0, 193.0, 65.0, 38.0])
    e_g1_ctrl = np.array([8.0, 18.0, 17.0, 10.0])
    y_g1_treat = np.array([30.0, 268.0, 132.0, 106.0])
    e_g1_treat = np.array([10.0, 28.0, 20.0, 16.0])

    _plot_two_groups(ax_g1, x_g, y_g1_ctrl, e_g1_ctrl, y_g1_treat, e_g1_treat, ctrl_color, treat_color)
    ax_g1.set_xlim(0.0, 61.5)
    ax_g1.set_ylim(0, 300)
    ax_g1.set_xticks([0, 10, 20, 30, 40, 50, 60])
    ax_g1.set_xticklabels([])
    ax_g1.set_yticks([0, 100, 200, 300])
    ax_g1.set_yticklabels(["0", "100", "200", "300"])
    ax_g1.set_ylabel(r"$^{13}\mathrm{C}$ 标记组分 A" + "\n" + r"($\mu\mathrm{M}$)",
                     fontsize=10.4, labelpad=4.0, color="#111111")
    _style_axes(ax_g1, label_size=10.6)

    ax_g1.text(10.0, 303, "*", ha="center", va="bottom", fontsize=11.0, color="#111111", clip_on=False)
    ax_g1.text(30.0, 162, "*", ha="center", va="bottom", fontsize=11.0, color="#111111", clip_on=False)
    ax_g1.text(60.0, 132, "*", ha="center", va="bottom", fontsize=11.0, color="#111111", clip_on=False)

    # ------------------------------------------------------------------
    # Panel G (Bottom): Tracer component B vs time
    # ------------------------------------------------------------------
    ax_g2 = fig.add_axes([0.674, 0.088, 0.246, 0.128])
    y_g2_ctrl = np.array([1.0, 140.0, 82.0, 28.0])
    e_g2_ctrl = np.array([0.5, 22.0, 22.0, 8.0])
    y_g2_treat = np.array([1.0, 214.0, 158.0, 97.0])
    e_g2_treat = np.array([0.5, 24.0, 10.0, 5.0])

    _plot_two_groups(ax_g2, x_g, y_g2_ctrl, e_g2_ctrl, y_g2_treat, e_g2_treat, ctrl_color, treat_color)
    ax_g2.set_xlim(0.0, 61.5)
    ax_g2.set_ylim(0, 300)
    ax_g2.set_xticks([0, 10, 20, 30, 40, 50, 60])
    ax_g2.set_xticklabels(["0", "10", "20", "30", "40", "50", "60"])
    ax_g2.set_yticks([0, 100, 200, 300])
    ax_g2.set_yticklabels(["0", "100", "200", "300"])
    ax_g2.set_xlabel("时间 (min)", fontsize=10.8, labelpad=3.5, color="#111111")
    ax_g2.set_ylabel(r"$^{13}\mathrm{C}$ 标记组分 B" + "\n" + r"($\mu\mathrm{M}$)",
                     fontsize=10.4, labelpad=4.0, color="#111111")
    _style_axes(ax_g2, label_size=10.4)

    ax_g2.text(10.0, 248, "**", ha="center", va="bottom", fontsize=10.5, color="#111111", clip_on=False)
    ax_g2.text(30.0, 178, "**", ha="center", va="bottom", fontsize=10.5, color="#111111", clip_on=False)
    ax_g2.text(60.0, 112, "**", ha="center", va="bottom", fontsize=10.5, color="#111111", clip_on=False)

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
