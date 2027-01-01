import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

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
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or cust_env)

    if recolor:
        pal = get_palette("auto")
        if len(pal) < 7:
            pal = (list(pal) * 7)[:7]
        colors = {
            "a_green_fill": pal[2],
            "a_green_edge": pal[2],
            "a_blue_fill": pal[1],
            "a_blue_edge": pal[1],
            "a_amber_fill": pal[3],
            "a_amber_edge": pal[3],
            "a_dash": pal[0],
            "vol_up": pal[0],
            "vol_down": pal[1],
            "pca_cats": [pal[i % len(pal)] for i in range(7)],
            "a_fill_alpha": 0.65,
        }
    else:
        colors = {
            "a_green_fill": "#86C8A0",
            "a_green_edge": "#1A9641",
            "a_blue_fill": "#B8CFE6",
            "a_blue_edge": "#2379B5",
            "a_amber_fill": "#F3CB82",
            "a_amber_edge": "#E09A1F",
            "a_dash": "#E31A1C",
            "vol_up": "#F06E6E",
            "vol_down": "#6F6AF0",
            "pca_cats": [
                "#7B1FA2",  # 通道抑制类
                "#2962FF",  # 强扰动类
                "#00BCD4",  # M2 调节类
                "#69E89C",  # S1 激动类
                "#C8C868",  # E/P 拮抗类
                "#FF7043",  # M1 抑制类
                "#FF1744",  # P2 抑制类
            ],
            "a_fill_alpha": 0.85,
        }

    if cmap_env:
        cmap_c = plt.get_cmap(cmap_env)
    else:
        cmap_c = plt.get_cmap("RdBu")

    return colors, cmap_c


def _build_panel_a(fig, colors):
    ax = fig.add_axes([0.058, 0.656, 0.295, 0.266])

    # Synthetic mixture yielding the exact right-skewed density peaking at ~15.9
    # with a small secondary bump around 15% and a tail toward 28%
    x = np.linspace(0.0, 30.2, 600)
    y = (
        16.0 * np.exp(-0.5 * (x / 2.22) ** 2.2)
        + 1.02 * np.exp(-0.5 * ((x - 15.4) / 4.2) ** 2)
        + 0.34 * np.exp(-0.5 * ((x - 22.8) / 2.8) ** 2)
    )
    # Taper only the right tail (x > 25) smoothly to zero near x=30
    right_taper = np.clip((30.0 - x) / 4.5, 0.0, 1.0)
    y = y * (right_taper ** 0.7)
    y = np.maximum(y, 0.0)
    y[x > 29.8] = 0.0

    # Vertical threshold at x = 1.8 and orange tail threshold at x = 23.0
    m1 = x <= 1.82
    m2 = (x >= 1.80) & (x <= 23.02)
    m3 = x >= 23.00

    ax.fill_between(
        x[m1], 0, y[m1], color=colors["a_green_fill"], alpha=colors["a_fill_alpha"], lw=0
    )
    ax.fill_between(
        x[m2], 0, y[m2], color=colors["a_blue_fill"], alpha=colors["a_fill_alpha"], lw=0
    )
    ax.fill_between(
        x[m3], 0, y[m3], color=colors["a_amber_fill"], alpha=colors["a_fill_alpha"], lw=0
    )

    ax.plot(x[m1], y[m1], color=colors["a_green_edge"], lw=1.5)
    ax.plot(x[m2], y[m2], color=colors["a_blue_edge"], lw=1.4)
    ax.plot(x[m3], y[m3], color=colors["a_amber_edge"], lw=1.4)

    ax.axvline(1.80, color=colors["a_dash"], ls=(0, (4, 2.5)), lw=1.25, zorder=4)

    ax.annotate(
        "方案 A-1\n方案 A-2\n方案 A-3\n方案 A-4\n... $n_{47}$ (60%)",
        xy=(0.95, 13.7),
        xytext=(7.2, 11.4),
        fontsize=8.2,
        ha="left",
        va="center",
        linespacing=1.28,
        color="#111111",
        arrowprops=dict(arrowstyle="->", color="#111111", lw=0.9, shrinkA=2, shrinkB=1),
    )

    ax.annotate(
        "工况 F",
        xy=(23.6, 0.35),
        xytext=(24.0, 2.8),
        fontsize=8.2,
        ha="center",
        va="bottom",
        color="#111111",
        arrowprops=dict(arrowstyle="->", color="#111111", lw=0.9, shrinkA=2, shrinkB=1),
    )

    ax.set_xlim(-1.2, 31.2)
    ax.set_ylim(0.0, 17.0)
    ax.set_xticks([0, 10, 20, 30])
    ax.set_yticks([0, 4, 8, 12, 16])
    ax.set_xlabel("显著差异占比 (基准集合 [%])", fontsize=9.2, labelpad=4)
    ax.set_ylabel("概率密度", fontsize=9.2, labelpad=4)
    ax.set_title("基准测试集指标响应分布", fontsize=10.2, pad=8)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.75)
    ax.spines["bottom"].set_linewidth(0.75)
    ax.tick_params(axis="both", labelsize=8.2, length=3.0, width=0.75, pad=3)


def _gen_volcano(rng, n_bg, x_mu, x_sd, y_scale, n_down, n_up, x_bias=0.0):
    xb = rng.normal(x_mu, x_sd, n_bg)
    # Classic volcano funnel shape: larger |x| correlates with higher y
    yb = (np.abs(xb - x_bias) ** 1.35) * y_scale + rng.exponential(0.28, n_bg)
    # Add compact base cluster near (0, 0)
    n_base = int(n_bg * 0.42)
    xb[:n_base] = rng.normal(x_mu * 0.5, x_sd * 0.55, n_base)
    yb[:n_base] = rng.uniform(0.01, 0.72, n_base)
    # Clip away from significance corners for background pool
    mask_ok = ~((np.abs(xb) > 0.58) & (yb > 1.28))
    xb = xb[mask_ok]
    yb = yb[mask_ok]
    yb = np.clip(yb, 0.01, 4.02)
    xb = np.clip(xb, -1.35, 1.35)

    xd = rng.uniform(-1.12, -0.60, n_down)
    yd = rng.uniform(1.34, 3.85, n_down)
    xu = rng.uniform(0.60, 1.15, n_up)
    yu = rng.uniform(1.34, 3.82, n_up)
    return xb, yb, xd, yd, xu, yu


def _build_panel_b(fig, colors):
    rng = np.random.default_rng(20250594)

    fig.text(
        0.701,
        0.968,
        "相对基线对照的指标响应分析",
        ha="center",
        va="center",
        fontsize=10.4,
        color="#111111",
    )

    specs = [
        {
            "title": "工况 A (M1)",
            "data": (
                rng.normal(0.0, 0.16, 48),
                rng.exponential(0.14, 48).clip(0.01, 0.65),
                np.array([]),
                np.array([]),
                np.array([]),
                np.array([]),
            ),
            "ann": [
                ("M4", (-0.82, 0.04), (-1.18, 0.12), "right", "center"),
                ("M2", (-0.18, 0.04), (-0.42, 0.01), "right", "center"),
                ("M3", (-0.08, 0.24), (-0.42, 0.42), "right", "center"),
                ("M1", (0.46, 0.18), (0.72, 0.34), "left", "center"),
            ],
        },
        {
            "title": "工况 B (M2)",
            "data": _gen_volcano(rng, 760, 0.04, 0.20, 2.2, 2, 9, x_bias=0.05),
            "ann": [
                ("M2", (0.86, 2.75), (0.50, 2.86), "right", "center"),
                ("M3", (0.76, 2.52), (0.42, 2.42), "right", "center"),
                ("M4", (0.62, 0.36), (0.52, 0.66), "center", "bottom"),
                ("M1", (0.04, 0.04), (-0.36, 0.04), "right", "center"),
            ],
        },
        {
            "title": "工况 C (M3)",
            "data": _gen_volcano(rng, 2100, -0.05, 0.24, 3.8, 22, 11, x_bias=-0.02),
            "ann": [
                ("M3", (0.72, 2.72), (0.88, 2.94), "left", "center"),
                ("M4", (0.78, 1.50), (0.50, 1.54), "right", "center"),
                ("M2", (0.40, 0.58), (0.10, 0.72), "right", "center"),
                ("M1", (0.42, 0.30), (0.10, 0.32), "right", "center"),
            ],
        },
        {
            "title": "工况 F (M4)",
            "data": _gen_volcano(rng, 3200, -0.06, 0.25, 4.1, 28, 24, x_bias=-0.03),
            "ann": [
                ("M2", (-0.54, 1.98), (-0.98, 2.02), "right", "center"),
                ("M4", (0.94, 1.72), (0.94, 1.98), "center", "bottom"),
                ("M1", (0.62, 1.24), (0.84, 0.90), "left", "center"),
                ("M3", (-0.22, 0.66), (-0.52, 0.76), "right", "center"),
            ],
        },
    ]

    x0 = 0.420
    w = 0.130
    gap = 0.014
    y0 = 0.656
    h = 0.266

    for idx, sp in enumerate(specs):
        ax = fig.add_axes([x0 + idx * (w + gap), y0, w, h])
        xb, yb, xd, yd, xu, yu = sp["data"]

        # Slight upward density column mimicking the narrow high-p core in C & F
        if idx == 2:
            xc = rng.normal(-0.42, 0.11, 220)
            yc = rng.uniform(1.1, 3.85, 220)
            ax.scatter(xc, yc, s=8, color="#C8C8C8", alpha=0.38, edgecolors="none", zorder=1)
        elif idx == 3:
            xc = rng.normal(-0.40, 0.10, 320)
            yc = rng.uniform(1.2, 3.92, 320)
            ax.scatter(xc, yc, s=8, color="#C8C8C8", alpha=0.36, edgecolors="none", zorder=1)

        ax.scatter(xb, yb, s=8.5, color="#C6C6C6", alpha=0.45, edgecolors="none", zorder=1)
        if len(xd):
            ax.scatter(
                xd,
                yd,
                s=13,
                color=colors["vol_down"],
                alpha=0.58,
                edgecolors="none",
                zorder=3,
            )
        if len(xu):
            ax.scatter(
                xu,
                yu,
                s=13,
                color=colors["vol_up"],
                alpha=0.62,
                edgecolors="none",
                zorder=3,
            )

        ax.axvline(-0.585, color="#222222", ls=(0, (3.5, 2.5)), lw=0.85, zorder=2)
        ax.axvline(0.585, color="#222222", ls=(0, (3.5, 2.5)), lw=0.85, zorder=2)
        ax.axhline(1.301, color="#222222", ls=(0, (3.5, 2.5)), lw=0.85, zorder=2)

        for label, xy, xytext, ha, va in sp["ann"]:
            ax.scatter([xy[0]], [xy[1]], s=9, color="#111111", zorder=5)
            ax.annotate(
                label,
                xy=xy,
                xytext=xytext,
                fontsize=7.0,
                ha=ha,
                va=va,
                color="#111111",
                arrowprops=dict(
                    arrowstyle="-", color="#222222", lw=0.65, shrinkA=1, shrinkB=1
                ),
                zorder=6,
            )

        ax.set_xlim(-1.62, 1.62)
        ax.set_ylim(-0.22, 4.18)
        ax.set_xticks([-1, 0, 1])
        ax.set_yticks([0, 1, 2, 3, 4])
        ax.set_title(sp["title"], fontsize=8.8, pad=5)
        ax.set_xlabel("$\\log_{2}$ 倍数变化", fontsize=8.5, labelpad=3)
        if idx == 0:
            ax.set_ylabel("$-\\log_{10}$ 校正 $P$ 值", fontsize=8.8, labelpad=4)
        else:
            ax.tick_params(axis="y", labelleft=True)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.75)
        ax.spines["bottom"].set_linewidth(0.75)
        ax.tick_params(axis="both", labelsize=7.9, length=2.8, width=0.75, pad=2.5)


def _build_panel_c(fig, cmap_c):
    # 6 columns x 21 rows
    col_labels = ["工况 F", "工况 E", "工况 C", "工况 D", "工况 B", "工况 A"]
    row_labels = [
        "核心模块协同重构",
        "基础单元集群组装",
        "子系统核心组件",
        "缓存队列通道腔",
        "冗余存储单元域",
        "多级状态转换流",
        "主干大尺度子单元",
        "链路交换调度过程",
        "序列 β-衰减通道",
        "架构基础构件集",
        "节点核心处理簇",
        "协议编译与分发",
        "辅助因子耦合态",
        "双向增益调节环",
        "边界网关复合层",
        "分解调度复合体",
        "内部切分处理簇",
        "异常回收调度核",
        "内层隔离边界膜",
        "动力核心组件群",
        "内层跨界耦合体",
    ]

    # (col_idx, row_idx_from_top, NES) -> +2.5 = dark red (0.0 in RdBu), -2.5 = dark blue (1.0 in RdBu)
    dots = [
        # 工况 F (col 0)
        (0, 15, -2.25), (0, 16, -2.30), (0, 17, -2.35),
        (0, 18, +2.20), (0, 19, +2.30), (0, 20, +2.35),
        # 工况 E (col 1)
        (1, 15, -2.30), (1, 16, -2.35), (1, 17, -2.40),
        (1, 18, +2.25), (1, 19, +2.35), (1, 20, +2.40),
        # 工况 C (col 2)
        (2, 9, -2.15), (2, 10, -2.20), (2, 11, -2.25),
        (2, 12, +1.50), (2, 13, +1.45), (2, 14, +1.55),
        # 工况 D (col 3)
        (3, 6, -2.20), (3, 7, +1.55), (3, 8, +1.50),
        (3, 10, -2.20), (3, 11, -2.25), (3, 14, +1.60),
        # 工况 B (col 4)
        (4, 0, -2.40), (4, 1, -2.35), (4, 2, -2.30),
        (4, 3, +1.35), (4, 4, +1.30), (4, 5, +1.35),
    ]

    ax = fig.add_axes([0.072, 0.140, 0.132, 0.398])
    xs = [d[0] for d in dots]
    ys = [20 - d[1] for d in dots]
    # Map NES from [+2.5, -2.5] to [0.0, 1.0] so RdBu shows red for +2.5 and blue for -2.5
    c_vals = [(2.5 - d[2]) / 5.0 for d in dots]
    dot_colors = [cmap_c(np.clip(v, 0.0, 1.0)) for v in c_vals]

    ax.scatter(xs, ys, s=94, c=dot_colors, edgecolors="none", zorder=3)

    ax.set_xlim(-0.55, 5.55)
    ax.set_ylim(-0.85, 20.85)
    ax.set_xticks(range(6))
    ax.set_xticklabels(col_labels, rotation=90, ha="center", va="top", fontsize=8.3)
    ax.set_yticks(range(21))
    ax.set_yticklabels(row_labels[::-1], fontsize=7.9, va="center")
    ax.yaxis.tick_right()
    ax.tick_params(axis="x", length=3.0, width=0.75, pad=3)
    ax.tick_params(axis="y", length=3.0, width=0.75, pad=4)

    for sp in ax.spines.values():
        sp.set_visible(True)
        sp.set_linewidth(0.7)
        sp.set_color("#222222")

    fig.text(
        0.242,
        0.564,
        "功能模块富集分析\n前 3 项上/下调, FDR < 0.01",
        ha="center",
        va="center",
        fontsize=9.8,
        linespacing=1.32,
        color="#111111",
    )

    # Horizontal colorbar below column labels: left = +2.5 (red), right = -2.5 (blue)
    cax = fig.add_axes([0.072, 0.056, 0.132, 0.011])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=cmap_c, vmin=0.0, vmax=1.0)
    cax.set_yticks([])
    cax.set_xticks([0, 127.5, 255])
    cax.set_xticklabels(["+2.5", "0", "-2.5"], fontsize=7.9)
    cax.tick_params(axis="x", length=2.2, width=0.65, pad=2.5)
    cax.set_xlabel("富集得分 (NES)", fontsize=8.6, labelpad=2.5)
    for sp in cax.spines.values():
        sp.set_linewidth(0.6)
        sp.set_color("#333333")


def _build_panel_d(fig, colors):
    rng = np.random.default_rng(20250595)

    fig.text(
        0.735,
        0.564,
        "主成分分析\n(测试集对比基线)",
        ha="center",
        va="center",
        fontsize=10.0,
        linespacing=1.32,
        color="#111111",
    )

    cat_names = [
        "通道抑制类",
        "强扰动类",
        "M2 调节类",
        "S1 激动类",
        "E/P 拮抗类",
        "M1 抑制类",
        "P2 抑制类",
    ]
    cat_colors = colors["pca_cats"]

    # Legend positioned cleanly on the left side of the 3D PCA cube
    handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=cat_colors[i],
            markeredgecolor="none",
            markersize=7.2,
            label=cat_names[i],
        )
        for i in range(7)
    ]
    leg = fig.legend(
        handles=handles,
        title="工况类别",
        loc="upper left",
        bbox_to_anchor=(0.488, 0.506),
        frameon=False,
        fontsize=8.2,
        title_fontsize=8.8,
        handletextpad=0.45,
        labelspacing=0.46,
        borderaxespad=0.0,
    )
    leg._legend_box.align = "left"

    ax = fig.add_axes([0.562, 0.045, 0.422, 0.465], projection="3d")

    # Background grey points clustered around PC1≈8..25, PC3≈-8..6, PC2≈-5..8
    bg_x = np.concatenate([rng.normal(14, 10, 28), np.array([72, 76, 82, 4, 8])])
    bg_y = np.concatenate([rng.normal(-2, 6, 28), np.array([8, 12, 10, -14, 10])])
    bg_z = np.concatenate([rng.normal(-2, 4.5, 28), np.array([-6, -4, -3, 2, -8])])
    ax.scatter(
        bg_x,
        bg_y,
        bg_z,
        s=28,
        color="#CBCBCB",
        alpha=0.72,
        edgecolors="none",
        depthshade=False,
        zorder=2,
    )

    # Colored points by category: (PC1, PC3, PC2, cat_idx, label_or_None, text_offset)
    pts = [
        # Outliers with labels
        (9.0, 10.0, 56.0, 1, "工况 C", (3.5, 2.0, 2.5)),
        (13.0, 8.0, 50.0, 1, "工况 D", (3.5, 2.0, -3.5)),
        (42.0, 10.0, 38.0, 1, "工况 G", (3.0, 2.0, 2.0)),
        (-2.0, 7.0, 26.0, 1, "工况 H", (-14.0, -1.0, 2.5)),
        (24.0, 9.0, 31.0, 2, "工况 B", (3.5, -2.0, -2.5)),
        (16.0, -3.0, 6.0, 5, "工况 A", (-6.0, -3.0, 9.5)),
        (48.0, -12.0, -5.0, 3, "工况 I", (-6.0, -7.0, -6.5)),
        (76.0, 12.0, -2.0, 0, "工况 E", (1.0, 2.0, -8.5)),
        (94.0, 16.0, 1.0, 0, "工况 F", (-9.0, 4.0, 6.5)),
        # Additional cluster points per category
        (10.0, -8.0, -4.0, 0, None, None),
        (12.0, -4.0, -6.0, 0, None, None),
        (6.0, -11.0, -7.0, 0, None, None),
        (19.0, -1.0, -3.0, 0, None, None),
        (22.0, -6.0, 1.0, 1, None, None),
        (18.0, 4.0, 3.0, 1, None, None),
        (28.0, -3.0, -2.0, 1, None, None),
        (11.0, 5.0, -2.0, 2, None, None),
        (20.0, 1.0, 2.0, 3, None, None),
        (33.0, -4.0, 4.0, 3, None, None),
        (14.0, -7.0, 1.0, 4, None, None),
        (8.0, -2.0, -5.0, 4, None, None),
        (79.0, 11.0, -3.0, 4, None, None),
        (15.0, -9.0, 2.0, 5, None, None),
        (17.0, 2.0, -1.0, 5, None, None),
        (9.0, -3.0, 3.0, 6, None, None),
        (13.0, 1.0, -2.0, 6, None, None),
        (21.0, -4.0, 0.0, 6, None, None),
        (5.0, 1.0, -3.0, 6, None, None),
    ]

    for x, y, z, ci, lbl, off in pts:
        ax.scatter(
            [x],
            [y],
            [z],
            s=36,
            color=cat_colors[ci],
            edgecolors="none",
            depthshade=False,
            zorder=4,
        )
        if lbl is not None:
            dx, dy, dz = off
            ax.text(
                x + dx,
                y + dy,
                z + dz,
                lbl,
                fontsize=7.7,
                color="#111111",
                ha="left" if dx >= 0 else "right",
                va="center",
                zorder=6,
            )

    ax.set_xlim(-22, 105)
    ax.set_ylim(-25, 32)
    ax.set_zlim(-12, 66)

    ax.set_xticks([-20, 0, 20, 40, 60, 80, 100])
    ax.set_yticks([-20, -10, 0, 10, 20, 30])
    ax.set_zticks([0, 20, 40, 60])

    ax.set_xlabel("PC1 (40.28%)", fontsize=8.8, labelpad=6)
    ax.set_ylabel("PC3 (4.76%)", fontsize=8.8, labelpad=6)
    ax.set_zlabel("PC2 (8.12%)", fontsize=8.8, labelpad=4)

    ax.tick_params(axis="x", labelsize=7.4, pad=1.5)
    ax.tick_params(axis="y", labelsize=7.4, pad=1.5)
    ax.tick_params(axis="z", labelsize=7.4, pad=2.5)

    # Clean light-grey panes with no gridlines
    pane_rgba = (0.935, 0.940, 0.948, 0.95)
    ax.xaxis.set_pane_color(pane_rgba)
    ax.yaxis.set_pane_color(pane_rgba)
    ax.zaxis.set_pane_color(pane_rgba)
    ax.grid(False)

    ax.xaxis.line.set_color("#555555")
    ax.yaxis.line.set_color("#555555")
    ax.zaxis.line.set_color("#555555")
    ax.xaxis.line.set_linewidth(0.7)
    ax.yaxis.line.set_linewidth(0.7)
    ax.zaxis.line.set_linewidth(0.7)

    # Orient camera so PC1 runs bottom-left->bottom-right, PC3 recedes right, PC2 vertical
    ax.view_init(elev=22, azim=-62)


def main():
    out_png = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, cmap_c = _resolve_colors()

    fig = plt.figure(figsize=(11.0, 8.97), facecolor="#FFFFFF")

    _build_panel_a(fig, colors)
    _build_panel_b(fig, colors)
    _build_panel_c(fig, cmap_c)
    _build_panel_d(fig, colors)

    # Nature-style bold lowercase panel tags
    fig.text(0.010, 0.976, "a", fontsize=15, fontweight="bold", ha="left", va="top")
    fig.text(0.376, 0.976, "b", fontsize=15, fontweight="bold", ha="left", va="top")
    fig.text(0.010, 0.586, "c", fontsize=15, fontweight="bold", ha="left", va="top")
    fig.text(0.486, 0.586, "d", fontsize=15, fontweight="bold", ha="left", va="top")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
