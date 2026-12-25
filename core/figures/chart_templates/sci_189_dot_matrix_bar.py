"""Cell 风格：多输入节点—目标子区耦合强度气泡矩阵与顶/右双边际汇总柱状图。"""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    """默认严格复刻原图高级黑白灰；换色模式下切换高对比主题色板与连续色图。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_recolor = bool(pal_env or custom_env or cmap_env)

    if not use_recolor:
        return {
            "recolor": False,
            "primary": "#000000",
            "secondary": "#7F7F7F",
            "bubble_base": "#000000",
            "right_bar": "#000000",
            "grid": "#E5E5E5",
            "spine": "#000000",
            "cmap": None,
        }

    pal = get_palette("auto") if (pal_env or custom_env) else ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
    primary = pal[0]
    secondary = pal[1] if len(pal) > 1 else "#4DBBD5"
    right_bar = pal[2] if len(pal) > 2 else primary
    cmap = plt.get_cmap(cmap_env) if cmap_env else None
    return {
        "recolor": True,
        "primary": primary,
        "secondary": secondary,
        "bubble_base": primary,
        "right_bar": right_bar,
        "grid": "#E2E6EC",
        "spine": "#1A1A1A",
        "cmap": cmap,
    }


def _build_data():
    """构造 15 目标子区 × 19 输入节点耦合强度矩阵与缺失链路计数。"""
    row_labels = [
        "分区 45b",
        "分区 8Bd",
        "分区 9d",
        "分区 46d",
        "分区 12r",
        "分区 44",
        "分区 45a",
        "分区 8Bm",
        "分区 9m",
        "分区 10mr",
        "分区 13m",
        "子区 S-pre",
        "子区 P-dr",
        "子区 F5",
        "其他分区",
    ]

    col_labels = [
        "B47-1aR",
        "B47-1bL",
        "B47-1cL",
        "C23-1aR",
        "C23-2aL",
        "D17-1aR",
        "D17-1bR",
        "D17-2aL",
        "D17-2bL",
        "E01-1aR",
        "E01-2aL",
        "F62-1aL",
        "F62-1bL",
        "F62-2aR",
        "G97-1aL",
        "G97-1bL",
        "H25-1aL",
        "H25-1bL",
        "H25-1cL",
    ]

    mat = np.zeros((len(row_labels), len(col_labels)), dtype=float)
    entries = [
        # (row_idx, col_idx, count)
        # Col 0: B47-1aR
        (2, 0, 14),
        (14, 0, 1),
        # Col 1: B47-1bL
        (3, 1, 25),
        # Col 2: B47-1cL
        (1, 2, 42),
        (2, 2, 82),
        (7, 2, 22),
        (8, 2, 2),
        (14, 2, 2),
        # Col 3: C23-1aR
        (2, 3, 15),
        # Col 4: C23-2aL
        (2, 4, 5),
        (3, 4, 25),
        (9, 4, 6),
        (14, 4, 4),
        # Col 5: D17-1aR
        (3, 5, 6),
        # Col 6: D17-1bR
        (1, 6, 85),
        (2, 6, 1),
        (14, 6, 6),
        # Col 7: D17-2aL
        (3, 7, 22),
        # Col 8: D17-2bL
        (1, 8, 132),
        (12, 8, 4),
        (14, 8, 4),
        # Col 9: E01-1aR
        (12, 9, 5),
        (14, 9, 1),
        # Col 10: E01-2aL
        (10, 10, 3),
        (14, 10, 3),
        # Col 11: F62-1aL
        (11, 11, 46),
        (14, 11, 2),
        # Col 12: F62-1bL
        (13, 12, 2),
        (14, 12, 1),
        # Col 13: F62-2aR
        (5, 13, 2),
        (13, 13, 6),
        # Col 14: G97-1aL
        (2, 14, 28),
        (3, 14, 9),
        (9, 14, 8),
        (14, 14, 25),
        # Col 15: G97-1bL
        (0, 15, 324),
        (5, 15, 32),
        (6, 15, 22),
        (14, 15, 2),
        # Col 16: H25-1aL
        (4, 16, 55),
        (14, 16, 1),
        # Col 17: H25-1bL
        (2, 17, 48),
        # Col 18: H25-1cL
        (1, 18, 20),
    ]
    for r, c, v in entries:
        mat[r, c] = v

    missing_counts = np.array(
        [4, 4, 58, 78, 215, 28, 50, 68, 195, 6, 15, 62, 3, 16, 60, 65, 46, 62, 4],
        dtype=float,
    )
    return row_labels, col_labels, mat, missing_counts


def make_figure(out_png: Path):
    colors = _resolve_colors()
    row_labels, col_labels, mat, missing_counts = _build_data()

    n_rows, n_cols = mat.shape
    complete_col = mat.sum(axis=0)
    complete_row = mat.sum(axis=1)

    fig = plt.figure(figsize=(9.55, 5.99), facecolor="#FFFFFF")
    gs = gridspec.GridSpec(
        2,
        2,
        width_ratios=[19.0, 3.05],
        height_ratios=[2.75, 10.0],
        wspace=0.0,
        hspace=0.0,
    )
    fig.subplots_adjust(left=0.185, right=0.955, bottom=0.205, top=0.905)

    ax_top = fig.add_subplot(gs[0, 0])
    ax_mat = fig.add_subplot(gs[1, 0], sharex=ax_top)
    ax_right = fig.add_subplot(gs[1, 1], sharey=ax_mat)
    ax_empty = fig.add_subplot(gs[0, 1])
    ax_empty.axis("off")

    spine_lw = 2.35
    tick_lw = 1.9
    x_pad = 0.72
    y_pad = 0.78

    # ==================== 主气泡矩阵 ====================
    ax_mat.set_facecolor("#FFFFFF")
    for r in range(n_rows):
        ax_mat.axhline(r, color=colors["grid"], linewidth=0.9, zorder=1)
    for c in range(n_cols):
        ax_mat.axvline(c, color=colors["grid"], linewidth=0.9, zorder=1)

    rr, cc = np.nonzero(mat > 0)
    vals = mat[rr, cc]
    # 面积严格正比于耦合计数（sqrt 半径编码），并确保极小值仍清晰可见且最大值不超出顶框
    sizes = 3.35 * vals + 2.4

    if colors["recolor"] and colors["cmap"] is not None:
        norm_v = np.clip((np.log1p(vals) - np.log1p(1.0)) / (np.log1p(vals.max()) - np.log1p(1.0)), 0.08, 0.96)
        bubble_colors = colors["cmap"](norm_v)
        edge_colors = "#1F2937"
        edge_lw = 0.35
    elif colors["recolor"]:
        bubble_colors = colors["bubble_base"]
        edge_colors = "none"
        edge_lw = 0.0
    else:
        bubble_colors = colors["bubble_base"]
        edge_colors = "none"
        edge_lw = 0.0

    ax_mat.scatter(
        cc,
        rr,
        s=sizes,
        c=bubble_colors,
        edgecolors=edge_colors,
        linewidths=edge_lw,
        zorder=3,
    )

    ax_mat.set_xlim(-0.5 - x_pad * 0.55, n_cols - 0.5 + x_pad * 1.1)
    ax_mat.set_ylim(n_rows - 0.5 + y_pad * 0.85, -0.5 - y_pad)

    ax_mat.set_xticks(np.arange(n_cols))
    ax_mat.set_xticklabels(
        col_labels,
        rotation=-90,
        ha="center",
        va="top",
        fontsize=9.8,
        color="#111111",
    )
    ax_mat.tick_params(axis="x", which="major", length=5.0, width=1.6, pad=4.0, colors=colors["spine"])

    ax_mat.set_yticks(np.arange(n_rows))
    ax_mat.set_yticklabels(row_labels, fontsize=10.6, color="#111111")
    ax_mat.tick_params(axis="y", which="major", length=0, pad=7.5)

    for side in ("top", "right", "bottom", "left"):
        ax_mat.spines[side].set_visible(True)
        ax_mat.spines[side].set_linewidth(spine_lw)
        ax_mat.spines[side].set_color(colors["spine"])

    ax_mat.set_ylabel("目标子区", fontsize=14.0, color="#111111", labelpad=11)
    ax_mat.set_xlabel("输入节点", fontsize=14.0, color="#111111", labelpad=11)

    # ==================== 顶部双组边际柱状图 ====================
    x_idx = np.arange(n_cols)
    bar_w = 0.365
    gap = 0.025
    ax_top.bar(
        x_idx - (bar_w / 2 + gap / 2),
        complete_col,
        width=bar_w,
        color=colors["primary"],
        edgecolor="none",
        label="完整链路",
        zorder=3,
    )
    ax_top.bar(
        x_idx + (bar_w / 2 + gap / 2),
        missing_counts,
        width=bar_w,
        color=colors["secondary"],
        edgecolor="none",
        label="缺失链路",
        zorder=3,
    )

    ax_top.set_ylim(0, 405)
    ax_top.set_yticks([0, 100, 200, 300, 400])
    ax_top.set_yticklabels(["0", "100", "200", "300", "400"], fontsize=11.5, color="#111111")
    ax_top.tick_params(axis="y", which="major", length=6.5, width=tick_lw, pad=4.5, colors=colors["spine"])
    ax_top.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)

    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["left"].set_linewidth(spine_lw)
    ax_top.spines["left"].set_color(colors["spine"])
    ax_top.spines["bottom"].set_linewidth(spine_lw)
    ax_top.spines["bottom"].set_color(colors["spine"])

    ax_top.text(
        0.018,
        0.87,
        "节点信号计数",
        transform=ax_top.transAxes,
        fontsize=13.5,
        fontweight="bold",
        color="#111111",
        va="top",
        ha="left",
    )

    leg = ax_top.legend(
        loc="upper right",
        bbox_to_anchor=(0.985, 0.96),
        frameon=False,
        fontsize=11.8,
        handlelength=1.05,
        handleheight=1.05,
        handletextpad=0.55,
        labelspacing=0.35,
    )
    for txt in leg.get_texts():
        txt.set_color("#111111")

    # ==================== 右侧水平边际柱状图 ====================
    y_idx = np.arange(n_rows)
    ax_right.barh(
        y_idx,
        complete_row,
        height=0.76,
        color=colors["right_bar"],
        edgecolor="none",
        zorder=3,
    )

    ax_right.set_xlim(0, 368)
    ax_right.set_xticks([0, 100, 200, 300])
    ax_right.set_xticklabels(
        ["0", "100", "200", "300"],
        rotation=-90,
        ha="center",
        va="top",
        fontsize=9.8,
        color="#111111",
    )
    ax_right.tick_params(axis="x", which="major", length=6.0, width=tick_lw, pad=4.0, colors=colors["spine"])
    ax_right.tick_params(axis="y", which="both", left=False, right=False, labelleft=False)

    ax_right.spines["top"].set_visible(False)
    ax_right.spines["right"].set_visible(False)
    ax_right.spines["left"].set_linewidth(spine_lw)
    ax_right.spines["left"].set_color(colors["spine"])
    ax_right.spines["bottom"].set_linewidth(spine_lw)
    ax_right.spines["bottom"].set_color(colors["spine"])

    ax_right.text(
        0.77,
        0.50,
        "节点信号计数",
        transform=ax_right.transAxes,
        rotation=-90,
        fontsize=13.2,
        fontweight="bold",
        color="#111111",
        va="center",
        ha="center",
    )

    # 左上角面板标识 G
    fig.text(
        0.048,
        0.922,
        "G",
        fontsize=19.0,
        fontweight="bold",
        color="#111111",
        va="center",
        ha="left",
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "d00189.png"))
    )
    make_figure(out_png)


if __name__ == "__main__":
    main()
