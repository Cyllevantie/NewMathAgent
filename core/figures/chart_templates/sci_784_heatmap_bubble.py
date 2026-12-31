# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize, to_hex
from matplotlib.offsetbox import AnchoredOffsetbox, HPacker, TextArea
from matplotlib.patches import Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        accent_color = to_hex(cmap(0.88))
        legend_dot_color = to_hex(cmap(0.14))
        legend_edge_color = to_hex(cmap(0.05))
    elif env_pal or env_custom:
        pal = get_palette("auto")
        low_c = pal[0]
        high_c = pal[1] if len(pal) > 1 else "#E15643"
        accent_color = high_c
        legend_dot_color = pal[2] if len(pal) > 2 else low_c
        legend_edge_color = low_c
        cmap = LinearSegmentedColormap.from_list(
            "theme_div",
            [(0.0, low_c), (0.50, "#FFFFFF"), (1.0, high_c)],
            N=256,
        )
    else:
        accent_color = "#D9231B"
        legend_dot_color = "#2C2926"
        legend_edge_color = "#646462"
        cmap = LinearSegmentedColormap.from_list(
            "ref_div_bwr",
            [
                (0.00, "#3D6FB4"),
                (0.22, "#7396CB"),
                (0.39, "#BDCEE6"),
                (0.52, "#FFFFFF"),
                (0.69, "#F6B8AD"),
                (0.82, "#ED8878"),
                (0.92, "#E15643"),
                (1.00, "#DF2B13"),
            ],
            N=256,
        )
    return cmap, accent_color, legend_dot_color, legend_edge_color


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, accent_color, legend_dot_color, legend_edge_color = _resolve_theme()

    # Ordered from bottom (y=0) to top (y=11), mirroring the reference dot plot layout
    labels = [
        "通道 C5",
        "核心 P01",
        "节点 T1b",
        "通道 C12",
        "通道 C16",
        "模块 K5",
        "模块 K22",
        "模块 K24",
        "指标 S6",
        "通道 C1",
        "通道 C3",
        "指标 S1b",
    ]
    highlight_idx = 1  # "核心 P01" highlighted in accent red

    # Color values mapped to diverging scale [-3.15, 2.75] (0 is white)
    log2_fc = np.array([
        2.28,  # 通道 C5  (small, deep red-orange)
        1.48,  # 核心 P01 (large, salmon-coral)
        0.92,  # 节点 T1b (medium-large, soft peach-pink)
        0.90,  # 通道 C12 (medium, soft pink)
        0.48,  # 通道 C16 (small-medium, very pale blush)
        0.55,  # 模块 K5  (tiny, pale blush)
        0.85,  # 模块 K22 (small, pale pink)
        1.00,  # 模块 K24 (medium, peach-pink)
        1.46,  # 指标 S6  (small-medium, coral)
        1.06,  # 通道 C1  (medium-large, soft peach-pink)
        2.06,  # 通道 C3  (largest, deep coral-red)
        1.74,  # 指标 S1b (very large, medium-deep coral-red)
    ], dtype=float)

    # Size values mapped on the -log10 adjusted P scale (legend: 5, 10, 15, 20)
    neg_log10_p = np.array([
        3.5,   # 通道 C5
        14.2,  # 核心 P01
        12.4,  # 节点 T1b
        7.6,   # 通道 C12
        4.4,   # 通道 C16
        1.7,   # 模块 K5
        3.2,   # 模块 K22
        6.6,   # 模块 K24
        5.8,   # 指标 S6
        11.2,  # 通道 C1
        21.2,  # 通道 C3
        19.6,  # 指标 S1b
    ], dtype=float)

    norm = Normalize(vmin=-3.15, vmax=2.75)
    area_scale = 64.0  # pt^2 per unit of -log10 adjusted P

    fig = plt.figure(figsize=(6.6, 8.46), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio when saving with bbox_inches="tight"
    fig.add_artist(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            facecolor="none",
            edgecolor="#FFFFFF",
            linewidth=0.2,
            zorder=-20,
        )
    )

    # Panel label "G"
    fig.text(
        0.048,
        0.955,
        "G",
        fontsize=31,
        fontweight="bold",
        color="#2C2926",
        ha="left",
        va="top",
    )

    # 3-line title with colored suffix on line 3
    title_cx = 0.525
    fig.text(
        title_cx,
        0.946,
        "全局特征分析",
        fontsize=18.5,
        color="#2C2926",
        ha="center",
        va="center",
    )
    fig.text(
        title_cx,
        0.908,
        "显著增强的关键指标",
        fontsize=18.5,
        color="#2C2926",
        ha="center",
        va="center",
    )

    # Line 3 using HPacker so black prefix and accent suffix never overlap
    t_prefix = TextArea(
        "高响应组 vs 低响应组 ",
        textprops={"fontsize": 18.0, "color": "#2C2926"},
    )
    t_suffix = TextArea(
        "Φ簇",
        textprops={"fontsize": 18.0, "color": accent_color},
    )
    packed = HPacker(children=[t_prefix, t_suffix], align="baseline", pad=0, sep=2)
    title_ax = fig.add_axes([0.14, 0.850, 0.77, 0.044], frameon=False)
    title_ax.set_xticks([])
    title_ax.set_yticks([])
    ab = AnchoredOffsetbox(
        loc="center",
        child=packed,
        pad=0.0,
        frameon=False,
        bbox_to_anchor=(0.50, 0.50),
        bbox_transform=title_ax.transAxes,
        borderpad=0.0,
    )
    title_ax.add_artist(ab)

    # Main dot plot axis (single column centered at x=0)
    ax = fig.add_axes([0.382, 0.045, 0.242, 0.785])
    ax.set_facecolor("#FFFFFF")

    y_pos = np.arange(len(labels), dtype=float)
    x_pos = np.zeros_like(y_pos)

    ax.scatter(
        x_pos,
        y_pos,
        s=neg_log10_p * area_scale,
        c=log2_fc,
        cmap=cmap,
        norm=norm,
        edgecolors="#E5E1E1",
        linewidths=0.65,
        zorder=3,
    )

    ax.set_xlim(-0.56, 0.56)
    ax.set_ylim(-0.62, len(labels) - 0.36)
    ax.set_xticks([])
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=17.5, color="#2C2926")
    for idx, tick_lbl in enumerate(ax.get_yticklabels()):
        if idx == highlight_idx:
            tick_lbl.set_color(accent_color)

    ax.tick_params(axis="y", which="major", length=5.0, width=1.8, color="#2C2926", pad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#2C2926")
    ax.spines["left"].set_linewidth(1.9)
    ax.spines["bottom"].set_color("#2C2926")
    ax.spines["bottom"].set_linewidth(1.9)

    # Colorbar legend (top-right)
    cax = fig.add_axes([0.680, 0.556, 0.056, 0.186])
    grad = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    cax.imshow(
        grad,
        aspect="auto",
        origin="lower",
        cmap=cmap,
        extent=[0.0, 1.0, norm.vmin, norm.vmax],
        interpolation="bilinear",
    )
    cax.set_xticks([])
    cax.set_yticks([-3, -2, -1, 0, 1, 2])
    cax.yaxis.tick_right()
    cax.set_yticklabels(["−3", "−2", "−1", "0", "1", "2"], fontsize=17.5, color="#2C2926")
    # Short white notches inside the right edge, matching the reference colorbar
    cax.tick_params(
        axis="y",
        which="major",
        direction="in",
        length=6.0,
        width=1.4,
        color="#FFFFFF",
        pad=10,
    )
    for sp in cax.spines.values():
        sp.set_visible(False)

    fig.text(
        0.735,
        0.768,
        r"$\log_2$ 倍数变化",
        fontsize=17.5,
        color="#2C2926",
        ha="center",
        va="bottom",
    )

    # Size legend (bottom-right)
    fig.text(
        0.732,
        0.340,
        r"$-\log_{10}$ 校正 $P$",
        fontsize=17.5,
        color="#2C2926",
        ha="center",
        va="bottom",
    )

    leg_ax = fig.add_axes([0.640, 0.098, 0.240, 0.232], frameon=False)
    leg_ax.set_xlim(0.0, 1.0)
    leg_ax.set_ylim(-0.62, 3.45)
    leg_ax.set_xticks([])
    leg_ax.set_yticks([])

    size_vals = np.array([20, 15, 10, 5], dtype=float)
    size_y = np.array([-0.02, 1.08, 2.08, 2.94], dtype=float)
    size_x = np.full_like(size_y, 0.34)

    leg_ax.scatter(
        size_x,
        size_y,
        s=size_vals * area_scale,
        color=legend_dot_color,
        edgecolors=legend_edge_color,
        linewidths=0.9,
        zorder=3,
    )

    for yv, sv in zip(size_y, size_vals):
        leg_ax.text(
            0.70,
            yv,
            f"{int(sv)}",
            fontsize=17.5,
            color="#2C2926",
            ha="center",
            va="center",
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
