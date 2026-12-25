import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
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
    default_violins = [
        "#9EC4D6",  # 类别A: 柔雾蓝
        "#D49A7D",  # 类别B: 柔陶棕
        "#E5B6D3",  # 类别C: 柔粉紫
        "#F7C479",  # 类别D: 柔杏黄
        "#D9CBE3",  # 类别E: 柔薰衣草
        "#D6C28F",  # 类别F: 柔卡其
    ]
    default_derived = "#F0A246"
    default_native = "#88A4D4"
    default_median = "#EF5239"
    default_box = "#6A6F70"

    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        if len(pal) < 8:
            pal = list(pal) + list(get_palette("npg"))
        violins = [pal[i % len(pal)] for i in range(6)]
        derived = pal[1 % len(pal)]
        native = pal[0 % len(pal)]
        median = pal[3 % len(pal)] if len(pal) > 3 else "#C0392B"
        box_col = "#4A4E52"
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        violins = [cmap(v) for v in np.linspace(0.15, 0.88, 6)]
        derived = cmap(0.85)
        native = cmap(0.22)
        median = cmap(0.95)
        box_col = "#4A4E52"
    else:
        violins = default_violins
        derived = default_derived
        native = default_native
        median = default_median
        box_col = default_box

    return violins, derived, native, median, box_col


def _build_data():
    # 每组包含: (派生态数据数组, 原生态数据数组, 小提琴最大半宽, KDE带宽调整)
    groups = [
        # 类别A
        (
            np.array([0.425]),
            np.array([
                0.024, 0.041, 0.058,
                0.125, 0.136, 0.168, 0.175, 0.185,
                0.260, 0.288, 0.295, 0.308,
                0.365, 0.435, 0.482, 0.512,
                0.562, 0.618, 0.642,
            ]),
            0.39,
            1.02,
        ),
        # 类别B
        (
            np.array([
                0.090, 0.190, 0.200, 0.210,
                0.340, 0.400, 0.410, 0.420,
                0.450, 0.460, 0.480, 0.490,
                0.550, 0.590, 0.620, 0.660,
                0.665, 0.675, 0.820, 0.920,
            ]),
            np.array([0.560, 0.605, 0.635]),
            0.40,
            1.0,
        ),
        # 类别C
        (
            np.array([0.450, 0.535, 0.630, 0.640, 0.655]),
            np.array([
                0.075, 0.130, 0.145, 0.195, 0.210, 0.215, 0.220, 0.225,
                0.285, 0.295, 0.335, 0.350, 0.370, 0.390, 0.420, 0.430,
                0.450, 0.470, 0.495, 0.505, 0.525, 0.565, 0.585, 0.600,
                0.620, 0.635, 0.655, 0.680, 0.700, 0.715, 0.725, 0.730,
                0.755, 0.800, 0.835, 0.840, 0.955,
            ]),
            0.40,
            1.0,
        ),
        # 类别D
        (
            np.array([0.300]),
            np.array([0.530, 0.735, 0.760]),
            0.39,
            1.08,
        ),
        # 类别E
        (
            np.array([]),
            np.array([0.150, 0.590, 0.600, 0.700, 0.735, 0.760]),
            0.39,
            0.70,
        ),
        # 类别F
        (
            np.array([]),
            np.array([
                0.385, 0.535, 0.580, 0.655, 0.685,
                0.740, 0.750, 0.765, 0.795, 0.825, 0.895,
            ]),
            0.38,
            0.95,
        ),
    ]
    return groups


def _compute_jitter(vals, side, seed, x_min=0.055, x_max=0.22):
    if len(vals) == 0:
        return np.array([])
    rng = np.random.default_rng(seed)
    # 沿原图样式做轻度确定性横向分散：靠近中心线处略少、中间均匀分散
    s = np.sort(vals)
    offsets = np.zeros_like(s, dtype=float)
    for idx in range(len(s)):
        # 对近邻数值适当错开以避免重叠
        base = rng.uniform(x_min, x_max)
        if idx > 0 and abs(s[idx] - s[idx - 1]) < 0.032:
            if abs(base - offsets[idx - 1]) < 0.055:
                base = x_min + (offsets[idx - 1] - x_min + 0.095) % (x_max - x_min)
        offsets[idx] = base
    # 恢复原顺序
    inv = np.argsort(np.argsort(vals))
    return side * offsets[inv]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    violin_colors, derived_color, native_color, median_color, box_color = _resolve_colors()
    groups = _build_data()
    labels = ["类别A", "类别B", "类别C", "类别D", "类别E", "类别F"]

    fig = plt.figure(figsize=(8.42, 6.37), dpi=240, facecolor="#FFFFFF")
    # 精准对齐原图坐标轴位置: left=0.221, right=0.771, bottom=0.187, top=0.912
    ax = fig.add_axes([0.221, 0.187, 0.550, 0.725], facecolor="#FFFFFF")

    for i, (d_vals, n_vals, half_w, bw_scale) in enumerate(groups):
        all_vals = np.concatenate([d_vals, n_vals]) if len(d_vals) else n_vals.copy()
        y_min, y_max = float(all_vals.min()), float(all_vals.max())

        # KDE 小提琴轮廓（严格截断在 [min, max] 范围内）
        kde = gaussian_kde(all_vals)
        kde.set_bandwidth(kde.factor * bw_scale)
        ys = np.linspace(y_min, y_max, 260)
        dens = kde(ys)
        if dens.max() > 0:
            dens = dens / dens.max() * half_w

        ax.fill_betweenx(
            ys,
            i - dens,
            i + dens,
            facecolor=violin_colors[i],
            edgecolor="none",
            alpha=0.96,
            zorder=1,
        )

        # 内嵌箱线图（透明填充，细灰框与无帽须线，1.5*IQR 规则）
        q1, med, q3 = np.percentile(all_vals, [25, 50, 75])
        iqr = q3 - q1
        lower_fence = q1 - 1.5 * iqr
        upper_fence = q3 + 1.5 * iqr
        in_lo = all_vals[all_vals >= lower_fence]
        in_hi = all_vals[all_vals <= upper_fence]
        w_lo = float(in_lo.min()) if len(in_lo) else y_min
        w_hi = float(in_hi.max()) if len(in_hi) else y_max

        box_w = 0.105
        ax.plot([i, i], [w_lo, q1], color=box_color, linewidth=1.35, zorder=2, solid_capstyle="butt")
        ax.plot([i, i], [q3, w_hi], color=box_color, linewidth=1.35, zorder=2, solid_capstyle="butt")
        rect = Rectangle(
            (i - box_w / 2, q1),
            box_w,
            q3 - q1,
            facecolor="none",
            edgecolor=box_color,
            linewidth=1.35,
            zorder=3,
        )
        ax.add_patch(rect)

        # 鲜明珊瑚红中位线（宽于箱体）
        med_hw = 0.195
        ax.plot(
            [i - med_hw, i + med_hw],
            [med, med],
            color=median_color,
            linewidth=2.3,
            zorder=4,
            solid_capstyle="butt",
        )

        # 左侧：派生态散点（橙色）
        if len(d_vals):
            dx = _compute_jitter(d_vals, side=-1.0, seed=100 + i * 7, x_min=0.055, x_max=0.225)
            if i == 0 and len(d_vals) == 1:
                dx = np.array([-0.155])
            elif i == 3 and len(d_vals) == 1:
                dx = np.array([-0.125])
            ax.scatter(
                i + dx,
                d_vals,
                s=38,
                facecolor=derived_color,
                edgecolor="#1F1F1F",
                linewidth=0.78,
                alpha=0.96,
                zorder=5,
            )

        # 右侧：原生态散点（钢蓝）
        if len(n_vals):
            nx = _compute_jitter(n_vals, side=1.0, seed=200 + i * 11, x_min=0.045, x_max=0.225)
            ax.scatter(
                i + nx,
                n_vals,
                s=38,
                facecolor=native_color,
                edgecolor="#1F1F1F",
                linewidth=0.78,
                alpha=0.96,
                zorder=5,
            )

    # 坐标轴范围与刻度
    ax.set_xlim(-0.60, 5.60)
    ax.set_ylim(-0.02, 1.00)
    ax.set_xticks(np.arange(6))
    ax.set_xticklabels(labels, fontsize=14.5, color="#000000")
    ax.set_yticks([0.00, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=14.5, color="#000000")

    ax.set_xlabel("系统类别", fontsize=15.5, color="#000000", labelpad=10)
    ax.set_ylabel("目标占比", fontsize=15.5, color="#000000", labelpad=12)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(1.35)
    ax.spines["bottom"].set_linewidth(1.35)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")
    ax.tick_params(axis="both", which="major", length=5.5, width=1.35, color="#000000", pad=6)

    # 右下角图例（放在坐标轴右侧空白处，对齐原图位置）
    handles = [
        Line2D(
            [0], [0],
            marker="o", linestyle="None",
            markersize=9.2,
            markerfacecolor=derived_color,
            markeredgecolor="#1F1F1F",
            markeredgewidth=0.85,
            label="派生态",
        ),
        Line2D(
            [0], [0],
            marker="o", linestyle="None",
            markersize=9.2,
            markerfacecolor=native_color,
            markeredgecolor="#1F1F1F",
            markeredgewidth=0.85,
            label="原生态",
        ),
    ]
    leg = ax.legend(
        handles=handles,
        title="样本类型",
        loc="center left",
        bbox_to_anchor=(1.025, 0.21),
        frameon=False,
        handletextpad=0.35,
        labelspacing=0.65,
        borderaxespad=0.0,
        fontsize=14.0,
        title_fontsize=14.5,
    )
    leg._legend_box.align = "left"

    # 左上角面板标签 d（与 y=1.00 刻度对齐）
    ax.text(-0.27, 0.99, "d", transform=ax.transAxes, fontsize=21, fontweight="bold", color="#000000", va="center", ha="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.28, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
