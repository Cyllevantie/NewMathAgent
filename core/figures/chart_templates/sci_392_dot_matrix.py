import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import ListedColormap, BoundaryNorm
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
    """Return (bin_colors[4], strip_colors[29], bg_color, grid_color, is_recolored)."""
    default_bins = ["#FDC288", "#E65164", "#822880", "#1B1247"]
    default_strip = [
        "#59B5E2", "#3B6CB7", "#9E3135", "#F8E72B", "#4DB857",
        "#E63932", "#1E1E1E", "#D968A1", "#8A42A6", "#9F358E",
        "#A8C92B", "#E88D67", "#C97A82", "#70C7DB", "#181F5B",
        "#C8D1DC", "#C1B8E0", "#9BD182", "#F2D5C4", "#4B78B4",
        "#731B1C", "#176A3C", "#7EC5B8", "#D2C2AE", "#F38E20",
        "#E89B2D", "#ECECEC", "#7DC8EA", "#7B4A2B",
    ]

    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolored = bool(cmap_env or pal_env or custom_env)

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        bin_colors = [matplotlib.colors.to_hex(cmap(v)) for v in (0.18, 0.44, 0.70, 0.94)]
    elif pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 4:
            bin_colors = [matplotlib.colors.to_hex(pal[i]) for i in range(4)]
        else:
            cmap = plt.get_cmap("viridis")
            bin_colors = [matplotlib.colors.to_hex(cmap(v)) for v in (0.18, 0.44, 0.70, 0.94)]
    else:
        bin_colors = default_bins

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if pal:
            strip_colors = [matplotlib.colors.to_hex(pal[i % len(pal)]) for i in range(29)]
        else:
            strip_colors = default_strip
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        strip_colors = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.95, 29)]
    else:
        strip_colors = default_strip

    if recolored:
        bg_color = "#E8EEF2"
        grid_color = "#D1DCE3"
    else:
        bg_color = "#F1F1F1"
        grid_color = "#E0E0E0"

    return bin_colors, strip_colors, bg_color, grid_color, recolored


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 33 desensitized Chinese systems/network pathway labels (single-line for crisp balance & zero overlap)
    row_labels = [
        "特征封装与界面映射通道-I",
        "张力丝束聚集负向调控",
        "核心动力模块协同演进",
        "周期相位跃迁与切换",
        "序列信息流转节律调控",
        "稳态衰减节点结构重构",
        "系统极性建立正向调控",
        "边界端区结构有序组织",
        "模态识别介导协同响应",
        "主控触发节点激活调控",
        "周期同步子链耦联稳固建立",
        "氧化电子传递链路",
        "高能偶联电子传递与能量合成",
        "基础产能转换过程",
        "势能驱动型能量合成",
        "主腔动力组件重构演化",
        "关键耦合因子产出调控",
        "B类感知节点信号链路",
        "F类高敏节点信号链路",
        "经典W类级联信号链路负调控",
        "异常扰动激惹响应",
        "高能传递链复合体有序组装",
        "降解标记转移子活性调控",
        "多环介质转换分解过程",
        "六元底物浓度变化响应",
        "编码链化学位点修饰",
        "传导信道绝缘包覆形成",
        "周期循环节律调控",
        "跨节点接点连接信号调控",
        "分支网络扩展边界生长负调控",
        "势能驱动型能量合成",
        "核心输出序列分解转换",
        "转运介质端基修饰",
    ]
    n_rows = len(row_labels)  # 33
    n_cols = 29
    col_labels = [f"M{i}" for i in range(1, n_cols + 1)]

    # Bubbles: (col_idx 0..28, row_idx 0..32 top-to-bottom, bin_idx 0..3, score 3.5..7.2)
    bubbles = [
        (0, 0, 0, 6.5),
        (1, 1, 1, 5.7),
        (1, 2, 1, 5.9),
        (2, 3, 0, 4.9),
        (3, 4, 0, 4.6),
        (4, 5, 0, 5.3),
        (5, 6, 0, 5.6),
        (6, 7, 0, 4.6),
        (7, 8, 3, 7.2),
        (7, 9, 3, 6.8),
        (8, 10, 0, 6.4),
        (9, 11, 3, 6.1),
        (10, 11, 3, 6.2),
        (9, 12, 3, 6.0),
        (10, 12, 3, 6.1),
        (9, 13, 2, 5.8),
        (24, 13, 3, 6.8),
        (10, 14, 3, 6.8),
        (25, 14, 3, 7.0),
        (11, 15, 1, 5.8),
        (11, 16, 1, 6.8),
        (12, 17, 0, 3.35),
        (13, 18, 0, 6.0),
        (13, 19, 0, 4.7),
        (14, 20, 3, 6.7),
        (15, 21, 2, 5.5),
        (27, 21, 1, 5.6),
        (16, 22, 0, 5.5),
        (17, 23, 2, 6.3),
        (18, 24, 0, 5.5),
        (19, 25, 0, 5.0),
        (20, 26, 0, 5.1),
        (21, 27, 0, 4.7),
        (22, 28, 1, 5.8),
        (23, 29, 1, 6.7),
        (24, 30, 3, 6.8),
        (25, 30, 3, 6.9),
        (26, 31, 1, 6.2),
        (28, 32, 0, 5.3),
    ]

    bin_colors, strip_colors, bg_color, grid_color, _ = _resolve_colors()

    # Exact score -> scatter marker area mapping (in pt^2)
    def score_to_area(s):
        # Smooth power scaling matching reference bubble radii (4 tiny, 7 bold)
        return float(np.clip(11.5 * ((s - 2.80) ** 1.68), 4.0, 170.0))

    fig = plt.figure(figsize=(10.0, 9.0), facecolor="#FFFFFF")

    # Main plot box matching reference proportions: x=[0.326, 0.895], y=[0.117, 0.933]
    ax_left, ax_bottom, ax_w, ax_h = 0.320, 0.116, 0.575, 0.818
    ax = fig.add_axes([ax_left, ax_bottom, ax_w, ax_h], facecolor=bg_color)

    # Panel label 'd' at top-left
    fig.text(
        0.048, 0.942, "d",
        fontsize=22, fontweight="bold", color="#111111",
        ha="left", va="center",
    )

    # Grid lines aligned with module columns & pathway rows
    for c in range(n_cols):
        ax.axvline(c, color=grid_color, linewidth=0.55, zorder=1)
    for r in range(n_rows):
        ax.axhline(r, color=grid_color, linewidth=0.55, zorder=1)

    # Plot bubbles
    xs = [b[0] for b in bubbles]
    ys = [b[1] for b in bubbles]
    cs = [bin_colors[b[2]] for b in bubbles]
    ss = [score_to_area(b[3]) for b in bubbles]

    ax.scatter(
        xs, ys, s=ss, c=cs,
        edgecolors="none", linewidths=0,
        alpha=1.0, zorder=3,
    )

    # Limits: inverted y so row 0 is at top
    ax.set_xlim(-0.55, n_cols - 0.45)
    ax.set_ylim(n_rows - 0.40, -0.60)

    # Y-axis labels & crisp ticks
    ax.set_yticks(range(n_rows))
    ax.set_yticklabels(row_labels, fontsize=9.6, color="#222222")
    ax.tick_params(axis="y", which="major", length=5.5, width=0.9, color="#333333", pad=5)
    ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)

    # Crisp 4-sided border
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#222222")
        spine.set_linewidth(0.95)

    # Bottom module color annotation strip sitting cleanly right below the plot frame
    strip_gap = 0.006
    strip_h = 0.0155
    strip_bottom = ax_bottom - strip_gap - strip_h
    ax_strip = fig.add_axes([ax_left, strip_bottom, ax_w, strip_h], facecolor="#FFFFFF")
    ax_strip.set_xlim(-0.55, n_cols - 0.45)
    ax_strip.set_ylim(0, 1)

    for c_idx in range(n_cols):
        rect = mpatches.Rectangle(
            (c_idx - 0.5, 0.0), 1.0, 1.0,
            facecolor=strip_colors[c_idx], edgecolor="none",
        )
        ax_strip.add_patch(rect)

    ax_strip.set_xticks(range(n_cols))
    ax_strip.set_xticklabels(col_labels, rotation=90, fontsize=9.2, color="#222222", va="top", ha="center")
    ax_strip.tick_params(axis="x", which="major", length=4.5, width=0.85, color="#333333", pad=3)
    ax_strip.tick_params(axis="y", which="both", left=False, right=False, labelleft=False)
    for spine in ax_strip.spines.values():
        spine.set_visible(False)

    # --- Right-side legends matching reference exact stacked vertical layout ---
    # 1. Discrete colorbar for log(P)
    cb_left = 0.908
    cb_w = 0.019
    cb_bottom = 0.576
    cb_h = 0.094
    cax = fig.add_axes([cb_left, cb_bottom, cb_w, cb_h])
    cmap_disc = ListedColormap(bin_colors)
    norm_disc = BoundaryNorm([0, 2.5, 5.0, 7.5, 10.0], cmap_disc.N)
    cb = matplotlib.colorbar.ColorbarBase(
        cax, cmap=cmap_disc, norm=norm_disc,
        boundaries=[0, 2.5, 5.0, 7.5, 10.0],
        ticks=[2.5, 5.0, 7.5],
        orientation="vertical",
    )
    cb.ax.set_yticklabels(["2.5", "5.0", "7.5"], fontsize=9.6, color="#222222")
    cb.ax.tick_params(axis="y", length=0, pad=4)
    cb.outline.set_visible(False)

    # Vertical colorbar title sitting directly above the colorbar
    fig.text(
        cb_left + cb_w * 0.52, cb_bottom + cb_h + 0.014,
        r"$\log(P)$",
        fontsize=12.4, color="#1A1A1A",
        rotation=90, ha="center", va="bottom",
    )

    # 2. Bubble size legend for log(综合评分)
    leg_left = 0.901
    leg_bottom = 0.244
    leg_w = 0.068
    leg_h = 0.088
    ax_leg = fig.add_axes([leg_left, leg_bottom, leg_w, leg_h], facecolor="none")
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(-0.45, 3.45)
    ax_leg.axis("off")

    size_vals = [4, 5, 6, 7]
    for idx, val in enumerate(size_vals):
        y_pos = 3 - idx  # 4 at top, 7 at bottom matching reference
        ax_leg.scatter(
            [0.24], [y_pos], s=[score_to_area(val)],
            c="#1A1A1A", edgecolors="none", zorder=3,
        )
        ax_leg.text(
            0.46, y_pos, f"{val}",
            fontsize=9.6, color="#222222",
            ha="left", va="center",
        )

    # Vertical size legend title sitting directly above the legend dots
    fig.text(
        cb_left + cb_w * 0.52, leg_bottom + leg_h + 0.010,
        r"$\log$(" + "综合评分" + r")",
        fontsize=11.8, color="#1A1A1A",
        rotation=90, ha="center", va="bottom",
    )

    # Invisible full-canvas anchor patch to preserve exact 1.11 aspect ratio under tight cropping
    fig.patches.append(
        mpatches.Rectangle(
            (0.0, 0.0), 1.0, 1.0,
            transform=fig.transFigure,
            facecolor="none", edgecolor="none",
        )
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
