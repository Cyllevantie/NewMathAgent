"""
d00526 — 四子图双激励剂量-响应曲线（1:1 出版级纯代码复刻，中文脱敏）
原图出处：Cell Chemical Biology（AR = 2.610）
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch
import numpy as np
from scipy.optimize import curve_fit

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def hill_4pl(x, bottom, top, log_ec50, hill):
    """4 参数 Logistic (Hill) 剂量-响应曲线"""
    z = np.clip(-hill * (x - log_ec50), -40.0, 40.0)
    return bottom + (top - bottom) / (1.0 + np.exp(z))


def fit_hill_curve(x, y, p0, bounds):
    """稳定拟合 4PL 曲线并返回平滑采样点"""
    popt, _ = curve_fit(hill_4pl, x, y, p0=p0, bounds=bounds, maxfev=12000)
    xs = np.linspace(x.min(), x.max(), 200)
    ys = np.clip(hill_4pl(xs, *popt), 0.0, 1.0)
    return xs, ys


def resolve_colors():
    """默认严格采用原图采样色；换色模式下切换至指定调色盘/色图"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 5:
            c_high, c_mid, c_low = pal[0], pal[3], pal[2]
        elif len(pal) >= 3:
            c_high, c_mid, c_low = pal[0], pal[1], pal[2]
        else:
            c_high, c_mid, c_low = "#E64B35", "#3C5488", "#00A087"
        return {
            "high": c_high,
            "mid": c_mid,
            "low": c_low,
            "line_high": c_high,
            "line_mid": c_mid,
            "recolor": True,
        }
    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        c_high = matplotlib.colors.to_hex(cm(0.18))
        c_mid = matplotlib.colors.to_hex(cm(0.55))
        c_low = matplotlib.colors.to_hex(cm(0.88))
        return {
            "high": c_high,
            "mid": c_mid,
            "low": c_low,
            "line_high": c_high,
            "line_mid": c_mid,
            "recolor": True,
        }
    # 原图精确采样配色
    return {
        "high": "#4789C8",
        "mid": "#A0D8E6",
        "low": "#9A9795",
        "line_high": "#498BC8",
        "line_mid": "#79CCDE",
        "recolor": False,
    }


def build_datasets():
    """构建 4 个子图的剂量-响应数据（10 个对数浓度点）"""
    x = np.linspace(-8.0, -5.3, 10)
    return [
        # (group_idx, time_label, x_label, baseline_high, baseline_low, series_dict)
        {
            "group": "+激励A",
            "time": "24 h",
            "xlabel": r"激励A ($\log_{10}\,c$)",
            "base_high": 0.375,
            "base_low": None,
            "x": x,
            "high": (
                np.array([0.640, 0.658, 0.668, 0.680, 0.700, 0.728, 0.745, 0.758, 0.778, 0.785]),
                np.array([0.022, 0.020, 0.018, 0.020, 0.024, 0.032, 0.035, 0.038, 0.034, 0.042]),
                [0.63, 0.85, -6.5, 0.8],
                ([0.55, 0.75, -8.2, 0.2], [0.70, 1.00, -4.5, 4.0]),
            ),
            "mid": (
                np.array([0.092, 0.195, 0.298, 0.382, 0.452, 0.592, 0.672, 0.718, 0.758, 0.785]),
                np.array([0.025, 0.040, 0.075, 0.072, 0.088, 0.115, 0.100, 0.078, 0.068, 0.070]),
                [0.04, 0.82, -6.9, 1.1],
                ([0.0, 0.70, -8.0, 0.4], [0.20, 1.00, -5.8, 3.0]),
            ),
            "low": (
                np.array([0.018, 0.030, 0.065, 0.165, 0.292, 0.478, 0.575, 0.642, 0.688, 0.742]),
                np.array([0.010, 0.015, 0.025, 0.042, 0.068, 0.108, 0.122, 0.108, 0.085, 0.092]),
                [0.0, 0.78, -6.65, 1.3],
                ([0.0, 0.65, -7.8, 0.5], [0.08, 1.00, -5.5, 4.0]),
            ),
        },
        {
            "group": "+激励A",
            "time": "48 h",
            "xlabel": r"激励A ($\log_{10}\,c$)",
            "base_high": 0.712,
            "base_low": 0.028,
            "x": x,
            "high": (
                np.array([0.842, 0.850, 0.860, 0.870, 0.880, 0.892, 0.902, 0.908, 0.912, 0.902]),
                np.array([0.022, 0.018, 0.018, 0.020, 0.020, 0.022, 0.022, 0.020, 0.020, 0.025]),
                [0.83, 0.93, -6.8, 0.8],
                ([0.75, 0.88, -8.5, 0.2], [0.87, 1.00, -4.8, 4.0]),
            ),
            "mid": (
                np.array([0.095, 0.212, 0.352, 0.482, 0.608, 0.708, 0.788, 0.835, 0.878, 0.892]),
                np.array([0.028, 0.068, 0.115, 0.135, 0.185, 0.165, 0.128, 0.095, 0.062, 0.048]),
                [0.02, 0.92, -7.1, 1.05],
                ([0.0, 0.80, -8.0, 0.4], [0.15, 1.00, -5.8, 3.0]),
            ),
            "low": (
                np.array([0.008, 0.022, 0.036, 0.092, 0.182, 0.382, 0.518, 0.582, 0.702, 0.775]),
                np.array([0.006, 0.010, 0.016, 0.035, 0.065, 0.128, 0.142, 0.140, 0.115, 0.115]),
                [0.0, 0.84, -6.45, 1.2],
                ([0.0, 0.65, -7.5, 0.4], [0.05, 1.00, -5.2, 4.0]),
            ),
        },
        {
            "group": "+激励B",
            "time": "24 h",
            "xlabel": r"激励B ($\log_{10}\,c$)",
            "base_high": 0.375,
            "base_low": None,
            "x": x,
            "high": (
                np.array([0.402, 0.422, 0.460, 0.532, 0.618, 0.672, 0.758, 0.822, 0.870, 0.885]),
                np.array([0.038, 0.052, 0.072, 0.118, 0.135, 0.118, 0.095, 0.068, 0.048, 0.045]),
                [0.37, 0.94, -6.75, 1.0],
                ([0.25, 0.82, -7.8, 0.4], [0.44, 1.00, -5.5, 3.0]),
            ),
            "mid": (
                np.array([0.002, 0.005, 0.018, 0.038, 0.342, 0.802, 0.912, 0.940, 0.948, 0.945]),
                np.array([0.004, 0.005, 0.012, 0.025, 0.300, 0.142, 0.055, 0.030, 0.025, 0.026]),
                [0.0, 0.95, -6.72, 4.0],
                ([0.0, 0.88, -7.3, 1.8], [0.05, 1.00, -6.2, 8.0]),
            ),
            "low": (
                np.array([0.002, 0.008, 0.028, 0.392, 0.822, 0.955, 0.958, 0.958, 0.955, 0.950]),
                np.array([0.004, 0.006, 0.018, 0.258, 0.148, 0.030, 0.022, 0.022, 0.024, 0.026]),
                [0.0, 0.96, -7.05, 4.2],
                ([0.0, 0.90, -7.6, 2.0], [0.05, 1.00, -6.6, 8.0]),
            ),
        },
        {
            "group": "+激励B",
            "time": "48 h",
            "xlabel": r"激励B ($\log_{10}\,c$)",
            "base_high": 0.712,
            "base_low": 0.025,
            "x": x,
            "high": (
                np.array([0.718, 0.728, 0.730, 0.752, 0.790, 0.842, 0.892, 0.912, 0.922, 0.920]),
                np.array([0.030, 0.032, 0.038, 0.052, 0.062, 0.055, 0.042, 0.028, 0.024, 0.025]),
                [0.71, 0.94, -6.62, 1.8],
                ([0.65, 0.88, -7.5, 0.6], [0.75, 1.00, -5.8, 5.0]),
            ),
            "mid": (
                np.array([0.022, 0.004, 0.012, 0.048, 0.492, 0.828, 0.912, 0.940, 0.942, 0.942]),
                np.array([0.010, 0.005, 0.010, 0.032, 0.315, 0.130, 0.052, 0.028, 0.024, 0.025]),
                [0.01, 0.95, -6.80, 4.2],
                ([0.0, 0.88, -7.3, 1.8], [0.05, 1.00, -6.3, 8.0]),
            ),
            "low": (
                np.array([0.004, 0.003, 0.020, 0.462, 0.828, 0.962, 0.965, 0.968, 0.968, 0.966]),
                np.array([0.005, 0.004, 0.015, 0.285, 0.138, 0.026, 0.020, 0.018, 0.018, 0.020]),
                [0.0, 0.97, -7.08, 4.5],
                ([0.0, 0.92, -7.5, 2.0], [0.04, 1.00, -6.7, 8.5]),
            ),
        },
    ]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors()
    datasets = build_datasets()

    # 目标宽高比 AR = 2.610（2070 x 793）
    fig = plt.figure(figsize=(10.44, 4.00), facecolor="#FFFFFF")

    # 精确对齐原图各子图位置（figure 归一化坐标）
    ax_w = 0.153
    ax_h = 0.485
    ax_y = 0.195
    x_positions = [0.101, 0.285, 0.483, 0.666]

    axes = []
    edge_col = "#1A1A1A"

    for idx, (xp, ds) in enumerate(zip(x_positions, datasets)):
        ax = fig.add_axes([xp, ax_y, ax_w, ax_h])
        axes.append(ax)

        # 基线水平参考线（先画在底层）
        ax.axhline(
            ds["base_high"],
            color=colors["line_high"],
            linewidth=1.55,
            zorder=1,
            solid_capstyle="butt",
        )
        if ds["base_low"] is not None:
            ax.axhline(
                ds["base_low"],
                color=colors["line_mid"],
                linewidth=1.55,
                zorder=1,
                solid_capstyle="butt",
            )

        # 绘制三组曲线（低 -> 中 -> 高，与原图层次一致）
        x = ds["x"]
        for key in ("low", "mid", "high"):
            y, yerr, p0, bounds = ds[key]
            xs, ys = fit_hill_curve(x, y, p0, bounds)
            curve_col = colors[key] if colors["recolor"] else edge_col
            curve_lw = 1.35 if colors["recolor"] else 0.95

            ax.plot(xs, ys, color=curve_col, linewidth=curve_lw, zorder=2)

            # 误差棒（无端帽，细实线）
            y_lo = np.minimum(yerr, y)
            y_hi = np.minimum(yerr, 1.0 - y)
            ax.errorbar(
                x,
                y,
                yerr=[y_lo, y_hi],
                fmt="none",
                ecolor=curve_col if colors["recolor"] else edge_col,
                elinewidth=0.90 if colors["recolor"] else 0.78,
                capsize=0,
                zorder=3,
            )

            # 圆形数据点（黑色描边）
            ax.scatter(
                x,
                y,
                s=34,
                facecolor=colors[key],
                edgecolor=edge_col,
                linewidth=0.80,
                zorder=4,
            )

        # 坐标轴与刻度设置
        ax.set_xlim(-9.0, -5.0)
        ax.set_ylim(0.0, 1.0)
        ax.set_xticks([-9, -7, -5])
        ax.set_xticklabels(["-9", "-7", "-5"], fontsize=10.2, color="#111111")
        ax.set_yticks([0.0, 0.5, 1.0])
        if idx == 0:
            ax.set_yticklabels(["0.0", "0.5", "1.0"], fontsize=10.2, color="#111111")
            ax.set_ylabel("失效率", fontsize=11.0, labelpad=7, color="#111111")
        else:
            ax.set_yticklabels([])

        ax.set_xlabel(ds["xlabel"], fontsize=10.8, labelpad=5, color="#111111")

        # 子图上方时间标签（24 h / 48 h）
        ax.text(
            0.5,
            1.040,
            ds["time"],
            transform=ax.transAxes,
            ha="center",
            va="bottom",
            fontsize=11.0,
            color="#111111",
        )

        # 简洁 L 型坐标框（无顶/右边框）
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(1.02)
        ax.spines["bottom"].set_linewidth(1.02)
        ax.spines["left"].set_color("#111111")
        ax.spines["bottom"].set_color("#111111")
        ax.tick_params(axis="both", which="major", direction="out", length=5.0, width=1.02, color="#111111")

        # 让 y=0 的数据点与底轴完整显现不被裁剪
        for coll in ax.collections:
            coll.set_clip_on(False)
        for line in ax.lines[1:]:
            line.set_clip_on(False)

    # 左上角子图编号 F
    fig.text(0.036, 0.892, "F", fontsize=20.0, fontweight="bold", ha="left", va="center", color="#000000")

    # 顶部总标题与分组横线（Figure 坐标精确排布）
    left_all = x_positions[0]
    right_all = x_positions[3] + ax_w
    mid_all = 0.5 * (left_all + right_all)
    fig.text(mid_all, 0.862, "系统S1 失效率响应", fontsize=12.0, ha="center", va="center", color="#111111")

    # 总横线
    fig.add_artist(
        Line2D([left_all, right_all], [0.822, 0.822], color="#111111", linewidth=0.95, transform=fig.transFigure)
    )

    # 组 1（+激励A）横线与标签
    g1_l, g1_r = x_positions[0], x_positions[1] + ax_w
    fig.text(0.5 * (g1_l + g1_r), 0.788, "+激励A", fontsize=11.4, ha="center", va="center", color="#111111")
    fig.add_artist(
        Line2D([g1_l, g1_r], [0.755, 0.755], color="#111111", linewidth=0.95, transform=fig.transFigure)
    )

    # 组 2（+激励B）横线与标签
    g2_l, g2_r = x_positions[2], x_positions[3] + ax_w
    fig.text(0.5 * (g2_l + g2_r), 0.788, "+激励B", fontsize=11.4, ha="center", va="center", color="#111111")
    fig.add_artist(
        Line2D([g2_l, g2_r], [0.755, 0.755], color="#111111", linewidth=0.95, transform=fig.transFigure)
    )

    # 右侧图例（调控量M）
    legend_handles = [
        Line2D(
            [0], [0],
            color=colors["high"] if colors["recolor"] else edge_col,
            linewidth=1.1,
            marker="o",
            markersize=6.2,
            markerfacecolor=colors["high"],
            markeredgecolor=edge_col,
            markeredgewidth=0.80,
            label="2000",
        ),
        Line2D(
            [0], [0],
            color=colors["mid"] if colors["recolor"] else edge_col,
            linewidth=1.1,
            marker="o",
            markersize=6.2,
            markerfacecolor=colors["mid"],
            markeredgecolor=edge_col,
            markeredgewidth=0.80,
            label="200",
        ),
        Line2D(
            [0], [0],
            color=colors["low"] if colors["recolor"] else edge_col,
            linewidth=1.1,
            marker="o",
            markersize=6.2,
            markerfacecolor=colors["low"],
            markeredgecolor=edge_col,
            markeredgewidth=0.80,
            label="0",
        ),
    ]
    leg = fig.legend(
        handles=legend_handles,
        title="调控量M (级)",
        loc="center left",
        bbox_to_anchor=(0.862, 0.530),
        frameon=False,
        handlelength=1.8,
        handletextpad=0.55,
        labelspacing=0.45,
        fontsize=10.8,
        title_fontsize=10.8,
    )
    leg._legend_box.align = "left"

    # 第 4 子图右侧基线注释及两条弯曲箭头（精确对应 y=0.712 与 y=0.025）
    ax4 = axes[3]
    note_x = 0.785
    note_y = 0.365
    fig.text(
        note_x,
        note_y,
        "单独施加\n调控量时的\n基线失效率",
        ha="left",
        va="center",
        fontsize=8.6,
        linespacing=1.24,
        color="#111111",
    )

    # 将 ax4 内部基线点转换为 figure 坐标，绘制顺滑短弯箭头（避免横穿陡峭主曲线）
    to_fig = fig.transFigure.inverted()
    p_top_target = to_fig.transform(ax4.transData.transform((-6.15, 0.712)))
    p_bot_target = to_fig.transform(ax4.transData.transform((-6.15, 0.025)))

    arrow_top = FancyArrowPatch(
        posA=(note_x - 0.005, note_y + 0.056),
        posB=(p_top_target[0], p_top_target[1] - 0.010),
        connectionstyle="arc3,rad=0.26",
        arrowstyle="-|>,head_length=3.8,head_width=2.1",
        linewidth=0.78,
        color="#111111",
        transform=fig.transFigure,
        zorder=6,
    )
    arrow_bot = FancyArrowPatch(
        posA=(note_x - 0.005, note_y - 0.058),
        posB=(p_bot_target[0], p_bot_target[1] + 0.010),
        connectionstyle="arc3,rad=-0.26",
        arrowstyle="-|>,head_length=3.8,head_width=2.1",
        linewidth=0.78,
        color="#111111",
        transform=fig.transFigure,
        zorder=6,
    )
    fig.add_artist(arrow_top)
    fig.add_artist(arrow_bot)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
