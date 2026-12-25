import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.ticker import MultipleLocator
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_theme = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_theme:
        pal = get_palette("auto")
        c_voc = pal[1] if len(pal) > 1 else pal[0]
        c_pce = pal[0]
        return c_voc, c_pce
    return "#1165BC", "#C60F19"


def _build_dataset():
    # 三组工况下开路电压 V_OC (V) 与转换效率 PCE (%) 实测分布数据（精确对齐原图各箱体分位数、须帽及离群点）
    voc_data = [
        np.array([
            0.8042, 0.8180, 0.8358, 0.8380, 0.8408, 0.8418, 0.8432, 0.8482,
            0.8510, 0.8522, 0.8542, 0.8560, 0.8576, 0.8588, 0.8595, 0.8615,
            0.8628, 0.8640, 0.8650, 0.8660, 0.8668, 0.8674, 0.8680, 0.8688,
            0.8696,
        ]),
        np.array([
            0.8252, 0.8330, 0.8395, 0.8598, 0.8608, 0.8620, 0.8645, 0.8665,
            0.8688, 0.8708, 0.8722, 0.8736, 0.8744, 0.8750, 0.8756, 0.8764,
            0.8772, 0.8778, 0.8788, 0.8812, 0.8838, 0.8858, 0.8870, 0.8880,
        ]),
        np.array([
            0.8720, 0.8732, 0.8744, 0.8770, 0.8800, 0.8812, 0.8822, 0.8842,
            0.8858, 0.8872, 0.8886, 0.8902, 0.8914, 0.8928, 0.8942, 0.8955,
            0.8966, 0.8978, 0.8990, 0.8998, 0.9006, 0.9014, 0.9022, 0.9030,
        ]),
    ]

    pce_data = [
        np.array([
            20.18, 20.33, 20.76, 21.30, 21.38, 21.43, 21.46, 21.50,
            21.53, 21.56, 21.58, 21.61, 21.64, 21.69, 21.76, 21.84,
            21.96, 22.06, 22.10, 22.15, 22.20, 22.24, 22.27, 22.30,
        ]),
        np.array([
            21.58, 21.86, 22.04, 22.09, 22.13, 22.18, 22.25, 22.42,
            22.58, 22.68, 22.76, 22.82, 22.86, 22.92, 22.98, 23.04,
            23.08, 23.14, 23.26, 23.36, 23.46, 23.56,
        ]),
        np.array([
            22.22, 22.60, 22.64, 22.88, 23.08, 23.16, 23.24, 23.28,
            23.34, 23.38, 23.42, 23.46, 23.52, 23.58, 23.66, 23.70,
            23.72, 23.74, 23.76, 23.78, 23.82, 24.04, 24.08,
        ]),
    ]
    return voc_data, pce_data


def _draw_box_with_scatter(ax, positions, datasets, color, width=0.255, seed=42):
    rng = np.random.default_rng(seed)

    bp = ax.boxplot(
        datasets,
        positions=positions,
        widths=width,
        patch_artist=True,
        showfliers=False,
        whis=1.5,
        zorder=2,
        boxprops=dict(facecolor="none", edgecolor=color, linewidth=1.55),
        medianprops=dict(color=color, linewidth=1.55),
        whiskerprops=dict(color=color, linewidth=1.45, linestyle="-"),
        capprops=dict(color=color, linewidth=1.45),
    )
    # 收缩端帽宽度以贴合 Origin / Joule 样式
    for cap in bp["caps"]:
        xdata = cap.get_xdata()
        mid = 0.5 * (xdata[0] + xdata[1])
        half = 0.24 * width
        cap.set_xdata([mid - half, mid + half])

    for i, (pos, vals) in enumerate(zip(positions, datasets)):
        q1, q3 = np.percentile(vals, [25, 75])
        iqr = q3 - q1
        low_fence = q1 - 1.5 * iqr
        high_fence = q3 + 1.5 * iqr

        is_outlier = (vals < low_fence) | (vals > high_fence)
        inliers = vals[~is_outlier]
        outliers = vals[is_outlier]

        # 箱体内正常点做对称蜂窝式水平抖动，离群点居中微抖动
        if len(inliers) > 0:
            jitter_in = rng.uniform(-0.42 * width, 0.42 * width, size=len(inliers))
            # 略微避开正中心，使均值空心方块清晰可见
            ax.scatter(
                pos + jitter_in,
                inliers,
                s=30,
                color=color,
                edgecolors="none",
                alpha=0.98,
                zorder=3,
            )
        if len(outliers) > 0:
            jitter_out = rng.uniform(-0.11 * width, 0.11 * width, size=len(outliers))
            ax.scatter(
                pos + jitter_out,
                outliers,
                s=30,
                color=color,
                edgecolors="none",
                alpha=0.98,
                zorder=3,
            )

        # 空心方块标注均值
        mean_val = float(np.mean(vals))
        ax.scatter(
            [pos],
            [mean_val],
            s=12,
            marker="s",
            facecolor="#FFFFFF",
            edgecolor=color,
            linewidths=0.95,
            zorder=5,
        )


def build_figure():
    c_voc, c_pce = _resolve_colors()
    voc_data, pce_data = _build_dataset()

    labels = ["PEDOT:PSS", "BT-TPA", "TPA-PFN"]
    x_centers = np.arange(len(labels), dtype=float)
    offset = 0.165
    pos_voc = x_centers - offset
    pos_pce = x_centers + offset

    fig, ax_left = plt.subplots(figsize=(6.8, 4.92), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax_left.set_facecolor("#FFFFFF")
    ax_right = ax_left.twinx()

    _draw_box_with_scatter(ax_left, pos_voc, voc_data, c_voc, width=0.265, seed=202501)
    _draw_box_with_scatter(ax_right, pos_pce, pce_data, c_pce, width=0.265, seed=202502)

    # 左轴：开路电压 V_OC (V)
    ax_left.set_xlim(-0.50, 2.50)
    ax_left.set_ylim(0.785, 0.922)
    ax_left.set_xticks(x_centers)
    ax_left.set_xticklabels(labels, fontsize=13.5, color="#000000")
    ax_left.tick_params(axis="x", length=0, pad=8)

    ax_left.set_yticks([0.80, 0.84, 0.88, 0.92])
    ax_left.set_yticklabels(["0.80", "0.84", "0.88", "0.92"], fontsize=13.5, color="#000000")
    ax_left.yaxis.set_minor_locator(MultipleLocator(0.02))
    ax_left.tick_params(axis="y", which="major", direction="out", length=5.5, width=1.45, color="#000000", pad=5)
    ax_left.tick_params(axis="y", which="minor", direction="out", length=3.0, width=1.25, color="#000000")
    ax_left.set_ylabel(r"开路电压 $V_{\mathrm{OC}}$ (V)", fontsize=15.0, color="#000000", labelpad=8)

    # 右轴：转换效率 PCE (%)（精确对齐原图 20~24 与左轴 0.785~0.909 的映射关系）
    ax_right.set_ylim(20.0, 24.45)
    ax_right.set_yticks([20, 21, 22, 23, 24])
    ax_right.set_yticklabels(["20", "21", "22", "23", "24"], fontsize=13.5, color="#000000")
    ax_right.yaxis.set_minor_locator(MultipleLocator(0.5))
    ax_right.tick_params(axis="y", which="major", direction="out", length=5.5, width=1.45, color="#000000", pad=5)
    ax_right.tick_params(axis="y", which="minor", direction="out", length=3.0, width=1.25, color="#000000")
    ax_right.set_ylabel("转换效率 PCE (%)", fontsize=15.0, color="#000000", labelpad=10)

    # 边框样式：保留左、下、右三边，去除顶边
    for spine_name in ["top"]:
        ax_left.spines[spine_name].set_visible(False)
        ax_right.spines[spine_name].set_visible(False)
    for spine_name in ["left", "bottom"]:
        ax_left.spines[spine_name].set_visible(True)
        ax_left.spines[spine_name].set_linewidth(1.55)
        ax_left.spines[spine_name].set_color("#000000")
    ax_right.spines["left"].set_visible(False)
    ax_right.spines["bottom"].set_visible(False)
    ax_right.spines["right"].set_visible(True)
    ax_right.spines["right"].set_linewidth(1.55)
    ax_right.spines["right"].set_color("#000000")
    ax_left.spines["right"].set_visible(False)

    # 图例：空心彩色矩形框，置于左上空白区域
    legend_handles = [
        Patch(facecolor="none", edgecolor=c_voc, linewidth=1.55, label=r"开路电压 $V_{\mathrm{OC}}$"),
        Patch(facecolor="none", edgecolor=c_pce, linewidth=1.55, label="转换效率 PCE"),
    ]
    ax_left.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(0.035, 0.965),
        frameon=False,
        handlelength=2.25,
        handleheight=1.05,
        handletextpad=0.55,
        labelspacing=0.45,
        fontsize=12.5,
    )

    fig.subplots_adjust(left=0.145, right=0.865, bottom=0.125, top=0.955)
    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
