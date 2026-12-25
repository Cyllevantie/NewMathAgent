# -*- coding: utf-8 -*-
"""1:1 Replication of d00140 (Nature dual-panel nested donut chart, lib1_00950_m04.png).

Genericized domain: 多模态细粒度与空间拓扑数据集分层规模构成统计.
Dependencies: numpy, matplotlib, core.figures.plot_utils.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.patches import Patch, Rectangle, Wedge
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


# Exact colors sampled from the original Nature figure
_ORIG_OUTER_COLORS = [
    "#F07593",  # coral pink (top-right)
    "#8EE5F8",  # sky blue
    "#FFED75",  # butter yellow
    "#F684F0",  # orchid magenta
    "#D9F58F",  # pastel lime
    "#F9B483",  # soft apricot peach
    "#8EA1E8",  # periwinkle blue
    "#FCD8E5",  # pale blush pink
    "#BD78D2",  # lilac purple
    "#8AD293",  # soft mint green
]

_ORIG_INNER_COLORS = [
    "#999999",  # 基准网格采集 (gray)
    "#5EA6CD",  # 高分增强采集 (steel blue)
    "#D9DAEB",  # 多源融合采集 (soft lavender)
    "#33C4BD",  # 实时流式采集 (teal)
    "#343434",  # 细粒度向量化 (charcoal)
]


def _resolve_palettes() -> tuple[list[str], list[str]]:
    """Use exact original Nature pastel palette by default; switch live when NMA_FIG_* is set."""
    use_custom = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if not use_custom:
        return list(_ORIG_OUTER_COLORS), list(_ORIG_INNER_COLORS)

    base = list(get_palette("auto"))
    if not base:
        return list(_ORIG_OUTER_COLORS), list(_ORIG_INNER_COLORS)

    cmap_name = os.environ.get("NMA_FIG_CMAP")
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
    else:
        cmap = LinearSegmentedColormap.from_list("nma_dyn", base)

    outer = [matplotlib.colors.to_hex(cmap(i / 9.0)) for i in range(10)]
    # Mix lightly with white for readable outer ring pastel feel while preserving distinct recolor
    outer_soft = []
    for hx in outer:
        r, g, b = to_rgb(hx)
        outer_soft.append(matplotlib.colors.to_hex((0.78 * r + 0.22, 0.78 * g + 0.22, 0.78 * b + 0.22)))

    inner = [base[i % len(base)] for i in range(5)]
    return outer_soft, inner


def _draw_nested_donut(
    ax: plt.Axes,
    cx: float,
    cy: float,
    outer_vals: list[float],
    outer_labels: list[str],
    outer_colors: list[str],
    inner_breakdown: list[list[float]],
    inner_colors: list[str],
    center_lines: list[str],
    outside_label_idx: set[int],
    label_radius_overrides: dict[int, float] | None = None,
    label_angle_overrides: dict[int, float] | None = None,
    r_outer: float = 0.94,
    r_outer_in: float = 0.53,
    r_inner_out: float = 0.48,
    r_inner_in: float = 0.35,
) -> None:
    """Draw a clean two-ring nested donut starting at 12 o'clock going clockwise."""
    total = float(sum(outer_vals))
    theta = 90.0
    overrides_r = label_radius_overrides or {}
    overrides_a = label_angle_overrides or {}

    for i, (val, label, col, sub_w) in enumerate(
        zip(outer_vals, outer_labels, outer_colors, inner_breakdown)
    ):
        span = 360.0 * (val / total)
        t_start = theta - span
        t_end = theta
        t_mid = 0.5 * (t_start + t_end) + overrides_a.get(i, 0.0)

        # Outer sector
        ax.add_patch(
            Wedge(
                (cx, cy),
                r_outer,
                t_start,
                t_end,
                width=(r_outer - r_outer_in),
                facecolor=col,
                edgecolor="none",
                linewidth=0.0,
                zorder=2,
            )
        )

        # Inner sector subdivisions mapped proportionally inside the same angular span
        sub_sum = float(sum(sub_w))
        if sub_sum > 0:
            sub_t = theta
            for sw, scol in zip(sub_w, inner_colors):
                if sw <= 0:
                    continue
                s_span = span * (sw / sub_sum)
                ax.add_patch(
                    Wedge(
                        (cx, cy),
                        r_inner_out,
                        sub_t - s_span,
                        sub_t,
                        width=(r_inner_out - r_inner_in),
                        facecolor=scol,
                        edgecolor="none",
                        linewidth=0.0,
                        zorder=3,
                    )
                )
                sub_t -= s_span

        # Label placement (inside sector or cleanly outside near rim)
        ang = np.deg2rad(t_mid)
        if i in outside_label_idx:
            rl = overrides_r.get(i, r_outer + 0.115)
            lx = cx + rl * np.cos(ang)
            ly = cy + rl * np.sin(ang)
            ha = "left" if np.cos(ang) > 0.18 else ("right" if np.cos(ang) < -0.18 else "center")
            va = "bottom" if np.sin(ang) > 0.25 else ("top" if np.sin(ang) < -0.25 else "center")
            ax.text(
                lx,
                ly,
                label,
                ha=ha,
                va=va,
                fontsize=12.5,
                color="#141414",
                fontweight="normal",
                zorder=5,
            )
        else:
            rl = overrides_r.get(i, 0.5 * (r_outer + r_outer_in))
            lx = cx + rl * np.cos(ang)
            ly = cy + rl * np.sin(ang)
            ax.text(
                lx,
                ly,
                label,
                ha="center",
                va="center",
                fontsize=12.2,
                color="#141414",
                fontweight="normal",
                zorder=5,
            )

        theta -= span

    # Subtle crisp white ring border separating outer and inner rings
    ax.add_patch(
        Wedge(
            (cx, cy),
            r_outer_in,
            0,
            360,
            width=(r_outer_in - r_inner_out),
            facecolor="#FFFFFF",
            edgecolor="none",
            zorder=4,
        )
    )
    # Center white disk
    ax.add_patch(
        plt.Circle((cx, cy), r_inner_in, facecolor="#FFFFFF", edgecolor="none", zorder=4)
    )

    # Centered total label
    center_text = "\n".join(center_lines)
    ax.text(
        cx,
        cy,
        center_text,
        ha="center",
        va="center",
        fontsize=13.5,
        linespacing=1.32,
        color="#111111",
        fontweight="normal",
        zorder=6,
    )


def main() -> None:
    outer_colors, inner_colors = _resolve_palettes()

    # Exact aspect ratio matching original 1749 x 1328 (ar = 1.317)
    fig = plt.figure(figsize=(8.8, 6.68), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_aspect("auto")
    ax.axis("off")

    # Separate equal-aspect drawing axes so circles are mathematically perfect
    ax_plot = fig.add_axes([0.05, 0.175, 0.92, 0.68])
    ax_plot.set_xlim(-1.42, 3.04)
    ax_plot.set_ylim(-1.08, 1.38)
    ax_plot.set_aspect("equal", adjustable="box")
    ax_plot.axis("off")

    # Concise genericized engineering/AI domain labels (zero biomedical terms)
    labels = ["能源", "传感", "遥感", "控制", "物流", "制造", "网络", "调度", "仿真", "视觉"]

    # Outer ring angular proportions closely replicating original Nature chart (sum = 360)
    left_vals = [15.0, 17.0, 19.0, 20.0, 21.0, 24.0, 33.0, 38.0, 55.0, 118.0]
    right_vals = [14.0, 45.0, 14.0, 42.0, 17.0, 41.0, 56.0, 31.0, 44.0, 56.0]

    # Inner modality order: [基准网格(gray), 高分增强(steel), 多源融合(lav), 实时流式(teal), 细粒度向量(charcoal)]
    left_inner = [
        [0.62, 0.18, 0.00, 0.20, 0.00],  # 能源 (predominantly gray with thin teal/blue sliver)
        [0.68, 0.16, 0.16, 0.00, 0.00],  # 传感
        [0.74, 0.00, 0.14, 0.12, 0.00],  # 遥感
        [0.76, 0.00, 0.12, 0.12, 0.00],  # 控制
        [0.68, 0.12, 0.10, 0.10, 0.00],  # 物流
        [0.64, 0.00, 0.00, 0.36, 0.00],  # 制造
        [0.62, 0.16, 0.08, 0.14, 0.00],  # 网络
        [0.84, 0.00, 0.07, 0.09, 0.00],  # 调度
        [0.86, 0.00, 0.05, 0.09, 0.00],  # 仿真
        [0.86, 0.06, 0.03, 0.05, 0.00],  # 视觉
    ]

    right_inner = [
        [0.00, 0.46, 0.00, 0.00, 0.54],  # 能源
        [0.08, 0.16, 0.22, 0.24, 0.30],  # 传感
        [0.00, 0.22, 0.20, 0.22, 0.36],  # 遥感
        [0.00, 0.00, 0.36, 0.28, 0.36],  # 控制
        [0.00, 0.00, 0.28, 0.34, 0.38],  # 物流
        [0.10, 0.16, 0.20, 0.26, 0.28],  # 制造
        [0.08, 0.24, 0.22, 0.22, 0.24],  # 网络
        [0.06, 0.12, 0.20, 0.32, 0.30],  # 调度
        [0.08, 0.24, 0.22, 0.22, 0.24],  # 仿真
        [0.00, 0.20, 0.24, 0.28, 0.28],  # 视觉
    ]

    # Left nested donut
    _draw_nested_donut(
        ax_plot,
        cx=-0.26,
        cy=-0.02,
        outer_vals=left_vals,
        outer_labels=labels,
        outer_colors=outer_colors,
        inner_breakdown=left_inner,
        inner_colors=inner_colors,
        center_lines=["132", "组样本"],
        outside_label_idx={0, 1, 2},
        label_radius_overrides={
            0: 0.99,
            1: 1.00,
            2: 1.00,
            3: 0.74,
            4: 0.74,
            5: 0.74,
            6: 0.74,
            7: 0.74,
            8: 0.74,
            9: 0.74,
        },
        label_angle_overrides={
            0: 1.0,
            1: 0.0,
            2: -1.0,
        },
    )

    # Right nested donut
    _draw_nested_donut(
        ax_plot,
        cx=2.04,
        cy=-0.02,
        outer_vals=right_vals,
        outer_labels=labels,
        outer_colors=outer_colors,
        inner_breakdown=right_inner,
        inner_colors=inner_colors,
        center_lines=["1,000 万", "条特征"],
        outside_label_idx={0},
        label_radius_overrides={
            0: 1.00,
            1: 0.73,
            2: 0.74,
            3: 0.73,
            4: 0.74,
            5: 0.73,
            6: 0.73,
            7: 0.74,
            8: 0.73,
            9: 0.73,
        },
    )

    # Column subtitles + thin crisp horizontal rules (matching original Nature layout)
    ax_plot.text(-0.26, 1.32, "空间拓扑样本", ha="center", va="bottom", fontsize=14.5, color="#141414")
    ax_plot.plot([-1.06, 0.54], [1.24, 1.24], color="#1e1e1e", linewidth=1.0)

    ax_plot.text(2.04, 1.32, "细粒度特征谱", ha="center", va="bottom", fontsize=14.5, color="#141414")
    ax_plot.plot([1.24, 2.84], [1.24, 1.24], color="#1e1e1e", linewidth=1.0)

    # Bold lowercase Nature panel label "b"
    ax.text(0.042, 0.928, "b", ha="left", va="center", fontsize=22, fontweight="bold", color="#000000")

    # Main 2-line centered title
    ax.text(
        0.50,
        0.908,
        "多模态细粒度与空间拓扑数据集\n分层规模构成统计",
        ha="center",
        va="center",
        fontsize=15.5,
        linespacing=1.28,
        color="#111111",
    )

    # Bottom 2-column square swatch legend (exact visual rhythm of original)
    leg_items_left = [
        (inner_colors[0], "基准网格采集"),
        (inner_colors[1], "高分增强采集"),
        (inner_colors[2], "多源融合采集"),
    ]
    leg_items_right = [
        (inner_colors[3], "实时流式采集"),
        (inner_colors[4], "细粒度向量化"),
    ]

    sw_w, sw_h = 0.034, 0.0448
    for idx, (col, txt) in enumerate(leg_items_left):
        y0 = 0.140 - idx * 0.056
        ax.add_patch(Rectangle((0.265, y0), sw_w, sw_h, facecolor=col, edgecolor="none", transform=ax.transAxes))
        ax.text(0.312, y0 + sw_h * 0.5, txt, ha="left", va="center", fontsize=12.8, color="#181818")

    for idx, (col, txt) in enumerate(leg_items_right):
        y0 = 0.140 - idx * 0.056
        ax.add_patch(Rectangle((0.630, y0), sw_w, sw_h, facecolor=col, edgecolor="none", transform=ax.transAxes))
        ax.text(0.677, y0 + sw_h * 0.5, txt, ha="left", va="center", fontsize=12.8, color="#181818")

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00140.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
