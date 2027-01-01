# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon, Rectangle
from scipy.cluster.hierarchy import dendrogram, leaves_list, linkage
from scipy.spatial.distance import pdist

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
    has_disc = bool(os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())

    if has_disc:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal.extend(pal)
        c_hc = pal[0]
        c_cvc = pal[1]
        c_lc = pal[2]
        c_bar = pal[2]
        c_venn_hc = pal[0]
        c_venn_cvc = pal[1]
        c_venn_lc = pal[2]
        c_c1 = pal[0]
        c_c2 = pal[1]
        c_n0 = "#D8DCE0"
        c_n1 = pal[2]
        c_n2 = pal[3]
        c_lol_pos = pal[0]
        c_lol_neg = pal[2]
        c_sig = pal[3]
        c_ns = "#B0B5BA"
        c_roc_diag = pal[3]
    else:
        c_hc = "#2B2D2F"
        c_cvc = "#1F8A2E"
        c_lc = "#F59428"
        c_bar = "#F59428"
        c_venn_hc = "#8E9395"
        c_venn_cvc = "#55A655"
        c_venn_lc = "#F5A642"
        c_c1 = "#169AE3"
        c_c2 = "#F7C61B"
        c_n0 = "#D9D9D9"
        c_n1 = "#F59428"
        c_n2 = "#EE3B24"
        c_lol_pos = "#0FA7E8"
        c_lol_neg = "#F5A61C"
        c_sig = "#E62020"
        c_ns = "#999C9B"
        c_roc_diag = "#E05252"

    if has_cmap:
        base_cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"].strip())
        cmap_k = base_cmap
        cmap_l = base_cmap
        cmap_m = base_cmap
        cmap_enrich = base_cmap
    else:
        cmap_k = LinearSegmentedColormap.from_list(
            "cell_k",
            ["#150E26", "#3E125E", "#6A186C", "#9E2B68", "#D95F38", "#F59428", "#FDE047"],
        )
        cmap_l = LinearSegmentedColormap.from_list(
            "cell_l",
            ["#1F6AB3", "#6EA6D9", "#B4B9BE", "#EBC163", "#D96A14"],
        )
        cmap_m = LinearSegmentedColormap.from_list(
            "cell_m",
            ["#2C82C2", "#7EB8E0", "#EAECEF", "#ECA181", "#C6382B"],
        )
        cmap_enrich = LinearSegmentedColormap.from_list(
            "cell_enr",
            ["#4C76B8", "#9870A2", "#DA4B56"],
        )

    return {
        "hc": c_hc,
        "cvc": c_cvc,
        "lc": c_lc,
        "bar": c_bar,
        "venn_hc": c_venn_hc,
        "venn_cvc": c_venn_cvc,
        "venn_lc": c_venn_lc,
        "c1": c_c1,
        "c2": c_c2,
        "n0": c_n0,
        "n1": c_n1,
        "n2": c_n2,
        "lol_pos": c_lol_pos,
        "lol_neg": c_lol_neg,
        "sig": c_sig,
        "ns": c_ns,
        "roc_diag": c_roc_diag,
        "cmap_k": cmap_k,
        "cmap_l": cmap_l,
        "cmap_m": cmap_m,
        "cmap_enrich": cmap_enrich,
    }


def _panel_label(fig, x, y, text):
    fig.text(x, y, text, fontsize=15.5, fontweight="bold", ha="left", va="top", color="#111111")


def _draw_person_icon(ax, cx, cy, color, scale=1.0):
    head = Circle((cx, cy + 0.045 * scale), 0.022 * scale, facecolor=color, edgecolor="none", zorder=3)
    ax.add_patch(head)
    body = FancyBboxPatch(
        (cx - 0.028 * scale, cy - 0.032 * scale),
        0.056 * scale,
        0.055 * scale,
        boxstyle=f"round,pad=0.004,rounding_size={0.015 * scale}",
        facecolor=color,
        edgecolor="none",
        zorder=3,
    )
    ax.add_patch(body)
    leg_l = Rectangle((cx - 0.022 * scale, cy - 0.068 * scale), 0.016 * scale, 0.040 * scale, facecolor=color, edgecolor="none", zorder=3)
    leg_r = Rectangle((cx + 0.006 * scale, cy - 0.068 * scale), 0.016 * scale, 0.040 * scale, facecolor=color, edgecolor="none", zorder=3)
    ax.add_patch(leg_l)
    ax.add_patch(leg_r)


def _draw_panel_a(fig, pal, rng):
    ax = fig.add_axes([0.008, 0.818, 0.320, 0.155])
    ax.set_xlim(0, 1.0)
    ax.set_ylim(0, 1.0)
    ax.axis("off")

    ax.text(0.08, 0.90, "总样本 = 147\n例采集单元", ha="center", va="top", fontsize=7.5, fontweight="bold", color="#111111")

    groups = [
        (0.62, pal["hc"], "基准组\nn = 35"),
        (0.36, pal["cvc"], "恢复组\nn = 30"),
        (0.10, pal["lc"], "异常组\nn = 82"),
    ]
    for cy, col, lbl in groups:
        _draw_person_icon(ax, 0.075, cy + 0.045, col, scale=0.82)
        ax.text(0.075, cy - 0.028, lbl, ha="center", va="top", fontsize=6.4, color="#222222", linespacing=1.15)
        ax.annotate(
            "",
            xy=(0.20, 0.42 + (cy - 0.36) * 0.28),
            xytext=(0.135, cy + 0.02),
            arrowprops=dict(arrowstyle="-|>", color="#222222", lw=0.9, mutation_scale=7),
        )

    # Sample tube
    tube_body = FancyBboxPatch((0.215, 0.28), 0.042, 0.26, boxstyle="round,pad=0.002,rounding_size=0.02", facecolor="#E6E9EC", edgecolor="#4A5056", lw=0.9, zorder=3)
    ax.add_patch(tube_body)
    tube_liq = FancyBboxPatch((0.218, 0.285), 0.036, 0.16, boxstyle="round,pad=0.001,rounding_size=0.015", facecolor=pal["lc"], edgecolor="none", alpha=0.88, zorder=4)
    ax.add_patch(tube_liq)
    tube_cap = Rectangle((0.210, 0.542), 0.052, 0.045, facecolor="#B22222", edgecolor="#6E1414", lw=0.7, zorder=5)
    ax.add_patch(tube_cap)

    ax.annotate("", xy=(0.315, 0.43), xytext=(0.270, 0.43), arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.0, mutation_scale=8))

    # First array chip
    chip1 = FancyBboxPatch((0.325, 0.24), 0.092, 0.40, boxstyle="round,pad=0.004,rounding_size=0.012", facecolor="#D2DAE6", edgecolor="#5A6678", lw=0.9, zorder=2)
    ax.add_patch(chip1)
    spot_box1 = Rectangle((0.340, 0.34), 0.062, 0.16, facecolor="#F0D9E8", edgecolor="#8F6E82", lw=0.5, zorder=3)
    ax.add_patch(spot_box1)
    xs = np.linspace(0.346, 0.396, 6)
    ys = np.linspace(0.352, 0.488, 7)
    for x in xs:
        for y in ys:
            c = "#C63B7E" if rng.random() > 0.35 else "#7D2175"
            ax.add_patch(Circle((x, y), 0.0032, facecolor=c, edgecolor="none", zorder=4))
    ax.text(0.371, 0.21, "高通量传感阵列\n21,000 标准响应通道", ha="center", va="top", fontsize=6.2, color="#222222", linespacing=1.2)

    # Arrow + probe Y markers
    ax.annotate("", xy=(0.568, 0.43), xytext=(0.430, 0.43), arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.0, mutation_scale=8))
    for px, py, col in [(0.470, 0.50, "#1E9E49"), (0.505, 0.54, "#2A82C9"), (0.530, 0.49, "#F59428")]:
        ax.plot([px, px], [py - 0.025, py], color=col, lw=1.5, zorder=5)
        ax.plot([px, px - 0.015], [py, py + 0.020], color=col, lw=1.5, zorder=5)
        ax.plot([px, px + 0.015], [py, py + 0.020], color=col, lw=1.5, zorder=5)
        ax.add_patch(Circle((px, py - 0.032), 0.006, facecolor="#E84B3C", edgecolor="none", zorder=6))
    ax.text(0.499, 0.39, "二级荧光\n标记探针", ha="center", va="top", fontsize=6.1, color="#222222", linespacing=1.18)

    # Second array chip
    chip2 = FancyBboxPatch((0.578, 0.24), 0.092, 0.40, boxstyle="round,pad=0.004,rounding_size=0.012", facecolor="#D2DAE6", edgecolor="#5A6678", lw=0.9, zorder=2)
    ax.add_patch(chip2)
    spot_box2 = Rectangle((0.593, 0.34), 0.062, 0.16, facecolor="#E6DCE8", edgecolor="#7E6E82", lw=0.5, zorder=3)
    ax.add_patch(spot_box2)
    for x in np.linspace(0.599, 0.649, 6):
        for y in np.linspace(0.352, 0.488, 7):
            c = rng.choice(["#1E9E49", "#E63946", "#457B9D", "#9B5DE5"])
            ax.add_patch(Circle((x, y), 0.0032, facecolor=c, edgecolor="none", zorder=4))

    ax.annotate("", xy=(0.742, 0.43), xytext=(0.683, 0.43), arrowprops=dict(arrowstyle="-|>", color="#222222", lw=1.0, mutation_scale=8))

    # Scanner icon
    sc_base = Polygon([[0.755, 0.31], [0.915, 0.31], [0.955, 0.39], [0.955, 0.56], [0.805, 0.56], [0.755, 0.46]], facecolor="#E8ECEF", edgecolor="#626B73", lw=0.9, zorder=2)
    ax.add_patch(sc_base)
    sc_top = Polygon([[0.755, 0.46], [0.895, 0.46], [0.955, 0.56], [0.805, 0.56]], facecolor="#F5F7F9", edgecolor="#626B73", lw=0.8, zorder=3)
    ax.add_patch(sc_top)
    sc_slot = Rectangle((0.775, 0.355), 0.115, 0.045, facecolor="#88929B", edgecolor="#4F575E", lw=0.7, zorder=4)
    ax.add_patch(sc_slot)
    sc_tray = Polygon([[0.768, 0.355], [0.825, 0.355], [0.802, 0.320], [0.742, 0.320]], facecolor="#CFD5DA", edgecolor="#626B73", lw=0.6, zorder=5)
    ax.add_patch(sc_tray)
    ax.add_patch(Rectangle((0.910, 0.42), 0.022, 0.020, facecolor="#9AA3AB", edgecolor="#4F575E", lw=0.5, zorder=4))
    ax.text(0.855, 0.27, "光学阵列扫描仪", ha="center", va="top", fontsize=6.5, color="#222222")


def _draw_panel_b(fig, pal, rng):
    ax = fig.add_axes([0.375, 0.822, 0.112, 0.125])
    hc = np.exp(rng.normal(np.log(120), 0.72, 35))
    hc = np.clip(hc, 25, 2200)
    cvc = np.exp(rng.normal(np.log(230), 0.82, 30))
    cvc = np.clip(cvc, 45, 5000)
    lc = np.exp(rng.normal(np.log(220), 1.02, 82))
    lc = np.clip(lc, 12, 12000)

    data = [hc, cvc, lc]
    cols = [pal["hc"], pal["cvc"], pal["lc"]]
    for i, (vals, col) in enumerate(zip(data, cols)):
        xj = i + rng.uniform(-0.22, 0.22, len(vals))
        ax.scatter(xj, vals, s=16, facecolors="none", edgecolors=col, linewidths=0.9, zorder=3)
        med = np.median(vals)
        ax.plot([i - 0.32, i + 0.32], [med, med], color="#111111", lw=1.7, zorder=4)

    ax.set_yscale("log")
    ax.set_ylim(10, 35000)
    ax.set_xlim(-0.55, 2.55)
    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["基准", "恢复", "异常"], fontsize=8.0, fontweight="bold")
    ax.set_yticks([10, 100, 1000, 10000])
    ax.set_yticklabels(["10", "100", "1000", "10000"], fontsize=7.0)
    ax.set_ylabel("正响应指标数", fontsize=8.0, fontweight="bold", labelpad=3)
    ax.text(-0.52, 39000, "对数刻度", fontsize=6.4, color="#333333", ha="left", va="bottom")

    # Significance brackets
    ax.plot([0, 0, 1, 1], [5600, 7400, 7400, 5600], color="#222222", lw=0.8)
    ax.text(0.5, 8600, "p = 0.0096", ha="center", va="bottom", fontsize=6.4, color="#111111")
    ax.plot([0, 0, 2, 2], [17000, 21500, 21500, 17000], color="#222222", lw=0.8)
    ax.text(1.0, 23800, "p = 0.0352", ha="center", va="bottom", fontsize=6.4, color="#111111")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_linewidth(1.1)
    ax.tick_params(axis="both", width=1.0, length=3.0)
    fig.text(0.352, 0.980, "Z>3 (参照 = 基准组)", fontsize=7.4, fontweight="bold", ha="left", va="top", color="#111111")


def _draw_panel_c(fig, pal, rng):
    ax = fig.add_axes([0.553, 0.822, 0.125, 0.128])
    n = 160
    fpr = np.linspace(0, 1, n)
    tpr = np.clip(fpr + 0.055 * np.sin(np.pi * fpr) + rng.normal(0, 0.015, n), 0, 1)
    tpr = np.maximum.accumulate(tpr)
    tpr[0] = 0.0
    tpr[-1] = 1.0
    # Slight step jump near right like original
    mask_l = fpr < 0.03
    tpr[mask_l] = np.linspace(0, 0.13, mask_l.sum())

    spec = (1.0 - fpr) * 100.0
    sens = tpr * 100.0
    ax.plot([100, 0], [0, 100], ls="--", color=pal["roc_diag"], lw=1.0, zorder=2)
    ax.step(spec, sens, where="post", color="#111111", lw=1.7, zorder=3)

    ax.set_xlim(102, -2)
    ax.set_ylim(-2, 102)
    ax.set_xticks([100, 80, 60, 40, 20, 0])
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.tick_params(axis="both", labelsize=6.8, width=0.9, length=2.8)
    ax.set_xlabel("特异度 (%)", fontsize=7.8, labelpad=2.5)
    ax.set_ylabel("灵敏度 (%)", fontsize=7.8, labelpad=2.5)
    ax.set_title("ROC 曲线分析", fontsize=8.8, fontweight="bold", pad=8)

    ax.text(
        2,
        7,
        "AUC = 0.53\n标准误 = 0.048\n95% CI = 0.44 - 0.62\np = 0.2648",
        ha="right",
        va="bottom",
        fontsize=6.2,
        color="#111111",
        linespacing=1.35,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.9)
    ax.spines["bottom"].set_linewidth(0.9)


def _draw_panel_d(fig, pal):
    ax = fig.add_axes([0.715, 0.808, 0.265, 0.165])
    ax.set_xlim(-1.65, 1.65)
    ax.set_ylim(-1.62, 1.55)
    ax.set_aspect("equal")
    ax.axis("off")

    c_hc = (-0.54, 0.36)
    c_cvc = (0.54, 0.36)
    c_lc = (0.0, -0.50)
    r = 0.88

    for (cx, cy), col in [(c_hc, pal["venn_hc"]), (c_cvc, pal["venn_cvc"]), (c_lc, pal["venn_lc"])]:
        circ = Circle((cx, cy), r, facecolor=col, edgecolor="#111111", lw=1.6, alpha=0.68, zorder=2)
        ax.add_patch(circ)
    for cx, cy in [c_hc, c_cvc, c_lc]:
        circ_edge = Circle((cx, cy), r, facecolor="none", edgecolor="#111111", lw=1.5, zorder=4)
        ax.add_patch(circ_edge)

    ax.text(-1.12, 1.24, "基准", fontsize=9.8, fontweight="bold", ha="center", va="bottom", color="#111111")
    ax.text(1.12, 1.24, "恢复", fontsize=9.8, fontweight="bold", ha="center", va="bottom", color="#111111")
    ax.text(0.0, -1.44, "异常", fontsize=9.8, fontweight="bold", ha="center", va="top", color="#111111")

    ax.text(-0.74, 0.56, "530\n(2.3%)", ha="center", va="center", fontsize=7.6, color="#111111", fontweight="bold", zorder=5)
    ax.text(0.74, 0.56, "48\n(0.2%)", ha="center", va="center", fontsize=7.6, color="#111111", fontweight="bold", zorder=5)
    ax.text(0.0, 0.58, "130\n(0.6%)", ha="center", va="center", fontsize=6.6, color="#111111", fontweight="bold", zorder=5)
    ax.text(-0.46, -0.18, "3672\n(16.3%)", ha="center", va="center", fontsize=6.8, color="#111111", fontweight="bold", zorder=5)
    ax.text(0.46, -0.18, "7340\n(30.2%)", ha="center", va="center", fontsize=6.8, color="#111111", fontweight="bold", zorder=5)
    ax.text(0.0, 0.08, "3603\n(17.9%)", ha="center", va="center", fontsize=5.8, color="#111111", fontweight="bold", zorder=5)
    ax.text(0.0, -0.86, "7260\n(32.1%)", ha="center", va="center", fontsize=7.8, color="#111111", fontweight="bold", zorder=5)


def _draw_panel_e(fig, pal):
    ax = fig.add_axes([0.086, 0.658, 0.198, 0.125])
    labels = [
        "主控中心",
        "核心模块A",
        "调度网络",
        "能源总成",
        "执行单元",
        "缓冲总线",
        "传输链路",
        "感知阵列",
        "表层接口",
        "输入端口",
        "过滤单元",
        "输入通道",
        "驱动核心",
        "隔离层",
        "稳压单元",
    ]
    vals = [2150, 1420, 1180, 995, 845, 825, 730, 590, 520, 470, 440, 395, 360, 330, 290]
    y = np.arange(len(labels))[::-1]
    ax.barh(y, vals, height=0.72, color=pal["bar"], edgecolor="none")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=6.6, fontweight="bold")
    ax.set_xlim(0, 2500)
    ax.set_xticks([0, 500, 1000, 1500, 2000, 2500])
    ax.tick_params(axis="x", labelsize=6.5, width=0.9, length=2.8)
    ax.tick_params(axis="y", width=0.9, length=2.6, pad=2)
    ax.set_xlabel("响应命中数", fontsize=7.3, fontweight="bold", labelpad=2.5)
    ax.set_title("异常组高频命中的子系统", fontsize=7.8, fontweight="bold", pad=5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)


def _draw_panel_f(fig, pal):
    ax = fig.add_axes([0.376, 0.658, 0.160, 0.125])
    labels = [
        "终端单元A",
        "终端单元B",
        "激励节点",
        "抑制节点",
        "耦合单元",
        "预备单元",
        "分发节点",
        "支撑单元",
        "接入单元",
        "计算单元",
        "同步单元",
        "中继单元",
        "扩展单元",
        "监控单元",
        "校验单元",
    ]
    vals = [2520, 2520, 1680, 1620, 1460, 1400, 1300, 1080, 990, 960, 880, 850, 725, 710, 700]
    y = np.arange(len(labels))[::-1]
    ax.barh(y, vals, height=0.72, color=pal["bar"], edgecolor="none")
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=6.5, fontweight="bold")
    ax.set_xlim(0, 2550)
    ax.set_xticks([0, 500, 1000, 1500, 2000, 2500])
    ax.tick_params(axis="x", labelsize=6.3, width=0.9, length=2.8)
    ax.tick_params(axis="y", width=0.9, length=2.6, pad=2)
    ax.set_xlabel("响应命中数", fontsize=7.3, fontweight="bold", labelpad=2.5)
    ax.set_title("异常组高频命中的功能单元", fontsize=7.8, fontweight="bold", pad=5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)


def _draw_panel_g(fig, pal):
    ax = fig.add_axes([0.646, 0.628, 0.072, 0.155])
    labels = [
        "通道演化调控",
        "周期信号响应",
        "耦合稳定性增强",
        "阈值信号响应",
        "主通路正向调控",
        "主通路级联传导",
        "外部扰动响应",
        "信号释放过程",
        "复合信号响应",
        "经典通路传导",
        "触发节点激活",
        "状态归属判定",
        "接口粘连调控",
        "能量代谢过程",
        "节点分化调控",
    ]
    counts = np.array([345, 295, 252, 265, 208, 222, 345, 420, 240, 200, 315, 240, 285, 228, 195])
    pvals = np.array([4.0e-10, 5.2e-10, 8.8e-10, 1.05e-9, 1.25e-9, 1.38e-9, 4.1e-10, 4.5e-10, 9.6e-10, 1.55e-9, 1.1e-9, 1.62e-9, 9.0e-10, 1.48e-9, 1.18e-9])
    y = np.arange(len(labels))[::-1]
    sizes = np.interp(counts, [195, 420], [18, 52])
    norm = Normalize(vmin=4.0e-10, vmax=1.62e-9)
    sc = ax.scatter(counts, y, s=sizes, c=pvals, cmap=pal["cmap_enrich"], norm=norm, edgecolors="#222222", linewidths=0.6, zorder=4)

    ax.grid(True, linestyle="--", linewidth=0.45, color="#D5D8DC", zorder=1)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=6.0, color="#1F2429")
    ax.set_xlim(175, 450)
    ax.set_ylim(-0.7, len(labels) - 0.3)
    ax.set_xticks([200, 250, 300, 350, 400])
    ax.tick_params(axis="x", labelsize=5.5, rotation=90)
    ax.tick_params(axis="y", length=2.0, pad=2)
    ax.set_xlabel("命中数量", fontsize=6.6, labelpad=2)
    fig.text(0.678, 0.793, "功能富集：异常组全通道", fontsize=7.6, fontweight="bold", ha="center", va="bottom", color="#111111")

    for sp in ax.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#333333")

    # Legend for count sizes
    lg_ax = fig.add_axes([0.724, 0.712, 0.056, 0.062])
    lg_ax.set_xlim(0, 1)
    lg_ax.set_ylim(0, 1)
    lg_ax.axis("off")
    lg_ax.text(0.05, 0.98, "命中数量", fontsize=5.8, fontweight="bold", va="top")
    for idx, cval in enumerate([200, 250, 300, 350, 400]):
        yy = 0.72 - idx * 0.165
        sz = np.interp(cval, [195, 420], [16, 46])
        lg_ax.scatter([0.18], [yy], s=sz, facecolors="none", edgecolors="#222222", linewidths=0.7)
        lg_ax.text(0.42, yy, str(cval), fontsize=5.4, va="center")

    # Colorbar
    cax = fig.add_axes([0.728, 0.638, 0.011, 0.056])
    cb = fig.colorbar(sc, cax=cax)
    cb.outline.set_linewidth(0.5)
    cb.set_ticks([4.0e-10, 8.0e-10, 1.2e-9, 1.6e-9])
    cb.set_ticklabels(["4.0e-10", "8.0e-10", "1.2e-9", "1.6e-9"])
    cb.ax.tick_params(labelsize=5.0, length=1.8, pad=2)
    fig.text(0.725, 0.699, "校正 p 值", fontsize=5.8, fontweight="bold", ha="left", va="bottom")


def _draw_panel_h(fig, pal):
    ax = fig.add_axes([0.870, 0.628, 0.058, 0.155])
    labels = [
        "支撑节点分化",
        "前端模块演化",
        "核心网络调控",
        "冗余清除过程",
        "同步周期调控",
        "信号转发传输",
        "系统演化调控",
        "清除负向调控",
        "节点演化调控",
        "系统负向调控",
        "同步输出过程",
        "节点状态锁定",
        "调控负向约束",
        "核心节点分化",
    ]
    counts = np.array([295, 345, 250, 290, 215, 280, 315, 200, 175, 195, 155, 145, 130, 118])
    pvals = np.array([0.0008, 0.0009, 0.0011, 0.0014, 0.0015, 0.0018, 0.0021, 0.0024, 0.0026, 0.0028, 0.0029, 0.0031, 0.0032, 0.0034])
    y = np.arange(len(labels))[::-1]
    sizes = np.interp(counts, [100, 350], [18, 52])
    norm = Normalize(vmin=0.0008, vmax=0.0034)
    sc = ax.scatter(counts, y, s=sizes, c=pvals, cmap=pal["cmap_enrich"], norm=norm, edgecolors="#222222", linewidths=0.6, zorder=4)

    ax.grid(True, linestyle="--", linewidth=0.45, color="#D5D8DC", zorder=1)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=6.0, color="#1F2429")
    ax.set_xlim(90, 385)
    ax.set_ylim(-0.7, len(labels) - 0.3)
    ax.set_xticks([100, 200, 300])
    ax.tick_params(axis="x", labelsize=6.0, rotation=40)
    ax.tick_params(axis="y", length=2.0, pad=2)
    ax.set_xlabel("命中数量", fontsize=6.6, labelpad=2)
    fig.text(0.888, 0.793, "子域富集：异常组核心通道", fontsize=7.5, fontweight="bold", ha="center", va="bottom", color="#111111")

    for sp in ax.spines.values():
        sp.set_linewidth(0.7)
        sp.set_color("#333333")

    lg_ax = fig.add_axes([0.933, 0.716, 0.056, 0.052])
    lg_ax.set_xlim(0, 1)
    lg_ax.set_ylim(0, 1)
    lg_ax.axis("off")
    lg_ax.text(0.05, 0.96, "命中数量", fontsize=5.8, fontweight="bold", va="top")
    for idx, cval in enumerate([100, 200, 300]):
        yy = 0.64 - idx * 0.24
        sz = np.interp(cval, [100, 350], [18, 46])
        lg_ax.scatter([0.18], [yy], s=sz, facecolors="none", edgecolors="#222222", linewidths=0.7)
        lg_ax.text(0.42, yy, str(cval), fontsize=5.4, va="center")

    cax = fig.add_axes([0.937, 0.638, 0.011, 0.056])
    cb = fig.colorbar(sc, cax=cax)
    cb.outline.set_linewidth(0.5)
    cb.set_ticks([0.001, 0.002, 0.003])
    cb.set_ticklabels(["0.001", "0.002", "0.003"])
    cb.ax.tick_params(labelsize=5.2, length=1.8, pad=2)
    fig.text(0.933, 0.699, "校正 p 值", fontsize=5.8, fontweight="bold", ha="left", va="bottom")


def _draw_broken_swarm(fig, x0, y0, w, h, data, cols, ylabel, top_lim, mid_val, top_ticks, bot_ticks, brackets, title_top=None):
    h_top = h * 0.36
    h_bot = h * 0.58
    gap = h * 0.06
    ax_top = fig.add_axes([x0, y0 + h_bot + gap, w, h_top])
    ax_bot = fig.add_axes([x0, y0, w, h_bot])

    for i, (vals, col) in enumerate(zip(data, cols)):
        xj = i + np.random.RandomState(42 + i + int(x0 * 1000)).uniform(-0.26, 0.26, len(vals))
        mask_t = vals >= mid_val
        mask_b = vals < mid_val
        if mask_t.any():
            ax_top.scatter(xj[mask_t], vals[mask_t], s=14, facecolors="none", edgecolors=col, linewidths=0.85, zorder=3)
        if mask_b.any():
            ax_bot.scatter(xj[mask_b], vals[mask_b], s=14, facecolors="none", edgecolors=col, linewidths=0.85, zorder=3)
        med = np.median(vals)
        target_ax = ax_top if med >= mid_val else ax_bot
        target_ax.plot([i - 0.34, i + 0.34], [med, med], color="#111111", lw=1.6, zorder=4)

    ax_top.set_ylim(mid_val, top_lim)
    ax_bot.set_ylim(-2, mid_val)
    ax_top.set_xlim(-0.58, 2.58)
    ax_bot.set_xlim(-0.58, 2.58)
    ax_top.set_yticks(top_ticks)
    ax_bot.set_yticks(bot_ticks)
    ax_top.tick_params(axis="y", labelsize=6.3, width=0.9, length=2.8)
    ax_bot.tick_params(axis="y", labelsize=6.3, width=0.9, length=2.8)
    ax_top.set_xticks([])
    ax_bot.set_xticks([0, 1, 2])
    ax_bot.set_xticklabels(["基准", "恢复", "异常"], fontsize=7.6, fontweight="bold")

    ax_top.spines["bottom"].set_visible(False)
    ax_top.spines["top"].set_visible(False)
    ax_top.spines["right"].set_visible(False)
    ax_top.spines["left"].set_linewidth(1.0)
    ax_bot.spines["top"].set_visible(False)
    ax_bot.spines["right"].set_visible(False)
    ax_bot.spines["left"].set_linewidth(1.0)
    ax_bot.spines["bottom"].set_linewidth(1.0)

    # Diagonal break ticks
    d = 0.045
    kwargs = dict(transform=ax_top.transAxes, color="#111111", clip_on=False, lw=1.0)
    ax_top.plot((-d, +d), (-d, +d), **kwargs)
    kwargs.update(transform=ax_bot.transAxes)
    ax_bot.plot((-d, +d), (1 - d * 0.6, 1 + d * 0.6), **kwargs)

    for (x1, x2, yb, txt) in brackets:
        dy = (top_lim - mid_val) * 0.075
        ax_top.plot([x1, x1, x2, x2], [yb - dy, yb, yb, yb - dy], color="#222222", lw=0.8, clip_on=False)
        ax_top.text((x1 + x2) / 2, yb + dy * 0.25, txt, ha="center", va="bottom", fontsize=6.1, color="#111111", clip_on=False)

    fig.text(x0 - 0.044, y0 + h * 0.50, ylabel, rotation=90, ha="center", va="center", fontsize=7.3, fontweight="bold", color="#111111")
    if title_top:
        fig.text(x0 + w * 0.45, y0 + h + 0.015, title_top, ha="center", va="bottom", fontsize=6.5, fontweight="bold", color="#111111")


def _draw_panel_i(fig, pal, rng):
    hc = np.concatenate([rng.uniform(2, 32, 30), rng.uniform(35, 110, 4), [650]])
    cvc = np.concatenate([rng.uniform(4, 65, 22), rng.uniform(70, 260, 6), [1180, 1450]])
    lc = np.concatenate([rng.uniform(2, 75, 58), rng.uniform(80, 900, 18), rng.uniform(950, 2200, 6)])
    _draw_broken_swarm(
        fig,
        0.062,
        0.432,
        0.092,
        0.132,
        [hc, cvc, lc],
        [pal["hc"], pal["cvc"], pal["lc"]],
        "核心正响应命中数",
        2550,
        100,
        [500, 1000, 1500, 2000, 2500],
        [0, 20, 40, 60, 80, 100],
        [(0, 1, 1650, "p = 0.0059"), (0, 2, 2320, "p = 0.0328")],
        title_top="(Z>3，参照 = 基准组)",
    )


def _draw_panel_j(fig, pal, rng):
    hc = rng.uniform(0, 6, 35)
    cvc = rng.uniform(0, 2.5, 30)
    lc = np.concatenate([np.zeros(42), rng.uniform(1, 35, 24), rng.uniform(36, 160, 9), [215, 260, 290, 350, 495, 515, 580]])
    _draw_broken_swarm(
        fig,
        0.214,
        0.432,
        0.088,
        0.132,
        [hc, cvc, lc],
        [pal["hc"], pal["cvc"], pal["lc"]],
        "私有特征命中数",
        740,
        50,
        [200, 400, 600],
        [0, 10, 20, 30, 40, 50],
        [(1, 2, 540, "p < 0.0001"), (0, 2, 690, "p < 0.0001")],
        title_top=None,
    )


def _draw_panel_k(fig, pal, rng):
    n_rows = 44
    n_hc, n_cvc, n_lc = 35, 30, 82
    n_cols = n_hc + n_cvc + n_lc

    mat = rng.normal(-0.8, 1.35, (n_rows, n_cols))
    # Subtle higher elevated hotspots in LC and a bit in CVC
    hc_hot = rng.random((n_rows, n_hc)) < 0.015
    mat[:, :n_hc][hc_hot] += rng.uniform(3.5, 8.5, hc_hot.sum())

    cvc_hot = rng.random((n_rows, n_cvc)) < 0.032
    mat[:, n_hc : n_hc + n_cvc][cvc_hot] += rng.uniform(4.5, 11.5, cvc_hot.sum())

    lc_hot = rng.random((n_rows, n_lc)) < 0.095
    mat[:, n_hc + n_cvc :][lc_hot] += rng.uniform(5.0, 16.5, lc_hot.sum())

    # A couple bright vertical/horizontal specks like original
    bright_col = n_hc + n_cvc + 61
    mat[:, bright_col] += rng.uniform(3.5, 8.0, n_rows)
    dark_col = n_hc + n_cvc + 44
    mat[:, dark_col] = -4.2 + rng.normal(0, 0.3, n_rows)

    mat = np.clip(mat, -5.0, 20.0)

    ax = fig.add_axes([0.348, 0.422, 0.610, 0.145])
    im = ax.imshow(mat, aspect="auto", cmap=pal["cmap_k"], vmin=-5.0, vmax=20.0, interpolation="nearest")

    # Group separator lines
    ax.axvline(n_hc - 0.5, color="#FFFFFF", lw=0.85, alpha=0.85)
    ax.axvline(n_hc + n_cvc - 0.5, color="#FFFFFF", lw=0.85, alpha=0.85)

    # Top status bar
    ax_bar = fig.add_axes([0.348, 0.569, 0.610, 0.008])
    ax_bar.add_patch(Rectangle((0, 0), n_hc / n_cols, 1, facecolor=pal["hc"], edgecolor="#111111", lw=0.4))
    ax_bar.add_patch(Rectangle((n_hc / n_cols, 0), n_cvc / n_cols, 1, facecolor=pal["cvc"], edgecolor="#111111", lw=0.4))
    ax_bar.add_patch(Rectangle(((n_hc + n_cvc) / n_cols, 0), n_lc / n_cols, 1, facecolor=pal["lc"], edgecolor="#111111", lw=0.4))
    ax_bar.set_xlim(0, 1)
    ax_bar.set_ylim(0, 1)
    ax_bar.axis("off")

    ax.set_xticks([])
    ax.yaxis.tick_right()
    ax.set_yticks(np.arange(n_rows))
    row_names = [f"CH{i + 1:02d}" for i in range(n_rows)]
    ax.set_yticklabels(row_names, fontsize=3.9, fontweight="bold", color="#1A1A1A")
    ax.tick_params(axis="y", length=0, pad=1.5)
    for sp in ax.spines.values():
        sp.set_visible(False)

    fig.text(0.653, 0.581, "核心通道异常响应热图", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color="#111111")
    fig.text(0.962, 0.573, "状态", ha="left", va="center", fontsize=6.0, fontweight="bold", color="#111111")

    # Left colorbar
    cax = fig.add_axes([0.320, 0.440, 0.011, 0.084])
    cb = fig.colorbar(im, cax=cax)
    cb.outline.set_linewidth(0.45)
    cb.set_ticks([-5, 0, 5, 10, 15, 20])
    cb.ax.tick_params(labelsize=5.4, length=1.8, pad=2)
    fig.text(0.325, 0.529, "Z 分数", ha="center", va="bottom", fontsize=6.0, fontweight="bold")

    # Top-left status legend
    lg_ax = fig.add_axes([0.312, 0.548, 0.036, 0.036])
    lg_ax.set_xlim(0, 1)
    lg_ax.set_ylim(0, 1)
    lg_ax.axis("off")
    lg_ax.text(0.0, 0.98, "状态", fontsize=5.6, fontweight="bold", va="top")
    for idx, (lbl, col) in enumerate([("基准", pal["hc"]), ("恢复", pal["cvc"]), ("异常", pal["lc"])]):
        yy = 0.62 - idx * 0.24
        lg_ax.add_patch(Rectangle((0.02, yy - 0.09), 0.26, 0.18, facecolor=col, edgecolor="#222222", lw=0.35))
        lg_ax.text(0.36, yy, lbl, fontsize=5.0, va="center")


def _draw_panel_l(fig, pal, rng):
    ax = fig.add_axes([0.048, 0.268, 0.268, 0.125])
    # Cluster 1 (left, blue-ish / negative z)
    n1 = 55
    x1 = rng.normal(-2.2, 1.45, n1)
    y1 = rng.normal(0.05, 0.72, n1)
    z1 = np.clip(-0.55 + 0.28 * x1 + rng.normal(0, 0.32, n1), -2.2, 0.4)
    # Cluster 2 (right, orange-yellow / positive z)
    n2 = 27
    x2 = rng.normal(2.2, 1.15, n2)
    y2 = rng.normal(0.05, 0.65, n2)
    z2 = np.clip(0.32 + 0.24 * (x2 - 1.5) + rng.normal(0, 0.35, n2), -0.4, 1.6)

    xs = np.concatenate([x1, x2])
    ys = np.concatenate([y1, y2])
    zs = np.concatenate([z1, z2])

    norm = Normalize(vmin=-2.1, vmax=1.5)
    sc = ax.scatter(xs, ys, c=zs, cmap=pal["cmap_l"], norm=norm, s=20, alpha=0.92, edgecolors="none", zorder=3)

    ax.grid(True, linestyle="-", linewidth=0.5, color="#E4E7EA", zorder=1)
    ax.set_xlim(-5.8, 5.2)
    ax.set_ylim(-2.1, 1.8)
    ax.set_xticks([-5, -2.5, 0, 2.5, 5])
    ax.set_xticklabels(["-5", "", "0", "", "5"], fontsize=6.5)
    ax.set_yticks([-2, -1, 0, 1])
    ax.set_yticklabels(["-2", "-1", "0", "1"], fontsize=6.5)
    ax.set_xlabel("t-SNE 1", fontsize=7.6, fontweight="bold", labelpad=2)
    ax.set_ylabel("t-SNE 2", fontsize=7.6, fontweight="bold", labelpad=2)
    ax.set_title("t-SNE 降维与均值特征着色", fontsize=8.4, fontweight="bold", pad=5)

    ax.text(-2.7, 0.0, "簇群 1", fontsize=7.2, fontweight="bold", ha="center", va="center", color="#111111", bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.72), zorder=5)
    ax.text(2.3, 0.0, "簇群 2", fontsize=7.2, fontweight="bold", ha="center", va="center", color="#111111", bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.72), zorder=5)

    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.tick_params(length=0)

    cax = fig.add_axes([0.285, 0.278, 0.0085, 0.044])
    cb = fig.colorbar(sc, cax=cax)
    cb.outline.set_visible(False)
    cb.set_ticks([-2, -1, 0, 1])
    cb.ax.tick_params(labelsize=5.4, length=1.5, pad=1.5)
    fig.text(0.289, 0.326, "均值\nZ 分数", ha="center", va="bottom", fontsize=5.8, fontweight="bold", linespacing=1.1)


def _draw_panel_m(fig, pal, rng):
    n_c2 = 27
    n_c1 = 55
    n_rows = n_c2 + n_c1
    n_cols = 40

    mat = rng.normal(-0.15, 0.65, (n_rows, n_cols))
    # Cluster 2 (top rows) higher across first half, slight structure
    mat[:n_c2, :12] += rng.normal(1.2, 0.55, (n_c2, 12))
    mat[:n_c2, 12:24] += rng.normal(0.55, 0.5, (n_c2, 12))
    mat[:n_c2, 24:] += rng.normal(0.25, 0.5, (n_c2, n_cols - 24))

    # Cluster 1 (bottom rows) slightly negative
    mat[n_c2:, :12] += rng.normal(-0.65, 0.45, (n_c1, 12))
    mat[n_c2:, 12:26] += rng.normal(-0.2, 0.45, (n_c1, 14))
    mat[n_c2:, 26:] += rng.normal(-0.35, 0.45, (n_c1, n_cols - 26))

    # Add realistic sporadic strong red/blue hotspots
    spots_hi = rng.random((n_rows, n_cols)) < 0.045
    mat[spots_hi] += rng.uniform(1.8, 3.6, spots_hi.sum())
    spots_lo = rng.random((n_rows, n_cols)) < 0.025
    mat[spots_lo] -= rng.uniform(1.4, 2.8, spots_lo.sum())
    mat = np.clip(mat, -4.5, 5.2)

    # Hierarchical clustering within each cluster for clean row blocks
    z_c2 = linkage(pdist(mat[:n_c2]), method="ward")
    ord_c2 = leaves_list(z_c2)
    z_c1 = linkage(pdist(mat[n_c2:]), method="ward")
    ord_c1 = leaves_list(z_c1) + n_c2
    row_order = np.concatenate([ord_c2, ord_c1])
    mat_ord = mat[row_order]

    z_rows = linkage(pdist(mat_ord), method="ward")
    z_cols = linkage(pdist(mat_ord.T), method="ward")
    col_order = leaves_list(z_cols)
    mat_ord = mat_ord[:, col_order]

    # Axes layout
    ax_rd = fig.add_axes([0.008, 0.040, 0.035, 0.148])
    ax_st = fig.add_axes([0.044, 0.040, 0.008, 0.148])
    ax_hm = fig.add_axes([0.053, 0.040, 0.378, 0.148])
    ax_cd = fig.add_axes([0.053, 0.189, 0.378, 0.029])

    # Row dendrogram (left)
    dendrogram(z_rows, orientation="left", ax=ax_rd, color_threshold=0, above_threshold_color="#111111", no_labels=True, link_color_func=lambda k: "#111111")
    ax_rd.set_ylim(ax_rd.get_ylim()[0], ax_rd.get_ylim()[1])
    for coll in ax_rd.collections:
        coll.set_linewidth(0.55)
    ax_rd.axis("off")

    # Cluster strip
    cluster_ids = np.array([2] * n_c2 + [1] * n_c1)
    for idx, cid in enumerate(cluster_ids):
        col = pal["c2"] if cid == 2 else pal["c1"]
        ax_st.add_patch(Rectangle((0, n_rows - 1 - idx), 1, 1, facecolor=col, edgecolor="none"))
    ax_st.set_xlim(0, 1)
    ax_st.set_ylim(0, n_rows)
    ax_st.axis("off")
    ax_st.text(0.5, -2.0, "簇群", fontsize=5.0, fontweight="bold", ha="center", va="top")

    # Column dendrogram (top)
    dendrogram(z_cols, orientation="top", ax=ax_cd, color_threshold=0, above_threshold_color="#111111", no_labels=True, link_color_func=lambda k: "#111111")
    for coll in ax_cd.collections:
        coll.set_linewidth(0.65)
    ax_cd.axis("off")

    # Heatmap
    im = ax_hm.imshow(mat_ord, aspect="auto", cmap=pal["cmap_m"], vmin=-4.5, vmax=4.8, interpolation="nearest")
    ax_hm.set_yticks([])
    ax_hm.set_xticks(np.arange(n_cols))
    feat_names = [f"F{i + 1:02d}" for i in range(n_cols)]
    ax_hm.set_xticklabels(feat_names, rotation=90, fontsize=4.6, fontweight="bold", color="#222222")
    ax_hm.tick_params(axis="x", length=0, pad=1.8)
    for sp in ax_hm.spines.values():
        sp.set_visible(False)

    fig.text(0.242, 0.221, "簇群区分度前 40 特征 (Z 分数)", ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#111111")

    # Colorbar & Cluster legend at top-right of M
    cax = fig.add_axes([0.436, 0.145, 0.0085, 0.044])
    cb = fig.colorbar(im, cax=cax)
    cb.outline.set_linewidth(0.4)
    cb.set_ticks([-4, -2, 0, 2, 4])
    cb.ax.tick_params(labelsize=5.0, length=1.5, pad=1.5)

    lg_ax = fig.add_axes([0.435, 0.197, 0.036, 0.034])
    lg_ax.set_xlim(0, 1)
    lg_ax.set_ylim(0, 1)
    lg_ax.axis("off")
    lg_ax.text(0.0, 0.96, "簇群", fontsize=5.3, fontweight="bold", va="top")
    for idx, (lbl, col) in enumerate([("1", pal["c1"]), ("2", pal["c2"])]):
        yy = 0.56 - idx * 0.34
        lg_ax.add_patch(Rectangle((0.02, yy - 0.12), 0.28, 0.24, facecolor=col, edgecolor="#222222", lw=0.35))
        lg_ax.text(0.40, yy, lbl, fontsize=5.0, va="center", fontweight="bold")


def _draw_panel_n(fig, pal):
    ax = fig.add_axes([0.395, 0.320, 0.072, 0.068])
    x = [0, 1]
    no_pain = np.array([31.0, 74.0])
    noc_pain = np.array([45.0, 11.0])
    neu_pain = np.array([24.0, 15.0])

    ax.bar(x, no_pain, width=0.58, color=pal["n0"], edgecolor="#111111", lw=1.0, label="无新增异常")
    ax.bar(x, noc_pain, bottom=no_pain, width=0.58, color=pal["n1"], edgecolor="#111111", lw=1.0, label="II 型波动")
    ax.bar(x, neu_pain, bottom=no_pain + noc_pain, width=0.58, color=pal["n2"], edgecolor="#111111", lw=1.0, label="I 型波动")

    ax.set_xlim(-0.55, 1.55)
    ax.set_ylim(0, 102)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["簇群 1", "簇群 2"], rotation=90, fontsize=6.6, fontweight="bold")
    ax.set_yticks([0, 25, 50, 75, 100])
    ax.tick_params(axis="y", labelsize=6.0, width=0.9, length=2.4)
    ax.set_ylabel("占比 (%)", fontsize=6.8, fontweight="bold", labelpad=2)
    ax.set_title("p = 0.0217", fontsize=7.6, fontweight="bold", pad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.0)
    ax.spines["bottom"].set_linewidth(1.0)

    handles, labels = ax.get_legend_handles_labels()
    fig.legend(
        handles[::-1],
        labels[::-1],
        loc="center left",
        bbox_to_anchor=(0.472, 0.354),
        frameon=False,
        fontsize=6.2,
        handlelength=1.1,
        handleheight=0.9,
        labelspacing=0.45,
    )


def _draw_panel_o(fig, pal):
    ax = fig.add_axes([0.578, 0.036, 0.095, 0.236])
    units = [
        ("抑制节点", 0.31),
        ("支撑单元", 0.28),
        ("混合节点", 0.24),
        ("基础单元", 0.22),
        ("预备单元", 0.21),
        ("传输节点", 0.20),
        ("筛选节点", 0.19),
        ("耦合单元", 0.18),
        ("控制节点", 0.16),
        ("调节节点", 0.15),
        ("接入单元", 0.13),
        ("终端单元", 0.11),
        ("外层节点", 0.09),
        ("基质节点", 0.07),
        ("定位单元", 0.05),
        ("连接单元", 0.04),
        ("框架单元", 0.02),
        ("核心节点", -0.02),
        ("辅助单元", -0.05),
        ("稳态节点", -0.10),
        ("表层单元", -0.14),
        ("呼吸通道", -0.19),
        ("分流单元", -0.22),
        ("缓冲节点", -0.25),
        ("星形单元", -0.27),
        ("反馈节点", -0.30),
        ("监测单元", -0.33),
        ("核心轴心", -0.35),
        ("外导节点", -0.37),
        ("采样节点", -0.39),
        ("滤过单元", -0.43),
        ("分支节点", -0.46),
        ("过渡单元", -0.48),
        ("传感节点", -0.52),
        ("调节通道", -0.55),
        ("主干单元", -0.58),
        ("屏蔽单元", -0.60),
        ("汇总单元", -0.63),
        ("边缘单元", -0.68),
        ("终端通道", -0.78),
    ]
    labels = [u[0] for u in units][::-1]
    vals = np.array([u[1] for u in units][::-1])
    y = np.arange(len(labels))

    ax.axvline(0.0, color="#222222", ls="--", lw=0.85, zorder=1)
    for yi, v in zip(y, vals):
        col = pal["lol_pos"] if v >= 0 else pal["lol_neg"]
        ax.plot([0.0, v], [yi, yi], color=col, lw=0.9, zorder=2)
        ax.scatter([v], [yi], s=14, color=col, edgecolors="none", zorder=3)

    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=4.8, fontweight="bold", color="#222222")
    ax.set_xlim(-0.88, 0.45)
    ax.set_ylim(-0.8, len(labels) - 0.1)
    ax.set_xticks([-0.8, -0.6, -0.4, -0.2, 0.0, 0.2, 0.4])
    ax.tick_params(axis="x", labelsize=5.4, width=0.8, length=2.4)
    ax.tick_params(axis="y", length=0, pad=2)
    ax.set_xlabel("log2(优势比)", fontsize=6.6, fontweight="bold", labelpad=2)

    ax.text(-0.04, len(labels) - 0.1, "偏向簇群 2", ha="right", va="bottom", fontsize=4.9, fontweight="bold", color="#111111")
    ax.text(0.04, len(labels) - 0.1, "偏向簇群 1", ha="left", va="bottom", fontsize=4.9, fontweight="bold", color="#111111")
    fig.text(0.618, 0.283, "簇群 1 与簇群 2 单元富集差异", ha="center", va="bottom", fontsize=6.8, fontweight="bold", color="#111111")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_linewidth(0.8)


def _draw_panel_p(fig, pal, rng):
    ax = fig.add_axes([0.746, 0.036, 0.244, 0.324])
    row_labels = [
        "波动A",
        "权重",
        "偏移",
        "温升",
        "模糊",
        "压差",
        "紊乱",
        "震荡",
        "延迟",
        "漂移A",
        "抖动",
        "失调",
        "衰减A",
        "跌落",
        "过载",
        "过热",
        "衰减B",
        "滞后",
        "峰值",
        "响应",
        "失衡",
        "反冲",
        "谐振",
        "阈值",
        "周期",
        "脉冲",
        "噪声",
        "饱和",
        "漂移B",
        "阻尼",
        "畸变",
        "泄漏",
        "增益",
        "漂移C",
        "失真",
        "阻塞",
        "中断",
        "超时",
        "回弹",
        "波动B",
        "闪烁",
        "弱化",
    ][::-1]
    n_rows = len(row_labels)
    n_cols = 30
    col_labels = [f"T{i + 1:02d}" for i in range(n_cols)]

    # Build significance mask matching original visual pattern
    sig_mask = np.zeros((n_rows, n_cols), dtype=bool)
    # Prominent red band near row "峰值"/"响应" (index ~23 from bottom)
    for c in [1, 2, 3, 5, 6, 9, 10, 11, 13, 14, 15, 19, 20, 21, 22, 23, 25, 27]:
        sig_mask[23, c] = True
    for c in [2, 5, 13, 16, 20, 22, 27, 29]:
        sig_mask[22, c] = True
    for c in [0, 3, 18, 25, 26]:
        sig_mask[21, c] = True
    # Scattered significant hits across other rows
    extra_pts = [
        (41, 2),
        (41, 14),
        (40, 18),
        (36, 7),
        (31, 4),
        (29, 0),
        (28, 12),
        (26, 2),
        (26, 28),
        (19, 0),
        (17, 17),
        (15, 16),
        (14, 29),
        (12, 20),
        (10, 23),
        (8, 0),
        (6, 15),
        (5, 2),
        (4, 21),
        (2, 17),
        (1, 29),
    ]
    for r, c in extra_pts:
        sig_mask[r, c] = True

    xs, ys = np.meshgrid(np.arange(n_cols), np.arange(n_rows))
    ns_m = ~sig_mask
    ax.scatter(xs[ns_m], ys[ns_m], s=6.5, color=pal["ns"], edgecolors="none", zorder=2)
    # Slight random size variation for significant dots like original |corr|
    sig_sizes = rng.uniform(22, 46, sig_mask.sum())
    ax.scatter(xs[sig_mask], ys[sig_mask], s=sig_sizes, color=pal["sig"], edgecolors="none", zorder=3)

    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(row_labels, fontsize=5.1, fontweight="bold", color="#222222")
    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(col_labels, rotation=90, fontsize=4.6, fontweight="bold", color="#222222")
    ax.set_xlim(-0.8, n_cols - 0.2)
    ax.set_ylim(-0.8, n_rows - 0.2)
    ax.tick_params(axis="both", length=0, pad=1.8)
    ax.grid(True, color="#F0F1F2", lw=0.4, zorder=0)
    for sp in ax.spines.values():
        sp.set_visible(False)

    fig.text(0.865, 0.397, "前 30 核心特征与指标关联分析", ha="center", va="bottom", fontsize=7.6, fontweight="bold", color="#111111")
    fig.text(0.988, 0.384, "FDR < 0.1 且 |corr| > 0.3", ha="right", va="bottom", fontsize=5.4, color="#222222")

    lg_ax = fig.add_axes([0.916, 0.363, 0.074, 0.020])
    lg_ax.set_xlim(0, 1)
    lg_ax.set_ylim(0, 1)
    lg_ax.axis("off")
    lg_ax.scatter([0.12], [0.72], s=9, color=pal["ns"])
    lg_ax.text(0.26, 0.72, "不显著", fontsize=4.9, va="center", color="#222222")
    lg_ax.scatter([0.12], [0.24], s=22, color=pal["sig"])
    lg_ax.text(0.26, 0.24, "显著", fontsize=4.9, va="center", color="#222222")


def main():
    rng = np.random.RandomState(202503)
    pal = _resolve_colors()

    # Exact aspect ratio lock to 2923x4076 (AR = 0.7171)
    fig = plt.figure(figsize=(11.5, 16.036), facecolor="#FFFFFF")

    # Invisible full-canvas corner anchors to prevent bbox_inches="tight" cropping from skewing AR
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_anchor.axis("off")
    ax_anchor.plot([0.0, 1.0], [0.0, 1.0], alpha=0.0)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)

    # Panel letters
    _panel_label(fig, 0.008, 0.992, "A")
    _panel_label(fig, 0.326, 0.992, "B")
    _panel_label(fig, 0.495, 0.992, "C")
    _panel_label(fig, 0.700, 0.992, "D")
    _panel_label(fig, 0.008, 0.806, "E")
    _panel_label(fig, 0.304, 0.806, "F")
    _panel_label(fig, 0.556, 0.806, "G")
    _panel_label(fig, 0.785, 0.806, "H")
    _panel_label(fig, 0.008, 0.602, "I")
    _panel_label(fig, 0.168, 0.602, "J")
    _panel_label(fig, 0.306, 0.602, "K")
    _panel_label(fig, 0.008, 0.409, "L")
    _panel_label(fig, 0.008, 0.242, "M")
    _panel_label(fig, 0.340, 0.409, "N")
    _panel_label(fig, 0.515, 0.305, "O")
    _panel_label(fig, 0.704, 0.409, "P")

    _draw_panel_a(fig, pal, rng)
    _draw_panel_b(fig, pal, rng)
    _draw_panel_c(fig, pal, rng)
    _draw_panel_d(fig, pal)
    _draw_panel_e(fig, pal)
    _draw_panel_f(fig, pal)
    _draw_panel_g(fig, pal)
    _draw_panel_h(fig, pal)
    _draw_panel_i(fig, pal, rng)
    _draw_panel_j(fig, pal, rng)
    _draw_panel_k(fig, pal, rng)
    _draw_panel_l(fig, pal, rng)
    _draw_panel_m(fig, pal, rng)
    _draw_panel_n(fig, pal)
    _draw_panel_o(fig, pal)
    _draw_panel_p(fig, pal, rng)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
