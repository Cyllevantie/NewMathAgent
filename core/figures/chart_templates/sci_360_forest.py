import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.lines as mlines
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    use_recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_recolor:
        pal = get_palette("auto")
        # Ensure at least 4 distinct colors from active palette
        c_blue = pal[0]
        c_orange = pal[1] if len(pal) > 1 else pal[0]
        c_red = pal[2] if len(pal) > 2 else pal[0]
        c_gray = pal[3] if len(pal) > 3 else "#4D4D4D"
        return c_blue, c_orange, c_red, c_gray
    return "#4C72B0", "#DE8557", "#C64F54", "#666666"


def main():
    col_blue, col_orange, col_red, col_gray = resolve_colors()
    col_ink = "#1A1A1A"

    # Reference aspect ratio: 2167 / 1446 = 1.4986
    fig = plt.figure(figsize=(11.6, 7.40), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel a: Paired score dot/cross plot (33 rows across 4 categories)
    # ------------------------------------------------------------------
    # (label, label_color_key, blue_x, blue_size, orange_x, orange_size)
    # color_key: "o" = orange, "b" = blue, "k" = black
    rows_a = [
        # 减量类 (12)
        ("低/无/减功耗 ***", "o", -0.13, 102, -0.47, 118),
        ("未添增稠剂 ***", "b", -1.77, 92, -0.14, 72),
        ("无增稠剂 ***", "o", -0.19, 80, -0.43, 88),
        ("低/减增稠剂 ***", "b", -1.19, 28, -0.35, 36),
        ("轻量/精简 ***", "b", -0.40, 26, -0.40, 32),
        ("低/无/减离子 ***", "o", 0.38, 82, -0.50, 74),
        ("低/无/减载体 ***", "b", -1.03, 24, -0.38, 30),
        ("低/无/减溶剂 ***", "b", -2.46, 24, -0.35, 28),
        ("低/无/减副产物", "k", np.nan, 0, -0.38, 22),
        ("低/无/减饱和相 **", "o", 0.69, 20, -0.39, 24),
        ("低/无/减残留物 ***", "b", -2.34, 20, -0.38, 24),
        ("低/无/减挥发率 ***", "b", -0.87, 24, -0.39, 26),
        # 增强类 (4)
        ("多元助剂强化 ***", "b", -0.78, 92, -0.31, 108),
        ("高/增强基体 ***", "b", -2.83, 30, -0.27, 44),
        ("强化矿物相 ***", "b", -1.89, 28, -0.36, 34),
        ("高/增强韧性相 ***", "b", -2.64, 24, -0.38, 28),
        # 原生类 (9)
        ("全原生配方", "k", -0.53, 44, -0.38, 52),
        ("无人工添加剂 ***", "b", -3.06, 22, -0.36, 44),
        ("无人工着色剂 ***", "b", -0.53, 66, -0.38, 78),
        ("无人工调节剂 ***", "b", -0.66, 76, -0.36, 84),
        ("无人工稳定剂 ***", "b", -1.01, 80, -0.31, 78),
        ("无附加/稳定剂 ***", "b", -0.80, 130, -0.25, 122),
        ("非改性来源 ***", "b", -1.36, 142, -0.05, 160),
        ("标准认证品 ***", "b", -1.30, 96, -0.20, 112),
        ("全颗粒结构 ***", "b", -3.34, 22, -0.39, 26),
        # 功能类 (8)
        ("控频与信号调控", "k", -0.10, 32, -0.41, 36),
        ("抗扰防护系统 ***", "b", -1.33, 36, -0.36, 36),
        ("流通与传输效率 ***", "b", -1.30, 30, -0.36, 30),
        ("稳态/协同调控 ***", "b", -1.31, 28, -0.37, 30),
        ("抗老化性能 ***", "b", -0.75, 68, -0.36, 70),
        ("载荷与结构增益 ***", "b", -2.55, 28, -0.35, 30),
        ("循环与能耗稳定 ***", "b", -1.92, 28, -0.37, 30),
        ("外壳/表层/界面耐久 ***", "b", -1.86, 30, -0.37, 32),
    ]

    cmap_key = {"o": col_orange, "b": col_blue, "k": col_ink}

    ax_a = fig.add_axes([0.198, 0.062, 0.392, 0.884])
    ax_a.set_xlim(-3.631, 1.281)
    ax_a.set_ylim(33.5, -1.6)

    # Dashed reference line at x = 1.0
    ax_a.axvline(1.0, color=col_red, linestyle=(0, (5.5, 4.5)), linewidth=0.95, zorder=1)

    y_idx = np.arange(len(rows_a))
    for i, (lbl, ckey, bx, bs, ox, osz) in enumerate(rows_a):
        # Cross marker (orange)
        if np.isfinite(ox):
            ax_a.scatter(
                ox, i, s=osz, marker="x", color=col_orange,
                linewidths=1.45, zorder=3
            )
        # Circle marker (blue)
        if np.isfinite(bx):
            ax_a.scatter(
                bx, i, s=bs, marker="o", color=col_blue,
                edgecolors="none", zorder=4
            )

    ax_a.set_yticks(y_idx)
    ax_a.set_yticklabels([r[0] for r in rows_a], fontsize=7.9)
    for tick_lbl, row in zip(ax_a.get_yticklabels(), rows_a):
        tick_lbl.set_color(cmap_key[row[1]])

    ax_a.set_xticks([-3, -2, -1, 0, 1])
    ax_a.set_xticklabels(["−3", "−2", "−1", "0", "1"], fontsize=8.8, color=col_ink)
    ax_a.set_xlabel("平均综合评分", fontsize=10.2, color=col_ink, labelpad=6)

    ax_a.tick_params(axis="y", length=3.8, width=0.8, color=col_ink, pad=5)
    ax_a.tick_params(axis="x", length=3.8, width=0.8, color=col_ink, pad=4)

    for sp in ("top", "right", "bottom", "left"):
        ax_a.spines[sp].set_color(col_ink)
        ax_a.spines[sp].set_linewidth(0.85)

    # Group separator lines extending left past y-tick labels
    dividers = [11.5, 15.5, 24.5]
    ax_a_bbox = ax_a.get_position()
    x_line_left = 0.072  # fig coords, cleanly right of group labels
    for dy in dividers:
        ax_a.axhline(dy, color=col_ink, linewidth=1.05, zorder=2)
        # Convert data y to figure y for outer left extension
        disp_pt = ax_a.transData.transform((0, dy))
        fig_y = fig.transFigure.inverted().transform(disp_pt)[1]
        line = mlines.Line2D(
            [x_line_left, ax_a_bbox.x0], [fig_y, fig_y],
            transform=fig.transFigure, color=col_ink, linewidth=1.05, clip_on=False
        )
        fig.add_artist(line)

    # Group labels (rotated 90 deg) in figure coordinates
    groups = [
        ("减量类", -1.6, 11.5),
        ("增强类", 11.5, 15.5),
        ("原生类", 15.5, 24.5),
        ("功能类", 24.5, 33.5),
    ]
    for gname, y0, y1 in groups:
        ymid = 0.5 * (y0 + y1)
        disp_pt = ax_a.transData.transform((0, ymid))
        fig_y = fig.transFigure.inverted().transform(disp_pt)[1]
        fig.text(
            0.053, fig_y, gname, rotation=90, va="center", ha="center",
            fontsize=9.6, color=col_ink
        )

    fig.text(
        0.029, 0.5 * (ax_a_bbox.y0 + ax_a_bbox.y1), "声明类型",
        rotation=90, va="center", ha="center", fontsize=10.6, color=col_ink
    )

    # ------------------------------------------------------------------
    # Panel b: 4 stacked forest plots (mean diff + 95% CI)
    # ------------------------------------------------------------------
    panels_b = [
        {
            "title": "低/无/减离子\n（充气体系工况 A）",
            "bottom": 0.7946,
            "height": 0.1515,
            "show_col_header": True,
            "rows": [
                ("主要组分 **", "o", 0.12, 0.01, 0.22, "0.12 (0.01 至 0.22)"),
                ("增强相 **", "o", -0.03, -0.04, -0.02, "−0.03 (−0.04 至 −0.02)"),
                ("能耗项", "k", -0.01, -0.01, 0.00, "−0.01 (−0.01 至 0.00)"),
                ("饱和相", "k", -0.01, -0.02, 0.01, "−0.01 (−0.02 至 0.01)"),
                ("基体相", "k", 0.00, 0.00, 0.01, "0.00 (0.00 至 0.01)"),
                ("离子项", "k", 0.00, 0.00, 0.01, "0.00 (0.00 至 0.01)"),
                ("复合相", "k", 0.00, 0.00, 0.00, "0.00 (0.00 至 0.00)"),
            ],
        },
        {
            "title": "低/无/减离子\n（混合/调制静态体系 B）",
            "bottom": 0.5484,
            "height": 0.1521,
            "show_col_header": False,
            "rows": [
                ("主要组分 ***", "o", 0.53, 0.33, 0.73, "0.53 (0.33 至 0.73)"),
                ("复合相 *", "b", 0.22, -0.06, 0.50, "0.22 (−0.06 至 0.50)"),
                ("增强相", "k", -0.04, -0.06, -0.02, "−0.04 (−0.06 至 −0.02)"),
                ("饱和相", "k", -0.01, -0.01, 0.00, "−0.01 (−0.01 至 0.00)"),
                ("基体相", "k", -0.01, -0.01, 0.00, "−0.01 (−0.01 至 0.00)"),
                ("离子项", "k", -0.01, -0.02, 0.01, "−0.01 (−0.02 至 0.01)"),
                ("能耗项", "k", 0.00, 0.00, 0.00, "0.00 (0.00 至 0.00)"),
            ],
        },
        {
            "title": "低/无/减离子\n（即用型萃取体系 C）",
            "bottom": 0.3029,
            "height": 0.1521,
            "show_col_header": False,
            "rows": [
                ("主要组分 **", "o", 0.20, 0.04, 0.35, "0.20 (0.04 至 0.35)"),
                ("基体相 **", "o", -0.19, -0.23, -0.15, "−0.19 (−0.23 至 −0.15)"),
                ("饱和相", "k", -0.09, -0.11, -0.07, "−0.09 (−0.11 至 −0.07)"),
                ("增强相", "k", -0.03, -0.04, -0.02, "−0.03 (−0.04 至 −0.02)"),
                ("离子项", "k", -0.02, -0.03, -0.01, "−0.02 (−0.03 至 −0.01)"),
                ("能耗项", "k", -0.01, -0.02, 0.00, "−0.01 (−0.02 至 0.00)"),
                ("复合相", "k", 0.00, 0.00, 0.00, "0.00 (0.00 至 0.00)"),
            ],
        },
        {
            "title": "低/无/减饱和相\n（混合/调制静态体系 B）",
            "bottom": 0.0574,
            "height": 0.1515,
            "show_col_header": False,
            "rows": [
                ("主要组分 *", "o", 0.50, 0.09, 0.91, "0.50 (0.09 至 0.91)"),
                ("复合相", "k", -0.08, -0.12, -0.05, "−0.08 (−0.12 至 −0.05)"),
                ("增强相", "k", -0.04, -0.05, -0.02, "−0.04 (−0.05 至 −0.02)"),
                ("饱和相", "k", -0.01, -0.01, 0.00, "−0.01 (−0.01 至 0.00)"),
                ("基体相", "k", -0.01, -0.01, 0.00, "−0.01 (−0.01 至 0.00)"),
                ("离子项", "k", -0.01, -0.02, 0.01, "−0.01 (−0.02 至 0.01)"),
                ("能耗项", "k", 0.00, 0.00, 0.00, "0.00 (0.00 至 0.00)"),
            ],
        },
    ]

    forest_left = 0.706
    forest_width = 0.173
    ci_text_x = forest_left + forest_width + 0.011  # clean gap right of right ticks

    cmap_forest = {"o": col_orange, "b": col_blue, "k": col_gray}
    cmap_forest_lbl = {"o": col_orange, "b": col_blue, "k": col_ink}

    for p_idx, pinfo in enumerate(panels_b):
        ax = fig.add_axes([forest_left, pinfo["bottom"], forest_width, pinfo["height"]])
        ax.set_xlim(-1.0, 1.0)
        ax.set_ylim(6.55, -0.55)

        ax.axvline(0.0, color=col_ink, linewidth=0.95, zorder=1)

        rows = pinfo["rows"]
        ys = np.arange(len(rows))
        for i, (lbl, ckey, mean, lo, hi, txt) in enumerate(rows):
            mc = cmap_forest[ckey]
            xerr_lo = max(0.0, mean - lo)
            xerr_hi = max(0.0, hi - mean)
            ax.errorbar(
                mean, i, xerr=[[xerr_lo], [xerr_hi]],
                fmt="o", color=mc, ecolor=mc,
                markersize=4.1, elinewidth=1.25, capsize=2.8, capthick=1.1,
                zorder=3
            )

        ax.set_yticks(ys)
        ax.set_yticklabels([r[0] for r in rows], fontsize=7.6)
        for tick_lbl, row in zip(ax.get_yticklabels(), rows):
            tick_lbl.set_color(cmap_forest_lbl[row[1]])

        # Secondary right y-axis strictly for outward tick marks
        ax_r = ax.twinx()
        ax_r.set_ylim(ax.get_ylim())
        ax_r.set_yticks(ys)
        ax_r.set_yticklabels([])
        ax_r.tick_params(axis="y", direction="out", length=3.2, width=0.75, color=col_ink)
        for sp in ("top", "right", "bottom", "left"):
            ax_r.spines[sp].set_visible(False)

        ax.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0])
        ax.set_xticklabels(["−1.0", "−0.5", "0", "0.5", "1.0"], fontsize=8.0, color=col_ink)
        ax.tick_params(axis="y", direction="out", length=3.2, width=0.75, color=col_ink, pad=4)
        ax.tick_params(axis="x", direction="out", length=3.2, width=0.75, color=col_ink, pad=3)

        for sp in ("top", "right", "bottom", "left"):
            ax.spines[sp].set_color(col_ink)
            ax.spines[sp].set_linewidth(0.8)

        ax.set_title(pinfo["title"], fontsize=8.9, color=col_ink, pad=6, linespacing=1.18)

        # Rotated y-axis label placed cleanly inside panel a/b gap
        fig.text(
            0.619, pinfo["bottom"] + 0.5 * pinfo["height"],
            "综合评分\n分项构成",
            rotation=90, va="center", ha="center",
            fontsize=8.2, color=col_ink, linespacing=1.12
        )

        # Right-side mean difference (95% CI) values in figure coordinates
        for i, (_, _, _, _, _, txt) in enumerate(rows):
            disp_pt = ax.transData.transform((0.0, i))
            fig_y = fig.transFigure.inverted().transform(disp_pt)[1]
            fig.text(
                ci_text_x, fig_y, txt,
                va="center", ha="left", fontsize=7.3, color=col_ink
            )

        if pinfo["show_col_header"]:
            fig.text(
                ci_text_x, pinfo["bottom"] + pinfo["height"] + 0.012,
                "均值差异\n(95% CI)",
                va="bottom", ha="left", fontsize=8.8, color=col_ink, linespacing=1.18
            )

        if p_idx == len(panels_b) - 1:
            ax.set_xlabel("分项评分均值差异", fontsize=9.8, color=col_ink, labelpad=6)

    # Panel labels 'a' and 'b' aligned cleanly near top edge
    fig.text(0.022, 0.996, "a", fontsize=14.0, fontweight="bold", color=col_ink, va="top", ha="left")
    fig.text(0.606, 0.996, "b", fontsize=14.0, fontweight="bold", color=col_ink, va="top", ha="left")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
