import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Rectangle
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
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        or os.environ.get("NMA_FIG_CMAP", "").strip()
    )
    if recolor:
        cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
        if cmap_name and not (
            os.environ.get("NMA_FIG_PALETTE", "").strip()
            or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
        ):
            cm = plt.get_cmap(cmap_name)
            pal = [cm(v) for v in np.linspace(0.15, 0.90, 8)]
        else:
            raw = get_palette("auto")
            pal = [raw[i % len(raw)] for i in range(8)]
        return {
            "primary": pal[0],
            "secondary": pal[1],
            "absent_bar": pal[2],
            "absent_text": "#555555",
            "absent_box_edge": "#666666",
            "highlight_text": pal[3],
            "b_unannotated": pal[2],
            "c_absent_ref": pal[2],
            "c_unannotated": pal[7],
            "cat_compute": pal[3],
            "cat_protocol": pal[4],
            "cat_dynamics": pal[5],
            "cat_energy": pal[6],
            "cat_other": pal[1],
            "strip_energy": pal[5],
            "strip_dynamics": pal[6],
        }
    return {
        "primary": "#176FB3",
        "secondary": "#5A97C9",
        "absent_bar": "#D9DBDB",
        "absent_text": "#8C8D8E",
        "absent_box_edge": "#8C8D8E",
        "highlight_text": "#E02424",
        "b_unannotated": "#D9DBDB",
        "c_absent_ref": "#D9DBDB",
        "c_unannotated": "#A6A8AA",
        "cat_compute": "#F5C6CA",
        "cat_protocol": "#F5E2B3",
        "cat_dynamics": "#D9EEC8",
        "cat_energy": "#B5E6F2",
        "cat_other": "#E4C7F0",
        "strip_energy": "#DCF0C9",
        "strip_dynamics": "#B3EAF5",
    }


def main():
    colors = _resolve_colors()

    fig = plt.figure(figsize=(10.22, 10.0), facecolor="#FFFFFF")

    # =========================================================================
    # Panel A: Summary table + stacked horizontal bar chart
    # =========================================================================
    fig.text(0.015, 0.968, "A", fontsize=14, fontweight="bold", ha="left", va="top")

    # Table headers
    fig.text(0.115, 0.942, "基准框架目录\n节点 (体系)", fontsize=9.8, ha="center", va="center", linespacing=1.25)
    fig.text(0.238, 0.942, "核心模块\n共享组数", fontsize=9.8, ha="center", va="center", linespacing=1.25)
    fig.text(0.376, 0.942, "多节点共享组件\nn = 803", fontsize=9.8, ha="center", va="center", linespacing=1.25)

    # Panel A legend (top middle-right)
    leg_a_x = 0.448
    leg_a_items = [
        (colors["primary"], "#111111", "多节点共享"),
        (colors["secondary"], "#111111", "单节点独有"),
        ("#FFFFFF", colors["absent_box_edge"], "当前库缺失"),
    ]
    for i, (fc, ec, txt) in enumerate(leg_a_items):
        yy = 0.955 - i * 0.020
        rect = Rectangle(
            (leg_a_x, yy - 0.006),
            0.011,
            0.011,
            facecolor=fc,
            edgecolor=ec,
            linewidth=0.9,
            transform=fig.transFigure,
        )
        fig.add_artist(rect)
        fig.text(leg_a_x + 0.015, yy, txt, fontsize=8.8, ha="left", va="center")

    # Panel A rows: (label, total_ogs, absent_of_803, is_highlight)
    panel_a_rows = [
        ("节点甲 (体系A)", 828, 190, False),
        ("节点乙 (体系B)", 877, 201, False),
        ("节点丙 (体系C)", 1382, 314, False),
        ("节点丁 (体系D)", 973, 206, False),
        ("目标节点 (体系E)", 471, 526, True),
    ]
    x_zero = 0.312
    x_scale = 0.000108  # 803 -> 0.0867; 1696 -> 0.1832
    x_803 = x_zero + 803 * x_scale  # 0.3987
    row_ys = [0.892, 0.861, 0.830, 0.799, 0.768]
    bar_h = 0.021

    for (label, total, absent, is_hi), yy in zip(panel_a_rows, row_ys):
        tc = colors["highlight_text"] if is_hi else "#111111"
        fig.text(0.115, yy, label, fontsize=9.4, ha="center", va="center", color=tc)
        fig.text(0.238, yy, f"{total:,}", fontsize=9.4, ha="center", va="center", color=tc)
        fig.text(x_zero - 0.008, yy, str(absent), fontsize=9.2, ha="center", va="center", color=colors["absent_text"])

        shared_present = 803 - absent
        unique_single = total - shared_present
        w_shared = shared_present * x_scale
        w_unique = unique_single * x_scale
        x_start = x_zero + absent * x_scale

        # Dark blue bar (shared >1 node)
        fig.add_artist(
            Rectangle(
                (x_start, yy - bar_h / 2),
                w_shared,
                bar_h,
                facecolor=colors["primary"],
                edgecolor="#111111",
                linewidth=1.0,
                transform=fig.transFigure,
            )
        )
        # Light blue bar (unique 1 node)
        fig.add_artist(
            Rectangle(
                (x_803, yy - bar_h / 2),
                w_unique,
                bar_h,
                facecolor=colors["secondary"],
                edgecolor="#111111",
                linewidth=1.0,
                transform=fig.transFigure,
            )
        )

    # Horizontal arrow from A row 5 to B
    fig.add_artist(
        FancyArrowPatch(
            (0.502, 0.768),
            (0.600, 0.768),
            arrowstyle="-|>,head_length=4.5,head_width=2.6",
            color="#111111",
            linewidth=1.0,
            transform=fig.transFigure,
        )
    )

    # =========================================================================
    # Panel B: Stacked bar for target-only components (n = 194)
    # =========================================================================
    fig.text(0.600, 0.968, "B", fontsize=14, fontweight="bold", ha="left", va="top")

    bc_base_y = 0.785
    bc_scale = 0.000280  # 526 -> 0.1473; 277 -> 0.0776; 194 -> 0.0543
    b_bar_x = 0.640
    bar_w = 0.036

    b_segments = [
        (10, colors["cat_other"]),
        (36, colors["cat_energy"]),
        (4, colors["cat_dynamics"]),
        (46, colors["cat_protocol"]),
        (2, colors["cat_compute"]),
        (96, colors["b_unannotated"]),
    ]
    cur_y = bc_base_y
    for val, col in b_segments:
        hh = val * bc_scale
        fig.add_artist(
            Rectangle(
                (b_bar_x, cur_y),
                bar_w,
                hh,
                facecolor=col,
                edgecolor="none",
                transform=fig.transFigure,
            )
        )
        cur_y += hh
    fig.text(b_bar_x + bar_w / 2, cur_y + 0.006, "194", fontsize=9.8, ha="center", va="bottom")

    # Baseline under B
    fig.add_artist(
        plt.Line2D([0.618, 0.700], [bc_base_y, bc_base_y], color="#111111", linewidth=1.2, transform=fig.transFigure)
    )
    fig.text(b_bar_x + bar_w / 2 + 0.012, bc_base_y - 0.018, "仅见于目标库", fontsize=9.0, ha="center", va="center")

    # Panel B legend
    leg_b_x = 0.722
    fig.text(leg_b_x, 0.942, "人工标注分类", fontsize=9.5, ha="left", va="center")
    leg_b_items = [
        (colors["b_unannotated"], "未归类"),
        (colors["cat_compute"], "计算与调度"),
        (colors["cat_protocol"], "核心协议"),
        (colors["cat_dynamics"], "动态监测"),
        (colors["cat_energy"], "能量转换"),
        (colors["cat_other"], "其他机制"),
    ]
    for i, (fc, txt) in enumerate(leg_b_items):
        yy = 0.920 - i * 0.020
        fig.add_artist(
            Rectangle(
                (leg_b_x, yy - 0.006),
                0.011,
                0.011,
                facecolor=fc,
                edgecolor="none",
                transform=fig.transFigure,
            )
        )
        fig.text(leg_b_x + 0.016, yy, txt, fontsize=8.8, ha="left", va="center")

    # =========================================================================
    # Panel C: Stacked bars comparing absent (526) vs present (277)
    # =========================================================================
    fig.text(0.015, 0.730, "C", fontsize=14, fontweight="bold", ha="left", va="top")

    c_base_y = 0.556
    c_left_x = 0.286   # center = 0.304, aligned under Panel A row 5 '526' text
    c_right_x = 0.366  # center = 0.384, aligned under Panel A row 5 dark-blue bar

    c_left_segs = [
        (26, colors["cat_other"]),
        (54, colors["cat_energy"]),
        (50, colors["cat_dynamics"]),
        (74, colors["cat_protocol"]),
        (150, colors["cat_compute"]),
        (30, colors["c_unannotated"]),
        (142, colors["c_absent_ref"]),
    ]
    c_right_segs = [
        (38, colors["cat_other"]),
        (28, colors["cat_energy"]),
        (18, colors["cat_dynamics"]),
        (50, colors["cat_protocol"]),
        (48, colors["cat_compute"]),
        (14, colors["c_unannotated"]),
        (81, colors["c_absent_ref"]),
    ]

    for bx, segs, total_lbl in [
        (c_left_x, c_left_segs, "526"),
        (c_right_x, c_right_segs, "277"),
    ]:
        cy = c_base_y
        for val, col in segs:
            hh = val * bc_scale
            fig.add_artist(
                Rectangle(
                    (bx, cy),
                    bar_w,
                    hh,
                    facecolor=col,
                    edgecolor="none",
                    transform=fig.transFigure,
                )
            )
            cy += hh
        fig.text(bx + bar_w / 2, cy + 0.006, total_lbl, fontsize=9.8, ha="center", va="bottom")

    # Baseline under Panel C
    fig.add_artist(
        plt.Line2D([0.246, 0.448], [c_base_y, c_base_y], color="#111111", linewidth=1.2, transform=fig.transFigure)
    )
    fig.text(
        c_left_x + bar_w / 2,
        c_base_y - 0.022,
        "多节点共享，\n目标库缺失",
        fontsize=8.6,
        ha="center",
        va="center",
        linespacing=1.2,
    )
    fig.text(
        c_right_x + bar_w / 2,
        c_base_y - 0.022,
        "多节点共享，\n目标库存在",
        fontsize=8.6,
        ha="center",
        va="center",
        linespacing=1.2,
    )

    # Vertical connector arrows from Panel A row 5 to Panel C bars
    fig.add_artist(
        FancyArrowPatch(
            (c_left_x + bar_w / 2, 0.754),
            (c_left_x + bar_w / 2, c_base_y + 526 * bc_scale + 0.028),
            arrowstyle="-|>,head_length=5.0,head_width=2.8",
            color="#111111",
            linewidth=1.0,
            transform=fig.transFigure,
        )
    )
    fig.add_artist(
        FancyArrowPatch(
            (c_right_x + bar_w / 2, 0.754),
            (c_right_x + bar_w / 2, c_base_y + 277 * bc_scale + 0.028),
            arrowstyle="-|>,head_length=5.0,head_width=2.8",
            color="#111111",
            linewidth=1.0,
            transform=fig.transFigure,
        )
    )

    # Panel C legend (left of bars)
    leg_c_x = 0.092
    fig.text(leg_c_x, 0.697, "基准功能目录", fontsize=9.4, ha="left", va="center")
    leg_c_items = [
        (colors["c_absent_ref"], "#B5B7B8", "基准缺失"),
        (colors["c_unannotated"], "none", "未归类"),
        (colors["cat_compute"], "none", "计算与调度"),
        (colors["cat_protocol"], "none", "核心协议"),
        (colors["cat_dynamics"], "none", "动态监测"),
        (colors["cat_energy"], "none", "能量转换"),
        (colors["cat_other"], "none", "其他机制"),
    ]
    for i, (fc, ec, txt) in enumerate(leg_c_items):
        yy = 0.675 - i * 0.019
        fig.add_artist(
            Rectangle(
                (leg_c_x + 0.004, yy - 0.0055),
                0.011,
                0.011,
                facecolor=fc,
                edgecolor=ec,
                linewidth=0.7 if ec != "none" else 0.0,
                transform=fig.transFigure,
            )
        )
        fig.text(leg_c_x + 0.020, yy, txt, fontsize=8.8, ha="left", va="center")

    # =========================================================================
    # Panel D: Diverging horizontal bar charts across 5 categories
    # =========================================================================
    fig.text(0.015, 0.525, "D", fontsize=14, fontweight="bold", ha="left", va="top")

    def _draw_diverging_panel(rect, rows, strip_color, strip_title, strip_x, outer_x, xlim=(-31, 31), tick_bounds=(-30, 30), show_xlabel=False, legend_in_axes=False, label_x_pad=0.006, font_size=8.3):
        ax = fig.add_axes(rect)
        ax.set_facecolor("#FFFFFF")
        n = len(rows)
        # Rows are listed top-to-bottom; reverse so index n-1 is at top
        labels = [r[0] for r in rows][::-1]
        absent_vals = np.array([-r[1] for r in rows][::-1], dtype=float)
        present_vals = np.array([r[2] for r in rows][::-1], dtype=float)
        y = np.arange(n)

        ax.barh(y, absent_vals, height=0.80, color=colors["absent_bar"], edgecolor="none", zorder=2)
        ax.barh(y, present_vals, height=0.80, color=colors["primary"], edgecolor="none", zorder=2)
        ax.axvline(0, color="#9A9B9C", linewidth=0.9, zorder=3)

        ax.set_xlim(*xlim)
        ax.set_ylim(-0.65, n - 0.35)
        ax.set_xticks([-30, -20, -10, 0, 10, 20, 30])
        ax.set_xticklabels(["-30", "-20", "-10", "0", "10", "20", "30"], fontsize=8.5)
        ax.set_yticks([])

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_visible(False)
        ax.spines["bottom"].set_color("#111111")
        ax.spines["bottom"].set_linewidth(1.0)
        ax.spines["bottom"].set_bounds(tick_bounds[0], tick_bounds[1])
        ax.tick_params(axis="x", length=4, width=0.9, color="#111111", pad=2.5)

        if show_xlabel:
            ax.set_xlabel("多节点共享组件数", fontsize=9.2, labelpad=4)

        # Draw row labels in figure coordinates for uniform alignment right next to x=left
        l_edge, b_edge, w_ax, h_ax = rect
        for idx, lbl in enumerate(labels):
            fy = b_edge + ((idx + 0.65) / n) * h_ax
            fig.text(l_edge - label_x_pad, fy, lbl, fontsize=font_size, ha="right", va="center", color="#111111")

        # Draw vertical category color strip + rotated titles
        strip_w = 0.017
        fig.add_artist(
            Rectangle(
                (strip_x, b_edge + 0.002),
                strip_w,
                h_ax - 0.004,
                facecolor=strip_color,
                edgecolor="none",
                transform=fig.transFigure,
            )
        )
        fig.text(
            strip_x + strip_w / 2,
            b_edge + h_ax / 2,
            strip_title,
            fontsize=8.9,
            rotation=90,
            ha="center",
            va="center",
            color="#111111",
        )
        fig.text(
            outer_x,
            b_edge + h_ax / 2,
            "基准功能目录",
            fontsize=8.9,
            rotation=90,
            ha="center",
            va="center",
            color="#111111",
        )

        if legend_in_axes:
            lx = l_edge + w_ax * 0.56
            ly_top = b_edge + h_ax * 0.96
            fig.text(lx, ly_top, "多节点共享组件", fontsize=8.8, ha="left", va="center")
            for k, (col, txt) in enumerate([(colors["absent_bar"], "目标库缺失"), (colors["primary"], "目标库存在")]):
                yy = ly_top - 0.022 - k * 0.020
                fig.add_artist(
                    Rectangle(
                        (lx, yy - 0.006),
                        0.011,
                        0.011,
                        facecolor=col,
                        edgecolor="none",
                        transform=fig.transFigure,
                    )
                )
                fig.text(lx + 0.016, yy, txt, fontsize=8.6, ha="left", va="center")
        return ax

    # D1: Compute & Scheduling (28 rows, left side)
    d1_rows = [
        ("特征A: 缓冲与通路甲", 5, 0),
        ("特征A: 序列与映射乙", 11, 0),
        ("容错: 外部扰动隔离", 9, 0),
        ("流控: 通道聚合构建", 7, 0),
        ("流控: 旁路介质调节", 2, 0),
        ("流控: 通道逆向解析", 18, 1),
        ("资源: 锚点载体合成", 12, 1),
        ("增益: 辅助因子甲组", 4, 1),
        ("负载: 支路节拍转换", 12, 1),
        ("容错: 其余异常清除", 4, 1),
        ("基础: 桥接稳态维护", 7, 1),
        ("流控: 骨架边界调控", 4, 2),
        ("增益: 其余辅助因子", 4, 2),
        ("特征A: 回环排放模块", 1, 2),
        ("特征A: 节点耦合丙", 12, 3),
        ("容错: 过载信号消解", 11, 3),
        ("资源: 其余配位节点", 6, 3),
        ("特征A: 侧链分支丁", 10, 4),
        ("增益: 级联触发通道", 9, 4),
        ("流控: 其余域间转换", 16, 5),
        ("增益: 辅助因子乙组", 1, 5),
        ("特征A: 分支循环模块", 17, 6),
        ("载流: 信号中继单元", 8, 6),
        ("存储: 索引序列构建", 11, 7),
        ("负载: 主干循环网络", 6, 10),
        ("负载: 其余负载转换", 15, 11),
        ("资源: 复合簇群构建", 3, 16),
        ("资源: 多元配基协同", 11, 18),
    ]
    _draw_diverging_panel(
        rect=[0.228, 0.068, 0.238, 0.432],
        rows=d1_rows,
        strip_color=colors["cat_compute"],
        strip_title="计算与调度",
        strip_x=0.052,
        outer_x=0.036,
        xlim=(-30, 30),
        tick_bounds=(-30, 30),
        show_xlabel=True,
        legend_in_axes=True,
        label_x_pad=0.008,
        font_size=8.0,
    )

    # D2: Core Protocol (8 rows, right top)
    d2_rows = [
        ("基座校验与稳定性", 8, 0),
        ("转译适配执行器", 20, 1),
        ("转译规则修饰器", 13, 3),
        ("基座维护 (其他)", 0, 5),
        ("核心单元装配", 6, 12),
        ("译码调度 (其他)", 12, 13),
        ("指令流转管理", 26, 22),
        ("核心单元子组件", 28, 39),
    ]
    # Shared right column geometry so x=0 is laser-aligned across D2-D5
    r_rect_base = (0.720, 0.258)  # (left, width) for xlim=(-37, 41)
    _draw_diverging_panel(
        rect=[r_rect_base[0], 0.578, r_rect_base[1], 0.132],
        rows=d2_rows,
        strip_color=colors["cat_protocol"],
        strip_title="核心协议",
        strip_x=0.585,
        outer_x=0.569,
        xlim=(-37, 41),
        tick_bounds=(-30, 30),
        show_xlabel=False,
        label_x_pad=0.008,
        font_size=8.4,
    )

    # D3: Energy Conversion (8 rows, right 2nd)
    d3_rows = [
        ("级联模块 I", 35, 1),
        ("级联模块 II", 2, 2),
        ("耦合中继器 C", 2, 2),
        ("级联模块 I 装配", 13, 4),
        ("级联模块 IV", 4, 6),
        ("级联模块 III", 0, 8),
        ("级联模块 V", 5, 9),
        ("模块 II-V 装配", 21, 16),
    ]
    _draw_diverging_panel(
        rect=[r_rect_base[0], 0.408, r_rect_base[1], 0.132],
        rows=d3_rows,
        strip_color=colors["strip_energy"],
        strip_title="能量转换",
        strip_x=0.585,
        outer_x=0.569,
        xlim=(-37, 41),
        tick_bounds=(-30, 30),
        show_xlabel=False,
        label_x_pad=0.008,
        font_size=8.4,
    )

    # D4: Dynamics (8 rows, right 3rd)
    d4_rows = [
        ("拓扑褶皱调控", 5, 0),
        ("定向传输调度", 3, 0),
        ("分裂与聚合", 8, 2),
        ("异常熔断机制", 7, 2),
        ("内部回收机制", 6, 2),
        ("定向清理机制", 6, 2),
        ("节点接触界面", 3, 3),
        ("边界交互调控", 2, 4),
    ]
    _draw_diverging_panel(
        rect=[r_rect_base[0], 0.238, r_rect_base[1], 0.132],
        rows=d4_rows,
        strip_color=colors["strip_dynamics"],
        strip_title="动态监测",
        strip_x=0.585,
        outer_x=0.569,
        xlim=(-37, 41),
        tick_bounds=(-30, 30),
        show_xlabel=False,
        label_x_pad=0.008,
        font_size=8.4,
    )

    # D5: Other (8 rows, right bottom)
    d5_rows = [
        ("定向通道与辅助门", 3, 0),
        ("信号传导 (其他)", 0, 1),
        ("主动搬运单元", 1, 1),
        ("触发信号网络", 3, 7),
        ("跨界传输载体", 3, 7),
        ("分解处理器", 11, 9),
        ("协同伴随器", 0, 10),
        ("入口导入模块", 6, 23),
    ]
    _draw_diverging_panel(
        rect=[r_rect_base[0], 0.068, r_rect_base[1], 0.132],
        rows=d5_rows,
        strip_color=colors["cat_other"],
        strip_title="其他机制",
        strip_x=0.585,
        outer_x=0.569,
        xlim=(-37, 41),
        tick_bounds=(-30, 30),
        show_xlabel=True,
        label_x_pad=0.008,
        font_size=8.4,
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
