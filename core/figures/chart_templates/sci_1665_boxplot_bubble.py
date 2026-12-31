# -*- coding: utf-8 -*-
"""
d09221 - 多面板富集气泡图、分布箱线图、堆叠占比图、路径示意图与时序曲线面板
严格纯代码 Matplotlib 复刻（完全中文化与领域脱敏，支持外部配色主题切换）
"""
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Polygon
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


def _hex_to_rgb(c):
    return np.array(mcolors.to_rgb(c))


def _blend(c1, c2, t):
    rgb = (1.0 - t) * _hex_to_rgb(c1) + t * _hex_to_rgb(c2)
    return mcolors.to_hex(np.clip(rgb, 0.0, 1.0))


def _get_colors():
    """默认严格使用原图精确配色；若环境变量指定主题色板则全局切换。"""
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    # 原图默认颜色
    stack_default = [
        "#D0D0D0", "#9BC63B", "#52A83B", "#7BCEDB", "#7DBFE0",
        "#9BB9DF", "#FBE8B6", "#F7BA78", "#EA6B60", "#B95D69", "#A26A46",
    ]
    cmap_default = mcolors.LinearSegmentedColormap.from_list(
        "orig_red_orange", ["#E51E1E", "#EF4E19", "#F5861D", "#F9AA23"]
    )
    colors = {
        "highlight_text": "#D62728",
        "cmap_a": cmap_default,
        "box_fill": "#C6C6C5",
        "box_edge": "#808080",
        "box_med": "#696969",
        "stack": stack_default,
        "group_wt": "#7E8285",
        "group_wt_fill": "#D2D3D4",
        "group_mut": "#11589A",
        "group_mut_fill": "#86B0D6",
        "scheme_tag": "#1B6FB8",
        "scheme_edge": "#1A1A1A",
        "scheme_bg": "#FFFFFF",
        "bubble_edge": "#666666",
    }

    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:6]
        p0 = pal[0]
        p1 = pal[1]
        p2 = pal[2]
        p3 = pal[3 % len(pal)]
        p4 = pal[4 % len(pal)]
        p5 = pal[5 % len(pal)]
        # 构建显著不同的堆叠色板
        ext_stack = []
        for i in range(11):
            base = pal[i % len(pal)]
            ext_stack.append(_blend(base, "#FFFFFF", 0.22 if i == 0 else (0.10 if i % 3 == 1 else 0.0)))
        colors.update({
            "highlight_text": p0,
            "cmap_a": mcolors.LinearSegmentedColormap.from_list(
                "theme_a", [p0, _blend(p0, p1, 0.5), p1, p2]
            ),
            "box_fill": _blend(p3, "#FFFFFF", 0.35),
            "box_edge": _blend(p3, "#000000", 0.25),
            "box_med": _blend(p3, "#000000", 0.45),
            "stack": ext_stack,
            "group_wt": p4,
            "group_wt_fill": _blend(p4, "#FFFFFF", 0.45),
            "group_mut": p1,
            "group_mut_fill": _blend(p1, "#FFFFFF", 0.40),
            "scheme_tag": p0,
            "scheme_edge": _blend(p5, "#000000", 0.45),
            "scheme_bg": _blend(p2, "#FFFFFF", 0.90),
            "bubble_edge": _blend(p0, "#000000", 0.25),
        })

    if has_cmap:
        cm = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        colors["cmap_a"] = cm
        if not has_pal:
            c0 = mcolors.to_hex(cm(0.15))
            c1 = mcolors.to_hex(cm(0.50))
            c2 = mcolors.to_hex(cm(0.85))
            colors.update({
                "highlight_text": c0,
                "box_fill": _blend(c1, "#FFFFFF", 0.30),
                "box_edge": _blend(c1, "#000000", 0.25),
                "box_med": _blend(c1, "#000000", 0.45),
                "stack": [mcolors.to_hex(cm(v)) for v in np.linspace(0.08, 0.94, 11)],
                "group_wt": c1,
                "group_wt_fill": _blend(c1, "#FFFFFF", 0.45),
                "group_mut": c2,
                "group_mut_fill": _blend(c2, "#FFFFFF", 0.40),
                "scheme_tag": c0,
                "scheme_bg": _blend(c2, "#FFFFFF", 0.90),
            })

    return colors


def _draw_panel_label(fig, x, y, text):
    fig.text(
        x, y, text,
        fontsize=14.5, fontweight="bold", color="#1A1A1A",
        ha="left", va="top", family="sans-serif",
    )


def _draw_sig_bracket(ax, x1, x2, y, h, stars, lw=0.95, fs=8.5):
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], color="#1A1A1A", lw=lw, clip_on=False)
    ax.text(
        0.5 * (x1 + x2), y + h + (0.008 if "*" in stars else 0.015),
        stars, ha="center", va="bottom", fontsize=fs, fontweight="bold", color="#1A1A1A",
    )


def _build_panel_a(fig, colors):
    ax = fig.add_axes([0.198, 0.716, 0.256, 0.236])
    _draw_panel_label(fig, 0.014, 0.978, "A")

    # 25 个脱敏模块名称（自上而下排列）
    items = [
        ("高负荷耗能模块", 6.38, 4.9, 0.00002),
        ("核心通路 B",     5.62, 3.8, 0.00004),
        ("极性支链转换",   4.92, 4.5, 0.00008),
        ("逆向合成路径",   4.91, 4.1, 0.00010),
        ("主干循环通道",   4.82, 3.9, 0.00012),
        ("酸性节点交换",   4.69, 5.2, 0.00014),
        ("五碳分支路径",   4.67, 4.4, 0.00015),
        ("主干裂解循环",   4.48, 5.0, 0.00018),
        ("六碳转化支路",   4.30, 3.6, 0.00024),
        ("还原缓冲通路",   4.16, 4.0, 0.00030),
        ("基础节点循环",   3.92, 3.8, 0.00042),
        ("三碳支链通路",   3.50, 5.1, 0.00060),
        ("态转运辅助链",   3.46, 4.2, 0.00065),
        ("五碳中心转换",   3.39, 3.4, 0.00072),
        ("芳环耦合路径",   3.08, 4.5, 0.00110),
        ("辅因子 A 通道",  2.87, 6.2, 0.00145),
        ("终端酸转换",     2.84, 3.6, 0.00160),
        ("含硫节点通路",   2.51, 3.3, 0.00315),
        ("双端环化路径",   2.45, 3.9, 0.00360),
        ("辅因子 B 通道",  2.36, 4.0, 0.00440),
        ("级联传递链",     2.34, 4.1, 0.00455),
        ("微量元素通道",   2.26, 3.5, 0.00550),
        ("复合载体通路",   2.22, 3.8, 0.00600),
        ("次级环化通道",   2.18, 2.2, 0.00650),
        ("主次耦合循环",   2.20, 4.3, 0.00630),
    ]

    labels = [x[0] for x in items][::-1]
    xs = np.array([x[1] for x in items][::-1])
    ratios = np.array([x[2] for x in items][::-1])
    pvals = np.array([x[3] for x in items][::-1])
    ys = np.arange(len(items))

    ax.set_facecolor("#FFFFFF")
    ax.grid(True, axis="both", color="#EAEAEA", lw=0.75, zorder=0)
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_color("#555555")
        ax.spines[sp].set_linewidth(0.75)

    sizes = (ratios - 1.5) ** 1.65 * 7.5 + 8.0
    norm = mcolors.Normalize(vmin=0.0, vmax=0.0066)
    sc = ax.scatter(
        xs, ys, s=sizes, c=pvals, cmap=colors["cmap_a"], norm=norm,
        edgecolors="none", zorder=3,
    )

    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=7.4, color="#222222")
    # 高亮第 2 项（索引为 23）
    ax.get_yticklabels()[23].set_color(colors["highlight_text"])
    ax.get_yticklabels()[23].set_fontweight("bold")

    ax.set_xlim(1.98, 6.80)
    ax.set_ylim(-0.8, 24.8)
    ax.set_xticks([2, 3, 4, 5, 6])
    ax.tick_params(axis="x", labelsize=9.5, colors="#222222", length=3, width=0.75)
    ax.tick_params(axis="y", length=2.5, width=0.65, color="#555555", pad=3)
    ax.set_xlabel(r"$-\log_{10}(p)$", fontsize=11.0, labelpad=3, color="#1A1A1A")
    ax.set_title("富集模块集合", fontsize=11.5, pad=6, color="#1A1A1A")

    # 图内右上角气泡大小图例
    ax_sz = fig.add_axes([0.362, 0.808, 0.080, 0.085])
    ax_sz.set_axis_off()
    ax_sz.text(0.02, 0.96, "富集比", fontsize=7.8, color="#222222", va="top")
    for idx, rv in enumerate([3, 4, 5, 6, 7]):
        yy = 0.74 - idx * 0.165
        sz = (rv - 1.5) ** 1.65 * 7.5 + 8.0
        ax_sz.scatter([0.16], [yy], s=sz, color="#111111", zorder=3)
        ax_sz.text(0.36, yy, f"{rv}", fontsize=7.2, color="#222222", va="center")
    ax_sz.set_xlim(0, 1)
    ax_sz.set_ylim(0, 1)

    # 图内右下角色条
    cax = fig.add_axes([0.366, 0.728, 0.014, 0.056])
    cb = fig.colorbar(sc, cax=cax, orientation="vertical")
    cb.outline.set_visible(False)
    cb.set_ticks([0.000, 0.002, 0.004, 0.006])
    cb.ax.set_yticklabels(["0.000", "0.002", "0.004", "0.006"], fontsize=6.6, color="#222222")
    cb.ax.tick_params(length=0, pad=2.5)
    fig.text(0.365, 0.790, "显著性 p", fontsize=7.6, color="#222222", va="bottom", ha="left")


def _build_panel_b(fig, colors):
    _draw_panel_label(fig, 0.478, 0.978, "B")
    rng = np.random.default_rng(2026)

    specs = [
        ("指标 M1", (0.98, 0.06, 0.90, 1.07), (0.52, 0.07, 0.41, 0.62), 1.23, "****"),
        ("指标 M2", (1.03, 0.24, 0.66, 1.22), (0.52, 0.14, 0.39, 0.72), 1.35, "*"),
        ("指标 M3", (1.08, 0.32, 0.56, 1.32), (0.46, 0.14, 0.29, 0.64), 1.39, "*"),
        ("指标 M4", (1.06, 0.30, 0.57, 1.29), (0.45, 0.14, 0.28, 0.63), 1.36, "*"),
        ("指标 M5", (1.04, 0.24, 0.64, 1.23), (0.51, 0.11, 0.39, 0.64), 1.30, "**"),
        ("指标 M6", (1.02, 0.28, 0.57, 1.25), (0.69, 0.16, 0.49, 0.91), None, ""),
        ("指标 M7", (1.05, 0.27, 0.58, 1.25), (0.51, 0.18, 0.28, 0.73), 1.34, "*"),
        ("指标 M8", (1.04, 0.26, 0.64, 1.26), (0.47, 0.13, 0.32, 0.66), 1.33, "*"),
    ]

    x_cols = [0.522, 0.644, 0.766, 0.888]
    y_rows = [0.858, 0.722]
    pw, ph = 0.068, 0.088

    for idx, (title, s1, s2, sy, stars) in enumerate(specs):
        r, c = divmod(idx, 4)
        ax = fig.add_axes([x_cols[c], y_rows[r], pw, ph])

        d1 = np.clip(rng.normal(s1[0], s1[1], 16), s1[2], s1[3])
        d1[:2] = [s1[2], s1[3]]
        d2 = np.clip(rng.normal(s2[0], s2[1], 16), s2[2], s2[3])
        d2[:2] = [s2[2], s2[3]]

        bp = ax.boxplot(
            [d1, d2],
            positions=[1, 2],
            widths=0.58,
            patch_artist=True,
            showfliers=False,
            medianprops=dict(color=colors["box_med"], lw=1.25),
            boxprops=dict(facecolor=colors["box_fill"], edgecolor=colors["box_edge"], lw=0.85),
            whiskerprops=dict(color=colors["box_edge"], lw=0.85),
            capprops=dict(color=colors["box_edge"], lw=0.85),
        )
        _ = bp

        if sy is not None and stars:
            _draw_sig_bracket(ax, 1.0, 2.0, sy, 0.015, stars, lw=0.85, fs=7.8)

        ax.set_xlim(0.42, 2.58)
        ax.set_ylim(0.0, 1.56)
        ax.set_yticks([0.0, 0.5, 1.0, 1.5])
        ax.set_yticklabels(["0.0", "0.5", "1.0", "1.5"], fontsize=7.6, color="#222222")
        ax.set_xticks([1, 2])
        ax.set_xticklabels(["基准", "干预"], fontsize=8.0, color="#222222")
        ax.set_ylabel("相对丰度", fontsize=8.0, labelpad=1.5, color="#1A1A1A")
        ax.set_title(title, fontsize=9.2, pad=4, color="#1A1A1A")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)
        ax.tick_params(length=2.8, width=0.8, pad=2)


def _build_panel_c(fig, colors):
    _draw_panel_label(fig, 0.014, 0.668, "C")

    # 11 个堆叠层级（s+0 ~ s+10）
    data_p1 = np.array([
        [0.27, 0.63, 0.14, 0.20],  # s+0
        [0.00, 0.00, 0.00, 0.00],  # s+1
        [0.00, 0.00, 0.00, 0.00],  # s+2
        [0.00, 0.00, 0.00, 0.00],  # s+3
        [0.00, 0.00, 0.00, 0.00],  # s+4
        [0.61, 0.36, 0.71, 0.65],  # s+5
        [0.07, 0.01, 0.08, 0.08],  # s+6
        [0.05, 0.00, 0.07, 0.07],  # s+7
        [0.00, 0.00, 0.00, 0.00],  # s+8
        [0.00, 0.00, 0.00, 0.00],  # s+9
        [0.00, 0.00, 0.00, 0.00],  # s+10
    ])
    err_p1 = {
        (0, 0): 0.015, (0, 1): 0.012, (0, 2): 0.010, (0, 3): 0.012,
        (5, 0): 0.015, (5, 1): 0.014, (5, 2): 0.018, (5, 3): 0.015,
        (6, 0): 0.008, (6, 2): 0.010, (6, 3): 0.008,
        (7, 0): 0.006, (7, 2): 0.009, (7, 3): 0.009,
    }

    data_p2 = np.array([
        [0.01, 0.55, 0.12, 0.15],  # s+0
        [0.00, 0.00, 0.00, 0.00],  # s+1
        [0.00, 0.00, 0.00, 0.00],  # s+2
        [0.00, 0.00, 0.00, 0.00],  # s+3
        [0.00, 0.00, 0.00, 0.00],  # s+4
        [0.64, 0.37, 0.59, 0.54],  # s+5
        [0.27, 0.06, 0.24, 0.23],  # s+6
        [0.07, 0.02, 0.04, 0.07],  # s+7
        [0.01, 0.00, 0.01, 0.01],  # s+8
        [0.00, 0.00, 0.00, 0.00],  # s+9
        [0.00, 0.00, 0.00, 0.00],  # s+10
    ])
    err_p2 = {
        (0, 1): 0.012, (0, 2): 0.010, (0, 3): 0.010,
        (5, 0): 0.015, (5, 1): 0.012, (5, 2): 0.014, (5, 3): 0.015,
        (6, 0): 0.014, (6, 1): 0.008, (6, 2): 0.015, (6, 3): 0.012,
        (7, 0): 0.008, (7, 2): 0.006, (7, 3): 0.009,
    }

    configs = [
        (0.068, r"示踪源-$^{13}$C" + "\n" + r"$\rightarrow$ 产物 P1", data_p1, err_p1),
        (0.278, r"示踪源-$^{13}$C" + "\n" + r"$\rightarrow$ 产物 P2", data_p2, err_p2),
    ]
    xs = np.array([0.0, 0.90, 1.85, 2.75])
    bar_w = 0.66

    for x0, title, mat, errs in configs:
        ax = fig.add_axes([x0, 0.476, 0.136, 0.145])
        bottom = np.zeros(4)
        for k in range(11):
            vals = mat[k]
            if np.any(vals > 0):
                ax.bar(
                    xs, vals, width=bar_w, bottom=bottom,
                    color=colors["stack"][k], edgecolor="#2B2B2B", linewidth=0.55, zorder=2,
                )
                for j in range(4):
                    if (k, j) in errs and vals[j] > 0.02:
                        top_y = bottom[j] + vals[j]
                        ax.errorbar(
                            xs[j], top_y, yerr=errs[(k, j)], fmt="none",
                            ecolor="#222222", elinewidth=0.55, capsize=1.8, capthick=0.55, zorder=3,
                        )
            bottom += vals

        ax.set_xlim(-0.55, 3.30)
        ax.set_ylim(0.0, 1.56)
        ax.set_yticks([0.0, 0.5, 1.0, 1.5])
        ax.set_yticklabels(["0.0", "0.5", "1.0", "1.5"], fontsize=8.8, color="#222222")
        ax.set_xticks(xs)
        ax.set_xticklabels([r"$-$", r"$+$", r"$-$", r"$+$"], fontsize=9.8, fontweight="bold", color="#1A1A1A")
        ax.tick_params(axis="x", length=0, pad=3)
        ax.tick_params(axis="y", length=3, width=0.85, pad=2)
        ax.set_ylabel("占比富集度", fontsize=9.8, labelpad=3, color="#1A1A1A")
        ax.set_title(title, fontsize=10.6, pad=5, linespacing=1.18, color="#1A1A1A")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.9)
        ax.spines["bottom"].set_linewidth(0.9)

        # 下方横线与分组标注
        ax.plot([-0.34, 1.24], [-0.15, -0.15], transform=ax.get_xaxis_transform(), color="#1A1A1A", lw=0.9, clip_on=False)
        ax.plot([1.51, 3.09], [-0.15, -0.15], transform=ax.get_xaxis_transform(), color="#1A1A1A", lw=0.9, clip_on=False)
        ax.text(0.45, -0.20, "基准组", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8.4, color="#1A1A1A")
        ax.text(2.30, -0.20, "变体组", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=8.4, color="#1A1A1A")
        ax.text(-0.68, -0.055, "干预因子", transform=ax.get_xaxis_transform(), ha="right", va="top", fontsize=7.6, color="#222222")

    # 共享纵向图例 s+0 ~ s+10
    ax_leg = fig.add_axes([0.428, 0.440, 0.072, 0.212])
    ax_leg.set_axis_off()
    for k in range(11):
        yy = 0.94 - k * 0.088
        rect = plt.Rectangle(
            (0.02, yy - 0.028), 0.30, 0.056,
            facecolor=colors["stack"][k], edgecolor="#2B2B2B", linewidth=0.55,
        )
        ax_leg.add_patch(rect)
        ax_leg.text(0.40, yy, f"s+{k}", fontsize=8.8, va="center", ha="left", color="#1A1A1A")
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)


def _draw_fused_ring(ax, cx, cy, scale=1.0, edge="#1A1A1A", tag_color="#1B6FB8", mode="M"):
    """绘制示意用双环骨架（按真实画布纵横比修正，确保正六元/五元环不变形）。"""
    ar = (0.214 * 14.04) / (0.456 * 12.0)  # ~0.549，使 dx*ar 与 dy 等物理长度
    ang6 = np.deg2rad([90, 30, -30, -90, -150, 150])
    r6 = 0.068 * scale
    hx = cx + r6 * ar * np.cos(ang6)
    hy = cy + r6 * np.sin(ang6)

    p4 = np.array([hx[4], hy[4]])
    p5 = np.array([hx[5], hy[5]])
    mid = 0.5 * (p4 + p5)
    p_left = mid + np.array([-0.088 * scale * ar, 0.0])
    p_tl = p5 + np.array([-0.060 * scale * ar, 0.020 * scale])
    p_bl = p4 + np.array([-0.060 * scale * ar, -0.020 * scale])

    for i in range(6):
        j = (i + 1) % 6
        ax.plot([hx[i], hx[j]], [hy[i], hy[j]], color=edge, lw=1.05, zorder=2)
        if (i, j) in ((1, 2), (3, 4), (5, 0)):
            vx = (hx[j] - hx[i]) / ar
            vy = hy[j] - hy[i]
            nx, ny = -vy, vx
            norm = np.hypot(nx, ny) + 1e-9
            nx, ny = nx / norm * 0.011 * scale, ny / norm * 0.011 * scale
            mx = 0.5 * (hx[i] + hx[j])
            my = 0.5 * (hy[i] + hy[j])
            if nx * ar * (cx - mx) + ny * (cy - my) < 0:
                nx, ny = -nx, -ny
            ax.plot(
                [hx[i] + 0.16 * (hx[j] - hx[i]) + nx * ar, hx[j] - 0.16 * (hx[j] - hx[i]) + nx * ar],
                [hy[i] + 0.16 * (hy[j] - hy[i]) + ny, hy[j] - 0.16 * (hy[j] - hy[i]) + ny],
                color=edge, lw=0.75, zorder=2,
            )

    poly5 = [p5, p_tl, p_left, p_bl, p4]
    for i in range(4):
        ax.plot([poly5[i][0], poly5[i + 1][0]], [poly5[i][1], poly5[i + 1][1]], color=edge, lw=1.05, zorder=2)
    ax.plot([p4[0], p5[0]], [p4[1], p5[1]], color=edge, lw=1.05, zorder=2)

    # 左侧连接基环
    ax.text(p_bl[0] - 0.022 * scale * ar, p_bl[1] - 0.008 * scale, "基环-", fontsize=6.4,
            ha="right", va="center", color="#1A1A1A",
            bbox=dict(boxstyle="square,pad=0.05", fc="#FFFFFF", ec="none"))

    # 蓝色标记节点
    ax.text(p_bl[0], p_bl[1], r"$^{15}$N", fontsize=6.0, ha="center", va="center",
            color=tag_color, fontweight="bold", bbox=dict(boxstyle="square,pad=0.04", fc="#FFFFFF", ec="none"))
    ax.text(hx[3], hy[3], r"$^{15}$N", fontsize=6.0, ha="center", va="center",
            color=tag_color, fontweight="bold", bbox=dict(boxstyle="square,pad=0.04", fc="#FFFFFF", ec="none"))

    if mode == "M":
        dx = 0.008 * scale * ar
        ax.plot([hx[0] - dx, hx[0] - dx], [hy[0], hy[0] + 0.050 * scale], color=edge, lw=0.9)
        ax.plot([hx[0] + dx, hx[0] + dx], [hy[0], hy[0] + 0.050 * scale], color=edge, lw=0.9)
        ax.text(hx[0], hy[0] + 0.060 * scale, "O", fontsize=6.5, ha="center", va="bottom", color="#1A1A1A")
    elif mode == "P1":
        ax.plot([hx[0], hx[0]], [hy[0], hy[0] + 0.050 * scale], color=edge, lw=0.95)
        ax.text(hx[0], hy[0] + 0.058 * scale, r"NH$_2$", fontsize=6.5, ha="center", va="bottom", color="#1A1A1A")
    elif mode == "P2":
        dx = 0.008 * scale * ar
        ax.plot([hx[0] - dx, hx[0] - dx], [hy[0], hy[0] + 0.050 * scale], color=edge, lw=0.9)
        ax.plot([hx[0] + dx, hx[0] + dx], [hy[0], hy[0] + 0.050 * scale], color=edge, lw=0.9)
        ax.text(hx[0], hy[0] + 0.060 * scale, "O", fontsize=6.5, ha="center", va="bottom", color="#1A1A1A")
        ax.plot([hx[2], hx[2] + 0.052 * scale * ar], [hy[2], hy[2] - 0.026 * scale], color=edge, lw=0.95)
        ax.text(hx[2] + 0.058 * scale * ar, hy[2] - 0.032 * scale, r"$^{15}$NH$_2$", fontsize=5.9,
                ha="left", va="center", color=tag_color, fontweight="bold")


def _draw_chain_precursor(ax, x0, y0, scale=1.0, edge="#1A1A1A", tag_color="#1B6FB8", labeled=True, right_side=False):
    """绘制左侧/右侧链状前体示意骨架（修正真实画布纵横比）。"""
    ar = (0.214 * 14.04) / (0.456 * 12.0)
    pts = np.array([
        [0.000, 0.000],
        [0.058, 0.034],
        [0.116, 0.000],
        [0.174, 0.034],
        [0.232, 0.000],
        [0.290, 0.034],
    ]) * scale
    pts[:, 0] *= ar
    if right_side:
        pts[:, 0] = (0.290 * scale * ar) - pts[:, 0]
    px = x0 + pts[:, 0]
    py = y0 + pts[:, 1]
    ax.plot(px, py, color=edge, lw=1.05, zorder=2)

    lx, ly = px[0], py[0]
    dx_b = 0.006 * scale * ar
    ax.plot([lx - dx_b, lx - dx_b], [ly, ly + 0.048 * scale], color=edge, lw=0.9)
    ax.plot([lx + dx_b, lx + dx_b], [ly, ly + 0.048 * scale], color=edge, lw=0.9)
    ax.text(lx, ly + 0.056 * scale, "O", fontsize=6.2, ha="center", va="bottom", color="#1A1A1A")
    step = -0.022 * scale * ar if not right_side else 0.022 * scale * ar
    ax.plot([lx, lx + step], [ly, ly - 0.012 * scale], color=edge, lw=0.9)
    tag_txt = r"$^{15}$N" if labeled else "HO"
    tag_col = tag_color if labeled else "#1A1A1A"
    tag_fw = "bold" if labeled else "normal"
    ax.text(lx + step * 1.18, ly - 0.016 * scale, tag_txt, fontsize=6.1,
            ha="right" if not right_side else "left", va="center", color=tag_col, fontweight=tag_fw)

    rx, ry = px[-1], py[-1]
    ax.plot([rx - dx_b, rx - dx_b], [ry, ry + 0.046 * scale], color=edge, lw=0.85)
    ax.plot([rx + dx_b, rx + dx_b], [ry, ry + 0.046 * scale], color=edge, lw=0.85)
    ax.text(rx, ry + 0.054 * scale, "O", fontsize=6.0, ha="center", va="bottom", color="#1A1A1A")
    rstep = 0.036 * scale * ar if not right_side else -0.036 * scale * ar
    ax.plot([rx, rx + rstep], [ry, ry - 0.018 * scale], color=edge, lw=0.9)
    ax.text(rx + rstep * 1.18, ry - 0.020 * scale, "OH", fontsize=6.0,
            ha="left" if not right_side else "right", va="center", color="#1A1A1A")
    ax.plot([px[4], px[4]], [py[4], py[4] - 0.046 * scale], color=edge, lw=0.9)
    ax.text(px[4], py[4] - 0.054 * scale, r"NH$_2$", fontsize=5.8, ha="center", va="top", color="#1A1A1A")


def _build_panel_d(fig, colors):
    _draw_panel_label(fig, 0.518, 0.668, "D")
    ax = fig.add_axes([0.520, 0.436, 0.456, 0.214])
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.set_axis_off()

    # 外层圆角框
    box = FancyBboxPatch(
        (0.008, 0.014), 0.984, 0.972,
        boxstyle="round,pad=0.0,rounding_size=0.035",
        facecolor=colors["scheme_bg"], edgecolor=colors["scheme_edge"], linewidth=1.1, zorder=1,
    )
    ax.add_patch(box)

    edge = colors["scheme_edge"]
    tag = colors["scheme_tag"]

    # 左上链状前体 Q
    _draw_chain_precursor(ax, 0.068, 0.64, scale=0.88, edge=edge, tag_color=tag, labeled=True)
    ax.text(0.145, 0.87, r"[端基-$^{15}$N]源 A", fontsize=9.2, ha="center", va="center", color="#1A1A1A")

    # 中上链状副产物 E
    _draw_chain_precursor(ax, 0.365, 0.64, scale=0.88, edge=edge, tag_color=tag, labeled=False)
    ax.text(0.440, 0.87, "副产物 E", fontsize=9.2, ha="center", va="center", color="#1A1A1A")

    # 左侧底物说明
    ax.text(0.088, 0.44, "基础环前体\n(基环-R)", fontsize=8.6, ha="center", va="center", color="#1A1A1A", linespacing=1.18)

    # 水平虚线箭头（含 x2）
    arr_mid = FancyArrowPatch(
        (0.178, 0.465), (0.488, 0.465),
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        linestyle=(0, (3, 2)), color=edge, lw=1.05, zorder=2,
    )
    ax.add_patch(arr_mid)
    ax.text(0.328, 0.405, r"$\times 2$", fontsize=8.6, ha="center", va="top", color="#1A1A1A")

    # 上方弯曲转化箭头
    arr_top = FancyArrowPatch(
        (0.172, 0.645), (0.422, 0.645),
        connectionstyle="arc3,rad=0.58",
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color=edge, lw=1.1, zorder=2,
    )
    ax.add_patch(arr_top)

    # 中央双环中间体 M
    _draw_fused_ring(ax, 0.645, 0.470, scale=1.02, edge=edge, tag_color=tag, mode="M")
    ax.text(0.642, 0.355, "中间体 M", fontsize=9.2, ha="center", va="center", color="#1A1A1A")

    # 右上双环终产物 P1
    _draw_fused_ring(ax, 0.892, 0.725, scale=0.98, edge=edge, tag_color=tag, mode="P1")
    ax.text(0.892, 0.602, "产物 P1", fontsize=9.2, ha="center", va="center", color="#1A1A1A")

    arr_p1 = FancyArrowPatch(
        (0.715, 0.525), (0.818, 0.650),
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        linestyle=(0, (3, 2)), color=edge, lw=1.0, zorder=2,
    )
    ax.add_patch(arr_p1)

    # 左下双环终产物 P2
    _draw_fused_ring(ax, 0.352, 0.165, scale=0.98, edge=edge, tag_color=tag, mode="P2")
    ax.text(0.352, 0.055, "产物 P2", fontsize=9.2, ha="center", va="center", color="#1A1A1A")

    arr_p2 = FancyArrowPatch(
        (0.585, 0.398), (0.440, 0.258),
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        linestyle=(0, (3, 2)), color=edge, lw=1.0, zorder=2,
    )
    ax.add_patch(arr_p2)

    # 右下第二个前体反馈链
    _draw_chain_precursor(ax, 0.770, 0.305, scale=0.80, edge=edge, tag_color=tag, labeled=True)
    _draw_chain_precursor(ax, 0.595, 0.095, scale=0.80, edge=edge, tag_color=tag, labeled=False, right_side=True)
    arr_bot = FancyArrowPatch(
        (0.752, 0.282), (0.668, 0.165),
        connectionstyle="arc3,rad=0.48",
        arrowstyle="-|>,head_length=4.5,head_width=2.6",
        color=edge, lw=1.05, zorder=2,
    )
    ax.add_patch(arr_bot)


def _build_panel_e(fig, colors):
    _draw_panel_label(fig, 0.014, 0.408, "E")
    t = np.array([0.0, 0.5, 1.0, 3.0, 6.0])

    # 共享顶部图例
    ax_leg = fig.add_axes([0.045, 0.382, 0.555, 0.022])
    ax_leg.set_axis_off()
    handles = [
        plt.Line2D([0], [0], color=colors["group_wt"], lw=1.4, marker="o", ms=4.5,
                   mfc=colors["group_wt"], mec=colors["group_wt"], label="基准组, 对照"),
        plt.Line2D([0], [0], color=colors["group_wt"], lw=1.4, ls="--", marker="o", ms=4.5,
                   mfc="#FFFFFF", mec=colors["group_wt"], mew=1.1, label="基准组, 干预"),
        plt.Line2D([0], [0], color=colors["group_mut"], lw=1.4, marker="o", ms=4.5,
                   mfc=colors["group_mut"], mec=colors["group_mut"], label="变体组, 对照"),
        plt.Line2D([0], [0], color=colors["group_mut"], lw=1.4, ls="--", marker="o", ms=4.5,
                   mfc="#FFFFFF", mec=colors["group_mut"], mew=1.1, label="变体组, 干预"),
    ]
    ax_leg.legend(
        handles=handles, ncol=4, loc="center", frameon=False,
        fontsize=9.2, columnspacing=1.6, handlelength=2.2, handletextpad=0.5,
    )

    series_left = [
        (np.array([0.0, 0.092, 0.190, 0.330, 0.502]), np.array([0.0, 0.015, 0.016, 0.015, 0.014]),
         colors["group_wt"], "-", colors["group_wt"]),
        (np.array([0.0, 0.002, 0.002, 0.003, 0.003]), np.array([0.0, 0.002, 0.002, 0.002, 0.002]),
         colors["group_wt"], "--", "#FFFFFF"),
        (np.array([0.0, 0.082, 0.175, 0.312, 0.498]), np.array([0.0, 0.016, 0.015, 0.016, 0.012]),
         colors["group_mut"], "-", colors["group_mut"]),
        (np.array([0.0, 0.072, 0.168, 0.305, 0.438]), np.array([0.0, 0.018, 0.016, 0.036, 0.018]),
         colors["group_mut"], "--", "#FFFFFF"),
    ]
    series_right = [
        (np.array([0.0, 0.108, 0.210, 0.490, 0.618]), np.array([0.0, 0.018, 0.018, 0.020, 0.018]),
         colors["group_wt"], "-", colors["group_wt"]),
        (np.array([0.0, 0.010, 0.014, 0.018, 0.023]), np.array([0.0, 0.004, 0.004, 0.004, 0.005]),
         colors["group_wt"], "--", "#FFFFFF"),
        (np.array([0.0, 0.098, 0.198, 0.452, 0.638]), np.array([0.0, 0.016, 0.018, 0.018, 0.018]),
         colors["group_mut"], "-", colors["group_mut"]),
        (np.array([0.0, 0.088, 0.180, 0.440, 0.535]), np.array([0.0, 0.018, 0.018, 0.016, 0.016]),
         colors["group_mut"], "--", "#FFFFFF"),
    ]

    panels = [
        (0.068, r"[端基-$^{15}$N]源 $\rightarrow$ 产物 P1 (s+2)", [0.0, 0.2, 0.4, 0.6], 0.64, series_left),
        (0.365, r"[端基-$^{15}$N]源 $\rightarrow$ 产物 P2 (s+3)", [0.0, 0.2, 0.4, 0.6, 0.8], 0.85, series_right),
    ]
    for x0, title, yt, ym, s_list in panels:
        ax = fig.add_axes([x0, 0.236, 0.215, 0.118])
        for yv, err, col, ls, mfc in s_list:
            ax.errorbar(
                t, yv, yerr=err, color=col, ls=ls, lw=1.45,
                marker="o", markersize=4.6, markerfacecolor=mfc,
                markeredgecolor=col, markeredgewidth=1.05,
                capsize=2.4, capthick=0.85, elinewidth=0.95, zorder=3,
            )
        ax.set_xlim(-0.15, 8.2)
        ax.set_ylim(-0.015, ym)
        ax.set_xticks([0, 2, 4, 6, 8])
        ax.set_yticks(yt)
        ax.tick_params(labelsize=9.0, colors="#222222", length=3, width=0.85, pad=2.5)
        ax.set_ylabel("占比富集度", fontsize=9.8, labelpad=3, color="#1A1A1A")
        ax.text(-0.02, -0.055, "时间(h)", transform=ax.transAxes, ha="right", va="top", fontsize=8.4, color="#222222")
        ax.set_title(title, fontsize=10.2, pad=7, color="#1A1A1A")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.95)
        ax.spines["bottom"].set_linewidth(0.95)


def _build_panel_h(fig, colors):
    _draw_panel_label(fig, 0.625, 0.408, "H")
    ax = fig.add_axes([0.716, 0.244, 0.248, 0.142])
    rng = np.random.default_rng(77)

    wt_vals = np.array([1.15, -0.30, 1.06, 0.48, -0.36, -0.20])
    mut_vals = np.array([1.11, 0.72, 1.03, 0.63, -0.20, -0.05])
    xs = np.arange(6)
    bw = 0.34

    ax.bar(
        xs - bw * 0.52, wt_vals, width=bw,
        color=colors["group_wt_fill"], edgecolor=colors["group_wt"], linewidth=1.0, zorder=2,
    )
    ax.bar(
        xs + bw * 0.52, mut_vals, width=bw,
        color=colors["group_mut_fill"], edgecolor=colors["group_mut"], linewidth=1.0, zorder=2,
    )

    for i in range(6):
        dw = wt_vals[i] + rng.uniform(-0.055, 0.055, 6)
        dm = mut_vals[i] + rng.uniform(-0.045, 0.045, 6)
        xw = (i - bw * 0.52) + rng.uniform(-0.09, 0.09, 6)
        xm = (i + bw * 0.52) + rng.uniform(-0.09, 0.09, 6)
        ax.scatter(xw, dw, s=16, color=colors["group_wt_fill"], edgecolors=colors["group_wt"], lw=0.75, zorder=4)
        ax.scatter(xm, dm, s=16, color=colors["group_mut_fill"], edgecolors=colors["group_mut"], lw=0.75, zorder=4)
        ax.errorbar(i - bw * 0.52, wt_vals[i], yerr=0.032, fmt="none", ecolor="#333333", lw=0.8, capsize=2.2, zorder=5)
        ax.errorbar(i + bw * 0.52, mut_vals[i], yerr=0.030, fmt="none", ecolor="#1A1A1A", lw=0.8, capsize=2.2, zorder=5)

    ax.axhline(0.0, color="#1A1A1A", lw=0.95, zorder=3)
    ax.set_xlim(-0.62, 5.62)
    ax.set_ylim(-0.52, 1.56)
    ax.set_yticks([-0.5, 0.0, 0.5, 1.0, 1.5])
    ax.set_xticks([])
    ax.set_ylabel("日均倍增速率", fontsize=9.8, labelpad=3, color="#1A1A1A")
    ax.tick_params(axis="y", labelsize=9.0, length=3, width=0.85, pad=2.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)

    # 内部左上角图例
    l1 = plt.Line2D([0], [0], marker="o", ls="", ms=4.8, mfc=colors["group_wt_fill"], mec=colors["group_wt"], label="基准组")
    l2 = plt.Line2D([0], [0], marker="o", ls="", ms=4.8, mfc=colors["group_mut_fill"], mec=colors["group_mut"], label="变体组")
    ax.legend(handles=[l1, l2], ncol=2, loc="upper left", bbox_to_anchor=(0.0, 1.08),
              frameon=False, fontsize=8.8, handletextpad=0.25, columnspacing=0.9)

    # 下方 3 行工况矩阵
    rows = [
        ("因子 X", [r"$-$", r"$+$", r"$-$", r"$-$", r"$+$", r"$+$"]),
        ("因子 Y", [r"$-$", r"$-$", r"$+$", r"$-$", r"$+$", r"$-$"]),
        ("因子 Z", [r"$-$", r"$-$", r"$-$", r"$+$", r"$-$", r"$+$"]),
    ]
    for r_idx, (r_name, signs) in enumerate(rows):
        yy = -0.14 - r_idx * 0.145
        ax.text(-0.72, yy, r_name, transform=ax.get_xaxis_transform(),
                ha="right", va="center", fontsize=8.6, color="#1A1A1A")
        for i, sg in enumerate(signs):
            ax.text(i, yy, sg, transform=ax.get_xaxis_transform(),
                    ha="center", va="center", fontsize=9.8, fontweight="bold", color="#1A1A1A")


def _build_panel_fg(fig, colors):
    # F 组
    _draw_panel_label(fig, 0.014, 0.158, "F")
    fig.text(0.262, 0.147, r"[端基-$^{15}$N]源 $\rightarrow$ 产物 P1 (s+2)",
             ha="center", va="center", fontsize=11.0, color="#1A1A1A")
    fig.lines.append(plt.Line2D([0.056, 0.468], [0.136, 0.136], transform=fig.transFigure, color="#1A1A1A", lw=1.1))

    # G 组
    _draw_panel_label(fig, 0.514, 0.158, "G")
    fig.text(0.762, 0.147, r"[端基-$^{15}$N]源 $\rightarrow$ 产物 P2 (s+3)",
             ha="center", va="center", fontsize=11.0, color="#1A1A1A")
    fig.lines.append(plt.Line2D([0.556, 0.968], [0.136, 0.136], transform=fig.transFigure, color="#1A1A1A", lw=1.1))

    t5 = np.array([0.0, 0.5, 1.0, 3.0, 6.0])
    t4 = np.array([0.0, 1.0, 3.0, 6.0])

    fg_specs = [
        # F 组
        (0.062, "未处理", t5,
         [0.0, 0.080, 0.150, 0.300, 0.462], [0.0, 0.008, 0.008, 0.010, 0.012],
         [0.0, 0.075, 0.144, 0.294, 0.476], [0.0, 0.008, 0.008, 0.010, 0.012],
         [0.0, 0.2, 0.4, 0.6], 0.65, [], True),
        (0.214, "+补充剂 H", t4,
         [0.0, 0.013, 0.011, 0.044], [0.0, 0.002, 0.002, 0.004],
         [0.0, 0.049, 0.080, 0.136], [0.0, 0.003, 0.003, 0.003],
         [0.00, 0.05, 0.10, 0.15], 0.165, [(1, 0.057, "****"), (3, 0.065, "****"), (6, 0.120, "****")], False),
        (0.366, "+补充剂 I", t4,
         [0.0, 0.012, 0.011, 0.042], [0.0, 0.002, 0.002, 0.002],
         [0.0, 0.051, 0.084, 0.134], [0.0, 0.003, 0.003, 0.003],
         [0.00, 0.05, 0.10, 0.15], 0.165, [(1, 0.059, "****"), (3, 0.069, "****"), (6, 0.118, "****")], False),
        # G 组
        (0.562, "未处理", t5,
         [0.0, 0.090, 0.180, 0.432, 0.618], [0.0, 0.008, 0.008, 0.010, 0.012],
         [0.0, 0.100, 0.200, 0.472, 0.652], [0.0, 0.008, 0.008, 0.010, 0.012],
         [0.0, 0.2, 0.4, 0.6, 0.8], 0.85, [], True),
        (0.714, "+补充剂 H", t4,
         [0.0, 0.005, 0.004, 0.150], [0.0, 0.002, 0.002, 0.018],
         [0.0, 0.060, 0.150, 0.214], [0.0, 0.004, 0.008, 0.006],
         [0.00, 0.05, 0.10, 0.15, 0.20, 0.25], 0.265, [(1, 0.072, "*"), (3, 0.165, "****"), (6, 0.228, "**")], False),
        (0.866, "+补充剂 I", t4,
         [0.0, 0.004, 0.003, 0.010], [0.0, 0.002, 0.002, 0.003],
         [0.0, 0.066, 0.150, 0.200], [0.0, 0.004, 0.005, 0.006],
         [0.00, 0.05, 0.10, 0.15, 0.20, 0.25], 0.265, [(1, 0.078, "****"), (3, 0.165, "****"), (6, 0.214, "****")], False),
    ]

    for x0, stitle, tv, yw, ew, ym_v, em, yticks, ymax, stars, show_leg in fg_specs:
        ax = fig.add_axes([x0, 0.036, 0.096, 0.080])
        ax.errorbar(
            tv, yw, yerr=ew, color=colors["group_wt"], lw=1.25,
            marker="o", ms=3.0, capsize=1.6, capthick=0.7, elinewidth=0.8, label="基准组",
        )
        ax.errorbar(
            tv, ym_v, yerr=em, color=colors["group_mut"], lw=1.25,
            marker="s", ms=2.8, capsize=1.6, capthick=0.7, elinewidth=0.8, label="变体组",
        )
        for sx, sy, st in stars:
            ax.text(sx, sy, st, ha="center", va="bottom", fontsize=6.8, fontweight="bold", color="#1A1A1A")

        ax.set_xlim(-0.12, 6.25)
        ax.set_ylim(-0.004 * ymax / 0.165, ymax)
        ax.set_xticks([0, 2, 4, 6])
        ax.set_yticks(yticks)
        ax.tick_params(labelsize=7.5, colors="#222222", length=2.6, width=0.8, pad=2)
        ax.set_ylabel("占比富集度", fontsize=7.6, labelpad=1.8, color="#1A1A1A")
        ax.text(-0.03, -0.068, "时间(h)", transform=ax.transAxes, ha="right", va="top", fontsize=6.6, color="#222222")
        ax.set_title(stitle, fontsize=8.8, pad=3.5, color="#1A1A1A")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(0.85)
        ax.spines["bottom"].set_linewidth(0.85)
        if show_leg:
            ax.legend(loc="upper left", frameon=False, fontsize=6.4, handlelength=1.4, handletextpad=0.35, borderaxespad=0.2)


def main():
    colors = _get_colors()
    fig = plt.figure(figsize=(12.0, 14.04), facecolor="#FFFFFF")

    _build_panel_a(fig, colors)
    _build_panel_b(fig, colors)
    _build_panel_c(fig, colors)
    _build_panel_d(fig, colors)
    _build_panel_e(fig, colors)
    _build_panel_h(fig, colors)
    _build_panel_fg(fig, colors)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
