import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedFormatter, FixedLocator, NullLocator
from scipy.stats import wilcoxon

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_theme:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087", "#3C5488"]
        return {
            "group_a": pal[0],
            "group_b": pal[1],
            "jump_line": pal[2],
            "norm_line": pal[3],
            "box_edge": pal[0],
            "box_edge_2": pal[1],
            "box_face_1": pal[0],
            "box_face_2": pal[1],
            "box_alpha": 0.16,
            "spine": "#222222",
            "text": "#111111",
            "themed": True,
        }
    return {
        "group_a": "#89407B",     # 簇群 A (原图深紫)
        "group_b": "#2B8C8E",     # 簇群 B (原图蓝绿)
        "jump_line": "#E61F27",   # 显著跃升连线 (原图正红虚线)
        "norm_line": "#A8A8A8",   # 常规变化连线 (原图灰色虚线)
        "box_edge": "#2F2F2F",
        "box_edge_2": "#2F2F2F",
        "box_face_1": "#FFFFFF",
        "box_face_2": "#FFFFFF",
        "box_alpha": 1.0,
        "spine": "#222222",
        "text": "#111111",
        "themed": False,
    }


def _build_paired_data():
    # (initial, followup, group, is_jump)  — total n = 29
    # group: "A" = 簇群 A (紫), "B" = 簇群 B (蓝绿)
    # 数值严格复刻原图对数分布：初始箱体 Q1≈1.45, Med≈1.88, Q3≈2.30；
    # 再现箱体 Q1≈2.18, Med≈3.15, Q3≈20.5；8 对红色跃升虚线，21 对灰色常规虚线。
    rows = [
        # 8 对显著跃升 / 高值红色虚线
        (140.0, 168.0, "A", True),   # 顶部高负荷持续点对
        (1.86, 161.0, "A", True),
        (2.24, 136.0, "B", True),
        (1.38, 92.0, "A", True),
        (1.76, 87.0, "B", True),
        (0.95, 48.0, "B", True),
        (1.62, 22.0, "B", True),
        (2.38, 20.0, "B", True),
        # 21 对常规灰色虚线（含温和上升与少量交错下降，严格还原原图交织纹理）
        (4.30, 4.95, "A", False),
        (3.15, 4.35, "A", False),
        (2.68, 3.92, "A", False),
        (2.50, 3.55, "A", False),
        (2.15, 3.18, "A", False),
        (1.98, 2.95, "B", False),
        (2.30, 2.82, "A", False),
        (1.92, 2.68, "A", False),
        (1.72, 2.55, "A", False),
        (1.56, 2.42, "A", False),
        (1.46, 2.30, "A", False),
        (1.32, 2.15, "B", False),
        (2.12, 1.86, "B", False),
        (1.88, 3.12, "A", False),
        (2.18, 1.72, "A", False),
        (1.96, 1.62, "A", False),
        (0.87, 1.42, "A", False),
        (1.48, 1.12, "B", False),
        (2.42, 0.80, "B", False),
        (2.10, 3.30, "A", False),
        (2.26, 2.58, "A", False),
    ]
    init_vals = np.array([r[0] for r in rows], dtype=float)
    foll_vals = np.array([r[1] for r in rows], dtype=float)
    groups = np.array([r[2] for r in rows])
    is_jump = np.array([r[3] for r in rows], dtype=bool)
    return init_vals, foll_vals, groups, is_jump


def _draw_log_boxplot(ax, x_pos, vals, width, edge_color, face_color, face_alpha, lw_box=1.25, lw_med=3.8, zorder=1):
    logv = np.log10(vals)
    q1, med, q3 = np.percentile(logv, [25, 50, 75])
    iqr = q3 - q1
    lo_fence = q1 - 1.5 * iqr
    hi_fence = q3 + 1.5 * iqr
    w_lo = logv[logv >= lo_fence].min()
    w_hi = logv[logv <= hi_fence].max()

    y_q1, y_med, y_q3 = 10.0 ** q1, 10.0 ** med, 10.0 ** q3
    y_lo, y_hi = 10.0 ** w_lo, 10.0 ** w_hi

    # 上下须线（无端帽，位于箱体下方）
    ax.plot([x_pos, x_pos], [y_lo, y_q1], color=edge_color, lw=1.15, zorder=zorder, solid_capstyle="butt")
    ax.plot([x_pos, x_pos], [y_q3, y_hi], color=edge_color, lw=1.15, zorder=zorder, solid_capstyle="butt")

    # 箱体矩形（log 空间精确高度）
    rect = Rectangle(
        (x_pos - width / 2.0, y_q1),
        width,
        y_q3 - y_q1,
        facecolor=face_color,
        edgecolor=edge_color,
        linewidth=lw_box,
        alpha=face_alpha,
        zorder=zorder + 0.1,
    )
    ax.add_patch(rect)
    # 若使用了半透明填充，单独补描不透明边框保证出版级锐利度
    if face_alpha < 0.99:
        rect_edge = Rectangle(
            (x_pos - width / 2.0, y_q1),
            width,
            y_q3 - y_q1,
            facecolor="none",
            edgecolor=edge_color,
            linewidth=lw_box,
            zorder=zorder + 0.2,
        )
        ax.add_patch(rect_edge)

    # 粗中位线
    ax.plot(
        [x_pos - width / 2.0, x_pos + width / 2.0],
        [y_med, y_med],
        color=edge_color,
        lw=lw_med,
        solid_capstyle="butt",
        zorder=zorder + 0.3,
    )


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c = _resolve_colors()
    init_vals, foll_vals, groups, is_jump = _build_paired_data()
    n_pairs = len(init_vals)

    # 计算配对 Wilcoxon 检验参考值（图面标注沿用原图精确展示风格）
    _stat, p_val = wilcoxon(init_vals, foll_vals, alternative="two-sided")

    fig = plt.figure(figsize=(7.25, 5.05), facecolor="#FFFFFF")
    # 按原图精准构图留白：左侧放面板标签与纵轴标题，右侧留出图例区域，匹配 1.361 宽高比
    ax = fig.add_axes([0.258, 0.120, 0.428, 0.818])
    ax.set_facecolor("#FFFFFF")

    ax.set_yscale("log")
    ax.set_ylim(0.35, 225.0)
    ax.set_xlim(0.42, 2.58)

    # 1. 箱线图（放在最底层，使虚线与散点自然覆盖其上，严格复刻原图层次）
    _draw_log_boxplot(
        ax, 1.0, init_vals, width=0.76,
        edge_color=c["box_edge"], face_color=c["box_face_1"], face_alpha=c["box_alpha"],
        lw_box=1.25, lw_med=3.9, zorder=1.0,
    )
    _draw_log_boxplot(
        ax, 2.0, foll_vals, width=0.76,
        edge_color=c["box_edge_2"], face_color=c["box_face_2"], face_alpha=c["box_alpha"],
        lw_box=1.25, lw_med=3.9, zorder=1.0,
    )

    # 2. 常规灰色虚线（底层）
    for i in range(n_pairs):
        if not is_jump[i]:
            ax.plot(
                [1.0, 2.0],
                [init_vals[i], foll_vals[i]],
                linestyle=(0, (4.2, 2.8)),
                color=c["norm_line"],
                lw=1.50,
                alpha=0.92 if not c["themed"] else 0.90,
                zorder=2.5,
            )

    # 3. 显著跃升红色虚线（中层）
    for i in range(n_pairs):
        if is_jump[i]:
            ax.plot(
                [1.0, 2.0],
                [init_vals[i], foll_vals[i]],
                linestyle=(0, (4.2, 2.8)),
                color=c["jump_line"],
                lw=1.95,
                zorder=3.5,
            )

    # 4. 配对散点（顶层）
    point_colors = np.where(groups == "A", c["group_a"], c["group_b"])
    ax.scatter(
        np.full(n_pairs, 1.0), init_vals,
        s=17, c=point_colors, edgecolors="none", zorder=5.0,
    )
    ax.scatter(
        np.full(n_pairs, 2.0), foll_vals,
        s=17, c=point_colors, edgecolors="none", zorder=5.0,
    )

    # 坐标轴刻度与外观
    ax.yaxis.set_major_locator(FixedLocator([1, 10, 100]))
    ax.yaxis.set_major_formatter(FixedFormatter(["1", "10", "100"]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.set_xticks([1.0, 2.0])
    ax.set_xticklabels(["初始阶段", "再现阶段"], fontsize=11.5, color=c["text"])
    ax.tick_params(axis="y", labelsize=11.2, colors=c["text"], length=5.0, width=0.9, pad=5.0)
    ax.tick_params(axis="x", length=5.0, width=0.9, pad=6.0, colors=c["text"])

    ax.set_ylabel("单位长度事件数", fontsize=12.0, color=c["text"], labelpad=10.0)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(c["spine"])
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_color(c["spine"])
    ax.spines["bottom"].set_linewidth(0.9)

    # 顶部统计标注（对齐原图位置：位于两箱体正上方、顶部虚线下方）
    if p_val < 1e-3:
        exp_val = int(np.floor(np.log10(p_val)))
        mant_val = p_val / (10.0 ** exp_val)
        p_text = f"$P = {mant_val:.1f} \\times 10^{{{exp_val}}}$"
    else:
        p_text = f"$P = {p_val:.3f}$"
    ax.text(
        1.5, 118.0,
        f"{p_text}\n$n = {n_pairs}$",
        ha="center", va="top",
        fontsize=11.3, color=c["text"],
        linespacing=1.35,
        zorder=6.0,
    )

    # 右侧独立图例（无边框，精准对齐纵轴中部）
    legend_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c["group_a"],
               markeredgecolor="none", markersize=4.8, label="簇群 A"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=c["group_b"],
               markeredgecolor="none", markersize=4.8, label="簇群 B"),
    ]
    leg = ax.legend(
        handles=legend_handles,
        title="样本类型",
        loc="center left",
        bbox_to_anchor=(1.045, 0.45),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.65,
        borderaxespad=0.0,
        fontsize=11.2,
        title_fontsize=11.8,
    )
    leg._legend_box.align = "left"
    plt.setp(leg.get_texts(), color=c["text"])
    plt.setp(leg.get_title(), color=c["text"])

    # 左上角面板标签 c（保留极简顶刊子图编号与左边界平衡）
    fig.text(0.015, 0.945, "c", fontsize=16.5, fontweight="bold", color=c["text"], ha="left", va="top")

    # 保存透明/纯白出版级图像
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
