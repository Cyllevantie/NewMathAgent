# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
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
    """Return (cmap, top_label_color, bottom_label_color, size_dot_color)."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    default_cmap = plt.get_cmap("magma")
    default_top = "#D9382E"
    default_bot = "#2C449B"
    default_dot = "#08080A"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        top_c = matplotlib.colors.to_hex(cmap(0.22))
        bot_c = matplotlib.colors.to_hex(cmap(0.75))
        return cmap, top_c, bot_c, default_dot

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            stops = pal[: min(5, len(pal))]
            cmap = LinearSegmentedColormap.from_list("nma_theme_cmap", stops)
            top_c = pal[0]
            bot_c = pal[1]
            return cmap, top_c, bot_c, pal[0]
        elif len(pal) == 2:
            cmap = LinearSegmentedColormap.from_list("nma_theme_cmap", [pal[0], "#FFFFFF", pal[1]])
            return cmap, pal[0], pal[1], pal[0]

    return default_cmap, default_top, default_bot, default_dot


def _size_to_area(genes: float) -> float:
    """Map gene/feature count (3..32) to scatter marker area (pt^2)."""
    return genes * 10.6


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, top_color, bot_color, legend_dot_color = _resolve_theme()
    norm = Normalize(vmin=0.0, vmax=5.0)

    # 33 pathway rows (top 11 red group, bottom 22 blue group)
    row_labels = [
        # Top group (0..10)
        "全局调制信号传导通路",
        "稳态激励响应传导通路",
        "高层拓扑结构演化过程",
        "一型外部扰动脉冲响应",
        "局部单元对扰动响应",
        "一类触发模块正向调控",
        "特征端介导的传导通路",
        "内部信号转导负向调控",
        "高能通量转换负向调控",
        "节点负载转换负向调控",
        "边界支撑层构建与演化",
        # Bottom group (11..32)
        "单元延伸组织动态调控",
        "核心单元特化状态调控",
        "单元外延链路演化调控",
        "拓扑外延链路定向引导",
        "长程主干通道定向引导",
        "延伸组织结构正向调控",
        "核心单元特化正向调控",
        "基础单元演化正向调控",
        "跨层耦合信号定向传输",
        "边界电位跃迁与失衡",
        "局域边界势能稳定调控",
        "外延链路结构持续演化",
        "一类通道门控传导调控",
        "后端耦合势能波动调控",
        "特征序列聚合负向调控",
        "超长链组份转换与迁移",
        "跨层耦合传输动态调控",
        "次级触发通道信号传导",
        "次级触发单元稳态维持",
        "全局相态收敛与固化",
        "流场传输固化与锁定",
        "系统边界稳态自平衡",
    ]
    n_red = 11

    # 15 desensitized cluster / state columns (compact labels for crisp non-overlapping display)
    col_labels = [
        "正_L6CT",
        "正_L5NP",
        "正_L6B",
        "正_A1",
        "正_A3",
        "抑_M5R",
        "抑_M5L",
        "抑_A2",
        "抑_VP",
        "支护簇",
        "前驱簇",
        "巡检簇",
        "适应簇",
        "边界簇",
        "固结簇",
    ]

    # Exact dot entries: (row_idx, col_idx, neg_log10_padj, feature_count)
    dots = [
        # col 0
        (11, 0, 2.15, 18.0),
        (12, 0, 2.12, 18.0),
        (13, 0, 2.10, 17.0),
        (14, 0, 2.08, 17.5),
        (15, 0, 1.98, 18.0),
        (16, 0, 1.95, 15.0),
        (17, 0, 1.80, 13.5),
        # col 1
        (11, 1, 3.12, 17.5),
        (12, 1, 3.92, 23.0),
        (13, 1, 2.35, 18.5),
        (14, 1, 3.20, 18.5),
        (15, 1, 3.22, 18.5),
        (16, 1, 3.22, 15.5),
        (17, 1, 3.18, 19.0),
        (18, 1, 3.30, 19.0),
        (19, 1, 3.05, 19.0),
        # col 2
        (0, 2, 2.00, 10.5),
        (1, 2, 1.95, 9.5),
        (14, 2, 2.30, 18.5),
        (15, 2, 2.30, 18.5),
        (19, 2, 4.82, 23.0),
        (20, 2, 2.40, 15.0),
        (21, 2, 2.42, 17.5),
        (22, 2, 2.12, 15.0),
        # col 3
        (11, 3, 2.20, 18.0),
        (12, 3, 2.18, 18.0),
        (13, 3, 2.00, 17.5),
        (20, 3, 2.12, 11.5),
        (23, 3, 2.28, 10.5),
        (24, 3, 2.22, 10.5),
        # col 4
        (11, 4, 2.12, 29.0),
        (12, 4, 1.62, 31.0),
        (13, 4, 2.15, 28.0),
        (14, 4, 4.32, 30.0),
        (15, 4, 4.30, 30.0),
        (16, 4, 2.82, 22.0),
        (17, 4, 2.10, 25.0),
        (18, 4, 2.08, 26.0),
        (25, 4, 2.08, 12.0),
        # col 5
        (14, 5, 3.22, 20.0),
        (15, 5, 3.22, 20.0),
        (25, 5, 1.60, 10.5),
        (26, 5, 2.58, 10.5),
        # col 6
        (27, 6, 2.08, 17.0),
        # col 7
        (14, 7, 2.28, 23.0),
        (15, 7, 2.38, 23.0),
        (19, 7, 1.98, 25.0),
        (20, 7, 2.28, 17.0),
        (21, 7, 2.40, 21.0),
        (24, 7, 1.52, 11.5),
        (25, 7, 3.78, 15.0),
        # col 8
        (25, 8, 1.98, 14.0),
        # col 9
        (2, 9, 2.52, 10.5),
        # col 10
        (14, 10, 2.75, 19.0),
        (15, 10, 2.75, 19.0),
        # col 11
        (3, 11, 4.42, 13.5),
        (4, 11, 4.28, 13.5),
        (5, 11, 3.98, 17.0),
        (6, 11, 1.38, 11.5),
        # col 12
        (6, 12, 2.88, 7.8),
        (7, 12, 1.68, 8.8),
        (8, 12, 1.66, 8.8),
        (9, 12, 1.58, 8.8),
        (11, 12, 1.58, 6.0),
        (12, 12, 1.58, 6.0),
        (13, 12, 1.58, 6.0),
        (17, 12, 1.58, 6.0),
        (18, 12, 1.58, 6.0),
        (23, 12, 1.58, 3.2),
        (24, 12, 1.58, 3.2),
        (28, 12, 4.18, 8.2),
        (29, 12, 2.88, 6.5),
        (30, 12, 1.58, 5.8),
        (31, 12, 1.58, 5.8),
        (32, 12, 1.58, 5.8),
        # col 13
        (10, 13, 1.48, 7.5),
        (22, 13, 2.52, 12.0),
        # col 14
        (30, 14, 1.98, 12.5),
        (31, 14, 1.98, 13.0),
        (32, 14, 1.98, 13.0),
    ]

    rows = np.array([d[0] for d in dots], dtype=float)
    cols = np.array([d[1] for d in dots], dtype=float)
    vals = np.array([d[2] for d in dots], dtype=float)
    sizes = np.array([_size_to_area(d[3]) for d in dots], dtype=float)

    # Exact aspect ratio 1025 x 850 (AR = 1.206)
    fig = plt.figure(figsize=(10.25, 8.50), facecolor="#FFFFFF")

    # Invisible corner anchors to lock tight bounding box aspect ratio
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.scatter([0.002, 0.998], [0.002, 0.998], s=0.5, color="#FFFFFF", alpha=0.01, edgecolors="none")

    # Main dot-matrix axes (matched proportions with spacious margins for crisp labels)
    ax = fig.add_axes([0.390, 0.200, 0.568, 0.720], facecolor="#FFFFFF")

    # Subtle grid behind markers
    ax.set_xticks(np.arange(len(col_labels)))
    ax.set_yticks(np.arange(len(row_labels)))
    ax.grid(True, which="major", color="#D5D5D8", linewidth=0.65, zorder=1)
    ax.set_axisbelow(True)

    # Scatter dots
    ax.scatter(
        cols,
        rows,
        s=sizes,
        c=vals,
        cmap=cmap,
        norm=norm,
        edgecolors="none",
        zorder=3,
    )

    # Axes limits with crisp margin matching reference
    ax.set_xlim(-0.75, len(col_labels) - 0.25)
    ax.set_ylim(len(row_labels) - 0.25, -0.75)

    # Title
    ax.set_title("演化阶段", fontsize=12.2, fontweight="normal", color="#111111", pad=11)

    # Tick styling (rotated 68 deg keeps slanted aesthetic while guaranteeing zero AABB overlap)
    ax.set_xticklabels(col_labels, rotation=68, ha="right", rotation_mode="anchor", fontsize=9.2, color="#111111")
    ax.set_yticklabels(row_labels, fontsize=10.6)
    for idx, lbl in enumerate(ax.get_yticklabels()):
        lbl.set_color(top_color if idx < n_red else bot_color)

    ax.tick_params(axis="x", which="major", direction="out", length=4.0, width=0.85, pad=4, color="#222222")
    ax.tick_params(axis="y", which="major", direction="out", length=4.0, width=0.85, pad=5, color="#222222")

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#1A1A1A")
        spine.set_linewidth(0.95)

    # Bottom-left colorbar legend: -log10[Padj]
    cax = fig.add_axes([0.052, 0.178, 0.165, 0.042])
    sm = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="horizontal", ticks=[1, 2, 3, 4])
    cb.outline.set_visible(False)
    cb.ax.tick_params(axis="x", direction="out", length=0, pad=5, labelsize=10.2, colors="#111111")
    cb.ax.set_title(r"$-\log_{10}[P_{\mathrm{adj}}]$", fontsize=11.0, color="#111111", pad=6)

    # Bottom-left size legend: 特征数 (10, 20, 30)
    leg_ax = fig.add_axes([0.030, 0.038, 0.235, 0.105], frameon=False)
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.set_xticks([])
    leg_ax.set_yticks([])

    leg_ax.text(0.45, 0.80, "特征数", ha="center", va="center", fontsize=10.8, color="#111111")

    sample_counts = [10, 20, 30]
    x_positions = [0.09, 0.40, 0.74]
    text_offsets = [0.075, 0.098, 0.118]
    for cnt, xp, dx in zip(sample_counts, x_positions, text_offsets):
        leg_ax.scatter([xp], [0.34], s=_size_to_area(cnt), color=legend_dot_color, edgecolors="none", zorder=3)
        leg_ax.text(xp + dx, 0.34, str(cnt), ha="left", va="center", fontsize=10.2, color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
