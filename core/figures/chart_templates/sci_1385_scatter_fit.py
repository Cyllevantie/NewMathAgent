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


def resolve_colors():
    """Return colors matching reference by default, or recolored palette/cmap when requested."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_old_fill = cmap(0.22)
        c_old_line = cmap(0.18)
        c_new_fill = cmap(0.78)
        c_new_line = cmap(0.82)
        c_edge = "#1A1A1A"
        recolored = True
    elif pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#E64B35", "#3C5488"]
        c_old_fill = pal[0]
        c_old_line = pal[0]
        c_new_fill = pal[1]
        c_new_line = pal[1]
        c_edge = "#1A1A1A"
        recolored = True
    else:
        # Exact colors extracted from the reference image
        c_old_fill = "#F5C373"
        c_old_line = "#F4B031"
        c_new_fill = "#71B3B3"
        c_new_line = "#2E9A9B"
        c_edge = "#1A1A1A"
        recolored = False

    return c_old_fill, c_old_line, c_new_fill, c_new_line, c_edge, recolored


def main():
    c_old_fill, c_old_line, c_new_fill, c_new_line, c_edge, recolored = resolve_colors()

    # Group A (M-旧型, circles): hollow = 特征 -, amber filled = 特征 +
    old_neg = np.array([
        [126.0, 46.5], [126.0, 43.5],
        [126.0, 15.8], [127.0, 12.8], [130.0, 12.2], [133.0, 15.2],
        [135.0, 11.4], [137.0, 13.8], [141.0, 23.2], [141.0, 13.2],
        [141.0, 9.6],  [142.0, 5.8],  [143.0, 12.6], [143.0, 7.1],
        [145.0, 15.6], [146.5, 18.2], [149.0, 28.5], [150.0, 13.5],
        [152.5, 18.4], [155.0, 8.2],  [156.5, 12.4], [159.0, 10.2],
        [160.2, 13.4], [161.2, 6.4],  [176.2, 14.2], [179.2, 15.1],
        [180.0, 13.2], [180.2, 7.5],  [185.0, 36.8], [186.2, 44.6],
        [210.0, 8.0],
    ], dtype=float)

    old_pos = np.array([
        [105.9, 51.6], [119.0, 26.2], [126.2, 19.5], [128.5, 5.7],
        [128.5, 9.3],  [129.0, 13.0], [143.5, 9.0],  [152.4, 13.7],
        [157.1, 55.1], [157.5, 18.2], [158.0, 7.5],  [165.2, 31.5],
        [165.2, 35.1], [179.0, 12.8], [180.1, 22.9], [180.1, 27.0],
        [186.5, 9.8],  [248.5, 45.8],
    ], dtype=float)

    # Group B (M-新型, squares): hollow = 特征 -, teal filled = 特征 +
    new_neg = np.array([
        [140.0, 40.0], [157.0, 43.8], [164.0, 37.6], [171.0, 42.0],
        [178.0, 54.4], [188.0, 52.8], [189.0, 44.5],
        [193.0, 34.2], [193.0, 47.0], [193.0, 53.6],
        [198.0, 41.2], [198.0, 43.2], [198.0, 46.2], [198.0, 49.0],
        [198.0, 52.5], [198.0, 60.2], [198.0, 64.5], [198.0, 66.0],
        [200.0, 45.2], [200.0, 51.8], [206.0, 42.5], [207.0, 47.0],
        [208.0, 51.5], [214.0, 46.8], [214.0, 51.5],
        [221.0, 36.6], [221.0, 38.0], [222.0, 24.4], [225.0, 51.0],
        [230.0, 24.2], [230.0, 50.8], [241.0, 45.8], [242.0, 37.8],
        [255.0, 62.8], [262.0, 62.4], [283.0, 50.6], [309.0, 68.7],
        [358.0, 53.4],
    ], dtype=float)

    new_pos = np.array([
        [165.2, 32.5], [229.0, 43.7], [243.3, 72.1],
        [273.3, 38.3], [273.3, 45.1], [273.5, 61.9],
    ], dtype=float)

    # Exact regression line fits extracted from reference
    x_line_old = np.array([96.3, 260.0])
    y_line_old = 0.01716 * x_line_old + 17.700

    x_line_new = np.array([136.9, 369.0])
    y_line_new = 0.09043 * x_line_new + 28.680

    # Square-ish Nature canvas matching reference AR=0.985
    fig = plt.figure(figsize=(5.73, 5.82), dpi=240, facecolor="#FFFFFF")
    # Axes rect chosen so tight bbox stays close to AR=0.985 with crisp margins
    ax = fig.add_axes([0.235, 0.225, 0.675, 0.595], facecolor="#FFFFFF")

    # Regression lines first (behind markers, matching reference layering)
    ax.plot(
        x_line_old, y_line_old,
        color=c_old_line, linewidth=2.8, solid_capstyle="round", zorder=1
    )
    ax.plot(
        x_line_new, y_line_new,
        color=c_new_line, linewidth=2.8, solid_capstyle="round", zorder=2
    )

    # Hollow markers (transparent interior, crisp dark outline)
    edge_neg_old = c_old_line if recolored else c_edge
    edge_neg_new = c_new_line if recolored else c_edge
    ax.scatter(
        new_neg[:, 0], new_neg[:, 1],
        marker="s", s=108, facecolors="none", edgecolors=edge_neg_new,
        linewidths=1.0, zorder=3
    )
    ax.scatter(
        old_neg[:, 0], old_neg[:, 1],
        marker="o", s=98, facecolors="none", edgecolors=edge_neg_old,
        linewidths=1.0, zorder=4
    )

    # Filled markers with slight translucency to reproduce olive overlap at (165.2, 31.5)
    ax.scatter(
        new_pos[:, 0], new_pos[:, 1],
        marker="s", s=112, facecolors=c_new_fill, edgecolors=c_edge,
        linewidths=0.95, alpha=0.88, zorder=5
    )
    ax.scatter(
        old_pos[:, 0], old_pos[:, 1],
        marker="o", s=102, facecolors=c_old_fill, edgecolors=c_edge,
        linewidths=0.95, alpha=0.86, zorder=6
    )

    # Axes styling (Nature L-frame)
    ax.set_xlim(0, 400)
    ax.set_ylim(0, 80)
    ax.set_xticks([0, 100, 200, 300, 400])
    ax.set_yticks([0, 20, 40, 60, 80])
    ax.tick_params(
        axis="both", which="major", direction="out",
        length=5.5, width=0.95, color="#1A1A1A", labelcolor="#1A1A1A",
        labelsize=13.5, pad=6
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)

    ax.set_xlabel("启动后稳定运行\n时长 (天)", fontsize=14, color="#1A1A1A", labelpad=10, linespacing=1.22)
    ax.set_ylabel("系统负载率 (%)", fontsize=14, color="#1A1A1A", labelpad=10)

    # Direct inline legends (desensitized Chinese, borderless, exact positions)
    # Top-left: M-旧型
    lx_left_text = 14
    lx_left_mark = 107
    ax.text(lx_left_text, 91.5, "$M$-旧型", fontsize=13.5, color="#1A1A1A",
            va="center", ha="left", clip_on=False)
    ax.text(lx_left_text, 83.6, "特征 $-$", fontsize=13.2, color="#1A1A1A",
            va="center", ha="left", clip_on=False)
    ax.plot(lx_left_mark, 83.6, marker="o", markersize=10.0,
            markerfacecolor="#FFFFFF", markeredgecolor=edge_neg_old,
            markeredgewidth=1.0, linestyle="none", clip_on=False, zorder=8)
    ax.text(lx_left_text, 75.7, "特征 $+$", fontsize=13.2, color="#1A1A1A",
            va="center", ha="left", clip_on=False)
    ax.plot(lx_left_mark, 75.7, marker="o", markersize=10.0,
            markerfacecolor=c_old_fill, markeredgecolor=c_edge,
            markeredgewidth=0.95, linestyle="none", clip_on=False, zorder=8)

    # Bottom-right: M-新型
    lx_right_text = 300
    lx_right_mark = 392
    ax.text(lx_right_text, 25.8, "$M$-新型", fontsize=13.5, color="#1A1A1A",
            va="center", ha="left", clip_on=False)
    ax.text(lx_right_text, 17.5, "特征 $-$", fontsize=13.2, color="#1A1A1A",
            va="center", ha="left", clip_on=False)
    ax.plot(lx_right_mark, 17.5, marker="s", markersize=9.6,
            markerfacecolor="#FFFFFF", markeredgecolor=edge_neg_new,
            markeredgewidth=1.0, linestyle="none", clip_on=False, zorder=8)
    ax.text(lx_right_text, 9.1, "特征 $+$", fontsize=13.2, color="#1A1A1A",
            va="center", ha="left", clip_on=False)
    ax.plot(lx_right_mark, 9.1, marker="s", markersize=9.6,
            markerfacecolor=c_new_fill, markeredgecolor=c_edge,
            markeredgewidth=0.95, linestyle="none", clip_on=False, zorder=8)

    # Panel label "d" aligned with the top of M-旧型
    fig.text(0.065, 0.922, "d", fontsize=22, fontweight="bold", color="#1A1A1A",
             va="top", ha="left")

    # Small bottom margin anchor text is unnecessary; keep clean layout and save
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
