# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, to_rgba
from matplotlib.patches import Rectangle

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


def _build_colormaps():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_cust = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    recolored = bool(env_cmap or env_pal or env_cust)

    if env_cmap:
        hm_cmap = plt.get_cmap(env_cmap)
        pos_cmap = LinearSegmentedColormap.from_list(
            "pos_custom", [hm_cmap(0.55), hm_cmap(0.78), hm_cmap(0.95)]
        )
        neg_cmap = LinearSegmentedColormap.from_list(
            "neg_custom", [hm_cmap(0.05), hm_cmap(0.22), hm_cmap(0.45)]
        )
        disc = [matplotlib.colors.to_hex(hm_cmap(v)) for v in (0.12, 0.28, 0.45, 0.62, 0.78, 0.90)]
        return hm_cmap, pos_cmap, neg_cmap, disc, recolored

    if env_pal or env_cust:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = list(pal) + ["#2B6CB0", "#DD6B20", "#2F855A", "#805AD5"]
        c_neg = pal[0]
        c_pos = pal[1]
        c_mid = "#FAF8F9"
        hm_cmap = LinearSegmentedColormap.from_list(
            "pal_div",
            [c_neg, "#B8C4D8", c_mid, "#F0C8BA", c_pos],
            N=256,
        )
        # Stronger blend for NES bars to guarantee crisp visual shift
        pos_cmap = LinearSegmentedColormap.from_list(
            "pos_pal", [pal[2 % len(pal)], c_pos], N=256
        )
        neg_cmap = LinearSegmentedColormap.from_list(
            "neg_pal", [c_neg, pal[3 % len(pal)]], N=256
        )
        disc = [pal[i % len(pal)] for i in range(6)]
        return hm_cmap, pos_cmap, neg_cmap, disc, recolored

    # Exact reference palette (default 1:1 mode)
    hm_cmap = LinearSegmentedColormap.from_list(
        "ref_div",
        [
            (0.00, "#2C388A"),
            (0.18, "#6063A6"),
            (0.35, "#B3AED1"),
            (0.47, "#F1EEF4"),
            (0.50, "#FBF7F8"),
            (0.54, "#FBECE7"),
            (0.68, "#F2B6A4"),
            (0.84, "#DF6D58"),
            (1.00, "#C61D1F"),
        ],
        N=256,
    )
    pos_cmap = LinearSegmentedColormap.from_list(
        "ref_pos",
        [
            (0.00, "#F6E575"),
            (0.38, "#F6D118"),
            (0.72, "#F0A40C"),
            (1.00, "#E4730A"),
        ],
        N=256,
    )
    neg_cmap = LinearSegmentedColormap.from_list(
        "ref_neg",
        [
            (0.00, "#2E4694"),
            (0.30, "#4676B8"),
            (0.65, "#63B6D6"),
            (1.00, "#9BD4E3"),
        ],
        N=256,
    )
    return hm_cmap, pos_cmap, neg_cmap, None, False


def _generate_data():
    rng = np.random.default_rng(42)
    n_rows, n_cols = 50, 34

    row_labels = [
        "γ型高频响应",
        "α型高频响应",
        "界面形态重构",
        "辅助增益模块",
        "级联正向驱动",
        "枢纽节点调控",
        "瞬态脉冲响应",
        "顶层边界耦合",
        "结构张力演化",
        "凝聚稳态形成",
        "紫外扰动下调",
        "异构节点排斥",
        "局部热敏激增",
        "终端衰减退出",
        "低载阈值响应",
        "阶跃切换信号",
        "顶层表面特征",
        "二级协同调控",
        "稳压校验机制",
        "紫外扰动上调",
        "单元阵列分布",
        "边界梯度导向",
        "通道拓展机制",
        "载荷外输过程",
        "活性自由波动",
        "外源扰动消解",
        "反向抑制调节",
        "储能单元扩增",
        "缓冲介质循环",
        "早期周期响应",
        "级联负向抑制",
        "晚期周期响应",
        "快速耗能分解",
        "极性均衡调控",
        "核心动力级联",
        "载流核心转换",
        "异常构型应答",
        "周期演化特征",
        "边缘缓冲模块",
        "介质储能转换",
        "组分稳态平衡",
        "高效供能转换",
        "拓扑结构修复",
        "主控节奏调节",
        "同步解耦进程",
        "次级扩容目标",
        "初级扩容目标",
        "稳态驱动响应",
        "双重核验目标",
        "终段校验门控",
    ]

    col_labels = [
        "0109-016", "0109-004", "0102-007", "0102-003", "0109-009", "0101-007",
        "0101-011", "0102-005", "0105-006", "0101-005", "0105-004", "0109-001",
        "0102-004", "0105-001", "0101-008", "0105-008", "0101-001", "0109-004",
        "0105-007", "0109-001", "0102-005", "0103-004", "0105-008", "0105-004",
        "0101-007", "0105-001", "0101-005", "0102-007", "0105-006", "0101-008",
        "0109-009", "0105-002", "0106-002", "0106-001",
    ]

    # Exact NES profile (34 positive, 16 negative) matching reference visual extent
    nes = np.array([
        1.78, 1.66, 1.62, 1.56, 1.52, 1.48, 1.44, 1.41, 1.38, 1.35,
        1.32, 1.29, 1.25, 1.20, 1.16, 1.12, 1.10, 1.07, 1.05, 1.03,
        1.01, 0.99, 0.97, 0.94, 0.91, 0.86, 0.82, 0.79, 0.76, 0.74,
        0.72, 0.69, 0.65, 0.56,
        -0.96, -1.04, -1.18, -1.28, -1.34, -1.44, -1.52, -1.60,
        -1.70, -1.88, -1.94, -2.20, -2.24, -2.28, -2.32, -2.36,
    ])

    stars = (
        ["**"] * 15
        + [""] * 22
        + ["*", "*", "**", "*", "**", "**", "**", "**", "**", "**", "**", "**", "**"]
    )

    # Structured matrix reproducing the exact visual density & signature patterns
    mat = np.zeros((n_rows, n_cols), dtype=float)
    col_bias = np.zeros(n_cols)
    # Cohort A (left 16 cols): mild positive drift overall, stronger on leftmost cols
    col_bias[:16] = np.array([
        0.34, 0.25, 0.14, 0.18, 0.08, 0.05, 0.04, 0.10,
        0.16, 0.07, 0.02, 0.00, 0.06, -0.06, -0.10, -0.04,
    ])
    # Cohort B (right 18 cols): neutral-to-cool drift, strong cool on rightmost 2 cols
    col_bias[16:] = np.array([
        0.22, 0.06, 0.04, 0.02, -0.04, 0.11, -0.08, 0.03,
        0.06, -0.05, 0.05, -0.06, -0.08, -0.10, -0.14, -0.12, -0.34, -0.44,
    ])

    row_top = np.linspace(1.0, 0.2, 15)
    for r in range(n_rows):
        if r < 15:
            base = 0.20 * row_top[r] + col_bias * 1.15
        elif r < 34:
            base = 0.06 + col_bias * 0.72
        else:
            base = -0.08 + col_bias * 0.55
        noise = rng.normal(0.0, 0.24, size=n_cols)
        mat[r] = base + noise

    # Add correlated column blocks matching the reference heatmap's crisp visual clusters
    # Strong warm block in leftmost 2 cols (rows 11-14, 29-33, 41-44)
    mat[11:14, 0] = [1.45, 1.32, 0.88]
    mat[11:13, 1] = [1.05, 0.96]
    mat[0:3, 0] = [0.76, 0.62, 0.55]
    mat[2:5, 3] = [1.38, 0.86, 0.78]
    mat[11:13, 3] = [0.95, 0.85]
    mat[2:5, 8] = [0.88, 0.72, 0.65]
    mat[4:10, 8] = rng.uniform(0.45, 0.90, 6)
    mat[2, 12] = 2.08  # iconic deep crimson cell at col 0102-004, row 2
    mat[3:10, 12] = rng.uniform(0.05, 0.45, 7)
    mat[11:14, 14] = [0.92, 0.78, 0.52]
    mat[0:5, 16] = [1.18, 1.05, 0.92, 0.88, 0.72]
    mat[5:13, 16] = rng.uniform(0.32, 0.78, 8)
    mat[11:14, 21] = [0.95, 0.82, 0.55]
    mat[2:5, 21] = [0.68, 0.52, 0.44]
    mat[0:3, 26] = [0.85, 0.72, 0.50]
    mat[25, 26] = 1.02
    mat[44:47, 32] = [0.78, 1.05, 0.62]
    mat[41:44, 0] = [0.96, 0.88, 0.65]
    mat[41:43, 1] = [0.88, 0.66]
    mat[42:45, 16] = [0.85, 0.92, 0.54]
    mat[42:45, 28] = [0.62, 0.95, 0.70]
    mat[41:43, 20] = [0.78, 0.60]
    mat[38:41, 21] = [0.65, 0.82, 0.55]
    mat[33:36, 0] = [0.72, 0.88, 0.62]
    mat[29:33, 2] = [0.68, 0.55, 0.74, 0.60]
    mat[19:22, 0] = [0.58, 0.70, 0.48]
    mat[16:19, 17] = [0.52, 0.66, 0.42]
    mat[7:10, 26] = [0.62, 0.78, 0.45]
    mat[7:10, 12] = [0.72, 0.52, 0.30]
    mat[9, 12] = 0.88

    # Iconic cool vertical block on rightmost 2 columns (0106-002, 0106-001)
    mat[0:15, 32] = -np.array([
        2.02, 1.82, 1.88, 1.74, 1.62, 1.48, 1.38, 1.26,
        1.16, 1.08, 1.64, 1.92, 1.86, 1.32, 1.12,
    ])
    mat[0:15, 33] = -np.array([
        1.68, 1.56, 1.58, 1.46, 1.38, 1.24, 1.14, 1.04,
        0.96, 0.90, 1.44, 1.74, 1.64, 1.10, 0.94,
    ])
    mat[15:24, 32] = -rng.uniform(0.32, 0.75, 9)
    mat[15:24, 33] = -rng.uniform(0.28, 0.68, 9)
    mat[24:34, 32] = -rng.uniform(0.20, 0.62, 10)
    mat[24:34, 33] = -rng.uniform(0.22, 0.58, 10)
    mat[34:41, 32] = -rng.uniform(0.18, 0.55, 7)
    mat[34:41, 33] = -rng.uniform(0.15, 0.45, 7)

    # Bottom rows (41-49) cool pockets across columns 11-16 & 28-31 matching ref
    mat[41:50, 12] = -np.array([0.45, 0.62, 0.55, 0.78, 0.92, 0.86, 0.68, 0.54, 0.48])
    mat[41:50, 14] = -np.array([0.62, 0.88, 0.72, 1.08, 1.28, 1.12, 0.94, 0.76, 0.65])
    mat[41:50, 15] = -np.array([0.28, 0.35, 0.42, 0.50, 0.64, 0.58, 0.46, 0.38, 0.34])
    mat[45:50, 29] = -rng.uniform(0.28, 0.72, 5)
    mat[45:50, 30] = -rng.uniform(0.30, 0.66, 5)
    mat[43:48, 22] = -rng.uniform(0.22, 0.60, 5)
    mat[43:48, 25] = -rng.uniform(0.25, 0.58, 5)
    mat[39:42, 19] = -rng.uniform(0.45, 0.80, 3)
    mat[36:40, 24] = -rng.uniform(0.32, 0.65, 4)

    # Soften extreme outliers in middle-right to preserve reference airy pastel feel
    mat[15:39, 10:32] *= 0.82
    mat[0:15, 19:31] -= 0.16
    mat[41:50, 2:11] *= 0.78
    mat[46:50, 0:4] += 0.25

    # Warm peach accents along columns 1, 2, 17, 27, 32 bottom
    mat[47:50, 2] += 0.40
    mat[45:49, 27] += 0.32
    mat[47:50, 33] += 0.38

    mat = np.clip(mat, -2.15, 2.15)
    return row_labels, col_labels, nes, stars, mat


def _annotation_strips(recolored_disc, hm_cmap, recolored):
    n_cols = 34
    if not recolored:
        # Strip 0: cohort phase (16 orange-red, 18 gold-yellow)
        s0 = ["#DC4A1C"] * 16 + ["#F2B40F"] * 18
        # Strip 1: subtype code (mostly slate blue with magenta & lime accents)
        s1 = ["#4A749E"] * n_cols
        for idx in (9, 25):
            s1[idx] = "#C21863"
        for idx in (13, 14, 23, 24, 27):
            s1[idx] = "#8DC34E"
        s1[11] = "#72438A"
        s1[12] = "#5B7494"
        s1[28] = "#688A6B"
        # Strip 2: cluster class (dark green vs dark blue)
        s2 = ["#1D6E3D"] * n_cols
        for idx in (0, 1, 2, 16, 17, 18, 28, 29, 30, 31, 32, 33):
            s2[idx] = "#224E8D"
        # Strip 3: status level (amber gold)
        s3 = ["#F2AD14"] * n_cols
        # Strip 4: binary flag (black & white)
        b4 = [
            0, 1, 0, 1, 0, 0, 1, 1, 0, 1, 0, 1, 1, 1, 1, 1, 1,
            1, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 1, 1, 1,
        ]
        s4 = ["#0E0E0E" if v else "#FFFFFF" for v in b4]
        # Strip 5: secondary event flag
        s5 = ["#FFFFFF"] * n_cols
        for idx in (1, 3, 6, 7, 15, 17):
            s5[idx] = "#0F1B14"
        for idx in (8, 21, 22, 28, 29, 30, 31, 32):
            s5[idx] = "#2F5838" if idx in (21, 28, 30) else "#D7E2D8"
        # Strips 6, 7, 8: continuous muted metric indicators
        v6 = np.array([
            0.55, 0.42, 0.08, 0.02, 0.14, 0.62, 0.04, 0.25, 0.68, 0.10, 0.06, 0.35, 0.03,
            0.18, 0.05, 0.22, 0.72, 0.09, 0.14, 0.06, 0.42, 0.03, 0.11, 0.08, 0.16, 0.05,
            0.48, 0.07, 0.12, 0.04, 0.64, 0.15, 0.06, 0.09,
        ])
        v7 = np.array([
            0.18, 0.65, 0.12, 0.08, 0.14, 0.72, 0.10, 0.06, 0.18, 0.48, 0.08, 0.22, 0.12,
            0.66, 0.24, 0.10, 0.08, 0.58, 0.22, 0.09, 0.05, 0.34, 0.16, 0.08, 0.12, 0.44,
            0.20, 0.10, 0.08, 0.28, 0.15, 0.55, 0.74, 0.22,
        ])
        v8 = np.array([
            0.14, 0.22, 0.48, 0.32, 0.08, 0.16, 0.68, 0.10, 0.05, 0.28, 0.14, 0.09, 0.52,
            0.12, 0.18, 0.07, 0.24, 0.42, 0.06, 0.15, 0.11, 0.46, 0.09, 0.14, 0.08, 0.30,
            0.18, 0.06, 0.10, 0.54, 0.16, 0.24, 0.66, 0.12,
        ])
        c6 = LinearSegmentedColormap.from_list("s6", ["#F5F7F5", "#A2C2A8", "#2B6A3E"])
        c7 = LinearSegmentedColormap.from_list("s7", ["#F8F4F4", "#E6B3AD", "#B34B46"])
        c8 = LinearSegmentedColormap.from_list("s8", ["#F7F4F6", "#CFA5A8", "#6B4C52"])
        s6 = [matplotlib.colors.to_hex(c6(v)) for v in v6]
        s7 = [matplotlib.colors.to_hex(c7(v)) for v in v7]
        s8 = [matplotlib.colors.to_hex(c8(v)) for v in v8]
        return [s0, s1, s2, s3, s4, s5, s6, s7, s8]

    # Recolored mode: harmonize all 9 strips cleanly to the override palette/cmap
    d = recolored_disc
    s0 = [d[0]] * 16 + [d[1 % len(d)]] * 18
    s1 = [d[2 % len(d)]] * n_cols
    for idx in (9, 25):
        s1[idx] = d[0]
    for idx in (13, 14, 23, 24, 27):
        s1[idx] = d[3 % len(d)]
    s1[11] = d[4 % len(d)]
    s2 = [d[3 % len(d)]] * n_cols
    for idx in (0, 1, 2, 16, 17, 18, 28, 29, 30, 31, 32, 33):
        s2[idx] = d[2 % len(d)]
    s3 = [d[1 % len(d)]] * n_cols
    b4 = [
        0, 1, 0, 1, 0, 0, 1, 1, 0, 1, 0, 1, 1, 1, 1, 1, 1,
        1, 1, 0, 1, 1, 1, 0, 1, 0, 1, 0, 1, 1, 1, 1, 1, 1,
    ]
    s4 = [d[4 % len(d)] if v else "#FFFFFF" for v in b4]
    s5 = ["#FFFFFF"] * n_cols
    for idx in (1, 3, 6, 7, 15, 17, 21, 28, 30):
        s5[idx] = d[0]
    rng = np.random.default_rng(17)
    s6 = [matplotlib.colors.to_hex(hm_cmap(v)) for v in rng.uniform(0.15, 0.85, n_cols)]
    s7 = [matplotlib.colors.to_hex(hm_cmap(v)) for v in rng.uniform(0.20, 0.92, n_cols)]
    s8 = [matplotlib.colors.to_hex(hm_cmap(v)) for v in rng.uniform(0.10, 0.78, n_cols)]
    return [s0, s1, s2, s3, s4, s5, s6, s7, s8]


def _draw_strip(ax, colors):
    n = len(colors)
    for j, c in enumerate(colors):
        ax.add_patch(Rectangle((j, 0), 1.0, 1.0, facecolor=c, edgecolor="none"))
    ax.set_xlim(0, n)
    ax.set_ylim(0, 1)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.65)
        sp.set_edgecolor("#1A1A1A")


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    hm_cmap, pos_cmap, neg_cmap, disc, recolored = _build_colormaps()
    row_labels, col_labels, nes, stars, mat = _generate_data()
    strips = _annotation_strips(disc, hm_cmap, recolored)
    n_rows, n_cols = mat.shape

    # Match reference image aspect ratio: 1712 / 1833 = 0.9340
    fig_w, fig_h = 7.472, 8.0
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    ax_lock = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_lock.set_xlim(0, 1)
    ax_lock.set_ylim(0, 1)
    ax_lock.axis("off")
    ax_lock.text(0.002, 0.002, ".", color="#FFFFFF", alpha=0.01, fontsize=1)
    ax_lock.text(0.998, 0.998, ".", color="#FFFFFF", alpha=0.01, fontsize=1)

    # Coordinates derived directly from reference layout
    hm_x, hm_w = 0.435, 0.518
    hm_y, hm_h = 0.111, 0.720
    nes_x, nes_w = 0.334, 0.091

    # Panel label 'c'
    fig.text(0.044, 0.962, "c", fontsize=19, fontweight="bold", ha="left", va="top", color="#000000")

    # 9 annotation bars above heatmap
    strip_px_pairs = [
        (82, 98),
        (108, 124),
        (133, 149),
        (159, 175),
        (184, 201),
        (210, 226),
        (235, 252),
        (261, 278),
        (287, 303),
    ]
    ref_h = 1833.0
    for (y_top, y_bot), colors in zip(strip_px_pairs, strips):
        ay = 1.0 - y_bot / ref_h
        ah = (y_bot - y_top) / ref_h
        ax_s = fig.add_axes([hm_x, ay, hm_w, ah])
        _draw_strip(ax_s, colors)

    # NES barplot
    ax_nes = fig.add_axes([nes_x, hm_y, nes_w, hm_h])
    ax_nes.set_facecolor("#FFFFFF")
    y_pos = np.arange(n_rows)

    # Dashed reference gridlines behind bars
    for gx in (-2.0, -1.5, -1.0, -0.5, 0.5, 1.0, 1.5, 2.0):
        ax_nes.axvline(gx, color="#A6A6A6", linestyle=(0, (3.2, 3.2)), linewidth=0.55, zorder=0)
    ax_nes.axvline(0.0, color="#1A1A1A", linewidth=0.65, zorder=1)

    max_pos = nes[nes > 0].max()
    min_pos = nes[nes > 0].min()
    max_neg = nes[nes < 0].max()  # closest to 0
    min_neg = nes[nes < 0].min()  # most negative

    bar_h = 0.78
    for i, (val, st) in enumerate(zip(nes, stars)):
        if val >= 0:
            t = (val - min_pos) / max(max_pos - min_pos, 1e-6)
            c = pos_cmap(t)
        else:
            t = (val - min_neg) / max(max_neg - min_neg, 1e-6)
            c = neg_cmap(t)
        ax_nes.barh(
            i, val, height=bar_h, left=0.0,
            color=c, edgecolor="#141414", linewidth=0.55, zorder=2
        )
        if st:
            tx = val * 0.52
            ax_nes.text(
                tx, i + 0.06, st,
                ha="center", va="center",
                fontsize=6.6, fontweight="bold",
                color="#0E0E0E", zorder=3,
            )

    ax_nes.set_xlim(-2.5, 2.5)
    ax_nes.set_ylim(n_rows - 0.5, -0.5)
    ax_nes.set_yticks(y_pos)
    ax_nes.set_yticklabels(row_labels, fontsize=6.7, color="#111111")
    ax_nes.tick_params(axis="y", length=0, pad=8)
    ax_nes.set_xticks([-2.5, 0, 2.5])
    ax_nes.set_xticklabels(["-2.5", "0", "2.5"], fontsize=7.2, color="#111111")
    ax_nes.tick_params(axis="x", length=2.4, width=0.65, pad=3, direction="out", top=False)
    ax_nes.set_title("富集指数", fontsize=8.6, pad=7, color="#111111")
    ax_nes.set_xlabel("运行阶段\n对比基准", fontsize=7.8, labelpad=3, color="#111111", linespacing=1.18)

    for sp in ax_nes.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.65)
        sp.set_edgecolor("#1A1A1A")

    # Main Heatmap
    ax_hm = fig.add_axes([hm_x, hm_y, hm_w, hm_h])
    ax_hm.imshow(
        mat,
        aspect="auto",
        cmap=hm_cmap,
        vmin=-2.15,
        vmax=2.15,
        interpolation="nearest",
        origin="upper",
    )

    # Crisp white cell gridlines
    ax_hm.set_xticks(np.arange(-0.5, n_cols, 1.0), minor=True)
    ax_hm.set_yticks(np.arange(-0.5, n_rows, 1.0), minor=True)
    ax_hm.grid(which="minor", color="#FFFFFF", linestyle="-", linewidth=0.72)
    ax_hm.tick_params(which="minor", bottom=False, left=False, top=False, right=False)

    ax_hm.set_xticks(np.arange(n_cols))
    ax_hm.set_xticklabels(col_labels, rotation=90, ha="center", va="top", fontsize=6.7, color="#111111")
    ax_hm.tick_params(axis="x", length=0, pad=4, top=False)
    ax_hm.set_yticks([])

    for sp in ax_hm.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.65)
        sp.set_edgecolor("#1A1A1A")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
