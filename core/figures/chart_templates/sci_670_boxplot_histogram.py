# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import pearsonr, spearmanr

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


def _resolve_colors():
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        c_orange = pal[0]
        c_blue = pal[1] if len(pal) > 1 else "#2480B8"
        c_orange_edge = pal[0]
        c_blue_edge = c_blue
        if cmap_name:
            cmap = plt.get_cmap(cmap_name)
        else:
            cmap = LinearSegmentedColormap.from_list("pal_cmap", list(pal[: min(len(pal), 5)]))
        c_bg = "#C8C8C8"
        c_hi = pal[2] if len(pal) > 2 else "#111111"
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        c_orange = cmap(0.78)
        c_blue = cmap(0.22)
        c_orange_edge = cmap(0.90)
        c_blue_edge = cmap(0.10)
        c_bg = "#C2C2C2"
        c_hi = "#111111"
    else:
        c_orange = "#EF8F53"
        c_orange_edge = "#D96626"
        c_blue = "#1C82C4"
        c_blue_edge = "#115E96"
        cmap = plt.get_cmap("viridis")
        c_bg = "#B8B8B8"
        c_hi = "#0A0A0A"

    return {
        "orange": c_orange,
        "orange_edge": c_orange_edge,
        "blue": c_blue,
        "blue_edge": c_blue_edge,
        "hist_blue": "#5B97C7" if not (has_pal or cmap_name) else c_blue,
        "hist_blue_edge": "#1A6BA8" if not (has_pal or cmap_name) else c_blue_edge,
        "box_blue": "#4689C1" if not (has_pal or cmap_name) else c_blue,
        "box_orange": "#EE8A44" if not (has_pal or cmap_name) else c_orange,
        "cmap": cmap,
        "bg_pts": c_bg,
        "hi_pts": c_hi,
    }


def _style_panel(ax, hide_top_right=True):
    if hide_top_right:
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(axis="both", which="major", labelsize=9.5, length=3.8, width=0.9, colors="#222222")


def _generate_data(seed=42):
    rng = np.random.default_rng(seed)

    # Panel A: Contextual similarity distribution (slightly right-skewed, sigma ~ 0.1)
    n_a = 18000
    a_core = rng.normal(0.015, 0.088, int(n_a * 0.86))
    a_pos = rng.gamma(shape=2.6, scale=0.065, size=int(n_a * 0.11)) - 0.02
    a_neg = rng.normal(-0.08, 0.065, n_a - len(a_core) - len(a_pos))
    sim_hist = np.clip(np.concatenate([a_core, a_pos, a_neg]), -0.35, 0.88)

    # Panel B: Coexpression / Co-variation distribution (sharp peak at 0, sigma ~ 0.044)
    n_b = 22000
    b_core = rng.normal(0.002, 0.0115, int(n_b * 0.72))
    b_mid = rng.normal(0.015, 0.038, int(n_b * 0.21))
    b_tail = rng.normal(0.04, 0.145, n_b - len(b_core) - len(b_mid))
    coex_hist = np.clip(np.concatenate([b_core, b_mid, b_tail]), -0.49, 0.78)

    # Panel D-G: Bivariate cloud matching distinctive geometry:
    #   - Dense vertical spike around x=0 spanning y=[-0.32, 0.74]
    #   - Right upward-fanning wing toward (0.55, 0.55)
    #   - Smaller left wing toward (-0.42, 0.05) and bottom vertex near (0, -0.30)
    # Tuned so actual Pearson ~ 0.185 and Spearman ~ 0.17
    n_spike = 6800
    xs_spike = rng.normal(0.0, 0.014, n_spike)
    ys_spike = np.concatenate([
        rng.normal(0.03, 0.095, int(n_spike * 0.56)),
        rng.exponential(0.165, int(n_spike * 0.30)) + 0.05,
        -rng.exponential(0.088, n_spike - int(n_spike * 0.56) - int(n_spike * 0.30)) - 0.02,
    ])
    ys_spike = np.clip(ys_spike, -0.33, 0.74)

    n_right = 3800
    xr = rng.beta(1.15, 3.6, n_right) * 0.58
    yr = 0.01 + 0.24 * xr + rng.normal(0.0, 0.11 + 0.22 * xr, n_right)
    # Add upper-right sparse scatter
    n_ur = 620
    x_ur = rng.uniform(0.04, 0.56, n_ur)
    y_ur = rng.uniform(0.14, 0.66, n_ur) - 0.14 * (0.5 - x_ur)
    xr = np.concatenate([xr, x_ur])
    yr = np.concatenate([yr, y_ur])

    n_left = 2600
    xl = -rng.beta(1.2, 4.0, n_left) * 0.48
    yl = -0.02 + 0.02 * xl + rng.normal(0.0, 0.075 + 0.15 * np.abs(xl), n_left)

    n_core = 5200
    xc = rng.normal(0.0, 0.042, n_core)
    yc = rng.normal(0.02, 0.105, n_core)
    mask_low = yc < -0.10
    xc[mask_low] *= 0.42

    x_all = np.concatenate([xs_spike, xr, xl, xc])
    y_all = np.concatenate([ys_spike, yr, yl, yc])
    keep = (x_all >= -0.58) & (x_all <= 0.60) & (y_all >= -0.35) & (y_all <= 0.78)
    x_all = x_all[keep]
    y_all = y_all[keep]

    # Cluster 1 (OR analog): tight vertical band near x=0..0.05, slight negative correlation
    n_c1 = 260
    c1_x = np.abs(rng.normal(0.0, 0.014, n_c1)) + rng.normal(0.0, 0.004, n_c1)
    c1_y = 0.16 - 3.6 * c1_x + rng.normal(0.0, 0.115, n_c1)
    c1_y = np.clip(c1_y, -0.16, 0.43)
    c1_x = np.clip(c1_x, -0.012, 0.068)

    # Cluster 2 (PCDH analog): very sharp tall vertical band at x~0, y in [-0.10, 0.78]
    n_c2 = 340
    c2_x = rng.normal(0.005, 0.010, n_c2)
    c2_y = rng.uniform(-0.08, 0.74, n_c2)
    # Make core denser
    c2_y = np.concatenate([c2_y[:220], rng.normal(0.26, 0.18, 120)])
    c2_x = np.clip(c2_x, -0.018, 0.042)
    c2_y = np.clip(c2_y, -0.11, 0.77)

    # Cluster 3 (Histone analog): dense clump at x in [-0.01, 0.11], y in [0.0, 0.48] + diagonal tail
    n_c3_core = 380
    c3_xc = np.clip(rng.normal(0.025, 0.032, n_c3_core), -0.012, 0.15)
    c3_yc = np.clip(0.22 + 0.6 * c3_xc + rng.normal(0.0, 0.105, n_c3_core), -0.02, 0.50)
    n_c3_tail = 80
    c3_xt = rng.uniform(0.05, 0.29, n_c3_tail)
    c3_yt = np.clip(0.22 + 1.15 * c3_xt + rng.normal(0.0, 0.085, n_c3_tail), 0.10, 0.67)
    c3_x = np.concatenate([c3_xc, c3_xt])
    c3_y = np.concatenate([c3_yc, c3_yt])

    # Panel H: Standardized boxplots (4 groups, from bottom to top: 族四, 族三, 族二, 族一)
    box_data = {
        "族四": {
            "coex": np.clip(rng.normal(-0.08, 0.11, 200), -0.42, 0.25),
            "sim": np.clip(rng.normal(0.02, 0.62, 200), -1.45, 1.60),
            "stat": "$t = 6.8$\n$p = 1.3\\mathrm{e}{-11}$",
        },
        "族三": {
            "coex": np.clip(rng.normal(0.50, 0.62, 200), -1.05, 2.38),
            "sim": np.clip(rng.normal(1.90, 0.72, 200), 0.18, 3.55),
            "stat": "$t = -16.2$\n$p = <1\\mathrm{e}{-15}$",
        },
        "族二": {
            "coex": np.clip(rng.normal(0.04, 0.21, 200), -0.52, 0.62),
            "sim": np.clip(rng.normal(1.12, 0.85, 200), -0.60, 3.55),
            "stat": "$t = -41.2$\n$p = <1\\mathrm{e}{-15}$",
        },
        "族一": {
            "coex": np.clip(rng.normal(-0.14, 0.035, 200), -0.22, -0.05),
            "sim": np.clip(rng.normal(0.82, 0.92, 200), -1.25, 3.30),
            "stat": "$t = -47.1$\n$p = <1\\mathrm{e}{-15}$",
        },
    }

    return {
        "sim_hist": sim_hist,
        "coex_hist": coex_hist,
        "x_all": x_all,
        "y_all": y_all,
        "c1": (c1_x, c1_y),
        "c2": (c2_x, c2_y),
        "c3": (c3_x, c3_y),
        "box_data": box_data,
    }


def _compute_density_colors(x, y, bins=130, sigma=2.8):
    H, xedges, yedges = np.histogram2d(
        x, y, bins=bins, range=[[-0.62, 0.62], [-0.40, 0.82]]
    )
    H = gaussian_filter(H, sigma=sigma)
    ix = np.clip(np.searchsorted(xedges, x, side="right") - 1, 0, bins - 1)
    iy = np.clip(np.searchsorted(yedges, y, side="right") - 1, 0, bins - 1)
    dens = H[ix, iy]
    # Lift mid-density region so interior glows teal-green-yellow like the reference
    d_max = np.percentile(dens, 99.0)
    d_scaled = np.clip(dens / max(d_max, 1e-6), 0.0, 1.0) ** 0.42 * 20.0
    return d_scaled


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    data = _generate_data(seed=42)

    # Target exact reference aspect ratio: 2906 / 2125 = 1.36753
    fig = plt.figure(figsize=(13.68, 10.0), facecolor="#FFFFFF")

    # Invisible corner anchors to lock saved bbox aspect ratio close to 1.368
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    # ------------------------------------------------------------------
    # Row 1: Panels A, B, C
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.052, 0.718, 0.275, 0.220])
    ax_b = fig.add_axes([0.390, 0.718, 0.275, 0.220])
    ax_c = fig.add_axes([0.742, 0.718, 0.242, 0.220])

    # Panel A: Contextual similarity histogram
    bins_a = np.linspace(-0.35, 0.88, 32)
    ax_a.hist(
        data["sim_hist"],
        bins=bins_a,
        density=True,
        color=colors["orange"],
        edgecolor=colors["orange_edge"],
        linewidth=1.1,
        alpha=0.88,
    )
    _style_panel(ax_a)
    ax_a.set_xlim(-0.41, 0.93)
    ax_a.set_ylim(0, 4.30)
    ax_a.set_xticks([0.0, 0.5])
    ax_a.set_yticks([0, 1, 2, 3, 4])
    ax_a.set_xlabel("语境相似度", fontsize=11.5, labelpad=6, color="#111111")
    ax_a.set_ylabel("频率（归一化）", fontsize=11.5, labelpad=6, color="#111111")
    ax_a.set_title("节点对语境相似度分布", fontsize=12.5, style="italic", pad=12, color="#111111")
    ax_a.text(0.42, 3.60, "$\\sigma = 0.1$", fontsize=13.5, ha="center", va="center", color="#111111")

    # Panel B: Co-variation histogram (central bin centered exactly at 0.0)
    bins_b = np.arange(-0.506, 0.858, 0.044)
    ax_b.hist(
        data["coex_hist"],
        bins=bins_b,
        density=True,
        color=colors["hist_blue"],
        edgecolor=colors["hist_blue_edge"],
        linewidth=1.1,
        alpha=0.90,
    )
    _style_panel(ax_b)
    ax_b.set_xlim(-0.54, 0.84)
    ax_b.set_ylim(0, 17.6)
    ax_b.set_xticks([-0.5, 0.0, 0.5])
    ax_b.set_yticks([0, 5, 10, 15])
    ax_b.set_xlabel("共变系数", fontsize=11.5, labelpad=6, color="#111111")
    ax_b.set_ylabel("频率（归一化）", fontsize=11.5, labelpad=6, color="#111111")
    ax_b.set_title("节点对共变系数分布", fontsize=12.5, style="italic", pad=12, color="#111111")
    ax_b.text(0.32, 14.3, "$\\sigma = 0.044$", fontsize=13.5, ha="center", va="center", color="#111111")

    # Panel C: Grouped bar chart
    x_pos = np.array([0.0, 1.0])
    w = 0.25
    vals_sim = [0.258, 0.256]
    vals_coex = [0.217, 0.056]
    errs = [0.0045, 0.0045]

    ax_c.bar(
        x_pos - w / 2 - 0.015,
        vals_sim,
        width=w,
        color=colors["orange"],
        edgecolor="none",
        yerr=errs,
        error_kw={"ecolor": "#111111", "lw": 1.1, "capsize": 0},
        label="语境相似度",
    )
    ax_c.bar(
        x_pos + w / 2 + 0.015,
        vals_coex,
        width=w,
        color=colors["blue"],
        edgecolor="none",
        yerr=errs,
        error_kw={"ecolor": "#111111", "lw": 1.1, "capsize": 0},
        label="共变系数",
    )
    _style_panel(ax_c)
    ax_c.set_xlim(-0.48, 1.48)
    ax_c.set_ylim(0, 0.315)
    ax_c.set_xticks(x_pos)
    ax_c.set_xticklabels(["表征模型A", "表征模型B"], fontsize=10.5, color="#111111")
    ax_c.set_yticks([0.0, 0.1, 0.2, 0.3])
    ax_c.set_ylabel("相关系数", fontsize=11.5, labelpad=6, color="#111111")
    ax_c.set_title("语境相似度更契合功能属性", fontsize=12.5, style="italic", pad=12, color="#111111")
    ax_c.legend(
        loc="upper center",
        bbox_to_anchor=(0.48, 1.03),
        ncol=2,
        frameon=False,
        fontsize=9.8,
        handlelength=0.95,
        handleheight=0.95,
        columnspacing=1.2,
    )
    ax_c.text(
        1.20,
        0.195,
        "表征模型B嵌入向量\n仅基于功能属性\n进行构建",
        fontsize=8.2,
        style="italic",
        ha="center",
        va="center",
        color="#222222",
        linespacing=1.35,
    )

    # ------------------------------------------------------------------
    # Row 2 & Row 3 Left/Center: Panels D, E, F, G
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([0.052, 0.392, 0.252, 0.228])
    cax_d = fig.add_axes([0.312, 0.408, 0.011, 0.192])
    ax_e = fig.add_axes([0.390, 0.392, 0.258, 0.228])
    ax_f = fig.add_axes([0.052, 0.068, 0.258, 0.228])
    ax_g = fig.add_axes([0.390, 0.068, 0.258, 0.228])

    x_all = data["x_all"]
    y_all = data["y_all"]
    dens = _compute_density_colors(x_all, y_all)
    order = np.argsort(dens)

    # Panel D: Density scatter
    sc = ax_d.scatter(
        x_all[order],
        y_all[order],
        c=dens[order],
        cmap=colors["cmap"],
        vmin=0,
        vmax=20,
        s=6.5,
        edgecolors="none",
        rasterized=True,
    )
    _style_panel(ax_d)
    ax_d.set_xlim(-0.72, 0.65)
    ax_d.set_ylim(-0.42, 1.03)
    ax_d.set_xticks([-0.6, -0.3, 0.0, 0.3, 0.6])
    ax_d.set_yticks([0.0, 0.5, 1.0])
    ax_d.set_xlabel("共变系数（多源场景 I–IV）", fontsize=10.8, labelpad=6, color="#111111")
    ax_d.set_ylabel("语境相似度", fontsize=11.5, labelpad=6, color="#111111")
    ax_d.set_title("语境相似度与共变系数关系", fontsize=12.5, style="italic", pad=12, color="#111111")

    r_p, _ = pearsonr(x_all, y_all)
    r_s, _ = spearmanr(x_all, y_all)
    ax_d.text(
        0.58,
        0.95,
        f"皮尔逊相关系数：{r_p:.3f}\n斯皮尔曼相关系数：{r_s:.2f}",
        fontsize=7.6,
        ha="right",
        va="top",
        color="#111111",
        linespacing=1.32,
    )

    cbar = fig.colorbar(sc, cax=cax_d)
    cbar.set_ticks([0, 20])
    cbar.ax.tick_params(labelsize=9.0, length=0, pad=3)
    cbar.outline.set_linewidth(0.75)
    cbar.outline.set_edgecolor("#333333")
    cbar.ax.set_ylabel("密度", fontsize=9.0, labelpad=-2, rotation=90, color="#111111")
    cbar.ax.yaxis.set_label_position("right")

    # Panels E, F, G helper
    cluster_specs = [
        (ax_e, data["c1"], "簇群一节点对", "斯皮尔曼相关系数：-0.176"),
        (ax_f, data["c2"], "簇群二节点对", "斯皮尔曼相关系数：0.022"),
        (ax_g, data["c3"], "簇群三节点对", "斯皮尔曼相关系数：0.114"),
    ]
    for ax_sub, (cx, cy), title_txt, corr_txt in cluster_specs:
        ax_sub.scatter(
            x_all,
            y_all,
            s=4.5,
            color=colors["bg_pts"],
            edgecolors="none",
            rasterized=True,
            zorder=1,
        )
        ax_sub.scatter(
            cx,
            cy,
            s=5.8,
            color=colors["hi_pts"],
            edgecolors="none",
            rasterized=True,
            zorder=3,
        )
        _style_panel(ax_sub)
        ax_sub.set_xlim(-0.72, 0.66)
        ax_sub.set_ylim(-0.42, 1.03)
        ax_sub.set_xticks([-0.6, -0.3, 0.0, 0.3, 0.6])
        ax_sub.set_yticks([0.0, 0.5, 1.0])
        ax_sub.set_xlabel("共变系数", fontsize=11.5, labelpad=6, color="#111111")
        ax_sub.set_ylabel("语境相似度", fontsize=11.5, labelpad=6, color="#111111")
        ax_sub.set_title(title_txt, fontsize=12.5, style="italic", pad=12, color="#111111")
        ax_sub.text(
            0.62,
            0.94,
            corr_txt,
            fontsize=7.6,
            ha="right",
            va="top",
            color="#111111",
        )

    # ------------------------------------------------------------------
    # Panel H: Horizontal paired boxplots (spanning lower-right)
    # ------------------------------------------------------------------
    ax_h = fig.add_axes([0.768, 0.082, 0.195, 0.365])
    groups = ["族四", "族三", "族二", "族一"]
    y_centers = np.arange(len(groups))
    offset = 0.21
    box_w = 0.34

    for idx, grp in enumerate(groups):
        d_coex = data["box_data"][grp]["coex"]
        d_sim = data["box_data"][grp]["sim"]

        bp_c = ax_h.boxplot(
            [d_coex],
            positions=[y_centers[idx] - offset],
            orientation="horizontal",
            widths=box_w,
            patch_artist=True,
            showfliers=False,
            whis=(5, 95),
            medianprops={"color": "#111111", "linewidth": 1.35},
            whiskerprops={"color": "#111111", "linewidth": 1.0},
            capprops={"color": "#111111", "linewidth": 0.0},
            boxprops={"facecolor": colors["box_blue"], "edgecolor": "#111111", "linewidth": 0.95},
        )
        bp_s = ax_h.boxplot(
            [d_sim],
            positions=[y_centers[idx] + offset],
            orientation="horizontal",
            widths=box_w,
            patch_artist=True,
            showfliers=False,
            whis=(5, 95),
            medianprops={"color": "#111111", "linewidth": 1.35},
            whiskerprops={"color": "#111111", "linewidth": 1.0},
            capprops={"color": "#111111", "linewidth": 0.0},
            boxprops={"facecolor": colors["box_orange"], "edgecolor": "#111111", "linewidth": 0.95},
        )
        _ = (bp_c, bp_s)

        # Statistical annotation to the right of boxes
        x_txt = 1.65 if grp in ("族四", "族一") else (2.75 if grp == "族二" else 2.85)
        ax_h.text(
            x_txt,
            y_centers[idx],
            data["box_data"][grp]["stat"],
            fontsize=8.5,
            ha="left",
            va="center",
            color="#111111",
            linespacing=1.30,
        )

    _style_panel(ax_h)
    ax_h.set_yticks(y_centers)
    ax_h.set_yticklabels(groups, fontsize=10.5, color="#111111")
    ax_h.set_xticks([0, 2, 4])
    ax_h.set_xlim(-1.75, 4.75)
    ax_h.set_ylim(-0.55, 3.55)
    ax_h.set_xlabel("标准化数值", fontsize=11.5, labelpad=7, color="#111111")
    ax_h.set_ylabel("特征簇群", fontsize=11.5, labelpad=8, color="#111111")

    legend_handles = [
        Patch(facecolor=colors["box_blue"], edgecolor="#111111", linewidth=0.9, label="共变系数"),
        Patch(facecolor=colors["box_orange"], edgecolor="#111111", linewidth=0.9, label="语境相似度"),
    ]
    ax_h.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.45, 1.02),
        ncol=2,
        frameon=False,
        fontsize=9.6,
        handlelength=1.0,
        handleheight=1.1,
        columnspacing=1.0,
    )
    ax_h.text(
        0.46,
        1.155,
        "不同特征簇群的标准化\n语境相似度与共变系数差异",
        transform=ax_h.transAxes,
        fontsize=12.0,
        style="italic",
        ha="center",
        va="bottom",
        color="#111111",
        linespacing=1.30,
    )

    # ------------------------------------------------------------------
    # Panel letters (A–H) matching exact placement of reference figure
    # ------------------------------------------------------------------
    panel_labels = [
        ("A", 0.008, 0.968),
        ("B", 0.348, 0.968),
        ("C", 0.684, 0.968),
        ("D", 0.008, 0.648),
        ("E", 0.348, 0.648),
        ("F", 0.008, 0.324),
        ("G", 0.348, 0.324),
        ("H", 0.684, 0.592),
    ]
    for label, lx, ly in panel_labels:
        fig.text(lx, ly, label, fontsize=20, fontweight="bold", ha="left", va="center", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
