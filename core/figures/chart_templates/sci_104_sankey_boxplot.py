"""1:1 Replicated Publication Figure: d00104
Reference: Nature Fig. 1 (01583_nature_Fig1.png, 2098x2451, ar=0.856)
Topic: 多模态状态转移桑基流、堆叠占比柱图、核密度分布、箱线图、火山富集与对数通道统计复合面板
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import numpy as np
from matplotlib.gridspec import GridSpec
from matplotlib.path import Path as MplPath
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

from core.figures.plot_utils import get_palette

# ---------- Typography & Publication Style ----------
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"
plt.rcParams["font.size"] = 8.8


def _tint(hex_color: str, frac_white: float = 0.52) -> str:
    rgb = np.array(mcolors.to_rgb(hex_color))
    mixed = rgb * (1.0 - frac_white) + np.ones(3) * frac_white
    return mcolors.to_hex(np.clip(mixed, 0.0, 1.0))


def _resolve_theme() -> dict:
    """Default to exact sampled Nature Fig. 1 colors; switch dynamically via NMA_FIG_* env vars."""
    use_pal = bool(
        (os.environ.get("NMA_FIG_PALETTE") or "").strip()
        or (os.environ.get("NMA_FIG_CUSTOM_COLORS") or "").strip()
    )
    cmap_env = (os.environ.get("NMA_FIG_CMAP") or "").strip()

    if use_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c4 = pal[:4]
        c4_light = [_tint(c, 0.52) for c in c4]
        total_col = "#1E293B"
        vol_neg, vol_pos = pal[0], pal[1]
        thresh_fdr, thresh_p = pal[4] if len(pal) > 4 else "#A61C3C", pal[2]
        arrow_up, arrow_dn = pal[1], pal[0]
        sig_colors = [pal[i % len(pal)] for i in range(16)]
    else:
        # Exact sampled palette from 01583_nature_Fig1.png
        c4 = ["#E64C35", "#4DBBD6", "#09A188", "#3D5589"]       # 组A, 组B, 组C, 其他
        c4_light = ["#F2A287", "#ABD9E8", "#98C7BB", "#9195B7"] # exact sampled tints
        total_col = "#19325C"
        vol_neg, vol_pos = "#39478B", "#E63935"
        thresh_fdr, thresh_p = "#A61C3C", "#EB7832"
        arrow_up, arrow_dn = "#3E69A8", "#D96B3A"
        sig_colors = [
            "#5B9BD5", "#2B6CA3", "#F0D040", "#E8B838",
            "#3B7A3B", "#7A68AE", "#A989C5", "#A65628",
            "#4A607A", "#68B55B", "#7D58A8", "#7A2D7A",
            "#D93B3B", "#EE8E92", "#556B8D", "#3B5998",
        ]

    if cmap_env:
        try:
            sig_cmap = plt.get_cmap(cmap_env)
        except Exception:
            sig_cmap = plt.get_cmap("viridis")
    else:
        sig_cmap = plt.get_cmap("viridis")

    return {
        "c4": c4,
        "c4_light": c4_light,
        "total": total_col,
        "vol_neg": vol_neg,
        "vol_pos": vol_pos,
        "thresh_fdr": thresh_fdr,
        "thresh_p": thresh_p,
        "arrow_up": arrow_up,
        "arrow_dn": arrow_dn,
        "sig_colors": sig_colors,
        "sig_cmap": sig_cmap,
        "ink": "#1F2937",
        "muted": "#64748B",
        "gray_bar": "#8C8C8C",
    }


def _clean_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#333333")
    ax.spines["bottom"].set_color("#333333")
    ax.tick_params(colors="#222222", width=0.8, length=3.2, labelsize=8.2)


def _panel_label(ax: plt.Axes, letter: str, dx: float = -0.10, dy: float = 1.045) -> None:
    ax.text(dx, dy, letter, transform=ax.transAxes, fontsize=12.5, fontweight="bold",
            color="#111111", ha="left", va="bottom", clip_on=False)


def _draw_bezier_ribbon(
    ax: plt.Axes,
    x0: float, x1: float,
    y0_bot: float, y0_top: float,
    y1_bot: float, y1_top: float,
    facecolor: str, edgecolor: str = "#333333", lw: float = 0.55, alpha: float = 0.90,
) -> None:
    xm = 0.5 * (x0 + x1)
    verts = [
        (x0, y0_bot),
        (xm, y0_bot), (xm, y1_bot), (x1, y1_bot),
        (x1, y1_top),
        (xm, y1_top), (xm, y0_top), (x0, y0_top),
        (x0, y0_bot),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4, MplPath.CURVE4, MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    patch = mpatches.PathPatch(
        MplPath(verts, codes), facecolor=facecolor, edgecolor=edgecolor,
        linewidth=lw, alpha=alpha, zorder=2
    )
    ax.add_patch(patch)


def _draw_panel_a(ax: plt.Axes, th: dict) -> None:
    """a: Sankey flow diagram (total 542 -> 4 groups)."""
    ax.set_xlim(-0.22, 1.32)
    ax.set_ylim(-25, 1010)
    ax.axis("off")
    _panel_label(ax, "a", dx=-0.02, dy=1.015)

    # Bottom-to-top order: 组A (180), 组B (184), 组C (120), 其他 (58)
    labels = ["组 A", "组 B", "组 C", "其他"]
    counts = np.array([180, 184, 120, 58], dtype=float)
    total = float(counts.sum())  # 542
    bar_w = 0.085
    x_l, x_r = 0.0, 0.88

    # Left total bar centered vertically
    l_h = 610.0
    l_bot = 155.0
    ax.add_patch(mpatches.Rectangle(
        (x_l, l_bot), bar_w, l_h,
        facecolor=th["total"], edgecolor="#222222", linewidth=0.55, zorder=4
    ))
    ax.text(x_l + bar_w / 2, l_bot + l_h / 2, f"{int(total)}", rotation=90,
            color="#FFFFFF", fontsize=8.8, fontweight="normal", ha="center", va="center", zorder=5)
    ax.text(x_l - 0.085, l_bot + l_h / 2, "多模态基准样本集\n用于状态演化分析", rotation=90,
            color="#1F2937", fontsize=8.0, ha="center", va="center", linespacing=1.28)

    # Right bars spaced out with generous clean gaps
    gaps = [138.0, 130.0, 128.0]
    r_bot_cur = 10.0
    l_cur = l_bot
    for i in range(4):
        seg_h = l_h * (counts[i] / total)
        y0b, y0t = l_cur, l_cur + seg_h
        y1b, y1t = r_bot_cur, r_bot_cur + seg_h

        _draw_bezier_ribbon(
            ax, x_l + bar_w, x_r, y0b, y0t, y1b, y1t,
            facecolor=th["c4_light"][i], edgecolor="#333333", lw=0.55, alpha=0.95
        )
        ax.add_patch(mpatches.Rectangle(
            (x_r, y1b), bar_w, seg_h,
            facecolor=th["c4"][i], edgecolor="#222222", linewidth=0.55, zorder=4
        ))
        ax.text(x_r + bar_w / 2, y1b + seg_h / 2, f"{int(counts[i])}", rotation=90,
                color="#FFFFFF" if i in (0, 2, 3) else "#111111",
                fontsize=6.6 if i == 3 else 7.6, ha="center", va="center", zorder=5)
        ax.text(x_r + bar_w + 0.032, y1b + seg_h / 2, labels[i],
                color="#1F2937", fontsize=8.3, ha="left", va="center")

        l_cur = y0t
        if i < 3:
            r_bot_cur = y1t + gaps[i]


def _draw_panel_b(ax: plt.Axes, th: dict) -> None:
    """b: 100% stacked bar chart (WGD/nWGD -> S1跃迁 / S0稳态)."""
    _clean_axes(ax)
    _panel_label(ax, "b", dx=-0.22, dy=1.015)

    groups = ["组 A", "组 B", "组 C", "其他"]
    n_low = np.array([111, 95, 84, 34], dtype=float)
    n_high = np.array([69, 89, 36, 24], dtype=float)
    totals = n_low + n_high
    p_low = n_low / totals * 100.0
    p_high = n_high / totals * 100.0

    x = np.arange(len(groups))
    bw = 0.72
    ax.bar(x, p_low, width=bw, color=th["c4"], edgecolor="none", zorder=2)
    ax.bar(x, p_high, width=bw, bottom=p_low, color=th["c4_light"], edgecolor="none", zorder=2)

    for i in range(len(groups)):
        ax.text(x[i], p_low[i] * 0.50, f"{int(n_low[i])}\n{p_low[i]:.1f}%",
                ha="center", va="center", fontsize=7.2, color="#111111", linespacing=1.18, zorder=4)
        ax.text(x[i], p_low[i] + p_high[i] * 0.50, f"{int(n_high[i])}\n{p_high[i]:.1f}%",
                ha="center", va="center", fontsize=7.2, color="#111111", linespacing=1.18, zorder=4)

    ax.set_xticks(x)
    ax.set_xticklabels(groups, rotation=42, ha="right", rotation_mode="anchor", fontsize=8.3)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylim(0, 101)
    ax.set_xlim(-0.55, 3.65)
    ax.set_ylabel("占比 (%)", fontsize=8.8, labelpad=4)

    # Compact legend matching original 'a' glyph square markers
    ax.text(1.06, 0.565, "状态分类", transform=ax.transAxes, fontsize=8.2, color="#111111", va="center")
    for idx, (col, txt, yp) in enumerate([("#A0A3A8", "稳态", 0.495), ("#4B4F56", "跃迁", 0.422)]):
        box = mpatches.FancyBboxPatch(
            (1.07, yp - 0.025), 0.11, 0.050, boxstyle="round,pad=0.005,rounding_size=0.01",
            transform=ax.transAxes, facecolor=col, edgecolor="none", clip_on=False
        )
        ax.add_patch(box)
        ax.text(1.125, yp, "a", transform=ax.transAxes, fontsize=7.4, color="#111111",
                ha="center", va="center", clip_on=False)
        ax.text(1.225, yp, txt, transform=ax.transAxes, fontsize=7.8, color="#111111",
                ha="left", va="center", clip_on=False)


def _draw_panel_c(ax: plt.Axes, th: dict) -> None:
    """c: Smooth multi-group KDE density curves with Early/Late transition arrow."""
    _clean_axes(ax)
    _panel_label(ax, "c", dx=-0.10, dy=1.015)

    rng = np.random.default_rng(104)
    # Carefully shaped synthetic samples yielding exact Nature bimodal/skewed KDE profiles
    samples = [
        # 组 A (coral): tall narrow peak ~13%, slight shoulder ~22%
        np.clip(np.concatenate([rng.normal(12.2, 5.8, 220), rng.normal(24.0, 7.5, 90), rng.normal(42.0, 8.5, 22)]), 0, 95),
        # 组 B (cyan): tallest peak ~12%, small bump ~68%
        np.clip(np.concatenate([rng.normal(12.8, 6.2, 230), rng.normal(29.0, 10.0, 85), rng.normal(66.0, 6.0, 18)]), 0, 95),
        # 组 C (teal): broad right-shifted peak ~30%
        np.clip(np.concatenate([rng.normal(29.0, 10.8, 220), rng.normal(49.0, 11.0, 65)]), 0, 95),
        # 其他 (navy): main peak ~17% + distinct secondary peak ~43%
        np.clip(np.concatenate([rng.normal(16.8, 6.5, 190), rng.normal(43.2, 6.6, 85)]), 0, 95),
    ]
    labels = ["组 A", "组 B", "组 C", "其他"]
    xg = np.linspace(0, 100, 320)

    for s, col, lab in zip(samples, th["c4"], labels):
        kde = gaussian_kde(s, bw_method=0.40)
        yg = kde(xg) * 90.0
        ax.plot(xg, yg, color=col, linewidth=1.85, label=lab, solid_capstyle="round")

    ax.set_xlim(-5, 105)
    ax.set_ylim(-0.18, 4.10)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_yticks([0, 1, 2, 3])
    ax.set_ylabel("密度", fontsize=8.8, labelpad=4)
    ax.set_xlabel("归一化状态偏移量 (%)", fontsize=8.5, labelpad=3)

    # Signature horizontal double-headed arrow beneath x-axis label
    ax.annotate(
        "", xy=(-0.02, -0.27), xytext=(0.99, -0.27),
        xycoords="axes fraction", textcoords="axes fraction",
        arrowprops=dict(arrowstyle="<->,head_length=0.35,head_width=0.18", color="#222222", lw=0.85),
        annotation_clip=False,
    )
    ax.text(-0.02, -0.31, "早期跃迁", transform=ax.transAxes, fontsize=7.6, color="#222222", ha="left", va="top")
    ax.text(0.99, -0.31, "晚期跃迁", transform=ax.transAxes, fontsize=7.6, color="#222222", ha="right", va="top")

    # Right compact bar legend
    leg = ax.legend(
        loc="center left", bbox_to_anchor=(1.02, 0.72), frameon=False,
        handlelength=0.75, handleheight=0.9, labelspacing=0.35, fontsize=8.0
    )
    for lh in leg.legend_handles:
        lh.set_linewidth(4.5)


def _draw_panel_d(ax: plt.Axes, th: dict) -> None:
    """d: Grouped boxplot (4 stages x 4 cohorts = 16 boxes) with open circle outliers."""
    _clean_axes(ax)
    _panel_label(ax, "d", dx=-0.12, dy=1.015)

    rng = np.random.default_rng(204)
    stages = ["初始阶段", "中期阶段", "待定阶段", "末期阶段"]
    groups = ["组 A", "组 B", "组 C", "其他"]

    # Approximate (median, iqr_scale, outliers) matching original 01583 Fig 1d
    specs = [
        # 初始阶段
        [(0.11, 0.14, [0.48, 0.56, 0.63, 0.85]),
         (0.06, 0.09, [0.40, 0.45, 0.51, 0.73]),
         (0.24, 0.18, [0.78]),
         (0.10, 0.14, [0.54, 0.69])],
        # 中期阶段
        [(0.13, 0.15, [0.61]),
         (0.05, 0.09, [0.43, 0.67]),
         (0.04, 0.06, [0.22, 0.28]),
         (0.09, 0.14, [0.58, 0.63])],
        # 待定阶段 (tall boxes matching original ~0.36 to ~0.79)
        [(0.52, 0.30, []),
         (0.51, 0.28, []),
         (0.57, 0.32, []),
         (0.53, 0.33, [])],
        # 末期阶段
        [(0.16, 0.15, [0.58, 0.62, 0.70, 0.82]),
         (0.18, 0.16, [0.65, 0.71]),
         (0.04, 0.04, [0.18, 0.23, 0.29, 0.42]),
         (0.12, 0.12, [0.48, 0.67])],
    ]

    offsets = np.array([-0.27, -0.09, 0.09, 0.27])
    box_w = 0.155

    for si, st_spec in enumerate(specs):
        for gi, (med, sc, out_extra) in enumerate(st_spec):
            raw = rng.normal(med, sc * 0.72, 95)
            data = np.clip(raw, 0.005, 0.96)
            if out_extra:
                data = np.concatenate([data, np.array(out_extra)])
            pos = si + offsets[gi]
            ax.boxplot(
                [data], positions=[pos], widths=box_w, patch_artist=True,
                showfliers=True, whis=1.25 if si == 2 else 1.5,
                boxprops=dict(facecolor=th["c4"][gi], edgecolor="#262626", linewidth=0.75),
                medianprops=dict(color="#111111", linewidth=1.25),
                whiskerprops=dict(color="#333333", linewidth=0.75),
                capprops=dict(visible=False),
                flierprops=dict(marker="o", markersize=2.9, markerfacecolor="none",
                                markeredgecolor="#4B5563", markeredgewidth=0.65),
            )

    ax.set_xticks(np.arange(len(stages)))
    ax.set_xticklabels(stages, rotation=32, ha="right", rotation_mode="anchor", fontsize=8.3)
    ax.set_yticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax.set_ylim(-0.03, 1.04)
    ax.set_xlim(-0.55, 3.55)
    ax.set_ylabel("特征贡献占比", fontsize=8.8, labelpad=4)

    # Compact legend matching original boxplot swatches
    handles = [
        mpatches.Patch(facecolor=th["c4"][i], edgecolor="#262626", linewidth=0.75, label=groups[i])
        for i in range(4)
    ]
    ax.legend(
        handles=handles, loc="center left", bbox_to_anchor=(1.02, 0.50),
        frameon=False, handlelength=1.15, handleheight=0.85, labelspacing=0.45, fontsize=8.0
    )


def _draw_panel_e(ax: plt.Axes, th: dict) -> None:
    """e: Bubble volcano / enrichment plot with dual significance thresholds & top legends."""
    _clean_axes(ax)

    # Significance threshold horizontal dashed lines (stop before right text labels)
    ax.plot([-5.95, 5.95], [2.76, 2.76], color=th["thresh_fdr"], linestyle=(0, (5.5, 4.0)), linewidth=1.9, zorder=1)
    ax.plot([-5.95, 5.95], [1.30, 1.30], color=th["thresh_p"], linestyle=(0, (5.5, 4.0)), linewidth=1.9, zorder=1)
    ax.text(6.18, 2.76, "FDR < 0.05", fontsize=7.6, color="#1F2937", ha="left", va="center", clip_on=False)
    ax.text(6.18, 1.30, "P < 0.05", fontsize=7.6, color="#1F2937", ha="left", va="center", clip_on=False)

    # Left (blue, negative) & right (red, positive) bubble coordinates: (x, y, prop)
    neg_pts = [
        (-5.6, 1.67, 0.42), (-1.72, 1.61, 0.36), (-1.78, 0.65, 0.25),
        (-2.50, 0.53, 0.26), (-1.38, 0.26, 0.23), (-0.92, 0.24, 0.24),
        (-0.68, 0.08, 0.22), (-1.15, 0.06, 0.16), (-5.6, 0.30, 0.16),
        (-5.6, 0.10, 0.15), (-5.6, 0.09, 0.09),
    ]
    pos_pts = [
        (5.6, 3.09, 0.58), (5.6, 0.45, 0.38), (5.6, 0.62, 0.12), (5.6, 0.05, 0.09),
        (1.18, 0.28, 0.22), (1.02, 0.27, 0.16), (0.14, 0.19, 0.24),
        (0.25, 0.10, 0.22), (0.08, 0.07, 0.18), (0.94, 0.06, 0.11),
    ]

    for x, y, prop in neg_pts:
        ax.scatter(x, y, s=prop * 250.0, color=th["vol_neg"], edgecolor="#222222", linewidth=0.7, zorder=4)
    for x, y, prop in pos_pts:
        ax.scatter(x, y, s=prop * 250.0, color=th["vol_pos"], edgecolor="#222222", linewidth=0.7, zorder=4)

    # Highlight top-3 significant factor labels (desensitized, STIX mathtext subscripts)
    ax.text(-5.58, 1.82, r"因子 $M_1$", fontsize=8.4, color="#111111", ha="left", va="bottom")
    ax.text(-1.72, 1.76, r"因子 $M_2$", fontsize=8.4, color="#111111", ha="center", va="bottom")
    ax.text(5.26, 3.09, r"因子 $M_3$", fontsize=8.4, color="#111111", ha="right", va="center")

    ax.set_xlim(-5.95, 5.95)
    ax.set_ylim(-0.08, 3.30)
    ax.set_xticks([-5.6, -4, -2, 0, 2, 4, 5.6])
    ax.set_xticklabels(["左侧\n独有", "-4", "-2", "0", "2", "4", "右侧\n独有"], fontsize=7.9)
    ax.set_yticks([0.5, 1.0, 1.5, 2.0, 2.5, 3.0])
    ax.set_xlabel(r"对数比值比 $\log_2[\mathrm{OR}]$", fontsize=8.6, labelpad=4)
    ax.set_ylabel(r"$-\log_{10}[P]$", fontsize=8.8, labelpad=4)

    # Top dual legends aligned neatly above plot frame (well clear of panel c)
    _panel_label(ax, "e", dx=-0.10, dy=1.045)
    ax.text(0.00, 1.21, "早期主导特征比例", transform=ax.transAxes, fontsize=7.8, color="#1F2937", ha="left")
    props_leg = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]
    xs_leg = np.linspace(0.035, 0.375, len(props_leg))
    for xl, p in zip(xs_leg, props_leg):
        ax.scatter([xl], [1.135], s=p * 240.0, transform=ax.transAxes,
                   color="#CBD5E1", edgecolor="#222222", linewidth=0.65, clip_on=False)
        ax.text(xl, 1.072, f"{p:.1f}", transform=ax.transAxes, fontsize=7.2,
                color="#222222", ha="center", va="top", clip_on=False)

    ax.text(0.55, 1.21, "显著富集方向", transform=ax.transAxes, fontsize=7.8, color="#1F2937", ha="left")
    ax.scatter([0.575], [1.13], s=38, transform=ax.transAxes, color=th["vol_neg"],
               edgecolor="#222222", linewidth=0.65, clip_on=False)
    ax.text(0.608, 1.13, "负向组", transform=ax.transAxes, fontsize=7.6, color="#1F2937",
            ha="left", va="center", clip_on=False)
    ax.scatter([0.750], [1.13], s=38, transform=ax.transAxes, color=th["vol_pos"],
               edgecolor="#222222", linewidth=0.65, clip_on=False)
    ax.text(0.783, 1.13, "正向组", transform=ax.transAxes, fontsize=7.6, color="#1F2937",
            ha="left", va="center", clip_on=False)


def _draw_panel_f(ax: plt.Axes, fig: plt.Figure, th: dict) -> None:
    """f: Log-scale jittered strip + boxplot across 16 channels with bottom significance bar & legends."""
    _clean_axes(ax)
    _panel_label(ax, "f", dx=-0.13, dy=1.015)

    rng = np.random.default_rng(304)
    channels = [f"C{i:02d}" for i in range(1, 17)]
    # Log10 FC medians gently rising from left to right (matching original SBS22a..SBS17b progression)
    meds_log = np.array([
        -0.18, -0.11, -0.11, -0.04, -0.01, 0.00, 0.00, 0.00,
        0.01, 0.02, 0.04, 0.04, 0.08, 0.12, 0.18, 0.28,
    ])
    spreads = np.array([
        0.22, 0.16, 0.16, 0.08, 0.15, 0.07, 0.08, 0.11,
        0.05, 0.16, 0.07, 0.05, 0.18, 0.18, 0.17, 0.29,
    ])
    counts = np.array([28, 86, 52, 24, 155, 22, 26, 62, 16, 86, 20, 22, 118, 84, 18, 18])
    # Significance strip (-log10 P values; NaN => P > 0.05 gray)
    sig_vals = np.array([
        3.5, 10.2, 3.8, np.nan, np.nan, np.nan, np.nan, np.nan,
        np.nan, np.nan, np.nan, np.nan, 3.3, 3.7, np.nan, 2.2,
    ])

    ax.axhline(1.0, color="#64748B", linestyle=":", linewidth=0.75, zorder=1)

    for i in range(len(channels)):
        vals_log = rng.normal(meds_log[i], spreads[i], counts[i])
        vals = np.clip(10.0 ** vals_log, 10.0 ** -0.78, 10.0 ** 1.05)
        jitter = rng.uniform(-0.23, 0.23, counts[i])
        sizes = rng.uniform(4.5, 16.0, counts[i])
        ax.scatter(
            i + jitter, vals, s=sizes, color=th["sig_colors"][i],
            edgecolor="none", alpha=0.80, zorder=2
        )
        ax.boxplot(
            [vals], positions=[i], widths=0.58, patch_artist=True, showfliers=False,
            boxprops=dict(facecolor=(1.0, 1.0, 1.0, 0.38), edgecolor="#1F2937", linewidth=0.72),
            medianprops=dict(color="#111111", linewidth=1.25),
            whiskerprops=dict(color="#1F2937", linewidth=0.68),
            capprops=dict(visible=False),
            zorder=4,
        )

    ax.set_yscale("log")
    ax.set_ylim(10.0 ** -1.04, 10.0 ** 1.18)
    ax.set_xlim(-0.68, 15.68)
    ax.set_yticks([10.0 ** -0.5, 1.0, 10.0 ** 0.5, 10.0 ** 1.0])
    ax.set_yticklabels([r"$10^{-0.5}$", "1.0", r"$10^{0.5}$", r"$10^{1}$"], fontsize=8.1)
    ax.set_xticks(np.arange(len(channels)))
    ax.set_xticklabels(channels, rotation=52, ha="right", rotation_mode="anchor", fontsize=7.6)
    ax.set_ylabel("FC (末态/初态)", fontsize=8.8, labelpad=4)

    # Bottom significance color strip neatly embedded above x-axis bottom
    norm = mcolors.Normalize(vmin=1.5, vmax=10.5)
    y_strip = 10.0 ** -0.94
    h_strip = 10.0 ** -0.84 - y_strip
    for i, sv in enumerate(sig_vals):
        col = th["gray_bar"] if np.isnan(sv) else th["sig_cmap"](norm(sv))
        ax.add_patch(mpatches.Rectangle(
            (i - 0.5, y_strip), 1.0, h_strip, facecolor=col, edgecolor="none", zorder=3
        ))

    # Vertical opposing transition arrows beside right edge
    ax.annotate(
        "", xy=(1.032, 0.96), xytext=(1.032, 0.48),
        xycoords="axes fraction", textcoords="axes fraction",
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color=th["arrow_up"], lw=1.0),
        annotation_clip=False,
    )
    ax.text(1.072, 0.72, "初态 < 末态", transform=ax.transAxes, rotation=90,
            fontsize=7.6, color="#1F2937", ha="center", va="center")

    ax.annotate(
        "", xy=(1.032, 0.00), xytext=(1.032, 0.46),
        xycoords="axes fraction", textcoords="axes fraction",
        arrowprops=dict(arrowstyle="-|>,head_length=0.35,head_width=0.18", color=th["arrow_dn"], lw=1.0),
        annotation_clip=False,
    )
    ax.text(1.072, 0.23, "初态 > 末态", transform=ax.transAxes, rotation=90,
            fontsize=7.6, color="#1F2937", ha="center", va="center")

    # Right legends: dot-size legend + vertical colorbar + P > 0.05 gray swatch
    ax.text(1.148, 0.865, "状态比值", transform=ax.transAxes, fontsize=8.0, color="#1F2937", ha="left")
    for k, val in enumerate([0.2, 0.4, 0.6, 0.8]):
        yp = 0.805 - k * 0.055
        ax.scatter([1.162], [yp], s=val * 42.0, transform=ax.transAxes, color="#111111", clip_on=False)
        ax.text(1.198, yp, f"{val:.1f}", transform=ax.transAxes, fontsize=7.6, color="#1F2937",
                ha="left", va="center", clip_on=False)

    # Small vertical colorbar for -log10[P]
    pos = ax.get_position()
    cax = fig.add_axes([pos.x1 + 0.054, pos.y0 + pos.height * 0.12, 0.0095, pos.height * 0.27])
    sm = plt.cm.ScalarMappable(cmap=th["sig_cmap"], norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax)
    cb.outline.set_visible(False)
    cb.set_ticks([2, 4, 6, 8, 10])
    cb.ax.tick_params(labelsize=7.4, length=2.0, width=0.6)
    cb.ax.set_title(r"$-\log_{10}[P]$", fontsize=7.8, loc="left", pad=4)

    ax.add_patch(mpatches.Rectangle(
        (1.148, 0.045), 0.028, 0.020, transform=ax.transAxes,
        facecolor=th["gray_bar"], edgecolor="none", clip_on=False
    ))
    ax.text(1.192, 0.055, "P > 0.05", transform=ax.transAxes, fontsize=7.6,
            color="#1F2937", ha="left", va="center", clip_on=False)


def main() -> None:
    th = _resolve_theme()
    # Original dimensions: 2098 x 2451 (aspect ratio = 0.856)
    fig = plt.figure(figsize=(10.6, 12.38), facecolor="#FFFFFF")

    # Independent sub-grids calibrated carefully to match 01583_nature_Fig1.png proportions
    gs_top = GridSpec(
        1, 3, figure=fig,
        width_ratios=[1.12, 0.62, 1.12],
        left=0.055, right=0.925, top=0.968, bottom=0.768,
        wspace=0.44,
    )
    gs_mid = GridSpec(
        1, 2, figure=fig,
        width_ratios=[0.95, 1.16],
        left=0.065, right=0.895, top=0.618, bottom=0.372,
        wspace=0.36,
    )
    gs_bot = GridSpec(
        1, 1, figure=fig,
        left=0.065, right=0.402, top=0.288, bottom=0.052,
    )

    ax_a = fig.add_subplot(gs_top[0])
    ax_b = fig.add_subplot(gs_top[1])
    ax_c = fig.add_subplot(gs_top[2])
    ax_d = fig.add_subplot(gs_mid[0])
    ax_e = fig.add_subplot(gs_mid[1])
    ax_f = fig.add_subplot(gs_bot[0])

    _draw_panel_a(ax_a, th)
    _draw_panel_b(ax_b, th)
    _draw_panel_c(ax_c, th)
    _draw_panel_d(ax_d, th)
    _draw_panel_e(ax_e, th)
    _draw_panel_f(ax_f, fig, th)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00104.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
