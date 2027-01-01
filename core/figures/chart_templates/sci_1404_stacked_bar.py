import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import Ellipse, Rectangle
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


def resolve_colors():
    """Return colors matching reference defaults, or recolored palette under env overrides."""
    default_cs = "#4D8EC9"
    default_l = "#8E4B62"
    default_both = "#0A0A0A"
    default_marg = "#B7B8BA"
    default_circle_m = "#CBCBCD"
    default_strip_a = "#9E9FA1"
    default_strip_b = "#C6C7C9"
    default_grid = "#E3E4E6"

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolored = bool(pal_env or custom_env or cmap_env)
    if pal_env or custom_env:
        pal = get_palette("auto")
        if len(pal) >= 3:
            c_cs = pal[0]
            c_l = pal[1]
            c_marg = pal[2]
        elif len(pal) == 2:
            c_cs = pal[0]
            c_l = pal[1]
            c_marg = "#9AA5B1"
        else:
            c_cs = pal[0] if pal else default_cs
            c_l = default_l
            c_marg = default_marg
        c_both = "#111111"
        c_circle_m = c_marg
        c_strip_a = c_cs
        c_strip_b = c_marg
        return {
            "cs": c_cs,
            "l": c_l,
            "both": c_both,
            "marg": c_marg,
            "circle_m": c_circle_m,
            "circle_cs": c_cs,
            "circle_l": c_l,
            "strip_a": c_strip_a,
            "strip_b": c_strip_b,
            "strip_alpha": 0.60,
            "grid": default_grid,
            "recolored": recolored,
        }
    elif cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_cs = cmap(0.22)
        c_l = cmap(0.78)
        c_marg = cmap(0.50)
        return {
            "cs": c_cs,
            "l": c_l,
            "both": "#111111",
            "marg": c_marg,
            "circle_m": c_marg,
            "circle_cs": c_cs,
            "circle_l": c_l,
            "strip_a": cmap(0.30),
            "strip_b": cmap(0.70),
            "strip_alpha": 0.65,
            "grid": default_grid,
            "recolored": recolored,
        }

    return {
        "cs": default_cs,
        "l": default_l,
        "both": default_both,
        "marg": default_marg,
        "circle_m": default_circle_m,
        "circle_cs": "#5D9BD0",
        "circle_l": "#8E5368",
        "strip_a": default_strip_a,
        "strip_b": default_strip_b,
        "strip_alpha": 0.85,
        "grid": default_grid,
        "recolored": False,
    }


def draw_step1_panel(ax, colors):
    """Draw Panel a (left): Step (1) Identification flowchart & model equations."""
    ax.set_xlim(0.0, 1.0)
    ax.set_ylim(0.0, 1.0)
    ax.axis("off")

    # Header & horizontal black rule
    ax.text(
        0.155,
        0.955,
        r"步骤 (1) 显著识别 ($P_{\mathrm{S1}} < 5 \times 10^{-8}$)",
        fontsize=12.5,
        color="#111111",
        va="center",
        ha="left",
    )
    ax.plot([0.150, 0.990], [0.892, 0.892], color="#111111", linewidth=1.45)

    # Vertical rotated label & square bracket on the left
    ax.text(
        0.052,
        0.440,
        "全局特征识别",
        fontsize=11.5,
        color="#111111",
        rotation=90,
        va="center",
        ha="center",
    )
    bx_right = 0.156
    bx_left = 0.128
    by_top = 0.825
    by_bot = 0.045
    by_mid = 0.440
    ax.plot(
        [bx_right, bx_left, bx_left, bx_right],
        [by_top, by_top, by_bot, by_bot],
        color="#111111",
        linewidth=1.20,
    )
    ax.plot([0.090, bx_left], [by_mid, by_mid], color="#111111", linewidth=1.20)

    # Row 1: Marginal effects
    y1_title = 0.768
    y1_eq = 0.625
    ax.text(
        0.175,
        y1_title,
        r"边际效应 ($\gamma_{\mathrm{M}}$)",
        fontsize=11.5,
        color="#111111",
        va="center",
        ha="left",
    )
    ax.text(
        0.175,
        y1_eq,
        r"$P_0 \sim \beta t +$",
        fontsize=12.0,
        color="#111111",
        va="center",
        ha="left",
    )
    c1_x = 0.342
    ax.add_patch(
        Ellipse(
            (c1_x, y1_eq),
            width=0.072,
            height=0.136,
            facecolor=colors["circle_m"],
            edgecolor="none",
            alpha=0.62 if not colors["recolored"] else 0.50,
            zorder=1,
        )
    )
    ax.text(
        c1_x,
        y1_eq,
        r"$\gamma_{\mathrm{M}}$",
        fontsize=12.0,
        color="#111111",
        va="center",
        ha="center",
        zorder=2,
    )
    ax.text(
        0.382,
        y1_eq,
        r"$X$",
        fontsize=12.0,
        color="#111111",
        va="center",
        ha="left",
        zorder=2,
    )

    # Row 2: Cross-sectional time-varying effects
    y2_title = 0.478
    y2_eq = 0.332
    ax.text(
        0.175,
        y2_title,
        r"横截面时变效应 ($\delta_{\mathrm{CS}}$)",
        fontsize=11.5,
        color="#111111",
        va="center",
        ha="left",
    )
    ax.text(
        0.175,
        y2_eq,
        r"$P_0 \sim \beta t + \gamma_{\mathrm{M}} X +$",
        fontsize=12.0,
        color="#111111",
        va="center",
        ha="left",
    )
    c2_x = 0.468
    ax.add_patch(
        Ellipse(
            (c2_x, y2_eq),
            width=0.078,
            height=0.146,
            facecolor=colors["circle_cs"],
            edgecolor="none",
            alpha=0.52 if not colors["recolored"] else 0.46,
            zorder=1,
        )
    )
    ax.text(
        c2_x,
        y2_eq,
        r"$\delta_{\mathrm{CS}}$",
        fontsize=12.0,
        color="#111111",
        va="center",
        ha="center",
        zorder=2,
    )
    ax.text(
        0.511,
        y2_eq,
        r"$(t \times X)$",
        fontsize=12.0,
        color="#111111",
        va="center",
        ha="left",
        zorder=2,
    )

    # Row 3: Longitudinal time-varying effects
    y3_title = 0.188
    y3_eq = 0.048
    ax.text(
        0.175,
        y3_title,
        r"纵向时变效应 ($\delta_{\mathrm{L}}$)",
        fontsize=11.5,
        color="#111111",
        va="center",
        ha="left",
    )
    ax.text(
        0.175,
        y3_eq,
        r"$P_\Delta \sim$",
        fontsize=12.0,
        color="#111111",
        va="center",
        ha="left",
    )
    c3_x = 0.285
    ax.add_patch(
        Ellipse(
            (c3_x, y3_eq),
            width=0.072,
            height=0.136,
            facecolor=colors["circle_l"],
            edgecolor="none",
            alpha=0.50 if not colors["recolored"] else 0.46,
            zorder=1,
        )
    )
    ax.text(
        c3_x,
        y3_eq,
        r"$\delta_{\mathrm{L}}$",
        fontsize=12.0,
        color="#111111",
        va="center",
        ha="center",
        zorder=2,
    )
    ax.text(
        0.325,
        y3_eq,
        r"$X$",
        fontsize=12.0,
        color="#111111",
        va="center",
        ha="left",
        zorder=2,
    )


def draw_step2_panel(ax_head, ax_manh, colors):
    """Draw Panel a (right): Step (2) Selection header + miniature Manhattan plot."""
    # Header axis
    ax_head.set_xlim(0.0, 1.0)
    ax_head.set_ylim(0.0, 1.0)
    ax_head.axis("off")
    ax_head.text(
        0.005,
        0.65,
        r"步骤 (2) 阈值筛选 ($P_{\mathrm{S2}} < 0.05/k_{\mathrm{eff}}$)",
        fontsize=12.5,
        color="#111111",
        va="center",
        ha="left",
    )
    ax_head.plot([0.005, 0.992], [0.10, 0.10], color="#111111", linewidth=1.45)

    # Miniature Manhattan plot across 22 synthetic feature blocks
    rng = np.random.default_rng(202504)
    block_widths = np.array(
        [249, 242, 198, 190, 181, 171, 159, 145, 138, 133, 135, 133, 114, 107, 102, 90, 83, 80, 59, 64, 47, 51],
        dtype=float,
    )
    edges = np.concatenate([[0.0], np.cumsum(block_widths)])
    total_w = edges[-1]
    edges_norm = edges / total_w

    # Horizontal subtle gridlines
    for yg in [2.0, 4.0, 6.0, 8.0]:
        ax_manh.axhline(yg, color="#E4E5E7", linewidth=0.75, zorder=0)

    # Dense background points with alternating grays per block
    xs_all = []
    ys_all = []
    cs_all = []
    for i in range(len(block_widths)):
        x0, x1 = edges_norm[i], edges_norm[i + 1]
        n_pts = int(round(block_widths[i] * 2.15))
        bx = rng.uniform(x0, x1, size=n_pts)
        n_low = int(n_pts * 0.72)
        n_mid = n_pts - n_low
        by_low = rng.beta(1.12, 2.0, size=n_low) * 4.5
        by_mid = rng.exponential(scale=1.75, size=n_mid) + 0.5
        by = np.clip(np.concatenate([by_low, by_mid]), 0.05, 8.6)
        over = by > 6.8
        if np.any(over):
            keep_mask = rng.random(size=int(np.sum(over))) < 0.07
            idx_over = np.where(over)[0]
            by[idx_over[~keep_mask]] = rng.uniform(1.0, 6.5, size=int(np.sum(~keep_mask)))
        col = colors["strip_a"] if (i % 2 == 0) else colors["strip_b"]
        xs_all.append(bx)
        ys_all.append(by)
        cs_all.extend([col] * n_pts)

    xs_all = np.concatenate(xs_all)
    ys_all = np.concatenate(ys_all)

    # Base vertical strip shadow so blocks read densely like a Manhattan plot
    for i in range(len(block_widths)):
        x0, x1 = edges_norm[i], edges_norm[i + 1]
        col = colors["strip_a"] if (i % 2 == 0) else colors["strip_b"]
        ax_manh.add_patch(
            Rectangle(
                (x0, 0.0),
                x1 - x0,
                1.55,
                facecolor=col,
                edgecolor="none",
                alpha=0.58 if not colors["recolored"] else 0.45,
                zorder=1,
            )
        )

    ax_manh.scatter(
        xs_all,
        ys_all,
        c=cs_all,
        s=6.0,
        alpha=colors["strip_alpha"],
        edgecolors="none",
        rasterized=True,
        zorder=2,
    )

    # Sparse subtle dots above threshold
    sx = rng.uniform(0.03, 0.96, size=14)
    sy = rng.uniform(7.25, 9.20, size=14)
    ax_manh.scatter(
        sx,
        sy,
        c="#C5C6C8" if not colors["recolored"] else colors["marg"],
        s=9.5,
        alpha=0.72,
        edgecolors="none",
        zorder=2,
    )

    # Threshold line
    thresh_y = 6.95
    ax_manh.axhline(thresh_y, color="#0A0A0A", linewidth=2.2, zorder=3)
    ax_manh.text(
        -0.018,
        thresh_y,
        r"$0.05/k_{\mathrm{eff}}$",
        fontsize=11.5,
        color="#111111",
        ha="right",
        va="center",
        transform=ax_manh.get_yaxis_transform(),
        clip_on=False,
    )

    # Highlighted candidate signals above threshold
    ax_manh.scatter(
        [0.215],
        [7.92],
        color=colors["cs"],
        s=112,
        edgecolors="none",
        zorder=5,
    )
    ax_manh.scatter(
        [0.482],
        [7.42],
        color=colors["l"],
        s=112,
        edgecolors="none",
        zorder=5,
    )

    ax_manh.set_xlim(-0.01, 1.01)
    ax_manh.set_ylim(0.0, 9.8)
    ax_manh.set_xticks([])
    ax_manh.set_yticks([])
    for spine in ax_manh.spines.values():
        spine.set_visible(False)

    ax_manh.text(
        -0.048,
        3.45,
        r"$-\log_{10}(P)$",
        fontsize=11.5,
        color="#111111",
        rotation=90,
        va="center",
        ha="center",
        transform=ax_manh.get_yaxis_transform(),
        clip_on=False,
    )


def draw_panel_b(ax, colors):
    """Draw Panel b: bidirectional stacked bar chart across 31 desensitized indicators."""
    # Exact 31 indicators matching reference counts:
    # Tuple format: (label, bottom_marg, both_blk, long_burg, cross_blue, txt_blk, txt_long, txt_cross)
    data = [
        ("配置项数量", 6, 0, 0, 6, "", "", "FT01\nSG04\nMK12\nND08\nCL02\nVR05"),
        ("系统负载指数", 7, 0, 2, 5, "", "RP02\nAL07", "KP01\nTM18\nS5438\nTF2B\nRB06"),
        ("基础功耗率", 4, 0, 0, 4, "", "", "KP01\nTM18\nRB06\nHDQ1"),
        ("异常告警次数", 8, 1, 1, 6, "RF04", "BP02", "TY01\nPD16\nTW02\nCKAR\nCP08\nSTN1"),
        ("峰值压力", 4, 0, 0, 4, "", "", "ULK4\nFG05\nTBX2\nPK3C"),
        ("有效容量占比", 4, 0, 0, 4, "", "", "KP01\nTM18\nCLN4\nHDQ1"),
        ("综合密度指标", 4, 0, 2, 3, "", "RX06\nAL07", "SL39\nKP01\nTM18"),
        ("缓冲吞吐量", 1, 0, 0, 2, "", "", "CX72\nS2935"),
        ("周期相位偏好", 0, 0, 1, 0, "", "PD5A", ""),
        ("低谷波动（频次）", 1, 0, 1, 1, "", "KNQ3", "DCC1"),
        ("近周期回退次数", 0, 0, 1, 0, "", "FM3A", ""),
        ("最大流量输出", 1, 0, 0, 1, "", "", "CND2"),
        ("轻载输入占比", 1, 0, 1, 0, "", "MC4R", ""),
        ("休眠中断率", 1, 0, 0, 1, "", "", "MBS1"),
        ("整体稳定度", 0, 0, 0, 1, "", "", "TB10"),
        ("基准频率", 1, 0, 1, 1, "", "FG18", "LTB3"),
        ("响应时延（偏长）", 0, 0, 0, 1, "", "", "TPPP"),
        ("待机时长（记录）", 0, 0, 0, 1, "", "", "PX06"),
        ("衰减滞后（频次）", 0, 0, 1, 0, "", "CD13", ""),
        ("活跃度下降（频次）", 0, 0, 1, 1, "", "TM10", "S7292"),
        ("调度速率", 0, 0, 1, 1, "", "RGS5", "ZBT8"),
        ("高耗事件频次", 0, 0, 0, 0, "", "", ""),
        ("瞬时触发频率", 0, 0, 0, 0, "", "", ""),
        ("峰值阻尼强度", 0, 0, 0, 0, "", "", ""),
        ("基准高度参数", 0, 0, 0, 0, "", "", ""),
        ("校验失配（错误）", 0, 0, 0, 0, "", "", ""),
        ("噪声增益系数", 0, 0, 0, 0, "", "", ""),
        ("扰动注入（频次）", 0, 0, 0, 0, "", "", ""),
        ("抖动敏感度（频次）", 0, 0, 0, 0, "", "", ""),
        ("均衡资源配比", 0, 0, 0, 0, "", "", ""),
        ("高强度并发负载", 0, 0, 0, 0, "", "", ""),
    ]

    n = len(data)
    x = np.arange(n)
    bar_w = 0.89

    # Background gridlines
    ax.set_axisbelow(True)
    for xi in x:
        ax.axvline(xi, color=colors["grid"], linewidth=0.85, zorder=0)
    for yg in [-7.5, -5.0, -2.5, 0.0, 2.5, 5.0, 7.5]:
        lw = 1.05 if yg in (-5.0, 0.0, 5.0) else 0.70
        col_g = "#D7D8DA" if yg == 0.0 else colors["grid"]
        ax.axhline(yg, color=col_g, linewidth=lw, zorder=0)

    for i, (label, h_marg, h_blk, h_long, h_cross, t_blk, t_long, t_cross) in enumerate(data):
        # Negative marginal bar
        if h_marg > 0:
            ax.bar(
                i,
                -h_marg,
                width=bar_w,
                bottom=0.0,
                color=colors["marg"],
                edgecolor="white",
                linewidth=0.35,
                zorder=2,
            )

        y_cursor = 0.0
        # Black: Both
        if h_blk > 0:
            ax.bar(
                i,
                h_blk,
                width=bar_w,
                bottom=y_cursor,
                color=colors["both"],
                edgecolor="white",
                linewidth=0.35,
                zorder=3,
            )
            if t_blk:
                ax.text(
                    i,
                    y_cursor + h_blk * 0.5,
                    t_blk,
                    color="#FFFFFF",
                    fontsize=4.2,
                    ha="center",
                    va="center",
                    linespacing=1.08,
                    zorder=4,
                )
            y_cursor += h_blk

        # Burgundy/mauve: Longitudinal
        if h_long > 0:
            ax.bar(
                i,
                h_long,
                width=bar_w,
                bottom=y_cursor,
                color=colors["l"],
                edgecolor="white",
                linewidth=0.35,
                zorder=3,
            )
            if t_long:
                fs = 4.0 if h_long >= 2 else 4.1
                ax.text(
                    i,
                    y_cursor + h_long * 0.5,
                    t_long,
                    color="#FFFFFF",
                    fontsize=fs,
                    ha="center",
                    va="center",
                    linespacing=1.22,
                    zorder=4,
                )
            y_cursor += h_long

        # Blue: Cross-sectional
        if h_cross > 0:
            ax.bar(
                i,
                h_cross,
                width=bar_w,
                bottom=y_cursor,
                color=colors["cs"],
                edgecolor="white",
                linewidth=0.35,
                zorder=3,
            )
            if t_cross:
                fs = 3.9 if h_cross >= 4 else 4.1
                ls = 1.22 if h_cross >= 4 else 1.25
                ax.text(
                    i,
                    y_cursor + h_cross * 0.5,
                    t_cross,
                    color="#FFFFFF",
                    fontsize=fs,
                    ha="center",
                    va="center",
                    linespacing=ls,
                    zorder=4,
                )

    ax.set_xlim(-0.75, n - 0.25)
    ax.set_ylim(-8.9, 8.9)
    ax.set_yticks([-5, 0, 5])
    ax.set_yticklabels(["5", "0", "5"], fontsize=11.5, color="#111111")
    ax.set_xticks(x)
    ax.set_xticklabels(
        [row[0] for row in data],
        rotation=90,
        ha="center",
        va="top",
        fontsize=8.6,
        color="#111111",
    )
    ax.tick_params(axis="both", which="both", length=0, pad=5)
    ax.set_ylabel("识别特征数量", fontsize=12.5, color="#111111", labelpad=8)

    for spine in ax.spines.values():
        spine.set_visible(False)

    # Legend centered cleanly above the bars
    handles = [
        mpatches.Patch(facecolor=colors["cs"], edgecolor="none", label="横截面"),
        mpatches.Patch(facecolor=colors["l"], edgecolor="none", label="纵向"),
        mpatches.Patch(facecolor=colors["both"], edgecolor="none", label="两者兼有（横截面与纵向）"),
        mpatches.Patch(facecolor=colors["marg"], edgecolor="none", label="边际效应"),
    ]
    ax.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.50, 1.028),
        ncol=4,
        frameon=False,
        fontsize=11.0,
        handlelength=1.18,
        handleheight=1.18,
        handletextpad=0.52,
        columnspacing=1.65,
    )


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors()

    # Exact target AR = 1516 / 1226 = 1.2365
    fig = plt.figure(figsize=(10.5, 8.49), facecolor="#FFFFFF")

    # Panel labels a and b
    fig.text(0.014, 0.968, "a", fontsize=15.0, fontweight="bold", color="#111111", va="center", ha="left")
    fig.text(0.014, 0.630, "b", fontsize=15.0, fontweight="bold", color="#111111", va="center", ha="left")

    # Panel a - left: Step (1) flowchart & equations
    ax_s1 = fig.add_axes([0.032, 0.672, 0.460, 0.305])
    draw_step1_panel(ax_s1, colors)

    # Panel a - right: Step (2) header & miniature Manhattan plot
    ax_s2_head = fig.add_axes([0.585, 0.930, 0.398, 0.048])
    ax_s2_manh = fig.add_axes([0.585, 0.678, 0.398, 0.244])
    draw_step2_panel(ax_s2_head, ax_s2_manh, colors)

    # Panel b: bidirectional stacked bar chart
    ax_b = fig.add_axes([0.086, 0.155, 0.897, 0.440])
    draw_panel_b(ax_b, colors)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.10, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
