import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _build_default_cmap():
    stops = [
        (0.00, "#FFFFFF"),
        (0.10, "#F5F8FD"),
        (0.28, "#DCE6F6"),
        (0.46, "#C4D3EB"),
        (0.62, "#CFC5D2"),
        (0.78, "#DAB7B8"),
        (0.92, "#DD9F99"),
        (1.00, "#D88E88"),
    ]
    return mcolors.LinearSegmentedColormap.from_list("cell_soft_div", stops, N=256)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    recolor_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    recolor_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if recolor_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal = pal + pal
        set_colors = [pal[0], pal[1], pal[2], pal[3], pal[4]]
        upset_bar_color = pal[0]
        upset_dot_on = pal[0]
        upset_dot_off = "#D8DDE6"
        stripe_color = "#F3F5F8"
    else:
        # Exact sampled palette from reference (top to bottom: Plants, Foods, Rodents, Microbes, Humans)
        set_colors = ["#41823B", "#342E88", "#A4D0ED", "#852F60", "#DDD185"]
        upset_bar_color = "#393939"
        upset_dot_on = "#393939"
        upset_dot_off = "#E2E2E2"
        stripe_color = "#F7F7F7"

    if recolor_cmap:
        cmap = plt.get_cmap(recolor_cmap)
    else:
        cmap = _build_default_cmap()

    # ── Panel A data: 14 major domains (Phylum) -> 28 sub-clusters (Class) ──
    phylum_groups = [
        ("核心簇群-A", ["关联亚簇-1", "主干亚簇-2"]),
        ("骨干簇群-B", ["闭环亚簇-1", "杆状亚簇-2", "织构亚簇-3", "边缘亚簇-4", "反向亚簇-5"]),
        ("耐受簇群-C", ["稳态亚簇-1"]),
        ("光驱簇群-D", ["蓝频亚簇-1"]),
        ("泛用簇群-E", ["α-耦合亚簇", "β-耦合亚簇", "γ-耦合亚簇"]),
        ("链式簇群-F", ["ε-链路亚簇"]),
        ("螺旋簇群-G", ["旋进亚簇-1"]),
        ("聚合簇群-H", ["并网亚簇-1"]),
        ("基质簇群-I", ["表层亚簇-1", "主效亚簇-2", "黄频亚簇-3"]),
        ("层析簇群-J", ["微结亚簇-1"]),
        ("囊状簇群-K", ["轻载亚簇-1", "匀散亚簇-2", "缓变亚簇-3", "暗态亚簇-4", "点阵亚簇-5", "分裂亚簇-6"]),
        ("支撑簇群-L", ["矩阵亚簇-1"]),
        ("网状簇群-M", ["分枝亚簇-1"]),
        ("古型簇群-N", ["原初亚簇-1"]),
    ]

    classes = [c for _, cs in phylum_groups for c in cs]

    features = [
        "联合缓冲量", "平衡响应值", "聚散度指数", "旁路偏移项", "峰偏特征量",
        "核心基准项", "简并基线项", "桥接耦合量", "宽谱迁移量", "极性驱动项",
        "主态蓄能项", "支链增益项", "阻尼控制项", "长程扩散项", "双态调节项",
        "环状保持项", "二阶偏移项", "稳态阈值项", "轻态转换项", "双峰共振项",
        "均值漂移项", "次态耦合项", "对称/折算项", "中心载荷项", "极值/同构项",
        "耗散通量项", "衰变速率项", "循环反馈项", "交联阻抗项", "回流增益项",
        "缓冲电导项", "瞬态激励项", "三阶偏移项", "远端衰减项",
    ]

    # Exact 28x34 matrix extracted from the reference heatmap (normalized 0..1)
    mat = np.array([
        [0,0,0,0,0,0.76,0,0,0,0,0,0,0.19,0.24,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.95,0.30,0.30,0.47,0.52,0.47,0.56,0.36,0.79,0.90,0.36,0.24,0.24,0.36,0.52,0.36,0.36,0.39,0.36,0.36,0,0,0.19,0,0,0.06,0.12,0.52,0.39],
        [0,0,0,0,0,0.76,0.24,0.30,0.30,0.24,0.19,0.39,0.47,0.52,0.61,0.19,0,0,0,0,0,0,0.06,0,0,0,0,0,0,0,0,0.06,0,0],
        [0,0,0,0,0.36,0.95,0.36,0.36,0.47,0.56,0.61,0.76,0.47,0.68,0.68,0.19,0,0,0.52,0.39,0.24,0.47,0.39,0.56,0.56,0,0,0.24,0,0,0,0,0.06,0],
        [0,0,0,0,0,0.52,0,0,0,0,0.12,0,0.19,0.30,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0.12,0.39,0,0,0,0,0,0,0.19,0.12,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.47,0,0,0.12,0,0,0.06,0.12,0.30,0.24,0.19,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.19,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0.19,0.36,0,0,0,0,0,0.12,0,0,0,0,0,0,0.12,0.52,0.68,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.36,0,0,0,0,0,0.19,0,0.47,0,0,0,0,0,0,0,0.12,0.36,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0.06,0,0.84,0,0.36,0.79,0.39,0.52,0.79,0.61,0.76,0.84,0,0,0,0,0,0,0,0.12,0.52,0.47,0.12,0.39,0.56,0,0,0,0,0,0],
        [0,0,0,0,0,0.95,0.24,0.52,0.47,0.39,0.36,0.61,0.52,0.84,0.76,0.19,0.06,0.19,0,0.19,0.30,0.68,0.30,0.36,0.30,0.47,0.06,0.24,0,0,0.12,0,0,0],
        [0,0,0,0,0,0.36,0,0,0,0,0,0,0.06,0.06,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.56,0,0,0,0,0,0.30,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.61,0,0.06,0.24,0,0.06,0,0.19,0.36,0.36,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.84,0.39,0.19,0.19,0.24,0.19,0.52,0.52,0.61,0.39,0.06,0,0,0,0,0,0,0,0,0,0,0.06,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.19,0.19,0,0,0.06,0,0,0,0.06,0,0,0,0,0,0,0,0,0.39,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.61,0,0,0,0.12,0.06,0.36,0.19,0.52,0.47,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0.19,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0.12,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.30,0,0,0,0,0,0,0,0.61,0,0,0,0,0,0,0.30,0,0.12,0.06,0.19,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.06,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0.06,0,0,0,0.30,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.36,0,0,0,0,0,0,0,0,0,0,0,0,0,0.06,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0.06,0.76,0,0.19,0,0.30,0.39,0.12,0.52,0.84,0.56,0.06,0.24,0.30,0.19,0.39,0.30,0,0.39,0.19,0.24,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0.19,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
        [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],
    ], dtype=float)

    n_rows, n_cols = mat.shape

    # ── Panel C data: UpSet (5 sets, 30 intersections ordered by degree then freq) ──
    set_names = ["环境源", "基准源", "参考集", "群集源", "主系统"]
    # Exact 30 intersections matching reference (size, active set indices 0=环境源..4=主系统)
    intersections = [
        # Degree 1 (5)
        (96, [4]),
        (80, [3]),
        (25, [2]),
        (17, [1]),
        (14, [0]),
        # Degree 2 (10)
        (70, [3, 4]),
        (46, [2, 4]),
        (42, [0, 1, 4]),
        (9,  [1, 2]),
        (8,  [2, 3]),
        (6,  [1, 3]),
        (5,  [1, 4]),
        (3,  [0, 1]),
        (2,  [0, 2]),
        (1,  [0, 3]),
        # Degree 3 (9)
        (36, [2, 3, 4]),
        (21, [1, 3, 4]),
        (16, [0, 3, 4]),
        (10, [1, 2, 4]),
        (10, [0, 1, 4]),
        (9,  [0, 2, 4]),
        (6,  [0, 1, 3]),
        (5,  [1, 2, 3]),
        (3,  [0, 2, 3]),
        # Degree 4 (5)
        (54, [0, 1, 3, 4]),
        (12, [0, 2, 3, 4]),
        (10, [0, 1, 2, 4]),
        (10, [0, 1, 2, 3]),
        (2,  [1, 2, 3, 4]),
        # Degree 5 (1)
        (27, [0, 1, 2, 3, 4]),
    ]
    # Compute exact set sizes consistent with intersections
    set_sizes = [sum(sz for sz, idxs in intersections if s in idxs) for s in range(5)]

    # ── Figure layout matching reference aspect ratio (1932x2367, ar=0.8162) ──
    fig = plt.figure(figsize=(8.05, 9.86), facecolor="#FFFFFF")

    # Panel A Heatmap axis (matches norm x=[0.3908, 0.9441], y=[0.4922, 0.9375])
    ax_hm = fig.add_axes([0.395, 0.493, 0.550, 0.443])
    ax_hm.imshow(
        mat,
        aspect="auto",
        cmap=cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="nearest",
        origin="upper",
    )

    ax_hm.set_yticks(np.arange(n_rows))
    ax_hm.set_yticklabels(classes, fontsize=8.0, color="#1A1A1A")
    ax_hm.set_xticks(np.arange(n_cols))
    ax_hm.set_xticklabels(features, rotation=90, ha="center", va="top", fontsize=7.6, color="#1A1A1A")

    ax_hm.spines["top"].set_visible(False)
    ax_hm.spines["right"].set_visible(False)
    ax_hm.spines["left"].set_color("#222222")
    ax_hm.spines["bottom"].set_color("#222222")
    ax_hm.spines["left"].set_linewidth(0.95)
    ax_hm.spines["bottom"].set_linewidth(0.95)
    ax_hm.tick_params(axis="both", length=3.0, width=0.85, color="#222222", pad=3.5)

    # Hierarchical bracket overlay axis spanning left of heatmap
    ax_tree = fig.add_axes([0.025, 0.493, 0.370, 0.443], sharey=ax_hm)
    ax_tree.set_xlim(0.0, 1.0)
    ax_tree.set_ylim(n_rows - 0.5, -0.5)
    ax_tree.axis("off")

    # Column header labels ("主域" / "子簇") aligned above brackets and class names
    ax_tree.text(0.345, -0.92, "主域", ha="center", va="bottom", fontsize=10.8, fontweight="bold", color="#111111")
    ax_tree.text(0.865, -0.92, "子簇", ha="center", va="bottom", fontsize=10.8, fontweight="bold", color="#111111")

    row_cursor = 0
    x_phylum_text = 0.435
    x_bracket_left = 0.455
    x_bracket_vert = 0.482
    x_class_left_map = {}

    for pname, cs in phylum_groups:
        r0 = row_cursor
        r1 = row_cursor + len(cs) - 1
        rmid = 0.5 * (r0 + r1)
        ax_tree.text(
            x_phylum_text, rmid, pname,
            ha="right", va="center", fontsize=8.0, color="#1A1A1A",
        )
        # Estimate right end of bracket cleanly before each class label (avoiding text overlap)
        if len(cs) == 1:
            # Single horizontal connector line
            cls_len = len(cs[0])
            x_end = 0.72 - 0.018 * max(0, cls_len - 4)
            ax_tree.plot([x_bracket_left, x_end], [r0, r0], color="#222222", lw=0.95, solid_capstyle="butt")
        else:
            # Multi-item bracket
            ax_tree.plot([x_bracket_left, x_bracket_vert], [rmid, rmid], color="#222222", lw=0.95)
            ax_tree.plot([x_bracket_vert, x_bracket_vert], [r0, r1], color="#222222", lw=0.95)
            top_len = len(cs[0])
            bot_len = len(cs[-1])
            x_end_top = 0.72 - 0.018 * max(0, top_len - 4)
            x_end_bot = 0.72 - 0.018 * max(0, bot_len - 4)
            ax_tree.plot([x_bracket_vert, x_end_top], [r0, r0], color="#222222", lw=0.95)
            ax_tree.plot([x_bracket_vert, x_end_bot], [r1, r1], color="#222222", lw=0.95)
        row_cursor += len(cs)

    # Vertical "指标项" bold label to the left of rotated x-tick labels
    fig.text(0.372, 0.455, "指标项", rotation=90, ha="center", va="center", fontsize=9.8, fontweight="bold", color="#111111")

    # Colorbar positioned cleanly underneath the Class column
    ax_cb = fig.add_axes([0.212, 0.456, 0.108, 0.016])
    cb_grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    ax_cb.imshow(cb_grad, aspect="auto", cmap=cmap, vmin=0.0, vmax=1.0, extent=[0.0, 1.0, 0.0, 1.0])
    ax_cb.set_yticks([])
    ax_cb.set_xticks([0.16, 0.62])
    ax_cb.set_xticklabels(["0", "2"], fontsize=8.6, color="#1A1A1A")
    ax_cb.tick_params(axis="x", length=3.0, width=0.8, color="#222222", pad=2.0)
    for sp in ax_cb.spines.values():
        sp.set_visible(False)
    ax_cb.text(0.50, -1.65, r"$\log$(匹配频次)", transform=ax_cb.transAxes,
               ha="center", va="top", fontsize=8.4, color="#1A1A1A")

    # ── Panel C: UpSet Plot ──
    n_inter = len(intersections)
    n_sets = len(set_names)
    x_pos = np.arange(n_inter)

    # 1. Intersection size bar chart
    ax_bar = fig.add_axes([0.305, 0.145, 0.640, 0.220])
    sizes = [sz for sz, _ in intersections]
    bars = ax_bar.bar(x_pos, sizes, width=0.62, color=upset_bar_color, edgecolor="none", zorder=3)
    for i, sz in enumerate(sizes):
        ax_bar.text(i, sz + 2.2, str(sz), ha="center", va="bottom", fontsize=7.2, color="#1A1A1A")

    ax_bar.set_xlim(-0.75, n_inter - 0.25)
    ax_bar.set_ylim(0, 112)
    ax_bar.set_xticks([])
    ax_bar.set_yticks([25, 50, 75, 100])
    ax_bar.set_yticklabels(["25", "50", "75", "100"], fontsize=8.4, color="#1A1A1A")
    ax_bar.set_ylabel("交集规模", fontsize=10.2, fontweight="bold", color="#111111", labelpad=6)
    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["bottom"].set_visible(False)
    ax_bar.spines["left"].set_color("#222222")
    ax_bar.spines["left"].set_linewidth(0.95)
    ax_bar.tick_params(axis="y", length=3.0, width=0.85, color="#222222", pad=3.0)

    # 2. Dot matrix axis (aligned identically in x with ax_bar)
    ax_mat = fig.add_axes([0.305, 0.066, 0.640, 0.072])
    ax_mat.set_xlim(-0.75, n_inter - 0.25)
    ax_mat.set_ylim(n_sets - 0.5, -0.5)
    ax_mat.axis("off")

    # Alternating subtle horizontal stripes (rows 0, 2, 4 shaded like reference)
    for r in range(n_sets):
        if r % 2 == 0:
            ax_mat.add_patch(
                Rectangle((-0.75, r - 0.48), n_inter + 0.50, 0.96,
                          facecolor=stripe_color, edgecolor="none", zorder=0)
            )

    # Inactive dots for all cells
    gx, gy = np.meshgrid(x_pos, np.arange(n_sets))
    ax_mat.scatter(gx.ravel(), gy.ravel(), s=32, color=upset_dot_off, edgecolors="none", zorder=1)

    # Active dots & connecting vertical segments
    for col_i, (_, active) in enumerate(intersections):
        if len(active) >= 2:
            ax_mat.plot(
                [col_i, col_i], [min(active), max(active)],
                color=upset_dot_on, lw=1.75, zorder=2, solid_capstyle="round",
            )
        ax_mat.scatter(
            [col_i] * len(active), active,
            s=34, color=upset_dot_on, edgecolors="none", zorder=3,
        )

    # 3. Set size horizontal bar chart (inverted x-axis pointing left)
    ax_set = fig.add_axes([0.048, 0.066, 0.184, 0.072])
    y_rows = np.arange(n_sets)
    for r in range(n_sets):
        ax_set.barh(
            r, set_sizes[r], height=0.46,
            color=set_colors[r], edgecolor="#222222", linewidth=0.55, zorder=3,
        )

    ax_set.set_ylim(n_sets - 0.5, -0.5)
    ax_set.set_xlim(445, 0)
    ax_set.set_xticks([0, 100, 200, 300, 400])
    ax_set.set_xticklabels(["0", "100", "200", "300", "400"], fontsize=8.0, color="#1A1A1A")
    ax_set.set_yticks([])
    ax_set.set_xlabel("集合规模", fontsize=9.8, fontweight="bold", color="#111111", labelpad=4)
    ax_set.spines["top"].set_visible(False)
    ax_set.spines["right"].set_visible(False)
    ax_set.spines["left"].set_visible(False)
    ax_set.spines["bottom"].set_color("#222222")
    ax_set.spines["bottom"].set_linewidth(0.85)
    ax_set.tick_params(axis="x", length=2.8, width=0.8, color="#222222", pad=2.5)

    # Set labels centered cleanly between ax_set and ax_mat
    label_x_fig = 0.2685
    mat_y0, mat_h = 0.066, 0.072
    for r, name in enumerate(set_names):
        y_fig = mat_y0 + mat_h * (1.0 - (r + 0.5) / n_sets)
        fig.text(label_x_fig, y_fig, name, ha="center", va="center", fontsize=8.6, color="#1A1A1A")

    # ── Panel tags ──
    fig.text(0.032, 0.960, "A", fontsize=17.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.032, 0.354, "C", fontsize=17.5, fontweight="bold", color="#111111", ha="left", va="center")

    # Invisible full-frame anchor to preserve native margins/aspect ratio with bbox_inches='tight'
    fig.add_axes([0.0, 0.0, 1.0, 1.0]).axis("off")

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF", pad_inches=0.05)
    plt.close(fig)


if __name__ == "__main__":
    main()
