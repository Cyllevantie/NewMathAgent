import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _lighten(hex_color: str, factor: float = 0.68) -> str:
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r = int(r + (255 - r) * factor)
    g = int(g + (255 - g) * factor)
    b = int(b + (255 - b) * factor)
    return f"#{r:02X}{g:02X}{b:02X}"


def build_data():
    # 40x8 normalized response matrix reconstructed from the reference block-diagonal pattern
    mat = np.array([
        [0.95, 0.31, 0.30, 0.29, 0.38, 0.31, 0.28, 0.28],
        [0.90, 0.38, 0.27, 0.26, 0.49, 0.29, 0.26, 0.26],
        [0.90, 0.27, 0.40, 0.29, 0.42, 0.33, 0.28, 0.27],
        [0.93, 0.31, 0.35, 0.29, 0.38, 0.32, 0.29, 0.28],
        [0.88, 0.22, 0.44, 0.27, 0.42, 0.39, 0.27, 0.23],
        [0.30, 0.93, 0.28, 0.28, 0.30, 0.31, 0.32, 0.39],
        [0.41, 0.88, 0.21, 0.26, 0.26, 0.37, 0.50, 0.33],
        [0.49, 0.86, 0.25, 0.37, 0.27, 0.32, 0.34, 0.28],
        [0.31, 0.91, 0.30, 0.34, 0.31, 0.32, 0.34, 0.34],
        [0.33, 0.89, 0.35, 0.34, 0.31, 0.29, 0.33, 0.37],
        [0.26, 0.19, 0.86, 0.36, 0.52, 0.37, 0.29, 0.34],
        [0.28, 0.08, 0.91, 0.33, 0.38, 0.37, 0.27, 0.29],
        [0.26, 0.24, 0.93, 0.38, 0.38, 0.29, 0.26, 0.36],
        [0.36, 0.21, 0.87, 0.27, 0.36, 0.33, 0.26, 0.30],
        [0.26, 0.27, 0.82, 0.29, 0.61, 0.32, 0.35, 0.37],
        [0.31, 0.32, 0.31, 0.94, 0.31, 0.31, 0.30, 0.32],
        [0.29, 0.29, 0.32, 0.95, 0.32, 0.33, 0.32, 0.30],
        [0.28, 0.30, 0.33, 0.95, 0.29, 0.34, 0.32, 0.32],
        [0.28, 0.29, 0.29, 0.94, 0.30, 0.31, 0.34, 0.36],
        [0.39, 0.31, 0.29, 0.93, 0.31, 0.32, 0.29, 0.29],
        [0.30, 0.31, 0.27, 0.38, 0.93, 0.33, 0.26, 0.33],
        [0.27, 0.20, 0.38, 0.31, 0.90, 0.36, 0.30, 0.33],
        [0.34, 0.14, 0.50, 0.28, 0.86, 0.29, 0.26, 0.44],
        [0.32, 0.16, 0.53, 0.31, 0.85, 0.26, 0.24, 0.40],
        [0.27, 0.18, 0.54, 0.31, 0.82, 0.34, 0.30, 0.29],
        [0.27, 0.24, 0.28, 0.29, 0.40, 0.88, 0.51, 0.29],
        [0.34, 0.25, 0.32, 0.29, 0.32, 0.84, 0.46, 0.26],
        [0.38, 0.28, 0.29, 0.24, 0.30, 0.85, 0.42, 0.26],
        [0.57, 0.20, 0.34, 0.38, 0.28, 0.82, 0.33, 0.35],
        [0.20, 0.17, 0.29, 0.36, 0.26, 0.82, 0.45, 0.41],
        [0.25, 0.27, 0.25, 0.32, 0.36, 0.40, 0.89, 0.39],
        [0.30, 0.26, 0.27, 0.27, 0.38, 0.42, 0.88, 0.36],
        [0.26, 0.31, 0.26, 0.31, 0.27, 0.44, 0.89, 0.32],
        [0.28, 0.33, 0.28, 0.30, 0.32, 0.35, 0.90, 0.37],
        [0.24, 0.28, 0.30, 0.29, 0.44, 0.32, 0.91, 0.38],
        [0.25, 0.35, 0.27, 0.25, 0.43, 0.29, 0.32, 0.95],
        [0.24, 0.27, 0.29, 0.27, 0.50, 0.31, 0.35, 0.92],
        [0.24, 0.36, 0.24, 0.30, 0.49, 0.29, 0.36, 0.91],
        [0.26, 0.31, 0.28, 0.32, 0.56, 0.31, 0.34, 0.89],
        [0.19, 0.33, 0.26, 0.27, 0.55, 0.29, 0.37, 0.87],
    ], dtype=float)

    row_labels = [
        "初态-01", "频偏-A2", "基准-03", "增益-B4", "偏移-05",
        "外环-01", "边缘-C2", "耦合-03", "衰减-D4", "阻尼-05",
        "参照-01", "零偏-E2", "稳态-03", "基线-F4", "漂移-05",
        "波动-01", "脉冲-G2", "谐波-03", "瞬态-H4", "扰动-05",
        "低载-01", "温升-J2", "压降-03", "滞后-K4", "相位-05",
        "高载-01", "峰值-L2", "噪声-03", "带宽-M4", "通量-05",
        "迁移-01", "跨域-N2", "映射-03", "残差-P4", "熵值-05",
        "边界-01", "阈值-Q2", "饱和-03", "收敛-R4", "裕度-05",
    ]
    col_labels = ["核心", "外围", "参照", "异常", "低载", "高载", "迁移", "边界"]

    # 50x2 dot plot relative radii (0..1)
    top_right = np.array([
        0.18, 0.16, 0.62, 0.44, 0.18, 0.72, 0.20, 0.65, 0.18, 0.56,
        0.62, 0.50, 0.54, 0.52, 0.46, 0.62, 0.66, 0.60, 0.60, 0.78,
        0.18, 0.48, 0.48, 0.68, 0.20,
    ])
    bot_left = np.array([
        0.54, 0.58, 0.54, 0.52, 0.12, 0.12, 0.34, 0.62, 0.48, 0.14,
        0.88, 0.56, 0.58, 0.62, 0.48, 0.90, 0.56, 0.70, 0.14, 0.12,
        0.66, 0.58, 0.82, 0.48, 0.68,
    ])
    dot_radii = np.zeros((50, 2), dtype=float)
    dot_radii[:25, 0] = 0.92
    dot_radii[:25, 1] = top_right
    dot_radii[25:, 0] = bot_left
    dot_radii[25:, 1] = 0.92

    dp_labels = [
        "谱线01", "能带02", "初态03", "边缘04", "节拍05",
        "增益06", "幅频07", "耦合08", "节拍09", "通道10",
        "环路11", "谐振12", "漂移13", "偏置14", "响应15",
        "增益16", "阈值17", "门控18", "通量19", "惯性20",
        "阻尼21", "谐波22", "阶跃23", "调制24", "相干25",
        "基底26", "网点27", "空腔28", "频谱29", "低频30",
        "高频31", "噪底32", "暂态33", "稳态34", "扰动35",
        "截断36", "映射37", "斜率38", "漂移39", "门限40",
        "零点41", "极点42", "相位43", "残余44", "脉冲45",
        "散布46", "包络47", "模态48", "零偏49", "衰减50",
    ]
    return mat, row_labels, col_labels, dot_radii, dp_labels


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Theme / colormap recolor hooks
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    use_theme = bool(pal_env or custom_env)

    if cmap_env:
        hm_cmap = plt.get_cmap(cmap_env)
    else:
        hm_cmap = LinearSegmentedColormap.from_list(
            "ref_rdbu",
            ["#0868AC", "#3B8CC4", "#7BB0D4", "#C2D8E8", "#F9F4F2", "#F4B49C", "#DE5644", "#C4161C"],
            N=256,
        )

    if use_theme:
        pal = get_palette("auto")
        dot_red = pal[0]
        dot_blue = pal[1]
        venn_left_fill = _lighten(pal[2], 0.65)
        venn_right_fill = _lighten(pal[3], 0.72)
        venn_dash_color = pal[0]
        legend_colors = [pal[i % len(pal)] for i in range(5)]
    else:
        dot_red = "#F50808"
        dot_blue = "#0808F5"
        venn_left_fill = "#D4DBFA"
        venn_right_fill = "#D9D9D9"
        venn_dash_color = "#FF0000"
        legend_colors = ["#00A651", "#FBB040", "#FF0000", "#2E3192", "#EC008C"]

    mat, row_labels, col_labels, dot_radii, dp_labels = build_data()

    # Exact reference aspect ratio W/H = 843/1177 = 0.7162
    fig = plt.figure(figsize=(7.025, 9.808), facecolor="#FFFFFF")

    # ── Panel b: 40x8 Heatmap ────────────────────────────────────────────────
    ax_hm = fig.add_axes([0.155, 0.362, 0.505, 0.576])
    ax_hm.imshow(mat, aspect="auto", cmap=hm_cmap, vmin=0.0, vmax=1.0, interpolation="nearest")
    ax_hm.set_xlim(-0.5, 7.5)
    ax_hm.set_ylim(39.5, -0.5)

    # Subtle light gridlines separating cells
    ax_hm.set_xticks(np.arange(-0.5, 8, 1), minor=True)
    ax_hm.set_yticks(np.arange(-0.5, 40, 1), minor=True)
    ax_hm.grid(which="minor", color="#D8E0EA", linestyle="-", linewidth=0.45)
    ax_hm.tick_params(which="minor", bottom=False, left=False)

    ax_hm.set_xticks(np.arange(8))
    ax_hm.set_xticklabels(col_labels, fontsize=8.1, color="#111111")
    ax_hm.tick_params(axis="x", length=0, pad=4)

    ax_hm.set_yticks(np.arange(40))
    ax_hm.set_yticklabels(row_labels, fontsize=7.0, color="#111111")
    ax_hm.tick_params(axis="y", length=0, pad=4)

    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    # Super-group underlines and diagonal Chinese labels (scalex/y=False prevents ylim expansion!)
    groups = [
        (0, 1, "初始阶段", 40),
        (2, 2, "基准对照", 40),
        (3, 3, "结构异常\n工况簇", 40),
        (4, 7, "复合扰动工况", 40),
    ]
    for c0, c1, label, rot in groups:
        x_start = c0 - 0.42
        x_end = c1 + 0.42
        ax_hm.plot(
            [x_start, x_end],
            [41.45, 41.45],
            color="#222222",
            linewidth=0.85,
            clip_on=False,
            scalex=False,
            scaley=False,
        )
        cx = 0.5 * (c0 + c1)
        ax_hm.text(
            cx + 0.14,
            41.95,
            label,
            ha="right",
            va="top",
            rotation=rot,
            rotation_mode="anchor",
            fontsize=7.9,
            color="#111111",
            linespacing=1.08,
            clip_on=False,
        )

    # Colorbar positioned beside bottom-right of heatmap (aligned with row 39)
    cax = fig.add_axes([0.676, 0.362, 0.017, 0.075])
    grad = np.linspace(1.0, 0.0, 256).reshape(256, 1)
    cax.imshow(grad, aspect="auto", cmap=hm_cmap, vmin=0.0, vmax=1.0)
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_edgecolor("#444444")
        sp.set_linewidth(0.45)
    cax.text(0.5, 1.07, "高", transform=cax.transAxes, ha="center", va="bottom", fontsize=7.6, color="#111111")
    cax.text(0.5, -0.07, "低", transform=cax.transAxes, ha="center", va="top", fontsize=7.6, color="#111111")
    cax.text(1.85, 0.5, "响应强度", transform=cax.transAxes, ha="center", va="center", rotation=90, fontsize=8.0, color="#111111")

    # ── Panel c: 50x2 Tall Dot Plot ──────────────────────────────────────────
    ax_dp = fig.add_axes([0.862, 0.212, 0.074, 0.718])
    ax_dp.set_xlim(-0.5, 1.5)
    ax_dp.set_ylim(49.5, -0.5)
    ax_dp.set_facecolor("#FFFFFF")

    # Compute dot sizes in points^2 so max circle fills ~95% of row height nicely
    max_pts = 10.9
    for r in range(50):
        for c in range(2):
            rad = dot_radii[r, c]
            col = (dot_red if c == 0 else dot_blue) if r < 25 else (dot_blue if c == 0 else dot_red)
            s_val = (rad * max_pts) ** 2
            ax_dp.scatter(c, r, s=s_val, color=col, edgecolors="none", zorder=3)

    ax_dp.set_yticks(np.arange(50))
    ax_dp.set_yticklabels(dp_labels, fontsize=6.4, color="#111111")
    ax_dp.tick_params(axis="y", length=2.0, width=0.55, pad=3, color="#222222")

    ax_dp.set_xticks([0, 1])
    ax_dp.set_xticklabels(["初始态", "对照态"], rotation=58, ha="right", rotation_mode="anchor", fontsize=7.6, color="#111111")
    ax_dp.tick_params(axis="x", length=2.0, width=0.55, pad=3, color="#222222")

    for sp in ax_dp.spines.values():
        sp.set_visible(True)
        sp.set_color("#111111")
        sp.set_linewidth(0.75)

    # ── Panel o: Venn Diagram + Leader Lines + Legend ────────────────────────
    ax_v = fig.add_axes([0.04, 0.028, 0.72, 0.225])
    ax_v.set_xlim(0.0, 1.0)
    ax_v.set_ylim(0.0, 0.43)
    ax_v.set_aspect("equal")
    ax_v.axis("off")

    # Circle geometry (exact visual match: left circle slightly larger)
    cx1, cy1, r1 = 0.245, 0.195, 0.170
    cx2, cy2, r2 = 0.340, 0.195, 0.138

    # Base circles
    c1_fill = patches.Circle((cx1, cy1), r1, facecolor=venn_left_fill, edgecolor="#111111", linewidth=0.95, zorder=1)
    c2_fill = patches.Circle((cx2, cy2), r2, facecolor=venn_right_fill, edgecolor="#111111", linewidth=0.95, zorder=2)
    ax_v.add_patch(c1_fill)
    ax_v.add_patch(c2_fill)

    # Redraw left circle black outline subtly on top only where outside right circle? Keep crisp black outline for both
    c1_edge = patches.Circle((cx1, cy1), r1, facecolor="none", edgecolor="#111111", linewidth=0.85, zorder=4)
    ax_v.add_patch(c1_edge)

    # Exact circle-circle intersection points for dashed red lens outline
    d = cx2 - cx1
    a_dist = (r1 ** 2 - r2 ** 2 + d ** 2) / (2.0 * d)
    h_int = np.sqrt(max(r1 ** 2 - a_dist ** 2, 0.0))
    ix = cx1 + a_dist
    iy_top = cy1 + h_int
    iy_bot = cy1 - h_int

    # Right arc (part of circle 1 from iy_bot to iy_top going right)
    ang1_bot = np.arctan2(iy_bot - cy1, ix - cx1)
    ang1_top = np.arctan2(iy_top - cy1, ix - cx1)
    t1 = np.linspace(ang1_bot, ang1_top, 120)
    arc1_x = cx1 + r1 * np.cos(t1)
    arc1_y = cy1 + r1 * np.sin(t1)

    # Left arc (part of circle 2 from iy_top counter-clockwise through left to iy_bot)
    ang2_top = np.arctan2(iy_top - cy2, ix - cx2)
    ang2_bot = np.arctan2(iy_bot - cy2, ix - cx2)
    if ang2_bot < ang2_top:
        ang2_bot += 2.0 * np.pi
    t2 = np.linspace(ang2_top, ang2_bot, 120)
    arc2_x = cx2 + r2 * np.cos(t2)
    arc2_y = cy2 + r2 * np.sin(t2)

    lens_x = np.concatenate([arc1_x, arc2_x])
    lens_y = np.concatenate([arc1_y, arc2_y])
    ax_v.plot(lens_x, lens_y, color=venn_dash_color, linestyle="--", linewidth=1.35, zorder=5)

    # Numeric labels inside Venn regions
    ax_v.text(0.138, cy1, "1,316", ha="center", va="center", fontsize=8.8, color="#111111", zorder=6)
    ax_v.text(0.308, cy1, "997", ha="center", va="center", fontsize=8.8, color="#111111", zorder=6)
    ax_v.text(0.447, cy1, "412", ha="center", va="center", fontsize=8.6, color="#111111", zorder=6)

    # Circle annotations
    ax_v.text(
        0.015, 0.088, "初始状态\n对比\n稳态/对照",
        ha="left", va="top", fontsize=8.6, color="#111111", linespacing=1.18,
    )
    ax_v.text(
        0.378, 0.348, "异常工况\n对比稳态/对照",
        ha="left", va="bottom", fontsize=8.6, color="#111111", linespacing=1.18,
    )

    # Legend header & 5 colored square items
    leg_x_sq = 0.525
    leg_x_txt = 0.556
    sq_size = 0.022
    ax_v.text(leg_x_sq, 0.258, "共同偏离特征簇", ha="left", va="bottom", fontsize=8.8, fontweight="bold", color="#111111")

    legend_items = [
        "结构演化与网络重构",
        "单元耦合与界面过程",
        "防御响应与鲁棒过程",
        "拓扑连通与通道扩张",
        "能量调度与损耗过程",
    ]
    ys = [0.222, 0.180, 0.138, 0.096, 0.054]

    # Dashed red leader tail from bottom intersection to branch point, then fan to 5 squares
    tail_x = 0.415
    tail_y = iy_bot
    ax_v.plot([ix, tail_x], [iy_bot, tail_y], color=venn_dash_color, linestyle="--", linewidth=0.95, zorder=4)
    for y_item, col, txt in zip(ys, legend_colors, legend_items):
        ax_v.plot([tail_x, leg_x_sq - 0.004], [tail_y, y_item], color=venn_dash_color, linestyle=(0, (2.2, 1.8)), linewidth=0.80, zorder=4)
        rect = patches.Rectangle(
            (leg_x_sq, y_item - sq_size / 2.0),
            sq_size,
            sq_size,
            facecolor=col,
            edgecolor="none",
            zorder=5,
        )
        ax_v.add_patch(rect)
        ax_v.text(leg_x_txt, y_item, txt, ha="left", va="center", fontsize=8.4, color="#111111", zorder=5)

    # ── Bold Panel Labels (b, c, o) ──────────────────────────────────────────
    fig.text(0.052, 0.946, "b", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="bottom")
    fig.text(0.752, 0.946, "c", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="bottom")
    fig.text(0.068, 0.198, "o", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="bottom")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
