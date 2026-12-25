import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
import numpy as np
from scipy.stats import gaussian_kde

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_theme = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if use_theme:
        pal = get_palette("auto")
        while len(pal) < 6:
            pal = list(pal) + list(pal)
        c_no = pal[0]
        c_yes = pal[1]
        c_no_edge = pal[0]
        c_yes_edge = pal[1]
        c_no_violin = pal[0]
        c_yes_violin = pal[1]
        c_bar = pal[1]
        c_neg = pal[0]
        c_pos = pal[1]
        c_ns = "#B8BFC7"
    else:
        c_no = "#2171B5"
        c_yes = "#B02033"
        c_no_edge = "#174B78"
        c_yes_edge = "#6B111D"
        c_no_violin = "#588CC2"
        c_yes_violin = "#C35061"
        c_bar = "#C04156"
        c_neg = "#1A3BFF"
        c_pos = "#CC1E2E"
        c_ns = "#A6A6A6"

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "ref_prev",
            [(0.0, "#E98014"), (0.38, "#C67C6B"), (0.72, "#8F779B"), (1.0, "#5F63A6")],
        )

    return {
        "c_no": c_no,
        "c_yes": c_yes,
        "c_no_edge": c_no_edge,
        "c_yes_edge": c_yes_edge,
        "c_no_violin": c_no_violin,
        "c_yes_violin": c_yes_violin,
        "c_bar": c_bar,
        "c_neg": c_neg,
        "c_pos": c_pos,
        "c_ns": c_ns,
        "cmap": cmap,
        "use_theme": use_theme,
    }


def _style_bw_axis(ax, show_grid=True, major_color="#EAEAEA", minor_color="#F4F4F4", lw=0.85):
    ax.set_facecolor("#FFFFFF")
    for sp in ax.spines.values():
        sp.set_color("#333333")
        sp.set_linewidth(lw)
    ax.tick_params(axis="both", which="major", colors="#333333", width=0.8, length=3.5, labelsize=8.5)
    if show_grid:
        ax.set_axisbelow(True)
        ax.grid(True, which="major", color=major_color, linewidth=0.75, linestyle="-")
        ax.grid(True, which="minor", color=minor_color, linewidth=0.45, linestyle="-")


def _draw_conf_ellipse(ax, x, y, n_std=2.15, edgecolor="#000000", lw=2.0, zorder=3):
    pts = np.column_stack([x, y])
    mean = pts.mean(axis=0)
    cov = np.cov(pts, rowvar=False)
    vals, vecs = np.linalg.eigh(cov)
    order = vals.argsort()[::-1]
    vals, vecs = vals[order], vecs[:, order]
    theta = np.degrees(np.arctan2(*vecs[:, 0][::-1]))
    width, height = 2.0 * n_std * np.sqrt(np.maximum(vals, 1e-6))
    ell = mpatches.Ellipse(
        xy=mean,
        width=width,
        height=height,
        angle=theta,
        facecolor="none",
        edgecolor=edgecolor,
        linewidth=lw,
        zorder=zorder,
    )
    ax.add_patch(ell)


def _draw_violin_box(ax, x_pos, data, fill_color, box_color, edge_color, alpha=0.85):
    d = np.asarray(data, dtype=float)
    kde = gaussian_kde(d, bw_method=0.35)
    y_grid = np.linspace(d.min() - 0.08, d.max() + 0.08, 220)
    dens = kde(y_grid)
    dens = dens / dens.max() * 0.41

    ax.fill_betweenx(
        y_grid,
        x_pos - dens,
        x_pos + dens,
        facecolor=fill_color,
        edgecolor=edge_color,
        linewidth=0.65,
        alpha=alpha,
        zorder=2,
    )

    q1, med, q3 = np.percentile(d, [25, 50, 75])
    iqr = q3 - q1
    w_lo = d[d >= q1 - 1.5 * iqr].min()
    w_hi = d[d <= q3 + 1.5 * iqr].max()
    outliers = d[(d < w_lo) | (d > w_hi)]

    box_w = 0.24
    # Whiskers
    ax.plot([x_pos, x_pos], [w_lo, q1], color="#262626", linewidth=1.05, zorder=3)
    ax.plot([x_pos, x_pos], [q3, w_hi], color="#262626", linewidth=1.05, zorder=3)
    # Box
    rect = mpatches.Rectangle(
        (x_pos - box_w / 2.0, q1),
        box_w,
        iqr,
        facecolor=box_color,
        edgecolor="#222222",
        linewidth=1.1,
        zorder=4,
    )
    ax.add_patch(rect)
    # Median line
    ax.plot(
        [x_pos - box_w / 2.0, x_pos + box_w / 2.0],
        [med, med],
        color="#1A1A1A",
        linewidth=2.0,
        solid_capstyle="butt",
        zorder=5,
    )
    # Outliers
    if len(outliers):
        ax.scatter(
            np.full_like(outliers, x_pos),
            outliers,
            s=4.5,
            facecolor="#222222",
            edgecolor="none",
            alpha=0.8,
            zorder=5,
        )


def build_figure(out_png: Path):
    rng = np.random.default_rng(202604)
    col = _resolve_colors()

    fig = plt.figure(figsize=(16.0, 9.84), facecolor="#FFFFFF")

    # =========================================================================
    # Panel A: PLS-DA scatter + 95% ellipses
    # =========================================================================
    ax_a = fig.add_axes([0.045, 0.568, 0.236, 0.365])
    _style_bw_axis(ax_a, show_grid=True)

    # Generate "No" group (blue, tight vertical cloud + a few lower outliers)
    cov_no = np.array([[2.3, 1.1], [1.1, 13.5]])
    pts_no = rng.multivariate_normal([0.85, -0.9], cov_no, size=98)
    no_core_extra = rng.multivariate_normal([0.4, -0.3], [[2.0, 0.0], [0.0, 5.2]], size=32)
    no_outliers = np.array([
        [-5.2, -16.0], [-4.4, -17.2], [-1.3, -16.8], [2.1, -16.6],
        [1.8, -10.2], [4.0, -9.8], [0.2, -13.1], [-0.5, -14.2],
    ])
    pts_no = np.vstack([pts_no, no_core_extra, no_outliers])

    # Generate "Yes" group (red, wider horizontal cloud + left tail)
    cov_yes = np.array([[10.5, -1.8], [-1.8, 9.2]])
    pts_yes = rng.multivariate_normal([-2.4, 2.2], cov_yes, size=82)
    yes_tail = np.array([
        [-20.6, -7.2], [-17.2, -6.5], [-18.9, -3.5], [-16.9, 1.4], [-17.0, 0.8],
        [-16.2, -0.3], [-12.1, 2.2], [-11.5, 0.5], [-10.7, -0.8], [-8.8, 12.1],
        [-10.2, 6.4], [-7.5, 4.9], [-6.2, 8.7], [-5.4, 7.6], [-4.7, 9.2],
        [4.8, -3.0], [2.2, 6.4], [-1.8, 5.0], [-7.0, -1.2], [-9.2, 0.2],
    ])
    pts_yes = np.vstack([pts_yes, yes_tail])

    # Draw core ellipses (trimmed slight extreme outliers so ellipse shape matches reference)
    no_ell_mask = (pts_no[:, 1] > -12.0) & (pts_no[:, 0] > -4.0)
    yes_ell_mask = (pts_yes[:, 0] > -12.0) & (pts_yes[:, 1] < 9.5)
    _draw_conf_ellipse(ax_a, pts_no[no_ell_mask, 0], pts_no[no_ell_mask, 1], n_std=2.05, edgecolor=col["c_no"], lw=2.1, zorder=4)
    _draw_conf_ellipse(ax_a, pts_yes[yes_ell_mask, 0], pts_yes[yes_ell_mask, 1], n_std=2.45, edgecolor=col["c_yes"], lw=2.1, zorder=4)

    ax_a.scatter(
        pts_yes[:, 0], pts_yes[:, 1],
        s=58, facecolor=col["c_yes"], edgecolor=col["c_yes_edge"], linewidth=0.45, alpha=0.92, zorder=3,
    )
    ax_a.scatter(
        pts_no[:, 0], pts_no[:, 1],
        s=58, facecolor=col["c_no"], edgecolor=col["c_no_edge"], linewidth=0.45, alpha=0.90, zorder=2.5,
    )

    ax_a.set_xlim(-22.2, 10.6)
    ax_a.set_ylim(-25.0, 17.5)
    ax_a.set_xticks([-20, -10, 0, 10])
    ax_a.set_yticks([-20, -10, 0, 10])
    ax_a.set_xlabel("判别分量 1 (3.3%)", fontsize=10.5, labelpad=4, color="#1A1A1A")
    ax_a.set_ylabel("判别分量 2 (3.1%)", fontsize=10.5, labelpad=4, color="#1A1A1A")
    ax_a.set_title("不同工况下系统特征的PLS判别分析", fontsize=11.0, pad=8, color="#1A1A1A")

    leg_a_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["c_no"],
               markeredgecolor=col["c_no_edge"], markeredgewidth=0.8, markersize=6.8, label="否"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["c_yes"],
               markeredgecolor=col["c_yes_edge"], markeredgewidth=0.8, markersize=6.8, label="是"),
    ]
    leg_a = ax_a.legend(
        handles=leg_a_handles,
        title="目标状态",
        loc="center left",
        bbox_to_anchor=(1.03, 0.56),
        frameon=False,
        fontsize=9.5,
        title_fontsize=10.5,
        handletextpad=0.6,
        labelspacing=0.65,
    )
    leg_a._legend_box.align = "left"

    # =========================================================================
    # Panel B: Shannon entropy violin + boxplot + grey facet strip
    # =========================================================================
    ax_b = fig.add_axes([0.398, 0.568, 0.144, 0.326])
    _style_bw_axis(ax_b, show_grid=True)

    # Facet strip directly above ax_b
    strip_b = fig.add_axes([0.398, 0.894, 0.144, 0.039])
    strip_b.set_facecolor("#DADADA")
    for sp in strip_b.spines.values():
        sp.set_color("#333333")
        sp.set_linewidth(0.85)
    strip_b.set_xticks([])
    strip_b.set_yticks([])
    strip_b.text(0.5, 0.5, "香农熵", ha="center", va="center", fontsize=10.2, color="#1A1A1A")

    # Realistic skewed distributions matching reference medians & tails
    no_core = rng.normal(3.43, 0.25, size=180)
    no_tail = rng.normal(2.90, 0.28, size=32)
    no_low = np.array([1.88, 2.49, 2.58, 2.66, 2.71, 4.02])
    vals_no = np.concatenate([no_core, no_tail, no_low])

    yes_core = rng.normal(3.52, 0.26, size=165)
    yes_tail = rng.normal(2.98, 0.30, size=26)
    yes_low = np.array([2.06, 2.15, 2.26, 2.42, 2.52, 2.59, 4.09])
    vals_yes = np.concatenate([yes_core, yes_tail, yes_low])

    _draw_violin_box(ax_b, 0.0, vals_no, col["c_no_violin"], col["c_no"], col["c_no_edge"], alpha=0.84)
    _draw_violin_box(ax_b, 1.0, vals_yes, col["c_yes_violin"], col["c_yes"], col["c_yes_edge"], alpha=0.84)

    ax_b.text(0.5, 4.22, "秩和检验, p = 0.034", ha="center", va="center", fontsize=9.6, color="#1A1A1A")
    ax_b.set_xlim(-0.62, 1.62)
    ax_b.set_ylim(1.52, 4.46)
    ax_b.set_xticks([0.0, 1.0])
    ax_b.set_xticklabels(["", ""])
    ax_b.set_yticks([2.0, 2.5, 3.0, 3.5, 4.0])
    ax_b.set_ylabel("指标得分", fontsize=10.5, labelpad=4, color="#1A1A1A")

    # Custom legend box icons resembling ggplot2 violin/box glyph
    leg_b_handles = [
        mpatches.Patch(facecolor=col["c_no"], edgecolor="#222222", linewidth=0.9, label="否"),
        mpatches.Patch(facecolor=col["c_yes"], edgecolor="#222222", linewidth=0.9, label="是"),
    ]
    leg_b = ax_b.legend(
        handles=leg_b_handles,
        title="目标状态",
        loc="center left",
        bbox_to_anchor=(1.06, 0.25),
        frameon=False,
        fontsize=9.5,
        title_fontsize=10.5,
        handlelength=1.35,
        handleheight=1.25,
        labelspacing=0.70,
    )
    leg_b._legend_box.align = "left"

    # =========================================================================
    # Panel C: Top 30 features contributing change to Shannon entropy
    # =========================================================================
    ax_c = fig.add_axes([0.805, 0.548, 0.180, 0.386])
    _style_bw_axis(ax_c, show_grid=True)
    ax_c.grid(axis="y", color="#F0F0F0", linewidth=0.55)
    ax_c.grid(axis="x", color="#E5E5E5", linewidth=0.75)

    features_c = [
        ("F01_主频谐波峰值", 0.0128),
        ("F02_宽带能量包络谱", 0.0124),
        ("F03_稳态频段偏移", 0.0083),
        ("F04_低频漂移分量", 0.0066),
        ("F05_二阶模态阻尼比", 0.0059),
        ("F06_相位锁定指数", 0.0055),
        ("F07_瞬态冲击峭度", 0.0038),
        ("F08_子带熵值均值", 0.0036),
        ("F09_互相关时延峰", 0.0034),
        ("F10_高频噪声基底", 0.0030),
        ("F11_簇群中心距离_S1", 0.0029),
        ("F12_边缘节点度分布", 0.0028),
        ("F13_非线性耦合项_G02", 0.0025),
        ("F14_未归类背景分量_B68", 0.0024),
        ("F15_残差方差比值", 0.0022),
        ("F16_周期波动幅值", 0.0021),
        ("F17_局域梯度峰值", 0.0020),
        ("F18_对称性破缺指数", 0.0020),
        ("F19_多尺度排列熵", 0.0019),
        ("F20_阶跃响应超调", 0.0019),
        ("F21_子模块汇聚系数_G65", 0.0018),
        ("F22_稀疏重构误差_S71", 0.0018),
        ("F23_谱质心漂移量", 0.0017),
        ("F24_过零率波动度", 0.0017),
        ("F25_异常簇群指标_215", 0.0016),
        ("F26_中频增益系数_G52", 0.0016),
        ("F27_时频脊线斜率", 0.0016),
        ("F28_边界衰减速率_221", 0.0015),
        ("F29_脉冲宽度中位", 0.0015),
        ("F30_包络调制深度", 0.0015),
    ]
    labels_c = [f[0] for f in features_c][::-1]
    vals_c = np.array([f[1] for f in features_c][::-1])
    y_pos = np.arange(len(labels_c))

    ax_c.barh(y_pos, vals_c, height=0.80, color=col["c_bar"], edgecolor="none", alpha=0.95, zorder=3)
    ax_c.set_yticks(y_pos)
    ax_c.set_yticklabels(labels_c, fontsize=7.9, color="#2E2E2E")
    ax_c.set_ylim(-0.7, len(labels_c) - 0.3)
    ax_c.set_xlim(0.0, 0.0135)
    ax_c.set_xticks([0.000, 0.005, 0.010])
    ax_c.set_xticklabels(["0.000", "0.005", "0.010"], fontsize=8.2)
    ax_c.set_title("香农熵变化贡献前30项特征", fontsize=10.8, pad=8, color="#1A1A1A")
    ax_c.tick_params(axis="y", length=2.5, width=0.65, pad=3)

    # =========================================================================
    # Panel D: Volcano plot
    # =========================================================================
    ax_d = fig.add_axes([0.045, 0.062, 0.236, 0.358])
    _style_bw_axis(ax_d, show_grid=True)

    # Construct realistic V-funnel background non-significant points
    ns_x_r = rng.exponential(0.095, size=140)
    ns_x_r = np.clip(ns_x_r, 0.003, 0.34)
    ns_y_r = 2.65 * ns_x_r + rng.normal(0.04, 0.09, size=140)
    ns_y_r = np.clip(ns_y_r, 0.02, 1.02)

    ns_x_l = -rng.exponential(0.055, size=72)
    ns_x_l = np.clip(ns_x_l, -0.185, -0.003)
    ns_y_l = -3.8 * ns_x_l + rng.normal(0.02, 0.09, size=72)
    ns_y_l = np.clip(ns_y_l, 0.02, 0.98)

    # Extra scatter near upper right margin (non-sig grey) matching reference
    ns_extra_x = np.array([0.32, 0.30, 0.27, 0.24, 0.19, 0.16, 0.11, -0.14, -0.11, 0.08, 0.22, 0.33])
    ns_extra_y = np.array([0.72, 0.89, 0.78, 0.94, 0.86, 0.93, 0.88, 0.84, 0.56, 0.71, 0.75, 0.91])
    ns_x = np.concatenate([ns_x_r, ns_x_l, ns_extra_x])
    ns_y = np.concatenate([ns_y_r, ns_y_l, ns_extra_y])

    ax_d.axvline(0.0, color="#999999", linestyle="--", linewidth=1.05, zorder=1.5)
    ax_d.scatter(ns_x, ns_y, s=14, facecolor=col["c_ns"], edgecolor="none", alpha=0.88, zorder=2)

    # Significant points (1 neg, 10 pos) with hand-tuned non-overlapping label positions
    sig_pts = [
        # (name, x, y, sign, tx, ty, ha, va, use_arrow)
        ("特征_N01_稳态基线", -0.090, 1.32, -1, -0.096, 1.24, "center", "top", False),
        ("特征_P01_高频簇278", 0.326, 1.88, 1, 0.312, 1.88, "right", "center", False),
        ("特征_P02_脉冲中位", 0.352, 1.72, 1, 0.338, 1.73, "right", "center", False),
        ("特征_P03_阻尼偏移", 0.284, 1.48, 1, 0.268, 1.60, "right", "center", True),
        ("特征_P04_耦合簇857", 0.299, 1.38, 1, 0.280, 1.46, "right", "center", True),
        ("特征_P05_异常指标215", 0.310, 1.32, 1, 0.295, 1.33, "right", "center", True),
        ("特征_P06_模态谐波", 0.178, 1.25, 1, 0.194, 1.17, "left", "center", True),
        ("特征_P07_边际衰减", 0.146, 1.24, 1, 0.130, 1.20, "right", "center", True),
        ("特征_P08_谱峰偏移", 0.044, 1.11, 1, 0.062, 1.07, "left", "center", True),
        ("特征_P09_共振基准", 0.025, 1.09, 1, 0.008, 0.99, "right", "top", True),
        ("特征_P10_子模块508", 0.270, 1.06, 1, 0.275, 0.96, "center", "top", False),
    ]

    for name, x, y, sgn, tx, ty, ha, va, arr in sig_pts:
        pc = col["c_neg"] if sgn < 0 else col["c_pos"]
        ax_d.scatter([x], [y], s=22, facecolor=pc, edgecolor="none", zorder=4)
        if arr:
            ax_d.plot([x, tx], [y, ty], color=pc, linewidth=0.72, zorder=3.5)
        ax_d.text(tx, ty, name, ha=ha, va=va, fontsize=6.6, color=pc, zorder=5)

    ax_d.set_xlim(-0.20, 0.382)
    ax_d.set_ylim(-0.04, 1.97)
    ax_d.set_xticks([-0.1, 0.0, 0.1, 0.2, 0.3])
    ax_d.set_yticks([0.0, 0.5, 1.0, 1.5])
    ax_d.set_xlabel("效应量 (估计值)", fontsize=10.5, labelpad=4, color="#1A1A1A")
    ax_d.set_ylabel(r"$-\log_{10}(p_{\mathrm{adj}})$", fontsize=10.5, labelpad=4, color="#1A1A1A")
    ax_d.set_title("与目标状态相关的系统特征", fontsize=10.6, pad=8, color="#1A1A1A", loc="left")

    leg_d_handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["c_ns"], markersize=5.5, label="不显著"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["c_neg"], markersize=5.5, label="显著负向"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=col["c_pos"], markersize=5.5, label="显著正向"),
    ]
    leg_d = ax_d.legend(
        handles=leg_d_handles,
        loc="center left",
        bbox_to_anchor=(1.03, 0.56),
        frameon=False,
        fontsize=8.6,
        handletextpad=0.45,
        labelspacing=0.8,
    )

    # =========================================================================
    # Panel E: Prevalence vs Relative Abundance (log10-scale) bubble plot
    # =========================================================================
    ax_e = fig.add_axes([0.466, 0.062, 0.244, 0.358])
    _style_bw_axis(ax_e, show_grid=True)

    cmap = col["cmap"]
    norm = Normalize(vmin=0.10, vmax=1.00)

    # (name, log10_abund, prevalence, mean_abund, tx, ty, ha, va)
    bubbles = [
        ("特征_N01_稳态基线", -1.24, 1.00, 0.052, -1.50, 1.00, "right", "center"),
        ("特征_P05_异常指标215", -1.32, 0.96, 0.011, -1.40, 0.915, "right", "center"),
        ("特征_P09_共振基准", -3.88, 1.00, 0.004, -3.96, 1.00, "right", "center"),
        ("特征_P04_耦合簇857", -3.52, 0.79, 0.006, -3.60, 0.815, "center", "bottom"),
        ("特征_P06_模态谐波", -3.48, 0.77, 0.005, -3.38, 0.755, "left", "center"),
        ("特征_P08_谱峰偏移", -3.30, 0.72, 0.005, -3.38, 0.695, "center", "top"),
        ("特征_P02_脉冲中位", -3.62, 0.59, 0.005, -3.62, 0.618, "center", "bottom"),
        ("特征_P01_高频簇278", -4.10, 0.35, 0.005, -4.10, 0.375, "center", "bottom"),
        ("特征_P10_子模块508", -3.42, 0.27, 0.006, -3.42, 0.295, "center", "bottom"),
        ("特征_P03_阻尼偏移", -4.04, 0.26, 0.006, -4.04, 0.232, "center", "top"),
        ("特征_P07_边际衰减", -5.18, 0.12, 0.005, -5.06, 0.12, "left", "center"),
    ]

    # Map mean_abund (0.004 to 0.052) -> marker area
    def _size_map(v):
        return 18.0 + (v / 0.052) * 340.0

    for name, lx, prev, mab, tx, ty, ha, va in bubbles:
        cc = cmap(norm(prev))
        ax_e.scatter(
            [lx], [prev],
            s=_size_map(mab),
            facecolor=cc,
            edgecolor="#FFFFFF" if mab > 0.02 else "none",
            linewidth=0.5,
            alpha=0.88,
            zorder=4,
        )
        # Keep label readable on white bg while matching prevalence colormap
        ax_e.text(tx, ty, name, ha=ha, va=va, fontsize=8.0, color=cc, zorder=5)

    ax_e.set_xlim(-5.38, -1.02)
    ax_e.set_ylim(0.075, 1.05)
    ax_e.set_xticks([-5, -4, -3, -2])
    ax_e.set_yticks([0.25, 0.50, 0.75, 1.00])
    ax_e.set_xlabel(r"相对丰度（$\log_{10}$ 尺度）", fontsize=10.5, labelpad=4, color="#1A1A1A")
    ax_e.set_ylabel("出现频率", fontsize=10.5, labelpad=4, color="#1A1A1A")
    ax_e.set_title("目标状态相关特征分布", fontsize=12.6, pad=8, color="#1A1A1A", loc="left")

    # Size legend next to Panel E (upper)
    size_vals = [0.01, 0.02, 0.03, 0.04, 0.05]
    size_handles = [
        Line2D(
            [0], [0],
            marker="o",
            color="none",
            markerfacecolor="#2B2B2B",
            markeredgecolor="none",
            markersize=np.sqrt(_size_map(sv)),
            label=f"{sv:.2f}",
        )
        for sv in size_vals
    ]
    leg_e = ax_e.legend(
        handles=size_handles,
        title="平均相对丰度",
        loc="upper left",
        bbox_to_anchor=(1.04, 1.01),
        frameon=False,
        fontsize=9.4,
        title_fontsize=11.0,
        handletextpad=0.9,
        labelspacing=0.95,
        borderpad=0.2,
    )
    leg_e._legend_box.align = "left"

    # Colorbar next to Panel E (lower)
    cax = fig.add_axes([0.728, 0.062, 0.018, 0.158])
    sm = matplotlib.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.outline.set_linewidth(0.0)
    cb.set_ticks([0.25, 0.50, 0.75, 1.00])
    cb.set_ticklabels(["0.25", "0.50", "0.75", "1.00"])
    cb.ax.tick_params(labelsize=9.2, colors="#222222", length=3.0, width=0.6)
    cax.text(0.0, 1.12, "出现频率", ha="left", va="bottom", fontsize=11.0, color="#1A1A1A", transform=cax.transAxes)

    # =========================================================================
    # Panel Letters A–E
    # =========================================================================
    panel_labels = [
        ("A", 0.008, 0.968),
        ("B", 0.352, 0.968),
        ("C", 0.658, 0.968),
        ("D", 0.008, 0.440),
        ("E", 0.415, 0.440),
    ]
    for txt, px, py in panel_labels:
        fig.text(px, py, txt, fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
