"""
1:1 replication of composite data figure d00274 (Sci Immunol).
Panels:
  D: High-density row Z-score heatmap (2 groups x 3 replicates, 42 indicators)
  E: Pathway impact vs -Log10 P bubble chart with highlighted nodes & soft bottom gradient
  F: Narrow fold-change heatmap (2 groups, 20 sub-modules) with vertical colorbar
  I: Cyclic system workflow diagram (core loop + upstream & branch reactions)

All text translated to concise Chinese and desensitized to generic systems/signal terms.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_theme():
    """Return palette list, D cmap, F cmap, bubble colors, header colors, box colors, bg fade color."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_active = bool(pal_env or custom_env or cmap_env)

    # Original reference palette
    orig_header_a = "#7AB52E"
    orig_header_b = "#F0911D"
    orig_cmap_d = LinearSegmentedColormap.from_list(
        "orig_d", ["#3B55A4", "#5F72B5", "#8689C0", "#ECECF0", "#FFFFFF", "#FCE2AF", "#F9CF82", "#F5A824"], N=256
    )
    orig_cmap_f = LinearSegmentedColormap.from_list(
        "orig_f", ["#F0EEEB", "#F2ECE4", "#F7E0B8", "#F9CF82", "#F5B23E", "#F0960E"], N=256
    )
    orig_bubbles = [
        "#6B4E9B",  # top purple
        "#F08E18",  # high orange
        "#7D6BA8",  # mid-left purple
        "#9A7AB8",  # center purple
        "#AC9DC6",  # lower-left lavender
        "#B2A0C9",  # far-right large lavender
    ]
    orig_gray_bubble = "#B3B1B3"
    orig_fade_bottom = "#ECE6E3"
    orig_box_x = "#A9BEE3"
    orig_box_y = "#9DCBB4"

    if not recolor_active:
        return (
            orig_header_a,
            orig_header_b,
            orig_cmap_d,
            orig_cmap_f,
            orig_bubbles,
            orig_gray_bubble,
            orig_fade_bottom,
            orig_box_x,
            orig_box_y,
            False,
        )

    pal = get_palette("auto") if (pal_env or custom_env) else ["#4DBBD5", "#E64B35", "#00A087", "#3C5488", "#F39B7F", "#8491B4"]
    while len(pal) < 6:
        pal = list(pal) + list(pal)

    cmap_d = plt.get_cmap(cmap_env) if cmap_env else orig_cmap_d
    cmap_f = plt.get_cmap(cmap_env) if cmap_env else orig_cmap_f
    bubbles = [pal[i % len(pal)] for i in range(6)]
    header_a = pal[0]
    header_b = pal[1]
    fade_c = to_rgba(pal[3], 0.14)
    box_x = to_rgba(pal[0], 0.55)
    box_y = to_rgba(pal[2], 0.55)
    return (
        header_a,
        header_b,
        cmap_d,
        cmap_f,
        bubbles,
        "#9A9DA2",
        fade_c,
        box_x,
        box_y,
        True,
    )


def _generate_heatmap_d_data(rng: np.random.Generator):
    """42 rows x 6 cols matching the visual polarity & sparse missing cells of Panel D."""
    labels = [
        "输入通量", "氧化比值", "基底载荷", "极化强度", "耦合权重", "相位偏移",
        "频带增益", "幅值熵", "抑制系数", "主频分量", "响应延时", "脉冲密度",
        "残差均值", "衰减速率", "稳态偏置", "峰均比", "边界通量", "梯度模长",
        "采样方差", "缓冲余量", "阻尼比", "谐振频率", "能量密度", "漂移速率",
        "协同因子", "转移概率", "耦合深度", "包络宽度", "门限裕度", "滤波阶数",
        "积分增益", "相干度", "偏斜度", "峰度指标", "动态范围", "信噪比",
        "功率因数", "反馈强度", "通道增益", "收敛速率", "总谐波比", "输出熵值",
    ]
    n_rows = len(labels)
    data = np.zeros((n_rows, 6), dtype=float)

    # Most rows: group A (cols 0..2) low (blue), group B (cols 3..5) high (orange)
    for i in range(n_rows):
        if i == 0:
            # Top row mixed warm/pale
            data[i] = [0.2, 0.85, 0.9, 1.05, 0.5, 0.65]
        elif i == 1:
            # Second row: pale left, deep blue right
            data[i] = [0.55, 0.85, 0.35, -0.75, -1.25, -1.05]
        elif i == 8:
            # Flipped row (like GABA: warm left, cool right)
            data[i] = [0.6, 1.2, 0.8, -0.5, -0.95, -0.7]
        elif i == 9:
            # Nearly neutral/mixed row
            data[i] = [-0.25, -0.55, 0.15, 0.65, 0.95, 0.45]
        elif i in (10, 11, 12, 13):
            # Subtle warm-cool alternating near top middle
            a_vals = rng.uniform(-0.6, 0.7, 3)
            b_vals = rng.uniform(0.3, 1.3, 3)
            data[i, :3] = a_vals
            data[i, 3:] = b_vals
        else:
            # Strong blue on left, strong orange on right with natural replicate variation
            base_a = rng.uniform(-1.35, -0.55)
            base_b = rng.uniform(0.45, 1.25)
            data[i, :3] = np.clip(base_a + rng.normal(0, 0.28, 3), -1.5, 0.2)
            data[i, 3:] = np.clip(base_b + rng.normal(0, 0.32, 3), -0.1, 1.5)

    # Sparse variations & a few pale/near-zero and missing gray cells to mimic reference
    white_spots = [(12, 0), (14, 0), (27, 5), (32, 5), (36, 1)]
    for r, c in white_spots:
        data[r, c] = 0.0

    # Some slightly contrasting orange/blue flickers inside main blocks
    flickers = [
        (2, 0, -1.1), (2, 1, -0.9), (2, 2, -1.0), (2, 3, 0.9), (2, 4, 0.3), (2, 5, 0.85),
        (3, 0, -0.95), (3, 1, -1.15), (3, 2, -0.65), (3, 3, 0.95), (3, 4, 0.35), (3, 5, 0.75),
        (10, 2, 1.05), (10, 3, -0.95), (11, 2, 0.95), (11, 3, -0.8),
        (13, 1, 0.65), (13, 2, 1.0), (13, 3, -0.9),
        (19, 3, 0.95), (19, 5, -0.45), (20, 4, -0.65), (22, 4, 1.0), (22, 5, -0.85),
        (29, 0, -1.35), (29, 1, -0.25), (30, 3, 0.9), (30, 4, -0.55),
        (34, 2, -1.05), (35, 2, -0.8), (38, 1, -1.4),
    ]
    for r, c, v in flickers:
        data[r, c] = v

    # Missing values (gray cells, like reference)
    na_mask = np.zeros_like(data, dtype=bool)
    na_coords = [(1, 3), (12, 4), (19, 4), (21, 5), (24, 3), (29, 4), (31, 0), (33, 5), (38, 3)]
    for r, c in na_coords:
        na_mask[r, c] = True

    data_masked = np.ma.array(data, mask=na_mask)
    return data_masked, labels


def _draw_panel_d(fig, header_a, header_b, cmap_d, recolor_active):
    rng = np.random.default_rng(202604)
    data_d, labels_d = _generate_heatmap_d_data(rng)

    cmap_use = cmap_d.copy()
    cmap_use.set_bad(color="#BFBEBE" if not recolor_active else "#D0D0D5")

    # Panel label D
    fig.text(0.036, 0.935, "D", fontsize=12.5, fontweight="bold", color="#1A1A1A", va="bottom", ha="left")

    # Top group header bars
    ax_hdr = fig.add_axes([0.074, 0.892, 0.088, 0.017])
    ax_hdr.set_xlim(0, 6)
    ax_hdr.set_ylim(0, 1)
    ax_hdr.add_patch(plt.Rectangle((0, 0), 3, 1, facecolor=header_a, edgecolor="#444444", linewidth=0.5))
    ax_hdr.add_patch(plt.Rectangle((3, 0), 3, 1, facecolor=header_b, edgecolor="#444444", linewidth=0.5))
    ax_hdr.text(1.5, 0.48, "组A", ha="center", va="center", fontsize=7.6, color="#1A1A1A", fontweight="normal")
    ax_hdr.text(4.5, 0.48, "组B", ha="center", va="center", fontsize=7.6, color="#1A1A1A", fontweight="normal")
    ax_hdr.axis("off")

    # Main heatmap
    ax_d = fig.add_axes([0.074, 0.352, 0.088, 0.538])
    im_d = ax_d.imshow(data_d, aspect="auto", cmap=cmap_use, vmin=-1.5, vmax=1.5, interpolation="nearest")

    # Thin outer border & subtle cell separators
    for spine in ax_d.spines.values():
        spine.set_visible(True)
        spine.set_color("#555555")
        spine.set_linewidth(0.55)
    ax_d.set_xticks([])
    ax_d.set_yticks(np.arange(len(labels_d)))
    ax_d.set_yticklabels(labels_d, fontsize=6.2, color="#222222")
    ax_d.yaxis.tick_right()
    ax_d.tick_params(axis="y", length=0, pad=2.5)

    # Subtle vertical separator between group A and B
    ax_d.axvline(2.5, color="#555555", linewidth=0.5, alpha=0.65)

    # Horizontal colorbar below heatmap
    ax_cb = fig.add_axes([0.074, 0.316, 0.088, 0.015])
    cb = fig.colorbar(im_d, cax=ax_cb, orientation="horizontal")
    cb.outline.set_linewidth(0.45)
    cb.outline.set_edgecolor("#777777")
    cb.set_ticks([-1.5, -0.5, 0.5, 1.5])
    cb.ax.set_xticklabels(["-1.5", "-0.5", "0.5", "1.5"], fontsize=6.2, color="#222222")
    cb.ax.tick_params(axis="x", length=1.8, width=0.5, pad=1.5, color="#555555")
    ax_cb.set_xlabel("行 Z 分数", fontsize=6.5, color="#222222", labelpad=2.0)


def _draw_panel_e(fig, bubbles, gray_bubble, fade_bottom):
    fig.text(0.316, 0.935, "E", fontsize=12.5, fontweight="bold", color="#1A1A1A", va="bottom", ha="left")

    ax_e = fig.add_axes([0.354, 0.428, 0.422, 0.462])

    # Subtle vertical fade gradient near bottom (y < 4.5)
    grad_y = np.linspace(0, 1, 200).reshape(-1, 1)
    # Alpha peaks at bottom (row 0 -> bottom with origin='lower')
    alpha_curve = np.clip(1.0 - grad_y / 0.36, 0.0, 1.0) ** 1.35
    rgba_top = np.array(to_rgba("#FFFFFF"))
    rgba_bot = np.array(to_rgba(fade_bottom))
    grad_img = rgba_top[None, None, :] * (1.0 - alpha_curve[:, :, None]) + rgba_bot[None, None, :] * alpha_curve[:, :, None]
    ax_e.imshow(
        grad_img,
        extent=(-0.05, 1.05, 0.4, 13.4),
        origin="lower",
        aspect="auto",
        zorder=0,
    )

    # Small gray background bubbles
    gray_pts = [
        (0.00, 5.55, 10), (0.00, 5.10, 9), (0.00, 4.10, 10), (0.00, 3.60, 9),
        (0.00, 2.72, 11), (0.00, 2.40, 8), (0.00, 2.02, 9), (0.00, 1.78, 8),
        (0.00, 1.45, 12), (0.00, 0.95, 11), (0.015, 1.05, 10), (0.028, 0.85, 12),
        (0.025, 1.62, 11), (0.036, 2.55, 10), (0.068, 1.22, 19), (0.100, 1.28, 20),
        (0.183, 1.40, 28), (0.260, 1.62, 34), (0.022, 1.22, 9), (0.012, 1.42, 8),
    ]
    gx = [p[0] for p in gray_pts]
    gy = [p[1] for p in gray_pts]
    gs = [p[2] for p in gray_pts]
    ax_e.scatter(gx, gy, s=gs, c=gray_bubble, alpha=0.88, edgecolors="none", zorder=2)

    # 6 highlighted bubbles with short vertical stems & labels directly above
    highlights = [
        (0.233, 12.42, 32, bubbles[0], "协同调控通路", 0.30, 0.0, "center"),
        (0.456, 9.20, 42, bubbles[1], "主干耦合网络通路", 0.30, 0.0, "center"),
        (0.152, 6.72, 20, bubbles[2], "核心循环", 0.28, 0.0, "center"),
        (0.300, 5.42, 46, bubbles[3], "多维状态转换通路", 0.33, -0.02, "center"),
        (0.062, 3.42, 18, bubbles[4], "稳态缓冲通路", 0.32, 0.05, "center"),
        (1.000, 2.95, 115, bubbles[5], "双稳态交互通路", 0.56, -0.15, "center"),
    ]
    for x, y, sz, col, label, dy, dx, ha in highlights:
        ax_e.scatter([x], [y], s=[sz], c=[col], edgecolors="none", zorder=4)
        # Tiny vertical tick stem rising from bubble
        ax_e.plot([x, x], [y + 0.08, y + dy - 0.05], color="#333333", linewidth=0.55, zorder=3)
        ax_e.text(
            x + dx,
            y + dy,
            label,
            fontsize=7.3,
            color="#1A1A1A",
            ha=ha,
            va="bottom",
            zorder=5,
        )

    ax_e.set_xlim(-0.05, 1.05)
    ax_e.set_ylim(0.4, 13.4)
    ax_e.set_xticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax_e.set_xticklabels(["0.00", "0.25", "0.50", "0.75", "1.00"], fontsize=7.6, color="#222222")
    ax_e.set_yticks([2.5, 5.0, 7.5, 10.0, 12.5])
    ax_e.set_yticklabels(["2.5", "5.0", "7.5", "10.0", "12.5"], fontsize=7.6, color="#222222")

    ax_e.set_xlabel("通路影响因子", fontsize=8.8, color="#1A1A1A", labelpad=5.0)
    ax_e.set_ylabel(r"$-\mathrm{Log}_{10}\ P$ 值", fontsize=8.8, color="#1A1A1A", labelpad=4.0)

    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_color("#333333")
    ax_e.spines["bottom"].set_color("#333333")
    ax_e.spines["left"].set_linewidth(0.75)
    ax_e.spines["bottom"].set_linewidth(0.75)
    ax_e.tick_params(axis="both", length=3.0, width=0.7, color="#333333", pad=2.5)


def _draw_panel_f(fig, cmap_f):
    fig.text(0.798, 0.935, "F", fontsize=12.5, fontweight="bold", color="#1A1A1A", va="bottom", ha="left")

    row_labels = [
        "单元α", "单元β", "单元γ", "支路A", "支路B",
        "节点C", "增益G", "缓冲H", "反馈K", "耦合L",
        "滤波M", "驱动N", "门限P", "相移Q", "阻尼R",
        "采样S", "积分T", "补偿U", "限幅V", "基准W",
    ]
    data_f = np.full((20, 2), 1.0, dtype=float)
    col_b_vals = [
        44.5, 18.8, 3.6, 2.2, 1.8,
        1.5, 1.3, 1.2, 1.1, 1.0,
        1.2, 1.1, 1.0, 1.0, 1.0,
        1.3, 1.1, 1.0, 1.0, 1.0,
    ]
    data_f[:, 1] = col_b_vals

    ax_f = fig.add_axes([0.818, 0.502, 0.044, 0.390])
    im_f = ax_f.imshow(data_f, aspect="auto", cmap=cmap_f, vmin=1.0, vmax=45.0, interpolation="nearest")

    # Crisp white thin cell grid
    for r in range(21):
        ax_f.axhline(r - 0.5, color="#FFFFFF", linewidth=0.55)
    ax_f.axvline(0.5, color="#FFFFFF", linewidth=0.8)

    for spine in ax_f.spines.values():
        spine.set_visible(False)

    ax_f.set_xticks([0, 1])
    ax_f.set_xticklabels(["组A", "组B"], fontsize=7.3, color="#1A1A1A")
    ax_f.xaxis.tick_top()
    ax_f.set_yticks(np.arange(20))
    ax_f.set_yticklabels(row_labels, fontsize=6.6, color="#222222")
    ax_f.yaxis.tick_right()
    ax_f.tick_params(axis="both", length=0, pad=2.5)

    # Vertical colorbar on right of F
    ax_cbf = fig.add_axes([0.916, 0.695, 0.015, 0.195])
    cbf = fig.colorbar(im_f, cax=ax_cbf, orientation="vertical")
    cbf.outline.set_visible(False)
    cbf.set_ticks([10, 20, 30, 40])
    cbf.ax.set_yticklabels(["10", "20", "30", "40"], fontsize=6.8, color="#222222")
    cbf.ax.tick_params(axis="y", length=1.8, width=0.55, pad=2.0, color="#444444")
    fig.text(0.930, 0.678, "变化\n倍数", ha="center", va="top", fontsize=7.2, color="#1A1A1A", linespacing=1.15)


def _draw_node_box(ax, x, y, text, w=10.6, h=3.2, facecolor="#FFFFFF", edgecolor="#6E7378", fontsize=6.6):
    box = FancyBboxPatch(
        (x - w / 2, y - h / 2),
        w,
        h,
        boxstyle="round,pad=0.25,rounding_size=0.75",
        facecolor=facecolor,
        edgecolor=edgecolor,
        linewidth=0.68,
        zorder=4,
    )
    ax.add_patch(box)
    ax.text(x, y, text, ha="center", va="center", fontsize=fontsize, color="#1A1A1A", zorder=5)


def _draw_panel_i(fig, box_x_color, box_y_color):
    fig.text(0.392, 0.340, "I", fontsize=12.5, fontweight="bold", color="#1A1A1A", va="bottom", ha="left")

    # Equal aspect ratio matching physical axes size (0.72*10.53 x 0.338*10.0)
    # 7.5816 / 3.38 = 2.243 -> xlim (0, 100), ylim (0, 44.6)
    ax_i = fig.add_axes([0.230, 0.016, 0.720, 0.338])
    ax_i.set_xlim(0, 100)
    ax_i.set_ylim(0, 44.6)
    ax_i.set_aspect("equal")
    ax_i.axis("off")

    cx, cy, R = 44.5, 14.5, 11.4

    # Circular core track
    theta = np.linspace(0, 2 * np.pi, 360)
    ax_i.plot(cx + R * np.cos(theta), cy + R * np.sin(theta), color="#3A3A3A", linewidth=0.75, zorder=2)

    # Clockwise directional arrowheads centered between adjacent nodes
    arrow_angles_deg = [61, 8, -38, -80, -120, -160, 159, 114]
    for ang in arrow_angles_deg:
        rad = np.deg2rad(ang)
        rad_next = np.deg2rad(ang - 4.5)  # clockwise
        p0 = (cx + R * np.cos(rad), cy + R * np.sin(rad))
        p1 = (cx + R * np.cos(rad_next), cy + R * np.sin(rad_next))
        ax_i.add_patch(
            FancyArrowPatch(
                p0, p1,
                arrowstyle="-|>,head_length=3.8,head_width=2.1",
                color="#2E2E2E",
                linewidth=0.7,
                mutation_scale=1.0,
                zorder=3,
            )
        )

    # Center ring label
    ax_i.text(cx, cy, "核心循环", ha="center", va="center", fontsize=9.8, color="#1A1A1A", fontweight="normal")

    # 8 well-spaced cycle nodes around the ring
    cycle_nodes = [
        (90, "枢纽节点", 10.0),
        (32, "回流节点", 10.0),
        (-16, "状态 M", 8.4),
        (-60, "状态 F", 8.4),
        (-100, "状态 S", 8.4),
        (-140, "状态 K", 8.4),
        (180, "中间体 A", 9.8),
        (138, "状态 I", 8.4),
    ]
    for ang, lbl, nw in cycle_nodes:
        rad = np.deg2rad(ang)
        _draw_node_box(ax_i, cx + R * np.cos(rad), cy + R * np.sin(rad), lbl, w=nw, h=2.85, fontsize=6.4)

    # Upper vertical entry chain
    x_top = cx + 9.2
    _draw_node_box(ax_i, x_top, 41.2, "源端输入", w=9.8, h=2.85, fontsize=6.4)
    _draw_node_box(ax_i, x_top, 36.0, "初级转换", w=9.8, h=2.85, fontsize=6.4)
    _draw_node_box(ax_i, x_top, 30.8, "耦合前体", w=9.8, h=2.85, fontsize=6.4)

    arrow_kw = dict(arrowstyle="-|>,head_length=3.6,head_width=2.0", color="#2E2E2E", linewidth=0.75, zorder=3)
    ax_i.add_patch(FancyArrowPatch((x_top, 39.5), (x_top, 37.7), **arrow_kw))
    ax_i.add_patch(FancyArrowPatch((x_top, 34.3), (x_top, 32.5), **arrow_kw))
    # Smooth curve from bottom of 耦合前体 down-left into top-right cycle arc (62 deg)
    p_arc_in = (cx + R * np.cos(np.deg2rad(62)), cy + R * np.sin(np.deg2rad(62)))
    ax_i.add_patch(
        FancyArrowPatch(
            (x_top, 29.1),
            p_arc_in,
            connectionstyle="arc3,rad=-0.32",
            **arrow_kw,
        )
    )

    # Upper-left exit branch curving cleanly outward from 116 deg arc to 支链合成
    p_arc_out = (cx + R * np.cos(np.deg2rad(116)), cy + R * np.sin(np.deg2rad(116)))
    ax_i.add_patch(
        FancyArrowPatch(
            p_arc_out,
            (cx - 11.4, cy + R + 5.8),
            connectionstyle="arc3,rad=-0.25",
            **arrow_kw,
        )
    )
    ax_i.text(cx - 11.6, cy + R + 7.2, "支链合成", ha="center", va="center", fontsize=6.5, color="#1A1A1A")

    # Left side input chain
    _draw_node_box(ax_i, 6.2, cy, "支路输入", w=9.4, h=2.85, fontsize=6.4)
    _draw_node_box(ax_i, 19.2, cy, "缓冲池", w=8.6, h=2.85, fontsize=6.4)
    _draw_node_box(ax_i, 19.2, cy - 7.8, "稳态旁路", w=9.4, h=2.85, fontsize=6.4)
    ax_i.add_patch(FancyArrowPatch((11.2, cy), (14.6, cy), **arrow_kw))
    ax_i.add_patch(FancyArrowPatch((23.8, cy), (cx - R - 5.2, cy), **arrow_kw))
    ax_i.add_patch(FancyArrowPatch((19.2, cy - 1.7), (19.2, cy - 6.1), **arrow_kw))

    # Right branch: 回流节点 -> 关键态 X (blue) -> 目标态 Y (green)
    yr = cy + R * np.sin(np.deg2rad(32))
    xr_node = cx + R * np.cos(np.deg2rad(32))
    x_box_x = 71.5
    x_box_y = 88.0

    _draw_node_box(ax_i, x_box_x, yr, "关键态 X", w=10.2, h=2.95, facecolor=box_x_color, edgecolor="#5F6B7A", fontsize=6.4)
    _draw_node_box(ax_i, x_box_y, yr, "目标态 Y", w=10.2, h=2.95, facecolor=box_y_color, edgecolor="#5F736B", fontsize=6.4)

    # Main horizontal arrows
    ax_i.add_patch(FancyArrowPatch((xr_node + 5.3, yr), (x_box_x - 5.4, yr), **arrow_kw))
    ax_i.add_patch(FancyArrowPatch((x_box_x + 5.4, yr), (x_box_y - 5.4, yr), **arrow_kw))

    # Curved cofactor arrow 1 above (回流节点 -> 关键态 X)
    c1 = 0.5 * ((xr_node + 5.3) + (x_box_x - 5.4))
    ax_i.add_patch(
        FancyArrowPatch(
            (c1 + 1.9, yr + 3.6),
            (c1 - 1.9, yr + 3.6),
            connectionstyle="arc3,rad=0.95",
            arrowstyle="-|>,head_length=3.0,head_width=1.7",
            color="#2E2E2E",
            linewidth=0.68,
            zorder=3,
        )
    )
    ax_i.text(c1 - 2.6, yr + 4.4, "因子α", ha="center", va="bottom", fontsize=5.8, color="#1A1A1A")
    ax_i.text(c1 + 2.8, yr + 4.4, "缓冲池", ha="center", va="bottom", fontsize=5.8, color="#1A1A1A")
    ax_i.text(c1, yr - 2.1, "转化器 T1", ha="center", va="top", fontsize=5.8, color="#1A1A1A")

    # Curved cofactor arrow 2 above (关键态 X -> 目标态 Y)
    c2 = 0.5 * ((x_box_x + 5.4) + (x_box_y - 5.4))
    ax_i.add_patch(
        FancyArrowPatch(
            (c2 + 1.9, yr + 3.6),
            (c2 - 1.9, yr + 3.6),
            connectionstyle="arc3,rad=0.95",
            arrowstyle="-|>,head_length=3.0,head_width=1.7",
            color="#2E2E2E",
            linewidth=0.68,
            zorder=3,
        )
    )
    ax_i.text(c2 - 2.8, yr + 4.4, "副产物\n缓冲池", ha="center", va="bottom", fontsize=5.7, color="#1A1A1A", linespacing=1.15)
    ax_i.text(c2 + 2.9, yr + 4.4, "能流\n支路输入", ha="center", va="bottom", fontsize=5.7, color="#1A1A1A", linespacing=1.15)
    ax_i.text(c2, yr - 2.1, "合成器 S2", ha="center", va="top", fontsize=5.8, color="#1A1A1A", linespacing=1.15)


def build_figure():
    (
        header_a,
        header_b,
        cmap_d,
        cmap_f,
        bubbles,
        gray_bubble,
        fade_bottom,
        box_x_color,
        box_y_color,
        recolor_active,
    ) = _resolve_theme()

    # Exact reference aspect ratio: 673 / 639 = 1.0532
    fig = plt.figure(figsize=(10.53, 10.0), facecolor="#FFFFFF")

    _draw_panel_d(fig, header_a, header_b, cmap_d, recolor_active)
    _draw_panel_e(fig, bubbles, gray_bubble, fade_bottom)
    _draw_panel_f(fig, cmap_f)
    _draw_panel_i(fig, box_x_color, box_y_color)

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
