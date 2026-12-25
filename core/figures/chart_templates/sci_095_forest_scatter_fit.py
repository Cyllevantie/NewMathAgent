from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette


def _configure_fonts() -> None:
    plt.rcParams["font.sans-serif"] = [
        "Microsoft YaHei",
        "SimHei",
        "Noto Sans CJK SC",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors() -> dict[str, str]:
    use_dynamic = bool(
        os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS")
    )
    if use_dynamic:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        c_teal, c_ochre, c_blue, c_navy, c_green, c_plum = pal[:6]
        if os.environ.get("NMA_FIG_CMAP"):
            cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
            c_teal = matplotlib.colors.to_hex(cmap(0.45))
            c_navy = matplotlib.colors.to_hex(cmap(0.15))
        return {
            "cs": c_blue,
            "long": c_plum,
            "cohort": c_teal,
            "quad": c_ochre,
            "weighted": c_navy,
            "prosp": c_green,
            "missing": "#D1D2D4",
        }
    return {
        "cs": "#5899C5",       # steel blue (原图横截面)
        "long": "#8C4259",     # muted plum (原图纵向效应)
        "cohort": "#058D8C",   # deep teal (原图主色/批次效应/90.8%)
        "quad": "#CC6100",     # burnt ochre (原图非线性二阶效应)
        "weighted": "#0E148E", # deep navy (原图加权样本/2.8%)
        "prosp": "#1D7027",    # forest green (原图前瞻样本)
        "missing": "#D1D2D4",  # light gray (原图缺失段)
    }


def _build_data():
    # 31 desanitized systems / ML / operations modeling indicators (top -> bottom)
    labels = [
        "能耗波动率",
        "基准响应速率",
        "资源占用比",
        "冗余缓存占比",
        "周期相位偏移",
        "高频触发频次",
        "异常告警频次",
        "越界回退次数",
        "稳态吞吐量",
        "有效负载率",
        "峰值抗压强度",
        "基线特征维度",
        "通信阻断频次",
        "级联故障数",
        "调度规则数",
        "综合健康度",
        "匹配错误率",
        "高负荷运行时长",
        "采样脉冲率",
        "响应时延(长尾)",
        "偏置补偿系数",
        "系统稳态压力",
        "休眠持续时长",
        "重传触发频次",
        "抖动离散度",
        "衰减滞后频次",
        "低效空闲频次",
        "稀疏特征密度",
        "迭代收敛速率",
        "流量注入强度",
        "全局权重均值",
    ]

    # Model A1/A2: Cross-sectional (beta_CS) and Longitudinal (beta_L)
    b_cs = np.array([
        0.004, -0.013, 0.005, -0.011, 0.011, -0.001, -0.015, 0.007,
        -0.042, 0.009, -0.023, -0.014, 0.014, 0.016, 0.032, -0.001,
        0.012, -0.007, 0.001, 0.034, 0.000, 0.041, 0.008, 0.014,
        -0.014, -0.016, -0.014, 0.009, -0.018, -0.016, -0.003,
    ])
    b_l = np.array([
        -0.015, -0.015, 0.000, -0.014, 0.007, -0.003, -0.005, 0.008,
        -0.048, -0.001, -0.033, -0.010, 0.019, 0.028, 0.012, -0.010,
        0.000, 0.004, -0.006, 0.050, 0.005, 0.036, 0.001, -0.003,
        -0.008, -0.003, -0.003, 0.008, -0.016, 0.000, -0.005,
    ])

    # Model A3: Cohort / Batch drift effect (beta_C)
    b_c = np.array([
        -0.021, -0.004, 0.002, -0.006, 0.000, -0.004, 0.008, -0.001,
        -0.010, -0.009, -0.012, 0.000, 0.011, 0.010, -0.019, -0.011,
        -0.010, 0.011, -0.008, 0.015, 0.005, -0.004, -0.007, -0.015,
        0.004, 0.010, 0.008, 0.002, 0.001, 0.019, 0.002,
    ])
    se_c = np.full(len(labels), 0.0009)

    # Model A4: Nonlinear quadratic effect (beta_Q) + 95% CI half-width
    b_q = np.array([
        0.00010, 0.00028, -0.00013, 0.00036, -0.00029, -0.00044, 0.00026, 0.00053,
        0.00072, 0.00022, 0.00168, -0.00038, -0.00013, 0.00084, 0.00050, -0.00063,
        0.00046, -0.00046, 0.00093, -0.00005, 0.00031, 0.00086, -0.00002, -0.00010,
        0.00042, 0.00110, 0.00056, -0.00038, -0.00142, 0.00140, -0.00031,
    ])
    ci_q = np.array([
        0.00016, 0.00012, 0.00012, 0.00012, 0.00024, 0.00026, 0.00024, 0.00026,
        0.00050, 0.00028, 0.00016, 0.00012, 0.00024, 0.00034, 0.00028, 0.00026,
        0.00024, 0.00026, 0.00034, 0.00024, 0.00022, 0.00024, 0.00020, 0.00012,
        0.00024, 0.00028, 0.00024, 0.00026, 0.00024, 0.00026, 0.00014,
    ])

    # Model A5: Participation / Sampling bias (beta_W weighted, beta_CS, beta_prosp)
    b_w_wt = np.array([
        -0.003, -0.017, 0.008, -0.015, 0.013, -0.006, -0.012, 0.009,
        -0.049, 0.010, -0.030, -0.020, 0.015, 0.015, 0.038, -0.017,
        0.014, -0.012, 0.002, 0.037, 0.002, 0.038, 0.005, 0.016,
        -0.011, -0.009, -0.012, 0.011, -0.024, -0.014, -0.003,
    ])
    b_w_cs = b_cs.copy()
    b_w_pr = np.array([
        0.010, -0.006, 0.004, -0.008, 0.010, 0.002, -0.014, 0.007,
        -0.035, 0.009, -0.016, -0.007, 0.012, 0.012, 0.024, 0.004,
        0.008, -0.004, -0.001, 0.030, 0.001, 0.041, 0.007, 0.014,
        -0.014, -0.018, -0.010, 0.010, -0.011, -0.016, 0.000,
    ])

    return labels, b_cs, b_l, b_c, se_c, b_q, ci_q, b_w_wt, b_w_cs, b_w_pr


def _clean_panel_axes(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.grid(axis="x", color="#EAEBEB", linewidth=0.9, zorder=0)
    ax.grid(axis="y", color="#F2F3F3", linewidth=0.6, zorder=0)
    ax.axvline(0, color="#A8AAAC", linestyle=(0, (5, 3)), linewidth=1.0, zorder=1)
    ax.tick_params(axis="x", length=0, pad=6, labelsize=9.2, colors="#1F2937")
    ax.tick_params(axis="y", length=0, pad=6, labelsize=9.0, colors="#111827")


def main() -> None:
    _configure_fonts()
    pal = _resolve_colors()
    labels, b_cs, b_l, b_c, se_c, b_q, ci_q, b_w_wt, b_w_cs, b_w_pr = _build_data()

    n = len(labels)
    y = np.arange(n)[::-1]  # row 0 at top

    fig = plt.figure(figsize=(13.5, 6.2), facecolor="#FFFFFF")
    gs = GridSpec(
        1, 5,
        width_ratios=[1.02, 0.92, 0.90, 1.00, 0.31],
        wspace=0.05,
        left=0.115,
        right=0.945,
        top=0.79,
        bottom=0.105,
    )

    axes = [fig.add_subplot(gs[0, i]) for i in range(5)]
    ax1, ax2, ax3, ax4, ax5 = axes

    # -------------------------------------------------------------
    # Panel 1: Model A1/A2 (Cross-sectional vs Longitudinal)
    # -------------------------------------------------------------
    _clean_panel_axes(ax1)
    for yi, x1, x2 in zip(y, b_cs, b_l):
        ax1.plot([x1, x2], [yi, yi], color="#1F2937", linewidth=1.05, zorder=2)
    ax1.scatter(b_l, y, s=66, color=pal["long"], edgecolor="#FFFFFF", linewidth=0.35, zorder=3, label="纵向跟踪效应")
    ax1.scatter(b_cs, y, s=66, color=pal["cs"], edgecolor="#FFFFFF", linewidth=0.35, zorder=4, label="横截面效应")

    ax1.set_yticks(y)
    ax1.set_yticklabels(labels)
    ax1.set_ylim(-0.7, n - 0.3)
    ax1.set_xlim(-0.056, 0.056)
    ax1.set_xticks([-0.050, -0.025, 0.0, 0.025, 0.050])
    ax1.set_xticklabels(["−0.050", "−0.025", "0", "0.025", "0.050"])
    ax1.set_xlabel(r"$\beta_{\mathrm{CS}}/\beta_{\mathrm{L}}$", fontsize=11.5, labelpad=6, color="#111827")

    # -------------------------------------------------------------
    # Panel 2: Model A3 (Batch / Cohort drift effect)
    # -------------------------------------------------------------
    _clean_panel_axes(ax2)
    ax2.errorbar(
        b_c, y, xerr=se_c, fmt="o",
        color=pal["cohort"], ecolor=pal["cohort"], elinewidth=1.0, capsize=0,
        markersize=7.6, markeredgecolor="#FFFFFF", markeredgewidth=0.3, zorder=3,
        label="批次漂移效应",
    )
    ax2.set_yticks(y)
    ax2.set_yticklabels([])
    ax2.set_ylim(-0.7, n - 0.3)
    ax2.set_xlim(-0.025, 0.025)
    ax2.set_xticks([-0.02, -0.01, 0.0, 0.01, 0.02])
    ax2.set_xticklabels(["−0.02", "−0.01", "0", "0.01", "0.02"])
    ax2.set_xlabel(r"$\beta_{\mathrm{C}}$", fontsize=11.5, labelpad=6, color="#111827")

    # -------------------------------------------------------------
    # Panel 3: Model A4 (Nonlinear quadratic effect)
    # -------------------------------------------------------------
    _clean_panel_axes(ax3)
    ax3.errorbar(
        b_q, y, xerr=ci_q, fmt="o",
        color=pal["quad"], ecolor=pal["quad"], elinewidth=1.2, capsize=0,
        markersize=7.6, markeredgecolor="#FFFFFF", markeredgewidth=0.3, zorder=3,
        label="非线性二阶效应",
    )
    ax3.set_yticks(y)
    ax3.set_yticklabels([])
    ax3.set_ylim(-0.7, n - 0.3)
    ax3.set_xlim(-0.00175, 0.00195)
    ax3.set_xticks([-0.001, 0.0, 0.001])
    ax3.set_xticklabels(["−0.001", "0", "0.001"])
    ax3.set_xlabel(r"$\beta_{\mathrm{Q}}$", fontsize=11.5, labelpad=6, color="#111827")

    # -------------------------------------------------------------
    # Panel 4: Model A5 (Sampling / Participation bias)
    # -------------------------------------------------------------
    _clean_panel_axes(ax4)
    for yi, xw, xc, xp in zip(y, b_w_wt, b_w_cs, b_w_pr):
        ax4.plot([min(xw, xc, xp), max(xw, xc, xp)], [yi, yi], color="#1F2937", linewidth=0.95, zorder=2)
    ax4.scatter(b_w_cs, y, s=64, color=pal["cs"], edgecolor="#FFFFFF", linewidth=0.35, zorder=3, label="横截面效应")
    ax4.scatter(b_w_pr, y, s=64, color=pal["prosp"], edgecolor="#FFFFFF", linewidth=0.35, zorder=4, label="前瞻样本效应")
    ax4.scatter(b_w_wt, y, s=64, color=pal["weighted"], edgecolor="#FFFFFF", linewidth=0.35, zorder=5, label="加权样本效应")

    ax4.set_yticks(y)
    ax4.set_yticklabels([])
    ax4.set_ylim(-0.7, n - 0.3)
    ax4.set_xlim(-0.058, 0.048)
    ax4.set_xticks([-0.050, -0.025, 0.0, 0.025])
    ax4.set_xticklabels(["−0.050", "−0.025", "0", "0.025"])
    ax4.set_xlabel(r"$\beta_{\mathrm{W}}/\beta_{\mathrm{CS}}$", fontsize=11.5, labelpad=6, color="#111827")

    # -------------------------------------------------------------
    # Panel 5: Relative contribution stacked bar (0..100%)
    # -------------------------------------------------------------
    ax5.spines["top"].set_visible(False)
    ax5.spines["left"].set_visible(False)
    ax5.spines["bottom"].set_visible(False)
    ax5.spines["right"].set_visible(False)

    v_wt = 2.8
    v_pr = 0.6
    v_quad = 0.8
    v_cohort = 90.8
    v_miss = 5.0

    bx = 0.0
    bw = 0.84
    ax5.bar(bx, v_wt, width=bw, color=pal["weighted"], edgecolor="none")
    ax5.bar(bx, v_pr, width=bw, bottom=v_wt, color=pal["prosp"], edgecolor="none")
    ax5.bar(bx, v_quad, width=bw, bottom=v_wt + v_pr, color=pal["quad"], edgecolor="none")
    ax5.bar(bx, v_cohort, width=bw, bottom=v_wt + v_pr + v_quad, color=pal["cohort"], edgecolor="none")
    ax5.bar(bx, v_miss, width=bw, bottom=v_wt + v_pr + v_quad + v_cohort, color=pal["missing"], edgecolor="none")

    ax5.text(bx, v_wt * 0.5, "2.8%", ha="center", va="center", color="#FFFFFF", fontsize=9.2, fontweight="bold")
    ax5.text(bx, v_wt + v_pr + v_quad + v_cohort * 0.5, "90.8%", ha="center", va="center", color="#FFFFFF", fontsize=9.8, fontweight="bold")
    ax5.text(bx, v_wt + v_pr + v_quad + v_cohort + v_miss * 0.5, "缺失", ha="center", va="center", color="#1F2937", fontsize=8.8)

    ax5.set_xlim(-0.48, 0.48)
    ax5.set_ylim(-0.8, 101.2)
    ax5.set_xticks([])
    ax5.yaxis.tick_right()
    ax5.yaxis.set_label_position("right")
    ax5.set_yticks([0, 25, 50, 75, 100])
    ax5.tick_params(axis="y", length=0, pad=5, labelsize=9.2, colors="#111827")
    ax5.set_ylabel("解释方差占比 (%)", fontsize=10.5, rotation=-90, labelpad=15, color="#111827")

    # -------------------------------------------------------------
    # Column Headers & Clean Top Legends aligned with each panel
    # -------------------------------------------------------------
    def _panel_header(ax: plt.Axes, title: str, subtitle: str) -> None:
        bbox = ax.get_position()
        cx = 0.5 * (bbox.x0 + bbox.x1)
        fig.text(cx, 0.954, title, ha="center", va="bottom", fontsize=11.8, fontweight="bold", color="#111827")
        fig.text(cx, 0.913, subtitle, ha="center", va="bottom", fontsize=9.4, color="#374151")

    _panel_header(ax1, "模型 A1/A2", "线性主效应")
    _panel_header(ax2, "模型 A3", "批次漂移效应")
    _panel_header(ax3, "模型 A4", "非线性效应")
    _panel_header(ax4, "模型 A5", "抽样偏差效应")
    _panel_header(ax5, "相对贡献", "")

    # Panel 1 legend (2 stacked items)
    h1_cs = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["cs"], markersize=8.8, label="横截面效应")
    h1_l = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["long"], markersize=8.8, label="纵向跟踪效应")
    ax1.legend(
        handles=[h1_cs, h1_l], loc="lower center", bbox_to_anchor=(0.50, 1.025),
        frameon=False, fontsize=9.0, handletextpad=0.35, labelspacing=0.40,
    )

    # Panel 2 legend
    h2_c = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["cohort"], markersize=8.8, label="批次漂移效应")
    ax2.legend(
        handles=[h2_c], loc="lower center", bbox_to_anchor=(0.50, 1.045),
        frameon=False, fontsize=9.0, handletextpad=0.35,
    )

    # Panel 3 legend
    h3_q = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["quad"], markersize=8.8, label="非线性二阶效应")
    ax3.legend(
        handles=[h3_q], loc="lower center", bbox_to_anchor=(0.50, 1.045),
        frameon=False, fontsize=9.0, handletextpad=0.35,
    )

    # Panel 4 legend (3 stacked items)
    h4_wt = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["weighted"], markersize=8.8, label="加权样本效应")
    h4_cs = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["cs"], markersize=8.8, label="横截面效应")
    h4_pr = plt.Line2D([0], [0], marker="o", color="w", markerfacecolor=pal["prosp"], markersize=8.8, label="前瞻样本效应")
    ax4.legend(
        handles=[h4_wt, h4_cs, h4_pr], loc="lower center", bbox_to_anchor=(0.50, 1.008),
        frameon=False, fontsize=8.8, handletextpad=0.35, labelspacing=0.22,
    )

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (
        sys.argv[1] if len(sys.argv) > 1 else "d00095.png"
    )
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
